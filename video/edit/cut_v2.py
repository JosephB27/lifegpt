"""Cut v2 of the lifegpt video. Read by build.py.

What changed from v1: it says what LifeGPT is in the first 30 seconds, the news plays over footage, the build
is told in order with the glasses clips (measure, design, wire, print, "looks like a bomb", redesign, four days of
it not working, the screen turning on), every picture and text is timed to the word it belongs to, and the
song is in.

Times in "a" are seconds of footage/a_roll/floating_head.mov. w("word", after) is the moment a word is said.
"mus" is the music level for the beat: feat (song up, original), bed (instrumental under the voice, the
default), low, off.
"""
import hashlib
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageOps

import build
from cut_v1 import GREY, H, W, WHITE, badge, bold, bubble, label

NAME = "lifegpt_cut_v2"
V, WORK = build.V, build.WORK
p = lambda n: os.path.join(WORK, n)

# music: where the song is in the original file, and how loud
INSTRUMENTAL_LEAD = 2.57          # the original has this much more lead-in than the instrumental
FEAT_DB, BED_DB, LOW_DB = -7.0, -15.0, -19.0     # original is -11.6 LUFS, instrumental -18.7; dialogue is -16.7
FADE_OUT = 3.0
MUSIC = [                         # the song restarts at "start" so that "song" seconds lands on the first frame of "on"
    {"start": "s0_title", "song": 3.01, "snap": False},        # intro
    {"start": "w_power", "on": "s5_card", "song": 90.34},      # chorus on the three questions
    {"start": "s8_body", "on": "s8_print", "song": 186.38},    # solo on the print
    {"start": "s8_reprint", "on": "s8_boot", "song": 212.58},  # chorus on the first boot
    {"start": "s10_50", "on": "s10_end", "song": 281.26},      # last chorus on the end card
]
BEAT = 0.5454                     # 110 BPM

_words = json.load(open(os.path.join(build.HERE, "floating_head_words.json")))


def w(word, after):
    """("s", t): when `word` is first said at or after `after` seconds of the take."""
    for x in _words:
        if x["s"] >= after and x["w"].strip().lower().strip(".,?!\"'") == word.lower():
            return ("s", x["s"])
    raise KeyError((word, after))


s = lambda t: ("s", t)
g = lambda *a: ("g",) + a
st = lambda *a: ("stock",) + a
dim = lambda src, k=0.45: ("dim", src, k)
A, B, C = (1.0, 0.5, 0.5), (1.12, 0.5, 0.35), (1.15, 0.5, 0.35)
WALK = os.path.join(V, "footage", "device", "IMG_2658_feedback_walkthrough.MOV")


def pieces(spans):
    return [x for a, b in spans for x in build.resolve(a, b)]


def tmap(spans, t):
    acc = 0.0
    for a, b in pieces(spans):
        if t < a:
            return acc
        if t <= b:
            return acc + t - a
        acc += b - a
    return acc


# the search graphic: (moment in the take, moment in the graphic). The graphic's own clock:
# 0 passage as text, 1.6 text -> numbers, 3.4 numbers -> one point, 4.6 every passage -> points, 6.2 clusters named,
# 8 question typed, 9.3 -> numbers -> blue point, 10.6 zoom to its neighbours, 11.5 three light up, 12.3 search time
S7C = [(391.2, 405.6)]
K7C = [(391.2, 0.0), (398.25, 1.6), (400.9, 3.4), (402.3, 4.6), (403.9, 6.2), (405.5, 8.0)]
S7D = [(405.8, 420.1)]
K7D = [(405.98, 8.0), (407.7, 9.3), (409.1, 10.6), (409.9, 10.6), (411.3, 11.5), (413.2, 12.3), (414.5, 12.99)]


