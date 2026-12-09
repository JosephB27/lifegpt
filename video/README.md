# Video: footage and plan

Everything for the lifegpt video in one place. Set up 2026-12-08.

- `plan/lifegpt_video/`: the editing kit as Joseph supplied it (script v3, storyboard v3, music map, parts and CAD stills). Read its `README.md` first.
- `footage/`: raw material, by kind. **Not in git** (large).
- `graphics/`: stills made from the project: every UI screen, case renders.
- `tools/bambu_sd.py`: lists and downloads files from the printer's SD card (home network only).
- The story, with times and quotes: `../docs/JOURNAL.md`.

## What is here (2026-12-08)

| Folder | Files | For storyboard shot |
|---|---|---|
| `footage/photos/01_sketches` | IMG_2588 to 2592: caliper sketches of the screen and the button, 3 Dec | 8.3 (sketches, caliper numbers) |
| `footage/photos/02_v1_print` | IMG_2602 to 2607: the first case, the holder that did not fit | 8.5 print beat, if it is "it didn't fit" |
| `footage/photos/03_coupons` | IMG_2614, 2615: the test coupons | 8.4 / 8.5 |
| `footage/photos/04_wiring_debug` | IMG_2616 to 2629: the screen board, the Pi's header with every wire one row off, the button module | 8.6 wiring; the setback, if it goes in |
| `footage/photos/05_round2_print` | IMG_2650 to 2656: the grey v1.1 print, wires bulging, rough grille | 8.5 |
| `footage/device/IMG_2658_feedback_walkthrough.MOV` | 2 min, 1080p: Joseph turning the assembled grey device with the orange lever in his hands, home screen running | B-roll of the device; 8.7 or 9.1 cutaways. He is talking over it (feedback), so use it muted |
| `graphics/embedding_map/vector_search_1_water.mp4`, `_2_bleeding.mp4`, `_3_fire.mp4` | How the search works, once for each of the script's three questions. 13 s each, 1920 x 1080, 30 fps, no sound. 0 to 8 s: a real passage becomes a list of numbers, then a point, then all the passages do and three clusters are named. 8 to 13 s: the question is typed, becomes numbers and a blue point, the view zooms in on its nearest passages (distance = how unlike), and the three the device returns light up with their titles and the search time. Bottom right is empty for the face bubble. Three stills each and the data (`map.json`) beside them; rebuilt by `tools/make_embedding_map.py` then `tools/render_vector_search.py` | 7.3, 7.4 |
| `graphics/ui_screens_2026-12-07.png` | every screen of the app, at 2x | 7.2, overlays in 9 |
| `graphics/case_round4_*.jpg`, `v11_*.png` | case renders | 8.3 |
| `plan/lifegpt_video/assets/` | parts photos, v1 CAD stills and STLs, older UI frames | 8.1, 8.3 |
| `footage/a_roll/floating_head.mov` | Joseph to camera, the "floating head" take, recorded 8 Dec. 15 min 41 s, 1280 x 720, 30 fps, H.264, mono sound. One long take: not yet transcribed or cut against the script. Copy of `~/Downloads/floating head.mov` | 1, 3, 4, 5.2, 7, 8.2, 9.1, 10 (the face bubble) |
| `footage/timelapse/video_2026-12-*.avi` | 8 print timelapses from the printer's SD card (fetched 8 Dec), 1280 x 720, 24 fps, MJPEG, no sound. Named by print start. `12-04_17-39` grey shell + lid, 5.4 s. `12-05_17-45` orange coupons, 3.7 s. `12-05_19-48` grey shell + lid, 3.5 s. `12-07_19-37` grey shell, 3.5 s. `12-07_22-36` one orange part, 4.7 s. `12-08_00-05` grey lid + small parts, 4.5 s. `12-07_22-15` (3 frames) and `12-07_23-20` (1 frame) are cancelled prints, empty bed. Each is short: slow down or cut between them | 8.4 |

Photos are JPEG copies of the HEIC originals in `~/Downloads`.

