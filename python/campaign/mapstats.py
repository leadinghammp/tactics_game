"""
Size and flow statistics for the campaign maps, measured the same way on any grid of movement costs.

    python -m campaign.mapstats                  campaign maps
    python -m campaign.mapstats <maps dir>       another folder of .map files (e.g. a backup)

    walkable    tiles a unit on foot can stand on
    fit         enemies that fit with a free tile between each of them
    flow        impassable tiles in the 3 x 3 around each step of the route (0 = open field, 6 = a corridor)
    crossing    turns for one unit to walk from one corner of the map to the opposite one
    to goal     turns for one unit to walk from its deploy tile to the objective
"""
from __future__ import annotations

import heapq
import sys
from pathlib import Path
from statistics import mean, median

from campaign import atlas, classes, mapfile, terrain

BLOCK = terrain.IMPASSABLE
MOVES = [c.move for c in classes.PLAYER.values()]


def _search(cost, starts):
    dist = {p: 0 for p in starts}
    prev = {}
    q = [(0, p) for p in starts]
    heapq.heapify(q)
    h, w = len(cost), len(cost[0])
    while q:
        d, (x, y) = heapq.heappop(q)
        if d > dist[x, y]:
            continue
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= n[0] < w and 0 <= n[1] < h:
                c = cost[n[1]][n[0]]
                if c < BLOCK and d + c < dist.get(n, 1 << 30):
                    dist[n], prev[n] = d + c, (x, y)
                    heapq.heappush(q, (d + c, n))
    return dist, prev


def _path(prev, end):
    out = [end]
    while out[-1] in prev:
        out.append(prev[out[-1]])
    return out[::-1]


def _turns(cost, path):
    """Turns to walk the path, averaged over the movement of the player classes. A tile is never split across turns."""
    total = 0
    for move in MOVES:
        turns, left = 1, move
        for x, y in path[1:]:
            c = min(cost[y][x], move)
            if c > left:
                turns, left = turns + 1, move
            left -= c
        total += turns
    return total / len(MOVES)


def _flow(cost, path):
    h, w = len(cost), len(cost[0])
    return mean(sum(cost[y + dy][x + dx] >= BLOCK for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if 0 <= x + dx < w and 0 <= y + dy < h) for x, y in path)


def _fit(cost):
    taken, n = set(), 0
    for y, row in enumerate(cost):
        for x, c in enumerate(row):
            if c < BLOCK and (x, y) not in taken:
                n += 1
                taken |= {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    return n


def grid_stats(cost) -> dict:
    h, w = len(cost), len(cost[0])
    open_ = {(x, y) for y in range(h) for x in range(w) if cost[y][x] < BLOCK}
    main, left = set(), set(open_)
    while left:
        comp = set(_search(cost, [next(iter(left))])[0])
        left -= comp
        if len(comp) > len(main):
            main = comp
    turns, flows = [], []
    for a, b in (((0, 0), (w - 1, h - 1)), ((w - 1, 0), (0, h - 1))):
        s = min(main, key=lambda p: (abs(p[0] - a[0]) + abs(p[1] - a[1]), p))
        e = min(main, key=lambda p: (abs(p[0] - b[0]) + abs(p[1] - b[1]), p))
        path = _path(_search(cost, [s])[1], e)
        turns.append(_turns(cost, path))
        flows.append(_flow(cost, path))
    return dict(width=w, height=h, tiles=w * h, walkable=len(open_), walk_pct=100 * len(open_) / (w * h),
                fit=_fit(cost), flow=mean(flows), crossing=mean(turns))


def cost_grid(m: mapfile.MapData):
    return [[terrain.cost(c) for c in row] for row in m.terrain]


def map_stats(m: mapfile.MapData) -> dict:
    cost = cost_grid(m)
    out = grid_stats(cost)
    deploy = m.cells("P")
    dist, prev = _search(cost, deploy)
    goals = [g for mark in "XBZ" for g in m.cells(mark) if g in dist]
    if goals:
        end = min(goals, key=lambda g: dist[g])
    else:                                    # rout: the far end of the enemy line
        end = max(((x, y) for x, y, _ in m.enemy_slots() if (x, y) in dist), key=lambda g: dist[g])
    path = _path(prev, end)
    out.update(to_goal=_turns(cost, path), goal_flow=_flow(cost, path), enemies=len(m.enemy_slots()))
    return out


def summary(rows: list) -> dict:
    return {k: (mean(r[k] for r in rows), median(r[k] for r in rows)) for k in rows[0]}


def load_all(folder: Path) -> dict:
    return {i: mapfile.parse((folder / f"{i}.map").read_text(encoding="utf-8"), i) for i in atlas.LAYOUTS}


def main(argv):
    folder = Path(argv[0]) if argv else mapfile.MAP_DIR
    for k, (avg, med) in summary([map_stats(m) for m in load_all(folder).values()]).items():
        print(f"{k:10s} average {avg:7.1f}   median {med:7.1f}")


if __name__ == "__main__":
    main(sys.argv[1:])
