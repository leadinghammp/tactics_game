# Cast battle sheets: review rounds

One battle spritesheet per portrait in `portrait_sources` (18 characters). Each round: build all sheets, then the gate (`sheet_gate.txt`), then the contact sheet, then written feedback, then fixes.
Requirements every round:
- a different motion style per character
- master-palette colours only
- roughly the same figure size

## Round 1

**Cast (whole):** all 18 sheets built: 6 rows each (Idle, Attack, Critical, Dodge, Hurt, Death), 3–4.6 s of animation per character.
- **Sizes:** rest heights are 35.9–45.4 px with the same head radius (6.0–6.2). The crouching or teen bodies (Tobias, Pip, Maren) are about 82–86% of the median. Accepted as "roughly the same size".
- **Biggest fault: colour.** Blind nearest-colour snapping to the master palette wrecked hues:
  - Soraya's purple robe turned blue and her face red.
  - Fair faces went orange-red.
  - Idris's staff turned red.
  - Halden's halberd shaft dissolved into the background.
  - Ragnar's hair and face merged into one red mass.
- **Fix:** snap by material. Each material maps to one master family, matched by lightness.

**Uniqueness:** the motion signatures of some pairs are too close:

| Pair | Distance (threshold 3.0) |
|---|---|
| Pip / Ysolde | 1.6 |
| Soraya / Tamsin | 2.5 |
| Tamsin / Wilhelmina | 2.5 |
| Maren / Pip | 2.6 |

The knights are well separated (6.1–8.9): Darius's chop and shield bash, Leif's rising slash, Corin's spin cut, Ilsa's lunge flurry, Kaida's twirl and kick, Ragnar's leap slam, Halden's sweep, Idris's staff combo, Varek's sword and spell.

**Per character:**

| Character | Round-1 feedback |
|---|---|
| Brisa | Thrust reads; one critical frame's fist misses its crease. Face went red with the snap. |
| Soraya | Robe went blue, face red (colour). Staff still brushes her face while she descends (AP-19). |
| Tobias | Dash and stab read well. Brow merges with the hairline in 12 frames; freckles lost in 10 lunge frames. |
| Pip | Clean. Motion twin of Ysolde and Maren. |
| Darius | Chop and bash read, block dodge distinct. The sword blade crosses his face on the raise; the mouth touches the eye; the chest line is hidden behind the great shield in 14 frames. |
| Leif | The rising slash reads. The far fist floats in idle (the sword hand hides behind the shield arm); brows lost; the chest centre line is hidden. |
| Corin | Strong spin cut. Brows lost in fringe; the guard touches the face on the follow-through. |
| Ilsa | Lunge reads. Rapier tip runs off the canvas edge; amber pupils too light to read (AP-01); brows lost under her fringe. |
| Kaida | Twirl and kick read. Far fist floats in some frames; the near elbow bends the wrong way on the kick. |
| Ragnar | Leap slam reads, but the axe head sits on his face at rest. The beard braid is drawn behind the face; colours merge (colour). |
| Halden | Sweep reads. The halberd tip leaves the canvas; the shaft vanished (colour); far fist missing its crease. |
| Idris | Staff combo reads. Face and staff red (colour); amber pupils too light; mouth too faint on dark skin. |
| Varek | Sword then spell reads. The far fist floats (the sword arm hides behind the body); many stray pixels. |
| Tamsin | Pillar of light reads well. Motion too close to Soraya and Wilhelmina; brows lost under the hood. |
| Wilhelmina | Thorns read. Far eye lost in 5 frames; the staff crosses her face in death. |
| Nerys | Knife throw reads. Brows lost (dark hair over the brow line). |
| Maren | Kneel shot reads. Freckles lost in 40 frames; motion close to Pip. |
| Ysolde | Sky volley reads. Motion twin of Pip (1.6); many stray pixels. |

**Changes for round 2:**
- **Colour:** snap by material (per-material master family, lightness-matched).
- **Motion:** Tamsin gets an overhead two-handed raise and a staff drive; Wilhelmina shuffles forward before her tap; Ysolde steps in for a held sky shot and glides when she dodges; Maren kneels deeper and rolls when she dodges.

## Round 2

