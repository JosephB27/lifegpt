# lifegpt: Build Spec v1.0

> Narrative spec. For CAD numbers, `hardware/dimensions.yaml` wins over anything in this file.

**An offline survival assistant you can hold.** You press a button and ask a question out loud. A few seconds later the device shows the matching passages from a survival library stored on it, and a short written answer follows. It needs no internet and runs on battery.

Hardware: Raspberry Pi 4 Model B, 4 GB · Updated Nov 30, 2026

| | |
|---|---|
| Sources on screen | **~3 s** after you release the button |
| Written answer | **~30–60 s** (0.5B–1B model, ~90 words, est.) |
| RAM in use | **~1.9 / 4 GB** with everything loaded |
| Battery, active use | **~3 h** on 2× 18650 (est.), longer idle |
| Screen | **Waveshare 2.0" IPS, 320×240** (landscape) |
| Controls | **1 button**: hold to talk, tap for next |
| Library | **Field Archive**: 32k entries / 88.5k passages / 35k emergency places |

---

## 1. Will it work?

**Yes, with one design call.** The Pi 4 can handle every piece of this: speech-to-text, search, a small language model, a small screen and battery power. The catch is speed. Published Pi 4 benchmarks put a 1B model at roughly 2–4 tokens per second, which makes the AI the slow part. Search is fast (4–90 ms in testing on the Field Archive).

**The design call: show sources first, the AI second.** When you release the button, the device transcribes your question and runs the search, which takes about 3 seconds. It then shows the top 3 passages right away (e.g. *External Bleeding (First Aid) > What it is*, with its safety warnings). While you read those, the model writes a short summary underneath. That covers the wait, and it covers the bigger risk too: small models make things up. For water, wounds or medication you want the real text on screen, with the AI only rephrasing it.

---

## 2. How a question flows

1. **Hold the button (0 s).** A GPIO interrupt starts recording 16 kHz mono from the Kinobo USB mic, and the screen shows a live waveform.
2. **Release → transcribe (~2.5 s).** whisper.cpp `tiny.en` turns a ~5 s clip into text. Seeding it with a domain word list ("tourniquet", "potable", "giardia") improves accuracy.
3. **Search (~0.1 s).** Hybrid search over `field_archive.db`: keyword (SQLite FTS5) plus meaning (vectors, once you add them), merged, with a small boost for survival and first-aid entries. The top 3 passages are kept, one per article.
4. **Show sources (~3 s total).** Titles, sections and warnings appear on screen. A quick tap of the button flips through them full-screen (or scrolls a long answer). Holding it asks a new question.
5. **Write the answer (~25–55 s).** llama.cpp reads the passages (~400 tokens) and streams 3–5 bullets (~90 tokens) with [1][2] citations. If the passages don't cover the question, it says "Not in the library" instead of guessing.
6. **Optional: read it aloud.** Add Piper TTS and a small speaker later.

---

## 3. Hardware

### Purchased: Nov 30, 2026 (Amazon.ca, delivering to Vancouver)

| Part | Item | Sold by | Price (CAD) | Arrives | Returnable until |
|---|---|---|---|---|---|
| Screen | **Waveshare 2inch LCD Module**, IPS 240×320, ST7789V, SPI (size: "2inch LCD Module") | waveshare (ships from Amazon) | $22.99 | Fri Dec 4 | Jan 31, 2027 |
| Mic | **Kinobo Mini USB Microphone** (size: "Mini Mic") | HaiPinBuy (ships from Amazon) | $9.59 | Fri Dec 4 | Jan 31, 2027 |
| Buttons | **DIYables Button Module, 5-pack**, tactile switches with built-in pull-down | DIYables (ships from Amazon) | $17.55 ($3.51 each) | Thu Dec 3 | not shown |
| | | | **$50.13** before tax | | |

![Parts purchased: Waveshare 2inch LCD Module, Kinobo Mini USB Microphone, DIYables Button Module 5-pack](images/parts_overview.jpg)

*Left to right: Waveshare 2inch LCD Module (with its PH2.0 cable), Kinobo Mini USB Microphone, DIYables Button Module 5-pack. Product photos from the Amazon.ca listings.*

All three work with the Pi 4 and need no soldering. Details below.

#### Waveshare 2inch LCD Module

![Waveshare 2inch LCD Module, front, back and included cable](images/screen_waveshare_2inch.jpg)

*Front (top), included PH2.0 8-pin to Dupont cable (bottom left), and back with the pin labels VCC, GND, DIN, CLK, CS, DC, RST, BL (bottom right).*

