"""
Houses, forts, walls, doors, gates and bridges from RD Flow 64 candidates. Called by tilegen.build().

  houses, forts, doors, gates   sprites, scaled and recoloured like the nature objects
  wall_face, wall_top           the 32 px window of any candidate that wraps with the least error, repeated; the
                                renderer samples them by map position, so courses run on from tile to tile
  bridges                       deck cut from the plank texture; rails are the same planks turned along the rail,
                                with posts and an outline
"""
from __future__ import annotations

import numpy as np

from nature import (INK_DARK, MASTER, TALL, TEX_SIZE, TILE, _family, _paste, _shadow, quilt, raws, recolour, shrink,
                    shrink_to)

THATCHED = {"frontier", "fen"}


def periodic(name: str, period: int = TILE) -> np.ndarray:
    """The period x period window, over all candidates, whose opposite edges continue each other best."""
    best, best_e = None, None
    for src in raws(name):
        a = src[..., :3].astype(np.int32)
        for y0 in range(0, 64 - period):
            for x0 in range(0, 64 - period):
                win = a[y0:y0 + period, x0:x0 + period]
                ex = ((a[y0:y0 + period, x0 + period] - win[:, 0]) ** 2).sum()
                ey = ((a[y0 + period, x0:x0 + period] - win[0]) ** 2).sum()
                if best is None or ex + ey < best_e:
                    best, best_e = win, ex + ey
    return best.astype(np.uint8)


def _table(roles: dict, *pairs) -> dict:
    t = {}
    for src, role in pairs:
        dst = _family(roles, role)
        for i in range(5):
            t[MASTER[src][i]] = dst[i]
    return t


def _rgba(rgb: np.ndarray) -> np.ndarray:
    return np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])


def _slate_to(fam: list, src, dst) -> dict:
    return {MASTER["slate"][a]: fam[b] for a, b in zip(src, dst)}


def textures(roles: dict, biome: str) -> dict:
    out = {}
    if raws("bank"):
        earth = _table(roles, ("slate", "rock"))
        road = _family(roles, "road")
        earth.update({MASTER["umber"][a]: road[b] for a, b in ((0, 0), (1, 1), (2, 1), (3, 2), (4, 2))})
        out["bank"] = _rgba(recolour(quilt(raws("bank"), 16), earth))
    if raws("floor"):
        out["floor"] = _rgba(recolour(quilt(raws("floor"), 11), _slate_to(_family(roles, "floor"), (0, 1, 2, 3), (1, 2, 3, 4))))
    if raws("cobble") and biome == "city":
        out["plain"] = _rgba(recolour(quilt(raws("cobble"), 12), _slate_to(_family(roles, "ground"), (1, 2, 3, 4), (1, 2, 3, 4))))
    if raws("cliff") and raws("rockground"):
        rock = _table(roles, ("slate", "rock"))
        top = recolour(quilt(raws("rockground"), 13), rock)
        face = recolour(quilt(raws("cliff"), 14), rock)
        fam = _family(roles, "rock")
        for y0 in range(0, TEX_SIZE, TILE):
            face[y0:y0 + 7] = top[y0:y0 + 7]
            face[y0 + 7] = fam[0]
            face[y0 + 8:y0 + 10] = fam[4]
            face[y0 + TILE - 1] = fam[4]
        out["cliff_top"], out["cliff_face"] = _rgba(top), _rgba(face)
        out["lip"] = _rgba(_rim(fam, 4))
    if raws("wall_face") and raws("wall_top"):
        kind = WALL_KIND.get(biome, "coursed")
        fam = _family(roles, "wall")
        if kind == "palisade" and raws("wall_palisade"):
            timber = _family(roles, "timber")
            face_tex = recolour(np.tile(periodic("wall_palisade"), (4, 4, 1)), _table(roles, ("umber", "timber")))
            top = recolour(periodic("deck"), {MASTER["umber"][i]: timber[min(4, i + 1)] for i in range(5)})
            top_tex = np.tile(top, (4, 4, 1))
            line = timber[4]
        else:
            top = recolour(periodic("wall_top"), _slate_to(fam, (0, 1, 2, 3), (1, 2, 2, 3)))
            top_tex = np.tile(top, (4, 4, 1))
            line = fam[4]
            if kind == "fieldstone" and raws("wall_fieldstone"):
                face_tex = recolour(quilt(raws("wall_fieldstone"), 15), _table(roles, ("slate", "wall")))
            elif kind == "ashlar" and raws("wall_ashlar"):
                face_tex = recolour(np.tile(periodic("wall_ashlar"), (4, 4, 1)),
                                    _slate_to(fam, (0, 1, 2, 3), (1, 2, 3, 4)))
            else:
                face_tex = recolour(np.tile(periodic("wall_face"), (4, 4, 1)), _table(roles, ("slate", "wall")))
            out["coping"] = _rgba(_rim(fam, 5))
        face = face_tex.copy()
        for y0 in range(0, TEX_SIZE, TILE):
            face[y0:y0 + 9] = top_tex[y0:y0 + 9]
            face[y0 + 9] = line
            face[y0 + TILE - 1] = line
        out["wall_top"], out["wall_face"] = _rgba(top_tex), _rgba(face)
    return out


