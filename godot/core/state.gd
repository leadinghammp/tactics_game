extends RefCounted
## Everything that lasts between battles: the army, what it believes, houses, factions, supports, gold.
## A port of python/campaign/state.py, houses.py, supports.py and factions.py, plus the camp.

const DB = preload("res://core/db.gd")
const Belief = preload("res://core/belief.gd")
const Dice = preload("res://core/dice.gd")
const STANCES := ["allied", "wavering", "hostile"]
const DIR_OF_SECTOR := [[["mercy", 1.0]], [["mercy", 0.5], ["duty", 0.5]], [["duty", 1.0]],
	[["vengeance", 0.5], ["duty", 0.5]], [["vengeance", 1.0]], [["vengeance", 0.5], ["devotion", 0.5]],
	[["devotion", 1.0]], [["mercy", 0.5], ["devotion", 0.5]]]
const KEPT := ["mode", "seed_value", "chapter", "gold", "members", "houses", "stance", "strength", "regard", "support",
	"history", "choices", "trails", "over", "over_reason", "forced_route"]

var mode := "normal"
var seed_value := 1
var dice
var chapter := 1
var gold := 0
var belief = Belief.new()
var members := {}                # key -> {status, level, exp, stats, inventory, joined, fallen, cls}
var houses := {}                 # key -> {stance, head, head_sector, line: [{uid, offset, side, in_army}]}
var stance := {}                 # faction -> stance
var strength := {}               # faction -> 0..100
var regard := {}                 # faction -> points toward allied
var support := {}                # "a|b" (sorted) -> points
var history: Array = []
var choices := {}                # crossroads id -> option id
var trails := {}                 # key -> earlier places on the belief square
var events: Array = []           # news for the screens to show; drained by them
var over := false
var over_reason := ""
var forced_route := ""           # a single battle: the route to play whatever the army believes


# ── starting ─────────────────────────────────────────────────────────────
func blank(play_mode: String, seed_n: int) -> void:
	DB.load_all()
	mode = play_mode
	seed_value = seed_n
	dice = Dice.new(seed_n)
	gold = DB.d.camp.gold_start
	for f in DB.d.factions:
		stance[f] = DB.d.factions[f].stance
		strength[f] = DB.d.factions[f].strength
		regard[f] = 0
	for k in DB.d.houses:
		var h: Dictionary = DB.d.houses[k]
		var line: Array = h.line.map(func(s): return {"uid": s[0], "offset": s[1], "side": s[2], "in_army": false})
		houses[k] = {"stance": "allied", "head": h.lord, "head_sector": DB.people[h.lord].sector, "line": line}
		houses[k].stance = house_target(k)


func start(play_mode := "normal", seed_n := 1) -> void:
	blank(play_mode, seed_n)
	for c in DB.d.roster:
		if c.joins.any(func(j): return j[2] == "start"):
			enlist(c.key, 1)


## A plausible army for one battle picked from the list: people who could have joined by then.
func start_single(n: int, r: String) -> void:
	blank("single", n * 7 + 1)
	chapter = n
	forced_route = r
	var first := {}
	for c in DB.d.roster:
		first[c.key] = c.joins.map(func(j): return j[0]).min()
	var keys: Array = DB.people.keys().filter(func(k): return first[k] <= n)
	for k in DB.sorted(keys, func(k): return [0 if DB.people[k].lord else 1, first[k]]).slice(0, 14):
		enlist(k, n)


# ── questions ────────────────────────────────────────────────────────────
func army() -> Array:
	return members.keys().filter(func(k): return members[k].status == "army")


func lords() -> Array:
	return army().filter(func(k): return DB.people[k].lord)


func sector() -> int:
	return belief.sector()


func route(n := 0) -> String:
	if forced_route != "":
		return forced_route
	var ch := DB.chapter(n if n else chapter)
	if ch.kind == "opener":
		return "*"
	var v: PackedFloat64Array = belief.net()
	return str(Belief.sector_of(v[0], v[1]) if ch.act == 3 else Belief.quadrant_of(v[0], v[1]))


func variant(n := 0) -> Dictionary:
	return DB.chapter(n if n else chapter).variants[route(n)]


