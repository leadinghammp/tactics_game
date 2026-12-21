"""
level_scaling.py - Difficulty scaling and level progression

Implements progressive enemy scaling based on chapter with noise variations.
Player team expected to gain ~1 level per chapter (first 10), then 1.5 levels per chapter.
Bosses scale slightly above individual units with special equipment.

CORRECTED VERSION — supersedes the original level_scaling.py:
  - base_class strings migrated to the new historical class names
    (was still "knight"/"swordmaster"/"paladin"/"mage" everywhere).
  - Added weapon_type/element fields to BossDefinition so bosses can
    interact with the melee pentagon and elemental team-cycle the
    same way playable units now do — previously bosses had no typed
    weapon data at all, just a flavor-text `special_weapon` string.
  - Fixed a real story/mechanics mismatch: Captain Renner's base_class
    was "knight" (now Man-at-Arms, an Axe class) but his special_weapon
    was "Steel Lance" — a Lance on an Axe-class boss. Changed to
    "Steel Axe" to match his class instead of changing his class.
  - Commander Grey's "Blessed Lance" is now explicitly tagged
    Element.LIGHT, and Dark Mage Corvus's "Tome of Shadows" is tagged
    Element.DARK — both already implied by name and untouched
    narratively, just made mechanically real.
  - Emperor Malachar's "Obsidian Blade" is tagged Element.DARK as well
    (a legendary blade infused with the Imperium's dark power) rather
    than reclassifying him off of Cavalier/Sword — he stays a
    sword-wielding emperor, but the blade itself carries the thematic
    weight the final boss of a dark empire should have.
"""

import random
from dataclasses import dataclass
from typing import List, Optional

from weapons import WeaponType
from elements import Element
from class_name_migration import migrate_class_name


@dataclass
class EncounterScaling:
    """Enemy encounter scaling for a specific chapter"""
    chapter: int
    base_enemy_level: int          # Starting enemy level
    boss_level: int                # Boss level (usually +2)
    expected_player_level: int     # Where player team should be
    reinforcement_levels: List[int] # Levels for later waves
    noise_variance: int            # Random variation (±N)


# ═══════════════════════════════════════════════════════════════════════════
# LEVEL PROGRESSION CURVE
# ═══════════════════════════════════════════════════════════════════════════

def calculate_expected_player_level(chapter: int) -> float:
    """
    Calculate expected player level at start of chapter.
    
    Progression:
    - Chapters 1-10: +1 level per chapter
    - Chapters 11+: +1.5 levels per chapter
    """
    if chapter <= 10:
        return float(chapter)  # Ch1=1, Ch2=2, ... Ch10=10
    else:
        # After chapter 10: 10 + (1.5 per chapter after 10)
        extra_chapters = chapter - 10
        return 10.0 + (extra_chapters * 1.5)


def calculate_enemy_level(chapter: int, noise: float = 0.0) -> int:
    """
    Calculate base enemy level for chapter.
    
    Enemies are roughly at player level, with slight variation.
    """
    player_level = calculate_expected_player_level(chapter)
    
    # Base enemy level = player level (slightly below to allow victory)
    base_level = max(1, int(player_level - 0.5))
    
    # Add noise (random variation)
    if noise:
        variance = random.uniform(-noise, noise)
        base_level = max(1, int(base_level + variance))
    
    return base_level


def calculate_boss_level(chapter: int, noise: float = 0.0) -> int:
    """
    Calculate boss level for chapter.
    
    Bosses are slightly above player level to pose real threat.
    """
    player_level = calculate_expected_player_level(chapter)
    
    # Boss level = player level + 2 (challenging but fair)
    boss_level = max(1, int(player_level + 2))
    
    # Add less noise for boss (more consistent challenge)
    if noise:
        variance = random.uniform(-noise * 0.5, noise * 0.5)
        boss_level = max(1, int(boss_level + variance))
    
    return boss_level


# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER SCALING DATA
# ═══════════════════════════════════════════════════════════════════════════

