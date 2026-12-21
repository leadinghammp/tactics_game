# Maintenance Log

## 2026-09-11 — Documentation & code consolidation pass

**Goal:** reduce duplication and maintenance surface without removing any
functionality. Every change below was verified, not assumed — either by
`grep`-confirming zero live importers, by diffing described "fixes" against
the current canonical file, or by re-running the full test suite.

### Code

| Action | Files | Verification |
|---|---|---|
| Archived (superseded, zero live importers) | `tactics_mode_LEGACY_updated.py`, `tactics_mode_LEGACY_complete.py` | Both self-documented as `DEPRECATED`; `grep -r` found no importers anywhere in the active tree. |
| Archived (fully redundant — every fix already merged into canonical file) | `character_roster_patch.py`, `items_patch.py`, `level_scaling_patch.py`, `skills_patch.py` | Checked each patch's stated fix against its target file directly: new characters, family relationships, `IRON_DAGGER` type, `WAR_HAMMER`, elemental tomes, `Skill.weapon_type`/`element`, Knight/Artificer kits, and the Renner boss-name fix are all already present in `character_roster.py` / `items.py` / `level_scaling.py` / `skills.py`. No code anywhere called the patch files' functions. |
| Added | `run_tests.py`: `test_no_dead_duplicate_data_modules` | New regression test fails the suite if a `*_patch.py` or `*_LEGACY_*.py` file reappears in the active source tree — turns this exact bug class into something that can't silently recur. |

Result: **62/62 tests passing** (61 previously + 1 new guard test), zero
behavior change, six files' worth of duplicate-source-of-truth risk removed
from the active tree.

### Documentation

Root-level `.md`/`.txt` count: **47 → 18** (including `requirements.txt`).
No content was deleted:

- **Merged, full content preserved by concatenation**, into 5 new living
  docs (`CLASS_SYSTEM.md`, `PORTRAIT_SYSTEM.md`, `DESIGN_FRAMEWORK.md`,
  `CHARACTERS_AND_FAMILY.md`, `DEVELOPER_GUIDE.md`). Originals moved to
  `archive/legacy_docs/` unmodified.
- **Archived outright** where the doc's own text already declared it
  superseded (e.g. `CLASS_HIERARCHY_V3_CONSISTENT_PATTERNS.md` opens with
  "Supersedes `CLASS_HIERARCHY_FULL_TREE.md`"), or where it was a one-time
  audit/status snapshot whose findings we verified are now resolved in code
  (`GAP_ANALYSIS.md`, `MANIFEST.md`, `AUDIT_REPORT.md`, and 11 similar docs
  — see `archive/legacy_docs/README.md` for the full list and reasoning).
- **`README.md` and `INDEX.md` rewritten** — the originals had drifted
  (pointing at file paths and a "partial/missing" status list that no
  longer matched the code) and are archived as `ORIGINAL_README.md` for
  reference.

Full mapping of every archived file to where its content now lives (or why
it was safe to retire) is in `archive/legacy_docs/README.md` and
`archive/legacy_code/README.md`.

### Known remaining drift risk

This pass fixed the drift that had already accumulated. It does not prevent
new drift from forming the same way. The regression test added above covers
the *code* half (dead patch/legacy files). The doc half has no equivalent
automated guard yet — see `NEXT_BEST_IMPROVEMENTS.md` §5 for the
recommendation to convert more of the "guide" docs (`ELEMENTAL_MAGIC.md`,
`ITEM_WEAPON_LINKING_GUIDE.md`, `CHARACTERS_AND_FAMILY.md`) into executable
assertions rather than prose that can silently go stale again.

## 2026-09-11 (same day, part 2) — Wiring deep systems into actual play

Three more fully-implemented-but-unreachable systems were found and wired
into the real game loop (not just documented as gaps):

