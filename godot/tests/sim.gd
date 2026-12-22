extends SceneTree
## Difficulty survey: the computer plays both sides of every chapter on every route, several times each.
##   godot --headless --path godot -s tests/sim.gd -- --part=0/12 --seeds=8 --turns=30
## Prints one "SIM {...}" line per battle; python/sim_report.py (or any JSON reader) adds them up.
## The army is the one start_single picks: everyone who could have joined by that chapter, at their joining level.
## The player side is auto-play, not a person, so read the numbers as a rough guide to difficulty.

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
const Battle = preload("res://core/battle.gd")
const Dice = preload("res://core/dice.gd")


func _init() -> void:
	DB.load_all()
	var part := 0
	var parts := 1
	var seeds := 8
	var turns := 30
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--part="):
			part = int(a.substr(7).split("/")[0])
			parts = int(a.substr(7).split("/")[1])
		elif a.begins_with("--seeds="):
			seeds = int(a.substr(8))
		elif a.begins_with("--turns="):
			turns = int(a.substr(8))
	var i := 0
	for c in DB.d.chapters:
		for r in DB.sorted(c.variants.keys(), func(k): return k):
			for s in seeds:
				if i % parts == part:
					print("SIM ", JSON.stringify(play(int(c.number), r, s + 1, turns)))
				i += 1
	quit()


func play(n: int, r: String, s: int, turns: int) -> Dictionary:
	var st = State.new()
	st.start_single(n, r)
	st.seed_value = n * 7 + s * 1009           # placement varies with the seed too
	var b = Battle.new()
	b.setup(st, n)
	b.dice = Dice.new(n * 100003 + s)
	var fighters: Array = b.sides.player.filter(func(u): return not u.noncombat)
	var folk: Array = b.sides.player.filter(func(u): return u.noncombat)
	var allies: Array = b.sides.ally + b.sides.npc
	var foes_at_start: int = b.sides.enemy.size()
	while b.result == "" and b.turn <= turns:
		b.auto_player_phase()
		b.end_player_phase()
		if b.result != "":
			break
		b.auto_enemy_phase()
		if b.result != "":
			break
		b.end_turn()
	# late arrivals count too
	fighters = b.sides.player.filter(func(u): return not u.noncombat)
	folk = b.sides.player.filter(func(u): return u.noncombat)
	allies = b.sides.ally + b.sides.npc
	return {"ch": n, "route": r, "seed": s, "objective": b.objective, "result": b.result if b.result != "" else "unfinished",
		"turn": b.turn, "deployed": fighters.size(), "lost": fighters.filter(func(u): return u.hp <= 0).size(),
		"lords_lost": fighters.filter(func(u): return u.lord and u.hp <= 0).size(),
		"folk": folk.size(), "folk_lost": folk.filter(func(u): return u.hp <= 0).size(),
		"allies": allies.size(), "allies_lost": allies.filter(func(u): return u.hp <= 0).size(),
		"enemies": b.sides.enemy.size(), "enemies_at_start": foes_at_start,
		"enemies_killed": b.sides.enemy.filter(func(u): return u.hp <= 0).size(), "why": b.reason}
