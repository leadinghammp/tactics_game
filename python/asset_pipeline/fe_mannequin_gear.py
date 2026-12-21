#!/usr/bin/env python3
"""fe_mannequin_gear.py - headgear on the painted head, stray-pixel cleanup, and the extended clip painter.

Headgear is anchored to the head box of each frame (so it follows the template head through every pose) and drawn over
the painted head. Overlay edges get the plum outline. Every painted frame then goes through the stray-pixel check:
an opaque pixel with no opaque neighbour (8-connected) is removed, and the count is reported.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_mannequin as mq          # noqa: E402

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
STATS = {"removed": 0, "frames": 0}
HOOKS = []          # extension modules append fn(px, L, ctx, spec) -> px (wings, mounts)


# ================================================================================================ stray pixels
def isolated(alpha):
    """Boolean mask of opaque pixels that have no opaque 8-neighbour."""
    a = alpha > 0
    pad = np.pad(a, 1)
    n = np.zeros(a.shape, int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                n += pad[1 + dy:1 + dy + a.shape[0], 1 + dx:1 + dx + a.shape[1]]
    return a & (n == 0)


def count_strays(img):
    return int(isolated(np.asarray(img.convert("RGBA"))[..., 3]).sum())


def remove_strays(img):
    a = np.asarray(img.convert("RGBA")).copy()
    total = 0
    for _ in range(4):
        iso = isolated(a[..., 3])
        k = int(iso.sum())
        if not k:
            break
        a[iso] = 0
        total += k
    STATS["removed"] += total
    STATS["frames"] += 1
    return Image.fromarray(a)


def clean_labels(L):
    L = L.copy()
    for _ in range(3):
        iso = isolated(L)
        if not iso.any():
            break
        L[iso] = 0
    return L


# ================================================================================================ crisp outline on painted pixels
OUTLINE = ("O", "OC")


def crisp_px(px):
    """Pixel-perfect outline on the painted pixels: remove staircase corners and doubled lines so every outline is one pixel
    thick and stays connected. A removed pixel is dropped if it faced empty space, or takes the colour of the fill next to it."""
    def is_o(x, y):
        v = px.get((x, y))
        return v is not None and v[0] in OUTLINE
    for _ in range(3):
        changed = False
        for (x, y) in sorted([k for k, v in px.items() if v[0] in OUTLINE], key=lambda k: (k[1], k[0])):
            if not is_o(x, y):
                continue
            up, dn, lf, rt = is_o(x, y - 1), is_o(x, y + 1), is_o(x - 1, y), is_o(x + 1, y)
            remove = (up + dn + lf + rt == 2) and (up or dn) and (lf or rt)
            if not remove:
                for dy, dx in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
                    if is_o(x + dx, y + dy) and is_o(x + dx, y + dy + 1) and is_o(x + dx + 1, y + dy) and is_o(x + dx + 1, y + dy + 1):
                        remove = True
                        break
            if not remove:
                continue
            nb = [px.get((x, y - 1)), px.get((x, y + 1)), px.get((x - 1, y)), px.get((x + 1, y))]
            if any(v is None for v in nb):
                del px[(x, y)]
            else:
                fills = [v for v in nb if v[0] not in OUTLINE and v[0] != "Z"]
                if not fills:
                    continue
                px[(x, y)] = fills[0]
            changed = True
        if not changed:
            break
    return px


# ================================================================================================ headgear
def headgear(style, box):
    x0, y0, x1, y1, mx, my = box
    W = x1 - x0 + 1
    px = {}

    def put(x, y, slot, tone):
        px[(int(x), int(y))] = (slot, tone)

    def row(y, xa, xb, slot, tl=0, tm=1, tr=2, edge=2):
        for x in range(xa, xb + 1):
            put(x, y, slot, tl if x < xa + edge else (tr if x > xb - edge else tm))

    if style == "wizard":
        row(y0 + 1, x0 - 3, x1 + 3, "C", 0, 1, 1, 3)
        row(y0 + 2, x0 - 2, x1 + 2, "C", 2, 2, 2)
        row(y0, x0 - 1, x1 + 1, "T", 1, 1, 1)
        for k in range(1, 11):
            cx = x0 + W // 2 - int(k * 0.5) - (1 if k > 7 else 0)
            half = max(0, 4 - k // 3)
            row(y0 - k, cx - half, cx + half, "C", 0, 1, 2, 2 if half > 1 else 1)
    elif style in ("helm", "horned", "plume"):
        row(y0 - 1, x0 + 1, x1 - 1, "M", 0, 0, 1)
        row(y0, x0, x1, "M", 0, 1, 2)
        row(y0 + 1, x0, x1, "M", 0, 1, 2)
        row(y0 + 2, x0, x1 - 1, "M", 1, 2, 2)
        row(y0 + 3, x0 - 1, x1 + 2, "M", 2, 2, 2)
        for k in range(1, 4):
            put(x1 - 2, y0 + 3 + k, "M", 1)               # nose guard
        if style == "horned":
            for (dx, dy) in ((0, -1), (-1, -2), (-2, -3), (-2, -4), (-1, -5)):
                put(x0 + dx, y0 + dy, "T", 0)
            for (dx, dy) in ((0, -1), (1, -2), (2, -3), (2, -4), (1, -5)):
                put(x1 + dx, y0 + dy, "T", 1)
        if style == "plume":
            row(y0 - 2, x0 + 1, x1 - 1, "C", 0, 1, 2)
            row(y0 - 3, x0 + 2, x1 - 2, "C", 0, 1, 2)
            for k in range(5):
                put(x0 - 1 - k, y0 - 2 + k // 2, "C", 1 if k < 3 else 2)
                put(x0 - 1 - k, y0 - 1 + k // 2, "C", 2)
    elif style == "hood":
        for y in range(y0 - 1, y0 + 4):
            row(y, x0 - 1, x1 - (1 if y >= y0 + 2 else 0), "C", 0, 1, 2)
        for k in range(0, 12):
            xa = x0 - 2 - k // 4
            row(y0 + 2 + k, xa, x0 + 1, "C", 0 if k < 8 else 1, 1, 2, 1)
    elif style == "wide":
        row(y0 + 1, x0 - 5, x1 + 5, "C", 0, 1, 1, 3)
        row(y0 + 2, x0 - 4, x1 + 4, "C", 2, 2, 2)
        for y in range(y0 - 3, y0 + 1):
            row(y, x0 + 1, x1 - 1, "C", 0, 1, 2, 1)
        row(y0, x0 + 1, x1 - 1, "T", 1, 1, 1)
    elif style == "band":
        row(y0 + 2, x0, x1 - 1, "C", 0, 1, 2, 1)
        for (dx, dy, tn) in ((-1, 2, 1), (-2, 3, 1), (-3, 3, 2), (-3, 4, 2), (-4, 4, 2)):
            put(x0 + dx, y0 + dy, "C", tn)
    elif style == "crown":
        row(y0, x0, x1, "T", 0, 1, 2, 2)
        row(y0 - 1, x0, x1, "T", 1, 1, 2, 1)
        for cx, h in ((x0, 3), (x0 + 2, 4), (x0 + W // 2, 5), (x1 - 2, 4), (x1, 3)):
            for k in range(2, h + 1):
                put(cx, y0 - k, "T", 0 if k >= h - 1 else 1)
        put(x0 + W // 2, y0, "C", 0)
        put(x0 + 2, y0, "E", 1)
        put(x1 - 2, y0, "E", 1)
    elif style == "cap":
        row(y0 - 1, x0 + 1, x1 - 1, "C", 0, 1, 2)
        row(y0, x0, x1, "C", 0, 1, 2)
        row(y0 + 1, x0, x1 + 1, "C", 1, 2, 2)
        # a feather plume: a thick tapering curve that starts on the cap's back edge, so it stays attached and keeps a coloured core
        pts = [(x0 + 1, y0 - 1), (x0 - 1, y0 - 3), (x0 - 3, y0 - 4), (x0 - 5, y0 - 4), (x0 - 7, y0 - 3), (x0 - 8, y0 - 1)]
        rad = [1.5, 1.6, 1.5, 1.3, 1.1, 0.9]
        for (ax, ay), (bx, by), r0, r1 in zip(pts, pts[1:], rad, rad[1:]):
            for t in range(9):
                u = t / 8.0
                cx_, cy_, r = ax + (bx - ax) * u, ay + (by - ay) * u, r0 + (r1 - r0) * u
                for yy in range(int(cy_ - 2), int(cy_ + 3)):
                    for xx in range(int(cx_ - 2), int(cx_ + 3)):
                        if (xx - cx_) ** 2 + (yy - cy_) ** 2 <= r * r and (xx, yy) not in px:
                            put(xx, yy, "H", 0 if yy <= cy_ else 2)
    return px


def apply_gear(px, ctx, spec):
    hg = spec.get("headgear")
    box = ctx.get("_head_box")
    if hg and box:
        hp = headgear(hg, box)
        for k, v in hp.items():
            px[k] = v
        for (x, y) in hp:
            slot, _ = px[(x, y)]
            if any((x + dx, y + dy) not in px for dx, dy in N4):
                px[(x, y)] = ("OC", 0) if slot == "M" else ("O", 0)
    return px


# ================================================================================================ bow draw
def bow_hook(px, L, ctx, spec):
    """Bow template held at the near hand, aimed along the forearm; the string runs from its tip anchors to the far hand."""
    meta = mq.STYLE_META.get(ctx["clip"])
    if spec.get("weapon") != "bow" or not (ctx["clip"] == "shoot" or (meta and meta.get("bow"))):
        return px
    import fe_weapons as fw
    hand, masks, fore = ctx.get("_hand"), ctx.get("_masks"), ctx.get("_fore")
    if hand is None or masks is None:
        return px
    i = ctx["idx"]
    ang = math.degrees(math.atan2(fore[1], fore[0]))
    ang = 0.0 if abs(ang) > 12 else ang           # a bow is held upright with the arrow level
    sc = spec.get("wscale", mq.WSCALE.get(str(spec.get("body", "standard")).split("__")[0], 1.0))
    bl, an = fw.place("bow", hand, ang, sc)
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    top, bot, nock = an["tip_top"], an["tip_bot"], an["nock"]
    # far hand: the distal end of the far arm
    ys, xs = np.nonzero(masks["arm_f"])
    ty, tx = np.nonzero(masks["torso"])
    sh = (tx.mean(), ty.min())
    far = (hand[0] - 7 * ux, hand[1] - 7 * uy)
    if len(xs):
        d = np.hypot(xs - sh[0], ys - sh[1])
        far = (float(xs[d.argmax()]), float(ys[d.argmax()]))
    state = meta["bow"][i] if (meta and meta.get("bow")) else {1: "draw", 2: "draw", 3: "release"}.get(i, "ready")
    drawn = state in ("draw", "hold")
    released = state == "release"
    seg = mq.Part()
    if drawn:
        seg.line([(int(round(top[0])), int(round(top[1]))), (int(round(far[0])), int(round(far[1])))], "W", 0)
        seg.line([(int(round(far[0])), int(round(far[1]))), (int(round(bot[0])), int(round(bot[1])))], "W", 0)
        seg.line([(int(round(far[0] + ux)), int(round(far[1] + uy))), (int(round(hand[0] + 9 * ux)), int(round(hand[1] + 9 * uy)))], "M", 1)
        seg.put(int(round(hand[0] + 10 * ux)), int(round(hand[1] + 10 * uy)), "M", 0)
    elif released:
        seg.line([(int(round(top[0])), int(round(top[1]))), (int(round(bot[0])), int(round(bot[1])))], "W", 0)
        a0 = (hand[0] + 13 * ux, hand[1] + 13 * uy)
        a1 = (hand[0] + 23 * ux, hand[1] + 23 * uy)
        seg.line([(int(round(a0[0])), int(round(a0[1]))), (int(round(a1[0])), int(round(a1[1])))], "M", 1)
    else:
        seg.line([(int(round(top[0])), int(round(top[1]))), (int(round(bot[0])), int(round(bot[1])))], "W", 0)
    steel = {k: v for k, v in bl.px.items()}
    bl.outline()
    for k, v in list(bl.px.items()):
        if k in steel and v[0] == "B" and v[1] > 2:
            pass
    for k, v in bl.px.items():
        px[k] = v
    for k, v in seg.px.items():
        if 0 <= k[0] < mq.CELL and 0 <= k[1] < mq.CELL:
            px[k] = v
    return px


# ================================================================================================ extended clip painter
def paint_clip_ext(spec, clip, n, exprs=None, variant=None):
    variant = variant or spec.get("body", "standard")
    pal = mq.shifted_palette(spec["P"])
    arrs = mq.clip_arrays(variant, clip, n)
    cs = mq.torso_centres([(a[0], None) for a in arrs])
    frames = []
    for i, (L, mint, marker) in enumerate(arrs):
        prev = cs[i - 1] if (i > 0 or clip in mq.LOOPS) else cs[min(1, n - 1)]
        cur = cs[i]
        vx, vy = cur[0] - prev[0], cur[1] - prev[1]
        if i == 0 and clip not in mq.LOOPS:
            vx, vy = -vx, -vy
        phase = (2 * math.pi * i / n) if clip in mq.LOOPS else i * 0.9
        ctx = dict(clip=clip, idx=i, n=n, vel=(vx, vy), phase=phase, expr=(exprs[i] if exprs else None))
        ctx["shadow"] = not (spec.get("wings") or spec.get("mount"))
        px = mq.paint_frame(L, mint, marker, spec, pal, ctx)
        px = apply_gear(px, ctx, spec)
        for hook in HOOKS:
            px = hook(px, L, ctx, spec)
        px = crisp_px(px)
        frames.append(remove_strays(mq.to_image(px, pal)))
    return frames


HOOKS.append(bow_hook)


def install():
    mq.paint_clip = paint_clip_ext


install()
