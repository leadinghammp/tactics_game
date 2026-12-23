# Campaign build plan (started 2026-12-15)

Source of truth: `GAME_DESIGN_DECISIONS.md`, section "Current Design: Belief-Driven Campaign".
New code lives in `python/campaign/`. Old 5-chapter modules stay until the new path replaces them in `tactics_mode.py`.

## Route model
- Acts 1-2 route = quadrant of the army's net belief (q0 Mercy+Duty, q1 Vengeance+Duty, q2 Vengeance+Devotion,
  q3 Mercy+Devotion). Act 3 route = sector 0-7 (`belief_drift.sector_of`).
- A wide chapter has one map per pair of neighbouring routes. The two variants on one map differ along the other axis.
  Pairings alternate per chapter: `duty_split` (q0+q1 share, q2+q3 share), `mercy_split` (q0+q3, q1+q2); in Act 3
  `even` (0+1, 2+3, 4+5, 6+7) and `odd` (1+2, 3+4, 5+6, 7+0).
- A pinch chapter has one map; the route decides which faction holds which zone.
- Count: Act 1 2+4+2+4, Act 2 8+3+8, Act 3 12+3+12 = 58 layouts.

## Phases
| # | Piece | State |
|---|---|---|
| 1 | `campaign/atlas.py`: 28 chapters, 58 layouts, variants, crossroads slots, endings | done |
| 2 | `campaign/mapfile.py` (format), `validate.py` (checks + preview PNG) | done: 58 ok |
| 3 | Kiln tileset generator (`asset_pipeline/tiles`), `campaign/render.py` baker, in-game loader at whole-number scale with a camera | done |
| 4 | The 58 maps (`campaign/maps/*.map`) | done; NPC placement fixed on 24 maps, briefs reworded on 9 |
| 5 | `roster.py` (60, 7 lords), houses in `state.py`, `factions.py` + packs + bosses, `crossroads.py` (15) | done |
| 6 | `campaign/state.py`: belief, houses, factions, supports, route pick, crossroads, divided army, joins, deaths, lord game over | done |
| 7 | `campaign/battle.py`: all 8 objective kinds, breakpoint/flee, reinforcements, NPCs, allies, neutrals, talk recruits, supports; `campaign/play.py` + hooks in `tactics_mode.py` | done |
| 8 | `campaign/saves.py`: normal / hardcore / iron, per-chapter autosave, suspend; revive removed from `save_state.py` | done |
| 9 | Sentiment screen (dots, lords ringed, trails, flicker when divided; Tab in battle) | done |
| 10 | Level scaling: `battle.enemy_level`, weapon tiers by act (`campaign/gear.py`), hammers vs armour | done |
| 11 | `campaign/sim.py` (whole campaign, every target ending), `tests/test_campaign.py` (19 tests) | done |
| 12 | World map from the game's maps: `campaign/worldmap.py` -> `graphics/world_map.png` | done |

### Open after this pass
- Headless battle sweep (autopilot, 3 seeds per variant): 130 of 142 variants won at least once. Never won yet,
  to playtest by hand: a2_greystone_gate escort, a2_greystone_keep seize, a2_spine_road escort,
  a3_almsquarter defend, a3_confluence rout (r4) and escort, a3_cathedral rout (r4), a3_treaty_field defend,
  a3_sanctuary defend, a3_f_throne rout, a3_f_spine_gate hold, a3_f_register escort. The autopilot is a weak
  player, so these are flags, not verdicts.
- Escort NPCs are on the player team and drawn in player colours.
- No in-game screen for the world map yet; `graphics/world_map.json` holds each battlefield's rectangle so a
  screen can show only places already fought (routes stay hidden in play).
- Promotion, shops and support conversations still belong to the old five-chapter base camp; the campaign goes
  straight from crossroads to the next brief.
- Weapon uses reset each battle (inventory saves item ids only).

## Decisions taken here (creative, reversible)
Listed as they are made, so the user can overrule them.

- Generic captains in chapters 1-4 are line soldiers, not knights: the starting army has nothing that hurts armour.
- Enemy level = round(0.72 (n - 1)), at least 1, plus the faction's strength offset; joins come in at round(0.8 n).
- Weapons: iron in Act 1, steel in Act 2, silver in Act 3; the army is re-armed at the first chapter of each act.
  Hammers count their might three times against armoured units (knights, wardens, templars, sappers).
- A lost battle = every deployed lord fell, or the protected NPCs / tiles were lost. Nothing from it is kept; the
  save mode decides the restart (Normal: any save, Hardcore: chapter start, Iron: run summary, run closed).
- Reinforcement group d arrives on turn 1 + 2d; the last group stays home at faction strength 25 or less.
- Guards (g) and the boss hold their ground until something is in reach (not on defend / survive maps).
- Escape: every living deployed lord plus at least min(4, deployed) units leave by the far exit.
- Escort NPCs are moved by the player. Defend NPCs stand still. Neutrals stand still until attacked; attacking
  one turns its whole faction hostile for the battle and costs one stance step.
- Talk recruits replace one enemy slot; a lord candidate listens only to a lord or someone of their house.
- Exits: Z tiles form clusters; escort and escape use the cluster farthest from where the NPCs / army start.
- Defend / escort NPCs: no hostile slot within 6 tiles, and the army within 6 (escort) / 8 (defend) tiles.
- Two Vengeance options raised from 0.15 to 0.20 (c6_leave, c11_chains) to match the Mercy option they face.
- A partner's death moves the survivor toward the fallen partner's belief.
- World map: battlefields placed by region from world_lore.py; city and keep battlefields stand in riverlands
  and frontier country; three rivers run through the river battlefields to meet at Silvermarch.
- Classes built out (2026-12-21, `python/campaign/class_book.py`, reference `markdown/CLASS_BOOK.md`): every promoted
  class has its own weapons, move, mount or armour, growth and one skill (a second promotion keeps the first's
  skill). Base classes are unchanged and have no skills. Tomes are
  split into three schools (anima, dark, light) and every tome has an iron-steel-silver line. Promotion adds
  +3 HP (first) / +4 HP (second) to class_tree's formula bonus. Mounted promotions move 7 (Courser 8), heavy
  armour 4. Elemental specialists are handed a tome of their element. Enemies are not promoted and have no
  skills. The skills are played in Godot and mirrored in Python (`python/campaign/skill_rules.py`); parity runs
  6-11 promote the army (72 classes take the field) and match blow by blow. Recruits who join at level 10+
  bring a Master Seal, at 20+ both seals. Auto-play (skilled units only) heals from the whole staff reach,
  ends ailments, and lets staff-and-weapon classes switch. `godot/tools/promotion_sim.gd`: with
  auto-play, promoting lifts first-try wins from 45% to about 51%, but few soldiers reach level 20 by chapter 28,
  so second promotions are rare at the design document's gate of 20.
