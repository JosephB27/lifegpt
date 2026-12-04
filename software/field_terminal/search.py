#!/usr/bin/env python3
"""
Hybrid search over field_archive.db (keyword FTS5 + vector), Pi-friendly.

  python3 search.py "how do I purify creek water"
  python3 search.py --near 49.28,-123.12 --cat hospital

Needs: numpy, fastembed (ONNX Runtime works on Raspberry Pi OS 64-bit).
"""
import argparse, json, math, os, re, sqlite3, time
import numpy as np

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")


class FieldArchive:
    def __init__(self, folder=HERE):
        self.con = sqlite3.connect(os.path.join(folder, "field_archive.db"), check_same_thread=False)
        self.meta = dict(self.con.execute("SELECT key, value FROM meta"))
        self.vecs = None
        ef = self.meta.get("embed_file")
        if ef and os.path.exists(os.path.join(folder, ef)):
            # float16 on disk, memory-mapped; ~68 MB for the core profile
            self.vecs = np.load(os.path.join(folder, ef), mmap_mode="r")
            from fastembed import TextEmbedding
            self.model = TextEmbedding(self.meta["embed_model"])

    def _fts(self, q, k):
        terms = [t for t in re.findall(r"[a-z0-9]+", q.lower()) if len(t) > 2]
        if not terms:
            return []
        match = " OR ".join(terms)
        rows = self.con.execute(
            "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? "
            "ORDER BY bm25(chunks_fts, 4.0, 2.0, 1.0, 3.0) LIMIT ?", (match, k)).fetchall()
        return [r[0] for r in rows]

    def _vec(self, q, k):
        if self.vecs is None:
            return []
        qv = np.array(list(self.model.embed([self.meta["query_prefix"] + q]))[0], dtype=np.float32)
        qv /= np.linalg.norm(qv) + 1e-9
        scores = self.vecs @ qv.astype(np.float16)
        top = np.argpartition(-scores, k)[:k]
        top = top[np.argsort(-scores[top])]
        return [int(i) + 1 for i in top]  # chunk ids start at 1

    def search(self, q, k=3, pool=40):
        fts, vec = self._fts(q, pool), self._vec(q, pool)
        score = {}
        for lst in (fts, vec):  # reciprocal rank fusion
            for rank, cid in enumerate(lst):
                score[cid] = score.get(cid, 0) + 1.0 / (60 + rank)
        if not score:
            return []
        ids = list(score)
        pri = dict(self.con.execute(
            f"SELECT id, priority FROM chunks WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall())
        # small nudge toward survival-relevant, high-importance entries
        ranked = sorted(ids, key=lambda c: score[c] * (1 + 0.03 * pri.get(c, 0)), reverse=True)
        out, seen = [], set()
        for cid in ranked:
            row = self.con.execute(
                "SELECT c.id, c.section, c.text, e.title, e.category, e.warnings, e.source_title, "
                "e.source_url, e.license, e.id FROM chunks c JOIN entries e ON e.id = c.entry_id "
                "WHERE c.id = ?", (cid,)).fetchone()
            if row[9] in seen:  # one passage per entry
                continue
            seen.add(row[9])
            out.append(dict(chunk_id=row[0], section=row[1], text=row[2], title=row[3], category=row[4],
                            warnings=json.loads(row[5] or "[]"), source=row[6], url=row[7], license=row[8]))
            if len(out) == k:
                break
        return out

    def near(self, lat, lon, category=None, k=5):
        q = "SELECT name, category, city, country, lat, lon, summary FROM places WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?"
        args = [lat - 3, lat + 3, lon - 4, lon + 4]
        if category:
            q += " AND category = ?"
            args.append(category)
        rows = self.con.execute(q, args).fetchall()

        def km(r):
            p1, p2 = math.radians(lat), math.radians(r[4])
            dl, dp = math.radians(r[5] - lon), p2 - p1
            a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
            return 6371 * 2 * math.asin(math.sqrt(a))
        return sorted(((km(r), r) for r in rows), key=lambda x: x[0])[:k]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="?")
    ap.add_argument("--near")
    ap.add_argument("--cat")
    a = ap.parse_args()
    fa = FieldArchive()
    if a.near:
        lat, lon = map(float, a.near.split(","))
        for d, r in fa.near(lat, lon, a.cat):
            print(f"{d:6.1f} km  {r[0]} ({r[1]}, {r[2]})")
    else:
        t = time.time()
        res = fa.search(a.query)
        print(f"{(time.time() - t) * 1000:.0f} ms\n")
        for i, r in enumerate(res, 1):
            print(f"[{i}] {r['title']}" + (f" > {r['section']}" if r['section'] else "") + f"  ({r['category']})")
            for w in r["warnings"]:
                print(f"    WARNING: {w}")
            print("    " + r["text"][:300].replace("\n", " ") + " ...")
            print(f"    source: {r['source']} ({r['license']})\n")
