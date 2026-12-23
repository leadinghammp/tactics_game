> **Built (2026-12-21):** the campaign's classes are data in `python/campaign/class_book.py` (weapons, move,
> mount, armour, growth, skills for all 120) on top of the tree shape in `python/class_tree.py`, exported to the
> Godot game. The generated reference is `markdown/CLASS_BOOK.md`. Where this design file and the book differ
> (shields are a skill, not a weapon; Retainer carries sword, axe and hammer), the book is what the game plays.
> Promotion gates stay at level 10 and 20 with a Master or Advanced Seal; recruits who join at level 10 or 20 and
> above bring the seals for their level.

<!-- This file merges the following original documents, concatenated in full -->
<!-- so no content was lost. See MAINTENANCE_LOG.md for why. Originals are -->
<!-- preserved unmodified in archive/legacy_docs/. -->


---

## 📄 Originally: `CLASS_HIERARCHY_V3_CONSISTENT_PATTERNS.md`

# Class Hierarchy v3 — Consistent Promotion Patterns

Supersedes `CLASS_HIERARCHY_FULL_TREE.md`. Same 8 base classes, same intent (104 total classes), but now built on two explicit, repeated formulas instead of ad hoc choices per line.

---

## THE TWO PATTERNS

**Every base class's 3 first promotions (Tier 2) follow the same shape:**
- **A — Single, same weapon:** stays on the base class's original weapon, specializes
- **B — Single, swapped weapon:** drops the original weapon entirely for a different one
- **C — Both weapons:** keeps access to both A's and B's weapons at once

**Every Tier 2 class's 3 second promotions (Tier 3) follow the same shape:**
- **1 — Mastery:** doubles down on a single weapon, dropping any secondary, for the highest ceiling with that one weapon
- **2 — Jack of all trades:** ends up wielding **three** weapons total (adds 2 to a 1-weapon Tier 2, or 1 to a 2-weapon Tier 2) — broad, flexible, no single peak
- **3 — Support secondary:** keeps the Tier 2 loadout but adds a genuine secondary utility from the *other* category — physical classes gain a magic/healing secondary; magic/healing classes gain a strong physical-weapon secondary

For casters, "weapon" in the jack-of-all-trades sense means **magic school/tool** (e.g. Anima Tome, Dark Tome, Light Tome, Staff each count as one). Shields are treated as bundled with whatever blade they're paired with, not as a separate weapon slot.

---

## ⚔ CAVALIER — Sword (Elena, Victor)

**Cavalier** (Sword)
- **A. Chevalier** (Sword) — precision duelist
  - 1. **Blademaster** (Sword) — mastery
  - 2. **Hussar** (Sword+Lance+Bow) — jack of all trades
  - 3. **Marshal** (Sword + command/buff magic) — support secondary
- **B. Lancer** (Lance) — full swap, mounted charge specialist
  - 1. **Uhlan** (Lance) — mastery
  - 2. **Reiter** (Lance+Sword+Bow) — jack of all trades
  - 3. **Outrider** (Lance + minor support/rally magic) — support secondary
- **C. Knight-Errant** (Sword+Lance) — both, wandering generalist
  - 1. **Gallant** (Sword, drops Lance) — mastery
  - 2. **Chasseur** (Sword+Lance+Bow) — jack of all trades
  - 3. **Castellan** (Sword+Lance + defensive buff magic) — support secondary

---

## ✝ TEMPLAR — Lance (Marcus, Vera)

**Templar** (Lance)
- **A. Hospitaller** (Lance) — holy-amplified frontline
  - 1. **Grand Hospitaller** (Lance) — mastery
  - 2. **Constable** (Lance+Sword+Axe) — jack of all trades
  - 3. **Paladin** (Lance + strong holy healing) — support secondary
- **B. Black Rider** (Sword) — full swap, oath-broken cavalry
  - 1. **Reiver** (Sword) — mastery
  - 2. **Free Rider** (Sword+Lance+Axe) — jack of all trades
  - 3. **Confessor** (Sword + dark self-restoring magic) — support secondary
- **C. Bastion** (Lance+Sword) — both, defensive generalist
  - 1. **Rampart** (Lance, drops Sword) — mastery
  - 2. **Ironclad** (Lance+Sword+Axe) — jack of all trades
  - 3. **Seneschal** (Lance+Sword + command/buff magic) — support secondary

