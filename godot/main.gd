extends Node2D
## The game: runs the campaign from screen to screen, and plays battles on the map.
## Rules are in core/, menus and story screens in screens.gd, the side-view battle in fight_view.gd.

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
const Battle = preload("res://core/battle.gd")
const Dice = preload("res://core/dice.gd")
const Saves = preload("res://core/saves.gd")
const Screens = preload("res://screens.gd")
const FightView = preload("res://fight_view.gd")
const Sound = preload("res://sound.gd")
const RichLabel = preload("res://rich_label.gd")
const T := 32
const PANEL := 330
const AILMENT := {"poison": Color("#9be35a"), "weaken": Color("#f0a040"), "hex": Color("#c070ff"), "slow": Color("#60b8ff")}
const COL := {"player": Color("#5c98ff"), "enemy": Color("#ff5a48"), "ally": Color("#63c96f"),
	"neutral": Color("#b9b29f"), "npc": Color("#e7be5e")}
const CLASH := [["windup", "block"], ["slash", "block"], ["follow", "parry"], ["parry", "windup"]]
const SETTINGS := "user://settings.json"

var settings := {"side_view": true, "volume": 0.7}
var keep_settings := true         # tests leave the player's settings alone
var state = null                  # the campaign (core/state.gd)
var run = null                    # its save folder (core/saves.gd), null for a single battle
var b = null                      # the battle being fought (core/battle.gd)

var map_tex: Texture2D
var sheets := {}                  # "soldier_enemy" -> texture
var atlases := {}                 # "soldier" -> frame rectangles

## screen, idle, selected, moving, action, confirm, ask, strike, fight, ai, over
var mode := "screen"
var sel = null
var start_pos := Vector2i.ZERO
var reach: Array = []
var red: Array = []
var hover := Vector2i(-1, -1)
var target = null
var cam := Vector2.ZERO
var zoom := 2
var walking := {}                 # {unit, path, t, then}
var strikes: Array = []
var strike_t := 0.0
var ai_queue: Array = []
var ai_stage := ""
var peril = null                  # the reach overlay: tiles enemies in sight could strike
var show_danger := false
var seen = null                   # tiles in sight under fog, or null
var notes: Array = []             # the last few things that happened
var clock := 0.0
var auto := false

var screens
var fight
var sound
var side_panel: Panel
var head: Label
var info_label                     # rich_label.gd
var buttons: VBoxContainer
var button_key := ""
var banner: Label
var banner_t := 0.0


func _ready() -> void:
	DB.load_all()
	var kept = Saves.read(SETTINGS) if keep_settings else null
	if kept != null:
		settings.merge(kept, true)
	sound = Sound.new()
	add_child(sound)
	sound.volume = settings.volume
	_build_ui()
	screens.title()
	if "--self-test" in OS.get_cmdline_user_args():
		_self_test()


## FireAndWind.exe -- --self-test : the shipped game plays chapter 1 by itself for up to 20 turns, says how it went
## and quits. Auto-play can wander without finishing (as in Python), so reaching turn 20 also passes.
## Add --shots=FOLDER (in a window, not --headless) to save the title, the battle and a side-view fight as pictures.
func _self_test() -> void:
	var shots := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			shots = a.substr(8)
	keep_settings = false
	settings.side_view = shots != ""
	if shots == "":
		Engine.max_fps = 0             # no screen to wait for
	else:
		DirAccess.make_dir_recursive_absolute(shots)
		await _shot(shots, "title")
		screens.classes("templar")
		await _shot(shots, "classes")
		state = State.new()            # a campaign that is never saved: run stays null
		state.start("normal", 1)
		screens.brief()
		await _shot(shots, "brief")
		screens.camp()
		await _shot(shots, "camp")
		var who: String = state.army()[1]
		state.members[who].level = 10
		state.members[who].inventory.append("master_seal")
		screens.camp(who, "Promote")
		await _shot(shots, "promote")
		screens.sentiment(Callable(), "Back")
		await _shot(shots, "beliefs")
	Engine.time_scale = 20.0           # no need to wait for the walking and the blows
	single_battle(1, "*")
	b.dice = Dice.new(7)
	if shots != "":
		var lead = b.sides.player[0]                 # show a promoted soldier: its skills, aura and an ailment
		var was: Array = [lead.skills, lead.title]
		lead.skills = DB.d.class_tree.marshal.skills.duplicate()
		lead.title = "Marshal"
		lead.status = {"hex": 2}
		select(lead)
		hover = lead.pos
		await _shot(shots, "battle")
		lead.status = {}
		lead.skills = was[0]
		lead.title = was[1]
		to_idle()
	auto = true
	var fought := false
	while b != null and b.result == "" and b.turn <= 20:
		if shots != "" and mode == "fight" and not fought:
			fought = true
			Engine.time_scale = 1.0
			for i in 25:
				await get_tree().process_frame
			await _shot(shots, "fight")
			Engine.time_scale = 20.0
		await get_tree().process_frame
	var ok: bool = b != null
	print("SELF TEST: %s, chapter 1 %s on turn %d" % ["PASS" if ok else "FAIL", b.result if ok and b.result != "" else "still going", b.turn if ok else 0])
	get_tree().quit(0 if ok else 1)