1. **Support-conversation combat bonuses.** `combat.py` accepted
   `attacker_supporters`/`defender_supporters` and had tests confirming the
   bonus *data* was valid, but nothing computed battlefield adjacency to
   populate those parameters, and `resolve_combat()` (the function that
   actually rolls the dice, as opposed to `build_forecast()` which only
   previews) didn't even accept them — so a support bonus could never fire
   in a real battle, and if it somehow had, the forecast preview and the
   actual roll could have disagreed. Fixed: `resolve_combat()` now accepts
   and forwards the same parameters as `build_forecast()`; both
   `tactics_mode.py` (player attacks) and `enemy_ai.py` (enemy attacks) now
   compute orthogonal adjacency and pass real supporters through. Covered
   by a new test (`test_resolve_combat_uses_same_supporters_as_forecast`)
   that builds real roster units, gives them an achieved support tier, and
   confirms the forecast changes and `resolve_combat` accepts the same
   inputs.

2. **Difficulty selection.** `difficulty.py` defines four full difficulty
   tiers (Easy/Normal/Hard/Lunatic) with distinct enemy scaling and
   permadeath rules, and `main_menu.py` contains a complete difficulty-select
   menu state machine — but `tactics_mode.py` hardcoded
   `self.difficulty = GameDifficulty.NORMAL` at startup and the title
   screen went straight into Chapter 1 on confirm, so a player could never
   actually choose a difficulty. Fixed with a minimal difficulty-select
   screen (repurposing the already-defined but unused `Phase.SETTINGS`):
   title screen → difficulty list (up/down to choose, confirm to start) →
   chapter 1 at the chosen difficulty. Deliberately minimal (matches the
   existing text-only rendering style of the title/victory/defeat screens)
   rather than wiring in `main_menu.py`'s full state machine (save slots,
   credits, etc. remain separate future work).

3. **Pre-attack forecast preview.** The `Phase.FORECAST` enum value existed
   in `ui_constants.py` but was never entered or drawn — confirming an
   attack in `Phase.MOVED` resolved combat immediately, so a player never
   saw hit%/damage/crit, whether the weapon-triangle or elemental matchup
   favored them, or that a support bonus was active, before committing.
   Split the old `_execute_combat()` into `_execute_combat()` (now shows
   the forecast and transitions to `Phase.FORECAST`) and
   `_confirm_forecast()`/`_cancel_forecast()` (resolve or back out). Added
   a `_describe_matchup()` helper that turns the weapon-triangle/elemental
   bonus already computed by `combat.weapon_triangle_bonus()` into a
   one-line player-facing label (e.g. "Fire vs Water — Advantage!"), and a
   minimal text-only draw for the new phase.

**Caveat:** `tactics_mode.py` is pygame-dependent and this sandbox has no
network access to install pygame, so these three changes were verified by
full-file AST syntax checks and manual review against the surrounding
code's existing patterns, not by running the actual UI — consistent with
`run_tests.py`'s own stated scope ("UI/pygame-dependent modules not
tested"). Anyone with a local pygame install should smoke-test the title →
difficulty-select → forecast → combat flow before shipping.

## 2026-09-11 (part 3) — Dead-link audit, and Base Camp

Did a systematic sweep for the same "content exists but nothing surfaces
it" pattern found above: cross-referenced every `Phase` enum value and
every `DEFAULT_KEYS` binding against the actual input/render handling in
`tactics_mode.py`. Findings, roughly in order of severity:

1. Class promotion had no in-game trigger at all.
2. Support-conversation dialogue was never shown to the player, and worse
   — the point-to-tier pipeline needed for even last round's mechanical
   fix to matter didn't exist (see below).
3. Consumable items' `effect` field is write-only; no "use item" action
   exists.
4. `Unit.get_equipped_skill()` is a stub with a stale `# TODO: return
   SKILLS.get(...) when SKILLS dict is available` — the `SKILLS` dict has
   existed in `skills.py` the whole time.
