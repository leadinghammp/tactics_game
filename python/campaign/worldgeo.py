"""
The country the campaign is fought over: height, coast, rivers, woods, farmland and where each battlefield stands.

Everything is in world tiles (one 32 px battle tile), north up. The order of work is the order nature does it in:
the mountains, lakes and coast are laid down, the three rivers cut their valleys to the sea, a few side streams are
traced downhill over the finished height (so they can only join, never cross or split), villages settle on broad flat
ground near water, and their fields are laid out round them. Woods keep to the slopes and to ground nobody ploughs.

Lore held to (campaign.atlas): Act 1 falls back east of the Aske, which runs north-south; the Aske, the Lisk and the
Brenne meet at Silvermarch; the Spine stands between the kingdom and the Imperium to the north and east; the coast
lies south and west, with Brighthaven at the river's mouth.

Battlefields with water are placed so the world's river or shore runs into theirs at the same place (M below gives the
tile, on that map's own edge, where the water comes in and goes out).
"""
from __future__ import annotations

import heapq
import math

import numpy as np

from campaign import atlas

W, H = 420, 344
GAP = 3
SEED = 11

# Centre of each battlefield. Those in FIXED have water or shore of their own and stand exactly here; the rest take the
# nearest dry, free ground to their site.
SITES = {
    # Silvermarch: the confluence, then the city in the fork below it
    "a3_confluence": (167, 150), "a3_lockgates": (126, 134),
    # west bank
    "a3_surrender_roll": (100, 176), "a3_tower_stair": (100, 196), "a3_hospice": (100, 217), "a3_sanctuary": (100, 238),
    "a3_f_register": (131, 177), "a3_commune": (131, 212), "a3_almsquarter": (134, 245),
    # east bank
    "a3_cathedral": (180, 181), "a3_armoury": (215, 180), "a3_tanneries": (180, 212), "a3_tribunal": (216, 213),
    "a3_purge": (182, 244), "a3_f_throne": (216, 241),
    # along the Aske, the Lisk and the Brenne
    "a3_ford_amnesty": (268, 60), "a1_trestle": (258, 88), "a1_ferry": (250, 109), "a1_meadows": (225, 130),
    "a1_shallows": (262, 162), "a2_weir": (325, 182), "a1_locks": (93, 126),
    # the eastern frontier, falling back from Ashford
    "a1_mill": (378, 142), "a1_tollhouse": (352, 140), "a1_presshouse": (320, 146), "a1_hillfarm": (318, 112),
    "a3_burnt_village": (375, 212), "a3_gallows_hill": (298, 130),
    # the Spine
    "a2_quarry": (112, 50), "a2_greystone_keep": (150, 28), "a2_greystone_gate": (150, 56), "a2_snowpass": (188, 36),
    "a2_spine_road": (224, 48), "a3_spine_burning": (330, 46), "a3_f_spine_gate": (364, 74), "a2_borderhills": (352, 104),
    # darkwood
    "a2_shrine": (44, 82), "a1_charcoal": (100, 102), "a2_deerpark": (42, 118),
    # Thornwick, the western farm country
    "a1_granary": (75, 168), "a2_tithebarn": (60, 196), "a2_terraces": (42, 165), "a3_commons": (72, 232),
    # the Crimson Plains
    "a1_beacon": (272, 204), "a2_stonecircle": (300, 224), "a2_fairground": (338, 214), "a3_levy_camp": (306, 262),
    "a3_crown_road": (280, 242), "a3_treaty_field": (348, 250), "a3_landgrant": (388, 240), "a3_f_council": (298, 290),
    # the southern fens
    "a2_reedbeds": (180, 296), "a2_peat": (208, 304), "a3_refuge": (240, 298), "a2_stilts": (268, 308),
    # the coast
    "a2_wreckers": (34, 240), "a2_limekilns": (66, 262), "a2_harbour": (118, 272),
}
FIXED = ("a3_confluence", "a3_lockgates", "a3_ford_amnesty", "a1_trestle", "a1_ferry", "a1_meadows", "a1_shallows",
         "a2_weir", "a1_locks", "a1_mill", "a1_granary", "a2_terraces", "a3_commons", "a2_shrine",
         "a2_wreckers", "a2_limekilns", "a2_harbour",
         # the city is laid out as streets of battlefields
         "a3_surrender_roll", "a3_f_register", "a3_cathedral", "a3_armoury", "a3_tower_stair", "a3_commune",
         "a3_f_throne", "a3_tribunal", "a3_hospice", "a3_almsquarter", "a3_purge", "a3_tanneries", "a3_sanctuary")
