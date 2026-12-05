#!/usr/bin/env python3
"""
lifegpt case v1, parametric CadQuery model.

Reads every dimension from ../dimensions.yaml and writes STL + STEP files to ./out/.
No screws and no inserts anywhere: the only fasteners are the screen's own four screws.
  bottom_shell      Pi tray, standoffs with locating pegs, USB-C power opening sized for the plug's grip,
                    micro-HDMI opening, mic grille, vents, catch pockets for the lid's tongues,
                    side button: lower half of the cap's recess, U-slot for the plunger, cradle for its PCB
  lid               top face: screen window (glass flush), latch walls the screen frame clicks into, vent over
                    the SoC, four tongues that click into the shell, four fins that hold the Pi down on its pegs,
                    upper half of the button's recess and a hold-down rib for its PCB
                    (+ the snap-in fan holder when canakit_fan.fitted is true)
  screen_retainer   the screen's frame: hex sockets the standoffs push into, four spring arms that click into the lid
  coupon_button     test strip: plunger slots 8.0 / 8.4 / 8.8
  coupon_button_mount  the piece of the shell that holds the button (PCB drop-in, cap in its recess)
  coupon_hex        test plate: hex sockets 2.9 / 3.0 / 3.1 across flats
  coupon_screen     the lid's skin around the screen with the latch walls: glass fit, and the frame's click
  coupon_usbc       the shell's corner with the USB-C opening and one peg: try the real plug in the real Pi
  coupon_snap_lid, coupon_snap_shell   one corner of each with one tongue and its pocket: try the lid's click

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
PEG_D, PEG_H = v(PI["locating_peg"]["diameter"]), v(PI["locating_peg"]["height"])
UC = PI["ports"]["usb_c_power"]
UC_X, UC_Z, UC_OVERHANG = v(UC["center_x"]), v(UC["center_z"]), v(UC["overhang"])
UC_GRIP, UC_TIP, UC_GAP = v(UC["plug_overmold"]), v(UC["plug_tip_length"]), v(UC["mated_gap"])
UC_OPEN, UC_R, UC_CH = v(UC["opening"]), v(UC["opening_radius"]), v(UC["opening_chamfer"])
USB_TOP = v(PI["usb_stack_top_z"])
GPIO_TOP, GPIO_HDR, JACK_OVERHANG = v(PI["gpio_header_top_z"]), PI["gpio_header"], v(PI["connector_overhang"])
JACKS_X0, JACKS_Y1 = v(PI["jack_block"])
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
PANEL_L, LEDGE = v(S["panel_length"]), v(S["ledge_step"])
HEAD_H, HEAD_D = v(S["screw_head_height"]), v(S["screw_head_diameter"])
S_HOLES = v(S["mount_holes_xy"])
HEX_AF = v(S["hex_standoff"]["across_flats"])
HEX_L = v(S["hex_standoff"]["length"])
SOCK_AF = v(S["hex_socket"]["across_flats"])
SOCK_DEPTH = v(S["hex_socket"]["depth"])
BACK_PARTS = v(S["back_components_height"])

B = D["button"]
BTN_HOLE = v(B["hole_size"])                     # round: the plunger's collar passes through it
BTN_CAP_BASE = v(B["pcb_bottom_to_cap_base"])
BTN_CAP_D, BTN_CAP_H, BTN_BOSS = v(B["cap_head_diameter"]), v(B["cap_height"]), v(B["cap_boss_length"])
BTN_TRAVEL = v(B["press_travel"])
BTN_L, BTN_W, BTN_T = v(B["pcb_length"]), v(B["pcb_width"]), v(B["pcb_thickness"])
BTN_SW_TOP = v(B["switch_body_top_from_pcb_bottom"])
BTN_BODY = v(B["switch_body_size"])
BTN_STEM = v(B["stem_offset_xy"])
BTN_HDR_W, BTN_HDR_TOP, BTN_HDR_PIN = v(B["header_width"]), v(B["header_top_from_pcb_bottom"]), v(B["header_pin_from_end"])
BTN_PLUG, BTN_PLUG_T = v(B["header_plug_clearance"]), v(B["header_plug_thickness"])
PIN_T = 0.64                                     # square header pin
MIC = D["mic"]

C = D["case_v1"]
WALL, FLOOR, SKIN = v(C["wall"]), v(C["floor"]), v(C["top_skin"])
CR = v(C["corner_radius"])
BAY = v(C["port_bay_length"])
SPLIT = v(C["split_z"])
LIP = v(C["lid_lip"])
LAY = C["layout_top_face"]
SCR_O = v(LAY["screen_pcb_origin_xy"])
BM = C["button_mount"]
BTN_WALL, BTN_ALONG, BTN_FLIP = v(BM["wall"]), v(BM["along"]), v(BM["flip"])
BTN_RECESS, REC_GAP, REC_RIM = v(BM["recess"]), v(BM["recess_gap"]), v(BM["recess_rim"])
SW_GAP, POST_T, RIB_REACH, POST_LIP = v(BM["switch_clearance"]), v(BM["post_wall"]), v(BM["rib_reach"]), v(BM["post_lip"])
POST_W, BUTTRESS = v(BM["back_post"])
RIB_W, RIB_GAP = v(BM["hold_down"])
GRILLE = C["mic_grille"]
SSD = C["ssd_cable_slot"]
SNAP = C["lid_snap"]
SNAP_AT = v(SNAP["positions"])
SNAP_W, SNAP_T, SNAP_GAP = v(SNAP["tongue_width"]), v(SNAP["tongue_thickness"]), v(SNAP["tongue_gap"])
SNAP_ENG, SNAP_LIP, SNAP_FLAT = v(SNAP["engagement"]), v(SNAP["catch_lip"]), v(SNAP["bump_flat"])
SNAP_CATCH = math.tan(math.radians(v(SNAP["catch_angle"])))      # run / rise of the catch face
SNAP_LEAD = math.tan(math.radians(v(SNAP["lead_in_angle"])))
PRY = C["pry_notch"]
HOLD = C["pi_hold_down"]
HOLD_AT, HOLD_T, HOLD_REACH, HOLD_GAP = v(HOLD["positions"]), v(HOLD["thickness"]), v(HOLD["reach"]), v(HOLD["gap"])
RIM_W = v(C["screen_rim"])
LATCH = C["screen_latch"]
L_OFF, L_ROOT, L_ARM, L_ARM_T = v(LATCH["offset_x"]), v(LATCH["root_half"]), v(LATCH["arm_length"]), v(LATCH["arm_thickness"])
L_SLOT, L_NUB, L_CATCH, L_GAP = v(LATCH["arm_slot"]), v(LATCH["nub_length"]), v(LATCH["catch"]), v(LATCH["post_gap"])
L_POST, L_BAR, L_PLAY = v(LATCH["post_thickness"]), v(LATCH["bar"]), v(LATCH["play"])
L_WIN, L_END, L_GUSSET = v(LATCH["window_margin"]), v(LATCH["post_margin"]), v(LATCH["gusset"])
PAD, PAD_GAP = v(LATCH["front_pad"]), v(LATCH["front_pad_gap"])
POKE_D = v(S["hex_socket"]["poke_hole"])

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

# side button, in its own frame: u along the wall (0 = stem, header end at +u), d = depth in from the wall's
# outer face, z as everywhere else. The cap's head sits in a round recess and the cap's base is BTN_RECESS deep
BTN_Z = SPLIT - BTN_HOLE / 2                      # stem centre: the plunger's hole is a U-slot that ends at the split
BTN_D_BOT = BTN_RECESS + BTN_CAP_BASE             # PCB solder face
BTN_D_TOP = BTN_D_BOT - BTN_T                     # PCB switch face (toward the wall)
BTN_D_SW = BTN_D_BOT - BTN_SW_TOP                 # top of the switch body
BTN_D_FLOOR = BTN_RECESS + BTN_TRAVEL + 0.1       # recess floor: the pressed cap stops 0.1 short of it
BTN_D_PLATE = BTN_D_SW - SW_GAP                   # back of the plate whose front is the recess floor
BTN_PLATE_T = BTN_D_PLATE - BTN_D_FLOOR
BTN_D_IN = max(BTN_D_PLATE, WALL)                 # where the button's cradle starts
BTN_BORE = BTN_CAP_D + 2 * REC_GAP
BTN_BLOCK = BTN_BORE / 2 + REC_RIM                # half width of the block behind the wall that the recess is cut into
BTN_BLOCK_TOP = BTN_Z + BTN_BLOCK
BTN_SEAT = BTN_Z - BTN_STEM[1]                    # PCB lower edge
BTN_PCB_TOP = BTN_SEAT + BTN_W
BTN_U0, BTN_U1 = -BTN_STEM[0], BTN_L - BTN_STEM[0]
BTN_D_POST = BTN_D_BOT + PRESS                    # front of the post behind the PCB
BTN_D_BACK = BTN_D_POST + POST_LIP
BTN_D_PIN = BTN_D_BOT - BTN_HDR_TOP + PIN_T / 2   # axis of the header pins
BTN_D_PLUG = (BTN_D_PIN - BTN_PLUG_T / 2, BTN_D_PIN + BTN_PLUG_T / 2)
LIP_IN = FIT + LIP                                # inner face of the lid's alignment lip, measured from the wall

# lid snap, in a wall's frame (d = depth in from the wall's outer face). The tongue hangs from the lid's skin
# SNAP_GAP inside the wall; its bump points at the wall and sits under a sloped lip cut into the shell wall
SNAP_BUMP = SNAP_ENG + SNAP_GAP                   # how far the bump stands out from the tongue
SNAP_D = WALL + SNAP_GAP                          # the tongue's outer face
SNAP_POCKET = SNAP_ENG + 0.3                      # depth of the shell's pocket: the bump's tip stays 0.3 off its back
SNAP_Z_CATCH = SPLIT - SNAP_LIP                   # where the shell's catch face meets the wall's inner face
SNAP_Z_BUMP = SNAP_Z_CATCH + SNAP_GAP / SNAP_CATCH    # top of the bump's catch face, on the same slope
SNAP_Z_NOSE = SNAP_Z_BUMP - SNAP_BUMP / SNAP_CATCH    # bump tip, upper edge
SNAP_Z_LEAD = SNAP_Z_NOSE - SNAP_FLAT - SNAP_BUMP / SNAP_LEAD   # where the lead-in runs out
SNAP_Z_TIP = SNAP_Z_LEAD - SNAP_FLAT

# screen latch, measured outward from the screen PCB's long edges (n)
N_BODY = FIT + RIM_W                              # edge of the frame's body = outer face of the lid's rim
N_ARM0 = N_BODY + L_SLOT                          # spring arm, inner and outer face
N_ARM1 = N_ARM0 + L_ARM_T
N_NUB = N_ARM1 + L_CATCH
N_POST0 = N_ARM1 + L_GAP                          # lid wall the nubs click into
N_POST1 = N_POST0 + L_POST
L_XC = SCR_O[0] + S_L / 2 + L_OFF                 # latch centre
L_HALF = L_ROOT + L_ARM + L_WIN + L_END           # half length of the lid wall
Z_BAR_TOP = Z_RET_BOT - L_PLAY                    # the bar under each window: the nub hooks over it
Z_BAR_BOT = Z_BAR_TOP - L_BAR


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


def along_d(u, z, d0, d1, dia):
    """Cylinder through the wall (axis along d), in the button frame."""
    return cq.Workplane("XY").circle(dia / 2).extrude(d1 - d0).rotate((0, 0, 0), (1, 0, 0), -90).translate((u, d0, z))


def prism_u(u0, u1, pts):
    """Prism along the wall from a polygon of (d, z) points, in the button frame."""
    return cq.Workplane("YZ").polyline(pts).close().extrude(u1 - u0).translate((u0, 0, 0))


def frame(wall, along):
    """(rotation about Z, origin x, origin y) of a wall's frame: u runs along the wall from `along`, d is the
    depth in from the wall's outer face. `along` is x on the long walls (front, back), y on the end walls."""
    x0, y0, x1, y1 = outer_xy()
    return {"front": (0, along, y0), "right": (90, x1, along), "back": (180, along, y1), "left": (270, x0, along)}[wall]


