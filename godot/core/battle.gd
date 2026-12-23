extends RefCounted
## One battle: setup from the campaign, movement, combat, objectives, the computer's play. No drawing.
## A port of python/campaign/battle.py with combat.py, units.py and enemy_ai.py; tests/parity_test.gd replays
## games recorded there and compares every phase.

const DB = preload("res://core/db.gd")
const Dice = preload("res://core/dice.gd")
const Unit = preload("res://core/unit.gd")
const DIRS := [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1), Vector2i(0, 1)]
const STATS := ["strength", "magic", "skill", "speed", "luck", "defence", "resistance"]
const BREAK_AT := 0.30
const FIRST_UID := {"enemy": 1000, "ally": 2000, "npc": 3000, "neutral": 4000}
const BEHAVIOR := {"h": "support", "g": "defensive", "B": "defensive", "k": "aggressive"}
const HEALERS := ["cleric", "sage", "paladin", "chaplain", "savant", "templar"]
const NO_SUPPORT := [0, 0, 0, 0, 0]       # hit, avoid, crit avoid, damage, damage reduction

var st                                     # core/state.gd
var n := 1
var ch := {}
var v := {}                                # the chapter's variant for this route
var lay := {}                              # its map layout
var w := 0
var h := 0
var foot := PackedInt32Array()
var mount := PackedInt32Array()
var place := Dice.new()                    # who stands where
var dice := Dice.new()                     # every roll in combat
var sides := {"player": [], "enemy": [], "ally": [], "npc": [], "neutral": []}
var next_uid := FIRST_UID.duplicate()
var boss = null
var turn := 1
var result := ""                           # "", "win" or "lose"
var reason := ""
var objective := ""
var captured := false
var killed := {}
var fled := {}
var flee_kills := {}
var boss_killer := ""
var talked: Array = []
var provoked: Array = []
var points := {}                           # "a|b" -> support points earned here
var struck := {}                           # enemy uid -> who has hit it this phase
var goals: Array = []                      # the marked ground
var exits: Array = []
var waves := {}                            # turn -> [[x, y, role], ...]
var news: Array = []                       # lines for the screen: level-ups, arrivals
var plunder := 0                           # gold taken by skills in this battle, paid if it is won


# ── setup ────────────────────────────────────────────────────────────────
func setup(state, chapter := 0, deploy: Array = []) -> void:
	st = state
	n = chapter if chapter else st.chapter
	ch = DB.chapter(n)
	v = st.variant(n)
	lay = DB.d.layouts[v.layout]
	w = lay.w
	h = lay.h
	objective = v.objective
	place = Dice.new(st.seed_value * 100 + n)
	for row in lay.terrain:
		for c in row:
			foot.append(DB.d.rules.terrain[c].foot)
			mount.append(DB.d.rules.terrain[c].mount)
	goals = cells("X")
	var keys: Array = deploy if deploy.size() else st.default_deploy(n)
	var slots := cells("P")
	for i in mini(keys.size(), slots.size()):
		sides.player.append(player_unit(keys[i], slots[i]))
	_place_slots()
	_place_folk()
	_place_talkers()
	exits = _pick_exit()
	_schedule()


func cells(mark: String) -> Array:
	var out: Array = []
	for y in h:
		for x in w:
			if lay.marks[y][x] == mark:
				out.append(Vector2i(x, y))
	return out


func _dress(u, t: Dictionary, stats: Dictionary, level: int, item_ids: Array) -> void:
	u.kind = t.name.to_lower()
	u.title = t.name.capitalize() if t.name == t.name.to_lower() else t.name
	u.sheet = t.sheet
	u.move = t.move
	u.mounted = t.mounted
	u.armoured = t.armoured
	u.growth = t.growth.map(func(g): return DB.round_even(g * 100))
	u.level = level
	u.max_hp = stats.hp
	u.hp = stats.hp
	for s in STATS:
		u.set(s, stats[s])
	u.items = item_ids.duplicate()
	u.weapon = DB.d.items[item_ids[0]] if item_ids.size() and DB.d.items[item_ids[0]].has("type") else null


func player_unit(key: String, p: Vector2i):
	var c: Dictionary = DB.people[key]
	var m: Dictionary = st.members[key]
	var u = Unit.new()
	var k: Dictionary = DB.d.class_tree[m.cls]
	_dress(u, DB.d.player_classes[k.line], m.stats, m.level, m.inventory)     # the line held now, which may not be the first
	if k.tier > 0:          # a promoted class moves, rides and grows its own way; base classes are player_classes
		u.move = k.move
		u.mounted = k.mounted
		u.armoured = k.armoured
		u.sheet = k.sheet
		u.growth = k.growth.map(func(g): return DB.round_even(g * 100))
		u.skills = k.skills.duplicate()
	u.uid = DB.order[key] + 1
	u.name = c.name
	u.title = st.class_title(key)
	u.cls = m.cls
	u.team = "player"
	u.pos = p
	u.exp = m.exp
	u.key = key
	u.lord = c.lord
	u.behavior = "defensive" if c.lord else "standard"
	return u


func _spawn(faction: String, role: String, team: String, p: Vector2i, archetype := "", bonus := 0, called := ""):
	var t: Dictionary = DB.d.enemy_classes[archetype if archetype != "" else DB.d.factions[faction].pack.get(role, "soldier")]
	var level := maxi(1, DB.enemy_level(n) + st.faction_level(faction))
	var u = Unit.new()
	_dress(u, t, DB.stats_at(t, level, bonus), level, [DB.weapon_for(t.weapon, n)])
	next_uid[team] += 1
	u.uid = next_uid[team]
	u.name = called if called != "" else u.title
	u.team = team
	u.pos = p
	u.faction = faction
	u.role = role
	u.hold = role in ["g", "B"]
	u.behavior = BEHAVIOR.get(role, "standard")
	sides[team].append(u)
	return u


func _side_of(p: Vector2i) -> Array:
	var zone := ""
	for z in lay.zones:
		var r: Array = lay.zones[z]
		if p.x >= r[0] and p.x < r[0] + r[2] and p.y >= r[1] and p.y < r[1] + r[3]:
			zone = z
			break
	for s in v.sides:
		if s[0] == zone:
			return [s[1], st.side_role(s[1], s[2])]
	return [v.enemy, "enemy"]


