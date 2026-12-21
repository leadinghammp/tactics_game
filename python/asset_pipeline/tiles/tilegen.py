#!/usr/bin/env python3
"""
tilegen.py - campaign map tilesets drawn by Kiln (tiles.kiln), one per biome.

    python tilegen.py [biome ...]        default: all 10 biomes -> python/graphics/tilesets/<biome>.png + .json

House style (art_style.json, ART_STYLE.md): 32 px tiles, <= 32 colours per tileset, every colour from the master
palette, light from the top left, ground in the middle steps of its family, 2x2 ordered dither only across
multi-tile areas (water).

Sheet layout (all in 32 px cells):
    ground textures   4 x 4 tiles each (a seamless 128 px field; the map picks cell (x % 4, y % 4))
    objects           4 variants in a row, RGBA; alpha 128 = cast shadow (the ground below drops one step). Cells
                      are 32 px tall unless .json `heights` says otherwise; taller ones overhang the tile above
Grounds and nature objects come from RD Flow 64 candidates (nature.py); structures are drawn by Kiln.
The .json index lists the palette, each texture's origin, each object's variant origins and `darker`, the
one-step-darker colour of every palette colour (used for shadows).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
GFX = HERE.parents[1] / "graphics"
OUT = GFX / "tilesets"
sys.path.insert(0, str(Path.home() / "projects" / "kiln_v2"))
import kiln  # noqa: E402
sys.path.insert(0, str(HERE))
import nature  # noqa: E402
import structures  # noqa: E402

TILE = 32
TEX = 128
MAX_COLOURS = 32
_mod = None


def mod():
    global _mod
    if _mod is None:
        _mod = kiln.load(str(HERE / "tiles.kiln"))
    return _mod


# ─── palette ────────────────────────────────────────────────────────────────

def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


MASTER = json.loads((GFX / "master_palette.json").read_text())
FAMILIES = {k: [_hex(c) for c in reversed(v)] for k, v in MASTER.items() if k != "ink"}   # dark -> light
INK = [_hex(c) for c in reversed(MASTER["ink"])]                                         # 8, dark -> light
FAMILIES["ink_lo"] = INK[0:5]
FAMILIES["ink_mid"] = INK[2:7]
FAMILIES["ink_hi"] = INK[3:8]
# skin families are for skin only (art_style.json skin_rule)
FORBIDDEN = {"skin_fair", "skin_deep"}

# ─── biomes: material role -> family window ─────────────────────────────────
# Roles used by the recipes below. Every biome names every role; families repeat freely, the palette is the
# union of the windows actually used.
BASE_ROLES = dict(ground="jade", field="gold", road="umber", sand="ink_hi", bog="umber", snow="ink_hi",
                  water="cerulean", shallows="cerulean", leaf="jade", leaf2="jade", trunk="umber", rock="slate",
                  wall="slate", floor="ink_hi", roof="ember", timber="umber", metal="slate", accent="gold",
                  reed="gold", plaster="ink_hi")
BIOMES = {
    # Ashford's flax country: late, pale grass, flax stubble, thatch
    "frontier": dict(ground="jade", field="gold", roof="gold", reed="gold", plaster="ink_hi"),
    # water-meadows on the three rivers: lush, willows
    "riverlands": dict(ground="jade", field="jade", leaf2="jade", roof="ember", shallows="gale"),
    # Thornwick: ochre stubble and earth, terracotta roofs, orchards
    "thornwick": dict(ground="gold", field="umber", road="umber", leaf="jade", roof="ember", plaster="ink_hi"),
    # Crimson Plains: the sorrel turns the grass red in late summer
    "crimson": dict(ground="umber", field="gold", leaf="jade", leaf2="umber", roof="umber", road="gold"),
    # Shadowfen: peat, black water, reeds
    "fen": dict(ground="jade", field="umber", bog="umber", water="slate", shallows="gale", reed="gold",
                leaf="jade", roof="gold"),
    # Darkwood: moss floor under old growth
    "darkwood": dict(ground="jade", field="jade", leaf="jade", leaf2="cerulean", trunk="umber", roof="umber"),
    # The Spine and Greystone: scree, snow, slate roofs, pines
    "heights": dict(ground="gale", field="slate", road="slate", leaf="jade", leaf2="jade", roof="slate",
                    snow="ink_hi", wall="slate"),
    # Brighthaven: chalk turf, shingle, tarred timber
    "coast": dict(ground="gale", field="jade", sand="ink_hi", road="ink_mid", roof="ember", timber="umber",
                  rock="ink_mid"),
    # interiors: Greystone keep, hospices, sanctuaries
    "keep": dict(ground="ink_mid", floor="ink_mid", wall="slate", road="slate", field="jade", roof="slate",
                 accent="ember"),
    # Silvermarch streets: pale limestone, lead roofs, red tile
    "city": dict(ground="ink_mid", floor="ink_hi", road="slate", wall="slate", roof="ember", field="jade",
                 plaster="ink_hi"),
}


class Palette:
    """The tileset's colours: each role is a 5-step ramp (dark -> light) from the master palette."""

    def __init__(self, biome: str):
        self.roles = dict(BASE_ROLES, **BIOMES[biome])
        bad = set(self.roles.values()) & FORBIDDEN
        if bad:
            raise ValueError(f"{biome}: {bad} are skin-only families")
        self.used = set()

    def ramp(self, *roles) -> np.ndarray:
        """Stack of ramps for the given roles, float32 [len, 5, 3]."""
        rows = []
        for r in roles:
            fam = self.roles[r]
            self.used.add(fam)
            rows.append(FAMILIES[fam])
        return np.asarray(rows, np.float32) / 255.0

    def colours(self) -> list:
        out = []
        for fam in sorted(self.used):
            for c in FAMILIES[fam]:
                if c not in out:
                    out.append(c)
        return out


