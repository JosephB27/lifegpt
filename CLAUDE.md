# CLAUDE.md: lifegpt

You're helping Joseph build **lifegpt**, an offline "doomsday" survival assistant on a Raspberry Pi 4. Hold one button, ask a question out loud, and the device transcribes it, searches a survival library stored on the device, shows the top source passages on a 2" screen within ~3 s, and streams a short cited answer from a small local LLM underneath. No internet, ever, at runtime.

Read this file first, then `hardware/dimensions.yaml` (every physical number) and `docs/OPEN_QUESTIONS.md` (what's still unknown).

**Case work in progress (2026-12-05):** Joseph's six changes for case v1.1 are in `docs/CASE_V1_1_CHANGES.md`. He gives the details for each one in turn. Read that file before touching the case, and add his details to it as he gives them. Where it differs from the case rules below, it wins.

## Ground rules

1. **`hardware/dimensions.yaml` is the single source of truth** for physical dimensions. Never hard-code a dimension in CAD or docs. Add it to the YAML with a `status` (`measured` > `datasheet` > `derived` > `assumed`) and read it from there.
2. **Joseph's caliper measurements (`status: measured`) beat every datasheet and listing.** Example: the screen glass is 44.0 mm wide even though Waveshare's drawing says 47.8.
3. Anything `assumed` is a placeholder. When you touch a design decision that depends on one, say so and suggest what to measure.
4. **Button VCC goes to 3.3 V only (physical pin 17), never 5 V.** The DIYables module puts VCC on its OUT pin when pressed, and 5 V on a GPIO kills the Pi.
5. Runtime must work with Wi-Fi off. No cloud APIs, telemetry or online model downloads at runtime.
6. Small models make things up. **Sources are always shown before or alongside the AI answer**, and the prompt forces "Not in the library." when the passages don't cover the question. Don't remove that.
7. Keep RAM under ~2.5 GB total on the 4 GB Pi (OS ~0.4, LLM 1B Q4 ~1.0, whisper tiny ~0.2, search ~0.3). A model that spills to swap becomes unusable.
8. Joseph prefers concise answers, then action. When unsure about a physical fit, generate a small test coupon instead of a full print.

## Repo map

```
CLAUDE.md                     you are here
README.md                     human quick start
docs/
  BUILD_SPEC.md               full narrative spec (why each choice), parts, data sources, risks
  MEASUREMENTS.md             Joseph's raw caliper notes, verbatim, plus interpretation
  OPEN_QUESTIONS.md           unknowns, each with what to measure / decide
  JOURNAL.md                  the build told in order, with times, Joseph's words, milestones and setbacks: input for the video. Add a row when something works for the first time, fails, or changes the plan
  images/                     product photos, UI frames, CAD previews, Joseph's sketch photos (measure_*.jpg)
hardware/
  dimensions.yaml             ALL physical numbers (source of truth)
  WIRING.md                   pin-by-pin wiring (BCM + physical pins)
  ASSEMBLY.md                 print settings, print order, assembly steps
  cad/case.py                 parametric CadQuery model -> out/*.stl, *.step
  cad/verify_fit.py           intersects the parts with each other and with Pi / screen / plug stand-ins, and slides them together
  cad/make_plate.py           all STLs on one plate, in print orientation -> out/lifegpt_case_plate.3mf (256 x 256, P1S)
  cad/render_preview.py       PNG previews of the STLs (no CAD GUI needed)
  cad/out/                    last generated STL/STEP (regenerate, don't hand-edit)
  viewer/                     the case viewer page: 3D model, a picture for every assembly step, wire-by-wire header map
    lifegpt-case-viewer.html  the page (three.js from a CDN; published as a private claude.ai artifact, so it has no <html>/<body> of its own)
    make_data.py              -> case-data.js: the STL triangles, stand-ins, marked points and numbers the page reads
software/
  lifegpt/                    the app (Python package)
    app.py                    state machine + render loop (python -m lifegpt [--sim])
    ui.py                     320x240 Pillow frames (idle, listening, working, sources, answer)
    st7789.py                 minimal ST7789V SPI driver for the Waveshare 2" panel
    hardware_io.py            tap/hold button, arecord mic, sim twins of both + sim display
    brains.py                 whisper.cpp STT, library search wrapper, llama-server streaming client
    search.py                 hybrid FTS5 + vector search over data/field_archive.db
  config.yaml                 pins, paths (~ and relative-to-this-file both work), model URL, timings
  scripts/                    setup_pi.sh, install_services.sh, bench_llm.sh, test_display.py, test_button.py, test_mic.sh
  systemd/                    llama-server.service, lifegpt.service: templates, filled in by install_services.sh
  tests/                      unittest suite (state machine, recorder, search); fakes in helpers.py
data/
  build_field_archive.py      rebuilds field_archive.db from WorldEndArchive V2 parquet (English only)
  search.py                   standalone CLI search. Must stay identical to software/lifegpt/search.py except the HERE line (a test checks)
  eval_search.py              scores search on 160 spoken-style questions (top-1 / top-3), 100 of them worded without the title's words. Run before and after any ranking or embedding change
  fetch_data.sh               downloads field_archive.db, embeddings.f16.npy and embed_model/ from the `data-v2` GitHub release (needs `gh`, logged in)
  embed_model/                query-embedding model, NOT in git (64 MB). `fetch_data.sh` puts it here.
  DATASET_CARD.md             Hugging Face dataset card for the fork (CC BY-SA 4.0 + ODbL)
  SOURCES.md                  extra data to add (Tier 1 = index it, Tier 2 = Kiwix browse)
  field_archive.db            NOT in git (289 MB). `fetch_data.sh` puts it here.
  embeddings.f16.npy          NOT in git (68 MB). Row i = chunk i+1 of that exact db, so the two travel together in one release.
```

## Hardware (what's owned)

| Part | Exact item | Key facts |
|---|---|---|
| Computer | Raspberry Pi 4 Model B 4GB (CanaKit starter kit) | 85 × 56 PCB, M2.5 holes in a 58 × 49 pattern |
| Fan | CanaKit 30 mm fan, measured 29.8 × 29.8 | **not fitted in case v1** (`canakit_fan.fitted: false`). If turned on, snap-in holder: 4 clips 12.4 w × 3.2 t, corner holes R2.6, centred over the SoC; red → pin 4 (5 V), black → pin 6 |
| Screen | Waveshare 2inch LCD Module, ST7789V, 240×320 IPS, SPI | PCB 58.3 × 35.6 × 1.4, glass 44.0 wide, right-aligned 4.8 from the right edge, 2.9 above the PCB (4.3 from the board's bottom); corner screw heads ~1.4 above the PCB front (Joseph's 2.8 read as from the board's bottom, #1); hex standoffs 2.8 across flats, 5.3 long (9.6 overall − 4.3) |
| Button | DIYables Button Module (red, from a 5-pack) | board 19.8 × ~12 × 1.4 under a 11.9 square switch (top 4.8 above the PCB bottom), 3.7 stem to 8.8; cap = round head ~13 on a 5.4 × 5.4 square boss; **PCB bottom → cap base 6.9** (critical); 13.9 total; header pins lie 6.0 above the PCB bottom, on the switch side |
| Mic | Kinobo Mini USB Microphone | USB audio class, plug and play, lower USB 2.0 port |
| 3D printer | Bambu Lab P1S | 256 × 256 bed, sliced in Bambu Studio. `make_plate.py` lays all parts out for it |
| Cables | Dupont jumpers, USB-C PSU (CanaKit) | owned. The plug's grip is not measured (#30) |
| Fasteners | the screen's own 4 screws + 4 hex standoffs | **nothing else**: no heat-set inserts, no other screws (Joseph, 2026-12-04) |

Not yet bought: USB 3 SSD (256 GB), Geekworm X728 UPS HAT + 2× branded 18650 (battery is **case v2**), PETG/ASA filament. Do not add inserts or screws to the shopping list: the case is print-only.

## Case design rules (from Joseph, non-negotiable)

- **Screen:** only the glass is flush with the lid's outer face (printed face-down on the bed). The PCB, flex strip and screw heads sit in a stepped pocket behind it. The window is 44.0 wide, offset 4.8 from the PCB's right edge, not centred.
- **No fasteners (Joseph, 2026-12-04):** the case clicks together from printed parts only. Joseph has no heat-set inserts and no screws besides the four that came on the screen. Never design in an insert, a screw, a nut or glue. Current implementation: the lid has four tongues on its end walls that click under a lip in the shell (coin slot at the SD end to open); the Pi sits on four pegs and four lid fins keep it there.
- **Screen mount:** a frame for the screen (`screen_retainer`) with a hex socket in each corner (3.0 across flats = 2.8 + clearance, 3.0 deep, blind) that the four hex standoffs push into, so they can't spin; the screen's own four screws hold the standoffs to its PCB. The frame fixes to the lid with printed features only: two spring arms on each long side whose nubs click into windows in two latch walls on the lid. Squeeze the nubs to release.
- **Button:** on a side wall, push-to-talk style like a walkie-talkie (Joseph, 2026-12-04), not on the top face. Only the cap sticks out. Joseph's rule: hole 5.4 × 5.4 square so the cap snaps onto the switch stem, PCB bottom 6.9 behind the wall's outer face so the cap base is flush with the face. **The built version differs in two places, not yet confirmed by Joseph (#28):** the hole is an 8.4 round-bottomed slot (the 5.4 square is the cap's boss and stays outside; the ~7 round plunger collar is what passes the wall), and the cap base is 3.1 behind the outer face in a 14.5 round recess (flush would put the Dupont plug inside the wall), so the cap stands 3.9 proud. Current implementation: back wall (GPIO side) at x = 103, between the Ethernet jack and the end wall. The slot is open at the shell wall's top edge and the lid closes it; the PCB drops in between two ribs that hold the switch body, onto a seat, with a post behind it; a lid rib holds it down. `case_v1.button_mount` (`wall`, `along`, `flip`, `recess`) moves it.
- **Pi:** standard Pi 4 port cutouts (official mechanical drawing). Tray pocket 93.7 × 62.7. One integrated bottom shell (no separate base plate) unless Joseph asks otherwise.
- **USB-C power must be usable from outside (Joseph, 2026-12-04);** the other I/O can stay as it is. The socket is 4.55 behind the wall's outer face, so the opening has to pass the plug's grip, not just its tip: 13.95 × 8.1 = the largest grip the USB-C spec allows (12.35 × 6.5) + 0.8 per side. Any opening for a plug gets sized this way. The micro-HDMI opening (11 × 8) and the microSD slot (behind the end wall) are not usable with the case closed (#36).
- **Fan:** none in v1 (Joseph, 2026-12-04). The lid has a round-hole vent grille over the SoC and nothing else there. `canakit_fan.fitted: true` in the YAML brings back the holder: a copy of the CanaKit lid's snap-in mount, centred over the SoC.

## Current state

- **Data:** done. Field Archive = English-only, survival-weighted fork of WorldEndArchive V2: 31,998 entries, 88,509 chunks (~150 words, heading-aware), FTS5 with porter stemming, 35,390 emergency places with lat/lon. Keyword search 4–90 ms. The `keywords` column is empty in every entry, and passages are markdown (`###` headings in 69% of chunks, `- ` bullets in 57%, `**bold**` in 31%). Embeddings built 2026-12-04 (BAAI/bge-small-en-v1.5, 384-d, float16, ~40 min on an M4 Max with 6 threads; rebuild with `python3 data/build_field_archive.py --out data --embed-only`). The db's `meta` table names the model and the prefix put in front of each question, and search loads what it names. The db, the embeddings and the query model are assets of the private GitHub release `data-v2` (`data-v1` = the same library with all-MiniLM-L6-v2 embeddings); `bash data/fetch_data.sh` installs all three on a laptop or the Pi. A rebuilt db needs rebuilt embeddings and a new release tag. Don't run embedding jobs unless Joseph asks.
- **Software:** a working skeleton. `python -m lifegpt --sim` runs the full loop on a laptop (frames → `sim_frames/latest.png`, Enter = press/release, `t` = tap, typed question instead of the mic). Not yet run on the Pi: the ST7789 init, arecord device and whisper paths need hardware verification. On 2026-12-04 the sim ran end to end against the real DB (keyword search, a fake llama-server); real answers from a real model are still unseen.
  - State machine (`app.py`): base `state` (IDLE / TRANSCRIBING / SEARCHING / RESULT / MESSAGE) plus a `listening` flag while the button is down. Pages: `0..n-1` = source cards, `n` = the answer. A source card shows up to 3 warnings and then the whole passage, so it is several screens (`screen`; ~5 per card on the real library) and a tap pages down it before moving to the next card. Sources show first; the answer takes the screen once it is > 40 chars unless the user has tapped. A hold during streaming starts a new `turn`, hangs up on llama-server (`AnswerModel.cancel()`, so the cores are free for whisper) and the old stream stops itself. An answer whose stream breaks before `[DONE]` gets " … [answer cut off]" appended. Presses are ignored only while transcribing/searching.
  - Only the render loop (`App.tick`) talks to the display. Button callbacks change state under `App.lock` and nothing else. Keep it that way: SPI commands from two threads interleave.
  - Search ranking (`search.py`), keyword side: question words are dropped (a question with nothing else left returns no results), top 40 chunks by bm25 × the chunk's priority, entry score = best chunk + 0.3 × the next two, and the passage shown is the entry's best chunk with those under 40 words marked down. Keyword and vector lists are fused per entry by reciprocal rank, `w / (20 + rank)` with vectors weighted 1.5. `python3 data/eval_search.py` (160 questions = 60 plain + 100 HARD that describe the situation without the title's words): keyword only top-1 71, top-3 107; vector only 93 and 121; fused 96 and 122 (plain 56 / 58 of 60, HARD 40 / 64 of 100). With the first embeddings (all-MiniLM-L6-v2, equal weights) fused was 85 and 112; snowflake-arctic-embed-s was also tried (89 and 116 at equal weights). Vector weights 1.25–1.5 with a constant of 10–20 all score within 1–2 of each other, on all three models. Hybrid search on the Mac: 0.4 s to load, ~15 ms a question (3 ms of it encoding the question), 371 MB peak RSS. Not yet timed on the Pi, where the 12-layer model will take about twice as long per question as MiniLM did.
  - `brains.plain()` strips the markdown from passages before they reach the screen or the prompt.
  - Search never downloads: the query model loads from `data/embed_model` only, else keyword-only with a warning. A missing `field_archive.db` is an error in sim and a "No library" screen on the device.
  - Tests: `cd software && python3 -m unittest discover tests` (63 tests, ~4 s, laptop). They cover the state machine, the recorder (fake `arecord`), the llama-server client (a local HTTP stand-in, HTTP/1.0 and chunked) and search on a 3-entry DB. Nothing in them touches real hardware, whisper or a real llama-server.
- **CAD:** `hardware/cad/case.py` builds all parts without errors (CadQuery 2.x). Outer size ≈ 134.5 × 67.5 × 38 mm (v1, USB-C powered). No screws or inserts since 2026-12-04: snap-on lid, Pi on pegs, click-in screen frame, and a USB-C opening that takes the plug's grip. All of those numbers are `assumed` and none has been printed (#30–#35), so the coupons come first. They are checked as solids only (`hardware/cad/verify_fit.py`, prints OK): no two parts intersect, the Pi, screen and plug stand-ins clear everything, and the frame and lid only touch at their catches on the way in. `--check` prints 0 warnings since the 2026-12-04 sketch photos (`docs/images/measure_*.jpg`, transcribed in `docs/MEASUREMENTS.md`): glass 2.9 thick, standoffs 5.3, screw heads in blind reliefs. The side button mount is built from the measured board (19.8 long, 11.9 switch) but still rests on numbers scaled off the photos: board width 12, stem position, cap head 13, plunger collar 7, header pin height 6.0 (#11, #12, #27). Its cap stands 3.9 mm out of the wall (71.4 across there, #25). `--check` warns when the button, its plug or its cradle, a lid tongue, a Pi fin, a latch wall or the power plug share space with the Pi, the mic, the SSD plug, the screen or each other. No fan holder since 2026-12-04, and cooling without the fan is untested (`docs/OPEN_QUESTIONS.md` #22). The screen has not moved, so the left 52 mm of the lid holds only the vent grille (#23). Many positions are still `assumed`. See `docs/OPEN_QUESTIONS.md`. `render_preview.py` draws with VTK (installed with CadQuery); its `assembled` and `upright` views are the closed case with stand-ins for the glass and the button cap, `power_side` adds the power plug and `power_port` looks straight into the USB-C opening.

## Suggested next tasks (in order)

1. Fold Joseph's remaining measurements into `dimensions.yaml` (glass height/offsets, screw-head height below the glass, screen hole spacing, USB-C plug grip + socket overhang, button board width + switch position + header pin height, cap head / boss / plunger collar, SoC centre). Re-run `python3 hardware/cad/case.py --check`.
2. Print the coupons first: `coupon_button` (8.0/8.4/8.8 plunger slots in a strip of wall, marks on the foot = size), `coupon_button_mount` (the piece of shell that holds the button: recess, slot, ribs, seat, post), `coupon_hex` (2.9/3.0/3.1 sockets: push fit), `coupon_screen` + `screen_retainer` (glass flush, frame clicks in and comes out), `coupon_usbc` (the power plug seats with the Pi's corner on its peg), `coupon_snap_lid` + `coupon_snap_shell` (lid click). Update the YAML with whichever fits.
3. Pi bring-up in order: `setup_pi.sh` → `test_display.py` → `test_button.py` → `test_mic.sh` → `bench_llm.sh` (pick the model) → `install_services.sh ~/models/<model>.gguf`. Then the thermal check (ASSEMBLY.md step 8), which decides whether the fan stays out.
4. On the Pi: time hybrid search and check its RAM (371 MB on the Mac, against the ~0.3 GB budgeted), and run `python3 data/eval_search.py` there: the query model is quantized, so confirm the Pi scores the same as the Mac (96 / 122). If it is too slow or too big, delete `data/embeddings.f16.npy` and search falls back to keywords.
5. Software polish: battery/clock indicator, `base.en` vs `tiny.en` accuracy check, answer TTS (Piper) optional, Kiwix browse mode over the Pi's own hotspot.
6. Case v2: Geekworm X728 + 2× 18650 bay, low-battery clean shutdown.

## Commands

```bash
# CAD
pip install cadquery pyyaml
python3 hardware/cad/case.py              # all parts -> hardware/cad/out/
python3 hardware/cad/case.py --check      # dimensions report + warnings only
python3 hardware/cad/verify_fit.py        # solid check: overlaps, Pi drop-in, frame and lid click in (~20 s). Run after any case change
python3 hardware/cad/make_plate.py        # one .3mf with every part on a 256 x 256 plate (after case.py)
python3 hardware/cad/render_preview.py    # PNG previews
python3 hardware/viewer/make_data.py      # case-data.js for the viewer page (after case.py), then open hardware/viewer/lifegpt-case-viewer.html

# Software on a laptop
pip install pillow numpy pyyaml requests fastembed
bash data/fetch_data.sh                      # once per machine: library + embeddings + query model (421 MB)
cd software && python3 -m lifegpt --sim      # needs data/field_archive.db
cd software && python3 -m unittest discover tests

# Data
python3 data/search.py "how do I purify creek water"        # needs data/field_archive.db
python3 data/eval_search.py -v                              # search quality on 160 questions, lists the misses
python3 data/eval_search.py --keyword-only                  # same, vectors off
python3 data/search.py --near 49.28,-123.12 --cat hospital
python3 data/search.py --fetch-model                        # query model only, from Hugging Face (fetch_data.sh already includes it)
```

## Style

Code: plain Python, no frameworks beyond what's listed, type-light, comments only where a number or choice isn't obvious. On-screen UI: black background, ≥16 px text, amber for warnings, one blue accent. Docs: short, numbers first, no marketing tone.
