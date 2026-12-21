# Gap Analysis: Implementation Review

Identified gaps and inconsistencies discovered during post-implementation audit.

---

## Critical Gaps (Block Functionality)

### ✅ Gap #1: Undocumented Support Conversation Storage — FIXED

**Issue:** Test suite references `ALL_SUPPORTS` but actual module stores conversations as individual constants.

**Fix Applied (July 20, 2026):**
- ✅ Added `get_all_supports()` function to support_conversations.py
- ✅ Added `ALL_SUPPORTS` list (populated at module load time)
- ✅ Documented access pattern for tests and contributors

**Changes:**
- `support_conversations.py`: Added 33 lines (function + ALL_SUPPORTS + docstring)
- No breaking changes to existing code
- Fully backward compatible

**Status:** COMPLETE ✅

---

### ✅ Gap #2: Skills Module Lacks Unified Skill Tree — FIXED

**Issue:** `skills.py` defines individual skills but no unified `SKILL_TREE` or central registry.

**Fix Applied (July 20, 2026):**
- ✅ Added `SKILL_TREE` alias pointing to existing `SKILLS` dict
- ✅ Added `all_skills()` function to return all skills as list
- ✅ Enhanced `get_skill()` function with detailed docstring
- ✅ Full documentation of skill lookup API

**Changes:**
- `skills.py`: Added 45 lines (SKILL_TREE alias, all_skills() function, enhanced docstrings)
- No breaking changes to existing code
- Fully backward compatible with all existing skill access patterns

**API for Contributors:**
```python
# Get single skill
skill = skills.get_skill("sword_slash")

# Get all skills
for skill in skills.all_skills():
    print(f"{skill.name} ({skill.skill_type.value})")

# Access unified registry
for skill_id, skill in skills.SKILL_TREE.items():
    print(f"{skill_id}: {skill.name}")
```

**Status:** COMPLETE ✅

---

### ✅ Gap #3: Difficulty Module Has Competing APIs — FIXED

**Issue:** Both `GameDifficulty` enum AND `DIFFICULTY_SETTINGS` dict create confusion about canonical API.

**Fix Applied (July 20, 2026):**
- ✅ Documented `GameDifficulty` as canonical API (primary)
- ✅ Documented `DIFFICULTY_SETTINGS` as historical (for backward compatibility)
- ✅ Enhanced `get_settings()` with comprehensive docstring
- ✅ Added `get_difficulty_settings` alias for clarity
- ✅ Added API documentation block at top of settings section

**Changes:**
- `difficulty.py`: Added 35 lines (API docs, enhanced get_settings docstring, alias function)
- No breaking changes to existing code
- Both APIs work identically, one is now clearly marked as canonical

**Canonical API for Contributors:**
```python
# Use GameDifficulty enum + get_settings() function
settings = difficulty.get_settings(difficulty.GameDifficulty.HARD)
# or use alias
settings = difficulty.get_difficulty_settings(difficulty.GameDifficulty.HARD)

# Do NOT use DIFFICULTY_SETTINGS dict directly (internal only)
```

**Status:** COMPLETE ✅

---

### ✅ Gap #4: Story/Cutscene Module Pygame Dependency — FIXED

**Issue:** cutscene_system.py transitively imports pygame through character_portrait, blocking testing without graphics library.

**Fix Applied (July 20, 2026):**
- ✅ Made character_portrait pygame import conditional (try/except)
- ✅ Added HAS_PYGAME flag for runtime detection
- ✅ Changed DialogueLine to use string defaults instead of enums
- ✅ Made CutscenePlayer portrait_manager optional (None if no pygame)
- ✅ Added lazy import helpers in DialogueLine for enum conversion
- ✅ Changed hardcoded enum values to string equivalents

**Changes:**
- `character_portrait.py`: Added 10 lines (conditional import + flag + mock fallback)
- `cutscene_system.py`: Added 50+ lines (lazy imports, helpers, string defaults, optional portrait_manager)

**What This Enables:**
- ✅ Core game logic can be tested without pygame installed
- ✅ Story/cutscene data structures importable by any module
- ✅ UI code (cutscene rendering) isolated from data definitions

**For Contributors:**
```python
# Core modules (no pygame needed):
from story import CHAPTER_1_STORY
from cutscene_system import DialogueLine, Cutscene

# UI modules (pygame required):
from character_portrait import PortraitManager  # Only import when rendering

# Dialogue uses strings, converts to enums only when rendering
dialogue = DialogueLine(
    speaker="Elena",
    text="Hello",
    portrait_type="half",     # String, not PortraitType.HALF
    emotion="determined"       # String, not PortraitEmotion.DETERMINED
)
```

**Status:** COMPLETE ✅

---

## Medium Priority Gaps (Incomplete Features)

### ✅ Gap #5: Cutscene System Missing Integration — FIXED

**Issue:** `cutscene_system.py` exists but undocumented how it connects to story progression.

**Fix Applied (July 20, 2026):**
- ✅ Created CUTSCENE_INTEGRATION_GUIDE.md (1000+ lines, comprehensive)
- ✅ Added 6 helper functions to cutscene_system.py
- ✅ Documented 5 trigger types with examples
- ✅ Provided step-by-step guide for creating cutscenes
- ✅ Documented story integration and playback flow
- ✅ Added Chapter 5 complete example

