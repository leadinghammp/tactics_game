#!/usr/bin/env python3
"""bt_paint.py - paints a character spec over the layered templates (bt_core / bt_heads): costume per limb, hair and cloth with
secondary motion, weapons and shields, effects, hit flashes. Every part is its own layer; all colours are master-palette colours."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

import bt_cast
import bt_core as core
import bt_heads as heads
import bt_pixelfx as pixelfx
import bt_looks as looks
import rig3d
import bt_style as st
import fe_weapons as fw
from bt_core import CW, CH, GROUND, add, sub, vec, ang_of, capsule, disc, polygon


def _h(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


def _r(a, b, c, d):
    return [_h(a), _h(b), _h(c), _h(d)]


INK = _h("#221C33")
# materials: lit, base, shade, deep (every colour is in graphics/master_palette.json)
M = {
    "pale": _r("#FFF0E1", "#E8B48C", "#DB8773", "#9D4E42"), "fair": _r("#E8B48C", "#BD8F68", "#A66A48", "#864130"),
    "tan": _r("#BD8F68", "#A66A48", "#8A5A34", "#5E2337"), "brownskin": _r("#A66A48", "#8A5A34", "#864130", "#571B2C"),
    "deepskin": _r("#8A5A34", "#864130", "#571B2C", "#42183D"),
    "royal": _r("#3E86C8", "#2C6BC2", "#1B4DBC", "#1E3381"), "navy": _r("#3E86C8", "#1B4DBC", "#1E3381", "#221C33"),
    "teal": _r("#52B6A2", "#33826D", "#24625F", "#1F4148"), "forest": _r("#78C97E", "#4E9E78", "#33826D", "#1F4148"),
    "moss": _r("#4E9E78", "#33826D", "#24625F", "#1F4148"), "green": _r("#78C97E", "#4E9E78", "#33826D", "#24625F"),
    "crimson": _r("#E2603E", "#C32649", "#92323C", "#5E2337"), "red": _r("#CE4546", "#92323C", "#7F292D", "#571B2C"),
    "rust": _r("#CF5F4B", "#9D4E42", "#7F292D", "#42183D"), "leather": _r("#DB8F56", "#9F7950", "#8A5A34", "#42183D"),
    "darkleather": _r("#9F7950", "#8A5A34", "#571B2C", "#221C33"), "sand": _r("#E8B48C", "#BD8F68", "#9F7950", "#8A5A34"),
    "hide": _r("#8A5A34", "#571B2C", "#42183D", "#221C33"),
    "saffron": _r("#FFF6DF", "#E7BE5E", "#DB8F56", "#864130"), "gold": _r("#FFF6DF", "#E7BE5E", "#DB8F56", "#9F7950"),
    "brass": _r("#E7BE5E", "#DB8F56", "#9F7950", "#8A5A34"), "cream": _r("#FFF6DF", "#F4ECDF", "#D6CEC6", "#7C757D"),
    "white": _r("#F4ECDF", "#D6CEC6", "#9A9395", "#5E5764"), "sky": _r("#E4FFEC", "#9FD6CC", "#79AEAE", "#5E838B"),
    "plum": _r("#A95C69", "#8A2C65", "#6C2059", "#42183D"), "violet": _r("#944068", "#6C2059", "#42183D", "#221C33"),
    "charcoal": _r("#7A8696", "#4C5163", "#353743", "#221C33"), "slate": _r("#97B1AD", "#7A8696", "#4C5163", "#353743"),
    "steel": _r("#E4FFEC", "#97B1AD", "#626C7E", "#353743"), "silver": _r("#F4ECDF", "#B8B1AE", "#7A8696", "#4C5163"),
    "darksteel": _r("#97B1AD", "#626C7E", "#4C5163", "#353743"), "bluesteel": _r("#9FD6CC", "#7A8696", "#4C5163", "#353743"),
    "ice": _r("#E4FFEC", "#97B1AD", "#7A8696", "#5E838B"), "wood": _r("#DB8F56", "#9F7950", "#864130", "#42183D"),
    "h_copper": _r("#E48D60", "#E2603E", "#92323C", "#571B2C"), "h_auburn": _r("#CF5F4B", "#864130", "#7F292D", "#571B2C"),
    "h_brown": _r("#9F7950", "#8A5A34", "#864130", "#571B2C"), "h_darkred": _r("#9D4E42", "#7F292D", "#571B2C", "#42183D"),
    "h_chestnut": _r("#DB8F56", "#8A5A34", "#864130", "#571B2C"), "h_black": _r("#5E5764", "#353743", "#221C33", "#221C33"),
    "h_blond": _r("#FFF6DF", "#E7BE5E", "#DB8F56", "#8A5A34"), "h_teal": _r("#9FD6CC", "#52B6A2", "#33826D", "#1F4148"),
    "h_white": _r("#F4ECDF", "#D6CEC6", "#9A9395", "#5E5764"), "h_ice": _r("#FFF0E1", "#F4ECDF", "#B8B1AE", "#7C757D"),
    "h_grey": _r("#D6CEC6", "#9A9395", "#7C757D", "#403A4C"), "h_red": _r("#E48D60", "#CE4546", "#92323C", "#571B2C"),
    "fx": _r("#FFF0E1", "#F4ECDF", "#D6CEC6", "#B8B1AE"), "fx_gold": _r("#FFF6DF", "#E7BE5E", "#DB8F56", "#CF5F4B"),
    "fx_arcane": _r("#F4ECDF", "#A95C69", "#944068", "#6C2059"), "fx_blue": _r("#E4FFEC", "#52B6A2", "#3E86C8", "#1B4DBC"),
    "fx_ice": _r("#FFF0E1", "#E4FFEC", "#9FD6CC", "#79AEAE"), "fx_green": _r("#E4FFEC", "#78C97E", "#4E9E78", "#24625F"),
    "dust": _r("#D6CEC6", "#B8B1AE", "#9A9395", "#7C757D"),
}
LAW = st.Law(M)
mat = st.mat

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ------------------------------------------------------------------------------------------------------ weapons (own templates)
def _register():
    row, disc_, reg = fw.row, fw.disc, fw.reg

    def blade(D, x0, x1, ys, codes, tip):
        for x in range(x0, x1 + 1):
            for y, c in zip(ys, codes):
                D[(x, y)] = c
        for x, y, c in tip:
            D[(x, y)] = c

    D = {(0, 0): "t", (0, 1): "u"}
    row(D, 1, 3, 0, "w"), row(D, 1, 3, 1, "x")
    for y in range(-2, 4):
        D[(4, y)] = "t" if y < 2 else "u"
    D[(5, -2)] = "u"; D[(5, 3)] = "u"
    blade(D, 5, 17, (0, 1), "ac", [(18, 0, "a"), (19, 0, "a")])
    reg("rapier", D, [(2.0, 0.5)], 20)

    D = {(0, 0): "t", (0, 1): "u"}
    row(D, 1, 6, 0, "w"), row(D, 1, 6, 1, "x")
    for y in range(-3, 5):
        D[(7, y)] = "t" if y < 2 else "u"
    blade(D, 8, 19, (-1, 0, 1, 2), "abbc", [(20, -1, "a"), (20, 0, "a"), (20, 1, "c"), (21, 0, "a"), (22, 0, "a")])
    reg("longsword", D, [(5.0, 0.5)], 23, two_handed=True)

    D = {}
    row(D, 0, 3, 0, "w"), row(D, 0, 3, 1, "x")
    for x, y in ((4, -1), (4, 0), (4, 1), (4, 2), (4, 3), (3, 3), (2, 3), (1, 3)):
        D[(x, y)] = "t"
    for x, ys in ((5, (0, 1)), (6, (-1, 0, 1)), (7, (-1, 0, 1)), (8, (-1, 0, 1)), (9, (-1, 0, 1)), (10, (-2, -1, 0, 1)), (11, (-2, -1, 0, 1)),
                  (12, (-2, -1, 0)), (13, (-3, -2, -1, 0)), (14, (-3, -2, -1)), (15, (-3, -2)), (16, (-3,))):
        for y in ys:
            D[(x, y)] = "a" if y == min(ys) else ("c" if y == max(ys) else "b")
    reg("cutlass", D, [(1.5, 0.5)], 17)

    D = {}
    row(D, 0, 30, 0, "w"), row(D, 0, 30, 1, "x")
    for y, (xa, xb) in {-6: (25, 27), -5: (23, 28), -4: (23, 29), -3: (24, 29), -2: (25, 28), -1: (25, 27)}.items():
        for x in range(xa, xb + 1):
            D[(x, y)] = "a" if y <= -5 or x == xb else ("b" if y <= -3 else "c")
    for x, y in ((25, 2), (26, 2), (26, 3), (27, 4)):
        D[(x, y)] = "c"
    for x, ys in ((31, (0, 1)), (32, (-1, 0, 1, 2)), (33, (0, 1)), (34, (0, 1)), (35, (0,)), (36, (0,))):
        for y in ys:
            D[(x, y)] = "a" if y <= 0 else "c"
    D[(24, 0)] = "t"; D[(24, 1)] = "u"
    reg("halberd", D, [(11.0, 0.5)], 37, two_handed=True)

    D = {}
    row(D, 0, 32, 0, "w"), row(D, 0, 32, 1, "x")
    for x in (0, 1, 2, 30, 31, 32):
        D[(x, 0)] = "a"; D[(x, 1)] = "c"
    for x in (12, 13, 20, 21):
        D[(x, 0)] = "r"; D[(x, 1)] = "s"
    reg("qstaff", D, [(13.0, 0.5)], 32, two_handed=True)

    D = {}
    row(D, 0, 20, 0, "w"), row(D, 0, 20, 1, "x")
    for y, (xa, xb) in {-7: (15, 17), -6: (14, 19), -5: (13, 19), -4: (14, 20), -3: (15, 20), -2: (16, 19), -1: (16, 18), 2: (16, 18), 3: (16, 18),
                        4: (15, 19), 5: (16, 17)}.items():
        for x in range(xa, xb + 1):
            D[(x, y)] = "a" if (y <= -6 or x == xb) else ("c" if (y >= 4 or x == xa) else "b")
    D[(21, 0)] = "a"; D[(22, 0)] = "a"
    reg("battleaxe", D, [(4.0, 0.5)], 21, two_handed=True)

    D = {}
    row(D, 0, 27, 0, "w"), row(D, 0, 27, 1, "x")
    for x in range(26, 35):
        D[(x, 0)] = "t"; D[(x, 1)] = "u"
    for y in range(-3, 5):
        D[(30, y)] = "t"; D[(31, y)] = "u"
    reg("crossstaff", D, [(12.0, 0.5)], 35)

    D = {}
    row(D, 0, 26, 0, "w"), row(D, 0, 26, 1, "x")
    disc_(D, 28.0, -0.5, 2.8, ("w", "w", "x"))
    for x, y in ((29, -4), (30, -4), (31, -3), (20, -1), (13, 2)):
        D[(x, y)] = "w"
    D[(28, 0)] = "e"; D[(28, -1)] = "e"
    reg("knotstaff", D, [(14.0, 0.5)], 31)

    D = {}
    row(D, 0, 2, 0, "w"), row(D, 0, 2, 1, "x")
    for y in range(-1, 3):
        D[(3, y)] = "t"
    blade(D, 4, 7, (0, 1), "ac", [(8, 0, "a"), (9, 0, "a")])
    reg("knife", D, [(1.0, 0.5)], 10)


if "rapier" not in fw.WEAPONS:
    _register()

# weapon: default carry angle, far-hand offset along the weapon (two-handed), gem material
CARRY = {"sword": -40, "rapier": -15, "longsword": -50, "cutlass": -35, "halberd": -75, "spear": -60, "qstaff": -35, "battleaxe": -65,
         "crossstaff": -86, "knotstaff": -84, "staff": -86, "dagger": 35, "knife": 40, "bow": 0}
FAR_OFF = {"longsword": -3.6, "halberd": 8.0, "qstaff": -9.0, "battleaxe": 7.0}

SHIELDS = {
    "kite": ["..aaaaaaa..", ".abbbbbbbc.", "abbbbtbbbbc", "abbbbtbbbbc", "abttttttbbc", "abbbbtbbbbc", "abbbbtbbbbc", "abbbbtbbbbc", ".abbbtbbbc.",
             ".abbbbbbbc.", "..abbbbbc..", "...abbbc...", "....abc....", ".....c....."],
    "heater": [".aaaaaaa.", "abbbbbbbc", "abbtttbbc", "abtbbbtbc", "abbtttbbc", "abbbtbbbc", ".abbbbbc.", "..abbbc..", "...abc...", "....c...."],
    "round": ["...aaaa...", ".aabbbbaa.", ".abbbbbbc.", "abbbttbbbc", "abbtaattbc", "abbtattbbc", "abbbttbbbc", ".abbbbbbc.", ".ccbbbbcc.",
              "...cccc..."],
}


def paint_codes(cells, mat, trim="gold"):
    out = {}
    for p, ch in cells.items():
        if ch == "t":
            out[p] = M[trim][1]
        else:
            out[p] = M[mat][{"a": 0, "b": 1, "c": 2, "d": 3}[ch]]
    return out


# kind: grip start, blade end, blade width, half guard
BLADES = {"sword": (-4, 17, 2, 2.6), "longsword": (-6, 20, 3, 3.2), "rapier": (-3, 18, 2, 2.2), "dagger": (-3, 9, 2, 1.8),
          "knife": (-2, 7, 2, 1.4)}
# kind: shaft from / to (relative to the grip); the head is the template's pixels from x = HEADS[kind]
SHAFTS = {"spear": (-20, 16), "halberd": (-20, 13), "battleaxe": (-4, 10), "staff": (-17, 18), "crossstaff": (-18, 15), "knotstaff": (-18, 12),
          "qstaff": (-18, 19)}
HEADS = {"spear": 25, "halberd": 23, "battleaxe": 13, "staff": 27, "crossstaff": 26, "knotstaff": 25}
for _k, _x in HEADS.items():
    if _k + "_head" not in fw.WEAPONS:
        _w = fw.WEAPONS[_k]
        fw.WEAPONS[_k + "_head"] = dict(_w, px={p: c for p, c in _w["px"].items() if p[0] >= _x})
EDGED = ("halberd_head", "battleaxe_head", "cutlass")                   # these have a cutting side
for _k in EDGED:
    if _k + "_m" not in fw.WEAPONS:
        _w = fw.WEAPONS[_k]
        fw.WEAPONS[_k + "_m"] = dict(_w, px={(x, 1 - y): c for (x, y), c in _w["px"].items()})


def snapped(angle):
    return st.step_angle(st.snap_step(angle))


def weapon_pixels(spec, kind, hand, angle, lead=False):
    """Blades and shafts are drawn as clean-slope lines (equal runs, lit edge / shade edge); heads and curved blades come from templates."""
    scale = spec.get("wscale", 1.0)
    step = st.snap_step(angle)
    angle = st.step_angle(step)
    metal, trim, wood = M[spec.get("wmetal", "steel")], M[spec.get("wtrim", "gold")], M[spec.get("wwood", "wood")]
    maps = {"M": metal, "T": trim, "B": wood, "C": M[spec.get("waccent", "crimson")], "E": M[spec.get("gem", "fx_blue")], "K": M["darkleather"]}
    sx, sy = st.side(step)
    px = {}

    def put(pts, colour, off=0):
        for x, y in pts:
            px[(x + sx * off, y + sy * off)] = colour

    def template(name):
        if lead and name in EDGED:
            name += "_m"
        part, an = fw.place(name, hand, angle, scale)
        for p, (slot, tone) in part.px.items():
            px[p] = maps[slot][min(3, tone)]
        return an

    tip = add(hand, vec(angle, 18 * scale))
    if kind in BLADES:
        back, end, width, guard = BLADES[kind]
        back, end = back * scale, end * scale
        put(st.run(hand, step, back, 1), M["darkleather"][1])
        put(st.run(hand, step, back, 1), M["darkleather"][2], 1)
        put(st.run(hand, step, back - 1.5, back - 0.5), trim[1])
        put(st.run(hand, step, back - 1.5, back - 0.5), trim[2], 1)
        body = end if kind != "rapier" else 3 + (end - 3) * 0.7
        if width == 3:
            put(st.run(hand, step, 3, end - 1), metal[0], -1)
        put(st.run(hand, step, 3, end), metal[0] if width == 2 else metal[1])
        put(st.run(hand, step, 3, body - (1 if width == 2 else 0)), metal[2], 1)
        put(st.run(hand, step, end, end + 1.5), metal[0])
        centre = add(hand, vec(angle, 2.2))
        cross = st.snap_step(angle + 90)
        put(st.run(centre, cross, -guard, guard), trim[1])
        put(st.run(centre, cross, -guard, -guard + 0.5), trim[2])
        tip = add(hand, vec(angle, end + 1.5))
    elif kind in SHAFTS:
        a, b = SHAFTS[kind]
        if spec.get("post"):                                      # standing on its butt: the shaft runs down to the ground
            a = -(GROUND - 0.5 - hand[1]) / (max(0.8, abs(math.sin(math.radians(angle)))) * scale)
        put(st.run(hand, step, a * scale, b * scale), wood[1])
        put(st.run(hand, step, a * scale, b * scale), wood[2], 1)
        if kind == "qstaff":
            for s0, s1 in ((a, a + 2.5), (b - 2.5, b)):
                put(st.run(hand, step, s0, s1), metal[0])
                put(st.run(hand, step, s0, s1), metal[2], 1)
            put(st.run(hand, step, -2, 2), M[spec.get("waccent", "crimson")][1])
            tip = add(hand, vec(angle, b))
        else:
            template(kind + "_head")
            mid = {"staff": 20, "crossstaff": 19, "knotstaff": 14}.get(kind)
            tip = add(hand, vec(angle, (mid if mid else b + 4) * scale))
    else:
        tip = template(kind)["tip"]
    return px, tip


def grounded(spec, kind, hand, angle):
    """The angle, raised just enough that the far end of the weapon stays above the ground (a slam rests its head on it)."""
    if kind in BLADES:
        reach = BLADES[kind][1] + 1.0
    elif kind in SHAFTS:
        reach = {"spear": 22.0, "halberd": 24.0, "battleaxe": 17.0, "qstaff": 19.0}.get(kind, 18.0)
    else:
        reach = 16.0
    reach *= spec.get("wscale", 1.0)
    drop = GROUND - 3.0 - hand[1]
    s_, c_ = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    if s_ <= 0 or s_ * reach <= drop:
        return angle
    lift = math.degrees(math.asin(max(-1.0, min(1.0, drop / reach))))
    return lift if c_ >= 0 else 180.0 - lift


def bow_pixels(spec, hand, angle, nock_at, draw, arrow):
    """A bow held at `hand`, aimed along `angle`. The string runs tip - nock - tip; nock_at is the drawing hand."""
    level = int(max(0.0, min(1.0, draw)) * 3 + 0.5)                   # the limbs bend in four steps, not smoothly
    ln = spec.get("bow_len", 24) / 2.0 - 0.6 * level
    d, n = vec(angle), vec(angle + 90)
    curve = 3.6 + 0.4 * level
    bend = (0.0, 1.0, 2.2, 3.4)[level]                                # how far the tips come back toward the archer
    pts = []
    for i in range(9):
        t = -1 + i / 4.0
        off = curve * (1 - t * t) - curve * 0.75 - bend * t * t
        pts.append((hand[0] + n[0] * t * ln + d[0] * off, hand[1] + n[1] * t * ln + d[1] * off))
    limb = capsule(pts, [0.75] + [1.05] * 7 + [0.75])
    ramp = M[spec.get("wwood", "wood")]
    px = {p: ramp[0 if v > 0 else 2] for p, (u, v) in limb.items()}
    grip = disc(hand, 1.3, 1.8)
    for p in grip:
        px[p] = M["darkleather"][1]
    line = {}
    top, bot = pts[0], pts[-1]
    mid = nock_at if draw > 0.05 else ((top[0] + bot[0]) / 2, (top[1] + bot[1]) / 2)
    for a, b in ((top, mid), (mid, bot)):
        for p in fw_line(a, b):
            if p not in px:
                line[p] = M["white"][1]
    if arrow:
        a0 = mid
        a1 = (hand[0] + d[0] * 6, hand[1] + d[1] * 6)
        line.update(arrow_pixels(a0, a1))
    return px, line, (hand[0] + d[0] * 5, hand[1] + d[1] * 5)


def fw_line(a, b):
    x0, y0, x1, y1 = int(a[0]), int(a[1]), int(b[0]), int(b[1])
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n))) for i in range(n + 1)]


def arrow_pixels(tail, head):
    out = {p: M["wood"][0] for p in fw_line(tail, head)}
    ang = ang_of(tail, head)
    for k in (150, -150):
        for p in fw_line(head, add(head, vec(ang + k, 2.4))):
            out[p] = M["silver"][0]
        for p in fw_line(add(tail, vec(ang, 1.0)), add(tail, vec(ang + k, 2.2))):
            out[p] = M["white"][0]
    return out


# ------------------------------------------------------------------------------------------------------ cloth with secondary motion
CALM = [1.0]          # wave strength of everything loose; the idle loop turns it down


def flow(start, length, rest, phase, vel=(0.0, 0.0), wave=1.0, drag=0.13, n=10, floor=GROUND - 1.0):
    """The spine of anything loose: it leaves `start` toward `rest` degrees, bends away from the motion more and more toward
    its free end, and carries one travelling wave."""
    pts = [start]
    x, y = start
    dx0, dy0 = vec(rest)
    for i in range(1, n + 1):
        t = i / float(n)
        dx = dx0 - vel[0] * drag * (0.35 + 0.9 * t)
        dy = dy0 - vel[1] * drag * (0.35 + 0.9 * t)
        m = math.hypot(dx, dy) or 1.0
        dx, dy = dx / m, dy / m
        sw = math.sin(phase - t * 3.8) * wave * CALM[0] * 0.30 * (0.3 + t)
        dx, dy = dx - dy * sw, dy + dx * sw
        m = math.hypot(dx, dy) or 1.0
        x += dx / m * length / n
        y = min(floor, y + dy / m * length / n)
        pts.append((x, y))
    return pts


def strand(pts, width, tip=0.55, swell=0.35):
    """A tapered lock along a spine: thin where it is tied, swelling, then drawn out to a point."""
    n = len(pts) - 1
    radii = []
    for i in range(n + 1):
        t = i / float(n)
        radii.append(max(tip, width * (1.0 - swell + swell * math.sin(math.pi * min(1.0, t * 0.85 + 0.12))) * (1.0 - t ** 2.6)))
    return capsule(pts, radii)


def lock_px(cells, name, bias=0, split=True):
    """Colour a strand: the underside one tone darker so it reads as a round, flowing form."""
    return {p: mat(name, bias, st.form(v, 0.30, -0.30) if split else 0) for p, (u, v) in cells.items()}


def lifted(rest, lift, front=False):
    """The resting direction of anything loose, swung up (and back) by `lift` 0..1 while the figure is falling."""
    target = 150.0 if front else 232.0                     # a front lock only swings back, so it never crosses the face
    return rest + (target - rest) * 0.85 * lift


def ruffle(hair, mat_name):
    """Short hair with nothing to stream: two tufts stand up at the back of the head."""
    if not hair:
        return {}
    xs = [x for x, _ in hair]
    left, right = min(xs), max(xs)
    tops = {}
    for x, y in hair:
        tops[x] = min(y, tops.get(x, y))
    out = {}
    for start, height in ((left + 1, 2), (left + 4, 3)):
        for k in (0, 1):
            x = start + k
            if x in tops and x < (left + right) / 2 + 2:
                for h in range(1, height + 1 - k):
                    out[(x - (h > 1), tops[x] - h)] = mat(mat_name, 0)
    return out


def hair_tails(spec, cut, neck, angle, phase, vel, lift=0.0):
    """The moving parts of a haircut -> (pixels behind the body, pixels in front of it)."""
    back, front = {}, {}
    name = spec["hair"][1]
    for t in cut.get("tails", []):
        a = heads.anchor(neck, angle, t["at"])
        kind = t["kind"]
        if kind == "tail":
            pts = flow(a, t["length"] * core.shape()["t"], lifted(t["rest"], lift), phase + t.get("phase", 0.0), vel, t.get("wave", 1.2), 0.15)
            if t.get("fork"):
                q = flow(a, t["length"] * 0.72 * core.shape()["t"], lifted(t["rest"] - 26, lift), phase + t.get("phase", 0.0) + 1.7, vel, t.get("wave", 1.2), 0.15)
                back.update(lock_px(strand(q, t["width"] * 0.62), name, 1, False))
            back.update(lock_px(strand(pts, t["width"]), name))
            if t.get("tie"):
                for q in disc(pts[3], t["width"] * 0.62, 1.0):
                    back[q] = M[t["tie"]][1]
        elif kind == "sheet":
            wide = flow(a, t["length"] * core.shape()["t"], lifted(96, lift), phase, vel, 0.7, 0.10)
            px = lock_px(strand(wide, t["width"] / 2.0, 0.7, 0.30), name)
            inner = flow(add(a, (-0.6, 1.0)), t["length"] * 0.82 * core.shape()["t"], lifted(92, lift), phase + 0.9, vel, 0.8, 0.10)
            for q, (u, v) in capsule(inner, [0.55] * len(inner)).items():
                if q in px and 0.2 < u < 0.9:
                    px[q] = mat(name, 1)
            back.update(px)
        elif kind in ("braid", "lock"):
            pts = flow(a, t["length"] * core.shape()["t"], lifted(t.get("rest", 92), lift, t.get("front")), phase + 0.5, vel,
                       t.get("wave", 0.55 if kind == "braid" else 1.0), 0.09)
            out = front if t.get("front") else back
            if kind == "braid":
                cells = capsule(pts, [t["width"] * (1.0 if i % 2 else 0.8) * (1.0 - 0.4 * i / len(pts)) for i in range(len(pts))])
                for q, (u, v) in cells.items():
                    twist = int(u * 7) % 2 and v < 0.35 and u < 0.85                  # a notch where each twist crosses
                    out[q] = mat(name, 0, 1 if twist else st.form(v, 0.35, -0.35))
                if t.get("tie"):
                    knot = pts[-2]
                    ix, iy = int(knot[0]), int(knot[1])
                    for q, c in (((ix, iy), 0), ((ix + 1, iy), 1), ((ix, iy + 1), 2), ((ix + 1, iy + 1), 2)):
                        out[q] = M[t["tie"]][c]
            else:
                out.update(lock_px(strand(pts, t["width"], 0.5, 0.25), name, 0, False))
    return back, front


def sheen(hair, face):
    """Structure for a hair mass: a broken highlight band following the crown, and shadow along the fringe and the low back.
    Only base letters change, so hand-placed curls and partings stay."""
    if not hair:
        return hair
    xs = [x for x, _ in hair]
    ys = [y for _, y in hair]
    x0, wide = min(xs), max(1, max(xs) - min(xs))
    y0, high = min(ys), max(1, max(ys) - min(ys))
    out = dict(hair)
    for (x, y), ch in hair.items():
        if ch != "b":
            continue
        above = 0
        while (x, y - above - 1) in hair:
            above += 1
        fx, fy = (x - x0) / wide, (y - y0) / high
        if above == 1 and 0.22 <= fx <= 0.52 or above == 2 and 0.16 <= fx <= 0.30 or above == 1 and 0.70 <= fx <= 0.80:
            out[(x, y)] = "a"
        elif (x, y + 1) in face and (x, y + 1) not in hair and fx > 0.45:
            out[(x, y)] = "c"                                      # the fringe's lower edge
        elif fy > 0.78 and fx < 0.34:
            out[(x, y)] = "c"                                      # the underside at the nape
    return out


def shade(cells, name, bias=0):
    return {p: mat(name, bias) for p in cells}


flat = shade


def cloth(name):
    return name not in st.METALS and name not in st.SKINS


def banded(cells, bands, far=False, lift=None, crease=False, trim=None):
    """lift: a near limb in the same material as the trunk is drawn one tone lighter so it reads as a separate form.
    crease: a short fold where cloth bends (elbow, knee).  trim: a turned cuff in this material at the end of a cloth sleeve."""
    out = {}
    cuff = core.BUILDS[core.BUILD]["cuff"] and len(bands) >= 3
    last = bands[-2][0] if cuff else 0.0                              # where the boot or glove begins
    sleeve = 0.0                                                       # where the first garment on this limb ends
    for end_, name_ in bands:
        if name_ != bands[0][1]:
            break
        sleeve = end_
    for p, (u, v) in cells.items():
        leg = bands[-1][0] >= 1.0 and bands[0][0] <= 0.45 and len(bands) == 3 and last < 0.8
        if cuff and last - 0.02 <= u < last + 0.09:
            out[p] = M[bands[-1][1]][1 if far else 0]                 # a turned-down rim, lit on the near limb
            continue
        if cuff and leg and not far and last - 0.09 <= u < last - 0.02:
            out[p] = M[bands[-1][1]][2]                               # the shadow the boot cuff throws on the leg
            continue
        for end, name in bands:
            if u <= end + 1e-6:
                break
        if far:                                                           # the far limb sits one step back
            out[p] = mat(name, 1, max(0, st.form(v)))
        else:
            out[p] = mat(name, 0, st.form(v, 0.20 if name == lift else 0.52, -0.38))
        if (trim and name == bands[0][1] and cloth(name) and trim != name and all(trim != n for _, n in bands[:-1])
                and sleeve < 0.99 and sleeve - 0.10 < u <= sleeve):
            out[p] = M[trim][2 if far else 1]
    return out


def torso_pixels(spec, J, cells):
    base = spec["torso"]
    out = {}
    trim, belt = spec.get("trim", "gold"), spec.get("belt", "darkleather")
    flags = spec.get("flags", ())
    for p, (u, v) in cells.items():
        name, bias = base, 0
        if "tabard" in flags and u > 0.3 and -0.62 < v < 0.12:
            name = spec["tabard"]
        if "plate" in flags and 0.50 <= u < 0.60:
            bias = 1
        if "lapel" in flags and u < 0.55 and -0.75 < v + u * 0.5 < -0.42:
            name = trim
        if "strap" in flags and abs(v - (0.75 - u * 1.7)) < 0.2:
            name, bias = spec.get("strap", "leather"), 0
        if u < 0.12 and "nocollar" not in flags:
            name, bias = trim, 0
        ub = u + 0.07 * v * v - 0.025                                       # the belt wraps the waist in a shallow curve
        if 0.78 <= ub < 0.90:
            name, bias = belt, 0
        elif ub >= 0.90:
            name, bias = spec.get("hips", name), 0 if "hips" in spec else 1
        lit, dark = (0.28, -0.34) if name != belt else (0.55, -0.55)      # a round chest: lit at the back, shaded in front
        out[p] = mat(name, bias, st.form(v, lit, dark))

    def nearest(u0, v0):
        return min(cells, key=lambda p: (cells[p][0] - u0) ** 2 * 3 + (cells[p][1] - v0) ** 2)
    if cells:
        a = nearest(0.82, -0.42)                                   # the buckle: two bright pixels, one catchlight
        out[a] = M["gold"][0]
        if "plate" in flags:                                       # a curved glint high on the breastplate
            for u0, v0 in ((0.18, 0.12), (0.27, 0.25), (0.34, 0.30)):
                out[nearest(u0, v0)] = M[base][0]
        if "buttons" in flags:
            for u0 in (0.30, 0.56):
                out[nearest(u0, -0.45)] = M["gold"][1]
    return out


def skirt_pixels(spec, J, vel, phase, lift=0.0):
    kind, cloth = spec["skirt"]
    B, T = J["B"], J["torso_pt"]
    w = B["waist"] / 2.0
    knees = [J["ln"][1], J["lf"][1]]
    ankles = [J["ln"][2], J["lf"][2]]
    if kind == "robe":
        ends, drop, flare = ankles, -1.2, 2.8
    elif kind == "coat":
        ends, drop, flare = knees, 3.0, 1.4
    else:                                   # tunic: to mid-thigh on a tall figure
        reach = 1.0 if core.shape()["l"] <= 1.0 else 0.62
        ends = [(J[k][0][0] + (J[k][1][0] - J[k][0][0]) * reach, J[k][0][1] + (J[k][1][1] - J[k][0][1]) * reach) for k in ("ln", "lf")]
        drop, flare = (-1.0, 1.0) if reach == 1.0 else (0.5, 1.4)
    a, b = sorted(ends, key=lambda q: q[0])
    flare += B.get("flare", 0.0) * 0.8                               # a fuller hip carries a fuller hem
    if lift:                                                          # falling: the hem flies out and up
        flare += 4.5 * lift
        drop -= (7.0 if kind == "robe" else 4.0) * lift
    vx = max(-6.0, min(6.0, vel[0]))
    vy = max(-6.0, min(6.0, vel[1]))
    left = (a[0] - flare - max(0.0, vx) * 0.55 - max(0.0, -vx) * 0.1, min(GROUND - 1.0, a[1] + drop - max(0.0, vy) * 0.35))
    right = (b[0] + flare - min(0.0, vx) * 0.45, min(GROUND - 1.0, b[1] + drop - max(0.0, vy) * 0.25))
    if right[0] - left[0] < 5:
        right = (left[0] + 5, right[1])
    tl, tr = T(2.7 * core.shape()["t"], -w + 0.1), T(2.7 * core.shape()["t"], w - 0.1)
    swell = 0.7 if kind != "tunic" else 0.35
    pts = [tl, tr, ((tr[0] + right[0]) / 2.0 + swell, (tr[1] + right[1]) / 2.0), right]
    waves = 3 if kind == "robe" else 2
    for i in range(1, waves * 2):                                              # a rolling hem
        t = i / float(waves * 2)
        x = right[0] + (left[0] - right[0]) * t
        y = right[1] + (left[1] - right[1]) * t + (1.3 if i % 2 else -0.5) * (0.7 + (0.5 if CALM[0] > 0.8 else 0.0) * math.sin(phase + i * 1.9))
        pts.append((x, min(GROUND - 0.7, y)))
    pts += [left, ((tl[0] + left[0]) / 2.0 - swell - max(0.0, vx) * 0.2, (tl[1] + left[1]) / 2.0)]
    cells = polygon(pts)
    if not cells:
        return {}
    ys = [p[1] for p in cells]
    top, bot = min(ys), max(ys)
    rows = {}
    for x, y in cells:
        rows.setdefault(y, []).append(x)
    out = {}
    for y, xs in rows.items():
        x0, x1 = min(xs), max(xs)
        t = (y - top) / max(1, bot - top)
        for x in xs:
            f = (x - x0) / max(1, x1 - x0)
            mid_f = 0.54 + 0.14 * math.sin(t * 2.6 + (phase * 0.5 if CALM[0] > 0.8 else 0.6))      # a fold that bends instead of running straight
            step = 0                                                  # big flat shapes: lit back, one or two folds that widen downward
            if f < 0.30 and ((x - 1, y) not in cells or ((x - 2, y) not in cells and t > 0.5)):
                step = -1                                             # a narrow lit edge, wider toward the hem
            if t > 0.22 and abs(f - mid_f) < 0.03 + 0.15 * (t - 0.22):
                step = 1
            if f > 0.86 or (kind == "robe" and t > 0.55 and abs(f - mid_f + 0.30) < 0.05):
                step = 1
            c = mat(cloth, 0, step)
            if kind == "coat" and t > 0.2 and abs(f - mid_f) < 0.055:        # the coat's opening
                c = mat(cloth, 0, 2)
            if lift > 0.45 and t > 0.62 and 0.18 < f < 0.82:
                c = mat(cloth, 0, 2)                                         # the dark underside shows
            if (y >= bot - 1 or (x, y + 1) not in cells) and t > 0.55:
                c = M[spec.get("hem", spec.get("trim", "gold"))][2 if f > 0.7 else 1]
            out[(x, y)] = c
    return out


# ------------------------------------------------------------------------------------------------------ effects
def fx_pixels(spec, e, J, tip, hand, figure_box):
    kind = e[0]
    if kind in ("fxhit", "fxcrit", "pillar", "thorns", "shards"):          # baked pixelfx frames
        return pixelfx.paint(e, tip, J["origin"][0], GROUND, CW, CH)
    out, front = {}, True
    ox, oy = J["origin"][0], GROUND

    def put(x, y, c):
        if y < GROUND + 1:                                   # nothing an effect draws sinks below the floor
            out[(int(x), int(y))] = c

    def line(a, b, c, wide=False):
        for p in fw_line(a, b):
            put(p[0], p[1], c)
            if wide:
                put(p[0], p[1] + 1, c)

    if kind in ("cres", "cres_at", "slash", "slash_at", "arc", "arc_at", "fade", "fade_at"):
        style = kind.split("_")[0]
        if not kind.endswith("_at"):
            r0, a0, a1, wd, dx, dy = e[1:7]
            cx, cy = hand[0] + dx, hand[1] + dy
            ramp = M[e[7] if len(e) > 7 else "fx"]
        else:
            x, y, r0, a0, a1, wd = e[1:7]
            cx, cy = ox + x, oy + y
            ramp = M[e[7] if len(e) > 7 else "fx"]
        t0, t1 = math.radians(a0), math.radians(a1)
        for yy in range(int(cy - r0 - wd - 2), int(cy + r0 + wd + 3)):
            for xx in range(int(cx - r0 - wd - 2), int(cx + r0 + wd + 3)):
                r = math.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
                th = math.atan2(yy + 0.5 - cy, xx + 0.5 - cx)
                while th < min(t0, t1) - 1e-9:
                    th += 2 * math.pi
                while th > min(t0, t1) + 2 * math.pi:
                    th -= 2 * math.pi
                t = (th - t0) / (t1 - t0)
                if not 0.0 <= t <= 1.0:
                    continue
                w = wd * math.sin(math.pi * t) ** 0.8
                off = r - r0
                if yy >= GROUND or w < 0.6:
                    continue
                if style == "cres":
                    if -0.55 * w <= off <= 0.45 * w:
                        put(xx, yy, ramp[0] if abs(off) < 0.3 * w else ramp[2])
                elif style == "slash":                          # solid: a broad bright body, one tone on the inner edge
                    if -0.85 * w <= off <= 0.45 * w:
                        put(xx, yy, ramp[0] if off >= -0.45 * w else ramp[2])
                elif style == "fade":                           # two frames later: three short dashes
                    if (0.12 <= t < 0.19 or 0.47 <= t < 0.54 or 0.78 <= t < 0.85) and abs(off - 0.2 * w) <= 0.7:
                        put(xx, yy, ramp[2])
                else:                                           # what is left a frame later: a thin broken line
                    on = t < 0.26 or 0.38 <= t < 0.62 or 0.74 <= t < 0.86 or t >= 0.93
                    if on and abs(off - 0.2 * w) <= 0.75:
                        put(xx, yy, ramp[0] if t < 0.5 else ramp[2])
        front = False
    elif kind == "streak":                                  # ("streak", dx, dy, length, angle, width[, ramp]) thrust trail
        dx, dy, ln, ang, wd = e[1:6]
        ramp = M[e[6] if len(e) > 6 else "fx"]
        end = (tip[0] + dx, tip[1] + dy)
        nose = sub(end, vec(ang, dx + 2))
        for side, back, col in ((-1, 1.0, ramp[1]), (1, 0.75, ramp[2])):          # two thin lines hugging the weapon
            off = vec(ang + 90, side * (wd * 0.55 + 1.4))
            line(add(sub(nose, vec(ang, ln * back)), off), add(sub(nose, vec(ang, 4)), off), col)
            line(add(sub(nose, vec(ang, 4)), off), add(nose, vec(ang + 90, side * 1.2)), ramp[0])
        reach = max(5.0, dx + 5.0)                                                # a pointed flash past the tip
        for i in range(int(reach * 2) + 1):
            t = i / (reach * 2.0)
            c = add(nose, vec(ang, 2 + reach * t))
            w = wd * 0.45 * (1 - t)
            for k in range(-int(round(w)), int(round(w)) + 1):
                q = add(c, vec(ang + 90, k * 0.9))
                put(q[0], q[1], ramp[0] if k == 0 else ramp[2])
        front = False
    elif kind == "speed":                                   # ("speed", n) dashes trailing behind the body
        x0, y0, x1, y1 = figure_box
        for i in range(e[1]):
            y = y0 + 6 + i * max(4, (y1 - y0 - 10) // max(1, e[1]))
            x = x0 - 3 - (i % 2) * 3
            back = x - 9 - (i % 3) * 2                      # one clean stroke, faint at the far end
            line((back, y), (back + 3, y), M["fx"][3])
            line((back + 4, y), (x - 3, y), M["fx"][2])
            line((x - 2, y), (x, y), M["fx"][1])
        front = False
    elif kind == "star":                                    # ("star", dx, dy, size[, ramp])
        cx, cy = tip[0] + e[1], tip[1] + e[2]
        s, ramp = e[3], M[e[4] if len(e) > 4 else "fx"]
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            line((cx, cy), (cx + d[0] * s, cy + d[1] * s), ramp[0])
            put(cx + d[0] * (s + 1), cy + d[1] * (s + 1), ramp[2])
        for d in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            line((cx, cy), (cx + d[0] * (s // 2), cy + d[1] * (s // 2)), ramp[1])
    elif kind == "ring":                                    # ("ring", dx, dy, r[, ramp])
        cx, cy = tip[0] + e[1], tip[1] + e[2]
        r, ramp = e[3], M[e[4] if len(e) > 4 else "fx"]
        n = int(r * 8)
        for i in range(n):
            if (i * 12 // n) % 3 != 2:
                a = i * 2 * math.pi / n
                put(round(cx + math.cos(a) * r), round(cy + math.sin(a) * r), ramp[1])
        for dx, dy, ex, ey in ((r + 3, -2, 1, 0), (-r - 3, -3, -1, 0), (2, -r - 3, 0, -1), (r + 2, 4, 1, 0)):
            line((cx + dx, cy + dy), (cx + dx + ex, cy + dy + ey), ramp[0])
    elif kind == "orb":                                     # ("orb", "tip"|"hand"|"far", dx, dy, r, ramp)
        at = {"tip": tip, "hand": hand, "far": J["af"][2]}[e[1]]
        cx, cy, r, ramp = at[0] + e[2], at[1] + e[3], e[4], M[e[5]]
        cx, cy = math.floor(cx) + 0.5, math.floor(cy) + 0.5                 # centred on a pixel, so it stays round
        for p, (u, v) in disc((cx, cy), r + 0.2).items():
            d = math.hypot(p[0] + 0.5 - cx, p[1] + 0.5 - cy) / (r + 0.2)
            put(p[0], p[1], ramp[0] if d < 0.45 else (ramp[1] if d < 0.78 else ramp[2]))
        if r >= 3:
            for a in (35, 155, 275):
                q, q2 = add((cx, cy), vec(a, r + 2.5)), add((cx, cy), vec(a + 14, r + 2.8))
                line(q, q2, ramp[1])
    elif kind == "bolt":                                    # ("bolt", x, y, length, ramp) flying right, relative to the hand
        at = J[e[5]][2] if len(e) > 5 else hand
        cx, cy, ln, ramp = at[0] + e[1], at[1] + e[2], e[3], M[e[4]]
        for p, (u, v) in capsule([(cx - ln, cy), (cx - ln * 0.35, cy), (cx, cy)], [0.5, 1.8, 2.8]).items():
            put(p[0], p[1], ramp[2] if u < 0.45 else (ramp[1] if u < 0.78 else ramp[0]))
        for k, dy in ((0.9, -4), (0.7, 4)):
            line((cx - ln * k - 5, cy + dy), (cx - ln * k, cy + dy), ramp[2])
    elif kind == "pillar":                                  # ("pillar", x, stage, ramp)
        cx, stage, ramp = ox + e[1], e[2], M[e[3]]
        half_w = (1, 4, 6, 3)[stage]
        top = GROUND - int(56 * core.shape()["g"])
        full = half_w
        for y in range(top, GROUND):
            wob = int(round(math.sin(y * 0.23 + stage * 1.7) * 1.6))
            rise = (y - top) / (56.0 * core.shape()["g"])
            half_w = full
            if stage != 3:
                half_w = max(0, int(round(full * (0.80 + 0.22 * math.sin(y * 0.31 + stage) + 0.18 * rise))))
                if y - top < 5:                                   # a rounded crown
                    half_w = int(round(half_w * math.sqrt((y - top + 0.6) / 5.6)))
                if GROUND - y < 6:                                # the foot spreads on the ground
                    half_w += (6 - (GROUND - y)) // 2
            for x in range(-half_w, half_w + 1):
                if stage == 3:
                    if abs(x) == half_w and ((y + (6 if x > 0 else 0)) // 7) % 2 == 0 and y > top + 8:
                        put(cx + x + wob, y, ramp[1])
                    continue
                k = abs(x) / (half_w + 0.01)
                put(cx + x + wob, y, ramp[0] if k < 0.4 else (ramp[1] if k < 0.75 else ramp[2]))
        half_w = full
        for x in range(-half_w - 6, half_w + 7):
            put(cx + x, GROUND - 1, ramp[1])
            if abs(x) < half_w + 3:
                put(cx + x, GROUND - 2, ramp[0])
    elif kind == "thorns":                                  # ("thorns", x, stage)
        cx, stage = ox + e[1], e[2]
        hs = {0: (4, 6, 3), 1: (11, 17, 9), 2: (14, 23, 12), 3: (8, 12, 6)}[stage]
        for dx, h, lean in zip((-8, 0, 8), hs, (-3, 1, 4)):
            cells = capsule([(cx + dx, GROUND), (cx + dx + lean * 0.4, GROUND - h * 0.55), (cx + dx + lean, GROUND - h)], [2.6, 1.7, 0.5])
            for p, (u, v) in cells.items():
                if p[1] < GROUND:
                    put(p[0], p[1], M["fx_green"][1 if v > 0.1 else 3] if u < 0.78 else M["fx_green"][0])
            for k in (0.35, 0.65):
                bx, by = cx + dx + lean * k, GROUND - h * k
                line((bx, by), (bx + (3 if k < 0.5 else -3), by - 2), M["fx_green"][2])
        for p in list(out):
            for d in N4:
                q = (p[0] + d[0], p[1] + d[1])
                if q not in out and q[1] < GROUND:
                    out.setdefault(("o",) + q, INK)
        edge = {k[1:]: v for k, v in out.items() if k[0] == "o"}
        out = {k: v for k, v in out.items() if k[0] != "o"}
        out.update(edge)
    elif kind == "shards":                                  # ("shards", x, stage, ramp) falling from above
        cx, stage, ramp = ox + e[1], e[2], M[e[3]]
        if stage < 3:
            for i, (dx, dy) in enumerate(((-9, -6), (0, 0), (9, -11), (-3, -18))):
                y = GROUND + (-40 + stage * 14 + dy) * core.shape()["g"]
                x = cx + dx + stage * 2
                if y > GROUND - 4:
                    continue
                for p, (u, v) in capsule([(x - 5, y - 13), (x - 1.5, y - 4), (x, y)], [0.5, 1.8, 0.5]).items():
                    put(p[0], p[1], ramp[0] if v > 0 else ramp[2])
        else:
            for dx, h, lean in ((-9, 7, -3), (-2, 11, 0), (6, 8, 3), (11, 5, 4)):
                for p, (u, v) in capsule([(cx + dx, GROUND), (cx + dx + lean, GROUND - h)], [2.2, 0.5]).items():
                    if p[1] < GROUND:
                        put(p[0], p[1], ramp[0] if v > 0 else ramp[2])
            for dx, dy in ((-16, -8), (15, -12), (-6, -17)):
                line((cx + dx, GROUND + dy), (cx + dx + 2, GROUND + dy - 1), ramp[1])
    elif kind == "dust":                                    # ("dust", x, stage) ground burst
        cx, stage = ox + e[1], e[2]
        spread = (3, 8, 13)[stage]
        for dx, r in ((-spread, 3.4 - stage * 0.7), (spread, 3.8 - stage * 0.7), (-spread // 2, 2.6 - stage * 0.5), (spread // 2 + 2, 2.8 - stage * 0.5)):
            for p, (u, v) in disc((cx + dx, GROUND - r * 0.8 - stage), max(1.4, r), max(1.2, r * 0.8)).items():
                if p[1] < GROUND and v > (-0.15 if stage else -0.45):
                    put(p[0], p[1], M["dust"][0 if v > 0.5 else (1 if v > 0.15 else 2)])
        if stage == 0:
            for dx, dy in ((-9, -10), (11, -9), (1, -14)):
                line((cx + dx // 2, GROUND + dy // 2), (cx + dx, GROUND + dy), M["fx"][0])
    elif kind == "arrow":                                   # ("arrow", x, y, angle) relative to the bow hand
        a = (J["af"][2][0] + e[1], J["af"][2][1] + e[2])
        out.update(arrow_pixels(sub(a, vec(e[3], 10)), a))
        for p in fw_line(sub(a, vec(e[3], 19)), sub(a, vec(e[3], 12))):
            put(p[0], p[1], M["fx"][2])
    elif kind == "loose":                                   # ("loose", x, y, angle) the arrow stretched as it leaves
        a = (J["af"][2][0] + e[1], J["af"][2][1] + e[2])
        back = sub(a, vec(e[3], 19))
        out.update(arrow_pixels(back, a))
        side = vec(e[3] + 90, 1.0)
        for p in fw_line(add(back, side), add(sub(a, vec(e[3], 5)), side)):
            put(p[0], p[1], M["fx"][0])
        for p in fw_line(sub(a, vec(e[3], 30)), sub(a, vec(e[3], 21))):
            put(p[0], p[1], M["fx"][2])
    elif kind == "trail":                                   # ("trail", x, y, angle) the arrow gone on, dashes behind it
        a = (J["af"][2][0] + e[1], J["af"][2][1] + e[2])
        out.update(arrow_pixels(sub(a, vec(e[3], 8)), a))
        for i, back in enumerate(range(12, 40, 6)):
            for p in fw_line(sub(a, vec(e[3], back + 2.5)), sub(a, vec(e[3], back))):
                put(p[0], p[1], M["fx"][1 if i < 2 else 2])
    elif kind == "knife":                                   # ("knife", x, y, angle) thrown, relative to the near hand
        a = (hand[0] + e[1], hand[1] + e[2])
        px, _ = weapon_pixels(spec, "knife", a, e[3])
        out.update({(x + dx, y + dy): INK for x, y in px for dx, dy in N4 if (x + dx, y + dy) not in px and y + dy < GROUND})
        out.update(px)                                      # outlined like a held blade, so it does not read as stray pixels
        for p in fw_line(sub(a, vec(e[3], 11)), sub(a, vec(e[3], 5))):
            put(p[0], p[1], M["fx"][2])
    return out, front


def dome(centre, r, arm):
    """A shoulder plate: a rounded cap that tips with the upper arm, open underneath."""
    a = ang_of(arm[0], arm[1]) - 90.0
    tilt = max(-35.0, min(35.0, ((a + 180.0) % 360.0 - 180.0) * 0.45))
    cs, sn = vec(tilt)
    local = [(-1.0, 0.30), (-0.88, -0.45), (-0.30, -0.95), (0.42, -0.90), (0.95, -0.35), (1.0, 0.38), (0.35, 0.62), (-0.45, 0.82)]
    pts = [(centre[0] + (x * cs - y * sn) * r, centre[1] + (x * sn + y * cs) * r) for x, y in local]
    return polygon(core.spline(pts, 4))


# layers the slim pass may take a pixel from (heads, faces, hands, weapons and shields keep their shape)
SLIM = ("knee", "hood", "cape", "hair_back", "arm_far", "leg_far", "leg_near", "skirt", "torso", "mantle", "pauldron_far", "pauldron_near", "arm_near",
        "fur", "quiver", "scarf_tail", "scarf")
HELD = ("weapon", "bow", "string", "offhand", "shield", "earring")


def slim(L, J):
    """Move the silhouette's left and right edges one pixel in toward the figure's centre line. A run of body that spans the centre
    loses a pixel on each side; a run off to one side (a leg, an arm) loses it on its outer side only. Thin parts are left alone."""
    union, top = set(), {}
    for name, px, _ in L:
        if name in HELD:
            continue
        for p in px:
            union.add(p)
            top[p] = name
    if not union:
        return L
    pelvis, neck = J["pelvis"], J["neck"]
    span = (pelvis[1] - neck[1]) or 1.0
    keep = core.BUILDS[core.BUILD]["cuff"]

    def at_end(q, name):
        if not keep or name is None:
            return False
        key = {"leg_near": "ln", "leg_far": "lf", "arm_near": "an", "arm_far": "af"}.get(name)
        return bool(key) and math.hypot(q[0] + 0.5 - J[key][2][0], q[1] + 0.5 - J[key][2][1]) < (4.2 if name[0] == "l" else 3.0)
    rows = {}
    for x, y in union:
        rows.setdefault(y, []).append(x)
    drop = set()
    for y, xs in rows.items():
        xs.sort()
        k = max(0.0, min(1.0, (pelvis[1] - y) / span))
        cx = pelvis[0] + (neck[0] - pelvis[0]) * k
        runs = [[xs[0], xs[0]]]
        for x in xs[1:]:
            if x == runs[-1][1] + 1:
                runs[-1][1] = x
            else:
                runs.append([x, x])
        for x0, x1 in runs:
            n = x1 - x0 + 1
            if n < 4:
                continue
            if x0 <= cx <= x1 + 1:
                ends = (x0, x1) if n >= 7 else ((x0,) if cx - x0 > x1 + 1 - cx else (x1,))
            else:
                ends = (x0,) if x1 < cx else (x1,)
            drop.update((x, y) for x in ends if top.get((x, y)) in SLIM and not at_end((x, y), top.get((x, y))))
    return [(name, {p: c for p, c in px.items() if p not in drop} if name in SLIM else px, ring) for name, px, ring in L]


# cloth and body layers whose outline is kept free of single-pixel steps; hair keeps its points
SOFT = ("hood", "cape", "arm_far", "leg_far", "leg_near", "skirt", "torso", "mantle", "pauldron_far", "pauldron_near", "arm_near",
        "quiver", "sash", "tassel", "scarf_tail", "scarf")


def soften(L):
    """One pass over the contour of the whole figure: a pixel hanging on by one side goes, a one-pixel bite is filled."""
    union, top = set(), {}
    for name, px, _ in L:
        if name in HELD:
            continue
        for q in px:
            union.add(q)
            top[q] = name
    spurs = {q for q in union if top[q] in SOFT and sum((q[0] + dx, q[1] + dy) in union for dx, dy in N4) <= 1}
    kept = union - spurs
    fill = {}
    for q in {(x + dx, y + dy) for x, y in kept for dx, dy in N4} - union:
        if q[1] >= GROUND:
            continue
        around = [(q[0] + dx, q[1] + dy) for dx, dy in N4 if (q[0] + dx, q[1] + dy) in kept]
        if len(around) >= 3:
            owners = [top[a] for a in around]
            name = max(set(owners), key=lambda n: (owners.count(n), n))
            if name in SOFT:
                fill.setdefault(name, []).append((q, next(a for a in around if top[a] == name)))
    out, done = [], set()
    for name, px, ring in L:
        if name in SOFT:
            px = {q: c for q, c in px.items() if q not in spurs}
            if name in fill and name not in done:
                for q, source in fill[name]:
                    src = next((m for n, m, _ in L if n == name and source in m), None)
                    if src is not None:
                        px[q] = src[source]
                done.add(name)
        out.append((name, px, ring))
    return out


def _pieces(cells):
    cells = set(cells)
    out = []
    while cells:
        stack = [cells.pop()]
        piece = set(stack)
        while stack:
            x, y = stack.pop()
            for q in ((x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x - 1, y), (x + 1, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 1)):
                if q in cells:
                    cells.remove(q)
                    piece.add(q)
                    stack.append(q)
        out.append(piece)
    return sorted(out, key=len, reverse=True)


def reattach(L, full):
    """A piece of the figure that the trimming cut loose gets its joining pixels back; a scrap that never joined is dropped."""
    def union(layers):
        return set().union(*[set(px) for n, px, _ in layers]) if layers else set()
    for reach in (1, 2, None):
        pieces = _pieces(union(L))
        if len(pieces) < 2:
            return L
        loose = set().union(*pieces[1:])
        if reach is None:
            return [(n, {q: c for q, c in px.items() if q not in loose} if n in SOFT or n == "hair_back" else px, r) for n, px, r in L]
        near = {(x + dx, y + dy) for x, y in loose for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)}
        before = {(n, i): px for i, (n, px, _) in enumerate(full)}
        L = [(n, {**{q: c for q, c in before.get((n, i), {}).items() if q in near}, **px}, r) for i, (n, px, r) in enumerate(L)]
    return L


# ------------------------------------------------------------------------------------------------------ limb rules
def limb_rules(spec, J, pose, two_handed):
    """A free far hand that would end inside the trunk comes out of it: in front of the chest if the arm reaches forward,
    behind the back otherwise, at the same height."""
    if two_handed or spec.get("weapon") == "bow" or spec.get("shield"):
        return J
    torso = core.limb_masks(J)["torso"]
    sh, el, hand = J["af"]
    hx, hy = hand
    if not all((int(hx) + dx, int(hy) + dy) in torso for dx, dy in ((0, 0), (-1, 0), (1, 0))):
        return J
    row = [x for x, y in torso if abs(y - int(hy)) <= 1]
    forward = pose["af"][0] != "fk" and math.cos(math.radians(pose["af"][0])) > -0.15
    x = max(row) + 3.0 if forward else min(row) - 2.0
    B = J["B"]
    elbow, hand = core.two_bone(sh, (x, hy), B["uarm"], B["farm"], +1)
    J["af"] = [sh, core.half(elbow), core.half(hand)]
    return J


# ------------------------------------------------------------------------------------------------------ where the head sits
FACE_CENTRE = 9.15            # canvas x of the middle of a face (bt_heads grid)
LEAD = (8.0, 0.12, 1.0)       # a stooped carriage: lead above 8 degrees of lean, 0.12 px per degree, at most 1 px
DRIVE = (0.15, 2.5)           # driving in past one's own resting lean: 0.15 px per degree more, at most 2.5 px
TRAIL = (-4.0, 0.30, 4.0)     # leaning away: it trails below -4 degrees, 0.30 px per degree, at most 4 px
SINK = 1                      # rows of chin inside the collar
TIP = 48.0                    # head angle beyond which the head turns with the body


def head_seat(spec, J, pose):
    """The point bt_heads hangs the head from, chosen so the face sits over the top of the trunk (measured on the mannequin of the
    Ilsa sheet: centred at rest, forward in a lunge, behind in a dodge, chin just inside the shoulders)."""
    B, T = J["B"], J["torso_pt"]
    height, c = B["torso"], B["chest"] / 2.0
    curve = max(-1.3, min(1.3, -J["lean"] * 0.045))                           # the same bend torso_mask gives the spine
    over = T(height - 2.0, 0.0)[0] - 0.2 + curve * 0.9                       # middle of the trunk's top five rows
    top = int(round(min(T(height + 0.5, -0.45 * c)[1], T(height + 0.5, 0.45 * c)[1]) - 0.08))
    lean = J["lean"]
    start, rate, most = LEAD
    if lean > start:
        lead = min(most, (lean - start) * rate)
    else:
        below, back, limit = TRAIL
        lead = max(-limit, (lean - below) * back) if lean < below else 0.0
    face = heads.face_cells(heads.look_of(spec)[0], None)
    chin = max(y for _, y in face) + 1
    centre = sum(x for x, _ in face) / len(face) + 0.5
    neck_x, neck_y = heads.neck_point()
    row = top + SINK - chin + max(0, pose.get("lag_head", 0))               # a late head only ever sinks, it never floats
    drive = max(0.0, pose["torso"] - pose.get("rest", pose["torso"]))
    lead += min(DRIVE[1], drive * DRIVE[0])
    column = int(math.floor(over + lead - centre + 0.5)) + pose.get("lag_head_x", 0)
    slide = int(round(J["head_angle"] / 15.0))
    return (column - slide + neck_x, row + neck_y)


# ------------------------------------------------------------------------------------------------------ one frame
def sized(spec):
    """Weapons and shields at the chosen proportion."""
    q = core.shape()["gear"]
    return dict(spec, wscale=spec.get("wscale", 1.0) * q, bow_len=spec.get("bow_len", 24) * q)


def shield_rows(kind):
    rows = SHIELDS[kind]
    q = core.shape()["gear"]
    if q == 1.0:
        return rows
    h, w = len(rows), len(rows[0])
    nh, nw = int(round(h * q)), int(round(w * q))
    return ["".join(rows[min(h - 1, int((y + 0.5) / q))][min(w - 1, int((x + 0.5) / q))] for x in range(nw)) for y in range(nh)]


def scale_fx(e, g):
    """Effect tuples are authored in small-figure pixels; stretch their distances to the figure."""
    kind, v = e[0], list(e[1:])
    like = {"slash": "cres", "arc": "cres", "fade": "cres", "slash_at": "cres_at", "arc_at": "cres_at", "fade_at": "cres_at", "loose": "arrow", "trail": "arrow"}.get(kind, kind)
    where = {"fxhit": (0, 1), "fxcrit": (0, 1), "cres": (0, 4, 5), "cres_at": (0, 1, 2), "streak": (0, 1, 2), "star": (0, 1), "ring": (0, 1, 2), "orb": (1, 2),
             "bolt": (0, 1, 2), "pillar": (0,), "thorns": (0,), "shards": (0,), "dust": (0,), "arrow": (0, 1), "knife": (0, 1)}
    for i in where.get(like, ()):
        if i < len(v) and isinstance(v[i], (int, float)):
            v[i] = v[i] * g
    for kind_, i in (("cres", 3), ("cres_at", 5), ("star", 2), ("orb", 3)):
        if like == kind_ and i < len(v):
            v[i] = v[i] * (1.0 + (g - 1.0) * 0.5)
    if kind in ("star", "ring"):
        v[2] = int(round(v[2]))
    if kind in ("pillar", "thorns", "shards", "dust"):
        v[0] = int(round(v[0]))
    return (kind, *v)


def cape_state(lift, vel):
    """Which of its shapes a lord's cape takes: floating in a fall, flaring in a rush, otherwise hanging."""
    return "float" if lift >= 0.4 else ("rush" if abs(vel[0]) > 3.0 else "hang")


