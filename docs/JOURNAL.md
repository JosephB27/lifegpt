# Build journal

How lifegpt got from a zip file to a working device, in order, for the video. Written 2026-12-07 from the chat transcripts, the git history and the Pi's logs.

- Times are local (Mountain, UTC−7). Before 7 December they are converted from the transcripts' UTC stamps, so they are right to the minute but the day changes at 17:00 UTC.
- Quotes are Joseph's own words, typos included.
- Tags: **MILESTONE** something worked for the first time. **SETBACK** something failed or cost time. **DECISION** a call that changed the direction. **FIX** a setback closed.
- "Claude" is the assistant. Its mistakes are in here too.

## The story in eight beats

1. **Day 1, software sprint.** A zip called `field-terminal` becomes `lifegpt`: 8 pull requests in one day, a 31,998-entry survival library with search that is measured, and a first case design.
2. **Around midnight.** The first case comes off the printer. The screen holder does not fit, and Joseph decides the whole thing looks like "an ugly brick".
3. **Day 2, the redesign.** Teenage Engineering and Apple become the brief. The request gets lost twice in chats that ran out of memory before it is finally written down and built in stages.
4. **Day 2, evening.** Coupons print, three of six are right first time, the full case goes on the printer, the Pi comes alive over Wi-Fi.
5. **Days 2 to 3, the wall.** The screen stays blank and the button reads nothing, for most of two sessions. Cables, jumpers and Joseph's pin counting all get blamed.
6. **Day 4, the turn.** The cause is found in the chat history: Claude's own wiring diagrams had the two rows of the Pi's header swapped. Button works at 18:40, screen at 18:47.
7. **Day 4, evening.** In about three hours the device goes from a colour test to a product: live transcription, answers from a local model, history, translations, boots on its own.
8. **Day 4, night.** Joseph films the assembled device and lists what is still wrong. The case is rebuilt around that video and handed over as one Bambu Studio project.

## Day 1: Friday 4 December

| Time | Tag | What happened |
|---|---|---|
| 10:53 | | Joseph opens with: "this project is now called lifegpt. please create a github repo, look through and suggest fixes/things you can work on. we ned to finish this today." |
| 10:57 | MILESTONE | First commit: "Import Field Terminal snapshot as lifegpt". |
| 12:00 | | "i dont have the pi right now what other work can you do". The day turns to data and search. |
| 12:20 | MILESTONE | Rename to lifegpt, the state machine rewritten, Pi bring-up hardened; search ranking and source cards that work on the real library. |
| 12:19 | DECISION | No language model on the laptop: "i dont want to load a model on this device". Real-model testing waits for the Pi. |
| 12:26 | DECISION | "no dont use runners. lets just build the embeddings and move on." |
| 12:34 | MILESTONE | Hybrid search measured on real embeddings. The 289 MB library moves to a GitHub release. |
| 13:26 | MILESTONE | A harder test: 160 spoken-style questions, 100 worded without the title's words. Best result 96 right first time, 122 in the top three (bge-small embeddings, vectors weighted 1.5). The first embeddings scored 85 and 112. |
| 14:10 | DECISION | "can we ignore the fan and model it assuming we wont be using the fan?" Case v1 loses its fan. |
| 14:20 | DECISION | "the button should be on the side, walky talky style". The first sign of where the design is going. |
| 15:26 | | The button mount and screen stack are rebuilt from Joseph's caliper sketches (`docs/images/measure_*.jpg`). |
| 15:34 | SETBACK | "you havent modeled anywhere for the usbc power cord to connect to the raspberry pi ... think closer about how this is 3d designed please". |
| 16:18 | DECISION | No screws, no inserts: the case clicks together from printed parts only. The USB-C opening is resized to take the plug's grip. |
| 16:22 | | "is there a print ready model?" then "put them all toogether on one .3mf pls". |
| 19:23 | MILESTONE | The case viewer page: a 3D model, a picture for every assembly step, a wire-by-wire header map. |
| 20:46 | MILESTONE | "merge to main". Eight pull requests merged in two minutes. |

End of day 1: data done, software runs in a laptop simulator with 63 tests, case v1 designed and sent to the printer. Nothing has touched real hardware.

## Day 2: Saturday 5 December

