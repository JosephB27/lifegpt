"""Cut v6: cut v5 with two changes (Joseph, 9 Dec).

  1. The NSA line runs to its end: "…cracks in the encryption model that we were using currently, that basically
     protects everything online."
  2. The 17 s timeline montage is replaced by a 35 s picture-only summary of the whole build, in order, on the
     chorus: measure, design, print, wire, assemble, take it apart, print again, assemble again, it works.
     The glasses clips carry no shooting time (their file dates are the import, and they were numbered by size),
     so the order is read off what is in them: which case, which wiring.
"""
import os
import subprocess

from PIL import Image, ImageDraw

import build
import cut_v5 as v5
from cut_v1 import H, W, bold
from cut_v2 import A, g, w
from cut_v3 import SKETCH, WALK
from cut_v4 import BD, BUTTON, DEC, SCREEN, news
from cut_v5 import (BEAT, BED_DB, FADE_OUT, FEAT_DB, INSTRUMENTAL_LEAD, LOW_DB, MUSIC)  # noqa: F401

NAME = "lifegpt_cut_v6"
p = lambda n: os.path.join(build.WORK, n)
tl = lambda name, length: ("tl", name, length)

CHAPTERS = [   # (name, [(beats, picture), ...])
    ("MEASURE", [(2, SKETCH), (2, g("2681", 15.8, 0.6)), (2, BUTTON), (2, SCREEN)]),
    ("DESIGN", [(2, g("2688", 62.0, 0.45)), (2, g("2676", 3.0, 0.42)), (2, g("2682", 9.0, 0.3))]),
    ("PRINT", [(2, tl("2026-12-04_17-39-01", 5.4)), (2, g("2688", 1.0, 0.3)), (2, g("2688", 9.5, 0.4)), (2, g("2685", 6.0, 0.6))]),
    ("WIRE", [(2, g("2687", 2.5, 0.5)), (2, g("2687", 46.0, 0.6)), (2, g("2682", 40.0, 0.6)), (2, g("2674", 8.0, 0.6))]),
    ("ASSEMBLE", [(2, g("2690", 156.0, 0.5)), (2, g("2693", 66.0, 0.5)), (2, g("2694", 135.0, 0.7)), (2, g("2679", 13.5, 0.5))]),
    ("TAKE IT APART", [(2, g("2683", 23.0, 0.45)), (2, g("2683", 29.5, 0.45)), (2, ("clip", WALK, 30.0, 0.35))]),
    ("PRINT AGAIN", [(1, tl("2026-12-07_19-37-12", 3.5)), (1, tl("2026-12-08_00-05-28", 4.5)), (2, g("2678", 9.0, 0.4)), (2, g("2684", 21.0, 0.5))]),
    ("ASSEMBLE AGAIN", [(2, g("2695", 125.0, 0.5)), (2, g("2692", 40.0, 0.5)), (2, g("2692", 159.3, 0.65)), (2, g("2692", 197.0, 0.75))]),
    ("IT WORKS", [(2, g("2689", 132.5, 0.6)), (2, g("2689", 138.5, 0.6)), (2, g("2680", 8.0, 0.55))]),
]
TOTAL = sum(n for _, shots in CHAPTERS for n, _ in shots)


def chapters(name):
    """The chapter word bottom left and a progress line along the top, for the whole montage."""
    out = p(name)
    if os.path.exists(out):
        return
    tmp = out + "_frames"
    os.makedirs(tmp, exist_ok=True)
    starts, acc = [], 0
    for _, shots in CHAPTERS:
        starts.append(acc * BEAT)
        acc += sum(n for n, _ in shots)
    total = TOTAL * BEAT
    ease = lambda u: 1 - (1 - min(1.0, max(0.0, u))) ** 3
    x0, x1, y = 60, W - 60, 46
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
        word, f1, f2 = CHAPTERS[i][0], bold(118), bold(44)
        tw = d.textlength(word, font=f1)
        bx, by = 70, H - 250 + int(18 * (1 - pop))
        d.rounded_rectangle((bx - 30, by - 20, bx + tw + 40, by + 190), radius=22, fill=(0, 0, 0, int(170 * pop)))
        d.text((bx, by - 6), f"{i + 1} / {len(CHAPTERS)}", font=f2, fill=(255, 255, 255, int(200 * pop)))
        d.text((bx, by + 46), word, font=f1, fill=(255, 255, 255, int(255 * pop)))
        img.save(os.path.join(tmp, f"f{f:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(tmp, "f%04d.png"), "-c:v", "png", out], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


def make_assets(work):
    v5.make_assets(work)
    chapters("chapters.mov")


cuts, at = [], 0
for _, shots in CHAPTERS:
    for n, src in shots:
        cuts.append((at * BEAT, n * BEAT, src))
        at += n

NEW = {
    "n_ns_me": {"id": "n_ns_me", "a": [(643.4, 655.55)], "zoom": A,
                "cut": [(w("post", 646), w("ai", 648.5), BD), (w("ai", 648.5), w("that", 653.2), DEC), (w("that", 653.2), None, news("nbc_nsa", 48.4))],
                "ovl": [("chip_n3.png", 0.0, None)],
                "note": "HIM, the whole line: '…the encryption model that we were using, that basically protects everything online'"},
    "s8_boot": {"id": "s8_boot", "tone": TOTAL * BEAT, "mus": "feat", "cut": cuts, "ovl": [("chapters.mov", 0.0, None)],
                "note": "THE BUILD IN 35 s, pictures and music only: measure, design, print, wire, assemble, take apart, print again, assemble again, it works"},
}
BEATS = [NEW.get(b["id"], b) for b in v5.BEATS]
