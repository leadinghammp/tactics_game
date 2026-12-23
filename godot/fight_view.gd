extends Control
## The side-view battle: replays the strikes the rules have already decided, in a window over the map.
## Fighters with painted art (battle/<key>.webp) use it; people without their own art use their promoted class's
## (battle/promo_<class tree id>.webp), then their class's (battle/class_<sheet>.webp, its team cloth recoloured);
## everyone else is their map sprite, enlarged.

signal finished

const DB = preload("res://core/db.gd")
const CELL := Vector2(200, 104)            # the painted sheets' canvas; fighters stand at x 30 and strike to x 155
const S := 4                               # screen pixels per art pixel
const FRAME := 0.028                       # seconds per animation frame
const FEET := 100                          # ground line inside the canvas
const LEFT_X := 30
const RIGHT_X := 155
const INDOORS := ["keep", "city"]
## biome: sky top, sky bottom, far hills, near hills, ground light, ground dark
const SCENES := {
	"frontier": ["5a86b8", "c9d9c4", "7f9a86", "5e7d5c", "7d9a55", "5c7a42"],
	"riverlands": ["5b90c4", "cfe0dc", "7fa3a8", "56806f", "74a05c", "4f7d4b"],
	"thornwick": ["6d8a9c", "c8cfae", "7c8f6c", "4c6844", "6b8547", "4a6336"],
	"crimson": ["7a3b46", "e0a070", "8a4a48", "5e3338", "9a6a4c", "6f4838"],
	"fen": ["54686c", "a9b8a0", "647a68", "44584a", "66734a", "475538"],
	"darkwood": ["22303c", "5d7472", "34484a", "223430", "46583c", "2f3f2e"],
	"heights": ["7fa2cc", "e6ecf0", "a5b2c4", "78869c", "b4bcc4", "8b95a2"],
	"coast": ["4f94cc", "d6e8ea", "6fa9c0", "4c86a0", "c9b98a", "a3926a"],
	"keep": ["2c2f3c", "4a4e5e", "3a3d4c", "55596a", "7a7480", "575462"],
	"city": ["6f86a4", "cfc6b4", "8a7f7a", "6f625c", "9a8f84", "746a62"],
}

var art := {}                              # key -> {tex, cells, moves}
var scenes := {}
var sheets := {}                           # shared with the map
var atlases := {}
var sound

var left := {}                             # {unit, hp, shown, move, frame, art}
var right := {}
var strikes: Array = []
var numbers := {}                          # forecast numbers, by unit
var now := {}                              # the strike being shown
var landed := false
var clock := 0.0                           # frames since this strike began
var wait := 0.0
var pops: Array = []                       # [text, x, age, colour]
var shake := 0.0
var scene: Texture2D


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	visible = false


func play(list: Array, forecast: Dictionary, hp_before: Dictionary, biome: String) -> void:
	var a = list[0].by
	var d = list[0].on
	var a_left: bool = a.team != "enemy" or d.team == "enemy"
	left = _fighter(a if a_left else d, hp_before)
	right = _fighter(d if a_left else a, hp_before)
	numbers = {a: forecast, d: forecast.counter}
	strikes = list.duplicate()
	if not scenes.has(biome):
		scenes[biome] = _paint_scene(biome)
	scene = scenes[biome]
	pops.clear()
	now = {}
	wait = 14
	visible = true


func _fighter(u, hp_before: Dictionary) -> Dictionary:
	var key: String = u.key if u.key != "" else u.talk_key
	var own: Dictionary = _own_art(key) if _keeps_look(u, key) else {}
	if own.is_empty() and key == "" and u.boss:
		for k in _boss_art_keys(u.name):
			own = _own_art(k)
			if not own.is_empty():
				break
	if own.is_empty() and u.cls != "":       # a player in a promoted class: battle/promo_<class tree id>
		own = _own_art("promo_" + u.cls)
	if own.is_empty() and u.sheet != "cart":   # no art of their own: their class's, in their team's colours
		own = _class_art(u.sheet, u.team)
	return {"unit": u, "hp": hp_before[u], "shown": float(hp_before[u]), "move": "stand", "frame": 0.0, "art": own}


