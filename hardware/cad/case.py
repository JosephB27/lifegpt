#!/usr/bin/env python3
"""
lifegpt case v1, parametric CadQuery model.

Reads every dimension from ../dimensions.yaml and writes STL + STEP files to ./out/:
  bottom_shell      Pi tray, standoffs, port openings, mic grille, vents, lid-screw bosses
  lid               top face: screen window (glass flush), vent over the SoC, button hole + rails
                    (+ the snap-in fan holder when canakit_fan.fitted is true)
  screen_retainer   clamp plate with hex sockets for the screen's standoffs
  coupon_button     test plate: button holes 5.2 / 5.4 / 5.6
  coupon_hex        test plate: hex sockets 2.9 / 3.0 / 3.1 across flats
  coupon_screen     test cut of the lid skin around the screen (window, rim, screw-head relief)

Usage:
  pip install cadquery pyyaml
  python3 case.py                 # build everything
  python3 case.py --only lid      # one part
  python3 case.py --check         # print the fit checks only

Coordinate system: see dimensions.yaml (origin = Pi PCB bottom, lower-left corner; +X toward USB end;
+Y toward GPIO; +Z up). The lid's outer face is at z = TOP and faces +Z. Print the lid face-down.
"""
import argparse
import math
import os
import sys

import cadquery as cq
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
D = yaml.safe_load(open(os.path.join(HERE, "..", "dimensions.yaml")))


def v(node):
    """Value of a {value:..., status:...} node, or the raw value."""
    return node["value"] if isinstance(node, dict) and "value" in node else node


WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)


# ---------------------------------------------------------------- parameters
PRT = D["print"]
FIT = PRT["fit_clearance"]
PRESS = PRT["press_clearance"]

PI = D["raspberry_pi_4"]
PI_L, PI_W, PI_T = v(PI["pcb_length"]), v(PI["pcb_width"]), v(PI["pcb_thickness"])
PI_HOLES = v(PI["mount_holes_xy"])
STANDOFF_H, STANDOFF_OD = v(PI["standoff_height"]), v(PI["standoff_od"])
INSERT_HOLE_D, INSERT_DEPTH = 3.8, 4.5          # M2.5 heat-set insert pocket
USB_TOP = v(PI["usb_stack_top_z"])
SOC = v(PI["soc_center_xy"])
TRAY_L, TRAY_W = v(PI["tray_pocket"]["length"]), v(PI["tray_pocket"]["width"])
MX, MY = (TRAY_L - PI_L) / 2, (TRAY_W - PI_W) / 2

FAN = D["canakit_fan"]
FAN_FITTED = v(FAN["fitted"])                    # false: no holder in the lid, only the vent over the SoC
FAN_S, FAN_T = v(FAN["size"]), v(FAN["thickness"])
FH = FAN["holder"]
FAN_IN = FAN_S + 2 * FIT
FAN_WALL = v(FH["frame_wall"])
CLIP_W, CLIP_T = v(FH["clip_width"]), v(FH["clip_thickness"])
HOOK_D, HOOK_H = v(FH["clip_hook_depth"]), v(FH["clip_hook_height"])
CORNER_R = v(FH["corner_hole_radius"])
FAN_HOLE_PITCH = 24.0                            # standard 30 mm fan corner pitch; VERIFY on the CanaKit fan

S = D["screen"]
S_L, S_W, S_T = v(S["pcb_length"]), v(S["pcb_width"]), v(S["pcb_thickness"])
G_W, G_H = v(S["glass_width"]), v(S["glass_height"])
G_OFF_R, G_OFF_B = v(S["glass_offset_from_right_edge"]), v(S["glass_offset_from_bottom_edge"])
G_T = v(S["glass_thickness"])
HEAD_H, HEAD_D = v(S["screw_head_height"]), v(S["screw_head_diameter"])
S_HOLES = v(S["mount_holes_xy"])
THREAD_D = v(S["screw_thread_d"])
HEX_AF = v(S["hex_standoff"]["across_flats"])
HEX_L = v(S["hex_standoff"]["length"])
SOCK_AF = v(S["hex_socket"]["across_flats"])
SOCK_DEPTH = v(S["hex_socket"]["depth"])
BACK_PARTS = v(S["back_components_height"])