def place(solid, wall, along, flip=False):
    """Wall frame (x = u, y = d) -> case frame."""
    ang, ox, oy = frame(wall, along)
    if flip:
        solid = solid.mirror("YZ")
    return solid.rotate((0, 0, 0), (0, 0, 1), ang).translate((ox, oy, 0))


def box_on(wall, along, u0, d0, z0, u1, d1, z1, flip=False):
    """The same mapping for a box. Returns (x0, y0, z0, x1, y1, z1) in the case frame."""
    ang, ox, oy = frame(wall, along)
    if flip:
        u0, u1 = -u1, -u0
    c, s = round(math.cos(math.radians(ang))), round(math.sin(math.radians(ang)))
    xs = [ox + u * c - d * s for u in (u0, u1) for d in (d0, d1)]
    ys = [oy + u * s + d * c for u in (u0, u1) for d in (d0, d1)]
    return min(xs), min(ys), z0, max(xs), max(ys), z1


def wall_frame():
    return frame(BTN_WALL, BTN_ALONG)


def on_wall(solid):
    """Button frame -> case frame."""
    return place(solid, BTN_WALL, BTN_ALONG, BTN_FLIP)


def wall_box(u0, d0, z0, u1, d1, z1):
    return box_on(BTN_WALL, BTN_ALONG, u0, d0, z0, u1, d1, z1, BTN_FLIP)


