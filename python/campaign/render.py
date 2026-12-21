"""
Bake a campaign map into one RGB image from the master tilesheet (graphics/tilesets/master.png + .json, see campaign.mastersheet).

    python -m campaign.render a1_mill [more ids] [--scale 2]   -> graphics/map_renders/<id>.png

The game blits the baked image (scaled by an integer, nearest neighbour) instead of drawing tile by tile.

Steps
  1. ground: each terrain picks a ground texture; tile (x, y) copies texture cell (x % 4, y % 4), so neighbours of
     the same ground join seamlessly.
  2. boundaries: soft grounds are sampled through a noise warp, so two soils meet along a wandering line.
  3. water edges: a one-step-darker bank on land pixels touching water, a light line on the water side.
  4. objects (trees, walls, houses ...): walls and cliffs pick a face or top tile from the tile below; bridges pick
     their direction from the water beside them. Alpha 128 pixels darken the ground one step (cast shadows).
  5. light: one sun per map (campaign.sun) sets the lit side, casts every shadow and grades for the time of day.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from campaign import atlas, cliffs, flavour, landforms, mapfile, sun

GFX = Path(__file__).resolve().parents[1] / "graphics"
TILESETS = GFX / "tilesets"
RENDERS = GFX / "map_renders"
T = 32

INTERIOR = {"keep", "city"}
GROUND_ORDER = ["plain", "field", "snow", "sand", "road", "bog", "rockground", "floor", "shallows", "water"]
WATERY = {"water", "shallows"}
OBJECT_OF = {"T": "forest", "t": "brush", "h": "hill", "M": "mountain", "r": "reeds", "+": "door", "G": "gate",
             "F": "fort", "H": "house", "I": "pillar", "S": "stairs", "x": "rubble", "c": "chest", "o": "obstacle"}
# art is drawn lit from the upper left; with the sun in the east these are mirrored
FLIPS = {"forest", "tree", "crown", "brush", "reeds", "rubble", "mountain", "hill", "obstacle", "pillar", "fort", "chest", "decor",
         "house", "house_F", "house_W", "house_L", "house_R", "keep"}
TURNED = {"house_L": "house_R", "house_R": "house_L"}


def _facing(name: str, side: float):
    return (TURNED.get(name, name), True) if side > 0 and name in FLIPS else (name, False)

# broadleaf stands that have turned: (colour, how much of the map's woodland)
AUTUMN = {"frontier": ((186, 142, 56), .3), "thornwick": ((190, 112, 48), .42), "crimson": ((172, 74, 48), .45),
          "riverlands": ((168, 160, 66), .25), "darkwood": ((150, 118, 50), .2)}
LEAVES_ON = {"tree", "crown", "forest"}


def _turn(spr: np.ndarray, tint) -> np.ndarray:
    """Recolour the green pixels of a tree sprite, keeping its shading."""
    f = spr[..., :3].astype(np.float32)
    green = (f[..., 1] > f[..., 0] * 1.04) & (spr[..., 3] == 255)
    lum = f.mean(-1, keepdims=True) / 95
    out = spr.copy()
    out[..., :3][green] = np.clip(f * .2 + np.asarray(tint, np.float32) * lum * .8, 0, 255)[green].astype(np.uint8)
    return out


def ground_of(ch: str, biome: str) -> str:
    inside = biome in INTERIOR
    if ch in ".TWthHFxoc":
        return "floor" if biome == "keep" else ("road" if biome == "city" and ch == "." else "plain")
    return {",": "field", ":": "road", "s": "sand", "%": "bog", "*": "snow", "~": "water", "=": "shallows",
            "b": "water", "r": "bog" if biome == "fen" else "shallows", "C": "rockground", "M": "rockground",
            "_": "floor", "I": "floor", "S": "floor" if inside else "rockground",
            "#": "floor", "+": "floor", "G": "road"}[ch]


@lru_cache(maxsize=None)
def tileset(biome: str):
    sheet, master = flavour.master()
    index = master["biomes"][biome]
    darker = {}
    for k, v in index["darker"].items():
        darker[tuple(int(k[i:i + 2], 16) for i in (1, 3, 5))] = tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
    return sheet, index, darker


def _darken(img: np.ndarray, mask: np.ndarray, darker: dict) -> None:
    """Shift every masked pixel one step down its colour family (colours without a darker step stay)."""
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return
    px = img[ys, xs]
    keys = [tuple(p) for p in px.tolist()]
    img[ys, xs] = np.asarray([darker.get(k, k) for k in keys], np.uint8)


def _hash(x, y, s=0):
    h = (x * 374761393 + y * 668265263 + s * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) & 0xFFFF


def _noise(h: int, w: int, cell: int, seed: int) -> np.ndarray:
    """Smooth value noise in [0, 1]."""
    g = np.random.default_rng(seed).random((h // cell + 2, w // cell + 2))
    y, x = np.arange(h) / cell, np.arange(w) / cell
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
    a, b = g[y0][:, x0], g[y0][:, x0 + 1]
    c, d = g[y0 + 1][:, x0], g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def grounds_of(rows: list[str], biome: str) -> list[list[str]]:
    """Ground per cell. A thing standing on the map takes the ground most of its neighbours have, so a chest in a
    courtyard sits on flagstones and a bush on a street sits on the street."""
    out = [[ground_of(c, biome) for c in row] for row in rows]
    things = "thHFxocTW" + ("" if biome in INTERIOR else "I")
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch not in things:
                continue
            votes: dict[str, int] = {}
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < len(rows) and 0 <= xx < len(row) and rows[yy][xx] in ".,:s%*_":
                        g = ground_of(rows[yy][xx], biome)
                        votes[g] = votes.get(g, 0) + (2 if dx == 0 or dy == 0 else 1)
            if votes:
                out[y][x] = max(votes, key=votes.get)
    # a cliff is cut out of the ground around it, so it sits on that ground
    todo = {(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in "CM"}
    while todo:
        found = {}
        for x, y in todo:
            votes = {}
            for xx, yy in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= yy < len(rows) and 0 <= xx < len(rows[0]) and (xx, yy) not in todo and rows[yy][xx] in ".,:s*_TtWhxCM%" and out[yy][xx] not in WATERY:
                    votes[out[yy][xx]] = votes.get(out[yy][xx], 0) + 1
            if votes:
                found[x, y] = max(votes, key=votes.get)
        if not found:
            break
        for (x, y), g in found.items():
            out[y][x] = g
            todo.discard((x, y))
    return out


def _shorelines(gid: np.ndarray, gtile: np.ndarray, rows, rank: dict, seed: int) -> None:
    """Let water boundaries curve through tiles. The middle of every tile keeps its own ground, so what a unit can
    do there stays readable; built edges (walls, roads, bridges, floors) keep their lines."""
    wet_ranks = [rank[g] for g in WATERY]
    wet = np.isin(gtile, wet_ranks)
    if not wet.any() or wet.all():
        return
    h, w = gtile.shape
    free = np.asarray([[c in ".,~=rtTWhx%s*" for c in r] for r in rows])
    near_wet, near_dry = gtile.copy(), gtile.copy()
    for y in range(h):
        for x in range(w):
            around = [(yy, xx) for yy in range(max(y - 1, 0), min(y + 2, h)) for xx in range(max(x - 1, 0), min(x + 2, w))]
            around.sort(key=lambda p: abs(p[0] - y) + abs(p[1] - x))
            near_wet[y, x] = next((gtile[p] for p in around if wet[p]), gtile[y, x])
            near_dry[y, x] = next((gtile[p] for p in around if not wet[p] and free[p]), gtile[y, x])
    H, W = gid.shape
    occ = cliffs._grid_to_pixels(wet.astype(np.float32))
    occ += (_noise(H, W, 43, seed + 61) - .5) * .75 + (_noise(H, W, 12, seed + 62) - .5) * .3
    core = np.zeros((T, T), bool)
    core[8:-8, 8:-8] = True
    may = np.kron(free, np.ones((T, T), bool)) & ~np.tile(core, (h, w))
    ty, tx = np.mgrid[:H, :W] // T
    is_wet = np.isin(gid, wet_ranks)
    flood = may & ~is_wet & (occ > .5)
    drain = may & is_wet & (occ < .5)
    fw, dr = near_wet[ty, tx], near_dry[ty, tx]
    flood &= np.isin(fw, wet_ranks)
    drain &= ~np.isin(dr, wet_ranks)
    gid[flood] = fw[flood]
    gid[drain] = dr[drain]


def tileset_ground(sheet, index, name: str, H: int, W: int):
    """A whole-map sheet of one ground, built only when a cliff top asks for it."""
    def make():
        ox, oy = index["textures"][name]
        py, px = np.mgrid[:H, :W]
        return sheet[oy + py % (4 * T), ox + px % (4 * T), :3]
    return make


def bake(m: mapfile.MapData, biome: str | None = None) -> np.ndarray:
    biome = biome or atlas.LAYOUTS[m.id].biome
    daylight = sun.preset(m.id)
    flavour.SUN.clear()
    flavour.SUN.update(daylight)
    sheet, index, darker = tileset(biome)
    H, W = m.h * T, m.w * T
    img = np.zeros((H, W, 3), np.uint8)
    grounds = grounds_of(m.terrain, biome)

    # 1-2. ground, with natural boundaries: each pixel takes the ground found a few pixels away along a smooth
    # noise field, so edges between soils wander off the grid. Built surfaces (floors, city streets) stay square.
    rank = {g: i for i, g in enumerate(GROUND_ORDER)}
    gtile = np.asarray([[rank[g] for g in row] for row in grounds], np.int16)
    soft = np.ones(len(GROUND_ORDER), bool)
    soft[rank["floor"]] = False
    if biome == "city":
        soft[rank["road"]] = False
    if biome == "keep":
        soft[:] = False
    seed = sum(map(ord, m.id))
    py, px = np.mgrid[:H, :W]
    wx = (_noise(H, W, 13, seed) - .5) * 15 + (_noise(H, W, 4, seed + 1) - .5) * 5
    wy = (_noise(H, W, 13, seed + 2) - .5) * 15 + (_noise(H, W, 4, seed + 3) - .5) * 5
    own = gtile[py // T, px // T]
    gid = own.copy()
    best = np.full((H, W), -9.0, np.float32)
    for g in np.unique(gtile[soft[gtile]]):
        occ = landforms.blur(np.pad((own == g).astype(np.float32), T, mode="edge"), 7)[T:-T, T:-T]
        score = (occ + (_noise(H, W, 15, seed + 90 + int(g)) - .5) * .62 + (_noise(H, W, 5, seed + 120 + int(g)) - .5) * .3).astype(np.float32)
        take = soft[own] & (occ > .04) & (score > best)
        gid[take] = g
        best[take] = score[take]
    heart = np.zeros((T, T), bool)
    heart[10:-10, 10:-10] = True                                  # the middle of a tile always shows what it is
    heart = np.tile(heart, (m.h, m.w))
    gid[heart] = own[heart]
    if biome not in INTERIOR:
        _shorelines(gid, gtile, m.terrain, rank, seed)
    for g, r in rank.items():
        here = gid == r
        if here.any():
            ox, oy = index["textures"][g]
            img[here] = sheet[oy + py[here] % (4 * T), ox + px[here] % (4 * T), :3]

    flavour.lay(img, gid, rank, m, biome, seed)
    landforms.ground(img, gid, rank, m, biome, seed)

    # the lower ground is shaded where a higher one overhangs it from above or the left
    over = np.zeros((H, W), bool)
    over[1:] |= gid[:-1] < gid[1:]
    if daylight["side"] < 0:
        over[:, 1:] |= gid[:, :-1] < gid[:, 1:]
    else:
        over[:, :-1] |= gid[:, 1:] < gid[:, :-1]
    wet = np.isin(gid, [rank[g] for g in WATERY])
    _darken(img, over & soft[gid] & ~wet, darker)

    # 3. shores: where land lies to the north we see its cut bank; every shoreline gets a broken foam line
    water = np.isin(gid, [rank[g] for g in WATERY])
    if water.any():
        bank = np.zeros_like(water)
        if "bank" in index["textures"]:
            deep = 6
            for k in range(1, deep + 1):
                above = np.zeros_like(water)
                above[k:] = ~water[:-k]
                bank |= water & above
            ox, oy = index["textures"]["bank"]
            img[bank] = sheet[oy + py[bank] % (4 * T), ox + px[bank] % (4 * T), :3]
            foot = np.zeros_like(water)
            foot[:-1] = bank[:-1] & ~bank[1:]
            _darken(img, foot, darker)
            _darken(img, foot, darker)
        open_water = water & ~bank

        def near(mask, r):
            out = mask.copy()
            for _ in range(r):
                g = out.copy()
                g[1:] |= out[:-1]
                g[:-1] |= out[1:]
                g[:, 1:] |= out[:, :-1]
                g[:, :-1] |= out[:, 1:]
                out = g
            return out

        _darken(img, ~water & near(water, 1), darker)
        wtex = index["textures"]["water"]
        light = sheet[wtex[1]:wtex[1] + 4 * T, wtex[0]:wtex[0] + 4 * T, :3].reshape(-1, 3).max(0)
        light = (light.astype(int) * 3 + np.array([205, 215, 210]) * 2) // 5
        speck = (px * 7 + py * 13 + (px // 5) * (py // 3)) % 11
        shore = open_water & near(~open_water, 2) & (speck < 8)
        ripple = open_water & near(~open_water, 6) & ~near(~open_water, 4) & (speck < 2)
        img[shore | ripple] = light

    # 4. objects
    def tile_at(x, y):
        return m.terrain[y][x] if 0 <= x < m.w and 0 <= y < m.h else None

    stands = _noise(H, W, 190, seed + 41)
    autumn = AUTUMN.get(biome)
    cut_at = float(np.quantile(stands, 1 - autumn[1])) if autumn else 2.0

    def leafed(name, spr, x, y):
        if autumn and name in LEAVES_ON and stands[min(max(y, 0), H - 1), min(max(x, 0), W - 1)] > cut_at:
            return _turn(spr, autumn[0])
        return spr

    def cells_of(ch):
        return {(x, y) for y, row in enumerate(m.terrain) for x, c in enumerate(row) if c == ch}

    def castle(x, y, w, d):
        """One stronghold over a w x d block of fort tiles: curtain wall, corner towers, the keep inside."""
        if (w, d) == (2, 2) and "keep" in index["objects"]:
            stamp("keep", 0, x * T - 4, (y + d) * T - 80)
            return
        ox, oy = index["textures"]["wall_top"]
        walls_ = flavour.sprites("curtain")

        def curtain(left, right, base):
            """rd-flow-64 battlemented wall, repeated to the length needed."""
            spr = walls_[_hash(left, base, 9) % len(walls_)]
            spr = spr[:, 3:-3]
            for x_ in range(left, right, spr.shape[1]):
                part = spr[:, :right - x_]
                top = base - part.shape[0]
                cut = max(0, -top)
                area = img[top + cut:base, x_:x_ + part.shape[1]]
                part = part[cut:]
                solid = part[..., 3] > 127
                area[solid] = part[..., :3][solid]

        def tower(cx, base):
            stamp("fort", _hash(cx, base, 3), cx - T // 2, base - index.get("heights", {}).get("fort", T))

        x0, x1, y0, y1 = x * T, (x + w) * T, y * T, (y + d) * T
        if d > 1:
            curtain(x0 + 16, x1 - 16, y0 + 28)
            tower(x0 + 16, y0 + 30)
            tower(x1 - 16, y0 + 30)
            for side in (x0 + 9, x1 - 17):
                rows_ = np.arange(y0 + 26, y1 - 14)
                img[rows_[0]:rows_[-1] + 1, side:side + 8] = sheet[oy + rows_ % 128, ox:ox + 8, :3]
            if "keep" in index["objects"] and w >= 3:
                stamp("keep", 0, (x0 + x1) // 2 - 36, max(y1 - 24 - 80, y0 - 22))
            else:
                tower((x0 + x1) // 2, y0 + max(46, d * T // 2 + 14))
        curtain(x0 + 16, x1 - 16, y1 - 2)
        tower(x0 + 16, y1 - 1)
        tower(x1 - 16, y1 - 1)
        if w >= 3 and d == 1:
            tower((x0 + x1) // 2, y1 - 1)

    castles = {}                  # bottom tile row -> [draw call], so nearer things overlap them
    covered = cells_of("M") | cells_of("h")          # drawn by campaign.landforms, not as per-tile objects
    forts = cells_of("F")
    for comp in flavour._components(forts):
        left_ = set(comp)
        while len(left_) > 1:
            rect = flavour._largest_rect(left_)
            x, y, w, d = rect
            w, d = min(w, 5), min(d, 4)
            if w * d < 2:
                break
            if w == 1:                                   # a column of fort tiles stays as separate towers
                left_ -= {(x, y + j) for j in range(d)}
                continue
            block = {(x + i, y + j) for i in range(w) for j in range(d)}
            castles.setdefault(y + d - 1, []).append((x, y, w, d))
            covered |= block
            left_ -= block

    def offset(ch, x, y):
        """Plants and loose stone do not stand on grid points."""
        if ch not in "rxtT":
            return 0, 0
        r = _hash(x, y, seed + 77)
        return r % 19 - 9, (r >> 6) % 11 - 6

    def put(name, x, y, dx=0, dy=0):
        name, flip = _facing(name, daylight["side"])
        variants = index["objects"][name]
        ox, oy = variants[_hash(x, y, 11) % len(variants)]
        h = index.get("heights", {}).get(name, T)
        w = index.get("widths", {}).get(name, T)
        top, left = (y + 1) * T - h + dy, x * T - (w - T) // 2 + dx
        cut, cb, cl, cr = max(0, -top), max(0, top + h - H), max(0, -left), max(0, left + w - W)
        art = sheet[oy:oy + h, ox:ox + w]
        art = art[:, ::-1] if flip else art
        spr = leafed(name, art[cut:h - cb, cl:w - cr], x * T + 16, y * T + 16)
        tile = img[top + cut:top + h - cb, left + cl:left + w - cr]
        a = spr[..., 3]
        tile[a == 255] = spr[a == 255, :3]

    def stamp(name, variant, left, top):
        """Draw one cell of an object with its top-left corner at (left, top), clipped to the map."""
        name, flip = _facing(name, daylight["side"])
        variants = index["objects"][name]
        ox, oy = variants[variant % len(variants)]
        h = index.get("heights", {}).get(name, T)
        w = index.get("widths", {}).get(name, T)
        ct, cb, cl, cr = max(0, -top), max(0, top + h - H), max(0, -left), max(0, left + w - W)
        if ct + cb >= h or cl + cr >= w:
            return
        art = sheet[oy:oy + h, ox:ox + w]
        art = art[:, ::-1] if flip else art
        spr = leafed(name, art[ct:h - cb, cl:w - cr], left + w // 2, top + h // 2)
        area = img[top + ct:top + h - cb, left + cl:left + w - cr]
        a = spr[..., 3]
        area[a == 255] = spr[a == 255, :3]

    def house(x, y):
        """A house turns its door to the road beside it; with no road, any way round. Longhouses need elbow room."""
        kinds = [k for k in "LRFW" if f"house_{k}" in index["objects"]]
        if not kinds:
            return "house"
        if "W" in kinds and any(tile_at(x + d, y) in ("H", "#", "+", "G", "F", "C") for d in (-1, 1)):
            kinds.remove("W")
        road = [k for k, (dx, dy) in (("L", (-1, 0)), ("R", (1, 0)), ("F", (0, 1))) if tile_at(x + dx, y + dy) == ":"]
        pool = [k for k in road if k in kinds] or kinds
        return "house_" + pool[_hash(x, y, 23) % len(pool)]

    def north_south(x, y, solid):
        """True where the wall or bank this tile is cut through runs north-south."""
        def is_solid(c):
            return c is None or c in solid
        ns = is_solid(tile_at(x, y - 1)) + is_solid(tile_at(x, y + 1))
        ew = is_solid(tile_at(x - 1, y)) + is_solid(tile_at(x + 1, y))
        return ns > ew

    def wall(x, y, name):
        ox, oy = index["textures"][name]
        cx, cy = (x % 4) * T, (y % 4) * T
        img[y * T:(y + 1) * T, x * T:(x + 1) * T] = sheet[oy + cy:oy + cy + T, ox + cx:ox + cx + T, :3]

    # deep woods (impassable): a closed canopy underneath, crowns packed over it, and whole trees only along the southern edge
    woods = {}                  # tile row -> [(baseline, object, variant, centre x)]
    if "tree" in index["objects"]:
        def is_wood(x, y):
            return m.terrain[min(max(y, 0), m.h - 1)][min(max(x, 0), m.w - 1)] == "W"   # woods run on off the map

        def plant(kind, x, y, k, cx, base):
            r = _hash(x * 4 + k, y, 31)
            cx, base = x * T + cx + r % 7 - 3, y * T + base + (r >> 4) % 5 - 2
            row = min(max((base - 1) // T, 0), m.h - 1)
            woods.setdefault(row, []).append((base, kind, r >> 7, cx))

        roofed = np.zeros((m.h, m.w), bool)
        for y in range(-1, m.h + 1):
            for x in range(-1, m.w + 1):
                if not is_wood(x, y):
                    continue
                inside = 0 <= x < m.w and 0 <= y < m.h
                alone = not any(is_wood(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if alone:
                    if inside:
                        plant("tree", x, y, 0, 10, 24)
                        plant("tree", x, y, 1, 22, 31)
                elif not is_wood(x, y + 1):
                    low = 0 if is_wood(x, y - 1) else 9      # do not hang over walkable ground to the north
                    plant("crown", x, y, 0, 8, 10 + low)
                    plant("crown", x, y, 1, 24, 12 + low)
                    plant("tree", x, y, 2, 7, 29)
                    plant("tree", x, y, 3, 23, 31)
                else:
                    if inside:
                        roofed[y, x] = True
                    low = 0 if is_wood(x, y - 1) else 10
                    for k, (cx, base) in enumerate(((8, 13 + low), (24, 15 + low), (0, 29), (16, 31))):
                        plant("crown", x, y, k, cx, base)
        if roofed.any() and "canopy" in index["textures"]:
            ok = np.asarray([[c == "W" for c in row] for row in m.terrain])
            cx_ = np.clip(np.rint(px + wx * 1.5).astype(int), 0, W - 1) // T
            cy_ = np.clip(np.rint(py + wy * 1.5).astype(int), 0, H - 1) // T
            cover = roofed[cy_, cx_] & ok[py // T, px // T]
            ox, oy = index["textures"]["canopy"]
            roof = sheet[oy + py[cover] % (4 * T), ox + px[cover] % (4 * T), :3]
            if autumn:
                turned = stands[cover] > cut_at
                sp = np.dstack([roof[None], np.full((1, len(roof)), 255, np.uint8)])
                roof[turned] = _turn(sp, autumn[0])[0, turned, :3]
            img[cover] = roof

    landforms.hills(img, gid == rank["plain"], m.terrain, biome, seed)
    landforms.mountains(img, m.terrain, biome, seed)

    indoor = set().union(*flavour.rooms(m.terrain) or [set()])

    level = cliffs.heights(m)
    if level is not None:
        cliffs.relief(img, m, level, gid == rank["plain"], seed)

    # loose props on open ground, under everything that matters to play
    if "decor" in index["objects"]:
        props = index["objects"]["decor"]
        for y in range(m.h):
            for x in range(m.w):
                if m.terrain[y][x] != "." or _hash(x, y, seed) % 200 >= 21:
                    continue
                ox, oy = props[_hash(x, y, seed + 1) % len(props)]
                dx, dy = _hash(x, y, seed + 2) % 13 - 6, _hash(x, y, seed + 3) % 9 - 4
                x0, y0 = min(max(x * T + dx, 0), W - T), min(max(y * T + dy, 0), H - T)
                spr = sheet[oy:oy + T, ox:ox + T]
                spr = spr[:, ::-1] if daylight["side"] > 0 else spr
                tile = img[y0:y0 + T, x0:x0 + T]
                a = spr[..., 3]
                tile[a == 255] = spr[a == 255, :3]

    sun.shadows(img, m, daylight, indoor, cliffs.footprint(m, seed))
    flavour.cover(img, gid, rank, m, biome, seed)

    # walls and cliffs first, then their coping, so everything that stands up is drawn over both
    WALLISH = ("#", "+", "G", None)
    for y in range(m.h):
        for x in range(m.w):
            ch = m.terrain[y][x]
            if ch == "#":
                top = tile_at(x, y + 1) in ("#", "+", "G")
                wall(x, y, "wall_top" if top else "wall_face")
            elif ch in "+G" and not north_south(x, y, "#C+GMI"):
                wall(x, y, "wall_face")
    cliffs.draw(img, m, biome, seed, {g: tileset_ground(sheet, index, g, H, W) for g in ("plain", "snow", "sand", "floor")})
    roofed_tops = np.zeros((m.h, m.w), bool)
    if biome in flavour.ROOFED:
        for y in range(m.h):
            for x in range(m.w):
                roofed_tops[y, x] = m.terrain[y][x] == "#" and tile_at(x, y + 1) in ("#", "+", "G")
        landforms.roofs(img, roofed_tops, seed)

    def edge(tex, x, y, side, width, length=T):
        ox, oy = index["textures"][tex]
        band = sheet[oy:oy + width, ox + (x * 37 + y * 11) % 96:ox + (x * 37 + y * 11) % 96 + length, :3]
        x0, y0 = x * T, y * T
        if side == "n":
            img[y0:y0 + width, x0:x0 + T] = band
        elif side == "w":
            img[y0:y0 + length, x0:x0 + width] = band.transpose(1, 0, 2)
        else:
            img[y0:y0 + length, x0 + T - width:x0 + T] = band.transpose(1, 0, 2)[:, ::-1]

    for y in range(m.h):
        for x in range(m.w):
            ch = m.terrain[y][x]
            if ch == "#" and "coping" in index["textures"] and not roofed_tops[y, x]:
                is_top = tile_at(x, y + 1) in ("#", "+", "G")
                length = T if is_top else 10
                if tile_at(x - 1, y) not in WALLISH:
                    edge("coping", x, y, "w", 5, length)
                if tile_at(x + 1, y) not in WALLISH:
                    edge("coping", x, y, "e", 5, length)
                if tile_at(x, y - 1) not in WALLISH:
                    edge("coping", x, y, "n", 5)


    # staircases are fitted to the whole run of stair tiles, not drawn tile by tile
    done = set()
    for y in range(m.h):
        for x in range(m.w):
            if m.terrain[y][x] != "S" or (x, y) in done or "stairs_f1" not in index["objects"]:
                continue
            if north_south(x, y, "#CMI"):
                n = 2 if tile_at(x, y + 1) == "S" else 1
                stamp(f"stairs_s{n}", 0 if x < m.w / 2 else 1, x * T, y * T)
                done |= {(x, y + k) for k in range(n)}
            else:
                n = 1
                while n < 3 and tile_at(x + n, y) == "S":
                    n += 1
                stamp(f"stairs_f{n}", 0, x * T, y * T)
                done |= {(x + k, y) for k in range(n)}

    for y in range(m.h):
        for x in range(m.w):
            ch = m.terrain[y][x]
            if ch in "+G":
                if north_south(x, y, "#C+GMI"):
                    put(OBJECT_OF[ch] + "_side", x, y)
                else:
                    put(OBJECT_OF[ch], x, y)
            elif ch == "b":
                wet_lr = sum(tile_at(x + d, y) in ("~", "=", "%", "C") for d in (-1, 1))
                wet_ud = sum(tile_at(x, y + d) in ("~", "=", "%", "C") for d in (-1, 1))
                d = "v" if wet_lr > wet_ud else "h"
                # rails only on the outer sides of a bridge more than one tile wide
                a, b = ((x - 1, y), (x + 1, y)) if d == "v" else ((x, y - 1), (x, y + 1))
                near_, far_ = tile_at(*a) != "b", tile_at(*b) != "b"
                suf = {(True, True): "", (True, False): "_near", (False, True): "_far", (False, False): "_mid"}
                put(f"bridge_{d}{suf[(near_, far_)]}", x, y)
            elif ch == "H":
                put(house(x, y), x, y)
            elif ch == "S" or (x, y) in covered:
                pass
            elif ch == "r" and tile_at(x, y + 1) == "r" and _hash(x, y, seed + 5) % 100 < 78:
                pass                                     # inside a reedbed the material is the reeds; clumps mark its edge
            elif ch == "x" and _hash(x, y, seed + 6) % 100 < 42:
                v = flavour.sprites("rubbleheap")
                r_ = _hash(x, y, seed + 7)
                spr = v[r_ % len(v)]
                flavour._put(img, spr[:, ::-1] if daylight["side"] > 0 else spr, x * T + 10 + (r_ >> 4) % 13, y * T + 24 + (r_ >> 8) % 8)
            elif ch == "x" and _hash(x, y, seed + 8) % 100 < 55:
                pass
            elif ch == "o" and m.id not in flavour.STANDING_STONES:
                pool = flavour.OBSTACLES.get(m.id) or flavour.OBSTACLES[biome]
                r_ = _hash(x, y, seed + 9)
                v = flavour.sprites(pool[r_ % len(pool)])
                spr = v[(r_ >> 5) % len(v)]
                flavour._put(img, spr[:, ::-1] if daylight["side"] > 0 else spr, x * T + 16 + (r_ >> 8) % 5 - 2, y * T + 30, shadow=False)
            elif ch == "o":
                put("obstacle", x, y)
            elif ch in OBJECT_OF:
                put(OBJECT_OF[ch], x, y, *offset(ch, x, y))
        for block in castles.get(y, []):
            castle(*block)
        for base, kind, variant, cx in sorted(woods.get(y, [])):
            stamp(kind, variant, cx - 24, base + 2 - (56 if kind == "tree" else 48))

    flavour.dress(img, m, biome, seed)
    sun.grade(img, daylight)
    flavour.torches(img, m, biome)                  # after the grade: firelight is its own source
    return img


def save(map_id: str, scale: int = 1) -> Path:
    from PIL import Image
    m = mapfile.load(map_id)
    img = bake(m)
    if scale > 1:
        img = img.repeat(scale, 0).repeat(scale, 1)
    RENDERS.mkdir(parents=True, exist_ok=True)
    out = RENDERS / f"{map_id}.png"
    Image.fromarray(img, "RGB").save(out)
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    scale = 1
    if "--scale" in args:
        i = args.index("--scale")
        scale = int(args[i + 1])
        del args[i:i + 2]
    for mid in args or [l for l in atlas.LAYOUTS if mapfile.exists(l)]:
        print(save(mid, scale))
