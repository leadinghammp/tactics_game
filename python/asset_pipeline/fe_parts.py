#!/usr/bin/env python3
"""fe_parts.py - hair styles, headgear and outfits redrawn with the conventions the reference pixel dumps showed.

Ideas applied (each learned from per-pixel dumps of the reference portraits):
  hair    one smooth light plane, a FEW short dark strands each flanked by a sawtooth (.. 1 1 2 3 [4] 0 1 ..),
          pointed locks at the ends, a narrow sheen streak (not a plane) on dark hair
  metal   segmented plates: dark seam rows, a light catch on the top-left of each plate, dark rim bottom/right
  cloth   saturated planes, 2-3 creases (dark line with a light pixel above), gold trim as a light/dark line pair
  outfit  keep the hero's good shoulders and change only the neckline, strap, collar or fur
All drawing is explicit pixels: hand-listed spans, hand-drawn sprites and hand-placed strand polylines.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_pixel as fx             # noqa: E402
from fe_pixel import Canvas, bres  # noqa: E402

# sprite alphabets for the parts below: M metal = A B C D (light..dark), F fur = P Q R S T, plus the hero legend
SPR_LEGEND = {"A": ("M", 0), "B": ("M", 1), "C": ("M", 2), "D": ("M", 3),
              "P": ("F", 0), "Q": ("F", 1), "R": ("F", 2), "S": ("F", 3), "T": ("F", 4),
              "a": ("H", 0), "b": ("H", 1), "c": ("H", 2), "d": ("H", 3), "e": ("H", 4), "f": ("H", 5),
              "p": ("C", 0), "q": ("C", 1), "r": ("C", 2), "s": ("C", 3), "t": ("C", 4),
              "G": ("T", 1), "H": ("T", 2), "I": ("T", 3), "J": ("T", 0),
              "k": ("K", 1), "l": ("K", 2), "m": ("K", 3), "N": ("K", 0)}


def sprite(cv, rows, x0, y0, flip=False, legend=SPR_LEGEND, protect=None):
    for dy, ln in enumerate(rows):
        for dx, ch in enumerate(ln):
            if ch in ". ":
                continue
            x = x0 + (len(ln) - 1 - dx if flip else dx)
            y = y0 + dy
            if protect and (x, y) in cv.px and protect(cv.px[(x, y)], x, y):
                continue
            cv.put(x, y, *legend[ch])


def fill(cv, spans, slot, tone):
    for y, xl, xr in spans:
        for x in range(xl, xr + 1):
            cv.put(x, y, slot, tone)


def edge(cv, spans, slot, left=2, right=3):
    for y, xl, xr in spans:
        cv.put(xl, y, slot, left)
        cv.put(xr, y, slot, right)
        if xr - xl > 5:
            cv.put(xr - 1, y, slot, 2 if right == 3 else right)


def sheen(cv, spans, slot, tone=0):
    for y, xl, xr in spans:
        for x in range(xl, xr + 1):
            if cv.px.get((x, y), ("", 9))[0] == slot and cv.px[(x, y)][1] == 1:
                cv.put(x, y, slot, tone)


def strands(cv, slot, lines, dark=4):
    """Each strand is a dark 1-px line with the sawtooth either side of it: 2 3 [4] 0."""
    base = {k for k, v in cv.px.items() if v[0] == slot and v[1] == 1}
    for ln in lines:
        for (x0, y0), (x1, y1) in zip(ln, ln[1:]):
            for (x, y) in bres(x0, y0, x1, y1):
                if cv.px.get((x, y), ("", 9))[0] == slot:
                    cv.put(x, y, slot, dark)
                    for dx, t in ((-1, 3), (-2, 2)):
                        if (x + dx, y) in base:
                            cv.put(x + dx, y, slot, t)
                    if (x + 1, y) in base:
                        cv.put(x + 1, y, slot, 0)


def hair_mass(cv, spans, sheen_spans=(), strand_lines=()):
    fill(cv, spans, "H", 1)
    edge(cv, spans, "H", 2, 3)
    sheen(cv, sheen_spans, "H")
    strands(cv, "H", strand_lines)


# ============================================================================== HAIR
def long_hair(cv, wavy=False):
    L = {48: 50, 49: 51, 50: 52, 51: 53, 52: 54, 53: 55, 54: 56, 55: 57, 56: 58}
    wob = [0, 0, 1, 1, 1, 0, 0, -1, -1, -1, 0, 0, 1, 1, 1, 0, 0, -1, -1, -1, 0, 0, 1, 1, 1, 0, 0, -1, -1, -1, 0, 0]
    near = []
    for y in range(48, 57):
        near.append((y, 34 - (y - 48) // 3, L[y] - 1))
    for y in range(57, 72):
        near.append((y, 29 - (1 if y > 64 else 0), 47))
    near += [(72, 30, 46), (73, 31, 45), (74, 32, 44), (75, 33, 43), (76, 34, 42), (77, 35, 41), (78, 36, 40), (79, 37, 39)]
    if wavy:
        near = [(y, xl + wob[(y - 48) % 32], xr + (wob[(y - 48) % 32] if y > 56 else 0)) for (y, xl, xr) in near]
    R = {43: 70, 44: 69, 45: 69, 46: 68, 47: 68, 48: 67, 49: 67, 50: 66, 51: 66, 52: 65, 53: 64, 54: 63, 55: 62, 56: 61}
    far = [(y, R[y] + 1, 75 if y <= 50 else 74) for y in range(43, 57)] + [(57, 66, 72), (58, 68, 72), (59, 69, 71), (60, 70, 71)]
    hair_mass(cv, near, sheen_spans=[(y, xl + 6, xl + 8) for (y, xl, xr) in near if 50 <= y <= 72],
              strand_lines=[[(37, 50), (36, 56), (35, 62), (35, 68), (36, 74)], [(41, 52), (40, 58), (40, 64), (40, 70), (41, 76)], [(45, 56), (44, 62), (44, 68), (44, 73)]])
    hair_mass(cv, far, sheen_spans=[(y, xl + 1, xl + 2) for (y, xl, xr) in far if 44 <= y <= 54],
              strand_lines=[[(73, 44), (73, 52), (72, 58)]])


def ponytail(cv):
    pts = []
    for y in range(41, 70):
        xc = 40 - (y - 41) * 0.42
        w = max(3, 10 - (y - 41) // 4)
        pts.append((y, int(round(xc - w / 2)), int(round(xc + w / 2))))
    pts += [(70, 27, 29), (71, 27, 28)]
    hair_mass(cv, pts, sheen_spans=[(y, xl + 1, xl + 2) for (y, xl, xr) in pts if 44 <= y <= 62],
              strand_lines=[[(38, 44), (35, 52), (32, 60), (29, 68)], [(41, 45), (38, 53), (35, 61)]])
    for (x, y, t) in [(35, 43, 1), (36, 43, 1), (37, 43, 1), (38, 43, 1), (39, 43, 1), (40, 43, 1), (35, 44, 2), (36, 44, 2), (37, 44, 2), (38, 44, 2), (39, 44, 2), (40, 44, 2)]:
        cv.put(x, y, "C", t)


def high_ponytail(cv):
    pts = [(44, 7, 5.0), (38, 4, 4.6), (31, 6, 4.4), (26, 12, 4.2), (24, 20, 3.8), (24, 29, 3.4), (26, 37, 2.8), (29, 44, 2.0)]
    spans = {}
    for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0)) * 2
        for i in range(n + 1):
            t = i / n
            cx, cy, r = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t
            for y in range(int(cy - r), int(cy + r) + 1):
                dx = (r * r - (y - cy) ** 2) ** 0.5 if abs(y - cy) <= r else 0
                if dx:
                    a, b = int(round(cx - dx)), int(round(cx + dx))
                    lo, hi = spans.get(y, (a, b))
                    spans[y] = (min(lo, a), max(hi, b))
    sp = [(y, a, b) for y, (a, b) in sorted(spans.items())]
    hair_mass(cv, sp, sheen_spans=[(y, a + 1, a + 2) for (y, a, b) in sp if 6 <= y <= 36],
              strand_lines=[[(34, 5), (28, 9), (26, 16), (25, 24), (26, 32)], [(38, 5), (32, 8), (29, 14), (28, 22)]])
    for (x, y, t) in [(40, 6, 1), (41, 6, 1), (42, 6, 1), (40, 7, 2), (41, 7, 2), (42, 7, 2), (43, 8, 3)]:
        cv.put(x, y, "C", t)


def bun(cv):
    rows = [(2, 36, 40), (3, 34, 42), (4, 33, 43), (5, 32, 44), (6, 32, 44), (7, 32, 44), (8, 33, 43), (9, 34, 42), (10, 36, 40)]
    hair_mass(cv, rows, sheen_spans=[(3, 35, 37), (4, 34, 36), (5, 34, 35)])
    for (x, y) in [(36, 5), (37, 5), (38, 6), (38, 7), (37, 8), (36, 8), (35, 7), (35, 6)]:
        cv.put(x, y, "H", 4)
    for (x, y) in [(34, 6), (36, 4), (39, 4), (39, 8)]:
        cv.put(x, y, "H", 3)
    for (x, y, t) in [(34, 10, 1), (35, 10, 1), (36, 10, 1), (37, 10, 1), (38, 10, 1), (39, 10, 1), (40, 10, 2)]:
        pass


CURL = ["..cbbbc..",
        ".cbaabbbd",
        "cbaabbbbd",
        "cbabbebbd",
        "bbbbbeebd",
        ".bbbbbbdd",
        "..bbbddd."]
SPIKE = ["...a...", "...ab..", "..aabb.", "..aabbd", ".aabbbd", ".abbbbd", ".abbbbd", "aabbbbd", "abbbbbd", "bbbbbdd", "bbbbbdd", "bbbbbdd"]


def curly(cv):
    for (cx, cy) in [(33, 22), (31, 31), (33, 40), (38, 12), (46, 6), (56, 4), (66, 7), (72, 13), (76, 22), (76, 31), (74, 39),
                     (47, 11), (57, 9), (66, 13), (44, 17), (54, 15), (62, 18), (70, 20), (40, 24)]:
        sprite(cv, CURL, cx - 4, cy - 3, protect=lambda cur, x, y: cur[0] in ("S", "E", "L"))


def spiky(cv):
    for (x, y, lean) in [(34, 4, -2), (40, 0, -1), (47, -2, 0), (54, -2, 0), (61, -1, 1), (67, 1, 1), (72, 6, 2), (31, 10, -3), (28, 18, -3)]:
        for i, ln in enumerate(SPIKE):
            off = int(round(lean * (len(SPIKE) - 1 - i) / (len(SPIKE) - 1)))
            for dx, ch in enumerate(ln):
                if ch != ".":
                    cv.put(x + dx + off, y + i, *SPR_LEGEND[ch])


# dark hair: the sheen plane becomes one narrow streak
def darken_sheen(cv):
    keep = {(y, x) for (y, xl, xr) in [(8, 50, 56), (9, 48, 57), (10, 48, 56), (11, 48, 54), (12, 49, 53)] for x in range(xl, xr + 1)}
    for (x, y), v in list(cv.px.items()):
        if v == ("H", 0) and (y, x) not in keep:
            cv.px[(x, y)] = ("H", 1)


# ============================================================================== HEADGEAR
def wizard_hat(cv):
    brim = [(17, 28, 70), (18, 24, 74), (19, 22, 78), (20, 22, 78), (21, 24, 76), (22, 28, 72)]
    fill(cv, brim, "C", 1)
    edge(cv, brim, "C", 2, 3)
    for x in range(26, 62):
        cv.put(x, 18, "C", 0)
    cone = []
    for y in range(1, 17):
        hw = max(1, int(round(17 * (y / 17.0) ** 0.85)))
        cx = 51 - int(round((17 - y) * 0.95))
        cone.append((y, cx - hw, cx + hw))
    fill(cv, cone, "C", 1)
    edge(cv, cone, "C", 2, 3)
    for (y, xl, xr) in cone:
        for x in range(xl + 2, xl + 2 + max(1, (xr - xl) // 4)):
            cv.put(x, y, "C", 0)
        for x in range(xr - max(1, (xr - xl) // 5), xr):
            cv.put(x, y, "C", 2)
    for y in (14, 15, 16):
        for x in range(36, 68):
            if cv.px.get((x, y), ("", 0))[0] == "C":
                cv.put(x, y, "T", 1 if y < 16 else 2)
    for (x, y) in [(50, 14), (51, 14), (50, 15), (51, 15)]:
        cv.put(x, y, "T", 0)
    cv.put(51, 15, "T", 3)


def helmet(cv):
    dome = [(6, 48, 62), (7, 44, 66), (8, 42, 68), (9, 40, 70), (10, 39, 71), (11, 38, 72), (12, 37, 73), (13, 37, 73), (14, 36, 74), (15, 36, 74), (16, 36, 74),
            (17, 36, 75), (18, 36, 75), (19, 36, 75), (20, 36, 75), (21, 36, 75), (22, 36, 75), (23, 36, 75), (24, 36, 75), (25, 36, 75), (26, 36, 75), (27, 36, 75)]
    fill(cv, dome, "M", 1)
    for (y, xl, xr) in dome:
        cv.put(xl, y, "M", 2)
        cv.put(xl + 1, y, "M", 1)
        cv.put(xr, y, "M", 3)
        cv.put(xr - 1, y, "M", 2)
    for (x, y) in [(47, 7), (46, 8), (45, 9), (44, 10), (43, 11), (42, 12), (42, 13), (41, 14), (41, 15), (46, 7), (45, 8), (44, 9)]:
        cv.put(x, y, "M", 0)
    for x in range(36, 76):
        cv.put(x, 25, "M", 2)
        cv.put(x, 26, "M", 3)
        cv.put(x, 27, "M", 3)
    for x in range(38, 75, 6):
        cv.put(x, 25, "T", 0)
        cv.put(x + 1, 25, "T", 1)
    for y in range(8, 25):
        cv.put(56, y, "M", 3)
        cv.put(55, y, "M", 0 if y < 16 else 1)
    for y in range(27, 39):
        cv.put(53, y, "M", 2)
        cv.put(54, y, "M", 1)
    cheek = [(28, 37, 43), (30, 37, 44), (32, 38, 44), (34, 39, 45), (36, 40, 45), (38, 41, 46), (40, 42, 46), (42, 43, 47)]
    fill(cv, cheek, "M", 1)
    edge(cv, cheek, "M", 2, 3)
    for (x, y) in [(38, 29), (38, 30), (39, 29)]:
        cv.put(x, y, "M", 0)


# ============================================================================== OUTFITS
PAULDRON = [".........DDDDDDDD.........",
            "......DDDCCCCCCCCDDD......",
            "....DDCCBBBBBBBBBBCCDD....",
            "...DCCBBAAAABBBBBBBBCCD...",
            "..DCCBBBAAABBBBBBBBBBCCD..",
            ".DCCBBBBAABBBBBBBBBBBBCCD.",
            "DCCBBBBABBBBBBBBBBBBBBCCCD",
            "DDDDDDDDDDDDDDDDDDDDDDDDDD",
            ".DCCBBAAAABBBBBBBBBBBBCCD.",
            "..DCCBBAAABBBBBBBBBBBCCD..",
            "...DCCBBBBBBBBBBBBBBCCD...",
            "....DDDDDDDDDDDDDDDDDD....",
            "....DCCBBBAABBBBBBBCCD....",
            ".....DCCBBBBBBBBBBCCD.....",
            "......DDCCCCCCCCCCDD......",
            "........DDDDDDDDDD........"]
FUR_TUFT = [".PPQQ.",
            "PQQQQR",
            "PQQQRS",
            "QQQRSS",
            ".QRSS.",
            "..RS.."]


def clear_below(cv, y0=57, slots=("C", "K", "T", "S", "M", "F"), x0=0, x1=96):
    for k in [k for k, v in cv.px.items() if k[1] >= y0 and v[0] in slots and x0 <= k[0] < x1]:
        del cv.px[k]


def recolour(cv, frm, to, y0=0, y1=80):
    for k, v in list(cv.px.items()):
        if v[0] == frm and y0 <= k[1] < y1:
            cv.px[k] = (to, v[1])


def panel_from_skin(cv, slot="K", y0=61):
    """Turn the open V of skin below the neck into a garment panel."""
    for (x, y), v in list(cv.px.items()):
        if v[0] == "S" and y >= y0 and 50 <= x <= 66:
            cv.px[(x, y)] = (slot, 2 if 52 <= x <= 63 else 3)


def outfit(cv, kind):
    if kind == "cloak_collar":
        return
    if kind == "robe":
        panel_from_skin(cv, "K", 61)
        for y in range(61, 80):
            cv.put(57, y, "T", 1)
            cv.put(58, y, "T", 2)
    elif kind == "tunic_strap":
        panel_from_skin(cv, "C", 58)
        for k in [k for k, v in cv.px.items() if v[0] == "T" and k[1] >= 57]:
            del cv.px[k]
        recolour(cv, "K", "C", 57, 80)
        for i in range(34):
            x, y = 24 + i, 59 + (i * 20) // 34
            for k in range(5):
                if (x + k, y) in cv.px:
                    cv.put(x + k, y, "K", 2 if k not in (0, 4) else 3)
            cv.put(x + 1, y, "K", 1)
        for (x, y, t) in [(46, 73, 1), (47, 73, 1), (46, 74, 2), (47, 74, 2), (46, 75, 3), (47, 75, 3)]:
            cv.put(x, y, "T", t)
    elif kind == "open_leather":
        recolour(cv, "C", "K", 57, 80)
        for (x0, y0, x1, y1) in [(34, 60, 50, 79), (80, 60, 64, 79)]:
            for (x, y) in bres(x0, y0, x1, y1):
                for k in range(3):
                    if (x + k, y) in cv.px:
                        cv.put(x + k, y, "C", 1 if k == 1 else 3)
    elif kind == "fur_cloak":
        prot = lambda cur, x, y: cur[0] in ("S", "E", "L")
        left = [(24, 64), (27, 62), (30, 61), (33, 60), (36, 59), (39, 58), (42, 57), (45, 57), (48, 57)]
        right = [(66, 57), (69, 57), (72, 58), (75, 59), (78, 60), (81, 61), (84, 62), (87, 64), (90, 66)]
        for row in (0, 1):
            for (cx, cy) in left + right:
                sprite(cv, FUR_TUFT, cx - 3 + (2 if row else 0), cy - 3 + 3 * row, protect=prot)
        for (cx, cy) in [(22, 68), (26, 70), (91, 70), (87, 72)]:
            sprite(cv, FUR_TUFT, cx - 3, cy - 3, protect=prot)
    elif kind == "scarf_tunic":
        wrap = [(56, 46, 68), (57, 44, 72), (58, 43, 74), (59, 44, 74), (60, 46, 72), (61, 50, 68)]
        fill(cv, wrap, "K", 1)
        edge(cv, wrap, "K", 2, 3)
        for (y, xl, xr) in wrap[:3]:
            cv.put(xl + 2, y, "K", 0)
        tail = [(y, 66 + (y - 61) // 5, 74 + (y - 61) // 5) for y in range(61, 80)]
        fill(cv, tail, "K", 1)
        edge(cv, tail, "K", 2, 3)
        for y in range(63, 80, 4):
            cv.put(70 + (y - 61) // 5, y, "K", 0)
    elif kind == "plate":
        clear_below(cv, 57, slots=("K", "T", "S", "F"), x0=46, x1=76)
        recolour(cv, "C", "K", 57, 80)
        for k in [k for k, v in cv.px.items() if v[0] == "K" and k[1] <= 56 and k[0] < 50]:
            cv.px[k] = ("C", {1: 1, 2: 2, 3: 3}.get(cv.px[k][1], 1))
        sprite(cv, PAULDRON, 12, 56, protect=lambda cur, x, y: cur[0] in ("E", "L"))
        sprite(cv, PAULDRON, 68, 56, flip=True, protect=lambda cur, x, y: cur[0] in ("E", "L"))
        for y, xl, xr in fx.NECK:
            for x in range(xl, xr + 1):
                cv.put(x, y, "S", 2)
        gorget = [(57, 50, 64), (58, 49, 66), (59, 49, 67), (60, 49, 68), (61, 50, 68)]
        fill(cv, gorget, "M", 1)
        edge(cv, gorget, "M", 2, 3)
        for x in range(52, 62):
            cv.put(x, 57, "M", 0)
        chest = [(y, 44 + max(0, 62 - y) // 2, 70 - max(0, 62 - y) // 2) for y in range(62, 80)]
        fill(cv, chest, "M", 1)
        edge(cv, chest, "M", 2, 3)
        for y in range(63, 80):
            cv.put(57, y, "M", 3)
            cv.put(56, y, "M", 0 if y < 70 else 1)
        for x in range(46, 70):
            cv.put(x, 70, "T", 1)
            cv.put(x, 71, "T", 2)
