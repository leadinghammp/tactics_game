"""
The movability layer: what each tile of a map does to a unit walking over it, and the pass that keeps maps readable.

Measured on 67 Fire Emblem maps (terrain decoded from FE-Repo .tmx + .mapchip_config): routes are drawn with
impassable terrain, and slow terrain is scattered in ones and twos. Outdoor medians: 59% walk, 8% slow, 3% very slow,
27% blocked, and no forest clump of 10 or more tiles. So a mass of trees is deep woods (blocked), single trees are
forest (slow), and trails are cut wherever something has to be reached.

    python -m campaign.movement_layer              report every map
    python -m campaign.movement_layer --apply      convert forest masses in the .map files, then report
    python -m campaign.movement_layer --images     also write graphics/movement_layers/<id>.png from the baked maps
"""
from __future__ import annotations

import heapq
import sys
from collections import deque
from pathlib import Path

from campaign import atlas, mapfile, terrain

WALK, SLOW, VERY_SLOW, BLOCKED = range(4)
NAMES = ("walk", "slow", "very slow", "blocked")
COLOURS = ((60, 220, 90), (245, 210, 40), (245, 130, 30), (230, 40, 50))

MASS = 6                 # a connected wood this big or bigger closes up
FRINGE_OPEN = 40         # percent of a wood's edge tiles that stay as single trees
MAX_DETOUR = 1.20        # no objective may get more than this much further away
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def classify(ch: str) -> int:
    c = terrain.cost(ch)
    return BLOCKED if c >= terrain.IMPASSABLE else min(c - 1, VERY_SLOW)


def layer(m: mapfile.MapData) -> list:
    return [[classify(c) for c in row] for row in m.terrain]


def _near(g, x, y):
    for dx, dy in N4:
        if 0 <= y + dy < len(g) and 0 <= x + dx < len(g[0]):
            yield x + dx, y + dy


def _costs(g, starts) -> dict:
    dist = {p: 0 for p in starts}
    q = [(0, p) for p in starts]
    heapq.heapify(q)
    while q:
        d, (x, y) = heapq.heappop(q)
        if d > dist[x, y]:
            continue
        for nx, ny in _near(g, x, y):
            c = terrain.cost(g[ny][nx])
            if c < terrain.IMPASSABLE and d + c < dist.get((nx, ny), 1 << 30):
                dist[nx, ny] = d + c
                heapq.heappush(q, (d + c, (nx, ny)))
    return dist


def _trail(g, closed: set, starts, goal) -> list:
    """Cheapest way from starts to goal when cutting through closed woods is allowed but dear."""
    dist, prev = {p: 0 for p in starts}, {}
    q = [(0, p) for p in starts]
    heapq.heapify(q)
    while q:
        d, p = heapq.heappop(q)
        if p == goal:
            out = [p]
            while out[-1] in prev:
                out.append(prev[out[-1]])
            return out
        if d > dist[p]:
            continue
        for n in _near(g, *p):
            c = 3 if n in closed else terrain.cost(g[n[1]][n[0]])
            if c < terrain.IMPASSABLE and d + c < dist.get(n, 1 << 30):
                dist[n], prev[n] = d + c, p
                heapq.heappush(q, (d + c, n))
    return []


