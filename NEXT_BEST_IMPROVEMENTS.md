# Tactics RPG — Best Next Improvements

*A fresh, prioritized synthesis based on reading the codebase (16.3k lines across 90+ modules), running the test suite (61/61 passing), and cross-checking the project's ~30 existing audit/design docs against what the code actually does today.*

---

## TL;DR

The game's **systems are unusually deep** (120-class promotion tree, elemental matchups, support conversations, difficulty scaling) and the **self-auditing culture is excellent** — few hobby projects track their own gaps this honestly. The biggest opportunities now are not "add more features," they're:

1. **Make the huge amount of already-built content actually reachable in play** (a lot of systems are wired to data but not to the player-facing loop).
2. **Collapse documentation and code duplication** before it causes a real regression.
3. **Convert "we decided X" docs into enforced tests** so decisions can't silently drift again.
4. **Spend the next content pass on juice and feedback, not more systems** — the framework docs already reach this conclusion; this doc just prioritizes it.

---

## 1. Fix the "docs vs. code" drift (do this first — it's cheap and de-risks everything else)

Multiple top-level docs (`MANIFEST.md`, `GAP_ANALYSIS.md`) list issues as **open** — support bonuses not affecting combat, difficulty/level scaling never called, promotion gates exceeding the final boss's level — that the current code and `run_tests.py` show are **already fixed** (`combat.py` takes `attacker_supporters`/`defender_supporters`; `tactics_mode.py` calls `get_scaled_enemy`/`get_scaled_boss`; the test suite explicitly asserts "Promotion level gates reachable before final boss"). That means:

- Anyone reading `MANIFEST.md` today will believe the game is more broken than it is, and may "fix" things that are already fixed.
- There's no single source of truth for "what's actually true right now."

**Recommendation:** Delete or archive the superseded status sections in `MANIFEST.md`, `GAP_ANALYSIS.md`, `GAPS_EXECUTIVE_SUMMARY.txt`, `PROGRESS_TRACKER.md`, and `IMPLEMENTATION_COMPLETE.md` into a single `docs/archive/` folder, and keep **one living doc** (`CURRENT_IMPLEMENTATION_STATUS.md` looks like the right candidate) that `run_tests.py` output feeds directly. Everything else becomes historical record, not instructions.

## 2. Consolidate duplicate/legacy code before it bites you

The repo currently ships:
- `tactics_mode.py` **and** `tactics_mode_LEGACY_updated.py` **and** `tactics_mode_LEGACY_complete.py` (three versions of the core game loop, 465–623 lines each)
- `character_roster.py` **and** `character_roster_patch.py`
- `items.py` **and** `items_patch.py`
- `skills.py` **and** `skills_patch.py`
- `level_scaling.py` **and** `level_scaling_patch.py`
- `MANIFEST.md` itself flags that `character_roster_patch.py` still independently redefines the same 4 characters that were already fixed in `character_roster.py` — a live duplicate-source-of-truth bug, not just a hygiene issue.

**Why this matters:** every duplicate pair is a place where a future edit can go into the file nobody imports, silently doing nothing (this has already happened once, per the manifest note above).

**Recommendation:**
- Grep for every `import` of the `_LEGACY_` and `_patch` files. Anything with zero real importers, delete outright.
- Anything still imported, merge into the canonical module and delete the patch file same-day.
- Add a lightweight CI/test check (`run_tests.py` already has the scaffolding) that fails the build if two modules define the same character ID, class ID, or item ID with different data — this turns the class of bug the manifest found into something that can never come back silently.

## 3. Surface content that's built but not reachable in the player loop

Several systems are fully data-modeled but per the project's own audits have historically had thin or zero wiring into the moment-to-moment game:

