"""
Nature tiles from RD Flow 64 candidates (rdflow/raw/), recoloured per biome. Called by tilegen.build().

Raw candidates are locked to master-palette colours, so every pixel is a (family, step) pair. A biome is a remap of
those pairs onto its own role families: the same oak is jade in the riverlands and its leaves plum on the plains.

  grounds   64 px candidates quilted (minimum-error seams, wrapping) into a seamless 128 px field
  objects   candidates scaled down by majority colour, re-outlined, and composed into 32 x 48 cells whose top
            16 px overhang the tile above
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RAW = HERE / "rdflow" / "raw"
MASTER = {k: [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in v] for k, v in json.loads(
    (HERE.parents[1] / "graphics" / "master_palette.json").read_text()).items()}
INK_DARK = MASTER["ink"][7]

TILE, TALL = 32, 48
TEX_SIZE = 128
INTERIOR = {"keep", "city"}

# seeds used from each asset (chosen by eye from the contact sheets); missing = all
PICKS: dict[str, list[int]] = {"knoll": [1, 3, 4, 6], 
    "field": [2, 3, 4, 6, 8],
    "road": [1, 2, 3, 5, 6],
    "sand": [1, 3, 6, 7, 8],
    "water": [1, 3, 6, 8],
    "fort": [1, 2, 3, 4, 5],
    "door": [1, 3, 4, 6, 7],
    "gate": [7, 8],
    "oak": [1, 2, 3, 5, 6, 7, 8],
    "house_tile_front": [2, 3, 4, 5, 7, 8],
    "willow": [1, 2, 3, 5, 7, 8], "apple": [1, 3, 5, 6, 8], "birch": [3, 5, 7], "alder": [1, 4, 5, 7, 8],
    "crag": [1, 2, 3, 5, 7], "snowcrag": [1, 3, 4, 7],
    "stairs_front": [5], "stairs_side": [5], "keep_big": [4],
    "wall_ashlar": [1, 4, 8], "wall_palisade": [1, 2, 6, 8], "bank": [2, 7],
    "house_tile_long": [1, 2, 4, 5, 7, 8],
    "house_thatch_long": [1, 4, 8],
    "house_tile": [2, 3, 6, 7, 8],
    "house_thatch": [1, 2, 3, 5, 6, 7],
    "stump": [1, 2, 5, 6, 7, 8],
    "cliff": [1, 3, 6, 7],
    "stairs": [2, 5, 8],
    "floor": [1, 4, 7],
}


@lru_cache(maxsize=None)
def raws(name: str) -> tuple:
    files = sorted((RAW / name).glob("*.png"), key=lambda p: int(p.stem))
    keep = PICKS.get(name)
    imgs = [np.asarray(Image.open(p).convert("RGBA")) for p in files if keep is None or int(p.stem) in keep]
    b = TRIM.get(name)
    if b:           # candidates that drew a border round themselves: mirror the interior over it
        imgs = [np.pad(a[b:-b, b:-b], ((b, b), (b, b), (0, 0)), mode="reflect") for a in imgs]
    return tuple(imgs)


TRIM = {"floor": 4}


def _family(roles: dict, role: str) -> list:
    """The role's five colours, light -> dark."""
    fam = roles[role]
    ink = MASTER["ink"]
    return {"ink_lo": ink[3:8], "ink_mid": ink[1:6], "ink_hi": ink[0:5]}.get(fam) or MASTER[fam]


def recolour(img: np.ndarray, table: dict) -> np.ndarray:
    out = img.copy()
    for src, dst in table.items():
        out[np.all(img[..., :3] == src, -1), :3] = dst
    return out


# ─── grounds ────────────────────────────────────────────────────────────────

