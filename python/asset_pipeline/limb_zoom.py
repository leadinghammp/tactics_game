#!/usr/bin/env python3
"""limb_zoom.py <frames_dir> <out_dir> - per-limb zoom sheets (like the face crops): one sheet per character,
rows = head / torso / near arm / far arm / near leg / far leg, columns = rest | mid1 | mid2 | key, each crop at 10x with a pixel grid."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import cast_puppets2 as cp
import face_pass as fp

HEAD = ("face", "eye", "brow", "mouth", "hair", "hood", "circlet", "ear")
GROUPS = {
    "head": lambda n: n.startswith(HEAD) or n in ("neck",),
    "torso": lambda n: any(k in n for k in ("breastplate", "tabard", "belt", "bodice", "robe", "sash", "mantle", "jerkin", "lapel", "buckle",
                                            "tunic", "vest", "capelet", "pouch", "scarf knot")),
    "near arm": lambda n: n.startswith(("near", "bow hand")) and any(k in n for k in ("arm", "fist", "hand", "palm", "sleeve", "pauldron", "bracer", "cuff")),
    "far arm": lambda n: n.startswith("far") and any(k in n for k in ("arm", "fist", "hand", "palm", "sleeve", "pauldron", "bracer", "cuff")),
    "near leg": lambda n: n.startswith("near") and any(k in n for k in ("thigh", "greave", "shin", "knee", "sabaton", "boot", "foot", "wrap")) or n == "toe near",
    "far leg": lambda n: n.startswith("far") and any(k in n for k in ("thigh", "greave", "shin", "knee", "sabaton", "boot", "foot", "wrap")) or n == "toe far",
}
Z, T = 10, 16          # zoom, crop size (px)


def crop_box(pup, pose, test):
    m = np.zeros((64, 64), bool)
    for q in cp.zsorted(pup, pose):
        if test(q.name):
            m |= cp.mask_of(q)
    if not m.any():
        return None
    ys, xs = np.nonzero(m)
    cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
    return max(0, min(64 - T, cx - T // 2)), max(0, min(64 - T, cy - T // 2))


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    for pup in cp.CAST:
        P = fp.poses_of(pup)
        W, H = T * Z + 6, T * Z + 18
        sheet = Image.new("RGB", (4 * W + 90, len(GROUPS) * H), (14, 14, 14))
        for r, (g, test) in enumerate(GROUPS.items()):
            ImageDraw.Draw(sheet).text((4, r * H + 4), g, fill=(255, 255, 0))
            for c, pn in enumerate(fp.POSES):
                a = np.load(src / f"{pup.name}_{pn}.npy")
                t = np.zeros((64, 64, 3), np.uint8); t[:] = (62, 54, 80)
                m = a[..., 3] > 0; t[m] = a[..., :3][m]
                b = crop_box(pup, P[pn], test)
                if b is None:
                    continue
                x0, y0 = b
                im = Image.fromarray(t[y0:y0 + T, x0:x0 + T]).resize((T * Z, T * Z), Image.NEAREST)
                d = ImageDraw.Draw(im)
                for k in range(1, T):
                    d.line([(k * Z, 0), (k * Z, T * Z)], fill=(34, 34, 34)); d.line([(0, k * Z), (T * Z, k * Z)], fill=(34, 34, 34))
                sheet.paste(im, (90 + c * W, r * H + 14))
                ImageDraw.Draw(sheet).text((90 + c * W + 2, r * H + 2), pn, fill=(180, 180, 180))
        save_png(sheet, out / f"limbs_{pup.name}.png")


if __name__ == "__main__":
    main()
