"""
lifegpt main loop: one button, one screen.

States: IDLE -> TRANSCRIBING -> SEARCHING -> RESULT (sources, with the answer streaming in), or MESSAGE.
`listening` is a flag on top of the state, true while the button is down, so nothing that finishes in
the background can overwrite it.

Button:
  hold (> tap_s)  ask a question (recording starts on press, so nothing is clipped)
  tap  (< tap_s)  next page: source 1..n (each scrolls if long) -> answer (scrolls if long) -> source 1
"""
import argparse
import contextlib
import os
import sys
import threading
import time

import yaml

from . import ui
from .brains import AnswerModel, Library, SpeechToText
from .hardware_io import Recorder, SimButton, SimDisplay, SimRecorder, TapHoldButton

HERE = os.path.dirname(os.path.abspath(__file__))
PATH_KEYS = (("stt", "whisper_bin"), ("stt", "model"), ("library", "folder"), ("sim", "frames_dir"))


def load_config(path):
    """Read config.yaml. Relative paths resolve against the config file's folder, ~ is the home folder."""
    with open(path) as f:
        cfg = yaml.safe_load(f)
    base = os.path.dirname(os.path.abspath(path))
    for section, key in PATH_KEYS:
        p = os.path.expanduser(str(cfg[section][key]))
        cfg[section][key] = os.path.normpath(os.path.join(base, p))
    return cfg


