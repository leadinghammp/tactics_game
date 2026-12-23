# What to package for Fire & Wind

This list is written by the build. Don't edit it or the `game` folder by hand; the next build replaces both.

    godot --headless --path godot -s tools/build_exe.gd                  # folder, this list and the exe
    godot --headless --path godot -s tools/build_exe.gd -- --list-only   # folder and this list only

## Give to players

| File | Why |
|---|---|
| `dist/FireAndWind.exe` | the whole game in one file (about 14 MB): the game's own Godot player plus the 393 files below, compressed; on first start it unpacks to `%LOCALAPPDATA%\FireAndWind\engine\` |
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
| `engine/` | the game's own Godot player and the launcher that compresses it (`engine/README.md`); built copies go in `engine/bin/` |
| Godot export template `windows_release_x86_64.exe` | in `%APPDATA%\Godot\export_templates\4.7.2.stable\`; used only when `engine/bin/` is empty |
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

## The game's files: 393 files, 11.48 MB

These are in `package/game/`, laid out as the game expects them.

### Program and data: 16 files, 0.47 MB

| File | Size | What it is |
|---|---|---|
| `project.godot` | 0.5 KB | Godot settings: window size, 30 frames a second, start scene, save folder |
| `main.tscn` | 0.1 KB | start scene |
| `main.gd` | 32.0 KB | the battle screen: input, drawing, fog, the computer's turns, the campaign's order of screens |
| `screens.gd` | 32.1 KB | title, saves, brief, camp, shop, results, crossroads, belief square, endings |
| `fight_view.gd` | 17.5 KB | the side-view battle scene |
| `sound.gd` | 0.8 KB | sound effects |
| `rich_label.gd` | 2.6 KB | the battle panel's coloured text |
| `core/battle.gd` | 47.5 KB | a battle's rules: placing, moving, fighting, healing, talking, winning, the computer players |
| `core/state.gd` | 24.3 KB | the campaign: army, houses, factions, supports, beliefs, route, camp |
| `core/belief.gd` | 7.9 KB | the belief square and how beliefs move |
| `core/saves.gd` | 6.7 KB | saving and loading, Normal, Iron and Hardcore |
| `core/unit.gd` | 2.6 KB | one soldier |
| `core/db.gd` | 5.2 KB | reads the data and the art |
| `core/dice.gd` | 0.5 KB | the random numbers |
| `.godot/global_script_class_cache.cfg` | 0.0 KB | Godot looks for this list of named scripts at start (the game has none) |
| `data/campaign.json` | 0.30 MB | every rule, class, weapon, person, house, faction, chapter, map layout and story text |

### Maps: 58 files, 5.69 MB

| File | Size | What it is |
|---|---|---|
| `maps/a1_beacon.webp` | 84.0 KB | map for chapter 7, The Beacon at Corvel Knap; chapter 7, The Beacon at Corvel Knap |
| `maps/a1_charcoal.webp` | 56.1 KB | map for chapter 7, The Charcoal Burners' Clearing; chapter 7, The Charcoal Burners' Clearing |
| `maps/a1_ferry.webp` | 80.8 KB | map for chapter 2, Hesk's Ferry |
| `maps/a1_granary.webp` | 72.2 KB | map for chapter 8, The Burnt Granary at Thornwick; chapter 8, The Burnt Granary at Thornwick |
| `maps/a1_hillfarm.webp` | 60.5 KB | map for chapter 4, Pellegrin's Hill Farm; chapter 4, Pellegrin's Hill Farm |
| `maps/a1_locks.webp` | 72.5 KB | map for chapter 8, Brenne Locks; chapter 8, Brenne Locks |
| `maps/a1_meadows.webp` | 76.3 KB | map for chapter 6, Aske Water-Meadows; chapter 6, Aske Water-Meadows; chapter 6, Aske Water-Meadows; chapter 6, Aske Water-Meadows |
| `maps/a1_mill.webp` | 58.7 KB | map for chapter 1, Ashford Mill Race |
| `maps/a1_presshouse.webp` | 41.8 KB | map for chapter 3, Thornmere Press-House; chapter 3, Thornmere Press-House |
| `maps/a1_shallows.webp` | 71.1 KB | map for chapter 4, The Lisk Shallows; chapter 4, The Lisk Shallows |
| `maps/a1_tollhouse.webp` | 55.1 KB | map for chapter 3, The Drover's Tollhouse; chapter 3, The Drover's Tollhouse |
| `maps/a1_trestle.webp` | 85.2 KB | map for chapter 5, The Lower Trestle; chapter 5, The Lower Trestle; chapter 5, The Lower Trestle; chapter 5, The Lower Trestle |
| `maps/a2_borderhills.webp` | 0.14 MB | map for chapter 19, The Unpaid's Hills; chapter 19, The Unpaid's Hills |
| `maps/a2_deerpark.webp` | 80.1 KB | map for chapter 17, Lauzon's Deer Park; chapter 17, Lauzon's Deer Park |
| `maps/a2_fairground.webp` | 0.11 MB | map for chapter 19, Drovers' Fair at Hatchmoor; chapter 19, Drovers' Fair at Hatchmoor |
| `maps/a2_greystone_gate.webp` | 61.5 KB | map for chapter 13, Greystone: the Outer Ward; chapter 13, Greystone: the Outer Ward; chapter 13, Greystone: the Outer Ward; chapter 13, Greystone: the Outer Ward |
| `maps/a2_greystone_keep.webp` | 63.6 KB | map for chapter 14, Greystone: the Hundred Doors; chapter 14, Greystone: the Hundred Doors; chapter 14, Greystone: the Hundred Doors; chapter 14, Greystone: the Hundred Doors |
| `maps/a2_harbour.webp` | 81.9 KB | map for chapter 16, Brighthaven Inner Harbour; chapter 16, Brighthaven Inner Harbour |
| `maps/a2_limekilns.webp` | 81.4 KB | map for chapter 12, Lime Kilns at Scour Head; chapter 12, Lime Kilns at Scour Head |
| `maps/a2_peat.webp` | 55.4 KB | map for chapter 9, Low Sallow Cuttings; chapter 9, Low Sallow Cuttings |
| `maps/a2_quarry.webp` | 56.1 KB | map for chapter 9, Hob's Cut; chapter 9, Hob's Cut |
| `maps/a2_reedbeds.webp` | 0.11 MB | map for chapter 16, The Reedbeds at Coldharbour; chapter 16, The Reedbeds at Coldharbour |
| `maps/a2_shrine.webp` | 60.6 KB | map for chapter 12, The Hanging Shrine; chapter 12, The Hanging Shrine |
| `maps/a2_snowpass.webp` | 64.4 KB | map for chapter 10, The Saddle Below Ketter; chapter 10, The Saddle Below Ketter |
| `maps/a2_spine_road.webp` | 73.6 KB | map for chapter 15, The High Road over the Spine Shoulder; chapter 15, The High Road over the Spine Shoulder; chapter 15, The High Road over the Spine Shoulder; chapter 15, The High Road over the Spine Shoulder |
| `maps/a2_stilts.webp` | 69.1 KB | map for chapter 11, Stilt Houses of Merrin's Reach; chapter 11, Stilt Houses of Merrin's Reach |
| `maps/a2_stonecircle.webp` | 0.18 MB | map for chapter 17, The Nine Women; chapter 17, The Nine Women |
| `maps/a2_terraces.webp` | 0.12 MB | map for chapter 18, The Orchard Terraces at Quenby; chapter 18, The Orchard Terraces at Quenby |
| `maps/a2_tithebarn.webp` | 78.5 KB | map for chapter 11, The Tithe Barn at Oddley; chapter 11, The Tithe Barn at Oddley |
| `maps/a2_weir.webp` | 0.24 MB | map for chapter 18, Mortlake Weir; chapter 18, Mortlake Weir |
| `maps/a2_wreckers.webp` | 79.0 KB | map for chapter 10, Gull Strand; chapter 10, Gull Strand |
| `maps/a3_almsquarter.webp` | 75.5 KB | map for chapter 22, The Alms Quarter; chapter 22, The Alms Quarter |
| `maps/a3_armoury.webp` | 66.8 KB | map for chapter 22, The Royal Armoury Yard; chapter 22, The Royal Armoury Yard |
| `maps/a3_burnt_village.webp` | 0.10 MB | map for chapter 20, What Is Left of Rush Green; chapter 20, What Is Left of Rush Green |
| `maps/a3_cathedral.webp` | 97.3 KB | map for chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral; chapter 24, The Grand Cathedral |
| `maps/a3_commons.webp` | 0.11 MB | map for chapter 21, Thornwick Commons; chapter 21, Thornwick Commons |
| `maps/a3_commune.webp` | 75.5 KB | map for chapter 27, The Free Commons of Silvermarch; chapter 27, The Free Commons of Silvermarch |
| `maps/a3_confluence.webp` | 0.14 MB | map for chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet; chapter 23, Where the Three Rivers Meet |
| `maps/a3_crown_road.webp` | 0.20 MB | map for chapter 21, The Crown Road at Ivelbury; chapter 21, The Crown Road at Ivelbury |
| `maps/a3_f_council.webp` | 0.25 MB | map for chapter 28, The Commons Council; chapter 28, The Commons Council |
| `maps/a3_f_register.webp` | 50.6 KB | map for chapter 28, The Open Register; chapter 28, The Open Register |
| `maps/a3_f_spine_gate.webp` | 0.18 MB | map for chapter 28, The Spine Gate; chapter 28, The Spine Gate |
| `maps/a3_f_throne.webp` | 50.7 KB | map for chapter 28, The Silver Tower; chapter 28, The Silver Tower |
| `maps/a3_ford_amnesty.webp` | 96.6 KB | map for chapter 20, Ashen Ford; chapter 20, Ashen Ford |
| `maps/a3_gallows_hill.webp` | 0.10 MB | map for chapter 21, Gallows Hill; chapter 21, Gallows Hill |
| `maps/a3_hospice.webp` | 57.5 KB | map for chapter 21, The Hospice of the Open Door; chapter 21, The Hospice of the Open Door |
| `maps/a3_landgrant.webp` | 0.38 MB | map for chapter 26, The Partition of Corvel; chapter 26, The Partition of Corvel |
| `maps/a3_levy_camp.webp` | 0.13 MB | map for chapter 20, The Levy Camp at Wend; chapter 20, The Levy Camp at Wend |
| `maps/a3_lockgates.webp` | 0.13 MB | map for chapter 22, Silvermarch Sluices; chapter 22, Silvermarch Sluices |
| `maps/a3_purge.webp` | 0.12 MB | map for chapter 27, The Old Regent's Purge; chapter 27, The Old Regent's Purge |
| `maps/a3_refuge.webp` | 101.2 KB | map for chapter 20, The Refuge in Sallow Cuttings; chapter 20, The Refuge in Sallow Cuttings |
| `maps/a3_sanctuary.webp` | 44.4 KB | map for chapter 26, Sanctuary at St Avel's; chapter 26, Sanctuary at St Avel's |
| `maps/a3_spine_burning.webp` | 0.14 MB | map for chapter 27, Fires on the Spine; chapter 27, Fires on the Spine |
| `maps/a3_surrender_roll.webp` | 47.4 KB | map for chapter 27, The Surrender Roll; chapter 27, The Surrender Roll |
| `maps/a3_tanneries.webp` | 73.0 KB | map for chapter 22, The Tanneries Below the Wall; chapter 22, The Tanneries Below the Wall |
| `maps/a3_tower_stair.webp` | 39.2 KB | map for chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair; chapter 25, The Silver Tower Stair |
| `maps/a3_treaty_field.webp` | 0.20 MB | map for chapter 26, The Treaty Field; chapter 26, The Treaty Field |
| `maps/a3_tribunal.webp` | 66.5 KB | map for chapter 26, The Tribunal at Moot Hall; chapter 26, The Tribunal at Moot Hall |

### Map sprites: 103 files, 0.31 MB

| File | Size | What it is |
|---|---|---|
| `sprites/archer.json` | 2.1 KB | map sprites: archer |
| `sprites/archer_ally.webp` | 3.5 KB | map sprites: archer ally |
| `sprites/archer_enemy.webp` | 3.5 KB | map sprites: archer enemy |
| `sprites/archer_neutral.webp` | 3.5 KB | map sprites: archer neutral |
| `sprites/artificer.json` | 2.1 KB | map sprites: artificer |
| `sprites/artificer_enemy.webp` | 3.8 KB | map sprites: artificer enemy |
| `sprites/artificer_player.webp` | 3.8 KB | map sprites: artificer player |
| `sprites/brigand.json` | 2.1 KB | map sprites: brigand |
| `sprites/brigand_ally.webp` | 3.7 KB | map sprites: brigand ally |
| `sprites/brigand_enemy.webp` | 3.7 KB | map sprites: brigand enemy |
| `sprites/brigand_neutral.webp` | 3.7 KB | map sprites: brigand neutral |
| `sprites/cart.json` | 2.1 KB | map sprites: cart |
| `sprites/cart_npc.webp` | 1.3 KB | map sprites: cart npc |
| `sprites/cart_player.webp` | 1.4 KB | map sprites: cart player |
| `sprites/cavalier.json` | 2.1 KB | map sprites: cavalier |
| `sprites/cavalier_enemy.webp` | 4.2 KB | map sprites: cavalier enemy |
| `sprites/cavalier_player.webp` | 4.2 KB | map sprites: cavalier player |
| `sprites/chaplain.json` | 2.1 KB | map sprites: chaplain |
| `sprites/chaplain_enemy.webp` | 3.2 KB | map sprites: chaplain enemy |
| `sprites/chaplain_player.webp` | 3.2 KB | map sprites: chaplain player |
| `sprites/cleric.json` | 2.1 KB | map sprites: cleric |
| `sprites/cleric_ally.webp` | 3.2 KB | map sprites: cleric ally |
| `sprites/cleric_enemy.webp` | 3.2 KB | map sprites: cleric enemy |
| `sprites/cleric_neutral.webp` | 3.1 KB | map sprites: cleric neutral |
| `sprites/cleric_player.webp` | 3.2 KB | map sprites: cleric player |
| `sprites/clerk.json` | 2.1 KB | map sprites: clerk |
| `sprites/clerk_npc.webp` | 2.7 KB | map sprites: clerk npc |
| `sprites/clerk_player.webp` | 2.7 KB | map sprites: clerk player |
| `sprites/courier.json` | 2.1 KB | map sprites: courier |
| `sprites/courier_npc.webp` | 2.9 KB | map sprites: courier npc |
| `sprites/courier_player.webp` | 2.9 KB | map sprites: courier player |
| `sprites/deserter.json` | 2.1 KB | map sprites: deserter |
| `sprites/deserter_npc.webp` | 3.5 KB | map sprites: deserter npc |
| `sprites/deserter_player.webp` | 3.5 KB | map sprites: deserter player |
| `sprites/envoy.json` | 2.1 KB | map sprites: envoy |
| `sprites/envoy_npc.webp` | 3.2 KB | map sprites: envoy npc |
| `sprites/envoy_player.webp` | 3.2 KB | map sprites: envoy player |
| `sprites/fighter.json` | 2.1 KB | map sprites: fighter |
| `sprites/fighter_ally.webp` | 3.6 KB | map sprites: fighter ally |
| `sprites/fighter_enemy.webp` | 3.6 KB | map sprites: fighter enemy |
| `sprites/fighter_neutral.webp` | 3.6 KB | map sprites: fighter neutral |
| `sprites/footpad.json` | 2.1 KB | map sprites: footpad |
| `sprites/footpad_enemy.webp` | 3.6 KB | map sprites: footpad enemy |
| `sprites/footpad_player.webp` | 3.6 KB | map sprites: footpad player |
| `sprites/knight.json` | 2.1 KB | map sprites: knight |
| `sprites/knight_ally.webp` | 3.8 KB | map sprites: knight ally |
| `sprites/knight_enemy.webp` | 3.8 KB | map sprites: knight enemy |
| `sprites/knight_neutral.webp` | 3.8 KB | map sprites: knight neutral |
| `sprites/knight_player.webp` | 3.8 KB | map sprites: knight player |
| `sprites/mage.json` | 2.1 KB | map sprites: mage |
| `sprites/mage_ally.webp` | 3.1 KB | map sprites: mage ally |
| `sprites/mage_enemy.webp` | 3.1 KB | map sprites: mage enemy |
| `sprites/mage_neutral.webp` | 3.1 KB | map sprites: mage neutral |
| `sprites/mage_player.webp` | 3.1 KB | map sprites: mage player |
| `sprites/man_at_arms.json` | 2.1 KB | map sprites: man at arms |
| `sprites/man_at_arms_enemy.webp` | 4.2 KB | map sprites: man at arms enemy |
| `sprites/man_at_arms_player.webp` | 4.2 KB | map sprites: man at arms player |
| `sprites/pilgrim.json` | 2.1 KB | map sprites: pilgrim |
| `sprites/pilgrim_npc.webp` | 3.4 KB | map sprites: pilgrim npc |
| `sprites/pilgrim_player.webp` | 3.5 KB | map sprites: pilgrim player |
| `sprites/rider.json` | 2.1 KB | map sprites: rider |
| `sprites/rider_ally.webp` | 3.7 KB | map sprites: rider ally |
| `sprites/rider_enemy.webp` | 3.7 KB | map sprites: rider enemy |
| `sprites/rider_neutral.webp` | 3.7 KB | map sprites: rider neutral |
| `sprites/rider_player.webp` | 3.7 KB | map sprites: rider player |
| `sprites/sapper.json` | 2.1 KB | map sprites: sapper |
| `sprites/sapper_ally.webp` | 3.6 KB | map sprites: sapper ally |
| `sprites/sapper_enemy.webp` | 3.6 KB | map sprites: sapper enemy |
| `sprites/sapper_neutral.webp` | 3.6 KB | map sprites: sapper neutral |
| `sprites/savant.json` | 2.1 KB | map sprites: savant |
| `sprites/savant_enemy.webp` | 3.8 KB | map sprites: savant enemy |
| `sprites/savant_player.webp` | 3.8 KB | map sprites: savant player |
| `sprites/soldier.json` | 2.1 KB | map sprites: soldier |
| `sprites/soldier_ally.webp` | 4.0 KB | map sprites: soldier ally |
| `sprites/soldier_enemy.webp` | 4.0 KB | map sprites: soldier enemy |
| `sprites/soldier_neutral.webp` | 4.0 KB | map sprites: soldier neutral |
| `sprites/templar.json` | 2.1 KB | map sprites: templar |
| `sprites/templar_enemy.webp` | 3.6 KB | map sprites: templar enemy |
| `sprites/templar_player.webp` | 3.6 KB | map sprites: templar player |
| `sprites/thaumaturge.json` | 2.1 KB | map sprites: thaumaturge |
| `sprites/thaumaturge_enemy.webp` | 3.1 KB | map sprites: thaumaturge enemy |
| `sprites/thaumaturge_player.webp` | 3.1 KB | map sprites: thaumaturge player |
| `sprites/thief.json` | 2.1 KB | map sprites: thief |
| `sprites/thief_ally.webp` | 3.4 KB | map sprites: thief ally |
| `sprites/thief_enemy.webp` | 3.4 KB | map sprites: thief enemy |
| `sprites/thief_neutral.webp` | 3.4 KB | map sprites: thief neutral |
| `sprites/thief_player.webp` | 3.4 KB | map sprites: thief player |
| `sprites/villager.json` | 2.1 KB | map sprites: villager |
| `sprites/villager_npc.webp` | 3.0 KB | map sprites: villager npc |
| `sprites/villager_player.webp` | 3.0 KB | map sprites: villager player |
| `sprites/warden.json` | 2.1 KB | map sprites: warden |
| `sprites/warden_ally.webp` | 4.0 KB | map sprites: warden ally |
| `sprites/warden_enemy.webp` | 3.9 KB | map sprites: warden enemy |
| `sprites/warden_neutral.webp` | 3.9 KB | map sprites: warden neutral |
| `sprites/worker.json` | 2.1 KB | map sprites: worker |
| `sprites/worker_npc.webp` | 3.3 KB | map sprites: worker npc |
| `sprites/worker_player.webp` | 3.3 KB | map sprites: worker player |
| `sprites/wounded.json` | 2.1 KB | map sprites: wounded |
| `sprites/wounded_npc.webp` | 3.0 KB | map sprites: wounded npc |
| `sprites/wounded_player.webp` | 3.0 KB | map sprites: wounded player |
| `sprites/yeoman.json` | 2.1 KB | map sprites: yeoman |
| `sprites/yeoman_enemy.webp` | 3.6 KB | map sprites: yeoman enemy |
| `sprites/yeoman_player.webp` | 3.6 KB | map sprites: yeoman player |

### Side view and portraits: 202 files, 4.72 MB

| File | Size | What it is |
|---|---|---|
| `battle/alfric.json` | 8.4 KB | side-view fighter: alfric |
| `battle/alfric.webp` | 62.4 KB | side-view fighter: alfric |
| `battle/amadea.json` | 4.1 KB | side-view fighter: amadea |
| `battle/amadea.webp` | 28.6 KB | side-view fighter: amadea |
| `battle/anje.json` | 4.1 KB | side-view fighter: anje |
| `battle/anje.webp` | 25.5 KB | side-view fighter: anje |
| `battle/anthimos.json` | 4.1 KB | side-view fighter: anthimos |
| `battle/anthimos.webp` | 29.1 KB | side-view fighter: anthimos |
| `battle/aurel.json` | 7.2 KB | side-view fighter: aurel |
| `battle/aurel.webp` | 58.0 KB | side-view fighter: aurel |
| `battle/aurelie.json` | 4.9 KB | side-view fighter: aurelie |
| `battle/aurelie.webp` | 32.0 KB | side-view fighter: aurelie |
| `battle/bence.json` | 7.2 KB | side-view fighter: bence |
| `battle/bence.webp` | 54.5 KB | side-view fighter: bence |
| `battle/bertrande.json` | 4.1 KB | side-view fighter: bertrande |
| `battle/bertrande.webp` | 28.0 KB | side-view fighter: bertrande |
| `battle/bozhena.json` | 7.2 KB | side-view fighter: bozhena |
| `battle/bozhena.webp` | 52.8 KB | side-view fighter: bozhena |
| `battle/brisa.json` | 8.3 KB | side-view fighter: brisa |
| `battle/brisa.webp` | 67.7 KB | side-view fighter: brisa |
| `battle/chancellor.json` | 4.1 KB | side-view fighter: chancellor |
| `battle/chancellor.webp` | 28.0 KB | side-view fighter: chancellor |
| `battle/class_archer.json` | 5.7 KB | side-view fighter: class archer |
| `battle/class_archer.webp` | 37.0 KB | side-view fighter: class archer |
| `battle/class_artificer.json` | 7.2 KB | side-view fighter: class artificer |
| `battle/class_artificer.webp` | 54.2 KB | side-view fighter: class artificer |
| `battle/class_brigand.json` | 7.6 KB | side-view fighter: class brigand |
| `battle/class_brigand.webp` | 58.1 KB | side-view fighter: class brigand |
| `battle/class_cavalier.json` | 7.2 KB | side-view fighter: class cavalier |
| `battle/class_cavalier.webp` | 54.6 KB | side-view fighter: class cavalier |
| `battle/class_chaplain.json` | 4.8 KB | side-view fighter: class chaplain |
| `battle/class_chaplain.webp` | 31.1 KB | side-view fighter: class chaplain |
| `battle/class_cleric.json` | 4.3 KB | side-view fighter: class cleric |
| `battle/class_cleric.webp` | 24.0 KB | side-view fighter: class cleric |
| `battle/class_clerk.json` | 3.2 KB | side-view fighter: class clerk |
| `battle/class_clerk.webp` | 16.9 KB | side-view fighter: class clerk |
| `battle/class_courier.json` | 3.2 KB | side-view fighter: class courier |
| `battle/class_courier.webp` | 15.1 KB | side-view fighter: class courier |
| `battle/class_deserter.json` | 3.2 KB | side-view fighter: class deserter |
| `battle/class_deserter.webp` | 17.5 KB | side-view fighter: class deserter |
| `battle/class_envoy.json` | 3.5 KB | side-view fighter: class envoy |
| `battle/class_envoy.webp` | 19.4 KB | side-view fighter: class envoy |
| `battle/class_fighter.json` | 7.5 KB | side-view fighter: class fighter |
| `battle/class_fighter.webp` | 53.4 KB | side-view fighter: class fighter |
| `battle/class_footpad.json` | 9.0 KB | side-view fighter: class footpad |
| `battle/class_footpad.webp` | 68.0 KB | side-view fighter: class footpad |
| `battle/class_knight.json` | 8.7 KB | side-view fighter: class knight |
| `battle/class_knight.webp` | 79.2 KB | side-view fighter: class knight |
| `battle/class_mage.json` | 4.9 KB | side-view fighter: class mage |
| `battle/class_mage.webp` | 27.0 KB | side-view fighter: class mage |
| `battle/class_man_at_arms.json` | 7.2 KB | side-view fighter: class man at arms |
| `battle/class_man_at_arms.webp` | 57.2 KB | side-view fighter: class man at arms |
| `battle/class_pilgrim.json` | 3.2 KB | side-view fighter: class pilgrim |
| `battle/class_pilgrim.webp` | 16.9 KB | side-view fighter: class pilgrim |
| `battle/class_rider.json` | 7.6 KB | side-view fighter: class rider |
| `battle/class_rider.webp` | 55.5 KB | side-view fighter: class rider |
| `battle/class_sapper.json` | 8.2 KB | side-view fighter: class sapper |
| `battle/class_sapper.webp` | 64.5 KB | side-view fighter: class sapper |
| `battle/class_savant.json` | 4.9 KB | side-view fighter: class savant |
| `battle/class_savant.webp` | 33.6 KB | side-view fighter: class savant |
| `battle/class_soldier.json` | 8.7 KB | side-view fighter: class soldier |
| `battle/class_soldier.webp` | 67.9 KB | side-view fighter: class soldier |
| `battle/class_templar.json` | 8.3 KB | side-view fighter: class templar |
| `battle/class_templar.webp` | 70.3 KB | side-view fighter: class templar |
| `battle/class_thaumaturge.json` | 4.1 KB | side-view fighter: class thaumaturge |
| `battle/class_thaumaturge.webp` | 26.7 KB | side-view fighter: class thaumaturge |
| `battle/class_thief.json` | 8.5 KB | side-view fighter: class thief |
| `battle/class_thief.webp` | 57.7 KB | side-view fighter: class thief |
| `battle/class_villager.json` | 3.2 KB | side-view fighter: class villager |
| `battle/class_villager.webp` | 15.3 KB | side-view fighter: class villager |
| `battle/class_warden.json` | 7.5 KB | side-view fighter: class warden |
| `battle/class_warden.webp` | 58.1 KB | side-view fighter: class warden |
| `battle/class_worker.json` | 3.2 KB | side-view fighter: class worker |
| `battle/class_worker.webp` | 16.0 KB | side-view fighter: class worker |
| `battle/class_wounded.json` | 3.1 KB | side-view fighter: class wounded |
| `battle/class_wounded.webp` | 16.5 KB | side-view fighter: class wounded |
| `battle/class_yeoman.json` | 5.3 KB | side-view fighter: class yeoman |
| `battle/class_yeoman.webp` | 33.2 KB | side-view fighter: class yeoman |
| `battle/corin.json` | 7.7 KB | side-view fighter: corin |
| `battle/corin.webp` | 63.4 KB | side-view fighter: corin |
| `battle/darab.json` | 4.1 KB | side-view fighter: darab |
| `battle/darab.webp` | 30.6 KB | side-view fighter: darab |
| `battle/darius.json` | 8.0 KB | side-view fighter: darius |
| `battle/darius.webp` | 77.0 KB | side-view fighter: darius |
| `battle/dovid.json` | 4.1 KB | side-view fighter: dovid |
| `battle/dovid.webp` | 26.3 KB | side-view fighter: dovid |
| `battle/edith.json` | 8.3 KB | side-view fighter: edith |
| `battle/edith.webp` | 52.7 KB | side-view fighter: edith |
| `battle/emeric.json` | 7.9 KB | side-view fighter: emeric |
| `battle/emeric.webp` | 63.0 KB | side-view fighter: emeric |
| `battle/evdokia.json` | 4.1 KB | side-view fighter: evdokia |
| `battle/evdokia.webp` | 29.0 KB | side-view fighter: evdokia |
| `battle/folkert.json` | 8.3 KB | side-view fighter: folkert |
| `battle/folkert.webp` | 61.2 KB | side-view fighter: folkert |
| `battle/goda.json` | 7.9 KB | side-view fighter: goda |
| `battle/goda.webp` | 61.8 KB | side-view fighter: goda |
| `battle/gwenllian.json` | 4.1 KB | side-view fighter: gwenllian |
| `battle/gwenllian.webp` | 24.5 KB | side-view fighter: gwenllian |
| `battle/halden.json` | 7.2 KB | side-view fighter: halden |
| `battle/halden.webp` | 60.7 KB | side-view fighter: halden |
| `battle/hild.json` | 4.3 KB | side-view fighter: hild |
| `battle/hild.webp` | 27.8 KB | side-view fighter: hild |
| `battle/idris.json` | 7.1 KB | side-view fighter: idris |
| `battle/idris.webp` | 51.6 KB | side-view fighter: idris |
| `battle/ildi.json` | 7.9 KB | side-view fighter: ildi |
| `battle/ildi.webp` | 62.0 KB | side-view fighter: ildi |
| `battle/ilsa.json` | 8.9 KB | side-view fighter: ilsa |
| `battle/ilsa.webp` | 79.5 KB | side-view fighter: ilsa |
| `battle/ilse.json` | 7.2 KB | side-view fighter: ilse |
| `battle/ilse.webp` | 53.5 KB | side-view fighter: ilse |
| `battle/imke.json` | 7.7 KB | side-view fighter: imke |
| `battle/imke.webp` | 52.9 KB | side-view fighter: imke |
| `battle/imperium_general.json` | 8.0 KB | side-view fighter: imperium general |
| `battle/imperium_general.webp` | 66.4 KB | side-view fighter: imperium general |
| `battle/iolo.json` | 7.2 KB | side-view fighter: iolo |
| `battle/iolo.webp` | 55.4 KB | side-view fighter: iolo |
| `battle/joan.json` | 4.6 KB | side-view fighter: joan |
| `battle/joan.webp` | 33.1 KB | side-view fighter: joan |
| `battle/jory.json` | 4.1 KB | side-view fighter: jory |
| `battle/jory.webp` | 30.2 KB | side-view fighter: jory |
| `battle/kaida.json` | 7.8 KB | side-view fighter: kaida |
| `battle/kaida.webp` | 57.3 KB | side-view fighter: kaida |
| `battle/leif.json` | 7.8 KB | side-view fighter: leif |
| `battle/leif.webp` | 66.3 KB | side-view fighter: leif |
| `battle/lorinc.json` | 4.0 KB | side-view fighter: lorinc |
| `battle/lorinc.webp` | 27.0 KB | side-view fighter: lorinc |
| `battle/ludmila.json` | 9.0 KB | side-view fighter: ludmila |
| `battle/ludmila.webp` | 85.0 KB | side-view fighter: ludmila |
| `battle/maren.json` | 5.5 KB | side-view fighter: maren |
| `battle/maren.webp` | 35.7 KB | side-view fighter: maren |
| `battle/milica.json` | 5.2 KB | side-view fighter: milica |
| `battle/milica.webp` | 32.5 KB | side-view fighter: milica |
| `battle/nerys.json` | 9.0 KB | side-view fighter: nerys |
| `battle/nerys.webp` | 78.8 KB | side-view fighter: nerys |
| `battle/nikifor.json` | 8.3 KB | side-view fighter: nikifor |
| `battle/nikifor.webp` | 70.2 KB | side-view fighter: nikifor |
| `battle/odile.json` | 7.7 KB | side-view fighter: odile |
| `battle/odile.webp` | 54.6 KB | side-view fighter: odile |
| `battle/osric.json` | 4.1 KB | side-view fighter: osric |
| `battle/osric.webp` | 27.7 KB | side-view fighter: osric |
| `battle/pau.json` | 8.4 KB | side-view fighter: pau |
| `battle/pau.webp` | 63.1 KB | side-view fighter: pau |
| `battle/perpetua_voss.json` | 8.7 KB | side-view fighter: perpetua voss |
| `battle/perpetua_voss.webp` | 76.3 KB | side-view fighter: perpetua voss |
| `battle/peyrona.json` | 4.1 KB | side-view fighter: peyrona |
| `battle/peyrona.webp` | 27.3 KB | side-view fighter: peyrona |
| `battle/pip.json` | 4.3 KB | side-view fighter: pip |
| `battle/pip.webp` | 29.3 KB | side-view fighter: pip |
| `battle/radko.json` | 7.2 KB | side-view fighter: radko |
| `battle/radko.webp` | 52.9 KB | side-view fighter: radko |
| `battle/radmila.json` | 8.3 KB | side-view fighter: radmila |
| `battle/radmila.webp` | 76.0 KB | side-view fighter: radmila |
| `battle/ragnar.json` | 7.2 KB | side-view fighter: ragnar |
| `battle/ragnar.webp` | 59.0 KB | side-view fighter: ragnar |
| `battle/ramonet.json` | 4.3 KB | side-view fighter: ramonet |
| `battle/ramonet.webp` | 29.9 KB | side-view fighter: ramonet |
| `battle/regent.json` | 8.9 KB | side-view fighter: regent |
| `battle/regent.webp` | 89.2 KB | side-view fighter: regent |
| `battle/rosalia.json` | 8.3 KB | side-view fighter: rosalia |
| `battle/rosalia.webp` | 54.7 KB | side-view fighter: rosalia |
| `battle/soraya.json` | 4.8 KB | side-view fighter: soraya |
| `battle/soraya.webp` | 30.5 KB | side-view fighter: soraya |
| `battle/tamsin.json` | 5.0 KB | side-view fighter: tamsin |
| `battle/tamsin.webp` | 29.9 KB | side-view fighter: tamsin |
| `battle/tjalda.json` | 4.9 KB | side-view fighter: tjalda |
| `battle/tjalda.webp` | 33.1 KB | side-view fighter: tjalda |
| `battle/tobias.json` | 9.0 KB | side-view fighter: tobias |
| `battle/tobias.webp` | 67.8 KB | side-view fighter: tobias |
| `battle/varek.json` | 6.0 KB | side-view fighter: varek |
| `battle/varek.webp` | 45.5 KB | side-view fighter: varek |
| `battle/wenceslas.json` | 4.1 KB | side-view fighter: wenceslas |
| `battle/wenceslas.webp` | 27.9 KB | side-view fighter: wenceslas |
| `battle/wilhelmina.json` | 4.1 KB | side-view fighter: wilhelmina |
| `battle/wilhelmina.webp` | 26.0 KB | side-view fighter: wilhelmina |
| `battle/wynn.json` | 7.2 KB | side-view fighter: wynn |
| `battle/wynn.webp` | 51.1 KB | side-view fighter: wynn |
| `battle/ysmay.json` | 4.3 KB | side-view fighter: ysmay |
| `battle/ysmay.webp` | 27.1 KB | side-view fighter: ysmay |
| `battle/ysolde.json` | 5.4 KB | side-view fighter: ysolde |
| `battle/ysolde.webp` | 35.8 KB | side-view fighter: ysolde |
| `battle/zdeno.json` | 7.2 KB | side-view fighter: zdeno |
| `battle/zdeno.webp` | 55.4 KB | side-view fighter: zdeno |
| `battle/zoe.json` | 4.3 KB | side-view fighter: zoe |
| `battle/zoe.webp` | 27.1 KB | side-view fighter: zoe |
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