def edge_box(x0, n0, z0, x1, n1, z1, side):
    """Box beside one of the screen PCB's long edges: n runs outward from the edge. side -1 = the edge toward the
    front wall, +1 = toward the back wall. Returns (x0, y0, z0, x1, y1, z1)."""
    edge = SCR_O[1] + (S_W if side > 0 else 0)
    ya, yb = sorted((edge + side * n0, edge + side * n1))
    return x0, ya, z0, x1, yb, z1


def edge_prism(x0, x1, pts, side):
    """Prism along x from (n, z) points, beside the same edge."""
    edge = SCR_O[1] + (S_W if side > 0 else 0)
    return prism_u(x0, x1, [(edge + side * n, z) for n, z in pts])


def port_cut(cx, cz, w, h, r, ch, y_out, y_in):
    """Opening through the front wall with rounded corners, flared by ch at the outer face."""
    r = min(r, h / 2 - 0.01)                         # a stadium when r = h / 2
    cut = cq.Workplane("XY").box(w, y_in - y_out + 2, h).edges("|Y").fillet(r).translate((cx, (y_in + y_out) / 2, cz))
    if ch > 0:
        big = cq.Sketch().rect(w + 2 * ch, h + 2 * ch).vertices().fillet(r + ch - 0.01)
        small = cq.Sketch().rect(w, h).vertices().fillet(r)
        flare = cq.Workplane("XY").placeSketch(big, small.moved(cq.Location(cq.Vector(0, 0, ch + 0.01)))).loft()
        cut = cut.union(flare.rotate((0, 0, 0), (1, 0, 0), -90).translate((cx, y_out - 0.01, cz)))
    return cut


# ---------------------------------------------------------------- bottom shell
def bottom_shell():
    x0, y0, x1, y1 = outer_xy()
    shell = rbox(x0, y0, ZF, x1, y1, SPLIT, CR)
    shell = shell.cut(rbox(IX0, IY0, Z_FLOOR_TOP, IX1, IY1, SPLIT + 1, max(CR - WALL, 0.5)))

    # Pi standoffs, each with a peg up through the board's mounting hole. No screws: the lid's fins hold the
    # board down on them (pi_hold_down)
    for hx, hy in PI_HOLES:
        shell = shell.union(cyl(hx, hy, Z_FLOOR_TOP - 0.01, 0, STANDOFF_OD))
        shell = shell.union(cyl(hx, hy, -0.01, PI_T + PEG_H, PEG_D).faces(">Z").chamfer(0.4))

    # USB-C power, front (y0) wall. The socket's mouth is well behind the wall's outer face, so the opening is
    # sized for the plug's grip, which has to come through the wall
    shell = shell.cut(port_cut(UC_X, UC_Z, UC_OPEN[0], UC_OPEN[1], UC_R, UC_CH, y0, IY0))
    p = PI["ports"]["micro_hdmi_0"]                   # setup only, left as it was
    cx, cz, w, h = p["center_x"], p["center_z"], p["opening_w"], p["opening_h"]
    shell = shell.cut(rbox(cx - w / 2, y0 - 1, cz - h / 2, cx + w / 2, IY0 + 1, cz + h / 2, 0))

    # catch pockets for the lid's tongues: blind, from the inside, with a sloped ceiling the bump sits under
    floor = SNAP_Z_TIP - SNAP_FLAT
    for wall, along in SNAP_AT:
        pts = [(WALL + 0.01, SNAP_Z_CATCH + 0.01 / SNAP_CATCH), (WALL - SNAP_POCKET, SNAP_Z_CATCH - SNAP_POCKET / SNAP_CATCH),
               (WALL - SNAP_POCKET, floor), (WALL + 0.01, floor)]
        shell = shell.cut(place(prism_u(-SNAP_W / 2 - 0.5, SNAP_W / 2 + 0.5, pts), wall, along))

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
    return button_shell(shell)


def button_recess():
    """What the shell and the lid both lose: the round recess the cap's head sits in, and room for the switch
    body where it reaches into the wall."""
    cut = along_d(0, BTN_Z, -0.1, BTN_D_FLOOR, BTN_BORE)
    if BTN_D_PLATE < WALL:
        m = BTN_BODY / 2 + FIT
        cut = cut.union(rbox(-m, BTN_D_PLATE, BTN_Z - m, m, WALL + 0.1, BTN_Z + m))
    return cut


