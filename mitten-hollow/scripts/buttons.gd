class_name Buttons
extends Control
## The page where every button can have another job. Pick a row, press the new button, done; if it had a job already, the two can swap.

var kind := "k"; var back := Callable(); var note: Label; var _wait: Array = []; var _btn: Button; var _again := ""; var _at := 0; var _rest := {}; var _sure := false

static func open(back_: Callable, kind_ := "", held: Array = [], said := "") -> void:
	var ui := G.ui; var v := ui._open("buttons", Control.PRESET_CENTER, Vector2.ZERO, 1040); v.add_theme_constant_override("separation", 8); var me := Buttons.new(); me.kind = kind_ if kind_ != "" else ("p" if G.main.using_pad else "k"); me.back = back_; me.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var top := HBoxContainer.new(); top.add_theme_constant_override("separation", 10); v.add_child(top); var t := ui.label("Your buttons", 30, UI.INK, 700); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(t); var tabs := HBoxContainer.new(); tabs.add_theme_constant_override("separation", 8); top.add_child(tabs)
	for q: Array in [["k", "Keyboard & mouse"], ["p", "Controller"]]: var b := ui.button(q[1], open.bind(back_, q[0], ["tab", q[0]]), q[0] == me.kind, 16); b.set_meta("tab", q[0]); tabs.add_child(b)
	Edge.mark(tabs, 0 if me.kind == "k" else 1)
	me.note = ui.label(said if said != "" else "Pick what you want to change, then press the button you would like for it.", 17, UI.PINE.darkened(0.2) if said != "" else UI.INK, 500); v.add_child(me.note)
	var cols := HBoxContainer.new(); cols.add_theme_constant_override("separation", 36); v.add_child(cols); var side: Array[VBoxContainer] = []; var to: Button
	for i in 2: var c := VBoxContainer.new(); c.size_flags_horizontal = Control.SIZE_EXPAND_FILL; c.add_theme_constant_override("separation", 5); cols.add_child(c); side.append(c)
	var all := Keys.names(); var n := ceili(all.size() / 2.0)
	for i in all.size():
		var a: String = all[i]; var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 8); side[i / n].add_child(h); var l := ui.label(Keys.called(a), 17, UI.INK, 500); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(l)
		for k in 2:
			var s: String = Keys.map[a][me.kind][k]; var b := ui.button(Keys.name_of(s) if s != "" else "...", me._pick.bind(a, k), false, 14); b.custom_minimum_size.x = 132; b.set_meta("slot", [a, k]); b.clip_text = false
			for w: String in ["normal", "hover", "pressed", "disabled"]: b.add_theme_stylebox_override(w, UI.sb({"normal": UI.PAPER, "hover": Color("ffe9c9"), "pressed": Color("f0dfc4"), "disabled": Color(UI.PAPER, 0.4)}[w], 10, 4, 2))
			if a == "menu" and k == 0: b.disabled = true; b.focus_mode = Control.FOCUS_NONE; b.add_theme_color_override("font_disabled_color", UI.INK)      # always there
			h.add_child(b); if held == [a, k]: to = b
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 12); v.add_child(row); var z := ui.button("Back", back_, true, 20); z.size_flags_horizontal = Control.SIZE_EXPAND_FILL; row.add_child(z)
	var r := ui.button("As it was at first", Callable(), false, 20); r.size_flags_horizontal = Control.SIZE_EXPAND_FILL; row.add_child(r); r.pressed.connect(func() -> void:
		if not me._sure: me._sure = true; r.text = "All of them? Press again"; return
		Keys.reset(me.kind); open(back_, me.kind, ["reset", 0], "Everything is where it was at first."))
	if held.size() > 0 and held[0] is String and held[0] == "tab": for b: Button in tabs.get_children(): if b.get_meta("tab") == held[1]: to = b
	if held.size() > 0 and held[0] is String and held[0] == "reset": to = r
	v.add_child(me); ui._back = back_; if to: to.grab_focus.call_deferred()
	else: ui._focus(z)

