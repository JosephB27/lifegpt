#!/usr/bin/env python3
"""Button test. Prints PRESS / TAP / HOLD. Ctrl+C to quit.
DIYables module: VCC -> 3.3 V (pin 17), OUT -> GPIO17 (pin 11), GND -> pin 9. Never 5 V."""
import os
import signal
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from field_terminal.hardware_io import TapHoldButton

TapHoldButton(17, on_press=lambda: print("PRESS"), on_tap=lambda: print("  -> TAP (next)"),
              on_hold_end=lambda: print("  -> HOLD released (ask)"))
print("press the button...")
signal.pause()
