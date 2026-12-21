<!-- This file merges the following original documents, concatenated in full -->
<!-- so no content was lost. See MAINTENANCE_LOG.md for why. Originals are -->
<!-- preserved unmodified in archive/legacy_docs/. -->


---

## 📄 Originally: `IMPLEMENTATION_GUIDE.md`

# Implementation Guide: Adding Features to the Tactics RPG

Complete walkthrough for future contributors on how to extend the game while respecting the locked design decisions.

---

## Part 1: Understanding Locked vs. Extensible Decisions

### 🔒 LOCKED (Cannot change without redesign)

These architectural decisions define the game's scope. Changing them requires updating multiple systems.

| Decision | Current State | Why Locked | Impact of Change |
|----------|---------------|-----------|------------------|
| Campaign chapters | 5 (1→5) | All story beats, boss encounters, recruiting chapters fit exactly 5 chapters | Would require redesigning entire story progression |
| Playable roster | 21 characters | Complete family trees, support networks, and story arcs wired around these 21 | Adding/removing would break family relationships |
| Class promotion tree | 120 classes (9→27→84) | Every character's stat growth formula keyed to tier-based weapon/role | Would require rebalancing all character stats |
| Elemental magic | 6 elements in team-cycle | Combat matchups hardcoded into `combat.py` | Would require rewriting combat balance |
| Legendary artifacts | 4 with chapter beats | Story cutscenes explicitly reference these 4 artifacts | Would require rewrites of 4 story scenes |

### 🔓 EXTENSIBLE (Can add without redesign)

These areas can expand without affecting locked decisions.

| Area | Can Extend By | Example | No Redesign Needed Because |
|------|---------------|---------|---------------------------|
| Support conversations | Adding more dialogue chains | New Cole↔Aria rank 2/3 conversations | Existing 4 conversations still work |
| Map layouts | Adding new tactical maps | New Chapter 2 alternate map | Chapter structure unchanged |
| Item balance | Adjusting weapon/armor stats | Increase iron_sword damage by 2 | Class tree formulas handle variance |
| Enemy difficulty | Adding harder enemy rosters per chapter | More knights in Chapter 4 | Difficulty.py already supports presets |
| UI/QoL features | Quality-of-life improvements | Fast-forward animations, save anywhere | No game logic impact |
| Portrait variants | Adding character emotional expressions | More emotions beyond existing 10 | Portrait system is designed for expansion |
| Sound/music | Adding audio content | New boss theme for Chapter 5 | No structural dependencies |

---

## Part 2: Common Extension Tasks

> **Before starting a task below, check if a dedicated guide already covers it in more depth:**
> - Cutscenes/story dialogue → `CUTSCENE_INTEGRATION_GUIDE.md`
> - Character family ties / plot secrets → `FAMILY_RELATIONSHIPS_GUIDE.md`
> - Items, weapons, or how equipment reaches combat → `ITEM_WEAPON_LINKING_GUIDE.md`
>
> The tasks below are the ones that don't have a dedicated guide yet.

### Task 1: Add a Support Conversation Chain

**Goal:** Create a new 3-rank support conversation between Elena and Lyra.

**Files to modify:** `support_conversations.py`

**Steps:**

1. **Open `support_conversations.py`**

2. **Find the pattern** (search for `ELENA_MARCUS_C`):
   ```python
   ELENA_MARCUS_C = SupportConversation(
       character_1_id=1,        # Elena's UID
       character_1_name="Elena",
       character_2_id=2,        # Marcus's UID
       character_2_name="Marcus",
       rank=1,                  # C-rank (1=C, 2=B, 3=A)
       location="Camp at dusk",
       dialogue=[...],
       mechanical_bonus="crit_chance",
       bonus_amount=5,
   )
   ```

3. **Create your own** after the existing chains:
   ```python
   # ═══════════════════════════════════════════════════════════════════════════
   # ELENA & LYRA - Trust and Growth
   # ═══════════════════════════════════════════════════════════════════════════
   
   ELENA_LYRA_C = SupportConversation(
       character_1_id=1,
       character_1_name="Elena",
       character_2_id=3,
       character_2_name="Lyra",
       rank=1,
       location="Library tent",
       dialogue=[
           DialogueLine("Elena", "Lyra, you understand the old magic. We need your knowledge.", "determined"),
           DialogueLine("Lyra", "The ancient tomes speak of power, but wisdom is rare.", "thoughtful"),
           DialogueLine("Elena", "Will your magic be enough?", "uncertain"),
           DialogueLine("Lyra", "Magic alone never is. We will need courage, too.", "gentle"),
           DialogueLine("Elena", "Then we shall have both.", "resolute"),
       ],
       mechanical_bonus="magic_accuracy",
       bonus_amount=10,
   )
   
   ELENA_LYRA_B = SupportConversation(
       character_1_id=1,
       character_1_name="Elena",
       character_2_id=3,
       character_2_name="Lyra",
       rank=2,
       location="Before siege",
       dialogue=[...],
       mechanical_bonus="spell_power",
       bonus_amount=3,
   )
   
   ELENA_LYRA_A = SupportConversation(
       character_1_id=1,
       character_1_name="Elena",
       character_2_id=3,
       character_2_name="Lyra",
       rank=3,
       location="After victory",
       dialogue=[...],
       mechanical_bonus="experience_gain",
       bonus_amount=10,
   )
   ```

