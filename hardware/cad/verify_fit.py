"""Checks the case as solids, which the number checks in case.py --check cannot do:

  1. each printed part is one valid solid, and no two of them share space when assembled
  2. stand-ins for the Pi, the power plug and the screen share no space with a printed part
  3. the Pi drops straight down onto its pegs
  4. the screen frame goes into the lid touching only its nubs on the lid's bars, is held there, and has a stop
  5. the lid closes touching only its tongues' bumps on the shell's end walls, and is held there

Usage: python3 verify_fit.py        (about 20 s; exit code 1 if anything is wrong)
"""
import sys

import case
from case import *

BAD = []


def hit(a, b):
    """(volume, bounding box) of what two solids share."""
    c = a.intersect(b)
    if not c.vals() or c.val().Volume() < 1e-7:
        return 0.0, None
    bb = c.val().BoundingBox()
    return c.val().Volume(), tuple(round(x, 2) for x in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax))


def union(parts):
    out = None
    for p in parts:
        out = p if out is None else out.union(p)
    return out


def stand_in(d):
    (xa, ya, xb, yb), (za, zb) = d["box"], d["z"]
    return rbox(xa, ya, za, xb, yb, zb)


def main():
    shell, lidp, ret = case.bottom_shell(), case.lid(), case.screen_retainer()
    for name, s in (("shell", shell), ("lid", lidp), ("frame", ret)):
        n, sol = len(s.solids().vals()), s.val()
        print(f"{name}: solids {n}, valid {sol.isValid()}, volume {sol.Volume():.0f} mm3")
        if n != 1 or not sol.isValid():
            BAD.append(f"{name} is not one valid solid")
    for a, b, na, nb in ((shell, lidp, "shell", "lid"), (lidp, ret, "lid", "frame"), (shell, ret, "shell", "frame")):
        vol, bb = hit(a, b)
        print(f"{na} ∩ {nb}: {vol:.4f}", bb or "")
        if vol:
            BAD.append(f"{na} and {nb} overlap")

    # ---- what goes inside
    (gx, gy), (gl, gw) = GPIO_HDR["center_xy"], GPIO_HDR["size"]
    si = PI["stand_ins"]
    board = rbox(0, 0, 0, PI_L, PI_W, PI_T, v(PI["corner_radius"]))
    for hx, hy in PI_HOLES:
        board = board.cut(cyl(hx, hy, -1, PI_T + 1, v(PI["mount_hole_diameter"])))
    rw, rh = v(UC["receptacle"])
    pi = {
        "Pi board": board,
        "USB + Ethernet jacks": rbox(JACKS_X0, 0, PI_T, PI_L + JACK_OVERHANG, JACKS_Y1, USB_TOP),
        "GPIO header": rbox(gx - gl / 2, gy - gw / 2, PI_T, gx + gl / 2, gy + gw / 2, GPIO_TOP),
        "USB-C socket": rbox(UC_X - rw / 2, -UC_OVERHANG, PI_T, UC_X + rw / 2, v(si["usb_c_socket_depth"]) - UC_OVERHANG, PI_T + rh),
        "micro-HDMI 0": stand_in(si["micro_hdmi_0"]),
        "micro-HDMI 1": stand_in(si["micro_hdmi_1"]),
        "audio jack": stand_in(si["audio_jack"]),
        "microSD card": stand_in(si["microsd_card"]),
    }
    # the plug's grip, and the same again with 0.2 all round (corners rounded like the opening's)
    g = case.usbc_plug_box(20.0)
    plug = {
        "USB-C plug grip": rbox(*g).edges("|Y").fillet(UC_GRIP[1] / 2 - 0.01),
        "USB-C plug grip + 0.2 all round": rbox(g[0] - 0.2, g[1], g[2] - 0.2, g[3] + 0.2, g[4], g[5] + 0.2).edges("|Y").fillet(UC_GRIP[1] / 2 + 0.18),
    }
    ox, oy = SCR_O
    gx0, gy0 = ox + S_L - G_OFF_R - G_W, oy + G_OFF_B
    bx0, by0, bx1, by1 = v(S["back_socket_box"])
    screen = {
        "screen PCB": rbox(ox, oy, Z_SPCB_BACK, ox + S_L, oy + S_W, Z_SPCB_FRONT),
        "glass": rbox(gx0, gy0, Z_SPCB_FRONT, gx0 + G_W, gy0 + G_H, TOP),
        "circuit strip": rbox(gx0 - (PANEL_L - G_W), gy0, Z_SPCB_FRONT, gx0, gy0 + G_H, TOP - LEDGE),
        "PH2.0 socket": rbox(ox + bx0, oy + by0, Z_SPCB_BACK - BACK_PARTS, ox + bx1, oy + by1, Z_SPCB_BACK),
        "screw heads": union(cyl(ox + hx, oy + hy, Z_SPCB_FRONT, Z_SPCB_FRONT + HEAD_H, HEAD_D) for hx, hy in S_HOLES),
        "standoffs": union(hexprism(ox + hx, oy + hy, Z_SPCB_BACK - HEX_L, Z_SPCB_BACK, HEX_AF) for hx, hy in S_HOLES),
    }
    print("\nstand-ins against shell / lid / frame (mm3 shared):")
    for group, targets in ((pi, (shell, lidp, ret)), (plug, (shell, lidp)), (screen, (shell, lidp, ret))):
        for name, p in group.items():
            vols = [hit(t, p) for t in targets]
            print(f"  {name:32s}", "  ".join(f"{vol:.4f}" for vol, _ in vols), [b for _, b in vols if b] or "")
            if any(vol for vol, _ in vols):
                BAD.append(f"{name} overlaps a printed part")
    pi_all, screen_all = union(pi.values()), union(screen.values())
    vol, bb = hit(pi_all, screen_all.union(ret))
    print(f"\nPi ∩ (screen + frame): {vol:.4f}", bb or "")
    if vol:
        BAD.append("Pi and screen stack overlap")

    # ---- the Pi drops straight down onto its pegs
    worst = max(hit(shell, pi_all.translate((0, 0, 0.25 * i)))[0] for i in range(60))
    print(f"Pi drop-in, 0..15 mm above its seat, worst overlap with the shell: {worst:.4f}")
    if worst:
        BAD.append("Pi does not drop in")

    # ---- frame + screen go into the lid from below: only the nubs may touch, and only the bars
    print("\nframe going into the lid (dz = how far it still has to go):")
    unit, seen = ret.union(screen_all), 0
    for i in range(45):
        dz = 0.25 * i
        vol, bb = hit(lidp, unit.translate((0, 0, -dz)))
        if not vol:
            continue
        seen += 1
        ok = (bb[1] >= oy - N_POST1 - 0.01 and bb[4] <= oy + S_W + N_POST1 + 0.01
              and bb[2] >= Z_BAR_BOT - 0.01 and bb[5] <= Z_BAR_TOP + 0.01)
        print(f"  dz {dz:5.2f}: {vol:7.3f} mm3  z {bb[2]}..{bb[5]}  y {bb[1]}..{bb[4]}  {'nubs on the bars' if ok else 'SOMETHING ELSE'}")
        if not ok:
            BAD.append(f"frame hits the lid at dz {dz}")
    print(f"  ({seen} steps touch, the others are clear)")
    vol, _ = hit(lidp, ret.translate((0, 0, -L_PLAY - 0.3)))
    print(f"seated frame pulled back {L_PLAY + 0.3:.1f}: {vol:.3f} mm3 held by the bars" + ("" if vol else "  NOT HELD"))
    if not vol:
        BAD.append("frame is not held")
    vol, _ = hit(lidp, unit.translate((0, 0, 0.3)))
    print(f"seated frame pushed 0.3 further in: {vol:.3f} mm3 against the stops" + ("" if vol else "  NO STOP"))
    if not vol:
        BAD.append("frame has no stop")

    # ---- the lid closes straight down: only the tongues' bumps may touch, and only the shell's end walls
    print("\nlid closing (dz = how far it still has to go):")
    middle = shell.intersect(rbox(IX0 + 0.5, -100, -100, IX1 - 0.5, 100, 100))      # the shell without its end walls
    seen = 0
    for i in range(60):
        dz = 0.5 * i
        moved = lidp.union(ret).translate((0, 0, dz))
        v2, bb2 = hit(pi_all, moved)
        if v2:
            BAD.append(f"lid hits the Pi at dz {dz}")
            print(f"  dz {dz:5.2f}: hits the Pi {v2:.3f} {bb2}")
        vol, bb = hit(shell, moved)
        if not vol:
            continue
        seen += 1
        ok = hit(middle, moved)[0] == 0 and bb[0] >= IX0 - SNAP_POCKET - 0.01 and bb[3] <= IX1 + SNAP_POCKET + 0.01
        if i % 4 == 0 or not ok:
            print(f"  dz {dz:5.2f}: {vol:7.3f} mm3  x {bb[0]}..{bb[3]}  z {bb[2]}..{bb[5]}  {'bumps on the end walls' if ok else 'SOMETHING ELSE'}")
        if not ok:
            BAD.append(f"lid hits the shell at dz {dz}")
    print(f"  ({seen} steps touch)")
    vol, bb = hit(shell, lidp.translate((0, 0, 0.5)))
    print(f"closed lid lifted 0.5: {vol:.3f} mm3 held by the catches", bb or "NOT HELD")
    if not vol:
        BAD.append("lid is not held")

    print("\nOK" if not BAD else "\nPROBLEMS:\n  " + "\n  ".join(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
