"""
Campaign atlas: 28 chapters, 58 map layouts, one variant per route.

Route keys
    Acts 1-2: quadrant of the army's net belief, 0-3
        q0 Mercy+Duty, q1 Vengeance+Duty, q2 Vengeance+Devotion, q3 Mercy+Devotion
    Act 3: sector 0-7 (belief_drift.sector_of)
        0 Mercy, 1 Mercy+Duty, 2 Duty, 3 Vengeance+Duty,
        4 Vengeance, 5 Vengeance+Devotion, 6 Devotion, 7 Mercy+Devotion

Shape (GAME_DESIGN_DECISIONS.md, campaign structure)
    Act 1: 2 shared openers, 2 wide, 2 pinch, 2 wide       (chapters 1-8)
    Act 2: 4 wide, 3 pinch, 4 wide                         (chapters 9-19)
    Act 3: 3 wide, 3 pinch, 3 wide                         (chapters 20-28)

A wide chapter gives each pair of neighbouring routes one shared map. The two
variants on a map differ along the axis the pair does NOT share, so the
objective itself says what that axis means:
    duty_split   q0+q1 share (Duty), q2+q3 share (Devotion): variants differ Mercy/Vengeance
    mercy_split  q0+q3 share (Mercy), q1+q2 share (Vengeance): variants differ Duty/Devotion
    even / odd   Act 3 sector pairs (0,1)(2,3)(4,5)(6,7) / (1,2)(3,4)(5,6)(7,0)
A pinch chapter is one map; the route decides which faction holds which zone.

Objective kinds (campaign.objectives implements them)
    rout     defeat or drive off every enemy
    seize    a lord ends a turn on any X tile
    hold     player units stand on every X tile at the end of turn N (one X = one tile to hold)
    defend   the named NPCs (or X tiles) survive / stay unheld until turn N
    escort   the named NPCs reach the Z exit
    escape   every lord (and at least `need` units) reach the Z exit
    survive  last N turns
    capture  the boss yields (breakpoint applied to the boss only); killing it fails the objective's mercy rider
Flags
    breakpoint  enemies at <= 30% HP flee for the nearest edge; fleeing units count as routed.
                Killing a fleeing unit pushes the killer 0.02 toward Vengeance.
    fog         vision limited to 3 tiles around player units
    night       as fog, plus lit tiles (braziers, houses) show

Faction keys: see campaign.factions. "imperium" is the Dark Imperium line army.
"""
from __future__ import annotations

from dataclasses import dataclass, field

ACTS = {1: range(1, 9), 2: range(9, 20), 3: range(20, 29)}
QUADRANT_NAMES = ("Mercy+Duty", "Vengeance+Duty", "Vengeance+Devotion", "Mercy+Devotion")
SECTOR_NAMES = ("Mercy", "Mercy+Duty", "Duty", "Vengeance+Duty",
                "Vengeance", "Vengeance+Devotion", "Devotion", "Mercy+Devotion")
PAIRINGS = {
    "duty_split": ((0, 1), (2, 3)),
    "mercy_split": ((0, 3), (1, 2)),
    "even": ((0, 1), (2, 3), (4, 5), (6, 7)),
    "odd": ((1, 2), (3, 4), (5, 6), (7, 0)),
}
BIOMES = ("frontier", "riverlands", "thornwick", "crimson", "fen",
          "darkwood", "heights", "coast", "keep", "city")


@dataclass(frozen=True)
class Layout:
    id: str
    name: str
    biome: str
    size: tuple                  # (w, h) in 32 px tiles
    brief: str                   # what is on the ground; the map author works from this
    zones: tuple = ()            # named zones the variants assign to sides


@dataclass(frozen=True)
class Variant:
    layout: str
    objective: str
    brief: str
    enemy: str = "imperium"      # faction filling enemy slots outside named zones
    ally: str = ""               # faction filling ally (green) slots
    sides: tuple = ()            # ((zone, faction, "enemy"|"ally"|"neutral"), ...)
    turns: int = 0               # for survive / defend / hold
    npcs: tuple = ()             # NPC kinds for defend / escort
    flags: tuple = ()
    boss: str = ""               # named boss id (campaign.roster or factions), "" = generic captain


@dataclass(frozen=True)
class Chapter:
    number: int
    title: str
    kind: str                    # opener | wide | pinch
    pairing: str = ""            # wide chapters only
    variants: dict = field(default_factory=dict)   # route -> Variant ("*" for shared)
    crossroads: str = ""         # id of the crossroads that follows this chapter

    @property
    def act(self) -> int:
        return next(a for a, r in ACTS.items() if self.number in r)


L = Layout
V = Variant

# ═══════════════════════════════════════════════════════════════════════════
# LAYOUTS (58)
# ═══════════════════════════════════════════════════════════════════════════