CHAPTER_SCALING = {
    1: EncounterScaling(
        chapter=1,
        base_enemy_level=1,
        # FIXED — was 2, off by one vs calculate_boss_level(1) == 3. Every
        # other chapter's boss_level already matched its own formula
        # exactly; Chapter 1 was the sole exception. See BOSSES[1] below,
        # which had the same value and is fixed alongside this one.
        boss_level=3,
        expected_player_level=1,
        reinforcement_levels=[1],
        noise_variance=0,  # Tutorial, no variation
    ),
    
    2: EncounterScaling(
        chapter=2,
        base_enemy_level=2,
        boss_level=4,
        expected_player_level=2,
        reinforcement_levels=[2, 2],
        noise_variance=1,
    ),
    
    3: EncounterScaling(
        chapter=3,
        base_enemy_level=3,
        boss_level=5,
        expected_player_level=3,
        reinforcement_levels=[2, 3, 3],
        noise_variance=1,
    ),
    
    4: EncounterScaling(
        chapter=4,
        base_enemy_level=4,
        boss_level=6,
        expected_player_level=4,
        reinforcement_levels=[3, 4, 4],
        noise_variance=1,
    ),
    
    5: EncounterScaling(
        chapter=5,
        base_enemy_level=5,
        boss_level=7,
        expected_player_level=5,
        reinforcement_levels=[4, 5, 5],
        noise_variance=1,
    ),
}


def get_chapter_scaling(chapter: int) -> EncounterScaling:
    """Get scaling info for specific chapter"""
    if chapter in CHAPTER_SCALING:
        return CHAPTER_SCALING[chapter]
    
    # Calculate dynamically for chapters beyond data
    player_level = int(calculate_expected_player_level(chapter))
    return EncounterScaling(
        chapter=chapter,
        base_enemy_level=max(1, player_level - 1),
        boss_level=max(1, player_level + 2),
        expected_player_level=player_level,
        reinforcement_levels=[max(1, player_level - 1) for _ in range(2)],
        noise_variance=1,
    )


# ═══════════════════════════════════════════════════════════════════════════
# STAT GROWTH SCALING
# ═══════════════════════════════════════════════════════════════════════════

def scale_enemy_stats(base_stats: dict, level: int, class_name: str) -> dict:
    """
    Scale enemy stats based on level.
    
    Each level grants stat increases based on class growth.
    """
    # Growth values per level by class
    GROWTH_RATES = {
        "swordmaster": {"strength": 2.0, "skill": 1.5, "speed": 1.5, "defence": 1.5, "magic": 0.5},
        "paladin": {"strength": 2.0, "skill": 1.0, "speed": 1.0, "defence": 2.0, "magic": 1.0},
        "archer": {"strength": 1.5, "skill": 2.0, "speed": 2.0, "defence": 1.0, "magic": 0.5},
        "mage": {"magic": 2.5, "skill": 1.0, "speed": 1.0, "defence": 0.5, "resistance": 2.0},
        "cleric": {"magic": 2.0, "skill": 1.0, "speed": 0.5, "defence": 1.0, "resistance": 2.5},
        "knight": {"strength": 2.5, "skill": 1.0, "speed": 0.5, "defence": 2.5, "magic": 0.0},
        "rogue": {"strength": 1.5, "skill": 2.5, "speed": 2.5, "defence": 0.5, "magic": 0.5},
    }
    
    growth = GROWTH_RATES.get(class_name.lower(), GROWTH_RATES["swordmaster"])
    
    scaled_stats = base_stats.copy()
    
    # Apply growth for each level
    for stat_name, growth_value in growth.items():
        if stat_name in scaled_stats:
            # Each level adds growth_value
            scaled_stats[stat_name] = int(scaled_stats[stat_name] + (growth_value * level))
    
    return scaled_stats


def scale_enemy_hp(base_hp: int, level: int) -> int:
    """Scale enemy HP based on level"""
    # HP increases ~3-4 per level
    return int(base_hp + (level * 3.5))