# ─── ground textures ────────────────────────────────────────────────────────

def stamp(*rows) -> np.ndarray:
    """9x9 stamp from strings: '.' empty, digits = ramp step (0 darkest)."""
    a = np.zeros((9, 9), np.float32)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != ".":
                a[y, x] = int(ch) + 1
    return a


TUFTS = [
    stamp("", "", "...3.....", "..3.4....", "..2.3.3..", "...2.2...", "....1...."),
    stamp("", "", "", ".....4...", "..3..3...", "..23.2...", "...1.1..."),
    stamp("", "", "....4....", "...3.3...", "..3.2.4..", "..2.2.3..", "...1.1..."),
]
PEBBLES = [
    stamp("", "", "", "...43....", "...321...", "....1....", ""),
    stamp("", "", "", "", "....43...", "....21...", ""),
]
FLOWERS = [stamp("", "", "", "....5....", "...565...", "....3....", "....2....")]
GLINTS = [
    stamp("", "", "", "", "..4444...", "", "", "", ""),
    stamp("", "", "", "...444...", "", "", "", "", ""),
    stamp("", "", "", "", "", "....44...", "", "", ""),
]
CRACKS = [
    stamp("", "", "...1.....", "....1....", "....11...", "......1..", ""),
    stamp("", "", "", "..11.....", "....1....", ".....1...", ""),
]
SNOW_DRIFT = [stamp("", "", "", "...444...", "..43334..", "", ""), stamp("", "", "", "", "...44....", "", "")]


def _stamps(lst) -> np.ndarray:
    return np.stack(lst + [np.zeros((9, 9), np.float32)] * max(0, 1 - len(lst)))


def ground_cfg(cells=4, lo=0.33, hi=0.67, base=2, cell=16, dens=0.45, kinds=1, furrow=0, wobble=0, dither=0.0,
               cells_down=None, jitter=6, oct2=0.35, lo2=-1.0, hi2=2.0) -> np.ndarray:
    c = np.zeros(16, np.float32)
    c[:15] = [cells, lo, hi, base, cell, dens, kinds, furrow, wobble, dither,
              cells if cells_down is None else cells_down, jitter, oct2, lo2, hi2]
    return c


