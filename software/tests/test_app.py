"""State machine tests: the real App against a tiny library, with fake button/mic/STT/LLM/screen.
Run from software/:  python3 -m unittest discover tests"""
import os
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

from helpers import FakeButton, FakeDisplay, FakeRecorder, make_app, make_config, wait_for

from lifegpt import app as app_mod
from lifegpt import ui

LONG = "Boil the water for one full minute, three above 2000 m [1]. "   # 60 chars, > the 40-char switch


class AppCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = make_app(self.tmp.name)

    def hold(self):
        self.app.on_press()
        self.app.on_hold_end()

    def tap(self):
        self.app.on_press()
        self.app.on_tap()

    def ask(self):
        """Hold, release, wait for the sources. Returns the token queue of this question's answer stream."""
        n = len(self.app.llm.streams)
        self.hold()
        self.assertTrue(wait_for(lambda: self.app.state in ("RESULT", "MESSAGE") and not self.app.busy))
        with self.app.lock:                                 # let the pipeline finish its state update
            streaming = self.app.state == "RESULT" and not self.app.answer_done
        if streaming:
            self.assertTrue(wait_for(lambda: len(self.app.llm.streams) > n))
            return self.app.llm.streams[-1]

    def finish(self, s, *tokens):
        for tok in tokens + (None,):
            s.put(tok)
        self.assertTrue(wait_for(lambda: self.app.answer_done))
        with self.app.lock:                                 # let the stream thread finish its state update
            pass

    def go_idle(self):
        with self.app.lock:
            self.app.last_input -= 200                      # longer than sleep_after_s

    def where(self):
        return self.app.page, self.app.scroll


class Streaming(AppCase):
    def test_sources_first_then_answer_appears_while_streaming(self):
        s = self.ask()
        a = self.app
        self.assertEqual((a.state, a.page, len(a.passages)), ("RESULT", 0, 3))
        self.assertFalse(a.answer_done)
        s.put("Boil it. ")                                  # too short to steal the screen from the sources
        self.assertTrue(wait_for(lambda: a.answer_text))
        self.assertEqual(a.page, 0)
        s.put(LONG)
        self.assertTrue(wait_for(lambda: a.page == 3))      # now showing the answer, still streaming
        self.assertFalse(a.answer_done)
        self.assertEqual(a.frame(0).tobytes(), ui.answer(a.answer_text, scroll=None, done=False)[0].tobytes())
        self.finish(s)
        self.assertEqual(a.page, 3)

    def test_a_tap_during_streaming_is_not_overridden(self):
        s = self.ask()
        self.tap()
        self.assertEqual(self.app.page, 1)
        self.finish(s, LONG)
        self.assertEqual(self.app.page, 1)                  # stayed on the card the user chose
        self.assertIn("answer ready", self.footer())

    def footer(self):
        a = self.app
        with mock.patch.object(ui, "sources", side_effect=lambda items, page, footer, screen: footer):
            return a.frame(0)

    def test_short_answer_shows_when_it_finishes(self):
        s = self.ask()
        self.finish(s, "Not in the library.")               # under 40 chars
        self.assertEqual(self.app.page, 3)

    def test_second_question_mid_answer_replaces_the_first(self):
        a = self.app
        s1 = self.ask()
        s1.put(LONG)
        self.assertTrue(wait_for(lambda: a.page == 3))
        a.stt.text = "how do I treat giardia"
        a.on_press()
        self.assertTrue(a.listening and a.rec.running)
        self.assertEqual(a.frame(0).tobytes(), ui.listening([0]).tobytes())
        s1.put("old ")                                      # the old answer keeps arriving while the button is down
        a.stt.gate.clear()
        a.on_hold_end()
        self.assertFalse(a.rec.running)                     # the mic is not left recording
        self.assertTrue(wait_for(lambda: a.llm.closed == 1))   # old request dropped before whisper even finishes
        self.assertEqual(a.state, "TRANSCRIBING")
        a.stt.gate.set()
        self.assertTrue(wait_for(lambda: a.state == "RESULT" and not a.busy and len(a.llm.streams) == 2))
        self.assertEqual((a.question, a.page, a.answer_text), ("how do I treat giardia", 0, ""))
        self.finish(a.llm.streams[1], LONG)
        self.assertEqual(a.answer_text, LONG)
        self.assertEqual((len(a.passages), a.page), (1, 1))  # one hit for giardia, and the new answer is up

    def test_late_tokens_from_the_old_question_are_dropped(self):
        a = self.app
        a.llm.cancel_works = False                          # say the hang-up got lost
        s1 = self.ask()
        s1.put(LONG)
        self.assertTrue(wait_for(lambda: a.page == 3))
        a.stt.text = "how do I treat giardia"
        self.ask()
        s1.put("stale ")
        self.assertTrue(wait_for(lambda: a.llm.closed == 1))   # the old stream stops itself on its next token
        self.assertEqual((a.question, a.answer_text, a.answer_done), ("how do I treat giardia", "", False))
        self.finish(a.llm.streams[1], LONG)
        self.assertEqual(a.answer_text, LONG)

    def test_stream_error_keeps_the_sources(self):
        s = self.ask()
        s.put(RuntimeError("connection reset"))
        self.assertTrue(wait_for(lambda: self.app.answer_done))
        self.assertEqual((self.app.state, self.app.page), ("RESULT", 0))
        self.assertIn("answer failed", self.footer())

    def test_stream_error_keeps_a_partial_answer(self):
        s = self.ask()
        s.put(LONG)
        s.put(RuntimeError("connection reset"))
        self.assertTrue(wait_for(lambda: self.app.answer_done))
        self.assertEqual((self.app.page, self.app.answer_text), (3, LONG + " … [answer cut off]"))


