# Cleanup after the movement-logic pass (2026-11-17)

## Deleted (superseded, regenerable from scripts that remain)
| Path | Files | KB |
|---|---|---|
| graphics/house_style/battle_hero | 145 | 2968 |
| graphics/house_style/battle_v2 | 207 | 5388 |
| graphics/house_style/battle_v3 | 297 | 5184 |
| graphics/house_style/cast | 39 | 1956 |
| graphics/house_style/cast2 | 41 | 2068 |
| graphics/house_style/cast3 | 41 | 2016 |
| graphics/house_style/cast4 | 42 | 2704 |
| graphics/mannequin: ext, test, cast, compare, battle (every earlier review round; replaced by showcase, compare and battle regenerated with the new logic) | removed before regeneration | n/a |

## Archived, not deleted (move out of the way; delete when you are sure)
- graphics/_archive_old/house_style_early: 61 loose files from the first house-style generator plus the sd/ and sdxl/ experiment folders (222 files, 24688 KB)
- asset_pipeline/_archive: 8 scripts no longer imported by anything: compare_board, compare_fe_board, compare_portraits_normalized, fe_emotions_test, fe_pixel_compare, fe_cast, fe_reconstruct, fe_battle2

## Kept
- graphics/house_style/cast5 (latest portraits), graphics/house_style/references (Elena reference and FE exemplars)
- graphics/Fantasy Battle Pack (not part of this pipeline, untouched)
- graphics/mannequin: template_free (source), weapons, variants (template arrays), showcase, battle, compare
- asset_pipeline: everything the current code imports (fe_battle, fe_battle3, fe_pixel, fe_parts, fe_hero*, sd_*, fe_portrait, house_style_gen, pixel_cleanup)

## Round 2 (wings, horse legs, combat styles)
- Removed all `showcase/v2_*` files and the temporary crop images after the v3 versions were generated.

## Round 3 (crisp line art, style characters)
- Removed all `showcase/v3_*` files, regenerated `battle/` and `compare/` from scratch with the fixed pipeline.
