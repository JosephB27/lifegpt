# Case v1.1: change list

Joseph's list of 2026-12-05, after printing case v1. Branch: `case-v1.1-slim`.

**Status (2026-12-05): all six items have Joseph's details. Building in four stages, a picture to Joseph after each.** The new model is `hardware/cad/case_v11.py` (numbers in `case_v1_1` in `dimensions.yaml`, pictures from `render_v11.py` → `out/v11_preview.png`). `case.py` is still v1 and is replaced when the stages are done.

| Stage | What | State |
|---|---|---|
| 1 | Slim body, screen turned across the top, one opening (USB-C) | built, Joseph said go on |
| 2 | Handle and the switch behind it, click checks | built (second version), `case_v11.py --sim` passes, Joseph: "nice that looks good" |
| 3 | Front plate: grille with the thin plate, block layout | built, Joseph: "looks good" |
| 4 | Screen holder: bigger sockets, corrected cable end | built, `case_v11.py --sim` passes (12 lever + 14 holder checks), waiting for Joseph's view |
| 5 | Lid closure (Joseph: "the lid clip needs fixing"), Pi hold-down | built, `case_v11.py --sim` passes (12 lever + 14 holder + 14 lid checks), waiting for Joseph's view |
| 6 | Coupons and plate files (`make_plate_v11.py`) | built: `out/lifegpt_v11_coupons.3mf` (print first), `out/lifegpt_v11_case.3mf`. Waiting for Joseph's coupon results |
| 7 | Round 3 after the first full print: holder prints flat, second hook, wire posts | built, `--sim` passes, waiting for Joseph's print |
| 8 | Round 4 after the video: lever to the left edge, 1.5 thicker, colour bodies, backing sheet, more catches | built, `--sim` passes, print files in `out/print/`, waiting for Joseph's print |
| then | Fold into `case.py` / `verify_fit.py`, viewer, `ASSEMBLY.md`, `WIRING.md`, `CLAUDE.md` | not started |

Stage 1 result: 134.3 × 66.7 × **26.0** mm (v1: 134.5 × 67.5 × 38.0).

- The thickness is set by the jumper plugs standing on the Pi's GPIO header (top 18.0 above the board's bottom, plus 2.5 for the wires to bend, plus the 1.6 skin), not by the USB jacks (17.5). Only shorter or right-angle plugs would make it thinner.
- The Pi sits 2.2 above the floor (v1: 3.0).
- The footprint is the Pi (85) plus the screen (35.6) end to end, so it has not shrunk.
- The screen's picture (40.8 across × 30.6) is centred across the face, 6.3 from the top end, behind a 0.6 lip. Where the picture sits inside the glass is assumed centred (`active_center_in_glass`).
Stage 2 result, second version (handle, `case_v1_1.handle` in the YAML). Joseph on the first version (a 47 × 20 paddle sitting on the outside of the wall): "Make the button a lot bigger ... in the Teenage Engineering pieces they span basically the entire height ... it looks like it's just coming out. It's an extension coming out of the inside. That is ideally what I want it to look and feel like." He presses the top part.

- A lever 62.5 long and 21 tall (the body is 26 thick) comes out of the right side through a slot. Flush at its bottom end, 11 proud at its peak near the top, then a short edge back to the wall, like the MIC FX. 77.7 across at the peak.
- Its back face is 0.8 inside the wall, so the slot always looks filled and the lever goes into the body when pressed.
- One printed part, printed standing on its bottom end. It turns on a stub in the shell and a pin in the lid, which go into holes in the lever's two ends. Drop it onto the stub, close the lid.
- The slot crosses the split: along the lever the right wall is only a 1.1 lip in the shell and the skin in the lid. The lid's lip and snaps have to stay off that stretch.
- The screen is turned end for end (cable socket toward the right side), which keeps its board and standoffs 4.5 clear of the right wall where the lever comes in.
- The switch module (red cap off) stands under the screen, stem pointing at the lever, in a cradle that stands clear of the wall. A nose on a beam behind the lever's back stops 0.8 short of the stem.
- Feel, calculated: 0.8 of light free travel (up to 0.5 N), then the click at 1.8 to 3.2 N after 1.1 to 1.6 of travel, depending on the switch variant; hard stop on a rib in the shell after 2.1 at the peak. The finger is over the switch (1 : 1), so the click is not diluted.
- Squeezed hard, the nose's beam gives and the switch sees at most 12 N.
- A leaf spring behind the beam rests on the front of the switch cradle and holds the lever out against a tab at its top end.
- `case_v11.py --sim`: 12 checks pass (swing from rest to past the stop against shell, lid, switch, Pi, mic, screen; drop-in; the lid holds it).
- From the web: on the MIC FX the handle is pushed "all the way in" and its position is read, so it does travel into the body. Printed PETG sliding on PETG sticks; if the lever drags in its slot, sand the lever's top and bottom faces lightly.
- The mic moves to the lower blue USB port (`mic_port`). `WIRING.md` to update.
- Not done yet: what holds the switch board down (a foot on the screen holder, stage 4).
- Unknown until printed: how the click feels, and the 0.8 gap.

