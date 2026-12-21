"""Method D, B and C merged: B's rig moves the body; the clash uses blades and slash arcs drawn in C's frames.

Blades are only turned by quarter turns, so no sword pixel is resampled. Left is the mirror of right.
"""
import subprocess
import time

import numpy as np
from PIL import Image, ImageDraw

import common as cm
import finish
import kil
import method_b as b

INDEX = {tuple(np.round(c * 255).astype(int)): n + 1 for n, c in enumerate(cm.palette_rgb())}
HEX = dict(zip(cm.palette_hex(), range(1, 17)))


def ix(family, step):
    return HEX[cm.MASTER[family][step]]


def c_cell(name):
    cell, _ = cm.to_cell(Image.open(cm.OUT / "C" / "raw" / f"{name}.png"))
    return kil.lock(cell[None])[0]


def indices(rgba):
    out = np.zeros(rgba.shape[:2], np.float32)
    for y, x in zip(*np.nonzero(rgba[..., 3])):
        out[y, x] = INDEX[tuple(rgba[y, x, :3].astype(int))]
    return out


# ---- the two source blades: (frame, outline on the pixel grid, grip end in cell pixels, the way it points)
def blade_from(name, poly, grip, angle):
    m = Image.new("L", (320, 320), 0)
    ImageDraw.Draw(m).polygon([(x * 10, y * 10) for x, y in poly], fill=255)
    a = indices(c_cell(name)) * (np.array(m)[5::10, 5::10] > 0)
    a[(a == ix("ink", 7)) | (a == ix("slate", 3)) | (a == ix("ink", 5))] = 0    # steel only; outlined after placing
    ys, xs = np.nonzero(a)
    out = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if angle % 90 == 0:
        out[0, 1:] = 0                                                   # a one-pixel tip
    return out, (grip[0] - xs.min(), grip[1] - ys.min()), angle


BLADES = [blade_from("windup_up_0", [(21, 1), (23, 1), (23, 11), (21, 11)], (21, 10), -90),
          blade_from("parry_up_0", [(24, 4), (28, 4), (28, 7), (22, 14), (19, 14), (19, 12)], (20, 13), -45)]


