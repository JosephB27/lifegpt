#!/usr/bin/env python3
"""
Hybrid search over field_archive.db (keyword FTS5 + vector), Pi-friendly.

  python3 search.py "how do I purify creek water"
  python3 search.py --near 49.28,-123.12 --cat hospital

  python3 search.py --fetch-model     # once, online: download the query-embedding model next to the db

Needs: numpy, fastembed (ONNX Runtime works on Raspberry Pi OS 64-bit).
"""
import argparse, json, math, os, re, sqlite3, sys, time
import numpy as np

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
EMBED_MODEL = "BAAI/bge-small-en-v1.5"  # same as build_field_archive.py; the db's meta table is what search reads
# question words carry no topic and match half the library ("for": 53,706 of 88,509 chunks)
STOPWORDS = frozenset("""a about am an and any are as at be been but by can could did do does for from get had
has have how i if in into is it its me my of on or our should so some than that the their them then there these
they this to was we were what when where which who why will with would you your someone something""".split())


def load_embed_model(folder, name, offline=True):
    """The query-embedding model lives in <folder>/embed_model. offline=True never touches the network."""
    from fastembed import TextEmbedding
    return TextEmbedding(name, cache_dir=os.path.join(folder, "embed_model"), local_files_only=offline)


class FieldArchive:
    def __init__(self, folder=HERE):
        db = os.path.join(folder, "field_archive.db")
        if not os.path.exists(db):  # sqlite would silently create an empty file here
            raise FileNotFoundError(f"field_archive.db not found in {os.path.abspath(folder)} "
                                    "(bash data/fetch_data.sh, or gunzip -c field_archive.db.gz > field_archive.db)")
        self.con = sqlite3.connect(db, check_same_thread=False)
        self.meta = dict(self.con.execute("SELECT key, value FROM meta"))
        self.vecs = None
        ef = self.meta.get("embed_file")
        if ef and os.path.exists(os.path.join(folder, ef)):
            try:
                self.model = load_embed_model(folder, self.meta["embed_model"])
                # float16 on disk, memory-mapped; ~68 MB for the core profile
                self.vecs = np.load(os.path.join(folder, ef), mmap_mode="r")
            except Exception as e:  # no model on disk yet, or fastembed missing: keyword search still works
                print(f"search: vectors off, keyword only. Run data/fetch_data.sh once online. ({e})",
                      file=sys.stderr)

    @staticmethod
    def _terms(q):
        return [t for t in re.findall(r"[a-z0-9]+", q.lower()) if len(t) > 2 and t not in STOPWORDS]

    def _fts(self, q, k):
        """Keyword search. Returns [(entry_id, chunk_id)]: best entry first, each with its best passage."""
        terms = self._terms(q)
        if not terms:
            return []
        # top k chunks by bm25, each score scaled by the entry's priority (2.5 .. 8.5): on its own bm25
        # puts "Coagulopathy" above "External Bleeding (First Aid)" for "how do I stop heavy bleeding"
        rows = self.con.execute(
            "SELECT c.entry_id, c.id, t.s * c.priority, c.words FROM (SELECT rowid, -bm25(chunks_fts, 4.0, 2.0, 1.0, 3.0) s "
            "FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY s DESC LIMIT ?) t JOIN chunks c ON c.id = t.rowid "
            "ORDER BY 3 DESC, c.id", (" OR ".join(terms), k)).fetchall()
        per = {}
        for eid, cid, s, words in rows:
            per.setdefault(eid, []).append((s, cid, words))
        # an entry with several matching passages is more likely the right one: best + 0.3 x the next two
        ranked = sorted(per.items(), key=lambda e: e[1][0][0] + 0.3 * sum(x[0] for x in e[1][1:3]), reverse=True)
        # bm25 likes short passages, and a 5-word one ("- **Snares**: work while unattended.") is no use on
        # the screen or to the LLM: when picking which passage to show, mark down those under 40 words
        return [(eid, max(lst, key=lambda x: x[0] * min(1.0, x[2] / 40.0))[1]) for eid, lst in ranked]

    def _vec(self, q, k):
        if self.vecs is None:
            return []
        qv = np.array(list(self.model.embed([self.meta["query_prefix"] + q]))[0], dtype=np.float32)
        qv /= np.linalg.norm(qv) + 1e-9
        scores = np.empty(len(self.vecs), dtype=np.float32)
        for i in range(0, len(scores), 8192):  # numpy has no fast float16 matmul: cast 12 MB at a time instead
            scores[i:i + 8192] = self.vecs[i:i + 8192].astype(np.float32) @ qv
        top = np.argpartition(-scores, k)[:k] if k < len(scores) else np.arange(len(scores))
        top = top[np.argsort(-scores[top])]
        return [int(i) + 1 for i in top]  # chunk ids start at 1

    def _vec_entries(self, q, k):
        """Vector search in the same shape as _fts: [(entry_id, chunk_id)], best first, one per entry."""
        ids = self._vec(q, k)
        if not ids:
            return []
        entry = dict(self.con.execute(
            f"SELECT id, entry_id FROM chunks WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall())
        out, seen = [], set()
        for cid in ids:
            if entry[cid] not in seen:
                seen.add(entry[cid])
                out.append((entry[cid], cid))
        return out

    def search(self, q, k=3, pool=40):
        if not self._terms(q):  # "what should I do": no topic. Keywords would match on "should", and vectors
            return []           # always return their nearest 3, so either way it is three random cards
        score, passage = {}, {}
        # reciprocal rank fusion, per entry. Vectors count 1.5x: a question that describes the situation
        # ("blood is spurting out of his leg") shares few words with the right entry. See eval_search.py HARD
        for w, lst in ((1.0, self._fts(q, pool)), (1.5, self._vec_entries(q, pool))):
            for rank, (eid, cid) in enumerate(lst):
                score[eid] = score.get(eid, 0) + w / (20 + rank)
                passage.setdefault(eid, cid)  # the keyword passage if both found the entry
        out = []
        for eid in sorted(score, key=score.get, reverse=True)[:k]:  # stable: with one list its order is kept
            row = self.con.execute(
                "SELECT c.id, c.section, c.text, e.title, e.category, e.warnings, e.source_title, "
                "e.source_url, e.license FROM chunks c JOIN entries e ON e.id = c.entry_id "
                "WHERE c.id = ?", (passage[eid],)).fetchone()
            out.append(dict(chunk_id=row[0], section=row[1], text=row[2], title=row[3], category=row[4],
                            warnings=json.loads(row[5] or "[]"), source=row[6], url=row[7], license=row[8]))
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
    ap.add_argument("--fetch-model", action="store_true", help="download the query-embedding model (needs internet)")
    a = ap.parse_args()
    if a.fetch_model:
        load_embed_model(HERE, EMBED_MODEL, offline=False)
        print(f"embedding model saved in {os.path.join(os.path.abspath(HERE), 'embed_model')}")
        sys.exit(0)
    if not (a.query or a.near):
        ap.error("give a query, --near LAT,LON or --fetch-model")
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
