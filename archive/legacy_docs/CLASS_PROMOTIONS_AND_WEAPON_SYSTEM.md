# Class Promotions & Weapon System

---

## 1. GAP CHECK FIRST

`skills.py` currently defines full skill sets for **Swordmaster, Archer, Mage, Sage, Cleric, Paladin, Rogue** — but **Knight** (Garrett, Dimitri) has no skills defined anywhere in the file. Before promotions can work, Knight needs a base moveset. I've assigned Knight a base weapon of **Axe** (Paladin already owns Lance, Swordmaster already owns Sword, so Axe keeps all three physical starting classes distinct) and given it a starter kit below, consistent with the existing `Skill` dataclass fields.

**Knight — Base Kit (new, needed before promotion makes sense):**
- `Axe Cleave` (lvl 1, default) — basic axe attack, `dmg_stat="strength"`, `dmg_multiplier=1.0`, `accuracy=85` (axes trade accuracy for power, matching genre convention)
- `Shield Wall` (lvl 3) — self buff, +3 defense for 2 turns
- `Guard Stance` (lvl 5) — redirect one adjacent ally's incoming attack to self, once per battle

---

## 2. PROMOTION TREES — 3 PATHS PER CLASS

Every base class gets exactly three promoted forms. Each path keeps the character's core stat identity but diverges in weapon type, role, and one signature skill. Where a path changes weapon type entirely, that's intentional — it's the "off-path" option for players who want a different playstyle from the same starting unit.

### SWORDMASTER (Elena, Victor)
| Path | New Class | Weapon | Identity | Signature Skill |
|---|---|---|---|---|
| A | **Blademaster** | Sword | Pure single-target precision, highest crit in game | `Perfect Strike` — guaranteed crit if target hasn't moved this turn |
| B | **Windrunner** | Sword (dual-wield) | Mobility/evasion striker, hit-and-run | `Fleetstep` — attack then reposition without ending turn |
| C | **Reaver** | Hammer *(off-path)* | Trades speed for raw power, armor-breaking | `Sunder` — ignores target's defense stat entirely |

### PALADIN (Marcus, Vera)
| Path | New Class | Weapon | Identity | Signature Skill |
|---|---|---|---|---|
| A | **Crusader** | Lance | Holy-magic-amplified frontline damage | `Radiant Charge` — lance attack that also deals magic damage |
| B | **Sentinel** | Lance + Shield | Pure tank, protects adjacent allies | `Bulwark` — halves damage taken by self and adjacent ally |
| C | **Reaver Knight** | Sword *(off-path)* | Faster, offense-first cavalry, sheds the "holy" utility for speed | `Lancebreaker` — bonus damage specifically vs. Lance-wielders |

### ARCHER (Aria, Cole)
| Path | New Class | Weapon | Identity | Signature Skill |
|---|---|---|---|---|
| A | **Sniper** | Bow | Maximum range, single-shot burst | `Deadeye` — range +2, guaranteed hit if target hasn't attacked this turn |
| B | **Ranger** | Bow | Terrain-aware, traps and utility | `Camouflage` — untargetable by enemies 3+ tiles away until Ranger acts |
| C | **Bow Knight** | Bow + Dagger *(off-path hybrid)* | Mounted, mixes ranged and melee backup | `Dismount Strike` — dagger follow-up attack after a bow shot |

### MAGE (Theron)
| Path | New Class | Weapon | Identity | Signature Skill |
|---|---|---|---|---|
| A | **Elementalist** | Tome (all elements) | Widest elemental toolkit, exploits the anima triangle | `Elemental Shift` — swap active element mid-battle at no cost |
| B | **Battlemage** | Sword + Tome *(off-path hybrid)* | Melee-capable caster, closes distance | `Blade of Flame` — sword attack that also applies tome's element |
| C | **Warlock** | Dark Tome | Debuff and attrition specialist | `Wither` — damage-over-time curse, stacks up to 3 times |

