"""Cut v7: cut v6 with the build montage rebuilt from the clips' real shooting times (Joseph, 9 Dec).

Each glasses clip carries when it was shot in its `com.apple.quicktime.creationdate` tag (UTC; the table is in
video/README.md). So the montage is now in true order, a chapter never mixes the grey case (7 Dec) with the
black-grille one (8 Dec), each chapter shows its real date, and every shot is a moment where his hands are doing
something: measuring, plugging, popping parts off the plate, screwing, pressing the case shut, prying it open.

  3 Dec  23:48  the caliper sketches (photos)
  4 Dec  19:04  wiring (2682, 2687)   21:20 first print out of the printer (2688, 2685)   21:31 test fit (2690, 2674)
         21:56  calipers again (2681)
  5 Dec  19:33  test prints, 21:37 the wiring that would not work (photos)
  7 Dec  20:42  grey case: parts off the plate, screws, pressed shut, pried open (2684, 2686, 2694, 2683)
         21:06  the screen is on in the case, 21:11 it answers (2679, 2689)
  8 Dec  09:44  black-grille lid off the printer (2678)   20:20 final assembly (2695, 2692)   20:30 done (2680, 2691)
"""
import os
import subprocess

from PIL import Image, ImageDraw

import build
import cut_v6 as v6
from cut_v1 import H, W, bold
from cut_v2 import g
from cut_v3 import COUPON, PINS, SKETCH, V1
from cut_v6 import (BEAT, BED_DB, FADE_OUT, FEAT_DB, INSTRUMENTAL_LEAD, LOW_DB, MUSIC, tl)  # noqa: F401

NAME = "lifegpt_cut_v7"
p = lambda n: os.path.join(build.WORK, n)

CHAPTERS = [   # (name, real date, [(beats, picture), ...])
    ("MEASURE", "DEC 3 – 4", [(2, SKETCH), (2, g("2681", 2.2, 0.72)), (2, g("2681", 16.4, 0.6))]),
    ("WIRE", "DEC 4 · 7:04 PM", [(2, g("2687", 8.0, 0.5)), (2, g("2687", 46.0, 0.6)), (2, g("2682", 18.0, 0.5)), (2, g("2682", 38.0, 0.6))]),
    ("PRINT", "DEC 4 · 9:20 PM", [(2, tl("2026-12-04_17-39-01", 5.4)), (2, g("2688", 8.5, 0.4)), (2, g("2685", 5.0, 0.6)), (2, g("2685", 22.0, 0.6))]),
    ("TEST FIT", "DEC 4 · 9:31 PM", [(2, g("2690", 44.0, 0.5)), (2, g("2690", 70.0, 0.55)), (2, g("2690", 157.0, 0.5)), (2, g("2674", 6.0, 0.6))]),
    ("NOTHING WORKS", "DEC 5 – 6", [(2, PINS), (2, COUPON)]),
    ("VERSION 2", "DEC 7 · 8:42 PM", [(2, tl("2026-12-07_19-37-12", 3.5)), (2, g("2684", 6.0, 0.5)), (2, g("2686", 12.0, 0.5)),
                                      (2, g("2694", 40.0, 0.6)), (2, g("2694", 150.0, 0.7)), (2, g("2683", 23.0, 0.45))]),
    ("IT WORKS", "DEC 7 · 9:06 PM", [(2, g("2679", 16.0, 0.5)), (2, g("2689", 18.8, 0.6)), (2, g("2689", 132.5, 0.6)), (2, g("2689", 138.5, 0.6))]),
    ("VERSION 3", "DEC 8", [(2, tl("2026-12-08_00-05-28", 4.5)), (2, g("2678", 9.0, 0.4)), (2, g("2695", 118.0, 0.5)), (2, g("2692", 30.0, 0.5)),
                            (2, g("2692", 159.3, 0.65))]),
    ("DONE", "DEC 8 · 8:30 PM", [(2, g("2692", 197.0, 0.75)), (2, g("2691", 147.0, 0.85)), (2, g("2691", 170.0, 0.8))]),
]
TOTAL = sum(n for _, _, shots in CHAPTERS for n, _ in shots)