func _place_slots() -> void:
	for y in h:
		for x in w:
			var c: String = lay.marks[y][x]
			if not c in "mrkchgB":
				continue
			var p := Vector2i(x, y)
			var side := _side_of(p)
			var team: String = side[1] if side[1] in ["enemy", "ally"] else "neutral"
			if c == "B" and team == "enemy" and boss == null:
				if DB.d.bosses.has(v.boss):
					var b: Dictionary = DB.d.bosses[v.boss]
					boss = _spawn(b.faction, "B", "enemy", p, b.archetype, b.bonus, b.name)
				else:                          # Act 1's first captains are line soldiers: nobody can answer armour yet
					var f: Dictionary = DB.d.factions[side[0]]
					boss = _spawn(side[0], "B", "enemy", p, f.pack.m if n < 5 else "", 1 if n < 5 else 2, "Captain of " + f.name)
				boss.boss = true
				continue
			_spawn(side[0], c, team, p)
	var i := 0
	for p in cells("a"):
		_spawn(v.ally if v.ally != "" else "crown", "mrhm"[i % 4], "ally", p)
		i += 1


func _place_folk() -> void:
	var spots := cells("n")
	for i in mini(v.npcs.size(), spots.size()):
		var kind: String = v.npcs[i]
		var hp: int = DB.d.rules.noncombat_hp.get(kind, 14)
		var u = Unit.new()
		_dress(u, {"name": kind, "sheet": DB.d.folk.get(kind, "villager"), "move": 4 if kind == "cart" else 5, "mounted": false,
			"armoured": false, "growth": [0, 0, 0, 0, 0, 0, 0, 0]},
			{"hp": hp, "strength": 0, "magic": 0, "skill": 3, "speed": 4, "luck": 3, "defence": 2, "resistance": 2}, 1, [])
		next_uid.npc += 1
		u.uid = next_uid.npc
		u.name = kind.capitalize()
		u.team = "player" if objective == "escort" else "npc"
		u.pos = spots[i]
		u.role = "n"
		u.noncombat = true
		sides[u.team].append(u)


## People who can be talked round stand among the enemy.
func _place_talkers() -> void:
	var pool: Array = sides.enemy.filter(func(u): return u.role in ["m", "k", "r", "c"] and not u.boss)
	for key in st.talk_candidates():
		if pool.is_empty():
			break
		var u = pool.pop_at(place.below(pool.size()))
		var c: Dictionary = DB.people[key]
		var t: Dictionary = DB.d.player_classes[c.cls]
		var level := DB.join_level(n)
		_dress(u, t, DB.stats_at(t, level), level, [DB.weapon_for(t.weapon, n)])
		u.name = c.name
		u.talk_key = key


## the way out: the group of exit tiles farthest from where the people leaving start
func _pick_exit() -> Array:
	var left := cells("Z")
	if left.is_empty():
		return []
	var groups: Array = []
	while left.size():
		var group: Array = [left.pop_back()]
		var i := 0
		while i < group.size():
			for d in DIRS:
				if group[i] + d in left:
					left.erase(group[i] + d)
					group.append(group[i] + d)
			i += 1
		group.sort()
		groups.append(group)
	groups.sort_custom(func(a, b): return a[0] < b[0])
	var starts := cells("n") if objective == "escort" and cells("n").size() else cells("P")
	var cx := 0.0
	var cy := 0.0
	for p in starts:
		cx += p.x
		cy += p.y
	cx /= starts.size()
	cy /= starts.size()
	return DB.sorted(groups, func(g): return g.map(func(p): return absf(p.x - cx) + absf(p.y - cy)).min(), true)[0]


## reinforcement group d comes at the start of the enemy phase of turn 1 + 2d
func _schedule() -> void:
	var groups := {}
	for d in range(1, 10):
		var at := cells(str(d))
		if at.size():
			groups[d] = at
	for d in groups:
		if d == groups.keys().max() and groups.size() > 1 and st.strength.get(v.enemy, 50) <= 25:
			continue                                       # a beaten-down faction keeps its last wave at home
		waves[1 + 2 * d] = range(groups[d].size()).map(func(i): return [groups[d][i].x, groups[d][i].y, "mrmk"[i % 4]])


# ── questions ────────────────────────────────────────────────────────────
func all_units() -> Array:
	return sides.player + sides.enemy + sides.ally + sides.npc + sides.neutral


func living(team: String) -> Array:
	return sides[team].filter(func(u): return u.hp > 0 and not u.gone)


func everyone() -> Array:
	return all_units().filter(func(u): return u.hp > 0 and not u.gone)


func unit_at(p: Vector2i):
	for u in all_units():
		if u.pos == p and u.hp > 0 and not u.gone:
			return u
	return null


func foes_of(u) -> Array:
	if u.team == "enemy":
		return living("player") + living("ally") + living("npc")
	return living("enemy") if u.team in ["player", "ally"] else []


## who the player may attack: enemies, and neutrals at the price of turning them
func marks_for(u) -> Array:
	return living("enemy") + living("neutral") if u.team == "player" else foes_of(u)


func inside(p: Vector2i) -> bool:
	return p.x >= 0 and p.y >= 0 and p.x < w and p.y < h


func ter(p: Vector2i) -> Dictionary:
	return DB.d.rules.terrain[lay.terrain[p.y][p.x]]


static func dist(a: Vector2i, b: Vector2i) -> int:
	return absi(a.x - b.x) + absi(a.y - b.y)


static func reaches(u, d: int) -> bool:
	if u.weapon == null:
		return false
	var r: Array = reach_of(u)
	return d >= r[0] and d <= r[1]


## [nearest, farthest] the weapon in hand strikes or heals, skills included
static func reach_of(u) -> Array:
	if u.weapon == null:
		return [1, 0]
	if u.skills.is_empty():
		return u.weapon.range
	var r: Array = u.weapon.range.duplicate()
	for p in DB.parts(u.skills, "reach"):
		if wields(u, p.weapon):
			r[0] = maxi(1, r[0] + p.lo)
			r[1] += p.hi
	return r


## does the weapon in hand match a skill's weapon: a kind, type or element, or a list of them
static func wields(u, want) -> bool:
	if want == null:
		return true
	if u.weapon == null:
		return false
	var w: Dictionary = u.weapon
	var mine := [w.type, w.get("kind", w.type), str(w.element) if w.get("element") != null else ""]
	if want is String:
		return want in mine
	for x in want:
		if x in mine:
			return true
	return false


static func skilled(u, kind: String) -> bool:
	return u.skills.size() > 0 and DB.parts(u.skills, kind).size() > 0


## move left after ailments
static func move_of(u) -> int:
	var out: int = u.move
	for s in u.status:
		out += DB.d.statuses[s].get("move", 0)
	return maxi(0, out)


func targets_from(u, p: Vector2i) -> Array:
	if u.weapon == null or u.staff():
		return []
	return marks_for(u).filter(func(t): return reaches(u, dist(p, t.pos)))


func patients_from(u, p: Vector2i) -> Array:
	if not u.staff():
		return []
	var cleanse: bool = _heal_parts(u)[1]
	return living(u.team).filter(func(t): return t != u and (t.hp < t.max_hp or (cleanse and t.status.size())) \
		and reaches(u, dist(p, t.pos)))