func _shot(folder: String, name: String) -> void:
	for i in 10:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(folder.path_join(name + ".png"))


func change_setting(what: String, value) -> void:
	settings[what] = value
	sound.volume = settings.volume
	if keep_settings:
		Saves.write(SETTINGS, settings)


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var theme := Screens.make_theme()
	side_panel = Panel.new()
	side_panel.theme = theme
	side_panel.position = Vector2(1280 - PANEL, 0)
	side_panel.size = Vector2(PANEL, 720)
	side_panel.visible = false
	layer.add_child(side_panel)
	var col := VBoxContainer.new()
	col.position = Vector2(14, 10)
	col.size = Vector2(PANEL - 28, 700)
	side_panel.add_child(col)
	head = Label.new()
	head.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(head)
	info_label = RichLabel.new()
	info_label.color = Screens.TEXT
	info_label.clip_contents = true
	info_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	col.add_child(info_label)
	buttons = VBoxContainer.new()
	buttons.add_theme_constant_override("separation", 4)
	col.add_child(buttons)
	banner = Label.new()
	banner.position = Vector2(0, 300)
	banner.size = Vector2(1280 - PANEL, 60)
	banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.add_theme_font_size_override("font_size", 40)
	banner.add_theme_constant_override("outline_size", 12)
	banner.add_theme_color_override("font_outline_color", Color("#12161f"))
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	banner.visible = false
	layer.add_child(banner)
	fight = FightView.new()
	fight.sheets = sheets
	fight.atlases = atlases
	fight.sound = sound
	fight.finished.connect(after_strikes)
	layer.add_child(fight)
	screens = Screens.new()
	screens.main = self
	screens.theme = theme
	layer.add_child(screens)


func set_buttons(entries: Array) -> void:
	var key := str(entries.map(func(e): return e[0]))
	if key == button_key:
		return
	button_key = key
	for c in buttons.get_children():
		c.queue_free()
	for e in entries:
		var made := Button.new()
		made.text = e[0]
		made.custom_minimum_size = Vector2(0, 34)
		made.focus_mode = Control.FOCUS_NONE
		made.pressed.connect(e[1])
		buttons.add_child(made)


func say(text: String) -> void:
	notes.append(text)
	while notes.size() > 5:
		notes.pop_front()


func show_banner(text: String) -> void:
	banner.text = text
	banner.visible = true
	banner_t = 1.1


# ── the campaign, from screen to screen ──────────────────────────────────
func new_campaign(play_mode: String) -> void:
	state = State.new()
	state.start(play_mode, int(Time.get_unix_time_from_system()) % 100000)
	run = Saves.new()
	run.begin(state)
	screens.brief()


func load_run(from, which: String) -> void:
	var got: Dictionary = from.open(which)
	run = from
	state = got.state
	if got.battle != null:
		start_battle([], got.battle, got)
	elif which.begins_with("ch") or which == "after.json":      # saved when the chapter was won: pick up at its aftermath
		after_result()
	else:
		screens.brief()


func single_battle(chapter: int, route: String) -> void:
	state = State.new()
	state.start_single(chapter, route)
	run = null
	start_battle()


func after_battle() -> void:
	var won: bool = b.result == "win"
	var why: String = b.reason
	var fought = b
	leave_battle()
	if run == null:
		screens.battle_list("%s: %s." % ["Victory" if won else "Defeat", why])
		return
	if not won:
		defeat(why)
		return
	var out: Dictionary = fought.outcome()
	var paid: int = state.gold
	var joined: Array = state.finish_chapter(out)
	if state.over:
		defeat(state.over_reason)
		return
	run.chapter_done(state)
	screens.result({"why": why, "turns": fought.turn, "joined": joined, "fallen": out.dead, "gold": state.gold - paid})