def button_shell(shell):
    """Side button, push-to-talk style. The PCB stands parallel to the wall, switch side out, and drops in from
    above: the plunger into a U-slot, the switch body between two ribs, the PCB's lower edge onto a seat. A post
    behind the PCB takes the press. The lid closes the slot and the recess."""
    floor, m = Z_FLOOR_TOP - 0.01, BTN_BODY / 2 + FIT
    add = rbox(-POST_W / 2, BTN_D_POST, floor, POST_W / 2, BTN_D_BACK, SPLIT)
    add = add.union(prism_u(-0.8, 0.8, [(BTN_D_BACK - 0.01, floor), (BTN_D_BACK + BUTTRESS, floor),
                                         (BTN_D_BACK - 0.01, SPLIT - 1)]))
    if BTN_D_PLATE > WALL:
        add = add.union(rbox(-BTN_BLOCK, WALL - 0.01, floor, BTN_BLOCK, BTN_D_PLATE, SPLIT))
    for s in (-1, 1):                                 # stop short of the switch legs (rib_reach)
        add = add.union(rbox(min(s * m, s * (m + POST_T)), BTN_D_IN - 0.01, floor,
                             max(s * m, s * (m + POST_T)), BTN_D_PLATE + RIB_REACH, SPLIT))
    if BTN_SEAT > Z_FLOOR_TOP:
        add = add.union(rbox(-m - POST_T, BTN_D_IN - 0.01, floor, m + POST_T, BTN_D_BACK, BTN_SEAT))
    r = BTN_HOLE / 2
    slot = along_d(0, BTN_Z, BTN_D_FLOOR - 0.1, BTN_D_PLATE + 0.1, BTN_HOLE)
    slot = slot.union(rbox(-r, BTN_D_FLOOR - 0.1, BTN_Z, r, BTN_D_PLATE + 0.1, SPLIT + 0.1))
    return shell.union(on_wall(add)).cut(on_wall(button_recess().union(slot)))


def keepouts():
    """Boxes (x0, y0, z0, x1, y1, z1) of what is in the case and does not move."""
    ox, oy = SCR_O
    (gx, gy), (gl, gw) = GPIO_HDR["center_xy"], GPIO_HDR["size"]
    mic_y, (mic_w, _, _) = PI["ports"]["usb2_stack"]["center_y"], v(MIC["body"])
    mic_x1 = PI_L + JACK_OVERHANG + v(MIC["protrusion_from_port_face"])
    return {
        "the Pi's board": (0, 0, 0, PI_L, PI_W, PI_T),
        "the Pi's USB and Ethernet jacks": (JACKS_X0, 0, 0, PI_L + JACK_OVERHANG, JACKS_Y1, USB_TOP),
        "the plugs on the GPIO header": (gx - gl / 2, gy - gw / 2, 0, gx + gl / 2, gy + gw / 2, GPIO_TOP + BTN_PLUG),
        "the mic": (PI_L, mic_y - mic_w / 2, 0, mic_x1, mic_y + mic_w / 2, USB_TOP),
        "the SSD plug and cable": (PI_L, SSD["center_y"] - SSD["w"] / 2, 0, IX1, SSD["center_y"] + SSD["w"] / 2, USB_TOP),
        "the screen and its frame": (ox - N_BODY, oy - N_BODY, Z_RET_BOT, ox + S_L + N_BODY, oy + S_W + N_BODY, TOP),
    }


def usbc_plug_box(length=12.0):
    """The power plug's grip when it is fully in: from the socket's mouth out through the wall."""
    y_face = -UC_OVERHANG - UC_GAP
    return (UC_X - UC_GRIP[0] / 2, y_face - length, UC_Z - UC_GRIP[1] / 2, UC_X + UC_GRIP[0] / 2, y_face, UC_Z + UC_GRIP[1] / 2)


