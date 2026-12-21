# Character and animation reference notes

Packs downloaded 2026-11-29, character and effect content only. Observations and measurements; no pack art is in this
repository. Construction and frame rows of the GandalfHardcore set are in [GANDALF_REFERENCE_NOTES.md](GANDALF_REFERENCE_NOTES.md).
Icons and scenery are listed in [BACKLOG.md](BACKLOG.md).

## Licences read
| Pack | Terms in the zip | How it was used here |
|---|---|---|
| GandalfHardcore (all) | No redistribution; **no AI training** (not every zip has a licence file) | Viewed and measured |
| FREE Viking 2D Pixel Art | Use in games, modify; no resale; no NFT | Viewed and measured |
| Fantasy Realms-RPG | No licence file | Viewed and measured |
| Tideglow Pixel Fishing | Use in finished projects; no redistribution; art is declared AI-generated | Viewed |
| Pixel VFX 10 sample | Use in games; no resale | Viewed |
| Pixel Magic Effects | No redistribution; **no AI training or testing** | Frame data only, art not viewed |
| RPG Maker battle animations | No redistribution; **no machine-learning training** | Frame data only, art not viewed |

Never copy pack pixels into the project or feed any of these to an image model.

## Proportions
| Figure | Height px | Heads tall (estimate) | Colours | Rendering |
|---|---|---|---|---|
| Our version 9, ready stance (hair included, no weapon or shield; crouches count) | 43-60, median 57 | about 4-5 | 22 | clean palette |
| Gandalf male / female body | 43 / 42 | about 4 | 11 / 12-13 bare, about 24 dressed | clean palette |
| Viking (with weapon: 41 wide) | 37 | about 2 | 20 | clean palette |
| Fantasy Realms "Char" | about 64 | about 2 | 1700-2100 | painted, soft edges |
| Fantasy Realms "Char 2" | about 87 | about 6 | 1400-1900 | painted, soft edges |

The painted figures are useful for proportion only; their edges and colours do not match this project.

## Body types: strong, weak, male, female
- **Gandalf** has exactly two bodies. Widths down the standing figure, arms included (8% to 90% of height):
  male 9, 9, 11, 14, 14, 15, 16, 11, 11; female 9, 9, 9, 14, 14, 14, 13, 10, 9. The female body reads through a narrow
  upper chest, a narrower waist below it and thinner legs. There is **no strong, weak, old or heavy variant**; clothing
  carries all the difference.
- **Strong, tall (Char 2):** front view about 44 px at the shoulders and 27 at the waist (1.6 : 1), a neck nearly as wide
  as the head, upper arms standing clear of the trunk, forearms thick, boots wide.
- **Strong, compact (Viking):** short legs, wide bent stance, head with helmet and beard about half the height; strength
  comes from the outline of horns, fur shoulder and shield more than from anatomy.
- **Frail or unnatural (Lich):** hunched, narrow, floating, with a torn cape wider than the body. No frail human figure.

These figures are from before version 9, which gives every character its own build (`bt_figures.py`): chest : waist on the
shared templates ran from 1.12 to 1.56.

## Faces: eyes and mouths
- Gandalf head: about 10 x 11 px inside the outline, three-quarter view.
  - Male: a dark brow-and-lash bar over a one-pixel pupil, the near eye on the face's edge; no drawn nose (a lit column
    implies it); a two-pixel white grin.
  - Female: shorter bar, pupil, two-pixel red lips and one blush pixel.
  - Five skin ramps over identical face geometry. In death frames the mouth turns into a dark line and the eyes into a
    flat lid line.
  - Special skins change only eye colour (red, yellow, teal) and mouth (the ghost has none).
- Chibi "Char": very large dark eyes (about a quarter of the face height) with a white catchlight, almost no mouth.
- Viking: two bright blue pixels under the helmet rim; the beard hides the mouth.

Our 18 faces vary more than any of these. A toothed grin was added in version 9.

## Hair and headwear (Gandalf)
| Male | Female |
|---|---|
| high small topknot over cropped sides | large round high bun |
| full beard to the chest with swept-back hair | high ponytail with a curled tip |
| short beard with short hair | long straight, one lock over the shoulder |
| big side-swept mop | side-parted long sheet |
| long, tied straight back | jaw-length bob |
| rows of braids or locs (shield maiden) | long waves over one shoulder |
| jaw-length bob with a crown | low side bun with a flower |

Each style comes in black, dark brown, red, light brown and blond. Styles are told apart by outline: buns, tails and
beards stick out 3-6 px from the skull, and no two share a top edge.
Since version 9, Soraya wears locs and Tamsin a low side bun with a pin; topknot, round bun, crowned bob, braided rows and an
ornamented bun are in the library (`bt_parts.py`) but worn by nobody.

## Poses
| Stance | Seen in | What makes it read |
|---|---|---|
| Relaxed three-quarter, weight on one leg | Gandalf | 1 px shoulder drop, free hand open |
| Squat guard, weapon low behind, shield in front | Viking | knees out, trunk low, weapon outside the silhouette |
| Straight side or front stand | Char 2 | none; flat |
| Floating, cape spread | Lich | no feet, ragged lower edge |
| Seated at work | Tideglow fisher | legs folded, only the tool moves |

## Animation
| Source | Rows (frames) |
|---|---|
| Gandalf layered | idle 5, walk 8, run 8, jump 4, fall 4, attack 6, death 10 |
| Gandalf archer | idle 5, shot 11, walk 8, hurt 5, death 6 |
| Viking | idle 13, run 8, jump 7, attack 8 |
| Char / Char 2 (side) | 4 per row / 4-12 per row, attack 10 |
| Lich, boar, slime | boar idle 5, attack 8, death 7; slime 7 per row; lich death 5 |
| Tideglow fisher | idle 4, cast 6, lift 6 (one pose; rod and line move) |

- **Axe swing (Viking):** two wind-up frames, one solid crescent larger than the body, then four frames that decay: a
  split arc, separate strokes, dashes, nothing. The trail stays where it was swung while the body settles.
- **Slash effects (Fantasy Realms, 12 frames):** a spark or flame gathers, the crescent grows to full over about four
  frames, breaks into fragments, fades. Arrows fly 8-9 frames with a changing tail, then burst.
- **VFX sample (5-8 frames, 32 px):** spark, growth, peak with a star at the tip, thinning darker shape, one dot. Impacts
  are a ring that expands while darkening.
- **Death:** slime changes face before melting; boar rears, folds and settles; lich flares, loses crown and staff,
  collapses into a smoke heap.
- **Frame data only:** magic effects use 8-16 frames at 10-16 fps (loops mostly 12 fps); the RPG Maker set 8-36 frames.
- The Char 2 attack moves one arm over fixed legs and is a useful example of what to avoid.

## Taken into versions 8 and 9
Strong, feminine, lean, wiry and old builds; wider stances for the strong, a hip-cocked stance, a bow-high stance; a toothed
grin; a slash that decays over three frames; a glint before a critical; knees-first deaths for the heavy; folded hit
reactions for the frail; topknot, round bun, crowned bob, long sheet, braided rows and ornamented bun added to the hair library (`bt_parts.py`).

## Candidates not yet applied
1. Walk, run and jump rows (present in every character pack; our battle sheets have none).
2. Impact rings that darken as they expand.
3. A death for undead or bosses that ends in a smoke heap with the crown or staff falling separately.
