#!/usr/bin/env python3
"""How the search works, for storyboard shots 7.3 and 7.4: 13 s, 1920 x 1080, 30 fps, white on black with one blue
accent, bottom right left empty for the face bubble. Everything shown is real: the passage, its numbers, the
positions, the question's nearest passages and how alike each is.

    python3 video/tools/render_vector_search.py              # all three questions
    python3 video/tools/render_vector_search.py water        # one of: water, bleeding, fire
    -> video/graphics/embedding_map/vector_search_<n>_<name>.mp4 and three stills each

The three passages that light up are the ones the device really returns. It ranks by meaning (the embeddings)
and by matching words together, so they are not always the three nearest points: the clip says so.

  7.3   0.0 - 1.6   a passage from the library, as text
        1.6 - 3.4   the text becomes a list of numbers (its embedding)
        3.4 - 4.6   the list of numbers becomes one point
        4.6 - 6.2   so does every other passage
        6.2 - 8.0   passages that mean similar things sit together: three clusters are named
  7.4   8.0 - 9.3   the question is typed
        9.3 - 10.6  it becomes numbers, then a blue point among the others
       10.6 - 11.5  zoom in: its 40 nearest passages, each as far from it as it is unlike it
       11.5 - 13.0  the three closest light up, with their titles, how alike they are, and the search time

Needs map.json (make_embedding_map.py), Pillow and ffmpeg.
"""
import json
import math
import os
import random
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "graphics", "embedding_map"))
D = json.load(open(os.path.join(OUT, "map.json")))
W, H, FPS, SS = 1920, 1080, 30, 2
SECONDS = 13.0
SEARCH_TIME = "0.3 s"                              # measured on the Pi, 2026-12-07
BLUE, WHITE, GREY, FAINT, BLACK = (70, 140, 255), (255, 255, 255), (150, 150, 150), (70, 70, 70), (0, 0, 0)
MAP = (110, 215, 1390, 1000)
C = (700.0, 615.0)                                 # where the question sits once zoomed in
HELV = "/System/Library/Fonts/Helvetica.ttc"
MENLO = "/System/Library/Fonts/Menlo.ttc"
bold = lambda size: ImageFont.truetype(HELV, size * SS, index=1)
plain = lambda size: ImageFont.truetype(HELV, size * SS, index=0)
mono = lambda size: ImageFont.truetype(MENLO, size * SS, index=1)
F_HEAD, F_CAP, F_TITLE, F_BODY, F_NUM, F_LABEL, F_LIST, F_TINY = bold(54), bold(28), bold(40), plain(31), mono(35), bold(30), bold(27), bold(20)

rnd = random.Random(3)
P = D["points"]
pos = lambda p: (MAP[0] + p["x"] * (MAP[2] - MAP[0]), MAP[3] - p["y"] * (MAP[3] - MAP[1]))
for p in P:
    p["to"] = pos(p)
    p["pop"] = rnd.uniform(0, 1.2)
QD = Q = NEAR = TOP = SHOWN = None                  # set per question by setup()


def setup(qd):
    """Mark the points for one question: its 40 nearest by meaning, and the three the device returns."""
    global QD, Q, NEAR, TOP, SHOWN
    QD, Q = qd, pos(qd)
    for p in P:
        p["near"], p["cos"], p["hit"] = 0, 0.0, 0
    NEAR = []
    for rank, n in enumerate(qd["near"], 1):
        p = P[n["point"]]
        p["near"], p["cos"] = rank, n["cos"]
        NEAR.append(p)
    by_title = {p["title"]: p for p in NEAR}
    TOP = []
    for k, h in enumerate(qd["hits"], 1):
        p = by_title.get(h["title"])                # the entry's nearest passage, if it is among the 40
        if p is None:
            p = P[h["point"]]
            p["near"], p["cos"] = len(NEAR) + 1, h["cos"]
            NEAR.append(p)
        p["hit"] = k
        TOP.append(p)
    cmax, cmin = max(p["cos"] for p in NEAR), min(p["cos"] for p in NEAR)
    for i, p in enumerate(NEAR):                    # distance from the question = how unlike it the passage is
        r = 95 + (cmax - p["cos"]) / (cmax - cmin) * 285
        a = math.radians(-70 + i * 137.5)           # spread round the circle
        p["radial"] = (C[0] + r * math.cos(a), C[1] + r * math.sin(a))
    SHOWN = P[qd["passage"]["point"]]


ease = lambda u: 1 - (1 - max(0.0, min(1.0, u))) ** 3
mix = lambda a, b, u: tuple(int(x + (y - x) * max(0.0, min(1.0, u))) for x, y in zip(a, b))
lerp = lambda a, b, u: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
numbers = lambda vals: "[ " + ", ".join(f"{v:+.3f}".replace("+", " ").replace("-", "−") for v in vals) + ", … ]"


def dot(d, xy, r, col):
    d.ellipse([(xy[0] - r) * SS, (xy[1] - r) * SS, (xy[0] + r) * SS, (xy[1] + r) * SS], fill=col)


