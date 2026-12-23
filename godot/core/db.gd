extends RefCounted
## The game's data (data/campaign.json, written by python/export_godot.py) and a few helpers every rule uses.

static var d := {}
static var people := {}          # roster key -> character
static var order := {}           # roster key -> place in the roster


static func load_all() -> void:
	if not d.is_empty():
		return
	d = read_json("res://data/campaign.json")
	for i in d.roster.size():
		people[d.roster[i].key] = d.roster[i]
		order[d.roster[i].key] = i


static func read_json(path: String):
	return whole(JSON.parse_string(FileAccess.get_file_as_string(path)))


## JSON has only decimals; give whole numbers back as ints
static func whole(v):
	match typeof(v):
		TYPE_FLOAT:
			return int(v) if v == floorf(v) and absf(v) < 1e15 else v
		TYPE_ARRAY:
			for i in v.size():
				v[i] = whole(v[i])
		TYPE_DICTIONARY:
			for k in v:
				v[k] = whole(v[k])
	return v


static func load_png(path: String) -> Texture2D:
	var img := Image.new()                      # raw bytes: works from a folder and from inside the .exe
	if path.ends_with(".webp"):
		img.load_webp_from_buffer(FileAccess.get_file_as_bytes(path))
	else:
		img.load_png_from_buffer(FileAccess.get_file_as_bytes(path))
	return ImageTexture.create_from_image(img)


## Sort by a key, keeping the order of equals (Godot's own sort does not). Keys may be numbers or arrays.
static func sorted(list: Array, key: Callable, reverse := false) -> Array:
	var rows: Array = []
	for i in list.size():
		rows.append([key.call(list[i]), i, list[i]])
	rows.sort_custom(func(a, b):
		if a[0] == b[0]:
			return a[1] < b[1]
		return a[0] > b[0] if reverse else a[0] < b[0])
	return rows.map(func(r): return r[2])


## halves go to the even neighbour, as in the stat tables
static func round_even(v: float) -> int:
	var f := floorf(v)
	if v - f == 0.5:
		return int(f) if int(f) % 2 == 0 else int(f) + 1
	return int(roundf(v))


# ── tables ───────────────────────────────────────────────────────────────
static func chapter(n: int) -> Dictionary:
	return d.chapters[n - 1]


static func person(key: String) -> String:
	if people.has(key):
		return people[key].name
	return key.capitalize() if key != "" else "nobody"


static func tier(n: int) -> int:
	return 0 if n <= 8 else (1 if n <= 19 else 2)


static func weapon_for(base: String, n: int) -> String:
	return d.tiers[base][tier(n)] if d.tiers.has(base) else base


## each weapon that belongs to an iron-steel-silver line, swapped for this chapter's tier
static func upgrade(inventory: Array, n: int) -> Array:
	return inventory.map(func(i):
		for line in d.tiers:
			if i in d.tiers[line]:
				return weapon_for(line, n)
		return i)


## the seals someone joining at this level brings, so a late recruit can promote up to the level it came at
static func seals_for(level: int) -> Array:
	var out: Array = d.items.keys().filter(func(i): return d.items[i].get("seal", false) and level >= d.items[i].at)
	return sorted(out, func(i): return d.items[i].at)


static func join_level(n: int) -> int:
	return maxi(1, round_even(0.8 * n))


static func enemy_level(n: int) -> int:
	return maxi(1, round_even(0.72 * (n - 1)))


static func stats_at(cls: Dictionary, level: int, bonus := 0) -> Dictionary:
	var out := {}
	for i in d.rules.stats.size():
		var v: float = cls.base[i] + cls.growth[i] * (level - 1)
		v += bonus * 2 if i == 0 else bonus
		out[d.rules.stats[i]] = round_even(v)
	return out


## every {key, routes, how, need} that can join in this chapter
static func chances(n: int) -> Array:
	var out: Array = []
	for c in d.roster:
		for j in c.joins:
			if j[0] == n:
				out.append({"key": c.key, "how": j[2], "need": j[3],
					"routes": null if j[1] == null else j[1].map(func(r): return str(r))})
	return out


# ── classes and skills ───────────────────────────────────────────────────
## what a class must know to hold this item: a tome's school, else the weapon type ("" for goods)
static func kind_of(item: String) -> String:
	var it: Dictionary = d.items[item]
	return it.get("kind", it.get("type", ""))


static func class_can_use(cls: String, item: String) -> bool:
	return d.items[item].has("type") and kind_of(item) in d.class_tree[cls].weapons


## "swords, lances and bows"
static func weapon_words(cls: String) -> String:
	var words: Array = d.class_tree[cls].weapons.map(func(k): return d.kind_names[k])
	if words.size() < 2:
		return words[0] if words.size() else "nothing"
	return ", ".join(words.slice(0, words.size() - 1)) + " and " + words[-1]


## every skill part of these skill ids, each with its skill id in .skill, kinds filtered when given
static func parts(skills: Array, kind := "") -> Array:
	var out: Array = []
	for s in skills:
		for p in d.skills[s].parts:
			if kind == "" or p.kind == kind:
				out.append(p.merged({"skill": s}))
	return out


## the skills a member of the army with this class would carry
static func class_skills(cls: String) -> Array:
	return d.class_tree[cls].skills
