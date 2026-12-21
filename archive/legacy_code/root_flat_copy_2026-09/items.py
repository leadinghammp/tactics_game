"""
items.py - Equipment and item system

Complete item definitions including weapons, armor, consumables,
and item effects.

CORRECTED VERSION — supersedes the original items.py:
  - WeaponType now imported from weapons.py (adds DAGGER and HAMMER,
    which never existed before, and carries the melee pentagon logic).
  - IRON_DAGGER was defined with weapon_type=WeaponType.SWORD in the
    original file — a real bug, not a design gap, since DAGGER simply
    didn't exist yet. Fixed below.
  - Added IRON_WARHAMMER (Hammer weapon — Percival, Hilde).
  - FIRE_TOME was the only Tome in the game. Added WATER_TOME,
    WIND_TOME, EARTH_TOME, DARK_TOME, LIGHT_TOME, and gave Weapon a
    new `element` field so each Tome is mechanically distinct rather
    than a reskinned generic Tome.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from weapons import WeaponType  # was defined locally here; now shared
from elements import Element


class ItemType(Enum):
    """Item categories"""
    WEAPON = "weapon"
    ARMOR = "armor"
    ACCESSORY = "accessory"
    CONSUMABLE = "consumable"


@dataclass
class Item:
    """Base item definition"""
    item_id: str
    name: str
    item_type: ItemType
    cost: int
    weight: int
    description: str


@dataclass
class Weapon(Item):
    """Weapon item"""
    weapon_type: WeaponType
    might: int                  # Base damage
    accuracy: int               # Hit rate bonus
    critical: int                # Crit chance
    uses: int                   # Durability
    rank: str                   # Weapon rank (E/D/C/B/A/S)
    element: Optional[Element] = None   # NEW — only meaningful for TOME items


@dataclass
class Armor(Item):
    """Armor/shield item"""
    defense_bonus: int
    resistance_bonus: int
    weight_reduction: int


@dataclass
class Consumable(Item):
    """One-use item"""
    effect: str                 # "heal_25", "buff_strength", etc
    effect_amount: int


# ═══════════════════════════════════════════════════════════════════════════
# WEAPONS
# ═══════════════════════════════════════════════════════════════════════════

IRON_SWORD = Weapon(
    item_id="iron_sword",
    name="Iron Sword",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.SWORD,
    cost=300,
    weight=5,
    might=4,
    accuracy=95,
    critical=5,
    uses=45,
    rank="E",
    description="Basic iron sword",
)

STEEL_SWORD = Weapon(
    item_id="steel_sword",
    name="Steel Sword",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.SWORD,
    cost=600,
    weight=8,
    might=7,
    accuracy=90,
    critical=5,
    uses=30,
    rank="D",
    description="Stronger steel sword",
)

IRON_LANCE = Weapon(
    item_id="iron_lance",
    name="Iron Lance",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.LANCE,
    cost=300,
    weight=7,
    might=5,
    accuracy=90,
    critical=0,
    uses=40,
    rank="E",
    description="Basic iron lance",
)

IRON_AXE = Weapon(
    item_id="iron_axe",
    name="Iron Axe",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.AXE,
    cost=300,
    weight=9,
    might=6,
    accuracy=80,
    critical=0,
    uses=35,
    rank="E",
    description="Basic iron axe",
)

# NEW — see ITEM_WEAPON_LINKING_GUIDE.md Part 4. character_roster.py's
# DIMITRI entry references starting_equipment["weapon"] = "steel_axe",
# which had never been defined anywhere in this file — only iron_axe
# existed, so any Unit built for Dimitri would silently get an unarmed
# weapon slot. STEEL_SWORD already exists as the upgraded counterpart to
# IRON_SWORD; this is the equivalent for the axe line, stat-scaled the
# same way (higher might/cost, lower accuracy/uses, tier D rank vs E).
STEEL_AXE = Weapon(
    item_id="steel_axe",
    name="Steel Axe",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.AXE,
    cost=600,
    weight=12,
    might=9,
    accuracy=75,
    critical=0,
    uses=25,
    rank="D",
    description="A heavier steel axe favored by seasoned commanders",
)

IRON_WARHAMMER = Weapon(
    item_id="iron_warhammer",
    name="Iron Warhammer",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.HAMMER,   # NEW — Hammer had no weapon items at all
    cost=350,
    weight=9,
    might=8,
    accuracy=80,
    critical=0,
    uses=35,
    rank="E",
    description="A blacksmith's hammer, reforged for war (Artificer — Percival, Hilde)",
)

IRON_DAGGER = Weapon(
    item_id="iron_dagger",
    name="Iron Dagger",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.DAGGER,   # FIXED — was WeaponType.SWORD
    cost=250,
    weight=3,
    might=3,
    accuracy=100,
    critical=15,
    uses=40,
    rank="E",
    description="Basic iron dagger",
)

IRON_BOW = Weapon(
    item_id="iron_bow",
    name="Iron Bow",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.BOW,
    cost=300,
    weight=4,
    might=5,
    accuracy=85,
    critical=0,
    uses=40,
    rank="E",
    description="Basic iron bow",
)

HEAL_STAFF = Weapon(
    item_id="heal_staff",
    name="Heal Staff",
    item_type=ItemType.WEAPON,
    weapon_type=WeaponType.STAFF,
    cost=400,
    weight=3,
    might=0,
    accuracy=100,
    critical=0,
    uses=30,
    rank="E",
    description="Basic healing staff",
)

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

# ═══════════════════════════════════════════════════════════════════════════
# ARMOR
# ═══════════════════════════════════════════════════════════════════════════

LEATHER_ARMOR = Armor(
    item_id="leather_armor",
    name="Leather Armor",
    item_type=ItemType.ARMOR,
    cost=200,
    weight=3,
    defense_bonus=2,
    resistance_bonus=1,
    weight_reduction=0,
    description="Light leather protection",
)

STEEL_ARMOR = Armor(
    item_id="steel_armor",
    name="Steel Armor",
    item_type=ItemType.ARMOR,
    cost=400,
    weight=6,
    defense_bonus=4,
    resistance_bonus=1,
    weight_reduction=1,
    description="Heavy steel plating",
)

ROBES = Armor(
    item_id="robes",
    name="Robes",
    item_type=ItemType.ARMOR,
    cost=150,
    weight=1,
    defense_bonus=0,
    resistance_bonus=3,
    weight_reduction=0,
    description="Mage robes",
)

# ═══════════════════════════════════════════════════════════════════════════
# CONSUMABLES
# ═══════════════════════════════════════════════════════════════════════════

POTION = Consumable(
    item_id="potion",
    name="Potion",
    item_type=ItemType.CONSUMABLE,
    cost=100,
    weight=1,
    effect="heal",
    effect_amount=25,
    description="Restores 25 HP",
)

VULNERARY = Consumable(
    item_id="vulnerary",
    name="Vulnerary",
    item_type=ItemType.CONSUMABLE,
    cost=200,
    weight=1,
    effect="heal",
    effect_amount=50,
    description="Restores 50 HP",
)

ELIXIR = Consumable(
    item_id="elixir",
    name="Elixir",
    item_type=ItemType.CONSUMABLE,
    cost=500,
    weight=2,
    effect="heal",
    effect_amount=100,
    description="Full heal",
)

ANTIDOTE = Consumable(
    item_id="antidote",
    name="Antidote",
    item_type=ItemType.CONSUMABLE,
    cost=150,
    weight=1,
    effect="remove_poison",
    effect_amount=0,
    description="Cures poison",
)

# ═══════════════════════════════════════════════════════════════════════════
# ITEM DATABASE
# ═══════════════════════════════════════════════════════════════════════════

ITEMS = {
    # Weapons
    "iron_sword": IRON_SWORD,
    "steel_sword": STEEL_SWORD,
    "iron_lance": IRON_LANCE,
    "iron_axe": IRON_AXE,
    "steel_axe": STEEL_AXE,       # NEW — see Part 4 of ITEM_WEAPON_LINKING_GUIDE.md
    "iron_warhammer": IRON_WARHAMMER,   # NEW
    "iron_bow": IRON_BOW,
    "fire_tome": FIRE_TOME,
    "water_tome": WATER_TOME,            # NEW
    "wind_tome": WIND_TOME,              # NEW
    "earth_tome": EARTH_TOME,            # NEW
    "dark_tome": DARK_TOME,              # NEW
    "light_tome": LIGHT_TOME,            # NEW
    "heal_staff": HEAL_STAFF,
    "iron_dagger": IRON_DAGGER,          # FIXED weapon_type

    # Armor
    "leather_armor": LEATHER_ARMOR,
    "steel_armor": STEEL_ARMOR,
    "robes": ROBES,

    # Consumables
    "potion": POTION,
    "vulnerary": VULNERARY,
    "elixir": ELIXIR,
    "antidote": ANTIDOTE,
}


def get_item(item_id: str) -> Optional[Item]:
    """Get item by ID"""
    return ITEMS.get(item_id)


def get_weapons() -> dict[str, Weapon]:
    """Get all weapons"""
    return {k: v for k, v in ITEMS.items() if isinstance(v, Weapon)}


def get_weapon_by_type(weapon_type: WeaponType) -> dict[str, Weapon]:
    """Get weapons of specific type"""
    weapons = get_weapons()
    return {k: v for k, v in weapons.items() if v.weapon_type == weapon_type}


def get_tomes_by_element(element: Element) -> dict[str, Weapon]:
    """NEW — get all Tomes of a specific element. Previously impossible
    since Tomes had no element field at all."""
    weapons = get_weapons()
    return {
        k: v for k, v in weapons.items()
        if v.weapon_type == WeaponType.TOME and v.element == element
    }


def get_consumables() -> dict[str, Consumable]:
    """Get all consumable items"""
    return {k: v for k, v in ITEMS.items() if isinstance(v, Consumable)}


def get_shop_inventory(chapter: int) -> dict[str, Item]:
    """Get shop items available at chapter"""
    # Later chapters unlock better items
    if chapter <= 1:
        return {
            "potion": POTION,
            "iron_sword": IRON_SWORD,
            "leather_armor": LEATHER_ARMOR,
        }
    elif chapter <= 3:
        return {
            "potion": POTION,
            "vulnerary": VULNERARY,
            "steel_sword": STEEL_SWORD,
            "steel_armor": STEEL_ARMOR,
        }
    else:
        return ITEMS  # All items available late game


# ═══════════════════════════════════════════════════════════════════════════
# CATALOG <-> RUNTIME BRIDGE
# ═══════════════════════════════════════════════════════════════════════════
# NEW — see ITEM_WEAPON_LINKING_GUIDE.md for the full design writeup. Three
# separate representations of a weapon existed with nothing converting
# between them: this file's typed `Weapon` catalog, weapons.py's pure
# WeaponType/matchup logic, and the untyped combat dict combat.py actually
# reads off Unit.inventory. A freshly-built Unit's inventory defaulted to
# [], meaning Unit.weapon was always None and combat treated every unit as
# unarmed. These functions are that bridge.

# combat.py needs dw["range"] to determine counter-attack eligibility, but
# Weapon never had a range field — reach was implicitly a property of the
# weapon TYPE (melee=adjacent, bow=ranged, tome=flexible), not the
# individual item. Rather than retrofitting a `range` field onto every
# existing Weapon(...) call site, it's derived here from weapon_type.
DEFAULT_WEAPON_RANGE: dict[WeaponType, tuple[int, int]] = {
    WeaponType.SWORD:  (1, 1),
    WeaponType.AXE:    (1, 1),
    WeaponType.HAMMER: (1, 1),
    WeaponType.DAGGER: (1, 1),
    WeaponType.LANCE:  (1, 1),
    WeaponType.BOW:    (2, 2),
    WeaponType.TOME:   (1, 2),
    WeaponType.STAFF:  (1, 1),
}


def weapon_to_combat_dict(weapon: Weapon) -> dict:
    """
    Convert a single Weapon catalog entry into the combat-ready dict
    combat.py's build_forecast()/resolve_combat() actually read off
    Unit.inventory[equipped]. Note the key renames (accuracy->hit,
    critical->crit) and the derived `range`/`magic` fields that don't
    exist on Weapon itself.
    """
    return {
        "item_id": weapon.item_id,
        "name": weapon.name,
        "type": weapon.weapon_type.value,
        "might": weapon.might,
        "hit": weapon.accuracy,
        "crit": weapon.critical,
        "weight": weapon.weight,
        "uses": weapon.uses,
        "range": DEFAULT_WEAPON_RANGE[weapon.weapon_type],
        "magic": weapon.weapon_type == WeaponType.TOME,
        "element": weapon.element.value if weapon.element else None,
    }


def item_id_to_combat_dict(item_id: str) -> Optional[dict]:
    """
    Resolve an item_id string (the format starting_equipment/
    starting_items actually store) directly to a combat dict. Non-weapon
    items (Armor/Consumable) get a minimal dict... plus `effect`/
    `effect_amount` for Consumables specifically.

    FIXED — Consumable.effect/effect_amount (e.g. Vulnerary's
    effect="heal", effect_amount=50) used to be dropped here entirely, so
    even after a "use item" action existed anywhere, a healing potion in a
    real Unit.inventory had no way to know what it actually did — the data
    was write-only from the moment a Unit was built. See base_camp.py's
    sibling gap (support_points never converting to support_tiers) for the
    same category of bug: a value computed once, then silently discarded
    by the very next step in its own pipeline.
    """
    item = ITEMS.get(item_id)
    if item is None:
        return None
    if isinstance(item, Weapon):
        return weapon_to_combat_dict(item)
    d = {"item_id": item.item_id, "name": item.name}
    if isinstance(item, Consumable):
        d["effect"] = item.effect
        d["effect_amount"] = item.effect_amount
    return d


def use_item(unit, inventory_index: int) -> tuple[bool, str]:
    """Apply a consumable's effect and remove it from the unit's inventory.
    Returns (success, message). `unit` is typed loosely (not `Unit`) to
    avoid a circular import between items.py and units.py.

    FIXED — this function didn't exist at all: Consumable.effect/
    effect_amount were defined on every potion (see item_id_to_combat_
    dict()'s fix above) but nothing anywhere read them, and there was no
    "use item" action in the game loop to call into in the first place.
    """
    if not (0 <= inventory_index < len(unit.inventory)):
        return False, "No such inventory slot"
    item = unit.inventory[inventory_index]
    effect = item.get("effect")
    if not effect:
        return False, f"{item.get('name', 'That item')} can't be used"

    amount = item.get("effect_amount", 0)
    if effect == "heal":
        before = unit.hp
        unit.hp = min(unit.max_hp, unit.hp + amount)
        healed = unit.hp - before
        del unit.inventory[inventory_index]
        if unit.equipped >= inventory_index and unit.equipped > 0:
            unit.equipped -= 1  # keep pointing at the same weapon after the shift
        return True, f"{unit.name} recovered {healed} HP"
    elif effect == "remove_poison":
        was_poisoned = unit.status == "poisoned"
        if was_poisoned:
            unit.status = None
        del unit.inventory[inventory_index]
        if unit.equipped >= inventory_index and unit.equipped > 0:
            unit.equipped -= 1
        return True, (f"{unit.name}'s poison was cured" if was_poisoned
                       else f"{unit.name} wasn't poisoned, but the antidote was used anyway")
    return False, f"Unknown effect '{effect}' — not applied"


def build_starting_inventory(character_id: int) -> list[dict]:
    """
    Build a full combat-ready Unit.inventory list for a roster character,
    with the equipped weapon placed first (matching Unit.equipped = 0 as
    the default index). This is the recommended way to turn a
    CharacterRoster entry into a Unit's starting inventory — see Part 5 of
    ITEM_WEAPON_LINKING_GUIDE.md for why it isn't yet auto-wired into unit
    spawning (no centralized "build a Unit from a CharacterRoster entry"
    function exists anywhere in this codebase to call it from).
    """
    import character_roster as roster_module

    char = roster_module.get_character(character_id)
    if char is None:
        return []

    inventory = []
    weapon_id = char.starting_equipment.get("weapon")
    if weapon_id:
        weapon_dict = item_id_to_combat_dict(weapon_id)
        if weapon_dict is not None:
            inventory.append(weapon_dict)

    armor_id = char.starting_equipment.get("armor")
    if armor_id:
        armor_dict = item_id_to_combat_dict(armor_id)
        if armor_dict is not None:
            inventory.append(armor_dict)

    for item_id in char.starting_items:
        item_dict = item_id_to_combat_dict(item_id)
        if item_dict is not None:
            inventory.append(item_dict)

    return inventory


def validate_item_weapon_links() -> list[str]:
    """
    Roster-wide consistency check, same pattern as
    character_roster.validate_family_relationships() (Gap #6). Checks:
      1. Every starting_equipment["weapon"] resolves to a real ITEMS
         entry that is actually a Weapon (not Armor/Consumable)
      2. Every starting_items entry resolves to a real ITEMS entry
      3. Every Weapon in ITEMS converts to a combat dict with all
         required keys present (type, range — the two keys combat.py
         accesses without .get(), so a missing key there would be a
         runtime KeyError, not a silent bug)
    Returns a list of human-readable error strings; empty means clean.
    """
    import character_roster as roster_module

    errors = []

    for char in roster_module.CHARACTER_ROSTER.values():
        weapon_id = char.starting_equipment.get("weapon")
        if weapon_id:
            item = ITEMS.get(weapon_id)
            if item is None:
                errors.append(
                    f"{char.name} (id={char.character_id}) starting_equipment['weapon'] "
                    f"references unknown item_id '{weapon_id}'"
                )
            elif not isinstance(item, Weapon):
                errors.append(
                    f"{char.name} (id={char.character_id}) starting_equipment['weapon'] "
                    f"'{weapon_id}' resolves to a {type(item).__name__}, not a Weapon"
                )

        for item_id in char.starting_items:
            if ITEMS.get(item_id) is None:
                errors.append(
                    f"{char.name} (id={char.character_id}) starting_items references "
                    f"unknown item_id '{item_id}'"
                )

    for item_id, item in ITEMS.items():
        if isinstance(item, Weapon):
            combat_dict = weapon_to_combat_dict(item)
            for required_key in ("type", "range"):
                if required_key not in combat_dict:
                    errors.append(
                        f"Weapon '{item_id}' converts to a combat dict missing "
                        f"required key '{required_key}'"
                    )

    return errors
