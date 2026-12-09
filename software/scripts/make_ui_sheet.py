#!/usr/bin/env python3
"""Every screen of the app on one sheet, drawn by the app's own ui.py with a real library result.

    python3 software/scripts/make_ui_sheet.py        # -> docs/images/ui_screens.png

Needs data/field_archive.db (bash data/fetch_data.sh). The answer text is a sample: no model runs here.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from lifegpt import phrases, ui  # noqa: E402
from lifegpt.brains import Library  # noqa: E402

Q = "How do I make creek water safe to drink?"
hits = Library(os.path.join(HERE, "..", "..", "data")).search(Q)
ANSWER = ("Boil it: a rolling boil for 1 minute, 3 minutes above 2,000 m [1]. If it is cloudy, let it settle and "
          "strain it through a clean cloth first [1]. No fire: 2 drops of plain bleach per litre, wait 30 minutes [2].")
levels = [0.1, 0.3, 0.6, 0.4, 0.8, 0.5, 0.2, 0.6, 0.9, 0.5, 0.3, 0.7, 0.4, 0.2, 0.5, 0.8, 0.6, 0.3, 0.5, 0.7, 0.4, 0.6, 0.3, 0.5]
past = [{"q": Q, "answer": ANSWER, "passages": hits},
        {"q": "I cut my leg and it won't stop bleeding", "answer": "", "passages": Library(os.path.join(HERE, "..", "..", "data")).search("leg cut won't stop bleeding")}]
row = phrases.lookup("where is the hospital") or phrases.PHRASES[0]

SCREENS = [
    ("home", ui.idle(t=3.0)),
    ("hold: listening, words as you talk", ui.listening(levels, "How do I make creek water safe", t=1.2)),
    ("release: transcribing", ui.working("transcribing", Q, t=0.6)),
    ("searching the library", ui.working("searching", Q, t=1.4)),
    ("source 1 of 3 (shown first)", ui.sources(hits, 0, status="reading…")),
    ("tap: further down the passage", ui.sources(hits, 0, screen=1, footer="tap → more", status="answer ready")),
    ("the answer being written", ui.answer(ANSWER[:120], done=False)[0]),
    ("the answer, with its sources cited", ui.answer(ANSWER, done=True, home=True)[0]),
    ("3 taps: history", ui.history(past, 0)),
    ("\"… in French\": phrasebook", ui.sources([phrases.card(row, "french")], 0, footer="tap → home")),
    ("nothing in the library", ui.sources([], footer="tap → home")),
    ("a fault", ui.message("Mic problem", "The microphone is not answering. Check that it is plugged in, then ask again.", "tap → home")),
]

S, PAD, CAP, COLS = 2, 28, 44, 4
w, h = ui.W * S, ui.H * S
rows = -(-len(SCREENS) // COLS)
sheet = Image.new("RGB", (PAD + COLS * (w + PAD), PAD + rows * (h + CAP + PAD)), (24, 24, 26))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
except OSError:
    font = ImageFont.load_default()
for i, (name, img) in enumerate(SCREENS):
    x, y = PAD + (i % COLS) * (w + PAD), PAD + (i // COLS) * (h + CAP + PAD)
    sheet.paste(img.resize((w, h), Image.NEAREST), (x, y))
    d.text((x, y + h + 10), name, font=font, fill=(200, 200, 200))
out = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "images", "ui_screens.png"))
sheet.save(out)
print(out, sheet.size)
