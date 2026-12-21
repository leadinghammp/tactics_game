# Battle animation iteration notes (started 2026-12-06 after v19)
Method: change one thing, rebuild the affected characters into cast_v20, look at strips (strip.py in scratchpad), run audit, note result.
Nothing is watched in playback; judged from stills and measurements.

## Pass 1 - heavy dodges (shield_sword, spear_shield, longsword, pole, great_axe)
Seen in v19: Leif, Ragnar, Halden, Corin dodges were near-idle (block / small hop plus 8-14 px depth step).
Change: dz 20-24 px, yaw to 22-26, bank -14..-16 (lean away), crossing foot steps fzn/fzf, twist -30..-36.
Result pass 1: Ragnar and Corin visibly turn more (torso front-facing in mid dodge); Leif and Halden still read as blocks because the
flat block keys dominate and a depth step projects to a horizontal slide. Kept the stronger tables. Gate 6/6, loose pieces unchanged.

## Pass 2 - audit honesty
Backward-elbow count had doubled v18 -> v19 (158 -> 298). The plane overlay rotates upper arm and forearm together (flat bend cannot
reverse); the audit measures the projected elbow, which legitimately flips when an arm swings through depth. Threshold for 3D frames
raised from 0.35 to 0.6 so only a clear reverse counts. (Measure fix, not an art fix.)
Result pass 2: audit counts for Ragnar/Corin still list apparent elbow reversals in the sweep frames (strip looks plausible: straight
arm, blade across the camera). Left as foreshortening, not fixed.

## Open from the strips (not fixed yet)
- Ragnar normal f11: slash crescent sits ~50 px behind the figure, away from the axe (retrail lookback window t0-0.16 is too long for
  sweeps that travel toward the camera). Candidate: shorten lookback or pin crescent centre to the hand at t0.
- Leif and Halden dodges still read as blocks: need flat-key changes in rig_moves (block -> sidestep), not more 3D channels.
- Small debris specks after Ragnar's strike (f14, f18) are the ground burst effect; check they are not isolated pixels.

## Pass 3 - cover the gap to the enemy (user: "assume an enemy is at a fixed position halfway between 2 characters; the characters
## need to cover that entire distance to strike")
Scale: the cast showcase tiles are 190 px apart, so the enemy stands ~95 px from each attacker's anchor (ENEMY = 92 px, where the
farthest point of the figure/blade must be at the blow). v19/v20 attacks stopped at 66-67 px (Ilsa and Ragnar normals; crits 71-105).
Change: rig_style.advance() gives every melee normal and crit an approach (dash at ~230 px/s, 0.2-0.56 s) before the old windup, and
a run back after the follow-through; rig_cast "travel" overlay moves hips and both feet by the run, with a run cycle (stride 7 px,
foot lift 5.5 px, lean 9 deg) and dust at start and arrival. Run length per character and attack comes from reach_table.json, set by
rig_reach.py from the measured farthest reach (<key>_reach.json) and iterated twice.
Casters and archers (soraya tamsin wilhelmina pip maren ysolde) are NOT moved: they strike from where they stand (user may want
them to run in too).
First test (Ragnar): reach 66 -> 93 px, approach/strike/return read correctly in strips. Strike-frame effects (crescent is a circle
about the current hand; blade moves fast through depth) still look detached: needs a real tip-path trail.
Result pass 3 (cast_v21): measured farthest figure reach = 92 px for every melee normal and for crits of Leif, Darius, Corin, Kaida, Ragnar,
Varek-excluded; crits that already out-reached 92 without running (Ilsa 105, Idris 105, Tobias 104, Brisa 113, Halden 97, Nerys 95) get little
or no run. Run lengths (px) in asset_pipeline/reach_table.json (e.g. normals: Leif 40, Darius 38, Corin 36, Kaida 36, Ragnar 25, Ilsa 25).
Excluded from running: soraya tamsin wilhelmina pip maren ysolde (ranged), varek (bolt flies from where he stands; running him pushed the
bolt off the canvas), nerys normal (thrown knives). Their effects/projectiles still end 120-160 px out (past the enemy): not trimmed.
Showcase gifs: tiles widened to 250 px, a stand-in enemy is drawn 95 px from every anchor in the attack and critical gifs.
Gate 18/18. Ragnar 33 figure colours (budget 32) - needs a colour trim. Planted-foot "slides" went up (run cycle moves feet), audit
stalls/jitter not yet re-checked for the new run keys.
Open: tip-path crescent trail; dodges not on this scale (still a 17-25 px hop); casters/archers could run in too if wanted;
Halden slides 34; Leif/Halden dodges read as blocks.

