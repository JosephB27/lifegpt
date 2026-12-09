#!/usr/bin/env python3
"""
lifegpt case v1.1, parametric CadQuery model. Joseph's six changes: docs/CASE_V1_1_CHANGES.md.
Reads every dimension from ../dimensions.yaml (case_v1_1 + the parts' own sections), writes ./out/v11_*.stl.

Built in stages. Done so far:
  stage 1  slim body: eased corners, chamfered back, Pi low on its pegs, screen turned 90 degrees across the top
           (window = the lit picture), one opening: USB-C
  stage 2  handle: big orange push-to-talk lever that comes out of the right side through a slot, nearly as tall as
           the body is thick. Its own part: a stub in the shell and a pin in the lid go into its ends. The switch module
           (red cap off) stands behind it and a nose on the lever's back presses its stem
  stage 3  front plate: three blocks split by hairline seams (screen / grille / label). The grille is a 14 x 11 grid
           of round holes closed by a thin plate, with a ring of shallow dimples round it; one pinhole for the mic;
           four corner circles and a debossed label on the bottom block; vents moved to the back
  stage 4  screen holder: a U-shaped frame under the screen with four hex sockets (crush ribs) for the standoffs, open
           at the cable end. Two tabs hook into the lid's end wall, one lid hook clicks under its other arm, posts in
           the shell hold it up when the case is closed, and a foot on it keeps the switch module down
  stage 5  closure: the lid hooks in at the top end (two rigid fingers), swings down and clicks on three tongues; an
           alignment lip; a coin slot; four tubes from the lid over the Pi's pegs keep the board down

  python3 case_v11.py            # build
  python3 case_v11.py --check    # numbers only
  python3 case_v11.py --sim      # handle: spring sums, then the solid parts swung through the press and dropped in

Coordinates as in dimensions.yaml: origin = Pi PCB bottom, lower-left corner; +X to the USB end; +Y to the GPIO
header; +Z up, lid face at z = TOP. Held upright (USB end up, looking at the face) the y-min wall is the right side.
"""
import math
import os
import sys

import cadquery as cq
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
D = yaml.safe_load(open(os.path.join(HERE, "..", "dimensions.yaml")))


def v(node):
    return node["value"] if isinstance(node, dict) and "value" in node else node


PI, S, C = D["raspberry_pi_4"], D["screen"], D["case_v1_1"]
FIT = D["print"]["fit_clearance"]
PI_L, PI_W, PI_T = v(PI["pcb_length"]), v(PI["pcb_width"]), v(PI["pcb_thickness"])
PI_HOLES, STANDOFF_OD = v(PI["mount_holes_xy"]), v(PI["standoff_od"])
PEG_D = v(PI["locating_peg"]["diameter"])
USB_TOP, JACK_OVERHANG = v(PI["usb_stack_top_z"]), v(PI["connector_overhang"])
JACKS_X0 = v(PI["jack_block"])[0]
MX, MY = (v(PI["tray_pocket"]["length"]) - PI_L) / 2, (v(PI["tray_pocket"]["width"]) - PI_W) / 2
UC = PI["ports"]["usb_c_power"]
UC_X, UC_Z, UC_OPEN, UC_R, UC_CH = v(UC["center_x"]), v(UC["center_z"]), v(UC["opening"]), v(UC["opening_radius"]), v(UC["opening_chamfer"])

S_L, S_W, S_T = v(S["pcb_length"]), v(S["pcb_width"]), v(S["pcb_thickness"])
G_W, G_H, G_T = v(S["glass_width"]), v(S["glass_height"]), v(S["glass_thickness"])
G_OFF_R, G_OFF_B = v(S["glass_offset_from_right_edge"]), v(S["glass_offset_from_bottom_edge"])
ACTIVE = v(S["active_area"])

WALL, FLOOR, SKIN = v(C["wall"]), v(C["floor"]), v(C["top_skin"])
STANDOFF_H = v(C["pi_standoff_height"])
GP = C["gpio_plug"]
PLUG_TOP = PI_T + v(GP["header_base"]) + v(GP["housing_length"])
TOP, SPLIT = v(C["top_z"]), v(C["split_z"])
EXT, EXPO, R_IN = v(C["corner"]["extent"]), v(C["corner"]["exponent"]), v(C["corner"]["inner_radius"])
CH_BACK, CH_CAV, CH_FACE = v(C["back_chamfer"]), v(C["cavity_chamfer"]), v(C["face_chamfer"])
SC = C["screen"]
LIP, WIN, G_CLR = v(SC["lip"]), v(SC["window_margin"]), v(SC["glass_clearance"])
ACT_C = v(SC["active_center_in_glass"])

B, H = D["button"], C["handle"]
BTN_L, BTN_W, BTN_T = v(B["pcb_length"]), v(B["pcb_width"]), v(B["pcb_thickness"])
BTN_SW_TOP, BTN_BODY = v(B["switch_body_top_from_pcb_bottom"]), v(B["switch_body_size"])
STEM_SZ, STEM_TOP, BTN_STEM = v(B["stem_size"]), v(B["stem_top_from_pcb_bottom"]), v(B["stem_offset_xy"])
BTN_HDR_TOP, BTN_HDR_W, BTN_PLUG_T = v(B["header_top_from_pcb_bottom"]), v(B["header_width"]), v(B["header_plug_thickness"])
PLUG_REACH = 16.0                                  # Dupont housing + the wire's bend, past the board's header end
PIV_X, PIV_D, POST_D, BORE = v(H["pivot_x"]), v(H["pivot_d"]), v(H["post_diameter"]), v(H["bore"])
POST_TOP, PIN_BOT, BOSS_D = v(H["post_top_z"]), v(H["pin_bottom_z"]), v(H["boss_diameter"])
HZ0, HZ1 = v(H["z"])
SLOT_END, SLOT_Z = v(H["slot_clearance"])
LU0, LU1 = v(H["lever_u"])
PEAK_U = v(H["peak_u"])
PR0, PR1 = v(H["proud"])
H_IN_TOP = v(H["inner_top_z"])
STEM_U, STEM_D, STEM_Z = v(H["stem_u"]), v(H["stem_tip_d"]), v(H["stem_z"])
NOSE_W, NOSE_TOP = v(H["nose"])
NOSE_GAP, STROKE = v(H["nose_gap"]), v(H["stroke"])
FL_LEN, FL_T = v(H["stop_flange"])
STOP_U, STOP_W, STOP_DEPTH = v(H["stop_rib"])
BEAM_L, BEAM_T, BEAM_GAP = v(H["nose_beam"])
LEAF_U0, LEAF_L, LEAF_T, LEAF_PRE = v(H["leaf"])
PRETRAVEL, SW_FORCE, E_PETG = v(H["switch"]["pretravel"]), v(H["switch"]["force"]), v(H["petg_modulus"])
CRD = H["cradle"]
RIB, LEDGE, RIB_REACH, CR_GAP = v(CRD["rib"]), v(CRD["ledge"]), v(CRD["rib_reach"]), v(CRD["front_gap"])
CPOST_W, CPOST_T, CPOST_BUT = v(CRD["post"])
MIC_BODY = v(C["mic_body"])
HEX_AF, HEX_L = v(S["hex_standoff"]["across_flats"]), v(S["hex_standoff"]["length"])
S_HOLES, SOCKET_BOX, CABLE_EXIT = v(S["mount_holes_xy"]), v(S["back_socket_box"]), v(S["cable_exit"])
PANEL_L, LEDGE_STEP = v(S["panel_length"]), v(S["ledge_step"])
HO = C["holder"]
HO_FLOOR, HO_ARM = v(HO["floor"]), v(HO["arm"])
SOCK_AF, SOCK_DEPTH, CRUSH_H, CRUSH_W = v(HO["socket"])
LEAD_AF, LEAD_D = v(HO["lead_in"])
POKE_D = v(HO["poke_hole"])
TABS = v(HO["tabs"])
TAB_IN, TAB_T, TAB_CLR = v(HO["tab"])
HOOK_T, HOOK_REACH, HOOK_GAP = v(HO["hook"])
HOOK_PAD, HOOK_CABLE = v(HO["hooks"]["pad_end"]), v(HO["hooks"]["cable_end"])
WIRE_POSTS = v(HO["wire_posts"])
WP_STEM, WP_CAP, WP_Z = v(HO["wire_post"])
SUPPORTS, SUP_GAP, FOOT_GAP = v(HO["supports"]), v(HO["support_gap"]), v(HO["foot_gap"])
REL_U, REL_Z, REL_D = v(HO["lever_relief"])
CL = C["closure"]
CL_LIP_H, CL_ENG, CL_FLAT = v(CL["split_lip"]), v(CL["engagement"]), v(CL["bump_flat"])
CL_CATCH, CL_LEAD = math.tan(math.radians(v(CL["catch_angle"]))), math.tan(math.radians(v(CL["lead_in_angle"])))
TG_W, TG_T, TG_GAP = v(CL["tongue"])
TONGUES = v(CL["tongues"])
FG_W, FG_T, FG_GAP = v(CL["finger"])
FINGERS = v(CL["fingers"])
ALIP_T, ALIP_D = v(CL["lip"])
PRY = v(CL["pry_notch"])
TUBE_ID, TUBE_OD, TUBE_GAP = v(CL["pi_tube"])
PEG_H = v(CL["pi_peg_height"])
FR = C["front"]
PITCH, HOLE_D, PLATE, DIMPLE = v(FR["pitch"]), v(FR["hole"]), v(FR["plate"]), v(FR["dimple_depth"])
ROWS, TOP_BLOCK, SEAM = v(FR["rows"]), v(FR["top_block"]), v(FR["seam"])
CC_D, CC_IN = v(FR["corner_circle"])
LABEL = v(FR["label"])
PINHOLE = v(FR["mic_pinhole"])
INLAY = v(FR["inlay"])
GB_T, GB_Y0, GB_Y1, GB_PEG, GB_PEG_H = v(FR["grille_back"])
RIB_X0, RIB_X1, RIB_Y0, RIB_Y1, RIB_GAP = v(CL["jack_rib"])
FEN_X0, FEN_X1, FEN_D, FEN_T, FEN_Z = v(CL["wire_fence"])
LEFT = v(C["lever_side"]) == "left"                # the lever, the switch and the screen's cable end are on the GPIO side
VENT_D, VENT_LOW, VENT_HIGH = v(FR["back_vents"])