B = D["button"]
BTN_HOLE = v(B["hole_size"])
BTN_CAP_BASE = v(B["pcb_bottom_to_cap_base"])
BTN_TRAVEL = v(B["press_travel"])
BTN_L, BTN_W, BTN_T = v(B["pcb_length"]), v(B["pcb_width"]), v(B["pcb_thickness"])
BTN_SW_TOP = v(B["switch_body_top_from_pcb_bottom"])
BTN_STEM = v(B["stem_offset_xy"])

C = D["case_v1"]
WALL, FLOOR, SKIN = v(C["wall"]), v(C["floor"]), v(C["top_skin"])
CR = v(C["corner_radius"])
BAY = v(C["port_bay_length"])
SPLIT = v(C["split_z"])
LIP = v(C["lid_lip"])
LAY = C["layout_top_face"]
SCR_O = v(LAY["screen_pcb_origin_xy"])
BTN_XY = v(LAY["button_stem_xy"])
BTN_ROT = v(LAY["button_pcb_rotation"])
GRILLE = C["mic_grille"]
SSD = C["ssd_cable_slot"]

# interior box (global coords)
IX0, IX1 = -MX, PI_L + MX + BAY
IY0, IY1 = -MY, PI_W + MY
ZF = -STANDOFF_H - FLOOR                         # bottom of floor
Z_FLOOR_TOP = -STANDOFF_H

# screen stack, measured down from the lid's outer face
RETAINER_FLOOR = 1.6
RETAINER_T = SOCK_DEPTH + RETAINER_FLOOR
STACK = G_T + S_T + HEX_L - SOCK_DEPTH + RETAINER_T   # outer face -> retainer bottom
TOP = max(v(C["top_z"]), round(USB_TOP + STACK + 1.0, 1))
if TOP > v(C["top_z"]):
    warn(f"top_z raised from {v(C['top_z'])} to {TOP} so the screen stack clears the USB stack")

Z_SKIN_BOT = TOP - SKIN
Z_SPCB_FRONT = TOP - G_T                          # screen PCB front face
Z_SPCB_BACK = Z_SPCB_FRONT - S_T
Z_RET_TOP = Z_SPCB_BACK - HEX_L + SOCK_DEPTH
Z_RET_BOT = Z_RET_TOP - RETAINER_T


def rbox(x0, y0, z0, x1, y1, z1, r=0.0):
    wp = cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
    if r > 0:
        wp = wp.edges("|Z").fillet(r)
    return wp


