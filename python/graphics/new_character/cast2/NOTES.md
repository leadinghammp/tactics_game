# cast2 battle sheets (2026-12-08)

Built by `python -m cast2.build <this folder>` from `python/asset_pipeline` (about 25 s for all 18, CPU only).

- `KEY_sheet.png`: rows stand, attack, critical, dodge, hurt, death; 200x104 cells, 40 ms frames, #FF00FF behind transparent pixels.
- `KEY_sheet.json`: atlas with cell size, anchor, frame counts, loop flag and hit frames per row.
- `KEY_anim.gif`: all rows at 3x, with a grey practice post at the enemy's centre (preview only).
- `lineup.png` / `lineup_1x.png`: everyone in their stance.

Rules the build keeps:
- Melee weapon hits end with the weapon tip 12 px past the enemy centre (125 px ahead), measured on every hit frame.
  The exceptions are on purpose: Darius's shield bash, Idris's vault kick, Halden's hook, Varek's crescents and
  Tobias's thrown knives.
- Casters and archers stay put. Their bolt blooms on the enemy and their arrow sticks 12 px past.
- Cream flash on critical contact, highlights off on hurt, and death fades to ink and then dithers out (ART_STYLE.md).

Code: `cast2/roster.py` (the 18 looks), `looks.py` (builds, haircuts, weapons), `body.py` (3D rings -> parts),
`figure.py` (raster, light, master palette), `stances.py`, `moves.py` (shared rows, helpers), `signature.py` (each
character's own attack and critical), `anim.py` (timing, effects), `cast_gif.py` (`cast_all.gif`: everyone in sync).

Open: the sheet format differs from ART_STYLE.md (64 px cells, 3-6 frames per clip). Either the config changes or a
key-frame export is added.

Variety (2026-12-08): each roster entry has `size=(height, width)` scales on top of its build (0.92-1.1 tall,
0.9-1.1 wide) and `arms_style` (`stances.py`): `rest` = where a free off hand sits in the stance, `far` = where it goes on
the strike or cast, `ext` = how bent the weapon arm is at full extension, `point` = how a caster aims.

Signature attacks (`signature.py`, 2026-12-08, second pass "more fantastical"). Every character has their own approach,
cut, hit count and effect, and the physicality is stretched on purpose: leaps far higher than a body could manage, flips,
a dive from out of the picture, afterimage dashes, ground quakes, and rune circles for anyone who uses magic:

| who | attack | critical |
|---|---|---|
| Brisa | sprint behind the shield, shield bash, spear overhand over the rim | crouch, leap out of the top of the picture, dive spear-first (quake), back flip off |
| Darius | heavy march, shield bash, cleave that cracks the ground | holy rune circle and lit blade, charge, shield slam, rising cut into the air, cleave from above |
| Leif | afterimage dash, flat sweep, hopping spin back | rising cut that throws him up, two cuts in the air, plunge (quake) |
| Corin | low guard, run, rising cut that carries him into the air | eyes shut, one blur through the enemy, held finish; only then do three cuts open on the enemy |
| Ilsa | two advances, balestra jump, long lunge with afterimages | salute, fleche at a run, five thrusts too fast to follow, final lunge |
| Kaida | bounding hops, cartwheeling front flip, X cut | cutlass twirl, high leap, double somersault that saws through twice, plunge, back flip home |
| Ragnar | roar, charge, leap, ground-cracking cleave | roar that raises dust, two spinning sweeps, jump and slam (quake) |
| Halden | halberd wheeling overhead as he strides in, wide sweep, planted | lowered lance charge, thrust, hook and drag, leap and cleave from above |
| Idris | sliding sweep at the legs, handspring over the staff, blow from above | vault kick, back flip off the enemy, crushing blow on the way down |
| Varek | the blade traces a rune circle in the air, a cut through it throws a crescent | rune circle at his feet, blur dash and cut, back flip away, crescent from the top of the flip |
| Soraya | rune circle under her, a second one upright before the orb, one bolt through it | rises on her circle, a circle opens under the enemy, three bolts, great bloom |
| Tamsin | bowed prayer, holy circle under the enemy, column of light into it | kneels in her own circle, glowing staff, column twice as wide with a flash and quake |
| Wilhelmina | two taps, a rune circle drawn with the knob, wobbling orb through it | hobbles in, a front flip far too spry for her years, a bonk that shakes the ground, a second for luck |
| Nerys | afterimage dash, two cuts, back flip out | four-cut flurry, front-flip spin cut through the enemy, back flip home |
| Tobias | crouched creep, pounce and stab from the air, knife twist, back flip off | back flip in place throwing a knife from upside down, a second knife, blur dash and stab, back flip home |
| Pip | run-up, jump, shot from the top of the jump | three shots: standing, from a hop, from upside down in a back flip |
| Maren | slides onto one knee in dust, slow full draw, flat shot | three arrows at the sky, a rain of arrows on the enemy |
| Ysolde | still draw, frost rune before the bow, arrow through it trailing ice, burst | leap back into the air, draw at the top in a frost rune, two arrows together, crouched landing |

Body: pose key `roll` turns the whole figure in the picture plane about its middle (counter-clockwise +; front flip
0 -> -360, back flip 0 -> +360); weapons turn with it. Key times snap to the 40 ms frame grid (`anim.sample`), so a
run of one-frame keys (a flip) shows each key exactly and the roll never interpolates backward.

Effects in `anim.py`: lob<h> (arcing arrows and orbs), sky@<t>, knife@<t>, arrowb@<t>, trail, orb<t>, wave<t>,
pillar<1-4>, gather<1-3>, aura (outlines the weapon only), at<dy> (spark height when no blade crosses the enemy;
otherwise the spark sits where the blade crosses). Swing smears are a fan about the hilt, so a cut made on the run does
not smear back along the path. Added in the second pass: ghost (dithered afterimages from 2 and 4 frames back, for fast
moves only: slow runs pile them onto the body), speed (lines streaming back), fall (streaks above a diving body),
dust<1-3> / edust<1-3> (at the character's or the enemy's feet), quake<1-3> (ground shockwave at the enemy),
circle<1-4> / ecircle<1-4> (rune circle on the ground under the character or the enemy; the far half goes behind the
body), sigil<1-4> (an upright rune circle before the weapon tip, kept clear of the body), slashes<1-3> (cuts opening on
the enemy after the blow), rain@<t> (a volley of arrows falling on the enemy).

Edges: frames touching the top of the cell on purpose: Brisa leaving and diving back in, Maren's arrows going up and the
rain coming down, Tamsin's column. Nothing else touches the top or the sides.