Z_FLOOR_TOP = -STANDOFF_H
ZF = Z_FLOOR_TOP - FLOOR
Z_SKIN_BOT = TOP - SKIN
Z_GLASS = TOP - LIP                                # glass front face
Z_SPCB_FRONT = Z_GLASS - G_T
Z_SPCB_BACK = Z_SPCB_FRONT - S_T
Z_HT = Z_SPCB_BACK - HEX_L + SOCK_DEPTH            # holder top
Z_HB = Z_HT - SOCK_DEPTH - HO_FLOOR                # holder bottom
TAB_Z0, TAB_Z1 = Z_HT - TAB_T, Z_HT                # tabs: flush with the holder's screen-side face

# screen, turned: board-local (bx along the 58.3 length, by along the 35.6 width) -> x = SX0 + by, y = SY1 - bx
G_X0 = S_L - G_OFF_R - G_W                         # glass, board-local
ACT_BX, ACT_BY = G_X0 + ACT_C[0], G_OFF_B + ACT_C[1]   # centre of the picture, board-local
SX0 = PI_L + JACK_OVERHANG + v(C["bay_gap"])       # the board's x-min edge
SX = SX0 + S_W
YC = PI_W / 2                                      # the device's centre line: the Pi is centred between the side walls
SY1 = YC + ACT_BX                                  # the board's origin corner in y: picture centred across the device
SY = SY1 - S_L
IX0, IX1 = -MX, SX + v(SC["end_margin"])
IY0, IY1 = -MY, PI_W + MY
OX0, OY0, OX1, OY1 = IX0 - WALL, IY0 - WALL, IX1 + WALL, IY1 + WALL

# handle, in the right wall's frame: u = x - PIV_X, d = y - OY0 (0 = the wall's outer face). It turns about z
PIV_Y = OY0 + PIV_D
D_IN = WALL + v(H["lip"])                          # the lever's back face
TH_STOP = STROKE / STEM_U                          # radians from rest to the hard stop
D_CRADLE = STEM_D + CR_GAP                         # front of the switch cradle's columns
D_BODY = STEM_D + STEM_TOP - BTN_SW_TOP            # switch body's front
D_PCB_T = STEM_D + STEM_TOP - BTN_T                # switch board, switch side
D_PCB_B = STEM_D + STEM_TOP                        # switch board, solder side
SW_X = PIV_X + STEM_U                              # stem centre
SW_X0, SW_X1 = SW_X - (BTN_L - BTN_STEM[0]), SW_X + BTN_STEM[0]   # board: header end toward the Pi
SW_Z0 = STEM_Z - BTN_STEM[1]                       # board's lower edge


def s2c_r(bx0, by0, bx1, by1):
    """Board-local rectangle -> (x0, y0, x1, y1) in the case, with the lever on the right (y min) side."""
    return SX0 + by0, SY1 - bx1, SX0 + by1, SY1 - bx0


def s2c(bx0, by0, bx1, by1):
    """Board-local rectangle -> (x0, y0, x1, y1) in the case. With the lever on the left the screen is turned
    half a turn; its glass, holes and socket are centred across the board's width, so that is the same as
    mirroring it across the device."""
    x0, y0, x1, y1 = s2c_r(bx0, by0, bx1, by1)
    return (x0, 2 * YC - y1, x1, 2 * YC - y0) if LEFT else (x0, y0, x1, y1)


def ym(y):
    """A position across the device, given for the lever on the right."""
    return 2 * YC - y if LEFT else y


def flip(shape):
    """Everything in the top bay is modelled with the lever on the right (y min) side and mirrored across the
    device's centre line when it is on the left."""
    return shape.mirror("XZ", (0, YC, 0)) if LEFT else shape


WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)


# ---------------------------------------------------------------- helpers
def rbox(x0, y0, z0, x1, y1, z1, r=0.0):
    wp = cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
    return wp.edges("|Z").fillet(r) if r > 0 else wp


def cyl(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def eased_prism(x0, y0, x1, y1, z0, z1, e=None, n=None):
    """Prism whose corners are quarter superellipses: they start `e` from the corner and ease into the straight
    sides with no sudden change of curvature (a plain fillet has one)."""
    e, n = e or EXT, n or EXPO
    V = cq.Vector
    edges = []
    corners = [((x1 - e, y0 + e), -90), ((x1 - e, y1 - e), 0), ((x0 + e, y1 - e), 90), ((x0 + e, y0 + e), 180)]
    ends = []
    for (cx, cy), a0 in corners:
        pts = []
        for k in range(9):
            t = math.radians(k * 90 / 8)
            lx, ly = e * math.cos(t) ** (2 / n), e * math.sin(t) ** (2 / n)       # quarter in +x, +y
            a = math.radians(a0)
            pts.append(V(cx + lx * math.cos(a) - ly * math.sin(a), cy + lx * math.sin(a) + ly * math.cos(a), z0))
        a = math.radians(a0)
        t_in, t_out = V(-math.sin(a), math.cos(a), 0), V(-math.cos(a), -math.sin(a), 0)
        edges.append(cq.Edge.makeSpline(pts, tangents=[t_in, t_out]))
        ends.append((pts[0], pts[-1]))
    for i in range(4):
        edges.append(cq.Edge.makeLine(ends[i][1], ends[(i + 1) % 4][0]))
    face = cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))
    return cq.Workplane("XY").add(cq.Solid.extrudeLinear(face, V(0, 0, z1 - z0)))


def port_cut(cx, cz, w, h, r, ch, y_out, y_in):
    """Opening through the y-min wall with rounded corners, flared by ch at the outer face."""
    cut = cq.Workplane("XY").box(w, y_in - y_out + 2, h).edges("|Y").fillet(r).translate((cx, (y_in + y_out) / 2, cz))
    big = cq.Sketch().rect(w + 2 * ch, h + 2 * ch).vertices().fillet(r + ch)
    small = cq.Sketch().rect(w, h).vertices().fillet(r)
    flare = cq.Workplane("XY").placeSketch(big, small.moved(cq.Location(cq.Vector(0, 0, ch + 0.01)))).loft()
    return cut.union(flare.rotate((0, 0, 0), (1, 0, 0), -90).translate((cx, y_out - 0.01, cz)))


# ---------------------------------------------------------------- body
def body():
    """The closed outer form, hollow: shell and lid are cut from it at the split."""
    b = eased_prism(OX0, OY0, OX1, OY1, ZF, TOP)
    b = b.faces("<Z").chamfer(CH_BACK).faces(">Z").chamfer(CH_FACE)
    cav = rbox(IX0, IY0, Z_FLOOR_TOP, IX1, IY1, Z_SKIN_BOT, R_IN).faces("<Z").chamfer(CH_CAV)
    return b.cut(cav)


def bottom_shell():
    big = 400
    shell = body().intersect(rbox(-big, -big, ZF - 1, big, big, SPLIT))
    # Pi: four low standoffs, each with a peg up through the board's hole
    for hx, hy in PI_HOLES:
        shell = shell.union(cyl(hx, hy, Z_FLOOR_TOP - 0.01, 0, STANDOFF_OD))
        shell = shell.union(cyl(hx, hy, -0.01, PI_T + PEG_H, PEG_D).faces(">Z").chamfer(0.4))
    # the one opening: USB-C power, sized for the plug's grip. No micro-HDMI opening (change 6)
    shell = shell.cut(port_cut(UC_X, UC_Z, UC_OPEN[0], UC_OPEN[1], UC_R, UC_CH, OY0, IY0))
    return closure_shell(back_vents(handle_shell(shell)))


# ---------------------------------------------------------------- handle and switch
def outer(u):
    """The lever's outer face at rest, as -d: it rises from the pivot to the peak."""
    return -(PR0 + (PR1 - PR0) * max(u, 0) / PEAK_U)


def poly(pts, z0, z1):
    return cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0))


