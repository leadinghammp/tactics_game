# Cast battle sprites: all 18 portraits

One battle spritesheet per portrait in `portrait_sources`. Everything lives in this folder: sheets, previews, layer views and notes. The review rounds are in `REVIEW.md`.

## What is here

| Files | What they are |
|---|---|
| `{ch}_sheet.png` | The spritesheet: true-size cells, one animation per row (Idle, Attack, Critical, Dodge, Hurt, Death), magenta key, master-palette colours only |
| `{ch}_sheet.json` | Cell size, origin, ground row, palette, and per row: name, frame count and ms per frame |
| `{ch}_sheet_3x.png`, `{ch}_battle.gif` | Labelled 3x preview of the sheet; the whole sheet as one gif |
| `{ch}_layers.png` | Rest and strike frames with every layer (limb, garment, weapon) in a label colour, like the colour-coded template mannequin |
| `cast_contact.png`, `cast_faces.png`, `sheet_gate.txt` | Cast review: key frames of every character, 10x face crops, gate result |
| `{ch}_{seed}.png`, `{ch}_{seed}_64.npy` | Source paintings from the earlier SDXL paint pass; not used by the grid renderer (kept for `CLEAN=0`) |

**Rebuild every sheet** (from `asset_pipeline/`): `python cast_sheet.py` writes into this folder, about 10 minutes. The defaults are the published settings (`GRID=1 CLEAN=1 PUPPET_K=8`). `python cast_sheet.py <out> brisa,ilsa` rebuilds a few characters elsewhere.

**The previous look** (painted re-stack, curved contours): `GRID=0 CLEAN=0 PUPPET_K=4 python cast_sheet.py <out>`.

## Pipeline (grid renderer, every frame)

1. **Puppet.** `cast_puppets2.py` holds the four bodies (Brisa knight, Soraya caster, Tobias rogue, Pip archer). `cast_roster.py` makes the other 14 as variants: their own bones, stance, palette, hair, headgear, beard, cape, weapon, and costume pieces (`pauldron_mat`, `strap`, `buttons`, `medallion`, `fur_size`, `hair_scale`, `cape`). Every part is a **layer** with a depth on one shared scale (the template rule: each limb, garment and weapon is its own layer).
2. **Grid rasterisation** (`GRID=1`). Everything is built on pixel centres, so no feature straddles a pixel:
   - Limbs are capsules of pixel discs along the bone.
   - Ellipses sit on pixel centres with half-pixel radii; lines are 1 px Bresenham.
   - Polygons are cleaned of 1 px spurs and notches.
   - **Shafts** (spear, halberd, staff, quarterstaff) are capsules on pixel *corners*, giving a 4 px shaft: outline, a 2 px light core, outline.
   - **Blades** always get a light core inside the 1 px outline.
3. **Layer rings.** Where a layer's edge meets an earlier layer of another limb or material, it gets a 1 px dark line in true draw order. If the two materials are close in value (hair on face, arm on torso), the line is **ink** (#221C33).
   - The silhouette outline is uniform ink.
4. **Depth fixes per frame.** These rules run when a frame is rendered:
   - **Arm in front:** a far forearm and fist reaching forward come in front of the trunk.
   - **Attached hand:** a fist with no arm touching it gets its forearm drawn directly under it.
   - **Weapon behind the head:** a weapon that would cross the face goes behind the head.
5. **Face stamp** (`face_decal.py`): eyes, brows, mouth and the character's signature.
6. **Master palette by material** (`cast_sheet.snap_material`):
   - Each material gets its own ramp.
   - **Skin** uses one peach-to-brown ramp built from master colours, so hands, skull and neck match the face. The master skin ramps fall to salmon and maroon.
   - `FAMILY_OVERRIDE` picks the family where the nearest hue would be wrong (a hood, cape or hair).
7. **Animation.**
   - **Rows:** `cast_sheet.py` (the first four) and `cast_moves2.py` (the other 14).
   - **In-betweens:** eased. Weapon and staff angles take the short arc, so a backswing goes round behind, not forward through a thrust. Any jump over 7 px between two non-strike frames gets an automatic in-between.
   - **Lunges:** strike travel per character in `LUNGE`.
   - **Effects:** master colours only; no sparkle stars or smear trails in grid mode. Arrows and knives stay attached on release.
   - **Tints:** flash, hurt and fade keep the outline, and the fade is a darker shift, never a ghost.
8. **Gate:** `anti_patterns.py`, `face_pass.body_checks`, `joints_check.py` and the cast checks judge every frame before effects and tints.

**Switches** (environment):
- `GRID` (1)
- `CLEAN` (1 = cel-shaded puppet; 0 = the old painted re-stack)
- `PUPPET_K` (8)
- `CURVE` (2)
- `POLISH` (0)

## How it was iterated

The sheets went through 14 rounds (2026-11-26). Each round followed the same loop:
1. All 18 were built in three parallel processes.
2. One reviewer per character (a Sonnet subagent at medium effort) read:
   - its 3x sheet
   - its layer view
   - its portrait
   - a zoom of the Fire Emblem reference sprites
3. Each reviewer replied with scores, up to 6 concrete fixes and what to keep, and was told the previous round's notes so it could say what landed.
4. The fixes went into the next round.

The script and briefs are in the session scratchpad (`gen/review_prompt.py`). The scores per round are in `REVIEW.md`.

## Design decisions that hold

- **Size:** one head radius (6.0–6.2), 3.0–3.6 heads tall; rest heights 36–45 px; crouched or teen bodies (Tobias, Pip, Maren) about 82–86% of the median.
- **Motion styles:** every pair at least 3.0 apart on the motion signature (attack lead path, weapon path, body travel, timing).
  - **Knights:** Brisa thrust, Darius overhead chop and shield bash (blocks instead of dodging), Leif rising slash, Corin raise and spin cut, Ilsa lunge flurry, Kaida twirl and kick, Ragnar leap slam, Halden halberd sweep, Idris staff combo, Varek sword and spell.
  - **Casters:** Soraya hover bolt, Tamsin staff drive and pillar of light, Wilhelmina shuffle, staff tap and thorns.
  - **Rogues:** Tobias dash stab, Nerys crouch and knife throw.
  - **Archers:** Pip planted shot, Maren kneeling double shot, Ysolde sky shot from a backward hop.
- **Face signatures:** each character has one deliberate break from the generic face, checked by the gate.

## Mounts

No portrait shows a mount, so every sheet uses the 64 x 64 cell. A mounted unit would need a 96 x 96 window (64 px plus 50% each way) and a horse puppet. The renderer, masks and gates assume 64 px today, so that is a separate piece of work.

## Open issues

See the end of `REVIEW.md` and `sheet_gate.txt`.
