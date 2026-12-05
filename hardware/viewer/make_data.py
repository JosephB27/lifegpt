"""Writes case-data.js for the viewer page: triangles of the printed parts, stand-ins for what goes inside,
the points the assembly pictures mark, and the numbers shown.

    python3 hardware/viewer/make_data.py          # after case.py: reads its STLs from hardware/cad/out
"""
import base64, json, math, os, sys
import numpy as np
VIEWER = os.path.dirname(os.path.abspath(__file__))       # not HERE: case.py exports its own
sys.path.insert(0, os.path.join(VIEWER, "..", "cad"))
import case
from case import *


def tris(name):
    raw = open(os.path.join(case.OUT, name + ".stl"), "rb").read()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    rec = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]), n, 84)
    pts = rec["v"].reshape(-1, 3)
    print(f"  {name}: {n} triangles, x {pts[:, 0].min():.1f}..{pts[:, 0].max():.1f}, "
          f"y {pts[:, 1].min():.1f}..{pts[:, 1].max():.1f}, z {pts[:, 2].min():.1f}..{pts[:, 2].max():.1f}")
    return base64.b64encode(np.ascontiguousarray(rec["v"]).astype("<f4").tobytes()).decode()


ang, ox, oy = wall_frame()
ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))


def pt(u, d, z):                                      # button frame -> case coordinates
    return [round(ox + u * ca - d * sa, 3), round(oy + u * sa + d * ca, 3), round(z, 3)]


x0, y0, x1, y1 = outer_xy()
gx0, gy0 = SCR_O[0] + S_L - G_OFF_R - G_W, SCR_O[1] + G_OFF_B
hz, half = BTN_HDR_W / 2, BTN_BODY / 2
boss = v(B["cap_size"]) / 2
stem = v(B["stem_size"]) / 2
d_stem_base = BTN_D_BOT - 6.5                        # top of the round collar, as in the fit check
uc_w, uc_h = v(UC["receptacle"])
plug = case.usbc_plug_box()                          # the grip, pushed home
py, pz = plug[1], (plug[2] + plug[5]) / 2
# name: (box, which part it moves with, colour key)
boxes = {
    "glass": ((gx0, gy0, Z_SPCB_FRONT, gx0 + G_W, gy0 + G_H, TOP + 0.05), "screen", "glass"),
    "screen_pcb": ((SCR_O[0], SCR_O[1], Z_SPCB_BACK, SCR_O[0] + S_L, SCR_O[1] + S_W, Z_SPCB_FRONT), "screen", "board"),
    "cap_boss": (wall_box(-boss, BTN_RECESS - BTN_BOSS, BTN_Z - boss, boss, BTN_RECESS, BTN_Z + boss), "cap", "cap"),
    "stem": (wall_box(-stem, BTN_D_BOT - v(B["stem_top_from_pcb_bottom"]), BTN_Z - stem, stem, d_stem_base, BTN_Z + stem), "button", "switch"),
    "switch": (wall_box(-half, BTN_D_SW, BTN_Z - half, half, BTN_D_TOP, BTN_Z + half), "button", "switch"),
    "button_pcb": (wall_box(BTN_U0, BTN_D_TOP, BTN_SEAT, BTN_U1, BTN_D_BOT, BTN_PCB_TOP), "button", "board"),
    "plug": (wall_box(BTN_U1 - BTN_HDR_PIN, BTN_D_PLUG[0], BTN_Z - hz, BTN_U1 + BTN_PLUG, BTN_D_PLUG[1], BTN_Z + hz), "button", "plug"),
    "pi": ((0, 0, 0, PI_L, PI_W, PI_T), "pi", "pi"),
    "jacks": ((JACKS_X0, 0, PI_T, PI_L + JACK_OVERHANG, JACKS_Y1, USB_TOP), "pi", "metal"),
    "usbc_socket": ((UC_X - uc_w / 2, -UC_OVERHANG, PI_T, UC_X + uc_w / 2, 6.0, PI_T + uc_h), "pi", "metal"),
    "power_grip": (plug, "power", "cord"),
    "power_tip": ((UC_X - 4.17, plug[4], UC_Z - 1.2, UC_X + 4.17, plug[4] + UC_TIP, UC_Z + 1.2), "power", "metal"),
}
for i, (hx, hy) in enumerate(S_HOLES):               # the four hex standoffs on the back of the screen
    boxes[f"standoff_{i}"] = ((SCR_O[0] + hx - HEX_AF / 2, SCR_O[1] + hy - HEX_AF / 2, Z_SPCB_BACK - HEX_L,
                               SCR_O[0] + hx + HEX_AF / 2, SCR_O[1] + hy + HEX_AF / 2, Z_SPCB_BACK), "screen", "metal")
