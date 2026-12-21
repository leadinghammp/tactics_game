# Files that don't contribute to the game (checked 2026-12-21)

Nothing here has been moved or deleted, except the Godot version's own old files (`rules.gd`, `data/battles.json`,
`data/parity.json`), which the 21 December port replaced. Three checks decided what is on the list:

1. every file the Godot build packages (`PACKAGE_LIST.md`)
2. every file `python/export_godot.py` opened during a full export
3. every module the Python game reaches from `launch_game.py`, by following its imports

**Much of this can't be recovered after deletion.** Since 21 December the code and documents are in git, but the
large art folders, reference art and generated pictures are kept out of it (see `.gitignore`).

## 1. Old, and nothing uses it: about 113 MB

| Path | Size | What it is |
|---|---|---|
| `python/asset_pipeline/_archive/` | 45.6 MB | retired art scripts and December tool snapshots |
| `python/graphics/_before_blend/`, `_before_cliffs/` | 38.0 MB | backups of the map code and art, taken before the 18 December map changes |
| `python/graphics/new_character/cast_v2` to `cast_v25` | 17.8 MB | earlier battle-sprite rounds; `cast_v26` and `cast_v27` are the newest two |
| `__pycache__/` folders | 6.6 MB | Python's temporary files; it makes them again by itself |
| `python/asset_pipeline/*.bak` | 3.0 MB | 71 old copies of scripts |
| `tactics_input.log`, `python/tactics_input.log` | 1.6 MB | old input logs |
| `pygame_launcher.py`, `python/generators/`, `python/asset_pipeline/sprite_generator.py`, `iso_tileset.py`, `run_pipeline.py`, `python/graphics/assets.py`, `combined_code.txt`, `context.md`, `Game Architecture Reference.md` | 0.4 MB | the June dungeon crawler and its notes, before this game took its current shape |
| `run_tests.py`, `test_imports.py`, `test_mechanics.py`, `conftest.py` in the project root | 0.1 MB | copies of files in `tests/`; the root `run_tests.py` is out of date |
| `python/main_menu.py`, `rest_day.py`, `rest_system.py` | under 0.1 MB | the Python game never loads them |

## 2. Output the tools can make again: about 201 MB

| Path | Size | Made by |
|---|---|---|
| `python/graphics/world_map.png`, `world_map_land.png` | 161.2 MB | `python -m campaign.worldmap`; recent work, so only remove it to save space |
| `python/graphics/audit_boring/`, `geography_samples/`, `movement_layers/`, `map_previews/`, `tileset_sheets/` | 40.1 MB | map checking tools in `python/campaign/` |

## 3. Look before deciding: about 36 MB

| Path | Size | Why |
|---|---|---|
| `python/graphics/*before_after.png`, `cliff_options.png` | 25.9 MB | comparison pictures; they can't be made again once the backups go |
| `python/graphics/pixelcore_proto/`, `new_character/proto_v1/`, `cast2_proto/`, `rig_pilot/` | 8.0 MB | art experiments |
| `python/graphics/map_sprite_compare/A` to `G`, `F_rd` and its pictures | 1.1 MB | map sprite trials; **keep `classes/`**, the export reads it |
| `archive/` | 1.4 MB | old code and documents already set aside |

`markdown/` also repeats 20 documents from the project root. 11 are identical and 9 have drifted apart, so choose one
home for them. Its campaign plan and reference notes exist nowhere else.

## 4. Not packaged, but keep

| Path | Size | Why |
|---|---|---|
| the Python game: `launch_game.py`, `python/*.py`, `python/campaign/` | 2.4 MB | the source of the Godot data, the recorder for the parity test, and the older pygame front end |
| `python/graphics/map_renders/`, `human_sprites.png`, `sample_tiles.png` | 17.1 MB | loaded by the Python game |
| `python/graphics/new_character/`: `final6`, `final7`, `cast2`, `cast_battle`, `paint_proto`, `portrait_sources`, `sprites` | 100.4 MB | portraits and battle sprites; the export takes the 18 portraits from `final6` and the side-view fighters from `paint_proto/rigby` |
| `python/graphics/references_1118/`, `references_1208/`, `house_style/`, `Fantasy Battle Pack/` | 18.3 MB | reference art; never ship it |
| `python/world_lore.py`, `tests/` | 0.2 MB | used by the tests |
| `saves/`, `python/saves/` | 0.3 MB | saved games |
