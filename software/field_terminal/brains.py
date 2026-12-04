"""
Speech-to-text (whisper.cpp), library search (Field Archive), and the answer model (llama.cpp server).
"""
import json
import os
import re
import subprocess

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


class Library:
    def __init__(self, folder):
        self.fa = FieldArchive(folder)

    def search(self, q, k=3):
        return self.fa.search(q, k=k)


class AnswerModel:
    """Talks to llama.cpp's llama-server (OpenAI-compatible /v1/chat/completions), streaming tokens."""

    def __init__(self, url="http://127.0.0.1:8080", max_tokens=160, temperature=0.2):
        self.url, self.max_tokens, self.temperature = url.rstrip("/"), max_tokens, temperature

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
        with requests.post(self.url + "/v1/chat/completions", json=body, stream=True, timeout=300) as r:
            r.raise_for_status()
            for line in r.iter_lines(decode_unicode=True):
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                delta = json.loads(data)["choices"][0].get("delta", {}).get("content")
                if delta:
                    yield delta
