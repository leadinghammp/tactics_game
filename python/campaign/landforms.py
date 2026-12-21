"""
Mountains and hills, drawn as landforms larger than a tile.

A connected run of mountain tiles is one range: summits are joined by a crest line, spurs run off the crest, and the
faces that fall away from both are lit from the west and throw a shadow on the ground to the east. This module decides
shape and light only; the rock and snow pixels are rd-flow-64 materials from the master sheet (mastersheet.MATERIALS).
A run of hill tiles is one stretch of rolling ground, drawn as light and shadow over whatever grows there.

Both are computed for the whole map at once and only then cut by the 32 px grid, so there are no seams between tiles.
The construction follows how Fire Emblem's field tilesets build their ranges; the art is our own.
"""
from __future__ import annotations

import numpy as np
from campaign.flavour import _components
from campaign.sun import shift

T = 32

def noise(h, w, cell, rng, stretch=(1, 1)):
    cy, cx = cell * stretch[0], cell * stretch[1]
    g = rng.random((int(h / cy) + 2, int(w / cx) + 2))
    y, x = np.arange(h) / cy, np.arange(w) / cx
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = (y - y0)[:, None], (x - x0)[None, :]
    fy, fx = fy*fy*(3-2*fy), fx*fx*(3-2*fx)
    a, b, c, d = g[y0][:, x0], g[y0][:, x0+1], g[y0+1][:, x0], g[y0+1][:, x0+1]
    return (a*(1-fx)+b*fx)*(1-fy)+(c*(1-fx)+d*fx)*fy