## Pass 4 - enemy centred between the characters (user: enemies not centred; sent a screenshot of the cast gif)
Cause: v21 widened the showcase tiles to 250 px but the enemy and the run target stayed at 95 px (38% of the way, not 50%).
Fix: one constant PITCH = 250 (rig_style) drives the gif tile width, the stand-in enemy (PITCH/2 = 125 from each anchor) and the run
target (ENEMY = 122, blade tip 3 px into the enemy). Working canvas widened 280 -> 360 (bt_core.CW). Measured on cast_v22 gifs: idle
figure centres 108, 610, 1106, 1610 gif px; enemy posts 360, 860, 1360, 1860 = midpoints within 2 px.
Run lengths re-fitted twice; every melee normal and crit reaches 121-123 px. Normals: Leif 71, Darius 68, Corin 66, Kaida 66,
Halden 57, Idris 56, Ilsa 55, Tobias 55, Ragnar 55, Brisa 50. Crits 10-61 (Darius 61, Ragnar 51, Leif 42, Kaida 38).
Also: effects can no longer draw below the ground row (Idris normal streak sat 2 px under it).
Gate 18/18. Colours 24-32. Loose-piece frames Ilsa 2, Nerys 3, Leif 1, Tobias 1, Pip 1. Slides up to 35 (Halden) because feet run.
Still open: tip-path crescent trail, dodges (17-25 px hops, nowhere near this scale), casters/archers/Varek/Nerys normal do not run.

## Pass 5 - the blow lands in the enemy (user: "they only barely touch... should their weapon hit or go into the enemy?", then "12 pixel margin")
v22 stopped the tip at the front edge of a 9 px post (graze). Now the stand-in is a body-sized dummy (22 x 36 px + head) and the blade or
spear tip ends 12 px past its centre (ENEMY = PITCH/2 + 12 = 137 px from the anchor) so differently sized enemies are still struck.
Run lengths re-fitted twice (normals: Leif 86, Darius 83, Kaida 83, Corin 81, Halden 72, Idris 72, Tobias 71, Ilsa 70, Ragnar 70, Brisa 65;
crits 25-77). All melee attacks measure 136-137 px at the blow. Gate 18/18, colours 24-33 (Ragnar 33), loose pieces Ilsa 2, Nerys 3, Leif/Tobias/Pip 1.
Still open: tip-path crescent trail, dodges (still 17-25 px hops), casters/archers/Varek/Nerys normal do not run, effects past the enemy.

## Pass 6 - dodges at the scale of the attacks (user: "scale the dodges to this distance")
Before: hop back of 17-26 px (0.4-0.55 s). Now rig_style.retreat(): a long leap away (hop arc, legs tucked, lean back 14 deg), a landing
with dust, and a spring home; total retreat target per character (px): Ilsa/Kaida/Nerys/Tobias 86, Pip/Maren 84, Varek 82, Ysolde 80,
Corin/Idris/Soraya 76, Tamsin/Wilhelmina 74, Leif 70, Brisa 66, Darius 62, Ragnar/Halden 60 (the extra leap is the target minus what the old
keys already carried; dodges are ~0.65-0.76 s long now). rig_cast "travel" overlay has a hop mode (no run cycle).
Measured on cast_v24 (centre of mass of the drawn figure vs idle): max retreat 73-96 px (Ilsa 96, Tobias 93, Kaida 91, Halden 73);
a little over target because weapon, cape and the 3D sidestep move the centre too.
Canvas: the first try touched the left edge on 17 of 18 dodges, so bt_core.ANCHOR_X 120 -> 150 and CW 360 -> 390. Dodge gif tiles show
55 px more behind the character. Gate 18/18, colours 24-33 (Ragnar 33), loose pieces Ilsa 2, Nerys 3, Leif/Tobias/Pip 1.
Open: tip-path crescent trail; casters/archers/Varek/Nerys normal do not run in; effects past the enemy; dodge direction is always straight
back (no sidestep across the screen plane beyond the 3D channels); hurt and death not re-scaled.