# texture -> (role, source family, source steps). Source steps map onto the same steps of the role's family.
GROUNDS = {
    "plain": ("grass", "ground", "jade", (0, 1, 2, 3)),
    "field": ("field", "field", "gold", (1, 2, 3)),
    "road": ("road", "road", "umber", (0, 1, 2)),
    "sand": ("sand", "sand", "ink", (1, 2, 3, 4)),
    "bog": ("bog", "bog", "umber", (1, 2, 3, 4)),
    "snow": ("snow", "snow", "ink", (0, 1, 2)),
    "water": ("water", "water", "cerulean", (1, 2, 3)),
    "shallows": ("water", "shallows", "cerulean", (1, 2, 3)),
    "rockground": ("rockground", "rock", "slate", (1, 2, 3)),
}
# families with big hue jumps between steps get their ground steps squeezed together
SQUEEZE = {("plain", "jade"): (1, 1, 1, 2), ("bog", "umber"): (2, 3, 3, 4), ("plain", "gold"): (1, 1, 2, 2), ("plain", "gale"): (1, 2, 2, 3), ("field", "jade"): (0, 1, 2),
           ("shallows", "gale"): (1, 2, 3), ("shallows", "cerulean"): (0, 1, 2), ("road", "gold"): (1, 2, 2), ("road", "ink_mid"): (1, 2, 3)}


BIOME_STEPS = {("bog", "fen"): (1, 1, 1, 2), ("plain", "darkwood"): (2, 2, 2, 3), ("plain", "heights"): (2, 3, 3, 3), ("plain", "crimson"): (1, 1, 2, 2)}


def _seam(err: np.ndarray) -> np.ndarray:
    """Minimum-error vertical cut through err [h, w]; True = keep the existing pixel (left of the cut)."""
    h, w = err.shape
    cost = err.astype(np.float64).copy()
    for y in range(1, h):
        p = np.pad(cost[y - 1], 1, constant_values=np.inf)
        cost[y] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    keep = np.zeros((h, w), bool)
    x = int(np.argmin(cost[-1]))
    for y in range(h - 1, -1, -1):
        keep[y, :x] = True
        if y:
            lo, hi = max(0, x - 1), min(w, x + 2)
            x = lo + int(np.argmin(cost[y - 1, lo:hi]))
    return keep


def quilt(sources: tuple, seed: int, size: int = 128, patch: int = 40, lap: int = 8) -> np.ndarray:
    rng = np.random.default_rng(seed)
    step = patch - lap
    n = size // step
    out = np.zeros((size, size, 3), np.int32)
    done = np.zeros((size, size), bool)
    for j in range(n):
        for i in range(n):
            ys = (np.arange(patch) + j * step) % size
            xs = (np.arange(patch) + i * step) % size
            cur, have = out[np.ix_(ys, xs)], done[np.ix_(ys, xs)]
            best, best_e = None, None
            for _ in range(60):
                s = sources[rng.integers(len(sources))]
                y0, x0 = rng.integers(0, 64 - patch + 1, 2)
                c = s[y0:y0 + patch, x0:x0 + patch, :3].astype(np.int32)
                e = (((c - cur) ** 2).sum(-1) * have).sum()
                if best is None or e < best_e:
                    best, best_e = c, e
            err = ((best - cur) ** 2).sum(-1)
            old = np.zeros_like(have)
            if i > 0:
                old[:, :lap] |= _seam(err[:, :lap])
            if j > 0:
                old[:lap] |= _seam(err[:lap].T).T
            if i == n - 1:      # wraps onto the first column
                old[:, -lap:] |= ~_seam(err[:, -lap:])
            if j == n - 1:
                old[-lap:] |= ~_seam(err[-lap:].T).T
            take = ~(old & have)
            cur = np.where(take[..., None], best, cur)
            out[np.ix_(ys, xs)] = cur
            done[np.ix_(ys, xs)] = True
    return out.astype(np.uint8)


def ground_texture(name: str, roles: dict, biome: str, seed: int):
    """RGBA uint8 128 x 128, or None when this texture stays procedural."""
    if name not in GROUNDS or (biome in INTERIOR and name in ("plain", "rockground")):
        return None
    asset, role, src, steps = GROUNDS[name]
    srcs = raws(asset)
    if not srcs:
        return None
    fam = _family(roles, role)
    dst = BIOME_STEPS.get((name, biome)) or SQUEEZE.get((name, roles[role]), steps)
    img = recolour(quilt(srcs, seed), {MASTER[src][a]: fam[b] for a, b in zip(steps, dst)})
    return np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])


# ─── objects ────────────────────────────────────────────────────────────────

