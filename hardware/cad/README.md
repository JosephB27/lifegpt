# CAD: case v1 (CadQuery)

```bash
pip install cadquery pyyaml numpy-stl matplotlib
python3 case.py            # -> out/*.stl + out/*.step (+ dimension report and warnings)
python3 case.py --check    # report + warnings only
python3 case.py --only lid
python3 render_preview.py  # -> out/previews/*.png (rough shaded previews)
```

Every dimension comes from `../dimensions.yaml`. Edit that file, not the script.

## Parts

| File | What | Size (current) |
|---|---|---|
| `bottom_shell` | Pi tray (93.7 × 62.7 zone + 36 mm port bay), 4 Pi standoffs with M2.5 inserts, USB-C + micro-HDMI-0 openings, SSD cable slot, mic grille, back + floor vents, 4 corner bosses | 134.5 × 67.5 × 17 |
| `lid` | glass window (glass flush), screen locating rim, screw-head relief, 2 retainer bosses, CanaKit-style fan holder (frame, 4 × 12.4 × 3.2 snap clips with inner hinge notch + hook, R2.6 corner holes, round-hole grille), 5.4 square button hole + slide-in PCB rails, alignment lip, 4 corner screw columns | 134.5 × 67.5 × 23 |
| `screen_retainer` | plate with 4 hex sockets (3.0 AF × 3.0 deep) + screw holes, cable notch, 2 tabs | 58 × 55.8 × 4.6 |
| `coupon_button` | holes 5.2 / 5.4 / 5.6 | 36 × 14 × 2 |
| `coupon_hex` | sockets 2.9 / 3.0 / 3.1 | 30 × 12 × 4.6 |
| `coupon_screen` | the lid cut down to the screen area | 70 × 47 × 4.8 |

## Z stack (from the Pi PCB bottom, z = 0)

```
40.0  button cap top
33.0  LID OUTER FACE  (glass face, cap base)
31.0  skin underside (skin 2.0)
30.6  screen PCB front   (33.0 − glass 2.4, assumed)
29.2  screen PCB back
26.1  button PCB bottom  (33.0 − 6.9, measured)
24.2  retainer top       (standoff tips 3.0 into the sockets)
22.5  fan frame bottom   (fan 7.0 assumed + hook 1.2 + 0.3)
19.6  retainer bottom
17.5  USB stack top      (2.1 mm clearance under the retainer)
12.0  lid / shell split
 0.0  Pi PCB bottom
-3.0  floor top          (standoffs 3.0)
-5.0  floor bottom
```

## Known issues / TODO

- **Warning: screw heads.** With the assumed glass thickness 2.4 and measured head height 2.8, the screen's corner screw heads reach the outer face, so they get through-holes. Measure `glass_thickness`. If it's ≥ 3.1 the heads hide behind the skin automatically.
- The previews are rough (matplotlib, no depth sorting). Open the STEP files in FreeCAD/Fusion/Onshape for a real look.
- Fan clip stiffness is untested. If they won't flex in PETG, reduce `clip_thickness` locally to ~1.6 at the hinge (the notch is already there) or lengthen the clip.
- Port positions are datasheet-nominal. Print the shell and test-fit the Pi before the lid.
- No battery yet (v2: X728 HAT + 2× 18650 adds roughly 20–25 mm height or a side bay).
