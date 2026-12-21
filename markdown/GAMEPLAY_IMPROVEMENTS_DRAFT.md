# Gameplay Improvements: Draft

_Draft of 2026-11-15, for you to decide what to build and in what order. It is grounded in the current code (`python/`) and the house style in `art_style.json`. Nothing here is implemented yet._

## 0. What the code tells us first

| Finding | Where | Why it matters |
|---|---|---|
| **Magic damage uses STR, not MAG.** Theron has STR 4, MAG 10, Fire Tome might 6, and his attack power computes to 10 instead of 16. | `units.py` `effective_atk()` | Mages are underpowered by about a third. Fix before designing anything else about magic. |
| The weapon triangle is invisible outside the forecast text, and its damage effect is only ±1. | `combat.py` `build_forecast()` | Players cannot plan around it, and when they see it, it barely matters. |
| Any tome beats any non-tome with a flat advantage, and any non-tome loses to a tome. Elements only count tome vs tome. | `combat.py` `weapon_triangle_bonus()` | Blunt, and it makes the 6-element chart almost irrelevant outside mage duels. |
| The sidebar shows one fixed set of stats for every unit. The full profile (C) is a separate screen with four tabs. | `ui_panel.py`, `character_profile_panel.py` | Too little detail in a fight, too much navigation outside it. |
| A unit's walk follows `find_path()`, but the player never sees the path before confirming. | `map_engine.py`, `tactics_mode.py` | The movement arrow is nearly free: the path already exists. |
| The art style targets a 640x360 virtual canvas with 32px tiles (scale 2). The running game uses 1440x900 with roughly 112px tiles. | `art_style.json`, `_tile()` | All new UI below is specified as fractions of a tile so it works at either size. |

## 1. Movement arrow

**Goal:** while a unit is selected, the cursor shows exactly how the unit will walk, and the walk matches it.

**Behavior**
- Hovering a reachable blue tile draws an arrow from the unit to the cursor along the cheapest path (`find_path`, already respects terrain cost and walking through friends).
- The arrow has three parts: a tail, straight and corner segments, and an arrowhead on the destination. Drawn in code from tile fractions in the project palette, so no new art is needed.
- A small label near the head shows the cost, for example `5 / 7`. It turns amber when the tile is inside any enemy's threat range, and red if the cost equals the unit's full movement.
- Confirming uses the stored preview path for the walk, so the preview and the walk never differ.
- Hovering an unreachable tile shows no arrow.

**Open choice (recommend A):**
- A. Always the cheapest path, ties broken toward straight lines.
- B. Same, but prefer tiles outside enemy threat when the cost is equal.
- C. Let the player drag the path with waypoints. More work, rarely needed on small maps.

**Done when:** a scripted test selects a unit, hovers three tiles, and checks the drawn path equals the walk path tile for tile, including a path that passes through an ally.

## 2. Standard vs detailed stats windows

Two levels, so the common case is fast and the full picture is one key away.

| | Standard (always visible in the sidebar) | Detailed (toggle with Tab, or hold) |
|---|---|---|
| Identity | Name, class, level, team color | Plus EXP bar, promotion status, background line |
| Health | HP bar and number | Plus status effects and what they do |
| Weapon | Name, a triangle icon, might, range | Plus hit, crit, weight, durability, rank |
| Combat numbers | ATK, HIT, AVO, CRIT, MOV | Full formula breakdown: base stat + weapon + support + terrain + weather = shown value |
| Base stats | None | All seven stats with growth marks and class cap |
| Extras | Terrain under the unit | Skills with cooldowns, supports, inventory, family |

**Compare mode (the useful part):** with a unit selected, hovering an enemy shows a two-column preview of both sides' hit, damage, crit and whether either side doubles. It uses `build_forecast` with no commitment, so the player sees the fight before walking anywhere.

**Keys:** Tab toggles detailed in the sidebar. C still opens the full four-tab profile. The setting persists across turns.

**Done when:** the detailed view never shows a number different from the forecast for the same fight, checked by a test that compares both for every player/enemy pair in chapter 1.

## 3. Magic system

**Fix first (bug):** tomes must use MAG. `effective_atk()` should read `magic` when the weapon is magical. With it, a Fire Tome mage deals about 16 instead of 10 in chapter 1, so expect to retune enemy RES and HP afterwards using the existing balance simulation.