class Paging(AppCase):
    def test_every_tap_does_something_and_the_whole_answer_is_reachable(self):
        a = self.app
        s = self.ask()
        self.finish(s, LONG * 12)                           # several screens
        lines, per_page = ui.answer_layout(a.answer_text)
        last = len(lines) - per_page
        self.assertGreater(last, per_page)
        self.assertEqual(self.where(), (3, None))           # following the end of the answer
        seen, tops = [self.where()], set()
        for _ in range(4 + last):
            self.tap()
            self.assertNotEqual(self.where(), seen[-1], f"dead tap after {seen}")
            seen.append(self.where())
            if a.page == 3:
                tops.add(a.scroll)
            if len(seen) > 2 and self.where() == (0, None):
                break
        self.assertEqual(seen[1:4], [(0, None), (1, None), (2, None)])      # end of answer -> sources 1, 2, 3
        self.assertEqual(seen[4], (3, 0))                                   # -> top of the answer
        self.assertIn(last, tops)                                           # -> paged down to the last line
        self.assertEqual(seen[-1], (0, None))                               # -> back to source 1
        shown = set()
        for top in tops:
            shown.update(range(top, top + per_page))
        self.assertEqual(shown, set(range(len(lines))))                     # no line was skipped

    def test_long_source_card_pages_down_before_the_next_card(self):
        a = self.app
        a.llm.up = False
        self.ask()
        a.passages[0]["warnings"] = ["Use a tourniquet only as a last resort, when nothing else stops it."] * 5
        a.passages[0]["text"] = "\n".join(f"• Step {i}: press hard on the wound and keep pressing." for i in range(30))
        title, screens = ui.source_layout(a.passages[0])
        self.assertGreater(len(screens), 3)
        flat = [ln for s in screens for ln, _ in s]
        self.assertEqual(sum(ln.startswith("! ") for ln in flat), 3)                # 3 warnings at most, in full
        self.assertEqual(sum(ln.startswith("• Step") for ln in flat), 30)           # and every line of the passage
        frames = [a.frame(0).tobytes()]
        for i in range(1, len(screens)):
            self.tap()
            self.assertEqual((a.page, a.screen), (0, i))
            frames.append(a.frame(0).tobytes())
        self.assertEqual(len(set(frames)), len(screens))                            # every tap changed the screen
        self.assertIn("tap = next", self.footer())                                  # last screen of this card
        self.tap()
        self.assertEqual((a.page, a.screen), (1, 0))
        self.assertEqual([self.tap() or a.page for _ in range(2)], [2, 0])          # short cards: one tap each
        self.assertIn("tap = more", self.footer())
        self.tap()
        self.ask()                                                                  # a new question starts at the top
        self.assertEqual((a.page, a.screen), (0, 0))

    def footer(self):
        with mock.patch.object(ui, "sources", side_effect=lambda items, page, footer, screen: footer):
            return self.app.frame(0)

    def test_llm_offline_stays_on_sources(self):
        a = self.app
        a.llm.up = False
        self.ask()
        self.assertEqual((a.state, a.page, a.answer_done, a.llm.streams), ("RESULT", 0, True, []))
        self.assertEqual([self.tap() or a.page for _ in range(4)], [1, 2, 0, 1])

    def test_nothing_found(self):
        a = self.app
        a.stt.text = "zzzz qqqq"
        self.ask()
        self.assertEqual((a.state, a.passages, a.answer_done, a.llm.streams), ("RESULT", [], True, []))
        a.frame(0)
        self.tap()
        a.frame(0)


