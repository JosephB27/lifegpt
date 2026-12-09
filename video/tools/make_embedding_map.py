#!/usr/bin/env python3
"""Data for the search explainer clips (storyboard 7.3, 7.4): real passages of the library as points on one 2D
map, and for each of the video's three questions where it lands, its 40 nearest passages and how alike each is.

    python3 video/tools/make_embedding_map.py      # -> video/graphics/embedding_map/map.json

About 2,400 of the 88,509 passages: a random 2,000, the 100 nearest to each of three topics (so the clusters the
storyboard names are populated), and each question's 40 nearest. Projected from 384 dimensions to 2 with UMAP
(cosine), the three questions included, so one map serves all three clips.
Needs numpy, fastembed, umap-learn and the data/ files.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "software"))
from lifegpt.brains import plain  # noqa: E402
from lifegpt.search import FieldArchive  # noqa: E402

# the three questions of the script (section 5), with a short name for the file
QUESTIONS = [("water", "How do I make creek water safe to drink?"),
             ("bleeding", "I cut my leg and it won't stop bleeding."),
             ("fire", "It's pouring rain and everything's soaked. How do I start a fire?")]
TOPICS = {"water": "purifying drinking water in the wild", "fire": "how to start a fire", "bleeding": "stop bleeding from a wound"}
OUT = os.path.join(REPO, "video", "graphics", "embedding_map")


def main():
    import umap
    fa = FieldArchive(os.path.join(REPO, "data"))
    vecs = np.asarray(fa.vecs, dtype=np.float32)
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    embed = lambda text: (lambda v: v / np.linalg.norm(v))(np.array(list(fa.model.embed([fa.meta["query_prefix"] + text]))[0], dtype=np.float32))
    rng = np.random.default_rng(7)
    chosen = set(rng.choice(len(vecs), 2000, replace=False).tolist())
    topic_of = {}
    for name, text in TOPICS.items():
        for i in np.argsort(-(vecs @ embed(text)))[:100]:
            topic_of.setdefault(int(i), name)
            chosen.add(int(i))
    asked = []
    for name, q in QUESTIONS:
        qv = embed(q)
        t0 = time.perf_counter()
        hits = [h["chunk_id"] - 1 for h in fa.search(q, k=3)]   # what the device itself returns (keywords + embeddings)
        took = time.perf_counter() - t0
        # nearest passages by the embeddings alone, one per entry (embeddings row i = chunk id i + 1)
        order = np.argsort(-(vecs @ qv))[:600].tolist()
        entry_of = dict(fa.con.execute(f"SELECT id - 1, entry_id FROM chunks WHERE id - 1 IN ({','.join(map(str, order))})"))
        near, seen = [], set()
        for i in order:
            if entry_of[i] not in seen:
                seen.add(entry_of[i])
                near.append(i)
            if len(near) == 40:
                break
        chosen.update(near)
        chosen.update(hits)
        asked.append({"name": name, "q": q, "qv": qv, "near": near, "hits": hits, "took": took})
    idx = sorted(chosen)
    at = {i: n for n, i in enumerate(idx)}
    xy = umap.UMAP(n_neighbors=15, min_dist=0.25, metric="cosine", random_state=7).fit_transform(np.vstack([vecs[idx]] + [a["qv"][None] for a in asked]))
    xy = (xy - xy.min(0)) / (xy.max(0) - xy.min(0))
    titles = dict(fa.con.execute(f"SELECT c.id - 1, e.title FROM chunks c JOIN entries e ON e.id = c.entry_id WHERE c.id - 1 IN ({','.join(map(str, idx))})"))
    points = [{"x": round(float(x), 4), "y": round(float(y), 4), "title": titles[i], "topic": topic_of.get(i, "")} for i, (x, y) in zip(idx, xy[:len(idx)])]
    questions = []
    for k, a in enumerate(asked):
        show = a["near"][0]
        text = fa.con.execute("SELECT text FROM chunks WHERE id = ?", (show + 1,)).fetchone()[0]
        qx, qy = xy[len(idx) + k]
        questions.append({
            "name": a["name"], "question": a["q"], "x": round(float(qx), 4), "y": round(float(qy), 4),
            "numbers": [round(float(v), 3) for v in a["qv"][:6]],
            "near": [{"point": at[i], "cos": round(float(vecs[i] @ a["qv"]), 4)} for i in a["near"]],
            "passage": {"point": at[show], "title": titles[show], "text": " ".join(plain(text).split())[:260],
                        "numbers": [round(float(v), 3) for v in vecs[show][:6]]},
            # the three passages the device shows for this question, in its order. It ranks by meaning (embeddings)
            # and by matching words together, so they are not always the three nearest by meaning alone
            "hits": [{"point": at[i], "cos": round(float(vecs[i] @ a["qv"]), 4), "title": titles[i]} for i in a["hits"]],
            "search_seconds_on_this_mac": round(a["took"], 3)})
        top = [titles[i] for i in a["near"][:3]]
        a["hits"] = [titles[i] for i in a["hits"]]
        print(f"{a['name']}: {a['q']}")
        print("   nearest by embedding:", [(titles[i], round(float(vecs[i] @ a['qv']), 3)) for i in a["near"][:4]], "... 40th:", round(float(vecs[a['near'][-1]] @ a['qv']), 3))
        print("   the device returns:  ", [(h["title"], h["cos"]) for h in questions[-1]["hits"]],
              "(same three)" if set(top) == set(a["hits"]) else "(NOT the same three: the device also uses keywords)")
    os.makedirs(OUT, exist_ok=True)
    json.dump({"passages_total": len(vecs), "dimensions": int(vecs.shape[1]), "points": points, "questions": questions},
              open(os.path.join(OUT, "map.json"), "w"))
    print(f"{len(points)} points on the map")


if __name__ == "__main__":
    main()
