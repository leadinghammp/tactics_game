#!/usr/bin/env python3
"""fe_mannequin.py - paint a character over the free colour-coded template mannequin (Ozzbit Games 'template_free').

The template gives, per frame, six limb masks (head, torso, near arm, far arm, near leg, far leg), a 1 px outline
and a 2x2 face marker. Every limb here is bound to its template limb: pixels are painted from their position along the
limb axis (u, shoulder->hand, hip->foot, neck->hip) and across it (v, lit side to shade side). Art that sits outside
the mannequin (hair, cape, weapon, robe skirt) is anchored to the head, neck and hand of that frame, with secondary
motion taken from the frame-to-frame torso velocity. White crescents in the template are repainted as effects.

Rules measured from the reference packs (see references/free-asset-study.md):
  * dark plum outline (never pure black), shadows hue-shifted toward plum, <=16 colours per character
  * tiny flat ground shadow, idle body bob 1 px, secondary motion 4-6 px, smear tones: white core, cream rim
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_battle as fb                      # noqa: E402
import fe_battle3 as b3                     # noqa: E402
from fe_battle import Part, bres            # noqa: E402

HERE = Path(__file__).resolve().parent
TPL_DIR = HERE.parent / "graphics" / "mannequin" / "template_free"
CELL = 128
CLIP_LIST = [("design", 1), ("idle", 10), ("walk", 10), ("run", 10), ("jump", 6), ("fall", 4), ("fall_loop", 3), ("combo_1", 3), ("combo_1_end", 4)]
FPS_MS = {"shoot": 80, "windup": 100, "hurt": 80, "death_air": 90, "design": 100, "idle": 100, "walk": 80, "run": 70, "jump": 90, "fall": 90, "fall_loop": 90, "combo_1": 70, "combo_1_end": 90}
LOOPS = {"idle", "walk", "run", "fall_loop"}

LIMB_COL = {"head": (102, 190, 203), "torso": (120, 166, 108), "arm_n": (215, 126, 126), "arm_f": (169, 66, 119),
            "leg_n": (84, 137, 177), "leg_f": (40, 53, 132)}
LIMBS = ["head", "torso", "arm_n", "arm_f", "leg_n", "leg_f"]
HEAD, TORSO, ARM_N, ARM_F, LEG_N, LEG_F, LINE, OTHER = 1, 2, 3, 4, 5, 6, 7, 8
MINT = (166, 252, 219)
LIGHT = np.array([-0.6, -0.8])
PLUM = (30, 17, 27)            # outline: plum-black like the knight reference (#1a0e13 .. #2a1520)
PLUM_COOL = (24, 24, 44)       # outline on metal
SHADOW = (30, 24, 44)
SHADE_TINT = (84, 38, 70)
REDUCE = {**b3.REDUCE, "C": {0: 0, 1: 1, 2: 3, 3: 3, 4: "OW"}, "B": {0: 0, 1: 1, 2: 3, 3: 3, 4: "OW"}}


# ================================================================================================ template reading
def template_frames(clip, n):
    im = Image.open(TPL_DIR / f"male_hero_template-{clip}.png").convert("RGBA")
    return [im.crop((i * CELL, 0, i * CELL + CELL, CELL)) for i in range(n)]


def labels(frame):
    a = np.asarray(frame)
    out = np.zeros(a.shape[:2], dtype=np.uint8)
    op = a[..., 3] > 0
    for i, k in enumerate(LIMBS, 1):
        c = LIMB_COL[k]
        out[op & (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2])] = i
    out[op & (a[..., 0] == 0) & (a[..., 1] == 0) & (a[..., 2] == 0)] = LINE
    out[op & (a[..., 0] == 92) & (a[..., 1] == 44) & (a[..., 2] == 79)] = LINE
    out[op & (out == 0)] = OTHER
    mint = op & (a[..., 0] == MINT[0]) & (a[..., 1] == MINT[1]) & (a[..., 2] == MINT[2])
    # outline pixels that touch no limb belong to the template's effect sprites (spark trails): drop them
    limbs = (out >= 1) & (out <= 6)
    near = limbs.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(limbs, dy, 0), dx, 1)
    out[(out == LINE) & ~near] = 0
    return out, mint


# ================================================================================================ limb geometry
def limb_coords(mask, prox):
    """Map every pixel of a limb to (u, v): u 0..1 from the proximal joint to the free end, v -1..1 from shade side to lit side."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return {}
    pts = np.stack([xs, ys], 1).astype(float)
    c = pts.mean(0)
    if len(xs) < 3:
        return {(int(x), int(y)): (0.5, 0.0) for x, y in zip(xs, ys)}
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    d = vt[0]
    if (np.array(prox) - c) @ d > 0:
        d = -d
    t = (pts - c) @ d
    tmin, tmax = t.min(), t.max()
    u = (t - tmin) / max(tmax - tmin, 1e-6)
    n = np.array([-d[1], d[0]])
    if n @ LIGHT < 0:
        n = -n
    v = (pts - c) @ n
    hw = max(abs(v).max(), 0.5)
    return {(int(x), int(y)): (float(uu), float(vv / hw)) for x, y, uu, vv in zip(xs, ys, u, v)}