def handle(theta=0.0, free=False, with_leaf=True):
    """The lever. theta = degrees pressed in from rest. free=True is the part as printed: the return leaf is
    bent in LEAF_PRE at its tip; in the case the switch cradle holds it straight. with_leaf=False leaves the leaf
    off: it bends against the cradle as the lever turns, which a rigid copy cannot show.
    It prints standing on its bottom end face (z = HZ0): everything on it starts at that plane."""
    pts = [(LU0, 0.0), (0, -PR0), (PEAK_U - 1.5, outer(PEAK_U - 1.5)), (PEAK_U + 0.6, outer(PEAK_U) + 0.5),
           (LU1, -3.0), (LU1, D_IN), (LU0, D_IN)]
    h = poly(pts, HZ0, HZ1).faces(">Z").chamfer(0.6).faces("<Z").chamfer(0.3)
    h = h.union(cyl(0, PIV_D, HZ0, HZ1, BOSS_D))
    top = H_IN_TOP
    # rest stop: a tab past the slot's end, behind the wall
    h = h.union(rbox(LU1 - 0.4, WALL + 0.05, HZ0, LU1 + SLOT_END + FL_LEN, WALL + 0.05 + FL_T, top))
    # the nose stands on a beam behind the lever's back
    b0, b1 = D_IN + BEAM_GAP, D_IN + BEAM_GAP + BEAM_T
    u_root, nose_u1 = STEM_U - BEAM_L, STEM_U + NOSE_W / 2
    h = h.union(rbox(u_root - 2.0, D_IN - 0.1, HZ0, u_root, b1, top))
    h = h.union(rbox(u_root - 0.01, b0, HZ0, nose_u1, b1, top))
    h = h.union(rbox(STEM_U - NOSE_W / 2, b1 - 0.01, HZ0, nose_u1, STEM_D - NOSE_GAP, NOSE_TOP))
    # return leaf, further in: its tip rests on the front of the switch cradle
    l1 = D_CRADLE - 0.02
    leaf = rbox(LEAF_U0 - 0.01, l1 - LEAF_T, HZ0, LEAF_U0 + LEAF_L, l1, top)
    if free:
        leaf = leaf.rotate((LEAF_U0, l1 - LEAF_T / 2, 0), (LEAF_U0, l1 - LEAF_T / 2, 1), math.degrees(LEAF_PRE / LEAF_L))
    h = h.union(rbox(LEAF_U0 - 2.0, D_IN - 0.1, HZ0, LEAF_U0, l1, top))
    if with_leaf:
        h = h.union(leaf)
    # beside the screen the back is cut away: the screen's cable leaves toward the lever
    h = h.cut(rbox(REL_U, REL_D, REL_Z, LU1 + 1, D_IN + 1, HZ1 + 1))
    # the bottom end's top corner is eased: the lid's wall passes it as the lid swings shut
    h = h.cut(cq.Workplane("XZ").polyline([(LU0 - 0.1, HZ1 + 0.1), (LU0 + 1.5, HZ1 + 0.1), (LU0 - 0.1, HZ1 - 7.0)]).close()
              .extrude(20).translate((0, 10 if True else 0, 0)))
    # holes for the shell's stub and the lid's pin
    h = h.cut(cyl(0, PIV_D, HZ0 - 1, POST_TOP + 0.4, BORE)).cut(cyl(0, PIV_D, PIN_BOT - 0.4, HZ1 + 1, BORE))
    h = h.translate((PIV_X, OY0, 0))
    return flip(h.rotate((PIV_X, PIV_Y, 0), (PIV_X, PIV_Y, 1), theta) if theta else h)


def handle_slot():
    """The slot through the right wall that the lever comes out of. It crosses the split: shell and lid each lose
    their half."""
    return flip(rbox(PIV_X + LU0 - SLOT_END, OY0 - 0.1, HZ0 - SLOT_Z, PIV_X + LU1 + SLOT_END, OY0 + WALL + 0.1, HZ1 + SLOT_Z))


def handle_shell(shell):
    """What the shell gets for the lever and the switch: its half of the slot, the stub the lever turns on, the
    hard stop, and the cradle the switch module drops into."""
    floor = Z_FLOOR_TOP - 0.01
    y = lambda d: OY0 + d
    shell, add = shell.cut(handle_slot()), []
    add.append(rbox(PIV_X - 3.5, y(0.6), floor, PIV_X + 3.5, y(4.6), HZ0 - SLOT_Z, 0))
    add.append(cyl(PIV_X, PIV_Y, floor, POST_TOP, POST_D).faces(">Z").chamfer(0.4))
    # hard stop: the lever's back lands on it at the end of the stroke
    xs, ds = PIV_X + STOP_U, D_IN + TH_STOP * STOP_U
    add.append(rbox(xs - STOP_W / 2, y(ds), floor, xs + STOP_W / 2, y(ds + STOP_DEPTH), H_IN_TOP))
    m, top = BTN_BODY / 2 + FIT, SPLIT - 0.4
    for s in (-1, 1):
        xa, xb = sorted((SW_X + s * m, SW_X + s * (m + RIB)))
        add.append(rbox(xa, y(D_CRADLE), floor, xb, y(D_BODY + RIB_REACH), top))
        xa, xb = sorted((SW_X + s * (m - LEDGE), SW_X + s * (m + 0.01)))
        add.append(rbox(xa, y(D_CRADLE), floor, xb, y(D_BODY - 0.15), top))
    add.append(rbox(SW_X - CPOST_W / 2, y(D_PCB_B + 0.1), floor, SW_X + CPOST_W / 2, y(D_PCB_B + 0.1 + CPOST_T), top))
    back = D_PCB_B + 0.1 + CPOST_T
    add.append(cq.Workplane("YZ").polyline([(y(back - 0.01), floor), (y(back + CPOST_BUT), floor), (y(back - 0.01), top - 1)])
                        .close().extrude(1.6).translate((SW_X - 0.8, 0, 0)))
    if SW_Z0 > Z_FLOOR_TOP:
        add.append(rbox(SW_X0, y(D_PCB_T), floor, SW_X1, y(D_PCB_B), SW_Z0))
    # what the screen holder rests on when the case is closed: two posts and the top-end switch column, made taller
    for px, py in SUPPORTS:
        add += [cyl(px, py, floor, Z_HB - SUP_GAP, 4.0), cyl(px, py, floor, Z_FLOOR_TOP + 1.5, 6.5)]
    xa = SW_X + m
    add.append(rbox(xa, y(D_CRADLE), top - 0.01, xa + RIB, y(D_BODY + RIB_REACH), Z_HB - SUP_GAP))
    extra = add[0]
    for part in add[1:]:
        extra = extra.union(part)
    return shell.union(flip(extra))


def screen_pts():
    """The screen's four mounting holes, in the case."""
    return [(SX0 + hy, ym(SY1 - hx)) for hx, hy in S_HOLES]


def hex_socket(x, y, z0, z1, af=None):
    """What a socket removes: a hex with three crush ribs left standing on alternate flats, a wider mouth, a poke hole."""
    ac = lambda af: af / math.cos(math.radians(30))
    hexp = lambda af, za, zb: cq.Workplane("XY").polygon(6, ac(af)).extrude(zb - za).rotate((0, 0, 0), (0, 0, 1), 30).translate((0, 0, za))
    af = af or SOCK_AF
    cut = hexp(af, z0, z1 + 0.1)
    for a in (0, 120, 240):
        rib = rbox(-CRUSH_W / 2, af / 2 - CRUSH_H, z0 - 0.1, CRUSH_W / 2, af / 2 + 0.3, z1 - LEAD_D)
        cut = cut.cut(rib.rotate((0, 0, 0), (0, 0, 1), a))
    cut = cut.union(hexp(af + LEAD_AF, z1 - LEAD_D, z1 + 0.1)).union(cyl(0, 0, z0 - HO_FLOOR - 0.1, z0 + 0.1, POKE_D))
    return cut.translate((x, y, 0))


def screen_holder():
    """The screen's holder. Push the four hex standoffs into its sockets, lay the screen on them and put the
    screen's four screws in from the front: the sockets keep the standoffs from turning. Hook its two tabs into
    the lid's end wall and swing the other arm in until the lid's two hooks click under it. Prints flat with the
    screen-side face (socket mouths, tabs) on the bed: nothing overhangs, so no support."""
    x0, y0, x1, y1 = s2c_r(0, 0, S_L, S_W)
    ho = rbox(x0, y0, Z_HB, x1, y1, Z_HT)
    ho = ho.cut(rbox(x0 + HO_ARM, y0 - 1, Z_HB - 1, x1 - HO_ARM, y1 - HO_ARM, Z_HT + 1))      # open at the cable end
    tip = IX1 + TAB_IN
    for ya, yb in TABS:
        tab = cq.Workplane("XZ").polyline([(x1 - 0.01, TAB_Z0), (tip - 0.4, TAB_Z0), (tip, TAB_Z0 + 0.4), (tip, TAB_Z1), (x1 - 0.01, TAB_Z1)]).close()
        ho = ho.union(tab.extrude(-(yb - ya)).translate((0, ya, 0)))
    # foot over the switch board's top edge
    fx0, fx1 = max(x1 - HO_ARM, SW_X0), min(x1, SW_X1)
    ho = ho.union(rbox(fx0, OY0 + D_PCB_T, SW_Z0 + BTN_W + FOOT_GAP, fx1, OY0 + D_PCB_B, Z_HB + 0.01))
    ho = flip(ho)
    for px, py in screen_pts():
        ho = ho.cut(hex_socket(px, py, Z_HT - SOCK_DEPTH, Z_HT))
    return ho