LAYOUTS = {l.id: l for l in [
    # ── Act 1: the falling back, east of the Aske ──
    L("a1_mill", "Ashford Mill Race", "frontier", (20, 17),
      "Night. Ashford's flax mill on the east edge, burning. Three mill races cut the map north-south; "
      "footbridges cross each one at two points. Flax stubble fields between, drying racks as brush. "
      "Player starts in the mill yard (east), exit Z on the west edge. Imperium pickets on the bridges, "
      "more coming from the north-east."),
    L("a1_ferry", "Hesk's Ferry", "riverlands", (21, 16),
      "The Aske runs along the west third, too deep to ford; the ferry landing is a timber jetty (X) mid-west. "
      "Hesk's ferry-house and boat sheds by the jetty, willow brakes north and south, a sunken lane from the "
      "east edge to the landing. Player holds the landing; Imperium arrive from the east in waves (1, 2, 3). "
      "Ninth Span sappers visible on the far bank (neutral zone 'farbank')."
      , zones=("farbank",)),
    L("a1_tollhouse", "The Drover's Tollhouse", "frontier", (20, 17),
      "The muster road crosses the map west-east; the tollhouse (fort tile X with walls and two gates) "
      "sits where it meets a drove track running north. Stone pens for cattle near the tollhouse give cover. "
      "Low hills north-east, a hedge line south. Player enters from the south-west."),
    L("a1_presshouse", "Thornmere Press-House", "frontier", (20, 17),
      "An apple orchard on terraces stepping down north to south; the press-house (house tiles, X) at the "
      "middle terrace with its cellar door. Terrace edges are low walls passable only at steps (stairs). "
      "Villagers (n) hide in the cellar. Exit Z on the west edge, foraging party camped by the north gate."),
    L("a1_shallows", "The Lisk Shallows", "riverlands", (21, 16),
      "The Lisk crosses the map diagonally; a wide ford of shallows two tiles across, gravel bars, "
      "and a broken mill weir downstream (impassable). Reeds on the banks. The far bank has an Imperium "
      "field-surgery tent (n) left behind with its wounded. Player starts on the near (south-east) bank."),
    L("a1_hillfarm", "Pellegrin's Hill Farm", "frontier", (20, 17),
      "A hill farm on the slope of the border hills: stone byre and granary (X) at the top (north), "
      "field walls in strips down the slope, a sunken track up the middle, gorse as brush. "
      "The Unpaid hold the farm (zone 'farm'); an Imperium forage column comes up the track from the south "
      "(zone 'track'). Player enters from the west.", zones=("farm", "track")),
    L("a1_trestle", "The Lower Trestle", "riverlands", (22, 16),
      "The Aske, deep, north-south through the middle. The Lower Trestle: a long timber bridge four tiles "
      "long, two wide, the last standing crossing. On the east bank a drop-house (X) where the Ninth Span "
      "keeps the charges; on the west bank their camp (zone 'span'). Refugee carts (n) jam the east "
      "approach road. Imperium vanguard comes from the east edge (zone 'east'). Exit Z: west edge.",
      zones=("span", "east")),
    L("a1_meadows", "Aske Water-Meadows", "riverlands", (21, 17),
      "West bank of the Aske, flooded water-meadows: shallows in long strips between raised causeway paths "
      "(road), hay stacks as cover, pollard willows. A drowned chapel (ruins, X) on the one knoll. Imperium "
      "raft-landing on the east bank shallows (zone 'rafts'); Dame Voss's household camped by the chapel "
      "(zone 'household').", zones=("rafts", "household")),
    L("a1_beacon", "The Beacon at Corvel Knap", "crimson", (21, 17),
      "Open sorrel-red grassland rising to Corvel Knap, a bare hill with the warning beacon (X) on top. "
      "A stone circle half-way up gives cover. Dry stream bed east-west. Imperium light horse sweep in from "
      "the east. Player starts at the foot (south-west)."),
    L("a1_charcoal", "The Charcoal Burners' Clearing", "darkwood", (20, 18),
      "Darkwood edge. A clearing with three earth-covered charcoal clamps (rubble, smoking), the burners' "
      "huts (house), stacked cordwood as walls. Dense trees all round, two cart tracks in. Families (n) in "
      "the huts. Imperium raiders come from the north track."),
    L("a1_locks", "Brenne Locks", "riverlands", (23, 16),
      "A canal runs west-east parallel to the river Brenne (north). Two lock chambers with gates (door "
      "tiles on the water, X each) and a lock-keepers' hamlet between them. Towpath along the canal, a "
      "swing bridge. South: osier beds (brush). Exit Z south-west."),
    L("a1_granary", "The Burnt Granary at Thornwick", "thornwick", (22, 17),
      "Thornwick's outer granary: a long stone barn (walls, half roofless, X at the threshing floor), "
      "staddle-stone stacks as cover, ochre stubble fields, a water-mill race on the east. The barn is "
      "scorched on its north end (rubble). Imperium foragers hold it; Held Chairs' men camp on the "
      "south road (zone 'chairs').", zones=("chairs",)),

    # ── Act 2: the winter houses, north and coast ──
    L("a2_quarry", "Hob's Cut", "heights", (21, 18),
      "A slate quarry in three benches (cliff edges between, ramps as stairs). Snow on the top bench, spoil "
      "heaps as rubble, a crane and a cutting shed. Quarrymen (n) trapped on the lowest bench. Imperium "
      "hold the top. Road out to the south-west (Z)."),
    L("a2_peat", "Low Sallow Cuttings", "fen", (21, 18),
      "Peat cuttings: long black-water trenches in a grid with turf baulks between (narrow passable strips), "
      "peat stacks for cover, a boardwalk (bridge) across the middle. Bog on the margins. A turf-cutters' "
      "longhouse (X) north-east."),
    L("a2_snowpass", "The Saddle Below Ketter", "heights", (21, 19),
      "A high saddle between two crags (mountain), deep snow slowing everything off the cleared track. "
      "A shepherds' bothy (fort) at the saddle (X). Pine on the lower slopes. Wind-scoured rock with no "
      "snow on the east shoulder. Player comes up from the south; Z on the north edge."),
    L("a2_wreckers", "Gull Strand", "coast", (23, 18),
      "Chalk cliffs along the north, a shingle beach below with a grounded Free Cities grain ship (walls, "
      "deck as floor, X in the hold). Tidal rocks (shallows) and deep water west. Wreckers' huts on the "
      "cliff path; two cliff stairs down. Wreckers hold the beach (zone 'strand').", zones=("strand",)),
    L("a2_tithebarn", "The Tithe Barn at Oddley", "thornwick", (23, 18),
      "A walled church farm: tithe barn (X), chapel, dovecote, pond. Walls with three gates. Fields of "
      "winter kale (field) outside. Imperium tax-takers have barricaded the barn."),
    L("a2_stilts", "Stilt Houses of Merrin's Reach", "fen", (22, 19),
      "A fen village on stilts: houses joined by plank walks (bridge) over black water and reeds, one "
      "firm island with a smithy (X). Punts can't be used; only walks connect. Reed beds hide archers."),
    L("a2_shrine", "The Hanging Shrine", "darkwood", (22, 20),
      "Old growth. A shrine built into the roots of one vast fallen tree (ruins, walls along the trunk). "
      "Ex-voto rags in the branches. Mossy ground, ferns as brush, a stream. Pilgrims (n) sheltering in the "
      "shrine. Paths in from three sides."),
    L("a2_limekilns", "Lime Kilns at Scour Head", "coast", (24, 18),
      "Coastal chalk headland with a row of four lime kilns (walls, fire inside: impassable) and a quay. "
      "Chalk spoil heaps, a kiln-masters' yard (fort, X). Deep water south, cliff edge west."),
    L("a2_greystone_gate", "Greystone: the Outer Ward", "heights", (24, 19),
      "Greystone keep's outer ward on a mountain shelf. Curtain wall across the south with the main gate "
      "(door), two towers (fort). Inside: stables, smithy, training yard. The inner gate (X) to the north. "
      "Snow on the battlements. The Doorward Knights hold the inner gate (zone 'doors'); Imperium "
      "sappers mine the curtain (zone 'mine').", zones=("doors", "mine")),
    L("a2_greystone_keep", "Greystone: the Hundred Doors", "keep", (20, 17),
      "Inside the keep: a maze of short halls and many doors, each door a choke tile. Great hall in the "
      "middle (pillars), chapel north-east, kitchens west with stairs down. The Warden's chamber (X) at "
      "the top. Each Doorward knight stands on one door (zone 'doors').", zones=("doors",)),
    L("a2_spine_road", "The High Road over the Spine Shoulder", "heights", (27, 19),
      "A switchback road climbing west to east across a scree slope, a roofed toll-shelter half-way, a "
      "rope-and-plank bridge (bridge) over a gorge. Snow above the road, pine below. Imperium column "
      "descending from the east (zone 'column'); the Unpaid on the high scree (zone 'scree').",
      zones=("column", "scree")),
    L("a2_harbour", "Brighthaven Inner Harbour", "coast", (26, 21),
      "Quays around a square basin (deep water), warehouses (walls, doors), a crane, a harbour-master's "
      "house (fort, X). Moored hulls as floor tiles you can cross. Narrow lanes inland (north)."),
    L("a2_reedbeds", "The Reedbeds at Coldharbour", "fen", (25, 22),
      "Tall reed beds cut by channels; reed-cutters' stacks, an eel-trap weir (bridge). Firm ground only "
      "along two dykes. Fog. A drowned church tower (fort) as the only high point (X)."),
    L("a2_stonecircle", "The Nine Women", "crimson", (25, 23),
      "Crimson Plains: a stone circle of nine standing stones (pillars) on a low rise, barrow mounds (hill) "
      "around it, a drovers' road east-west. Open sorrel grass. Fair-folk camped by the barrows (n)."),
    L("a2_deerpark", "Lauzon's Deer Park", "darkwood", (27, 21),
      "A Held Chairs lord's walled hunting park in old wood: park pale (wall) round the edge with two gates, "
      "a hunting lodge (fort, X), a lake, rides cut through the trees. Deer pens."),
    L("a2_weir", "Mortlake Weir", "riverlands", (28, 22),
      "Stirling Bridge ground: the Lisk loops under a crag, the weir walk is the one bridge. A mill on the summit (X), "
      "a shoulder of rough pasture below it, the flat carse to the south, a ford far to the east."),
    L("a2_terraces", "The Orchard Terraces at Quenby", "thornwick", (27, 23),
      "Steep terraces of pear and quince stepping up west to east, retaining walls passable at stairs. "
      "A cider house (X) top east. Beehive bole walls. Ochre earth paths."),
    L("a2_fairground", "Drovers' Fair at Hatchmoor", "crimson", (29, 22),
      "Crimson Plains, a fairground: rows of pens (low walls), stalls (brush), a beast market ring, a "
      "fair-court booth (fort, X) where disputes are heard. Crowds (n) in the lanes."),
    L("a2_borderhills", "The Unpaid's Hills", "heights", (28, 23),
      "Bare border hills with old earthwork camps: ramparts as hills, ditches as rubble, a signal mound "
      "(X). Sheep folds, a spring. The Unpaid's last camp north-east (zone 'camp').", zones=("camp",)),

    # ── Act 3: the return to the rivers and Silvermarch ──
    # ch20 (even): (0,1) (2,3) (4,5) (6,7)
    L("a3_ford_amnesty", "Ashen Ford", "riverlands", (30, 23),
      "The Aske again, upstream of the Trestle: a ford where the Imperium rear guard waits to surrender or "
      "fight. Burnt causeway, shallows, willow scrub, a surrender tent (fort, X) on the near bank."),
    L("a3_levy_camp", "The Levy Camp at Wend", "crimson", (29, 24),
      "The crown's re-formed levies in a tented camp (houses as tents, palisade as walls) on red grass, "
      "drill ground, horse lines. Command pavilion (fort, X)."),
    L("a3_burnt_village", "What Is Left of Rush Green", "frontier", (29, 24),
      "A burnt village: shells of houses (rubble), the green with its well (X), flax fields gone to weed. "
      "The Imperium detachment that burned it is resting in the church (fort)."),
    L("a3_refuge", "The Refuge in Sallow Cuttings", "fen", (29, 24),
      "Refugee camp on peat islands with plank walks; fires, lean-tos (brush), a mission hut (fort, X). "
      "Bog and black water around."),
    # ch21 (odd): (1,2) (3,4) (5,6) (7,0)
    L("a3_crown_road", "The Crown Road at Ivelbury", "crimson", (30, 24),
      "A paved royal road with milestones, a posting inn (fort, X), hedged fields (field + hedges as "
      "brush). Low ridge north."),
    L("a3_gallows_hill", "Gallows Hill", "frontier", (29, 25),
      "A hill above a market town with an old gibbet (X) on top, a sunken lane, gorse. Town walls "
      "on the south edge with a gate."),
    L("a3_commons", "Thornwick Commons", "thornwick", (30, 24),
      "Common grazing and strip fields round Thornwick's water-mills; a moot oak (X) where the commons "
      "court sits. Mill race, granary, ochre lanes."),
    L("a3_hospice", "The Hospice of the Open Door", "keep", (20, 17),
      "A hospice cloister: wards round a garden, a chapel, a gatehouse that is never shut (door, X). "
      "Infirmary beds as floor; herb garden as field."),
    # ch22 (even)
    L("a3_lockgates", "Silvermarch Sluices", "riverlands", (33, 24),
      "The sluice gates that hold the Brenne back from Silvermarch's lower town: three gates (X) on a "
      "masonry dam, gate-winch houses, deep water above, shallows below."),
    L("a3_armoury", "The Royal Armoury Yard", "city", (30, 26),
      "Silvermarch outer town: the armoury (walls, doors), proving yard, forges, a covered gallery. "
      "Armoury door (X)."),
    L("a3_tanneries", "The Tanneries Below the Wall", "city", (32, 24),
      "Silvermarch's tanning pits (shallows), drying lofts, narrow lanes under the town wall, a postern "
      "gate (door, X)."),
    L("a3_almsquarter", "The Alms Quarter", "city", (30, 26),
      "Crowded lanes, almshouses round small courts, a soup kitchen (X), a market cross. Many doors."),
    # ch23-25 pinch
    L("a3_confluence", "Where the Three Rivers Meet", "riverlands", (33, 25),
      "Silvermarch's approaches: the Aske, the Lisk and the Brenne meet in one wide basin. Three bridges "
      "into the town, islands with boat yards, the water-gate (X). Each bridge is a zone.",
      zones=("aske_bridge", "lisk_bridge", "brenne_bridge")),
    L("a3_cathedral", "The Grand Cathedral", "city", (33, 27),
      "The cathedral close: nave with pillars, transepts, the chapter house where the Naming Office keeps "
      "its register (X), cloister garden, bell tower (fort). Doors everywhere. The register-keepers "
      "(zone 'register') and the regent's guard (zone 'guard').", zones=("register", "guard")),
    L("a3_tower_stair", "The Silver Tower Stair", "city", (19, 17),
      "Spiral of courts climbing the Silver Tower's hill: terraces joined by stairs, gate at each level, "
      "the tower door (X) at the top north. Each level is a zone.", zones=("lower", "middle", "upper")),
    # ch26 (odd)
    L("a3_treaty_field", "The Treaty Field", "crimson", (35, 29),
      "Open red grass between two armies' lines; a parley table under an awning (X), the Imperium lines "
      "east, ditches and stakes."),
    L("a3_tribunal", "The Tribunal at Moot Hall", "city", (34, 29),
      "Silvermarch's moot hall and its square: dock and benches inside (floor, pillars), the square full "
      "of crowd barriers (walls), cells below (stairs). The judge's seat (X)."),
    L("a3_landgrant", "The Partition of Corvel", "crimson", (35, 29),
      "Masada ground: the manor the Unpaid mean to take (fort, X) on a mesa behind two bands of cliff, up a snake path "
      "or the cart road from the orchard terrace. Below, a dry wadi, the fishpond and the estate's open-field strips."),
    L("a3_sanctuary", "Sanctuary at St Avel's", "keep", (20, 16),
      "A church sanctuary: the sanctuary ring (marked flagstones), nave, refugee pallets, the sanctuary "
      "knocker door (X)."),
    # ch27 (even)
    L("a3_surrender_roll", "The Surrender Roll", "city", (20, 17),
      "The Naming Office's annex: long reading room (floor, pillars), cases of registers, a courtyard where "
      "the surrendered give their names (X)."),
    L("a3_purge", "The Old Regent's Purge", "city", (36, 29),
      "Silvermarch's palace quarter: courtier houses, a privy garden, the regent's chancery (X). "
      "Many locked doors."),
    L("a3_spine_burning", "Fires on the Spine", "heights", (37, 29),
      "The Imperium's supply road over the Spine, the army's own counter-raid: three timber bridges over "
      "gorges (X each), a supply depot (fort), snow, pine."),
    L("a3_commune", "The Free Commons of Silvermarch", "city", (36, 29),
      "Barricaded lanes of the lower town where the people's councils sit; a guildhall (X) with the commons' "
      "bell, barricades (walls) with gaps."),
    # ch28 finales (odd): (1,2) (3,4) (5,6) (7,0)
    L("a3_f_throne", "The Silver Tower", "keep", (22, 18),
      "Throne hall of the Silver Tower: pillared hall, galleries, the throne dais (X), the regent's guard. "
      "Side chapels, a treasury, the tower stair."),
    L("a3_f_spine_gate", "The Spine Gate", "heights", (38, 30),
      "The Imperium's fortified pass through the Spine: a great gate in a wall across the pass, bridges "
      "over the gorge (X), snowfields, the Imperium general's camp beyond."),
    L("a3_f_council", "The Commons Council", "crimson", (37, 30),
      "Crimson Plains below Silvermarch: the people's council and the Unpaid camp facing the Held Chairs' "
      "host; earth banks, a mill, the council's open-air seats (X)."),
    L("a3_f_register", "The Open Register", "city", (22, 18),
      "The Naming Office's great register hall and the doors around it: tall stacks, reading galleries, "
      "the register book on its lectern (X), the Doorward knights at the doors."),
]}

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTERS (28)
# ═══════════════════════════════════════════════════════════════════════════

