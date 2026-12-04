"""
Screen frames for the 320x240 landscape display. Pure Pillow, so they render the same on the Pi and
in the laptop simulator.

Style: white/near-white text on black, one accent colour (amber) for warnings, one (blue) for activity.
Minimum text size 16 px; the screen is 2.0 inches so anything smaller is unreadable at arm's length.
"""
import math
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

W, H = 320, 240
BG = (0, 0, 0)
FG = (238, 238, 228)
DIM = (130, 130, 124)
ACCENT = (93, 140, 215)      # activity
WARN = (240, 176, 64)        # warnings

_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
]
_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def _font(size, bold=False):
    for p in (_BOLD_CANDIDATES if bold else _FONT_CANDIDATES):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size)     # Pillow >= 10.1 scales its built-in font
    except TypeError:
        return ImageFont.load_default()


F_BODY = _font(17)
F_SMALL = _font(16)
F_TITLE = _font(19, bold=True)
F_BIG = _font(28, bold=True)


def _blank():
    img = Image.new("RGB", (W, H), BG)
    return img, ImageDraw.Draw(img)


def _wrap(draw, text, font, width_px):
    """Word-wrap by pixel width. A single word wider than the line (a path, a URL) is broken mid-word."""
    out = []
    for para in text.split("\n"):
        words, line = para.split(), ""
        for w in words:
            t = (line + " " + w).strip()
            if draw.textlength(t, font=font) <= width_px:
                line = t
                continue
            if line:
                out.append(line)
            while draw.textlength(w, font=font) > width_px:
                cut = len(w) - 1
                while cut > 1 and draw.textlength(w[:cut], font=font) > width_px:
                    cut -= 1
                out.append(w[:cut])
                w = w[cut:]
            line = w
        out.append(line)
    return out


def _fit(draw, text, font, width_px):
    """One line, cut with … if it is too wide."""
    if draw.textlength(text, font=font) <= width_px:
        return text
    while text and draw.textlength(text + "…", font=font) > width_px:
        text = text[:-1]
    return text.rstrip() + "…"


def idle(battery=None, t=0.0):
    img, d = _blank()
    r = 34 + 4 * math.sin(t * 2)
    d.ellipse([W / 2 - r, 92 - r, W / 2 + r, 92 + r], outline=ACCENT, width=3)
    d.rounded_rectangle([W / 2 - 8, 70, W / 2 + 8, 104], radius=8, fill=FG)          # mic glyph
    d.arc([W / 2 - 16, 82, W / 2 + 16, 114], 0, 180, fill=FG, width=3)
    d.line([W / 2, 114, W / 2, 122], fill=FG, width=3)
    msg = "Hold to ask"
    d.text(((W - d.textlength(msg, font=F_TITLE)) / 2, 150), msg, font=F_TITLE, fill=FG)
    hint = "tap = next  ·  offline"
    d.text(((W - d.textlength(hint, font=F_SMALL)) / 2, 182), hint, font=F_SMALL, fill=DIM)
    if battery is not None:
        d.text((W - 54, 8), f"{battery:3d}%", font=F_SMALL, fill=DIM)
    return img


def listening(levels):
    """levels: list of 0..1 mic levels, newest last."""
    img, d = _blank()
    d.text((14, 12), "Listening…", font=F_TITLE, fill=FG)
    bars = levels[-24:]
    bw = (W - 28) // 24 - 1
    for i, lv in enumerate(bars):
        h = 8 + lv * 120
        x = 14 + i * (bw + 1)
        d.rounded_rectangle([x, 130 - h / 2, x + bw - 2, 130 + h / 2], radius=3, fill=ACCENT)
    d.text((14, 210), "release to ask", font=F_SMALL, fill=DIM)
    return img


def working(stage, question="", t=0.0):
    """Spinner + stage name. stage: 'Transcribing', 'Searching', 'Thinking'."""
    img, d = _blank()
    cx, cy, r = W / 2, 92, 30
    for i in range(12):
        a = t * 6 + i * math.pi / 6
        alpha = (i + 1) / 12
        col = tuple(int(c * alpha) for c in ACCENT)
        x0, y0 = cx + math.cos(a) * r, cy + math.sin(a) * r
        d.ellipse([x0 - 4, y0 - 4, x0 + 4, y0 + 4], fill=col)
    d.text(((W - d.textlength(stage, font=F_TITLE)) / 2, 140), stage, font=F_TITLE, fill=FG)
    if question:
        lines = _wrap(d, f"“{question}”", F_SMALL, W - 28)[:3]
        for i, ln in enumerate(lines):
            d.text(((W - d.textlength(ln, font=F_SMALL)) / 2, 172 + i * 20), ln, font=F_SMALL, fill=DIM)
    return img


