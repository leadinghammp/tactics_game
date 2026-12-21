# Core Module API Reference

Quick reference for the most important functions and classes in the tactics RPG.

---

## `units.py` — Unit/Character Data

### Class: `Unit`

Main class representing a playable or enemy character.

```python
from units import Unit

unit = Unit(
    uid=1,
    name="Elena",
    unit_class="Cavalier",
    team="player",  # "player" or "enemy"
    x=5, y=5,  # Position on map
    level=1,
    hp=20, max_hp=25,
    strength=10, magic=5, skill=8, speed=9, luck=7, defence=8, resistance=6,
    exp=0,
    is_alive=True,
    support_points={},  # {uid: points}
    equipment={},  # {"weapon": "iron_sword", "armor": "iron_mail"}
    skills=[],  # Learned skills (list of Skill objects)
)

# Common attributes
unit.name  # "Elena"
unit.level  # Current level
unit.hp, unit.max_hp  # Current/max hit points
unit.strength  # Strength stat
unit.team  # "player" or "enemy"
unit.x, unit.y  # Map position

# Common methods (check actual class for full API)
unit.take_damage(10)  # Reduce HP by 10
unit.gain_exp(50)  # Add experience points
unit.is_alive  # Boolean: alive or dead
```

### Class: `Background`

Character background/personality.

```python
from units import Background

bg = Background(
    origin="Merchant family",  # Where from
    motivation="Protect the realm",  # Why fighting
    personality="Determined",  # Character trait
    secret="Hidden noble heritage",  # Optional secret
)
```

### Class: `FamilyNode`

Character family relationship.

```python
from units import FamilyNode

family = FamilyNode(
    character_uid=1,
    relationship_type="sibling",  # "sibling", "parent", "child", "spouse", etc.
    related_character_uid=2,
    known_by_player=False,  # Is relationship discovered?
    story_trigger="Chapter 5 cutscene",  # When does player learn about it?
)
```

---

## `character_roster.py` — Character Definitions

### Data: `CHARACTER_ROSTER`

Dictionary of all 21 playable characters.

```python
from character_roster import CHARACTER_ROSTER

# Access by UID
elena = CHARACTER_ROSTER[1]
print(elena["name"])  # "Elena"
print(elena["unit_class"])  # "Cavalier"

# Iterate all characters
for uid, char in CHARACTER_ROSTER.items():
    print(f"{char['name']} (UID {uid}): {char['unit_class']}")
```

### Function: `get_character(uid)`

Retrieve character by UID.

```python
from character_roster import get_character

elena = get_character(1)
if elena:
    print(f"Found: {elena['name']}")
else:
    print("Character not found")
```

---

## `save_state.py` — Saving & Loading

### Class: `SaveState`

Represents a game save.

```python
from save_state import SaveState
from units import Unit

# Create new save
save = SaveState()
save.chapter = 2
save.turn = 10
save.play_time = 3600  # seconds
save.roster = [Unit(...), Unit(...)]

# Save to file
success = save.save(slot=0)  # Saves to saves/save_slot_0.json
if success:
    print("✅ Saved")

# Load from file
loaded = SaveState.load(slot=0)
if loaded:
    print(f"✅ Loaded: Chapter {loaded.chapter}")
else:
    print("❌ No save file")

# Check version
print(f"Save version: {loaded.version}")  # For migration tracking
```

### Function: `_unit_to_dict(unit) -> dict`

Serialize a Unit to dictionary (for JSON).

```python
from save_state import _unit_to_dict

unit = Unit(uid=1, name="Elena", ...)
unit_dict = _unit_to_dict(unit)

# Now can save as JSON
import json
json.dumps(unit_dict)  # Works
```

### Function: `_unit_from_dict(dict) -> Unit`

Deserialize a Unit from dictionary.

```python
from save_state import _unit_from_dict

unit_dict = {...}  # From JSON
unit = _unit_from_dict(unit_dict)
print(unit.name)  # Should match original
```

---

## `promotion.py` — Character Promotion

### Function: `get_available_promotions(unit) -> list`

Get promotion options for a unit.

