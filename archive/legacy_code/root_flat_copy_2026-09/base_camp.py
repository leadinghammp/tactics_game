"""
base_camp.py - Between-mission unit management: promotions, equipment, bonds.

This is the hub tactics_mode.py enters after Phase.VICTORY and before the
next chapter starts (see tactics_mode.py's Phase.BASE_CAMP handling). It
exists because three fully-built systems had no player-facing way to
trigger them:

  - promotion.py's apply_promotion() was never called from anywhere.
  - Equipping a different weapon meant nothing set Unit.equipped except
    build_unit_from_roster()'s hardcoded 0 at spawn time.
  - support_conversations.py's actual written dialogue was never shown to
    the player -- only Unit.support_points existed to track bond progress,
    and nothing ever granted it during play (rest_day.py's
    start_support_conversation() does, but rest_day.py itself is never
    imported anywhere either), and nothing converted accumulated points
    into the Unit.support_tiers entries combat.py's support-bonus wiring
    (see MAINTENANCE_LOG.md) actually reads. A support pair could
    hypothetically accumulate points forever and their combat bonus would
    still never activate. This module is the bridge for all three gaps.

Deliberately NOT reusing rest_day.py's RestDayManager as-is: it tracks
support progress as raw points capped at tier 5 (`points // 100`, capped at
5), but support_conversations.py's actual rank system only goes to 3
(C/B/A) and get_support_bonuses() expects that scale -- reusing it
unmodified would have silently over/under-granted bonuses. rest_day.py's
shop/forge/training pieces are still a reasonable foundation for a later
pass (see NEXT_BEST_IMPROVEMENTS.md); this module only covers the three
pillars asked for: promotions, equipment, bonds.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

import promotion
import class_tree as ct
import support_conversations as sc
from units import Unit, SupportTier

# support_conversations.py ranks are 1=C, 2=B, 3=A (see get_support_bonuses'
# docstring). This is the single source of truth for that mapping so
# base_camp.py, tests, and any future UI agree on it.
RANK_LETTERS = {1: "C", 2: "B", 3: "A"}
MAX_SUPPORT_RANK = 3

# Every function below keys off Unit.uid, not the roster character_id
# separately -- because unit_factory.build_player_units() always spawns
# real units with uid == character_id (see its own call:
# `build_unit_from_roster(char_id, uid=char_id, ...)`). Tests/callers that
# build standalone mock units for something other than a real chapter spawn
# must preserve that convention (uid=character_id) or bond/promotion
# lookups keyed by roster id will silently miss.


# ─── Promotions ───

@dataclass
class PromotionOption:
    class_id: str
    class_name: str
    eligible: bool
    reason: str  # empty if eligible


def list_promotion_options(unit: Unit) -> list[PromotionOption]:
    """Every promotion this unit's current class can reach, with whether
    it's actually usable right now (level + promotion item in inventory)."""
    inventory_ids = [i.get("item_id") for i in unit.inventory if i.get("item_id")]
    current = ct.get_class(promotion._normalize(unit.unit_class))
    if current is None:
        return []
    options = []
    for node in ct.get_promotions(current.id):
        ok, reason = promotion.can_promote(unit, node.id, inventory_ids)
        options.append(PromotionOption(node.id, node.name, ok, reason))
    return options


def promote(unit: Unit, target_class_id: str) -> tuple[bool, str]:
    """Apply a promotion in place. Returns (success, message).

    Handles the two bookkeeping steps apply_promotion() itself explicitly
    leaves to its caller (see promotion.py's docstring: "caller owns the
    actual inventory list"): removing the consumed promotion item, and
    updating Unit.promotion_level/promoted_class, which exist on Unit but
    apply_promotion() never touches.
    """
    inventory_ids = [i.get("item_id") for i in unit.inventory if i.get("item_id")]
    ok, reason = promotion.can_promote(unit, target_class_id, inventory_ids)
    if not ok:
        return False, reason

    target = ct.CLASS_TREE[target_class_id]
    consumed = target.promotion_item
    if not promotion.apply_promotion(unit, target_class_id, inventory_ids):
        return False, "Promotion failed unexpectedly"

    if consumed:
        for i, item in enumerate(unit.inventory):
            if item.get("item_id") == consumed:
                del unit.inventory[i]
                break

    unit.promotion_level += 1
    unit.promoted_class = target.name
    return True, f"{unit.name} promoted to {target.name}!"


# ─── Equipment ───

def list_equippable(unit: Unit) -> list[tuple[int, dict]]:
    """(inventory index, item dict) pairs for everything with a weapon
    `type` -- i.e. things that can actually go in the equipped slot.
    Armor/accessory/consumable entries (see items.py's
    item_id_to_combat_dict()) have no `type` key and are excluded."""
    return [(i, item) for i, item in enumerate(unit.inventory) if item.get("type")]


def equip(unit: Unit, inventory_index: int) -> tuple[bool, str]:
    """Set the unit's active weapon slot. Returns (success, message)."""
    if not (0 <= inventory_index < len(unit.inventory)):
        return False, "No such inventory slot"
    if not unit.inventory[inventory_index].get("type"):
        return False, f"{unit.inventory[inventory_index].get('name', 'Item')} isn't equippable"
    unit.equipped = inventory_index
    return True, f"{unit.name} equipped {unit.inventory[inventory_index].get('name')}"


# ─── Bonds (support conversations) ───

def _achieved_rank(unit: Unit, ally_uid: int) -> int:
    tier = unit.support_tiers.get(ally_uid)
    return tier.tier if tier else 0


def list_bond_partners(unit: Unit, party: list[Unit]) -> list[tuple[Unit, int, bool]]:
    """(ally, achieved_rank, has_more_available) for every party member
    this unit has a *designed* support with (i.e. appears in
    support_conversations.CONVERSATIONS with them) -- not just any two
    units, since most pairs have no written conversation at all."""
    results = []
    for ally in party:
        if ally.uid == unit.uid:
            continue
        if not sc.get_all_conversations(unit.uid, ally.uid):
            continue
        achieved = _achieved_rank(unit, ally.uid)
        next_rank = achieved + 1
        has_more = next_rank <= MAX_SUPPORT_RANK and sc.get_conversation(
            unit.uid, ally.uid, RANK_LETTERS[next_rank]
        ) is not None
        results.append((ally, achieved, has_more))
    return results


def have_conversation(unit: Unit, ally: Unit) -> Optional["sc.SupportConversation"]:
    """Trigger the next unseen support conversation between unit and ally,
    if one exists. Grants support points both ways, syncs both units'
    support_tiers to the new rank (the bridge combat.py's bonus wiring
    depends on), and returns the SupportConversation (with its real
    dialogue) for the caller to display. Returns None if there's nothing
    left to unlock.
    """
    achieved = _achieved_rank(unit, ally.uid)
    next_rank = achieved + 1
    if next_rank > MAX_SUPPORT_RANK:
        return None
    convo = sc.get_conversation(unit.uid, ally.uid, RANK_LETTERS[next_rank])
    if convo is None:
        return None

    unit.support_points[ally.uid] = unit.support_points.get(ally.uid, 0) + 100
    ally.support_points[unit.uid] = ally.support_points.get(unit.uid, 0) + 100
    unit.support_tiers[ally.uid] = SupportTier(uid_other=ally.uid, tier=next_rank)
    ally.support_tiers[unit.uid] = SupportTier(uid_other=unit.uid, tier=next_rank)

    return convo
