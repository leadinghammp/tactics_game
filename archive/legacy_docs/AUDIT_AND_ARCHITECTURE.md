# Full System Audit & New Architecture

Audits `skills.py`, `items.py`, `character_roster.py`, `level_scaling.py`, and `story.py` against everything designed in this project (weapon pentagon, elemental team-cycle, 124-class tree, new characters, family tree) and delivers the code that closes every gap found. Seven new files, all tested and runnable, in `/code`.

---

## 1. AUDIT FINDINGS

### Critical — code bugs, not just missing features
| # | File | Finding |
|---|---|---|
| 1 | `items.py` | `IRON_DAGGER` is defined with `weapon_type=WeaponType.SWORD`. Not a design gap — an actual bug. `WeaponType.DAGGER` doesn't exist in the enum at all, so the dagger has been silently typed as a sword since the file was written. |
| 2 | `items.py` | `WeaponType` enum comment literally says `"Weapon types for triangle"` — the code was written assuming a 3-type triangle and never updated even for the original Sword/Lance/Axe/Bow/Tome/Staff set, let alone the 5-type pentagon finalized in design. `HAMMER` doesn't exist at all. |
| 3 | `level_scaling.py` | Chapter 1 boss `"Captain Marcus of Ashford"` collides with the permanent ally `Marcus`. Confirmed in the earlier naming audit; never actually fixed in code until now. |

### Structural — missing hooks, not bugs, but nothing could be built on top of them
| # | File | Finding |
|---|---|---|
| 4 | `skills.py` | `Skill` has no `weapon_type` and no `element` field. The melee pentagon and the elemental team-cycle chart — both fully designed — have had nowhere to attach to actual combat data. Every skill's typing has been implicit in its name only (`"Fire"`, `"Wind"`) with zero machine-readable link to a chart. |
| 5 | `skills.py` | `class_required` only ever covers `swordmaster/archer/mage/sage/cleric/paladin/rogue` — **`"knight"` has zero skills anywhere in the file**, despite Garrett and Dimitri both being Knights from Chapter 1/5. Confirmed independently in both the story audit and this one. |
| 6 | `skills.py` | `"Lightning"` still exists as a skill name and as a `FUSION_RECIPES` key (`("fire", "lightning")`) — never renamed to Water despite that being finalized two design passes ago. |
| 7 | `skills.py` | No Earth or Dark skill exists as real data. Dark Mage Corvus and the Warlock class path have only ever been flavor text — there's nothing for either to actually cast. |
| 8 | `character_roster.py` | All 15 characters use the pre-rename class strings (`Swordmaster`, `Paladin`, etc.) — none reflect the 8 historical class names finalized in the class-hierarchy pass. |
| 9 | `character_roster.py` | `family_relationships: dict` has existed on `CharacterRoster` since the original file — every single character has it set to the default empty `{}`. The family tree (Iris/Roland/Victor, Aria/Celeste/Darkwood) was fully designed but never once written into actual data. |
| 10 | `character_roster.py` | Six characters created to fill weapon/magic mastery gaps (Percival, Hilde, Ysolde, Osgood, Merrow, Bertram) don't exist in the roster at all yet. |

---

## 2. NEW ARCHITECTURE

### Why two new modules instead of patching in place
`elements.py` and `weapons.py` are genuinely new — there was no elemental-matchup or weapon-matchup **logic** anywhere in the codebase before, only flavor names. Rather than bury this inside `skills.py` or `items.py`, it's split out because both charts are referenced from multiple places (Skill, Weapon, and eventually combat/damage calculation) and because keeping the chart data + validation in one place means it can never drift between files the way the class-name and Lightning/Water rename already had.

Each module ends with a `validate_*()` function and an `assert` that runs on import — if anyone edits the chart later and breaks the symmetry (e.g. gives an element 3 wins instead of 2), the import itself fails loudly instead of silently producing bad damage numbers.

### Why "_patch" files instead of editing the originals in place
Matches the pattern this project already used (`story_sequences_revised.py` superseding `story_sequences_expanded.py`) — safer for a codebase you're not looking at directly, reviewable as a diff, and every patch file documents *why* each change exists in its own docstring rather than silently overwriting history.