func can_talk(speaker, target) -> bool:
	if target.talk_key == "" or target.team != "enemy" or speaker.team != "player" or speaker.noncombat \
			or dist(speaker.pos, target.pos) != 1:
		return false
	var c: Dictionary = DB.people[target.talk_key]
	return not c.lord or speaker.lord or (speaker.key != "" and DB.people[speaker.key].house == c.house)


func talkers_near(u) -> Array:
	return living("enemy").filter(func(t): return can_talk(u, t))


func text() -> String:
	return v.rout_text if objective != v.objective else v.text


## tiles in sight under fog or night (a dictionary used as a set), or null on a clear day
func visible():
	if not "fog" in v.flags and not "night" in v.flags:
		return null
	var lights: Array = (living("player") + living("ally")).map(func(u): return [u.pos, 3])
	if "night" in v.flags:
		for y in h:
			for x in w:
				if lay.terrain[y][x] in "HF":
					lights.append([Vector2i(x, y), 1])
	var seen := {}
	for l in lights:
		var r: int = l[1]
		for dy in range(-r, r + 1):
			for dx in range(absi(dy) - r, r - absi(dy) + 1):
				seen[l[0] + Vector2i(dx, dy)] = true
	return seen


# ── movement ─────────────────────────────────────────────────────────────
## tile -> the tile before it, for every tile the unit can pass through this turn. Its own side can be walked
## through, nobody else.
func flood(u, budget: int, occ: Dictionary) -> Dictionary:
	var costs := mount if u.mounted else foot
	var easy := ""                          # terrain a skill lets it cross for 1
	var through := false                    # a skill lets it pass enemy units
	if u.skills.size():
		for p in DB.parts(u.skills, "path"):
			easy += p.marks
		through = skilled(u, "pass")
	var wall: int = DB.d.rules.impassable
	var spent := {u.pos: 0}
	var from := {u.pos: u.pos}
	var open: Array[Vector2i] = [u.pos]
	var i := 0
	while i < open.size():
		var p := open[i]
		i += 1
		var here: int = spent[p]
		for d in DIRS:
			var q: Vector2i = p + d
			if q.x < 0 or q.y < 0 or q.x >= w or q.y >= h:
				continue
			var step: int = costs[q.y * w + q.x]
			if easy != "" and step < wall and lay.terrain[q.y][q.x] in easy:
				step = 1
			var c := here + step
			if c > budget or spent.get(q, 1000000) <= c:
				continue
			if occ.has(q) and occ[q].team != u.team and not (through and occ[q].team in _foe_teams(u)):
				continue
			spent[q] = c
			from[q] = p
			open.append(q)
	return from


func occupied() -> Dictionary:
	var out := {}
	for u in everyone():
		out[u.pos] = u
	return out


## tiles the unit can end its move on, its own included, in reading order by column
func moves(u) -> Array:
	var occ := occupied()
	var out := flood(u, move_of(u), occ).keys().filter(func(p): return not occ.has(p) or occ[p] == u)
	out.sort()
	return out


func path_to(u, dest: Vector2i) -> Array:
	var from := flood(u, move_of(u), occupied())
	var out := [dest]
	if from.has(dest):
		while out[0] != u.pos:
			out.push_front(from[out[0]])
	return out


## movement cost to the nearest of these tiles, other units ignored
func field(ends: Array, mounted: bool) -> Dictionary:
	var costs := mount if mounted else foot
	var wall: int = DB.d.rules.impassable
	var out := {}
	var open: Array[Vector2i] = []
	for g in ends:
		out[g] = 0
		open.append(g)
	var i := 0
	while i < open.size():
		var p := open[i]
		i += 1
		for d in DIRS:
			var q: Vector2i = p + d
			if q.x < 0 or q.y < 0 or q.x >= w or q.y >= h or costs[q.y * w + q.x] >= wall:
				continue
			var c: int = out[p] + costs[q.y * w + q.x]
			if c < out.get(q, 1000000):
				out[q] = c
				open.append(q)
	return out


# ── combat numbers ───────────────────────────────────────────────────────
## what partners standing next to `u` add while it stands on p: [hit, avoid, crit avoid, damage, damage reduction]
func support_for(u, p: Vector2i) -> Array:
	if u.key == "":
		return NO_SUPPORT
	var r := 0
	var close := 0
	for a in sides[u.team]:
		if a.key != "" and a != u and a.hp > 0 and not a.gone and dist(a.pos, p) == 1:
			var k: int = st.rank(u.key, a.key)
			r += k
			close += 1 if k >= 3 else 0
	return [2 * r, 2 * r, r, close, close]


const ADDS := ["hit", "avoid", "crit", "dodge", "dmg", "prot", "def", "res", "aspd", "luck"]


static func _foe_teams(u) -> Array:
	return ["player", "ally", "npc"] if u.team == "enemy" else (["enemy"] if u.team in ["player", "ally"] else [])


## does a skill part's condition hold for u fighting foe, u standing on `at`, `gap` tiles apart
func _holds(p: Dictionary, u, foe, opening: bool, at: Vector2i, gap: int) -> bool:
	var when: String = p.get("when", "any")
	if (when == "attack" and not opening) or (when == "defend" and opening):
		return false
	if p.has("weapon") and not wields(u, p.weapon):
		return false
	if p.has("at") and gap != p.at:
		return false
	match p.get("vs", ""):
		"mounted":
			if not foe.mounted:
				return false
		"armoured":
			if not foe.armoured:
				return false
		"magic":
			if foe.weapon == null or not foe.weapon.magic:
				return false
		"hurt":
			if foe.hp * 2 > foe.max_hp:
				return false
	match p.get("self", ""):
		"full":
			if u.hp < u.max_hp:
				return false
		"hurt":
			if u.hp * 2 > u.max_hp:
				return false
	match p.get("place", ""):
		"cover":
			if ter(at).avoid <= 0:
				return false
		"open":
			if ter(at).avoid > 0:
				return false
	var near: String = p.get("near", "")
	if near != "":
		var by := living(u.team).filter(func(a): return a != u and a != foe and not a.noncombat and dist(a.pos, at) == 1)
		if near == "ally" and by.is_empty():
			return false
		if near == "alone" and by.size():
			return false
		if near == "lord" and not by.any(func(a): return a.lord):
			return false
	return true


static func _add(into: Dictionary, add: Dictionary) -> void:
	for k in add:
		into[k] = into.get(k, 0) + add[k]