func after_result() -> void:
	if state.chapter >= 28:
		run.finished()
		sound.play("chapter_win")
		screens.ending()
	elif not state.crossroads().is_empty():
		screens.crossroads()
	else:
		after_crossroads()


func after_crossroads() -> void:
	if state.belief.divided():
		screens.divided()
	else:
		screens.sentiment(next_chapter)


func next_chapter() -> void:
	state.advance()
	state.events.clear()
	run.chapter_start(state)
	screens.brief()


func defeat(why: String) -> void:
	sound.play("defeat")
	if state.mode == "iron":
		screens.summary(run.close(state, why))
	else:
		if state.mode == "hardcore":
			run.lost()
		screens.game_over(why)


# ── entering and leaving a battle ────────────────────────────────────────
## saved: a battle's dictionary; resume: what Saves.open gave with it (the dice and whose phase it was)
func start_battle(deploy: Array = [], saved = null, resume := {}) -> void:
	b = Battle.new()
	if saved != null:
		b.read_dict(state, saved)
	else:
		b.setup(state, 0, deploy)
	b.dice = Dice.new(int(Time.get_unix_time_from_system() * 1000) % 2000000011)
	if resume.get("dice") != null:
		b.dice.s = int(resume.dice)                 # the same rolls as before the game was closed
	map_tex = DB.load_png("res://maps/%s.webp" % b.v.layout)
	place_all()
	screens.close()
	side_panel.visible = true
	notes.clear()
	walking = {}
	strikes = []
	ai_queue = []
	auto = false
	zoom = 2
	button_key = "-"
	to_idle()
	var lead: Array = b.living("player")
	center_on(lead[0].pos if lead.size() else Vector2i.ZERO)
	show_banner("Turn %d" % b.turn)
	if resume.get("phase") == "ai":
		_keep("ai")
		_others_move()


func leave_battle() -> void:
	b = null
	mode = "screen"
	auto = false
	ai_stage = ""
	ai_queue = []
	side_panel.visible = false
	banner.visible = false
	fight.visible = false
	queue_redraw()


func place_all() -> void:
	for u in b.all_units():
		u.at = Vector2(u.pos)
	seen = b.visible()


func save_battle() -> void:
	run.save_battle(state, b)
	if state.mode == "normal":
		say("Battle saved.")
	else:
		leave_battle()
		screens.title("Battle suspended. Continue it from here.")


func sheet_of(u) -> Texture2D:
	var k := "%s_%s" % [u.sheet, u.team]
	if not sheets.has(k):
		sheets[k] = DB.load_png("res://sprites/%s.webp" % k)
		atlases[u.sheet] = DB.read_json("res://sprites/%s.json" % u.sheet)
	return sheets[k]


## can the player see this unit? Fog and night hide enemies and neutrals
func shown(u) -> bool:
	return seen == null or not u.team in ["enemy", "neutral"] or seen.has(u.pos)


func unit_seen(p: Vector2i):
	var u = b.unit_at(p) if b.inside(p) else null
	return u if u != null and shown(u) else null


# ── camera ───────────────────────────────────────────────────────────────
func view_size() -> Vector2:
	return Vector2(1280 - PANEL, 720)


func clamp_cam() -> void:
	var size := Vector2(b.w, b.h) * T * zoom
	for i in 2:
		var spare: float = view_size()[i] - size[i]
		cam[i] = spare / 2 if spare >= 0 else clampf(cam[i], spare, 0)
	cam = cam.round()


func center_on(p: Vector2i) -> void:
	cam = view_size() / 2 - Vector2(p * T + Vector2i(16, 16)) * zoom
	clamp_cam()


func keep_visible(p: Vector2i) -> void:
	var s := Vector2(p * T) * zoom + cam
	if not Rect2(Vector2(32, 32), view_size() - Vector2(96, 96)).has_point(s):
		center_on(p)


func tile_under(screen: Vector2) -> Vector2i:
	if screen.x >= view_size().x:
		return Vector2i(-1, -1)
	return Vector2i(((screen - cam) / (T * zoom)).floor())