### `Weapon.element` — one field, big consequence
Previously a Tome was just `WeaponType.TOME` with a name like `"Fire Tome"` — the element was human-readable only. Adding `element: Optional[Element] = None` to `Weapon` (only meaningful for Tomes) is what actually lets a Fire Tome and a Water Tome be mechanically different items rather than reskins, and is the single change that makes `elements.py`'s chart usable in an actual damage formula.

### `class_required_legacy` — migration without breaking saves
Rather than overwrite `class_required` strings outright (which would break anything — including old save files — still keyed to `"mage"` or `"knight"`), every new/patched skill carries both the new name and a `class_required_legacy` field holding the old one. `class_name_migration.py` is the single source of truth for the mapping, so character data, skill data, and (eventually) save-file migration code all read from the same dict instead of three different guesses at the same rename.

### `family_relationships` — used, not extended
No new field was needed — `CharacterRoster.family_relationships` already existed and was simply never populated. `character_roster_patch.py` fills in the two links that connect *existing roster characters* to each other (Iris↔Victor via Roland Ashgrove's death, Aria↔Celeste via the Darkwood fire). Every other family connection from the family-tree document (Elena's father/brother, Garrett's father/uncle, etc.) is deliberately **not** in this dict, because those relatives are NPCs, not roster entries — that material belongs in `story.py`, not here, and forcing it into this dict would just be duplicating data across two files.

---

## 3. FILES DELIVERED

| File | Contents |
|---|---|
| `elements.py` | `Element` enum (6), `ElementTeam` enum (3), full team-cycle chart, `get_element_matchup()`, self-validating on import |
| `weapons.py` | Corrected `WeaponType` enum (adds `DAGGER`, `HAMMER`), melee pentagon chart, `get_weapon_matchup()`, self-validating on import |
| `items_patch.py` | Fixes `IRON_DAGGER`'s mistyped weapon_type; adds `IRON_WARHAMMER` and one Tome per element (6 total, replacing the single `FIRE_TOME`) |
| `skills_patch.py` | Adds `weapon_type`/`element` fields to `Skill`; renames Lightning→Water; adds `EARTH`, `DARK_BOLT`, `LIGHT_RAY`; adds the missing Knight kit (`AXE_CLEAVE`, `SHIELD_WALL`) and the new Artificer kit (`HAMMER_STRIKE`, `FORGE_MEND`); patches the `FUSION_RECIPES` key rename |
| `class_name_migration.py` | Single old-name → new-name mapping, used by every other patch file |
| `character_roster_patch.py` | Migrates all 15 existing characters' `class_name`; populates the two real `family_relationships` links; adds the 6 new characters (IDs 16–21) |
| `level_scaling_patch.py` | Boss name collision fix |

All seven files import cleanly and their self-checks pass — verified by running each one directly (`elements.py` and `weapons.py` assert their own chart consistency on import; `items_patch.py`, `skills_patch.py`, and `character_roster_patch.py` were run end-to-end against the actual project files with no errors).

---

## 4. WHAT'S DELIBERATELY NOT INCLUDED

- ~~**The full 124-class tree is not re-encoded as code.**~~ **UPDATE — this is now done.** The tree (120 classes, per the later `FULL_TYPE_COVERAGE_AND_NEW_CHARACTERS.md` revision) is implemented in `class_tree.py` as a data-driven `dict[str, ClassNode]`, exactly as recommended below: not 120 hand-authored objects, but a single generated table with lookup functions (`get_class`, `get_promotions`, `get_promotion_path`, `get_classes_for_character`). Wired into `character_roster.py` via `get_promotion_tree(character_id)`. See `CONSISTENCY_AUDIT_REPORT.md` for verification.
- **`story.py`'s existing `family={}` dicts were not touched.** The family tree document already recommended a separate `SIDE_CHARACTERS` structure for NPC relatives (Elena's father, Garrett's uncle, etc.) rather than cramming them into the playable-character roster — that recommendation still stands and wasn't re-litigated here.
- **No combat/damage-calculation code was written.** ~~`elements.py` and `weapons.py` expose `*_MATCHUP_MODIFIERS` dicts (accuracy/damage bonuses) specifically so a future damage formula can consume them, but no such formula exists yet in any file audited, so there was nothing to hook them into.~~ **UPDATE — this is now done too.** `combat_updated.py`'s `weapon_triangle_bonus()` was rewritten to actually call `get_weapon_matchup()` and `get_element_matchup()` — see `CONSISTENCY_AUDIT_REPORT.md`.