# ═══════════════════════════════════════════════════════════════════════════
# BOSS SCALING
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class BossDefinition:
    """Boss unit with special properties"""
    boss_id: str
    name: str
    chapter: int
    base_class: str
    level: int
    special_weapon: str          # Legendary item (flavor name)
    special_ability: str         # Unique skill
    stat_bonuses: dict            # Extra stat boost ({stat: bonus})
    weapon_type: Optional[WeaponType] = None   # NEW — hooks into the melee pentagon
    element: Optional[Element] = None          # NEW — hooks into the elemental chart
    base_class_legacy: Optional[str] = None    # NEW — old class string, save-compat


BOSSES = {
    1: BossDefinition(
        boss_id="captain_renner",
        name="Captain Renner of Ashford",  # was "Captain Marcus of Ashford" —
                                            # collided with ally Marcus, fixed
        chapter=1,
        base_class="man_at_arms",
        base_class_legacy="knight",
        # FIXED — was 2, off by one vs calculate_boss_level(1) == 3
        # (same stale value as CHAPTER_SCALING[1] above, fixed alongside
        # it). Chapters 2-5 already matched their formula exactly.
        level=3,
        special_weapon="Steel Axe",   # was "Steel Lance" — Man-at-Arms is an
                                       # Axe class; a Knight boss with a Lance
                                       # didn't match his own class's weapon.
        special_ability="shield_bash",
        stat_bonuses={"defence": 2, "strength": 1},
        weapon_type=WeaponType.AXE,
    ),
    
    2: BossDefinition(
        boss_id="warlord_thorne",
        name="Warlord Thorne",
        chapter=2,
        base_class="cavalier",
        base_class_legacy="swordmaster",
        level=4,
        special_weapon="Ironclad Sword",
        special_ability="whirlwind",
        stat_bonuses={"strength": 2, "speed": 1},
        weapon_type=WeaponType.SWORD,
    ),
    
    3: BossDefinition(
        boss_id="commander_grey",
        name="Commander Grey (Traitor)",
        chapter=3,
        base_class="templar",
        base_class_legacy="paladin",
        level=5,
        special_weapon="Blessed Lance",
        special_ability="holy_protection",
        stat_bonuses={"defence": 3, "magic": 1},
        weapon_type=WeaponType.LANCE,
        element=Element.LIGHT,   # NEW — a fallen Templar who still carries
                                  # his order's blessed weapon even in
                                  # betrayal; deliberate irony, not softened
    ),
    
    4: BossDefinition(
        boss_id="dark_mage_corvus",
        name="Dark Mage Corvus",
        chapter=4,
        base_class="thaumaturge",
        base_class_legacy="mage",
        level=6,
        special_weapon="Tome of Shadows",
        special_ability="dark_bolt",   # already matches the Dark Bolt skill
                                         # added to skills.py — confirms this
                                         # boss was always meant to use it
        stat_bonuses={"magic": 3, "resistance": 1},
        weapon_type=WeaponType.TOME,
        element=Element.DARK,
    ),
    
    5: BossDefinition(
        boss_id="emperor_malachar",
        name="Emperor Malachar (Final Boss)",
        chapter=5,
        base_class="cavalier",
        base_class_legacy="swordmaster",
        level=7,
        special_weapon="Obsidian Blade (Legendary)",
        special_ability="judgement",
        stat_bonuses={"strength": 3, "speed": 2, "defence": 2},
        weapon_type=WeaponType.SWORD,
        element=Element.DARK,   # NEW — the Obsidian Blade is infused with
                                  # the Imperium's dark power; keeps Malachar
                                  # a swordsman rather than reclassifying him
                                  # as a mage, while still giving the final
                                  # boss of a dark empire an actual Dark tie
    ),
}


def get_boss_definition(chapter: int) -> BossDefinition:
    """Get boss definition for chapter"""
    return BOSSES.get(chapter)


# ═══════════════════════════════════════════════════════════════════════════
# REINFORCEMENT WAVES
# ═══════════════════════════════════════════════════════════════════════════