## what skills, allies' auras and ailments add to u's numbers in a fight with foe, u standing on `at`
func mods(u, foe, opening: bool, at: Vector2i, gap: int) -> Dictionary:
	var out := {}
	if u.skills.size():
		for p in DB.parts(u.skills, "mod"):
			if _holds(p, u, foe, opening, at, gap):
				_add(out, p.add)
	var seen := {}
	for a in sides[u.team]:
		if a == u or a.skills.is_empty() or a.hp <= 0 or a.gone:
			continue
		for p in DB.parts(a.skills, "aura"):
			if not seen.has(p.skill) and dist(a.pos, at) <= p.range:
				seen[p.skill] = true                # one banner of a kind counts once
				_add(out, p.add)
	for s in u.status:
		_add(out, DB.d.statuses[s].get("add", {}))
	return out


## how many blows these numbers strike in one exchange: the double, and a brave skill's extra opening blow
static func blows(f: Dictionary) -> int:
	return (2 if f.dbl else 1) + f.get("times", 1) - 1


## names of the skills at work for `u` in this fight: its own conditions met, and allies' auras reaching it
func active_skills(u, foe, opening: bool, at: Vector2i, gap: int) -> Array:
	var out: Array = []
	for s in u.skills:
		var parts: Array = DB.parts([s])
		if parts.any(func(p): return p.kind == "mod" and _holds(p, u, foe, opening, at, gap)) \
				or (opening and parts.any(func(p): return p.kind == "brave" and wields(u, p.weapon))) \
				or (opening and parts.any(func(p): return p.kind == "nocounter" and _holds(p, u, foe, true, at, gap))) \
				or (parts.any(func(p): return p.kind == "versatile")) \
				or (not opening and u.hp * 2 <= u.max_hp and parts.any(func(p): return p.kind == "vantage")) \
				or (not opening and gap <= 2 and not reaches(u, gap) and parts.any(func(p): return p.kind == "counter")):
			out.append(DB.d.skills[s].name)
	for a in sides[u.team]:
		if a == u or a.skills.is_empty() or a.hp <= 0 or a.gone:
			continue
		for p in DB.parts(a.skills, "aura"):
			var called: String = "%s (%s)" % [DB.d.skills[p.skill].name, a.name]
			if dist(a.pos, at) <= p.range and not out.any(func(x): return x.begins_with(DB.d.skills[p.skill].name)):
				out.append(called)
	return out


## tiles an aura of this unit reaches (empty when it has none)
func aura_tiles(u) -> Array:
	var r := 0
	for p in DB.parts(u.skills, "aura"):
		r = maxi(r, p.range)
	var out: Array = []
	for dy in range(-r, r + 1):
		for dx in range(absi(dy) - r, r - absi(dy) + 1):
			var q: Vector2i = u.pos + Vector2i(dx, dy)
			if r > 0 and q != u.pos and inside(q):
				out.append(q)
	return out


static func attack_speed(u) -> int:
	return u.speed - maxi(0, u.weapon.weight - DB.d.rules.constitution) if u.weapon != null else u.speed


## one side striking the other; `ground` is the target's tile
## `sm` and `tm` are what mods() adds to the striker and the target
func strike(s, t, ground: Dictionary, help: Array, cover: Array, sm := {}, tm := {}) -> Dictionary:
	var sw: Dictionary = s.weapon
	var edge: int = DB.d.rules.triangle[sw.item_id + "|" + t.weapon.item_id] if t.weapon != null else 0
	if edge < 0 and skilled(s, "versatile"):
		edge = 0
	var luck: int = t.luck + tm.get("luck", 0)
	var hit: int = mini(99, s.skill * 2 + sw.hit) + edge * 15 + help[0] + sm.get("hit", 0) - maxi(0, t.speed * 2 + luck) \
		- ground.avoid - cover[1] - tm.get("avoid", 0)
	var pierce: int = 2 * sw.might if t.armoured and sw.get("effective", "") == "armour" else 0
	var guard: int = t.resistance + tm.get("res", 0) if sw.magic else t.defence + tm.get("def", 0)
	var dmg: int = maxi(0, (s.magic if sw.magic else s.strength) + sw.might) + edge + help[3] + pierce + sm.get("dmg", 0) \
		- maxi(0, guard) - ground.defence - cover[4] - tm.get("prot", 0)
	var crit: int = maxi(0, s.skill / 2 + sw.crit + sm.get("crit", 0)) - maxi(0, luck) - cover[2] - tm.get("dodge", 0)
	return {"hit": clampi(hit, 0, 100), "dmg": maxi(0, dmg), "crit": clampi(crit, 0, 100), "edge": edge, "times": 1,
		"dbl": attack_speed(s) + sm.get("aspd", 0) - attack_speed(t) - tm.get("aspd", 0) >= DB.d.rules.double_gap}


## the numbers for `a` attacking `d` from tile `from`; .counter is empty when the target cannot strike back
func forecast(a, d, from: Vector2i) -> Dictionary:
	var help := support_for(a, from)
	var cover := support_for(d, d.pos)
	var gap := dist(from, d.pos)
	var am := mods(a, d, true, from, gap)
	var dm := mods(d, a, false, d.pos, gap)
	var out := strike(a, d, ter(d.pos), help, cover, am, dm)
	if a.skills.size() and DB.parts(a.skills, "brave").any(func(p): return wields(a, p.weapon)):
		out.times = 2
	out.counter = {}
	var answers: bool = reaches(d, gap) or (gap <= 2 and skilled(d, "counter"))
	if a.skills.size() and DB.parts(a.skills, "nocounter").any(func(p): return _holds(p, a, d, true, from, gap)):
		answers = false
	if d.weapon != null and not d.staff() and answers:
		out.counter = strike(d, a, ter(from), cover, help, dm, am)
	return out


func _chance(u, p: Dictionary) -> bool:
	return dice.roll(1, 100) <= p.get("chance", 0) + int(p.get("per_skill", 0.0) * u.skill)


func _roll(s, t, f: Dictionary) -> Dictionary:
	var ev := {"by": s, "on": t, "hit": dice.roll(1, 100) <= f.hit, "crit": false, "dmg": 0, "hp_after": t.hp, "skills": []}
	if not ev.hit:
		return ev
	var dmg: int = f.dmg
	var procs: Array = DB.parts(s.skills, "proc").filter(func(p): return p.on == "hit" and wields(s, p.get("weapon"))) \
		if s.skills.size() else []
	for p in procs:
		if p.effect == "luna" and _chance(s, p):
			dmg += maxi(0, t.resistance if s.weapon.magic else t.defence) / 2
			ev.skills.append(p.skill)
	if dice.roll(1, 100) <= f.crit:
		dmg *= 3
		ev.crit = true
	for p in procs:
		if p.effect == "lethal" and not t.boss and dmg < t.hp and _chance(s, p):
			dmg = t.hp
			ev.crit = true
			ev.skills.append(p.skill)
	if t.skills.size():
		for p in DB.parts(t.skills, "proc"):
			if p.on == "struck" and p.effect == "pavise" and dmg > 0 and _chance(t, p):
				dmg /= 2
				ev.skills.append(p.skill)
	ev.dmg = mini(dmg, t.hp)
	t.hp -= ev.dmg
	ev.hp_after = t.hp
	for p in procs:
		if p.effect == "sol" and ev.dmg > 0 and s.hp < s.max_hp and _chance(s, p):
			s.hp = mini(s.max_hp, s.hp + ev.dmg)
			ev.skills.append(p.skill)
		elif DB.d.statuses.has(p.effect) and t.hp > 0 and _chance(s, p):
			t.status[p.effect] = DB.d.statuses[p.effect].turns
			ev.skills.append(p.skill)
	ev.by_hp = s.hp
	return ev


