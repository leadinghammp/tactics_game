#!/usr/bin/env python3
"""fe_battle.py - battle sprite for the hero, built from hand-placed parts with the conventions read from the
Fire Emblem battle sprites (true-size pixel dump of an axe fighter and a swordsman):
  * ~40 px tall, head ~10 px, thick limbs, wide asymmetric stance, weapon as large as the torso
  * a dark outline in each material's own darkest tone, on every edge, between limbs as well as outside
  * 2-3 tones per material: one light plane, one base, one shade; a light catch pixel on the top-left
  * a flat black cast shadow under the feet, offset toward the light's far side
  * the face is a dot or two (one dark eye pixel), no mouth
Parts are explicit spans / ASCII / pixel lists in a 64x64 cell. Poses pick hand-drawn arm and leg variants and
move whole parts by whole pixels. Everything saved as .png (key colour #FF00FF) with .gif previews.
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_pixel as fx          # noqa: E402
import fe_parts as parts       # noqa: E402
from fe_pixel import bres      # noqa: E402

CELL = 64
GROUND = 57
LEG = dict(parts.SPR_LEGEND)
LEG.update({"0": ("S", 0), "1": ("S", 1), "2": ("S", 2), "3": ("S", 3), "4": ("S", 4), "5": ("S", 5), "6": ("S", 6),
            "Y": ("L", 1), "X": ("L", 0), "Z": ("Z", 0), "W": ("W", 0), "O": ("K", 4), "u": ("E", 0), "v": ("E", 1)})
DARKEST = {"H": 5, "S": 6, "C": 4, "K": 4, "T": 3, "M": 3, "F": 4, "L": 1, "E": 3, "Z": 0}


class Part:
    def __init__(self):
        self.px = {}

    def put(self, x, y, slot, tone):
        self.px[(x, y)] = (slot, tone)

    def spans(self, rows, slot, tone=1):
        for y, xl, xr in rows:
            for x in range(xl, xr + 1):
                self.put(x, y, slot, tone)
        return self

    def ascii(self, rows, x0=0, y0=0, legend=LEG):
        for dy, ln in enumerate(rows):
            for dx, ch in enumerate(ln):
                if ch not in ". ":
                    self.put(x0 + dx, y0 + dy, *legend[ch])
        return self

    def zone(self, rows, slot, tone):
        for y, xl, xr in rows:
            for x in range(xl, xr + 1):
                if self.px.get((x, y), ("", 9))[0] == slot:
                    self.put(x, y, slot, tone)
        return self

    def line(self, pts, slot, tone):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for (x, y) in bres(x0, y0, x1, y1):
                self.put(x, y, slot, tone)
        return self

    def outline(self, tone=None):
        """Dark 1-px outline in each material's own darkest tone on every boundary pixel of this part."""
        keep = dict(self.px)
        for (x, y), (slot, t) in keep.items():
            if any((x + dx, y + dy) not in keep for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                self.px[(x, y)] = (slot, DARKEST.get(slot, t) if tone is None else tone)
        return self

    def moved(self, dx, dy):
        p = Part()
        p.px = {(x + dx, y + dy): v for (x, y), v in self.px.items()}
        return p

    def flipped(self, axis_x):
        p = Part()
        p.px = {(2 * axis_x - x, y): v for (x, y), v in self.px.items()}
        return p


def shadow(cx, cy=GROUND, rx=15, ry=3):
    p = Part()
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                p.put(x, y, "Z", 0)
    return p


def limb(p, pts, w, mats, light=(-1, -1)):
    """A thick limb along a polyline. mats: [(fraction_end, slot), ...]. Tone by side: lit side 0, centre 1, shade 2."""
    import math
    seg = []
    total = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        seg.append((x0, y0, x1, y1, total, L))
        total += L
    for (x0, y0, x1, y1, t0, L) in seg:
        n = max(2, int(L * 3))
        dx, dy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -dy, dx
        if nx * light[0] + ny * light[1] < 0:
            nx, ny = -nx, -ny
        for i in range(n + 1):
            u = i / n
            cx, cy = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            frac = (t0 + L * u) / total
            slot = next(sl for (f, sl) in mats if frac <= f + 1e-9)
            r = w / 2.0
            for y in range(int(cy - r) - 1, int(cy + r) + 2):
                for x in range(int(cx - r) - 1, int(cx + r) + 2):
                    ox, oy = x + 0.5 - cx - 0.5, y + 0.5 - cy - 0.5
                    if ox * ox + oy * oy <= r * r:
                        side = ox * nx + oy * ny
                        tone = 0 if side > r * 0.35 else (2 if side < -r * 0.45 else 1)
                        if slot == "S":
                            tone = {0: 0, 1: 1, 2: 3}[tone]
                        p.put(x, y, slot, tone)
    return p


def blade(p, x0, y0, x1, y1, width=3):
    """A steel blade of constant width with a lit edge (tone 0), base (1), shade (2), tapering over the last 3 px."""
    import math
    pts = bres(int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)))
    horizontal = abs(x1 - x0) >= abs(y1 - y0)
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        w = width if i < n - 3 else max(1, width - (3 - (n - 1 - i)))
        for k in range(w):
            off = k - w // 2
            tone = 0 if k == 0 else (2 if k == w - 1 and w > 1 else 1)
            if horizontal:
                p.put(x, y + off, "M", tone)
            else:
                p.put(x + off, y, "M", tone)
    return p


