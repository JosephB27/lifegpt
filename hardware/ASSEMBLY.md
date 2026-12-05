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
| `lid` | **face-down** (outer face on the bed) | Makes the glass-flush surface perfectly flat. The four snap tongues and the latch walls then print standing up: keep the part cooling fan on and do not thin the walls, a tongue that breaks does so between layers. With the fan holder turned on, its clips print vertically (layer lines along their length), so they flex instead of snapping |
| `bottom_shell` | floor on the bed | |
| `screen_retainer` (the screen frame) | hex sockets facing up | Sockets print as clean hexes, and the four spring arms lie flat so their layers run along the arm |
| coupons | as the part they are cut from: `coupon_screen` and `coupon_snap_lid` face-down, `coupon_usbc`, `coupon_snap_shell`, `coupon_button` and `coupon_button_mount` on their floor / foot, `coupon_hex` flat | Print these first |

## One plate

`hardware/cad/out/lifegpt_case_plate.3mf` holds all 10 parts on one 256 × 256 plate (Joseph's Bambu Lab P1S), already turned the right way up: 225 × 172 mm of the bed, 31.2 tall. It is geometry only, so pick the printer, the filament and a plate PETG sticks to (textured PEI) in Bambu Studio, and set the wall loops to 4 or more. With Bambu Studio's stock 0.20 mm Standard profile (2 walls, 15 % infill, PETG Basic) it slices to 3 h 30 min and 98 g with no warnings; 4–6 walls take longer. `python3 hardware/cad/make_plate.py --only coupons` (or `case`) writes a plate with just those.

Printing everything at once saves a plate change but bets the lid and shell on numbers the coupons are there to test. The order below is the safe one.

## Print order

1. `coupon_button`: push the button's plunger (cap off) into each slot (marks on the foot: 1 = 8.0, 2 = 8.4, 3 = 8.8). Take the smallest one where it clicks without rubbing, then set `button.hole_size`.
2. `coupon_button_mount`: drop the button PCB in between the two ribs (switch toward the wall, header toward the open side), down onto the seat, plunger in the slot. Push the cap on from outside. Check four things: the cap's head turns freely in the recess, the switch clicks before the cap touches the recess floor, the board does not rock on the back post, and a Dupont plug fits on the header beside the wall. Adjust `button.*` and `button_mount.*`.
3. `coupon_hex`: find the socket (1 notch = 3.2, 2 = 3.3, 3 = 3.4 as designed; they print about 0.3 smaller) where the hex standoff pushes in by hand, stays in when the coupon is turned over and can't turn. Then set `screen.hex_socket.across_flats`. A pin through the small hole in the floor pushes it back out.
4. `coupon_screen` + `screen_retainer`: push the screen's four standoffs into the frame's corner sockets, lay the coupon face-down, drop the screen in (glass through the window) and press the frame down until all four nubs click. Check: glass flush with the coupon face and not rocking, no gap you can feel when you press the glass from outside (`screen_latch.play`), and the frame comes out again when you squeeze the two nubs of one side in through the windows. Adjust `glass_*` and `screen_latch.*`.
5. `coupon_usbc`: sit the Pi's corner hole (the one by the USB-C socket) on the peg, hold the board level and push the power plug home through the opening. The plug must seat fully without its grip touching the wall. If it rubs or stops short, measure the grip and set `usb_c_power.plug_overmold`.
6. `coupon_snap_lid` + `coupon_snap_shell`: press together. It should click, hold against a light pull and come apart with a firm one (the catch faces slope at 45°, so it is a detent, not a lock). Too loose or too tight: `lid_snap.engagement` (0.9), then `tongue_thickness`.
7. `lid`, then `bottom_shell`.

After each change: `python3 hardware/cad/case.py` regenerates everything.

## Hardware to have on hand

None to buy. The case uses no heat-set inserts and no screws of its own (Joseph, 2026-12-04).

- The screen's own 4 screws + 4 hex standoffs (owned): they stay on the screen
- A coin, to open the lid

## Assembly

A picture of every step, and which header pin each of the 11 wires goes on: `hardware/viewer/lifegpt-case-viewer.html`, Assembly tab.

1. microSD card into the Pi first. The slot is not reachable once the Pi is in the shell.
2. Pi into the shell: its four holes go down over the four pegs, kit heatsinks on. Nothing holds it yet; the lid's four fins do, once it is closed. No fan in v1 (`canakit_fan.fitted: false`). With it set to `true`: fan into the CanaKit-style holder in the lid, pushed up until the 4 clips snap under it, with the corner posts in the R2.6 holes.
3. Screen: push its four hex standoffs into the frame's corner sockets (or push loose standoffs into the sockets first and screw the screen onto them with its four screws: same result). Plug the screen's cable in; it leaves through the cut in the frame's short side. Lid face-down, screen in (glass through the window), press the frame until the four nubs click into the lid's latch walls. To take it out: squeeze the two nubs of one long side in through the windows and lift that side.
4. Button: cap off. Plug its three wires on first. Drop the PCB in between the two ribs on the back wall, switch toward the wall and header toward the Pi, so the plunger lands in the slot and the board sits on the seat. Push the cap on from outside: it sits in the round recess. The lid's rib holds the PCB down once the case is closed.
5. Mic into the lower USB 2.0 port (it sits behind the front-wall grille). SSD cable through the end-wall slot.
6. Wire per `WIRING.md`. Close the lid: alignment lip into the shell, press down at both ends until the four tongues click. To open: coin in the slot at the SD end, twist, then lift that end.
7. Power: the USB-C plug goes in through the front wall, 18 mm from the SD end. The opening takes the largest grip the USB-C spec allows (12.35 × 6.5) with 0.8 to spare all round.
8. Thermal check: 10 questions back-to-back, `vcgencmd measure_temp` should stay < 70 °C and `vcgencmd get_throttled` should read `0x0`. v1 has no fan, so this is the test that decides it: if it throttles, set `canakit_fan.fitted: true` and reprint the lid.
