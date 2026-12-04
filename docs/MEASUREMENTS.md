# Measurements: Joseph's notes (Dec 3–4, 2026)

Raw notes kept close to verbatim, with how each one is used. Numbers live in `hardware/dimensions.yaml`.

## Screen: Waveshare 2inch LCD Module

> "If you're looking at the side view, the board only is 1.4 mm."

→ `screen.pcb_thickness = 1.4` (measured)

> "Create a space in the 3D model for the screen to be flush. The total height from the board to the top of the screw is 2.8 mm, and the screws are in each of the corners. Make sure it's just the screen that's flush with the bottom."

→ `screen.screw_head_height = 2.8`. Only the glass is flush with the lid's outer face (the bed side when printed face-down). Screw heads, PCB and flex sit in a stepped pocket. **Open issue:** if the glass is thinner than 2.8 mm (assumed 2.4), the screw heads would reach past the glass face. `case.py` warns and cuts through-holes until `glass_thickness` is measured.

> "The actual screen is 44 mm wide. It says 47.8 mm, but that includes this other circuit part. The screen itself is aligned on the right side, and it is 44 mm wide. The height is essentially flush, and it is also offset. The screen starts offset from the right edge by 4.8 mm."

→ `glass_width = 44.0`, `glass_offset_from_right_edge = 4.8` (measured). Glass height assumed 34.6 (≈ the 35.0 PCB height), offsets to confirm.

> "These screws are hexagons. From one edge of the hexagon to another, it's 2.8 mm. Every side is congruent. If we can find a way to wedge those into a small indent, we can screw the screen right into there. We have the screws already."
> "Assume the hex piece is around 0.5–1 cm."

→ `hex_standoff.across_flats = 2.8` (measured), across corners 3.23 (derived), `length = 8.0` (assumed, range 5–10). Hex sockets printed at 3.0 across flats (snug, anti-rotation), 3.0 deep, flats parallel to the PCB long edge. Test with `coupon_hex` (2.9 / 3.0 / 3.1).

Interpretation in v1 CAD: the hex pieces are standoffs on the back of the screen PCB. Their tips drop into hex sockets in `screen_retainer`, and screws go through the retainer into the standoffs. The retainer screws to two heat-set bosses in the lid.

## Button: DIYables Button Module

> "The cap should be the only thing sticking out of the 3D model. The clearance of the hole should be 5.4 mm because the cap is basically square, and that's its length and width. That way, it can snap onto the actual clicker part."

→ `button.cap_size = 5.4`, `button.hole_size = 5.4` (square). Test with `coupon_button` (5.2 / 5.4 / 5.6).

> "Once the button is on, the total height of everything becomes 13.9, but that's kind of irrelevant. The real part is that we're getting 6.9 mm between the bottom of the board and the base of the cap when the cap is flushed onto the button."

→ `button.pcb_bottom_to_cap_base = 6.9` (critical), `pcb_bottom_to_cap_top = 13.9` (reference). In CAD, the button PCB bottom sits 6.9 below the outer face, so the cap base is flush with the face and the whole 7.0 mm cap stands proud.

## Raspberry Pi 4 + CanaKit fan

> "The Pi is a standard Pi 4. It has a CanaKit fan that is 29.8 mm in length and width."

→ `canakit_fan.size = 29.8` (measured)

> "Pieces that are 12.4 mm wide and about 3.2 mm thick, with a little hinge on the inside so they can snap in. They're centered around a border that goes around the entire CanaKit fan. Small corner holes with a radius of about 2.6 mm that the corner holders of the fan sit inside. It goes right above the CPU."

→ `holder.clip_width = 12.4`, `clip_thickness = 3.2`, 4 clips (one centred per side), inward hinge/hook. `corner_hole_radius = 2.6` (Ø5.2), at the 24 mm fan-hole pitch (assumed, standard for 30 mm fans). Centred over the SoC (position assumed).

> "For all the other cutouts, find a standard Pi holder. If you prefer not to make a base, make something we can print over, as long as it has a length of 93.7 mm and a width of 62.7."

→ `tray_pocket = 93.7 × 62.7` (measured). v1 uses one integrated bottom shell with standoffs and port cutouts taken from the official Pi 4 mechanical drawing.

## Not yet measured

See `docs/OPEN_QUESTIONS.md`.
