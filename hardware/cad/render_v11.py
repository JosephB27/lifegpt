#!/usr/bin/env python3
"""Pictures of the v1.1 case from ./out/v11_*.stl (run case_v11.py first) -> out/v11_preview.png.
Held upright (USB end up): front, three-quarter, right side edge-on, and the lid off with the Pi, switch and mic in."""
import os
import sys

import vtk

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
COLORS = {"bottom_shell": (0.62, 0.63, 0.63), "lid": (0.90, 0.90, 0.87), "picture": (0.05, 0.07, 0.16),
          "handle": (0.93, 0.33, 0.10), "pi": (0.05, 0.36, 0.20), "switch": (0.75, 0.12, 0.12), "mic": (0.1, 0.1, 0.1), "screen": (0.1, 0.25, 0.6), "screen_holder": (0.95, 0.85, 0.3),
          "lid_grey": (0.62, 0.63, 0.63), "lid_black": (0.10, 0.10, 0.11), "lid_white": (0.96, 0.96, 0.94), "grille_back": (0.07, 0.07, 0.08)}
# camera direction (from the case toward the eye), up, parts left out
HIDE = ("pi", "mic", "switch", "screen", "cable", "lid")      # "lid" is the three colour bodies in one: drawn as those
VIEWS = [((0.0, 0.0, 1.0), (1, 0, 0), HIDE), ((-0.25, -0.55, 0.8), (1, 0, 0), HIDE), ((0.0, -1.0, 0.0), (1, 0, 0), HIDE),
         ((0.0, 0.0, 1.0), (1, 0, 0), ("lid", "lid_grey", "lid_black", "lid_white", "grille_back", "picture", "cable", "pi")),
         ((0.0, 0.0, -1.0), (1, 0, 0), HIDE)]      # lid off looking in, then the back


def actor(name):
    r = vtk.vtkSTLReader()
    r.SetFileName(os.path.join(OUT, f"v11_{name}.stl"))
    n = vtk.vtkPolyDataNormals()
    n.SetInputConnection(r.GetOutputPort())
    n.SetFeatureAngle(40)
    m = vtk.vtkPolyDataMapper()
    m.SetInputConnection(n.GetOutputPort())
    a = vtk.vtkActor()
    a.SetMapper(m)
    p = a.GetProperty()
    p.SetColor(*COLORS.get(name, (0.8, 0.8, 0.8)))
    p.SetAmbient(0.2), p.SetDiffuse(0.62), p.SetSpecular(0.08), p.SetSpecularPower(30)
    return a


def main(path, views=None, size=(3000, 900), scale=78):
    views = views or VIEWS
    names = [f[4:-4] for f in sorted(os.listdir(OUT)) if f.startswith("v11_") and f.endswith(".stl")]
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*size)
    for i, (d, up, skip) in enumerate(views):
        ren = vtk.vtkRenderer()
        ren.SetViewport(i / len(views), 0, (i + 1) / len(views), 1)
        ren.SetBackground(0.06, 0.06, 0.07)
        if skip and skip[0] == "only":
            skip = tuple(n for n in names if n not in skip[1:])
        for n in names:
            if n not in skip:
                ren.AddActor(actor(n))
        win.AddRenderer(ren)
        ren.AutomaticLightCreationOff()
        for pos, power in (((-0.7, 0.9, 1.0), 0.95), ((0.6, -0.3, 1.0), 0.25)):      # raking key light, so pits and seams read
            light = vtk.vtkLight()
            light.SetLightTypeToCameraLight()
            light.SetPosition(*pos)
            light.SetIntensity(power)
            ren.AddLight(light)
        cam = ren.GetActiveCamera()
        cam.ParallelProjectionOn()
        ren.ResetCamera()
        f = cam.GetFocalPoint()
        cam.SetPosition(f[0] + 400 * d[0], f[1] + 400 * d[1], f[2] + 400 * d[2])
        cam.SetViewUp(*up)
        ren.ResetCamera()
        cam.SetParallelScale(scale)
        ren.ResetCameraClippingRange()
    win.Render()
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(win)
    w = vtk.vtkPNGWriter()
    w.SetFileName(path)
    w.SetInputConnection(w2i.GetOutputPort())
    w.Write()
    print(path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, "v11_preview.png"))
    main(os.path.join(OUT, "v11_front.png"), VIEWS[1:2], (1100, 1500), 74)      # the face, large
    main(os.path.join(OUT, "v11_holder.png"), [((-0.35, -0.5, 0.8), (1, 0, 0), ("only", "screen_holder")),
                                               ((-0.35, -0.5, 0.8), (1, 0, 0), ("only", "screen_holder", "screen", "cable"))], (1600, 900), 36)
    main(os.path.join(OUT, "v11_lid.png"), [((0.45, 0.5, -0.75), (1, 0, 0), ("only", "lid")),
                                            ((0.45, 0.5, 0.75), (1, 0, 0), ("only", "bottom_shell", "handle"))], (1800, 1300), 80)