def cyl(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def hexprism(x, y, z0, z1, af):
    """Hex prism, flats parallel to X."""
    ac = af / math.cos(math.radians(30))
    return cq.Workplane("XY").polygon(6, ac).extrude(z1 - z0).rotate((0, 0, 0), (0, 0, 1), 30).translate((x, y, z0))


def outer_xy(extra=0.0):
    return IX0 - WALL - extra, IY0 - WALL - extra, IX1 + WALL + extra, IY1 + WALL + extra


CORNER_BOSSES = [(IX0 + 3.5, IY0 + 3.5), (IX1 - 3.5, IY0 + 3.5), (IX0 + 3.5, IY1 - 3.5), (IX1 - 3.5, IY1 - 3.5)]


# ---------------------------------------------------------------- bottom shell
def bottom_shell():
    x0, y0, x1, y1 = outer_xy()
    shell = rbox(x0, y0, ZF, x1, y1, SPLIT, CR)
    shell = shell.cut(rbox(IX0, IY0, Z_FLOOR_TOP, IX1, IY1, SPLIT + 1, max(CR - WALL, 0.5)))

    # Pi standoffs with heat-set insert pockets
    for hx, hy in PI_HOLES:
        shell = shell.union(cyl(hx, hy, Z_FLOOR_TOP - 0.01, 0, STANDOFF_OD))
        shell = shell.cut(cyl(hx, hy, -INSERT_DEPTH, 0.01, INSERT_HOLE_D))

    # lid screw bosses in the corners
    for bx, by in CORNER_BOSSES:
        shell = shell.union(cyl(bx, by, Z_FLOOR_TOP - 0.01, SPLIT, 7.0))
        shell = shell.cut(cyl(bx, by, SPLIT - 6.0, SPLIT + 0.01, INSERT_HOLE_D))

    # port openings in the front (y0) wall
    for key in ("usb_c_power", "micro_hdmi_0"):
        p = PI["ports"][key]
        cx, cz, w, h = p["center_x"], p["center_z"], p["opening_w"], p["opening_h"]
        shell = shell.cut(rbox(cx - w / 2, y0 - 1, cz - h / 2, cx + w / 2, IY0 + 1, cz + h / 2, 0))

    # SSD cable slot in the right end wall
    cy, cz, w, h = SSD["center_y"], SSD["center_z"], SSD["w"], SSD["h"]
    shell = shell.cut(rbox(IX1 - 1, cy - w / 2, cz - h / 2, x1 + 1, cy + w / 2, min(cz + h / 2, SPLIT + 1), 0))

    # mic grille: vertical slots in the front wall beside the mic dongle
    gx0, gx1 = GRILLE["x_range"]
    gz0, gz1 = GRILLE["z_range"]
    gz1 = min(gz1, SPLIT - 1.5)
    x = gx0
    while x + 1.6 <= gx1:
        shell = shell.cut(rbox(x, y0 - 1, gz0, x + 1.6, IY0 + 1, gz1, 0))
        x += 3.2

    # exhaust vents: back (GPIO side) wall, away from the mic
    x = 10.0
    while x + 2.0 <= 80.0:
        shell = shell.cut(rbox(x, IY1 - 1, Z_FLOOR_TOP + 2, x + 2.0, y1 + 1, SPLIT - 2, 0))
        x += 4.0

    # floor vents under the Pi
    for i in range(6):
        for j in range(4):
            shell = shell.cut(rbox(12 + i * 10, 12 + j * 9, ZF - 1, 18 + i * 10, 15 + j * 9, Z_FLOOR_TOP + 1, 0))
    return shell


# ---------------------------------------------------------------- lid parts
def soc_vent(lid):
    """Round holes through the skin inside a 27 mm circle over the SoC: the fan's intake, or with no fan
    the way out for warm air (in through the floor vents under the Pi)."""
    fx, fy = SOC
    pitch, hd = 3.6, 2.8
    n = int(14 / pitch) + 1
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            px, py = fx + i * pitch + (pitch / 2 if j % 2 else 0), fy + j * pitch * 0.866
            if math.hypot(px - fx, py - fy) <= 13.5 - hd / 2:
                lid = lid.cut(cyl(px, py, Z_SKIN_BOT - 0.1, TOP + 0.1, hd))
    return lid


def fan_holder(lid):
    fx, fy = SOC
    z_top = Z_SKIN_BOT
    frame_h = FAN_T + HOOK_H + 0.3
    z_bot = z_top - frame_h
    half_in = FAN_IN / 2

    # corner holes the fan's corner posts sit in (R2.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lid = lid.cut(cyl(fx + sx * FAN_HOLE_PITCH / 2, fy + sy * FAN_HOLE_PITCH / 2,
                              Z_SKIN_BOT - 0.1, TOP + 0.1, CORNER_R * 2))

    # border frame
    frame = rbox(fx - half_in - FAN_WALL, fy - half_in - FAN_WALL, z_bot, fx + half_in + FAN_WALL,
                 fy + half_in + FAN_WALL, z_top + 0.01, 0)
    frame = frame.cut(rbox(fx - half_in, fy - half_in, z_bot - 1, fx + half_in, fy + half_in, z_top + 1, 0))

    # four snap clips, one centred on each side: 12.4 wide x 3.2 thick cantilevers with an inward hook
    slot = 0.8
    clip_len = frame_h  # full frame height; root at the skin, hook at the free end
    for ang in (0, 90, 180, 270):
        # build the clip for the +X side, then rotate about the fan centre
        cx_in = half_in                           # inner face of the clip (flush with frame inside)
        clip = rbox(cx_in, -CLIP_W / 2, z_bot, cx_in + CLIP_T, CLIP_W / 2, z_top + 0.01, 0)
        hook = rbox(cx_in - HOOK_D, -CLIP_W / 2, z_bot, cx_in, CLIP_W / 2, z_bot + HOOK_H, 0)
        # 45-degree lead-in on the hook so the fan pushes the clip outward
        hook = hook.edges("|Y and <X and <Z").chamfer(min(HOOK_D, HOOK_H) * 0.95)
        hinge = rbox(cx_in - 0.01, -CLIP_W / 2 - 1, z_top - 1.6, cx_in + 1.0, CLIP_W / 2 + 1, z_top - 0.6, 0)
        cut_slots = (rbox(cx_in - 0.5, -CLIP_W / 2 - slot, z_bot - 1, cx_in + CLIP_T + 0.5, -CLIP_W / 2, z_top - 1.0, 0)
                     .union(rbox(cx_in - 0.5, CLIP_W / 2, z_bot - 1, cx_in + CLIP_T + 0.5, CLIP_W / 2 + slot, z_top - 1.0, 0)))
        part = clip.union(hook).cut(hinge)
        for obj in (part, cut_slots):
            pass
        rot = lambda w: w.rotate((0, 0, 0), (0, 0, 1), ang).translate((fx, fy, 0))
        frame = frame.cut(rot(cut_slots)).cut(rot(rbox(cx_in, -CLIP_W / 2, z_bot - 1, cx_in + FAN_WALL + 0.01,
                                                         CLIP_W / 2, z_top - 1.0, 0)))
        frame = frame.union(rot(part))
    _ = clip_len
    return lid.union(frame)


