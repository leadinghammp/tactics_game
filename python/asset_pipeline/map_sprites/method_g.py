"""Method G: method F's 3D model, coloured from the RD Flow redraws the user chose (rd_pass.py).

Each chosen redraw is laid over the F frame it was made from. Every redraw pixel lands on the voxel F drew there, and
the voxel takes that colour. Head and torso voxels are textured one by one and kept symmetric; arms, legs and boots
take one colour per tenth of their length. Every frame is then the same coloured model turned and posed, so the design
cannot change between angles or frames. The sword stays F's.

The user's picks (2026-12-18, F_rd/compare.png): seed 4 and seed 7 are the best columns. Per view the cleaner of the
two is used: the front from seed 4, the sides from seed 7, the back from seed 7 with the back of the hair from seed 4.
"""
import json
import time
from collections import Counter, defaultdict

import numpy as np
from PIL import Image

import common as cm
import finish
import kil
import method_e as e
import method_f as f

RD = cm.OUT / "F_rd"
SAMPLE = dict(down=("idle", 0), right=("walk", 1), up=("walk", 1), left=("walk", 1))
SEED = dict(down={"*": 4}, right={"*": 7}, left={"*": 7}, up={"*": 7, f.HEAD: 4})
_A = np.radians(f.SIDE_TURN)
LOOKS = dict(down=(0, 1), up=(0, -1), right=(-np.sin(_A), np.cos(_A)), left=(np.sin(_A), np.cos(_A)))  # (x, z) seen
PRIORITY = ("down", "right", "up", "left")                          # ties: the cleaner redraws first
PAL = [tuple(int(round(v * 255)) for v in c) for c in f.PAL]
L = f.L
HAIR = {L[c] for c in "hHjU"}
SKIN = {L[c] for c in "sS"}
DARKER = {L[a]: L[b] for a, b in f.DARKER.items()}


def palette_index(rgba):
    """RGBA cell -> palette index per pixel, 0 for transparent"""
    out = np.zeros(rgba.shape[:2], int)
    for i, c in enumerate(PAL):
        out[(rgba[..., :3] == c).all(-1) & (rgba[..., 3] > 127)] = i + 1
    return out


def registered(view, seed, ref):
    """the redraw's middle 32 px (where the F frame was placed), shifted up to 2 px to best cover the F frame"""
    big = np.array(Image.open(RD / f"{view}_seed{seed}_64.png").convert("RGBA"))
    best = None
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            c = big[16 + dy:48 + dy, 16 + dx:48 + dx]
            a, b = c[..., 3] > 127, ref
            iou = (a & b).sum() / (a | b).sum()
            if best is None or iou > best[0]:
                best = (iou, c, (dy, dx))
    return palette_index(best[1]), best[2], round(float(best[0]), 2)


def f_frame(view):
    sheet = np.array(Image.open(cm.OUT / "F" / "cavalier_map.png").convert("RGBA"))
    x, y, w, h = json.loads((cm.OUT / "F" / "cavalier_map.json").read_text())[view]
    cell = sheet[y:y + h, x:x + w]
    return ~(cell[..., :3] == (255, 0, 255)).all(-1)


def colour_at(idx, y, x):
    """the redraw's colour at a pixel: an inner ink line becomes the darker step of what it divides (ART_STYLE);
    the redraw's own silhouette line is skipped (F draws the outline)"""
    c = idx[y, x]
    near = [idx[v, u] for v, u in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if 0 <= v < 32 and 0 <= u < 32]
    if not c or 0 in near:
        return 0
    if c != L["o"]:
        return c
    rest = [q for q in near if q != L["o"]]
    return DARKER[Counter(rest).most_common(1)[0][0]] if rest else 0


def fits(key, colour, facing, before):
    """keep a sample only where it belongs on that component"""
    part = key[0]
    if part == f.HEAD:
        if facing == "down":                    # bangs over the forehead are fine, not over the cheeks; the eyes are F's
            return colour in SKIN or (colour in HAIR and (before in HAIR or key[1][1] <= 9))
        return (colour in HAIR) == (before in HAIR) and colour in HAIR | SKIN   # side and back: F's hairline
    if part == f.TORSO:
        return colour not in SKIN
    return True


def samples():
    found = defaultdict(list)                                            # key -> [(score, facing, colour, x)]
    report = {}
    for facing, (clip, i) in SAMPLE.items():
        f.LABELS = {}
        vol = f.pose(clip, i)
        labels, f.LABELS = f.LABELS, None
        packed, where, mirrored = f.view(vol, facing)
        view = cm.key(clip, facing, i)
        ref = f_frame(view)
        cells = {}
        for part, seed in SEED[facing].items():
            cells[part], shift, iou = registered(view, seed, ref)
            report[f"{view} seed {seed}"] = dict(shift=shift, silhouette_iou=iou)
        for y, x in zip(*np.nonzero(packed)):
            key = labels.get(int(where[y, x]))
            if key is None or key[0] == "sword":
                continue
            if mirrored and isinstance(key[1], tuple):                   # the left view shows the mirror voxel
                key = (key[0], (31 - key[1][0], key[1][1], key[1][2]))
            colour = colour_at(cells.get(key[0], cells["*"]), y, x)
            before = int(packed[y, x] % 100)
            if not colour or not fits(key, colour, facing, before):
                continue
            score = 0.0
            if isinstance(key[1], tuple):                                # a head or torso voxel: how squarely it faces
                vx, vy, vz = key[1]
                n = np.array((vx - 15.5, vz - 15.5))
                score = float(n @ LOOKS[facing] / (np.linalg.norm(n) + 1e-9))
            found[key].append((score, facing, colour, key[1][0] if isinstance(key[1], tuple) else 0))
    return found, report


