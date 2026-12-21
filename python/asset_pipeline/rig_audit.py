#!/usr/bin/env python3
"""rig_audit.py - checks every rigged row for what a viewer would call a glitch.

Per row, from the rendered frames and the joints they were drawn from:
  isolated   body pixels with no neighbour (a speck)
  pieces     body fragments of more than 3 pixels that are not joined to the figure
  stalls     one frame where the figure all but stops between two moving frames (a stutter)
  jitter     the pelvis changes direction by tiny steps on consecutive frames (a shiver)
  backward   an elbow or knee bent the wrong way in a frame
  stretch    trunk length off by more than 18% (a detached head or hips); yaw turns are allowed for
  jump       biggest centre-of-body move between two frames, in pixels (flagged above 34 unless the body is rolling)
Expected fast beats (the blow itself) are not counted as stalls or jumps.
"""
from __future__ import annotations

import math

import numpy as np

import rig3d

import rig_pilot as base

core, pt = base.core, base.pt


def neighbours(mask):
    p = np.pad(mask, 1)
    return sum(np.roll(np.roll(p, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx))[1:-1, 1:-1]


def bend(root, mid, end):
    """Sine of the angle the joint is bent by, signed (negative one way, positive the other)."""
    c = (mid[0] - root[0]) * (end[1] - mid[1]) - (mid[1] - root[1]) * (end[0] - mid[0])
    return c / ((math.dist(root, mid) * math.dist(mid, end)) or 1.0)


def audit_row(spec, name, poses, infos):
    issues = {"where": [], "isolated": 0, "pieces": 0, "stalls": 0, "jitter": 0, "backward": 0, "stretch": 0, "jump": 0.0}
    centres, pelvis = [], []
    for info in infos:
        mask = np.zeros((core.CH, core.CW), bool)
        for (x, y) in info["canvas"]:
            if 0 <= x < core.CW and 0 <= y < core.CH:
                mask[y, x] = True
        n = neighbours(mask)
        issues["isolated"] += int((mask & (n == 0)).sum())
        if len([c for c in pt._pieces(info["canvas"]) if len(c) > 3]) > 1:
            issues["pieces"] += 1
            issues["where"].append(f"f{len(centres)}:piece")
        ys, xs = np.nonzero(mask)
        centres.append((xs.mean(), ys.mean()) if len(xs) else (0.0, 0.0))
        pelvis.append(info["J"]["pelvis"])
    # direction of each bend in the body's own frame (cross product sign relative to the trunk), compared with the standing pose
    stand = pt.render(spec, pt.carried(spec, base.mv.M[spec["key"]]["idle"][0]), 0.0, 0.0, dict(noshadow=True))[1]["J"]
    ref = {k: np.sign(bend(*stand[k])) for k in ("ln", "lf", "an", "af")}
    for fi, (info, p) in enumerate(zip(infos, poses)):
        J = info["J"]
        for k in ("ln", "lf"):                                           # knees never bend backward
            b = bend(*J[k])
            if ref[k] and np.sign(b) != ref[k] and abs(b) > 0.2:
                issues["backward"] += 1
                issues["where"].append(f"f{fi}:{k}")
                break
        for k in ("an", "af"):                                           # elbows may straighten; only a clear reverse counts
            b = bend(*J[k])
            if ref[k] and np.sign(b) != ref[k] and abs(b) > (0.6 if rig3d.active(p.get("m3")) else 0.35):   # a limb swung through depth foreshortens: only a clear reverse counts
                issues["backward"] += 1
                issues["where"].append(f"f{fi}:{k}")
                break
        trunk = math.dist(J["pelvis"], J["neck_joint"] if "neck_joint" in J else J["neck"])
        want = J["B"]["torso"] + 0.4
        if not rig3d.active(p.get("m3")) and abs(trunk - want) > want * 0.18:
            issues["stretch"] += 1
            issues["where"].append(f"f{fi}:trunk {trunk:.1f}/{want:.1f}")
    speed = [math.dist(a, b) for a, b in zip(pelvis, pelvis[1:])]
    for i in range(1, len(speed) - 1):
        if speed[i - 1] > 4 and speed[i + 1] > 4 and speed[i] < 0.2 * (speed[i - 1] + speed[i + 1]) / 2:
            issues["stalls"] += 1
            issues["where"].append(f"f{i + 1}:stall")
    steps = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(pelvis, pelvis[1:])]
    run = 0
    for a, b in zip(steps, steps[1:]):
        flip = a[0] * b[0] < 0 and 0 < abs(a[0]) < 2 and 0 < abs(b[0]) < 2
        run = run + 1 if flip else 0
        if run >= 2:
            issues["jitter"] += 1
    rolling = any(abs(p.get("torso", 0)) > 100 for p in poses)
    jumps = [math.dist(a, b) for a, b in zip(centres, centres[1:])]
    issues["jump"] = round(max(jumps, default=0.0), 1)
    if jumps and max(jumps) > 34:
        issues["where"].append(f"f{int(np.argmax(jumps)) + 1}:jump")
    issues["flag_jump"] = issues["jump"] > 34 and not rolling
    return issues


def line(key, name, i):
    flags = [f"{k} {i[k]}" for k in ("isolated", "pieces", "stalls", "jitter", "backward", "stretch") if i[k]]
    if i["flag_jump"]:
        flags.append(f"jump {i['jump']}")
    return f"{key:11s} {name:14s} " + ("clean" if not flags else ", ".join(flags)) + f"  (max move {i['jump']})" + ("  [" + ", ".join(i["where"][:8]) + "]" if i["where"] else "")