def guard(p, hx, hy, dx, dy):
    """Crossguard perpendicular to the blade direction, plus a grip behind the hand."""
    import math
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    px_, py_ = -uy, ux
    for k in range(-3, 4):
        p.put(int(round(hx + px_ * k)), int(round(hy + py_ * k)), "T", 1 if k % 2 == 0 else 2)
    for k in range(1, 4):
        p.put(int(round(hx - ux * k)), int(round(hy - uy * k)), "T", 2)


# ============================================================================================== HEAD
HEAD = ["...ccbbbc...",
        "..cbaaabbd..",
        ".cbaaaabbbd.",
        "cbaaabbbbbbd",
        "cbaabbbbbddd",
        "cbabbbbd0005",
        "cbabd000Y005",
        "cbbbd0000105",
        "cbbdd0000005",
        ".cbdd1000005",
        ".cbd.1000005",
        "..cdd.100055",
        "...cd..1555."]
HEAD_BLINK = [r if i != 6 else "cbabd000X005" for i, r in enumerate(HEAD)]
HEAD_HURT = [r if i != 6 else "cbabd00XXX05" for i, r in enumerate(HEAD)]


def head(variant="open"):
    rows = {"open": HEAD, "blink": HEAD_BLINK, "hurt": HEAD_HURT}[variant]
    return Part().ascii(rows)


# ============================================================================================== TORSO
def torso():
    p = Part()
    rows = [(25, 27, 36), (26, 25, 38), (27, 23, 40), (28, 22, 41), (29, 21, 41), (30, 21, 41), (31, 21, 41), (32, 21, 41), (33, 22, 40), (34, 22, 40),
            (35, 23, 39), (36, 23, 39), (37, 23, 39), (38, 24, 38), (39, 24, 38)]
    p.spans(rows, "K", 1)
    p.zone([(y, 22, 25) for y in range(28, 36)], "K", 0)          # lit plane, upper left
    p.zone([(y, 37, 41) for y in range(28, 38)], "K", 2)          # shade, right
    p.zone([(y, 39, 41) for y in range(29, 37)], "K", 3)
    p.zone([(30, 24, 26), (31, 24, 25)], "K", 0)
    for (x, y) in [(23, 30), (24, 30), (23, 31)]:
        p.put(x, y, "K", 0)
    for x in range(28, 36):                                        # gold collar
        p.put(x, 26, "T", 1)
    for (x, y) in [(29, 27), (30, 28), (31, 29), (32, 30), (33, 31), (34, 30), (35, 29), (36, 28)]:
        p.put(x, y, "T", 1)
        p.put(x + 1, y, "T", 2)
    for x in range(23, 40):                                        # belt and buckle
        p.put(x, 36, "T", 1)
        p.put(x, 37, "T", 2)
    for (x, y) in [(30, 36), (31, 36), (32, 36), (30, 37), (31, 37), (32, 37)]:
        p.put(x, y, "T", 0 if y == 36 else 3)
    for (x, y) in [(25, 32), (26, 33), (27, 34)]:                  # a fold
        p.put(x, y, "K", 3)
    return p.outline()


