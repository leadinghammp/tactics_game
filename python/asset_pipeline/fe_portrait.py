#!/usr/bin/env python3
"""Portrait guide built from the Fire Emblem anatomy spec (references/fe_portrait_anatomy_spec.json).

Geometry is authored in the reference's own pixel coordinates (97x83 mug, face turned right) and
sampled onto our 80x96 canvas at scale 1.15, so every proportion (head 55% of the height, eyes 5x3 px,
3 px mouth, brow at 48% of the head, chin at 100%) comes from the exemplar.

Rendering is a tiny lighting model instead of flat fills:
  1. every region gets a visible mask (z-ordered), a height field (distance-to-edge dome plus
     feature bumps: eye sockets, nose, brow ridge, hair clumps, cloth folds)
  2. normals from the height field, lambert against a light from the upper left
  3. lambert is quantised to the palette ramp (0 = highlight .. 4 = deepest), median-filtered so the
     bands are clean clusters, and boundaries get one step of separation (soft rim top-left, deeper
     bottom-right) - the value-contrast edges the references use instead of black outlines
  4. small features (brows, lids, iris, mouth) are placed pixel by pixel on top
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import house_style_gen as g  # noqa: E402

W, H, SC, OX, OY = 80, 96, 1.15, 20.0, 6.0
PAL_X = {}                           # optional palette override: family -> list of RGB tuples (light .. dark)


def configure(w=80, h=96, sc=1.15, ox=20.0, oy=6.0, pal=None):
    """Set the canvas size, the reference->canvas scale/offset and an optional palette override."""
    global W, H, SC, OX, OY, YS, XS, X, Y
    W, H, SC, OX, OY = w, h, sc, ox, oy
    YS, XS = np.mgrid[0:H, 0:W]
    X = (XS + 0.5) / SC + OX         # reference x of every canvas pixel centre
    Y = (YS + 0.5) / SC + OY         # reference y
    PAL_X.clear()
    if pal:
        PAL_X.update(pal)


def col(fam, step):
    ramp = PAL_X.get(fam)
    if ramp is not None:
        return tuple(ramp[max(0, min(int(step), len(ramp) - 1))])
    return g.C(fam, int(step))


def n_tones(fam):
    return len(PAL_X[fam]) if fam in PAL_X else len(g.PAL[fam])


configure()
LIGHT = np.array([-0.50, -0.62, 0.60])
LIGHT /= np.linalg.norm(LIGHT)
CREAM, INKD = g.CREAM, g.INKD


def to_c(x, y):
    return ((x - OX) * SC, (y - OY) * SC)


def poly(pts):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon([to_c(x, y) for x, y in pts], fill=255)
    return np.asarray(im) > 0


def ell(cx, cy, rx, ry):
    return ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 <= 1.0


def cap(p0, p1, r0, r1):
    """Tapered capsule between two reference points."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy + 1e-9
    t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
    px, py = x0 + t * dx, y0 + t * dy
    r = r0 + (r1 - r0) * t
    return (X - px) ** 2 + (Y - py) ** 2 <= r * r


def gauss(cx, cy, sx, sy):
    return np.exp(-(((X - cx) / sx) ** 2 + ((Y - cy) / sy) ** 2) / 2.0)


# jaw/chin measured across the reference set: chin is a flat-to-rounded plane ~9 px wide, the jaw keeps
# near full width until ~8 px above the chin, the face drifts right as it goes down (3/4 and lowered)
FACE_ROWS = [(20.5, 51, 64), (22, 48, 67), (24, 46, 69), (27, 44.5, 70.5), (31, 44, 71), (36, 44, 71.4), (40, 44.5, 71.2),
             (43, 45.6, 70.6), (46, 47.4, 69.6), (49, 49.8, 68.2), (51, 51.6, 66.6), (53, 53.4, 64.6), (54.3, 54.6, 63.4), (54.9, 55.6, 62.4)]
