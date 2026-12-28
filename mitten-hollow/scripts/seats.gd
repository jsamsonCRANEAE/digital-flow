class_name Seats
extends VBoxContainer
## The sofa, on the title screen: four places, and what the game sees. Whoever presses a button on a controller of their own sits down right there,
## so that nobody has to look for a menu first, and everybody knows at once whether their controller works.

var _row := HBoxContainer.new(); var _line: Label; var _was := ""; var _t := 0.0
func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE; add_theme_constant_override("separation", 6); _line = G.ui.label("", 17, Color.WHITE, 600); _line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _line.add_theme_color_override("font_outline_color", Color(UI.INK, 0.8)); _line.add_theme_constant_override("outline_size", 8); add_child(_line)
	_row.add_theme_constant_override("separation", 10); _row.alignment = BoxContainer.ALIGNMENT_CENTER; add_child(_row); _look()
func _process(dt: float) -> void:
	_t -= dt; if _t < 0.0: _t = 0.2; _look()
## Before anybody has pressed anything, the first place belongs to whoever does it first.
static func line() -> String:
	var n := Seek.all().size(); var more := "Press any button on each controller." if n > 1 and not G.party.together() else Seek.line()
	if n == 0: more = "The game does not see a controller. A phone works as one, too: Play together."
	elif n > 1 and not G.party.together(): more = "The game sees %s controllers. %s" % [Seek.num(n).to_lower(), more]
	return more + ("\nThe game looks for controllers in the other way. Yours does nothing? Press F8." if OS.get_environment(Seek.WAY) == "1" else "")
func _look() -> void:
	var P: Array = G.players if G.party.together() else []; var s := line(); var sig := s + str(P.map(func(p: Player) -> Array: return [p.dev, p.outfit])) + str(G.main.using_pad)
	if sig == _was: return
	_was = sig; _line.text = s; for c in _row.get_children(): c.queue_free()
	for i in Party.MOST: _row.add_child(_place(P[i] if i < P.size() else null, i == P.size() or P.is_empty() and i == 1, i == 0 and P.is_empty()))
func _place(p: Player, next: bool, you: bool) -> Control:
	var ui := G.ui; var c := ui.panel(UI.PAPER if p or you else Color(UI.PAPER, 0.78 if next else 0.40), 12, 8); c.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.custom_minimum_size = Vector2(158, 84); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 6); c.add_child(h)
	if p == null and not you:
		var l := ui.label("Press any\nbutton to join" if next else "", 16, UI.ROSE, 600); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; h.add_child(l); return c
	var o: Array = p.outfit if p else Party.host(); var pic := Control.new(); pic.custom_minimum_size = Vector2(46, 62); pic.draw.connect(func() -> void: UI.portrait(pic, o, Vector2(1, 1), 3.0)); h.add_child(pic)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", -2); v.alignment = BoxContainer.ALIGNMENT_CENTER; h.add_child(v); var paint: Color = (G.COATS[o[0]] as Color); v.add_child(ui.label(G.NAMES[o[0]] if p else "You", 19, paint.darkened(0.3 if paint.get_luminance() > 0.4 else 0.0), 700))
	var dev := p.dev if p else (G.pad.id if G.main.using_pad else Player.KEYS); v.add_child(ui.label("Keyboard" if dev == Player.KEYS else ("Switched off" if dev == Player.LOST else ("Phone" if Phones.has(dev) else "Controller")), 14, UI.MUTE.darkened(0.2), 500))
	if p and p.seat > 0 and dev >= 0: v.add_child(ui.label("%s: leave" % Pad.NAMES[p.brand]["a" if p.brand == Pad.NINTENDO else "b"], 14, UI.PINE, 500))
	return c
