#!/usr/bin/env python3
"""rig_space.py - the 3D choreography: what the body does in depth, laid over the flat keys of rig_moves / rig_style.

The flat keys say where the hands and feet go on the screen.  This says how the figure is turned in space while they do it
(see rig3d.py for the channels).  Signs: + toward the camera side, - across the body / away from the camera.

A move is a table  channel -> (windup, strike, follow-through)  in degrees (steps in pixels); the move starts and ends at 0.
The windup, strike and follow-through land at shares of the move's own length (the strike where its blow or spell lands).
"""
from __future__ import annotations

import math

STEP = 0.04


def grid(t):
    return round(t / STEP) * STEP


# --------------------------------------------------------------------------------------------------------- who fights how
FAMILY = {"ilsa": "rapier", "leif": "shield_sword", "darius": "shield_sword", "kaida": "corsair", "varek": "spellblade",
          "corin": "longsword", "halden": "pole", "ragnar": "great_axe", "idris": "staff", "brisa": "spear_shield",
          "soraya": "caster", "tamsin": "caster", "wilhelmina": "caster", "nerys": "knives", "tobias": "rogue",
          "pip": "archer", "maren": "archer", "ysolde": "archer"}

# how big each character does it (1.0 = the table)
SCALE = {"ilsa": 1.1, "leif": 1.0, "darius": 1.05, "kaida": 1.15, "varek": 1.0, "corin": 1.0, "halden": 0.9, "ragnar": 1.2, "idris": 1.05,
         "brisa": 1.0, "soraya": 0.9, "tamsin": 0.8, "wilhelmina": 0.85, "nerys": 1.25, "tobias": 1.2, "pip": 1.0, "maren": 0.9, "ysolde": 0.8}

