# Fire & Wind (Godot 4.7)

Since 2026-12-21 this is the game: one version, the 28-chapter campaign. The Python code in `../python/` is where its
data and art come from, and records campaigns for the parity test; it is not a second game to keep in step.

Start: double-click `run_godot.bat` in the folder above, or open `project.godot` in Godot and press F5.

## What it plays
- the campaign: 28 chapters, 58 maps, routes chosen by the army's beliefs, 15 crossroads, divided-army scenes, the
  belief square, houses, factions, recruiting by talk, deaths that stay, endings
- camp before each battle: who marches, pack and weapon in hand, promotion with seals (level 10 and 20), the shop,
  bonds (support ranks and their bonuses)
- saves in `%APPDATA%\FireAndWind\`: Normal (save any time, chapter starts kept), Iron (suspend only, one try),
  Hardcore (a defeat restarts the chapter); single battles from the title screen
- the side-view battle scene (painted fighters for the 18 with portraits, map sprites enlarged for everyone else),
  sound effects, fog, enemy reach, forecasts, auto-play

## Not in it
- support conversations: none are written for the campaign's 60 people yet; the Bonds tab shows ranks only
- weather, status effects and skills: the campaign does not use them
- auto-play is the same helper as in Python and can wander without finishing a battle; it is for testing

## Data
`data/`, `maps/`, `sprites/`, `battle/`, `portraits/` and `sounds/` are generated (maps, sprites and side-view art as
lossless WebP, to keep the exe small):
    python ../python/export_godot.py [data|maps|sprites|battle|sounds]      (numpy and Pillow; no pygame)
`tests/parity.json` is recorded by `python ../python/godot_parity.py`.

## Tests (each part runs on its own, so run them side by side)
    godot --headless --path . -s tests/test.gd -- --part=0/6        # ... to 5/6: every chapter on every route
    godot --headless --path . -s tests/parity_test.gd -- --run=0    # ... to 5: whole campaigns equal Python's
    godot --headless --path . -s tests/ui_test.gd -- --part=battle  # a battle by hand, saves, camp, Iron, Hardcore
    godot --headless --path . -s tests/ui_test.gd -- --part=campaign
    godot --path . -- --self-test --shots=C:/some/folder            # pictures of six screens (in a window)
    godot --headless --path . -- --self-test                        # also works on the built exe

## Windows .exe
    godot --headless --path . -s tools/build_exe.gd
fills `../package/game/` with exactly the files the game needs, lists them in `../package/PACKAGE_LIST.md`, and
writes `../dist/FireAndWind.exe` (14 MB): the game's own 2D Godot player with the game on its end, compressed into a
small launcher. How to build those two: `../engine/README.md`. Without them the build falls back to Godot's stock
release template (127 MB, uncompressed). Export first if the data changed.
Files in the project that are not part of the game: `../package/UNUSED_FILES.md`.
