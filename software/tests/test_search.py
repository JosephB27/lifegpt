"""Library search on a tiny database, plus checks that the files meant to stay in sync still are."""
import contextlib
import io
import os
import sqlite3
import subprocess
import tempfile
import unittest

import numpy as np

from helpers import REPO, SOFTWARE, TITLES, make_library

from lifegpt.search import FieldArchive


class Search(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def test_keyword_search_gives_one_passage_per_entry(self):
        make_library(self.tmp)
        hits = FieldArchive(self.tmp).search("how do I purify creek water", k=3)
        self.assertEqual(sorted(h["title"] for h in hits), sorted(TITLES))
        self.assertEqual(hits[0]["warnings"], ["Boil 1 minute."])
        self.assertEqual(hits[0]["source"], "FM 21-76")

    def test_no_match_and_no_usable_words(self):
        make_library(self.tmp)
        fa = FieldArchive(self.tmp)
        self.assertEqual(fa.search("zzzz qqqq"), [])
        self.assertEqual(fa.search("a ? to"), [])
        self.assertEqual(fa.search("what should I do with it"), [])      # question words only: no topic
        self.assertEqual(len(fa.search("what should I do with water")), 3)

    def add_entry(self, eid, title, priority, texts):
        con = sqlite3.connect(os.path.join(self.tmp, "field_archive.db"))
        con.execute("INSERT INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (eid, title.lower(), title, "first aid", "howto", "", "[]", "", 4, priority, "", "", ""))
        for ord_, text in enumerate(texts):
            cid = eid * 10 + ord_
            con.execute("INSERT INTO chunks VALUES (?,?,?,?,?,?,?)",
                        (cid, eid, ord_, "", text, len(text.split()), priority))
            con.execute("INSERT INTO chunks_fts(rowid, title, section, text, keywords) VALUES (?,?,?,?,?)",
                        (cid, title, "", text, ""))
        con.commit()
        con.close()

    def test_priority_decides_between_equal_keyword_matches(self):
        make_library(self.tmp)
        text = "Tourniquet above the wound. " * 20
        self.add_entry(10, "Clotting disorder", 5.0, [text])
        self.add_entry(11, "Field dressing", 8.5, [text])
        self.add_entry(12, "Surgery history", 3.0, [text])
        hits = FieldArchive(self.tmp).search("how do I use a tourniquet")
        self.assertEqual([h["title"] for h in hits], ["Field dressing", "Clotting disorder", "Surgery history"])

    def test_entry_with_several_matching_passages_wins(self):
        make_library(self.tmp)
        text = "Splint the limb and pad it. " * 20
        self.add_entry(10, "One mention", 6.0, [text])
        self.add_entry(11, "Whole entry about it", 6.0, [text, text, text])
        hits = FieldArchive(self.tmp).search("splint")
        self.assertEqual([h["title"] for h in hits], ["Whole entry about it", "One mention"])
        self.assertEqual(hits[0]["chunk_id"], 110)                       # and its first passage is the one shown

    def test_a_fragment_is_not_the_passage_shown(self):
        make_library(self.tmp)
        self.add_entry(10, "Trapping", 6.0, ["Snares: work while unattended.",
                                             "Set the snare on a game trail. " + "Check it at dawn and at dusk. " * 12])
        hits = FieldArchive(self.tmp).search("snare")
        self.assertEqual(hits[0]["chunk_id"], 101)                       # bm25 alone prefers the 4-word chunk 100

    def test_missing_db_raises_and_creates_nothing(self):
        with self.assertRaises(FileNotFoundError) as e:
            FieldArchive(self.tmp)
        self.assertIn("gunzip", str(e.exception))
        self.assertEqual(os.listdir(self.tmp), [])

    def test_vectors_without_the_embedding_model_fall_back_to_keywords(self):
        # embeddings are on disk but data/embed_model is not: must not download, must still answer
        make_library(self.tmp, meta=[("embed_file", "embeddings.f16.npy"), ("query_prefix", ""),
                                     ("embed_model", "sentence-transformers/all-MiniLM-L6-v2")])
        np.save(os.path.join(self.tmp, "embeddings.f16.npy"), np.zeros((6, 384), dtype=np.float16))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            fa = FieldArchive(self.tmp)
        self.assertIsNone(fa.vecs)
        self.assertIn("keyword only", err.getvalue())
        self.assertEqual(len(fa.search("purify creek water")), 3)


class FakeEmbedder:
    def __init__(self, vec):
        self.vec, self.asked = vec, []

    def embed(self, texts):
        self.asked += texts
        return [self.vec for _ in texts]


class Vectors(unittest.TestCase):
    def test_vector_ranking_matches_plain_float32_maths(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_library(tmp, meta=[("query_prefix", "query: ")])
            fa = FieldArchive(tmp)
            self.addCleanup(fa.con.close)
            rng = np.random.default_rng(0)
            vecs = rng.standard_normal((20000, 384)).astype(np.float32)      # more than one 8192-row block
            vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
            q = vecs[12345] + 0.1 * rng.standard_normal(384).astype(np.float32)
            fa.vecs, fa.model = vecs.astype(np.float16), FakeEmbedder(q)
            got = fa._vec("anything", 40)
            want = np.argsort(-(vecs.astype(np.float16).astype(np.float32) @ (q / np.linalg.norm(q))))[:40]
            self.assertEqual(got, [int(i) + 1 for i in want])
            self.assertEqual(got[0], 12346)                                  # row 12345 = chunk id 12346
            self.assertEqual(fa.model.asked, ["query: anything"])

    def test_fewer_vectors_than_the_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_library(tmp, meta=[("query_prefix", "")])
            fa = FieldArchive(tmp)
            self.addCleanup(fa.con.close)
            vecs = np.eye(6, 384, dtype=np.float16)                          # one per chunk in the test library
            fa.vecs, fa.model = vecs, FakeEmbedder(np.asarray(vecs[4], dtype=np.float32))
            self.assertEqual(fa._vec("x", 40)[0], 5)
            hits = fa.search("zzzz qqqq", k=3)                               # no keyword match: vectors only
            self.assertEqual(hits[0]["chunk_id"], 5)
            self.assertEqual(len(hits), 3)
            self.assertEqual(fa.search("what should I do with it"), [])      # no topic: vectors must not answer either

    def test_keyword_and_vector_results_are_fused_per_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_library(tmp, meta=[("query_prefix", "")])
            fa = FieldArchive(tmp)
            self.addCleanup(fa.con.close)
            first, second, third = [h["title"] for h in fa.search("purify creek water")]
            vecs = np.eye(6, 384, dtype=np.float16)
            last_chunk = TITLES.index(third) * 2 + 1                         # 0-based row of its second chunk
            q = vecs[last_chunk] + 0.5 * vecs[TITLES.index(first) * 2]       # vector order: third, first, second
            fa.vecs, fa.model = vecs, FakeEmbedder(np.asarray(q, dtype=np.float32))
            hits = fa.search("purify creek water")
            self.assertEqual([h["title"] for h in hits][:2], [first, third])  # found by both, so it moves up
            self.assertEqual(hits[1]["chunk_id"], last_chunk)                # shown with its keyword passage

    def test_vectors_outweigh_keywords_when_the_two_disagree(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_library(tmp, meta=[("query_prefix", "")])
            fa = FieldArchive(tmp)
            self.addCleanup(fa.con.close)
            first, second, third = [h["title"] for h in fa.search("purify creek water")]
            vecs = np.eye(6, 384, dtype=np.float16)
            row = lambda title: vecs[TITLES.index(title) * 2].astype(np.float32)
            fa.vecs, fa.model = vecs, FakeEmbedder(row(third) + 0.5 * row(second) + 0.1 * row(first))
            # keywords say first, second, third and vectors say the reverse. Equal weights would keep `first` on top
            self.assertEqual([h["title"] for h in fa.search("purify creek water")], [third, second, first])


class InSync(unittest.TestCase):
    def test_data_search_is_the_same_code(self):
        def body(path):
            with open(path) as f:
                return [ln for ln in f if not ln.startswith("HERE = ")]
        self.assertEqual(body(os.path.join(REPO, "data", "search.py")),
                         body(os.path.join(SOFTWARE, "lifegpt", "search.py")),
                         "data/search.py and software/lifegpt/search.py differ (only the HERE line may)")

    def test_install_services_fills_every_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = os.path.join(tmp, "m.gguf")
            open(model, "w").close()
            out = os.path.join(tmp, "units")
            subprocess.run(["bash", os.path.join(SOFTWARE, "scripts", "install_services.sh"), model],
                           env={**os.environ, "LIFEGPT_UNIT_DIR": out}, check=True, capture_output=True)
            with open(os.path.join(out, "llama-server.service")) as f:
                llama = f.read()
            with open(os.path.join(out, "lifegpt.service")) as f:
                app = f.read()
            self.assertNotIn("@", llama + app)
            self.assertIn("/m.gguf --host 127.0.0.1", llama)
            self.assertIn(f"WorkingDirectory={SOFTWARE}", app)
            self.assertIn("HF_HUB_OFFLINE=1", app)


if __name__ == "__main__":
    unittest.main()