MOVES = {
    # a lunge: the chest coils away, the blade comes from outside the near shoulder and is driven across at the mark
    "rapier": dict(
        normal=dict(yaw=(12, -12, -3), twist=(22, -26, -8), azf=(-40, -60, -20), fzf=(-3, -6, 0), fzn=(2, 4, 0)),
        crit=dict(twist=(30, -34, -10), azf=(-50, -72, -25), dz=(4, 8, 0)),
        dodge=dict(yaw=(-8, 18, 0), twist=(-16, -28, -8), azn=(-24, -40, -10), azw=(-24, -40, -10), azf=(46, 64, 16), dz=(6, 14, 4), bank=(-6, 14, 0))),
    # a cut behind the shield, which turns face-on to the enemy, then comes back to the chest
    "shield_sword": dict(
        normal=dict(yaw=(10, -16, -5), twist=(24, -32, -10), azf=(20, 30, 10), sha=(-35, -8, -20), she=(18, 4, 8)),
        crit=dict(twist=(30, -36, -10), azf=(30, 50, 10), sha=(-50, -66, -20), she=(24, -8, 10), dz=(4, 8, 0)),
        dodge=dict(yaw=(-12, 44, 8), twist=(-30, -48, -12), azn=(-16, -30, -8), azw=(-16, -30, -8), azf=(30, 50, 10), sha=(-50, -80, -30), she=(30, 44, 10), dz=(16, 34, 12), bank=(-12, -24, 0), fzn=(6, 12, 0), fzf=(-4, -9, 0))),
    "corsair": dict(
        normal=dict(twist=(24, -30, -10), azf=(-38, -60, -22), dz=(0, 6, 0), bank=(4, -8, 0)),
        crit=dict(twist=(30, -38, -12), azf=(-44, -70, -26), bank=(6, -14, 4)),
        dodge=dict(twist=(-18, -30, -8), azn=(-24, -46, -12), azw=(-24, -46, -12), azf=(40, 60, 16), dz=(6, 14, 4), bank=(-4, 12, 0))),
    "spellblade": dict(
        normal=dict(yaw=(8, -12, -2), twist=(20, -26, -8), azf=(-30, -54, -24)),
        crit=dict(twist=(24, -30, -10), azf=(-50, -80, -30), dz=(6, 10, 0)),
        dodge=dict(twist=(-18, -26, -8), azn=(-22, -36, -10), azw=(-22, -36, -10), azf=(36, 56, 12), dz=(6, 14, 4), bank=(-4, 10, 0))),
    "longsword": dict(
        normal=dict(yaw=(10, -14, -4), twist=(22, -30, -10), azf=(-30, -50, -16), fzf=(-3, -5, 0)),
        crit=dict(twist=(28, -34, -12), azf=(-40, -62, -20)),
        dodge=dict(yaw=(-12, 40, 8), twist=(-26, -44, -10), azn=(-20, -34, -8), azw=(-20, -34, -8), azf=(30, 50, 12), dz=(14, 32, 10), bank=(-10, -22, 0), fzn=(6, 12, 0), fzf=(-4, -9, 0))),
    # two hands on a long weapon: both hands go where the weapon's swing plane goes
    "pole": dict(
        normal=dict(yaw=(12, -14, -4), twist=(20, -26, -8), fzf=(-3, -5, 0)),
        crit=dict(twist=(30, -40, -12)),
        dodge=dict(yaw=(-10, 38, 6), twist=(-24, -42, -10), azn=(-16, -26, -8), azw=(-16, -26, -8), dz=(14, 30, 10), bank=(-10, -20, 0), fzn=(6, 12, 0), fzf=(-4, -9, 0))),
    "great_axe": dict(
        normal=dict(yaw=(16, -20, -6), twist=(32, -44, -14), fzf=(-3, -6, 0)),
        crit=dict(twist=(40, -52, -16), bank=(8, -10, 0), fzf=(-4, -7, 0)),
        dodge=dict(yaw=(-14, 44, 8), twist=(-28, -50, -12), azn=(-20, -34, -10), azw=(-20, -34, -10), dz=(16, 36, 12), bank=(-12, -26, 0), fzn=(6, 12, 0), fzf=(-5, -10, 0))),
    "staff": dict(
        normal=dict(yaw=(10, -14, -4), twist=(26, -34, -12)),
        crit=dict(twist=(32, -40, -12)),
        dodge=dict(twist=(-16, -26, -8), azn=(-20, -32, -8), azw=(-20, -32, -8), dz=(6, 14, 4))),
    # a couched spear driven from behind the shield, which turns edge-on as the arm goes out
    "spear_shield": dict(
        normal=dict(yaw=(14, -12, -4), twist=(22, -24, -8), azf=(14, 26, 8), sha=(-30, -50, -20), she=(16, 6, 6)),
        crit=dict(twist=(30, -34, -10), azf=(22, 40, 12), sha=(-50, -70, -30), she=(24, 0, 8)),
        dodge=dict(yaw=(-12, 40, 8), twist=(-26, -44, -10), sha=(-50, -70, -30), she=(30, 42, 10), azf=(24, 40, 10), dz=(14, 32, 10), bank=(-10, -22, 0), fzn=(6, 12, 0), fzf=(-4, -9, 0))),
    "caster": dict(
        normal=dict(yaw=(8, -10, -2), twist=(14, -18, -6), azf=(-36, -52, -16)),
        crit=dict(twist=(22, -26, -8), azf=(-50, -70, -24), bank=(6, -8, 0)),
        dodge=dict(yaw=(-10, 18, 0), twist=(-12, -20, -6), azn=(-16, -28, -8), azw=(-16, -28, -8), azf=(26, 44, 12), dz=(8, 16, 6), bank=(0, 10, 0))),
    "knives": dict(
        normal=dict(yaw=(12, -16, -4), twist=(30, -36, -12), azf=(-44, -64, -22), dz=(0, 6, 0)),
        crit=dict(twist=(36, -42, -14), azf=(-52, -76, -28), bank=(10, -16, 6)),
        dodge=dict(twist=(-20, -32, -10), azn=(-28, -46, -12), azw=(-28, -46, -12), azf=(44, 66, 18), dz=(6, 16, 6))),
    "rogue": dict(
        normal=dict(twist=(26, -34, -12), azf=(-36, -56, -20), dz=(4, 10, 2), bank=(-6, 8, 0)),
        crit=dict(twist=(30, -38, -12), azf=(-44, -66, -24), bank=(8, -14, 0)),
        dodge=dict(twist=(-20, -30, -8), azn=(-26, -40, -10), azw=(-26, -40, -10), azf=(40, 58, 14), dz=(8, 16, 4))),
    # the archer stands side-on, the bow arm points at the mark and the drawing hand comes back along the arrow
    "archer": dict(
        normal=dict(yaw=(8, -6, -2), twist=(14, -16, -6), azf=(-12, -20, -8)),
        crit=dict(twist=(18, -22, -8), azf=(-20, -32, -10), bank=(6, -10, 0)),
        dodge=dict(yaw=(-8, 14, 0), twist=(-14, -22, -6), azn=(-18, -30, -8), azw=(-18, -30, -8), azf=(28, 46, 12), dz=(8, 14, 6))),
}

