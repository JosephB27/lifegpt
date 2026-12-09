"""
lifegpt main loop: one button, one screen.

States: IDLE -> TRANSCRIBING -> SEARCHING -> RESULT (sources, with the answer streaming in), or MESSAGE.
`listening` is a flag on top of the state, true while the button is down, so nothing that finishes in
the background can overwrite it.

Button:
  hold (> tap_s)  ask a question (recording starts on press, so nothing is clipped)
  tap  (< tap_s)  next page: source 1..n (each scrolls if long) -> answer (scrolls if long) -> home.
                  While it is transcribing or searching: cancel, back to home. On a message: back to home.
                  While the answer is still being written the pages loop instead of going home.
  2 taps          home, from anywhere (the first tap acts as a single tap at once; the second, if it comes
                  within multi_tap_seconds, goes home)
  3 taps          history: past chats, newest first. There: tap = older, hold = open it, 2 taps = home.

While the button is held, the recording so far is transcribed every second or two and shown as it is heard.
"""
import argparse
import contextlib
import logging
import os
import sys
import threading
import time

import yaml

from . import phrases, ui
from .brains import AnswerModel, History, Library, SpeechToText
from .hardware_io import Recorder, SimButton, SimDisplay, SimRecorder, TapHoldButton

HERE = os.path.dirname(os.path.abspath(__file__))
log = logging.getLogger("lifegpt")
PATH_KEYS = (("stt", "whisper_bin"), ("stt", "model"), ("library", "folder"), ("sim", "frames_dir"), ("history", "file"))


def load_config(path):
    """Read config.yaml. Relative paths resolve against the config file's folder, ~ is the home folder."""
    with open(path) as f:
        cfg = yaml.safe_load(f)
    base = os.path.dirname(os.path.abspath(path))
    for section, key in PATH_KEYS:
        if key not in cfg.get(section, {}):
            continue
        p = os.path.expanduser(str(cfg[section][key]))
        cfg[section][key] = os.path.normpath(os.path.join(base, p))
    return cfg


