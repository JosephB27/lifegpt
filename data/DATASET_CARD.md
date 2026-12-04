---
license:
- cc-by-sa-4.0
- odbl
language:
- en
pretty_name: Field Archive (English, Pi-optimized fork of WorldEndArchive V2)
size_categories:
- 10K<n<100K
task_categories:
- question-answering
tags:
- offline
- survival
- rag
- raspberry-pi
- knowledge-base
---

# Field Archive

An English-only, survival-focused fork of [WorldEndArchive V2](https://huggingface.co/datasets/neooriginal/WorldEndArchive-V2), packaged as one SQLite file that a Raspberry Pi 4 can search in milliseconds with no internet.

## What changed from upstream

| | Upstream V2 | Field Archive (core) |
|---|---|---|
| Languages | English + German (116,801 entries) | English only |
| Entries | 63,280 English | 31,998 |
| Words | ~27.6M | ~13.8M |
| Format | Parquet + FTS4 SQLite | One SQLite file, FTS5 (porter stemming), RAG chunks |
| Retrieval units | Whole entries (~440 words) | 88,509 chunks (~150 words avg, heading-aware) |
| Ranking | none | `priority` score per entry (importance + survival category + how-to + primary source) |
| Map layer | 35,390 places | Same 35,390 places, with a lat/lon index for "nearest hospital" lookups |

### Selection rule (core profile)

An English entry is kept when any of these hold:

1. Category is survival-relevant (survival & outdoors, water & sanitation, first aid & medicine, health & body, food & agriculture, energy & engineering, physics & chemistry, biology & nature, earth & space) and importance ≥ 2
2. It's a how-to with importance ≥ 3
3. Importance ≥ 4 and the category isn't people, culture & arts, or philosophy & religion
4. Importance = 5 (anything "everyone should know")

Then duplicates are removed (same normalized title, or same opening 60 words). Survival, water and first aid categories are kept almost entirely; people, culture and pop-tech are trimmed hardest. The `full` profile keeps every English entry.

### Chunking

Bodies are split on `##` headings. Sections under 120 words merge with their neighbour, sections over 350 words split at paragraph breaks. Each chunk keeps its entry's title, section name, warnings, keywords and source, so the device can show "[1] External Bleeding (First Aid) > What it is" plus the safety notes with every answer.

## Files

- `field_archive.db`: tables `entries`, `chunks`, `chunks_fts` (FTS5), `places`, `meta`
- `build_field_archive.py`: rebuilds everything from the upstream parquet files (`--profile core|full`, `--stats`, `--embed-only`)
- `search.py`: hybrid search (keyword now; vectors automatically once `embeddings.f16.npy` exists) and nearest-place lookup

## Adding vectors (optional, run on a laptop)

```bash
pip install fastembed numpy
python3 build_field_archive.py --out ./out --embed-only
python3 search.py --fetch-model      # once, online: saves the query model (64 MB) in ./embed_model
```

This writes `embeddings.f16.npy` (88,509 × 384, ~68 MB) using `BAAI/bge-small-en-v1.5`, truncated to 256 tokens. Questions get the prefix the model expects (stored in the db's `meta` table as `query_prefix`); passages get none. It's resumable if interrupted. `search.py` picks it up automatically and fuses keyword and vector results. It only ever loads the query model from `embed_model/` next to the database (never from the network), and falls back to keyword search with a warning if that folder is missing.

## License and attribution

Entries are adaptations of Wikipedia and Wikibooks articles (CC BY-SA 4.0) and US Army field manuals (public domain), via WorldEndArchive V2 by [Neo](https://github.com/neooriginal). This fork is distributed under CC BY-SA 4.0. Every entry keeps its `source_title`, `source_url` and `license`.

The places table is built from OpenStreetMap data, © OpenStreetMap contributors, under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

Upstream entries were rewritten by language models and scored for faithfulness. Treat them as a well-checked companion, not a medical authority, and keep primary sources (field manuals, CERT, MedlinePlus) alongside for anything medical.