def blur(a, r, n=2):
    for _ in range(n):
        for ax in (0, 1):
            p = np.pad(a, [(r+1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge")
            c = p.cumsum(ax, dtype=np.float64)
            k = 2*r+1
            a = ((np.take(c, range(k, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax]-k), ax)) / k).astype(np.float32)
    return a

def distance(mask):
    """Chamfer distance to the nearest False pixel, computed at quarter resolution."""
    s = mask[::4, ::4]
    h, w = s.shape
    d = np.where(s, 1e6, 0).astype(np.float32)
    for _ in range(2):
        for y in range(h):
            if y:
                up = d[y-1]; d[y] = np.minimum(d[y], up + 1)
                d[y, 1:] = np.minimum(d[y, 1:], up[:-1] + 1.41); d[y, :-1] = np.minimum(d[y, :-1], up[1:] + 1.41)
            for x in range(1, w):
                if d[y, x-1] + 1 < d[y, x]: d[y, x] = d[y, x-1] + 1
        d = d[::-1, ::-1]
    big = np.kron(d * 4, np.ones((4, 4), np.float32))[:mask.shape[0], :mask.shape[1]]
    return blur(big, 3)

def _broken(a, b, rng, rough=.16):
    pts = [np.asarray(a, np.float32), np.asarray(b, np.float32)]
    while True:
        out, split = [pts[0]], False
        for p, q in zip(pts, pts[1:]):
            L = float(np.hypot(*(q[:2] - p[:2])))
            if L > 26:
                m = (p + q) / 2
                k = rng.uniform(-rough, rough)
                m[0] += -(q[1] - p[1]) * k; m[1] += (q[0] - p[0]) * k
                m[2] *= rng.uniform(.88, 1.06)
                out.append(m); split = True
            out.append(q)
        pts = out
        if not split: return pts

def crest(body, d, rng):
    """Height field of a range: summits joined by a crest line, spurs running off it, planar faces falling from both."""
    h_, w_ = body.shape
    segs = []
    def line(a, b, rough=.16):
        pts = _broken(a, b, rng, rough)
        segs.extend(zip(pts, pts[1:]))
        return pts
    for rows_, cols_, own in _regions(body):
        dd = np.where(own, d[rows_, cols_], 0)
        oy, ox = rows_.start, cols_.start
        top = float(dd.max())
        cand = np.argwhere(dd > max(7, min(top * .5, 30)))[::7]
        summits = []
        score = dd[cand[:, 0], cand[:, 1]] * rng.uniform(.75, 1.25, len(cand)) if len(cand) else []
        for i in np.argsort(-np.asarray(score)):
            y, x = cand[i]
            if all((y - q[0]) ** 2 + (x - q[1]) ** 2 > 84 ** 2 for q in summits):
                summits.append((y, x))
        if not summits:
            y, x = np.unravel_index(dd.argmax(), dd.shape); summits = [(y, x)]
        pts = [np.asarray((x + ox, y + oy, min(dd[y, x] * 1.05 + 8, 92) * rng.uniform(.85, 1.1)), np.float32) for y, x in summits]
        linked, rest, crest_pts = [pts[0]], pts[1:], [pts[0]]
        while rest:
            i, j = min(((i, j) for i in range(len(linked)) for j in range(len(rest))), key=lambda t: np.hypot(*(linked[t[0]][:2] - rest[t[1]][:2])))
            q = rest.pop(j)
            crest_pts += line(linked[i], q)
            linked.append(q)
        if len(pts) == 1:
            p0 = pts[0]; r = max(top * .7, 9)
            crest_pts += line(p0, (p0[0] + r * rng.uniform(.2, .7), p0[1] + r, p0[2] * .35))
            crest_pts += line(p0, (p0[0] - r * rng.uniform(.2, .7), p0[1] - r * .8, p0[2] * .45))
        # spurs: from the crest down toward the edge, alternating sides
        last = None; side = 1
        for c in crest_pts:
            if last is not None and np.hypot(*(c[:2] - last)) < 38: continue
            last = c[:2].copy(); side = -side
            reach = float(d[int(np.clip(c[1], 0, h_ - 1)), int(np.clip(c[0], 0, w_ - 1))]) * rng.uniform(.75, 1.15) + 6
            ang = rng.uniform(.35, 1.2) if side > 0 else rng.uniform(1.95, 2.8)
            end = (c[0] + np.cos(ang) * reach, c[1] + np.sin(ang) * reach, c[2] * rng.uniform(.12, .28))
            line(c, end, .2)
    h = np.zeros((h_, w_), np.float32)
    slope = 1.02
    for p, q in segs:
        R = max(p[2], q[2]) / slope + 2
        x0, x1 = int(max(min(p[0], q[0]) - R, 0)), int(min(max(p[0], q[0]) + R, w_))
        y0, y1 = int(max(min(p[1], q[1]) - R, 0)), int(min(max(p[1], q[1]) + R, h_))
        if x0 >= x1 or y0 >= y1: continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        vx, vy = q[0] - p[0], q[1] - p[1]
        t = np.clip(((xx - p[0]) * vx + (yy - p[1]) * vy) / max(vx * vx + vy * vy, 1e-3), 0, 1)
        dist = np.hypot(xx - p[0] - t * vx, yy - p[1] - t * vy)
        np.maximum(h[y0:y1, x0:x1], p[2] + t * (q[2] - p[2]) - slope * dist, out=h[y0:y1, x0:x1])
    foot = 9 * np.tanh(d / 9)
    h = np.maximum(h, foot) * np.clip(d / 7, 0, 1) ** .5
    h += (noise(h_, w_, 9, rng) - .5) * 5
    return np.where(body, np.maximum(h, 1), 0).astype(np.float32)

def mountains(img: np.ndarray, rows, biome: str, seed: int) -> None:
    biome_rock = ROCK_OF.get(biome, "grey")
    cells = np.asarray([[c == "M" for c in r] for r in rows])
    if not cells.any(): return
    rng = np.random.default_rng(seed)
    H, W = img.shape[:2]
    P = 3 * T                                   # ranges run on past the edge of the map
    big = np.pad(np.kron(cells, np.ones((T, T), bool)), P, mode="edge")
    h_, w_ = big.shape
    occ = blur(big.astype(np.float32), 7)
    jag = (noise(h_, w_, 21, rng) - .5) * .55 + (noise(h_, w_, 7, rng) - .5) * .42 + (noise(h_, w_, 3, rng) - .5) * .2
    # outcrops of a few tiles taper to a point uphill instead of filling their rectangle
    padded = np.pad(cells, 3, mode="edge")
    comps = _components({(int(x), int(y)) for y, x in np.argwhere(padded)})
    small = np.zeros_like(big)
    taper = np.ones((h_, w_), np.float32)
    for comp in comps:
        if len(comp) <= 6:
            xs_, ys_ = [p[0] for p in comp], [p[1] for p in comp]
            sl = (slice(min(ys_), max(ys_) + 1), slice(min(xs_), max(xs_) + 1))
            inside = np.zeros((sl[0].stop - sl[0].start, sl[1].stop - sl[1].start), bool)
            for px_, py_ in comp:
                inside[py_ - sl[0].start, px_ - sl[1].start] = True
            y0, y1, x0, x1 = sl[0].start * T, sl[0].stop * T, sl[1].start * T, sl[1].stop * T
            yy_, xx_ = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            up = (y1 - yy_) / (y1 - y0)
            off = np.abs(xx_ - (x0 + x1) / 2) / ((x1 - x0) / 2)
            t_ = np.clip((1.12 - off - up * .72) * 4, 0, 1)
            foot = noise(1, x1 - x0, 13, rng)[0] * 15 + noise(1, x1 - x0, 4, rng)[0] * 5      # a broken foot, not a ruled one
            t_ *= np.clip((y1 - yy_ - foot[None, :]) / 3, 0, 1)
            own = np.kron(inside, np.ones((T, T), bool))
            taper[y0:y1, x0:x1][own] = t_[own]
            small[y0:y1, x0:x1] |= own
    body = (occ + jag) * np.where(small, .25 + .95 * taper, 1) > .43
    if small.any():                             # and nothing of them spills over the tile edge as slivers
        ranges = big & ~small
        halo = (blur(small.astype(np.float32), 12, 1) > 0) & ~small & ~(blur(ranges.astype(np.float32), 12, 1) > 0)
        body &= ~halo
    core = np.zeros((T, T), bool); core[11:-7, 11:-11] = True
    tiles = np.pad(np.kron(cells, core), P, mode="edge")
    body |= tiles
    d = distance(body)
    h = crest(body, d, rng)

    gy, gx = np.gradient(blur(h, 1, 1))
    from campaign.flavour import sun
    ux, uy = sun()["unit"]
    facing = gx * ux + gy * uy                      # >0: the ground rises away from the sun, so this face is turned toward it
    lum = .5 + .5 * np.tanh(facing * 1.5)
    # shade cast by higher ground between here and the sun
    shade = np.zeros_like(h)
    for k in range(3, 76, 3):
        shade = np.maximum(shade, shift(h, int(round(k * uy)), int(round(k * ux))) - h - k / sun()["reach"])
    lum -= np.clip(shade / 7, 0, 1) * .34
    # the pixels are rd-flow-64 rock and snow; the height field only says how much light each one gets
    from campaign.flavour import texture
    py, px = np.mgrid[:h_, :w_]

    mirror = -1 if sun()["side"] > 0 else 1      # the strokes follow the light round

    def material(name, where):
        return texture(name)[(py[where] - P) % 128, (mirror * (px[where] - P)) % 128]

    kind = "warm" if biome_rock == "warm" else "grey"
    lum += (noise(h_, w_, 9, rng) - .5) * .14
    tone = np.digitize(lum, (.27, .48, .7))
    col = np.zeros((h_, w_, 3), np.uint8)
    for level in range(4):
        where = body & (tone == level)
        col[where] = material(f"mtn_{kind}_{level}", where)
    if biome_rock == "snow":
        line = 50 + (noise(h_, w_, 31, rng) - .5) * 30 + (noise(h_, w_, 6, rng) - .5) * 14
        snow = np.digitize(lum, (.3, .58))
        for level in range(3):
            where = body & (h > line) & (snow == level)
            col[where] = material(f"mtn_snow_{level}", where)
    b = body[P:P+H, P:P+W]
    col, sh = col[P:P+H, P:P+W], shade[P:P+H, P:P+W]
    img[b] = col[b]
    cast = ~b & (sh > 2.5)
    img[cast] = (img[cast] * np.asarray((.56, .58, .68))).astype(np.uint8)


ROCK_OF = {"heights": "snow", "crimson": "warm", "thornwick": "warm"}


def _regions(mask: np.ndarray) -> list:
    """Connected regions of a pixel mask as [(row slice, column slice, mask within them)], found at quarter resolution."""
    small = np.kron(np.ones((1, 1), bool), mask[::4, ::4])
    h, w = small.shape
    seen = np.zeros_like(small)
    out = []
    for sy, sx in np.argwhere(small):
        if seen[sy, sx]:
            continue
        comp, todo = [], [(sy, sx)]
        seen[sy, sx] = True
        while todo:
            y, x = todo.pop()
            comp.append((y, x))
            for b, a in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= b < h and 0 <= a < w and small[b, a] and not seen[b, a]:
                    seen[b, a] = True
                    todo.append((b, a))
        ys, xs = [p[0] for p in comp], [p[1] for p in comp]
        own = np.zeros((max(ys) - min(ys) + 1, max(xs) - min(xs) + 1), bool)
        own[np.asarray(ys) - min(ys), np.asarray(xs) - min(xs)] = True
        sl = (slice(min(ys) * 4, min((max(ys) + 1) * 4, mask.shape[0])), slice(min(xs) * 4, min((max(xs) + 1) * 4, mask.shape[1])))
        big = np.kron(own, np.ones((4, 4), bool))[:sl[0].stop - sl[0].start, :sl[1].stop - sl[1].start]
        out.append((sl[0], sl[1], big & mask[sl]))
    return out


def hills(img: np.ndarray, grass: np.ndarray, rows, biome: str, seed: int) -> None:
    cells = np.asarray([[c == "h" for c in r] for r in rows])
    if not cells.any():
        return
    rng = np.random.default_rng(seed + 9)
    H, W = img.shape[:2]
    P = 2 * T
    occ = blur(np.pad(np.kron(cells, np.ones((T, T), np.float32)), P, mode="edge"), 13, 3)
    h_, w_ = occ.shape
    mass = np.clip((occ + (noise(h_, w_, 29, rng) - .5) * .35 - .08) / .72, 0, 1)
    mass = mass * mass * (3 - 2 * mass)
    # separate knolls, each with its own lit and shaded side, scattered through the area
    h = np.zeros((h_, w_), np.float32)
    ys, xs = np.nonzero(cells)
    for cy, cx in zip(ys, xs):
        if rng.random() > .62 and len(ys) > 2:
            continue
        x0, y0 = cx * T + P + rng.uniform(4, 28), cy * T + P + rng.uniform(4, 28)
        rx, rz, amp = rng.uniform(30, 58), rng.uniform(22, 40), rng.uniform(13, 27)
        a_, b_ = int(max(y0 - rz, 0)), int(min(y0 + rz, h_))
        c_, d_ = int(max(x0 - rx, 0)), int(min(x0 + rx, w_))
        yy, xx = np.mgrid[a_:b_, c_:d_].astype(np.float32)
        r2 = ((xx - x0) / rx) ** 2 + ((yy - y0) / rz) ** 2
        np.maximum(h[a_:b_, c_:d_], amp * np.clip(1 - r2, 0, 1) ** 1.6, out=h[a_:b_, c_:d_])
    h *= (.35 + .65 * mass) * (.8 + .4 * noise(h_, w_, 15, rng))
    gy, gx = np.gradient(blur(h, 2, 1))
    from campaign.flavour import sun, texture
    ux, uy = sun()["unit"]                        # a slope that rises away from the sun faces it
    s = np.clip(np.tanh((gx * ux + gy * uy) * .75), -1, 1)
    cast = np.zeros_like(h)
    for k in range(3, 40, 3):
        cast = np.maximum(cast, shift(h, int(round(k * uy)), int(round(k * ux))) - h - k / sun()["reach"])
    s = (s - np.clip(cast / 9, 0, 1) * .5)[P:P + H, P:P + W]
    rise = (h / 27)[P:P + H, P:P + W]
    py, px = np.mgrid[:H, :W]
    # light in close steps over the grass that is already there; the combed rd-flow grass only on the steepest flanks
    step = np.round(np.clip(s + (noise(H, W, 5, rng) - .5) * .22, -1, 1) * 4) / 4
    gain = 1 + np.where(step > 0, .26, .34) * step + .07 * np.clip(rise, 0, 1)
    f = img[grass].astype(np.float32)
    warm = np.stack([gain, gain, 1 + (gain - 1) * .55], -1)[grass]
    img[grass] = np.clip(f * warm, 0, 255).astype(np.uint8)
    for kind, where in (("lit", grass & (step >= .75)), ("shade", grass & (step <= -.75))):
        tex = texture(f"slope_{biome}_{kind}")[py[where] % 128, px[where] % 128].astype(np.float32)
        img[where] = (img[where] * .6 + tex * .4).astype(np.uint8)


def roofs(img: np.ndarray, tops: np.ndarray, seed: int) -> None:
    """One hipped roof over each building. tops marks the tiles seen from above; every pixel belongs to the slope that
    falls toward its nearest eave, so ridges and hips come out of the footprint and run across as many tiles as it has."""
    if not tops.any():
        return
    from campaign.cliffs import _run
    from campaign.flavour import sun, texture
    H, W = img.shape[:2]
    mask = np.kron(tops, np.ones((T, T), bool))
    P = T
    big = np.pad(mask, P, mode="edge")                 # buildings cut by the map edge keep going
    d = np.stack([_run(big, 0, False), _run(big, 0, True), _run(big, 1, False), _run(big, 1, True)])
    d = d[:, P:P + H, P:P + W].astype(np.float32)      # to the north, south, west and east eave
    d[:2] *= 1.15
    order = np.sort(d, axis=0)
    face = d.argmin(0)
    ux, uy = sun()["unit"]
    normal = ((0, -1), (0, 1), (-1, 0), (1, 0))
    gain = [1 - .34 * (nx * ux + ny * uy) for nx, ny in normal]
    tex = texture("rooftile")
    py, px = np.mgrid[:H, :W]
    out = np.zeros((H, W, 3), np.float32)
    for k in range(4):
        here = mask & (face == k)
        a, b = (py, px) if k < 2 else (px, py)         # tile courses run along the eave
        if k in (0, 2):
            a = -a
        out[here] = tex[a[here] % 128, b[here] % 128] * gain[k]
    ridge = mask & (order[1] - order[0] < 2.6) & (order[0] > 5)
    out[ridge] = out[ridge] * .45 + np.asarray((214, 142, 112), np.float32) * .55
    under = mask & (order[1] - order[0] >= 2.6) & (order[1] - order[0] < 5) & (order[0] > 5)
    out[under] *= .72
    out[mask & (order[0] < 3)] *= .55                  # the eave
    img[mask] = np.clip(out[mask], 0, 255).astype(np.uint8)


FARMED = {"frontier", "riverlands", "thornwick", "crimson", "coast"}


def _mass(cells: np.ndarray, rng, jag=.6) -> np.ndarray:
    """Pixel mask of a run of tiles with a ragged outline that wanders either side of the grid."""
    occ = blur(np.pad(np.kron(cells, np.ones((T, T), np.float32)), T, mode="edge"), 7)
    h_, w_ = occ.shape
    n = (noise(h_, w_, 23, rng) - .5) * jag + (noise(h_, w_, 7, rng) - .5) * jag * .7 + (noise(h_, w_, 3, rng) - .5) * .2
    return (occ + n > .48)[T:-T, T:-T]


def ground(img: np.ndarray, gid: np.ndarray, rank: dict, m, biome: str, seed: int) -> None:
    """Ground features that span tiles: reedbeds, farmed parcels, broken paving outdoors, quays round town water."""
    from campaign import flavour
    from campaign.flavour import texture
    rows = m.terrain
    H, W = gid.shape
    py, px = np.mgrid[:H, :W]
    rng = np.random.default_rng(seed + 19)
    interior = biome in ("keep", "city")

    def cells(chars):
        return np.asarray([[c in chars for c in r] for r in rows])

    reeds = cells("r")
    if reeds.any():
        open_ = _mass(cells("rtT.,%~="), rng, .1)
        here = _mass(reeds, rng, .75) & open_
        tex = texture("reedbed").astype(np.float32)
        col = tex[py[here] % 128, px[here] % 128]
        if biome == "fen":
            col *= np.asarray((1.04, .94, .78), np.float32)
        img[here] = np.clip(col, 0, 255).astype(np.uint8)
        below = shift(here, 3, 0) & ~here & open_
        img[below] = (img[below] * .66).astype(np.uint8)

    if not interior:
        # open sand lies in dunes and open snow in drifts, lit from the same sun as everything else
        for g, amp, cool in (("sand", 26, (.86, .84, .9)), ("snow", 22, (.84, .89, 1.0))):
            here = gid == rank[g]
            if here.sum() < 6 * T * T:
                continue
            hgt = noise(H, W, 46, rng, (1, 1.9)) * amp + noise(H, W, 17, rng, (1, 1.6)) * amp * .28
            gy, gx = np.gradient(blur(hgt, 2, 1))
            ux, uy = flavour.sun()["unit"]
            step = np.round(np.tanh((gx * ux + gy * uy) * 1.5) * 4) / 4
            lo = np.clip(-step, 0, 1)[..., None] * (1 - np.asarray(cool, np.float32)) * 1.25
            gain = np.where(step[..., None] > 0, 1 + .09 * step[..., None], 1 - lo)
            img[here] = np.clip(img[here] * gain[here], 0, 255).astype(np.uint8)

        field = cells(",")
        for comp in _components({(int(x), int(y)) for y, x in np.argwhere(field)}):
            if len(comp) < 8 or biome not in FARMED:
                continue
            xs, ys = [p[0] for p in comp], [p[1] for p in comp]
            wide = max(xs) - min(xs) >= max(ys) - min(ys)
            strips = {}
            for x, y in comp:
                strips.setdefault((y if wide else x) // 3, set()).add((x, y))
            for k, strip in strips.items():
                kind = ("wheat", "green", "wheat", "plough", "wheat", "green", None)[
                    flavour._hash(k, min(xs) + min(ys) * 7, seed) % 7]
                if kind is None:
                    continue
                own = np.zeros_like(field)
                for x, y in strip:
                    own[y, x] = True
                here = _mass(own, rng, .35) & (gid == rank["field"])
                a, b = (py, px) if wide else (px, py)          # furrows run the length of the strip
                img[here] = texture(f"crop_{kind}")[a[here] % 128, b[here] % 128]
                edge = here & ~(shift(here, 2, 0) & shift(here, -2, 0) & shift(here, 0, 2) & shift(here, 0, -2))
                img[edge] = (img[edge] * .72).astype(np.uint8)

        # flagstones in the open are old paving: they break up into the turf instead of ending on a tile edge
        paved = gid == rank["floor"]
        inside = set().union(*flavour.rooms(rows) or [set()])
        loose = cells("_I.")
        for x, y in inside:
            loose[y, x] = False
        loose = np.kron(loose, np.ones((T, T), bool)) & paved
        if loose.any():
            soft = blur(np.pad(paved.astype(np.float32), 16, mode="edge"), 7)[16:-16, 16:-16]
            gone = loose & (soft + (noise(H, W, 11, rng) - .5) * .9 < .62)
            from campaign.render import tileset
            sheet, index, _ = tileset(biome)
            ox, oy = index["textures"]["plain"]
            img[gone] = sheet[oy + py[gone] % 128, ox + px[gone] % 128, :3]
            gid[gone] = rank["plain"]
    else:
        # a patch of weeds or garden in town frays into the paving instead of sitting on it as a square
        green = gid == rank["field"]
        if green.any():
            soft = blur(np.pad(green.astype(np.float32), 16, mode="edge"), 7)[16:-16, 16:-16]
            gone = green & (soft + (noise(H, W, 9, rng) - .5) * 1.1 < .74)
            from campaign.render import tileset
            sheet, index, _ = tileset(biome)
            ox, oy = index["textures"]["road"]
            img[gone] = sheet[oy + py[gone] % 128, ox + px[gone] % 128, :3]
        water = np.isin(gid, [rank["water"], rank["shallows"]])
        if water.any():
            inner = water.copy()
            for _ in range(6):
                inner &= shift(inner, 1, 0) & shift(inner, -1, 0) & shift(inner, 0, 1) & shift(inner, 0, -1)
            inner |= water & ((py < 6) | (py >= H - 6) | (px < 6) | (px >= W - 6)) & (shift(inner, 6, 0) | shift(inner, -6, 0) | shift(inner, 0, 6) | shift(inner, 0, -6))
            quay = water & ~inner
            from campaign.render import tileset
            sheet, index, _ = tileset(biome)
            ox, oy = index["textures"]["wall_top"]
            img[quay] = sheet[oy + py[quay] % 128, ox + px[quay] % 128, :3]
            ux, uy = flavour.sun()["unit"]
            dark = np.zeros_like(water)
            for k in range(1, 9):
                dark |= shift(quay, int(round(k * uy + 3)), int(round(k * ux)))
            dark &= inner
            img[dark] = (img[dark] * np.asarray((.62, .66, .78))).astype(np.uint8)
