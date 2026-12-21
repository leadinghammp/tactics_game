#!/usr/bin/env python3
"""cast_sheet.py - battle spritesheets for the cast (Brisa, Soraya, Tobias, Pip) on the cast_battle pipeline.

Pipeline (graphics/new_character/cast_battle/NOTES.md): puppet (cast_puppets2) -> painting (seed-153 paint pass) -> re-stack ->
face / emblem / finger-crease stamp -> gate. This file adds the ANIMATION layer on top of it:
  * rows are authored in each puppet's own pose parameters (the still rest/key poses blended, extrapolated for anticipation and overshoot,
    plus per-beat overrides), with eased in-betweens;
  * hand targets are fitted inside arm's reach every frame (a weapon can never float away from the hand);
  * every frame is rendered by face_pass.render_frame and gated (face + body checks) BEFORE effects and tints are added;
  * motion checks: the strike is the fastest step of its row, no frame pops; effects keep to solid shapes (no lone pixels);
  * packing as the Ilsa sheet: true-size cells (union box), one animation per row, png with transparent background, JSON of rows / frames / ms,
    a labelled 3x preview and a gif.

    python cast_sheet.py [out_dir] [chars]        default out_dir = graphics/new_character/cast_battle, chars = all four
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import anti_patterns as ap
import cast_attack as ca
import cast_puppets2 as cp
import face_decal as fd
import face_pass as fp
import joints_check as jc
import puppet_restack as pr

ROOT = Path(__file__).resolve().parent.parent / "graphics" / "new_character" / "cast_battle"
KEY = (255, 0, 255)
BG = (62, 54, 80)
ROWS = ("Idle", "Attack", "Critical", "Dodge", "Hurt", "Death")
POLISH = __import__("os").environ.get("POLISH", "0") == "1"                    # 64 px polish pass: clusters, spurs / notches, round corners, selective outline
POS = ("pelvis", "foot_n", "foot_f", "grip", "shield_hand", "staff_hand", "hand_n", "hand_f", "bow_hand")
UPPER = ("pelvis", "grip", "shield_hand", "staff_hand", "hand_n", "hand_f", "bow_hand")
REACH = {"brisa": [("grip", "far upper arm"), ("shield_hand", "near upper arm")],
         "soraya": [("staff_hand", "far sleeve upper"), ("hand_n", "near sleeve upper")],
         "tobias": [("hand_f", "far upper arm"), ("hand_n", "near upper arm")],
         "pip": [("bow_hand", "far upper arm"), ("hand_n", "near upper arm")]}


# ------------------------------------------------------------------------------------------------------------------ pose helpers
class F:
    """One frame: pose Q, hold ms, tags (strike / air / hover), effect name, mouth ("rest" | "key"), tint (flash / hurt / fade)."""
    def __init__(self, Q, ms, tags="", fx=None, mouth="rest", tint=None):
        self.Q, self.ms, self.tags, self.fx, self.mouth, self.tint = dict(Q), ms, set(tags.split()), fx, mouth, tint


class T:
    """n eased in-betweens between the neighbouring frames."""
    def __init__(self, n, ms=60):
        self.n, self.ms = n, ms


def ov(Q, **kw):
    q = dict(Q); q.update(kw); return q


def sh(Q, **offs):
    """Offset named point parameters: sh(Q, grip=(-5, 0))."""
    q = dict(Q)
    for k, (dx, dy) in offs.items():
        q[k] = (q[k][0] + dx, q[k][1] + dy)
    return q


def shift_all(Q, dx, dy=0.0, feet=True):
    q = dict(Q)
    for k in (POS if feet else UPPER):
        if k in q:
            q[k] = (q[k][0] + dx, q[k][1] + dy)
    return q


def lift_feet(Q, dy):
    return sh(Q, **{k: (0, -dy) for k in ("foot_n", "foot_f") if k in Q})


def bob(Q, dy, lean=0.0, **extra):
    q = shift_all(Q, 0, dy, feet=False)
    for k in ("lean", "lean_hi"):
        if k in q:
            q[k] = q[k] + lean
    q.update(extra)
    return q


def hover(Q, h):
    q = shift_all(Q, 0, -h, feet=False); q["lift"] = h; return q


def expand(items):
    """Frames with eased in-betweens filled in."""
    out = []
    for i, it in enumerate(items):
        if not hasattr(it, "Q"):                     # an in-between marker (duck-typed: cast_moves2 imports its own copy of this module)
            a, b = items[i - 1], items[i + 1]
            for k in range(1, it.n + 1):
                s = k / (it.n + 1); e = s * s * (3 - 2 * s)
                out.append(F(fp.lerp_pose(a.Q, b.Q, e), it.ms, " ".join(({"air", "hover"} & (a.tags | b.tags))), mouth=a.mouth))
        else:
            out.append(it)
    if cp.GRID:                                       # no pops: a big jump between two frames gets one eased in-between (strike snaps stay)
        eased = []
        for i, f in enumerate(out):
            if i and "strike" not in f.tags and not f.tint and not out[i - 1].tint and _pose_jump(out[i - 1].Q, f.Q) > 7.0:
                a_ = out[i - 1]
                eased.append(F(fp.lerp_pose(a_.Q, f.Q, 0.5), max(40, f.ms // 2), " ".join({"air", "hover"} & (a_.tags | f.tags)), mouth=a_.mouth))
            eased.append(f)
        out = eased
    return out


def _pose_jump(a, b):
    """Largest joint move between two poses, px (weapon/staff angles count 0.12 px per degree)."""
    d = 0.0
    for k in set(a) & set(b):
        va, vb = a[k], b[k]
        if isinstance(va, (tuple, list)) and len(va) == 2 and isinstance(vb, (tuple, list)):
            d = max(d, float(np.hypot(va[0] - vb[0], va[1] - vb[1])))
        elif k.endswith("_ang") and isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            dd = abs((va - vb + 180) % 360 - 180)
            d = max(d, dd * 0.12)
    return d


def fit_reach(pup, Q):
    """Pull every hand target inside 97% of its arm's reach (measured from the shoulder in this pose)."""
    Q = dict(Q)
    for _ in range(2):
        parts = {q.name: q for q in pup.build(Q) if hasattr(q.geo, "ends")}
        for param, upper in (REACH.get(pup.name) or REACH_BASE[base_of(pup)]):
            if param not in Q or upper not in parts:
                continue
            s0 = np.array(parts[upper].geo.ends[0]); t = np.array(Q[param], float)
            L = (pup.L["uarm"] + pup.L["farm"]) * (Q.get("fs_f", 1.0) if upper.startswith("far") else 1.0) * 0.97
            d = np.linalg.norm(t - s0)
            if d > L:
                Q[param] = tuple(s0 + (t - s0) * L / d)
    return Q


# ------------------------------------------------------------------------------------------------------------------ authored rows
def rows_brisa(R, K, A):
    hit = ov(shift_all(R, -2), lean=-8)
    slump = lambda dy, lean, sa, gx, gy: sh(ov(shift_all(R, -2), lean=lean, spear_ang=sa), pelvis=(0, dy), grip=(gx, gy), shield_hand=(gx, dy))
    return {
        "Idle": [F(bob(R, 0), 170), F(bob(R, 1, 0.5), 150), F(bob(R, 1, 0.5), 150), F(bob(R, 0), 170)],
        "Attack": [F(R, 120), T(1, 70), F(A(.3, spear_ang=-40), 100),
                   F(sh(A(.15, spear_ang=-26, lean=0), grip=(-5, 0)), 150, mouth="key"),            # draw back: anticipation
                   F(sh(A(.6, spear_ang=-22), grip=(-7, 1)), 50, mouth="key"),                         # drive: body forward, spear still cocked
                   F(K, 50, "strike", mouth="key"),                                                    # THRUST
                   F(ov(K, grip=(39.5, 33)), 140, fx="impact", mouth="key"),
                   F(sh(A(.8, spear_ang=-20), grip=(-1.5, 0)), 70), F(A(.45), 90), F(A(.15), 100), T(1, 90), F(R, 130)],
        "Critical": [F(R, 90), F(R, 60, tint="flash"), F(R, 110, fx="glint"),
                     F(sh(A(0.1, spear_ang=-30, lean=2), pelvis=(0, 2), grip=(-3, 1)), 170, mouth="key"),
                     F(sh(A(0.1, spear_ang=-28, lean=1), pelvis=(0, 2), grip=(-3, 1)), 150, fx="glint", mouth="key"),
                     F(sh(A(.55), grip=(-7, 1)), 45, mouth="key"), F(A(1.08), 45, "strike", mouth="key"),
                     F(A(1.08), 110, fx="impact_big", mouth="key"),
                     F(sh(A(.85), grip=(-6, 1)), 55, mouth="key"), F(A(1.1, spear_ang=-14), 40, "strike", mouth="key"),
                     F(A(1.1, spear_ang=-14), 170, fx="impact_big", mouth="key"), F(A(.6), 90), F(A(.25), 100), F(R, 140)],
        "Dodge": [F(R, 80), F(sh(ov(R, lean=-6), pelvis=(-2, 0), grip=(-2, 0), shield_hand=(-1, -2)), 80),
                  F(lift_feet(ov(shift_all(R, -5), lean=-8), 1.6), 90, "air"), F(ov(shift_all(R, -5), lean=-5), 110, fx="dust"), T(1, 80), F(R, 100)],
        "Hurt": [F(R, 60), F(hit, 90, mouth="key", tint="hurt"), F(ov(shift_all(R, -2), lean=-6), 130, mouth="key"), F(R, 120)],
        "Death": [F(hit, 100, mouth="key", tint="hurt"), F(slump(2, 4, -70, 0, 3), 150, mouth="key"), F(slump(5, 14, -55, 0, 6), 150, mouth="key"),
                  F(slump(7, 24, -45, 1, 9), 240, mouth="key"), F(slump(7, 24, -45, 1, 9), 100, mouth="key", tint="flash"),
                  F(slump(7, 24, -45, 1, 9), 180, mouth="key", tint="fade")],
    }


