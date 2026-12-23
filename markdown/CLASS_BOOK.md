# Class book

Generated from `python/campaign/class_book.py` (`python -m campaign.class_book` in `python/`). The game reads the same data from `godot/data/campaign.json`. Promotion: level 10 and a Master Seal, then level 20 and an Advanced Seal. A second promotion keeps the first promotion's skill. Recruits who join at level 10 or higher bring the seals for their level.

Growth is the chance of +1 at each level up. Base classes and enemies have no skills. The Python rules mirror the skills (`python/campaign/skill_rules.py`); the parity campaigns recorded with promotion (`godot_parity.py 7p ...`) check Godot against them blow by blow.

## Ailments

- **Poisoned** (3 phases): loses 3 HP at the start of each of its phases
- **Weakened** (2 phases): -3 defence and resistance
- **Hexed** (2 phases): -15 hit and avoid
- **Slowed** (2 phases): -2 move and -3 attack speed

## Cavalier

A noble swordsman, quick on foot.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Cavalier**<br>A noble swordsman, quick on foot. | 0 | swords | 6 | - | HP 85 Str 45 Mag 5 Skl 50 Spd 50 Lck 35 Def 35 Res 20 | - |
| &nbsp;&nbsp;**Chevalier**<br>A precision duelist who lives for the clean cut. | 1 | swords | 6 | HP +3, Str +3, Skl +3 | HP 85 Str 50 Mag 5 Skl 55 Spd 50 Lck 35 Def 35 Res 20 | **Duelist's Eye**: +10 hit and +10 crit with swords. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Blademaster**<br>The sword perfected: two cuts where others make one. | 2 | swords | 6 | HP +4, Str +6, Skl +6 | HP 85 Str 60 Mag 5 Skl 65 Spd 50 Lck 35 Def 35 Res 20 | **Twin Cut**: Its opening blow in a fight it starts is struck twice, with swords. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Hussar**<br>Light horse with three weapons, hard to pin down on open ground. | 2 | swords, lances, bows | 7, mounted | HP +4, Str +3, Skl +3, Spd +3, Def +3 | HP 90 Str 55 Mag 5 Skl 60 Spd 60 Lck 35 Def 35 Res 20 | **Light Horse**: +15 avoid on open ground. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Marshal**<br>A field commander whose orders steady every blade near. | 2 | swords | 6 | HP +4, Str +4, Mag +2, Skl +4, Res +2 | HP 85 Str 50 Mag 10 Skl 55 Spd 50 Lck 35 Def 35 Res 25 | **Command**: Allies within 2 tiles gain +10 hit and +1 damage. |
| &nbsp;&nbsp;**Lancer**<br>Trades the sword for the lance and the charge. | 1 | lances | 7, mounted | HP +3, Str +3, Def +3 | HP 85 Str 50 Mag 5 Skl 50 Spd 55 Lck 35 Def 40 Res 20 | **Charge**: +3 damage when it starts the fight. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Uhlan**<br>Master of the couched lance. | 2 | lances | 7, mounted | HP +4, Str +6, Def +6 | HP 85 Str 60 Mag 5 Skl 50 Spd 55 Lck 35 Def 50 Res 20 | **Skewer**: +15 crit and +10 hit with lances when it starts the fight. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Reiter**<br>Rides in, strikes from a distance, wheels away. | 2 | lances, swords, bows | 7, mounted | HP +4, Str +3, Skl +3, Spd +3, Def +3 | HP 90 Str 55 Mag 5 Skl 55 Spd 60 Lck 35 Def 40 Res 20 | **Caracole**: +15 hit and +2 damage when striking from 2 tiles away. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Outrider**<br>Scout and rallier; carries a staff for the wounded. | 2 | lances, staves | 7, mounted | HP +4, Str +4, Mag +2, Def +4, Res +2 | HP 85 Str 50 Mag 10 Skl 50 Spd 55 Lck 35 Def 40 Res 25 | **Rally Horn**: At the start of each phase, allies beside it recover 5 HP. |
| &nbsp;&nbsp;**Knight-Errant**<br>A wandering knight at home on any road. | 1 | swords, lances | 6 | HP +3, Str +3, Skl +3, Def +3 | HP 85 Str 50 Mag 5 Skl 55 Spd 50 Lck 35 Def 35 Res 20 | **Wayfarer**: Rough ground (forest, brush, hills, reeds, shingle, snow, rubble) costs 1 move. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Gallant**<br>Fights best unscratched: a blade of pure nerve. | 2 | swords | 6 | HP +4, Str +6, Skl +6 | HP 85 Str 60 Mag 5 Skl 65 Spd 50 Lck 35 Def 35 Res 20 | **Valor**: +3 damage and +10 hit while at full HP. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Chasseur**<br>A hunter on horseback who runs down the hurt. | 2 | swords, lances, bows | 7, mounted | HP +4, Str +3, Skl +3, Spd +3, Def +3 | HP 90 Str 55 Mag 5 Skl 60 Spd 60 Lck 35 Def 35 Res 20 | **Ride Down**: +2 damage and +10 crit against foes at half HP or less. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Castellan**<br>Keeper of a castle; the line holds where it stands. | 2 | swords, lances | 6 | HP +4, Str +4, Mag +2, Skl +4, Def +4, Res +2 | HP 85 Str 50 Mag 10 Skl 55 Spd 50 Lck 35 Def 35 Res 25 | **Bulwark**: Allies within 2 tiles take 2 less damage. |

