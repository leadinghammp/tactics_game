#!/usr/bin/env python3
"""pc_export.py <key> <out.json> - dump one character's battle motion as per-frame joints for the pixelcore prototype.

Coordinates are pixelcore rest space: u = px forward (right) of the anchor, v = px up from the ground row.
Per frame: pelvis, neck, head, near/far shoulder-elbow-hand, near/far hip-knee-ankle, the weapon tip, the frame ms."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bt_core as core
import bt_cast
import bt_build as bb
import bt_moves as mv
import rig_moves
import rig_cast as rc
import rig_pilot as base
import rig_template


def uv(p):
    return [round(p[0] - core.ANCHOR_X, 2), round(core.GROUND - p[1], 2)]


def main(key, out):
    rig_template.use_template()
    rc.SOURCE = rig_template.FOLDER / "template.json"
    spec = dict(bt_cast.BY_KEY[key])
    spec["colours"] = bb.colour_map(spec, mv.M[key])
    rc.ILSA_LEG[0] = sum(core.solve(bt_cast.BY_KEY["ilsa"]["body"], core.F())["B"][k] for k in ("thigh", "shin"))
    rigby = base.Rigby()
    try:
        folder = base.RIGS / "tactics" / key
        anims = rig_moves.animations(key)
        sk, st, path, filled = rc.build_rig(rigby, spec, folder, anims, rc.SOURCE)
        rows = {}
        for name, anim in anims.items():
            if name == "death":
                continue
            poses, ms = rc.play(rigby, spec, sk, path, name, anim, filled[name])
            frames = []
            for p, m in zip(poses, ms):
                q = core.mix(p, plant=not p["airborne"])
                J = core.solve(spec["body"], q)
                _, info = None, None
                fr = dict(ms=m, pelvis=uv(J["pelvis"]), neck=uv(J["neck"]),
                          an=[uv(x) for x in J["an"]], af=[uv(x) for x in J["af"]],
                          ln=[uv(x) for x in J["ln"]], lf=[uv(x) for x in J["lf"]],
                          wpn=q.get("w"), roll=q.get("roll", 0.0), fx=[list(map(str, e[:1])) for e in p.get("fx", [])])
                if "head" in J:
                    fr["head"] = uv(J["head"])
                frames.append(fr)
            rows[name] = dict(strike=anim.get("strike"), frames=frames)
        Path(out).write_text(json.dumps(dict(key=key, body=spec["body"] if isinstance(spec["body"], (str, int, float)) else None, rows=rows)), encoding="utf-8")
        print("pose keys:", sorted(poses[0].keys())[:40])
        print("J keys:", sorted(k for k in J.keys() if not callable(J[k])))
    finally:
        rigby.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
