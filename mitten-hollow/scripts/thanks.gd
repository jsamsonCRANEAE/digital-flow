class_name Thanks
extends RichTextLabel
## Whose work the game stands on: the page behind Settings > Made with. The same words become LICENSES.txt in the download (tools/notices.gd),
## read from the engine itself, so both always fit the Godot version the game was built with.

const RULE := "\n\n----------------------------------------------------------------\n\n"
const FONTS := [["Jersey 15", "res://fonts/OFL-Jersey.txt"], ["Pixelify Sans", "res://fonts/OFL-PixelifySans.txt"]]

static func parts() -> Array: # [name on the button, what it says]
	return [["Thank you", hello()], ["Godot Engine", Engine.get_license_text().strip_edges()], ["The fonts", letters()], ["Inside Godot", others()]]
static func hello() -> String:
	var ver: String = ProjectSettings.get_setting("application/config/version", ""); var mine: String = ProjectSettings.get_setting("application/config/copyright", "")
	return ("Mitten Hollow %s\n%s\nThis game is made with Godot, a free and open game engine (godotengine.org). Its shapes, pictures and sounds all come from the game's own code. The letters you are reading are two open fonts, Jersey 15 and Pixelify Sans. The sleigh tune is \"One Horse Open Sleigh\" by James Lord Pierpont, from 1857.\n\n" % [ver, mine + "\n" if mine != "" else ""]
		+ "Inside Godot is the work of many more people. All of them gave it away so that others can make things. Their names and their terms are on these pages.\n\n"
		+ "Portions of this software are copyright © The FreeType Project (freetype.org). All rights reserved.\nThis software is based in part on the work of the Independent JPEG Group.")
static func letters() -> String:
	var o: Array[String] = []
	for f: Array in FONTS: o.append("%s\n\n%s" % [f[0], FileAccess.get_file_as_string(f[1]).strip_edges()])
	return RULE.join(o)
static func others() -> String:
	var o := "What Godot is built from, who made it, and the name of its licence. The licences follow in full.\n"
	for c: Dictionary in Engine.get_copyright_info():
		o += "\n%s\n" % c.name
		for p: Dictionary in c.parts:
			for who: String in p.copyright: o += "    © %s\n" % who
			o += "    Licence: %s\n" % p.license
	var l := Engine.get_license_info()
	for n: String in l: o += "%s%s\n\n%s" % [RULE, n, (l[n] as String).strip_edges()]
	return o
## All of it in one piece, for the file next to the game.
static func whole() -> String:
	var o: Array[String] = []; for p: Array in parts(): o.append(p[1] if p[0] == "Thank you" else "%s\n\n%s" % [(p[0] as String).to_upper(), p[1]])
	return RULE.join(o) + "\n"

static func page(back: Callable) -> void:
	var ui := G.ui; var v := ui._open("thanks", Control.PRESET_CENTER, Vector2.ZERO, 980); v.add_child(ui.label("Made with", 30, UI.INK, 700))
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 22); v.add_child(h); var side := VBoxContainer.new(); side.add_theme_constant_override("separation", 10); side.custom_minimum_size.x = 220; h.add_child(side)
	var t := Thanks.new(); t.name = "Words"; t.custom_minimum_size = Vector2(0, 400); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; t.focus_mode = Control.FOCUS_ALL; t.selection_enabled = true
	t.add_theme_font_override("normal_font", ui.font(500)); t.add_theme_font_size_override("normal_font_size", 20); t.add_theme_color_override("default_color", UI.INK)
	t.add_theme_stylebox_override("normal", UI.sb(UI.PAPER, 12, 14, 0)); t.add_theme_stylebox_override("focus", UI.sb(Color(0, 0, 0, 0), 12, 14, 0, Color("f0b040"), UI.U)); h.add_child(t)
	var first: Button
	for p: Array in parts():
		var b := ui.button(p[0], func() -> void: t.text = p[1]; t.at = 0.0; t.scroll_to_line(0), false, 18); side.add_child(b); if first == null: first = b; t.text = p[1]
	v.add_child(ui.button("Back", back, true)); ui._back = back; ui._focus(first)

var at := 0.0
## With a controller or the arrow keys: hold down or up to read on, left goes back to the list.
func _process(dt: float) -> void:
	if not has_focus(): at = get_v_scroll_bar().value; return
	var d := Input.get_axis("ui_up", "ui_down"); if absf(d) < 0.2: at = get_v_scroll_bar().value; return
	var bar := get_v_scroll_bar(); at = clampf(at + d * 700.0 * minf(dt, 0.1), 0.0, maxf(0.0, bar.max_value - bar.page)); bar.value = at
func _gui_input(e: InputEvent) -> void:
	if e.is_action("ui_up") or e.is_action("ui_down"): accept_event()
