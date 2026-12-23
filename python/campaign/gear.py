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
    # every school and element has its own line, so the promoted casters keep up in Acts 2 and 3
    ("squall_tome", "Squall Tome", WeaponType.TOME, 8, 90, 0, 4, 25, "D", 850, Element.WIND),
    ("tempest_tome", "Tempest Tome", WeaponType.TOME, 10, 85, 0, 5, 20, "B", 1900, Element.WIND),
    ("torrent_tome", "Torrent Tome", WeaponType.TOME, 9, 85, 0, 5, 25, "D", 900, Element.WATER),
    ("maelstrom_tome", "Maelstrom Tome", WeaponType.TOME, 12, 80, 0, 6, 20, "B", 2000, Element.WATER),
    ("boulder_tome", "Boulder Tome", WeaponType.TOME, 10, 80, 0, 8, 25, "D", 950, Element.EARTH),
    ("landslide_tome", "Landslide Tome", WeaponType.TOME, 14, 75, 0, 10, 20, "B", 2100, Element.EARTH),
    ("grave_tome", "Grave Tome", WeaponType.TOME, 10, 80, 5, 6, 25, "D", 1000, Element.DARK),
    ("eclipse_tome", "Eclipse Tome", WeaponType.TOME, 14, 75, 10, 8, 20, "B", 2200, Element.DARK),
    ("dawn_tome", "Dawn Tome", WeaponType.TOME, 9, 90, 0, 5, 25, "D", 1000, Element.LIGHT),
    ("halo_tome", "Halo Tome", WeaponType.TOME, 12, 90, 5, 6, 20, "B", 2200, Element.LIGHT),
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
    "wind_tome": ("wind_tome", "squall_tome", "tempest_tome"),
    "water_tome": ("water_tome", "torrent_tome", "maelstrom_tome"),
    "earth_tome": ("earth_tome", "boulder_tome", "landslide_tome"),
    "dark_tome": ("dark_tome", "grave_tome", "eclipse_tome"),
    "light_tome": ("light_tome", "dawn_tome", "halo_tome"),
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


# promotion seals: name, price, and the level a recruit must join at to bring one along
SEALS = {"master_seal": ("Master Seal", 1000, 10), "advanced_seal": ("Advanced Seal", 2500, 20)}


def seals_for(level: int) -> list:
    """The seals someone joining at this level brings, so a late recruit can promote up to the level it came at."""
    return [k for k, (_, _, at) in SEALS.items() if level >= at]


def combat_dict(item_id: str) -> dict | None:
    if item_id in SEALS:                        # carried into battle and out again, never used there
        return {"item_id": item_id, "name": SEALS[item_id][0], "seal": True}
    d = items.item_id_to_combat_dict(item_id)
    if d is not None and d.get("type") == "hammer":
        d["effective"] = "armour"
    return d