| Time | Tag | What happened |
|---|---|---|
| 00:17 | SETBACK | The v1 print is in Joseph's hands (photos IMG_2602 to IMG_2607). The screen holder does not fit the hex standoffs and sits 5 mm off. In the same message he changes the brief: "make it slimmer, as slim as possible so it looks like an apple device ... it would actually be really cool if we could imitate teenage engineering walky talky ... I want the handle style of button ... i want it to feel like a satisfyiing click." |
| 00:21 | SETBACK | A second chat cannot log in to the Pi: nobody has the password from the first flash. |
| 01:21 | SETBACK | "why arw you taking so long". The long chat had run out of memory and been summarised more than twenty times; the redesign was planned but never built. |
| 01:22 | SETBACK | A fresh chat shows him the old case. "bruh what happened to our thread with the apple/teenage engineering changes?" Then: "okay pause even this session is too slow why". |
| 11:57 | DECISION | Third attempt: "ive had trouble doing this in other chats. please overhaul our cad designs". The six changes get written into `docs/CASE_V1_1_CHANGES.md` so they cannot be lost again, and Joseph gives the details one item at a time. |
| 14:36 | | The handle brief, with the Teenage Engineering EP-2350 picture: "when I click it, it presses that little button ... has a satisfying click ... I'll eventually print it in a different color, like orange". |
| 15:01 | | "right now its very boxy, the pi is raised and overall it looks like an ugly brick." |
| 15:14 | | "start stage 1". |
| 16:48 | MILESTONE | Stage 1 and 2 built. The body goes from 38.0 mm thick to 26.0. |
| 16:58 | SETBACK | The first lever is too small: "Make the button a lot bigger ... it looks like it's just coming out. It's an extension coming out of the inside. That is ideally what I want it to look and feel like". |
| 17:08 | FIX | Second lever, 62.5 mm long, nearly the full height of the body: "nice that looks good. move to stage 3 please". |
| 17:12 | MILESTONE | The front plate in three blocks with the grille: "looks good". |
| 17:37 | | Nine test coupons on the printer: "printing them now". |
| 19:34 | MILESTONE | Coupon results: "lever is perfect in all aspects", "screen block is perfect", hex socket number 3 fits. The lid peg, the holder's fit and the USB-C opening each need a tweak. |
| 20:01 | MILESTONE | "printing the full case now." |
| 20:03 | SETBACK | The SD card will not mount on the work laptop: company device rules. Claude declines to work around them; Joseph flashes the card on another laptop. |
| 20:35 | MILESTONE | "Okay, it's booted. Try now." The Pi answers over Wi-Fi and SSH. Joseph: "The hardware is currently printing, and it's in a really good state ... Let's work." |
| 20:49 | SETBACK | First display test: "lit panel. its not white but its lit like the backlight is on. no images or colors display. im almost certain the wiring is correct". |
| 20:57 | | The backlight blinks on command, so that one wire is right. Everything else stays dark. |
| 20:58 to 21:04 | SETBACK | The mistake that costs two days: Claude tells Joseph "pin 1 is on the outer row" and publishes a diagram drawn that way. On a Pi it is the inner row. Joseph rewires all eight screen wires to match. |
| 21:14 | | "you know its a waveshare? are you sure were programming it corerectly?" |
| 21:26 | | "theres no other solutions? i cant see that being an issue. do one more look." Claude concludes the cable or the panel is dead. |
| 21:32 | SETBACK | The button, wired from a second diagram with the same error, reads nothing. |

## Day 3: Sunday 6 December

| Time | Tag | What happened |
|---|---|---|
| 13:29 | | "the pi is back on can you see it?" The button still reads nothing. |
| 13:36 | SETBACK | Joseph calls it: "theres gotta be something wrong with the way were testing. if both of them are hardware issues I find that hard to believe. we havent successfully been able to set up any hardware on the pi. figure out the root cause". |
| 13:57 | SETBACK | A loopback test connects two pins and works. Claude announces the root cause is Joseph miscounting pin 17. It is the wrong conclusion. |
| 14:01 | | "idk what the backlight hole is. i wired them based on your diagram." This sentence is the clue, and it is missed. |
| 14:25 | SETBACK | A test at the far end of the header fails too: Claude is driving the other row. |
| 15:23 | | The chat runs out of memory. Neither the screen nor the button has ever worked. |