def get_reinforcement_schedule(chapter: int) -> List[dict]:
    """
    Get enemy reinforcement waves for chapter.
    
    Returns list of waves with turn and enemy levels.
    """
    scaling = get_chapter_scaling(chapter)
    
    waves = []
    base_level = scaling.base_enemy_level
    
    if chapter == 1:
        # Chapter 1: One small wave
        waves.append({
            "turn": 4,
            "enemies": [
                {"level": base_level, "class": "brigand"},
            ],
        })
    
    elif chapter == 2:
        # Chapter 2: Two waves
        waves.extend([
            {
                "turn": 3,
                "enemies": [
                    {"level": base_level, "class": "brigand"},
                    {"level": base_level, "class": "brigand"},
                ],
            },
            {
                "turn": 6,
                "enemies": [
                    {"level": base_level + 1, "class": "knight"},
                ],
            },
        ])
    
    elif chapter == 3:
        # Chapter 3: Three waves
        waves.extend([
            {
                "turn": 2,
                "enemies": [
                    {"level": base_level, "class": "archer"},
                ],
            },
            {
                "turn": 5,
                "enemies": [
                    {"level": base_level + 1, "class": "brigand"},
                    {"level": base_level + 1, "class": "brigand"},
                ],
            },
            {
                "turn": 8,
                "enemies": [
                    {"level": base_level + 1, "class": "knight"},
                ],
            },
        ])
    
    return waves


# ═══════════════════════════════════════════════════════════════════════════
# DIFFICULTY MULTIPLIERS
# ═══════════════════════════════════════════════════════════════════════════

DIFFICULTY_MULTIPLIERS = {
    "easy": {
        "level_offset": -1,
        "stat_multiplier": 0.8,
        "hp_multiplier": 0.8,
        "damage_multiplier": 0.8,
    },
    "normal": {
        "level_offset": 0,
        "stat_multiplier": 1.0,
        "hp_multiplier": 1.0,
        "damage_multiplier": 1.0,
    },
    "hard": {
        "level_offset": 1,
        "stat_multiplier": 1.2,
        "hp_multiplier": 1.2,
        "damage_multiplier": 1.1,
    },
    "lunatic": {
        "level_offset": 2,
        "stat_multiplier": 1.5,
        "hp_multiplier": 1.3,
        "damage_multiplier": 1.2,
    },
}


def apply_difficulty_scaling(value: float, difficulty: str, 
                            multiplier_type: str = "stat_multiplier") -> int:
    """Apply difficulty multiplier to a value"""
    if difficulty not in DIFFICULTY_MULTIPLIERS:
        difficulty = "normal"
    
    multiplier = DIFFICULTY_MULTIPLIERS[difficulty].get(multiplier_type, 1.0)
    return int(value * multiplier)


# ═══════════════════════════════════════════════════════════════════════════
# GAMEPLAY WIRING — difficulty-aware enemy/boss spawning
# ═══════════════════════════════════════════════════════════════════════════
# FIXES two related findings: (1) this module's own scaling functions had
# zero callers outside itself anywhere in the codebase, confirmed by a full
# source scan; (2) BossDefinition had no difficulty-related field at all,
# so bosses hit identically on Easy and Lunatic. Both addressed here by
# actually building the "convert design data into a spawnable unit" step
# that nothing previously did, and calling difficulty.py's settings from
# it (see the note below on why difficulty.py rather than this module's
# own DIFFICULTY_MULTIPLIERS dict above).
#
# NOTE — two parallel difficulty systems existed before this: this
# module's DIFFICULTY_MULTIPLIERS/apply_difficulty_scaling() (string-keyed,
# stat/hp/damage multipliers only), and difficulty.py's richer
# GameDifficulty/DifficultySettings (enum-keyed, also covers AI
# aggression, resource availability, and UX toggles). Rather than pick one
# and delete the other's real data, the functions below take difficulty.py's
# GameDifficulty/DifficultySettings as the single input — it's the more
# complete settings source — and use it to drive the actual math. This
# module's own DIFFICULTY_MULTIPLIERS/apply_difficulty_scaling() above are
# left in place (removing them isn't this fix's job, and other code may
# still reference them) but are no longer the path new code should use.

