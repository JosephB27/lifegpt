"""Cut v4 of the lifegpt video: cut v3 with Joseph's third round of notes applied. Read by build.py.

  1. The first 30 s say what it is FOR: "a survival buddy… still works if nothing else does".
  2. News: him on camera first, a headline on the key words, THEN the broadcast with its own sound, back to him.
  3. "The solution is AI… I have this" now shows the device.
  4. Button and screen: his own photos of the parts on the caliper sketches.
  5. The feedback video runs 14 s: the actual feedback, then "a flawless product" and the bleep.
  6. Teenage Engineering's EP-2350 ting, the mic the lever came from, and it next to the LifeGPT design.
  7. The night it came alive is a drawn timeline (times from docs/JOURNAL.md) that stops at each milestone.
"""
import os
import subprocess

from PIL import Image, ImageDraw, ImageOps

import build
import cut_v3 as v3
from cut_v1 import H, W, WHITE, bold, label
from cut_v2 import A, B, C, g, photo, s, w
from cut_v3 import (BEAT, BED_DB, FADE_OUT, FEAT_DB, HERO, INSTRUMENTAL_LEAD, LOW_DB, NEWS, RENDER, WALK, AIAA, AJ, ATC, BD, DEC, MIC,
                    TX6, TP7, web)

NAME = "lifegpt_cut_v4"
V, WORK = build.V, build.WORK
p = lambda n: os.path.join(WORK, n)
BLUE = (70, 140, 255, 255)

MUSIC = [
    {"start": "s0_title", "song": 3.01, "snap": False},
    {"start": "w_book", "on": "s5_q23", "song": 90.34},
    {"start": "s8_body", "on": "s8_print", "song": 186.38},
    {"start": "s8_reprint", "song": 186.38},
    {"start": "s8_first", "on": "s8_boot", "song": 212.58},
    {"start": "s10_50", "on": "s10_end", "song": 281.26},
]

BUTTON = photo("ph_button.png", "../docs/images/measure_button_cap_on.jpg", 0.576, 0.54, 2.0)
SCREEN = photo("ph_screen.png", "../docs/images/measure_screen_front.jpg", 0.575, 0.3, 1.25)
BD = web("w_bd4.png", "nsa_breakingdefense_tall", 0.565, 0.25, 1.3)
TING = web("w_ting.png", "te_ep2350_ting", 0.75, 0.0, 1.25)