def ground_recipes(pal: Palette, biome: str) -> dict:
    """name -> (ramp [R, 3], stamps, cfg). Ramps are one role's 5 steps, sometimes plus an extra colour or two
    from another role (index 5+) for stamps such as flowers or pebbles."""
    def r(role, *extra):
        base = pal.ramp(role)[0]
        add = [pal.ramp(e)[0][k] for e, k in extra]
        return np.concatenate([base] + ([np.asarray(add, np.float32)] if add else []), 0)

    flower_role = {"crimson": "ground", "fen": "reed", "heights": "snow"}.get(biome, "accent")
    rec = {
        "plain": (r("ground", (flower_role, 4)), _stamps(TUFTS + FLOWERS),
                  ground_cfg(cells=4, kinds=4, dens=0.5, lo=0.24, hi=0.72)),
        "field": (r("field"), _stamps(TUFTS[:1]), ground_cfg(cells=2, cells_down=8, furrow=5, wobble=3, base=3,
                                                             kinds=1, dens=0.25, lo=0.2, hi=0.92)),
        "road": (r("road"), _stamps(PEBBLES), ground_cfg(cells=4, base=3, kinds=2, dens=0.55, cell=12, jitter=3,
                                                         lo=0.16, hi=0.9)),
        "sand": (r("sand"), _stamps(PEBBLES), ground_cfg(cells=4, kinds=2, dens=0.35, lo=0.3, hi=0.75)),
        "bog": (r("bog", ("water", 2)), _stamps(TUFTS[:2]), ground_cfg(cells=4, base=2, kinds=2, dens=0.3,
                                                                     lo=0.4, hi=0.85)),
        "snow": (r("snow"), _stamps(SNOW_DRIFT), ground_cfg(cells=3, base=3, kinds=2, dens=0.35, hi=0.8)),
        "water": (r("water"), _stamps(GLINTS), ground_cfg(cells=4, cells_down=8, base=2, kinds=3, dens=0.4,
                                                           dither=0.16, cell=12, jitter=3, lo=0.32, hi=0.8)),
        "shallows": (r("shallows", ("road", 3), ("road", 1)), _stamps(GLINTS[:2] + [
            stamp("", "", "", "...56....", "...65....", "", "")]),
            ground_cfg(cells=4, base=3, kinds=3, dens=0.3, dither=0.12, cell=12, jitter=3)),
        "floor": (r("floor"), _stamps(CRACKS), ground_cfg(cells=2, kinds=2, dens=0.2, lo=0.2, hi=0.85)),
        "rockground": (r("rock"), _stamps(CRACKS + PEBBLES), ground_cfg(cells=4, kinds=4, dens=0.4)),
    }
    return rec


# ─── objects (primitive recipes) ────────────────────────────────────────────
# A recipe returns a list of primitives; each primitive is a dict turned into the 16-float row of
# tiles.kiln `shapes`. Materials are indices into the object's ramp list.

ELL, BOX, TRI = 0, 1, 2
FLAT, DOME, CYL, FACET, GRAD = 0, 1, 2, 3, 4
NONE, BLOCKS, VPLANK, HPLANK, LEAF, SCALLOP, SPECK = 0, 1, 2, 3, 4, 5, 6


def P(kind, geo, mat, light=FLAT, tex=NONE, scale=4, bias=0.0, noise=0.0, angle=0.0, shadow=0, group=0):
    g = list(geo) + [0.0] * (6 - len(geo))
    return [kind, *g, mat, light, tex, scale, bias, noise, angle, shadow, group]


def shadow(cx, cy, rx, ry):
    return P(ELL, (cx, cy, rx, ry), 0, shadow=1, group=99)


