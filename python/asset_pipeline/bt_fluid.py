#!/usr/bin/env python3
"""bt_fluid.py - turn the key poses of an attack or dodge into evenly timed frames that move without stops and starts.

The choreography (bt_moves) is a list of key poses.  Played one per frame with uneven durations it stutters: some steps move
a few pixels and others fifty, and some frames are held several times longer than their neighbours.  Here every frame lasts
FRAME_MS; a key gets as many frames to the next one as its movement needs; and every angle, reach and position follows a
monotone cubic curve through the keys, so speed changes smoothly and never overshoots.  The blow itself stays one frame fast,
and is followed by a short hold.
"""
from __future__ import annotations

import math

import bt_core as core
from bt_core import mix

FRAME_MS = 40
PIXELS = 9.0            # how far the fastest joint travels per frame outside the blow
MOST = 4                # frames between two keys at most
HOLD = 3                # frames on the blow before moving on
STILL = 4.0             # keys closer than this (and with no effect) are one pose: the pause between them goes
BLOWS = ("cres", "cres_at", "slash", "slash_at", "fxhit", "fxcrit", "streak", "loose", "bolt", "pillar", "thorns", "shards", "knife")
SHORTEST = {"normal": 19, "crit": 28, "dodge": 10}       # a row is never rushed below this many frames
# an in-between whose outline came out ragged: (character, row, frame) -> degrees of extra lean
NUDGE = {("tobias", "crit", 11): -2}
FLYING = ("bolt", "arrow", "knife", "loose", "trail", "orb")      # their numbers change smoothly between keys
LIMBS = ("an", "af", "ln", "lf")


def _points(body, p):
    J = core.solve(body, p)
    pts = [J["pelvis"], J["neck"]] + [J[k][i] for k in LIMBS for i in (1, 2)]
    return J, pts


def travel(body, a, b):
    return max(math.dist(p, q) for p, q in zip(_points(body, a)[1], _points(body, b)[1]))


def _blow(p):
    return any(e[0] in BLOWS for e in p["fx"])


def plan(body, keys, least=0):
    """-> (keys kept, frames from each to the next)."""
    kept = [keys[0]]
    struck = False
    for i, p in enumerate(keys[1:], 1):
        struck = struck or _blow(p)
        if not struck and i < len(keys) - 1 and not p["fx"] and travel(body, kept[-1], p) < STILL:
            continue
        kept.append(p)
    steps = []
    for i in range(len(kept) - 1):
        a, b = kept[i], kept[i + 1]
        n = max(1, min(MOST, math.ceil(travel(body, a, b) / PIXELS - 0.15)))
        if a["fx"] and b["fx"] and not _blow(a):
            n = max(n, 2)                                 # a charge or a gathering spell needs time to be seen
        if _blow(b) and not _blow(a):
            n = 1                                         # the blow lands in one frame
        elif _blow(a) and (i == 0 or not _blow(kept[i - 1])):
            n = max(n, HOLD)                              # and rests there a moment
        steps.append(n)
    # a short, still choreography gets its extra time where it moves most, never on the blow itself
    order = sorted((i for i in range(len(steps)) if not (_blow(kept[i + 1]) and not _blow(kept[i]))),
                   key=lambda i: -travel(body, kept[i], kept[i + 1]))
    k = 0
    while order and sum(steps) + 1 < least and k < 4 * len(order):
        steps[order[k % len(order)]] += 1
        k += 1
    return kept, steps