## a person's own art shows only while their class looks like the class they were painted in (same map sheet);
## reclassed or promoted into another look (a mage's tome, a lancer's horse), they fight in that class's art
static func _keeps_look(u, key: String) -> bool:
	if u.cls == "" or not DB.people.has(key):
		return true
	var tree: Dictionary = DB.d.class_tree
	var first: String = DB.people[key].cls
	if not tree.has(u.cls) or not tree.has(first):
		return true
	return tree[u.cls].sheet == tree[first].sheet


## battle/<key>, loaded once; {} when there is no such sheet
func _own_art(key: String) -> Dictionary:
	if key == "":
		return {}
	if not art.has(key):
		art[key] = {}
		var img: Image = _sheet("res://battle/%s" % key)
		if img != null:
			art[key] = DB.read_json("res://battle/%s.json" % key)
			art[key].tex = ImageTexture.create_from_image(img)
	return art[key]


## a named boss's art: its boss key, then the recruit it also is (a boss name holds that person's full name)
static func _boss_art_keys(boss_name: String) -> Array:
	for b in DB.d.bosses.values():
		if b.name == boss_name:
			var keys := [b.key]
			for k in DB.people:
				if DB.people[k].name in boss_name:
					keys.append(k)
			return keys
	return []


## battle/class_<sheet>, recoloured once per class and team; {} when the class has no painted sheet
func _class_art(sheet: String, team: String) -> Dictionary:
	var at := "class_%s/%s" % [sheet, team]
	if art.has(at):
		return art[at]
	art[at] = {}
	var path := "res://battle/class_%s" % sheet
	var img: Image = _sheet(path)
	if img == null:
		return art[at]
	var a: Dictionary = DB.read_json(path + ".json")
	var swap: Dictionary = team_swap(a.get("team"), team)
	if swap.size():
		img.convert(Image.FORMAT_RGBA8)
		var px: PackedByteArray = img.get_data()
		for i in range(0, px.size(), 4):
			if px[i + 3] != 0:
				var to = swap.get(px[i] << 16 | px[i + 1] << 8 | px[i + 2])
				if to != null:
					px[i] = to >> 16
					px[i + 1] = to >> 8 & 255
					px[i + 2] = to & 255
		img = Image.create_from_data(img.get_width(), img.get_height(), false, Image.FORMAT_RGBA8, px)
	a.tex = ImageTexture.create_from_image(img)
	art[at] = a
	return a


## path.webp as an image, or null when it or its .json is missing, empty or unreadable (the map sprite is drawn instead)
func _sheet(path: String) -> Variant:
	if not FileAccess.file_exists(path + ".webp") or not FileAccess.file_exists(path + ".json"):
		return null
	var bytes := FileAccess.get_file_as_bytes(path + ".webp")
	var img := Image.new()
	if bytes.is_empty() or img.load_webp_from_buffer(bytes) != OK or img.is_empty():
		return null
	return img


## rgb int -> rgb int for a unit of this team. Enemy class sheets carry "team": {"src": [...], "ally": [...],
## "neutral": [...]}, index-aligned exact colours made by export_godot.team_swaps; other teams and classes draw unchanged.
static func team_swap(colours, team: String) -> Dictionary:
	var out := {}
	if not colours is Dictionary or not colours.has(team) or not colours.has("src"):
		return out
	for i in mini(colours.src.size(), colours[team].size()):
		var f: Array = colours.src[i]
		var t: Array = colours[team][i]
		out[int(f[0]) << 16 | int(f[1]) << 8 | int(f[2])] = int(t[0]) << 16 | int(t[1]) << 8 | int(t[2])
	return out


func skip() -> void:
	visible = false
	finished.emit()


func _gui_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and ev.pressed:
		skip()


func _process(delta: float) -> void:
	if not visible:
		return
	var step := delta / FRAME
	shake = maxf(0, shake - step)
	for f in [left, right]:
		f.frame += step
		f.shown = move_toward(f.shown, f.hp, step * maxf(0.4, f.unit.max_hp / 45.0))
		if f.move != "death" and f.move != "stand" and f.frame >= _length(f, f.move):
			f.move = "stand"
			f.frame = 0.0
	for p in pops:
		p[2] += step
	pops = pops.filter(func(p): return p[2] < 34)
	if not now.is_empty():
		clock += step
		if not landed and clock >= _hit_at(_side(now.by), "critical" if now.crit else "attack"):
			_land()
	if wait > 0:
		wait -= step
	elif now.is_empty() or landed:
		if strikes.is_empty():
			skip()
		else:
			_strike(strikes.pop_front())
	queue_redraw()


