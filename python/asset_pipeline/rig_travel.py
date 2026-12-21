#!/usr/bin/env python3
"""rig_travel.py - how a body gets across the gap: the path it takes and the way it moves along it.

A `travel` overlay says  D (px to the enemy, negative = away), when the blow lands (t_hit), when the body starts home (t_back) and how long
that takes (R).  Two styles are chosen separately, one for the way out (`appr`) and one for the way home (`ret`):
    run     alternating strides, leaning in
    march   short heavy strides, upright, the body bobbing
    leap    one long arc, legs tucked (a pounce; backward it is a pair of hops)
    slide   a low skate with the legs spread and the body pitched forward
    flip    a somersault (forward out, backward home)
    skid    sliding backward, braced
`through` (px) lets the body carry on past the enemy after the blow (the blow lands as it passes) before it turns for home.
"""
from __future__ import annotations

import math


def sm(s):
    s = max(0.0, min(1.0, s))
    return s * s * (3 - 2 * s)


def finish(tr):
    """Fill in what follows from the rest: where the outward run ends."""
    D, X, th = tr["D"], tr.get("through", 0.0), tr["t_hit"]
    if X:
        target = D / (D + X)                       # the share of the run done at the blow
        lo, hi = th, th * 12.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if sm(th / mid) > target:
                lo = mid
            else:
                hi = mid
        tr["t_stop"] = min(tr["t_back"] - 0.04, (lo + hi) / 2)
    else:
        tr["t_stop"] = th
    return tr


def path(tr, t):
    """(x in px, speed in px per second) of the body along its path at time t."""
    P = tr["D"] + tr.get("through", 0.0)
    ts, tb, R = tr["t_stop"], tr["t_back"], tr["R"]

    def x(t):
        if t <= ts:
            return P * sm(t / ts)
        if t >= tb:
            return P * (1.0 - sm((t - tb) / R))
        return P
    return x(t), (x(t + 0.02) - x(t - 0.02)) / 0.04


def apply(tr, key, st):
    """Lay the movement over one resolved key.  `st` carries the distance run so far (for the stride)."""
    t = key["t"]
    x, v = path(tr, t)
    out_ = t <= tr["t_stop"]
    back = t >= tr["t_back"]
    mode = tr.get("appr", "run") if out_ else (tr.get("ret", "run") if back else None)
    hx, hy = key["hip"]
    L = tr.get("lunge", 0.0)                       # a heavy body stops short and drives the last L px with hips and the front leg
    if L:
        th, tb = tr["t_hit"], tr["t_back"]
        lx = L * (sm((t - (th - 0.12)) / 0.12) if t < tb else 1.0 - sm((t - tb) / 0.16))
        hx += lx
        key["fn"] = (key["fn"][0] + lx * 1.4, key["fn"][1])
        key["lean"] = key.get("lean", 0.0) + 10.0 * lx / L
    key["hip"] = (hx + x, hy)
    key["fn"] = (key["fn"][0] + x, key["fn"][1])
    key["ff"] = (key["ff"][0] + x, key["ff"][1])
    if tr.get("ghost") and abs(v) > 170:
        key["ghost"] = 1.0
    if mode is None:
        return
    s = (t / tr["t_stop"]) if out_ else ((t - tr["t_back"]) / tr["R"])
    s = max(0.0, min(1.0, s))
    w = min(1.0, abs(v) / 80.0)
    P = abs(tr["D"] + tr.get("through", 0.0))
    fwd = v >= 0
    if mode in ("run", "march"):
        heavy = mode == "march"
        stride, lift, lean, bob = (4.5, 3.5, 3.0, 2.4) if heavy else (tr.get("stride", 7.0), tr.get("lift", 5.5), tr.get("lean", 9.0), 1.2)
        st["trav"] = st.get("trav", 0.0) + abs(v) * 0.04
        ph = 2 * math.pi * st["trav"] / (2 * (22.0 if heavy else 26.0))
        sw = stride * w * math.sin(ph)
        key["hip"] = (key["hip"][0], key["hip"][1] + bob * w * abs(math.sin(ph)))
        key["fn"] = (key["fn"][0] + sw, key["fn"][1] + lift * w * max(0.0, math.cos(ph)))
        key["ff"] = (key["ff"][0] - sw, key["ff"][1] + lift * w * max(0.0, -math.cos(ph)))
        key["lean"] += lean * w * (1.0 if fwd else 0.3)
    elif mode == "leap":
        pieces = 1 if (out_ or tr["D"] < 0) else 2
        arch = abs(math.sin(math.pi * s * pieces)) ** 0.9 * (1.0 if (out_ or pieces == 1) else 0.6)
        h = tr.get("height", 0.28 * P)
        tuck = tr.get("tuck", 0.12 * P)
        key["hip"] = (key["hip"][0], key["hip"][1] + h * arch)
        key["fn"] = (key["fn"][0], key["fn"][1] + tuck * arch)
        key["ff"] = (key["ff"][0], key["ff"][1] + tuck * 0.8 * arch)
        key["lean"] += tr.get("lean", 9.0) * arch * (1.0 if (s > 0.4 or tr["D"] < 0) else 0.3)
    elif mode == "slide":
        key["lean"] += 34.0 * w
        key["hip"] = (key["hip"][0], key["hip"][1] - 9.0 * w)
        key["fn"] = (key["fn"][0] + 12.0 * w, key["fn"][1])
        key["ff"] = (key["ff"][0] - 8.0 * w, key["ff"][1])
    elif mode == "skid":
        key["lean"] -= 12.0 * w
        key["hip"] = (key["hip"][0], key["hip"][1] - 6.0 * w)
        key["fn"] = (key["fn"][0] - 9.0 * w, key["fn"][1])
        key["ff"] = (key["ff"][0] + 6.0 * w, key["ff"][1])
    elif mode == "flip":
        sign = 1.0 if out_ else -1.0
        key["roll"] = key.get("roll", 0.0) + sign * 360.0 * sm(s)
        key["attach"] = min(1.0, s * 7, (1 - s) * 7)
        a = math.sin(math.pi * s)
        key["hip"] = (key["hip"][0], key["hip"][1] + 10.0 * a)
        key["fn"] = (key["fn"][0], key["fn"][1] + 8.0 * a)
        key["ff"] = (key["ff"][0], key["ff"][1] + 8.0 * a)
    if mode != "run" and mode != "march" or w > 0.05:
        key["run"] = True
