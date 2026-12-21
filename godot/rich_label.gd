extends Control
## The battle panel's text: word-wrapped, with the few tags the panel uses:
## [color=#rrggbb]..[/color], [b]..[/b] and [font_size=N]..[/font_size].
## Drawn by hand so the game does not need Godot's RichTextLabel (and the engine can be built without it).

var text := "":
	set(v):
		text = v
		queue_redraw()
var color := Color("#e8e1cf")
var line_gap := 3


func _draw() -> void:
	var font := get_theme_default_font()
	var base := get_theme_default_font_size()
	var colors: Array = [color]
	var sizes: Array = [base]
	var bold := 0
	var x := 0.0
	var y := 0.0
	var line_h := 0.0
	var words: Array = []                 # [word, color, size, bold] waiting for the line to be laid
	for piece in _pieces(text):
		if piece.begins_with("[") and piece.ends_with("]") and piece.length() > 2:
			var tag: String = piece.substr(1, piece.length() - 2)
			if tag.begins_with("color="):
				colors.push_back(Color(tag.substr(6)))
				continue
			if tag.begins_with("font_size="):
				sizes.push_back(int(tag.substr(10)))
				continue
			match tag:
				"/color":
					if colors.size() > 1:
						colors.pop_back()
					continue
				"/font_size":
					if sizes.size() > 1:
						sizes.pop_back()
					continue
				"b":
					bold += 1
					continue
				"/b":
					bold = maxi(0, bold - 1)
					continue
		words.append([piece, colors.back(), sizes.back(), bold > 0])
	for w in words:
		var word: String = w[0]
		var fs: int = w[2]
		if word == "\n":
			y += (line_h if line_h > 0 else font.get_height(base)) + line_gap
			x = 0.0
			line_h = 0.0
			continue
		var wide := font.get_string_size(word, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		if x > 0 and x + wide > size.x and word != " ":
			y += line_h + line_gap
			x = 0.0
			line_h = 0.0
		if x == 0 and word == " ":
			continue
		line_h = maxf(line_h, font.get_height(fs))
		var at := Vector2(x, y + font.get_ascent(fs))
		draw_string(font, at, word, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, w[1])
		if w[3]:
			draw_string(font, at + Vector2(1, 0), word, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, w[1])
			wide += 1
		x += wide


## words, single spaces, line breaks and tags, in order
static func _pieces(s: String) -> Array:
	var out: Array = []
	var i := 0
	var word := ""
	while i < s.length():
		var c := s[i]
		if c == "[":
			var end := s.find("]", i)
			if end > i:
				if word != "":
					out.append(word)
					word = ""
				out.append(s.substr(i, end - i + 1))
				i = end + 1
				continue
		if c == " " or c == "\n":
			if word != "":
				out.append(word)
				word = ""
			out.append(c)
		else:
			word += c
		i += 1
	if word != "":
		out.append(word)
	return out