def shrink(img: np.ndarray, height: int) -> np.ndarray:
    """Crop to the subject and scale it to `height` px, each output pixel taking the commonest colour under it."""
    ys, xs = np.nonzero(img[..., 3] > 127)
    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = img.shape[:2]
    oh, ow = height, max(1, round(w * height / h))
    ey, ex = np.linspace(0, h, oh + 1), np.linspace(0, w, ow + 1)
    out = np.zeros((oh, ow, 4), np.uint8)
    for y in range(oh):
        for x in range(ow):
            b = img[int(ey[y]):max(int(ey[y]) + 1, int(np.ceil(ey[y + 1]))),
                    int(ex[x]):max(int(ex[x]) + 1, int(np.ceil(ex[x + 1])))].reshape(-1, 4)
            solid = b[b[:, 3] > 127][:, :3]
            if len(solid) * 2 < len(b):
                continue
            inner = solid[~np.all(solid == INK_DARK, -1)]        # the outline is redrawn below
            pool = inner if len(inner) else solid
            cols, counts = np.unique(pool, axis=0, return_counts=True)
            out[y, x, :3] = cols[np.argmax(counts)]
            out[y, x, 3] = 255
    out = np.pad(out, ((1, 1), (1, 1), (0, 0)))
    a = out[..., 3] > 0
    grow = a.copy()
    grow[1:] |= a[:-1]
    grow[:-1] |= a[1:]
    grow[:, 1:] |= a[:, :-1]
    grow[:, :-1] |= a[:, 1:]
    out[grow & ~a] = (*INK_DARK, 255)
    return out


def shrink_to(img: np.ndarray, h: int, w: int) -> np.ndarray:
    """Crop to the subject and fit it to h x w exactly (the two axes scale independently), commonest colour wins."""
    ys, xs = np.nonzero(img[..., 3] > 127)
    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ey, ex = np.linspace(0, img.shape[0], h + 1), np.linspace(0, img.shape[1], w + 1)
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            b = img[int(ey[y]):max(int(ey[y]) + 1, int(np.ceil(ey[y + 1]))),
                    int(ex[x]):max(int(ex[x]) + 1, int(np.ceil(ex[x + 1])))].reshape(-1, 4)
            solid = b[b[:, 3] > 127][:, :3]
            if len(solid) * 2 < len(b):
                continue
            cols, counts = np.unique(solid, axis=0, return_counts=True)
            out[y, x, :3] = cols[np.argmax(counts)]
            out[y, x, 3] = 255
    return out


def _paste(cell: np.ndarray, spr: np.ndarray, cx: float, base: int) -> None:
    h, w = spr.shape[:2]
    x0, y0 = int(round(cx - w / 2)), base - h
    x0 = min(max(x0, 0), TILE - w) if w <= TILE else (TILE - w) // 2
    sy, sx = max(0, -y0), max(0, -x0)
    ey, ex = min(h, cell.shape[0] - y0), min(w, cell.shape[1] - x0)
    part = spr[sy:ey, sx:ex]
    view = cell[y0 + sy:y0 + ey, x0 + sx:x0 + ex]
    m = part[..., 3] == 255
    view[m] = part[m]


def _shadow(cell: np.ndarray, cx: float, cy: float, rx: float, ry: float) -> None:
    yy, xx = np.mgrid[:cell.shape[0], :cell.shape[1]]
    m = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1) & (cell[..., 3] == 0)
    cell[m] = (*INK_DARK, 128)


def compose(rng, items) -> np.ndarray:
    """items: (asset, height, centre x, baseline y in the 48 px cell). Drawn back to front, shadows first."""
    cell = np.zeros((TALL, TILE, 4), np.uint8)
    placed = []
    for asset, height, cx, base in items:
        srcs = raws(asset)
        src = srcs[rng.integers(len(srcs))]
        if rng.uniform() < 0.3 and asset not in ("crag", "snowcrag"):
            height = max(6, height - int(rng.integers(1, 3)))
        placed.append((shrink(src, height), cx + rng.uniform(-1.5, 1.5), base))
    placed.sort(key=lambda p: p[2])
    for spr, cx, base in placed:
        _paste(cell, spr, cx, base)
    for spr, cx, base in placed:
        rx = min(spr.shape[1] * 0.38, TILE - 2 - (cx + 3))          # kept inside the cell, or it ends in a straight cut
        _shadow(cell, cx + 3, base - 2, max(rx, 4), max(2.0, spr.shape[1] * 0.12))
    return cell


