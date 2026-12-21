# What to package for Fire & Wind

This list is written by the build. Don't edit it or the `game` folder by hand; the next build replaces both.

    godot --headless --path godot -s tools/build_exe.gd                  # folder, this list and the exe
    godot --headless --path godot -s tools/build_exe.gd -- --list-only   # folder and this list only

## Give to players

| File | Why |
|---|---|
| `dist/FireAndWind.exe` | the whole game in one file: Godot's release player plus the 239 files below |
| `dist/GODOT_LICENSE.txt` | Godot's licence asks for this notice to travel with the game |

Nothing else is needed: no Python, no Godot install, no other folders. Saves go to
`%APPDATA%\FireAndWind\` on the player's computer.

Since 2026-12-21 this is the one version of the game: the 28-chapter campaign with its story, camp, shop, saves,
sound and side-view battles. The Python code is where the data and art come from, not a second game.

## Needed to rebuild the game, but never shipped

| Path | What it does |
|---|---|
| `godot/` | the Godot project; `tests/` (with `tests/parity.json`) and `tools/` stay out of the package |
| `python/export_godot.py` | turns the campaign data, maps, sprites, side-view art, portraits and sounds into the Godot files |
| `python/godot_parity.py` | records whole campaigns in Python so `tests/parity_test.gd` can check Godot plays them the same |
| Godot export template `windows_release_x86_64.exe` | in `%APPDATA%\Godot\export_templates\4.7.2.stable\`; the build puts the game on its end |
| `python/ui_sfx.py` | makes the sounds |
| `python/graphics/new_character/paint_proto/rigby/*_rigby_sheet.png`, `final6` portraits | the side-view fighters and portraits |
| `python/campaign/` | chapters, maps (`campaign/maps/`), units, classes and the map painter |
| `python/*.py` rule files | `belief_drift`, `combat`, `elements`, `enemy_ai`, `houses`, `items`, `map_engine`, `status_effects`, `support_conversations`, `units`, `weapons` |
| `python/graphics/tilesets/master.png` and `.json` | the tiles every map is drawn from |
| `python/graphics/map_units/` | the original sprite sheets, before army colours |
| `python/graphics/map_sprite_compare/classes/*/palette.json` | the colours the army recolouring swaps |
| `python/graphics/master_palette.json`, `art_style.json` | shared colours and art settings |
| `python/asset_pipeline/map_sprites/` | `recolour.py`, `class_specs.py`, `common.py` |
| `python/asset_pipeline/tiles/nature.py` | tile settings the map painter uses |

## The game's files: 239 files, 16.88 MB

These are in `package/game/`, laid out as the game expects them.

### Program and data: 15 files, 0.36 MB

| File | Size | What it is |
|---|---|---|
| `project.godot` | 0.5 KB | Godot settings: window size, 30 frames a second, start scene, save folder |
| `main.tscn` | 0.1 KB | start scene |
| `main.gd` | 26.9 KB | the battle screen: input, drawing, fog, the computer's turns, the campaign's order of screens |
| `screens.gd` | 23.3 KB | title, saves, brief, camp, shop, results, crossroads, belief square, endings |
| `fight_view.gd` | 13.5 KB | the side-view battle scene |
| `sound.gd` | 0.8 KB | sound effects |
| `core/battle.gd` | 34.1 KB | a battle's rules: placing, moving, fighting, healing, talking, winning, the computer players |
| `core/state.gd` | 20.4 KB | the campaign: army, houses, factions, supports, beliefs, route, camp |
| `core/belief.gd` | 7.9 KB | the belief square and how beliefs move |
| `core/saves.gd` | 5.2 KB | saving and loading, Normal, Iron and Hardcore |
| `core/unit.gd` | 2.2 KB | one soldier |
| `core/db.gd` | 3.4 KB | reads the data and the art |
| `core/dice.gd` | 0.5 KB | the random numbers |
| `.godot/global_script_class_cache.cfg` | 0.0 KB | Godot looks for this list of named scripts at start (the game has none) |
| `data/campaign.json` | 0.23 MB | every rule, class, weapon, person, house, faction, chapter, map layout and story text |

### Maps: 58 files, 14.28 MB

| File | Size | What it is |
|---|---|---|
| `maps/a1_beacon.png` | 0.18 MB | map for chapter 7, The Beacon at Corvel Knap; chapter 7, The Beacon at Corvel Knap |
| `maps/a1_charcoal.png` | 0.14 MB | map for chapter 7, The Charcoal Burners' Clearing; chapter 7, The Charcoal Burners' Clearing |
| `maps/a1_ferry.png` | 0.19 MB | map for chapter 2, Hesk's Ferry |
| `maps/a1_granary.png` | 0.19 MB | map for chapter 8, The Burnt Granary at Thornwick; chapter 8, The Burnt Granary at Thornwick |
| `maps/a1_hillfarm.png` | 0.13 MB | map for chapter 4, Pellegrin's Hill Farm; chapter 4, Pellegrin's Hill Farm |
| `maps/a1_locks.png` | 0.16 MB | map for chapter 8, Brenne Locks; chapter 8, Brenne Locks |
| `maps/a1_meadows.png` | 0.20 MB | map for chapter 6, Aske Water-Meadows; chapter 6, Aske Water-Meadows; chapter 6, Aske Water-Meadows; chapter 6, Aske Water-Meadows |
| `maps/a1_mill.png` | 0.15 MB | map for chapter 1, Ashford Mill Race |
| `maps/a1_presshouse.png` | 0.11 MB | map for chapter 3, Thornmere Press-House; chapter 3, Thornmere Press-House |
| `maps/a1_shallows.png` | 0.18 MB | map for chapter 4, The Lisk Shallows; chapter 4, The Lisk Shallows |
| `maps/a1_tollhouse.png` | 0.12 MB | map for chapter 3, The Drover's Tollhouse; chapter 3, The Drover's Tollhouse |
| `maps/a1_trestle.png` | 0.20 MB | map for chapter 5, The Lower Trestle; chapter 5, The Lower Trestle; chapter 5, The Lower Trestle; chapter 5, The Lower Trestle |
| `maps/a2_borderhills.png` | 0.32 MB | map for chapter 19, The Unpaid's Hills; chapter 19, The Unpaid's Hills |
| `maps/a2_deerpark.png` | 0.20 MB | map for chapter 17, Lauzon's Deer Park; chapter 17, Lauzon's Deer Park |
| `maps/a2_fairground.png` | 0.27 MB | map for chapter 19, Drovers' Fair at Hatchmoor; chapter 19, Drovers' Fair at Hatchmoor |
| `maps/a2_greystone_gate.png` | 0.15 MB | map for chapter 13, Greystone: the Outer Ward; chapter 13, Greystone: the Outer Ward; chapter 13, Greystone: the Outer Ward; chapter 13, Greystone: the Outer Ward |
| `maps/a2_greystone_keep.png` | 0.14 MB | map for chapter 14, Greystone: the Hundred Doors; chapter 14, Greystone: the Hundred Doors; chapter 14, Greystone: the Hundred Doors; chapter 14, Greystone: the Hundred Doors |
| `maps/a2_harbour.png` | 0.18 MB | map for chapter 16, Brighthaven Inner Harbour; chapter 16, Brighthaven Inner Harbour |
| `maps/a2_limekilns.png` | 0.18 MB | map for chapter 12, Lime Kilns at Scour Head; chapter 12, Lime Kilns at Scour Head |
| `maps/a2_peat.png` | 0.14 MB | map for chapter 9, Low Sallow Cuttings; chapter 9, Low Sallow Cuttings |
| `maps/a2_quarry.png` | 0.13 MB | map for chapter 9, Hob's Cut; chapter 9, Hob's Cut |
| `maps/a2_reedbeds.png` | 0.33 MB | map for chapter 16, The Reedbeds at Coldharbour; chapter 16, The Reedbeds at Coldharbour |
| `maps/a2_shrine.png` | 0.16 MB | map for chapter 12, The Hanging Shrine; chapter 12, The Hanging Shrine |
| `maps/a2_snowpass.png` | 0.15 MB | map for chapter 10, The Saddle Below Ketter; chapter 10, The Saddle Below Ketter |
| `maps/a2_spine_road.png` | 0.18 MB | map for chapter 15, The High Road over the Spine Shoulder; chapter 15, The High Road over the Spine Shoulder; chapter 15, The High Road over the Spine Shoulder; chapter 15, The High Road over the Spine Shoulder |
| `maps/a2_stilts.png` | 0.21 MB | map for chapter 11, Stilt Houses of Merrin's Reach; chapter 11, Stilt Houses of Merrin's Reach |
| `maps/a2_stonecircle.png` | 0.35 MB | map for chapter 17, The Nine Women; chapter 17, The Nine Women |
| `maps/a2_terraces.png` | 0.28 MB | map for chapter 18, The Orchard Terraces at Quenby; chapter 18, The Orchard Terraces at Quenby |
| `maps/a2_tithebarn.png` | 0.20 MB | map for chapter 11, The Tithe Barn at Oddley; chapter 11, The Tithe Barn at Oddley |
| `maps/a2_weir.png` | 0.45 MB | map for chapter 18, Mortlake Weir; chapter 18, Mortlake Weir |
| `maps/a2_wreckers.png` | 0.17 MB | map for chapter 10, Gull Strand; chapter 10, Gull Strand |
| `maps/a3_almsquarter.png` | 0.25 MB | map for chapter 22, The Alms Quarter; chapter 22, The Alms Quarter |
| `maps/a3_armoury.png` | 0.25 MB | map for chapter 22, The Royal Armoury Yard; chapter 22, The Royal Armoury Yard |
| `maps/a3_burnt_village.png` | 0.26 MB | map for chapter 20, What Is Left of Rush Green; chapter 20, What Is Left of Rush Green |
| `maps/a3_cathedral.png` | 0.36 MB | map for chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral |
| `maps/a3_commons.png` | 0.31 MB | map for chapter 21, Thornwick Commons; chapter 21, Thornwick Commons |
| `maps/a3_commune.png` | 0.28 MB | map for chapter 27, The Free Commons of Silvermarch; chapter 27, The Free Commons of Silvermarch |
| `maps/a3_confluence.png` | 0.34 MB | map for chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet |
| `maps/a3_crown_road.png` | 0.41 MB | map for chapter 21, The Crown Road at Ivelbury; chapter 21, The Crown Road at Ivelbury |
| `maps/a3_f_council.png` | 0.57 MB | map for chapter 28, The Commons Council; chapter 28, The Commons Council |
| `maps/a3_f_register.png` | 0.14 MB | map for chapter 28, The Open Register; chapter 28, The Open Register |
| `maps/a3_f_spine_gate.png` | 0.43 MB | map for chapter 28, The Spine Gate; chapter 28, The Spine Gate |
| `maps/a3_f_throne.png` | 0.13 MB | map for chapter 28, The Silver Tower; chapter 28, The Silver Tower |
| `maps/a3_ford_amnesty.png` | 0.23 MB | map for chapter 20, Ashen Ford; chapter 20, Ashen Ford |
| `maps/a3_gallows_hill.png` | 0.24 MB | map for chapter 21, Gallows Hill; chapter 21, Gallows Hill |
| `maps/a3_hospice.png` | 0.14 MB | map for chapter 21, The Hospice of the Open Door; chapter 21, The Hospice of the Open Door |
| `maps/a3_landgrant.png` | 0.71 MB | map for chapter 26, The Partition of Corvel; chapter 26, The Partition of Corvel |
| `maps/a3_levy_camp.png` | 0.33 MB | map for chapter 20, The Levy Camp at Wend; chapter 20, The Levy Camp at Wend |
| `maps/a3_lockgates.png` | 0.33 MB | map for chapter 22, Silvermarch Sluices; chapter 22, Silvermarch Sluices |
| `maps/a3_purge.png` | 0.43 MB | map for chapter 27, The Old Regent's Purge; chapter 27, The Old Regent's Purge |
| `maps/a3_refuge.png` | 0.29 MB | map for chapter 20, The Refuge in Sallow Cuttings; chapter 20, The Refuge in Sallow Cuttings |
| `maps/a3_sanctuary.png` | 0.11 MB | map for chapter 26, Sanctuary at St Avel's; chapter 26, Sanctuary at St Avel's |
| `maps/a3_spine_burning.png` | 0.33 MB | map for chapter 27, Fires on the Spine; chapter 27, Fires on the Spine |
| `maps/a3_surrender_roll.png` | 0.14 MB | map for chapter 27, The Surrender Roll; chapter 27, The Surrender Roll |
| `maps/a3_tanneries.png` | 0.21 MB | map for chapter 22, The Tanneries Below the Wall; chapter 22, The Tanneries Below the Wall |
| `maps/a3_tower_stair.png` | 0.12 MB | map for chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair |
| `maps/a3_treaty_field.png` | 0.50 MB | map for chapter 26, The Treaty Field; chapter 26, The Treaty Field |
| `maps/a3_tribunal.png` | 0.33 MB | map for chapter 26, The Tribunal at Moot Hall; chapter 26, The Tribunal at Moot Hall |

### Map sprites: 98 files, 0.69 MB

| File | Size | What it is |
|---|---|---|
| `sprites/archer.json` | 2.1 KB | map sprites: archer |
| `sprites/archer_ally.png` | 9.2 KB | map sprites: archer ally |
| `sprites/archer_enemy.png` | 9.2 KB | map sprites: archer enemy |
| `sprites/archer_neutral.png` | 9.2 KB | map sprites: archer neutral |
| `sprites/artificer.json` | 2.1 KB | map sprites: artificer |
| `sprites/artificer_enemy.png` | 10.3 KB | map sprites: artificer enemy |
| `sprites/artificer_player.png` | 10.4 KB | map sprites: artificer player |
| `sprites/brigand.json` | 2.1 KB | map sprites: brigand |
| `sprites/brigand_ally.png` | 10.0 KB | map sprites: brigand ally |
| `sprites/brigand_enemy.png` | 10.0 KB | map sprites: brigand enemy |
| `sprites/brigand_neutral.png` | 9.9 KB | map sprites: brigand neutral |
| `sprites/cart.json` | 2.1 KB | map sprites: cart |
| `sprites/cart_npc.png` | 4.4 KB | map sprites: cart npc |
| `sprites/cart_player.png` | 4.5 KB | map sprites: cart player |
| `sprites/cavalier.json` | 2.1 KB | map sprites: cavalier |
| `sprites/cavalier_enemy.png` | 11.3 KB | map sprites: cavalier enemy |
| `sprites/cavalier_player.png` | 11.4 KB | map sprites: cavalier player |
| `sprites/chaplain.json` | 2.1 KB | map sprites: chaplain |
| `sprites/chaplain_enemy.png` | 8.7 KB | map sprites: chaplain enemy |
| `sprites/chaplain_player.png` | 8.8 KB | map sprites: chaplain player |
| `sprites/cleric.json` | 2.1 KB | map sprites: cleric |
| `sprites/cleric_ally.png` | 8.6 KB | map sprites: cleric ally |
| `sprites/cleric_enemy.png` | 8.6 KB | map sprites: cleric enemy |
| `sprites/cleric_neutral.png` | 8.6 KB | map sprites: cleric neutral |
| `sprites/clerk.json` | 2.1 KB | map sprites: clerk |
| `sprites/clerk_npc.png` | 7.4 KB | map sprites: clerk npc |
| `sprites/clerk_player.png` | 7.5 KB | map sprites: clerk player |
| `sprites/courier.json` | 2.1 KB | map sprites: courier |
| `sprites/courier_npc.png` | 7.7 KB | map sprites: courier npc |
| `sprites/courier_player.png` | 8.0 KB | map sprites: courier player |
| `sprites/deserter.json` | 2.1 KB | map sprites: deserter |
| `sprites/deserter_npc.png` | 9.6 KB | map sprites: deserter npc |
| `sprites/deserter_player.png` | 9.8 KB | map sprites: deserter player |
| `sprites/envoy.json` | 2.1 KB | map sprites: envoy |
| `sprites/envoy_npc.png` | 8.3 KB | map sprites: envoy npc |
| `sprites/envoy_player.png` | 9.0 KB | map sprites: envoy player |
| `sprites/fighter.json` | 2.1 KB | map sprites: fighter |
| `sprites/fighter_ally.png` | 9.5 KB | map sprites: fighter ally |
| `sprites/fighter_enemy.png` | 9.5 KB | map sprites: fighter enemy |
| `sprites/fighter_neutral.png` | 9.4 KB | map sprites: fighter neutral |
| `sprites/footpad.json` | 2.1 KB | map sprites: footpad |
| `sprites/footpad_enemy.png` | 9.4 KB | map sprites: footpad enemy |
| `sprites/footpad_player.png` | 9.5 KB | map sprites: footpad player |
| `sprites/knight.json` | 2.1 KB | map sprites: knight |
| `sprites/knight_ally.png` | 10.6 KB | map sprites: knight ally |
| `sprites/knight_enemy.png` | 10.5 KB | map sprites: knight enemy |
| `sprites/knight_neutral.png` | 10.4 KB | map sprites: knight neutral |
| `sprites/mage.json` | 2.1 KB | map sprites: mage |
| `sprites/mage_ally.png` | 8.3 KB | map sprites: mage ally |
| `sprites/mage_enemy.png` | 8.2 KB | map sprites: mage enemy |
| `sprites/mage_neutral.png` | 8.2 KB | map sprites: mage neutral |
| `sprites/man_at_arms.json` | 2.1 KB | map sprites: man at arms |
| `sprites/man_at_arms_enemy.png` | 11.6 KB | map sprites: man at arms enemy |
| `sprites/man_at_arms_player.png` | 11.6 KB | map sprites: man at arms player |
| `sprites/pilgrim.json` | 2.1 KB | map sprites: pilgrim |
| `sprites/pilgrim_npc.png` | 9.0 KB | map sprites: pilgrim npc |
| `sprites/pilgrim_player.png` | 9.6 KB | map sprites: pilgrim player |
| `sprites/rider.json` | 2.1 KB | map sprites: rider |
| `sprites/rider_ally.png` | 11.0 KB | map sprites: rider ally |
| `sprites/rider_enemy.png` | 10.9 KB | map sprites: rider enemy |
| `sprites/rider_neutral.png` | 10.9 KB | map sprites: rider neutral |
| `sprites/sapper.json` | 2.1 KB | map sprites: sapper |
| `sprites/sapper_ally.png` | 9.0 KB | map sprites: sapper ally |
| `sprites/sapper_enemy.png` | 9.0 KB | map sprites: sapper enemy |
| `sprites/sapper_neutral.png` | 9.1 KB | map sprites: sapper neutral |
| `sprites/savant.json` | 2.1 KB | map sprites: savant |
| `sprites/savant_enemy.png` | 10.2 KB | map sprites: savant enemy |
| `sprites/savant_player.png` | 10.2 KB | map sprites: savant player |
| `sprites/soldier.json` | 2.1 KB | map sprites: soldier |
| `sprites/soldier_ally.png` | 10.9 KB | map sprites: soldier ally |
| `sprites/soldier_enemy.png` | 11.0 KB | map sprites: soldier enemy |
| `sprites/soldier_neutral.png` | 10.9 KB | map sprites: soldier neutral |
| `sprites/templar.json` | 2.1 KB | map sprites: templar |
| `sprites/templar_enemy.png` | 9.9 KB | map sprites: templar enemy |
| `sprites/templar_player.png` | 9.8 KB | map sprites: templar player |
| `sprites/thaumaturge.json` | 2.1 KB | map sprites: thaumaturge |
| `sprites/thaumaturge_enemy.png` | 8.1 KB | map sprites: thaumaturge enemy |
| `sprites/thaumaturge_player.png` | 8.2 KB | map sprites: thaumaturge player |
| `sprites/thief.json` | 2.1 KB | map sprites: thief |
| `sprites/thief_ally.png` | 8.9 KB | map sprites: thief ally |
| `sprites/thief_enemy.png` | 8.8 KB | map sprites: thief enemy |
| `sprites/thief_neutral.png` | 8.9 KB | map sprites: thief neutral |
| `sprites/villager.json` | 2.1 KB | map sprites: villager |
| `sprites/villager_npc.png` | 7.6 KB | map sprites: villager npc |
| `sprites/villager_player.png` | 7.8 KB | map sprites: villager player |
| `sprites/warden.json` | 2.1 KB | map sprites: warden |
| `sprites/warden_ally.png` | 10.8 KB | map sprites: warden ally |
| `sprites/warden_enemy.png` | 10.8 KB | map sprites: warden enemy |
| `sprites/warden_neutral.png` | 10.7 KB | map sprites: warden neutral |
| `sprites/worker.json` | 2.1 KB | map sprites: worker |
| `sprites/worker_npc.png` | 9.0 KB | map sprites: worker npc |
| `sprites/worker_player.png` | 9.0 KB | map sprites: worker player |
| `sprites/wounded.json` | 2.1 KB | map sprites: wounded |
| `sprites/wounded_npc.png` | 7.9 KB | map sprites: wounded npc |
| `sprites/wounded_player.png` | 7.9 KB | map sprites: wounded player |
| `sprites/yeoman.json` | 2.1 KB | map sprites: yeoman |
| `sprites/yeoman_enemy.png` | 9.4 KB | map sprites: yeoman enemy |
| `sprites/yeoman_player.png` | 9.7 KB | map sprites: yeoman player |

### Side view and portraits: 54 files, 1.27 MB

| File | Size | What it is |
|---|---|---|
| `battle/brisa.json` | 8.3 KB | side-view fighter: brisa |
| `battle/brisa.png` | 80.8 KB | side-view fighter: brisa |
| `battle/corin.json` | 7.7 KB | side-view fighter: corin |
| `battle/corin.png` | 73.1 KB | side-view fighter: corin |
| `battle/darius.json` | 8.0 KB | side-view fighter: darius |
| `battle/darius.png` | 90.5 KB | side-view fighter: darius |
| `battle/halden.json` | 7.2 KB | side-view fighter: halden |
| `battle/halden.png` | 70.7 KB | side-view fighter: halden |
| `battle/idris.json` | 7.1 KB | side-view fighter: idris |
| `battle/idris.png` | 60.6 KB | side-view fighter: idris |
| `battle/ilsa.json` | 8.9 KB | side-view fighter: ilsa |
| `battle/ilsa.png` | 93.3 KB | side-view fighter: ilsa |
| `battle/kaida.json` | 7.8 KB | side-view fighter: kaida |
| `battle/kaida.png` | 67.0 KB | side-view fighter: kaida |
| `battle/leif.json` | 7.8 KB | side-view fighter: leif |
| `battle/leif.png` | 77.5 KB | side-view fighter: leif |
| `battle/maren.json` | 5.5 KB | side-view fighter: maren |
| `battle/maren.png` | 44.2 KB | side-view fighter: maren |
| `battle/nerys.json` | 9.0 KB | side-view fighter: nerys |
| `battle/nerys.png` | 91.6 KB | side-view fighter: nerys |
| `battle/pip.json` | 4.3 KB | side-view fighter: pip |
| `battle/pip.png` | 34.7 KB | side-view fighter: pip |
| `battle/ragnar.json` | 7.2 KB | side-view fighter: ragnar |
| `battle/ragnar.png` | 69.0 KB | side-view fighter: ragnar |
| `battle/soraya.json` | 4.8 KB | side-view fighter: soraya |
| `battle/soraya.png` | 36.9 KB | side-view fighter: soraya |
| `battle/tamsin.json` | 5.0 KB | side-view fighter: tamsin |
| `battle/tamsin.png` | 37.8 KB | side-view fighter: tamsin |
| `battle/tobias.json` | 9.0 KB | side-view fighter: tobias |
| `battle/tobias.png` | 80.3 KB | side-view fighter: tobias |
| `battle/varek.json` | 6.0 KB | side-view fighter: varek |
| `battle/varek.png` | 52.4 KB | side-view fighter: varek |
| `battle/wilhelmina.json` | 4.1 KB | side-view fighter: wilhelmina |
| `battle/wilhelmina.png` | 31.1 KB | side-view fighter: wilhelmina |
| `battle/ysolde.json` | 5.4 KB | side-view fighter: ysolde |
| `battle/ysolde.png` | 45.3 KB | side-view fighter: ysolde |
| `portraits/brisa.png` | 2.4 KB | portrait: brisa |
| `portraits/corin.png` | 2.5 KB | portrait: corin |
| `portraits/darius.png` | 2.5 KB | portrait: darius |
| `portraits/halden.png` | 1.9 KB | portrait: halden |
| `portraits/idris.png` | 1.8 KB | portrait: idris |
| `portraits/ilsa.png` | 2.4 KB | portrait: ilsa |
| `portraits/kaida.png` | 2.1 KB | portrait: kaida |
| `portraits/leif.png` | 2.3 KB | portrait: leif |
| `portraits/maren.png` | 2.0 KB | portrait: maren |
| `portraits/nerys.png` | 2.1 KB | portrait: nerys |
| `portraits/pip.png` | 2.3 KB | portrait: pip |
| `portraits/ragnar.png` | 2.5 KB | portrait: ragnar |
| `portraits/soraya.png` | 2.3 KB | portrait: soraya |
| `portraits/tamsin.png` | 2.1 KB | portrait: tamsin |
| `portraits/tobias.png` | 2.4 KB | portrait: tobias |
| `portraits/varek.png` | 2.7 KB | portrait: varek |
| `portraits/wilhelmina.png` | 2.4 KB | portrait: wilhelmina |
| `portraits/ysolde.png` | 2.1 KB | portrait: ysolde |

### Sounds: 14 files, 0.28 MB

| File | Size | What it is |
|---|---|---|
| `sounds/attack.wav` | 12.1 KB | sound: attack |
| `sounds/cancel.wav` | 12.1 KB | sound: cancel |
| `sounds/chapter_win.wav` | 77.6 KB | sound: chapter win |
| `sounds/confirm.wav` | 11.2 KB | sound: confirm |
| `sounds/crit.wav` | 19.0 KB | sound: crit |
| `sounds/cursor.wav` | 5.2 KB | sound: cursor |
| `sounds/defeat.wav` | 34.5 KB | sound: defeat |
| `sounds/end_turn.wav` | 15.5 KB | sound: end turn |
| `sounds/hit.wav` | 10.4 KB | sound: hit |
| `sounds/level_up.wav` | 44.8 KB | sound: level up |
| `sounds/menu_confirm.wav` | 13.8 KB | sound: menu confirm |
| `sounds/menu_move.wav` | 5.2 KB | sound: menu move |
| `sounds/miss.wav` | 15.5 KB | sound: miss |
| `sounds/select.wav` | 10.4 KB | sound: select |