def screen_pocket(lid):
    ox, oy = SCR_O
    # glass window through the skin (glass sits flush with the outer face)
    gx0 = ox + S_L - G_OFF_R - G_W
    gy0 = oy + G_OFF_B
    win = 0.15
    lid = lid.cut(rbox(gx0 - win, gy0 - win, Z_SKIN_BOT - 0.1, gx0 + G_W + win, gy0 + G_H + win, TOP + 0.1, 0))

    # locating rim around the PCB outline, under the skin, down past the PCB back face
    rim_w = 1.2
    rim = rbox(ox - FIT - rim_w, oy - FIT - rim_w, Z_SPCB_BACK - 0.6, ox + S_L + FIT + rim_w,
               oy + S_W + FIT + rim_w, Z_SKIN_BOT + 0.01, 0)
    rim = rim.cut(rbox(ox - FIT, oy - FIT, Z_SPCB_BACK - 1, ox + S_L + FIT, oy + S_W + FIT, Z_SKIN_BOT + 1, 0))
    lid = lid.union(rim)

    # screw-head relief: heads rise HEAD_H above the PCB front face
    head_top = Z_SPCB_FRONT + HEAD_H
    for hx, hy in S_HOLES:
        x, y = ox + hx, oy + hy
        if head_top + 0.3 > TOP - 0.4:
            lid = lid.cut(cyl(x, y, Z_SKIN_BOT - 0.1, TOP + 0.1, HEAD_D + 0.6))
        elif head_top + 0.3 > Z_SKIN_BOT:
            lid = lid.cut(cyl(x, y, Z_SKIN_BOT - 0.1, head_top + 0.3, HEAD_D + 0.6))
    if head_top + 0.3 > TOP - 0.4:
        warn(f"Screen screw heads (top at {head_top:.2f}) reach the outer face ({TOP:.2f}). They need THROUGH holes "
             f"and will show. Fix: measure glass_thickness; if it really is < {HEAD_H} mm, swap to low-profile "
             f"screws, or move the screen out by {head_top + 0.3 - TOP + 0.4:.1f} mm so the glass stands proud.")

    # retainer bosses (heat-set inserts), above and below the screen, at the screen's mid-X
    for by in (oy - FIT - rim_w - 4.5, oy + S_W + FIT + rim_w + 4.5):
        bx = ox + S_L / 2
        lid = lid.union(cyl(bx, by, Z_RET_TOP, Z_SKIN_BOT + 0.01, 7.0))
        lid = lid.cut(cyl(bx, by, Z_RET_TOP - 0.1, Z_RET_TOP + 5.0, INSERT_HOLE_D))
    return lid


