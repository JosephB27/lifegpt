"""Cut v3 of the lifegpt video. Read by build.py.

What changed from v2 (Joseph's notes, 8 Dec late): the "things are breaking" part is half as long and plays over
real coverage (news broadcasts with their sound, screenshots of the real articles: no stock footage); the three
questions are said in his voice; the Hugging Face page is the real page; "on its own" is whole again; the build
section has fuller sentences, Teenage Engineering pictures, the real feedback video with its sound, and the true
story from docs/JOURNAL.md (the swapped pin rows, the test prints); the payoff montage shows the screen coming
alive and the first answer; all three questions are asked on camera and ticked off; the ending is "it should run
on its own" then "that's LifeGPT".

Times in "a" are seconds of footage/a_roll/floating_head.mov. w("word", after) is the moment a word is said.
"mus": feat (song up, original), bed (instrumental under the voice, the default), low, off.
"""
import os

from PIL import Image, ImageDraw

import build
from cut_v1 import H, W, WHITE, bold, bubble, label
from cut_v2 import A, B, C, K7C, S7C, big, clock, dim, g, keyed, photo, questions, s, w

NAME = "lifegpt_cut_v3"
V, WORK = build.V, build.WORK
p = lambda n: os.path.join(WORK, n)
news = lambda n, t, speed=1.0: ("file", os.path.join(V, "footage", "news", n + ".mp4"), t, speed)
NEWS = lambda n: os.path.join(V, "footage", "news", n + ".mp4")
WALK = os.path.join(V, "footage", "device", "IMG_2658_feedback_walkthrough.MOV")

INSTRUMENTAL_LEAD = 2.57
FEAT_DB, BED_DB, LOW_DB = -7.0, -15.0, -19.0
FADE_OUT = 3.0
BEAT = 0.5454
MUSIC = [
    {"start": "s0_title", "song": 3.01, "snap": False},        # intro
    {"start": "w_power", "on": "s5_q23", "song": 90.34},       # chorus on questions two and three
    {"start": "s8_body", "on": "s8_print", "song": 186.38},    # solo on the first print
    {"start": "s8_reprint", "song": 186.38},                   # solo again on the reprint
    {"start": "s8_first", "on": "s8_boot", "song": 212.58},    # chorus when it comes alive
    {"start": "s10_50", "on": "s10_end", "song": 281.26},      # last chorus on the end card
]

S7D = [(405.8, 420.1)]
K7D = [(405.98, 8.0), (407.7, 9.3), (409.1, 10.6), (409.9, 10.6), (411.3, 11.5), (413.2, 12.3), (414.5, 12.99)]

# real pages, screenshotted 8 Dec (footage/web): where to look in each
web = lambda name, f, yf, xf, zoom: photo(name, f"footage/web/{f}.png", yf, xf, zoom)
AJ = web("w_aj.png", "fr_aljazeera", 0.2, 0.35, 1.5)
IBT = web("w_ibt.png", "fr_ibtimes", 0.62, 0.25, 2.0)
AIAA = web("w_aiaa2.png", "faa_aiaa", 0.0, 0.0, 1.02)
ATC = web("w_atc.png", "faa_airtraveler", 1.0, 0.5, 1.45)
BD = web("w_bd2.png", "nsa_breakingdefense", 1.0, 0.72, 2.1)
DEC = web("w_dec.png", "nsa_decrypt", 0.8, 0.15, 1.7)
HF = web("w_hf.png", "hf_wea", 0.0, 0.1, 1.15)
TP7 = web("w_tp7.png", "te_storetp7", 0.5, 0.5, 1.0)
TX6 = web("w_tx6.png", "te_tx6", 0.5, 0.5, 1.0)
OB4 = web("w_ob4.png", "te_ob4", 0.5, 0.5, 1.0)
SKETCH = photo("ph_sketch.png", "footage/photos/01_sketches/IMG_2588.jpg", 0.45, 0.5, 1.15)
PINS = photo("ph_pins.png", "footage/photos/04_wiring_debug/IMG_2621.jpg", 0.5, 0.5, 1.1)
COUPON = photo("ph_coupon.png", "footage/photos/03_coupons/IMG_2614.jpg", 0.5, 0.5, 1.0)
RENDER = photo("ph_render2.png", "graphics/case_round4_front_side.jpg", contain=True)
MIC = photo("ph_mic.png", "plan/lifegpt_video/assets/parts/mic_kinobo_mini_usb.jpg", 0.6, 0.5, 1.0)
PI = photo("ph_pi.png", "footage/photos/04_wiring_debug/IMG_2626.jpg", 0.35, 0.5, 1.0)
V1 = photo("ph_v1b.png", "footage/photos/02_v1_print/IMG_2605.jpg", contain=True)
HERO = lambda t=12.0: dim(g("2680", t, 0.6), 0.5)