| Spec | Value |
|---|---|
| Panel | 2.0" IPS, 240×320 native portrait (run it as 320×240 landscape in software), 262K colors (demos use RGB565) |
| Controller | ST7789V (Waveshare's product page lists ST7789VW) |
| Interface | 4-wire SPI, write-only: DIN (MOSI), CLK, CS, DC, RST, BL |
| Power | VCC 3.3 V or 5 V. **Use 3.3 V on the Pi** so logic levels match. Backlight ~60 mA (3 white LEDs). |
| Active area | 30.60 × 40.80 mm |
| Module size | 58.0 × 35.0 mm (measured: 58.3 × 35.6) |
| Pixel pitch | 0.1275 mm |
| Connector | PH2.0 8-pin, **20 cm PH2.0-to-Dupont cable included** (plugs straight onto the Pi header) |
| Mounting | Four corner holes with standoffs. Measure the hole spacing with calipers before CAD. |
| Panel temp range | −10 to 60 °C operating (panel spec sheet). Don't leave it on a summer dashboard. |
| Software | Waveshare's Python demo (spidev + gpiozero/lgpio), or `luma.lcd`'s ST7789 driver. On current Pi OS skip the BCM2835/WiringPi C libraries and use the Python path. |

**What fits on it:** at 320×240 with ~16 px text, about 25 characters × 12 lines. That's enough for source titles, warnings and a scrolling answer, but it's small. Expect to hold it closer than a phone, and use bold, high-contrast type (white on black, 16–18 px minimum).

#### Kinobo Mini USB Microphone

![Kinobo Mini USB Microphone](images/mic_kinobo_mini_usb.jpg)

*Kinobo "Mini Mic". The rounded black cap holds the mic capsule, and the slots on its face are the sound holes.*

| Spec | Value |
|---|---|
| Connection | USB 2.0, USB Audio Class: driverless, plug and play |
| Pi support | Sold specifically as Raspberry Pi compatible (listed as tested on Pi 4 / 3 B+ / Zero W by resellers) |
| Pickup | Omnidirectional, noise-cancelling |
| Size | Thumbnail-sized dongle, sticks out ~1–1.5 cm from the port |
| Sensitivity / range | Not published by Kinobo. Generic dongles of this design list about −47 dBV/Pa ±4 dB, 100 Hz–16 kHz, which is fine for speech (whisper uses 16 kHz). |
| Placement | Keep it away from the cooling fan (the manufacturer's own tip) |

**Set up and test**

```bash
arecord -l                                    # find its card number (usually card 1)
arecord -D plughw:1,0 -f S16_LE -r 16000 -c 1 -d 5 test.wav && aplay test.wav
alsamixer -c 1                                 # F4 → raise Capture gain if it's quiet
```

Record through `plughw` so ALSA resamples to 16 kHz mono for whisper. Use a black USB 2.0 port, and keep the blue USB 3.0 ports for the SSD. In the case, sit that USB port right behind the mic grille with a bit of foam, or use a short right-angle USB extension.

#### DIYables Button Module (5-pack)

![DIYables Button Module 5-pack](images/buttons_diyables_5pack.jpg)

*The 5-pack: yellow, red, blue, green, black. Each one is a tactile switch with a large cap on a small blue PCB with a 3-pin right-angle header.*

| Spec | Value |
|---|---|
| In the pack | 5 modules: yellow, red, blue, green, black |
| Each module | Momentary tactile switch with a large round cap on a small blue PCB |
| Pins | 3-pin 2.54 mm male header: **VCC · OUT · GND** (order is printed on the board, check yours) |
| Pull resistor | Built-in **pull-down**. OUT is LOW when released and HIGH when pressed. |
| Voltage | 3.3–5 V rated, but on the Pi **power VCC from 3.3 V only**. 5 V on VCC puts 5 V on a GPIO pin and can kill the Pi. |
| LED | None. "Listening / thinking" status shows on the screen instead (waveform, then spinner). |

**How to use the 5-pack:** one button (red), four spares.

- **Hold** (longer than ~0.4 s): record while held, release to ask
- **Tap** (shorter than ~0.4 s): flip to the next source, or scroll a long answer
- Spares cover breakage, or a second button later if you want one

```python
import time
from gpiozero import Button

TAP = 0.4  # seconds; shorter = tap, longer = talk
btn = Button(17, pull_up=None, active_state=True, bounce_time=0.03)   # module has its own pull-down
t0 = 0.0

def pressed():
    global t0
    t0 = time.monotonic()
    start_recording()            # always start; throw it away if it turns out to be a tap

def released():
    if time.monotonic() - t0 < TAP:
        cancel_recording()
        next_page()
    else:
        stop_and_ask()

btn.when_pressed = pressed
btn.when_released = released
```

**In the case:** mount the PCB from behind on two printed pegs or M2 screws, with the cap poking through a round hole ~1 mm bigger than the cap. If the wall is thicker than the cap is tall, print a short plunger that sits on the cap. Measure the cap diameter and PCB holes with calipers.

### Measured (Joseph, Dec 3, 2026)

**Waveshare 2inch LCD Module**

| What | Measured | Notes |
|---|---|---|
| PCB thickness (board only) | **1.4 mm** | From the side view |
| Board → top of corner screw heads | **2.8 mm** | Screws in all 4 corners. Read as from the board's bottom face (heads 1.4 above the front), because the heads sit well below the 2.9 glass in the side photo. To confirm. |
| PCB length × width | **58.3 × 35.6 mm** | From the Dec 3 sketch (`docs/images/measure_screen_front.jpg`) |
| Board bottom → glass top | **4.3 mm** | So the glass stands 2.9 above the board |
| Overall height, glass top → standoff ends | **9.6 mm** | So the standoffs are 5.3 long |
| Glass width | **44.0 mm** | The drawing says 47.8 mm, but that includes the circuit/flex strip next to the glass. The glass itself is 44.0 mm. |
| Glass position (horizontal) | Right-aligned, **starts 4.8 mm from the board's right edge** | So the glass isn't centred on the board. The extra width on the left is the pin-label/circuit strip. |
| Glass height | About the full board height, offset | Exact height and top/bottom offsets: confirm from the drawing |
| Hex standoffs/nuts | **2.8 mm across flats**, regular hexagon | Across corners = 2.8 / cos 30° ≈ **3.23 mm** |
| Screws | Already owned | Thread size and length still to confirm |

**Case design rules for the screen (from Joseph's notes)**

1. **Only the glass is flush.** The 44.0 mm glass sits flush with the case face, which is the print-bed side when the lid is printed face-down. The PCB, the circuit strip and the corner screw heads all sit in a deeper stepped pocket behind it, so nothing but glass shows at the surface.
2. **Pocket depth stack (front to back):** glass face at 0 → board front at 2.9, with the screw heads 1.4 above it (1.5 below the face) → PCB 1.4 mm → standoffs, parts and PH2.0 socket on the back, to 9.6. Add ~0.2–0.3 mm on every depth for print tolerance.
3. **Window opening:** 44.0 mm wide, aligned 4.8 mm in from the board's right edge, not centred on the board. The board pocket gets ~0.3 mm clearance per side.
4. **Hex captures for mounting:** four hexagonal pockets, one under each corner hole, that hold the 2.8 mm hex standoffs/nuts so they can't spin. The screen then screws straight down into them. Print size: **~3.0 mm across flats** (2.8 + 0.2 FDM clearance). Built (2026-12-04): blind sockets 3.0 deep in the corners of a separate screen frame, which clicks into the lid with four printed nubs. No other screws. Flat sides of the hexes all line up with the board edges.
5. Print the lid face-down so the glass-flush surface comes off the bed perfectly flat.

**Still needed for the screen pocket:** glass height and its top/bottom offsets, mounting-hole centre spacing (both directions), screw-head height below the glass, screw thread/length, and the height of the PH2.0 socket.

**DIYables Button Module (Talk button)**

| What | Measured | Notes |
|---|---|---|
| Cap footprint | **5.4 × 5.4 mm**, roughly square | The photos show this is the square boss under the cap's round head (~13 mm across). The boss snaps onto the stem |
| Panel hole | **5.4 mm square opening** (Joseph's note) | Not what is built: see rule 2 |
| PCB bottom → base of the cap (cap fully pressed on) | **6.9 mm** | **The critical number** for setting the board's depth |
| PCB bottom → top of the cap | 13.9 mm | For reference only (cap stands ~7.0 mm above its base) |
| Board | **19.8 × 1.4 mm**, 25.9 with the header pins | Dec 3 sketch (`docs/images/measure_button_cap_off.jpg`). Width ~12 from the photo |
| Switch body | **11.9 mm** square, top **4.8** above the PCB bottom | Covers the board from edge to edge |
| Stem | **3.7 mm** square, top **8.8** above the PCB bottom | |
| Header pins | lie ~**6.0** above the PCB bottom, on the switch side | The sketch reads "6." |

**Case design rules for the button (from Joseph's notes, with what the photos changed)**

1. **Only the cap sticks out.** The PCB, the black switch body and the header pins all sit behind the case wall. The only thing visible on the outside is the cap.
2. **Hole:** Joseph's note says 5.4 × 5.4 mm square. Built: an 8.4 mm round-bottomed slot for the round plunger collar (~7 mm), hidden under the cap's head. The 5.4 boss sits 6.9–8.9 above the board's back and never enters the wall. Test-print `coupon_button` (8.0 / 8.4 / 8.8). A pressed button must never bind on the hole edge.
3. **Depth:** set from the 6.9 mm measurement. Joseph's note puts the cap's base at the outer face. Built: the base is 3.1 mm behind the face, at the floor of a 14.5 mm round recess, because a Dupont plug on the header reaches the same height as the cap base and would otherwise lie inside the wall. The cap stands 3.9 mm proud. The recess floor is 0.5 mm below the cap base so a pressed cap doesn't bottom out before the switch clicks (travel ~0.4, confirm by feel).
4. **Mounting:** the PCB is held from behind by a printed post (it has no holes), and by two ribs beside the switch body, so it can't push back when pressed. 19 mm is left past the header pins for the Dupont plug.
5. **Which wall (2026-12-04):** a side wall, like a walkie-talkie's talk button, not the top face. Rules 1–4 apply to that wall.

**Raspberry Pi 4 + CanaKit fan**

| What | Measured / source | Notes |
|---|---|---|
| Board | Standard Raspberry Pi 4 Model B: 85 × 56 mm, 3.0 mm corner radius | Official mechanical drawing (Raspberry Pi PIP, CC BY-SA 4.0) |
| Mounting holes | 4 × Ø2.7 mm (M2.5), **58 × 49 mm** pattern, centres 3.5 mm in from the edges | Hole centres from the board's lower-left corner (GPIO along the top): (3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5) |
| Base / tray footprint | **93.7 × 62.7 mm** | Joseph's number. The case bottom gets a pocket this size, with the Pi on standoffs inside it. |
| Port cutouts | From the official drawing / STEP | USB-C power and 2× micro-HDMI on one long edge; 2× USB 2, 2× USB 3 and Ethernet on the short edge; audio jack. Only open the ones we use (USB-C power, USB for SSD/mic, optionally one micro-HDMI for setup). The USB-C opening must pass the plug's grip, not only its tip: 13.95 × 8.1 (spec-max grip 12.35 × 6.5 + 0.8 per side). |
| CanaKit fan | **29.8 × 29.8 mm** (sold as 30 × 30 mm, snap-in, screwless) | Wires go to GPIO pin 4 (5 V, red) and pin 6 (GND, black). Pin 1 (3.3 V) runs it quieter, but pin 1 already powers the screen, so keep it on 5 V. |

**Fan holder design (copying the CanaKit lid's snap-in mount)**

> 2026-12-04: case v1 is modelled without the fan (`canakit_fan.fitted: false` in `hardware/dimensions.yaml`). The lid keeps the round-hole grille over the SoC as a vent. Setting it to `true` brings back the holder described here.

1. **Border frame** around the full 29.8 mm fan, with ~0.2 mm clearance per side (31.0 mm inner opening is a good start; measure your fan's corner posts).
2. **Four snap clips,** one centred on each side of the frame: **12.4 mm wide × 3.2 mm thick**, with a small hinge/hook lip on the inside that catches the fan's edge. Print the lid so the clips stand vertically (layer lines along their length) or they'll snap off.
3. **Four corner holes, ~2.6 mm radius (Ø5.2 mm),** that the fan's corner posts drop into.
4. **Position:** centred over the SoC (the main processor, BCM2711, under the kit's heatsink). I'll take the exact centre from the official drawing and you can confirm it on the board.
5. Airflow: fan blowing down onto the heatsink, intake grille directly above it in the shell, exhaust vents on the side walls away from the mic.

CanaKit doesn't publish CAD for its case, so the clip geometry above is built from your measurements. The closest community models to borrow from:

- **Pi 4 Cana Kit Simple Fan Mount** (Thingiverse 4966138), a simple clip mount for the CanaKit 30 mm fan
- **Creality Pi 4 CanaKit 30 × 30 fan** (Thingiverse 4781242)
- **Raspberry Pi 4B Clip-on Fan Mount 30x30** (Thingiverse 4917132 / Printables 213400), with STEP files, CC BY
- **Raspberry Pi 4 case, including STEP file** (Printables 153592), a full Pi 4 case with port cutouts in STEP, handy as the base reference
- Official **Raspberry Pi 4 mechanical drawing** (PDF) for every hole and port position

**Approach:** one integrated bottom shell instead of a separate base plate. It has a 93.7 × 62.7 mm tray pocket, four standoffs on the 58 × 49 pattern, each with a printed peg through the board's hole (no inserts or screws: Joseph has none), port cutouts from the official drawing, and the fan holder in the lid directly over the SoC. That's one fewer part to print and line up. Easy to split out into a base plate later if you'd rather reuse the CanaKit base.

**Still needed for the Pi:** Pi height with heatsink and fan fitted (PCB bottom to the top of the fan), the fan's thickness, and how far the fan wires need to reach. A photo of the Pi in the CanaKit holder would also help (it didn't come through yet).


### Measure these next

Use calipers if you can, in millimetres to 0.1 mm. Measure the real parts, not the listings, since cheap modules vary. A photo of each part next to a ruler also helps me check the case layout.

**Waveshare 2inch LCD Module**

| What | Why | Listing says | Yours |
|---|---|---|---|
| PCB length × width | Screen pocket in the lid | 58.0 × 35.0 | 58.3 × 35.6 |
| Total thickness: glass front to tallest part on the back (the PH2.0 socket) | Pocket depth | — | PCB 1.4; board bottom → glass top 4.3; overall 9.6; board → screw-head top 2.8 |
| Glass/panel outline (the glass, not the PCB) | Window recess | — | 44.0 wide, right-aligned 4.8 from right edge (height TBD) |
| Visible active area (lit pixels only) | Window opening | 40.8 × 30.6 | |
| Active area offset from the PCB edges (left, right, top, bottom) | Centring the window. The screen isn't centred on the PCB, because the pin-label strip sits on one side | — | |
| Mounting hole spacing (centre to centre, both directions) and hole diameter | Hex socket positions in the screen frame | — | |
| Standoff height (if fitted) | Stack height | — | 5.3 (9.6 − 4.3) |
| PH2.0 socket position and which edge the cable exits | Cable routing | — | |

**Kinobo Mini USB Microphone**

| What | Why | Yours |
|---|---|---|
| How far it sticks out from the Pi's USB port face | Distance from the port to the mic grille | |
| Black cap width × height × depth | Clearance in the wall | |
| Which side the sound holes face when plugged in (up / down) | Grille placement | |

**DIYables Button Module** (measure one)

| What | Why | Yours |
|---|---|---|
| Cap diameter, and cap height above the black switch body | Panel hole size and plunger length | Cap boss 5.4 × 5.4 (square) under a round head ~13; switch body top 4.8, stem top 8.8 above the PCB bottom |
| Total height from the PCB bottom to the cap top (pressed and unpressed) | Wall thickness / plunger travel | 13.9 total; PCB bottom → cap base 6.9 |
| PCB length × width × thickness | Mounting pocket | 19.8 × (~12, to measure) × 1.4 |
| Mounting hole diameter and spacing (if it has holes) | Pegs or M2 screws | no holes |
| Header pin direction and how far they stick out past the PCB | Clearance for Dupont plugs (add ~14 mm for the plug housing) | bent 90°, along the board, 6.1 past its end, ~6.0 above the PCB bottom |
| Pin order printed on the board (VCC / OUT / GND) | Wiring check | |

**Raspberry Pi 4 (as it'll sit in the case)**

| What | Why | Yours |
|---|---|---|
| Height with the kit's heatsink/fan fitted (PCB bottom to fan top) | Lid clearance | |
| Fan size and screw spacing, if the fan is separate | Vent and mount | CanaKit 29.8 × 29.8 snap-in; clips 12.4 × 3.2; corner holes R2.6 |
| Which kit case/fan you have (model or photo) | So I can design around it | CanaKit Pi 4 case + CanaKit fan; tray 93.7 × 62.7 |

Once you send these back, I'll start the case CAD layout and the first software pieces: the screen driver test, button handler, mic recording and search wired together.

### Still to buy

Prices are rough USD ranges, not quotes.

| Part | Pick | Why | Approx. | |
|---|---|---|---|---|
| Computer | Raspberry Pi 4 Model B, 4 GB | Already owned. Enough RAM for a 0.5B–1B model plus speech and search. | — | have |
| Cables | Dupont jumpers, USB-C power | Already owned. | — | have |
| Cooling | Fan + heatsink (from the kit, or a low-profile fan heatsink) | LLM inference pins all 4 cores. Without a fan the Pi is expected to throttle mid-answer. Case v1 leaves the fan out anyway (2026-12-04), so this gets tested on the Pi. | $0–10 | kit? |
| Storage | 256 GB USB 3 SSD, boot from it | Faster model loads than microSD, survives power loss better, room for Kiwix libraries. Use the kit's SD card for bench testing. | $30–50 | buy |
| Power | Geekworm X728 UPS HAT (or Waveshare UPS HAT) | Runs from 18650 cells, charges while plugged in, safe shutdown on low battery, battery level over I2C, and a real-time clock. | $35–55 | buy |
| Cells | 2× branded 18650 (Samsung 25R, LG HG2, Panasonic NCR18650B) | Matched, known-good cells. No-name cells are the one real fire risk in this build. | $12–20 | buy |
| Case | PETG or ASA filament, TPU bumpers. No inserts or screws: case v1 clicks together | PLA softens around 55–60 °C (hot car, warm Pi). PETG and ASA hold up. | $15–25 | buy |
| GPS | USB GPS dongle (u-blox based, works with `gpsd`) | Optional. Lets the device answer "nearest hospital" from the built-in places table. | $10–20 | optional |
| Voice out | MAX98357A I2S amp + 28–40 mm speaker | Optional, for spoken answers. | $8–12 | optional |
| Charging | USB-C PD charger + foldable USB solar panel | Optional. Check the HAT's input spec first. | $0–60 | optional |

**Rough remaining cost:** ~$90–160 without the optional parts.

---

## 4. Software stack

| Layer | Pick | Notes |
|---|---|---|
| OS | Raspberry Pi OS Lite, 64-bit | No desktop, so more RAM. 64-bit is needed for decent llama.cpp speed. Boots from SSD. |
| Language model | llama.cpp `llama-server`, GGUF Q4 | Stays loaded, streams tokens, caches the system prompt. Start with a 1B-class instruct model and keep a 0.5B as "fast mode". Choose with `llama-bench` on your board. |
| Speech to text | whisper.cpp `tiny.en` (try `base.en`) | Tiny runs ~3× faster than real time on a Pi 4. Base is more accurate and still faster than real time. |
| Library | **Field Archive** (`field_archive.db`) | See section 6. |
| Search | SQLite FTS5 + numpy vectors (`search.py`) | Keyword works out of the box. Vectors switch on when `embeddings.f16.npy` is present. |
| Embeddings | `BAAI/bge-small-en-v1.5` via fastembed (quantized ONNX) | Only needed at query time on the Pi (one short sentence, fast). You build the passage vectors on your laptop. |
| App | Python + gpiozero | State machine: `idle → listening → transcribing → searching → sources → writing → done` |
| Screen UI | Python + Pillow → Waveshare 2" over SPI (`luma.lcd` ST7789 or Waveshare's driver), 320×240 landscape | Draws frames directly: spinner, source titles, word-wrapped auto-scrolling answer. No browser, which saves ~0.5 GB of RAM. |
| Browse mode | `kiwix-serve` over the Pi's own Wi-Fi hotspot | Read big offline libraries (section 7) from a phone or laptop. |
| Hardening | systemd, read-only (overlay) root, hardware watchdog | Boots straight into the app, survives pulled power, restarts itself if something hangs. |

---

## 5. Memory budget (estimates)

```
RAM  4.0 GB  ████████████████████████████████████████

OS + app (no desktop)  ~0.4 GB  ████
LLM 1B Q4 + context    ~1.0 GB  ██████████
whisper tiny.en        ~0.2 GB  ██
embeddings + search    ~0.3 GB  ███    (vectors are memory-mapped, ~68 MB)
headroom               ~2.1 GB  ░░░░░░░░░░░░░░░░░░░░░
```

The model **must** fit in RAM. A model that spills to swap drops from a few tokens per second to minutes per sentence. 3B models load, but they leave little headroom and take 2–3 minutes per answer.

---

## 6. The library: Field Archive (your fork of WorldEndArchive V2)

**Done:** an English-only, Pi-optimized build of [WorldEndArchive V2](https://huggingface.co/datasets/neooriginal/WorldEndArchive-V2), stored as one SQLite file.

| | Upstream V2 | Field Archive (core) |
|---|---|---|
| Languages | English + German | English only |
| Entries | 63,280 English | **31,998** (survival-weighted, deduped) |
| Words | ~27.6M | ~13.8M |
| Search units | whole entries (~440 words) | **88,509 chunks** (~150 words, heading-aware) |
| Index | FTS4 | **FTS5 with stemming** + priority ranking |
| Places | 35,390 | 35,390, geo-indexed (6,484 in Canada + US) |
| Size | — | 289 MB (113 MB gzipped) |

**What's kept:** almost all of survival & outdoors, water & sanitation, first aid & medicine, health & body, food & agriculture, plus engineering, chemistry, biology and earth science. Also every how-to rated importance ≥ 3, and anything rated 5 ("everyone should know"). People, culture and pop-tech are trimmed hardest. Run `--profile full` to keep all 60k English entries.

**Every passage carries** title, section, safety warnings, keywords and its source and license, so the screen can show *[1] External Bleeding (First Aid) > What it is* along with its warnings.

**Sample searches (keyword only, before vectors):**

| Question | Top hit | Time |
|---|---|---|
| stop heavy bleeding from leg wound | External Bleeding (First Aid) | 49 ms |
| build a fire in the rain | Building and Controlling a Campfire | 91 ms |
| signs of hypothermia | Cold Injuries: Deep Frostbite, … Hypothermia | 4 ms |
| how do I purify creek water | Finding and Purifying Water After Nuclear Fallout | 26 ms |
| nearest hospital to downtown Vancouver | St. Paul's Hospital, 0.7 km | <10 ms |

The creek-water result shows why vectors are worth adding. Keyword search finds water purification but not the best article for the question. Meaning-based search fixes that.

**Your step: add vectors on your laptop.**

```bash
pip install fastembed numpy
python3 build_field_archive.py --out ./out --embed-only   # resumable, writes embeddings.f16.npy (~68 MB)
```

`bash data/fetch_data.sh` (run by `setup_pi.sh`) downloads `field_archive.db`, `embeddings.f16.npy` and the query model (64 MB, `data/embed_model/`) from the repo's `data-v2` release, once, online. Search picks the vectors up automatically when all three are in `data/`. Without it, search prints a warning and stays keyword-only. It never downloads anything at runtime.

**Publishing the fork on Hugging Face (optional):**

```bash
pip install -U huggingface_hub
hf auth login
hf repo create <you>/field-archive --repo-type dataset
hf upload <you>/field-archive ./out/field_archive.db field_archive.db --repo-type dataset
hf upload <you>/field-archive ./README.md README.md --repo-type dataset
```

The included `README.md` is a ready dataset card. License: **CC BY-SA 4.0** for entries (this is required, since upstream is share-alike) and **ODbL** for places. Keep attribution to WorldEndArchive / Neo.

**One caveat:** upstream entries were rewritten by language models and then scored for faithfulness. They're a strong general layer, but for anything medical, keep primary sources (below) in the library too and show them first.

---

## 7. More data worth adding

### Tier 1: put into search (small, high value, mostly primary sources)

| Source | What it adds | Size | License |
|---|---|---|---|
| **FEMA CERT Basic Training Participant Manual (2019)** | Disaster medical ops, triage, light search & rescue, fire safety, team organization. The best single disaster doc. | 268 pp / 5.3 MB | public domain |
| **US Army FM 21-10 Field Hygiene & Sanitation (2000)** | Water treatment, waste disposal, heat/cold injury, insects, food safety in the field | PDF | public domain |
| **survivalRAG** (GitHub `bdkoeh/survivalRAG`) | ~29.8k chunks from 296 sources (field manuals, FEMA, CDC, Wikipedia medical), each with provenance | prebuilt | PD + CC |
| **waycore-knowledge** (GitHub `dmitry-grechko/waycore-knowledge`) | 88 public-domain docs: survival, navigation, first aid, plants, knots, weather, comms, NBC | prebuilt, MiniLM index | CC0 |
| **MedQuAD** (GitHub `abachaa/MedQuAD`) | 47,457 medical Q&A pairs from 12 NIH sites (diseases, drugs, tests). Some MedlinePlus answers were removed upstream. | ~35 MB | CC BY 4.0 |
| **emergency-response-instructions** (HF `nuhmanpk`) | FEMA/CDC/USGS/WHO/Red Cross guidance as checklists, before/during/after, supplies | small | CC BY 4.0 |
| **USDA Complete Guide to Home Canning** | Safe food preservation | PDF | public domain |
| **PreparedBC guides + Public Safety Canada prep guide** | Earthquake and tsunami prep for where you actually live | PDFs | check terms |
| **Hesperian, "Where There Is No Doctor"** | Medicine without a hospital | PDF | free download, check terms |
| **Classic bushcraft (public domain):** Kephart *Camping and Woodcraft* (1916–17, LOC), Beard *Shelters, Shacks and Shanties* (Gutenberg #28255), Sears *Woodcraft and Camping* (Gutenberg #34607) | Shelter building, fire, tools, campcraft | text | public domain |
| **Your own notes** | Gas/water shutoffs at your place, meds and allergies, family meet-up plan, local radio frequencies | tiny | yours |

Already inside the Field Archive (don't double-add): US Army FM 3-05.70 Survival (2002), FM 4-25.11 First Aid (2002), FM 21-76-1 Survival, Evasion and Recovery (1999).

Old military medical manuals (e.g. ST 31-91B Special Forces Medical Handbook, 1982) are on archive.org but contain outdated drug guidance. Include them only if they're clearly labeled with their date.

### Tier 2: browse mode via Kiwix (too big to index on a Pi)

| ZIM | Size (approx.) |
|---|---|
| Ham Radio Stack Exchange | ~72 MB |
| Outdoors Stack Exchange | ~136 MB |
| Cooking Stack Exchange | ~227 MB |
| Motor Vehicle Stack Exchange | ~326 MB |
| Gardening Stack Exchange | ~883 MB |
| Wikivoyage | ~1.0 GB |
| Wikipedia Medicine (maxi) | ~1.7 GB |
| MedlinePlus | ~1.8 GB |
| Home Improvement (DIY) Stack Exchange | ~1.9 GB |
| MDWiki | ~2.1 GB |
| iFixit | ~3.6 GB |
| Wikipedia top articles (maxi) | ~6.5 GB |
| Wikipedia, all, no pictures | ~48 GB |

Everything above except full Wikipedia comes to roughly 20 GB, which fits easily on the 256 GB SSD.

---

## 8. Power

| | Estimate |
|---|---|
| Answering (Pi full load + SPI screen) | ~7 W |
| Idle, model loaded | ~3 W |
| Pack: 2× 3500 mAh 18650 after losses | ~21 Wh |
| Runtime | ~3 h nonstop questions · ~7 h idle-on · much longer with screen sleep + button wake |

Wire the HAT's low-battery signal to a clean shutdown. Keep the model loaded instead of starting it per question. Measure with a USB-C power meter in Phase 5 and replace these estimates.

---

## 9. Case (3D printed)

Landscape "field brick", roughly **150 × 90 × 50 mm**. The Pi and battery HAT set most of that size; the 58 × 35 mm screen module and button PCBs fit easily on top.

**Layout**
- Screen window ~41 × 31 mm (landscape active area 40.8 × 30.6 mm) behind 1 mm clear acrylic or clear PETG, recessed 1–2 mm. Module footprint 58 × 35 mm.
- Talk button (red) on the side, push-to-talk style (changed 2026-12-04; before: on the top face, right of the screen). Mic grille on the front wall, with the Kinobo's USB port behind it.
- USB-C charge port, one USB-A, and a recessed power switch on one end
- Battery door with a captive screw (cells must be swappable, never sealed in)
- Strap or lanyard points on two corners

**Print and fit**
- PETG or ASA body, TPU corner bumpers
- Printed pegs on the Pi's **58 × 49 mm** hole pattern, snap-fit lid and screen frame (no inserts, no screws)
- Fan intake low and exhaust high, both away from the mic. Foam behind the mic grille.
- The included 20 cm screen cable is fine. Coil the slack instead of stretching it, and if the display ever glitches, lower the SPI clock or shorten the leads.
- Want splash protection? Use a hinged lid over the screen instead of sealing the case, since it needs airflow
- CAD in Onshape or Fusion from the official Pi 4 STEP file. Measure the screen module and button with calipers, since cheap parts vary by a millimetre or two
- Button modules mount from behind: a hole ~1 mm larger than the cap, two pegs or M2 screws for the PCB, and a printed plunger if the wall is thick

---

## 10. Wiring

All Dupont, no soldering. The screen takes one 3.3 V pin (1) and the button takes the other (17), so no splitter is needed.

```
Screen (Waveshare 2", included PH2.0→Dupont cable)
  VCC  → 3.3 V          pin 1
  GND  → GND            pin 6
  DIN  → GPIO10 MOSI    pin 19
  CLK  → GPIO11 SCLK    pin 23
  CS   → GPIO8  CE0     pin 24
  DC   → GPIO25         pin 22
  RST  → GPIO27         pin 13
  BL   → GPIO18         pin 12   (PWM: dim the backlight to save battery)

Talk button (DIYables, red; hold = talk, tap = next)
  VCC  → 3.3 V          pin 17
  OUT  → GPIO17         pin 11
  GND  → GND            pin 9

Mic (Kinobo)            black USB 2.0 port
SSD                     blue USB 3.0 port
GPS (optional)          other black USB 2.0 port
UPS HAT                 40-pin header, I2C on GPIO2/3 plus its own shutdown pins
```

The screen pinout above is Waveshare's default, so their demo code runs unchanged. Spare GND pins are 20, 25, 30, 34 and 39.

Enable SPI with `sudo raspi-config` → Interface Options → SPI, then reboot. **Never connect a button's VCC to 5 V** (pins 2 and 4). **Before stacking the UPS HAT,** check its pin table. It reserves a few GPIOs, so confirm 17, 18, 25 and 27 are free on your board revision. If one clashes, move that wire and change the number in code.

---

## 11. Build plan

1. **Bench test (1 evening).** Flash Pi OS Lite 64-bit, build llama.cpp, run `llama-bench` on 0.5B / 1B / 1.5B models. *Done when* you have real tokens/sec and have picked a model.
2. **Library (1 evening).** Add vectors to the Field Archive on your laptop, merge the Tier 1 docs, and ask it 30 real questions in a terminal. *Done when* the right passage is in the top 3 for at least 25 of them.
3. **Voice loop (1 evening).** Kinobo mic + whisper.cpp + the Talk button on jumper wires. *Done when* hold → release → correct text appears in ~3 s.
4. **Screen and UI (2 evenings).** Run Waveshare's demo first to prove the wiring, then Pillow frames for every state: loading animation, sources with warnings, scrolling answer. *Done when* the full loop works with Wi-Fi off.
5. **Power (1 evening).** UPS HAT, cells, low-battery shutdown, runtime measured. *Done when* it survives being unplugged mid-answer.
6. **Enclosure (a weekend+).** Print a test piece of just the screen window and button area first, then the full shell. *Done when* it closes up and stays under ~70 °C after 10 questions in a row.
7. **Harden (1 evening).** Autostart, read-only root, watchdog, Kiwix browse mode. *Done when* you can pull the battery, put it back, and it boots straight to "Hold to ask".

---

## 12. Risks

| Risk | What to do |
|---|---|
| Model invents an answer | Sources and warnings always on screen, strict prompt, "Not in the library" fallback. Never trust it alone for doses, plant ID, or anything you'd eat. |
| Answers feel slow | Sources-first UI, short answers, cached system prompt, 0.5B fast mode |
| Thermal throttling | Heatsink + vents, no fan in case v1; test inside the closed case (`vcgencmd measure_temp`). The fan holder is one YAML switch away (`canakit_fan.fitted`) |
| Storage corruption | Boot from SSD, read-only root, clean low-battery shutdown |
| Mishears you | Push-to-talk, foam on the mic, domain word list, `base.en` |
| Battery safety | Branded cells, a battery door, nothing pressing on the cells |

**Upgrade path:** a Raspberry Pi 5 8GB runs 1B–1.5B models at roughly 10–13 tokens/sec in published tests (several times faster), so answers come in ~10–15 s. Everything here carries over except port cutouts in the case.

---

## Answer prompt (on the Pi)

> Answer in at most 5 short bullets using only the numbered sources. Cite like [1]. Repeat any warnings that apply. If the sources don't answer the question, say "Not in the library" and name the closest source.

---

## References

- WorldEndArchive V2: huggingface.co/datasets/neooriginal/WorldEndArchive-V2
- Pi 4 LLM speeds: edgellm-bench.vercel.app/boards/raspberry-pi-4 · github.com/ggml-org/llama.cpp/discussions/31103 · wolinski.com/blog/small-llm-raspberry-pi.html
- Pi 5 comparison: simeononsecurity.com/articles/ai-models-raspberry-pi-4-5/
- whisper.cpp on Pi 4: github.com/ggml-org/whisper.cpp/discussions/166
- UPS HATs: geekworm.com/products/x728 · waveshare.com/ups-hat.htm
- Kiwix ZIMs: download.kiwix.org/zim/
- Similar projects: Project NOMAD (projectnomad.us), Survival LLM (github.com/anonnerdfrenzy/survival-llm), Doomsday OS (github.com/cartesia-one/doomsday-os)

*Estimates are marked est. and come from published benchmarks on similar hardware. Phase 1 replaces them with numbers from your board.*
