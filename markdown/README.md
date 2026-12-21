# Tactics RPG — Fire & Wind

A tactics RPG built in Python/pygame: grid combat with weapon-triangle and
elemental matchups, an 8-base/120-class promotion tree, a branching main
story with support conversations, and difficulty-scaled encounters.

**Status:** `python3 run_tests.py` → **62/62 core logic tests passing.**
UI/pygame-dependent code isn't covered by this suite (see `TROUBLESHOOTING.md`).

## Start here

| I want to... | Go to |
|---|---|
| Run the game / set up the environment | `DEVELOPER_GUIDE.md` |
| Understand a specific function/class quickly | `API_REFERENCE.md` |
| See the full list of docs and what each covers | `INDEX.md` |
| Understand *why* the game is designed the way it is | `GAME_DESIGN_DECISIONS.md`, `DESIGN_FRAMEWORK.md` |
| See what's already good and what's genuinely still open | `CURRENT_IMPLEMENTATION_STATUS.md`, `NEXT_BEST_IMPROVEMENTS.md` |
| Fix something that's broken | `TROUBLESHOOTING.md` |

## Project shape

```
*.py                          Active source (flat module layout, no packages)
run_tests.py                  Test suite (no pytest dependency required)
*.md                          Living reference docs (see INDEX.md)
archive/legacy_code/          Superseded code, kept for history — see its README
archive/legacy_docs/          Superseded/merged docs, kept for history — see its README
```

## Why the doc set looks small

Earlier snapshots of this project accumulated ~47 markdown files, many of
them one-time audit reports whose findings are now fixed in the code, or
multiple drafts of the same design doc (e.g. four separate portrait docs,
five class-hierarchy drafts). Those have been merged (zero content lost —
see `archive/legacy_docs/README.md`) or archived as historical record. What
remains at the root is meant to be the **current, living truth** about the
game. See `MAINTENANCE_LOG.md` for the full record of that cleanup.

## Core systems at a glance

- **Combat** (`combat.py`): weapon triangle + elemental matchups + terrain +
  support-conversation bonuses feed into a single hit/damage forecast.
- **Progression** (`class_tree.py`, `level_scaling.py`): 8 base classes,
  ~120 total classes across 3 promotion tiers; enemy/boss stats scale by
  chapter and difficulty.
- **Story** (`story.py`, `support_conversations.py`, `world_lore.py`):
  branching main narrative plus optional character-pair support scenes that
  grant real combat bonuses.
- **Persistence** (`save_state.py`): full save/load round-trip, tested.

For the deep-dive on any of these, see `INDEX.md`.
