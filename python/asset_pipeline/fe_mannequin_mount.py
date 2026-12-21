#!/usr/bin/env python3
"""fe_mannequin_mount.py - a horse mannequin and mounted riders, built on the same template principles.

The horse is a set of colour-coded limb masks like the human template: barrel, neck, head, ears, mane, tail, saddle blanket
and four two-bone legs (upper + lower, solved with a small two-bone IK so knees and hocks bend the right way). Gait cycles
drive the feet: stand (breathing), walk (4-beat), gallop (2+2 beat with suspension), rear, hurt, collapse.

The rider is the template's own torso, head and arms for the same clip (so the sword swing, lunge, hit and so on still
come from the template poses), with the legs seated and the whole figure placed on the saddle, following the horse's bob.
Result per clip: label arrays (.npz) with a colour-coded preview .png. The clip names match the human clips, so every
painter and output script works unchanged on '<body>__mounted'.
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
import fe_mannequin_wings as mw                # noqa: E402  (capsule helper)

capsule = mw.capsule
GY = 79                     # hoof row, same as the template's feet
HX = 62                     # horse centre x
# label ids
H_BODY, H_NECK, H_HEAD, H_EAR, H_MANE, H_TAIL, H_SADDLE = 60, 61, 62, 63, 64, 65, 66
H_NF1, H_NF2, H_NB1, H_NB2, H_FF1, H_FF2, H_FB1, H_FB2 = 67, 68, 69, 70, 71, 72, 73, 74
HORSE_IDS = range(60, 75)
PREVIEW = {H_BODY: (170, 110, 60), H_NECK: (190, 130, 70), H_HEAD: (200, 150, 90), H_EAR: (150, 90, 50), H_MANE: (70, 40, 30), H_TAIL: (70, 40, 30),
           H_SADDLE: (200, 60, 60)}
LEG_COL = {H_NF1: (120, 170, 220), H_NF2: (90, 140, 200), H_NB1: (120, 220, 170), H_NB2: (90, 190, 140), H_FF1: (60, 90, 150), H_FF2: (40, 60, 120),
           H_FB1: (60, 150, 100), H_FB2: (40, 120, 70)}
CLIPS = ["idle", "walk", "run", "jump", "combo_1", "combo_1_end", "windup", "hurt", "death_air", "shoot"]
MODE = {"idle": "stand", "walk": "walk", "run": "gallop", "jump": "leap", "combo_1": "gallop", "combo_1_end": "gallop", "windup": "gallop",
        "hurt": "hurt", "death_air": "fall", "shoot": "gallop"}
LEAN = {"idle": 0, "walk": 2, "run": 10, "jump": 8, "combo_1": 0, "combo_1_end": 0, "windup": 0, "hurt": 0, "death_air": 0, "shoot": 0}
# Rider logic. The horse moves, the rider is carried.
#   * the pelvis is locked to the saddle; the legs hold a fixed seated angle (thigh forward along the flank), they never stride
#   * locomotion clips are built from the idle pose, so no run cycle leaks into the rider
#   * the hands hold the reins low in front; the torso absorbs the horse's bounce with a small damped sway and the head stays level
SEAT_ANGLE = (25.0, 40.0)         # near / far leg direction (degrees, 90 = straight down, 0 = straight forward)
REINS = (58.0, 72.0)              # near / far arm direction while riding
SWAY = {"leap": (0.0, 0.0), "stand": (0.0, 0.0), "walk": (1.6, 2.0), "gallop": (2.6, 1.0), "rear": (0.0, 0.0), "hurt": (0.0, 0.0), "fall": (0.0, 0.0)}
LOCOMOTION = ("idle", "walk", "run", "jump")


def mounted_dir(base):
    return mv.VAR_DIR / f"{base}__mounted"


def two_bone(J, F, l1, l2, bend):
    """Joint position for a 2-bone leg from hip J to foot F. bend=+1 knee toward +x (front legs), -1 toward -x (hind legs)."""
    J = np.asarray(J, float); F = np.asarray(F, float)
    d = float(np.linalg.norm(F - J))
    d = min(max(d, 0.5), l1 + l2 - 0.05)
    u = (F - J) / (np.linalg.norm(F - J) or 1)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    perp = np.array([-u[1], u[0]])
    if perp[0] * bend < 0:
        perp = -perp
    return J + u * a + perp * h


FOOT0 = {"NF": (HX + 10, GY), "FF": (HX + 4, GY), "NB": (HX - 7, GY), "FB": (HX - 14, GY)}
HIP = {"NF": (HX + 7, 66), "FF": (HX + 4, 66), "NB": (HX - 8, 66), "FB": (HX - 11, 66)}


def foot_cycle(leg, phase, stride, lift, stance):
    x0, y0 = FOOT0[leg]
    ph = phase % 1.0
    if ph < stance:
        return (x0 + stride * (1 - 2 * ph / stance), GY)
    s = (ph - stance) / (1 - stance)
    return (x0 - stride + 2 * stride * s, GY - lift * math.sin(math.pi * s))


def horse_pose(mode, i, n, shape):
    """Returns (dict id -> mask, saddle (x, y), info). All geometry in template coordinates."""
    t = i / n
    bob = 0.0
    R = np.array([HX - 10.0, 61.0]); C = np.array([HX + 9.0, 60.0])
    neck_dir = np.array([7.0, -9.0])
    head_dir = np.array([6.0, 5.0])
    tail_sway = 1.4 * math.sin(2 * math.pi * t)
    feet = {}
    if mode == "stand":
        bob = 0.6 * math.sin(2 * math.pi * t)
        head_dir = np.array([6.0, 5.0 + 0.9 * math.sin(2 * math.pi * t + 1)])
        feet = {k: FOOT0[k] for k in FOOT0}
    elif mode == "walk":
        bob = 0.9 * math.sin(4 * math.pi * t)
        head_dir = np.array([6.0, 5.0 + 1.2 * math.sin(2 * math.pi * t)])
        for k, ph in (("NB", 0.0), ("NF", 0.25), ("FB", 0.5), ("FF", 0.75)):
            feet[k] = foot_cycle(k, t + ph, 4.5, 5.0, 0.62)
    elif mode == "gallop":
        bob = 2.0 * math.sin(2 * math.pi * t + 0.6)
        R[1] += 1.2 * math.sin(2 * math.pi * t); C[1] -= 1.2 * math.sin(2 * math.pi * t)
        neck_dir = np.array([8.0, -7.0]); head_dir = np.array([7.0, 3.0])
        tail_sway = 3.0 + 2.0 * math.sin(2 * math.pi * t)
        for k, ph in (("NB", 0.0), ("FB", 0.1), ("NF", 0.5), ("FF", 0.6)):
            feet[k] = foot_cycle(k, t + ph, 9.0, 9.5, 0.5)
    elif mode == "leap":
        air = math.sin(math.pi * t) ** 0.85                      # 0 on the ground, 1 at the top of the jump
        R = np.array([HX - 10.0, 62.0 - 8.0 * air + 2.0 * math.sin(2 * math.pi * t)])
        C = np.array([HX + 9.0, 61.0 - 8.0 * air - 3.5 * math.sin(2 * math.pi * t)])
        neck_dir = np.array([8.0, -8.0 + 3 * air]); head_dir = np.array([7.0, 3.0 - 2 * air])
        tail_sway = 3.0 * air
        feet = {"NF": (FOOT0["NF"][0] + 5 * air, GY - 12 * air), "FF": (FOOT0["FF"][0] + 3 * air, GY - 13 * air),
                "NB": (FOOT0["NB"][0] - 6 * air, GY - 8 * air), "FB": (FOOT0["FB"][0] - 7 * air, GY - 9 * air)}
    elif mode == "rear":
        up = min(1.0, 0.35 + 0.65 * math.sin(math.pi * min(1.0, i / max(n - 1, 1))))
        R = np.array([HX - 10.0, 65.0]); C = np.array([HX + 8.0 - 2 * up, 60.0 - 10.0 * up])
        neck_dir = np.array([5.0, -10.0]); head_dir = np.array([6.0, -1.0 + 5 * (1 - up)])
        tail_sway = 2.0
        feet = {"NB": (HX - 10, GY), "FB": (HX - 14, GY), "NF": (HX + 13, 66 - 7 * up), "FF": (HX + 10, 64 - 7 * up)}
    elif mode == "hurt":
        a = [0.6, 1.0, 0.7][min(i, 2)]
        R[1] += 1; C = C + np.array([-2.0 * a, -4.0 * a])
        neck_dir = np.array([4.0, -10.0]); head_dir = np.array([5.0, -3.0])
        feet = {"NB": (HX - 9, GY), "FB": (HX - 13, GY), "NF": (HX + 12, 72 - 3 * a), "FF": (HX + 8, 70 - 2 * a)}
    elif mode == "fall":
        a = 0.5 + 0.5 * (i / max(n - 1, 1))
        drop = 5 * a
        R = np.array([HX - 10.0, 61.0 + drop]); C = np.array([HX + 8.0, 60.0 + drop * 1.3])
        neck_dir = np.array([6.0, -4.0 + 6 * a]); head_dir = np.array([6.0, 3.0 + 3 * a])
        feet = {"NB": (HX - 11 + 2 * a, GY - 1), "FB": (HX - 14 + 2 * a, GY - 1), "NF": (HX + 10 - 2 * a, GY - 1), "FF": (HX + 7 - 2 * a, GY - 1)}
    if mode not in ("rear", "leap"):
        R = R + np.array([0, 1.5]); C = C + np.array([0, 1.5])
    R = R + np.array([0, bob]); C = C + np.array([0, bob])
    m = {}
    m[H_BODY] = capsule(shape, R, C, 5.6, 5.8)
    nb = C + np.array([-3.0, -2.0])
    nt = nb + neck_dir
    m[H_NECK] = capsule(shape, nb, nt, 4.6, 3.5)
    ht = nt + head_dir
    m[H_HEAD] = capsule(shape, nt + np.array([0.0, 0.5]), ht + np.array([1.0, 0.5]), 3.7, 2.7)
    m[H_EAR] = capsule(shape, nt + np.array([-1.0, -2.0]), nt + np.array([-0.4, -4.6]), 1.0, 0.6)
    md = (nt - nb)
    m[H_MANE] = capsule(shape, nb + np.array([-2.2, -2.0]), nt + np.array([-2.4, -1.0]), 1.5, 1.1)
    tr = R + np.array([-4.0, -1.5])
    m[H_TAIL] = capsule(shape, tr, tr + np.array([-5.0 - tail_sway, 6.0]), 2.1, 1.7) | capsule(shape, tr + np.array([-5.0 - tail_sway, 6.0]), tr + np.array([-6.0 - 2 * tail_sway, 13.0]), 1.7, 1.1)
    sx = R[0] + (C[0] - R[0]) * 0.40
    sy = R[1] + (C[1] - R[1]) * 0.40 - 5.2
    m[H_SADDLE] = capsule(shape, (sx - 3.0, sy + 0.6), (sx + 4.0, sy + 0.8), 2.3, 2.3)
    ids = {"NF": (H_NF1, H_NF2, +1), "FF": (H_FF1, H_FF2, +1), "NB": (H_NB1, H_NB2, -1), "FB": (H_FB1, H_FB2, -1)}
    hips = {"NF": C + np.array([-2.0, 3.5]), "FF": C + np.array([-8.0, 3.6]), "NB": R + np.array([8.0, 3.6]), "FB": R + np.array([1.0, 3.6])}
    for k, (i1, i2, bend) in ids.items():
        F = np.array(feet[k], float)
        J = hips[k]
        Kn = two_bone(J, F, 8.0, 7.8, bend)
        m[i1] = capsule(shape, J, Kn, 2.7, 2.0)
        m[i2] = capsule(shape, Kn, F, 1.9, 1.45) | capsule(shape, F + np.array([-0.3, -0.5]), F + np.array([1.4, -0.2]), 1.4, 1.3)
    return m, (sx, sy), dict(ht=ht, R=R, C=C)


def dilate4(m):
    return mv.dilate4(m)


def compose(layers, shape):
    """layers: list of (id, mask) back to front. Each gets a 1 px outline ring over everything behind it."""
    out = np.zeros(shape, np.uint8)
    for lid, m in layers:
        if not m.any():
            continue
        ring = dilate4(m) & ~m
        out[ring] = mv.LINE
        out[m] = lid
    return out


def build_mounted(base="standard"):
    out = mounted_dir(base)
    out.mkdir(parents=True, exist_ok=True)
    Li, mi, ki = mv.load(base, "idle")
    for clip in CLIPS:
        if not (mv.VAR_DIR / base / f"{clip}.npz").exists():
            continue
        L0, m0, k0 = mv.load(base, clip)
        n = len(L0)
        mode = MODE[clip]
        sway_amp, sway_cyc = SWAY[mode]
        Ls, Ms, Ks = [], [], []
        for i in range(n):
            masks, saddle, info = horse_pose(mode, i, n, L0[i].shape)
            idle_based = clip in LOCOMOTION
            src_L, src_m, src_k = (Li[0], mi[0], tuple(int(v) for v in ki[0])) if idle_based else (L0[i], m0[i], tuple(int(v) for v in k0[i]))
            O, _ = mv.torso_refs(src_L)
            shift = (int(round(saddle[0] - O[0])), int(round(saddle[1] - O[1])))
            sway = sway_amp * math.sin(2 * math.pi * sway_cyc * i / n + 1.0)
            lean = LEAN[clip] + sway
            var = dict(torso=(1, 1, lean), head=(1, 1, -0.6 * sway), shift=shift, plant=False)
            var["leg_n"] = (1, 1, mv.rel_rot(src_L, mv.LEG_N, SEAT_ANGLE[0]))
            var["leg_f"] = (1, 1, mv.rel_rot(src_L, mv.LEG_F, SEAT_ANGLE[1]))
            if idle_based:
                var["arm_n"] = (1, 1, mv.rel_rot(src_L, mv.ARM_N, REINS[0], lean))
                var["arm_f"] = (1, 1, mv.rel_rot(src_L, mv.ARM_F, REINS[1], lean))
            L2, m2, k2 = mv.transform_frame(src_L, src_m, src_k, var)
            layers = [(mv.LEG_F, L2 == mv.LEG_F)]
            for lid in (H_FF2, H_FF1, H_FB2, H_FB1, H_TAIL, H_BODY, H_NECK, H_MANE, H_HEAD, H_EAR, H_SADDLE, H_NB2, H_NB1, H_NF2, H_NF1):
                layers.append((lid, masks[lid]))
            for lid in (mv.LEG_N, mv.ARM_F, mv.TORSO, mv.ARM_N, mv.HEAD):
                layers.append((lid, L2 == lid))
            final = compose(layers, L2.shape)
            oth = (L2 == mv.OTHER) & (final == 0)
            final[oth] = mv.OTHER
            final = mv.clean_isolated(gear.clean_labels(final))
            Ls.append(final); Ms.append(m2); Ks.append(k2 if k2 is not None else (-1, -1))
        np.savez_compressed(out / f"{clip}.npz", L=np.stack(Ls), mint=np.stack(Ms), marker=np.array(Ks))
        sheet = Image.new("RGB", (128 * n, 128), (255, 0, 255))
        px = sheet.load()
        for i, L2 in enumerate(Ls):
            for (y, x) in zip(*np.nonzero(L2)):
                v = int(L2[y, x])
                px[i * 128 + x, y] = PREVIEW.get(v) or LEG_COL.get(v) or mv.COLOUR.get(v, (255, 255, 255))
        save_png(sheet, out / f"{clip}.png")
    return out


# ------------------------------------------------------------------------------------------------ painting
def mount_hook(px, L, ctx, spec):
    if not spec.get("mount"):
        return px
    coat = spec.get("coat", "B")
    mane = spec.get("mane_slot", "K")
    shape = L.shape
    body = (L == H_BODY)
    if not body.any():
        return px
    by, bx = np.nonzero(body)
    for lid in HORSE_IDS:
        m = (L == lid)
        if not m.any():
            continue
        ys, xs = np.nonzero(m)
        # proximal point: top-back of the part so shading follows the limb
        prox = (xs.mean(), ys.min()) if lid in (H_NF1, H_NF2, H_NB1, H_NB2, H_FF1, H_FF2, H_FB1, H_FB2) else (xs.mean(), ys.mean())
        cs = mq.limb_coords(m, prox)
        far = lid in (H_FF1, H_FF2, H_FB1, H_FB2)
        for (x, y), (u, v) in cs.items():
            if (x, y) in px:
                continue
            tone = 0 if v > 0.4 else (2 if v < -0.35 else 1)
            if far:
                tone = 2
            if lid in (H_MANE, H_TAIL):
                px[(x, y)] = (mane, min(2, tone))
            elif lid == H_SADDLE:
                px[(x, y)] = ("C", min(2, tone))
            elif lid in (H_NF2, H_NB2, H_FF2, H_FB2) and u > 0.78:
                px[(x, y)] = ("K", 1 if tone < 2 else 2)                   # hooves
            elif lid in (H_NF2, H_NB2, H_FF2, H_FB2) and u > 0.7:
                px[(x, y)] = ("S", 0)                                      # pale sock above the hoof
            else:
                px[(x, y)] = (coat, tone)
    # belly shade and chest highlight
    for (x, y) in zip(bx, by):
        if (x, y) in px and px[(x, y)][0] == coat and (x, y + 1) not in px:
            px[(x, y)] = (coat, 2)
    # eye, nose band
    hm = (L == H_HEAD)
    if hm.any():
        ys, xs = np.nonzero(hm)
        ex, ey = int(xs.mean() - 0.5), int(ys.min() + 1)
        if (ex, ey) in px:
            px[(ex, ey)] = ("L", 1)
        fx = xs.max() - 2
        for y in range(ys.min() + 1, ys.max()):
            if hm[y, fx] and (fx, y) in px:
                px[(fx, y)] = ("T", 1) if y % 2 == 0 else px[(fx, y)]
    # long flat ground shadow under the horse
    cx = int(round(bx.mean()))
    for y in range(GY - 1, GY + 3):
        for x in range(cx - 19, cx + 20):
            if ((x - cx) / 19.0) ** 2 + ((y - GY - 0.5) / 1.9) ** 2 <= 1.0 and (x, y) not in px:
                px[(x, y)] = ("Z", 0)
    return px


if mount_hook not in gear.HOOKS:
    gear.HOOKS.append(mount_hook)