```python
from promotion import get_available_promotions
from units import Unit

unit = Unit(uid=1, name="Elena", unit_class="Cavalier", level=20, ...)
promos = get_available_promotions(unit)

print(f"Available promotions: {promos}")
# Example output: ["Chevalier", "Holy Knight"]
```

### Function: `can_promote(unit, target_class, inventory) -> bool`

Check if promotion is possible.

```python
from promotion import can_promote

unit = Unit(uid=1, name="Elena", unit_class="Cavalier", level=20, ...)
target = "Chevalier"
inventory = {"master_seal": 1, "iron_sword": 5}

can_promo = can_promote(unit, target, inventory)
if can_promo:
    print("✅ Can promote")
else:
    print("❌ Missing requirements")
```

### Function: `apply_promotion(unit, target_class) -> Unit`

Apply promotion to a unit (modifies in-place and returns).

```python
from promotion import apply_promotion

unit = Unit(uid=1, unit_class="Cavalier", level=20, ...)
promoted = apply_promotion(unit, "Chevalier")

print(f"New class: {promoted.unit_class}")  # "Chevalier"
print(f"New stats: {promoted.strength}")  # Increased
```

---

## `class_tree.py` — Class & Promotion System

### Data: `CLASS_TREE`

Dictionary of all 120 classes.

```python
from class_tree import CLASS_TREE

# Access by class name
cavalier = CLASS_TREE["Cavalier"]
print(cavalier.name)  # "Cavalier"
print(cavalier.tier)  # 0 (base class)
print(cavalier.stat_bonus)  # {"strength": 2, "speed": 1, ...}

# Iterate all classes
for class_id, node in CLASS_TREE.items():
    print(f"{node.name} (Tier {node.tier})")
```

### Class: `ClassNode`

Represents a single class in the promotion tree.

```python
# Access attributes
node = CLASS_TREE["Cavalier"]
node.name  # "Cavalier"
node.tier  # 0 (base), 1 (tier-1), 2 (tier-2)
node.weapon_types  # [WeaponType.SWORD, WeaponType.LANCE]
node.stat_bonus  # {"strength": +2, "speed": +1, ...}
node.min_level  # Minimum level to have this class
node.promotion_item  # Item needed to promote to this class
node.role  # "base", "fighter", "mage", etc.
```

---

## `elements.py` — Elemental Magic

### Enum: `Element`

6 elemental types.

```python
from elements import Element

# Available elements
Element.FIRE    # Fire magic
Element.WIND    # Wind magic
Element.WATER   # Water magic
Element.LIGHT   # Light magic
Element.DARK    # Dark magic
Element.EARTH   # Earth magic

# Use in game
elem = Element.FIRE
print(elem.name)  # "FIRE"
```

### Data: `ELEMENT_MATCHUP_MODIFIERS`

Defines how elements interact.

```python
from elements import ELEMENT_MATCHUP_MODIFIERS

# Matchup categories
matchups = ELEMENT_MATCHUP_MODIFIERS
print(matchups["strong"])   # {"dmg_multiplier_bonus": 0.2, "accuracy_bonus": 10}
print(matchups["weak"])     # {"dmg_multiplier_bonus": -0.2, "accuracy_bonus": -10}
print(matchups["neutral"])  # {"dmg_multiplier_bonus": 0.0, "accuracy_bonus": 0}
```

---

## `weapons.py` — Weapon System

### Enum: `WeaponType`

5 weapon types.

```python
from weapons import WeaponType

# Available types
WeaponType.SWORD   # Swords
WeaponType.AXE     # Axes
WeaponType.LANCE   # Lances
WeaponType.MAGIC   # Magic tomes
WeaponType.STAFF   # Healing staves

# Use in game
weapon_type = WeaponType.SWORD
print(weapon_type.name)  # "SWORD"
```

### Data: `WEAPON_MATCHUP_MODIFIERS`

Weapon triangle bonuses.