def tone_of(v, lit=0.45, shade=-0.4):
    return 0 if v > lit else (2 if v < shade else 1)


def ends(mask):
    ys, xs = np.nonzero(mask)
    return (xs.mean(), ys.mean()) if len(xs) else (0, 0)


# ================================================================================================ character spec
BODY = {"hero": "standard", "aldric": "heavy", "cassia": "tall", "bram": "stocky", "brynn": "slim", "magnus": "lanky"}


def spec_from_roster(entry):
    key, label, P, base = entry
    s = dict(key=key, label=label, P=P, body=BODY.get(key, "standard"))
    s.update(base)
    s.setdefault("weapon", "sword")
    s.setdefault("hair_style", "short" if key == "aldric" else "spiky")
    s.setdefault("temper", "calm")
    return s


def shifted_palette(P):
    """Battle palette with every ramp's darker tones pulled toward plum (the references' shadows lean purple)."""
    pal = fb.battle_palette(dict(P))
    out = {}
    for slot, ramp in pal.items():
        n = len(ramp)
        r2 = []
        for i, col in enumerate(ramp):
            t = 0.34 * (i / max(n - 1, 1)) ** 1.15 if slot not in ("L", "E") else 0.0
            r2.append(tuple(int(round(col[k] * (1 - t) + SHADE_TINT[k] * t)) for k in range(3)))
        out[slot] = r2
    return out


def colour(slot, tone, pal):
    if slot == "O":
        return PLUM
    if slot == "OC":
        return PLUM_COOL
    if slot == "W":
        return b3.EFFECT[tone]
    if slot == "R":
        return tone
    if slot == "Z":
        return SHADOW
    if slot not in REDUCE:
        r = pal[slot]
        return tuple(r[max(0, min(tone, len(r) - 1))])
    m = REDUCE[slot].get(tone, REDUCE[slot][max(REDUCE[slot])])
    if m == "OW":
        return PLUM
    if m == "OC":
        return PLUM_COOL
    return tuple(pal[slot][m])


