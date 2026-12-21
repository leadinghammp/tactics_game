extends RefCounted
## What each soldier believes, and how decisions move it. A port of python/belief_drift.py.
## Four weights per unit that sum to 1: Mercy+Duty, Vengeance+Duty, Vengeance+Devotion, Mercy+Devotion.
## Axis 0 is Mercy (+) to Vengeance (-), axis 1 is Duty (+) to Devotion (-).

const DB = preload("res://core/db.gd")
const DIRECTIONS := ["mercy", "vengeance", "duty", "devotion"]
const SRC := {"mercy": [1, 2, 0, 3], "vengeance": [0, 3, 1, 2], "duty": [2, 3, 1, 0], "devotion": [0, 1, 3, 2]}
const OPPOSITE := {"mercy": "vengeance", "vengeance": "mercy", "duty": "devotion", "devotion": "duty"}

var ids: Array = []
var weights := PackedFloat64Array()
var q := PackedFloat64Array()          # four per unit
var yields := PackedFloat64Array()     # 1 - stubbornness


func copy():
	var out = get_script().new()
	out.ids = ids.duplicate()
	out.weights = weights.duplicate()
	out.yields = yields.duplicate()
	out.q = q.duplicate()
	return out


func add(id: String, weight: float, qs: Array, yld: float) -> void:
	var total := 0.0
	for v in qs:
		total += v
	ids.append(id)
	weights.append(weight)
	yields.append(yld)
	for v in qs:
		q.append(v / total)


func remove(id: String) -> void:
	var i := ids.find(id)
	ids.remove_at(i)
	weights.remove_at(i)
	yields.remove_at(i)
	for k in 4:
		q.remove_at(i * 4)


func axis(i: int, which: int) -> float:
	var k := i * 4
	return q[k] - q[k + 1] - q[k + 2] + q[k + 3] if which == 0 else q[k] + q[k + 1] - q[k + 2] - q[k + 3]


static func net_of(w: PackedFloat64Array, qs: PackedFloat64Array) -> PackedFloat64Array:
	var x := 0.0
	var y := 0.0
	var tw := 0.0
	var k := 0
	for v in w:
		var a := qs[k]
		var b := qs[k + 1]
		var c := qs[k + 2]
		var e := qs[k + 3]
		x += v * (a - b - c + e)
		y += v * (a + b - c - e)
		tw += v
		k += 4
	if tw <= 0:
		return PackedFloat64Array([0.0, 0.0])
	return PackedFloat64Array([x / tw, y / tw])


func net() -> PackedFloat64Array:
	return net_of(weights, q)


static func angle(x: float, y: float) -> float:
	return fposmod(rad_to_deg(atan2(y, x)), 360.0)


static func sector_of(x: float, y: float) -> int:
	return int(floorf(fposmod(angle(x, y) + 22.5, 360.0) / 45.0))


static func quadrant_of(x: float, y: float) -> int:
	return int(floorf(angle(x, y) / 90.0)) % 4


static func distance(a: int, b: int) -> int:
	var n := absi(a - b) % 8
	return mini(n, 8 - n)


func sector() -> int:
	var n := net()
	return sector_of(n[0], n[1])


func divided() -> bool:
	var n := net()
	return sqrt(n[0] * n[0] + n[1] * n[1]) < DB.d.belief.dead_zone


## move one unit's weights along a direction
func push_one(i: int, direction: String, shift: float) -> void:
	var s: Array = SRC[direction]
	var k := i * 4
	var a := q[k + s[0]]
	var b := q[k + s[1]]
	var avail := a + b
	if avail <= 1e-12:
		return
	var f := minf(shift * yields[i], avail) / avail
	var t0 := a * f
	var t1 := b * f
	q[k + s[0]] -= t0
	q[k + s[1]] -= t1
	q[k + s[2]] += t0
	q[k + s[3]] += t1


static func pushed_q(qs: PackedFloat64Array, ys: PackedFloat64Array, direction: String, shift: float) -> PackedFloat64Array:
	var out := qs.duplicate()
	var s: Array = SRC[direction]
	var s0: int = s[0]
	var s1: int = s[1]
	var d0: int = s[2]
	var d1: int = s[3]
	var k := 0
	for y in ys:
		var a := out[k + s0]
		var b := out[k + s1]
		var avail := a + b
		if avail > 1e-12:
			var f := minf(shift * y, avail) / avail
			var t0 := a * f
			var t1 := b * f
			out[k + s0] = a - t0
			out[k + s1] = b - t1
			out[k + d0] += t0
			out[k + d1] += t1
		k += 4
	return out


