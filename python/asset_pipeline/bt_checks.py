#!/usr/bin/env python3
"""bt_checks.py - every automatic check on the cast sprites, in one pass.  Nothing is written; exit code 1 on a failure.

    python bt_checks.py [key ...]

Fails (must be none):   sheet gate (stray pixels, canvas edge, below ground, master palette), more than 22 figure colours,
                        head not joined to the trunk, drawn-outline stair corners above 10 (needs the codeart2d skill),
                        a mouth that cannot be seen, an effect that blinks for one frame.
Reports (to judge):     covered faces, loose pieces, grip gaps, hidden weapons, limb jumps, skating feet, and how alike the
                        characters' ready stances, silhouettes and haircuts are.
"""
from __future__ import annotations

import itertools
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bt_core as core                   # noqa: E402
import bt_paint as pt                    # noqa: E402
import bt_heads as heads                 # noqa: E402
import bt_cast                           # noqa: E402
import bt_fluid                          # noqa: E402
import bt_moves as mv                    # noqa: E402
import bt_build as bb                    # noqa: E402

CORNERS = 10
sys.path.insert(0, str(Path.home() / ".claude/skills/codeart2d/scripts"))
try:
    from codeart_core import _l_corner_mask
except ImportError:                      # the rule lives in the skill; without it the corner check is skipped
    _l_corner_mask = None


def sequences(key):
    """(row name, poses, loops) exactly as the builder renders them."""
    m = mv.M[key]
    base = m["guard"]
    hp = mv.hurt_poses(base)
    spec = bt_cast.BY_KEY[key]
    normal, crit, dodge = (bt_fluid.row(mv, spec, n) for n in ("normal", "crit", "dodge"))
    return [("idle", m["idle"], True), ("normal", normal, False), ("crit", crit, False), ("dodge", dodge, False),
            ("hurt", [hp[1], hp[2]], False), ("death", [hp[1]] + mv.death_poses(base, m["death"]), False)]


def seen(info, names):
    top = {}
    for n, px in info["layers"]:
        for q in px:
            top[q] = n
    cells = {q for n, px in info["layers"] if n in names for q in px}
    return (sum(top[q] in names for q in cells) / len(cells)) if cells else 1.0


def frame_faults(spec, pose, info):
    """The things worth a second look in one frame."""
    lay = dict(info["layers"])
    face = set(lay.get("head", {})) | set(lay.get("eyes", {}))
    hair = set().union(*[set(lay.get(n, {})) for n in ("hair", "beard", "headgear", "braid")])
    top = {}
    for n, px in info["layers"]:
        for q in px:
            top[q] = n
    out = []
    bare = face - hair
    if bare and sum(top[q] in ("head", "eyes") for q in bare) / len(bare) < 0.62:
        out.append("face covered")
    if len([p for p in pt._pieces(info["canvas"]) if len(p) > 3]) > 1:
        out.append("loose piece")
    for n in ("weapon", "bow"):
        if pose["wv"] and len(lay.get(n, {})) > 8 and seen(info, (n,)) < 0.5:
            out.append(f"{n} hidden")
    if pose["wv"] and "weapon" in lay:
        hx, hy = info["J"]["an"][2]
        if min(max(abs(x + 0.5 - hx), abs(y + 0.5 - hy)) for x, y in lay["weapon"]) > 2.6:
            out.append("grip gap")
    return out


def joints(spec, pose):
    two = spec.get("weapon") in pt.FAR_OFF and pose["wv"] and not pose.get("one_hand")
    second = None
    if two:
        angle = pt.snapped(pose["w"] if pose["w"] is not None else pt.CARRY.get(spec.get("weapon"), 0))
        sized = pt.sized(spec)
        second = lambda h: core.add(h, core.vec(angle, pt.FAR_OFF[sized["weapon"]] * sized.get("wscale", 1.0)))
    pose = pt.carried(spec, pose)
    J = dict(core.solve(spec["body"], pose, second), female=False)
    return J if pose.get("exact") else pt.limb_rules(spec, J, pose, two)


def motion_faults(spec, poses):
    """Feet that slide while planted, and a hand or foot that jumps out and straight back."""
    js = [joints(spec, p) for p in poses]
    g = core.shape()["g"]
    out = []
    for i in range(1, len(poses)):
        a, b, pa, pb = js[i - 1], js[i], poses[i - 1], poses[i]
        planted = pa["plant"] and pb["plant"] and all(p[x][0] != "fk" and p[x][1] > 0.6 for p in (pa, pb) for x in ("ln", "lf"))
        planted = planted and not any(p.get(k) for p in (pa, pb) for k in ("hop", "lift")) and min(pa["shift"][1], pb["shift"][1]) >= -1
        if planted:
            d = [abs(b[x][2][0] - a[x][2][0]) for x in ("ln", "lf")]
            if min(d) > 3 * g or (math.dist(a["pelvis"], b["pelvis"]) < 2 and max(d) > 3 * g):
                out.append((i, "foot skates"))
    for i in range(1, len(poses) - 1):
        for key in ("an", "af", "ln", "lf"):
            p0, p1, p2 = [(J[key][2][0] - J["pelvis"][0], J[key][2][1] - J["pelvis"][1]) for J in js[i - 1:i + 2]]
            if math.dist(p0, p1) > 8 * g and math.dist(p1, p2) > 8 * g and math.dist(p0, p2) < 4 * g:
                out.append((i, f"{key} jumps"))
    return out


