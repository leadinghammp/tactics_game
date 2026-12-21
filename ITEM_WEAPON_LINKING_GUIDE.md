# Item ↔ Weapon ↔ Combat Linking Guide

Complete documentation of how catalog items, weapon types, and runtime combat data relate — and the bridge functions that connect them.

---

## Overview

This gap started as "no documentation for how items.py links to weapons.py." Investigation found something more significant: **there are three separate representations of a weapon in this codebase**, and prior to this fix, nothing converted between the catalog layer and the runtime layer at all.

| Layer | Location | Purpose |
|-------|----------|---------|
| **1. Catalog (`Weapon` dataclass)** | `items.py` | Shop/inventory catalog entry — typed, has cost/rank/description |
| **2. Type system (`WeaponType` enum + pentagon)** | `weapons.py` | Pure matchup logic (Sword beats Axe, etc.) — knows nothing about items or units |
| **3. Runtime combat dict** | `units_updated.py` (`Unit.inventory`), read by `combat_updated.py` | Untyped `dict[str, Any]` that combat math actually reads |

**The core problem:** `CharacterRoster.starting_equipment["weapon"]` stores an item_id string (e.g. `"iron_sword"`). Nothing previously converted that string into the dict shape `Unit.inventory` needs. A freshly created `Unit` would have an empty `inventory: list[dict] = []`, and `Unit.weapon` (`inventory[equipped]`) would be `None` — meaning combat math (`attacker.effective_atk()`, `attacker.hit_rate()`, etc.) would silently treat every unit as unarmed.

---

## Part 1: The Three Schemas Compared

### 1. `items.py` — `Weapon` dataclass (catalog)

```python
@dataclass
class Weapon(Item):
    weapon_type: WeaponType             # enum, e.g. WeaponType.SWORD
    might: int                          # Base damage
    accuracy: int                       # Hit rate bonus
    critical: int                       # Crit chance
    uses: int                           # Durability
    rank: str                           # Weapon rank (E/D/C/B/A/S)
    element: Optional[Element] = None   # Only meaningful for TOME items
```

Plus inherited `Item` fields: `item_id`, `name`, `item_type`, `cost`, `weight`, `description`.

### 2. `weapons.py` — `WeaponType` enum + pentagon

```python
class WeaponType(Enum):
    SWORD = "sword"
    LANCE = "lance"
    AXE = "axe"
    HAMMER = "hammer"
    DAGGER = "dagger"
    BOW = "bow"
    TOME = "tome"
    STAFF = "staff"
```

`weapons.py` has no concept of "items" at all — it's a pure type + matchup-chart module, used by `get_weapon_matchup(attacker_type, defender_type)`.

### 3. Runtime combat dict (what `combat_updated.py` actually reads)

```python
{
    "type": "sword",       # lowercase str, NOT the WeaponType enum
    "might": 4,
    "hit": 95,              # renamed from Weapon.accuracy
    "crit": 5,               # renamed from Weapon.critical
    "weight": 5,
    "uses": 45,
    "range": (1, 1),         # NOT present anywhere on Weapon — see Part 2
    "magic": False,          # derived: True only if type == "tome"
    "element": None,         # lowercase str | None, NOT the Element enum
}
```

