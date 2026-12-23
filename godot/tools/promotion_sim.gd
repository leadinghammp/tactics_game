extends SceneTree
## What promotion does to a campaign: the computer plays whole campaigns twice per seed, once never promoting and
## once promoting everyone the moment the level gate allows (10, then 20; seals taken as bought), and prints the
## battles won at the first try and the people lost.
##   godot --headless --path . -s tools/promotion_sim.gd [-- --seeds=8]
## Auto-play is not a person: read it as a rough guide.

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
const Battle = preload("res://core/battle.gd")
const Dice = preload("res://core/dice.gd")

var turn_of := 0


func promote_ready(st) -> int:
	var done := 0
	for k in st.army():
		var m: Dictionary = st.members[k]
		var k_cls: Dictionary = DB.d.class_tree[m.cls]
		var options: Array = DB.d.class_tree.keys().filter(func(id): return DB.d.class_tree[id].parent == m.cls)
		if options.is_empty():
			continue
		var id: String = options[turn_of % options.size()]
		if m.level < DB.d.class_tree[id].level:
			continue
		turn_of += 1
		m.inventory.append(DB.d.class_tree[id].item)
		if st.promote(k, id):
			done += 1
		else:
			m.inventory.erase(DB.d.class_tree[id].item)
	return done


func campaign(seed_n: int, promoting: bool) -> Dictionary:
	var dice = Dice.new(seed_n)
	var st = State.new()
	st.start("normal", seed_n)
	var out := {"first": 0, "battles": 0, "lost": 0, "promoted": 0, "chapters": 0, "turns": 0, "tier2": 0}
	for n in range(1, 29):
		if promoting:
			out.promoted += promote_ready(st)
		var res := {}
		var b = Battle.new()
		b.setup(st)
		b.dice = dice
		while b.result == "" and b.turn <= 30:
			b.auto_player_phase()
			b.end_player_phase()
			if b.result != "":
				break
			b.auto_enemy_phase()
			if b.result != "":
				break
			b.end_turn()
		out.battles += 1
		out.chapters = n
		if b.result == "win":
			out.first += 1
			out.turns += b.turn
			res = b.outcome()
			out.lost += res.dead.size()
		else:
			res = {"won": true, "turns": 0, "captured": false, "npcs_alive": true, "dead": [], "units": {}, "talked": [],
				"killed": {}, "fled": {}, "flee_kills": {}, "boss_killer": "", "support": {}}
		st.finish_chapter(res)
		if st.over or n == 28:
			break
		var cr: Dictionary = st.crossroads()
		if not cr.is_empty():
			st.choose(dice.pick(cr.options).id)
		if st.belief.divided():
			st.resolve_divided(dice.pick(["a", "b", "third"]))
		st.advance()
	out["levels"] = []
	for k in st.army():
		out.levels.append(st.members[k].level)
		if DB.d.class_tree[st.members[k].cls].tier == 2:
			out.tier2 += 1
	out.levels.sort()
	return out


func _init() -> void:
	DB.load_all()
	var seeds := 8
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = int(a.substr(8))
	var sums := {false: {}, true: {}}
	for s in range(1, seeds + 1):
		for promoting in [false, true]:
			var r := campaign(s, promoting)
			printerr("seed %d %s: %s" % [s, "promoted" if promoting else "base    ", r])
			for k in r:
				if k == "levels":
					continue
				sums[promoting][k] = sums[promoting][k] + r[k] if sums[promoting].has(k) else r[k]
	for promoting in [false, true]:
		var t: Dictionary = sums[promoting]
		print("%s: %d of %d battles won at the first try (%.0f%%), %.1f turns per win, %d people lost, %d promotions, %d at tier 2 at the end" % [
			"promoting" if promoting else "never    ", t.first, t.battles, 100.0 * t.first / t.battles,
			float(t.turns) / maxi(1, t.first), t.lost, t.promoted, t.tier2])
	quit(0)
