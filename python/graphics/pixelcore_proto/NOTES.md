# pixelcore prototype - Ilsa (2026-12-08)
User choice: "Prototype one in pixelcore" before deciding whether to port the cast.
- ilsa/ = pixelcore character project (new-project --kind character, 640x120). main.js draws Ilsa with createBiped,
  driven frame by frame by OUR motion (ilsa_motion.json from asset_pipeline/pc_export.py: pelvis, hands, feet, weapon angle).
- Local engine patch: body.js hipV0 factor read from globalThis.PX_HIP (0.6) - pixelcore's biped hip sits at 39 % of H
  (chibi legs); ours at 52 %.
- compare_normal.png: top = current cast_v26 Ilsa, bottom = pixelcore, same 9 frames of the normal attack, travel removed.
- Run: CHROME=<chrome.exe> PX_GPU=swiftshader PX_PORT=8395 PX_ANY_ROOT=1 node <skill>/scripts/shot.mjs index.html --out shots/x.png --scale 3
Findings: the motion transfers cleanly (IK hands/feet, crouch, air). The figure is generic: block torso, no ponytail,
cape and trims would each need custom parts (wave cloth §20, chains §9); the sword is a thin line. Identity is far
weaker than the painted sheet. Shading is consistent (computed key light, darker far limbs).

## Round 2 (user: "pixelcore has better rotation of the body parts and simpler pixel art; the original has more detail - combine")
compare_normal.png / compare_normal.gif (asset_pipeline/pc_compare.py), rows: current | P3 painted simplified (3 tones a
material, specks folded) | P1 pixelcore body + Ilsa details, exact master ramps | P2 same, smooth ramps.
P1/P2 details: cape as a polygon sheet swept by speed, ponytail strand trailing, segmented arm (sleeve/bracer/glove),
pauldron, hem, hilt and cross-guard; feet clamped to the floor (no phasing), hips never below 55 % of standing.
Seen on stills: ponytail reads; cape still small; the blade lights dark under the sheet light; P3 differs only slightly.
