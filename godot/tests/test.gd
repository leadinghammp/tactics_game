extends SceneTree
## Headless checks of the data and the rules:  godot --headless --path godot -s tests/test.gd [-- --part=i/n]
## 1. every chapter, on every route, sets up: units on the map, on open ground, with their art
## 2. a battle saved mid-fight and loaded again is the same battle, and plays on the same way
## 3. the computer can play every one of them out on both sides
## 4. (part 0) the sounds, the painted fighters and the camp: shop, equip, promote
## The whole-campaign checks are tests/parity_test.gd (against Python) and tests/ui_test.gd (through the screens).

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
const Battle = preload("res://core/battle.gd")

var failures: Array = []


func fail(what: String) -> void:
	failures.append(what)
	printerr("FAIL ", what)


func play(b, turns: int) -> void:
	while b.result == "" and b.turn <= turns:
		b.auto_player_phase()
		b.end_player_phase()
		if b.result != "":
			break
		b.auto_enemy_phase()
		if b.result != "":
			break
		b.end_turn()


## what a battle is, as text, so two of them can be compared
func look(b) -> String:
	return JSON.stringify(b.to_dict(), "", true, true)


func check_setup(name: String, b) -> void:
	if not FileAccess.file_exists("res://maps/%s.webp" % b.v.layout):
		fail(name + ": no map picture " + b.v.layout)
	var taken := {}
	for u in b.all_units():
		if not FileAccess.file_exists("res://sprites/%s_%s.webp" % [u.sheet, u.team]) or not FileAccess.file_exists("res://sprites/%s.json" % u.sheet):
			fail("%s: no map sprite %s_%s" % [name, u.sheet, u.team])
		if u.gone or b.waves.size() and not u.alive():
			continue
		if not b.inside(u.pos) or b.ter(u.pos).foot >= 99:
			fail("%s: %s stands at %s, off the map or in a wall" % [name, u.name, u.pos])
		if taken.has(u.pos):
			fail("%s: %s and %s share %s" % [name, u.name, taken[u.pos], u.pos])
		taken[u.pos] = u.name
		if u.weapon == null and not u.noncombat and u.team in ["player", "enemy"]:
			fail("%s: %s has no weapon" % [name, u.name])
	if b.living("player").is_empty() or b.living("enemy").is_empty() and b.waves.is_empty():
		fail(name + ": a side is empty")


func check_battle(n: int, r: String, tally: Dictionary) -> void:
	var name := "ch%02d %s" % [n, r]
	var st = State.new()
	st.start_single(n, r)
	var b = Battle.new()
	b.setup(st, n)
	check_setup(name, b)

	# two turns in, save, load, and both must play on to the same end
	play(b, 2)
	if b.result != "":
		tally[b.result] += 1
		print("  %-14s %-5s turn %2d  %s" % [name, b.result, b.turn, b.reason])
		return
	var saved: Dictionary = DB.whole(JSON.parse_string(JSON.stringify(b.to_dict(), "", false, true)))
	var dice_at: int = b.dice.s
	var again = Battle.new()
	again.read_dict(st, saved)
	again.dice.s = dice_at
	if look(again) != look(b):
		fail(name + ": the loaded battle differs from the saved one")
	play(b, 30)
	play(again, 30)
	if look(again) != look(b):
		fail(name + ": the loaded battle played on differently")
	var res: String = b.result if b.result != "" else "unfinished"
	tally[res] += 1
	print("  %-14s %-5s turn %2d  %s" % [name, res, b.turn, b.reason])


func check_files() -> void:
	for s in ["attack", "cancel", "chapter_win", "confirm", "crit", "cursor", "defeat", "end_turn", "hit", "level_up", "menu_confirm", "menu_move", "miss", "select"]:
		if not FileAccess.file_exists("res://sounds/%s.wav" % s):
			fail("no sound " + s)
	var painted := 0
	for k in DB.people:
		if not FileAccess.file_exists("res://battle/%s.webp" % k):
			continue
		painted += 1
		var a: Dictionary = DB.read_json("res://battle/%s.json" % k)
		for m in ["stand", "attack", "critical", "dodge", "hurt", "death"]:
			if not a.moves.has(m) or a.moves[m].frames.is_empty():
				fail("battle/%s.json: no %s" % [k, m])
			for f in a.moves.get(m, {}).get("frames", []):
				if f < 0 or f >= a.cells.size():
					fail("battle/%s.json: %s points past its frames" % [k, m])
	print("painted fighters: ", painted)
	check_portraits()