---

## 🏹 YEOMAN — Bow (Aria, Cole)

**Yeoman** (Bow)
- **A. Marksman** (Bow) — precision sniper
  - 1. **Sharpshooter** (Bow) — mastery
  - 2. **Carabinier** (Bow+Dagger+Sword) — jack of all trades
  - 3. **Forester** (Bow + minor restorative/support utility) — support secondary
- **B. Poacher** (Dagger) — full swap, silent close-range hunter
  - 1. **Brigand** (Dagger) — mastery
  - 2. **Highwayman** (Dagger+Bow+Sword) — jack of all trades
  - 3. **Fence** (Dagger + item/resource support utility) — support secondary
- **C. Dragoon** (Bow+Dagger) — both, mounted hybrid
  - 1. **Courser** (Bow, drops Dagger) — mastery
  - 2. **Voltigeur** (Bow+Dagger+Sword) — jack of all trades
  - 3. **Falconer** (Bow+Dagger + support utility, companion aid) — support secondary

---

## 🔮 THAUMATURGE — Anima Tome (Theron)

**Thaumaturge** (Anima Tome: Fire/Wind/Water — updated from the original Fire/Wind/Lightning naming; see `elements.py`)

> **IMPLEMENTED:** This entire 120-class tree (104 here + Artificer + 4 elemental specialists, per `FULL_TYPE_COVERAGE_AND_NEW_CHARACTERS.md`) is now real code — see `class_tree.py`. This markdown file remains the design rationale; `class_tree.py` is the source of truth for actual data.
- **A. Conjuror** (Anima Tome) — elemental generalist
  - 1. **Archon** (Anima Tome) — mastery
  - 2. **Elementalist** (Anima+Dark+Light Tome) — jack of all trades
  - 3. **Alchemist** (Anima Tome + Staff support) — support secondary
- **B. Warlock** (Dark Tome) — full swap, forbidden magic
  - 1. **Necromancer** (Dark Tome) — mastery
  - 2. **Occultist** (Dark+Anima+Light Tome) — jack of all trades
  - 3. **Alienist** (Dark Tome + status/mind-support utility) — support secondary
- **C. Arcanist** (Anima+Dark Tome) — both, broad practitioner
  - 1. **Magister** (Anima Tome, drops Dark) — mastery
  - 2. **Diabolist** (Anima+Dark+Light Tome) — jack of all trades
  - 3. **Hexer** (Anima+Dark Tome + curse-support utility) — support secondary

---

## ✚ CHAPLAIN — Staff (Lyra, Iris)

**Chaplain** (Staff)
- **A. Bishop** (Staff) — pure healing/support
  - 1. **Archbishop** (Staff) — mastery
  - 2. **Almoner** (Staff+Tome+Hammer) — jack of all trades
  - 3. **Curate** (Staff + Hammer backup weapon) — support secondary
- **B. Illuminator** (Light Tome) — full swap, offensive holy magic
  - 1. **Prophet** (Light Tome) — mastery
  - 2. **Seer** (Tome+Staff+Hammer) — jack of all trades
  - 3. **Evangelist** (Light Tome + retained minor healing) — support secondary
- **C. Oracle** (Staff+Light Tome) — both, prophetic hybrid
  - 1. **Medium** (Staff, drops Tome) — mastery
  - 2. **Mendicant** (Staff+Tome+Hammer) — jack of all trades
  - 3. **Sworn Brother** (Staff+Tome + Lance backup weapon) — support secondary

---

## 🗡 FOOTPAD — Dagger (Kael, Senna)

**Footpad** (Dagger)
- **A. Assassin** (Dagger) — burst crit from stealth
  - 1. **Hashashin** (Dagger) — mastery
  - 2. **Shadow** (Dagger+Sword+Bow) — jack of all trades
  - 3. **Poisoner** (Dagger + status/support utility) — support secondary
- **B. Swashbuckler** (Sword) — full swap, blade reinvention
  - 1. **Privateer** (Sword) — mastery
  - 2. **Buccaneer** (Sword+Dagger+Bow) — jack of all trades
  - 3. **Corsair** (Sword + ally-buff support utility) — support secondary