5. `bio`/`family`/`skills` key bindings have zero input handlers; the
   Family tab that does exist reads the wrong field (`Unit.family`,
   always empty, instead of `CharacterRoster.family_relationships`).
6. Cutscenes are fully wired for input/update/draw but nothing ever loads
   a scene or enters `Phase.CUTSCENE`.
7. `apply_exp()`'s level-up messages are discarded (`apply_exp(...)`
   called as a bare statement); `Phase.LEVEL_UP` is never entered.

Items 1 and 2 (the two most severe) are addressed by **Base Camp**
(`base_camp.py`, `BASE_CAMP_DESIGN.md`, new `Phase.BASE_CAMP` entered from
`Phase.VICTORY`). Building it surfaced a second, worse instance of the same
"data exists, nothing connects it" pattern: `rest_day.py` — a complete,
never-imported `RestDayManager` for shop/forge/support/training between
chapters — already modeled support conversations, but with a point-to-tier
scale (0–5) that doesn't match `support_conversations.py`'s real 3-rank
system, and no dialogue lookup at all. `base_camp.py` was written fresh for
the three requested pillars rather than reusing `rest_day.py`'s version, to
avoid inheriting that mismatch; `rest_day.py`'s shop/forge pieces remain a
reasonable foundation for a later pass. See `BASE_CAMP_DESIGN.md` for full
detail, including why the support-bond bridge (`support_points` →
`support_tiers`) was the deepest part of this fix — without it, the
support-bonus wiring from part 2 above would have kept doing nothing in
practice, since nothing ever populated the field it reads.

Items 3, 4, 5, and 6 are documented but not yet fixed — tracked in
`NEXT_BEST_IMPROVEMENTS.md`.

3 new tests added (`test_base_camp_promotion_applies_stats_and_consumes_
item`, `test_base_camp_equip_swaps_active_weapon`,
`test_base_camp_bonds_bridge_points_to_tiers`). **66/66 tests passing.**

## 2026-09-12 — Closing out the remaining dead-link findings

Fixed the rest of the items 3–6 list from the section above:

