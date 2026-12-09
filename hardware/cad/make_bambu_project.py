#!/usr/bin/env python3
"""One Bambu Studio project for the whole v1.1 case -> out/print/lifegpt_case.3mf. Three plates:

  1  grey    the lid (one object, three parts: grey, black grille skin, orange logo and dots), the shell, the holder
  2  black   the sheet behind the grille
  3  orange  the lever

Run after case_v11.py and make_plate_v11.py (it uses out/print/stl/*.stl). Bambu Studio itself builds the file, through
its command line, so it opens like any project saved from the app: printer P1S 0.4, 0.20 mm Standard, four PLA
slots coloured grey / black / white / orange, textured plate. The project is NOT sliced: Joseph slices it.

    python3 make_bambu_project.py            # build the project
    python3 make_bambu_project.py --slice    # also slice a copy and print time and filament per plate (a check)
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "out", "print", "stl")
OUT = os.path.join(HERE, "out", "print", "lifegpt_case.3mf")
BAMBU = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROFILES = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
PRESETS = (("machine", "Bambu Lab P1S 0.4 nozzle"), ("process", "0.20mm Standard @BBL X1C"),
           ("filament", "Bambu PLA Basic @BBL P1S 0.4 nozzle"))
COLOURS = ["#8E9089", "#161616", "#FFFFFF", "#FF6A13"]      # slots 1-4: grey, black, white, orange
# The logo and corner dots (the file is still called lid_3_white) print in ORANGE, slot 4, like the lever: Joseph,
# 2026-12-08. His white spool turned out to be Support for PLA, which does not bond to PLA. Slot 3 is unused.
# plate name, [(file, filament slot, object number)]. Files with the same object number become one object with parts
PLATES = [
    ("1 grey - lid with black and white, shell, holder",
     [("lid_1_grey", 1, 1), ("lid_2_black", 2, 1), ("lid_3_white", 4, 1), ("shell_grey", 1, 2), ("screen_holder_grey", 1, 3)]),
    ("2 black - sheet behind the grille", [("grille_back_black", 2, 4)]),
    ("3 orange - lever", [("lever_orange", 4, 5)]),
]
NAMES = {1: "lid", 2: "shell", 3: "screen holder", 4: "grille back sheet", 5: "lever"}


def flat(kind, name):
    """A system preset with everything it inherits written out: the command line does not follow `inherits`."""
    c = json.load(open(os.path.join(PROFILES, kind, name + ".json")))
    base = flat(kind, c["inherits"]) if c.get("inherits") else {}
    base.update({k: v for k, v in c.items() if k != "inherits"})
    return base


def run(args, cwd):
    r = subprocess.run([BAMBU, "--debug", "1"] + args, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Bambu Studio failed ({r.returncode}):\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")


def build(tmp):
    files = {}
    for kind, name in PRESETS:
        c = flat(kind, name)
        c.update(name=name)
        c["from"] = "system"
        c.pop("instantiation", None)
        files[kind] = os.path.join(tmp, kind + ".json")
        json.dump(c, open(files[kind], "w"))
    plates = [{"plate_name": name, "need_arrange": True, "objects": [
        {"path": os.path.join(STL, f + ".stl"), "count": 1, "filaments": [slot], "assemble_index": [obj],
         "pos_x": [0], "pos_y": [0], "pos_z": [0], "subtype": "normal_part"} for f, slot, obj in parts]} for name, parts in PLATES]
    json.dump({"plates": plates}, open(os.path.join(tmp, "assemble.json"), "w"))
    raw = os.path.join(tmp, "raw.3mf")
    run(["--load-assemble-list", "assemble.json", "--load-settings", f"{files['machine']};{files['process']}",
         "--load-filaments", ";".join([files["filament"]] * len(COLOURS)), "--curr-bed-type", "Textured PEI Plate",
         "--export-3mf", raw], tmp)
    with zipfile.ZipFile(raw) as zin, zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            data = zin.read(it.filename)
            if it.filename == "Metadata/project_settings.config":
                c = json.loads(data)
                c["filament_colour"] = COLOURS
                data = json.dumps(c, indent=4).encode()
            elif it.filename == "Metadata/model_settings.config":
                text = data.decode()
                # Name each object, and give it its own filament slot as well as its parts: an object with one
                # part and no slot of its own is sliced on slot 1 whatever its part says (the lever came out of
                # slot 1 on the first try, 2026-12-07)
                for n, name in NAMES.items():
                    slot = next(sl for _, parts in PLATES for _, sl, obj in parts if obj == n)
                    text = text.replace(f'<metadata key="name" value="assemble_{n}"/>',
                                        f'<metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="{slot}"/>')
                data = text.encode()
            zout.writestr(it, data)
    print(f"{OUT}  {os.path.getsize(OUT) // 1024} KB")


def slice_check(tmp):
    out = os.path.join(tmp, "sliced.3mf")
    run([OUT, "--slice", "0", "--export-3mf", out], tmp)
    info = zipfile.ZipFile(out).read("Metadata/slice_info.config").decode()
    for pl in info.split("<plate>")[1:]:
        get = lambda key: re.search(rf'key="{key}" value="([^"]*)"', pl).group(1)
        sec = int(get("prediction"))
        layers = sorted((int(r.split()[0]), int(r.split()[1]), len(f.split())) for f, r in re.findall(r'filament_list="([\d ]+)" layer_ranges="([\d ]+)"', pl))
        print(f"  plate {get('index')}: {sec // 3600} h {sec % 3600 // 60:02d} min, {get('weight')} g, support used: {get('support_used')}, "
              f"colours by layer: {', '.join(f'{a}-{b}: {n}' for a, b, n in layers)}")
    for pl in info.split("<plate>")[1:]:
        used = re.findall(r'<filament id="(\d+)"[^>]*color="(#\w+)"[^>]*used_g="([\d.]+)"', pl)
        print("    slots used:", ", ".join(f"{i} {c} {g} g" for i, c, g in used))


if __name__ == "__main__":
    if not os.path.exists(BAMBU):
        sys.exit("Bambu Studio is not installed at " + BAMBU)
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        if "--slice" in sys.argv:
            slice_check(tmp)
