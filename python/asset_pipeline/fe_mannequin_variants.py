#!/usr/bin/env python3
"""fe_mannequin_variants.py - our own mannequins, derived from the free template by re-scaling each limb about its joint.

Each template frame is split into its six limb masks. A variant scales every limb along and across its own axis
(length, width), re-attaches the limbs (arms and head follow the torso, legs hang from the pelvis), regenerates the
1 px outlines, and plants the lowest foot where the original foot was. The face marker and the weapon guide (the
template's mint streak and white effect) move with the near arm / head. Results are stored as label arrays (.npz) with
colour-coded preview .png files, so every clip of every variant keeps the template's pose and timing exactly.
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
import fe_mannequin as mq          # noqa: E402

VAR_DIR = mq.HERE.parent / "graphics" / "mannequin" / "variants"
HEAD, TORSO, ARM_N, ARM_F, LEG_N, LEG_F, LINE, OTHER = 1, 2, 3, 4, 5, 6, 7, 8

# per-limb (length, width) scale. The template is the "standard" 1.0 / 1.0 everywhere.
VARIANTS = {
    "standard": dict(head=(1.0, 1.0), torso=(1.0, 1.0), arm=(1.0, 1.0), leg=(1.0, 1.0)),
    "tall":     dict(head=(1.0, 1.0), torso=(1.12, 0.95), arm=(1.2, 0.95), leg=(1.3, 0.95)),
    "heavy":    dict(head=(1.0, 1.12), torso=(1.0, 1.4), arm=(1.0, 1.45), leg=(0.95, 1.3)),
    "slim":     dict(head=(1.0, 0.95), torso=(1.04, 0.78), arm=(1.1, 0.75), leg=(1.15, 0.78)),
    "stocky":   dict(head=(1.12, 1.15), torso=(0.9, 1.25), arm=(0.8, 1.2), leg=(0.68, 1.2)),
    "lanky":    dict(head=(1.0, 0.95), torso=(1.2, 0.8), arm=(1.3, 0.8), leg=(1.35, 0.82)),
    # exaggerated strength: barrel chest, thick arms, small head
    "brute":    dict(head=(0.9, 0.95), torso=(1.0, 1.75), arm=(1.1, 1.95), leg=(0.9, 1.45)),
    "giant":    dict(head=(0.85, 0.9), torso=(1.35, 1.6), arm=(1.5, 1.8), leg=(1.35, 1.4)),
}
COLOUR = {HEAD: (102, 190, 203), TORSO: (120, 166, 108), ARM_N: (215, 126, 126), ARM_F: (169, 66, 119), LEG_N: (84, 137, 177), LEG_F: (40, 53, 132),
          LINE: (0, 0, 0)}


def axes(mask, prox):
    ys, xs = np.nonzero(mask)
    pts = np.stack([xs, ys], 1).astype(float)
    c = pts.mean(0)
    if len(pts) < 3:
        return c, np.array([0.0, 1.0]), np.array([1.0, 0.0]), pts, np.zeros(len(pts))
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    d = vt[0]
    if (np.array(prox) - c) @ d > 0:
        d = -d
    n = np.array([-d[1], d[0]])
    t = (pts - c) @ d
    return c, d, n, pts, t


def proximal_point(mask, prox):
    c, d, n, pts, t = axes(mask, prox)
    sel = t <= t.min() + 1.5
    return pts[sel].mean(0), d, n


def apply(mask, pivot, d, n, new_pivot, sl, sw, shape, d2=None, n2=None):
    """Scale a mask about its pivot along (d, n) and move the pivot to new_pivot. Inverse mapping, nearest neighbour."""
    h, w = shape
    out = np.zeros(shape, bool)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return out
    reach = int(max(abs(xs - pivot[0]).max(), abs(ys - pivot[1]).max()) * max(sl, sw, 1.0) + 4)
    cx, cy = int(round(new_pivot[0])), int(round(new_pivot[1]))
    for y in range(max(0, cy - reach), min(h, cy + reach + 1)):
        for x in range(max(0, cx - reach), min(w, cx + reach + 1)):
            rel = np.array([x - new_pivot[0], y - new_pivot[1]])
            a, b = rel @ (d if d2 is None else d2), rel @ (n if n2 is None else n2)
            src = pivot + d * (a / sl) + n * (b / sw)
            sx, sy = int(round(src[0])), int(round(src[1]))
            if 0 <= sx < w and 0 <= sy < h and mask[sy, sx]:
                out[y, x] = True
    return out


def dilate4(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


def rot(v, deg):
    r = np.radians(deg)
    c, s_ = np.cos(r), np.sin(r)
    return np.array([c * v[0] - s_ * v[1], s_ * v[0] + c * v[1]])


def lim(var, key, fallback=None):
    v = var.get(key, var.get(fallback, (1.0, 1.0)) if fallback else (1.0, 1.0))
    return float(v[0]), float(v[1]), (float(v[2]) if len(v) > 2 else 0.0)


def transform_frame(L, mint, marker, var):
    """Returns (L2, mint2, marker2). var: per-limb (length, width[, rotation deg]) plus optional shift=(dx, dy), plant=bool."""
    if var is VARIANTS["standard"]:
        return L, mint, marker
    shape = L.shape
    M = {i: (L == i) for i in range(1, 7)}
    ty, tx = np.nonzero(M[TORSO])
    O = np.array([tx[ty >= ty.max() - 1].mean(), ty.max()], float)
    N = np.array([tx[ty <= ty.min() + 1].mean(), ty.min()], float)
    top_c = (N[0], N[1])
    a_t = O - N
    a_t = a_t / (np.linalg.norm(a_t) or 1)
    b_t = np.array([-a_t[1], a_t[0]])
    sl_t, sw_t, rot_t = lim(var, "torso")
    a2, b2 = rot(a_t, rot_t), rot(b_t, rot_t)

    def T_torso(p):
        rel = np.asarray(p, float) - O
        return O + a2 * (rel @ a_t) * sl_t + b2 * (rel @ b_t) * sw_t

    new, pivots = {}, {}
    new[TORSO] = apply(M[TORSO], O, -a_t, b_t, O, sl_t, sw_t, shape, -a2, b2)
    hp, hd, hn = proximal_point(M[HEAD], (O[0], O[1]))
    hs = lim(var, "head")
    hp2 = T_torso(hp)
    new[HEAD] = apply(M[HEAD], hp, hd, hn, hp2, hs[0], hs[1], shape, rot(hd, rot_t + hs[2]), rot(hn, rot_t + hs[2]))
    pivots[HEAD] = (hp, hd, hn, hp2, rot_t + hs[2], hs)
    for lid, key, fb_key, ref in ((ARM_N, "arm_n", "arm", top_c), (ARM_F, "arm_f", "arm", top_c), (LEG_N, "leg_n", "leg", (O[0], O[1])), (LEG_F, "leg_f", "leg", (O[0], O[1]))):
        if M[lid].any():
            p, d, n = proximal_point(M[lid], ref)
            ls = lim(var, key, fb_key)
            p2 = T_torso(p)
            ang = ls[2] if lid in (LEG_N, LEG_F) else rot_t + ls[2]
            new[lid] = apply(M[lid], p, d, n, p2, ls[0], ls[1], shape, rot(d, ang), rot(n, ang))
            pivots[lid] = (p, d, n, p2, ang, ls)
        else:
            new[lid] = M[lid]
    # keep every limb attached: close pinholes left by the rotation, round the joint at each pivot, bridge the neck
    from scipy import ndimage

    def disc(c, r):
        yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
        return (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= r * r

    def width_of(mask, d):
        ys_, xs_ = np.nonzero(mask)
        if len(xs_) < 3:
            return 3.0
        pts_ = np.stack([xs_, ys_], 1).astype(float)
        t_ = (pts_ - pts_.mean(0)) @ d
        return float(mask.sum()) / max(float(t_.max() - t_.min() + 1), 1.0)
    for lid in list(new):
        if new[lid].any():
            new[lid] = ndimage.binary_closing(new[lid], structure=np.ones((3, 3), bool))
    for lid, (p0, d0, n0, p2, ang, ls_) in pivots.items():
        if lid == HEAD or not M[lid].any():
            continue
        r = max(1.7, 0.5 * width_of(M[lid], d0) * ls_[1])
        new[lid] = new[lid] | disc(p2, r)
    N2 = T_torso(N)
    hp_new = pivots[HEAD][3]
    if np.linalg.norm(np.asarray(hp_new) - N2) > 1.2:
        yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
        v = np.asarray(hp_new) - N2
        L2v = float(v @ v) or 1e-6
        tt = np.clip(((xx - N2[0]) * v[0] + (yy - N2[1]) * v[1]) / L2v, 0, 1)
        new[TORSO] = new[TORSO] | ((xx - (N2[0] + tt * v[0])) ** 2 + (yy - (N2[1] + tt * v[1])) ** 2 <= 2.6 ** 2)
    sx, sy = var.get("shift", (0, 0))
    dy = 0
    if var.get("plant", True):
        old_low = max(np.nonzero(M[LEG_N])[0].max() if M[LEG_N].any() else 0, np.nonzero(M[LEG_F])[0].max() if M[LEG_F].any() else 0)
        new_low = max(np.nonzero(new[LEG_N])[0].max() if new[LEG_N].any() else 0, np.nonzero(new[LEG_F])[0].max() if new[LEG_F].any() else 0)
        dy = int(old_low - new_low)
    dy += int(sy)
    order = [LEG_F, ARM_F, LEG_N, TORSO, ARM_N, HEAD]
    L2 = np.zeros(shape, np.uint8)
    for lid in order:
        m = np.roll(np.roll(new[lid], dy, axis=0), int(sx), axis=1) if (dy or sx) else new[lid]
        if not m.any():
            continue
        ring = dilate4(m) & ~m
        L2[ring] = LINE
        L2[m] = lid
    marker2 = None
    if marker is not None and HEAD in pivots:
        p, d, n, p2, ang, hs_ = pivots[HEAD]
        rel = np.array(marker, float) + 0.5 - p
        dst = p2 + rot(d, ang) * (rel @ d) * hs_[0] + rot(n, ang) * (rel @ n) * hs_[1]
        marker2 = (int(round(dst[0] - 0.5 + sx)), int(round(dst[1] - 0.5 + dy)))
    mint2 = np.zeros(shape, bool)
    L_other = (L == OTHER)
    if ARM_N in pivots and (mint.any() or L_other.any()):
        p, d, n, p2, ang, ls = pivots[ARM_N]
        ay, ax = np.nonzero(M[ARM_N])
        pts = np.stack([ax, ay], 1).astype(float)
        t = (pts - p) @ d
        hand = pts[t.argmax()]
        rel_h = hand - p
        hand2 = p2 + rot(d, ang) * (rel_h @ d) * ls[0] + rot(n, ang) * (rel_h @ n) * ls[1]
        shift = hand2 - hand
        ox, oy = int(round(shift[0] + sx)), int(round(shift[1] + dy))
        mint2 = np.roll(np.roll(mint, oy, axis=0), ox, axis=1)
        L2o = np.roll(np.roll(L_other, oy, axis=0), ox, axis=1)
        L2[L2o & (L2 == 0)] = OTHER
    return L2, mint2, marker2


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def torso_refs(L):
    ty, tx = np.nonzero(L == TORSO)
    O = (tx[ty >= ty.max() - 1].mean(), ty.max())
    N = (tx[ty <= ty.min() + 1].mean(), ty.min())
    return O, N


def axis_angle(mask, ref):
    """Direction angle (degrees, image coords, 90 = pointing down) of a limb from its proximal end to its free end."""
    ys, xs = np.nonzero(mask)
    if len(xs) < 3:
        return 90.0
    c, d, n, pts, t = axes(mask, ref)
    return math.degrees(math.atan2(d[1], d[0]))


def rel_rot(L, lid, target, torso_rot=0.0):
    """Rotation to give a limb so that it points at the absolute angle `target`. Arms inherit the torso lean, legs do not."""
    O, N = torso_refs(L)
    arm = lid in (ARM_N, ARM_F)
    cur = axis_angle(L == lid, N if arm else O)
    return wrap(target - cur - (torso_rot if arm else 0.0))


def crisp_labels(L):
    """Pixel-perfect outline: one pixel thick, no staircase corners, no doubled lines. A removed outline pixel becomes empty if it
    sat on the outside, or takes the limb label next to it if it sat between limbs. Done pixel by pixel so lines stay connected."""
    L = L.copy()
    H, W = L.shape
    from collections import Counter

    def line(y, x):
        return 0 <= y < H and 0 <= x < W and L[y, x] == LINE
    for _ in range(3):
        changed = False
        ys, xs = np.nonzero(L == LINE)
        for y, x in sorted(zip(ys.tolist(), xs.tolist())):
            if L[y, x] != LINE or y < 1 or x < 1 or y >= H - 1 or x >= W - 1:
                continue
            up, dn, lf, rt = line(y - 1, x), line(y + 1, x), line(y, x - 1), line(y, x + 1)
            remove = (up + dn + lf + rt == 2) and (up or dn) and (lf or rt)          # an L corner of a staircase
            if not remove:
                for dy, dx in ((0, 0), (0, -1), (-1, 0), (-1, -1)):                    # a 2x2 block: the line is two pixels thick
                    if line(y + dy, x + dx) and line(y + dy + 1, x + dx) and line(y + dy, x + dx + 1) and line(y + dy + 1, x + dx + 1):
                        remove = True
                        break
            if not remove:
                continue
            nb = [int(L[y - 1, x]), int(L[y + 1, x]), int(L[y, x - 1]), int(L[y, x + 1])]
            if 0 in nb:
                L[y, x] = 0
            else:
                fills = [v for v in nb if v != LINE and v != 0]
                if not fills:
                    continue
                L[y, x] = Counter(fills).most_common(1)[0][0]
            changed = True
        if not changed:
            break
    return L


def clean_isolated(L):
    """Final tidy of a stored label array: crisp outline, then drop label pixels with no neighbour at all (8-connected)."""
    L = crisp_labels(L)
    for _ in range(3):
        a = L > 0
        pad = np.pad(a, 1)
        n = sum(pad[1 + dy:1 + dy + a.shape[0], 1 + dx:1 + dx + a.shape[1]].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        iso = a & (n == 0)
        if not iso.any():
            break
        L = L.copy()
        L[iso] = 0
    return L


def find_marker(L):
    ys, xs = np.nonzero(L == HEAD)
    if len(xs) == 0:
        return None
    mask = (L == HEAD)
    found = None
    for y in range(ys.min(), ys.max() + 1):
        for x in range(xs.min(), xs.max()):
            if (L[y, x] == LINE and L[y, x + 1] == LINE and L[y + 1, x] == LINE and L[y + 1, x + 1] == LINE
                    and mask[y - 1, x] and mask[y - 1, x + 1] and mask[y + 2, x] and mask[y + 2, x + 1]):
                found = (x, y)
    return found


POSES = {
    # wind-up: lean back, sword arm cocked up and behind, feet apart (image coords: positive angle swings a hanging limb back/up)
    "windup": [dict(torso=(1, 1, -6), head=(1, 1, -3), arm_n=(1, 1, 105), arm_f=(1, 1, -15), leg_n=(1, 1, 6), leg_f=(1, 1, -8), shift=(-1, 0)),
               dict(torso=(1, 1, -11), head=(1, 1, -5), arm_n=(1, 1, 150), arm_f=(1, 1, -25), leg_n=(1, 1, 10), leg_f=(1, 1, -12), shift=(-2, 0))],
    # hit: thrown back, arms flung, head snapped back
    "hurt": [dict(torso=(1, 1, -12), head=(1, 1, -16), arm_n=(1, 1, 70), arm_f=(1, 1, -60), leg_n=(1, 1, 12), leg_f=(1, 1, -6), shift=(-3, 0)),
             dict(torso=(1, 1, -16), head=(1, 1, -20), arm_n=(1, 1, 100), arm_f=(1, 1, -80), leg_n=(1, 1, 16), leg_f=(1, 1, -4), shift=(-4, 0)),
             dict(torso=(1, 1, -7), head=(1, 1, -9), arm_n=(1, 1, 40), arm_f=(1, 1, -35), leg_n=(1, 1, 8), leg_f=(1, 1, -4), shift=(-2, 0))],
    # bow: arm forward holding the bow, far arm reaches back to the string, holds, releases, recovers
    "shoot": [dict(torso=(1, 1, 0), head=(1, 1, 0), arm_n=(1, 1, -84), arm_f=(1.7, 1, 60), leg_n=(1, 1, 5), leg_f=(1, 1, -7)),
              dict(torso=(1, 1, -2), head=(1, 1, 0), arm_n=(1, 1, -86), arm_f=(1.7, 1, 105), leg_n=(1, 1, 6), leg_f=(1, 1, -8)),
              dict(torso=(1, 1, -4), head=(1, 1, 0), arm_n=(1, 1, -88), arm_f=(1.7, 1, 128), leg_n=(1, 1, 7), leg_f=(1, 1, -9)),
              dict(torso=(1, 1, -3), head=(1, 1, -2), arm_n=(1, 1, -86), arm_f=(1.7, 1, 150), leg_n=(1, 1, 6), leg_f=(1, 1, -8), shift=(-1, 0)),
              dict(torso=(1, 1, 0), head=(1, 1, 0), arm_n=(1, 1, -55), arm_f=(1.7, 1, 40), leg_n=(1, 1, 4), leg_f=(1, 1, -5))],
    # death: airborne frames; lying frames are made later by turning the painted frame 90 degrees
    "death_air": [dict(torso=(1, 1, -38), head=(1, 1, -20), arm_n=(1, 1, 120), arm_f=(1, 1, -110), leg_n=(1, 1, -30), leg_f=(1, 1, -45), shift=(-6, -7), plant=False),
                  dict(torso=(1, 1, -62), head=(1, 1, -15), arm_n=(1, 1, 150), arm_f=(1, 1, -140), leg_n=(1, 1, -50), leg_f=(1, 1, -70), shift=(-10, -6), plant=False)],
}


def build_pose_clip(body, clip):
    """Pose-edit the body's idle frame 0 into new frames (clip in POSES) and store them like a template clip."""
    L0, m0, k0 = load(body, "idle")
    base = (L0[0], m0[0], tuple(int(v) for v in k0[0]))
    Ls, Ms, Ks = [], [], []
    for edit in POSES[clip]:
        L2, m2, k2 = transform_frame(base[0], base[1], base[2], dict(edit))
        Ls.append(clean_isolated(L2)); Ms.append(m2); Ks.append(k2 if k2 is not None else (-1, -1))
    out = VAR_DIR / body
    np.savez_compressed(out / f"{clip}.npz", L=np.stack(Ls), mint=np.stack(Ms), marker=np.array(Ks))
    sheet = Image.new("RGB", (128 * len(Ls), 128), (255, 0, 255))
    px = sheet.load()
    for i, L2 in enumerate(Ls):
        for (y, x) in zip(*np.nonzero(L2)):
            px[i * 128 + x, y] = COLOUR.get(int(L2[y, x]), (255, 255, 255))
    save_png(sheet, out / f"{clip}.png")
    return len(Ls)