COASTAL = ("a2_wreckers", "a2_limekilns", "a2_harbour")


def M(map_id, came, went, width):
    """A river passing through a battlefield: in at `came`, out at `went` (tiles on that map; None = ends there)."""
    return ("map", map_id, came, went, width)


# Courses run downstream. Points are (x, y, width in tiles).
RIVERS = {
    "brenne": [(72, 26, .5), (60, 68, 1.3), (64, 96, 1.6), (66, 112, 1.9), M("a1_locks", (0, 1), (23, 1), 2.2),
               (115, 115, 2.6), M("a3_lockgates", (16, 0), (13, 24), 3), (138, 153, 3.6),
               M("a3_confluence", (0, 7), None, 4)],
    "aske": [(262, 12, .5), (282, 34, 1.1), (296, 60, 1.8), M("a3_ford_amnesty", (30, 12), (0, 12), 3),
             (244, 70, 3.2), M("a1_trestle", (11, 0), (11, 16), 4), M("a1_ferry", (4.5, 0), (4.5, 16), 4),
             (238, 118, 4), M("a1_meadows", (20, 0), (20, 17), 4), (224, 150, 4.5), (206, 152, 5), (196, 147, 5.5),
             M("a3_confluence", (33, 7), None, 5.5)],
    "lisk": [(408, 152, .5), (385, 170, 1.4), (358, 188, 2.4), M("a2_weir", (28, 12), (0, 13), 4), (290, 173, 3.6),
             M("a1_shallows", (21, 7), (2, 16), 3.4), (236, 170, 4), (214, 156, 4), (196, 147, 4.2)],
    # out of the confluence's west water, through the heart of Silvermarch and down to the sea
    "trunk": [M("a3_confluence", None, (1, 25), 4), (156, 176, 4.2), (156, 228, 4.8), (157, 258, 6),
              (150, 272, 7.5), (144, 290, 9), (141, 308, 12), (136, 330, 18)],
    # the water some battlefields have of their own, no longer than it needs to be
    "shrine": [(30, 90, .4), M("a2_shrine", (0, 16.5), (22, 16.5), 1), (58, 96, .9), (64, 96, 1)],
    "mill": [(392, 108, .4), M("a1_mill", (10.5, 0), (10.5, 17), 1.1), (383, 162, 1.1), (385, 170, 1.2)],
    "granary": [(84, 150, .4), M("a1_granary", (19, 0), (19, 17), 1.4), (78, 192, 1.3), (70, 211, 1.4)],
    "terraces": [(32, 142, .4), M("a2_terraces", (.5, 0), (.5, 23), 1.2), (24, 186, 1.3), (13, 199, 1.8)],
    "commons": [(70, 213, 1), M("a3_commons", (24.5, 0), (24.5, 24), 1.1), (82, 264, 1.3), (86, 292, 2)],
    "harbour": [M("a2_harbour", None, (15, 21), 2.4), (121, 292, 3.5)],
}
MAIN = ("brenne", "aske", "lisk", "trunk")

# Land lies inside this shore; the sea is to the west and south.
SHORE = [(20, -8), (17, 60), (23, 128), (13, 190), (20, 229), (25, 232), (25, 249), (48, 250), (52, 269), (79, 270),
         (92, 283), (112, 284), (131, 285), (137, 314), (160, 316), (200, 330), (260, 334), (340, 328), (430, 332),
         (430, -8)]

SPINE = [(24, 6, .55), (100, 14, .85), (172, 6, 1.0), (232, 18, .9), (300, 6, 1.0), (352, 32, .92), (392, 68, .85),
         (412, 126, .6), (430, 190, .4)]
PASSES = [(188, 24), (366, 60)]                       # Ketter's saddle and the Spine Gate
# ridges running down off the crest; the valleys between them are where people and water are
SPURS = [[(60, 14), (66, 32), (60, 50)], [(100, 14), (110, 34), (124, 46), (128, 64)], [(150, 10), (156, 34), (170, 52)],
         [(232, 18), (240, 36), (234, 58), (246, 74)], [(300, 6), (292, 28), (308, 46), (304, 66)],
         [(352, 32), (334, 52), (340, 74), (326, 90)], [(392, 68), (372, 88), (368, 106)], [(412, 126), (394, 140)]]