class App:
    def __init__(self, cfg, sim=False):
        self.cfg = cfg
        self.sim = sim
        self.lock = threading.RLock()
        self.state = "IDLE"
        self.listening = False         # button is down and the mic is recording
        self.busy = False              # transcribing/searching: presses are ignored
        self.turn = 0                  # +1 per accepted question; a pipeline from an older turn stops itself
        self.question = ""
        self.passages = []
        self.page = 0                  # 0..n-1 = source cards, n = the answer
        self.screen = 0                # which screen of the current source card (a long passage is several)
        self.scroll = None             # first answer line shown; None = follow the newest line
        self.answer_text = ""
        self.answer_done = True
        self.answer_note = ""          # sources footer when there is no answer to page to
        self.navigated = False         # the user tapped this turn, so stop switching pages for them
        self.msg = ("", "")
        self.fatal = None              # (title, body) shown forever, e.g. the library file is missing
        self.asleep = False
        self.woke_on_press = False
        self.last_input = time.monotonic()
        self._last_frame = None

        if sim:
            self.display = SimDisplay(cfg["sim"]["frames_dir"])
            self.rec = SimRecorder()
        else:
            from .st7789 import ST7789
            d = cfg["display"]
            self.display = ST7789(dc=d["dc"], rst=d["rst"], bl=d["bl"], speed_hz=d["spi_hz"], rotation=d["rotation"])
            self.rec = Recorder(device=cfg["audio"]["device"], rate=cfg["audio"]["rate"])

        self.stt = SpeechToText(cfg["stt"]["whisper_bin"], cfg["stt"]["model"], cfg["stt"].get("prompt_words", ""))
        try:
            self.lib = Library(cfg["library"]["folder"])
        except FileNotFoundError as e:
            if sim:
                raise
            self.lib, self.fatal = None, ("No library", str(e))   # stay up and say so, don't restart-loop
        self.llm = AnswerModel(cfg["llm"]["url"], cfg["llm"]["max_tokens"], cfg["llm"]["temperature"])

        btn_kwargs = dict(tap_s=cfg["button"]["tap_seconds"], on_press=self.on_press,
                          on_tap=self.on_tap, on_hold_end=self.on_hold_end)
        self.button = SimButton(**btn_kwargs) if sim else TapHoldButton(cfg["button"]["pin"], **btn_kwargs)

    # ------------------------------------------------------------ button events
    # These arrive one at a time on the button's own thread. They never touch the display: the render
    # loop is the only thing that talks to the screen, so SPI commands can't interleave mid-frame.
    def on_press(self):
        with self.lock:
            self.last_input = time.monotonic()
            self.woke_on_press = self.asleep
            if self.busy or self.fatal:
                return
        self.rec.start()                       # first, so the start of the question isn't clipped
        with self.lock:
            self.listening = True

    def on_tap(self):
        with self.lock:
            if not self.listening:
                return
        self.rec.stop(keep=False)
        with self.lock:
            self.listening = False
            if self.woke_on_press:
                return                         # this tap only woke the screen
            if self.state == "MESSAGE":
                self.state = "RESULT" if self.passages else "IDLE"
            elif self.state == "RESULT":
                self._next_page()

    def on_hold_end(self):
        with self.lock:
            if not self.listening:
                return
        wav, dur = self.rec.stop(keep=True)
        with self.lock:
            self.listening = False
            if self.rec.error:
                self.msg = ("Mic problem", f"{self.rec.error}. Check audio.device in config.yaml (arecord -l).")
                self.state = "MESSAGE"
                return
            if dur < 0.5:
                return
            self.turn += 1                     # an answer still streaming for the last question stops here
            self.answer_done = True
            turn = self.turn
            self.busy = True
            self.state = "TRANSCRIBING"
        self.llm.cancel()                      # frees llama-server (and the 4 cores) for this question's whisper run
        threading.Thread(target=self._pipeline, args=(turn, wav), daemon=True).start()

    def _next_page(self):
        self.navigated = True
        n = len(self.passages)
        if self.page < n:                      # on a source card: page down it, then on to the next
            if self.screen < self._card_screens() - 1:
                self.screen += 1
                return
            self.page, self.screen = self.page + 1, 0
            if self.page == n:
                if self.answer_text:
                    self.scroll = 0 if self.answer_done else None
                else:
                    self.page = 0
            return
        if self.answer_done:                   # on the answer: page down until the end is on screen
            lines, per_page = ui.answer_layout(self.answer_text)
            last = max(0, len(lines) - per_page)
            at = last if self.scroll is None else min(self.scroll, last)
            if at < last:
                self.scroll = min(at + per_page - 1, last)
                return
        self.page, self.scroll = 0, None

    def _card_screens(self):
        return len(ui.source_layout(self.passages[self.page % len(self.passages)])[1])

    # ------------------------------------------------------------ pipeline
    def _pipeline(self, turn, wav):
        # `busy` blocks new questions until the sources are up, so `turn` can only go stale while streaming.
        try:
            q = self.stt.transcribe(wav)
            if not q:
                self._message("Didn't catch that", "Hold the button and speak a bit closer to the mic.")
                return
            with self.lock:
                self.question, self.state = q, "SEARCHING"
            hits = self.lib.search(q, k=self.cfg["library"]["top_k"])
            llm_up = bool(hits) and self.llm.available()
            with self.lock:
                self.passages, self.page, self.screen, self.scroll, self.navigated = hits, 0, 0, None, False
                self.answer_text, self.answer_done = "", not llm_up
                self.answer_note = "no answer model" if hits and not llm_up else ""
                self.state, self.busy = "RESULT", False
                self.last_input = time.monotonic()
        except Exception as e:  # never leave the device stuck on a spinner
            self._message("Something broke", str(e)[:160])
            return
        if llm_up:
            self._stream_answer(turn, q, hits)

    def _stream_answer(self, turn, q, hits):
        failed = False
        with self.lock:
            if turn != self.turn:              # a new question came in between the sources and here
                return
        try:
            with contextlib.closing(self.llm.stream(q, hits)) as tokens:   # closing() drops the connection
                for tok in tokens:
                    with self.lock:
                        if turn != self.turn:
                            return
                        self.answer_text += tok
                        if len(self.answer_text) > 40:
                            self._show_answer_unless_navigated()
        except Exception:
            failed = True                      # keep the sources (and any partial answer) on screen
        with self.lock:
            if turn != self.turn:
                return
            self.answer_done = True
            if self.answer_text:
                if failed:                     # half an instruction can be worse than none: say so
                    self.answer_text += " … [answer cut off]"
                self._show_answer_unless_navigated()
            else:
                self.answer_note = "answer failed" if failed else "no answer"
            self.last_input = time.monotonic()

    def _show_answer_unless_navigated(self):
        if not self.navigated and self.page == 0:
            self.page, self.scroll = len(self.passages), None

    def _message(self, title, body):
        with self.lock:
            self.msg = (title, body)
            self.state, self.busy = "MESSAGE", False
            self.last_input = time.monotonic()

    # ------------------------------------------------------------ render loop
    def frame(self, t):
        if self.fatal:
            return ui.message(*self.fatal)
        if self.listening:
            return ui.listening(self.rec.levels or [0])
        s = self.state
        if s == "TRANSCRIBING":
            return ui.working("Transcribing", t=t)
        if s == "SEARCHING":
            return ui.working("Searching", self.question, t=t)
        if s == "MESSAGE":
            return ui.message(*self.msg)
        if s == "RESULT":
            if self.passages and self.page >= len(self.passages) and self.answer_text:
                return ui.answer(self.answer_text, scroll=self.scroll, done=self.answer_done)[0]
            if self.answer_note:
                status = self.answer_note
            elif not self.answer_done:
                status = "writing answer…"
            else:
                status = "answer ready" if self.answer_text else ""
            more = bool(self.passages) and self.screen < self._card_screens() - 1
            return ui.sources(self.passages, self.page, screen=self.screen,
                              footer=("tap = more" if more else "tap = next") + (f"  ·  {status}" if status else ""))
        return ui.idle(t=t)

    def tick(self, t):
        """One pass of the render loop: sleep/wake the screen and push the frame if it changed."""
        with self.lock:
            idle_for = time.monotonic() - self.last_input
            active = self.listening or self.busy or not self.answer_done
            img = self.frame(t)
        sleep_after = self.cfg["display"]["sleep_after_s"]
        if sleep_after and idle_for > sleep_after and not active:
            if not self.asleep:
                self.display.sleep()
                with self.lock:
                    self.asleep = True
            return
        if self.asleep:
            self.display.wake()
            with self.lock:
                self.asleep = False
            self._last_frame = None
        data = img.tobytes()
        if data != self._last_frame:           # a static screen costs no SPI traffic (the LLM wants the CPU)
            self.display.show(img)
            self._last_frame = data

    def run(self):
        fps = self.cfg["display"]["fps"]
        t0 = time.monotonic()
        try:
            while True:
                self.tick(time.monotonic() - t0)
                time.sleep(1 / fps)
        except KeyboardInterrupt:
            pass
        finally:
            self.display.close()


def main():
    ap = argparse.ArgumentParser(prog="lifegpt")
    ap.add_argument("--config", default=os.path.join(HERE, "..", "config.yaml"))
    ap.add_argument("--sim", action="store_true", help="run on a laptop: frames to sim_frames/, keyboard button")
    a = ap.parse_args()
    try:
        app = App(load_config(a.config), sim=a.sim)
    except FileNotFoundError as e:
        sys.exit(f"lifegpt: {e}")
    app.run()


if __name__ == "__main__":
    main()
