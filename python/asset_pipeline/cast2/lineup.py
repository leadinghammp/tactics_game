"""python -m cast2.lineup OUT.png [keys...]   (from asset_pipeline): the cast standing in their stances, 1x and 3x."""
import sys

import numpy as np
from PIL import Image

from .anim import draw, lowest
from .body import STAND
from .roster import CAST, ORDER
from .stances import ready

BG = (62, 54, 80, 255)


def main(out, keys):
    W, H, ox = 64, 80, 26
    cells = []
    for key in keys:
        d = CAST[key]
        img = draw(d, dict(STAND, **ready(d)), W, H, ox)[0]
        lo = lowest(img)
        if lo is not None:
            img = np.roll(img, (H - 6) - lo, 0)
        cell = np.zeros((H, W, 4), np.uint8)
        cell[...] = BG
        m = img[..., 3] > 0
        cell[m] = img[m]
        cells.append(cell)
    cols = min(9, len(cells))
    rows = (len(cells) + cols - 1) // cols
    sheet = np.zeros((rows * H, cols * W, 4), np.uint8)
    sheet[...] = BG
    for i, c in enumerate(cells):
        sheet[(i // cols) * H:(i // cols + 1) * H, (i % cols) * W:(i % cols + 1) * W] = c
    Image.fromarray(sheet).save(out.replace(".png", "_1x.png"))
    Image.fromarray(sheet).resize((sheet.shape[1] * 3, sheet.shape[0] * 3), Image.NEAREST).save(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ORDER)