Note the **key renames** (`accuracy`→`hit`, `critical`→`crit`) and the **missing field** (`range` doesn't exist on `Weapon` at all).

---

## Part 2: Why `range` Doesn't Exist on `Weapon`

`combat_updated.py` requires `dw["range"]` to determine whether a defender can counter-attack:

```python
dist = abs(attacker.x - defender.x) + abs(attacker.y - defender.y)
can_counter = dw["range"][0] <= dist <= dw["range"][1]
```

But `items.py`'s `Weapon` dataclass never had a `range` field — reach was treated as a property of the weapon *type* (melee = adjacent only, bow = ranged, tome = flexible), not of the individual catalog item. Rather than retrofitting a `range` field onto every existing `Weapon(...)` call site (14+ instantiations, risking merge conflicts and forgotten defaults), the bridge function derives it from `weapon_type` via a lookup table:

```python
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
```

If a future weapon needs a non-default range (e.g. a long-range magic tome), extend this table rather than adding a `range` field to every `Weapon` instantiation — unless per-item range variance becomes a real design need, in which case promote it to an optional `Weapon.range` field with this table as the fallback default.

---

## Part 3: The Bridge Functions (`items.py`)

Three new functions close the gap between the catalog and runtime layers.

### `weapon_to_combat_dict(weapon: Weapon) -> dict`

Converts a single `Weapon` catalog entry into a combat-ready dict.

```python
from items import IRON_SWORD, weapon_to_combat_dict

weapon_to_combat_dict(IRON_SWORD)
# {'item_id': 'iron_sword', 'name': 'Iron Sword', 'type': 'sword',
#  'might': 4, 'hit': 95, 'crit': 5, 'weight': 5, 'uses': 45,
#  'range': (1, 1), 'magic': False, 'element': None}
```

### `item_id_to_combat_dict(item_id: str) -> dict | None`

Resolves an item_id string (the format `starting_equipment`/`starting_items` actually use) directly to a combat dict. Handles non-weapon items gracefully — Armor/Consumables get a minimal dict (`item_id`, `name` only), since they aren't equippable weapons and combat code never reads combat keys off them.

```python
from items import item_id_to_combat_dict

item_id_to_combat_dict("iron_sword")["type"]   # 'sword'
item_id_to_combat_dict("potion")               # {'item_id': 'potion', 'name': 'Potion'}
item_id_to_combat_dict("nonexistent")          # None
```

### `build_starting_inventory(character_id: int) -> list[dict]`

The main entry point — builds a full combat-ready `Unit.inventory` list for a roster character, with the equipped weapon placed first (matching `Unit.equipped = 0` as the default index).

```python
from items import build_starting_inventory

inv = build_starting_inventory(1)  # Elena
inv[0]["type"]   # 'sword' — Elena's starting weapon
```

**This is what should be called when instantiating a `Unit` from a `CharacterRoster` entry** (e.g. at new-game roster setup / recruitment). That wiring is a separate, larger change (constructing `Unit` objects from `CharacterRoster` data isn't centralized anywhere yet) and is flagged as future work — see Part 5.

### `validate_item_weapon_links() -> list[str]`

Roster-wide consistency check, following the same pattern as `character_roster.validate_family_relationships()` (Gap #6):

```python
from items import validate_item_weapon_links

errors = validate_item_weapon_links()
assert not errors, errors
```

Checks:
1. Every `starting_equipment["weapon"]` resolves to a real `ITEMS` entry that is actually a `Weapon` (not `Armor`/`Consumable`)
2. Every `starting_items` entry resolves to a real `ITEMS` entry
3. Every `Weapon` in `ITEMS` converts to a combat dict with all required keys present (`type`, `range` — the two keys `combat_updated.py` accesses without `.get()`, so a missing key there would be a runtime `KeyError`, not a silent bug)

---

## Part 4: Bug Found and Fixed

Running `validate_item_weapon_links()` for the first time caught a real, pre-existing bug:

```
Dimitri (id=14) starting_equipment['weapon'] references unknown item_id 'steel_axe'
```

`character_roster.py` had `DIMITRI.starting_equipment = {"weapon": "steel_axe", "armor": "steel_armor", ...}`, but **`steel_axe` was never defined in `items.py`** — only `iron_axe` existed. `STEEL_SWORD` existed as the upgraded counterpart to `IRON_SWORD`, but no equivalent `STEEL_AXE` had ever been added for the axe line.

**Fix applied:** Added `STEEL_AXE` to `items.py`, stat-scaled the same way `STEEL_SWORD` scales over `IRON_SWORD` (higher might/cost, lower accuracy/uses, tier "D" rank), and registered it in `ITEMS`. This matches the narrative intent — Dimitri is introduced in Chapter 4 as "an imposing knight," and pairing `steel_axe` with his existing `steel_armor` is a deliberate above-starter loadout, not a typo asking to be downgraded to `iron_axe`.

```python
STEEL_AXE = Weapon(
    item_id="steel_axe", name="Steel Axe", item_type=ItemType.WEAPON,
    weapon_type=WeaponType.AXE, cost=600, weight=12, might=9,
    accuracy=75, critical=0, uses=25, rank="D",
    description="A heavier steel axe favored by seasoned commanders",
)
```

This is the same pattern as Gap #6 (family relationships): what looked like "needs documentation" turned out to include an actual dangling-reference bug, caught by writing the validator before writing the docs.

---

## Part 5: What's Still Not Wired (Future Work)

`build_starting_inventory()` exists and is tested, but **nothing currently calls it automatically** when a `Unit` is created from a `CharacterRoster` entry. There is no centralized "spawn a `Unit` for character X" function in this codebase yet — `Unit` instances are constructed ad hoc (see `save_state_updated.py`'s `_unit_from_dict` for the save/load path, which deserializes an *already-populated* inventory rather than building one from scratch).

If/when a "start new game" or "recruit character" code path is built, it should call:

```python
unit = Unit(
    uid=character_id,
    name=char.name,
    unit_class=char.class_name,
    team="player",
    x=spawn_x, y=spawn_y,
    level=char.starting_level,
    **char.starting_stats,
    inventory=items.build_starting_inventory(character_id),
    equipped=0,
)
```

This is flagged here rather than silently implemented, since it touches unit-spawning logic that doesn't have a single canonical entry point yet — forcing that decision as a drive-by part of this fix would be out of scope and risk introducing the exact kind of undocumented assumption this guide is trying to eliminate.

---

## Part 6: Testing

Four new tests were added to `tests/run_tests.py`:

```python
test("Item/weapon links are valid (no dangling refs)", test_item_weapon_links_valid)
test("All weapons convert to combat dict", test_all_weapons_convert_to_combat_dict)
test("Every character has a valid starting inventory", test_every_character_has_valid_starting_inventory)
```

Run with:

```bash
python3 tests/run_tests.py
```

Test suite grew from 31 → **34 tests**, all passing.

---

## Summary

- **Three schemas, one gap:** `Weapon` (catalog) → `WeaponType` (matchup) → combat dict (runtime) were never bridged; `weapon_to_combat_dict()` and `item_id_to_combat_dict()` are that bridge.
- **`range` is derived, not stored:** weapon reach comes from `DEFAULT_WEAPON_RANGE[weapon_type]`, not a `Weapon` field, to avoid retrofitting every existing item definition.
- **Real bug found:** Dimitri's `steel_axe` reference was dangling; fixed by adding the missing `STEEL_AXE` item rather than downgrading his loadout.
- **`build_starting_inventory(character_id)`** is the recommended way to turn a roster character into a combat-ready inventory list — but it is not yet auto-wired into unit spawning, which remains future work.
- **`validate_item_weapon_links()`** should be run (and now is, via the test suite) any time `starting_equipment`, `starting_items`, or `ITEMS` are modified.

Last updated: July 24, 2026