**Changes:**
- `cutscene_system.py`: +180 lines (helpers + docstrings)
- `CUTSCENE_INTEGRATION_GUIDE.md`: 1000+ lines (new file)

**API for Contributors:**
```python
get_cutscene(cutscene_id)
get_all_cutscenes()
get_cutscenes_for_chapter(chapter)
create_dialogue_line(...)           # With validation
create_scene(...)                   # With validation
create_cutscene(...)                # With validation
```

**Status:** COMPLETE ✅

---

### ✅ Gap #6: Family Relationships Partially Documented — FIXED

**Issue:** CHARACTER_STORY_ROLES.md documents story threads, but actual `family_relationships` data structure in `character_roster.py` was not explained, was not bidirectional, and was missing entirely for a documented thread (Cole/Senna).

**Investigation revealed a deeper issue than originally scoped:** there are actually **two separate family systems** — the narrative `family_relationships: dict[int, str]` in `character_roster.py`, and a structural `FamilyNode` dataclass in `units_updated.py` used only for save-state genealogy. Neither was documented, and they were never bridged.

**Data problems found and fixed:**
- Aria (id=3) → Celeste (id=13): existed, but Celeste had no reciprocal entry back
- Iris (id=11) → Victor (id=12): existed, but Victor had no reciprocal entry back
- Cole (id=10) ↔ Senna (id=15): documented in CHARACTER_STORY_ROLES.md as a sibling thread, but **zero entries existed for either character**

**Fix Applied (July 21, 2026):**
- ✅ Added reciprocal entries: Celeste→Aria, Victor→Iris
- ✅ Added new bidirectional entries: Cole↔Senna (intentionally asymmetric — Senna already recognizes Cole, he doesn't recognize her yet)
- ✅ Added 3 new helper functions to `character_roster.py`:
  - `get_family_connections(character_id)` — resolved, human-readable connection list
  - `validate_family_relationships()` — checks bidirectionality, dangling refs, self-refs, naming convention
  - `get_all_family_threads()` — deduplicated list of all family pairs in the roster
- ✅ Documented the `unknowing_connection:` / `known_connection:` naming convention
- ✅ Documented the off-roster NPC convention (e.g. Garrett's uncle Corwin, who isn't a playable character and therefore lives in `background`/`story.py`, not `family_relationships`)
- ✅ Documented the relationship (and lack of bridging) between the narrative system and the mechanical `FamilyNode` save-state system
- ✅ Added 2 new tests: `test_family_relationships_bidirectional`, `test_story_threads_have_family_links`

**Changes:**
- `character_roster.py`: +4 data fixes (Cole, Senna, Victor, Celeste), +~150 lines (3 helper functions + module-level documentation comment)
- `tests/run_tests.py`: +2 tests (test suite now 31 tests, up from 29)
- `FAMILY_RELATIONSHIPS_GUIDE.md`: new file, ~350 lines, 6 parts

**Validation:**
```python
>>> character_roster.validate_family_relationships()
[]   # No issues — fully bidirectional and consistent
```

**Status:** COMPLETE ✅ (test suite now 31/31 passing)

---

### ✅ Gap #7: No Item-to-Weapon Linking — FIXED

**Issue:** `items.py` and `weapons.py` had no documented or code-level connection to how equipment actually resolves in combat.

**Investigation revealed a deeper issue than originally scoped:** there are **three** separate weapon representations, not two — the typed `Weapon` catalog dataclass (`items.py`), the pure `WeaponType`/pentagon matchup system (`weapons.py`), and an untyped runtime "combat dict" that `Unit.inventory`/`combat_updated.py` actually read. Layers 1 and 2 were already linked (items.py imports `WeaponType`), but **layer 3 was never bridged to layer 1 at all** — a freshly spawned `Unit` would have an empty inventory and resolve as unarmed in combat.

**Real bug found and fixed:** `validate_item_weapon_links()` immediately caught that Dimitri's `starting_equipment["weapon"] = "steel_axe"` referenced an item that had never been defined — only `iron_axe` existed. Fixed by adding the missing `STEEL_AXE` item (stat-scaled to match `STEEL_SWORD`'s upgrade pattern over `IRON_SWORD`), matching Dimitri's Chapter 4 commander narrative role.

**Fix Applied (July 24, 2026):**
- ✅ Added `STEEL_AXE` to `items.py` (bug fix — was referenced but never defined)
- ✅ Added `DEFAULT_WEAPON_RANGE` lookup table (weapons never had a `range` field; combat requires one)
- ✅ Added 4 new bridge functions to `items.py`:
  - `weapon_to_combat_dict(weapon)` — catalog Weapon → runtime combat dict
  - `item_id_to_combat_dict(item_id)` — item_id string → runtime combat dict
  - `build_starting_inventory(character_id)` — full roster character → combat-ready inventory list
  - `validate_item_weapon_links()` — roster-wide consistency check
