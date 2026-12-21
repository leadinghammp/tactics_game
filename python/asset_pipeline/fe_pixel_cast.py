#!/usr/bin/env python3
"""fe_pixel_cast.py - 32 portraits from the hand-placed pixel parts in fe_pixel.py.

Every character is a combination of authored parts. Nothing is a lighting model or a procedural shape:
spans, tone zones, strand polylines, ASCII sprites and per-pixel lists, all in mug coordinates (96x80).
Half the cast is mirrored to face left, as speakers on the right of a dialogue box are in the references.

Usage: python fe_pixel_cast.py [out_dir] [name ...]
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_pixel as fx  # noqa: E402
from fe_pixel import Canvas, bres, stamp, SPR, W, H  # noqa: E402

FUR = [fx.hx(c) for c in ("#FAFAF4", "#E6E4DC", "#B9B8B0", "#8A8A88", "#5A5864")]


def full_palette(P):
    pal = fx.palette(P)
    pal["F"] = FUR
    return pal


def disc_rows(cx, cy, r):
    """Explicit disc as (y, xl, xr) rows - a helper for the round things (buns, curls, pauldrons)."""
    rows = []
    for y in range(int(cy - r), int(cy + r) + 1):
        dx = math.sqrt(max(0.0, r * r - (y - cy) ** 2))
        if dx > 0:
            rows.append((y, int(round(cx - dx)), int(round(cx + dx))))
    return rows


# ====================================================================================== FACES
def face_rows(kind):
    rows = []
    for y, xl, xr, near, far in fx.FACE_OVAL:
        dl = dr = 0
        if kind == "square":
            if 38 <= y <= 56:
                dl, dr = -1, 1
            if y >= 53:
                dl, dr = -2, 2
        elif kind == "narrow":
            if 24 <= y <= 56:
                dl, dr = 1, -1
            if y >= 50:
                dl, dr = 2, -2
        elif kind == "round":
            if 40 <= y <= 52:
                dl, dr = -1, 1
        rows.append((y, xl + dl, xr + dr, near, far))
    return rows


def draw_face(cv, kind):
    fx.draw_face(cv, face_rows(kind))


# ====================================================================================== HAIR
def hair_base(cv, hair_style):
    """The dome silhouette, drawn for every hair style that shows hair on the crown."""
    fx.draw_hair_back(cv)


def hair_extras_back(cv, style):
    """Extra silhouette behind the head for the long styles (drawn before the clothes so it sits behind)."""
    if style == "ponytail":
        tail = [(41, 33, 40), (42, 31, 40), (43, 29, 40), (44, 28, 39), (45, 27, 39), (46, 26, 38), (47, 25, 38), (48, 25, 37), (50, 24, 36), (52, 24, 35),
                (54, 24, 34), (56, 25, 34), (58, 25, 33), (60, 26, 33), (62, 27, 32), (64, 28, 31)]
        full = []
        for (y0, xl0, xr0), (y1, xl1, xr1) in zip(tail, tail[1:]):
            for y in range(y0, y1):
                t = (y - y0) / (y1 - y0)
                full.append((y, round(xl0 + (xl1 - xl0) * t), round(xr0 + (xr1 - xr0) * t)))
        cv.spans(full, "H", 1)
        for (y, xl, xr) in full:
            cv.put(xl, y, "H", 2)
            cv.put(xl + 1, y, "H", 1) if xr - xl > 3 else None
            cv.put(xr, y, "H", 3)
            cv.put(xr - 1, y, "H", 2) if xr - xl > 3 else None
        for (x, y) in [(31, 46), (30, 50), (30, 54), (30, 58), (31, 62), (35, 44), (34, 49), (33, 54), (33, 59)]:
            cv.put(x, y, "H", 4)
        for (x, y) in [(29, 47), (28, 51), (28, 55), (29, 59), (32, 46)]:
            cv.put(x, y, "H", 0)
    elif style == "high_ponytail":
        tail = [(6, 34, 44), (7, 30, 44), (8, 27, 43), (10, 24, 42), (13, 22, 40), (17, 21, 38), (22, 20, 36), (28, 20, 35), (34, 20, 34), (40, 21, 34), (46, 22, 34), (50, 24, 33)]
        full = []
        for (y0, xl0, xr0), (y1, xl1, xr1) in zip(tail, tail[1:]):
            for y in range(y0, y1):
                t = (y - y0) / (y1 - y0)
                full.append((y, round(xl0 + (xl1 - xl0) * t), round(xr0 + (xr1 - xr0) * t)))
        cv.spans(full, "H", 1)
        for (y, xl, xr) in full:
            cv.put(xl, y, "H", 2)
            cv.put(xr, y, "H", 3)
        for (x, y) in [(27, 12), (24, 17), (23, 23), (23, 29), (23, 35), (24, 41), (28, 9), (30, 20), (30, 30), (29, 40)]:
            cv.put(x, y, "H", 4)
        for (x, y) in [(25, 10), (22, 15), (21, 22), (21, 30), (22, 38), (31, 12)]:
            cv.put(x, y, "H", 0)
    elif style == "bun":
        cv.spans(disc_rows(39, 6, 7), "H", 1)
        for (x, y, t) in [(34, 3, 0), (35, 3, 0), (36, 2, 0), (34, 5, 1), (33, 7, 2), (36, 10, 3), (38, 11, 3), (41, 11, 3), (44, 9, 3), (45, 7, 3), (40, 4, 4), (38, 7, 4), (41, 7, 4)]:
            cv.put(x, y, "H", t)
    elif style == "curly":
        scallops = [(60, 6, 6), (50, 5, 6), (42, 8, 6), (36, 14, 6), (32, 22, 6), (31, 30, 6), (32, 38, 6), (35, 44, 5), (70, 9, 6), (74, 17, 6), (76, 26, 5), (76, 34, 5), (74, 41, 4)]
        for cx, cy, r in scallops:
            cv.spans(disc_rows(cx, cy, r), "H", 1)
            for (y, xl, xr) in disc_rows(cx, cy, r):
                cv.put(xl, y, "H", 2)
                cv.put(xr, y, "H", 3)
            cv.put(cx - 2, cy - 2, "H", 0)
            cv.put(cx - 1, cy - 2, "H", 0)
            cv.put(cx + 1, cy + 1, "H", 4)
            cv.put(cx, cy + 2, "H", 4)
    elif style == "spiky":
        tips = [(36, 1), (42, 0), (48, -1), (54, -1), (60, 0), (66, 1), (71, 4), (74, 9), (33, 5), (31, 10)]
        for tx, ty in tips:
            base_y = 12 if ty < 6 else 18
            n = base_y - ty
            for i in range(n):
                half = max(0, int(round((1 - i / n) * 3.2)))
                for dx in range(-half, half + 1):
                    cv.put(tx + dx, ty + i, "H", 1)
            cv.put(tx, ty, "H", 0)
            cv.put(tx + 1, ty + 2, "H", 3)
            cv.put(tx - 1, ty + 3, "H", 4)
    # long styles are drawn later, in front of the shoulders (see long_hair_front)


def long_hair_front(cv, style):
    wave = (lambda y: int(round(1.8 * math.sin(y * 0.33)))) if style == "long_wavy" else (lambda y: 0)
    # near side: a mass falling past the ear in front of the shoulder, ending in tapered locks
    near = []
    for y in range(41, 81):
        xl = 32 - (y - 41) // 10 + wave(y)
        xr = 47 - max(0, y - 66) // 2
        if y > 72:
            xr = 47 - (y - 72) * 2
        near.append((y, xl, xr))
    far = [(y, 71 + max(0, y - 52) // 8, 77 + min(2, (y - 40) // 12) + wave(y) // 2) for y in range(40, 74)]
    for rows in (near, far):
        cv.spans(rows, "H", 1)
    for (y, xl, xr) in near:
        cv.put(xl, y, "H", 2)
        cv.put(xl + 1, y, "H", 2)
        cv.put(xr, y, "H", 3)
        cv.put(xr - 1, y, "H", 2)
    for (y, xl, xr) in far:
        cv.put(xl, y, "H", 2)
        cv.put(xr, y, "H", 3)
        cv.put(xr - 1, y, "H", 2)
    # strands: each a short dark line flanked by the sawtooth, hand-placed along the fall of the hair
    for (x0, y0, x1, y1) in [(36, 44, 34, 56), (38, 50, 36, 64), (41, 56, 39, 72), (34, 60, 32, 74), (43, 62, 42, 76), (74, 44, 75, 56), (73, 58, 74, 68)]:
        for (x, y) in bres(x0, y0, x1, y1):
            if (x, y) in cv.px and cv.px[(x, y)][0] == "H":
                cv.put(x, y, "H", 4)
                if cv.px.get((x - 1, y)) == ("H", 1):
                    cv.put(x - 1, y, "H", 3)
                if cv.px.get((x + 1, y)) == ("H", 1):
                    cv.put(x + 1, y, "H", 0)
    for (x, y) in [(35, 46), (35, 47), (37, 52), (40, 58), (33, 62), (42, 66)]:
        if (x, y) in cv.px and cv.px[(x, y)][0] == "H":
            cv.put(x, y, "H", 0)


# ====================================================================================== HEADGEAR
def hat(cv):
    """Wizard hat: wide brim, a cone that bends and droops, a band. Cloth slot C."""
    brim = [(15, 28, 70), (16, 24, 74), (17, 22, 78), (18, 22, 78), (19, 24, 76), (20, 28, 72)]
    cv.spans(brim, "C", 1)
    for (y, xl, xr) in brim:
        cv.put(xl, y, "C", 2)
        cv.put(xr, y, "C", 3)
    cone = []
    for i in range(16):
        t = i / 15.0
        half = max(1, int(round(17 * (1 - t) ** 0.9)))
        cx = 50 - int(round((t ** 1.7) * 18))
        cone.append((14 - i, cx - half, cx + half))
    cv.spans(cone, "C", 1)
    for (y, xl, xr) in cone:
        cv.put(xl, y, "C", 2)
        cv.put(xr, y, "C", 3)
        cv.put(xl + 1, y, "C", 0) if xr - xl > 6 else None
    cv.spans([(y, 36, 64) for y in (13, 14)], "T", 1)
    for x in range(36, 65):
        cv.put(x, 14, "T", 2)
    for (x, y) in [(60, 5), (61, 6), (62, 7)]:
        pass


def helmet(cv):
    dome = [(6, 48, 62), (7, 44, 66), (8, 42, 68), (9, 40, 70), (10, 39, 71), (11, 38, 72), (12, 37, 73), (13, 37, 73), (14, 36, 74), (15, 36, 74), (16, 36, 74),
            (17, 36, 75), (18, 36, 75), (19, 36, 75), (20, 36, 75), (21, 36, 75), (22, 36, 75), (23, 36, 75), (24, 36, 75), (25, 36, 75), (26, 36, 75), (27, 36, 75)]
    cv.spans(dome, "M", 1)
    for (y, xl, xr) in dome:
        cv.put(xl, y, "M", 2)
        cv.put(xl + 1, y, "M", 1)
        cv.put(xr, y, "M", 3)
        cv.put(xr - 1, y, "M", 2)
    for (x, y) in [(47, 7), (46, 8), (45, 9), (44, 10), (43, 11), (42, 12), (42, 13), (41, 14), (41, 15)]:
        cv.put(x, y, "M", 0)
    for x in range(36, 76):
        cv.put(x, 26, "M", 2)
        cv.put(x, 27, "M", 3)
    for x in range(36, 76, 5):
        cv.put(x, 26, "T", 1)
        cv.put(x + 1, 26, "T", 2)
    for y in range(8, 26):
        cv.put(56, y, "M", 3)
        cv.put(55, y, "M", 0)
    for y in range(27, 39):
        cv.put(53, y, "M", 2)
        cv.put(54, y, "M", 1)
    cheek = [(28, 37, 43), (30, 37, 44), (32, 38, 44), (34, 39, 45), (36, 40, 45), (38, 41, 46), (40, 42, 46), (42, 43, 47)]
    cv.spans(cheek, "M", 1)
    for (y, xl, xr) in cheek:
        cv.put(xl, y, "M", 2)
        cv.put(xr, y, "M", 3)


def hood(cv):
    shape = [(4, 44, 64), (5, 40, 68), (6, 37, 71), (7, 35, 73), (8, 33, 75), (9, 32, 76), (10, 31, 77), (11, 30, 78), (12, 30, 79)]
    shape += [(y, 28 + (y - 13) // 14, 80 - (y - 13) // 12) for y in range(13, 58)]
    cv.spans(shape, "C", 1)
    for (y, xl, xr) in shape:
        cv.put(xl, y, "C", 2)
        cv.put(xl + 1, y, "C", 1)
        cv.put(xr, y, "C", 3)
        cv.put(xr - 1, y, "C", 2)
    for y in range(8, 20):
        for x in range(42, 62):
            if (x, y) in cv.px:
                cv.put(x, y, "C", 0 if (x - 42) < 8 else 1)
    for (x, y) in [(36, 14), (35, 22), (34, 30), (33, 38), (72, 16), (74, 26), (74, 36), (73, 44)]:
        cv.put(x, y, "C", 3)
        cv.put(x, y + 1, "C", 3)
        cv.put(x, y + 2, "C", 3)


# ====================================================================================== BEARDS / ACCESSORIES
def beard(cv, kind, hair_zone=1):
    if kind in ("mustache", "goatee", "full", "long"):
        for (y, xl, xr) in [(44, 56, 63), (45, 55, 64), (46, 55, 63)]:
            cv.spans([(y, xl, xr)], "H", 1)
            cv.put(xl, y, "H", 2)
            cv.put(xr, y, "H", 3)
        for x in range(56, 63):
            cv.put(x, 46, "H", 3)
        cv.put(59, 44, "H", 4)
        cv.put(60, 45, "H", 4)
    if kind == "goatee":
        for (y, xl, xr) in [(52, 56, 60), (53, 55, 61), (54, 55, 61), (55, 56, 60), (56, 57, 60)]:
            cv.spans([(y, xl, xr)], "H", 1)
            cv.put(xl, y, "H", 2)
            cv.put(xr, y, "H", 3)
    if kind in ("full", "long"):
        for y in range(42, 58):
            row = next((r for r in fx.FACE_OVAL if r[0] == y), None)
            if not row:
                continue
            _, xl, xr, _, _ = row
            for x in range(xl, xr + 1):
                if 47 <= y <= 50 and 56 <= x <= 61:
                    continue
                if y <= 46 and 55 <= x <= 64:
                    continue
                if y < 46 and 50 <= x <= 64:
                    continue
                cv.put(x, y, "H", 1)
            cv.put(xl, y, "H", 2)
            cv.put(xl + 1, y, "H", 2)
            cv.put(xr, y, "H", 3)
        for y in range(47, 51):
            cv.put(56, y, "H", 3)
            cv.put(61, y, "H", 3)
        for (x, y) in [(50, 50), (53, 53), (56, 55), (60, 54), (48, 47), (62, 50)]:
            cv.put(x, y, "H", 4)
        for (x, y) in [(51, 52), (54, 54), (58, 56)]:
            cv.put(x, y, "H", 0)
    if kind == "long":
        tail = [(y, 53 + (y - 57) // 6, 63 - (y - 57) // 5) for y in range(57, 79)]
        cv.spans(tail, "H", 1)
        for (y, xl, xr) in tail:
            cv.put(xl, y, "H", 2)
            cv.put(xr, y, "H", 3)
        for y in range(58, 78, 4):
            cv.put(57, y, "H", 4)
            cv.put(58, y + 1, "H", 4)
            cv.put(56, y, "H", 0)
    if kind == "stubble":
        for y in range(45, 55):
            for x in range(46 + (y - 45), 64, 2):
                if (x + y) % 2 == 0 and cv.px.get((x, y)) in {("S", 0), ("S", 1), ("S", 2)}:
                    cv.put(x, y, "S", 4)


def accessories(cv, acc, P):
    if "freckles" in acc:
        for (x, y) in [(58, 36), (60, 37), (62, 36), (64, 38), (59, 39), (61, 40), (63, 41), (56, 38), (65, 40), (57, 41)]:
            cv.put(x, y, "S", 3)
    if "scar" in acc:
        for i, (x, y) in enumerate([(49, 27), (50, 28), (51, 29), (52, 31), (52, 34), (53, 37), (54, 40), (55, 42)]):
            cv.put(x, y, "S", 5)
            cv.put(x - 1, y, "S", 1) if i % 2 == 0 else None
    if "earring" in acc:
        cv.put(41, 41, "T", 1)
        cv.put(41, 42, "T", 2)
        cv.put(41, 43, "T", 1)
    if "glasses" in acc:
        near = [(x, 28) for x in range(48, 56)] + [(x, 35) for x in range(48, 56)] + [(48, y) for y in range(29, 35)] + [(55, y) for y in range(29, 35)]
        far = [(x, 30) for x in range(62, 69)] + [(x, 36) for x in range(62, 69)] + [(62, y) for y in range(31, 36)] + [(68, y) for y in range(31, 36)]
        for (x, y) in near + far:
            cv.put(x, y, "M", 2)
        for x in range(56, 62):
            cv.put(x, 31, "M", 2)
        for (x, y) in [(48, 28), (49, 28), (62, 30), (63, 30)]:
            cv.put(x, y, "M", 0)
    if "eyepatch" in acc:
        for (y, xl, xr) in [(30, 62, 69), (31, 61, 70), (32, 61, 70), (33, 61, 70), (34, 61, 70), (35, 62, 69), (36, 63, 68)]:
            cv.spans([(y, xl, xr)], "K", 1)
        for (x, y) in [(61, 31), (61, 32), (70, 31), (70, 32), (70, 34)]:
            cv.put(x, y, "K", 3)
        for (x, y) in [(63, 31), (64, 31), (65, 32)]:
            cv.put(x, y, "K", 0)
        for (x, y) in zip(range(61, 44, -1), [31 - (i * 4) // 17 for i in range(17)]):
            cv.put(x, y, "K", 3)
        for (x, y) in zip(range(70, 78), [29 - i // 2 for i in range(8)]):
            cv.put(x, y, "K", 3)
    if "face_paint" in acc:
        for k in range(3):
            for i in range(6):
                cv.put(59 + k * 2 + i // 2, 40 + i, "C", 1 if i % 3 else 2)
    if "circlet" in acc:
        for x, yb in fx.HAIRLINE.items():
            cv.put(x, yb + 1, "T", 1)
            cv.put(x, yb + 2, "T", 2)
        for (x, y, t) in [(58, 20, 1), (59, 20, 0), (58, 21, 2), (59, 21, 3)]:
            cv.put(x, y, "C", t)
    if "headband" in acc:
        for x, yb in fx.HAIRLINE.items():
            for dy in (2, 3, 4):
                cv.put(x, yb + dy, "C", 1 if dy < 4 else 3)
            cv.put(x, yb + 2, "C", 0) if x % 2 == 0 else None
        for (x, y) in [(44, 33), (43, 34), (42, 35), (41, 36), (43, 35), (42, 36), (41, 37), (40, 38)]:
            cv.put(x, y, "C", 1)
        cv.put(40, 38, "C", 3)


# ====================================================================================== OUTFITS
def shoulders(cv, slot, zones=True, crease=True):
    cv.spans(fx.CLOAK_L, slot, 1)
    cv.spans(fx.CLOAK_R, slot, 1)
    if zones:
        for y, xl, xr, t in fx.CLOAK_ZONES:
            for x in range(xl, xr + 1):
                if (x, y) in cv.px and cv.px[(x, y)][0] == slot:
                    cv.put(x, y, slot, t)
    cv.rim(slot, 2, 3)
    if crease:
        for f in fx.CREASES:
            for (x0, y0), (x1, y1) in zip(f, f[1:]):
                for (x, y) in bres(x0, y0, x1, y1):
                    if (x, y) in cv.px and cv.px[(x, y)][0] == slot:
                        cv.put(x, y, slot, 3)
                        if (x, y - 1) in cv.px and cv.px[(x, y - 1)][0] == slot and cv.px[(x, y - 1)][1] >= 1:
                            cv.put(x, y - 1, slot, 0)


def neck_skin(cv, deep=True):
    for y, xl, xr in fx.NECK:
        for x in range(xl, xr + 1):
            cv.put(x, y, "S", 2)
    for x in range(53, 64):
        cv.put(x, 52, "S", 5)
        cv.put(x, 53, "S", 5)
    for x in range(54, 63):
        cv.put(x, 54, "S", 4)
    for x in range(54, 62):
        cv.put(x, 55, "S", 4)
    for x in range(55, 62):
        cv.put(x, 56, "S", 3)


def outfit(cv, kind):
    if kind == "cloak_collar":
        cv.spans(fx.COLLAR_BACK, "K", 1)
        shoulders(cv, "C")
        neck_skin(cv)
        v_open(cv)
        cv.spans(fx.COLLAR_FRONT, "K", 1)
        cv.rim("K", 2, 3)
        trim_v(cv)
    elif kind == "plate":
        shoulders(cv, "C", zones=False, crease=False)
        for y in range(58, 80):
            for x in range(6, 96):
                if (x, y) in cv.px:
                    cv.put(x, y, "C", 1 if (x + y) % 9 else 2)
        cv.rim("C", 2, 3)
        neck_skin(cv)
        for (cx, cy, r) in [(24, 77, 13), (82, 75, 9)]:
            rows = [(y, xl, xr) for (y, xl, xr) in disc_rows(cx, cy, r) if y >= 56]
            cv.spans(rows, "M", 1)
            for (y, xl, xr) in rows:
                cv.put(xl, y, "M", 2)
                cv.put(xr, y, "M", 3)
                cv.put(xr - 1, y, "M", 2)
                if xr - xl > 7:
                    cv.put(xr - 2, y, "M", 2)
            # three overlapping plates: each a dark lower edge with a small light catch on its top-left
            for k, yy in enumerate((cy - r // 2 + 1, cy + 1, cy + r // 2 + 2)):
                row = next((rw for rw in rows if rw[0] == yy), None)
                if row:
                    _, xl, xr = row
                    for x in range(xl + 1, xr):
                        cv.put(x, yy, "M", 3)
                        cv.put(x, yy - 1, "M", 1) if x > xl + 2 else None
                    for x in range(xl + 2, xl + 6):
                        cv.put(x, yy - 2, "M", 0)
            for (x, y) in [(cx - r // 2, cy - r + 3), (cx - r // 2 + 1, cy - r + 3), (cx - r // 2 + 2, cy - r + 2)]:
                if (x, y) in cv.px:
                    cv.put(x, y, "M", 0)
        chest = [(y, 44 + max(0, 62 - y) // 2, 68 - max(0, 62 - y) // 2) for y in range(62, 80)]
        cv.spans(chest, "M", 1)
        for (y, xl, xr) in chest:
            cv.put(xl, y, "M", 2)
            cv.put(xr, y, "M", 3)
        for y in range(63, 80):
            cv.put(56, y, "M", 3)
            cv.put(55, y, "M", 0)
        gorget = [(57, 50, 64), (58, 49, 66), (59, 49, 67), (60, 49, 68), (61, 50, 68)]
        cv.spans(gorget, "M", 1)
        for (y, xl, xr) in gorget:
            cv.put(xl, y, "M", 2)
            cv.put(xr, y, "M", 3)
        for x in range(51, 66):
            cv.put(x, 57, "T", 1)
            cv.put(x, 61, "T", 2)
    elif kind == "robe":
        shoulders(cv, "C", crease=True)
        neck_skin(cv)
        panel = [(y, 50 + (y - 58) // 4, 64 - (y - 58) // 5) for y in range(58, 80)]
        cv.spans(panel, "K", 1)
        for (y, xl, xr) in panel:
            cv.put(xl, y, "K", 2)
            cv.put(xr, y, "K", 3)
        for y in range(57, 80):
            cv.put(50 + max(0, y - 58) // 4 - 1, y, "T", 1)
            cv.put(64 - (y - 58) // 5 + 1, y, "T", 2)
        for y in range(60, 80):
            cv.put(57, y, "T", 1)
            cv.put(58, y, "T", 2)
        cv.spans([(y, 52, 62) for y in range(55, 59)], "S", 2)
        for x in range(52, 63):
            cv.put(x, 55, "S", 3)
    elif kind == "tunic_strap":
        shoulders(cv, "C", crease=False)
        neck_skin(cv)
        for i in range(30):
            x, y = 24 + i, 59 + (i * 21) // 30
            for k in range(5):
                if (x + k, y) in cv.px:
                    cv.put(x + k, y, "M", 2 if k not in (0, 4) else 3)
            cv.put(x + 1, y, "M", 1)
        for (x, y) in [(46, 73), (47, 73), (46, 74), (47, 74), (46, 75), (47, 75)]:
            cv.put(x, y, "T", 1 if y == 73 else 2)
        cv.spans([(y, 51, 63) for y in range(57, 59)], "C", 2)
        for x in range(51, 64):
            cv.put(x, 58, "C", 3)
        cv.spans([(y, 54 + (y - 59), 60 - (y - 59)) for y in range(59, 62)], "S", 2)
    elif kind == "open_leather":
        shoulders(cv, "K", crease=True)
        neck_skin(cv)
        v_open(cv)
        for (x0, y0, x1, y1) in [(34, 60, 50, 80), (78, 60, 64, 80)]:
            for (x, y) in bres(x0, y0, x1, y1):
                for k in range(3):
                    cv.put(x + k, y, "C", 1 if k == 1 else 3)
    elif kind == "fur_cloak":
        shoulders(cv, "C")
        neck_skin(cv)
        v_open(cv)
        band = [(y, 24 + max(0, 57 - y) * 2 - (62 - y if y < 62 else 0) // 2, 88 - max(0, 57 - y) * 2) for y in range(55, 66)]
        band = [(55, 40, 74), (56, 34, 80), (57, 30, 84), (58, 27, 86), (59, 25, 87), (60, 24, 88), (61, 23, 88), (62, 23, 88), (63, 24, 87), (64, 25, 86)]
        cv.spans([r for r in band if True], "F", 1)
        # keep the opening for the neck clear
        for y in range(55, 66):
            for x in range(50, 66):
                if (x, y) in cv.px and cv.px[(x, y)][0] == "F":
                    cv.erase(x, y)
        for (y, xl, xr) in band:
            cv.put(xl, y, "F", 2)
            cv.put(xr, y, "F", 3)
        for x in range(24, 89):                       # scalloped lower edge, one pixel at a time
            if x % 4 in (0, 1):
                for yy in (65, 66):
                    if cv.px.get((x, 64)) and cv.px[(x, 64)][0] == "F":
                        cv.put(x, yy, "F", 2 if yy == 65 else 3)
        for (x, y) in [(30, 59), (34, 58), (39, 57), (44, 56), (70, 56), (75, 57), (80, 58), (84, 59), (27, 61), (86, 61), (36, 61), (46, 59), (72, 59)]:
            for dx in range(3):
                if cv.px.get((x + dx, y)) and cv.px[(x + dx, y)][0] == "F":
                    cv.put(x + dx, y, "F", 0)
        for (x, y) in [(32, 62), (38, 63), (45, 62), (72, 62), (78, 63), (84, 62), (28, 63)]:
            if cv.px.get((x, y)) and cv.px[(x, y)][0] == "F":
                cv.put(x, y, "F", 4)
    elif kind == "scarf_tunic":
        shoulders(cv, "C", crease=False)
        neck_skin(cv)
        wrap = [(56, 46, 68), (57, 44, 72), (58, 43, 74), (59, 44, 74), (60, 46, 72), (61, 50, 68)]
        cv.spans(wrap, "K", 1)
        for (y, xl, xr) in wrap:
            cv.put(xl, y, "K", 2)
            cv.put(xr, y, "K", 3)
            cv.put(xl + 2, y, "K", 0) if y < 58 else None
        tail = [(y, 66 + (y - 61) // 5, 74 + (y - 61) // 5) for y in range(61, 80)]
        cv.spans(tail, "K", 1)
        for (y, xl, xr) in tail:
            cv.put(xl, y, "K", 2)
            cv.put(xr, y, "K", 3)
        for y in range(63, 80, 4):
            cv.put(70 + (y - 61) // 5, y, "K", 0)


def v_open(cv):
    cv.spans(fx.CHEST_V, "S", 2)
    for y, xl, xr in fx.CHEST_V:
        cv.put(xl, y, "S", 4)
        cv.put(xl + 1, y, "S", 3)
        if xr - xl > 4:
            cv.put(xr, y, "S", 3)
    cv.spans([(y, 46, 74) for y in range(66, 80)], "K", 2)
    cv.spans(fx.CHEST_V, "S", 2)
    for y, xl, xr in fx.CHEST_V:
        cv.put(xl, y, "S", 4)
        cv.put(xl + 1, y, "S", 3)
        if xr - xl > 4:
            cv.put(xr, y, "S", 3)


def trim_v(cv):
    for (x, y) in [(49, 58), (49, 59), (50, 60), (50, 61), (51, 62), (51, 63), (52, 64), (52, 65), (53, 66), (53, 67), (54, 68), (55, 69), (55, 70), (56, 71), (57, 72)]:
        cv.put(x, y, "T", 1)
        cv.put(x - 1, y, "T", 2)
    for (x, y) in [(65, 59), (66, 60), (66, 61), (67, 62), (67, 63), (68, 64), (68, 65), (69, 66), (70, 67)]:
        cv.put(x, y, "T", 1)
        cv.put(x + 1, y, "T", 2)
    for (x, y, t) in [(58, 64, 1), (59, 64, 1), (58, 65, 2), (59, 65, 2), (58, 66, 3)]:
        cv.put(x, y, "T", t)
    cv.put(58, 67, "C", 1)
    cv.put(59, 67, "C", 2)


# ====================================================================================== BUILD
def build(P):
    cv = Canvas()
    hs = P["hair_style"]
    bald = hs in ("bald", "hat_bald")
    if hs == "hood":
        hood(cv)
    elif not bald and "helmet" not in P["acc"]:
        hair_base(cv, hs)
    hair_extras_back(cv, hs)
    outfit(cv, P["outfit"])
    if hs in ("long_straight", "long_wavy"):
        long_hair_front(cv, hs)
    draw_face(cv, P["face"])
    if bald or "helmet" in P["acc"]:
        # a bald crown is skin: rows above the hairline, shaded as a dome
        if bald:
            for (y, xl, xr) in [(8, 48, 60), (9, 45, 63), (10, 43, 65), (11, 42, 67), (12, 41, 68), (13, 40, 69), (14, 40, 70), (15, 39, 71), (16, 39, 71),
                                (17, 38, 72), (18, 38, 72), (19, 38, 72), (20, 38, 72), (21, 38, 72), (22, 38, 72), (23, 38, 72), (24, 40, 72)]:
                cv.spans([(y, xl, xr)], "S", 0)
                cv.put(xl, y, "S", 1)
                cv.put(xr, y, "S", 4)
                cv.put(xr - 1, y, "S", 2)
            for (x, y) in [(50, 10), (51, 10), (52, 11), (49, 11), (53, 12)]:
                cv.put(x, y, "S", 0)
            for x in range(40, 71):
                cv.put(x, 23, "S", 1) if (x, 23) in cv.px else None
    if hs == "hood":
        # hood opening: face stays in front, fringe of hair at the brow
        for x in range(46, 70):
            yb = fx.HAIRLINE.get(x, 24)
            for y in range(20, yb - 1):
                cv.put(x, y, "C", 2)
    fx.stamp(cv, "ear_" + P["ear"], 38, 29)
    st = P["eye_style"]
    fx.stamp(cv, f"eye_n_{st}", 50, 31 + P.get("eye_dy", 0))
    fx.stamp(cv, f"eye_f_{st}", 63, 32 + P.get("eye_dy", 0))
    bn = P["brow"]
    fx.stamp(cv, f"brow_n_{bn}", 49, 28)
    fx.stamp(cv, f"brow_f_{bn}", 63, 29)
    fx.stamp(cv, f"nose_{P['nose']}", 55, 38)
    fx.stamp(cv, f"mouth_{P['mouth']}", 57, 49)
    if P["age"] >= 1:
        for (x, y) in [(60, 42), (61, 43), (62, 44), (62, 45)]:
            cv.put(x, y, "S", 3)
    if P["age"] >= 2:
        for (x, y) in [(52, 25), (53, 25), (54, 25), (55, 25), (62, 26), (63, 26), (64, 26), (67, 34), (67, 35), (50, 36), (51, 36), (52, 36)]:
            cv.put(x, y, "S", 3)
    if P["beard"] != "none":
        beard(cv, P["beard"])
    if hs not in ("bald", "hood", "hat_bald") and "helmet" not in P["acc"]:
        fx.draw_hair_front(cv, None if hs not in ("bun", "high_ponytail", "spiky") else {})
        if hs == "side_sweep":
            for (y, xl, xr) in [(26, 48, 64), (27, 50, 68), (28, 56, 70), (29, 62, 71), (30, 66, 71)]:
                cv.spans([(y, xl, xr)], "H", 1)
                cv.put(xr, y, "H", 3)
            for (x, y) in [(52, 26), (58, 27), (64, 28)]:
                cv.put(x, y, "H", 4)
            for (x, y) in [(50, 26), (56, 27), (62, 28)]:
                cv.put(x, y, "H", 0)
    if hs == "fringe_bangs":
        for x in range(46, 71):
            for y in range(fx.HAIRLINE.get(x, 24), 29):
                cv.put(x, y, "H", 1)
            cv.put(x, 28, "H", 3)
        for x in range(47, 71, 3):
            cv.put(x, 28, "H", 4)
            cv.put(x, 27, "H", 3)
    if "helmet" in P["acc"]:
        helmet(cv)
    if hs == "hat":
        hat(cv)
    accessories(cv, [a for a in P["acc"] if a != "helmet"], P)
    return cv


def render(P):
    cv = build(P)
    pal = full_palette(P)
    im = fx.render(cv, pal)
    if P.get("flip"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im, cv


# ====================================================================================== ROSTER
def C(name, role, **kw):
    d = dict(name=name, role=role, face="oval", skin="pale", hair_style="dome_short", hair="brown", eyes="blue", eye_style="normal", brow="arch",
             nose="small", mouth="closed", ear="round", beard="none", age=0, acc=(), outfit="cloak_collar", cloth="crimson", cloth2="charcoal",
             trim="gold", metal="steel", flip=False)
    d.update(kw)
    return d


ROSTER = [
    C("Alira", "Paladin", face="narrow", skin="pale", hair_style="long_wavy", hair="blonde", eyes="blue", eye_style="big", outfit="plate", cloth="sky", metal="silver", acc=("circlet",), nose="small", flip=False),
    C("Brynn", "Archer", face="narrow", skin="fair", hair_style="high_ponytail", hair="brown", eyes="green", eye_style="normal", outfit="tunic_strap", cloth="forest", metal="bronze", acc=("freckles",), brow="flat", flip=True),
    C("Cassia", "Mage", face="narrow", skin="pale", hair_style="long_straight", hair="purple", eyes="violet", eye_style="sharp", outfit="robe", cloth="purple", cloth2="navy", brow="angry", mouth="small"),
    C("Dara", "Thief", face="oval", skin="tan", hair_style="fringe_bangs", hair="black", eyes="amber", eye_style="sharp", outfit="scarf_tunic", cloth="charcoal", cloth2="scarlet", acc=("scar",), flip=True),
    C("Elowen", "Druid", face="narrow", skin="fair", hair_style="long_wavy", hair="teal", eyes="gold", ear="pointed", eye_style="big", outfit="open_leather", cloth="olive", cloth2="brown", acc=("circlet",), trim="bronze"),
    C("Freya", "Shieldmaiden", face="oval", skin="pale", hair_style="ponytail", hair="red", eyes="blue", outfit="fur_cloak", cloth="navy", acc=("headband", "scar"), cloth2="crimson", flip=True, brow="thick"),
    C("Gwen", "Cleric", face="round", skin="pale", hair_style="bun", hair="pink", eyes="rose" if False else "violet", eye_style="big", outfit="robe", cloth="white", cloth2="rose", mouth="smile", brow="flat"),
    C("Hana", "Monk", face="oval", skin="tan", hair_style="bun", hair="black", eyes="brown", outfit="robe", cloth="orange", cloth2="brown", brow="flat"),
    C("Isolde", "Queen", face="narrow", skin="pale", hair_style="long_straight", hair="auburn", eyes="green", outfit="cloak_collar", cloth="maroon", cloth2="black", acc=("circlet",), age=1, flip=True),
    C("Juno", "Dancer", face="round", skin="brown", hair_style="curly", hair="black", eyes="gold", eye_style="big", outfit="tunic_strap", cloth="gold", metal="bronze", acc=("earring",), mouth="smile"),
    C("Kira", "Assassin", face="narrow", skin="tan", hair_style="high_ponytail", hair="white", eyes="red", eye_style="sharp", outfit="scarf_tunic", cloth="black", cloth2="crimson", acc=("face_paint",), brow="angry", flip=True),
    C("Lena", "Tactician", face="oval", skin="fair", hair_style="side_sweep", hair="brown", eyes="blue", outfit="cloak_collar", cloth="navy", cloth2="white", acc=("glasses",), mouth="small"),
    C("Mira", "Pirate", face="oval", skin="tan", hair_style="side_sweep", hair="copper", eyes="green", outfit="open_leather", cloth="maroon", cloth2="brown", acc=("eyepatch", "earring"), mouth="smile", flip=True),
    C("Nadia", "Sage", face="oval", skin="pale", hair_style="bun", hair="white", eyes="grey", outfit="robe", cloth="teal", cloth2="cream", age=2),
    C("Orla", "Dark mage", face="narrow", skin="pale", hair_style="hat", hair="black", eyes="violet", eye_style="sharp", outfit="robe", cloth="black", cloth2="purple", brow="angry", flip=True),
    C("Pia", "Squire", face="round", skin="fair", hair_style="fringe_bangs", hair="golden", eyes="green", outfit="tunic_strap", cloth="sky", acc=("freckles",), mouth="smile"),
    C("Aldric", "Knight", face="square", skin="fair", hair_style="dome_short", hair="brown", eyes="blue", outfit="plate", cloth="navy", brow="thick"),
    C("Bram", "Dwarf warrior", face="square", skin="tan", hair_style="bald", hair="red", beard="full", eyes="brown", outfit="plate", cloth="maroon", metal="bronze", acc=("helmet",), brow="thick", flip=True),
    C("Cedric", "Archmage", face="oval", skin="pale", hair_style="ponytail", hair="silver", eyes="blue", outfit="cloak_collar", cloth="crimson", cloth2="charcoal"),
    C("Dorian", "Noble", face="oval", skin="pale", hair_style="side_sweep", hair="blonde", eyes="blue", outfit="cloak_collar", cloth="navy", cloth2="black", beard="mustache", flip=True),
    C("Emeric", "Ranger", face="square", skin="tan", hair_style="dome_short", hair="black", eyes="hazel", outfit="tunic_strap", cloth="forest", beard="stubble", brow="thick", mouth="small"),
    C("Fenris", "Frost warrior", face="square", skin="pale", hair_style="long_wavy", hair="grey", eyes="amber", eye_style="sharp", outfit="fur_cloak", cloth="grey", cloth2="navy", acc=("scar",), beard="stubble", flip=True),
    C("Gareth", "General", face="square", skin="fair", hair_style="dome_short", hair="white", eyes="grey", outfit="cloak_collar", cloth="crimson", cloth2="black", beard="full", age=2, acc=("scar",), brow="thick"),
    C("Hector", "Brigand", face="square", skin="brown", hair_style="bald", hair="black", eyes="brown", outfit="open_leather", cloth="brown", cloth2="maroon", beard="goatee", acc=("earring", "scar"), brow="angry", flip=True),
    C("Ivor", "Monk", face="round", skin="fair", hair_style="bald", hair="brown", eyes="brown", outfit="robe", cloth="orange", cloth2="brown", age=1, brow="flat"),
    C("Jasper", "Rogue", face="oval", skin="fair", hair_style="spiky", hair="copper", eyes="green", outfit="scarf_tunic", cloth="charcoal", cloth2="forest", acc=("freckles",), mouth="smile", flip=True),
    C("Kai", "Prince", face="oval", skin="tan", hair_style="high_ponytail", hair="black", eyes="blue", outfit="cloak_collar", cloth="teal", cloth2="white", acc=("circlet",)),
    C("Lucan", "Dark knight", face="square", skin="pale", hair_style="fringe_bangs", hair="black", eyes="red", eye_style="sharp", outfit="plate", cloth="black", metal="iron", brow="angry", flip=True),
    C("Magnus", "Wizard", face="oval", skin="pale", hair_style="hat", hair="white", beard="long", eyes="grey", outfit="robe", cloth="navy", cloth2="sky", age=2),
    C("Nico", "Bard", face="round", skin="tan", hair_style="curly", hair="brown", eyes="green", outfit="tunic_strap", cloth="mustard", metal="bronze", acc=("earring",), mouth="smile", flip=True),
    C("Orin", "Dragon rider", face="square", skin="brown", hair_style="dome_short", hair="black", eyes="amber", outfit="plate", cloth="forest", metal="gold", beard="stubble", brow="thick"),
    C("Pavel", "Scholar", face="oval", skin="fair", hair_style="dome_short", hair="darkbrown", eyes="grey", outfit="robe", cloth="brown", cloth2="cream", acc=("glasses",), beard="mustache", age=1, mouth="small", flip=True),
]


def main(argv):
    out = Path(argv[0]) if argv else Path(".")
    names = [n.lower() for n in argv[1:]]
    out.mkdir(parents=True, exist_ok=True)
    chars = [c for c in ROSTER if not names or c["name"].lower() in names]
    BG = (62, 54, 80)
    F = ImageFont.truetype("arial.ttf", 13)
    cols = 8
    K = 3
    rows = (len(chars) + cols - 1) // cols
    cw, ch = W * K + 8, H * K + 22
    sheet = Image.new("RGB", (cols * cw + 8, rows * ch + 8), (30, 26, 44))
    d = ImageDraw.Draw(sheet)
    meta = {}
    for i, P in enumerate(chars):
        im, cv = render(P)
        flat = Image.new("RGB", im.size, BG)
        flat.paste(im)
        n = len({c for c in im.getdata()} - {BG})
        save_png(im, out / f"{i + 1:02d}_{P['name'].lower()}.png")
        sheet.paste(im.resize((W * K, H * K), Image.NEAREST), (8 + (i % cols) * cw, 8 + (i // cols) * ch))
        d.text((10 + (i % cols) * cw, 8 + (i // cols) * ch + H * K + 3), f"{P['name']} - {P['role']}", fill=(235, 235, 235), font=F)
        meta[P["name"]] = dict(role=P["role"], colours=n, params={k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()})
        print(f"{i + 1:2d} {P['name']:8s} {P['role']:14s} {n} colours")
    (out / "cast.json").write_text(json.dumps(meta, indent=1))
    save_png(sheet, out / "cast_sheet_3x.png")
    print("sheet:", out / "cast_sheet_3x.png")


if __name__ == "__main__":
    main(sys.argv[1:])
