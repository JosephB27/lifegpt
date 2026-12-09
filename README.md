# lifegpt

An offline survival assistant on a Raspberry Pi 4. Hold the lever, ask out loud, and the matching passages from a survival library on the device appear on a 2" screen in a few seconds, with a short cited answer from a small local model after them. No internet, ever, at runtime.

![The device](docs/images/device.jpg)

![Every screen](docs/images/ui_screens.png)

The screens above are drawn by the app's own code with a real library result (`python3 software/scripts/make_ui_sheet.py`); the answer text is a sample.

| Part | Item |
|---|---|
| Computer | Raspberry Pi 4 Model B 4GB |
| Screen | Waveshare 2inch LCD Module (ST7789V, 240×320 IPS, SPI) |
| Button | DIYables Button Module, pressed by a printed lever on the side |
| Mic | Kinobo Mini USB Microphone |
| Case | 3D printed, clicks together: no screws, inserts or glue |
| Library | Field Archive: 32k entries, 88.5k passages, 35k emergency places (English fork of WorldEndArchive V2), 289 MB |
| Speech to text | whisper.cpp, `tiny.en` |
| Answer model | a ~1B model on llama.cpp (so far: Llama 3.2 1B, Q4) |

Measured on the Pi 4 (7 Dec 2026): search 0.3 s a question, 344 MB. The model reads the sources for about 30 s, then writes at 2.85 tokens a second. That is why the sources come first.

## Quick start

**Laptop (no hardware):**
```bash
pip install pillow numpy pyyaml requests fastembed
bash data/fetch_data.sh              # library + embeddings + query model, 421 MB (needs gh, logged in)
cd software
python3 -m lifegpt --sim             # frames -> software/sim_frames/latest.png
python3 -m unittest discover tests   # 76 tests, ~5 s, no hardware or library file needed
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

| Lever | Does |
|---|---|
| Hold, speak, release | Asks. The words appear as you talk. Sources show first, the answer takes over the screen once it starts arriving. |
| Tap | Next page: source 1 → 2 → 3 → answer → home. A source or answer longer than the screen pages down first (footer says `tap → more`). |
| Tap while it is transcribing or searching | Cancels, back to home. |
| 2 taps | Home, from anywhere. |
| 3 taps | History: past questions, newest first. Tap = older, hold = open it. |
| Hold while an answer is still being written | Drops that answer and asks the new question. |
| "… in Spanish / French / German" | A 44-sentence phrasebook answers at once. Anything else goes to the model, with a warning on screen that it may be wrong. |
| Any press after 2 min idle | Wakes the screen. |

**Case** (v1.1: slim body, side lever, three-colour lid):
```bash
pip install cadquery pyyaml
python3 hardware/cad/case_v11.py          # STL in hardware/cad/out/
```
Ready to print: `hardware/cad/out/print/lifegpt_case.3mf` (Bambu Studio project, three plates). What changed from v1 and why: `docs/CASE_V1_1_CHANGES.md`. The first case is still in `hardware/cad/case.py`.

## Docs

- `CLAUDE.md`: project brief for AI coding sessions (start here)
- `docs/BUILD_SPEC.md`: full spec and reasoning
- `docs/MEASUREMENTS.md` / `hardware/dimensions.yaml`: every measured number
- `docs/OPEN_QUESTIONS.md`: what's still unknown
- `docs/JOURNAL.md`: the build told in order, four days, mistakes included
- `video/README.md`: the video about it, edited as code
- `hardware/WIRING.md`, `hardware/ASSEMBLY.md`, `hardware/cad/README.md`
- `data/SOURCES.md`, `data/DATASET_CARD.md`

Content licenses: Field Archive entries CC BY-SA 4.0 (Wikipedia/Wikibooks via WorldEndArchive V2) and public domain (US Army manuals). Places ODbL 1.0 (© OpenStreetMap contributors).
