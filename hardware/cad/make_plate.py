"""Puts every STL in out/ on one build plate, each in its print orientation, and writes one .3mf.

    python3 make_plate.py                       # -> out/lifegpt_case_plate.3mf, for a 256 x 256 bed (Bambu Lab P1S)
    python3 make_plate.py --bed 220 220         # another printer
    python3 make_plate.py --only coupons        # or: case
    python3 make_plate.py --parts lid coupon_usbc --out out/some_plate.3mf    # just the parts named

Run case.py first: this reads its STLs. The file is plain 3MF (geometry only): the slicer supplies the printer,
filament and process settings. Needs numpy only.
"""
import argparse, os, sys, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# rows from the front of the bed to the back. Parts cut from the lid print with the outer face on the bed
ROWS = [
    ["bottom_shell", "coupon_screen"],
    ["lid", "screen_retainer"],
    ["coupon_button_mount", "coupon_usbc", "coupon_snap_lid", "coupon_snap_shell", "coupon_hex", "coupon_button"],
]
FACE_DOWN = {"lid", "coupon_screen", "coupon_snap_lid"}
CASE = {"bottom_shell", "lid", "screen_retainer"}
GAP = 6.0            # between parts: room for a brim and to get a scraper in
EDGE = 6.0           # kept clear along the bed's edges
NO_GO = (18.0, 28.0)  # front-left corner Bambu printers keep clear (x, y)


def load(name):
    """Welded mesh (vertices, triangles) from a binary STL, in its print orientation, sitting on z = 0."""
    raw = open(os.path.join(OUT, name + ".stl"), "rb").read()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    rec = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]), n, 84)
    pts = rec["v"].reshape(-1, 3).astype(np.float64)
    if name in FACE_DOWN:
        pts = pts * (1, -1, -1)                       # half a turn about X: a rotation, so the faces keep their sense
    verts, idx = np.unique(np.round(pts, 4), axis=0, return_inverse=True)
    tris = idx.reshape(-1, 3)
    tris = tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 0] != tris[:, 2])]
    return verts - verts.min(axis=0), tris


def check(name, verts, tris):
    """Closed, consistently wound and the right way out. Returns the volume."""
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    key = lambda a: a[:, 0].astype(np.int64) * len(verts) + a[:, 1]
    fwd, back = np.sort(key(e)), np.sort(key(e[:, ::-1]))
    if len(np.unique(fwd)) != len(fwd) or not np.array_equal(fwd, back):
        sys.exit(f"{name}: the mesh is not closed (an edge is not shared by exactly two faces)")
    a, b, c = (verts[tris[:, k]] for k in range(3))
    vol = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)
    if vol <= 0:
        sys.exit(f"{name}: the mesh is inside out")
    return vol


def layout(meshes, rows, bed):
    """Lower-left corner of each part. Rows run front to back, parts left to right."""
    place, y = {}, EDGE
    for row in rows:
        x = EDGE
        for name in row:
            w, d, _ = meshes[name][0].max(axis=0)
            if y < NO_GO[1] and x < NO_GO[0]:
                x = NO_GO[0] + 2.0
            place[name] = (x, y)
            x += w + GAP
        if x - GAP > bed[0] - EDGE:
            sys.exit(f"Row {row} is {x - GAP + EDGE:.1f} wide: more than the {bed[0]:.0f} bed. Move a part to another row.")
        y += max(meshes[n][0][:, 1].max() for n in row) + GAP
    if y - GAP > bed[1] - EDGE:
        sys.exit(f"The rows are {y - GAP + EDGE:.1f} deep: more than the {bed[1]:.0f} bed. Use --only case / coupons.")
    return place


def model_xml(meshes, place):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
           ' <metadata name="Title">lifegpt case v1</metadata>',
           ' <metadata name="Application">lifegpt hardware/cad/make_plate.py</metadata>',
           ' <resources>']
    for i, (name, (verts, tris)) in enumerate(meshes.items(), 1):
        x, y = place[name]
        v = verts + (x, y, 0)
        out.append(f'  <object id="{i}" name="{name}" type="model"><mesh><vertices>')
        out.extend(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v)
        out.append('</vertices><triangles>')
        out.extend(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
        out.append('</triangles></mesh></object>')
    out.append(' </resources>\n <build>')
    out.extend(f'  <item objectid="{i}"/>' for i in range(1, len(meshes) + 1))
    out.append(' </build>\n</model>')
    return "\n".join(out)


TYPES = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        '</Relationships>')


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bed", nargs=2, type=float, default=[256.0, 256.0], metavar=("X", "Y"))
    ap.add_argument("--only", choices=["case", "coupons"])
    ap.add_argument("--parts", nargs="+", metavar="NAME", help="only these parts, by STL name without .stl")
    ap.add_argument("--out")
    a = ap.parse_args()
    names = {n for row in ROWS for n in row}
    if a.parts and set(a.parts) - names:
        sys.exit(f"Unknown part(s): {', '.join(sorted(set(a.parts) - names))}. Known: {', '.join(sorted(names))}")
    keep = lambda n: (not a.parts or n in a.parts) and (not a.only or (n in CASE) == (a.only == "case"))
    rows = [r for r in ([n for n in row if keep(n)] for row in ROWS) if r]
    meshes = {n: load(n) for row in rows for n in row}
    place = layout(meshes, rows, a.bed)
    print(f"bed {a.bed[0]:.0f} x {a.bed[1]:.0f}")
    for name, (verts, tris) in meshes.items():
        vol = check(name, verts, tris)
        (x, y), (w, d, h) = place[name], verts.max(axis=0)
        print(f"  {name:20s} x {x:6.1f}..{x + w:6.1f}  y {y:6.1f}..{y + d:6.1f}  height {h:5.1f}  {vol / 1000:5.1f} cm3"
              f"  {len(tris)} faces{'  (outer face down)' if name in FACE_DOWN else ''}")
    path = a.out or os.path.join(OUT, f"lifegpt_case_plate{'_' + a.only if a.only else ''}.3mf")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("3D/3dmodel.model", model_xml(meshes, place))
    print(f"{path}  {os.path.getsize(path) // 1024} KB, {sum(v for v in (check(n, *m) for n, m in meshes.items())) / 1000:.1f} cm3 in all")
