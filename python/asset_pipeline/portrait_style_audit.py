#!/usr/bin/env python3
"""portrait_style_audit.py - do all the dialogue portraits read as one pixel-art style?

    python portrait_style_audit.py <dir or png> [...] [--csv out.csv]

Measures each 144x120 portrait the same way and flags the ones far from the rest (more than 2 deviations from the
median, scaled by the median absolute deviation, never less than FLOOR):
  colours   distinct opaque colours
  outline   share of the figure's edge pixels that are dark (half the figure's mean brightness or less)
  stray     share of opaque pixels unlike all four neighbours (noise)
  run       mean length of same-colour runs along rows (bigger = chunkier, flatter clusters)
  top/left/right/fill   framing: first opaque row, side margins, opaque share
  sat, contrast        mean saturation, spread of brightness
Only reads PNGs; writes nothing unless --csv is given.
"""
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image

KEYS = ("colours", "outline", "stray", "run", "top", "left", "right", "fill", "sat", "contrast")
# the least spread that counts as a visible difference, so a tight set does not flag 24 colours against 23
FLOOR = np.array([3, 0.15, 0.02, 0.4, 4, 8, 8, 0.04, 0.1, 12])


def measure(path):
    a = np.asarray(Image.open(path).convert("RGBA")).astype(int)
    op = a[..., 3] > 0
    rgb = a[..., :3]
    lum = rgb @ np.array([299, 587, 114]) / 1000
    cols = len(np.unique(rgb[op].reshape(-1, 3), axis=0)) if op.any() else 0
    pad = np.pad(op, 1)
    edge = op & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    dark = lum <= 0.5 * lum[op].mean()                # half the mean brightness or less: the line colours
    outline = (edge & dark).sum() / max(1, edge.sum())
    same = np.zeros(op.shape, bool)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(np.roll(rgb, dy, 0), dx, 1)
        sho = np.roll(np.roll(op, dy, 0), dx, 1)
        same |= sho & (sh == rgb).all(2)
    stray = (op & ~same).sum() / max(1, op.sum())
    runs = []
    for y in range(a.shape[0]):
        row, o = rgb[y], op[y]
        n = 1
        for x in range(1, a.shape[1]):
            if o[x] and o[x - 1] and (row[x] == row[x - 1]).all():
                n += 1
            else:
                if o[x - 1]:
                    runs.append(n)
                n = 1
        if o[-1]:
            runs.append(n)
    ys, xs = np.nonzero(op)
    mx, mn = rgb.max(2), rgb.min(2)
    sat = ((mx - mn) / np.maximum(mx, 1))[op].mean()
    return dict(colours=cols, outline=round(float(outline), 3), stray=round(float(stray), 3),
                run=round(float(np.mean(runs)), 2) if runs else 0, top=int(ys.min()), left=int(xs.min()),
                right=int(a.shape[1] - 1 - xs.max()), fill=round(float(op.mean()), 3), sat=round(float(sat), 3),
                contrast=round(float(lum[op].std()), 1))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = sys.argv[sys.argv.index("--csv") + 1] if "--csv" in sys.argv else None
    if out:
        args.remove(out)
    files = []
    for a in args:
        p = Path(a)
        files += sorted(p.glob("*.png")) if p.is_dir() else [p]
    rows = {f.stem: measure(f) for f in files}
    table = np.array([[r[k] for k in KEYS] for r in rows.values()], float)
    med = np.median(table, 0)
    mad = np.maximum(np.median(abs(table - med), 0) * 1.4826, FLOOR)
    print(f"{'portrait':28}" + "".join(f"{k:>9}" for k in KEYS))
    print(f"{'median':28}" + "".join(f"{v:9.3g}" for v in med))
    flagged = 0
    for (name, r), row in zip(rows.items(), table):
        z = (row - med) / mad
        bad = [f"{k} {r[k]} ({'high' if zz > 0 else 'low'})" for k, zz in zip(KEYS, z) if abs(zz) > 2]
        print(f"{name:28}" + "".join(f"{r[k]:9.3g}" for k in KEYS) + ("   <- " + ", ".join(bad) if bad else ""))
        flagged += bool(bad)
    print(f"{len(rows)} portraits, {flagged} with a measure far from the rest")
    if out:
        with open(out, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["portrait", *KEYS])
            for name, r in rows.items():
                w.writerow([name, *(r[k] for k in KEYS)])


if __name__ == "__main__":
    main()
