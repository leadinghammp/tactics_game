#!/usr/bin/env python3
"""puppet_restack.py - apply the puppet's limb ordering to a painted generation pass.

The painting (puppet_paint.py) is cut back into the puppet's parts using the puppet's own rest-pose masks:
  * each part's texture = the painted pixels where that part is VISIBLE at rest; the parts of it hidden behind other parts are filled from its
    nearest visible painted pixels (if a part is fully hidden, it is shaded from its material and snapped to the painted palette);
  * for any pose, each part is moved with the affine fitted from its rest geometry to its pose geometry (same construction, same vertices),
    sampled back into its texture, and drawn in the puppet's depth order (z);
  * painted pixels that fall outside every puppet part are dropped, so limbs sit exactly where the puppet puts them;
  * the silhouette edge is re-outlined in each pixel's own darkest palette tone, then a ground shadow is added.

    python puppet_restack.py <paint_dir> <out_dir> [char:seed ...]     (default: every <char>_<seed>_64.npy found)
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import cast_puppets2 as cp

N4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])
KEEP_PUPPET = {"chest ridge", "bodice lacing", "mantle clasp", "tunic laces", "neck", "eye", "dagger", "dagger guard", "arrow head", "lapel", "buckle hi", "buckle lo"}   # tiny marks and small blades keep the puppet colour


def geom_pts(p):
    if p.kind == "poly":
        return np.array(p.geo, float)
    if p.kind == "ellipse":
        (cx, cy), rx, ry = p.geo
        return np.array([(cx, cy), (cx + rx, cy), (cx, cy + ry)], float)
    return np.array(p.geo, float)


def fit_affine(src, dst):
    """2x3 affine mapping src -> dst (least squares); falls back to a translation when the points are degenerate."""
    if len(src) != len(dst) or len(src) < 3:
        t = dst.mean(0) - src.mean(0)
        return np.array([[1, 0, t[0]], [0, 1, t[1]]], float)
    A = np.hstack([src, np.ones((len(src), 1))])
    M, res, rank, _ = np.linalg.lstsq(A, dst, rcond=None)
    if rank < 3:
        t = dst.mean(0) - src.mean(0)
        return np.array([[1, 0, t[0]], [0, 1, t[1]]], float)
    return M.T


def snap(cols, pal):
    d = ((cols[:, None, :].astype(float) - pal[None, :, :].astype(float)) ** 2).sum(-1)
    return pal[d.argmin(1)]


def ramp(col):
    """Hue-shifted ramp (anti-pattern: grey shadows = the base colour multiplied darker). Shadows lean red and saturate, highlights lean
    yellow and desaturate - the way the painted faces already do."""
    import colorsys
    r, g, b = [max(0.0, min(1.0, v / 255)) for v in col]
    h, s_, v = colorsys.rgb_to_hsv(r, g, b)
    def mk(dh, ds, dv):
        rr, gg, bb = colorsys.hsv_to_rgb((h + dh / 360) % 1.0, max(0, min(1, s_ * ds)), max(0, min(1, v * dv)))
        return np.array([rr * 255, gg * 255, bb * 255])
    return {"hi": mk(+8, 0.82, 1.14), "mid": np.array(col, float), "sh": mk(-12, 1.14, 0.74), "dk": mk(-20, 1.22, 0.46)}


def shade_part(pup, p, m):
    """The puppet's own three-tone shading for one part (used only when the painting shows none of it)."""
    t = ramp(pup.palette[p.mat])
    lx, ly = cp.LIGHT
    lit = m & ~cp.sample(m, int(round(lx * 1.6)), int(round(ly * 1.6)))
    shd = m & ~cp.sample(m, int(round(-lx * 2.2)), int(round(-ly * 2.2)))
    col = np.zeros((64, 64, 3)); col[:] = t["mid"]
    col[shd] = t["sh"]; col[lit & ~shd] = t["hi"]
    return col