def chapters(name):
    """Chapter word and its real date bottom left, a progress line along the top."""
    out = p(name)
    if os.path.exists(out):
        return
    tmp = out + "_frames"
    os.makedirs(tmp, exist_ok=True)
    starts, acc = [], 0
    for _, _, shots in CHAPTERS:
        starts.append(acc * BEAT)
        acc += sum(n for n, _ in shots)
    total = TOTAL * BEAT
    ease = lambda u: 1 - (1 - min(1.0, max(0.0, u))) ** 3
    x0, x1, y = 60, W - 60, 46
    f1, f2 = bold(118), bold(50)
    for f in range(int(round(total * 30))):
        t = f / 30
        i = max(k for k, st in enumerate(starts) if st <= t)
        pop = ease((t - starts[i]) / 0.18)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.line((x0, y, x1, y), fill=(255, 255, 255, 90), width=6)
        d.line((x0, y, x0 + (x1 - x0) * t / total, y), fill=(255, 255, 255, 255), width=8)
        for st in starts[1:]:
            xx = x0 + (x1 - x0) * st / total
            d.line((xx, y - 12, xx, y + 12), fill=(255, 255, 255, 200), width=4)
        word, date = CHAPTERS[i][0], CHAPTERS[i][1]
        tw = max(d.textlength(word, font=f1), d.textlength(date, font=f2))
        bx, by = 70, H - 260 + int(18 * (1 - pop))
        d.rounded_rectangle((bx - 30, by - 24, bx + tw + 40, by + 200), radius=22, fill=(0, 0, 0, int(175 * pop)))
        d.text((bx, by - 8), date, font=f2, fill=(110, 170, 255, int(255 * pop)))
        d.text((bx, by + 54), word, font=f1, fill=(255, 255, 255, int(255 * pop)))
        img.save(os.path.join(tmp, f"f{f:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(tmp, "f%04d.png"), "-c:v", "png", out], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


def make_assets(work):
    v6.make_assets(work)
    chapters("chapters_dated.mov")


cuts, at = [], 0
for _, _, shots in CHAPTERS:
    for n, src in shots:
        cuts.append((at * BEAT, n * BEAT, src))
        at += n

NEW = {
    "s8_boot": {"id": "s8_boot", "tone": TOTAL * BEAT, "mus": "feat", "cut": cuts, "ovl": [("chapters_dated.mov", 0.0, None)],
                "note": "THE BUILD IN 37 s, in the order it was shot, hands at work: measure, wire, print, test fit, nothing works, version 2, it works, version 3, done"},
    # the two short print montages no longer mix prints: the first is all 4 Dec, the second all 7 Dec (the grey case)
    "s8_print": {"id": "s8_print", "tone": 12 * BEAT, "mus": "feat",
                 "cut": [(0, 2 * BEAT, tl("2026-12-04_17-39-01", 5.4)), (2 * BEAT, 2 * BEAT, g("2688", 5.5, 0.35)), (4 * BEAT, 2 * BEAT, g("2688", 9.5, 0.4)),
                         (6 * BEAT, 2 * BEAT, g("2688", 13.2, 0.45)), (8 * BEAT, 2 * BEAT, g("2685", 9.0, 0.6)), (10 * BEAT, None, V1)],
                 "ovl": [("t_print1.png", 10 * BEAT, None)], "note": "PRINT 1 (all 4 Dec): timelapse, the printer, plate out, parts off, the first case in hand"},
    "s8_reprint": {"id": "s8_reprint", "tone": 8 * BEAT, "mus": "feat",
                   "cut": [(0, 2 * BEAT, tl("2026-12-07_19-37-12", 3.5)), (2 * BEAT, 2 * BEAT, g("2684", 6.0, 0.5)), (4 * BEAT, 2 * BEAT, g("2684", 21.0, 0.5)),
                           (6 * BEAT, None, g("2679", 13.0, 0.5))], "note": "REPRINT (all 7 Dec, the grey case): timelapse, parts off the plate, two lids, screen on"},
}
BEATS = [NEW.get(b["id"], b) for b in v6.BEATS]