def button_mount(lid):
    bx, by = BTN_XY
    hole = BTN_HOLE
    lid = lid.cut(rbox(bx - hole / 2, by - hole / 2, Z_SKIN_BOT - 0.5, bx + hole / 2, by + hole / 2, TOP + 0.1, 0))

    z_pcb_bot = TOP - BTN_CAP_BASE               # cap base flush with the outer face
    z_pcb_top = z_pcb_bot + BTN_T
    z_sw_top = z_pcb_bot + BTN_SW_TOP
    local_skin_bot = min(Z_SKIN_BOT, z_sw_top + 0.3)
    if local_skin_bot < Z_SKIN_BOT:
        lid = lid.cut(rbox(bx - 4.0, by - 4.0, local_skin_bot - 0.01, bx + 4.0, by + 4.0, Z_SKIN_BOT + 0.01, 0))
    local_skin = TOP - local_skin_bot
    if local_skin < 1.0:
        warn(f"Skin over the button is only {local_skin:.2f} mm. Check switch_body_top_from_pcb_bottom.")

    # slide-in rails holding the PCB from below (press force pushes the PCB down onto the ledges)
    # PCB-local frame: x along length, y along width, stem at BTN_STEM
    L, W = BTN_L + 2 * FIT, BTN_W + 2 * FIT
    rail_t, ledge = 1.6, 1.2
    sx, sy = BTN_STEM
    blk = rbox(-FIT, -FIT - rail_t, z_pcb_bot - ledge, L - FIT, W - FIT + rail_t, local_skin_bot + 0.01, 0)
    blk = blk.cut(rbox(-FIT - 1, -FIT, z_pcb_bot - 0.1, L + 1, W - FIT, z_pcb_top + 0.1, 0))          # PCB slot
    blk = blk.cut(rbox(-FIT - 1, -FIT, z_pcb_top, L + 1, W - FIT, local_skin_bot + 1, 0))            # parts space
    blk = blk.cut(rbox(-FIT - 1, -FIT + ledge, z_pcb_bot - ledge - 1, L + 1, W - FIT - ledge, z_pcb_bot, 0))  # solder side
    blk = blk.translate((-sx, -sy, 0)).rotate((0, 0, 0), (0, 0, 1), BTN_ROT).translate((bx, by, 0))
    return lid.union(blk)