static func worth(u, other, kill: bool, hurt: bool) -> int:
	return clampi((30 if kill else (10 if hurt else 5)) + (other.level - u.level) * 3, 1, 100) if u.hp > 0 else 0


## Resolve one exchange; returns the strikes in order for the screen to replay.
func fight(a, d) -> Array:
	var f := forecast(a, d, a.pos)
	var c: Dictionary = f.counter
	var ran: bool = d.fleeing
	var mine: Array = [[a, d, f]]
	var opening: Array = []                               # a brave skill doubles the opening blow only
	for i in f.times:
		opening.append([a, d, f])
	var theirs: Array = [] if c.is_empty() else [[d, a, c]]
	var order: Array = (theirs + opening) if theirs.size() and d.hp * 2 <= d.max_hp and skilled(d, "vantage") else (opening + theirs)
	if f.dbl:
		order += mine
	if theirs.size() and c.dbl:
		order += theirs
	var out: Array = []
	for s in order:
		if a.hp > 0 and d.hp > 0:
			out.append(_roll(s[0], s[1], s[2]))
	var dealt := {a: 0, d: 0}
	for s in out:
		dealt[s.by] += s.dmg
	var for_a := worth(a, d, d.hp <= 0, dealt[a] > 0)
	var for_d := worth(d, a, a.hp <= 0, dealt[d] > 0)
	_after_fight(a, d, ran)
	_skills_after(a, d)
	if d.team == "player":
		gain(d, for_d)
	if a.team == "player":
		gain(a, for_a)
	a.done = true
	return out


func _after_fight(a, d, ran: bool) -> void:
	if d.team == "neutral" and a.team == "player":
		_provoke(d.faction)
	for pair in [[d, a], [a, d]]:
		var dead = pair[0]
		var killer = pair[1]
		if dead.hp > 0 or dead.team != "enemy":
			continue
		killed[dead.faction] = killed.get(dead.faction, 0) + 1
		if dead == d and ran and killer.key != "":
			flee_kills[killer.key] = flee_kills.get(killer.key, 0) + 1
		if dead == boss:
			boss_killer = killer.key
			if v.objective == "capture":
				objective = "rout"
	if a.team == "player" and a.key != "":                    # partners striking the same foe in one phase
		var others: Array = struck.get_or_add(d.uid, [])
		others.sort()
		for o in others:
			if o != a.key:
				_earn(a.key, o, DB.d.supports.same_target)
		if not a.key in others:
			others.append(a.key)
	if d.team == "player" and d.key != "":                    # partners standing by the one attacked
		for s in living("player"):
			if s != d and s.key != "" and dist(s.pos, d.pos) == 1:
				_earn(d.key, s.key, DB.d.supports.cover)
	if d == boss and v.objective == "capture" and d.hp > 0 and d.hp <= BREAK_AT * d.max_hp:
		captured = true
		boss_killer = a.key if a.team == "player" else ""
		finish("win", "the commander yields")
	check()


## gold and strength from a kill, the price of a pact
func _skills_after(a, d) -> void:
	for pair in [[a, d], [d, a]]:
		var me = pair[0]
		var foe = pair[1]
		if me.hp <= 0 or foe.hp > 0 or me.skills.is_empty() or foe.team == me.team:
			continue
		for p in DB.parts(me.skills, "plunder"):
			if me.team == "player":
				plunder += p.gold
				news.append("%s takes %d gold." % [me.name, p.gold])
		for p in DB.parts(me.skills, "vigor"):
			me.hp = mini(me.max_hp, me.hp + maxi(1, me.max_hp * p.pct / 100))
	if a.hp > 0 and a.skills.size():
		for p in DB.parts(a.skills, "recoil"):
			a.hp = maxi(1, a.hp - p.amount)


func _provoke(faction: String) -> void:
	if faction in provoked:
		return
	provoked.append(faction)
	st.shift_faction(faction, 0, -1)
	for u in sides.neutral.duplicate():
		if u.faction == faction:
			sides.neutral.erase(u)
			u.team = "enemy"
			u.behavior = "standard"
			sides.enemy.append(u)


func _earn(a: String, b: String, amount: int) -> void:
	var k: String = st.pair(a, b)
	points[k] = points.get(k, 0) + amount


## [extra HP, ends ailments] from the healer's skills
func _heal_parts(a) -> Array:
	var plus := 0
	var cleanse := false
	if a.skills.size():
		for p in DB.parts(a.skills, "heal"):
			plus += p.plus
			cleanse = cleanse or p.get("cleanse", false)
	return [plus, cleanse]


func heal(a, t) -> int:
	var extra := _heal_parts(a)
	var amount: int = mini(10 + a.magic + extra[0], t.max_hp - t.hp)
	t.hp += amount
	if extra[1]:
		t.status = {}
	a.done = true
	if a.team == "player":
		gain(a, 10)
		if a.key != "" and t.key != "":
			_earn(a.key, t.key, DB.d.supports.cover)
	return amount


func gain(u, amount: int) -> void:
	if amount <= 0 or u.hp <= 0:
		return
	if u.skills.size():
		for p in DB.parts(u.skills, "exp"):
			amount = int(amount * p.mult)
	u.exp += amount
	while u.exp >= 100:
		u.exp -= 100
		u.level += 1
		var up: Array = []
		for i in 8:
			if dice.roll(1, 100) <= u.growth[i]:
				var s: String = DB.d.rules.stats[i]
				up.append(s)
				if s == "hp":
					u.max_hp += 1
					u.hp = mini(u.max_hp, u.hp + 1)
				else:
					u.set(s, u.get(s) + 1)
		news.append("%s reaches level %d%s." % [u.name, u.level, ": " + ", ".join(up.map(func(s): return "HP" if s == "hp" else s.capitalize())) if up.size() else ""])