def keyed(spans, keys, question="water"):
    """The search graphic drawn again frame by frame so each stage arrives on the word in `keys`."""
    ks = [(tmap(spans, a), b) for a, b in keys]
    total = sum(e - a for a, e in pieces(spans))
    out = p("gfx_" + hashlib.md5(json.dumps([ks, total, question]).encode()).hexdigest()[:10] + ".mp4")
    if os.path.exists(out):
        return out
    sys.path.insert(0, os.path.join(V, "tools"))
    import render_vector_search as r
    r.setup([x for x in r.D["questions"] if x["name"] == question][0])
    tmp = out + "_frames"
    os.makedirs(tmp, exist_ok=True)
    n = int(round(total * 30))
    for i in range(n):
        t = i / 30
        gt = ks[0][1] if t <= ks[0][0] else ks[-1][1]
        for (t0, g0), (t1, g1) in zip(ks, ks[1:]):
            if t0 <= t <= t1:
                gt = g0 + (g1 - g0) * (t - t0) / max(1e-6, t1 - t0)
        r.frame(gt).save(os.path.join(tmp, f"f{i:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(tmp, "f%04d.png"),
                    "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", out], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    return out


def photo(name, rel, yf=0.5, xf=0.5, zoom=1.0, contain=False):
    """A still cut to 16:9 (yf / xf = where to look, zoom > 1 = tighter), ready for the slow push-in."""
    out = p(name)
    if not os.path.exists(out):
        im = ImageOps.exif_transpose(Image.open(os.path.join(V, rel))).convert("RGB")
        if contain:                                         # the whole picture, on its own background colour
            bg = Image.new("RGB", (2880, 1620), im.getpixel((4, 4)))
            im.thumbnail((2880, 1500), Image.LANCZOS)
            bg.paste(im, ((2880 - im.width) // 2, (1620 - im.height) // 2))
            bg.save(out)
            return ("photo", out, 1.0, 1.05)
        cw = im.width / zoom
        ch = cw * 9 / 16
        if ch > im.height:
            ch = im.height / zoom
            cw = ch * 16 / 9
        x, y = (im.width - cw) * xf, (im.height - ch) * yf
        im.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((2880, 1620), Image.LANCZOS).save(out)
    return ("photo", out)


def big(name, text, size=150, y=0.62):
    """Big white word over footage, soft shadow, no box."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = bold(size)
    for i, line in enumerate(text.split("\n")):
        tw = d.textlength(line, font=f)
        xy = ((W - tw) / 2, H * y + i * size * 1.1 - size / 2)
        for off in (10, 6, 3):
            d.text((xy[0] + off, xy[1] + off), line, font=f, fill=(0, 0, 0, 90))
        d.text(xy, line, font=f, fill=WHITE)
    img.save(p(name))


def questions(name, n):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lines = ["How do I make creek water safe to drink?", "I cut my leg and it won't stop bleeding.",
             "It's pouring rain and everything's soaked.\nHow do I start a fire?"]
    y = 250
    for i, t in enumerate(lines[:n], 1):
        d.text((190, y), f"{i}", font=bold(84), fill=(70, 140, 255, 255))
        d.multiline_text((290, y + 6), t, font=bold(72), fill=WHITE, spacing=16)
        y += 100 * (t.count("\n") + 1) + 90
    img.save(p(name))


def clock(name, sec, speed=4):
    """Top right: the speed badge with the real seconds next to it (top left is where the device is held)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x1, y0 = W - 60, 60
    x0 = x1 - 250
    d.rounded_rectangle((x0, y0, x1, y0 + 96), radius=22, fill=WHITE)
    for k in range(2):
        tx = x0 + 28 + k * 36
        d.polygon([(tx, y0 + 26), (tx, y0 + 70), (tx + 34, y0 + 48)], fill=(0, 0, 0, 255))
    d.text((x0 + 116, y0 + 18), f"{speed}×", font=bold(60), fill=(0, 0, 0, 255))
    d.rounded_rectangle((x0 - 230, y0, x0 - 20, y0 + 96), radius=22, fill=(0, 0, 0, 175))
    d.text((x0 - 205, y0 + 14), f"0:{sec:02d}", font=bold(66), fill=WHITE)
    img.save(p(name))


def make_assets(work):
    bubble(work)
    big("title.png", "LifeGPT", 260, 0.5)
    big("end.png", "LifeGPT", 240, 0.44)
    big("end_sub.png", "runs on a Raspberry Pi · no internet", 64, 0.64)
    for n, t in (("n1", "FRANCE · OCT 2026"), ("n2", "USA · NOV 13, 2026"), ("n3", "THIS WEEK")):
        label(p(f"chip_{n}.png"), t, 46, "tl")
    big("b_700.png", "700 stores", 190)
    big("b_50c.png", "50°C", 240)
    big("b_router.png", "one bad router", 150)
    big("b_grounded.png", "every flight grounded", 150)
    big("b_pq.png", "“post-quantum”", 170)
    big("b_cracks.png", "cracks?", 190)
    label(p("quote_tape.png"), "“layer on layer on layer of duct tape”", 64, "bc")
    label(p("t_nowifi.png"), "no Wi-Fi · no cloud", 72, "bl")
    label(p("t_10k_a.png"), "$10,000+", 120, "br")
    label(p("t_10k_b.png"), "$10,000+", 120, "br", strike=True)
    label(p("t_wea.png"), "WorldEndArchive · Hugging Face", 56, "bl")
    label(p("t_100k.png"), "116,801 entries", 84, "br")
    label(p("t_counts1.png"), "116,801 → 31,998 entries", 64, "bc")
    label(p("t_counts2.png"), "116,801 → 31,998 entries → 88,509 passages · 289 MB", 60, "bc")
    label(p("t_1b.png"), "~1 billion parameters", 72, "bl")
    label(p("t_whisper.png"), "voice → text  ·  Whisper", 60, "bl")
    label(p("t_only.png"), "no new info. only what's in the library.", 60, "bc")
    label(p("t_rag.png"), "RAG = retrieval-augmented generation", 64, "bc")
    label(p("t_50.png"), "$50", 140, "br")
    label(p("t_4days.png"), "4 days", 140, "br")
    label(p("t_v1.png"), "v1: plugged in", 64, "bl")
    label(p("t_v2.png"), "v2: battery + solar", 64, "bl")
    for i, t in enumerate(["How do I make creek water safe to drink?", "I cut my leg and it won't stop bleeding.",
                           "It's pouring rain and everything's soaked. How do I start a fire?"], 1):
        label(p(f"t_q{i}.png"), f"{i}.  {t}", 50, "bc")
        questions(f"q{i}.png", i)
    for sec in range(0, 16):
        clock(f"clock_{sec:02d}.png", sec)
    for sec in (6, 10, 13):
        label(p(f"real_{sec}.png"), f"{sec} s real time", 76, "tr")


def wait(bid, a, b, note, mus="low"):
    """The device working, 4x, with the badge and a clock that counts the real seconds."""
    n = int(b - a)
    return {"id": bid, "fast": (a, b, 4), "zoom": A, "mus": mus, "note": note,
            "ovl": [(f"clock_{x:02d}.png", x / 4, (x + 1) / 4) for x in range(n + 1)]}


SKETCH = photo("ph_sketch.png", "footage/photos/01_sketches/IMG_2588.jpg", 0.45, 0.5, 1.15)
PINS = photo("ph_pins.png", "footage/photos/04_wiring_debug/IMG_2621.jpg", 0.5, 0.5, 1.1)
COUPON = photo("ph_coupon.png", "footage/photos/03_coupons/IMG_2614.jpg", 0.5, 0.5, 1.0)
RENDER = photo("ph_render2.png", "graphics/case_round4_front_side.jpg", contain=True)
MIC = photo("ph_mic.png", "plan/lifegpt_video/assets/parts/mic_kinobo_mini_usb.jpg", 0.6, 0.5, 1.0)
HERO = lambda t=12.0: dim(g("2680", t, 0.6), 0.5)

BEATS = [
    # ---- cold open: it works (no music)
    {"id": "s0_ask", "a": [(863.75, 867.1)], "zoom": A, "mus": "off", "note": "cold open: 'I cut my leg and it won't stop bleeding'"},
    wait("s0_wait", 867.1, 877.3, "the device working, 4x", mus="off"),
    {"id": "s0_go", "a": [(877.3, 879.75)], "zoom": A, "mus": "off", "ovl": [("real_10.png", 0, 1.3)], "note": "'here we go': the sources"},
    {"id": "s0_title", "tone": 8 * BEAT, "tone_gain": 0.0, "mus": "feat", "cut": [(0, None, HERO(12.0))],
     "ovl": [("title.png", 0.0, None)], "note": "TITLE over the device, song starts"},

    # ---- what it is, in 25 seconds
    {"id": "p_what", "a": [(216.89, 223.95)], "zoom": A, "cut": [(w("looks", 221), None, g("2680", 27.5, 0.6))],
     "note": "LifeGPT is this physical device that I made"},
    {"id": "p_local", "a": [(224.6, 231.84)], "zoom": B, "cut": [(w("raspberry", 228), None, g("2692", 131.3, 0.6))],
     "note": "a local AI, a Raspberry Pi in here"},
    {"id": "p_nowifi", "a": [(541.0, 544.62)], "zoom": A, "ovl": [("t_nowifi.png", w("no", 542.5), None)], "note": "no Wi-Fi, no cloud"},
    {"id": "p_hold", "a": [(698.6, 701.6)], "zoom": B, "cut": [(0.0, None, g("2691", 145.6, 0.85))], "note": "hold the button, talk, let go, read"},

    # ---- why
    {"id": "s1_weird", "a": [(8.6, 20.6)], "zoom": A, "note": "the world has felt a little weird"},
    {"id": "s1_doom", "a": [(30.5, 40.6)], "zoom": B, "note": "a lot of AI doom going around"},
    {"id": "s2_france", "a": [(604.2, 613.1)], "zoom": A,
     "cut": [(w("fridges", 606), w("cranked", 609), st("fridge_aisle", 2.0)), (w("cranked", 609), w("all", 611.5), st("fridge_aisle", 13.0)),
             (w("all", 611.5), None, st("empty_shelves", 0.5))],
     "ovl": [("chip_n1.png", 0.2, None), ("b_700.png", w("700", 607), w("cranked", 609)), ("b_50c.png", w("50", 610), w("all", 611.5))],
     "note": "news: fridges, over supermarket footage"},
    {"id": "s2_usa", "a": [(613.2, 619.76), (626.8, 630.86)], "zoom": B,
     "cut": [(w("every", 617), s(619.75), st("planes_gate", 3.0)), (s(626.81), w("layer", 628.5), st("board_cancelled2", 1.0))],
     "ovl": [("chip_n2.png", 0.2, None), ("b_router.png", w("one", 615), w("and", 616.6)), ("b_grounded.png", w("every", 617), s(619.75)),
             ("quote_tape.png", w("layer", 628.5), None)], "note": "news: ground stop, duct tape"},
    {"id": "s2_nsa", "a": [(643.4, 655.6)], "zoom": A,
     "cut": [(w("post", 646), w("because", 647.5), st("server_room", 1.0)), (w("cracks", 650), w("that", 653.2), st("hacker_screens", 3.0)),
             (w("that", 653.2), None, st("data_center", 2.0))],
     "ovl": [("chip_n3.png", 0.2, None), ("b_pq.png", w("post", 646), w("because", 647.5)), ("b_cracks.png", w("cracks", 650), w("that", 651.6))],
     "note": "news: post-quantum"},
    {"id": "s2_scary", "a": [(656.2, 657.7)], "zoom": B, "note": "'so yeah, it's a bit scary' (music stops after this)"},

    {"id": "s3_ready", "a": [(57.6, 66.5)], "zoom": A, "mus": "off", "note": "whatever breaks next, I want to be ready"},
    {"id": "s3_tp", "a": [(66.7, 73.0)], "zoom": C, "mus": "off", "note": "the idiot in line for toilet paper"},
    {"id": "s3_ironic", "a": [(83.9, 90.8)], "zoom": A, "mus": "off", "note": "the solution to the AI problem is AI"},

    {"id": "w_power", "a": [(182.3, 196.3)], "zoom": B, "note": "if the power goes out, no internet, no AI (music back)"},
    {"id": "w_know", "a": [(202.4, 210.3)], "zoom": A, "note": "the knowledge I should have by my side"},
    {"id": "w_book", "a": [(210.8, 216.9)], "zoom": B, "note": "most people have a book. 'I have this.'"},

    # ---- the idea
    {"id": "s4_10k", "a": [(94.0, 106.3)], "zoom": A,
     "ovl": [("t_10k_a.png", w("tens", 99), w("not", 104.5)), ("t_10k_b.png", w("not", 104.5), None)], "note": "you don't need a $10k machine"},
    {"id": "s5_pi", "a": [(141.0, 149.1)], "zoom": B,
     "cut": [(w("raspberry", 143), w("and", 146.4), g("2674", 0.3, 0.6)), (w("3d", 147), None, g("2678", 2.5, 0.25))],
     "note": "a Pi in a drawer, a 3D printer"},
    {"id": "s5_three", "a": [(255.0, 257.5)], "zoom": A, "note": "it had to answer three questions"},
    {"id": "s5_card", "tone": 12 * BEAT, "tone_gain": 0.0, "mus": "feat", "cut": [(0, None, HERO(14.0))],
     "ovl": [("q1.png", 0.0, 4 * BEAT), ("q2.png", 4 * BEAT, 8 * BEAT), ("q3.png", 8 * BEAT, None)],
     "note": "the three questions, one per bar, chorus"},

    # ---- the library
    {"id": "s6_hf", "a": [(658.0, 669.8)], "zoom": A, "cut": [(w("hugging", 659), 3.2, g("2681", 20.0, 0.45))],
     "ovl": [("t_wea.png", w("world", 662.5), w("there's", 664.5)), ("t_100k.png", w("hundred", 665), None)], "note": "Hugging Face, WorldEndArchive"},
    {"id": "s6_counts", "a": [(670.0, 680.95)], "zoom": B, "cut": [(0.0, s(672.8), g("2688", 52.0, 0.45))],
     "ovl": [("t_counts1.png", s(676.2), s(678.7)), ("t_counts2.png", s(678.7), None)], "note": "32,000 entries, 88,000 passages"},

    # ---- how it works
    {"id": "s7_tiny", "a": [(267.3, 270.9), (276.85, 279.9)], "zoom": A, "mus": "low", "ovl": [("t_1b.png", w("billion", 269.5), s(277.0))],
     "note": "the model is tiny / dumb and slow"},
    {"id": "s7_memory", "a": [(287.6, 291.5)], "zoom": B, "mus": "low", "note": "never let it answer from memory"},
    {"id": "s7_voice", "a": [(373.2, 378.7)], "zoom": A, "mus": "low", "cut": [(w("small", 375), None, g("2691", 147.2, 0.85))],
     "ovl": [("t_whisper.png", w("turns", 376), None)], "note": "hold the button: voice -> text"},
    {"id": "s7_embed", "a": S7C, "bubble": True, "mus": "low", "cut": [(0, None, ("vid", keyed(S7C, K7C), 0, None))],
     "note": "GRAPHIC on the words: passage, 'embeddings', 'lists of numbers', points"},
    {"id": "s7_search", "a": S7D, "bubble": True, "mus": "low", "cut": [(0, None, ("vid", keyed(S7D, K7D), 0, None))],
     "note": "GRAPHIC on the words: 'my question', 'numbers too', 'three closest', 'fraction of a second'"},
    {"id": "s7_job", "a": [(422.1, 427.9), (428.3, 433.3)], "zoom": A, "mus": "low", "cut": [(w("read", 423.8), s(427.9), g("2691", 163.5, 0.78))],
     "ovl": [("t_only.png", w("anything", 429), None)], "note": "the model's only job"},
    {"id": "s7_rag", "a": [(433.7, 436.3)], "zoom": B, "mus": "low", "ovl": [("t_rag.png", w("retrieval", 434.5), None)], "note": "that's RAG"},
    {"id": "s7_takeaway", "a": [(450.3, 457.9)], "zoom": A, "mus": "low", "note": "small model, narrow job: actually really good"},

    # ---- the build, in order
    {"id": "s8_body", "a": [(695.0, 698.55)], "zoom": B, "note": "then the body: like a walkie-talkie"},
    {"id": "s8_parts", "a": [(702.0, 706.49)], "zoom": A,
     "cut": [(w("button", 702.8), w("two", 703.6), g("2687", 58.5, 0.8)), (w("two", 703.6), w("usb", 704.8), g("2695", 269.3, 0.8)),
             (w("usb", 704.8), s(705.6), MIC)],
     "ovl": [("t_50.png", w("50", 705.8), None)], "note": "a button, a screen, a mic: about 50 bucks"},
    {"id": "s8_calipers", "a": [(793.4, 797.9)], "zoom": B,
     "cut": [(w("calipers", 795.3), w("measured", 796.1), g("2681", 15.6, 0.6)), (w("measured", 796.1), None, SKETCH)],
     "note": "calipers, the pencil sketches"},
    {"id": "s8_agent", "a": [(709.9, 716.1)], "zoom": A,
     "cut": [(w("numbers", 711.6), w("designed", 713.9), g("2677", 16.5, 0.45)), (w("designed", 713.9), None, g("2676", 1.0, 0.42))],
     "note": "gave the numbers to an AI agent, it designed the case"},
    {"id": "s8_wires", "a": [(717.8, 722.7)], "zoom": B,
     "cut": [(w("wrote", 718.2), w("and", 720.5), g("2681", 24.0, 0.45)), (w("and", 720.5), w("wires", 721.7), g("2682", 8.6, 0.3)),
             (w("wires", 721.7), None, g("2682", 38.0, 0.6))],
     "note": "it wrote the code and told me which wire goes where"},
    {"id": "s8_meat", "a": [(731.85, 737.7)], "zoom": C, "cut": [(w("physical", 734.7), None, g("2687", 74.0, 0.6))],
     "note": "'a meat proxy for my agent'"},
    {"id": "s8_feedback", "a": [(743.55, 749.5)], "zoom": A, "cut": [(w("record", 744.4), w("this", 747.2), ("clip", WALK, 10.0, 0.35))],
     "note": "feedback videos back to the agent / 'borderline not even my project'"},
    {"id": "s8_print", "tone": 12 * BEAT, "mus": "feat",
     "cut": [(0, 2 * BEAT, ("tl", "2026-12-04_17-39-01", 5.4)), (2 * BEAT, 2 * BEAT, ("tl", "2026-12-05_19-48-42", 3.5)),
             (4 * BEAT, 2 * BEAT, ("tl", "2026-12-07_19-37-12", 3.5)), (6 * BEAT, 2 * BEAT, g("2688", 9.5, 0.4)),
             (8 * BEAT, 2 * BEAT, g("2688", 13.2, 0.45)), (10 * BEAT, None, g("2685", 61.0, 0.6))],
     "note": "PRINT: timelapses, plate out, parts on the table, cut on the beat (solo)"},
    {"id": "s8_v1", "a": [(485.6, 488.24), (492.3, 495.2)], "zoom": A, "note": "the first one the AI generated: 'looks like a bomb'"},
    {"id": "s8_toronto", "a": [(499.0, 503.6)], "zoom": B, "note": "can't take that on a plane to Toronto"},
    {"id": "s8_te", "a": [(523.6, 528.8)], "zoom": B, "note": "Teenage Engineering"},
    {"id": "s8_spice", "a": [(537.6, 540.3)], "zoom": A, "cut": [(w("spice", 538.8), None, RENDER)], "note": "told the agent: spice it up"},
    {"id": "s8_reprint", "tone": 8 * BEAT, "mus": "feat",
     "cut": [(0, 2 * BEAT, g("2688", 1.5, 0.3)), (2 * BEAT, 2 * BEAT, g("2684", 20.5, 0.5)), (4 * BEAT, 2 * BEAT, g("2678", 20.5, 0.4)),
             (6 * BEAT, None, g("2695", 18.5, 0.5))], "note": "REPRINT: printer, two lids, the new lid, new parts (solo again)"},
    {"id": "s8_hard", "a": [(752.8, 756.4)], "zoom": B, "cut": [(w("hard", 753.9), 1.3, g("2694", 86.0, 0.7)), (w("definitely", 755.2), None, g("2693", 64.5, 0.5))],
     "note": "definitely not one shot"},
    {"id": "s8_days", "a": [(760.8, 766.1)], "zoom": A, "cut": [(w("four", 761.4), w("think", 763.7), g("2686", 10.5, 0.5)), (w("think", 763.7), None, g("2693", 206.0, 0.6))],
     "ovl": [("t_4days.png", w("four", 761.4), w("think", 763.7))], "note": "four days of nothing else"},
    {"id": "s8_pins", "a": [(767.0, 771.65)], "zoom": C, "cut": [(w("reason", 768.8), None, PINS)], "note": "the AI told me the wrong pins"},
    {"id": "s8_first", "a": [(780.8, 788.3)], "zoom": B,
     "cut": [(w("finally", 783), 1.5, g("2692", 159.3, 0.65)), (w("screen", 783.9), 1.4, g("2692", 196.5, 0.75)), (w("this", 786), None, g("2691", 66.5, 0.8))],
     "note": "worth it: the screen turned on for the first time"},
    {"id": "s8_boot", "tone": 8 * BEAT, "mus": "feat", "cut": [(0, 4 * BEAT, g("2680", 7.5, 0.55)), (4 * BEAT, None, g("2680", 13.0, 0.6))],
     "note": "FIRST BOOT hero shots (chorus)"},

    # ---- demo
    {"id": "s9_q1", "a": [(821.2, 825.75)], "zoom": A, "mus": "low", "ovl": [("t_q1.png", 0.2, None)], "note": "Q1 asked"},
    wait("s9_q1wait", 825.75, 832.2, "Q1 wait, 4x"),
    {"id": "s9_q1ans", "a": [(832.2, 835.45)], "zoom": A, "mus": "low", "ovl": [("real_6.png", 0, 1.3)], "note": "Q1 sources"},
    {"id": "s9_q2", "a": [(880.2, 890.9)], "zoom": A, "mus": "low", "ovl": [("t_q2.png", 0.0, None)], "note": "Q2 (asked in the cold open): reading the sources"},
    {"id": "s9_q3", "a": [(911.52, 915.7)], "zoom": A, "mus": "low", "ovl": [("t_q3.png", 0.2, None)], "note": "Q3 asked"},
    wait("s9_q3wait", 915.7, 928.55, "Q3 wait, 4x"),
    {"id": "s9_q3ans", "a": [(928.55, 933.7)], "zoom": A, "mus": "low", "ovl": [("real_13.png", 0, 1.3)], "note": "Q3 sources"},

    # ---- outro
    {"id": "s10_50", "a": [(544.5, 548.6)], "zoom": A, "note": "50 bucks of parts and a Pi I had laying around"},
    {"id": "s10_v1", "a": [(551.6, 554.55)], "zoom": B, "cut": [(w("plugged", 554), None, g("2680", 0.2, 0.45))],
     "ovl": [("t_v1.png", w("v1", 552.3), None)], "note": "v1 needs to be plugged in"},
    {"id": "s10_v2", "a": [(564.0, 571.95)], "zoom": A, "ovl": [("t_v2.png", w("solar", 567.4), None)], "note": "v2: solar + battery"},
    {"id": "s10_worry", "a": [(590.4, 599.3)], "zoom": C, "note": "it might be the thing that's still working"},
    {"id": "s10_this", "a": [(599.5, 603.5)], "zoom": A, "note": "'that's what LifeGPT is'"},
    {"id": "s10_end", "tone": 12 * BEAT, "tone_gain": 0.0, "mus": "feat", "cut": [(0, None, HERO(28.0))],
     "ovl": [("end.png", 0.0, None), ("end_sub.png", 2 * BEAT, None)], "note": "END over the device, last chorus, fade"},
]