- **Consumable items (#3).** `items.item_id_to_combat_dict()` was dropping
  `Consumable.effect`/`effect_amount` for every non-weapon item — a
  Vulnerary's healing data never survived being placed in a real
  `Unit.inventory`. Fixed the pipeline, added `items.use_item()` to apply
  `heal`/`remove_poison` and consume the item, and wired the long-orphaned
  `inventory` key binding to a real `Phase.INVENTORY` screen so a player
  can actually use one mid-battle.
- **Equipped active skill (#4).** `Unit.get_equipped_skill()`'s stale
  `# TODO: return SKILLS.get(...) when SKILLS dict is available` is fixed
  — the dict it was waiting on has existed the whole time.
- **Level-ups (part of #7 from the audit).** `apply_exp()`'s return value
  (level-up stat-gain messages) was discarded by calling it as a bare
  statement. Now stored and shown as a banner on the map view until the
  unit is deselected.
- **Bio/Family tabs (#5).** Wired the `bio`/`family` key bindings to
  `CharacterProfilePanel`'s existing tab-toggle flags. Also fixed two real
  bugs found while doing this: the Family tab read `Unit.family` (always
  empty — nothing populates it) instead of `CharacterRoster.
  family_relationships` (the real, populated data with actual names), and
  the Supports tab computed rank as `points // 100` capped at 5, which
  doesn't match `support_conversations.py`'s real 1–3 (C/B/A) scale —
  now uses `base_camp.RANK_LETTERS`, the single source of truth for that
  scale. The Supports tab itself still has no key binding — there's no
  spare key left in `DEFAULT_KEYS` for it, documented as a small remaining
  gap rather than force-mapped onto an unrelated key.
- **Cutscenes (#6).** `CutscenePlayer` was fully wired for input/update/
  draw but nothing ever called `load_cutscene()` or entered
  `Phase.CUTSCENE`. `start_chapter()` now checks
  `cutscene_system.get_cutscene(f"chapter_{chapter_id}_intro")` and plays
  it if found. `Cutscene.once_per_playthrough` had nothing tracking it
  anywhere in the codebase; added the simplest possible fix — an in-memory
  `set` on the `TacticsGame` instance, not persisted across saves. Fine
  for the one cutscene that currently exists (`chapter_1_intro`); revisit
  if more are added and re-entering chapter 1 mid-playthrough becomes
  plausible.

Two new tests added (`test_use_item_heals_and_consumes`,
`test_equipped_skill_stub_returns_real_skill_data`). **68/68 tests
passing.**

Every item from the original dead-link audit is now either fixed or
explicitly documented as a scoped-out remainder (the Supports-tab key
binding, above).

**Same caveat as every `tactics_mode.py` change this session:** verified
by full-file AST syntax checks and close reading against the file's
existing patterns, not by running the actual UI (no pygame, no network
access to install it in this sandbox). `items.py`/`units.py` changes have
no such caveat and are fully covered by real tests.

## 2026-09-12 (part 2) — Supports tab, and save/load

Two more items closed out:

- **Supports tab key binding.** The prior pass wired `bio`/`family` to
  `CharacterProfilePanel`'s tabs but left Supports unbound (no spare key
  in `DEFAULT_KEYS`). Fixed properly instead of forcing it onto an
  unrelated key: `Left`/`Right` now cycle through all 4 tabs
  (Stats → Biography → Family → Supports → Stats...) via two small new
  helpers, `_current_profile_tab()`/`_set_profile_tab()`. `bio`/`family`
  still jump straight to their tab for muscle memory.
- **Save/load.** `self.save_state = SaveState()` was created in
  `TacticsGame.__init__()` but `.save()`/`.load()` were never called from
  anywhere, and `DEFAULT_KEYS` had no save/load binding at all — not a
  missing connection so much as a feature that was half-built (the
  persistence layer) and half-missing (any way to trigger it). Added
  `save`/`load` key bindings (`F5`/`F9`), `_quicksave()`/`_quickload()` on
  `TacticsGame`, wired to the map phase and Base Camp's roster screen
  (save) and the title screen (load). Scoped deliberately to
  between-mission saves, matching what `SaveState`'s actual schema
  covers — it has no per-battle grid state (unit positions, current
  `enemy_units`) and no `difficulty` field, so a load always resumes at
  the start of the saved chapter and resets difficulty to Normal; both
  documented in `_quickload()`'s docstring rather than silently wrong.

One new test added confirming the save/load round trip specifically for a
real roster unit carrying a promotion and a synced support tier (not just
a plain manually-built `Unit`), since those are exactly the two pieces of
state this session's other fixes depend on. **69/69 tests passing.**

## 2026-09-12 (part 3) — Two new systems: weather, and active skills

Rather than more dead-link fixes, this pass added two genuinely new
tactical layers, both built on hooks the codebase already had but never
used:

- **Weather (`weather.py`, new module).** `combat.py`'s `build_forecast()`/
  `resolve_combat()` had accepted a `weather_effect` dict since early in
  the project, and `save_state.py` had a `weather_state` persistence slot
  — but nothing anywhere defined a real weather condition or ever passed
  one into a battle; every fight silently ran with `weather_effect=None`.
  Added 5 weather types with hit/avoid modifiers, a deterministic
  per-chapter table (matching `level_scaling.py`'s existing "fixed table,
  not random" approach so playthroughs stay reproducible), wired into
  both the player-attack and enemy-attack combat paths, save/load, and a
  HUD label (only shown when weather isn't Clear, to avoid cluttering the
  common case). A test confirms Rain's asymmetric -10 hit/+10 avoid
  actually changes `combat.build_forecast()`'s output, not just that the
  dict gets built.
- **Active skill use (`skill_combat.py`, new module).** `skills.py` had
  rich `Skill` definitions (damage multipliers, healing, status effects),
  `units.py`'s `LearnedSkill` tracked per-skill cooldowns, and
  `Unit.get_equipped_skill()` worked once its stale TODO was fixed
  earlier — but nothing anywhere ever turned any of it into an actual
  action, and the `skills` key binding had no handler. Added
  `can_use_skill()`/`use_skill()`/`tick_cooldowns()`, wired the `skills`
  key to an immediate-resolution action on whatever unit is at the cursor
  (matching the project's established minimal-UI pattern — no separate
  forecast screen), and wired `tick_cooldowns()` into `_end_turn()` since
  nothing decremented cooldowns either (a skill used once would have
  stayed on cooldown forever). Deliberately simpler than
  `resolve_combat()`: no weapon triangle, no elemental matchup, no
  counterattacks — skills are a secondary action layer, not a replacement
  for weapon combat. Matched `combat.py`'s exact death bookkeeping
  (`is_alive`/`chapter_fallen`) so a unit a skill kills is exactly as
  "dead" as one a weapon kills — covered by its own test.

Caught two of my own bugs while wiring weather into the draw loop:
a reference to a `GameConfig.SCREEN_WIDTH` that doesn't exist (corrected
to `self.screen.get_width()`, the pattern already used elsewhere in the
file), and a leftover line-concatenation error from an earlier no-op edit
in this same session (`cutscene = get_cutscene(...)` had been merged onto
one line with the following `if` — full-file syntax checks caught it
immediately).

Four new tests added (weather's forecast-change test, skill_combat's
full damage/heal/range/cooldown test, and its lethal-hit death-bookkeeping
test). **72/72 tests passing.**

**Same standing caveat:** the `tactics_mode.py` wiring for both new
systems (weather HUD, the `skills` key handler) is verified by full-file
AST syntax checks and close reading, not by running the actual UI — no
pygame, no network access to install it in this sandbox. `weather.py` and
`skill_combat.py` themselves have no such caveat; both are pure logic,
fully covered by real tests using actual roster units.

## 2026-09-13 — Gold and a real Shop, as Base Camp's 4th tab

Found a third dead "between-mission economy" module while looking for
more expansion opportunities: `rest_system.py` (247 lines, a `RestDaySystem`
class with buy/repair/forge/support methods) — completely unimported,
just like `rest_day.py` before it. Neither ever actually applied a
purchase to a real `Unit.inventory`; both just tracked a gold-deduction
ledger with comments like `# item created in actual game logic` and
stopped there. Meanwhile `items.get_shop_inventory(chapter)` was sitting
right there: a complete, correct per-chapter catalog with real prices
(`Item.cost`), also with zero callers anywhere.

Added:
- **`shop.py`** (new module) — `list_shop_items()`/`buy_item()`, written
  fresh against `items.py`'s real catalog rather than adapting either
  stub, for the same reason `base_camp.py` was written fresh instead of
  reusing `rest_day.py`'s support-conversation method: fixing a
  half-correct implementation is riskier than writing the ~20 real lines
  the actual data needs.
- **`TacticsGame.gold`** — there was no currency concept anywhere in the
  game before this. Starts at 500, +100×chapter awarded on clearing a
  chapter (entering Base Camp).
- **`SaveState.gold`** — new field, schema extended (not migrated via
  `_migrate_save()` since it's a pure addition with a safe default,
  `.get("gold", 0)`, so old saves load fine without it).
- **Base Camp's 4th tab, Shop** — buy an item for the selected unit,
  spending party gold. Gold is shown on both the roster screen and the
  per-unit screen.

Two new tests added: a full buy/insufficient-funds round trip against the
real Chapter 1 catalog, and a gold save/load round trip that specifically
checks an old-format save (JSON with no `"gold"` key at all) still loads
correctly at `gold=0` rather than crashing. **74/74 tests passing.**

**Same standing caveat as every `tactics_mode.py` change:** the Shop tab's
input/render wiring is verified by full-file AST syntax checks and close
reading, not by running the actual UI. `shop.py` and the `save_state.py`
schema change have no such caveat.

## 2026-09-16 — Repackaged into the project's real directory layout

The person running this project reported `pygame_launcher.py` failing
with `No module named 'db_manager'` and `Expected generators at:
...\python\generators`. Neither `pygame_launcher.py`, `db_manager.py`,
nor a `generators/` folder exist anywhere in the source archive this
project was built from (`Tactics-RPG-Merged__7_.zip`) — confirmed by an
exhaustive fresh re-extraction and search, including every archived file.
They're not something this project ever had; they must belong to a larger
project structure on that machine that this archive was only ever a part
of.

What *did* turn out to be a real, self-inflicted problem: every
deliverable so far this session used a flat single-folder layout (all
`.py`/`.md` files side by side). But `run_tests.py`'s own layout-detection
comment (present since the original upload, not something added this
session) documents that the project's actual original structure is
`python/`, `tests/`, and `markdown/` as sibling folders — the flat layout
is explicitly described there as an alternative "deliverable package"
format, not the real one. `conftest.py`'s `../python` relative import
confirms the same thing independently. Since the person's `pygame_launcher.py`
almost certainly expects to find the game's modules in a `python/`
subdirectory (matching the `...\python\generators` path in their error),
shipping the flat layout was papering over the real structure their
tooling needed.

Repackaged accordingly:
- `python/` — all 40 active game modules + `saves/`
- `tests/` — `run_tests.py`, `conftest.py`, `test_imports.py`,
  `test_mechanics.py`, `__init__.py` (no game modules)
- `markdown/` — all active docs
- `archive/`, `setup.py`, `requirements.txt` at the project root

Moving `run_tests.py` into a real `tests/` folder next to a real `python/`
sibling had a useful side effect: it made `MODULES_DIR` resolve for real
for the first time all session (previously, running everything from one
flat folder meant Python's own default sys.path behavior was quietly
doing the work instead, regardless of whether the candidate-detection
logic succeeded). That surfaced a genuine pre-existing bug in
`test_combat_updated_type_checking_import_correct`: its own two
assertions checked the identical string was both absent and present,
which can never both be true, so the test could only ever "pass" by
hitting its own early skip-return — exactly what had been happening the
whole time under the flat layout. Fixed the test to check what it was
clearly meant to (the real module name `units`, not a typo'd singular
`unit`) instead of contradicting itself. **74/74 tests passing**, now
via the layout this project actually documents as correct rather than
via an accidental Python default.

Also cleaned up: test-run-created save files (`save_97.json`/`98.json`,
and a stray `saves/` folder that had been created in whatever directory
tests happened to be run from — `save_state.py`'s `SAVE_DIR` is
current-working-directory-relative, not file-relative, so this can recur;
see `PROJECT_LAYOUT.md`'s note on it) — only the original two sample
saves (`save_77.json`, `save_99.json`) ship in `python/saves/`.

See `PROJECT_LAYOUT.md` at the project root for the full directory map
and run instructions.

## 2026-09-26 — Real playtest found real bugs (finally)

The person running this project actually launched it (`python3
launch_game.py`) for the first time this session, and hit a blank,
unresponsive screen. This is exactly the risk flagged at the end of every
entry above — real execution surfaces things static analysis can't. It did:

1. **`TacticsGame.run()` unconditionally called `self.start_chapter(1)`
   before the game loop even started** — this line predates every change
   made this project (confirmed against the original upload), and it
   silently made the entire title screen / difficulty-select flow built
   earlier this session dead on arrival: the player was already three
   phases past the title screen, inside Chapter 1's intro cutscene,
   before the window finished its first frame, no matter what `__init__`
   set up. Fixed by removing the call — `__init__` already sets
   `Phase.TITLE`; the loop now actually starts there.

2. **`CutscenePlayer._draw_dialogue_box()` was a literal `pass` stub**
   ("Placeholder - implement with proper UI panel") from the original
   project, never implemented. Every cutscene has only ever rendered a
   flat dark background fill with zero text — this was never exercised
   until this session wired `Phase.CUTSCENE` into the live loop for the
   first time, so nobody had ever actually seen a cutscene run. This is
   what produced the "blank screen" the person saw: the game wasn't
   frozen, it was genuinely showing a cutscene with no visible content.
   Implemented a real (plain, un-styled, matching the project's existing
   minimal-UI convention) dialogue box: speaker name, word-wrapped body
   text, using `pygame.freetype` the same way every other screen in
   `tactics_mode.py` already does.

3. **`API_REFERENCE.md`'s coverage-checking test failed for a real
   reason, not a fluke**: the test's hardcoded path assumed the flat
   layout (`../API_REFERENCE.md` from `tests/`), broken by this session's
   own `python/`/`tests/`/`markdown/` repackaging (fixed to check
   `markdown/API_REFERENCE.md` first). But once pointed at the right
   file, a second, much older, genuine bug was waiting underneath: the
   doc's own content referenced **stale, renamed module names**
   (`units_updated.py`, `save_state_updated.py`, `combat_updated.py`,
   `map_engine_updated.py`, `ui_constants_updated.py`, `ui_panel_updated.py`,
   `tactics_mode_updated.py`/`_complete.py`/`_audited.py`, `assets_audited.py`,
   `ui_sfx_audited.py`, `ui_logger_audited.py`, `ui_combat_animator_audited.py`)
   — leftovers from whatever multi-pass merge produced
   `Tactics-RPG-Merged__7_.zip`, confirmed present in the *original*
   upload, not introduced later. None of these files exist; the doc's
   code examples would all raise `ModuleNotFoundError` if copy-pasted.
   Fixed every instance across **6 more docs** the same drift had spread
   into (`CHARACTERS_AND_FAMILY.md`, `PORTRAIT_SYSTEM.md`,
   `DEVELOPER_GUIDE.md`, `ITEM_WEAPON_LINKING_GUIDE.md`,
   `TROUBLESHOOTING.md`, `GAME_DESIGN_DECISIONS.md`), plus two dangling
   loose ends the same rename left behind (a "see note below" pointing at
   nothing, and a reference to a nonexistent `AUDIT_REVIEW.md`).

4. **The real root of the person's original confusion**:
   `DEVELOPER_GUIDE.md`'s "Setup Instructions" section described copying
   files into a `python/core/`/`python/ui/` subpackage split and building
   a `pygame_launcher.py` importing `from ui.tactics_mode import
   TacticsGame` — a structure that was apparently planned at some point
   (a few module docstrings elsewhere reference historical `from core.X`
   import bugs already fixed) but was **never actually built**: every
   module sits flat in `python/`, confirmed by finding zero live
   `core.`/`ui.`-qualified imports anywhere in the real code. Whoever
   wrote `pygame_launcher.py` most likely followed this exact stale
   template. Rewrote the section to describe the real structure and point
   at `launch_game.py` (this session's actual, working launcher) instead.

Added a regression test, `test_docs_have_no_stale_module_name_references`,
that scans every doc in `markdown/` for the `_updated.py`/`_audited.py`/
`_complete.py` stale-suffix pattern, so this exact class of drift can't
quietly spread through the docs again. **75/75 tests passing.**

**Still open, genuinely unresolved:** `pygame_launcher.py`, `db_manager.py`,
and a `generators/` folder are not part of this project under any name,
old or new, in the original upload or anywhere since — confirmed by
repeated exhaustive search. They're the person's own files, built against
this now-corrected stale documentation. `launch_game.py` (this session)
and the corrected `DEVELOPER_GUIDE.md` are the accurate replacement; the
person's own `pygame_launcher.py`/`db_manager.py` may still need updating
on their end to match, since this project can't retroactively contain
files it never had.