def _wide(number, title, pairing, by_route, crossroads=""):
    return Chapter(number, title, "wide", pairing, dict(by_route), crossroads)


def _pinch(number, title, by_route, crossroads=""):
    return Chapter(number, title, "pinch", "", dict(by_route), crossroads)


CHAPTERS = [
    # ── Act 1 ─────────────────────────────────────────────────────────────
    Chapter(1, "Ashford Burns", "opener", variants={"*": V(
        "a1_mill", "escape", "Get every lord out of the mill yard and off the west edge.",
        flags=("night",))}),
    Chapter(2, "Hesk's Ferry", "opener", variants={"*": V(
        "a1_ferry", "defend", "Hold the jetty until the last ferry crossing (turn 7).", turns=7,
        sides=(("farbank", "ninth_span", "neutral"),))}, crossroads="c1_wounded"),
    _wide(3, "The Muster Road", "duty_split", {
        0: V("a1_tollhouse", "seize", "Take the tollhouse; let the outriders run.", flags=("breakpoint",)),
        1: V("a1_tollhouse", "rout", "Take the tollhouse and leave none to report the road."),
        2: V("a1_presshouse", "rout", "Fall on the foragers before they reach the cellar.",
             ally="villagers"),
        3: V("a1_presshouse", "escort", "Bring the press-house families to the west lane.",
             npcs=("villager",) * 4),
    }),
    _wide(4, "Left Behind", "mercy_split", {
        0: V("a1_shallows", "escort", "Get the crown's courier across the Lisk with the muster orders.",
             npcs=("courier",), flags=("breakpoint",)),
        3: V("a1_shallows", "defend", "Keep the Imperium wounded you carried over alive until their own surgeons come for them.",
             npcs=("wounded",) * 3, turns=6, enemy="unpaid", flags=("breakpoint",)),
        1: V("a1_hillfarm", "seize", "Take the hill granary for the muster.", enemy="unpaid",
             sides=(("track", "imperium", "enemy"),)),
        2: V("a1_hillfarm", "rout", "Fight beside the Unpaid against the forage column.",
             sides=(("farm", "unpaid", "ally"), ("track", "imperium", "enemy"))),
    }, crossroads="c2_ledger"),
    _pinch(5, "The Lower Trestle", {
        0: V("a1_trestle", "defend", "The Span holds the charges until you are across: keep the bridgehead "
             "for 8 turns.", turns=8, sides=(("span", "ninth_span", "ally"), ("east", "imperium", "enemy"))),
        1: V("a1_trestle", "seize", "Take the drop-house before the Span fires it.",
             sides=(("span", "ninth_span", "enemy"), ("east", "imperium", "enemy"))),
        2: V("a1_trestle", "escape", "Cross under fire from both banks.",
             sides=(("span", "ninth_span", "enemy"), ("east", "imperium", "enemy"))),
        3: V("a1_trestle", "escort", "Get the refugee carts over before the drop.", npcs=("cart",) * 3,
             sides=(("span", "ninth_span", "neutral"), ("east", "imperium", "enemy"))),
    }),
    _pinch(6, "Water-Meadows", {
        0: V("a1_meadows", "rout", "Drive the raft landing back with Dame Voss's household.",
             sides=(("household", "held_chairs", "ally"), ("rafts", "imperium", "enemy")),
             flags=("breakpoint",)),
        1: V("a1_meadows", "rout", "Break the raft landing; Voss's men fight beside you.",
             sides=(("household", "held_chairs", "ally"), ("rafts", "imperium", "enemy"))),
        2: V("a1_meadows", "seize", "Voss wants your lords as hostages. Take the chapel knoll.",
             sides=(("household", "held_chairs", "enemy"), ("rafts", "imperium", "enemy"))),
        3: V("a1_meadows", "survive", "Caught between Voss and the rafts: hold the causeways 7 turns.",
             turns=7, sides=(("household", "held_chairs", "enemy"), ("rafts", "imperium", "enemy"))),
    }, crossroads="c3_hostages"),
    _wide(7, "Signals", "duty_split", {
        0: V("a1_beacon", "seize", "Light the beacon so the levies muster.", flags=("breakpoint",)),
        1: V("a1_beacon", "rout", "Light the beacon and ride the light horse down."),
        2: V("a1_charcoal", "rout", "Ambush the raiders in the clearing.", flags=("fog",), ally="villagers"),
        3: V("a1_charcoal", "escort", "Lead the burners' families out by the south track.",
             npcs=("villager",) * 4, flags=("fog",)),
    }),
    _wide(8, "Granary and Lock", "mercy_split", {
        0: V("a1_locks", "hold", "Hold both lock gates for the crown's barges until turn 6.", turns=6,
             flags=("breakpoint",)),
        3: V("a1_locks", "escape", "Take the lock-keepers out before the Imperium floods the cut.",
             npcs=("villager",) * 3, flags=("breakpoint",)),
        1: V("a1_granary", "seize", "Retake the threshing floor for the crown.",
             sides=(("chairs", "held_chairs", "neutral"),)),
        2: V("a1_granary", "rout", "The Held Chairs sold the granary. Rout them with the foragers.",
             sides=(("chairs", "held_chairs", "enemy"),)),
    }, crossroads="c4_winter"),

    # ── Act 2 ─────────────────────────────────────────────────────────────
    _wide(9, "Cut Off", "duty_split", {
        0: V("a2_quarry", "escort", "Bring the quarrymen out along the road.", npcs=("worker",) * 3,
             flags=("breakpoint",)),
        1: V("a2_quarry", "rout", "Clear the quarry benches."),
        2: V("a2_peat", "rout", "Hunt the cutters' tormentors through the trenches.", ally="villagers"),
        3: V("a2_peat", "defend", "Keep the longhouse unburnt 7 turns.", turns=7, flags=("breakpoint",)),
    }),
    _wide(10, "Hard Country", "mercy_split", {
        0: V("a2_snowpass", "escape", "Cross the saddle with orders for Greystone.", flags=("breakpoint",)),
        3: V("a2_snowpass", "defend", "Shelter the snowbound shepherds in the bothy for 6 turns.",
             npcs=("villager",) * 2, turns=6, flags=("breakpoint",)),
        1: V("a2_wreckers", "seize", "Take the grain ship's hold for the army.", enemy="wreckers",
             sides=(("strand", "wreckers", "enemy"),)),
        2: V("a2_wreckers", "rout", "The wreckers are starving fen-folk. Drive off the Imperium buyers "
             "with them.", sides=(("strand", "wreckers", "ally"),)),
    }, crossroads="c5_grain"),
    _wide(11, "Tithes", "duty_split", {
        0: V("a2_tithebarn", "seize", "Take the tithe barn back for the crown's ledger.",
             flags=("breakpoint",)),
        1: V("a2_tithebarn", "rout", "Rout the tax-takers."),
        2: V("a2_stilts", "rout", "The Reach's smith sold your scouts. Burn him out.", ally="villagers"),
        3: V("a2_stilts", "defend", "Protect the Reach's smith, hiding on the west islet, from Imperium reprisal for 6 turns.",
             npcs=("worker",), turns=6),
    }),
    _wide(12, "Fire and Lime", "mercy_split", {
        0: V("a2_shrine", "escort", "Lead the pilgrims to the Greystone road.", npcs=("pilgrim",) * 3,
             flags=("breakpoint", "fog")),
        3: V("a2_shrine", "defend", "Keep the shrine standing; pilgrims stay inside.", npcs=("pilgrim",) * 3,
             turns=7, flags=("breakpoint", "fog")),
        1: V("a2_limekilns", "seize", "Seize the kiln yard for Greystone's mortar."),
        2: V("a2_limekilns", "rout", "The kiln-masters burned prisoners in the kilns. No quarter."),
    }, crossroads="c6_doors"),
    _pinch(13, "Greystone: the Outer Ward", {
        0: V("a2_greystone_gate", "defend", "The Doorward hold the inner gate; stop the sappers for 8 turns.",
             turns=8, sides=(("doors", "doorward", "ally"), ("mine", "imperium", "enemy"))),
        1: V("a2_greystone_gate", "seize", "The Doorward will not open. Take the inner gate.",
             sides=(("doors", "doorward", "enemy"), ("mine", "imperium", "enemy"))),
        2: V("a2_greystone_gate", "rout", "Throw the sappers off the curtain; the Doorward watch.",
             sides=(("doors", "doorward", "neutral"), ("mine", "imperium", "enemy"))),
        3: V("a2_greystone_gate", "escort", "Bring the ward's families to the inner gate; the Doorward "
             "open for them.", npcs=("villager",) * 4,
             sides=(("doors", "doorward", "ally"), ("mine", "imperium", "enemy"))),
    }),
    _pinch(14, "Greystone: the Hundred Doors", {
        0: V("a2_greystone_keep", "seize", "Reach the Warden's chamber with the Doorward's leave.",
             sides=(("doors", "doorward", "neutral"),), enemy="imperium", flags=("breakpoint",)),
        1: V("a2_greystone_keep", "capture", "Take the Warden alive; the knights bar every door.",
             sides=(("doors", "doorward", "enemy"),), boss="ludmila_orlak"),
        2: V("a2_greystone_keep", "rout", "Imperium infiltrators in the keep; the knights fight beside you.",
             sides=(("doors", "doorward", "ally"),)),
        3: V("a2_greystone_keep", "defend", "Hold the south rooms where the keep's servants hide for 7 turns.",
             npcs=("villager",) * 3, turns=7, sides=(("doors", "doorward", "ally"),)),
    }, crossroads="c7_warden"),
    _pinch(15, "Over the Shoulder", {
        0: V("a2_spine_road", "escape", "Get over the gorge bridge before the column reaches it.",
             sides=(("column", "imperium", "enemy"), ("scree", "unpaid", "neutral"))),
        1: V("a2_spine_road", "rout", "Break the column on the switchbacks.",
             sides=(("column", "imperium", "enemy"), ("scree", "unpaid", "enemy"))),
        2: V("a2_spine_road", "rout", "The Unpaid roll stones on the column; finish it.",
             sides=(("column", "imperium", "enemy"), ("scree", "unpaid", "ally"))),
        3: V("a2_spine_road", "escort", "Bring the travellers sheltering below the toll-house over the bridge.",
             npcs=("villager",) * 3, sides=(("column", "imperium", "enemy"), ("scree", "unpaid", "ally"))),
    }, crossroads="c8_shoulder"),
    _wide(16, "Harbour and Reed", "duty_split", {
        0: V("a2_harbour", "seize", "Take the harbour-master's house; the Free Cities will treat.",
             enemy="free_cities", flags=("breakpoint",)),
        1: V("a2_harbour", "rout", "Clear the Imperium agents off the quays.", ally="free_cities"),
        2: V("a2_reedbeds", "rout", "Hunt the Imperium patrols in the reeds.", flags=("fog",)),
        3: V("a2_reedbeds", "hold", "Hold the drowned tower until the eel-men's boats come (turn 7).",
             turns=7, flags=("fog", "breakpoint")),
    }),
    _wide(17, "The Old Places", "mercy_split", {
        0: V("a2_stonecircle", "seize", "Raise the crown's standard in the circle; let the Chairs' men go.",
             enemy="held_chairs", flags=("breakpoint",)),
        3: V("a2_stonecircle", "defend", "Shield the fair-folk at the barrows for 6 turns.",
             npcs=("villager",) * 3, turns=6, enemy="held_chairs", flags=("breakpoint",)),
        1: V("a2_deerpark", "capture", "Take Sir Emeric Lauzon in his own lodge.", enemy="held_chairs",
             boss="emeric_lauzon"),
        2: V("a2_deerpark", "rout", "Break the pale and the Chairs' hunt.", enemy="held_chairs"),
    }, crossroads="c9_lauzon"),
    _wide(18, "Water and Wood", "duty_split", {
        0: V("a2_weir", "hold", "Hold the weir walk and the mill until turn 8.", turns=8,
             flags=("breakpoint",)),
        1: V("a2_weir", "rout", "Destroy the Imperium bridging party at the weir."),
        2: V("a2_terraces", "rout", "Clear the terraces of the Chairs' bailiffs.", enemy="held_chairs"),
        3: V("a2_terraces", "escort", "Bring the Quenby families from the ford out past the terraces.", npcs=("villager",) * 4,
             enemy="held_chairs"),
    }),
    _wide(19, "The Fair and the Hills", "mercy_split", {
        0: V("a2_fairground", "seize", "Bring the fair-court to the crown's peace.", enemy="unpaid",
             flags=("breakpoint",)),
        3: V("a2_fairground", "defend", "Keep the crowd safe while the Unpaid and Chairs fight it out.",
             npcs=("villager",) * 4, turns=7, enemy="held_chairs",
             flags=("breakpoint",)),
        1: V("a2_borderhills", "rout", "End the Unpaid's camp.", enemy="unpaid",
             sides=(("camp", "unpaid", "enemy"),)),
        2: V("a2_borderhills", "seize", "Take the signal mound with the Unpaid; the Imperium hold it.",
             sides=(("camp", "unpaid", "ally"),)),
    }, crossroads="c10_return"),

    # ── Act 3 ─────────────────────────────────────────────────────────────
    _wide(20, "The Return", "even", {
        0: V("a3_ford_amnesty", "seize", "Reach the surrender tent; let any who run go.", flags=("breakpoint",)),
        1: V("a3_ford_amnesty", "capture", "Take the rear guard's colonel alive for the crown's court."),
        2: V("a3_levy_camp", "rout", "Clear Imperium raiders out of the levy camp.", ally="crown"),
        3: V("a3_levy_camp", "rout", "Purge the camp of the Chairs' turncoats.", enemy="held_chairs"),
        4: V("a3_burnt_village", "rout", "Kill the detachment that burned Rush Green."),
        5: V("a3_burnt_village", "rout", "Give the village's survivors the detachment.", ally="villagers"),
        6: V("a3_refuge", "defend", "Keep the refuge standing 7 turns.", npcs=("villager",) * 4, turns=7),
        7: V("a3_refuge", "escort", "Lead the refuge out across the walks.", npcs=("villager",) * 4,
             flags=("breakpoint",)),
    }, crossroads="c11_surrender"),
    _wide(21, "Roads to Silvermarch", "odd", {
        1: V("a3_crown_road", "seize", "Take the posting inn under the crown's flag.", flags=("breakpoint",)),
        2: V("a3_crown_road", "rout", "Clear the crown road."),
        3: V("a3_gallows_hill", "capture", "Bring the collaborator magistrate to the gibbet's court.",
             enemy="held_chairs"),
        4: V("a3_gallows_hill", "rout", "Hang the road with the Imperium's own officers."),
        5: V("a3_commons", "rout", "Throw the Chairs' bailiffs off the commons.", enemy="held_chairs",
             ally="unpaid"),
        6: V("a3_commons", "defend", "Hold the moot oak while the commons court sits.", turns=7,
             enemy="held_chairs"),
        7: V("a3_hospice", "defend", "Keep the open door open 7 turns.", turns=7, npcs=("wounded",) * 3,
             flags=("breakpoint",)),
        0: V("a3_hospice", "escort", "Carry the Imperium wounded in the hospice's west ward to their own lines.",
             npcs=("wounded",) * 3, flags=("breakpoint",)),
    }),
    _wide(22, "Below the Walls", "even", {
        0: V("a3_lockgates", "hold", "Hold all three sluice gates shut until turn 8.", turns=8,
             flags=("breakpoint",)),
        1: V("a3_lockgates", "seize", "Take the winch house for the crown."),
        2: V("a3_armoury", "seize", "Secure the Royal Armoury for the crown."),
        3: V("a3_armoury", "rout", "Arm the levies over the guard's bodies."),
        4: V("a3_tanneries", "rout", "Through the tanneries and the postern, no prisoners."),
        5: V("a3_tanneries", "seize", "Open the postern for the tanners' rising.", ally="villagers"),
        6: V("a3_almsquarter", "defend", "Hold the soup kitchen 7 turns.", turns=7, npcs=("villager",) * 3),
        7: V("a3_almsquarter", "escort", "Lead the alms-folk out of the quarter before the assault.",
             npcs=("villager",) * 4, flags=("breakpoint",)),
    }, crossroads="c12_walls"),
    Chapter(23, "Where the Three Rivers Meet", "pinch", variants={s: V(
        "a3_confluence", obj, brief, sides=sides, flags=fl, turns=t,
        npcs=("villager",) * 3 if obj in ("escort", "defend") else ())
        for s, (obj, brief, sides, fl, t) in {
            0: ("seize", "Take the water-gate; the bridges' garrisons may yield.",
                (("aske_bridge", "imperium", "enemy"), ("lisk_bridge", "crown", "ally"),
                 ("brenne_bridge", "naming_office", "neutral")), ("breakpoint",), 0),
            1: ("seize", "Take the water-gate with the crown's levies on the Lisk bridge.",
                (("aske_bridge", "imperium", "enemy"), ("lisk_bridge", "crown", "ally"),
                 ("brenne_bridge", "imperium", "enemy")), ("breakpoint",), 0),
            2: ("rout", "Break every bridge garrison.",
                (("aske_bridge", "imperium", "enemy"), ("lisk_bridge", "crown", "ally"),
                 ("brenne_bridge", "imperium", "enemy")), (), 0),
            3: ("rout", "Break the garrisons and the Chairs who opened the Brenne bridge.",
                (("aske_bridge", "imperium", "enemy"), ("lisk_bridge", "crown", "ally"),
                 ("brenne_bridge", "held_chairs", "enemy")), (), 0),
            4: ("rout", "Storm all three bridges.",
                (("aske_bridge", "imperium", "enemy"), ("lisk_bridge", "held_chairs", "enemy"),
                 ("brenne_bridge", "imperium", "enemy")), (), 0),
            5: ("hold", "Hold the water-gate with the Unpaid until turn 10.",
                (("aske_bridge", "imperium", "enemy"), ("lisk_bridge", "held_chairs", "enemy"),
                 ("brenne_bridge", "unpaid", "ally")), (), 10),
            6: ("defend", "Keep the boat-yard people who fled to the south bank alive 8 turns.",
                (("aske_bridge", "imperium", "enemy"), ("lisk_bridge", "held_chairs", "enemy"),
                 ("brenne_bridge", "unpaid", "ally")), (), 8),
            7: ("escort", "Bring the island families, stranded on the south bank, through the water-gate.",
                (("aske_bridge", "imperium", "enemy"), ("lisk_bridge", "crown", "neutral"),
                 ("brenne_bridge", "naming_office", "ally")), ("breakpoint",), 0),
        }.items()}, crossroads="c13_rivers"),
    Chapter(24, "The Grand Cathedral", "pinch", variants={s: V(
        "a3_cathedral", obj, brief, sides=sides, flags=fl, turns=t, npcs=npcs)
        for s, (obj, brief, sides, fl, t, npcs) in {
            0: ("defend", "Keep the register-keepers alive while the regent's guard comes for the book.",
                (("register", "naming_office", "ally"), ("guard", "imperium", "enemy")), ("breakpoint",), 7,
                ("clerk",) * 3),
            1: ("seize", "Seize the chapter house in the crown's name.",
                (("register", "naming_office", "neutral"), ("guard", "imperium", "enemy")), ("breakpoint",), 0,
                ()),
            2: ("rout", "Break the regent's guard in the nave.",
                (("register", "naming_office", "neutral"), ("guard", "imperium", "enemy")), (), 0, ()),
            3: ("seize", "Take the register: its names are evidence.",
                (("register", "naming_office", "enemy"), ("guard", "imperium", "enemy")), (), 0, ()),
            4: ("rout", "No sanctuary: clear the cathedral.",
                (("register", "naming_office", "enemy"), ("guard", "imperium", "enemy")), (), 0, ()),
            5: ("rout", "Drive the guard out; the people take the close.",
                (("register", "naming_office", "neutral"), ("guard", "imperium", "enemy")), (), 0, ()),
            6: ("defend", "Hold the close for the townsfolk sheltering in the nave.",
                (("register", "naming_office", "ally"), ("guard", "imperium", "enemy")), (), 7,
                ("villager",) * 4),
            7: ("escort", "Bring the register and its keepers out through the cloister.",
                (("register", "naming_office", "ally"), ("guard", "imperium", "enemy")), ("breakpoint",), 0,
                ("clerk",) * 3),
        }.items()}, crossroads="c14_cathedral"),
    Chapter(25, "The Silver Tower Stair", "pinch", variants={s: V(
        "a3_tower_stair", obj, brief, sides=sides, flags=fl)
        for s, (obj, brief, sides, fl) in {
            0: ("seize", "Climb to the tower door; offer every level terms.",
                (("lower", "imperium", "enemy"), ("middle", "imperium", "enemy"), ("upper", "imperium", "enemy")),
                ("breakpoint",)),
            1: ("seize", "Climb with the crown's levies.",
                (("lower", "crown", "ally"), ("middle", "imperium", "enemy"), ("upper", "imperium", "enemy")),
                ("breakpoint",)),
            2: ("seize", "Take the tower door for the crown.",
                (("lower", "crown", "ally"), ("middle", "imperium", "enemy"), ("upper", "imperium", "enemy")), ()),
            3: ("rout", "Clear every court of the regent's men.",
                (("lower", "held_chairs", "ally"), ("middle", "imperium", "enemy"), ("upper", "imperium", "enemy")),
                ()),
            4: ("rout", "Climb over them.",
                (("lower", "imperium", "enemy"), ("middle", "held_chairs", "enemy"), ("upper", "imperium", "enemy")),
                ()),
            5: ("seize", "Take the tower door with the Unpaid at your back.",
                (("lower", "unpaid", "ally"), ("middle", "held_chairs", "enemy"), ("upper", "imperium", "enemy")),
                ()),
            6: ("seize", "The people want the tower open. Open it.",
                (("lower", "unpaid", "ally"), ("middle", "imperium", "enemy"), ("upper", "imperium", "enemy")),
                ("breakpoint",)),
            7: ("seize", "Reach the door before the regent burns the lower courts' houses.",
                (("lower", "doorward", "ally"), ("middle", "imperium", "enemy"), ("upper", "imperium", "enemy")),
                ("breakpoint",)),
        }.items()}, crossroads="c15_tower"),
    _wide(26, "Terms", "odd", {
        1: V("a3_treaty_field", "defend", "Keep the parley table standing until the terms are signed (7 turns).",
             turns=7, npcs=("envoy",), flags=("breakpoint",)),
        2: V("a3_treaty_field", "rout", "The Imperium broke the parley. Break their line."),
        3: V("a3_tribunal", "capture", "Bring the regent's chancellor to the dock alive.", boss="chancellor"),
        4: V("a3_tribunal", "rout", "The tribunal ends in the square."),
        5: V("a3_landgrant", "seize", "Take the manor for the Unpaid's grant.", enemy="held_chairs",
             ally="unpaid"),
        6: V("a3_landgrant", "defend", "Keep the surveyors alive while the commons draw the bounds.",
             enemy="held_chairs", npcs=("clerk",) * 2, turns=7),
        7: V("a3_sanctuary", "defend", "No one is taken out of sanctuary: hold 8 turns.", turns=8,
             npcs=("villager",) * 4, flags=("breakpoint",)),
        0: V("a3_sanctuary", "escort", "Bring the sanctuary's Imperium deserters to the Naming Office.",
             npcs=("deserter",) * 3, flags=("breakpoint",)),
    }),
    _wide(27, "Accounts", "even", {
        0: V("a3_surrender_roll", "defend", "Protect the clerks taking the names of the surrendered in the reading room (7 turns).",
             npcs=("clerk",) * 3, turns=7, flags=("breakpoint",)),
        1: V("a3_surrender_roll", "seize", "Bring the surrender roll under the crown's seal.",
             flags=("breakpoint",)),
        2: V("a3_purge", "seize", "Take the chancery and its seals for the crown."),
        3: V("a3_purge", "rout", "Purge the regent's household."),
        4: V("a3_spine_burning", "hold", "Hold all three bridges until the fires take (turn 7).", turns=7),
        5: V("a3_spine_burning", "rout", "Destroy the depot and its guard with the Unpaid.", ally="unpaid"),
        6: V("a3_commune", "defend", "Hold the guildhall bell for the councils, 7 turns.", turns=7,
             enemy="held_chairs"),
        7: V("a3_commune", "escort", "Bring the council's children out past the barricades.",
             npcs=("villager",) * 4, enemy="held_chairs", flags=("breakpoint",)),
    }),
    _wide(28, "The Last Account", "odd", {
        1: V("a3_f_throne", "seize", "Reach the throne dais and sign the surrender terms on it.",
             flags=("breakpoint",), boss="regent"),
        2: V("a3_f_throne", "rout", "Restore the throne as it was: no regent, no guard.", boss="regent"),
        3: V("a3_f_spine_gate", "capture", "Take the Imperium general alive for the crown's tribunal.",
             boss="imperium_general"),
        4: V("a3_f_spine_gate", "hold", "Hold the gorge bridges until they are cut (turn 10).", turns=10,
             boss="imperium_general"),
        5: V("a3_f_council", "rout", "Break the Held Chairs' host.", enemy="held_chairs", ally="unpaid",
             boss="perpetua_voss"),
        6: V("a3_f_council", "defend", "Keep the council's seats held 8 turns.", enemy="held_chairs",
             turns=8, boss="perpetua_voss"),
        7: V("a3_f_register", "defend", "Hold the doors of the register hall 8 turns.", turns=8,
             ally="doorward", boss="regent"),
        0: V("a3_f_register", "escort", "Carry the register book to the steps for both armies to read.",
             npcs=("clerk",), ally="doorward", flags=("breakpoint",), boss="regent"),
    }),
]