def fit_checks():
    """Number checks, then whether anything the case adds (button, lid tongues, Pi fins, screen latch) or the
    power plug shares space with the Pi, the mic, the SSD plug, the screen or each other."""
    x0, y0, x1, y1 = outer_xy()
    # USB-C power
    recess = -UC_OVERHANG - y0                        # socket mouth behind the wall's outer face
    side = min(UC_OPEN[0] - UC_GRIP[0], UC_OPEN[1] - UC_GRIP[1]) / 2
    if recess + UC_GAP > 0 and side < 0.3 - 1e-6:
        warn(f"USB-C: the socket's mouth is {recess:.2f} behind the wall's outer face, so the plug's grip "
             f"({UC_GRIP[0]} x {UC_GRIP[1]}) must pass the opening ({UC_OPEN[0]} x {UC_OPEN[1]}), and it has "
             f"{side:.2f} per side (needs 0.3). The plug would stop {max(recess + UC_GAP, 0):.1f} short of fully in.")
    hd = PI["ports"]["micro_hdmi_0"]
    pillar = hd["center_x"] - hd["opening_w"] / 2 - UC_X - UC_OPEN[0] / 2
    if pillar < 2.0:
        warn(f"Only {pillar:.2f} mm of wall is left between the USB-C and micro-HDMI openings (needs 2.0).")
    if UC_Z - UC_OPEN[1] / 2 < Z_FLOOR_TOP or UC_Z + UC_OPEN[1] / 2 > SPLIT - 2.5:
        warn("The USB-C opening runs into the floor or into the lid's lip.")
    # lid snap
    if WALL - SNAP_POCKET < 1.0:
        warn(f"Lid snap: only {WALL - SNAP_POCKET:.2f} mm of shell wall is left behind each catch pocket (needs 1.0).")
    if SNAP_Z_TIP - SNAP_FLAT < Z_FLOOR_TOP + 1.0:
        warn(f"Lid snap: the tongues reach the floor (tip at z {SNAP_Z_TIP:.1f}). Reduce catch_lip or the angles.")
    # screen latch
    if L_SLOT < N_NUB - N_POST0 + 0.3:
        warn(f"Screen latch: the arms have {L_SLOT} to move in and need {N_NUB - N_POST0 + 0.3:.1f} to get past the bar.")
    if N_NUB - N_POST0 < 0.6:
        warn(f"Screen latch: the nubs reach only {N_NUB - N_POST0:.2f} under the lid's bars (needs 0.6).")
    for wall, _ in HOLD_AT:
        if wall == "right":
            warn("pi_hold_down: the Pi's edge is a port bay away from the right wall. Use front, back or left.")
    button_checks()

    groups = {
        "Side button": ({
            "button PCB and cradle": wall_box(min(BTN_U0, -BTN_BLOCK), WALL, Z_FLOOR_TOP, max(BTN_U1, BTN_BLOCK), BTN_D_BACK,
                                              max(BTN_PCB_TOP, BTN_BLOCK_TOP + BTN_D_IN - WALL)),
            "button post buttress": wall_box(-0.8, BTN_D_BACK, Z_FLOOR_TOP, 0.8, BTN_D_BACK + BUTTRESS, SPLIT - 1),
            "button plug": wall_box(BTN_U1 - BTN_HDR_PIN, BTN_D_PLUG[0], BTN_Z - BTN_HDR_W / 2, BTN_U1 + BTN_PLUG,
                                    BTN_D_PLUG[1], BTN_Z + BTN_HDR_W / 2),
            "button hold-down rib": wall_box(-RIB_W / 2, WALL, BTN_PCB_TOP + RIB_GAP, RIB_W / 2, BTN_D_BOT + 0.5, Z_SKIN_BOT),
        }, f"{BTN_WALL} wall, along = {BTN_ALONG}: move button_mount.along, flip it, or pick another wall"),
        "Lid snap": ({
            f"tongue on the {wall} wall at {along}": box_on(wall, along, -SNAP_W / 2 - 0.5, WALL, SNAP_Z_TIP, SNAP_W / 2 + 0.5,
                                                         SNAP_D + SNAP_T + SNAP_BUMP + 0.3, Z_SKIN_BOT)   # + room to flex
            for wall, along in SNAP_AT}, "move it in case_v1.lid_snap.positions"),
        "Pi hold-down": ({
            f"fin on the {wall} wall at {along}": box_on(wall, along, -HOLD_T / 2, WALL, PI_T + HOLD_GAP, HOLD_T / 2,
                                                      WALL + (MX if wall == "left" else MY) + HOLD_REACH, Z_SKIN_BOT)
            for wall, along in HOLD_AT}, "move it in case_v1.pi_hold_down.positions"),
        "Screen latch": ({
            f"lid wall and frame arms on the {'back' if s > 0 else 'front'} side":
                edge_box(L_XC - L_HALF, N_BODY, Z_BAR_BOT, L_XC + L_HALF, N_POST1 + L_GUSSET, Z_SKIN_BOT, s)
            for s in (-1, 1)}, "change screen_latch.offset_x or move the screen"),
        "USB-C power": ({"plug": usbc_plug_box()}, "the plug needs a clear path"),
    }
    fixed, names = keepouts(), list(groups)
    for gi, gname in enumerate(names):
        boxes, advice = groups[gname]
        rest = dict(fixed)
        for other in names[gi + 1:]:
            rest.update({f"the {k}": b for k, b in groups[other][0].items()})
        for mname, a in boxes.items():
            for oname, b in rest.items():
                if all(a[k] < b[k + 3] - 1e-6 and b[k] < a[k + 3] - 1e-6 for k in range(3)):
                    warn(f"{gname}: the {mname} and {oname} share space ({advice}).")


def button_checks():
    """Number checks for the side button."""
    if BTN_PLATE_T < 1.0:
        warn(f"Only {BTN_PLATE_T:.2f} mm of plastic between the button's recess and its switch body (needs 1.0). "
             f"Check switch_body_top_from_pcb_bottom and press_travel.")
    gap = BTN_D_PLUG[0] - WALL
    if gap < 0.3:
        warn(f"The button's Dupont plug is {'%.2f mm inside the wall' % -gap if gap < 0 else '%.2f mm from the wall' % gap} "
             f"(needs 0.3 clear). Set button_mount.recess to {math.ceil((BTN_RECESS + 0.3 - gap) * 10 - 1e-6) / 10} or more.")
    if BTN_SEAT < Z_FLOOR_TOP:
        warn(f"Button PCB lower edge ({BTN_SEAT:.1f}) is below the floor ({Z_FLOOR_TOP}).")
    pins_u = BTN_U1 - BTN_HDR_PIN - PIN_T / 2
    if BTN_D_PLATE > WALL and BTN_BLOCK + 0.3 > pins_u:
        warn(f"Button: the header pins rise at u = {pins_u:.1f}, inside the block around the recess (ends at "
             f"{BTN_BLOCK:.1f}). Reduce button_mount.recess_rim or recess_gap.")
    if BTN_BLOCK_TOP > Z_SKIN_BOT:
        warn(f"Button: the recess reaches the lid's skin ({BTN_BLOCK_TOP:.1f} > {Z_SKIN_BOT:.1f}).")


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

    # the taped circuit strip left of the glass sits a little below the glass face: thin the skin over it
    z_led = TOP - LEDGE + 0.2
    if PANEL_L > G_W and z_led > Z_SKIN_BOT:
        lid = lid.cut(rbox(gx0 - (PANEL_L - G_W) - win, gy0 - win, Z_SKIN_BOT - 0.1, gx0, gy0 + G_H + win, z_led, 0))
        if TOP - z_led < 0.59:
            warn(f"Only {TOP - z_led:.2f} mm of lid skin is left over the circuit strip beside the glass. Measure "
                 f"screen.ledge_step; if it really is under 0.8, widen the window to panel_length instead.")

    # locating rim around the PCB outline, under the skin, down past the PCB back face. Along the two long
    # edges it runs on down to the frame's top face: that is the frame's stop
    rim = rbox(ox - N_BODY, oy - N_BODY, Z_SPCB_BACK - 0.6, ox + S_L + N_BODY, oy + S_W + N_BODY, Z_SKIN_BOT + 0.01, 0)
    for s in (-1, 1):
        rim = rim.union(rbox(*edge_box(ox - N_BODY, FIT, Z_RET_TOP, ox + S_L + N_BODY, N_BODY, Z_SPCB_BACK - 0.59, s)))
    rim = rim.cut(rbox(ox - FIT, oy - FIT, Z_RET_TOP - 1, ox + S_L + FIT, oy + S_W + FIT, Z_SKIN_BOT + 1, 0))
    lid = lid.union(rim)

    # pads on the bare ends of the PCB's front face: the screen cannot slide out of the frame's sockets
    z_pad = Z_SPCB_FRONT + PAD_GAP
    ym = oy + S_W / 2
    for xa, xb in ((ox, gx0 - (PANEL_L - G_W)), (gx0 + G_W, ox + S_L)):
        xm = (xa + xb) / 2
        if xb - xa < PAD[0] + 2 * win + 0.4:
            warn(f"Screen: no room for a {PAD[0]} mm front pad between x {xa:.1f} and {xb:.1f}.")
        lid = lid.union(rbox(xm - PAD[0] / 2, ym - PAD[1] / 2, z_pad, xm + PAD[0] / 2, ym + PAD[1] / 2, Z_SKIN_BOT + 0.01, 0))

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
             f"and will show. Fix: measure the heads' depth below the glass face (screw_head_height = glass_thickness "
             f"- that depth); if they really are this tall, swap to low-profile screws, or move the screen out by {head_top + 0.3 - TOP + 0.4:.1f} mm so the glass stands proud.")

    # latch walls beside the two long edges: the frame's four nubs click into the windows and sit on the bar
    # under each one. Face-down, each bar prints as a short bridge
    for s in (-1, 1):
        post = rbox(*edge_box(L_XC - L_HALF, N_POST0, Z_BAR_BOT, L_XC + L_HALF, N_POST1, Z_SKIN_BOT + 0.01, s))
        for e in (-1, 1):
            xa, xb = sorted((L_XC + e * (L_ROOT + L_ARM - L_NUB - L_WIN), L_XC + e * (L_ROOT + L_ARM + L_WIN)))
            post = post.cut(rbox(*edge_box(xa, N_POST0 - 0.1, Z_BAR_TOP, xb, N_POST1 + 0.1, Z_RET_TOP + 0.4, s)))
        for xg in (L_XC - L_HALF, L_XC - L_ARM_T / 2, L_XC + L_HALF - L_ARM_T):
            post = post.union(edge_prism(xg, xg + L_ARM_T, [(N_POST1 - 0.01, Z_SKIN_BOT + 0.01), (N_POST1 + L_GUSSET, Z_SKIN_BOT + 0.01),
                                                            (N_POST1 - 0.01, Z_BAR_BOT)], s))
        lid = lid.union(post)
    return lid


