# Game Design Decisions — Canonical Scopes & Constraints

Final decisions on campaign scope, character roles, and system choices that define the game's final state.

---

## Current Design: Belief-Driven Campaign (December 2026)

This section is the current design for campaign structure, story branching, characters, supports and saves. **Where it conflicts with anything further down this file, this section wins.**

Status labels used below:
- **Agreed**: decided in the design sessions.
- **Proposed**: drafted or recommended, not explicitly confirmed.
- **Open**: not decided yet.

Nothing in this section is wired into the playable game yet. The belief and house logic exist as standalone modules (see [Implementation status](#implementation-status)).

### 1. Pillar

> These soldiers are part of a grander mission where actions shape the story and their fallen comrades change their feelings about each other, the war, and who they are themselves.

### 2. Campaign structure (agreed)

28 chapters in three acts. Each act is an hourglass: many possible openings, a core story battle on a shared map where the route decides which sides are on it, then many possible exits.

| Act | Chapters | Shape | Army-wide crossroads |
|---|---|---|---|
| 1 | 8 | 2 shared opener, 2 wide, 2 pinch, 2 wide | 4 |
| 2 | 11 | 4 wide, 3 pinch, 4 wide | 6 |
| 3 | 9 | 3 wide, 3 pinch, 3 wide | 5 |

- Acts 1 and 2 are gradual drift. They mainly decide which chapters occur and which recruits are available.
- Act 3 steers the army into one of the 8 endings.
- Wide chapters have 4 route variants in Acts 1-2 and 8 in Act 3.
- Neighbouring routes share a map, with their own objectives, enemies and sides. That is about 58 map layouts.
- In one playthrough, at most 2 chapters may reuse a map the player has already seen.

### 3. The belief square (agreed)

Two independent axes:

```
                         DUTY  (+y)
                             |
          Vengeance + Duty   |   Mercy + Duty
                 (q1)        |       (q0)
                             |
 VENGEANCE (-x) -------------+------------- MERCY (+x)
                             |
        Vengeance + Devotion |   Mercy + Devotion
                 (q2)        |       (q3)
                             |
                       DEVOTION  (-y)
```

- Mercy vs Vengeance is how to treat the beaten. Duty vs Devotion is whom the army serves first: the order, or the people.
- Each unit holds four quadrant weights. They sum to 1.0, or 1.1 for a lord.
- Each unit also has a stubbornness that reduces how far any push moves it.
- The army's net position is the sum over every unit currently in the army, so who the lords surround themselves with matters.
- The net position falls in one of **8 equal 45-degree sectors**. These are the 8 routes and the 8 endings.

### 4. What moves beliefs

| Source | Size | Status |
|---|---|---|
| Crossroads, Acts 1-2 | 0.05-0.25 | Agreed |
| Crossroads, Act 3 | 0.10-0.20 | Agreed |
| Death of a support partner | 0.05 (rank E) to 0.25 (rank A) | Agreed |
| Company pull, per crossroads, toward the highest-ranked partner | 0.005 (rank E) to 0.025 (rank A) | Agreed; strength under review |
| Landing the boss kill | 0.05 at most | Agreed |
| 1-to-1 and cutscene choices | Moves one or two units; stubborn characters get fewer options | Agreed |
| Joins, deaths and defections | The unit's weight enters or leaves the net | Agreed |

### 5. How a crossroads lands (agreed)

A crossroads does not push everyone equally.

1. The writer names 2-5 characters or houses the choice is about, and the axis it is on.
2. Named characters who are not in the army are skipped. The engine adds the characters most invested in that axis, on either side, until about 35% of the army is tagged.
3. Tagged characters feel twice the shift, capped at 0.25 per character.
4. Everyone else feels 20% of the shift.
5. A tagged character who strongly opposes the push has a 50% chance to recoil, moving the opposite way at half strength.
6. Stubbornness applies on top of all of the above.

Every player decision should also change the enemy in some way (see Factions).

### 6. The ending floor (agreed)

- **At least 4 of the 8 endings must be reachable when Act 3 begins.** This is enforced in code, not by writing.
- In Acts 1-2, a push that would break the floor is shrunk until it doesn't.
- Deaths and joins can't be refused. If one breaks the floor, the army is nudged in small steps until the floor holds again.
- There is no tie-break rule. Ties are resolved by a story decision (next section).

### 7. The divided army (agreed)

When the army's net position is within 0.05 of the centre, the army is divided and a scene plays that the player must decide. (The threshold started at 0.15 and was lowered after simulation, because 0.15 triggered several times per run.)

- There are 6 scenes: one per axis per act. Each is tied to its point in the story and to the characters who are opposed.
- The speakers are the heaviest-weighted units on each side.
- A third way brings in the 3rd and 4th weighted characters for the other beliefs, at the cost of one of the opposed units defecting.
- A defector leaves alive and can return later in the story.
- A defection can never cause a game over. If the chosen unit is the last available lord, the next nearest-weight character defects instead.

### 8. Lords and the roster (agreed)

- The roster is about 60 characters, designed new for this structure. The existing 21-character roster data is not the basis for it. Characters who have joined influence each other.
- The story centres on a few characters. Others may or may not join their cause as their actions play out.
- There are up to 7 lords, of noble lineage, each tied to one of the main houses. They weigh 1.1; everyone else weighs 1.0. No lord is mandatory.
- **Game over comes only when no available lord is left alive** (joined, alive and still in the army). A game over restarts from the start of the chapter or from a save, depending on mode.
- Death is permanent.

Lords can be recruited three ways, up to the end of Act 2:

| Channel | Requirement |
|---|---|
| Cutscene decision | The army's beliefs are close enough to the lord's |
| In-battle decision | A support bond with someone the lord knows, or a shared house |
| Ally missive | The lord's house is allied |

### 9. Houses and succession

**Agreed:**
- 7 houses, one per lord. A house also has minor dukes and duchesses (siblings, cousins) whose role changes if the main lord dies.
- Lords usually share their family's beliefs, but some oppose them: 4 aligned (offset 0 sectors), 2 mild (offset 1), 1 strong rebel (offset 2 or 3).
- Each house has a fixed, authored order of succession, with one location rule: a successor who is in the army inherits automatically and the house is allied. Otherwise the house's stance is recomputed from the successor's own offset.

**Proposed rules, as built in `houses.py`:**

| Head's distance from the house's home sector | Stance |
|---|---|
| 0-1 sectors | Allied |
| 2 sectors | Wavering |
| 3 or more sectors | Hostile |

Stance moves one step per crossroads. Allied houses supply recruits and reinforcements, wavering houses supply fewer, and hostile houses field units against the army.

### 10. Factions and enemies

**Agreed:**
- Enemy sides are factions with persistent state (hostile, wavering or allied, plus strength) that decisions move. Each map has an authored deployment template that a faction pack fills in. Story-critical moments get one-off authored swaps.
- Named faction characters can join the army. They count as ordinary units in the net position.
- There will be more factions and enemy/ally characters than the original three powers.

**Proposed first five factions** (names and motives are a draft):

| Faction | Sits on | Who they are | Named characters |
|---|---|---|---|
| The Ninth Span | Mercy + Duty | Dark Imperium bridge engineers, ordered to drop every bridge behind a retreat whether or not anyone is still crossing | Sapper-Major Ilse Morvane, Spring-reader Dovid Kessel |
| The Held Chairs | Vengeance + Duty | Lords who lost their seats and will back any army that wins them back | Dame Perpetua Voss, Sir Emeric Lauzon |
| The Unpaid | Vengeance + Devotion | Veterans discharged without the pay or land they were promised, holding the border hills | Odile Brannock, Ysmay Pellegrin |
| The Doorward Knights | Mercy + Devotion | An order sworn to a threshold instead of a person; each knight holds one door | Ser Ludmila Orlak, Acolyte Jory Teague |
| The Naming Office | Devotion | A Free Cities office that writes the dead of both armies into one register | Registrar Wenceslas Ibarra, Name-Reader Amadea Soto |

### 11. Supports

**Agreed:** five ranks. Placement in battle is a question of who the player puts beside each other so that they can work together, and story decisions also affect support between units.

| Rank | Partners allowed per unit | Belief shift if the partner dies |
|---|---|---|
| E | Any | 0.05 |
| D | 5 | 0.10 |
| C | 4 | 0.15 |
| B | 3 | 0.20 |
| A | 2 | 0.25 |

**Proposed:** support points are earned by ending a turn adjacent, with more for attacking the same target or covering a partner.

### 12. What the player sees (agreed)

- A menu screen shows roster sentiment: each character as a dot in the quadrants, lords marked, plus the army's net position.
- **Routes and endings are never shown during play.** No route names, no list of open endings, no sector ring.
- After a shift, the dots that moved show a short trail. When the army is divided, the army marker flickers.

### 13. Save modes (agreed)

| | Normal | Hardcore | Iron |
|---|---|---|---|
| Chapter autosaves | One file per completed chapter, all kept | None; only the start of the current chapter | Same as Hardcore |
| Mid-battle saving | Allowed | Suspend only | Suspend only |
| On game over | Load any save | Restart from the start of the chapter | A read-only summary of the run is written, with the route revealed. The save can no longer be used to progress. |

### 14. Open questions

- **House reaction to the army as a whole.** Currently a house follows only its head. Recommended: a house leans one step more hostile while the army is 3 or more sectors from its home, with starting stances computed under the same rule.
- **Company pull strength.** At the agreed values it accounts for about 2-5% of belief movement in simulation. At 3x it is about 14%.
- **Making the floor exact under scoped crossroads.** The floor held in every clamped run with army-wide pushes. With scoped crossroads and randomly chosen scopes, a few percent of simulated runs can reach fewer than 4 endings. Authored Act 3 scopes should allow an exact check, which is not built or tested.
- Recruit schedule and starting cast for the 60-character roster.
- Chapter-by-chapter layout and the location atlas.
- New Game Plus (more recruits and map variants). Parked.

### 15. Rework this design implies

- Replace the 5-chapter content and everything keyed to it: `world_lore.py`, `level_scaling.py`, `story.py`, support unlocks, the recruit schedule and combat balance.
- Remove the revive of fallen units in `save_state.chapter_complete`.
- Add per-chapter autosave files and the three save modes.
- Grow the atlas to about 58 layouts and build map-validation tooling.

### Implementation status

| Piece | State |
|---|---|
| `python/belief_drift.py` | Built: weights, pushes, scoped crossroads, sectors, divided check, ending floor. Tests in `tests/test_belief_drift.py` |
| `python/houses.py` | Built: stances, succession, optional army-gap rule (off by default). Tests in `tests/test_houses.py` |
| Game integration | Not started. Nothing in the game imports either module |
| Simulation visualisations | `markdown/belief_drift_visualization.html` (charts) and `markdown/belief_drift_playthrough.html` (animated). These are snapshots from tuning and predate some values above |

---


## Module Architecture (Verified Against Real Imports — Gap #10)

⚠️ **This diagram is built from the actual `import` statements in every `.py` file** (via a scripted audit, not hand-drawn from memory), so it reflects real coupling rather than an idealized layer diagram. It was created July 25, 2026 as part of closing Gap #10, and it surfaced real bugs along the way — see "Known Broken Import Paths" below.

### Foundation Layer (No Intra-Project Dependencies)

These modules only import stdlib/pygame — nothing else in this project. They're the safe, dependency-free base everything else builds on:

```
elements.py          weapons.py            units.py
class_name_migration.py   world_lore.py    story.py
character_roster.py  support_conversations.py   maps.py
difficulty.py         cutscene_system.py    enemy_ai.py
map_engine.py main_menu.py          rest_day.py
rest_system.py        character_portrait.py assets.py
ui_constants.py  ui_logger.py  ui_sfx.py
```

### Core Logic Layer (Depends Only on Foundation)

```
class_tree.py ──────────┬──→ elements.py
                         └──→ weapons.py

items.py ────────────────┬──→ elements.py
                          └──→ weapons.py

skills.py ────────────────┬──→ elements.py
                          └──→ weapons.py

level_scaling.py ─────────┬──→ elements.py
                          ├──→ weapons.py
                          └──→ class_name_migration.py

combat.py ────────┬──→ elements.py
                          └──→ weapons.py

promotion.py ─────────────┬──→ class_tree.py
                          └──→ units.py

save_state.py ───────→ units.py

character_portrait_registry.py ──→ character_portrait.py
```

### UI/Rendering Layer (Depends on Core Logic — Requires pygame)

```
character_profile_panel.py ──┬──→ character_portrait.py
                              ├──→ ui_constants.py
                              └──→ ui_panel.py

ui_panel.py ─────────────→ ui_constants.py
                                    (+ lazy: map_engine.py, see below)

ui_combat_animator.py ───→ ui_constants.py
                                    ui_sfx.py

tactics_mode_{audited,complete,updated}.py ──┬──→ character_portrait.py
                                              ├──→ character_portrait_registry.py *
                                              ├──→ character_profile_panel.py
                                              ├──→ cutscene_system.py
                                              ├──→ save_state.py
                                              ├──→ ui_combat_animator.py
                                              ├──→ ui_constants.py
                                              ├──→ ui_logger.py
                                              ├──→ ui_panel.py
                                              └──→ ui_sfx.py
```
\* `character_portrait_registry.py` is only imported by `tactics_mode.py`, not by the two archived variants — one of several small differences between the three near-duplicate `tactics_mode_*.py` files that existed before consolidation. **Resolved:** one of the three variants was promoted to become the canonical `tactics_mode.py` (full feature parity with the other two, zero dead imports, DRY helper extraction); the other two are archived as `tactics_mode_LEGACY_updated.py`/`tactics_mode_LEGACY_complete.py`, kept for reference only. See `MAINTENANCE_LOG.md`.

### Deliberate Lazy/Deferred Imports (By Design, Not a Bug)

Several modules use function-local (not top-of-file) imports specifically to avoid circular dependencies:

```python
# character_roster.py's get_promotion_tree() lazily imports class_tree
# — because class_tree.py doesn't import character_roster.py, this avoids
# a cycle only if character_roster ever needed class_tree at module load time
def get_promotion_tree(character_id):
    import class_tree
    ...

# items.py's build_starting_inventory() / validate_item_weapon_links()
# lazily import character_roster — the reverse relationship (items needing
# roster data on demand, not at load time) avoids items.py <-> character_roster.py
# ever needing each other at import time
def build_starting_inventory(character_id):
    import character_roster
    ...
```

This is a legitimate, intentional pattern in this codebase — don't "fix" a lazy import into a top-level one without checking whether that would actually introduce a circular import.

### ⚠️ Known Broken Import Paths (Found & Partially Fixed — Gap #10)

Auditing every import (including lazy ones) for this diagram surfaced **7 lazy imports referencing a `core.` package that has never existed** in this flat file layout — the same root cause as the original Item #7b fix (`save_state.py`'s `from core.units import ...`), but in code paths that don't run at module import time, so they weren't caught by the test suite until now.

**Fixed (July 25, 2026 — safe, unambiguous renames matching the established `core.X` → `X_updated`/`X_audited` convention):**

| File | Was | Fixed To |
|------|-----|----------|
| `combat.py` (TYPE_CHECKING only — harmless at runtime, wrong for static type checkers) | `from core.units import Unit` | `from units import Unit` |
| `map_engine.py`'s `ChapterMap.reachable()` | `from core.units import Unit` | `from units import Unit` |
| `ui_panel.py` (terrain tile rendering) | `from core.map_engine import TERRAIN` | `from map_engine import TERRAIN` |
| `tactics_mode.py` (asset loading, and its two now-archived draft variants) | `from assets import AssetRegistry` | Already correct in all three — no fix needed here |

**NOT fixed — no real replacement data exists (flagging, not fabricating content):**

| File | Broken import | Why it can't be safely auto-fixed |
|------|---------------|-------------------------------------|
| `units.py`'s `Unit.level_up()` | `from core.unit_classes import CLASS_GROWTHS` | **This is a confirmed, reproducible crash in core gameplay** — any unit leveling up (`gain_exp()` past a threshold) raises `ModuleNotFoundError`. No `CLASS_GROWTHS` dict, nor any per-class stat growth-rate table, exists anywhere in this codebase under any name. This is real game-design content (growth percentages per stat per class) that was never created, not a simple rename. See `tests/run_tests.py`'s `test_known_issue_level_up_crashes_without_class_growths` — it intentionally asserts the current broken behavior so this can't silently regress further or silently get fixed without the fix being noticed. |
| `ui_combat_animator.py`'s `_draw_combatant()` | `from core.unit_classes import CLASSES` | Same missing-source-data problem as above — no `CLASSES` lookup dict (sprite/portrait metadata per class) exists anywhere to redirect this to. Pygame-dependent, so untested by the core suite either way. |
| `ui_panel.py` (a second, different method from the one already fixed above) | `from core.unit_classes import CLASSES` | Same as above. |

**If you're picking up work on this project:** designing `CLASS_GROWTHS` (stat growth rates per class, typically percentages like `{"strength": 45, "skill": 30, ...}` per the pattern `level_up()` already expects) and a `CLASSES` metadata dict (whatever `ui_combat_animator.py`/`ui_panel.py` need for rendering) are real, scoped pieces of design/content work — not something that should be invented ad hoc by whoever happens to be fixing an unrelated bug next.

### ⚠️ Known Unwired Subsystems (Found & Confirmed — Gap #11)

Building integration tests that exercise real cross-module gameplay flows (Gap #11) surfaced a **recurring pattern**: several subsystems are cleanly designed, fully documented (`API_REFERENCE.md`), and never actually invoked by any real gameplay code path. This is the same class of issue as the `CLASS_GROWTHS` crash above, but these two don't crash — they just silently do nothing, which is arguably easier to miss.

**Support conversation bonuses have zero effect on combat.** `support_conversations.py` defines a `mechanical_bonus`/`bonus_amount` per support rank (e.g. `"crit_chance"`, `+5`). Confirmed directly: two otherwise-identical units produce **byte-identical** `combat.build_forecast()` output whether or not they have a maxed support rank with their partner. None of `units.py`'s `hit_rate()`, `effective_atk()`, `crit_rate()`, `crit_avoid()`, `avoid()`, or `effective_def()` ever reads `Unit.support_tiers`.

**Difficulty/level scaling is never applied to anything.** `difficulty.py`'s `scale_enemy_level()`, `scale_enemy_stats()`, `scale_player_experience()`, and `level_scaling.py`'s `apply_difficulty_scaling()` are all cleanly written and documented — and confirmed via a full source scan to have **zero callers anywhere outside their own defining module**. There is no code path in this project that actually scales an enemy or the player's experience gain based on difficulty, despite `GameDifficulty` (EASY/NORMAL/HARD/LUNATIC) being a fully fleshed-out, locked design decision (see "Testing & Quality Assurance" below). Note also that `level_scaling.py` defines its *own*, unrelated `scale_enemy_stats(base_stats, level, class_name)` function — a name collision with `difficulty.py`'s `scale_enemy_stats(stat_value, difficulty)` — and that function is *also* uncalled by anything else.

**Neither of these was fixed.** Wiring a support bonus into combat requires a real design decision (which stat does `"crit_chance"` modify, and by how much relative to other crit sources already in play?); wiring difficulty scaling in requires deciding where in the enemy-spawn/turn-start flow it should apply. Both are covered by honest "known-issue" regression tests (`tests/run_tests.py`'s `test_known_issue_support_bonus_not_wired_into_combat` and `test_known_issue_difficulty_scaling_has_no_callers`) that **intentionally assert the current unwired state** — if either system gets wired in later, its test will start failing, which is the correct signal to update it, not a regression.

**Pattern to watch for:** this is now the *third* confirmed instance (after `CLASS_GROWTHS` and these two) of a well-designed, well-documented subsystem in this codebase that was never connected to the actual game loop. If you're auditing further, treat "does this system have a real caller?" as seriously as "does this system have correct data?" — this codebase's failure mode isn't broken logic, it's disconnected logic.

### ⚠️ Known Data & Balance Issues (Found & Confirmed — Gaps #13-#14)

Cross-checking `character_roster.py` against the locked campaign structure, and `class_tree.py` against `level_scaling.py`'s actual boss data, surfaced two more confirmed issues — this time data/balance mismatches rather than missing wiring.

**4 characters have an unreachable `recruitment_chapter`.** `character_roster.py` gives Ysolde, Osgood, Merrow, and Bertram — 4 of the original "six new characters" added in the very first implementation pass — `recruitment_chapter=6`. The campaign is locked at 5 chapters (see "Campaign Structure" below). **These 4 characters are currently impossible to recruit in the shipped game.** This was **not fixed**: the correct fix requires deciding which chapter each of these four should actually join (most likely 4 or 5, based on where the other new characters land — Percival and Hilde are both Chapter 4), which is a real content/pacing decision, not a mechanical rename. Covered by an honest known-issue test (`tests/run_tests.py`'s `test_known_issue_characters_have_unreachable_recruitment_chapter`) that intentionally asserts these 4 specific characters are still broken; it will fail (correctly) if the list changes for any reason, including a fix.

**Promotion level gates exceed the final boss's level.** `class_tree.py`'s tier-1 promotions require `min_level=10`; tier-2 requires `min_level=20`. But `level_scaling.py`'s `BOSSES` data shows the **Chapter 5 (final) boss is only level 7** — lower than even the tier-1 promotion threshold. Even setting aside the `CLASS_GROWTHS` crash (which currently makes leveling impossible at all), the numbers themselves don't line up: as currently balanced, a character following the intended chapter-by-chapter difficulty curve would never reach level 10, let alone 20, by the time the story ends. This is very likely a leftover of the same pre-5-chapter-lock design assumptions that produced `level_scaling.py`'s `calculate_expected_player_level()` (which returns `level == chapter_number`, clearly written for a much longer campaign) — the class tier `min_level` values were probably set assuming a 15-20+ chapter campaign and never rescaled after the lock to 5. Not fixed for the same reason as the others: rebalancing either side (boss levels up, or promotion gates down) is a real game-balance decision. Covered by `test_known_issue_promotion_level_gates_exceed_final_boss_level`.

**`level_scaling.py`'s entire module — not just the difficulty-scaling parts above — has zero external callers (Gap #14).** Extending the difficulty-scaling finding: cross-checking every function in `level_scaling.py` (`calculate_enemy_level`, `calculate_boss_level`, `get_chapter_scaling`, `scale_enemy_hp`, `get_boss_definition`, `get_reinforcement_schedule`, etc. — 9 functions total) found **none of them are called by anything outside the module itself.** This includes `get_boss_definition(chapter)`, which is the function you'd expect a map/battle-setup routine to call when actually spawning a chapter's boss. Cross-referencing against `maps.py`'s hardcoded `EnemyUnit.level` values confirms they drift independently — e.g. Chapter 2's map enemies are levels 2–3 while `calculate_enemy_level(2)` predicts 1 and the boss formula predicts 4 (no Chapter 2 map enemy is anywhere near level 4). `maps.py` was written with its own, separately-chosen level numbers, not generated from or validated against `level_scaling.py` at any point. Covered by `test_known_issue_level_scaling_module_has_no_callers`.

**A minor, real off-by-one: the Chapter 1 boss's level doesn't match its own module's formula (Gap #14).** `calculate_boss_level(1)` returns 3 (`calculate_expected_player_level(1) + 2` = `1 + 2`), but `BOSSES[1].level` is actually 2. Chapters 2–5 all match their formula exactly. Not fixed because it's unclear which side is "correct" without a balance call (bump the boss to 3, or leave it at 2 and special-case Chapter 1 in the formula) — flagged, not guessed. Covered by `test_known_issue_chapter_1_boss_level_off_by_one`.

**Boss stats never vary by difficulty (Gap #14).** `BossDefinition` has no difficulty-related field at all, and `get_boss_definition(chapter)` takes no difficulty parameter — a boss hits exactly as hard on Easy as on Lunatic. `level_scaling.py`'s own `apply_difficulty_scaling(value, difficulty, multiplier_type)` function is fully implemented and ready to scale a value like `boss.level` or an entry in `boss.stat_bonuses` — it's just never called on boss data anywhere, consistent with the "no callers" finding above. Covered by `test_known_issue_boss_stats_never_vary_by_difficulty`.

**All findings reinforce the same "Pattern to watch for" above** — but where `CLASS_GROWTHS`/support-bonuses/difficulty-scaling are about code that was never *connected*, the recruitment-chapter and promotion/boss-level findings are about numbers that were never *reconciled* after the 5-chapter lock decision, and the Gap #14 findings show the disconnection goes deeper than difficulty alone: `level_scaling.py` as a whole is a fully-built, unused module sitting next to `maps.py`'s independently-hand-tuned enemy placements. If you're rebalancing the game, treat every level/chapter-count assumption as suspect until checked against the current 5-chapter, `level_scaling.py`-driven reality — not just the promotion tree and enemy data covered here.

---

## Campaign Structure: 5 Chapters (Superseded)

> **Superseded December 2026.** The campaign is now 28 chapters. See "Current Design: Belief-Driven Campaign" at the top of this file. The text below describes what the current code still implements.

**Decision:** The game campaign is **5 chapters**, not 8–10.

**Rationale:**
- `world_lore.py`'s `GAME_TIMELINE` defines exactly 5 chapters (Ch1: Invasion Begins → Ch5: Final Battle)
- `level_scaling.py`'s `BOSSES` dict provides complete boss encounters for all 5 chapters
- All story systems (`story.py`, `support_conversations.py`, `level_scaling.py`) use 5-chapter scope
- No `story_sequences_expanded.py` or later chapter files exist in the project

**Historical context:**
Earlier design documents (`STORY_REVISION_NOTES.md`) referenced Chapters 6–8 with fixes like "Ch7 Outro: The King's Visit". These were design *experiments* that never made it to code. When 5-chapter scope became final, those notes weren't cleared out; they should be treated as archive material only.

**What this means:**
- All story beats (cutscenes, recruits, artifact introductions, family reveals) must fit within Chapters 1–5
- No pull-requests expanding to 6+ chapters without a separate redesign (different enemy rosters, more boss encounters, expanded support unlock trees, etc.)
- If a future design wants to expand the campaign, it must start fresh with new chapter data, not patch over this 5-chapter foundation

---

## Character Story Roles: Three Categories

**Decision:** Characters are classified by their story presence to disambiguate "optional" (which can mean several things).

### Category A: Core Recruits (Story-Critical)

**Definition:** Appears in mandatory story scenes; essential to the plot.

**Members:**
- Elena (protagonist)
- Marcus (Chapter 1 ally)
- Lyra (Chapter 2 recruit, magical backing)
- Sylvie (Chapter 2 mentor, story voice)
- Dimitri (Chapter 4 recruit, Greystone commander)
- Victor (Chapter 5 late recruit, family mystery payoff)
- Roland (Chapter 5 ally, King's Visit scene)

**Story presence:** Each has at least one mandatory chapter beat or cutscene, and their recruitment is wired into chapter progression.

### Category B: Major Optional (Story-Driven But Not Mandatory)

**Definition:** Has support conversations and story flavor; can be skipped mechanically but is designed as part of the narrative (not just random reinforcements).

**Members:**
- Garrett (recruitable, has family thread with Uncle Corwin traitor plot)
- Celeste (recruitable, has major story beats with Aria re: Darkwood fire)
- Aria (recruitable, has family mystery and artifact reveal)
- Percival, Hilde, Ysolde, Osgood, Merrow, Bertram (6 elemental/specialist recruits, each with support conversations and backgrounds)

**Story presence:** Each has support conversations and character backgrounds that flesh out the world; some (like Celeste/Aria) have wired-in cutscene triggers in `story.py` even though the player could theoretically miss them.

### Category C: Mechanical Only (No Story Presence)

**Definition:** Recruitable but with no story scenes, background, or narrative footprint.

**Members:** *Currently: None* (all 21 playable characters have at least support conversations)

---

## Enemy Generic Naming vs. Player Class Names

**Decision:** Enemy troops use lowercase generic archetypes (`"archer"`, `"knight"`, `"mage"`); player units use historical class names (`"Yeoman"`, `"Man-at-Arms"`, `"Thaumaturge"`).

**Rationale:**
- **Player characters** are named individuals with careers and personal arcs → use distinctive class names (Cavalier, Chaplain, Savant)
- **Enemy troops** are faceless combatants, generically described → use archetypal role names (archer, knight, mage)
- This distinction reinforces the narrative: you're recruiting *people*, fighting *soldiers*

**Implementation:**
- `maps.py` enemy definitions use lowercase: `unit_class="archer"`, `unit_class="knight"`
- `character_roster.py` player definitions use titlecase: `unit_class="Yeoman"`, `unit_class="Man-at-Arms"`
- `enemy_ai.py` tolerates both naming schemes when identifying healer/ranged priority targets (lines that check for both old and new class names)

**Note for future contributors:**
If you add a new playable class or rename an enemy archetype, keep this distinction consistent. The gap between lowercase-enemy and titlecase-player is intentional design, not a bug.

---

## Promotion System: 120 Total Classes in 3 Tiers

**Decision:** Promotion tree has 9 base classes → 27 tier-1 promotions → 84 tier-2 specializations (120 total).

**Mechanics:**
- Every character starts in one of 9 base classes (Cavalier, Man-at-Arms, Yeoman, Chaplain, Footpad, Thaumaturge, Savant, Conjuror, plus Artificer for Bertram)
- At level 10+, each character can promote to a tier-1 class (3 per base, so 27 total)
- At level 20+, can promote again to a tier-2 specialization (varies by line, but total 84)
- Promotion requires a `master_seal` item and meeting the promotion requirements
- Each tier confers stat bonuses (formula-driven from weapon type focus in `class_tree.py`'s `WEAPON_STAT_FOCUS` dict)

**Implementation:** `class_tree.py` (structure), `promotion.py` (mechanics)

---

## Elemental Magic: 6 Elements in Team-Cycle (Not the 3-Type Triangle)

**Decision:** Magic uses 6 elements (Fire, Wind, Water, Light, Dark, Earth) arranged in a team-cycle matchup system, not a rock-paper-scissors triangle.

**Matchup Logic:**
- Fire → Wind → Water → Fire (primary cycle, 3 elements)
- Light → Dark → Light (secondary cycle, 2 elements)
- Earth is neutral (doesn't win or lose to any element, used for support/utility tomes)

**Why not rock-paper-scissors?**
- 5-type system (Sword/Axe/Lance + Magic + Healers) handled physical matchups; elements are magical only
- Team-cycle creates dynamic threat assessment: not "always use water mage", but "water is good here because enemies are mostly fire"
- Earth-neutral tomes create specialized support roles (healing that doesn't commit to a magical matchup)

**Implementation:** `elements.py`, used in `combat.py`'s `weapon_triangle_bonus()` function

---

## Legendary Artifacts: Four, All With Chapter Beats

**Decision:** Four legendary artifacts (Blade of Dawn, Sacred Flame, Heart of Healing, Silk of the Fae) are canon story items with narrative introduction scenes.

| Artifact | Holder | Chapter Beat | Mechanic |
|---|---|---|---|
| **Blade of Dawn** | Victor | Ch5 recruitment + reveal | +3 STR, +2 SKL when equipped |
| **Sacred Flame** | Theron | Ch4 Church quest | +3 MAG, +2 LCK when equipped |
| **Heart of Healing** | Lyra | Ch2 recruitment (implicit) | +2 HP heal, +1 RES when equipped |
| **Silk of the Fae** | Aria | Ch5 Darkwood scene + artifact find | +1 DEF, +3 RES when equipped |

All four are introduced and thematically tied to their holder's arc rather than generic pickups. This prevents the "legendary item feels like a random drop" problem.

---

## Kael, Cole, Iris, Senna: All Core or Major Optional

**Decision:** All four have or will have story presence (no "mechanical only" players allowed).

**Current state:**
- **Cole:** Major optional (Ch1 companion, support conversations, sibling-reveal scene with Senna in Ch5)
- **Senna:** Major optional (Ch1 companion, support conversations, sibling-reveal scene with Cole in Ch5, identity: Cole's missing sister under assumed name)
- **Iris:** Major optional (Chapter 4 recruit, identity as Roland's daughter, Ch5 cutscene with Victor revealing family connection)
- **Kael:** Needs clarification — currently has no family/secret thread of his own

**Next steps for Kael:**
- Either: Create a support-conversation thread or background secret for Kael
- Or: Document him explicitly as "mechanically strong but narratively minimal" (unlike the others, he's just a solid soldier, not a mystery)

---

## Testing & Quality Assurance

**Decision:** A pytest test suite will validate core systems before release.

**Coverage areas:**
1. Module imports (every .py file imports without error)
2. Data structure validation (roster count, class tree size, etc.)
3. Core mechanics (combat calculations, promotion math, support point gains)
4. Save/load round-trip (state persists correctly)

**Rationale:** The project has had subtle bugs (dataclass field ordering, missing imports, typos in field names) that survived into delivery. Automated tests catch these before deployment.

---

## Save System: Version 2, Migration-Ready

**Decision:** Save format is versioned to allow future changes without breaking old saves.

**Current state:** SAVE_VERSION = 2 (includes skill system fields; v1→v2 migration exists)

**If you change the save format:**
1. Increment `SAVE_VERSION` in `save_state.py`
2. Add migration logic to `_migrate_save()` function
3. Update this document with the new schema

This prevents accumulating technical debt ("sorry, your old saves don't work anymore").

---

## Naming Decisions: Historical Class Names (Why They Changed)

**Old System (Pre-Rename):** Swordmaster, Knight, Archer, Cleric, Sage, Mage, Rogue, Paladin

**New System (Current):** Cavalier, Man-at-Arms, Yeoman, Chaplain, Footpad, Thaumaturge, Savant, Conjuror, Artificer (9 base classes)

**Why the change?**
The old names fit a high-fantasy sword-and-sorcery tone but were generic enough to confuse with archetypes (is "Knight" a job or a social rank?). New names are historical (medieval, Tudor-era professions) and less ambiguous: Yeoman is unmistakably a military rank; Thaumaturge is unmistakably a spellcaster with a specific tradition.

**Impact:**
- Player-facing: More distinctive character progression (recruiting a Yeoman who becomes a Pursivant feels different from recruiting a generic Archer)
- Code-facing: Old markdown and comments reference the old names as context/history; these were left alone to preserve documentation of *why* the change happened
- Enemy-facing: Generic enemy mobs still use old lowercase archetypes (archer, knight) as design choice (see "Enemy Generic Naming" section above)

---

## Where Design Decisions Are Locked vs. Open

**🔒 Locked (Redesign Required to Change):**
- 28-chapter, three-act campaign scope (replaced the 5-chapter lock, December 2026)
- 9 base → 27 tier-1 → 84 tier-2 class tree (120 total)
- 6-element team-cycle magic system
- Roster of about 60 characters, to be designed (replaced the 21-character lock, December 2026)

**🔓 Open (Can Extend Without Redesign):**
- Support conversation content (add more branches, new S-rank outcomes, etc.)
- Weapon/item balance (can tune stats within `class_tree.py`'s `stat_bonus` system)
- Enemy difficulty and rosters per chapter (difficulty.py already supports multiple presets)
- Map layouts (add new maps to chapters without changing chapter structure)
- QoL UI features (save anywhere, fast-forward, etc.)

---

## Document Maintenance

**Last Updated:** December 15, 2026 (added the belief-driven campaign design; previous update July 17, 2026)

**Next review:** After full test suite is added (Item #8) — re-evaluate if any decisions need clarification based on test findings.
