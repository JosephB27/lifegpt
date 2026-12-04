#!/usr/bin/env python3
"""Render quick PNG previews of the STL files in ./out (no CAD GUI needed).

  pip install numpy-stl matplotlib
  python3 render_preview.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from stl import mesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

VIEWS = {
    "lid_top": ("lid", 60, -60, False),
    "lid_underside": ("lid", -55, -60, False),
    "bottom_shell": ("bottom_shell", 50, -60, False),
    "screen_retainer": ("screen_retainer", 55, -60, False),
}


def render(stl_name, elev, azim, path):
    m = mesh.Mesh.from_file(os.path.join(OUT, stl_name + ".stl"))
    tris = m.vectors
    n = m.normals / (np.linalg.norm(m.normals, axis=1, keepdims=True) + 1e-9)
    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    shade = 0.45 + 0.55 * np.clip(np.abs(n @ light), 0, 1)
    colors = np.stack([shade * 0.93, shade * 0.93, shade * 0.89, np.ones_like(shade)], axis=1)
    fig = plt.figure(figsize=(9, 6), dpi=110)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(tris, facecolors=colors, edgecolor="none"))
    pts = tris.reshape(-1, 3)
    mn, mx = pts.min(0), pts.max(0)
    ctr, r = (mn + mx) / 2, (mx - mn).max() / 2
    ax.set_xlim(ctr[0] - r, ctr[0] + r)
    ax.set_ylim(ctr[1] - r, ctr[1] + r)
    ax.set_zlim(ctr[2] - r, ctr[2] + r)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(stl_name, fontsize=10)
    plt.tight_layout()
    plt.savefig(path, facecolor="#efefe4")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "previews"), exist_ok=True)
    for name, (stl_name, elev, azim, _) in VIEWS.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        p = os.path.join(OUT, "previews", name + ".png")
        render(stl_name, elev, azim, p)
        print("wrote", p)