## a potion, vulnerary or elixir from the pack. It does not use up the turn.
func use_item(u, index: int) -> int:
	var it: Dictionary = DB.d.items[u.items[index]]
	var amount: int = mini(it.effect_amount + item_bonus(u), u.max_hp - u.hp)
	u.hp += amount
	u.items.remove_at(index)
	return amount


static func item_bonus(u) -> int:
	var out := 0
	if u.skills.size():
		for p in DB.parts(u.skills, "items"):
			out += p.plus
	return out


func hold_weapon(u, item: String) -> void:
	u.items.erase(item)
	u.items.push_front(item)
	u.weapon = DB.d.items[item]


func talk(speaker, t) -> void:
	sides.enemy.erase(t)
	t.team = "player"
	t.key = t.talk_key
	t.lord = DB.people[t.key].lord
	t.behavior = "defensive" if t.lord else "standard"
	t.cls = DB.people[t.key].cls
	t.done = true
	sides.player.append(t)
	talked.append(t.key)
	speaker.done = true
	check()


# ── objectives and turns ─────────────────────────────────────────────────
func finish(res: String, why: String) -> void:
	if result == "":
		result = res
		reason = why


func check() -> void:
	if result != "":
		return
	var lords: Array = sides.player.filter(func(u): return u.lord)
	if lords.size() and lords.all(func(u): return u.hp <= 0):
		return finish("lose", "every lord on the field has fallen")
	var folk: Array = sides.player.filter(func(u): return u.noncombat)
	if living("player").all(func(u): return u.noncombat) and not sides.player.any(func(u): return u.gone):
		return finish("lose", "the army is gone")
	if objective == "defend" and v.npcs.size() and living("npc").is_empty():
		return finish("lose", "the people you came to protect are dead")
	if objective == "escort" and not folk.any(func(u): return u.alive() or u.gone):
		return finish("lose", "nobody was brought out")
	if objective in ["rout", "capture"] and living("enemy").is_empty() and not waves.keys().any(func(t): return t > turn):
		finish("win", "the field is clear")


func end_player_phase() -> void:
	var live := living("player")
	for u in live:
		if u.pos in exits and (objective == "escape" or (objective == "escort" and u.noncombat)):
			u.gone = true
	if objective == "seize" and living("player").any(func(u): return u.lord and u.pos in goals):
		finish("win", "the objective is taken")
	if objective == "escape":
		var lords: Array = sides.player.filter(func(u): return u.lord and u.hp > 0)
		var army: Array = sides.player.filter(func(u): return not u.noncombat and u.hp > 0)     # the dead cannot leave
		if lords.size() and lords.all(func(u): return u.gone) and army.filter(func(u): return u.gone).size() >= mini(4, army.size()):
			finish("win", "the army is through")
	if objective == "escort":
		var folk: Array = sides.player.filter(func(u): return u.noncombat)
		if folk.size() and folk.all(func(u): return u.gone or u.hp <= 0) and folk.any(func(u): return u.gone):
			finish("win", "they are through")
	var keyed := live.filter(func(u): return u.key != "" and not u.gone)
	for i in keyed.size():
		for j in range(i + 1, keyed.size()):
			if dist(keyed[i].pos, keyed[j].pos) == 1:
				_earn(keyed[i].key, keyed[j].key, DB.d.supports.adjacent)
	for u in sides.player:
		u.done = false
	check()


## Reinforcements arrive (they act next turn); returns the enemies to act, in order.
func begin_enemy_phase() -> Array:
	_mend(["enemy"])
	var order := living("enemy")
	for s in waves.get(turn, []):
		if unit_at(Vector2i(s[0], s[1])) == null:
			_spawn(v.enemy, s[2], "enemy", Vector2i(s[0], s[1]))
			news.append("Enemy reinforcements arrive.")
	waves.erase(turn)
	struck = {}
	return order


func end_turn() -> void:
	for u in sides.enemy:
		u.done = false
	if result == "" and objective == "defend" and goals.size() and v.npcs.is_empty() \
			and living("enemy").any(func(u): return u.pos in goals):
		finish("lose", "the line is broken")
	if result == "" and v.turns > 0 and turn >= v.turns:
		if objective in ["defend", "survive"]:
			finish("win", "they held")
		elif objective == "hold" and goals.all(func(p): return living("player").any(func(u): return u.pos == p)):
			finish("win", "the ground is held")
	check()
	turn += 1
	_mend(["player", "ally", "npc"])


## forts and houses give back a tenth of HP to whoever starts a phase on them
func _mend(teams: Array) -> void:
	for t in teams:
		for u in living(t):
			var share: int = ter(u.pos).heal
			if share:
				u.hp = mini(u.max_hp, u.hp + maxi(1, u.max_hp * share / 100))
		for u in living(t):
			_tick(u)


## the start of u's phase: poison bites and ailments wear off, then its own phase skills
func _tick(u) -> void:
	for s in u.status.keys():
		var info: Dictionary = DB.d.statuses[s]
		if info.has("hp") and u.hp > 1:
			u.hp = maxi(1, u.hp - info.hp)
		u.status[s] -= 1
		if u.status[s] <= 0:
			u.status.erase(s)
	if u.skills.is_empty():
		return
	for p in DB.parts(u.skills, "phase"):
		if p.effect == "renew":
			u.hp = mini(u.max_hp, u.hp + maxi(1, u.max_hp * p.pct / 100))
		elif p.effect == "rally":
			for a in living(u.team):
				if a != u and dist(a.pos, u.pos) == 1:
					a.hp = mini(a.max_hp, a.hp + p.amount)
					if p.get("cleanse", false):
						a.status = {}


# ── the computer: enemies and allies ─────────────────────────────────────
static func _expected(f: Dictionary, strikes: int) -> float:
	return strikes * (f.hit / 100.0) * f.dmg * (1 + 2 * f.crit / 100.0)


## chance that these strikes deal at least `hp`, counting misses, hits and triple-damage criticals
static func _kill_chance(f: Dictionary, strikes: int, hp: int) -> float:
	if hp <= 0:
		return 1.0
	if f.dmg <= 0:
		return 0.0
	var a: float = f.hit / 100.0
	var c: float = f.crit / 100.0
	var ways := [[1 - a, 0], [a * (1 - c), f.dmg], [a * c, f.dmg * 3]]
	var odds := {0: 1.0}
	for i in strikes:
		var nxt := {}
		for total in odds:
			for way in ways:
				if way[0] > 0:
					var k := mini(hp, total + way[1])
					nxt[k] = nxt.get(k, 0.0) + odds[total] * way[0]
		odds = nxt
	return odds.get(hp, 0.0)