# small mountains on their own, away from any range: (x, y, peaks)
LONE = [(294, 196, 3), (188, 96, 4), (42, 214, 2), (398, 196, 3), (254, 266, 2), (122, 92, 2), (300, 98, 2)]
# (x, y, half width, half height): the Thornwick mere, Mortlake, Ketter's tarn, Corvel water, a hill lake
LAKES = [(70, 212, 8, 5), (356, 188, 12, 7), (204, 62, 7, 4), (370, 280, 12, 7), (112, 84, 6, 4)]
# where side streams rise; each is followed downhill until it meets a river, a lake's stream or the sea
TRIBUTARIES = [(108, 62), (204, 62), (336, 84), (406, 192), (246, 214), (36, 134), (330, 272), (370, 280), (112, 84)]
# (x, y, radius, height): darkwood upland, border hills, Corvel Knap, the Corvel mesa, Thornwick downs, the city hill
UPLANDS = [(52, 98, 36, .16), (350, 110, 42, .2), (268, 204, 9, .16), (390, 240, 20, .24), (48, 188, 40, .1),
           (188, 222, 13, .09), (112, 50, 20, .12), (140, 66, 34, .1), (372, 180, 28, .08), (30, 236, 12, .08)]
FEN = [(218, 300, 66, 26), (292, 312, 42, 16), (170, 290, 22, 20)]          # (x, y, half width, half height)

BIOME_AT = {"frontier": [(350, 140), (310, 108), (390, 180), (270, 90)],
            "riverlands": [(225, 130), (170, 205), (300, 180), (110, 130), (160, 90), (190, 250), (30, 215), (50, 260),
                           (95, 265)],
            "thornwick": [(55, 180), (75, 225), (50, 145)], "crimson": [(320, 235), (375, 245), (270, 225), (330, 290)],
            "darkwood": [(52, 98), (60, 70), (40, 122)], "fen": [(215, 302), (285, 315)]}

TOWNS = [  # (x, y, houses, spread, has a keep): the named places, drawn on the land-only map
    (157, 212, 270, 33, True),        # Silvermarch, on both banks
    (139, 268, 26, 8, False),         # Brighthaven, at the river's mouth
    (80, 207, 18, 6, False),          # Thornwick, by its mere
    (356, 173, 12, 5, False),         # Mortlake, on the lake's north shore
    (370, 268, 10, 5, False),         # Corvel, above its water
    (150, 40, 6, 5, True), (381, 130, 9, 5, False), (300, 128, 12, 5, False)]        # hill towns: wells only


# ───────────────────────────── noise and distance ─────────────────────────────
def _lattice(ix, iy, seed):
    with np.errstate(over="ignore"):                  # wrapping multiplication is the hash
        h = (ix.astype(np.uint32) * np.uint32(374761393)) ^ (iy.astype(np.uint32) * np.uint32(668265263)) \
            ^ np.uint32((seed * 2246822519) & 0xFFFFFFFF)
        h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    return ((h ^ (h >> np.uint32(16))) & np.uint32(0xFFFF)).astype(np.float32) / np.float32(65535)


def noise(u, v, cell, seed):
    """Value noise in [0, 1) fixed to the world, so any two cuts of the map agree."""
    fu, fv = u / cell, v / cell
    iu, iv = np.floor(fu), np.floor(fv)
    tu, tv = (fu - iu).astype(np.float32), (fv - iv).astype(np.float32)
    tu, tv = tu * tu * (3 - 2 * tu), tv * tv * (3 - 2 * tv)
    iu, iv = iu.astype(np.int64), iv.astype(np.int64)
    a, b = _lattice(iu, iv, seed), _lattice(iu + 1, iv, seed)
    c, d = _lattice(iu, iv + 1, seed), _lattice(iu + 1, iv + 1, seed)
    top, bot = a + (b - a) * tu, c + (d - c) * tu
    return top + (bot - top) * tv


def fbm(u, v, cell, seed, octaves=4):
    total, amp, norm = 0.0, 1.0, 0.0
    for i in range(octaves):
        total = total + noise(u, v, cell / 2 ** i, seed + i * 17) * amp
        norm += amp
        amp *= .5
    return total / norm