# ================================================================================================ head, with expressions
def paint_head(L, mask, px, spec, expr, marker=None):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    x0, y0 = xs.min(), ys.min()
    w, h = xs.max() - x0 + 1, ys.max() - y0 + 1
    hair_style = spec["hair_style"]
    bald = hair_style == "bald"
    if marker is None or marker[0] < 0:
        marker = (x0 + int(round(0.5 * (w - 1))), y0 + int(round(0.6 * (h - 1))))
    mx, my = marker
    for (x, y) in zip(xs, ys):
        cxn = (x - x0) / max(w - 1, 1)
        ryn = (y - y0) / max(h - 1, 1)
        hair = (ryn <= 0.27) or (cxn <= 0.15 and ryn <= 0.9) or (ryn <= 0.4 and cxn <= 0.65) or (ryn <= 0.55 and cxn <= 0.3)
        if bald:
            hair = False
        if hair:
            tone = 0 if (ryn <= 0.14 and cxn <= 0.55) else (2 if (cxn <= 0.15 or ryn >= 0.45) else 1)
            if ryn > 0.2 and cxn >= 0.7:
                tone = 2
            px[(x, y)] = ("H", tone)
        else:
            tone = 1 if (cxn >= 0.95 or ryn >= 0.8 or (bald and ryn <= 0.12)) else 0
            if bald and ryn <= 0.3:
                tone = 0
            if ryn >= 0.92 and cxn <= 0.65:
                tone = 3
            px[(x, y)] = ("S", tone)

    def put(x, y, v):
        if 0 <= y < CELL and 0 <= x < CELL and mask[y, x]:
            px[(x, y)] = v
    # brow, eyes, mouth around the 2x2 eye window
    brow = ("H", 4) if not bald else ("S", 3)
    for dx in (0, 1):
        put(mx + dx, my - 1, brow)
    if expr in (None, "focus", "shout", "grit", "wide"):
        put(mx, my, ("L", 1)); put(mx + 1, my, ("L", 1))
        put(mx, my + 1, ("E", 0)); put(mx + 1, my + 1, ("E", 3))
        if expr == "wide":
            put(mx, my - 1, ("S", 0)); put(mx + 1, my - 1, ("S", 0))
    elif expr in ("blink", "closed"):
        put(mx, my, ("S", 1)); put(mx + 1, my, ("S", 1))
        put(mx, my + 1, ("L", 1)); put(mx + 1, my + 1, ("L", 1))
    elif expr in ("pain", "wince"):
        put(mx, my, ("L", 1)); put(mx + 1, my, ("L", 1))
        put(mx, my + 1, ("L", 1)); put(mx + 1, my + 1, ("S", 3))
        put(mx - 1, my - 1, ("L", 1))
    md = max(2, int(round(0.33 * h)))
    mouth = [(mx + 1, my + md)]
    if expr in ("shout", "pain"):
        mouth = [(mx, my + md), (mx + 1, my + md), (mx + 1, my + md + 1)]
    elif expr == "grit":
        mouth = [(mx, my + md), (mx + 1, my + md)]
    for (x, y) in mouth:
        put(x, y, ("L", 1) if expr in ("shout", "pain") else ("S", 3))
    put(xs.max() - 1, my + 1, ("S", 3))                       # nose: one shade pixel on the front edge
    return (x0, y0, xs.max(), ys.max(), mx, my)


# ================================================================================================ body parts
def paint_torso(mask, px, spec, prox):
    armor = spec.get("armor")
    cs = limb_coords(mask, prox)
    base = "M" if armor else "K"
    for (x, y), (u, v) in cs.items():
        px[(x, y)] = (base, tone_of(v, 0.35, -0.35))
        if u < 0.14:
            px[(x, y)] = ("T", 1 if v > 0 else 2)
        elif 0.72 <= u < 0.80:
            px[(x, y)] = ("T", 1)
        elif 0.80 <= u < 0.90:
            px[(x, y)] = ("T", 2)
        elif armor and (0.40 <= u < 0.47 or 0.58 <= u < 0.64):
            px[(x, y)] = ("M", 3)
        elif not armor and 0.35 <= u < 0.42 and v < 0.1:
            px[(x, y)] = ("K", 2)


def paint_arm(mask, px, spec, prox, near):
    armor = spec.get("armor")
    cs = limb_coords(mask, prox)
    for (x, y), (u, v) in cs.items():
        t = tone_of(v, 0.3, -0.3)
        if not near:
            t = max(t, 1) + (1 if t == 2 else 0)
        if u < 0.42:
            px[(x, y)] = ("M" if armor else "K", min(t, 2))
        elif u < 0.74:
            px[(x, y)] = ("M", min(t, 2))
        else:
            px[(x, y)] = ("S", {0: 0, 1: 1, 2: 3}[min(t, 2)])


def paint_leg(mask, px, spec, prox, near):
    cs = limb_coords(mask, prox)
    leather = spec.get("leather_legs")
    robe = spec.get("robe")
    tab = spec.get("tabard", not (robe or leather)) and near
    for (x, y), (u, v) in cs.items():
        t = tone_of(v, 0.3, -0.3)
        if not near:
            t = 2 if t >= 1 else 1
        if robe:
            px[(x, y)] = ("C", min(t, 2) if u < 0.8 else 3)
            if u >= 0.9:
                px[(x, y)] = ("T", 1)
            continue
        if u < 0.32:
            px[(x, y)] = ("C", 1 if t < 2 else 3) if tab else (("B" if leather else "K"), t)
        elif u < 0.70:
            px[(x, y)] = (("B" if leather else "M"), min(t, 2))
        else:
            px[(x, y)] = ("K", min(t, 2))
        if 0.66 <= u < 0.72 and not leather:
            px[(x, y)] = ("T", 1)


