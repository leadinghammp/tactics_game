# What to package for Fire & Wind

This list is written by the build. Don't edit it or the `game` folder by hand; the next build replaces both.

    godot --headless --path godot -s tools/build_exe.gd                  # folder, this list and the exe
    godot --headless --path godot -s tools/build_exe.gd -- --list-only   # folder and this list only

## Give to players

| File | Why |
|---|---|
| `dist/FireAndWind.exe` | the whole game in one file (about 14 MB): the game's own Godot player plus the {COUNT} files below, compressed; on first start it unpacks to `%LOCALAPPDATA%\FireAndWind\engine\` |
| `dist/GODOT_LICENSE.txt` | Godot's licence asks for this notice to travel with the game |

Nothing else is needed: no Python, no Godot install, no other folders. Saves go to
`%APPDATA%\FireAndWind\` on the player's computer.

Since 2026-12-21 this is the one version of the game: the 28-chapter campaign with its story, camp, shop, saves,
sound and side-view battles. The Python code is where the data and art come from, not a second game.

## Needed to rebuild the game, but never shipped

| Path | What it does |
|---|---|
| `godot/` | the Godot project; `tests/` (with `tests/parity.json`) and `tools/` stay out of the package |
| `python/export_godot.py` | turns the campaign data, maps, sprites, side-view art, portraits and sounds into the Godot files |
| `python/godot_parity.py` | records whole campaigns in Python so `tests/parity_test.gd` can check Godot plays them the same |
| `engine/` | the game's own Godot player and the launcher that compresses it (`engine/README.md`); built copies go in `engine/bin/` |
| Godot export template `windows_release_x86_64.exe` | in `%APPDATA%\Godot\export_templates\4.7.2.stable\`; used only when `engine/bin/` is empty |
| `python/ui_sfx.py` | makes the sounds |
| `python/graphics/new_character/paint_proto/rigby/*_rigby_sheet.png`, `final6` portraits | the side-view fighters and portraits |
| `python/campaign/` | chapters, maps (`campaign/maps/`), units, classes and the map painter |
| `python/*.py` rule files | `belief_drift`, `combat`, `elements`, `enemy_ai`, `houses`, `items`, `map_engine`, `status_effects`, `support_conversations`, `units`, `weapons` |
| `python/graphics/tilesets/master.png` and `.json` | the tiles every map is drawn from |
| `python/graphics/map_units/` | the original sprite sheets, before army colours |
| `python/graphics/map_sprite_compare/classes/*/palette.json` | the colours the army recolouring swaps |
| `python/graphics/master_palette.json`, `art_style.json` | shared colours and art settings |
| `python/asset_pipeline/map_sprites/` | `recolour.py`, `class_specs.py`, `common.py` |
| `python/asset_pipeline/tiles/nature.py` | tile settings the map painter uses |

## The game's files: {COUNT} files, {TOTAL}

These are in `package/game/`, laid out as the game expects them.