def rec_tree(rng, mats, pine=False):
    leaf, leaf2, trunk = mats["leaf"], mats["leaf2"], mats["trunk"]
    prims = [shadow(19, 28, 13, 4)]
    if pine:
        for i, cx in enumerate(sorted(rng.uniform(8, 24, 2))):
            base = 30 - i * 2
            prims.append(P(BOX, (cx - 1.5, base - 9, cx + 1.5, base), trunk, CYL, group=10 + i))
            for t in range(3):
                w = 9 - t * 2.2
                y1 = base - 6 - t * 6
                prims.append(P(TRI, (cx - w, y1, cx + w, y1, cx, y1 - 9), leaf, FACET, LEAF, 3,
                               angle=200, group=20 + i))
        return prims
    n = rng.integers(3, 5)
    xs = np.sort(rng.uniform(7, 25, n))
    for i, cx in enumerate(xs):
        prims.append(P(BOX, (cx - 1.5, 17, cx + 1.5, 30), trunk, CYL, VPLANK, 3, group=10 + i))
    order = sorted(range(n), key=lambda i: rng.uniform())
    for k, i in enumerate(order):
        cy = rng.uniform(8, 13) + k * 2.0
        rx = rng.uniform(8.5, 11.5)
        prims.append(P(ELL, (xs[i], cy, rx, rx * rng.uniform(0.75, 0.9)), leaf if k % 2 == 0 else leaf2, DOME,
                       LEAF, 3, noise=2.5, group=20 + k))
    return prims


def rec_brush(rng, mats):
    prims = []
    for i in range(rng.integers(2, 4)):
        cx, cy = rng.uniform(7, 25), rng.uniform(14, 26)
        rx = rng.uniform(4, 7)
        prims.append(shadow(cx + 2, cy + rx * 0.55, rx, 2.5))
        prims.append(P(ELL, (cx, cy, rx, rx * 0.7), mats["leaf"], DOME, LEAF, 2, -0.2, noise=1.8, group=10 + i))
    return prims


def rec_reeds(rng, mats):
    prims = []
    for i in range(rng.integers(9, 14)):
        x = rng.uniform(4, 28)
        y1 = rng.uniform(22, 31)
        h = rng.uniform(8, 16)
        prims.append(P(BOX, (x, y1 - h, x + 1, y1), mats["leaf"], GRAD, bias=0.3, group=10 + i % 3))
        if rng.uniform() < 0.5:
            prims.append(P(ELL, (x + 0.5, y1 - h, 1.2, 2.5), mats["reed"], DOME, group=20 + i % 3))
    return prims


def rec_hill(rng, mats):
    cx = rng.uniform(14, 18)
    return [shadow(cx + 3, 27, 14, 4),
            P(ELL, (cx, 20, 14.5, 9.5), mats["ground"], DOME, SPECK, bias=0.1, noise=1.2, group=10),
            P(ELL, (cx - 3, 16, 6, 3), mats["ground"], DOME, LEAF, 2, 0.6, noise=1.0, group=10)]


def rec_crag(rng, mats, snow=False):
    prims = [shadow(18, 28, 14, 4)]
    peaks = sorted(rng.uniform(8, 24, rng.integers(2, 4)))
    for i, px in enumerate(peaks):
        top = rng.uniform(2, 9)
        base = 30 - i % 2
        w = rng.uniform(8, 12)
        prims.append(P(TRI, (px - w, base, px, base, px, top), mats["rock"], FACET, SPECK, angle=200, group=10 + i))
        prims.append(P(TRI, (px, base, px + w, base, px, top), mats["rock"], FACET, SPECK, angle=20, group=10 + i))
        if snow:
            s = (base - top) * 0.32
            prims.append(P(TRI, (px - w * 0.32, top + s, px, top + s * 0.8, px, top), mats["snow"], FACET,
                           angle=200, group=30 + i))
            prims.append(P(TRI, (px, top + s * 0.8, px + w * 0.32, top + s, px, top), mats["snow"], FACET,
                           angle=40, bias=-0.5, group=30 + i))
    return prims


def rec_rubble(rng, mats):
    prims = []
    for i in range(rng.integers(4, 8)):
        cx, cy, r = rng.uniform(5, 27), rng.uniform(10, 28), rng.uniform(2.5, 5)
        prims.append(P(ELL, (cx, cy, r, r * 0.7), mats["rock"], DOME, SPECK, noise=1.5, group=10 + i))
    return prims


