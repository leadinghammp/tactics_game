extends SceneTree
## Replays campaigns recorded by the Python rules (python/godot_parity.py) and compares every phase:
##   godot --headless --path godot -s tests/parity_test.gd [-- --run=0]
## Runs recorded with "promote" promote the army before each chapter (promote_army, the same rule as Python's), so
## the promoted classes' skills are compared too.

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
const Battle = preload("res://core/battle.gd")
const Dice = preload("res://core/dice.gd")

var bad: Array = []
var checked := 0


func same(what: String, mine, theirs) -> bool:
	checked += 1
	if str(mine) == str(theirs):
		return true
	if bad.size() < 6:
		bad.append("%s\n   godot  %s\n   python %s" % [what, mine, theirs])
	return false


func look(b) -> String:
	return " ".join(b.everyone().map(func(u): return "%d:%d,%d,%d,%d" % [u.uid, u.pos.x, u.pos.y, u.hp, u.level]))


func play(b, t: Dictionary, name: String) -> void:
	var line := 0
	while b.result == "" and b.turn <= 25:
		b.auto_player_phase()
		if not same("%s turn %d, player" % [name, b.turn], "p " + look(b), t.lines[line] if line < t.lines.size() else "nothing"):
			return
		line += 1
		if b.result != "":
			break
		b.end_player_phase()
		if b.result != "":
			break
		b.auto_enemy_phase()
		if not same("%s turn %d, enemy" % [name, b.turn], "e " + look(b), t.lines[line] if line < t.lines.size() else "nothing"):
			return
		line += 1
		if b.result != "":
			break
		b.end_turn()
	if b.result == "":
		b.finish("lose", "out of time")
	same(name + " result", [b.result, b.reason], [t.result, t.reason])


func near(a: float, b: float) -> bool:
	return absf(a - b) < 2e-6


func compare(st, s: Dictionary, name: String) -> void:
	same(name + " army", st.army(), s.army)
	var net: PackedFloat64Array = st.belief.net()
	same(name + " net", near(net[0], s.net[0]) and near(net[1], s.net[1]), true)
	for k in s.places:
		var at := [st.axis(k, 0), st.axis(k, 1)]
		if not near(at[0], s.places[k][0]) or not near(at[1], s.places[k][1]):
			same(name + " belief of " + k, at, s.places[k])
	same(name + " sector", st.sector(), s.sector)
	same(name + " endings", st.belief.reachable(), s.endings)
	same(name + " factions", [st.stance, st.strength, st.regard], [s.factions.stance, s.factions.strength, s.factions.regard])
	same(name + " supports", st.support, s.supports)
	for k in st.houses:
		same(name + " house " + k, [st.houses[k].stance, st.houses[k].head], [s.stance[k], s.heads[k] if s.heads[k] != null else ""])
	for k in s.members:
		var m: Dictionary = st.members[k]
		same(name + " member " + k, [m.status, m.level, m.exp, DB.d.rules.stats.map(func(x): return m.stats[x]), m.inventory, m.cls],
			s.members[k])


## before a chapter of a promoting run: everyone at a level gate takes a seal (unless carrying one) and one of their
## next classes, taken in turn: `turn` is the seed plus the promotions made so far (python/godot_parity.py)
func promote_army(st, turn: int) -> Array:
	var done: Array = []
	for k in st.army():
		var m: Dictionary = st.members[k]
		var options: Array = DB.d.class_tree.keys().filter(func(id): return DB.d.class_tree[id].parent == m.cls)
		if options.is_empty():
			continue
		var pick: String = options[(turn + done.size()) % options.size()]
		var c: Dictionary = DB.d.class_tree[pick]
		if m.level < c.level and st.chapter >= c.level - 2:        # laggards lifted, so most classes take the field
			m.level = c.level
		if m.level < c.level:
			continue
		if not c.item in m.inventory:
			m.inventory.append(c.item)
		if st.promote(k, pick):
			done.append([k, pick])
	return done


func campaign(run: Dictionary) -> void:
	var dice = Dice.new(run.seed)
	var st = State.new()
	st.start("normal", run.seed)
	var ups := 0
	for rec in run.chapters:
		if run.get("promote", false):
			var made: Array = promote_army(st, run.seed + ups)
			ups += made.size()
			same("seed %d, before chapter %d promotions" % [run.seed, rec.chapter], made, rec.promoted)
		var out := {}
		for i in rec.tries.size():
			var t: Dictionary = rec.tries[i]
			var name := "seed %d, chapter %d, try %d" % [run.seed, rec.chapter, i + 1]
			var b = Battle.new()
			b.setup(st)
			b.dice = dice
			same(name + " layout", b.v.layout, t.layout)
			var units: Array = b.all_units()
			same(name + " unit count", units.size(), t.setup.size())
			for k in mini(units.size(), t.setup.size()):
				var u = units[k]
				same("%s unit %d" % [name, k], [u.uid, u.name, u.team, u.pos.x, u.pos.y, u.level, u.max_hp, u.strength, u.magic,
					u.skill, u.speed, u.luck, u.defence, u.resistance, u.move, u.weapon.item_id if u.weapon else ""], t.setup[k])
			play(b, t, name)
			if bad.size():
				return
			if b.result == "win":
				out = b.outcome()
		if out.is_empty():
			out = {"won": true, "turns": 0, "captured": false, "npcs_alive": true, "dead": [], "units": {}, "talked": [],
				"killed": {}, "fled": {}, "flee_kills": {}, "boss_killer": "", "support": {}}
		var name := "seed %d, after chapter %d" % [run.seed, rec.chapter]
		same(name + " joined", st.finish_chapter(out), rec.joined)
		if not rec.has("divided"):
			same(name + " over", st.over, true)
			return
		var cr: Dictionary = st.crossroads()
		same(name + " crossroads", not cr.is_empty(), rec.has("chose"))
		if rec.has("chose"):
			same(name + " choice", dice.pick(cr.options).id, rec.chose)
			same(name + " landed", near(st.choose(rec.chose), rec.landed), true)
		same(name + " divided", st.belief.divided(), rec.divided)
		if rec.has("side"):
			same(name + " side", dice.pick(["a", "b", "third"]), rec.side)
			same(name + " gone", st.resolve_divided(rec.side), rec.gone)
		compare(st, rec.state, name)
		if bad.size():
			return
		if st.over or rec.chapter == 28:
			return
		st.advance()
		var again = State.new()
		again.read_dict(DB.whole(JSON.parse_string(JSON.stringify(st.to_dict(), "", false, true))))
		st = again


func _init() -> void:
	DB.load_all()
	var runs: Array = DB.read_json("res://tests/parity.json")
	var only := -1
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--run="):
			only = int(a.substr(6))
	var t0 := Time.get_ticks_msec()
	for i in runs.size():
		if only < 0 or i == only:
			campaign(runs[i])
	for b in bad:
		printerr("DIFFERS ", b)
	print("PARITY %s: %d things compared, %.1f s" % ["PASS" if bad.is_empty() else "FAIL", checked, (Time.get_ticks_msec() - t0) / 1000.0])
	quit(0 if bad.is_empty() else 1)
