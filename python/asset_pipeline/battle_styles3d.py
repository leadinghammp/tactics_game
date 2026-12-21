#!/usr/bin/env python3
"""battle_styles3d.py - the five weapon styles again, now with body rotation about the vertical axis.

Planar limb angles come from battle_styles; each frame adds (yaw, twist, hturn):
  yaw   - hips/legs: 0 faces right, 90 faces the camera, -90 faces away, 180 faces left
  twist - shoulders relative to the hips (coil / open up)
  hturn - head relative to the hips (look over the shoulder at the target)
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                      # noqa: E402
import battle3d as b3                        # noqa: E402
import battle_styles as bs                   # noqa: E402
from battle_styles import (put, disc, dust, speed, burst, ring, orb, bolt, line_px, tri_px, arrow_px,   # noqa: E402,F401
                           WHITE, PALE, STRING, GLOW, CORE, GLOW2)

# (yaw, twist, hturn) per frame
ROT = {
    "brisa": [(45, 0, -20), (40, -10, -25), (10, -30, 20), (5, -15, -5), (0, 0, 0), (-5, 20, 5), (-8, 25, 8), (-6, 22, 6),
              (0, 12, 0), (15, 0, -10), (35, 0, -20), (45, 0, -20)],
    "ragnar": [(60, 0, 0), (40, -40, 20), (-20, -60, 60), (-50, -20, 80), (10, 10, 0), (40, 20, 0), (55, 0, 0), (52, 0, 0), (52, 0, 0),
               (55, 0, 0), (60, 0, 0), (60, 0, 0)],
    "soraya": [(55, 0, 0), (55, -5, 0), (55, -15, 0), (40, -20, 0), (25, -20, 5), (10, 0, 5), (0, 20, 5), (-5, 25, 5), (10, 10, 0),
               (40, 0, 0), (55, 0, 0)],
    "tobias": [(-60, 20, 70), (-80, -10, 80), (-40, 0, 40), (-5, 0, 5), (20, -10, 0), (45, 20, 0), (60, -25, 0), (50, 0, 0),
               (150, 0, 0), (160, 0, 0), (120, 0, 0)],
    "pip": [(60, 0, -30), (30, 0, -10), (10, 0, 0), (0, 0, 0), (0, 10, 0), (0, 10, 0), (-5, -15, 0), (-10, -20, 0), (15, 0, 0), (40, 0, 0)],
}


def sequence(ch):
    poses, ms = bs.SEQ[ch]
    out = []
    for p, (yaw, tw, ht) in zip(poses, ROT[ch]):
        q = copy.deepcopy(p)
        q["yaw"], q["twist"], q["hturn"] = yaw, tw, ht
        out.append(q)
    return out, list(ms)


def frame_geometry(pup, pose, dist):
    """Joints and weapon tip in final cell coordinates (mirrored frames are flipped back)."""
    v, mir = pup.pick(pose)
    p2 = bs_mirror(pose) if mir else pose
    chir = -1 if mir else 1
    J = b3.sh3(pup.look, p2, chir)
    h = J["sw_hand"]
    a = math.radians(p2["blade"])
    tip = (h[0] + math.cos(a) * math.cos(J["_ys"] * b3.WEAPON_TURN) * dist, h[1] + math.sin(a) * dist)
    prims = b3.weapon3(pup.look, p2, J, chir)

    def fx(pt):
        return (64 - pt[0], pt[1]) if mir else (pt[0], pt[1])
    G = {k: fx(J[k]) for k in J if not k.startswith("_")}
    G["tip"] = fx(tip)
    return G, prims, mir, fx


def bs_mirror(p):
    from puppet3d import mirror_pose
    return mirror_pose(p)


def effects(ch, pup, poses, frames, tip_dist, keys=None):
    keys = keys or list(range(len(frames)))
    for fi, o in enumerate(frames):
        i = keys[fi]                                   # effects are written against the authored key poses
        pose_i = poses[fi]
        G, prims, mir, fx = frame_geometry(pup, pose_i, tip_dist)
        an, af = G["ln_ankle"], G["lf_ankle"]
        tx, ty = G["tip"]
        hx, hy = G["sw_hand"]
        foot_x = min(an[0], af[0])
        if ch == "brisa":
            if i in (3, 4):
                dust(o, foot_x - 3, 60, n=3, spread=4, seed=i)
                speed(o, 26, 50, int(tx) - 24, 8, n=3, seed=i)
            if i in (5, 6, 8):
                dust(o, foot_x - 2, 60, n=4, spread=5, seed=i)
                speed(o, 30, 46, int(hx) - 4, 14, n=4, seed=i + 3)
        if ch == "ragnar":
            if i in (3, 5):
                dust(o, an[0], 60, n=3, spread=5, seed=i)
            if i == 6:
                burst(o, min(max(tx, 8), 56), 60, r=11)
                dust(o, an[0] - 4, 60, n=4, spread=6, seed=i)
            if i in (7, 8):
                burst(o, min(max(tx, 8), 56), 60, r=8 if i == 7 else 6)
        if ch == "soraya":
            if i in (3, 4, 5):
                ring(o, tx, ty, 6 + (i - 3) * 1.5, phase=i * 0.4)
                orb(o, tx, ty, 3.6 + (i - 3) * 0.6)
            if i == 6:
                orb(o, tx, ty, 5.2)
                ring(o, tx, ty, 8, GLOW2, 20)
            if i == 7:
                orb(o, tx, ty, 4)
                bolt(o, tx + 3, ty, max(6, 62 - tx))
            if i == 8:
                bolt(o, min(tx + 14, 50), ty - 1, 14)
            if i in (1, 2, 9, 10):
                disc(o, tx, ty, 3.6, GLOW)
                disc(o, tx, ty, 1.8, CORE)
        if ch == "tobias":
            import puppet_build as pb
            if i in (3, 4):
                speed(o, 22, 52, int(an[0]), 18, n=5, seed=i)
                dust(o, an[0] - 4, 60, n=3, spread=5, seed=i)
            if i == 5:
                dust(o, an[0], 60, n=3, spread=5, seed=i)
            if i in (5, 6, 7):
                pts = []
                for k in range(11):
                    ps = br.blend(poses[max(fi - 1, 0)], poses[fi], k / 10)
                    g2, _, _, _ = frame_geometry(pup, ps, tip_dist + 2)
                    pts.append(g2["tip"])
                pb.add_trail(o, pts[-6:], WHITE, PALE)
        if ch == "pip":
            if i in (1, 2, 3, 4, 5):
                for pr in prims:
                    if str(pr[-1]).startswith("x_"):
                        if pr[0] == "cap":
                            a, b = fx(pr[1]), fx(pr[2])
                            line_px(o, a, b, STRING if pr[-1] == "x_string" else (150, 105, 62))
                        else:
                            tri_px(o, [fx(q) for q in pr[1]], (225, 230, 240))
            elif i in (6, 7, 8):
                line_px(o, (hx - 2.5, hy - 10), (hx - 2.5, hy + 10), STRING)
                if i == 6:
                    arrow_px(o, hx + 8, hy)
                    speed(o, hy - 1, hy + 2, hx + 4, 8, n=2, seed=i)
                elif i == 7:
                    arrow_px(o, hx + 28, hy)
                    speed(o, hy - 2, hy + 3, hx + 24, 14, n=3, seed=i)
                else:
                    arrow_px(o, min(hx + 46, 58), hy)
    for o in frames:
        a = o[..., 3] > 0
        p = np.pad(a, 1)
        nb = sum(p[1 + dy:1 + dy + 64, 1 + dx:1 + dx + 64].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        o[a & (nb == 0), 3] = 0
    return frames