Stage 3 result (front plate, `case_v1_1.front` in the YAML; large picture `out/v11_front.png`):

- Three blocks from the top end, split by two hairline seams: screen (41.5), grille (52.25), label (40.6).
- Grille: 14 × 11 grid at 4.75 pitch, circles 3.3 (v1: 2.8). The outer ring is shallow dimples (0.4). The 108 inside are holes 1.2 deep, closed by a 0.4 plate (2 layers): nothing shows through.
- One 1.5 pinhole through the plate of the hole nearest the mic. `mic_pinhole: 0` removes it.
- Label block: four corner circles (5.0) and "life" with a small raised "gpt", debossed 0.4. Words and sizes are in the YAML.
- Vents: none on the front any more. Two bands of 3.0 round holes in the back on the same grid, below and above the processor.
- One colour: the lid is one part and prints face-down, so the blocks differ by texture and seams, not colour.
- The grille is over the Pi; the mic sits under the screen, one row above it.

Stage 4 result (screen holder, `case_v1_1.holder` in the YAML; picture `out/v11_holder.png`):

- A U-shaped frame under the screen, 4.6 thick, open at the cable end. `screen.connector_side` is now `right` (the 4.8 margin end), from the print photos.
- Four hex sockets under the screen's four holes: 3.4 across flats (v1: 3.0, too tight) with a wider mouth and three crush ribs that leave 2.6 for the 2.8 standoff, and a poke hole underneath.
- Assembly order changes: standoffs into the holder first, screen on top, then the screen's four screws from the front. The sockets keep the standoffs from turning.
- Into the lid: two tabs on the holder's top-end arm hook into a groove in the lid's end wall, then the other arm swings in and one springy hook on the lid clicks under it. v1's four spring arms and latch walls are gone: there is no room for them beside the Pi's jacks.
- With the case closed the holder rests on two posts in the shell and on the switch cradle's top-end column, so a push on the glass goes into the shell, not the hook.
- A foot on the holder sits 0.15 above the switch board's top edge: that keeps the switch module down.
- The screen's cable leaves toward the lever. The lever's back is cut away beside the screen (above z 10.6) to leave 3.6 to 4.2 for the plug and the wires' bend, measured at the lever's stop. `screen.cable_exit` (3.5) is scaled off a photo: check with the cable plugged in.
- The lid also has a relief for the strip of circuit beside the glass.
- Hole positions are still the assumed 2.5 in from each edge (photo: 2.3 to 2.7).