WALL_KIND = {"frontier": "fieldstone", "riverlands": "fieldstone", "thornwick": "fieldstone", "coast": "fieldstone",
             "city": "ashlar", "fen": "palisade", "crimson": "palisade"}


def _rim(fam: list, width: int) -> np.ndarray:
    """Coping stones: a lit course `width` px deep along the top of every 32 px band, with irregular joints. The
    renderer uses it as is for north edges and transposed for east and west."""
    rng = np.random.default_rng(7)
    out = np.zeros((TEX_SIZE, TEX_SIZE, 3), np.uint8)
    for y0 in range(0, TEX_SIZE, TILE):
        band = out[y0:y0 + TILE]
        band[:] = fam[1]
        band[0] = fam[4]
        band[1] = fam[0]
        band[width - 1] = fam[3]
        x = int(rng.integers(0, 6))
        while x < TEX_SIZE:
            band[1:width - 1, x] = fam[3]
            x += int(rng.integers(7, 13))
    return out


def MASTER_ROW(roles: dict, step: int):
    return _family(roles, "wall")[step]


def _darkest(rows: np.ndarray, roles: dict) -> np.ndarray:
    fam = _family(roles, "wall")
    return recolour(rows, {fam[i]: fam[min(4, i + 1)] for i in range(4)})


def _sprites(rng, asset: str, height: int, base: int, table: dict, tall: int, shadow: bool) -> list:
    srcs = raws(asset)
    order = rng.permutation(len(srcs))
    cells = []
    for v in range(4):
        spr = shrink(srcs[order[v % len(srcs)]], height)
        cell = np.zeros((tall, TILE, 4), np.uint8)
        _paste(cell, spr, TILE / 2, base)
        if shadow:
            _shadow(cell, TILE / 2 + 3, base - 2, min(spr.shape[1], TILE) * 0.5, 3.5)
        cells.append(recolour(cell, table))
    return cells


HOUSE_CELL = 48
HOUSES = {      # object suffix -> (candidate suffix, heights of its variants: small, middling and large)
    "L": ("", (31, 36, 42, 34, 39, 29)),
    "R": ("_right", (31, 37, 42, 33, 39, 29)),
    "F": ("_front", (30, 36, 41, 33, 38, 28)),
    "W": ("_long", (28, 31, 34, 29, 33, 27)),
}


