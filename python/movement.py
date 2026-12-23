"""
Per-unit walking range.

Every class has a fixed movement allowance, in movement points. Terrain costs
are spent from it (grass 1, forest 2, impassable tiles never), see
map_engine.ChapterMap.reachable().

The game has no movement stat on Unit and the tree in class_tree.py does not
define one, so it is derived from the class name. Promoted classes are covered
by the same keywords. A unit may carry an explicit `movement` attribute to
override the table.
"""
from __future__ import annotations

# (keywords, movement) -- first match wins, so list the specific ones first.
_RULES: list[tuple[tuple[str, ...], int]] = [
    (("pegasus", "wyvern", "dragon", "falcon", "griffon", "hawk", "flier"), 8),
    (("cavalier", "paladin", "rider", "knight rider", "horse", "mounted", "outrider"), 7),
    (("templar", "knight", "general", "fortress", "juggernaut", "guardian", "armor", "armour"), 4),
    (("thief", "assassin", "rogue", "ninja", "trickster", "scout"), 6),
    (("hero", "swordmaster", "myrmidon", "blademaster", "duelist"), 6),
    (("chaplain", "cleric", "priest", "bishop", "saint", "monk", "healer", "valkyrie"), 5),
    (("thaumaturge", "mage", "sage", "wizard", "sorcerer", "warlock", "druid", "tome"), 5),
    (("yeoman", "archer", "ranger", "sniper", "bow", "hunter"), 5),
    (("brigand", "fighter", "warrior", "berserker", "barbarian", "pirate"), 5),
]
DEFAULT_MOVEMENT = 5


def unit_movement(unit) -> int:
    """Movement points `unit` can spend per turn (status penalties included,
    never below 1)."""
    import status_effects
    out = _base_movement(unit) - status_effects.move_penalty(unit)
    if getattr(unit, "ailments", None):                   # the promoted classes' ailments (campaign.skill_rules)
        from campaign import skill_rules
        out += skill_rules.move_bonus(unit)
    return max(1, out)


def _base_movement(unit) -> int:
    override = getattr(unit, "movement", None)
    if isinstance(override, int) and override > 0:
        return override
    name = str(getattr(unit, "unit_class", unit)).lower()
    for words, mov in _RULES:
        if any(w in name for w in words):
            return mov
    return DEFAULT_MOVEMENT
