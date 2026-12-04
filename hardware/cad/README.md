# CAD: case v1 (CadQuery)

```bash
pip install cadquery pyyaml
python3 case.py            # -> out/*.stl + out/*.step (+ dimension report and warnings)
python3 case.py --check    # report + warnings only
python3 case.py --only lid
python3 verify_fit.py      # solids: nothing overlaps, the Pi drops in, the frame and the lid click in and are held (~20 s)
python3 make_plate.py      # -> out/lifegpt_case_plate.3mf: all 10 parts on one 256 x 256 plate (Bambu Lab P1S), each in its
                           #    print orientation. --only case / coupons, --bed X Y for another printer
python3 render_preview.py  # -> out/previews/*.png. `assembled` / `upright` = closed case with screen and button stand-ins,
                           #    `power_side` = with the power plug in, `power_port` = the USB-C opening square on
```

Every dimension comes from `../dimensions.yaml`. Edit that file, not the script.

## Parts

| File | What | Size (current) |
|---|---|---|
| `bottom_shell` | Pi tray (93.7 × 62.7 zone + 36 mm port bay), 4 Pi standoffs each with a Ø2.4 peg for the board's hole, USB-C power opening 13.95 × 8.1 (flared, rounded) + micro-HDMI-0 opening, SSD cable slot, mic grille, back + floor vents, 4 catch pockets in the end walls for the lid's tongues, side button: lower half of the round recess, plunger slot open at the wall's top edge, cradle for its PCB (2 ribs, seat, back post) | 134.5 × 67.5 × 17 |
| `lid` | glass window (glass flush), screen locating rim, screw-head reliefs, relief over the screen's circuit strip, 2 pads on the screen PCB's front, 2 latch walls with windows for the frame's nubs, round-hole vent grille over the SoC, upper half of the button recess, hold-down rib for the button PCB, alignment lip (gap at the button), 4 snap tongues on the end walls, 4 fins that hold the Pi down, coin slot at the SD end | 134.5 × 67.5 × 31.2 (tongues reach 10.2 below the split) |
| `screen_retainer` | the screen frame: 4 blind hex sockets (3.0 AF × 3.0 deep, Ø1.6 poke-out hole), cable cut, 2 spring arms with a nub on each long side | 58.3 × 47.0 × 4.6 |
| `coupon_button` | strip of wall (1.3 thick, as in front of the switch) with plunger slots 8.0 / 8.4 / 8.8 | 42 × 8 × 12 |
| `coupon_button_mount` | the piece of the shell that holds the button: wall, recess, slot, ribs, seat, back post | 25.7 × 19.1 × 17 |
| `coupon_hex` | sockets 2.9 / 3.0 / 3.1 | 30 × 12 × 4.6 |
| `coupon_screen` | the lid cut down to the screen area, latch walls included: test it with `screen_retainer` | 70.3 × 55.2 × 13.4 |
| `coupon_usbc` | the shell's corner at the USB-C opening, with one standoff and peg | 27.9 × 13.3 × 17 |
| `coupon_snap_lid`, `coupon_snap_shell` | one corner of the lid with one tongue, and the shell corner it clicks into | 12 × 24.8 × 31.2 / 17 |

No fan in v1: `canakit_fan.fitted: false` in the YAML. Set it to `true` and the lid also gets the CanaKit-style holder around the grille (frame, 4 × 12.4 × 3.2 snap clips with inner hinge notch + hook, R2.6 corner holes).

## Z stack (from the Pi PCB bottom, z = 0)