def lid_hooks():
    """The lid's two springy hooks under the holder's lower arm (the one beside the Pi's jacks): one under its outer
    edge at the pad-row end, beside the Ethernet jack, and one under its free end at the cable end."""
    x0, y0, _, _ = s2c_r(0, 0, S_L, S_W)
    z_tip, out = Z_HB - HOOK_GAP, HOOK_GAP + HOOK_REACH
    prof = lambda a, lead: [(a - 0.01, z_tip), (a + out, z_tip), (a + out, z_tip - 0.3), (a - 0.01, z_tip - 0.3 - lead)]
    ya, yb, lead = HOOK_PAD
    hx1 = x0 - HOOK_GAP
    pad = rbox(hx1 - HOOK_T, ya, z_tip - 0.3 - lead, hx1, yb, Z_SKIN_BOT + 0.01)
    pad = pad.union(cq.Workplane("XZ").polyline(prof(hx1, lead)).close().extrude(-(yb - ya)).translate((0, ya, 0)))
    xa, xb, lead = HOOK_CABLE
    hy1 = y0 - HOOK_GAP
    cab = rbox(xa, hy1 - HOOK_T, z_tip - 0.3 - lead, xb, hy1, Z_SKIN_BOT + 0.01)
    cab = cab.union(cq.Workplane("YZ").polyline(prof(hy1, lead)).close().extrude(xb - xa).translate((xa, 0, 0)))
    return flip(pad.union(cab))


def wire_posts():
    """Two posts hanging from the lid's skin over the Pi's processor: the spare length of the screen's and the
    button's wires is wound round them, so it stays in the lid while the case is closed."""
    posts = None
    for px, py in WIRE_POSTS:
        flare = (WP_CAP - WP_STEM) / 2
        p = cyl(px, py, WP_Z, Z_SKIN_BOT + 0.01, WP_STEM).union(cyl(px, py, WP_Z, WP_Z + 0.8, WP_CAP))
        cone = cq.Workplane("XY").circle(WP_CAP / 2).workplane(offset=flare).circle(WP_STEM / 2).loft().translate((px, py, WP_Z + 0.79))
        p = p.union(cone)
        posts = p if posts is None else posts.union(p)
    return posts


def holder_lid(top):
    """What the lid gets for the holder: a groove in the end wall for its tabs, the two hooks, and room for the
    strip of circuit beside the glass. The groove's lip (the face the tabs rest on) prints as a short overhang on
    the face-down lid and sags a little: TAB_CLR allows for it."""
    for ya, yb in TABS:
        top = top.cut(flip(rbox(IX1 - 0.1, ya - 0.3, TAB_Z0 - TAB_CLR, IX1 + TAB_IN + 0.15, yb + 0.3, TAB_Z1 + 0.3)))
    top = top.union(lid_hooks()).union(wire_posts())
    sx0, sy0, sx1, sy1 = s2c(G_X0 - (PANEL_L - G_W), G_OFF_B, G_X0, G_OFF_B + G_H)
    return top.cut(rbox(sx0 - G_CLR, sy0 - G_CLR, Z_SKIN_BOT - 0.1, sx1 + G_CLR, sy1 + G_CLR, Z_GLASS - LEDGE_STEP + 0.2))


# ---------------------------------------------------------------- closure
def on_wall(wall, pts, c0, c1):
    """Prism from (d, z) points, d = depth in from the wall's outer face, running along the wall from c0 to c1.
    Walls: sd = the SD-card end (x min), top = the top end (x max), gpio = the GPIO side (y max), right = y min."""
    if wall in ("sd", "top"):
        xz = [((OX0 + d) if wall == "sd" else (OX1 - d), z) for d, z in pts]
        p = cq.Workplane("XZ").polyline(xz).close().extrude(c1 - c0)
        bb = p.val().BoundingBox()
        return p.translate((0, c0 - bb.ymin, 0))
    yz = [((OY1 - d) if wall == "gpio" else (OY0 + d), z) for d, z in pts]
    return cq.Workplane("YZ").polyline(yz).close().extrude(c1 - c0).translate((c0, 0, 0))


def catch_z(gap):
    """Heights of a bump that stands `gap` off the wall: top of its catch face, nose, where the lead-in ends, tip."""
    zc = SPLIT - CL_LIP_H                           # where the shell's catch face meets the wall's inner face
    bump = CL_ENG + gap
    z_bump = zc + gap / CL_CATCH
    z_nose = z_bump - bump / CL_CATCH
    z_lead = z_nose - CL_FLAT - bump / CL_LEAD
    return zc, bump, z_bump, z_nose, z_lead, z_lead - CL_FLAT


def catch_pocket(wall, c, half, gap):
    zc, bump, _, _, _, z_tip = catch_z(gap)
    depth, floor = CL_ENG + 0.3, z_tip - CL_FLAT
    pts = [(WALL + 0.01, zc + 0.01 / CL_CATCH), (WALL - depth, zc - depth / CL_CATCH), (WALL - depth, floor), (WALL + 0.01, floor)]
    return on_wall(wall, pts, c - half - 0.5, c + half + 0.5)


def closure_shell(shell):
    """Blind pockets in the shell's walls, cut from the inside: a sloped ceiling each bump sits under."""
    for wall, c in TONGUES:
        shell = shell.cut(catch_pocket(wall, c, TG_W / 2, TG_GAP))
    for c in FINGERS:
        shell = shell.cut(catch_pocket("top", ym(c), FG_W / 2, FG_GAP))
    return shell


def closure_lid(top, tongues=True):
    # alignment lip: drops ALIP_D into the shell; above the split it runs up the wall and tapers out at 45 degrees
    d0, d1 = WALL + FIT, WALL + FIT + ALIP_T
    lip = [(d0, SPLIT - ALIP_D + 0.4), (d0 + 0.4, SPLIT - ALIP_D), (d1, SPLIT - ALIP_D), (d1, SPLIT + 1.0), (WALL - 0.01, SPLIT + 1.0 + d1 - WALL),
           (WALL - 0.01, SPLIT), (d0, SPLIT)]
    runs = [("sd", 9.0 + TG_W / 2 + 2.0, 47.0 - TG_W / 2 - 2.0)]
    lever_wall = "gpio" if LEFT else "right"
    for wall in ("right", "gpio"):                  # along each side: up to the lever or the screen, with a gap at each tongue
        end = PIV_X + LU0 - SLOT_END - 2.0 if wall == lever_wall else SX0 - 3.0
        xa = IX0 + 3.0
        for c in sorted(t[1] for t in TONGUES if t[0] == wall and t[1] < end) + [None]:
            xb = (c - TG_W / 2 - 2.0) if c is not None else end
            runs.append((wall, xa, xb))
            xa = (c + TG_W / 2 + 2.0) if c is not None else xb
    for wall, c0, c1 in runs:
        top = top.union(on_wall(wall, lip, c0, c1))
    # rigid hook fingers at the top end: they go in first, with the lid tilted
    zc, bump, z_bump, z_nose, z_lead, z_tip = catch_z(FG_GAP)
    fd, z0 = WALL + FG_GAP, SPLIT + 0.3
    finger = [(WALL - 0.01, z0), (WALL - 0.01, z0 + 0.7 + FG_GAP + FG_T), (fd + FG_T, z0 + 0.7), (fd + FG_T, z_tip), (fd, z_tip), (fd, z_lead),
              (fd - bump, z_nose - CL_FLAT), (fd - bump, z_nose), (fd, z_bump), (fd, z0)]
    for c in FINGERS:
        top = top.union(on_wall("top", finger, ym(c) - FG_W / 2, ym(c) + FG_W / 2))
    # springy tongues: each hangs from the skin just inside the wall, bump toward the wall
    if tongues:
        zc, bump, z_bump, z_nose, z_lead, z_tip = catch_z(TG_GAP)
        td = WALL + TG_GAP
        tongue = [(td, Z_SKIN_BOT + 0.01), (td, z_bump), (td - bump, z_nose), (td - bump, z_nose - CL_FLAT), (td, z_lead), (td, z_tip),
                  (td + TG_T, z_tip), (td + TG_T, Z_SKIN_BOT - TG_T), (td + 2 * TG_T, Z_SKIN_BOT + 0.01)]
        for wall, c in TONGUES:
            top = top.union(on_wall(wall, tongue, c - TG_W / 2, c + TG_W / 2))
    # coin slot at the SD-card end
    pc, pw, ph, pd = PRY
    top = top.cut(rbox(OX0 - 0.1, pc - pw / 2, SPLIT - 0.1, OX0 + pd, pc + pw / 2, SPLIT + ph))
    # tubes over the Pi's two pegs at the SD-card end
    for hx, hy in PI_HOLES:
        if hx > PI_L / 2:
            continue                                # the jack end is held by the rib below: tubes there would stand in the grille
        tube = cyl(hx, hy, PI_T + TUBE_GAP, Z_SKIN_BOT + 0.01, TUBE_OD).cut(cyl(hx, hy, PI_T, PI_T + PEG_H + 1.0, TUBE_ID)).cut(cyl(hx, hy, PI_T, PI_T + TUBE_GAP + 0.6, TUBE_ID + 0.8))
        top = top.union(tube)
    # a rib over the front of the USB stacks: the Pi's jack end cannot lift
    top = top.union(rbox(RIB_X0, RIB_Y0, USB_TOP + RIB_GAP, RIB_X1, RIB_Y1, Z_SKIN_BOT + 0.01))
    # a thin wall between the wires and the lever's back
    top = top.union(flip(rbox(FEN_X0, OY0 + FEN_D, FEN_Z, FEN_X1, OY0 + FEN_D + FEN_T, Z_SKIN_BOT + 0.01)))
    return top


