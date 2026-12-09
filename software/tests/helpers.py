"""Shared test fixtures: a 3-entry library, and fakes for the mic, STT, LLM and screen."""
import json
import os
import queue
import sqlite3
import sys
import threading
import time
from unittest import mock

SOFTWARE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPO = os.path.dirname(SOFTWARE)
sys.path.insert(0, SOFTWARE)

TITLES = ("Water purification", "Boiling water", "Giardia")


def make_library(folder, meta=()):
    """Same schema as data/build_field_archive.py, three entries about water."""
    con = sqlite3.connect(os.path.join(folder, "field_archive.db"))
    con.executescript("""
    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE entries(id INTEGER PRIMARY KEY, slug TEXT, title TEXT, category TEXT, kind TEXT, summary TEXT,
      warnings TEXT, keywords TEXT, importance INTEGER, priority REAL, source_title TEXT, source_url TEXT, license TEXT);
    CREATE TABLE chunks(id INTEGER PRIMARY KEY, entry_id INTEGER, ord INTEGER, section TEXT, text TEXT,
      words INTEGER, priority REAL);
    CREATE VIRTUAL TABLE chunks_fts USING fts5(title, section, text, keywords, tokenize='porter unicode61');
    CREATE TABLE places(id INTEGER PRIMARY KEY, name TEXT, category TEXT, summary TEXT, features TEXT, city TEXT,
      importance INTEGER, lat REAL, lon REAL, country TEXT, osm TEXT, wikidata TEXT, source_url TEXT);
    """)
    for i, t in enumerate(TITLES, 1):
        text = "Purify creek water by boiling it. " * 4      # short enough for one screen per source card
        con.execute("INSERT INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (i, t.lower(), t, "water", "howto", "", json.dumps(["Boil 1 minute."]), "water", 4, 6.0,
                     "FM 21-76", "", "public domain"))
        for ord_ in (0, 1):   # two chunks per entry, so "one passage per entry" is exercised
            cid = i * 2 - 1 + ord_
            con.execute("INSERT INTO chunks VALUES (?,?,?,?,?,?,?)", (cid, i, ord_, "Boiling", text, 100, 6.0))
            con.execute("INSERT INTO chunks_fts(rowid, title, section, text, keywords) VALUES (?,?,?,?,?)",
                        (cid, t, "Boiling", text, "water"))
    con.executemany("INSERT INTO meta VALUES (?,?)", list(meta))
    con.commit()
    con.close()


def make_config(tmp):
    return {
        "button": {"pin": 17, "tap_seconds": 0.4, "multi_tap_seconds": 0, "listening_screen_after": 0},   # 0: the tests' quick taps stay single taps
        "display": {"dc": 25, "rst": 27, "bl": 18, "spi_hz": 40000000, "rotation": 90, "fps": 12, "sleep_after_s": 120},
        "audio": {"device": "plughw:1,0", "rate": 16000},
        "stt": {"whisper_bin": "whisper-cli", "model": "tiny.bin", "prompt_words": ""},
        "library": {"folder": tmp, "top_k": 3},
        "llm": {"url": "http://127.0.0.1:9", "max_tokens": 160, "temperature": 0.2},
        "sim": {"frames_dir": os.path.join(tmp, "frames")},
    }


class FakeButton:
    def __init__(self, *a, **k):
        pass


class FakeRecorder:
    def __init__(self, *a, **k):
        self.levels, self.error, self.running, self.dur, self.fail = [], None, False, 2.0, None

    def start(self):
        self.running, self.error = True, None

    def stop(self, keep=True):
        self.running, self.error = False, self.fail
        return ("q.wav" if keep else None), self.dur


class FakeSTT:
    def __init__(self):
        self.text = "how do I purify creek water"
        self.gate = threading.Event()   # clear it to hold the pipeline in "Transcribing"
        self.gate.set()
        self.cancels = 0

    def cancel(self, live=False):
        self.cancels += not live

    def transcribe(self, wav, seconds=None, live=False):
        self.gate.wait(5)
        return self.text


class FakeLLM:
    """One queue per stream() call. Put strings (tokens), an Exception (the stream breaks) or None (end)."""

    def __init__(self):
        self.up, self.streams, self.closed, self.cancels = True, [], 0, 0
        self.translations = []
        self.cancel_works = True        # False = the hang-up never reaches the stream (worst case)

    def available(self):
        return self.up

    def cancel(self):
        self.cancels += 1
        if self.cancel_works:
            for q in self.streams:
                q.put(ConnectionError("cancelled"))

    def stream(self, question, passages):
        q = queue.Queue()
        self.streams.append(q)
        return self._tokens(q)

    def translate(self, text, language):
        self.translations.append((text, language))
        return self.stream(text, [])

    def _tokens(self, q):
        try:
            while True:
                tok = q.get(timeout=5)
                if tok is None:
                    return
                if isinstance(tok, Exception):
                    raise tok
                yield tok
        finally:
            self.closed += 1


class FakeDisplay:
    def __init__(self, *a, **k):
        self.shows = self.sleeps = self.wakes = 0

    def show(self, img):
        self.shows += 1

    def sleep(self):
        self.sleeps += 1

    def wake(self):
        self.wakes += 1

    def backlight(self, level):
        pass

    def close(self):
        pass


def make_app(tmp):
    """The real App and library search, with fake hardware, STT and LLM. No threads read stdin."""
    from lifegpt import app as app_mod
    make_library(tmp)
    with mock.patch.object(app_mod, "SimButton", FakeButton):
        a = app_mod.App(make_config(tmp), sim=True)
    a.display, a.rec, a.stt, a.llm = FakeDisplay(), FakeRecorder(), FakeSTT(), FakeLLM()
    return a


def wait_for(cond, timeout=3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.005)
    return bool(cond())