```
33.0  LID OUTER FACE  (glass face)
31.0  skin underside (skin 2.0; 0.6 left over the screen's circuit strip)
30.1  screen PCB front   (33.0 − glass 2.9; screw heads 1.4 above it, in blind reliefs)
28.7  screen PCB back
26.4  frame top          (standoffs 5.3, tips 3.0 into the sockets)
22.5  fan frame bottom   (only with the fan fitted: fan 7.0 assumed + hook 1.2 + 0.3)
21.8  frame bottom       (its nubs sit on the lid's bars)
21.6  top of the bars in the lid's latch walls (0.2 play)
19.6  bottom of the latch walls
17.5  USB stack top      (2.1 mm clearance under the latch walls)
16.65 top of the lid's block around the button recess (sloped at 45° above, for printing)
13.8  button PCB top edge (lid rib 0.3 above it)
12.0  lid / shell split  = open top of the plunger slot
 8.3  bump on the lid's tongues, 0.9 under a 2.8 lip in the shell's end walls
 7.8  button stem centre (12.0 − 8.4 / 2)
 3.6  bottom of the plunger slot
 3.2  centre of the USB-C opening (−0.85..7.25)
 2.6  top of the pegs    (1.2 above the Pi PCB top, 1.4)
 1.8  button PCB lower edge, on the seat
 0.0  Pi PCB bottom
-3.0  floor top          (standoffs 3.0)
-5.0  floor bottom
```

## No screws

