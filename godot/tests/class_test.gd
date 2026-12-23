extends SceneTree
## The classes and their skills:  godot --headless --path . -s tests/class_test.gd [-- --part=data|promote|skills|campaign]
## 1. data: all 120 classes have a parent, skills, a sprite, and weapons the armoury can supply at every tier
## 2. promote: every one of the 111 promotions works from the camp, and the promoted soldier takes the field with its
##    class's move, mount, armour, sprite and skills
## 3. skills: every kind of skill part changes the numbers it should, on a cleared field
## 4. campaign: whole campaigns with the army promoted as soon as it may be, played by the computer; the log must
##    show no script errors (run_tests greps for them)

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
const Battle = preload("res://core/battle.gd")
const Dice = preload("res://core/dice.gd")

var failures: Array = []
var checks := 0


func fail(what: String) -> void:
	failures.append(what)
	printerr("FAIL ", what)


func expect(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		fail(what)


# ── 1. data ──────────────────────────────────────────────────────────────
func check_data() -> void:
	var tree: Dictionary = DB.d.class_tree
	expect(tree.size() == 120, "%d classes, not 120" % tree.size())
	var kinds_by_tier := [{}, {}, {}]
	for line in DB.d.tiers:
		for t in 3:
			kinds_by_tier[t][DB.kind_of(DB.d.tiers[line][t])] = true
	for id in tree:
		var c: Dictionary = tree[id]
		if c.tier > 0:
			expect(tree.has(c.parent) and tree[c.parent].tier == c.tier - 1, id + ": bad parent")
			expect(c.skills.size() == c.tier, id + ": %d skills" % c.skills.size())
			expect(c.skills.slice(0, c.tier - 1) == tree[c.parent].skills, id + ": does not keep its parent's skill")
			expect(c.level == (10 if c.tier == 1 else 20), id + ": level gate %d" % c.level)
			expect(DB.d.items.has(c.item), id + ": no seal")
		for s in c.skills:
			expect(DB.d.skills.has(s), id + ": no skill " + s)
		for k in c.weapons:
			for t in 3:
				expect(kinds_by_tier[t].has(k), "%s: the armoury has no %s at tier %d" % [id, k, t])
		expect(FileAccess.file_exists("res://sprites/%s_player.webp" % c.sheet), id + ": no sprite " + c.sheet)
		expect(c.growth.size() == 8 and c.growth.all(func(g): return g >= 0 and g <= 1), id + ": growth")
		if c.tier == 0:
			var p: Dictionary = DB.d.player_classes[id]
			expect(c.move == p.move and c.mounted == p.mounted and c.armoured == p.armoured and c.growth == p.growth \
				and c.skills.is_empty(), id + ": a base class differs from player_classes (parity depends on it)")
	for s in DB.d.skills:
		expect(tree.values().any(func(c): return s in c.skills), "skill %s belongs to no class" % s)
	print("data: %d classes, %d skills" % [tree.size(), DB.d.skills.size()])


# ── 2. promote ───────────────────────────────────────────────────────────
func someone_of(st, base: String) -> String:
	for c in DB.d.roster:
		if c.cls == base:
			if not st.members.has(c.key):
				st.enlist(c.key, 12)
			return c.key
	return ""


func promote_to(st, key: String, id: String) -> bool:
	var c: Dictionary = DB.d.class_tree[id]
	var m: Dictionary = st.members[key]
	m.level = maxi(m.level, c.level)
	m.inventory.append(c.item)
	var hp: int = m.stats.hp
	var seals: int = m.inventory.count(c.item)
	if not st.promote(key, id):
		fail("%s cannot become a %s: %s" % [key, id, st.promotions(key)])
		return false
	expect(m.cls == id, "%s is not a %s" % [key, id])
	expect(m.stats.hp == hp + c.bonus.hp, "%s: HP bonus" % id)
	expect(m.inventory.count(c.item) == seals - 1, "%s: the seal was not used" % id)
	expect(st.can_use(key, m.inventory[0]), "%s holds %s, which a %s cannot use" % [key, m.inventory[0], id])
	if c.get("element", "") != "":
		expect(DB.d.items[m.inventory[0]].element == c.element, id + ": not handed its own element")
	return true


func check_field(st, key: String) -> void:
	var c: Dictionary = DB.d.class_tree[st.members[key].cls]
	var b = Battle.new()
	b.setup(st, st.chapter, [key])
	var u = b.sides.player[0]
	expect(u.key == key, "deployed the wrong soldier")
	expect(u.move == c.move and u.mounted == c.mounted and u.armoured == c.armoured and u.sheet == c.sheet \
		and u.skills == c.skills and u.title == c.name, "%s on the field: move %d mounted %s armoured %s sheet %s skills %s" % [
			c.name, u.move, u.mounted, u.armoured, u.sheet, u.skills])
	expect(u.growth == c.growth.map(func(g): return DB.round_even(g * 100)), c.name + ": growth on the field")


func check_promotions() -> void:
	var count := 0
	for base in DB.d.class_tree:
		if DB.d.class_tree[base].tier != 0:
			continue
		for t1 in DB.d.class_tree:
			if DB.d.class_tree[t1].parent != base:
				continue
			for t2 in DB.d.class_tree:
				if DB.d.class_tree[t2].parent != t1:
					continue
				var st = State.new()
				st.start("normal", 7)
				var key := someone_of(st, base)
				if promote_to(st, key, t1):
					count += 1
					check_field(st, key)
					if promote_to(st, key, t2):
						count += 1
						check_field(st, key)
						var back = State.new()
						back.read_dict(DB.whole(JSON.parse_string(JSON.stringify(st.to_dict(), "", false, true))))
						expect(back.members[key].cls == t2, t2 + ": lost in a save and load")
	print("promote: %d promotions made (each first promotion again for each of its children)" % count)
	var st = State.new()                                     # late recruits bring the seals for their level
	st.start("normal", 7)
	for c in DB.d.roster:
		if not st.members.has(c.key):
			st.enlist(c.key, 25)
			var m: Dictionary = st.members[c.key]
			expect(m.level == 20 and "master_seal" in m.inventory and "advanced_seal" in m.inventory,
				"a level %d recruit carries %s" % [m.level, m.inventory])
			var first: Array = st.promotions(c.key).filter(func(p): return p.ok)
			expect(first.size() == 3 and st.promote(c.key, first[0].id), "a recruit cannot promote with its own seal")
			var second: Array = st.promotions(c.key).filter(func(p): return p.ok)
			expect(second.size() > 0 and st.promote(c.key, second[0].id) and not "advanced_seal" in m.inventory,
				"a recruit cannot promote a second time with its own seal")
			break
	var camp = State.new()                                   # handing things over in camp
	camp.start("normal", 7)
	var two: Array = camp.army().slice(0, 2)
	var giver: Dictionary = camp.members[two[0]]
	var taker: Dictionary = camp.members[two[1]]
	giver.inventory = [giver.inventory[0], "vulnerary", giver.inventory[0]]
	var weapon: String = giver.inventory[0]
	expect(camp.give(two[0], two[1], 0) == "" and taker.inventory.has(weapon) and giver.inventory[0] == weapon,
		"giving the weapon in hand: the spare is taken up (%s)" % [giver.inventory])
	while taker.inventory.size() < DB.d.camp.carry:
		taker.inventory.append("vulnerary")
	expect(camp.give(two[0], two[1], 0) != "" and giver.inventory.size() == 2, "a full pack took more")
	expect(camp.give(two[0], two[0], 0) != "" and camp.give(two[0], two[1], 9) != "", "gave to oneself or gave nothing")
	var early = State.new()
	early.start("normal", 7)
	var fresh_ones: Array = DB.d.roster.filter(func(c): return not early.members.has(c.key))
	early.enlist(fresh_ones[0].key, 11)
	expect(early.members[fresh_ones[0].key].inventory.count("master_seal") == 0, "a level 9 recruit brought a seal")
	var c2: Dictionary = fresh_ones[1]
	early.enlist(c2.key, 12)
	expect(early.members[c2.key].inventory == [DB.weapon_for(DB.d.player_classes[c2.cls].weapon, 12), "vulnerary",
		"master_seal"], "a level 10 recruit carries %s" % [early.members[c2.key].inventory])


# ── 3. skills ────────────────────────────────────────────────────────────
var b
var me                                   # player unit
var foe                                  # enemy unit
var friend                               # a second player unit


func plain_row(n: int) -> Vector2i:
	## the first spot with n plain tiles in a row going right, and open plain above and below them
	for y in range(1, b.h - 1):
		for x in range(1, b.w - n - 1):
			var ok := true
			for i in n:
				for dy in [-1, 0, 1]:
					var t: Dictionary = b.ter(Vector2i(x + i, y + dy))
					if t.avoid != 0 or t.defence != 0 or t.foot != 1 or t.heal != 0:
						ok = false
			if ok:
				return Vector2i(x, y)
	return Vector2i(-1, -1)


func fresh() -> void:
	var st = State.new()
	st.start("normal", 11)
	b = Battle.new()
	b.setup(st, 1)
	b.dice = Dice.new(5)
	b.lay = b.lay.duplicate(true)               # a flat practice field in the corner, on a copy of the map
	for y in range(1, 6):
		var row: String = b.lay.terrain[y]
		b.lay.terrain[y] = row.substr(0, 1) + ".".repeat(7) + row.substr(8)
		for x in range(1, 8):
			b.foot[y * b.w + x] = 1
			b.mount[y * b.w + x] = 1
	me = b.sides.player[0]
	friend = b.sides.player[1]
	foe = b.sides.enemy[0]
	for t in b.sides:
		b.sides[t] = []
	b.sides.player = [me, friend]
	b.sides.enemy = [foe]
	var at := plain_row(5)
	me.pos = at
	foe.pos = at + Vector2i(1, 0)
	friend.pos = at + Vector2i(0, 1)
	for u in [me, foe, friend]:
		u.key = ""                     # no support bonuses
		u.lord = false
		u.boss = false
		u.skills = []
		u.status = {}
		u.armoured = false
		u.mounted = false
		u.max_hp = 40
		u.hp = 40
		u.strength = 10
		u.magic = 8
		u.skill = 20
		u.speed = 12
		u.luck = 0
		u.defence = 4
		u.resistance = 2
		u.move = 5
		u.weapon = DB.d.items.iron_sword
		u.items = ["iron_sword"]


func with(skill_id: String, parts: Array) -> String:
	DB.d.skills[skill_id] = {"name": skill_id, "text": "", "parts": parts}
	return skill_id


func delta(name: String, before: Dictionary, after: Dictionary, want: Dictionary) -> void:
	for k in ["hit", "dmg", "crit"]:
		var got: int = after[k] - before[k]
		expect(got == want.get(k, 0), "%s: %s changed by %d, not %d" % [name, k, got, want.get(k, 0)])


func check_skills() -> void:
	fresh()
	expect(plain_row(5).x >= 0, "no open ground on chapter 1's map for the skill checks")
	var f0: Dictionary = b.forecast(me, foe, me.pos)
	expect(f0.hit > 20 and f0.hit < 80 and f0.crit >= 0 and f0.dmg > 3, "baseline numbers are not in a useful range: %s" % f0)

	# mod: conditions and adds
	me.skills = ["duelists_eye"]
	delta("Duelist's Eye", f0, b.forecast(me, foe, me.pos), {"hit": 10, "crit": 10})
	me.weapon = DB.d.items.iron_axe
	var axe0: Dictionary = b.forecast(me, foe, me.pos)
	me.skills = []
	delta("Duelist's Eye with an axe", axe0, b.forecast(me, foe, me.pos), {})
	me.weapon = DB.d.items.iron_sword
	me.skills = ["charge"]
	delta("Charge", f0, b.forecast(me, foe, me.pos), {"dmg": 3})
	expect(b.forecast(foe, me, foe.pos).counter.dmg == f0.counter.dmg, "Charge works when attacked")
	me.skills = ["valor"]
	delta("Valor at full HP", f0, b.forecast(me, foe, me.pos), {"dmg": 3, "hit": 10})
	me.hp = 39
	var hurt0: Dictionary = b.forecast(me, foe, me.pos)
	delta("Valor scratched", f0, hurt0, {})
	me.hp = 40
	me.skills = ["brotherhood"]
	delta("Brotherhood with a friend beside", f0, b.forecast(me, foe, me.pos), {"dmg": 2})
	friend.pos += Vector2i(0, 1)
	delta("Brotherhood alone", f0, b.forecast(me, foe, me.pos), {})
	friend.pos -= Vector2i(0, 1)
	me.skills = []
	foe.skills = ["iron_skin"]
	delta("Iron Skin", f0, b.forecast(me, foe, me.pos), {"dmg": -2})
	foe.skills = ["warding_faith"]
	delta("Warding Faith against a sword", f0, b.forecast(me, foe, me.pos), {})
	foe.skills = ["bluff"]
	delta("Bluff when attacked", f0, b.forecast(me, foe, me.pos), {"hit": -20})
	foe.skills = []
	me.skills = ["ride_down"]
	foe.hp = 20
	var half0: Dictionary = b.forecast(me, foe, me.pos)
	me.skills = []
	delta("Ride Down on the hurt", b.forecast(me, foe, me.pos), half0, {"dmg": 2, "crit": 10})
	foe.hp = 40
	me.skills = ["line_breaker"]
	foe.armoured = true
	delta("Line Breaker on armour", f0, b.forecast(me, foe, me.pos), {"dmg": 4})
	foe.armoured = false
	me.skills = ["swift_shot"]
	expect(not b.forecast(me, foe, me.pos).dbl, "Swift Shot with a sword doubles")

	# aura: an ally's banner, near and far
	me.skills = []
	friend.skills = ["command"]
	delta("Command beside", f0, b.forecast(me, foe, me.pos), {"hit": 10, "dmg": 1})
	friend.pos += Vector2i(0, 2)
	delta("Command 3 tiles off", f0, b.forecast(me, foe, me.pos), {})
	friend.pos -= Vector2i(0, 2)
	friend.skills = ["bulwark"]
	delta("Bulwark on the one attacked", b.forecast(foe, me, foe.pos), b.forecast(foe, me, foe.pos), {})
	var hit_me: int = b.forecast(foe, me, foe.pos).dmg
	friend.skills = []
	expect(b.forecast(foe, me, foe.pos).dmg - hit_me == 2, "Bulwark: 2 less damage taken")

	# brave and vantage
	me.skills = ["twin_cut"]
	expect(b.forecast(me, foe, me.pos).times == 2, "Twin Cut does not strike twice")
	var strikes: Array = b.fight(me, foe)
	expect(strikes.filter(func(s): return s.by == me).size() == 2 and strikes[0].by == me, "Twin Cut: %d strikes" % strikes.size())
	fresh()
	foe.skills = ["omen"]
	foe.hp = 20
	strikes = b.fight(me, foe)
	expect(strikes[0].by == foe, "Omen: the hurt defender did not strike first")

	# counter, nocounter, reach
	fresh()
	me.weapon = DB.d.items.iron_bow
	foe.pos = me.pos + Vector2i(2, 0)
	expect(b.forecast(me, foe, me.pos).counter.is_empty(), "a sword answers a bow at 2 tiles")
	foe.skills = ["spell_ward"]
	expect(not b.forecast(me, foe, me.pos).counter.is_empty(), "Spell Ward does not answer at 2 tiles")
	expect(Battle.reach_of(me) == [2, 2], "a bow's reach")
	me.skills = ["longshot"]
	expect(Battle.reach_of(me) == [2, 3], "Longshot reach %s" % [Battle.reach_of(me)])
	me.skills = ["longshot", "close_quarters"]
	expect(Battle.reach_of(me) == [1, 3], "Longshot and Close Quarters reach %s" % [Battle.reach_of(me)])
	fresh()
	me.skills = ["ambush"]
	expect(not b.forecast(me, foe, me.pos).counter.is_empty(), "Ambush from open ground stops the counter")
	b.ter(me.pos)                                   # (the field has no cover here; a forced cover tile follows)
	var cover := Vector2i(-1, -1)
	for y in b.h:
		for x in b.w - 1:
			var t: Dictionary = b.ter(Vector2i(x, y))
			if t.avoid > 0 and t.foot < 99 and b.ter(Vector2i(x + 1, y)).foot < 99:
				cover = Vector2i(x, y)
				break
		if cover.x >= 0:
			break
	if cover.x >= 0:
		me.pos = cover
		foe.pos = cover + Vector2i(1, 0)
		friend.pos = Vector2i(-5, -5)
		expect(b.forecast(me, foe, me.pos).counter.is_empty(), "Ambush from cover leaves a counter")

	# procs, forced to always happen
	fresh()
	me.skills = [with("t_lethal", [{"kind": "proc", "on": "hit", "chance": 100, "effect": "lethal"}])]
	var dealt := false
	for i in 6:
		var s: Array = b.fight(me, foe)
		if foe.hp <= 0:
			dealt = s.any(func(e): return "t_lethal" in e.skills)
			break
		foe.hp = 40
	expect(dealt, "a sure Lethality never killed")
	fresh()
	me.skills = [with("t_poison", [{"kind": "proc", "on": "hit", "chance": 100, "effect": "poison"}])]
	foe.weapon = null
	for i in 6:
		b.fight(me, foe)
		if foe.status.has("poison"):
			break
	expect(foe.status.get("poison", 0) == 3, "poison not applied: %s" % foe.status)
	var hp: int = foe.hp
	b._mend(["enemy"])
	expect(foe.hp == hp - 3 and foe.status.poison == 2, "poison did not bite: %d -> %d, %s" % [hp, foe.hp, foe.status])
	foe.hp = 2
	b._mend(["enemy"])
	expect(foe.hp == 1, "poison killed or did nothing: %d" % foe.hp)
	b._mend(["enemy"])
	expect(not foe.status.has("poison"), "poison never wore off")
	fresh()
	foe.status = {"weaken": 2}
	delta("Weakened", f0, b.forecast(me, foe, me.pos), {"dmg": 3})
	foe.status = {"hex": 2}
	expect(b.forecast(foe, me, foe.pos).hit == b.forecast(foe, me, foe.pos).hit and b.forecast(me, foe, me.pos).hit == mini(100, f0.hit + 15),
		"Hexed: avoid not lowered")
	foe.status = {"slow": 2}
	expect(Battle.move_of(foe) == foe.move - 2, "Slowed: move")
	foe.status = {}
	fresh()
	me.skills = [with("t_sol", [{"kind": "proc", "on": "hit", "chance": 100, "effect": "sol"}])]
	me.hp = 10
	for i in 6:
		var s: Array = b.fight(me, foe)
		if s.any(func(e): return e.by == me and e.hit):
			break
	expect(me.hp > 10, "a sure Sol healed nothing")
	fresh()
	foe.skills = [with("t_pavise", [{"kind": "proc", "on": "struck", "chance": 100, "effect": "pavise"}])]
	var f: Dictionary = b.forecast(me, foe, me.pos)
	for i in 6:
		var s: Array = b.fight(me, foe)
		var mine: Array = s.filter(func(e): return e.by == me and e.hit and not e.crit)
		if mine.size():
			expect(mine[0].dmg == f.dmg / 2, "a sure Pavise: %d of %d" % [mine[0].dmg, f.dmg])
			break
	fresh()
	me.skills = [with("t_luna", [{"kind": "proc", "on": "hit", "chance": 100, "effect": "luna"}])]
	f = b.forecast(me, foe, me.pos)
	for i in 6:
		var s: Array = b.fight(me, foe)
		var mine: Array = s.filter(func(e): return e.by == me and e.hit and not e.crit)
		if mine.size():
			expect(mine[0].dmg == f.dmg + foe.defence / 2, "a sure Luna: %d, not %d" % [mine[0].dmg, f.dmg + foe.defence / 2])
			break

	# phases, healing, experience, items
	fresh()
	me.skills = ["sanctified"]
	me.hp = 10
	b._mend(["player"])
	expect(me.hp == 18, "Sanctified: %d" % me.hp)
	me.skills = ["channel"]
	friend.hp = 10
	friend.status = {"hex": 2}
	b._mend(["player"])
	expect(friend.hp == 15 and friend.status.is_empty(), "Channel: %d %s" % [friend.hp, friend.status])
	fresh()
	me.weapon = DB.d.items.heal_staff
	friend.hp = 10
	me.skills = ["benediction"]
	expect(b.heal(me, friend) == 10 + me.magic + 5, "Benediction")
	me.skills = ["grace"]
	expect(Battle.reach_of(me) == [1, 3], "Grace reach")
	friend.hp = 39
	friend.status = {"poison": 3}
	expect(b.patients_from(me, me.pos).has(friend), "Grace cannot cleanse a poisoned friend")
	b.heal(me, friend)
	expect(friend.status.is_empty(), "Grace did not cleanse")
	friend.status = {"poison": 3}                      # auto-play: a healer with Grace ends ailments from 3 tiles
	friend.pos = me.pos + Vector2i(0, 3) if b.inside(me.pos + Vector2i(0, 3)) else me.pos + Vector2i(3, 0)
	var plan: Dictionary = b._auto_heal(me)
	expect(plan.get("kind", "") == "heal" and plan.target == friend and plan.dest == me.pos,
		"auto-play Grace heals from where it stands: %s" % [plan])
	friend.status = {}
	friend.hp = friend.max_hp
	expect(b._auto_heal(me).is_empty(), "auto-play heals the whole")
	friend.hp = 10
	friend.pos = me.pos + Vector2i(0, 1)
	me.skills = []
	plan = b._auto_heal(me)
	expect(plan.get("kind", "") == "heal" and plan.dest == me.pos, "auto-play heals a friend beside it without skills")
	fresh()                                            # auto-play: a Paladin takes up the staff, then the lance again
	me.cls = "paladin"
	me.skills = DB.d.class_tree.paladin.skills.duplicate()
	me.items = ["iron_lance", "heal_staff"]
	me.weapon = DB.d.items.iron_lance
	friend.hp = 10
	plan = b.auto_plan(me, {})
	expect(plan.kind == "heal" and plan.target == friend and me.staff(), "a Paladin does not take up its staff: %s" % [plan])
	friend.hp = friend.max_hp
	plan = b.auto_plan(me, {})
	expect(plan.kind != "heal" and me.weapon == DB.d.items.iron_lance, "a Paladin keeps the staff in hand: %s" % [plan])
	me.skills = ["scholar"]
	var exp0: int = me.exp
	b.gain(me, 20)
	expect(me.exp == exp0 + 30, "Scholar: %d" % (me.exp - exp0))
	me.skills = ["distillation"]
	me.items = ["vulnerary"]
	me.max_hp = 99
	me.hp = 1
	var healed: int = b.use_item(me, 0)
	expect(healed == DB.d.items.vulnerary.effect_amount + 10, "Distillation: %d" % healed)

	# movement
	fresh()
	me.move = 2
	var past: Vector2i = foe.pos + Vector2i(1, 0)
	friend.pos = me.pos + Vector2i(0, 2)
	expect(not past in b.moves(me), "walked through an enemy")
	me.skills = ["vault"]
	expect(past in b.moves(me) and not foe.pos in b.moves(me), "Vault: %s" % [b.moves(me)])
	me.skills = []
	var rough := Vector2i(-1, -1)
	for y in b.h:
		for x in b.w:
			if b.lay.terrain[y][x] == "T" and Battle.dist(Vector2i(x, y), me.pos) > 0:
				rough = Vector2i(x, y)
				break
		if rough.x >= 0:
			break
	if rough.x >= 0:
		me.pos = rough
		me.move = 1
		var slow: int = b.moves(me).size()
		me.skills = ["wayfarer"]
		expect(b.moves(me).size() >= slow, "Wayfarer moves less")
		var flood: Dictionary = b.flood(me, 1, {})
		for p in flood:
			expect(b.ter(p).foot <= 1 or b.lay.terrain[p.y][p.x] in DB.d.skills.wayfarer.parts[0].marks or p == me.pos,
				"Wayfarer crossed %s for 1" % b.ter(p).name)

	# kills: plunder, vigor, recoil
	fresh()
	me.skills = ["pillage", "infernal_pact"]
	me.hp = 20
	foe.hp = 1
	for i in 6:
		b.fight(me, foe)
		if foe.hp <= 0:
			break
		foe.hp = 1
	expect(foe.hp <= 0 and b.plunder == 100, "Pillage gold %d" % b.plunder)
	expect(me.hp == 20 + 8 - 3, "Pillage heal and Infernal Pact recoil: %d" % me.hp)
	expect(b.outcome().gold == 100, "the plunder is not in the outcome")

	# versatile
	fresh()
	foe.weapon = DB.d.items.iron_lance
	var worse: Dictionary = b.forecast(me, foe, me.pos)
	expect(worse.edge < 0, "sword against lance has no disadvantage here")
	me.skills = ["versatile"]
	expect(b.forecast(me, foe, me.pos).edge == 0, "Versatile kept the disadvantage")

	# every skill, on both sides, through a whole fight and a phase
	for s in DB.d.skills:
		if s.begins_with("t_"):
			continue
		for side in 2:
			fresh()
			(me if side == 0 else foe).skills = [s]
			friend.skills = [s]
			b.forecast(me, foe, me.pos)
			b.fight(me, foe)
			b._mend(["player", "enemy"])
			b.moves(me)
	for s in DB.d.skills.keys():
		if s.begins_with("t_"):
			DB.d.skills.erase(s)

	# a battle saved with skills and ailments in play loads the same, and names what is at work
	fresh()
	me.skills = ["duelists_eye", "twin_cut"]
	friend.skills = ["command"]
	foe.status = {"hex": 2, "poison": 1}
	var saved: Dictionary = DB.whole(JSON.parse_string(JSON.stringify(b.to_dict(), "", false, true)))
	var again = Battle.new()
	again.read_dict(b.st, saved)
	var them: Array = again.all_units().filter(func(u): return u.uid == me.uid or u.uid == foe.uid)
	expect(them.size() == 2 and them.any(func(u): return u.skills == me.skills) and them.any(func(u): return u.status == foe.status),
		"skills and ailments lost in a battle save")
	var named: Array = b.active_skills(me, foe, true, me.pos, 1)
	expect("Duelist's Eye" in named and "Twin Cut" in named and named.any(func(x): return x.begins_with("Command (")),
		"the forecast names: %s" % [named])
	foe.skills = ["omen", "spell_ward"]
	foe.hp = foe.max_hp
	expect(not "Omen" in b.active_skills(foe, me, false, foe.pos, 1), "Omen named at full HP")
	foe.hp = foe.max_hp / 2
	expect("Omen" in b.active_skills(foe, me, false, foe.pos, 1), "Omen not named at half HP")
	expect(not "Omen" in b.active_skills(foe, me, true, foe.pos, 1), "Omen named for the attacker")
	expect("Spell Ward" in b.active_skills(foe, me, false, foe.pos, 2), "Spell Ward not named at 2 tiles")
	foe.skills = []
	foe.hp = foe.max_hp
	friend.pos = Vector2i(4, 3)                        # the middle of the practice field: the whole diamond fits
	expect(b.aura_tiles(friend).size() == 12 and b.aura_tiles(me).is_empty(), "aura tiles")

	# the army's skills in camp
	var st = State.new()
	st.start("normal", 3)
	var fence := someone_of(st, "yeoman")
	var cost: int = DB.d.items.elixir.cost
	expect(st.price("elixir") == cost, "a price without a fence")
	promote_to(st, fence, "poacher")
	promote_to(st, fence, "fence")
	expect(st.price("elixir") == cost * 75 / 100, "Black Market: %d" % st.price("elixir"))
	var smith := someone_of(st, "artificer")
	promote_to(st, smith, "bladesmith")
	promote_to(st, smith, "guildmaster")
	expect(st.army_parts("alms").size() == 1, "Guild Contracts not found in the army")
	print("skills: checked")


# ── 4. campaign ──────────────────────────────────────────────────────────
var seen := {}
var turn_of := 0                       # promotions take each option in turn, so every class gets its go
var taken := 0                         # gold the skills brought in




func promote_army(st, pick: int) -> void:
	for k in st.army():
		var m: Dictionary = st.members[k]
		var tier: int = DB.d.class_tree[m.cls].tier
		if tier == 0 and st.chapter >= 6 or tier == 1 and st.chapter >= 14:
			var options: Array = DB.d.class_tree.keys().filter(func(id): return DB.d.class_tree[id].parent == m.cls)
			var id: String = options[(pick + turn_of) % options.size()]
			turn_of += 1
			m.level = maxi(m.level, DB.d.class_tree[id].level)
			m.inventory.append(DB.d.class_tree[id].item)
			st.promote(k, id)
		seen[m.cls] = true


func campaign(seed_n: int) -> void:
	var dice = Dice.new(seed_n)
	var st = State.new()
	st.start("normal", seed_n)
	var won := 0
	var fights := 0
	for n in range(1, 29):
		promote_army(st, seed_n)
		var out := {}
		var b2 = Battle.new()
		b2.setup(st)
		b2.dice = dice
		for u in b2.sides.player:
			if u.cls != "":
				seen[u.cls] = true
		while b2.result == "" and b2.turn <= 30:
			b2.auto_player_phase()
			b2.end_player_phase()
			if b2.result != "":
				break
			b2.auto_enemy_phase()
			if b2.result != "":
				break
			b2.end_turn()
		fights += 1
		taken += b2.plunder
		if b2.result == "win":
			won += 1
			out = b2.outcome()
		else:
			out = {"won": true, "turns": 0, "captured": false, "npcs_alive": true, "dead": [], "units": {}, "talked": [],
				"killed": {}, "fled": {}, "flee_kills": {}, "boss_killer": "", "support": {}}
		st.finish_chapter(out)
		if st.over or n == 28:
			break
		var cr: Dictionary = st.crossroads()
		if not cr.is_empty():
			st.choose(dice.pick(cr.options).id)
		if st.belief.divided():
			st.resolve_divided(dice.pick(["a", "b", "third"]))
		st.advance()
	print("campaign seed %d: %d battles, %d won, %d gold at the end" % [seed_n, fights, won, st.gold])


func _init() -> void:
	for script in [State, Battle]:                     # a script that does not compile must not pass as "no failures"
		if not script.can_instantiate():
			printerr("RESULT classes: FAIL (%s does not compile)" % script.resource_path)
			quit(1)
			return
	DB.load_all()
	var part := "all"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--part="):
			part = a.substr(7)
	var t0 := Time.get_ticks_msec()
	if part in ["all", "data"]:
		check_data()
	if part in ["all", "promote"]:
		check_promotions()
	if part in ["all", "skills"]:
		check_skills()
	if part in ["all", "campaign"]:
		for s in [1, 2, 3, 4, 5, 6]:
			campaign(s)
		print("gold taken by skills in battle: %d" % taken)
		expect(taken > 0, "no skill ever took gold in battle")
		var promoted := seen.keys().filter(func(id): return DB.d.class_tree[id].tier > 0)
		print("classes that took the field: %d promoted of 111" % promoted.size())
		expect(promoted.size() >= 75, "only %d promoted classes took the field" % promoted.size())
	print("RESULT classes %s: %s (%d checks, %d failures, %.1f s)" % [part, "PASS" if failures.is_empty() else "FAIL",
		checks, failures.size(), (Time.get_ticks_msec() - t0) / 1000.0])
	quit(0 if failures.is_empty() else 1)