## how many can be deployed in the coming battle
func places(n := 0) -> int:
	return "".join(DB.d.layouts[variant(n).layout].marks).count("P")


## every lord, then the highest levels
func default_deploy(n := 0) -> Array:
	var rest := DB.sorted(army().filter(func(k): return not DB.people[k].lord), func(k): return -members[k].level)
	return (lords() + rest).slice(0, places(n))


func axis(key: String, which: int) -> float:
	return belief.axis(belief.ids.find(key), which)


# ── supports ─────────────────────────────────────────────────────────────
static func pair(a: String, b: String) -> String:
	return a + "|" + b if a < b else b + "|" + a


static func rank_of(points: int) -> int:
	var r := 0
	for t in DB.d.supports.thresholds:
		if points >= t:
			r += 1
	return r


func rank(a: String, b: String) -> int:
	return rank_of(support.get(pair(a, b), 0))


func partners(a: String, at_least := 1) -> Array:
	var out: Array = []
	for k in support:
		if rank_of(support[k]) < at_least:
			continue
		var two: PackedStringArray = k.split("|")
		if a == two[0]:
			out.append(two[1])
		elif a == two[1]:
			out.append(two[0])
	return out


## -> the new rank if the pair just rose, else 0
func add_support(a: String, b: String, amount: int) -> int:
	if a == b or amount == 0:
		return 0
	var k := pair(a, b)
	var old: int = support.get(k, 0)
	var now := maxi(0, old + amount)
	var was := rank_of(old)
	var r := rank_of(now)
	while r > was and not (_room(a, b, r) and _room(b, a, r)):
		now = DB.d.supports.thresholds[r - 1] - 1
		r = rank_of(now)
	support[k] = now
	return r if r > was else 0


func _room(unit: String, other: String, new_rank: int) -> bool:
	var cap: int = DB.d.supports.caps[new_rank - 1]
	return cap == 0 or partners(unit, new_rank).filter(func(p): return p != other).size() < cap


func best_partner(a: String, alive: Array) -> Array:
	var best: Array = []
	for p in partners(a):
		if p in alive:
			var key := [rank(a, p), support[pair(a, p)]]
			if best.is_empty() or key > best[0]:
				best = [key, p]
	return [best[1], best[0][0]] if best.size() else []


# ── factions ─────────────────────────────────────────────────────────────
## steps > 0 moves toward allied
func shift_faction(f: String, power := 0, steps := 0) -> void:
	if not strength.has(f):
		return
	strength[f] = clampi(strength[f] + power, 0, 100)
	stance[f] = STANCES[clampi(STANCES.find(stance[f]) - steps, 0, 2)]


func faction_battle(f: String, killed: int, fled: int) -> void:
	shift_faction(f, -2 * killed - fled)
	if not regard.has(f):
		return
	regard[f] += fled
	while regard[f] >= 3:
		regard[f] -= 3
		shift_faction(f, 0, 1)


func faction_level(f: String) -> int:
	var s: int = strength[f]
	return DB.d.factions[f].level_offset + (1 if s >= 75 else (-1 if s <= 25 else 0))


## a neutral side fights for you when its faction is allied and against you when it is hostile
func side_role(f: String, authored: String) -> String:
	if authored != "neutral":
		return authored
	return {"allied": "ally", "hostile": "enemy"}.get(stance.get(f, "wavering"), "neutral")


# ── houses ───────────────────────────────────────────────────────────────
func house_target(k: String) -> String:
	var gap: int = Belief.distance(houses[k].head_sector, DB.d.houses[k].home)
	return "allied" if gap <= DB.d.belief.allied_max else ("wavering" if gap <= DB.d.belief.wavering_max else "hostile")


func _houses_step() -> void:
	for k in houses:
		var h: Dictionary = houses[k]
		if h.head in belief.ids:
			h.head_sector = Belief.sector_of(axis(h.head, 0), axis(h.head, 1))
		var old: String = h.stance
		var i := STANCES.find(old)
		h.stance = STANCES[i + signi(STANCES.find(house_target(k)) - i)]
		if h.stance != old:
			events.append(["house", k, old, h.stance])