def build_variant(name, clips=None):
    var = VARIANTS[name]
    out = VAR_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    for clip, n in mq.CLIP_LIST:
        if clips and clip not in clips:
            continue
        Ls, Ms, Ks = [], [], []
        for f in mq.template_frames(clip, n):
            L, mint = mq.labels(f)
            mk = find_marker(L)
            if mk is not None:
                L[mk[1]:mk[1] + 2, mk[0]:mk[0] + 2] = HEAD          # the marker is a face pixel block, kept as a coordinate
            L2, m2, k2 = transform_frame(L, mint, mk, var)
            Ls.append(clean_isolated(L2)); Ms.append(m2); Ks.append(k2 if k2 is not None else (-1, -1))
        np.savez_compressed(out / f"{clip}.npz", L=np.stack(Ls), mint=np.stack(Ms), marker=np.array(Ks))
        # colour-coded preview, .png (key colour magenta)
        sheet = Image.new("RGB", (128 * n, 128), (255, 0, 255))
        px = sheet.load()
        for i, L2 in enumerate(Ls):
            for (y, x) in zip(*np.nonzero(L2)):
                v = int(L2[y, x])
                px[i * 128 + x, y] = COLOUR.get(v, (255, 255, 255))
        save_png(sheet, out / f"{clip}.png")
    return out


def load(name, clip):
    d = np.load(VAR_DIR / name / f"{clip}.npz")
    return d["L"], d["mint"], d["marker"]


if __name__ == "__main__":
    names = sys.argv[1:] or list(VARIANTS)
    for nm in names:
        build_variant(nm)
        for pc in POSES:
            build_pose_clip(nm, pc)
        print("built", nm)
