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
F_WORD = _font(50, bold=True)
F_SUB = _font(21, bold=True)
OFF = (44, 44, 42)           # an unlit dot of the home screen's matrix
HOME_STEPS = 6               # home animation steps per second: the frame only changes this often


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
    """Home. The wordmark as on the case ('life' with a small raised 'gpt'), a dot matrix with a slow wave
    running through it, and a marker on the right edge, the side the talk lever is on. The picture only
    changes HOME_STEPS times a second: dots that step look right at this panel's speed, and between steps
    nothing is sent to the screen."""
    img, d = _blank()
    step = int(t * HOME_STEPS)
    d.text((18, 10), "life", font=F_WORD, fill=FG)
    x = 18 + d.textlength("life", font=F_WORD) + 5
    d.text((x, 18), "gpt", font=F_SUB, fill=ACCENT)
    if battery is not None:
        d.text((W - 54, 12), f"{battery:3d}%", font=F_SMALL, fill=DIM)
    cols, rows, pitch, x0, y0 = 24, 7, 12, 22, 92
    for c in range(cols):
        swell = 0.55 + 0.45 * math.sin(step * 0.09 + c * 0.21)                 # the wave swells and fades along the row
        lit = round(3 + 2.9 * swell * math.sin(c * 0.52 - step * 0.42))
        was = round(3 + 2.9 * swell * math.sin(c * 0.52 - (step - 1) * 0.42))  # where it was a step ago: a faint trail
        for r in range(rows):
            cx, cy = x0 + c * pitch, y0 + r * pitch
            if r == lit:
                d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=FG)
            elif r == was:
                d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=DIM)
            else:
                d.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=OFF)
    hint = ("offline", "3 taps → history")[(step // (HOME_STEPS * 5)) % 2]     # each for 5 s
    d.text((18, H - 27), hint, font=F_SMALL, fill=DIM)                         # same baseline as "hold to ask"
    msg = "hold to ask"
    d.text((W - 26 - d.textlength(msg, font=F_TITLE), H - 30), msg, font=F_TITLE, fill=FG)
    glow = (1.0, 0.8, 0.55, 0.4, 0.55, 0.8)[step % 6]                          # the marker breathes, one beat a second
    d.rounded_rectangle([W - 14, H - 33, W - 8, H - 7], radius=3, fill=tuple(int(v * glow) for v in ACCENT))
    return img


def _matrix(d, y0, rows, lit, cols=24, pitch=12, x0=22):
    """A dot matrix like the home screen's. lit(c, r) -> 2 (bright), 1 (faint) or 0 (off)."""
    for c in range(cols):
        for r in range(rows):
            v, cx, cy = lit(c, r), x0 + c * pitch, y0 + r * pitch
            rad, col = ((3, FG), (2, DIM))[2 - v] if v else (1, OFF)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=col)


# Every screen but home has the same frame: a small label top left (with the marker), a status top right,
# what the button does next along the bottom. Content sits between y = TOP and y = BOTTOM.
M, TOP, BOTTOM = 14, 34, H - 28
SEP = "  ·  "


def _header(d, label, status="", t=None, status_fill=DIM):
    glow = 1.0 if t is None else (1.0, 0.8, 0.55, 0.4, 0.55, 0.8)[int(t * HOME_STEPS) % 6]
    d.rounded_rectangle([M, 10, M + 5, 24], radius=2, fill=tuple(int(v * glow) for v in ACCENT))
    d.text((M + 12, 7), label, font=F_SMALL, fill=ACCENT)
    if status:
        d.text((W - M - d.textlength(status, font=F_SMALL), 7), status, font=F_SMALL, fill=status_fill)


def _footer(d, *hints):
    d.text((M, H - 24), SEP.join(h for h in hints if h), font=F_SMALL, fill=DIM)


def _hang(d, text, font, width_px):
    """_wrap, but the lines after the first of a bullet or a warning start under its text, not under its mark.
    Those lines come back with a leading tab; _line() draws them indented."""
    out = []
    for para in text.split("\n"):
        lines = _wrap(d, para, font, width_px)
        if len(lines) > 1 and para[:2] in ("• ", "! "):
            rest = " ".join(para.split()[len(lines[0].split()):])
            lines = [lines[0]] + ["\t" + ln for ln in _wrap(d, rest, font, width_px - d.textlength(para[:2], font=font))]
        out += lines
    return out


def _line(d, x, y, ln, font, fill):
    if ln.startswith("\t"):
        x, ln = x + d.textlength("• ", font=font), ln[1:]
    d.text((x, y), ln, font=font, fill=fill)
    return x + d.textlength(ln + " ", font=font)


def _transcript(d, text, t, empty=""):
    """The words heard so far, newest lines last, with a block caret after them."""
    y = TOP + 4
    if not text:
        d.text((M, y), empty, font=F_BODY, fill=DIM)
        x = M + d.textlength(empty + " ", font=F_BODY)
        if int(t * 2) % 2 == 0:
            d.rectangle([x, y + 2, x + 8, y + 19], fill=ACCENT)
        return
    wrapped = _wrap(d, text, F_BODY, W - 2 * M - 12)[-4:]
    for i, ln in enumerate(wrapped):
        d.text((M, y + i * 22), ln, font=F_BODY, fill=FG)
    x, y = M + d.textlength(wrapped[-1] + " ", font=F_BODY), y + (len(wrapped) - 1) * 22
    d.rectangle([x, y + 2, x + 8, y + 19], fill=ACCENT)


def listening(levels, text="", t=0.0):
    """While the button is held. levels: 0..1 mic levels, newest last, drawn as a dot-matrix meter.
    text: what has been made out of the recording so far (it arrives a second or two behind the voice)."""
    img, d = _blank()
    _header(d, "listening", t=t)
    _transcript(d, text, t, empty="go ahead")
    recent = ([0.0] * 24 + list(levels))[-24:]
    _matrix(d, 148, 5, lambda c, r: 2 if abs(r - 2) <= round(min(1.0, recent[c] * 1.6) * 2) and recent[c] > 0.04 else 0)
    _footer(d, "release to ask")
    return img


def working(stage, text="", t=0.0, note=""):
    """Between letting go and the sources: the words so far, and three rows of dots with a light running along
    each. stage: 'transcribing', 'searching'."""
    img, d = _blank()
    _header(d, stage, note, t=t)
    _transcript(d, text, t, empty="…")
    step = int(t * 12)

    def lit(c, r):
        back = (step + r * 9 - c) % 30          # how far behind the head this dot is
        return 2 if back < 2 else 1 if back < 5 else 0
    _matrix(d, 160, 3, lit)
    _footer(d, "tap → cancel")
    return img


def history(items, index):
    """One past chat per screen, newest first: the question, then how its answer began."""
    img, d = _blank()
    it = items[index % len(items)]
    _header(d, "history", f"{index % len(items) + 1}/{len(items)}")
    y = TOP
    for ln in _wrap(d, it["q"], F_TITLE, W - 2 * M)[:3]:
        d.text((M, y), ln, font=F_TITLE, fill=FG); y += 24
    y += 6
    body = it.get("answer") or "Sources only: " + ", ".join(p.get("title", "") for p in it.get("passages", []))
    for ln in _hang(d, body, F_SMALL, W - 2 * M)[:max(1, (BOTTOM - y) // 20)]:
        _line(d, M, y, ln, F_SMALL, DIM); y += 20
    _footer(d, "tap → older", "hold → open")
    return img


def source_layout(it):
    """A source card as (title lines, screens); a screen is a list of (text, colour) lines. Up to 3 warnings
    come first, in full, then the whole passage. A warning is never split across two screens (unless it is
    longer than a screen). Screen 0 sits under the title and section, so it holds fewer lines than the rest (9)."""
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    title = _wrap(d, it["title"], F_TITLE, W - 2 * M)
    if len(title) > 2:
        title = [title[0], _fit(d, " ".join(title[1:]), F_TITLE, W - 2 * M)]
    full = (BOTTOM - TOP) // 20
    first = max(2, (BOTTOM - (TOP + 24 * len(title) + (22 if it.get("section") else 0) + 2)) // 20)
    screens, room = [[]], first
    for wtxt in it.get("warnings", [])[:3]:
        block = [(ln, WARN) for ln in _hang(d, "! " + wtxt, F_SMALL, W - 2 * M - 8)]
        if len(block) > room and screens[-1] and len(block) <= full:
            screens.append([]); room = full
        for ln in block:
            if not room:
                screens.append([]); room = full
            screens[-1].append(ln); room -= 1
    for ln in _hang(d, it.get("text", ""), F_SMALL, W - 2 * M - 8):
        if not room:
            screens.append([]); room = full
        screens[-1].append((ln, FG)); room -= 1
    return title, screens


def sources(items, page=0, footer="tap → next", screen=0, status=""):
    """items: list of dicts with title, section, warnings, text. One card per source; a card that does not
    fit is several screens (see source_layout), with a position bar on the right edge. status: what the
    answer is doing, shown top right."""
    img, d = _blank()
    if not items:
        return message("Not in the library", footer=footer)
    it = items[page % len(items)]
    title, screens = source_layout(it)
    screen = min(screen, len(screens) - 1)
    label = it.get("label", "source") + (f" {page % len(items) + 1}/{len(items)}" if len(items) > 1 or "label" not in it else "")
    _header(d, label, status, status_fill=ACCENT if status == "answer ready" else DIM)
    y = TOP
    if screen == 0:
        for ln in title:
            d.text((M, y), ln, font=F_TITLE, fill=FG); y += 24
        if it.get("section"):
            d.text((M, y), _fit(d, it["section"], F_SMALL, W - 2 * M), font=F_SMALL, fill=DIM); y += 22
        y += 2
    for ln, colour in screens[screen]:
        _line(d, M, y, ln, F_SMALL, colour); y += 20
    if len(screens) > 1:
        top, span = TOP, BOTTOM - TOP
        d.rectangle((W - 6, top, W - 4, top + span), fill=(48, 48, 46))
        d.rectangle((W - 6, top + span * screen // len(screens), W - 4, top + span * (screen + 1) // len(screens)),
                    fill=DIM)
    _footer(d, footer)
    return img


def answer_layout(text):
    """The answer's wrapped lines and how many fit on one screen. The app uses this to page through it."""
    return _hang(ImageDraw.Draw(Image.new("RGB", (1, 1))), text, F_BODY, W - 2 * M - 8), (BOTTOM - TOP) // 22


def answer(text, scroll=None, done=False, home=False):
    """Streaming/finished answer, word-wrapped. scroll = first line shown; None follows the newest line.
    home: the next tap leaves the result (the footer says so)."""
    img, d = _blank()
    lines, per_page = answer_layout(text)
    last = max(0, len(lines) - per_page)
    start = last if scroll is None else min(scroll, last)
    pages = -(-len(lines) // per_page) if lines else 1
    _header(d, "answer", "writing…" if not done else f"{min(pages, start // per_page + 1 + (start % per_page > 0))}/{pages}" if pages > 1 else "")
    shown, x = lines[start:start + per_page], M
    for i, ln in enumerate(shown):
        x = _line(d, M, TOP + i * 22, ln, F_BODY, FG)
    if not done and shown and start + per_page >= len(lines):       # still writing: a caret after the newest word
        y = TOP + (len(shown) - 1) * 22
        d.rectangle([x, y + 2, x + 8, y + 19], fill=ACCENT)
    if len(lines) > per_page:
        span = BOTTOM - TOP
        d.rectangle((W - 6, TOP, W - 4, TOP + span), fill=(48, 48, 46))
        d.rectangle((W - 6, TOP + span * start // len(lines), W - 4, TOP + span * min(len(lines), start + per_page) // len(lines)), fill=DIM)
    if not done:
        _footer(d, "tap → sources")
    else:
        _footer(d, "tap → more" if start < last else "tap → home" if home else "tap → sources", "hold → ask")
    return img, len(lines), per_page


def message(title, body="", footer=""):
    """Something to tell the user: nothing found, not heard, a fault. Same place on the screen every time."""
    img, d = _blank()
    y = TOP + 14
    for ln in _wrap(d, title, F_BIG, W - 2 * M)[:2]:
        d.text((M, y), ln, font=F_BIG, fill=FG); y += 34
    y += 6
    for ln in _wrap(d, body, F_SMALL, W - 2 * M)[:max(1, (BOTTOM - y) // 20)]:
        d.text((M, y), ln, font=F_SMALL, fill=DIM); y += 20
    _footer(d, footer)
    return img
