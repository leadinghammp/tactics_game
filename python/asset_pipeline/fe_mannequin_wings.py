#!/usr/bin/env python3
"""fe_mannequin_wings.py - winged, flying mannequins built from the template.

For every clip of a body variant: lift the whole figure (hover), tuck or trail the legs, lean the torso into the motion,
then add two feathered wings anchored at the upper back of the torso.

A wing is built from anatomy, not a fan blob: shoulder -> elbow -> wrist (two bone segments with a bend), a row of short
covert feathers along the leading edge, secondary feathers hanging from the forearm, and primary feathers fanning from the
wrist with clear gaps between their tips. Every feather is its own label id (near wing 20+, far wing 40+) so the painter can
shade feather groups and draw a dark edge wherever one feather lies over another. Wing opening and flap come from a per-clip
cycle: wings rise in a V when hovering and sweep up and down in flight.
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
import fe_mannequin as mq                      # noqa: E402
import fe_mannequin_variants as mv             # noqa: E402
import fe_mannequin_gear as gear               # noqa: E402

NEAR0, FAR0 = 20, 40               # label id ranges: id = base + feather index
N_PRI, N_SEC, N_COV = 6, 4, 4      # feather groups; index order = draw order (later = on top)
IDX_PRI = list(range(0, N_PRI))
IDX_SEC = list(range(N_PRI, N_PRI + N_SEC))
IDX_COV = list(range(N_PRI + N_SEC, N_PRI + N_SEC + N_COV))
IDX_ARM = N_PRI + N_SEC + N_COV
GROUND_Y = 80
CLIPS = [("idle", 10), ("walk", 10), ("run", 10), ("jump", 6), ("fall", 4), ("fall_loop", 3), ("combo_1", 3), ("combo_1_end", 4),
         ("windup", 2), ("hurt", 3), ("death_air", 2), ("shoot", 5)]


def capsule(shape, p0, p1, r0, r1):
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    d = p1 - p0
    L2 = float(d @ d) or 1e-6
    t = np.clip(((xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]) / L2, 0, 1)
    cx, cy = p0[0] + t * d[0], p0[1] + t * d[1]
    r = r0 + (r1 - r0) * t
    return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r


def vec(deg):
    a = math.radians(deg)
    return np.array([math.cos(a), math.sin(a)])


def rotv(v, deg):
    a = math.radians(deg)
    return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])


def down_side(v, deg):
    """Rotate v by +-deg, whichever points more downward (the trailing side of a raised wing)."""
    a, b = rotv(v, deg), rotv(v, -deg)
    return a if a[1] >= b[1] else b


def wing_ids(shape, root, phi1, phi2, phi3, kappa, scale, base):
    """Feather-id array for one articulated wing.
    phi1 = upper arm angle, phi2 = forearm angle, phi3 = hand-wing angle (0 = straight back, + = up), all absolute, so the
    elbow and wrist bend independently. kappa curves every flight feather's tip (positive = tips curve upward)."""
    ids = np.zeros(shape, np.uint8)
    S = np.asarray(root, float)
    l1, l2 = 9.5 * scale, 10.0 * scale
    E = S + vec(180 + phi1) * l1
    d2 = vec(180 + phi2)
    Wr = E + d2 * l2
    d3 = vec(180 + phi3)
    centre = down_side(d3, 38)
    for k in range(N_PRI):                                  # primaries: two-segment feathers, tips flexed by kappa
        s_ = k / (N_PRI - 1)
        fd = rotv(centre, (s_ - 0.5) * 84)
        ln = (17.5 - 3.0 * abs(s_ - 0.3) * 2) * scale
        p0 = Wr - d3 * 1.0
        p1 = p0 + fd * ln * 0.58
        p2 = p1 + rotv(fd, kappa * (0.6 + 0.8 * s_)) * ln * 0.42
        m = capsule(shape, p0, p1, 1.6, 1.15) | capsule(shape, p1, p2, 1.15, 0.7)
        ids[m] = base + IDX_PRI[k]
    for k in range(N_SEC):                                  # secondaries hang from the forearm and flex a little
        t = 0.2 + 0.7 * k / (N_SEC - 1)
        A = E + (Wr - E) * t
        fd = down_side(d2, 72 - 6 * k)
        p1 = A + fd * (7.0 - 0.8 * k) * scale
        p2 = p1 + rotv(fd, kappa * 0.7) * (5.5 - 0.6 * k) * scale
        m = capsule(shape, A, p1, 1.7, 1.2) | capsule(shape, p1, p2, 1.2, 0.8)
        ids[m] = base + IDX_SEC[k]
    d1 = vec(180 + phi1)
    pts = [S + (E - S) * 0.35, S + (E - S) * 0.9, E + (Wr - E) * 0.4, E + (Wr - E) * 0.85]
    for k, A in enumerate(pts):                             # coverts
        fd = down_side(d1 if k < 2 else d2, 82)
        m = capsule(shape, A, A + fd * 5.5 * scale, 1.8, 1.2)
        ids[m] = base + IDX_COV[k]
    m = capsule(shape, S, E, 2.1, 1.8) | capsule(shape, E, Wr, 1.8, 1.3)
    ids[m] = base + IDX_ARM                                 # the arm bones on top
    return ids