def closure_checks():
    """The lid on the shell: closed, lifted, and swung in about the top end with its tongues left off (they bend)."""
    ld, sh = lid(), bottom_shell()
    st, sw, sp = stand_ins(), switch_parts(), screen_parts()
    inside = st["pi"].union(st["mic"]).union(st["switch"]).union(handle(0)).union(sp["cable"])
    ok = True

    def expect(label, good, detail=""):
        nonlocal ok
        ok &= good
        print(f"  {'ok  ' if good else 'FAIL'} {label}{detail}")

    print("Lid:")
    w = vol(ld, sh)
    expect("closed, lid clear of the shell", w < 0.02, f" ({w:.2f} mm3 shared)")
    w = vol(ld, inside)
    expect("closed, lid clear of the Pi, mic, switch, lever and screen cable", w < 0.02, f" ({w:.2f} mm3 shared)")
    w = vol(ld, sp["board"].union(sp["standoffs"]).union(sp["socket"]))
    expect("lid clear of the screen's board, standoffs and cable socket", w < 0.02, f" ({w:.2f} mm3 shared)")
    w = vol(ld.translate((0, 0, 1.0)), sh)
    expect(f"lifted 1.0 straight up: the {len(TONGUES) + len(FINGERS)} catches hold", w > 1.0, f" ({w:.1f} mm3 shared)")
    w = vol(st["pi"].translate((0, 0, 0.8)), ld)
    expect("Pi lifted 0.8 meets the lid's tubes and the rib over its jacks", w > 0.5)
    rigid = lid(tongues=False)
    for ang in (14, 10, 8, 6, 4, 3, 2, 1):
        swung = rigid.rotate((OX1, 0, SPLIT), (OX1, 1, SPLIT), ang)
        w = vol(swung, sh.union(inside))
        expect(f"swinging in, {ang} degrees open: lid (tongues apart) clear of the shell and what is in it", w < 0.05, f" ({w:.2f} mm3 shared)")
    for gap, t, length, name in ((TG_GAP, TG_T, Z_SKIN_BOT - catch_z(TG_GAP)[3], "tongues"),):
        strain = 150 * t * CL_ENG / length ** 2
        k = E_PETG * TG_W * t ** 3 / (4 * length ** 3)
        expect(f"{name}: {CL_ENG} of flex over {length:.1f} = {strain:.2f} % strain (under 1.2), about {k * CL_ENG:.0f} N each to flex", strain < 1.2)
    print("Lid checks:", "all passed" if ok else "FAILED")
    return ok


def handle_lid(top):
    """The lid's half of the slot, and the pin that goes into the lever's top end."""
    top = top.cut(handle_slot())
    return top.union(flip(cyl(PIV_X, PIV_Y, PIN_BOT, Z_SKIN_BOT + 0.01, POST_D).faces("<Z").chamfer(0.4)))


def discs(points, z0, z1, d):
    """Many cylinders as one solid."""
    return cq.Workplane("XY").pushPoints(points).circle(d / 2).extrude(z1 - z0).translate((0, 0, z0))


def grid_y(k):
    """Column k of the face grid: 14 columns centred on the width."""
    cols = round((OY1 - OY0) / PITCH)
    return (OY0 + OY1) / 2 + (k - (cols - 1) / 2) * PITCH, cols


def grid_points():
    """The grille's circles: (deep ones, the ring of shallow ones, the deep one nearest the mic), and the two seams."""
    x_seam1 = OX1 - TOP_BLOCK
    x_seam0 = x_seam1 - ROWS * PITCH
    cols = grid_y(0)[1]
    deep, shallow, near = [], [], None
    mic_xy = (PI_L + JACK_OVERHANG, 27.0)
    for i in range(ROWS):
        for k in range(cols):
            pt = (x_seam0 + (i + 0.5) * PITCH, grid_y(k)[0])
            if i in (0, ROWS - 1) or k in (0, cols - 1):
                shallow.append(pt)
            else:
                deep.append(pt)
                if near is None or math.dist(pt, mic_xy) < math.dist(near, mic_xy):
                    near = pt
    return deep, shallow, near, x_seam0, x_seam1


def peg_points():
    """Where the lid's five pegs for the backing sheet stand: on the webs between four holes, near the grille's
    corners and in its middle."""
    _, _, _, x_seam0, _ = grid_points()
    xs, ys = [x_seam0 + PITCH, x_seam0 + (ROWS - 1) * PITCH], [YC - 5 * PITCH, YC + 5 * PITCH]
    return [(x, y) for x in xs for y in ys] + [(x_seam0 + 5 * PITCH, YC)]


def inlays():
    """What is printed in another colour in the lid's face: (the grille block's skin, the logo and corner dots).
    Both are cut out of the finished lid by lid_bodies()."""
    _, _, _, x_seam0, x_seam1 = grid_points()
    black = rbox(x_seam0 + SEAM / 2, OY0 - 1, Z_SKIN_BOT, x_seam1 - SEAM / 2, OY1 + 1, TOP + 1)
    corners = [(x, y) for x in (OX0 + CC_IN, x_seam0 - CC_IN) for y in (OY0 + CC_IN, OY1 - CC_IN)]
    white = discs(corners, TOP - INLAY, TOP + 1, CC_D)
    # label: reads across the device when it is held upright (letters stand toward the top end)
    word, h, suffix, hs = LABEL
    xb, y_left = x_seam0 - CC_IN - CC_D / 2 - 6.0 - h, OY1 - CC_IN - CC_D / 2 - 3.0
    big = cq.Workplane("XY").text(word, h, -INLAY - 1, halign="left", valign="bottom", kind="bold")
    w = big.val().BoundingBox().xlen
    small = cq.Workplane("XY").text(suffix, hs, -INLAY - 1, halign="left", valign="bottom", kind="bold").translate((w + 1.2, h - hs, 0))
    label = big.union(small).rotate((0, 0, 0), (0, 0, 1), -90).translate((xb, y_left, TOP + 1))
    return black, white.union(label)


def front_plate(top):
    """The face, in the MIC FX's manner. From the top end: screen block, grille block, label block. The grille's
    centre holes go through the skin (their floor is the backing sheet, grille_back); the ring round them is
    shallow dimples, because it lies over the walls. The logo and the corner dots are flush: they are bodies of
    their own in the print (see inlays)."""
    deep, shallow, near, x_seam0, x_seam1 = grid_points()
    top = top.cut(discs(deep, Z_SKIN_BOT - 0.1, TOP + 0.1, HOLE_D)).cut(discs(shallow, TOP - DIMPLE, TOP + 0.1, HOLE_D))
    for xs in (x_seam0, x_seam1):
        top = top.cut(rbox(xs - SEAM / 2, OY0 - 1, TOP - DIMPLE, xs + SEAM / 2, OY1 + 1, TOP + 0.1))
    pegs = discs(peg_points(), Z_SKIN_BOT - GB_PEG_H, Z_SKIN_BOT + 0.01, GB_PEG).faces("<Z").chamfer(0.3)
    return top.union(pegs)


def grille_back():
    """The thin sheet behind the grille's holes: their floor, so nothing inside shows. Five tight six-sided
    holes take the lid's pegs. One pinhole in front of the mic. Prints flat, the side that shows on the bed."""
    deep, _, near, x_seam0, x_seam1 = grid_points()
    sheet = rbox(x_seam0 + PITCH - 2.0, GB_Y0, Z_SKIN_BOT - GB_T, x_seam1 - PITCH + 1.75, GB_Y1, Z_SKIN_BOT, 1.0)
    for px, py in peg_points():
        sheet = sheet.cut(cq.Workplane("XY").polygon(6, GB_PEG / math.cos(math.radians(30))).extrude(GB_T + 0.2).translate((px, py, Z_SKIN_BOT - GB_T - 0.1)))
    if PINHOLE:
        sheet = sheet.cut(cyl(near[0], near[1], Z_SKIN_BOT - GB_T - 0.1, Z_SKIN_BOT + 0.1, PINHOLE))
    return sheet


def lid_bodies():
    """The lid split into the three bodies the AMS prints in one go: grey, black (the grille block's skin),
    white (logo and corner dots). Loaded together in the slicer they are one object with three parts."""
    full = lid()
    black, white = inlays()
    return {"lid_grey": full.cut(black).cut(white), "lid_black": full.intersect(black), "lid_white": full.intersect(white)}