def lid():
    x0, y0, x1, y1 = outer_xy()
    body = rbox(x0, y0, SPLIT, x1, y1, TOP, CR)
    body = body.cut(rbox(IX0, IY0, SPLIT - 1, IX1, IY1, Z_SKIN_BOT, max(CR - WALL, 0.5)))
    # alignment lip that drops into the shell
    lip = rbox(IX0 + FIT, IY0 + FIT, SPLIT - 2.0, IX1 - FIT, IY1 - FIT, SPLIT + 0.01, max(CR - WALL - FIT, 0.5))
    lip = lip.cut(rbox(IX0 + FIT + LIP, IY0 + FIT + LIP, SPLIT - 3, IX1 - FIT - LIP, IY1 - FIT - LIP, SPLIT + 1, 0.5))
    body = body.union(lip)
    # corner columns for the lid screws (clearance hole + counterbore from the top)
    for bx, by in CORNER_BOSSES:
        body = body.union(cyl(bx, by, SPLIT, Z_SKIN_BOT + 0.01, 7.0))
        body = body.cut(cyl(bx, by, SPLIT - 3, TOP + 1, 2.9))
        body = body.cut(cyl(bx, by, TOP - 2.6, TOP + 1, 5.4))
    # lip must not block the corner bosses
    for bx, by in CORNER_BOSSES:
        body = body.cut(cyl(bx, by, SPLIT - 2.5, SPLIT, 7.6))
    body = soc_vent(body)
    if FAN_FITTED:
        body = fan_holder(body)
    body = screen_pocket(body)
    body = button_mount(body)
    # front-wall cutouts that cross the split line
    return body


def screen_retainer():
    ox, oy = SCR_O
    rim_w = 1.2
    ret = rbox(ox, oy - FIT - rim_w - 9.0, Z_RET_BOT, ox + S_L, oy + S_W + FIT + rim_w + 9.0, Z_RET_TOP, 0)
    # window in the middle: clears the PH2.0 socket and saves plastic, keeps 6 mm around the holes
    ret = ret.cut(rbox(ox + 6, oy + 6, Z_RET_BOT - 1, ox + S_L - 6, oy + S_W - 6, Z_RET_TOP + 1, 0))
    # side cut so the PH2.0 cable can leave on the connector side
    ret = ret.cut(rbox(ox - 1, oy + 8, Z_RET_BOT - 1, ox + 6.01, oy + S_W - 8, Z_RET_TOP + 1, 0))
    # trim the ears to tabs at mid-X
    ret = ret.cut(rbox(ox - 1, oy - 20, Z_RET_BOT - 1, ox + S_L / 2 - 6, oy - FIT, Z_RET_TOP + 1, 0))
    ret = ret.cut(rbox(ox + S_L / 2 + 6, oy - 20, Z_RET_BOT - 1, ox + S_L + 1, oy - FIT, Z_RET_TOP + 1, 0))
    ret = ret.cut(rbox(ox - 1, oy + S_W + FIT, Z_RET_BOT - 1, ox + S_L / 2 - 6, oy + S_W + 20, Z_RET_TOP + 1, 0))
    ret = ret.cut(rbox(ox + S_L / 2 + 6, oy + S_W + FIT, Z_RET_BOT - 1, ox + S_L + 1, oy + S_W + 20, Z_RET_TOP + 1, 0))
    # hex sockets + screw clearance through the floor
    for hx, hy in S_HOLES:
        x, y = ox + hx, oy + hy
        ret = ret.cut(hexprism(x, y, Z_RET_TOP - SOCK_DEPTH, Z_RET_TOP + 0.1, SOCK_AF))
        ret = ret.cut(cyl(x, y, Z_RET_BOT - 0.1, Z_RET_TOP, THREAD_D + 0.4))
    # M2.5 clearance holes in the tabs
    for by in (oy - FIT - rim_w - 4.5, oy + S_W + FIT + rim_w + 4.5):
        ret = ret.cut(cyl(ox + S_L / 2, by, Z_RET_BOT - 0.1, Z_RET_TOP + 0.1, 2.9))
    return ret


# ---------------------------------------------------------------- coupons
def coupon_button():
    plate = rbox(0, 0, 0, 36, 14, SKIN, 1.0)
    for i, s in enumerate((5.2, 5.4, 5.6)):
        cx = 7 + i * 11
        plate = plate.cut(rbox(cx - s / 2, 7 - s / 2, -0.1, cx + s / 2, 7 + s / 2, SKIN + 0.1, 0))
        for k in range(i + 1):  # notch count = which size
            plate = plate.cut(rbox(cx - 3 + k * 2, -0.1, -0.1, cx - 2.2 + k * 2, 1.2, SKIN + 0.1, 0))
    return plate