TREES = {       # biome -> the species of its woods
    "frontier": ["birch", "birch", "oak", "birch"],
    "riverlands": ["willow", "oak", "willow", "willow"],
    "thornwick": ["apple", "apple", "oak", "apple"],
    "crimson": ["hawthorn", "hawthorn", "oak", "hawthorn"],
    "fen": ["alder", "willow", "alder", "willow"],
    "darkwood": ["oak", "pine", "pine", "oak"],
    "heights": ["pine", "pine", "pine", "pine"],
    "coast": ["pine", "birch", "pine", "oak"],
    "city": ["oak", "oak", "apple", "oak"],
    "keep": ["oak", "oak", "oak", "oak"],
}
# species -> (height of a whole tree in px, share of it that is crown)
SPECIES = {"oak": (42, .68), "willow": (42, .80), "pine": (50, .84), "birch": (43, .66), "apple": (35, .68),
           "alder": (41, .70), "hawthorn": (37, .68)}
BARE = {"alder"}            # too open to make a closed canopy


def forest_cells(rng, biome: str) -> dict:
    """Whole trees for the front of a wood and crowns for everything behind it. The renderer arranges them."""
    kinds = TREES[biome]
    leafy = [k for k in kinds if k not in BARE] or kinds
    out = {"tree": [], "crown": []}
    for v in range(8):
        for name, pool, cw, ch in (("tree", kinds, 48, 56), ("crown", leafy, 48, 48)):
            kind = pool[v % len(pool)]
            height, frac = SPECIES[kind]
            height += int(rng.integers(-4, 3))
            srcs = raws(kind)
            src = srcs[rng.integers(len(srcs))]
            spr = shrink(src, height)
            if spr.shape[1] > cw:
                spr = shrink(src, int(height * cw / spr.shape[1]) - 2)
            if name == "crown":
                spr = spr[:int(spr.shape[0] * frac)]
            h, w = spr.shape[:2]
            cell = np.zeros((ch, cw, 4), np.uint8)
            x0, y0 = (cw - w) // 2, ch - 2 - h
            cell[y0:y0 + h, x0:x0 + w] = spr
            if name == "tree":
                _shadow(cell, cw / 2 + 4, ch - 4, min(w * 0.4, 16), 3.5)
            out[name].append(cell)
    return out


def copse_cells(rng, biome: str) -> list:
    """Forest a unit can walk into: one or two young trees on their own tile, with ground showing round them."""
    kinds = TREES[biome]
    cells = []
    for v, lay in enumerate(([(33, 16, 43)], [(31, 14, 45)], [(35, 16, 44)], [(25, 22, 36), (28, 11, 46)],
                             [(32, 18, 43)], [(30, 15, 44)], [(34, 17, 45)], [(24, 10, 37), (27, 21, 46)])):
        cell = np.zeros((48, 32, 4), np.uint8)
        for height, x, base in lay:
            srcs = raws(kinds[int(rng.integers(len(kinds)))])
            src = srcs[rng.integers(len(srcs))]
            spr = shrink(src, height)
            if spr.shape[1] > 28:
                spr = shrink(src, int(height * 28 / spr.shape[1]))
            _shadow(cell, x + 3, base - 2, spr.shape[1] * 0.38, 2.5)
            _paste(cell, spr, x, base)
        cells.append(cell)
    return cells


