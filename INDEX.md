# Documentation Index

The living doc set, post-consolidation (see `MAINTENANCE_LOG.md`). Every doc
below is current — none is a superseded draft. Historical/merged material
lives in `archive/legacy_docs/` if you need the original audit trail.

## Design & story
- **`GAME_DESIGN_DECISIONS.md`** — locked design decisions and the reasoning
  behind them. Read before changing core mechanics.
- **`DESIGN_FRAMEWORK.md`** — the "fun vs. friction" framework: which
  friction is deliberate (positioning, permadeath tension, the weapon
  triangle) and which is administrative overhead worth cutting. Merges the
  project's three prior friction-analysis docs.
- **`CHARACTER_STORY_ROLES.md`** — each character's narrative role.
- **`CHARACTERS_AND_FAMILY.md`** — family relationships and side-character
  ties across the roster (merges the two prior family docs).
- **`THE_LAST_KINGDOM_BRANCHING_NARRATIVE.md`** — the 7-ending branching
  main story structure.
- **`BASE_CAMP_DESIGN.md`** — the between-mission hub for promotions,
  equipment, and support bonds (`base_camp.py`), and the three
  previously-disconnected systems it bridges together.

## Systems reference
- **`CLASS_SYSTEM.md`** — the full class tree: base classes, promotion
  patterns, historical class naming, and per-element/weapon type coverage
  (merges three sequential drafts that each explicitly superseded the last).
- **`ELEMENTAL_MAGIC.md`** — the elemental matchup chart used by `elements.py`.
- **`ITEM_WEAPON_LINKING_GUIDE.md`** — how weapons, tomes, and skills connect.
- **`weather.py`** — per-chapter weather conditions and their combat
  modifiers (no standalone doc yet; see its module docstring and
  `MAINTENANCE_LOG.md`'s 2026-09-12 part 3 entry).
- **`skill_combat.py`** — using a unit's equipped active skill in battle
  (damage/healing/status/cooldowns); see its module docstring.
- **`shop.py`** — spending party gold on equipment at Base Camp's Shop
  tab; see its module docstring.
- **`PORTRAIT_SYSTEM.md`** — spritesheet spec, integration steps, and
  worked examples for the character portrait system (merges four prior docs).
- **`CUTSCENE_INTEGRATION_GUIDE.md`** — how cutscenes hook into story beats.

## Building / extending
- **`DEVELOPER_GUIDE.md`** — how to run the game and add new features
  without breaking locked decisions (merges the prior implementation guide
  and quick-start guide).
- **`API_REFERENCE.md`** — quick lookup for core functions/classes.
- **`TROUBLESHOOTING.md`** — common problems and fixes.

## Status & roadmap
- **`CURRENT_IMPLEMENTATION_STATUS.md`** — which "good friction" design
  intentions are actually implemented today, system by system.
- **`FEATURE_ROADMAP.md`** — planned features beyond current scope.
- **`NEXT_BEST_IMPROVEMENTS.md`** — prioritized improvement recommendations
  (maintainability + player-facing) as of the most recent full review.
- **`MAINTENANCE_LOG.md`** — record of the doc/code consolidation pass and
  what changed.

## Historical record (not instructions)
- **`archive/legacy_code/`** — superseded/dead code, verified redundant
  before archiving.
- **`archive/legacy_docs/`** — superseded drafts and one-time audit reports,
  with an index mapping each to where its content now lives.
