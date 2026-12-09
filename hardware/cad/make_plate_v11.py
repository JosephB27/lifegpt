"""Build plates for case v1.1 from out/v11_*.stl (run case_v11.py first), each part in its print orientation.

    python3 make_plate_v11.py      # -> out/lifegpt_v11_coupons.3mf (all coupons), _coupons_round2.3mf (only what changed
                                   #    after Joseph's first coupon print) and out/lifegpt_v11_case.3mf

256 x 256 bed (Bambu Lab P1S). Plain 3MF, geometry only. Uses make_plate.py's loader, checks and layout.
"""
import os
import zipfile

import numpy as np

import make_plate as mp

P = "v11_"
COUPONS = [["coupon_lever_shell", "coupon_lever_lid"],
           ["handle", "screen_holder", "coupon_hex", "coupon_usbc"],
           ["coupon_screen", "coupon_clip_lid", "coupon_clip_shell"]]
CASE = [["bottom_shell", "screen_holder"], ["lid", "handle"]]
ROUND2 = [["coupon_screen", "screen_holder"], ["coupon_clip_lid", "coupon_clip_shell", "coupon_usbc"]]      # what changed after the first coupons
ROUND3_TEST = [["coupon_screen", "screen_holder"]]      # 2026-12-07: new tabs and hooks. The quick check before the lid
ROUND3 = [["lid", "screen_holder"]]                     # 2026-12-07: what changed after the first full print (the shell did not)
# outer face on the bed. The holder: its screen-side face (socket mouths, tabs) on the bed, so nothing overhangs
mp.FACE_DOWN = {P + n for n in ("lid", "coupon_lever_lid", "coupon_clip_lid", "coupon_screen", "screen_holder", "grille_back")}


def plate(rows, path):
    rows = [[P + n for n in row] for row in rows]
    meshes = {n: mp.load(n) for row in rows for n in row}
    place = mp.layout(meshes, rows, (256.0, 256.0))
    total = 0
    for name, (verts, tris) in meshes.items():
        vol = mp.check(name, verts, tris)
        total += vol
        (x, y), (w, d, h) = place[name], verts.max(axis=0)
        print(f"  {name[len(P):]:20s} {w:6.1f} x {d:6.1f} x {h:5.1f}  {vol / 1000:5.1f} cm3{'  (outer face down)' if name in mp.FACE_DOWN else ''}")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", mp.TYPES)
        z.writestr("_rels/.rels", mp.RELS)
        z.writestr("3D/3dmodel.model", mp.model_xml(meshes, place).replace("lifegpt case v1<", "lifegpt case v1.1<"))
    print(f"{path}  {os.path.getsize(path) // 1024} KB, {total / 1000:.1f} cm3 in all")


def write_stl(path, tris):
    """Binary STL from an (n, 3, 3) array of triangles."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(tris), np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]))
    rec["n"], rec["v"] = n, tris.reshape(-1, 9)
    with open(path, "wb") as f:
        f.write(b"lifegpt".ljust(80, b" ") + np.uint32(len(tris)).tobytes() + rec.tobytes())


def raw(name):
    data = open(os.path.join(mp.OUT, P + name + ".stl"), "rb").read()
    n = int(np.frombuffer(data, "<u4", 1, 80)[0])
    return np.frombuffer(data, np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]), n, 84)["v"].reshape(-1, 3, 3).astype(np.float64)


def print_files(folder):
    """One STL per part and colour, each already lying the way it prints. The lid's three bodies keep one
    common position, so the slicer can load them as one object with three parts."""
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.endswith(".stl"):
            os.remove(os.path.join(folder, f))
    turn = np.array([1.0, -1.0, -1.0])                 # half a turn about X: outer face down
    lid = {n: raw(n) * turn for n in ("lid_grey", "lid_black", "lid_white")}
    low = np.min([t.reshape(-1, 3).min(axis=0) for t in lid.values()], axis=0)
    for i, (n, tris) in enumerate(lid.items(), 1):
        write_stl(os.path.join(folder, f"lid_{i}_{n[4:]}.stl"), tris - low)
    for name, out, flip in (("bottom_shell", "shell_grey", False), ("screen_holder", "screen_holder_grey", True),
                            ("grille_back", "grille_back_black", True), ("handle", "lever_orange", False)):
        tris = raw(name) * (turn if flip else 1.0)
        write_stl(os.path.join(folder, out + ".stl"), tris - tris.reshape(-1, 3).min(axis=0))
    for f in sorted(os.listdir(folder)):
        print(f"  print/stl/{f}  {os.path.getsize(os.path.join(folder, f)) // 1024} KB")


if __name__ == "__main__":
    plate(COUPONS, os.path.join(mp.OUT, "lifegpt_v11_coupons.3mf"))
    plate(ROUND2, os.path.join(mp.OUT, "lifegpt_v11_coupons_round2.3mf"))
    plate(CASE, os.path.join(mp.OUT, "lifegpt_v11_case.3mf"))
    plate(ROUND3_TEST, os.path.join(mp.OUT, "lifegpt_v11_round3_test.3mf"))
    plate(ROUND3, os.path.join(mp.OUT, "lifegpt_v11_round3_lid_holder.3mf"))
    print_files(os.path.join(mp.OUT, "print", "stl"))      # then make_bambu_project.py -> out/print/lifegpt_case.3mf