## Templar

A knight of a holy order in heavy armour, lance in hand.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Templar**<br>A knight of a holy order in heavy armour, lance in hand. | 0 | lances | 5, armoured | - | HP 95 Str 50 Mag 0 Skl 40 Spd 30 Lck 30 Def 50 Res 20 | - |
| &nbsp;&nbsp;**Hospitaller**<br>A knight of the hospital: lance and prayer. | 1 | lances | 5, armoured | HP +3, Str +3, Def +3 | HP 95 Str 55 Mag 0 Skl 40 Spd 30 Lck 30 Def 55 Res 20 | **Warding Faith**: +4 resistance. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Grand Hospitaller**<br>Heals its own wounds between blows. | 2 | lances | 5, armoured | HP +4, Str +6, Def +6 | HP 95 Str 65 Mag 0 Skl 40 Spd 30 Lck 30 Def 65 Res 20 | **Sanctified**: Recovers 20% of its HP at the start of each of its phases. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Constable**<br>Keeper of the king's peace; its blows hobble. | 2 | lances, swords, axes | 5, armoured | HP +4, Str +3, Skl +3, Def +3 | HP 100 Str 60 Mag 0 Skl 45 Spd 35 Lck 30 Def 55 Res 20 | **Arrest**: Half of its hits slow the foe (-2 move, -3 attack speed). |
| &nbsp;&nbsp;&nbsp;&nbsp;**Paladin**<br>A mounted knight who heals as well as fights. | 2 | lances, staves | 7, mounted | HP +4, Str +4, Mag +2, Def +4, Res +2 | HP 95 Str 55 Mag 5 Skl 40 Spd 35 Lck 30 Def 55 Res 25 | **Lay on Hands**: Staff heals restore 5 more HP and end the patient's ailments. |
| &nbsp;&nbsp;**Black Rider**<br>An oath-broken rider who hits first and hard. | 1 | swords | 7, mounted | HP +3, Str +3, Skl +3 | HP 95 Str 55 Mag 0 Skl 45 Spd 35 Lck 30 Def 50 Res 20 | **Dread Charge**: +2 damage and +10 crit when it starts the fight. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Reiver**<br>A border raider who finishes the weak and takes the purse. | 2 | swords | 7, mounted | HP +4, Str +6, Skl +6 | HP 95 Str 65 Mag 0 Skl 55 Spd 35 Lck 30 Def 50 Res 20 | **Raid**: +4 damage against foes at half HP or less; each foe it defeats brings 100 gold. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Free Rider**<br>A rider for hire who has learned every weapon's answer. | 2 | swords, lances, axes | 7, mounted | HP +4, Str +3, Skl +3, Def +3 | HP 100 Str 60 Mag 0 Skl 50 Spd 40 Lck 30 Def 50 Res 20 | **Versatile**: The weapon triangle never counts against it. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Confessor**<br>Dark rites mend its wounds as it strikes. | 2 | swords, dark tomes | 7, mounted | HP +4, Str +4, Mag +2, Skl +4, Res +2 | HP 95 Str 55 Mag 5 Skl 45 Spd 35 Lck 30 Def 50 Res 25 | **Penance**: Skill % chance that a hit heals it by the damage dealt. |
| &nbsp;&nbsp;**Bastion**<br>A wall of steel that shelters those beside it. | 1 | lances, swords | 5, armoured | HP +3, Str +3, Skl +3, Def +3 | HP 95 Str 55 Mag 0 Skl 40 Spd 30 Lck 30 Def 55 Res 20 | **Shield Wall**: Allies beside it take 2 less damage. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Rampart**<br>Immovable: hardest to break when attacked. | 2 | lances | 4, armoured | HP +4, Str +6, Def +6 | HP 95 Str 65 Mag 0 Skl 40 Spd 30 Lck 30 Def 65 Res 20 | **Unbreakable**: When attacked: +4 defence and +2 damage. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Ironclad**<br>Clad head to foot; every blow is lessened. | 2 | lances, swords, axes | 4, armoured | HP +4, Str +3, Skl +3, Def +3 | HP 100 Str 60 Mag 0 Skl 45 Spd 35 Lck 30 Def 55 Res 20 | **Iron Skin**: Takes 2 less damage from every blow. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Seneschal**<br>Steward of a great house, guarding its people. | 2 | lances, swords | 5, armoured | HP +4, Str +4, Mag +2, Skl +4, Def +4, Res +2 | HP 95 Str 55 Mag 5 Skl 40 Spd 30 Lck 30 Def 55 Res 25 | **Stewardship**: Allies within 2 tiles gain +10 avoid and +5 crit avoid. |

## Yeoman