ENDINGS = {
    0: ("One Book", "Both armies' dead written in the Naming Office's register, the Imperium's soldiers "
        "walking home past the names of the people they fought."),
    1: ("The Terms on the Throne", "The crown restored under a law of surrender; the army becomes the "
        "garrison of its own treaty."),
    2: ("As It Was", "The old order back to the last chair, and the army disbanded into it."),
    3: ("The Crown's Tribunal", "Imperium officers tried and hanged by law; the army made the crown's "
        "hand."),
    4: ("Fires on the Spine", "The army carries the war over the mountains and does to the Imperium's "
        "roads what the Ninth Span did to its own."),
    5: ("The Partition", "The beaten's land taken and handed to the Unpaid and the dispossessed; no crown "
        "over it."),
    6: ("The Commons", "The crown set aside and the councils left sitting; the army goes home to them."),
    7: ("The Open Door", "The war left unended, its victims sheltered on both sides of every door the army "
        "holds."),
}


# ═══════════════════════════════════════════════════════════════════════════
# QUERIES
# ═══════════════════════════════════════════════════════════════════════════

def chapter(number: int) -> Chapter:
    return CHAPTERS[number - 1]


def route_key(number: int, quadrant: int, sector: int):
    """The key a chapter's variants are stored under, for this army position."""
    ch = chapter(number)
    if ch.kind == "opener":
        return "*"
    return sector if ch.act == 3 else quadrant


