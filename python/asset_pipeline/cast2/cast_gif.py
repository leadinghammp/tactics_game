"""python -m cast2.cast_gif SHEET_DIR [OUT.gif] [scale]   (from asset_pipeline): the whole cast in one gif.

A grid of every character's 200x104 cell, all playing the same row together (stand, attack, critical, dodge, hurt,
death); shorter clips hold their last frame so the rows stay in step. Each cell has the name and the practice post.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .anim import FRAME_MS, dummy
from .roster import ORDER

BG = (62, 54, 80)
COLS = 3
REST = 6                                         # frames of stillness between rows


def main(sheet_dir, out=None, scale=2):
    d = Path(sheet_dir)
    data = {}
    for k in ORDER:
        a = json.loads((d / f"{k}_sheet.json").read_text())
        data[k] = (a, np.array(Image.open(d / a["sheet"]).convert("RGBA")))
    a0 = data[ORDER[0]][0]
    W, H = a0["cell"]
    names = [r["name"] for r in a0["rows"]]
    rows = (len(ORDER) + COLS - 1) // COLS
    # the static part of every cell: background, ground line, practice post, name
    base = Image.new("RGB", (W * COLS, H * rows), BG)
    bd = ImageDraw.Draw(base)
    for i, k in enumerate(ORDER):
        a, sh = data[k]
        x0, y0 = (i % COLS) * W, (i // COLS) * H
        stand = sh[:H, :W]
        ground = int(np.nonzero(stand[..., 3].any(1))[0].max())
        post, px = dummy(H, ground, a["enemy_centre_x"])
        base.paste(post, (x0 + px, y0), post)
        bd.text((x0 + 3, y0 + 2), a["title"].split(" - ")[0], fill=(200, 192, 210))
        bd.rectangle([x0, y0, x0 + W - 1, y0 + H - 1], outline=(52, 45, 68))
    frames = []
    for name in names:
        length = max(next(r["frames"] for r in data[k][0]["rows"] if r["name"] == name) for k in ORDER)
        for f in range(length + REST):
            im = base.copy()
            for i, k in enumerate(ORDER):
                a, sh = data[k]
                r = next(r for r in a["rows"] if r["name"] == name)
                j = f % r["frames"] if r["loop"] else min(f, r["frames"] - 1)
                cell = sh[r["row"] * H:(r["row"] + 1) * H, j * W:(j + 1) * W]
                im.paste(Image.fromarray(cell), ((i % COLS) * W, (i // COLS) * H), Image.fromarray(cell[..., 3]))
            ImageDraw.Draw(im).text((W * COLS - 60, 2), name, fill=(240, 232, 220))
            frames.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST))
    out = Path(out) if out else d / "cast_all.gif"
    sample = frames[::4]                                     # the palette sees every row's colours (flash, bolts)
    strip = Image.new("RGB", (frames[0].width, frames[0].height * len(sample)))
    for i, f in enumerate(sample):
        strip.paste(f, (0, i * f.height))
    pal = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(out, save_all=True, append_images=q[1:], duration=FRAME_MS, loop=0, optimize=False)
    return out, len(frames)


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, int(sys.argv[3]) if len(sys.argv) > 3 else 2))
