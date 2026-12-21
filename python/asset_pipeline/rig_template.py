"""One template rig for the whole cast (Rigby2D).

  python rig_template.py build            write pixel_tools/rigs/tactics/_template/template.json (grey mannequin, all motion sets)
  python rig_template.py cast [out]       derive every character from the template and rebuild the sheets (= rig_cast.py)
  python rig_template.py check            confirm every character rig has the template's bones, rotations, IK and motion names
  python rig_template.py push NAME CHAR.. copy one template animation to characters with Rigby's retarget_animation

What is shared (identical in every rig): the bone names and hierarchy, every bone's setup rotation, the two leg IK
constraints, the slot order, and the motion names.  What is adjusted per character: bone lengths and joint positions from
the body type (core.BODIES), the body-part pictures, the standing pose and the family's motion keys (rig_moves.py).
To change one thing for everybody, change the template; to change one body, change its entry in core.BODIES.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import rig3d
import rig_cast
import rig_moves
import rig_pilot as base
from pngio import save_png

core, bt_cast, mv, bb = base.core, base.bt_cast, base.mv, base.bb
FOLDER = base.RIGS / "tactics" / "_template"
REFERENCE = "ilsa"                 # the body the template's lengths come from

# Local setup rotation of every bone, the same in all rigs (taken from the reference body's bind pose).
CANON = {"hip": 0.0, "spine": 88.21, "head": 1.79, "upperarm_far": 172.817, "forearm_far": 21.501, "hand_far": 0.0,
         "upperarm_near": 169.901, "forearm_near": 21.351, "hand_near": 0.0, "weapon": 5.538, "thigh_far": -79.114,
         "shin_far": -10.886, "foot_far": 0.0, "thigh_near": -87.879, "shin_near": -14.65, "foot_near": 0.0}
CANON.update({rig3d.bone(n): 0.0 for n in rig3d.CHANNELS})        # the 3D helper bones: yaw, twist, bank, swing planes, shield, steps


class TemplateSkeleton(base.Skeleton):
    """The renderer's joints for this body, on the template's bones: positions and lengths follow the body, rotations do not."""

    def __init__(self, spec):
        super().__init__(spec)
        for n in rig3d.CHANNELS:                                    # helper bones carry the 3D channels as their rotations
            self.add(rig3d.bone(n), "root", (0.0, 0.0), 0.0, 0.0)

    def add(self, name, parent, at, rot, length=0.0):
        (px, py), pr = self.world[parent]
        world_rot = pr + CANON[name]
        dx, dy = at[0] - px, at[1] - py
        c, s = math.cos(math.radians(-pr)), math.sin(math.radians(-pr))
        self.world[name] = (at, world_rot)
        self.bones.append({"name": name, "parent": parent, "x": round(dx * c - dy * s, 3), "y": round(dx * s + dy * c, 3),
                           "rotation": CANON[name], "length": round(length, 3)})


def use_template():
    base.Skeleton = TemplateSkeleton                       # rig_cast.build_rig makes its skeleton through base.Skeleton


def setup_spec(key):
    spec = dict(bt_cast.BY_KEY[key])
    spec["colours"] = bb.colour_map(spec, mv.M[key])
    rig_cast.ILSA_LEG[0] = sum(core.solve(bt_cast.BY_KEY[REFERENCE]["body"], core.F())["B"][k] for k in ("thigh", "shin"))
    return spec


def grey(folder):
    """The body-part pictures as a plain mannequin."""
    for p in folder.glob("*.png"):
        im = Image.open(p).convert("RGBA")
        a = np.array(im)
        lum = (a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11).astype(np.uint8)
        lum = (96 + (lum.astype(int) - 96) * 0.6).clip(0, 255).astype(np.uint8)
        a[..., 0] = a[..., 1] = lum
        a[..., 2] = (lum + 8).clip(0, 255)
        save_png(Image.fromarray(a), p)


def seed_ops():
    """Every way of fighting, keyed from rig_moves on its own character's body and standing pose, named <character>_<move>."""
    use_template()
    ops = []
    for key in rig_moves.CAST:
        spec = setup_spec(key)
        sk = TemplateSkeleton(spec)
        st = rig_cast.Stand(spec, sk)
        for name, anim in rig_moves.animations(key).items():
            keys = rig_cast.densify(rig_cast.apply_overlays([rig_cast.resolve(spec, sk, st, k) for k in anim["keys"]], anim.get("overlay")))
            ops += rig_cast.key_ops(sk, f"{key}_{name}", keys)
    return ops


