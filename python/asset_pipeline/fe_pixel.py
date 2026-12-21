#!/usr/bin/env python3
"""fe_pixel.py - hand-placed pixel portraits, Fire Emblem GBA conventions, no house style.

Nothing here is a lighting model or a shape mask. Every silhouette edge, band, strand and feature pixel is
listed explicitly (row spans, per-column hairlines, strand polylines, ASCII sprites) on the 96x80 mug grid,
in the same coordinates the reference was measured in (face turned right, light from the upper left).

Tone semantics learned from the reference's pixel dump:
  skin 0 lightest (most of the face) .. 6 darkest; band tones sit 2-6 px wide along contours, one pixel
  diagonal for the jaw, a 5x2 shade cluster for the nose, 1-2 px for the mouth, skin-shade strokes for brows
  hair 0 highlight streak, 1 base, 2 mid, 3 edge shade, 4 one-pixel dark strands between clumps, 5 darkest
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import colorsys
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W, H = 96, 80


# =============================================================================================== palettes
def hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb((h % 360) / 360.0, min(1, max(0, s)), min(1, max(0, v)))
    return (round(r * 255), round(g * 255), round(b * 255))


def hx(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


SKIN = {   # 7 tones each, light -> dark; pale set is the reference's own relationships
    "pale":   [hx(c) for c in ("#F7F2C8", "#F1D194", "#DEB98B", "#DBA168", "#BF8A5D", "#A57354", "#865E4A")],
    "fair":   [hx(c) for c in ("#FBE6BE", "#F2C894", "#E2AC7E", "#D08F62", "#B27250", "#935A41", "#6E4337")],
    "tan":    [hx(c) for c in ("#EDC08C", "#DCA170", "#C58558", "#AC6A45", "#8D5236", "#6D3C2B", "#4A2A22")],
    "brown":  [hx(c) for c in ("#C98E5E", "#B37448", "#985C38", "#7D472C", "#63361F", "#482517", "#30170F")],
    "deep":   [hx(c) for c in ("#9A6240", "#835030", "#6B3F26", "#55311D", "#3F2315", "#2C170E", "#1C0E08")],
}
LINE = [hx("#6B4B47"), hx("#432D40")]            # eye/lid line, darkest accent


def ramp(h, s, v, kind="hair"):
    """6 hair tones, 0 highlight .. 5 darkest. The highlight lifts value toward white without washing the colour out;
    cool hairs shadow toward blue-violet, warm hairs toward red-brown."""
    lift = 0.30 if v > 0.6 else 0.16
    vals = [v + (1 - v) * lift, v, v * 0.88, v * 0.76, v * 0.62, v * 0.50]
    sats = [s * 0.70, s, s * 1.08, s * 1.15, s * 1.22, s * 1.30]
    tgt = 245 if (45 < h < 330) else 14
    out = []
    for i in range(6):
        d = ((tgt - h + 180) % 360) - 180
        out.append(hsv(h + d * (0.04 * i), sats[i], vals[i]))
    return out


HAIR = {
    "silver": (215, .16, .97), "white": (210, .06, 1.0), "blonde": (46, .52, .98), "golden": (42, .74, .96), "copper": (20, .80, .92),
    "auburn": (14, .72, .70), "red": (6, .90, .84), "brown": (26, .56, .60), "darkbrown": (22, .52, .42), "black": (248, .30, .36),
    "grey": (225, .10, .72), "blue": (214, .52, .90), "teal": (172, .55, .78), "pink": (332, .42, .97), "purple": (272, .44, .80),
    "green": (128, .50, .74),
}
CLOTH = {
    "crimson": (358, .90, .84), "navy": (224, .66, .60), "forest": (145, .62, .48), "purple": (275, .54, .58), "teal": (178, .72, .58),
    "orange": (26, .86, .90), "cream": (42, .16, .95), "charcoal": (250, .20, .32), "gold": (44, .80, .90), "rose": (345, .56, .84),
    "brown": (26, .60, .44), "grey": (225, .12, .62), "mustard": (46, .82, .74), "maroon": (350, .76, .44), "sky": (205, .64, .84),
    "white": (215, .06, .97), "olive": (75, .56, .47), "black": (260, .22, .24), "scarlet": (5, .96, .86), "lilac": (270, .32, .84),
}
EYES = {"blue": (214, .62, .78), "green": (140, .55, .62), "brown": (26, .70, .46), "amber": (38, .85, .82), "violet": (275, .55, .64),
        "red": (355, .80, .74), "grey": (215, .20, .64), "gold": (46, .80, .86), "teal": (180, .60, .62), "hazel": (62, .50, .52)}
METAL = {"steel": (220, .10, .74), "gold": (44, .76, .92), "bronze": (28, .64, .68), "iron": (235, .18, .44), "silver": (215, .06, .88)}


def cloth_ramp(h, sat, v):
    """5 tones that stay saturated (FE cloth): light, base, mid, shade, deepest; shadows lean toward red/violet."""
    vm = [1.00, 0.88, 0.74, 0.58, 0.42]
    sm = [1.00, 1.04, 1.08, 1.12, 1.10]
    tgt = 345 if 45 < h < 330 else 5
    out = []
    for i in range(5):
        d = ((tgt - h + 180) % 360) - 180
        out.append(hsv(h + d * 0.05 * i, sat * sm[i], v * vm[i]))
    return out


def palette(P):
    sk = SKIN[P["skin"]]
    hair = ramp(*HAIR[P["hair"]])
    cl = cloth_ramp(*CLOTH[P["cloth"]])
    cl2 = cloth_ramp(*CLOTH[P.get("cloth2", "charcoal")])
    eh, es, ev = EYES[P["eyes"]]
    eye = [hsv(eh, es * .30, min(.92, ev * 1.15)), hsv(eh, es * .42, ev * .88), hsv(eh + 4, es * .55, ev * .66), hsv(eh + 10, es * .70, ev * .42)]
    tm = ramp(*METAL[P.get("trim", "gold")])[:5]
    mt = ramp(*METAL[P.get("metal", "steel")])[:5]
    lip = [hsv(358, .38, .90), hsv(354, .55, .74), hsv(350, .62, .56)]
    return {"S": sk, "H": hair, "C": cl, "K": cl2, "T": tm, "M": mt, "E": eye, "L": LINE, "P": lip}


# =============================================================================================== canvas
class Canvas:
    def __init__(self):
        self.px = {}                                   # (x, y) -> (slot, tone)

    def put(self, x, y, slot, tone):
        if 0 <= x < W and 0 <= y < H:
            self.px[(x, y)] = (slot, tone)

    def erase(self, x, y):
        self.px.pop((x, y), None)

    def row(self, y, x0, s, slot):
        """s: tone digits, '.' = skip. One pixel per character, left to right from x0."""
        for i, ch in enumerate(s):
            if ch != ".":
                self.put(x0 + i, y, slot, int(ch))

    def spans(self, rows, slot, tone):
        for y, xl, xr in rows:
            for x in range(xl, xr + 1):
                self.put(x, y, slot, tone)

    def line(self, pts, slot, tone):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for x, y in bres(x0, y0, x1, y1):
                if (x, y) in self.px:
                    self.put(x, y, slot, tone)

    def rim(self, slot, up_left=2, down_right=3):
        """Silhouette edge tones for a slot: lit top/left edge soft, bottom/right edge deeper."""
        keep = {k for k, v in self.px.items() if v[0] == slot}
        for (x, y) in keep:
            if (x, y - 1) not in keep or (x - 1, y) not in keep:
                if self.px[(x, y)][1] < up_left:
                    self.px[(x, y)] = (slot, up_left)
            if (x, y + 1) not in keep or (x + 1, y) not in keep:
                if self.px[(x, y)][1] < down_right:
                    self.px[(x, y)] = (slot, down_right)


def bres(x0, y0, x1, y1):
    pts, dx, dy = [], abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
    return pts


# =============================================================================================== FACE
# one row per y: (y, left x, right x, near-edge pattern, far-edge pattern); interior is tone 0.
# near pattern is written from the left contour inward, far pattern ends at the right contour.
FACE_OVAL = [
    (20, 52, 63, "", ""), (21, 50, 65, "1", "1"), (22, 48, 67, "11", "13"), (23, 47, 68, "11", "113"), (24, 46, 69, "21", "1135"),
    (25, 45, 70, "31", "1135"), (26, 45, 70, "41", "1135"), (27, 44, 71, "43", "1135"), (28, 44, 71, "55", "1135"), (29, 44, 71, "55", "1135"),
    (30, 44, 71, "55", "1135"), (31, 44, 71, "54", "1135"), (32, 44, 72, "32", "11135"), (33, 44, 72, "21", "11135"), (34, 44, 72, "21", "11135"),
    (35, 44, 72, "21", "11135"), (36, 44, 72, "21", "111135"), (37, 44, 72, "21", "111135"), (38, 44, 72, "21", "111135"), (39, 44, 71, "211", "111135"),
    (40, 44, 71, "211", "111135"), (41, 45, 71, "311", "111135"), (42, 45, 70, "311", "111135"), (43, 46, 70, "3111", "111135"), (44, 47, 69, "3111", "111135"),
    (45, 47, 69, "3311", "111135"), (46, 48, 68, "3311", "11135"), (47, 49, 68, "33111", "11135"), (48, 50, 67, "331111", "1135"), (49, 51, 67, "331111", "1135"),
    (50, 52, 66, "341111", "1135"), (51, 53, 66, "3411111", "1135"), (52, 54, 65, "5411111", "113"), (53, 55, 64, "56411", "13"),
    (54, 56, 63, "566", "35"), (55, 57, 62, "6666", ""), (56, 58, 61, "666", ""),
]


def draw_face(cv, rows=FACE_OVAL):
    for y, xl, xr, near, far in rows:
        for x in range(xl, xr + 1):
            cv.put(x, y, "S", 0)
        for i, ch in enumerate(near):
            cv.put(xl + i, y, "S", int(ch))
        for i, ch in enumerate(far):
            cv.put(xr - len(far) + 1 + i, y, "S", int(ch))
    # jaw diagonal and under-chin shadow, placed pixel by pixel
    for (x, y, t) in [(47, 44, 3), (48, 45, 4), (49, 46, 4), (50, 47, 4), (51, 48, 4), (52, 49, 4), (53, 50, 4), (54, 51, 4), (55, 52, 4), (56, 53, 5), (57, 54, 5)]:
        cv.put(x, y, "S", t)
    # cheek warmth on the far side and the soft temple shadow under the hairline
    for (x, y) in [(62, 41), (63, 42), (63, 43), (62, 44), (63, 45)]:
        cv.put(x, y, "S", 1)
    # chin plane: a lighter tone catching light under the lip, then the shade band below it
    for x in range(54, 60):
        cv.put(x, 53, "S", 2)
    for x in range(53, 61):
        cv.put(x, 54, "S", 1)


# =============================================================================================== SPRITES
SPR = {}


def spr(name, text, slot="S"):
    SPR[name] = (slot, [ln for ln in text.strip("\n").split("\n")])


def stamp(cv, name, x0, y0, flip=False, pal=None):
    slot, lines = SPR[name]
    for dy, ln in enumerate(lines):
        for dx, ch in enumerate(ln):
            if ch == "." or ch == " ":
                continue
            xx = x0 + (len(ln) - 1 - dx if flip else dx)
            if ch.isdigit():
                cv.put(xx, y0 + dy, slot, int(ch))
            else:
                s, t = EYE_MAP[ch]
                cv.put(xx, y0 + dy, s, t)


# eye sprite alphabet: letter -> (slot, tone)
EYE_MAP = {"d": ("L", 0), "D": ("L", 1), "e": ("E", 1), "f": ("E", 0), "g": ("E", 2), "G": ("E", 3), "c": ("S", 0), "u": ("S", 3), "w": ("S", 0), "s": ("S", 5), "t": ("S", 4)}

# near eye (left one), 5-6 wide, iris pushed right as the face looks right
spr("eye_n_normal", """
.ddd.s
dDeeg.
.D.g..
""")
spr("eye_n_big", """
.dddd.
dDfeg.
.Dgeg.
..GG..
""")
spr("eye_n_sharp", """
sddddd
.Deeg.
..DG..
""")
spr("eye_n_sleepy", """
.dddd.
.Deeg.
......
""")
spr("eye_n_droop", """
.ddds.
dDeeg.
.D.gg.
""")
spr("eye_n_closed", """
.dddd.
.tttt.
""")
spr("eye_f_normal", """
.dddd
..Deg
.....
""")
spr("eye_f_big", """
.dddd
..Deg
...Gg
""")
spr("eye_f_sharp", """
.dddds
..Deg.
...G..
""")
spr("eye_f_sleepy", """
.ddd.
..Deg
.....
""")
spr("eye_f_droop", """
.ddd.
..Deg
...gg
""")
spr("eye_f_closed", """
.ddd.
.ttt.
""")
# brows: skin-shade strokes, tones 4-5
spr("brow_n_flat", """
.45544.
""")
spr("brow_n_thick", """
.455554
..5544.
""")
spr("brow_n_arch", """
..4554.
.45....
""")
spr("brow_n_angry", """
.....54
..4554.
.45....
""")
spr("brow_n_sad", """
45.....
.5544..
...455.
""")
spr("brow_f_flat", """
.4554.
""")
spr("brow_f_thick", """
.45554
.5544.
""")
spr("brow_f_arch", """
.4554.
...54.
""")
spr("brow_f_angry", """
..45..
.5544.
54....
""")
spr("brow_f_sad", """
5.....
.4554.
...4..
""")
# nose: cluster of shade pixels at the tip plus a bridge line of tone 1 beside the far-eye socket
spr("nose_small", """
.......
.......
....3..
...134.
""")
spr("nose_long", """
.....1...
....11...
....1....
...13....
...1334..
..1356...
....5....
""")
spr("nose_broad", """
.........
....1....
....1....
...13344.
..1356654
....46...
""")
# mouths: a tone-4 dash with a lower-lip catch light, anchored at the left end of the lips
spr("mouth_closed", """
.44.
.31.
""")
spr("mouth_smile", """
4..4
.44.
.11.
""")
spr("mouth_frown", """
.44.
4..4
""")
spr("mouth_full", """
.54.
.PP.
.pp.
""")
spr("mouth_open", """
.44.
.55.
.45.
""")
spr("mouth_small", """
.4
""")
# ears (near side, turned): round and pointed
spr("ear_round", """
..131.
.13431
.15561
.15661
.14551
..141.
...1..
""")
spr("ear_pointed", """
.....3
....13
...131
..1341
.15551
.15661
.14551
..141.
""")


# =============================================================================================== HAIR
# silhouette rows (y, left, right); drawn before the face
HAIR_BACK_SPANS = [
    (5, 50, 60), (6, 46, 63), (7, 43, 65), (8, 41, 67), (9, 39, 69), (10, 37, 70), (11, 36, 71), (12, 35, 72), (13, 34, 73), (14, 33, 73),
    (15, 33, 74), (16, 32, 74), (17, 32, 75), (18, 31, 75), (19, 31, 75), (20, 31, 76), (21, 30, 76), (22, 30, 76), (23, 30, 76),
    (24, 30, 76), (25, 30, 76), (26, 30, 76), (27, 30, 76), (28, 30, 76), (29, 30, 76), (30, 30, 76), (31, 30, 76), (32, 31, 76),
    (33, 31, 76), (34, 31, 75), (35, 32, 75), (36, 32, 75), (37, 33, 75), (38, 33, 74), (39, 34, 74), (40, 34, 73), (41, 35, 72),
    (42, 35, 72), (43, 36, 46), (44, 36, 46), (45, 37, 46), (46, 37, 46), (47, 38, 46),
]
# hairline: for each x, hair covers the forehead from the dome down to this y (inclusive)
HAIRLINE = {44: 31, 45: 29, 46: 27, 47: 26, 48: 25, 49: 24, 50: 23, 51: 23, 52: 22, 53: 22, 54: 22, 55: 21, 56: 21, 57: 21, 58: 21, 59: 21, 60: 22,
            61: 22, 62: 22, 63: 23, 64: 23, 65: 24, 66: 25, 67: 26, 68: 27, 69: 29, 70: 31, 71: 33, 72: 36}
# fringe lock over the near temple, hanging past the hairline
HAIRLINE_EFFECTIVE = {}
HAIR_LOCKS = [(44, 32), (45, 33), (46, 31), (47, 30), (48, 28), (49, 27), (50, 26)]
# tone zones, hand-placed as row spans (y, left, right, tone): the big planes of the hair
HAIR_ZONES = [
    # crown highlight, a smooth swept plane (tone 0)
    (7, 48, 61, 0), (8, 46, 63, 0), (9, 44, 65, 0), (10, 43, 66, 0), (11, 42, 67, 0), (12, 42, 67, 0), (13, 42, 66, 0), (14, 43, 65, 0), (15, 44, 63, 0),
    (16, 46, 60, 0), (17, 48, 57, 0),
    # far-side highlight sliding down the right of the head
    (14, 67, 71, 0), (15, 67, 72, 0), (16, 68, 72, 0), (17, 68, 72, 0), (18, 69, 72, 0), (19, 69, 72, 0), (20, 70, 73, 0),
    # near-side mass: bands that follow the left silhouette (tone 2 outside, tone 3 deeper behind the ear)
    (19, 32, 34, 2), (20, 32, 34, 2), (21, 31, 33, 2), (22, 31, 33, 2), (23, 31, 33, 2), (24, 31, 34, 2), (25, 31, 34, 2), (26, 31, 35, 2), (27, 31, 35, 2),
    (28, 31, 36, 2), (29, 31, 36, 2), (30, 31, 36, 3), (31, 32, 37, 3), (32, 32, 37, 3), (33, 32, 38, 3), (34, 32, 38, 3), (35, 33, 39, 3), (36, 33, 39, 3),
    (37, 34, 39, 3), (38, 34, 40, 3), (39, 35, 40, 3), (40, 35, 41, 3), (41, 36, 41, 3), (42, 36, 42, 3), (43, 37, 43, 3), (44, 37, 43, 3), (45, 38, 44, 3),
    (46, 38, 44, 3), (47, 39, 44, 3),
    # shade band below the crown on the far side
    (24, 72, 75, 2), (26, 72, 75, 2), (28, 73, 75, 2), (30, 73, 75, 2), (32, 73, 75, 3), (34, 73, 75, 3), (36, 73, 74, 3), (38, 72, 74, 3), (40, 71, 72, 3),
]
STRANDS_DARK = [
    [(45, 17), (42, 21), (40, 26), (38, 31)],
    [(52, 18), (49, 22), (47, 26), (45, 29)],
    [(66, 18), (68, 22), (70, 27)],
    [(40, 36), (39, 40), (40, 44)],
    [(72, 29), (73, 33), (73, 38)],
]
STRANDS_LIGHT = [[(50, 10), (47, 13)], [(58, 11), (56, 14)], [(36, 24), (35, 28)]]


def streak(cv, strands):
    """Each dark strand is flanked by the sawtooth FE hair uses: ... 1 1 2 3 [4] 0 1 1 ... one pixel per step."""
    base = {k for k, v in cv.px.items() if v == ("H", 1)}
    for st in strands:
        for (x0, y0), (x1, y1) in zip(st, st[1:]):
            for (x, y) in bres(x0, y0, x1, y1):
                if (x, y) in cv.px and cv.px[(x, y)][0] == "H":
                    cv.put(x, y, "H", 4)
                    for dx, t in ((-1, 3), (-2, 2)):
                        if (x + dx, y) in base:
                            cv.put(x + dx, y, "H", t)
                    if (x + 1, y) in base:
                        cv.put(x + 1, y, "H", 0)


def draw_hair_back(cv):
    cv.spans(HAIR_BACK_SPANS, "H", 1)
    cv.rim("H", 2, 3)
    for y, xl, xr, t in HAIR_ZONES:
        for x in range(xl, xr + 1):
            if (x, y) in cv.px and cv.px[(x, y)][0] == "H" and cv.px[(x, y)][1] <= 1:
                cv.put(x, y, "H", t)
    for st in STRANDS_LIGHT:
        cv.line(st, "H", 0)
    streak(cv, STRANDS_DARK)


# bangs: hand-placed extra depth per column, so the hairline breaks into pointed locks instead of one smooth arc
FRINGE_TIPS = {46: 2, 47: 3, 48: 3, 49: 2, 51: 2, 52: 4, 53: 5, 54: 4, 55: 2, 57: 2, 58: 3, 59: 4, 60: 3, 61: 1, 63: 1, 64: 3, 65: 4, 66: 3, 67: 2, 69: 2, 70: 3, 71: 2}
FLYAWAYS = [(44, 7), (45, 6), (52, 4), (53, 3), (58, 4), (59, 3), (65, 6), (66, 6), (72, 11), (73, 12), (38, 10), (37, 11), (33, 17), (32, 18), (31, 24)]


def draw_hair_front(cv, tips=None):
    tips = FRINGE_TIPS if tips is None else tips
    for x, yb0 in HAIRLINE.items():
        yb = yb0 + tips.get(x, 0)
        top = 6
        for y in range(top, yb + 1):
            if (x, y) in cv.px and cv.px[(x, y)][0] == "H":
                continue
            cv.put(x, y, "H", 1)
        # the tip of each lock: lighter on its lit side, darker at the very point
        if tips.get(x, 0) >= 3:
            cv.put(x, yb, "H", 3)
            cv.put(x, yb - 1, "H", 2)
            cv.put(x - 1, yb0 + 1, "H", 0) if x > 45 else None
        HAIRLINE_EFFECTIVE[x] = yb
    for (x, y) in FLYAWAYS:
        if tips is FRINGE_TIPS:
            cv.put(x, y, "H", 2)
    for (x, y) in HAIR_LOCKS:
        cv.put(x, y, "H", 1)
    for x, yb in HAIRLINE_EFFECTIVE.items():            # bottom edge of the fringe: shade, then a dark line against skin
        cv.put(x, yb, "H", 3 if x % 3 else 4)
    for st in STRANDS_LIGHT:
        cv.line(st, "H", 0)
    streak(cv, STRANDS_DARK)


# =============================================================================================== BODY
CLOAK_L = [(57, 28, 38), (58, 22, 42), (59, 18, 44), (60, 14, 45), (61, 11, 45), (62, 9, 45), (63, 8, 45), (64, 7, 45)] + [(y, 6, 45) for y in range(65, 80)]
CLOAK_R = [(57, 66, 76), (58, 64, 82), (59, 63, 86), (60, 63, 89), (61, 63, 91), (62, 63, 93), (63, 63, 94), (64, 63, 95)] + [(y, 63, 95) for y in range(65, 80)]
CLOAK_ZONES = [
    # lit crowns of both shoulders (tone 0)
    (59, 20, 36, 0), (60, 16, 38, 0), (61, 14, 38, 0), (62, 12, 36, 0), (63, 11, 33, 0), (64, 10, 30, 0), (65, 10, 26, 0),
    (58, 66, 78, 0), (59, 66, 82, 0), (60, 66, 84, 0), (61, 67, 84, 0), (62, 68, 82, 0), (63, 70, 80, 0),
    # darker lower planes (tone 2) and the shadow under the arm / next to the collar (tone 3)
    (70, 6, 40, 2), (71, 6, 42, 2), (72, 6, 43, 2), (73, 6, 44, 2), (74, 6, 44, 2), (75, 6, 45, 2), (76, 6, 45, 2), (77, 6, 45, 2), (78, 6, 45, 2), (79, 6, 45, 2),
    (68, 66, 95, 2), (69, 66, 95, 2), (70, 66, 95, 2), (71, 66, 95, 2), (72, 66, 95, 2), (73, 66, 95, 2), (74, 66, 95, 2), (75, 66, 95, 2), (76, 66, 95, 2), (77, 66, 95, 2), (78, 66, 95, 2), (79, 66, 95, 2),
    (62, 38, 45, 3), (63, 40, 45, 3), (64, 41, 45, 3), (65, 42, 45, 3), (66, 42, 45, 3), (67, 42, 45, 3), (68, 42, 45, 3), (69, 42, 45, 3), (70, 42, 45, 3),
    (62, 63, 66, 3), (63, 63, 67, 3), (64, 63, 68, 3), (65, 63, 68, 3), (66, 63, 68, 3), (67, 63, 68, 3), (68, 63, 68, 3),
]
CREASES = [[(12, 68), (18, 66), (26, 66), (34, 68)], [(72, 66), (78, 65), (86, 66), (92, 68)], [(16, 75), (26, 72), (36, 73)]]
FOLDS_L, FOLDS_R = [], []
COLLAR_BACK = [(45, 35, 42), (46, 34, 45), (47, 34, 46), (48, 34, 47), (49, 35, 48), (50, 35, 49), (51, 36, 50), (52, 36, 51), (53, 37, 52), (54, 37, 52),
               (55, 38, 53), (56, 38, 54), (57, 38, 55), (58, 38, 56), (59, 38, 58), (60, 38, 60), (61, 38, 62)]
COLLAR_FRONT = [(58, 64, 67), (59, 63, 70), (60, 63, 72), (61, 64, 73), (62, 65, 74), (63, 66, 74), (64, 67, 74), (65, 68, 73), (66, 69, 72), (67, 70, 72)]
CHEST_V = [(57, 53, 62), (58, 52, 62), (59, 51, 62), (60, 51, 63), (61, 51, 63), (62, 52, 64), (63, 52, 64), (64, 53, 64), (65, 53, 65), (66, 54, 66),
           (67, 54, 67), (68, 55, 67), (69, 55, 66), (70, 56, 66), (71, 56, 65), (72, 57, 64), (73, 58, 63)]
NECK = [(52, 53, 62), (53, 53, 63), (54, 54, 63), (55, 54, 63), (56, 54, 63), (57, 55, 63), (58, 55, 62), (59, 56, 62), (60, 56, 61)]


def draw_neck_and_clothes(cv):
    cv.spans(COLLAR_BACK, "K", 1)
    cv.spans(CLOAK_L, "C", 1)
    cv.spans(CLOAK_R, "C", 1)
    for y, xl, xr, t in CLOAK_ZONES:
        for x in range(xl, xr + 1):
            if (x, y) in cv.px and cv.px[(x, y)][0] == "C":
                cv.put(x, y, "C", t)
    cv.rim("C", 2, 3)
    for f in CREASES:                                   # a crease: dark line with a light pixel above it
        for (x0, y0), (x1, y1) in zip(f, f[1:]):
            for (x, y) in bres(x0, y0, x1, y1):
                if (x, y) in cv.px and cv.px[(x, y)][0] == "C":
                    cv.put(x, y, "C", 3)
                    if (x, y - 1) in cv.px and cv.px[(x, y - 1)][0] == "C" and cv.px[(x, y - 1)][1] >= 1:
                        cv.put(x, y - 1, "C", 0)
    for y, xl, xr in NECK:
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
    # body under the open neckline: dark tunic fills below the chest V
    cv.spans([(y, 46, 74) for y in range(66, 80)], "K", 2)
    cv.spans(CHEST_V, "S", 2)
    for y, xl, xr in CHEST_V:                           # chest planes: warmer light centre, shade on the near edge
        cv.put(xl, y, "S", 4)
        cv.put(xl + 1, y, "S", 3)
        if xr - xl > 4:
            cv.put(xr, y, "S", 3)
    cv.spans(COLLAR_FRONT, "K", 1)
    cv.rim("K", 2, 3)
    # gold trim hand-stepped along the neckline edges and a small pendant, one pixel at a time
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


def build(P):
    cv = Canvas()
    draw_hair_back(cv)
    draw_neck_and_clothes(cv)
    draw_face(cv)
    ex, ey = 49, 30
    stamp(cv, "ear_round", 38, 29)
    stamp(cv, "eye_n_big", ex + 1, ey + 1)
    stamp(cv, "eye_f_big", 63, 32)
    stamp(cv, "brow_n_arch", 49, 28)
    stamp(cv, "brow_f_arch", 63, 29)
    stamp(cv, "nose_small", 55, 38)
    stamp(cv, "mouth_closed", 57, 49)
    draw_hair_front(cv)
    return cv


# =============================================================================================== render
def render(cv, pal, bg=(62, 54, 80)):
    im = Image.new("RGB", (W, H), bg)
    px = im.load()
    for (x, y), (slot, tone) in cv.px.items():
        ramp_ = pal[slot]
        px[x, y] = ramp_[max(0, min(tone, len(ramp_) - 1))]
    return im


def gridded(im, k=10, crop=None, step=5):
    if crop:
        im = im.crop(crop)
    x0, y0 = (crop[0], crop[1]) if crop else (0, 0)
    big = im.resize((im.width * k, im.height * k), Image.NEAREST)
    d = ImageDraw.Draw(big)
    for x in range(im.width):
        gx = x + x0
        if gx % step == 0:
            d.line([(x * k, 0), (x * k, big.height)], fill=(255, 255, 0) if gx % 10 == 0 else (110, 110, 110), width=1)
            if gx % 10 == 0:
                d.text((x * k + 2, 2), str(gx), fill=(255, 255, 0))
    for y in range(im.height):
        gy = y + y0
        if gy % step == 0:
            d.line([(0, y * k), (big.width, y * k)], fill=(255, 255, 0) if gy % 10 == 0 else (110, 110, 110), width=1)
            if gy % 10 == 0:
                d.text((2, y * k + 2), str(gy), fill=(255, 255, 0))
    return big


DEFAULT = dict(skin="pale", hair="silver", eyes="blue", cloth="crimson", cloth2="charcoal", trim="gold", metal="steel")

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("fe_pixel_test.png")
    P = dict(DEFAULT)
    im = render(build(P), palette(P))
    crop = (14, 2, 82, 70)
    mine = gridded(im, 9, crop)
    save_png(mine, out)
    print("written", out, mine.size)