def source_layout(it):
    """A source card as (title lines, screens); a screen is a list of (text, colour) lines. Up to 3 warnings
    come first, in full, then the whole passage. Screen 0 sits under the title and section, so it holds fewer
    lines (5 to 8) than the rest (9)."""
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    title = _wrap(d, it["title"], F_TITLE, W - 28)
    if len(title) > 2:
        title = [title[0], _fit(d, " ".join(title[1:]), F_TITLE, W - 28)]
    lines = []
    for wtxt in it.get("warnings", [])[:3]:
        lines += [(ln, WARN) for ln in _wrap(d, "! " + wtxt, F_SMALL, W - 28)]
    lines += [(ln, FG) for ln in _wrap(d, it.get("text", ""), F_SMALL, W - 28)]
    first = (H - 46 - (30 + 24 * len(title) + (22 if it.get("section") else 0))) // 20 + 1
    return title, [lines[:first]] + [lines[i:i + 9] for i in range(first, len(lines), 9)]


def sources(items, page=0, footer="writing answer…", screen=0):
    """items: list of dicts with title, section, warnings, text. One card per source; a card that does not
    fit is several screens (see source_layout), with a position bar on the right edge."""
    img, d = _blank()
    if not items:
        d.text((14, 100), "Nothing in the library.", font=F_TITLE, fill=FG)
        return img
    it = items[page % len(items)]
    title, screens = source_layout(it)
    screen = min(screen, len(screens) - 1)
    tag = f"[{page % len(items) + 1}/{len(items)}]"
    d.text((14, 8), tag, font=F_SMALL, fill=ACCENT)
    if screen == 0:
        y = 30
        for ln in title:
            d.text((14, y), ln, font=F_TITLE, fill=FG); y += 24
        if it.get("section"):
            d.text((14, y), _fit(d, it["section"], F_SMALL, W - 28), font=F_SMALL, fill=DIM); y += 22
    else:                                   # later screens: the title shrinks into the top line
        x = 14 + d.textlength(tag + " ", font=F_SMALL)
        d.text((x, 8), _fit(d, it["title"], F_SMALL, W - 14 - x), font=F_SMALL, fill=DIM)
        y = 32
    for ln, colour in screens[screen]:
        d.text((14, y), ln, font=F_SMALL, fill=colour); y += 20
    if len(screens) > 1:
        top, span = 32, H - 32 - 32
        d.rectangle((W - 6, top, W - 4, top + span), fill=(48, 48, 46))
        d.rectangle((W - 6, top + span * screen // len(screens), W - 4, top + span * (screen + 1) // len(screens)),
                    fill=DIM)
    d.text((14, H - 24), footer, font=F_SMALL, fill=DIM)
    return img


def answer_layout(text):
    """The answer's wrapped lines and how many fit on one screen. The app uses this to page through it."""
    return _wrap(ImageDraw.Draw(Image.new("RGB", (1, 1))), text, F_BODY, W - 24), (H - 40) // 22


def answer(text, scroll=None, done=False):
    """Streaming/finished answer, word-wrapped. scroll = first line shown; None follows the newest line."""
    img, d = _blank()
    lines, per_page = answer_layout(text)
    last = max(0, len(lines) - per_page)
    start = last if scroll is None else min(scroll, last)
    for i, ln in enumerate(lines[start:start + per_page]):
        d.text((12, 8 + i * 22), ln, font=F_BODY, fill=FG)
    if not done:
        status = "writing…  ·  tap = sources"
    else:
        status = ("tap = more" if start < last else "tap = sources") + " · hold = new question"
    d.text((12, H - 24), status, font=F_SMALL, fill=DIM)
    return img, len(lines), per_page


def message(title, body=""):
    img, d = _blank()
    d.text((14, 70), title, font=F_BIG, fill=FG)
    for i, ln in enumerate(_wrap(d, body, F_SMALL, W - 28)[:5]):
        d.text((14, 116 + i * 20), ln, font=F_SMALL, fill=DIM)
    return img