func _pass_house(k: String) -> void:
	var h: Dictionary = houses[k]
	if h.line.is_empty():
		h.head = ""
	else:
		var nxt: Dictionary = h.line.pop_front()
		h.head = nxt.uid
		h.head_sector = posmod(DB.d.houses[k].home + nxt.side * nxt.offset, 8)
		h.stance = "allied" if nxt.in_army else house_target(k)
	events.append(["succession", k, h.head])


# ── joining, leaving, dying ──────────────────────────────────────────────
func _floor() -> void:
	if DB.chapter(mini(chapter, 28)).act < 3 and belief.ids.size():
		var r: Array = belief.restore_floor()
		belief = r[0]
		if r[1] > 0:
			history.append(["floor_nudge", chapter, snappedf(r[1], 0.001)])


func enlist(key: String, n: int, how := "") -> void:
	var c: Dictionary = DB.people[key]
	var t: Dictionary = DB.d.player_classes[c.cls]
	var level := 1 if n == 1 else DB.join_level(n)
	var stats := DB.stats_at(t, level)
	for tw in c.tweak:
		stats[tw[0]] += tw[1]
	members[key] = {"status": "army", "level": level, "exp": 0, "stats": stats,
		"inventory": [DB.weapon_for(t.weapon, n), "vulnerary"] + DB.seals_for(level), "joined": n, "fallen": 0, "cls": c.cls}
	belief.add(key, c.weight, c.belief, 1.0 - c.stubborn)
	for h in houses.values():
		for s in h.line:
			if s.uid == key:
				s.in_army = true
	if how != "":
		events.append(["join", key, how])
		history.append(["join", n, key, how])
		_floor()


func join(key: String, how: String) -> bool:
	if members.has(key):
		if members[key].status != "defected":
			return false
		members[key].status = "army"
		var c: Dictionary = DB.people[key]
		belief.add(key, c.weight, c.belief, 1.0 - c.stubborn)
		events.append(["join", key, "returned"])
		_floor()
		return true
	enlist(key, chapter, how)
	return true


func defect(key: String) -> void:
	members[key].status = "defected"
	belief.remove(key)
	events.append(["defect", key])
	history.append(["defect", chapter, key])
	_floor()


func die(key: String) -> void:
	if not members.has(key) or members[key].status != "army":
		return
	var c: Dictionary = DB.people[key]
	var alive := army()
	alive.erase(key)
	for p in partners(key):
		if p in alive:                              # the survivor moves toward what the fallen partner believed
			for way in DIR_OF_SECTOR[c.sector]:
				belief.push_one(belief.ids.find(p), way[0], DB.d.supports.death[rank(key, p) - 1] * way[1])
	members[key].status = "dead"
	members[key].fallen = chapter
	belief.remove(key)
	events.append(["death", key])
	history.append(["death", chapter, key])
	if c.lord and houses.has(c.house) and houses[c.house].head == key:
		_pass_house(c.house)
	_floor()
	if lords().is_empty():
		over = true
		over_reason = "no lord left"


# ── the chapter flow ─────────────────────────────────────────────────────
func talk_candidates() -> Array:
	var r := route()
	return DB.chances(chapter).filter(func(j): return j.how == "talk" and not members.has(j.key) \
		and (j.routes == null or r in j.routes)).map(func(j): return j.key)


