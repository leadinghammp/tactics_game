extends Control
## Every screen that is not the map: title, saves, brief, camp, results, crossroads, beliefs, endings.
## Each function builds its screen from nothing, so a screen always shows the campaign as it is now.

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
const Saves = preload("res://core/saves.gd")
const GOLD := Color("#e2c069")
const DIM := Color("#98a1b0")
const GOOD := Color("#7fd08a")
const BAD := Color("#ee7a68")
const TEXT := Color("#e9e6dc")
const STAT_NAMES := {"hp": "HP", "strength": "Str", "magic": "Mag", "skill": "Skl", "speed": "Spd", "luck": "Lck",
	"defence": "Def", "resistance": "Res"}
const HOW := {"talk": "talked round on the field", "variant": "from the people you met there", "capture": "taken alive",
	"cutscene": "came to your camp", "missive": "sent by their house", "crossroads": "because of your choice", "returned": "came back"}

var main
var box: VBoxContainer            # where the open screen puts its lines


static func _flat(fill: Color, edge: Color, width := 1, pad := 10) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = edge
	s.set_border_width_all(width)
	s.set_corner_radius_all(3)
	s.set_content_margin_all(pad)
	return s


static func make_theme() -> Theme:
	var t := Theme.new()
	var edge := Color("#5b5138")
	t.set_stylebox("panel", "Panel", _flat(Color("#1a202b"), edge))
	t.set_stylebox("panel", "PanelContainer", _flat(Color("#1a202b"), Color("#8a7443"), 2, 26))
	for state in [["normal", "#2a3344", edge], ["hover", "#3a475f", Color("#e2c069")], ["pressed", "#4b4530", Color("#e2c069")],
			["disabled", "#20252f", Color("#333a46")]]:
		t.set_stylebox(state[0], "Button", _flat(Color(state[1]), state[2], 1, 7))
	var ring := _flat(Color(0, 0, 0, 0), Color("#e2c069"), 2, 7)
	t.set_stylebox("focus", "Button", ring)
	t.set_color("font_color", "Button", TEXT)
	t.set_color("font_disabled_color", "Button", Color("#6c7482"))
	t.set_color("font_color", "Label", TEXT)
	t.set_color("default_color", "RichTextLabel", TEXT)
	t.set_stylebox("panel", "ItemList", _flat(Color("#141923"), edge, 1, 6))
	for on in [true, false]:            # our own boxes: the engine is built without the SVG reader the stock ones need
		for off in [false, true]:
			t.set_icon(("checked" if on else "unchecked") + ("_disabled" if off else ""), "CheckBox", _check_icon(on, off))
	t.default_font_size = 16
	return t


## a 16 px box, gold-edged, with a tick when on
static func _check_icon(on: bool, disabled: bool) -> ImageTexture:
	var img := Image.create_empty(16, 16, false, Image.FORMAT_RGBA8)
	var rim := Color("#8a7443") if not disabled else Color("#4a4a4a")
	for i in range(1, 15):
		for j in range(1, 15):
			var border := i == 1 or i == 14 or j == 1 or j == 14
			img.set_pixel(i, j, rim if border else Color("#141923"))
	if on:
		var tick := Color("#e2c069") if not disabled else Color("#7a7a7a")
		for p in [[4, 8], [5, 9], [6, 10], [7, 9], [8, 8], [9, 7], [10, 6], [11, 5], [4, 7], [5, 8], [6, 9], [7, 8], [8, 7], [9, 6], [10, 5], [11, 4]]:
			img.set_pixel(p[0], p[1], tick)
	return ImageTexture.create_from_image(img)


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP


func _draw() -> void:                 # dusk sky behind every screen
	var bands := [Color("#141a2a"), Color("#1c2438"), Color("#2a3048"), Color("#453a52"), Color("#6a4a50")]
	for i in bands.size():
		draw_rect(Rect2(0, size.y * i / bands.size(), size.x, size.y / bands.size() + 1), bands[i])
	var hills := PackedVector2Array([Vector2(0, size.y)])
	for x in range(0, int(size.x) + 40, 40):
		hills.append(Vector2(x, size.y - 110 - 40 * sin(x * 0.007) - 22 * sin(x * 0.021 + 1)))
	hills.append(size)
	draw_colored_polygon(hills, Color("#10141d"))


func close() -> void:
	visible = false
	_clear()


func _clear() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()


