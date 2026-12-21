"""Method B: one generated standing figure per facing, cut into parts, posed on a Rigby2D rig and drawn by Rigby.

Run after method_b_masters.py. Left is the mirror of right.
"""
import json
import struct
import subprocess
import time

import numpy as np
from PIL import Image, ImageDraw

import common as cm
import finish
import kil

PIPE = cm.HERE.parent
RIGBY_SRC = cm.PY.parents[1] / "pixel_tools" / "repos" / "rigby2d" / "src"
RIGS = cm.PY.parents[1] / "pixel_tools" / "rigs" / "tactics_map" / "cavalier"
PICK = dict(down=0, right=0, up=1)

# Outlines in cell pixels, hand marked on masters/grid.png. Parts listed back to front; the torso takes the rest.
# name -> (pivot, polygon)
PARTS = dict(
    down=dict(leg_l=((13, 24), [(10, 24), (16, 24), (16, 30), (10, 30)]),
              leg_r=((19, 24), [(16, 24), (22, 24), (22, 30), (16, 30)]),
              torso=((16, 23), None),
              free=((21, 15), [(20, 15), (26, 15), (26, 23), (20, 23)]),
              head=((16, 12), [(10, 1), (22, 1), (22, 11), (20, 13), (12, 13), (10, 11)]),
              sword=((11, 15), [(8, 14), (12, 15), (12, 23), (10, 25), (8, 30), (3, 30), (3, 27), (7, 21)])),
    right=dict(leg_l=((13, 24), [(10, 24), (16, 24), (16, 30), (10, 30)]),
               leg_r=((18, 24), [(16, 24), (23, 24), (23, 30), (16, 30)]),
               torso=((15, 23), None),
               head=((16, 12), [(10, 1), (22, 1), (22, 11), (20, 13), (12, 13), (10, 11)]),
               sword=((13, 16), [(10, 15), (14, 15), (15, 21), (12, 25), (9, 30), (3, 30), (3, 24), (9, 19)])),
    up=dict(leg_l=((13, 23), [(9, 24), (16, 24), (16, 30), (9, 30)]),
            leg_r=((19, 23), [(16, 24), (22, 24), (22, 30), (16, 30)]),
            torso=((16, 23), None),
            free=((11, 15), [(7, 14), (11, 14), (11, 23), (7, 23)]),
            head=((15, 12), [(10, 1), (21, 1), (21, 11), (19, 13), (12, 13), (10, 11)]),
            sword=((20, 15), [(19, 14), (23, 16), (24, 20), (30, 27), (30, 30), (23, 30), (20, 23), (19, 20)])))
REST_ANGLE = dict(down=112, right=130, up=55)          # where each master's sword points (screen degrees)

# facing -> pose -> (sword arm turned to this screen angle, arm moved (x, y), body moved (x, y), swoosh)
POSES = dict(
    down=dict(rest=(None, (0, 0), (0, 0), None), windup=(-100, (0, -2), (0, -1), None),
              slash=(55, (2, 1), (0, 1), ((15, 19), 11, 170, 40)), follow=(30, (3, 1), (1, 1), None),
              block=(-10, (2, 2), (0, 0), None), parry=(-135, (-1, -1), (-1, 0), None),
              hurt=(165, (-1, 0), (0, -2), None)),
    right=dict(rest=(None, (0, 0), (0, 0), None), windup=(-130, (-1, -2), (-1, 0), None),
               slash=(5, (5, 2), (2, 0), ((17, 18), 12, -100, 30)), follow=(45, (4, 3), (2, 1), None),
               block=(-80, (6, 1), (0, 0), None), parry=(-45, (5, -1), (0, 0), None),
               hurt=(155, (-1, 1), (-2, 0), None)),
    up=dict(rest=(None, (0, 0), (0, 0), None), windup=(-75, (1, -2), (0, 1), None),
            slash=(-125, (-1, -2), (0, -1), ((17, 15), 11, 10, -130)), follow=(-160, (-3, -2), (-1, -1), None),
            block=(-170, (1, -3), (0, 0), None), parry=(-55, (2, -1), (1, 0), None),
            hurt=(20, (1, 0), (0, 1), None)))


