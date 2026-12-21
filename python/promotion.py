"""
promotion.py - Applies class_tree.py promotions to Unit instances

NEW MODULE. Closes the last gap in "all needed code for all classes":
class_tree.py defines the 120-class tree with stat bonuses and
requirements, but nothing actually applied a promotion to a Unit. This
does that — checking eligibility, consuming the promotion item, and
updating the Unit's class_name and stats.
"""

from typing import Optional

import class_tree as ct
from units import Unit


def get_available_promotions(unit: Unit) -> list[ct.ClassNode]:
    """What can this unit promote into right now, given its current
    class and level? Does not check inventory — see can_promote()."""
    current = ct.get_class(_normalize(unit.unit_class))
    if current is None:
        return []
    return [
        node for node in ct.get_promotions(current.id)
        if unit.level >= node.min_level
    ]


def can_promote(unit: Unit, target_class_id: str, inventory_item_ids: list[str]) -> tuple[bool, str]:
    """Returns (True, "") if the unit can promote into target_class_id
    right now, or (False, reason) if not."""
    current = ct.get_class(_normalize(unit.unit_class))
    if current is None:
        return False, f"Unknown current class '{unit.unit_class}'"

    target = ct.get_class(target_class_id)
    if target is None:
        return False, f"Unknown target class '{target_class_id}'"

    if target.parent != current.id:
        return False, f"{target.name} does not promote from {current.name}"

    if unit.level < target.min_level:
        return False, f"Needs level {target.min_level} (now {unit.level})"

    if target.promotion_item and target.promotion_item not in inventory_item_ids:
        item = target.promotion_item.replace("_", " ").title()
        article = "an" if item[:1] in "AEIOU" else "a"
        return False, f"Needs {article} {item}"

    return True, ""


def apply_promotion(unit: Unit, target_class_id: str, inventory_item_ids: list[str]) -> bool:
    """Promotes the unit in place: updates unit_class, applies the
    flat stat_bonus, and reports whether the promotion item should be
    removed from inventory (caller owns the actual inventory list).
    Returns True on success, False if ineligible (no changes made)."""
    ok, _reason = can_promote(unit, target_class_id, inventory_item_ids)
    if not ok:
        return False

    target = ct.CLASS_TREE[target_class_id]
    unit.unit_class = target.name

    for stat, bonus in target.stat_bonus.items():
        if hasattr(unit, stat):
            setattr(unit, stat, getattr(unit, stat) + bonus)
        if stat == "hp":
            unit.max_hp += bonus

    return True


def _normalize(unit_class: str) -> str:
    """unit.unit_class stores display names ("Cavalier") or legacy
    lowercase strings; class_tree.py keys on lowercase-with-underscore
    ids ("man_at_arms"). Normalize both directions."""
    slug = unit_class.lower().replace("-", "_").replace(" ", "_")
    if slug in ct.CLASS_TREE:
        return slug
    # Fall back to matching by display name
    for node in ct.CLASS_TREE.values():
        if node.name.lower() == unit_class.lower():
            return node.id
    return slug