## Day 4: Monday 7 December

| Time | Tag | What happened |
|---|---|---|
| 12:53 | | A new chat: "We have had continued issues with the hardware. look at our convos, whats going wrong?" |
| by 14:50 | FIX | Reading the old transcripts and zooming into Joseph's photos (IMG_2618, IMG_2626) shows every wire one hole off, in the wrong row, exactly as the two diagrams drew it. The screen was sitting on 5 V with its reset wire on ground; the button never had power. `hardware/WIRING.md` and the case viewer had been right the whole time. |
| 14:52 | | A corrected diagram with a screen / button / both switch. |
| 18:40 | MILESTONE | Button rewired. "I did two small presses and then one long one. Did you see that?" The Pi logged 0.13 s, 0.15 s and 4.01 s. First working hardware. |
| 18:47 | MILESTONE | Screen rewired. "I see colors, names, and the counter all correct. You're doing a great job." |
| 19:13 | SETBACK | Photos of the round-2 print (IMG_2650 to IMG_2656): the holder pops out of the lid, the wires bulge through the lever's slot, the grille holes printed as loose lines. Cause of the first: the holder had been printing on support because of a 0.25 mm foot. |
| 19:46 | | Round 3 on the printer. "Let's start working on the software." |
| 19:50 | MILESTONE | The screen runs clean at full speed (40 MHz). Search runs on the Pi: 0.3 s a question, 344 MB. |
| 19:52 | MILESTONE | The real app runs on the device for the first time. Joseph's first question, a one-second hold, lands on a dead-end screen that says nothing is in the library. He asks for cancel and a way home, and: "The home animation should look nicer than that ... Think about what teenage engineering would do: something minimal but nice." |
| 20:00 | MILESTONE | After two short holds heard as "and", the first spoken question the device gets right: "how do I purify water?" It finds the passages and the local model writes an answer. Then "I got cut and it's bleeding really badly, what should I do?" finds External Bleeding (First Aid). |
| 20:01 | | Measured: the local model reads the sources for about 30 s, then writes at 2.85 tokens a second. |
| 20:04 | | "This is really good. Let's add transcription streaming onto the screen as we talk". Also: double tap for home, triple tap for history. |
| 20:11 | MILESTONE | Live transcription works. Whisper drops from 5.7 s to 1.7 s on a short clip by giving it a shorter window. A 13.4 s sentence is transcribed word for word in 4.1 s. |
| 20:11, 20:19 | FIX | Two polish fixes from Joseph: the text retyped itself from the first word ("You should just add on the last word"), and it cut off when he let go ("it's awkward"). |
| 20:23 | | "Run a UI test, basically, the way an interaction person who worked at Apple would do analysis". Ten findings fixed; every screen now shares one frame. Sheet: `docs/images/ui_screens_2026-12-07.png`. |
| 20:30 | MILESTONE | Translations: a 44-sentence phrasebook in Spanish, French and German. The model fallback got 3 of 3 test sentences wrong ("before dark" became "before dawn"), so it carries a warning on screen. |
| 21:12 | SETBACK | "Done is gone." The Pi had been power-cycled and nothing came back: the app had only ever been started by hand. |
| 21:20 | FIX | The app and the model server become boot services. Reboot test: both up by themselves in 25 s. |
| 21:23 | | Joseph sends a two-minute video of the assembled device (IMG_2658.MOV): lever on the wrong side, lid will not sit flat, he wants a black grille, a white logo and white dots. "After that this will be a flawless product." |
| 21:25 | DECISION | Three answers: lever to the left edge, 1.5 mm thicker is fine, he has an AMS. |
| 21:45 | MILESTONE | Case round 4: the model mirrored for the left edge, 27.5 mm thick, a three-colour lid, an extra clip, a wall to keep wires off the lever. 49 fit checks pass. |
| 21:50 | | "this is actually still a little bit confusing. Just give me, I guess, three plates". |
| 21:54 | MILESTONE | One Bambu Studio project with three plates, built by Bambu Studio's own command line and test-sliced: 2 h 23 min, 4 min, 13 min. |

## Day 5: Tuesday 8 December (the video)

