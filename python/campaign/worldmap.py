"""
The world map: one country painted from its height, with the game's battlefields laid where they belong on it.

campaign.worldgeo decides the country (height, coast, rivers, woods, fields, where each battlefield stands). This
module paints it with the rd-flow-64 textures and sprites of the master sheet: every pixel takes its ground from the
height and water there and is lit by the same upper-left sun as the battlefields.

    python -m campaign.worldmap            -> graphics/world_map.png, world_map_preview.png, world_map.json,
                                              world_map_land.png, world_map_land_preview.png (no battlefields, no names)
    python -m campaign.worldmap --draft    -> graphics/world_map_draft.png (land only, small, in seconds)

world_map.json holds every battlefield's rectangle in world tiles, so the game can show only the places the
army has fought (routes are never shown in play: GAME_DESIGN_DECISIONS.md section 12).
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from campaign import atlas, flavour, landforms, mapfile, render, worldgeo as geo
from campaign.worldgeo import H, W, fbm, noise

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "graphics"
T = 32
WORKERS = 4
BAND = 320                 # rows painted by one job
LAND = ("frontier", "riverlands", "thornwick", "crimson", "fen", "darkwood", "heights")
ROTATION = ("crop_wheat", "field", "crop_plough")      # the three great fields: winter corn, spring corn, fallow


# ───────────────────────────── materials and sprites ──────────────────────────
def materials():
    """Every 128 px ground the painter can use, stacked, and where each one is in the stack."""
    sheet, index = flavour.master()
    stack, at = [], {}

    def add(key, x, y):
        at[key] = len(stack)
        stack.append(sheet[y:y + 128, x:x + 128, :3])

    for b in LAND:
        add(f"grass_{b}", *index["biomes"][b]["textures"]["plain"])
    add("grass_coast", *index["biomes"]["coast"]["textures"]["plain"])
    for name in ("meadow", "reedbed", "crop_wheat", "crop_green", "crop_plough", "mtn_grey_1", "mtn_snow_0",
                 "mtn_snow_1", "clifftop_coast", "brickpave"):
        add(name, *index["surfaces"][name])
    river = index["biomes"]["riverlands"]["textures"]
    for name in ("field", "road", "water", "shallows"):
        add(name, *river[name])
    add("sand", *index["biomes"]["coast"]["textures"]["sand"])
    add("bog", *index["biomes"]["fen"]["textures"]["bog"])
    add("rockground", *index["biomes"]["heights"]["textures"]["rockground"])
    add("canopy", *index["biomes"]["darkwood"]["textures"]["canopy"])
    meadow = stack[at["meadow"]].reshape(-1, 3).mean(0)
    for name in ROTATION:                            # seen from far off the furrows are faint and the crops muted
        tex = stack[at[name]].astype(np.float32)
        flat = tex.reshape(-1, 3).mean(0)
        stack[at[name]] = np.clip((flat + (tex - flat) * .38) * .74 + meadow * .26, 0, 255).astype(np.uint8)
    add("wall", *index["biomes"]["city"]["textures"]["wall_top"])
    return np.stack(stack), at


# ───────────────────────────── peaks and streets ──────────────────────────────
PEAKS = {"high": [(9, 6), (8, 7), (10, 6)], "mid": [(7, 5), (6, 5), (7, 4)], "low": [(4, 3), (5, 3), (4, 4)]}
BLOCK = (3.7, 3.3)          # a town block, in tiles


def peaks() -> dict:
    """Single mountains drawn by campaign.landforms, the same as on the battlefields, cut out to stand on the world.
    Each is painted once over black and once over white: what agrees is rock, what only dims is its shadow."""
    out = {}
    for rank, sizes in PEAKS.items():
        out[rank] = []
        for i, (w, h) in enumerate(sizes * 4):
            rng = np.random.default_rng(900 + i)
            yy, xx = np.mgrid[0:h, 0:w] + .5
            r = np.hypot((xx - w / 2) / (w / 2 * (.45 + .65 * yy / h)), (yy - h / 2) / (h / 2)) + rng.uniform(-.24, .24, (h, w))
            rows = ["." * (w + 4)] * 2 + [".." + "".join("M" if c < .98 else "." for c in row) + ".." for row in r] + ["." * (w + 4)] * 2
            black = np.zeros(((h + 4) * T, (w + 4) * T, 3), np.uint8)
            white = np.full_like(black, 255)
            for canvas in (black, white):
                landforms.mountains(canvas, rows, "frontier" if rank == "low" else "heights", 500 + i)
            solid = (black == white).all(-1)
            shade = ~solid & (white != 255).any(-1)
            alpha = np.where(solid, 255, np.where(shade, 128, 0)).astype(np.uint8)
            ys, xs = np.nonzero(alpha)
            out[rank].append(np.dstack([black, alpha])[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    return out


def _massifs(g: dict, rng) -> list:
    """Where the peaks stand: big ones along the crest, smaller ones beside it and down the spurs, and the lone
    mountains. Never across water, so every valley stays open."""
    wet = [(x, y, w / 2) for name in geo.MAIN for x, y, w, _ in g["courses"][name]]
    wet += [(x0, y0, w0 / 2) for x0, y0, w0, _, _, _ in g["streams"]]
    wx, wy, wr = (np.asarray(a) for a in zip(*wet))
    out, taken = [], []

    def stand(x, y, rank, room=.42):
        w, d = PEAKS[rank][0]
        tx, ty = int(x), int(y)
        if not (1 <= tx < W - 1 and 0 <= ty < H) or g["coast"][ty, tx] < 7 or g["lake"][ty, tx] > -.3:
            return
        if (np.hypot(wx - x, wy - y) - wr).min() < w * .5:
            return
        if any(np.hypot(x - a, (y - b) * 1.5) < (w + c) * room for a, b, c in taken):
            return
        if any(np.hypot((x - a) * 1.7, (y - b) * .6) < 11 for a, b in geo.PASSES):
            return
        taken.append((x, y, w))
        out.append((float(x), float(y + d * .5), "heights", "peak_" + rank, int(rng.integers(0, 1 << 16))))

    def along(line, step):
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            length = float(np.hypot(x1 - x0, y1 - y0))
            nx, ny = -(y1 - y0) / length, (x1 - x0) / length
            for t in np.arange(0, length, step) / length:
                yield x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, nx, ny

    crest = [(x, y) for x, y, _ in geo.SPINE]
    for x, y, nx, ny in along(crest, 5.5):
        stand(x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5), "high")
    for x, y, nx, ny in along(crest, 4.0):
        for side, far in ((1, 8), (-1, 8), (1, 15)):
            if rng.random() < .7:
                off = side * (far + rng.uniform(-3, 3))
                stand(x + nx * off, y + ny * off, "mid" if rng.random() < .65 else "low")
    for line in geo.SPURS:
        points = list(along(line, 2.9))
        for i, (x, y, nx, ny) in enumerate(points):
            off = rng.uniform(-2.2, 2.2)
            stand(x + nx * off, y + ny * off, "mid" if i < len(points) * .5 else "low", .3)
    for cx, cy, count in geo.LONE:
        stand(cx, cy, "mid")
        for k in range(count * 5):
            if sum(np.hypot(a - cx, b - cy) < 10 for a, b, _ in taken) >= count + 1:
                break
            stand(cx + rng.uniform(-6, 6), cy + rng.uniform(-4, 4), "low", .3)
    return out


def _bend(u, v, seed):
    """A slow sideways drift, so that streets curve."""
    return (noise(np.asarray(u, np.float32), np.asarray(v, np.float32), 9, seed) - .5) * 4.5


def _blocks(u, v):
    """Town blocks: irregular cells fixed to the world. Returns how far each point is from a lane's middle."""
    cw, ch = BLOCK
    cu, cv = np.floor(u / cw), np.floor(v / ch)
    d1 = np.full(u.shape, 1e9, np.float32)
    d2 = d1.copy()
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            iu, iv = (cu + di).astype(np.int64), (cv + dj).astype(np.int64)
            sx, sy = (iu + .02 + geo._lattice(iu, iv, 260) * .96) * cw, (iv + .02 + geo._lattice(iu, iv, 261) * .96) * ch
            d = np.maximum(np.abs(u - sx) * .9, np.abs(v - sy)).astype(np.float32)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            d1 = np.where(near, d, d1)
    return d2 - d1


