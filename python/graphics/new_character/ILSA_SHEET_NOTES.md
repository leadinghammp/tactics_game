# How the Ilsa sheet works

Reference: `sprites/ilsa_sheet_preview_3x.png` (the sheet the user rated best, 2026-11-28).
Built by `asset_pipeline/fe_ilsa_sheet.py`. It rebuilds pixel for pixel once the mannequin source is in
`graphics/mannequin/template_free` (`template_free.zip`, Ozzbit Games, personal non-commercial, credit required).

## Structure
| Row | Frames | ms | Beats |
|---|---|---|---|
| Idle | 10 | 100 | 1 px breathing bob, blink on frame 5, cape and ponytail keep moving |
| Normal attack | 10 | 70 | ready, weapon lifts, deep draw-back (lean -10), step, lunge, strike held 3 frames, recover 2 |
| Critical | 14 | 70 | ready, crouch (y+3), coil back, LEAP (feet leave the ground, x+15), held strike, two flourish cuts, ease home over 3 |
| Dodge | 6 | 80 | lean away, airborne hop back (x-11), land, return |
| Hurt | 6 | 80 | white silhouette + star burst, red silhouette + broken ring, recoil x3, idle |
| Death | 7 | 90 | white, red, thrown back airborne x2, lands flat, settles; weapon dropped beside the body |

## Why it reads well
1. **Big shapes move.** The torso leans from -22 to +26 degrees and the figure travels up to 15 px. Poses differ in silhouette, not in details.
2. **Contrast of timing.** One timing per row, but the key pose is repeated (held strike) and the wind-up takes several frames.
3. **Absolute limb angles.** Every pose is torso lean, head lean, four limb angles with length factors, a shift and a weapon angle
   (0 = forward, 90 = down). Short length factors on the legs read as bent knees.
4. **Feet are planted** unless the pose says it is airborne; then the gap to the shadow sells the jump.
5. **Layers outside the body** are anchored to head, neck and hand: hair, two cape ribbons (they stretch with speed), weapon,
   crescent. They give the secondary motion.
6. **Crescent trails** are drawn behind the body only, widest in the middle, white core with a cream edge. They appear on 3 frames of
   the normal attack and 5 of the critical.
7. **Hit frames** use two full-body flashes (white, then dark red with a bright red edge) and an impact mark that is
   a connected star, then a broken ring.
8. **Clean pixels.** One dark outline, three tones per material, shadows pushed toward plum, flat ellipse shadow, no stray pixels.

## Limb painting (u = joint to free end, v = shade side to lit side)
- Torso: collar trim at the top, belt trim near the hips.
- Arm: sleeve to u 0.42, metal to 0.74, then skin. The far arm is one tone darker.
- Leg: upper (tabard or cloth), shin (metal or leather), boot. The far leg is darker.

## Carried into the layered templates (`asset_pipeline/bt_*.py`)
Same pose format, rows, frame counts, timings, flashes, trails, hair and cape motion and death staging. New there: our own
parametric body types (not the template body), limbs with real knee and elbow bends solved from the same pose numbers, every limb,
garment and weapon as a separate layer, master-palette colours only.