- **Support conversations → combat bonuses**: now wired (good), but worth a real-unit regression test (not just the mock-unit harness mentioned in `combat.py`) so it can't silently break again.
- **Difficulty/level scaling**: now called from `tactics_mode.py`, but confirm it's exposed as a *visible* pre-battle or menu setting, not just a backend parameter — players can't appreciate balance work they can't see or choose.
- **Elemental magic, weapon triangle, class-tree promotions**: rich systems (`elements.py`, `class_tree.py`'s 120 classes) — worth an audit pass confirming the UI actually *teaches* these systems in-battle (forecast panel, tooltips) rather than only computing them under the hood. A system a player can't perceive doesn't add depth, it adds confusion.

**Recommendation:** Do one "playability pass" per major system: pick each of combat forecasting, elemental matchups, and the promotion tree, and verify a first-time player can see *why* a number is what it is (e.g., "+15% dmg: fire vs. wind" shown in the UI), not just that the math is correct in code.

## 4. Performance: fix the O(n) unit-lookup hot path

`PERFORMANCE_AUDIT.md` flags that unit lookup by grid position is O(n) over all units on the map. With only 10–20 units this is currently harmless, but it's exactly the kind of thing that becomes a real frame-time cost the moment maps grow or AI does wide lookahead (e.g., enemy AI evaluating many tiles per turn, which `enemy_ai.py` at 669 lines suggests it might already be doing).

**Recommendation:** Replace the linear scan with a `dict[(x, y), Unit]` position index maintained alongside the unit list, updated on move/death. This is a small, low-risk change with an outsized payoff once map size or AI lookahead depth grows — do it now while it's cheap, not after it's a profiler finding.

## 5. Turn design docs into tests, not prose

The project already does this well in places (`run_tests.py` encodes "recruitment chapters reachable," "promotion gates reachable before final boss," "boss stats vary by difficulty" as executable assertions instead of just claims in a doc). That pattern should be extended to the things still only described in markdown:

- `FAMILY_RELATIONSHIPS_GUIDE.md` / `SIDE_CHARACTERS_AND_FAMILY_TREE.md` — assert every referenced family relationship has matching entries on both characters, not just documented intent.
- `ELEMENTAL_MAGIC.md` — assert every element has a defined matchup against every other element (no silently-neutral pairs).
- `ITEM_WEAPON_LINKING_GUIDE.md` — assert every weapon referenced in `class_tree.py`'s `weapons` lists actually exists in `weapons.py`/`items.py`.

**Recommendation:** Each existing "guide" doc is a checklist waiting to become a test. This is the single highest-leverage way to keep the project's excellent self-auditing habit from decaying as it scales past one contributor.

## 6. Design-level: follow through on the project's own "fun vs. friction" conclusions

`FUN_VS_FRICTION_DESIGN_FRAMEWORK.md` and `TACTICS_GAME_FRICTION_ANALYSIS.md` already did the hard thinking here and landed on a good framework: unavoidable tactical friction (positioning, weapon triangle, permadeath tension) is the *point* and should be preserved; avoidable administrative friction (menu depth, redundant confirmations, unclear stat deltas) should be cut. Given that analysis already exists and is sound, the actionable next step is narrower than "read the friction doc again":

- Pick the **top 3 friction points** those docs identify as "avoidable" (rather than re-deriving them) and ship fixes for those specifically in the next pass, instead of adding new systems.
- Resist the urge that a large audit trail can create — treating "more analysis" as progress. This project has ~10 documents analyzing gaps/friction/architecture already; the marginal value of a new audit doc is now much lower than the marginal value of picking one and executing.

## 7. Smaller, concrete fixes worth doing opportunistically

- **`run_tests.py` at 1,304 lines is larger than any production module** (`character_roster.py` at 892 is the next largest). Consider splitting it into `tests/test_story.py`, `tests/test_combat.py`, `tests/test_progression.py` — it'll be much easier to tell what broke from a CI failure line number.
- **`character_portrait_registry.py` / `character_portrait.py` / `PORTRAIT_*` docs (4 separate guides)**: this looks like the area with the most documentation-to-code ratio in the project. Worth confirming all four docs are still needed or can be merged into one `PORTRAITS.md`.
- **Save files in the shipped zip** (`saves/save_77.json`, `saves/save_99.json`): fine for local dev, but make sure `saves/` is gitignored so player save data doesn't accidentally ship in distribution builds.

---

## Suggested order of operations

| Priority | Item | Effort | Payoff |
|---|---|---|---|
| 1 | Doc/code drift cleanup (§1) | Low | High — prevents wasted work immediately |
| 2 | Delete/merge legacy & patch files (§2) | Low–Med | High — closes a live duplicate-data bug |
| 3 | O(n) position lookup fix (§4) | Low | Med — cheap insurance against future slowdown |
| 4 | Convert guide docs to tests (§5) | Medium | High — compounding, prevents future drift |
| 5 | Playability pass on hidden systems (§3) | Medium | High — this is where players actually feel quality |
| 6 | Execute top-3 friction fixes from existing analysis (§6) | Medium | High — direct player experience |
| 7 | Housekeeping (§7) | Low | Low–Med |

The common thread: **this project doesn't need more design documents or more systems — it needs the excellent thinking already on record to be consolidated, enforced by tests, and finished in the code.**
