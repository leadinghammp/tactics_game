# Elemental Magic (Team-Cycle, 6 Elements)

This is the authoritative elemental matchup design — verified to match
`elements.py`'s `ELEMENT_CHART` exactly. Every element has 2 strong, 2
weak, and 1 neutral matchup.

---

## 1. THE ARROWS, AS YOU SPECIFIED

- Water → Fire
- Water → Light
- Fire → Dark
- Fire → Wind
- Wind → Water
- Wind → Earth
- Dark → Water
- Dark → Earth
- Earth → Fire
- Earth → Light
- Light → Wind
- Light → Dark

12 relationships, 3 pairs left unconnected (neutral): **Fire↔Light, Water↔Earth, Wind↔Dark.**

---

## 2. FULL RELATION TABLE

| | Strong vs. | Neutral vs. | Weak vs. |
|---|---|---|---|
| **Fire** | Dark, Wind | Light | Water, Earth |
| **Water** | Fire, Light | Earth | Wind, Dark |
| **Wind** | Water, Earth | Dark | Fire, Light |
| **Earth** | Fire, Light | Water | Wind, Dark |
| **Dark** | Water, Earth | Wind | Fire, Light |
| **Light** | Wind, Dark | Fire | Water, Earth |

Every element: 2 wins, 2 losses, 1 neutral. Fully symmetric.

---

## 3. THE HIDDEN STRUCTURE — IT'S A TEAM CYCLE

Working through the win/loss sets, three pairs turn out to share **identical** win and loss profiles — and each pair is also each other's neutral matchup, which is what makes this click into place cleanly:

- **Team Grounded — Water & Earth** (neutral to each other; both beat Fire & Light, both lose to Wind & Dark)
- **Team Radiant — Fire & Light** (neutral to each other; both beat Wind & Dark, both lose to Water & Earth)
- **Team Elusive — Wind & Dark** (neutral to each other; both beat Water & Earth, both lose to Fire & Light)

**Grounded beats Radiant. Radiant beats Elusive. Elusive beats Grounded.** A clean three-team rock-paper-scissors sitting underneath the six-element chart — same shape as the very first "team cycle" draft, just with different teammates this time (Fire and Light are teammates instead of rivals, which is the big shift from every earlier version of this system).

---

## 4. FLAVOR TEXT

- **Water beats Fire** — extinguishes it outright
- **Water beats Light** — patient, physical persistence outlasts radiance
- **Fire beats Dark** — light overcomes shadow, restored to the classic direction this time
- **Fire beats Wind** — burns through and consumes what would otherwise starve it
- **Wind beats Water** — disperses it to mist before it can hold together
- **Wind beats Earth** — erosion strips topsoil, scatters what isn't rooted deep
- **Dark beats Water** — corruption poisons it at the source
- **Dark beats Earth** — withers root and soil alike
- **Earth beats Fire** — mass and stone smother flame
- **Earth beats Light** — the old ways ground and reclaim even sanctified power
- **Light beats Wind** — radiance given true form isn't just air to be scattered
- **Light beats Dark** — the other classic matchup, also restored
- **Fire ↔ Light — neutral** — two forms of the same radiant, consuming energy, teammates rather than rivals
- **Water ↔ Earth — neutral** — complementary physical, grounded forces
- **Wind ↔ Dark — neutral** — both intangible, elusive forces with nothing for the other to take hold of

---

## 5. WHAT THIS MEANS FOR EXISTING CHARACTERS

Every element is now equally viable — no more flagged imbalance:

- **Ysolde (Pyromancer, Fire)** — beats Dark and Wind, loses to Water and Earth, neutral Light. Solid, unremarkable-in-a-good-way profile.
- **Osgood (Aeromancer, Wind)** — beats Water and Earth, loses to Fire and Light, neutral Dark.
- **Merrow (Hydromancer, Water)** — beats Fire and Light, loses to Wind and Dark, neutral Earth.
- **Bertram (Geomancer, Earth)** — beats Fire and Light, loses to Wind and Dark, neutral Water. Note Merrow and Bertram now have identical matchup profiles (they're the "Grounded" team) — mechanically redundant as pure elemental picks, though their kits presumably still differ outside of typing (Water's utility/mobility flavor vs Earth's tank/control flavor from the class trees).
- **Chaplain/Holy-aligned paths (Light)** — no longer the weakest school in the game; back to a normal 2/2/1 spread, beating Wind and Dark, losing to Water and Earth.
- **Necromancer / Dark-aligned paths** — likewise back to a normal spread, beating Water and Earth, losing to Fire and Light.

No changes needed to classes, the melee pentagon, or anything else — this is purely the six-element table.
