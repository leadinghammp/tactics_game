extends SceneTree
## Plays the real game through mouse, keys and buttons:
##   godot --headless --path godot -s tests/ui_test.gd -- --part=battle      one battle by hand, saving, camp
##   godot --headless --path godot -s tests/ui_test.gd -- --part=campaign    every screen of all 28 chapters
## Saves go to their own folder, never the player's.

const DB = preload("res://core/db.gd")
const Saves = preload("res://core/saves.gd")
const Dice = preload("res://core/dice.gd")
var main
var failures: Array = []


func expect(ok: bool, what: String) -> void:
	print("  %s %s" % ["ok  " if ok else "FAIL", what])
	if not ok:
		failures.append(what)


func click(tile: Vector2i, button := MOUSE_BUTTON_LEFT) -> void:
	var ev := InputEventMouseButton.new()
	ev.button_index = button
	ev.pressed = true
	ev.position = (Vector2(tile * 32) + Vector2(16, 16)) * main.zoom + main.cam
	root.push_input(ev, true)


func press(key: Key) -> void:
	var ev := InputEventKey.new()
	ev.keycode = key
	ev.pressed = true
	root.push_input(ev, true)


func until(mode: String, frames := 4000) -> bool:
	for i in frames:
		if main.mode == mode:
			return true
		if main.mode == "fight" and mode != "fight":
			main.fight.skip()
		await process_frame
	return false


## press the button on the open screen (or battle panel) whose text starts like this
func push(text: String, where = null) -> bool:
	for made in (where if where else main.screens).find_children("*", "Button", true, false):
		if made.text.begins_with(text) and not made.disabled and not made.is_queued_for_deletion():
			made.pressed.emit()
			await process_frame
			await process_frame
			return true
	return false


func words() -> String:
	return "\n".join(main.screens.find_children("*", "Label", true, false).map(func(l): return l.text))


## put a player unit next to an enemy; returns [unit, foe, the free tile between them]
func meet() -> Array:
	var b = main.b
	var me = b.living("player").filter(func(u): return not u.staff() and u.weapon.range[0] == 1)[0]
	for foe in b.living("enemy"):
		for d in b.DIRS:
			var spot: Vector2i = foe.pos + d
			if not b.inside(spot) or b.unit_at(spot) != null or b.ter(spot).foot > 2:
				continue
			for d2 in b.DIRS:
				var home: Vector2i = spot + d2
				if b.inside(home) and b.unit_at(home) == null and b.ter(home).foot < 99:
					me.pos = home
					me.at = Vector2(home)
					main.center_on(home)
					return [me, foe, spot]
	return []