## portraits/<key>.png, and class variants portraits/<key>__<look>.png for a look that person's class line can reach
func check_portraits() -> void:
	var Screens = load("res://screens.gd")
	var reach := {}                                  # base class -> looks its promotions can wear
	for k in DB.d.class_tree:
		var b: String = k
		while DB.d.class_tree[b].parent != "":
			b = DB.d.class_tree[b].parent
		reach[b] = reach.get(b, {})
		reach[b][DB.d.class_tree[k].sheet] = true
	var variants := 0
	for f in DirAccess.get_files_at("res://portraits"):
		if not f.ends_with(".png"):
			continue
		var parts := f.get_basename().split("__")
		if not DB.people.has(parts[0]):
			fail("portraits/%s: nobody is called %s" % [f, parts[0]])
			continue
		if parts.size() == 1:
			continue
		variants += 1
		var cls: String = DB.people[parts[0]].cls
		if not DB.d.class_tree.has(cls) or not reach.get(cls, {}).has(parts[1]):
			fail("portraits/%s: %s's class line never looks like a %s" % [f, parts[0], parts[1]])
		elif not FileAccess.file_exists("res://portraits/%s.png" % parts[0]):
			fail("portraits/%s: a variant without the person's own portrait" % f)
	# the lookup: the variant for a class of that look, else the person's own
	for k in DB.people:
		var own: String = Screens.portrait_path(k, DB.people[k].cls)
		if own != ("res://portraits/%s.png" % k if FileAccess.file_exists("res://portraits/%s.png" % k) else ""):
			fail("portrait of %s in their first class: %s" % [k, own])
		for c in DB.d.class_tree:
			var want := "res://portraits/%s__%s.png" % [k, DB.d.class_tree[c].sheet]
			var got: String = Screens.portrait_path(k, c)
			if FileAccess.file_exists(want) and got != want:
				fail("portrait of %s as %s: %s" % [k, c, got])
	print("portraits: %d people, %d class variants" % [DirAccess.get_files_at("res://portraits").size() - variants, variants])


func check_camp() -> void:
	var st = State.new()
	st.start("normal", 3)
	var who: String = st.army().filter(func(k): return not DB.people[k].lord and st.members[k].inventory.size() < 4)[0]
	var m: Dictionary = st.members[who]
	var stock: Array = st.shop_stock()
	if stock.is_empty():
		fail("the shop sells nothing")
	var gold: int = st.gold
	if st.buy(who, "potion") != "" or st.gold != gold - int(DB.d.items.potion.cost):
		fail("buying a potion")
	st.gold = 0
	if st.buy(who, "elixir") == "":
		fail("bought an elixir with no gold")
	var last: int = m.inventory.size() - 1
	if st.equip(who, last):
		fail("a potion was put in hand as a weapon")
	if st.promotions(who).any(func(p): return p.ok):
		fail("%s can be promoted at level %d without a seal" % [who, m.level])
	m.level = 10
	m.inventory.append("master_seal")
	var options: Array = st.promotions(who)
	if options.is_empty() or not options[0].ok:
		fail("%s cannot be promoted at level 10 with a seal: %s" % [who, options])
		return
	var total: int = m.stats.values().reduce(func(a, b): return a + b)
	st.promote(who, options[0].id)
	if m.cls != options[0].id or m.stats.values().reduce(func(a, b): return a + b) <= total or "master_seal" in m.inventory:
		fail("promotion did not change class, stats and seal: " + str(m))
	if not st.can_use(who, m.inventory[0]):
		fail("after promotion %s holds %s, which their class cannot use" % [who, m.inventory[0]])
	var back = State.new()
	back.read_dict(DB.whole(JSON.parse_string(JSON.stringify(st.to_dict(), "", false, true))))
	var was: Dictionary = st.to_dict()
	var now: Dictionary = back.to_dict()
	for k in was:
		if JSON.stringify(now.get(k), "", true, true) != JSON.stringify(was[k], "", true, true):
			fail("the campaign's %s changed through a save and load: %s -> %s" % [k, str(was[k]).left(200), str(now.get(k)).left(200)])
	print("camp: shop of %d, promoted %s to %s" % [stock.size(), who, m.cls])


func _init() -> void:
	DB.load_all()
	var part := 0
	var parts := 1
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--part="):
			var s := a.substr(7).split("/")
			part = int(s[0])
			parts = int(s[1])
	var t0 := Time.get_ticks_msec()
	if part == 0:
		check_files()
		check_camp()
	var tally := {"win": 0, "lose": 0, "unfinished": 0}
	var i := 0
	for c in DB.d.chapters:
		for r in DB.sorted(c.variants.keys(), func(k): return k):
			if i % parts == part:
				check_battle(int(c.number), r, tally)
			i += 1
	print("battles: ", tally)
	print("RESULT part %d/%d: %s (%d failures, %.1f s)" % [part, parts, "PASS" if failures.is_empty() else "FAIL",
		failures.size(), (Time.get_ticks_msec() - t0) / 1000.0])
	quit(0 if failures.is_empty() else 1)