# ── input ────────────────────────────────────────────────────────────────
func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed and mode == "fight" and ev.keycode in [KEY_ESCAPE, KEY_SPACE, KEY_ENTER]:
		fight.skip()
		return
	if b == null or mode in ["screen", "fight"]:
		return
	if ev is InputEventMouseMotion:
		if ev.button_mask & MOUSE_BUTTON_MASK_MIDDLE:
			cam += ev.relative
			clamp_cam()
		hover = tile_under(ev.position)
	elif ev is InputEventMouseButton and ev.pressed:
		if ev.button_index == MOUSE_BUTTON_LEFT:
			click(tile_under(ev.position))
		elif ev.button_index == MOUSE_BUTTON_RIGHT:
			cancel()
		elif ev.button_index == MOUSE_BUTTON_WHEEL_UP or ev.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			var p := tile_under(ev.position)
			zoom = 2 if ev.button_index == MOUSE_BUTTON_WHEEL_UP else 1
			center_on(p if b.inside(p) else Vector2i(b.w / 2, b.h / 2))
	elif ev is InputEventKey and ev.pressed:
		match ev.keycode:
			KEY_ESCAPE:
				cancel()
			KEY_E:
				if mode == "idle":
					ask_end_turn()
				elif mode == "ask":
					end_turn()
			KEY_R:
				toggle_danger()
			KEY_TAB:
				next_unit()
			_:
				var d: Vector2 = {KEY_LEFT: Vector2(1, 0), KEY_A: Vector2(1, 0), KEY_RIGHT: Vector2(-1, 0),
					KEY_D: Vector2(-1, 0), KEY_UP: Vector2(0, 1), KEY_W: Vector2(0, 1), KEY_DOWN: Vector2(0, -1),
					KEY_S: Vector2(0, -1)}.get(ev.keycode, Vector2.ZERO)
				cam += d * T * zoom * 2
				clamp_cam()


func click(p: Vector2i) -> void:
	if not b.inside(p):
		return
	var u = unit_seen(p)
	if mode in ["idle", "selected"] and u != null and u != sel:
		select(u)
	elif mode == "selected" and sel.team == "player" and not sel.done and p in reach:
		start_pos = sel.pos
		walk(sel, p, after_move)
	elif mode == "action" and u != null:
		if u in targets():
			target = u
			mode = "confirm"
			sound.play("confirm")
		elif u in b.patients_from(sel, sel.pos):
			perform(sel, {"kind": "heal", "dest": sel.pos, "target": u})
		elif u == sel:
			wait()
	elif mode == "confirm" and u == target:
		attack()


func next_unit() -> void:
	if not mode in ["idle", "selected"]:
		return
	var ready: Array = b.living("player").filter(func(u): return not u.done)
	if ready.size():
		var u = ready[(ready.find(sel) + 1) % ready.size()]
		center_on(u.pos)
		select(u)


func targets() -> Array:
	return b.targets_from(sel, sel.pos).filter(shown)


func select(u) -> void:
	sel = u
	mode = "selected"
	sound.play("select")
	reach = b.moves(u) if not u.done else []
	red = []
	if u.weapon != null and not u.staff():
		var inside := {}
		for p in reach:
			inside[p] = true
		var hit := {}
		var r: Array = b.reach_of(u)
		var hi: int = r[1]
		for p in reach:
			for dy in range(-hi, hi + 1):
				for dx in range(absi(dy) - hi, hi - absi(dy) + 1):
					var q: Vector2i = p + Vector2i(dx, dy)
					if absi(dx) + absi(dy) >= r[0] and b.inside(q) and not inside.has(q):
						hit[q] = true
		red = hit.keys()


func after_move() -> void:
	mode = "action"
	reach = []
	seen = b.visible()
	peril = null                       # what is in sight may have changed
	red = (targets() + b.patients_from(sel, sel.pos) + b.talkers_near(sel)).map(func(t): return t.pos)


func cancel() -> void:
	if mode in ["confirm", "action", "selected", "ask"]:
		sound.play("cancel")
	if mode == "confirm":
		mode = "action"
		target = null
	elif mode == "action":
		sel.pos = start_pos
		sel.at = Vector2(start_pos)
		seen = b.visible()
		select(sel)
	elif mode in ["selected", "ask"]:
		to_idle()


func to_idle() -> void:
	mode = "idle"
	sel = null
	target = null
	reach = []
	red = []
	peril = null
	_keep()


## Hardcore and Iron keep the battle after every action and turn, so closing the game cannot undo anything
func _keep(phase := "player") -> void:
	if run != null and b != null and ai_stage == "" and state.mode != "normal":     # a decided result is kept too
		run.save_battle(state, b, phase)


func wait() -> void:
	sel.done = true
	to_idle()


func attack() -> void:
	perform(sel, {"kind": "attack", "dest": sel.pos, "target": target})