func _side(u) -> Dictionary:
	return left if left.unit == u else right


func _strike(s: Dictionary) -> void:
	now = s
	landed = false
	clock = 0.0
	var f := _side(s.by)
	f.move = "critical" if s.crit else "attack"
	f.frame = 0.0
	wait = maxf(_length(f, f.move), _hit_at(f, f.move) + 26) + 4
	sound.play("attack")


func _land() -> void:
	landed = true
	var t := _side(now.on)
	var x := LEFT_X if t == left else RIGHT_X
	t.frame = 0.0
	if not now.hit:
		t.move = "dodge"
		pops.append(["Miss", x, 0.0, Color("#d8dde6")])
		sound.play("miss")
		return
	t.hp = now.hp_after
	t.move = "death" if t.hp <= 0 else "hurt"
	var by := _side(now.by)
	by.hp = now.get("by_hp", by.hp)                   # a skill may have healed the striker
	for k in now.get("skills", []):
		pops.append([DB.d.skills[k].name, LEFT_X if by == left else RIGHT_X, -8.0, Color("#7fd08a")])
	pops.append([str(now.dmg), x, 0.0, Color("#ffd35c") if now.crit else Color.WHITE])
	if now.crit:
		pops.append(["Critical!", x, -4.0, Color("#ffd35c")])
	shake = 12.0 if now.crit else 6.0
	sound.play("crit" if now.crit else "hit")
	if t.hp <= 0:
		wait = maxf(wait, 52)
		sound.play("defeat")


# ── animation timing ─────────────────────────────────────────────────────
const PLAIN := {"attack": [36, 16], "critical": [44, 24], "dodge": [14, 0], "hurt": [16, 0], "death": [40, 0], "stand": [1, 0]}


func _length(f: Dictionary, move: String) -> float:
	return f.art.moves[move].frames.size() if f.art.size() else PLAIN[move][0]


func _hit_at(f: Dictionary, move: String) -> float:
	return f.art.moves[move].hit if f.art.size() else PLAIN[move][1]


# ── drawing ──────────────────────────────────────────────────────────────
func _draw() -> void:
	if scene == null:
		return
	draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.55))
	var at := ((size - CELL * S) / 2).round() + Vector2(0, -40)
	draw_rect(Rect2(at - Vector2(6, 6), CELL * S + Vector2(12, 122)), Color("#12161f"))
	draw_rect(Rect2(at - Vector2(6, 6), CELL * S + Vector2(12, 122)), Color("#8a7443"), false, 2.0)
	var jolt := Vector2(roundf(sin(shake * 2.4) * minf(shake, 6.0)), 0)
	draw_texture_rect(scene, Rect2(at, CELL * S), false)
	var striker := left if now.is_empty() or left.unit == now.by else right
	for f in ([right, left] if striker == left else [left, right]):
		_draw_fighter(f, at + jolt)
	var font := ThemeDB.fallback_font
	for p in pops:
		if p[2] >= 0:
			var word: bool = not str(p[0]).is_valid_int()
			var big := 26 if word else 40
			var where := at + Vector2(p[1] * S - 60, (30 if word and p[0] != "Miss" else 44) * S - minf(p[2], 12) * 3)
			draw_string_outline(font, where, p[0], HORIZONTAL_ALIGNMENT_CENTER, 120, big, 8, Color("#12161f"))
			draw_string(font, where, p[0], HORIZONTAL_ALIGNMENT_CENTER, 120, big, p[3])
	_draw_card(left, at + Vector2(0, CELL.y * S + 8), font)
	_draw_card(right, at + Vector2(CELL.x * S / 2 + 4, CELL.y * S + 8), font)


