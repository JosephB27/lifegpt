# Print + assembly: case v1

## Print settings

| Setting | Value |
|---|---|
| Material | PETG (or ASA). Not PLA: it softens ~55–60 °C |
| Nozzle / layer | 0.4 / 0.2 mm (0.12 mm for the coupons and the lid's first 2 mm if you want a crisp glass edge) |
| Walls | 4–6 perimeters (2.4 mm walls are solid) |
| Infill | 20–25 % gyroid |
| Supports | none expected. Check the port openings and SSD slot bridges in the slicer |

| Part | Orientation | Notes |
|---|---|---|
| `lid` | **face-down** (outer face on the bed) | Makes the glass-flush surface perfectly flat. With the fan holder turned on, its clips print vertically (layer lines along their length), so they flex instead of snapping |
| `bottom_shell` | floor on the bed | |
| `screen_retainer` | hex sockets facing up | Sockets print as clean hexes |
| coupons | flat | Print these first |

## Print order

1. `coupon_button`: find the hole (1 notch = 5.2, 2 = 5.4, 3 = 5.6) where the cap moves freely without wobble, then set `button.hole_size`.
2. `coupon_hex`: find the socket (1 notch = 2.9, 2 = 3.0, 3 = 3.1) where the hex standoff pushes in snug and can't turn, then set `screen.hex_socket.across_flats`.
3. `coupon_screen`: drop the screen in face-down. The glass should sit flush with the coupon face, with no rocking. Adjust `glass_*` values.
4. `screen_retainer`, then `lid`, then `bottom_shell`.

After each change: `python3 hardware/cad/case.py` regenerates everything.

## Hardware to have on hand

- 6× M2.5 heat-set inserts (4 Pi standoffs + 2 retainer bosses), plus 4 more for the lid corners (10 total)
- 4× M2.5 × 6 screws (Pi), 4× M2.5 × 8 (lid), 2× M2.5 × 6 (retainer)
- The screen's own screws + hex standoffs (owned)
- Soldering iron with an insert tip, set to ~230 °C for PETG

## Assembly

1. Press the heat-set inserts: 4 into the shell standoffs, 4 into the shell corner bosses, 2 into the lid retainer bosses.
2. Pi into the shell on its 4 standoffs (M2.5 × 6), kit heatsinks on. No fan in v1 (`canakit_fan.fitted: false`). With it set to `true`: fan into the CanaKit-style holder in the lid, pushed up until the 4 clips snap under it, with the corner posts in the R2.6 holes.
3. Screen face-down into the lid pocket (glass through the window). Retainer over the standoffs (hexes into the sockets), screws through the retainer into the standoffs, retainer tabs screwed to the lid bosses.
4. Button: cap off, slide the PCB into the rails from the open end with the header toward the inside, push the cap on through the 5.4 hole from outside.
5. Mic into the lower USB 2.0 port (it sits behind the front-wall grille). SSD cable through the end-wall slot.
6. Wire per `WIRING.md`. Close the lid (alignment lip into the shell), 4× M2.5 × 8 from the top.
7. Thermal check: 10 questions back-to-back, `vcgencmd measure_temp` should stay < 70 °C and `vcgencmd get_throttled` should read `0x0`. v1 has no fan, so this is the test that decides it: if it throttles, set `canakit_fan.fitted: true` and reprint the lid.