def rec_cliff(rng, mats, face=True):
    if not face:
        return [P(BOX, (0, 0, 32, 32), mats["rock"], FLAT, BLOCKS, 9, 0.4, group=10)]
    return [P(BOX, (0, 0, 32, 9), mats["rock"], FLAT, BLOCKS, 9, 0.5, group=10),
            P(BOX, (0, 9, 32, 32), mats["rock"], GRAD, VPLANK, rng.uniform(4, 6), -0.6, group=11)]


def rec_wall(rng, mats, face=True):
    if not face:
        return [P(BOX, (0, 0, 32, 32), mats["wall"], FLAT, BLOCKS, 8, 0.8, group=10)]
    return [P(BOX, (0, 0, 32, 10), mats["wall"], FLAT, BLOCKS, 8, 0.9, group=10),
            P(BOX, (0, 10, 32, 32), mats["wall"], GRAD, BLOCKS, 5, -0.3, group=11)]


def rec_door(rng, mats):
    return rec_wall(rng, mats) + [
        P(BOX, (9, 13, 23, 32), mats["timber"], GRAD, VPLANK, 3, 0.2, group=20),
        P(BOX, (9, 18, 23, 19.5), mats["metal"], FLAT, bias=0.5, group=21),
        P(BOX, (9, 26, 23, 27.5), mats["metal"], FLAT, bias=0.5, group=21),
        P(ELL, (20, 23, 1.2, 1.2), mats["accent"], DOME, group=22)]


def rec_gate(rng, mats):
    return rec_wall(rng, mats) + [
        P(ELL, (16, 16, 12, 7), mats["wall"], FLAT, bias=-1.2, group=19),
        P(BOX, (4, 16, 28, 32), mats["wall"], FLAT, bias=-1.2, group=19),
        P(ELL, (16, 17, 10, 6), mats["timber"], GRAD, VPLANK, 4, group=20),
        P(BOX, (6, 17, 26, 32), mats["timber"], GRAD, VPLANK, 4, group=20),
        P(BOX, (6, 21, 26, 22.5), mats["metal"], FLAT, bias=0.5, group=21),
        P(BOX, (6, 28, 26, 29.5), mats["metal"], FLAT, bias=0.5, group=21)]


def rec_house(rng, mats):
    gable = rng.uniform() < 0.5
    prims = [shadow(19, 29, 14, 3.5),
             P(BOX, (4, 15, 28, 31), mats["plaster"], GRAD, NONE, bias=-0.3, group=10),
             P(BOX, (13, 21, 19, 31), mats["timber"], GRAD, VPLANK, 2, group=11),
             P(BOX, (21, 19, 25, 23), mats["metal"], FLAT, bias=-0.5, group=12)]
    if gable:
        prims += [P(TRI, (2, 17, 30, 17, 16, 2), mats["roof"], FACET, SCALLOP, 4, angle=250, group=20),
                  P(BOX, (2, 15, 30, 18), mats["roof"], FLAT, bias=-0.8, group=21)]
    else:
        prims += [P(BOX, (2, 4, 30, 17), mats["roof"], GRAD, SCALLOP, 4, 0.2, group=20)]
    return prims


def rec_fort(rng, mats):
    prims = [shadow(19, 29, 14, 3.5),
             P(BOX, (5, 9, 27, 31), mats["wall"], GRAD, BLOCKS, 5, group=10),
             P(BOX, (4, 6, 28, 10), mats["wall"], FLAT, BLOCKS, 4, 0.9, group=11)]
    for x in range(4, 28, 6):
        prims.append(P(BOX, (x, 2, x + 3.5, 6), mats["wall"], FLAT, bias=0.9, group=12))
    prims += [P(ELL, (16, 23, 4, 3.5), mats["timber"], GRAD, VPLANK, 2, group=13),
              P(BOX, (12, 23, 20, 31), mats["timber"], GRAD, VPLANK, 2, group=13),
              P(BOX, (15, 12, 17, 17), mats["metal"], FLAT, bias=-0.6, group=14)]
    return prims


