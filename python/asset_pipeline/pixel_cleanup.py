#!/usr/bin/env python3
"""Clean-up pass that turns a quantised diffusion image into crisp pixel art.

Works on an RGBA array whose colours all belong to the master palette, so every pixel is known as
(family, step). Steps, in order:
  1. mode filter      - 3x3 majority vote on palette indices flattens noise into solid clusters
  2. island removal   - connected regions smaller than `min_island` merge into their dominant neighbour
  3. step ordering    - inside one family a pixel may not be lighter than the pixel above-left of it by
                        more than one step unless it is a rim highlight (kills salt noise in shading)
  4. outline law      - silhouette pixels on the bottom/right get the family's darkest step; the lit
                        top-left edge keeps its tone; family boundaries get a line on the darker side
  5. selective AA     - at stair-step corners between step s and s+2 of one family, the corner pixel
                        becomes s+1 (the classic hand-placed anti-aliasing pixel)
  6. feature overlay  - crisp eyes / brows / nose / mouth from the programmatic layer are stamped last
"""
from __future__ import annotations

from collections import deque

import numpy as np

import house_style_gen as g


def palette_tables():
    cols, fam, step = [], [], []
    for f, ramp in g.PAL.items():
        for i in range(len(ramp)):
            cols.append(g.C(f, i))
            fam.append(f)
            step.append(i)
    return np.array(cols, dtype=np.int32), fam, step


COLS, FAM, STEP = palette_tables()
COL_INDEX = {tuple(c): i for i, c in enumerate(COLS.tolist())}
FAM_ID = {f: i for i, f in enumerate(dict.fromkeys(FAM))}
FAM_ARR = np.array([FAM_ID[f] for f in FAM])
STEP_ARR = np.array(STEP)
FAM_LEN = {f: len(r) for f, r in g.PAL.items()}


def to_index(rgb):
    """(h,w,3) palette colours -> (h,w) palette indices (nearest for any stray colour)."""
    h, w, _ = rgb.shape
    flat = rgb.reshape(-1, 3).astype(np.int32)
    d = ((flat[:, None, :] - COLS[None, :, :]) ** 2).sum(-1)
    return d.argmin(1).reshape(h, w)


def index_of(fam, step):
    return COL_INDEX[tuple(g.C(fam, step))]


def mode_filter(idx, alpha, passes=1):
    h, w = idx.shape
    out = idx.copy()
    for _ in range(passes):
        src = out.copy()
        for y in range(h):
            for x in range(w):
                if not alpha[y, x]:
                    continue
                votes = {}
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < h and 0 <= xx < w and alpha[yy, xx]:
                            v = src[yy, xx]
                            votes[v] = votes.get(v, 0) + (2 if (dy, dx) == (0, 0) else 1)
                out[y, x] = max(votes, key=votes.get)
    return out


def remove_islands(idx, alpha, min_island=4):
    h, w = idx.shape
    seen = np.zeros((h, w), bool)
    out = idx.copy()
    for y in range(h):
        for x in range(w):
            if seen[y, x] or not alpha[y, x]:
                continue
            v = out[y, x]
            comp, border = [], {}
            dq = deque([(y, x)])
            seen[y, x] = True
            while dq:
                cy, cx = dq.popleft()
                comp.append((cy, cx))
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < h and 0 <= nx < w and alpha[ny, nx]:
                        if out[ny, nx] == v and not seen[ny, nx]:
                            seen[ny, nx] = True
                            dq.append((ny, nx))
                        elif out[ny, nx] != v:
                            border[out[ny, nx]] = border.get(out[ny, nx], 0) + 1
            if len(comp) < min_island and border:
                repl = max(border, key=border.get)
                for cy, cx in comp:
                    out[cy, cx] = repl
    return out


def enforce_step_order(idx, alpha):
    """Within a family, shading should get darker toward the bottom-right. A pixel that is more than
    one step lighter than its same-family neighbour above-left is pulled back by one step."""
    h, w = idx.shape
    out = idx.copy()
    for y in range(1, h):
        for x in range(1, w):
            if not alpha[y, x]:
                continue
            i, j = out[y, x], out[y - 1, x - 1]
            if alpha[y - 1, x - 1] and FAM_ARR[i] == FAM_ARR[j] and STEP_ARR[j] - STEP_ARR[i] >= 2 and STEP_ARR[i] > 0:
                f = FAM[i]
                out[y, x] = index_of(f, STEP_ARR[j] - 1)
    return out