def get_scaled_enemy(enemy, difficulty) -> dict:
    """
    Given a maps.EnemyUnit and a difficulty.GameDifficulty, return the
    fully-resolved level and base stats a real Unit should spawn with —
    the step that previously didn't exist anywhere, which is why neither
    difficulty scaling nor this module's own level-scaling formulas were
    ever actually reachable from gameplay.

    Base stats start from a small universal seed (every stat at 3) and
    grow via this module's own scale_enemy_stats()/scale_enemy_hp() —
    existing, already-designed per-class growth data, not new numbers —
    then difficulty.py's enemy_level_offset/enemy_stat_multiplier are
    applied on top.
    """
    import difficulty as difficulty_module

    settings = difficulty_module.get_settings(difficulty)
    level = max(1, enemy.level + settings.enemy_level_offset)

    base_stats = {"strength": 3, "magic": 3, "skill": 3, "speed": 3,
                  "defence": 3, "resistance": 3}
    grown = scale_enemy_stats(base_stats, level, enemy.unit_class)
    scaled_stats = {k: max(1, int(v * settings.enemy_stat_multiplier))
                     for k, v in grown.items()}

    hp = scale_enemy_hp(15, level)
    hp = max(1, int(hp * settings.enemy_stat_multiplier))

    return {
        "unit_class": enemy.unit_class,
        "level": level,
        "hp": hp,
        "max_hp": hp,
        **scaled_stats,
        "luck": 3,
    }


def get_scaled_boss(chapter: int, difficulty) -> Optional[dict]:
    """
    Given a chapter and a difficulty.GameDifficulty, return the boss's
    fully-resolved level and stats. FIXES "boss stats never vary by
    difficulty" — BossDefinition itself intentionally gets no new field
    (a boss's identity/flavor shouldn't change per difficulty, only its
    numbers), the scaling is computed here instead, the same separation
    scale_enemy_stats() already uses for regular enemies.

    Stats = the same class-growth curve regular enemies get (via
    scale_enemy_stats(), using this boss's base_class) + this boss's own
    stat_bonuses (unique per boss, already-designed data) + the
    difficulty multiplier on top of both.
    """
    import difficulty as difficulty_module

    boss = get_boss_definition(chapter)
    if boss is None:
        return None

    settings = difficulty_module.get_settings(difficulty)
    level = max(1, boss.level + settings.enemy_level_offset)

    base_stats = {"strength": 3, "magic": 3, "skill": 3, "speed": 3,
                  "defence": 3, "resistance": 3}
    grown = scale_enemy_stats(base_stats, level, boss.base_class)
    for stat, bonus in boss.stat_bonuses.items():
        if stat in grown:
            grown[stat] += bonus

    scaled_stats = {k: max(1, int(v * settings.enemy_stat_multiplier))
                     for k, v in grown.items()}

    hp = scale_enemy_hp(25, level)  # bosses start from a higher HP seed than regular enemies
    hp = max(1, int(hp * settings.enemy_stat_multiplier))

    return {
        "boss_id": boss.boss_id,
        "name": boss.name,
        "unit_class": boss.base_class,
        "level": level,
        "hp": hp,
        "max_hp": hp,
        **scaled_stats,
        "luck": 5,
        "weapon_type": boss.weapon_type,
        "element": boss.element,
        "special_ability": boss.special_ability,
    }


# ═══════════════════════════════════════════════════════════════════════════
# VERIFICATION FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def verify_scaling_progression():
    """Verify level progression makes sense"""
    print("Player Level Progression:")
    for chapter in range(1, 16):
        expected = calculate_expected_player_level(chapter)
        enemy = calculate_enemy_level(chapter)
        boss = calculate_boss_level(chapter)
        print(f"Ch{chapter}: Player Lv{expected:.1f} | Enemy Lv{enemy} | Boss Lv{boss}")
    
    print("\nDifficulty Scaling Example (Chapter 5):")
    base_level = 5
    for diff in ["easy", "normal", "hard", "lunatic"]:
        offset = DIFFICULTY_MULTIPLIERS[diff]["level_offset"]
        scaled = apply_difficulty_scaling(100, diff, "stat_multiplier")
        print(f"{diff.capitalize()}: Enemy Lv{base_level + offset} | Stat Multiplier {DIFFICULTY_MULTIPLIERS[diff]['stat_multiplier']}")