def variant_for(number: int, quadrant: int, sector: int) -> Variant:
    return chapter(number).variants[route_key(number, quadrant, sector)]


def layouts_used_by(number: int) -> set:
    return {v.layout for v in chapter(number).variants.values()}


def check_atlas() -> list[str]:
    """Structural checks against the agreed shape. Empty list = consistent."""
    errs = []
    if len(CHAPTERS) != 28:
        errs.append(f"{len(CHAPTERS)} chapters, need 28")
    for i, ch in enumerate(CHAPTERS, 1):
        if ch.number != i:
            errs.append(f"chapter {i} numbered {ch.number}")
    shape = {1: ["opener"] * 2 + ["wide"] * 2 + ["pinch"] * 2 + ["wide"] * 2,
             2: ["wide"] * 4 + ["pinch"] * 3 + ["wide"] * 4,
             3: ["wide"] * 3 + ["pinch"] * 3 + ["wide"] * 3}
    for act, kinds in shape.items():
        got = [chapter(n).kind for n in ACTS[act]]
        if got != kinds:
            errs.append(f"act {act} shape {got}")
    for ch in CHAPTERS:
        routes = range(8) if ch.act == 3 else range(4)
        if ch.kind == "opener":
            if set(ch.variants) != {"*"}:
                errs.append(f"ch{ch.number}: opener needs one shared variant")
            continue
        if set(ch.variants) != set(routes):
            errs.append(f"ch{ch.number}: routes {sorted(ch.variants)}")
            continue
        if ch.kind == "pinch":
            if len(layouts_used_by(ch.number)) != 1:
                errs.append(f"ch{ch.number}: pinch uses several layouts")
        else:
            for pair in PAIRINGS[ch.pairing]:
                lays = {ch.variants[r].layout for r in pair}
                if len(lays) != 1:
                    errs.append(f"ch{ch.number}: pair {pair} split over {lays}")
            if len(layouts_used_by(ch.number)) != len(PAIRINGS[ch.pairing]):
                errs.append(f"ch{ch.number}: layout count")
        for r, v in ch.variants.items():
            lay = LAYOUTS.get(v.layout)
            if lay is None:
                errs.append(f"ch{ch.number} r{r}: unknown layout {v.layout}")
                continue
            for zone, _fac, _role in v.sides:
                if zone not in lay.zones:
                    errs.append(f"ch{ch.number} r{r}: zone {zone} not on {v.layout}")
            if v.objective in ("survive", "defend", "hold") and not v.turns:
                errs.append(f"ch{ch.number} r{r}: {v.objective} needs turns")
            if v.objective == "escort" and not v.npcs:
                errs.append(f"ch{ch.number} r{r}: escort needs npcs")
    used = [v.layout for ch in CHAPTERS for v in ch.variants.values()]
    unused = set(LAYOUTS) - set(used)
    if unused:
        errs.append(f"unused layouts: {sorted(unused)}")
    if len(LAYOUTS) != 58:
        errs.append(f"{len(LAYOUTS)} layouts, design says about 58")
    # One layout per chapter slot: no layout appears in two chapters, so the
    # at-most-2-reused-maps rule holds on every path.
    seen = {}
    for ch in CHAPTERS:
        for lay in layouts_used_by(ch.number):
            if lay in seen and seen[lay] != ch.number:
                errs.append(f"{lay} used in ch{seen[lay]} and ch{ch.number}")
            seen[lay] = ch.number
    return errs


if __name__ == "__main__":
    problems = check_atlas()
    print("\n".join(problems) if problems else f"atlas ok: {len(CHAPTERS)} chapters, {len(LAYOUTS)} layouts")