# Flight logic. The wings do the work, the legs only hang.
#   * the body rises on each wing downstroke and sinks on the upstroke (hover = base - A * sin(flap phase))
#   * the legs hang under the hips and trail back with drag (more at speed), lagging the body bob by about a tenth of a cycle
#   * the arms hang relaxed (swept back at speed) instead of pumping like a run cycle
#   * locomotion clips are built from the idle pose, so no stride or run cycle leaks into the legs
# src: "idle" = base the whole clip on the idle frame; "self" = keep the clip's own torso/arms (combat poses)
CFG = {
    "idle":        dict(src="idle", hover=(9, 1.6), f=1.0, lean=0, trail=3, lag=2.0, arm=0, wing=(55, 14, 6, 28, 10, 18, 14)),
    "walk":        dict(src="idle", hover=(11, 2.0), f=2.0, lean=6, trail=10, lag=3.0, arm=8, wing=(40, 40, 8, 45, 12, 30, 22)),
    "run":         dict(src="idle", hover=(13, 1.5), f=3.0, lean=14, trail=22, lag=3.0, arm=22, wing=(30, 50, 6, 55, 10, 35, 26)),
    "jump":        dict(src="idle", hover=(6, 0), f=1.0, lean=4, trail=2, lag=2.0, arm=-6, wing=(40, 46, 8, 40, 12, 25, 20), rise=3),
    "fall":        dict(src="idle", hover=(14, 0), f=0.0, lean=-4, trail=-10, lag=0.0, arm=-26, wing=(78, 0, 14, 0, 20, 0, 18), rise=-1),
    "fall_loop":   dict(src="idle", hover=(7, 0), f=1.0, lean=-3, trail=-8, lag=2.0, arm=-20, wing=(72, 10, 10, 10, 14, 10, 12)),
    "combo_1":     dict(src="self", hover=(8, 0), f=0.0, lean=0, trail=16, lag=0.0, wing=(24, 0, 20, 0, 18, 0, 8)),
    "combo_1_end": dict(src="self", hover=(8, 0), f=1.0, lean=0, trail=14, lag=2.0, wing=(40, 22, 10, 25, 14, 18, 14)),
    "windup":      dict(src="self", hover=(9, 0), f=0.0, lean=0, trail=8, lag=0.0, wing=(66, 0, 8, 0, 12, 0, 12)),
    "hurt":        dict(src="self", hover=(8, 0), f=0.0, lean=0, trail=14, lag=0.0, wing=(84, 0, 4, 0, 6, 0, 24), rise=1),
    "death_air":   dict(src="self", hover=(10, 0), f=0.0, lean=0, trail=10, lag=0.0, wing=(-40, 0, 42, 0, 30, 0, -10), rise=-3),
    "shoot":       dict(src="self", hover=(9, 1.0), f=1.0, lean=0, trail=6, lag=1.0, wing=(50, 6, 8, 10, 12, 8, 10)),
}


