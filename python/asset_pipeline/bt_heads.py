#!/usr/bin/env python3
"""bt_heads.py - head layers on a shared 18 x 22 head canvas: face, hair, beard, headgear. The faces, haircuts and beards
themselves live in bt_looks (one set per character)."""
from __future__ import annotations

import math

import bt_core as core
import bt_looks as looks

HW, HH = 18, 22
FACE_AT = (4, 5)             # canvas position of a face grid's top-left
NECK = (8.5, 15.0)           # canvas point that sits on the neck joint

GEAR = {
    "wimple": (2, 2, ["....aaaaaa....", "..aabbbbbbbb..", ".abbbbbbbbbbb.", "abbbbbbbbbbbbc", "abbbbbbcccccbc", "abbbbcc.....cc", "abbbc.........",
                      "abbbc.........", "abbbc.........", "abbbc.........", "abbc..........", "abbc..........", ".abbc.........", "..bbbbc.......",
                      "....cbbbbbc..."]),
    "band": (3, 5, ["....aaaa....", "..aabbbbbb..", ".bc......cc."]),
    "circlet": (4, 8, ["tttttttttt"]),
    "flower": (4, 6, ["tt........", "tt........"]),
}


def _place(grid, at):
    ox, oy = at
    return {(ox + x, oy + y): ch for y, row in enumerate(grid) for x, ch in enumerate(row) if ch not in ". "}


# head canvas rows and columns taken out to make a smaller head: skin and hair only, never an eye, brow or mouth
CUTS = {0: ((), ()), 1: ((6, 14), (7, 11)), 2: ((2, 4, 6, 14), (3, 7, 11)), 3: ((1, 2, 4, 6, 14), (2, 3, 7, 11, 15))}


def _cut():
    return CUTS[core.shape()["head"]]


def shrink(cells):
    rows, cols = _cut()
    if not rows and not cols:
        return cells
    return {(x - sum(c < x for c in cols), y - sum(r < y for r in rows)): v
            for (x, y), v in cells.items() if x not in cols and y not in rows}


def shrink_point(p):
    rows, cols = _cut()
    return (p[0] - sum(c < p[0] for c in cols), p[1] - sum(r < p[1] for r in rows))


def neck_point():
    return shrink_point(NECK)


def transform(cells, neck, angle):
    """Canvas cells -> world. Small leans only slide the head (crisp art); large ones rotate it (inverse mapping, 9 samples)."""
    nk = neck_point()
    if abs(angle) <= 30:
        ox = int(math.floor(neck[0] - nk[0] + 0.5)) + int(round(angle / 15.0))
        oy = int(math.floor(neck[1] - nk[1] + 0.5))
        return {(ox + x, oy + y): ch for (x, y), ch in cells.items()}
    cs, sn = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    cx, cy = neck[0], neck[1] - 0.5

    def fwd(x, y):
        dx, dy = x - nk[0], y - nk[1]
        return cx + dx * cs - dy * sn, cy + dx * sn + dy * cs
    pts = [fwd(x + 0.5, y + 0.5) for x, y in cells]
    if not pts:
        return {}
    out = {}
    for wy in range(int(min(p[1] for p in pts)) - 1, int(max(p[1] for p in pts)) + 2):
        for wx in range(int(min(p[0] for p in pts)) - 1, int(max(p[0] for p in pts)) + 2):
            votes = {}
            for sx in (0.2, 0.5, 0.8):
                for sy in (0.2, 0.5, 0.8):
                    dx, dy = wx + sx - cx, wy + sy - cy
                    gx = int(math.floor(dx * cs + dy * sn + nk[0]))
                    gy = int(math.floor(-dx * sn + dy * cs + nk[1]))
                    ch = cells.get((gx, gy))
                    votes[ch] = votes.get(ch, 0) + 1
            solid = {k: v for k, v in votes.items() if k is not None}
            if sum(solid.values()) >= 5:
                out[(wx, wy)] = max(solid.items(), key=lambda kv: kv[1])[0]
    return out


