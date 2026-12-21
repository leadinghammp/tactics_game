#!/usr/bin/env python3
"""fe_battle3.py - fe_battle2 plus rules learned from the free asset packs (see references/free-asset-study.md):
body scaled to ~40 px, <=16 colours per character with two shared outline tones, crescent smear effects,
silhouette/red hit flash with impact burst, airborne death with dropped weapon, uniform frame timing.
Original doc: fe_battle2 - joint-driven battle sprites. Each pose is a set of joint positions (head, chest, pelvis, shoulders,
elbows, hands, hips, knees, ankles, toes). Tapered tubes follow the joints so limbs bend at real angles, the torso
leans, and weight shifts between legs. Hand-placed detail (collar, belt, plates, folds, hair, face) is positioned
relative to the body axis. Output: .png frames, sheets and .gif previews (pixel-art images are always .png)."""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import math
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_battle as fb                                         # noqa: E402
from fe_battle import Part, shadow, wield, bres, CELL, GROUND, TICKS   # noqa: E402

LIGHT = (-0.6, -0.8)
SC = 0.86        # body scale about the feet: references are 37-42 px tall, ours was 53
WS = 0.92        # limb width scale
CX, CY = 32.0, 56.0


def tube(p, pts, widths, mats):
    """Tapered limb along a polyline. widths: width at each point. mats: [(frac_end, slot)]. Lit side toward LIGHT."""
    if len(pts) == 1:
        pts = [pts[0], pts[0]]
        widths = [widths[0], widths[0]]
    segs, total = [], 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0) or 1e-6
        segs.append((x0, y0, x1, y1, total, L))
        total += L
    total = total or 1e-6
    for i, (x0, y0, x1, y1, t0, L) in enumerate(segs):
        dx, dy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -dy, dx
        if nx * LIGHT[0] + ny * LIGHT[1] < 0:
            nx, ny = -nx, -ny
        n = max(3, int(L * 4))
        for k in range(n + 1):
            u = k / n
            cx, cy = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            w = widths[i] + (widths[i + 1] - widths[i]) * u
            frac = (t0 + L * u) / total
            slot = next(s for (f, s) in mats if frac <= f + 1e-9)
            r = w / 2.0
            for y in range(int(cy - r) - 1, int(cy + r) + 2):
                for x in range(int(cx - r) - 1, int(cx + r) + 2):
                    ox, oy = x - cx, y - cy
                    if ox * ox + oy * oy <= r * r + 0.25:
                        side = (ox * nx + oy * ny) / max(r, 0.5)
                        tone = 0 if side > 0.38 else (2 if side < -0.4 else 1)
                        if slot == "S":
                            tone = {0: 0, 1: 1, 2: 3}[tone]
                        p.put(x, y, slot, tone)
    return p