class Messages(AppCase):
    def test_empty_transcript_then_tap_dismisses(self):
        a = self.app
        a.stt.text = ""
        self.ask()
        self.assertEqual((a.state, a.msg[0]), ("MESSAGE", "Didn't catch that"))
        self.tap()
        self.assertEqual(a.state, "IDLE")

    def test_message_over_old_results_returns_to_them(self):
        a = self.app
        self.finish(self.ask())
        a.stt.text = ""
        self.ask()
        self.assertEqual(a.state, "MESSAGE")
        self.tap()
        self.assertEqual((a.state, len(a.passages)), ("RESULT", 3))

    def test_mic_error_is_shown(self):
        a = self.app
        a.rec.fail = "audio open error: No such file or directory"
        self.hold()
        self.assertEqual((a.state, a.msg[0], a.turn, a.busy), ("MESSAGE", "Mic problem", 0, False))
        self.assertIn("audio open error", a.msg[1])

    def test_pipeline_crash_is_shown_not_a_spinner(self):
        a = self.app
        a.lib = None                                        # search will raise
        self.ask()
        self.assertEqual((a.state, a.msg[0], a.busy), ("MESSAGE", "Something broke", False))

    def test_short_hold_is_ignored(self):
        a = self.app
        a.rec.dur = 0.2
        self.hold()
        self.assertEqual((a.state, a.turn, a.listening, a.rec.running), ("IDLE", 0, False, False))

    def test_press_is_ignored_while_working(self):
        a = self.app
        a.stt.gate.clear()
        self.hold()
        self.assertEqual((a.state, a.busy), ("TRANSCRIBING", True))
        self.hold()
        self.tap()
        self.assertEqual((a.turn, a.listening, a.rec.running), (1, False, False))
        a.stt.gate.set()
        self.assertTrue(wait_for(lambda: a.state == "RESULT"))


