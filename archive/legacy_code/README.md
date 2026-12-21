# Archived code — superseded, not deleted

Everything in this folder was verified, file by file, to have **zero remaining
unique functionality** before being moved here. Nothing was deleted outright —
if any of this turns out to matter, it's one `mv` away from being restored.

## `tactics_mode_LEGACY_updated.py` / `tactics_mode_LEGACY_complete.py`
Both already self-documented as `DEPRECATED — superseded by tactics_mode.py`
in their own docstrings. Neither is imported anywhere in the active tree
(`grep` confirms zero importers). `tactics_mode.py` is the sole, current game
loop. Kept for historical reference per `TACTICS_MODE_AUDIT.md`.

## `character_roster_patch.py`
Verified line-by-line against `character_roster.py`:
- The 6 new characters (Percival, Hilde, Ysolde, Osgood, Merrow, Bertram) are
  already present in `character_roster.py` (see its own header comment).
- `family_relationships` is already populated in `character_roster.py` for
  every pair this patch described (Iris/Victor, Aria/Celeste).
- Class-name migration is applied live via `class_name_migration.py`, which
  is still imported directly by `level_scaling.py` and the test suite —
  that module was kept; only the *roster* patch wrapper was archived.

No code anywhere calls `patch_existing_roster()` from this file — it was
dead code with fully-duplicated data, not a live fix path.

## `items_patch.py`
Verified against `items.py`: `IRON_DAGGER` already uses `WeaponType.DAGGER`
(not `SWORD`), `WAR_HAMMER` already exists, and `Weapon.element` (with one
tome per element: fire/water/wind/earth/dark/light) is already defined and
populated in `items.py` directly.

## `level_scaling_patch.py`
Verified against `level_scaling.py`: the Chapter 1 boss is already named
`"Captain Renner of Ashford"`, not `"Captain Marcus of Ashford"`. The name
collision this patch fixed no longer exists in the canonical file.

## `skills_patch.py`
Verified against `skills.py`: `Skill.weapon_type` and `Skill.element` are
already real fields, populated on every skill. A full Man-at-Arms
("knight") kit and an Artificer kit both already exist. `EARTH` and
`DARK_BOLT` are both already real `Skill` entries.

---

**Net effect of this archive pass:** deleted zero functionality, removed six
files' worth of duplicate-source-of-truth risk from the active tree. See
`../../MAINTENANCE_LOG.md` for the reasoning and the regression test added
to guard against this class of bug recurring.

## root_flat_copy_2026-09/ and python_core_2026-06/ (archived 2026-11-25)

- `root_flat_copy_2026-09/`: the 43 modules that sat in the project root as an
  older flat-layout copy of `python/`. The game runs from `python/` (see
  `launch_game.py`), so these were stale and easy to edit by mistake.
- `python_core_2026-06/`: the June `python/core/` package (combat, map_engine,
  save_state, unit_classes, units). Nothing imported it.
