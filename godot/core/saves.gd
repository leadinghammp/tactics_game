extends RefCounted
## Saved campaigns, one folder per run in the player's own app data, in the three agreed modes:
##              chapter saves              during a battle    after a defeat
##   normal     every finished chapter     save any time      load any save
##   hardcore   the start of this chapter  suspend only       start the chapter again
##   iron       the start of this chapter  suspend only       the run ends, with a summary
## In Hardcore and Iron the battle in progress is kept in suspend.json after every action and at every end of
## turn, with the dice, so closing the game is the same as suspending and reloading cannot change a roll or a turn.
## A defeat removes it.

const DB = preload("res://core/db.gd")
const State = preload("res://core/state.gd")
static var root := "user://campaign"

var name := ""


static func read(path: String):
	if not FileAccess.file_exists(path) and FileAccess.file_exists(path + ".tmp"):
		path += ".tmp"                     # the game stopped between removing the old file and moving the new one in
	return DB.whole(JSON.parse_string(FileAccess.get_file_as_string(path))) if FileAccess.file_exists(path) else null


## written beside the old file and swapped in, so a crash cannot leave half a save
static func write(path: String, data) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var f := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if f == null:
		push_error("cannot save %s: %s" % [path, error_string(FileAccess.get_open_error())])
		return
	f.store_string(JSON.stringify(data, "", false, true))
	f.close()
	DirAccess.rename_absolute(path + ".tmp", path)


static func all() -> Array:
	var out: Array = []
	if not DirAccess.dir_exists_absolute(root):
		return out
	for d in DirAccess.get_directories_at(root):
		if FileAccess.file_exists("%s/%s/run.json" % [root, d]):
			var r = load("res://core/saves.gd").new()
			r.name = d
			out.append(r)
	return DB.sorted(out, func(r): return r.meta().get("played", 0), true)


func begin(st) -> void:
	var stamp := Time.get_datetime_string_from_system().replace("-", "").replace(":", "").replace("T", "_")
	name = "run_" + stamp
	var n := 1
	while DirAccess.dir_exists_absolute(file("")):
		n += 1
		name = "run_%s_%d" % [stamp, n]
	write(file("run.json"), {"mode": st.mode, "closed": false, "played": 0})
	chapter_start(st)


func file(which: String) -> String:
	return "%s/%s/%s" % [root, name, which]


func meta() -> Dictionary:
	return read(file("run.json"))


func closed() -> bool:
	return meta().closed


func _touch(change := {}) -> void:
	var m := meta()
	m.played = Time.get_unix_time_from_system()
	m.merge(change, true)
	write(file("run.json"), m)


func _forget(which: String) -> void:
	if FileAccess.file_exists(file(which)):
		DirAccess.remove_absolute(file(which))


func describe() -> String:
	var st = read(file("start.json"))
	return "%s, chapter %d%s" % [str(meta().mode).capitalize(), st.chapter,
		", battle suspended" if FileAccess.file_exists(file("suspend.json")) else ""]


# ── writing ──────────────────────────────────────────────────────────────
func chapter_start(st) -> void:
	write(file("start.json"), st.to_dict())
	_forget("after.json")
	_touch()


## A won chapter, and each choice made after it. In Normal every chapter keeps its own save; in Hardcore and Iron
## there is one, so that quitting on the results screen cannot bring back the start of a battle already fought.
func aftermath(st) -> void:
	write(file("ch%02d.json" % st.chapter if st.mode == "normal" else "after.json"), st.to_dict())
	_touch()


func chapter_done(st) -> void:
	aftermath(st)
	_forget("suspend.json")
	_forget("battle.json")


## Normal keeps a battle save until the next one; the other modes suspend, which ends the session, and also keep
## the battle this way by themselves. phase "ai": the player had ended the turn, so it resumes with the others' moves.
func save_battle(st, b, phase := "player") -> void:
	write(file("battle.json" if st.mode == "normal" else "suspend.json"),
		{"state": st.to_dict(), "battle": b.to_dict(), "dice": b.dice.s, "phase": phase})
	_touch()


## a lost battle in Hardcore: the chapter starts again, so the kept battle goes
func lost() -> void:
	_forget("suspend.json")


# ── reading ──────────────────────────────────────────────────────────────
## [[file, what the player reads], ...]
func choices() -> Array:
	if FileAccess.file_exists(file("suspend.json")):
		return [["suspend.json", "The suspended battle"]]
	if FileAccess.file_exists(file("after.json")):
		return [["after.json", "After chapter %d" % read(file("after.json")).chapter]]
	var out: Array = []
	if FileAccess.file_exists(file("battle.json")):
		out.append(["battle.json", "The last battle save"])
	out.append(["start.json", "The start of chapter %d" % read(file("start.json")).chapter])
	if meta().mode == "normal":
		var done := Array(DirAccess.get_files_at(file(""))).filter(func(f): return f.begins_with("ch") and f.ends_with(".json"))
		done.sort()
		done.reverse()
		for f in done:
			out.append([f, "After chapter %d" % int(f.substr(2, 2))])
	return out


## -> {state, battle (a dictionary, or null), dice (null in Normal and in older saves), phase}
func open(which: String) -> Dictionary:
	var d: Dictionary = read(file(which))
	var st = State.new()
	st.read_dict(d.state if d.has("battle") else d)
	_touch()
	return {"state": st, "battle": d.get("battle"), "dice": d.get("dice") if st.mode != "normal" else null,
		"phase": d.get("phase", "player")}


# ── the end ──────────────────────────────────────────────────────────────
## Iron: write the summary, with the route revealed, and close the run.
func close(st, why: String) -> Dictionary:
	var net: PackedFloat64Array = st.belief.net()
	var out := {"ended_in": st.chapter, "reason": why, "heading": DB.d.sectors[st.sector()], "net": [net[0], net[1]],
		"route": st.history.filter(func(e): return e[0] == "chapter"),
		"fallen": st.members.keys().filter(func(k): return st.members[k].status == "dead").map(func(k): return DB.person(k)),
		"army": st.army().map(func(k): return DB.person(k))}
	_forget("suspend.json")
	write(file("summary.json"), out)
	_touch({"closed": true})
	return out


func finished() -> void:
	_touch({"closed": true})