# ============================================================================================== CAPE
def cape(flutter=0):
    p = Part()
    rows = [(26, 22, 30), (27, 20, 31), (28, 18, 31), (30, 17, 31), (32, 16, 31), (34, 15, 31), (36, 14, 30), (38, 14, 30), (40, 13, 30), (42, 13, 29),
            (44, 12, 29), (46, 12, 29), (48, 12 + flutter, 28), (50, 13 + flutter, 27), (52, 14 + flutter, 26)]
    full = []
    for (y0, a0, b0), (y1, a1, b1) in zip(rows, rows[1:]):
        for y in range(y0, y1):
            t = (y - y0) / (y1 - y0)
            full.append((y, round(a0 + (a1 - a0) * t), round(b0 + (b1 - b0) * t)))
    full.append(rows[-1])
    full = [(y, a, min(b, 25 if y >= 39 else b)) for (y, a, b) in full]
    p.spans(full, "C", 1)
    p.zone([(y, a, a + 3) for (y, a, b) in full if y < 40], "C", 0)
    p.zone([(y, b - 3, b) for (y, a, b) in full if y > 30], "C", 2)
    p.line([(20, 28), (18, 36), (17, 44), (16, 50)], "C", 3)
    p.line([(24, 27), (22, 37), (21, 46)], "C", 2)
    for x in range(14 + flutter, 27, 3):
        p.put(x, 52, "C", 3)
    return p.outline()


# ============================================================================================== ARMS
def far_arm():
    p = Part()
    p.spans([(27, 19, 23), (28, 18, 23), (29, 18, 23), (30, 17, 22), (31, 17, 22), (32, 17, 22), (33, 17, 22), (34, 17, 22)], "K", 1)
    p.zone([(y, 17, 18) for y in range(30, 35)], "K", 0)
    p.zone([(y, 21, 23) for y in range(27, 35)], "K", 2)
    p.spans([(35, 17, 22), (36, 17, 22), (37, 17, 22)], "M", 1)
    p.zone([(35, 17, 18), (36, 17, 17)], "M", 0)
    p.spans([(38, 17, 21), (39, 17, 21), (40, 18, 20)], "S", 1)
    p.zone([(38, 17, 17), (39, 17, 17)], "S", 0)
    return p.outline()


AXEHEAD = ["..AAAA..",
           ".ABBBBC.",
           "ABBBBBBC",
           "ABBBBBCD",
           ".BBBBCDD",
           "..BBCDD.",
           "...CDD.."]


def wield(bl, kind, x0, y0, x1, y1, pose):
    """The held object, from the hand (x0, y0) toward (x1, y1): sword, dagger, axe, staff or bow."""
    dx, dy = x1 - x0, y1 - y0
    if kind == "sword":
        blade(bl, x0, y0, x1, y1, 3)
        guard(bl, x0, y0, dx, dy)
    elif kind == "dagger":
        mx, my = x0 + dx * 0.45, y0 + dy * 0.45
        blade(bl, x0, y0, mx, my, 3)
        guard(bl, x0, y0, dx, dy)
    elif kind == "axe":
        for (x, y) in bres(int(x0), int(y0), int(x1), int(y1)):
            bl.put(x, y, "B", 1)
            bl.put(x, y + 1, "B", 2)
        sprite_into(bl, AXEHEAD, int(x1) - 4, int(y1) - 3)
    elif kind == "staff":
        sx0, sy0 = x0 - dx * 0.25, y0 - dy * 0.25
        for (x, y) in bres(int(sx0), int(sy0), int(x1), int(y1)):
            bl.put(x, y, "B", 1)
            bl.put(x + 1, y, "B", 2)
        ox, oy = int(x1), int(y1)
        for yy in range(-3, 4):
            for xx in range(-3, 4):
                if xx * xx + yy * yy <= 9:
                    bl.put(ox + xx, oy + yy, "T", 1)
        for (xx, yy) in [(-2, -2), (-1, -2), (-2, -1)]:
            bl.put(ox + xx, oy + yy, "W", 0)
        for (xx, yy) in [(2, 1), (1, 2), (2, 2)]:
            bl.put(ox + xx, oy + yy, "T", 3)
        if pose in ("smear", "strike"):
            for (xx, yy) in [(-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, 4), (-4, 4), (4, -4)]:
                bl.put(ox + xx, oy + yy, "E", 0)
    elif kind == "bow":
        hx, hy = int(x0), int(y0)
        arc = [(hx + 1, hy - 13), (hx + 4, hy - 9), (hx + 6, hy - 4), (hx + 7, hy), (hx + 6, hy + 4), (hx + 4, hy + 9), (hx + 1, hy + 13)]
        for (xa, ya), (xb, yb) in zip(arc, arc[1:]):
            for (x, y) in bres(xa, ya, xb, yb):
                bl.put(x, y, "B", 1)
                bl.put(x - 1, y, "B", 2)
        for (x, y) in bres(hx + 1, hy - 13, hx + 1, hy + 13):
            bl.put(x, y, "W", 0)
        if pose in ("strike", "smear"):
            for x in range(hx - 6, hx + 14):
                bl.put(x, hy, "M", 1)
            for (x, y) in [(hx + 14, hy), (hx + 13, hy - 1), (hx + 13, hy + 1)]:
                bl.put(x, y, "M", 0)


