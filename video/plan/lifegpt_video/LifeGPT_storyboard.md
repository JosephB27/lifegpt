# LifeGPT: storyboard v3

**Runtime:** ~4:50 as written, ~4:05 after the trims marked ✂ · **Track:** Daft Punk, *Instant Crush* (110 BPM, 4/4) · **Style:** Casey Neistat · Pairs with `LifeGPT_script.md` v3

---

## Music rules (editor, read first)

The song is the spine. It drops out, comes back, jumps ahead, and goes full volume where the pictures do the talking.

| Level | Meaning | Used for |
|---|---|---|
| **FEATURE** | Full volume, no talking, cut to the beat | title, chorus montage, print timelapse, first boot, end card |
| **BED** | ~20 dB under the voice | anything with talking |
| **OFF** | Silence or natural sound | "where I stand", the print beat, asking the device |

**Song map** (approximate, confirm by ear): intro 0:00 · verse 1 0:26 · pre-chorus 1:19 · **chorus 1:27** · verse 2 2:11 · **solo 3:03** · pre-chorus 3:21 · **chorus 3:29** · bridge 4:04 · **final chorus 4:22** · outro 4:57.

**Beat math:** 1 beat = 0.545 s · 1 bar = 2.18 s. Cut on beats, change sections on bar lines.

1. Use an **instrumental** of Instant Crush for BED and the original for FEATURE. No instrumental? Duck to −25 dB and pull 1–4 kHz out of the music under the voice.
2. Every music jump happens **on a picture cut**.
3. **Back-time** the big hits: pick the frame, then slide the music so its downbeat lands there.
4. Silences are real silence (room tone only).
5. Natural sound up on real actions: button click, printer, screwdriver, device.

Times below are for the full version. If you trim, keep the music *anchors* (chorus on the montage, solo on the timelapse, chorus on first boot, final chorus on "This is LifeGPT") and re-back-time.

---

## Shots

### 0 · Cold open (0:00–0:08) ✂ optional

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 0.1 | 0:00–0:02 | ECU thumb presses the red button | click | OFF | — |
| 0.2 | 0:02–0:05 | MCU you lean in | "I cut my leg and it won't stop bleeding. What do I do?" | OFF | — |
| 0.3 | 0:05–0:07 | Macro: spinner | device | OFF | — |
| 0.4 | 0:07–0:08 | Hard cut to black | — | **FEATURE · song 0:00 on the cut** | **LifeGPT** |

### 1 · Things feel weird (0:08–0:24)

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 1.1 | 0:08–0:16 | A-roll, desk, straight to camera | "The world's felt a little weird lately… kind of fragile." | BED · song 0:01 | — |
| 1.2 | 0:16–0:24 | A-roll, jump cut | "And there's a lot of AI doom… kind of scary." | BED | — |

### 2 · News (0:24–1:00)

Headlines slam in on a bar line, slow push-in on the key line.

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 2.1 | 0:24–0:33 | BBC + France 24 fridge headlines. Push in on "700" / "50C". | VO fridges | BED · verse 1 | `FRANCE · OCT 2026` |
| 2.2 | 0:33–0:44 | AP + NBC FAA headlines → the "duct tape" quote | VO FAA | BED | `USA · NOV 13, 2026` |
| 2.3 ✂ | 0:44–0:51 | Verge / BBC: "Here's why Wikipedia and a lot of the internet shut down today" | VO PHP | BED | `THE INTERNET · OCT 2026` |
| 2.4 | 0:51–1:00 | NSA press release headline → Reuters/Dark Reading. Push in on "post-quantum". | VO post-quantum | BED | `THIS WEEK` |
| 2.5 | 1:00 | Hard cut to A-roll | — | **HARD STOP** | — |

### 3 · Where I stand (1:00–1:32)

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 3.1 | 1:00–1:12 | A-roll, a bit tighter (punch in 15%) | "Not all of that is AI… I don't really know." | **OFF**, room tone | — |
| 3.2 | 1:12–1:21 | A-roll | "But whatever breaks next… the idiot who wasn't prepared." | OFF | — |
| 3.3 | 1:21–1:32 | A-roll. Hold a beat after "also AI." | "And the funny part is… also AI." | OFF | — |

### 4 · Small models are underrated (1:32–1:56)

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 4.1 | 1:32–1:42 | A-roll | "A lot of people think you need… That's just not true." | **music back in at song 1:03, BED.** Back-timed so the 1:27 chorus downbeat lands on 5.1. | `$10,000+` struck through on "not true" |
| 4.2 | 1:42–1:56 | A-roll | "If your use case is narrow… I'll show you what I mean in a sec." | BED rising through pre-chorus (song 1:19) | — |

