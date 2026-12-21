# Art Style — tactics_game house style v0.1

This document and `art_style.json` are the source of truth for every pixel in the game.
`art_style.json` holds the numbers; this file holds the reasoning. When they disagree, fix the JSON
and regenerate (`pixel_tools.py master --style art_style.json`).

We studied Chrono Trigger, GBA Fire Emblem, Pokémon, Breath of Fire, Street Fighter Alpha, Mega Man,
Spawn, Strider 2, Star Wars Ep. III (GBA), Earthbound and the FEE3 2026 fan-game showcase. What we
kept from them are *principles*. Every *number* below is our own choice, and several deliberately break
the conventions those games follow.

## The principles we kept (style-independent)

1. Resolution is a budget; spend it on what identifies the character (face, silhouette, weapon).
2. A colour budget forces decisions; the budget is a design choice, not a hardware fact.
3. Shade with a *law* (value step, saturation curve, hue drift), not with "darker".
4. Lines are a tool for separation, not a default; decide where they exist and what colour they are.
5. Units must separate from terrain; contrast between the two layers matters more than detail in either.
6. Each character and each faction needs an identity channel the eye can read at tile scale.
7. Portraits and sprites must agree on hair, colour and light so the player links them instantly.
8. Motion reads through timing and what stays still, more than through frame count.
9. A sheet is a contract: fixed cells, fixed anchor, one palette, a machine-readable atlas.
10. Single pixels change personality; iterate at 1x on the real background.

## The conventions we are breaking, and what we do instead