A commoner with a longbow.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Yeoman**<br>A commoner with a longbow. | 0 | bows | 5 | - | HP 75 Str 40 Mag 0 Skl 55 Spd 45 Lck 35 Def 25 Res 20 | - |
| &nbsp;&nbsp;**Marksman**<br>Draws a longer bow: reaches 3 tiles. | 1 | bows | 5 | HP +3, Skl +3, Spd +3 | HP 75 Str 40 Mag 0 Skl 60 Spd 50 Lck 35 Def 25 Res 20 | **Longshot**: Bows reach 3 tiles. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Sharpshooter**<br>Never misses what it aims at. | 2 | bows | 5 | HP +4, Skl +6, Spd +6 | HP 75 Str 40 Mag 0 Skl 70 Spd 60 Lck 35 Def 25 Res 20 | **Deadeye**: +15 hit, +2 damage and +15 crit with bows. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Carabinier**<br>Shoots point-blank as well as afar. | 2 | bows, daggers, swords | 5 | HP +4, Str +3, Skl +3, Spd +3 | HP 80 Str 45 Mag 0 Skl 65 Spd 55 Lck 35 Def 25 Res 20 | **Close Quarters**: Bows can strike a foe standing beside it. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Forester**<br>A keeper of woods who knows the healing herbs. | 2 | bows, staves | 5 | HP +4, Mag +2, Skl +4, Spd +4, Res +2 | HP 75 Str 40 Mag 5 Skl 60 Spd 50 Lck 35 Def 25 Res 25 | **Herb Lore**: Forests and brush cost 1 move; at the start of each phase allies beside it recover 5 HP. |
| &nbsp;&nbsp;**Poacher**<br>Leaves the bow for the knife and the thicket. | 1 | daggers | 6 | HP +3, Skl +3, Spd +3 | HP 75 Str 40 Mag 0 Skl 60 Spd 50 Lck 35 Def 25 Res 20 | **Stalker**: +15 avoid on ground that gives cover. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Brigand**<br>Strikes from cover with a cutthroat's blade. | 2 | daggers | 6 | HP +4, Skl +6, Spd +6 | HP 75 Str 40 Mag 0 Skl 70 Spd 60 Lck 35 Def 25 Res 20 | **Waylay**: +5 damage when it starts the fight from cover. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Highwayman**<br>A mounted robber of the king's highway. | 2 | daggers, bows, swords | 7, mounted | HP +4, Str +3, Skl +3, Spd +3 | HP 80 Str 45 Mag 0 Skl 65 Spd 60 Lck 35 Def 25 Res 20 | **Stand and Deliver**: Each foe it defeats brings 150 gold. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Fence**<br>Knows where goods go cheap, and how to sell. | 2 | daggers | 6 | HP +4, Mag +2, Skl +4, Spd +4, Res +2 | HP 75 Str 40 Mag 5 Skl 60 Spd 50 Lck 35 Def 25 Res 25 | **Black Market**: While it is in the army the shop sells for 25% less; each foe it defeats brings 50 gold. |
| &nbsp;&nbsp;**Dragoon**<br>Mounted archer who fights at two tiles. | 1 | bows, daggers | 7, mounted | HP +3, Skl +3, Spd +3 | HP 75 Str 40 Mag 0 Skl 60 Spd 55 Lck 35 Def 25 Res 20 | **Skirmisher**: +10 hit and +10 avoid when striking from 2 tiles away. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Courser**<br>The fastest bow on the field. | 2 | bows | 8, mounted | HP +4, Skl +6, Spd +6 | HP 75 Str 40 Mag 0 Skl 70 Spd 65 Lck 35 Def 25 Res 20 | **Swift Shot**: +4 attack speed and +2 damage with bows. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Voltigeur**<br>Vaults through enemy lines. | 2 | bows, daggers, swords | 7, mounted | HP +4, Str +3, Skl +3, Spd +3 | HP 80 Str 45 Mag 0 Skl 65 Spd 60 Lck 35 Def 25 Res 20 | **Vault**: Moves through enemy lines. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Falconer**<br>Its hawk marks foes for the whole line. | 2 | bows, daggers | 7, mounted | HP +4, Mag +2, Skl +4, Spd +4, Res +2 | HP 75 Str 40 Mag 5 Skl 60 Spd 55 Lck 35 Def 25 Res 25 | **Hawk's Eye**: Allies within 2 tiles gain +10 hit and +5 crit. |

## Thaumaturge