# ── building blocks ──────────────────────────────────────────────────────
func page(heading: String, width := 780, height := 0) -> void:
	_clear()
	visible = true
	main.mode = "screen"
	var middle := CenterContainer.new()
	middle.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(middle)
	var frame := PanelContainer.new()
	frame.custom_minimum_size = Vector2(width, height)
	middle.add_child(frame)
	box = VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	frame.add_child(box)
	line(heading, GOLD, 28)


func line(text: String, color := TEXT, font_size := 17, into: Control = box) -> Label:
	var l := Label.new()
	l.text = text
	if not into is HBoxContainer:          # in a row a wrapping label has no width of its own: one letter a line
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_color_override("font_color", color)
	l.add_theme_font_size_override("font_size", font_size)
	into.add_child(l)
	return l


func gap(height := 8, into: Control = box) -> void:
	var g := Control.new()
	g.custom_minimum_size = Vector2(0, height)
	into.add_child(g)


func button(text: String, then: Callable, into: Control = box, enabled := true) -> Button:
	var made := Button.new()
	made.text = text
	made.disabled = not enabled
	made.pressed.connect(func():
		main.sound.play("menu_confirm")
		then.call())
	made.focus_entered.connect(func(): main.sound.play("cursor"))
	into.add_child(made)
	return made


func row(into: Control = box) -> HBoxContainer:
	var r := HBoxContainer.new()
	r.add_theme_constant_override("separation", 10)
	into.add_child(r)
	return r


func scroller(height: int, into: Control = box) -> VBoxContainer:
	var s := ScrollContainer.new()
	s.custom_minimum_size = Vector2(0, height)
	s.size_flags_horizontal = SIZE_EXPAND_FILL
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	into.add_child(s)
	var v := VBoxContainer.new()
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(v)
	return v


## the painted portrait, or for people without one their map sprite enlarged
func portrait(key: String, into: Control) -> void:
	var pic := TextureRect.new()
	pic.custom_minimum_size = Vector2(288, 240)
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	var st = main.state
	var cls: String = st.members[key].cls if st != null and st.members.has(key) else DB.people[key].cls
	var path := portrait_path(key, cls)
	if path != "":
		pic.texture = DB.load_png(path)
	else:
		pic.texture = class_sprite(DB.d.class_tree[cls].sheet)
		pic.custom_minimum_size = Vector2(288, 192)
	into.add_child(pic)


## A class variant, portraits/<key>__<look>.png, where the look is the map sprite of the class now held (rider, knight,
## thief, mage, cleric): a promotion that changes how someone looks changes their portrait too. Else portraits/<key>.png;
## "" when neither exists.
static func portrait_path(key: String, cls: String) -> String:
	if DB.d.class_tree.has(cls):
		var variant := "res://portraits/%s__%s.png" % [key, DB.d.class_tree[cls].sheet]
		if FileAccess.file_exists(variant):
			return variant
	var own := "res://portraits/%s.png" % key
	return own if FileAccess.file_exists(own) else ""


## the first standing frame of a class's map sprite
func class_sprite(sheet: String) -> AtlasTexture:
	var a := AtlasTexture.new()
	a.atlas = DB.load_png("res://sprites/%s_player.webp" % sheet)
	var c: Array = DB.read_json("res://sprites/%s.json" % sheet)["idle_down_0"]
	a.region = Rect2(c[0], c[1], c[2], c[3])
	return a


func names(keys: Array) -> String:
	return ", ".join(keys.map(func(k): return DB.person(k)))


# ── title and saves ──────────────────────────────────────────────────────
func title(message := "") -> void:
	page("Fire & Wind", 620)
	line("Hold the east, and decide what it is held for.", DIM)
	if message != "":
		line(message, GOOD)
	gap()
	var runs: Array = Saves.all().filter(func(r): return not r.closed())
	var first: Button = null
	if runs.size():
		first = button("Continue: " + runs[0].describe(), func(): saves(runs[0]))
	if runs.size() > 1:
		button("Other campaigns", all_runs)
	var fresh := button("New campaign", new_campaign)
	button("Single battle", battle_list)
	button("Classes", classes)
	var options := row()
	for made in [button("Side-view battles: %s" % ("on" if main.settings.side_view else "off"), func():
				main.change_setting("side_view", not main.settings.side_view)
				title(), options),
			button("Sound: %s" % {0.0: "off", 0.35: "quiet"}.get(float(main.settings.volume), "on"), func():
				main.change_setting("volume", {0.0: 0.7, 0.35: 0.0}.get(float(main.settings.volume), 0.35))
				title(), options)]:
		made.size_flags_horizontal = SIZE_EXPAND_FILL
	button("Quit", func(): get_tree().quit())
	(first if first else fresh).grab_focus()