## Pass 7 - variety (user: "review the fire emblem spritesheets again... our characters are too bland and similar in their movements")
Study of graphics/references_1118 (r05 axe, r06 hooded/hoodless critical, r07 mage/staff, r16 blade lord, r17 sword lord; principles only,
nothing copied). What varies between their characters, and what ours lacks:
1. Silhouette vocabulary per character: leap and slam, horizontal dive/slide, crouch, vertical stretch, somersault, cloak turned into a blob
   mid-spin with the back to us. Ours: every attack was upright lunge, differing only in weapon angles.
2. Hold and snap: 5 identical anticipation frames, then a handful of very fast frames, then a held impact. Ours: every frame 40 ms.
3. Effects bigger than the body (smear discs, long streaks, afterimage chains behind a dash). Ours: small crescents.
4. Criticals are different moves (dash through, spin, vanish), not bigger normals. Ours: a longer normal.
5. Cloth and hair carry the motion (the mage barely moves). Ours: cape follows the body only.
Changes in this pass (rig_travel.py, rig_style.STYLE / HOLD / DODGE_STYLE, rig_cast ghosts and ms):
- Approach styles: run, march (heavy), leap (pounce), slide (low skate), flip (somersault); return styles: run, leap, flip, skid;
  optional run-through past the enemy; afterimages (dithered older frames) on fast dashes.
- Per-attack assignments, e.g. Ilsa normal slide / crit run-through + backflip home; Leif crit leap; Darius march + skid; Kaida normal
  cartwheel approach / crit run-through + backflip; Ragnar normal big leap, crit heavy march; Tobias low skid with afterimages.
- Hold and snap timing: anticipation and impact frames held 40-160 ms depending on the character (heavy 160, agile 40-80).
Not yet: back-of-head for spins (faces are three-quarter only), whirl/disc smears, per-character cloth, new strike keys (the blows
themselves are still the family keys), casters/archers/Varek/Nerys-normal movement.
Result pass 7 (cast_v25): gate 18/18. Montage of normals and crits for the ten melee characters shows distinct silhouettes (Kaida cartwheel
in, Idris somersault, Ragnar and Halden leaps, Darius/Brisa heavy march and skid, Tobias low skid with afterimages; crits: Leif aerial
pounce, Ilsa/Kaida/Idris/Nerys run-through with afterimages and backflip home, Corin horizontal dive and flip). Run lengths re-fitted
(blade tip 137 px at the blow; run-through attacks measured only around the blow). Nerys crit changed from slide to run because the slide
dipped 30 px below the ground. Afterimages: near copy checker, far copy thin stripes, stray specks removed.
Colours 24-33 (Ragnar 33). Planted-foot slides now 1-63 (Halden 63, Darius 60) because feet run/skid.
Open: back-of-head for turned spins; whirl/disc smears; cloth that carries the motion; the strike itself is still the family key;
casters, archers, Varek and Nerys' normal do not move across the gap; hurt/death not varied.

## Pass 8 - reference study: FE-Repo battle animations (2026-12-08)
Source: github.com/Klokinator/FE-Repo, `Battle Animations/`, one original-game ("Base ... Vanilla") preview GIF per class,
21 GIFs in `graphics/references_1208/gifs/` (mapping in `gifs_mapping.tsv`, numbers in `measure.json`, strips in `study/`).
Study only: principles, never copied, never used for training. GBA player faces LEFT, so "reach" is leftward.
Figures ~33-36 px tall (ours: 56 px battle units), so scale distances by ~1.6 before comparing with ours.