def winged_dir(base):
    return mv.VAR_DIR / f"{base}__winged"


def preview_colour(v):
    pal = [(250, 220, 110), (255, 245, 170), (235, 190, 80), (250, 232, 140)]
    return pal[(v % 4)]


def build_winged(base="standard"):
    out = winged_dir(base)
    out.mkdir(parents=True, exist_ok=True)
    for clip, n in CLIPS:
        if not (mv.VAR_DIR / base / f"{clip}.npz").exists():
            continue
        L0, m0, k0 = mv.load(base, clip)
        cfg = CFG[clip]
        Li, mi, ki = mv.load(base, "idle")
        Ls, Ms, Ks = [], [], []
        nfr = len(L0)
        for i in range(nfr):
            ph = 2 * math.pi * cfg["f"] * i / nfr if cfg["f"] else 0.0
            src_L, src_m, src_k = (Li[0], mi[0], tuple(int(v) for v in ki[0])) if cfg["src"] == "idle" else (L0[i], m0[i], tuple(int(v) for v in k0[i]))
            base_h, amp = cfg["hover"]
            hover = base_h + cfg.get("rise", 0) * i - amp * math.sin(ph)      # up on the downstroke
            trail = cfg["trail"] + cfg["lag"] * math.sin(ph - 1.1)            # legs lag the body
            lean = cfg["lean"]
            var = dict(torso=(1, 1, lean), shift=(0, -int(round(hover))), plant=False)
            var["leg_n"] = (1, 1, mv.rel_rot(src_L, mv.LEG_N, 90 + trail + 2))
            var["leg_f"] = (1, 1, mv.rel_rot(src_L, mv.LEG_F, 90 + trail - 3))
            if cfg["src"] == "idle":
                var["arm_n"] = (1, 1, mv.rel_rot(src_L, mv.ARM_N, 90 + cfg["arm"] * 1.1 + trail * 0.3, lean))
                var["arm_f"] = (1, 1, mv.rel_rot(src_L, mv.ARM_F, 90 + cfg["arm"] * 0.9 + trail * 0.3, lean))
            L2, m2, k2 = mv.transform_frame(src_L, src_m, src_k, var)
            ty, tx = np.nonzero(L2 == mv.TORSO)
            root = (tx[ty <= ty.min() + 2].min() + 1.0, ty.min() + 3.0)
            pc, pa, fold0, foldA, hand0, handA, kap = cfg["wing"]
            phi1 = pc + pa * math.sin(ph)
            u = 0.5 * (1 + math.cos(ph - 0.4)) if cfg["f"] else 0.0      # 1 at the top of the upstroke: the wing folds
            u2 = 0.5 * (1 + math.cos(ph - 0.9)) if cfg["f"] else 0.0     # the hand wing lags the arm
            phi2 = phi1 + fold0 - foldA * u
            phi3 = phi2 + hand0 - handA * u2
            kappa = -kap * math.cos(ph) if cfg["f"] else kap * 0.5       # tips lag the stroke: curve up on the downstroke
            sc = 1.0 + 0.12 * ((tx.max() - tx.min()) / 9.0 - 1.0)
            # the far wing is a second wing: higher, a little later in the stroke, a little smaller
            phf = ph - 0.25
            uf = 0.5 * (1 + math.cos(phf - 0.4)) if cfg["f"] else 0.0
            uf2 = 0.5 * (1 + math.cos(phf - 0.9)) if cfg["f"] else 0.0
            f1 = pc + pa * math.sin(phf) + 26
            f2 = f1 + fold0 - foldA * uf
            f3 = f2 + hand0 - handA * uf2
            far = wing_ids(L2.shape, (root[0] + 1.5, root[1] - 1.5), f1, f2, f3, -kap * math.cos(phf) if cfg["f"] else kap * 0.5, 0.88 * sc, FAR0)
            near = wing_ids(L2.shape, root, phi1, phi2, phi3, kappa, sc, NEAR0)
            near_m, far_m = near > 0, (far > 0) & ~(near > 0)
            union = near_m | far_m
            ring = mv.dilate4(union) & ~union
            free = (L2 == 0)
            L2[ring & free] = mv.LINE
            L2[far_m & free] = far[far_m & free]
            L2[near_m & free] = near[near_m & free]
            L2 = gear.clean_labels(L2)
            Ls.append(mv.clean_isolated(L2)); Ms.append(m2); Ks.append(k2 if k2 is not None else (-1, -1))
        np.savez_compressed(out / f"{clip}.npz", L=np.stack(Ls), mint=np.stack(Ms), marker=np.array(Ks))
        sheet = Image.new("RGB", (128 * len(Ls), 128), (255, 0, 255))
        px = sheet.load()
        for i, L2 in enumerate(Ls):
            for (y, x) in zip(*np.nonzero(L2)):
                v = int(L2[y, x])
                px[i * 128 + x, y] = preview_colour(v) if v >= NEAR0 else mv.COLOUR.get(v, (255, 255, 255))
        save_png(sheet, out / f"{clip}.png")
    return out


