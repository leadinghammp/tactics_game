extends SceneTree
## Fill package/game with exactly the files the game needs, list them in package/PACKAGE_LIST.md,
## and build dist/FireAndWind.exe from that folder.
##   godot --headless --path godot -s tools/build_exe.gd [-- --list-only] [--engine=PATH] [--no-pack]
## The exe is a Godot release player with the game on its end. With engine/bin/ built (engine/README.md) that is the
## game's own 2D player, compressed into a small launcher; without it, Godot's stock export template, uncompressed.

const CORE := {
	"project.godot": "Godot settings: window size, 30 frames a second, start scene, save folder",
	"main.tscn": "start scene",
	"main.gd": "the battle screen: input, drawing, fog, the computer's turns, the campaign's order of screens",
	"screens.gd": "title, saves, brief, camp, shop, results, crossroads, belief square, endings",
	"fight_view.gd": "the side-view battle scene",
	"sound.gd": "sound effects",
	"rich_label.gd": "the battle panel's coloured text",
	"core/battle.gd": "a battle's rules: placing, moving, fighting, healing, talking, winning, the computer players",
	"core/state.gd": "the campaign: army, houses, factions, supports, beliefs, route, camp",
	"core/belief.gd": "the belief square and how beliefs move",
	"core/saves.gd": "saving and loading, Normal, Iron and Hardcore",
	"core/unit.gd": "one soldier",
	"core/db.gd": "reads the data and the art",
	"core/dice.gd": "the random numbers",
	".godot/global_script_class_cache.cfg": "Godot looks for this list of named scripts at start (the game has none)",
	"data/campaign.json": "every rule, class, weapon, person, house, faction, chapter, map layout and story text",
}
const SHIPPED_FOLDERS := {
	"sprites": "map sprites: %s",
	"battle": "side-view fighter: %s",
	"portraits": "portrait: %s",
	"sounds": "sound: %s",
}
const NOTES := "res://tools/package_notes.md"

var project := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()


## path -> what it is for. Maps come from the chapters, so a map no chapter uses is never packaged;
## the art folders hold only what python/export_godot.py made for the game.
func needed() -> Dictionary:
	var out := CORE.duplicate()
	for f in all_files("res://core"):
		if f.ends_with(".gd") and not out.has("core/" + f):
			out["core/" + f] = "game code"
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/campaign.json"))
	for c in data.chapters:
		for r in c.variants:
			var lay: String = c.variants[r].layout
			var line := "chapter %d, %s" % [int(c.number), data.layouts[lay].get("name", lay)]
			var f := "maps/%s.webp" % lay
			out[f] = (out[f] + "; " + line) if out.has(f) else "map for " + line
	for dir in SHIPPED_FOLDERS:
		for f in all_files("res://" + dir):
			if f.get_extension() in ["png", "webp", "json", "wav"]:
				out[dir + "/" + f] = SHIPPED_FOLDERS[dir] % f.get_basename().replace("_", " ")
	return out


func all_files(dir: String, base := "") -> Array:
	var out: Array = []
	for f in DirAccess.get_files_at(dir):
		out.append(base + f)
	for d in DirAccess.get_directories_at(dir):
		out.append_array(all_files(dir.path_join(d), base + d + "/"))
	return out


func size_text(bytes: int) -> String:
	return "%.2f MB" % (bytes / 1048576.0) if bytes > 104857 else "%.1f KB" % (bytes / 1024.0)


func write_list(want: Dictionary, sizes: Dictionary) -> void:
	var groups := {"Program and data": [], "Maps": [], "Map sprites": [], "Side view and portraits": [], "Sounds": []}
	var sums := {}
	for g in groups:
		sums[g] = 0
	var total := 0
	for f in want:
		var g: String = {"maps": "Maps", "sprites": "Map sprites", "battle": "Side view and portraits", "portraits": "Side view and portraits", "sounds": "Sounds"}.get(f.get_slice("/", 0), "Program and data")
		groups[g].append(f)
		sums[g] += sizes[f]
		total += sizes[f]
	var md := FileAccess.get_file_as_string(NOTES).replace("\r\n", "\n")
	md = md.replace("{COUNT}", str(want.size())).replace("{TOTAL}", size_text(total))
	for g in groups:
		var list: Array = groups[g]
		if g != "Program and data":
			list.sort()
		md += "\n### %s: %d files, %s\n\n| File | Size | What it is |\n|---|---|---|\n" % [g, list.size(), size_text(sums[g])]
		for f in list:
			md += "| `%s` | %s | %s |\n" % [f, size_text(sizes[f]), want[f]]
	var out := FileAccess.open(project.path_join("package/PACKAGE_LIST.md"), FileAccess.WRITE)
	out.store_string(md)
	out.close()