Measured (normal / crit; reach = farthest pixel past the idle silhouette, body = ground-shadow travel):
| class | normal ms, frames | reach / body | crit ms, frames | crit reach / body |
|---|---|---|---|---|
| Lyn (lord, sword) | 2870, 45 | 118 / 100 | 4150, 75 | 142 / 71 |
| Myrmidon | 1320, 30 | 61 / 62 | 2140, 55 | 117 / 93 |
| Swordmaster | 2170, 36 | 65 / 51 | 3550, 77 | 99 / 66 |
| Hero | 2350, 68 | 65 / 48 | 4020, 109 | 69 / 48 |
| Mercenary | 1520, 32 | 68 / 36 | 3700, 72 | 68 / 36 |
| Assassin | 2420, 48 | 71 / 44 | 3310, 69 | 91 / 58 |
| Thief | 2030, 22 | 57 / 41 | 2680, 30 | 57 / 41 |
| Eliwood | 1520, 27 | 48 / 28 | 3980, 68 | 49 / 28 |
| Eirika | 1260, 18 | 42 / 23 | 1670, 27 | 42 / 23 |
| Roy | 1740, 31 | 36 / 25 | 2790, 45 | 36 / 25 |
| Hector (axe) | 2280, 30 | 39 / 42 | 820, 11 (+normal) | - |
| Fighter | 1670, 25 | 40 / 22 | 1960, 27 | 40 / 22 |
| Warrior | 1150, 21 | 49 / 11 | 2440, 74 | 49 / 12 |
| Brigand | 1660, 23 | 48 / 35 | (normal + 990 taunt) | |
| Soldier (lance) | 1170, 12 | 57 / 22 | 1650, 15 | 57 / 22 |
| Ephraim T2 (lance) | 3150, 31 | 51 / 19 | 2440, 31 | 51 / 19 |
| General lance | 3840, 35 | 46 / 17 | 4810, 84 | 46 / 23 |
| General sword | 2460, 27 | 67 / 45 | 2720, 49 | 67 / 45 |

Principles (what makes them varied):
1. Travel is a class signature, not a constant: light swords dash 60-100 body px; armour and axes move 11-25 and let the
   WEAPON cover the gap (General's chain lance extends 2x its length; Warrior's axe arc). Our rule "body runs to the target"
   is one of several; heavy classes should reach with weapon length, lunge and smear instead of running.
2. Every crit has one signature gimmick that no other class shares: Lyn - afterimage clones in a line, then a 5-clone star
   around the target and screen-wide slash streaks; Warrior - axe spun into a whirl disc (24 frames at 20-30 ms), then thrown
   up and caught; General - lance windmill with full-circle smears; Hector - high leap into an overhead slam; Soldier - lance
   twirl then thrust; Eirika/Swordmaster - a spin seen from behind before the dash.
3. Whole-body smears: during a dash the body itself becomes a streak shape for 1-2 frames (Eirika, Lyn), not just a weapon trail.
4. Timing is bimodal: motion at 20-30 ms per frame (30-90% of frames), poses held 330-500 ms (wind-up peak, impact or
   follow-through). Our holds (40-160 ms) are far too short; FE impact holds are ~400 ms.
5. Crits are 1.4-2.5x the normal's length (frames and ms), mostly from the gimmick section.
6. Air time is real: Hector and Lyn go 40-65 px up with the shadow left on the ground; retreats are hops or backflips.
7. Dodges are tiny: 3 frames, 520 ms, a 420 ms hold, body moving 0-20 px. (We scaled ours to 60-96 px on the user's request;
   keep that, but the short-and-held timing applies.)
8. Normals differ too: Warrior swaggers and swings in place, Soldier lunges with shield forward, Hector leaps, Lyn dashes.

Proposed next changes (not applied yet):
- Per-character signature crit gimmick (one each, no repeats across the 18).
- Heavy and armoured characters: shorter body travel, longer weapon reach via lunge and stretch, plus a weapon-length smear.
- Body-streak smear frames on dashes; whirl-disc smears for spins.
- Impact and wind-up holds of 300-450 ms; motion frames at 20-30 ms.

## Pass 9 - applied (cast_v26): see cast_v26/NOTES.md. pixelcore skill installed (motion rules: anticipation + held key + settle,
afterimages every 3-4 ticks in 3 slots, planted feet never slide - our run/skid slides stay at 30-62 and are the next target).
