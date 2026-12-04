# Open questions

Each item lists what's unknown, what CAD/software currently assumes, and how to resolve it. Ordered by impact on the first full print.

| # | Unknown | Assumed now | Why it matters | How to resolve |
|---|---|---|---|---|
| 1 | Screen glass thickness (PCB front face → glass face) | 2.4 | If < 2.8, the corner screw heads stick past the glass, which forces visible through-holes or low-profile screws | Calipers. Then re-run `case.py --check` |
| 2 | Screen glass height + top/bottom offsets | 34.6, 0.2 from bottom | Window size/position | Calipers on the glass only |
| 3 | Screen mounting-hole spacing (both directions) + one hole to an edge | 53 × 30 centres, 2.5 from edges | Hex socket positions | Calipers centre-to-centre (measure edge-to-edge of two holes, subtract one diameter) |
| 4 | Hex standoff length | 8.0 (range 5–10) | Retainer height → lid height | Calipers |
| 5 | Screw thread (M2 vs M2.5) and head diameter | M2, head 4.0 | Clearance holes, head relief | Calipers on thread OD + head |
| 6 | Parts on the back of the screen PCB (PH2.0 socket height, side) | 3.0, left side | Retainer clearance and cable exit | Calipers + photo |
| 7 | Pi height with the CanaKit heatsink + fan fitted | not measured | Only if the fan goes back in (`canakit_fan.fitted: true`): lid height over the fan | PCB bottom → top of fan |
| 8 | CanaKit fan thickness | 7.0 | Only if the fan goes back in: clip length, frame depth | Calipers |
| 9 | CanaKit fan corner-post pitch | 24.0 (standard) | Only if the fan goes back in: corner hole positions (R2.6) | Calipers centre-to-centre of the corner posts |
| 10 | SoC centre on the Pi (heatsink centre) | (26.0, 31.5) from the left edge / USB-C edge | Position of the lid's vent grille (and of the fan holder, if fitted) | Ruler from the board's left edge (x) and USB-C edge (y) |
| 11 | Button PCB size, stem position, mounting holes, and where the header is (which end, which face the plug lies along) | 24 × 15, stem (12, 7.5), no holes, header on a short end with the plug on the switch side | Post positions for the side button. With the plug on the back of the PCB it runs into the Ethernet jack. The posts also need ~1.5 mm of bare board at each short end | Calipers + photo of both faces. Then print `coupon_button_mount` |
| 12 | Button switch body top (from PCB bottom) | 5.1 | Wall left in front of the switch (1.5 now, must stay ≥ 1.0) | Calipers |
| 13 | Button press travel | 0.4 | Cap must click before it bottoms out | Feel / calipers pressed vs released |
| 14 | Kinobo mic protrusion from the port face and cap size | 15 mm, 14 × 6 × 12 | Mic grille location | Calipers |
| 15 | Retainer concept: separate plate (v1) vs hex sockets molded into the lid | separate plate | Joseph's preference | Ask Joseph |
| 16 | Case v1 vs v2: battery (X728 + 2× 18650) now or later | later (v2) | Case height and length | Ask Joseph |
| 17 | Which way the screen faces (pin strip left or right) | pin strip on the left | Window offset side | Photo of the intended orientation |
| 18 | Which LLM | pick with `bench_llm.sh` | Speed vs quality | Benchmark on the Pi |
| 19 | Which embedding model, and how to weight vectors against keywords | bge-small-en-v1.5, reciprocal rank fusion with vectors × 1.5 and constant 20. Measured 2026-12-04 on 160 questions (100 of them HARD: the situation described without the title's words): keyword only top-1 71 / top-3 107, vector only 93 / 121, fused 96 / 122. Before (all-MiniLM-L6-v2, equal weights): 85 / 112. snowflake-arctic-embed-s: 89 / 116 at equal weights | On HARD the first card is right 40 times in 100 and one of the three 64 times. "blood is spurting out of his leg" still shows Gangrene first | The gain over MiniLM is 11 questions top-1 (21 better, 10 worse), so real but not large. Bigger steps would be a reranker or question-style text added per entry at build time. Add questions to `data/eval_search.py` as real misses turn up on the device |
| 20 | Taps to get around: a full loop through 3 sources is ~15 taps now that cards show the whole passage | tap = page down, then next card | Getting from a source back to the answer is slow | Try it on the device. Option: double-tap = jump to the answer |
| 21 | Does llama-server stop generating when the app hangs up on it | assumed yes | A new question while an answer is streaming needs the cores for whisper | On the Pi: ask twice in a row, watch `top` |
| 22 | Does the Pi throttle without the fan | no fan in case v1 (`canakit_fan.fitted: false`, Joseph 2026-12-04): kit heatsink, floor + back-wall vents, lid grille over the SoC | An answer pins all 4 cores. At 80 °C the Pi slows down, so answers get slower (no damage) | In the closed case: 10 questions back-to-back, `vcgencmd measure_temp` < 70 °C and `vcgencmd get_throttled` = `0x0`. If not: `fitted: true` and reprint the lid, or a larger passive heatsink |
| 23 | Layout of the top face without the fan | unchanged: screen over the USB end, the left 52 mm of the lid holds only the vent grille | The fan clip was what kept the screen from sitting further left. Over the SoC instead of the USB stack the case could also be thinner (the USB stack + screen stack set the 38 mm) | Ask Joseph. Needs the heatsink height and the height of the Dupont plugs on the GPIO header first |
| 24 | Which wall the side button is on, and where along it | back wall (GPIO side) at x = 103: the top edge under the right index finger when reading the screen, the upper-left side when held upright with the USB end up. It is the only 30 mm of wall with nothing behind it | Which hand and finger presses it. Other spots need the port bay made longer or the mic / SSD moved | Ask Joseph. `button_mount.wall` / `along` / `flip`, then `case.py --check` |
| 25 | The cap stands 7.0 out of the side wall | the whole cap proud, as measured (base flush with the face) | It gets pressed in a pocket or bag, which starts a recording | Try it. Options: a guard rib either side, or a recess so only ~2 mm stands proud |
| 26 | Screen direction when held upright | UI is landscape only | Held like a walkie-talkie the text runs sideways | Ask Joseph. A portrait layout is a change to `ui.py` (240 × 320) |

Missing input: Joseph mentioned a Pi screenshot that never arrived. Ask for it again if the board details matter (ports, heatsink, holder).
