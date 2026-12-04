# CAD: case v1 (CadQuery)

```bash
pip install cadquery pyyaml
python3 case.py            # -> out/*.stl + out/*.step (+ dimension report and warnings)
python3 case.py --check    # report + warnings only
python3 case.py --only lid
python3 render_preview.py  # -> out/previews/*.png. `assembled` / `upright` = closed case with screen and button stand-ins
```

Every dimension comes from `../dimensions.yaml`. Edit that file, not the script.

## Parts

| File | What | Size (current) |
|---|---|---|
| `bottom_shell` | Pi tray (93.7 × 62.7 zone + 36 mm port bay), 4 Pi standoffs with M2.5 inserts, USB-C + micro-HDMI-0 openings, SSD cable slot, mic grille, back + floor vents, 4 corner bosses, side button: 5.4 notch in the back wall's top edge + 2 grooved posts for its PCB | 134.5 × 67.5 × 21.8 (wall top at 17, one button post stands 4.8 higher) |
| `lid` | glass window (glass flush), screen locating rim, screw-head relief, 2 retainer bosses, round-hole vent grille over the SoC, hold-down rib for the button PCB, alignment lip (gap at the button), 4 corner screw columns | 134.5 × 67.5 × 23 |
| `screen_retainer` | plate with 4 hex sockets (3.0 AF × 3.0 deep) + screw holes, cable notch, 2 tabs | 58 × 55.8 × 4.6 |
| `coupon_button` | strip of wall (1.5 thick, as in front of the switch) with notches 5.2 / 5.4 / 5.6 | 36 × 8 × 12 |
| `coupon_button_mount` | the piece of the shell that holds the button: wall, notch, both posts | 36 × 12.3 × 21.8 |
| `coupon_hex` | sockets 2.9 / 3.0 / 3.1 | 30 × 12 × 4.6 |
| `coupon_screen` | the lid cut down to the screen area | 70 × 47 × 4.8 |

No fan in v1: `canakit_fan.fitted: false` in the YAML. Set it to `true` and the lid also gets the CanaKit-style holder around the grille (frame, 4 × 12.4 × 3.2 snap clips with inner hinge notch + hook, R2.6 corner holes).

## Z stack (from the Pi PCB bottom, z = 0)

```
33.0  LID OUTER FACE  (glass face)
31.0  skin underside (skin 2.0)
30.6  screen PCB front   (33.0 − glass 2.4, assumed)
29.2  screen PCB back
24.2  retainer top       (standoff tips 3.0 into the sockets)
22.5  fan frame bottom   (only with the fan fitted: fan 7.0 assumed + hook 1.2 + 0.3)
19.6  retainer bottom
17.5  USB stack top      (2.1 mm clearance under the retainer)
16.8  button PCB top edge (lid rib 0.3 above it)
12.0  lid / shell split  = top of the button hole
 9.3  button stem centre (12.0 − 5.4 / 2)
 6.6  bottom of the button hole
 1.8  button PCB lower edge, on the post seats
 0.0  Pi PCB bottom
-3.0  floor top          (standoffs 3.0)
-5.0  floor bottom
```

## Side button

Push-to-talk style, on the back wall (GPIO side) at x = 103, in the port bay between the Ethernet jack and the corner boss. `case_v1.button_mount` in the YAML sets `wall` (back / front / left / right), `along` and `flip`; `--check` lists what the button runs into anywhere else.

```
depth in from the wall's outer face (measured 6.9 sets all of it)
-7.0  cap top (the whole cap stands proud)
 0.0  OUTER FACE = cap base
 1.5  wall left in front of the switch body (wall is 2.4 elsewhere)
 1.8  switch body top   (6.9 − 5.1, assumed)
 5.3  button PCB front  (6.9 − 1.6)
 6.9  button PCB back
 8.4  back of the posts (lips 1.4 behind the PCB take the press)
```

The PCB stands on edge, switch side out. The hole is an open notch in the shell wall's top edge, so the PCB drops straight down into the posts with the stem in the notch, and the lid's edge closes the notch into the square hole. The header end is toward the Pi, and its post only holds the PCB corner below the plug.

## Known issues / TODO

- **Button PCB is assumed** (24 × 15, stem in the middle, header on a short end, plug lying on the switch side). With the plug on the back of the PCB it runs into the Ethernet jack, and `--check` says so: set `button.header_side: back` and move or flip the button. Print `coupon_button_mount` before the shell.
- The cap stands 7.0 out of the side, so the case is 74.5 across at the button and it gets pressed in a pocket or bag. A guard rib either side, or a recess, is not modelled.
- The lid's alignment lip covers the top 2 mm (z 10–12) of the SSD cable slot.

- **Warning: screw heads.** With the assumed glass thickness 2.4 and measured head height 2.8, the screen's corner screw heads reach the outer face, so they get through-holes. Measure `glass_thickness`. If it's ≥ 3.1 the heads hide behind the skin automatically.
- The previews are flat-shaded. Open the STEP files in FreeCAD/Fusion/Onshape for a real look.
- Cooling without the fan is untested: kit heatsink, floor vents under the Pi, back-wall vents, lid grille over the SoC. Run the thermal check (ASSEMBLY.md step 7) in the closed case.
- With the fan fitted: clip stiffness is untested. If they won't flex in PETG, reduce `clip_thickness` locally to ~1.6 at the hinge (the notch is already there) or lengthen the clip.
- Port positions are datasheet-nominal. Print the shell and test-fit the Pi before the lid.
- No battery yet (v2: X728 HAT + 2× 18650 adds roughly 20–25 mm height or a side bay).
