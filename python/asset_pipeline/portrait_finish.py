#!/usr/bin/env python3
"""portrait_finish.py - turn a raw SDXL pixel-art-xl candidate into a real 96x80 pixel portrait.

    python portrait_finish.py <raw.png> <out_prefix> [--colours 24] [--bg-tol 40]

Steps: detect the pixel grid the model drew and take one colour per cell -> fit to 96x80 (nearest) -> quantise to at most N colours
(own palette, no dithering) -> key the flat background to magenta by flood fill from the border -> remove isolated pixels ->
save <prefix>_96x80.png (magenta key, q100), <prefix>_4x.png (preview on a dark ground) and <prefix>_mini32.png."""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sd_xl                                   # noqa: E402  (detect_grid / grid_snap)

KEY = (255, 0, 255)
SIZE = (96, 80)


def to_lab(rgb):
    c = rgb.astype(float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def palette_lock(img, k):
    """Feature-preserving palette: farthest-point seeds on perceptual (Lab) colour so small things (iris, highlights, trim) keep
    their own colour, then a few weighted k-means passes; each swatch is the mean RGB of its members (keeps saturation)."""
    a = np.asarray(img.convert("RGB"))
    flat = a.reshape(-1, 3)
    cols, inv, cnt = np.unique(flat, axis=0, return_inverse=True, return_counts=True)
    lab = to_lab(cols)
    w = np.sqrt(cnt.astype(float))
    seeds = [int(np.argmax(cnt))]
    d = np.linalg.norm(lab - lab[seeds[0]], axis=1)
    while len(seeds) < min(k, len(cols)):
        nxt = int(np.argmax(d * (w ** 0.5)))
        seeds.append(nxt)
        d = np.minimum(d, np.linalg.norm(lab - lab[nxt], axis=1))
    cen = lab[seeds].copy()
    for _ in range(6):
        asg = np.argmin(((lab[:, None] - cen[None]) ** 2).sum(2), axis=1)
        for j in range(len(cen)):
            m = asg == j
            if m.any():
                cen[j] = (lab[m] * w[m, None]).sum(0) / w[m].sum()
    asg = np.argmin(((lab[:, None] - cen[None]) ** 2).sum(2), axis=1)
    swatch = np.zeros((len(cen), 3))
    for j in range(len(cen)):
        m = asg == j
        swatch[j] = (cols[m] * cnt[m, None]).sum(0) / max(cnt[m].sum(), 1) if m.any() else cen[j]
    out = swatch[asg][inv].reshape(a.shape)
    return Image.fromarray(np.rint(out).astype(np.uint8))


def key_background(q, bg_tol, fringe=0.6):
    a = np.asarray(q).astype(int)
    H, W = a.shape[:2]
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.array(Counter(map(tuple, border)).most_common(1)[0][0])
    near = np.abs(a - bg).sum(2) <= bg_tol
    lab, _ = ndimage.label(near)
    edge_ids = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    solid = ~np.isin(lab, list(edge_ids))
    for _ in range(3):                                   # fringe: edge pixels that are mostly background colour (area-filter blends)
        pk = np.pad(~solid, 1, constant_values=True)
        touch = solid & (pk[:-2, 1:-1] | pk[2:, 1:-1] | pk[1:-1, :-2] | pk[1:-1, 2:])
        inner = solid & ~touch
        ps = np.pad(inner, 1)
        pa = np.pad(a.astype(float), ((1, 1), (1, 1), (0, 0)))
        sm = np.zeros((H, W, 3)); sc = np.zeros((H, W))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    m = ps[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
                    sm += pa[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] * m[..., None]; sc += m
        ok = touch & (sc > 0)
        nbc = np.where(ok[..., None], sm / np.maximum(sc, 1)[..., None], 0)
        d_p = np.abs(a - bg).sum(2); d_n = np.abs(nbc - bg).sum(2)
        solid = solid & ~(ok & (d_p < fringe * d_n))
    for _ in range(3):                                   # drop isolated pixels (no 8-neighbour)
        p = np.pad(solid, 1)
        nb = sum(p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        iso = solid & (nb == 0)
        if not iso.any():
            break
        solid = solid & ~iso
    cl, nc = ndimage.label(solid, np.ones((3, 3)))        # small detached islands (leftover ground noise) go too
    if nc > 1:
        sizes = np.bincount(cl.ravel()); sizes[0] = 0
        keep = {i for i in range(1, nc + 1) if sizes[i] >= 40}
        solid = np.isin(cl, list(keep))
    out = a.copy()
    out[~solid] = KEY
    return Image.fromarray(out.astype(np.uint8)), int(len({tuple(c) for c in out[solid]}))


def finish(raw_path, colours=24, bg_tol=40, size=SIZE):
    """Detect the grid the model drew, take its native cells, fit to `size` with an area filter, lock the palette, key the ground."""
    raw = Image.open(raw_path).convert("RGB")
    a = np.asarray(raw).astype(np.float32)
    p, ox, oy = sd_xl.detect_grid(a)
    nh, nw = (a.shape[0] - oy) // p, (a.shape[1] - ox) // p
    blocks = a[oy:oy + nh * p, ox:ox + nw * p].reshape(nh, p, nw, p, 3)
    lo, hi = p // 4, p - p // 4
    cells = Image.fromarray(blocks[:, lo:hi, :, lo:hi, :].mean(axis=(1, 3)).astype(np.uint8))
    small = cells if cells.size == tuple(size) else cells.resize(size, Image.BOX)
    img, n = key_background(palette_lock(small, colours), bg_tol)
    return img, (p, ox, oy, cells.size), n


def line_pass(img, amount=0.55, thresh=34, tint=(46, 22, 36)):
    """Line definition: a pixel on the DARK side of a strong luminance boundary is pulled toward a plum-tinted darker colour, then
    snapped to the nearest EXISTING palette colour that is darker than it, so the palette does not grow. Boundaries to the keyed
    ground are skipped (the silhouette keeps its own colours). One pixel thick: only the dark neighbour of each boundary changes."""
    a = np.asarray(img).astype(float)
    H, W = a.shape[:2]
    solid = (np.asarray(img) != np.array(KEY)).any(2)
    lum = a @ np.array([0.299, 0.587, 0.114])
    pal = np.unique(np.asarray(img)[solid].reshape(-1, 3), axis=0).astype(float)
    pl = pal @ np.array([0.299, 0.587, 0.114])
    out = np.asarray(img).copy()
    # protect the face: skin-toned pixels, closed and filled so the eyes and lips inside them are covered too
    import colorsys
    prot = np.zeros((H, W), bool)
    for y in range(H):
        for x in range(W):
            if solid[y, x]:
                h, sa, v = colorsys.rgb_to_hsv(*(a[y, x] / 255.0))
                prot[y, x] = 0.02 <= h <= 0.12 and 0.2 <= sa <= 0.8 and v > 0.4
    from scipy import ndimage as ndi
    prot = ndi.binary_fill_holes(ndi.binary_closing(prot, np.ones((5, 5), bool)))
    prot = ndi.binary_dilation(prot, np.ones((3, 3), bool))
    prot[int(0.62 * H):, :] = False                       # arms and hands below the face get line definition too
    for y in range(H):
        for x in range(W):
            if not solid[y, x] or prot[y, x]:
                continue
            best = 0.0
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and solid[yy, xx]:
                    best = max(best, lum[yy, xx] - lum[y, x])
            if best < thresh:
                continue
            target = a[y, x] * (1 - amount) + np.array(tint, float) * amount * 0.8
            cand = np.nonzero(pl < lum[y, x] - 6)[0]
            if len(cand) == 0:
                continue
            j = cand[np.argmin(((pal[cand] - target) ** 2).sum(1))]
            out[y, x] = pal[j].astype(np.uint8)
    return Image.fromarray(out)


def repair(img, tint=(46, 22, 36), face_rows=0.62):
    """Outline repair. (1) Silhouette: every solid pixel touching the keyed ground that is lighter than an outline tone is snapped to
    the nearest darker palette colour, so the outline is continuous. (2) Interior noise: a pixel that matches none of its four
    neighbours while three of them agree is set to that colour (outside the face rows, where eye highlights and freckles live).
    Both snap to existing palette colours only."""
    a = np.asarray(img).copy()
    H, W = a.shape[:2]
    solid = (a != np.array(KEY)).any(2)
    lum = a.astype(float) @ np.array([0.299, 0.587, 0.114])
    pal = np.unique(a[solid].reshape(-1, 3), axis=0)
    pl = pal.astype(float) @ np.array([0.299, 0.587, 0.114])
    dark_lim = np.percentile(pl, 30)                       # at or below this counts as an outline tone already
    pk = np.pad(~solid, 1, constant_values=False)          # image border is not ground: no outline is forced on the crop edge
    edge = solid & (pk[:-2, 1:-1] | pk[2:, 1:-1] | pk[1:-1, :-2] | pk[1:-1, 2:])
    for y, x in zip(*np.nonzero(edge)):
        if lum[y, x] > dark_lim:
            target = a[y, x].astype(float) * 0.55 + np.array(tint, float) * 0.36
            cand = np.nonzero(pl <= min(lum[y, x] - 8, dark_lim))[0]          # a real outline tone, not just a bit darker
            if len(cand):
                a[y, x] = pal[cand[np.argmin(((pal[cand].astype(float) - target) ** 2).sum(1))]]
    fixed = 0
    for _ in range(2):
        for y in range(1, H - 1):
            if y < int(face_rows * H) and y > int(0.08 * H):
                continue
            for x in range(1, W - 1):
                if not solid[y, x]:
                    continue
                nb = [tuple(a[y - 1, x]), tuple(a[y + 1, x]), tuple(a[y, x - 1]), tuple(a[y, x + 1])]
                sol = [solid[y - 1, x], solid[y + 1, x], solid[y, x - 1], solid[y, x + 1]]
                if not all(sol) or tuple(a[y, x]) in nb:
                    continue
                best = max(set(nb), key=nb.count)
                if nb.count(best) >= 3:
                    a[y, x] = best; fixed += 1
    return Image.fromarray(a), fixed


def mini(img):
    """32x32 mini portrait: the head and shoulders box-filtered down, re-quantised to the same colours so it stays crisp."""
    a = np.asarray(img)
    solid = (a != np.array(KEY)).any(2)
    ys, xs = np.nonzero(solid)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    side = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) // 2, y0 + side // 2
    box = (cx - side // 2, y0, cx - side // 2 + side, y0 + side)
    canvas = Image.new("RGB", (side, side), KEY)
    canvas.paste(img.crop(box), (0, 0))
    m = canvas.resize((32, 32), Image.BOX)
    return m.quantize(colors=16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")


def main():
    raw, prefix = sys.argv[1], sys.argv[2]
    colours = int(sys.argv[sys.argv.index("--colours") + 1]) if "--colours" in sys.argv else 24
    tol = int(sys.argv[sys.argv.index("--bg-tol") + 1]) if "--bg-tol" in sys.argv else 40
    size = tuple(int(v) for v in sys.argv[sys.argv.index("--size") + 1].split("x")) if "--size" in sys.argv else SIZE
    tag = f"{size[0]}x{size[1]}"
    img, grid, n = finish(raw, colours, tol, size=size)
    if "--lines" in sys.argv:
        img = line_pass(img, float(sys.argv[sys.argv.index("--lines") + 1]))
        img, nfix = repair(img)
    save_png(img, f"{prefix}_{tag}.png")
    def rgba(im):
        a = np.asarray(im); al = (a != np.array(KEY)).any(2).astype(np.uint8) * 255
        return np.dstack([a, al])
    np.save(f"{prefix}_{tag}_rgba.npy", rgba(img))
    hi, _, nh = finish(raw, colours + 8, tol, size=grid[3])       # the model's native cell grid, kept as a hi-res version
    if "--lines" in sys.argv:
        hi = line_pass(hi, float(sys.argv[sys.argv.index("--lines") + 1]))
        hi, _ = repair(hi)
    save_png(hi, f"{prefix}_native.png")
    np.save(f"{prefix}_native_rgba.npy", rgba(hi))
    bg = Image.new("RGB", size, (62, 54, 80))
    arr = np.asarray(img)
    m = (arr != np.array(KEY)).any(2)
    big = Image.fromarray(np.where(m[..., None], arr, np.array((62, 54, 80))).astype(np.uint8)).resize((size[0] * 4, size[1] * 4), Image.NEAREST)
    save_png(big, f"{prefix}_4x.png")
    save_png(mini(img), f"{prefix}_mini32.png")
    print(f"{raw}: grid {grid}, {n} colours -> {prefix}_{tag}.png")


if __name__ == "__main__":
    main()
