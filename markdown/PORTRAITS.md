# Portraits: base and class variants

Made by `python/asset_pipeline/portrait_people.py` (base and refine for new people; `variant` repaints the clothes below
the chin and keeps the face). Shipped as `godot/portraits/<key>.png` and `<key>__<look>.png`, 144x120.

A **class variant** is made where a promotion moves the character to a different map-sprite look. The game shows
`<key>__<look>.png` whenever the class now held has that look (`screens.gd portrait_path`), else `<key>.png`.
`tests/test.gd` checks every file against this rule.

| Look | Clothes in the portrait |
|---|---|
| rider | mounted: riding cloak and coat |
| knight | heavy plate and gorget |
| thief | hooded leather jerkin |
| mage | dark rune robe |
| cleric | white and gold vestments |

## Who needs what
46 base portraits to make, 68 class variants.


| Character | Class | Base portrait | Variants (look: classes) |
|---|---|---|---|
| Leif (`leif`) | Cavalier | done | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Brisa (`brisa`) | Templar | done | **knight**: Rampart, Ironclad; **rider**: Paladin, Black Rider, Reiver, Free Rider, Confessor |
| Halden (`halden`) | Templar | done | **knight**: Rampart, Ironclad; **rider**: Paladin, Black Rider, Reiver, Free Rider, Confessor |
| Corin (`corin`) | Cavalier | done | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Pip (`pip`) | Yeoman | done | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Tamsin (`tamsin`) | Chaplain | done | **cleric**: Illuminator, Prophet, Seer, Evangelist |
| Tobias (`tobias`) | Footpad | done | none |
| Wilhelmina (`wilhelmina`) | Savant | done | **mage**: Archmage, Sorcerer, Grand Magus, Illusionist |
| Folkert Haye (`folkert`) | Footpad | to make | none |
| Imke Doornbos (`imke`) | Man-at-Arms | to make | **knight**: Cataphract, Juggernaut, Housecarl, Dreadnought |
| Anje Tjallings (`anje`) | Chaplain | to make | **cleric**: Illuminator, Prophet, Seer, Evangelist |
| Evdokia Lascar (`evdokia`) | Savant | to make | **mage**: Archmage, Sorcerer, Grand Magus, Illusionist |
| Ragnar (`ragnar`) | Man-at-Arms | done | **knight**: Cataphract, Juggernaut, Housecarl, Dreadnought |
| Ilse Morvane (`ilse`) | Artificer | to make | **knight**: Armorer |
| Dovid Kessel (`dovid`) | Savant | to make | **mage**: Archmage, Sorcerer, Grand Magus, Illusionist |
| Odile Brannock (`odile`) | Man-at-Arms | to make | **knight**: Cataphract, Juggernaut, Housecarl, Dreadnought |
| Ysmay Pellegrin (`ysmay`) | Yeoman | to make | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Aurel Voss (`aurel`) | Cavalier | to make | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Bence Farkas (`bence`) | Cavalier | to make | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Iolo Brychan (`iolo`) | Man-at-Arms | to make | **knight**: Cataphract, Juggernaut, Housecarl, Dreadnought |
| Maren (`maren`) | Yeoman | done | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Ramonet Ferrand (`ramonet`) | Yeoman | to make | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Soraya (`soraya`) | Thaumaturge | done | **mage**: Warlock, Necromancer, Occultist, Alienist, Diabolist, Hexer |
| Ilsa (`ilsa`) | Cavalier | done | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Radko Stanek (`radko`) | Artificer | to make | **knight**: Armorer |
| Goda Wenlock (`goda`) | Man-at-Arms | to make | **knight**: Cataphract, Juggernaut, Housecarl, Dreadnought |
| Idris (`idris`) | Savant | done | **mage**: Archmage, Sorcerer, Grand Magus, Illusionist |
| Varek (`varek`) | Thaumaturge | done | **mage**: Warlock, Necromancer, Occultist, Alienist, Diabolist, Hexer |
| Ysolde (`ysolde`) | Yeoman | done | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Milica Ostoja (`milica`) | Yeoman | to make | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Nerys (`nerys`) | Footpad | done | none |
| Pau Ferrer (`pau`) | Footpad | to make | none |
| Brother Osric (`osric`) | Chaplain | to make | **cleric**: Illuminator, Prophet, Seer, Evangelist |
| Wynn Merrin (`wynn`) | Artificer | to make | **knight**: Armorer |
| Gwenllian (`gwenllian`) | Thaumaturge | to make | **mage**: Warlock, Necromancer, Occultist, Alienist, Diabolist, Hexer |
| Zdeno Hrabal (`zdeno`) | Man-at-Arms | to make | **knight**: Cataphract, Juggernaut, Housecarl, Dreadnought |
| Jory Teague (`jory`) | Chaplain | to make | **cleric**: Illuminator, Prophet, Seer, Evangelist |
| Ludmila Orlak (`ludmila`) | Templar | to make | **knight**: Rampart, Ironclad; **rider**: Paladin, Black Rider, Reiver, Free Rider, Confessor |
| Darius (`darius`) | Cavalier | done | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Joan Mestre (`joan`) | Yeoman | to make | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Alfric Coldharbour (`alfric`) | Footpad | to make | none |
| Kaida (`kaida`) | Cavalier | done | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Emeric Lauzon (`emeric`) | Cavalier | to make | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Lorinc Gaal (`lorinc`) | Savant | to make | **mage**: Archmage, Sorcerer, Grand Magus, Illusionist |
| Nikifor Doukas (`nikifor`) | Templar | to make | **knight**: Rampart, Ironclad; **rider**: Paladin, Black Rider, Reiver, Free Rider, Confessor |
| Ildi Farkas (`ildi`) | Cavalier | to make | **rider**: Hussar, Lancer, Uhlan, Reiter, Outrider, Chasseur |
| Hild Ashby (`hild`) | Yeoman | to make | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Anthimos (`anthimos`) | Thaumaturge | to make | **mage**: Warlock, Necromancer, Occultist, Alienist, Diabolist, Hexer |
| Sister Peyrona (`peyrona`) | Chaplain | to make | **cleric**: Illuminator, Prophet, Seer, Evangelist |
| Bozhena Kral (`bozhena`) | Artificer | to make | **knight**: Armorer |
| Zoe Akritas (`zoe`) | Yeoman | to make | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Wenceslas Ibarra (`wenceslas`) | Savant | to make | **mage**: Archmage, Sorcerer, Grand Magus, Illusionist |
| Amadea Soto (`amadea`) | Thaumaturge | to make | **mage**: Warlock, Necromancer, Occultist, Alienist, Diabolist, Hexer |
| Aurelie of Arden (`aurelie`) | Thaumaturge | to make | **mage**: Warlock, Necromancer, Occultist, Alienist, Diabolist, Hexer |
| Tjalda Ashford (`tjalda`) | Yeoman | to make | **rider**: Highwayman, Dragoon, Courser, Voltigeur, Falconer; **thief**: Poacher, Brigand, Fence |
| Radmila Corve (`radmila`) | Templar | to make | **knight**: Rampart, Ironclad; **rider**: Paladin, Black Rider, Reiver, Free Rider, Confessor |
| Rosalia Meridan (`rosalia`) | Footpad | to make | none |
| Bertrande Quenby (`bertrande`) | Chaplain | to make | **cleric**: Illuminator, Prophet, Seer, Evangelist |
| Darab Ivel (`darab`) | Savant | to make | **mage**: Archmage, Sorcerer, Grand Magus, Illusionist |
| Edith Merrin (`edith`) | Footpad | to make | none |
| boss `chancellor` | enemy | to make | none (bosses do not promote) |
| boss `regent` | enemy | to make | none (bosses do not promote) |
| boss `imperium_general` | enemy | to make | none (bosses do not promote) |
| boss `perpetua_voss` | enemy | to make | none (bosses do not promote) |