def canopy(roles: dict, biome: str, seed: int):
    """RGBA 128 x 128 of closed forest roof, built from the crowns of the biome's own trees and seamless on both axes.
    The renderer lays it over forest along the map border and in the depth of large woods."""
    if not all(raws(k) for k in set(TREES[biome])):
        return None
    kinds = [k for k in TREES[biome] if k not in BARE] or TREES[biome]
    rng = np.random.default_rng(seed)
    leaf, trunk = _family(roles, "leaf"), _family(roles, "trunk")
    table = {}
    for i in range(5):
        table[MASTER["jade"][i]] = leaf[i]
        table[MASTER["umber"][i]] = trunk[i] if i < 2 else leaf[4]
    size = TEX_SIZE
    out = np.zeros((size, size, 3), np.uint8)
    out[:] = INK_DARK
    spots = []
    rows, cols = 11, 8
    for j in range(rows):
        for i in range(cols):
            x = i * size / cols + (j % 2) * size / cols / 2 + rng.uniform(-3.5, 3.5)
            y = j * size / rows + rng.uniform(-3, 3)
            spots.append((y % size, x % size))
    for y, x in sorted(spots):
        kind = kinds[rng.integers(len(kinds))]
        srcs = raws(kind)
        spr = shrink(srcs[rng.integers(len(srcs))], int(rng.integers(31, 39)))
        spr = spr[:int(spr.shape[0] * SPECIES[kind][1])]
        h, w = spr.shape[:2]
        ys = (np.arange(h) + int(y)) % size
        xs = (np.arange(w) + int(x - w / 2)) % size
        view = out[np.ix_(ys, xs)]
        m = spr[..., 3] == 255
        view[m] = spr[..., :3][m]
        out[np.ix_(ys, xs)] = view
    out = recolour(out, table)
    return np.dstack([out, np.full((size, size), 255, np.uint8)])


LAYOUTS = {     # object -> four variants of (height, x, baseline) lists
    "brush": [[(13, 10, 35), (15, 21, 46)], [(15, 20, 37), (12, 9, 46)],
              [(12, 9, 33), (13, 23, 38), (14, 14, 47)], [(17, 16, 44)]],
    "reeds": [[(19, 8, 28), (23, 23, 37), (17, 12, 47)], [(21, 22, 30), (18, 8, 39), (22, 20, 47)],
              [(17, 14, 26), (22, 7, 41), (19, 25, 45)], [(22, 17, 33), (16, 6, 45), (18, 26, 47)]],
    "rubble": [[(9, 10, 33), (10, 23, 41), (8, 12, 46)], [(10, 21, 31), (9, 8, 40), (8, 23, 47)],
               [(8, 16, 30), (10, 9, 44), (9, 24, 43)], [(10, 13, 35), (8, 25, 38), (9, 19, 46)]],
    "hill": [[(15, 16, 44)], [(14, 15, 43)], [(16, 17, 45)], [(13, 16, 44)]],
    "mountain": [[(43, 16, 47)], [(39, 16, 47)], [(45, 16, 48)], [(41, 16, 47)]],
    "obstacle": [[(36, 16, 46)], [(33, 16, 45)], [(38, 16, 47)], [(34, 16, 46)]],
}


PROP_HEIGHT = {"tuft": 13, "flowers": 13, "fern": 15, "stump": 16, "log": 13, "mushrooms": 11, "stones": 10, "bones": 15}
SCATTER = {     # biome -> the props its open ground draws from. Only things nobody would mistake for an obstacle.
    "frontier":   ["tuft"] * 7 + ["flowers"] * 3,
    "riverlands": ["tuft"] * 6 + ["flowers"] * 4,
    "thornwick":  ["tuft"] * 8 + ["flowers"] * 2,
    "crimson":    ["tuft"] * 6 + ["flowers"] * 4,
    "fen":        ["tuft"] * 10,
    "darkwood":   ["tuft"] * 10,
    "heights":    ["tuft"] * 10,
    "coast":      ["tuft"] * 10,
}