# ================================================================================================ overlays
def hair_overlays(head_box, spec, px_back, px_front, phase, speed):
    if head_box is None:
        return
    x0, y0, x1, y1, mx, my = head_box
    st = spec["hair_style"]
    fw = (x1 - x0 + 1) / 9.0
    if st == "spiky":
        # three leaning spikes, 3 px wide at the base, three tones (lit left edge, base, shade right edge)
        for c0, h in ((int(round(1 * fw)), 3), (int(round(3 * fw)), 5), (int(round(5 * fw)), 4)):
            for k in range(h):
                w = 3 if k < h - 2 else (2 if k == h - 2 else 1)
                lean = (k * 0.6) if c0 > 2 else 0
                for j in range(w):
                    x = x0 + c0 + j + int(lean)
                    tone = 0 if j == 0 else (2 if j == w - 1 and w > 1 else 1)
                    px_front[(x, y0 - 1 - k)] = ("H", tone)
        for k, (dx, dy, ln) in enumerate(((1, 2, 3), (1, 3, 3), (1, 4, 2))):
            for j in range(ln):
                px_back[(x0 - dx - j, y0 + dy)] = ("H", 2 if j else 1)
    elif st in ("short", "bald"):
        if st == "short":
            for cx in range(2, 8):
                px_front[(x0 + cx, y0 - 1)] = ("H", 1 if cx > 3 else 0)
            for k in range(2):
                px_back[(x0 - 1, y0 + 3 + k)] = ("H", 2)
    elif st == "long":
        for cx in range(2, 8):
            px_front[(x0 + cx, y0 - 1)] = ("H", 1 if cx > 3 else 0)
        sway = int(round(math.sin(phase) * 1.3))
        for k in range(14):
            w = 3 if k < 9 else 2
            for j in range(w):
                px_back[(x0 - 1 - j + (sway if k > 6 else 0), y0 + 3 + k)] = ("H", 0 if j == w - 1 else (2 if j == 0 else 1))
    elif st == "ponytail":
        for cx in range(2, 8):
            px_front[(x0 + cx, y0 - 1)] = ("H", 1 if cx > 3 else 0)
        sway = math.sin(phase)
        for k in range(12):
            px = x0 - 2 - int(k * (0.35 + 0.25 * speed)) - 0
            py = y0 + 1 + k + int(round(sway * (k / 6.0)))
            for j in range(2):
                px_back[(px - j, py)] = ("H", 1 if j == 0 else 2)
    elif st == "hat":
        for cx in range(-1, 11):
            px_front[(x0 + cx, y0 - 1)] = ("C", 1)
        for k, (a, b) in enumerate(((1, 8), (2, 7), (2, 6), (3, 6), (3, 5), (4, 5), (4, 4))):
            for cx in range(a, b + 1):
                px_front[(x0 + cx, y0 - 2 - k)] = ("C", 0 if cx < a + 2 else 1)
        for cx in range(-1, 11):
            px_front[(x0 + cx, y0)] = ("T", 1)


LIFT = {"shoot": 0.0, "windup": 0.0, "hurt": -0.5, "death_air": -0.9, "idle": 0.0, "walk": -0.05, "run": -0.25, "jump": 0.35, "fall": -0.9, "fall_loop": -0.9, "combo_1": -0.85, "combo_1_end": -0.45, "design": 0.0}


def cape_tail(neck, phase, speed, vy, spec, clip="idle"):
    """Cape/scarf from the neck: two ribbons. Length and lift follow the clip; the tips wave with the loop phase."""
    p = Part()
    if not spec.get("cape", True):
        return p
    lift = LIFT.get(clip, 0.0)
    for rib, (length, root_w, dy0, ph) in enumerate(((20 + int(6 * speed), 9.0, 0, 0.0), (14 + int(4 * speed), 6.0, 4, 1.7))):
        pts, widths = [], []
        for k in range(length + 1):
            t = k / max(length, 1)
            ang_y = 0.33 - 0.30 * speed + 0.25 * lift
            x = neck[0] - k * (0.92 + 0.08 * speed)
            y = (neck[1] + dy0 + k * ang_y * 0.6 + lift * 9 * t
                 + (2.8 - 0.8 * speed) * math.sin(phase + ph - k * 0.40) * t ** 1.1 + (1 - speed) * t * t * 4.0 * (1 - abs(lift)))
            pts.append((x, y))
            widths.append(max(1.2, root_w * (1 - t) ** 0.85 + 1.2))
        b3.tube(p, pts, widths, [(1.0, "C")])
    return p