class Screen(AppCase):
    def test_sleeps_once_and_a_press_wakes_without_paging(self):
        a = self.app
        self.finish(self.ask())
        a.tick(0)
        self.assertEqual(a.display.shows, 1)
        self.go_idle()
        a.tick(0)
        a.tick(0)
        self.assertEqual((a.asleep, a.display.sleeps, a.display.shows), (True, 1, 1))
        self.tap()                                          # this tap only wakes the screen
        self.assertEqual(a.page, 0)
        a.tick(0)
        self.assertEqual((a.asleep, a.display.wakes, a.display.shows), (False, 1, 2))
        self.tap()
        self.assertEqual(a.page, 1)

    def test_hold_from_sleep_asks_straight_away(self):
        a = self.app
        self.go_idle()
        a.tick(0)
        self.assertTrue(a.asleep)
        self.ask()
        self.assertEqual((a.state, a.turn), ("RESULT", 1))

    def test_stays_awake_while_the_answer_streams(self):
        a = self.app
        s = self.ask()
        self.go_idle()
        a.tick(0)
        self.assertEqual((a.asleep, a.display.sleeps), (False, 0))
        self.finish(s)

    def test_unchanged_frame_is_not_resent(self):
        a = self.app
        a.stt.text = ""
        self.ask()                                          # a static message screen
        for _ in range(5):
            a.tick(0)
        self.assertEqual(a.display.shows, 1)

    def test_display_is_only_touched_by_tick(self):
        a = self.app
        self.finish(self.ask(), LONG)
        self.tap()
        d = a.display
        self.assertEqual((d.shows, d.sleeps, d.wakes), (0, 0, 0))


class Startup(unittest.TestCase):
    def test_load_config_resolves_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = make_config(tmp)
            cfg["stt"]["whisper_bin"] = "~/whisper.cpp/build/bin/whisper-cli"
            cfg["stt"]["model"] = "/abs/ggml-tiny.en.bin"
            cfg["library"]["folder"] = "../data"
            cfg["sim"]["frames_dir"] = "sim_frames"
            import yaml
            path = os.path.join(tmp, "software", "config.yaml")
            os.makedirs(os.path.dirname(path))
            with open(path, "w") as f:
                yaml.safe_dump(cfg, f)
            got = app_mod.load_config(path)
            real = os.path.dirname(os.path.abspath(path))
            self.assertEqual(got["stt"]["whisper_bin"], os.path.expanduser("~/whisper.cpp/build/bin/whisper-cli"))
            self.assertEqual(got["stt"]["model"], "/abs/ggml-tiny.en.bin")
            self.assertEqual(got["library"]["folder"], os.path.join(os.path.dirname(real), "data"))
            self.assertEqual(got["sim"]["frames_dir"], os.path.join(real, "sim_frames"))

    def test_shipped_config_loads_and_points_at_the_repo_data_folder(self):
        from helpers import REPO, SOFTWARE
        cfg = app_mod.load_config(os.path.join(SOFTWARE, "config.yaml"))
        self.assertEqual(cfg["library"]["folder"], os.path.join(REPO, "data"))
        with open(os.path.join(SOFTWARE, "config.yaml")) as f:
            self.assertNotIn("/home/", f.read())            # no user name baked in

    def test_sim_without_a_library_fails_with_instructions(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(app_mod, "SimButton", FakeButton):
            with self.assertRaises(FileNotFoundError) as e:
                app_mod.App(make_config(tmp), sim=True)
            self.assertIn("gunzip", str(e.exception))
            self.assertFalse(os.path.exists(os.path.join(tmp, "field_archive.db")))

    def test_device_without_a_library_says_so_on_screen(self):
        fake_lcd = types.ModuleType("lifegpt.st7789")
        fake_lcd.ST7789 = FakeDisplay
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(sys.modules, {"lifegpt.st7789": fake_lcd}), \
                mock.patch.object(app_mod, "TapHoldButton", FakeButton), \
                mock.patch.object(app_mod, "Recorder", FakeRecorder):
            a = app_mod.App(make_config(tmp), sim=False)
            self.assertEqual(a.fatal[0], "No library")
            a.on_press()
            a.on_hold_end()
            self.assertEqual((a.listening, a.rec.running, a.turn), (False, False, 0))
            a.tick(0)
            self.assertEqual(a.display.shows, 1)
            a.last_input = time.monotonic() - 200
            a.tick(0)                                       # sleeps like any idle screen; a press wakes it
            self.assertEqual(a.display.sleeps, 1)


if __name__ == "__main__":
    unittest.main()
