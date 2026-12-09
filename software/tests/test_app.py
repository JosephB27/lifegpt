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
        with mock.patch.object(ui, "sources", side_effect=lambda items, page, footer, screen, status: footer + "|" + status):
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
        self.finish(s, LONG * 16)                           # several screens, whatever the font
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
        self.assertEqual((a.state, a.passages, a.answer_text), ("IDLE", [], ""))   # -> home, the result is gone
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
        self.assertIn("tap → next", self.footer())                                  # last screen of this card
        self.tap()
        self.assertEqual((a.page, a.screen), (1, 0))
        self.tap()                                                                  # short cards: one tap each
        self.assertEqual((a.page, self.footer()), (2, "tap → home  ·  hold → ask|no answer model"))
        self.tap()                                                                  # past the last page: home
        self.assertEqual(a.state, "IDLE")
        self.ask()                                                                  # a new question starts at the top
        self.assertEqual((a.page, a.screen), (0, 0))

    def footer(self):
        with mock.patch.object(ui, "sources", side_effect=lambda items, page, footer, screen, status: footer + "|" + status):
            return self.app.frame(0)

    def test_llm_offline_stays_on_sources(self):
        a = self.app
        a.llm.up = False
        self.ask()
        self.assertEqual((a.state, a.page, a.answer_done, a.llm.streams), ("RESULT", 0, True, []))
        self.assertEqual([self.tap() or a.page for _ in range(2)], [1, 2])
        self.tap()
        self.assertEqual((a.state, a.passages), ("IDLE", []))
        self.tap()                                          # a tap on the home screen does nothing
        self.assertEqual(a.state, "IDLE")

    def test_nothing_found(self):
        a = self.app
        a.stt.text = "zzzz qqqq"
        self.ask()
        self.assertEqual((a.state, a.msg[0], a.busy, a.llm.streams), ("MESSAGE", "Not in the library", False, []))
        self.assertIn("zzzz qqqq", a.msg[1])                # it says what it heard
        a.frame(0)
        self.tap()                                          # not a dead end: a tap goes home
        self.assertEqual(a.state, "IDLE")
        a.frame(0)


