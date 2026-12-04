#!/usr/bin/env python3
"""
Field Archive builder: an English-only, Pi-optimized fork of WorldEndArchive V2.

Input  : WorldEndArchive V2 English parquet files (Hugging Face: neooriginal/WorldEndArchive-V2)
Output : field_archive.db   SQLite with entries, chunks, FTS5 keyword index, places, meta
         embeddings.f16.npy one normalized 384-d vector per chunk (row i = chunk id i+1)

Usage:
  python3 build_field_archive.py --src ./wea --out ./out --profile core
  python3 build_field_archive.py --src ./wea --out ./out --profile full --no-embed
  python3 build_field_archive.py --src ./wea --stats

License: entries CC BY-SA 4.0 (Wikipedia/Wikibooks) or public domain (US Army manuals),
places ODbL (OpenStreetMap). Attribution is kept per entry; the output inherits these licenses.
"""
import argparse, hashlib, json, os, re, sqlite3, sys, time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

EMBED_MODEL = "BAAI/bge-small-en-v1.5"  # 384-d, 12 layers, 64 MB quantized ONNX. Best of three on eval_search.py
# bge wants this in front of the question (not the passages): 93 top-1 with it, 89 without, vectors only
EMBED_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
EMBED_MAX_TOKENS = 256

# Categories that matter most for a survival device, with a ranking boost
CORE_CATS = {
    "survival & outdoors": 2.0,
    "water & sanitation": 2.0,
    "first aid & medicine": 2.0,
    "health & body": 1.0,
    "food & agriculture": 1.0,
    "energy & engineering": 0.5,
    "physics & chemistry": 0.5,
    "biology & nature": 0.5,
    "earth & space": 0.5,
}
LOW_VALUE_CATS = {"people", "culture & arts", "philosophy & religion"}


def keep_core(r) -> bool:
    cat, imp, kind = r["category"], r["importance"], r["kind"]
    if cat in CORE_CATS and imp >= 2:
        return True
    if kind == "howto" and imp >= 3:
        return True
    if imp >= 4 and cat not in LOW_VALUE_CATS:
        return True
    if imp == 5:
        return True
    return False


def priority(r) -> float:
    p = float(r["importance"]) + CORE_CATS.get(r["category"], 0.0)
    if r["kind"] == "howto":
        p += 1.0
    if str(r["license"]).startswith("public domain"):
        p += 0.5  # primary-source field manuals
    return p


def norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(t).lower()).strip()


def to_list(v):
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    try:
        return [str(x) for x in list(v)]
    except TypeError:
        return [str(v)]


def chunk_body(title: str, body: str, min_words=120, max_words=350):
    """Split a markdown body on '## ' headings, merge tiny sections, split huge ones."""
    sections, cur_head, cur = [], "", []
    for line in str(body).splitlines():
        m = re.match(r"^#{2,3}\s+(.*)", line)
        if m:
            if cur:
                sections.append((cur_head, "\n".join(cur).strip()))
            cur_head, cur = m.group(1).strip(), []
        else:
            cur.append(line)
    if cur:
        sections.append((cur_head, "\n".join(cur).strip()))
    sections = [(h, t) for h, t in sections if t]

    # split oversized sections by paragraph
    split = []
    for h, t in sections:
        words = t.split()
        if len(words) <= max_words:
            split.append((h, t))
            continue
        buf, n = [], 0
        for para in re.split(r"\n\s*\n", t):
            pw = len(para.split())
            if n + pw > max_words and buf:
                split.append((h, "\n\n".join(buf)))
                buf, n = [], 0
            buf.append(para)
            n += pw
        if buf:
            split.append((h, "\n\n".join(buf)))

    # merge undersized neighbours
    merged = []
    for h, t in split:
        if merged and len(merged[-1][1].split()) < min_words and \
                len(merged[-1][1].split()) + len(t.split()) <= max_words:
            ph, pt = merged[-1]
            merged[-1] = (ph if ph else h, pt + ("\n\n### " + h + "\n" if h else "\n\n") + t)
        else:
            merged.append((h, t))
    return merged or [("", str(body))]