## every class of one line: what it carries, how it moves, what it can do
func classes(base := "cavalier") -> void:
	var tree: Dictionary = DB.d.class_tree
	page("Classes", 1120, 680)
	line("Promotion: level 10 and a Master Seal, then level 20 and an Advanced Seal. A second promotion keeps the first one's skill.", DIM, 14)
	line("Recruits who join at level 10 or higher bring the seals for their level.", DIM, 14)
	var tabs := row()
	for id in tree:
		if tree[id].tier == 0:
			var made := button(tree[id].name, func(): classes(id), tabs)
			made.size_flags_horizontal = SIZE_EXPAND_FILL
			if id == base:
				made.add_theme_color_override("font_color", GOLD)
	var body := scroller(500)
	var order: Array = [base]
	for t1 in tree:
		if tree[t1].parent == base:
			order.append(t1)
			order += tree.keys().filter(func(id): return tree[id].parent == t1)
	for id in order:
		var c: Dictionary = tree[id]
		var head := row(body)
		var pad := Control.new()
		pad.custom_minimum_size = Vector2(28 * c.tier, 0)
		head.add_child(pad)
		var icon := TextureRect.new()
		icon.texture = class_sprite(c.sheet)
		icon.custom_minimum_size = Vector2(40, 40)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		head.add_child(icon)
		var words := VBoxContainer.new()
		words.size_flags_horizontal = SIZE_EXPAND_FILL
		head.add_child(words)
		line("%s   %s" % [c.name, ["base class", "first promotion", "second promotion"][c.tier]], GOLD if c.tier == 0 else TEXT, 17, words)
		line("%s Uses %s. Move %d%s." % [c.text, DB.weapon_words(id), c.move, ", mounted" if c.mounted else (", armoured" if c.armoured else "")],
			DIM, 14, words)
		var stats: Array = DB.d.rules.stats
		var grows := "Growth " + "  ".join(range(stats.size()).map(func(i): return "%s %d%%" % [STAT_NAMES[stats[i]], DB.round_even(c.growth[i] * 100)]))
		if c.tier:
			grows += ".   On promotion " + ", ".join(STAT_NAMES.keys().filter(func(x): return c.bonus.has(x)).map(
				func(x): return "%s +%d" % [STAT_NAMES[x], c.bonus[x]]))
		line(grows + ".", DIM, 13, words)
		if c.skills.size():
			var sk: Dictionary = DB.d.skills[c.skills[-1]]
			line("%s: %s" % [sk.name, sk.text], GOOD, 14, words)
	button("Back", title)


func all_runs() -> void:
	page("Campaigns", 620)
	var list := scroller(360)
	for r in Saves.all().filter(func(r): return not r.closed()):
		button(r.describe(), func(): saves(r), list)
	button("Back", title)


func saves(r) -> void:
	var options: Array = r.choices()
	if options.size() == 1:
		main.load_run(r, options[0][0])
		return
	page("Load " + r.describe(), 620)
	var list := scroller(360)
	for o in options:
		button(o[1], func(): main.load_run(r, o[0]), list)
	button("Back", title)
	list.get_child(0).grab_focus()


func new_campaign() -> void:
	page("New campaign", 700)
	line("The dead stay dead in every mode. The modes differ in what you may take back.", DIM)
	button("Normal: save whenever you like, load any save", func(): main.new_campaign("normal")).grab_focus()
	button("Hardcore: a lost battle starts the chapter again", func(): main.new_campaign("hardcore"))
	button("Iron: a lost battle ends the campaign", func(): main.new_campaign("iron"))
	gap()
	button("Back", title)


func battle_list(message := "") -> void:
	page("Single battle", 860)
	line(message if message != "" else "Any battle of the campaign, with an army that could have been there. Nothing is saved.", GOOD if message != "" else DIM)
	var list := ItemList.new()
	list.custom_minimum_size = Vector2(0, 460)
	var found: Array = []
	var maps := {}
	for ch in DB.d.chapters:
		for r in ch.variants:
			var v: Dictionary = ch.variants[r]
			if maps.has(v.layout + v.objective):
				continue
			maps[v.layout + v.objective] = true
			found.append([ch.number, r])
			list.add_item("Chapter %d, %s: %s. %s" % [ch.number, ch.title, DB.d.layouts[v.layout].name, v.text])
	box.add_child(list)
	list.item_activated.connect(func(i): main.single_battle(found[i][0], found[i][1]))
	list.select(0)
	var r := row()
	button("Fight", func(): main.single_battle(found[list.get_selected_items()[0]][0], found[list.get_selected_items()[0]][1]), r)
	button("Back", title, r)


