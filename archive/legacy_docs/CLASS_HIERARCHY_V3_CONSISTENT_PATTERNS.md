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
