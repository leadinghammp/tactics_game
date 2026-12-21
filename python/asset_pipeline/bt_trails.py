#!/usr/bin/env python3
"""bt_trails.py - how a blow reads across frames, applied on top of the authored choreography (version 8).

Swords, axes and other edged or blunt weapons: the widest crescent of a row becomes ONE solid slash, nothing trails the frame
before it, the frame after it keeps only a thin broken arc, and the one after that (unless a new stroke starts there) three
short dashes.  In a critical row the frame before the slash shows a glint on the blade.  Bows: the frame that looses shows
a stretched arrow, the next one a dotted trail.
"""
from bt_core import mix
import bt_cast

CRESCENT = {"cres": 4, "cres_at": 6}            # where each effect keeps its width
NO_SLASH = ("bow", "staff", "knotstaff", "crossstaff")       # casters and archers have no cutting stroke
LEAST = 4.0                                     # a narrower crescent is a flourish, not the blow
GROW = 1.25                                     # the solid slash is a little wider than the authored crescent


def _widest(pose):
    found = [e for e in pose["fx"] if e[0] in CRESCENT]
    return max(found, key=lambda e: e[CRESCENT[e[0]]]) if found else None


def _without(pose, kinds=("cres", "cres_at")):
    return [e for e in pose["fx"] if e[0] not in kinds]


def slash(row, glint=False):
    best = None
    for i, p in enumerate(row):
        e = _widest(p)
        if e and e[CRESCENT[e[0]]] >= LEAST and (best is None or e[CRESCENT[e[0]]] > best[1][CRESCENT[best[1][0]]]):
            best = (i, e)
    if not best:
        return
    i, e = best
    solid = list(e)
    solid[0] = "slash" if e[0] == "cres" else "slash_at"
    solid[CRESCENT[e[0]]] = e[CRESCENT[e[0]]] * GROW
    row[i] = mix(row[i], fx=[tuple(solid)] + _without(row[i]))
    if i - 1 > 0:
        # inside a spin or flurry (a stroke two frames back as well) the frame before keeps its own, or the trail would blink
        flurry = i - 2 > 0 and _widest(row[i - 2]) is not None
        quiet = list(row[i - 1]["fx"]) if flurry else _without(row[i - 1])
        if glint and not flurry:                                       # a critical blow announces itself: the blade catches the light
            quiet = quiet + [("star", 0, 0, 3)]
        row[i - 1] = mix(row[i - 1], fx=quiet)
    if i + 1 < len(row) - 1:
        broken = list(e)
        broken[0] = "arc" if e[0] == "cres" else "arc_at"
        row[i + 1] = mix(row[i + 1], fx=[tuple(broken)] + _without(row[i + 1]))
        if i + 2 < len(row) - 1 and not _widest(row[i + 2]):
            last = list(e)
            last[0] = "fade" if e[0] == "cres" else "fade_at"
            row[i + 2] = mix(row[i + 2], fx=[tuple(last)] + list(row[i + 2]["fx"]))


def loose(row):
    for i in range(1, len(row)):
        p, before = row[i], row[i - 1]
        released = before["arrow"] and (before["draw"] or 0) >= 0.7 and not p["arrow"] and (p["draw"] or 0) == 0
        flying = [e for e in p["fx"] if e[0] == "arrow"]
        if not released or not flying:
            continue
        row[i] = mix(p, fx=[("loose",) + tuple(e[1:]) if e[0] == "arrow" else e for e in p["fx"]])
        if i + 1 < len(row) - 1:
            q = row[i + 1]
            row[i + 1] = mix(q, fx=[("trail",) + tuple(e[1:]) if e[0] == "arrow" else e for e in q["fx"]])


def apply(who, name, row):
    weapon = bt_cast.BY_KEY[who].get("weapon")
    if weapon == "bow":
        loose(row)
    elif weapon and weapon not in NO_SLASH:
        slash(row, glint=name == "crit")