class Messages(AppCase):
    def test_empty_transcript_then_tap_dismisses(self):
        a = self.app
        a.stt.text = ""
        self.ask()
        self.assertEqual((a.state, a.msg[0]), ("MESSAGE", "Didn't catch that"))
        self.tap()
        self.assertEqual(a.state, "IDLE")

    def test_tap_on_a_message_goes_home_even_over_old_results(self):
        a = self.app
        self.finish(self.ask())
        a.stt.text = ""
        self.ask()
        self.assertEqual(a.state, "MESSAGE")
        self.tap()
        self.assertEqual((a.state, a.passages), ("IDLE", []))

    def test_mic_error_is_shown(self):
        a = self.app
        a.rec.fail = "audio open error: No such file or directory"
        self.hold()
        self.assertEqual((a.state, a.msg[0], a.turn, a.busy), ("MESSAGE", "Mic problem", 0, False))
        self.assertIn("plugged in", a.msg[1])                # plain words on the screen; the raw error goes to the log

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

    def test_hold_is_ignored_while_working_and_a_tap_cancels(self):
        a = self.app
        a.stt.gate.clear()
        self.hold()
        self.assertEqual((a.state, a.busy), ("TRANSCRIBING", True))
        self.hold()                                         # no second question on top of the first
        self.assertEqual((a.turn, a.state, a.listening, a.rec.running), (1, "TRANSCRIBING", False, False))
        self.tap()                                          # cancel
        self.assertEqual((a.state, a.busy, a.stt.cancels), ("IDLE", False, 1))
        a.stt.gate.set()                                    # the old transcription comes back late
        time.sleep(0.3)
        self.assertEqual((a.state, a.passages, a.question), ("IDLE", [], ""))
        self.finish(self.ask())                             # and the next question works
        self.assertEqual((a.state, len(a.passages)), ("RESULT", 3))

    def test_answer_end_goes_to_sources_first_and_home_after_the_tour(self):
        a = self.app
        self.finish(self.ask(), LONG)
        self.assertEqual(self.where(), (3, None))           # the answer arrived under the user
        self.assertIn("tap = sources", self.answer_footer())
        self.tap()
        self.assertEqual((a.state, a.page), ("RESULT", 0))
        for _ in range(3):
            self.tap()
        self.assertEqual(a.page, 3)
        while not a._last_page():
            self.tap()
        self.assertIn("tap = home", self.answer_footer())
        self.tap()
        self.assertEqual(a.state, "IDLE")

    def test_two_quick_taps_go_home_and_a_third_opens_the_history(self):
        a = self.app
        self.finish(self.ask(), "Boil it [1].")
        a.stt.text = "how do I splint an arm water"
        self.finish(self.ask(), "Pad it [1].")
        a.multi_tap_s = 5                                   # every tap from here on counts as quick
        self.tap()                                          # 1: acts at once, as a single tap
        self.assertEqual((a.state, a.page), ("RESULT", 0))
        self.tap()                                          # 2: home
        self.assertEqual((a.state, a.passages), ("IDLE", []))
        self.tap()                                          # 3: history, newest first
        self.assertEqual((a.state, a.hist_at, [it["q"] for it in a.history.items]),
                         ("HISTORY", 0, ["how do I splint an arm water", "how do I purify creek water"]))
        a.frame(0)
        a.multi_tap_s = 0
        self.tap()                                          # in the history a tap is the next, older chat
        self.assertEqual((a.state, a.hist_at), ("HISTORY", 1))
        self.hold()                                         # hold opens it: no recording, no new question
        self.assertEqual((a.state, a.question, a.answer_text, a.page, a.turn > 2, a.rec.running),
                         ("RESULT", "how do I purify creek water", "Boil it [1].", 3, True, False))
        self.assertEqual(len(a.history.items), 2)
        a.frame(0)

    def test_three_taps_with_no_history_says_so(self):
        a = self.app
        a.multi_tap_s = 5
        for _ in range(3):
            self.tap()
        self.assertEqual((a.state, a.msg[0]), ("MESSAGE", "No history yet"))

    def test_history_survives_a_restart(self):
        path = os.path.join(self.tmp.name, "h", "history.json")
        h = app_mod.History(path, keep=2)
        for q in ("one", "two", "three"):
            h.set_answer(h.add(q, [{"title": "T", "text": "x", "score": 1.0}]), "answer to " + q)
        again = app_mod.History(path, keep=2)
        self.assertEqual([(it["q"], it["answer"]) for it in again.items], [("three", "answer to three"), ("two", "answer to two")])
        self.assertEqual(again.items[0]["passages"], [{"title": "T", "text": "x"}])
        with open(path, "w") as f:
            f.write("{not json")
        self.assertEqual(app_mod.History(path).items, [])  # a damaged file does not stop the app

    def test_transcript_only_types_the_new_end_and_never_starts_over(self):
        a = self.app
        self.assertEqual(a._type("how do I", 0.0), "")
        self.assertEqual(a._type("how do I", 0.1), "how ")              # 45 characters a second
        self.assertEqual(a._type("how do I purify", 1.0), "how do I purify")
        self.assertEqual(a._type("How to purify water", 1.0), "How to purify w")   # whisper changed its mind: swapped in place
        self.assertEqual(a._type("How to purify water", 1.05), "How to purify wat")
        self.assertEqual(a._type("Hi", 1.1), "Hi")

    def test_the_question_finishes_typing_before_the_sources_take_the_screen(self):
        a = self.app
        a.llm.up = False
        self.ask()
        a._reveal, a._typed = 0.0, (5, 0.0)                 # as with live transcription: 5 characters shown so far
        working = lambda t: a.frame(t).tobytes() == ui.working("searching", a.question[:a._typed[0]], t=t, note="offline library").tobytes()
        self.assertTrue(working(0.1))                       # still typing
        self.assertTrue(working(2.0))                       # all there: held for a beat
        self.assertEqual(a._typed[0], len(a.question))
        self.assertTrue(working(2.5))
        self.assertEqual(a.frame(2.7).tobytes(), ui.sources(a.passages, 0, footer="tap → next  ·  hold → ask", status="no answer model").tobytes())
        a._reveal = 0.0
        self.tap()                                          # a tap does not wait for it
        self.assertEqual((a._reveal, a.page), (None, 1))

    def test_a_tap_does_not_flash_the_listening_screen(self):
        a = self.app
        a.llm.up = False
        self.ask()
        a.listen_delay = 0.25
        before = a.frame(0).tobytes()
        a.on_press()                                        # the button goes down: recording, but the page stays
        self.assertTrue(a.listening)
        self.assertEqual(a.frame(0).tobytes(), before)
        a.pressed_at -= 0.3                                 # still down after a tap's length: now it is a hold
        self.assertEqual(a.frame(0).tobytes(), ui.listening([0]).tobytes())
        a.on_tap()

    def test_a_warning_is_not_split_across_two_screens(self):
        it = {"title": "Bleeding", "section": "First aid", "text": "Press on it. " * 40,
              "warnings": ["Short one.", "A long warning that needs several lines on this small screen, " * 3, "Last one."]}
        _, screens = ui.source_layout(it)
        for scr in screens:
            warn = [ln for ln, colour in scr if colour == ui.WARN]
            self.assertFalse(warn and warn[0].startswith("\t"), "a screen starts in the middle of a warning")
        flat = [ln for scr in screens for ln, _ in scr]
        self.assertEqual(sum(ln.startswith("! ") for ln in flat), 3)

    def test_phrasebook_translation_needs_no_model_and_no_search(self):
        a = self.app
        a.stt.text = "How do I say I need a doctor in German?"
        self.ask()
        self.assertEqual((a.state, a.answer_done, a.answer_note, a.llm.streams), ("RESULT", True, "phrasebook", []))
        self.assertEqual(a.passages, [{"label": "german", "title": "Ich brauche einen Arzt.", "section": "I need a doctor.",
                                       "text": "Spanish: Necesito un médico.\nFrench: J'ai besoin d'un médecin."}])
        a.frame(0)
        self.tap()                                          # one card, no answer page: the next tap is home
        self.assertEqual(a.state, "IDLE")
        self.assertEqual(a.history.items[0]["passages"][0]["title"], "Ich brauche einen Arzt.")

    def test_other_sentences_go_to_the_model_with_a_warning(self):
        a = self.app
        a.stt.text = "translate the bridge is closed into French"
        s = self.ask()
        self.assertEqual(a.llm.translations, [("the bridge is closed", "french")])
        self.assertIn("Machine translation", a.passages[0]["warnings"][0])
        self.finish(s, "Le pont est fermé.")
        self.assertEqual((a.answer_text, a.page, a.history.items[0]["answer"]), ("Le pont est fermé.", 1, "Le pont est fermé."))
        a.llm.up = False                                    # no model: say so instead of guessing
        a.stt.text = "how do I say the bridge is closed in Spanish"
        self.ask()
        self.assertEqual((a.state, a.msg[0]), ("MESSAGE", "Not in the phrasebook"))

    def test_asking_for_a_language_opens_its_phrasebook(self):
        a = self.app
        a.stt.text = "teach me some Spanish phrases"
        self.ask()
        self.assertEqual((a.state, len(a.passages), a.passages[0]["title"]), ("RESULT", len(app_mod.phrases.PHRASES), "¡Ayuda!"))
        a.frame(0)

    def test_what_counts_as_a_translation_request(self):
        parse, lookup = app_mod.phrases.parse, app_mod.phrases.lookup
        self.assertEqual(parse("How do I say I need help in German?"), ("I need help", "german"))
        self.assertEqual(parse("What's the Spanish word for water?"), ("water", "spanish"))
        self.assertEqual(parse("In French, how do you say thank you"), ("thank you", "french"))
        self.assertEqual(parse("Translate where is the hospital to german."), ("where is the hospital", "german"))
        self.assertEqual(parse("translate this to French, where is the washroom?"), ("where is the washroom", "french"))
        self.assertEqual(parse("german phrases"), (None, "german"))
        self.assertIsNone(parse("how do I purify creek water"))
        self.assertIsNone(parse("how do I treat German measles"))
        self.assertEqual(lookup("where's the hospital")[3], "Wo ist das Krankenhaus?")
        self.assertEqual(lookup("water")[1], "Agua.")
        self.assertEqual(lookup("i need some water")[3], "Ich brauche Wasser.")
        self.assertEqual(lookup("I need food")[2], "J'ai besoin de nourriture.")
        self.assertIsNone(lookup("the bridge is closed"))
        self.assertEqual({len(r) for r in app_mod.phrases.PHRASES}, {4})

    def answer_footer(self):
        with mock.patch.object(ui, "answer", side_effect=lambda text, scroll, done, home: ["tap = home" if home else "tap = sources"]):
            return self.app.frame(0)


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

    def test_record_frames_saves_each_frame_that_reaches_the_screen(self):
        a = self.app
        a.record_dir = os.path.join(self.tmp.name, "rec")
        os.makedirs(a.record_dir)
        a.stt.text = ""
        self.ask()                                          # a static message screen
        for t in (1.0, 1.5, 2.0):
            a.tick(t)
        self.tap()                                          # home: a new frame
        a.tick(3.25)
        self.assertEqual(sorted(os.listdir(a.record_dir)), ["000001.000.png", "000003.250.png"])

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
