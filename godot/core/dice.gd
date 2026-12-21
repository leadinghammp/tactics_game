extends RefCounted
## The game's random numbers (Park-Miller). The Python recorder has the same generator, so recorded games repeat.

var s := 1


func _init(seed_value := 1) -> void:
	s = posmod(seed_value, 2147483646) + 1


func next() -> int:
	s = s * 48271 % 2147483647
	return s


func unit() -> float:
	return next() / 2147483647.0


func below(n: int) -> int:
	return next() % n


func roll(lo: int, hi: int) -> int:
	return lo + next() % (hi - lo + 1)


func pick(list: Array):
	return list[below(list.size())]