def _streets(u, v, cx, cy, spread, houses):
    """How far each point is from a town's main streets: roads out from the market, bent, and in the city one ring."""
    du, dv = u + _bend(u, v, 262) - cx, (v + _bend(u, v, 263) - cy) * 1.25
    r = np.hypot(du, dv)
    spokes = 7 if houses > 100 else 3
    d = r * np.abs(np.angle(np.exp(1j * (np.arctan2(dv, du) - houses * .37) * spokes))) / spokes
    return np.minimum(d, np.abs(r - spread * .55)) if houses > 100 else d


def _reach(u, v, cx, cy, spread, houses):
    """How far out each point is, to be held against a town's spread: the city is round, a town straggles."""
    du, dv = u - cx, v - cy
    if houses > 100:
        return np.hypot(du, dv * 1.25) + (noise(u, v, 17, 250) - .5) * spread * .42 + (noise(u, v, 6, 258) - .5) * 3
    turn = houses * .37
    a, b = du * np.cos(turn) + dv * np.sin(turn), dv * np.cos(turn) - du * np.sin(turn)
    return np.hypot(a * .72, b * 1.45) + (noise(u, v, 7, 250) - .5) * spread * 1.3 + (noise(u, v, 2.5, 258) - .5) * 2.5


def _alleys(u, v):
    return _blocks(u + _bend(u, v, 262), v + _bend(u, v, 263))


