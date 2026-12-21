#!/usr/bin/env python3
"""pc_compare.py <cast_dir> <proto_dir> <key> <row> - side-by-side prototypes of one battle row.

Rows: current painted frames, P3 = the painted frames simplified (specks folded into their cluster, highlight specks
dropped, fewer tones), P1 = pixelcore body + our details (exact master ramps), P2 = the same with smooth ramps.
Writes compare_<row>.png (9 frames, 3x) and compare_<row>.gif (every frame, the motion's own timing, 3x)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import bt_paint as pt

BG = (62, 54, 80, 255)
CELL, FLOOR_FROM_BOTTOM = 72, 12


def tone_index():
    """colour -> (ramp, step) over the master ramps (step 0 = lightest)."""
    out = {}
    for name, ramp in pt.M.items():
        for i, c in enumerate(ramp):
            out.setdefault(tuple(int(v) for v in c[:3]), (name, i, [tuple(int(v) for v in x[:3]) for x in ramp]))
    return out


def simplify(img, TI):
    """Fewer, bigger clusters: a highlight with under 2 same-colour neighbours drops a step; an interior pixel whose
    4 neighbours agree on another colour of the same material takes it (twice)."""
    a = np.array(img.convert("RGBA"))
    for y, x in zip(*np.nonzero(a[..., 3] > 0)):              # three tones a material: the two middle steps become one
        info = TI.get(tuple(int(v) for v in a[y, x, :3]))
        if info and len(info[2]) >= 4 and info[1] == 2:
            a[y, x, :3] = info[2][1]
    for _ in range(2):
        rgb, al = a[..., :3], a[..., 3] > 0
        out = a.copy()
        H, W = al.shape
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if not al[y, x]:
                    continue
                c = tuple(int(v) for v in rgb[y, x])
                info = TI.get(c)
                if not info:
                    continue
                name, i, ramp = info
                nb = [(y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)]
                if not all(al[q] for q in nb):
                    continue                                   # the outline stays as drawn
                cols = [tuple(int(v) for v in rgb[q]) for q in nb]
                same = sum(1 for q in cols if q == c)
                if i == 0 and same < 2 and len(ramp) > 1:
                    out[y, x, :3] = ramp[1]
                    continue
                if same == 0:
                    best = max(set(cols), key=cols.count)
                    if cols.count(best) >= 3 and TI.get(best, (None,))[0] == name:
                        out[y, x, :3] = best
        a = out
    return Image.fromarray(a)


def main(cast_dir, proto_dir, key, row):
    cast, proto = Path(cast_dir), Path(proto_dir)
    d = json.loads((cast / f"{key}_sheet.json").read_text())
    sheet = Image.open(cast / f"{key}_sheet.png").convert("RGBA")
    cw, ch = d["cell"]
    ax, ay = d["anchor"]
    names = {"normal": "Normal attack", "crit": "Critical", "dodge": "Dodge", "idle": "Idle", "hurt": "Hurt"}
    r = next(x for x in d["rows"] if x["name"] == names[row])
    motion = json.loads((proto / f"{key}_motion.json").read_text())["rows"][row]["frames"]
    n = min(r["frames"], len(motion))
    TI = tone_index()
    H = 120

    def painted(k, simple):
        cell = sheet.crop((k * cw, r["row"] * ch, (k + 1) * cw, (r["row"] + 1) * ch))
        if simple:
            cell = simplify(cell, TI)
        x0 = ax + int(round(motion[k]["pelvis"][0])) - CELL // 2
        tile = Image.new("RGBA", (CELL, H), BG)
        tile.alpha_composite(cell.crop((x0, 0, x0 + CELL, ch)), (0, H - FLOOR_FROM_BOTTOM - ay))
        return tile

    def pixelcore(name, k):
        strip = Image.open(proto / key / "shots" / f"p_{name}_n0.png").convert("RGBA")
        return strip.crop((k * CELL, 0, (k + 1) * CELL, H))

    rows = [("current", lambda k: painted(k, False)), ("P3 painted, simplified", lambda k: painted(k, True)),
            ("P1 pixelcore + details", lambda k: pixelcore("exact", k)), ("P2 smooth ramps", lambda k: pixelcore("smooth", k))]
    tiles = {label: [f(k) for k in range(n)] for label, f in rows}
    pick = [round(i * (n - 1) / 8) for i in range(9)]
    still = Image.new("RGBA", (CELL * 9, H * len(rows)), BG)
    for j, (label, _) in enumerate(rows):
        for i, k in enumerate(pick):
            still.paste(tiles[label][k], (i * CELL, j * H))
    still.resize((still.width * 3, still.height * 3), Image.NEAREST).save(proto / f"compare_{row}.png")
    frames = []
    for k in range(n):
        f = Image.new("RGBA", (CELL * len(rows), H), BG)
        for j, (label, _) in enumerate(rows):
            f.paste(tiles[label][k], (j * CELL, 0))
        frames.append(f.resize((f.width * 3, f.height * 3), Image.NEAREST).convert("RGB"))
    ms = [max(20, int(m)) for m in r["ms"][:n]]
    frames[0].save(proto / f"compare_{row}.gif", save_all=True, append_images=frames[1:], duration=ms, loop=0, disposal=1)
    print("rows top to bottom (png) / left to right (gif):", [label for label, _ in rows], "frames", n)


if __name__ == "__main__":
    main(*sys.argv[1:5])