```python
from weapons import WEAPON_MATCHUP_MODIFIERS

# Check matchups
if WeaponType.SWORD in WEAPON_MATCHUP_MODIFIERS:
    matchups = WEAPON_MATCHUP_MODIFIERS[WeaponType.SWORD]
    if WeaponType.AXE in matchups:
        bonus = matchups[WeaponType.AXE]
        print(f"Sword vs Axe: {bonus}x damage")
```

---

## `support_conversations.py` — Character Support

### Class: `SupportConversation`

Represents a support conversation chain.

```python
from support_conversations import SupportConversation

# Example
support = SupportConversation(
    character_1_id=1,
    character_1_name="Elena",
    character_2_id=3,
    character_2_name="Lyra",
    rank=1,  # 1=C rank, 2=B rank, 3=A rank
    location="Camp at dusk",
    dialogue=[...],
    mechanical_bonus="crit_chance",
    bonus_amount=5,
)

# Attributes
support.character_1_name  # "Elena"
support.character_2_name  # "Lyra"
support.rank  # 1, 2, or 3
support.mechanical_bonus  # Type of bonus provided
support.bonus_amount  # Magnitude of bonus
```

### Data: `ALL_SUPPORTS`

All support conversations in the game.

```python
from support_conversations import ALL_SUPPORTS

# Iterate all supports
for support in ALL_SUPPORTS:
    print(f"{support.character_1_name} ↔ {support.character_2_name} (Rank {support.rank})")

# Filter by character
elena_supports = [s for s in ALL_SUPPORTS if s.character_1_id == 1 or s.character_2_id == 1]
print(f"Elena has {len(elena_supports)} support conversations")
```

---

## `level_scaling.py` — Difficulty & Bosses

### Data: `BOSSES`

Boss encounters for each chapter.

```python
from level_scaling import BOSSES

# Access by chapter
for chapter_num in range(1, 6):
    boss_data = BOSSES.get(chapter_num)
    if boss_data:
        print(f"Chapter {chapter_num} boss: {boss_data['name']}")
```

### Data: `DIFFICULTY`

Difficulty presets.

```python
from difficulty import Difficulty

# Check available difficulties
for diff in Difficulty:
    print(f"Difficulty: {diff.name} ({diff.value})")

# Use in game
current_difficulty = Difficulty.NORMAL
print(f"Playing on: {current_difficulty.name}")
```

---

## `story.py` — Campaign Narrative

### Data: `CHAPTER_1_STORY`, `CHAPTER_2_STORY`, etc.

Story data for each chapter.

```python
from story import CHAPTER_1_STORY, CHAPTER_2_STORY

# Access chapter story
ch1 = CHAPTER_1_STORY
print(ch1["title"])  # Chapter title
print(ch1["description"])  # Chapter description

# Iterate chapters
chapters = [CHAPTER_1_STORY, CHAPTER_2_STORY, CHAPTER_3_STORY, 
            CHAPTER_4_STORY, CHAPTER_5_STORY]
for ch in chapters:
    print(f"{ch['title']}: {ch['description']}")
```

### Data: `CHARACTER_BACKGROUNDS`

Background info for each character.

```python
from story import CHARACTER_BACKGROUNDS

# Find background
elena_bg = CHARACTER_BACKGROUNDS.get("Elena")
if elena_bg:
    print(f"Elena's origin: {elena_bg['origin']}")
    print(f"Elena's motivation: {elena_bg['motivation']}")
```

---

## `world_lore.py` — World Building

### Data: `GAME_TIMELINE`

Campaign timeline.

```python
from world_lore import GAME_TIMELINE

# Chapters should be 1-5 (LOCKED)
for ch_num in range(1, 6):
    timeline = GAME_TIMELINE.get(f"Chapter {ch_num}")
    if timeline:
        print(f"Chapter {ch_num}: {timeline}")
```

### Data: `ARTIFACTS`

Legendary artifacts.

```python
from world_lore import ARTIFACTS

# Access by name
blade = ARTIFACTS.get("The Blade of Dawn")
if blade:
    print(f"Holder: {blade['holder']}")
    print(f"Chapter introduced: {blade['chapter_intro']}")

# List all
for artifact_name, data in ARTIFACTS.items():
    print(f"{artifact_name}: Held by {data['holder']}")
```