def blinks(spec, poses, moving):
    lifts = [p.get("air_lift", e.get("air_lift", 0.0)) for p, (_, _, e) in zip(poses, moving)]
    states = [e.get("cape_state") for _, _, e in moving]
    out = []
    for i in range(1, len(poses) - 1):
        if min(lifts[i - 1], lifts[i + 1]) - lifts[i] >= 0.35:
            out.append((i, "loose things drop for one frame"))
        if spec["key"] in bt_cast.LORDS and states[i - 1] == states[i + 1] != states[i]:
            out.append((i, "cape changes shape for one frame"))
    return out


def alike(table, measure, n=3, smallest=False):
    pairs = sorted(((measure(table[a], table[b]), a, b) for a, b in itertools.combinations(table, 2)), reverse=not smallest)
    return pairs[:n]


def main(argv):
    keys = argv or [c["key"] for c in bt_cast.CAST]
    master = bb.master_colours()
    fail, note = [], []
    stance, shape, hair = {}, {}, {}
    for key in keys:
        spec, rows = bb.build_character(key)
        used = {tuple(int(v) for v in c) for _, frames, _ in rows for f in frames for c in np.unique(f[f[..., 3] > 0][:, :3], axis=0)}
        fail += [f"{key}: {p}" for p in bb.check(key, rows, used, master)]
        figure, worst = set(), 0
        for name, poses, loop in sequences(key):
            rate = bb.FLUID_RATE if name in ("normal", "crit", "dodge") else 1.0
            moving = bb.motion(spec, poses, loop, rate)
            for i, (p, (vel, lead, extra)) in enumerate(zip(poses, moving)):
                posed = core.mix(p, lead=lead, fx=[], **extra)
                phase = 2 * math.pi * i / len(poses) if loop else i * 0.9 / rate           # as the builder draws it
                calm = 0.55 if loop else 1.0
                _, info = pt.render(spec, posed, phase, 0.0, dict(vel=vel, calm=calm, noshadow=True))
                figure |= set(info["canvas"].values())
                _, info = pt.render(spec, posed, phase, 0.0, dict(vel=vel, calm=calm, noshadow=True, nostring=True))
                note += [f"{key} {name} {i}: {what}" for what in frame_faults(spec, p, info)]
                J = info["J"]
                trunk = set(core.limb_masks(J)["torso"])
                head = heads.head_layers(spec, posed["expr"], J["neck"], J["head_angle"])
                chin = set(head["face"]) | set(head.get("beard", {}))
                if len({(x + dx, y + dy) for x, y in chin for dx in (-1, 0, 1) for dy in (0, 1, 2)} & trunk) < 4:
                    fail.append(f"{key} {name} {i}: head not joined to the body")
                if _l_corner_mask is not None:
                    mask = np.zeros((core.CH, core.CW), bool)
                    for x, y in info["lines"]:
                        if 0 <= x < core.CW and 0 <= y < core.CH:
                            mask[y, x] = True
                    worst = max(worst, int(_l_corner_mask(mask).sum()))
                if name == "idle" and i == 0:
                    ox = int(J["pelvis"][0])
                    shape[key] = {(x - ox, y) for x, y in info["canvas"]}
                    stance[key] = [math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) for limb in ("an", "af", "ln", "lf")
                                   for a, b in ((J[limb][0], J[limb][1]), (J[limb][1], J[limb][2]))] + [J["lean"]]
                    still = heads.head_layers(spec, None, (100, 100), 0.0)                  # the cut alone, same place for all
                    behind, front = pt.hair_tails(pt.sized(spec), heads.look_of(spec)[1], (100, 100), 0.0, 0.0, (0.0, 0.0))
                    hair[key] = set(still["hair"]) | set(still.get("back", {})) | set(behind) | set(front)
                    mouth = [q for q in head["mouth"] if q in head["face"]]
                    frame, _ = pt.render(spec, posed, phase, 0.0, dict(vel=vel, noshadow=True))
                    if not any(tuple(frame[y, x, :3]) != tuple(frame[y - 1, x, :3]) for x, y in mouth):
                        fail.append(f"{key}: the mouth cannot be seen")
            if name in ("normal", "crit", "dodge"):
                note += [f"{key} {name} {i}: {what}" for i, what in motion_faults(spec, poses)]
                fail += [f"{key} {name} {i}: {what}" for i, what in blinks(spec, poses, moving)]
        if len(figure) > bb.BUDGET:
            fail.append(f"{key}: {len(figure)} figure colours (budget {bb.BUDGET})")
        if worst > CORNERS:
            fail.append(f"{key}: {worst} outline stair corners (limit {CORNERS})")
        print(f"{key:11s} figure colours {len(figure):2d}   worst corners {worst if _l_corner_mask is not None else '-'}", flush=True)
    if len(keys) > 1:
        gap = lambda a, b: sum(min(abs(x - y) % 360, 360 - abs(x - y) % 360) for x, y in zip(a, b)) / len(a)
        overlap = lambda a, b: len(a & b) / max(1, len(a | b))
        for title, found, unit in (("closest ready stances", alike(stance, gap, smallest=True), "deg"),
                                   ("most alike silhouettes", alike(shape, overlap), "overlap"),
                                   ("most alike hair", alike(hair, overlap), "overlap")):
            print(f"{title}: " + ", ".join(f"{a}/{b} {v:.2f} {unit}" for v, a, b in found))
    print(f"\nto judge ({len(note)}):" if note else "\nnothing to judge")
    for line in note:
        print("  " + line)
    print(f"\nFAILURES ({len(fail)}):" if fail else "\nall checks pass")
    for line in fail:
        print("  " + line)
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