# swing planes: (windup, strike, follow-through) of  tilt = the plane tipped about the forward axis (0 a chop in the screen plane,
# 90 a flat sweep; + from outside the near shoulder high to across the body low) and  aim = the plane turned about the vertical axis
# (+ toward the camera, - across toward the far side).  The blade, both hands and the slash trails come from this path.
PLANES = {
    "rapier":       dict(normal=dict(tilt=(10, 4, 0), aim=(34, -14, -6)), crit=dict(tilt=(55, 30, 10), aim=(26, -16, -4))),
    "shield_sword": dict(normal=dict(tilt=(48, 58, 24), aim=(20, -8, 0)), crit=dict(tilt=(40, 52, 20), aim=(28, -12, 0))),
    "corsair":      dict(normal=dict(tilt=(-55, -42, 34), aim=(22, -8, -12)), crit=dict(tilt=(-60, -34, 40), aim=(26, -10, -14))),
    "spellblade":   dict(normal=dict(tilt=(38, 48, 12), aim=(18, -10, 0)), crit=dict(tilt=(30, 44, 10), aim=(22, -12, 0))),
    "longsword":    dict(normal=dict(tilt=(-40, -34, 38), aim=(20, -8, -4)), crit=dict(tilt=(-45, 40, 20), aim=(24, -10, -4))),
    "pole":         dict(normal=dict(tilt=(22, 32, 10), aim=(16, -8, 0)), crit=dict(tilt=(30, 50, 18), aim=(20, -10, -4))),
    "great_axe":    dict(normal=dict(tilt=(58, 80, 44), aim=(34, -16, -8)), crit=dict(tilt=(62, 86, 50), aim=(40, -18, -8))),
    "staff":        dict(normal=dict(tilt=(-28, 34, 4), aim=(22, -10, -2)), crit=dict(tilt=(-34, 44, 6), aim=(26, -12, -2))),
    "spear_shield": dict(normal=dict(tilt=(8, 2, 0), aim=(24, -10, -4)), crit=dict(tilt=(14, 4, 0), aim=(32, -14, -4))),
    "caster":       dict(normal=dict(tilt=(30, 10, 0), aim=(26, -8, 0)), crit=dict(tilt=(42, 18, 0), aim=(32, -10, 0))),
    "knives":       dict(normal=dict(tilt=(62, 44, 30), aim=(26, -10, 0)), crit=dict(tilt=(66, 48, 34), aim=(30, -12, 0))),
    "rogue":        dict(normal=dict(tilt=(34, 22, 6), aim=(18, -12, -6)), crit=dict(tilt=(40, 30, 10), aim=(24, -14, -6))),
    "archer":       dict(normal=dict(tilt=(0, 0, 0), aim=(16, -6, -2)), crit=dict(tilt=(0, 0, 0), aim=(20, -8, -2))),
}

IDLE = dict(yaw=(2, -2, 2), twist=(3, -2, 3), azn=(4, -3, 3), azw=(4, -3, 3), azf=(-3, 3, -3))
IDLE_SHIELD = dict(IDLE, sha=(4, -4, 4), she=(2, -2, 2))
HURT = dict(yaw=(-16, -22, -6), twist=(-22, -26, -8), azn=(30, 40, 12), azw=(30, 40, 12), azf=(-30, -50, -14), dz=(4, 8, 2), bank=(-6, -8, 0))
HURT_SHIELD = dict(HURT, sha=(40, 30, 10), she=(20, 10, 6))
SHIELDED = ("leif", "darius", "brisa")
ANCHORS = {"idle": (0.25, 0.5, 0.75), "hurt": (0.14, 0.3, 0.6)}