- **C. Duelist** (Dagger+Sword) — both, blade of choice
  - 1. **Cutpurse** (Dagger, drops Sword) — mastery
  - 2. **Vagabond** (Dagger+Sword+Bow) — jack of all trades
  - 3. **Confidence Man** (Dagger+Sword + deception-support utility) — support secondary

---

## 🛡 MAN-AT-ARMS — Axe (Garrett, Dimitri)

**Man-at-Arms** (Axe)
- **A. Cataphract** (Axe) — heaviest armor, immovable
  - 1. **Juggernaut** (Axe) — mastery
  - 2. **Housecarl** (Axe+Sword+Lance) — jack of all trades
  - 3. **Dreadnought** (Axe + defensive buff magic) — support secondary
- **B. Bannerman** (Sword+Shield) — full swap, protector loadout
  - 1. **Standard-Bearer** (Sword+Shield) — mastery
  - 2. **Retainer** (Sword+Shield+Axe) — jack of all trades
  - 3. **Gatekeeper** (Sword+Shield + rally/restorative support) — support secondary
- **C. Vanguard** (Axe+Sword) — both, frontline generalist
  - 1. **Breacher** (Axe, drops Sword) — mastery
  - 2. **Marauder** (Axe+Sword+Lance) — jack of all trades
  - 3. **Reaver** (Axe+Sword + battle-cry buff support) — support secondary

---

## 📖 SAVANT — Staff (Sylvie, Celeste)

**Savant** (Staff)
- **A. Mystic** (Staff) — support/debuff specialist
  - 1. **Enchanter** (Staff) — mastery
  - 2. **Diviner** (Staff+Tome+Dagger) — jack of all trades
  - 3. **Loremaster** (Staff + minor offensive Tome utility) — support secondary
- **B. Archmage** (Tome) — full swap, raw offensive magic
  - 1. **Sorcerer** (Tome) — mastery
  - 2. **Grand Magus** (Tome+Staff+Dagger) — jack of all trades
  - 3. **Illusionist** (Tome + minor Staff support retained) — support secondary
- **C. Magus** (Staff+Tome) — both, versatile scholar-caster
  - 1. **Runemaster** (Tome, drops Staff) — mastery
  - 2. **Wraith** (Staff+Tome+Dagger) — jack of all trades
  - 3. **Shadowmage** (Staff+Tome + Dagger backup weapon) — support secondary

---

## UNIQUENESS CHECK

All 104 names (8 base + 24 Tier 2 + 72 Tier 3) are unique against each other and against every previously established character, boss, side character, and location name (Elena, Marcus, Aria, Theron, Lyra, Kael, Garrett, Sylvie, Vera, Cole, Iris, Victor, Celeste, Dimitri, Senna; Renner, Warlord Thorne, Commander Grey, Dark Mage Corvus, Emperor Malachar, King Edmund; Rosewood, Reyes, Ashworth, Vashtar, Ashgrove, Larkspur, Rosalind; Willowbrook, Ashford, Thornwick, Crimson Plains, Greystone, Silvermarch, Brighthaven, Darkwood). No repeats found in a full alphabetized pass.

## DESIGN NOTE

