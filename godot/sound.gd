extends Node
## Sound effects: plays sounds/<name>.wav (made by python/ui_sfx.py).

var library := {}
var voices: Array = []
var next := 0
var volume := 0.7


func _ready() -> void:
	for i in 6:
		var v := AudioStreamPlayer.new()
		add_child(v)
		voices.append(v)


func play(sound: String) -> void:
	if volume <= 0.0:
		return
	if not library.has(sound):
		var bytes := FileAccess.get_file_as_bytes("res://sounds/%s.wav" % sound)
		var s := AudioStreamWAV.new()
		s.format = AudioStreamWAV.FORMAT_16_BITS
		s.mix_rate = 44100
		s.data = bytes.slice(44)              # after the header: 16-bit samples, one channel
		library[sound] = s
	var v: AudioStreamPlayer = voices[next]
	next = (next + 1) % voices.size()
	v.stream = library[sound]
	v.volume_db = linear_to_db(volume)
	v.play()