class App:
    def __init__(self, cfg, sim=False, record_frames=None):
        self.cfg = cfg
        self.sim = sim
        # For filming: every frame that reaches the screen is also saved as a PNG named by the seconds since
        # the app started, so an editor can lay crisp frames over footage of the 2 inch panel
        self.record_dir = record_frames or cfg["display"].get("record_frames") or None
        if self.record_dir:
            self.record_dir = os.path.expanduser(self.record_dir)
            os.makedirs(self.record_dir, exist_ok=True)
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
        self.partial = ""              # what has been made out of the recording so far
        self.listen_id = 0             # +1 per press: a live transcription from an older press drops its result
        self._typed = (0, 0.0)         # (characters on screen, when that last grew): only the new end is typed out
        self.taps, self.last_tap = 0, 0.0
        self.pressed_at = 0.0          # when the button last went down
        self._reveal = None            # not None: the sources are in but the question is still being typed out
        self.hist_at = 0               # which past chat the history screen shows
        self._hist_item = None         # this turn's entry in the history, to add the answer to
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
        h = cfg.get("history", {})
        self.history = History(None if sim else h.get("file"), h.get("keep", 50))
        self.multi_tap_s = cfg["button"].get("multi_tap_seconds", 0.35)
        # A tap also starts a recording (so a hold loses nothing), but the screen only changes to "listening"
        # once the press has outlasted a tap: paging must not flash another screen in between.
        self.listen_delay = cfg["button"].get("listening_screen_after", 0.25)
        self.live = cfg["stt"].get("live", True) and hasattr(self.rec, "snapshot")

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
            if self.busy or self.fatal or self.state == "HISTORY":
                return
        self.rec.start()                       # first, so the start of the question isn't clipped
        with self.lock:
            self.listening = True
            self.pressed_at = time.monotonic()
            self.partial, self._typed = "", (0, 0.0)
            self.listen_id += 1
            lid = self.listen_id
        if self.live:
            threading.Thread(target=self._live, args=(lid,), daemon=True).start()

    def _live(self, lid):
        """While the button stays down: transcribe what has been recorded so far, again and again."""
        time.sleep(self.cfg["button"]["tap_seconds"] + 0.1)
        with self.lock:
            if not (self.listening and lid == self.listen_id):
                return                         # it was a tap
        self.llm.cancel()                      # a real hold: the old answer stops, whisper gets the cores
        done = 0.0
        while True:
            wav, dur = self.rec.snapshot()
            if dur < 1.0 or dur - done < 0.5:
                time.sleep(0.15)
            else:
                try:
                    text = self.stt.transcribe(wav, dur, live=True)
                except Exception:
                    return
                done = dur
                with self.lock:
                    if self.listening and lid == self.listen_id and text:
                        self.partial = text
            with self.lock:
                if not (self.listening and lid == self.listen_id):
                    return

    def on_tap(self):
        with self.lock:
            was_listening = self.listening
        if was_listening:
            self.rec.stop(keep=False)
        home, now = False, time.monotonic()
        with self.lock:
            self.listening = False
            if self.woke_on_press or self.fatal:
                return                         # this tap only woke the screen
            self._reveal = None                # a tap never waits for the typing
            self.taps = self.taps + 1 if now - self.last_tap < self.multi_tap_s else 1
            self.last_tap = now
            if self.taps >= 3:                 # third quick tap: the history (the second one went home)
                self.taps, self.last_tap = 0, 0.0
                if self.history.items:
                    self.state, self.hist_at = "HISTORY", 0
                else:
                    self.msg, self.state = ("No history yet", "Past questions are kept here once you have asked one."), "MESSAGE"
                return
            if self.taps == 2 or self.busy or self.state == "MESSAGE":
                home = True                    # second quick tap / cancel what is running / dismiss the message
            elif self.state == "RESULT":
                home = self._next_page()
            elif self.state == "HISTORY":
                self.hist_at = (self.hist_at + 1) % len(self.history.items)
            if home:
                self._go_home()
        if home:
            self.stt.cancel()
            self.llm.cancel()

    def _go_home(self):
        """Back to the home screen. Whatever is still running for the old question notices `turn` and stops."""
        self.turn += 1
        self.state, self.busy = "IDLE", False
        self.question, self.passages, self.answer_text, self.answer_note = "", [], "", ""
        self.answer_done = True
        self.page, self.screen, self.scroll, self.navigated = 0, 0, None, False

    def on_hold_end(self):
        with self.lock:
            if not self.listening:
                if self.state == "HISTORY" and not self.woke_on_press:
                    self._open_history()
                return
        wav, dur = self.rec.stop(keep=True)
        self.stt.cancel(live=True)
        with self.lock:
            self.listening = False
            if self.rec.error:
                log.error("mic: %s (check audio.device in config.yaml against `arecord -l`)", self.rec.error)
                self.msg = ("Mic problem", "The microphone is not answering. Check that it is plugged in, then ask again.")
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
        threading.Thread(target=self._pipeline, args=(turn, wav, dur), daemon=True).start()

    def _open_history(self):
        """Show a past chat as a finished result: its answer first, the sources a tap away."""
        it = self.history.items[self.hist_at % len(self.history.items)]
        self.turn += 1
        self.question, self.passages = it["q"], [dict(p) for p in it.get("passages", [])]
        self.answer_text, self.answer_done, self.answer_note = it.get("answer", ""), True, "from history"
        self.page, self.screen, self.scroll = (len(self.passages) if self.answer_text else 0), 0, 0
        self.navigated, self.state = False, "RESULT"

    def _next_page(self):
        """Advance one page. Returns True when the tap was on the last page of a finished result: go home.
        The end of the answer is only the last page once the user has paged this turn; if the answer just
        arrived under them, the first tap still goes to the sources."""
        toured, self.navigated = self.navigated, True
        n = len(self.passages)
        if self.page < n:                      # on a source card: page down it, then on to the next
            if self.screen < self._card_screens() - 1:
                self.screen += 1
                return False
            self.page, self.screen = self.page + 1, 0
            if self.page == n:
                if self.answer_text:
                    self.scroll = 0 if self.answer_done else None
                elif self.answer_done:
                    return True                # no answer to show: the last source was the last page
                else:
                    self.page = 0
            return False
        if self.answer_done:                   # on the answer: page down until the end is on screen
            lines, per_page = ui.answer_layout(self.answer_text)
            last = max(0, len(lines) - per_page)
            at = last if self.scroll is None else min(self.scroll, last)
            if at < last:
                self.scroll = min(at + per_page - 1, last)
                return False
            if toured:
                return True
        self.page, self.scroll = 0, None       # still writing, or the first tap on a fresh answer: to the sources
        return False

    def _last_page(self):
        """True when the next tap goes home."""
        n = len(self.passages)
        if not self.answer_done:
            return False
        if self.page < n:
            return self.page == n - 1 and self.screen >= self._card_screens() - 1 and not self.answer_text
        lines, per_page = ui.answer_layout(self.answer_text)
        last = max(0, len(lines) - per_page)
        return self.navigated and (last if self.scroll is None else min(self.scroll, last)) >= last

    def _card_screens(self):
        return len(ui.source_layout(self.passages[self.page % len(self.passages)])[1])

    # ------------------------------------------------------------ pipeline
    def _pipeline(self, turn, wav, dur=None):
        # `busy` blocks new questions until the sources are up, so `turn` can only go stale while streaming.
        try:
            t0 = time.monotonic()
            q = self.stt.transcribe(wav, dur)
            log.info("q%d heard %r (%.1f s of audio, %.1f s)", turn, q, dur or 0, time.monotonic() - t0)
            if not q:
                self._message("Didn't catch that", "Hold the button and speak a bit closer to the mic.", turn)
                return
            with self.lock:
                if turn != self.turn:          # cancelled while transcribing
                    return
                self.question, self.state = q, "SEARCHING"
            asked = phrases.parse(q)
            if asked:
                self._translate(turn, q, *asked)
                return
            t0 = time.monotonic()
            hits = self.lib.search(q, k=self.cfg["library"]["top_k"])
            log.info("q%d found %s (%.1f s)", turn, [h["title"] for h in hits], time.monotonic() - t0)
            if not hits:
                self._message("Not in the library", f"I heard: “{q}”. Try other words.", turn)
                return
            llm_up = self.llm.available()
            with self.lock:
                if turn != self.turn:          # cancelled while searching
                    return
                self._hist_item = item = self.history.add(q, hits)
                self._reveal = 0.0 if self.live else None
                self.passages, self.page, self.screen, self.scroll, self.navigated = hits, 0, 0, None, False
                self.answer_text, self.answer_done = "", not llm_up
                self.answer_note = "no answer model" if hits and not llm_up else ""
                self.state, self.busy = "RESULT", False
                self.last_input = time.monotonic()
        except Exception as e:  # never leave the device stuck on a spinner
            log.exception("q%d failed", turn)
            self._message("Something broke", str(e)[:160], turn)
            return
        if llm_up:
            self._stream_answer(turn, q, hits, item)

    def _translate(self, turn, q, phrase, lang):
        """'How do I say X in German?' The phrasebook's own sentence if it has one; else the answer model, with
        a warning on the card that nobody checked it. phrase None = show the whole phrasebook for that language."""
        row = phrases.lookup(phrase) if phrase else None
        if phrase is None:
            cards, note = phrases.book(lang), "phrasebook"
        elif row:
            cards, note = [phrases.card(row, lang)], "phrasebook"
        elif self.llm.available():
            cards, note = [{"label": lang, "title": phrase, "section": f"into {lang.capitalize()}",
                            "warnings": ["Machine translation. Nobody checked it: it may be wrong."], "text": ""}], ""
        else:
            self._message("Not in the phrasebook", f"I heard: “{q}”. The phrasebook has everyday emergency sentences.", turn)
            return
        log.info("q%d translation into %s: %s", turn, lang, "phrasebook" if note else "answer model")
        with self.lock:
            if turn != self.turn:
                return
            self.passages, self.page, self.screen, self.scroll, self.navigated = cards, 0, 0, None, False
            self.answer_text, self.answer_done, self.answer_note = "", bool(note), note
            self._hist_item = item = self.history.add(q, cards[:1] if phrase else [])
            self._reveal = 0.0 if self.live else None
            self.state, self.busy = "RESULT", False
            self.last_input = time.monotonic()
        if not note:
            self._stream_answer(turn, q, cards, item, tokens=lambda: self.llm.translate(phrase, lang))

    def _stream_answer(self, turn, q, hits, item=None, tokens=None):
        failed = False
        with self.lock:
            if turn != self.turn:              # a new question came in between the sources and here
                return
        try:
            with contextlib.closing(tokens() if tokens else self.llm.stream(q, hits)) as toks:   # closing() drops the connection
                for tok in toks:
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
            if item is not None and self.answer_text:
                self.history.set_answer(item, self.answer_text)

    def _show_answer_unless_navigated(self):
        if not self.navigated and self.page == 0:
            self.page, self.scroll = len(self.passages), None

    def _message(self, title, body, turn=None):
        with self.lock:
            if turn is not None and turn != self.turn:     # that question was cancelled: say nothing
                return
            self.msg = (title, body)
            self.state, self.busy = "MESSAGE", False
            self.last_input = time.monotonic()

    # ------------------------------------------------------------ render loop
    def frame(self, t):
        if self.fatal:
            return ui.message(*self.fatal)
        s = self.state
        if self.listening and time.monotonic() - self.pressed_at >= self.listen_delay:
            return ui.listening(self.rec.levels or [0], self._type(self.partial, t), t=t)
        if s == "TRANSCRIBING":
            return ui.working("transcribing", self._type(self.partial, t), t=t)
        if s == "SEARCHING":
            return ui.working("searching", self._type(self.question, t), t=t, note="offline library")
        if s == "HISTORY":
            return ui.history(self.history.items, self.hist_at)
        if s == "MESSAGE":
            return ui.message(*self.msg, footer="tap → home  ·  hold → ask again")
        if s == "RESULT" and self._reveal is not None:
            # Search is quicker than the typing: let the question finish appearing, hold it a beat, then the sources
            shown = self._type(self.question, t)
            if len(shown) == len(self.question) and not self._reveal:
                self._reveal = t + 0.6
            if not self._reveal or t < self._reveal:
                return ui.working("searching", shown, t=t, note="offline library")
            self._reveal = None
        if s == "RESULT":
            if self.passages and self.page >= len(self.passages) and self.answer_text:
                return ui.answer(self.answer_text, scroll=self.scroll, done=self.answer_done, home=self._last_page())[0]
            if self.answer_note:
                status = self.answer_note
            elif not self.answer_done:
                status = "reading" + "." * (1 + int(t * 3) % 3) if not self.answer_text else "writing…"
            else:
                status = "answer ready" if self.answer_text else ""
            more = bool(self.passages) and self.screen < self._card_screens() - 1
            tap = "tap → more" if more else "tap → home" if self._last_page() else "tap → next"
            return ui.sources(self.passages, self.page, screen=self.screen,
                              footer=tap + "  ·  hold → ask", status=status)
        return ui.idle(t=t)

    def _type(self, target, t, rate=45):
        """The transcript as it should look now. Only the new end is typed in, at `rate` characters a second.
        It never starts over: when whisper changes its mind about earlier words (it does, every pass), they
        are swapped where they stand."""
        count, since = self._typed
        n = int((t - since) * rate)
        if n > 0 or t < since:
            count, since = count + max(n, 0), t
        count = min(count, len(target))
        self._typed = (count, since)
        return target[:count]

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
            if self.record_dir:
                img.save(os.path.join(self.record_dir, f"{t:010.3f}.png"))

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
    ap.add_argument("--record-frames", metavar="DIR", help="also save every frame shown as DIR/<seconds>.png (for filming)")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    try:
        app = App(load_config(a.config), sim=a.sim, record_frames=a.record_frames)
    except FileNotFoundError as e:
        sys.exit(f"lifegpt: {e}")
    app.run()


if __name__ == "__main__":
    main()