def rows_soraya(R, K, A):
    if cp.GRID:                                               # the staff stays upright in the back hand while she casts (it crossed her face)
        K = ov(K, staff_ang=-98, staff_hand=(28, 38))
        A = lambda t, **kw: ov(fp.lerp_pose(R, K, t), **kw)
    high = ov(sh(R, staff_hand=(0, -1)), hand_n=(44, 21), staff_ang=-96, lean=-3)          # palm forward and up, clear of the face
    arch = ov(sh(R, staff_hand=(1, 0)), hand_n=(39, 17), staff_ang=-102, lean=-8)
    hit = ov(sh(shift_all(R, -2), hand_n=(0, -6)), lean=-10)
    KC = ov(K, grip_t=18)                                     # hovering: hand higher up the staff so the orb stays inside the cell
    D8 = ov(sh(A(.8), staff_hand=(7, -1)), grip_t=21)          # descending: the staff swings back to the front, clear of the face
    D5 = ov(sh(A(.5), staff_hand=(6, 0)), grip_t=20)
    D3 = ov(sh(A(.3), staff_hand=(3, 0)))
    if cp.GRID:                                               # grid: the staff stays upright in the back hand all the way down
        D8, D5, D3 = ov(A(.8), grip_t=21), ov(A(.5), grip_t=20), A(.3)
    sink = lambda dy, lean, sa, hy: sh(ov(shift_all(R, -2), lean=lean, staff_ang=sa, sway=-2), pelvis=(0, dy), staff_hand=(0, dy), hand_n=(1, hy))
    return {
        "Idle": [F(bob(R, 0), 170), F(bob(R, 1, sway=-0.6), 150, fx="orb"), F(bob(R, 1, sway=-1.0), 150, fx="orb"), F(bob(R, 0, sway=-0.4), 170)],
        "Attack": [F(R, 150), F(ov(sh(R, pelvis=(0, 1), hand_n=(-7, 4)), lean=-4, sway=1), 110), T(1, 90),
                   F(hover(ov(R, hand_n=(38, 30), lean=-4), 1.5), 100, "hover", fx="motes"),
                   F(hover(high, 2.5), 120, "hover", fx="motes"), F(hover(high, 2.5), 160, "hover", fx="charge"),
                   F(hover(arch, 2.5), 120, "hover", fx="charge", mouth="key"),
                   F(hover(KC, 2.5), 50, "strike hover", fx="burst", mouth="key"),                    # CAST from the palm
                   F(hover(KC, 2.5), 90, "hover", fx="bolt1", mouth="key"), F(hover(D8, 2.0), 100, "hover", fx="bolt2"),
                   F(hover(D5, 1.0), 100, "hover", fx="target"), F(D3, 110), F(R, 130)],
        "Critical": [F(R, 90), F(R, 60, tint="flash"), F(ov(sh(R, pelvis=(0, 1), hand_n=(-7, 4)), lean=-4, sway=1), 120), T(1, 90),
                     F(hover(ov(R, hand_n=(38, 30), lean=-4), 1.5), 100, "hover", fx="motes"),
                     F(hover(high, 2.5), 120, "hover", fx="motes"), F(hover(high, 2.5), 150, "hover", fx="charge"),
                     F(hover(high, 2.5), 150, "hover", fx="charge_big"), F(hover(arch, 2.5), 130, "hover", fx="charge_big", mouth="key"),
                     F(hover(KC, 2.5), 45, "strike hover", fx="burst_big", mouth="key"),
                     F(hover(KC, 2.5), 90, "hover", fx="bolt1_big", mouth="key"), F(hover(D8, 2.0), 100, "hover", fx="bolt2_big"),
                     F(hover(D5, 1.0), 110, "hover", fx="target_big"), F(D3, 110), F(R, 140)],
        "Dodge": [F(R, 80), F(hover(ov(shift_all(R, -2), lean=-6), 1.0), 80, "hover"), F(hover(ov(shift_all(R, -6), lean=-8), 2.0), 110, "hover"),
                  F(hover(shift_all(R, -6), 1.0), 100, "hover"), T(1, 80), F(R, 100)],
        "Hurt": [F(R, 60), F(hit, 90, mouth="key", tint="hurt"), F(ov(shift_all(R, -2), lean=-7), 130, mouth="key"), F(R, 120)],
        "Death": [F(hit, 100, mouth="key", tint="hurt"), F(sink(1, 6, -80, 2), 150, mouth="key"), F(sink(2, 14, -70, 4), 150, mouth="key"),
                  F(sink(3, 22, -62, 6), 240, mouth="key"), F(sink(3, 22, -62, 6), 100, mouth="key", tint="flash"),
                  F(sink(3, 22, -62, 6), 180, mouth="key", tint="fade")],
    }


def rows_tobias(R, K, A):
    scarf = lambda Q, d: ov(Q, scarf=tuple(a + d * (k + 1) / 2 for k, a in enumerate(Q["scarf"])))
    hit = ov(shift_all(R, -2), lean_hi=36, lean_lo=20)
    fall = lambda dy, lo, hi, hy: sh(ov(shift_all(R, -2), lean_lo=lo, lean_hi=hi), pelvis=(0, dy), hand_f=(0, hy), hand_n=(0, hy))
    coil = ov(sh(A(-.3), pelvis=(0, 1.5), hand_f=(-5, 2)), dagger_ang=140)
    back = ov(K, hand_f=(52, 46), dagger_ang=96)
    high = ov(K, hand_f=(50, 33), dagger_ang=100, lean_hi=52)
    stab = ov(K, hand_f=(55, 45), dagger_ang=84, lean_hi=64)
    hop = lift_feet(shift_all(A(.1), -4), 2.0)
    return {
        "Idle": [F(scarf(bob(R, 0), 0), 160), F(scarf(bob(R, 1), 4), 140), F(scarf(bob(R, 1), 6), 140), F(scarf(bob(R, 0), 2), 160)],
        "Attack": [F(R, 130), T(1, 80), F(coil, 130, mouth="key"), T(1, 50), F(sh(A(.35), hand_f=(-6, 3)), 60),
                   F(ov(sh(A(.75), hand_f=(-9, 4)), lean_hi=64, dagger_ang=140), 45),
                   F(K, 45, "strike", fx="smear", mouth="key"), F(back, 45, "strike", fx="smear", mouth="key"),
                   F(high, 60, mouth="key"), F(stab, 50, "strike", fx="smear", mouth="key"), F(stab, 140, fx="spark", mouth="key"),
                   T(1, 70), F(hop, 90, "air"), F(A(.1), 100, fx="dust"), F(R, 120)],
        "Critical": [F(R, 90), F(R, 60, tint="flash"), F(ov(sh(A(-.4), pelvis=(0, 2), hand_f=(-6, 2)), dagger_ang=144), 170, mouth="key"),
                     F(ov(sh(A(-.4), pelvis=(0, 2), hand_f=(-6, 2)), dagger_ang=146), 150, fx="glint", mouth="key"),
                     T(1, 50), F(sh(A(.4), hand_f=(-6, 3)), 50), F(ov(sh(A(.85), hand_f=(-9, 4)), lean_hi=66, dagger_ang=140), 40),
                     F(K, 40, "strike", fx="smear", mouth="key"),
                     F(back, 40, "strike", fx="smear", mouth="key"), F(high, 50, mouth="key"), F(stab, 45, "strike", fx="smear", mouth="key"),
                     F(stab, 170, fx="spark_big", mouth="key"), T(1, 70), F(hop, 90, "air"), F(A(.1), 100, fx="dust"), F(R, 120)],
        "Dodge": [F(R, 80), F(ov(sh(R, pelvis=(0, 2)), lean_hi=58), 70), T(1, 60), F(lift_feet(shift_all(R, -6), 2.0), 90, "air"),
                  F(shift_all(R, -6), 110, fx="dust"), T(1, 80), F(R, 100)],
        "Hurt": [F(R, 60), F(hit, 90, mouth="key", tint="hurt"), F(ov(shift_all(R, -2), lean_hi=40, lean_lo=22), 130, mouth="key"), F(R, 120)],
        "Death": [F(hit, 100, mouth="key", tint="hurt"), F(fall(1, 22, 40, 2), 150, mouth="key"), F(fall(3, 34, 60, 5), 150, mouth="key"),
                  F(fall(4, 40, 70, 7), 240, mouth="key"), F(fall(4, 40, 70, 7), 100, mouth="key", tint="flash"),
                  F(fall(4, 40, 70, 7), 180, mouth="key", tint="fade")],
    }