| Time | Tag | What happened |
|---|---|---|
| 20:43 | | Joseph records the talking-head take in one go: 15 min 41 s. "I was really just a meat proxy for my agent." |
| 21:03 | | 21 Meta glasses clips (44 min, first person) handed over. "It really needs to have a human touch to it." |
| 21:25 | MILESTONE | First full cut of the video: 5:24, built from a cut list (`video/edit/cut_v1.py`). No music yet. |
| 22:05 | SETBACK | Joseph on the first cut: "This is a video, dude… this just looks like a slideshow." It takes four minutes to say what LifeGPT is, the news is text on black, the build story is thin. |
| 22:45 | MILESTONE | Cut v2: 6:39. What it is in the first 30 s, the news over footage, the build told in order with the glasses clips, pictures on the words, Instant Crush in. |
| 23:30 | MILESTONE | Cut v3: 6:43. Real news broadcasts and article screenshots replace the stock clips ("that's so unprofessional"), the set-up is cut in half, the build section gets the true details from this journal, the feedback video plays with its own sound. |
| 23:55 | MILESTONE | Cut v4: 7:18. The survival purpose up front, the news as him then the broadcast, the EP-2350 ting on screen, 15 s of the real feedback video, and the night it came alive drawn as a timeline. |

## By the numbers

| | |
|---|---|
| Days | 4 (4 to 7 December 2026) |
| Chats | 5, the longest summarised more than twenty times |
| Library | 31,998 entries, 88,509 passages, 289 MB |
| Search quality | 96 of 160 questions right first time, 122 in the top three |
| Case thickness | 38.0 mm (v1) → 26.0 (v1.1) → 27.5 (round 4) |
| Case prints | v1, coupons, full v1.1, round 3 (lid and holder); round 4 is not printed yet |
| Time lost to the swapped rows | about 46 hours, from 5 Dec 21:00 to 7 Dec 18:40 |
| From first working screen to a device that boots into the app | about 2.5 hours (18:47 to about 21:20 on 7 Dec) |
| Tests | 63 on day 1, 75 on day 4 |
| Speech to text | 5.7 s → 1.7 s for a short question |
| Answer speed on the Pi 4 | about 30 s to first word, then 2.85 tokens a second |

## Footage and pictures

| What | Where |
|---|---|
| Caliper sketches, day 1 | `docs/images/measure_*.jpg` |
| v1 print, the holder that did not fit | `~/Downloads/IMG_2602.HEIC` to `IMG_2607.HEIC` (not in the repo) |
| Coupon results | `~/Downloads/IMG_2614.HEIC`, `IMG_2615.HEIC` |
| The mis-wired header (the evidence) | `~/Downloads/IMG_2617.HEIC` to `IMG_2620.HEIC`, `IMG_2626.HEIC` to `IMG_2629.HEIC` |
| Round-2 print problems | `~/Downloads/IMG_2650.HEIC` to `IMG_2656.HEIC` |
| Joseph's feedback video | `~/Downloads/IMG_2658.MOV` (2 min) |
| Every screen of the UI | `docs/images/ui_screens_2026-12-07.png` |
| Case renders, round 3 and 4 | `hardware/cad/out/v11_round3_*.png`, `v11_preview.png`, `v11_front.png` |
| The corrected wiring diagram | https://claude.ai/artifact/2tEvwd7wa53BKsfZvjZkWV |
| The round-4 build page | https://claude.ai/artifact/Csi1FuUVx76kmTDJ8xP7Du |
| The case notes, change by change | `docs/CASE_V1_1_CHANGES.md` |

## Still open on 7 December

- Round 4 of the case is not printed. Unknown until it is: whether the lid sits flat, how the white "gpt" comes out, how the lever feels on the left.
- Four language models are on the Pi; only one has been tried. The benchmark and the choice are not done.
- The 30-second wait before an answer starts.
- Search ranks the right entry third for "deliver a baby" and missed on the first bleeding question.
- Short holds are mis-heard by the small speech model ("and", "can").
- Not tested: Wi-Fi off, a power pull during use, heat in the closed case.
- The phrasebook has not been checked by a native speaker.

## Keeping this up to date

Add a row when something works for the first time, fails in a way that costs time, or changes the plan. Give the time, the tag, and Joseph's words if he said something worth hearing.