# ── before a battle ──────────────────────────────────────────────────────
var marching: Array = []


func brief(keep := false) -> void:
	var st = main.state
	var ch := DB.chapter(st.chapter)
	var v: Dictionary = st.variant()
	var places: int = st.places()
	var army: Array = st.army()
	marching = marching.filter(func(k): return k in army) if keep else []
	if marching.is_empty() or marching.size() > places:
		marching = st.default_deploy()
	page("Chapter %d: %s" % [ch.number, ch.title], 900)
	line("%s.  Act %d.  %d gold." % [DB.d.layouts[v.layout].name, ch.act, st.gold], DIM)
	line(v.brief)
	line(v.text, GOOD)
	for f in [["breakpoint", "Badly hurt enemies run. Those who run are beaten all the same."], ["fog", "Fog: you see three tiles around your people."],
			["night", "Night: you see three tiles around your people, and by the light of fires and houses."]]:
		if f[0] in v.flags:
			line(f[1], DIM, 15)
	gap(4)
	var count := line("", GOLD)
	var go: Button
	var recount := func():
		var has_lord: bool = marching.any(func(k): return DB.people[k].lord)
		count.text = "Who marches: %d of %d places%s" % [marching.size(), places, "" if has_lord else ". A lord must go."]
		if go:
			go.disabled = not has_lord
	var grid := GridContainer.new()
	grid.columns = 3
	scroller(200).add_child(grid)
	for k in st.lords() + DB.sorted(army.filter(func(k): return not DB.people[k].lord), func(k): return -st.members[k].level):
		var pick := CheckBox.new()
		pick.text = "%s, %s %d%s" % [DB.person(k), st.class_title(k), st.members[k].level, " (lord)" if DB.people[k].lord else ""]
		pick.custom_minimum_size = Vector2(270, 0)
		pick.button_pressed = k in marching
		pick.toggled.connect(func(on):
			if on and marching.size() >= places:
				pick.set_pressed_no_signal(false)
				main.sound.play("cancel")
				return
			if on:
				marching.append(k)
			else:
				marching.erase(k)
			recount.call())
		grid.add_child(pick)
	var r := row()
	go = button("To the field", func(): main.start_battle(marching), r)
	button("Camp", camp, r)
	button("What the army believes", func(): sentiment(brief.bind(true), "Back"), r)
	button("Title", title, r)
	recount.call()
	go.grab_focus()


# ── the camp ─────────────────────────────────────────────────────────────
func camp(who := "", tab := "Pack", message := "") -> void:
	var st = main.state
	var army: Array = st.army()
	if not who in army:
		who = army[0]
	var m: Dictionary = st.members[who]
	var c: Dictionary = DB.people[who]
	page("Camp", 1220, 690)
	line("%d gold.  Chapter %d comes next." % [st.gold, st.chapter], DIM)
	var cols := row()
	cols.size_flags_vertical = SIZE_EXPAND_FILL
	var list := ItemList.new()
	list.custom_minimum_size = Vector2(290, 520)
	for k in army:
		var ready: bool = st.promotions(k).any(func(p): return p.ok)
		list.add_item("%s, %s %d%s" % [DB.person(k), st.class_title(k), st.members[k].level, "  - can promote" if ready else ""])
		if ready:
			list.set_item_custom_fg_color(list.item_count - 1, GOLD)
	list.select(army.find(who))
	list.item_selected.connect(func(i): camp(army[i], tab))
	cols.add_child(list)
	list.ensure_current_is_visible()

	var middle := VBoxContainer.new()
	middle.custom_minimum_size = Vector2(320, 0)
	cols.add_child(middle)
	portrait(who, middle)
	line(c.name + ("  (lord)" if c.lord else ""), GOLD, 21, middle)
	line("%s, level %d, %d exp" % [st.class_title(who), m.level, m.exp], TEXT, 16, middle)
	line("  ".join(STAT_NAMES.keys().map(func(s): return "%s %d" % [STAT_NAMES[s], m.stats[s]])), DIM, 15, middle)
	var k: Dictionary = DB.d.class_tree[m.cls]
	line("Uses %s. Move %d%s." % [DB.weapon_words(m.cls), k.move, ", mounted" if k.mounted else (", armoured" if k.armoured else "")],
		DIM, 14, middle)
	for s in k.skills:
		line("%s: %s" % [DB.d.skills[s].name, DB.d.skills[s].text], GOOD, 14, middle)
	line(c.bio, DIM, 14, middle)

	var right := VBoxContainer.new()
	right.size_flags_horizontal = SIZE_EXPAND_FILL
	cols.add_child(right)
	var tabs := row(right)
	for t in ["Pack", "Promote", "Bonds", "Shop"]:
		var made := button(t, func(): camp(who, t), tabs)
		made.size_flags_horizontal = SIZE_EXPAND_FILL
		if t == tab:
			made.add_theme_color_override("font_color", GOLD)
	line(message, GOOD, 15, right)
	var body := scroller(430, right)
	match tab:
		"Pack":
			_pack(who, body)
		"Promote":
			_promote(who, body)
		"Bonds":
			_bonds(who, body)
		"Shop":
			_shop(who, body)
		_ when tab.begins_with("Give "):
			_give(who, int(tab.substr(5)), body)
	button("Done", func():
		_keep()
		brief(true), right)


