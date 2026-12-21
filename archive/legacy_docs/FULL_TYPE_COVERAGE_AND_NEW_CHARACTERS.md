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