## Apply a battle's result (battle.gd outcome()). Returns who joined.
func finish_chapter(out: Dictionary) -> Array:
	var r := route()
	var v := variant()
	for key in out.dead:
		die(key)
		if over:
			return []
	for key in out.units:
		if members.has(key) and members[key].status == "army":
			members[key].merge(out.units[key], true)
	for f in out.killed:
		faction_battle(f, out.killed[f], out.fled.get(f, 0))
	for f in out.fled:
		if not out.killed.has(f):
			faction_battle(f, 0, out.fled[f])
	var b: Dictionary = DB.d.belief
	for key in out.flee_kills:
		_nudge(key, "vengeance", b.flee_kill * out.flee_kills[key])
	if out.boss_killer != "":
		_nudge(out.boss_killer, "mercy" if out.captured else "vengeance", b.capture if out.captured else b.boss_kill)
	for p in out.support:
		var two: PackedStringArray = p.split("|")
		var rose := add_support(two[0], two[1], out.support[p])
		if rose:
			events.append(["support", two[0], two[1], DB.d.supports.ranks[rose - 1]])
	var joined: Array = []
	if out.won:
		gold += DB.d.camp.gold_per_chapter * chapter + out.get("gold", 0)
		for p in army_parts("alms"):
			gold += p.gold
		for key in out.talked:
			if join(key, "talk"):
				joined.append(key)
		for j in DB.chances(chapter):
			if members.has(j.key) or (j.routes != null and not r in j.routes):
				continue
			var ok := false
			if j.how == "variant":
				ok = j.need != "npcs" or out.npcs_alive
			elif j.how == "capture":
				ok = out.captured
			elif j.how == "cutscene":
				ok = Belief.distance(sector(), DB.people[j.key].sector) <= b.cutscene_range \
					and not (DB.people[j.key].lord and chapter >= 20)
			if ok and join(j.key, j.how):
				joined.append(j.key)
		var letters := DB.chances(chapter).filter(func(j): return j.how == "missive" and not members.has(j.key) \
			and houses.has(DB.people[j.key].house) and houses[DB.people[j.key].house].stance == "allied")
		for j in letters:
			if join(j.key, "missive"):
				joined.append(j.key)
	history.append(["chapter", chapter, r, v.layout, v.objective, out.won, out.turns])
	return joined


func _nudge(key: String, way: String, amount: float) -> void:
	if key in belief.ids:
		belief.push_one(belief.ids.find(key), way, amount)


func crossroads() -> Dictionary:
	for c in DB.d.crossroads:
		if c.after == chapter and not choices.has(c.id):
			return c
	return {}


func choose(option_id: String) -> float:
	var c := {}
	var o := {}
	for x in DB.d.crossroads:
		for y in x.options:
			if y.id == option_id:
				c = x
				o = y
	var act: int = DB.chapter(c.after).act
	var before := _places()
	var named: Array = []
	for n in c.named:
		if n.begins_with("house:"):
			named += army().filter(func(k): return DB.people[k].house == n.substr(6))
		else:
			named.append(n)
	var r: Array = belief.decide(o.direction, o.shift, act, belief.scope(named, o.direction, dice))
	belief = r[0]
	for f in o.factions:
		shift_faction(f[0], f[1], f[2])
	choices[c.id] = option_id
	history.append(["crossroads", c.after, c.id, option_id, snappedf(r[1], 0.001)])
	for ch in DB.d.roster:
		if not members.has(ch.key) and ch.joins.any(func(j): return j[2] == "crossroads" and j[3] == option_id):
			join(ch.key, "crossroads")
	_company_pull()
	_houses_step()
	_trail(before)
	if act < 3:
		_floor()
	return r[1]


## everyone drifts a little toward their closest partner
func _company_pull() -> void:
	var alive := army()
	var pulls: Array = []
	for k in belief.ids:
		var bp := best_partner(k, alive)
		if bp.size():
			pulls.append([belief.ids.find(k), belief.ids.find(bp[0]), DB.d.supports.pull[bp[1] - 1]])
	for p in pulls:
		var y: float = belief.yields[p[0]]
		for n in 4:
			var a: float = belief.q[p[0] * 4 + n]
			belief.q[p[0] * 4 + n] = a + p[2] * y * (belief.q[p[1] * 4 + n] - a)


func _places() -> Dictionary:
	var out := {}
	for k in belief.ids:
		out[k] = [axis(k, 0), axis(k, 1)]
	return out


func _trail(before: Dictionary) -> void:
	for k in belief.ids:
		if before.has(k):
			var t: Array = trails.get_or_add(k, [])
			t.append(before[k])
			while t.size() > 4:
				t.pop_front()


## At an act's first chapter the army is re-armed with that act's weapons.
func advance() -> void:
	chapter += 1
	if chapter <= 28 and DB.tier(chapter) != DB.tier(chapter - 1):
		for m in members.values():
			m.inventory = DB.upgrade(m.inventory, chapter)
		events.append(["armoury", DB.tier(chapter)])