def rows_pip(R, K, A):
    loose = lambda Q, **kw: ov(Q, draw=False, bend=2.6, **kw)
    hit = ov(shift_all(R, -2), lean=-8)
    drop = lambda dy, lean, ba, bx, by: sh(ov(shift_all(R, -2), lean=lean, bow_ang=ba), pelvis=(0, dy), bow_hand=(bx, by), hand_n=(0, dy))
    return {
        "Idle": [F(bob(R, 0), 170), F(bob(R, 1, 0.5), 150), F(bob(R, 1, 0.5), 150), F(bob(R, 0), 170)],
        "Attack": [F(R, 140), T(1, 90), F(ov(R, hand_n=(21, 30)), 110),                                          # reach over the shoulder to the quiver
                   F(ov(A(.5), draw=True, hand_n=(33, 33), bend=2.8), 100), F(ov(A(.75), draw=True, hand_n=(29, 32), bend=3.4), 100),
                   F(K, 120, mouth="key"), F(K, 220, fx="glint", mouth="key"),
                   F(loose(K, hand_n=(16, 30)), 50, "strike", fx="arrow1"),                            # RELEASE: the hand flies back
                   F(loose(K, hand_n=(15, 31), bow_ang=-86, bow_hand=(36, 30.5)), 110, fx="arrow2"),
                   F(loose(K, hand_n=(16, 32)), 120, fx="hit"), F(loose(A(.4), hand_n=(20, 40)), 110), F(loose(A(.15)), 110), F(R, 140)],
        "Critical": [F(R, 90), F(R, 60, tint="flash"), T(1, 90), F(ov(R, hand_n=(21, 30)), 110),
                     F(ov(A(.5), draw=True, hand_n=(33, 33), bend=2.8), 100), F(ov(A(.75), draw=True, hand_n=(29, 32), bend=3.4), 100),
                     F(K, 140, mouth="key"), F(K, 160, fx="glint", mouth="key"), F(K, 160, fx="glint_big", mouth="key"),
                     F(loose(K, hand_n=(16, 30)), 45, "strike", fx="arrow1_big"),
                     F(loose(K, hand_n=(15, 31), bow_ang=-86, bow_hand=(36, 30.5)), 100, fx="arrow2_big"),
                     F(loose(K, hand_n=(16, 32)), 140, fx="hit_big"), F(loose(A(.4), hand_n=(20, 40)), 110), F(loose(A(.15)), 110), F(R, 140)],
        "Dodge": [F(R, 80), F(ov(shift_all(R, -2), lean=-6), 80), F(lift_feet(ov(shift_all(R, -6), lean=-6), 1.8), 90, "air"),
                  F(shift_all(R, -6), 110, fx="dust"), T(1, 80), F(R, 100)],
        "Hurt": [F(R, 60), F(hit, 90, mouth="key", tint="hurt"), F(ov(shift_all(R, -2), lean=-6), 130, mouth="key"), F(R, 120)],
        "Death": [F(hit, 100, mouth="key", tint="hurt"), F(drop(2, 6, -70, 0, 3), 150, mouth="key"), F(drop(4, 12, -50, -2, 7), 150, mouth="key"),
                  F(drop(6, 18, -40, -3, 9), 240, mouth="key"), F(drop(6, 18, -40, -3, 9), 100, mouth="key", tint="flash"),
                  F(drop(6, 18, -40, -3, 9), 180, mouth="key", tint="fade")],
    }


ROWS_OF = {"brisa": rows_brisa, "soraya": rows_soraya, "tobias": rows_tobias, "pip": rows_pip}
BASE_OF = {"brisa": "knight", "soraya": "caster", "tobias": "rogue", "pip": "archer"}
REACH_BASE = {"knight": REACH["brisa"], "caster": REACH["soraya"], "rogue": REACH["tobias"], "archer": REACH["pip"]}
ROSTER_PAINT = ROOT                                                         # all 18 source paintings live in cast_battle
PICK = {"brisa": 153, "soraya": 153, "tobias": 153, "pip": 153}            # the four original paintings live in cast_battle (seed 153)
ROSTER_PICK = {"darius": 163, "leif": 163, "corin": 161, "ilsa": 163, "kaida": 161, "ragnar": 161, "halden": 161, "idris": 161,   # judged picks
               "varek": 163, "tamsin": 161, "wilhelmina": 161, "nerys": 161, "maren": 161, "ysolde": 163}


def base_of(pup):
    return getattr(pup, "base", None) or BASE_OF[pup.name]


LUNGE = {"leif": 7, "ilsa": 9, "corin": 7, "brisa": 6, "tobias": 7, "varek": 7, "kaida": 6, "darius": 4, "idris": 5}   # extra strike travel, px (grid)


def rows_for(pup, R, K, A):
    if pup.name in ROWS_OF:
        return ROWS_OF[pup.name](R, K, A)
    import cast_moves2
    return cast_moves2.ROWS[pup.name](R, K, A)


def painting(pup):
    if pup.name in PICK:
        return np.load(ROOT / f"{pup.name}_{PICK[pup.name]}_64.npy")
    return np.load(ROSTER_PAINT / f"{pup.name}_{ROSTER_PICK.get(pup.name, 161)}_64.npy")


# ------------------------------------------------------------------------------------------------------------------ master palette
import json as _json
MASTER = np.array([[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)] for fam in
                   _json.load(open(ROOT.parent.parent / "master_palette.json")).values() for h in fam], np.uint8)


def _lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz = xyz / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


MASTER_LAB = _lab(MASTER)


FAMILIES = {k: np.array([[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)] for h in v], np.uint8)
            for k, v in _json.load(open(ROOT.parent.parent / "master_palette.json")).items()}
FAMILY_LAB = {k: _lab(v) for k, v in FAMILIES.items()}
FAMILY_OVERRIDE = {   # material -> master family where the nearest hue family would be wrong for the character's design
    "soraya": {"robe": "plum", "robe_lt": "plum", "mantle": "plum", "hair": "ink", "sash": "gale"},
    "tamsin": {"robe": "ink", "robe_lt": "ink", "hood": "ink", "hood_lt": "umber", "mantle": "cerulean", "sash": "cerulean", "cape": "cerulean"},
    "wilhelmina": {"robe": "ink", "robe_lt": "ink", "hood": "ink", "hood_lt": "ink", "mantle": "jade"},
    "idris": {"steel": "ink", "steel_dk": "ink", "crimson": "gale", "wood": "umber"},
    "ysolde": {"hood": "ink", "hood_lt": "ink", "hair": "ink", "tunic": "slate", "sleeve": "slate", "legs": "slate", "fur": "ink", "wood": "ink"},
    "varek": {"hair": "umber"},
    "nerys": {"jerkin": "umber", "cloak": "umber", "hair": "umber"},
    "maren": {"hood": "jade", "hair": "umber", "tunic": "umber", "cape": "jade"},
    "ilsa": {"crimson": "jade"},
    "halden": {"hair": "ink", "beard": "ink", "wood": "umber", "steel": "umber", "steel_dk": "umber", "crimson": "umber", "white": "ink"},
    "ragnar": {"fur": "ink", "wood": "umber", "hair": "umber", "beard": "umber", "crimson": "umber"},
    "corin": {"hair": "ink"},
    "leif": {"fur": "gold", "hair": "umber", "steel": "cerulean", "steel_dk": "cerulean"},
    "tobias": {"hair": "ember", "jerkin": "umber", "cloak": "umber", "lapel": "umber", "legs": "ink"},
    "pip": {"hair": "gold"},
    "brisa": {"hair": "ember", "crimson": "umber"},
}


def _luma(c):
    c = np.asarray(c, float)
    return 0.299 * c[..., 0] + 0.587 * c[..., 1] + 0.114 * c[..., 2]


def _hue_nearest(col, cands, cands_lab):
    """Nearest candidate with hue weighted above lightness (keeps a brown brown instead of sliding to a red of the same lightness)."""
    lab = _lab(np.array(col, float))
    d = 0.45 * (cands_lab[:, 0] - lab[0]) ** 2 + (cands_lab[:, 1] - lab[1]) ** 2 + (cands_lab[:, 2] - lab[2]) ** 2
    return cands[int(d.argmin())]


_RAMPS = {}


def material_ramp(pup, mat):
    """The material's own four tones (highlight / mid / shadow / dark of its designed colour), each snapped to the master palette:
    a short master-colour ramp per material. A family override restricts the candidates (e.g. a purple robe -> plum)."""
    key = (pup.name, mat)
    if key in _RAMPS:
        return _RAMPS[key]
    fam = FAMILY_OVERRIDE.get(pup.name, {}).get(mat)
    if fam is None and mat == "skin":
        fam = "skin_fair" if _luma(np.array(pup.palette["skin"], float)) > 150 else "skin_deep"
    cands = FAMILIES[fam] if fam else MASTER
    cands_lab = _lab(cands)
    col = pup.palette.get(mat, (128, 128, 128))
    tn = pr.ramp(col)
    ramp = []
    for t in ("hi", "mid", "sh", "dk"):
        c = tuple(int(v) for v in _hue_nearest(np.clip(tn[t], 0, 255), cands, cands_lab))
        if c not in ramp:
            ramp.append(c)
    ramp = np.array(sorted(ramp, key=lambda c: -_luma(np.array(c, float))), np.uint8)
    _RAMPS[key] = ramp
    return ramp