### Data: `LOCATIONS`

Map locations and descriptions.

```python
from world_lore import LOCATIONS

# Access location
for loc_name, loc_data in LOCATIONS.items():
    print(f"{loc_name}: {loc_data.get('description', 'No description')}")
```

---

## `combat.py` — Combat System

### Function: `resolve_combat(attacker, defender, weapon_type, ...) -> CombatResult`

Resolve a combat exchange.

```python
from combat import resolve_combat
from units import Unit

attacker = Unit(uid=1, name="Elena", unit_class="Cavalier", 
                strength=12, skill=10, speed=11, ...)
defender = Unit(uid=2, name="Enemy", unit_class="knight", 
                defence=10, speed=8, ...)

result = resolve_combat(
    attacker=attacker,
    defender=defender,
    weapon_type="sword",
    defender_equipped_type="axe",
)

# Result attributes
print(f"Hit? {result.accuracy}%")
print(f"Damage: {result.damage}")
print(f"Attacker alive? {attacker.hp > 0}")
print(f"Defender alive? {defender.hp > 0}")
```

---

## `maps.py` — Map Data

### Class: `ChapterMap`

Represents a single battle map.

```python
from maps import ChapterMap

# Access a map (if defined in maps.py)
# Example: CHAPTER_1_MAP, CHAPTER_2_MAP, etc.
chapter_1_map = ChapterMap(
    chapter_id=1,
    name="Invasion Begins",
    width=12,
    height=10,
    player_spawn=(2, 8),
    terrain=[...],
    enemies=[...],
    objectives=MapObjective(...),
)

# Attributes
chapter_1_map.name  # "Invasion Begins"
chapter_1_map.width, chapter_1_map.height  # 12 x 10
chapter_1_map.player_spawn  # (2, 8)
```

---

## `items.py` — Item & Weapon Catalog

Full linking details (catalog ↔ combat dict schema) are in `ITEM_WEAPON_LINKING_GUIDE.md`; this is the quick API surface.

### Classes: `Item`, `Weapon`, `Armor`, `Consumable`

`Weapon`/`Armor`/`Consumable` all extend `Item` (`item_id`, `name`, `item_type`, `cost`, `weight`, `description`). `Weapon` additionally has `weapon_type` (`WeaponType` enum), `might`, `accuracy`, `critical`, `uses`, `rank`, and optional `element`.

```python
from items import ITEMS, IRON_SWORD, get_item, get_weapons

get_item("iron_sword")          # -> IRON_SWORD (Weapon instance)
get_weapons()                    # -> dict[str, Weapon] of every weapon in ITEMS
get_weapon_by_type(WeaponType.AXE)   # -> only axes
get_tomes_by_element(Element.FIRE)   # -> only fire tomes
get_consumables()                # -> dict[str, Consumable]
get_shop_inventory(chapter=2)    # -> items available at that chapter
```

### Bridge functions (added for Gap #7 — see ITEM_WEAPON_LINKING_GUIDE.md)

```python
from items import weapon_to_combat_dict, item_id_to_combat_dict, \
    build_starting_inventory, validate_item_weapon_links

weapon_to_combat_dict(IRON_SWORD)      # Weapon -> runtime combat dict
item_id_to_combat_dict("iron_sword")   # item_id str -> runtime combat dict
build_starting_inventory(character_id=1)  # full starting inventory for a roster character
validate_item_weapon_links()           # -> list[str] of roster-wide consistency errors
```

---

## `skills.py` — Skill System

### Data: `SKILL_TREE` (added for Gap #2)

Unified registry alias for the underlying `SKILLS` dict — use this rather than reaching for individual skill constants.

```python
from skills import SKILL_TREE, get_skill, all_skills, get_class_skills

get_skill("sword_slash")          # -> Skill | None
all_skills()                       # -> list[Skill], every skill in the game
get_class_skills("Cavalier")       # -> dict[str, Skill] learnable by that class
                                    #    (accepts old OR new class names, see
                                    #    class_name_migration.py)
get_fusion_result("skill_a", "skill_b")   # -> fused skill_id | None
get_unlocks_for_skill("skill_id", usage_count=50)  # -> list[str] newly unlocked skills
```