def cut(cell, facing):
    """-> ({part: (crop, centre in cell pixels)}), back to front"""
    taken = np.zeros((32, 32), bool)
    masks = {}
    for name, (_, poly) in list(PARTS[facing].items())[::-1]:            # front parts claim pixels first
        if poly is None:
            continue
        m = Image.new("L", (320, 320), 0)
        ImageDraw.Draw(m).polygon([(x * 10, y * 10) for x, y in poly], fill=255)
        inside = np.array(m)[5::10, 5::10] > 0                           # test pixel centres
        masks[name] = inside & (cell[..., 3] > 0) & ~taken
        taken |= masks[name]
    rest = (cell[..., 3] > 0) & ~taken
    dark = cell[..., :3].astype(int).sum(-1) < 130                       # the outline colour
    core = rest & ~dark                                                  # keep outline only where it borders fill
    near = np.pad(core, 1)
    near = near[:-2, 1:-1] | near[2:, 1:-1] | near[1:-1, :-2] | near[1:-1, 2:]
    masks["torso"] = core | (rest & near)
    out = {}
    for name in PARTS[facing]:
        ys, xs = np.nonzero(masks[name])
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        piece = np.where(masks[name][y0:y1, x0:x1, None], cell[y0:y1, x0:x1], 0)
        out[name] = (piece.astype(np.uint8), ((x0 + x1) / 2, (y0 + y1) / 2))
    return out


def smooth(a, times=3):
    """Scale2x, repeated: rotated parts keep clean diagonals when Rigby samples them. Unrotated art is unchanged."""
    v = a.copy().view(np.uint32)[..., 0]
    for _ in range(times):
        p = np.pad(v, 1, mode="edge")
        e, n, s, w, x = p[1:-1, 2:], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], v
        out = np.repeat(np.repeat(v, 2, 0), 2, 1)
        for (dy, dx), (s1, s2, o1, o2) in (((0, 0), (w, n, s, e)), ((0, 1), (n, e, w, s)),
                                           ((1, 0), (s, w, e, n)), ((1, 1), (e, s, n, w))):
            out[dy::2, dx::2] = np.where((s1 == s2) & (s1 != o1) & (s2 != o2), s1, x)
        v = out
    return np.ascontiguousarray(v[..., None]).view(np.uint8)


def swoosh(centre, r, a0, a1, pal):
    im = np.zeros((32, 32, 4), np.uint8)
    for k in range(int(abs(a1 - a0) / 4) + 1):
        a = np.radians(a0 + (a1 - a0) * k / (abs(a1 - a0) / 4))
        for d in (0, -1):
            x = int(round(centre[0] + (r + d) * np.cos(a)))
            y = int(round(centre[1] + (r + d) * np.sin(a)))
            if 0 <= x < 32 and 0 <= y < 32:
                im[y, x] = pal
    return im


def rig(px, py):
    """cell pixels -> rig units (Y up, origin between the feet)"""
    return px - 16, 30 - py


def pose_of(facing, clip, i):
    """bone -> (turn in degrees, counter-clockwise, and move in cell pixels)"""
    angle, (ax, ay), (bx, by), fx = POSES[facing]["rest" if clip in ("idle", "walk") else clip]
    turn = 0 if angle is None else -((angle - REST_ANGLE[facing] + 180) % 360 - 180)
    move = {n: [0.0, 0, 0] for n in ("torso", "head", "sword", "free", "leg_l", "leg_r")}
    move["torso"] = [0, bx, by]
    move["sword"] = [turn, ax, ay]
    if clip == "idle":
        move["torso"][2] += i
    if clip == "walk":
        bob = -(i % 2)
        move["torso"][2] += bob
        swing = (1, 0, -1, 0)[i]
        if facing == "right":
            stride = (1, 0, -1, 0)[i]
            move["leg_r"] = [22 * stride, stride, -(i == 3)]
            move["leg_l"] = [-22 * stride, -stride, -(i == 1)]
            move["sword"][0] += 12 * swing
        else:
            move["leg_l"] = [0, 0, -2 if i == 0 else bob]
            move["leg_r"] = [0, 0, -2 if i == 2 else bob]
            move["sword"][2] += swing
            move["free"][2] -= swing
    return move, fx