func by_hand() -> void:
	expect("Fire & Wind" in words(), "the game opens on the title")
	expect(await push("Classes") and "Chevalier" in words() and "Duelist's Eye" in words(), "the title lists the classes")
	expect(await push("Savant") and "Runemaster" in words(), "each line of classes has its page")
	await push("Back")
	await push("New campaign")
	await push("Normal")
	expect("Chapter 1" in words() and "Who marches: 7" in words(), "a new campaign opens on the brief, with 7 people to march")
	expect(Saves.all().size() == 1, "the campaign is saved from the start")

	await push("Camp")
	var who: String = main.state.army()[0]
	var gold: int = main.state.gold
	await push("Shop")
	expect(await push("Potion"), "the shop sells a potion")
	expect(main.state.gold == gold - 100 and main.state.members[who].inventory.has("potion"), "it is paid for and carried")
	var other: String = main.state.army()[1]
	var had: int = main.state.members[other].inventory.count("potion")
	await push("Pack")
	var at: int = main.state.members[who].inventory.find("potion")
	var gives: Array = main.screens.find_children("*", "Button", true, false).filter(func(x): return x.text == "Give to...")
	if gives.size() > at:
		gives[at].pressed.emit()
		await process_frame
		await process_frame
	expect(await push(DB.person(other) + ","), "the pack offers to give the potion to %s" % DB.person(other))
	expect(not main.state.members[who].inventory.has("potion") and main.state.members[other].inventory.count("potion") == had + 1,
		"the potion changes hands")
	expect("gave the Potion to" in words(), "the camp says who gave what")
	main.state.members[who].level = 10
	main.state.gold = 5000
	main.state.members[who].inventory.append("master_seal")
	var before: int = main.state.members[who].stats.strength + main.state.members[who].stats.defence + main.state.members[who].stats.skill
	await push("Promote")
	var lists: Array = main.screens.find_children("*", "ItemList", true, false)
	expect(lists.size() and lists[0].get_item_text(main.state.army().find(who)).ends_with("can promote"),
		"the camp list marks the soldier who can promote")
	expect(await push("Promote to"), "a level 10 soldier with a Master Seal can be promoted")
	var m: Dictionary = main.state.members[who]
	expect(m.cls != DB.people[who].cls and m.stats.strength + m.stats.defence + m.stats.skill > before, "the class and stats change")
	expect(not "master_seal" in m.inventory and main.state.can_use(who, m.inventory[0]), "the seal is used up and the weapon in hand fits the class")
	var skill: Dictionary = DB.d.skills[DB.d.class_tree[m.cls].skills[0]]
	expect(skill.name in words(), "the camp shows the new class's skill, %s" % skill.name)
	for t in ["Bonds", "Pack", "Done"]:
		expect(await push(t), "camp: " + t)

	await push("To the field")
	expect(main.mode == "idle" and main.b != null, "the battle starts on your phase")
	var promoted: Array = main.b.sides.player.filter(func(u): return u.key == who)
	if promoted.size():
		expect(promoted[0].skills == DB.d.class_tree[m.cls].skills and skill.name in main.describe(promoted[0]),
			"the promoted soldier fights with the class's skill, and the panel says so")
	var met := meet()
	var me = met[0]
	var foe = met[1]
	var spot: Vector2i = met[2]
	var home: Vector2i = me.pos
	click(home)
	expect(main.mode == "selected" and main.sel == me, "clicking a unit selects it")
	expect(spot in main.reach, "its move range is shown")
	click(spot)
	expect(await until("action"), "clicking a blue tile walks there")
	expect(me.pos == spot, "the unit arrived")
	click(spot, MOUSE_BUTTON_RIGHT)
	expect(main.mode == "selected" and me.pos == home, "right-click takes the move back")
	click(spot)
	await until("action")
	me.hp -= 5
	await process_frame
	await process_frame
	expect(await push("Use Vulnerary", main.buttons) and me.hp == me.max_hp, "a vulnerary heals")
	click(foe.pos)
	expect(main.mode == "confirm", "clicking the enemy shows the forecast")
	press(KEY_ESCAPE)
	expect(main.mode == "action", "Esc leaves the forecast")
	click(foe.pos)
	var hp: int = foe.hp + me.hp
	click(foe.pos)
	expect(main.mode == "fight" and main.fight.visible, "a second click attacks, in the side view")
	var dealt: int = main.strikes.reduce(func(n, s): return n + s.dmg, 0)
	expect(hp - (foe.hp + me.hp) == dealt, "the damage shown is the damage taken (%d)" % dealt)
	for i in 6000:
		if main.mode != "fight":
			break
		await process_frame
	expect(main.mode == "idle", "the side view plays to its end by itself")
	expect(me.done or me.hp <= 0, "the unit has acted")

	await process_frame
	expect(await push("Save the battle", main.buttons), "the battle can be saved")
	var there: Array = main.b.all_units().map(func(u): return [u.uid, u.pos, u.hp, u.done, u.level, u.exp])
	main.leave_battle()
	main.screens.title()
	await push("Continue")
	expect(await push("The last battle save"), "the save is offered")
	expect(there == main.b.all_units().map(func(u): return [u.uid, u.pos, u.hp, u.done, u.level, u.exp]), "it comes back exactly as it was")

	main.change_setting("side_view", false)
	press(KEY_E)
	expect(main.mode == "ask", "E asks first while people can still act")
	press(KEY_E)
	expect(main.mode == "ai" or main.b.result != "", "a second E ends the turn")
	expect(await until("idle", 20000), "the enemy phase finishes and it is your turn again")
	expect(main.b.turn == 2, "turn 2 begins")
	main.b.dice = Dice.new(7)
	main.auto = true
	Engine.time_scale = 20.0
	while not (main.b.result != "" and main.mode == "over") and main.b.turn <= 12:
		await process_frame
	Engine.time_scale = 1.0
	expect(main.b.turn > 6, "auto-play plays on by itself (turn %d, %s)" % [main.b.turn, main.b.result if main.b.result else "going"])
	if main.b.result == "":
		main.b.finish("win", "a test")
		await until("over")
	await process_frame
	await push("Continue", main.buttons)
	expect("won" in words() or "lost" in words(), "the outcome is shown")

	# iron: a defeat closes the campaign
	main.leave_battle()
	main.new_campaign("iron")
	await push("To the field")
	main.save_battle()
	expect(main.b == null and "suspended" in words(), "Iron suspends and leaves")
	await push("Continue")
	expect(main.b != null and FileAccess.file_exists(main.run.file("suspend.json")), "Iron goes on keeping the battle while it is played")
	# closing the game without suspending must not start the chapter again, or change a roll
	var snap := func(): return [main.b.all_units().map(func(u): return [u.uid, u.pos, u.hp, u.done]), main.b.dice.s, main.b.turn]
	main.b.dice.next()
	main.b.living("player")[0].done = true
	main.to_idle()                                   # as when an action has finished
	var kept: Array = snap.call()
	main.leave_battle()
	main.screens.title()
	await push("Continue")
	expect(main.b != null and kept == snap.call(), "Iron: closing mid-battle resumes it as it was, with the same dice")
	main.end_turn()
	main.leave_battle()
	main.screens.title()
	await push("Continue")
	expect(main.b != null and main.mode == "ai", "Iron: closing after ending the turn resumes the others' phase")
	expect(await until("idle", 20000) and main.b.turn == 2, "and then turn 2 begins")
	main.b.finish("lose", "a test")
	await until("over")
	main.leave_battle()
	main.screens.title()
	await push("Continue")
	await until("over")
	expect(main.b != null and main.b.result == "lose", "Iron: closing on the defeat banner cannot take the last move back")
	await process_frame
	await push("Continue", main.buttons)
	expect("campaign is over" in words() and main.run.closed(), "losing ends an Iron campaign")
	main.new_campaign("hardcore")
	await push("To the field")
	main.b.finish("lose", "a test")
	await until("over")
	await process_frame
	await push("Continue", main.buttons)
	expect(not FileAccess.file_exists(main.run.file("suspend.json")), "Hardcore: a lost battle is not kept")
	expect(await push("Start the chapter again") and "Chapter 1" in words(), "Hardcore starts the chapter again")

	# a won chapter stays won: quitting on the results screen must not bring back its start
	await push("To the field")
	main.b.finish("win", "a test")
	await until("over")
	await process_frame
	await push("Continue", main.buttons)
	var won_at: int = main.state.chapter
	main.screens.title()
	await push("Continue")
	expect(main.b == null and not ("Chapter %d:" % won_at) in words() and main.state.chapter == won_at
		and main.state.history.any(func(e): return e[0] == "chapter" and e[1] == won_at),
		"Hardcore: after quitting on the results screen, Continue resumes after the won battle")