Still to do after stage 4: lid snaps and alignment lip (off the lever's stretch of wall), Pi hold-down, coupons, then fold `case_v11.py` into `case.py` and update `verify_fit.py`, `make_plate.py`, the viewer, `ASSEMBLY.md`, `WIRING.md` (mic port) and `CLAUDE.md`.

Stage 5 result (closure, `case_v1_1.closure` in the YAML; picture `out/v11_lid.png`):

- v1's four tongues on the two end walls cannot stay: the screen and its holder fill the top end and the lever's slot takes the right wall.
- Hook and click. Two rigid fingers under the lid's top end hook under catches in the shell's top end wall with the lid held about 12 degrees open. The lid then swings down and three springy tongues click: two at the SD-card end, one on the GPIO side. A coin in the slot at the SD-card end opens it.
- Catches: 0.7 under a 2.6 lip, 45 degree faces, blind pockets cut from the inside (nothing shows outside; 1.1 of wall left behind each). Tongues 10 × 1.4, 13.9 long: 0.76 % strain, about 4 N each.
- Alignment lip under the lid's wall on the GPIO side (up to the screen), the right side (up to the lever) and the SD-card end.
- Pi hold-down: four tubes from the lid's skin stand over the Pi's four pegs, 0.3 above the board. The two beside the jacks are open on that side.
- The lid's pin into the lever is shortened to 1.8 and the lever's bottom-end top corner is eased, so both pass as the lid swings shut.
- Checks: closed, nothing overlaps; lifted 1.0, the five catches hold; Pi lifted 0.6 meets the tubes; the lid swung from 14 degrees to 1 degree (tongues left off, since they bend) clears the shell, Pi, mic, switch, lever and screen cable.
- Not checked by sums: how hard the click is and whether the lid's long right edge, which has no catch between the USB-C end and the lever, stays flat. A print will tell.

Coupons (Joseph: "yeah print all of those"). One plate, 33 cm3, nine pieces, all meshes closed:

| Piece | What to try | If it is wrong, change |
|---|---|---|
| `coupon_hex` | Push a standoff into each of the three sockets (notches 1, 2, 3 = 3.2, 3.4, 3.6 across flats). The right one takes a firm push by hand and the standoff does not turn | `holder.socket` |
| `coupon_lever_shell` + `coupon_lever_lid` + `handle` | Switch module (red cap off) into the cradle, lever onto the stub, lid piece on top, press the fat end. Does it click, does it spring back, does it rattle, does it drag in the slot | `handle.nose_gap`, `stroke`, `leaf`, `slot_clearance` |
| `coupon_screen` + `screen_holder` | Standoffs into the holder, screen on, four screws in. Hook the tabs into the end wall, swing in until the hook clicks. Is the picture centred in the window with no black band, is the glass flat behind the lip, does the cable clear | `screen.active_center_in_glass`, `holder.tab`, `holder.hook`, `screen.mount_holes_xy` |
| `coupon_clip_lid` + `coupon_clip_shell` | Press together: click, hold, pull apart by hand | `closure.engagement`, `tongue` |
| `coupon_usbc` | Pi's corner hole on the peg, push the power plug home | `usb_c_power.opening` |

Coupon results (Joseph, 2026-12-05, photos IMG_2614 / IMG_2615) and what changed:

| Coupon | Joseph | Change |
|---|---|---|
| Hex block | "3" | `holder.socket` 3.4 → 3.6 across flats, now `measured` |
| Lever | "perfect in all aspects" | none |
| Screen block | "perfect" | none |
| Lid clip | "the little circular peg doesnt go into the hole too much, we could make that longer and more secure, otherwise it looks good" | Pegs 1.2 → 3.5 above the Pi's board (`closure.pi_peg_height`), tube bore 3.2 → 3.0 with a lead-in: 3.2 of peg in each tube |
| Screen holder in the lid | "doesnt fit super securely ... moves around a lot and the wall clips and upside down support clip isnt perfect. make that a bit more tight" | Tabs 0.9 into the wall (was 0.7), 0.1 clearance in the groove (was 0.25, plus 0.6 of spare height and 1.0 at each end: now 0 and 0.3). Hook 0.15 from the holder (was 0.4). In the full case the shell's posts also hold the holder from below, which the coupon did not have |
| USB-C | "can also be smaller" | Opening 13.95 × 8.1 → 12.95 × 7.1 (largest plug grip the spec allows + 0.3 a side), flare 0.8 → 0.4. Smaller than this needs the width and height of Joseph's own plug grip |

`out/lifegpt_v11_coupons_round2.3mf` has only the pieces that changed.

- No SSD cable slot: the SSD is not bought and a slot would be a second opening. To decide if the SSD comes back.

## Round 3: after the first full print (Joseph, 2026-12-07, photos IMG_2650 to IMG_2656)

Joseph: "it pops out from the top screen very easily", "the slicing is very odd" (holder and front), "these cords ... need to be coiled somewhere ... they're all interfering with each other, and it's making it very hard for us to close", "the base cover is fine". He wants a plate with the holder and the front cover only.

What the photos show:

- IMG_2651: the holder's visible face is a support scar and its two tabs are blobs. Cause: the foot stood 0.25 below the holder, so the whole part printed on support, and the tabs hung in mid-air half way up its thickness.
- IMG_2653 to IMG_2655: with the lever out, the screen's eight wires bulge out through the lever's slot and the lid does not close.
- IMG_2656: the floors of the grille holes, the dimples and the corner circles show loose lines. They are bridges: the face is on the bed, so every sunk circle's floor is printed over air.

| What | Change | Numbers |
|---|---|---|
| Holder prints clean | Tabs moved flush with the screen-side face; the holder prints on that face. Nothing overhangs, no support | `holder.tab`, plate: `screen_holder` face-down |
| Holder stays in | First tab now runs to the cable-end corner (17 long, was 10). Second hook added under the free end of the lower arm, at the cable end; the pad-end hook is 4.8 wide (was 4.0) | `holder.tabs`, `holder.hooks` |
| Wires | Two posts with flared caps hang from the lid's skin over the Pi's processor: wind the spare wire round them (one turn is about 85 mm) | `holder.wire_posts`, `holder.wire_post` |
| Front | Not changed yet. A clean fix needs open holes with a separate plate behind them; waiting for Joseph's answer | |

- Shell and lever: unchanged.
- `case_v11.py --sim`: all pass (12 lever + 19 holder + 14 lid checks), with new checks: each hook alone holds the holder, hooks and posts clear the lever pressed past its stop, posts clear the Pi, the holder's bed face is one plane.
- Plates: `out/lifegpt_v11_round3_test.3mf` (top block of the lid + holder, 8.6 cm3: tries the tabs and hooks first) and `out/lifegpt_v11_round3_lid_holder.3mf` (lid + holder, 24.7 cm3). Pictures: `out/v11_round3_lid.png`, `out/v11_round3_holder.png`.
- Not checked by sums: how hard the two hooks click, whether the groove's lip sags enough to make the tabs tight (0.15 allowed), and whether 20 cm of wire winds onto the posts without fouling the Pi's heatsinks (their height is assumed under 10.5 above the board's bottom).
- Wire route to try: from the screen's plug along the gap between the holder and the lever, over the top of the USB jacks, round the two posts, down to the header. Drop the lever into the shell before closing: it fills the slot the wires came out of in the photos.

## Round 4: Joseph's video of the assembled device (2026-12-07, IMG_2658.MOV, 2 min)

What he says, with the time in the video:

- 0:00 "We should put it on this side so you can click it like that instead of having to hold it like this. Maybe we should move it back to this side if we can." Asked which: **left edge**, looking at the screen.
- 0:16 "I've tried to press every corner in and this is how it sits, likely because right on this right side the wires come running down, they need their own way to be secure ... when I press this up on this end this end comes up more ... it might need a little bit of leeway."
- 1:08 "this middle plate with the grates, separate it so that I can cut this in black ... this life GPT, make it an insert ... so that it's a white logo, gray here, gray here, black here ... orange on this side ... white here as well, inserts here [the corner dots]."
- 1:52 "the back is good, the right is good."
- In chat: he has an AMS; 1.5 mm more thickness is accepted; he wants files he imports and slices himself, grouped by colour.

| What | Change | Numbers |
|---|---|---|
| Lever on the left edge | The lever, switch, cradle, holder supports, hooks and tabs are mirrored across the centre line; the screen is turned half a turn (its glass, holes and socket are centred across the board, so that is the same thing). The model is still written for the right side and mirrored by `flip()` | `lever_side` |
| Lid sits flat | 1.5 more room over the GPIO plugs (27.5 thick). A catch on each long side (was one). The shell's posts and the Pi tubes stand 0.4 / 0.6 clear (were 0.15 / 0.3). A thin wall under the lid keeps the wires off the lever's back | `gpio_plug.wire_bend`, `top_z`, `closure.tongues`, `holder.support_gap`, `closure.pi_tube`, `closure.wire_fence` |
| Black grille, white logo and dots | Three bodies in one lid print (AMS): grey, the grille block's skin in black (full skin depth), logo and four dots in white (0.8 deep, flush). No push-in plate: a separate plate would need a 52 x 60 hole in the lid, which is what keeps it flat | `front.inlay` |
| Grille hole floors | The centre holes are open and a 0.6 sheet behind them is their floor. It prints flat, so no bridge lines. Five pegs on the lid hold it | `front.grille_back` |
| Pi hold-down at the jack end | The two tubes there stood in the grille. A rib over the front of the USB stacks replaces them | `closure.pi_tubes`, `closure.jack_rib` |
| Wire posts | Moved into the label block, 28 apart across the device | `holder.wire_posts` |

- `case_v11.py --sim`: all pass (12 lever + 23 holder + 14 lid checks), now with the Pi's HDMI, audio and USB-C sockets and the GPIO plugs in its stand-in. New checks: the sheet covers all 108 holes and is clear of the lid, the five pegs pass through it, the three colour bodies add up to the lid.
- The lever needed its bottom corner eased 1.5 more: the taller lid's wall clipped it at 6 degrees open.
- Print file: `hardware/cad/out/print/lifegpt_case.3mf`, a Bambu Studio project with three plates (1 grey: lid with its black and white parts, shell, holder; 2 black: the sheet; 3 orange: the lever). `make_bambu_project.py` builds it through Bambu Studio's own command line from `out/print/stl/*.stl` (P1S 0.4, 0.20 mm Standard, textured plate, slots grey / black / white / orange). It is not sliced. `--slice` slices a copy as a check: 2 h 23 min / 61 g, 4 min / 2 g, 13 min / 7 g with the stock profile, no support used, colour changes only in the lid's first 8 layers.
- 2026-12-08: the logo and the four dots print in orange (slot 4, the lever's colour), not white. Joseph's white spool is Bambu Support for PLA (read from its RFID tag over the printer's local MQTT), which the printer refuses as a model material and which would not bond. Joseph: "okay make them orange".
- Every earlier 3MF was plain geometry that Bambu Studio sliced on Joseph's side. His selected process was 0.24 mm Draft; the model's thin features are in steps of 0.2.
- After the rebuild the screen is half a turn round: `display.rotation` in `software/config.yaml` goes from 90 to 270.
- Not printed: everything in this round. Not checked by sums: how the white letters come out (the small "gpt" has strokes about 0.7 wide), how tight the sheet's holes are on the pegs, whether the lid now sits flat.

## The six changes

### 1. Walkie-talkie handle, Teenage Engineering style
Add the handle (lever), styled like Teenage Engineering's.

- Details from Joseph (2026-12-05, with the EP-2350 "MIC FX" picture):
  - "I want this Teenage Engineering-style walkie-talkie-inspired handle. I want it on the right side."
  - "You need to print the handle so that when I click it, it presses that little button."
  - "For the button, I'll remove the circular button covering ... We'll just have the mechanism on the switch, but 3D printed so that it clicks into that and has a satisfying click."
  - "It should be able to stay in place, in an outward position, so that I can press it in, it'll click the button, and then it enables the push-to-talk."
  - "This should be printed as its own piece and then be able to fit inside of the case as the case clips on."
  - "Run physical simulations also to verify that this works and it'll click properly."
  - "I'll eventually print it in a different color, like orange, so that it stands out, kind of like this picture."
- What that means for the build:
  - Separate part (`handle`), orange wedge shape as in the picture, on the device's right side (the picture has it on the left; Joseph's words win).
  - Presses the bare switch stem (red cap removed). The click is the switch's own.
  - Rests in the out position by itself and returns there on release; must not rattle or hold the switch down.
  - Trapped between shell and lid when the case clips shut: no pin, screw or glue.
  - Checks to add: travel reaches the switch's click before the handle bottoms out, the handle clears the case through its whole swing, the return force brings it back out, and the hinge survives the bending.
  - No more measurements needed from Joseph for this (his call, 2026-12-05). Use what is measured: 11.9 switch body, 3.7 stem, stem top 8.8 and body top 4.8 above the board's bottom. Locate the handle from the switch body (the stem is in its centre), not from the board's end, so the photo-scaled `stem_offset` does not matter. Travel is not on the sketches (0.4, typical for this switch type), so give the handle more travel than the switch needs and let the switch itself be the stop.

### 2. Mic section in Teenage Engineering style
Bigger circles, and **not see-through**.

- Details from Joseph (2026-12-05, same EP-2350 "MIC FX" picture):
  - "The mic section should also look like this."
  - "Redo the front plate so that the 3d model has a very thin plate under the center holes."
  - "Make it look more like this please. Teenage engineering style is better."
- What that means for the build:
  - The grille is on the front plate (the lid face), as in the picture: a square grid of big round holes, with a border of shallow round dimples around it.
  - The centre holes are deep but closed at the bottom by a very thin printed plate, so nothing inside shows. The border dimples are shallow.
  - Two things the thin plate changes, to settle when building: (a) it is in front of the mic, so keep it as thin as prints reliably (one or two layers) and test that speech still records well; (b) the v1 lid's holes were the only vent over the Pi's processor, and closed holes pass no air, so heat needs another way out (hidden slots on the back or sides).

### 3. Whole body smaller and slimmer, Apple inspired

- Details from Joseph (2026-12-05):
  - "Make the body as slim as possible, apple style. This should speak for itself."
  - "Right now its very boxy, the pi is raised and overall it looks like an ugly brick."
  - "Curve the corners a bit (like teenage engineering)."
- What that means for the build:
  - Thickness is the first target (v1 is 38 mm). Every layer in the stack gets cut to what the parts need: the Pi sits as low as its underside allows (no raised pegs beyond the solder-joint clearance), and the lid is only as high as the tallest thing under it.
  - Footprint as tight as the Pi, the screen and the handle allow.
  - Corners slightly rounded, small radius like the MIC FX: crisp, not pill-shaped. Flat faces.
  - Research (2026-12-05, Joseph asked for more on Apple and Teenage Engineering):
    - The MIC FX (EP-2350) is listed at 88 × 56 × 16 mm, 100 g (one retailer; another gives a larger, probably boxed, size). That is almost exactly a Pi 4 board's outline (85 × 56). Its body in Joseph's picture has the same 88 : 56 ratio, so the picture can be scaled: about 0.087 mm per pixel.
    - Scaled off the picture, all approximate: hole pitch 4.0 (14 columns across 56), holes about 2.6–2.8 across, border dimples the same size and shallow, plan corner radius about 1, grey block 48 long and white block 40 (55 : 45) with a hairline seam between, four corner circles about 4.3 across with centres about 4 in from the edges, lever about 51 long and 12.5 proud at its fat end, tapering to nothing, side buttons about 4 proud.
    - Teenage Engineering rules to copy: everything on one grid pitch, edges and features line up with grid lines; near-sharp corners; flat faces; two flat colour blocks and one orange accent; small lower-case label; controls are simple extruded shapes on the sides.
    - Apple rules to copy: thinness reads from the side band, so break the back edge with a large chamfer or curve so the visible band is thinner than the body; one continuous outline with the same edge treatment all round; corners that ease into the straight (continuous curvature, a superellipse with exponent about 5) instead of a plain arc; seams as even hairlines; openings centred on the face they sit in; no visible fixings; vents hidden.
    - Where the two disagree (corner size), Joseph's words decide: "curve the corners a bit (like teenage engineering)", so small corners, eased the Apple way.
    - Limit: the MIC FX is 16 thick; this device cannot be, because the Pi's jacks alone are 17.5 above its board. The chamfered back is how it gets to look thinner than it measures.
  - What sets the minimum thickness: the Pi's USB/Ethernet jacks (17.5 above the board), and the screen (9.6 overall) wherever it sits over the Pi. The screen turned 90° over the port end (Joseph's earlier answer) keeps it off the tall stack.

### 4. The LCD screen holder is not oriented properly
The holder (`screen_retainer`) also does not fit the screen's hex standoffs ("hex nuts").

- Details from Joseph (2026-12-05, with IMG_2607, IMG_2605, IMG_2602):
  - "The bracket that was supposed to screw the screen in doesnt fit the hexagon nuts."
  - "I added the measurements in a previous chat, the holes in the 3d print are too small."
  - "Also the orientation doesnt fit properly. Look at the pics."
- What the pictures show:
  - IMG_2607, IMG_2602: the holder only goes on with its open end at the cable socket, and then it sits about 5 mm towards the cable. The board's two holes at the far end are bare past the holder's end bar, and the holder's corners are not over any hole.
  - Same pictures: the holder's side arms are not in the lid's latch walls, so nothing holds it.
  - The board's four holes have no standoffs in them: they would not go into the holder's sockets.
  - IMG_2605 (front): a black band shows all round the picture inside the window.
- Fixes to make:
  1. **Sockets bigger.** The standoff is 2.8 across flats (measured); the 3.0 socket printed too tight. New socket about 3.4 across flats with a chamfered mouth and three small crush ribs, so it takes the standoff by hand whatever the printer does to a small hole. Mouths not on the bed face.
  2. **Cable end corrected.** `screen.connector_side` moves to the end where the socket really is (the 4.8 margin end, opposite the row of eight pads). The holder's cable opening moves with it, so all four sockets land on the four holes.
  3. **Hole positions.** From IMG_2607 the hole centres are about 2.3–2.7 in from the board's edges, so the assumed 2.5 stays; the looser sockets cover the rest.
  4. **Latches reach.** Arms and latch walls are rebuilt around the corrected position, and `verify_fit.py` gets a check that every socket is over a board hole and every arm nub is in its window with the cable plugged in.
  5. **Window.** Sized to the lit picture, not the glass, so no black band shows (Joseph's earlier "no border, almost flush").
  6. Assembly order goes into `ASSEMBLY.md`: standoffs onto the board with the screen's four screws first, then push them into the holder, then click the holder into the lid.

### 5. Button goes on the top right
It is the walkie-talkie handle from item 1.

- Details from Joseph (2026-12-05):
  - "Button at the top right just means the actual switch needs to be placed there, because were switching from a button to a clamp (teenage engineering style)."
- What that means for the build:
  - The switch module moves inside the case to the top right (device held upright, looking at the front), behind the handle from item 1. Nothing of the button shows outside: no cap, no recess, no slot in the wall.
  - The v1 button mount (round recess, plunger slot, cap standing proud) is removed.
  - The switch's holder is placed from the handle: the handle's nose meets the stem, and the 3-pin plug and its wires have room behind.

### 6. One opening only: the Pi's USB-C
Fill the second opening next to it. It is not needed for this project. (Joseph calls it the micro-USB hole; on the Pi 4 that port is micro-HDMI, `micro_hdmi_0` in `dimensions.yaml`.)

- Details from Joseph (2026-12-05):
  - Confirmed: keep the USB-C opening, fill the micro-HDMI opening beside it. "Youre correct."
  - "I gave you the dimensions of the apple usbc cable didnt i?" Not found: no USB-C plug measurement is in the repo or in his messages in the earlier chats. Not needed: the opening (13.95 × 8.1) is sized for the largest grip the USB-C spec allows (12.35 × 6.5) plus 0.8 a side, so any compliant cable fits, and IMG_2605 shows his white cable plugged into the v1 print through it.
- What that means for the build:
  - Remove the `micro_hdmi_0` cut from the shell; that wall is solid there.
  - USB-C opening keeps its size. It is restyled only (clean rounded slot, centred on the Pi's socket).
  - If Joseph measures his cable's grip (width × height of the white plastic behind the metal tip), the opening can be tightened to it for a neater look.

## Research before building (2026-12-05, web)

Body research (MIC FX size, Apple and Teenage Engineering rules) is under item 3. The rest:

- **Switch (items 1, 5).** 12 × 12 tactile switches of this type (Omron B3F-4000 series as the reference) travel about 0.3 mm (+0.2 / −0.1) and take 1.3–2.6 N depending on the variant. The DIYables switch's own variant is unknown. Consequences:
  - The click is the switch's and it is small. A long lever divides it: at 6 : 1 the finger hardly feels it. Keep the ratio between finger and stem near 2–3 : 1.
  - The handle needs a hard stop on the case just after the click, so a hard squeeze lands on the case and not on the switch. (This replaces "let the switch itself be the stop" under item 1.)
  - Total finger travel = a short free travel against the return spring, then the click.
- **Printed springs and hinges (item 1).** Bending strain ≈ thickness × angle ÷ (2 × length). Printed PLA/ABS flexures are kept near or below 2 %; a study's PETG fold-over hinges broke in under 900 cycles. Consequences: no thin living hinge as the pivot. Use a real pivot (a pin on the handle, trapped between shell and lid, which is also what holds the handle in) and a long thin return spring bent well under 1 %, printed flat so the layers run along it.
- **Mic (item 2).** Listings for the Kinobo mini USB mic give 20 × 5 × 20 mm, 9 g (the YAML assumes 14 × 6 × 12). A solid plate in front of a mic works as a diaphragm: it passes sound best when thin, wider than the opening behind it, and with the air behind it not sealed in. No number was found for how much a one-layer printed plate takes off speech. Consequence: one-layer plate under the holes for the look, and one small pinhole (about 1.5 mm, phone style) close to the mic so recording does not depend on the plate. Joseph to confirm the pinhole is acceptable.
- **Heat (item 2).** A Pi 4 in a closed plastic case with no fan sits at the edge of throttling (82 °C in the official case in Jeff Geerling's test; "only just" clear after the firmware update). Vents alone do little without metal on the processor. Consequence: leave room for the CanaKit kit's stick-on heatsink on the processor, and give the air a path: slots low on the back and high on the back or top edge, so it rises through when the device is upright. The thermal check in `ASSEMBLY.md` step 8 still decides.
- **Screen (item 4).** Waveshare lists the module at 58.0 × 35.0 with a 30.6 × 40.8 picture; the hole spacing is only on its drawing image and was not retrievable. The photo estimate (2.3–2.7 in from the edges) stands.
- **Print fits (item 4, lid, handle).** Printed holes come out smaller than drawn; guides give 0.2–0.4 clearance and say to test at +0.1 steps. The 3.4 socket (0.3 a side) with crush ribs agrees. Spring arms last when printed lying in the bed plane, not standing up.
- **USB-C (item 6).** No published size for Apple's plug grip was found. The spec-maximum opening stands.

Sources: pluginboutique.com (EP-2350), teenage.engineering/guides/ep-2350, DigiKey and element14 listings for Omron B3F-4055, arxiv.org/pdf/1509.05394 (printed flexures), utw10945.utweb.utexas.edu 2016 "188 Balderrama Armendariz" (hinge endurance), Infineon AN557 (mic ports), core-electronics.com.au and desertcart (Kinobo), jeffgeerling.com 2019 (Pi 4 without a fan), hubs.com and qidi3d.com (snap fits and clearances), waveshare.com/2inch-LCD-Module.htm.

## Background from the earlier chats (2026-12-05)

Joseph's first, longer wording of the same request:

- Button: "the handle style of button", imitating the Teenage Engineering walkie-talkie mic. It only has to click the existing switch module. Joseph removes the round red cap, and a printed part lines up with the switch and presses it. "A satisfying click."
- Mic: on the right side, no cord.
- Style: every detail follows the Teenage Engineering look, the mic holes included.
- Screen: no border visible around the picture, "almost flush".
- Slim: "as slim as possible so it looks like an apple device, modern and sleek".

Joseph's two answers when asked:

- Screen placement: turned 90°, across the top of the device (the option that makes the case thinnest).
- CAD tool: keep the Python (CadQuery) model. SolidWorks is not on this Mac.

Reference material:

- Joseph's style reference is the Teenage Engineering EP-2350 "MIC FX" image.
- The six photos of the v1 print are `~/Downloads/IMG_2602.HEIC` to `IMG_2607.HEIC`. They are not in the repo yet.
- An earlier, unbuilt plan is at `~/.claude/plans/effervescent-strolling-steele.md`. It was written before Joseph's item-by-item details, so those details win wherever they differ.

## Findings so far (from the print photos, not yet acted on)

- **Screen holder, item 4:** `screen.connector_side` in `dimensions.yaml` says the cable socket is at the pin-label end of the board. The photos of the back show it at the other end (the 4.8 mm margin end). So the holder's cable cut is at the wrong end. Turned round to make the cable fit, the holder sits about 4.7 mm along from where the board's holes are, and its end hangs past the board (IMG_2602, IMG_2607).
- **Hole spacing:** the holder assumes the screen's holes are 2.5 mm in from each edge. That number was never measured. Joseph to measure centre to centre both ways.
- **Mic:** the Kinobo mic is a flat round disc, wider than the 14 mm the YAML assumes (IMG_2603). Not measured.