---

## `difficulty.py` — Difficulty Settings

### Canonical API (see Gap #3 fix for the full rationale)

```python
from difficulty import GameDifficulty, get_settings, get_difficulty_settings

settings = get_settings(GameDifficulty.HARD)   # canonical accessor
settings = get_difficulty_settings(GameDifficulty.HARD)  # alias, identical

settings.enemy_stat_multiplier   # e.g. 1.2
```

`DIFFICULTY_SETTINGS` (the raw dict) still exists for backward compatibility but should not be accessed directly in new code — always go through `get_settings()`.

### Scaling helpers

```python
from difficulty import scale_enemy_level, scale_enemy_stats, scale_player_experience

scale_enemy_level(base_level=10, difficulty=GameDifficulty.LUNATIC)
scale_enemy_stats(stat_value=8, difficulty=GameDifficulty.HARD)
scale_player_experience(base_exp=100, difficulty=GameDifficulty.EASY)
```

### Class: `AdaptiveDifficultyTracker`

Tracks player performance to inform dynamic difficulty adjustments (if that system is enabled) — see the class docstring in `difficulty.py` for its fields.

---

## `cutscene_system.py` — Cutscene Data & Playback

Full guide (data structures, trigger types, story integration, worked example) lives in `CUTSCENE_INTEGRATION_GUIDE.md`. Quick reference:

```python
from cutscene_system import (
    get_cutscene, get_all_cutscenes, get_cutscenes_for_chapter,
    get_mandatory_cutscenes, create_dialogue_line, create_scene, create_cutscene,
)

get_cutscene("chapter_1_intro")        # -> Cutscene | None
get_cutscenes_for_chapter(3)           # -> dict[str, Cutscene]
get_mandatory_cutscenes()              # -> list[str] of non-skippable cutscene IDs

line = create_dialogue_line(speaker="Elena", character_id=1,
                             text="...", emotion="determined")  # validated factory
```

`CutscenePlayer` (the playback engine) accepts an **optional** `portrait_manager` — pass `None` if pygame isn't installed and you only need cutscene *data*, not rendering.

---

## `enemy_ai.py` — Enemy AI Decision-Making

### Enums: `AIBehavior`, `ThreatLevel`

```python
from enemy_ai import AIBehavior, ThreatLevel, create_ai, get_ai_decision

ai = create_ai(unit_id=42, behavior_string="aggressive")   # -> EnemyAI

decision = get_ai_decision(ai, my_unit, all_enemy_units,
                            available_moves, within_attack_range)
# -> dict (chosen move/target for this turn, keyed for the caller's
#    tactical-mode loop to consume — see enemy_ai.py for exact keys)
```

### Class: `EnemyAI`

Holds an enemy unit's behavior profile and produces `ThreatAssessment` / `MovementDecision` objects each turn. See `enemy_ai.py` for the full decision-tree logic — it does not depend on pygame and can be exercised in isolation for AI behavior testing.

---

## `class_name_migration.py` — Old ↔ New Class Name Mapping

The single source of truth for translating the original 8 class names (`swordmaster`, `paladin`, `archer`, `mage`, `cleric`, `rogue`, `knight`, `sage`) to the current historical names (`Cavalier`, `Templar`, `Yeoman`, `Thaumaturge`, `Chaplain`, `Footpad`, `Man-at-Arms`, `Savant` — plus new 9th class `Artificer`, which has no old equivalent).

```python
from class_name_migration import migrate_class_name, OLD_TO_NEW_CLASS_NAME, NEW_TO_DISPLAY_NAME

migrate_class_name("paladin")   # -> "templar"
migrate_class_name("templar")   # -> "templar" (safe no-op on already-migrated input)

NEW_TO_DISPLAY_NAME["templar"]  # -> "Templar" (title-case for UI display)
```

Any code that stores or compares class names as plain strings should route through this module rather than hardcoding either naming scheme, so the two never drift apart again.

---

## `map_engine.py` — Terrain, Pathfinding & Objectives

