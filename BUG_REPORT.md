# Playtest Bug Report — tactics_game

_2026-11-14. Method: scripted key presses through `TacticsGame.handle_input`, headless (SDL dummy drivers), Python 3.12 / pygame 2.6.1, code from `tactics_rpg (6).zip`. Nothing in the game code was changed. Line numbers refer to `python/`._

## Crashes and soft-locks (fix first)
| # | Bug | Where | Repro |
|---|---|---|---|
| 1 | **Attacking crashes the game.** `*target.x` unpacks an int, raising `TypeError` as soon as the player presses confirm on an enemy. | `tactics_mode.py:457` | Select a unit, move, put cursor on an enemy, confirm. Fix: `self._get_terrain_at(target.x, target.y)`. |
| 2 | **Opening cutscene soft-locks on a blank screen.** Scene 1 is a story scene with no dialogue and only `duration_ms=3000`. Nothing reads `duration_ms`, and `advance()` does nothing for scenes without dialogue. Only the cancel key escapes. | `cutscene_system.py:178`, scene at `:300` | Start a new game and press confirm repeatedly, 400+ frames. |

## Rules that are not enforced (gameplay-breaking)
| # | Bug | Where |
|---|---|---|
| 3 | **Units can move again after moving, and act again after attacking.** Selection ignores `moved` and `attacked`. A unit can move twice and attack twice per turn. | `tactics_mode.py:388` |
| 4 | **Attack range is not checked.** An archer hit an enemy 5 tiles away. Melee-range and bow-range rules are not applied. `attack_tiles` is computed but never used to validate a target. | `tactics_mode.py:437-470`, `:399` |
| 5 | **Movement ignores unit class.** Every unit gets a hardcoded move of 10, so a Cavalier (43 tiles) reaches fewer tiles than a Mage (63), and most of an 80-tile map is reachable. | `map_engine.py:119` |
| 6 | **Cursor is not clamped.** It can leave the map (reached -5,-5 and 55,55) and the cursor can no longer be seen. | `tactics_mode.py:721` |
| 7 | **Healer cannot heal.** Confirm on an ally with a Heal Staff does nothing. Confirm on an enemy gives a forecast with 0 damage and the healer takes a counterattack. The skill key says "No skill equipped". | `tactics_mode.py:437`, `:366` |
| 8 | **Targeting own units is silently ignored,** which is fine, but there is no way to wait or end a unit's action after moving. Cancel does not undo the move either. | `tactics_mode.py:408` |

## Campaign and save problems
| # | Bug | Where |
|---|---|---|
| 9 | **"New Game" keeps the old campaign.** Gold, unit levels and seen cutscenes carry over from the previous run (observed 1099 gold, a level 9 unit). | `tactics_mode.py:773` |
| 10 | **F5/F9 does not restore a battle.** Position, HP, turn, enemies and difficulty are all reset to chapter start. `self.turn = loaded.turn` is then overwritten by `start_chapter`. F5 in battle says "Game saved" anyway. Difficulty is not saved. | `tactics_mode.py:206-221` |
| 11 | **Chapter 5 victory goes back to the title with no ending.** The "5" is hardcoded. | `tactics_mode.py:581` |
| 12 | **Seize objective only fires at end of turn or after combat.** Standing on the tile does not win immediately. | `tactics_mode.py:949` |
| 13 | **Closing the profile leaves the unit selected.** Phase returns to IDLE but `selected_unit` and the movement tiles stay set. | `tactics_mode.py:715` |

## Sprite and tile parsing (reported by user, confirmed)
| # | Bug | Where |
|---|---|---|
| 14 | **Map and units are parsed incorrectly from the reference sprite images.** (a) The tile code assumes 120x120 tiles in a 9x5 grid (1080x600), but `sample_tiles.png` is 1254x1254, so the grid size and tile size are wrong. (b) The map ignores the tile sheet entirely and fills each cell with a flat color from `TERRAIN_COLORS`. (c) `human_sprites.png` is 1536x1024 and its own comment says rows are 16x16 and 32x32, but units render as a dark tile with a corner fragment of the sheet, so the frame rects do not match the sheet layout. (d) Player and enemy sprites are indistinguishable. **To fix:** measure the real cell size and grid for both sheets (the source pack is in `python/graphics/Fantasy Battle Pack`), correct the constants and per-class frame lookups, and draw map cells with `get_tile()`. | `assets.py:36-58`, `:102-150`; `tactics_mode.py:1216` |

## Visuals
- **Sprite cropping:** see bug 14.
- **Movement and attack range are barely visible** on the map when a unit is selected.
- **The map covers only the left ~1120px** of the 1440px window. The right side is empty.
- **The forecast panel draws on top of the map** and overlaps unit name labels. Labels overlap when units are adjacent.
- **Missing portraits:** `assets/portraits/*_portraits.png` (6 files) are not present, so profile portraits are empty boxes.

## Works as intended
Title and difficulty select, cutscene dialogue lines, forecast numbers, combat animation, EXP gain, enemy AI turns (no out-of-bounds or stacked units over 10 turns), victory and defeat screens, base camp (promotion check, equip, bonds conversation, shop purchase), moving to the next chapter, restart after defeat, the profile panel and the inventory screen.

## Not tested
Real mouse or window behavior, audio, long play sessions, chapter 4 and 5 map balance, promotion after reaching level 5, and skill use (no unit has a skill equipped by default).

---
## Fix status (2026-11-14, after the Fable + Haiku pass)
Tests: 75/75 pass. Scripted playtests no longer reproduce the bugs below.

| Bug | Status |
|---|---|
| 1 attack crash, 2 cutscene lock, 3 repeat move/attack, 4 attack range, 6 cursor clamp, 8 wait action, 9 new-game reset, 11 campaign end, 12 seize timing, 13 profile close | **Fixed** |
| 14 sprite/tile parsing, all Visuals items | **Fixed** (real tiles and sprites, team colors, range overlays, right-hand sidebar, portrait placeholders) |
| 5 class-based movement | **Open.** `python/map_engine.py` still uses a hardcoded move of 10. A per-class `movement` exists in `python/core/unit_classes.py` but the game does not use it. |
| 7 healer cannot heal | **Open** |
| 10 F5/F9 does not restore battle state | **Open** |

Known leftovers: village, fort, wall, door and stairs tiles have no art (drawn as labelled plates); only 8 sprite types exist, so mages and healers use the swordsman sprite; profile tab labels overlap the portrait frame (`character_profile_panel.py`); the first cutscene scene is a blank screen for 3 seconds; bows can no longer hit adjacent enemies (range 2 only).

---
## Round 3 (2026-11-14): gameplay requests
| Item | Status |
|---|---|
| Heal staff heals allies (confirm window, +HP popup, 1-2 tile range, refuses full HP and enemies) — bug 7 | **Fixed** |
| Per-class walk range (Cavalier 7, infantry/mages/archers/healers 5, armored 4) with terrain costs — bug 5 | **Fixed** (`python/movement.py`) |
| Units walk through friends, never stop on an occupied tile; enemies block | **Done** |
| Ally strength in Chapter 1 on Normal | **Buffed** (HP seed 18 to 24, +1 str/mag/def/res). Casual-play simulation: units lost per run 1.95 to 1.03. |
| Hover any unit (nothing selected) to see its move and attack range, either team | **Done** |
| Hotkey **E** toggles every enemy's threat range | **Done** |
| A unit that dies stays on the map until the combat window closes | **Done** |

Still open: bug 10 (F5/F9 does not restore a battle). Hard difficulty Chapter 1 is not winnable in simulation (all five units lost every run), which needs its own balance pass.