def build(facing, parts, keys, renderer, clash=None):
    """one Rigby job: a skeleton, its atlas and one single-key animation per frame"""
    bones, slots, skins, images = [dict(name="root")], [], {}, {}
    pivots = {n: rig(*PARTS[facing][n][0]) for n in parts}
    parent = dict(torso="root", leg_l="root", leg_r="root", head="torso", sword="torso", free="torso")
    for n in ("torso", "leg_l", "leg_r", "head", "sword", "free"):
        if n not in parts:
            continue
        px, py = pivots.get(parent[n], (0, 0))
        bones.append(dict(name=n, parent=parent[n], x=pivots[n][0] - px, y=pivots[n][1] - py))

    def add(slot, bone, piece, centre, shown=True):
        cx, cy = rig(*centre)
        images[slot] = piece
        slots.append(dict(name=slot, bone=bone, **(dict(attachment=slot) if shown else {})))
        skins[slot] = {slot: dict(x=cx - pivots.get(bone, (0, 0))[0], y=cy - pivots.get(bone, (0, 0))[1],
                                  width=piece.shape[1], height=piece.shape[0])}

    for n, (piece, centre) in parts.items():
        add(n, n, piece, centre)
    white = np.array([244, 236, 223, 255], np.uint8)
    for clip, pose in POSES[facing].items():
        if pose[3]:
            add("fx_" + clip, "root", swoosh(*pose[3], white), (16, 16), shown=False)

    for clip, (piece, behind) in (clash or {}).items():                  # a drawn sword arm instead of a turned one
        add("arm_" + clip, "torso", piece, (16, 16), shown=False)
        if behind:
            slots.insert(0, slots.pop())

    anims = {}
    for f in keys:
        move, fx = pose_of(facing, f[0], f[2])
        a = dict(bones={n: dict(rotate=[dict(value=t)], translate=[dict(x=x, y=-y)])
                        for n, (t, x, y) in move.items() if n in parts})
        shown = {}
        if clash and f[0] in clash:
            shown = {"sword": dict(attachment=[dict(name=None)]),
                     "arm_" + f[0]: dict(attachment=[dict(name="arm_" + f[0])])}
        if "fx_" + f[0] in images:
            shown["fx_" + f[0]] = dict(attachment=[dict(name="fx_" + f[0])])
        if shown:
            a["slots"] = shown
        anims[cm.key(*f)] = a
    skeleton = dict(skeleton=dict(spine="4.1"), bones=bones, slots=slots,
                    skins=[dict(name="default", attachments=skins)], animations=anims)

    big_images = {n: smooth(i) for n, i in images.items()}
    page = np.zeros((256, sum(i.shape[1] + 2 for i in big_images.values()), 4), np.uint8)
    lines, x = [], 0
    for name, img in big_images.items():
        h, w = img.shape[:2]
        page[:h, x:x + w] = img
        lines += [name, f"bounds: {x}, 0, {w}, {h}"]
        x += w + 2
    atlas = "\n".join([f"{facing}.png", f"size: {page.shape[1]}, 256", "filter: Nearest, Nearest", *lines]) + "\n"

    RIGS.mkdir(parents=True, exist_ok=True)
    Image.fromarray(page).save(RIGS / f"{facing}.png")
    (RIGS / f"{facing}.atlas").write_text(atlas)
    (RIGS / f"{facing}.json").write_text(json.dumps(skeleton))

    job = json.dumps(dict(skeleton=skeleton, atlas=atlas, page=[page.shape[1], 256],
                          workers=[[dict(name=n, loop=False) for n in anims]])).encode() + b"\n"
    renderer.stdin.write(struct.pack("<I", len(job) + page.nbytes) + job + page.tobytes())
    renderer.stdin.flush()
    size = renderer.stdout.read(4)
    if len(size) < 4:
        raise RuntimeError("the Rigby renderer stopped; its message is above")
    out = renderer.stdout.read(struct.unpack("<I", size)[0])
    cut_at = out.index(b"\n")
    at, frames = cut_at + 1, {}
    for c in json.loads(out[:cut_at])["clips"]:
        w, h, (ox, oy), n = c["width"], c["height"], c["origin"], c["count"]
        f = np.frombuffer(out, np.uint8, w * h * 4, at).reshape(h, w, 4)
        at += w * h * 4 * n
        big = np.zeros((96, 96, 4), np.uint8)
        x0, y0 = 32 + int(round(16 - ox)), 32 + int(round(30 - oy))
        big[y0:y0 + h, x0:x0 + w] = f[:96 - y0, :96 - x0]
        frames[c["name"]] = big[32:64, 32:64].copy()
    return frames


if __name__ == "__main__":
    t0 = time.time()
    renderer = subprocess.Popen(["node", str(PIPE / "paint_rigby_render.mjs"), str(RIGBY_SRC)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    frames = {}
    try:
        for facing, pick in PICK.items():
            cell, _ = cm.to_cell(Image.open(cm.OUT / "B" / "masters" / f"{facing}_{pick}.png"))
            keys = [f for f in cm.frame_list() if f[1] == facing]
            frames |= build(facing, cut(cell, facing), keys, renderer)
    finally:
        renderer.stdin.close()
        renderer.wait()
    for f in cm.frame_list():
        if f[1] == "left":
            frames[cm.key(*f)] = frames[cm.key(f[0], "right", f[2])][:, ::-1].copy()
    keys = cm.frame_list()
    locked = kil.lock(np.stack([frames[cm.key(*f)] for f in keys]))
    finish.write("B", {cm.key(*f): locked[n] for n, f in enumerate(keys)}, dict(build_seconds=round(time.time() - t0, 2)))