import fe_weapons as fw                   # noqa: E402

STYLE_META = {}        # filled by fe_mannequin_styles: per style clip, per-frame weapon angle / visibility / projectile / bow state
WSCALE = {"standard": 1.0, "tall": 1.08, "heavy": 1.12, "slim": 0.95, "stocky": 0.9, "lanky": 1.05, "brute": 1.22, "giant": 1.5}
# carried (not swinging) directions: how each kind of weapon is really carried
CARRY = {"sword": {"idle": (0.5, -0.87), "walk": (0.35, -0.94), "run": (-0.6, -0.8)},
         "dagger": {"idle": (0.6, -0.8), "walk": (0.5, -0.87), "run": (-0.2, -0.98)},
         "greatsword": {"idle": (0.5, -0.87), "walk": (0.45, -0.89), "run": (-0.3, -0.95)},
         "axe": {"idle": (-0.35, -0.94), "walk": (-0.4, -0.92), "run": (-0.6, -0.8)},
         "hammer": {"idle": (-0.3, -0.95), "walk": (-0.35, -0.94), "run": (-0.55, -0.83)},
         "mace": {"idle": (-0.3, -0.95), "walk": (-0.35, -0.94), "run": (-0.5, -0.87)},
         "spear": {"idle": (0.3, -0.95), "walk": (0.3, -0.95), "run": (0.5, -0.87)},
         "staff": {"idle": (0.1, -1.0), "walk": (0.1, -1.0), "run": (0.25, -0.97)},
         "bow": {"idle": (1.0, 0.0), "walk": (1.0, 0.0), "run": (1.0, 0.0)}}


def carry_dir(kind, clip):
    t = CARRY[kind]
    if clip in t:
        return t[clip]
    if clip in ("jump", "fall", "fall_loop"):
        return {"jump": (0.5, -0.85), "fall": (-0.3, -0.95), "fall_loop": (-0.3, -0.95)}[clip] if kind != "bow" else (1.0, 0.0)
    return t["idle"]


# real-world scaling: bigger, heavier units cycle more slowly (a longer pendulum swings slower)
TEMPO = {"standard": 1.0, "tall": 1.06, "heavy": 1.14, "slim": 0.93, "stocky": 1.0, "lanky": 1.08, "brute": 1.22, "giant": 1.4}


def tempo(spec):
    return TEMPO.get(str(spec.get("base", spec.get("body", "standard"))).split("__")[0], 1.0)


def weapon_part(spec, hand, direction, length, kind_pose="rest"):
    ang = math.degrees(math.atan2(direction[1], direction[0]))
    sc = spec.get("wscale", WSCALE.get(str(spec.get("body", "standard")).split("__")[0], 1.0))
    bl, an = fw.place(spec["weapon"], hand, ang, sc)
    bl.anchors = an
    return bl, an["tip"]