def side_by_side(name):
    """The EP-2350 ting next to the LifeGPT design it led to."""
    out = p(name)
    if not os.path.exists(out):
        bg = Image.new("RGB", (2880, 1620), (245, 245, 245))
        ting = Image.open(os.path.join(V, "footage", "web", "te_ep2350_ting.png")).convert("RGB").crop((180, 420, 1500, 1800))
        ting.thumbnail((1300, 1300), Image.LANCZOS)
        bg.paste(ting, (120, 190))
        r = Image.open(os.path.join(V, "graphics", "v11_front.png")).convert("RGB")
        r.thumbnail((1300, 1340), Image.LANCZOS)
        bg.paste(Image.new("RGB", (1440, 1620), r.getpixel((4, 4))), (1440, 0))
        bg.paste(r, (1440 + (1440 - r.width) // 2, (1620 - r.height) // 2 - 40))
        d = ImageDraw.Draw(bg)
        d.text((150, 1470), "Teenage Engineering EP-2350 ting", font=bold(64), fill=(20, 20, 20))
        d.text((1560, 1470), "LifeGPT", font=bold(64), fill=(240, 240, 240))
        bg.save(out)
    return ("photo", out, 1.0, 1.04)


SBS = side_by_side("ph_sbs.png")

# ---- the night it came alive: times from docs/JOURNAL.md (7 Dec). Each stop lasts STOP beats.
STOP = 6
MILESTONES = [("6:40 PM", "the button works"), ("6:47 PM", "the screen turns on"), ("8:00 PM", "the first answer"), ("8:11 PM", "words appear as I talk")]


def timeline(name):
    """A drawn timeline along the bottom: the dot travels to each milestone, the time pops, and it waits there."""
    out = p(name)
    if os.path.exists(out):
        return
    seg = STOP * BEAT
    total = seg * len(MILESTONES)
    x0, x1, y = 300, 1620, 120                             # along the top: the device is low in these shots
    xs = [x0 + (x1 - x0) * i / (len(MILESTONES) - 1) for i in range(len(MILESTONES))]
    ease = lambda u: 1 - (1 - min(1.0, max(0.0, u))) ** 3
    tmp = out + "_frames"
    os.makedirs(tmp, exist_ok=True)
    n = int(round(total * 30))
    for f in range(n):
        t = f / 30
        i = min(len(MILESTONES) - 1, int(t / seg))
        u = ease((t - i * seg) / 0.55)                       # travel for the first 0.55 s of each stop, then wait
        head = xs[i] if i == 0 else xs[i - 1] + (xs[i] - xs[i - 1]) * u
        appear = ease(t / 0.4) * (1 - ease((t - (total - 0.3)) / 0.3))
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 350), fill=(0, 0, 0, int(205 * appear)))
        d.text((60, 28), "DEC 7 · DAY 4 · from the device's logs", font=bold(38), fill=(170, 170, 170, int(255 * appear)))
        d.line((x0, y, x1, y), fill=(90, 90, 90, int(255 * appear)), width=6)
        d.line((x0, y, head, y), fill=BLUE[:3] + (int(255 * appear),), width=8)
        for k, (x, (tm, what)) in enumerate(zip(xs, MILESTONES)):
            reached = k < i or (k == i and (u >= 1.0 or i == 0))
            pop = ease((t - (k * seg + (0.0 if k == 0 else 0.5))) / 0.25) if k <= i else 0.0
            r = 12 + 8 * pop
            d.ellipse((x - r, y - r, x + r, y + r), fill=(BLUE[:3] if reached else (90, 90, 90)) + (int(255 * appear),))
            if pop > 0:
                now = k == i
                a = int(255 * appear * pop * (1.0 if now else 0.45))
                ft, fw = bold(96 if now else 50), bold(50 if now else 30)
                d.text((x - d.textlength(tm, font=ft) / 2, y + 30), tm, font=ft, fill=(255, 255, 255, a))
                d.text((x - d.textlength(what, font=fw) / 2, y + (146 if now else 94)), what, font=fw, fill=(255, 255, 255, a))
        img.save(os.path.join(tmp, f"f{f:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(tmp, "f%04d.png"),
                    "-c:v", "png", out], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


def make_assets(work):
    v3.make_assets(work)
    label(p("t_survival.png"), "an offline survival assistant", 72, "bl")
    label(p("t_fb.png"), "the actual feedback video I sent it · Dec 7", 50, "tl")
    label(p("t_ting.png"), "Teenage Engineering EP-2350 ting", 56, "bl")
    timeline("timeline2.mov")


news = lambda n, t: ("file", NEWS(n), t)
fb = lambda bid, a, b, note, bleep=0: {"id": bid, "raw": (WALK, a, b), "rawfit": 0.35, "bleep": bleep, "mus": "off",
                                       "ovl": [("t_fb.png", 0.0, None)], "note": note}

NEW = {
    # 1. what it is for
    "__bd__": [],
    "p_what": [
        {"id": "p_what", "a": [(216.89, 223.95)], "zoom": A, "cut": [(w("looks", 221), None, g("2680", 27.5, 0.6))],
         "note": "LifeGPT is this physical device that I made"},
        {"id": "p_buddy", "a": [(244.0, 252.1)], "zoom": B, "ovl": [("t_survival.png", w("survival", 246), None)],
         "note": "'a survival buddy… something that still works if nothing else does'"},
    ],
    # 2. news: him first, headline on the words, then the broadcast with sound
    "n_bite1": [],
    "n_france": [
        {"id": "n_fr_me", "a": [(604.2, 609.82)], "zoom": A, "cut": [(w("700", 607.5), None, AJ)], "ovl": [("chip_n1.png", 0.0, None)],
         "note": "HIM: 'somebody hacked the fridges…' then the Al Jazeera headline on '700 grocery stores in France'"},
        {"id": "n_fr_news", "raw": (NEWS("france24_fridges"), 43.4, 48.62), "mus": "low", "ovl": [("chip_n1.png", 0.0, None)],
         "note": "FRANCE 24 with sound: 'it's quite shocking, people are hacking even fridges now… where is the world going?'"},
    ],
    "n_usa": [
        {"id": "n_us_me", "a": [(613.2, 619.76)], "zoom": B, "cut": [(w("router", 615.5), w("every", 617), AIAA), (w("every", 617), None, ATC)],
         "ovl": [("chip_n2.png", 0.0, None)], "note": "HIM: 'one bad router in Arkansas…' then the AIAA and Air Traveler headlines"},
        {"id": "n_us_news", "raw": (NEWS("wbir_groundstop"), 2.65, 8.08), "mus": "low", "ovl": [("chip_n2.png", 0.0, None)],
         "note": "WBIR with sound: 'the FAA has ordered a nationwide ground stop at all airports'"},
    ],
    "n_nsa": [
        {"id": "n_ns_me", "a": [(643.4, 651.39)], "zoom": A, "cut": [(w("post", 646), w("ai", 648.5), BD), (w("ai", 648.5), None, DEC)],
         "ovl": [("chip_n3.png", 0.0, None)], "note": "HIM: 'NSA is telling everyone…' then the Breaking Defense and Decrypt headlines"},
        {"id": "n_ns_news", "raw": (NEWS("nbc_nsa"), 29.1, 32.3), "mus": "low", "ovl": [("chip_n3.png", 0.0, None)],
         "note": "NBC with sound: 'they're saying change is needed across the internet'"},
    ],
    # 3. show the thing
    "s3_ironic": [
        {"id": "s3_ironic", "a": [(83.9, 90.8)], "zoom": A, "mus": "off", "cut": [(w("solution", 85), None, g("2691", 146.5, 0.85))],
         "note": "'the solution to the problem AI is giving us is AI' over the device being used"},
    ],
    "w_power": [],
    "w_book": [
        {"id": "w_book", "a": [(210.8, 216.9)], "zoom": B, "note": "most people have a book. 'I have this.' (music back)"},
        {"id": "w_this", "tone": 4 * BEAT, "tone_gain": 0.0, "mus": "feat", "cut": [(0, None, g("2680", 8.0, 0.55))],
         "ovl": [("t_survival.png", 0.0, None)], "note": "the device, held for a beat"},
    ],
    # 4. his photos of the parts
    "s8_parts": [
        {"id": "s8_parts", "a": [(702.0, 706.56)], "zoom": A,
         "cut": [(w("button", 702.8), w("two", 703.6), BUTTON), (w("two", 703.6), w("usb", 704.8), SCREEN), (w("usb", 704.8), s(705.6), MIC)],
         "ovl": [("t_50.png", w("50", 705.8), None)], "note": "the button and the screen: his photos on the caliper sketches"},
    ],
    # 5. the feedback video, long enough to hear the feedback
    "s8_fbraw": [
        fb("s8_fb1", 9.75, 16.35, "FEEDBACK VIDEO: 'you should put it on this side so you can click it like that'"),
        fb("s8_fb2", 39.75, 43.15, "'I have to press it shut… this end comes up more'"),
        fb("s8_fb3", 50.75, 52.8, "'so I don't know how to fix that'"),
        fb("s8_fb4", 117.15, 120.2, "'after that this will be a flawless product' + bleep", bleep=0.35),
    ],
    # 6. the EP-2350 ting
    "s8_te": [
        {"id": "s8_te", "a": [(519.4, 535.75)], "zoom": B,
         "cut": [(w("teenage", 524.4), w("that's", 525.4), TP7), (w("they", 529.5), w("i", 531.5), TX6), (w("i", 531.5), None, TING)],
         "ovl": [("t_ting.png", w("their", 532.3), None)], "note": "Teenage Engineering: TP-7, TX-6, then the EP-2350 ting on 'their walkie talkie product'"},
    ],
    "s8_spice": [
        {"id": "s8_spice", "a": [(536.2, 540.3)], "zoom": A, "cut": [(w("i", 537.5), None, SBS)],
         "note": "'spice it up': the ting next to the LifeGPT design"},
    ],
    # 7. the timeline
    "s8_boot": [
        {"id": "s8_boot", "tone": (4 * STOP + 8) * BEAT, "mus": "feat",
         "cut": [(0, STOP * BEAT, g("2689", 16.6, 0.6)), (STOP * BEAT, STOP * BEAT, g("2679", 12.0, 0.5)),
                 (2 * STOP * BEAT, 3 * BEAT, g("2689", 132.2, 0.6)), ((2 * STOP + 3) * BEAT, 3 * BEAT, g("2689", 138.0, 0.6)),
                 (3 * STOP * BEAT, STOP * BEAT, g("2689", 19.0, 0.6)),
                 (4 * STOP * BEAT, 3 * BEAT, g("2692", 159.3, 0.65)), ((4 * STOP + 3) * BEAT, 2 * BEAT, g("2691", 147.0, 0.85)),
                 ((4 * STOP + 5) * BEAT, None, g("2691", 170.0, 0.8))],
         "ovl": [("timeline2.mov", 0.0, 4 * STOP * BEAT)],
         "note": "THE NIGHT IT CAME ALIVE: a drawn timeline stops at 6:40, 6:47, 8:00, 8:11 over that night's footage, then the finished device"},
    ],
}

BEATS = []
for beat in v3.BEATS:
    BEATS.extend(NEW.get(beat["id"], [beat]))