def _houses(rng, roles: dict, biome: str) -> dict:
    base = "house_thatch" if biome in THATCHED else "house_tile"
    t = _table(roles, ("umber", "timber"))
    t.update(_table(roles, ("gold" if biome in THATCHED else "ember", "roof")))
    if biome not in THATCHED:       # the shaded side of a tiled roof is drawn in the dark browns
        roof = _family(roles, "roof")
        for i in (2, 3, 4):
            t[MASTER["umber"][i]] = roof[i]
    for i in range(4):
        t[MASTER["ink"][i]] = _family(roles, "plaster")[i]
    out = {}
    C = HOUSE_CELL
    for key, (suffix, heights) in HOUSES.items():
        srcs = raws(base + suffix)
        if not srcs:
            continue
        order = rng.permutation(len(srcs))
        cells = []
        for v, height in enumerate(heights):
            spr = shrink(srcs[order[v % len(srcs)]], height)
            if spr.shape[1] > C:
                spr = shrink(srcs[order[v % len(srcs)]], int(height * C / spr.shape[1]) - 2)
            h, w = spr.shape[:2]
            cell = np.zeros((C, C, 4), np.uint8)
            x0, y0 = (C - w) // 2, C - 2 - h
            cell[y0:y0 + h, x0:x0 + w] = spr
            _shadow(cell, C / 2 + 3, C - 4, min(w * 0.46, C / 2 - 4), 3.5)
            cells.append(recolour(cell, t))
        out[f"house_{key}"] = cells
    return out


def _rail(planks: np.ndarray) -> np.ndarray:
    """A 6 x 32 rail running left to right."""
    rail = np.rot90(planks)[8:14].copy()
    rail[0] = rail[-1] = INK_DARK
    rail[1] = MASTER["umber"][0]
    rail[-2] = MASTER["umber"][3]
    out = np.dstack([rail, np.full(rail.shape[:2], 255, np.uint8)])
    post = np.zeros((9, TILE, 4), np.uint8)
    post[1:7] = out
    for x in (5, 21):
        post[:, x:x + 6] = (*INK_DARK, 255)
        post[1:8, x + 1:x + 5] = (*MASTER["umber"][1], 255)
        post[1:3, x + 1:x + 5] = (*MASTER["umber"][0], 255)
        post[6:8, x + 1:x + 5] = (*MASTER["umber"][3], 255)
    return post


def _side_door(roles: dict, gate: bool, palisade: bool = False) -> np.ndarray:
    """A door in a wall that runs north-south. The passage runs east-west, so from above we see the flagged opening,
    the south-facing side of the north jamb, and the closed leaf edge-on: its top, then its near end."""
    wall = _family(roles, "wall")
    top = recolour(periodic("wall_top"), _slate_to(wall, (0, 1, 2, 3), (1, 2, 2, 3)))
    face = recolour(periodic("wall_face"), _table(roles, ("slate", "wall")))
    floor = recolour(periodic("floor"), _slate_to(_family(roles, "floor"), (0, 1, 2, 3), (2, 3, 3, 4)))
    if palisade:
        wood = _family(roles, "timber")
        top = recolour(periodic("deck"), {MASTER["umber"][i]: wood[min(4, i + 1)] for i in range(5)})
        face = recolour(periodic("wall_palisade"), _table(roles, ("umber", "timber")))
        wall = [wood[min(4, i)] for i in range(5)]
    cell = top.copy()
    a, b = (3, 29) if gate else (5, 27)         # the opening
    cell[a:b] = floor[a:b]
    jamb = 9
    cell[a:a + jamb] = face[10:10 + jamb]
    cell[a] = wall[4]
    cell[a + jamb] = wall[4]
    cell[b] = wall[4]
    timber, metal = _family(roles, "timber"), _family(roles, "metal")
    half = 5 if gate else 3
    x0, x1 = 16 - half, 16 + half
    end = 13                                     # height of the leaf's near end
    cell[a - 2:b + 1, x0 - 1:x1 + 1] = INK_DARK
    cell[a - 1:b - end, x0:x1] = timber[1]
    cell[a - 1:b - end, x0] = timber[0]
    cell[a - 1:b - end, x1 - 1] = timber[2]
    cell[b - end:b, x0:x1] = timber[3]
    cell[b - end:b, x0] = timber[2]
    cell[b - end, x0:x1] = INK_DARK
    for y in range(a + 2, b - end - 1, 5):       # iron straps over the top edge
        cell[y:y + 2, x0:x1] = metal[2]
        cell[y, x0:x1] = metal[1]
    for y in (b - end + 3, b - 4):               # and across the end
        cell[y:y + 2, x0:x1] = metal[3]
    cell[a + jamb + 1:b, x1 + 1:x1 + 4] = _darkest(cell[a + jamb + 1:b, x1 + 1:x1 + 4].copy(), roles)
    return _rgba(cell)