def distance(mask: np.ndarray) -> np.ndarray:
    """Tiles from each cell to the nearest True cell (two chamfer sweeps)."""
    h, w = mask.shape
    d = [[0.0 if m else 1e9 for m in row] for row in mask.tolist()]
    for ys, xs, back in ((range(h), range(w), -1), (range(h - 1, -1, -1), range(w - 1, -1, -1), 1)):
        for y in ys:
            row, prev = d[y], d[y + back] if 0 <= y + back < h else None
            for x in xs:
                best = row[x]
                if 0 <= x + back < w and row[x + back] + 1 < best:
                    best = row[x + back] + 1
                if prev is not None:
                    if prev[x] + 1 < best:
                        best = prev[x] + 1
                    if x > 0 and prev[x - 1] + 1.414 < best:
                        best = prev[x - 1] + 1.414
                    if x + 1 < w and prev[x + 1] + 1.414 < best:
                        best = prev[x + 1] + 1.414
                row[x] = best
    return np.asarray(d, np.float32)


def _inside(px, py, poly):
    hit = np.zeros(px.shape, bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if y0 == y1:
            continue
        hit ^= ((y0 > py) != (y1 > py)) & (px < (x1 - x0) * (py - y0) / (y1 - y0) + x0)
    return hit


# ───────────────────────────── rectangles and rivers ──────────────────────────
def rect_at(map_id, cx, cy):
    w, h = atlas.LAYOUTS[map_id].size
    return (int(round(cx - w / 2)), int(round(cy - h / 2)), w, h)


def _overlap(a, b, gap=GAP):
    return a[0] < b[0] + b[2] + gap and b[0] < a[0] + a[2] + gap and a[1] < b[1] + b[3] + gap and b[1] < a[1] + a[3] + gap


def _outward(p, size):
    x, y = p
    w, h = size
    edges = {(-1, 0): x, (1, 0): w - x, (0, -1): y, (0, 1): h - y}
    return min(edges, key=edges.get)


def course(name: str, rects: dict, natural=False) -> list:
    """One river as vertices (x, y, width, held): held stretches are straight (through and into a battlefield),
    the rest wander."""
    pts = []
    for item in RIVERS[name]:
        if item[0] != "map":
            pts.append((float(item[0]), float(item[1]), item[2], False))
            continue
        _, mid, came, went, width = item
        x, y, w, h = rects[mid]
        if natural:
            ends = [p for p in (came, went) if p is not None]
            at = (x + w / 2, y + h / 2) if mid == "a3_confluence" else (x + sum(p[0] for p in ends) / len(ends),
                                                                         y + sum(p[1] for p in ends) / len(ends))
            pts.append((at[0], at[1], width, False))
            continue
        for i, p in enumerate((came, went)):
            if p is None:
                continue
            ox, oy = _outward(p, (w, h))
            at = (x + p[0], y + p[1], width, True)
            out = (x + p[0] + ox * 3.0, y + p[1] + oy * 3.0, width, True)
            pts += [out, at] if i == 0 else [at, out]
    rng = np.random.default_rng(SEED + sum(map(ord, name)))

    def wander(a, b):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        if length < 2.2:
            return [b]
        k = rng.uniform(-.24, .24)
        mid = ((a[0] + b[0]) / 2 - (b[1] - a[1]) * k, (a[1] + b[1]) / 2 + (b[0] - a[0]) * k, (a[2] + b[2]) / 2, False)
        return wander(a, mid) + wander(mid, b)

    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        if a[3] and b[3]:
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 2))
            out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, a[2] + (b[2] - a[2]) * i / n, True)
                    for i in range(1, n + 1)]
        else:
            out += wander(a, b)
    for _ in range(2):
        out = [out[0]] + [p if p[3] else ((a[0] + 2 * p[0] + b[0]) / 4, (a[1] + 2 * p[1] + b[1]) / 4, p[2], False)
                          for a, p, b in zip(out, out[1:], out[2:])] + [out[-1]]
    return out


