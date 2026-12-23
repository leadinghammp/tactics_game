extends SceneTree
## Every player character into every class of the tree (State.reclass):  godot --headless --path godot -s tests/reclass_test.gd
## For each of the 60 x 120 pairs: valid stats, a weapon in hand the class can use, and a battle unit with the class's
## map sprite, move, riding, armour, skills and growth, dressed from its line's base class; the sprite file exists and
## the portrait and side-view art resolve. A full cycle through all classes brings the stats back exactly.
## With --python=FILE it also compares stats and the weapon in hand with tests/test_reclass.py's dump.

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
const Battle = preload("res://core/battle.gd")
const Screens = preload("res://screens.gd")
const FightView = preload("res://fight_view.gd")

var failures: Array = []


func fail(what: String) -> void:
	if failures.size() < 40:
		printerr("FAIL ", what)
	failures.append(what)


func _init() -> void:
	DB.load_all()
	var t0 := Time.get_ticks_msec()
	var st = State.new()
	st.blank("single", 1)
	st.chapter = 28
	for k in DB.people:
		st.enlist(k, 28)
	var b = Battle.new()
	b.setup(st, 28)
	var fv = FightView.new()
	var classes: Array = DB.d.class_tree.keys()
	classes.sort()                                    # the Python test goes in the same order
	var python := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--python="):
			python = JSON.parse_string(FileAccess.get_file_as_string(a.substr(9)))
	var pairs := 0
	var art := {"own": 0, "promo": 0, "class": 0, "plain": 0}
	var faces := {"variant": 0, "own": 0, "sprite": 0}
	for key in DB.people:
		var first: Dictionary = st.members[key].duplicate(true)
		for cls in classes:
			if not st.reclass(key, cls):
				fail("%s -> %s refused" % [key, cls])
				continue
			pairs += 1
			var m: Dictionary = st.members[key]
			var c: Dictionary = DB.d.class_tree[cls]
			var tag := "%s as %s" % [key, cls]
			if m.cls != cls:
				fail(tag + ": class not set")
			for s in m.stats:
				if m.stats[s] < (1 if s == "hp" else 0):
					fail("%s: %s is %d" % [tag, s, m.stats[s]])
			if m.inventory.size() > DB.d.camp.carry:
				fail("%s: carries %d" % [tag, m.inventory.size()])
			if m.inventory.is_empty() or not st.can_use(key, m.inventory[0]):
				fail("%s: no usable weapon in hand (%s)" % [tag, m.inventory])
			elif c.get("element", "") != "" and not m.inventory.any(func(i): return DB.d.items[i].get("element") == c.element):
				fail("%s: a %s specialist without a %s tome" % [tag, c.name, c.element])
			var u = b.player_unit(key, Vector2i.ZERO)
			var base: Dictionary = DB.d.player_classes[c.line]
			if u.sheet != c.sheet or u.move != c.move or u.mounted != c.mounted or u.armoured != c.armoured:
				fail("%s: unit is %s/%d/%s/%s" % [tag, u.sheet, u.move, u.mounted, u.armoured])
			if u.kind != base.name.to_lower():
				fail("%s: kind %s, the line is %s" % [tag, u.kind, base.name])
			if c.tier > 0 and u.skills != c.skills:
				fail("%s: skills %s" % [tag, u.skills])
			if u.growth != c.growth.map(func(g): return DB.round_even(g * 100)):
				fail("%s: growth %s" % [tag, u.growth])
			if u.weapon == null or not DB.class_can_use(cls, m.inventory[0]):
				fail("%s: the unit holds no weapon of its class" % tag)
			if not FileAccess.file_exists("res://sprites/%s_player.webp" % c.sheet):
				fail("%s: no map sprite %s_player" % [tag, c.sheet])
			var face: String = Screens.portrait_path(key, cls)
			faces["sprite" if face == "" else ("variant" if "__" in face else "own")] += 1
			# the side view: own art only while the class looks like the first one; else the class's promo art,
			# then its class sheet, then the map sprite
			var f: Dictionary = fv._fighter(u, {u: u.hp})
			var own: Dictionary = fv._own_art(key)
			var same_look: bool = c.sheet == DB.d.class_tree[DB.people[key].cls].sheet
			var kind := "plain"
			if f.art.is_empty():
				kind = "plain"
			elif not own.is_empty() and f.art == own:
				kind = "own"
			elif f.art == fv._own_art("promo_" + cls):
				kind = "promo"
			else:
				kind = "class"
			art[kind] = art.get(kind, 0) + 1
			if same_look and not own.is_empty() and kind != "own":
				fail("%s: same look as before, but the side view is %s" % [tag, kind])
			if not same_look and kind == "own":
				fail("%s: a new look, but the side view keeps the old art" % tag)
			if python.has(key):
				var p: Dictionary = python[key].get(cls, {})
				var theirs := {}
				for s in p.get("stats", {}):
					theirs[s] = int(p.stats[s])
				var mine := {}
				for s in m.stats:
					mine[s] = int(m.stats[s])
				if theirs != mine or p.get("inv") != m.inventory:
					fail("%s: Python %s %s, Godot %s %s" % [tag, theirs, p.get("inv"), mine, m.inventory])
		# a reclassed member is saved and loaded as they are
		var saved = State.new()
		saved.read_dict(JSON.parse_string(JSON.stringify(st.to_dict())))
		if DB.whole(saved.members[key]) != DB.whole(st.members[key]):
			fail("%s: after save and load %s, was %s" % [key, saved.members[key], st.members[key]])
		st.reclass(key, first.cls)
		if st.members[key].stats != first.stats:
			fail("%s: after every class and back, %s became %s" % [key, first.stats, st.members[key].stats])
	fv.free()
	print("reclass: %d pairs; portraits %s; side view %s" % [pairs, faces, art])
	print("RESULT reclass: %s (%d failures, %.1f s)" % ["PASS" if failures.is_empty() else "FAIL", failures.size(),
		(Time.get_ticks_msec() - t0) / 1000.0])
	quit(0 if failures.is_empty() else 1)