Nothing in the case is screwed or glued (Joseph, 2026-12-04: no heat-set inserts, no screws besides the screen's own four). Every number below is `assumed` until the coupons are printed.

| Joint | How it holds | Undo |
|---|---|---|
| Screen → frame | the screen's 4 hex standoffs (2.8 AF) push into blind sockets (3.0 AF × 3.0) in the frame's corners; the screen's own screws hold the standoffs to its PCB | pin through the Ø1.6 hole in each socket floor |
| Frame → lid | 2 spring arms per long side (14 × 1.6, a 1.5 slot behind them), each with a nub 1.2 proud: 45° on top, flat underneath. Pressed in, the nubs pass a 2.0 bar in the lid's latch wall and spring out into the window above it, 0.9 over the bar with 0.2 play. The screen is then held between the lid (glass in the window, 2 pads on the PCB front, rim stops on the frame) and the frame | squeeze the two nubs of one side in through the windows |
| Lid → shell | 4 tongues on the end walls (12 × 2.2, 22.7 from root to bump, 0.6 gap to the wall), bump 1.5 at z 8.3, 0.9 under a 2.8 lip. Catch face 45°, so it pulls off by hand | coin slot 14 × 1.6 in the seam at the SD end |
| Pi → shell | 4 Ø2.4 pegs through the board's Ø2.7 holes; 4 fins on the lid's long walls end 0.3 above the board, 1.0 in from its edge | lid off, lift |

Strain when clicking: tongues 0.6 % (they print standing, so the bend is across the layers: the weak way), frame arms 1.6 % (flat on the bed, the strong way). PETG takes about 2–3 % along the layers.

## USB-C power

The Pi's socket ends 1.2 past the board edge (`usb_c_power.overhang`, assumed), which is 4.55 behind the front wall's outer face. A USB-C plug's metal tip is 6.65 long, so the plug's grip has to go 4.05 into the wall for the plug to seat. The opening is therefore sized for the grip, not the tip: 13.95 × 8.1 with r 2.0 corners and a 0.8 flare outside = the largest grip the USB-C spec allows (12.35 × 6.5) + 0.8 per side. Centre 17.95 from the SD end, 8.2 up from the bottom. Before this it was 12.0 × 7.0, which stops such a grip at the wall.

`--check` warns when the grip has under 0.3 per side in the opening (the plug would then stop short of the socket), and when a tongue, fin or latch wall shares space with the Pi, its jacks, the screen or the plug. Those are box checks. `verify_fit.py` does it with the real solids: it intersects the three printed parts with each other and with stand-ins for the Pi (board, jacks, header, sockets, SD card), the plug's grip and the screen, then slides the Pi, the frame and the lid in step by step and reports anything that touches besides the catches. It cannot tell whether a snap is too stiff or too loose: that is what the coupons are for.

## Side button

Push-to-talk style, on the back wall (GPIO side) at x = 103, in the port bay between the Ethernet jack and the end wall. `case_v1.button_mount` in the YAML sets `wall` (back / front / left / right), `along` and `flip`; `--check` lists what the button runs into anywhere else.

```
depth in from the wall's outer face
-3.9  cap top (cap is 7.0 tall, so 3.9 stands proud)
 0.0  OUTER FACE
 1.1  underside of the cap's round head (boss 2.0 long, assumed)
 3.1  cap base = `button_mount.recess`
 3.6  recess floor (press travel 0.4 + 0.1)
 4.9  back of the plate the plunger passes through (1.3 thick, slot 8.4)
 5.2  switch body top   (10.0 − 4.8)
 8.6  button PCB front  (10.0 − 1.4)
10.0  button PCB back   (3.1 + the measured 6.9)
12.1  back of the post that takes the press
```

The PCB stands on edge, switch side out, header toward the Pi. The cap's round head (13 across, assumed) sits in a 14.5 round recess, half in the shell and half in the lid. Behind the recess the wall is a block 4.9 thick, and the plunger passes through its last 1.3 in a round-bottomed slot that is open at the shell's top edge. So the PCB drops straight down between two ribs that hold the switch body, onto a seat, with the plunger in the slot, and a post behind the middle of the board takes the press. The lid's rib holds the board down and its half of the block closes the recess. The cap pushes on from outside and its head hides the slot.

Why a recess: the header pins lie 6.0 above the board's back and a Dupont plug on them reaches 6.95, level with the cap base (6.9). With the cap base flush with the outer face, as Joseph's note asks, the plug would lie inside the wall. `recess: 3.1` leaves it 0.65 clear. `recess: 0` builds the flush version and `--check` reports the plug.

Not built ("option B"): a 5.4 square hole in a web thinned to ~1.4 that the cap's boss passes through, whole head proud, with a channel in the wall for the plug. It needs the boss length measured (≥ ~1.9).

## Known issues / TODO

- **Button: what is still assumed.** Board width 12.0, switch 1 mm in from the far end, cap head 13.0, boss 2.0, plunger collar 7.0, header pins 6.0 above the board's back, back of the board flat in the middle (`docs/OPEN_QUESTIONS.md` #11, #12, #27). Print `coupon_button` and `coupon_button_mount` before the shell.
- **Button: two departures from Joseph's notes** (#28): round 8.4 slot where the note says 5.4 square, cap base 3.1 behind the face where the note says flush.
- The cap stands 3.9 out of the side, so the case is 71.4 across at the button. A guard rib either side is not modelled.
- The lid's alignment lip covers the top 2 mm (z 10–12) of the SSD cable slot.

- **Screen: what is still assumed.** Screw heads 1.4 above the PCB front (Joseph's 2.8 read as from the board's bottom, #1), glass height 35.2, hole positions, the 0.8 step down to the circuit strip (#29). If the heads really are 2.8 above the front they are 0.1 from the lid face: set `screen.screw_head_height: 2.8` and `--check` brings the through-holes back.
- The previews are flat-shaded. Open the STEP files in FreeCAD/Fusion/Onshape for a real look.
- Cooling without the fan is untested: kit heatsink, floor vents under the Pi, back-wall vents, lid grille over the SoC. Run the thermal check (ASSEMBLY.md step 8) in the closed case.
- With the fan fitted: clip stiffness is untested. If they won't flex in PETG, reduce `clip_thickness` locally to ~1.6 at the hinge (the notch is already there) or lengthen the clip.
- Port positions are datasheet-nominal. Print `coupon_usbc`, then the shell, and test-fit the Pi before the lid.
- The micro-HDMI opening (11 × 8) was left as it was: a plug's grip will not go through it. Setup over HDMI needs the lid off and the Pi lifted, or use SSH.
- The microSD slot is covered by the left end wall. The card goes in before the Pi does.
- No battery yet (v2: X728 HAT + 2× 18650 adds roughly 20–25 mm height or a side bay).