def _river_tiles(courses: dict, names, extra=0.0) -> np.ndarray:
    mask = np.zeros((H, W), bool)
    for name in names:
        pts = courses[name]
        for a, b in zip(pts, pts[1:]):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 1
            for i in range(n):
                t = i / n
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                r = (a[2] + (b[2] - a[2]) * t) / 2 + extra
                x0, x1 = max(0, int(x - r)), min(W, int(x + r) + 1)
                y0, y1 = max(0, int(y - r)), min(H, int(y + r) + 1)
                if x1 > x0 and y1 > y0:
                    mask[y0:y1, x0:x1] = True
    return mask


def _spine(u, v):
    """Height of the Spine at each point: the crest, its foothills and the spurs that run off it."""
    out = np.zeros(u.shape, np.float32)
    for (x0, y0, p0), (x1, y1, p1) in zip(SPINE, SPINE[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((u - x0) * dx + (v - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(u - x0 - t * dx, v - y0 - t * dy)
        peak = p0 + (p1 - p0) * t
        out = np.maximum(out, peak * (.66 * np.exp(-(d / 16) ** 2) + .28 * np.exp(-(d / 42) ** 2)))
    for line in SPURS:
        lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(line, line[1:])]
        done = 0.0
        for (x0, y0), (x1, y1), length in zip(line, line[1:], lengths):
            dx, dy = x1 - x0, y1 - y0
            t = np.clip(((u - x0) * dx + (v - y0) * dy) / (dx * dx + dy * dy), 0, 1)
            d = np.hypot(u - x0 - t * dx, v - y0 - t * dy)
            along = (done + t * length) / sum(lengths)
            out = np.maximum(out, (.62 - .34 * along) * np.exp(-(d / 8) ** 2))
            done += length
    for x, y in PASSES:
        out *= 1 - .45 * np.exp(-(np.hypot((u - x) * 1.7, (v - y) * .6) / 14) ** 2)
    return out.astype(np.float32)


def place(rects: dict, sea: np.ndarray, rivers: np.ndarray) -> dict:
    """The battlefields without water of their own go to the nearest dry, free ground to their site."""
    blocked = sea | rivers
    for mid, (cx, cy) in SITES.items():
        if mid in rects:
            continue
        best = None
        for r in range(0, 90):
            for dy in range(-r, r + 1):
                for dx in ((-r, r) if abs(dy) != r else range(-r, r + 1)):
                    x, y, w, h = rect = rect_at(mid, cx + dx, cy + dy)
                    if x < 3 or y < 3 or x + w > W - 3 or y + h > H - 3:
                        continue
                    if blocked[y - 1:y + h + 1, x - 1:x + w + 1].any() or any(_overlap(rect, o) for o in rects.values()):
                        continue
                    d = math.hypot(dx, dy)
                    if best is None or d < best[0]:
                        best = (d, rect)
            if best and r >= best[0]:
                break
        assert best, f"no ground for {mid}"
        rects[mid] = best[1]
    return rects


def _streams(height: np.ndarray, outlet: np.ndarray) -> list:
    """The side streams: flood the land inward from the sea and the rivers, so every tile drains to one of them, then
    follow each chosen source downhill. Returns segments (x0, y0, w0, x1, y1, w1)."""
    h = height.tolist()
    parent = [[None] * W for _ in range(H)]
    done = outlet.tolist()
    heap = [(h[y][x], x, y) for y, x in zip(*(a.tolist() for a in np.nonzero(outlet)))]
    heapq.heapify(heap)
    rough = np.random.default_rng(SEED + 30).random((H, W)).tolist()     # on a flat, water still picks a crooked way
    while heap:
        level, x, y = heapq.heappop(heap)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H and not done[yy][xx]:
                done[yy][xx] = True
                parent[yy][xx] = (x, y)
                heapq.heappush(heap, (max(h[yy][xx], level + 1e-4 + rough[yy][xx] * .004), xx, yy))

    out, used = [], set()
    for x, y in TRIBUTARIES:
        path = [(x, y)]
        while parent[y][x] is not None and (x, y) not in used:
            used.add((x, y))
            x, y = parent[y][x]
            path.append((x, y))
        pts = [(path[0][0] + .5, path[0][1] + .5)]
        for i in range(3, len(path) - 1, 3):                  # a point every few tiles, nudged off the grid
            px, py = path[i]
            pts.append((px + .5 + (float(_lattice(np.int64(px), np.int64(py), 71)) - .5) * 1.8,
                        py + .5 + (float(_lattice(np.int64(px), np.int64(py), 72)) - .5) * 1.8))
        pts.append((path[-1][0] + .5, path[-1][1] + .5))
        fine = [pts[0]]
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            bend = (float(_lattice(np.int64(a[0] * 7), np.int64(a[1] * 7), 73)) - .5) * .7
            fine += [((a[0] + b[0]) / 2 - (b[1] - a[1]) * bend, (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend), b]
        for _ in range(2):
            fine = [fine[0]] + [((a[0] + 2 * q[0] + b[0]) / 4, (a[1] + 2 * q[1] + b[1]) / 4)
                                for a, q, b in zip(fine, fine[1:], fine[2:])] + [fine[-1]]
        for i, (a, b) in enumerate(zip(fine, fine[1:])):
            width = .5 + 1.3 * i / len(fine)
            out.append((a[0], a[1], width, b[0], b[1], width + 1.3 / len(fine)))
    return out


def _lakes(u, v) -> np.ndarray:
    """1 at a lake's middle, falling through 0 at its shore (the painter roughens the shore)."""
    out = np.full(u.shape, -9.0, np.float32)
    for x, y, rx, ry in LAKES:
        out = np.maximum(out, 1 - np.hypot((u - x) / rx, (v - y) / ry).astype(np.float32))
    return out


def _box(a: np.ndarray, r: int) -> np.ndarray:
    """Mean of each (2r+1) square."""
    p = np.pad(a.astype(np.float64), r, mode="edge").cumsum(0).cumsum(1)
    p = np.pad(p, ((1, 0), (1, 0)))
    k = 2 * r + 1
    return ((p[k:, k:] - p[:-k, k:] - p[k:, :-k] + p[:-k, :-k]) / (k * k)).astype(np.float32)


# ───────────────────────────── the whole country ──────────────────────────────
def build(natural=False) -> dict:
    """natural: the land as it is with no battlefields on it. The battlefields are sited the same either way."""
    v, u = np.mgrid[0:H, 0:W].astype(np.float64) + .5
    rects = {mid: rect_at(mid, *SITES[mid]) for mid in FIXED}
    for a in rects:
        for b in rects:
            assert a >= b or not _overlap(rects[a], rects[b]), (a, b, rects[a], rects[b])

    # shore: the outline, roughened everywhere except where a shore battlefield has drawn its own
    calm = np.ones((H, W), np.float32)
    for mid in COASTAL:
        x, y, w, h = rects[mid]
        d = np.hypot(np.maximum(0, np.maximum(x - u, u - x - w)), np.maximum(0, np.maximum(y - v, v - y - h)))
        calm *= np.clip((d - 1) / 10, 0, 1).astype(np.float32)
    wu = u + (fbm(u, v, 26, SEED + 1) - .5) * 17 * calm
    wv = v + (fbm(u, v, 26, SEED + 2) - .5) * 17 * calm
    sea = ~_inside(wu, wv, SHORE)
    for mid in COASTAL:                                   # their own ground is never drowned from outside
        x, y, w, h = rects[mid]
        sea[y:y + h, x:x + w] = False
    inland = distance(sea)
    offshore = distance(~sea)

    courses = {name: course(name, rects) for name in RIVERS}

    # height: a rise from the shore, the Spine, the named uplands and rough ground on all of it
    spine = _spine(u + (fbm(u, v, 30, SEED + 3) - .5) * 26, v + (fbm(u, v, 30, SEED + 4) - .5) * 26)
    height = .03 + .17 * np.clip(inland / 130, 0, 1) + .05 * np.clip((u - 160) / 260, 0, 1) + spine
    hu, hv = u + (fbm(u, v, 14, SEED + 14) - .5) * 14, v + (fbm(u, v, 14, SEED + 15) - .5) * 14
    for x, y, r, lift in UPLANDS:
        height += lift * np.exp(-(np.hypot(hu - x, hv - y) / r) ** 2)
    rough = .025 + .22 * np.clip((spine - .18) / .6, 0, 1)
    height += (fbm(u, v, 17, SEED + 5) - .5) * rough * 1.7 + (fbm(u, v, 46, SEED + 6) - .5) * .07

    fen = np.zeros((H, W), np.float32)
    for x, y, rx, ry in FEN:
        d = np.hypot((u - x) / rx, (v - y) / ry) + (fbm(u, v, 15, SEED + 7) - .5) * .8
        fen = np.maximum(fen, np.clip((1.05 - d) * 3, 0, 1).astype(np.float32))
    height = height * (1 - fen) + (.04 + (height - .04) * .08) * fen
    for x, y, n in LONE:                                   # a mountain on its own, steep and small
        height += (.2 + .02 * n) * np.exp(-(np.hypot(hu - x, hv - y) / (5 + n * 1.6)) ** 2)

    lake = _lakes(u, v)
    lone = np.zeros((H, W), bool)
    for x, y, n in LONE:
        lone |= np.hypot(u - x, v - y) < 3 + n
    rects = place(rects, sea, _river_tiles(courses, RIVERS) | (lake > -.15) | lone)
    if natural:
        courses = {name: course(name, rects, True) for name in RIVERS if name != "harbour"}

    # the rivers cut their valleys: height can rise only so fast away from the water, and water only falls
    height = height.astype(np.float32)
    for x, y, rx, ry in LAKES:                             # still water lies flat, at the lowest ground round it
        basin = np.hypot((u - x) / rx, (v - y) / ry)
        level = float(np.percentile(height[basin < 1], 15))
        ease = np.clip(1.9 - basin, 0, 1).astype(np.float32)
        height = height * (1 - ease) + level * ease
    for name in MAIN:
        level = 1.0
        for x, y, width, _ in courses[name]:
            xi, yi = min(max(int(x), 0), W - 1), min(max(int(y), 0), H - 1)
            level = max(.02, min(level, float(height[yi, xi]) - .012))
            upland = min(1.0, max(0.0, (level - .16) / .3))
            x0, x1, y0, y1 = max(0, xi - 48), min(W, xi + 49), max(0, yi - 48), min(H, yi + 49)
            d = np.maximum(0, np.hypot(u[y0:y1, x0:x1] - x, v[y0:y1, x0:x1] - y) - width / 2)
            np.minimum(height[y0:y1, x0:x1], (level + (.0022 + .004 * upland) * d + (.00007 + .001 * upland) * d * d
                                             + .0012 * np.maximum(0, d - 22) ** 2).astype(np.float32), out=height[y0:y1, x0:x1])

    rivers = _river_tiles(courses, courses)
    covered = np.zeros((H, W), bool)
    for x, y, w, h in rects.values():
        covered[y:y + h, x:x + w] = True

    # side streams run round a battlefield, not into it
    bumped = height + covered * .05 + (noise(u, v, 3, SEED + 8) - .5).astype(np.float32) * .012
    streams = _streams(bumped, sea | _river_tiles(courses, courses))
    near_river = distance(rivers | _river_tiles_from(streams))
    near_water = np.minimum(near_river, distance(lake > 0))

    # where the land is flat in broad swaths, and only there, people plough
    gy, gx = np.gradient(_box(height, 2))
    level_ground = (np.hypot(gx, gy) < .009) & (height < .34) & ~sea & (fen < .35) & (lake < -.12)
    flat = np.where(level_ground, 1.0, 0.0).astype(np.float32)
    broad = _box(flat, 9)
    villages = _villages(broad, flat, near_water, covered)
    fields = np.zeros((H, W), np.float32)
    for x, y, reach, _ in villages:
        d = np.hypot(u - x, (v - y) * 1.15) + (fbm(u, v, 9, SEED + 13) - .5) * 13
        fields = np.maximum(fields, np.clip((reach - d) / 2, 0, 1).astype(np.float32))
    for x, y, houses, spread, keep in TOWNS:              # a town eats from a wide ring of fields
        if houses >= 9 and y > 100:
            d = np.hypot(u - x, (v - y) * 1.15) + (fbm(u, v, 11, SEED + 16) - .5) * 18
            fields = np.maximum(fields, np.clip((spread + 14 - d) / 2, 0, 1).astype(np.float32))
    farm = fields * _box(flat, 1) * ~sea * np.clip((inland - 3) / 3, 0, 1)

    # woods: the dark wood, the slopes, river banks and stray copses; never on a village's ploughland
    wood = fbm(u, v, 21, SEED + 9)
    patch = fbm(u, v, 7, SEED + 10)
    forest = np.clip((wood - .585) * 9, 0, 1) * np.clip(patch * 2.4 - .65, 0, 1)
    dark = np.hypot((u - 56) / 46, (v - 96) / 52) + (fbm(u, v, 19, SEED + 12) - .5) * .9
    forest = np.maximum(forest, np.clip((1.0 - dark) * 4, 0, 1))
    hills = np.clip(1 - np.abs(height - .37) / .17, 0, 1) * np.clip(patch * 3 - 1.0, 0, 1)
    forest = np.maximum(forest, hills)
    forest = np.maximum(forest, np.clip(1 - np.abs(near_river - 1.8) / 1.4, 0, 1) * np.clip(patch * 3 - 1.5, 0, 1))
    plains = np.exp(-(np.hypot((u - 315) / 80, (v - 245) / 55)) ** 4)          # the Crimson Plains are open country
    forest *= 1 - .75 * plains
    towns = np.zeros((H, W), np.float32)
    for x, y, _, spread, _ in TOWNS:
        towns = np.maximum(towns, np.exp(-(np.hypot(u - x, v - y) / (spread * 1.3)) ** 2).astype(np.float32))
    forest *= np.clip((.55 - height) * 8, 0, 1) * (1 - fen * .9) * (1 - np.clip(towns * 1.6, 0, 1)) * ~sea
    forest *= (1 - np.clip(farm * 1.6, 0, 1)) * (lake < -.1)

    biomes = {}
    for name, anchors in BIOME_AT.items():
        score = np.zeros((H, W), np.float32)
        for x, y in anchors:
            score = np.maximum(score, np.exp(-(np.hypot(u - x, v - y) / 52) ** 2).astype(np.float32))
        biomes[name] = score * (.7 if name == "thornwick" else 1)
    biomes["heights"] = np.clip((height - .3) * 3.2, 0, 1.4).astype(np.float32)
    biomes["fen"] = np.maximum(biomes["fen"] * .6, fen * 1.3)

    meadow = np.clip((4.5 - distance(_river_tiles(courses, MAIN))) / 2, 0, 1) * np.clip((.3 - height) * 9, 0, 1)
    return dict(height=height.astype(np.float32), sea=sea, coast=(inland - offshore).astype(np.float32),
                fen=fen, forest=forest.astype(np.float32), farm=farm.astype(np.float32), biomes=biomes,
                courses=courses, streams=streams, rects=rects, covered=covered, lake=lake,
                near_water=near_water, meadow=meadow.astype(np.float32), villages=villages)


def _river_tiles_from(segments) -> np.ndarray:
    mask = np.zeros((H, W), bool)
    for x0, y0, _, x1, y1, _ in segments:
        for t in (0, .5, 1):
            x, y = int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)
            if 0 <= x < W and 0 <= y < H:
                mask[y, x] = True
    return mask


def _villages(broad, flat, near_water, covered) -> list:
    """(x, y, reach of its fields, which way its furrows run). Villages stand on level ground with water in walking
    distance; the broader the level ground, the closer they stand and the further they plough."""
    rng = np.random.default_rng(SEED + 20)
    near_town = np.zeros((H, W), np.float32)
    v, u = np.mgrid[0:H, 0:W]
    for x, y, houses, spread, _ in TOWNS:
        if houses >= 9:
            near_town = np.maximum(near_town, np.exp(-((np.hypot(u - x, v - y) - spread - 14) / 22.0) ** 2).astype(np.float32))
    good = (flat > 0) & (broad > .55) & (near_water > 1.5) & (near_water < 24) & ~covered
    score = broad + near_town * .7 + np.clip((12 - near_water) / 24, 0, .5) + rng.random((H, W)) * .25
    ys, xs = np.nonzero(good)
    out: list = []
    for i in np.argsort(-score[ys, xs]):
        x, y = int(xs[i]), int(ys[i])
        if covered[max(0, y - 3):y + 4, max(0, x - 3):x + 4].any():
            continue
        if any(math.hypot(x - a, y - b) < (17 if broad[y, x] > .8 else 26) for a, b, _, _ in out):
            continue
        if any(math.hypot(x - a, y - b) < sp + 7 for a, b, _, sp, _ in TOWNS):
            continue
        out.append((x, y, float(6 + 8 * np.clip((broad[y, x] - .5) * 2, 0, 1)), float(rng.uniform(-.5, .5))))
        if len(out) == 68:
            break
    return out
