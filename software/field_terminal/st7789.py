"""
Minimal ST7789V driver for the Waveshare 2inch LCD Module (240x320 IPS) over SPI.

Wiring (BCM numbering, Waveshare default):
  DIN -> GPIO10 (MOSI)   CLK -> GPIO11 (SCLK)   CS -> GPIO8 (CE0)
  DC  -> GPIO25          RST -> GPIO27          BL -> GPIO18 (PWM)
  VCC -> 3.3 V           GND -> GND

The panel is native portrait (240 wide x 320 tall). We draw landscape 320x240 frames with Pillow and
rotate them in software, which avoids MADCTL quirks between panel batches.

Needs: spidev, gpiozero (with lgpio on Pi OS Bookworm), pillow, numpy.
"""
import time

import numpy as np

try:
    import spidev
    from gpiozero import DigitalOutputDevice, PWMOutputDevice
except ImportError:  # allows importing on a laptop for the simulator
    spidev = None

NATIVE_W, NATIVE_H = 240, 320


class ST7789:
    def __init__(self, dc=25, rst=27, bl=18, spi_bus=0, spi_dev=0, speed_hz=40_000_000, rotation=90):
        if spidev is None:
            raise RuntimeError("spidev/gpiozero not available; use the simulator display instead")
        self.dc = DigitalOutputDevice(dc)
        self.rst = DigitalOutputDevice(rst)
        self.bl = PWMOutputDevice(bl, frequency=1000)
        self.spi = spidev.SpiDev()
        self.spi.open(spi_bus, spi_dev)
        self.spi.max_speed_hz = speed_hz
        self.spi.mode = 0
        self.rotation = rotation
        self._init()

    # -- low level
    def _cmd(self, c, *data):
        self.dc.off()
        self.spi.writebytes([c])
        if data:
            self.dc.on()
            self.spi.writebytes(list(data))

    def _data(self, buf):
        self.dc.on()
        for i in range(0, len(buf), 4096):
            self.spi.writebytes2(buf[i:i + 4096])

    def _init(self):
        self.rst.on(); time.sleep(0.01)
        self.rst.off(); time.sleep(0.01)
        self.rst.on(); time.sleep(0.12)
        self._cmd(0x01); time.sleep(0.15)          # SWRESET
        self._cmd(0x11); time.sleep(0.12)          # SLPOUT
        self._cmd(0x36, 0x00)                      # MADCTL: native portrait, RGB
        self._cmd(0x3A, 0x05)                      # COLMOD: 16-bit RGB565
        self._cmd(0xB2, 0x0C, 0x0C, 0x00, 0x33, 0x33)
        self._cmd(0xB7, 0x35)
        self._cmd(0xBB, 0x1F)
        self._cmd(0xC0, 0x2C)
        self._cmd(0xC2, 0x01)
        self._cmd(0xC3, 0x12)
        self._cmd(0xC4, 0x20)
        self._cmd(0xC6, 0x0F)
        self._cmd(0xD0, 0xA4, 0xA1)
        self._cmd(0x21)                            # INVON (IPS panels need inversion)
        self._cmd(0x13)                            # NORON
        self._cmd(0x29); time.sleep(0.02)          # DISPON
        self.backlight(1.0)

    def _window(self, x0, y0, x1, y1):
        self._cmd(0x2A, x0 >> 8, x0 & 0xFF, x1 >> 8, x1 & 0xFF)
        self._cmd(0x2B, y0 >> 8, y0 & 0xFF, y1 >> 8, y1 & 0xFF)
        self._cmd(0x2C)

    # -- public
    def backlight(self, level):
        self.bl.value = max(0.0, min(1.0, level))

    def show(self, img):
        """img: Pillow RGB image, 320x240 (landscape) or 240x320 (portrait)."""
        if img.size == (NATIVE_H, NATIVE_W):
            img = img.rotate(self.rotation, expand=True)
        if img.size != (NATIVE_W, NATIVE_H):
            raise ValueError(f"expected 320x240 or 240x320, got {img.size}")
        a = np.asarray(img.convert("RGB"), dtype=np.uint16)
        rgb565 = ((a[..., 0] & 0xF8) << 8) | ((a[..., 1] & 0xFC) << 3) | (a[..., 2] >> 3)
        buf = rgb565.astype(">u2").tobytes()
        self._window(0, 0, NATIVE_W - 1, NATIVE_H - 1)
        self._data(buf)

    def sleep(self):
        self.backlight(0)
        self._cmd(0x28)
        self._cmd(0x10)

    def wake(self):
        self._cmd(0x11); time.sleep(0.12)
        self._cmd(0x29)
        self.backlight(1.0)

    def close(self):
        self.backlight(0)
        self.spi.close()