def _part_median(L, sel):
    """3x3 median of the lightness over the part's own pixels only."""
    Lp = np.where(sel, L, np.nan)
    st = np.stack([np.roll(np.roll(Lp, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med = np.nanmedian(st, axis=0)
    return med[sel]


# Grid mode skin: ONE ramp from peach to deep brown, every tone a master colour (skin_fair #E8B48C, skin_deep #BD8F68 / #A66A48,
# umber #8A5A34, umber dark #571B2C). The master skin ramps fall to salmon and maroon in their shadows - small hands and skulls read
# maroon against the face (round-1 reviews, 11 of 18).
SKIN_RAMP = np.array([(232, 180, 140), (189, 143, 104), (166, 106, 72), (138, 90, 52), (87, 27, 44)], float)


def skin_mid(pup):
    """Index of the skin ramp tone the face median lands on (nearest to the designed skin, never the darkest)."""
    if cp.GRID:
        return int(np.abs(_luma(SKIN_RAMP[:4]) - _luma(np.array(pup.palette["skin"], float))).argmin())
    return 1


def skin_tones(pup):
    """Fair skin: the ramp without its near-white top (it read as a white blotch); deep skin: the whole ramp."""
    if cp.GRID:
        return SKIN_RAMP
    fair = _luma(np.array(pup.palette["skin"], float)) > 160
    return FAMILIES["skin_fair"][1:] if fair else FAMILIES["skin_deep"]


def smooth_face(o, pup, Q, rep, passes=2):
    """Majority filter over the face's OWN skin pixels (stamped features untouched): mottled painted skin buried the eyes."""
    _, _, order, owner = cp.render(pup, Q)
    fi = [i for i, q in enumerate(order) if q.name == "face"]
    if not fi:
        return o
    face = (owner == fi[0]) & (o[..., 3] > 0)
    for k in ("eye", "brow", "mouth", "extra"):
        for x, y, c in rep.get(k, []):
            face[y, x] = False
    code = (o[..., 0].astype(np.int64) << 16) | (o[..., 1].astype(np.int64) << 8) | o[..., 2]
    for _ in range(passes):
        new = code.copy()
        ys, xs = np.nonzero(face)
        for y, x in zip(ys, xs):
            nb = [code[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and 0 <= y + dy < 64 and 0 <= x + dx < 64 and face[y + dy, x + dx]]
            if len(nb) >= 5:
                vals, cnt = np.unique(nb, return_counts=True)
                if cnt.max() >= 5 and vals[cnt.argmax()] != code[y, x]:
                    new[y, x] = vals[cnt.argmax()]
        code = new
    o[..., 0], o[..., 1], o[..., 2] = (code >> 16) & 255, (code >> 8) & 255, code & 255
    return o


def snap_material(o, pup, Q, rep):
    """Master palette by MATERIAL: each part's pixels take the tone of their material's master ramp nearest in lightness (the shading steps
    survive, the hue stays the designed one); facial features and unowned pixels keep the global nearest master colour."""
    _, _, order, owner = cp.render(pup, Q)
    m = o[..., 3] > 0
    L = _luma(o[..., :3])
    out = o.copy()
    fi = [i for i, q in enumerate(order) if q.name == "face"]
    face_med = float(np.median(L[m & (owner == fi[0])])) if fi and (m & (owner == fi[0])).any() else None
    for i, q in enumerate(order):
        sel = m & (owner == i)
        if not sel.any():
            continue
        if (POLISH or cp.GRID) and q.mat == "skin" and q.name not in ("face", "face ear", "neck", "skull") and sel.sum() <= 24:
            tones = skin_tones(pup)                                        # small bare hands: face mid, a lit edge, one shade step outline
            al_ = o[..., 3] > 0
            edge_ = sel & ~ndi.binary_erosion(al_, N4_, border_value=0)
            lx, ly = cp.LIGHT
            lit_ = sel & ~cp.sample(sel, int(round(lx * 1.6)), int(round(ly * 1.6))) & ~edge_
            mi_ = skin_mid(pup)
            out[..., :3][sel] = tones[mi_]
            out[..., :3][lit_] = tones[max(0, mi_ - 1)]
            out[..., :3][edge_] = tones[min(len(tones) - 1, mi_ + 1)]
            continue
        if cp.GRID and q.mat == "skin" and q.name in ("skull", "neck"):
            out[..., :3][sel] = skin_tones(pup)[skin_mid(pup)]
            continue
        if q.mat == "skin":                                                # every skin part shares the FACE's offset (hands match the face)
            tones = skin_tones(pup)
            off = _luma(tones[skin_mid(pup)]) - (face_med if face_med is not None else float(np.median(L[sel])))
            idx = np.abs((L[sel] + off)[:, None] - _luma(tones)[None, :]).argmin(1)
            out[..., :3][sel] = tones[idx]
            continue
        else:
            tones = material_ramp(pup, q.mat)
            mid = _luma(np.array(pup.palette.get(q.mat, (128, 128, 128)), float))
        tl = _luma(tones)
        Lsel = _part_median(L, sel) if POLISH else L[sel]                  # (polish) painted noise removed BEFORE it becomes pixels
        Ladj = Lsel + (mid - np.median(Lsel))                              # re-centre: the part's median lands on its designed mid tone
        idx = np.abs(Ladj[:, None] - tl[None, :]).argmin(1)
        used, cnt = np.unique(idx, return_counts=True)
        while POLISH and len(used) > 3:                                    # (polish) at most 3 tones a part: the rarest folds into its nearest tone
            r = used[int(cnt.argmin())]
            rest_ = [u for u in used if u != r]
            idx[idx == r] = min(rest_, key=lambda u: abs(tl[u] - tl[r]))
            used, cnt = np.unique(idx, return_counts=True)
        out[..., :3][sel] = tones[idx]
    feat = np.zeros(o.shape[:2], bool)
    for k in ("eye", "brow", "mouth", "extra"):
        for x, y, c in rep.get(k, []):
            feat[y, x] = True
    keep = feat | (m & (owner < 0))
    if cp.GRID:                                                            # the uniform outline stays uniform (it is already master ink)
        keep |= m & (o[..., 0] == cp.OUTLINE[0]) & (o[..., 1] == cp.OUTLINE[1]) & (o[..., 2] == cp.OUTLINE[2])
    out[..., :3][keep] = o[..., :3][keep]
    if face_med is not None:
        fsel = m & (owner == fi[0])
        fl = float(np.median(_luma(out[..., :3][fsel]))) if fsel.any() else _luma(skin_tones(pup)[skin_mid(pup)])
        ok_ = MASTER[np.abs(_luma(MASTER) - fl) >= 30]
        ok_lab = _lab(ok_)
        for k_ in ("mouth",):
            for x, y, c in rep.get(k_, []):
                out[y, x, :3] = _hue_nearest(o[y, x, :3], ok_, ok_lab)
    sk = [(x, y) for x, y, c in rep.get("extra", []) if c in "sk"]          # forced skin (brow gap, nose bridge, forehead, chin): the SKIN ramp
    if sk:
        tones = skin_tones(pup)
        off = _luma(tones[skin_mid(pup)]) - (face_med if face_med is not None else _luma(np.array(pup.palette["skin"], float)))
        for x, y in sk:
            out[y, x, :3] = tones[int(np.abs(_luma(o[y, x, :3]) + off - _luma(tones)).argmin())]
    return snap_master(out)


N4_ = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])
INK_DARK = np.array([64, 58, 76], np.uint8)                                 # master ink #403A4C


def polish(o, pup, Q, rep):
    """Polish for a 64 px sprite (the frames read 'choppy'):
    1. clusters: inside every part, a pixel unlike most of its same-part neighbours takes their colour (big flat shapes, 2-3 tones a material);
    2. silhouette: one-pixel spurs removed, one-pixel notches filled (weapons, strings and features protected);
    3. corners: the outermost pixel of a stair-step corner removed, so curves and diagonals read round instead of jagged;
    4. outline: a clean one-pixel outline in each material's OWN darkest master tone (selective outline), redrawn after the corners."""
    _, _, order, owner = cp.render(pup, Q)
    al = o[..., 3] > 0
    prot = np.zeros((64, 64), bool)                                        # never edited: features, forced skin, strings / arrows, weapons
    for k in ("eye", "brow", "mouth", "extra"):
        for x, y, c in rep.get(k, []):
            prot[y, x] = True
    weapon = np.zeros((64, 64), bool)
    for i, q in enumerate(order):
        if q.kind == "line" or q.elem in ("weapon",) or q.name.startswith(("string", "arrow", "bow limb", "staff", "orb")):
            weapon |= owner == i
        if q.name.startswith(("hair", "beard", "bandana", "hood", "fletch", "scarf tail")):     # spikes, tails and braids ARE the silhouette
            weapon |= owner == i
    code = (o[..., 0].astype(np.int64) << 16) | (o[..., 1].astype(np.int64) << 8) | o[..., 2]
    # 1. clusters per part
    for _ in range(3):
        new = code.copy()
        ys, xs = np.nonzero(al & ~prot & ~weapon & (owner >= 0))
        for y, x in zip(ys, xs):
            own = owner[y, x]
            nb = [code[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                  if (dy or dx) and 0 <= y + dy < 64 and 0 <= x + dx < 64 and al[y + dy, x + dx] and owner[y + dy, x + dx] == own]
            if len(nb) >= 5:
                vals, cnt = np.unique(nb, return_counts=True)
                if cnt.max() >= 5 and vals[cnt.argmax()] != code[y, x]:
                    new[y, x] = vals[cnt.argmax()]
        code = new
    out = o.copy()
    out[..., 0], out[..., 1], out[..., 2] = (code >> 16) & 255, (code >> 8) & 255, code & 255
    # 2. spurs and notches
    for _ in range(2):
        al = out[..., 3] > 0
        p_ = np.pad(al, 1)
        n4 = p_[:-2, 1:-1].astype(int) + p_[2:, 1:-1] + p_[1:-1, :-2] + p_[1:-1, 2:]
        spur = al & (n4 <= 1) & ~prot & ~weapon
        out[spur, 3] = 0
        al = out[..., 3] > 0
        p_ = np.pad(al, 1)
        n4 = p_[:-2, 1:-1].astype(int) + p_[2:, 1:-1] + p_[1:-1, :-2] + p_[1:-1, 2:]
        notch = ~al & (n4 >= 3)
        for y, x in zip(*np.nonzero(notch)):
            nbs = [(y + dy, x + dx) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= y + dy < 64 and 0 <= x + dx < 64 and al[y + dy, x + dx]]
            cols = [tuple(out[a_, b_, :3]) for a_, b_ in nbs]
            out[y, x, :3] = max(set(cols), key=cols.count); out[y, x, 3] = 255
            owner[y, x] = owner[nbs[0]]
    # 3. stair-step corners: an edge pixel with two transparent 4-neighbours on adjacent sides and filled pixels on the other two
    al = out[..., 3] > 0
    for y in range(1, 63):
        for x in range(1, 63):
            if not al[y, x] or prot[y, x] or weapon[y, x]:
                continue
            up, dn, lf, rt = al[y - 1, x], al[y + 1, x], al[y, x - 1], al[y, x + 1]
            if (not up and not lf and dn and rt and al[y + 1, x + 1]) or (not up and not rt and dn and lf and al[y + 1, x - 1]) or \
               (not dn and not lf and up and rt and al[y - 1, x + 1]) or (not dn and not rt and up and lf and al[y - 1, x - 1]):
                if al[y - 1:y + 2, x - 1:x + 2].sum() <= 5:                 # a real corner tip, not a pixel inside a thin limb
                    out[y, x, 3] = 0
    # 4. selective outline in each material's own darkest master tone
    al = out[..., 3] > 0
    edge = al & ~ndi.binary_erosion(al, N4_, border_value=0) & ~prot & ~weapon
    for i, q in enumerate(order):                                          # small bare hands keep their own one-step outline
        if q.mat == "skin" and q.name not in ("face", "face ear", "neck", "skull") and (owner == i).sum() <= 24:
            edge &= owner != i
    darkest = {}
    for i, q in enumerate(order):
        sel = edge & (owner == i)
        if not sel.any():
            continue
        if q.mat not in darkest:
            tones = skin_tones(pup) if q.mat == "skin" else material_ramp(pup, q.mat)
            d = tones[int(np.argmin(_luma(tones)))]
            chroma = int(d.max()) - int(d.min())
            darkest[q.mat] = d if (q.mat == "skin" or chroma <= 40) else INK_DARK   # wine / plum darks read as a coloured fringe: neutral ink
        out[..., :3][sel] = darkest[q.mat]
    return out


def snap_master(o):
    """Every opaque pixel -> the nearest master-palette colour (CIELAB distance)."""
    m = o[..., 3] > 0
    if not m.any():
        return o
    cols, inv = np.unique(o[..., :3][m].reshape(-1, 3), axis=0, return_inverse=True)
    d = ((_lab(cols)[:, None, :] - MASTER_LAB[None, :, :]) ** 2).sum(-1)
    o[..., :3][m] = MASTER[d.argmin(1)][inv.ravel()]
    return o


# ------------------------------------------------------------------------------------------------------------------ geometry for effects
def info_of(pup, Q):
    parts = {q.name: q for q in pup.build(Q)}
    rig = pup.rig
    cen = lambda n: tuple(np.array(parts[n].geo if parts[n].kind == "poly" else [parts[n].geo[0]], float).reshape(-1, 2).mean(0))
    b = base_of(pup)
    i = {"pelvis": tuple(Q["pelvis"])}
    if b == "knight":
        i["tip"] = tuple(rig.get("wtip", rig.get("tip")))
        i["hand"] = tuple(Q["grip"])
        i["palm"] = tuple(rig["hd_n"])
        i["shield"] = tuple(rig.get("shc", rig["hd_n"]))
    elif b == "caster":
        i["tip"] = tuple(parts["orb"].geo[0]) if "orb" in parts else tuple(rig["orb"])
        i["palm"] = cen("near palm")
    elif b == "rogue":
        i["tip"] = tuple(parts["dagger"].geo[2])
        i["hand"] = tuple(rig["hd_f"]); i["palm"] = tuple(rig["hd_n"])
    else:
        i["bow"] = cen("bow hand")
        i["tip"] = tuple(parts["arrow head"].geo[1]) if "arrow head" in parts else tuple(parts["near hand"].geo[0])
        i["hand"] = cen("near hand")
    feet = [q for n, q in parts.items() if n in ("near sabaton", "far sabaton", "near boot", "far boot", "toe")]
    i["feet_x"] = [float(np.array(q.geo).mean(0)[0]) for q in feet] or [float(Q["pelvis"][0])]
    return i


def fx_kit(pup, glow=(90, 220, 230)):
    shim = SimpleNamespace(palette=MASTER, look=SimpleNamespace(skin=pup.palette["skin"], glow=glow))    # effects in master colours only
    return ca.FX(shim), glow


GLOW = {"soraya": (90, 220, 230), "varek": (110, 160, 230), "tamsin": (250, 236, 170), "wilhelmina": (120, 200, 110), "ysolde": (180, 230, 250)}


def effects(fx, glow, pup, name, o, info, prev):
    if not name:
        return
    tx, ty = info["tip"]
    big = name.endswith("_big")
    base = name.replace("_big", "")
    core = tuple(min(255, int(v * 0.35 + 170)) for v in glow)
    b = base_of(pup)
    if base == "impact":
        if not cp.GRID:
            fx.spark(o, tx - 1, ty, r=(4.6 if big else 3.4) * (0.7 if cp.GRID else 1.0), over=True)
    elif base == "glint":                                            # glints read as stray pixels / a star glitch at the tip
        if not cp.GRID:
            fx.spark(o, tx, ty, r=2.6 if big else 2.0, over=True)
    elif base == "dust":
        for x in info["feet_x"][:1]:
            fx.kick(o, x, n=2, size=0.8, seed=3, dark=True)
    elif base == "slam":                                              # axe into the ground: burst at the head + dust both sides
        fx.spark(o, tx, min(ty, 56), r=5.0 if big else 4.0)
        fx.kick(o, tx - 4, n=3, size=1.2 if big else 1.0, seed=5, dark=True)
        fx.kick(o, tx + 4, n=2, size=1.0, seed=6, dark=True)
    elif base == "spark":
        if not cp.GRID:
            fx.spark(o, tx + 1, ty, r=4.2 if big else 3.0)
    elif base == "shield":
        sx, sy = info.get("shield", info["tip"])
        fx.spark(o, sx + 4, sy - 2, r=3.6 if big else 2.8, over=True)
    elif base == "smear" and prev is not None and not cp.GRID:                       # steel smear: an ARC around the hand from the last tip to this one
        g = np.array(info.get("hand", info["pelvis"]), float)
        p0, p1 = np.array(prev["tip"], float) - g, np.array(info["tip"], float) - g
        a0, a1 = math.atan2(p0[1], p0[0]), math.atan2(p1[1], p1[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        if cp.GRID:
            da = float(np.clip(da, -1.2, 1.2)); a0 = a1 - da
        r0, r1 = np.linalg.norm(p0), np.linalg.norm(p1)
        if cp.GRID:
            r0 = r1 = min(r0, r1) * 0.92                                   # the trail hugs the blade, inside the tip
        pts = [tuple(g + (r0 + (r1 - r0) * k / 6) * np.array([math.cos(a0 + da * k / 6), math.sin(a0 + da * k / 6)])) for k in range(7)]
        if cp.GRID:
            for k in range(3, 6):
                fx.bar(o, pts[k], pts[k + 1], 2.4 + (k - 3) * 0.8, (214, 214, 216))
                fx.bar(o, pts[k], pts[k + 1], 1.0 + (k - 3) * 0.5, (244, 236, 223))
        else:
            for k in range(6):
                fx.bar(o, pts[k], pts[k + 1], 2.4 if k > 1 else 1.6, (214, 214, 216))
                if k > 2:
                    fx.bar(o, pts[k], pts[k + 1], 1.2, (232, 227, 217))
    elif base == "orb":
        fx.disc(o, tx, ty - 3.2, 1.0, core)
    elif base == "glow":
        px, py = info["palm"]
        fx.disc(o, px + 1, py, 1.8, glow, over=True); fx.disc(o, px + 1, py, 0.9, core, over=True)
    elif base in ("spell", "spell2"):
        px, py = info["palm"]
        bx = min(px + (6 if base == "spell" else 15), 58.5)
        w = (3.0 if big else 2.4) * (1.35 if cp.GRID else 1.0)
        fx.bar(o, (px + 2, py), (bx, py), w - 0.8, glow)
        fx.disc(o, bx, py, w, glow); fx.disc(o, bx + 0.5, py, w / 2, core)
    elif base in ("pillar", "pillar2"):                              # a column of light on the target
        x0 = float(np.clip(tx, 44.5, 56.5)) if cp.GRID else 55.5          # the column stands where the staff points
        top = 18 if base == "pillar2" else 34
        fx.bar(o, (x0, 57), (x0, top), 4.6 if big else 3.6, glow)
        fx.bar(o, (x0, 57), (x0, top + 3), 1.8, core)
    elif base in ("thorns", "thorns2"):                              # thorns erupt from the ground at the target
        h = 7 if base == "thorns" else 11
        for k, x0 in enumerate((51.5, 55.0, 58.5)):
            fx.bar(o, (x0, 58), (x0 + (k - 1) * 1.5, 58 - h - (2 if k == 1 else 0) - (3 if big else 0)), 2.0, (60, 130, 70))
    elif base in ("knives1", "knives2") and cp.GRID:
        hx, hy = info.get("hand", info["tip"])
        if base == "knives1":
            for dy in (-1.5, 1.8):
                fx.bar(o, (hx + 1, hy + dy), (hx + 8, hy + dy - 1.0), 2.2, (214, 214, 216))
                fx.bar(o, (hx + 1.5, hy + dy), (hx + 7, hy + dy - 0.8), 0.9, (244, 236, 223))
    elif base in ("knives1", "knives2"):
        hx, hy = info.get("hand", info["tip"])
        for dy, off in ((-1.5, 0), (1.8, -3)):
            ax_ = min(hx + (8 if base == "knives1" else 17) + off, 59.0)
            fx.bar(o, (ax_ - (6 if cp.GRID else 4), hy + dy), (ax_, hy + dy), 2.2 if cp.GRID else 1.4, (214, 214, 216))
    elif base == "volley":                                           # the arrow leaves upward
        hx, hy = info["bow"]
        fx.bar(o, (hx + 2, hy - 4), (hx + 7, hy - 14), 2.0 if cp.GRID else 1.2, (201, 160, 100))
        fx.thrust(o, (hx + 2, hy - 2), -60, length=3.0, w=3.0, back=2.0)
    elif base == "rain":                                             # ice shards falling on the target
        xs_ = (46.0, 50.0, 54.5, 58.5) if cp.GRID else (50.0, 54.5, 58.5)
        for k, x0 in enumerate(xs_):
            y0 = 30 + (k * 5 if cp.GRID else k * 6)
            fx.bar(o, (x0 - 2, y0 - 7), (x0, y0), (2.8 if cp.GRID else 1.6) if not big else (3.2 if cp.GRID else 2.0), glow)
            if cp.GRID:
                fx.bar(o, (x0 - 1.6, y0 - 5.6), (x0 - 0.2, y0 - 0.8), 1.0, core)
    elif base == "frost":
        fx.spark(o, 55.0, 54.0, r=4.6 if big else 3.6, rgb=core, rim=glow)
    elif b == "caster":
        px, py = info["palm"]
        if base == "motes":
            for k, (dx, dy) in enumerate(((-5, 4), (5, 3), (-3, -5))):
                fx.disc(o, px + dx, py + dy, 1.0, glow if k % 2 else core)
        elif base == "charge":
            fx.disc(o, px, py - 1.5, 3.2 if big else 2.4, glow, over=True)
            fx.disc(o, px, py - 1.5, 1.4 if big else 1.2, core, over=True)
            r = 5.4 if big else 4.4
            for a0 in (20, 110, 200, 290):
                q = [(px + r * math.cos(math.radians(a0 + t)), py - 1.5 + r * math.sin(math.radians(a0 + t))) for t in (0, 25, 50)]
                fx.bar(o, q[0], q[1], 1.4, glow); fx.bar(o, q[1], q[2], 1.4, glow)
        elif base == "burst":
            fx.disc(o, px + 3.5, py, 3.6 if big else 3.0, glow)
            fx.disc(o, px + 4.0, py, 1.6 if big else 1.2, core)
        elif base in ("bolt1", "bolt2") and cp.GRID:
            bx = min(px + (6 if base == "bolt1" else 14), 57.5)
            fx.bar(o, (bx - 4, py), (bx, py), 2.0, glow)
            fx.disc(o, bx, py, 3.4 if big else 3.0, glow); fx.disc(o, bx + 0.3, py, 1.6, core)
        elif base in ("bolt1", "bolt2"):
            bx = min(px + (11 if base == "bolt1" else 19), 58.5)
            w = (3.2 if big else 2.6) * (1.3 if cp.GRID else 1.0)
            fx.bar(o, ((px + 1) if cp.GRID else (bx - 9), py), (bx, py), w - 0.6, glow)
            fx.disc(o, bx, py, w, glow); fx.disc(o, bx + 0.5, py, w / 2, core)
            if cp.GRID:
                fx.disc(o, px + 1, py, 2.2, glow); fx.disc(o, px + 1, py, 1.0, core)
        elif base == "target":
            if big or not cp.GRID:
                fx.spark(o, 57.5, py, r=5.0 if big else 4.0, rgb=core, rim=glow)
    elif base == "target":
        if big or not cp.GRID:
            fx.spark(o, 57.5, info.get("palm", info["tip"])[1], r=5.0 if big else 4.0, rgb=core, rim=glow)
    elif b == "archer":
        hx, hy = info["bow"]
        shaft, head, fl = (201, 160, 100), (214, 214, 216), (232, 227, 217)
        if base in ("arrow1", "arrow2") and cp.GRID:
            if base == "arrow1":
                fx.bar(o, (hx + 1, hy), (hx + 13, hy), 2.0, shaft)
                fx.bar(o, (hx + 12, hy), (hx + 15, hy), 2.4, head)
                fx.bar(o, (hx + 2, hy), (hx + 11, hy), 0.9, fl)
        elif base in ("arrow1", "arrow2"):
            ax_ = min(hx + (12 if base == "arrow1" else 22), 60.0)
            fx.bar(o, (ax_ - 9, hy), (ax_, hy), 1.2, shaft)
            fx.bar(o, (ax_ - 0.5, hy), (ax_ + 2.0, hy), 1.8, head)
            fx.bar(o, (ax_ - 10, hy - 0.8), (ax_ - 8, hy - 0.8), 1.2, fl)
            if big:
                fx.bar(o, (ax_ - 16, hy), (ax_ - 10, hy), 1.4, fl)
            if base == "arrow1":
                fx.thrust(o, (hx + 2, hy), 0, length=3.5 if big else 3.0, w=3.0, back=2.0)
        elif base == "hit":
            fx.spark(o, 58.5, hy, r=4.2 if big else 3.0)
    elif base == "hit":
        fx.spark(o, 58.5, info.get("hand", info["tip"])[1], r=4.2 if big else 3.0)


def tint(o, kind):
    m = o[..., 3] > 0
    if cp.GRID:                                                            # the outline and dark accents stay: the figure never ghosts
        L_ = o[..., :3].astype(float) @ np.array([0.299, 0.587, 0.114])
        m = m & (L_ >= 70)
        if kind == "fade":                                                 # death fade: a darker palette shift, opaque
            o[..., :3][m] = (o[..., :3][m].astype(float) * 0.86).astype(np.uint8)
            return
    col, f = {"flash": ((255, 250, 240), 0.26 if cp.GRID else 0.62), "hurt": ((255, 236, 228), 0.28 if cp.GRID else 0.45),
              "fade": (BG, 0.32 if cp.GRID else 0.7)}[kind]
    o[..., :3][m] = (o[..., :3][m].astype(float) * (1 - f) + np.array(col, float) * f).astype(np.uint8)


def lone_pixels(o):
    al = o[..., 3] > 0
    p = np.pad(al, 1)
    nb = sum(p[1 + dy:65 + dy, 1 + dx:65 + dx].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
    return int((al & (nb == 0)).sum())


# ------------------------------------------------------------------------------------------------------------------ build + gate
def build(pup, painted):
    tex, pal = pr.textures(pup, painted)
    fx, glow = fx_kit(pup, GLOW.get(pup.name, (90, 220, 230)))
    R, K = pup.rest, pup.key
    d_ = LUNGE.get(pup.name, 0) if cp.GRID else 0
    if d_:
        R, K = shift_all(R, -((3 * d_) // 4)), shift_all(K, d_ - (3 * d_) // 4)
    A = lambda t, **kw: ov(fp.lerp_pose(R, K, t), **kw)
    spec = rows_for(pup, R, K, A)
    rows, frames, reps, faces, lines, poses, fails, notes = {}, {}, {}, {}, {}, {}, [], []
    motion = {}
    for row in ROWS:
        seq = expand(spec[row])
        out, prev = [], None
        for i, f in enumerate(seq):
            Q = fit_reach(pup, f.Q)
            nm = f"{row.lower()}{i:02d}"
            a, rep = fp.render_frame(pup, Q, tex, pal, f.mouth)
            a = snap_material(a, pup, Q, rep)                            # master palette BEFORE the gate: the gate judges the final colours
            prot = np.zeros((64, 64), bool)
            for k_ in ("eye", "brow", "mouth", "extra"):
                for x_, y_, c_ in rep[k_]:
                    prot[y_, x_] = True
            for q_ in cp.zsorted(pup, Q):
                if q_.kind == "line" or (q_.mat == "skin" and q_.name not in ("face", "face ear", "neck", "skull")):
                    prot |= cp.mask_of(q_)
            a = smooth_face(a, pup, Q, rep)
            a[..., :3] = pr.despeckle(a[..., :3], (a[..., 3] > 0) & ~prot, passes=3, nbr=a[..., 3] > 0)
            if POLISH:
                a = polish(a, pup, Q, rep)
                rep["extra"] = [e for e in rep["extra"] if e[2] != "h"]   # creases again on the polished fists, then master + despeckle
                a = snap_master(fd.hands(a, pup, Q, rep))
                for x_, y_, c_ in rep["extra"]:
                    prot[y_, x_] = True
                hair_ = np.zeros((64, 64), bool)
                for q_ in cp.zsorted(pup, Q):
                    if q_.elem == "weapon" or q_.name.startswith(("hair", "beard", "bandana", "hood", "fletch", "scarf tail", "string", "arrow", "bow")):
                        hair_ |= cp.mask_of(q_)
                a[..., :3] = pr.despeckle(a[..., :3], (a[..., 3] > 0) & ~prot & ~hair_, passes=2, nbr=a[..., 3] > 0)
                for q_ in cp.zsorted(pup, Q):                                  # bare hands: despeckled against their OWN pixels only
                    if q_.mat == "skin" and q_.name not in ("face", "face ear", "neck", "skull"):
                        hm = cp.mask_of(q_) & (a[..., 3] > 0)
                        if hm.sum() >= 6:
                            a[..., :3] = pr.despeckle(a[..., :3], hm & ~prot, passes=1, nbr=hm)
            frames[nm], reps[nm], poses[nm] = a.copy(), rep, Q
            faces[nm] = fd.anchors(pup, Q)[2]
            lines[nm] = fp.line_mask(pup, Q)
            fails += [x for x in fp.body_checks(pup, nm, Q, a, rep, lines[nm]) if not x[1].startswith("AP-22")]   # ramps = the master palette's
            if not ({"air", "hover"} & f.tags):
                fails += [(f"{pup.name} {nm}", "AP-32 floating foot", m) for m in jc.floating_feet(pup, Q)]
            info = info_of(pup, Q)
            o = a.copy()
            effects(fx, glow, pup, f.fx, o, info, prev)
            if f.tint:
                tint(o, f.tint)
            snap_master(o)
            n_lone = lone_pixels(o)
            if n_lone:
                ca.final_clean([o])
                notes.append(f"{nm}: {n_lone} lone effect pixel(s) removed")
            out.append((o, f.ms, f.tags, info))
            prev = info
        rows[row] = out
        lead = {"knight": "hand", "caster": "palm", "archer": "hand"}.get(base_of(pup), "tip")
        if pup.name in ("darius", "corin", "leif", "kaida", "ilsa", "halden", "idris", "ragnar", "varek"):
            lead = "tip"                                                 # blades and polearms: the tip carries the blow
        rel = lambda k: np.subtract(out[k][3][lead], out[k][3]["pelvis"])
        wpn = (lambda k: np.subtract(out[k][3].get("bow", out[k][3]["tip"]), out[k][3]["pelvis"]))      # the weapon's own path too
        motion[row] = dict(lead=[tuple(rel(k)) for k in range(len(out))], pelvis=[out[k][3]["pelvis"] for k in range(len(out))],
                           tip=[tuple(np.subtract(out[k][3]["tip"], out[k][3]["pelvis"])) for k in range(len(out))], ms=[x[1] for x in out])
        if row in ("Attack", "Critical"):
            steps = [0.0] + [float(np.linalg.norm(rel(k) - rel(k - 1))) for k in range(1, len(out))]
            strikes = [k for k, x in enumerate(out) if "strike" in x[2]]
            if strikes and max(steps[k] for k in strikes) < 0.85 * max(steps):
                fails.append((f"{pup.name} {row}", "MOTION strike speed", f"strike step {max(steps[k] for k in strikes):.1f} px < fastest {max(steps):.1f}"))
        for k in range(1, len(out)):
            if any(getattr(x, "tint", None) for x in seq[k - 1:k + 1]) or "strike" in seq[k].tags:
                continue
            a0, a1 = out[k - 1][0][..., 3] > 0, out[k][0][..., 3] > 0
            ch_ = (a0 ^ a1).sum() / max(1, (a0 | a1).sum())
            if ch_ > 0.55:
                fails.append((f"{pup.name} {row}{k:02d}", "MOTION pop", f"{ch_:.0%} of the silhouette changes in one step"))
    strike = next(nm for nm in frames if nm.startswith("attack") and "strike" in rows["Attack"][int(nm[-2:])][2])
    for d in (frames, reps, faces, lines):
        d["rest"] = d.pop("idle00"); d["key"] = d.pop(strike)
    fails += [(f"{pup.name} {m}", "AP-31 limb stretch", "") for m in jc.stretch(pup, dict(poses, rest=pup.rest))]
    return rows, (frames, reps, faces, lines), fails, notes, motion


def cast_checks(pups, sheets, motions):
    """Cast-wide: master palette only, roughly one figure size, and a different motion style for every pair."""
    fails = []
    mset = {tuple(c) for c in MASTER}
    for ch, rows in sheets.items():
        off = sum(int(sum(tuple(c) not in mset for c in o[..., :3][o[..., 3] > 0])) for fr in rows.values() for o, *_ in fr)
        if off:
            fails.append((ch, "CAST palette", f"{off} pixel(s) outside the master palette"))
    # size: body height at rest (head top to ground, weapons / effects excluded) and head radius
    hts = {}
    for pup in pups:
        ys = [p_[1] for q in pup.build(pup.rest) if q.elem not in ("weapon", "shield", "cape") and q.kind == "poly" for p_ in q.geo]
        hts[pup.name] = 57.4 - min(ys)
    med = float(np.median(list(hts.values())))
    for ch, h in hts.items():
        if not (0.78 <= h / med <= 1.18):
            fails.append((ch, "CAST size", f"rest height {h:.1f} px vs cast median {med:.1f} ({h / med:.0%})"))
    # motion style: attack lead path + body travel + timing, resampled; every pair must differ
    def sig(m):
        out = []
        for row, n in (("Attack", 12), ("Dodge", 6), ("Idle", 4)):
            lead, pel, ms = np.array(m[row]["lead"], float), np.array(m[row]["pelvis"], float), np.array(m[row]["ms"], float)
            tipp = np.array(m[row]["tip"], float)
            t = np.linspace(0, len(lead) - 1, n)
            idx = lambda arr: np.array([np.interp(t, np.arange(len(arr)), arr[:, j]) for j in range(arr.shape[1])]).T
            out += [idx(lead).ravel(), idx(tipp).ravel(), (idx(pel) - pel[0]).ravel() * 1.5, [ms.sum() / 100.0, len(ms) * 2.0]]
        return np.concatenate([np.ravel(x) for x in out])
    sigs = {ch: sig(m) for ch, m in motions.items()}
    names = list(sigs)
    near = {}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            d = float(np.sqrt(((sigs[names[i]] - sigs[names[j]]) ** 2).mean()))
            near.setdefault(names[i], []).append((d, names[j])); near.setdefault(names[j], []).append((d, names[i]))
            if d < 3.0:
                fails.append((names[i], "CAST motion twins", f"motion signature too close to {names[j]} ({d:.1f})"))
    return fails, hts, {ch: min(v) for ch, v in near.items()}


def pack(ch, rows, out):
    allm = np.zeros((64, 64), bool)
    for fr in rows.values():
        for o, *_ in fr:
            allm |= o[..., 3] > 0
    ys, xs = np.nonzero(allm)
    x0, x1, y0, y1 = max(0, xs.min() - 1), min(64, xs.max() + 2), max(0, ys.min() - 1), min(64, ys.max() + 2)
    cw, chh = x1 - x0, y1 - y0
    ncol = max(len(v) for v in rows.values())
    sheet = np.zeros((chh * len(ROWS), cw * ncol, 3), np.uint8); sheet[:] = KEY
    meta = {"cell": [int(cw), int(chh)], "origin_in_64_cell": [int(x0), int(y0)], "ground_row_in_cell": round(57.4 - y0, 1),
            "palette": "graphics/master_palette.json", "rows": []}
    S, lab = 3, 70
    prev = Image.new("RGB", (lab + ncol * (cw * S + 2), len(ROWS) * (chh * S + 2)), (20, 20, 24))
    gif = []
    for r, row in enumerate(ROWS):
        meta["rows"].append({"name": row, "row": r, "frames": len(rows[row]), "ms": [int(x[1]) for x in rows[row]]})
        ImageDraw.Draw(prev).text((4, r * (chh * S + 2) + 4), row, fill=(255, 255, 0))
        for c, (o, ms, tags, info) in enumerate(rows[row]):
            crop = o[y0:y1, x0:x1]
            m = crop[..., 3] > 0
            cell = sheet[r * chh:(r + 1) * chh, c * cw:(c + 1) * cw]
            cell[m] = crop[..., :3][m]
            t = np.zeros((chh, cw, 3), np.uint8); t[:] = BG; t[m] = crop[..., :3][m]
            prev.paste(Image.fromarray(t).resize((cw * S, chh * S), Image.NEAREST), (lab + c * (cw * S + 2), r * (chh * S + 2)))
            gif.append((Image.fromarray(t).resize((cw * 4, chh * 4), Image.NEAREST), ms))
    save_png(Image.fromarray(sheet), out / f"{ch}_sheet.png")
    save_png(prev, out / f"{ch}_sheet_3x.png")
    (out / f"{ch}_sheet.json").write_text(_json.dumps(meta, indent=1))
    ims = [g.convert("P", palette=Image.ADAPTIVE, colors=255, dither=Image.Dither.NONE) for g, _ in gif]
    ims[0].save(out / f"{ch}_battle.gif", save_all=True, append_images=ims[1:], duration=[int(ms) for _, ms in gif], loop=0, disposal=2)
    return meta


def faces_sheet(sheets, reps_all, out, name="cast_faces.png"):
    """Rest-frame and strike-frame face crops (14 px) of every character at 10x, for judging the faces round by round."""
    Z, R = 10, 7
    names = list(sheets)
    im = Image.new("RGB", (6 * (2 * R * Z + 4), ((len(names) + 2) // 3) * (2 * R * Z + 16)), (14, 14, 14))
    for i, ch in enumerate(names):
        for j, (nm, o) in enumerate((("rest", sheets[ch]["Idle"][0][0]), ("key", sheets[ch]["Attack"][[k for k, x in enumerate(sheets[ch]["Attack"]) if "strike" in x[2]][0]][0]))):
            ex, ey = reps_all[ch][nm]["anchor"]
            t = np.zeros((64, 64, 3), np.uint8); t[:] = BG; m = o[..., 3] > 0; t[m] = o[..., :3][m]
            c = np.zeros((2 * R, 2 * R, 3), np.uint8); c[:] = BG
            y0, x0 = ey - R, ex - R
            c[max(0, -y0):, max(0, -x0):] = t[max(0, y0):y0 + 2 * R, max(0, x0):x0 + 2 * R][: 2 * R - max(0, -y0), : 2 * R - max(0, -x0)]
            x = (i % 3) * 2 * (2 * R * Z + 4) + j * (2 * R * Z + 4); y = (i // 3) * (2 * R * Z + 16)
            im.paste(Image.fromarray(c).resize((2 * R * Z, 2 * R * Z), Image.NEAREST), (x, y + 14))
            ImageDraw.Draw(im).text((x + 3, y + 1), f"{ch} {nm}", fill=(255, 255, 0))
    save_png(im, out / name)


LAYER_COLS = {"head": (0, 220, 255), "torso": (40, 200, 60), "front_arm": (255, 120, 110), "rear_arm": (255, 60, 220), "front_leg": (60, 90, 255),
              "rear_leg": (20, 30, 140), "weapon": (130, 255, 200), "shield": (255, 170, 0), "robe": (110, 180, 90), "cape": (150, 110, 60)}


def layers_view(pup, poses, out):
    """The template view: every layer (limb / garment / weapon) in its own label colour with its 1 px ring, rest and strike frames at 6x."""
    S = 6
    im = Image.new("RGB", (len(poses) * (64 * S + 6), 64 * S + 16), (14, 14, 14))
    for k, (nm, Q) in enumerate(poses):
        order = cp.zsorted(pup, Q)
        t = np.zeros((64, 64, 3), np.uint8); t[:] = (40, 36, 52)
        for q in order:
            m = cp.mask_of(q)
            if not m.any():
                continue
            c = np.array(LAYER_COLS.get(q.elem, (200, 200, 200)), float)
            c = c * (0.75 + 0.25 * ((hash(q.name) % 5) / 4.0))            # sibling layers of one group in slightly different shades
            edge = m & ~ndi.binary_erosion(m, N4_, border_value=0)
            t[m] = c.astype(np.uint8); t[edge] = (16, 12, 20)
        im.paste(Image.fromarray(t).resize((64 * S, 64 * S), Image.NEAREST), (k * (64 * S + 6), 16))
        ImageDraw.Draw(im).text((k * (64 * S + 6) + 3, 2), f"{pup.name} {nm} layers", fill=(255, 255, 0))
    save_png(im, out / f"{pup.name}_layers.png")


def contact(sheets, out, name="cast_contact.png"):
    """One reviewing sheet: every character's rest, attack strike and dodge peak at 3x, in a row."""
    S = 3
    names = list(sheets)
    im = Image.new("RGB", (6 * (64 * S + 2) + 90, len(names) * (64 * S + 2)), (14, 14, 14))
    for r, ch in enumerate(names):
        rows = sheets[ch]
        picks = [rows["Idle"][0], rows["Attack"][len(rows["Attack"]) // 2 - 1], rows["Attack"][len(rows["Attack"]) // 2],
                 rows["Critical"][len(rows["Critical"]) // 2], rows["Dodge"][2], rows["Death"][3]]
        ImageDraw.Draw(im).text((4, r * (64 * S + 2) + 6), ch, fill=(255, 255, 0))
        for c, (o, *_) in enumerate(picks):
            t = np.zeros((64, 64, 3), np.uint8); t[:] = BG; m = o[..., 3] > 0; t[m] = o[..., :3][m]
            im.paste(Image.fromarray(t).resize((64 * S, 64 * S), Image.NEAREST), (90 + c * (64 * S + 2), r * (64 * S + 2)))
    save_png(im, out / name)


def main():
    import cast_roster as cr
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
    out.mkdir(parents=True, exist_ok=True)
    chars = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] != "all" else [p.name for p in cr.ALL]
    for kv in (sys.argv[3].split(",") if len(sys.argv) > 3 else []):          # ch:seed picks for roster paintings
        k_, v_ = kv.split(":"); ROSTER_PICK[k_] = int(v_)
    pups = [cr.BY_NAME[c] for c in chars]
    allf, allr, allfa, alll, fails, notes, sheets, motions = {}, {}, {}, {}, [], [], {}, {}
    for pup in pups:
        rows, (frames, reps, faces, lines), f_, n_, motion = build(pup, painting(pup))
        ch = pup.name
        allf[ch], allr[ch], allfa[ch], alll[ch], sheets[ch], motions[ch] = frames, reps, faces, lines, rows, motion
        fails += f_; notes += [f"{ch} {n}" for n in n_]
        meta = pack(ch, rows, out)
        layers_view(pup, [("rest", pup.rest), ("key", pup.key)], out)
        print(f"{ch}: " + ", ".join(f"{r['name']} {r['frames']}" for r in meta["rows"]) + f"  cell {meta['cell']}", flush=True)
    skins = {p.name: [tuple(p.palette["skin"])] + [tuple(int(v) for v in c) for c in skin_tones(p)] for p in pups}
    fails = ap.check_cast(allf, allr, allfa, alll, skins) + fails
    cf, hts, nearest = cast_checks(pups, sheets, motions)
    fails += cf
    contact(sheets, out)
    faces_sheet(sheets, allr, out)
    import re
    groups, examples = {}, {}
    for s_, c_, m_ in fails:                       # readable: one line per (character, check, message shape), frames listed
        ch_, _, fr_ = s_.partition(" ")
        key_ = (ch_, c_, re.sub(r"\(?-?\d+(\.\d+)?\)?", "#", m_))
        groups.setdefault(key_, []).append(fr_ or "-")
        examples.setdefault(key_, m_)
    lines_ = [f"FAIL {ch_:10s} {c_:26s} {len(frs):3d} frame(s): {examples[(ch_, c_, m_)]}   [{', '.join(frs[:8])}{' ...' if len(frs) > 8 else ''}]"
              for (ch_, c_, m_), frs in sorted(groups.items())]
    stats = [f"{ch:10s} rest height {hts[ch]:.1f} px, nearest motion style: {nearest.get(ch, (0, '-'))[1]} ({nearest.get(ch, (0, '-'))[0]:.1f})"
             for ch in [p.name for p in pups]]
    txt = ["battle-sheet gate (every frame, before effects and tints; colours already snapped to the master palette, so AP-22 hue ramps are the palette's own)"] + \
          (lines_ or ["PASS: no anti-pattern tripped"]) + ["", "size and motion distance:"] + stats + [""] + notes
    (out / "sheet_gate.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
    print("\n".join(txt[:90]))


if __name__ == "__main__":
    main()
