# Rigging pilot: Ilsa (2026-12-05)

Request: "add rigby to the session. try out rigging new animations. rework the pixel art animations from the ground up."
One character as a trial before the other 17.

## How it works (`asset_pipeline/rig_pilot.py`)
- Skeleton built from the sprite renderer's own joints; body-part images cut from its layers. Leg IK holds the feet.
- Idle, normal attack, critical, dodge and hurt keyed new in Rigby2D with easing curves. Nothing reused from the old
  choreography. Death was not remade.
- Rigby plays the animation back; each frame's bones are drawn by the sprite renderer, so pixels are drawn fresh and not
  rotated cut-outs. 25 frames a second.
- The rig opens in Rigby2D: `pixel_tools/rigs/tactics/ilsa/ilsa.json`. Rigby's own cut-out render is in `export/` there.
  Edits made in the Rigby editor are overwritten when the script runs again.

## Measured (joints, per frame)
| Row | Version 13: speed change / planted-foot slides | Rigged: speed change / slides |
|---|---|---|
| Normal attack | 4.32 px / 12 | 2.46 px / 1 |
| Critical | 2.91 px / 15 | 3.29 px / 1 |
| Dodge | 3.46 px / 1 | 1.97 px / 2 |

Frames: idle 40, normal 30, critical 47, dodge 23, hurt 19. Sheet gate passes (36 colours, all on the master palette).
The version 13 stair-corner, mouth and grip checks (`bt_checks.py`) have not been run on these frames.

Preview: `ilsa_compare.gif` (version 13 left, rigged right), `ilsa_preview.gif`. Not watched in playback.