def button_lid(lid):
    """The lid's side of the button: the upper half of the recess and of the block behind it, a gap in the
    alignment lip (the shell's block and the plug are there), and a rib that holds the PCB down."""
    b = BTN_BLOCK
    gap = rbox(-b - FIT - 0.5, WALL, SPLIT - 2.5, BTN_U1 + BTN_PLUG + 1, WALL + LIP_IN + 0.2, SPLIT)
    add = rbox(-RIB_W / 2, WALL - 0.01, BTN_PCB_TOP + RIB_GAP, RIB_W / 2, BTN_D_BOT + 0.5, Z_SKIN_BOT + 0.01)
    if BTN_D_PLATE > WALL and BTN_BLOCK_TOP > SPLIT:
        # the slope above the block is there so the lid still prints face-down without support
        add = add.union(rbox(-b, WALL - 0.01, SPLIT, b, BTN_D_PLATE, BTN_BLOCK_TOP))
        add = add.union(prism_u(-b, b, [(WALL - 0.01, BTN_BLOCK_TOP - 0.01), (BTN_D_PLATE, BTN_BLOCK_TOP - 0.01),
                                        (WALL - 0.01, BTN_BLOCK_TOP + BTN_D_PLATE - WALL)]))
    return lid.cut(on_wall(gap)).union(on_wall(add)).cut(on_wall(button_recess()))


def lid():
    x0, y0, x1, y1 = outer_xy()
    body = rbox(x0, y0, SPLIT, x1, y1, TOP, CR)
    body = body.cut(rbox(IX0, IY0, SPLIT - 1, IX1, IY1, Z_SKIN_BOT, max(CR - WALL, 0.5)))
    # alignment lip that drops into the shell. Above the split it runs up the inside of the wall and tapers out
    # at 45 degrees: that root is what joins it to the lid, and it prints face-down without support
    lip = rbox(IX0 + FIT, IY0 + FIT, SPLIT - 2.0, IX1 - FIT, IY1 - FIT, SPLIT + 0.01, max(CR - WALL - FIT, 0.5))
    lip = lip.union(rbox(IX0 - 0.01, IY0 - 0.01, SPLIT, IX1 + 0.01, IY1 + 0.01, SPLIT + 1.0 + LIP_IN, max(CR - WALL, 0.5)))
    lip = lip.cut(rbox(IX0 + LIP_IN, IY0 + LIP_IN, SPLIT - 3, IX1 - LIP_IN, IY1 - LIP_IN, SPLIT + 1.01, 0.5))
    a, b = IX1 - IX0 - 2 * LIP_IN, IY1 - IY0 - 2 * LIP_IN
    taper = cq.Workplane("XY").rect(a, b).workplane(offset=LIP_IN).rect(a + 2 * LIP_IN + 0.1, b + 2 * LIP_IN + 0.1).loft()
    lip = lip.cut(taper.translate(((IX0 + IX1) / 2, (IY0 + IY1) / 2, SPLIT + 1.0)))
    body = body.union(lip)

    # snap tongues: no lid screws. Each hangs from the skin just inside the wall, with a root fillet, and the lip
    # is cut away around it so it can flex. Its bump clicks under the catch in the shell wall (bottom_shell)
    tongue = prism_u(-SNAP_W / 2, SNAP_W / 2, [
        (SNAP_D, Z_SKIN_BOT + 0.01), (SNAP_D, SNAP_Z_BUMP), (SNAP_D - SNAP_BUMP, SNAP_Z_NOSE),
        (SNAP_D - SNAP_BUMP, SNAP_Z_NOSE - SNAP_FLAT), (SNAP_D, SNAP_Z_LEAD), (SNAP_D, SNAP_Z_TIP),
        (SNAP_D + SNAP_T, SNAP_Z_TIP), (SNAP_D + SNAP_T, Z_SKIN_BOT - SNAP_T), (SNAP_D + 2 * SNAP_T, Z_SKIN_BOT + 0.01)])
    for wall, along in SNAP_AT:
        body = body.cut(rbox(*box_on(wall, along, -SNAP_W / 2 - 1, WALL, SPLIT - 2.5, SNAP_W / 2 + 1,
                                     WALL + LIP_IN + 0.3, SPLIT + 1.2 + LIP_IN)))
        body = body.union(place(tongue, wall, along))

    # fins that end just above the Pi's edge: with the lid on, the board cannot lift off its pegs. Above the split
    # a fin is part of the lid wall; below it, it runs down inside the shell wall
    for wall, along in HOLD_AT:
        d1 = WALL + (MX if wall == "left" else MY) + HOLD_REACH
        body = body.union(rbox(*box_on(wall, along, -HOLD_T / 2, WALL - 0.01, SPLIT, HOLD_T / 2, d1, Z_SKIN_BOT + 0.01)))
        body = body.union(rbox(*box_on(wall, along, -HOLD_T / 2, WALL + FIT, PI_T + HOLD_GAP, HOLD_T / 2, d1, SPLIT + 0.01)))

    # coin slot in the lower edge, to twist the lid off
    body = body.cut(rbox(*box_on(PRY["wall"], PRY["along"], -PRY["width"] / 2, -0.1, SPLIT - 0.1, PRY["width"] / 2,
                                 PRY["depth"], SPLIT + PRY["height"])))
    body = soc_vent(body)
    if FAN_FITTED:
        body = fan_holder(body)
    body = screen_pocket(body)
    return button_lid(body)


