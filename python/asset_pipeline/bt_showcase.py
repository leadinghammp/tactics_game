#!/usr/bin/env python3
"""bt_showcase.py - the whole cast moving at once, for judging motion: one gif per row, timed per frame.

    python bt_showcase.py [out_dir]       default: graphics/new_character/cast_v13
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pngio import save_png                 # noqa: E402
import bt_core as core                   # noqa: E402
import bt_cast                           # noqa: E402
import bt_build as bb                    # noqa: E402

COLS = 6
ROWS_SHOWN = (("idle", 0, 100, 74, 40), ("attack", 1, 100, 150, 46), ("critical", 2, 110, 176, 48), ("dodge", 3, 80, 100, 60))


def tile(frame, w, h, left):
    ax, g = core.ANCHOR_X, core.GROUND
    cell = bb.crop(frame, (ax - left, g - h + 4, ax - left + w, g + 4))
    return bb.over(cell, bb.BG)


def terrain(built, out, k=3):
    """The ready stance of everyone over grass and a dirt road, to judge whether figures separate from the ground."""
    w, h, cols = 74, 76, 9
    rows = (len(built) + cols - 1) // cols
    ground = np.zeros((h * rows, w * cols, 3), np.uint8)
    rng = np.random.default_rng(3)
    speck = rng.random((ground.shape[0] // 2 + 1, ground.shape[1] // 2 + 1))
    speck = np.repeat(np.repeat(speck, 2, 0), 2, 1)[:ground.shape[0], :ground.shape[1]]
    for r in range(rows):
        for part, colours in (((r * h, r * h + h * 5 // 9), ((107, 120, 44), (120, 132, 48))),
                              ((r * h + h * 5 // 9, r * h + h), ((105, 72, 48), (120, 84, 54)))):
            a, b = part
            ground[a:b] = np.where((speck[a:b] > 0.72)[..., None], colours[1], colours[0])
    for n, (_, rows_) in enumerate(built):
        frame = rows_[0][1][0]
        ax, g = core.ANCHOR_X, core.GROUND
        cell = bb.crop(frame, (ax - w // 2, g - h + 6, ax - w // 2 + w, g + 6))
        x, y = (n % cols) * w, (n // cols) * h
        part = ground[y:y + h, x:x + w]
        m = cell[..., 3] > 0
        part[m] = cell[m, :3]
    save_png(Image.fromarray(bb.up(ground, k)), out / "on_terrain.png")
    print("on_terrain.png", flush=True)


def main(argv):
    out = Path(argv[0]) if argv else bb.ROOT / "new_character" / "cast_v13"
    built = [(s["key"], bb.build_character(s["key"])[1]) for s in bt_cast.CAST]
    terrain(built, out)
    colours = [bb.BG] + sorted(bb.master_colours())
    flat = [v for c in colours for v in c] + [0] * (768 - 3 * len(colours))
    for name, r, step, width, left in ROWS_SHOWN:
        height = 108 if name != "idle" else 82
        clips = []
        for _, rows in built:
            label, frames, base = rows[r]
            times = bb.frame_times(label, len(frames), base)
            if name != "idle":                                   # a breath of idle between repeats
                frames, times = list(frames) + [rows[0][1][0]], list(times) + [500]
            clips.append((frames, np.cumsum(times)))
        total = int(max(c[1][-1] for c in clips)) if name != "idle" else 2000
        if name != "idle":                                       # everyone waits in their standing pose for the slowest, so
            for _, ends in clips:                                # nobody is cut off mid-move when the picture loops
                ends[-1] = total
        ims = []
        shown = []                                               # (which frame each figure shows, how long)
        for t in range(0, total, 10):                            # every duration is a multiple of 10 ms
            now = tuple(int(np.searchsorted(ends, t % int(ends[-1]), side="right")) for _, ends in clips)
            if shown and shown[-1][0] == now:
                shown[-1][1] += 10
            else:
                shown.append([now, 10])
        for now, _ in shown:
            grid = np.zeros((height * ((len(clips) + COLS - 1) // COLS), width * COLS, 3), np.uint8)
            grid[:] = bb.BG
            for n, (frames, ends) in enumerate(clips):
                i = now[n]
                x, y = (n % COLS) * width, (n // COLS) * height
                grid[y:y + height, x:x + width] = tile(frames[i], width, height, left)
            code = grid[..., 0].astype(np.int64) << 16 | grid[..., 1].astype(np.int64) << 8 | grid[..., 2]
            ind = np.zeros(code.shape, np.uint8)
            for i, c in enumerate(colours):
                ind[code == (c[0] << 16 | c[1] << 8 | c[2])] = i
            im = Image.fromarray(bb.up(ind, 3), "P")
            im.putpalette(flat)
            ims.append(im)
        ims[0].save(out / f"cast_{name}.gif", save_all=True, append_images=ims[1:], duration=[ms for _, ms in shown], loop=0, optimize=False, disposal=1)
        print(f"cast_{name}.gif", len(ims), "frames", ims[0].size, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