## Meta glasses footage (`footage/glasses/`, arrived 8 Dec)

21 clips, 44 min 36 s, first person, **portrait 3:4** (about 1300 × 1750, each a little different), HEVC, mostly 120 fps tagged, AAC sound. Plus 4 photos (`heif_C19F_1..4.jpg`). File dates are the import time, not when it was shot. Sound is mostly room noise and a TV; where Joseph speaks is noted. Times are m:ss inside the clip.

| Clip | Length | What is in it | Best for |
|---|---|---|---|
| IMG_2674 | 0:17 | Glass table: bare Pi with wires, screen lit blue, hands lift it; printed parts on a towel | 8.6 wiring |
| IMG_2676 | 0:26 | Laptop with the case viewer (3D model) on screen, Christmas tree, living room. Someone walks past behind | 8.3 "designed the case" |
| IMG_2677 | 0:27 | Hands on the wired Pi (0:00–0:14), then typing to the agent on the laptop (0:16–0:22) | 8.3, 8.6 |
| IMG_2678 | 0:41 | **Printer:** light on, door opens, plate with the grey shell + lid comes out (0:00–0:16), parts held up to the wall (0:20–0:30) | 8.4 / 8.5 print reveal |
| IMG_2679 | 0:53 | Floor: first all-grey case with orange lever, screen lit blue, lid being pressed shut (0:10–0:48) | 8.6 close-up, the "didn't fit" beat |
| IMG_2680 | 0:53 | **Final device** (grey, black grille, orange lever, "life" logo) turned in the hands at the glass table, home screen on (0:04–0:40); then typing (0:44–) | 0, 8.7, 9.1, 10.4 hero B-roll |
| IMG_2681 | 1:01 | Calipers on a part (0:00–0:06, 0:16), typing to the agent (0:08–0:50), bare Pi (0:52–) | 8.2 / 8.3 "I measured everything" |
| IMG_2682 | 1:03 | MacBook with the wiring page of the case viewer; finger on the pin map (0:08–0:14, 0:28), plugging jumper wires into the Pi over the pencil sketches (0:16–0:60) | 8.3, 8.6 "told me which wire goes where" |
| IMG_2683 | 1:17 | Floor: grey case, prying the orange lever side with a screwdriver, lid off to show the Pi (0:28), closing again | setback / iteration |
| IMG_2684 | 1:23 | Floor: print plate, parts peeled off, two lids side by side (0:20–0:26), TV glimpse at 0:52 | 8.5 iteration ("printed it again") |
| IMG_2685 | 1:13 | Glass table: popping small parts off the plate, laying them out on a towel (0:52–1:08); typing at 0:40 | 8.4 / 8.5 |
| IMG_2686 | 1:32 | Floor: screen module on its ribbon, tiny screws with the screwdriver. TV ad audio (Wendy's) throughout: mute | 8.6 screwdriver |
| IMG_2687 | 2:03 | **Wiring start to finish:** Elegoo jumper pack opened (0:00–0:20), single wires pulled off, pin map on the Mac (0:40), wires onto the Pi and screen, red button module in hand (1:00, 1:40–1:56) | 8.6, 8.1 |
| IMG_2688 | 2:38 | **Walk to the printer** in the closet, plate out with a full set of parts (0:00–0:16), walk back to the table (0:28), typing to the agent, unpacking the screen box (1:16–1:28) | 5.1 montage, 8.4 |
| IMG_2689 | 3:21 | **Demo, early all-grey case, on the floor.** Joseph asks out loud: "Hey, can you hear me?" 0:19 · "where is the bank in French" 0:34 · "How do I purify running water?" 1:04 · **"I just got cut and I'm bleeding a lot, what should I do?" 1:37** · "How do I purify water?" 2:13 · "I'm on a hike and I see a bear" 2:24. Screen readable-ish, answers visible 2:16–3:16. NFL on the TV at 1:16–1:28 (cut around it) | 0 cold open, 9.3 |
| IMG_2690 | 3:23 | Glass table, grey prototype parts: test-fitting lever and lid, a walk to the kitchen cupboard (0:12–0:24), screen pushed into its frame (2:32–3:08) | 8.5 / 8.6 filler |
| IMG_2691 | 3:29 | **Best clip. Final device at the glass table, Joseph narrating.** 0:01–0:18 he tells the agent "I printed out the new body, it looks great, it fits great, but the screen is upside down… push that fix" · 1:06 "nice" (fixed) · 1:12–1:53 explains the taps · **2:12–2:21 "hey LifeGPT, I'm getting a little bit thirsty and I don't have any clean water, but there's a lake near me. What should I do to purify that water?"** · 2:40–3:24 sources on screen, he reads them out, "that's one thing I learned from this" | 9.2 water demo, 8.5 print beat (the upside-down screen), 9.1 |
| IMG_2692 | 3:37 | Glass table: screen screwed to its frame, **final lid + black grille pressed onto the shell (2:28–2:48)**, finished device turned over, logo side, back (2:48–3:32). "Hey Meta" at the start: mute | 8.6 → 8.7 assembly payoff |
| IMG_2693 | 4:57 | Floor: screen frame and standoffs, screwdriver, lots of fiddling, phone check at 3:28 | 8.6, "this is so hard" texture |
| IMG_2694 | 5:00 | Floor: more screen-frame fitting; "This is so hard" 1:29; closing the grey case 2:12–3:12; lever fitted 4:16–4:56 | 8.5 setback |
| IMG_2695 | 5:01 | Glass table, final-colour parts: light grey shell, orange lever on the table, screen out, standoffs and screws (1:56–4:00) | 8.6 |

**No clip has:** a drawer, an SD card going in, unboxing of the order, the USB-C plug close up, or the three script questions asked word for word on the final device (only the water one, in his own words, in IMG_2691).

## Not here yet

| What | Shot | State |
|---|---|---|
| Room tone | all | Not checked: may be inside `footage/a_roll/floating_head.mov` |
| The three demo questions, device held still | 9.2 to 9.4, 0 | Tonight → `footage/device` |
| First boot, thumb on the lever, USB-C plugged in | 8.7, 0.1, 10.2 | Tonight |
| Drawer, printer, workbench, unboxing, SD card in | 5.1, 8.1, 6.3 | `footage/b_roll` |
| Screen recordings: Hugging Face page, build script, chat with the agent | 6.1, 6.2, 8.3 | `footage/screen` |
| Headline screenshots, Amazon order | 2, 8.1 | Joseph |
| Instant Crush, original and instrumental | all | Joseph |

## Crisp screen frames (storyboard: "insurance")

The app can save every frame it shows as a PNG named by the seconds since it started:

- one-off: `python -m lifegpt --record-frames ~/frames`
- on the device as it normally runs: set `display.record_frames` in `software/config.yaml` to a folder, then `sudo systemctl restart lifegpt`

Built and tested on the laptop on 8 Dec. Not yet copied to the Pi.

## Where the script and the device no longer agree

The script and storyboard were written for case v1. Check these before filming:

| Script / storyboard says | The device now |
|---|---|
| "thumb presses the red button" (0.1), "I got a button" (8) | An orange lever on the left edge; the red cap is off the switch |
| "screwed it together", screwdriver shot (8.6) | No screws: it clicks together. The only screws are the four on the screen |
| Screen lights "Hold to ask" (8.7) | Home screen: "life gpt" wordmark, a dot wave, "hold to ask" bottom right |
| Spinner on screen (0.3) | Live transcript while talking, then running dots, then the sources |
| "Half of it was in German" (6) | Not checked against the data; verify before saying it |
| Answer wait | About 30 s before the first word with the model tried so far, then about 3 tokens a second. The speed overlay in 9 will need more than 8× or shorter answers |
| "it grabs the three closest passages" (7) | The device ranks by meaning (embeddings) and by matching words together. For the water question the three it returns are the three closest in meaning. For the bleeding and fire questions two of the three are not: by meaning alone, "French Fries" is the third closest passage to the fire question. The clips light up what the device returns and say "picked for meaning and for matching the question's words" |
| "Confirm the model size" (before filming) | Only Llama 3.2 1B has been run. The benchmark of the other three is not done |

## The edit (`edit/`, started 8 Dec)

- `edit/cut_v7.py`: the current cut list. Each version changes the one before by beat id (v4 changes v3, … v7 changes v6); v1 to v3 are full lists. One entry per beat: which seconds of the talking-head take, which pictures go over it and on which word (`w("word", after)`), which text, and the music level. `cut_v1.py` is the first pass, kept because v2 uses its text helpers.
- `edit/build.py`: renders each beat with ffmpeg, lays the song under it and joins everything → `out/lifegpt_cut_v7.mp4` and `out/lifegpt_cut_v7_beats.txt` (where every beat starts). Needs numpy and Pillow. Only changed beats re-render. `python3 video/edit/build.py`
- `edit/floating_head_transcript.txt`, `edit/floating_head_words.json`: the take, timed by sentence and by word.
- `out/` is not in git.

Cut v2 (8 Dec, 22:40): 6:39, 1920 × 1080, 30 fps. Order: cold open (the bleeding question, answered) → title → what it is (25 s) → why (weird world, news, "I want to be ready", "most people have a book, I have this") → the idea and the three questions → library → how it works → the build in order → demo → outro.

- Glasses clips are muted and cropped from portrait to a 16:9 window. The talking head is not mirrored: the file is already the right way round (the device's screen text reads correctly in it).
- Music: `footage/music/instant_crush_original.wav` and `_instrumental.wav`, taken from YouTube (`a5uQMwRMHcs`, `SwqKgrCGX3Q`) with yt-dlp. The instrumental runs under the voice (about 16 dB below it), the original comes up on the title, the three questions (chorus), the print (solo), the first boot (chorus) and the end card (last chorus). Silent under "whatever breaks next… the solution is AI" and the cold open.
- News pictures: `footage/stock/*.mp4`, short clips from "free stock footage" YouTube channels. **Their licences are not checked.** Fine for a class video; replace before publishing anywhere public.
- The search graphic in section 7 is redrawn frame by frame so each stage lands on its word (`K7C`, `K7D` in `cut_v2.py`).

Lines in the take that are wrong and are left out: "Qwen one billion" / "Llama one billion" (model name unsettled), "800 kilobytes" of embeddings, "four to eight gigabytes of RAM", "grounded by the FFA". Still in and still unchecked: "Half of it was in German".

Cut v3 (8 Dec, 23:30): 6:43. After Joseph's notes on v2:

- The "things are breaking" part is 56 s (was about 110 s) and uses real coverage only: `footage/news/*.mp4` (France 24, NBC, ABC, WBIR broadcasts from YouTube; France 24 plays with its own sound for 4 s) and `footage/web/*.png` (screenshots of the real articles: Al Jazeera, AIAA, Air Traveler Club, Breaking Defense, Decrypt). `footage/stock/` is no longer used.
- Also in `footage/web/`: the real Hugging Face page of WorldEndArchive-V2 and Teenage Engineering's own product pages (TP-7, TX-6, OB-4).
- The feedback video (`footage/device/IMG_2658…`) plays for 3 s with its own sound ("after that this will be a flawless product") and ends on a bleep.
- Captions taken from `docs/JOURNAL.md`: print #1 on 5 Dec 00:17, the two swapped pin rows and 46 hours, 9 test prints and 4 case versions, the screen on at 18:47 and the first answer at 20:00 on 7 Dec.
- Checked against the coverage: 700 stores is the top estimate (others say about 400); the "duct tape" quote was not found anywhere and is out; ABC called it the third nationwide ground stop since 9/11, so "longest since 9/11" is out; the NSA did not tie its advisory to the AI research in so many words, and "might have found cracks" stays as he said it.
- No tweets: X will not show posts without a login.

Cut v4 (8 Dec, 23:55): 7:18. After Joseph's notes on v3:

- "A survival buddy… something that still works if nothing else does" is in the first 25 s.
- News: he says each item on camera, the article headline lands on the key words, then the broadcast plays with its own sound (France 24, WBIR, NBC), then back to him.
- "The solution is AI… I have this" shows the device.
- Button and screen pictures are his own photos (`docs/images/measure_*.jpg`).
- The feedback video runs 15 s in four pieces, ending on "a flawless product" and the bleep.
- `footage/web/te_ep2350_ting.png`: Teenage Engineering's own page for the EP-2350 ting, and a side-by-side of it with the LifeGPT design.
- The payoff is a drawn timeline (6:40, 6:47, 8:00, 8:11 PM on 7 Dec, from `docs/JOURNAL.md`) that stops at each milestone. The footage under it is from that night's session but not the exact minute: in clip IMG_2689 he already asks for a translation, a feature added at 8:30 PM.
- Cutaways now hold two frames past their end and repeat their last frame, which removed the one-frame black or face flashes.

Cut v5 (9 Dec, 00:10): 7:29. Joseph on v4: "1:09 onwards wtf happened". Two causes, both fixed: (1) v4 had been rebuilt in place three times while it was open in QuickTime, so what he watched may have been a half-replaced file; (2) the stretch itself was broken: a third news voice over a still graphic, then "and so most people have a book" with the two sentences before it cut. v5 drops that third sound bite and restores "if the power goes out… the knowledge should be by my side".

**Rule from this: every rebuild Joseph is going to watch gets a new file name. Never rebuild a file after opening it for him.**

Cut v6 (9 Dec): 7:50. The NSA line runs to "…that basically protects everything online". The timeline montage is replaced by a 35 s picture-only summary of the build on the chorus, in nine named chapters (`CHAPTERS` in `cut_v6.py`): measure, design, print, wire, assemble, take it apart, print again, assemble again, it works. The glasses clips have no shooting time (file dates are the import; the numbering follows file size), so the order is read from what is in the picture.

## When each glasses clip was shot

The file dates are the import, but every clip has its real shooting time in the tag `com.apple.quicktime.creationdate` (UTC): `ffprobe -show_entries format_tags=com.apple.quicktime.creationdate <clip>`. Local time (UTC−7):

| When | Clip | Which device |
|---|---|---|
| Fri 4 Dec 19:04, 19:06 | IMG_2682, 2687 | bare Pi, wiring |
| Fri 4 Dec 21:20, 21:25, 21:31 | IMG_2688, 2685, 2690 | first print (white), parts off the plate, test fit |
| Fri 4 Dec 21:40, 21:45, 21:54, 21:56 | IMG_2674, 2676, 2677, 2681 | Pi in the first shell, case viewer, typing, calipers |
| Mon 7 Dec 20:42, 20:43, 20:51, 20:56 | IMG_2684, 2686, 2693, 2694 | **grey case** (v1.1): plate, screws, assembly |
| Mon 7 Dec 21:01, 21:06, 21:11, 21:19 | IMG_2683, 2679, 2689, IMG_2658 (phone) | grey case: pried open, screen on, answering, the feedback video |
| Tue 8 Dec 09:44 | IMG_2678 | the **black-grille lid** off the printer |
| Tue 8 Dec 20:20, 20:25, 20:30, 20:32 | IMG_2695, 2692, 2680, 2691 | **final device** (black grille, logo): assembly, hero shots, in use |

Photos: sketches 3 Dec 23:48, first case 5 Dec 00:07, test prints 5 Dec 19:33, wiring debug 5 Dec 21:37, round-2 print 7 Dec 19:07.

Cut v7 (9 Dec): 7:53. The build montage (38 s) follows this table: nine chapters in true order with their real dates on screen, no chapter mixes the grey case with the black-grille one, and every shot is hands doing something. The two short print montages earlier in the build section were also fixed so each stays inside one day.