func _score(u, t, p: Vector2i, weigh: Dictionary) -> float:
	var f := forecast(u, t, p)
	var strikes := blows(f)
	var p_kill := _kill_chance(f, strikes, t.hp)
	var risk := 0.0
	if not f.counter.is_empty():
		var back := 2 if f.counter.dbl else 1
		var survive := 1.0 - p_kill
		var taken: float = minf(u.hp, _expected(f.counter, back)) * survive
		risk = taken + 50 * (_kill_chance(f.counter, back, u.hp) * survive)
	var ground := ter(p)
	var out: float = minf(t.hp, _expected(f, strikes)) + weigh.kill * p_kill - weigh.caution * risk
	out += weigh.terrain * (ground.defence * 2 + ground.avoid / 5.0)
	return out + 8 if t.kind in HEALERS else out


## the most this foe could do to me in one exchange, on open ground
func _threat(foe, u) -> int:
	if foe.weapon == null:
		return 0
	var f := strike(foe, u, {"defence": 0, "avoid": 0}, NO_SUPPORT, NO_SUPPORT)
	return f.dmg * (2 if f.dbl else 1) if f.hit > 0 else 0


func _nearest(spots: Array, goal: Vector2i) -> Vector2i:
	return DB.sorted(spots, func(p): return dist(p, goal))[0]


## {kind: idle, move, attack, heal or leave; dest; target}
func plan_ai(u) -> Dictionary:
	var spots := moves(u)
	if u.staff():
		var best: Array = []
		for a in everyone():
			if a == u or a.team != u.team or a.hp >= 0.7 * a.max_hp:
				continue
			for p in ([u.pos] if u.hold else spots):
				var d := dist(a.pos, p)
				var key := [float(a.hp) / a.max_hp, -d, p]
				if reaches(u, d) and (best.is_empty() or key < best[0]):
					best = [key, a, p]
		if best.size():
			return {"kind": "heal", "dest": best[2], "target": best[1]}
	elif u.weapon != null:
		var weigh: Dictionary = DB.d.rules.ai[u.behavior]
		var top := -INF
		var pick := {}
		var foes := foes_of(u)
		for p in spots:
			for t in foes:
				if reaches(u, dist(p, t.pos)):
					var s := _score(u, t, p, weigh)
					if s > top or pick.is_empty():
						top = s
						pick = {"kind": "attack", "dest": p, "target": t}
		if not pick.is_empty() and (top > 0 or u.behavior != "defensive"):
			return pick
	var dest := _reposition(u, spots)
	return {"kind": "move" if dest != u.pos else "idle", "dest": dest, "target": null}


func _reposition(u, spots: Array) -> Vector2i:
	if u.behavior == "support":
		var friends := everyone().filter(func(a): return a.team == u.team and a != u)
		return _nearest(spots, DB.sorted(friends, func(a): return a.hp)[0].pos) if friends.size() else spots[0]
	if u.behavior != "defensive":
		var worst = null
		var worst_key: Array = []
		for f in foes_of(u):
			var dmg := _threat(f, u)
			var grade := 4 if dmg > u.hp else (3 if dmg > u.hp * 0.5 else (2 if dmg > u.hp * 0.25 else (1 if dmg > 0 else 0)))
			if worst == null or [grade, -dmg] > worst_key:
				worst = f
				worst_key = [grade, -dmg]
		if u.behavior == "aggressive":
			return _nearest(spots, worst.pos) if worst != null else spots[0]
		if worst != null and worst_key[0] == 4:
			return _nearest(spots, worst.pos)
	return DB.sorted(spots, func(p): return ter(p).defence + ter(p).avoid, true)[0]


func plan(u) -> Dictionary:
	var stay := {"kind": "idle", "dest": u.pos, "target": null}
	if u.team == "ally":
		return plan_ai(u)
	if "breakpoint" in v.flags and u != boss and u.hp <= BREAK_AT * u.max_hp and u.talk_key == "":
		u.fleeing = true
	if u.fleeing:
		if _edge(u.pos) == 0:
			return {"kind": "leave", "dest": u.pos, "target": null}
		var dest: Vector2i = DB.sorted(moves(u), func(p): return _edge(p))[0]
		return {"kind": "move" if dest != u.pos else "idle", "dest": dest, "target": null}
	var p := plan_ai(u)
	return stay if p.kind == "move" and u.hold and not objective in ["defend", "survive"] else p


func _edge(p: Vector2i) -> int:
	return mini(mini(p.x, p.y), mini(w - 1 - p.x, h - 1 - p.y))


## carry a plan out after the walk; returns the strikes to show
func act(u, p: Dictionary) -> Array:
	u.pos = p.dest
	match p.kind:
		"leave":
			u.gone = true
			fled[u.faction] = fled.get(u.faction, 0) + 1
			check()
		"heal":
			var amount := heal(u, p.target)
			return [{"by": u, "on": p.target, "hit": true, "crit": false, "dmg": -amount, "hp_after": p.target.hp}]
		"attack":
			if p.target.hp > 0:
				return fight(u, p.target)
		"talk":
			talk(u, p.target)
	return []


# ── the computer: playing your side (auto-play and tests) ────────────────
func auto_order() -> Array:
	return DB.sorted(living("player"), func(u): return [int(u.noncombat), int(u.lord), int(u.staff())])


## tile -> how many enemies could strike it next phase. Given the tiles in sight (visible()), only the enemies
## standing in them count: the reach overlay must not give away who is hiding in the fog.
func danger(sight = null) -> Dictionary:
	var out := {}
	for e in living("enemy"):
		if e.weapon == null or e.staff() or (sight != null and not sight.has(e.pos)):
			continue
		var hit := {}
		var r: Array = reach_of(e)
		var hi: int = r[1]
		for o in ([e.pos] if e.hold else moves(e)):
			for dy in range(-hi, hi + 1):
				for dx in range(absi(dy) - hi, hi - absi(dy) + 1):
					if absi(dx) + absi(dy) >= r[0]:
						hit[o + Vector2i(dx, dy)] = true
		for p in hit:
			out[p] = out.get(p, 0) + 1
	return out


func _goal_for(u) -> Array:
	match objective:
		"escape":
			return exits
		"seize":
			return goals if u.lord else []
		"hold":
			if turn >= maxi(1, v.turns - 3):
				var held := living("player").filter(func(p): return p != u).map(func(p): return p.pos)
				return goals.filter(func(p): return not p in held)
		"escort":
			return exits if u.noncombat else living("player").filter(func(p): return p.noncombat).map(func(p): return p.pos)
		"defend":
			return living("npc").map(func(p): return p.pos)
	return []