# deaths: absolute shares of the fall -> value, per style (arms fling out in depth, the body turns as it drops and lands turned a little)
DEATH = {
    "back":    dict(yaw=[(0, 0), (.15, -14), (.5, 24), (1, 28)], twist=[(0, 0), (.2, -30), (.6, 20), (1, 10)], azn=[(0, 0), (.15, 50), (.5, 80), (1, 60)],
                    azf=[(0, 0), (.15, -50), (.5, -80), (1, -60)], azw=[(0, 0), (.15, 50), (.5, 80), (1, 60)], dz=[(0, 0), (.4, 6), (1, 8)]),
    "launch":  dict(yaw=[(0, 0), (.2, 30), (.5, 60), (.8, 20), (1, -16)], twist=[(0, 0), (.2, -40), (.5, 40), (1, 0)], bank=[(0, 0), (.25, 12), (.55, 20), (.85, 6), (1, 0)],
                    azn=[(0, 0), (.2, 60), (.6, 90), (1, 50)], azf=[(0, 0), (.2, -60), (.6, -90), (1, -50)], azw=[(0, 0), (.2, 60), (.6, 90), (1, 50)], dz=[(0, 0), (.5, 12), (1, 14)]),
    "spin":    dict(yaw=[(0, 0), (.15, -30), (.35, 60), (.55, -24), (1, 30)], twist=[(0, 0), (.2, 40), (.5, -40), (1, 12)], azn=[(0, 0), (.2, 70), (.5, -30), (1, 50)],
                    azf=[(0, 0), (.2, -70), (.5, 40), (1, -50)], azw=[(0, 0), (.2, 70), (.5, -30), (1, 50)], dz=[(0, 0), (.5, 8), (1, 10)]),
    "forward": dict(yaw=[(0, 0), (.2, -10), (.6, -26), (1, -30)], twist=[(0, 0), (.2, -20), (.6, -30), (1, -16)], azn=[(0, 0), (.3, 40), (.8, 70), (1, 50)],
                    azf=[(0, 0), (.3, -40), (.8, -70), (1, -50)], azw=[(0, 0), (.3, 40), (.8, 70), (1, 50)], dz=[(0, 0), (.7, -6), (1, -8)]),
    "kneel":   dict(yaw=[(0, 0), (.3, -8), (.7, 12), (1, 24)], twist=[(0, 0), (.3, -16), (.7, 20), (1, 8)], azn=[(0, 0), (.3, 30), (.8, 60), (1, 50)],
                    azf=[(0, 0), (.3, -30), (.8, -60), (1, -50)], azw=[(0, 0), (.3, 30), (.8, 60), (1, 50)], dz=[(0, 0), (.8, 8), (1, 10)]),
}


def anchors(anim, name):
    if name in ANCHORS:
        return ANCHORS[name]
    T = anim["keys"][-1]["t"]
    t = [s[0] for s in anim.get("fx", []) if s[2][0] in ("cres", "fxhit", "fxcrit", "bolt", "streak", "loose", "pillar", "thorns", "ring")]
    s = min(0.8, max(0.3, (min(t) / T) if t else 0.5))
    return (max(0.08, s * 0.5), s, min(0.95, s + (1 - s) * 0.45))


def overlay(key, name, anim, style=None):
    """The 3D window for one animation of one character, or None."""
    T = grid(anim["keys"][-1]["t"])
    if T < 3 * STEP:
        return None
    if name == "death":
        table = DEATH[style or "back"]
        cap = lambda ch, v: max(-12.0, min(12.0, v)) if ch in ("azn", "azw") else v          # the weapon arm stays near the body: a sword flung along the floor is cut in pieces
        space = {ch: [(s_, cap(ch, v)) for s_, v in pts] for ch, pts in table.items()}
        return dict(t0=0.0, t1=T, space=space, tag="space")
    shielded = key in SHIELDED
    if name == "idle":
        table = IDLE_SHIELD if shielded else IDLE
    elif name == "hurt":
        table = HURT_SHIELD if shielded else HURT
    else:
        table = MOVES[FAMILY[key]].get(name)
        if table is None:
            return None
    w, s, f = anchors(anim, name)
    k = SCALE.get(key, 1.0) if name in ("normal", "crit", "dodge") else 1.0
    space = {}
    for ch, (vw, vs, vf) in table.items():
        space[ch] = [(0, 0), (w, vw * k), (s, vs * k), (f, vf * k), (1, 0)]
    out = dict(t0=0.0, t1=T, space=space, tag="space")
    plane = PLANES.get(FAMILY[key], {}).get(name) if name in ("normal", "crit") else None
    if plane:
        out["plane"] = {ch: [(0, 0), (w, a), (s, b), (f, c), (1, 0)] for ch, (a, b, c) in plane.items()}
    return out