func use_item(index: int) -> void:
	var called: String = DB.d.items[sel.items[index]].name
	say("%s uses a %s: +%d HP." % [sel.name, called, b.use_item(sel, index)])
	sound.play("confirm")


func swap_weapon(item: String) -> void:
	b.hold_weapon(sel, item)
	sound.play("select")
	after_move()


func toggle_danger() -> void:
	show_danger = not show_danger
	peril = null


func ask_end_turn() -> void:
	if b.living("player").any(func(u): return not u.done):
		mode = "ask"
		sel = null
	else:
		end_turn()


func end_turn() -> void:
	to_idle()
	sound.play("end_turn")
	b.end_player_phase()
	_keep("ai")
	_others_move()


## the allies' and then the enemies' phase
func _others_move() -> void:
	mode = "ai"
	ai_stage = "ally"
	ai_queue = b.living("ally") if b.result == "" else []


## Carry out what a unit has decided, and show it. The unit is already standing on p.dest.
func perform(u, p: Dictionary) -> void:
	var numbers := {}
	var before := {}
	if p.target != null:
		before = {u: u.hp, p.target: p.target.hp}
		keep_visible(u.pos)
	if p.kind == "attack":
		numbers = b.forecast(u, p.target, p.dest)
	elif p.kind == "talk":
		say("%s talks %s round." % [u.name, p.target.name])
		sound.play("level_up")
	elif p.kind == "leave":
		say("%s flees the field." % u.name)
	strikes = b.act(u, p)
	seen = b.visible()
	if strikes.is_empty():
		after_strikes()
		return
	for s in strikes:
		s.by.facing = facing(s.on.pos - s.by.pos)
	red = []
	strike_t = 0.0
	if p.kind == "attack" and settings.side_view and (shown(u) and shown(p.target)):
		mode = "fight"
		sheet_of(u)
		sheet_of(p.target)
		fight.play(strikes, numbers, before, b.lay.biome)
	else:
		mode = "strike"
		sound.play("confirm" if p.kind == "heal" else ("crit" if strikes[0].crit else ("hit" if strikes[0].hit else "miss")))


func after_strikes() -> void:
	for s in strikes:
		for k in s.get("skills", []):
			say("%s: %s." % [s.by.name, DB.d.skills[k].name])
	strikes = []
	for line in b.news:
		say(line)
		if "reaches level" in line:
			sound.play("level_up")
	b.news.clear()
	var back := ai_stage != ""
	to_idle()
	if back:
		mode = "ai"


func facing(d: Vector2i) -> String:
	if absi(d.x) > absi(d.y):
		return "right" if d.x > 0 else "left"
	return "down" if d.y >= 0 else "up"


func walk(u, dest: Vector2i, then: Callable) -> void:
	var path: Array = b.path_to(u, dest)
	u.pos = dest
	walking = {"unit": u, "path": path, "t": 0.0, "then": then}
	mode = "moving"


# ── time ─────────────────────────────────────────────────────────────────
func _process(delta: float) -> void:
	clock += delta
	if banner.visible:
		banner_t -= delta
		banner.modulate.a = clampf(banner_t * 3, 0, 1)
		banner.visible = banner_t > 0
	if b == null:
		return
	if not walking.is_empty():
		_step_walk(delta)
	elif mode == "strike":
		strike_t += delta
		if strike_t > 0.6:
			strike_t = 0.0
			strikes.pop_front()
			if strikes.is_empty():
				after_strikes()
			else:
				sound.play("crit" if strikes[0].crit else ("hit" if strikes[0].hit else "miss"))
	elif mode == "ai":
		_step_ai()
	elif auto and mode == "idle" and b.result == "":
		_step_auto()
	if b == null:
		return
	if b.result != "" and mode in ["idle", "ai", "ask", "selected"]:
		mode = "over"
		ai_stage = ""
		_keep()                                     # closing on the banner cannot bring back the last move
		show_banner("Victory" if b.result == "win" else "Defeat")
		if b.result == "win":
			sound.play("chapter_win")
	_refresh_panel()
	queue_redraw()


func _step_walk(delta: float) -> void:
	var u = walking.unit
	walking.t += delta * 9.0
	var i := int(walking.t)
	if i >= walking.path.size() - 1:
		u.at = Vector2(u.pos)
		var then: Callable = walking.then
		walking = {}
		then.call()
		return
	var from: Vector2i = walking.path[i]
	var to: Vector2i = walking.path[i + 1]
	u.at = Vector2(from).lerp(Vector2(to), walking.t - i)
	u.facing = facing(to - from)


