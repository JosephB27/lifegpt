#!/usr/bin/env python3
"""Render PNG previews of the STL files in ./out (no CAD GUI needed).

  python3 case.py && python3 render_preview.py            # all views + overview.png
  python3 render_preview.py assembled                     # one view

Uses VTK, which `pip install cadquery` already brings in. `assembled` is the closed case with stand-ins
for the screen glass and the button cap, placed from dimensions.yaml. `upright` is the same, held like a
walkie-talkie. `power_side` is the long edge with the USB-C opening, with a stand-in for the power plug,
and `power_port` is that opening close up, empty.
"""
import math
import os
import sys

import vtk

import case

OUT = case.OUT
PLASTIC, SHELL, GLASS, CAP = (0.80, 0.80, 0.76), (0.70, 0.70, 0.66), (0.04, 0.04, 0.05), (0.78, 0.10, 0.10)
CORD, METAL, BOARD = (0.12, 0.12, 0.13), (0.62, 0.64, 0.68), (0.05, 0.36, 0.20)


def orbit(elev, azim):
    e, z = math.radians(elev), math.radians(azim)
    return (math.cos(e) * math.cos(z), math.cos(e) * math.sin(z), math.sin(e))


# name: (parts, direction the camera sits in, which way is up in the picture, zoom[, point to look at]).
# Lid and shell share one coordinate system, so they stack
Z_UP = (0, 0, 1)
CLOSED = ("bottom_shell", "lid", "glass", "cap")
VIEWS = {
    "assembled": (CLOSED, (0.3, 0.6, 0.75), (0, 1, 0), 1.25),                 # reading way up, top edge toward you
    "upright": (CLOSED, (-0.25, 0.6, 0.75), (1, 0, 0), 0.85),                 # like a walkie-talkie, USB end up
    "power_side": (CLOSED + ("power_plug", "power_cord"), (-0.45, -0.8, 0.4), Z_UP, 1.15),
    "power_port": (CLOSED + ("pi", "usbc_socket"), (-0.06, -1.0, 0.08), Z_UP, 4.2, (case.UC_X + 8, case.outer_xy()[1], 5.0)),      # nearly square on
    "lid_top": (("lid",), orbit(50, -118), Z_UP, 1.25),
    "lid_underside": (("lid",), orbit(-50, -118), Z_UP, 1.25),
    "bottom_shell": (("bottom_shell",), orbit(50, -118), Z_UP, 1.25),
    "screen_retainer": (("screen_retainer",), orbit(55, -118), Z_UP, 1.25),
}
OVERVIEW = ("assembled", "upright", "power_side", "bottom_shell", "lid_underside", "screen_retainer")
COLS = 3


def box(x0, y0, z0, x1, y1, z1):
    c = vtk.vtkCubeSource()
    c.SetBounds(x0, x1, y0, y1, z0, z1)
    return c


def source(part):
    if part == "glass":                               # front face 0.05 above the lid so it is not z-fighting
        gx0 = case.SCR_O[0] + case.S_L - case.G_OFF_R - case.G_W
        gy0 = case.SCR_O[1] + case.G_OFF_B
        return box(gx0, gy0, case.Z_SPCB_FRONT, gx0 + case.G_W, gy0 + case.G_H, case.TOP + 0.05), GLASS
    if part == "cap":                                 # the round head, standing in its recess in the side wall
        d0, d1 = case.BTN_RECESS - case.BTN_CAP_H, case.BTN_RECESS - case.BTN_BOSS
        c = vtk.vtkCylinderSource()                   # axis along Y = through the wall in the button's frame
        c.SetRadius(case.BTN_CAP_D / 2)
        c.SetHeight(d1 - d0)
        c.SetResolution(48)
        ang, ox, oy = case.wall_frame()
        t = vtk.vtkTransform()
        t.PostMultiply()
        t.Translate(0, (d0 + d1) / 2, case.BTN_Z)
        t.RotateZ(ang)
        t.Translate(ox, oy, 0)
        f = vtk.vtkTransformPolyDataFilter()
        f.SetTransform(t)
        f.SetInputConnection(c.GetOutputPort())
        return f, CAP
    if part == "power_plug":                          # the plug's grip, pushed home in the socket
        return box(*case.usbc_plug_box()), CORD
    if part == "power_cord":
        x0, y0, z0, x1, y1, z1 = case.usbc_plug_box()
        c = vtk.vtkCylinderSource()                   # its axis is Y already
        c.SetRadius(1.9)
        c.SetHeight(30.0)
        c.SetResolution(24)
        c.SetCenter((x0 + x1) / 2, y0 - 15.0, (z0 + z1) / 2)
        return c, CORD
    if part == "pi":
        return box(0, 0, 0, case.PI_L, case.PI_W, case.PI_T), BOARD
    if part == "usbc_socket":
        w, h = case.v(case.UC["receptacle"])
        return box(case.UC_X - w / 2, -case.UC_OVERHANG, case.PI_T, case.UC_X + w / 2, 6.0, case.PI_T + h), METAL
    r = vtk.vtkSTLReader()
    r.SetFileName(os.path.join(OUT, part + ".stl"))
    return r, SHELL if part == "bottom_shell" else PLASTIC


def scene(name):
    parts, where, up, zoom = VIEWS[name][:4]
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
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(0, 0, 0)
    cam.SetPosition(*where)
    cam.SetViewUp(*up)
    ren.ResetCamera()
    if len(VIEWS[name]) > 4:                              # look at one spot instead of the middle of the case
        shift = [a - b for a, b in zip(VIEWS[name][4], cam.GetFocalPoint())]
        cam.SetFocalPoint(*VIEWS[name][4])
        cam.SetPosition(*[a + b for a, b in zip(cam.GetPosition(), shift)])
    cam.Zoom(zoom)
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
        rows = -(-len(OVERVIEW) // COLS)
        for i, name in enumerate(OVERVIEW):               # first view top-left
            ren = scene(name)
            x, y = (i % COLS) / COLS, 1 - (i // COLS + 1) / rows
            ren.SetViewport(x, y, x + 1 / COLS, y + 1 / rows)
            grid.append(ren)
        shoot(grid, (600 * COLS, 400 * rows), os.path.join(prev, "overview.png"))