def despeckle(rgb, region, passes=2, nbr=None):
    """No stray single pixels: a pixel whose colour matches none of its 8 neighbours takes the neighbours' most common colour
    (only inside `region`, so outlines at the silhouette edge and strings are untouched)."""
    rgb = rgb.copy()
    nbr = region if nbr is None else nbr                            # which pixels count as neighbours (may be wider than the editable region)
    key = lambda c: (int(c[0]) << 16) | (int(c[1]) << 8) | int(c[2])
    for _ in range(passes):
        changed = 0
        codes = (rgb[..., 0].astype(np.int64) << 16) | (rgb[..., 1].astype(np.int64) << 8) | rgb[..., 2]
        for y in range(1, 63):
            for x in range(1, 63):
                if not region[y, x]:
                    continue
                nb = [codes[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and nbr[y + dy, x + dx]]
                if len(nb) >= 6 and codes[y, x] not in nb:
                    vals, cnt = np.unique(nb, return_counts=True)
                    c = int(vals[cnt.argmax()])
                    rgb[y, x] = ((c >> 16) & 255, (c >> 8) & 255, c & 255)
                    changed += 1
        if not changed:
            break
    return rgb


def unique_names(parts):
    seen, out = {}, []
    for q in parts:
        seen[q.name] = seen.get(q.name, 0) + 1
        out.append(q.name if seen[q.name] == 1 else f"{q.name}#{seen[q.name]}")
    return out


def face_skin(pup, order, masks, owner, painted, al):
    """Median painted colour of the visible face pixels that are close to skin (the painting may shift the skin tone)."""
    i = next(k for k, q in enumerate(order) if q.name == "face")
    vis = (owner == i) & al
    px = painted[..., :3][vis].astype(float)
    ref = np.array(pup.palette["skin"], float)
    near = px[np.sqrt(((px - ref) ** 2).sum(-1)) < 80]
    if len(near) < 4:
        return pup.palette["skin"]
    L = near @ np.array([0.299, 0.587, 0.114])
    upper = near[L >= np.median(L)]                                # lit half of the face = the base tone
    return tuple(np.median(upper, 0))


def textures(pup, painted):
    """Cut the painting into per-part textures in the REST pose."""
    al = painted[..., 3] > 0
    pal = np.unique(painted[..., :3][al].reshape(-1, 3), axis=0)
    order = cp.zsorted(pup, pup.rest)
    names = unique_names(order)
    masks = [cp.mask_of(q) for q in order]
    owner = np.full((64, 64), -1, int)
    for i, m in enumerate(masks):
        owner[m] = i
    tex = {}
    for i, (q, nm, m) in enumerate(zip(order, names, masks)):
        if q.kind == "line" or not m.any():
            continue
        vis = (owner == i) & al
        t = np.zeros((64, 64, 3), np.uint8)
        bare_skin = q.mat == "skin" and q.name not in ("face", "face ear")          # hands/neck: the painter put costume colours on them
        if bare_skin or q.name in KEEP_PUPPET or q.name.startswith(("eye", "brow", "mouth", "scarf", "near palm", "wrap ")):                       # tiny marks keep the puppet's own colour (the painting may put skin there)
            t[m] = shade_part(pup, q, m)[m].astype(np.uint8)     # puppet's own tones, NOT snapped: a palette without greys turned blades skin-coloured
            if q.mat == "skin" and q.name != "neck":              # hands: painted face skin, flat mid with a lit edge (too small for 3 tones)
                tn = ramp(face_skin(pup, order, masks, owner, painted, al))
                lx, ly = cp.LIGHT
                lit = m & ~cp.sample(m, int(round(lx * 1.6)), int(round(ly * 1.6)))
                t[m] = np.clip(tn["mid"], 0, 255).astype(np.uint8)
                t[lit] = np.clip(tn["hi"], 0, 255).astype(np.uint8)
            if q.name == "neck":                                  # the neck sits under the jaw: shadow tone, mid only on the lit edge (no cream highlight)
                tn = ramp(face_skin(pup, order, masks, owner, painted, al))       # tones of the PAINTED face skin, not the puppet palette
                hi = (t[..., 0] == np.clip(tn["hi"], 0, 255).astype(np.uint8)[0]) & m
                t[m] = np.clip(tn["sh"], 0, 255).astype(np.uint8)
                t[hi] = np.clip(tn["mid"], 0, 255).astype(np.uint8)
            src = "puppet colour"
        elif (vis & ndi.binary_erosion(al, N4, border_value=0)).sum() >= 3:
            src_px = vis & ndi.binary_erosion(al, N4, border_value=0)          # fill from the painting's interior, never its dark outline
            _, (iy, ix) = ndi.distance_transform_edt(~src_px, return_indices=True)
            t[m] = painted[..., :3][iy[m], ix[m]]
            t[vis] = painted[..., :3][vis]                                        # visible pixels keep their own paint (outline included)
            src = "painted"
        else:
            sh = shade_part(pup, q, m)
            t[m] = snap(sh[m].astype(np.uint8), pal)
            src = "shaded (hidden at rest)"
        tex[nm] = dict(tex=t, mask=m, pts=geom_pts(q), src=src, vis=int(vis.sum()))
    return tex, pal


def restack(pup, pose, tex, pal):
    order = cp.zsorted(pup, pose)
    names = unique_names(order)
    rgb = np.zeros((64, 64, 3), np.uint8)
    al = np.zeros((64, 64), bool)
    yy, xx = np.mgrid[0:64, 0:64]
    lines = np.zeros((64, 64), bool)                                # strings and arrows keep their colour (a 1-px line is all edge)
    skin_px = np.zeros((64, 64), bool)                              # bare skin parts (hands): outline in their own darker tone, not palette-snapped
    elem_map = np.full((64, 64), "", dtype=object)
    for q, nm in zip(order, names):
        m = cp.mask_of(q)
        if not m.any():
            continue
        lines &= ~m
        skin_px &= ~m
        if q.mat == "skin" and q.name not in ("face", "face ear", "neck"):
            skin_px |= m
        if q.kind == "line" or q.name in KEEP_PUPPET or q.name.startswith(("eye", "brow", "mouth", "scarf", "near palm", "wrap ")):                # lines and tiny marks (eyes) are exempt from outline and de-speckle
            lines |= m
        if q.kind == "line" or nm not in tex:
            col = np.array(pup.palette[q.mat], np.uint8) if q.kind == "line" else None    # strings/arrows keep their own muted colour
            if col is not None:
                rgb[m] = col
            else:
                sh = shade_part(pup, q, m)
                rgb[m] = snap(sh[m].astype(np.uint8), pal)
            al |= m
            continue
        T = tex[nm]
        M = fit_affine(T["pts"], geom_pts(q))                       # rest -> pose
        A, b = M[:, :2], M[:, 2]
        Ai = np.linalg.inv(A) if abs(np.linalg.det(A)) > 1e-6 else np.eye(2)
        dst = np.stack([xx[m] + 0.5, yy[m] + 0.5], 1)
        src = (dst - b) @ Ai.T
        sx = np.clip(np.floor(src[:, 0]).astype(int), 0, 63)
        sy = np.clip(np.floor(src[:, 1]).astype(int), 0, 63)
        inside = T["mask"][sy, sx]
        if not inside.all():                                        # sample outside the rest shape: use the nearest texel of the part
            _, (iy, ix) = ndi.distance_transform_edt(~T["mask"], return_indices=True)
            sy2, sx2 = iy[sy, sx], ix[sy, sx]
            sy = np.where(inside, sy, sy2); sx = np.where(inside, sx, sx2)
        rgb[m] = T["tex"][sy, sx]
        # soft separation: where this part's edge lies over a DIFFERENT element, darken that edge one step (keeps crossing limbs readable)
        edge = m & ~ndi.binary_erosion(m, N4, border_value=0)
        over = edge & al & (elem_map != q.elem) & (elem_map != "")
        if over.any():
            if q.mat == "skin" and q.name not in ("face", "face ear", "neck"):     # small hands: lighter separation in their own colour
                ys_, xs_ = np.nonzero(over)
                for y_, x_ in zip(ys_, xs_):                                 # hue-shifted step, not a grey multiply
                    rgb[y_, x_] = np.clip(ramp(tuple(int(v) for v in rgb[y_, x_]))["sh"] * 1.08, 0, 255).astype(np.uint8)
            else:
                rgb[over] = snap((rgb[over].astype(float) * 0.7).astype(np.uint8), pal)
        elem_map[m] = q.elem
        al |= m
    # silhouette outline in each pixel's own darkest tone, snapped to the palette
    edge = al & ~ndi.binary_erosion(al, N4, border_value=0) & ~lines
    if edge.any():
        before = rgb.copy()
        rgb[edge] = snap((rgb[edge].astype(float) * 0.45).astype(np.uint8), pal)
        se = edge & skin_px
        for y_, x_ in zip(*np.nonzero(se)):
            rgb[y_, x_] = np.clip(ramp(tuple(int(v) for v in before[y_, x_]))["dk"] * 1.15, 0, 255).astype(np.uint8)
    rgb = despeckle(rgb, al & ~lines)
    out = np.zeros((64, 64, 4), np.uint8)
    out[..., :3] = rgb; out[..., 3] = al * 255
    cols = np.nonzero(al[50:59].any(0))[0]
    if len(cols):
        cx, hw = (cols.min() + cols.max()) / 2, (cols.max() - cols.min()) / 2 + 2
        sh = (((xx - cx) / hw) ** 2 + ((yy - 58.6) / 1.7) ** 2 <= 1) & ~al
        out[sh, :3] = (38, 32, 46); out[sh, 3] = 255
    return out


def to_img(a, S=6, bg=(62, 54, 80)):
    t = np.zeros((64, 64, 3), np.uint8); t[:] = bg
    m = a[..., 3] > 0; t[m] = a[..., :3][m]
    return Image.fromarray(t).resize((64 * S, 64 * S), Image.NEAREST)


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    pups = {p.name: p for p in cp.CAST}
    jobs = [tuple(a.split(":")) for a in sys.argv[3:]] or sorted({re.match(r"(\w+?)_(\d+)_64\.npy", f.name).groups() for f in src.glob("*_64.npy")})
    rows, S = [], 6
    for ch, sd in jobs:
        pup = pups[ch]
        painted = np.load(src / f"{ch}_{sd}_64.npy")
        tex, pal = textures(pup, painted)
        rest, key = restack(pup, pup.rest, tex, pal), restack(pup, pup.key, tex, pal)
        np.save(out / f"{ch}_{sd}_rest.npy", rest); np.save(out / f"{ch}_{sd}_key.npy", key)
        hidden = [n for n, t in tex.items() if t["src"] != "painted"]
        print(f"{ch} {sd}: {len(tex)} parts, palette {len(pal)}, shaded-only parts: {hidden or 'none'}")
        guide = cp.render(pup, pup.rest)[0]
        row = [to_img(guide, S), to_img(painted, S), to_img(rest, S), to_img(key, S)]
        lab = Image.new("RGB", (4 * (64 * S + 8), 18), (20, 20, 20))
        ImageDraw.Draw(lab).text((4, 3), f"{ch} seed {sd}:  puppet | painted pass | re-stacked rest | re-stacked key", fill=(255, 255, 255))
        r = Image.new("RGB", (4 * (64 * S + 8), 64 * S + 18), (14, 14, 14))
        r.paste(lab, (0, 0))
        for k, im in enumerate(row):
            r.paste(im, (k * (64 * S + 8), 18))
        rows.append(r)
    sheet = Image.new("RGB", (rows[0].width, sum(r.height + 6 for r in rows)), (14, 14, 14))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height + 6
    save_png(sheet, out / "restack_sheet.png")


if __name__ == "__main__":
    main()
