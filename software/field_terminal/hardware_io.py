"""
Hardware I/O: the single push-to-talk button, the USB mic, and the display backend.
Every class has a simulator twin so the whole app runs on a laptop (python -m field_terminal --sim).
"""
import os
import queue
import subprocess
import threading
import time
import wave

import numpy as np


# ---------------------------------------------------------------- button
class TapHoldButton:
    """DIYables module: built-in pull-down, OUT goes HIGH when pressed. Power it from 3.3 V ONLY.

    Calls on_hold_start() as soon as the press passes `tap_s` (recording starts immediately on press,
    so no audio is lost), on_hold_end() on release after a hold, on_tap() on a short press.
    """

    def __init__(self, pin, tap_s=0.4, on_press=None, on_tap=None, on_hold_end=None, bounce_s=0.03):
        from gpiozero import Button
        self.tap_s = tap_s
        self.on_press, self.on_tap, self.on_hold_end = on_press, on_tap, on_hold_end
        self._t0 = 0.0
        self.btn = Button(pin, pull_up=None, active_state=True, bounce_time=bounce_s)
        self.btn.when_pressed = self._pressed
        self.btn.when_released = self._released

    def _pressed(self):
        self._t0 = time.monotonic()
        if self.on_press:
            self.on_press()

    def _released(self):
        held = time.monotonic() - self._t0
        if held < self.tap_s:
            if self.on_tap:
                self.on_tap()
        elif self.on_hold_end:
            self.on_hold_end()


class SimButton:
    """Keyboard stand-in: press Enter to start 'holding', Enter again to release. Type 't' + Enter to tap."""

    def __init__(self, tap_s=0.4, on_press=None, on_tap=None, on_hold_end=None, **_):
        self.on_press, self.on_tap, self.on_hold_end = on_press, on_tap, on_hold_end
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        holding = False
        print("[sim] Enter = press/release (hold to talk), 't' + Enter = tap, Ctrl+C = quit")
        while True:
            s = input().strip().lower()
            if s == "t":
                self.on_press and self.on_press()
                self.on_tap and self.on_tap()
            elif not holding:
                holding = True
                self.on_press and self.on_press()
            else:
                holding = False
                self.on_hold_end and self.on_hold_end()


# ---------------------------------------------------------------- mic
class Recorder:
    """Records 16 kHz mono S16 from the Kinobo mic with arecord (ALSA). Reports live levels for the UI."""

    def __init__(self, device="plughw:1,0", rate=16000, path="/tmp/ft_question.wav"):
        self.device, self.rate, self.path = device, rate, path
        self.proc = None
        self.levels = []
        self._chunks = []
        self._reader = None

    def start(self):
        self.levels, self._chunks = [], []
        self.proc = subprocess.Popen(
            ["arecord", "-q", "-D", self.device, "-f", "S16_LE", "-r", str(self.rate), "-c", "1", "-t", "raw"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self):
        block = self.rate // 20 * 2  # 50 ms of S16 mono
        while self.proc and self.proc.poll() is None:
            b = self.proc.stdout.read(block)
            if not b:
                break
            self._chunks.append(b)
            a = np.frombuffer(b, dtype=np.int16).astype(np.float32)
            self.levels.append(min(1.0, float(np.sqrt((a ** 2).mean()) / 6000)))

    def stop(self, keep=True):
        """Stop recording. Returns the WAV path (keep=True) and the duration in seconds."""
        if not self.proc:
            return None, 0.0
        self.proc.terminate()
        self.proc.wait(timeout=2)
        self.proc = None
        if self._reader:
            self._reader.join(timeout=1)
        pcm = b"".join(self._chunks)
        dur = len(pcm) / 2 / self.rate
        if not keep:
            return None, dur
        with wave.open(self.path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(self.rate)
            w.writeframes(pcm)
        return self.path, dur


class SimRecorder:
    """No mic: after release, asks for the question as typed text."""

    def __init__(self, **_):
        self.levels = []
        self._t0 = 0
        self._run = False

    def start(self):
        self.levels, self._t0, self._run = [], time.time(), True
        threading.Thread(target=self._fake_levels, daemon=True).start()

    def _fake_levels(self):
        while self._run:
            self.levels.append(abs(np.sin(time.time() * 7)) * 0.8)
            time.sleep(0.05)

    def stop(self, keep=True):
        self._run = False
        return ("SIM" if keep else None), time.time() - self._t0


# ---------------------------------------------------------------- display
class SimDisplay:
    """Writes frames to ./sim_frames/latest.png (open it in an image viewer that auto-reloads)."""

    def __init__(self, out_dir="sim_frames", keep_every=False):
        self.out_dir = out_dir
        self.keep_every = keep_every
        self.n = 0
        os.makedirs(out_dir, exist_ok=True)

    def show(self, img):
        img.save(os.path.join(self.out_dir, "latest.png"))
        if self.keep_every:
            img.save(os.path.join(self.out_dir, f"{self.n:05d}.png"))
        self.n += 1

    def backlight(self, level):
        pass

    def sleep(self):
        pass

    def wake(self):
        pass

    def close(self):
        pass