A wonder-worker of the anima schools: fire, wind, water and earth.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Thaumaturge**<br>A wonder-worker of the anima schools: fire, wind, water and earth. | 0 | anima tomes | 5 | - | HP 65 Str 5 Mag 55 Skl 40 Spd 40 Lck 30 Def 15 Res 45 | - |
| &nbsp;&nbsp;**Conjuror**<br>An elemental generalist: every tome hits harder. | 1 | anima tomes | 5 | HP +3, Mag +3, Skl +3 | HP 65 Str 5 Mag 60 Skl 45 Spd 40 Lck 30 Def 15 Res 45 | **Spellcraft**: +2 damage with tomes. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Elementalist**<br>All three schools, none mastered. | 2 | anima tomes, dark tomes, light tomes | 5 | HP +4, Mag +3, Skl +3 | HP 70 Str 5 Mag 65 Skl 50 Spd 45 Lck 30 Def 15 Res 45 | **Convergence**: +10 hit and +5 crit with any tome. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Alchemist**<br>Brews stronger draughts and mends with the staff. | 2 | anima tomes, staves | 5 | HP +4, Str +2, Mag +4, Skl +4, Def +2, Res +4 | HP 65 Str 10 Mag 60 Skl 45 Spd 40 Lck 30 Def 20 Res 45 | **Distillation**: Potions, vulneraries and elixirs it uses heal 10 more HP. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Pyromancer**<br>Fire alone, and fire made fierce. | 2 | anima tomes | 5 | HP +4, Mag +6, Skl +6 | HP 65 Str 5 Mag 70 Skl 55 Spd 40 Lck 30 Def 15 Res 45 | **Inferno**: +10 crit with fire tomes. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Aeromancer**<br>Wind alone: swift and sure. | 2 | anima tomes | 5 | HP +4, Mag +6, Skl +6 | HP 65 Str 5 Mag 70 Skl 55 Spd 40 Lck 30 Def 15 Res 45 | **Gale**: +15 hit with wind tomes. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Hydromancer**<br>Water alone: its tide flows back to heal it. | 2 | anima tomes | 5 | HP +4, Mag +6, Skl +6 | HP 65 Str 5 Mag 70 Skl 55 Spd 40 Lck 30 Def 15 Res 45 | **Undertow**: +1 damage with water tomes; Skill % chance that a hit heals it by the damage dealt. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Geomancer**<br>Earth alone: the heaviest blows of any tome. | 2 | anima tomes | 5 | HP +4, Mag +6, Skl +6 | HP 65 Str 5 Mag 70 Skl 55 Spd 40 Lck 30 Def 15 Res 45 | **Quake**: +4 damage with earth tomes. |
| &nbsp;&nbsp;**Warlock**<br>Forbidden magic that eats at armour and ward. | 1 | dark tomes | 5 | HP +3, Mag +3, Skl +3 | HP 65 Str 5 Mag 60 Skl 45 Spd 40 Lck 30 Def 15 Res 45 | **Wither**: Half of its hits with dark tomes weaken the foe (-3 defence and resistance). |
| &nbsp;&nbsp;&nbsp;&nbsp;**Necromancer**<br>Takes life back from the dead it makes. | 2 | dark tomes | 5 | HP +4, Mag +6, Skl +6 | HP 65 Str 5 Mag 70 Skl 55 Spd 40 Lck 30 Def 15 Res 45 | **Grave Pact**: +2 damage with dark tomes; recovers half its HP after defeating a foe. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Occultist**<br>Hidden lore that pierces any ward. | 2 | dark tomes, anima tomes, light tomes | 5 | HP +4, Mag +3, Skl +3 | HP 70 Str 5 Mag 65 Skl 50 Spd 45 Lck 30 Def 15 Res 45 | **Dark Insight**: Skill % chance that a hit ignores half the foe's resistance. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Alienist**<br>Unsettles minds: its foes falter and slow. | 2 | dark tomes | 5 | HP +4, Str +2, Mag +4, Skl +4, Def +2 | HP 65 Str 10 Mag 60 Skl 45 Spd 40 Lck 30 Def 20 Res 45 | **Unhinge**: Half of its hits slow the foe (-2 move, -3 attack speed). |
| &nbsp;&nbsp;**Arcanist**<br>A broad practitioner, warded against harm. | 1 | anima tomes, dark tomes | 5 | HP +3, Mag +3, Skl +3 | HP 65 Str 5 Mag 60 Skl 45 Spd 40 Lck 30 Def 15 Res 45 | **Arcane Ward**: +3 resistance and +10 crit avoid. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Magister**<br>Punishes whoever attacks it, spellcasters most. | 2 | anima tomes | 5 | HP +4, Mag +6, Skl +6 | HP 65 Str 5 Mag 70 Skl 55 Spd 40 Lck 30 Def 15 Res 45 | **Counterspell**: +2 damage when attacked; against magic, +15 hit and a further +2 damage. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Diabolist**<br>Power bought with its own blood. | 2 | anima tomes, dark tomes, light tomes | 5 | HP +4, Mag +3, Skl +3 | HP 70 Str 5 Mag 65 Skl 50 Spd 45 Lck 30 Def 15 Res 45 | **Infernal Pact**: +5 damage, but loses 3 HP after every fight it starts. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Hexer**<br>Curses that make foes miss and stumble. | 2 | anima tomes, dark tomes | 5 | HP +4, Str +2, Mag +4, Skl +4, Def +2 | HP 65 Str 10 Mag 60 Skl 45 Spd 40 Lck 30 Def 20 Res 45 | **Hex**: Half of its hits hex the foe (-15 hit and avoid). |

## Chaplain