## the camp counts as part of the chapter's start: what is bought here is there after a restart
func _keep() -> void:
	main.run.chapter_start(main.state)


func item_line(id: String) -> String:
	var it: Dictionary = DB.d.items[id]
	if it.has("type") and it.type == "tome":
		return "%s (%s): might %d, hit %d, crit %d, weight %d, range %d-%d" % [it.name, DB.d.kind_names[it.kind].trim_suffix("s"),
			it.might, it.hit, it.crit, it.weight, it.range[0], it.range[1]]
	if it.has("type"):
		return "%s: might %d, hit %d, crit %d, weight %d, range %s%s" % [it.name, it.might, it.hit, it.crit, it.weight,
			str(it.range[0]) if it.range[0] == it.range[1] else "%d-%d" % it.range, ", breaks armour" if it.has("effective") else ""] \
			if it.type != "staff" else "%s: heals 10 + Magic, range 1-2" % it.name
	if it.has("effect"):
		return "%s: heals %d HP" % [it.name, it.effect_amount]
	return "%s: promotes a %s" % [it.name, "level 10 soldier" if id == "master_seal" else "level 20 soldier a second time"]


func _pack(who: String, into: Control) -> void:
	var st = main.state
	var inv: Array = st.members[who].inventory
	line("The weapon at the top is the one in hand. Up to %d things can be carried." % DB.d.camp.carry, DIM, 14, into)
	for i in inv.size():
		line(item_line(inv[i]), TEXT, 16, into)
		var r := row(into)
		if i == 0 and st.can_use(who, inv[i]):
			line("In hand", GOOD, 14, r)
		elif DB.d.items[inv[i]].has("type"):
			button("Take in hand", func():
				st.equip(who, i)
				camp(who, "Pack"), r, st.can_use(who, inv[i]))
		if i > 0:
			button("Leave behind", func():
				inv.remove_at(i)
				camp(who, "Pack"), r)
		if st.army().size() > 1:
			button("Give to...", func(): camp(who, "Give %d" % i), r)


## who may take the thing at `index` in this soldier's pack
func _give(who: String, index: int, into: Control) -> void:
	var st = main.state
	var inv: Array = st.members[who].inventory
	if index >= inv.size():
		return camp(who, "Pack")
	var it: Dictionary = DB.d.items[inv[index]]
	line("Give the %s to:" % it.name, TEXT, 16, into)
	for k in st.army():
		if k == who:
			continue
		var full: bool = st.members[k].inventory.size() >= DB.d.camp.carry
		var note := " (can use it)" if it.has("type") and st.can_use(k, inv[index]) else ""
		button("%s, %s %d%s%s" % [DB.person(k), st.class_title(k), st.members[k].level, note, "  - carries %d, full" % DB.d.camp.carry if full else ""],
			func():
				var why: String = st.give(who, k, index)
				camp(who, "Pack", why if why != "" else "%s gave the %s to %s." % [DB.person(who), it.name, DB.person(k)]),
			into, not full)
	button("Back", func(): camp(who, "Pack"), into)