# ── the divided army ─────────────────────────────────────────────────────
func divided_scene() -> Dictionary:
	var best := {}
	for which in 2:
		var pos: Array = []
		var neg: Array = []
		for i in belief.ids.size():
			var c: float = belief.axis(i, which)
			(pos if c > 0 else neg).append([belief.weights[i] * absf(c), belief.ids[i]])
		var heat := 0.0
		for side in [pos, neg]:
			side.sort_custom(func(a, b): return a > b)
			var part := 0.0
			for s in side.slice(0, 3):
				part += s[0]
			heat += part
		if best.is_empty() or heat > best.heat:
			best = {"heat": heat, "axis": which, "pos": pos, "neg": neg}
	var names := [["mercy", "vengeance"], ["duty", "devotion"]]
	var third: Array = best.pos.slice(2, 3) + best.neg.slice(2, 3)
	return {"axis": best.axis, "a": names[best.axis][0], "b": names[best.axis][1],
		"speaker_a": best.pos[0][1] if best.pos.size() else "", "speaker_b": best.neg[0][1] if best.neg.size() else "",
		"third": third.map(func(s): return s[1]), "third_dirs": names[1 - best.axis]}


## side: "a", "b" or "third". Returns who left the army ("" if nobody).
func resolve_divided(side: String) -> String:
	var sc := divided_scene()
	var act: int = DB.chapter(chapter).act
	var before := _places()
	var gone := ""
	if side != "third":
		var way: String = sc[side]
		belief = belief.decide(way, DB.d.belief.divided, act, belief.scope([sc.speaker_a, sc.speaker_b], way, dice))[0]
	else:
		var way: String = dice.pick(sc.third_dirs)
		belief = belief.decide(way, DB.d.belief.divided, act, belief.scope(sc.third, way, dice))[0]
		var leaders := lords()
		for k in [sc.speaker_a, sc.speaker_b]:
			if k != "" and gone == "" and not (DB.people[k].lord and leaders == [k]):      # never the last lord
				gone = k
		if gone == "":
			var rest := army().filter(func(k): return not k in leaders)
			rest = DB.sorted(rest, func(k): return -absf(axis(k, sc.axis)))
			gone = rest[0] if rest.size() else ""
		if gone != "":
			defect(gone)
	history.append(["divided", chapter, sc.axis, side, gone])
	_trail(before)
	return gone


# ── the camp ─────────────────────────────────────────────────────────────
func class_title(key: String) -> String:
	return DB.d.class_tree[members[key].cls].name


func can_use(key: String, item: String) -> bool:
	return DB.class_can_use(members[key].cls, item)


## every skill part of this kind carried by someone in the army
func army_parts(kind: String) -> Array:
	var out: Array = []
	for k in army():
		out += DB.parts(DB.class_skills(members[k].cls), kind)
	return out


## what the shop asks for an item, after any bargaining skill in the army (the best one counts)
func price(item: String) -> int:
	var off := 0
	for p in army_parts("bargain"):
		off = maxi(off, p.pct)
	return DB.d.items[item].cost * (100 - off) / 100


## [{id, name, ok, why}] for every class this member's class leads to
func promotions(key: String) -> Array:
	var m: Dictionary = members[key]
	var out: Array = []
	for id in DB.d.class_tree:
		var c: Dictionary = DB.d.class_tree[id]
		if c.parent != m.cls:
			continue
		var why := ""
		if m.level < c.level:
			why = "needs level %d" % c.level
		elif c.item != "" and not c.item in m.inventory:
			why = "needs the %s" % DB.d.items[c.item].name
		out.append({"id": id, "name": c.name, "ok": why == "", "why": why})
	return out


func promote(key: String, id: String) -> bool:
	if not promotions(key).any(func(p): return p.id == id and p.ok):
		return false
	var m: Dictionary = members[key]
	var c: Dictionary = DB.d.class_tree[id]
	m.inventory.erase(c.item)
	m.cls = id
	for s in c.bonus:
		m.stats[s] += c.bonus[s]
	_arm(key)
	return true


## the stat bonuses a class carries: the sum of its own and those of the classes it was promoted from
static func path_bonus(id: String) -> Dictionary:
	var out := {}
	var c := id
	while c != "":
		var k: Dictionary = DB.d.class_tree[c]
		for s in k.bonus:
			out[s] = out.get(s, 0) + k.bonus[s]
		c = k.parent
	return out