def sprite_list(g: dict) -> list:
    """(x, y of its foot, biome, object, variant) in tiles for everything that stands on the land, back to front."""
    rng = np.random.default_rng(geo.SEED + 40)
    biomes = list(g["biomes"])
    home = np.argmax(np.stack([g["biomes"][b] for b in biomes]), axis=0)
    out = []

    def add(x, y, name, biome=None):
        tx, ty = min(max(int(x), 0), W - 1), min(max(int(y), 0), H - 1)
        out.append((float(x), float(y), biome or biomes[home[ty, tx]], name, int(rng.integers(0, 1 << 16))))

    # woods: crowns packed inside, single trees round the edge
    step = .8
    for j in range(int(H / step)):
        for i in range(int(W / step)):
            x, y = (i + .5 * (j % 2) + rng.uniform(-.35, .35)) * step, (j + rng.uniform(-.35, .35)) * step
            tx, ty = min(max(int(x), 0), W - 1), min(max(int(y), 0), H - 1)
            f = g["forest"][ty, tx]
            if rng.random() < f * .92:
                add(x, y, "crown" if f > .8 and rng.random() < .6 else "tree")
    # lone trees, brush, stones, tufts and reeds
    for ty in range(H):
        for tx in range(W):
            if g["sea"][ty, tx] or g["lake"][ty, tx] > 0:
                continue
            x, y, r = tx + rng.uniform(.1, .9), ty + rng.uniform(.3, 1.0), rng.random()
            h = g["height"][ty, tx]
            if g["fen"][ty, tx] > .6:
                if r < .16:
                    add(x, y, "reeds")
                elif r < .19:
                    add(x, y, "brush")
            elif h > .62:
                continue
            elif h > .4:
                if r < .07:
                    add(x, y, "boulder")
                elif r < .10:
                    add(x, y, "brush")
            elif g["farm"][ty, tx] < .3:
                if r < .018:
                    add(x, y, "tree")
                elif r < .045:
                    add(x, y, "brush")
                elif r < .075:
                    add(x, y, ("tuft", "tuft", "daisies", "buttercups", "cornflowers")[int(rng.integers(0, 5))])
    # villages
    for hx, hy, reach, turn in g["villages"]:        # houses strung along the lane through the village
        ax, ay = np.cos(turn), np.sin(turn)
        for k in range(int(reach * .75)):
            t = (k // 2 - reach * .19) * 1.35 + rng.uniform(-.25, .25)
            off = (1.05 if k % 2 else -.75) + rng.uniform(-.2, .2)
            add(hx + .5 + ax * t - ay * off, hy + .5 + ay * t + ax * off,
                ("house_F", "house_F", "house_L", "house_R")[int(rng.integers(0, 4))])
        add(hx + rng.uniform(-3.5, 3.5), hy + rng.uniform(2, 3), "haybale")
    for cx, cy, houses, spread, keep in geo.TOWNS:
        jj, ii = np.mgrid[int((cy - spread * 1.8) / 1.45):int((cy + spread * 1.8) / 1.45) + 2,
                          int((cx - spread * 1.8) / 1.6):int((cx + spread * 1.8) / 1.6) + 2]
        hx = ((ii + .5 * (jj % 2)) * 1.6 + rng.uniform(-.22, .22, ii.shape)).ravel().astype(np.float32)
        hy = (jj * 1.45 + rng.uniform(-.18, .18, ii.shape)).ravel().astype(np.float32)
        reach = _reach(hx, hy, cx, cy, spread, houses)
        street = _streets(hx, hy - .3, cx, cy, spread, houses)
        take = (reach < spread - (1.0 if houses > 100 else .2)) & (street > .95) & (_alleys(hx, hy - .3) > .2)
        if keep:
            take &= np.hypot(hx - cx, hy - cy) > 4
        # thick along the streets and at the heart, thinning into gardens toward the edge
        take &= rng.random(len(hx)) < np.where((reach < spread * .7) | (street < 2.2), .9, .5)
        for x, y in zip(hx[take], hy[take]):
            add(x, y + .25, ("house_F", "house_F", "house_L", "house_R")[int(rng.integers(0, 4))], "riverlands")
        if keep:
            add(cx, cy + 2, "keep", "keep")
    massifs = _massifs(g, rng)
    spans = [(x, y - PEAKS[n[5:]][0][1] * .5, PEAKS[n[5:]][0][0] * .42, PEAKS[n[5:]][0][1] * .42) for x, y, _, n, _ in massifs]
    grid: dict = {}
    for x, y, rx, ry in spans:
        for gx in range(int((x - rx) // 8), int((x + rx) // 8) + 1):
            for gy in range(int((y - ry) // 8), int((y + ry) // 8) + 1):
                grid.setdefault((gx, gy), []).append((x, y, rx, ry))
    out = [o for o in out if not any(((o[0] - x) / rx) ** 2 + ((o[1] - y) / ry) ** 2 < 1
                                     for x, y, rx, ry in grid.get((int(o[0] // 8), int(o[1] // 8)), ()))] + massifs
    out.sort(key=lambda s: s[1])
    return out


# ───────────────────────────── painting ───────────────────────────────────────
G: dict = {}               # set once in each painting process


def _prepare(g, sprites, segments, mountains):
    stack, at = materials()
    G.update(g=g, sprites=sprites, segments=segments, peaks=mountains, stack=stack, at=at)


def _cubic(field, x, axis):
    """Catmull-Rom samples of field along one axis at tile coordinates x."""
    n = field.shape[axis]
    f = x - .5
    i = np.floor(f).astype(np.int64)
    t = (f - i).astype(np.float32)
    w = (((-.5 * t + 1) * t - .5) * t, ((1.5 * t - 2.5) * t) * t + 1,
         ((-1.5 * t + 2) * t + .5) * t, ((.5 * t - .5) * t) * t)
    out = 0
    for k, wk in enumerate(w):
        take = np.take(field, np.clip(i + k - 1, 0, n - 1), axis)
        out = out + take * (wk[:, None] if axis == 0 else wk[None, :])
    return out


def _sample(field, u, v):
    """Bilinear samples of a tile field at any points."""
    x = np.clip(u - .5, 0, W - 1.001)
    y = np.clip(v - .5, 0, H - 1.001)
    xi, yi = x.astype(np.int64), y.astype(np.int64)
    tx, ty = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    a, b = field[yi, xi], field[yi, xi + 1]
    c, d = field[yi + 1, xi], field[yi + 1, xi + 1]
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


def _rivers(u1, v1, s):
    """Signed distance in tiles from the edge of the nearest river (negative inside it), and whether it is wide."""
    sd = np.full((len(v1), len(u1)), 9.0, np.float32)
    narrow = np.ones(sd.shape, bool)
    u0, v0 = u1[0], v1[0]
    for x0, y0, w0, x1, y1, w1 in G["segments"]:
        r = max(w0, w1) / 2 + .8
        if max(y0, y1) + r < v1[0] or min(y0, y1) - r > v1[-1]:
            continue
        i0, i1 = max(0, int((min(x0, x1) - r - u0) * s)), min(len(u1), int((max(x0, x1) + r - u0) * s) + 1)
        j0, j1 = max(0, int((min(y0, y1) - r - v0) * s)), min(len(v1), int((max(y0, y1) + r - v0) * s) + 1)
        if i1 <= i0 or j1 <= j0:
            continue
        uu, vv = u1[i0:i1][None, :], v1[j0:j1][:, None]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((uu - x0) * dx + (vv - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1).astype(np.float32)
        d = (np.hypot(uu - x0 - t * dx, vv - y0 - t * dy) - (w0 + (w1 - w0) * t) / 2).astype(np.float32)
        area = sd[j0:j1, i0:i1]
        closer = d < area
        area[closer] = d[closer]
        if min(w0, w1) > 1.0:
            narrow[j0:j1, i0:i1] &= ~(d < 0)
    return sd, ~narrow


def paint(y0: int, y1: int, s: int, x0=0, x1=None) -> np.ndarray:
    """Rows y0..y1 (and columns x0..x1) of the land at s pixels a tile."""
    g, at, stack = G["g"], G["at"], G["stack"]
    pad = 2
    u1 = (np.arange(x0 - pad, (W * s if x1 is None else x1) + pad) + .5) / s
    v1 = (np.arange(y0 - pad, y1 + pad) + .5) / s
    u, v = np.meshgrid(u1.astype(np.float32), v1.astype(np.float32))
    n = lambda cell, seed, a=None, b=None: noise(u if a is None else a, v if b is None else b, cell, seed)

    wu = u + (n(5, 101) - .5) * 2.6 + (n(1.6, 102) - .5) * .8          # ragged edges between one ground and the next
    wv = v + (n(5, 103) - .5) * 2.6 + (n(1.6, 104) - .5) * .8

    # height, with ridges and gullies where it is mountainous
    elev = _cubic(_cubic(g["height"], v1, 0), u1, 1).astype(np.float32)
    steep = np.clip((elev - .2) / .35, 0, 1)
    ru, rv = u + (n(6, 111) - .5) * 4.5, v + (n(6, 112) - .5) * 4.5
    ridged = lambda cell, seed: (1 - np.abs(noise(ru, rv, cell, seed) * 2 - 1)) - .55
    elev = elev + steep * (.2 * ridged(12, 113) + .11 * ridged(5, 114) + .04 * ridged(2, 115))
    elev -= steep * .13 * np.exp(-_sample(g["near_water"], u + (n(4, 119) - .5) * 2.5, v + (n(4, 120) - .5) * 2.5) / 2.6)
    elev += .016 * (n(5, 116) - .5) + .006 * (n(1.7, 117) - .5)
    gy, gx = np.gradient(elev)
    gx, gy = gx * s, gy * s
    slope = np.hypot(gx, gy)
    k = 19.0
    light = np.array((-1.0, -1.0, 1.25), np.float32) / np.sqrt(3.5625)
    lit = (-k * gx * light[0] - k * gy * light[1] + light[2]) / np.sqrt(k * k * slope * slope + 1) - light[2]
    level = np.clip(np.round((lit * 2.7 + (n(.22, 118) - .5) * .42) * 2) / 2, -2, 1.5).astype(np.float32)

    # ground: grass of the district, then whatever lies over it
    names = [b for b in LAND if b in g["biomes"]]
    bu, bv = u + (n(13, 121) - .5) * 15, v + (n(13, 122) - .5) * 15
    best = np.full(u.shape, -9.0, np.float32)
    mat = np.zeros(u.shape, np.int16)
    district = np.zeros(u.shape, np.int8)
    for i, b in enumerate(names):
        score = _sample(g["biomes"][b], bu, bv) + (n(19, 130 + i) - .5) * .4 + (n(6, 140 + i) - .5) * .35 + (n(1.8, 150 + i) - .5) * .22
        take = score > best
        best[take] = score[take]
        district[take] = i
        mat[take] = at["grass_coast" if b == "thornwick" else f"grass_{b}"]
    meadowed = (n(5, 160) + (n(1.3, 161) - .5) * .35 > .68) & np.isin(district, [names.index("frontier"), names.index("riverlands")])
    mat[meadowed] = at["meadow"]

    # water meadows along the big rivers, cut for hay and never ploughed
    mown = _sample(g["meadow"], wu, wv) + (n(3, 168) - .5) * .5 > .5
    mat[mown] = at["meadow"]

    # open fields: round each village, three great fields; each a patchwork of furlongs; each furlong long strips
    farm = _sample(g["farm"], u + (n(4, 170) - .5) * 1.6, v + (n(4, 171) - .5) * 1.6)
    ploughed = (farm > .12) & (slope < .06) & ~mown
    owner = np.zeros(u.shape, np.int16)
    nearest = np.full(u.shape, 1e9, np.float32)
    homes = g["villages"] + [(x, y, spread + 9, .2 * (i % 3 - 1)) for i, (x, y, h, spread, _) in enumerate(geo.TOWNS)]
    for i, (vx, vy, reach, turn) in enumerate(homes):
        span = reach * 2 + 8
        if vx + span < u1[0] or u1[-1] < vx - span or vy + span < v1[0] or v1[-1] < vy - span:
            continue
        d = (np.hypot(u - vx, v - vy) / (reach + 3)).astype(np.float32)
        near = d < nearest
        nearest[near] = d[near]
        owner[near] = i
    turn = np.asarray([h[3] for h in homes], np.float32)[owner]
    hx = np.asarray([h[0] for h in homes], np.float32)[owner]
    hy = np.asarray([h[1] for h in homes], np.float32)[owner]
    du, dv = u - hx, v - hy
    ca, sa = np.cos(turn), np.sin(turn)
    a = du * ca + dv * sa + (n(9, 172) - .5) * 1.2          # along the village lane
    b = -du * sa + dv * ca + (n(9, 173) - .5) * 1.2         # across it
    sector = ((np.arctan2(b, a) + np.pi * 1.17) / (2 * np.pi / 3)).astype(np.int64) % 3
    col = np.floor(a / 5.6).astype(np.int64)
    row = np.floor((b + geo._lattice(col, owner.astype(np.int64), 174) * 3.7) / 3.7).astype(np.int64)
    furlong = geo._lattice(col * 31 + owner, row, 175)
    mid_a = (col + .5) * 5.6                                 # the furlong's middle decides for the whole of it
    mid_b = (row + .5) * 3.7 - geo._lattice(col, owner.astype(np.int64), 174) * 3.7
    held = _sample(g["farm"], (hx + mid_a * ca - mid_b * sa).astype(np.float32), (hy + mid_a * sa + mid_b * ca).astype(np.float32))
    ploughed &= held + (geo._lattice(col * 13 + owner, row, 177) - .5) * .7 > .42
    across = furlong > .62                                  # some furlongs run the other way
    strip = np.floor(np.where(across, a, b) / .62).astype(np.int64)
    edge = np.mod(np.where(across, a, b) / .62, 1.0)
    lot = geo._lattice(strip + col * 57, row * 13 + owner, 176)
    crop = (sector + owner) % 3
    crop = np.where(lot > .86, (crop + 1) % 3, crop)        # a few holders sow something else
    for i, name in enumerate(ROTATION):
        mat[ploughed & (crop == i)] = at[name]
    common = ploughed & (lot < .06)
    mat[common] = at["meadow"]
    baulk = ploughed & ((np.mod(a / 5.6, 1.0) < .035) | (np.mod((b + geo._lattice(col, owner.astype(np.int64), 174) * 3.7) / 3.7, 1.0) < .05))
    mat[baulk] = at["grass_coast"]
    strips = ploughed & ~baulk & ~common

    # lanes: three tracks out of each village, between the great fields
    lane = np.zeros(u.shape, bool)
    for vx, vy, reach, tn in g["villages"]:
        if vx + reach + 3 < u1[0] or u1[-1] < vx - reach - 3 or vy + reach + 3 < v1[0] or v1[-1] < vy - reach - 3:
            continue
        for k in range(3):
            heading = tn + k * 2 * np.pi / 3 - np.pi * .17
            cx_, cy_ = np.cos(heading), np.sin(heading)
            t = (u - vx) * cx_ + (v - vy) * cy_
            off = np.abs((v - vy) * cx_ - (u - vx) * cy_ + np.sin(t * .7 + k) * .45)
            lane |= (off < .17) & (t > 0) & (t < reach + 1)
    mat[lane] = at["road"]

    # towns: irregular blocks with yards, lanes between them, a wall round the great one
    for cx, cy, houses, spread, keep in geo.TOWNS:
        if cx + spread * 2.2 < u1[0] or u1[-1] < cx - spread * 2.2 or v1[-1] < cy - spread * 2.2 or v1[0] > cy + spread * 2.2:
            continue
        reach = _reach(u, v, cx, cy, spread, houses)
        inside = reach < spread
        # the city clears its ground; a town only takes the ploughland it stands on
        mat[inside & (ploughed | (houses > 100))] = at["grass_riverlands"]
        street = _streets(u, v, cx, cy, spread, houses)
        mat[inside & (_alleys(u, v) < .14)] = at["road"]
        mat[inside & (street < 2.1) & (n(1.3, 256) + (n(.5, 257) - .5) * .5 > (.56 if houses > 100 else .5))] = at["road"]
        lane |= inside & (street < .42)
        mat[inside & (street < .42)] = at["sand"]
        if houses > 100:
            mat[np.abs(reach - spread - .45) < .4] = at["clifftop_coast"]
            mat[np.abs(reach - spread - .05) < .13] = at["mtn_grey_1"]
        ploughed &= ~inside
        strips &= ~inside

    wooded = _sample(g["forest"], wu, wv) + (n(1.9, 180) - .5) * .42 + (n(.6, 181) - .5) * .18
    deep = wooded > .66
    mat[deep] = at["canopy"]
    glade = deep & (n(8, 183) + (n(2.4, 184) - .5) * .35 > .7)
    mat[glade] = at["grass_darkwood"]

    fen = _sample(g["fen"], wu, wv) + (n(3, 190) - .5) * .5
    marsh = fen > .5
    mat[marsh] = at["bog"]
    mat[marsh & (n(6, 191) + (n(1.5, 192) - .5) * .5 > .56)] = at["grass_fen"]
    mat[marsh & (n(2.4, 193) + (n(.8, 194) - .5) * .4 > .66)] = at["reedbed"]
    pools = marsh & (n(4.5, 195) * .65 + n(1.4, 196) * .35 > .64)

    stony = elev + (n(2.6, 200) - .5) * .12 + (n(.8, 201) - .5) * .05
    rocky_ground = (stony > .45) & (n(3.3, 202) > .56)
    mat[rocky_ground] = at["rockground"]
    rock = (stony > .56) | ((slope + (n(1.4, 203) - .5) * .02 > .068) & (elev > .24))
    mat[rock] = at["rockground"]
    mat[rock & (n(7, 204) + (n(1.6, 205) - .5) * .4 > .6)] = at["mtn_grey_1"]
    level[rock] = np.maximum(level[rock], -1.0)
    skirt = np.zeros(u.shape, bool)
    ragged = (n(3, 241) - .5) * 1.6 + (n(1, 242) - .5) * .7
    for x, y, _, name, _ in G["sprites"]:
        if not name.startswith("peak_"):
            continue
        pw, pd = PEAKS[name[5:]][0]
        cy_ = y - pd * .45
        i0, i1 = np.searchsorted(u1, (x - pw * 1.2, x + pw * 1.2))
        j0, j1 = np.searchsorted(v1, (cy_ - pd * 1.2, cy_ + pd * 1.2))
        if i1 > i0 and j1 > j0:
            part = np.s_[j0:j1, i0:i1]
            skirt[part] |= np.hypot((u[part] - x) / (pw * .62), (v[part] - cy_) / (pd * .66)) + ragged[part] < 1
    mat[skirt] = at["rockground"]
    rock |= skirt
    snow = (stony + (n(5.5, 206) - .5) * .12 > .98) & ((slope < .13) | (elev > 1.1))
    mat[snow] = at["mtn_snow_0"]
    mat[snow & (n(9, 207) > .55)] = at["mtn_snow_1"]

    strips &= ~(deep | marsh | rock | rocky_ground | snow)

    # the shore
    cd = _sample(g["coast"], u, v) + (n(6, 210) - .5) * 2.8 + (n(1.8, 211) - .5) * 1.2 + (n(.6, 212) - .5) * .4
    sea = cd < 0
    beach = ~sea & (cd < 1.5 + (n(8, 213) - .5) * 2.2) & (elev < .2)
    mat[beach] = at["sand"]
    cliff = ~sea & (cd < .9) & (elev >= .17)
    mat[cliff] = at["clifftop_coast"]

    # water
    sd, wide = _rivers(u1, v1, s)
    sd = sd + (n(.75, 220) - .5) * .28 + (n(2.6, 221) - .5) * .3
    river = (sd < 0) & ~sea
    mere = _sample(g["lake"], u, v) + (n(5, 223) - .5) * .42 + (n(1.5, 224) - .5) * .16
    lake = (mere > 0) & ~sea
    water = sea | river | lake | (pools & ~river)
    shallow = (sea & (cd > -1.3 - (n(3, 222) - .5))) | (river & (~wide | (sd > -.34)) & ~lake) | (pools & ~river) | (lake & (mere < .14))
    mat[water] = at["water"]
    mat[shallow & water] = at["shallows"]
    bridge = np.zeros(u.shape, bool)
    cx, cy, _, spread, _ = geo.TOWNS[0]
    for by in (cy - 19, cy + 2, cy + 21):
        bridge |= river & (np.abs(v - by) < .62) & (np.abs(u - cx) < spread)
    mat[bridge] = at["brickpave"]
    mat[bridge & (np.abs(np.mod(v, 1.0) - .5) > .38)] = at["mtn_grey_1"]
    water &= ~bridge

    # textures stay on the pixel grid, one texel to one pixel. So the 128 px repeats do not show, ragged patches of
    # country each start the texture at their own whole-pixel offset (paving keeps its bond)
    X, Y = np.floor(u * T).astype(np.int64), np.floor(v * T).astype(np.int64)
    patch = np.floor((n(5, 230) + (n(1.2, 231) - .5) * .45) * 9).astype(np.int64)
    loose = ~np.isin(mat, [at["brickpave"], at["wall"]])
    px = (X + loose * (geo._lattice(patch, np.zeros_like(patch), 232) * 128).astype(np.int64)) % 128
    py = (Y + loose * (geo._lattice(patch, np.ones_like(patch), 233) * 128).astype(np.int64)) % 128
    # furrows run with their strips by shearing whole columns or rows, never by turning the texture
    furrowed = strips & ~water & ~lane & np.isin(mat, [at[name] for name in ROTATION])
    lean = np.tan(turn)
    px = np.where(furrowed, np.where(across, Y, X) % 128, px)
    py = np.where(furrowed, np.where(across, X + np.floor(Y * lean + .5).astype(np.int64),
                                     Y - np.floor(X * lean + .5).astype(np.int64)) % 128, py)
    img = stack[mat, py, px].astype(np.float32)

    # light on the land, depth in the water
    tone = 1 + (n(23, 232) - .5) * .13 + (n(6, 233) - .5) * .07 + np.where(deep, (n(7, 236) - .5) * .4, 0)
    factor = np.stack((1 + level * .215, 1 + level * .205, 1 + level * .165), -1) * tone[..., None]
    factor *= (np.where(strips & (edge < .12), .84, 1.0) * np.where(strips, .93 + lot * .14, 1.0)).astype(np.float32)[..., None]
    factor[water] = 1.0
    bank = ~water & ~bridge & ((sd < .22) | (cd < .3) | (mere > -.07))
    factor[bank] *= .74
    depth = np.round(np.clip((-cd - 1.5) / 13, 0, 1) * 4) / 4
    factor[sea] *= (1 - .34 * depth[sea])[:, None]
    img = np.clip(img * factor, 0, 255)
    foam = sea & (cd > -.34) & (n(.45, 234) > .46)
    ripple = sea & (np.abs(cd + 1.25) < .1) & (n(1.1, 235) > .6)
    img[foam | ripple] = (214, 224, 219)

    img = img[pad:-pad, pad:-pad].astype(np.uint8)
    _stand(img, (water | (sd < .12))[pad:-pad, pad:-pad], rock[pad:-pad, pad:-pad], x0, y0, s)
    return img


def _stand(img, wet, rock, x0, y0, s):
    """Draw the sprites that reach into this band, back to front, each with its shadow."""
    sheet, index = flavour.master()
    hh, ww = img.shape[:2]
    for x, y, biome, name, pick in G["sprites"]:
        base = int(round(y * s)) - y0
        massif = name.startswith("peak_")
        if base < -s or base > hh + (10 if massif else 3) * s:
            continue
        cx = int(round(x * s)) - x0
        if cx < -(8 if massif else 3) * s or cx > ww + (8 if massif else 3) * s:
            continue
        foot_y, foot_x = min(max(base - 2, 0), hh - 1), min(max(cx, 0), ww - 1)
        if not massif and 0 <= base - 2 < hh and (wet[foot_y, foot_x] or (rock[foot_y, foot_x] and name not in ("boulder", "keep"))):
            continue
        if massif:
            many = G["peaks"][name[5:]]
            art = many[pick % len(many)]
            h, w = art.shape[:2]
        elif name in index["props"]:
            sx, sy, w, h = index["props"][name][pick % len(index["props"][name])]
            art = sheet[sy:sy + h, sx:sx + w]
        else:
            b = index["biomes"][biome]
            if name not in b["objects"]:
                b = index["biomes"]["riverlands"]
            sx, sy = b["objects"][name][pick % len(b["objects"][name])]
            w, h = b.get("widths", {}).get(name, T), b.get("heights", {}).get(name, T)
            art = sheet[sy:sy + h, sx:sx + w]
        if s != T:
            art = art[(np.arange(max(1, h * s // T)) * T // s)][:, (np.arange(max(1, w * s // T)) * T // s)]
        h, w = art.shape[:2]
        if name in ("tree", "crown", "house_F", "house_L", "house_R", "keep", "boulder"):
            rx, ry = w * .36, max(w * .15, 1)
            ex, ey = cx + w * .17, base - ry * .8
            j0, j1 = max(0, int(ey - ry)), min(hh, int(ey + ry) + 1)
            i0, i1 = max(0, int(ex - rx)), min(ww, int(ex + rx) + 1)
            if j1 > j0 and i1 > i0:
                jj, ii = np.ogrid[j0:j1, i0:i1]
                shade = (((ii - ex) / rx) ** 2 + ((jj - ey) / ry) ** 2 <= 1) & ~wet[j0:j1, i0:i1]
                area = img[j0:j1, i0:i1]
                area[shade] = (area[shade] * np.array((.6, .64, .74))).astype(np.uint8)
        top, left = base - h, cx - w // 2
        ct, cb, cl, cr = max(0, -top), max(0, top + h - hh), max(0, -left), max(0, left + w - ww)
        if ct + cb >= h or cl + cr >= w:
            continue
        art = art[ct:h - cb, cl:w - cr]
        area = img[top + ct:top + h - cb, left + cl:left + w - cr]
        solid = art[..., 3] > 200
        area[solid] = art[..., :3][solid]
        dim = (art[..., 3] > 100) & ~solid
        area[dim] = (area[dim] * np.array((.62, .65, .75))).astype(np.uint8)


def ingredients(g: dict) -> tuple:
    """What every painting process needs: the fields of the land, what stands on it and every stretch of water."""
    segments = [(a[0], a[1], a[2], b[0], b[1], b[2])
                for pts in g["courses"].values() for a, b in zip(pts, pts[1:])] + g["streams"]
    keep = {k: g[k] for k in ("height", "coast", "fen", "forest", "farm", "biomes", "near_water", "lake", "meadow", "villages")}
    return keep, sprite_list(g), segments, peaks()


def paint_land(g: dict, s: int) -> np.ndarray:
    img = np.empty((H * s, W * s, 3), np.uint8)
    band = BAND if s == T else H * s // 8 + 1
    cuts = [(y, min(H * s, y + band)) for y in range(0, H * s, band)]
    with ProcessPoolExecutor(WORKERS, initializer=_prepare, initargs=ingredients(g)) as pool:
        for (y0, y1), part in zip(cuts, pool.map(paint, *zip(*cuts), [s] * len(cuts))):
            img[y0:y1] = part
    return img


# ───────────────────────────── battlefields, names, files ─────────────────────
def overlay(img: np.ndarray, rects: dict) -> None:
    """Lay the baked battlefields on the land, each inside a surveyed border."""
    ink = np.array((34, 28, 51), np.uint8)          # the palette's darkest ink
    for mid, (x, y, w, h) in rects.items():
        p = ROOT / "graphics" / "map_renders" / f"{mid}.png"
        bf = np.asarray(Image.open(p).convert("RGB")) if p.exists() else render.bake(mapfile.load(mid))
        img[y * T:(y + h) * T, x * T:(x + w) * T] = bf
        X0, Y0, X1, Y1 = x * T, y * T, (x + w) * T, (y + h) * T
        for t in range(3):            # a surveyed border: the battlefields are the only land walked tile by tile
            img[Y0 - 1 - t, X0 - 1 - t:X1 + 1 + t] = ink
            img[Y1 + t, X0 - 1 - t:X1 + 1 + t] = ink
            img[Y0 - 1 - t:Y1 + 1 + t, X0 - 1 - t] = ink
            img[Y0 - 1 - t:Y1 + 1 + t, X1 + t] = ink


def label(img: np.ndarray, rects: dict) -> np.ndarray:
    """Battlefield names in the game's own pixel lettering, on a strip along each map's top edge."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    from ui_font import PixelFont
    font = PixelFont(22)
    surf = pygame.surfarray.make_surface(img.swapaxes(0, 1))
    for mid, (x, y, w, h) in rects.items():
        name = atlas.LAYOUTS[mid].name
        r = font.get_rect(name, size=22)
        bx, by = x * T + 6, y * T + 6
        strip = pygame.Surface((r.width + 16, r.height + 12), pygame.SRCALPHA)
        strip.fill((34, 28, 51, 215))
        surf.blit(strip, (bx, by))
        font.render_to(surf, (bx + 8, by + 6), name, fgcolor=(244, 236, 223), size=22)
    out = pygame.surfarray.array3d(surf).swapaxes(0, 1).copy()
    pygame.quit()
    return out


def save(img: np.ndarray, name: str) -> None:
    full = Image.fromarray(img)
    full.save(OUT / f"{name}.png")
    full.resize((img.shape[1] // 4, img.shape[0] // 4), Image.BOX).save(OUT / f"{name}_preview.png")
    print(f"  saved {name}.png", flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    if "--draft" in sys.argv:
        g = geo.build(natural="joined" not in sys.argv)
        Image.fromarray(paint_land(g, 8)).save(OUT / "world_map_draft.png")
        print(f"draft -> {OUT / 'world_map_draft.png'}")
        return
    import pygame  # noqa: F401 - the names need it; fail now, not after the painting
    save(paint_land(geo.build(natural=True), T), "world_map_land")     # rivers on their own courses
    g = geo.build()                                                    # rivers running into the battlefields
    rects = g["rects"]
    img = paint_land(g, T)
    overlay(img, rects)
    img = label(img, rects)
    save(img, "world_map")
    first = {}
    for ch in atlas.CHAPTERS:
        for v in ch.variants.values():
            first.setdefault(v.layout, []).append(ch.number)
    (OUT / "world_map.json").write_text(json.dumps(dict(
        tile=T, size=[W, H], maps={m: dict(rect=list(r), name=atlas.LAYOUTS[m].name, biome=atlas.LAYOUTS[m].biome,
                                         chapters=sorted(set(first.get(m, []))))
                                for m, r in rects.items()}), indent=1), encoding="utf-8")
    print(f"world {W}x{H} tiles, {img.shape[1]}x{img.shape[0]} px -> {OUT / 'world_map.png'}")


if __name__ == "__main__":
    main()