func _step_ai() -> void:
	if b.result != "":
		return
	while ai_queue.size() and not ai_queue[0].alive():
		ai_queue.pop_front()
	if ai_queue.is_empty():
		if ai_stage == "ally":
			ai_stage = "enemy"
			ai_queue = b.begin_enemy_phase()
			place_all()
			show_banner("Enemy phase")
			for line in b.news:
				say(line)
			b.news.clear()
			return
		ai_stage = ""
		b.end_turn()
		to_idle()
		seen = b.visible()
		if b.result == "":
			show_banner("Turn %d" % b.turn)
			var lead: Array = b.living("player")
			if lead.size():
				keep_visible(lead[0].pos)
		return
	var u = ai_queue.pop_front()
	var p: Dictionary = b.plan(u)
	if p.kind != "idle":
		_go(u, p)


func _step_auto() -> void:
	var omniscient: Dictionary = b.danger()          # auto-play plays as the tests and Python do, seeing everything
	for u in b.auto_order():
		if not u.done:
			var p: Dictionary = b.auto_plan(u, omniscient)
			u.done = true
			if p.kind != "idle":
				_go(u, p)
				return
	end_turn()


## walk to where the plan says, then do it; out of sight it just happens
func _go(u, p: Dictionary) -> void:
	var hidden: bool = not shown(u) and seen != null and not seen.has(p.dest)
	if p.dest == u.pos or hidden:
		u.pos = p.dest
		u.at = Vector2(p.dest)
		perform(u, p)
		return
	keep_visible(u.pos)
	walk(u, p.dest, func(): perform(u, p))


# ── panel ────────────────────────────────────────────────────────────────
func describe(u) -> String:
	var out := "[color=#%s]%s[/color]%s\n%s, level %d%s\nHP %d / %d   Move %d\n%s\nStr %d  Mag %d  Skl %d  Spd %d\nLck %d  Def %d  Res %d\n" % [
		COL[u.team].to_html(false), u.name, "  (lord)" if u.lord else "", u.title, u.level,
		", %d exp" % u.exp if u.team == "player" and u.key != "" else "", u.hp, u.max_hp, u.move,
		u.weapon.name if u.weapon != null else "unarmed", u.strength, u.magic, u.skill, u.speed, u.luck, u.defence, u.resistance]
	for s in u.skills:
		out += "[color=#7fd08a]%s[/color]: %s\n" % [DB.d.skills[s].name, DB.d.skills[s].text]
	for s in u.status:
		out += "[color=#ee7a68]%s[/color] (%d more): %s\n" % [DB.d.statuses[s].name, u.status[s], DB.d.statuses[s].text]
	if u.talk_key != "" and u.team == "enemy":
		out += "[color=#e7be5e]Would listen, if the right person stood beside them.[/color]\n"
	if u.team == "neutral":
		out += "[color=#b9b29f]Stands apart. Attack one and the rest of %s turn on you.[/color]\n" % DB.d.factions[u.faction].name
	return out


func _forecast_text(t) -> String:
	var f: Dictionary = b.forecast(sel, t, sel.pos)
	var c: Dictionary = f.counter
	var line := func(who, n):
		var times: int = b.blows(n)
		return "%s: hit %d%%  damage %d%s  crit %d%%\n" % [who.name, n.hit, n.dmg, " x%d" % times if times > 1 else "", n.crit]
	var out: String = "[b]Forecast[/b]\n" + line.call(sel, f)
	out += "%s cannot strike back\n" % t.name if c.is_empty() else line.call(t, c)
	if f.edge != 0:
		out += "[color=#c9c2ae]Your weapon has the %s.[/color]\n" % ("edge" if f.edge > 0 else "worse of it")
	var gap: int = b.dist(sel.pos, t.pos)
	var mine: Array = b.active_skills(sel, t, true, sel.pos, gap)
	var theirs: Array = b.active_skills(t, sel, false, t.pos, gap)
	if mine.size():
		out += "[color=#7fd08a]At work for you: %s.[/color]\n" % ", ".join(mine)
	if theirs.size():
		out += "[color=#ee7a68]At work for %s: %s.[/color]\n" % [t.name, ", ".join(theirs)]
	var help: Array = b.support_for(sel, sel.pos)
	if help[0] > 0:
		out += "[color=#c9c2ae]Partners beside you: +%d hit, +%d avoid.[/color]\n" % [help[0], help[1]]
	return out


