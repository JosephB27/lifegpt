"""Cut v1 of the lifegpt video: the beats in order, and the text cards they use. Read by build.py.

Times in "a" are seconds of footage/a_roll/floating_head.mov (transcript: edit/floating_head_transcript.txt).
Glasses clips are used without their sound. No music yet: "tone" beats are where it is featured.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

import build

NAME = "lifegpt_cut_v1"
W, H = 1920, 1080
ARIAL = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"        # has the arrow; Helvetica does not
bold = lambda size: ImageFont.truetype(ARIAL, size)
WHITE, GREY, BLUE = (255, 255, 255, 255), (170, 170, 170, 255), (70, 140, 255, 255)
GFX = os.path.join(build.V, "graphics", "embedding_map")

DEMO = (1.25, 0.0, 0.6)          # punch in on the device, held up on the left of the frame
A, B, C = (1.0, 0.5, 0.5), (1.12, 0.5, 0.35), (1.15, 0.5, 0.35)   # talking-head framings to alternate on jump cuts

dur = lambda spans: sum(e - s for a, b in spans for s, e in build.resolve(a, b))
S7C = [(391.2, 405.6)]            # "every one of those 88,000 passages ... lists of numbers"
S7D = [(405.8, 414.76)]           # "my question gets turned into numbers too ... fraction of a second"


# ---------------------------------------------------------------- text cards

def card(name, lines, gap=30):
    """Black card, lines = [(text, size, colour)], centred."""
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    hs = [d.textbbox((0, 0), t, font=bold(s))[3] for t, s, _ in lines]
    y = (H - sum(hs) - gap * (len(lines) - 1)) / 2
    for (t, s, c), h in zip(lines, hs):
        w = d.textlength(t, font=bold(s))
        d.text(((W - w) / 2, y), t, font=bold(s), fill=c[:3])
        y += h + gap
    img.save(name)


def label(name, text, size=56, pos="bl", strike=False, colour=WHITE):
    """Text on a dark rounded box over the picture. pos: bl, br, tl, tr, bc (bottom centre), c (centre)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = bold(size)
    lines = text.split("\n")
    ws = [d.textlength(t, font=f) for t in lines]
    lh = int(size * 1.25)
    bw, bh, pad, m = max(ws), lh * len(lines), int(size * 0.45), 60
    x = {"l": m + pad, "r": W - m - pad - bw, "c": (W - bw) / 2}[pos[-1] if pos != "c" else "c"]
    y = {"b": H - m - pad - bh - 20, "t": m + pad, "c": (H - bh) / 2}[pos[0]]
    d.rounded_rectangle((x - pad, y - pad * 0.7, x + bw + pad, y + bh + pad * 0.7), radius=18, fill=(0, 0, 0, 175))
    for i, (t, w) in enumerate(zip(lines, ws)):
        d.text((x, y + i * lh), t, font=f, fill=colour)
        if strike:
            d.line((x - 8, y + i * lh + lh * 0.48, x + w + 8, y + i * lh + lh * 0.48), fill=(255, 70, 70, 255), width=max(6, size // 9))
    img.save(name)


def badge(name, speed):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = W - 60 - 250, 60, W - 60, 60 + 96
    d.rounded_rectangle((x0, y0, x1, y1), radius=22, fill=WHITE)
    for k in range(2):
        tx = x0 + 28 + k * 36
        d.polygon([(tx, y0 + 26), (tx, y1 - 26), (tx + 34, (y0 + y1) / 2)], fill=(0, 0, 0, 255))
    d.text((x0 + 116, y0 + 18), f"{speed}×", font=bold(60), fill=(0, 0, 0, 255))
    img.save(name)


def bubble(work):
    d = build.BUB_D
    m = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(m).ellipse((8, 8, d * 4 - 8, d * 4 - 8), fill=255)
    m.resize((d, d), Image.LANCZOS).save(os.path.join(work, "bubble_mask.png"))
    r = Image.new("RGBA", ((d + 12) * 4, (d + 12) * 4), (0, 0, 0, 0))
    ImageDraw.Draw(r).ellipse((12, 12, (d + 12) * 4 - 12, (d + 12) * 4 - 12), outline=WHITE, width=20)
    r.resize((d + 12, d + 12), Image.LANCZOS).save(os.path.join(work, "bubble_ring.png"))


def retimed(out, question, ta, tb, seconds, hold=0.9):
    """Part ta..tb of the search graphic drawn again to last `seconds`, finishing `hold` early, so it stays smooth."""
    if os.path.exists(out):
        return
    sys.path.insert(0, os.path.join(build.V, "tools"))
    import render_vector_search as r
    r.setup([x for x in r.D["questions"] if x["name"] == question][0])
    tmp = out + "_frames"
    os.makedirs(tmp, exist_ok=True)
    n = int(round(seconds * 30))
    for i in range(n):
        u = min(1.0, (i / 30) / max(0.1, seconds - hold))
        r.frame(ta + (tb - ta - 0.01) * u).save(os.path.join(tmp, f"f{i:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(tmp, "f%04d.png"),
                    "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", out], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


QUESTIONS = ["1.  How do I make creek water safe to drink?",
             "2.  I cut my leg and it won't stop bleeding.",
             "3.  It's pouring rain and everything's soaked.\n     How do I start a fire?"]


def make_assets(work):
    p = lambda n: os.path.join(work, n)
    bubble(work)
    card(p("card_title.png"), [("LifeGPT", 230, WHITE)])
    card(p("card_end.png"), [("LifeGPT", 230, WHITE), ("runs on a Raspberry Pi · no internet", 58, GREY)], gap=60)
    card(p("card_n1.png"), [("FRANCE · OCT 2026", 50, GREY), ("700 grocery stores", 150, WHITE), ("fridges hacked to 50°C", 96, WHITE)], gap=46)
    card(p("card_n2.png"), [("USA · NOV 13, 2026", 50, GREY), ("one bad router", 150, WHITE), ("every flight grounded", 96, WHITE)], gap=46)
    card(p("card_n3.png"), [("THIS WEEK", 50, GREY), ("“post-quantum”", 150, WHITE), ("the NSA says: switch now", 96, WHITE)], gap=46)
    label(p("chip_n1.png"), "FRANCE · OCT 2026", 44, "tl")
    label(p("chip_n2.png"), "USA · NOV 13, 2026", 44, "tl")
    label(p("chip_n3.png"), "THIS WEEK", 44, "tl")
    label(p("quote_tape.png"), "“layer on layer on layer of duct tape”", 64, "bc")
    label(p("t_10k.png"), "$10,000+", 120, "br", strike=True)
    label(p("t_wea.png"), "WorldEndArchive · Hugging Face", 56, "bl")
    label(p("t_counts.png"), "116,801 → 31,998 entries → 88,509 passages · 289 MB", 60, "bc")
    label(p("t_289.png"), "289 MB", 120, "br")
    label(p("t_1b.png"), "~1 billion parameters", 72, "bl")
    label(p("t_whisper.png"), "voice → text  ·  Whisper", 60, "bl")
    label(p("t_only.png"), "no new info. only what's in the library.", 60, "bc")
    label(p("t_rag.png"), "RAG = retrieval-augmented generation", 64, "bc")
    label(p("t_50.png"), "$50", 140, "br")
    label(p("t_v1.png"), "v1: plugged in", 64, "bl")
    label(p("t_v2.png"), "v2: battery + solar", 64, "bl")
    for i, t in enumerate(["How do I make creek water safe to drink?", "I cut my leg and it won't stop bleeding.",
                           "It's pouring rain and everything's soaked. How do I start a fire?"], 1):
        label(p(f"t_q{i}.png"), f"{i}.  {t}", 46, "bc")
    for i in range(1, 4):                                   # the three questions, one more line each time
        img = Image.new("RGB", (W, H), (0, 0, 0))
        d = ImageDraw.Draw(img)
        y = 300
        for t in QUESTIONS[:i]:
            d.multiline_text((250, y), t, font=bold(62), fill=(255, 255, 255), spacing=18)
            y += 96 * (t.count("\n") + 1) + 60
        img.save(p(f"card_q{i}.png"))
    badge(p("badge_4x.png"), 4)
    for s in range(0, 16):
        label(p(f"clock_{s:02d}.png"), f"0:{s:02d}", 72, "tl")
    for s in (6, 10, 13):
        label(p(f"real_{s}.png"), f"{s} s real time", 84, "tl")
    retimed(p("gfx_7c.mp4"), "water", 0.0, 8.0, dur(S7C))
    retimed(p("gfx_7d.mp4"), "water", 8.0, 13.0, dur(S7D))


def wait(bid, a, b, note):
    """The device working, 4x, with the badge and a clock that counts the real seconds."""
    n = int(b - a)
    ovl = [("badge_4x.png", 0, None)] + [(f"clock_{s:02d}.png", s / 4, (s + 1) / 4) for s in range(n + 1)]
    return {"id": bid, "fast": (a, b, 4), "zoom": DEMO, "ovl": ovl, "note": note}


g = lambda *a: ("g",) + a
gfx = lambda n: ("vid", os.path.join(build.WORK, n), 0, None)

BEATS = [
    # 0 cold open
    {"id": "s0_ask", "a": [(863.75, 867.1)], "zoom": DEMO, "note": "cold open: 'I cut my leg and it won't stop bleeding'"},
    {"id": "s0_wait", "fast": (867.1, 868.9, 1), "zoom": DEMO, "note": "the device listening"},
    {"id": "s0_title", "tone": 2.2, "tone_gain": 0.0, "cut": [(0, None, ("png", os.path.join(build.WORK, "card_title.png")))],
     "note": "TITLE (music: song 0:00 lands on this cut)"},

    # 1 things feel weird
    {"id": "s1_weird", "a": [(8.6, 20.6)], "zoom": A, "note": "the world has felt a little weird"},
    {"id": "s1_doom", "a": [(30.5, 40.6)], "zoom": B, "note": "a lot of AI doom going around"},

    # 2 news
    {"id": "s2_france", "a": [(604.2, 613.1)], "zoom": A, "cut": [(0, 2.8, ("png", os.path.join(build.WORK, "card_n1.png")))],
     "ovl": [("chip_n1.png", 2.8, None)], "note": "news: fridges"},
    {"id": "s2_usa", "a": [(613.2, 619.76), (626.8, 630.86)], "zoom": B,
     "cut": [(0, 2.8, ("png", os.path.join(build.WORK, "card_n2.png")))],
     "ovl": [("chip_n2.png", 2.8, ("s", 628.6)), ("quote_tape.png", ("s", 628.8), None)], "note": "news: ground stop, duct tape"},
    {"id": "s2_nsa", "a": [(643.4, 655.6)], "zoom": A, "cut": [(0, 2.8, ("png", os.path.join(build.WORK, "card_n3.png")))],
     "ovl": [("chip_n3.png", 2.8, None)], "note": "news: post-quantum"},
    {"id": "s2_scary", "a": [(656.2, 657.7)], "zoom": B, "note": "'so yeah, it's a bit scary'"},

    # 3 where I stand (no music)
    {"id": "s3_notall", "a": [(41.6, 50.3)], "zoom": C, "note": "not all of it is AI / I don't really know"},
    {"id": "s3_ready", "a": [(57.6, 66.5)], "zoom": A, "note": "whatever breaks next, I want to be ready"},
    {"id": "s3_tp", "a": [(66.7, 73.0)], "zoom": C, "note": "the idiot in line for toilet paper"},
    {"id": "s3_ironic", "a": [(83.9, 90.8)], "zoom": A, "note": "the solution to the AI problem is AI"},

    # 4 small models
    {"id": "s4_10k", "a": [(94.0, 106.3)], "zoom": B, "ovl": [("t_10k.png", ("s", 100.4), None)], "note": "you don't need a $10k machine"},
    {"id": "s4_narrow", "a": [(108.72, 117.6)], "zoom": A, "cut": [(3.4, 3.2, g("2680", 27.5, 0.6))], "note": "narrow use case, small model"},

    # 5 the idea
    {"id": "s5_pi", "a": [(141.0, 149.1)], "zoom": B,
     "cut": [(1.6, 2.6, g("2674", 0.3, 0.6)), (("s", 146.5), None, g("2688", 0.5, 0.3))], "note": "a Pi in a drawer, a 3D printer"},
    {"id": "s5_buddy", "a": [(244.0, 252.1)], "zoom": A, "note": "a survival buddy that still works"},
    {"id": "s5_three", "a": [(255.0, 257.5)], "zoom": B, "note": "it had to answer three questions"},
    {"id": "s5_card", "tone": 4.4, "tone_gain": 0.0,
     "cut": [(0.2, 1.3, ("png", os.path.join(build.WORK, "card_q1.png"))), (1.5, 1.3, ("png", os.path.join(build.WORK, "card_q2.png"))),
             (2.8, None, ("png", os.path.join(build.WORK, "card_q3.png")))], "note": "CARD the three questions (music up)"},

    # 6 the library
    {"id": "s6_hf", "a": [(658.0, 669.8)], "zoom": A, "cut": [(("s", 661.2), 4.0, g("2681", 20.0, 0.45))],
     "ovl": [("t_wea.png", ("s", 661.2), ("s", 665.4))], "note": "Hugging Face, WorldEndArchive"},
    {"id": "s6_counts", "a": [(670.0, 680.95)], "zoom": B, "cut": [(0.0, 3.6, g("2688", 52.0, 0.45))],
     "ovl": [("t_counts.png", ("s", 675.4), None)], "note": "cut to English: 32,000 entries, 88,000 passages"},

    # 7 how it works
    {"id": "s7_tiny", "a": [(267.3, 270.9), (276.85, 279.9)], "zoom": B, "ovl": [("t_1b.png", ("s", 269.4), ("s", 277.0))],
     "note": "the model is tiny / dumb and slow"},
    {"id": "s7_memory", "a": [(287.6, 291.5)], "zoom": A, "note": "never let it answer from memory"},
    {"id": "s7_voice", "a": [(373.2, 378.7)], "zoom": B, "cut": [(("s", 375.0), None, g("2691", 147.2, 0.85))],
     "ovl": [("t_whisper.png", ("s", 375.0), None)], "note": "hold the button: voice -> text"},
    {"id": "s7_embed", "a": S7C, "bubble": True, "cut": [(0, None, gfx("gfx_7c.mp4"))], "note": "GRAPHIC passages -> numbers -> points, face bubble"},
    {"id": "s7_search", "a": S7D, "bubble": True, "cut": [(0, None, gfx("gfx_7d.mp4"))], "note": "GRAPHIC question -> 3 closest, face bubble"},
    {"id": "s7_job", "a": [(422.1, 427.9), (428.3, 433.3)], "zoom": A, "cut": [(("s", 424.8), 5.0, g("2691", 163.5, 0.78))],
     "ovl": [("t_only.png", ("s", 428.5), None)], "note": "the model's only job"},
    {"id": "s7_rag", "a": [(433.7, 436.3)], "zoom": B, "ovl": [("t_rag.png", 0.4, None)], "note": "that's RAG"},
    {"id": "s7_takeaway", "a": [(450.3, 457.9)], "zoom": A, "note": "small model, narrow job: actually really good"},

    # 8 the build
    {"id": "s8_body", "a": [(695.0, 701.6)], "zoom": B, "note": "then the body: like a walkie-talkie"},
    {"id": "s8_parts", "a": [(702.0, 706.49)], "zoom": A,
     "cut": [(0.5, 1.3, g("2687", 58.5, 0.8)), (1.8, 1.4, g("2695", 269.3, 0.8)), (3.2, None, g("2687", 5.0, 0.5))],
     "ovl": [("t_50.png", ("s", 705.6), None)], "note": "a button, a screen, a mic: about 50 bucks"},
    {"id": "s8_agent", "a": [(709.9, 716.1)], "zoom": B,
     "cut": [(0.0, 2.2, g("2681", 15.6, 0.6)), (2.2, None, g("2676", 1.0, 0.42))], "note": "gave the numbers to an AI agent"},
    {"id": "s8_wires", "a": [(717.8, 722.7)], "zoom": A,
     "cut": [(0.0, 1.5, g("2677", 16.5, 0.45)), (1.5, 1.6, g("2682", 8.6, 0.3)), (3.1, None, g("2682", 17.0, 0.5))],
     "note": "it wrote the code and told me which wire goes where"},
    {"id": "s8_meat", "a": [(731.85, 734.2)], "zoom": C, "note": "'a meat proxy for my agent'"},
    {"id": "s8_print", "tone": 6.0,
     "cut": [(0.0, 1.3, ("tl", "2026-12-04_17-39-01", 5.4)), (1.3, 1.2, ("tl", "2026-12-05_19-48-42", 3.5)),
             (2.5, 1.3, ("tl", "2026-12-08_00-05-28", 4.5)), (3.8, None, g("2678", 8.5, 0.45))],
     "note": "PRINT timelapses, plate comes out (music featured)"},
    {"id": "s8_bomb", "a": [(492.3, 495.2)], "zoom": A, "note": "'kind of looks like a bomb'"},
    {"id": "s8_hard", "a": [(752.8, 756.4)], "zoom": B,
     "cut": [(0.9, 1.4, g("2694", 86.0, 0.7)), (2.3, None, g("2683", 22.5, 0.45))], "note": "definitely not one shot"},
    {"id": "s8_first", "a": [(782.3, 788.3)], "zoom": A,
     "cut": [(1.2, 1.6, g("2692", 159.3, 0.65)), (2.8, 1.5, g("2692", 196.5, 0.75)), (4.3, None, g("2692", 206.5, 0.7))],
     "note": "the screen turned on for the first time"},
    {"id": "s8_boot", "tone": 3.0, "cut": [(0, None, g("2680", 7.5, 0.55))], "note": "FIRST BOOT hero shot (music: chorus)"},

    # 9 demo
    {"id": "s9_q1", "a": [(821.2, 825.75)], "zoom": DEMO, "ovl": [("t_q1.png", 0.2, None)], "note": "Q1 asked"},
    wait("s9_q1wait", 825.75, 832.2, "Q1 wait, 4x"),
    {"id": "s9_q1ans", "a": [(832.2, 835.45)], "zoom": DEMO, "ovl": [("real_6.png", 0, 1.3)], "note": "Q1 sources"},
    {"id": "s9_q2", "a": [(863.75, 867.1)], "zoom": DEMO, "ovl": [("t_q2.png", 0.2, None)], "note": "Q2 asked"},
    wait("s9_q2wait", 867.1, 877.3, "Q2 wait, 4x"),
    {"id": "s9_q2ans", "a": [(877.3, 879.75)], "zoom": DEMO, "ovl": [("real_10.png", 0, 1.3)], "note": "Q2 sources"},
    {"id": "s9_q3", "a": [(911.52, 915.7)], "zoom": DEMO, "ovl": [("t_q3.png", 0.2, None)], "note": "Q3 asked"},
    wait("s9_q3wait", 915.7, 928.55, "Q3 wait, 4x"),
    {"id": "s9_q3ans", "a": [(928.55, 933.7)], "zoom": DEMO, "ovl": [("real_13.png", 0, 1.3)], "note": "Q3 sources"},

    # 10 outro
    {"id": "s10_nowifi", "a": [(541.0, 548.6)], "zoom": A, "note": "no Wi-Fi, no cloud, 50 bucks"},
    {"id": "s10_v1", "a": [(551.6, 554.55)], "zoom": B, "cut": [(0.9, None, g("2680", 0.0, 0.45))],
     "ovl": [("t_v1.png", 0.9, None)], "note": "v1 needs to be plugged in"},
    {"id": "s10_v2", "a": [(564.0, 571.95)], "zoom": A, "ovl": [("t_v2.png", ("s", 566.9), None)], "note": "v2: solar + battery"},
    {"id": "s10_worry", "a": [(590.4, 599.3)], "zoom": C, "note": "it might be the thing that's still working"},
    {"id": "s10_this", "a": [(599.5, 603.5)], "zoom": A, "note": "'that's what LifeGPT is'"},
    {"id": "s10_end", "tone": 3.5, "tone_gain": 0.0, "cut": [(0, None, ("png", os.path.join(build.WORK, "card_end.png")))],
     "note": "END CARD (music: final chorus)"},
]