def load(src):
    df = pd.read_parquet(os.path.join(src, "en.parquet"))
    df = df[df["lang"] == "en"].copy()
    places = pd.read_parquet(os.path.join(src, "places_en.parquet"))
    return df, places


def select(df, profile):
    if profile == "full":
        out = df.copy()
    else:
        out = df[df.apply(keep_core, axis=1)].copy()
    # de-duplicate: same normalized title, keep the most important / longest
    out["_nt"] = out["title"].map(norm_title)
    out["_len"] = out["body"].str.len()
    out = out.sort_values(["importance", "_len"], ascending=False)
    out = out.drop_duplicates("_nt")
    # near-duplicate bodies (same opening)
    out["_h"] = out["body"].map(lambda b: hashlib.md5(" ".join(str(b).split()[:60]).encode()).hexdigest())
    out = out.drop_duplicates("_h")
    return out.drop(columns=["_nt", "_len", "_h"]).sort_values("id")


def stats(df):
    df = df.copy()
    df["words"] = df["body"].str.split().str.len()
    for prof in ("core", "full"):
        s = select(df, prof)
        print(f"\n== {prof}: {len(s):,} entries, {s['words'].sum():,} words")
        print(s.groupby("category").size().sort_values(ascending=False).to_string())


def build(src, out_dir, profile, do_embed):
    os.makedirs(out_dir, exist_ok=True)
    df, places = load(src)
    sel = select(df, profile)
    print(f"[select] {profile}: {len(sel):,} of {len(df):,} English entries", flush=True)

    db_path = os.path.join(out_dir, "field_archive.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    con = sqlite3.connect(db_path)
    con.executescript("""
    PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE entries(
      id INTEGER PRIMARY KEY, slug TEXT, title TEXT, category TEXT, kind TEXT,
      summary TEXT, warnings TEXT, keywords TEXT, importance INTEGER,
      priority REAL, source_title TEXT, source_url TEXT, license TEXT);
    CREATE TABLE chunks(
      id INTEGER PRIMARY KEY, entry_id INTEGER REFERENCES entries(id), ord INTEGER,
      section TEXT, text TEXT, words INTEGER, priority REAL);
    CREATE INDEX chunks_entry ON chunks(entry_id);
    CREATE VIRTUAL TABLE chunks_fts USING fts5(
      title, section, text, keywords, tokenize='porter unicode61');
    CREATE TABLE places(
      id INTEGER PRIMARY KEY, name TEXT, category TEXT, summary TEXT, features TEXT,
      city TEXT, importance INTEGER, lat REAL, lon REAL, country TEXT,
      osm TEXT, wikidata TEXT, source_url TEXT);
    CREATE INDEX places_geo ON places(lat, lon);
    CREATE INDEX places_cat ON places(category);
    """)

    chunk_rows = []
    cid = 0
    for _, r in sel.iterrows():
        warnings = to_list(r["warnings"])
        keywords = to_list(r["keywords"])
        pr = priority(r)
        con.execute(
            "INSERT INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (int(r["id"]), r["slug"], r["title"], r["category"], r["kind"], r["summary"],
             json.dumps(warnings), ", ".join(keywords), int(r["importance"]), pr,
             r["source_title"], r["source_url"], r["license"]))
        for i, (sec, text) in enumerate(chunk_body(r["title"], r["body"])):
            cid += 1
            words = len(text.split())
            chunk_rows.append((cid, int(r["id"]), i, sec, text, words, pr))
            con.execute("INSERT INTO chunks_fts(rowid,title,section,text,keywords) VALUES (?,?,?,?,?)",
                        (cid, r["title"], sec, text, " ".join(keywords)))
    con.executemany("INSERT INTO chunks VALUES (?,?,?,?,?,?,?)", chunk_rows)

    pcols = ["name", "category", "summary", "features", "city", "importance", "lat", "lon",
             "country", "osm", "wikidata", "source_url"]
    prow = []
    for i, p in enumerate(places[pcols].itertuples(index=False), 1):
        p = list(p)
        p[3] = ", ".join(to_list(p[3])) if not isinstance(p[3], str) else p[3]
        prow.append([i] + [None if (isinstance(v, float) and np.isnan(v)) else v for v in p])
    con.executemany("INSERT INTO places VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", prow)

    meta = {
        "name": "Field Archive (English, Pi-optimized fork of WorldEndArchive V2)",
        "upstream": "https://huggingface.co/datasets/neooriginal/WorldEndArchive-V2",
        "profile": profile,
        "built_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "entries": str(len(sel)), "chunks": str(cid), "places": str(len(prow)),
        "embed_model": EMBED_MODEL,
        "embed_file": "embeddings.f16.npy",
        "query_prefix": EMBED_QUERY_PREFIX,
        "license": "Entries CC BY-SA 4.0 / public domain (see entries.license); places ODbL 1.0",
    }
    con.executemany("INSERT INTO meta VALUES (?,?)", list(meta.items()))
    con.commit()
    print(f"[db] {len(sel):,} entries, {cid:,} chunks, {len(prow):,} places", flush=True)

    con.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('optimize')")
    con.commit()
    con.execute("VACUUM")
    con.close()
    print("[done] db", flush=True)
    if do_embed:
        embed(out_dir)