FACE_Y = np.array([r[0] for r in FACE_ROWS])
FACE_XL = np.array([r[1] for r in FACE_ROWS])
FACE_XR = np.array([r[2] for r in FACE_ROWS])
HAIRLINE = [(43, 31), (45, 27), (49, 22.5), (55, 20.8), (63, 21.2), (68.5, 24), (71.5, 29)]


def face_mask():
    xl = np.interp(Y, FACE_Y, FACE_XL)
    xr = np.interp(Y, FACE_Y, FACE_XR)
    return (Y >= 20.5) & (Y <= 54.95) & (X >= xl) & (X <= xr)


def hairline_y(x):
    hx = [p[0] for p in HAIRLINE]
    hy = [p[1] for p in HAIRLINE]
    return np.interp(x, hx, hy)


# ----------------------------------------------------------------------------------- shading
def thresholds_for(n):
    return {4: (0.80, 0.42, 0.18), 5: (0.88, 0.50, 0.30, 0.12), 6: (0.90, 0.66, 0.46, 0.28, 0.12), 7: (0.92, 0.72, 0.54, 0.40, 0.26, 0.12)}.get(n, (0.88, 0.50, 0.30, 0.12))


def hk_thresholds(n):
    """High-key mapping (learned from the Fire Emblem exemplar): flat lit planes take the LIGHTEST tone;
    the darker tones appear only as thin bands where the surface turns away from the light."""
    return tuple(np.linspace(0.56, 0.07, n - 1))


def tone_map(vis, hfield=None, rim=3.2, k=2.4, thresholds=(0.88, 0.50, 0.30, 0.12)):
    d = ndi.distance_transform_edt(vis)
    h = (np.minimum(d, rim) / rim) ** 0.7
    if hfield is not None:
        h = h + hfield
    hs = ndi.gaussian_filter(h, 0.8)
    gy, gx = np.gradient(hs)
    nx, ny, nz = -gx * k, -gy * k, np.ones_like(hs)
    nn = np.sqrt(nx * nx + ny * ny + nz * nz)
    lam = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / nn
    t = np.zeros(lam.shape, int)
    for th in thresholds:
        t += (lam < th).astype(int)          # 0 = lit ... 4 = darkest
    # clean clusters: median over the region only
    idx = ndi.distance_transform_edt(~vis, return_distances=False, return_indices=True)
    filled = t[tuple(idx)]
    filt = ndi.median_filter(filled, size=3)
    return np.where(vis, filt, 0)


