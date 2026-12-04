# Measurements: Joseph's notes (Dec 3–4, 2026)

Raw notes kept close to verbatim, with how each one is used. Numbers live in `hardware/dimensions.yaml`.

## Screen: Waveshare 2inch LCD Module

> "If you're looking at the side view, the board only is 1.4 mm."

→ `screen.pcb_thickness = 1.4` (measured)

> "Create a space in the 3D model for the screen to be flush. The total height from the board to the top of the screw is 2.8 mm, and the screws are in each of the corners. Make sure it's just the screen that's flush with the bottom."

→ Only the glass is flush with the lid's outer face (the bed side when printed face-down). Screw heads, PCB and flex sit in a stepped pocket. `screen.screw_head_height = 1.4` above the PCB's front face: the 2.8 is read as taken from the board's bottom face (2.8 − 1.4 board), because the side photo below shows the heads far lower than the glass. Until the sketch arrived the 2.8 was used as the height above the front face, which put the heads through the lid.

> "The actual screen is 44 mm wide. It says 47.8 mm, but that includes this other circuit part. The screen itself is aligned on the right side, and it is 44 mm wide. The height is essentially flush, and it is also offset. The screen starts offset from the right edge by 4.8 mm."

→ `glass_width = 44.0`, `glass_offset_from_right_edge = 4.8` (measured). Glass height assumed 35.2 (≈ the 35.6 PCB height), offsets to confirm. The "other circuit part" is a taped strip 3.8 wide on the left of the glass (`panel_length = 47.8`); the lid skin is thinned over it.

> "These screws are hexagons. From one edge of the hexagon to another, it's 2.8 mm. Every side is congruent. If we can find a way to wedge those into a small indent, we can screw the screen right into there. We have the screws already."
> "Assume the hex piece is around 0.5–1 cm."

→ `hex_standoff.across_flats = 2.8` (measured), across corners 3.23 (derived), `length = 5.3` (from the side sketch below: 9.6 − 4.3). Hex sockets printed at 3.0 across flats (push fit, anti-rotation), 3.0 deep, flats parallel to the PCB long edge. Test with `coupon_hex` (2.9 / 3.0 / 3.1).

Interpretation in v1 CAD: the hex pieces are standoffs on the back of the screen PCB, held on by the screen's own four screws. Their tips push into blind hex sockets in the corners of the screen frame (`screen_retainer`), and the frame clicks into the lid. See "No screws" below. Until Dec 4 the frame was a plate screwed to two heat-set bosses in the lid.

## Button: DIYables Button Module

> "The cap should be the only thing sticking out of the 3D model. The clearance of the hole should be 5.4 mm because the cap is basically square, and that's its length and width. That way, it can snap onto the actual clicker part."

→ `button.cap_size = 5.4`. The photos below show what this is: the cap has a round head (~13 across) with a 5.4 × 5.4 square boss under it, and the boss is what snaps onto the stem. A 5.4 hole in the wall cannot work as written: see "What the photos changed".

> "Once the button is on, the total height of everything becomes 13.9, but that's kind of irrelevant. The real part is that we're getting 6.9 mm between the bottom of the board and the base of the cap when the cap is flushed onto the button."

→ `button.pcb_bottom_to_cap_base = 6.9` (critical), `pcb_bottom_to_cap_top = 13.9` (reference). In CAD the cap base is level with the floor of a round recess, 3.1 behind the wall's outer face, and the PCB's back is 6.9 behind that (10.0 from the face). 3.9 of the 7.0 mm cap stands proud.

## Sketches and photos (taken Dec 3, sent Dec 4)

| Photo | Shows |
|---|---|
| [measure_screen_front.jpg](images/measure_screen_front.jpg) | screen sketch + the module from the front |
| [measure_screen_side.jpg](images/measure_screen_side.jpg) | same sketch + the module on its long edge |
| [measure_button_cap_on.jpg](images/measure_button_cap_on.jpg) | button sketch + the module from above, cap on |
| [measure_button_cap_off.jpg](images/measure_button_cap_off.jpg) | same, cap off: switch, stem, header, VCC / OUT / GND print |
| [measure_button_side.jpg](images/measure_button_side.jpg) | same sketch + the module from the side, cap beside it |

Numbers written on the sketches (`measured`):

| Part | On the sketch | In the YAML |
|---|---|---|
| Screen | 58.3 long, 35.6 wide | `pcb_length`, `pcb_width` (Waveshare: 58.0 × 35.0) |
| Screen | "Screen" 47.8, starting 4.8 from the right edge | `panel_length`; the glass stays 44.0 per the note above |
| Screen | hex 2.8 | `hex_standoff.across_flats` |
| Screen, side | "1.4 board only" | `pcb_thickness` |
| Screen, side | 4.3 board bottom → glass top | `board_bottom_to_glass_top` → `glass_thickness = 2.9` (was assumed 2.4) |
| Screen, side | 9.6 overall | `overall_height` → `hex_standoff.length = 5.3` (was assumed 8.0) |
| Button, top | 25.9 with the header pins, 19.8 board | `length_with_pins`, `pcb_length` (was assumed 24) |
| Button, top | 11.9 switch body, 3.7 square stem | `switch_body_size` (was assumed 6.0), `stem_size` |
| Button, side | 1.4 board, 4.8 to the switch body top, 8.8 to the stem top | `pcb_thickness`, `switch_body_top_from_pcb_bottom`, `stem_top_from_pcb_bottom` |
| Button, side | "6." at the header (second digit unclear) | `header_top_from_pcb_bottom = 6.0` |

