"""
Level-1 stat templates and per-level growth for the 9 player base classes and the enemy archetypes.

Player classes follow class_tree.py's base classes and their weapon types. Enemy archetypes keep the lowercase
generic names the design asks for (GAME_DESIGN_DECISIONS.md, "Enemy Generic Naming"), and their names also
drive movement.py's rules.

Stats: hp, str, mag, skl, spd, lck, def, res. Growth is in points per level (fractional; applied as
expected value for enemies, by percentage roll for player units through units.level_up()).
"""
from __future__ import annotations

from dataclasses import dataclass

STATS = ("hp", "strength", "magic", "skill", "speed", "luck", "defence", "resistance")


@dataclass(frozen=True)
class ClassT:
    name: str
    weapon: str              # items.ITEMS id
    base: tuple              # 8 stats at level 1
    growth: tuple            # 8 expected gains per level
    move: int
    mounted: bool = False


PLAYER = {
    "cavalier":    ClassT("Cavalier", "iron_sword", (21, 6, 0, 7, 7, 4, 5, 2), (.85, .45, .05, .5, .5, .35, .35, .2), 6),
    "templar":     ClassT("Templar", "iron_lance", (24, 7, 0, 5, 4, 3, 8, 2), (.95, .5, .0, .4, .3, .3, .5, .2), 5),
    "yeoman":      ClassT("Yeoman", "iron_bow", (19, 5, 0, 8, 6, 4, 3, 2), (.75, .4, .0, .55, .45, .35, .25, .2), 5),
    "thaumaturge": ClassT("Thaumaturge", "fire_tome", (17, 0, 7, 5, 5, 3, 2, 6), (.65, .05, .55, .4, .4, .3, .15, .45), 5),
    "chaplain":    ClassT("Chaplain", "heal_staff", (18, 1, 6, 4, 5, 6, 2, 6), (.7, .1, .45, .35, .4, .5, .15, .5), 5),
    "footpad":     ClassT("Footpad", "iron_dagger", (18, 4, 0, 8, 9, 7, 2, 2), (.7, .35, .0, .55, .6, .5, .2, .25), 6),
    "man_at_arms": ClassT("Man-at-Arms", "iron_axe", (26, 8, 0, 4, 4, 2, 6, 1), (1.0, .6, .0, .35, .3, .25, .4, .1), 5),
    "savant":      ClassT("Savant", "heal_staff", (18, 2, 6, 6, 4, 5, 3, 5), (.7, .15, .45, .45, .3, .4, .2, .45), 5),
    "artificer":   ClassT("Artificer", "iron_warhammer", (22, 6, 2, 7, 4, 4, 6, 3), (.85, .45, .1, .5, .3, .3, .4, .25), 5),
}

ENEMY = {
    "soldier":  ClassT("soldier", "iron_lance", (20, 6, 0, 5, 5, 2, 5, 1), (.9, .45, .0, .4, .4, .2, .4, .15), 5),
    "fighter":  ClassT("fighter", "iron_axe", (24, 8, 0, 4, 4, 1, 4, 0), (1.0, .55, .0, .35, .35, .15, .3, .1), 5),
    "knight":   ClassT("knight", "iron_lance", (25, 7, 0, 4, 2, 1, 10, 0), (1.0, .5, .0, .3, .15, .15, .6, .1), 4),
    "archer":   ClassT("archer", "iron_bow", (18, 5, 0, 7, 5, 2, 3, 1), (.75, .4, .0, .5, .4, .2, .25, .15), 5),
    "rider":    ClassT("cavalier rider", "iron_sword", (22, 6, 0, 5, 6, 2, 5, 1), (.9, .45, .0, .4, .45, .2, .35, .15), 7, True),
    "mage":     ClassT("mage", "fire_tome", (17, 0, 6, 5, 4, 1, 2, 5), (.65, .0, .5, .4, .35, .2, .15, .4), 5),
    "cleric":   ClassT("cleric", "heal_staff", (17, 0, 5, 4, 4, 3, 2, 6), (.65, .0, .4, .35, .35, .3, .15, .45), 5),
    "thief":    ClassT("thief", "iron_dagger", (17, 4, 0, 7, 8, 4, 2, 1), (.7, .35, .0, .5, .55, .35, .2, .15), 6),
    "sapper":   ClassT("sapper", "iron_warhammer", (21, 7, 0, 6, 3, 2, 6, 1), (.85, .5, .0, .45, .25, .2, .4, .15), 5),
    "brigand":  ClassT("brigand", "iron_axe", (23, 7, 0, 3, 5, 1, 3, 0), (.95, .5, .0, .3, .4, .15, .25, .05), 5),
    "warden":   ClassT("knight warden", "iron_lance", (26, 7, 1, 6, 3, 3, 9, 4), (1.0, .45, .05, .4, .2, .3, .55, .3), 4),
}
NONCOMBAT_HP = {"villager": 14, "courier": 16, "wounded": 10, "cart": 30, "worker": 16, "pilgrim": 13,
                "clerk": 12, "envoy": 15, "deserter": 16}


def stats_at(t: ClassT, level: int, bonus: int = 0) -> dict:
    """Expected stats at `level` (enemies), rounded; `bonus` adds to every combat stat (bosses)."""
    out = {}
    for name, b, g in zip(STATS, t.base, t.growth):
        v = b + g * (level - 1)
        if name != "hp":
            v += bonus
        else:
            v += bonus * 2
        out[name] = int(round(v))
    return out


def growth_percent(t: ClassT) -> dict:
    """Per-level growth as the percentage dict units.level_up() rolls against."""
    keys = {"hp": "hp", "strength": "str", "magic": "mag", "skill": "skl", "speed": "spd", "luck": "lck",
            "defence": "def", "resistance": "res"}
    return {keys[n]: int(round(g * 100)) for n, g in zip(STATS, t.growth)}