def coupon_hex():
    plate = rbox(0, 0, 0, 30, 12, SOCK_DEPTH + RETAINER_FLOOR, 1.0)
    for i, af in enumerate((2.9, 3.0, 3.1)):
        cx = 6 + i * 9
        plate = plate.cut(hexprism(cx, 6, RETAINER_FLOOR, SOCK_DEPTH + RETAINER_FLOOR + 0.1, af))
        plate = plate.cut(cyl(cx, 6, -0.1, RETAINER_FLOOR + 0.1, THREAD_D + 0.4))
        for k in range(i + 1):
            plate = plate.cut(rbox(cx - 2 + k * 1.6, -0.1, -0.1, cx - 1.4 + k * 1.6, 1.2, 10, 0))
    return plate


def coupon_screen():
    """A slice of the lid around the screen: print this first (~30 min) to check the glass fit."""
    full = lid()
    ox, oy = SCR_O
    box = rbox(ox - 6, oy - 6, Z_SPCB_BACK - 1.0, ox + S_L + 6, oy + S_W + 6, TOP + 0.01, 0)
    return full.intersect(box)


PARTS = {
    "bottom_shell": bottom_shell,
    "lid": lid,
    "screen_retainer": screen_retainer,
    "coupon_button": coupon_button,
    "coupon_hex": coupon_hex,
    "coupon_screen": coupon_screen,
}


def report():
    lines = [
        f"Interior: X {IX0:.2f}..{IX1:.2f} ({IX1 - IX0:.2f})  Y {IY0:.2f}..{IY1:.2f} ({IY1 - IY0:.2f})",
        f"Outer footprint: {IX1 - IX0 + 2 * WALL:.1f} x {IY1 - IY0 + 2 * WALL:.1f} mm, height {TOP - ZF:.1f} mm",
        f"z: floor bottom {ZF}, PCB bottom 0, split {SPLIT}, lid face {TOP}",
        f"Screen: PCB front {Z_SPCB_FRONT:.2f}, back {Z_SPCB_BACK:.2f}, retainer {Z_RET_BOT:.2f}..{Z_RET_TOP:.2f} "
        f"(USB top {USB_TOP}, clearance {Z_RET_BOT - USB_TOP:.2f})",
        f"Screen back parts end at {Z_SPCB_BACK - BACK_PARTS:.2f}; retainer top {Z_RET_TOP:.2f} "
        f"(retainer window clears the socket)",
        f"Button: PCB bottom {TOP - BTN_CAP_BASE:.2f}, cap base at the face ({TOP}), cap top {TOP + 7.0:.2f}",
        f"Fan frame: {Z_SKIN_BOT - FAN_T - HOOK_H - 0.3:.2f}..{Z_SKIN_BOT:.2f}, centred on SoC {SOC}" if FAN_FITTED
        else f"Fan: not fitted. Vent grille in the lid over the SoC {SOC}",
    ]
    return lines


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=list(PARTS))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    for line in report():
        print(line)
    if a.check:
        lid()
        for w in WARNINGS:
            print("WARNING:", w)
        sys.exit(0)
    os.makedirs(OUT, exist_ok=True)
    for name, fn in PARTS.items():
        if a.only and name != a.only:
            continue
        shape = fn()
        cq.exporters.export(shape, os.path.join(OUT, f"{name}.stl"), tolerance=0.05, angularTolerance=0.2)
        cq.exporters.export(shape, os.path.join(OUT, f"{name}.step"))
        bb = shape.val().BoundingBox()
        print(f"[ok] {name:16s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f} mm")
    for w in sorted(set(WARNINGS)):
        print("WARNING:", w)