def reed_cells(rng, n: int = 4) -> list:
    """Reeds are all thin stalks: majority-colour shrinking and an outline turn them into blobs, so they are sampled
    pixel for pixel, unoutlined, with the bright gold knocked back to straw."""
    srcs = raws("reeds")
    gold, jade = MASTER["gold"], MASTER["jade"]
    cells = []
    for _ in range(n):
        cell = np.zeros((48, 32, 4), np.uint8)
        spots = [(27, 9, 33), (31, 22, 39), (25, 11, 47), (22, 25, 47)]
        for h, x, base in spots:
            src = srcs[rng.integers(len(srcs))]
            ys, xs = np.nonzero(src[..., 3] > 127)
            src = src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            if rng.random() < .5:
                src = src[:, ::-1]
            h += int(rng.integers(-2, 3))
            w = max(1, round(src.shape[1] * h / src.shape[0] * .72))
            spr = src[(np.arange(h) * src.shape[0]) // h][:, (np.arange(w) * src.shape[1]) // w].copy()
            rgb = spr[..., :3]
            for i, c in enumerate(gold):
                hit = (rgb == np.asarray(c, np.uint8)).all(-1)
                rgb[hit] = jade[min(i, 3)] if rng.random() < .35 else MASTER["umber"][min(i + 1, 4)]
            x0 = int(np.clip(x - w // 2 + rng.integers(-2, 3), 0, max(0, 32 - w)))
            spr = spr[:, :32 - x0]
            view = cell[base - h:base, x0:x0 + spr.shape[1]]
            m = spr[..., 3] > 127
            view[m] = spr[m]
            view[m, 3] = 255
        cells.append(cell)
    return cells


def scatter(rng, biome: str) -> list:
    cells = []
    for asset in SCATTER.get(biome, ()):
        srcs = raws(asset)
        if not srcs:
            continue
        cell = np.zeros((TILE, TILE, 4), np.uint8)
        spr = shrink(srcs[rng.integers(len(srcs))], PROP_HEIGHT[asset])
        _paste(cell, spr, TILE / 2, 26)
        _shadow(cell, TILE / 2 + 2, 25, spr.shape[1] * 0.42, 2.0)
        cells.append(cell)
    return cells


def objects(roles: dict, biome: str, seed: int) -> dict:
    """name -> [4 RGBA uint8 cells of 32 x 48]; only the objects whose candidates exist."""
    leaf, trunk, rock = _family(roles, "leaf"), _family(roles, "trunk"), _family(roles, "rock")
    ground = _family(roles, "ground")
    table = {}
    for i in range(5):
        table[MASTER["jade"][i]] = leaf[i]
        table[MASTER["umber"][i]] = trunk[i]
        table[MASTER["slate"][i]] = rock[i]
    for i in range(3):
        table[MASTER["ink"][i]] = _family(roles, "snow")[i]
    out = {}
    rng = np.random.default_rng(seed)

    def colour(cells, t=table):
        return [recolour(c, t) for c in cells]

    if all(raws(t) for t in set(TREES[biome])):
        for name, cells in forest_cells(rng, biome).items():
            out[name] = colour(cells)
        out["forest"] = colour(copse_cells(rng, biome))
    props = scatter(rng, biome)
    if props:
        out["decor"] = colour(props)
    asset_of = {"brush": "bush", "reeds": "reeds", "rubble": "stones", "hill": "knoll",
                "mountain": "snowcrag" if biome == "heights" else "crag"}
    if biome in ("crimson", "heights", "darkwood"):
        asset_of["obstacle"] = "menhir"
    else:
        asset_of["obstacle"] = "crates"
    for name, asset in asset_of.items():
        if not raws(asset) or (name == "hill" and biome in INTERIOR):
            continue
        if name == "mountain":
            cells = []
            for height in (40, 44, 37, 46, 39, 42, 35, 45):
                srcs = raws(asset)
                src = srcs[rng.integers(len(srcs))]
                spr = shrink(src, height)
                if spr.shape[1] > 48:
                    spr = shrink(src, int(height * 48 / spr.shape[1]) - 2)
                h, w = spr.shape[:2]
                cell = np.zeros((48, 48, 4), np.uint8)
                cell[48 - h:, (48 - w) // 2:(48 - w) // 2 + w] = spr
                cells.append(cell)
            out[name] = colour(cells)
            continue
        if asset == "reeds":
            out[name] = colour(reed_cells(rng), {k: v for k, v in table.items() if k not in MASTER["umber"]})
            continue
        t = table
        if asset == "crates":       # timber stays timber whatever colour the biome's tree trunks are
            t = {}
        if name == "hill":
            t = {**table, **{MASTER["jade"][i]: ground[i] for i in range(5)}}
        lays = [[(26, 16, 45)], [(24, 16, 44)], [(27, 16, 46)], [(25, 16, 45)]] if asset == "crates" else LAYOUTS[name]
        cells = [compose(rng, [(asset, h, x, b) for h, x, b in lay]) for lay in lays]
        out[name] = colour(cells, t)
    return out