**Cast (whole):** material snapping fixed the hue identities. Soraya's robe is plum again (the master palette has no violet), Tamsin and Wilhelmina are white again, and Halden's shaft is visible.
- **New fault:** the cast is now too red. Matching by lightness inside one family sends dark browns and dark skin into the families' wine-coloured darks (#7F292D, #571B2C). Ragnar, Halden and Kaida read dark red, Soraya's face plum.
- **Cause:** the paintings are darker than each material's designed colour.
- **Fix:** a ramp per material (the designed colour's four tones, each snapped to the master palette with hue weighted above lightness).

**Uniqueness:** the motion signature now also tracks the weapon's path (the archers differ mainly in bow direction). The distances improved: Soraya–Tamsin 3.8, Tamsin–Wilhelmina 3.3, Maren–Pip 4.1. Pip and Ysolde are still the closest pair, at 2.9.

**Per character:** the motion changes landed:
- Tamsin's overhead staff drive now reads differently from Soraya's palm cast.
- Wilhelmina's forward shuffle reads.
- Maren's roll dodge is distinct.
- Ysolde's step-in reads, but her idle is identical to Pip's.

Face, brow and stray-pixel failures are unchanged from round 1 (138 gate lines); they are next once colour is settled.

**Changes for round 3:**
- **Colour:** per-part re-centring (the painted median lightness lands on the material's mid tone).
- **Ysolde:** a still, slow idle (she holds, she doesn't breathe like Pip).

## Round 3

**Cast (whole):** colour now reads as designed: Ragnar tan leather with ginger hair, Halden's brown coat, Leif's blue and Corin's grey. Every pixel is a master-palette colour (no palette failures).
- **Remaining colour fault:** deep-skinned faces (Soraya, Darius, Idris, Kaida) are maroon blobs. Their painted faces are mostly shadow pixels, which land on skin_deep's plum (#5E2337).
- **Sizes:** unchanged and roughly matched (35.9–45.4 px tall, one head size).

**Uniqueness:** Ysolde's still idle wasn't enough; Pip and Ysolde are still the one pair under the threshold. Every other pair is at 3.3 or more.

**Gate (141 lines):** the systemic problems are brows and strays.
- **AP-03 (brow merges with the hairline):** 17 of 18 characters. The brow sits right at the fringe line, so it merges.
- **AP-10 (stray pixels):** all 18. The master snap creates new isolated colours after the despeckle has run.
- **Per character:** 14 characters have a weapon touching the face outline in some pose (AP-19). The face-stamp problems are on the new heads: drift (9), dark band (7), goatee (6).

**Per character (seen on the contact sheet):**

| Character | Round-3 feedback |
|---|---|
| Halden | The sweep's smear draws as a long straight bar that floats like a detached stick; smears should be arcs. |
| Ragnar | Fixed by the colour change. The axe now reads against the leather. |
| Idris | White robe and staff read. Face is a maroon blob (skin). |
| Darius | Face maroon (skin). The great shield reads. |
| Tamsin, Wilhelmina | Clean white robes; the pillar of light and the thorns read. |

**Changes for round 4:**
- **Skin:** the full skin family, re-centred on its second tone.
- **Smears:** arcs around the grip.
- **Brows:** one forehead row trimmed above each brow pixel.
- **Strays:** a despeckle after the master snap.
- **Review:** a face-crop sheet (`cast_faces.png`) added.

## Round 4

**Cast (whole):** deep skin is fixed. Soraya's, Darius's and Idris's faces are brown rather than maroon. Smears are arcs now. Stray-pixel failures dropped from 18 characters to 8.
- **Brows:** the forehead trim didn't move AP-03 (still 17 characters). In the face crops the brows do show as strokes on most heads, so this is next round's question: is the check right, or the placement?
- **New:** hand-versus-face skin mismatches rose to 16 characters. Each skin part was re-centred on its own, so a small hand mostly in shadow re-centred darker than the face.

**Uniqueness:** unchanged. Pip and Ysolde are the one pair under the threshold.

**Per character (from the new 10x face sheet):**

| Character | Round-4 feedback |
|---|---|
| Leif, Corin, Halden, Nerys, Maren, Ysolde | Faces read: eyes, brows, mouths, signatures (Leif's lip, Halden's beard and wrinkles, Nerys's teal lids, Maren's freckles, Ysolde's blue eyes and lashes). |
| Brisa, Pip, Darius, Kaida | Eyes fuse into one dark band in some frames: the nose bridge between pupil and far eye is painted dark. |
| Ilsa, Idris | Amber pupils vanish on brown skin. |
| Tamsin, Wilhelmina | Faces go almost white: their skin (luma 150–152) sits at the fair/deep threshold and snapped to the fair ramp's top. |
| Ragnar | The axe head covers his face at rest. His two-handed axe is drawn in front of the torso, and his rest pose holds it up by his head. |
| Soraya | Brown face, eyes clear. |

**Changes for round 5:**
- **Skin:** all skin parts share the face's offset; the fair/deep threshold moves to 160.
- **Faces:** the nose bridge is forced to skin in every stamp; Ilsa and Idris get the darkest pupils.
- **Ragnar:** his animation rows rest the axe low (his painting's rest pose is unchanged, so no repaint).

## Round 5

**Cast (whole):** most of the remaining face failures came from my pipeline and gate, not the art:
- **Forced skin repainted.** The stamp's forced-skin pixels (brow gap, nose bridge, forehead) were repainted by the material snap in the owning part's colours (hair, hood), then sent by the global snap to ink grey or umber. They now take the skin ramp.
- **Gate bug, snapped skin.** The gate tested "skin" against the designed skin colour, not the master skin ramp the frames are snapped to.
- **Gate bug, two-row brows.** The brow check judged single pixels, so two-row brows (Darius's and Halden's signatures) could never pass. It now judges each brow column as one stroke.

Result: gate lines 129 → 115; brow failures 16 → 6 characters; the dark eye band 8 → 2 (the forced nose bridge); skin mismatch 16 → 5.

**Uniqueness:** unchanged. Pip and Ysolde are the one close pair.

**Per character (10x face sheet):**

| Character | Round-5 feedback |
|---|---|
| Darius, Ragnar, Kaida, Brisa | Faces read. Ragnar's face is clear now that the axe rests low. |
| Tamsin, Wilhelmina | Faces now warm brown (threshold fix), not white. |
| Idris, Ilsa | The painted skin is mottled into a checker of tones; the features drown in it. |
| Pip | The fair ramp's near-white top tone (#FFF0E1) shows as a white blotch on his cheek. |
| Corin, Leif | Brow reads by eye but fails the gate (dark hair directly above). Investigate. |

**Open:**
- weapons touching the face in some poses (14 characters)
- motion flags (13): strike speed and pops
- face drift across frames (9)
- chest centre line hidden (8)
- goatee on Brisa, Pip, Tamsin and Wilhelmina (8)

**Changes for round 6:**
- **Faces:** a majority filter smooths each face's own skin pixels (features untouched).
- **Fair skin:** uses the ramp's lower four tones.

## Round 6

**Cast (whole):**
- **Faces:** the majority filter cleaned the mottled skin; Idris's and Ilsa's eyes read again. Fair faces lost the white cheek blotch.
- **Gate:** 111 lines. The face problems are largely solved; the open failures are bodies and motion.

**Uniqueness:** Pip and Ysolde are still the one close pair (2.9). Ysolde's draw hand anchors at Pip's height, though her bow aims up.

**Per character (from the gate, confirmed on the sheets):**

| Character | Round-6 feedback |
|---|---|
| Darius | The raised sword's blade crosses his face (AP-19); the chest line is hidden behind the great shield. |
| Leif | The sword fist floats in 21 frames (the far forearm hides behind the body); the flourish blade touches the face. |
| Corin | The follow-through guard touches the face; the chest line is hidden under the mail. |
| Ilsa | The lunge's rapier tip leaves the cell (AP-23); the lunge pops in one step. |
| Kaida | The twirl blade crosses the face; the near elbow bends backward on the kick; the far fist floats. |
| Ragnar | The leap axe head passes the face; chest line hidden under the fur; far fist missing its crease. |
| Halden | The sweep leaves the cell; in death the halberd crosses the face; far fist missing its crease. |
| Idris | In death the staff crosses the face; far fist missing its crease. |
| Varek | Sword fist floats (28 frames); the far elbow bends backward on the raise. |
| Tamsin | The overhead staff leaves the cell; in death the far elbow bends backward (the staff hand stayed put while she sank). |
| Wilhelmina | Same death fault as Tamsin; the staff crosses her face in death. |
| Maren | The roll's bow crosses her face. |
| Brisa, Tamsin, Wilhelmina, Ilsa | Goatee: the master snap darkens the pixel under the mouth after the stamp checked it. |
| 9 characters | Face "drift" is mostly a feature hidden by a prop or clipped by the head edge, not a move. |

**Changes for round 7:** the pose fixes above.
- The chest ridge draws above the tabard on the roster knights.
- The chin pixel is always placed and kept skin through the snap.
- The crease falls back to the nearest visible fist pixels.
- Drift counts only features that moved.
- Ysolde's draw hand anchors higher, to match her raised bow.

## Round 7

**Cast (whole):** 111 → 73 gate lines.
- **Fixed:** the pose fixes cleared most props on faces (14 → 7 characters) and the hidden chest lines (8 → 3). The chin rule cleared the goatees. Smears are proper slash crescents (Leif, Corin, Kaida, Idris).
- **New finding, twin silhouettes (AP-11):** with 18 figures standing on the same spot, the old key-frame overlap test (0.55) flags most pairs of the same build. That says nothing about style; the motion check carries uniqueness.
- **New finding, mouth contrast:** the mouths of Soraya, Tamsin, Ysolde, Kaida and Idris sink into the skin after the master snap.

**Uniqueness:** Pip and Ysolde are at 2.8, still the one pair under 3.0. Every other pair is at 3.3 or more. The knights sit at 6–10.

**Per character:**

| Character | Round-7 feedback |
|---|---|
| Darius | The downswing frame is the fastest step but wasn't tagged as the blow. |
| Ilsa | The recovery and salute are faster than her thrusts. |
| Maren | The nock is faster than her release. |
| Ysolde | The draw start is faster than her release. |
| Wilhelmina | Recovery is faster than the tap. Her one-row lidded eye fails the pupil-count rule written for Tobias. |
| Tamsin, Halden | Staff or halberd still clips the cell in some frames. |
| Ragnar | The beard braid is drawn behind the face. |
| Varek | His dodge is a deliberate blink with a flash, but the pop check ignored the tint (a bug). |
| Idris, Soraya, Tamsin, Wilhelmina | Strays come back after the face smoothing, which ran after the despeckle. |

**Changes for round 8:**
- The fixes above.
- Mouths take the nearest master colour that clears the skin by 30 luma.
- The despeckle runs after the smoothing.
- AP-11's threshold rises to 0.72.
- The pop check skips tinted and strike frames.

## Round 8

**Cast (whole):** 74 gate lines; the grouped gate now prints real numbers.
- **Fixed:** the strike-speed tuning cleared Darius, Wilhelmina and Ysolde. The pop check now skips intended flashes and strikes. Silhouette twins are down to two pairs above 0.72 (Corin/Ragnar 0.75, Kaida/Idris 0.72); both pairs differ completely in motion (spin cut against leap slam, cutlass twirl against staff combo).
- **Brows:** the remaining brow failures are my stamp design. Corin's, Ilsa's and Leif's upper brow row has no skin under it, only one column does.

**Uniqueness:** Pip and Ysolde are at 2.6, the only pair under 3.0. Pose tweaks don't separate two planted archers; one of them has to move differently.

**Per character:**

| Character | Round-8 feedback |
|---|---|
| Ysolde | Pale-on-pale face: pupil contrast 38, white 79, the brow lost under the white hood. |
| Idris, Darius, Kaida | Mouth contrast 4 / 19 / 22 (measured against the ramp, not the real face median). |
| Maren | Freckles sit right above the mouth and yield in every frame. |
| Tobias | Freckles lost in the narrow lunge cheek (10 frames). |
| Leif, Kaida, Varek, Ilsa | The sword fist floats when it reaches forward across the body: the far arm stays behind the trunk. NOTES.md's depth rule says it should cross in front. |
| Ilsa | Pulling the rapier fully back over-folds the far elbow (-167°). |
| Tamsin | Still clips the top edge: I had the grip backwards (the hand must slide UP the staff). |
| Halden | The sweep still touches the right edge. |

**Changes for round 9:**
- **Brows:** the skin gap goes under the whole brow.
- **Mouths:** contrast is measured against the real face median.
- **Ysolde:** deepest blue pupils and a slate brow; she fires her sky shot from a backward hop.
- **Freckles:** Maren's move to the back of the cheek, and freckles may sit on any face pixel.
- **Depth:** a far arm reaching forward draws in front of the trunk (pose-dependent depth).
- **Poses:** Ilsa's pull-back shortens; Tamsin's grip slides up; Halden's sweep angles up; Darius, Corin, Kaida, Ragnar and Varek get clearance tweaks.

## Round 9

**Cast (whole):** failing frames 643 → 464 (28% fewer).
- **Brows:** the brow stamps now have skin under the whole stroke. Brow failures collapsed: Ilsa 43 → 3 frames, Ysolde 48 → 6, Leif 32 → 9, Corin 17 → 5.
- **Faces:** all 18 now show eyes, brows and mouths at 10x. Ysolde's deep-blue eyes and slate brow read under the white hood.
- **Depth:** a far sword arm reaching forward now crosses in front of the trunk (the NOTES.md depth rule, now applied to the roster).

**Uniqueness:** every pair now clears the threshold except Tamsin/Wilhelmina, at exactly 3.0. Pip and Ysolde separated (2.6 → 3.2): Ysolde fires her sky shot from a backward hop, Pip shoots planted.

**Per character:**

| Character | Round-9 feedback |
|---|---|
| Ragnar | The new in-between before the leap swings the axe across his face. That one frame bends his elbow backward, floats a foot without an air tag and hides his scar. |
| Tamsin | The staff crook pokes out of the top in the drive frames (grip 14 leaves 32 px of staff above her hand). Her strike step (4.6) is a hair under the fastest step (5.6). Motion twin of Wilhelmina at 3.0. |
| Tobias | Freckles still lost in the narrow lunge frames (10); the Critical strike is slower than the hop. |
| Pip | Cheek hidden in one death frame (face turned down). Acceptable. |

**Changes for round 10 (final):**
- **Ragnar:** an authored launch frame (axe rising behind his head).
- **Tamsin:** grip 21 in the drive and a longer palm drive; her dodge becomes a holy ward (she holds and a ring flares), unlike Wilhelmina's shuffle.
- **In-betweens:** they inherit air or hover tags from their neighbours.

## Round 10 (final review round)

**Cast (whole):** 69 gate lines, 443 failing frames (643 at round 8). Every pixel is a master-palette colour. Rest heights are 35.9–45.4 px with one head size.
- **Fixed:** Ragnar has an authored launch frame. Tamsin's staff stays in the cell and her dodge is a holy ward. In-betweens inherit air or hover tags.

**Uniqueness:** every pair of motion styles is at 3.0 or more apart. Tamsin and Wilhelmina are the closest (3.0, borderline): the holy ward against the shuffle, and the pillar against the thorns. The knights are 7–10 apart.

## After the review rounds: "choppy" (2026-11-25)

You found the frames choppy.

1. **Polish pass on the output** (majority clusters, spur and notch cleanup, corner removal, selective outline). It rounded corners slightly, but its outline used wine-coloured master darks, it ate Ragnar's hair spikes, and it tripled the failing frames. **Rejected.**
2. **Clean cel-shaded render without the painting.** It was flatter, but it lost real detail (Soraya's hem trim, folds) and scored 607 failing frames against 443. **Rejected**; kept behind `CLEAN=1`.
3. **Curved contours at the source.** Every body polygon is drawn as a Chaikin curve; the face, hair, beards, hoods, weapons and tiny marks keep their authored points. Shields, robes, coats and limbs are round instead of stepped, and the painted detail is kept. Gate: 372 failing frames, against 443. **Published.**

**Open issues (from `sheet_gate.txt`):**
- weapons touching the face in a few poses: 11 characters
- a few stray pixels
- brows on fringe-heavy heads in some frames: Corin, Ilsa, Leif, Nerys, Ysolde
- Tobias's freckles in narrow lunge frames
- Darius's chest line behind his great shield
- Tamsin and Wilhelmina at the motion-distance borderline

## Grid renderer loop (2026-11-26)

One Sonnet reviewer (medium effort) per character per round. Scores are jagged / readability / portrait / motion, 5 = best. "-" = no review.

| Character | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | R9 | R10 | R11 | R12 | R13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Brisa | 3/2/2/2 | 3/3/3/3 | 3/3/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/4 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 |
| Soraya | 3/2/2/2 | 3/3/3/3 | 3/3/3/3 | 3/3/3/2 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/2/3/2 | 3/3/3/3 | 3/3/3/3 |
| Tobias | 3/2/2/2 | 3/3/2/3 | 3/3/2/3 | 3/3/3/3 | 3/3/2/3 | - | 3/2/2/3 | 3/3/2/3 | 3/3/2/3 | 3/2/2/3 | 3/3/2/3 | 3/3/2/3 | 3/3/2/3 |
| Pip | 3/2/2/2 | 3/3/2/3 | 3/3/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/2/4 | 3/3/3/3 |
| Darius | 3/3/2/2 | 3/3/3/2 | 3/3/2/2 | 3/3/3/2 | 3/3/2/3 | 3/3/3/2 | 3/3/3/2 | 3/3/2/2 | 3/3/2/2 | 3/3/2/2 | 3/3/3/2 | 3/3/2/3 | 3/3/2/3 |
| Leif | 3/2/2/2 | 3/3/2/3 | 3/3/4/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/2 | 3/3/3/3 |
| Corin | 3/2/2/2 | 3/2/2/2 | 3/3/2/3 | 3/3/3/2 | 3/3/2/3 | 3/3/2/3 | 3/3/3/2 | 3/3/3/2 | 3/3/3/2 | 3/3/3/2 | 3/3/2/2 | 3/3/3/3 | 3/2/2/3 |
| Ilsa | 3/2/2/2 | 3/3/3/2 | 3/3/3/2 | 3/3/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/2 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 |
| Kaida | 3/2/2/2 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 |
| Ragnar | 3/2/1/2 | 3/2/2/2 | 3/2/2/2 | 3/2/2/2 | 3/2/2/2 | 3/2/2/2 | 3/2/2/3 | 3/2/2/3 | 3/2/2/3 | 3/2/2/3 | 3/2/2/3 | 3/2/2/3 | 3/3/2/3 |
| Halden | 3/2/2/2 | 3/3/3/3 | 3/3/3/3 | 3/3/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 |
| Idris | 3/2/2/2 | 3/3/3/3 | 3/3/3/3 | 3/3/2/3 | 3/3/3/4 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/2/3 | 3/3/3/4 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 |
| Varek | 3/2/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | - | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 | - | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 |
| Tamsin | 3/3/2/1 | 3/3/2/1 | 3/3/2/2 | 3/3/2/3 | 3/3/3/2 | - | 3/3/2/2 | 3/3/2/3 | 3/3/2/2 | 3/3/2/2 | 3/3/2/2 | 3/3/2/2 | 3/3/2/2 |
| Wilhelmina | 3/2/2/1 | 3/3/3/2 | 3/3/2/2 | 3/2/2/2 | 3/3/3/2 | - | 3/3/3/2 | 3/3/3/2 | 3/3/3/3 | 3/3/3/2 | 3/3/3/2 | 3/3/3/2 | 3/3/3/2 |
| Nerys | 3/2/2/2 | 3/3/2/2 | 3/2/3/2 | 3/3/3/2 | 3/3/2/2 | - | 3/3/3/2 | 3/3/3/3 | 3/3/3/3 | 3/3/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/3/3 |
| Maren | 3/3/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/2/3 | 3/3/3/3 | - | 3/3/3/3 | 3/3/2/3 | 3/3/3/3 | 3/3/3/3 | 3/3/2/3 | 3/3/3/3 | 3/3/2/3 |
| Ysolde | 3/2/2/2 | 3/3/3/2 | 3/2/3/2 | 3/2/2/2 | 3/3/2/2 | - | 3/3/3/2 | 3/3/2/3 | 3/3/3/3 | 3/3/2/3 | 3/3/2/2 | 3/3/2/3 | 3/3/2/3 |
| **Mean total (of 20)** | 9.1 | 11.0 | 11.1 | 11.0 | 11.4 | 11.5 | 11.4 | 11.4 | 11.4 | 11.4 | 11.2 | 11.5 | 11.4 |

- **Plateau:** the mean rose from 9.1 (round 1) to about 11.4 (round 5) and stayed there through round 13. Jaggedness is scored 3/5 almost everywhere, in every round after the first.
- **Round 14:** built and published, not reviewed (all 18 reviewers hit the account's usage limit).
- **Gate:** 115 grouped failure lines on the published set (102 in round 1). The gate did not improve; see `sheet_gate.txt`.

### Still visibly wrong in the published set (own check of `cast_contact.png`)

- Pip reads as a green hood; the portrait's yellow hair does not show.
- Tamsin's pillar of light is detached from the staff; Nerys still shows a plus-shaped spark.
- Ysolde's hop frame has a brown stick at the bow.
- Thin limbs and small heads keep faces and costume pieces from reading at 1x.