def back_vents(shell):
    """Round holes through the back, on the face's grid: one band below the processor and one above it."""
    cols = grid_y(0)[1]
    pts = []
    for x0, x1 in (VENT_LOW, VENT_HIGH):
        x = x0
        while x <= x1 + 1e-6:
            for k in range(2, cols - 2):
                y = grid_y(k)[0]
                if all(math.hypot(x - hx, y - hy) > STANDOFF_OD / 2 + VENT_D / 2 + 1.0 for hx, hy in PI_HOLES):
                    pts.append((x, y))
            x += PITCH
    return shell.cut(discs(pts, ZF - 0.1, Z_FLOOR_TOP + 0.1, VENT_D))


def switch_parts():
    """The switch module where the cradle holds it, cap off: for pictures and the handle checks."""
    y = lambda d: OY0 + d
    pin = D_PCB_B - BTN_HDR_TOP + 0.32
    return {k: flip(part) for k, part in {
        "board": rbox(SW_X0, y(D_PCB_T), SW_Z0, SW_X1, y(D_PCB_B), SW_Z0 + BTN_W),
        "body": rbox(SW_X - BTN_BODY / 2, y(D_BODY), STEM_Z - BTN_BODY / 2, SW_X + BTN_BODY / 2, y(D_PCB_T), STEM_Z + BTN_BODY / 2),
        "stem": rbox(SW_X - STEM_SZ / 2, y(STEM_D), STEM_Z - STEM_SZ / 2, SW_X + STEM_SZ / 2, y(D_BODY), STEM_Z + STEM_SZ / 2),
        "plug": rbox(SW_X0 - PLUG_REACH, y(pin - BTN_PLUG_T / 2), STEM_Z - BTN_HDR_W / 2, SW_X0 + 3.0, y(pin + BTN_PLUG_T / 2),
                     STEM_Z + BTN_HDR_W / 2),
    }.items()}