### 5 · The idea (1:56–2:14)

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 5.1 | 1:56–2:02 | Beat-cut montage, 1 shot per beat: drawer opens → Pi → 3D printer → workbench → past builds | natural | **FEATURE · chorus 1:27** | — |
| 5.2 | 2:02–2:10 | A-roll, or VO over pulling the Pi out | "I had a Raspberry Pi sitting in a drawer… three questions." | BED, chorus continues | — |
| 5.3 | 2:10–2:14+ | Black card, one line per bar | — | music up to half | the 3 questions |

### 6 · The library (2:14–2:38)

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 6.1 | 2:14–2:24 | Screen rec: Hugging Face WorldEndArchive page + dataset viewer scroll | VO "I started on Hugging Face…" | BED | — |
| 6.2 | 2:24–2:31 | Terminal: build script, counts ticking | VO "Half of it was in German…" | BED | `116,801 → 31,998 → 88,509` |
| 6.3 | 2:31–2:38 | File size `289 MB` → SD card slides into the Pi (macro) | VO "One of my big constraints was storage…" | BED | `289 MB` |

### 7 · How it actually works (2:38–3:20)

**Layout for all of section 7:** graphic full screen; **your face in a circle, bottom-right** (~22% of frame width, 1.5% margin, thin white ring), talking the whole time. Record this as A-roll and the editor crops it into the bubble. The graphic builds one step at a time, in sync with your words.

| # | Time | Graphic (full screen) | Your line | Music |
|---|---|---|---|---|
| 7.1 | 2:38–2:48 | A tiny chip labelled `~1B` next to a huge block labelled `ChatGPT-class`, to scale | "Here's the part I think is really cool… don't let it answer from memory." | BED, a touch lower |
| 7.2 | 2:48–2:53 | Step 1 appears: 🎙 `voice → text` · small label `Whisper` | "When I hold the button, a small speech model…" | BED |
| 7.3 | 2:53–3:01 | Step 2: passages drift in as text snippets and snap into dots on a 2D map, clustered by topic (water, fire, bleeding). Label `88,509 passages → 88,509 points` | "Every one of those 88,000 passages is stored as an embedding…" | BED |
| 7.4 | 3:01–3:06 | The question becomes a blue dot, the 3 nearest dots light up. Timer `0.1 s`. Label `embeddings + search` | "My question gets turned into numbers too…" | BED |
| 7.5 | 3:06–3:13 | Step 3: the 3 passages slide into a box `small model · ~1B` → bullets with [1] [2] come out → `screen`. Then stamp: `no new info. only what's in the library.` | "Then the model's only job… what's already in the library." | BED |
| 7.6 | 3:13–3:20 | Full pipeline on one line + `RAG = retrieval-augmented generation` | "That's called RAG… actually really good." | BED |

Final graphic (hold it on screen during 7.6):

```
voice → text → find 3 closest passages → small model sums them up → screen
       Whisper     embeddings + search            ~1B model
```

Graphic style: white on black, one blue accent (the question dot and the 3 matches). The editing agent can build 7.3–7.4 from the real data: sample ~2,000 passages from `embeddings.f16.npy`, project to 2D with UMAP or PCA, colour three topic clusters, and run the real Q1 query to pick the 3 lit dots.

### 8 · The build (3:20–3:54)

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 8.1 | 3:20–3:27 | Amazon order screenshot → top-down unboxing | VO "Then the body…" | **jump to song 2:50 on this cut** (back-timed so the solo lands on 8.4), BED | `$50.13` |
| 8.2 | 3:27–3:30 | A-roll: you hold the calipers up to the camera | "I measured everything." | BED | — |
| 8.3 | 3:30–3:38 | Quick cuts: caliper readouts (`44.0`, `6.9`, `29.8`), sketches, chat with the agent, 3D model rotating | VO "Gave all the numbers to an AI agent…" | BED | readouts |
| 8.4 | 3:38–3:44 | **Print timelapse**, speed-ramped, nozzle macro | printer low | **FEATURE · solo 3:03** | — |
| 8.5 | 3:44–3:46 | **[PRINT BEAT: TBD after printing]** | your line | HARD STOP if it's a joke, else keep the solo | — |
| 8.6 | 3:46–3:49 | 3 × 1 s: jumper wires → SD card in → screwdriver | VO "Wired it up… and…" | in at song 3:26, rising | — |
| 8.7 | 3:49–3:54 | **First boot:** screen lights "Hold to ask", you pick it up | natural | **FEATURE · chorus 3:29, downbeat on the screen lighting up** | — |