def screen_retainer():
    """The screen's frame. The four hex standoffs on the back of the screen push into the corner sockets (the
    screen's own screws hold the standoffs to its PCB). Two spring arms on each long side carry a nub that clicks
    into the lid's latch walls. Prints flat, sockets up, no support."""
    ox, oy = SCR_O
    ret = rbox(ox, oy - N_BODY, Z_RET_BOT, ox + S_L, oy + S_W + N_BODY, Z_RET_TOP, 0)
    # window in the middle: clears the PH2.0 socket and saves plastic, keeps 6 mm around the holes
    ret = ret.cut(rbox(ox + 6, oy + 6, Z_RET_BOT - 1, ox + S_L - 6, oy + S_W - 6, Z_RET_TOP + 1, 0))
    # side cut so the PH2.0 cable can leave on the connector side
    ret = ret.cut(rbox(ox - 1, oy + 8, Z_RET_BOT - 1, ox + 6.01, oy + S_W - 8, Z_RET_TOP + 1, 0))
    for s in (-1, 1):
        ret = ret.union(rbox(*edge_box(L_XC - L_ROOT, N_BODY - 0.01, Z_RET_BOT, L_XC + L_ROOT, N_ARM1, Z_RET_TOP, s)))
        for e in (-1, 1):
            xa, xb = sorted((L_XC + e * (L_ROOT - 0.01), L_XC + e * (L_ROOT + L_ARM)))
            ret = ret.union(rbox(*edge_box(xa, N_ARM0, Z_RET_BOT, xb, N_ARM1, Z_RET_TOP, s)))
            xa, xb = sorted((L_XC + e * (L_ROOT + L_ARM - L_NUB), L_XC + e * (L_ROOT + L_ARM)))
            # nub: flat underneath (it sits on the lid's bar), 45 degree lead-in on the side that goes in first
            ret = ret.union(edge_prism(xa, xb, [(N_ARM1 - 0.01, Z_RET_BOT), (N_NUB, Z_RET_BOT), (N_NUB, Z_RET_TOP - L_CATCH),
                                                (N_ARM1 - 0.01, Z_RET_TOP)], s))
    # blind hex sockets, with a small hole through the floor to push a standoff back out
    for hx, hy in S_HOLES:
        x, y = ox + hx, oy + hy
        ret = ret.cut(hexprism(x, y, Z_RET_TOP - SOCK_DEPTH, Z_RET_TOP + 0.1, SOCK_AF))
        ret = ret.cut(cyl(x, y, Z_RET_BOT - 0.1, Z_RET_TOP, POKE_D))
    return ret


# ---------------------------------------------------------------- coupons
def coupon_button():
    """A strip of the plate behind the cap on a foot, printed standing like the real wall, with three open-top
    slots for the plunger. Marks on the foot: count = which size."""
    t, top, foot, zc = max(BTN_PLATE_T, 1.2), 12.0, 8.0, 12.0 - BTN_HOLE / 2
    strip = rbox(0, 0, 0, 42, foot, 1.6, 1.0).union(rbox(0, 0, 0, 42, t, top))
    for i, s in enumerate((BTN_HOLE - 0.4, BTN_HOLE, BTN_HOLE + 0.4)):
        cx = 8 + i * 13
        strip = strip.cut(along_d(cx, zc, -0.1, t + 0.1, s)).cut(rbox(cx - s / 2, -0.1, zc, cx + s / 2, t + 0.1, top + 0.1))
        for k in range(i + 1):
            strip = strip.cut(rbox(cx - 3 + k * 2, foot - 1.2, -0.1, cx - 2.2 + k * 2, foot + 0.1, 1.7))
    return strip


def coupon_button_mount():
    """The piece of the shell that holds the button: drop the PCB in with its plug on, push the cap on, check
    the plunger is free in the slot, the cap clears the recess and it clicks."""
    cut = wall_box(-BTN_BLOCK - 4, -1, ZF - 1, BTN_BLOCK + 4, BTN_D_BACK + BUTTRESS + 2, SPLIT + 1)
    return bottom_shell().intersect(rbox(*cut))


def coupon_hex():
    plate = rbox(0, 0, 0, 30, 12, SOCK_DEPTH + RETAINER_FLOOR, 1.0)
    for i, af in enumerate((SOCK_AF - 0.1, SOCK_AF, SOCK_AF + 0.1)):
        cx = 6 + i * 9
        plate = plate.cut(hexprism(cx, 6, RETAINER_FLOOR, SOCK_DEPTH + RETAINER_FLOOR + 0.1, af))
        plate = plate.cut(cyl(cx, 6, -0.1, RETAINER_FLOOR + 0.1, POKE_D))
        for k in range(i + 1):
            plate = plate.cut(rbox(cx - 2 + k * 1.6, -0.1, -0.1, cx - 1.4 + k * 1.6, 1.2, 10, 0))
    return plate


