# Reclass: any player character into any class

Audit of 2026-12-22. Every recruitable character (60, `DB.people`) can be turned into any of the 120 classes of
`class_tree` with one call. There are no level, seal or line gates. There is no menu for it yet; it is code only.

## The call

| Version | Call | Returns |
|---|---|---|
| Godot | `state.reclass(key, class_id)` in [core/state.gd](../godot/core/state.gd) | `false` for an unknown member or class |
| Python | `state.reclass(key, cls_id)` in [campaign/state.py](../python/campaign/state.py) | the same |

Both versions give the same stats and the same pack, item for item.

## What a reclass changes

- **Stats.** It takes away the old class's promotion bonuses and adds the new class's.
  - Each class's bonuses are its own plus those of every class it was promoted from (`path_bonus`).
  - HP never drops below 1, and no other stat below 0.
  - Level and experience stay.
  - Reclassing through every class and back gives exactly the starting stats.
- **Weapons.** If nothing in the pack suits the new class, the character gets a weapon for the current chapter (`_arm`). An element specialist gets a weapon of its element. The weapon in hand is always one the class can use.
- **Pack size.** If the new weapon puts the pack over the carry limit (`camp.carry`, 5), weapons the class can't use are dropped first. Nothing else is dropped.
- **Battle unit.** The unit takes its stats from the base class of the line it now holds, not from its first line. A promoted class adds its own extras on top, as promotion already does. Move, riding, armour, skills, growth and map sprite all follow the new class.
- **Portrait.** The game looks for a class-variant portrait first (`<key>__<look>.png`, where the look is the class's map sheet), then the plain portrait, then the sprite (`Screens.portrait_path`).
- **Side-view battle art.** A character keeps their own art only while the new class has the same look as their starting class. Otherwise they fight in the class's art, recoloured for their team.

`promote` now uses the same weapon handout (`_arm`), so promotion and reclass can't drift apart.

## Tests

| Test | Command (from `godot/` unless noted) | Covers |
|---|---|---|
| Python sweep | `python tests/test_reclass.py [dump.json]` (repo root) | 7200 pairs, stats round trip |
| Godot sweep | `godot --headless --path . -s tests/reclass_test.gd [--python=dump.json]` | 7200 pairs, units, sprite files, portraits, side view, save/load, compared with Python |

Results on 2026-12-22, all passing:

- Python: 7200 pairs ok.
- Godot: compared with the Python dump, no differences.
- Portraits: 2160 pairs show the character's own portrait and 5040 fall back to the sprite, because the class-variant portraits are not shipped yet.
- Side-view art: 513 pairs use the character's own art and 6687 use the class art.
- No other results changed:
  - `test.gd` parts 0–5;
  - the UI battle and campaign tests;
  - all 12 parity runs, which are byte-identical to before;
  - `class_test` (3116 checks);
  - `test_campaign.py`;
  - `test_class_book.py`.

## Known gaps

- `promote` can still take a pack over the carry limit. It is left as it is, so the recorded parity runs stay the same.
- There is no in-game way to reclass yet: no item, no camp menu, no story event. Any of these would only need to call `reclass`.
