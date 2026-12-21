"""Pass method F's frames back through RD Flow 64: the model starts part way along its run from F's own frame (with
noise of the same seed added) instead of from pure noise, so it redraws F rather than inventing a new knight.

Runs with rd-flow-64's own Python (CPU). Usage: rd_pass.py [--start 0.5] [--seeds 7]
Writes graphics/map_sprite_compare/F_rd/: one 32x32 cell per (view, seed), compare.png and metrics.json.
"""
import argparse
import json
import time

import numpy as np
import torch
from PIL import Image

import common as cm

VIEWS = ("idle_down_0", "walk_right_1", "walk_up_1", "walk_left_1")
OUT = cm.OUT / "F_rd"


def f_palette():
    """F's 16 colours: the shared Cavalier palette with gold3 swapped for umber4 (method_f.PAL)"""
    hexes = cm.palette_hex()
    hexes[12] = cm.MASTER["umber"][4]
    return hexes


def to_model(cell):
    """a 32x32 RGBA cell, placed in the middle of a 64x64 canvas at 1:1 -> model space [64, 64, 4]"""
    from rdflow.palette import srgb_to_oklab
    canvas = np.zeros((64, 64, 4), np.uint8)
    canvas[16:48, 16:48] = cell
    lab = srgb_to_oklab(canvas[..., :3])
    opaque = canvas[..., 3] > 127
    x = np.stack([lab[..., 0] * 2 - 1, lab[..., 1] * 3.0, lab[..., 2] * 3.0, np.where(opaque, 1.0, -1.0)], -1)
    x[~opaque, :3] = (-1.0, 0.0, 0.0)
    return torch.tensor(x, dtype=torch.float32)


def redraw(pipe, caption, x0, seeds, start, palette, steps=16, guidance=4.0):
    """rdflow.flow.sample, entered at t = start from x_t = t * x0 + (1 - t) * noise (same maths, later first step)"""
    from rdflow import flow
    from rdflow.palette import decode
    dev = pipe.placement.model_device
    feats, mask = pipe.read(caption)
    n = len(seeds)
    feats = feats.to(dev, pipe.placement.model_dtype).expand(n, -1, -1)
    mask = mask.to(dev).expand(n, -1)
    noise = torch.stack([torch.randn((64, 64, 4), generator=torch.Generator().manual_seed(s)) for s in seeds]).to(dev)
    ts = torch.linspace(0.0, 1.0, steps + 1)
    ts = ts / (ts + 3.0 * (1 - ts))
    first = int(torch.nonzero(ts >= start)[0])
    t = float(ts[first])
    noise = t * x0[None].to(dev) + (1 - t) * noise                   # the frame, partly noised
    # sample() walks the whole schedule; hand it a shortened one by reusing its code path with fewer, later steps:
    # its schedule is linspace(0, 1, steps + 1) shifted, so remap the remaining steps onto [t, 1] exactly.
    orig = torch.linspace

    def tail(a, b, k, device=None):
        u = orig(0.0, 1.0, k, device=device)
        s = 3.0
        tt = t + (1 - t) * u                                         # the shifted times we still need
        return tt * s / (1 - tt + tt * s)                            # undo the shift sample() applies next
    torch.linspace = tail
    try:
        bg = torch.full((n,), 2, dtype=torch.long, device=dev)
        lock = [palette] * n
        with pipe._autocast():
            out = flow.sample(pipe.model, feats, mask, noise, bg, steps=steps - first, guidance=guidance,
                              lock_palette=lock)
    finally:
        torch.linspace = orig
    pal = out["pal"].cpu().numpy().astype(np.uint8)
    tok = out["tokens"].cpu().numpy()
    return [Image.fromarray(decode(pal[j], tok[j]), "RGBA") for j in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=float, default=0.5, help="how far along the run to enter (0 = pure noise)")
    ap.add_argument("--seeds", type=int, default=7)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sheet = np.array(Image.open(cm.OUT / "F" / "cavalier_map.png").convert("RGBA"))
    key = np.all(sheet[..., :3] == (255, 0, 255), -1)
    sheet[key, 3] = 0
    atlas = json.loads((cm.OUT / "F" / "cavalier_map.json").read_text())
    pipe, _ = cm.rd_pipeline()                                       # also puts rdflow on the path
    from rdflow import parse_hex
    palette = parse_hex(f_palette())
    seeds = list(range(1, args.seeds + 1))
    rows, metrics, t0 = [], {}, time.time()
    for view in VIEWS:
        x, y, w, h = atlas[view]
        cell = sheet[y:y + h, x:x + w].copy()
        clip, facing, i = view.rsplit("_", 2)
        images = redraw(pipe, cm.caption(clip, facing, int(i)), to_model(cell), seeds, args.start, palette)
        row = [cell]
        for s, im in zip(seeds, images):
            im.save(OUT / f"{view}_seed{s}_64.png")
            c = cm.to_cell(im)[0]
            Image.fromarray(c).save(OUT / f"{view}_seed{s}.png")
            row.append(c)
            a, b = cell[..., 3] > 0, c[..., 3] > 0
            same = (cell[..., :3] == c[..., :3]).all(-1) & a & b
            metrics[f"{view}_seed{s}"] = dict(silhouette_iou=round(float((a & b).sum() / (a | b).sum()), 2),
                                              same_colour_share=round(float(same.sum() / (a & b).sum()), 2),
                                              colours=len({tuple(p) for p in c[b][:, :3]}))
        rows.append(np.concatenate(row, 1))
    grid = np.concatenate(rows, 0)
    alpha = grid[..., 3:] / 255
    flat = (grid[..., :3] * alpha + np.array((90, 130, 80)) * (1 - alpha)).astype(np.uint8)
    Image.fromarray(flat).resize((flat.shape[1] * 6, flat.shape[0] * 6), 0).save(OUT / "compare.png")
    metrics["_run"] = dict(start=args.start, seeds=seeds, views=VIEWS, seconds=round(time.time() - t0, 1),
                           columns="F, then seeds 1..n")
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=1))
    print(json.dumps(metrics["_run"]))


if __name__ == "__main__":
    main()
