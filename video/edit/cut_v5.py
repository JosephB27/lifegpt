"""Cut v5: cut v4 with the stretch after the news repaired (Joseph, 9 Dec: "1:09 onwards wtf happened").

In v4 that stretch went: a third news voice over a still graphic with nobody on screen, a hard music stop, then
"and so most people have a book…" with the two sentences that set it up cut out. Here: the news ends on his own
line and the two headlines, and the bridge is whole again: ready -> the solution is AI -> if the power goes out
there is no internet and no AI -> so the knowledge should be by my side -> most people have a book, I have this.
"""
import cut_v4 as v4
from cut_v2 import A, B
from cut_v4 import (BEAT, BED_DB, FADE_OUT, FEAT_DB, INSTRUMENTAL_LEAD, LOW_DB, make_assets)  # noqa: F401

NAME = "lifegpt_cut_v5"
MUSIC = [dict(m, start="w_power") if m["start"] == "w_book" else m for m in v4.MUSIC]

BRIDGE = [
    {"id": "w_power", "a": [(185.3, 187.02), (192.5, 196.3)], "zoom": B, "note": "if the power goes out: no internet, no AI (music back)"},
    {"id": "w_know", "a": [(202.4, 210.3)], "zoom": A, "note": "so the knowledge I need should be by my side"},
]

BEATS = []
for beat in v4.BEATS:
    if beat["id"] == "n_ns_news":
        continue                                            # two broadcasts with sound are enough; this one had no speaker on screen
    if beat["id"] == "w_book":
        BEATS.extend(BRIDGE)
    BEATS.append(beat)
