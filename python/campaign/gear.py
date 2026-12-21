"""
Weapon tiers for the 28-chapter campaign: iron in Act 1, steel in Act 2, silver in Act 3.

The base catalogue (items.py) has iron for every type and steel for swords and axes. This adds the rest under
their own ids and registers them in items.ITEMS, so item_id_to_combat_dict, shops and saves see them.
Hammers carry effective="armour": against an armoured unit (knights, wardens, templars) their might counts
three times (combat._strike_numbers).
"""
from __future__ import annotations

import items
from items import ItemType, Weapon, WeaponType, Element

ARMOURED = {"knight", "knight warden", "templar", "sapper"}

_NEW = [
    # id, name, type, might, hit, crit, weight, uses, rank, cost, element
    ("steel_lance", "Steel Lance", WeaponType.LANCE, 8, 85, 0, 10, 30, "D", 700, None),
    ("steel_bow", "Steel Bow", WeaponType.BOW, 8, 80, 0, 7, 30, "D", 650, None),
    ("steel_dagger", "Steel Dagger", WeaponType.DAGGER, 6, 95, 5, 5, 30, "D", 600, None),
    ("steel_warhammer", "Steel Warhammer", WeaponType.HAMMER, 11, 75, 0, 12, 25, "D", 800, None),
    ("searing_tome", "Searing Tome", WeaponType.TOME, 9, 85, 0, 6, 25, "D", 900, Element.FIRE),
    ("silver_sword", "Silver Sword", WeaponType.SWORD, 12, 90, 0, 8, 20, "B", 1500, None),
    ("silver_lance", "Silver Lance", WeaponType.LANCE, 13, 85, 0, 10, 20, "B", 1600, None),
    ("silver_axe", "Silver Axe", WeaponType.AXE, 14, 75, 0, 12, 20, "B", 1600, None),
    ("silver_bow", "Silver Bow", WeaponType.BOW, 12, 80, 0, 6, 20, "B", 1500, None),
    ("silver_dagger", "Silver Dagger", WeaponType.DAGGER, 9, 95, 5, 4, 20, "B", 1400, None),
    ("silver_warhammer", "Silver Warhammer", WeaponType.HAMMER, 15, 75, 0, 12, 20, "B", 1800, None),
    ("sunfall_tome", "Sunfall Tome", WeaponType.TOME, 13, 80, 5, 7, 20, "B", 2000, Element.FIRE),
]

for iid, name, wt, mt, hit, crit, wgt, uses, rank, cost, el in _NEW:
    if iid not in items.ITEMS:
        items.ITEMS[iid] = Weapon(item_id=iid, name=name, item_type=ItemType.WEAPON, weapon_type=wt, cost=cost,
                                  weight=wgt, description="", might=mt, accuracy=hit, critical=crit, uses=uses,
                                  rank=rank, element=el)

TIERS = {
    "iron_sword": ("iron_sword", "steel_sword", "silver_sword"),
    "iron_lance": ("iron_lance", "steel_lance", "silver_lance"),
    "iron_axe": ("iron_axe", "steel_axe", "silver_axe"),
    "iron_bow": ("iron_bow", "steel_bow", "silver_bow"),
    "iron_dagger": ("iron_dagger", "steel_dagger", "silver_dagger"),
    "iron_warhammer": ("iron_warhammer", "steel_warhammer", "silver_warhammer"),
    "fire_tome": ("fire_tome", "searing_tome", "sunfall_tome"),
    "heal_staff": ("heal_staff", "heal_staff", "heal_staff"),
}


def tier(chapter: int) -> int:
    return 0 if chapter <= 8 else 1 if chapter <= 19 else 2


def weapon_for(base: str, chapter: int) -> str:
    return TIERS.get(base, (base,) * 3)[tier(chapter)]


def upgrade(inventory: list, chapter: int) -> list:
    """Swap each weapon id for this chapter's tier of the same line (consumables untouched)."""
    back = {w: line for line, ws in TIERS.items() for w in ws}
    return [weapon_for(back[i], chapter) if i in back else i for i in inventory]


def combat_dict(item_id: str) -> dict | None:
    d = items.item_id_to_combat_dict(item_id)
    if d is not None and d.get("type") == "hammer":
        d["effective"] = "armour"
    return d
