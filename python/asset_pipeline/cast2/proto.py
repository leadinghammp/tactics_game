"""python -m cast2.proto OUT.png   (from asset_pipeline): Ilsa in a few test poses, 1x and enlarged."""
import sys

import numpy as np
from PIL import Image

from .body import build
from .figure import Canvas
from .roster import CAST

ILSA = CAST["ilsa"]

POSES = {
    "stand": {},
    "guard": dict(lean=8, hip_n=18, hip_f=-14, knee_n=14, knee_f=18, sh_n=38, el_n=40, sh_f=-20, el_f=60, w=10, tail=1),
    "lunge": dict(x=6, y=-3, lean=16, hip_n=48, knee_n=36, hip_f=-34, knee_f=8, foot_f=-20, sh_n=78, el_n=8, sh_f=-40,
                  el_f=20, ab_f=20, w=2, cape=4, tail=4),
}


def render(design, pose, W=110, H=72, ox=40):
    cv = Canvas(W, H, (ox, H - 4))
    for part in build(design, pose, (ox, H - 4)):
        cv.draw(part, design)
    return cv.image()


def main(out):
    frames = [render(ILSA, p) for p in POSES.values()]
    strip = np.concatenate(frames, 1)
    bg = np.zeros_like(strip)
    bg[...] = (62, 54, 80, 255)
    a = strip[..., 3:4] > 0
    img = np.where(a, strip, bg)
    Image.fromarray(strip).save(out.replace(".png", "_1x.png"))
    Image.fromarray(img).resize((img.shape[1] * 4, img.shape[0] * 4), Image.NEAREST).save(out)


if __name__ == "__main__":
    main(sys.argv[1])