func _promote(who: String, into: Control) -> void:
	var st = main.state
	var m: Dictionary = st.members[who]
	var now: Dictionary = DB.d.class_tree[m.cls]
	var options: Array = st.promotions(who)
	line("%s: %s" % [now.name, now.text], DIM, 14, into)
	if options.is_empty():
		line("There is nothing beyond this class.", DIM, 16, into)
	for p in options:
		var k: Dictionary = DB.d.class_tree[p.id]
		var head := row(into)
		var icon := TextureRect.new()
		icon.texture = class_sprite(k.sheet)
		icon.custom_minimum_size = Vector2(48, 48)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		head.add_child(icon)
		line(p.name, GOLD, 20, head).size_flags_vertical = SIZE_SHRINK_CENTER
		line(k.text, TEXT, 15, into)
		var how := "Uses %s. Move %d%s%s." % [DB.weapon_words(p.id), k.move, " (%+d)" % (k.move - now.move) if k.move != now.move else "",
			", mounted" if k.mounted else (", armoured" if k.armoured else "")]
		line(how, TEXT, 15, into)
		line("On promotion: " + ", ".join(STAT_NAMES.keys().filter(func(s): return k.bonus.has(s)).map(
			func(s): return "%s +%d" % [STAT_NAMES[s], k.bonus[s]])), TEXT, 15, into)
		var grew: Array = []
		for i in DB.d.rules.stats.size():
			var diff: int = DB.round_even(k.growth[i] * 100) - DB.round_even(now.growth[i] * 100)
			if diff != 0:
				grew.append("%s %+d%%" % [STAT_NAMES[DB.d.rules.stats[i]], diff])
		if grew.size():
			line("Growth: " + ", ".join(grew), DIM, 14, into)
		var s: Dictionary = DB.d.skills[k.skills[-1]]
		line("New skill, %s: %s" % [s.name, s.text], GOOD, 15, into)
		var next: Array = DB.d.class_tree.keys().filter(func(id): return DB.d.class_tree[id].parent == p.id)
		if next.size():
			line("Leads on to " + ", ".join(next.map(func(id): return DB.d.class_tree[id].name)) + ".", DIM, 14, into)
		button("Promote to %s" % p.name if p.ok else "Not yet: " + p.why, func():
			st.promote(who, p.id)
			main.sound.play("level_up")
			camp(who, "Pack", "%s is now a %s: %s. New skill: %s." % [DB.person(who), p.name, ", ".join(
				STAT_NAMES.keys().filter(func(x): return k.bonus.has(x)).map(func(x): return "%s +%d" % [STAT_NAMES[x], k.bonus[x]])),
				DB.d.skills[k.skills[-1]].name]), into, p.ok)
		gap(6, into)
	_line_tree(m.cls, into)


## the whole class line this soldier belongs to, where they stand marked
func _line_tree(cls: String, into: Control) -> void:
	var tree: Dictionary = DB.d.class_tree
	var base: String = tree[cls].line
	gap(4, into)
	line("The %s line" % tree[base].name, GOLD, 16, into)
	var mark := func(id): return ("> %s <" % tree[id].name) if id == cls else tree[id].name
	for t1 in tree:
		if tree[t1].parent != base:
			continue
		var kids: Array = tree.keys().filter(func(id): return tree[id].parent == t1)
		line("%s:  %s" % [mark.call(t1), ", ".join(kids.map(func(id): return mark.call(id)))],
			GOOD if cls == t1 or cls in kids else DIM, 14, into)


func _bonds(who: String, into: Control) -> void:
	var st = main.state
	var s: Dictionary = DB.d.supports
	line("Partners who fight side by side grow closer. Standing together they hit and dodge better, by rank.", DIM, 14, into)
	var known: Array = st.army().filter(func(k): return st.support.get(st.pair(who, k), 0) > 0 and k != who)
	for k in DB.sorted(known, func(k): return st.support[st.pair(who, k)], true):
		var pts: int = st.support[st.pair(who, k)]
		var r: int = st.rank(who, k)
		var note := "+%d hit, +%d avoid%s" % [2 * r, 2 * r, ", +1 damage, -1 damage taken" if r >= 3 else ""] if r else "no bonus yet"
		line("%s   %s   %s" % [DB.person(k), "rank " + s.ranks[r - 1] if r else "acquainted", note], GOLD if r else TEXT, 16, into)
		line("%d points%s" % [pts, ", next rank at %d" % s.thresholds[r] if r < 5 else ""], DIM, 14, into)
	if known.is_empty():
		line("Nobody yet.", TEXT, 16, into)