def embed_text_for(con):
    rows = con.execute(
        "SELECT c.id, e.title, c.section, c.ord, e.summary, c.text FROM chunks c "
        "JOIN entries e ON e.id = c.entry_id ORDER BY c.id").fetchall()
    for cid, title, sec, ord_, summary, text in rows:
        head = title + (f" - {sec}" if sec else "")
        lead = (summary + "\n") if ord_ == 0 and summary else ""
        yield cid, f"{head}\n{lead}{text}"


def embed(out_dir, batch=32, threads=None):
    """Embed every chunk. Resumable: progress is checkpointed to embeddings.partial.npy."""
    from fastembed import TextEmbedding
    con = sqlite3.connect(os.path.join(out_dir, "field_archive.db"))
    items = list(embed_text_for(con))
    n = len(items)
    part_path = os.path.join(out_dir, "embeddings.partial.npy")
    vecs = np.load(part_path) if os.path.exists(part_path) else np.zeros((n, 384), dtype=np.float16)
    done_mask = np.abs(vecs).sum(axis=1) > 0
    model = TextEmbedding(EMBED_MODEL, threads=threads)
    model.model.tokenizer.enable_truncation(max_length=EMBED_MAX_TOKENS)
    todo = [i for i in range(n) if not done_mask[i]]
    t0, step = time.time(), batch * 16
    for s in range(0, len(todo), step):
        idx = todo[s:s + step]
        emb = np.array(list(model.embed([items[i][1] for i in idx], batch_size=batch)), dtype=np.float32)
        emb /= np.linalg.norm(emb, axis=1, keepdims=True) + 1e-9
        vecs[idx] = emb.astype(np.float16)
        np.save(part_path, vecs)
        done = s + len(idx)
        rate = done / (time.time() - t0)
        print(f"[embed] {done:,}/{len(todo):,}  {rate:.0f}/s  eta {(len(todo) - done) / rate / 60:.1f} min", flush=True)
    np.save(os.path.join(out_dir, "embeddings.f16.npy"), vecs)
    os.remove(part_path)
    # search loads whichever model the db names, so a re-embed with a new EMBED_MODEL has to say so here
    con.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)",
                    [("embed_model", EMBED_MODEL), ("query_prefix", EMBED_QUERY_PREFIX)])
    con.commit()
    print("[done] embeddings", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="./wea")
    ap.add_argument("--out", default="./out")
    ap.add_argument("--profile", choices=["core", "full"], default="core")
    ap.add_argument("--no-embed", action="store_true")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--embed-only", action="store_true", help="(re)embed an existing db, resumable")
    a = ap.parse_args()
    if a.stats:
        stats(load(a.src)[0])
        sys.exit(0)
    if a.embed_only:
        embed(a.out)
        sys.exit(0)
    build(a.src, a.out, a.profile, not a.no_embed)
