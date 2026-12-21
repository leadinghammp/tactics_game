"""
maps.py - Map definitions and terrain data

Contains all chapter map layouts, enemy placements, objectives, and
terrain configurations for tactical gameplay.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class ObjectiveType(Enum):
    """Types of objectives"""
    DEFEAT_ALL = "defeat_all"          # Kill all enemies
    SEIZE = "seize"                    # Reach a tile
    PROTECT = "protect"                # Keep NPC alive
    ESCAPE = "escape"                  # Reach exit
    SURVIVE = "survive"                # Last X turns


@dataclass
class EnemyUnit:
    """Enemy unit placement"""
    enemy_id: str
    unit_class: str
    position: tuple[int, int]      # (x, y)
    level: int
    equipment: dict = field(default_factory=dict)
    ai_behavior: str = "standard"   # How AI makes decisions


@dataclass
class MapObjective:
    """Map victory/defeat conditions"""
    objective_type: ObjectiveType
    primary_target: Optional[tuple[int, int]] = None  # For seize
    npc_id: Optional[str] = None                      # For protect
    turns_limit: Optional[int] = None                 # For survive
    escape_zone: Optional[tuple[int, int]] = None     # For escape


@dataclass
class ChapterMap:
    """Complete map definition"""
    chapter_id: int
    name: str
    description: str
    width: int
    height: int

    # Unit placements
    player_spawn: tuple[int, int]       # Where player units start
    # FIXED — was declared after `terrain` (which has a default), which is
    # a real TypeError in Python dataclasses: non-default fields can't
    # follow default fields. Moved up; behavior otherwise unchanged.

    # Terrain grid (strings like "grass", "forest", "water", etc)
    terrain: list[list[str]] = field(default_factory=list)

    enemies: list[EnemyUnit] = field(default_factory=list)

    # Objectives and conditions
    objective: MapObjective = field(default_factory=lambda: MapObjective(ObjectiveType.DEFEAT_ALL))
    reinforcement_waves: list[dict] = field(default_factory=list)  # Enemies that arrive later

    # Story/flavor
    background_image: str = ""
    music_track: str = ""
    pre_battle_dialogue: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 1: THE AWAKENING - Tutorial map
# ═══════════════════════════════════════════════════════════════════════════

CHAPTER_1_MAP = ChapterMap(
    chapter_id=1,
    name="The Awakening",
    description="The war has begun. Defend the village from enemy soldiers.",
    width=10,
    height=8,
    
    # Terrain: grass=0, forest=1, water=2, mountain=3, village=4, fort=5
    terrain=[
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 1, 1, 0, 0, 0, 3, 3, 0, 0],
        [0, 1, 0, 0, 4, 4, 3, 0, 0, 0],
        [0, 0, 0, 0, 4, 4, 0, 0, 0, 2],
        [0, 0, 0, 5, 0, 0, 0, 0, 0, 2],
        [0, 0, 0, 0, 0, 0, 0, 1, 1, 0],
        [0, 0, 0, 0, 0, 0, 0, 1, 1, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ],
    
    player_spawn=(4, 7),  # Bottom center
    
    # Easy enemies to start
    enemies=[
        EnemyUnit(
            enemy_id="brigand_1",
            unit_class="brigand",
            position=(1, 1),
            level=1,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="brigand_2",
            unit_class="brigand",
            position=(3, 0),
            level=1,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="archer_1",
            unit_class="archer",
            position=(8, 1),
            level=1,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="knight_1",
            unit_class="knight",
            position=(3, 4),
            level=2,
            ai_behavior="defensive",  # Stay near fort
        ),
    ],
    
    objective=MapObjective(
        objective_type=ObjectiveType.DEFEAT_ALL,
    ),
    
    reinforcement_waves=[
        {
            "turn": 4,
            "enemies": [
                EnemyUnit(
                    enemy_id="brigand_3",
                    unit_class="brigand",
                    position=(9, 0),
                    level=1,
                    ai_behavior="standard",
                ),
            ],
        },
    ],
    
    background_image="assets/backgrounds/village_day.png",
    music_track="theme_chapter_1",
    pre_battle_dialogue="The enemy has invaded our lands!",
)

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 2: REINFORCEMENTS - Introduce support mechanics
# ═══════════════════════════════════════════════════════════════════════════

CHAPTER_2_MAP = ChapterMap(
    chapter_id=2,
    name="Reinforcements",
    description="A larger force approaches. Kael joins with crucial information.",
    width=12,
    height=10,
    
    terrain=[
        [0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 1, 1, 0, 0, 3, 3, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 3, 3, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 4, 4, 0, 0, 0, 5, 0, 0, 0, 2, 2],
        [0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 2, 2],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ],
    
    player_spawn=(1, 9),
    
    enemies=[
        EnemyUnit(
            enemy_id="brigand_4",
            unit_class="brigand",
            position=(3, 0),
            level=2,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="brigand_5",
            unit_class="brigand",
            position=(5, 1),
            level=2,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="archer_2",
            unit_class="archer",
            position=(9, 4),
            level=2,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="knight_2",
            unit_class="knight",
            position=(7, 4),
            level=3,
            ai_behavior="defensive",
        ),
        EnemyUnit(
            enemy_id="knight_3",
            unit_class="knight",
            position=(6, 5),
            level=2,
            ai_behavior="standard",
        ),
    ],
    
    objective=MapObjective(
        objective_type=ObjectiveType.DEFEAT_ALL,
    ),
    
    background_image="assets/backgrounds/forest_day.png",
    music_track="theme_chapter_2",
    pre_battle_dialogue="Enemy forces grow stronger. We must work together!",
)

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 3: BETRAYAL - Introduce defend objective
# ═══════════════════════════════════════════════════════════════════════════

CHAPTER_3_MAP = ChapterMap(
    chapter_id=3,
    name="Betrayal",
    description="Protect the refugees as they escape. The enemy is closing in.",
    width=14,
    height=12,
    
    terrain=[
        [1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [1, 0, 0, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2],
        [0, 0, 0, 5, 0, 0, 0, 0, 0, 0, 4, 4, 0, 2],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ],
    
    player_spawn=(3, 11),
    
    enemies=[
        EnemyUnit(
            enemy_id="brigand_6",
            unit_class="brigand",
            position=(0, 2),
            level=2,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="brigand_7",
            unit_class="brigand",
            position=(2, 1),
            level=2,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="archer_3",
            unit_class="archer",
            position=(5, 1),
            level=3,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="mage_1",
            unit_class="mage",
            position=(8, 3),
            level=2,
            ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="knight_4",
            unit_class="knight",
            position=(3, 4),
            level=3,
            ai_behavior="standard",
        ),
    ],
    
    objective=MapObjective(
        objective_type=ObjectiveType.PROTECT,
        npc_id="refugee_convoy",  # Protect refugees
    ),
    
    background_image="assets/backgrounds/fort_day.png",
    music_track="theme_chapter_3",
    pre_battle_dialogue="The refugees depend on us!",
)

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 4: CRIMSON PLAINS - Open-field confrontation, Dimitri joins
# ═══════════════════════════════════════════════════════════════════════════
# NEW — Chapters 4-5 had bosses (level_scaling.py), lore entries
# (world_lore.py's GAME_TIMELINE), and story beats (story.py's
# CHAPTER_4_STORY/CHAPTER_5_STORY) but no actual playable map anywhere
# until this pass — map_engine.py's build_chapter() only ever implemented
# Chapter 1, and this MAPS registry only had Chapters 1-3. Grounded in the
# existing content rather than invented from nothing:
#   - Terrain: story.py's own CHAPTER_4_STORY pre_dialogue is explicit —
#     "No forest, no walls — just steel" — so this map is almost entirely
#     open grass, unlike every earlier chapter. world_lore.py's
#     "Crimson Plains" LOCATIONS entry adds "Rolling Hills" (sparse
#     mountain tiles, not blocking the main approach) and a "Stone Circle"
#     (represented as a fort tile — the map's one defensible landmark).
#   - Enemies: level ~3 base (level_scaling.calculate_enemy_level(4) == 3),
#     6 enemies — continuing the growth curve from Ch3's 5. The Chapter 4
#     boss (Dark Mage Corvus, level_scaling.BOSSES[4]) is NOT listed here,
#     matching every earlier chapter — bosses are spawned separately by
#     tactics_mode.py via level_scaling.get_scaled_boss().
#   - Enemy IDs continue the existing sequential numbering
#     (brigand_1..7 already used by Ch1-3, so this starts at brigand_8).

CHAPTER_4_MAP = ChapterMap(
    chapter_id=4,
    name="Crimson Plains",
    description="Major confrontation on the Crimson Plains. Dimitri joins the cause.",
    width=16,
    height=12,

    # Terrain: grass=0, forest=1, water=2, mountain=3, village=4, fort=5
    # Almost entirely open grass per CHAPTER_4_STORY's pre_dialogue ("No
    # forest, no walls"). Sparse mountains = "Rolling Hills" at the map
    # edges only, never blocking the direct approach. One fort tile at
    # the center = the "Stone Circle" landmark.
    terrain=[
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3],
        [3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3],
        [3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ],

    player_spawn=(1, 11),

    enemies=[
        EnemyUnit(
            enemy_id="brigand_8", unit_class="brigand", position=(6, 0),
            level=3, ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="brigand_9", unit_class="brigand", position=(9, 1),
            level=3, ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="archer_4", unit_class="archer", position=(12, 2),
            level=3, ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="archer_5", unit_class="archer", position=(4, 2),
            level=3, ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="mage_2", unit_class="mage", position=(8, 3),
            level=3, ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="knight_5", unit_class="knight", position=(7, 5),
            level=4, ai_behavior="defensive",  # Holds the Stone Circle (fort tile)
        ),
    ],

    objective=MapObjective(
        objective_type=ObjectiveType.DEFEAT_ALL,
    ),

    reinforcement_waves=[
        {
            "turn": 5,
            "enemies": [
                EnemyUnit(
                    enemy_id="brigand_10", unit_class="brigand", position=(15, 6),
                    level=3, ai_behavior="standard",
                ),
            ],
        },
    ],

    background_image="assets/backgrounds/plains_day.png",
    music_track="theme_chapter_4",
    pre_battle_dialogue="The enemy masses on open ground. No forest, no walls — just steel.",
)

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 5: GREYSTONE - Final assault on the fortress
# ═══════════════════════════════════════════════════════════════════════════
# Terrain grounded in world_lore.py's "Greystone" LOCATIONS entry: "Military
# fortress in the mountains. Natural defensive position" — heavy mountain
# terrain surrounding a fort-tile keep cluster (Greystone Keep, Training
# Grounds, Barracks per its "notable" field), unlike Ch4's deliberately
# open field. Objective is SEIZE (reach the keep) rather than DEFEAT_ALL —
# the only chapter that differs from Ch1/2/4's rout objective, matching
# "final assault on a fortress" rather than an open-field battle.
# Enemies: level ~4 base (calculate_enemy_level(5) == 4), 7 enemies — the
# largest roster, continuing Ch4's 6. Emperor Malachar (level_scaling.
# BOSSES[5]) is not listed here, same pattern as every other chapter.

CHAPTER_5_MAP = ChapterMap(
    chapter_id=5,
    name="Greystone",
    description="The final assault. Old truths surface before the last battle.",
    width=18,
    height=14,

    # Terrain: grass=0, forest=1, water=2, mountain=3, village=4, fort=5
    terrain=[
        [3, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3],
        [0, 0, 0, 0, 0, 5, 5, 5, 0, 0, 5, 5, 5, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 5, 0, 5, 0, 0, 5, 0, 5, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 5, 5, 5, 0, 0, 5, 5, 5, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3],
        [3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3],
        [3, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 3],
    ],

    player_spawn=(8, 13),

    enemies=[
        EnemyUnit(
            enemy_id="knight_6", unit_class="knight", position=(6, 4),
            level=4, ai_behavior="defensive",  # Barracks garrison
        ),
        EnemyUnit(
            enemy_id="knight_7", unit_class="knight", position=(11, 4),
            level=4, ai_behavior="defensive",  # Training Grounds garrison
        ),
        EnemyUnit(
            enemy_id="knight_8", unit_class="knight", position=(8, 6),
            level=5, ai_behavior="defensive",  # Greystone Keep gate
        ),
        EnemyUnit(
            enemy_id="archer_6", unit_class="archer", position=(4, 6),
            level=4, ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="archer_7", unit_class="archer", position=(13, 6),
            level=4, ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="mage_3", unit_class="mage", position=(8, 8),
            level=4, ai_behavior="standard",
        ),
        EnemyUnit(
            enemy_id="brigand_11", unit_class="brigand", position=(3, 9),
            level=4, ai_behavior="standard",
        ),
    ],

    objective=MapObjective(
        objective_type=ObjectiveType.SEIZE,
        primary_target=(8, 4),  # The Keep gate
    ),

    background_image="assets/backgrounds/fortress_night.png",
    music_track="theme_chapter_5",
    pre_battle_dialogue="Greystone Keep stands between us and the end of this war. Whatever's left unsaid, say it now.",
)

# ═══════════════════════════════════════════════════════════════════════════
# MAP REGISTRY
# ═══════════════════════════════════════════════════════════════════════════

MAPS = {
    1: CHAPTER_1_MAP,
    2: CHAPTER_2_MAP,
    3: CHAPTER_3_MAP,
    4: CHAPTER_4_MAP,
    5: CHAPTER_5_MAP,
}


def get_map(chapter_id: int) -> Optional[ChapterMap]:
    """Get map for chapter"""
    return MAPS.get(chapter_id)


def get_chapter_enemies(chapter_id: int) -> list[EnemyUnit]:
    """Get all enemies for chapter"""
    map_data = get_map(chapter_id)
    if not map_data:
        return []
    return map_data.enemies


def get_chapter_objective(chapter_id: int) -> Optional[MapObjective]:
    """Get objective for chapter"""
    map_data = get_map(chapter_id)
    if not map_data:
        return None
    return map_data.objective