def sprite_into(p, rows, x0, y0):
    for dy, ln in enumerate(rows):
        for dx, ch in enumerate(ln):
            if ch not in ". ":
                p.put(x0 + dx, y0 + dy, *LEG[ch])


def sword_arm(pose, weapon="sword", reach=63):
    """Returns (arm_part, blade_part); coordinates are absolute for the standing torso."""
    arm, bl = Part(), Part()
    mats = [(0.55, "K"), (0.8, "M"), (1.0, "S")]
    if pose == "rest":
        limb(arm, [(39, 29), (43, 34), (47, 38)], 5, mats)
        wield(bl, weapon, 47, 39, 61, 53, pose)
    elif pose == "raise":
        limb(arm, [(39, 29), (45, 24), (43, 17)], 5, mats)
        wield(bl, weapon, 43, 16, 27, 1, pose)
    elif pose == "smear":
        limb(arm, [(39, 29), (46, 25), (50, 19)], 5, mats)
        wield(bl, weapon, 51, 18, 63, 5, pose)
        pts = [(34, 12), (37, 9), (41, 7), (46, 6), (51, 6), (55, 8), (58, 11), (61, 15), (62, 20)]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            for (x, y) in bres(xa, ya, xb, yb):
                bl.put(x, y, "W", 0)
        for (xa, ya), (xb, yb) in zip(pts[1:-1], pts[2:-1]):
            for (x, y) in bres(xa, ya + 1, xb, yb + 1):
                if (x, y) not in bl.px:
                    bl.put(x, y, "M", 1)
    elif pose == "strike":
        limb(arm, [(39, 29), (46, 31), (52, 33)], 5, mats)
        wield(bl, weapon, 53, 33, reach, 33, pose)
        for x in range(58, reach + 1):
            if (x, 31) not in bl.px:
                bl.put(x, 31, "W", 0)
    elif pose == "over":
        limb(arm, [(39, 29), (44, 35), (48, 42)], 5, mats)
        wield(bl, weapon, 48, 43, 62, 55, pose)
    return arm.outline(), bl.outline()


# ============================================================================================== LEG POSES
def leg_limbs(pose):
    p = Part()
    p.spans([(39, 24, 37)], "M", 1)
    if pose == "lunge":
        limb(p, [(31, 41), (41, 46), (42, 53)], 8, [(1.0, "M")])
        limb(p, [(26, 41), (18, 48), (12, 54)], 7, [(1.0, "M")])
        p.spans([(53, 37, 48), (54, 37, 49), (55, 37, 50), (56, 37, 50)], "K", 1)
        p.spans([(54, 6, 15), (55, 6, 16), (56, 6, 16)], "K", 1)
        p.zone([(53, 37, 48), (54, 37, 39)], "K", 0)
        p.zone([(56, 37, 50), (56, 6, 16)], "K", 3)
        p.line([(38, 53), (47, 53)], "T", 1)
    elif pose == "crouch":
        limb(p, [(30, 41), (38, 46), (38, 53)], 8, [(1.0, "M")])
        limb(p, [(27, 41), (20, 47), (17, 53)], 8, [(1.0, "M")])
        p.spans([(53, 33, 44), (54, 33, 45), (55, 33, 46), (56, 33, 46), (54, 13, 24), (55, 13, 25), (56, 13, 25), (53, 14, 23)], "K", 1)
        p.zone([(53, 33, 44), (53, 14, 23)], "K", 0)
        p.zone([(56, 33, 46), (56, 13, 25)], "K", 3)
        p.line([(34, 53), (43, 53)], "T", 1)
        p.line([(15, 53), (22, 53)], "T", 1)
    elif pose == "back":
        limb(p, [(30, 41), (36, 47), (36, 53)], 8, [(1.0, "M")])
        limb(p, [(26, 41), (22, 47), (22, 53)], 8, [(1.0, "M")])
        p.spans([(53, 31, 41), (54, 31, 42), (55, 31, 43), (56, 31, 43), (53, 17, 27), (54, 17, 28), (55, 17, 29), (56, 17, 29)], "K", 1)
        p.zone([(53, 31, 41), (53, 17, 27)], "K", 0)
        p.zone([(56, 31, 43), (56, 17, 29)], "K", 3)
        p.line([(32, 53), (40, 53)], "T", 1)
        p.line([(18, 53), (26, 53)], "T", 1)
    return p.outline()


