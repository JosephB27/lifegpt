"""
Speech-to-text (whisper.cpp), library search (Field Archive), and the answer model (llama.cpp server).
"""
import contextlib
import http.client
import json
import os
import re
import socket
import subprocess
from urllib.parse import urlsplit

import requests

from .search import FieldArchive

SYSTEM_PROMPT = (
    "You are an offline survival reference. Answer in at most 5 short bullets using ONLY the numbered "
    "sources. Cite like [1]. Repeat any warnings that apply. If the sources don't answer the question, "
    "reply exactly 'Not in the library.' and name the closest source. No preamble."
)


class SpeechToText:
    def __init__(self, whisper_bin, model, prompt_words=""):
        self.bin, self.model, self.prompt = whisper_bin, model, prompt_words
        self._proc = {}                # "final" / "live" -> the whisper process running for it

    @staticmethod
    def audio_ctx(seconds):
        """Whisper always works on a 30 s window (1500 frames), which is most of its run time on a Pi. A question
        is a few seconds, so give it only the audio plus 6 s of margin: 5.7 s -> 1.7 s for a 2 s clip on the Pi 4.
        Less margin than that and tiny.en starts repeating itself (measured 2026-12-07: 256 frames on 1.75 s)."""
        return max(384, min(1500, int(seconds * 50) + 300))

    def transcribe(self, wav_path, seconds=None, live=False):
        """seconds: the clip's length, to shorten whisper's window. live=True is a quick look at a recording that
        is still going on: it runs beside (and is cancelled apart from) the final transcription."""
        if wav_path == "SIM":
            return input("[sim] type the question: ").strip()
        cmd = [self.bin, "-m", self.model, "-f", wav_path, "-nt", "-np", "-l", "en", "-t", "4",
               "-bs", "1", "-bo", "1"]
        if seconds:
            cmd += ["-ac", str(self.audio_ctx(seconds))]
        if self.prompt:
            cmd += ["--prompt", self.prompt]
        key = "live" if live else "final"
        self._proc[key] = proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            out = proc.communicate(timeout=60)[0]
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise
        finally:
            self._proc.pop(key, None)
        text = re.sub(r"\[.*?\]|\(.*?\)", "", out).strip()   # drop [BLANK_AUDIO], (wind) etc.
        return re.sub(r"\s+", " ", text)

    def cancel(self, live=False):
        """Stop a transcription that is running, from any thread: transcribe() then returns what it has (nothing)."""
        proc = self._proc.get("live" if live else "final")
        if proc:
            with contextlib.suppress(OSError):
                proc.kill()


class History:
    """Past questions with their sources and answers, newest first. Kept in one small JSON file so they
    survive a power cut; with no file given they live in memory only."""

    def __init__(self, path=None, keep=50):
        self.path, self.keep, self.items = path, keep, []
        if path and os.path.exists(path):
            try:
                with open(path) as f:
                    self.items = [it for it in json.load(f) if isinstance(it, dict) and it.get("q")][:keep]
            except (OSError, ValueError):
                self.items = []            # a damaged file is not worth refusing to start for

    def add(self, question, passages):
        """Returns the new item; set its answer later with set_answer()."""
        keys = ("label", "title", "section", "warnings", "text")
        it = {"q": question, "passages": [{k: p.get(k) for k in keys if p.get(k)} for p in passages], "answer": ""}
        self.items = [it] + self.items[:self.keep - 1]
        self._save()
        return it

    def set_answer(self, item, answer):
        item["answer"] = answer
        if any(it is item for it in self.items):
            self._save()

    def _save(self):
        if not self.path:
            return
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self.items, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)     # never a half-written file, even if the power goes now
        except OSError:
            pass


def plain(md):
    """Library passages are markdown: ### headings in 69% of them, "- " bullets in 57%, **bold** in 31%.
    On a 2 inch screen and in a 1B model's prompt the marks are noise. Keep the lines, drop the marks."""
    out = []
    for ln in re.sub("[\u00a0\u2009\u202f\t]", " ", md).split("\n"):
        ln = ln.strip()
        head = re.match(r"#{1,6}\s*(.+)", ln)
        if head:
            ln = head.group(1).rstrip(" :#") + ":"
        ln = re.sub(r"^[-*+]\s+", "• ", ln)
        ln = re.sub(r"\*\*(.+?)\*\*", r"\1", ln)
        ln = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"\1", ln)     # *italic*, but not 2 * 3 * 4
        ln = ln.replace("`", "")
        if ln:
            out.append(ln)
    return "\n".join(out)


class Library:
    def __init__(self, folder):
        self.fa = FieldArchive(folder)

    def search(self, q, k=3):
        hits = self.fa.search(q, k=k)
        for h in hits:
            h["text"] = plain(h["text"])
        return hits


class AnswerModel:
    """Talks to llama.cpp's llama-server (OpenAI-compatible /v1/chat/completions), streaming tokens."""

    def __init__(self, url="http://127.0.0.1:8080", max_tokens=160, temperature=0.2):
        self.url, self.max_tokens, self.temperature = url.rstrip("/"), max_tokens, temperature
        self._sock = None

    def available(self):
        try:
            return requests.get(self.url + "/health", timeout=1).ok
        except requests.RequestException:
            return False

    @staticmethod
    def build_user_prompt(question, passages):
        parts = []
        for i, p in enumerate(passages, 1):
            warn = (" WARNINGS: " + " | ".join(p["warnings"][:3])) if p.get("warnings") else ""
            text = " ".join(p["text"].split()[:110])           # keep the prompt ~400 tokens total
            parts.append(f"[{i}] {p['title']} > {p.get('section', '')}:{warn}\n{text}")
        return "Sources:\n" + "\n\n".join(parts) + f"\n\nQuestion: {question}"

    def stream(self, question, passages):
        return self._chat([{"role": "system", "content": SYSTEM_PROMPT},
                           {"role": "user", "content": self.build_user_prompt(question, passages)}], self.max_tokens)

    def translate(self, text, language):
        """Stream a translation of an English phrase. Not grounded in the library: the screen must say so."""
        return self._chat([{"role": "system", "content": f"You are a translator. Translate the user's text from English into "
                                                         f"{language.capitalize()}. Reply with the translation only."},
                           {"role": "user", "content": text}], 80)

    def _chat(self, messages, max_tokens):
        body = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": self.temperature,
            "stream": True,
            "cache_prompt": True,
        }
        # http.client rather than requests: cancel() needs the socket, and llama-server may send nothing
        # at all (not even headers) while it reads the prompt, which is most of the wait on a Pi.
        u = urlsplit(self.url)
        conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=300)
        try:
            conn.connect()
            self._sock = conn.sock            # our own handle: conn drops its one as soon as the headers arrive
            conn.request("POST", u.path + "/v1/chat/completions", json.dumps(body),
                         {"Content-Type": "application/json"})
            r = conn.getresponse()
            if r.status != 200:
                raise RuntimeError(f"llama-server said {r.status}: {r.read(200).decode(errors='replace')}")
            for raw in r:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                delta = json.loads(data)["choices"][0].get("delta", {}).get("content")
                if delta:
                    yield delta
            # http.client reports a connection that drops mid-stream as a normal end
            raise ConnectionError("llama-server stopped before the end of the answer")
        finally:
            conn.close()

    def cancel(self):
        """Drop the answer being generated, from any thread. The stream() in progress ends with an error
        and llama-server stops working on it, which frees the CPU for the next question."""
        sock = self._sock
        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)   # close() alone would not wake a thread blocked in recv
            except OSError:                       # already finished and closed
                pass