def build(rigby, reseed=False):
    """Make the template.  Once it exists its motions are the ones edited in Rigby: build leaves them alone, reseed replaces them
    with the keys in rig_moves.py (the old file is kept as template.backup.json)."""
    use_template()
    template = FOLDER / "template.json"
    if template.exists() and not reseed:
        print("template exists; its motions are kept (use reseed to rewrite them from rig_moves.py)")
        return
    FOLDER.mkdir(parents=True, exist_ok=True)
    if template.exists():
        (FOLDER / "template.backup.json").write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
    spec = setup_spec(REFERENCE)
    sk, st, path, _ = rig_cast.build_rig(rigby, spec, FOLDER, {})
    grey(FOLDER / "images")
    rigby.call("batch_edit", path=str(path), operations=seed_ops())
    if template.exists():
        template.unlink()
    path.rename(template)
    n = len(json.loads(template.read_text(encoding="utf-8"))["animations"])
    print("template:", template, n, "animations,", len(sk.bones), "bones")


def rig_of(key):
    return json.loads((base.RIGS / "tactics" / key / f"{key}.json").read_text(encoding="utf-8"))


def structure(data):
    bones = {b["name"]: (b.get("parent"), round(b.get("rotation", 0.0), 3)) for b in data["bones"]}
    ik = sorted((c["name"], tuple(c["bones"]), c["target"]) for c in data.get("ik", []))
    return bones, ik, [s["name"] for s in data["slots"]]


def check():
    ref = structure(json.loads((FOLDER / "template.json").read_text(encoding="utf-8")))
    bad = 0
    for c in bt_cast.CAST:
        key = c["key"]
        try:
            data = rig_of(key)
        except FileNotFoundError:
            print(f"{key:11s} not built yet")
            continue
        bones, ik, slots = structure(data)
        diffs = []
        if bones != ref[0]:
            diffs.append("bones " + ", ".join(sorted(n for n in set(bones) | set(ref[0]) if bones.get(n) != ref[0].get(n))))
        if ik != ref[1]:
            diffs.append("IK differs")
        missing = [s for s in ("torso", "head") + (() if bt_cast.BY_KEY[key].get("weapon") == "bow" else ("weapon",)) if s not in slots]
        if missing:
            diffs.append("slots missing " + ",".join(missing))
        bad += bool(diffs)
        print(f"{key:11s} {'same as template' if not diffs else '; '.join(diffs)}  (animations: {', '.join(data.get('animations', {}))})")
    print("all rigs share the template" if not bad else f"{bad} rigs differ")


def push(rigby, name, chars):
    use_template()
    template = str(FOLDER / "template.json")
    for key in chars:
        path = str(base.RIGS / "tactics" / key / f"{key}.json")
        print(key, rigby.call("retarget_animation", source=template, path=path, animation=name, name=f"t_{name}", mode="relative", replace=True)[:200])


def main(argv):
    cmd = argv[0] if argv else "build"
    if cmd == "cast":
        use_template()
        rig_cast.SOURCE = FOLDER / "template.json"
        rig_cast.main(argv[1:])
        return
    if cmd == "check":
        check()
        return
    rigby = base.Rigby()
    try:
        if cmd in ("build", "reseed"):
            build(rigby, reseed=cmd == "reseed")
        elif cmd == "push":
            push(rigby, argv[1], argv[2:])
    finally:
        rigby.close()


if __name__ == "__main__":
    main(sys.argv[1:])
