#!/usr/bin/env python3
"""Wiring test for the Waveshare 2inch LCD. Shows colour bars, then every UI frame for 2 s each.
Run from the repo root:  .venv/bin/python software/scripts/test_display.py
If the screen stays white: check DC/RST/CS wires and that SPI is enabled (ls /dev/spidev0.0).
If colours are inverted: remove the 0x21 (INVON) line in st7789.py.
If the image is upside down: switch display.rotation between 270 and 90 in config.yaml (270 = the round-4 case, lever on the left)."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image, ImageDraw

from lifegpt import ui
from lifegpt.st7789 import ST7789

lcd = ST7789()
img = Image.new("RGB", (320, 240))
d = ImageDraw.Draw(img)
for i, c in enumerate([(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255), (0, 0, 0)]):
    d.rectangle([i * 64, 0, i * 64 + 63, 200], fill=c)
d.text((10, 210), "R  G  B  W  K   <- should read left to right", fill=(255, 255, 255))
lcd.show(img)
time.sleep(3)
demo = [
    ui.idle(),
    ui.listening([abs((i % 7) - 3) / 3 for i in range(30)]),
    ui.working("Searching", "how do I purify creek water"),
    ui.sources([{"title": "Water purification", "section": "Boiling", "warnings": ["Boil at least 1 minute."],
                 "text": "Bring water to a rolling boil..."}]),
    ui.answer("• Boil for 1 minute (3 above 2000 m) [1].\n• Let it cool covered [1].", done=True)[0],
]
for f in demo:
    lcd.show(f)
    time.sleep(2)
for lv in (1.0, 0.5, 0.15, 1.0):
    lcd.backlight(lv)
    time.sleep(0.7)
print("display OK")