def choose(found):
    tex = {}
    # legs and boots keep F's own design (updated 2026-12-18 at the user's request; the redraws were made from the old
    # legs). Arms: thin, so single samples are noisy. Pool them per band of F's own design (method_f.ARM / LEG)
    # and take the redraw's colour only where at least half the band agrees; otherwise the band keeps F's colour.
    bands = {}
    for key in found:
        if key[0] == "arm":
            edges = [band[0] for band in f.ARM]
            bands.setdefault((key[0], next(n for n, u in enumerate(edges) if key[1] / 10 <= u + 1e-9)), []).append(key)
    for members in bands.values():
        votes = Counter(c for k in members for _, _, c, _ in found[k] if c != L["o"])
        if votes:
            colour, n = votes.most_common(1)[0]
            if n >= 0.5 * sum(votes.values()):
                for k in members:
                    tex[k] = colour
    rigid = {k for k in found if isinstance(k[1], tuple)}
    for key in rigid:                                                    # head and torso: one colour per mirror pair
        part, (x, y, z) = key
        twin = (part, (31 - x, y, z))
        pool = found[key] + found.get(twin, [])
        # the face is designed from the front: on the head the front redraw wins wherever it saw the voxel. Otherwise
        # the squarest view first, then the cleaner redraw, then the side away from the sword (x > 15.5)
        best = max(pool, key=lambda s: (part == f.HEAD and s[1] == "down", round(s[0], 2), -PRIORITY.index(s[1]),
                                        s[3] > 15.5))
        tex[key] = tex[twin] = best[2]
    return tex


def fill(tex):
    """voxels no chosen view saw (the sides) take the nearest textured voxel's colour (hair from hair, skin from skin)"""
    for part, vox in ((f.HEAD, f.HEAD_VOX), (f.TORSO, f.TORSO_VOX)):
        done = {k[1]: c for k, c in tex.items() if k[0] == part and isinstance(k[1], tuple)}
        for p, c in vox.items():
            if p in done:
                continue
            same = [(abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]), d) for q, d in done.items()
                    if part != f.HEAD or (d in HAIR) == (c in HAIR)]
            if same:
                tex[(part, p)] = min(same)[1]
    return tex


def clean(tex, passes=2):
    """stray colours on the head and torso: a surface voxel whose colour none of its surface neighbours share takes
    their most common colour. Done on the model, so every frame and angle gets the same clean-up (and it stays
    symmetric: each pass reads the old texture only)."""
    for _ in range(passes):
        new = dict(tex)
        for part, vox in ((f.HEAD, f.HEAD_VOX), (f.TORSO, f.TORSO_VOX)):
            surface = {p for p in vox if any((p[0] + dx, p[1] + dy, p[2] + dz) not in vox
                                             for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0),
                                                                (0, 0, 1), (0, 0, -1)))}
            for p in surface:
                c = tex.get((part, p), vox[p])
                near = [tex.get((part, q), vox[q]) for q in
                        ((p[0] + dx, p[1] + dy, p[2] + dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1))
                        if q != p and q in surface]
                if near and c not in near:
                    new[(part, p)] = Counter(near).most_common(1)[0][0]
        tex = new
    return tex


def loose(rgba, packed):
    """pixels inside the figure whose colour none of their 8 neighbours share (the audit's stray count)"""
    n = 0
    for a, p in zip(rgba, packed):
        fig = p > 0
        for y, x in zip(*np.nonzero(fig)):
            c = a[y, x, :3]
            if not any(fig[v, u] and (a[v, u, :3] == c).all() for v in range(max(0, y - 1), min(32, y + 2))
                       for u in range(max(0, x - 1), min(32, x + 2)) if (v, u) != (y, x)):
                n += 1
    return n


def main():
    t0 = time.time()
    found, report = samples()
    f.TEX = fill(choose(found))
    _, packed0, rgba0 = f.render()
    # clean() on the model was tried (2026-12-18): it averaged away the redraws' armour detail. Strays are cleaned
    # per frame by map.kiln tidy instead (lone pixels on every part but the head and sword, lone line dots).
    keys, packed, rgba = f.render()
    frames = {cm.key(*k): rgba[n] for n, k in enumerate(keys)}
    used = {tuple(c) for a in frames.values() for c in a[a[..., 3] > 0][:, :3]}
    finish.write("G", frames, dict(build_seconds=round(time.time() - t0, 2), registration=report,
                                   textured_keys=len(f.TEX),
                                   stray_pixels=dict(before_clean=loose(rgba0, packed0), after=loose(rgba, packed)), colours_outside_palette=len(used - set(PAL))))
    cells = []
    for view in ("idle_down_0", "walk_right_1", "walk_up_1", "walk_left_1"):
        row = [rgba[[cm.key(*k) for k in keys].index(view)]]
        for seed in (4, 7):
            big = np.array(Image.open(RD / f"{view}_seed{seed}_64.png").convert("RGBA"))
            row.append(big[16:48, 16:48])
        cells.append(np.concatenate(row, 1))
    g = np.concatenate(cells, 0)
    a = g[..., 3:] / 255
    flat = (g[..., :3] * a + np.array((90, 130, 80)) * (1 - a)).astype(np.uint8)
    Image.fromarray(flat).resize((flat.shape[1] * 8, flat.shape[0] * 8), 0).save(cm.OUT / "G" / "vs_seeds.png")


if __name__ == "__main__":
    main()