def turned(angle):
    """one of the two blades, quarter-turned to the wanted multiple of 45 degrees -> (indices, grip)"""
    for a, (gx, gy), base in BLADES:
        if (angle - base) % 90 == 0:
            for _ in range(int((base - angle) // 90) % 4):
                gx, gy = gy, a.shape[1] - 1 - gx
                a = np.rot90(a)
            return a, (int(gx), int(gy))
    raise ValueError(angle)


SHOULDER = dict(down=(11, 15), right=(15, 15), up=(20, 15))
# facing -> pose -> (hand, blade angle, drawn behind the body)
HANDS = dict(
    down=dict(windup=((8, 13), -90, False), slash=((12, 20), 45, False), follow=((19, 21), 45, False),
              block=((9, 19), 0, False), parry=((8, 18), -135, False), hurt=((8, 20), 180, False)),
    right=dict(windup=((10, 13), -135, True), slash=((21, 19), 0, False), follow=((20, 21), 45, False),
               block=((21, 19), -90, False), parry=((20, 17), -45, False), hurt=((10, 20), 135, True)),
    up=dict(windup=((23, 14), -90, False), slash=((19, 13), -135, True), follow=((12, 16), 180, True),
            block=((23, 11), 180, False), parry=((23, 18), -45, False), hurt=((23, 20), 45, False)))


def line(layer, a, c, colour):
    n = max(1, int(max(abs(c[0] - a[0]), abs(c[1] - a[1]))))
    for k in range(n + 1):
        x, y = int(round(a[0] + (c[0] - a[0]) * k / n)), int(round(a[1] + (c[1] - a[1]) * k / n))
        layer[y:y + 2, x:x + 2] = colour


def arm_layers(facing, pose):
    """-> (3 index layers: sleeve, blade with its guard, hand), behind"""
    (hx, hy), angle, behind = HANDS[facing][pose]
    blade, (gx, gy) = turned(angle)
    bx, by = b.POSES[facing][pose][2]                                    # the body's lean, which carries the arm
    ys, xs = np.nonzero(blade)
    hx += max(0, 1 - (hx + bx - gx + xs.min())) - max(0, hx + bx - gx + xs.max() - 30)     # keep the blade in the cell
    hy += max(0, 1 - (hy + by - gy + ys.min())) - max(0, hy + by - gy + ys.max() - 30)
    L = np.zeros((3, 32, 32), np.float32)
    sx, sy = SHOULDER[facing]
    mid = ((sx + hx) / 2, (sy + hy) / 2)
    line(L[0], (sx, sy), mid, ix("slate", 1))
    line(L[0], mid, (hx, hy), ix("cerulean", 2))
    for y, x in zip(ys, xs):
        L[1, hy - gy + y, hx - gx + x] = blade[y, x]
    dx, dy = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    for k in (-2, -1, 0, 1, 2):
        x, y = int(round(hx - dy * k)), int(round(hy + dx * k))
        if 0 <= x < 32 and 0 <= y < 32:
            L[1, y, x] = ix("gold", 1)
    L[2, hy:hy + 2, hx:hx + 2] = ix("umber", 1)
    L[2, hy, hx:hx + 2] = ix("skin_fair", 1)
    return L, behind


def arcs():
    """C's slash crescents: the largest cream patch of each slash frame"""
    out = {}
    cream = ix("ink", 0)
    for facing in b.PICK:
        a = indices(c_cell(f"slash_{facing}_0")) == cream
        seen, best = np.zeros_like(a), []
        for y, x in zip(*np.nonzero(a)):
            if seen[y, x]:
                continue
            stack, patch = [(y, x)], []
            seen[y, x] = True
            while stack:
                cy, cx = stack.pop()
                patch.append((cy, cx))
                for v in range(max(0, cy - 1), min(32, cy + 2)):
                    for u in range(max(0, cx - 1), min(32, cx + 2)):
                        if a[v, u] and not seen[v, u]:
                            seen[v, u] = True
                            stack.append((v, u))
            best = max(best, patch, key=len)
        im = np.zeros((32, 32, 4), np.uint8)
        for y, x in best:
            im[y, x] = (244, 236, 223, 255)
        out[facing] = (im, len(best))
    return out


def main():
    t0 = time.time()
    poses = [(f, p) for f in HANDS for p in HANDS[f]]
    layers = [arm_layers(*k) for k in poses]
    drawn = kil.compose(np.stack([l for l, _ in layers]), [1, 1, 1], ix("ink", 7))      # all 18 arms in one call
    crescents = arcs()
    b.swoosh = lambda *a: np.zeros((32, 32, 4), np.uint8)
    b.RIGS = b.RIGS.parent / "cavalier_merged"
    renderer = subprocess.Popen(["node", str(b.PIPE / "paint_rigby_render.mjs"), str(b.RIGBY_SRC)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    frames = {}
    try:
        for facing, pick in b.PICK.items():
            cell, _ = cm.to_cell(Image.open(cm.OUT / "B" / "masters" / f"{facing}_{pick}.png"))
            clash = {p: (drawn[n], layers[n][1]) for n, (f, p) in enumerate(poses) if f == facing}
            arc = crescents[facing][0]
            b.swoosh = lambda *a, arc=arc: arc
            frames |= b.build(facing, b.cut(cell, facing), [f for f in cm.frame_list() if f[1] == facing],
                              renderer, clash)
    finally:
        renderer.stdin.close()
        renderer.wait()
    keys = cm.frame_list()
    for f in keys:
        if f[1] == "left":
            frames[cm.key(*f)] = frames[cm.key(f[0], "right", f[2])][:, ::-1].copy()
    locked = kil.lock(np.stack([frames[cm.key(*f)] for f in keys]))
    done = {cm.key(*f): locked[n] for n, f in enumerate(keys)}
    same = np.array(Image.open(cm.OUT / "B" / "cavalier_map.png").convert("RGBA"))
    atlas = __import__("json").loads((cm.OUT / "B" / "cavalier_map.json").read_text())
    unchanged = sum(np.array_equal(done[k][..., 3], same[y:y + 32, x:x + 32, 3])
                    for k, (x, y, _, _) in atlas.items() if k.startswith(("idle", "walk")))
    finish.write("D", done, dict(build_seconds=round(time.time() - t0, 2), idle_walk_same_shape_as_B=int(unchanged),
                                 arc_pixels={f: n for f, (_, n) in crescents.items()}))
    finish.compare(("B", "C", "D"))


if __name__ == "__main__":
    main()