# ============================================================================================== LEGS
def legs(pose="stand"):
    p = Part()
    p.spans([(39, 24, 37)], "M", 1)
    back = [(40, 23, 30), (41, 22, 30), (42, 22, 29), (43, 21, 29), (44, 21, 28), (45, 20, 28), (46, 20, 27), (47, 19, 26), (48, 19, 25), (49, 18, 25),
            (50, 18, 24), (51, 17, 24), (52, 17, 23)]
    front = [(40, 31, 38), (41, 31, 39), (42, 32, 39), (43, 33, 40), (44, 33, 40), (45, 34, 41), (46, 34, 41), (47, 35, 42), (48, 35, 42), (49, 36, 43),
             (50, 36, 43), (51, 36, 43), (52, 36, 43)]
    p.spans(back, "M", 1)
    p.spans(front, "M", 1)
    p.zone([(y, a, a + 2) for (y, a, b) in back], "M", 0)
    p.zone([(y, a, a + 2) for (y, a, b) in front], "M", 0)
    p.zone([(y, b - 2, b) for (y, a, b) in back], "M", 2)
    p.zone([(y, b - 2, b) for (y, a, b) in front], "M", 2)
    for (x, y) in [(22, 45), (23, 45), (22, 46), (36, 46), (37, 46), (36, 47)]:      # knee plates, light catch
        p.put(x, y, "M", 0)
    for y in (46, 47):
        for x in range(21, 28):
            if y == 47:
                p.put(x, y, "M", 3)
    for x in range(35, 42):
        p.put(x, 48, "M", 3)
    boots = [(53, 14, 24), (54, 14, 25), (55, 14, 26), (56, 14, 26), (53, 35, 44), (54, 35, 45), (55, 35, 46), (56, 35, 46)]
    p.spans(boots, "K", 1)
    p.zone([(53, 14, 24), (54, 14, 16), (55, 14, 16), (53, 35, 44), (54, 35, 37), (55, 35, 37)], "K", 0)
    p.zone([(54, 22, 25), (55, 22, 26), (56, 14, 26), (54, 42, 45), (55, 42, 46), (56, 35, 46)], "K", 3)
    p.line([(15, 53), (23, 53)], "T", 1)
    p.line([(36, 53), (43, 53)], "T", 1)
    return p.outline()


# ============================================================================================== COMPOSE
def compose(items):
    px = {}
    for part in items:
        px.update(part.px)
    return px


HEAD_STYLE = {}


def head_variant(style, variant):
    rows = {"open": HEAD, "blink": HEAD_BLINK, "hurt": HEAD_HURT}[variant]
    if style == "bald":
        mp = {"a": "0", "b": "0", "c": "1", "d": "2", "e": "3"}
        rows = ["".join(mp.get(ch, ch) for ch in r) for r in rows]
    return Part().ascii(rows)


def hair_back(style):
    """Hair that falls behind the head and shoulders (drawn before the torso)."""
    p = Part()
    if style == "long":
        rows = [(17, 27, 32), (18, 26, 32), (19, 26, 32), (20, 26, 32), (21, 26, 32), (22, 26, 31), (23, 25, 31), (24, 25, 31), (25, 24, 30), (26, 24, 30),
                (27, 23, 29), (28, 23, 29), (29, 23, 28), (30, 24, 27), (31, 25, 27), (32, 25, 26)]
        p.spans(rows, "H", 1)
        p.zone([(y, a, a + 1) for (y, a, b) in rows], "H", 0)
        p.zone([(y, b - 2, b) for (y, a, b) in rows], "H", 2)
        p.line([(29, 19), (28, 25), (27, 31)], "H", 4)
        return p.outline()
    if style == "ponytail":
        rows = [(18, 24, 29), (19, 22, 28), (21, 20, 26), (24, 18, 24), (27, 17, 22), (30, 17, 21), (33, 18, 21), (35, 19, 20)]
        full = []
        for (y0, a0, b0), (y1, a1, b1) in zip(rows, rows[1:]):
            for y in range(y0, y1):
                t = (y - y0) / (y1 - y0)
                full.append((y, round(a0 + (a1 - a0) * t), round(b0 + (b1 - b0) * t)))
        p.spans(full, "H", 1)
        p.zone([(y, a, a + 1) for (y, a, b) in full], "H", 0)
        p.line([(26, 19), (24, 27), (20, 33)], "H", 4)
        return p.outline()
    return p


