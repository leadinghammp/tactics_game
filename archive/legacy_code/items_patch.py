"""
items_patch.py - Corrections and additions to items.py

Audit findings this file fixes:
  1. IRON_DAGGER was defined with weapon_type=WeaponType.SWORD (bug —
     DAGGER didn't exist in the enum yet, so it silently got typed as
     a sword this whole time). Fixed below.
  2. No Hammer weapon existed anywhere, despite Hammer being one of
     the five melee pentagon types. Added: WAR_HAMMER.
  3. FIRE_TOME was the only Tome in the game, with no `element` field
     on Weapon at all — Water/Wind/Earth/Dark/Light had no way to be
     represented as equippable tomes. Added an `element` field to
     Weapon (Optional, only set for TOME-type items) and one tome per
     element.

Apply by importing WeaponType from weapons.py (not items.py's old
enum) and merging IRON_DAGGER_FIXED + the new weapons below into
items.py's WEAPONS dict in place of the old IRON_DAGGER.
"""

from dataclasses import dataclass
from typing import Optional

from weapons import WeaponType
from elements import Element
from items import Item, ItemType  # existing base classes, unchanged


@dataclass
class Weapon(Item):
    """Corrected Weapon — adds `element`, used only by TOME-type items.
    Every other field matches items.py's original Weapon exactly, so
    this is a drop-in replacement, not a new hierarchy."""
    weapon_type: WeaponType
    might: int
    accuracy: int
    critical: int
    uses: int
    rank: str
    element: Optional[Element] = None


# ═══════════════════════════════════════════════════════════════════════
# FIX: Iron Dagger was mistyped as a Sword
# ═══════════════════════════════════════════════════════════════════════

IRON_DAGGER_FIXED = Weapon(
    item_id="iron_dagger",
    name="Iron Dagger",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.DAGGER,   # was WeaponType.SWORD
    cost=250,
    weight=3,
    might=3,
    accuracy=100,
    critical=15,
    uses=40,
    rank="E",
    description="Basic iron dagger",
)

# ═══════════════════════════════════════════════════════════════════════
# NEW: Hammer weapons (Artificer line — Percival, Hilde)
# ═══════════════════════════════════════════════════════════════════════

IRON_WARHAMMER = Weapon(
    item_id="iron_warhammer",
    name="Iron Warhammer",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.HAMMER,
    cost=350,
    weight=9,
    might=8,
    accuracy=80,
    critical=0,
    uses=35,
    rank="E",
    description="A blacksmith's hammer, reforged for war",
)

# ═══════════════════════════════════════════════════════════════════════
# NEW: One Tome per element (Thaumaturge/Savant/Chaplain lines)
# ═══════════════════════════════════════════════════════════════════════

FIRE_TOME = Weapon(
    item_id="fire_tome",
    name="Fire Tome",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.TOME,
    element=Element.FIRE,
    cost=500,
    weight=4,
    might=6,
    accuracy=90,
    critical=0,
    uses=30,
    rank="E",
    description="Tome of elemental fire magic",
)

WATER_TOME = Weapon(
    item_id="water_tome",
    name="Water Tome",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.TOME,
    element=Element.WATER,
    cost=500,
    weight=4,
    might=6,
    accuracy=90,
    critical=0,
    uses=30,
    rank="E",
    description="Tome of elemental water magic (Hydromancer — Merrow)",
)

WIND_TOME = Weapon(
    item_id="wind_tome",
    name="Wind Tome",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.TOME,
    element=Element.WIND,
    cost=500,
    weight=3,
    might=5,
    accuracy=95,
    critical=0,
    uses=30,
    rank="E",
    description="Tome of elemental wind magic (Aeromancer — Osgood)",
)

EARTH_TOME = Weapon(
    item_id="earth_tome",
    name="Earth Tome",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.TOME,
    element=Element.EARTH,
    cost=500,
    weight=6,
    might=7,
    accuracy=85,
    critical=0,
    uses=30,
    rank="E",
    description="Tome of elemental earth magic (Geomancer — Bertram)",
)

DARK_TOME = Weapon(
    item_id="dark_tome",
    name="Dark Tome",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.TOME,
    element=Element.DARK,
    cost=550,
    weight=4,
    might=7,
    accuracy=85,
    critical=5,
    uses=25,
    rank="D",
    description="Forbidden tome of shadow magic (Warlock/Necromancer path)",
)

LIGHT_TOME = Weapon(
    item_id="light_tome",
    name="Light Tome",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.TOME,
    element=Element.LIGHT,
    cost=550,
    weight=4,
    might=6,
    accuracy=95,
    critical=0,
    uses=30,
    rank="D",
    description="Sacred tome of holy magic (Illuminator/Prophet/Oracle path)",
)

NEW_WEAPONS = {
    "iron_dagger": IRON_DAGGER_FIXED,
    "iron_warhammer": IRON_WARHAMMER,
    "fire_tome": FIRE_TOME,
    "water_tome": WATER_TOME,
    "wind_tome": WIND_TOME,
    "earth_tome": EARTH_TOME,
    "dark_tome": DARK_TOME,
    "light_tome": LIGHT_TOME,
}
