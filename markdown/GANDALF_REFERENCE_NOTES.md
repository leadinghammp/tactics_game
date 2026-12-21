# GandalfHardcore packs: reference notes

Read and analysed 2026-11-29 from the `GandalfHardcore*.zip` files in Downloads. These are observations and measurements
only. No pack art is in this repository.

**Licence (pack READ ME files):** use and modification in games is permitted; reselling, redistribution, **AI training**,
game tools, NFT and printed use are prohibited. Not every zip carries a licence file. Do not copy pack pixels into the
project or feed them to an image model.

## Contents looked at
Layered character set (bodies, 7 special skins per sex, clothing, hair, hats, masks, ears, gloves, held items, back
items), a warrior, an archer, an animated NPC, slime and pets, overlay effects, icons, and a platformer set (tiles,
buildings, trees, props, parallax backgrounds). The "(1)" zips are duplicates, except Pet companion, where the two differ.

## Character construction
| | Pack | Our version 7 |
|---|---|---|
| Frame cell | 80 x 64 (archer 64 x 64) | per animation, about 170 x 105 |
| Standing body height | 42-45 px | 44-57 px (body templates) |
| Head to height (estimate) | about 1 : 4 | about 1 : 4.7 |
| Colours, dressed standing figure | 24 (one sample) | 19-24 |
| Silhouette outline | one near-black, 87% of edge pixels (same sample) | main colour 65%, the rest tinted |

- Draw order: back items, body, trousers, boots, shirt, hair, hat, held item. Each layer shares the cell grid and is drawn
  for every frame.
- Three to four tones per material. Hair is three dark browns or blacks. A shirt is four warm neutrals and one trim
  colour, which makes the collar and cuffs readable.
- Torso widens at the shoulders, pinches at the waist and widens again at the hips; legs taper into heavier boots.
- Identity comes from the outline of the head: buns, high tails, long sheets of hair, beards hanging below the chin, tall
  or wide hats. These extend 2-4 px past the skull.
- Held items change only shape and ramp between tiers; the grip point stays fixed.

## Animation (frames per row)
| Row | Layered set | Warrior | Archer |
|---|---|---|---|
| Idle | 5 | 5 | 5 |
| Walk / run | 8 / 8 | 8 / 8 (two run rows) | 8 |
| Jump / fall | 4 / 4 | 4 / 4 | - |
| Attack | 6 | 6 | 11 |
| Hurt | - | - | 5 |
| Death | 10 | 8 unarmed, 10 armed | 6 |

The warrior preview plays at 70-80 ms a frame with a 160 ms end; this says nothing about timing inside a game.

- **Idle:** a 1 px rise of the upper body; feet fixed.
- **Walk / run:** 1 px head bob twice per cycle; the sword is carried low and level.
- **Sword attack:** ready; blade up with the stance widening; two frames easing the blade back while the free hand reaches
  out for balance; one frame with a solid crescent about as large as the body, the body dropped 3 px and both hands
  together; one frame with a thin broken arc and a few dashes.
- **Bow:** bow limbs bend a step at a time, the string forms a V, a held draw of about four frames, release as a stretched
  arrow, then a dotted trail.
- **Hurt:** a white burst over the chest for two frames; the body barely moves.
- **Death:** the weapon drops early; stagger, buckle at the knees, a held slump, then the fall, with hair flipping up on
  the impact frame and two or three settling frames.
- **Air frames:** hair streams upward and a skirt balloons into a ring that shows its dark underside.
- **Cape:** a separate back layer with its own shape per state: hanging bell, trailing flare when moving, flat crescent
  when falling, folding away in death. One lit edge is enough to read it.
- **Effects:** separate 5-frame overlays in one to three colours (blood, buff, debuff, lines, stars).
- **Slime:** squash, stretch, hop; death breaks into fragments that thin out.

## Textures and scenery
Moved to [BACKLOG.md](BACKLOG.md). Character close-ups (faces, hair, bodies, poses) are in
[CHARACTER_REFERENCE_NOTES.md](CHARACTER_REFERENCE_NOTES.md).

## Ideas taken into version 8 (2026-11-29)
1. A cape shape per kind of movement: **lords only** (Leif).
2. Hair and skirts stream upward in leaps, falls and death.
3. Fold strokes on plain cloth and a hem-coloured cuff on sleeves.
4. One solid slash frame, then a thin broken arc.
5. The weapon leaves the hand early in death; hair is thrown past the head on impact.
6. Bows bend in four steps; a stretched arrow on release, then a dashed trail.

Version 9 went further on builds, poses and faces; see `cast_v9/NOTES.md`.

Heads, outline colours and sizes were left as they were: the pack's head is larger relative to its body than ours, and
larger heads are what was rejected in version 6.
