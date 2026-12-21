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

