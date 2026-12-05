"""
Speech-to-text (whisper.cpp), library search (Field Archive), and the answer model (llama.cpp server).
"""
import http.client
import json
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

    def transcribe(self, wav_path):
        if wav_path == "SIM":
            return input("[sim] type the question: ").strip()
        cmd = [self.bin, "-m", self.model, "-f", wav_path, "-nt", "-np", "-l", "en", "-t", "4",
               "-bs", "1", "-bo", "1"]
        if self.prompt:
            cmd += ["--prompt", self.prompt]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout
        text = re.sub(r"\[.*?\]|\(.*?\)", "", out).strip()   # drop [BLANK_AUDIO], (wind) etc.
        return re.sub(r"\s+", " ", text)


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
        body = {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": self.build_user_prompt(question, passages)},
            ],
            "max_tokens": self.max_tokens,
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