# ------------------------------------------------------------------------------------------------ painting
def feather_tone(idx, u, v, far):
    """Light covert edge, mid secondaries, primaries darkening toward the tips; far wing one step darker."""
    if idx == IDX_ARM:
        t = 2 if v < 0 else 1
    elif idx in IDX_COV:
        t = 0
    elif idx in IDX_SEC:
        t = (0 if u < 0.45 else 1) + (idx % 2)
    else:
        t = (1 if u < 0.6 else 2) - (1 if idx % 2 == 0 and u < 0.6 else 0)
    return min(3, t + (1 if far else 0))


def wing_hook(px, L, ctx, spec):
    if not spec.get("wings"):
        return px
    slot = spec.get("wing_slot", "H")
    tone_map = {0: 0, 1: 1, 2: 2, 3: 4} if slot == "H" else {0: 0, 1: 1, 2: 2, 3: 3}
    ty, tx = np.nonzero(L == mv.TORSO)
    root = (tx[ty <= ty.min() + 2].min() + 1.0, ty.min() + 3.0)
    for base, far in ((FAR0, True), (NEAR0, False)):
        wm = (L >= base) & (L < base + 20)
        if not wm.any():
            continue
        cs = mq.limb_coords(wm, root)
        H, Wd = L.shape
        for (x, y), (u, v) in cs.items():
            if (x, y) in px:
                continue
            idx = int(L[y, x]) - base
            tone = feather_tone(idx, u, v, far)
            # a dark edge where this feather lies under one drawn on top of it
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < Wd and 0 <= ny < H and base <= L[ny, nx] < base + 20 and int(L[ny, nx]) - base > idx:
                    tone = min(3, tone + 1)
                    break
            px[(x, y)] = (slot, tone_map[tone])
    # ground shadow that shrinks with altitude
    ly, lx = np.nonzero((L == mv.LEG_N) | (L == mv.LEG_F))
    if len(ly) and len(tx):
        alt = GROUND_Y - int(ly.max())
        cx = int(round(tx.mean())) + 1
        rx_ = max(4, 10 - alt // 3)
        for y in range(GROUND_Y - 1, GROUND_Y + 2):
            for x in range(cx - rx_, cx + rx_ + 1):
                if ((x - cx) / rx_) ** 2 + ((y - GROUND_Y) / 1.5) ** 2 <= 1.0 and (x, y) not in px:
                    px[(x, y)] = ("Z", 0)
    return px


if wing_hook not in gear.HOOKS:
    gear.HOOKS.append(wing_hook)