No pygame dependency — pure terrain/pathfinding logic, safe to unit test directly.

```python
from map_engine import TerrainDef, Objective, ChapterMap, build_chapter

chapter_map = build_chapter(chapter_id=1)   # -> ChapterMap | None
```

### Class: `ChapterMap`

Holds terrain grid, objectives, and BFS-based pathfinding/line-of-sight helpers for a single map. (Note: this is a *different* map representation from `maps.py`'s `ChapterMap` — see the "Two ChapterMap Classes" note below.)

⚠️ **Two `ChapterMap` classes exist:** both `maps.py` and `map_engine.py` define a class named `ChapterMap`, independently, with different fields (`maps.py`'s version is the enemy/objective/story-facing data used by story progression; `map_engine.py`'s version is the terrain/pathfinding engine). They are not interchangeable — importing the wrong one will look like it works (same class name) but silently expose the wrong attributes. Always import explicitly (`from maps import ChapterMap` vs `from map_engine import ChapterMap`), never both unqualified in the same file.

---

## `main_menu.py` — Title Screen & Save Slots

No pygame dependency at the data level (menu *state*, not menu *rendering*).

```python
from main_menu import MenuState, MenuOption, MainMenu, SaveSlotManager
```

### Class: `MainMenu`
Tracks which `MenuState` (title / new game / load / settings / chapter select) is active and the list of `MenuOption` entries for the current screen.

### Class: `SaveSlotManager`
Enumerates and summarizes existing save slots (pairs with `save_state.SaveState.load()`/`.save()`).

---

## `character_portrait_registry.py` — Portrait Definitions

No pygame dependency — this module only *defines* which portrait frames exist per character/emotion; actual pixel rendering happens in `character_portrait.py`.

```python
from character_portrait_registry import (
    register_all_portraits, get_character_portrait_definition,
    get_all_character_ids, get_all_character_names,
)

register_all_portraits(portrait_manager)     # populates a PortraitManager (pygame-optional call site)
get_character_portrait_definition(character_id=1)  # -> PortraitDefinition | None
get_all_character_ids()      # -> list[int], every character with a registered portrait
get_all_character_names()    # -> dict[int, str]
```

---

## UI & Rendering Modules (pygame required)

The following modules require pygame to import fully and are not covered by the core test suite (`tests/run_tests.py` deliberately excludes them — see `requirements.txt` for pygame installation). Each is listed with its purpose only; open the module directly for full detail once pygame is installed.

| Module | Purpose |
|--------|---------|
| `character_portrait.py` | Renders portrait frames/expressions (pygame `Surface` based). Import is now pygame-*optional* at the module level (see Gap #4 fix — `HAS_PYGAME` flag), but actual rendering calls still require it. |
| `character_profile_panel.py` | In-menu character detail panel (`CharacterProfilePanel`, `CharacterDetailsPanelSmall`) |
| `assets.py` | Sprite/asset loading and caching |
| `tactics_mode.py` | The main tactical gameplay loop/state machine (`TacticsGame`) — the game's actual entry point. Two earlier draft versions (`tactics_mode_LEGACY_updated.py`, `tactics_mode_LEGACY_complete.py`) were archived to `archive/legacy_code/` as fully superseded; only this one is imported anywhere. |
| `ui_combat_animator.py` | Combat animation sequencing |
| `ui_constants.py` | Shared UI colors, fonts, layout constants |
| `ui_panel.py` | Base `Panel` class used by menu/HUD widgets |
| `ui_sfx.py` | Sound effect playback |
| `ui_logger.py` | Thin wrapper over stdlib `logging` for consistent debug-log formatting; entirely private functions (`_setup`, `_ilog`) — not meant to be imported directly, exists to standardize log calls elsewhere |

⚠️ **Historical note:** two earlier draft versions of the gameplay loop
(`tactics_mode_LEGACY_updated.py`, `tactics_mode_LEGACY_complete.py`) used
to sit alongside `tactics_mode.py` with no in-code indication of which was
canonical. Resolved: both were verified to have zero importers anywhere
and every fix they contained already merged into `tactics_mode.py`, then
archived to `archive/legacy_code/` (see its README for the verification).
`tactics_mode.py` is the sole, current gameplay loop.

---

## ⚠️ Historical: Previously-Parallel/Duplicate Modules (Now Resolved)

Two module pairs used to implement overlapping functionality independently
with no indication of which was canonical. Both are now resolved — kept
here so the reasoning isn't lost, not as an open question anymore.

### `rest_day.py` vs `rest_system.py`

Both implemented between-chapter activities (shop, forge/repair equipment,
support conversations, healing), neither imported by any other module.
**Resolved:** neither was picked as "the" canonical one — both remain
unimported. Instead, `base_camp.py` (promotions/equipment/bonds) and
`shop.py` (buying items with gold) were written fresh directly against
the real underlying data (`promotion.py`, `items.get_shop_inventory()`,
`support_conversations.py`), because both `rest_day.py` and
`rest_system.py` turned out to have real correctness bugs if reused as-is
(`rest_day.py`'s support-tier scale didn't match
`support_conversations.py`'s actual 3-rank system; neither module's
"buy"/"equip" methods ever actually touched a real `Unit.inventory`, just
a gold ledger). See `BASE_CAMP_DESIGN.md` and `shop.py`'s module docstring
for the full reasoning. `rest_day.py`/`rest_system.py` remain as
historical/dead code; a future "training" or "forge" feature could still
mine them for ideas, but should not import them directly given the bugs
above.

### `ChapterMap` (two independent definitions)

See `map_engine.py` section above — `maps.py` and `map_engine.py` each define a distinct class named `ChapterMap`. Not true duplicates (they hold different data), but the name collision is a real footgun; always import explicitly and never assume which one a bare `ChapterMap` reference means without checking the import line. (This one is a genuine, still-live design footgun, not a resolved historical note like the pair above.)

---

## Common Patterns

### Pattern 1: Iterate All Characters

```python
from character_roster import CHARACTER_ROSTER

for uid, char_data in CHARACTER_ROSTER.items():
    print(f"{char_data['name']} (UID {uid}): {char_data['unit_class']}")
```

### Pattern 2: Find Character by Name

```python
from character_roster import CHARACTER_ROSTER

def find_character_by_name(name):
    for uid, char in CHARACTER_ROSTER.items():
        if char["name"].lower() == name.lower():
            return uid, char
    return None, None

uid, elena = find_character_by_name("Elena")
if elena:
    print(f"Found Elena: UID {uid}")
```

### Pattern 3: Create a Test Unit

```python
from units import Unit

def create_test_unit(name="TestUnit", level=1, unit_class="Cavalier"):
    return Unit(
        uid=999,
        name=name,
        unit_class=unit_class,
        team="player",
        x=0, y=0,
        level=level,
        hp=20, max_hp=20,
        strength=8, magic=5, skill=7, speed=8, luck=7, defence=7, resistance=5,
    )

test_unit = create_test_unit("Elena", level=5, unit_class="Cavalier")
```

### Pattern 4: Save and Load Game

```python
from save_state import SaveState
from units import Unit

# Create and save
save = SaveState()
save.chapter = 2
save.turn = 10
save.roster = [create_test_unit(), ...]
save.save(slot=0)

# Load
loaded = SaveState.load(slot=0)
if loaded:
    print(f"Loaded Chapter {loaded.chapter} with {len(loaded.roster)} units")
```

---

## Type Hints Reference

Common types used throughout the code:

```python
from typing import Optional, List, Dict

# Optional: Value might be None
loaded_save: Optional[SaveState] = SaveState.load(slot=0)

# List: Array of items
roster: List[Unit] = []

# Dict: Key-value pairs
stats: Dict[str, int] = {"strength": 10, "magic": 5}

# Union: Either type (Python 3.10+)
value: int | str = 42  # or "hello"
```

---

This reference covers the most-used APIs. For complete method signatures and less-common features, check the source code or run:

```bash
python3 -c "from module_name import ClassName; help(ClassName)"
```

Last updated: July 25, 2026 (expanded for Gap #8)