func _init() -> void:
	var want := needed()
	var stage := project.path_join("package/game")
	var missing := want.keys().filter(func(f): return not FileAccess.file_exists("res://" + f))
	if not missing.is_empty():
		printerr("FAIL: the game needs files that are not there: ", missing)
		quit(1)
		return

	# package/game is generated: refresh it, and drop files that are no longer on the list
	var sizes := {}
	for f in want:
		DirAccess.make_dir_recursive_absolute(stage.path_join(f).get_base_dir())
		var bytes := FileAccess.get_file_as_bytes("res://" + f)
		sizes[f] = bytes.size()
		var copy := FileAccess.open(stage.path_join(f), FileAccess.WRITE)
		copy.store_buffer(bytes)
		copy.close()
	for f in all_files(stage):
		if not want.has(f):
			DirAccess.remove_absolute(stage.path_join(f))
			print("removed from package/game: ", f)
	write_list(want, sizes)
	print("package/game: %d files" % want.size())
	if "--list-only" in OS.get_cmdline_user_args():
		quit()
		return

	var dist := project.path_join("dist")
	DirAccess.make_dir_recursive_absolute(dist)
	var pck := dist.path_join("game.pck")
	var pck_writer := PCKPacker.new()
	pck_writer.pck_start(pck)
	for f in want:
		pck_writer.add_file("res://" + f, stage.path_join(f))
	pck_writer.flush()

	# Godot's release player: no editor inside, smaller and faster to start than the editor program
	# The game's own player (engine/README.md: 2D only, about 19 MB) if it has been built, else Godot's stock one.
	var v := Engine.get_version_info()
	var engine := project.path_join("engine/bin/fireandwind_player.exe")
	if not FileAccess.file_exists(engine):
		engine = OS.get_environment("APPDATA").path_join("Godot/export_templates/%d.%d.%d.%s/windows_release_x86_64.exe" % [v.major, v.minor, v.patch, v.status])
	var packer := project.path_join("engine/bin/fw_pack.exe")
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--engine="):
			engine = a.substr(9)
		if a == "--no-pack":
			packer = ""
	print("player: ", engine)
	if not FileAccess.file_exists(engine):
		printerr("FAIL: no export template at %s" % engine)
		quit(1)
		return
	var exe := dist.path_join("FireAndWind.exe")
	var packing := packer != "" and FileAccess.file_exists(packer)
	if packing:
		exe = dist.path_join("FireAndWind_unpacked.exe")
	var out := FileAccess.open(exe, FileAccess.WRITE)
	if out == null:
		printerr("FAIL: cannot write %s (is the game running?)" % exe)
		quit(1)
		return
	out.store_buffer(FileAccess.get_file_as_bytes(engine))
	while out.get_position() % 8:
		out.store_8(0)
	var data := FileAccess.get_file_as_bytes(pck)
	out.store_buffer(data)
	out.store_64(data.size())          # Godot finds a pack on the end of its own file by this footer
	out.store_32(0x43504447)           # "GDPC"
	out.close()
	DirAccess.remove_absolute(pck)
	var notice := FileAccess.open(dist.path_join("GODOT_LICENSE.txt"), FileAccess.WRITE)
	notice.store_string("FireAndWind.exe is built on the Godot Engine.\n\n" + Engine.get_license_text())
	if packing:                        # compress it into the launcher (engine/fw_pack): one file under 15 MB
		var said: Array = []
		var code := OS.execute(packer, ["pack", exe, dist.path_join("FireAndWind.exe")], said, true)
		if code != 0:
			printerr("FAIL: packing: ", said)
			quit(1)
			return
		DirAccess.remove_absolute(exe)
		exe = dist.path_join("FireAndWind.exe")
	var bytes: int = FileAccess.open(exe, FileAccess.READ).get_length()
	print("%s: %d bytes (%.2f MB)%s" % [exe, bytes, bytes / 1e6, ", packed" if packing else ""])
	quit()