func _find(a: String, k: int) -> Button:
	for b: Button in G.ui.menu.find_children("*", "Button", true, false): if b.has_meta("slot") and b.get_meta("slot") == [a, k] and not b.is_queued_for_deletion(): return b
	return null
func _pick(a: String, k: int) -> void:
	_let(); _wait = [a, k]; _again = ""; _at = Engine.get_process_frames(); _btn = _find(a, k); _btn.text = "Press it..."; _rest = {}
	for d in Input.get_connected_joypads(): for x in 6: if absf(Input.get_joy_axis(d, x)) > 0.3: _rest["%d/%d" % [d, x]] = true      # a stick that is still pushed over from choosing the row does not count
	_say("Now press %s for \"%s\". %s leaves it as it is.%s" % ["the key or mouse button" if kind == "k" else "the controller button", Keys.called(a), "Esc" if kind == "k" else "%s (or Esc)" % Keys.name_of("b6"), " Press the same one to take it off." if k == 1 and Keys.map[a][kind][1] != "" else ""])
func _say(t: String, bad := false) -> void: note.text = t; note.add_theme_color_override("font_color", UI.ROSE.darkened(0.25) if bad else UI.INK)
func waiting() -> bool: return not _wait.is_empty()
## Never mind: everything stays as it was.
func _let() -> void:
	if _wait.is_empty(): return
	if is_instance_valid(_btn): var s: String = Keys.map[_wait[0]][kind][_wait[1]]; _btn.text = Keys.name_of(s) if s != "" else "..."
	_wait = []

func _input(e: InputEvent) -> void:
	if _wait.is_empty() or is_queued_for_deletion(): return
	if e is InputEventMouseMotion: return
	if e is InputEventJoypadMotion: # sticks and triggers: a real push, and only once it has been at rest
		var id := "%d/%d" % [e.device, e.axis]; if absf(e.axis_value) < 0.3: _rest.erase(id)
		if absf(e.axis_value) < 0.6 or _rest.has(id): get_viewport().set_input_as_handled(); return
		_rest[id] = true
	elif not e.is_pressed() or e.is_echo(): get_viewport().set_input_as_handled(); return
	get_viewport().set_input_as_handled(); if Engine.get_process_frames() - _at < 2: return      # still the press that chose the row
	var s := Keys.token(e); var pad := s != "" and s[0] in "ba"
	if s in ["k%d" % KEY_ESCAPE, "b6"] or pad != (kind == "p"): _let(); _say("Left as it was."); return
	_take(s)
func _take(s: String) -> void:
	var a: String = _wait[0]; var k: int = _wait[1]; var n := Keys.name_of(s); var u := Keys.user_of(s, kind)
	if u == [a, k]:
		if k == 1: Keys.take_off(a, kind); _done("%s is free again." % n)
		else: _let(); _say("%s it stays." % n)
		return
	if not Keys.fits(s, kind): _say("That one does not work here. Try another.", true); return
	var why := Keys.hitch(a, k, s, kind); if why != "": _again = ""; _say(why, true); return
	if not u.is_empty() and u[0] != a and _again != s: _again = s; _say("%s is \"%s\". Press it once more and the two swap, or press another one." % [n, Keys.called(u[0])], true); return
	var old: String = Keys.map[a][kind][k]; Keys.put(a, k, s, kind)
	_done("%s: %s." % [Keys.called(a), n] if u.is_empty() or u[0] == a else ("%s: %s. %s: %s." % [Keys.called(a), n, Keys.called(u[0]), Keys.name_of(old)] if old != "" else "%s: %s. \"%s\" still has %s." % [Keys.called(a), n, Keys.called(u[0]), Keys.name_of(Keys.map[u[0]][kind][0])]))
func _done(t: String) -> void: var w := _wait; _wait = []; G.sfx.ui("done", -8.0); open(back, kind, w, t)
