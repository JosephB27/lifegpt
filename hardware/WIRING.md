# Wiring: lifegpt v1

All Dupont, no soldering. Pin numbers: **physical** (1–40) and **BCM** (GPIOxx).

```
  Raspberry Pi 4 header. Pin 1 is at the end farthest from the USB/Ethernet ports, on the row nearest the board's middle (square pad underneath)
  3V3   (1)  (2)  5V          <- (2)  unused
  GPIO2 (3)  (4)  5V          <- (4)  unused (FAN red, if fitted)
  GPIO3 (5)  (6)  GND         <- (6)  SCREEN GND (FAN black, if fitted)
  GPIO4 (7)  (8)  GPIO14
  GND   (9)  (10) GPIO15      <- (9)  BUTTON GND
  GPIO17(11) (12) GPIO18      <- (11) BUTTON OUT     (12) SCREEN BL
  GPIO27(13) (14) GND         <- (13) SCREEN RST
  GPIO22(15) (16) GPIO23
  3V3   (17) (18) GPIO24      <- (17) BUTTON VCC
  GPIO10(19) (20) GND         <- (19) SCREEN DIN     (20) spare GND
  GPIO9 (21) (22) GPIO25      <-                     (22) SCREEN DC
  GPIO11(23) (24) GPIO8       <- (23) SCREEN CLK     (24) SCREEN CS
  GND   (25) (26) GPIO7
```

| Part | Wire | Pi physical pin | BCM |
|---|---|---|---|
| **Screen** (Waveshare 2", included PH2.0→Dupont cable) | VCC | 1 (3.3 V) | — |
| | GND | 6 or 20 (GND) | — |
| | DIN | 19 | GPIO10 (MOSI) |
| | CLK | 23 | GPIO11 (SCLK) |
| | CS | 24 | GPIO8 (CE0) |
| | DC | 22 | GPIO25 |
| | RST | 13 | GPIO27 |
| | BL | 12 | GPIO18 (PWM) |
| **Button** (DIYables, red) | VCC | **17 (3.3 V), never 5 V** | — |
| | OUT | 11 | GPIO17 |
| | GND | 9 | — |
| **Fan** (CanaKit, not fitted in case v1) | red | 4 (5 V) | — |
| | black | 6 (GND) | — |
| **Mic** (Kinobo) | — | lower black USB 2.0 port | — |
| **SSD** | — | blue USB 3.0 port | — |

Notes
- The screen pinout is Waveshare's default, so their demo code runs unchanged.
- The Pi has two 3.3 V pins: pin 1 → screen, pin 17 → button. No splitter needed.
- With the fan fitted, it takes GND pin 6 and the screen moves to the spare GND (pin 20). GND pins: 6, 9, 14, 20, 25, 30, 34, 39.
- Enable SPI: `sudo raspi-config nonint do_spi 0` (setup_pi.sh does this). Check: `ls /dev/spidev0.0`.
- Case v2 (UPS HAT) reserves some GPIOs. Check the HAT's pin table against 17, 18, 25 and 27 before stacking it.
