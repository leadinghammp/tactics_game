"""Sheets, previews and measurements, the same for all three methods.

A sheet is 8 columns x 7 rows of 32 px cells: idle, then walk and combat for each facing.
"""
import json

import numpy as np
from PIL import Image, ImageDraw

import common as cm

GRASS = (90, 130, 80, 255)
ROWS = ([[("idle", "down", i) for i in range(2)]]
        + [[("walk", f, i) for i in range(4)] + [("idle", "down", 0)] * 0 for f in ("down", "left")]
        + [[("walk", f, i) for i in range(4)] for f in ("right", "up")])
ROWS = [ROWS[0]] + ROWS[1:] + [[(c, f, 0) for c in cm.COMBAT] for f in cm.FACINGS]


def measure(frames):
    """frames {key: RGBA 32x32} -> numbers that can be compared between methods"""
    w, h, cols, edge = [], [], set(), 0
    for a in frames.values():
        ys, xs = np.nonzero(a[..., 3])
        w.append(int(np.ptp(xs)) + 1)
        h.append(int(np.ptp(ys)) + 1)
        edge += int(bool(a[[0, -1], :, 3].any() or a[:, [0, -1], 3].any()))
        cols |= set(map(tuple, a[a[..., 3] > 0][:, :3]))
    change = []
    for f in cm.FACINGS:
        for i in range(4):
            a, b = frames[cm.key("walk", f, i)], frames[cm.key("walk", f, (i + 1) % 4)]
            either = (a[..., 3] > 0) | (b[..., 3] > 0)
            change.append(float(((a != b).any(-1) & either).sum() / either.sum()))
    return dict(frames=len(frames), width=[min(w), max(w)], height=[min(h), max(h)], colours=len(cols),
                frames_touching_cell_edge=edge, walk_pixels_changed=round(float(np.mean(change)), 2))


def write(method, frames, extra=None):
    out = cm.OUT / method
    out.mkdir(parents=True, exist_ok=True)
    sheet = np.zeros((32 * len(ROWS), 32 * 8, 4), np.uint8)
    atlas = {}
    for r, row in enumerate(ROWS):
        for c, f in enumerate(row):
            sheet[r * 32:r * 32 + 32, c * 32:c * 32 + 32] = frames[cm.key(*f)]
            atlas[cm.key(*f)] = [c * 32, r * 32, 32, 32]
    sheet[sheet[..., 3] == 0] = (255, 0, 255, 0)
    Image.fromarray(sheet).save(out / "cavalier_map.png")
    (out / "cavalier_map.json").write_text(json.dumps(atlas, indent=1))
    big = Image.new("RGBA", (256, 32 * len(ROWS)), GRASS)
    big.alpha_composite(Image.fromarray(sheet))
    big.resize((big.width * 4, big.height * 4), 0).save(out / "preview_4x.png")
    m = measure(frames) | (extra or {})
    (out / "metrics.json").write_text(json.dumps(m))
    print(method, m)


def compare(methods=("A", "B", "C")):
    """one GIF: a column per method, rows walk down / walk right / walk up / clash"""
    sheets = {m: (np.array(Image.open(cm.OUT / m / "cavalier_map.png").convert("RGBA")),
                  json.loads((cm.OUT / m / "cavalier_map.json").read_text())) for m in methods}

    def cell(m, k):
        a, at = sheets[m]
        x, y, w, h = at[k]
        return Image.fromarray(a[y:y + h, x:x + w])

    clash = ("windup", "slash", "block", "follow", "windup", "slash", "parry", "follow")
    frames = []
    for t in range(8):
        im = Image.new("RGBA", (96 * len(methods), 5 * 34 + 10), GRASS)
        d = ImageDraw.Draw(im)
        for c, m in enumerate(methods):
            x = c * 96 + 32
            d.text((x + 12, 0), m, fill=(255, 255, 255, 255))
            for r, f in enumerate(("down", "right", "left", "up")):
                im.alpha_composite(cell(m, cm.key("walk", f, t % 4)), (x, 10 + r * 34))
            # two units facing each other: the attacker's swing meets the defender's block or parry
            other = ("block", "parry", "windup", "slash")[(t % 4)]
            mine = ("slash", "slash", "block", "parry")[(t % 4)] if t % 2 == 0 else clash[t]
            im.alpha_composite(cell(m, cm.key(mine, "right", 0)), (c * 96 + 18, 10 + 4 * 34))
            im.alpha_composite(cell(m, cm.key(other if t % 2 == 0 else "block", "left", 0)), (c * 96 + 46, 10 + 4 * 34))
        frames.append(im.resize((im.width * 4, im.height * 4), 0).convert("P", palette=Image.ADAPTIVE, colors=64))
    frames[0].save(cm.OUT / "compare.gif", save_all=True, append_images=frames[1:], duration=180, loop=0)
    frames[1].convert("RGB").save(cm.OUT / "compare_still.png")