Scaled off the photos, so `assumed` until Joseph measures them: button board 12.0 wide, switch ~1 mm in from the end away from the header, cap head ~13 across, cap boss ~2.0 long, plunger collar ~7 across, PH2.0 socket ~5.3 tall, the taped strip ~0.8 below the glass face.

### What the photos changed

1. **Button board.** 19.8 × 12 with a 12 × 12 switch that covers it, not 24 × 15 with a 6 × 6 switch. There is no bare board at the ends for grooved posts to hold, so the mount is now two ribs beside the switch body, a seat under the board's lower edge and a post behind it.
2. **Button hole.** The 5.4 square boss sits 6.9–8.9 above the board's back and stays outside the case. What passes through the case is the round plunger collar (~7 across), so the hole is an 8.4 round-bottomed slot, hidden under the cap's head.
3. **Button depth.** The header pins are 6.0 above the board's back and the Dupont plug on them reaches 6.95, level with the cap base (6.9). With the cap base flush with the outer face the plug would lie inside the wall. The cap now sits in a recess 3.1 deep (`button_mount.recess`), which also takes 3.1 off how far it sticks out.
4. **Screen.** Real board size, glass 2.9 thick, standoffs 5.3, screw heads below the lid skin, a relief over the circuit strip. The lid height did not change.

Items 2 and 3 depart from Joseph's notes above. They are open question 28.

## No screws, and the power port (Dec 4)

> "You haven't modeled anywhere for the USB-C power cord to connect to the Raspberry Pi, please do that. The other I/O can be left but the USB-C at least needs to be exposed."

→ There was an opening, 12.0 × 7.0, but it only cleared the plug's metal tip. The socket's mouth is 4.55 behind the wall's outer face and the tip is 6.65 long, so the plug's grip has to go 4.05 into the wall, and a grip is up to 12.35 × 6.5. The opening is now 13.95 × 8.1 with rounded corners and a flare (`raspberry_pi_4b.ports.usb_c_power`). Not measured: the CanaKit plug's grip and how far the socket stands past the board edge (assumed 1.2). The other openings were left alone.

> "The problem here is that you're assuming that I have screws, but I don't. We need to build it so that this 3D model can click into itself from just the 3D print. Essentially, what we have to do is build a frame for the LCD screen that can fit the screws so that the hex nuts, we can just push them into a hole, and then you have the measurements for them. They need to be able to push into corner holes, and that way we can screw them in. I don't have any heat sets, and I don't have any extra screws. I have the four screws from the screen. They'll go into its bracket, and then you need to make sure that the bracket can affix onto the main front part of this 3D model using only whatever 3D-printed stuff, basically only 3D-printed components."

→ `case_v1.fasteners`: none. Three joints changed, all `assumed` until their coupons are printed:

| Was | Now |
|---|---|
| Retainer plate screwed to 2 heat-set bosses in the lid | Frame with 4 corner hex sockets the standoffs push into; 2 spring arms per long side click into latch walls in the lid (`screen_latch`) |
| Lid on 4 corner columns, M2.5 × 8 into inserts | 4 tongues on the lid's end walls click under a lip in the shell; coin slot to open (`lid_snap`, `pry_notch`) |
| Pi on 4 standoffs with inserts, M2.5 × 6 | 4 pegs through the Pi's holes; 4 lid fins just above the board keep it on them (`locating_peg`, `pi_hold_down`) |

The only screws in the build are the screen's own four, and they stay where Waveshare put them.

## Raspberry Pi 4 + CanaKit fan

> "The Pi is a standard Pi 4. It has a CanaKit fan that is 29.8 mm in length and width."

→ `canakit_fan.size = 29.8` (measured)

> "Pieces that are 12.4 mm wide and about 3.2 mm thick, with a little hinge on the inside so they can snap in. They're centered around a border that goes around the entire CanaKit fan. Small corner holes with a radius of about 2.6 mm that the corner holders of the fan sit inside. It goes right above the CPU."

→ `holder.clip_width = 12.4`, `clip_thickness = 3.2`, 4 clips (one centred per side), inward hinge/hook. `corner_hole_radius = 2.6` (Ø5.2), at the 24 mm fan-hole pitch (assumed, standard for 30 mm fans). Centred over the SoC (position assumed).

> "For all the other cutouts, find a standard Pi holder. If you prefer not to make a base, make something we can print over, as long as it has a length of 93.7 mm and a width of 62.7."

→ `tray_pocket = 93.7 × 62.7` (measured). v1 uses one integrated bottom shell with standoffs and port cutouts taken from the official Pi 4 mechanical drawing.

## Not yet measured

See `docs/OPEN_QUESTIONS.md`.