def rec_pillar(rng, mats):
    return [shadow(19, 29, 9, 3),
            P(BOX, (10, 6, 22, 28), mats["wall"], CYL, group=10),
            P(BOX, (8, 2, 24, 7), mats["wall"], FLAT, BLOCKS, 5, 0.8, group=11),
            P(BOX, (8, 27, 24, 31), mats["wall"], FLAT, bias=0.3, group=12)]


def rec_stairs(rng, mats):
    return [P(BOX, (2, 0, 30, 32), mats["wall"], GRAD, HPLANK, 5, 0.4, group=10),
            P(BOX, (0, 0, 3, 32), mats["wall"], FLAT, bias=-0.6, group=11),
            P(BOX, (29, 0, 32, 32), mats["wall"], FLAT, bias=-0.6, group=11)]


def rec_chest(rng, mats):
    return [shadow(18, 28, 10, 2.5),
            P(BOX, (8, 15, 24, 28), mats["timber"], GRAD, HPLANK, 4, group=10),
            P(BOX, (7, 10, 25, 16), mats["timber"], FLAT, bias=0.8, group=11),
            P(BOX, (7, 15, 25, 16.5), mats["metal"], FLAT, group=12),
            P(BOX, (14.5, 15, 17.5, 19), mats["accent"], FLAT, bias=0.6, group=13)]


def rec_obstacle(rng, mats, biome):
    if biome in ("crimson", "heights", "darkwood"):       # standing stone / boulder
        return [shadow(19, 29, 9, 3),
                P(TRI, (9, 30, 16, 30, 15, 4), mats["rock"], FACET, SPECK, angle=200, group=10),
                P(TRI, (16, 30, 23, 30, 15, 4), mats["rock"], FACET, SPECK, angle=20, group=10)]
    prims = [shadow(18, 29, 12, 3)]                          # crates and a barrel
    prims += [P(BOX, (5, 14, 17, 28), mats["timber"], GRAD, HPLANK, 4, group=10),
              P(BOX, (11, 6, 21, 15), mats["timber"], GRAD, HPLANK, 3, 0.3, group=11),
              P(ELL, (23, 22, 5, 7), mats["timber"], CYL, HPLANK, 4, group=12),
              P(BOX, (18, 18, 28, 19.5), mats["metal"], FLAT, group=13)]
    return prims


def rec_bridge(rng, mats, horizontal=True, near=True, far=True):
    """near/far: draw the rail on the top/left (near) and bottom/right (far) side. A bridge two tiles wide
    uses near-only and far-only pieces so no rail runs down its middle."""
    t = mats["timber"]
    if horizontal:   # crossing left-right: planks run across (vertical lines)
        prims = [P(BOX, (0, 6 if near else 0, 32, 27 if far else 32), t, FLAT, VPLANK, 4, 0.3, group=10)]
        if near:
            prims.append(P(BOX, (0, 3, 32, 7), t, GRAD, bias=0.6, group=11))
        if far:
            prims.append(P(BOX, (0, 26, 32, 30), t, GRAD, bias=-0.3, group=12))
        return prims
    prims = [P(BOX, (5 if near else 0, 0, 27 if far else 32, 32), t, FLAT, HPLANK, 4, 0.3, group=10)]
    if near:
        prims.append(P(BOX, (2, 0, 6, 32), t, CYL, bias=0.4, group=11))
    if far:
        prims.append(P(BOX, (26, 0, 30, 32), t, CYL, bias=-0.2, group=12))
    return prims


OBJECT_ROLES = ("leaf", "leaf2", "trunk", "rock", "snow", "wall", "timber", "metal", "accent", "roof", "plaster",
                "ground", "reed")