func _draw_card(f: Dictionary, at: Vector2, font: Font) -> void:
	var u = f.unit
	var tint: Color = {"player": Color("#3f6fc4"), "enemy": Color("#b8433a"), "ally": Color("#3f8f4e")}.get(u.team, Color("#7a7568"))
	draw_rect(Rect2(at, Vector2(CELL.x * S / 2 - 4, 100)), tint.darkened(0.62))
	draw_rect(Rect2(at, Vector2(CELL.x * S / 2 - 4, 4)), tint)
	draw_string(font, at + Vector2(12, 30), u.name, HORIZONTAL_ALIGNMENT_LEFT, 250, 20, Color.WHITE)
	draw_string(font, at + Vector2(12, 52), u.weapon.name if u.weapon else "Unarmed", HORIZONTAL_ALIGNMENT_LEFT, 250, 15, Color("#c9c2ae"))
	var num: Dictionary = numbers.get(u, {})
	var times: int = ((2 if num.dbl else 1) + num.get("times", 1) - 1) if num.size() else 1
	var line := "Hit %d   Damage %d%s   Crit %d" % [num.hit, num.dmg, " x%d" % times if times > 1 else "", num.crit] if num.size() else "Cannot strike back"
	draw_string(font, at + Vector2(150, 30), line, HORIZONTAL_ALIGNMENT_RIGHT, 234, 15, Color("#e9e2cf"))
	var width := 300.0
	draw_rect(Rect2(at + Vector2(12, 68), Vector2(width + 4, 18)), Color("#0c0f15"))
	draw_rect(Rect2(at + Vector2(14, 70), Vector2(roundf(width * f.shown / u.max_hp), 14)), Color("#d9b26a"))
	draw_rect(Rect2(at + Vector2(14, 70), Vector2(roundf(width * f.hp / float(u.max_hp)), 14)), Color("#6fc46a") if f.hp * 3 > u.max_hp else Color("#e0604c"))
	draw_string(font, at + Vector2(326, 84), "%d / %d" % [f.hp, u.max_hp], HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color.WHITE)


func _draw_fighter(f: Dictionary, at: Vector2) -> void:
	if f.move == "death" and f.frame >= _length(f, "death") and f.art.is_empty():
		return
	var mirror: bool = f == right
	if f.art.size():
		var frames: Array = f.art.moves[f.move].frames
		var i := int(f.frame)
		var c: Array = f.art.cells[frames[i % frames.size() if f.move == "stand" else mini(i, frames.size() - 1)]]
		var x: float = c[4]
		if mirror:
			x = LEFT_X + RIGHT_X - c[4] - c[2]
		_blit(f.art.tex, Rect2(at + Vector2(x, c[5]) * S, Vector2(c[2], c[3]) * S), Rect2(c[0], c[1], c[2], c[3]), mirror)
		return
	_draw_plain(f, at, mirror)


func _blit(tex: Texture2D, to: Rect2, from: Rect2, mirror: bool, tint := Color.WHITE) -> void:
	if mirror:                                 # a negative width draws the picture flipped, in the same place
		to.size.x = -to.size.x
	draw_texture_rect_region(tex, to, from, tint)


## a map sprite at twice the painted fighters' pixel size: dash in, swing, step back; bows and tomes shoot
func _draw_plain(f: Dictionary, at: Vector2, mirror: bool) -> void:
	var u = f.unit
	var way := "left" if mirror else "right"
	var toward := -1.0 if mirror else 1.0
	var t: float = f.frame
	var pose := "idle"
	var x := 0.0
	var tint := Color.WHITE
	var far: bool = u.weapon != null and u.weapon.range[1] > 1
	match f.move:
		"attack", "critical":
			var hit := _hit_at(f, f.move)
			var reach := 0.0 if far else 96.0
			if t < hit - 6:
				pose = "windup"
				x = -4.0 * minf(1, t / 5)
			elif t < hit:
				pose = "windup" if far else "walk"
				x = reach * (t - hit + 6) / 6
			elif t < hit + 9:
				pose = "slash" if t < hit + 4 else "follow"
				x = reach
			else:
				pose = "walk"
				x = reach * maxf(0, 1 - (t - hit - 9) / 9)
			if far and t >= hit - 8 and t < hit:
				_draw_shot(u, at, mirror, (t - hit + 8) / 8)
		"dodge":
			pose = "parry"
			x = -14.0 * sin(PI * minf(1, t / 14))
		"hurt":
			pose = "hurt"
			x = -8.0 * sin(PI * minf(1, t / 16))
		"death":
			pose = "hurt"
			x = -8.0
			tint.a = clampf(1.3 - t / 26, 0, 1)
	var atlas: Dictionary = atlases[u.sheet]
	var name := "%s_%s_%d" % [pose, way, int(t / 3) % 4 if pose == "walk" else 0]
	if not atlas.has(name):
		name = "walk_%s_0" % way
	var c: Array = atlas[name]
	var home := LEFT_X if not mirror else RIGHT_X
	var k := S * 2
	var corner := at + Vector2((home + x * toward) * S - 16 * k, FEET * S - 31 * k).round()
	draw_texture_rect_region(sheets["%s_%s" % [u.sheet, u.team]], Rect2(corner, Vector2(32, 32) * k), Rect2(c[0], c[1], c[2], c[3]), tint)