A battlefield priest who heals with the staff.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Chaplain**<br>A battlefield priest who heals with the staff. | 0 | staves | 5 | - | HP 70 Str 10 Mag 45 Skl 35 Spd 40 Lck 50 Def 15 Res 50 | - |
| &nbsp;&nbsp;**Bishop**<br>Pure healing: every staff mends more. | 1 | staves | 5 | HP +3, Mag +3, Res +3 | HP 70 Str 10 Mag 50 Skl 35 Spd 40 Lck 50 Def 15 Res 55 | **Benediction**: Staff heals restore 5 more HP. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Archbishop**<br>Heals from 3 tiles and lifts every ailment. | 2 | staves | 5 | HP +4, Mag +6, Res +6 | HP 70 Str 10 Mag 60 Skl 35 Spd 40 Lck 50 Def 15 Res 65 | **Grace**: Staves reach 3 tiles; heals restore 5 more HP and end ailments. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Almoner**<br>Gives alms and gathers them: gold for every win. | 2 | staves, light tomes, hammers | 5 | HP +4, Str +3, Mag +3, Skl +3, Def +3, Res +3 | HP 75 Str 10 Mag 55 Skl 40 Spd 45 Lck 50 Def 15 Res 55 | **Alms**: Every chapter won while it is in the army brings 200 gold. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Curate**<br>A parish priest with a hammer and a steady guard. | 2 | staves, hammers | 5 | HP +4, Str +6, Mag +4, Def +6, Res +4 | HP 70 Str 15 Mag 50 Skl 35 Spd 40 Lck 50 Def 20 Res 55 | **Vigil**: +3 defence and +3 resistance. |
| &nbsp;&nbsp;**Illuminator**<br>Turns the light into a weapon. | 1 | light tomes | 5 | HP +3, Mag +3, Skl +3 | HP 70 Str 10 Mag 50 Skl 40 Spd 40 Lck 50 Def 15 Res 50 | **Radiance**: +10 hit and +1 damage with light tomes. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Prophet**<br>Light that judges: heavier, keener strikes. | 2 | light tomes | 5 | HP +4, Mag +6, Skl +6 | HP 70 Str 10 Mag 60 Skl 50 Spd 40 Lck 50 Def 15 Res 50 | **Judgement**: +1 damage and +10 crit with light tomes. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Seer**<br>Sees the blow coming and strikes first. | 2 | light tomes, staves, hammers | 5 | HP +4, Str +3, Mag +3, Skl +3, Def +3, Res +3 | HP 75 Str 10 Mag 55 Skl 45 Spd 45 Lck 50 Def 15 Res 50 | **Omen**: When attacked at half HP or less, strikes first. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Evangelist**<br>Its preaching lends strength to every arm near. | 2 | light tomes, staves | 5 | HP +4, Str +2, Mag +4, Skl +4, Def +2 | HP 70 Str 15 Mag 50 Skl 40 Spd 40 Lck 50 Def 20 Res 50 | **Zeal**: Allies within 2 tiles deal +2 damage. |
| &nbsp;&nbsp;**Oracle**<br>Reads what is coming and steps aside. | 1 | staves, light tomes | 5 | HP +3, Mag +3, Skl +3, Res +3 | HP 70 Str 10 Mag 50 Skl 35 Spd 40 Lck 50 Def 15 Res 55 | **Augury**: +10 avoid and +10 crit avoid. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Medium**<br>Mends and cleanses everyone beside it, every phase. | 2 | staves | 5 | HP +4, Mag +6, Res +6 | HP 70 Str 10 Mag 60 Skl 35 Spd 40 Lck 50 Def 15 Res 65 | **Channel**: At the start of each phase, allies beside it recover 5 HP and lose their ailments. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Mendicant**<br>A wandering friar whom luck follows. | 2 | staves, light tomes, hammers | 5 | HP +4, Str +3, Mag +3, Skl +3, Def +3, Res +3 | HP 75 Str 10 Mag 55 Skl 40 Spd 45 Lck 50 Def 15 Res 55 | **Beggar's Luck**: +10 luck in a fight (harder to hit and to crit). |
| &nbsp;&nbsp;&nbsp;&nbsp;**Sworn Brother**<br>Fights best shoulder to shoulder. | 2 | staves, light tomes, lances | 5 | HP +4, Str +6, Mag +4, Skl +4, Def +6, Res +4 | HP 70 Str 15 Mag 50 Skl 35 Spd 40 Lck 50 Def 20 Res 55 | **Brotherhood**: With an ally beside it: +2 damage and 2 less damage taken. |

## Footpad