| Convention in the references | Our rule | Why |
|---|---|---|
| 16 px units on 16 px tiles (FE), 32 px units floating over tiles (CT) | **32 px tiles, 26 px standard unit inside its own tile** with a 2 px floor margin | Units never overlap the tile above, so range overlays and cursors stay legible; 26 px leaves room for a readable 10 px head. |
| 2-head chibi (FE map) or 3+ heads (CT) | **2.5 heads on the map, 3.5 heads in battle** | Faces read at map scale; battle sprites can show costume and pose without becoming "realistic". |
| Per-sprite palettes (CT, FE) | **One master palette (10 hue families x 5 steps + 8 neutrals = 58 colours)**; each sprite picks <= 10 of them, battle sprites <= 14, portraits <= 20 | Cohesion across hundreds of class/character combinations; recolours are index swaps; elemental VFX own reserved families. |
| Shadows saturate toward the material's own hue (CT), or rainbow-shift (BoF3) | **Unified ambient: every shadow drifts toward indigo (262°), every light toward amber (45°)** | The whole world shares one atmosphere: cool shade, warm light. Reads as "fire and wind" without a single red or blue pixel being spent. |
| One uniform outline colour (#282828 in FE) or soft black (Earthbound) | **No black. Outline = darkest step of the material it borders, and the line is *dropped* on the lit top-left side** | Lost-and-found edges feel painted rather than inked; the darkest neutral (ink #221C33) is reserved for silhouette-vs-terrain conflicts only. |
| Whole-palette faction swaps (blue/red/green units) | **Personal palettes always; faction shown by a team ring under the feet and one reserved accent slot** | Named characters keep their design on both sides of a betrayal; enemies can be visually distinct instead of "the red version". |
| Factions = blue / red / green | **Player gold, enemy plum, ally jade, neutral slate** | Keeps red and blue free for the Fire and Water elements, which are mechanically central. |
| 3-frame ping-pong idle (FE), symmetric sway | **2-frame idle with asymmetric timing (40 ticks hold, 8 ticks blink/dip)** | Calm boards; motion is a pulse, not a wobble. Cheaper too. |
| Dithering for texture on characters (Pokémon trainers) | **No dither on units; 2x2 ordered dither on terrain only, areas larger than one tile** | Units stay flat and clean so they separate from the ground; texture lives in the world. |
| Drop shadows as 50% alpha black | **Alpha is 0 or 255; the team ring is the shadow** | One less thing to composite wrong; the ring carries information instead of just grounding. |
| Portrait palette = softened copy of sprite palette (CT) | **Same master colours; portraits simply may not use a ramp's brightest step except on eyes, metal and rim highlights** | One palette to maintain, same softening effect. |
| Battle sprite ~32-34 px in a 248x160 frame (FE) | **56 px standard in a 64 px cell on a 640x360 virtual screen** | Bigger stage, bigger acting; still 1/6 of the screen so backgrounds breathe. |

## Specification

### Screen and scale
- Render to a 640x360 virtual surface, scale by exactly 2 to the 1280x720 window (nearest-neighbour).
- Tile = 32 px. Camera positions are integers in virtual pixels.
- Light comes from the top-left everywhere, including portraits and tiles.
- Action required in code: `TILE_BASE = 60` must become 32 (virtual) / 64 (window); the combat animator's 64 px cell already matches.

### Figures
| Asset | Cell | Body height (small / standard / heavy) | Heads tall | Colours | Ramp steps |
|---|---|---|---|---|---|
| Map unit | 32x32 | 22 / 26 / 30 | 2.5 | <= 10 | 3 (light, base, shade) |
| Battle unit | 64x64 | 48 / 56 / 62 | 3.5 | <= 14 | 4 |
| Portrait | 80x96 content in 96x96 cell | bust, chin ~2/3 down | — | <= 20 | 4 |
| Minimug | 32x32 | head only | — | <= 10 | 3 |
| Emotion cells | 32x16 on the 8 px grid | brows x3, eyes x5, mouths x5 | — | portrait palette | — |

- Eyes: 2 px tall on map units, 3 px in battle. Hands and feet one size larger than anatomy.
- Feet rest 2 px above the cell bottom (map) / 4 px (battle); the team ring sits in that margin.
- Far arm and far leg use one step darker throughout.

### Colour
- Master palette: `python/graphics/master_palette.png` / `.json`, generated from `art_style.json`.
  Families: skin_fair, skin_deep, ember, gold, jade, cerulean, gale, plum, umber, slate; neutrals "ink" (8 steps from cream to indigo).
- Ramp law (per family, light to dark): 5 steps, 1 above base; value falls to 42% at the darkest step;
  saturation rises to 1.25x then eases off at the darkest step; hue pulls 35% toward indigo in shadow
  and 25% toward amber in light.
- Skin families are only skin. Elements map to families: fire = ember, water = cerulean, wind = gale,
  earth = umber, dark = plum, light = gold. VFX may use the full 5 steps of their family plus ink.
- Factions: player = gold, enemy = plum, ally = jade, neutral = slate. Applied as a 2 px team ring
  under the unit and the unit's accent slot (sash, cape lining, scarf) for generic classes. Named
  characters keep a personal accent.
- Outline: darkest step of each material, dropped on the lit side. Ink only at silhouette/terrain conflicts.
  Never #000000 or #FFFFFF; the palette's extremes are cream #F4ECDF and ink #221C33.
- Character colour pockets: before drawing a roster member, list their three dominant families and
  check no other party member owns the same triple. Current registry colours (Elena blue, Marcus brown,
  Aria green, Theron purple, Kael slate, Lyra mauve) map cleanly onto cerulean, umber, jade, plum, slate, plum-light;
  Theron and Lyra collide, so one of them moves to gale or gold.

### Terrain
- 32 px tiles, <= 32 colours per tileset, picked from the master palette and then put through the map grade
  (`figures.tile.grade` in art_style.json: value x0.94, saturation x0.82). Medieval fantasy with some realism: weathered,
  irregular shapes, muted colour. Units are not graded.
- Top faces one step lighter than front faces; 1 px lit edge on the top-left only.
- 2x2 ordered dither allowed only across multi-tile areas (water, fog, long cast shadows).
- Ground tiles stay in the two middle steps of their family so units (which may use all steps) pop.

### Motion (60 ticks per second)
| Clip | Frames | Ticks per frame | Notes |
|---|---|---|---|
| Idle | 2 | 40, 8 | Frame 2 is a blink, a shoulder dip or a cloth flick. Body mass does not move. |
| Walk | 4 | 7 each | Contact, down, pass, up. Side view mirrored unless the weapon hand matters. |
| Attack | 5 | 14, 2, 4, 3, 8 | Anticipation hold, smear frame, contact (hit flag), overshoot, recover. |
| Critical | 6 | 20, 2, 2, 4, 3, 8 | Longer hold, two smears, palette flash to cream on contact. |
| Hurt | 2 | 4, 8 | 2 px recoil, highlights off. |
| Dodge | 3 | 3, 10, 4 | Out, hold, back. |
| Death | 3 | 6 each, then 24-tick fade to ink, then alpha out | No shrinking, no falling through the floor. |

Every clip starts and ends on idle frame 1. Smear frames are mandatory on attacks and use the weapon's family.

### Portraits
- 80x96 bust, three-quarter view, faces inward. Chin at about 2/3 height so a text box can overlap the shoulders.
- Built once per character as base face + brow/eye/mouth layers; the ten `PortraitEmotion` states are
  compositions of those layers baked into the 1024x1024 sheet `character_portrait.py` reads.
- Palette: <= 20 master colours; brightest ramp step only on eyes, metal and rim highlights.
- Hair silhouette and the three dominant families must match the map sprite exactly.

### Sheets
- Map sheet: 32 px cells, 8 columns, rows idle/walk/attack/hurt/death per facing (down, side, up).
- Battle sheet: 64 px cells, 8 columns, rows stand/attack/critical/dodge/hurt/death.
- Portrait sheet: 96 px cells; content 80x96; then minimug; then emotion cells on the 8 px grid.
- Alpha 0 or 255 only. A `.json` atlas with the same basename next to every sheet.
- Validate with `pixel_tools.py check <sheet> --style art_style.json --kind map_unit` before committing.

## What already fits and what does not
- Fantasy Battle Pack: 32 px cells and 4-frame rows fit; 16-20 px bodies, blue/red/green palette swaps and
  50% alpha shadows do not. Treat it as placeholder/reference, not as the target.
- `human_sprites.png` is a resampled image with 131k colours; replace, do not fix.
- `ui_combat_animator.py` 64 px cell fits the battle spec. `assets.py` expects attack = 2 frames; the
  atlas will carry 5, so the loader reads frame counts from the atlas instead of `ANIM_FRAMES`.

## v0.3 revisions (2026-11-16), after comparing against Fire Emblem and Chrono Trigger references
- Render law: four tones per material (highlight rim, base, shade band, line) and a full outline on every
  side. The v0.1 dropped-lit-side rule read soft at sprite scale and is withdrawn. Highlight rims apply
  to hair, metal, eyes and blades.
- Portraits: the head fills about 70% of the 80x96 bust (58 px wide), eyes 9-11 px with lid, iris,
  pupil and highlight, hair overflowing the head profile with locks and a rim light.
- Battle mannequin: 4 heads tall (14 px head in 56), limb radii up ~40%, wider stance, weapon
  scaled to body (28 px blade), cast shadow ellipse under the feet, optional cape part.
- Generation: SDXL + pixel-art-xl LoRA (+ Canny ControlNet for final sheets) over the programmatic
  guide, grid-snapped to the model's 8 px pitch, quantised to the character's own families.
- Colour budgets stay at 16 / 22 / 24 (map / battle / portrait sheets).

## v0.4 portrait method (2026-11-16): derive, identify, rebuild
1. **Derive**: complete Fire Emblem reference portraits from the showcase videos, cut out with GrabCut,
   quantised to 20 colours, normalised to face right (left-slot speakers face right, right-slot speakers
   face left, so half the set had to be mirrored). Saved under `python/graphics/house_style/references/`.
2. **Identify**: the exemplar's elements are labelled and measured in `fe_portrait_anatomy_spec.json`:
   head 55% of the mug height, hair 43% of its width, eyes 5x3 px (far eye 4x3), 3 px mouth, brow at
   48% of the head, eye line at 54%, nose tip 76%, mouth 89%, ear 28% of the head, five hair tones, six
   skin tones, four cloak tones, no black outline (value contrast, darkest tones only on small
   features). Across the other references the chin is a flat-to-rounded plane 8-14 px wide and the jaw
   stays near full width until ~8 px above it.
3. **Rebuild**: `python/asset_pipeline/fe_portrait.py` authors geometry in the reference's own
   coordinates and renders every region as a lit form (height field, lambert from the upper left,
   quantised to the palette ramp, median-cleaned), with hair clumps and locks, a jaw shade band, a neck
   cast shadow, and pixel-placed features. The SDXL pixel-art pass runs on top of this guide.

## Findings from the reference reconstruction (2026-11-16), proposed changes for v0.5 (not applied)
Rebuilding the exemplar with our renderer and its own palette (`fe_reconstruct.py`, board
`fe_reconstruction_progress.png`) moved the pixel match from 22.7% to 41.8% and showed why the house
style falls short for portraits:
1. **High key.** The reference spends its lightest skin tone on 52% of the face (ours: 1%) and its
   lightest hair tone on 36% of the hair (ours: 2%); shading is a thin band on the shadow side. The
   v0.1 portrait rule "brightest step only on eyes, metal and rim highlights" is backwards and should go.
2. **Ramps by usage, not even steps.** Reference skin is cream, then a big jump to warm orange, then
   brown (6 tones used 52/22/7/7/9/2%). Our evenly spaced 5-step master ramps cannot express that. The
   lightest step of a portrait ramp must be a real skin tone, not a near-white highlight (pale characters
   wash out otherwise, verified in `house_default_vs_learnings.png`).
3. **Hue shift per material.** Skin shades go warm (orange, brown), hair shades go cool (blue-grey).
   The single ambient drift toward indigo makes every shadow purple-ish.
4. **No outline on portraits.** Edges come from value contrast and darker neighbouring tones; the
   v0.3 full-outline rule applies to sprites only.
5. **Silhouettes are smooth.** A rounded hair dome with a few long clumps; spikes and tufts read wrong.
   Garments are a few big simple shapes with one dark mass (high collar) that frames the face.
6. **Still missing after two rounds:** larger, lighter eyes with a coloured iris, streaky hair clumps,
   cloak highlights and creases, and a slightly bigger, more turned head.

## Open decisions (art director)
1. 32 px tiles at 2x (chosen) vs 16 px tiles at 4x (chunkier, GBA-like, faster to draw).
2. Battle sprites at 56 px (chosen) vs 48 px (cheaper, closer to the map look).
3. Whether named enemies also get the plum team ring or only generics (recommended: everyone gets the ring; only generics get the accent slot).
4. Portrait orientation: tall 80x96 (chosen) vs wide 96x80 (more shoulder, less hair).
