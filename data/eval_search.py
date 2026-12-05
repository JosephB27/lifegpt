#!/usr/bin/env python3
"""
Score library search on 60 spoken-style questions. Run it before and after a ranking change or new embeddings.

  python3 data/eval_search.py        # top-1 / top-3 hit counts and ms per question
  python3 data/eval_search.py -v     # also list every question whose first result is not a good one

A hit = the entry title matches the regex next to the question. That is a lenient, hand-written judgement, so
compare runs with each other and read the -v list; the absolute number means little.
TUNE is for trying changes on. HELD is for checking afterwards that the change was not fitted to TUNE.
"""
import re, sys, time

from search import FieldArchive

TUNE = [
    ("how do I purify creek water", r"purif|water treatment|boil|disinfect|safe drinking water"),
    ("how do I stop heavy bleeding", r"bleeding control|control.*bleeding|external bleeding|severe bleeding|deadly bleeding|tourniquet|bleeding and shock|^bleeding$|pressure dressing"),
    ("what do I do for a snake bite", r"snake ?bite"),
    ("how to treat a burn", r"\bburns?\b"),
    ("someone is not breathing what do I do", r"CPR|resuscitation|rescue breathing|airway|breathing"),
    ("how do I start a fire without matches", r"friction|flint|bow drill|fire.?(start|mak|build|craft)|(start|mak|build|light)\w* (a )?fire|fire by"),
    ("how do I build a shelter in the snow", r"snow (cave|shelter|trench)|quinzh|igloo|shelter"),
    ("what are the signs of hypothermia", r"hypothermia"),
    ("how do I treat a broken arm", r"fracture|splint|broken bone|sling"),
    ("can I drink sea water", r"seawater|sea water|water in sea|desalin"),
    ("how do I find north without a compass", r"navigat|direction|north|shadow"),
    ("what plants are safe to eat", r"edib|wild plants|plants? .*food|forag"),
    ("how do I treat diarrhea", r"diarrh|rehydration|dysentery"),
    ("how do I signal for help", r"signal(l)?ing .*(rescue|aircraft|survival)|distress|emergency signals|signals for rescue"),
    ("how long can you live without water", r"rule of threes|dehydrat|water (needs|requirement)|survival priorit"),
    ("what should I do in an earthquake", r"earthquake"),
    ("how do I make a splint", r"splint"),
    ("how do I treat heat stroke", r"heat ?stroke|heat.related|heat (injur|illness|exhaust)"),
    ("is it safe to eat this mushroom", r"mushroom"),
    ("how do you do CPR on a baby", r"CPR|resuscitation"),
    ("my friend is choking", r"chok|airway"),
    ("how do I store food without a fridge", r"preserv|drying|salting|curing|smoking|food storage|canning|cellar"),
    ("how to set a snare for rabbits", r"snare|trap"),
    ("what do I do if I get frostbite on my fingers", r"frostbite|cold injur"),
    ("how do I make a water filter", r"filter|filtration"),
    ("how do I treat an infected wound", r"wound|infection"),
    ("what is the dose of ibuprofen", r"ibuprofen"),
    ("how do I tie a bowline", r"bowline|knot"),
    ("radiation fallout what do I do", r"fallout|radiation|nuclear"),
    ("how do I deliver a baby", r"childbirth|labor|delivery|birth"),
]

HELD = [
    ("how do I treat a sprained ankle", r"sprain|ankle|musculoskeletal"),
    ("what do I do if someone has a seizure", r"seizure|epilep|convuls"),
    ("how do I know if water is safe to drink", r"water (quality|safety|purif|contamin)|drinking water|safe to drink|purif"),
    ("how do I treat a bee sting", r"sting|\bbees?\b|insect bite|anaphyla"),
    ("how do I make a fire in the rain", r"\bfires?\b|firecraft"),
    ("what do I do about a tick bite", r"\bticks?\b|lyme"),
    ("how do I treat shock", r"\bshock\b"),
    ("how do I catch fish without a rod", r"fish"),
    ("someone is having a heart attack", r"heart attack|myocardial|cardiac"),
    ("how do I make a tourniquet", r"tourniquet"),
    ("how can I tell if someone has a concussion", r"concussion|head injur|brain injur"),
    ("how do I clean a wound", r"wound"),
    ("how to treat a dog bite", r"\bbites?\b|rabies"),
    ("how do I keep warm at night without a sleeping bag", r"hypothermia|insulat|cold.weather|warm|shelter|\bbeds?\b|sleeping|clothing"),
    ("what do I do in a tornado", r"tornado"),
    ("how do I make soap", r"soap"),
    ("how do I grow potatoes", r"potato"),
    ("how to sharpen a knife", r"sharpen|knife|knives"),
    ("symptoms of dehydration", r"dehydrat"),
    ("how do I get water in the desert", r"desert|water (procure|collect|find|sourc)|solar still|finding water|water procurement"),
    ("how do I treat poison ivy", r"poison ivy|urushiol|poisonous plant|contact dermatitis"),
    ("what do I do if someone swallowed poison", r"poison"),
    ("how to cross a river safely", r"river|stream|water crossing|ford"),
    ("how do I treat a fever", r"fever"),
    ("how do I make a bow and arrow", r"\bbows?\b|arrow|archery|weapon"),
    ("how do I prevent blisters", r"blister|foot care|\bfeet\b"),
    ("what to do during a flood", r"flood"),
    ("how do I preserve meat", r"preserv|jerky|drying|smoking|curing|salting"),
    ("toothache what can I do", r"tooth|dental"),
    ("how do I treat an allergic reaction", r"allerg|anaphyla"),
]


if __name__ == "__main__":
    fa = FieldArchive()
    if "--keyword-only" in sys.argv:
        fa.vecs = None
    print("vectors:", "on" if fa.vecs is not None else "off (keyword only)")
    for name, qs in (("tune", TUNE), ("held", HELD)):
        top1 = top3 = 0
        misses = []
        t = time.perf_counter()
        for q, pat in qs:
            ok = [bool(re.search(pat, h["title"], re.I)) for h in fa.search(q)]
            top1 += ok[:1] == [True]
            top3 += any(ok)
            if ok[:1] != [True]:
                misses.append(f"    {'top-3' if any(ok) else 'MISS '}  {q}")
        ms = (time.perf_counter() - t) * 1000 / len(qs)
        print(f"{name}: top-1 {top1}/{len(qs)}  top-3 {top3}/{len(qs)}  {ms:.0f} ms/question")
        if "-v" in sys.argv:
            print("\n".join(misses))