# ================================================================================================ one frame
def paint_frame(L, mint, marker, spec, pal, ctx):
    """L: label array. ctx: clip, idx, n, vel=(vx, vy), phase, expr. Returns (px dict slot/tone, overlay-coordinate set)."""
    px = {}
    back, front = {}, {}
    expr = ctx.get("expr")
    masks = {k: (L == i) for i, k in enumerate(LIMBS, 1)}
    torso_c = ends(masks["torso"])
    ty, tx = np.nonzero(masks["torso"])
    top_c = (tx[ty <= ty.min() + 2].mean(), ty.min()) if len(tx) else torso_c
    bot_c = (tx[ty >= ty.max() - 2].mean(), ty.max()) if len(tx) else torso_c
    head_box = paint_head(L, masks["head"], px, spec, expr, marker)
    paint_torso(masks["torso"], px, spec, top_c)
    paint_arm(masks["arm_n"], px, spec, top_c, True)
    paint_arm(masks["arm_f"], px, spec, top_c, False)
    paint_leg(masks["leg_n"], px, spec, bot_c, True)
    paint_leg(masks["leg_f"], px, spec, bot_c, False)

    # outline: template outline recoloured to the plum of the limb it borders (front-most limb wins)
    prio = [HEAD, ARM_N, LEG_N, TORSO, ARM_F, LEG_F]
    ys, xs = np.nonzero(L == LINE)
    for y, x in zip(ys, xs):
        if (x, y) in px:
            continue
        best = None
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                v = L[y + dy, x + dx]
                if v in prio and (best is None or prio.index(v) < prio.index(best)):
                    best = v
        slot = px.get((x, y), None)
        nb_slot = None
        if best is not None:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if L[y + dy, x + dx] == best and (x + dx, y + dy) in px:
                        nb_slot = px[(x + dx, y + dy)][0]
        px[(x, y)] = ("OC", 0) if nb_slot == "M" else ("O", 0)

    # overlays that sit outside the mannequin
    phase = ctx["phase"]
    vx, vy = ctx["vel"]
    speed = min(1.0, math.hypot(vx, vy) / 3.0)
    hair_overlays(head_box, spec, back, front, phase, speed)
    neck = (top_c[0] - 2, top_c[1] + 1)
    cap = cape_tail(neck, phase, speed, vy, spec, ctx["clip"])
    cape_px = dict(cap.px)
    if spec.get("robe"):
        lys, lxs = np.nonzero(masks["leg_n"] | masks["leg_f"])
        if len(lys):
            hem = lys.max()
            top = lys.min()
            for y in range(top, hem + 1):
                row = lxs[lys == y]
                if len(row) == 0:
                    continue
                flare = (y - top) // 5
                a, b = row.min() - 1 - flare, row.max() + 1 + flare
                if b - a > 14:
                    a = b - 14
                for x in range(a, b + 1):
                    t = 0 if x < a + 2 else (2 if x > b - 3 else 1)
                    back[(x, y)] = ("C", t)
            for x in range(min(lxs) - 3, max(lxs) + 3):
                back[(x, hem)] = ("T", 1)

    # weapon from the hand (distal end of the near arm), guided by the template's mint blade streak
    hand = None
    fore = (1.0, 0.0)
    ay_, ax_ = np.nonzero(masks["arm_n"])
    if len(ax_):
        pts = np.stack([ax_, ay_], 1).astype(float)
        c = pts.mean(0)
        _, _, vt = np.linalg.svd(pts - c, full_matrices=False) if len(ax_) > 2 else (None, None, np.array([[1.0, 0.0], [0.0, 1.0]]))
        d = vt[0]
        t = (pts - np.array(top_c)) @ d
        if np.mean(t) < 0:
            d = -d
            t = -t
        hand = tuple(pts[t.argmax()] + d * 0.5)
        fore = (float(d[0]), float(d[1]))
    weapon = Part()
    farhand = Part()
    offweapon = Part()
    shield_px = {}
    eff = {}
    cl, idx = ctx["clip"], ctx["idx"]
    meta = STYLE_META.get(cl)
    kind = spec.get("weapon")
    if kind == "bow" and cl in ("combo_1", "combo_1_end", "windup"):
        spec = {**spec, "weapon": "dagger"}              # the template's swing is a melee swing
        kind = "dagger"
    bowclip = kind == "bow" and (cl == "shoot" or bool(meta and meta.get("bow")))
    visible = bool(kind) and spec.get("weapon_visible", True) and not bowclip
    if meta and meta.get("weapon_visible") and not meta["weapon_visible"][idx]:
        visible = False

    def meta_angle(key, default_dir):
        lst = meta.get(key) if meta else None
        if lst and lst[idx] is not None:
            return lst[idx]
        return default_dir

    if hand is not None and visible:
        my_, mx_ = np.nonzero(mint)
        in_hand = False
        if len(mx_) >= 3:
            mp = np.stack([mx_, my_], 1).astype(float)
            dh = np.linalg.norm(mp - np.array(hand), axis=1)
            in_hand = dh.min() <= 5.5
        if meta:
            fa = math.degrees(math.atan2(fore[1], fore[0])) + (meta["weapon_offset"][idx] if meta.get("weapon_offset") else 0)
            ang = meta_angle("weapon_angle", fa)
            weapon, tip = weapon_part(spec, hand, (math.cos(math.radians(ang)), math.sin(math.radians(ang))), 15, "rest")
        elif in_hand:
            # the template's streak only says where the blade points; the weapon itself is ours
            far = mp[dh.argmax()]
            direction = far - np.array(hand)
            weapon, tip = weapon_part(spec, hand, direction, float(np.linalg.norm(direction)) + 2, "strike")
        else:
            # held in every frame: along the forearm for swings, otherwise carried the way that weapon is really carried
            if cl in ("combo_1", "combo_1_end", "windup", "hurt", "death_air"):
                carry = (fore[0], fore[1] - 0.15)
            else:
                carry = carry_dir(spec["weapon"], cl)
            weapon, tip = weapon_part(spec, hand, carry, 15, "rest")
        steel = {k: v for k, v in weapon.px.items() if v[0] == "M"}
        weapon.outline()
        weapon.px.update(steel)
        an = getattr(weapon, "anchors", None)
        if an and (an["two_handed"] or spec.get("two_hand")) and len(an["grips"]) > 1:
            # the far hand reaches the weapon's second grip: shoulder -> elbow -> hand
            g2 = an["grips"][1]
            S = (top_c[0] + 1.5, top_c[1] + 2.5)
            mid = ((S[0] + g2[0]) / 2.0, (S[1] + g2[1]) / 2.0 + 2.2)
            b3.tube(farhand, [S, mid, g2], [4.0, 3.6, 3.2], [(0.45, "M" if spec.get("armor") else "K"), (0.78, "M"), (1.0, "S")])
            farhand.outline()
    if spec.get("shield") and len(tx):
        sc = spec.get("wscale", WSCALE.get(str(spec.get("body", "standard")).split("__")[0], 1.0))
        shp, _ = fw.place("shield", (tx.max() + 2, ty.min() + 0.5 * (ty.max() - ty.min())), 0, sc)
        shield_px.update({k: v for k, v in shp.px.items()})
    # a thrown weapon in flight: placed relative to the hand
    if meta and meta.get("projectile") and meta["projectile"][idx] and hand is not None and kind:
        pdx, pdy, pang = meta["projectile"][idx]
        wp, _ = weapon_part(spec, (hand[0] + pdx, hand[1] + pdy), (math.cos(math.radians(pang)), math.sin(math.radians(pang))), 15, "rest")
        stl = {k: v for k, v in wp.px.items() if v[0] == "M"}
        wp.outline()
        wp.px.update(stl)
        weapon.px.update(wp.px)
    # an off-hand weapon sits in the far hand and follows the far forearm (or an explicit angle)
    if spec.get("offhand") and (not meta or not meta.get("offhand_visible") or meta["offhand_visible"][idx]):
        fys, fxs = np.nonzero(masks["arm_f"])
        if len(fxs) and len(tx):
            dd = np.hypot(fxs - top_c[0], fys - top_c[1])
            fh = (float(fxs[dd.argmax()]), float(fys[dd.argmax()]))
            fdir = math.degrees(math.atan2(fh[1] - top_c[1], fh[0] - top_c[0]))
            oang = meta_angle("offhand_angle", fdir)
            ospec = {**spec, "weapon": spec["offhand"]}
            offweapon, _ = weapon_part(ospec, fh, (math.cos(math.radians(oang)), math.sin(math.radians(oang))), 15, "rest")
            stl = {k: v for k, v in offweapon.px.items() if v[0] == "M"}
            offweapon.outline()
            offweapon.px.update(stl)

    # effects: template white crescent, repainted with a white core and cream rim; faded by the template's own decay
    wy, wx = np.nonzero(L == OTHER)
    if len(wx):
        from scipy import ndimage
        m = np.zeros(L.shape, bool)
        m[wy, wx] = True
        m &= ~mint
        dist = ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
        total = m.sum()
        fade = total < 150
        for y, x in zip(*np.nonzero(m)):
            d = dist[y, x]
            tone = 1 if d <= 1.0 else 0
            if fade:
                tone = min(2, tone + 1)
            eff[(x, y)] = ("W", tone)

    # compose
    out = {}
    ovl = set()
    for src in (cape_px,):
        for k, v in src.items():
            out[k] = v
            ovl.add(k)
    for k, v in back.items():
        out[k] = v
        ovl.add(k)
    for k in list(out):
        pass
    for k, v in px.items():
        out[k] = v
        ovl.discard(k)
    for k, v in front.items():
        if k not in px or px[k][0] == "H":
            out[k] = v
            ovl.add(k)
    for k, v in shield_px.items():
        yy, xx = k[1], k[0]
        if 0 <= yy < CELL and 0 <= xx < CELL and not (masks["arm_n"][yy, xx] or masks["head"][yy, xx]):
            out[k] = v
            ovl.add(k)
    for k, v in offweapon.px.items():
        out[k] = v
        ovl.add(k)
    for k, v in farhand.px.items():
        out[k] = v
        ovl.add(k)
    for k, v in weapon.px.items():
        out[k] = v
        ovl.add(k)
    for k, v in eff.items():
        if k not in out:
            out[k] = v
    # outline for overlay pixels that border empty space (steel keeps its own tones)
    for (x, y) in list(ovl):
        slot, tone = out[(x, y)]
        if slot in ("M", "W"):
            continue
        if any((x + dx, y + dy) not in out for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            out[(x, y)] = ("OC", 0) if slot == "M" else ("O", 0)
    ctx["_head_box"], ctx["_hand"], ctx["_fore"], ctx["_masks"] = head_box, hand, fore, masks
    # tiny flat ground shadow under the feet
    ly, lx = np.nonzero(masks["leg_n"] | masks["leg_f"])
    if len(ly) and ctx.get("shadow", True):
        gy = int(ly.max()) + 1
        fxs = lx[ly >= ly.max() - 1]
        cxm = int(round(fxs.mean())) + 1
        wid = (lx.max() - lx.min() + 1)
        rx = max(8, int(0.55 * wid) + 4)
        sh = {}
        for y in range(gy - 1, gy + 2):
            for x in range(cxm - rx, cxm + rx + 1):
                if ((x - cxm) / rx) ** 2 + ((y - gy) / 1.6) ** 2 <= 1.0 and (x, y) not in out:
                    sh[(x, y)] = ("Z", 0)
        out = {**sh, **out}
    return out


def to_image(px, pal):
    im = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    pl = im.load()
    for (x, y), (slot, tone) in px.items():
        if 0 <= x < CELL and 0 <= y < CELL:
            pl[x, y] = tuple(colour(slot, tone, pal)) + (255,)
    return im


# ================================================================================================ clips
def torso_centres(labs):
    cs = []
    for L, _ in labs:
        ys, xs = np.nonzero(L == TORSO)
        cs.append((xs.mean(), ys.mean()) if len(xs) else (np.nan, np.nan))
    return cs


def clip_arrays(variant, clip, n):
    import fe_mannequin_variants as mv
    path = mv.VAR_DIR / variant / f"{clip}.npz"
    if not path.exists():
        mv.build_variant(variant, [clip])
    L, mint, marker = mv.load(variant, clip)
    return [(L[i], mint[i], tuple(int(v) for v in marker[i])) for i in range(len(L))]


def paint_clip(spec, clip, n, exprs=None, variant=None):
    variant = variant or spec.get("body", "standard")
    pal = shifted_palette(spec["P"])
    arrs = clip_arrays(variant, clip, n)
    cs = torso_centres([(a[0], None) for a in arrs])
    frames = []
    for i, (L, mint, marker) in enumerate(arrs):
        prev = cs[i - 1] if (i > 0 or clip in LOOPS) else cs[min(1, n - 1)]
        cur = cs[i]
        vx, vy = cur[0] - prev[0], cur[1] - prev[1]
        if i == 0 and clip not in LOOPS:
            vx, vy = -vx, -vy
        phase = (2 * math.pi * i / n) if clip in LOOPS else i * 0.9
        ctx = dict(clip=clip, idx=i, n=n, vel=(vx, vy), phase=phase, expr=(exprs[i] if exprs else None))
        px = paint_frame(L, mint, marker, spec, pal, ctx)
        frames.append(to_image(px, pal))
    return frames


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    out.mkdir(parents=True, exist_ok=True)
    spec = spec_from_roster(("hero", "Hero", fb.HERO_PARAMS, {}))
    for clip, n in CLIP_LIST:
        fr = paint_clip(spec, clip, n)
        sheet = Image.new("RGBA", (CELL * n, CELL), (62, 54, 80, 255))
        for i, f in enumerate(fr):
            sheet.alpha_composite(f, (i * CELL, 0))
        save_png(sheet.convert("RGB"), out / f"hero_{clip}.png")
    print("done")