## Any member into any class of the tree, with no level or seal: the stats lose the old class line's promotion
## bonuses and gain the new one's (never below 1 HP or 0), the level and experience stay, and the member is handed a
## weapon of the new class if nothing carried fits. -> false for an unknown member or class.
func reclass(key: String, id: String) -> bool:
	if not members.has(key) or not DB.d.class_tree.has(id):
		return false
	var m: Dictionary = members[key]
	var was := path_bonus(m.cls)
	var now := path_bonus(id)
	for s in m.stats:
		m.stats[s] = maxi(1 if s == "hp" else 0, m.stats[s] - was.get(s, 0) + now.get(s, 0))
	m.cls = id
	_arm(key)
	_make_room(key)
	return true


## a reclass hands a weapon to a full pack: weapons the class cannot use go first, nothing else is dropped
func _make_room(key: String) -> void:
	var inv: Array = members[key].inventory
	while inv.size() > DB.d.camp.carry:
		var at: int = inv.find_custom(func(x): return DB.d.items[x].has("type") and not can_use(key, x))
		if at < 0:
			break
		inv.remove_at(at)


## after a class change: a class that swaps weapons, or an elemental specialist, is handed its weapon, and the weapon in
## hand is one the class can use
func _arm(key: String) -> void:
	var m: Dictionary = members[key]
	var c: Dictionary = DB.d.class_tree[m.cls]
	var element: String = c.get("element", "")
	var lacking: bool = not m.inventory.any(func(i): return can_use(key, i))
	if element != "":                                                  # a specialist wants its own element
		lacking = not m.inventory.any(func(i): return DB.d.items[i].get("element") == element)
	if lacking:                                                        # a class that swaps weapons is handed its new one
		var lines: Array = DB.d.tiers.keys().filter(func(line): return DB.kind_of(line) == c.weapons[0])
		var own: Array = lines.filter(func(line): return DB.d.items[line].get("element") == element)
		var line: String = own[0] if own.size() else lines[0]
		m.inventory.push_front(DB.weapon_for(line, chapter))
	if not can_use(key, m.inventory[0]):
		equip(key, m.inventory.find_custom(func(i): return can_use(key, i)))


## hands the thing at `index` in one soldier's pack to another -> "" when done, else why not
func give(from: String, to: String, index: int) -> String:
	var src: Array = members[from].inventory
	if from == to or index < 0 or index >= src.size():
		return "There is nothing to give."
	if members[to].inventory.size() >= DB.d.camp.carry:
		return "%s can carry no more." % DB.person(to)
	members[to].inventory.append(src.pop_at(index))
	if index == 0 and src.size() and not can_use(from, src[0]):          # the weapon in hand went: take up the next
		equip(from, src.find_custom(func(i): return can_use(from, i)))
	return ""


## the first thing carried is the weapon in hand
func equip(key: String, index: int) -> bool:
	var inv: Array = members[key].inventory
	if index < 0 or index >= inv.size() or not can_use(key, inv[index]):
		return false
	inv.push_front(inv.pop_at(index))
	return true


func shop_stock() -> Array:
	var out: Array = []
	for i in DB.d.tiers.keys().map(func(line): return DB.weapon_for(line, chapter)) + DB.d.camp.tomes + DB.d.camp.goods:
		if not i in out:
			out.append(i)
	return out


## -> "" when bought, else why not
func buy(key: String, item: String) -> String:
	var it: Dictionary = DB.d.items[item]
	var cost := price(item)
	if gold < cost:
		return "Not enough gold for the %s." % it.name
	if members[key].inventory.size() >= DB.d.camp.carry:
		return "%s can carry no more." % DB.person(key)
	if it.has("type") and not can_use(key, item):
		return "%s cannot use the %s." % [DB.person(key), it.name]
	gold -= cost
	members[key].inventory.append(item)
	return ""


# ── save data ────────────────────────────────────────────────────────────
func to_dict() -> Dictionary:
	var out := {"version": 1, "belief": belief.to_dict()}
	for k in KEPT:
		out[k] = get(k)
	return out


func read_dict(d: Dictionary) -> void:
	DB.load_all()
	for k in KEPT:
		if d.has(k):
			set(k, d[k])
	belief = Belief.new()
	belief.read_dict(d.belief)
	dice = Dice.new(seed_value * 1000 + chapter)