def stairs(roles: dict) -> dict:
    """Staircases fitted to the run of tiles they fill: front flights 1-3 tiles wide, side flights 1-2 tiles tall.
    Side flights come as a pair, climbing right and climbing left."""
    t = _table(roles, ("slate", "wall"))
    floor = recolour(periodic("floor"), _slate_to(_family(roles, "floor"), (0, 1, 2, 3), (2, 3, 3, 4)))
    out = {}

    def cell(src, w, h, flip=False):
        base = np.tile(floor, (h // TILE, w // TILE, 1))
        spr = shrink_to(src, h, w)
        if flip:
            spr = spr[:, ::-1]
        spr = recolour(spr, t)
        m = spr[..., 3] == 255
        base[m] = spr[..., :3][m]
        return _rgba(base)

    front, side = raws("stairs_front"), raws("stairs_side")
    if front:
        for n in (1, 2, 3):
            out[f"stairs_f{n}"] = [cell(front[0], n * TILE, TILE)] * 2
    if side:
        for n in (1, 2):
            out[f"stairs_s{n}"] = [cell(side[0], TILE, n * TILE), cell(side[0], TILE, n * TILE, flip=True)]
    return out


def bridges() -> dict:
    planks = periodic("deck")
    rail = _rail(planks)
    out = {}
    for suf, near, far in (("", True, True), ("_near", True, False), ("_far", False, True), ("_mid", False, False)):
        cell = np.zeros((TILE, TILE, 4), np.uint8)
        a, b = (4 if near else 0), (28 if far else TILE)
        cell[a:b, :, :3] = planks[a:b]
        cell[a:b, :, 3] = 255
        if near:
            cell[a] = (*INK_DARK, 255)
            m = rail[..., 3] > 0
            cell[0:9][m] = rail[m]
        if far:
            cell[b - 1] = (*INK_DARK, 255)
            m = rail[..., 3] > 0
            cell[23:32][m] = rail[m]
        out[f"bridge_h{suf}"] = [cell] * 4
        out[f"bridge_v{suf}"] = [np.ascontiguousarray(cell.transpose(1, 0, 2))] * 4
    return out


def objects(roles: dict, biome: str, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    out = {}
    out.update(_houses(rng, roles, biome))
    if raws("fort"):
        out["fort"] = _sprites(rng, "fort", 41, 47, _table(roles, ("slate", "wall")), TALL, True)
    hardware = _table(roles, ("slate", "metal"), ("umber", "timber"))
    if raws("door"):
        out["door"] = _sprites(rng, "door", 21, 32, hardware, TILE, False)
    if raws("gate"):
        out["gate"] = _sprites(rng, "gate", 22, 32, hardware, TILE, False)
    if raws("floor"):
        out.update(stairs(roles))
    if raws("keep_big"):
        cells = []
        src = raws("keep_big")[0]
        spr = shrink(src, 76)
        if spr.shape[1] > 70:
            spr = shrink(src, int(76 * 70 / spr.shape[1]))
        h, w = spr.shape[:2]
        cell = np.zeros((80, 72, 4), np.uint8)
        cell[78 - h:78, (72 - w) // 2:(72 - w) // 2 + w] = spr
        _shadow(cell, 40, 75, 31, 5)
        out["keep"] = [recolour(cell, _table(roles, ("slate", "wall")))] * 2
    if raws("deck"):
        out.update(bridges())
    if raws("deck") and raws("wall_face") and raws("floor"):
        pal = WALL_KIND.get(biome) == "palisade" and bool(raws("wall_palisade"))
        out["door_side"] = [_side_door(roles, False, pal)] * 4
        out["gate_side"] = [_side_door(roles, True, pal)] * 4
    if raws("pillar"):
        out["pillar"] = _sprites(rng, "pillar", 43, 46, _table(roles, ("slate", "wall")), TALL, True)
    if raws("chest"):
        out["chest"] = _sprites(rng, "chest", 22, 29, {}, TILE, True)
    return out
