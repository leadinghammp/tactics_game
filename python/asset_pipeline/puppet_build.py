#!/usr/bin/env python3
"""puppet_build.py - cut a generated base knight into parts and render an animation row from battle_rig.ATTACK.

    python puppet_build.py <base_128.npy> <out_prefix> [maxdist]
Writes <out_prefix>_strip.png, _sheet.png (12 cells of 64x64, magenta key), _frames.npy, .gif and prints the checks.
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                      # noqa: E402
import battle_puppet as bp                   # noqa: E402


def segment(base, maxdist=4, look=None, base_pose=None):
    """Label every solid base pixel with the guide's part id; pixels off the guide join the nearest part if within maxdist, else drop
    (this removes the model's ground shadow and halo)."""
    lab = bp.draw_labels(look or br.DARIUS, base_pose or bp.BASE)
    al = base[..., 3] > 0
    idx, dist = None, None
    d, (iy, ix) = ndi.distance_transform_edt(lab == 0, return_indices=True)
    out = lab.copy()
    rows = np.arange(lab.shape[0])[:, None] * np.ones((1, lab.shape[1]), int)
    near = (lab == 0) & al & (d <= maxdist) & (rows < 108)        # off-guide pixels near the ground are the model's shadow: drop
    out[near] = lab[iy[near], ix[near]]
    keep = al & (out > 0)
    rgba = base.copy()
    rgba[..., 3] = np.where(keep, 255, 0)
    out[~keep] = 0
    return rgba, out


def trail_points(i, steps=10):
    """Blade-tip path from frame i-1 to frame i (cell units), sampled finely along the eased pose blend."""
    pts = []
    for k in range(steps + 1):
        pose = br.blend(br.ATTACK[i - 1], br.ATTACK[i], k / steps)
        j = br.joints(br.DARIUS, pose)
        h = j["sw"][2]
        a = pose["blade"]
        import math
        pts.append((h[0] + math.cos(math.radians(a)) * 21, h[1] + math.sin(math.radians(a)) * 21))
    return pts


def add_trail(o, pts, light, pale):
    """Tapered streak over empty pixels only: thick bright at the newest end, thin pale at the oldest."""
    n = len(pts)
    for k in range(1, n):
        (x0, y0), (x1, y1) = pts[k - 1], pts[k]
        w = 1 + (k * 3) // n
        col = light if k >= n // 2 else pale
        m = int(max(abs(x1 - x0), abs(y1 - y0)) * 3) + 1
        for t in range(m + 1):
            x = x0 + (x1 - x0) * t / m
            y = y0 + (y1 - y0) * t / m
            for dx in range(w):
                for dy in range(w):
                    xx, yy = int(round(x)) + dx - w // 2, int(round(y)) + dy - w // 2
                    if 0 <= xx < 64 and 0 <= yy < 64 and o[yy, xx, 3] == 0:
                        o[yy, xx, :3] = col
                        o[yy, xx, 3] = 255


def build(base_path, prefix, maxdist=4, poses=None, ms=None, trail=True, look=None, base_pose=None):
    look, base_pose = look or br.DARIUS, base_pose or bp.BASE
    base = np.load(base_path)
    rgba, labels = segment(base, maxdist, look, base_pose)
    fps = {n: bp.draw_labels(look, base_pose, only=n) == i for n, i in bp.IDS.items()}
    pup = bp.Puppet(look, base_pose, rgba, labels, fps)
    pal = np.unique(rgba[..., :3][rgba[..., 3] > 0].reshape(-1, 3), axis=0)
    poses = poses or br.ATTACK
    frames = [bp.to_cell(pup.render(p), pal) for p in poses]
    if trail and poses is br.ATTACK:
        lum = pal.astype(float) @ np.array([.299, .587, .114])
        def nearest(c):
            return pal[np.argmin(((pal.astype(float) - np.array(c)) ** 2).sum(1))]
        light, pale = nearest((240, 245, 255)), nearest((170, 190, 225))
        for i in (6, 7, 8, 9):                           # frames 7-10: the rising slash
            add_trail(frames[i], trail_points(i), light, pale)
    return pup, pal, frames


def checks(frames):
    strays = 0
    for o in frames:
        a = o[..., 3] > 0
        p = np.pad(a, 1)
        nb = sum(p[1 + dy:1 + dy + 64, 1 + dx:1 + dx + 64].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        strays += int((a & (nb == 0)).sum())
    return strays


def save(frames, prefix, ms):
    bg = np.array([62, 54, 80], np.uint8)
    S = 3
    strip = Image.new("RGB", (6 * 64 * S, 2 * 64 * S), (62, 54, 80))
    gifs = []
    for k, o in enumerate(frames):
        t = np.zeros((64, 64, 3), np.uint8)
        t[:] = bg
        m = o[..., 3] > 0
        t[m] = o[..., :3][m]
        im = Image.fromarray(t)
        gifs.append(im.resize((256, 256), Image.NEAREST))
        strip.paste(im.resize((64 * S, 64 * S), Image.NEAREST), ((k % 6) * 64 * S, (k // 6) * 64 * S))
    save_png(strip, f"{prefix}_strip.png")
    gifs[0].save(f"{prefix}.gif", save_all=True, append_images=gifs[1:], duration=ms, loop=0, disposal=2)
    sheet = np.zeros((64, 64 * len(frames), 3), np.uint8)
    sheet[:] = (255, 0, 255)
    for k, o in enumerate(frames):
        m = o[..., 3] > 0
        sheet[:, k * 64:(k + 1) * 64][m] = o[..., :3][m]
    save_png(Image.fromarray(sheet), f"{prefix}_sheet.png")
    np.save(f"{prefix}_frames.npy", np.stack(frames))


MS = [150, 90, 90, 80, 70, 60, 50, 50, 100, 90, 100, 160]

if __name__ == "__main__":
    pup, pal, frames = build(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4)
    save(frames, sys.argv[2], MS)
    print("palette", len(pal), "isolated pixels", checks(frames))