### CLERIC (Lyra, Iris)
| Path | New Class | Weapon | Identity | Signature Skill |
|---|---|---|---|---|
| A | **Bishop** | Staff | Pure healing/support ceiling-raiser | `Sanctuary` — heal + cleanse all status on target |
| B | **War Priest** | Hammer *(off-path)* | Frontline healer, can fight and heal | `Smite` — blunt attack that also restores small HP to self |
| C | **Oracle** | Staff + Light Tome | Offensive light magic, still keeps minor healing | `Judgment` — light-magic nuke, reduced power if caster is below 50% HP |

### ROGUE (Kael, Senna)
| Path | New Class | Weapon | Identity | Signature Skill |
|---|---|---|---|---|
| A | **Assassin** | Dagger | Burst crit damage, stealth openers | `Shadow Strike` — first attack from stealth is always a crit |
| B | **Trickster** | Dagger | Utility — steal, disable, reposition enemies | `Sleight` — steal an item *and* a turn (target skips next action) |
| C | **Duelist** | Sword *(off-path)* | Trades stealth for a balanced, faster blade fighter | `Riposte` — auto-counter any missed enemy attack against this unit |

### KNIGHT (Garrett, Dimitri)
| Path | New Class | Weapon | Identity | Signature Skill |
|---|---|---|---|---|
| A | **Great Knight** | Axe | Heaviest armor in the game, immovable | `Fortress` — cannot be forced to move or knocked back |
| B | **Vanguard** | Axe | Offense-forward armor breaker | `Overrun` — moves through and damages all enemies in a line |
| C | **Shield Knight** | Sword + Shield *(off-path)* | Pure protector, lowest damage but frees allies to be aggressive | `Intercept` — automatically redirects any attack targeting an adjacent ally |

### SAGE (Sylvie, Celeste)
| Path | New Class | Weapon | Identity | Signature Skill |
|---|---|---|---|---|
| A | **Archsage** | Tome (all elements) | Highest magic ceiling, full elemental mastery | `Grand Cross` — area-of-effect elemental burst, hits all four cardinal tiles |
| B | **Mystic** | Staff + Tome | Support/debuff hybrid, keeps some healing | `Silence Field` — area effect that blocks enemy magic for 1 turn |
| C | **Spellblade** | Dagger + Tome *(off-path hybrid)* | Quick, precise melee-magic finisher, contrasts Battlemage's brute-force version | `Arcane Edge` — dagger attack, damage scales off magic stat instead of strength |

---

## 3. MELEE WEAPON PENTAGON

Five melee weapon types, arranged so each beats exactly two and loses to exactly two (classic pentagon/RPS-5 structure — no ties, no unbeatable weapon).

```
                Sword
               ↗      ↘
          Lance         Axe
            ↑             ↓
          Dagger ←────  Hammer
```

**Reading the diagram:** an arrow from A to B means A beats B.

| Attacker ↓ / Defender → | Sword | Axe | Hammer | Dagger | Lance |
|---|---|---|---|---|---|
| **Sword** | — | **WIN** | **WIN** | lose | lose |
| **Axe** | lose | — | **WIN** | **WIN** | lose |
| **Hammer** | lose | lose | — | **WIN** | **WIN** |
| **Dagger** | **WIN** | lose | lose | — | **WIN** |
| **Lance** | **WIN** | **WIN** | lose | lose | — |

**Full breakdown (2 bonuses, 2 weaknesses each):**
- **Sword** beats Axe, Hammer → loses to Dagger, Lance
- **Axe** beats Hammer, Dagger → loses to Sword, Lance
- **Hammer** beats Dagger, Lance → loses to Sword, Axe
- **Dagger** beats Lance, Sword → loses to Axe, Hammer
- **Lance** beats Sword, Axe → loses to Hammer, Dagger

**Suggested mechanical effect** (matches the existing `crit_chance` / `accuracy` fields already in `skills.py`): weapon advantage grants **+15 accuracy and +1 damage multiplier tier**; disadvantage applies the same penalty in reverse. No bonus/penalty when matching weapon types.

