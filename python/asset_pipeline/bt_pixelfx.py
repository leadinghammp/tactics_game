#!/usr/bin/env python3
"""bt_pixelfx.py - hit sparks and spell effects taken from frames baked by bake_fx.mjs (the pixelfx library, MIT; licence in
fx_baked/LICENSE.pixelfx), recoloured to the nearest master-palette colour and placed on the sprite canvas.

Effect tuples:  ("fxhit", dx, dy, frame)  ("fxcrit", dx, dy, frame)   at the weapon tip
                "pillar" / "thorns" / "shards" (x, stage)             on the ground, replacing the hand-drawn ones
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
BAKED = HERE / "fx_baked"
GROUND_FX = {"pillar": "smite", "thorns": "thorns", "shards": "icicles"}


@lru_cache(maxsize=None)
def index():
    return json.loads((BAKED / "index.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def master():
    cols = json.loads((HERE.parent / "graphics" / "master_palette.json").read_text(encoding="utf-8"))
    found = []

    def walk(v):
        if isinstance(v, str) and len(v) == 7 and v.startswith("#"):
            found.append(tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)))
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(cols)
    return np.array(sorted(set(found)), np.int32)


@lru_cache(maxsize=None)
def frame(name, i):
    """{(x, y): colour} relative to the effect's origin; stray single pixels dropped."""
    meta = index()[name]
    i = max(0, min(meta["frames"] - 1, i))
    a = np.array(Image.open(BAKED / f"{name}_{i}.png").convert("RGBA"))
    ys, xs = np.nonzero(a[..., 3])
    pal = master()
    cols = a[ys, xs, :3].astype(np.int32)
    near = (((cols[:, None] - pal[None]) ** 2) * np.array([2, 4, 3])).sum(2).argmin(1)
    ox, oy = meta["origin"]
    px = {(int(x) - ox, int(y) - oy): tuple(int(v) for v in pal[j]) for x, y, j in zip(xs, ys, near)}
    return {p: c for p, c in px.items() if any((p[0] + dx, p[1] + dy) in px for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)}


def paint(e, tip, origin_x, ground, width, height):
    """-> (pixels, in front of the figure) for one of the effect tuples above, kept inside the canvas and above the ground."""
    kind = e[0]
    if kind in ("fxhit", "fxcrit"):
        name = kind[2:]
        meta = index()[name]
        # the spark sits `height` above the effect's origin
        at_x, at_y = int(round(tip[0] + e[1])), int(round(tip[1] + e[2])) + meta["height"]
        px, front = frame(name, int(e[3])), True
    else:
        name = GROUND_FX[kind]
        at_x, at_y = int(round(origin_x + e[1])), ground
        px, front = frame(name, int(e[2])), kind == "shards"
        if kind == "thorns":                          # the row of thorns starts at its origin: centre it on the target,
            full = frame(name, 2)                     # but never let it come up under the caster
            left, right = min(x for x, _ in full), max(x for x, _ in full)
            at_x = max(at_x - (left + right) // 2, int(round(origin_x)) + 22 - left)
        elif kind == "pillar":
            at_x += 14                                # the shockwave ring is wide: keep it clear of the caster
    out = {(at_x + x, at_y + y): c for (x, y), c in px.items()}
    return {(x, y): c for (x, y), c in out.items() if 2 <= x < width - 2 and 2 <= y <= ground}, front