def object_recipes(biome: str) -> dict:
    pine = biome in ("heights", "darkwood")
    snowy = biome == "heights"
    return {
        "forest": lambda rng, m: rec_tree(rng, m, pine=pine and rng.uniform() < (0.8 if snowy else 0.4)),
        "brush": rec_brush, "reeds": rec_reeds, "hill": rec_hill,
        "mountain": lambda rng, m: rec_crag(rng, m, snow=snowy or biome == "crimson" and False),
        "rubble": rec_rubble,
        "cliff_face": lambda rng, m: rec_cliff(rng, m, True), "cliff_top": lambda rng, m: rec_cliff(rng, m, False),
        "wall_face": lambda rng, m: rec_wall(rng, m, True), "wall_top": lambda rng, m: rec_wall(rng, m, False),
        "door": rec_door, "gate": rec_gate, "house": rec_house, "fort": rec_fort, "pillar": rec_pillar,
        "stairs": rec_stairs, "chest": rec_chest, "obstacle": lambda rng, m: rec_obstacle(rng, m, biome),
        **{f"bridge_{d}{suf}": (lambda d, n, f: lambda rng, m: rec_bridge(rng, m, d == "h", n, f))(d, n, f)
           for d in "hv" for suf, n, f in (("", True, True), ("_near", True, False), ("_far", False, True),
                                            ("_mid", False, False))},
    }


# ─── build ──────────────────────────────────────────────────────────────────

def _seed(biome: str, name: str) -> int:
    return sum(ord(c) * (i + 7) for i, c in enumerate(biome + "/" + name)) % 100000


def build(biome: str, variants: int = 4) -> dict:
    pal = Palette(biome)
    k = mod()
    textures = {}
    for name, (ramp, stamps, cfg) in ground_recipes(pal, biome).items():
        tex = nature.ground_texture(name, pal.roles, biome, _seed(biome, name))
        if tex is not None:
            textures[name] = tex.astype(np.float32) / 255.0
            continue
        img = k.ground(float(_seed(biome, name)), ramp.astype(np.float32), stamps, cfg, TEX)
        textures[name] = np.concatenate([img, np.ones((TEX, TEX, 1), np.float32)], 2)

    for name, tex in structures.textures(pal.roles, biome).items():
        textures[name] = tex.astype(np.float32) / 255.0

    roof = nature.canopy(pal.roles, biome, _seed(biome, "canopy"))
    if roof is not None:
        textures["canopy"] = roof.astype(np.float32) / 255.0

    mats = {r: i for i, r in enumerate(OBJECT_ROLES)}
    ramps = pal.ramp(*OBJECT_ROLES)
    objects = {}
    for name, fn in object_recipes(biome).items():
        rng = np.random.default_rng(_seed(biome, name))
        rows = [fn(rng, mats) for _ in range(variants)]
        q = max(len(r) for r in rows)
        prim = np.full((variants, q, 16), 0.0, np.float32)
        prim[:, :, 0] = -1
        for b, r in enumerate(rows):
            prim[b, :len(r)] = np.asarray(r, np.float32)
        objects[name] = k.shapes(float(_seed(biome, name)), prim, ramps, TILE, TILE)

    for name, cells in nature.objects(pal.roles, biome, _seed(biome, "nature")).items():
        objects[name] = np.stack(cells).astype(np.float32) / 255.0
    for name, cells in structures.objects(pal.roles, biome, _seed(biome, "structures")).items():
        objects[name] = np.stack(cells).astype(np.float32) / 255.0
    pal.used |= set(pal.roles.values())

    # objects use only the ramps their recipes touch; count the colours actually drawn
    return dict(biome=biome, textures=textures, objects=objects, pal=pal)


def _graded(rgb) -> tuple:
    """The map grade from art_style.json (figures.tile.grade): terrain sits darker and quieter than the units."""
    import colorsys
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, s * GRADE["saturation"], v * GRADE["value"]))


GRADE = json.loads((HERE.parents[2] / "art_style.json").read_text(encoding="utf-8"))["figures"]["tile"]["grade"]