**Class-to-weapon assignment recap** (for pentagon balance, no class is left without at least one advantageous matchup):
- Sword: Blademaster, Windrunner, Reaver Knight, Duelist, Shield Knight (base)
- Axe: Great Knight, Vanguard (base Knight)
- Hammer: Reaver, War Priest
- Dagger: Assassin, Trickster (base Rogue), Bow Knight (secondary), Spellblade (secondary)
- Lance: Crusader, Sentinel (base Paladin)

---

## 4. MAGIC WEAPONS — THE ANIMA TRIANGLE

Separate from the melee pentagon, matching the elemental skill names already in `skills.py` (`Fire`/`Fireball`/`Inferno`, `Wind`, `Lightning`):

```
   Fire ──beats──▶ Wind ──beats──▶ Lightning ──beats──▶ Fire
```

- **Fire** beats Wind, loses to Lightning
- **Wind** beats Lightning, loses to Fire
- **Lightning** beats Fire, loses to Wind

This is a 3-way triangle (not a pentagon) since there are only three anima elements defined in the skill data — keeping it separate from melee avoids overcomplicating magic-vs-melee interactions.

**Light and Dark sit outside the triangle, in their own pair:**
- **Light Tome** (Oracle, Archsage, Paladin's `Holy Light`) — bonus damage vs. Dark-affiliated enemies and undead-type units
- **Dark Tome** (Warlock) — bonus damage vs. Light-affiliated enemies, but always costs +1 extra resource per cast (narratively: forbidden, taxing magic — ties into the Corvus/Theron sibling thread from the family tree)

**Staves** (Heal Staff and its upgrades) are **neutral** — no triangle interactions, since they don't deal damage. This keeps Cleric/Bishop/Mystic from being forced into elemental matchup calculations for their core healing kit.

---

## 5. RANGED PHYSICAL WEAPONS

A smaller, non-cyclical set — these interact with range and unit type rather than each other, so they don't need a triangle/pentagon:

| Weapon | Users | Range | Trait |
|---|---|---|---|
| **Bow** | Archer line (Sniper, Ranger, Bow Knight) | 2–3 | Standard ranged physical; cannot counter-attack if enemy closes to melee range (1) |
| **Crossbow** | Sniper (upgrade option), Ranger | 2–4 | Slower rate of fire (built-in cooldown) but ignores half the target's defense — armor-piercing |
| **Javelin** | Lance-users (Crusader, Sentinel) as a secondary item | 1–2 | Lets Lance units make one ranged attack per battle at melee-pentagon disadvantage (javelins don't get the Lance's full pentagon bonus) |
| **Throwing Dagger** | Rogue line (Assassin, Trickster) as a secondary item | 1–2 | Same logic as Javelin — lets Dagger users strike at range once per battle, at reduced pentagon bonus |

Javelins and Throwing Daggers are intentionally *not* full alternate weapon types — they're limited secondary options for melee pentagon users, so ranged access doesn't fully replace the Archer line's identity.

---

## 6. QUICK REFERENCE — ALL PROMOTED CLASSES BY WEAPON

| Weapon Type | Promoted Classes |
|---|---|
| Sword | Blademaster, Windrunner, Reaver Knight, Duelist, Shield Knight (secondary) |
| Lance | Crusader, Sentinel |
| Axe | Great Knight, Vanguard |
| Hammer | Reaver, War Priest |
| Dagger | Assassin, Trickster, Bow Knight (secondary), Spellblade (secondary) |
| Bow | Sniper, Ranger, Bow Knight |
| Tome (Anima) | Elementalist, Battlemage (secondary), Archsage |
| Tome (Light/Dark) | Warlock (Dark), Oracle (Light), Archsage (both) |
| Staff | Bishop, Mystic, Oracle (secondary) |

No promoted class name collides with any existing character, boss, item, or location name from the prior files.
