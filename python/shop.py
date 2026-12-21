"""
shop.py - Spending gold on equipment between missions.

items.py's get_shop_inventory(chapter) was a complete, correct per-chapter
shop catalog (with real prices via Item.cost) that nothing anywhere ever
called. There were also two separate, competing, never-imported partial
shop implementations already sitting in the codebase -- rest_day.py's
ShopItem/RestDayManager and rest_system.py's RestDaySystem -- neither of
which actually applied a purchase to a real Unit's inventory (both just
tracked a gold-deduction ledger with a comment like "# item created in
actual game logic" and stopped there). This module is written fresh
against items.py's real catalog rather than reusing either stub, for the
same reason base_camp.py was written fresh instead of reusing rest_day.py's
support-conversation method: adapting a half-correct implementation is
riskier than writing the ~20 real lines needed against the actual data.

There was also no gold/currency concept anywhere in the game at all before
this -- see tactics_mode.py's TacticsGame.gold and _award_chapter_gold().
"""
from __future__ import annotations

import items as items_module
from units import Unit


def list_shop_items(chapter: int) -> list[items_module.Item]:
    """Every item purchasable at the current chapter's shop, per
    items.py's own per-chapter catalog (unchanged; this just calls it)."""
    return list(items_module.get_shop_inventory(chapter).values())


def buy_item(gold: int, unit: Unit, item: items_module.Item) -> tuple[bool, str, int]:
    """Attempt to buy `item` for `unit` using `gold`. Returns
    (success, message, remaining_gold) -- `remaining_gold` is `gold`
    unchanged on failure, `gold - item.cost` on success. Caller owns
    updating its own gold total from the returned value (same "caller
    owns the mutation" convention promotion.py's apply_promotion() and
    base_camp.promote() already use for inventory)."""
    if gold < item.cost:
        return False, f"Not enough gold for {item.name} (need {item.cost}, have {gold})", gold

    combat_dict = items_module.item_id_to_combat_dict(item.item_id)
    if combat_dict is None:
        return False, f"{item.name} isn't a valid item", gold

    unit.inventory.append(combat_dict)
    remaining = gold - item.cost
    return True, f"Bought {item.name} for {unit.name} ({item.cost}g)", remaining
