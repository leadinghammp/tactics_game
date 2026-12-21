#!/usr/bin/env python3
"""bt_footwork.py - planted feet do not slide.  Where both feet would travel between two standing frames, one of the two frames
becomes a step (one foot lifted, the other held where it was) or, for a longer move in a dodge, a low hop.  Attacks never get
a hop: the user does not want anyone bouncing before a blow, so a move too long for a step stays on the ground.

The first and last frame of a row are the ready stance and are never changed.
"""
from __future__ import annotations

import math

import bt_core as core
from bt_core import mix

SLIDE = 3.0          # both feet travelling more than this between standing frames is a slide
STEP_MAX = 6.5       # up to this much it can be a step; beyond it a hop
HOP = 3              # rows a hopping figure leaves the ground
TUCK = 0.86          # how much a lifted leg shortens


def k():
    return core.shape()["g"]


def standing(p):
    """A frame whose feet are meant to rest on the ground."""
    return (p["plant"] and not p.get("hop") and p["shift"][1] >= -1 and all(p[k][0] != "fk" and p[k][1] > 0.6 for k in ("ln", "lf")))


def feet(body, p):
    J = core.solve(body, p)
    return J, {k: J[k][2] for k in ("ln", "lf")}


def travel(body, a, b):
    """World x movement of each foot from frame a to frame b, a lifted foot left out."""
    fa, fb = feet(body, a)[1], feet(body, b)[1]
    return {k: fb[k][0] - fa[k][0] for k in ("ln", "lf") if k not in (a.get("lift"), b.get("lift"))}


def slides(body, a, b):
    if not (standing(a) and standing(b)):
        return False
    d = travel(body, a, b)
    return len(d) == 2 and min(abs(v) for v in d.values()) > SLIDE * k()


def locked(body, p, key, world_x):
    """The pose with leg `key` re-aimed so that its ankle stays at world_x, or None if the leg cannot reach."""
    J = core.solve(body, p)
    B = J["B"]
    length = B["thigh"] + B["shin"]
    hip, ankle = J[key][0], J[key][2]
    dx, dy = world_x - hip[0], ankle[1] - hip[1]
    reach = math.hypot(dx, dy) / length
    if not 0.62 < reach <= 1.0:
        return None
    return mix(p, **{key: (round(math.degrees(math.atan2(dy, dx)), 1), round(min(reach, 0.995), 3))})


def step(body, before, p):
    """Lift the foot that travels furthest and hold the other where it stood."""
    d = travel(body, before, p)
    mover = max(d, key=lambda k: abs(d[k]))
    keep = "lf" if mover == "ln" else "ln"
    held = locked(body, p, keep, feet(body, before)[1][keep][0])
    if held is None:
        return None
    angle, reach = held[mover]
    return mix(held, lift=mover, **{mover: (angle, round(reach * TUCK, 3))})


def hop(p):
    return mix(p, hop=True, shift=(p["shift"][0], p["shift"][1] - HOP))


def skate(body, a, b):
    """One foot sliding while the body stands still."""
    if not (standing(a) and standing(b)) or a.get("lift") or b.get("lift"):
        return False
    d = travel(body, a, b)
    moved = max(abs(v) for v in d.values())
    still = math.dist(core.solve(body, a)["pelvis"], core.solve(body, b)["pelvis"]) < 2
    return still and moved > SLIDE * k()


def pick_up(body, row):
    """The foot that moves while the body stays put leaves the ground."""
    for i in range(1, len(row) - 1):
        if skate(body, row[i - 1], row[i]):
            d = travel(body, row[i - 1], row[i])
            mover = max(d, key=lambda k: abs(d[k]))
            angle, reach = row[i][mover]
            row[i] = mix(row[i], lift=mover, **{mover: (angle, round(reach * TUCK, 3))})


def steady(row):
    """An off arm that jumps out and straight back between two near-alike frames takes the way between them."""
    for i in range(1, len(row) - 1):
        a, b, c = (row[j]["af"] for j in (i - 1, i, i + 1))
        if "fk" in (a[0], b[0], c[0]):
            continue
        turn = lambda x, y: (y - x + 180.0) % 360.0 - 180.0
        if abs(turn(a[0], b[0])) > 55 and abs(turn(b[0], c[0])) > 55 and abs(turn(a[0], c[0])) < 25:
            row[i] = mix(row[i], af=(round(a[0] + turn(a[0], c[0]) / 2.0, 1), round((a[1] + c[1]) / 2.0, 3)))


def apply(body, row, hops=False):
    """Make a row's travelling frames into steps, and with hops=True into hops (the list is changed in place)."""
    n = len(row)
    for i in range(1, n):
        if not slides(body, row[i - 1], row[i]):
            continue
        j = i if i < n - 1 else i - 1
        if j <= 0:
            continue
        d = travel(body, row[j - 1], row[j])
        small = d and max(abs(v) for v in d.values()) <= STEP_MAX * k()
        changed = step(body, row[j - 1], row[j]) if (small or not hops) and j == i else None       # an attack steps if it can
        if changed is not None:
            row[j] = changed
        elif hops:
            row[j] = hop(row[j])
        if hops and j + 1 < n and slides(body, row[j], row[j + 1]):
            row[j] = hop(row[j])
    pick_up(body, row)
    steady(row)