The "support secondary" slot deliberately flips category depending on the branch: a physical fighter's support secondary is magic or healing (Marshal's command aura, Outrider's rally magic, Reaver's battle-cry buff), while a caster's or healer's support secondary is a genuine physical weapon backup (Curate's Hammer, Sworn Brother's Lance, Shadowmage's Dagger). That's what "weapon/magic/healing" in your instruction actually cashes out to — the secondary always comes from whichever category the class doesn't already have, so it's a real complement rather than more of the same.

---

## 📄 Originally: `CLASS_NAMES_HISTORICAL_RENAME.md`

# Class Names — Historical & Victorian/Medieval Rename Pass

Supersedes the class names used in `CLASS_PROMOTIONS_AND_WEAPON_SYSTEM.md`. All gameplay identities, weapons, and signature skills are unchanged — only names have been reworked. Each name blends a real medieval or Victorian social/military role with a term familiar from classic D&D classes, so the naming feels both historically grounded and instantly readable to a tactics-RPG audience.

---

## 1. BASE CLASS RENAMES

| Old Name | New Name | Why it fits |
|---|---|---|
| Swordmaster | **Cavalier** | Medieval mounted-nobility swordsman; also a longstanding D&D Fighter archetype |
| Paladin | **Templar** | The historical Knights Templar — militant monastic order; Victorians revived Templar imagery obsessively in fiction and architecture |
| Archer | **Yeoman** | Medieval English commoner-class longbowman; the term carried into Victorian volunteer "Yeomanry" cavalry regiments |
| Mage | **Thaumaturge** | Classical Greek "wonder-worker"; revived heavily by Victorian occultists (Golden Dawn, etc.) as a term for a practicing magician |
| Cleric | **Chaplain** | Medieval battlefield clergy attached to armies; a standing Victorian military rank as well — keeps the "combat healer" reading Cleric already had |
| Rogue | **Footpad** | Victorian slang for a street thief who robs on foot (as opposed to a mounted highwayman) — a suitably unglamorous starting point for the class |
| Knight | **Man-at-Arms** | The actual medieval term for a professional armored soldier serving under a lord, distinct from titled nobility |
| Sage | **Savant** | Victorian term (borrowed from French) for a self-taught scholar/genius — fits a wisdom-caster better than a purely magical title |

---

## 2. FULL RENAMED PROMOTION TREES

### CAVALIER (was Swordmaster) — Elena, Victor
| Path | New Class Name | Old Name | Weapon | Identity |
|---|---|---|---|---|
| A | **Chevalier** | Blademaster | Sword | Precision duelist, highest crit in game |
| B | **Freelance** | Windrunner | Sword (dual-wield) | Mobile hit-and-run striker — from the literal medieval term for a mercenary knight whose lance was "free" for hire |
| C | **Berserker** | Reaver | Hammer *(off-path)* | Armor-breaking heavy hitter — Norse-derived term, also a long-running D&D Barbarian archetype |

### TEMPLAR (was Paladin) — Marcus, Vera
| Path | New Class Name | Old Name | Weapon | Identity |
|---|---|---|---|---|
| A | **Hospitaller** | Crusader | Lance | Holy-magic frontline fighter — named for the Knights Hospitaller, the historical order that literally combined martial service with battlefield healing |
| B | **Bastion** | Sentinel | Lance + Shield | Pure tank, protects adjacent allies — medieval fortification term |
| C | **Black Rider** | Reaver Knight | Sword *(off-path)* | Faster offense-first cavalry that's shed the holy trappings — gothic-Victorian flavor |

### YEOMAN (was Archer) — Aria, Cole
| Path | New Class Name | Old Name | Weapon | Identity |
|---|---|---|---|---|
| A | **Marksman** | Sniper | Bow | Long-range precision — Victorian militia sharpshooter term |
| B | **Warden** | Ranger | Bow | Terrain/trap utility — medieval title for an officer responsible for guarding a forest or border |
| C | **Dragoon** | Bow Knight | Bow + Dagger *(off-path)* | Mounted hybrid fighter — historical term for cavalry trained to fight both mounted and on foot, with both firearm and blade |

### THAUMATURGE (was Mage) — Theron
| Path | New Class Name | Old Name | Weapon | Identity |
|---|---|---|---|---|
| A | **Conjuror** | Elementalist | Tome (all elements) | Widest elemental toolkit — classical/Victorian occult term for a practicing spellcaster |
| B | **Hexblade** | Battlemage | Sword + Tome *(off-path)* | Melee-capable caster — borrowed directly from the D&D 5e Warlock subclass of the same blended concept |
| C | **Warlock** | Warlock | Dark Tome | Debuff/attrition specialist — kept as-is; it's already a genuine medieval folk term (a male practitioner of dark magic) as much as a D&D class name |

### CHAPLAIN (was Cleric) — Lyra, Iris
| Path | New Class Name | Old Name | Weapon | Identity |
|---|---|---|---|---|
| A | **Bishop** | Bishop | Staff | Pure healing/support ceiling — kept as-is; already a real church hierarchy title |
| B | **Crusader** | War Priest | Hammer *(off-path)* | Frontline militant healer — historical term for clergy and laity who took up arms on religious campaign |
| C | **Oracle** | Oracle | Staff + Light Tome | Offensive light magic with minor healing — kept as-is; classical prophetic title, also fashionable in Victorian spiritualism |

### FOOTPAD (was Rogue) — Kael, Senna
| Path | New Class Name | Old Name | Weapon | Identity |
|---|---|---|---|---|
| A | **Assassin** | Assassin | Dagger | Burst crit from stealth — kept as-is; genuinely medieval (the Hashashin order) as much as it's a classic D&D class |
| B | **Charlatan** | Trickster | Dagger | Steal/disable/reposition utility — Victorian term for a con artist or swindler |
| C | **Swashbuckler** | Duelist | Sword *(off-path)* | Balanced, faster blade fighter — Victorian romantic-adventure term, also a D&D 5e Rogue subclass |

### MAN-AT-ARMS (was Knight) — Garrett, Dimitri
| Path | New Class Name | Old Name | Weapon | Identity |
|---|---|---|---|---|
| A | **Cataphract** | Great Knight | Axe | Heaviest armor, immovable — classical/medieval term for a fully armored heavy cavalryman |
| B | **Vanguard** | Vanguard | Axe | Offense-forward armor breaker — kept as-is; a genuine medieval military formation term |
| C | **Bannerman** | Shield Knight | Sword + Shield *(off-path)* | Pure protector, redirects attacks off allies — medieval standard-bearer whose job was literally to be the point the unit rallied around and protected |

### SAVANT (was Sage) — Sylvie, Celeste
| Path | New Class Name | Old Name | Weapon | Identity |
|---|---|---|---|---|
| A | **Archmage** | Archsage | Tome (all elements) | Highest magic ceiling, full elemental mastery — the quintessential classical/D&D top-tier caster title |
| B | **Mystic** | Mystic | Staff + Tome | Support/debuff hybrid — kept as-is; a real Victorian spiritualist-movement term |
| C | **Nightblade** | Spellblade | Dagger + Tome *(off-path)* | Quick melee-magic finisher — evokes the stealthy magic-and-blade hybrids common to both gothic-Victorian fiction and fantasy RPG tradition |

---

## 3. UPDATED QUICK REFERENCE — ALL CLASSES BY WEAPON

| Weapon Type | Classes (new names) |
|---|---|
| Sword | Chevalier, Freelance, Black Rider, Swashbuckler, Bannerman (secondary) |
| Lance | Hospitaller, Bastion |
| Axe | Cataphract, Vanguard |
| Hammer | Berserker, Crusader (Chaplain path) |
| Dagger | Assassin, Charlatan, Dragoon (secondary), Nightblade (secondary) |
| Bow | Marksman, Warden, Dragoon |
| Tome (Anima) | Conjuror, Hexblade (secondary), Archmage |
| Tome (Light/Dark) | Warlock (Dark), Oracle (Light), Archmage (both) |
| Staff | Bishop, Mystic, Oracle (secondary) |

---

## 4. NAME COLLISION CHECK

Cross-checked all 8 base names and 24 promotion names against every existing character (Elena, Marcus, Aria, Theron, Lyra, Kael, Garrett, Sylvie, Vera, Cole, Iris, Victor, Celeste, Dimitri, Senna), every boss (Renner, Warlord Thorne, Commander Grey, Dark Mage Corvus, Emperor Malachar), King Edmund, and every side character introduced in the family tree (Rosewood, Reyes, Ashworth, Vashtar, Ashgrove, Larkspur, Rosalind). **No collisions.** Note there are two same-named entities carried over deliberately: "Crusader" now appears as a promotion path under both Templar and Chaplain (Hospitaller replaces the old Crusader slot under Templar, freeing "Crusader" for the Chaplain's War Priest path) — this is intentional flavor reuse across two different holy-adjacent trees, not an error, but worth flagging if class names need to be strictly unique in a data file (in which case, suggest **"Militant Friar"** as the Chaplain-path alternative to avoid the repeat).

---

## 📄 Originally: `FULL_TYPE_COVERAGE_AND_NEW_CHARACTERS.md`

# Full Type Coverage — Elemental Rename + New Characters & Classes

Supersedes the element list in `ELEMENTAL_MAGIC_HEXAGRAM.md` (Lightning → Water, Nature → Earth) and closes every gap in `CLASS_HIERARCHY_V3_CONSISTENT_PATTERNS.md` where a weapon or magic type had no class dedicated purely to mastering it.

---

## 1. HEXAGRAM UPDATE — LIGHTNING → WATER, NATURE → EARTH

Same six-position graph, same win/neutral/lose structure — only two labels change. Earth keeps the Old Ways/Sacred-Grove nature theming from before; it's just reflavored around soil, roots, and stone rather than living growth in the abstract.

**New order (same positions as before):** Fire → Wind → Water → Dark → Earth → Holy → *(back to Fire)*

| | Strong vs. | Neutral vs. | Weak vs. |
|---|---|---|---|
| **Fire** | Wind, Water | Dark | Earth, Holy |
| **Wind** | Water, Dark | Earth | Holy, Fire |
| **Water** | Dark, Earth | Holy | Fire, Wind |
| **Dark** | Earth, Holy | Fire | Wind, Water |
| **Earth** | Holy, Fire | Wind | Water, Dark |
| **Holy** | Fire, Wind | Water | Dark, Earth |

**Updated flavor text (only the changed matchups):**
- **Fire beats Water** — a fire hot enough flash-evaporates a dousing before it can take hold
- **Water beats Dark** — cleansing water washes away corruption at its source
- **Water beats Earth** — patient erosion undermines even stone and root
- **Water vs. Holy — neutral** — two "cleansing" forces in an even standoff
- **Water loses to Fire, Wind** — mirrors the above
- **Earth beats Holy** — the old ways ground and reclaim even sacred power *(kept from the Nature version)*
- **Earth beats Fire** — mass and stone smother flame *(kept)*
- **Earth vs. Wind — neutral** — kept
- **Earth loses to Water, Dark** — erosion and corruption both work on the same target

Dark still beats Holy, and Nature/Earth is still the single strongest element overall (beats both Holy and Fire) — both of those design choices from the previous version carry over unchanged, theming intact.

---

## 2. GAPS FOUND

Auditing the 104-class tree against all 13 weapon/magic/healing types (Sword, Lance, Axe, Dagger, Bow, Hammer, Staff, Fire, Wind, Water, Dark, Earth, Holy) for a class that's a **pure, single-type mastery** with no secondary weapon or magic:

| Type | Pure Mastery Class Already Existed? |
|---|---|
| Sword, Lance, Axe, Dagger, Bow, Staff | ✅ Yes (Blademaster, Uhlan/Grand Hospitaller/Rampart, Juggernaut/Breacher, Hashashin/Cutpurse, Sharpshooter/Courser, Archbishop/Enchanter) |
| Dark | ✅ Yes (Necromancer) |
| Holy | ✅ Yes (Prophet) |
| **Hammer** | ❌ No class anywhere used Hammer as a sole weapon — only ever as a secondary or one-of-three in a jack-of-all-trades combo |
| **Fire** | ❌ No — "Archon" mastered a bundled Anima Tome (Fire+Wind+Water together), never Fire alone |
| **Wind** | ❌ Same problem |
| **Water** (was Lightning) | ❌ Same problem |
| **Earth** (was Nature) | ❌ Didn't exist as a magic type at all before this pass |

Five real gaps: **Hammer, Fire, Wind, Water, Earth.** New characters and classes below close all five.

---

## 3. NEW CHARACTERS

| Name | Fills | Signature Class |
|---|---|---|
| **Percival** | Hammer (co-lead) | Artificer |
| **Hilde** | Hammer (co-lead) | Artificer |
| **Ysolde** | Fire mastery | Pyromancer |
| **Osgood** | Wind mastery | Aeromancer |
| **Merrow** | Water mastery | Hydromancer |
| **Bertram** | Earth mastery | Geomancer |

All six checked for uniqueness against every character, boss, side character, and class name established across this whole project — no collisions.

---

## 4. NEW BASE CLASS — ARTIFICER (Hammer) — Percival, Hilde

A blacksmith-soldier archetype: someone who forges what the army fights with, and fights with what they forge. Built with the same three-tier structure as the other eight lines.

**Artificer** (Hammer)
- **A. Warsmith** (Hammer) — full weight behind the hammer, no secondary
  - 1. **Ironmonger** (Hammer) — mastery *(real Victorian trade term for a hardware/metal dealer)*
  - 2. **Journeyman** (Hammer+Sword+Axe) — jack of all trades *(genuine medieval guild rank — trained past apprentice, not yet a master; exactly the "broad but unspecialized" identity this slot needs)*
  - 3. **Warder** (Hammer + protective ward/support magic) — support secondary
- **B. Bladesmith** (Sword) — full swap, the smith who chose the blade over the maul
  - 1. **Swordsmith** (Sword) — mastery
  - 2. **Guildmaster** (Sword+Hammer+Axe) — jack of all trades *(medieval trade-guild leadership title)*
  - 3. **Whitesmith** (Sword + minor support magic) — support secondary *(real term for a smith working finer metals/finishing work — the "gentler" complement)*
- **C. Weaponsmith** (Hammer+Sword) — both, general armory
  - 1. **Forgemaster** (Hammer, drops Sword) — mastery
  - 2. **Armorer** (Hammer+Sword+Axe) — jack of all trades
  - 3. **Tinker** (Hammer+Sword + support magic) — support secondary *(Victorian/medieval itinerant repair-tradesman term)*

Hammer now has a genuine home line, and Ironmonger fills the mastery gap directly.

---

## 5. NEW MAGIC SPECIALISTS — Fire, Wind, Water, Earth

These sit as an expansion of Thaumaturge's existing **Conjuror** branch (Anima-style elemental generalist). Rather than one bundled "masters all three at once" class, the mastery slot now splits into four parallel, single-element specialists — one for each element Conjuror used to blend together, plus Earth (new). Theron can still promote into any of them; Ysolde, Osgood, Merrow, and Bertram are new characters who start already on one of these tracks.

**Thaumaturge → Conjuror** (Fire+Wind+Water, generalist) — Theron
- **Mastery slot — now four options, one per element, instead of one bundled class:**
  - **Pyromancer** (Fire only) — Ysolde
  - **Aeromancer** (Wind only) — Osgood
  - **Hydromancer** (Water only) — Merrow
  - **Geomancer** (Earth only) — Bertram *(genuine medieval divinatory term — reading the earth — repurposed here as elemental mastery rather than fortune-telling)*
- **Jack of all trades:** **Elementalist** (Fire+Wind+Water) — unchanged, still the broad three-element generalist, now explicitly distinct from any single-element specialist above it
- **Support secondary:** **Alchemist** (any one elemental Tome + Staff support) — unchanged

Dark and Holy keep their existing mastery classes (**Necromancer**, **Prophet**) under the Warlock and Illuminator branches respectively — no changes needed there, they were already single-element.

---

## 6. UPDATED FULL TYPE COVERAGE CHECKLIST

| Type | Pure Mastery Class | Character(s) |
|---|---|---|
| Sword | Blademaster | Elena, Victor |
| Lance | Uhlan / Grand Hospitaller / Rampart | Marcus, Vera |
| Axe | Juggernaut / Breacher | Garrett, Dimitri |
| Dagger | Hashashin / Cutpurse | Kael, Senna |
| Bow | Sharpshooter / Courser | Aria, Cole |
| **Hammer** | **Ironmonger** | **Percival, Hilde** |
| Staff | Archbishop / Enchanter | Lyra, Iris / Sylvie, Celeste |
| **Fire** | **Pyromancer** | **Ysolde** |
| **Wind** | **Aeromancer** | **Osgood** |
| **Water** | **Hydromancer** | **Merrow** |
| Dark | Necromancer | Theron |
| **Earth** | **Geomancer** | **Bertram** |
| Holy | Prophet | Lyra, Iris |

All 13 types now have at least one dedicated pure-mastery promotion path with a named character attached to it.

---

## 7. TOTAL CLASS COUNT

- Previous 8 lines: 104 classes (unchanged, only Fire/Wind/Water/Earth-related class labels affected by the rename — no structural changes to those 104)
- New Artificer line: 13 classes (1 base + 3 + 9)
- New elemental specialists: 4 classes (Pyromancer, Aeromancer, Hydromancer, Geomancer), replacing the single "Archon" slot that used to sit under Conjuror

**New total: 120 classes**, all cross-checked for uniqueness against every character, boss, side character, and location name established across this project.
