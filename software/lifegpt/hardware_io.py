"""
Hardware I/O: the single push-to-talk button, the USB mic, and the display backend.
Every class has a simulator twin so the whole app runs on a laptop (python -m lifegpt --sim).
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

    Calls on_press() the moment the button goes down (recording starts there, so no audio is lost),
    then on release either on_tap() (held < `tap_s`) or on_hold_end().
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
            try:
                s = input().strip().lower()
            except EOFError:                      # stdin closed (piped input, tests)
                return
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
    """Records 16 kHz mono S16 from the Kinobo mic with arecord (ALSA). Reports live levels for the UI.

    After stop(), `error` is None or one line saying why arecord gave up (wrong device, mic unplugged).
    """

    def __init__(self, device="plughw:1,0", rate=16000, path="/tmp/lifegpt_question.wav", tail_s=0.15):
        self.device, self.rate, self.path, self.tail_s = device, rate, path, tail_s
        self.proc = None
        self.error = None
        self.levels = []
        self._chunks = []
        self._reader = None

    def start(self):
        self.levels, self._chunks, self.error = [], [], None
        try:
            self.proc = subprocess.Popen(
                ["arecord", "-q", "-D", self.device, "-f", "S16_LE", "-r", str(self.rate), "-c", "1", "-t", "raw"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError as e:
            self.proc, self.error = None, f"arecord: {e.strerror or e}"
            return
        self._reader = threading.Thread(target=self._read, args=(self.proc, self._chunks, self.levels), daemon=True)
        self._reader.start()

    def _read(self, proc, chunks, levels):
        block = self.rate // 20 * 2  # 50 ms of S16 mono
        while True:                  # until EOF, so audio still in the pipe when arecord stops is kept
            b = proc.stdout.read(block)
            if not b:
                break
            chunks.append(b)
            a = np.frombuffer(b[:len(b) // 2 * 2], dtype=np.int16).astype(np.float32)
            if a.size:
                levels.append(min(1.0, float(np.sqrt((a ** 2).mean()) / 6000)))

    def snapshot(self, path="/tmp/lifegpt_partial.wav"):
        """What has been recorded so far, as a WAV, while the recording carries on. Returns (path, seconds)."""
        pcm = b"".join(list(self._chunks))
        pcm = pcm[:len(pcm) // 2 * 2]
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(self.rate)
            w.writeframes(pcm)
        return path, len(pcm) / 2 / self.rate

    def stop(self, keep=True):
        """Stop recording. Returns the WAV path (keep=True) and the duration in seconds."""
        proc, self.proc = self.proc, None
        if not proc:
            return None, 0.0
        if keep and proc.poll() is None:
            time.sleep(self.tail_s)                # people let go on the last syllable; keep recording a beat
        died = proc.poll() is not None             # arecord quit by itself: it could not open or read the mic
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
        self._reader.join(timeout=1)
        if died:
            err = proc.stderr.read().decode(errors="replace").strip().splitlines()
            self.error = err[-1] if err else f"arecord exited with code {proc.returncode}"
        proc.stdout.close()
        proc.stderr.close()
        pcm = b"".join(self._chunks)
        pcm = pcm[:len(pcm) // 2 * 2]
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
        self.error = None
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