def text(d, xy, s, f, col, anchor="la"):
    d.text((xy[0] * SS, xy[1] * SS), s, font=f, fill=col, anchor=anchor)


def wrap(d, s, f, width):
    lines = [""]
    for w in s.split():
        if d.textlength((lines[-1] + " " + w).strip(), font=f) / SS > width:
            lines.append("")
        lines[-1] = (lines[-1] + " " + w).strip()
    return lines


def header(d, s, col=WHITE, sub="", u=1.0, fit=None):
    f, size = F_HEAD, 54
    while d.textlength(fit or s, font=f) / SS > 1700:           # a long question: one size down until it fits
        size -= 2
        f = bold(size)
    text(d, (110, 70), s, f, mix(BLACK, col, u))
    if sub:
        text(d, (112, 150), sub, F_CAP, mix(BLACK, GREY, u))


def card(d, t):
    """0 - 4.6 s: the passage as text, then as numbers, then shrinking to its point."""
    box = (110, 250, 1360, 600)
    if t >= 3.4:                                    # shrink to the point and fly to its place on the map
        u = ease((t - 3.4) / 1.1)
        cx, cy = lerp(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), SHOWN["to"], u)
        w, h = (box[2] - box[0]) * (1 - u), (box[3] - box[1]) * (1 - u)
        if w > 14:
            d.rounded_rectangle([(cx - w / 2) * SS, (cy - h / 2) * SS, (cx + w / 2) * SS, (cy + h / 2) * SS], radius=int(18 * (1 - u) + 4) * SS, outline=WHITE, width=3 * SS)
            text(d, (cx, cy), numbers(QD["passage"]["numbers"][:max(1, int(6 * (1 - u)))]) if u < 0.5 else "", mono(max(8, int(38 * (1 - u)))), mix(WHITE, BLACK, u * 1.6), "mm")
        else:
            dot(d, (cx, cy), 7, WHITE)
        return
    d.rounded_rectangle([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS], radius=18 * SS, outline=WHITE, width=3 * SS)
    a = 1 - ease((t - 1.6) / 0.6)                   # text out
    b = ease((t - 2.0) / 0.6)                       # numbers in
    text(d, (150, 285), QD["passage"]["title"][:52], F_TITLE, WHITE)
    if a > 0:
        for i, ln in enumerate(wrap(d, QD["passage"]["text"], F_BODY, 1160)[:5]):
            text(d, (150, 360 + i * 44), ln, F_BODY, mix(BLACK, GREY, a))
    if b > 0:
        text(d, (150, 400), numbers(QD["passage"]["numbers"]), F_NUM, mix(BLACK, WHITE, b))
        text(d, (150, 480), f"{D['dimensions']} numbers that stand for what it says: its embedding", F_CAP, mix(BLACK, GREY, b))