# ── decisions ────────────────────────────────────────────────────────────
## Who a decision is about: the named characters, then those most invested in its axis, up to about a third
## of the army. {"who": {id: true}, "rolls": {id: 0..1}}
func scope(named: Array, direction: String, dice) -> Dictionary:
	var involved: Array = named.filter(func(u): return u in ids)
	var target := maxi(involved.size(), DB.round_even(DB.d.belief.react * ids.size()))
	var which := 0 if direction in ["mercy", "vengeance"] else 1
	var rest := range(ids.size()).filter(func(i): return not ids[i] in involved)
	for i in DB.sorted(rest, func(i): return roundf(absf(axis(i, which)) * 1e9), true):
		if involved.size() >= target:
			break
		involved.append(ids[i])
	var out := {"who": {}, "rolls": {}}
	for u in involved:
		out.who[u] = true
	for u in ids:
		out.rolls[u] = dice.unit()
	return out


func scoped_pushed(direction: String, shift: float, sc: Dictionary):
	var b: Dictionary = DB.d.belief
	var out = copy()
	var which := 0 if direction in ["mercy", "vengeance"] else 1
	var sgn := 1.0 if direction in ["mercy", "duty"] else -1.0
	for i in ids.size():
		var way := direction
		var amount: float = shift * b.spill
		if sc.who.has(ids[i]):
			amount = minf(shift * b.boost, b.unit_cap)
			if out.axis(i, which) * sgn < -b.recoil_belief and sc.rolls.get(ids[i], 1.0) < b.recoil_chance:
				way = OPPOSITE[direction]
				amount = amount * b.recoil_strength
		out.push_one(i, way, amount)
	return out


## -> [new belief, the shift that landed]. In Acts 1-2 a push that would close off endings is shrunk.
func decide(direction: String, shift: float, act: int, sc: Dictionary) -> Array:
	var b: Dictionary = DB.d.belief
	shift = minf(shift, b.act_shift_max[act - 1])
	if act == 3:
		return [scoped_pushed(direction, shift, sc), shift]
	var s := shift
	while s > 1e-9:
		var trial = scoped_pushed(direction, s, sc)
		if trial.reachable(b.act3_scoped, b.min_endings) >= b.min_endings:
			return [trial, s]
		s = roundf((s - b.step) * 1e6) / 1e6
	return [self, 0.0]


# ── how many endings are still open ──────────────────────────────────────
func _reaches(levels: Array, target: int) -> bool:
	var cur := q
	for step in DB.d.belief.act3_steps:
		var best := cur
		var best_err := 1e9
		for way in DIRECTIONS:
			for s in levels:
				var trial := pushed_q(cur, yields, way, s)
				var n := net_of(weights, trial)
				var err := fposmod(absf(angle(n[0], n[1]) - target * 45.0), 360.0)
				err = minf(err, 360.0 - err)
				if err < best_err:
					best_err = err
					best = trial
		cur = best
	var e := net_of(weights, cur)
	return sector_of(e[0], e[1]) == target


func reachable(levels: Array = DB.d.belief.act3_levels, stop_at := 99) -> int:
	var here := sector()
	var tries: Array = [here]
	for off in range(1, 5):
		tries.append((here + off) % 8)
		if off != 4:
			tries.append(posmod(here - off, 8))
	var found := 0
	for k in tries:
		if _reaches(levels, k):
			found += 1
			if found >= stop_at:
				return found
	return found


## after a death or a joining: nudge the army until enough endings are open again -> [belief, total nudge]
func restore_floor() -> Array:
	var b: Dictionary = DB.d.belief
	var total := 0.0
	var cur = self
	for i in 40:
		if cur.reachable(b.act3_levels, b.min_endings) >= b.min_endings:
			break
		var best = null
		var best_key: Array = []
		for way in DIRECTIONS:
			var trial = cur.copy()
			trial.q = pushed_q(cur.q, cur.yields, way, b.step)
			var n: PackedFloat64Array = trial.net()
			var key := [trial.reachable(), -sqrt(n[0] * n[0] + n[1] * n[1])]
			if best == null or key > best_key:
				best = trial
				best_key = key
		cur = best
		total += b.step
	return [cur, total]


## The numbers are kept as their exact bytes: Godot's JSON reader can be one last digit off,
## and a campaign that is saved and loaded must go on exactly as if it never stopped.
func to_dict() -> Dictionary:
	return {"ids": ids, "weights": _bytes(weights), "q": _bytes(q), "yields": _bytes(yields)}


func read_dict(d: Dictionary) -> void:
	ids = d.ids
	weights = _floats(d.weights)
	q = _floats(d.q)
	yields = _floats(d.yields)


static func _bytes(a: PackedFloat64Array) -> String:
	return Marshalls.raw_to_base64(a.to_byte_array())


static func _floats(s: String) -> PackedFloat64Array:
	return Marshalls.base64_to_raw(s).to_float64_array()
