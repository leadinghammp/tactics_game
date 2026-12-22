"""Seeing a painted master well enough to mark it by hand (paint_chars.py), and checking the marks.

    python paint_mark.py grid KEY PICK      the candidate, 12x, on a grid (lines every 2 px, numbers every 4)
    python paint_mark.py check KEY          joints over the master, the cut parts tinted, and every part on its own

Pictures go to graphics/new_character/paint_proto/KEY/ (grid_PICK.png, check.png).
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

import paint_rig as pr

BG = (58, 64, 74, 255)
TINTS = [(255, 85, 85), (85, 255, 85), (85, 153, 255), (255, 255, 85), (255, 85, 255), (85, 255, 255), (255, 170, 51),
         (255, 255, 255), (170, 120, 255), (120, 200, 120), (255, 140, 180), (180, 180, 90), (90, 180, 200),
         (220, 120, 60), (150, 150, 150), (60, 220, 160), (240, 200, 160)]


def big(a, s):
    im = Image.new("RGBA", (64, 64), BG)
    im.alpha_composite(Image.fromarray(a))
    return im.resize((64 * s, 64 * s), Image.NEAREST)


def gridded(a, s=12):
    im = big(a, s)
    d = ImageDraw.Draw(im)
    for v in range(0, 65, 2):
        c = (230, 210, 90, 255) if v % 4 == 0 else (120, 120, 90, 255)
        d.line([(v * s, 0), (v * s, 64 * s)], fill=c)
        d.line([(0, v * s), (64 * s, v * s)], fill=c)
        if v % 4 == 0 and v < 64:
            d.text((v * s + 2, 1), str(v), fill="yellow")
            d.text((1, v * s + 2), str(v), fill="yellow")
    return im


def grid(key, pick):
    folder = pr.ROOT / "paint_proto" / key
    a = np.array(Image.open(folder / "candidates" / f"{pick}.png").convert("RGBA"))
    gridded(a).save(folder / f"grid_{pick}.png")
    print(folder / f"grid_{pick}.png")


def check(key):
    C = pr.Char(key)
    m = np.array(Image.open(C.master).convert("RGBA"))
    parts = pr.cut(C)
    s = 10
    left = gridded(m, s)
    d = ImageDraw.Draw(left)
    for name, (x, y) in C.J.items():
        d.ellipse([x * s - 4, y * s - 4, x * s + 4, y * s + 4], outline="white", fill=(255, 40, 40, 255))
    tint = np.zeros((64, 64, 4), np.uint8)
    for i, (name, p) in enumerate(parts.items()):
        own = p[..., 3] > 0
        tint[own, :3] = (p[own, :3] * 0.35 + np.array(TINTS[i % len(TINTS)]) * 0.65).astype(np.uint8)
        tint[own, 3] = 255
    middle = gridded(tint, s)
    dm = ImageDraw.Draw(middle)
    for i, name in enumerate(parts):
        ys, xs = np.nonzero(parts[name][..., 3])
        if len(xs):
            dm.text((int(xs.mean()) * s - 8, int(ys.mean()) * s - 5), name, fill="black")
    # every part alone, cropped to itself, 8x, in tiles of 24x24 master pixels
    t, box = 8, 24
    names = [n for n in parts if parts[n][..., 3].any()]
    cols = 8
    tiles = Image.new("RGBA", (cols * box * t, ((len(names) + cols - 1) // cols) * (box * t + 14)), (30, 30, 36, 255))
    dt = ImageDraw.Draw(tiles)
    for i, name in enumerate(names):
        x, y = (i % cols) * box * t, (i // cols) * (box * t + 14)
        ys, xs = np.nonzero(parts[name][..., 3])
        y0, x0 = max(0, ys.min() - 1), max(0, xs.min() - 1)
        crop = parts[name][y0:y0 + box, x0:x0 + box]
        tile = Image.new("RGBA", (box, box), BG)
        tile.alpha_composite(Image.fromarray(np.ascontiguousarray(crop)))
        tiles.paste(tile.resize((box * t, box * t), Image.NEAREST), (x + 1, y + 14))
        dt.text((x + 4, y + 1), name, fill="white")
    out = Image.new("RGBA", (max(128 * s, tiles.width), 64 * s + tiles.height), (30, 30, 36, 255))
    out.paste(left, (0, 0))
    out.paste(middle, (64 * s, 0))
    out.paste(tiles, (0, 64 * s))
    path = C.folder / "check.png"
    out.save(path)
    print(path, "moved:", len(getattr(C, "moved", []) or []))


def preview(key, every=4, scale=3):
    """each move as a row of every `every`th frame, cropped to the fighting space"""
    sheet = np.array(Image.open(pr.ROOT / "paint_proto" / "rigby" / f"{key}_rigby_sheet.png").convert("RGBA"))
    W, H = 200, 104
    rows = []
    for r in range(sheet.shape[0] // H):
        frames = []
        for c in range(sheet.shape[1] // W):
            f = sheet[r * H:(r + 1) * H, c * W:(c + 1) * W]
            if not f[..., 3].any():
                break
            frames.append(f)
        rows.append(frames[::every] + ([frames[-1]] if (len(frames) - 1) % every else []))
    cols = max(len(r) for r in rows)
    out = Image.new("RGBA", (cols * 130 * scale, len(rows) * 90 * scale), (58, 64, 74, 255))
    for y, frames in enumerate(rows):
        for x, f in enumerate(frames):
            im = Image.new("RGBA", (130, 90), (58 + 8 * (x % 2), 64, 74, 255))
            im.alpha_composite(Image.fromarray(np.ascontiguousarray(f[14:104, 0:130])))
            out.paste(im.resize((130 * scale, 90 * scale), Image.NEAREST), (x * 130 * scale, y * 90 * scale))
    path = pr.ROOT / "paint_proto" / key / "preview.png"
    out.save(path)
    print(path, [len(r) for r in rows])


def zoom(key, scale=5):
    """stand, two attack frames, critical, dodge, hurt and falling, large, cropped round the body"""
    sheet = np.array(Image.open(pr.ROOT / "paint_proto" / "rigby" / f"{key}_rigby_sheet.png").convert("RGBA"))
    W, H = 200, 104
    def count(r):
        n = 0
        while n * W < sheet.shape[1] and sheet[r * H:(r + 1) * H, n * W:(n + 1) * W, 3].any():
            n += 1
        return n
    picks = [(0, 0.0), (1, 0.45), (1, 0.6), (2, 0.55), (3, 0.4), (4, 0.3), (5, 0.4)]
    out = Image.new("RGBA", (len(picks) * 80 * scale, 72 * scale), (58, 64, 74, 255))
    for i, (r, at) in enumerate(picks):
        c = int(at * (count(r) - 1))
        f = sheet[r * H:(r + 1) * H, c * W:(c + 1) * W]
        cols = np.nonzero(f[..., 3].any(0))[0]
        x0 = int(np.clip(np.median(cols) - 40, 0, W - 80))
        im = Image.new("RGBA", (80, 72), (58 + 10 * (i % 2), 64, 74, 255))
        im.alpha_composite(Image.fromarray(np.ascontiguousarray(f[32:104, x0:x0 + 80])))
        out.paste(im.resize((80 * scale, 72 * scale), Image.NEAREST), (i * 80 * scale, 0))
    path = pr.ROOT / "paint_proto" / key / "zoom.png"
    out.save(path)
    print(path)


if __name__ == "__main__":
    if sys.argv[1] == "zoom":
        zoom(sys.argv[2])
    elif sys.argv[1] == "preview":
        preview(sys.argv[2], *(int(a) for a in sys.argv[3:]))
    elif sys.argv[1] == "grid":
        grid(sys.argv[2], sys.argv[3])
    else:
        check(sys.argv[2])