def vol(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


def spring_sums():
    """Beam formulas for the two springs and what the finger feels."""
    h_in = H_IN_TOP - HZ0
    k_beam = E_PETG * h_in * BEAM_T ** 3 / (4 * BEAM_L ** 3)       # N/mm at the nose
    arm = LEAF_U0 + LEAF_L - 1.5                                   # where the leaf's tip bears on the cradle
    k_leaf = E_PETG * h_in * LEAF_T ** 3 / (4 * LEAF_L ** 3)       # N/mm at the leaf's tip
    out = [f"Nose beam {BEAM_L:.0f} x {BEAM_T} x {h_in:.1f}: {k_beam:.1f} N/mm. Return leaf {LEAF_L:.0f} x {LEAF_T} x {h_in:.1f}: "
           f"{k_leaf:.2f} N/mm, bent {LEAF_PRE} in place = {k_leaf * LEAF_PRE:.2f} N holding the lever out"]
    worst = 0
    for F, pt, name in ((SW_FORCE[0], PRETRAVEL[0], "lightest, shortest switch"), (sum(SW_FORCE) / 2, PRETRAVEL[1], "typical switch"),
                        (SW_FORCE[1], PRETRAVEL[2], "stiffest, longest switch")):
        stroke = NOSE_GAP + pt + F / k_beam
        th = stroke / STEM_U
        free = k_leaf * (LEAF_PRE + arm * NOSE_GAP / STEM_U) * arm / STEM_U
        finger = (F * STEM_U + k_leaf * (LEAF_PRE + arm * th) * arm) / STEM_U
        worst = max(worst, stroke)
        out.append(f"  {name} ({F:.1f} N, {pt} mm): {NOSE_GAP} mm of free travel at up to {free:.1f} N, then the click after "
                   f"{stroke:.2f} of the {STROKE} stroke at {finger:.1f} N (finger over the switch); the peak moves {th * PEAK_U:.2f} mm")
    if STROKE - worst < 0.15:
        warn(f"Handle: the stiffest switch clicks {STROKE - worst:.2f} before the hard stop (needs 0.15). Raise handle.stroke.")
    over = STROKE - NOSE_GAP - PRETRAVEL[0]
    e_beam = 150 * BEAM_T * over / BEAM_L ** 2
    e_leaf = 150 * LEAF_T * (LEAF_PRE + arm * TH_STOP) / LEAF_L ** 2
    out.append(f"Squeezed to the stop: the peak moves {TH_STOP * PEAK_U:.2f} mm, {math.degrees(TH_STOP):.1f} degrees. The switch sees at most "
               f"{SW_FORCE[1] + k_beam * over:.0f} N (the rest goes into the stop rib). Bending strain: nose beam {e_beam:.2f} %, "
               f"leaf {e_leaf:.2f} % (keep under 1.5)")
    for name, e in (("nose beam", e_beam), ("return leaf", e_leaf)):
        if e > 1.5:
            warn(f"Handle: the {name} bends to {e:.2f} % strain (limit 1.5).")
    return out


def sim():
    """Swing the solid lever through its press and drop it in from above, against the shell, the lid, the switch,
    the Pi, the mic and the screen."""
    for line in spring_sums():
        print(line)
    case = bottom_shell().union(lid())
    sw, extra = switch_parts(), stand_ins()
    fixed = sw["board"].union(sw["body"]).union(sw["plug"]).union(extra["pi"]).union(extra["mic"]).union(extra["screen"])
    stop, touch = math.degrees(TH_STOP), math.degrees(NOSE_GAP / STEM_U)
    ok = True

    def expect(label, value, want_zero):
        nonlocal ok
        good = (value < 0.02) if want_zero else (value > 0.02)
        ok &= good
        print(f"  {'ok  ' if good else 'FAIL'} {label}: {value:.2f} mm3 shared")

    print("Swing:")
    expect("at rest, lever and case", vol(handle(0), case), True)
    expect("pulled out 0.3 degrees, the lever's rest tab is on the wall", vol(handle(-0.3), case), False)
    expect(f"just before the nose meets the stem ({touch - 0.1:.2f} deg), lever and stem", vol(handle(touch - 0.1), sw["stem"]), True)
    expect(f"just after ({touch + 0.2:.2f} deg), lever and stem", vol(handle(touch + 0.2), sw["stem"]), False)
    expect(f"just before the stop ({stop - 0.1:.2f} deg), lever (leaf apart) and case", vol(handle(stop - 0.1, with_leaf=False), case), True)
    over = handle(stop + 0.3, with_leaf=False).intersect(case)
    expect(f"past the stop ({stop + 0.3:.2f} deg), lever and shell", vol(handle(stop + 0.3, with_leaf=False), case), False)
    try:
        bb = over.val().BoundingBox()
        at_rib = bb.xmin > PIV_X + STOP_U - STOP_W / 2 - 0.2 and bb.xmax < PIV_X + STOP_U + STOP_W / 2 + 0.2
        ok &= at_rib
        print(f"  {'ok  ' if at_rib else 'FAIL'} what the lever meets first is the stop rib (x {bb.xmin:.1f}..{bb.xmax:.1f})")
    except Exception:
        pass
    for th in (0, stop / 2, stop):
        expect(f"at {th:.2f} deg, lever (leaf apart) and the switch body, its plug, the Pi, the mic, the screen",
               vol(handle(th, with_leaf=False), fixed), True)
    print("Drop-in (lever lifted straight up out of the open shell):")
    shell = bottom_shell()
    worst = max(vol(handle(0).translate((0, 0, k * 2.0)), shell) for k in range(1, 12))
    expect("lever and shell on the way in", worst, True)
    expect("lid closed, lever lifted 0.6: the lid holds it", vol(handle(0).translate((0, 0, 0.6)), lid()), False)
    print("Handle checks:", "all passed" if ok else "FAILED")
    return ok


def lid(tongues=True):
    big = 400
    top = body().intersect(rbox(-big, -big, SPLIT, big, big, TOP + 1))
    # window: the lit picture only, through a thin lip. Behind the lip a pocket for the glass
    ax0, ay0, ax1, ay1 = s2c(ACT_BX - ACTIVE[0] / 2, ACT_BY - ACTIVE[1] / 2, ACT_BX + ACTIVE[0] / 2, ACT_BY + ACTIVE[1] / 2)
    top = top.cut(rbox(ax0 - WIN, ay0 - WIN, Z_GLASS - 0.1, ax1 + WIN, ay1 + WIN, TOP + 0.1, 0.6))
    gx0, gy0, gx1, gy1 = s2c(G_X0, G_OFF_B, G_X0 + G_W, G_OFF_B + G_H)
    top = top.cut(rbox(gx0 - G_CLR, gy0 - G_CLR, Z_SKIN_BOT - 0.1, gx1 + G_CLR, gy1 + G_CLR, Z_GLASS))
    # the screen's board is a little longer than the cavity is wide: shallow channels in the side walls
    bx0, by0, bx1, by1 = s2c(0, 0, S_L, S_W)
    top = top.cut(rbox(bx0 - FIT, by0 - FIT, Z_HB - 0.3, bx1 + FIT, by1 + FIT, Z_SPCB_FRONT + 0.2))      # the holder has the same outline
    return front_plate(closure_lid(holder_lid(handle_lid(top)), tongues))


def screen_parts():
    x0, y0, x1, y1 = s2c_r(0, 0, S_L, S_W)
    kx0, ky0, kx1, ky1 = s2c_r(*SOCKET_BOX)
    st = None
    for px, py in [(SX0 + hy, SY1 - hx) for hx, hy in S_HOLES]:      # right-side frame, mirrored below
        c1 = cyl(px, py, Z_SPCB_BACK - HEX_L, Z_SPCB_BACK + 0.01, HEX_AF - 0.3)       # a little under size: the ribs are meant to bite
        st = c1 if st is None else st.union(c1)
    return {k: flip(part) for k, part in {
        "board": rbox(x0, y0, Z_SPCB_BACK, x1, y1, Z_SPCB_FRONT).union(rbox(*s2c_r(G_X0, G_OFF_B, G_X0 + G_W, G_OFF_B + G_H)[:2], Z_SPCB_FRONT - 0.01,
                                                                           *s2c_r(G_X0, G_OFF_B, G_X0 + G_W, G_OFF_B + G_H)[2:], Z_GLASS - 0.31)),
        "standoffs": st,
        "socket": rbox(kx0, ky0, Z_SPCB_BACK - 5.3, kx1, ky1, Z_SPCB_BACK + 0.01),
        "cable": rbox(kx0, ky0 - 1.0 - CABLE_EXIT, Z_SPCB_BACK - 5.3, kx1, ky0 + 0.01, Z_SPCB_BACK - 0.5),
    }.items()}


def holder_checks():
    """The holder against everything round it, with the cable plugged in."""
    ho, sp, ld, sh = screen_holder(), screen_parts(), lid(), bottom_shell()
    sw = switch_parts()
    ok = True

    def expect(label, good, detail=""):
        nonlocal ok
        ok &= good
        print(f"  {'ok  ' if good else 'FAIL'} {label}{detail}")

    print("Screen holder:")
    holes = screen_pts()
    x0, y0, x1, y1 = s2c(0, 0, S_L, S_W)
    inside = all(x0 + 1.5 < px < x1 - 1.5 and y0 + 1.5 < py < y1 - 1.5 for px, py in holes)
    plugs = [vol(cyl(px, py, Z_HT - SOCK_DEPTH + 0.2, Z_HT - 0.6, SOCK_AF - 2 * CRUSH_H - 0.1), ho) for px, py in holes]
    expect("a socket under each of the screen's four holes, open down its middle", inside and max(plugs) < 0.01)
    bite = [vol(cyl(px, py, Z_HT - SOCK_DEPTH + 0.2, Z_HT - 0.6, HEX_AF / math.cos(math.radians(30))), ho) for px, py in holes]
    expect("each socket's ribs reach inside the standoff's corners (3.23 across), so it cannot turn", min(bite) > 0.01)
    for name, other in (("the screen's board, standoffs and cable socket", sp["board"].union(sp["standoffs"]).union(sp["socket"])),
                        ("the cable where it leaves the screen", sp["cable"]), ("the lid", ld), ("the shell", sh),
                        ("the switch module", sw["board"].union(sw["body"]).union(sw["stem"]).union(sw["plug"])),
                        ("the lever at rest", handle(0)), ("the lever at its stop", handle(math.degrees(TH_STOP), with_leaf=False)),
                        ("the Pi and the mic", stand_ins()["pi"].union(stand_ins()["mic"]))):
        w = vol(ho, other)
        expect(f"holder clear of {name}", w < 0.02, f" ({w:.2f} mm3 shared)")
    w = vol(handle(math.degrees(TH_STOP), with_leaf=False), sp["cable"].union(sp["board"]))
    expect("lever at its stop clear of the screen's cable and board", w < 0.02, f" ({w:.2f} mm3 shared)")
    low, hooks = ho.translate((0, 0, -0.8)), lid_hooks()
    expect("pulled 0.8 away from the face, the tabs hold it", vol(low, ld.cut(hooks)) > 0.5)
    for name, box in (("pad-end", flip(rbox(0, 50, -50, 200, 70, 50))), ("cable-end", flip(rbox(0, -10, -50, 200, 10, 50)))):
        expect(f"pulled 0.8 away from the face, the {name} hook holds it", vol(low, hooks.intersect(box)) > 0.5)
    w = max(vol(ld, handle(th, with_leaf=False)) for th in (1.0, math.degrees(TH_STOP), math.degrees(TH_STOP) + 0.3))
    expect("lid (hooks, wire posts) clear of the lever pressed to its stop and past it", w < 0.02, f" ({w:.2f} mm3 shared)")
    w = vol(wire_posts(), rbox(5, 5, 0, 62, 46, 10.5).union(rbox(7.1, 49.9, 0, 58.0, 55.1, PLUG_TOP + 2.5)))
    front = grille_back()
    deep = grid_points()[0]
    covered = vol(discs(deep, Z_SKIN_BOT - GB_T, Z_SKIN_BOT, HOLE_D), front)
    want = len(deep) * math.pi * HOLE_D ** 2 / 4 * GB_T - (math.pi * PINHOLE ** 2 / 4 * GB_T if PINHOLE else 0)
    expect(f"the backing sheet is behind all {len(deep)} open grille holes", abs(covered - want) < 0.5, f" ({covered:.1f} of {want:.1f} mm3)")
    expect("backing sheet clear of the lid (its pegs pass through), the Pi and the mic",
           vol(front, ld) < 0.05 and vol(front, stand_ins()["pi"].union(stand_ins()["mic"])) < 0.02, f" ({vol(front, ld):.2f} mm3 shared with the lid)")
    held = vol(front.translate((0, 0, -1.0)), ld.intersect(rbox(-BIG, -BIG, Z_SKIN_BOT - GB_PEG_H - 1, BIG, BIG, Z_SKIN_BOT - GB_T - 0.01)))
    expect("the five pegs go through the sheet", abs(held - 0) < 0.05 and all(vol(cyl(px, py, Z_SKIN_BOT - GB_PEG_H, Z_SKIN_BOT - GB_T - 0.05, GB_PEG - 0.2), ld) > 0.5 for px, py in peg_points()))
    parts = lid_bodies()
    total = sum(b.val().Volume() for b in parts.values())
    expect("grey + black + white bodies add up to the lid, and none is empty", abs(total - ld.val().Volume()) < 0.5 and min(b.val().Volume() for b in parts.values()) > 5,
           " (" + ", ".join(f"{k[4:]} {b.val().Volume() / 1000:.2f} cm3" for k, b in parts.items()) + ")")
    expect("wire posts clear of a 10.5-high block over the Pi's chips and of the GPIO plugs", w < 0.02)
    flat = ho.intersect(rbox(0, -50, Z_HT - 0.05, 200, 100, Z_HT + 1)).val().Volume() / 0.05
    expect("the holder's screen-side face is one flat plane (prints on it, no support)", abs(ho.val().BoundingBox().zmax - Z_HT) < 0.01 and flat > 800, f" ({flat:.0f} mm2 on the bed)")
    expect(f"pushed on the glass {SUP_GAP + 0.3:.1f}, the shell's posts take it", vol(ho.translate((0, 0, -SUP_GAP - 0.3)), sh) > 0.5)
    expect("switch board lifted 0.4 meets the holder's foot", vol(sw["board"].translate((0, 0, 0.4)), ho) > 0.05)
    print("Holder checks:", "all passed" if ok else "FAILED")
    return ok


def pi_stand_in():
    """The Pi's board, its jacks as one block, the ports along its USB-C edge and the GPIO plugs."""
    pi = rbox(0, 0, 0, PI_L, PI_W, PI_T, 3.0).union(rbox(63.5, 2.45, PI_T, PI_L + JACK_OVERHANG, 53.8, USB_TOP))
    for name in ("micro_hdmi_0", "micro_hdmi_1", "audio_jack"):
        (x0, y0, x1, y1), (z0, z1) = PI["stand_ins"][name]["box"], PI["stand_ins"][name]["z"]
        pi = pi.union(rbox(x0, y0, z0, x1, y1, z1))
    pi = pi.union(rbox(UC_X - 4.5, -1.5, PI_T, UC_X + 4.5, 6.0, PI_T + 3.2))                      # USB-C socket
    (gx, gy), (gl, gw) = PI["gpio_header"]["center_xy"], PI["gpio_header"]["size"]
    return pi.union(rbox(gx - gl / 2, gy - gw / 2, PI_T, gx + gl / 2, gy + gw / 2, PLUG_TOP))    # header with plugs on it


def stand_ins():
    """Rough bodies for pictures: the lit screen, the Pi's board and jacks."""
    ax0, ay0, ax1, ay1 = s2c(ACT_BX - ACTIVE[0] / 2, ACT_BY - ACTIVE[1] / 2, ACT_BX + ACTIVE[0] / 2, ACT_BY + ACTIVE[1] / 2)
    return {
        "picture": rbox(ax0, ay0, Z_GLASS - 0.3, ax1, ay1, Z_GLASS),
        "pi": pi_stand_in(),
        "mic": rbox(PI_L + JACK_OVERHANG, 27 - MIC_BODY[1] / 2, 6.0 - MIC_BODY[2] / 2, PI_L + JACK_OVERHANG + MIC_BODY[0],
                    27 + MIC_BODY[1] / 2, 6.0 + MIC_BODY[2] / 2),
        "screen": screen_parts()["board"].union(screen_parts()["standoffs"]).union(screen_parts()["socket"]),
        "cable": screen_parts()["cable"],
        "switch": (lambda p: p["board"].union(p["body"]).union(p["stem"]).union(p["plug"]))(switch_parts()),
    }


# ---------------------------------------------------------------- coupons: small pieces of the real parts, printed first
BIG = 400
COUPON_HEX_AF = (SOCK_AF - 0.2, SOCK_AF, SOCK_AF + 0.2)


def coupon_hex():
    """Three sockets, 3.2 / 3.4 / 3.6 across flats (notches on the edge: 1, 2, 3). Push a standoff into each: the
    right one goes in by hand with a firm push and does not turn."""
    t = SOCK_DEPTH + HO_FLOOR
    plate = rbox(0, 0, 0, 33, 12, t, 1.0)
    for i, af in enumerate(COUPON_HEX_AF):
        cx = 6.5 + i * 10
        plate = plate.cut(hex_socket(cx, 6.5, HO_FLOOR, t, af))
        for k in range(i + 1):
            plate = plate.cut(rbox(cx - 2 + k * 1.6, -0.1, -0.1, cx - 1.3 + k * 1.6, 1.0, t + 0.1))
    return plate


def lever_box():
    return flip(rbox(PIV_X - 8.0, OY0 - 1, ZF - 1, OX1 + 1, OY0 + D_PCB_B + CPOST_T + CPOST_BUT + 1.5, TOP + 1))


def coupon_lever_shell():
    """The shell's top right corner: the lever's slot, stub and stop rib, and the switch cradle. Drop the switch
    module in (red cap off), drop the real lever onto the stub, lay coupon_lever_lid on top, press."""
    return bottom_shell().intersect(lever_box())


def coupon_lever_lid():
    return lid().intersect(lever_box())


def clip_box():
    c = [t[1] for t in TONGUES if t[0] == "sd"][0]
    return rbox(OX0 - 1, OY0 - 1, ZF - 1, OX0 + 14.0, c + TG_W / 2 + 3.0, TOP + 1)


def coupon_clip_shell():
    """One corner at the SD-card end with one tongue and its catch: does it click, hold and let go."""
    return bottom_shell().intersect(clip_box())


def coupon_clip_lid():
    return lid().intersect(clip_box())


def coupon_screen():
    """The lid's top block: window, glass pocket, the groove and the two hooks for the holder. With the real screen_holder:
    is the picture centred in the window, does the glass sit flat, does the holder hook in and click."""
    return lid().intersect(rbox(OX1 - TOP_BLOCK - 2.5, -BIG, -BIG, BIG, BIG, BIG))


def coupon_usbc():
    """The shell's corner at the USB-C opening with one peg: sit the Pi's corner on the peg and push the plug home."""
    return bottom_shell().intersect(rbox(-BIG, -BIG, -BIG, UC_X + UC_OPEN[0] / 2 + 4.0, PI_HOLES[0][1] + STANDOFF_OD / 2 + 1.5, BIG))


PARTS = {"bottom_shell": bottom_shell, "lid": lid, "screen_holder": screen_holder, "handle": lambda: handle(free=True),
         "grille_back": grille_back, "lid_grey": lambda: lid_bodies()["lid_grey"], "lid_black": lambda: lid_bodies()["lid_black"],
         "lid_white": lambda: lid_bodies()["lid_white"],
         "coupon_hex": coupon_hex, "coupon_lever_shell": coupon_lever_shell, "coupon_lever_lid": coupon_lever_lid,
         "coupon_clip_shell": coupon_clip_shell, "coupon_clip_lid": coupon_clip_lid, "coupon_screen": coupon_screen,
         "coupon_usbc": coupon_usbc}   # the handle as printed: leaf bent out


def checks():
    bx0, by0, bx1, by1 = s2c(0, 0, S_L, S_W)
    for name, depth in (("right", IY0 - (by0 - FIT)), ("left", (by1 + FIT) - IY1)):
        if WALL - max(depth, 0) < 1.2:
            warn(f"Only {WALL - depth:.2f} of the {name} wall is left outside the screen board's channel (needs 1.2).")
    if Z_SPCB_BACK - 5.3 < 0:
        warn("The screen's standoffs reach below the Pi's board level.")
    if TOP - SKIN < PLUG_TOP + 2.0:
        warn(f"Under {2.0} mm between the GPIO jumper plugs ({PLUG_TOP:.2f}) and the lid's skin ({TOP - SKIN:.2f}).")
    if UC_Z + UC_OPEN[1] / 2 > SPLIT - 2.5 or UC_Z - UC_OPEN[1] / 2 < Z_FLOOR_TOP - 0.01 - FLOOR:
        warn("The USB-C opening runs into the split or through the floor.")


def report():
    ax0, ay0, ax1, ay1 = s2c(ACT_BX - ACTIVE[0] / 2, ACT_BY - ACTIVE[1] / 2, ACT_BX + ACTIVE[0] / 2, ACT_BY + ACTIVE[1] / 2)
    return [
        f"Outer: {OX1 - OX0:.1f} long x {OY1 - OY0:.1f} wide x {TOP - ZF:.1f} thick (v1: 134.5 x 67.5 x 38.0)",
        f"z: back {ZF:.1f}, Pi board 0, split {SPLIT}, face {TOP}. Side band above the back chamfer: {TOP - ZF - CH_BACK:.1f}",
        f"Thickness is set by the GPIO jumper plugs: top {PLUG_TOP:.2f} + bend {v(GP['wire_bend'])} + skin {SKIN}. USB jacks end at {USB_TOP}",
        f"Lever on the {'left (GPIO side, y max)' if LEFT else 'right (y min)'} edge. "
        f"Screen: board x {SX - S_W:.1f}..{SX:.1f}, y {s2c(0, 0, S_L, S_W)[1]:.2f}..{s2c(0, 0, S_L, S_W)[3]:.2f}; picture {ax1 - ax0:.1f} x {ay1 - ay0:.1f} "
        f"(x {ax0:.1f}..{ax1:.1f}), centred across the face, {OX1 - ax1:.1f} from the top end; glass {LIP} behind the face",
        f"Screen depth: board back at z {Z_SPCB_BACK:.2f}, standoff ends {Z_SPCB_BACK - 5.3:.2f}",
        f"Openings: USB-C {UC_OPEN[0]} x {UC_OPEN[1]} at x {UC_X}, right side. Nothing else",
        f"Handle: comes out of the {'left' if LEFT else 'right'} side, x {PIV_X + LU0:.1f}..{PIV_X + LU1:.1f} ({LU1 - LU0:.1f} long), z {HZ0}..{HZ1} "
        f"({HZ1 - HZ0:.0f} of the body's {TOP - ZF:.0f}), {PR1} proud at its peak (x {PIV_X + PEAK_U:.1f}); {OY1 - OY0 + PR1:.1f} across there. "
        f"Pivot at x {PIV_X}; switch stem at x {SW_X:.1f}, z {STEM_Z}, board x {SW_X0:.1f}..{SW_X1:.1f}, y {OY0 + D_PCB_T:.2f}..{OY0 + D_PCB_B:.2f}",
        f"Front: {grid_y(0)[1]} x {ROWS} grid at {PITCH} pitch, {HOLE_D} holes through the {SKIN} skin over a {GB_T} backing sheet, ring of {DIMPLE} dimples; "
        f"grille block black, logo and corner dots white ({INLAY} deep), all in the lid's own print; "
        f"seams at x {OX1 - TOP_BLOCK - ROWS * PITCH:.2f} and {OX1 - TOP_BLOCK:.2f}; mic pinhole {PINHOLE}; back vents {VENT_D}",
        f"Screen holder: z {Z_HB:.1f}..{Z_HT:.1f}, sockets {SOCK_AF} across flats x {SOCK_DEPTH} deep with ribs leaving "
        f"{SOCK_AF - 2 * CRUSH_H:.1f} for the {HEX_AF} standoffs, at {', '.join(f'({px:.1f}, {py:.1f})' for px, py in screen_pts())}",
    ] + spring_sums()


if __name__ == "__main__":
    for line in report():
        print(line)
    checks()
    if SW_X1 > IX1 - 0.5 or SW_X0 - PLUG_REACH < PI_L + JACK_OVERHANG + 0.3:
        warn("The switch board or its plug does not fit between the Pi's jacks and the end wall.")
    if "--sim" in sys.argv:
        a, b, c = sim(), holder_checks(), closure_checks()
        sys.exit(0 if a and b and c else 1)
    if "--check" not in sys.argv:
        os.makedirs(OUT, exist_ok=True)
        for name, fn in {**PARTS, **stand_ins()}.items():
            shape = fn() if callable(fn) else fn
            cq.exporters.export(shape, os.path.join(OUT, f"v11_{name}.stl"), tolerance=0.03, angularTolerance=0.15)
            bb = shape.val().BoundingBox()
            print(f"[ok] {name:14s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f}  volume {shape.val().Volume() / 1000:.1f} cm3")
    for w in WARNINGS:
        print("WARNING:", w)
