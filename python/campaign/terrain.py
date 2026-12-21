"""
Terrain for the campaign maps: one character per tile in the .map files.

Each entry registers a map_engine.TerrainDef under its key, so pathfinding,
combat bonuses and the info panel work unchanged. Avoid bonuses are in the
same percentage points as Unit.avoid(); defence bonuses are flat damage
reduction.

The 10 keys the old maps used keep their names; their numbers are rebalanced
here to the percentage scale (forest was +2 avoid, which did nothing).
"""
from __future__ import annotations

from dataclasses import dataclass

import map_engine
from map_engine import TerrainDef

IMPASSABLE = 999


@dataclass(frozen=True)
class T:
    char: str
    key: str
    name: str
    foot: int = 1
    mount: int = 1               # IMPASSABLE = mounted units cannot enter
    defence: int = 0
    avoid: int = 0
    heal: int = 0
    blocks_los: bool = False
    capture: bool = False


TABLE = [
    T(".", "grass", "Plain"),
    T(",", "field", "Field", avoid=5),
    T("T", "forest", "Forest", 2, 3, 1, 20),
    T("t", "brush", "Brush", 2, 2, 0, 10),
    T("h", "hill", "Hill", 2, 3, 1, 15),
    T("M", "mountain", "Crag", IMPASSABLE, IMPASSABLE, blocks_los=True),
    T("C", "cliff", "Cliff", IMPASSABLE, IMPASSABLE),
    T("~", "water", "Deep water", IMPASSABLE, IMPASSABLE),
    T("=", "shallows", "Shallows", 2, 3, 0, -10),
    T("b", "bridge", "Bridge"),
    T(":", "road", "Road"),
    T("s", "sand", "Shingle", 2, 2),
    T("%", "bog", "Bog", 3, IMPASSABLE, 0, -5),
    T("r", "reeds", "Reeds", 2, 3, 0, 15),
    T("*", "snow", "Snow", 2, 3),
    T("#", "wall", "Wall", IMPASSABLE, IMPASSABLE, blocks_los=True),
    T("+", "door", "Door", 1, 1, 1, 10),
    T("G", "gate", "Gate", 1, 1, 2, 15),
    T("F", "fort", "Fort", 1, 1, 3, 20, heal=10, capture=True),
    T("H", "village", "House", 1, 1, 1, 10, heal=10),
    T("_", "floor", "Floor"),
    T("I", "pillar", "Pillar", IMPASSABLE, IMPASSABLE, blocks_los=True),
    T("S", "stairs", "Stairs", 1, IMPASSABLE),
    T("x", "rubble", "Rubble", 2, 3, 1, 10),
    T("c", "chest", "Chest"),
    T("o", "obstacle", "Obstacle", IMPASSABLE, IMPASSABLE),
    T("W", "deepwood", "Deep woods", IMPASSABLE, IMPASSABLE, blocks_los=True),
]
BY_CHAR = {t.char: t for t in TABLE}
BY_KEY = {t.key: t for t in TABLE}


def register() -> None:
    """Install every campaign terrain into map_engine.TERRAIN (idempotent)."""
    for i, t in enumerate(TABLE):
        map_engine.TERRAIN[t.key] = TerrainDef(
            name=t.name, tile_id=100 + i,
            passable_foot=t.foot < IMPASSABLE, passable_mount=t.mount < IMPASSABLE,
            move_cost_foot=min(t.foot, IMPASSABLE), move_cost_mount=min(t.mount, IMPASSABLE),
            def_bonus=t.defence, avo_bonus=t.avoid, heal_pct=t.heal,
            is_capture=t.capture, blocks_los=t.blocks_los,
            is_chest=t.key == "chest", is_door=t.key in ("door", "gate"),
        )


def passable(char: str, mounted: bool = False) -> bool:
    t = BY_CHAR[char]
    return (t.mount if mounted else t.foot) < IMPASSABLE


def cost(char: str, mounted: bool = False) -> int:
    t = BY_CHAR[char]
    return t.mount if mounted else t.foot


register()