def hat():
    p = Part()
    p.spans([(11, 22, 44), (12, 24, 42)], "C", 1)
    cone = [(10, 28, 38), (9, 29, 37), (8, 29, 36), (7, 30, 36), (6, 30, 35), (5, 29, 34), (4, 28, 33), (3, 26, 31), (2, 23, 29), (1, 20, 26)]
    p.spans(cone, "C", 1)
    p.zone([(y, a, a + 2) for (y, a, b) in cone], "C", 0)
    p.zone([(y, b - 1, b) for (y, a, b) in cone], "C", 2)
    p.line([(24, 11), (42, 11)], "C", 0)
    p.spans([(10, 28, 38)], "T", 1)
    return p.outline()


def robe_skirt():
    p = Part()
    rows = [(38, 22, 40), (40, 21, 41), (43, 20, 42), (46, 19, 44), (49, 18, 45), (52, 16, 46), (55, 14, 47)]
    full = []
    for (y0, a0, b0), (y1, a1, b1) in zip(rows, rows[1:]):
        for y in range(y0, y1):
            t = (y - y0) / (y1 - y0)
            full.append((y, round(a0 + (a1 - a0) * t), round(b0 + (b1 - b0) * t)))
    p.spans(full, "C", 1)
    p.zone([(y, a, a + 3) for (y, a, b) in full], "C", 0)
    p.zone([(y, b - 4, b) for (y, a, b) in full], "C", 2)
    p.line([(30, 41), (29, 48), (28, 54)], "C", 3)
    p.line([(36, 41), (37, 48), (39, 54)], "C", 3)
    for x in range(14, 47):
        p.put(x, 55, "T", 1)
    return p.outline()


