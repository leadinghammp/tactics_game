#!/usr/bin/env python3
"""portrait_recolour.py - give a finished portrait's clothes the person's own colour.

The colour guide paints every "navy" wearer in one blue and every "forest" wearer in one green, so people whose
descriptions differ (a tarred jerkin, a sea coat, a sage robe, an olive smock) came out alike. This moves the clothes
to the colour their own words name, on the finished 144x120 pixels: below the chin, only pixels near the guide's hue
and saturated enough to be cloth are touched; each keeps its brightness relative to the rest, so shading, outline and
pixel layout stay exactly as they were. The colour count does not change.

    python portrait_recolour.py <in.png> <out.png> <key>          uses CLOTH[key]
    python portrait_recolour.py --keys                             who has an entry
"""
import colorsys
import sys

import numpy as np
from PIL import Image

from pngio import save_png

CHIN = 0.53                 # portrait_frame: HEAD_TOP + HEAD_H, plus the guide's margin
# key -> (hue of the guide colour painted, in degrees; the person's own colour from their description)
CLOTH = {
    "ilse": (220, (34, 42, 96)),        # navy officer's coat: a true navy
    "dovid": (220, (44, 62, 128)),      # long deep blue robe
    "pau": (220, (52, 66, 84)),         # tarred blue jerkin: blackened blue-grey
    "joan": (220, (62, 74, 108)),       # navy wool sea coat, weathered
    "imke": (160, (104, 104, 60)),      # green-brown gambeson
    "anje": (160, (128, 152, 112)),     # sage green robe
    "alfric": (160, (110, 108, 50)),    # oiled olive-green smock
    "emeric": (160, (34, 78, 56)),      # dark green velvet doublet
}


def recolour(img, hue, target, tol=35, min_sat=0.22):
    a = np.asarray(img.convert("RGBA")).astype(float)
    h, w = a.shape[:2]
    rgb = a[..., :3] / 255
    mx, mn = rgb.max(2), rgb.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    hues = np.zeros((h, w))
    for y in range(h):
        for x in range(w):
            hues[y, x] = colorsys.rgb_to_hsv(*rgb[y, x])[0] * 360
    near = np.minimum(abs(hues - hue), 360 - abs(hues - hue)) <= tol
    rows = np.arange(h)[:, None] >= int(CHIN * h)
    sel = (a[..., 3] > 0) & near & (sat >= min_sat) & rows
    if not sel.any():
        return img.convert("RGBA"), 0
    lum = rgb @ np.array([0.299, 0.587, 0.114])
    ref = np.median(lum[sel])
    t = np.array(target, float) / 255
    scale = (lum / max(ref, 1e-6))[..., None]
    out = np.clip(t * scale, 0, 1) * 255
    a[..., :3] = np.where(sel[..., None], np.round(out), a[..., :3])
    return Image.fromarray(a.astype(np.uint8), "RGBA"), int(sel.sum())


def main():
    if sys.argv[1] == "--keys":
        print(" ".join(CLOTH))
        return
    src, dst, key = sys.argv[1:4]
    hue, target = CLOTH[key]
    img, n = recolour(Image.open(src), hue, target)
    save_png(img, dst)
    print(f"{key}: {n} cloth pixels -> {target}")


if __name__ == "__main__":
    main()