func _draw_shot(u, at: Vector2, mirror: bool, part: float) -> void:
	var from := RIGHT_X - 16 if mirror else LEFT_X + 16
	var to := LEFT_X + 8 if mirror else RIGHT_X - 8
	var p := at + (Vector2(lerpf(from, to, part), 74 - 10 * sin(PI * part)) * S).round()
	if u.weapon.type == "bow":
		draw_rect(Rect2(p - Vector2(8 * S / 2.0, S / 2.0), Vector2(8 * S, S)), Color("#e6d9b8"))
		draw_rect(Rect2(p + Vector2((-5 if mirror else 3) * S, -S), Vector2(2 * S, 2 * S)), Color("#8d97a6"))
		return
	var hue: Color = {"fire": Color("#ff8a3c"), "water": Color("#58a8f0"), "wind": Color("#9be08a"), "earth": Color("#c09a5c"),
		"dark": Color("#9a5cd0"), "light": Color("#ffe890")}.get(u.weapon.get("element"), Color("#ff8a3c"))
	for r in [[4, hue.darkened(0.35)], [3, hue], [1, Color.WHITE]]:
		draw_rect(Rect2(p - Vector2(r[0], r[0]) * S, Vector2(r[0], r[0]) * 2 * S), r[1])


# ── the painted ground behind them ───────────────────────────────────────
func _paint_scene(biome: String) -> Texture2D:
	var c: Array = SCENES.get(biome, SCENES.frontier).map(func(x): return Color(x))
	var img := Image.create_empty(int(CELL.x), int(CELL.y), false, Image.FORMAT_RGB8)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(biome)
	var bayer := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
	var horizon := 74
	for y in horizon:
		var t := y / float(horizon) * 4
		for x in int(CELL.x):
			var band := floorf(t) + (1.0 if (t - floorf(t)) * 16 > bayer[(y % 4) * 4 + x % 4] else 0.0)
			img.set_pixel(x, y, c[0].lerp(c[1], band / 4))
	if biome in INDOORS:
		for y in range(20, horizon):                       # a wall of cut stone
			for x in int(CELL.x):
				var row := y / 9
				var seam := y % 9 == 0 or (x + row * 11) % 22 == 0
				img.set_pixel(x, y, c[2] if seam else c[3].darkened(0.08 * ((x + row * 11) / 22 * 7 % 3)))
	else:
		for ridge in [[52, 14, c[2]], [66, 9, c[3]]]:
			var here := float(ridge[0])
			var goal := here
			for x in int(CELL.x):
				if x % 14 == 0:
					goal = ridge[0] + rng.randf_range(-ridge[1], ridge[1] * 0.4)
				here = move_toward(here, goal, 0.8)
				for y in range(int(here), horizon):
					img.set_pixel(x, y, ridge[2].lightened(0.12) if y == int(here) else ridge[2])
	for y in range(horizon, int(CELL.y)):
		var t := (y - horizon) / float(CELL.y - horizon) * 3
		for x in int(CELL.x):
			var band := floorf(t) + (1.0 if (t - floorf(t)) * 16 > bayer[(y % 4) * 4 + x % 4] else 0.0)
			img.set_pixel(x, y, c[4].lerp(c[5], band / 3))
	for i in 46:                                           # tufts and stones, thicker toward the front
		var y := horizon + 2 + int(pow(rng.randf(), 0.7) * (CELL.y - horizon - 4))
		var x := rng.randi_range(1, int(CELL.x) - 5)
		for k in 1 + (y - horizon) / 10:
			img.set_pixel(x + k, y, c[4].lightened(0.14) if i % 2 else c[5].darkened(0.16))
	return ImageTexture.create_from_image(img)