func _shop(who: String, into: Control) -> void:
	var st = main.state
	line("For %s:" % DB.person(who), DIM, 14, into)
	for id in st.shop_stock():
		var it: Dictionary = DB.d.items[id]
		if it.has("type") and not st.can_use(who, id):
			continue
		var cost: int = st.price(id)
		button("%s, %d gold" % [item_line(id), cost], func():
			var why: String = st.buy(who, id)
			camp(who, "Shop", why if why != "" else "Bought the %s." % it.name), into, st.gold >= cost)


# ── after a battle ───────────────────────────────────────────────────────
func _news(kinds: Array) -> void:
	for e in main.state.events:
		if not e[0] in kinds:
			continue
		match e[0]:
			"join":
				line("%s joins the army, %s." % [DB.person(e[1]), HOW.get(e[2], e[2])], GOOD, 16)
			"death":
				line("%s is dead." % DB.person(e[1]), BAD, 16)
			"defect":
				line("%s has left the army." % DB.person(e[1]), BAD, 16)
			"support":
				line("%s and %s: support rank %s" % [DB.person(e[1]), DB.person(e[2]), e[3]], TEXT, 16)
			"succession":
				line("%s passes to %s." % [DB.d.houses[e[1]].name, DB.person(e[2])], GOLD, 16)
			"house":
				line("%s is now %s." % [DB.d.houses[e[1]].name, e[3]], GOLD, 16)
	main.state.events = main.state.events.filter(func(e): return not e[0] in kinds)


func result(r: Dictionary) -> void:
	page("%s: won" % DB.chapter(main.state.chapter).title)
	line("On turn %d, %s. The paymaster finds %d gold." % [r.turns, r.why, r.gold], DIM)
	gap(4)
	_news(["join", "death", "support", "succession", "house"])
	gap()
	button("Continue", main.after_result).grab_focus()


func crossroads() -> void:
	var cr: Dictionary = main.state.crossroads()
	page(cr.title, 900)
	line(cr.prompt)
	var army: Array = main.state.army()
	for v in cr.voices:
		if v[0] in army:
			line("%s: \"%s\"" % [DB.person(v[0]), v[1]], DIM)
	gap()
	for o in cr.options:
		button(o.label, func(): _chosen(cr, o)).alignment = HORIZONTAL_ALIGNMENT_LEFT


func _chosen(cr: Dictionary, o: Dictionary) -> void:
	main.state.choose(o.id)
	main.run.aftermath(main.state)
	page(cr.title, 900)
	line(o.label)
	if o.line.size() and o.line[0] in main.state.army():
		line("%s: \"%s\"" % [DB.person(o.line[0]), o.line[1]], DIM)
	gap(4)
	_news(["join", "death", "defect", "house", "succession"])
	button("Continue", main.after_crossroads).grab_focus()


func divided() -> void:
	var sc: Dictionary = main.state.divided_scene()
	page("The army is divided", 860)
	line("Half the camp follows %s, who argues for %s. The other half stands with %s, who argues for %s. They will not march together until you say which way." %
		[DB.person(sc.speaker_a), sc.a, DB.person(sc.speaker_b), sc.b])
	gap()
	for o in [["a", "Back %s." % DB.person(sc.speaker_a)], ["b", "Back %s." % DB.person(sc.speaker_b)],
			["third", "Hear the others out instead. One of the two will leave over it."]]:
		button(o[1], func():
			main.state.resolve_divided(o[0])
			main.run.aftermath(main.state)
			sentiment(main.next_chapter))


