"""
class_growths.py - Per-level stat growth rates for all 120 classes.

FIXES the long-standing `from core.unit_classes import CLASS_GROWTHS`
crash in units.py's Unit.level_up() — `core.unit_classes` never existed in
this flat file layout, and no growth-rate data existed anywhere to
reconstruct it from.

This module was left deliberately unfixed for two earlier sessions rather
than faked, because hand-authoring 120 classes' worth of growth
percentages with no real playtesting data would be presenting invented
balance numbers as if they were recovered project content.

What changed: class_tree.py itself establishes the project's own answer to
this exact problem. Its docstring states directly that `stat_bonus` (the
120 classes' promotion bonuses) is "FORMULA-DRIVEN, not hand-balanced per
class ... because hand-tuning 120 classes individually isn't something
that could honestly be done well without real playtesting data," and
derives it from WEAPON_STAT_FOCUS (which stats each weapon type trains).

This module applies the identical approach to growth rates, reusing
class_tree.WEAPON_STAT_FOCUS directly rather than redefining it, so the
two systems can't drift out of sync with each other. It is NEW, authored
balance data using the codebase's own established methodology — not
recovered original numbers. Rebalance directly here if real playtesting
data ever supersedes it.

Formula:
  - Every class gets a baseline growth in every stat (a unit improves
    somewhat all-round regardless of class).
  - Stats trained by the class's weapon(s) (per WEAPON_STAT_FOCUS) get a
    bonus on top of baseline.
  - Higher tier (more specialized/experienced) classes get slightly
    higher growths across the board, reflecting more focused training —
    same "tier scales the bonus" logic class_tree.py already uses for
    stat_bonus (tier-2 stat_bonus values are consistently ~2x tier-1's).
  - HP and luck aren't weapon-trained in WEAPON_STAT_FOCUS; HP gets a
    flat high baseline (every class needs HP to survive), luck a flat
    low one (traditionally the least build-defining stat in this genre).
"""

from class_tree import CLASS_TREE, WEAPON_STAT_FOCUS

# Full stat name (as used in WEAPON_STAT_FOCUS/stat_bonus) -> the
# abbreviated key units.py's level_up() actually switches on.
_STAT_NAME_TO_KEY = {
    "strength": "str",
    "magic": "mag",
    "skill": "skl",
    "speed": "spd",
    "defence": "def",
    "resistance": "res",
}

_BASELINE_PCT = 20      # every stat, every class, before any bonus
_TRAINED_BONUS_PCT = 25  # extra, per tier-0 unit, for stats its weapon(s) train
_PER_TIER_BONUS_PCT = 10  # additional trained-stat bonus per promotion tier
_HP_BASE_PCT = 60
_HP_PER_TIER_PCT = 5
_LUCK_PCT = 15  # flat, untouched by weapon/tier — luck isn't weapon-trained


def _growths_for_node(weapon_types, tier: int) -> dict[str, int]:
    trained_keys = set()
    for w in weapon_types:
        for stat_name in WEAPON_STAT_FOCUS.get(w.value, []):
            trained_keys.add(_STAT_NAME_TO_KEY[stat_name])

    growths = {"hp": min(100, _HP_BASE_PCT + tier * _HP_PER_TIER_PCT),
               "lck": _LUCK_PCT}
    for key in ("str", "mag", "skl", "spd", "def", "res"):
        pct = _BASELINE_PCT
        if key in trained_keys:
            pct += _TRAINED_BONUS_PCT + tier * _PER_TIER_BONUS_PCT
        growths[key] = min(100, pct)
    return growths


def _normalize(unit_class: str) -> str:
    """Same normalization promotion.py uses (duplicated rather than
    imported, to avoid units.py depending on promotion.py — promotion.py
    already depends on units-adjacent data, so the dependency should not
    run the other way)."""
    slug = unit_class.lower().replace("-", "_").replace(" ", "_")
    if slug in CLASS_TREE:
        return slug
    for node in CLASS_TREE.values():
        if node.name.lower() == unit_class.lower():
            return node.id
    return slug


# Keyed by BOTH forms actually seen for Unit.unit_class in this codebase —
# the lowercase-with-underscore id ("man_at_arms") and the display name
# ("Man-at-Arms") — since promotion.py's own _normalize() docstring
# confirms both appear, and CLASS_GROWTHS.get(self.unit_class, {}) in
# units.py does a direct dict lookup with no normalization of its own.
CLASS_GROWTHS: dict[str, dict[str, int]] = {}
for _node in CLASS_TREE.values():
    _g = _growths_for_node(_node.weapon_types, _node.tier)
    CLASS_GROWTHS[_node.id] = _g
    CLASS_GROWTHS[_node.name] = _g


def get_growths(unit_class: str) -> dict[str, int]:
    """Safe lookup that normalizes first — use this instead of indexing
    CLASS_GROWTHS directly if the input might be in an unexpected case/
    format (e.g. legacy old-name strings that were never migrated)."""
    direct = CLASS_GROWTHS.get(unit_class)
    if direct is not None:
        return direct
    return CLASS_GROWTHS.get(_normalize(unit_class), {})
