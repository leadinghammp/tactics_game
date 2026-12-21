# Tactics RPG — Fire & Wind

A tactics RPG written in Python with pygame. You fight on a grid, where the
weapon triangle and the four elements decide who has the edge, and you camp
between chapters to promote your company, shop and talk. There are 21
characters, a class tree of 120 classes grown from 9 base classes, support
conversations and four difficulty settings.

**Run it:** `python launch_game.py`

**Test it:** `cd tests && python run_tests.py` (77 tests). The tests cover the
rules; most of the pygame screens are only checked by playing (see
`TROUBLESHOOTING.md`).

## Start here

| I want to... | Go to |
|---|---|
| Run the game or set up the environment | `DEVELOPER_GUIDE.md` |
| Look up a function or class | `API_REFERENCE.md` |
| See every document and what it covers | `INDEX.md` |
| Know why the game is designed this way | `GAME_DESIGN_DECISIONS.md`, `DESIGN_FRAMEWORK.md` |
| See what works and what is still open | `CURRENT_IMPLEMENTATION_STATUS.md`, `NEXT_BEST_IMPROVEMENTS.md` |
| Fix something that's broken | `TROUBLESHOOTING.md` |

## Project shape

```
python/                The game (flat modules, no packages)
tests/                 Test suite (no pytest needed for run_tests.py)
*.md                   Current reference docs (see INDEX.md)
archive/legacy_code/   Superseded code, kept for history
archive/legacy_docs/   Superseded or merged docs, kept for history
```

The docs at the root describe the game as it is now. Old audit reports and
earlier drafts were merged or moved to `archive/legacy_docs/`;
`MAINTENANCE_LOG.md` records that cleanup.

## Core systems at a glance

- **Combat** (`combat.py`): the weapon triangle, elements, terrain and support
  bonuses all feed one forecast of hit chance and damage.
- **Progression** (`class_tree.py`, `level_scaling.py`): base classes promote
  twice; enemy and boss stats rise with the chapter and the difficulty.
- **Story** (`cutscene_system.py`, `story.py`, `support_conversations.py`,
  `world_lore.py`): chapter openings, plus optional conversations between pairs
  of characters that give combat bonuses. `last_words.py` holds what each character says
  as they fall, and `epilogue.py` the ending shown after the last chapter.
- **Saving** (`save_state.py`): the whole campaign saves and loads, and tests
  cover it.

`INDEX.md` lists the detailed documents.