def poly(p, pts, slot, tone=1):
    ys = [y for _, y in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
            if (ya <= y + 0.5 < yb) or (yb <= y + 0.5 < ya):
                xs.append(xa + (y + 0.5 - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            for x in range(int(math.ceil(a - 0.5)), int(math.floor(b - 0.5)) + 1):
                p.put(x, y, slot, tone)
    return p


def rows_of(p, slot):
    d = {}
    for (x, y), (s, t) in p.px.items():
        if s == slot:
            d.setdefault(y, []).append(x)
    return d


# ================================================================================================ POSES
def J(**kw):
    return kw


POSES = {
    "stand": J(head=(27, 8), chest=(32, 22), pelvis=(31, 36), sn=(37, 23), sf=(26, 23), en=(39, 30), hn=(44, 33), ef=(23, 30), hf=(25, 37),
               ln=((34, 36), (38, 46), (37, 54), (42, 56)), lf=((29, 36), (25, 46), (22, 54), (27, 56)), aim=(0.8, -0.6)),
    "raise": J(head=(25, 9), chest=(30, 22), pelvis=(30, 36), sn=(35, 23), sf=(24, 23), en=(41, 19), hn=(42, 12), ef=(22, 29), hf=(20, 34),
               ln=((33, 36), (36, 46), (35, 54), (40, 56)), lf=((28, 36), (23, 45), (20, 54), (25, 56)), aim=(-0.8, -0.6), sweep=2),
    "smear": J(head=(27, 9), chest=(32, 22), pelvis=(31, 36), sn=(37, 23), sf=(26, 23), en=(44, 20), hn=(49, 14), ef=(24, 29), hf=(22, 34),
               ln=((34, 36), (39, 46), (38, 54), (43, 56)), lf=((29, 36), (24, 46), (21, 54), (26, 56)), aim=(0.85, -0.5), sweep=1),
    "strike": J(head=(27, 11), chest=(32, 24), pelvis=(28, 37), sn=(37, 25), sf=(26, 25), en=(43, 26), hn=(48, 27), ef=(23, 31), hf=(18, 29),
                ln=((32, 37), (40, 43), (39, 54), (44, 56)), lf=((27, 37), (20, 46), (12, 53), (17, 56)), aim=(1, 0), sweep=4),
    "over": J(head=(27, 13), chest=(32, 26), pelvis=(28, 38), sn=(37, 27), sf=(26, 27), en=(41, 33), hn=(43, 39), ef=(23, 33), hf=(19, 31),
              ln=((32, 38), (40, 44), (39, 54), (44, 56)), lf=((27, 38), (20, 47), (12, 53), (17, 56)), aim=(0.8, 0.6), sweep=4),
    "hurt": J(head=(22, 10), chest=(29, 23), pelvis=(31, 36), sn=(34, 24), sf=(23, 25), en=(37, 29), hn=(35, 35), ef=(20, 25), hf=(17, 19),
              ln=((34, 36), (37, 46), (40, 54), (45, 56)), lf=((29, 36), (25, 45), (21, 54), (26, 56)), aim=(0.5, 0.85), sweep=1),
    "crouch": J(head=(19, 16), chest=(26, 29), pelvis=(30, 42), sn=(31, 30), sf=(21, 31), en=(34, 35), hn=(36, 40), ef=(18, 36), hf=(16, 41),
                ln=((33, 42), (41, 46), (37, 54), (42, 56)), lf=((28, 42), (21, 48), (23, 54), (28, 56)), aim=(0.7, 0.7), sweep=3),
    "kneel": J(head=(17, 24), chest=(25, 35), pelvis=(29, 46), sn=(30, 36), sf=(20, 37), en=(32, 42), hn=(34, 48), ef=(18, 43), hf=(17, 48),
               ln=((32, 46), (39, 52), (34, 55), (39, 56)), lf=((28, 47), (22, 53), (21, 55), (26, 56)), aim=(0.6, 0.8), sweep=4),
    "coil": J(head=(23, 11), chest=(28, 24), pelvis=(30, 38), sn=(33, 25), sf=(22, 26), en=(28, 31), hn=(23, 35), ef=(20, 32), hf=(18, 37),
              ln=((34, 38), (41, 46), (38, 54), (43, 56)), lf=((28, 38), (21, 46), (19, 54), (24, 56)), aim=(-1.0, -0.15), sweep=3),
    "leap": J(head=(28, 3), chest=(33, 17), pelvis=(30, 31), sn=(38, 18), sf=(27, 18), en=(43, 14), hn=(46, 8), ef=(24, 23), hf=(21, 27),
              ln=((33, 31), (41, 37), (38, 45), (43, 47)), lf=((28, 31), (24, 39), (18, 44), (23, 46)), aim=(0.5, -0.85), sweep=5),
    "stagger": J(head=(25, 13), chest=(30, 25), pelvis=(32, 37), sn=(35, 26), sf=(24, 27), en=(38, 32), hn=(37, 38), ef=(22, 33), hf=(20, 39),
                 ln=((35, 37), (40, 46), (41, 54), (46, 56)), lf=((30, 37), (26, 46), (23, 54), (28, 56)), aim=(0.4, 0.9), sweep=2),
    "collapse": J(head=(20, 29), chest=(27, 40), pelvis=(31, 49), sn=(32, 41), sf=(22, 42), en=(35, 46), hn=(37, 52), ef=(20, 47), hf=(21, 52),
                  ln=((33, 49), (41, 53), (35, 56), (40, 56)), lf=((29, 49), (23, 54), (20, 56), (25, 56)), aim=(0.3, 0.95), sweep=4),
    "draw": J(head=(28, 9), chest=(32, 23), pelvis=(31, 36), sn=(37, 24), sf=(26, 24), en=(44, 24), hn=(50, 24), ef=(30, 27), hf=(35, 22),
              ln=((34, 36), (39, 46), (38, 54), (43, 56)), lf=((29, 36), (24, 46), (20, 54), (25, 56)), aim=(1, 0), sweep=1),
    "release": J(head=(27, 9), chest=(31, 23), pelvis=(30, 36), sn=(36, 24), sf=(25, 24), en=(43, 24), hn=(49, 24), ef=(27, 26), hf=(25, 23),
                 ln=((33, 36), (38, 46), (37, 54), (42, 56)), lf=((28, 36), (23, 46), (19, 54), (24, 56)), aim=(1, 0), sweep=3),
    "launch": J(head=(12, 18), chest=(21, 28), pelvis=(30, 35), sn=(26, 28), sf=(18, 30), en=(22, 22), hn=(19, 17), ef=(13, 25), hf=(10, 21),
                ln=((33, 35), (41, 40), (45, 47), (49, 49)), lf=((29, 36), (35, 43), (37, 50), (41, 52)), aim=(0.5, 0.85), sweep=6),
    "launch2": J(head=(8, 26), chest=(17, 34), pelvis=(27, 40), sn=(22, 34), sf=(14, 37), en=(18, 29), hn=(15, 26), ef=(9, 33), hf=(6, 30),
                 ln=((30, 40), (38, 43), (43, 49), (47, 50)), lf=((26, 41), (33, 47), (37, 52), (41, 53)), aim=(0.5, 0.85), sweep=6),
    "land": J(head=(3, 39), chest=(16, 49), pelvis=(27, 51), sn=(18, 47), sf=(17, 51), en=(23, 48), hn=(28, 49), ef=(22, 53), hf=(27, 53),
              ln=((29, 51), (36, 50), (41, 53), (45, 54)), lf=((27, 52), (33, 54), (38, 55), (42, 56)), aim=(1, 0), sweep=0),
    "flat": J(head=(2, 41), chest=(15, 51), pelvis=(27, 51), sn=(17, 48), sf=(17, 53), en=(22, 49), hn=(27, 50), ef=(22, 54), hf=(27, 54),
              ln=((29, 51), (37, 51), (43, 52), (47, 52)), lf=((27, 52), (35, 53), (41, 54), (45, 54)), aim=(1, 0), sweep=0),
}
AIM_STAND = {"staff": (0.12, -1.0), "axe": (0.55, -0.83)}
LENGTH = {"sword": 19, "dagger": 14, "axe": 17, "staff": 24, "bow": 10}
SMEAR_ARC = [(34, 12), (37, 9), (41, 7), (46, 6), (51, 6), (55, 8), (58, 11), (61, 15), (62, 20)]


HEAD = ["....ccbbbc...",
        "..ccbaaabbc..",
        ".cbaaabbbbbc.",
        "cbaaabbbbbbdc",
        "cbaabbbbbdd02",
        "cbabbbbdd0002",
        "cbabbd0220002",
        "cbbbd000YY002",
        "cbbd000010002",
        "cbbd000001220",
        ".cbd000000102",
        ".cbd000033012",
        "..cdd.0000112",
        "...cd..111332"]


def swap(rows, i, new):
    return [new if k == i else r for k, r in enumerate(rows)]


# Face window: columns 5-11, rows 5-12 of the head. Expressions are (col, row, char) overrides on that window.
TEMPER = {"calm": [], "gentle": [(7, 10, "5"), (10, 10, "5")], "stern": [(7, 6, "5"), (8, 6, "5"), (9, 6, "5"), (7, 11, "5"), (10, 11, "5")],
          "grumpy": [(6, 6, "X"), (7, 6, "X"), (8, 6, "X"), (9, 6, "X"), (7, 12, "5"), (10, 12, "5")],
          "smirk": [(10, 10, "5"), (9, 5, "2")]}
STATE = {None: [], "blink": [(8, 7, "5"), (9, 7, "5")],
         "focus": [(7, 6, "X"), (8, 6, "X"), (9, 6, "5"), (8, 11, "5"), (9, 11, "5")],
         "shout": [(7, 6, "X"), (8, 6, "X"), (9, 7, "5"), (8, 11, "Y"), (9, 11, "Y"), (8, 12, "5"), (9, 12, "5")],
         "grit": [(7, 6, "X"), (8, 6, "X"), (9, 6, "5"), (7, 11, "5"), (8, 11, "W"), (9, 11, "W"), (10, 11, "5")],
         "wince": [(8, 7, "X"), (9, 7, "X"), (7, 6, "X"), (8, 6, "5"), (8, 11, "Y"), (9, 11, "Y"), (8, 12, "5")],
         "wide": [(8, 7, "Y"), (9, 7, "Y"), (8, 8, "Y"), (9, 5, "2"), (10, 5, "2"), (9, 11, "Y")],
         "closed": [(8, 7, "5"), (9, 7, "5"), (8, 11, "5"), (9, 11, "5"), (7, 6, "0")],
         "pain": [(8, 7, "X"), (9, 7, "X"), (7, 6, "X"), (8, 5, "5"), (7, 11, "5"), (8, 11, "Y"), (9, 11, "Y"), (10, 11, "5"), (8, 12, "5"), (9, 12, "5")]}


EAR = [(5, 8, "2"), (5, 9, "3"), (4, 9, "d")]


def face_rows(temper="calm", state=None):
    rows = [list(r) for r in HEAD]
    for (x, y, ch) in EAR + TEMPER[temper] + STATE[state]:
        rows[y][x] = ch
    return ["".join(r) for r in rows]


def head_part(style, state=None, beard=False, temper="calm"):
    rows = face_rows(temper, state)
    if style == "bald":
        mp = {"a": "0", "b": "0", "c": "1", "d": "2", "e": "3"}
        rows = ["".join(mp.get(ch, ch) for ch in r) for r in rows]
    if beard:
        out = []
        for i, r in enumerate(rows):
            r = list(r)
            for x in range(len(r)):
                ch = r[x]
                if i >= 12 or (i == 11 and (x <= 6 or x >= 10)) or (i == 10 and x <= 5) or (i == 9 and x <= 4):
                    if ch in "01":
                        r[x] = "a" if (x + i) % 5 == 0 else "b"
                    elif ch in "234":
                        r[x] = "d"
            out.append("".join(r))
        rows = out
    return Part().ascii(rows)


def crescent(p, cx, cy, r, a0, a1, wmax, fade=False):
    """Tapered three-tone crescent swept from angle a0 to a1 (radians, image coords). Outer rim lightest."""
    steps = int(abs(a1 - a0) * r * 2.2) + 4
    for i in range(steps + 1):
        t = i / steps
        w = wmax * (t ** 0.75) * (1.0 if t < 0.92 else max(0.35, (1 - t) / 0.08))
        if w < 0.6:
            continue
        ang = a0 + (a1 - a0) * t
        if fade and i % 7 in (3, 4):
            continue
        d = 0.0
        while d <= w:
            rr = r + 2 - d
            x = int(round(cx + math.cos(ang) * rr)); y = int(round(cy + math.sin(ang) * rr))
            f = d / max(w, 0.1)
            tone = 0 if f < 0.34 else (1 if f < 0.74 else 2)
            if fade:
                tone = min(2, tone + 1)
            p.put(x, y, "W", tone)
            d += 0.5
    return p


def burst(p, cx, cy, stage):
    """Impact burst on the hit point: stage 0 = star, stage 1 = broken ring with sparks."""
    if stage == 0:
        for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
            p.put(cx + dx, cy + dy, "W", 3)
        for k in range(2, 6):
            for dx, dy in [(k, 0), (-k, 0), (0, k), (0, -k)]:
                p.put(cx + dx, cy + dy, "W", 3 if k < 5 else 1)
        for k in range(2, 4):
            for dx, dy in [(k, k), (-k, k), (k, -k), (-k, -k)]:
                p.put(cx + dx, cy + dy, "W", 0)
    else:
        for i in range(16):
            if i % 4 == 3:
                continue
            a = i * math.pi / 8
            p.put(int(round(cx + math.cos(a) * 6)), int(round(cy + math.sin(a) * 6)), "W", 1)
        for (dx, dy) in [(9, -3), (-8, -5), (3, -9), (8, 6), (-4, 8)]:
            p.put(cx + dx, cy + dy, "W", 0)
    return p


def build(cfg):
    pose = POSES[cfg.get("pose", "stand")]
    sx, sy = cfg.get("shift", 0), cfg.get("bob", 0)

    def S(pt):
        return (int(round(CX + (pt[0] + sx - CX) * SC)), int(round(CY + (pt[1] + sy - CY) * SC)))
    head0 = S(pose["head"]); head0 = (int(round(head0[0])), int(round(head0[1]))); chest = S(pose["chest"]); pelvis = S(pose["pelvis"])
    sn, sf, en, hn, ef, hf = (S(pose[k]) for k in ("sn", "sf", "en", "hn", "ef", "hf"))
    ln = [S(q) for q in pose["ln"]]; lf = [S(q) for q in pose["lf"]]
    weapon = cfg.get("weapon", "sword")
    style = cfg.get("hair_style", "short")
    armor, robe, leather = cfg.get("armor"), cfg.get("robe"), cfg.get("leather_legs")
    legmat, torsomat = ("B" if leather else "K"), ("M" if armor else "K")

    ax, ay = pelvis[0] - chest[0], pelvis[1] - chest[1]
    L = math.hypot(ax, ay); ux, uy = ax / L, ay / L
    nx, ny = -uy, ux
    if nx < 0:
        nx, ny = -nx, -ny

    def at(a, b):
        a, b = a * SC, b * SC
        return (int(round(chest[0] + ux * a + nx * b)), int(round(chest[1] + uy * a + ny * b)))

    # ---- shadow
    low = max(ln[3][0], lf[3][0]); lowl = min(ln[2][0], lf[2][0]) - 2
    sh = shadow((low + lowl) // 2 + 1, GROUND, max(14, (low - lowl) // 2 + 6), 3)

    # ---- legs
    def leg(joints):
        hip, knee, ankle, toe = joints
        p = Part()
        tube(p, [hip, knee], [7.2 * WS, 6.0 * WS], [(1.0, legmat)])
        tube(p, [knee, ankle], [5.6 * WS, 4.0 * WS], [(0.75, "B" if leather else "M"), (1.0, "K")])
        tube(p, [ankle, toe], [4.0 * WS, 3.0 * WS], [(1.0, "K")])
        kx, ky = knee
        if not leather:
            p.put(kx - 1, ky - 1, "M", 0)
            p.put(kx, ky - 1, "M", 0)
        cx = int(ankle[0] + (knee[0] - ankle[0]) * 0.28); cy = int(ankle[1] + (knee[1] - ankle[1]) * 0.28)
        for k in range(-2, 3):
            p.put(cx + k, cy, "T", 1)
        p.outline()
        return p
    leg_f, leg_n = leg(lf), leg(ln)

    # ---- torso
    tor = Part()
    tube(tor, [(chest[0] + 1, chest[1] + 1), ((chest[0] + pelvis[0]) // 2 + 1, (chest[1] + pelvis[1]) // 2), pelvis],
         [14.0 * WS, 10.5 * WS, 10.5 * WS], [(1.0, torsomat)])
    for sh_pt in (sn, sf):
        tube(tor, [(sh_pt[0], sh_pt[1] + 1)], [5.2], [(1.0, "M" if armor else "K")])
    tube(tor, [(sf[0] + 1, sf[1] + 1), (sn[0] - 1, sn[1] + 1)], [4.6, 4.6], [(1.0, torsomat)])
    if armor:
        for a in (5, 9):
            for b in range(-5, 6):
                x, y = at(a, b)
                if (x, y) in tor.px:
                    tor.put(x, y, "M", 3)
        for b in range(-5, 5):
            x, y = at(1, b)
            if (x, y) in tor.px:
                tor.put(x, y, "M", 0)
    for b in range(-3, 4):                                           # gold collar band
        x, y = at(0, b)
        tor.put(x, y, "T", 1)
    for a, b in [(1, -2), (2, -1), (3, 0), (2, 1), (1, 2)]:
        x, y = at(a + 1, b)
        tor.put(x, y, "T", 1)
    for a in (11, 12):                                               # belt
        for b in range(-6, 7):
            x, y = at(a, b)
            if (x, y) in tor.px:
                tor.put(x, y, "T", 1 if a == 11 else 2)
    for (a, b) in [(11, 0), (12, 0), (11, 1)]:
        x, y = at(a, b)
        tor.put(x, y, "T", 0 if a == 11 else 3)
    for (a, b) in [(5, -3), (6, -2), (7, -2)]:                       # chest fold
        x, y = at(a, b)
        if (x, y) in tor.px:
            tor.put(x, y, "K" if not armor else "M", 3)
    tor.outline()

    neck = Part()
    hx0, hy0 = head0
    tube(neck, [(hx0 + 8, hy0 + 12), (chest[0] + 2, chest[1] + 1)], [3.5, 4.0], [(1.0, "S")])
    neck.outline()

    # ---- arms
    def arm(sh, el, hd):
        p = Part()
        tube(p, [sh, el], [5.0 * WS, 4.4 * WS], [(1.0, "M" if armor else "K")])
        tube(p, [el, hd], [4.4 * WS, 3.4 * WS], [(0.7, "M"), (1.0, "S")])
        tube(p, [hd], [3.4], [(1.0, "S")])
        p.outline()
        return p
    arm_f, arm_n = arm(sf, ef, hf), arm(sn, en, hn)

    # ---- tabard: cloth hanging from the belt over the upper thighs
    tab = Part()
    if cfg.get("tabard", not (robe or leather)):
        tl = cfg.get("tabard_len", 9)
        poly(tab, [at(11, -4.5), at(11, 5.5), at(11 + tl, 6.5), at(11 + tl + 1, -3.5)], "C", 1)
        for y, xs in rows_of(tab, "C").items():
            xs.sort()
            for x in xs[:2]:
                tab.put(x, y, "C", 0)
            for x in xs[-2:]:
                tab.put(x, y, "C", 2)
        for (x, y) in list(tab.px):
            pass
        lo = max(y for (_, y) in tab.px) if tab.px else 0
        for (x, y), v in list(tab.px.items()):
            if y >= lo - 1:
                tab.put(x, y, "T", 1 if y == lo - 1 else 2)
        x0, y0 = at(12, 0); x1, y1 = at(10 + tl, 0)
        tab.line([(x0, y0), (x1, y1)], "C", 3)
        tab.outline()

    # ---- head, hair, hat
    hrot = cfg.get("head_rot", 0)
    hd = head_part(style, cfg.get("expr"), cfg.get("beard", False), cfg.get("temper", "calm")).moved(hx0, hy0)
    hox, hoy = hx0 - 28, hy0 - 12
    hair = fb.hair_back(style).moved(hox, hoy)
    hatp = fb.hat().moved(hox, hoy) if style == "hat" else Part()
    if hrot:
        ccx, ccy = hx0 + 6, hy0 + 7
        for part in (hd, hair, hatp):
            part.px = {(ccx + (y - ccy), ccy - (x - ccx)): v for (x, y), v in part.px.items()}

    # ---- cape
    cap = Part()
    if cfg.get("cape", True) and cfg.get("pose") not in ("land", "flat"):
        fl = cfg.get("flutter", 0)
        sw = pose.get("sweep", 0) + fl
        pts = [(chest[0] + 1, chest[1] - 1), (sf[0] - 3, sf[1]), (sf[0] - 6 - sw, sf[1] + 12), (pelvis[0] - 12 - sw, 51 + fl),
               (pelvis[0] - 8 - sw, 55), (pelvis[0] - 4 - sw // 2, 52 + fl), (pelvis[0] - 1, 55), (pelvis[0] + 1, 44), (chest[0] + 2, chest[1] + 8)]
        poly(cap, pts, "C", 1)
        for y, xs in rows_of(cap, "C").items():
            xs.sort()
            if y < 44:
                for x in xs[:2]:
                    cap.put(x, y, "C", 0)
            for x in xs[-3:]:
                if y > chest[1] + 4:
                    cap.put(x, y, "C", 2)
        cap.line([(sf[0] - 3, sf[1] + 4), (sf[0] - 6 - sw, sf[1] + 13), (pelvis[0] - 11 - sw, 49)], "C", 3)
        cap.line([(chest[0] - 2, chest[1] + 5), (pelvis[0] - 6 - sw, 50)], "C", 2)
        cap.outline()

    # ---- robe skirt
    skirt = Part()
    if robe:
        w, hem = pelvis, 55
        fwd = (ln[1][0] - 38) // 2
        poly(skirt, [(w[0] - 6, w[1] - 2), (w[0] + 6, w[1] - 2), (w[0] + 12 + fwd, hem), (w[0] - 14, hem)], "C", 1)
        for y, xs in rows_of(skirt, "C").items():
            xs.sort()
            for x in xs[:3]:
                skirt.put(x, y, "C", 0)
            for x in xs[-4:]:
                skirt.put(x, y, "C", 2)
        skirt.line([(w[0] - 2, w[1] + 3), (w[0] - 5, hem - 1)], "C", 3)
        skirt.line([(w[0] + 3, w[1] + 3), (w[0] + 6 + fwd // 2, hem - 1)], "C", 3)
        for x in range(w[0] - 14, w[0] + 13 + fwd):
            skirt.put(x, hem, "T", 1)
        skirt.outline()

    # ---- weapon
    bl = Part()
    ax_, ay_ = pose["aim"]
    if cfg.get("pose", "stand") == "stand" and weapon in AIM_STAND:
        ax_, ay_ = AIM_STAND[weapon]
    if weapon == "staff" and cfg.get("pose") in ("raise", "smear"):
        ax_, ay_ = {"raise": (-0.1, -1.0), "smear": (0.3, -1.0)}[cfg["pose"]]
    if cfg.get("pose") == "coil":
        ax_, ay_ = {"staff": (-0.3, -1.0), "bow": (0, 0.01)}.get(weapon, (-0.85, 0.5))
    n = math.hypot(ax_, ay_)
    ax_, ay_ = ax_ / n, ay_ / n
    ln_w = LENGTH[weapon]
    if cfg.get("pose") in ("strike", "over"):
        ln_w = min(ln_w, 62 - hn[0])
    if ay_ < 0 and hn[1] + ay_ * ln_w < 5:
        ln_w = max(6, (hn[1] - 5) / -ay_)
    wh = hn
    if cfg.get("weapon_at"):
        wx, wy, ax_, ay_ = cfg["weapon_at"]
        nn = math.hypot(ax_, ay_)
        ax_, ay_ = ax_ / nn, ay_ / nn
        wh = (wx, wy)
        ln_w = LENGTH[weapon]
    tip = (wh[0] + ax_ * ln_w, wh[1] + ay_ * ln_w)
    wpose = {"smear": "smear", "strike": "strike"}.get(cfg.get("pose"), "rest")
    wield(bl, weapon, wh[0], wh[1], tip[0], tip[1], wpose)
    if weapon == "bow" and cfg.get("pose") in ("draw", "release"):
        top, bot = (hn[0] + 1, hn[1] - 13), (hn[0] + 1, hn[1] + 13)
        for (x, y) in [k for k, v in bl.px.items() if v[0] == "W" and k[0] == hn[0] + 1]:
            del bl.px[(x, y)]
        if cfg.get("pose") == "draw":
            bl.line([top, (hf[0], hf[1])], "W", 0)
            bl.line([(hf[0], hf[1]), bot], "W", 0)
            bl.line([(hf[0] + 1, hf[1] + 1), (hn[0] + 9, hn[1])], "M", 1)
            bl.put(hn[0] + 9, hn[1], "M", 0)
            bl.put(hn[0] + 10, hn[1], "M", 0)
        else:
            bl.line([top, bot], "W", 0)
            ax0 = hn[0] + 12
            bl.line([(ax0, hn[1]), (min(62, ax0 + 10), hn[1])], "M", 1)
            bl.put(min(62, ax0 + 10), hn[1], "M", 0)
            bl.put(min(62, ax0 + 11), hn[1], "M", 0)
    steel = {k: v for k, v in bl.px.items() if v[0] == "M"}
    bl.outline()
    bl.px.update(steel)

    cres = Part()
    if weapon in ("sword", "dagger", "axe", "staff") and cfg.get("pose") in ("smear", "strike", "over"):
        th = math.atan2(tip[1] - sn[1], tip[0] - sn[0])
        r = min(math.hypot(tip[0] - sn[0], tip[1] - sn[1]) * 0.98, 27)
        big = cfg.get("big", 1.0)
        pose_name = cfg["pose"]
        span, wmax, fade = {"smear": (math.radians(105), 5.5, False), "strike": (math.radians(125), 8.0, False),
                            "over": (math.radians(90), 4.0, True)}[pose_name]
        crescent(cres, sn[0], sn[1], r, th - span - math.radians(4), th - math.radians(4), wmax * big, fade)

    items = [sh, cap, hair, arm_f, leg_f]
    if robe:
        items.append(skirt)
    items.append(leg_n)
    items.append(tab)
    if cfg.get("pose") == "raise":
        items.append(bl)
    items += [tor, neck, hd, hatp, cres, arm_n]
    if cfg.get("pose") != "raise":
        items.append(bl)
    fxp = Part()
    if cfg.get("fx") is not None:
        burst(fxp, chest[0] + 11, chest[1] + 3, cfg["fx"])
    items.append(fxp)
    px = {}
    for it in items:
        px.update(it.px)
    return px


# ================================================================================================ PALETTE LIMIT
# Reference characters use 6-17 colours: 2-3 tones per material and shared outline colours (dark, tinted, never black).
# Each entry maps a source tone to a kept ramp index, or to the shared warm ('OW') / cool ('OC') outline colour.
REDUCE = {"S": {0: 0, 1: 1, 2: 1, 3: 3, 4: 3, 5: 3, 6: "OW"},
          "H": {0: 0, 1: 0, 2: 2, 3: 2, 4: 4, 5: "OW"},
          "C": {0: 1, 1: 1, 2: 1, 3: 3, 4: "OW"},
          "K": {0: 0, 1: 0, 2: 2, 3: 2, 4: "OW"},
          "T": {0: 1, 1: 1, 2: 2, 3: "OW"},
          "M": {0: 0, 1: 0, 2: 2, 3: "OC", 4: "OC"},
          "B": {0: 1, 1: 1, 2: 3, 3: 3, 4: "OW"},
          "L": {0: "OW", 1: "OW"},
          "Z": {0: "OW"}}
EFFECT = {0: (250, 246, 226), 1: (222, 218, 194), 2: (176, 172, 164), 3: (255, 255, 255)}


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def outline_colours(pal):
    ow = mix(tuple(pal["K"][-1]), tuple(pal["S"][-1]), 0.45)
    ow = tuple(int(c * 0.62) for c in ow)
    oc = mix(tuple(pal["M"][3]), (22, 26, 44), 0.62)
    return ow, oc


def render(px, pal, reduce=True):
    im = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    pxl = im.load()
    ow, oc = outline_colours(pal)
    for (x, y), (slot, tone) in px.items():
        if not (0 <= x < CELL and 0 <= y < CELL):
            continue
        if slot == "W":
            pxl[x, y] = EFFECT[tone] + (255,)
        elif slot == "R":                     # raw colour passthrough (flash tints)
            pxl[x, y] = tone + (255,)
        elif reduce and slot in REDUCE:
            m = REDUCE[slot].get(tone, REDUCE[slot][max(REDUCE[slot])])
            c = ow if m == "OW" else oc if m == "OC" else tuple(pal[slot][m])
            pxl[x, y] = c + (255,)
        else:
            r = pal[slot]
            pxl[x, y] = tuple(r[max(0, min(tone, len(r) - 1))]) + (255,)
    return im


def colour_of(slot, tone, pal):
    ow, oc = outline_colours(pal)
    if slot == "W":
        return EFFECT[tone]
    if slot == "R":
        return tone
    if slot in REDUCE:
        m = REDUCE[slot].get(tone, REDUCE[slot][max(REDUCE[slot])])
        return ow if m == "OW" else oc if m == "OC" else tuple(pal[slot][m])
    r = pal[slot]
    return tuple(r[max(0, min(tone, len(r) - 1))])


def flash_px(px, pal, mode):
    """White silhouette (first hit frame) or red tint with a bright red outline (second), as in the reference sets."""
    body = {k: v for k, v in px.items() if v[0] not in ("Z", "W")}
    out = dict(px)
    for (x, y), (slot, tone) in body.items():
        if mode == "white":
            out[(x, y)] = ("R", (255, 252, 240))
            continue
        edge = any((x + dx, y + dy) not in body for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        r, g, b = colour_of(slot, tone, pal)
        lum = (r * 3 + g * 6 + b) / 10
        out[(x, y)] = ("R", (238, 40, 52) if edge else (int(48 + lum * 0.62), int(10 + lum * 0.12), int(18 + lum * 0.14)))
    return out


def frame_image(cfg, pal):
    px = build(cfg)
    if cfg.get("flash"):
        px = flash_px(px, pal, cfg["flash"] if isinstance(cfg["flash"], str) else "white")
    return render(px, pal)


def fallen_image(pal):
    return frame_image(dict(pose="flat", head_rot=1, expr="closed"), pal)


def death_drop(weapon, stage):
    """Weapon flung away and landing on its own: where the hand-off happens in the references' death clips."""
    return {1: (44, 14, 0.3, -0.9), 2: (49, 24, 0.9, 0.4), 3: (47, 44, 0.9, 0.5), 4: (44, 53, 1, 0.0)}[stage]


def clips_for(name, weapon="sword"):
    bow = weapon == "bow"
    if name == "idle":
        # reference idles are 6-12 frames; the body barely moves, the cape and hair carry the loop
        bobs = [0, 0, 0, 1, 1, 1, 0, 0]
        fl = [0, 1, 2, 2, 1, 0, 0, 1]
        return [dict(pose="stand", bob=b, flutter=f, expr=("blink" if i == 6 else None)) for i, (b, f) in enumerate(zip(bobs, fl))]
    if name == "attack":
        if bow:
            return [dict(pose="stand", expr="focus"), dict(pose="draw", expr="focus"), dict(pose="draw", expr="grit"),
                    dict(pose="draw", expr="grit", shift=-1), dict(pose="release", expr="shout"), dict(pose="release", expr="shout", shift=1),
                    dict(pose="stand", expr="focus")]
        return [dict(pose="coil", expr="focus"), dict(pose="coil", expr="focus", shift=-1), dict(pose="raise", expr="grit"),
                dict(pose="smear", expr="shout"), dict(pose="strike", shift=-3, expr="shout"), dict(pose="over", shift=-3, expr="grit"),
                dict(pose="over", shift=-3, expr="focus", bob=1), dict(pose="stand", expr="focus")]
    if name == "critical":
        if bow:
            return [dict(pose="draw", expr="focus"), dict(pose="draw", expr="grit"), dict(pose="draw", expr="grit", shift=-1),
                    dict(pose="draw", expr="grit", shift=-2), dict(pose="release", expr="shout", flash="white"), dict(pose="release", expr="shout", shift=1),
                    dict(pose="release", expr="shout", shift=1), dict(pose="stand", expr="focus")]
        return [dict(pose="coil", shift=-1, expr="focus"), dict(pose="coil", expr="grit"), dict(pose="coil", shift=-2, expr="grit"),
                dict(pose="leap", expr="shout"), dict(pose="strike", shift=-3, expr="shout", flash="white", big=1.4),
                dict(pose="strike", shift=-3, expr="shout", big=1.4), dict(pose="over", shift=-3, expr="grit", big=1.2),
                dict(pose="over", shift=-3, expr="focus"), dict(pose="stand", expr="focus")]
    if name == "hurt":
        return [dict(pose="hurt", expr="pain", flash="white", fx=0), dict(pose="hurt", expr="pain", flash="red", fx=1, shift=1),
                dict(pose="hurt", expr="wince", shift=1), dict(pose="stagger", expr="wince"), dict(pose="stagger", expr="focus", shift=-1),
                dict(pose="stand", expr="focus")]
    if name == "dodge":
        return [dict(pose="coil", expr="wide"), dict(pose="crouch", expr="wide", shift=-2), dict(pose="crouch", expr="focus", shift=-3),
                dict(pose="crouch", expr="focus", shift=-2), dict(pose="stand", expr="focus")]
    if name == "death":
        return [dict(pose="hurt", expr="pain", flash="white", fx=0), dict(pose="hurt", expr="pain", flash="red", fx=1, shift=1),
                dict(pose="launch", expr="pain", weapon_at=death_drop(weapon, 1)),
                dict(pose="launch2", expr="wince", weapon_at=death_drop(weapon, 2)),
                dict(pose="land", expr="closed", head_rot=1, weapon_at=death_drop(weapon, 3)),
                dict(pose="flat", expr="closed", head_rot=1, weapon_at=death_drop(weapon, 4)),
                dict(pose="flat", expr="closed", head_rot=1, weapon_at=death_drop(weapon, 4), bob=0)]
    raise KeyError(name)


CLIP_NAMES = ["idle", "attack", "critical", "hurt", "dodge", "death"]
# reference clips use one duration per clip (60-100 ms): variation comes from frame count, not per-frame holds
TICKS_PER_FRAME = {"idle": 6, "attack": 5, "critical": 5, "hurt": 4, "dodge": 5, "death": 5}


def sheet_for(out_dir, key, pal, base, bg=(62, 54, 80)):
    frames_by = {}
    for name in CLIP_NAMES:
        cfgs = clips_for(name, base.get("weapon", "sword"))
        frames = [frame_image({**base, **c}, pal) for c in cfgs]
        frames_by[name] = frames
        for i, f in enumerate(frames):
            fb.save_keyed(f, out_dir / f"{key}_{name}_{i}.png")
        canv = []
        for f in frames:
            t = Image.new("RGBA", f.size, bg + (255,))
            t.alpha_composite(f)
            canv.append(t.resize((f.width * 4, f.height * 4), Image.NEAREST).convert("P", palette=Image.ADAPTIVE))
        canv[0].save(out_dir / f"{key}_{name}.gif", save_all=True, append_images=canv[1:], duration=[int(TICKS_PER_FRAME[name] * 1000 / 60)] * len(frames),
                     loop=0, disposal=2)
    return frames_by


def build_all(out_dir, bg=(62, 54, 80)):
    out_dir.mkdir(parents=True, exist_ok=True)
    from PIL import ImageDraw, ImageFont
    F = ImageFont.truetype("arial.ttf", 13)
    K = 3
    hero = sheet_for(out_dir, "hero", fb.battle_palette(dict(fb.HERO_PARAMS)), {})
    cols = max(len(f) for f in hero.values())
    sheet = Image.new("RGB", (cols * CELL * K + 8, len(hero) * CELL * K + 8), bg)
    for r, (name, frames) in enumerate(hero.items()):
        for c, f in enumerate(frames):
            t = Image.new("RGBA", f.size, bg + (255,))
            t.alpha_composite(f)
            sheet.paste(t.convert("RGB").resize((CELL * K, CELL * K), Image.NEAREST), (4 + c * CELL * K, 4 + r * CELL * K))
    save_png(sheet, out_dir / "hero_battle_sheet_3x.png")
    pick = [("idle", 0), ("attack", 1), ("attack", 2), ("attack", 3), ("attack", 4), ("hurt", 0)]
    ros = Image.new("RGB", (len(pick) * CELL * K + 8, len(fb.BATTLE_ROSTER) * (CELL * K + 18) + 8), bg)
    d = ImageDraw.Draw(ros)
    for r, (key, label, Pm, base) in enumerate(fb.BATTLE_ROSTER):
        fr = sheet_for(out_dir, key, fb.battle_palette(dict(Pm)), base)
        for c, (name, i) in enumerate(pick):
            t = Image.new("RGBA", fr[name][i].size, bg + (255,))
            t.alpha_composite(fr[name][i])
            ros.paste(t.convert("RGB").resize((CELL * K, CELL * K), Image.NEAREST), (4 + c * CELL * K, 4 + r * (CELL * K + 18)))
        d.text((8, 4 + r * (CELL * K + 18) + CELL * K + 2), label, fill=(235, 235, 235), font=F)
    save_png(ros, out_dir / "battle_roster_3x.png")
    return out_dir / "hero_battle_sheet_3x.png", out_dir / "battle_roster_3x.png"


def expression_sheet(out_dir, bg=(62, 54, 80)):
    """Head-only crops (13x14 px window, 10x) for every expression state and resting temper."""
    from PIL import ImageDraw, ImageFont
    pal = fb.battle_palette(dict(fb.HERO_PARAMS))
    states = [s for s in STATE]
    tempers = list(TEMPER)
    K = 9
    W, H = 15 * K, 16 * K
    sheet = Image.new("RGB", (W * len(states) + 8, (H + 16) * len(tempers) + 24), bg)
    d = ImageDraw.Draw(sheet)
    F = ImageFont.truetype("arial.ttf", 12)
    for c, st in enumerate(states):
        d.text((8 + c * W, 4), str(st), fill=(235, 235, 120), font=F)
    for r, tp in enumerate(tempers):
        for c, st in enumerate(states):
            im = render(head_part("short", st, False, tp).px, pal).crop((0, 0, 15, 16))
            t = Image.new("RGBA", im.size, bg + (255,))
            t.alpha_composite(im)
            sheet.paste(t.convert("RGB").resize((W, H), Image.NEAREST), (4 + c * W, 22 + r * (H + 16)))
        d.text((8, 22 + r * (H + 16) + H), tp, fill=(235, 235, 235), font=F)
    path = Path(out_dir) / "expressions_sheet.png"
    save_png(sheet, path)
    return path


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    print(build_all(out))
    print(expression_sheet(out))