def close_woods(m: mapfile.MapData) -> list:
    """New terrain rows for m: big woods closed, trails cut so that everything reachable before still is."""
    g = [list(r) for r in m.terrain]
    w, h = m.w, m.h
    deploy = m.cells("P")
    before = _costs(g, deploy)

    marked = {(x, y) for y in range(h) for x in range(w) if m.marks[y][x] != "."}
    keep = marked | {n for p in marked for n in _near(g, *p)}
    closed, seen = set(), set()
    for y in range(h):
        for x in range(w):
            if g[y][x] != "T" or (x, y) in seen:
                continue
            wood, todo = {(x, y)}, deque([(x, y)])
            while todo:
                for n in _near(g, *todo.popleft()):
                    if g[n[1]][n[0]] == "T" and n not in wood:
                        wood.add(n)
                        todo.append(n)
            seen |= wood
            if len(wood) < MASS:
                continue
            for p in wood - keep:
                edge = any(g[b][a] != "T" for a, b in _near(g, *p))
                if not edge or (p[0] * 7919 + p[1] * 104729) % 101 >= FRINGE_OPEN:
                    closed.add(p)
    for x, y in closed:
        g[y][x] = "W"

    def cut(goal):
        path = _trail(g, closed, deploy, goal)
        opened = [p for p in path if p in closed]
        for p in opened:                                  # two tiles wide, so it is a route and not a trap
            side = next((n for n in _near(g, *p) if n in closed and n not in path), None)
            for q in (p, side):
                if q is not None:
                    closed.discard(q)
                    g[q[1]][q[0]] = "."
        return bool(opened)

    landmarks = [(x, y) for y in range(h) for x in range(w) if g[y][x] in "HcF+GS"]
    for goal in sorted(marked) + landmarks:
        if goal in before and goal not in _costs(g, deploy):
            cut(goal)
    for mark in "XZBn":
        for goal in m.cells(mark):
            for _ in range(6):
                now = _costs(g, deploy).get(goal)
                if goal not in before or (now is not None and now <= before[goal] * MAX_DETOUR + 1) or not cut(goal):
                    break
    # a blocked tree on its own looks exactly like a walkable one, so deep woods are never thinner than 2 x 2
    def solid(x, y):
        return not (0 <= x < w and 0 <= y < h) or g[y][x] == "W"
    while True:
        thin = [(x, y) for y in range(h) for x in range(w) if g[y][x] == "W" and not any(
            solid(x + dx, y) and solid(x, y + dy) and solid(x + dx, y + dy) for dx in (-1, 1) for dy in (-1, 1))]
        if not thin:
            break
        for x, y in thin:
            g[y][x] = "T"
            closed.discard((x, y))
    # walkable trees and brush thin to open ground, so a patch becomes scattered tiles with gaps between them
    seen = set()
    for y in range(h):
        for x in range(w):
            kind = g[y][x]
            if kind not in "Tt" or (x, y) in seen:
                continue
            patch, todo = {(x, y)}, deque([(x, y)])
            while todo:
                for n in _near(g, *todo.popleft()):
                    if g[n[1]][n[0]] == kind and n not in patch:
                        patch.add(n)
                        todo.append(n)
            seen |= patch
            if len(patch) < 4:
                continue
            for a, b in patch:
                if (a, b) not in keep and ((a + b) % 2 or (a * 7919 + b * 104729) % 101 < 25):
                    g[b][a] = "."
    # open ground that ended up sealed inside a wood is part of the wood
    after = _costs(g, deploy)
    for y in range(h):
        for x in range(w):
            if (x, y) in before and (x, y) not in after and (x, y) not in marked and g[y][x] in "T.t,":
                g[y][x] = "W"
    return ["".join(r) for r in g]


def apply(map_id: str) -> int:
    path = mapfile.MAP_DIR / f"{map_id}.map"
    text = path.read_text(encoding="utf-8")
    m = mapfile.parse(text, path.name)
    rows = close_woods(m)
    if rows == m.terrain:
        return 0
    head, _, rest = text.partition("terrain:\n")
    _, _, marks = rest.partition("marks:\n")
    path.write_text(head + "terrain:\n" + "\n".join(rows) + "\nmarks:\n" + marks, encoding="utf-8")
    return sum(a != b for r, s in zip(rows, m.terrain) for a, b in zip(r, s))


def image(m: mapfile.MapData) -> None:
    from PIL import Image
    gfx = Path(__file__).resolve().parents[1] / "graphics"
    base = Image.open(gfx / "map_renders" / f"{m.id}.png").convert("RGB")
    tint = Image.new("RGB", (m.w, m.h))
    tint.putdata([COLOURS[c] for row in layer(m) for c in row])
    out = Image.blend(base, tint.resize(base.size, Image.NEAREST), 0.5)
    (gfx / "movement_layers").mkdir(exist_ok=True)
    out.save(gfx / "movement_layers" / f"{m.id}.png")


def main(argv) -> int:
    changed = 0
    totals = [0] * 4
    for mid in atlas.LAYOUTS:
        if not mapfile.exists(mid):
            continue
        if "--apply" in argv:
            changed += apply(mid)
        m = mapfile.load(mid)
        flat = [c for row in layer(m) for c in row]
        share = [flat.count(k) / len(flat) for k in range(4)]
        for k in range(4):
            totals[k] += share[k]
        print(f"{mid:22s} " + "  ".join(f"{n} {s:4.0%}" for n, s in zip(NAMES, share)))
        if "--images" in argv:
            image(m)
    n = len(atlas.LAYOUTS)
    print("mean".ljust(22), "  ".join(f"{a} {t / n:4.0%}" for a, t in zip(NAMES, totals)))
    if "--apply" in argv:
        print(f"{changed} tiles changed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