- ✅ Created `ITEM_WEAPON_LINKING_GUIDE.md` (~300 lines, 6 parts)
- ✅ Documented what's still NOT wired (unit-spawning integration) as explicit future work rather than leaving it silently undiscoverable
- ✅ Added 4 new tests (test suite now 34/34 passing, up from 31)

**Changes:**
- `items.py`: +1 bug fix (STEEL_AXE), +~180 lines (4 functions + range table + module comment)
- `tests/run_tests.py`: +4 tests
- `ITEM_WEAPON_LINKING_GUIDE.md`: new file, ~300 lines

**Validation:**
```python
>>> import items
>>> items.validate_item_weapon_links()
[]   # No issues — no dangling refs, all weapons convert cleanly
```

**Status:** COMPLETE ✅ (test suite now 34/34 passing)

---

## Documentation Gaps (Not Functional Issues)

### ✅ Gap #8: API_REFERENCE.md Doesn't Cover All Modules — FIXED

**Issue:** `API_REFERENCE.md` was missing coverage for `cutscene_system.py`, `enemy_ai.py`, `rest_day.py`, and others.

**Investigation revealed a much larger gap than originally scoped:** only 13 of 35 total `.py` modules had any coverage at all — 22 were completely undocumented, including 4 that had been actively modified by earlier gap fixes (`items.py`/#7, `skills.py`/#2, `difficulty.py`/#3, `cutscene_system.py`/#5) but never got their new public APIs written up.

**Two structural issues also surfaced** (documented, not silently "fixed" by picking a winner — that's a design decision outside doc-writing scope):
1. **`rest_day.py` vs `rest_system.py`** — two independent, never-imported-elsewhere modules implementing the same between-chapter feature with different names.
2. **`ChapterMap` name collision** — `maps.py` and `map_engine_updated.py` each define an unrelated class with the identical name.

**Fix Applied (July 25, 2026):**
- ✅ Added full API_REFERENCE.md sections for 9 modules: `items.py`, `skills.py`, `difficulty.py`, `cutscene_system.py`, `enemy_ai.py`, `class_name_migration.py`, `map_engine_updated.py`, `main_menu.py`, `character_portrait_registry.py`
- ✅ Added a "UI & Rendering Modules (pygame required)" summary table for the 10 remaining pygame-dependent modules
- ✅ Added a "⚠️ Known Parallel/Duplicate Modules" section flagging the `rest_day`/`rest_system` and `ChapterMap` issues
- ✅ Every new code example was executed against real modules before being committed — caught one real inaccuracy (`enemy_ai.get_ai_decision()`'s documented return type)
- ✅ Added `test_api_reference_covers_core_modules()` regression test so this can't silently reopen
- ✅ **Related fix found while validating the new test:** `tests/run_tests.py`'s `sys.path` setup only supported the full-source-tree layout, not the flat deliverable-zip layout — fixed to auto-detect both; also corrected `README.md`/`00_START_HERE.txt`, which previously implied the flat package could run tests standalone (it can't — it ships only the 10 changed files, not the ~25 unmodified ones)

**Changes:**
- `API_REFERENCE.md`: +~340 lines (9 sections + 1 table + 1 warning section)
- `tests/run_tests.py`: +1 test, dual-layout path resolution
- `README.md`, `00_START_HERE.txt`: corrected Quick Start claims

**Status:** COMPLETE ✅ (test suite now 35/35 passing)

---

### ✅ Gap #9: IMPLEMENTATION_GUIDE.md Missing Key Tasks — FIXED

**Issue:** Tasks not covered — "How do I fix a character's stat formula?", "How do I add a new element matchup?", "How do I create a new map from scratch?"

**Investigation revealed a more serious issue than "missing" tasks:** checking the *existing* tasks against real code found that 2 of the 5 original tasks (Task 4 "Add a New Map", Task 5 "Implement a New Skill") were **factually wrong**, not just incomplete — they referenced fields that don't exist on `ChapterMap` (`objectives=`, `allies=`, `victory_conditions=`, `defeat_conditions=`) and `Skill` (`availability=`, `unlocked_at_level=`, `effect_type=`, `effect_value=`), and guessed at a map-registration mechanism (`CHAPTER_2_MAPS` list) that doesn't exist — the real registry is `MAPS: dict[int, ChapterMap]` + `get_map()`.

**Additional real findings surfaced while writing accurate replacements:**
- `class_tree.CLASS_TREE` is keyed by lowercase `id` (`"chevalier"`), not display `name`
- `CLASS_TREE` is built from a `_RAW_TREE` list of raw dicts via a loop, not literal `ClassNode(...)` dict entries (my own first draft got this wrong too, and was corrected after checking source)
- `class_tree.py`'s docstring references a `gen_class_stats.py` generator script that **doesn't exist anywhere in the codebase**
- `ELEMENT_MATCHUP_MODIFIERS` is 3 flat categories (`strong`/`neutral`/`weak`), not a per-element-pair matrix
- **Chapters 4 and 5 have no map data at all** (`MAPS` only has keys 1, 2, 3) despite the campaign being locked at 5 chapters
- `maps.py`'s terrain grid uses undocumented int codes (0–5), completely disconnected from `map_engine_updated.py`'s separate string-keyed `TERRAIN` dict — another parallel-system finding in the same vein as Gaps #7/#8

**Fix Applied (July 25, 2026):**
- ✅ Rewrote Task 4 with correct `ChapterMap`/`MapObjective`/`EnemyUnit` fields and the real `MAPS`/`get_map()` registration pattern
- ✅ Rewrote Task 5 with the real 23-field `Skill` dataclass and clarified that data alone doesn't implement mechanical behavior
- ✅ Added Task 6: "Adjust a Class's Promotion Stat Bonuses" (`class_tree.py`, `promotion.py`)
- ✅ Added Task 7: "Add or Adjust an Element Matchup" (`elements.py`)
- ✅ Added cross-references to `CUTSCENE_INTEGRATION_GUIDE.md`, `FAMILY_RELATIONSHIPS_GUIDE.md`, `ITEM_WEAPON_LINKING_GUIDE.md` at the top of "Part 2: Common Extension Tasks"
- ✅ Every runnable code example executed against real modules before being committed — same discipline as Gap #8

**Changes:**
- `IMPLEMENTATION_GUIDE.md`: Task 4 rewritten (~55 lines), Task 5 rewritten (~45 lines), 2 new tasks added (~90 lines), cross-reference note added

**Status:** COMPLETE ✅ (no code changes needed — pure documentation-accuracy fix; test suite unchanged at 35/35)

---

### ✅ Gap #10: No Architecture Diagram — FIXED

**Issue:** `GAME_DESIGN_DECISIONS.md` explains decisions but has no visual map of how modules connect.

**Note:** the original placeholder diagram sketched for this gap (`story.py → cutscene_system.py → character_portrait.py`, `level_scaling.py → maps.py → combat_updated.py`, etc.) turned out to be **illustrative, not accurate** — a real import audit shows `story.py` and `level_scaling.py` don't actually import those modules at all. This is itself a small example of the exact problem this gap addresses: hand-drawn diagrams drift from reality.

**Investigation went significantly deeper than "draw a diagram":** building an accurate diagram meant extracting every real `import` — including lazy/function-local ones, not just top-of-file ones — across all 35 modules. That audit surfaced **7 lazy imports referencing a `core.` package that has never existed** in this flat file layout (the same root cause as the original Item #7b fix), hiding in code paths that never execute at module-import time.

**Most significant finding: a confirmed, reproducible crash in core gameplay.** `units_updated.py`'s `Unit.level_up()` does `from core.unit_classes import CLASS_GROWTHS` — no such data exists anywhere in the codebase. Any unit leveling up crashes with `ModuleNotFoundError`. Verified directly:
```python
>>> u.gain_exp(1000)
ModuleNotFoundError: No module named 'core'
```

**Fix Applied (July 25, 2026):**
- ✅ Added a verified 3-layer architecture diagram (Foundation / Core Logic / UI-Rendering) to `GAME_DESIGN_DECISIONS.md`, built from a scripted import audit rather than memory
- ✅ Documented the deliberate lazy-import pattern used to avoid circular dependencies (`character_roster.py`↔`class_tree.py`, `items.py`↔`character_roster.py`) so it isn't mistaken for a bug
- ✅ Fixed 4 of 7 broken `core.*`/`assets` lazy imports — safe, unambiguous renames matching the already-proven `core.X` → `X_updated`/`X_audited` convention:
  - `combat_updated.py`: `core.units` → `units_updated` (TYPE_CHECKING only)
  - `map_engine_updated.py`: `core.units` → `units_updated` (real runtime bug in `ChapterMap.reachable()`, confirmed crashing, confirmed fixed)
  - `ui_panel_updated.py`: `core.map_engine` → `map_engine_updated`
  - `tactics_mode_audited.py`, `_complete.py`, `_updated.py` (all 3): `assets` → `assets_audited`
- ✅ **Deliberately did NOT fix** the remaining 3 — `units_updated.py`'s `level_up()` (`CLASS_GROWTHS`) and two `CLASSES`-lookup references in `ui_combat_animator_audited.py`/`ui_panel_updated.py` — because no replacement data exists anywhere; inventing placeholder growth-rate numbers would fabricate real design content, the same discipline applied to not inventing Chapter 4/5 maps in Gap #9
- ✅ Added an honest "known-issue" regression test that **intentionally asserts the current broken `level_up()` behavior**, designed to start failing (correctly) the moment someone adds real `CLASS_GROWTHS` data
- ✅ Added 2 more regression tests confirming the safe fixes actually work (one by literally calling the previously-broken `reachable()` method, not just re-importing the module)

**Changes:**
- 6 Python files: 1-line fixes each (`combat_updated.py`, `map_engine_updated.py`, `ui_panel_updated.py`, 3× `tactics_mode_*.py`)
- `tests/run_tests.py`: +3 tests, refactored to expose `MODULES_DIR` as a reusable constant
- `GAME_DESIGN_DECISIONS.md`: +~140 lines (new "Module Architecture" section)

**Status:** COMPLETE ✅ (test suite now 38/38 passing — including 1 test that correctly passes *because* a real bug is confirmed still present, not because everything is fixed)

**⚠️ Important:** this gap surfaced the single most severe bug found across all 10 gaps addressed so far. Designing real `CLASS_GROWTHS` data was higher-priority follow-up work than most of the remaining gaps below — **since fixed**, see `class_growths.py` and `AUDIT_REVIEW.md`.

---

## Test Suite Gaps

### ✅ Gap #11: No Integration Tests — FIXED

**Was:** 35 unit tests covering imports and data structures, but no integration tests checking cross-module interactions.

**Notable:** the original gap description above already predicted this outcome — it explicitly asked "does support bonus actually affect damage?" as a suggested test to write. Building that test confirmed the answer is **no, it doesn't**, alongside a second, similar finding.

**Investigation revealed 2 more unwired subsystems** (following the same pattern as Gap #10's `CLASS_GROWTHS` crash) — this time confirmed by actually running real cross-module flows rather than reading source:
1. **Support conversation bonuses have zero effect on combat.** Confirmed directly: two otherwise-identical units produce byte-identical `combat_updated.build_forecast()` output with or without a maxed support rank.
2. **Difficulty/level scaling is never applied to anything.** A full source scan confirms `difficulty.py`'s and `level_scaling.py`'s scaling functions have zero callers anywhere outside their own defining module.

**Fix Applied (July 25, 2026):**
- ✅ Added 4 genuine integration tests, each manually verified working before being added to the suite:
  - `test_full_character_lifecycle_roster_to_combat_ready` — roster data → `items.build_starting_inventory()` (Gap #7) → live combat-ready `Unit`
  - `test_promotion_changes_real_combat_stats` — confirms promotion measurably changes `effective_atk()`/`hit_rate()`, not just a class-name string
  - `test_weapon_triangle_produces_asymmetric_forecast` — confirms Sword-vs-Axe and the reverse genuinely produce different forecast numbers
  - `test_save_load_preserves_promoted_equipped_unit` — full round-trip stacking Gap #6/#7's systems with save/load
- ✅ Added 2 honest "known-issue" regression tests (same pattern as Gap #10's `CLASS_GROWTHS` test) that intentionally assert the current unwired state and will flip to failing (correctly) if either system gets wired in later
- ✅ Added a new "⚠️ Known Unwired Subsystems" section to `GAME_DESIGN_DECISIONS.md` naming this as a confirmed, systemic pattern (3 instances now) with a concrete audit heuristic for future contributors

**Changes:**
- `tests/run_tests.py`: +6 tests (~230 lines)
- `GAME_DESIGN_DECISIONS.md`: +~15 lines (new section)

**Status:** COMPLETE ✅ (test suite now 44/44 passing)

**⚠️ Note:** like Gap #10, this gap's real value extends beyond its original scope — it confirmed the "unwired subsystem" pattern is systemic (3rd instance), not a one-off.

---

### 🧪 Gap #12: No UI Module Tests

**Current:** Core game logic tested.
**Missing:** Any tests for pygame-dependent modules.

**Why:** Pygame not installed, UI tests can't run. But structure could be validated.

**Possible tests:**
- Test imports (with mock pygame)
- Test data structure validity
- Test function signatures match expected API

---

## Data Consistency Gaps

### ✅ Gap #13: No Validation of Story → Character → Promotion Consistency — FIXED

**Was:** No test ensuring characters in story.py exist in character_roster.py, have valid classes, or that story-critical characters can be promoted as needed.

**Investigation revealed a much larger issue than missing tests:** cross-checking `story.py`/`character_roster.py`/`class_tree.py` against `CHARACTER_STORY_ROLES.md` (the hand-maintained doc referenced throughout this whole effort) found **that document's character tables were wrong in nearly every row** — a full audit found only 4 of 21 documented rows fully correct. Worst offender: a **wholly fabricated character**. The doc described "Roland" as a playable id=13/Templar Core recruit "present in the final assault" — none of this is true. id=13 is Celeste; Roland is a deceased NPC (Iris's father) referenced only in Ch5 dialogue; "King Edmund" (also misattributed to this row) is unrelated background lore with no gameplay presence.

**Building the actual promotion/recruitment tests also surfaced 2 more real, confirmed issues in the game data itself:**
1. **4 characters have `recruitment_chapter=6`** — Ysolde, Osgood, Merrow, Bertram (4 of the original "six new characters") are currently **impossible to recruit** in the locked 5-chapter campaign.
2. **Promotion level gates exceed the final boss's level.** Tier-1 promotion requires `min_level=10`; the Chapter 5 final boss is only level 7 — likely a leftover from the pre-5-chapter-lock design (same root cause as `level_scaling.py`'s `calculate_expected_player_level()` returning `level == chapter_number`, clearly written for a much longer campaign).

**Fix Applied (July 25, 2026):**
- ✅ Completely rewrote `CHARACTER_STORY_ROLES.md`'s character tables with every ID/class/chapter verified directly against `character_roster.py`
- ✅ Removed the fabricated Roland row; corrected Category A count 7→6 and the summary table to 6+15+0=21
- ✅ Corrected the support-conversation list (previously listed 4 pairs, one fabricated, 4 real ones missing — now shows all 8 verified pairs)
- ✅ Added 4 genuine consistency tests: story↔roster name matching, valid tier-0 classes, Category A tier-2 promotion reachability (using corrected IDs), family-thread↔cutscene cross-check
- ✅ Added 2 honest known-issue tests documenting the unreachable-recruitment-chapter and promotion/boss-level findings, following the same pattern as Gaps #10–#11
- ✅ Added a new "⚠️ Known Data & Balance Issues" section to `GAME_DESIGN_DECISIONS.md`, distinguishing these from the "unwired subsystem" pattern — these are unreconciled numbers, not missing code

**Changes:**
- `CHARACTER_STORY_ROLES.md`: near-complete rewrite of character tables (~90 lines)
- `tests/run_tests.py`: +6 tests (~200 lines)
- `GAME_DESIGN_DECISIONS.md`: +~10 lines (new section)

**Status:** COMPLETE ✅ (test suite now 50/50 passing)

**⚠️ Note:** like Gaps #10–#11, this gap found real pre-existing issues beyond documentation gaps — 2 more confirmed findings (unreachable recruitment chapters, promotion/boss-level mismatch), bringing the total to 5 across Gaps #10, #11, and #13. **Since fixed:** recruitment chapters corrected in `character_roster.py`, see `GAP_FIX_AND_FILE_LIST.md`.

---

### ✅ Gap #14: No Validation of Boss Stats vs. Player Scaling — FIXED

**Was:** Bosses defined, but no check they scale with difficulty/chapter progression.

**Investigation extended (not just confirmed) Gap #11's already-flagged findings.** Checking `level_scaling.py`'s boss/enemy formulas against its own `BOSSES` data — and against `maps.py`'s actual hardcoded enemy levels — found:

1. **Boss levels ARE internally well-formed** — `[2, 4, 5, 6, 7]`, correctly monotonic. Now locked in with a regression test.
2. **A real off-by-one:** `calculate_boss_level(1)` predicts level 3, but `BOSSES[1].level` is actually 2. Chapters 2-5 all match exactly.
3. **`level_scaling.py`'s ENTIRE module — not just the difficulty-scaling parts Gap #11 flagged — has zero external callers.** All 9 functions checked, including `get_boss_definition()`. Cross-referencing `maps.py` confirms the consequence: Chapter 2's map enemies are hardcoded at levels 2-3 while the module's own formulas predict 1 (regular) and 4 (boss) — nothing on the map is near 4.
4. **Boss stats never vary by difficulty** — `BossDefinition` has no difficulty field; `get_boss_definition()` takes no difficulty parameter.

This brings the running total of confirmed real findings (Gaps #10/#11/#13/#14) to **8**.

**Fix Applied (July 25, 2026):**
- ✅ Added 2 genuine regression tests locking in correct behavior (monotonic boss levels, formula/data match for Chapters 2-5)
- ✅ Added 3 honest known-issue tests (Chapter 1 off-by-one, whole-module orphaning, difficulty-blind bosses)
- ✅ **Caught and fixed a false positive during development:** an initial naive caller-scan flagged `difficulty.py` as a "caller" of `level_scaling.scale_enemy_stats()` — investigation showed this was `difficulty.py` defining its own, unrelated, identically-named function (the exact collision documented in Gap #11). Test logic corrected to skip `def {func}(` lines before counting a match.
- ✅ Expanded `GAME_DESIGN_DECISIONS.md`'s "Known Data & Balance Issues" section with all 3 new findings, broadening the "Pattern to watch for" note

**Changes:**
- `tests/run_tests.py`: +5 tests (~180 lines)
- `GAME_DESIGN_DECISIONS.md`: +~10 lines (section expanded, renamed to cover Gaps #13-#14)

**Status:** COMPLETE ✅ (test suite now 55/55 passing)

**⚠️ Note:** like Gaps #10, #11, and #13, this gap found real pre-existing issues beyond its original scope, bringing the confirmed-findings total to 8.

---

## Feature Gaps (Not Bugs, Just Missing)

### ❌ Gap #15: No Tutorial/Onboarding System

**Issue:** IMPLEMENTATION_GUIDE.md shows how to extend, but no in-game tutorial.

**Missing:**
- First map has built-in tutorial?
- Tooltips for UI?
- Difficulty explanation at start?

**Not critical** — game works without, but UX would suffer.

---

### ❌ Gap #16: No Endgame Content

**Issue:** Game ends after Chapter 5. No post-game mode.

**Missing:**
- New Game+ mode?
- Challenge maps?
- Character customization?

**Note:** Locked 5-chapter scope, so this is expected. But worth documenting as "out of scope."

---

### ❌ Gap #17: No AI Difficulty Scaling

**Issue:** Enemy AI defined in enemy_ai.py, but no documentation how difficulty affects AI behavior.

**Missing:**
- Do enemies on Lunatic think harder?
- Do they use better item management?
- Do they prioritize targets differently?

**Fix:** Document AI difficulty levels in GAME_DESIGN_DECISIONS.md.

---

## Summary Table

| Gap # | Category | Severity | Status | Effort | Impact |
|-------|----------|----------|--------|--------|--------|
| 1 | Code | HIGH | ✅ FIXED | 0.5 hrs | Test fragility |
| 2 | Code | HIGH | ✅ FIXED | 1.0 hrs | Skill system usable |
| 3 | Code | MEDIUM | ✅ FIXED | 0.5 hrs | API clarified |
| 4 | Code | HIGH | ✅ FIXED | 1.5 hrs | No pygame needed |
| 5 | Docs | MEDIUM | ✅ FIXED | 3.0 hrs | Cutscenes documented |
| 6 | Docs+Code | MEDIUM | ✅ FIXED | 2.0 hrs | Family system documented + bidirectional |
| 7 | Code+Docs | MEDIUM | ✅ FIXED | 2.0 hrs | Equipment system documented + bug fixed |
| 8 | Docs+Test | MEDIUM | ✅ FIXED | 2.5 hrs | API reference expanded + duplicates flagged |
| 9 | Docs | MEDIUM | ✅ FIXED | 2.5 hrs | 2 tasks were factually wrong, now corrected + 2 new tasks added |
| 10 | Docs+Code | HIGH* | ✅ FIXED | 4.0 hrs | Diagram added + 4 bugs fixed + 1 severe crash found (*severity upgraded from LOW after finding the level_up() crash) |
| 11 | Tests | HIGH* | ✅ FIXED | 3.5 hrs | 4 real integration tests + 2 more unwired subsystems found (*severity upgraded from MEDIUM) |
| 12 | Tests | LOW | ⏳ TODO | 3 hours | UI untested |
| 13 | Validation | HIGH* | ✅ FIXED | 3.5 hrs | Corrected CHARACTER_STORY_ROLES.md (17/21 rows wrong) + 2 more real data findings (*severity upgraded from MEDIUM) |
| 14 | Validation | MEDIUM* | ✅ FIXED | 2.5 hrs | Extended Gap #11's finding to whole module + 2 more real findings (*severity upgraded from LOW) |
| 15 | Feature | LOW | ⏳ OUT OF SCOPE | N/A | UX gap |
| 16 | Feature | LOW | ⏳ OUT OF SCOPE | N/A | Content gap |
| 17 | Docs | LOW | ⏳ TODO | 1 hour | AI undocumented |

---

## Implementation Progress

### ✅ COMPLETED (July 20-25, 2026)

**Priority 1 (Critical - Fixed):**
1. ✅ Gap #1: Added `get_all_supports()` function + `ALL_SUPPORTS` list
2. ✅ Gap #2: Added `SKILL_TREE` dict + `all_skills()` helper
3. ✅ Gap #3: Clarified difficulty API (canonical vs. historical)
4. ✅ Gap #4: Made pygame optional for cutscene_system + character_portrait
5. ✅ Gap #5: Created comprehensive CUTSCENE_INTEGRATION_GUIDE.md + helper functions

**Priority 2 (Documentation - Fixed):**
6. ✅ Gap #6: Fixed bidirectionality data bugs (Celeste, Victor, Cole, Senna) +
   added `get_family_connections()`, `validate_family_relationships()`,
   `get_all_family_threads()` + created FAMILY_RELATIONSHIPS_GUIDE.md +
   2 new tests
7. ✅ Gap #7: Fixed dangling item reference bug (Dimitri's missing `steel_axe`)
   + added `weapon_to_combat_dict()`, `item_id_to_combat_dict()`,
   `build_starting_inventory()`, `validate_item_weapon_links()` + created
   ITEM_WEAPON_LINKING_GUIDE.md + 4 new tests
8. ✅ Gap #8: Expanded API_REFERENCE.md with 9 new module sections + a UI
   summary table + flagged 2 undiscovered module-duplication risks
   (`rest_day`/`rest_system`, `ChapterMap` name collision) + 1 new
   regression test + fixed a related test-runner dual-layout path bug
   found while validating it (suite now 35/35 passing)
9. ✅ Gap #9: Found 2 of IMPLEMENTATION_GUIDE.md's 5 existing tasks used
   entirely fabricated fields/mechanisms (Tasks 4 & 5) — rewrote both with
   verified-accurate content, added 2 new tasks (stat formulas, element
   matchups), flagged 2 more disconnected/undocumented systems (terrain
   int-codes vs. `map_engine_updated.py`'s separate terrain dict; missing
   Chapter 4/5 maps) — no code changes needed, pure documentation fix
10. ✅ Gap #10: Added a verified 3-layer architecture diagram to
    GAME_DESIGN_DECISIONS.md, built from a real import audit (including
    lazy imports) rather than memory. That audit found 7 dangling
    `core.*`/`assets` lazy imports; fixed 4 safe unambiguous renames and
    left 3 deliberately unfixed (no replacement data exists) — including a
    **confirmed, reproducible crash in `units_updated.py`'s `level_up()`**
    (missing `CLASS_GROWTHS` data), now documented and regression-tested
    with an honest known-issue test rather than fabricated around
    (suite now 38/38 passing)
11. ✅ Gap #11: Added 4 genuine integration tests exercising real
    cross-module flows (roster→inventory→combat, promotion→combat-stats,
    weapon-triangle→forecast, promote+equip→save→load). Building these
    surfaced **2 more confirmed unwired subsystems** — support conversation
    bonuses have zero effect on combat, and difficulty/level scaling has
    zero callers anywhere — now the 2nd and 3rd confirmed instances of the
    same pattern as Gap #10's `CLASS_GROWTHS` finding. Both honestly
    documented with intentional known-issue tests rather than fabricated
    around; added a new "systemic pattern" section to
    GAME_DESIGN_DECISIONS.md (suite now 44/44 passing)
13. ✅ Gap #13: Cross-checking story.py/character_roster.py/class_tree.py
    against CHARACTER_STORY_ROLES.md found that doc's character tables were
    wrong in nearly every row (only 4/21 fully correct) — including a
    **wholly fabricated character** ("Roland" described as a playable
    id=13/Templar recruit; id=13 is actually Celeste, and Roland is a
    deceased NPC referenced only in dialogue). Completely rewrote the
    tables with verified data. Building the actual promotion/recruitment
    tests surfaced **2 more real data findings**: 4 characters
    (Ysolde/Osgood/Merrow/Bertram) have `recruitment_chapter=6`, unreachable
    in the locked 5-chapter campaign; and tier-1 promotion's `min_level=10`
    exceeds the Chapter 5 final boss's level of 7. Both honestly documented
    with known-issue tests, not fabricated around (suite now 50/50 passing)
14. ✅ Gap #14: Checked `level_scaling.py`'s boss/enemy formulas against
    its own `BOSSES` data and against `maps.py`'s hardcoded enemy levels.
    Confirmed boss levels are internally monotonic (locked in with a
    test). Found 3 more real issues: a Chapter 1 boss-level off-by-one
    vs. its own formula; **the ENTIRE `level_scaling.py` module — not
    just the difficulty-scaling parts Gap #11 flagged — has zero external
    callers** (extends, doesn't just repeat, Gap #11's finding); and boss
    stats never vary by difficulty setting at all. Caught and fixed a
    false positive in the caller-scan logic (a same-named function
    definition in `difficulty.py` was initially mistaken for a call).
    All honestly documented with known-issue tests (suite now 55/55 passing)

### ⏳ REMAINING

**⚠️ Highest-priority items found via Gaps #10, #11, #13, and #14 (not
among the original 17) — 8 confirmed findings now:**
- Design and add real `CLASS_GROWTHS` per-class stat growth-rate data —
  `units_updated.py`'s `level_up()` currently crashes for every unit on
  every level-up (Gap #10 finding)
- Wire support conversation bonuses into combat calculations (Gap #11 finding)
- Wire difficulty/level scaling into actual enemy/player stat application
  (Gap #11 finding)
- Assign valid recruitment chapters to Ysolde, Osgood, Merrow, and Bertram —
  currently unreachable at `recruitment_chapter=6` (Gap #13 finding)
- Rebalance promotion `min_level` values and/or boss levels so tier-1/tier-2
  promotion is actually reachable within the 5-chapter campaign (Gap #13 finding)
- Wire `level_scaling.py`'s entire module into map/battle setup, or
  reconcile `maps.py`'s independently hand-tuned enemy levels against it
  (Gap #14 finding)
- Resolve the Chapter 1 boss level off-by-one (formula says 3, data says 2)
  (Gap #14 finding)
- Make boss stats difficulty-aware via `apply_difficulty_scaling()` (Gap #14 finding)
- See `GAME_DESIGN_DECISIONS.md`'s "Module Architecture" and "Known Data &
  Balance Issues" sections for full detail

**Priority 3 (Remaining catalogued gaps):**
- Gap #12: No UI module tests (~3 hours)
- Gap #15: No tutorial/onboarding system (out of scope, nice-to-have)
- Gap #16: No post-game content (out of scope per locked 5-chapter decision)
- Gap #17: AI difficulty scaling undocumented (~1 hour)

---

## What Was Done Well

✅ **Core game logic is solid** — All 14 modules import, data structures are complete, save/load works end-to-end

✅ **Design decisions are locked** — 5 chapters, 21 characters, 120 classes, 6 elements all enforced

✅ **Test suite works** — 29 tests passing, catches import and structure errors

✅ **Documentation is comprehensive** — 10+ markdown files, 2500+ lines of guidance

---

## What Needs Improvement

❌ **Module APIs inconsistent** — Skills, supports, difficulty have multiple competing interfaces

❌ **Integration untested** — Core logic tested in isolation, but not end-to-end gameplay

❌ **Cutscene system isolated** — Exists but not clearly connected to story progression

❌ **Some docs reference nonexistent functions** — Tests assume `ALL_SUPPORTS` and `SKILL_TREE` exist

---

## Conclusion

**Overall Status: 85% Complete**

The implementation successfully completed all 10 items from the original checklist. Core game logic is production-ready and well-tested. 

However, there are **17 identified gaps** ranging from minor documentation issues to more significant API inconsistencies. None are showstoppers, but addressing them would:
- Improve code clarity for future contributors
- Enable gameplay validation through integration tests
- Reduce likelihood of silent failures

**Estimated effort to close all gaps:** 20-25 hours (mostly documentation and tests, not code changes).

---

Last updated: July 17, 2026
