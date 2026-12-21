"""
How much of each baked map is one colour.

    python -m campaign.coloraudit              audit graphics/map_renders
    python -m campaign.coloraudit <folder>     audit another folder of renders

Every pixel is put in a colour family by hue (grey when it has too little chroma to read as a hue).
`top` is the share of the map taken by its largest family; 75% or more fails.
"""
from __future__ import annotations

import sys
from pathlib import Path
from statistics import mean

import numpy as np
from PIL import Image

from campaign import atlas, render

FAMILIES = ("grey", "red", "orange/brown", "yellow", "green", "teal", "blue", "purple/pink")
EDGES = ((20, 1), (48, 2), (72, 3), (155, 4), (190, 5), (255, 6), (335, 7), (361, 1))   # hue in degrees -> family
FAIL, WARN = 0.75, 0.60


def families(path: Path) -> np.ndarray:
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255
    hi, lo = rgb.max(-1), rgb.min(-1)
    chroma = hi - lo
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    c = np.where(chroma == 0, 1, chroma)
    hue = np.select([hi == r, hi == g], [((g - b) / c) % 6, (b - r) / c + 2], (r - g) / c + 4) * 60
    fam = np.zeros(hue.shape, np.int8)
    low = 0
    for edge, f in EDGES:
        fam[(hue >= low) & (hue < edge)] = f
        low = edge
    fam[chroma < 0.13] = 0
    return np.bincount(fam.ravel(), minlength=len(FAMILIES)) / fam.size


def audit(folder: Path) -> list:
    out = []
    for i, lay in atlas.LAYOUTS.items():
        p = folder / f"{i}.png"
        if p.exists():
            share = families(p)
            k = int(share.argmax())
            out.append(dict(id=i, biome=lay.biome, family=FAMILIES[k], top=float(share[k]),
                            hues=int((share >= 0.05).sum())))
    return sorted(out, key=lambda r: -r["top"])


def main(argv):
    rows = audit(Path(argv[0]) if argv else render.RENDERS)
    for r in rows:
        flag = "FAIL" if r["top"] >= FAIL else "warn" if r["top"] >= WARN else "ok"
        print(f"{flag:4s} {r['id']:20s} {r['biome']:10s} {r['top']:4.0%} {r['family']:12s} {r['hues']} colour families over 5%")
    n = len(rows)
    print(f"\n{sum(r['top'] >= FAIL for r in rows)} of {n} fail (75%+ one colour), "
          f"{sum(WARN <= r['top'] < FAIL for r in rows)} warn (60-75%). "
          f"Average largest colour {mean(r['top'] for r in rows):.0%}, average families over 5%: {mean(r['hues'] for r in rows):.1f}")


if __name__ == "__main__":
    main(sys.argv[1:])
