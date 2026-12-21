"""
Sample battle maps built from real landforms. A heightfield is cut into four levels; every step up becomes a cliff;
the route is carved through the cliffs as ramps; higher ground is baked lighter.

    python -m campaign.geography      -> graphics/geography_samples/<name>.png, <name>.map, all.png

Samples only. The two that were picked, Stirling and Masada, are authored as chapters in campaign/maps/a2_weir.* and a3_landgrant.*.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from campaign import mapfile, mapstats, render

W, H, T = 30, 26, 32
OUT = render.GFX / "geography_samples"


def steps(d, edges):
    """Level for a distance d from a high point: inside edges[0] is highest."""
    return len(edges) - int(np.searchsorted(edges, d))


def glencoe(u, v):
    d = abs((u + v - 1) / math.sqrt(2) + .055 * math.sin((u - v) * 7))
    return min(3, int(np.searchsorted((.17, .28, .39), d)))


def stirling(u, v):
    return steps(math.hypot((u - .70) * 1.05, v - .25) + .025 * math.sin(u * 19 + v * 11), (.11, .21, .32))


def masada(u, v):
    return steps(math.hypot((u - .41) * 1.25, v - .48) + .022 * math.sin(v * 23 + u * 7), (.23, .32, .42))


def cheddar(u, v):
    d = abs(v - (.60 + .14 * math.sin(u * 6.6)))
    return min(2 if v < .6 else 3, int(np.searchsorted((.085, .17, .27), d)))


def river_stirling(u, v):
    return abs(v - (.70 + .11 * math.sin(u * 8.5))) < .042


def stream_glencoe(u, v):
    return abs((u + v - 1) / math.sqrt(2) + .055 * math.sin((u - v) * 7) - .075) < .022


def stream_cheddar(u, v):
    return abs(v - (.60 + .14 * math.sin(u * 6.6)) - .05) < .022


SAMPLES = [
    dict(id="glencoe", title="Glencoe  -  glacial valley, route SW to NE", biome="heights", height=glencoe,
         water=(stream_glencoe, "="), peaks=3,
         route=[(.03, .95), (.20, .80), (.30, .60), (.46, .50), (.52, .34), (.72, .27), (.93, .06)]),
    dict(id="stirling", title="Stirling Bridge  -  one crossing, then S to N up the crag", biome="riverlands", height=stirling,
         water=(river_stirling, "~"), peaks=None,
         route=[(.30, .97), (.30, .80), (.32, .58), (.40, .46), (.44, .28), (.53, .12), (.68, .08), (.70, .24)]),
    dict(id="masada", title="Masada  -  switchbacks up from the E to the summit", biome="crimson", height=masada,
         water=None, peaks=None,
         route=[(.97, .86), (.84, .80), (.82, .60), (.72, .70), (.68, .48), (.60, .60), (.55, .42), (.41, .48)]),
    dict(id="cheddar", title="Cheddar Gorge  -  W to E along the floor, then out to the N rim", biome="frontier", height=cheddar,
         water=(stream_cheddar, "="), peaks=None,
         route=[(.02, .60), (.18, .69), (.34, .71), (.48, .56), (.62, .47), (.72, .42), (.76, .25), (.91, .12)]),
]


def noise(x, y, s):
    h = (x * 374761393 + y * 668265263 + s * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 0xFFFF


def make(spec, seed):
    lv = np.asarray([[spec["height"]((x + .5) / W, (y + .5) / H) for x in range(W)] for y in range(H)])
    g = [["." for _ in range(W)] for _ in range(H)]
    for y in range(H):
        for x in range(W):
            higher = any(0 <= x + dx < W and 0 <= y + dy < H and lv[y + dy, x + dx] > lv[y, x]
                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if higher:
                g[y][x] = "C"
            elif spec["peaks"] is not None and lv[y, x] >= spec["peaks"]:
                g[y][x] = "M"
            elif noise(x // 2, y // 2, seed) < .13:
                g[y][x] = "W"
            elif noise(x, y, seed + 1) < .07:
                g[y][x] = "T"
            elif noise(x, y, seed + 2) < .05:
                g[y][x] = "t"
            elif noise(x, y, seed + 3) < .035:
                g[y][x] = "x"
            if spec["water"] and g[y][x] not in "CM" and spec["water"][0]((x + .5) / W, (y + .5) / H):
                g[y][x] = spec["water"][1]
    route = []
    pts = [(min(W - 1, int(u * W)), min(H - 1, int(v * H))) for u, v in spec["route"]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        x, y = x0, y0
        while True:
            route.append((x, y))
            if (x, y) == (x1, y1):
                break
            if abs(x1 - x) * (abs(y1 - y0) + 1) >= abs(y1 - y) * (abs(x1 - x0) + 1):
                x += 1 if x1 > x else -1
            else:
                y += 1 if y1 > y else -1
    for x, y in route:
        for a, b in ((x, y), (min(W - 1, x + 1), y), (x, min(H - 1, y + 1))):
            g[b][a] = "b" if g[b][a] in "~b" else ":"
    marks = [["." for _ in range(W)] for _ in range(H)]
    ex, ey = route[-1]
    marks[ey][ex] = "X"
    m = mapfile.MapData(spec["id"], W, H, ["".join(r) for r in g], [])
    cost = mapstats.cost_grid(m)
    reach = mapstats._search(cost, [route[0]])[0]
    sx, sy = route[0]
    start = sorted((p for p in reach if p != (ex, ey)), key=lambda p: (abs(p[0] - sx) + abs(p[1] - sy), p))[:9]
    for x, y in start:
        marks[y][x] = "P"
    placed = []
    for x, y in route[int(len(route) * .38)::3]:
        cand = sorted((p for p in reach if 1 <= abs(p[0] - x) + abs(p[1] - y) <= 4 and marks[p[1]][p[0]] == "."
                       and all(abs(p[0] - a) + abs(p[1] - b) > 2 for a, b in placed)),
                      key=lambda p: noise(p[0], p[1], seed + 7))
        if cand and len(placed) < 16:
            a, b = cand[0]
            placed.append((a, b))
            marks[b][a] = "mrmmgk"[len(placed) % 6]
    m.marks = ["".join(r) for r in marks]
    return m, lv, route


def bake(spec, m, lv):
    img = render.bake(m, spec["biome"]).astype(np.float32)
    up = np.kron(lv, np.ones((T, T)))
    k = T // 2                                   # soften the steps in the light by half a tile
    pad = np.pad(up, k, mode="edge")
    c = pad.cumsum(0).cumsum(1)
    c = np.pad(c, ((1, 0), (1, 0)))
    n = 2 * k
    soft = (c[n:n + H * T, n:n + W * T] - c[:H * T, n:n + W * T] - c[n:n + H * T, :W * T] + c[:H * T, :W * T]) / (n * n)
    light = .76 + .15 * soft
    gy, gx = np.gradient(soft)
    light += np.clip((gx + gy) * 2.2, -.16, .16)          # lit from the upper left
    return Image.fromarray(np.clip(img * light[..., None], 0, 255).astype(np.uint8))


def main():
    OUT.mkdir(exist_ok=True)
    tiles = []
    for i, spec in enumerate(SAMPLES):
        m, lv, route = make(spec, 31 + i)
        (OUT / f"{spec['id']}.map").write_text(mapfile.dump(m), encoding="utf-8")
        im = bake(spec, m, lv)
        im.save(OUT / f"{spec['id']}.png")
        s = mapstats.map_stats(m)
        print(f"{spec['id']:9s} {W}x{H}  walkable {s['walkable']}  flow {s['goal_flow']:.1f}  turns to objective {s['to_goal']:.1f}  enemies {s['enemies']}")
        view = im.copy()
        d = ImageDraw.Draw(view, "RGBA")
        line = [(x * T + T // 2, y * T + T // 2) for x, y in route]
        d.line(line, fill=(255, 240, 200, 120), width=7, joint="curve")
        for (x, y), col in ((route[0], (70, 140, 255, 230)), (route[-1], (255, 205, 40, 240))):
            d.ellipse([x * T - 14, y * T - 14, x * T + 46, y * T + 46], outline=col, width=9)
        view = view.resize((W * 16, H * 16), Image.LANCZOS)
        hm = Image.fromarray((np.asarray([50, 110, 175, 240], np.uint8)[lv])).resize((W * 5, H * 5), Image.NEAREST)
        tile = Image.new("RGB", (W * 16 + W * 5 + 12, H * 16 + 26), (245, 242, 238))
        tile.paste(view, (0, 26))
        tile.paste(hm.convert("RGB"), (W * 16 + 12, 26))
        t = ImageDraw.Draw(tile)
        t.text((6, 7), spec["title"], fill=(34, 28, 51))
        t.text((W * 16 + 12, H * 5 + 34), "height\n(light = high)", fill=(34, 28, 51))
        tiles.append(tile)
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * 2 + 14, h * 2 + 14), (245, 242, 238))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 2) * (w + 14), (i // 2) * (h + 14)))
    sheet.save(OUT / "all.png")


if __name__ == "__main__":
    main()