def checks(name):
    """The three questions again, each ticked."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lines = ["How do I make creek water safe to drink?", "I cut my leg and it won't stop bleeding.",
             "It's pouring rain and everything's soaked.\nHow do I start a fire?"]
    y = 250
    for t in lines:
        d.line([(180, y + 44), (206, y + 72), (256, y + 14)], fill=(70, 220, 120, 255), width=14, joint="curve")
        d.multiline_text((300, y + 6), t, font=bold(72), fill=WHITE, spacing=16)
        y += 100 * (t.count("\n") + 1) + 90
    img.save(p(name))


def make_assets(work):
    bubble(work)
    big("title.png", "LifeGPT", 260, 0.5)
    big("end.png", "LifeGPT", 240, 0.44)
    big("end_sub.png", "runs on a Raspberry Pi · no internet", 64, 0.64)
    label(p("chip_n1.png"), "FRANCE · OCT 2026", 46, "tl")
    label(p("chip_n2.png"), "USA · NOV 13, 2026", 46, "tl")
    label(p("chip_n3.png"), "USA · DEC 2026", 46, "tl")
    label(p("t_nowifi.png"), "no Wi-Fi · no cloud", 72, "bl")
    label(p("t_10k_a.png"), "$10,000+", 120, "br")
    label(p("t_10k_b.png"), "$10,000+", 120, "br", strike=True)
    label(p("t_100k.png"), "116,801 entries", 84, "br")
    label(p("t_counts1.png"), "116,801 → 31,998 entries", 64, "bc")
    label(p("t_counts2.png"), "116,801 → 31,998 entries → 88,509 passages · 289 MB", 60, "bc")
    label(p("t_1b.png"), "~1 billion parameters", 72, "bl")
    label(p("t_whisper.png"), "voice → text  ·  Whisper", 60, "bl")
    label(p("t_only.png"), "no new info. only what's in the library.", 60, "bc")
    label(p("t_rag.png"), "RAG = retrieval-augmented generation", 64, "bc")
    label(p("t_50.png"), "$50", 140, "br")
    label(p("t_fb.png"), "the actual video I sent it · Dec 7", 50, "tl")
    label(p("t_print1.png"), "print #1 · Dec 5, 12:17 am", 50, "tl")
    label(p("t_4days.png"), "4 days", 140, "br")
    label(p("t_rows.png"), "the agent's diagram had two rows of pins swapped · 46 hours lost", 54, "bc")
    label(p("t_rounds.png"), "9 test prints · 4 versions of the case", 60, "bc")
    label(p("t_pixels.png"), "DEC 7 · 6:47 PM   the screen turns on", 54, "tl")
    label(p("t_answer.png"), "8:00 PM   the first answer", 54, "tl")
    label(p("t_v1.png"), "v1: plugged in", 64, "bl")
    label(p("t_v2.png"), "v2: battery + solar", 64, "bl")
    for i, t in enumerate(["How do I make creek water safe to drink?", "I cut my leg and it won't stop bleeding.",
                           "It's pouring rain and everything's soaked. How do I start a fire?"], 1):
        label(p(f"t_q{i}.png"), f"{i} of 3   {t}", 50, "bc")
        questions(f"q{i}.png", i)
    checks("qcheck.png")
    for sec in range(0, 16):
        clock(f"clock_{sec:02d}.png", sec)
    for sec in (6, 10, 13):
        label(p(f"real_{sec}.png"), f"{sec} s real time", 76, "tr")


def wait(bid, a, b, note, mus="low"):
    n = int(b - a)
    return {"id": bid, "fast": (a, b, 4), "zoom": A, "mus": mus, "note": note,
            "ovl": [(f"clock_{x:02d}.png", x / 4, (x + 1) / 4) for x in range(n + 1)]}


BEATS = [
    # ---- cold open: the question hangs (no music)
    {"id": "s0_ask", "a": [(863.75, 867.1)], "zoom": A, "mus": "off", "note": "cold open: 'I cut my leg and it won't stop bleeding'"},
    {"id": "s0_wait", "fast": (867.1, 869.3, 1), "zoom": A, "mus": "off", "note": "the device listening"},
    {"id": "s0_title", "tone": 8 * BEAT, "tone_gain": 0.0, "mus": "feat", "cut": [(0, None, HERO(12.0))],
     "ovl": [("title.png", 0.0, None)], "note": "TITLE over the device, song starts"},

    # ---- what it is
    {"id": "p_what", "a": [(216.89, 223.95)], "zoom": A, "cut": [(w("looks", 221), None, g("2680", 27.5, 0.6))],
     "note": "LifeGPT is this physical device that I made"},
    {"id": "p_local", "a": [(224.6, 231.84)], "zoom": B, "cut": [(w("raspberry", 228), None, g("2692", 131.3, 0.6))],
     "note": "a local AI, a Raspberry Pi in here"},
    {"id": "p_nowifi", "a": [(541.0, 544.62)], "zoom": A, "ovl": [("t_nowifi.png", w("no", 542.5), None)], "note": "no Wi-Fi, no cloud"},

    # ---- the problem, fast: real coverage
    {"id": "s1_weird", "a": [(8.6, 14.1)], "zoom": B, "note": "the world has felt weird and vulnerable"},
    {"id": "n_bite1", "raw": (NEWS("france24_fridges"), 44.75, 48.62), "mus": "low", "ovl": [("chip_n1.png", 0.0, None)],
     "note": "FRANCE 24, with sound: 'people are hacking even fridges now… where is the world going?'"},
    {"id": "n_france", "a": [(604.2, 609.82)], "zoom": A,
     "cut": [(0.0, w("fridges", 606), news("france24_fridges", 1.0)), (w("fridges", 606), w("700", 607.5), news("nbc_fridges", 12.5)),
             (w("700", 607.5), None, AJ)],
     "ovl": [("chip_n1.png", 0.0, None)], "note": "fridges: France 24 and NBC pictures, Al Jazeera and IBTimes headlines"},
    {"id": "n_usa", "a": [(613.2, 619.76)], "zoom": B,
     "cut": [(0.0, w("installed", 614.5), news("abc_groundstop", 5.0)), (w("installed", 614.5), w("every", 617), AIAA),
             (w("every", 617), w("got", 619.1), news("abc_groundstop", 39.5)), (w("got", 619.1), None, ATC)],
     "ovl": [("chip_n2.png", 0.0, None)], "note": "ground stop: ABC pictures, AIAA and Air Traveler headlines"},
    {"id": "n_nsa", "a": [(643.4, 651.4)], "zoom": A,
     "cut": [(0.0, w("post", 646), news("nbc_nsa", 27.3)), (w("post", 646), w("ai", 648.5), BD), (w("ai", 648.5), None, DEC)],
     "ovl": [("chip_n3.png", 0.0, None)], "note": "post-quantum: NBC picture, Breaking Defense and Decrypt headlines"},

    {"id": "s3_ready", "a": [(57.6, 66.5)], "zoom": A, "mus": "off", "note": "whatever breaks next, I want to be ready"},
    {"id": "s3_ironic", "a": [(83.9, 90.8)], "zoom": A, "mus": "off", "note": "the solution to the AI problem is AI"},

    {"id": "w_power", "a": [(185.3, 187.02), (192.5, 196.3)], "zoom": B, "note": "if the power goes out, no internet, no AI (music back)"},
    {"id": "w_book", "a": [(210.8, 216.9)], "zoom": B, "cut": [(s(215.62), None, g("2680", 8.0, 0.55))], "note": "most people have a book. 'I have this.'"},

    # ---- the idea
    {"id": "s4_10k", "a": [(94.0, 106.3)], "zoom": A, "cut": [(w("locally", 101.5), w("and", 104.3), g("2674", 0.3, 0.6))],
     "ovl": [("t_10k_a.png", w("tens", 99), w("locally", 101.5)), ("t_10k_b.png", w("not", 104.9), None)], "note": "you don't need a $10k machine"},
    {"id": "s5_pi", "a": [(141.0, 149.1)], "zoom": B,
     "cut": [(w("raspberry", 143), s(146.4), PI), (w("3d", 147), None, ("tl", "2026-12-04_17-39-01", 5.4))],
     "note": "a Pi in a drawer, a 3D printer (the print itself)"},
    {"id": "s5_three", "a": [(811.5, 815.5)], "zoom": A, "note": "'it could solve three main questions' (his words)"},
    {"id": "s5_q1", "a": [(815.8, 820.12)], "cut": [(0, None, HERO(14.0))], "ovl": [("q1.png", w("how", 817.5), None)],
     "note": "'the first one is: how do I make creek water safe to drink?' in his voice"},
    {"id": "s5_q23", "tone": 8 * BEAT, "tone_gain": 0.0, "mus": "feat", "cut": [(0, None, HERO(18.5))],
     "ovl": [("q2.png", 0.0, 4 * BEAT), ("q3.png", 4 * BEAT, None)], "note": "questions two and three land on the chorus"},

    # ---- the library
    {"id": "s6_hf", "a": [(658.0, 669.8)], "zoom": A, "cut": [(w("hugging", 659), w("there's", 664.5), HF)],
     "ovl": [("t_100k.png", w("hundred", 665), None)], "note": "the real Hugging Face page of WorldEndArchive"},
    {"id": "s6_counts", "a": [(670.0, 680.95)], "zoom": B, "cut": [(0.0, s(672.8), g("2688", 52.0, 0.45))],
     "ovl": [("t_counts1.png", s(676.2), s(678.7)), ("t_counts2.png", s(678.7), None)], "note": "32,000 entries, 88,000 passages"},

    # ---- how it works
    {"id": "s7_tiny", "a": [(267.3, 270.9), (275.25, 279.9)], "zoom": A, "mus": "low", "ovl": [("t_1b.png", w("billion", 269.5), s(275.3))],
     "note": "tiny model / 'on its own, this model is dumb and it's slow'"},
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

    # ---- the build, the true story
    {"id": "s8_body", "a": [(695.0, 701.6)], "zoom": B, "cut": [(w("hold", 698.6), None, g("2691", 145.6, 0.85))],
     "note": "the body: like a walkie-talkie. Hold, talk, let go, read"},
    {"id": "s8_parts", "a": [(702.0, 706.56)], "zoom": A,
     "cut": [(w("button", 702.8), w("two", 703.6), g("2687", 58.5, 0.8)), (w("two", 703.6), w("usb", 704.8), g("2695", 269.3, 0.8)),
             (w("usb", 704.8), s(705.6), MIC)],
     "ovl": [("t_50.png", w("50", 705.8), None)], "note": "a button, a screen, a mic: about 50 bucks"},
    {"id": "s8_calipers", "a": [(795.0, 797.9)], "zoom": B,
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
    {"id": "s8_feedback", "a": [(743.55, 747.14)], "zoom": A, "note": "'I would record feedback videos and send them to the agent'"},
    {"id": "s8_fbraw", "raw": (WALK, 117.15, 120.2), "rawfit": 0.35, "bleep": 0.35, "mus": "off", "ovl": [("t_fb.png", 0.0, None)],
     "note": "THE REAL FEEDBACK VIDEO, its own sound: 'after that this will be a flawless product' + bleep"},
    {"id": "s8_notmine", "a": [(747.16, 749.5)], "zoom": C, "note": "'this was borderline not even my project'"},
    {"id": "s8_print", "tone": 12 * BEAT, "mus": "feat",
     "cut": [(0, 2 * BEAT, ("tl", "2026-12-04_17-39-01", 5.4)), (2 * BEAT, 2 * BEAT, ("tl", "2026-12-05_19-48-42", 3.5)),
             (4 * BEAT, 2 * BEAT, g("2688", 5.5, 0.35)), (6 * BEAT, 2 * BEAT, g("2688", 9.5, 0.4)),
             (8 * BEAT, 2 * BEAT, g("2688", 13.2, 0.45)), (10 * BEAT, None, V1)],
     "ovl": [("t_print1.png", 10 * BEAT, None)], "note": "PRINT 1: timelapses, the printer, plate out, the first case in hand (solo)"},
    {"id": "s8_v1", "a": [(483.1, 488.24), (492.3, 495.2)], "zoom": A, "note": "'the first that the AI generated… looks like a bomb'"},
    {"id": "s8_toronto", "a": [(499.0, 503.6)], "zoom": B, "note": "can't take that on a plane to Toronto"},
    {"id": "s8_life", "a": [(516.8, 519.0)], "zoom": A, "note": "'I needed to give it a bit more life'"},
    {"id": "s8_te", "a": [(519.4, 535.75)], "zoom": B,
     "cut": [(w("teenage", 524.4), w("that's", 525.4), TP7), (w("they", 529.5), w("i", 531.5), TX6), (w("i", 531.5), None, OB4)],
     "note": "Teenage Engineering: their real product pages (TP-7, TX-6, OB-4)"},
    {"id": "s8_spice", "a": [(536.2, 540.3)], "zoom": A, "cut": [(w("spice", 538.8), None, RENDER)], "note": "told the agent: spice it up (the new design)"},
    {"id": "s8_reprint", "tone": 8 * BEAT, "mus": "feat",
     "cut": [(0, 2 * BEAT, ("tl", "2026-12-07_19-37-12", 3.5)), (2 * BEAT, 2 * BEAT, ("tl", "2026-12-08_00-05-28", 4.5)),
             (4 * BEAT, 2 * BEAT, g("2678", 9.0, 0.4)), (6 * BEAT, None, g("2678", 20.5, 0.4))],
     "note": "REPRINT: two timelapses, plate out of the printer, the new lid held up (solo)"},
    {"id": "s8_hard", "a": [(752.8, 760.8)], "zoom": B, "mus": "low",
     "cut": [(w("hard", 753.9), w("definitely", 755.2), g("2694", 86.0, 0.7)), (w("we", 756.9), None, g("2693", 64.5, 0.5))],
     "note": "not one shot: layers, roadblocks"},
    {"id": "s8_days", "a": [(760.8, 766.1)], "zoom": A, "mus": "low", "cut": [(w("four", 761.4), w("think", 763.7), g("2686", 10.5, 0.5)), (w("think", 763.7), None, g("2693", 206.0, 0.6))],
     "ovl": [("t_4days.png", w("four", 761.4), w("think", 763.7))], "note": "four days of nothing else"},
    {"id": "s8_pins", "a": [(767.0, 771.65), (772.1, 774.25)], "zoom": C, "mus": "low", "cut": [(w("reason", 768.8), s(771.6), PINS)],
     "ovl": [("t_rows.png", w("reason", 768.8), s(771.6))], "note": "the wrong pins (true: two rows swapped, 46 hours) / wrong software"},
    {"id": "s8_iter", "a": [(774.27, 780.2)], "zoom": A, "mus": "low", "cut": [(0.3, s(776.9), COUPON), (s(776.9), None, g("2684", 20.5, 0.5))],
     "ovl": [("t_rounds.png", 0.3, None)], "note": "iterations: 9 test prints, 4 versions"},
    {"id": "s8_first", "a": [(780.8, 788.3)], "zoom": B, "note": "'worth it… the screen turned on for the first time… I love it'"},
    {"id": "s8_boot", "tone": 16 * BEAT, "mus": "feat",
     "cut": [(0, 3 * BEAT, g("2679", 12.5, 0.5)), (3 * BEAT, 2 * BEAT, g("2689", 16.3, 0.6)), (5 * BEAT, 3 * BEAT, g("2689", 19.2, 0.6)),
             (8 * BEAT, 2 * BEAT, g("2689", 26.6, 0.6)), (10 * BEAT, 2 * BEAT, g("2692", 159.3, 0.65)), (12 * BEAT, 2 * BEAT, g("2691", 147.0, 0.85)),
             (14 * BEAT, None, g("2691", 170.0, 0.8))],
     "ovl": [("t_pixels.png", 0.0, 3 * BEAT), ("t_answer.png", 5 * BEAT, 10 * BEAT)],
     "note": "IT'S ALIVE: screen lights, he talks to it, it answers, lid on, lever, sources (chorus)"},

    # ---- demo: the three questions, asked and answered
    {"id": "s9_q1", "a": [(821.2, 825.75)], "zoom": A, "mus": "low", "ovl": [("t_q1.png", 0.2, None)], "note": "Q1 asked"},
    wait("s9_q1wait", 825.75, 832.2, "Q1 wait, 4x"),
    {"id": "s9_q1ans", "a": [(832.2, 835.45)], "zoom": A, "mus": "low", "ovl": [("real_6.png", 0, 1.3)], "note": "Q1 sources"},
    {"id": "s9_q2", "a": [(863.75, 867.1)], "zoom": A, "mus": "low", "ovl": [("t_q2.png", 0.2, None)], "note": "Q2 asked (on camera)"},
    wait("s9_q2wait", 867.1, 877.3, "Q2 wait, 4x"),
    {"id": "s9_q2ans", "a": [(877.3, 887.95)], "zoom": A, "mus": "low", "ovl": [("real_10.png", 0, 1.3)], "note": "Q2 sources read out"},
    {"id": "s9_q3", "a": [(911.52, 915.7)], "zoom": A, "mus": "low", "ovl": [("t_q3.png", 0.2, None)], "note": "Q3 asked"},
    wait("s9_q3wait", 915.7, 928.55, "Q3 wait, 4x"),
    {"id": "s9_q3ans", "a": [(928.55, 933.7)], "zoom": A, "mus": "low", "ovl": [("real_13.png", 0, 1.3)], "note": "Q3 sources"},
    {"id": "s9_check", "tone": 5 * BEAT, "tone_gain": 0.0, "cut": [(0, None, HERO(22.0))], "ovl": [("qcheck.png", 0.0, None)],
     "note": "CALLBACK: the three questions, ticked"},

    # ---- outro
    {"id": "s10_50", "a": [(544.5, 548.6)], "zoom": A, "note": "50 bucks of parts and a Pi I had laying around"},
    {"id": "s10_v1", "a": [(551.6, 554.55)], "zoom": B, "cut": [(w("plugged", 554), None, g("2680", 0.2, 0.45))],
     "ovl": [("t_v1.png", w("v1", 552.3), None)], "note": "v1 needs to be plugged in"},
    {"id": "s10_irony", "a": [(555.1, 560.3)], "zoom": C, "note": "'kind of ironic: a survival device should exist without power'"},
    {"id": "s10_v2", "a": [(564.0, 571.95)], "zoom": A, "ovl": [("t_v2.png", w("solar", 567.4), None)], "note": "v2: solar + battery"},
    {"id": "s10_point", "a": [(586.2, 589.7)], "zoom": B, "note": "'the point was to show something like this is possible'"},
    {"id": "s10_this", "a": [(599.5, 603.5)], "zoom": A, "note": "'that's what LifeGPT is'"},
    {"id": "s10_end", "tone": 12 * BEAT, "tone_gain": 0.0, "mus": "feat", "cut": [(0, None, HERO(28.0))],
     "ovl": [("end.png", 0.0, None), ("end_sub.png", 2 * BEAT, None)], "note": "END over the device, last chorus, fade"},
]