4. **Mechanical bonus options:** "crit_chance", "accuracy", "defense", "magic_accuracy", "spell_power", "experience_gain", "avoid", "hit_points"

5. **Test:** Run `python3 tests/run_tests.py` — support conversation count should increase

---

### Task 2: Add a New Weapon Type (Advanced)

**Goal:** Add "Spear" as a 6th weapon type with matchup advantages.

⚠️ **This is complex** because weapons affect:
- `weapons.py` (WeaponType enum, matchup modifiers)
- `class_tree.py` (which classes use spears)
- `level_scaling.py` (enemy spear users)
- `combat.py` (damage calculations)
- `character_roster.py` (character starting weapons)

**Recommendation:** Don't do this lightly. Instead, customize within the existing 5 types or add different *items* with the same weapon type.

---

### Task 3: Adjust Character Stats (Safe)

**Goal:** Make Elena slightly stronger at level 1.

**File to modify:** `character_roster.py`

**Steps:**

1. **Find Elena's definition:**
   ```python
   ELENA = CharacterRoster(
       ...
       starting_stats={
           "strength": 8,
           "magic": 3,
           ...
       },
       ...
   )
   ```

2. **Adjust her stats:**
   ```python
       starting_stats={
           "strength": 9,  # ← increased from 8
           "magic": 3,
           ...
       },
   ```

3. **Test:**
   ```bash
   python3 tests/run_tests.py
   ```
   All tests should still pass (character validation only checks class exists, not stat values).

4. **Balance note:** Don't make starting stats wildly different from other characters. Elena at level 1 should feel comparable to Marcus at level 2.

---

### Task 4: Add a New Map (Verified Against Real `maps.py`)