def outline_law(idx, alpha, line_shift=2, sil_shift=3):
    """Dark line on the shadow side only. Silhouette: bottom/right edge pixels take the darkest step of
    their family. Family boundaries: the pixel on the darker side takes its family's step + line_shift."""
    h, w = idx.shape
    out = idx.copy()
    lum = np.array([0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] for c in COLS])
    for y in range(h):
        for x in range(w):
            if not alpha[y, x]:
                continue
            i = idx[y, x]
            f = FAM[i]
            right = alpha[y, x + 1] if x + 1 < w else False
            down = alpha[y + 1, x] if y + 1 < h else False
            if not right or not down:
                out[y, x] = index_of(f, min(FAM_LEN[f] - 1, max(STEP_ARR[i], 1) + sil_shift - 1))
                continue
            for ny, nx in ((y, x + 1), (y + 1, x)):
                j = idx[ny, nx]
                if FAM_ARR[j] != FAM_ARR[i] and lum[i] <= lum[j] + 10 and STEP_ARR[i] >= 1:
                    out[y, x] = index_of(f, min(FAM_LEN[f] - 1, STEP_ARR[i] + line_shift - 1))
                    break
    return out


def selective_aa(idx, alpha):
    """Hand-placed AA: at a stair corner inside one family where a pixel of step s has a horizontal and a
    vertical neighbour of step s-2 (or lighter), set it to s-1."""
    h, w = idx.shape
    out = idx.copy()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not alpha[y, x]:
                continue
            i = idx[y, x]
            fid, s = FAM_ARR[i], STEP_ARR[i]
            if s < 2:
                continue
            hz = [idx[y, x - 1], idx[y, x + 1]]
            vt = [idx[y - 1, x], idx[y + 1, x]]
            def lighter(j):
                return alpha[y, x] and FAM_ARR[j] == fid and STEP_ARR[j] <= s - 2
            if any(lighter(j) for j in hz) and any(lighter(j) for j in vt):
                out[y, x] = index_of(FAM[i], s - 1)
    return out


def cleanup(rgba: np.ndarray, min_island=4, mode_passes=1, do_outline=True, do_aa=True, do_order=True):
    alpha = rgba[..., 3] > 0
    idx = to_index(rgba[..., :3])
    idx = mode_filter(idx, alpha, mode_passes)
    idx = remove_islands(idx, alpha, min_island)
    if do_order:
        idx = enforce_step_order(idx, alpha)
    if do_outline:
        idx = outline_law(idx, alpha)
    if do_aa:
        idx = selective_aa(idx, alpha)
    out = rgba.copy()
    out[..., :3] = COLS[idx].astype(np.uint8)
    out[..., 3] = np.where(alpha, 255, 0)
    return out


def stamp(rgba: np.ndarray, layer_img):
    """Composite a crisp feature layer (RGBA PIL image, same size) on top."""
    lay = np.asarray(layer_img.convert("RGBA"))
    m = lay[..., 3] > 0
    out = rgba.copy()
    out[m, :3] = lay[m, :3]
    out[m, 3] = 255
    return out


# ------------------------------------------------------------------ feature layers from the generator
FACE_RIDS = ("eyeW", "iris", "pupil", "brow", "mouth", "teeth")


def face_layer_portrait(S, emo_name="neutral"):
    """Eyes, brows, nose and mouth of the programmatic bust, nothing else (80x96)."""
    from PIL import Image
    d = g.Doll(96, 96)
    g.draw_bust(d, S, g.EMOTIONS[emo_name])
    keep = {}
    for (x, y), v in d.g.items():
        fam, kind, rid, far = v
        in_face = 24 <= x - 8 <= 60 and 24 <= y <= 58
        if rid.startswith(FACE_RIDS) or (fam == g.FIXED and in_face):
            keep[(x, y)] = v
    d.g = keep
    return g.render(d, "portrait").crop((8, 0, 88, 96))


def face_layer_battle(S, pose):
    d = g.Doll(64, 64)
    b = g.build_for(S, "battle")
    J = g.skeleton(b, pose, 64, 4, "down")
    g.draw_mannequin(d, b, J, S, "down", "battle", pose)
    top = int(round(J["headc"][1] - b["head_h"] / 2))
    keep = {k: v for k, v in d.g.items() if v[2].startswith(("brow",)) or (v[0] == g.FIXED and top <= k[1] <= top + b["head_h"])}
    d.g = keep
    return g.render(d, "battle")