### 9 · Demo (3:54–4:24)

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 9.1 | 3:54–4:02 | A-roll holding the device | "After all that, I put it together… out comes the answer." | BED, chorus tail | — |
| 9.2 | 4:02–4:12 | **Q1 water:** ask at 1× → device held in front of the camera, sped up through the whole answer | question at 1× | OFF while asking → **bridge (song 4:04) BED** under the wait | speed overlay |
| 9.3 | 4:12–4:18 | **Q2 bleeding:** same, shorter | question | bridge BED | speed overlay |
| 9.4 | 4:18–4:24 | **Q3 fire:** same, shortest | question | bridge BED | speed overlay |

**Speed overlay spec**
- Ask at **1×** with audio. Only the wait is sped up.
- Pick one speed (e.g. 8×) so each answer fits its slot. Same speed for all three if possible.
- Top-right badge: `▶▶ 8×`, white rounded box, steady the whole time it's sped up.
- Top-left: a **real-time clock** (`0:00 → 0:47`) counting *actual* elapsed seconds. It runs fast because the footage is fast.
- When the answer finishes: back to 1×, the badge disappears, and the counter **freezes and turns bold** for 1 s: `47 s real time`.
- Optional light fast-forward wobble while sped up.

### 10 · Outro (4:24–4:54)

| # | Time | Picture | Sound | Music | Text |
|---|---|---|---|---|---|
| 10.1 | 4:24–4:30 | A-roll | "So yeah. No Wi-Fi, no cloud…" | **jump back to song 3:56 on the cut** (back-timed so 4:22 lands on "LifeGPT"), BED | — |
| 10.2 | 4:30–4:42 | A-roll, with a quick insert of the USB-C cable plugged in on "still needs to be plugged in" | "Right now this is v1… actually possible." | BED | `v1: plugged in` → `v2: battery + solar` |
| 10.3 | 4:42–4:50 | A-roll | "Everyone's worried AI is going to break stuff… everything else isn't." | BED, building | — |
| 10.4 | 4:50 | Hold up the device | "This is LifeGPT." | **final chorus 4:22, downbeat on "LifeGPT"** | — |
| 10.5 | 4:50–4:54+ | End card, chorus 1–2 bars, **hard cut to black on a bar line** | — | FEATURE | **LifeGPT** / `runs on a Raspberry Pi · no internet` |

---

## Capture list for tonight

**A-roll** (desk, tripod, mic close)
- [ ] §1, §3, §4, §5.2, §7 (all of it, for the face bubble; look at the camera), §8.2 (calipers up), §9.1, §10. Each 2–3 takes.
- [ ] Frame §7 with your head centred and some headroom, so it crops cleanly into the circle.
- [ ] 5 s of room tone.

**Device** (most important, the screen is 2")
- [ ] Each question: you asking (wide) + **the device held still in front of the camera for the entire answer**. Don't stop recording until it's done.
- [ ] A locked-off macro of the screen on a second camera or phone if you can. Brightness max, room lights a bit lower.
- [ ] ECU thumb on the button, waveform on screen (cold open, 7.2).
- [ ] First boot: screen lighting up "Hold to ask".
- [ ] USB-C cable plugged in (10.2).
- [ ] Insurance: have Claude Code add a `--record-frames` flag so the Pi saves each screen frame as a PNG. The editor can overlay crisp UI if the screen is hard to read.

**B-roll**
- [ ] Drawer opening → Pi, the printer, workbench, past builds (~8 × 1 s for 5.1)
- [ ] Top-down unboxing
- [ ] Calipers on each part + sketches (have)
- [ ] SD card into the Pi (6.3)
- [ ] Print timelapse + nozzle macro (after printing)
- [ ] Wiring, SD card in, screwdriver (2 s each)

**Screen captures / assets**
- [ ] Hugging Face WorldEndArchive page scroll
- [ ] Terminal: build script + file size
- [ ] Chat with the agent + the 3D model rotating
- [ ] Amazon order screenshot (have)
- [ ] Headlines: BBC + France 24 (fridges) · AP + NBC (FAA, NBC has the duct tape quote) · The Verge or BBC (PHP) · NSA press release + Reuters or Dark Reading (post-quantum)
- [ ] `embeddings.f16.npy` + `field_archive.db` (for the 7.3 graphic)

**Music**
- [ ] Instant Crush original + instrumental

---

## Notes for the editing agent

- Hard cuts only. One whip pan allowed, between locations.
- A-roll shots 3–8 s. B-roll 1–2 s, shortest through §8.
- Text: white bold sans (Helvetica/Arial Bold), pops on and off. Numbers big.
- §7: face bubble bottom-right the whole section, graphic builds in sync with the words.
- Speed-ups are always labelled, and the real time is always shown.
- Natural, slightly warm color. No LUT looks.
- Dialogue −16 LUFS. FEATURE music matched to dialogue, BED ~20 dB under.
- Target 3:55–4:10. Trim order: cold open → PHP card → §4 second sentence → shorter v1/v2 paragraph → Q2/Q3 to first bullet.