**Proposed rules**

| Topic | Rule |
|---|---|
| Damage | MAG + tome might, reduced by the target's RES (already how defense is chosen). Mages beat armor and lose to high-RES units. |
| Tome vs non-tome | Replace the flat "magic beats physical" with neutral on the triangle. The edge becomes RES vs DEF, which is a real tactical choice instead of a coin flip. |
| Elements | Keep the 6-element chart for tome vs tome. Add: a unit may have an **affinity** (set per class, shown in the detailed window). A tome hitting an opposed affinity gets +2 damage and +10 hit. |
| Weather | Extend `weather.py` with element modifiers. For example rain strengthens Water and weakens Fire by 2 damage. Gives weather a purpose beyond hit and avoid. |
| Range and counters | Tomes stay at range 1-2. A defender only counters if the attacker is within the defender's weapon range, which makes archers and mages safe at their preferred distance. |
| Cost | No mana pool. Basic tome attacks spend weapon durability (as now). Special spells come from the existing skill system with cooldowns (`skills.py`, `skill_combat.py`). One resource fewer to teach. |
| Healing | Done for the Heal Staff. Add a Mend and Recover staff whose healing and range scale with the healer's MAG, and show the amount in the confirm window. |

**Open choice (recommend durability plus cooldown skills):** a mana pool would be more familiar but adds a second resource, a refill rule and UI. Durability and cooldowns reuse code that already exists.

## 4. Weapon advantage

**Make it visible**
- When a unit is selected and the cursor is over an enemy, show a green up-triangle (advantage) or red down-triangle (disadvantage) on the enemy's tile corner and in the sidebar, with the matchup name ("Sword vs Axe").
- A help window (key H) shows the full pentagon and the element chart. Today the chart only exists in design docs.
- The forecast and detailed window state the exact effect: `+15 hit, +2 dmg`.

**Make it matter:** raise the damage effect from ±1 to ±2 and keep ±15 hit. With the 5-type pentagon (each weapon beats two and loses to two), an advantage already applies in most matchups, so a larger effect makes positioning the main skill of a fight. Verify with the balance simulation that chapter 1 outcomes stay inside the current range.

**Optional extras, lowest priority:** effectiveness tags (bows against fliers, lances against mounted units) and weapon rank scaling the bonus.

## 5. Other improvements worth considering

Ordered by value for effort.

1. **Undo a move.** Cancel after moving currently leaves the unit where it ended. Returning it to its start tile (until it attacks or waits) is the most requested quality-of-life change in this genre.
2. **Next-unit hotkey.** Cycle through units that have not acted, and offer to end the turn automatically when all have.
3. **Fast-forward.** Hold a key to speed up the enemy phase and skip combat animations, with a setting to make it permanent.
4. **Turn and objective banner** at the start of each phase, plus a turn counter against any chapter limit.
5. **Terrain panel** showing defense, avoid and heal effects on hover (the data exists, only partly displayed).
6. **Counter-range indicator** in the forecast, so "no counter" is explained rather than just absent.
7. **Battle save and restore** (F5/F9 currently resets to chapter start) and a Hard difficulty balance pass (chapter 1 is unwinnable in simulation).

## 6. Suggested order

| Step | Work | Size |
|---|---|---|
| 1 | Fix magic damage to use MAG, retune with the simulation | Small |
| 2 | Weapon advantage markers, help window, ±2 damage | Small |
| 3 | Movement arrow with stored path | Small to medium |
| 4 | Standard and detailed windows, compare mode | Medium |
| 5 | Magic rules: neutral vs non-tome, affinity, weather, counter range | Medium |
| 6 | Undo move, next-unit key, fast-forward | Small each |
| 7 | New staffs and spells, battle save | Medium |

## 7. Decisions needed from you

1. Movement arrow: A, B or C?
2. Detailed stats key: Tab as a toggle, or hold to show?
3. Magic cost: durability plus cooldown skills, or a mana pool?
4. Triangle strength: ±2 damage as proposed, or keep ±1?
5. Should "magic beats physical" go away entirely, as proposed?

## Notes on style and assets

New UI should be drawn in code from tile fractions in the project palette, which avoids new image files. If dedicated icons are wanted later (triangle markers, arrow pieces), they follow `ART_STYLE.md`: own sizes and palette, the reference games only inform principles, and pixel-art images saved as `.png` per the project's rule.