A thief on foot, quick with a knife.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Footpad**<br>A thief on foot, quick with a knife. | 0 | daggers | 6 | - | HP 70 Str 35 Mag 0 Skl 55 Spd 60 Lck 50 Def 20 Res 25 | - |
| &nbsp;&nbsp;**Assassin**<br>Burst from the dark: one blow in ten is fatal. | 1 | daggers | 6 | HP +3, Skl +3, Spd +3 | HP 70 Str 35 Mag 0 Skl 60 Spd 65 Lck 50 Def 20 Res 25 | **Lethality**: 1 hit in 10 is fatal (not against commanders). |
| &nbsp;&nbsp;&nbsp;&nbsp;**Hashashin**<br>Strikes from cover before anyone can answer. | 2 | daggers | 6 | HP +4, Skl +6, Spd +6 | HP 70 Str 35 Mag 0 Skl 70 Spd 75 Lck 50 Def 20 Res 25 | **Ambush**: Foes cannot strike back when it attacks from cover; +15 crit when it starts the fight. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Shadow**<br>Slips through any line. | 2 | daggers, swords, bows | 6 | HP +4, Str +3, Skl +3, Spd +3 | HP 75 Str 40 Mag 0 Skl 65 Spd 70 Lck 50 Def 20 Res 25 | **Shadow Walk**: Moves through enemy lines. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Poisoner**<br>Every cut carries poison. | 2 | daggers | 6 | HP +4, Mag +2, Skl +4, Spd +4, Res +2 | HP 70 Str 35 Mag 5 Skl 60 Spd 65 Lck 50 Def 20 Res 30 | **Venom**: Every hit poisons (3 HP at the start of each of the foe's next 3 phases). |
| &nbsp;&nbsp;**Swashbuckler**<br>Trades the knife for the blade and the flourish. | 1 | swords | 6 | HP +3, Str +3, Skl +3 | HP 70 Str 40 Mag 0 Skl 60 Spd 60 Lck 50 Def 20 Res 25 | **Flourish**: +10 avoid and +5 crit. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Privateer**<br>A licensed raider who finishes the wounded. | 2 | swords | 6 | HP +4, Str +6, Skl +6 | HP 70 Str 50 Mag 0 Skl 70 Spd 60 Lck 50 Def 20 Res 25 | **Letter of Marque**: +3 damage against foes at half HP or less; each foe it defeats brings 100 gold. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Buccaneer**<br>Has fought with everything; fears no weapon. | 2 | swords, daggers, bows | 6 | HP +4, Str +3, Skl +3, Spd +3 | HP 75 Str 45 Mag 0 Skl 65 Spd 65 Lck 50 Def 20 Res 25 | **Versatile**: The weapon triangle never counts against it. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Corsair**<br>Its crew moves and strikes faster for its song. | 2 | swords | 6 | HP +4, Str +4, Mag +2, Skl +4, Res +2 | HP 70 Str 40 Mag 5 Skl 60 Spd 60 Lck 50 Def 20 Res 30 | **Sea Shanty**: Allies within 2 tiles gain +2 attack speed and +5 hit. |
| &nbsp;&nbsp;**Duelist**<br>A blade of choice that answers every attack. | 1 | daggers, swords | 6 | HP +3, Str +3, Skl +3, Spd +3 | HP 70 Str 35 Mag 0 Skl 60 Spd 65 Lck 50 Def 20 Res 25 | **Riposte**: When attacked: +3 damage and +10 hit. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Cutpurse**<br>Quick hands, quicker knife. | 2 | daggers | 7 | HP +4, Skl +6, Spd +6 | HP 70 Str 35 Mag 0 Skl 70 Spd 75 Lck 50 Def 20 Res 25 | **Pickpocket**: +3 attack speed; each foe it defeats brings 100 gold. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Vagabond**<br>At home in thickets and on hillsides. | 2 | daggers, swords, bows | 7 | HP +4, Str +3, Skl +3, Spd +3 | HP 75 Str 40 Mag 0 Skl 65 Spd 70 Lck 50 Def 20 Res 25 | **Drifter**: +10 hit and +10 avoid on ground that gives cover. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Confidence Man**<br>Never where the blow lands. | 2 | daggers, swords | 6 | HP +4, Str +4, Mag +2, Skl +4, Spd +4, Res +2 | HP 70 Str 35 Mag 5 Skl 60 Spd 65 Lck 50 Def 20 Res 30 | **Bluff**: +20 avoid when attacked. |

## Man-at-Arms

A professional soldier with an axe.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Man-at-Arms**<br>A professional soldier with an axe. | 0 | axes | 5 | - | HP 100 Str 60 Mag 0 Skl 35 Spd 30 Lck 25 Def 40 Res 10 | - |
| &nbsp;&nbsp;**Cataphract**<br>The heaviest armour: every blow lessened. | 1 | axes | 4, armoured | HP +3, Str +3, Def +3 | HP 100 Str 65 Mag 0 Skl 35 Spd 25 Lck 25 Def 55 Res 10 | **Plate**: Takes 2 less damage from every blow. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Juggernaut**<br>Wounded, it only hits harder. | 2 | axes | 4, armoured | HP +4, Str +6, Def +6 | HP 100 Str 75 Mag 0 Skl 35 Spd 25 Lck 25 Def 65 Res 10 | **Wrath**: +20 crit at half HP or less. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Housecarl**<br>Breaks armoured lines. | 2 | axes, swords, lances | 4, armoured | HP +4, Str +3, Skl +3, Def +3 | HP 100 Str 70 Mag 0 Skl 40 Spd 30 Lck 25 Def 55 Res 10 | **Line Breaker**: +4 damage against armoured foes. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Dreadnought**<br>Its warding hardens every ally near. | 2 | axes | 4, armoured | HP +4, Str +4, Mag +2, Def +4, Res +2 | HP 100 Str 65 Mag 5 Skl 35 Spd 25 Lck 25 Def 55 Res 15 | **Ironward**: Allies within 2 tiles gain +3 defence. |
| &nbsp;&nbsp;**Bannerman**<br>Carries the standard the line rallies to. | 1 | swords | 5 | HP +3, Str +3, Skl +3 | HP 100 Str 65 Mag 0 Skl 40 Spd 30 Lck 25 Def 40 Res 10 | **Standard**: Allies within 2 tiles gain +5 hit and +5 avoid. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Standard-Bearer**<br>Takes blows on the shield, half as hard. | 2 | swords | 5 | HP +4, Str +6, Skl +6 | HP 100 Str 75 Mag 0 Skl 50 Spd 30 Lck 25 Def 40 Res 10 | **Shield Cover**: Skill % chance to halve the damage of a blow it takes. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Retainer**<br>Sworn to a lord; fiercest at the lord's side. | 2 | swords, axes, hammers | 5 | HP +4, Str +3, Skl +3, Def +3 | HP 100 Str 70 Mag 0 Skl 45 Spd 35 Lck 25 Def 40 Res 10 | **Retainer's Oath**: Beside a lord: +3 damage and +3 defence. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Gatekeeper**<br>Holds the gate and keeps its people standing. | 2 | swords | 5 | HP +4, Str +4, Mag +2, Skl +4, Res +2 | HP 100 Str 65 Mag 5 Skl 40 Spd 30 Lck 25 Def 40 Res 15 | **Hold the Gate**: When attacked +3 defence; at the start of each phase allies beside it recover 5 HP. |
| &nbsp;&nbsp;**Vanguard**<br>First into every fight. | 1 | axes, swords | 5 | HP +3, Str +3, Skl +3, Def +3 | HP 100 Str 65 Mag 0 Skl 35 Spd 30 Lck 25 Def 45 Res 10 | **Spearhead**: +2 damage and +10 hit when it starts the fight. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Breacher**<br>Its axe goes through armour. | 2 | axes | 5 | HP +4, Str +6, Def +6 | HP 100 Str 75 Mag 0 Skl 35 Spd 30 Lck 25 Def 55 Res 10 | **Breach**: Skill % chance that a hit ignores half the foe's defence. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Marauder**<br>Takes what it kills, and its strength with it. | 2 | axes, swords, lances | 5 | HP +4, Str +3, Skl +3, Def +3 | HP 100 Str 70 Mag 0 Skl 40 Spd 35 Lck 25 Def 45 Res 10 | **Pillage**: Each foe it defeats brings 100 gold; recovers 20% HP after a kill. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Reaver**<br>Its war cry drives the whole line on. | 2 | axes, swords | 5 | HP +4, Str +4, Mag +2, Skl +4, Def +4, Res +2 | HP 100 Str 65 Mag 5 Skl 35 Spd 30 Lck 25 Def 45 Res 15 | **War Cry**: Allies within 2 tiles gain +2 damage and +5 crit. |

## Savant

A scholar who heals with the staff and studies magic.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Savant**<br>A scholar who heals with the staff and studies magic. | 0 | staves | 5 | - | HP 70 Str 15 Mag 45 Skl 45 Spd 30 Lck 40 Def 20 Res 45 | - |
| &nbsp;&nbsp;**Mystic**<br>Wards every ally near against magic. | 1 | staves | 5 | HP +3, Mag +3, Res +3 | HP 70 Str 15 Mag 50 Skl 45 Spd 30 Lck 40 Def 20 Res 50 | **Mystic Ward**: Allies within 2 tiles gain +3 resistance. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Enchanter**<br>Heals from farther and better. | 2 | staves | 5 | HP +4, Mag +6, Res +6 | HP 70 Str 15 Mag 60 Skl 45 Spd 30 Lck 40 Def 20 Res 60 | **Enchantment**: Staves reach 3 tiles; heals restore 3 more HP. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Diviner**<br>Foresees attacks and is not there. | 2 | staves, anima tomes, daggers | 5 | HP +4, Mag +3, Skl +3, Spd +3, Res +3 | HP 75 Str 15 Mag 55 Skl 50 Spd 35 Lck 40 Def 20 Res 50 | **Portent**: When attacked: +15 avoid and +15 crit avoid. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Loremaster**<br>Learns from every fight. | 2 | staves, anima tomes | 5 | HP +4, Str +2, Mag +4, Def +2, Res +4 | HP 70 Str 20 Mag 50 Skl 45 Spd 30 Lck 40 Def 25 Res 50 | **Scholar**: Gains half as much experience again. |
| &nbsp;&nbsp;**Archmage**<br>Raw magic, strongest unhurt. | 1 | anima tomes | 5 | HP +3, Mag +3, Skl +3 | HP 70 Str 15 Mag 50 Skl 50 Spd 30 Lck 40 Def 20 Res 45 | **Overflow**: +3 damage with tomes while at full HP. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Sorcerer**<br>Casts twice before a foe can answer. | 2 | anima tomes | 5 | HP +4, Mag +6, Skl +6 | HP 70 Str 15 Mag 60 Skl 60 Spd 30 Lck 40 Def 20 Res 45 | **Twin Cast**: Its opening spell in a fight it starts is cast twice. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Grand Magus**<br>Warded against spells, and answers near or far. | 2 | anima tomes, staves, daggers | 5 | HP +4, Mag +3, Skl +3, Spd +3, Res +3 | HP 75 Str 15 Mag 55 Skl 55 Spd 35 Lck 40 Def 20 Res 45 | **Spell Ward**: +4 resistance when attacked; strikes back at 1 or 2 tiles whatever it holds. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Illusionist**<br>Never quite where it seems. | 2 | anima tomes, staves | 5 | HP +4, Str +2, Mag +4, Skl +4, Def +2 | HP 70 Str 20 Mag 50 Skl 50 Spd 30 Lck 40 Def 25 Res 45 | **Mirage**: +20 avoid. |
| &nbsp;&nbsp;**Magus**<br>A versatile scholar-caster. | 1 | staves, anima tomes | 5 | HP +3, Mag +3, Skl +3, Res +3 | HP 70 Str 15 Mag 50 Skl 45 Spd 30 Lck 40 Def 20 Res 50 | **Ward Lore**: +3 resistance and +10 hit with tomes. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Runemaster**<br>Carved runes cut through any ward. | 2 | anima tomes | 5 | HP +4, Mag +6, Skl +6 | HP 70 Str 15 Mag 60 Skl 55 Spd 30 Lck 40 Def 20 Res 50 | **Rune Carving**: Skill % chance that a hit ignores half the foe's resistance. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Wraith**<br>Walks through the enemy like smoke. | 2 | staves, anima tomes, daggers | 5 | HP +4, Mag +3, Skl +3, Spd +3, Res +3 | HP 75 Str 15 Mag 55 Skl 50 Spd 35 Lck 40 Def 20 Res 50 | **Wraithwalk**: Moves through enemy lines; +10 avoid. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Shadowmage**<br>Binds foes in shadow, slowing them. | 2 | staves, anima tomes, daggers | 5 | HP +4, Str +2, Mag +4, Skl +4, Def +2, Res +4 | HP 70 Str 20 Mag 50 Skl 45 Spd 30 Lck 40 Def 25 Res 50 | **Shadowbind**: Half of its hits slow the foe (-2 move, -3 attack speed). |

## Artificer

A smith who fights with the warhammer: it breaks armour.

| Class | Tier | Weapons | Move | Promotion bonus | Growth | Skill |
|---|---|---|---|---|---|---|
| **Artificer**<br>A smith who fights with the warhammer: it breaks armour. | 0 | hammers | 5 | - | HP 85 Str 45 Mag 10 Skl 50 Spd 30 Lck 30 Def 40 Res 25 | - |
| &nbsp;&nbsp;**Warsmith**<br>A smith who forges and fights with the hammer. | 1 | hammers | 5 | HP +3, Str +3, Def +3 | HP 85 Str 50 Mag 10 Skl 50 Spd 30 Lck 30 Def 45 Res 25 | **Temper**: +2 damage with hammers. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Ironmonger**<br>Two blows of the hammer for every one. | 2 | hammers | 5 | HP +4, Str +6, Def +6 | HP 85 Str 60 Mag 10 Skl 50 Spd 30 Lck 30 Def 55 Res 25 | **Hammerfall**: Its opening blow in a fight it starts is struck twice, with hammers. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Journeyman**<br>Still learning, and fast. | 2 | hammers, swords, axes | 5 | HP +4, Str +3, Skl +3, Def +3 | HP 90 Str 55 Mag 10 Skl 55 Spd 35 Lck 30 Def 45 Res 25 | **Journeyman's Road**: Gains half as much experience again. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Warder**<br>Sets ward stones that shelter those beside it. | 2 | hammers | 5 | HP +4, Str +4, Mag +2, Def +4, Res +2 | HP 85 Str 50 Mag 15 Skl 50 Spd 30 Lck 30 Def 45 Res 30 | **Ward Stones**: Allies beside it take 3 less damage. |
| &nbsp;&nbsp;**Bladesmith**<br>Forges its own keen blades. | 1 | swords | 5 | HP +3, Str +3, Skl +3 | HP 85 Str 50 Mag 10 Skl 55 Spd 30 Lck 30 Def 40 Res 25 | **Honed Edge**: +10 crit and +1 damage with swords. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Swordsmith**<br>The finest sword it ever made. | 2 | swords | 5 | HP +4, Str +6, Skl +6 | HP 85 Str 60 Mag 10 Skl 65 Spd 30 Lck 30 Def 40 Res 25 | **Truesteel**: +3 damage and +10 hit with swords. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Guildmaster**<br>Its guild pays for every victory. | 2 | swords, hammers, axes | 5 | HP +4, Str +3, Skl +3, Def +3 | HP 90 Str 55 Mag 10 Skl 60 Spd 35 Lck 30 Def 40 Res 25 | **Guild Contracts**: Every chapter won while it is in the army brings 300 gold. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Whitesmith**<br>Sharpens every blade in the line. | 2 | swords | 5 | HP +4, Str +4, Mag +2, Skl +4, Res +2 | HP 85 Str 50 Mag 15 Skl 55 Spd 30 Lck 30 Def 40 Res 30 | **Whetstone**: Allies within 2 tiles gain +5 crit and +1 damage. |
| &nbsp;&nbsp;**Weaponsmith**<br>Knows both the hammer and the blade. | 1 | hammers, swords | 5 | HP +3, Str +3, Skl +3, Def +3 | HP 85 Str 50 Mag 10 Skl 50 Spd 30 Lck 30 Def 45 Res 25 | **Smith's Arm**: +2 damage and +5 hit with hammers and swords. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Forgemaster**<br>Its blows melt through plate. | 2 | hammers | 5 | HP +4, Str +6, Def +6 | HP 85 Str 60 Mag 10 Skl 50 Spd 30 Lck 30 Def 55 Res 25 | **Molten Strike**: Skill % chance that a hit ignores half the foe's defence. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Armorer**<br>Wears the armour it made. | 2 | hammers, swords, axes | 4, armoured | HP +4, Str +3, Skl +3, Def +3 | HP 90 Str 55 Mag 10 Skl 55 Spd 30 Lck 30 Def 55 Res 25 | **Fitted Plate**: +4 defence. |
| &nbsp;&nbsp;&nbsp;&nbsp;**Tinker**<br>A hammer on a chain: reaches 2 tiles. | 2 | hammers, swords | 5 | HP +4, Str +4, Mag +2, Skl +4, Def +4, Res +2 | HP 85 Str 50 Mag 15 Skl 50 Spd 30 Lck 30 Def 45 Res 30 | **Contraption**: Hammers reach 2 tiles. |
