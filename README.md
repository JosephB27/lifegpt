# lifegpt

An offline survival assistant on a Raspberry Pi 4. Hold the button, ask out loud, and the matching manual passages appear on a 2" screen in ~3 s, with a short cited answer from a local LLM underneath. No internet.

![UI frames](docs/images/ui_frames.png)

| Part | Item |
|---|---|
| Computer | Raspberry Pi 4 Model B 4GB (CanaKit kit; its 30 mm fan is left out of case v1) |
| Screen | Waveshare 2inch LCD Module (ST7789V, 240×320 IPS, SPI) |
| Button | DIYables Button Module (one of a 5-pack) |
| Mic | Kinobo Mini USB Microphone |
| Library | Field Archive: 32k entries, 88.5k passages, 35k emergency places (English fork of WorldEndArchive V2) |

## Quick start

**Laptop (no hardware):**
```bash
pip install pillow numpy pyyaml requests fastembed
bash data/fetch_data.sh              # library + embeddings + query model, 421 MB (needs gh, logged in)
cd software
python3 -m lifegpt --sim             # frames -> software/sim_frames/latest.png
python3 -m unittest discover tests   # 63 tests, ~4 s, no hardware or library file needed
```
In the sim, Enter = press, Enter again = release (then type the question), `t` + Enter = tap. Without a `llama-server` on port 8080 you get sources only.

**Pi** (any user name, any folder):
```bash
git clone https://github.com/JosephB27/lifegpt.git && cd lifegpt
gh auth login                                     # once, so setup can download the library
bash software/scripts/setup_pi.sh                 # 30-60 min, the only step that needs internet
.venv/bin/python software/scripts/test_display.py
.venv/bin/python software/scripts/test_button.py
bash software/scripts/test_mic.sh
bash software/scripts/bench_llm.sh                # pick a model from ~/models
bash software/scripts/install_services.sh ~/models/<model>.gguf   # starts on boot from here on
```

## Using it

| Button | Does |
|---|---|
| Hold, speak, release | Asks. Sources show first, the answer takes over the screen once it starts arriving. |
| Tap | Next page: source 1 → 2 → 3 → answer → source 1. A source or answer longer than the screen pages down first (footer says `tap = more`). |
| Hold while an answer is still being written | Drops that answer and asks the new question. |
| Any press after 2 min idle | Wakes the screen. A tap that woke it does nothing else. |

**Case:**
```bash
pip install cadquery pyyaml
python3 hardware/cad/case.py           # STL + STEP in hardware/cad/out/
```
No screws, inserts or glue: the lid clicks onto the shell, the Pi sits on pegs and the screen frame clicks into the lid. Print the coupons first (`hardware/ASSEMBLY.md`).

## Docs

- `CLAUDE.md`: project brief for AI coding sessions (start here)
- `docs/BUILD_SPEC.md`: full spec and reasoning
- `docs/MEASUREMENTS.md` / `hardware/dimensions.yaml`: every measured number
- `docs/OPEN_QUESTIONS.md`: what's still unknown
- `hardware/WIRING.md`, `hardware/ASSEMBLY.md`, `hardware/cad/README.md`
- `data/SOURCES.md`, `data/DATASET_CARD.md`

Content licenses: Field Archive entries CC BY-SA 4.0 (Wikipedia/Wikibooks via WorldEndArchive V2) and public domain (US Army manuals). Places ODbL 1.0 (© OpenStreetMap contributors).