func whole_campaign() -> void:
	main.new_campaign("normal")
	main.state.seed_value = 5
	var chapters := {}
	var visited := {}
	for step in 600:
		var text := words()
		if main.b != null:
			chapters[main.b.n] = main.b.v.layout
			main.b.finish("win", "a test")
			await until("over")
			await process_frame
			await push("Continue", main.buttons)
			continue
		var done := false
		for next in [["To the field", "brief"], ["March on", "beliefs"], ["Continue", "result"], ["Back ", "divided"]]:
			if await push(next[0]):
				visited[next[1]] = visited.get(next[1], 0) + 1
				done = true
				break
		if done:
			continue
		if "march home" in text:
			visited["ending"] = 1
			break
		var made: Array = main.screens.find_children("*", "Button", true, false)      # a crossroads: only its options
		visited["crossroads"] = visited.get("crossroads", 0) + 1
		made[step % made.size()].pressed.emit()
		await process_frame
	expect(chapters.size() == 28, "all 28 chapters were fought (%d)" % chapters.size())
	expect(visited.get("crossroads", 0) == 15, "all 15 crossroads were met (%d)" % visited.get("crossroads", 0))
	expect(visited.has("ending"), "the ending was reached")
	expect(main.state.gold == 500 + 100 * 28 * 29 / 2, "gold was paid for every chapter (%d)" % main.state.gold)
	expect(main.run.closed(), "the finished campaign is closed")
	print("  screens: ", visited, ", army of ", main.state.army().size())


func sweep(path: String) -> void:
	if not DirAccess.dir_exists_absolute(path):
		return
	for d in DirAccess.get_directories_at(path):
		sweep(path.path_join(d))
	for f in DirAccess.get_files_at(path):
		DirAccess.remove_absolute(path.path_join(f))
	DirAccess.remove_absolute(path)


func _init() -> void:
	Engine.max_fps = 0
	var campaign := "--part=campaign" in OS.get_cmdline_user_args()
	Saves.root = "user://test_campaign" if campaign else "user://test_battle"
	sweep(Saves.root)
	main = load("res://main.tscn").instantiate()
	main.keep_settings = false
	root.add_child(main)
	await process_frame
	if campaign:
		await whole_campaign()
	else:
		await by_hand()
	sweep(Saves.root)
	print("UI RESULT: %s (%d failures)" % ["PASS" if failures.is_empty() else "FAIL", failures.size()])
	quit(0 if failures.is_empty() else 1)