def build_frame(cfg):
    dx, dy = cfg.get("lean", (0, 0))
    sx = cfg.get("shift", 0)
    leg_pose = cfg.get("legs", "stand")
    legp = legs() if leg_pose == "stand" else leg_limbs(leg_pose)
    if cfg.get("leather_legs"):
        for k, v in list(legp.px.items()):
            if v[0] == "M":
                legp.px[k] = ("B", v[1])
    arm, bl = sword_arm(cfg.get("arm", "rest"), cfg.get("weapon", "sword"), cfg.get("reach", 63) - sx)
    style = cfg.get("hair_style", "short")
    tor = torso()
    if cfg.get("armor"):
        for k, v in list(tor.px.items()):
            if v[0] == "K":
                tor.px[k] = ("M", min(v[1], 3))
    items = [shadow(cfg.get("shadow_x", 33), GROUND, cfg.get("shadow_rx", 17), 3), cape(cfg.get("flutter", 0)).moved(dx // 2, dy) if cfg.get("cape", True) else Part(),
             hair_back(style).moved(dx + cfg.get("head_dx", 0), dy + cfg.get("head_dy", 0)), far_arm().moved(dx, dy), legp]
    if cfg.get("robe"):
        items.append(robe_skirt())
    if cfg.get("arm") == "raise":
        items.append(bl.moved(dx, dy))
    items += [tor.moved(dx, dy), head_variant(style, cfg.get("head", "open")).moved(28 + dx + cfg.get("head_dx", 0), 12 + dy + cfg.get("head_dy", 0))]
    if style == "hat":
        items.append(hat().moved(dx + cfg.get("head_dx", 0), dy + cfg.get("head_dy", 0)))
    items.append(arm.moved(dx, dy))
    if cfg.get("arm") != "raise":
        items.append(bl.moved(dx, dy))
    return compose([it.moved(sx, 0) for it in items]) if sx else compose(items)


def flash(im, amount=0.65):
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (int(r + (250 - r) * amount), int(g + (246 - g) * amount), int(b + (226 - b) * amount), a)
    return im


ATTACK = [dict(legs="back", lean=(-2, 0), arm="raise", head_dx=-1),
          dict(legs="stand", lean=(-1, 0), arm="smear"),
          dict(legs="lunge", lean=(3, 1), arm="strike", head_dx=1, shadow_x=31, shadow_rx=21, shift=-6),
          dict(legs="lunge", lean=(3, 2), arm="over", head_dx=1, shadow_x=31, shadow_rx=21, shift=-4),
          dict(legs="stand", lean=(1, 0), arm="rest")]
CRIT = [dict(legs="back", lean=(-3, 1), arm="raise", head_dx=-1),
        dict(legs="back", lean=(-2, 0), arm="smear"),
        dict(legs="stand", lean=(0, 0), arm="smear"),
        dict(legs="lunge", lean=(4, 1), arm="strike", head_dx=1, shadow_x=31, shadow_rx=21, flash=True, shift=-6),
        dict(legs="lunge", lean=(4, 2), arm="over", head_dx=1, shadow_x=31, shadow_rx=21, shift=-4),
        dict(legs="stand", lean=(1, 0), arm="rest")]
IDLE = [dict(legs="stand", lean=(0, 0), arm="rest"), dict(legs="stand", lean=(0, 1), arm="rest", head="blink", flutter=1)]
HURT = [dict(legs="back", lean=(-3, 0), arm="rest", head="hurt", head_dx=-1, flash=True), dict(legs="back", lean=(-1, 0), arm="rest", head="hurt")]
DODGE = [dict(legs="back", lean=(-2, 0), arm="rest"), dict(legs="crouch", lean=(-5, 3), arm="rest", head_dx=-1, shadow_rx=15),
         dict(legs="stand", lean=(-1, 0), arm="rest")]
DEATH = [dict(legs="crouch", lean=(-3, 5), arm="rest", head="hurt"), dict(legs="crouch", lean=(-6, 9), arm="rest", head="hurt", head_dx=-1)]
CLIPS = {"idle": IDLE, "attack": ATTACK, "critical": CRIT, "hurt": HURT, "dodge": DODGE, "death": DEATH}
TICKS = {"idle": [40, 8], "attack": [14, 2, 4, 3, 8], "critical": [20, 2, 2, 4, 3, 8], "hurt": [4, 8], "dodge": [3, 10, 4], "death": [6, 6, 24]}


def frame_image(cfg, pal):
    im = render(build_frame(cfg), pal)
    if cfg.get("flash"):
        flash(im)
    return im


def fallen_image(pal):
    """Last death frame: the standing frame turned 90 degrees onto the ground, pixel for pixel."""
    base = render(build_frame(dict(legs="stand", lean=(0, 0), arm="rest")), pal)
    rot = base.rotate(90, expand=True)
    box = rot.getbbox()
    rot = rot.crop(box)
    im = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    sh = render(shadow(33, GROUND, 22, 3).px, pal)
    im.alpha_composite(sh)
    im.alpha_composite(rot, (CELL // 2 - rot.width // 2 + 2, GROUND - rot.height + 1))
    return im


def render(px, pal):
    im = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    pxl = im.load()
    for (x, y), (slot, tone) in px.items():
        if 0 <= x < CELL and 0 <= y < CELL:
            if slot == "Z":
                pxl[x, y] = (24, 20, 30, 255)
            elif slot == "W":
                pxl[x, y] = (250, 246, 226, 255)
            else:
                r = pal[slot]
                pxl[x, y] = tuple(r[max(0, min(tone, len(r) - 1))]) + (255,)
    return im


def save_keyed(im, path, scale=1):
    path = Path(path).with_suffix(".png")
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    flat = Image.new("RGB", im.size, (255, 0, 255))
    flat.paste(im, mask=im.split()[3])
    save_png(flat, path)
    return path


def battle_palette(P):
    pal = fx.palette(P)
    pal["B"] = fx.ramp(28, .58, .56)[:5]
    return pal


HERO_PARAMS = dict(skin="pale", hair="silver", eyes="blue", cloth="crimson", cloth2="charcoal", trim="gold", metal="steel")


BATTLE_ROSTER = [
    ("aldric", "Aldric - Knight", dict(skin="fair", hair="brown", eyes="blue", cloth="navy", cloth2="charcoal", trim="gold", metal="steel"),
     dict(weapon="sword", armor=True, temper="stern")),
    ("cassia", "Cassia - Mage", dict(skin="pale", hair="purple", eyes="violet", cloth="purple", cloth2="navy", trim="gold", metal="silver"),
     dict(weapon="staff", robe=True, hair_style="long", temper="gentle")),
    ("bram", "Bram - Dwarf", dict(skin="tan", hair="red", eyes="brown", cloth="brown", cloth2="maroon", trim="gold", metal="iron"),
     dict(weapon="axe", armor=True, hair_style="bald", beard=True, temper="grumpy")),
    ("brynn", "Brynn - Archer", dict(skin="fair", hair="brown", eyes="green", cloth="forest", cloth2="forest", trim="bronze", metal="bronze"),
     dict(weapon="bow", hair_style="ponytail", cape=False, leather_legs=True, temper="smirk")),
    ("magnus", "Magnus - Wizard", dict(skin="pale", hair="white", eyes="grey", cloth="navy", cloth2="sky", trim="gold", metal="silver"),
     dict(weapon="staff", robe=True, hair_style="hat")),
]


def build_roster(out_dir, bg=(62, 54, 80)):
    out_dir.mkdir(parents=True, exist_ok=True)
    from PIL import ImageDraw, ImageFont
    F = ImageFont.truetype("arial.ttf", 13)
    pick = [("idle", 0), ("attack", 0), ("attack", 1), ("attack", 2), ("attack", 3), ("hurt", 0)]
    K = 3
    sheet = Image.new("RGB", (len(pick) * CELL * K + 8, len(BATTLE_ROSTER) * (CELL * K + 18) + 8), bg)
    d = ImageDraw.Draw(sheet)
    for r, (key, label, P, base) in enumerate(BATTLE_ROSTER):
        pal = battle_palette(dict(P))
        gifs = {}
        for name in ("idle", "attack", "critical", "hurt", "dodge"):
            frames = [frame_image({**base, **c}, pal) for c in CLIPS[name]]
            gifs[name] = frames
            for i, f in enumerate(frames):
                save_keyed(f, out_dir / f"{key}_{name}_{i}.png")
            canv = []
            for f in frames:
                t = Image.new("RGBA", f.size, bg + (255,))
                t.alpha_composite(f)
                canv.append(t.resize((f.width * 4, f.height * 4), Image.NEAREST).convert("P", palette=Image.ADAPTIVE))
            canv[0].save(out_dir / f"{key}_{name}.gif", save_all=True, append_images=canv[1:], duration=[int(t * 1000 / 60) for t in TICKS[name][:len(frames)]], loop=0, disposal=2)
        for c, (name, i) in enumerate(pick):
            f = gifs[name][i]
            t = Image.new("RGBA", f.size, bg + (255,))
            t.alpha_composite(f)
            sheet.paste(t.convert("RGB").resize((CELL * K, CELL * K), Image.NEAREST), (4 + c * CELL * K, 4 + r * (CELL * K + 18)))
        d.text((8, 4 + r * (CELL * K + 18) + CELL * K + 2), label, fill=(235, 235, 235), font=F)
    path = out_dir / "battle_roster_3x.png"
    save_png(sheet, path)
    return path


def build_sheets(out_dir, pal, bg=(62, 54, 80)):
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, cfgs in CLIPS.items():
        frames = [frame_image(c, pal) for c in cfgs]
        if name == "death":
            frames.append(fallen_image(pal))
        rows.append((name, frames))
        for i, f in enumerate(frames):
            save_keyed(f, out_dir / f"hero_{name}_{i}.png")
        ticks = TICKS[name][:len(frames)]
        gif = []
        for f in frames:
            canvas = Image.new("RGBA", f.size, bg + (255,))
            canvas.alpha_composite(f)
            gif.append(canvas.resize((f.width * 4, f.height * 4), Image.NEAREST).convert("P", palette=Image.ADAPTIVE))
        gif[0].save(out_dir / f"hero_{name}.gif", save_all=True, append_images=gif[1:], duration=[int(t * 1000 / 60) for t in ticks], loop=0, disposal=2)
    cols = max(len(f) for _, f in rows)
    K = 3
    sheet = Image.new("RGB", (cols * CELL * K + 8, len(rows) * CELL * K + 8), bg)
    for r, (name, frames) in enumerate(rows):
        for c, f in enumerate(frames):
            tile = Image.new("RGBA", f.size, bg + (255,))
            tile.alpha_composite(f)
            sheet.paste(tile.convert("RGB").resize((CELL * K, CELL * K), Image.NEAREST), (4 + c * CELL * K, 4 + r * CELL * K))
    path = out_dir / "hero_battle_sheet_3x.png"
    save_png(sheet, path)
    return path


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    pal = battle_palette(dict(HERO_PARAMS))
    print("sheet:", build_sheets(out, pal))
    print("roster:", build_roster(out))
