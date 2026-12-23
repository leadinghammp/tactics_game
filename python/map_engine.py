"""
Map engine: terrain definitions, pathfinding (BFS), map loading, objectives,
and line-of-sight calculations.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Callable
from collections import deque


@dataclass
class TerrainDef:
    """Terrain type definition with movement and combat properties"""
    name: str
    tile_id: int
    passable_foot: bool = True
    passable_mount: bool = True
    move_cost_foot: int = 1
    move_cost_mount: int = 1
    def_bonus: int = 0
    avo_bonus: int = 0
    heal_pct: int = 0              # % HP healed per turn (forts, villages)
    is_capture: bool = False       # Can unit capture this tile?
    blocks_los: bool = False       # Blocks line-of-sight?
    is_chest: bool = False
    is_door: bool = False


@dataclass
class Objective:
    """Chapter objective"""
    kind: str                      # "seize", "survive", "rout", "defend", "escort"
    target: object | None = None   # Unit or position
    label: str = ""
    
    def is_complete(self, player_units: list, enemy_units: list) -> bool:
        """Check if objective is met"""
        if self.kind == "rout":
            # FIXED — was `len(enemy_units) == 0`, but nothing anywhere
            # removes dead units from the list (they stay with
            # is_alive=False after combat), so this could never actually
            # become true once enemies started dying rather than the list
            # shrinking. Checks living units instead.
            return all(not u.is_alive for u in enemy_units)
        elif self.kind == "seize":
            # FIXED — didn't check is_alive, so a dead unit's corpse
            # sitting on the target tile would incorrectly count.
            return any(u.is_alive and u.x == self.target[0] and u.y == self.target[1]
                       for u in player_units)
        elif self.kind == "survive":
            return True  # Time-based, handled by turn counter
        elif self.kind in ("defend", "escort"):
            # FIXED (partial) — both fell through to `return False`
            # unconditionally, meaning any chapter using them (Chapter 3's
            # PROTECT -> "defend") could never be won at all, regardless
            # of what the player did. The real conditions ("defend" needs
            # an NPC that stays alive, "escort" needs units reaching an
            # escape zone) can't be checked for real: no NPC-spawning
            # system exists anywhere in this codebase (maps.py's
            # MapObjective.npc_id="refugee_convoy" for Chapter 3 has no
            # corresponding spawn code), and no escape-zone arrival check
            # exists either. Falls back to the same "defeat all enemies"
            # condition "rout" uses — an approximately-right, always-
            # completable battle beats a technically-more-correct one
            # that can never end. Building the real NPC/escort systems is
            # a genuine separate feature, not attempted here.
            return all(not u.is_alive for u in enemy_units)
        return False


@dataclass
class ChapterMap:
    """Complete map definition for a chapter"""
    width: int
    height: int
    grid: list[list[str]]          # Terrain keys, e.g. "grass", "forest", "wall"
    name: str
    bgm: str = ""
    chests: dict[tuple, dict] = field(default_factory=dict)
    objectives: list[Objective] = field(default_factory=list)
    capture_tiles: list[tuple] = field(default_factory=list)
    starting_positions: dict[str, tuple] = field(default_factory=dict)  # unit_uid -> (x, y)
    enemy_positions: list[dict] = field(default_factory=list)           # {"unit": Unit, "x": x, "y": y}

    def ter(self, x: int, y: int) -> Optional[TerrainDef]:
        """Get terrain definition at position"""
        if not self.in_bounds(x, y):
            return None
        terrain_key = self.grid[y][x]
        return TERRAIN.get(terrain_key)

    def in_bounds(self, x: int, y: int) -> bool:
        """Check if position is within map bounds"""
        return 0 <= x < self.width and 0 <= y < self.height

    def get_movement_cost(self, x: int, y: int, is_mounted: bool = False) -> int:
        """Get movement cost for a tile"""
        ter = self.ter(x, y)
        if not ter:
            return 999  # Impassable
        
        cost = ter.move_cost_mount if is_mounted else ter.move_cost_foot
        passable = ter.passable_mount if is_mounted else ter.passable_foot
        
        return cost if passable else 999

    def _search(self, unit, all_units: list):
        """
        Dijkstra over movement points for `unit`.

        Rules:
          * the unit has `movement.unit_movement(unit)` points to spend per turn;
          * terrain costs come from get_movement_cost() (impassable = never);
          * a unit may walk THROUGH tiles held by its own team, but never
            through an opponent;
          * a unit may not END on a tile any other living unit holds.

        Returns (best_cost, previous) where best_cost maps every tile the unit
        can pass through to its cost, and previous rebuilds the path.
        """
        import heapq
        from movement import unit_movement

        start = (unit.x, unit.y)
        max_move = unit_movement(unit)
        blocked = {(u.x, u.y) for u in all_units
                   if u.uid != unit.uid and u.is_alive and u.team != unit.team}
        easy = getattr(unit, "easy_tiles", None)          # promoted classes' skills (campaign.skill_rules):
        if getattr(unit, "passes", False):                # rough ground for 1, walking through enemies
            from campaign import skill_rules
            foes = skill_rules.foe_teams(unit)
            blocked = {(u.x, u.y) for u in all_units
                       if u.uid != unit.uid and u.is_alive and u.team != unit.team and u.team not in foes}
        best = {start: 0}
        prev: dict = {}
        heap = [(0, start)]
        while heap:
            cost, cur = heapq.heappop(heap)
            if cost > best.get(cur, 1e9):
                continue
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (cur[0] + dx, cur[1] + dy)
                if not self.in_bounds(*nxt) or nxt in blocked:
                    continue
                step = self.get_movement_cost(nxt[0], nxt[1], is_mounted=bool(getattr(unit, "mounted", False)))
                if step >= 999:
                    continue
                if easy and nxt in easy:
                    step = 1
                nc = cost + step
                if nc <= max_move and nc < best.get(nxt, 1e9):
                    best[nxt] = nc
                    prev[nxt] = cur
                    heapq.heappush(heap, (nc, nxt))
        return best, prev

    def reachable(self, unit, all_units: list) -> set[tuple]:
        """
        Tiles `unit` can stop on this turn (see _search for the rules). Its
        own tile is always included.
        """
        if not unit.is_alive:
            return set()
        best, _ = self._search(unit, all_units)
        occupied = {(u.x, u.y) for u in all_units if u.uid != unit.uid and u.is_alive}
        tiles = {t for t in best if t not in occupied}
        tiles.add((unit.x, unit.y))
        return tiles

    def find_path(self, unit, dest: tuple, all_units: list) -> list[tuple]:
        """
        Cheapest path for `unit` to `dest`, excluding the start and including
        `dest`; [] if dest is the start or unreachable. Same rules as
        reachable(), so the unit may pass through friends on the way.
        """
        start, dest = (unit.x, unit.y), tuple(dest)
        if start == dest:
            return []
        best, prev = self._search(unit, all_units)
        if dest not in prev:
            return []
        out, cur = [], dest
        while cur != start:
            out.append(cur)
            cur = prev[cur]
        return out[::-1]

    def attack_range_from(self, tiles: set[tuple], rng_min: int, 
                         rng_max: int, exclude: set[tuple] | None = None) -> set[tuple]:
        """
        Get all tiles attackable from a set of movement tiles.
        
        Args:
            tiles: Set of reachable movement tiles
            rng_min: Minimum attack range
            rng_max: Maximum attack range
            exclude: Tiles to exclude (e.g., walls)
        
        Returns:
            Set of (x, y) tuples in attack range
        """
        if exclude is None:
            exclude = set()
        
        attack_range = set()
        
        for tx, ty in tiles:
            for x in range(tx - rng_max, tx + rng_max + 1):
                for y in range(ty - rng_max, ty + rng_max + 1):
                    if not self.in_bounds(x, y):
                        continue
                    if (x, y) in exclude:
                        continue
                    
                    # Chebyshev distance (max of dx, dy)
                    dist = max(abs(x - tx), abs(y - ty))
                    if rng_min <= dist <= rng_max:
                        attack_range.add((x, y))
        
        return attack_range

    def line_of_sight(self, x1: int, y1: int, x2: int, y2: int) -> bool:
        """
        Check if there's line-of-sight between two points.
        Bresenham line algorithm.
        """
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        sx = 1 if x2 > x1 else -1
        sy = 1 if y2 > y1 else -1
        err = dx - dy
        
        x, y = x1, y1
        
        while True:
            ter = self.ter(x, y)
            if ter and ter.blocks_los and (x, y) != (x1, y1):
                return False
            
            if x == x2 and y == y2:
                return True
            
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def check_objectives(self, player_units: list, enemy_units: list) -> bool:
        """
        Check if all objectives are met.
        
        Returns:
            True if victory condition met
        """
        return all(obj.is_complete(player_units, enemy_units) for obj in self.objectives)


# ─── Terrain Registry ───

TERRAIN: dict[str, TerrainDef] = {
    "grass": TerrainDef(
        name="Grass",
        tile_id=0,
        def_bonus=0,
        avo_bonus=0,
    ),
    "forest": TerrainDef(
        name="Forest",
        tile_id=1,
        move_cost_foot=2,
        move_cost_mount=3,
        def_bonus=2,
        avo_bonus=2,
    ),
    "mountain": TerrainDef(
        name="Mountain",
        tile_id=2,
        passable_foot=False,
        passable_mount=False,
    ),
    "water": TerrainDef(
        name="Water",
        tile_id=3,
        passable_foot=False,
        passable_mount=False,
    ),
    "village": TerrainDef(
        name="Village",
        tile_id=4,
        def_bonus=0,
        avo_bonus=1,
        heal_pct=10,
    ),
    "fort": TerrainDef(
        name="Fort",
        tile_id=5,
        def_bonus=3,
        avo_bonus=1,
        heal_pct=10,
        is_capture=True,
    ),
    "wall": TerrainDef(
        name="Wall",
        tile_id=6,
        passable_foot=False,
        passable_mount=False,
        blocks_los=True,
    ),
    "door": TerrainDef(
        name="Door",
        tile_id=7,
        passable_foot=True,
        passable_mount=True,
        is_door=True,
    ),
    "stairs": TerrainDef(
        name="Stairs",
        tile_id=8,
        passable_foot=True,
        passable_mount=False,
    ),
    "road": TerrainDef(
        name="Road",
        tile_id=9,
        move_cost_foot=1,
        move_cost_mount=1,
    ),
}

TILE_COLORS: dict[str, tuple] = {
    "grass": (100, 180, 60),
    "forest": (60, 120, 40),
    "mountain": (140, 140, 140),
    "water": (60, 120, 200),
    "village": (200, 160, 100),
    "fort": (180, 100, 100),
    "wall": (100, 100, 100),
    "door": (150, 100, 50),
    "stairs": (180, 180, 100),
    "road": (200, 180, 140),
}


# ─── Map Building ───

def build_chapter(chapter_id: int) -> Optional[ChapterMap]:
    """
    Load chapter map definition.

    FIXED — this was a stub that only ever implemented Chapter 1, with a
    literal `# TODO: Load from JSON/database` comment, while maps.py
    independently held real, populated data for Chapters 1-3 (now 1-5)
    that this function never touched. Two different `ChapterMap` classes
    existed under the same name for unrelated purposes: this one is the
    gameplay-ready object with real pathfinding/LOS methods (reachable(),
    line_of_sight(), etc.); maps.py's is pure level-design data (terrain
    grid, enemy placements, objectives, dialogue) with no methods at all.
    This function is now the adapter between them — maps.py is the single
    source of truth for map DATA, this class remains the single source of
    truth for map LOGIC.

    IMPORTANT: maps.py's terrain legend (grass=0, forest=1, water=2,
    mountain=3, village=4, fort=5 — see its own comment) does NOT match
    this module's TERRAIN dict's tile_id numbering (grass=0, forest=1,
    MOUNTAIN=2, WATER=3, village=4, fort=5) — water and mountain are
    swapped between the two. The _MAPS_PY_TERRAIN_LEGEND below maps by
    name, not by reusing either numbering directly, specifically to avoid
    silently swapping water and mountain tiles on conversion.

    Returns:
        ChapterMap if found, None otherwise
    """
    import maps as maps_module

    map_data = maps_module.get_map(chapter_id)
    if map_data is None:
        return None

    terrain_grid = [
        [_MAPS_PY_TERRAIN_LEGEND.get(code, "grass") for code in row]
        for row in map_data.terrain
    ]

    objective_kind_map = {
        maps_module.ObjectiveType.DEFEAT_ALL: "rout",
        maps_module.ObjectiveType.SEIZE: "seize",
        maps_module.ObjectiveType.PROTECT: "defend",
        maps_module.ObjectiveType.SURVIVE: "survive",
        maps_module.ObjectiveType.ESCAPE: "escort",
    }
    obj = map_data.objective
    objectives = [Objective(
        kind=objective_kind_map.get(obj.objective_type, "rout"),
        target=obj.primary_target,
        label=obj.objective_type.value,
    )]

    return ChapterMap(
        width=map_data.width,
        height=map_data.height,
        grid=terrain_grid,
        name=map_data.name,
        bgm=map_data.music_track,
        objectives=objectives,
        starting_positions={"player": map_data.player_spawn},
    )


# Name-based terrain-code translation for maps.py's int-coded grids — see
# the docstring above for why this can't just reuse TERRAIN's tile_id
# values directly (water/mountain are numbered differently in each file).
_MAPS_PY_TERRAIN_LEGEND = {
    0: "grass",
    1: "forest",
    2: "water",
    3: "mountain",
    4: "village",
    5: "fort",
}


def _unused_original_stub(chapter_id: int) -> Optional[ChapterMap]:
    """
    RETIRED — this was the original build_chapter() body, kept only as a
    reference for the hand-authored Chapter 1 layout it contained (now
    superseded by maps.CHAPTER_1_MAP, which has the same footprint plus
    enemies/objectives/dialogue this version never had). Not called from
    anywhere; safe to delete once confirmed unneeded.
    """
    
    if chapter_id == 1:
        grid = [
            ["grass", "grass", "forest", "forest", "forest"],
            ["grass", "grass", "forest", "wall", "wall"],
            ["grass", "village", "grass", "grass", "grass"],
            ["grass", "grass", "grass", "fort", "grass"],
            ["grass", "grass", "grass", "grass", "grass"],
        ]
        
        return ChapterMap(
            width=5,
            height=5,
            grid=grid,
            name="The Start",
            bgm="theme_chapter1",
            objectives=[
                Objective(
                    kind="rout",
                    label="Defeat all enemies",
                ),
            ],
            starting_positions={
                "0": (0, 0),  # Player units (UID -> position)
                "1": (1, 0),
            },
            enemy_positions=[
                # {"unit": enemy_unit, "x": 4, "y": 0},
            ],
        )
    
    return None