def face_cells(look, expr):
    """Skin cells plus feature letters (see bt_looks) for one character in one expression."""
    grid = looks.SHAPES[look["shape"]]
    ex, ey = look["at"]
    nx, ny = look["nose_at"]
    c = _place(grid, FACE_AT)

    def put(x, y, ch, grow=False):
        k = (FACE_AT[0] + x, FACE_AT[1] + y)
        if k in c or grow:
            c[k] = ch
    put(0, ey, "1"), put(0, ey + 1, "2")                                    # ear
    far = ex + look.get("far", 4)
    marks = [m for name in look["marks"] for m in looks.MARKS[name]]
    for dx, dy, ch in marks:
        put(ex + dx, ey + dy, ch)
    if look.get("glow"):
        for dx, dy in ((2, -1), (3, -1), (3, 2)):
            if c.get((FACE_AT[0] + ex + dx, FACE_AT[1] + ey + dy)) == "0":
                put(ex + dx, ey + dy, "9")
    brow = look["brow"]
    if expr in (None, "focus", "shout", "grit", "wide"):
        near_cells, far_cells = looks.EYES[look["eye"]]
        if expr == "wide":
            near_cells, far_cells = looks.EYES["wide"]
        for dx, dy, ch in near_cells:
            put(ex + dx, ey + dy, ch)
        for dx, dy, ch in far_cells:
            put(far + dx, ey + dy, ch)
    else:                                                                   # blink, closed, pain, wince: a lid line
        for x in (ex, ex + 1, far):
            put(x, ey + 1, "L")
        if expr in ("pain", "wince"):
            put(ex - 1, ey, "L"), put(ex + 2, ey, "L")
    if expr in ("grit", "shout") and brow not in ("bushy",):
        brow = "stern"
    near_b, far_b = looks.BROWS[brow]
    top = min(dy for _, dy, _ in looks.EYES["wide" if expr == "wide" else look["eye"]][0])
    lift = top
    for dx, dy, ch in near_b:
        put(ex + dx, ey + dy + lift, ch)
    for dx, dy, ch in far_b:
        put(far + dx, ey + dy + lift, ch)
    for dx, dy, ch in looks.NOSES[look["nose"]]:
        put(nx + dx, ny + dy, ch, grow=(nx + dx == 8 and ch == "0"))
    return c


def mouth_cells(look, expr):
    mx, my = look["mouth_at"]
    x, y = FACE_AT[0] + mx, FACE_AT[1] + my
    if expr in ("shout", "pain"):                                          # open: strokes backward and upward (see bt_looks)
        return {(x - 1, y): "M", (x, y): "M", (x, y - 1): "M"}
    if expr == "grit":
        return {(x - 1, y): "M", (x, y): "W", (x + 1, y): "M"}
    return {(x + dx, y + dy): ch for dx, dy, ch in looks.MOUTHS[look["mouth"]]}


def look_of(spec):
    key = spec.get("key")
    look = looks.FACES.get(key) or looks.FACES["leif"]
    if spec.get("skin") in ("brownskin", "deepskin"):
        look = dict(look, glow=True)
    return look, looks.HAIR.get(key) or looks.HAIR["idris"]


def head_layers(spec, expr, neck, angle):
    """World cells per layer, back to front."""
    look, cut = look_of(spec)
    out = {"face": face_cells(look, expr)}
    hx, hy, rows = cut["front"]
    out["hair"] = _place(rows, (hx, hy))
    if "back" in cut:
        bx, by, rows = cut["back"]
        out["back"] = _place(rows, (bx, by))
    if spec.get("beard"):
        bx, by, rows = looks.BEARDS[spec["beard"][0]]
        out["beard"] = _place(rows, (bx, by))
    out["mouth"] = mouth_cells(look, expr)
    if spec.get("headgear"):
        gx, gy, rows = GEAR[spec["headgear"][0]]
        out["headgear"] = _place(rows, (gx, gy))
    if spec.get("earring"):
        drops = ((1, 8), (1, 9)) if spec["earring"] is True else ((1, 8), (1, 9), (0, 9), (0, 10), (1, 11))
        out["earring"] = {(FACE_AT[0] + x, FACE_AT[1] + y): "t" for x, y in drops}
    small = {k: (v if k in ("face", "mouth") else shrink(v)) for k, v in out.items()}      # faces are drawn at final size
    # a clear window round the eyes, nose and mouth
    x0, y0 = FACE_AT
    edge = x0 + (7 if spec.get("key") in looks.OPEN_PROFILE else (4 if spec.get("key") in looks.VEILED else 6))
    window = {q for q in small["face"] if x0 + 2 <= q[0] <= edge and q[1] >= y0 + 3}
    for k in ("hair", "headgear"):
        if k in small:
            small[k] = {q: v for q, v in small[k].items() if q not in window}
    if _cut() != ((), ()):                    # trim points left ragged by the cut, except on cuts that are meant to bristle
        for k in (() if spec.get("key") in looks.BRISTLING else ("hair", "back", "headgear")):
            if k in small:
                px = small[k]
                near = set(px) | set(small["face"])
                small[k] = {(x, y): v for (x, y), v in px.items()
                            if sum((x + dx, y + dy) in near for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 2}
    return {k: transform(v, neck, angle) for k, v in small.items()}


def anchor(neck, angle, canvas_pt):
    """World position of a head-canvas point (for ribbons of hair)."""
    p = shrink_point(canvas_pt)
    nk = neck_point()
    cell = {(int(p[0]), int(p[1])): "a"}
    if abs(angle) <= 30:
        return next(iter(transform(cell, neck, angle)))
    cs, sn = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    dx, dy = p[0] - nk[0], p[1] - nk[1]
    return (neck[0] + dx * cs - dy * sn, neck[1] - 0.5 + dx * sn + dy * cs)
