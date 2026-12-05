"""Recorder tests against a fake `arecord` on PATH (no ALSA needed, so they run on a laptop)."""
import os
import stat
import sys
import tempfile
import time
import unittest
import wave
from unittest import mock

import helpers  # noqa: F401  (puts software/ on sys.path)

from lifegpt.hardware_io import Recorder

# Streams 16 kHz S16 audio in real time like the real thing; device "bad" fails the way a wrong card does.
FAKE_ARECORD = f"""#!{sys.executable}
import sys, time
if sys.argv[sys.argv.index("-D") + 1] == "bad":
    sys.stderr.write("ALSA lib pcm.c: Unknown PCM bad\\narecord: main:831: audio open error: No such file or directory\\n")
    sys.exit(1)
out = sys.stdout.buffer
while True:
    out.write(b"\\x00\\x10" * 800)   # 50 ms
    out.flush()
    time.sleep(0.05)
"""


class RecorderCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.wav = os.path.join(tmp.name, "q.wav")
        bindir = os.path.join(tmp.name, "bin")
        os.mkdir(bindir)
        exe = os.path.join(bindir, "arecord")
        with open(exe, "w") as f:
            f.write(FAKE_ARECORD)
        os.chmod(exe, os.stat(exe).st_mode | stat.S_IEXEC)
        patch = mock.patch.dict(os.environ, {"PATH": bindir})
        patch.start()
        self.addCleanup(patch.stop)
        self.empty = os.path.join(tmp.name, "empty")
        os.mkdir(self.empty)

    def test_records_a_wav_and_levels(self):
        r = Recorder(device="good", path=self.wav, tail_s=0)
        r.start()
        time.sleep(0.6)
        path, dur = r.stop()
        self.assertEqual((path, r.error), (self.wav, None))
        self.assertGreater(dur, 0.3)
        with wave.open(path) as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, 16000))
            self.assertAlmostEqual(w.getnframes() / 16000, dur)
        self.assertTrue(r.levels and all(0 < lv <= 1 for lv in r.levels))

    def test_keeps_recording_for_the_tail_after_release(self):
        r = Recorder(device="good", path=self.wav, tail_s=0.5)
        r.start()
        time.sleep(0.3)                  # let the fake start up
        before = len(r._chunks)
        _, dur = r.stop()
        self.assertGreaterEqual(len(r._chunks) - before, 6)   # ~0.5 s more in 50 ms blocks

    def test_tap_discards_and_skips_the_tail(self):
        r = Recorder(device="good", path=self.wav, tail_s=5)
        r.start()
        t = time.monotonic()
        path, _ = r.stop(keep=False)
        self.assertIsNone(path)
        self.assertLess(time.monotonic() - t, 2)
        self.assertFalse(os.path.exists(self.wav))

    def test_wrong_device_is_reported(self):
        r = Recorder(device="bad", path=self.wav)
        r.start()
        time.sleep(0.5)
        _, dur = r.stop()
        self.assertEqual(dur, 0)
        self.assertIn("audio open error", r.error)

    def test_error_clears_on_the_next_good_recording(self):
        r = Recorder(device="bad", path=self.wav, tail_s=0)
        r.start()
        time.sleep(0.5)
        r.stop()
        r.device = "good"
        r.start()
        time.sleep(0.3)
        r.stop()
        self.assertIsNone(r.error)

    def test_missing_arecord_is_reported(self):
        with mock.patch.dict(os.environ, {"PATH": self.empty}):
            r = Recorder(path=self.wav)
            r.start()
            self.assertEqual(r.stop(), (None, 0.0))
            self.assertIn("arecord", r.error)

    def test_stop_without_start(self):
        self.assertEqual(Recorder(path=self.wav).stop(), (None, 0.0))


if __name__ == "__main__":
    unittest.main()
