"""
Colour for the baked maps: flat surfaces laid over walkable ground (heather, leaf drifts, meadow, carpets, boards, brick)
and clay roofs on city buildings. Nothing here changes what a tile does; it exists so a map is not one colour.
campaign.coloraudit measures the result.

Surfaces are quilted from rd-flow-64 candidates (asset_pipeline/tiles/rdflow/raw/<name>).
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "asset_pipeline" / "tiles"))
import nature  # noqa: E402

T, TEX = 32, 128
M = nature.MASTER
PICKS = {"curtain": [1, 3], "rooftile": [1, 2, 3], "boards": [1, 2, 4], "carpet": [2, 4]}
TRIM = {"carpet": 5, "leaves": 14, "meadow": 8, "rooftile": 3, "boards": 3}
TONE = {"carpet": np.asarray((.66, .72, .72), np.float32), "brickpave": .88}
REMAP = {"heather": {M["jade"][3]: M["plum"][3], M["jade"][4]: M["plum"][4]}}
GRADE = json.loads((ROOT.parent / "art_style.json").read_text(encoding="utf-8"))["figures"]["tile"]["grade"]


MASTER_PNG = ROOT / "graphics" / "tilesets" / "master.png"


@lru_cache(maxsize=None)
def master():
    """The master tilesheet and its index (see campaign.mastersheet)."""
    from PIL import Image
    sheet = np.asarray(Image.open(MASTER_PNG).convert("RGBA"))
    return sheet, json.loads(MASTER_PNG.with_suffix(".json").read_text())


SUN = {}


def sun() -> dict:
    """The light for the map being baked (campaign.sun.preset); render.bake sets it."""
    if not SUN:
        from campaign.sun import preset
        SUN.update(preset(""))
    return SUN


@lru_cache(maxsize=None)
def texture(name: str) -> np.ndarray:
    sheet, index = master()
    x, y = index["surfaces"][name]
    return sheet[y:y + TEX, x:x + TEX, :3]


def build_texture(name: str) -> np.ndarray:
    """Quilt a surface from its rd-flow-64 candidates (used to build the master sheet)."""
    from PIL import Image
    imgs = []
    for p in sorted((nature.RAW / name).glob("*.png"), key=lambda p: int(p.stem)):
        if name in PICKS and int(p.stem) not in PICKS[name]:
            continue
        a = np.asarray(Image.open(p).convert("RGBA"))
        b = TRIM.get(name)
        if b:
            a = np.pad(a[b:-b, b:-b], ((b, b), (b, b), (0, 0)), mode="reflect")
        imgs.append(a)
    tex = nature.quilt(tuple(imgs), sum(map(ord, name)))[..., :3].astype(np.uint8)
    out = tex.copy()
    for src, dst in REMAP.get(name, {}).items():
        out[(tex == np.asarray(src, np.uint8)).all(-1)] = dst
    f = out.astype(np.float32)
    grey = f.mean(-1, keepdims=True)
    f = (grey + (f - grey) * (0.5 + GRADE["saturation"] / 2)) * GRADE["value"]
    return np.clip(f * TONE.get(name, 1), 0, 255).astype(np.uint8)


# ─── surfaces: each one is tied to the thing that explains it ────────────────

LEAFY = {"frontier", "riverlands", "thornwick", "crimson", "darkwood", "fen"}
ROOFED = {"city"}
BLOCKING = "#C~MWIo"


def _noise(h, w, cell, seed):
    g = np.random.default_rng(seed).random((h // cell + 2, w // cell + 2))
    y, x = np.arange(h) / cell, np.arange(w) / cell
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = (y - y0)[:, None], (x - x0)[None, :]
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a, b, c, d = g[y0][:, x0], g[y0][:, x0 + 1], g[y0 + 1][:, x0], g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _distance(rows, chars) -> np.ndarray:
    """Per pixel, distance in tiles to the nearest tile holding one of chars (smoothly interpolated)."""
    src = np.asarray([[c in chars for c in r] for r in rows])
    h, w = src.shape
    if not src.any():
        return np.full((h * T, w * T), 99.0, np.float32)
    ys, xs = np.nonzero(src)
    gy, gx = np.mgrid[:h, :w]
    d = np.full((h, w), 1e9)
    for y, x in zip(ys, xs):
        np.minimum(d, (gy - y) ** 2 + (gx - x) ** 2, out=d)
    d = np.sqrt(d)

    def axis(n):
        c = np.clip((np.arange(n * T) + .5) / T - .5, 0, n - 1)
        lo = np.minimum(c.astype(int), max(n - 2, 0))
        return lo, np.minimum(lo + 1, n - 1), (c - lo)
    y0, y1, fy = axis(h)
    x0, x1, fx = axis(w)
    rows_ = d[y0] * (1 - fy)[:, None] + d[y1] * fy[:, None]
    return (rows_[:, x0] * (1 - fx) + rows_[:, x1] * fx).astype(np.float32)


def rooms(rows) -> list:
    """Enclosed interiors: connected non-wall tiles that never reach the edge of the map."""
    h, w = len(rows), len(rows[0])
    seen, out = set(), []
    for sy in range(h):
        for sx in range(w):
            if (sx, sy) in seen or rows[sy][sx] in "#+GC~":
                continue
            comp, todo, inside = {(sx, sy)}, [(sx, sy)], True
            while todo:
                x, y = todo.pop()
                if x in (0, w - 1) or y in (0, h - 1):
                    inside = False
                for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= n[0] < w and 0 <= n[1] < h and n not in comp and rows[n[1]][n[0]] not in "#+GC~":
                        comp.add(n)
                        todo.append(n)
            seen |= comp
            if inside and len(comp) >= 4 and sum(rows[y][x] in "_IcSX" for x, y in comp) >= len(comp) * .5:
                out.append(comp)
    return out


def _largest_rect(cells: set):
    best, area = None, 0
    for x, y in sorted(cells):
        wmax = 99
        for h in range(1, 12):
            w = 0
            while w < wmax and (x + w, y + h - 1) in cells:
                w += 1
            wmax = w
            if not wmax:
                break
            if wmax * h > area:
                best, area = (x, y, wmax, h), wmax * h
    return best


def _runner(m, room: set, goal: list):
    """(x0, y0, w, h) of a carpet runner, two tiles wide: from the objective down the hall, or along a great hall's nave."""
    ok = {(x, y) for x, y in room if m.terrain[y][x] in "_.cXSF"}
    best = None
    if goal:
        anchors = [p for p in goal]
    elif len(room) >= 120:
        xs, ys = sorted(p[0] for p in room), sorted(p[1] for p in room)
        mx, my = xs[len(xs) // 2], ys[len(ys) // 2]
        anchors = [(mx + d, my) for d in (-1, 0, 1)] + [(mx, my + d) for d in (-1, 1)]
    else:
        return None
    for ax, ay in anchors:
        for dx, dy in ((1, 0), (0, 1)):
            for off in (0, -1):
                ox, oy = (0, off) if dx else (off, 0)

                def wide(k):
                    x, y = ax + ox + dx * k, ay + oy + dy * k
                    return (x, y) in ok and (x + dy, y + dx) in ok
                lo = hi = 0
                while wide(lo - 1):
                    lo -= 1
                while wide(hi + 1):
                    hi += 1
                n = hi - lo + 1
                if (wide(0) or n > 1) and (best is None or n > best[0]):
                    x0, y0 = ax + ox + dx * lo, ay + oy + dy * lo
                    best = (n, (x0, y0, n if dx else 2, 2 if dx else n))
    return best[1] if best and best[0] >= 5 else None


def _rug(img, x0, y0, x1, y1):
    tex = texture("carpet")
    ys, xs = np.mgrid[y0:y1, x0:x1]
    patch = tex[ys % TEX, xs % TEX].astype(np.float32)
    edge = np.minimum(np.minimum(ys - y0, y1 - 1 - ys), np.minimum(xs - x0, x1 - 1 - xs))
    patch[edge < 6] *= .78
    patch[(edge >= 3) & (edge < 5)] = (168, 126, 66)
    patch[edge < 1] = (52, 28, 40)
    img[y0:y1, x0:x1] = patch.astype(np.uint8)


def _tiles(cells, m) -> np.ndarray:
    t = np.zeros((m.h, m.w), bool)
    for x, y in cells:
        t[y, x] = True
    return np.kron(t, np.ones((T, T), bool))


def _components(cells: set) -> list:
    out, left = [], set(cells)
    while left:
        comp, todo = set(), [left.pop()]
        while todo:
            x, y = todo.pop()
            comp.add((x, y))
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in left:
                    left.discard(n)
                    todo.append(n)
        out.append(comp)
    return out


STONE_ROOMS = ("crypt", "cell", "dungeon", "prison", "cistern", "vault", "cellar", "tomb", "ossuary", "undercroft", "mine")


def floor_of(m, room: set, stony: bool) -> str:
    """What an enclosed room is floored with. Boards only in a small, roughly square living room; anything with
    pillars, stairs, a strongbox, the objective, a corridor's shape or a subterranean purpose stays flagstone."""
    if stony or len(room) > 36:
        return "stone"
    if any(m.terrain[y][x] in "IcS" or m.marks[y][x] == "X" for x, y in room):
        return "stone"
    rect = _largest_rect(room)
    if not rect or min(rect[2], rect[3]) < 3 or rect[2] * rect[3] < len(room) * .6:
        return "stone"
    return "boards"


GRASS_TONES = ((.58, (1.13, 1.09, .80)), (.70, (1.24, 1.13, .72)), (-.38, (.86, .95, .90)), (-.27, (.74, .88, .86)))


STRAW_TONES = ((.58, (.93, 1.02, .88)), (.70, (.84, .98, .82)), (-.38, (.95, .93, .88)), (-.27, (.88, .86, .80)))


def _grass_tones(img, mask, biome, seed):
    """Sunlit, dry and deep patches in open grass, stepped so they stay pixel art."""
    n = _noise(*mask.shape, 74, seed + 11) * .7 + _noise(*mask.shape, 23, seed + 12) * .3
    f = img.astype(np.float32)
    for edge, mul in (STRAW_TONES if biome in ("thornwick", "crimson") else GRASS_TONES):
        here = mask & ((n > edge) if edge > 0 else (n < -edge))
        img[here] = np.clip(f[here] * np.asarray(mul, np.float32), 0, 255).astype(np.uint8)


def _depth(img, gid, rank, m, biome, seed):
    """Water is paler over a shelving shore and darker where it runs deep."""
    water = gid == rank["water"]
    if not water.any() or biome == "fen":
        return
    wet = "~b"
    land = "".join(sorted({c for r in m.terrain for c in r} - set(wet)))
    d = _distance(m.terrain, land) + (_noise(*gid.shape, 27, seed + 9) - .5) * .8
    f = img.astype(np.float32)
    deep = np.clip((d - 1.25) / 1.6, 0, .55)[..., None]
    shelf = np.clip((1.05 - d) / .7, 0, .42)[..., None]
    mix = f * (1 - deep) + np.asarray((30, 46, 98), np.float32) * deep
    mix = mix * (1 - shelf) + np.asarray((74, 158, 156), np.float32) * shelf
    img[water] = mix[water].astype(np.uint8)


def lay(img: np.ndarray, gid: np.ndarray, rank: dict, m, biome: str, seed: int) -> None:
    """Paint ground surfaces into img in place. gid is the per-pixel ground id from render.bake.

    Open turf varies in tone from patch to patch, and lush grass keeps to the water. Plants and stones are sprites,
    scattered later by cover()."""
    H, W = gid.shape
    py, px = np.mgrid[:H, :W]
    taken = np.zeros((H, W), bool)
    wobble = _noise(H, W, 40, seed) * .9 + _noise(H, W, 9, seed + 1) * .35
    clump = _noise(H, W, 21, seed + 2) * .7 + _noise(H, W, 6, seed + 3) * .3
    def paint(name, mask):
        here = mask & ~taken
        tex = texture(name)
        img[here] = tex[py[here] % TEX, px[here] % TEX]
        taken[here] = True

    def on(*grounds):
        return np.isin(gid, [rank[g] for g in grounds])

    def drift(chars, reach, most):
        near = np.clip(1 - (_distance(m.terrain, chars) + wobble - .35) / reach, 0, 1)
        return (clump < .22 + most * near) & (near > 0)

    inside = rooms(m.terrain)
    if biome == "city":
        away = _distance(m.terrain, "#H+GI")
        centre = away[T // 2::T, T // 2::T]
        open_ = {(x, y) for y in range(m.h) for x in range(m.w) if m.terrain[y][x] in ".x" and centre[y, x] >= 1.9}
        for square in _components(open_):
            if len(square) >= 9:                                  # a market square is paved; a wide spot in a street is not
                paint("brickpave", _tiles(square, m))
        paint("meadow", on("road", "plain") & drift("Tt", 1.2, .5))
    elif biome == "keep":
        indoor = set().union(*inside or [set()])
        yard = {(x, y) for y in range(m.h) for x in range(m.w)
                if (x, y) not in indoor and m.terrain[y][x] in ".,tTHox"}
        # the ward outside the buildings is flagged by the walls and doors and goes to grass where nobody walks
        far = np.clip((_distance(m.terrain, "#+G:S") + wobble - 1.3) / 1.6, 0, 1)
        paint("meadow", _tiles(yard, m) & on("floor", "plain") & (clump < far * .85))
    else:
        paint("meadow", on("plain") & drift("~=", 3.0, .6))
        _grass_tones(img, on("plain") & ~taken, biome, seed)
    _depth(img, gid, rank, m, biome, seed)

    brief = ""
    try:
        from campaign import atlas
        lay_ = atlas.LAYOUTS.get(m.id)
        brief = f"{m.id} {getattr(lay_, 'name', '')}".lower()
    except ImportError:
        pass
    stony = any(w in brief for w in STONE_ROOMS)
    for room in inside:
        if floor_of(m, room, stony) == "boards":
            paint("boards", _tiles(room, m) & on("floor"))
            continue
        if biome not in ROOFED | {"keep"}:
            continue
        goal = [(x, y) for x, y in room if m.marks[y][x] == "X"]
        pillars = any(m.terrain[y][x] == "I" for x, y in room)
        if not goal and not (pillars and len(room) >= 120):      # carpet belongs to a high seat or a great nave
            continue
        run = _runner(m, room, goal)
        if run:
            rx, ry, rw, rh = run
            _rug(img, rx * T + 4, ry * T + 4, (rx + rw) * T - 4, (ry + rh) * T - 4)


# ─── set dressing: props against the walls and houses that explain them ──────

HEIGHT = {"rubbleheap": 25, "ob_hay": 28, "ob_cart": 27, "ob_log": 22, "ob_stump": 22, "ob_wood": 26, "ob_crates": 28,
          "ob_boulders": 25, "ob_peat": 25, "ob_stall": 31, "ob_books": 31, "torch": 22, "curtain": 30, "buttercups": 13, "daisies": 13, "cornflowers": 14, "tuft": 14, "fern": 14, "boulder": 15, "berrybush": 17,
          "barrels": 21, "sacks": 17, "haybale": 21, "woodpile": 17, "stall": 30, "weaponrack": 28, "baskets": 16, "banner": 27}
# obstacles: standing stones only where the story puts them; elsewhere what the place would have
STANDING_STONES = {"a1_beacon", "a2_stonecircle"}
OBSTACLES = {
    "frontier": ("ob_hay", "ob_hay", "ob_cart"), "thornwick": ("ob_hay", "ob_hay", "ob_cart"),
    "riverlands": ("ob_hay", "ob_log", "ob_crates"), "crimson": ("ob_cart", "ob_hay", "ob_boulders"),
    "fen": ("ob_peat", "ob_peat", "ob_log"), "darkwood": ("ob_log", "ob_stump", "ob_wood"),
    "heights": ("ob_boulders",), "coast": ("ob_crates", "ob_boulders", "ob_cart"),
    "city": ("ob_crates", "ob_cart", "ob_crates"), "keep": ("ob_crates",),
    "a1_charcoal": ("ob_wood", "ob_wood", "ob_log", "ob_stump"), "a2_fairground": ("ob_stall", "ob_stall", "ob_cart"),
    "a1_meadows": ("ob_hay",), "a1_granary": ("ob_hay",), "a2_peat": ("ob_peat",),
    "a3_f_register": ("ob_books", "ob_books", "ob_crates"), "a3_surrender_roll": ("ob_books", "ob_crates"),
}
ALIAS = {"ob_hay": "haybale", "ob_cart": "cart", "ob_log": "log", "ob_stump": "stump", "ob_wood": "woodpile", "ob_crates": "crates",
         "ob_boulders": "boulders", "ob_peat": "peatstack", "ob_stall": "stall", "ob_books": "bookcase"}
BY_HOUSE = {
    "frontier": ("haybale", "woodpile", "sacks", "barrels"), "thornwick": ("haybale", "sacks", "barrels", "woodpile"),
    "crimson": ("haybale", "woodpile", "barrels", "sacks"), "riverlands": ("baskets", "barrels", "woodpile", "sacks"),
    "coast": ("baskets", "barrels", "baskets", "woodpile"), "fen": ("baskets", "woodpile", "barrels"),
    "heights": ("woodpile", "barrels", "woodpile", "sacks"), "darkwood": ("woodpile", "woodpile", "barrels"),
    "city": ("barrels", "sacks", "stall", "stall"), "keep": ("barrels", "sacks", "woodpile"),
}
STREET = ("stall", "barrels", "stall", "sacks", "baskets")
INDOORS = ("barrels", "sacks", "weaponrack", "barrels")
FORT_WALL = ("barrels", "weaponrack", "sacks")


@lru_cache(maxsize=None)
def sprites(name: str) -> tuple:
    sheet, index = master()
    return tuple(sheet[y:y + h, x:x + w] for x, y, w, h in index["props"][name])


def build_sprites(name: str) -> tuple:
    out = []
    keep = PICKS.get(name)
    for i, raw in enumerate(nature.raws(ALIAS.get(name, name))):
        if keep and i + 1 not in keep:
            continue
        spr = nature.shrink(raw, HEIGHT[name])
        if spr.shape[1] > 31 and name != "curtain":
            spr = nature.shrink(raw, int(HEIGHT[name] * 31 / spr.shape[1]))
        f = spr[..., :3].astype(np.float32)
        grey = f.mean(-1, keepdims=True)
        spr = spr.copy()
        spr[..., :3] = np.clip((grey + (f - grey) * GRADE["saturation"]) * GRADE["value"], 0, 255)
        out.append(spr)
    return tuple(out)


def _hash(x, y, s):
    h = (x * 374761393 + y * 668265263 + s * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) & 0xFFFF


def _put(img, spr, cx, base, shadow=True):
    h, w = spr.shape[:2]
    H, W = img.shape[:2]
    x0, y0 = min(max(int(cx - w / 2), 0), W - w), min(max(int(base - h), 0), H - h)
    area = img[y0:y0 + h, x0:x0 + w]
    mask = spr[..., 3] > 127
    if shadow:
        sx, sy = sun()["shadow"]
        ux, uy = sun()["unit"]
        L = h * min(sun()["reach"], 1.5) * .7
        for k in range(1, int(L) + 1):
            dx, dy = int(round(k * ux)), int(round(k * uy))
            foot = mask.copy()
            foot[:-max(3, h // 3)] = False
            ys, xs = np.nonzero(foot)
            ys, xs = ys + y0 + dy, xs + x0 + dx
            ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
            if k == 1:
                seen = set()
            seen |= set(zip(ys[ok].tolist(), xs[ok].tolist()))
        if int(L) >= 1 and seen:
            ys, xs = map(np.asarray, zip(*seen))
            img[ys, xs] = (img[ys, xs] * np.asarray(sun()["shade"])).astype(np.uint8)
    area[mask] = spr[..., :3][mask]


# ─── ground cover: plants and stones, each where it would grow or lie ────────

FLOWERS = {
    "frontier": ("cornflowers", "buttercups", "daisies"), "riverlands": ("buttercups", "daisies", "cornflowers"),
    "thornwick": ("daisies", "cornflowers"), "crimson": ("daisies", "buttercups"), "fen": ("buttercups",),
    "darkwood": ("daisies",), "heights": ("cornflowers", "daisies"), "coast": ("daisies", "buttercups"),
    "city": ("daisies",), "keep": ("buttercups", "daisies"),
}


def cover(img: np.ndarray, gid: np.ndarray, rank: dict, m, biome: str, seed: int) -> None:
    def near(chars):
        return _distance(m.terrain, chars)[T // 2::T, T // 2::T]

    trees, stone, water = near("TW"), near("MChx"), near("~=")
    patch_ = _noise(m.h, m.w, 4, seed + 21)
    H, W = gid.shape
    for y in range(m.h):
        for x in range(m.w):
            if m.terrain[y][x] not in ".,t" or m.marks[y][x] != ".":
                continue
            if gid[y * T + 16, x * T + 16] not in (rank["plain"], rank["snow"]):
                continue
            snow = gid[y * T + 16, x * T + 16] == rank["snow"]
            field = m.terrain[y][x] == ","
            r = _hash(x, y, seed + 31)
            if stone[y, x] < 2.3:
                pool, p = ("boulder", "boulder", "tuft"), 34
            elif trees[y, x] < 1.7:
                pool, p = ("fern", "fern", "berrybush", "tuft"), 42
            elif water[y, x] < 2.3:
                pool, p = ("tuft", "tuft") + FLOWERS[biome][:1], 40
            elif patch_[y, x] > .56:
                pool, p = FLOWERS[biome] + ("tuft",), 46
            else:
                pool, p = ("tuft", "tuft", "berrybush", "boulder"), 15
            if snow:
                pool, p = ("boulder",), 9
            elif field:
                pool, p = FLOWERS[biome], 7
            if r % 100 >= p * .75:
                continue
            for k in range(1 + ((r >> 5) % 3 == 0)):
                q = _hash(x, y, seed + 32 + k)
                v = sprites(pool[q % len(pool)])
                spr = v[(q >> 4) % len(v)]
                if (q >> 9) & 1:
                    spr = spr[:, ::-1]
                h, w = spr.shape[:2]
                cx = x * T + 9 + (q >> 6) % 15
                base = y * T + 17 + (q >> 10) % 14
                if h < H and w < W:
                    _put(img, spr, cx, base)


def torches(img: np.ndarray, m, biome: str) -> None:
    """Wall torches in roofed rooms, and the light they throw on the floor and masonry around them."""
    indoor = set().union(*rooms(m.terrain) or [set()])
    lit = []
    for y in range(m.h - 1):
        for x in range(m.w):
            if m.terrain[y][x] != "#" or (x, y + 1) not in indoor or m.terrain[y + 1][x] not in "_.XcI":
                continue
            if any(abs(x - a) + abs(y - b) < 5 for a, b in lit):
                continue
            lit.append((x, y))
    if not lit:
        return
    H, W = img.shape[:2]
    glow = np.zeros((H, W), np.float32)
    R = int(3.6 * T)
    for x, y in lit:
        cx, cy = x * T + 16, y * T + 30
        x0, x1, y0, y1 = max(cx - R, 0), min(cx + R, W), max(cy - R // 2, 0), min(cy + R, H)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.sqrt((xx - cx) ** 2 + ((yy - cy) * 1.15) ** 2) / R
        np.maximum(glow[y0:y1, x0:x1], np.clip(1 - d, 0, 1) ** 1.5, out=glow[y0:y1, x0:x1])
    roofed = set(indoor)
    roofed |= {(x + dx, y + dy) for x, y in indoor for dx in (-1, 0, 1) for dy in (-1, 0, 1)
               if 0 <= x + dx < m.w and 0 <= y + dy < m.h and m.terrain[y + dy][x + dx] in "#+G"}
    glow = (np.round(glow * _tiles(roofed, m) * 6) / 6)[..., None]
    f = img.astype(np.float32)
    img[:] = np.clip(f * (1 + glow * np.asarray((.62, .24, -.22), np.float32)) + glow * np.asarray((34, 12, 0), np.float32), 0, 255)
    v = sprites("torch")
    for x, y in lit:
        _put(img, v[_hash(x, y, 3) % len(v)], x * T + 16, y * T + 29, shadow=False)


def dress(img: np.ndarray, m, biome: str, seed: int) -> None:
    indoor = set().union(*rooms(m.terrain) or [set()])

    def at(x, y):
        return m.terrain[y][x] if 0 <= x < m.w and 0 <= y < m.h else "#"

    placed = []
    for y in range(m.h):
        for x in range(m.w):
            ch = m.terrain[y][x]
            r = _hash(x, y, seed + 5)
            if ch == "#" and biome in ("keep", "city") and at(x, y + 1) in "_.X" and (x + seed) % 4 == 1 \
                    and at(x - 1, y) == "#" and at(x + 1, y) == "#":
                b = sprites("banner")
                _put(img, b[r % len(b)], x * T + 16, y * T + 30, shadow=False)
            if ch not in "._," or m.marks[y][x] != ".":
                continue
            if any(at(x + dx, y + dy) in "+GSb" for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            if sum(at(x + dx, y + dy) not in BLOCKING for dx, dy in ((1, 0), (-1, 0), (0, 1))) < 2:
                continue
            if any(abs(x - a) + abs(y - b_) < 3 for a, b_ in placed):
                continue
            house = [dx for dx in (-1, 1) if at(x + dx, y) == "H"]
            if house or at(x, y - 1) == "H":
                pool, p = BY_HOUSE[biome], 55
                cx, base = x * T + 16 + (house[0] * 7 if house else 0), y * T + (27 if house else 19)
            elif at(x, y - 1) == "#":
                if (x, y) in indoor:
                    pool, p = INDOORS, 24
                elif biome == "city":
                    pool, p = STREET, 38
                else:
                    pool, p = FORT_WALL, 22
                cx, base = x * T + 16, y * T + 19
            else:
                continue
            if r % 100 >= p * .75:
                continue
            kind = pool[(r >> 7) % len(pool)]
            v = sprites(kind)
            _put(img, v[(r >> 3) % len(v)], cx, base)
            placed.append((x, y))