func _refresh_panel() -> void:
	var names := {"idle": "Your phase", "selected": "Your phase", "moving": "", "action": "Choose a target, or wait",
		"confirm": "Confirm the attack", "ask": "End the turn?", "strike": "", "fight": "", "ai": "Enemy phase", "over": "The battle is over"}
	head.text = "Chapter %d: %s\n%s\nTurn %d%s   %s" % [b.n, b.ch.title, b.text(), b.turn,
		" of %d" % b.v.turns if b.v.turns > 0 else "", names.get(mode, "")]
	var under = unit_seen(hover)
	var out := ""
	if mode == "over":
		out = "[font_size=28]%s[/font_size]\n%s." % ["Victory" if b.result == "win" else "Defeat", b.reason]
	elif mode == "confirm":
		out = _forecast_text(target) + "\n" + describe(target)
	elif mode == "action" and under != null and under in targets():
		out = _forecast_text(under) + "\n" + describe(under)
	elif mode == "ask":
		var idle: Array = b.living("player").filter(func(u): return not u.done).map(func(u): return u.name)
		out = "Still to act: %s." % ", ".join(idle)
	else:
		var u = under if under != null else sel
		if u != null:
			out = describe(u)
		if b.inside(hover):
			var t: Dictionary = b.ter(hover)
			out += "\n%s: defence %d, avoid %d%s" % [t.name, t.defence, t.avoid, ", heals %d%% a turn" % t.heal if t.heal > 0 else ""]
	if notes.size():
		out += "\n\n[color=#c9c2ae]%s[/color]" % "\n".join(notes)
	if mode in ["idle", "selected"] and b.turn == 1:
		out += "\n\n[color=#8d97a6]Click a unit, then a blue tile. Right-click or Esc steps back. Tab finds the next unit, R shows enemy reach, E ends the turn. The wheel zooms, arrows pan.[/color]"
	if info_label.text != out:
		info_label.text = out
	set_buttons(_buttons())


func _buttons() -> Array:
	var out: Array = []
	match mode:
		"over":
			return [["Continue", after_battle]]
		"confirm":
			return [["Attack", attack], ["Back", cancel]]
		"ask":
			return [["End the turn", end_turn], ["Keep playing", cancel]]
		"action":
			for t in b.talkers_near(sel):
				out.append(["Talk to %s" % t.name, func(): perform(sel, {"kind": "talk", "dest": sel.pos, "target": t})])
			if sel.key != "":
				for i in sel.items.size():
					var it: Dictionary = DB.d.items[sel.items[i]]
					if it.has("effect") and sel.hp < sel.max_hp:
						out.append(["Use %s (+%d HP)" % [it.name, it.effect_amount + b.item_bonus(sel)], use_item.bind(i)])
					elif i > 0 and DB.class_can_use(sel.cls, sel.items[i]):
						out.append(["Hold the %s" % it.name, swap_weapon.bind(sel.items[i])])
			return out + [["Wait", wait], ["Take back the move", cancel]]
		"idle", "selected":
			out = [["End turn", ask_end_turn], ["Hide enemy reach" if show_danger else "Show enemy reach", toggle_danger]]
			if run != null:
				out.append(["What the army believes", func(): screens.sentiment(Callable(), "Back")])
				out.append(["Save the battle" if state.mode == "normal" else "Suspend and leave", save_battle])
	out.append(["Stop auto-play" if auto else "Auto-play", func(): auto = not auto])
	if mode in ["idle", "selected"]:
		out.append(["Side-view battles: on" if settings.side_view else "Side-view battles: off",
			func(): change_setting("side_view", not settings.side_view)])
		out.append(["Leave without saving", func():
			leave_battle()
			screens.title()])
	return out