func auto_plan(u, peril: Dictionary) -> Dictionary:
	var near := talkers_near(u)
	if near.size():
		return {"kind": "talk", "dest": u.pos, "target": near[0]}
	if u.skills.size() and u.cls != "":
		var p := _auto_switch(u)
		if not p.is_empty():
			return p
	if u.staff():
		var p := _auto_heal(u)
		if not p.is_empty():
			return p
	var goal := _goal_for(u)
	var careful: bool = u.lord and u.hp < 0.5 * u.max_hp
	var rushing: bool = goal.size() and objective in ["escape", "seize"] and u.lord
	if not u.noncombat and not u.staff() and not careful and not rushing:
		var p := plan_ai(u)
		if p.kind == "attack" and (not u.lord or peril.get(p.dest, 0) <= 1):
			return p
		if goal.is_empty():
			var foes := living("enemy")
			var soft := foes.filter(func(e): return u.weapon != null and forecast(u, e, u.pos).dmg > 0)
			goal = (soft if soft.size() else foes).map(func(e): return e.pos)
	if goal.is_empty():                                     # healers and the careful keep to the middle of the army
		var others := living("player").filter(func(p): return p != u and not p.noncombat)
		if others.is_empty():
			return {"kind": "idle", "dest": u.pos, "target": null}
		var cx := 0.0
		var cy := 0.0
		for p in others:
			cx += p.pos.x
			cy += p.pos.y
		goal = [Vector2i(DB.round_even(cx / others.size()), DB.round_even(cy / others.size()))]
	var far := field(goal, u.mounted)
	var spots := moves(u)
	var fear := 8 if u.lord or u.staff() else (100 if u.noncombat else 2)
	var leaving: bool = objective in ["escape", "escort"] and goal == exits
	if not leaving and objective == "escort":               # keep the way out clear
		var clear := spots.filter(func(p): return not p in exits)
		spots = clear if clear.size() else [u.pos]
	var dest: Vector2i = DB.sorted(spots, func(p):
		return -1 if leaving and p in exits else far.get(p, 1000000000) + fear * peril.get(p, 0))[0]
	return {"kind": "move" if dest != u.pos else "idle", "dest": dest, "target": null}


func _auto_heal(u) -> Dictionary:
	if u.skills.size():
		return _auto_heal_skilled(u)
	var hurt := living("player").filter(func(a): return a != u and a.hp < 0.7 * a.max_hp)
	hurt = DB.sorted(hurt, func(a): return float(a.hp) / a.max_hp)
	for a in hurt:
		if dist(a.pos, u.pos) == 1:
			return {"kind": "heal", "dest": u.pos, "target": a}
	var spots := moves(u)
	for a in hurt:
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if a.pos + d in spots:
				return {"kind": "heal", "dest": a.pos + d, "target": a}
	return {}


## a promoted soldier who carries both a staff and a weapon: takes up the staff when someone needs mending, else
## the weapon. Returns the heal, or {} to carry on with the weapon in hand.
func _auto_switch(u) -> Dictionary:
	var usable: Array = u.items.filter(func(i): return DB.class_can_use(u.cls, i))
	var staves: Array = usable.filter(func(i): return DB.d.items[i].type == "staff")
	var arms: Array = usable.filter(func(i): return DB.d.items[i].type != "staff")
	if staves.is_empty() or arms.is_empty():
		return {}
	var held = u.weapon
	u.weapon = DB.d.items[staves[0]]
	var p := _auto_heal(u)
	u.weapon = held
	if not p.is_empty():
		hold_weapon(u, staves[0])
		return p
	if u.staff():
		hold_weapon(u, arms[0])
	return {}


## a healer with skills uses its whole reach, and ends ailments if it can; it heals from as far back as it may
func _auto_heal_skilled(u) -> Dictionary:
	var cleanse: bool = _heal_parts(u)[1]
	var need := living("player").filter(func(a): return a != u and (a.hp < 0.7 * a.max_hp or (cleanse and a.status.size())))
	need = DB.sorted(need, func(a): return float(a.hp) / a.max_hp)
	for a in need:
		if reaches(u, dist(a.pos, u.pos)):
			return {"kind": "heal", "dest": u.pos, "target": a}
	var spots := moves(u)
	for a in need:
		var from := spots.filter(func(p): return reaches(u, dist(a.pos, p)))
		if from.size():
			return {"kind": "heal", "dest": DB.sorted(from, func(p): return dist(a.pos, p), true)[0], "target": a}
	return {}


func auto_player_phase() -> void:
	var peril := danger()
	for u in auto_order():
		if result == "" and u.alive() and not u.done:
			act(u, auto_plan(u, peril))


func auto_enemy_phase() -> void:
	for u in living("ally"):
		if result != "":
			return
		if u.alive():
			act(u, plan(u))
	for u in begin_enemy_phase():
		if result != "":
			return
		if u.alive():
			act(u, plan(u))


# ── what the campaign keeps ──────────────────────────────────────────────
func outcome() -> Dictionary:
	var folk: Array = sides.npc + sides.player.filter(func(u): return u.noncombat)
	var out := {"won": result == "win", "turns": turn, "captured": captured, "npcs_alive": folk.all(func(u): return u.hp > 0),
		"dead": [], "units": {}, "talked": [], "killed": killed, "fled": fled, "flee_kills": flee_kills,
		"boss_killer": boss_killer, "support": points, "gold": plunder}
	for u in sides.player:
		if u.key == "":
			continue
		if not st.members.has(u.key):
			if u.hp > 0:
				out.talked.append(u.key)
		elif u.hp <= 0:
			out.dead.append(u.key)
		else:
			var stats := {"hp": u.max_hp}
			for s in STATS:
				stats[s] = u.get(s)
			out.units[u.key] = {"level": u.level, "exp": u.exp, "stats": stats, "inventory": u.items}
	out.talked.sort()
	return out


const KEPT := ["n", "turn", "result", "reason", "objective", "captured", "killed", "fled", "flee_kills", "boss_killer",
	"talked", "provoked", "points", "next_uid", "plunder"]


func to_dict() -> Dictionary:
	var out := {"boss": boss.uid if boss != null else 0, "units": all_units().map(func(u): return u.to_dict()),
		"waves": waves.keys().map(func(t): return [t, waves[t]]), "struck": struck.keys().map(func(t): return [t, struck[t]])}
	for k in KEPT:
		out[k] = get(k)
	return out


func read_dict(state, d: Dictionary) -> void:
	setup(state, d.n)
	for k in KEPT:
		if d.has(k):                   # saves from before a field existed keep its default
			set(k, d[k])
	boss = null
	for t in sides:
		sides[t] = []
	for row in d.units:
		var u = Unit.new()
		u.read_dict(row, DB.d.items)
		sides[u.team].append(u)
		if u.uid == d.boss:
			boss = u
	waves = {}
	for p in d.waves:
		waves[p[0]] = p[1]
	struck = {}
	for p in d.struck:
		struck[p[0]] = p[1]