def cluster_labels(d, u, dim=1.0):
    for name in ("water", "fire", "bleeding"):
        pts = [p["to"] for p in P if p["topic"] == name]
        xs, ys = sorted(x for x, _ in pts), sorted(y for _, y in pts)
        cx, top = xs[len(xs) // 2], ys[len(ys) // 8]
        w = d.textlength(name.upper(), font=F_LABEL) / SS
        d.rectangle([(cx - w / 2 - 8) * SS, (top - 48) * SS, (cx + w / 2 + 8) * SS, (top - 8) * SS], fill=BLACK)
        text(d, (cx, top - 14), name.upper(), F_LABEL, mix(BLACK, WHITE, u * dim), "mb")


def frame(t):
    img = Image.new("RGB", (W * SS, H * SS), BLACK)
    d = ImageDraw.Draw(img)
    # ---------------- 7.3
    if t < 8.0:
        if t < 1.6:
            header(d, "one passage from the library", u=ease(t / 0.4))
        elif t < 3.4:
            header(d, "becomes a list of numbers")
        elif t < 4.6:
            header(d, "a list of numbers is a point")
        elif t < 6.2:
            n = int(D["passages_total"] * ease((t - 4.6) / 1.4))
            header(d, f"{D['passages_total']:,} passages, {n:,} points", sub=f"{len(P):,} of them shown")
        else:
            header(d, "similar meaning, close together", sub=f"{len(P):,} of the {D['passages_total']:,} shown")
        if t < 4.6:
            card(d, t)
        if t >= 4.5:
            for p in P:
                u = ease((t - 4.6 - p["pop"]) / 0.35)
                if p is SHOWN:
                    dot(d, p["to"], 7 - 3.4 * ease((t - 4.6) / 1.0), WHITE)
                elif u > 0:
                    dot(d, p["to"], 3.4 * u, WHITE if p["topic"] else GREY)
        if t >= 6.2:
            cluster_labels(d, ease((t - 6.2) / 0.6))
        return img.resize((W, H), Image.LANCZOS)
    # ---------------- 7.4
    zoom = ease((t - 10.6) / 0.9)                   # 0 = the whole map, 1 = close in on the question
    settle = ease((t - 10.9) / 0.7)                 # the nearest 40 move out to their true distances
    z, centre = 1 + 6 * zoom, lerp(Q, C, zoom)
    place = lambda p: (centre[0] + (p["to"][0] - Q[0]) * z, centre[1] + (p["to"][1] - Q[1]) * z)
    for p in P:
        if p["near"]:
            continue
        col = mix(mix(BLACK, WHITE if p["topic"] else GREY, 0.5), BLACK, zoom * 1.4)
        x, y = place(p)
        if col != BLACK and -20 < x < W + 20 and -20 < y < H + 20:
            dot(d, (x, y), 3.4, col)
    if zoom < 0.3:
        cluster_labels(d, 1.0, dim=0.5 * (1 - zoom / 0.3))
    if zoom > 0:                                    # rings: equal steps of likeness
        for r in (95, 190, 285, 380):
            d.ellipse([(centre[0] - r) * SS, (centre[1] - r) * SS, (centre[0] + r) * SS, (centre[1] + r) * SS], outline=mix(BLACK, FAINT, settle), width=2 * SS)
        text(d, (centre[0], centre[1] - 380 - 12), "closer = means more nearly the same", F_TINY, mix(BLACK, GREY, settle), "mb")
    lit = [ease((t - 11.5 - i * 0.25) / 0.4) for i in range(3)]
    named = [p for p in NEAR if not p["hit"]][:4]
    for p in sorted(NEAR, key=lambda p: p["hit"] > 0):          # the three hits are drawn last, on top
        xy = lerp(place(p), p["radial"], settle)
        k = p["hit"] - 1
        v = lit[k] if k >= 0 else 0.0
        if v > 0:
            d.line([centre[0] * SS, centre[1] * SS, xy[0] * SS, xy[1] * SS], fill=mix(BLACK, BLUE, v), width=3 * SS)
        dot(d, xy, 3.4 + 4.6 * zoom + 4 * v, mix(mix(mix(BLACK, WHITE, 0.5), WHITE, zoom), BLUE, v))
        if v > 0:
            text(d, (xy[0] + 20, xy[1] - 20), f"{k + 1}", F_LABEL, mix(BLACK, BLUE, v), "lb")
        elif p in named and settle > 0.6:           # a few of the others, named, so the neighbourhood reads as one subject
            text(d, (xy[0] + 14, xy[1]), p["title"][:30], F_TINY, mix(BLACK, (120, 120, 120), (settle - 0.6) / 0.4), "lm")
    q = QD["question"]
    if t < 9.3:
        header(d, q[:int(len(q) * min(1.0, (t - 8.0) / 1.0))], BLUE, fit=q)
    elif t < 10.0:
        header(d, q, BLUE)
        text(d, (112, 150), numbers(QD["numbers"]), mono(30), mix(BLACK, BLUE, ease((t - 9.3) / 0.35)))
    elif t < 10.6:
        u = ease((t - 10.0) / 0.6)
        if u < 0.3:
            header(d, q, mix(BLUE, BLACK, u / 0.3))
            text(d, (112, 150), numbers(QD["numbers"]), mono(30), mix(BLUE, BLACK, u / 0.3))
        dot(d, lerp((140, 120), Q, u), 9 + 6 * (1 - u), BLUE)
    else:
        u = ease((t - 10.6) / 0.5)
        header(d, "the question is a point too" if t < 11.5 else "three passages go to the model",
               sub="its nearest passages, out of 88,509" if t < 11.5 else "picked for meaning (how close) and for matching the question's words", u=u)
        dot(d, centre, 11, BLUE)
        d.ellipse([(centre[0] - 11) * SS, (centre[1] - 11) * SS, (centre[0] + 11) * SS, (centre[1] + 11) * SS], outline=WHITE, width=2 * SS)
        for i, p in enumerate(TOP):
            if lit[i] > 0:
                y = 235 + i * 112
                text(d, (1440, y), f"{i + 1}", F_HEAD, mix(BLACK, BLUE, lit[i]))
                for k, ln in enumerate(wrap(d, p["title"], F_LIST, 370)[:3]):
                    text(d, (1500, y + 2 + k * 32), ln, F_LIST, mix(BLACK, WHITE, lit[i]))
        if t >= 12.3:
            text(d, (1440, 235 + 3 * 112), SEARCH_TIME, F_HEAD, mix(BLACK, WHITE, ease((t - 12.3) / 0.35)))
    return img.resize((W, H), Image.LANCZOS)


def main():
    import sys
    want = sys.argv[1:] or [q["name"] for q in D["questions"]]
    for n, qd in enumerate(D["questions"], 1):
        if qd["name"] not in want:
            continue
        setup(qd)
        stem = os.path.join(OUT, f"vector_search_{n}_{qd['name']}")
        with tempfile.TemporaryDirectory() as tmp:
            frames = int(SECONDS * FPS)
            for i in range(frames):
                frame(i / FPS).save(os.path.join(tmp, f"f{i:04d}.png"))
            for name, t in (("numbers", 2.9), ("map", 7.6), ("result", 12.9)):
                frame(t).save(f"{stem}_still_{name}.png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png"),
                            "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", stem + ".mp4"], check=True)
            print(stem + ".mp4", os.path.getsize(stem + ".mp4") // 1024, "KB,", frames, "frames")


if __name__ == "__main__":
    main()