# ── drawing ──────────────────────────────────────────────────────────────
func _draw() -> void:
	if b == null:
		return
	draw_rect(Rect2(Vector2.ZERO, view_size()), Color("#141b16"))
	draw_set_transform(cam, 0, Vector2(zoom, zoom))
	draw_texture(map_tex, Vector2.ZERO)
	for p in b.goals + b.exits:
		draw_rect(Rect2(Vector2(p * T), Vector2(T, T)), Color(0.91, 0.75, 0.37, 0.35))
	if show_danger and mode in ["idle", "selected", "action", "confirm"]:
		if peril == null:
			peril = b.danger(seen)
		for p in peril:
			if b.inside(p):
				draw_rect(Rect2(Vector2(p * T), Vector2(T, T)), Color(0.85, 0.2, 0.5, 0.22))
	if mode in ["selected", "action", "confirm"]:
		for p in reach:
			draw_rect(Rect2(Vector2(p * T) + Vector2.ONE, Vector2(T - 2, T - 2)), Color(0.27, 0.51, 1, 0.38))
		for p in red:
			draw_rect(Rect2(Vector2(p * T) + Vector2.ONE, Vector2(T - 2, T - 2)), Color(1, 0.27, 0.24, 0.32))
	var showing = sel if sel != null else unit_seen(hover)
	if showing != null and showing.skills.size() and mode in ["idle", "selected", "action"]:
		for p in b.aura_tiles(showing):                 # how far its banner reaches
			draw_rect(Rect2(Vector2(p * T) + Vector2(3, 3), Vector2(T - 6, T - 6)), Color(0.5, 0.86, 0.54, 0.55), false, 1.0)
	if seen != null:
		for y in b.h:
			for x in b.w:
				if not seen.has(Vector2i(x, y)):
					draw_rect(Rect2(x * T, y * T, T, T), Color(0.05, 0.07, 0.12, 0.55))
	if b.inside(hover):
		draw_rect(Rect2(Vector2(hover * T), Vector2(T, T)), Color.WHITE, false, 1.0)
	var order: Array = b.all_units().filter(func(u): return (u.alive() and shown(u)) \
		or (mode in ["strike", "fight"] and strikes.any(func(s): return s.on == u or s.by == u)))
	order.sort_custom(func(m, n): return m.at.y < n.at.y)
	for u in order:
		_draw_unit(u)
	if mode == "strike" and strikes.size():
		var s: Dictionary = strikes[0]
		var text: String = "+%d" % -s.dmg if s.dmg < 0 else ("miss" if not s.hit else ("%d!" % s.dmg if s.crit else str(s.dmg)))
		var at: Vector2 = s.on.at * T + Vector2(8, 4 - strike_t * 16)
		draw_string_outline(ThemeDB.fallback_font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, 4, Color.BLACK)
		draw_string(ThemeDB.fallback_font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color.WHITE)
	draw_set_transform(Vector2.ZERO)


func frame_name(u) -> String:
	if not walking.is_empty() and walking.unit == u:
		return "walk_%s_%d" % [u.facing, int(clock * 12) % 4]
	if mode == "confirm" and (u == sel or u == target):
		var k := int(clock / 0.3) % CLASH.size()
		var f := facing((target.pos - sel.pos) if u == sel else (sel.pos - target.pos))
		return "%s_%s_0" % [CLASH[k][0 if u == sel else 1], f]
	if mode == "strike" and strikes.size():
		var s: Dictionary = strikes[0]
		if u == s.by:
			return "%s_%s_0" % ["windup" if strike_t < 0.2 else ("slash" if strike_t < 0.4 else "follow"), u.facing]
		if u == s.on and s.hit and s.dmg > 0 and strike_t > 0.2:
			return "hurt_%s_0" % facing(s.by.pos - u.pos)
	return "idle_down_%d" % (1 if int(clock * 10 + u.uid * 7) % 40 == 0 else 0)


func _draw_unit(u) -> void:
	var sheet := sheet_of(u)
	var rect: Array = atlases[u.sheet].get(frame_name(u), atlases[u.sheet]["idle_down_0"])
	var at: Vector2 = (u.at * T).round()
	var shade := Color(0.55, 0.55, 0.6) if u.done and u.team == "player" else Color.WHITE
	draw_texture_rect_region(sheet, Rect2(at, Vector2(T, T)), Rect2(rect[0], rect[1], rect[2], rect[3]), shade)
	draw_rect(Rect2(at + Vector2(5, 30), Vector2(22, 3)), Color.BLACK)
	draw_rect(Rect2(at + Vector2(6, 31), Vector2(20 * clampf(float(u.hp) / u.max_hp, 0, 1), 1)), COL[u.team])
	var mark := 0
	for s in u.status:                                # ailments: a coloured pip each, along the top
		draw_rect(Rect2(at + Vector2(2 + 5 * mark, 2), Vector2(4, 4)), AILMENT.get(s, Color.WHITE))
		mark += 1
	if u.boss or u.lord or (u.talk_key != "" and u.team == "enemy"):
		draw_rect(Rect2(at + Vector2(14, 0), Vector2(4, 2)), Color("#63c96f") if u.talk_key != "" and u.team == "enemy" else Color("#e7be5e"))