## Where everyone stands. `then` runs when the player moves on; an empty one goes back to the battle.
func sentiment(then: Callable, word := "March on") -> void:
	var st = main.state
	var army: Array = st.army()
	_clear()
	visible = true
	main.mode = "screen"
	var back := Panel.new()
	back.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(back)
	var square := Control.new()
	square.position = Vector2(130, 80)
	square.size = Vector2(560, 560)
	add_child(square)
	box = VBoxContainer.new()
	box.position = Vector2(820, 24)
	box.size = Vector2(430, 672)
	add_child(box)
	var picked := {"key": army[0]}
	var place := func(k): return Vector2(280 + st.axis(k, 0) * 280, 280 - st.axis(k, 1) * 280)
	var show_one := func(k: String):
		picked.key = k
		for c in box.get_children():
			box.remove_child(c)
			c.queue_free()
		var c: Dictionary = DB.people[k]
		portrait(k, box)
		line(c.name + ("  (lord)" if c.lord else ""), GOLD, 22)
		line("%s, level %d%s" % [st.class_title(k), st.members[k].level, ", House " + c.house.capitalize() if c.house != "" else ""], TEXT, 16)
		line(c.bio, DIM, 15)
		var close_to: Array = st.partners(k).map(func(p): return "%s (%s)" % [DB.person(p), DB.d.supports.ranks[st.rank(k, p) - 1]])
		if close_to.size():
			line("Close to " + ", ".join(close_to.slice(0, 6)) + ".", TEXT, 15)
		_news(["join", "defect", "house", "succession", "death"])
		gap()
		button(word, func():
			if then.is_valid():
				then.call()
			else:
				close()
				main.to_idle()).grab_focus()
		square.queue_redraw()
	square.draw.connect(func():
		var font := ThemeDB.fallback_font
		square.draw_rect(Rect2(0, 0, 560, 560), Color("#141923"))
		square.draw_rect(Rect2(0, 0, 560, 560), Color("#8a7443"), false, 2)
		square.draw_line(Vector2(0, 280), Vector2(560, 280), Color("#39404e"))
		square.draw_line(Vector2(280, 0), Vector2(280, 560), Color("#39404e"))
		for w in [["Mercy", Vector2(568, 286), 0], ["Vengeance", Vector2(-108, 286), 2], ["Duty", Vector2(230, -10), 1], ["Devotion", Vector2(230, 582), 1]]:
			square.draw_string(font, w[1], w[0], w[2], 100, 16, DIM)
		square.draw_string(font, Vector2(0, -44), "What the army believes", 0, -1, 24, GOLD)
		for k in army:
			var p: Vector2 = place.call(k)
			var hue := GOLD if k == picked.key else Color("#8fb6ff")
			var trail: Array = st.trails.get(k, [])
			if trail.size():
				square.draw_line(Vector2(280 + trail[-1][0] * 280, 280 - trail[-1][1] * 280), p, DIM, 1)
			if DB.people[k].lord:
				square.draw_arc(p, 9, 0, TAU, 20, hue, 2)
			square.draw_circle(p, 6 if k == picked.key else 4, hue)
		var n: PackedFloat64Array = st.belief.net()
		var at := Vector2(280 + n[0] * 280, 280 - n[1] * 280)
		square.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -11), at + Vector2(11, 0), at + Vector2(0, 11), at + Vector2(-11, 0)]), Color("#ee7a68"))
		square.draw_string(font, Vector2(0, 616), "The red diamond is the army as a whole. Click someone to see who they are.", 0, -1, 15, DIM))
	square.gui_input.connect(func(ev):
		if ev is InputEventMouseButton and ev.pressed:
			var near: String = DB.sorted(army, func(k): return place.call(k).distance_to(ev.position))[0]
			if place.call(near).distance_to(ev.position) < 24:
				main.sound.play("select")
				show_one.call(near))
	show_one.call(army[0])


# ── the end ──────────────────────────────────────────────────────────────
func game_over(why: String) -> void:
	page("The battle is lost", 620)
	line(why.left(1).to_upper() + why.substr(1) + ".", DIM)
	gap()
	if main.state.mode == "hardcore":
		button("Start the chapter again", func(): main.load_run(main.run, "start.json")).grab_focus()
	else:
		var list := scroller(300)
		for o in main.run.choices():
			button(o[1], func(): main.load_run(main.run, o[0]), list)
		list.get_child(0).grab_focus()
	button("Title", title)


func summary(s: Dictionary) -> void:
	page("The campaign is over", 900)
	line("Chapter %d: %s." % [s.ended_in, s.reason], DIM)
	line("The army was heading for: %s" % s.heading, GOLD, 18)
	var list := scroller(330)
	for e in s.route:
		line("Chapter %d: %s" % [e[1], DB.d.layouts[e[3]].name], TEXT, 15, list)
	if s.fallen.size():
		line("Fallen: " + ", ".join(s.fallen), DIM, 15)
	button("Title", title).grab_focus()


func ending() -> void:
	var st = main.state
	var e: Array = DB.d.endings[st.sector()]
	page(e[0], 860)
	line(e[1], TEXT, 19)
	gap()
	var dead: int = st.members.values().filter(func(m): return m.status == "dead").size()
	line("%d march home. %d do not." % [st.army().size(), dead], DIM)
	gap()
	button("Title", title).grab_focus()
