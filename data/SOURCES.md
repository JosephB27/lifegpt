# Data sources

## Built: Field Archive (`field_archive.db`)

Fork of **WorldEndArchive V2** (huggingface.co/datasets/neooriginal/WorldEndArchive-V2, by Neo), English only, survival-weighted.

| | Upstream | Field Archive (core) |
|---|---|---|
| Entries | 63,280 EN + 53,521 DE | 31,998 EN |
| Search units | whole entries | 88,509 chunks, ~150 words, heading-aware |
| Index | FTS4 | FTS5 (porter) + `priority` ranking |
| Places | 35,390 | 35,390 (6,484 in CA + US), lat/lon indexed |
| Size | — | 289 MB (113 MB gzipped) |

Schema: `entries(id, slug, title, category, kind, summary, warnings JSON, keywords, importance, priority, source_title, source_url, license)`, `chunks(id, entry_id, ord, section, text, words, priority)`, `chunks_fts(title, section, text, keywords)`, `places(name, category, summary, features, city, importance, lat, lon, country, osm, wikidata, source_url)`, `meta(key, value)`.

Rebuild: download `data/en.parquet` and `data/places_en.parquet` from the HF repo into `./wea`, then `python3 build_field_archive.py --src ./wea --out . --profile core` (or `--profile full` for all 60,743 deduped English entries).

Embeddings (Joseph runs these): `python3 build_field_archive.py --out . --embed-only` writes `embeddings.f16.npy`, 88,509 × 384 float16 (~68 MB), BAAI/bge-small-en-v1.5, max 256 tokens, resumable. Text embedded per chunk = `title - section` + (summary, first chunk only) + chunk text. Queries get the bge prefix "Represent this sentence for searching relevant passages: " (`query_prefix` in the db's `meta`).

License: CC BY-SA 4.0 (entries) + ODbL 1.0 (places). Keep attribution.

Caveat: upstream entries were rewritten by LLMs and scored for faithfulness. For medical topics, index primary sources too (below) and rank them first.

## Tier 1: add to search (small, high value)

| Source | Where | License |
|---|---|---|
| FEMA CERT Basic Training Participant Manual (2019), 268 pp, 5.3 MB | govinfo.gov (GOVPUB-HS5_100-PURL-gpo185734) | public domain |
| US Army FM 21-10 Field Hygiene & Sanitation (2000) | archive.org/details/FM21-10_2000 | public domain |
| survivalRAG: ~29.8k chunks / 296 sources with provenance | github.com/bdkoeh/survivalRAG | PD + CC |
| waycore-knowledge: 88 PD survival docs, prebuilt MiniLM index | github.com/dmitry-grechko/waycore-knowledge | CC0 |
| MedQuAD: 47,457 NIH medical Q&A | github.com/abachaa/MedQuAD | CC BY 4.0 |
| emergency-response-instructions | huggingface.co/datasets/nuhmanpk/emergency-response-instructions | CC BY 4.0 |
| USDA Complete Guide to Home Canning | USDA / NCHFP | public domain |
| PreparedBC guides, Public Safety Canada prep guide | preparedbc.ca, getprepared.gc.ca | check terms |
| Hesperian, *Where There Is No Doctor* | hesperian.org | free download, check terms |
| Kephart *Camping and Woodcraft* (LOC), Beard *Shelters, Shacks and Shanties* (Gutenberg #28255), Sears *Woodcraft and Camping* (Gutenberg #34607) | loc.gov, gutenberg.org | public domain |
| Joseph's own notes (shutoffs, meds, meet-up plan, local frequencies) | `data/personal/*.md` | private |

Already inside the Field Archive (don't double-add): FM 3-05.70 Survival (2002), FM 4-25.11 First Aid (2002), FM 21-76-1 SERE (1999).

Ingest pattern for new docs: PDF → text (PyMuPDF), split on headings into ~150–350-word chunks, insert into `entries` + `chunks` + `chunks_fts` with `priority` = 6.5 for primary medical/survival manuals (above most archive entries), then re-run `--embed-only`. **TODO:** it currently re-embeds every chunk (resumable if interrupted, but not incremental). Make it append vectors only for new chunk ids.

## Tier 2: Kiwix browse mode (too big to index on a Pi)

From download.kiwix.org/zim/: Ham Radio SE ~72 MB · Outdoors SE ~136 MB · Cooking SE ~227 MB · Motor Vehicle SE ~326 MB · Gardening SE ~883 MB · Wikivoyage ~1.0 GB · Wikipedia Medicine maxi ~1.7 GB · MedlinePlus ~1.8 GB · DIY SE ~1.9 GB · MDWiki ~2.1 GB · iFixit ~3.6 GB · Wikipedia top maxi ~6.5 GB. About 20 GB total. Serve with `kiwix-serve` over the Pi's own Wi-Fi hotspot.