cyls = {
    "cap_head": (pt(0, BTN_RECESS - BTN_CAP_H, BTN_Z), pt(0, BTN_RECESS - BTN_BOSS, BTN_Z), BTN_CAP_D, "cap", "cap"),
    "collar": (pt(0, d_stem_base, BTN_Z), pt(0, BTN_D_SW, BTN_Z), v(B["plunger_diameter"]), "button", "switch"),
    "power_relief": ([UC_X, py - 6.0, pz], [UC_X, py + 0.01, pz], 5.5, "power", "cord"),
    "power_cord": ([UC_X, py - 40.0, pz], [UC_X, py - 5.9, pz], 3.8, "power", "cord"),
}
# what the wiring and assembly pictures need: the Pi's header and card, the screen's socket, the mic
(gx, gy), (gl, gw) = GPIO_HDR["center_xy"], GPIO_HDR["size"]
si = PI["stand_ins"]
si_box = lambda n: (si[n]["box"][0], si[n]["box"][1], si[n]["z"][0], si[n]["box"][2], si[n]["box"][3], si[n]["z"][1])
bx0, by0, bx1, by1 = v(S["back_socket_box"])
mic_y, (mic_w, mic_h, _) = PI["ports"]["usb2_stack"]["center_y"], v(MIC["body"])
mic_x0 = PI_L + JACK_OVERHANG
mic_x1 = mic_x0 + v(MIC["protrusion_from_port_face"])
mic_z0 = PI_T + 1.5                                  # lower port of the stack: a picture, not a fit
boxes.update({
    "gpio_header": ((gx - gl / 2, gy - gw / 2, PI_T, gx + gl / 2, gy + gw / 2, GPIO_TOP), "pi", "switch"),
    "sd_card": (si_box("microsd_card"), "pi", "switch"),
    "hdmi_0": (si_box("micro_hdmi_0"), "pi", "metal"),
    "hdmi_1": (si_box("micro_hdmi_1"), "pi", "metal"),
    "audio": (si_box("audio_jack"), "pi", "switch"),
    "screen_socket": ((SCR_O[0] + bx0, SCR_O[1] + by0, Z_SPCB_BACK - BACK_PARTS, SCR_O[0] + bx1, SCR_O[1] + by1, Z_SPCB_BACK), "screen", "metal"),
    "mic": ((mic_x0, mic_y - mic_w / 2, mic_z0, mic_x1, mic_y + mic_w / 2, mic_z0 + mic_h), "mic", "switch"),
})
pitch = gl / 20
pins = {n: [round(gx - 9.5 * pitch + pitch * ((n - 1) // 2), 3), round(gy + (pitch / 2 if n % 2 == 0 else -pitch / 2), 3)] for n in range(1, 41)}
on = lambda wall, along, d, z: [round(a, 3) for a in box_on(wall, along, 0, d, z, 0, d, z)[:3]]
edge = lambda x, n, z, s: [round(a, 3) for a in edge_box(x, n, z, x, n, z, s)[:3]]
plug_b = boxes["plug"][0]
grx0, grx1 = GRILLE["x_range"]
grz0, grz1 = GRILLE["z_range"]
sx, sy = SCR_O
# named points for the numbered markers: [x, y, z], the group they move with
marks = {
    "pi_centre": ([PI_L / 2, PI_W / 2, 0], "pi"),
    "sd_card": ([si["microsd_card"]["box"][0], (si["microsd_card"]["box"][1] + si["microsd_card"]["box"][3]) / 2, si["microsd_card"]["z"][0]], "pi"),
    "jacks": ([PI_L + JACK_OVERHANG, JACKS_Y1 / 2, USB_TOP], "pi"),
    "jacks_under": ([PI_L + JACK_OVERHANG, JACKS_Y1 / 2, PI_T], "pi"),
    "usbc_socket": ([UC_X, -UC_OVERHANG, PI_T + uc_h], "pi"),
    "pin1": ([pins[1][0], pins[1][1], GPIO_TOP], "pi"),
    "pin2": ([pins[2][0], pins[2][1], GPIO_TOP], "pi"),
    "pin4": ([pins[4][0], pins[4][1], GPIO_TOP], "pi"),
    "pin40": ([pins[40][0], pins[40][1], GPIO_TOP], "pi"),
    "header": ([gx, gy, GPIO_TOP], "pi"),
    "usbc": ([UC_X, y0, UC_Z], ""),
    "sd_end": ([x0, (y0 + y1) / 2, SPLIT], ""),
    "bay": ([PI_L + JACK_OVERHANG + (IX1 - PI_L - JACK_OVERHANG) / 2, PI_W / 2, Z_FLOOR_TOP], ""),
    "grille": ([(grx0 + grx1) / 2, y0, (grz0 + min(grz1, SPLIT - 1.5)) / 2], ""),
    "mic": ([(mic_x0 + mic_x1) / 2, mic_y, mic_z0 + mic_h], "mic"),
    "btn_slot": (pt(0, WALL / 2, SPLIT), ""),
    "btn_seat": (pt((BTN_U0 + BTN_U1) / 2, BTN_D_BOT, BTN_SEAT), ""),
    "btn_recess": (pt(0, 0, BTN_Z), ""),
    "btn_plug": ([(plug_b[0] + plug_b[3]) / 2, (plug_b[1] + plug_b[4]) / 2, plug_b[5]], "button"),
    "btn_header": ([max(plug_b[0], plug_b[3]) if ca < 0 else min(plug_b[0], plug_b[3]), (plug_b[1] + plug_b[4]) / 2, (plug_b[2] + plug_b[5]) / 2], "button"),
    "btn_switch": (pt(0, BTN_D_SW, BTN_Z + half), "button"),
    "btn_board": (pt((BTN_U0 + BTN_U1) / 2, BTN_D_BOT, BTN_PCB_TOP), "button"),
    "cap": (pt(0, BTN_RECESS - BTN_CAP_H, BTN_Z), "cap"),
    "screen_socket": ([sx + (bx0 + bx1) / 2, sy + (by0 + by1) / 2, Z_SPCB_BACK - BACK_PARTS], "screen"),
    "screen_back": ([sx + S_L / 2, sy + S_W / 2, Z_SPCB_BACK], "screen"),
    "glass": ([gx0 + G_W / 2, gy0 + G_H / 2, TOP], "screen"),
    "frame_cut": ([sx + 2.5, sy + S_W / 2, Z_RET_BOT], "frame"),
    "frame_cut_top": ([sx + 2.5, sy + S_W / 2, Z_RET_TOP], "frame"),
    "frame_centre": ([sx + S_L / 2, sy + S_W / 2, Z_RET_BOT], "frame"),
    "vent": ([SOC[0], SOC[1], TOP], "lid"),
    "coin": (on(PRY["wall"], PRY["along"], 0, SPLIT + PRY["height"] / 2), "lid"),
    "grip": ([UC_X, (plug[1] + plug[4]) / 2, plug[5]], "power"),
    "lid_inside": ([SOC[0], SOC[1], Z_SKIN_BOT], "lid"),
}
for i, (hx, hy) in enumerate(PI_HOLES):
    marks[f"peg{i}"] = ([hx, hy, PI_T + PEG_H], "")
for i, (hx, hy) in enumerate(S_HOLES):
    marks[f"socket{i}"] = ([sx + hx, sy + hy, Z_RET_TOP], "frame")
    marks[f"standoff{i}"] = ([sx + hx, sy + hy, Z_SPCB_BACK - HEX_L], "screen")
for i, (s_, e_) in enumerate([(-1, -1), (-1, 1), (1, -1), (1, 1)]):
    xn = L_XC + e_ * (L_ROOT + L_ARM - L_NUB / 2)
    marks[f"nub{i}"] = (edge(xn, N_NUB, Z_RET_BOT, s_), "frame")
    marks[f"window{i}"] = (edge(xn, N_POST1 if s_ < 0 else N_POST0, (Z_BAR_TOP + Z_RET_TOP) / 2, s_), "lid")
for i, (wall, along) in enumerate(SNAP_AT):
    marks[f"tongue{i}"] = (on(wall, along, SNAP_D + SNAP_T / 2, SNAP_Z_TIP), "lid")
    marks[f"catch{i}"] = (on(wall, along, WALL, SPLIT), "")
st = lambda d: d["status"]
r3 = lambda b: [round(float(a), 3) for a in b]
facts = [
    ["Case", [
        ["Outside", f"{x1 - x0:.1f} × {y1 - y0:.1f} × {TOP - ZF:.0f}", "derived"],
        ["Across at the button", f"{y1 - y0 + BTN_CAP_H - BTN_RECESS:.1f}", "derived"],
        ["Button centre", f"{x1 - BTN_ALONG:.1f} from the USB end, {BTN_Z - ZF:.1f} up from the bottom", st(BM["along"])],
    ]],
    ["Power (USB-C)", [
        ["Opening in the front wall", f"{UC_OPEN[0]:.2f} × {UC_OPEN[1]:.1f}, corners r {UC_R}", st(UC["opening"])],
        ["Opening centre", f"{UC_X - x0:.2f} from the SD end, {UC_Z - ZF:.1f} up from the bottom", st(UC["center_x"])],
        ["Largest plug grip the USB-C spec allows", f"{UC_GRIP[0]} × {UC_GRIP[1]}", st(UC["plug_overmold"])],
        ["Room around that grip", f"{v(UC['plug_clearance'])} per side", st(UC["plug_clearance"])],
        ["Socket mouth behind the wall face", f"{-UC_OVERHANG - y0:.2f}, so the grip goes {-UC_OVERHANG - UC_GAP - y0:.2f} into the wall", st(UC["overhang"])],
        ["Socket past the board edge", f"{UC_OVERHANG}", st(UC["overhang"])],
    ]],
    ["No screws", [
        ["Lid", f"{len(SNAP_AT)} tongues {SNAP_W:.0f} × {SNAP_T}, {SNAP_ENG} under a catch in the end walls", st(SNAP["engagement"])],
        ["Lid off", f"coin slot {PRY['width']:.0f} × {PRY['height']} in the SD end", "assumed"],
        ["Pi", f"{len(PI_HOLES)} pegs {PEG_D} round in its {v(PI['mount_hole_diameter'])} holes; {len(HOLD_AT)} lid fins {HOLD_GAP} above the board", st(HOLD["gap"])],
        ["Screen frame", f"{2 * 2} nubs, {L_CATCH - L_GAP:.1f} under the lid's bars, {L_PLAY} play", st(LATCH["catch"])],
        ["Frame's spring arms", f"{L_ARM:.0f} long × {L_ARM_T} thick", st(LATCH["arm_thickness"])],
        ["Hex sockets in the frame", f"{SOCK_AF} across flats × {SOCK_DEPTH} deep, for {HEX_AF} standoffs", st(S["hex_socket"]["across_flats"])],
    ]],
    ["Button", [
        ["Cap stands out", f"{BTN_CAP_H - BTN_RECESS:.1f} of its {BTN_CAP_H:.1f}", "derived"],
        ["Recess for the cap's head", f"{BTN_BORE:.1f} round, cap base {BTN_RECESS:.1f} deep", st(BM["recess"])],
        ["Cap head", f"{BTN_CAP_D:.1f} round", st(B["cap_head_diameter"])],
        ["Square boss under the head", f"{v(B['cap_size'])} × {v(B['cap_size'])}", st(B["cap_size"])],
        ["Plunger slot", f"{BTN_HOLE:.1f} wide, round bottom", st(B["hole_size"])],
        ["Back of the board to the cap base", f"{BTN_CAP_BASE}", st(B["pcb_bottom_to_cap_base"])],
        ["Board length × thickness", f"{BTN_L} × {BTN_T}", st(B["pcb_length"])],
        ["Board width", f"{BTN_W}", st(B["pcb_width"])],
        ["Switch body", f"{BTN_BODY} square, top {BTN_SW_TOP} above the board's back", st(B["switch_body_size"])],
        ["Header pins above the board's back", f"{BTN_HDR_TOP} (sketch reads \"6.\")", st(B["header_top_from_pcb_bottom"])],
        ["Plug to the wall", f"{BTN_D_PLUG[0] - WALL:.2f} clear", "derived"],
    ]],
    ["Screen", [
        ["Board", f"{S_L} × {S_W} × {v(S['pcb_thickness'])}", st(S["pcb_length"])],
        ["Glass width", f"{G_W}, {G_OFF_R} from the board's right edge", st(S["glass_width"])],
        ["Glass height", f"{G_H}", st(S["glass_height"])],
        ["Glass above the board", f"{v(S['glass_thickness'])}", st(S["glass_thickness"])],
        ["Screw heads above the board", f"{HEAD_H}", st(S["screw_head_height"])],
        ["Standoffs", f"{v(S['hex_standoff']['length'])} long, {v(S['hex_standoff']['across_flats'])} across flats", st(S["hex_standoff"]["length"])],
    ]],
]
data = {
    "parts": {},
    "boxes": {k: {"b": r3(b), "with": w, "color": c} for k, (b, w, c) in boxes.items()},
    "cyls": {k: {"a": a, "b": b, "dia": d, "with": w, "color": c} for k, (a, b, d, w, c) in cyls.items()},
    "centre": r3(((x0 + x1) / 2, (y0 + y1) / 2, (ZF + TOP) / 2)),
    "size": r3((x1 - x0, y1 - y0, TOP - ZF)),
    "button": pt(0, 0, BTN_Z),
    "usbc": r3((UC_X, y0, UC_Z)),
    "screen": r3((SCR_O[0] + S_L / 2, SCR_O[1] + S_W / 2, (Z_RET_BOT + Z_RET_TOP) / 2)),
    "facts": facts,
    "marks": {k: {"p": [round(float(a), 3) for a in p], "in": g} for k, (p, g) in marks.items()},
    "pins": pins,
    "pin_z": [PI_T, GPIO_TOP],
    "plug": {"len": 14.0, "w": round(pitch - 0.14, 2)},      # a Dupont housing, for the wiring picture
    "book": {"y": round(y1 + 3.0, 3), "z": round((TOP + ZF) / 2, 3)},   # hinge line for the lid laid open behind the back wall
    "split": SPLIT,
}
for name in ("bottom_shell", "lid", "screen_retainer"):
    data["parts"][name] = tris(name)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(VIEWER, "case-data.js")
open(out, "w").write("window.CASE = " + json.dumps(data, ensure_ascii=False) + ";\n")
print(out, os.path.getsize(out) // 1024, "KB")
for group, rows in facts:
    for f in rows:
        print(f"  {group:14} {f[0]:40} {f[1]:62} {f[2]}")
for k, b in data["boxes"].items():
    print(" ", k, b)
for k, c in data["cyls"].items():
    print(" ", k, c)
print("  centre", data["centre"], "size", data["size"], "button", data["button"])