def _tangents(times, values):
    """Monotone cubic (Fritsch-Carlson) slopes: zero where the movement turns back, so nothing overshoots."""
    h = [times[i + 1] - times[i] for i in range(len(times) - 1)]
    d = [(values[i + 1] - values[i]) / h[i] for i in range(len(h))]
    m = [0.0] * len(values)
    for i in range(1, len(values) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    return m


def _curve(times, values):
    m = _tangents(times, values)

    def at(t):
        i = 0
        while i < len(times) - 2 and t >= times[i + 1]:
            i += 1
        h = times[i + 1] - times[i]
        s = (t - times[i]) / h
        s2, s3 = s * s, s * s * s
        return ((2 * s3 - 3 * s2 + 1) * values[i] + (s3 - 2 * s2 + s) * h * m[i]
                + (-2 * s3 + 3 * s2) * values[i + 1] + (s3 - s2) * h * m[i + 1])
    return at


def _unwrap(angles):
    out = [angles[0]]
    for a in angles[1:]:
        out.append(out[-1] + (a - out[-1] + 180.0) % 360.0 - 180.0)
    return out


def _channels(keys, times):
    """One curve per number in a pose.  A value that a key leaves open (None, or a limb posed joint by joint) is not curved."""
    curves = {}
    for k in ("torso", "head"):
        curves[k] = _curve(times, [float(p[k]) for p in keys])
    for j, k in enumerate(("sx", "sy")):
        curves[k] = _curve(times, [float(p["shift"][j]) for p in keys])
    for k in LIMBS:
        if all(p[k][0] != "fk" for p in keys):
            curves[k] = (_curve(times, _unwrap([float(p[k][0]) for p in keys])), _curve(times, [float(p[k][1]) for p in keys]))
    for k in ("w", "oa", "draw"):
        if all(p.get(k) is not None for p in keys):
            vals = [float(p[k]) for p in keys]
            curves[k] = _curve(times, vals if k == "draw" else _unwrap(vals))
    return curves


PASSING = ("cres", "cres_at", "slash", "slash_at", "arc", "arc_at", "fade", "fade_at", "dust", "speed", "streak")


def _flying(a, b, t, j):
    """The effects of the j-th frame after key a.  Projectiles and spells go on; a swing's trail lasts one frame past its key
    and a spark scatters once and is gone, so nothing hangs frozen in the air while the body moves."""
    later = {e[0]: e for e in b["fx"]}
    out = []
    for e in a["fx"]:
        kind = e[0]
        if kind == "star" or (kind in PASSING and j > 1):
            continue
        if kind in ("fxhit", "fxcrit"):
            if j > 1 or e[3] != 0:
                continue
            e = (kind, e[1], e[2], 1)
        elif kind in FLYING and kind in later and len(later[kind]) == len(e):
            e = tuple(x + (y - x) * t if isinstance(x, (int, float)) and isinstance(y, (int, float)) else x for x, y in zip(e, later[kind]))
            if kind == "bolt":
                e = (e[0], e[1], e[2], int(round(e[3])), *e[4:])
        out.append(e)
    return out


def frames(body, keys, least=0):
    """The evenly timed poses of one row."""
    keys = [mix(p, lift=None) for p in keys]              # a foot lifted for one frame flickers: the curve moves it instead
    keys, steps = plan(body, keys, least)
    if len(keys) < 2:
        return keys
    times = [0]
    for n in steps:
        times.append(times[-1] + n)
    curves = _channels(keys, times)
    heights = [core.solve(body, p) for p in keys]
    air = [not p["plant"] or bool(p.get("hop")) for p in keys]
    rise = _curve(times, [J["pelvis"][1] - keys[i].get("bob", 0) for i, J in enumerate(heights)])
    out = []
    for i, n in enumerate(steps):
        a, b = keys[i], keys[i + 1]
        out.append(a)
        for j in range(1, n):
            t, s = times[i] + j, j / n
            p = mix(a, fx=_flying(a, b, s, j), bob=0, lag_head=0, lag_hand=0, lift=None, hop=False,
                    torso=curves["torso"](t), head=curves["head"](t), shift=(curves["sx"](t), curves["sy"](t)),
                    expr=(a if s < 0.5 else b)["expr"], plant=a["plant"] and b["plant"], wv=a["wv"] and b["wv"])
            for k in LIMBS:
                if k in curves:
                    p[k] = (curves[k][0](t), curves[k][1](t))
                elif a[k][0] == "fk" and b[k][0] == "fk":
                    p[k] = ("fk",) + tuple(a[k][m] + ((b[k][m] - a[k][m] + 180.0) % 360.0 - 180.0) * s for m in (1, 2))
                else:
                    p[k] = (a if s < 0.5 else b)[k]
            for k in ("w", "oa", "draw"):
                if k in curves:
                    p[k] = curves[k](t)
            if air[i] or air[i + 1]:                       # in the air the hips follow one arc from key to key
                J = heights[i]
                length = J["B"]["thigh"] + J["B"]["shin"]
                p["plant"] = False
                p["shift"] = (p["shift"][0], (rise(t) - core.GROUND + length * 0.93 + 2.0) / core.shape()["g"])
            out.append(p)
    out.append(keys[-1])
    return out


def row(key_moves, spec, name):
    """The frames of one row of one character (key_moves = bt_moves, name = normal / crit / dodge)."""
    keys = key_moves.M[spec["key"]][name]
    if name in ("normal", "crit"):                         # the hand-placed easing frames are what the curve now does itself
        keys = [keys[0]] + keys[1 + key_moves.LEAD:]
    out = frames(spec["body"], keys, SHORTEST[name])
    for (who, row_name, i), lean in NUDGE.items():
        if (who, row_name) == (spec["key"], name) and i < len(out):
            out[i] = mix(out[i], torso=out[i]["torso"] + lean)
    return out