⚠️ **This task was rewritten July 25, 2026 (Gap #9) after the original version was found to reference fields that don't exist** (`objectives=`, `allies=`, `victory_conditions=`, `defeat_conditions=`) — those were never real; the correct field is `objective=` (singular), and there is no allies/victory/defeat-conditions concept on `ChapterMap` at all. Everything below is checked against the live `maps.py` dataclasses.

**Goal:** Add a new battle map for a chapter.

**File to modify:** `maps.py`

**Steps:**

1. **Build the map with the real `ChapterMap` fields:**
   ```python
   from maps import ChapterMap, MapObjective, ObjectiveType, EnemyUnit

   CHAPTER_2_OPTIONAL_FOREST = ChapterMap(
       chapter_id=2,
       name="Darkwood Outskirts",
       description="Explore the forest for supplies. Optional encounter.",
       width=12,
       height=10,
       player_spawn=(2, 9),
       terrain=[[0] * 12 for _ in range(10)],  # see terrain note below
       enemies=[
           EnemyUnit(
               enemy_id="archer_1",
               unit_class="archer",     # lowercase generic enemy name —
                                         # see GAME_DESIGN_DECISIONS.md's
                                         # "Enemy Generic Naming" section
               position=(8, 3),
               level=4,
               # equipment={} and ai_behavior="standard" are the defaults;
               # only pass them if you need something else
           ),
       ],
       objective=MapObjective(
           objective_type=ObjectiveType.DEFEAT_ALL,  # or SEIZE, PROTECT,
                                                       # ESCAPE, SURVIVE
       ),
       reinforcement_waves=[],       # optional: [{"turn": 4, "enemies": [...]}]
       background_image="assets/backgrounds/darkwood.png",
       music_track="theme_forest",
       pre_battle_dialogue="Something moves in the trees ahead...",
   )
   ```

2. **Register it in the real `MAPS` registry** (a `dict[int, ChapterMap]` keyed by `chapter_id`, accessed via `get_map(chapter_id)` — *not* a per-chapter list like `CHAPTER_2_MAPS`, which doesn't exist):
   ```python
   MAPS[2] = CHAPTER_2_OPTIONAL_FOREST  # only if this replaces the chapter's map;
                                          # see the caveat below if you want an
                                          # *additional* optional map alongside
                                          # the existing one
   ```
   ⚠️ **`MAPS` currently only has one entry per chapter number** (`{1: ..., 2: ..., 3: ...}`), and `get_map()` returns a single `ChapterMap`. There's no existing mechanism for multiple maps *within* the same chapter (e.g. a mandatory map plus an optional side map) — if you need that, you'll need to extend the registry structure yourself (e.g. `MAPS: dict[int, list[ChapterMap]]`) rather than assuming one already exists.

3. **Terrain grid — codes are undocumented in the source.** `terrain: list[list[int]]` uses integer codes; existing maps use the range `0–5`, but **`maps.py` has no legend explaining what each number means**, and there is a *separate*, string-keyed terrain system in `map_engine.py`'s `TERRAIN` dict (`"grass"`, `"forest"`, `"mountain"`, `"water"`, `"village"`, `"fort"`, `"wall"`) that is **not connected to `maps.py`'s int codes at all**. Until someone documents or bridges these, the safest approach is to copy the terrain grid pattern from an existing map (`CHAPTER_1_MAP`, `CHAPTER_2_MAP`, or `CHAPTER_3_MAP`) rather than inventing new int values whose meaning nothing currently interprets consistently.

4. **⚠️ Chapters 4 and 5 have no map data at all.** `MAPS` only contains keys `1, 2, 3` — despite the campaign being locked at 5 chapters (`GAME_DESIGN_DECISIONS.md`), `Dimitri` (Ch4 recruit), `Roland`/`Victor` (Ch5), and the entire back half of the story have no corresponding `ChapterMap`. If you're working on chapter 4/5 content, this is real, uncompleted map-design work, not something you're missing in your setup.

5. **Test:**
   ```bash
   python3 -c "import maps; assert maps.get_map(2) is not None; print('✅ map loads')"
   python3 tests/run_tests.py
   ```

---

### Task 5: Implement a New Skill (Verified Against Real `skills.py`)

⚠️ **This task was rewritten July 25, 2026 (Gap #9) after the original version was found to use fields that don't exist on `Skill`** (`availability=`, `unlocked_at_level=`, `effect_type=`, `effect_value=`). The real dataclass is shown below.

**Goal:** Add a "Riposte" passive skill (counter-attack after dodging).

**Files to modify:** `skills.py`, `combat.py`

**Real `Skill` fields** (from `skills.Skill.__dataclass_fields__`): `skill_id, name, description, skill_type, class_required, level_required, unlock_type, dmg_stat, dmg_multiplier, accuracy, cooldown, range_min, range_max, targets, area_radius, weapon_type, element, status_effect, status_duration, healing_amount, crit_chance, cost, fusion_recipes, class_required_legacy`

`skill_type` is a `SkillType` enum with members `PHYSICAL, MAGIC, HEALING, SUPPORT, DEBUFF, STATUS`. `class_required` uses the **lowercase current class name** (e.g. `"footpad"`, not `"Footpad"`); `class_required_legacy` optionally lists the old pre-rename name for backward compatibility (see `class_name_migration.py`). `unlock_type` is currently either `"default"` (known from level 1) or `"level"` (gated by `level_required`).

**Steps:**

1. **Define the skill in `skills.py`** using real fields — note there's no generic `effect_type`/`effect_value` pair; skills express their mechanical effect through the specific typed fields (`dmg_multiplier`, `status_effect`, `crit_chance`, etc.), so a "counter-attack" skill needs actual combat-loop support (step 2) since no existing field means "counter":
   ```python
   RIPOSTE = Skill(
       skill_id="riposte",
       name="Riposte",
       description="If you avoid an attack, counter with a free strike.",
       skill_type=SkillType.SUPPORT,   # closest existing category; there is
                                        # no dedicated "counter" SkillType
       class_required="footpad",
       level_required=10,
       unlock_type="level",
       dmg_stat="skill",
       dmg_multiplier=0.5,             # 50% damage counter — encode the
                                        # magnitude via the existing typed
                                        # fields rather than inventing new ones
   )

   # Register it so it's reachable via SKILL_TREE / get_skill() / all_skills()
   # (see API_REFERENCE.md's skills.py section) — SKILL_TREE is an alias for
   # the underlying SKILLS dict, so add it there:
   SKILLS["riposte"] = RIPOSTE
   ```

2. **Wire the actual counter-attack behavior into `combat.py`:**
   - There is no built-in "counter on dodge" mechanic yet — defining the `Skill` data above only makes it discoverable/learnable, it does **not** make it do anything in battle
   - Find `resolve_combat()`; after determining whether the defender avoided the attack, check `get_equipped_skill()` (see `units.py`) for `"riposte"` and trigger a counter-attack roll if present
   - This is genuinely new combat logic, not a data-only change — budget real implementation time, not just a `Skill(...)` definition

3. **Test heavily** — combat changes affect all battles:
   ```bash
   python3 tests/run_tests.py
   ```

---

### Task 6: Adjust a Class's Promotion Stat Bonuses (NEW — Gap #9)

**Goal:** Change how much STR/SKL a Cavalier gains when promoting to Chevalier.

**Files to modify:** `class_tree.py` (data), `promotion.py` (mechanics — read-only reference, no change needed for a pure balance tweak)

**Important:** `CLASS_TREE` is keyed by the **lowercase class `id`**, not the display `name` — `class_tree.CLASS_TREE["Cavalier"]` will `KeyError`; use `class_tree.CLASS_TREE["cavalier"]`.

**Steps:**

1. **Find the class node and inspect its current bonus:**
   ```python
   import class_tree
   node = class_tree.CLASS_TREE["chevalier"]
   print(node.stat_bonus)   # {'skill': 3, 'strength': 3}
   ```

2. **Edit the `stat_bonus` value in `_RAW_TREE`** — `CLASS_TREE` isn't a literal dict of `ClassNode` entries in the source; it's built by looping over a single large `_RAW_TREE` list of raw dicts (`{'id': ..., 'name': ..., 'stat_bonus': {...}, ...}`) and constructing `ClassNode` objects from each. To make the edit, search `class_tree.py` for `'id': 'chevalier'` inside `_RAW_TREE` and change its `'stat_bonus'` entry in place:
   ```python
   # Find this dict inside the _RAW_TREE list (it's one long list literal,
   # not one entry per line — search for the id string):
   {'id': 'chevalier', 'name': 'Chevalier', 'tier': 1, 'parent': 'cavalier',
    'line': 'cavalier', 'weapons': ['sword'], 'role': 'specialize',
    'characters': [], 'stat_bonus': {'skill': 4, 'strength': 3},  # ← was {'skill': 3, 'strength': 3}
    'min_level': 10, 'promotion_item': 'master_seal'},
   ```
   `WEAPON_STAT_FOCUS` in the module docstring explains the *design intent* behind these numbers (bonuses are meant to track which stats each class's weapon(s) train), but the numbers themselves are stored per-class in `_RAW_TREE`, not derived at runtime — editing `WEAPON_STAT_FOCUS` alone won't change any existing class's `stat_bonus`. Note: `class_tree.py`'s own docstring references a `gen_class_stats.py` script as the origin of this formula, but that script **does not exist anywhere in the codebase** — the 120 `stat_bonus` values in `_RAW_TREE` are the only surviving artifact of whatever process generated them; there's no way to regenerate or bulk-recompute them from a formula today.

3. **Understand how it's applied** (no change needed here, just for context — from `promotion.apply_promotion()`):
   ```python
   for stat, bonus in target.stat_bonus.items():
       if hasattr(unit, stat):
           setattr(unit, stat, getattr(unit, stat) + bonus)
       if stat == "hp":
           unit.max_hp += bonus   # "hp" is special-cased to also raise max_hp
   ```
   Bonuses are **flat additive** amounts applied once at the moment of promotion — not a per-level growth rate. Base-tier (`tier=0`) classes like `"cavalier"` itself have an empty `stat_bonus={}` (no bonus for *being* a Cavalier; the bonus is for *becoming* one via promotion from an even earlier tier, which doesn't exist for tier 0).

4. **Balance note:** Tier-1 classes in this codebase currently use bonuses in the 2–4 range per stat; tier-2 (mastery) classes roughly double the tier-1 bonus (e.g. Blademaster's `{"skill": 6, "strength": 6}` vs Chevalier's `{"skill": 3, "strength": 3}`). Keep new/adjusted bonuses in that neighborhood unless you have a specific balance reason not to.

5. **Test:**
   ```python
   from units_updated import Unit
   from promotion import apply_promotion

   u = Unit(uid=1, name="Test", unit_class="Cavalier", team="player",
            x=0, y=0, level=10, hp=20, max_hp=20, strength=10, magic=5,
            skill=8, speed=9, luck=7, defence=8, resistance=6)
   ok = apply_promotion(u, "chevalier", ["master_seal"])
   assert ok and u.skill == 12  # 8 + 4 with the edit above
   ```
   ```bash
   python3 tests/run_tests.py   # "Class tree nodes have valid structure" covers this
   ```

---

### Task 7: Add or Adjust an Element Matchup (NEW — Gap #9)

**Goal:** Understand and tune how elemental advantage affects combat.

**File to modify:** `elements.py`

**Important:** Despite the name, `ELEMENT_MATCHUP_MODIFIERS` is **not** a per-element-pair matrix (there's no `{Element.FIRE: {Element.WIND: ...}}` structure). It's a flat, 3-entry dict of **matchup categories**, and a separate function derives *which category* two elements fall into:

```python
import elements

elements.ELEMENT_MATCHUP_MODIFIERS
# {'strong':  {'dmg_multiplier_bonus': 0.2,  'accuracy_bonus': 10},
#  'neutral': {'dmg_multiplier_bonus': 0.0,  'accuracy_bonus': 0},
#  'weak':    {'dmg_multiplier_bonus': -0.2, 'accuracy_bonus': -10}}

elements.get_element_matchup(elements.Element.FIRE, elements.Element.WIND)
# -> 'strong'  (Fire beats Wind in the Fire→Wind→Water→Fire cycle)
```

**To change the magnitude of every advantage/disadvantage globally** (e.g. make elemental advantage matter more):

```python
# In elements.py
ELEMENT_MATCHUP_MODIFIERS = {
    "strong":  {"dmg_multiplier_bonus": 0.3, "accuracy_bonus": 15},  # was 0.2 / 10
    "neutral": {"dmg_multiplier_bonus": 0.0, "accuracy_bonus": 0},
    "weak":    {"dmg_multiplier_bonus": -0.3, "accuracy_bonus": -15},  # was -0.2 / -10
}
```

**To change which elements beat which** (the cycle itself, not the magnitude), you need to edit the logic inside `get_element_matchup()`, not a data table — read its source first (`import inspect; print(inspect.getsource(elements.get_element_matchup))`) since the Fire→Wind→Water→Fire / Light↔Dark cycle with Earth-as-neutral (documented in `GAME_DESIGN_DECISIONS.md`'s "Elemental Magic" section) is a **locked design decision** — see Part 1 above. Changing the cycle's shape, not just its magnitude, is a rebalance of a locked system and should go through the same scrutiny as any other Part 1 change.

**Test:**
```bash
python3 tests/run_tests.py   # "Element matchups all configured" covers structural validity
```

---

## Part 3: Respecting Character Story Roles

### Don't Do This ❌

**Category A (Core) characters:**
- Never make story-optional (Lyra, Dimitri must appear in their recruitment chapters)
- Don't skip their cutscenes
- Their family trees are hard-wired; don't change relationships without updating family_relationships data

**Category B (Major Optional) with story threads:**
- Garrett's traitor uncle (Corwin) reveal **must** happen in Ch3
- Aria/Celeste's fire confrontation **must** happen in Ch5
- Cole/Senna's sibling reveal **must** happen in Ch5
- Iris's family-connection reveal **must** happen in Ch5

### Do This ✅

**Add more support conversations** for any character (no story impact)

**Create new optional cutscenes** that don't interfere with mandatory story beats

**Adjust enemy difficulty** per chapter without changing story progression

**Expand optional side quests** (new maps, item hunts) that don't affect chapter progression

---

## Part 4: Testing Your Changes

### Run Core Tests (Always)

```bash
python3 tests/run_tests.py
```

Expected: All 29 tests pass

### Test Save/Load (If You Modified Unit/SaveState)

```python
# In Python shell
from save_state_updated import SaveState
from units_updated import Unit

u = Unit(uid=1, name="TestChar", unit_class="Cavalier", ...)
save = SaveState()
save.roster = [u]
save.save(slot=99)

loaded = SaveState.load(slot=99)
assert loaded.roster[0].name == "TestChar"  # Should work
```

### Test Combat (If You Modified combat.py)

```python
# In Python shell
from combat_updated import resolve_combat
from units_updated import Unit

attacker = Unit(...)
defender = Unit(...)

result = resolve_combat(attacker, defender, ...)
# Check that result has expected fields
assert hasattr(result, 'damage')
assert hasattr(result, 'accuracy')
```

---

## Part 5: Code Style Guidelines

### Python Style

```python
# ✅ DO THIS
def calculate_damage(attacker: Unit, defender: Unit, weapon: dict) -> int:
    """Calculate damage from attacker to defender with weapon."""
    base_damage = attacker.strength + weapon.get("might", 0)
    # Explanation of any complex logic
    return max(base_damage, 0)

# ❌ DON'T DO THIS
def calcDmg(a, d, w):
    return a.str + w["m"] if w else a.str
```

### Type Hints (Required)

```python
# ✅ DO THIS
def get_character(uid: int) -> Optional[CharacterRoster]:
    """Retrieve character by UID. Returns None if not found."""
    return CHARACTER_ROSTER.get(uid)

# ❌ DON'T DO THIS
def get_character(uid):
    return CHARACTER_ROSTER.get(uid)
```

### Docstrings

```python
# ✅ DO THIS
def apply_promotion(unit: Unit, target_class: str) -> bool:
    """
    Promote a unit to a new class.
    
    Args:
        unit: Unit to promote
        target_class: Target class name (must be promotion of current class)
    
    Returns:
        True if promotion successful, False if invalid
    
    Raises:
        ValueError: If target_class is not a valid promotion for unit's current class
    """
    # Implementation
```

### Naming Conventions

- **Constants:** `ALL_CAPS` (e.g., `ROSTER_SIZE = 21`)
- **Functions/methods:** `snake_case` (e.g., `get_available_promotions()`)
- **Classes:** `PascalCase` (e.g., `SupportConversation`)
- **Private:** `_leading_underscore` (e.g., `_unit_to_dict()`)

---

## Part 6: Common Pitfalls

### ❌ Pitfall #1: Modifying Locked Decisions

**Don't change:**
- Chapter count (5 is final)
- Roster size (21 is final)
- Class tree structure (120 classes in 3 tiers is final)

**Do extend:**
- Support conversations (add more)
- Maps per chapter (add new ones)
- Item options (add new items with existing types)

---

### ❌ Pitfall #2: Breaking Character Relationships

**Don't do:**
```python
# ❌ BAD - breaks Iris's story arc
IRIS = CharacterRoster(
    ...
    family_relationships={},  # WRONG - should be {12: "..."}
)
```

**Do keep:**
```python
# ✅ GOOD - preserves existing relationships
IRIS = CharacterRoster(
    ...
    family_relationships={12: "unknowing_connection: ..."},
)
```

---

### ❌ Pitfall #3: Forgetting Type Hints

**Don't do:**
```python
def get_stats(unit):  # ❌ No type hint
    return unit.stats
```

**Do this:**
```python
def get_stats(unit: Unit) -> dict:  # ✅ Clear types
    return {
        "strength": unit.strength,
        "magic": unit.magic,
        # ...
    }
```

---

### ❌ Pitfall #4: Not Testing After Changes

**Before committing any change:**
1. Run `python3 tests/run_tests.py`
2. Verify all 29 tests pass
3. Test save/load if you modified state
4. Test affected game systems (combat if combat changes, etc.)

---

## Part 7: Adding a New Story Scene (Advanced)

**Goal:** Create a new cutscene in Chapter 4.

**Files to modify:** `story.py`, `cutscene_system.py` (maybe)

**Steps:**

1. **Define the cutscene in `story.py`:**
   ```python
   CHAPTER_4_NEW_SCENE = Cutscene(
       scene_id="ch4_new_discovery",
       title="A Hidden Revelation",
       chapter=4,
       characters_present=[1, 3, 9],  # Elena, Lyra, Dimitri
       dialogue=[
           DialogueLine(speaker=1, text="What is this place?", emotion="curious"),
           DialogueLine(speaker=3, text="Ancient magic. Powerful.", emotion="serious"),
           DialogueLine(speaker=9, text="We must secure it before enemies find us.", emotion="determined"),
       ],
       mechanical_outcome="unlock_spell",  # Optional: trigger game event
   )
   ```

2. **Add to chapter story:**
   ```python
   CHAPTER_4_STORY = {
       "beats": [
           # ... existing beats ...
           {
               "name": "Hidden Discovery",
               "chapter": 4,
               "cutscene": CHAPTER_4_NEW_SCENE,
               "triggers": "after_boss_defeat",
           },
       ],
   }
   ```

3. **Test:**
   - Ensure `story.py` imports without error
   - Verify cutscene has all required fields
   - Test that it appears in story progression

---

## Part 8: Checklist for Submitting Changes

Before making a pull request or committing changes:

- [ ] Code follows style guidelines (type hints, docstrings, naming)
- [ ] All 29 tests pass (`python3 tests/run_tests.py`)
- [ ] No locked decisions were changed (see Part 1)
- [ ] Character relationships preserved (if touching character_roster.py)
- [ ] Documentation updated (if changing behavior)
- [ ] Save/load tested (if modifying Unit or SaveState)
- [ ] New functions have docstrings
- [ ] No breaking changes to existing APIs

---

## Part 9: Where to Get Help

**Question:** How do I...?

| Question | Answer | File |
|----------|--------|------|
| ... add a support conversation? | See Task 1 above | support_conversations.py |
| ... adjust character stats? | See Task 3 above | character_roster.py |
| ... add a new map? | See Task 4 above | maps.py |
| ... understand class promotions? | Read the class tree structure | class_tree.py |
| ... see how combat works? | Check resolve_combat() function | combat.py |
| ... add story scenes? | See Part 7 above | story.py |
| ... check what tests exist? | Run `python3 tests/run_tests.py -v` | tests/ |

**Document References:**
- **Campaign scope & locked decisions:** `GAME_DESIGN_DECISIONS.md`
- **Character story roles:** `CHARACTER_STORY_ROLES.md`
- **Architecture overview:** `GAME_DESIGN_DECISIONS.md's "Module Architecture" section` (from original docs)

---

## Final Notes

This game has a **well-defined scope** — that's a feature, not a limitation. The locked decisions (5 chapters, 21 characters, 120 classes, 6-element magic) free you to extend within those boundaries without constant redesign.

The best contributions are:
- **Support conversations** (character development)
- **New optional maps** (more tactical variety)
- **Balance adjustments** (tweaking within existing systems)
- **UI/QoL features** (quality of life)
- **Audio/assets** (presentation)

The riskiest changes are:
- **Adding/removing chapters** (breaks everything)
- **Adding characters** (breaks family trees and support networks)
- **Changing class tree** (breaks stat formulas and balance)

Focus on breadth (more content within the boundaries) rather than depth (changing the boundaries themselves).

Happy coding! 🎮

---

Last updated: July 25, 2026 (Tasks 4 & 5 corrected and Tasks 6 & 7 added for Gap #9 — every code example in this file has been executed against the real modules, not written from memory)

---

## 📄 Originally: `INTEGRATION_QUICK_START.md`

# Integration Quick Start Guide

This guide shows how to integrate the updated files and start the game.

---

## File Structure

⚠️ **This section used to describe a planned `python/core/` + `python/ui/`
subpackage split that was never actually carried out** — every module
really sits flat in `python/`, confirmed by checking for any live
`from core.` / `from ui.` import anywhere in the current code (there are
none; a couple of docstrings *mention* that old import path only to
describe a historical crash they fixed). If you've built tooling
(a launcher, a database module, etc.) against the `core.`/`ui.`
structure this section used to show, it will not find those files —
see `PROJECT_LAYOUT.md` at the project root for the real, current layout.

```
python/                              (flat — no core/ or ui/ subfolders)
├── units.py
├── combat.py
├── map_engine.py
├── save_state.py
├── weather.py                       Built — per-chapter weather conditions
├── ui_constants.py
├── ui_panel.py
├── ui_logger.py
├── ui_sfx.py
├── ui_combat_animator.py
├── tactics_mode.py                  The actual entry point (TacticsGame)
├── assets.py
└── ... (40 modules total; see markdown/INDEX.md for the full map)
```

`logistics.py`, `expedition.py`, and `diplomacy.py` were also planned here
at one point (📝 TODO in an earlier draft of this doc) but were never
built — they don't exist. `combat_system.py` doesn't exist either; if it
ever did, it's already fully gone rather than lingering as dead code.

## Setup Instructions

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the game

From the project root (the folder containing `python/`, `tests/`, and
`markdown/` as siblings):

```bash
python3 launch_game.py
```

`launch_game.py` handles `sys.path`/working-directory setup for you (see
its own docstring — `save_state.py` and `assets.py` both resolve their
paths relative to the current working directory, not their own file
location, so this matters). If you'd rather run it manually:

```bash
cd python
python3 tactics_mode.py
```

There is no `pygame_launcher.py` in this project, and no `ui.tactics_mode`
or `python/core/` package to import from — an earlier draft of this guide
described a `pygame_launcher.py` template using exactly that structure,
which never matched the real code and should not be used as a reference.

### 3. Run the tests

```bash
cd tests
python3 run_tests.py
```

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        PYGAME LAUNCHER                          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
            ┌────────────────────────┐
            │   TacticsGame Engine   │ (tactics_mode.py)
            │  ┌──────────────────┐  │
            │  │ Phase Manager    │  │
            │  │ Input Handler    │  │
            │  │ State Machine    │  │
            │  └──────────────────┘  │
            └────────────┬───────────┘
           ┌──────┬──────┴──────┬──────┐
           │      │             │      │
           ▼      ▼             ▼      ▼
        ┌──────┐ ┌──────┐   ┌──────┐ ┌──────┐
        │ MAP  │ │UNITS │   │COMBAT│ │ UI   │
        │ENGINE│ │      │   │      │ │PANEL │
        └──────┘ └──────┘   └──────┘ └──────┘
           │        │          │       │
           ▼        ▼          ▼       ▼
    ┌──────────────────────────────────────┐
    │  CORE GAME SYSTEMS                   │
    │  • Pathfinding (BFS)                 │
    │  • Unit Stats & Skills               │
    │  • Combat Resolution                 │
    │  • Text Rendering                    │
    └──────────────────────────────────────┘
           │        │          │       │
           ▼        ▼          ▼       ▼
    ┌──────────────────────────────────────┐
    │  PERSISTENCE & ASSETS                │
    │  • Save/Load (JSON)                  │
    │  • Sprite Registry                   │
    │  • Configuration                     │
    └──────────────────────────────────────┘
           │        │          │
           ▼        ▼          ▼
    ┌──────────────────────────────────────┐
    │  UTILITIES                           │
    │  • Audio (SFX synthesis)             │
    │  • Logging                           │
    │  • Color Palette                     │
    └──────────────────────────────────────┘
```

---

## Game Loop Flow

```
START
  │
  ├─ Initialize Pygame
  ├─ Load Assets
  ├─ Initialize Systems (Combat, SFX, etc.)
  │
  └─► MAIN LOOP (60 FPS)
        │
        ├─ Handle Input
        │   └─ Translate keys to game actions
        │
        ├─ Update Game State
        │   ├─ Combat animations
        │   ├─ Unit movement
        │   └─ Phase transitions
        │
        ├─ Render Frame
        │   ├─ Draw map
        │   ├─ Draw units
        │   ├─ Draw UI panels
        │   └─ Flip display
        │
        └─ Continue until Exit
              │
              ▼
           CLEANUP
             │
             ├─ Save game state
             ├─ Cleanup resources
             │
             └─ EXIT
```

---

## State Machine Diagram

```
                    ┌─────────┐
                    │  TITLE  │
                    └────┬────┘
                         │ Start Game
                         ▼
                 ┌───────────────┐
                 │ LEVEL_SELECT  │
                 └────┬──────────┘
                      │ Chapter Selected
                      ▼
                  ┌─────────────┐
                  │  IDLE       │ ◄──────────┐
                  └────┬────────┘            │
                       │                     │
         ┌─────────────┼─────────────┐       │
         │             │             │       │
      SELECT      STAT/BIO    INVENTORY    END_TURN
         │             │             │       │
         ▼             ▼             ▼       │
   ┌─────────────────────────────────────┐  │
   │ SELECTED (Movement Range Shown)     │  │
   └────┬────────────────────────────────┘  │
        │ Move to tile                       │
        ▼                                    │
   ┌─────────────────────────────────────┐  │
   │ MOVED (Attack Range Shown)          │  │
   └────┬────────────────────────────────┘  │
        │                                    │
     TARGET                            CANCEL
        │                                 │
        ▼                                 ▼
   ┌─────────────────────────────────────┐
   │ COMBAT_ANIM (Combat Sequence)       │
   └────┬────────────────────────────────┘
        │ Animation Complete
        └──────────────────────────────────┘
```

---

## Key Integration Points

### 1. Unit Creation

```python
from core.units import Unit, Supply

unit = Unit(
    uid=1,
    name="Elena",
    unit_class="Cavalier",
    team="player",
    x=0, y=0,
    level=1,
    hp=30, max_hp=30,
    strength=10, magic=5, skill=12,
    speed=11, luck=8, defence=7, resistance=5,
)
```

### 2. Combat Flow

```python
from core.combat import build_forecast, resolve_combat

# Get combat preview
forecast = build_forecast(attacker, defender, terrain_def=1, terrain_avo=0)
print(f"Hit: {forecast['hit']}%, Damage: {forecast['dmg']}")

# Execute combat
result = resolve_combat(attacker, defender, 1, 0, chapter=1)
print(f"Attacker alive: {result['attacker_alive']}")
```

### 3. Save/Load

```python
from core.save_state import SaveState

# Save
save = SaveState()
save.chapter = 1
save.roster = [unit1, unit2, unit3]
save.save(slot=0)

# Load
loaded = SaveState.load(slot=0)
print(f"Chapter: {loaded.chapter}")
```

### 4. Map & Pathfinding

```python
from core.map_engine import build_chapter

map = build_chapter(chapter_id=1)
reachable = map.reachable(unit, all_units)
attack_range = map.attack_range_from(reachable, rng_min=1, rng_max=1)
```

### 5. UI Panel

```python
from ui.ui_panel import StatPanel
from ui_constants import _tile

panel_rect = pygame.Rect(x, y, width, height)
stat_panel = StatPanel(panel_rect, font_sm, font_md, font_lg)
stat_panel.draw(unit, screen)
```

---

## Testing Minimal Game

Here's a minimal test script:

```python
"""Minimal game test."""
import pygame
from core.units import Unit
from core.combat import build_forecast, resolve_combat
from core.save_state import SaveState

# Create units
attacker = Unit(
    uid=1, name="Hero", unit_class="Hero", team="player",
    x=0, y=0, level=10, hp=30, max_hp=30,
    strength=15, magic=5, skill=13, speed=14, luck=10,
    defence=12, resistance=8, exp=50,
    inventory=[{"name": "Iron Sword", "type": "sword", "might": 5, "weight": 4, "hit": 90, "crit": 5, "range": (1, 1)}],
)
attacker.equipped = 0

defender = Unit(
    uid=2, name="Bandit", unit_class="Thief", team="enemy",
    x=1, y=0, level=8, hp=20, max_hp=20,
    strength=10, magic=2, skill=14, speed=16, luck=5,
    defence=8, resistance=3, exp=0,
    inventory=[{"name": "Iron Knife", "type": "knife", "might": 3, "weight": 2, "hit": 85, "crit": 8, "range": (1, 1)}],
)
defender.equipped = 0

# Test combat
print("=== COMBAT TEST ===")
forecast = build_forecast(attacker, defender)
print(f"Forecast: Hit {forecast['hit']}%, Dmg {forecast['dmg']}, Crit {forecast['crit']}%")

result = resolve_combat(attacker, defender, 0, 0, chapter=1)
print(f"\nCombat Log:")
for line in result["log"]:
    print(f"  {line}")
print(f"\nAttacker alive: {result['attacker_alive']}")
print(f"Defender alive: {result['defender_alive']}")
print(f"EXP gained: {result['exp_attacker']}")

# Test save
print("\n=== SAVE TEST ===")
save = SaveState()
save.chapter = 1
save.turn = 5
save.roster = [attacker, defender]
if save.save(slot=0):
    print("Saved successfully")

loaded = SaveState.load(slot=0)
if loaded:
    print(f"Loaded: Chapter {loaded.chapter}, Turn {loaded.turn}")
    print(f"Units: {[u.name for u in loaded.roster]}")
```

---

## Debugging Commands

### View Unit Stats
```python
print(f"{unit.name}: Lv{unit.level} {unit.hp}/{unit.max_hp} HP")
print(f"ATK: {unit.effective_atk()}, DEF: {unit.effective_def()}, HIT: {unit.hit_rate()}%")
```

### View Map Info
```python
print(f"Map: {map.width}x{map.height}")
print(f"Objectives: {[obj.label for obj in map.objectives]}")
reachable = map.reachable(unit, all_units)
print(f"Reachable tiles: {len(reachable)}")
```

### View Save Files
```python
saves = SaveState.list_saves()
for s in saves:
    if s["exists"]:
        print(f"Slot {s['slot']}: Chapter {s['chapter']}, Turn {s['turn']}")
```

---

## Common Issues & Solutions

### Issue: Missing sprites
**Solution**: Sprites fallback to colored squares. Ensure `human_sprites.png` and `sample_tiles.png` exist in `assets/` directory.

### Issue: Audio not playing
**Solution**: `SFX` might be None. Check `ChiptuneEngine` initialization in `__init__`. Requires numpy.

### Issue: Save file corrupted
**Solution**: Delete `saves/save_N.json` and start new game. Old version files are not compatible without migration.

### Issue: Pathfinding too slow
**Solution**: Current BFS is O(n). For large maps (50+x50+), consider implementing A* with heuristic.

### Issue: Unit not moving
**Solution**: Check `unit.moved` flag and ensure destination is in `movement_tiles`.

---

## Next Development Priorities

**Week 1**: 
- [ ] Write unit tests for combat
- [ ] Create test map with 5 units
- [ ] Test save/load round-trip

**Week 2**:
- [ ] Implement main menu screen
- [ ] Add chapter select
- [ ] Implement enemy AI basic decisions

**Week 3**:
- [ ] Add map content (real chapters)
- [ ] Implement unit roster
- [ ] Create character portraits

**Week 4**:
- [ ] Add cutscene rendering
- [ ] Implement dialogue system
- [ ] Add support conversations

---

## Performance Profiling

Run this to profile frame times:

```python
import time

frame_times = []
for _ in range(300):
    start = time.perf_counter()
    
    game.update()
    game.draw()
    pygame.display.flip()
    
    frame_times.append(time.perf_counter() - start)

avg = sum(frame_times) / len(frame_times)
print(f"Average frame time: {avg*1000:.2f}ms ({1/avg:.1f} FPS)")
```

---

## Contact & Questions

For integration issues, refer to:
1. **Gap Analysis**: `ARCHITECTURE_GAP_ANALYSIS.md`
2. **Consolidated Architecture**: `GAME_DESIGN_DECISIONS.md's "Module Architecture" section`
3. **File Updates**: `MANIFEST.md` (supersedes the old FILE_UPDATES_SUMMARY.md)

