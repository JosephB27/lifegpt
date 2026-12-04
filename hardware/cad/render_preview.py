#!/usr/bin/env python3
"""Render PNG previews of the STL files in ./out (no CAD GUI needed).

  python3 case.py && python3 render_preview.py            # all views + overview.png
  python3 render_preview.py assembled                     # one view

Uses VTK, which `pip install cadquery` already brings in. `assembled` is the closed case with stand-ins
for the screen glass and the button cap, placed from dimensions.yaml.
"""
import math
import os
import sys

import vtk

import case

OUT = case.OUT
PLASTIC, SHELL, GLASS, CAP = (0.80, 0.80, 0.76), (0.70, 0.70, 0.66), (0.04, 0.04, 0.05), (0.78, 0.10, 0.10)

# name: (parts, camera elevation, azimuth). Lid and shell share one coordinate system, so they stack
VIEWS = {
    "assembled": (("bottom_shell", "lid", "glass", "cap"), 38, -118),
    "lid_top": (("lid",), 50, -118),
    "lid_underside": (("lid",), -50, -118),
    "bottom_shell": (("bottom_shell",), 50, -118),
    "screen_retainer": (("screen_retainer",), 55, -118),
}
OVERVIEW = ("assembled", "lid_underside", "bottom_shell", "screen_retainer")


def box(x0, y0, z0, x1, y1, z1):
    c = vtk.vtkCubeSource()
    c.SetBounds(x0, x1, y0, y1, z0, z1)
    return c


def source(part):
    if part == "glass":                               # front face 0.05 above the lid so it is not z-fighting
        gx0 = case.SCR_O[0] + case.S_L - case.G_OFF_R - case.G_W
        gy0 = case.SCR_O[1] + case.G_OFF_B
        return box(gx0, gy0, case.Z_SPCB_FRONT, gx0 + case.G_W, gy0 + case.G_H, case.TOP + 0.05), GLASS
    if part == "cap":
        (bx, by), h = case.BTN_XY, case.v(case.B["cap_size"]) / 2
        return box(bx - h, by - h, case.TOP, bx + h, by + h, case.TOP + case.v(case.B["cap_height"])), CAP
    r = vtk.vtkSTLReader()
    r.SetFileName(os.path.join(OUT, part + ".stl"))
    return r, SHELL if part == "bottom_shell" else PLASTIC


def scene(name):
    parts, elev, azim = VIEWS[name]
    ren = vtk.vtkRenderer()
    ren.SetBackground(0.94, 0.94, 0.89)
    for part in parts:
        src, color = source(part)
        m = vtk.vtkPolyDataMapper()
        m.SetInputConnection(src.GetOutputPort())
        a = vtk.vtkActor()
        a.SetMapper(m)
        a.GetProperty().SetColor(*color)
        ren.AddActor(a)
    e, z = math.radians(elev), math.radians(azim)
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(0, 0, 0)
    cam.SetPosition(math.cos(e) * math.cos(z), math.cos(e) * math.sin(z), math.sin(e))
    cam.SetViewUp(0, 0, 1)
    ren.ResetCamera()
    cam.Zoom(1.25)
    return ren


def shoot(renderers, size, path):
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*size)
    for ren in renderers:
        win.AddRenderer(ren)
    win.Render()
    img = vtk.vtkWindowToImageFilter()
    img.SetInput(win)
    img.Update()
    w = vtk.vtkPNGWriter()
    w.SetFileName(path)
    w.SetInputConnection(img.GetOutputPort())
    w.Write()
    print("wrote", path)


if __name__ == "__main__":
    prev = os.path.join(OUT, "previews")
    os.makedirs(prev, exist_ok=True)
    for name in VIEWS:
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        shoot([scene(name)], (1200, 800), os.path.join(prev, name + ".png"))
    if len(sys.argv) == 1:
        grid = []
        for i, name in enumerate(OVERVIEW):               # 2 x 2, first view top-left
            ren = scene(name)
            x, y = (i % 2) / 2, 0.5 - (i // 2) / 2
            ren.SetViewport(x, y, x + 0.5, y + 0.5)
            grid.append(ren)
        shoot(grid, (1800, 1200), os.path.join(prev, "overview.png"))
