# Writing a campaign map

Work from `python/campaign/` (run commands from `tactics_game/python`):

    python -m campaign.validate --brief <id>        what the map must hold, and every variant that uses it
    python -m campaign.validate <id> --preview      check it; preview at graphics/map_previews/<id>.png

Format, terrain characters and mark characters: top of `campaign/mapfile.py` and `campaign/terrain.py`.
Reference map: `maps/a1_mill.map`.

## The bar
- **It is the place in the brief.** Put the named features where the brief puts them, at their real size (a ferry jetty
  is 1-2 tiles wide, a keep's hall is big). Ground the biome: fen maps are mostly reeds, bog, shallows and plank walks;
  heights maps have snow, crags and scree (rubble); city and keep maps are walls, floor, doors, pillars.
- **Two ways at least.** From the deploy area there are at least two different routes to the objective, one shorter and
  exposed, one longer with cover. Chokepoints (bridges, doors, gates, fords) are deliberate, not accidental.
- **Every variant plays.** One layout serves 2-8 variants with different objectives and sides (see `--brief`). Put X, Z,
  n, B, a where all of them make sense. Pinch maps: zones are rectangles; put each zone's slots inside it and keep the
  player's deploy area outside every zone.
- **Enemy slots by role:** ranged (r) and casters (c) behind cover or on high ground, guards (g) on chokepoints and
  doors, cavalry (k) only where there is open ground, healers (h) at the back. One B per map (boss / captain), near
  the objective. Reinforcement digits (1-3 groups, 2-4 tiles each) on map edges, at least 6 tiles from deploy.
- **Deploy:** 10-14 P tiles, clustered, on passable ground, at least 5 tiles from any enemy slot.
- **Vary the orientation.** Do not always deploy south or west. Let the brief decide.
- Defend / escort NPCs (the first n marks in reading order): no hostile enemy slot within 6 tiles, and a P tile
  within 6 (escort) or 8 (defend) tiles. The validator enforces this.
- No marks on impassable tiles. Zone rectangles are `x y w h` in tiles, x to the right, y down, from 0.
- Keep impassable ground (deep water, crag, cliff, wall, pillar, obstacle) between about 8% and 40%.

The validator must print `ok` with no errors. Fix warnings unless the brief explains them (e.g. an ambush map starts
close on purpose); say which warnings you left and why.