def build(S, emo_name="neutral"):
    brows, eyes, mouth = g.EMOTIONS[emo_name]
    skin, hair, torso = S["skin"], S["hair"], S["torso"]
    acc, eye_fam = S["accent"], S["eye"]
    hs = S["hair_style"]
    paul = S["pauldron"] or torso
    cape = S.get("cape")

    regions = []                                   # (name, mask, fam, off, kind, hfield)

    hk = S.get("high_key", False)

    def add(name, mask, fam, off=0, kind="cloth", hf=None, rim=3.2, tadd=None, thr=None):
        if thr is None and hk and kind in ("skin", "hair"):
            thr = hk_thresholds(n_tones(fam))
        regions.append(dict(name=name, mask=mask, fam=fam, off=off, kind=kind, hf=hf, rim=rim, tadd=tadd, thr=thr))

    # ---- hair silhouettes ---------------------------------------------------------------------
    face = face_mask()
    below_hairline = face & (Y > hairline_y(X))
    cap_ell = ell(*S.get("hair_dome", (52, 23, 21.5, 16.5)))
    hair_cap = cap_ell & ~below_hairline
    default_locks = [((47.5, 24), (45.5, 29.5), 3.2), ((53, 21), (51.5, 27), 3.0), ((60, 20.5), (60.8, 27.5), 3.0), ((66, 21), (69.5, 30), 3.6),
                     ((43, 22), (40.5, 43), 4.0), ((72, 23), (73.8, 38), 3.2)]
    for p0, p1, r in S.get("hair_locks", default_locks):
        hair_cap |= cap(p0, p1, r, 0.5)
    if hs in ("short", "ponytail") and S.get("hair_tufts", True):
        for p0, p1, r in [((44, 11), (39, 4.5), 3.4), ((55, 8.5), (58, 1.5), 3.2), ((65, 11), (72, 6.5), 3.0), ((36, 16), (31, 12), 3.0)]:
            hair_cap |= cap(p0, p1, r, 0.4)
    side_back = poly([(31, 17), (30.5, 33), (36, 45), (43, 43), (41, 30), (41, 18)])
    side_right = poly([(66, 19), (73.5, 24), (74.5, 35), (71.5, 40), (70.2, 31)])
    # radial clump height field
    ang = np.arctan2(Y - 30, X - 54)
    rad = np.hypot(X - 54, (Y - 30) * 1.15)
    clump = S.get("clump_amp", 1.0) * (0.30 * np.sin(ang * 7.0 + rad * 0.10) + 0.12 * np.sin(ang * 13.0 - rad * 0.2))

    # ---- garment ---------------------------------------------------------------------------------
    shL = poly([(20, 61), (31, 56), (43, 62), (46, 96), (20, 96)])
    shR = poly([(62, 59), (75, 56), (87, 63), (89, 96), (60, 96)])
    chest = poly([(43, 61), (52, 60), (56, 66), (60, 59), (65, 60), (65, 96), (45, 96)])
    if S.get("cloak_blobs"):
        shL = ell(31, 75, 25.5, 18) | poly([(6, 75), (50, 75), (48, 96), (6, 96)])
        shR = ell(77, 73, 16, 15.5) | poly([(62, 73), (95, 73), (95, 96), (60, 96)])
    folds = S.get("fold_amp", 1.0) * (0.09 * np.sin(X * 0.26 + Y * 0.10) + 0.05 * np.sin(X * 0.47 - Y * 0.33 + 1.3))
    neck = poly([(52, 50), (62, 50), (63, 59), (51, 59)]) if S.get("collar_high") else poly([(50, 50), (63, 50), (65, 63), (48, 63)])
    add("neck", neck, skin, 0, "skin", tadd=np.where(Y < 56.0, 2, np.where(Y < 59, 1, 0)))
    if cape:
        add("cape", poly([(24, 52), (36, 48), (60, 48), (82, 56), (89, 96), (20, 83)]), cape, 1, "cloth", folds)
    chest_fam = S.get("chest", torso)
    add("chest", chest, chest_fam, 0, "cloth", folds)
    add("shL", shL, paul, 0, "metal" if S["pauldron"] else "cloth", folds)
    add("shR", shR, paul, 0, "metal" if S["pauldron"] else "cloth", folds)
    if S["accent_type"] == "sash":
        add("sash", cap((26, 60), (74, 96), 2.6, 3.0) & (chest | shL | shR), acc, 0, "cloth")
    elif S["accent_type"] == "trim":
        add("trim", cap((54, 57), (55, 97), 3.8, 4.8), acc, 0, "cloth")
        add("trim2", cap((54, 58), (55, 97), 1.8, 2.6), torso, 1, "cloth")
    # ---- neck, collar ----------------------------------------------------------------------------
    if S.get("collar_high"):
        cfam = S.get("chest", torso)
        add("collar_back", poly([(34, 44), (46, 46), (52, 53), (52, 61), (48, 65), (36, 65), (32, 54)]), cfam, 0, "cloth")
        add("collar_front", poly([(46, 58.5), (54, 60), (62, 58.5), (68, 60.5), (71, 66), (63, 73), (51, 73), (45, 66)]), cfam, 0, "cloth", rim=2.6)
        zz = (cap((46, 60.5), (52, 64.5), 0.75, 0.75) | cap((52, 64.5), (57, 61), 0.75, 0.75) | cap((57, 61), (62, 64.5), 0.75, 0.75) | cap((62, 64.5), (68, 61), 0.75, 0.75)
              | cap((47, 65.5), (52, 69.5), 0.65, 0.65) | cap((52, 69.5), (57, 66), 0.65, 0.65) | cap((57, 66), (62, 69.5), 0.65, 0.65) | cap((62, 69.5), (67, 65.5), 0.65, 0.65)
              | cap((57, 61), (57, 72), 0.5, 0.5))
        add("trim_zz", zz, acc, 0, "cloth", rim=1.5)
        add("gem", ell(57.5, 62.8, 1.5, 1.5), torso, 2, "cloth", rim=1.2)
    elif hs not in ("hood",):
        add("collar_back", poly([(38, 47), (48, 50), (49, 60), (41, 62), (36, 56)]), S.get("chest", torso), 1, "cloth")
    if S["accent_type"] == "scarf":
        add("scarf", ell(55, 59, 13, 4.6) | cap((62, 60), (66, 74), 3, 2), acc, 0, "cloth", folds)
    # ---- hood / hair back / tail -----------------------------------------------------------------
    if hs == "ponytail":
        add("tail", cap((37, 40), (29.5, 57), 5.2, 3.0), hair, 1, "hair", 0.25 * np.sin(Y * 0.55))
    if hs == "hood":
        hood = ell(54, 31, 24.5, 25.5) | poly([(29, 38), (79, 38), (88, 62), (22, 62)])
        add("hood", hood, torso, 0, "cloth", 0.07 * np.sin(X * 0.30 + Y * 0.14), rim=4.5)
    if hs in ("short", "ponytail", "hat"):
        add("hair_back", side_back | side_right, hair, 1, "hair")
    # ---- face and ear ----------------------------------------------------------------------------
    fh = (-0.34 * gauss(51.5, 32.5, 4.2, 2.6) - 0.30 * gauss(66.5, 34, 3.4, 2.6)         # eye sockets
          + 0.30 * gauss(61.5, 39.5, 2.4, 4.8)                                           # nose
          + 0.20 * gauss(56, 29.5, 10, 1.6)                                              # brow ridge
          + 0.16 * gauss(64, 41, 5, 4)                                                   # cheek
          + 0.26 * gauss(58.7, 52.6, 4.6, 1.9))                                          # chin plane
    jaw_band = cap((45.5, 43.5), (54.5, 54.0), 2.1, 1.6)
    add("face", face, skin, 0, "skin", fh, rim=3.6, tadd=np.where(jaw_band, 1, 0))
    add("ear", ell(40.5, 34.5, 4.6, 7.0), skin, 0 if hk else 1, "skin", -0.35 * gauss(41, 34.5, 1.6, 3.4), rim=2.4)
    # ---- hair on top -------------------------------------------------------------------------------
    if hs in ("short", "ponytail"):
        add("hair", hair_cap, hair, 0, "hair", clump, rim=4.2)
    elif hs == "hood":
        fringe = ell(54, 30, 17, 11) & (Y < hairline_y(X) + 4.5) & face
        add("hair", fringe, hair, 0, "hair", clump, rim=2.5)
    elif hs == "hat":
        add("hair", hair_cap & (Y > 17), hair, 0, "hair", clump, rim=4.0)
        brim = ell(52, 19.5, 33, 4.6) & (Y > 16.2)
        cone = cap((52, 17), (44, 9), 13, 9) | cap((44, 9), (33, 7), 9, 4.5) | cap((33, 7), (24, 14), 4.5, 1.2)
        add("brim", brim, torso, 0, "cloth", 0.10 * np.sin(X * 0.5), rim=3.0)
        add("cone", cone & (Y < 18.4), torso, 0, "cloth", 0.12 * np.sin(X * 0.35 + Y * 0.3), rim=4.0)
        add("band", (Y >= 14.2) & (Y <= 16.4) & ell(52, 15.5, 14.5, 4.5) & cone, acc, 0, "cloth")

    # ---- z-order visibility ------------------------------------------------------------------------
    owner = np.full((H, W), -1, int)
    for i, r in enumerate(regions):
        owner[r["mask"]] = i
    out = np.zeros((H, W, 4), np.uint8)
    tone = np.zeros((H, W), int)
    fam_off = {}
    for i, r in enumerate(regions):
        vis = owner == i
        if not vis.any():
            continue
        nt = n_tones(r["fam"])
        t = tone_map(vis, r["hf"], r["rim"], thresholds=r.get("thr") or thresholds_for(nt))
        if r.get("tadd") is not None:
            t = np.where(vis, t + r["tadd"], t)
        # boundary separation: top/left silhouette soft (>= shade), bottom/right deeper (>= deep)
        def nb(dx, dy):
            pad = np.pad(owner, 1, mode="edge")
            return pad[1 - dy: 1 - dy + H, 1 - dx: 1 - dx + W]
        empty_r, empty_d = nb(-1, 0) < 0, nb(0, -1) < 0
        empty_l, empty_u = nb(1, 0) < 0, nb(0, 1) < 0
        diff_r, diff_d = nb(-1, 0) != i, nb(0, -1) != i
        t = np.where(vis & (empty_l | empty_u), np.maximum(t, 2), t)
        t = np.where(vis & (diff_r | diff_d), np.maximum(t, 2), t)
        t = np.where(vis & (empty_r | empty_d), np.maximum(t, 3), t)
        lit_rim = (r["kind"] in ("metal", "hair")) & vis & (t == 1)
        step = np.clip(t + r["off"], 0, nt - 1)
        for (y, x) in zip(*np.where(vis)):
            out[y, x, :3] = col(r["fam"], step[y, x])
            out[y, x, 3] = 255
        tone[vis] = t[vis]

    # ---- features, pixel by pixel ---------------------------------------------------------------
    def px(x, y, col):
        cx, cy = int(round((x - OX) * SC)), int(round((y - OY) * SC))
        if 0 <= cx < W and 0 <= cy < H:
            out[cy, cx, :3] = col
            out[cy, cx, 3] = 255

    def line(p0, p1, col):
        c0, c1 = to_c(*p0), to_c(*p1)
        for (x, y) in g_bres(int(round(c0[0])), int(round(c0[1])), int(round(c1[0])), int(round(c1[1]))):
            if 0 <= x < W and 0 <= y < H:
                out[y, x, :3] = col
                out[y, x, 3] = 255

    def cpx(cx, cy, col):
        if 0 <= cx < W and 0 <= cy < H:
            out[cy, cx, :3] = col
            out[cy, cx, 3] = 255

    sk = lambda s: col(skin, s)
    hr = lambda s: col(hair, s)
    subtle = S.get("subtle", False)
    ex = {"near": (51.5, 32.6, 6), "far": (66.2, 34.2, 5)}
    for side, (cx_ref, cy_ref, w) in ex.items():
        cx, cy = int(round((cx_ref - OX) * SC)), int(round((cy_ref - OY) * SC))
        x0 = cx - w // 2
        if eyes in ("open", "wide", "half"):
            hgt = {"open": 3, "wide": 4, "half": 2}[eyes]
            for k in range(w - (1 if subtle else 0)):
                cpx(x0 + k, cy - 1, sk(3) if subtle else sk(4))                      # upper lid
            cpx(x0 + w, cy - 1 if side == "far" else cy, sk(4)) if side == "far" else cpx(x0 - 1, cy, sk(3))
            for r in range(hgt - 1):
                for k in range(w):
                    cpx(x0 + k, cy + r, col("ink", 1))          # white
            ix = x0 + w - 3 if side == "near" else x0 + 1
            for r in range(hgt - 1):
                cpx(ix, cy + r, col(eye_fam, 3)); cpx(ix + 1, cy + r, col(eye_fam, 2))
            cpx(ix, cy, col(eye_fam, 4)) if hgt == 2 else None
            cpx(ix, cy - (0), CREAM) if False else None
            cpx(ix + (1 if side == "near" else 0), cy, CREAM)   # catch-light
            for k in range(1, w - 1):
                cpx(x0 + k, cy + hgt - 1, sk(2))                # lower lid shade
        elif eyes == "closed":
            for k in range(w):
                cpx(x0 + k, cy, sk(4))
            for k in range(1, w - 1):
                cpx(x0 + k, cy + 1, sk(2))
        else:                                                    # happy
            for k in range(w):
                d = 1 if k in (0, w - 1) else 0
                cpx(x0 + k, cy + d, sk(4))
        # brow
        bx0, bx1 = (48.0, 56.5) if side == "near" else (63.0, 69.5)
        by = 29.6 if side == "near" else 31.2
        s_in = {"neutral": (0, 0.0), "angry": (1.6, -0.6), "sad": (-1.5, 0.6), "raised": (-2.5, -2.5)}[brows]
        (ya, yb) = (by + s_in[0], by + s_in[1]) if side == "near" else (by + s_in[1], by + s_in[0])
        if brows == "raised":
            ya = yb = by - 2.5
        if subtle:
            line((bx0, ya), (bx1, yb), sk(3))
        else:
            line((bx0, ya), (bx1, yb), hr(3))
            line((bx0, ya + 0.9), (bx1 - 1, yb + 0.9), hr(2))
    # nose tip shade and nostril
    line((58.5, 43.2), (63.0, 43.6), sk(3))
    px(58.0, 42.4, sk(2))
    for yy in (37, 38.5, 40, 41.5):
        px(66.0, yy, sk(2))                                      # bridge shade on the far side
    # mouth
    my = 49.4
    mx0, mx1 = 56.5, 61.2
    if mouth == "closed":
        line((mx0, my), (mx1, my), sk(4)); line((mx0 + 0.8, my + 1.1), (mx1 - 0.8, my + 1.1), sk(2))
    elif mouth == "smile":
        line((mx0, my - 0.9), (mx0 + 1, my), sk(4)); line((mx0 + 1, my + 0.3), (mx1 - 1, my + 0.3), sk(4)); line((mx1 - 1, my), (mx1, my - 0.9), sk(4))
        line((mx0 + 1, my + 1.3), (mx1 - 1, my + 1.3), sk(2))
    elif mouth == "frown":
        line((mx0, my + 0.9), (mx0 + 1, my), sk(4)); line((mx0 + 1, my), (mx1 - 1, my), sk(4)); line((mx1 - 1, my), (mx1, my + 0.9), sk(4))
    elif mouth == "open":
        for yy in range(3):
            for xx in range(4):
                cpx(int(round((mx0 + 0.6 - OX) * SC)) + xx, int(round((my - 0.8 - OY) * SC)) + yy, col("ink", 6))
        for xx in range(4):
            cpx(int(round((mx0 + 0.6 - OX) * SC)) + xx, int(round((my - 0.8 - OY) * SC)), col("ink", 1))
    elif mouth == "grin":
        line((mx0, my), (mx1, my), sk(4))
        for xx in range(4):
            cpx(int(round((mx0 + 0.6 - OX) * SC)) + xx, int(round((my - OY) * SC)) + 1, col("ink", 1))
    elif mouth == "small":
        line((mx0 + 1.5, my), (mx1 - 1.5, my), sk(4))
    return Image.fromarray(out, "RGBA")


def g_bres(x0, y0, x1, y1):
    pts, dx, dy = [], abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy
    return pts


if __name__ == "__main__":
    names = sys.argv[1:] or list(g.CHARS)
    tiles = []
    for n in names:
        im = build(g.CHARS[n], "neutral")
        tiles.append(im)
    sheet = Image.new("RGBA", (len(tiles) * (W + 6) + 6, H + 12), g.INK[6] + (255,))
    for i, t in enumerate(tiles):
        sheet.alpha_composite(t, (6 + i * (W + 6), 6))
    out = g.OUT / "fe_guide_test.png"
    g.save_img(g.upscale(sheet, 5), out)
    print("written", out)