def _u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def reduce_colours(sheet: np.ndarray, limit: int) -> list:
    """Fold the rarest colours into their nearest neighbour in the sheet until at most `limit` remain.
    Every colour stays a master-palette colour. Returns the folds made, as (from, to)."""
    folds = []
    while True:
        mask = sheet[..., 3] == 255
        px = sheet[mask][:, :3]
        cols, counts = np.unique(px.reshape(-1, 3), axis=0, return_counts=True)
        if len(cols) <= limit:
            return folds
        i = int(np.argmin(counts))
        d = ((cols.astype(int) - cols[i].astype(int)) ** 2).sum(1)
        d[i] = 1 << 30
        j = int(np.argmin(d))
        hit = mask & np.all(sheet[..., :3] == cols[i], axis=-1)
        sheet[hit, :3] = cols[j]
        folds.append((tuple(cols[i]), tuple(cols[j])))


def save(res: dict) -> tuple[Path, int]:
    biome = res["biome"]
    tex_names = list(res["textures"])
    obj_names = list(res["objects"])
    cols_tex = 4                                                      # textures per sheet row
    tex_rows = (len(tex_names) + cols_tex - 1) // cols_tex
    W = cols_tex * TEX
    H = tex_rows * TEX + sum(res["objects"][n][0].shape[0] for n in obj_names)
    sheet = np.zeros((H, W, 4), np.uint8)
    index = dict(biome=biome, tile=TILE, textures={}, objects={})
    for i, n in enumerate(tex_names):
        x, y = (i % cols_tex) * TEX, (i // cols_tex) * TEX
        sheet[y:y + TEX, x:x + TEX] = _u8(res["textures"][n])
        index["textures"][n] = [x, y]
    y = tex_rows * TEX
    for n in obj_names:
        h, w = res["objects"][n][0].shape[:2]
        if w != TILE:
            index.setdefault("widths", {})[n] = w
        index["objects"][n] = []
        for v, img in enumerate(res["objects"][n]):
            x = v * w
            a = _u8(img)
            # shadow pixels: alpha 128 in ink (art style: no black)
            sh = (img[..., 3] > 0.25) & (img[..., 3] < 0.75)
            a[sh] = (34, 28, 51, 128)
            sheet[y:y + h, x:x + w] = a
            index["objects"][n].append([x, y])
        if h != TILE:
            index.setdefault("heights", {})[n] = h
        y += h
    folds = reduce_colours(sheet, MAX_COLOURS)
    opaque = sheet[sheet[..., 3] == 255][:, :3]
    colours = sorted({tuple(c) for c in opaque.reshape(-1, 3).tolist()})
    index["palette"] = ["#%02X%02X%02X" % c for c in colours]
    # one step darker for every colour, inside its own family (shadows)
    darker = {}
    for fam in res["pal"].used:
        ramp = FAMILIES[fam]
        for s in range(1, 5):
            darker.setdefault("#%02X%02X%02X" % ramp[s], "#%02X%02X%02X" % ramp[s - 1])
    fold = {"#%02X%02X%02X" % a: "#%02X%02X%02X" % b for a, b in folds}

    def final(c):
        while c in fold:
            c = fold[c]
        return c
    index["darker"] = {k: final(v) for k, v in darker.items() if k in index["palette"]}
    index["folds"] = fold
    def hexed(h):
        return "#%02X%02X%02X" % _graded(_hex(h))
    before = sheet.copy()
    for c in np.unique(before[before[..., 3] > 0][:, :3], axis=0):
        sheet[np.all(before[..., :3] == c, -1) & (before[..., 3] > 0), :3] = _graded(tuple(int(x) for x in c))
    index["palette"] = sorted({hexed(c) for c in index["palette"]})
    index["darker"] = {hexed(k): hexed(v) for k, v in index["darker"].items()}
    index["folds"] = {}
    colours = index["palette"]
    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / f"{biome}.png"
    Image.fromarray(sheet, "RGBA").save(png)
    (OUT / f"{biome}.json").write_text(json.dumps(index, indent=1))
    return png, len(colours)


def main(argv):
    biomes = argv or list(BIOMES)
    bad = 0
    for b in biomes:
        res = build(b)
        png, n = save(res)
        flag = "" if n <= MAX_COLOURS else f"  OVER BUDGET (> {MAX_COLOURS})"
        bad += n > MAX_COLOURS
        print(f"{b:11s} {n:2d} colours -> {png.name}{flag}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
