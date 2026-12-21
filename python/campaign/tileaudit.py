"""
Where the baked maps are dull: every 2x2 block of tiles whose four tiles look nearly the same is outlined.

    python -m campaign.tileaudit            audit graphics/map_renders into graphics/audit_boring

Two tiles are compared by the spread of their colours (sixteen quantiles per channel), not pixel by pixel, so the same
material with its grain in other places counts as the same. A block's score is its most different pair. Outlines:
    red     plain and alike: nothing on any of the four stands out
    yellow  alike but busy: a pattern repeating
Dense forest (T, W) is left out.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from campaign import atlas, mapfile, render

T = 32
ALIKE = 11.0         # score under this: the four tiles read as one texture (0-255 colour units)
PLAIN = 10.0        # coarse detail under this: nothing on the tile stands out
SKIP = set("TW")
OUT = render.GFX / "audit_boring"
RED, YELLOW, HALO = (255, 30, 60), (255, 222, 0), (20, 0, 30)


def scores(k: str, folder: Path = render.RENDERS):
    """(map, score per 2x2 block, coarse detail per block); score is inf where the block is left out."""
    m = mapfile.load(k)
    a = np.asarray(Image.open(folder / f"{k}.png").convert("RGB"), np.float32)[:m.h * T, :m.w * T]
    t = a.reshape(m.h, T, m.w, T, 3).swapaxes(1, 2)
    q = np.sort(t.reshape(m.h, m.w, T * T, 3), axis=2)[:, :, 32::64]
    det = t.mean(-1).reshape(m.h, m.w, 8, 4, 8, 4).mean((3, 5)).std((2, 3))          # in 4 px blocks: grain averages out
    skip = np.asarray([[c in SKIP for c in r] for r in m.terrain])
    cells = [(0, 0), (0, 1), (1, 0), (1, 1)]
    h, w = m.h - 1, m.w - 1
    v = [q[y:h + y, x:w + x] for y, x in cells]
    dist = np.max([np.abs(v[i] - v[j]).mean((2, 3)) for i in range(4) for j in range(i + 1, 4)], axis=0)
    busy = np.max([det[y:h + y, x:w + x] for y, x in cells], axis=0)
    dist[np.any([skip[y:h + y, x:w + x] for y, x in cells], axis=0)] = np.inf
    return m, dist, busy


def _cover(blocks: np.ndarray) -> np.ndarray:
    """Tiles inside any flagged 2x2 block."""
    out = np.zeros((blocks.shape[0] + 1, blocks.shape[1] + 1), bool)
    for y in (0, 1):
        for x in (0, 1):
            out[y:y + blocks.shape[0], x:x + blocks.shape[1]] |= blocks
    return out


def _outline(d: ImageDraw.ImageDraw, tiles: np.ndarray, colour, scale: float, width: int) -> None:
    """Draw the border of the region made of these tiles."""
    h, w = tiles.shape
    s = T * scale
    edges = []
    for y, x in zip(*np.nonzero(tiles)):
        x0, y0, x1, y1 = x * s, y * s, (x + 1) * s - 1, (y + 1) * s - 1
        if y == 0 or not tiles[y - 1, x]:
            edges.append((x0, y0, x1, y0))
        if y == h - 1 or not tiles[y + 1, x]:
            edges.append((x0, y1, x1, y1))
        if x == 0 or not tiles[y, x - 1]:
            edges.append((x0, y0, x0, y1))
        if x == w - 1 or not tiles[y, x + 1]:
            edges.append((x1, y0, x1, y1))
    for e in edges:
        d.line(e, fill=HALO, width=width + 2)
    for e in edges:
        d.line(e, fill=colour, width=width)


def regions(k: str, folder: Path = render.RENDERS):
    m, dist, busy = scores(k, folder)
    plain = _cover((dist < ALIKE) & (busy < PLAIN))
    pattern = _cover((dist < ALIKE) & (busy >= PLAIN)) & ~plain
    return m, plain, pattern, int((dist < ALIKE).sum())


def mark(im: Image.Image, plain, pattern, scale: float = 1.0, width: int = 3) -> Image.Image:
    d = ImageDraw.Draw(im)
    _outline(d, pattern, YELLOW, scale, width)
    _outline(d, plain, RED, scale, width)
    return im


def main(argv) -> None:
    folder = Path(argv[0]) if argv else render.RENDERS
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in atlas.LAYOUTS:
        m, plain, pattern, blocks = regions(k, folder)
        mark(Image.open(folder / f"{k}.png").convert("RGB"), plain, pattern).save(OUT / f"{k}.png")
        rows.append((k, m, plain, pattern, blocks))
    rows.sort(key=lambda r: -(r[2].mean() + r[3].mean()))

    cw, ch, cols = 300, 260, 8                     # overview, worst first
    sheet = Image.new("RGB", (cols * cw, ((len(rows) + cols - 1) // cols) * ch), (245, 242, 238))
    d = ImageDraw.Draw(sheet)
    for i, (k, m, plain, pattern, _) in enumerate(rows):
        im = Image.open(folder / f"{k}.png").convert("RGB")
        scale = min((cw - 8) / im.width, (ch - 20) / im.height)
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.paste(mark(im, plain, pattern, scale, 2), (x + 4, y + 17))
        d.text((x + 5, y + 3), f"{k}  {(plain | pattern).mean():.0%}", fill=(34, 28, 51))
    sheet.save(OUT / "_overview.png")

    total = sum(r[2].size for r in rows)
    red, yellow = sum(int(r[2].sum()) for r in rows), sum(int(r[3].sum()) for r in rows)
    lines = ["map,tiles,red_tiles,yellow_tiles,share,blocks"]
    lines += [f"{k},{p.size},{p.sum()},{y.sum()},{(p | y).mean():.3f},{n}" for k, m, p, y, n in rows]
    (OUT / "_report.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    by_ground: dict = {}
    for k, m, p, y, _ in rows:
        for yy, row in enumerate(m.terrain):
            for xx, c in enumerate(row):
                if p[yy, xx] or y[yy, xx]:
                    by_ground[c] = by_ground.get(c, 0) + 1
    print(f"{total} tiles: {red} in plain blocks ({red / total:.0%}), {yellow} more in repeating blocks ({yellow / total:.0%}); "
          f"{sum(r[4] for r in rows)} flagged 2x2 blocks")
    print("flagged tiles by terrain:", ", ".join(f"{c!r} {n}" for c, n in sorted(by_ground.items(), key=lambda kv: -kv[1])[:10]))
    print("worst maps:", ", ".join(f"{k} {(p | y).mean():.0%}" for k, m, p, y, _ in rows[:10]))


if __name__ == "__main__":
    main(sys.argv[1:])