SHIELD_REACH = 0.50          # a shield arm stays bent: the hand never goes further out than this


def carried(spec, pose):
    """The pose with the equipment habits applied: a shield is held close to the body, forearm level or lower."""
    arm = pose["af"]
    if not spec.get("shield") or arm[0] == "fk":
        return pose
    angle, reach = arm
    if -90 < angle < 8:
        angle = 8 + (angle * 0.25 if angle < 0 else 0)
    return core.mix(pose, fx=pose["fx"], af=(angle, min(reach, SHIELD_REACH)))


def render(spec, pose, phase=0.0, speed=0.0, opts=None):
    """Returns (rgba array CH x CW, layers [(name, {xy: rgb})])."""
    opts = opts or {}
    spec = sized(spec)
    pose = carried(spec, pose)
    if pose.get("post") and abs((pose["w"] if pose["w"] is not None else -90) + 90) <= 25:
        spec = dict(spec, post=True)
    KG = core.shape()["g"]
    KT = core.shape()["t"]
    KW = core.shape()["w"]
    CALM[0] = opts.get("calm", 1.0)
    kind = spec.get("weapon")
    bow = kind == "bow"
    angle = pose["w"] if pose["w"] is not None else CARRY.get(kind, 0)
    if kind != "bow":
        angle = snapped(angle)
    two = None
    if kind in FAR_OFF and pose["wv"] and not pose.get("one_hand"):
        two = lambda h: add(h, vec(angle, FAR_OFF[kind] * spec.get("wscale", 1.0)))
    J = core.solve(spec["body"], pose, two)
    J, (w3, k3), info3 = rig3d.lift(spec, pose, J, two, pose["w"] if (bow and pose["w"] is not None) else angle)    # the 3D channels move the flat pose
    if info3:
        if bow:
            pose = core.mix(pose, w=w3)
        else:
            angle = snapped(w3)
            spec = dict(spec, wscale=spec.get("wscale", 1.0) * (0.45 + 0.55 * min(1.0, k3)))     # a blade pointing at us is shorter on the screen
    J["female"] = spec.get("key") in looks.FEMALE
    if not pose.get("exact"):                                 # a hand-posed frame is left as posed
        J = limb_rules(spec, J, pose, bool(two and pose["wv"]))
    J["neck_joint"] = J["neck"]
    if abs(J["head_angle"]) <= TIP:                                         # upright on the trunk; everything on the head follows
        J["head_angle"] = max(-30.0, min(30.0, J["head_angle"]))
        J["neck"] = head_seat(spec, J, pose)
    masks = core.limb_masks(J)
    vel = opts.get("vel", (speed * 5.0, 0.0))
    B, T = J["B"], J["torso_pt"]
    hand, far = J["an"][2], J["af"][2]
    show = pose["wv"] and not opts.get("noweapon")
    expr = pose["expr"] or opts.get("expr")
    lift = pose.get("air_lift", 0.0)                          # 0..1: how strongly loose things stream upward
    H = heads.head_layers(spec, expr, J["neck"], J["head_angle"])
    L = []                                                   # (name, pixels, ring) back to front

    def layer(name, px, ring=True):
        px = {q: c for q, c in px.items() if q[1] < GROUND}                    # nothing goes through the floor
        if px or name == "head":
            L.append((name, px, ring))

    wpx, tip, offpx, string = {}, hand, {}, {}
    if show and kind:
        if bow:
            wpx, string, tip = bow_pixels(spec, far, pose["w"] if pose["w"] is not None else 0, hand, pose["draw"] or 0, pose["arrow"])
        else:
            lead = pose.get("lead")
            if lead is None:                                              # at rest the cutting edge faces forward
                lead = math.cos(math.radians(angle + 90)) >= -0.05
            wpx, tip = weapon_pixels(spec, kind, hand, grounded(spec, kind, hand, angle), lead)
    if spec.get("offhand") and (show or (pose.get("keep_off") and not opts.get("noweapon"))):
        off = pose["oa"] if pose["oa"] is not None else angle + 25
        offpx, _ = weapon_pixels(spec, spec["offhand"], far, grounded(spec, spec["offhand"], far, off))

    wpx = {q: c for q, c in wpx.items() if q[1] < GROUND}
    offpx = {q: c for q, c in offpx.items() if q[1] < GROUND}

    # ---- behind the body
    neck = J["neck"]
    if spec.get("cape"):
        cmat, size = spec["cape"]
        lord = spec.get("key") in bt_cast.LORDS
        c, Hh = B["chest"] / 2.0, B["torso"]
        length = size * KG * (1.0 + 0.04 * min(6.0, math.hypot(*vel)))
        anchor = T(Hh - 0.8, -c * 0.8)
        outer = flow(anchor, length, 116 + 3 * math.sin(phase) * CALM[0], phase, vel, 0.95, 0.17)
        inner = flow(T(Hh * 0.45, -c * 0.30), length * 0.66, 100, phase + 1.4, vel, 0.9, 0.14)
        billow = 1.5 + 0.9 * math.sin(phase - 1.1) * CALM[0]
        state = pose.get("cape_state") or cape_state(lift, vel)
        if lord:                                                  # a shape of its own for standing, rushing and falling
            drag_v = (max(vel[0], -0.5), vel[1])                  # a retreat never throws it out of sight behind him
            if state == "float":                                  # falling: spread flat behind the shoulders
                outer = flow(T(Hh - 0.4, -c * 0.8), length * 1.35, 222, phase, drag_v, 0.8, 0.10)
                inner = flow(T(Hh * 0.45, -c * 0.30), length * 1.10, 176, phase + 1.4, drag_v, 0.8, 0.10)
                billow = 3.0
            elif state == "rush":                                 # rushing: a long flare trailing the motion
                outer = flow(anchor, length * 1.35, 142, phase, drag_v, 1.2, 0.20)
                inner = flow(T(Hh * 0.45, -c * 0.30), length * 0.95, 122, phase + 1.4, drag_v, 1.1, 0.17)
                billow = 2.6
            else:                                                 # standing: long, falling to the calf and widening
                outer = flow(anchor, length * 2.15, 114 + 3 * math.sin(phase) * CALM[0], phase, drag_v, 0.7, 0.14)
                inner = flow(T(Hh * 0.45, -c * 0.30), length * 1.65, 94, phase + 1.4, drag_v, 0.7, 0.12)
                billow = 2.4 + 0.7 * math.sin(phase - 1.1) * CALM[0]
        edge = []
        for i, (x, y) in enumerate(outer):                                      # the outer edge swells away from the body
            t = i / float(len(outer) - 1)
            edge.append((x - billow * math.sin(math.pi * t), min(GROUND - 0.7, y)))
        a, b = edge[-1], inner[-1]
        hem = [(a[0] + (b[0] - a[0]) * k, min(GROUND - 0.7, a[1] + (b[1] - a[1]) * k + lift))
               for k, lift in ((0.25, 1.4 + math.sin(phase + 0.7)), (0.55, -0.9), (0.78, 1.0 + 0.7 * math.sin(phase + 2.4)))]
        shape = [T(Hh + 0.6, c * 0.20), T(Hh + 0.2, -c * 0.60)] + edge[1:] + hem + inner[::-1]
        cells = polygon(shape)
        mid = [((o[0] * 0.52 + i_[0] * 0.48), (o[1] * 0.52 + i_[1] * 0.48)) for o, i_ in zip(edge, inner)]
        fold = set(capsule(mid[3:], [0.65] * (len(mid) - 3)))
        lit_side = set(capsule(edge[2:], [1.5] * (len(edge) - 2)))
        under = set(capsule(inner[2:], [1.4] * (len(inner) - 2)))
        cape_px = {}
        for p in cells:                                                   # flat: a lit outer band, a base, the shadowed inside
            step = 1 if p in fold or p in under else 0
            if p in lit_side and any((p[0] - k, p[1]) not in cells for k in (1, 2)):
                step = -1
            cape_px[p] = mat(cmat, 0, step)
        if lord:                                                  # a trim along the hem
            trim = spec.get("hem", "gold")
            low = max((p[1] for p in cells), default=0)
            for x, y in cells:
                if (x, y + 1) not in cells and ((x, y - 1) in cells) and (state == "float" or y > low - 7):
                    cape_px[(x, y)] = M[trim][1]
        layer("cape", cape_px)
    hair_mat = spec["hair"][1]
    _, cut = heads.look_of(spec)
    tail_back, tail_front = hair_tails(spec, cut, neck, J["head_angle"], phase, vel, lift)
    if tail_back:
        layer("hair_back", tail_back)
    if spec.get("quiver"):
        c_, H_ = B["chest"] / 2.0, B["torso"]
        q = polygon(core.spline([T(H_ * 0.10, -c_ - 3.0), T(H_ * 0.55, -c_ - 3.4), T(H_ + 2.0 * KG, -c_ - 2.0 * KG), T(H_ + 2.4 * KG, -c_ + 0.2 * KG),
                                 T(H_ + 1.6 * KG, -c_ + 1.4 * KG), T(H_ * 0.5, -c_ + 0.1), T(H_ * 0.08, -c_ - 1.2)], 4))
        qpx = flat(q, spec["quiver"], 1)
        for k in (-1.4, 0.4):
            a = T(B["torso"] + 2.0, -B["chest"] / 2 + k - 0.4)
            for p in fw_line(a, add(a, vec(J["lean"] - 100, 4.5 * KG))):
                qpx[p] = M["white"][0]
        layer("quiver", qpx)
    if spec.get("pauldron"):
        pmat, r = spec["pauldron"]
        layer("pauldron_far", shade(dome(add(J["af"][0], (0.3, -0.4)), r * 0.85 * KW, J["af"]), pmat, 1))
    if bow and show:
        pass
    if spec.get("sash"):                                                    # tied at the waist, two ends trailing
        smat, length = spec["sash"]
        knot = T(1.6 * KT, -B["waist"] * 0.42)
        long_ = flow(knot, length * KG, 134, phase + 1.1, vel, 1.5, 0.17)
        short = flow(add(knot, (0.6, 0.6)), length * 0.7 * KG, 112, phase + 2.7, vel, 1.3, 0.17)
        px = {q: mat(smat, 2) for q in strand(short, 1.2, 0.5, 0.2)}
        px.update(lock_px(strand(long_, 1.6, 0.5, 0.25), smat, 0))
        for q in disc(knot, 1.1, 1.0):
            px[q] = M[smat][0]
        layer("sash", px)
    layer("arm_far", banded(masks["arm_f"], spec["arms"], True, trim=spec.get("hem", spec.get("trim"))))
    if offpx:
        layer("offhand", offpx)
    if not (two and show) and not bow:
        layer("fist_far", banded(masks["fist_f"], [(1.0, spec["hands"])], True))
    layer("leg_far", banded(masks["leg_f"], spec["legs"], True))
    layer("leg_near", banded(masks["leg_n"], spec["legs"], False, crease=True))
    if core.shape()["l"] > 1.0 and not (spec.get("skirt") and spec["skirt"][0] == "robe"):
        shin = spec["legs"][min(1, len(spec["legs"]) - 1)][1]
        if shin in st.METALS:                                          # a knee plate where the shin armour begins
            knee = J["ln"][1]
            cells = disc((knee[0] + 0.6, knee[1]), 1.9, 1.7)
            layer("knee", {q: M[shin][0 if v > 0.35 else 1] for q, (u, v) in cells.items()})
    if spec.get("skirt"):
        layer("skirt", skirt_pixels(spec, J, vel, phase, lift))
    layer("torso", torso_pixels(spec, J, masks["torso"]))
    girth = B.get("neck", 1.45)
    throat = capsule([add(neck, (0.2, 1.2)), add(neck, vec(J["head_angle"] - 90, 1.6))], [girth, girth * 0.93])
    layer("neck", {q: M[spec["skin"]][2] for q in throat}, False)
    if spec.get("hood"):
        c, Hh = B["chest"] / 2.0, B["torso"]
        sag = math.sin(phase) * 0.5 * CALM[0] - max(-2.0, min(2.0, vel[1])) * 0.4
        shape = [T(Hh + 1.6 * KT, c * 0.10), T(Hh + 2.4 * KT, -c * 0.60), T(Hh + 0.8 * KT, -c * 1.35 - 0.4), T(Hh - 2.6 * KT + sag, -c * 1.55 - 0.6),
                 T(Hh - 3.6 * KT + sag, -c * 0.80), T(Hh - 1.2 * KT, -c * 0.20), T(Hh - 0.6 * KT, c * 0.40)]
        cells = polygon(core.spline(shape, 4))
        inner = polygon([T(Hh + 1.2 * KT, -c * 0.30), T(Hh + 0.6 * KT, -c * 1.00), T(Hh - 1.4 * KT, -c * 0.95), T(Hh - 0.4 * KT, -c * 0.20)])
        layer("hood", {q: mat(spec["hood"], 2 if q in inner else 0) for q in cells})
    over_arm = {}
    if spec.get("mantle"):
        mmat = spec["mantle"]
        c = B["chest"] / 2.0
        Hh = B["torso"]
        trail = max(-1.5, min(2.2, vel[0] * 0.35))
        flick = math.sin(phase + 0.9) * 0.5 * CALM[0] + max(-1.5, min(1.5, vel[1] * 0.3))
        cells = polygon(core.spline([T(Hh + 0.5 * KT, -c * 0.65), T(Hh + 0.5 * KT, c * 0.65), T(Hh - 1.6 * KT, c + 0.7), T(Hh - 3.4 * KT, c + 0.8),
                                     T(Hh - 4.5 * KT, c * 0.30), T(Hh - 3.0 * KT, -c * 0.30), T(Hh - 4.0 * KT, -c * 0.80),
                                     T(Hh - 5.0 * KT + flick, -c - 1.7 - trail), T(Hh - 2.4 * KT, -c - 0.9), T(Hh - 0.6 * KT, -c - 0.1)], 4))
        if cells:
            top = min(p[1] for p in cells)
            mp = {}
            for p in cells:
                hem = (p[0], p[1] + 1) not in cells and p[1] > top + 3 and spec.get("mantle_trim")
                mp[p] = mat(spec["mantle_trim"]) if hem else mat(mmat)
            if J["an"][2][1] >= J["neck"][1] - 3:
                over_arm = mp                                  # a capelet lies over the upper arm unless the arm is raised
            else:
                layer("mantle", mp)
    if spec.get("medallion"):
        c = T(B["torso"] * 0.52, B["chest"] * 0.12)
        x, y = int(c[0]), int(c[1])
        med = spec["medallion"]
        if med == "cross":
            cells = {(x, y - 1): M["silver"][0], (x, y): M["silver"][0], (x, y + 1): M["silver"][1], (x, y + 2): M["silver"][2],
                     (x - 1, y): M["silver"][1], (x + 1, y): M["silver"][1]}
        else:
            cells = {(x, y): M[med][0], (x + 1, y): M[med][1], (x, y + 1): M[med][1], (x + 1, y + 1): M[med][2]}
        layer("medallion", cells)
    if spec.get("fur"):
        fmat = spec["fur"]
        c = T(B["torso"] - 0.9, 0.0)
        cells = disc(c, B["chest"] * spec.get("fur_size", 0.6), 2.5)
        low, high = {}, {}
        for p in cells:
            low[p[0]] = max(low.get(p[0], -999), p[1])
            high[p[0]] = min(high.get(p[0], 999), p[1])
        fur = {}
        for p in cells:
            if p[1] == low[p[0]] and p[0] % 3 == 0:
                continue
            fur[p] = mat(fmat, -1 if p[1] == high[p[0]] else 0)
        for x, y in low.items():
            if x % 3 == 1:
                fur[(x, y + 1)] = mat(fmat, 1)
        layer("fur", fur)
    shield_px = {}
    if spec.get("shield") and not opts.get("noweapon"):
        kind_s, shield_mat = spec["shield"]
        rows = shield_rows(kind_s)
        cx, cy = int(far[0] + 1), int(far[1] - len(rows) / 2 + 1)
        cells = {(cx - len(rows[0]) // 2 + x, cy + y): ch for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != "."}
        if info3 and cells:
            xs_, ys_ = [q[0] for q in cells], [q[1] for q in cells]
            cells, _ = rig3d.shield_cells(cells, ((min(xs_) + max(xs_) + 1) / 2.0, (min(ys_) + max(ys_) + 1) / 2.0), info3["shield"])
        shield_px = paint_codes(cells, shield_mat, spec.get("shield_trim", "gold"))
    layer("shield", shield_px)
    if spec.get("scarf"):
        smat = spec["scarf"]
        start = T(B["torso"] - 0.4 * KT, -B["chest"] * 0.28)
        pts = flow(start, 11.0 * KG, 150, phase + 0.6, vel, 1.7, 0.19)
        tail2 = flow(start, 7.5 * KG, 125, phase + 2.3, vel, 1.5, 0.19)
        wrap = polygon(core.spline([T(B["torso"] + 1.3 * KT, -B["chest"] * 0.34), T(B["torso"] + 1.4 * KT, B["chest"] * 0.36),
                                    T(B["torso"] - 0.6 * KT, B["chest"] * 0.46), T(B["torso"] - 2.0 * KT, B["chest"] * 0.10),
                                    T(B["torso"] - 1.7 * KT, -B["chest"] * 0.40)], 4))
        tails_px = {p: mat(smat, 2) for p in strand(tail2, 1.5, 0.5)}
        tails_px.update(lock_px(strand(pts, 1.9, 0.5), smat, 0))
        layer("scarf_tail", tails_px)
        layer("scarf", {p: mat(smat, -1 if (p[0], p[1] - 1) not in wrap else 0) for p in wrap})

    # ---- head
    skin = spec["skin"]
    female = J["female"]
    bald = spec.get("key") == "idris"
    face_cols = {"0": M[skin][0], "1": M[skin][1], "2": M[skin][2], "3": M[skin][3], "L": INK,
                 "B": M[skin][2] if bald else M[hair_mat][2], "W": M["white"][0], "I": M[spec.get("eyes", "navy")][2], "M": INK, "D": M[skin][2],
                 "P": _h(spec.get("lips", "#BC5F64")), "Q": _h("#DB8773"), "K": _h("#DB8773"), "H": M[hair_mat][1],
                 "F": M[skin][2], "S": M[skin][2], "G": M["gold"][1], "V": _h("#944068"), "C": M[spec.get("paint", "teal")][1],
                 "9": M[{"deepskin": "brownskin", "brownskin": "tan"}.get(skin, skin)][0]}

    def hair_px(cells, name):
        bias = {"a": -1, "b": 0, "c": 1, "d": 2}
        fixed = {"t": M["gold"][1], "r": M[spec.get("tie", "teal")][1]}
        return {p: fixed[ch] if ch in fixed else mat(name, bias[ch], 0) for p, ch in cells.items()}      # the grid's letters are the tones
    skin_only = {p: face_cols[ch if ch in "01239" else "0"] for p, ch in H["face"].items()}
    layer("head", skin_only)
    if "back" in H:
        at = next((i for i, t in enumerate(L) if t[0] in ("arm_far", "leg_far", "torso")), len(L))
        L.insert(at, ("hair_back", hair_px(H["back"], hair_mat), True))
    top_hair = hair_px(sheen(H["hair"], H["face"]), hair_mat)
    streams = any(not t.get("front") for t in cut.get("tails", []))
    if lift >= 0.5 and not streams and not spec.get("headgear") and not spec.get("hood"):
        top_hair.update({q: v for q, v in ruffle(H["hair"], hair_mat).items() if q not in H["face"]})
    layer("hair", top_hair, "outer")             # hair never cuts a line into the face
    if "beard" in H:
        layer("beard", hair_px(H["beard"], spec["beard"][1]), "outer")
    features = {p: face_cols[ch] for p, ch in H["face"].items() if ch not in "01239" and p not in H["hair"]
                and not (ch in "BH" and any((p[0] + dx, p[1] + dy) in H["hair"] for dx, dy in ((0, -1), (-1, 0), (1, 0))))}
    covered = H.get("beard", {}) if expr not in ("shout", "pain", "grit") else {}
    features.update({p: face_cols[ch] for p, ch in H["mouth"].items() if p in H["face"] and p not in covered})
    layer("eyes", features, False)
    if tail_front:
        layer("braid", tail_front)
    if "headgear" in H:
        gmat = spec["headgear"][1]
        layer("headgear", {p: M["gold"][1] if ch == "t" else mat(gmat, {"a": -1, "b": 0, "c": 1, "d": 2}[ch], 0) for p, ch in H["headgear"].items()})
    if "earring" in H:
        layer("earring", paint_codes(H["earring"], "gold"), "outer")

    # ---- near side
    layer("arm_near", banded(masks["arm_n"], spec["arms"], False, spec["torso"], True, spec.get("hem", spec.get("trim"))))
    if spec.get("pauldron"):
        pmat, r = spec["pauldron"]
        c = add(J["an"][0], (-0.4, 0.4))
        p_cells = dome(c, r * KW * (1.0 + B.get("yoke", 0.0) * 0.5), J["an"])
        pp = shade(p_cells, pmat)
        for p in p_cells:
            if (p[0], p[1] + 1) not in p_cells:
                pp[p] = mat(spec["pauldron_trim"]) if "pauldron_trim" in spec else mat(pmat, 2)
        layer("pauldron_near", pp)
    if bow:
        face_ = set(H["face"])
        layer("bow", {q: c for q, c in wpx.items() if q not in face_})
        layer("string", {} if opts.get("nostring") else {q: c for q, c in string.items() if q not in face_}, False)
        layer("fist_far", banded(masks["fist_f"], [(1.0, spec["hands"])], False))
    else:
        if spec.get("tassel") and wpx:                                      # a ribbon under the weapon head
            tmat, length, back_off = spec["tassel"]
            a = snapped(grounded(spec, kind, hand, angle))
            root = sub(tip, vec(a, back_off * core.shape()["gear"]))
            drag = (vel[0] + math.cos(math.radians(a)) * 0.6, vel[1])
            one = flow(root, length * KG, 118, phase + 0.4, drag, 1.5, 0.2)
            two = flow(root, length * 0.65 * KG, 92, phase + 2.2, drag, 1.4, 0.2)
            px = {q: mat(tmat, 2) for q in strand(two, 1.1, 0.5, 0.2)}
            px.update(lock_px(strand(one, 1.4, 0.5, 0.25), tmat, 0))
            layer("tassel", {q: c for q, c in px.items() if q not in set(H["face"])})
        layer("weapon", wpx)
    if kind or True:
        layer("fist_near", banded(masks["fist_n"], [(1.0, spec["hands"])], False))
    if two and show:
        layer("fist_grip", banded(masks["fist_f"], [(1.0, spec["hands"])], False))

    # ---- a raised arm, and a weapon that would cross the face, pass behind the head
    names = [n for n, _, _ in L]
    face = H["face"]
    move = []
    arm_over_face = sum(q in face for t in L if t[0] in ("arm_near", "fist_near", "fist_grip") for q in t[1])
    if J["an"][2][1] < J["neck"][1] - 3 or (bow and (pose["draw"] or 0) > 0) or arm_over_face >= 5:
        move += ["arm_near", "pauldron_near", "fist_near", "fist_grip"]
        if not bow:
            move += ["weapon"]
    if not bow and sum(q in face for q in wpx) >= 5:
        move += ["weapon"]
    if "weapon" in move:
        move.append("tassel")
    if over_arm:
        under = [t for t in L if t[0] in ("arm_near", "pauldron_near")]
        L = [t for t in L if t[0] not in ("arm_near", "pauldron_near")]
        at = [n for n, _, _ in L].index("head")
        L[at:at] = under + [("mantle", over_arm, True)]
        move = [n for n in move if n not in ("arm_near", "pauldron_near")]
    if move:
        moved = [t for t in L if t[0] in move]
        L = [t for t in L if t[0] not in move]
        at = [n for n, _, _ in L].index("head")
        order = {"tassel": -1, "weapon": 0, "arm_near": 1, "pauldron_near": 2, "fist_near": 3, "fist_grip": 4}
        moved.sort(key=lambda t: order[t[0]])                       # weapon first, the arm and hand over it
        L[at:at] = moved

    # ---- limbs that the 3D turn has carried in front of, or behind, the trunk
    if info3:
        o = info3["order"]

        def shift(names, before):
            nonlocal L
            moved = [t for t in L if t[0] in names]
            rest = [t for t in L if t[0] not in names]
            at = next((i for i, t in enumerate(rest) if t[0] == before), len(rest))
            L = rest[:at] + moved + rest[at:]
        if o["far_front"]:
            shift(("arm_far", "fist_far"), "head")
        if o["near_back"]:
            shift(("arm_near", "pauldron_near", "fist_near", "fist_grip"), "leg_far")        # the weapon stays in front, or only its tip shows
        if o["legs_swap"]:
            i, j = [k for k, t in enumerate(L) if t[0] in ("leg_far", "leg_near")][:2] or (0, 0)
            if i != j:
                L[i], L[j] = L[j], L[i]

    # ---- nothing worn on the shoulder or body may hide the face (arms and weapons are handled by the layer order above)
    seen = set(H["face"]) | set(H.get("beard", {}))
    names = [t[0] for t in L]
    if "head" in names:
        head_at = names.index("head")
        L = [(n, {q: c for q, c in px.items() if q not in seen} if i > head_at and n in ("pauldron_near", "mantle", "fur", "scarf") else px, r)
             for i, (n, px, r) in enumerate(L)]

    full = L
    if not opts.get("fat"):
        L = slim(L, J)                                           # the 1 px inset toward the centre line
    L = reattach(soften(L), full)

    # ---- compose under the render law
    canvas, lines = LAW.compose(L)
    if spec.get("colours"):
        canvas = {p: spec["colours"].get(c, c) for p, c in canvas.items()}
        for q in lines:                                          # the colour budget never turns a line into a fill colour
            if q in canvas and canvas[q] not in LAW.lines:
                c = canvas[q]
                canvas[q] = min(LAW.lines, key=lambda k: sum((k[i] - c[i]) ** 2 for i in range(3)) + (0 if st.luma(k) <= st.luma(c) else 9000))
    box = bbox(canvas)
    back_fx, front_fx = {}, {}
    for e in pose["fx"]:
        px, front = fx_pixels(spec, scale_fx(e, KG), J, tip, hand, box)
        (front_fx if front else back_fx).update(px)
    out = np.zeros((CH, CW, 4), np.uint8)

    def stamp(px, only_empty=False):
        for (x, y), c in px.items():
            if 0 <= x < CW and 0 <= y < CH and not (only_empty and out[y, x, 3]):
                out[y, x] = c + (255,)
    stamp(canvas)
    stamp(back_fx, True)
    stamp({q: c for q, c in front_fx.items() if q[1] <= GROUND})
    despeckle(out)
    if not opts.get("noshadow"):
        shadow(out, J, pose)
    info = dict(J=J, tip=tip, hand=hand, body=set(canvas), canvas=canvas, lines=lines, layers=[(n, px) for n, px, _ in L])
    return out, info


def bbox(canvas):
    xs = [p[0] for p in canvas]
    ys = [p[1] for p in canvas]
    return (min(xs), min(ys), max(xs), max(ys))


def despeckle(a):
    """Remove opaque pixels without any opaque 8-neighbour."""
    for _ in range(3):
        op = a[..., 3] > 0
        p = np.pad(op, 1)
        n = sum(p[1 + dy:1 + dy + op.shape[0], 1 + dx:1 + dx + op.shape[1]].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        iso = op & (n == 0)
        if not iso.any():
            return
        a[iso] = 0


def fallen_cape(a, name, cx, half, height, lift, side, table):
    """Cloth bunched under a fallen body: three soft folds that spill past it on one side, drawn behind the figure."""
    y1 = GROUND - 0.2 - lift
    local = [(-1.0, 0.0), (-0.86, -0.34), (-0.62, -0.22), (-0.40, -0.74), (-0.16, -0.40), (0.10, -1.0), (0.34, -0.52),
             (0.52, -0.66), (0.78, -0.24), (1.0, -0.30), (0.88, 0.0), (0.40, 0.0), (0.0, -0.10), (-0.50, 0.0)]
    pts = [(cx + x * half * side, y1 + y * height) for x, y in local]
    cells = {p for p in polygon(core.spline(pts, 4)) if p[1] < GROUND}
    ramp = M[name]
    for x, y in cells:
        t = ((x - cx) * side) / max(1.0, half)
        crease = abs(t + 0.28) < 0.09 or abs(t - 0.30) < 0.09
        rim = (x, y - 1) not in cells
        low = (x, y + 1) not in cells or crease
        c = ramp[2] if low and not rim else (ramp[0] if rim and not crease and (x - 1, y) in cells else ramp[1])
        c = table.get(c, c)
        a[y, x] = c + (255,)
    for x, y in cells:
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if q not in cells and 0 <= q[0] < CW and 0 <= q[1] < GROUND and not a[q[1], q[0], 3]:
                a[q[1], q[0]] = INK + (255,)


def shadow(a, J, pose):
    xs = [J["ln"][2][0], J["lf"][2][0] + J["B"]["foot"]]
    cx = int(round(sum(xs) / 2.0))
    gap = GROUND - (max(J["ln"][2][1], J["lf"][2][1]) + 2)
    rx = max(6, int((abs(xs[1] - xs[0])) * 0.5) + 4 - int(max(0, gap) * 0.4))
    for y, shrink in ((GROUND, 0), (GROUND + 1, 3)):
        w = rx - shrink
        for x in range(cx - w, cx + w + 1):
            if 0 <= x < CW and not a[y, x, 3]:
                a[y, x] = INK + (255,)