def coupon_screen():
    """The lid's skin around the screen, with everything the screen needs: window, rim, pads, latch walls.
    Print it face-down with screen_retainer: check the glass is flush and the frame clicks in and comes out."""
    ox, oy = SCR_O
    m = N_POST1 + L_GUSSET + 1.0
    return screen_pocket(rbox(ox - 6, oy - m, Z_SKIN_BOT, ox + S_L + 6, oy + S_W + m, TOP, 1.0))


def coupon_usbc():
    """The shell's corner at the USB-C opening, with one standoff and its peg. Sit the Pi's corner hole on the peg,
    hold the board level and push the power plug home through the opening."""
    x0, y0, _, _ = outer_xy()
    hx, hy = PI_HOLES[0]
    return bottom_shell().intersect(rbox(x0, y0, ZF, UC_X + UC_OPEN[0] / 2 + 3, hy + STANDOFF_OD / 2 + 1, SPLIT))


def snap_corner():
    """The corner next to the first tongue in lid_snap.positions (it must be on an end wall)."""
    x0, y0, x1, y1 = outer_xy()
    wall, along = SNAP_AT[0]
    xa, xb = (x0, x0 + 12) if wall == "left" else (x1 - 12, x1)
    ya, yb = (y0, along + SNAP_W / 2 + 4) if along < (y0 + y1) / 2 else (along - SNAP_W / 2 - 4, y1)
    return xa, ya, xb, yb


def coupon_snap_lid():
    """One corner of the lid with one tongue. Print face-down like the lid, press onto coupon_snap_shell."""
    xa, ya, xb, yb = snap_corner()
    return lid().intersect(rbox(xa, ya, ZF, xb, yb, TOP + 0.01))


def coupon_snap_shell():
    xa, ya, xb, yb = snap_corner()
    return bottom_shell().intersect(rbox(xa, ya, ZF - 0.01, xb, yb, SPLIT + 0.01))


PARTS = {
    "bottom_shell": bottom_shell,
    "lid": lid,
    "screen_retainer": screen_retainer,
    "coupon_button": coupon_button,
    "coupon_button_mount": coupon_button_mount,
    "coupon_hex": coupon_hex,
    "coupon_screen": coupon_screen,
    "coupon_usbc": coupon_usbc,
    "coupon_snap_lid": coupon_snap_lid,
    "coupon_snap_shell": coupon_snap_shell,
}


def report():
    lines = [
        f"Interior: X {IX0:.2f}..{IX1:.2f} ({IX1 - IX0:.2f})  Y {IY0:.2f}..{IY1:.2f} ({IY1 - IY0:.2f})",
        f"Outer footprint: {IX1 - IX0 + 2 * WALL:.1f} x {IY1 - IY0 + 2 * WALL:.1f} mm, height {TOP - ZF:.1f} mm",
        f"z: floor bottom {ZF}, PCB bottom 0, split {SPLIT}, lid face {TOP}",
        f"Screen: PCB front {Z_SPCB_FRONT:.2f}, back {Z_SPCB_BACK:.2f}, frame {Z_RET_BOT:.2f}..{Z_RET_TOP:.2f} "
        f"(USB top {USB_TOP}, clearance {Z_BAR_BOT - USB_TOP:.2f} under the lid's latch walls)",
        f"Screen back parts end at {Z_SPCB_BACK - BACK_PARTS:.2f}; frame top {Z_RET_TOP:.2f} "
        f"(the frame's window clears the socket)",
        f"Screen latch: 4 nubs, {N_NUB - N_POST0:.1f} under the lid's bars, {L_PLAY} play; arms {L_ARM} x {L_ARM_T} flex "
        f"{N_NUB - N_POST0:.1f} = {150 * L_ARM_T * (N_NUB - N_POST0) / (L_ARM - L_NUB / 2) ** 2:.1f} % strain. "
        f"Lid walls x {L_XC - L_HALF:.2f}..{L_XC + L_HALF:.2f}, {N_POST0:.1f}..{N_POST1:.1f} outside the PCB's long edges",
        f"USB-C power: opening {UC_OPEN[0]} x {UC_OPEN[1]} (corners r {UC_R}) at x {UC_X}, z {UC_Z}, front wall. Socket "
        f"mouth {-UC_OVERHANG - outer_xy()[1]:.2f} behind the outer face; a {UC_GRIP[0]} x {UC_GRIP[1]} grip has "
        f"{(UC_OPEN[0] - UC_GRIP[0]) / 2:.2f} per side and goes {-UC_OVERHANG - UC_GAP - outer_xy()[1]:.2f} into the wall",
        f"Lid snap: {len(SNAP_AT)} tongues {SNAP_W} x {SNAP_T}, bump {SNAP_BUMP:.1f} at z {SNAP_Z_NOSE:.1f}, {SNAP_ENG} under a "
        f"{SNAP_LIP} lip; flex {SNAP_ENG} over {Z_SKIN_BOT - SNAP_Z_NOSE:.1f} = "
        f"{150 * SNAP_T * SNAP_ENG / (Z_SKIN_BOT - SNAP_Z_NOSE) ** 2:.1f} % strain. No screws, no inserts",
        f"Pi: on {len(PI_HOLES)} pegs {PEG_D} round, {PEG_H} above the board; {len(HOLD_AT)} lid fins end {HOLD_GAP} above it, "
        f"{HOLD_REACH} in from the edge",
        f"Button: {BTN_WALL} wall, along = {BTN_ALONG}, stem z {BTN_Z:.2f}. Cap base {BTN_RECESS:.1f} behind the outer face "
        f"in a {BTN_BORE:.1f} round recess, cap stands {BTN_CAP_H - BTN_RECESS:.1f} proud. Plunger slot {BTN_HOLE:.1f} wide "
        f"through a {BTN_PLATE_T:.1f} plate. PCB z {BTN_SEAT:.1f}..{BTN_PCB_TOP:.1f}, {BTN_D_TOP:.1f}..{BTN_D_BOT:.1f} in "
        f"from the outer face. Plug {BTN_D_PLUG[0] - WALL:.2f} clear of the wall",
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
    fit_checks()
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
