"""
Field Terminal main loop: one button, one screen.

States: IDLE -> LISTENING -> TRANSCRIBING -> SEARCHING -> SOURCES (+ answer streaming) -> ANSWER
Button:
  hold (> tap_s)  ask a question (recording starts on press, so nothing is clipped)
  tap  (< tap_s)  next source page / scroll answer / toggle sources<->answer when done
"""
import argparse
import os
import threading
import time

import yaml

from . import ui
from .brains import AnswerModel, Library, SpeechToText
from .hardware_io import Recorder, SimButton, SimDisplay, SimRecorder, TapHoldButton

HERE = os.path.dirname(os.path.abspath(__file__))


class App:
    def __init__(self, cfg, sim=False):
        self.cfg = cfg
        self.sim = sim
        self.lock = threading.RLock()
        self.state = "IDLE"
        self.question = ""
        self.passages = []
        self.page = 0
        self.answer_text = ""
        self.answer_done = False
        self.scroll = 0
        self.view = "sources"          # what a finished turn shows: sources | answer
        self.busy = False
        self.last_input = time.monotonic()

        if sim:
            self.display = SimDisplay(cfg["sim"]["frames_dir"])
            self.rec = SimRecorder()
        else:
            from .st7789 import ST7789
            d = cfg["display"]
            self.display = ST7789(dc=d["dc"], rst=d["rst"], bl=d["bl"], speed_hz=d["spi_hz"], rotation=d["rotation"])
            self.rec = Recorder(device=cfg["audio"]["device"], rate=cfg["audio"]["rate"])

        self.stt = SpeechToText(cfg["stt"]["whisper_bin"], cfg["stt"]["model"], cfg["stt"].get("prompt_words", ""))
        self.lib = Library(cfg["library"]["folder"])
        self.llm = AnswerModel(cfg["llm"]["url"], cfg["llm"]["max_tokens"], cfg["llm"]["temperature"])

        btn_kwargs = dict(tap_s=cfg["button"]["tap_seconds"], on_press=self.on_press,
                          on_tap=self.on_tap, on_hold_end=self.on_hold_end)
        self.button = SimButton(**btn_kwargs) if sim else TapHoldButton(cfg["button"]["pin"], **btn_kwargs)

    # ------------------------------------------------------------ button events
    def on_press(self):
        self.last_input = time.monotonic()
        self.display.wake()
        with self.lock:
            if self.busy:
                return                          # ignore presses while transcribing/searching
            self._prev_state = self.state
            self.state = "LISTENING"
            self.rec.start()

    def on_tap(self):
        with self.lock:
            if self.state != "LISTENING":
                return
            self.rec.stop(keep=False)
            self.state = self._prev_state
            if self.state in ("SOURCES", "ANSWER") and self.passages:
                if self.answer_done and self.view == "answer":
                    self.scroll += 3
                    if self.scroll >= getattr(self, "_answer_lines", 0):
                        self.view, self.scroll, self.page = "sources", 0, 0
                else:
                    self.page += 1
                    if self.answer_done and self.page >= len(self.passages):
                        self.view, self.page = "answer", 0

    def on_hold_end(self):
        with self.lock:
            if self.state != "LISTENING":
                return
            wav, dur = self.rec.stop(keep=True)
            if dur < 0.5:
                self.state = self._prev_state
                return
            self.busy = True
            self.state = "TRANSCRIBING"
        threading.Thread(target=self._pipeline, args=(wav,), daemon=True).start()

    # ------------------------------------------------------------ pipeline
    def _pipeline(self, wav):
        try:
            q = self.stt.transcribe(wav)
            if not q:
                self.state = "MESSAGE"
                self._msg = ("Didn't catch that", "Hold the button and speak a bit closer to the mic.")
                return
            with self.lock:
                self.question, self.state = q, "SEARCHING"
            hits = self.lib.search(q, k=self.cfg["library"]["top_k"])
            with self.lock:
                self.passages, self.page, self.answer_text, self.answer_done = hits, 0, "", False
                self.view, self.scroll = "sources", 0
                self.state = "SOURCES"
                self.busy = False
            if hits and self.llm.available():
                for tok in self.llm.stream(q, hits):
                    with self.lock:
                        self.answer_text += tok
                        if self.state == "SOURCES" and len(self.answer_text) > 40 and self.page == 0:
                            pass
            elif hits:
                self.answer_text = "(Answer model offline; showing sources only.)"
            with self.lock:
                self.answer_done = True
                self.view = "answer"
                self.state = "ANSWER"
        except Exception as e:  # never leave the device stuck on a spinner
            self.state = "MESSAGE"
            self._msg = ("Something broke", str(e)[:160])
        finally:
            self.busy = False

    # ------------------------------------------------------------ render loop
    def frame(self, t):
        s = self.state
        if s == "IDLE":
            return ui.idle(t=t)
        if s == "LISTENING":
            return ui.listening(self.rec.levels or [0])
        if s == "TRANSCRIBING":
            return ui.working("Transcribing", t=t)
        if s == "SEARCHING":
            return ui.working("Searching", self.question, t=t)
        if s == "MESSAGE":
            return ui.message(*self._msg)
        if s in ("SOURCES", "ANSWER"):
            if self.view == "answer" and self.answer_text:
                img, n, _ = ui.answer(self.answer_text, scroll=self.scroll, done=self.answer_done)
                self._answer_lines = n
                return img
            footer = "tap = next" + ("  ·  writing answer…" if not self.answer_done else "  ·  answer ready")
            return ui.sources(self.passages, self.page, footer=footer)
        return ui.idle(t=t)

    def run(self):
        fps = self.cfg["display"]["fps"]
        sleep_after = self.cfg["display"]["sleep_after_s"]
        t0 = time.monotonic()
        try:
            while True:
                t = time.monotonic() - t0
                with self.lock:
                    img = self.frame(t)
                self.display.show(img)
                if sleep_after and time.monotonic() - self.last_input > sleep_after and not self.busy:
                    self.display.sleep()
                time.sleep(1 / fps)
        except KeyboardInterrupt:
            pass
        finally:
            self.display.close()


def main():
    ap = argparse.ArgumentParser(prog="field_terminal")
    ap.add_argument("--config", default=os.path.join(HERE, "..", "config.yaml"))
    ap.add_argument("--sim", action="store_true", help="run on a laptop: frames to sim_frames/, keyboard button")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    App(cfg, sim=a.sim).run()


if __name__ == "__main__":
    main()
