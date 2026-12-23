class_name UI
extends CanvasLayer
## Paper-soft panels, a small HUD, speech bubbles and menus. Built in code; works with mouse or gamepad.

const INK := Color("3b3350"); const PAPER := Color("fff8ec"); const ROSE := Color("d9534a"); const PINE := Color("3f7f6b"); const SKY := Color("4a78c4"); const MUTE := Color("8a8098")
var root: Control; var frost: ColorRect; var frost_mat: ShaderMaterial; var _frost := 0.0
var fonts := {}; var hud: Control; var prompt: PanelContainer; var prompt_l: Label; var prompt_k: Label; var toast_p: PanelContainer; var toast_l: Label; var _toast := 0.0
var list_p: PanelContainer; var list_box: VBoxContainer; var ammo: Control; var dot: Control; var score_p: Control; var s_l: Label; var s_r: Label; var s_t: Label; var big_l: Label; var ban: PanelContainer; var ban_a: Label; var ban_b: Label; var _ban := 0.0
var _hit := 0.0; var bubbles := {}; var title: Control; var menu: Control; var _menu_name := ""; var _back: Callable; var list_open := true; var _ammo_pop := 0.0; var _last_ammo := 0; var hint: Label

func font(w: int) -> Font:
	if not fonts.has(w):
		var f := FontVariation.new(); f.base_font = load("res://fonts/Fredoka.ttf"); f.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): w}; fonts[w] = f
	return fonts[w]
static func sb(c: Color, r := 18, pad := 14, shadow := 8) -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = c; s.set_corner_radius_all(r); s.set_content_margin_all(pad); s.content_margin_left = pad * 1.35; s.content_margin_right = pad * 1.35
	s.shadow_color = Color(0.1, 0.1, 0.25, 0.22 if shadow > 0 else 0.0); s.shadow_size = shadow; s.shadow_offset = Vector2(0, shadow * 0.4); s.anti_aliasing = true; s.corner_detail = 10; return s
func label(t: String, sz: int, c := INK, w := 500) -> Label:
	var l := Label.new(); l.text = t; l.add_theme_font_override("font", font(w)); l.add_theme_font_size_override("font_size", sz); l.add_theme_color_override("font_color", c); return l
func panel(c := PAPER, r := 18, pad := 14) -> PanelContainer:
	var p := PanelContainer.new(); p.add_theme_stylebox_override("panel", sb(c, r, pad)); p.mouse_filter = Control.MOUSE_FILTER_IGNORE; return p

func button(t: String, cb: Callable, primary := false, sz := 22) -> Button:
	var b := Button.new(); b.text = t; b.add_theme_font_override("font", font(600)); b.add_theme_font_size_override("font_size", sz)
	var base := ROSE if primary else PAPER; var ink := Color.WHITE if primary else INK
	var foc := sb(Color(0, 0, 0, 0), 24, 11, 0); foc.set_border_width_all(3); foc.border_color = Color("f0b040"); foc.draw_center = false; foc.set_expand_margin_all(3)
	for s: Array in [["normal", base], ["hover", base.lightened(0.10) if primary else Color("ffe9c9")], ["pressed", base.darkened(0.08)], ["disabled", Color(base, 0.5)]]: b.add_theme_stylebox_override(s[0], sb(s[1], 22, 11, 5))
	b.add_theme_stylebox_override("focus", foc)
	for s in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]: b.add_theme_color_override(s, ink)
	b.pressed.connect(func() -> void: G.sfx.ui("click"); cb.call()); b.mouse_entered.connect(func() -> void: G.sfx.ui("hover")); return b

func setup() -> void:
	layer = 5
	root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(root)
	frost = ColorRect.new(); frost.set_anchors_preset(Control.PRESET_FULL_RECT); frost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frost_mat = ShaderMaterial.new(); frost_mat.shader = preload("res://shaders/frost.gdshader"); frost_mat.set_shader_parameter("noise_tex", G.noise_tex); frost.material = frost_mat; root.add_child(frost)
	hud = Control.new(); hud.set_anchors_preset(Control.PRESET_FULL_RECT); hud.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(hud)
	dot = Control.new(); dot.set_anchors_preset(Control.PRESET_CENTER); dot.mouse_filter = Control.MOUSE_FILTER_IGNORE; dot.draw.connect(_draw_dot); hud.add_child(dot)
	ammo = Control.new(); ammo.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); ammo.mouse_filter = Control.MOUSE_FILTER_IGNORE; ammo.draw.connect(_draw_ammo); hud.add_child(ammo)
	prompt = panel(PAPER, 20, 9); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); prompt.add_child(h)
	prompt_k = label("E", 18, Color.WHITE, 700); prompt_k.add_theme_stylebox_override("normal", sb(ROSE, 9, 4, 0)); h.add_child(prompt_k); prompt_l = label("", 20, INK, 500); h.add_child(prompt_l)
	_dock(prompt, Control.PRESET_CENTER_BOTTOM, Vector2(0, -74)); prompt.visible = false
	toast_p = panel(Color(INK, 0.86), 20, 10); toast_l = label("", 21, Color.WHITE, 500); toast_p.add_child(toast_l); _dock(toast_p, Control.PRESET_CENTER_BOTTOM, Vector2(0, -136)); toast_p.modulate.a = 0.0
	list_p = panel(Color(PAPER, 0.93), 18, 13); list_box = VBoxContainer.new(); list_box.add_theme_constant_override("separation", 3); list_p.add_child(list_box); list_p.position = Vector2(22, 20); hud.add_child(list_p)
	hint = label("", 15, Color(1, 1, 1, 0.92), 500); hint.add_theme_color_override("font_outline_color", Color(INK, 0.55)); hint.add_theme_constant_override("outline_size", 5); hint.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); hint.grow_vertical = Control.GROW_DIRECTION_BEGIN; hint.position = Vector2(24, -20); hud.add_child(hint); hint.offset_left = 24; hint.offset_bottom = -18; hint.offset_top = -18
	# scoreboard
	score_p = HBoxContainer.new(); score_p.add_theme_constant_override("separation", 8); score_p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	s_l = label("0", 36, Color.WHITE, 700); s_r = label("0", 36, Color.WHITE, 700); s_t = label("2:30", 22, INK, 600)
	for q: Array in [["Mittens", s_l, ROSE], [null, s_t, PAPER], ["Snowcaps", s_r, SKY]]:
		var p := panel(q[2], 16, 7); var v := VBoxContainer.new(); v.add_theme_constant_override("separation", -7); v.alignment = BoxContainer.ALIGNMENT_CENTER; p.add_child(v); p.custom_minimum_size = Vector2(112 if q[0] else 84, 0)
		if q[0]: var l := label(q[0], 15, Color(1, 1, 1, 0.92), 500); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
		q[1].horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(q[1]); score_p.add_child(p)
	_dock(score_p, Control.PRESET_CENTER_TOP, Vector2(0, 18)); score_p.visible = false
	big_l = label("", 92, Color.WHITE, 700); big_l.add_theme_color_override("font_outline_color", INK); big_l.add_theme_constant_override("outline_size", 18); big_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _dock(big_l, Control.PRESET_CENTER, Vector2(0, -110)); big_l.modulate.a = 0
	ban = panel(PAPER, 26, 24); var bv := VBoxContainer.new(); ban.add_child(bv); ban_a = label("", 44, ROSE, 700); ban_b = label("", 21, INK, 500)
	for l: Label in [ban_a, ban_b]: l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; bv.add_child(l)
	_dock(ban, Control.PRESET_CENTER_TOP, Vector2(0, 110)); ban.visible = false
	menu = Control.new(); menu.set_anchors_preset(Control.PRESET_FULL_RECT); menu.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(menu)
	refresh_list()

func _dock(c: Control, preset: int, off: Vector2) -> void:
	hud.add_child(c); c.set_anchors_preset(preset); c.grow_horizontal = Control.GROW_DIRECTION_BOTH; c.grow_vertical = Control.GROW_DIRECTION_BEGIN if preset == Control.PRESET_CENTER_BOTTOM else (Control.GROW_DIRECTION_END if preset == Control.PRESET_CENTER_TOP else Control.GROW_DIRECTION_BOTH)
	c.set_meta("off", off); _redock(c)
func _redock(c: Control) -> void: # containers only grow on their own; collapse to the anchor so they re-centre
	var off: Vector2 = c.get_meta("off"); c.offset_left = off.x; c.offset_right = off.x; c.offset_top = off.y; c.offset_bottom = off.y

# ---------------------------------------------------------------- HUD
func toast(t: String, d := 2.5) -> void: toast_l.text = t; _toast = d; _redock(toast_p)
func splat() -> void: _frost = 1.0; frost_mat.set_shader_parameter("seed", randf())
func hitmark() -> void: _hit = 1.0
func big(t: String) -> void:
	big_l.text = t; big_l.modulate.a = 1.0; big_l.pivot_offset = big_l.get_minimum_size() / 2; big_l.scale = Vector2.ONE * 1.5
	var tw := create_tween(); tw.tween_property(big_l, "scale", Vector2.ONE, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT); tw.tween_property(big_l, "modulate:a", 0.0, 0.35).set_delay(0.3)
func banner(a: String, b: String, d := 6.0) -> void: ban_a.text = a; ban_b.text = b; _ban = d; ban.visible = true; ban.modulate.a = 0.0; _redock(ban)
func fight_hud(on: bool) -> void: score_p.visible = on; s_l.text = "0"; s_r.text = "0"
func pop_score(t: int) -> void:
	var l := s_l if t == 0 else s_r; l.text = str(G.fight.score[t]); l.pivot_offset = l.size / 2; l.scale = Vector2.ONE * 1.6; create_tween().tween_property(l, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
func pad_mode() -> bool: return G.main.using_pad

func refresh_list() -> void:
	for c in list_box.get_children(): list_box.remove_child(c); c.queue_free()
	var done := 0
	for t: Array in Main.TASKS: if G.main.is_done(t[0]): done += 1
	var head := label("A Perfect Snow Day   %d/%d" % [done, Main.TASKS.size()], 19, ROSE, 700); list_box.add_child(head)
	if not list_open: return
	for t: Array in Main.TASKS:
		var ok := G.main.is_done(t[0]); var n: int = t[2]
		var s: String = t[1] + ("" if n <= 1 or ok else "  %d/%d" % [G.main.count(t[0]), n])
		var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 8)
		var ic := Control.new(); ic.custom_minimum_size = Vector2(16, 22); ic.draw.connect(func() -> void:
			if ok: ic.draw_circle(Vector2(8, 12), 8, PINE); ic.draw_polyline([Vector2(4, 12), Vector2(7, 15.5), Vector2(12, 8.5)], Color.WHITE, 2.4, true)
			else: ic.draw_arc(Vector2(8, 12), 6.6, 0, TAU, 24, Color(MUTE, 0.8), 2.0, true))
		row.add_child(ic); row.add_child(label(s, 17, MUTE if ok else INK, 500)); list_box.add_child(row)
	list_p.reset_size.call_deferred()

func _draw_dot() -> void:
	var on := G.player.charge >= 0.0
	dot.draw_circle(Vector2.ZERO, 3.4 if on else 2.4, Color(1, 1, 1, 0.95 if on else 0.6), true, -1, true); dot.draw_arc(Vector2.ZERO, 4.2 if on else 3.2, 0, TAU, 20, Color(INK, 0.35), 1.4, true)
	if on: dot.draw_arc(Vector2.ZERO, 15, -PI / 2, -PI / 2 + TAU * G.player.charge, 40, Color("ffb35c"), 4.0, true)
	if _hit > 0.0:
		for a: float in [PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4]: var d := Vector2(cos(a), sin(a)); dot.draw_line(d * (12 + 10 * (1 - _hit)), d * (20 + 12 * (1 - _hit)), Color(ROSE, _hit), 3.5, true)

func _draw_ammo() -> void:
	var n := G.player.ammo; var m := G.player.max_ammo()
	for i in m:
		var c := Vector2(-44 - (m - 1 - i) * 33, -42); var full := i < n
		var r := 13.0 + (5.0 * _ammo_pop if i == n - 1 else 0.0)
		ammo.draw_circle(c + Vector2(0, 2.5), r, Color(INK, 0.22), true, -1, true)
		if full: ammo.draw_circle(c, r, Color("c9d8f2"), true, -1, true); ammo.draw_circle(c + Vector2(-1.2, -1.6), r - 2.2, Color.WHITE, true, -1, true)
		else: ammo.draw_circle(c, r - 2, Color(1, 1, 1, 0.22), true, -1, true)
		if i == n and G.player.pack_t >= 0.0: ammo.draw_arc(c, r - 1, -PI / 2, -PI / 2 + TAU * clampf(G.player.pack_t / 0.5, 0, 1), 28, Color("ffb35c"), 4.0, true)

func say(k: Kid, t: String, d: float) -> void:
	if bubbles.has(k): bubbles[k].p.queue_free()
	var p := panel(PAPER, 16, 9); var v := VBoxContainer.new(); v.add_theme_constant_override("separation", -3); v.add_child(label(k.kname, 13, (k.look.coat as Color).darkened(0.2), 700)); v.add_child(label(t, 17, INK, 500)); p.add_child(v); hud.add_child(p); hud.move_child(p, 0)
	p.draw.connect(func() -> void: var c := Vector2(p.size.x / 2, p.size.y); p.draw_colored_polygon([c + Vector2(-9, -1), c + Vector2(9, -1), c + Vector2(0, 11)], PAPER))
	bubbles[k] = {"p": p, "t": d, "d": d}

func _process(dt: float) -> void:
	var playing := G.main.state == "play"
	hud.visible = playing and not G.main.photo
	_frost = maxf(0.0, _frost - dt * 0.55); frost_mat.set_shader_parameter("amount", _frost if playing else 0.0); frost_mat.set_shader_parameter("dim", 1.0 if _menu_name not in ["", "title", "wardrobe"] else 0.0)
	_hit = maxf(0.0, _hit - dt * 3.0); _toast -= dt; toast_p.modulate.a = move_toward(toast_p.modulate.a, 1.0 if _toast > 0 else 0.0, dt * 5.0)
	_ban -= dt; ban.modulate.a = move_toward(ban.modulate.a, 1.0 if _ban > 0 else 0.0, dt * 4.0); if _ban < -0.5: ban.visible = false
	if G.player.ammo != _last_ammo: if G.player.ammo > _last_ammo: _ammo_pop = 1.0
	_last_ammo = G.player.ammo; _ammo_pop = maxf(0.0, _ammo_pop - dt * 4.0)
	dot.queue_redraw(); ammo.queue_redraw(); ammo.visible = G.player.mode == "free"; dot.visible = G.player.mode == "free"
	list_p.visible = G.fight.state == "off"; hint.visible = G.cfg.get("hints", true)
	if G.fight.state != "off": var s := ceili(G.fight.time); s_t.text = "%d:%02d" % [s / 60, s % 60]
	for k: Kid in bubbles.keys():
		var b: Dictionary = bubbles[k]; b.t -= dt; var p: PanelContainer = b.p; var w := k.head.global_position + Vector3.UP * 0.62
		var d := G.cam.global_position.distance_to(w)
		if b.t <= 0.0: p.queue_free(); bubbles.erase(k); continue
		p.visible = not G.cam.is_position_behind(w) and d < 18.0
		if p.visible: p.position = (G.cam.unproject_position(w) - Vector2(p.size.x / 2, p.size.y)).clamp(Vector2(12, 12), hud.size - p.size - Vector2(12, 60)); p.modulate.a = clampf(minf((b.d - b.t) * 6.0, b.t * 3.0), 0, 1) * clampf((18.0 - d) / 4.0, 0, 1)

func set_prompt(k: String, t: String) -> void:
	prompt.visible = t != ""
	if t != "" and (prompt_l.text != t or prompt_k.text != k): prompt_l.text = t; prompt_k.text = k; _redock(prompt)

# ---------------------------------------------------------------- menus
func close() -> void:
	for c in menu.get_children(): c.queue_free()
	_menu_name = ""
func _open(n: String, anchor: int, off: Vector2, w := 0) -> VBoxContainer:
	close(); _menu_name = n
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 11); v.alignment = BoxContainer.ALIGNMENT_CENTER; v.custom_minimum_size.x = w; menu.add_child(v)
	if anchor == Control.PRESET_CENTER:
		menu.remove_child(v); var p := panel(Color("fdf1dd"), 30, 28); p.mouse_filter = Control.MOUSE_FILTER_STOP; p.add_child(v); menu.add_child(p); p.set_anchors_preset(anchor); p.grow_horizontal = Control.GROW_DIRECTION_BOTH; p.grow_vertical = Control.GROW_DIRECTION_BOTH; p.offset_left = off.x; p.offset_right = off.x; p.offset_top = off.y; p.offset_bottom = off.y
	else: v.set_anchors_preset(anchor); v.grow_vertical = Control.GROW_DIRECTION_BOTH; v.offset_left = off.x; v.offset_top = off.y; v.offset_bottom = off.y
	return v
func _focus(c: Control) -> void: if pad_mode(): c.grab_focus.call_deferred()

func focus_first() -> void:
	for b in menu.find_children("*", "BaseButton", true, false): if (b as Control).is_visible_in_tree(): (b as Control).grab_focus(); return

func show_title() -> void:
	var v := _open("title", Control.PRESET_CENTER_LEFT, Vector2(78, 0), 300)
	var a := label("Mitten\nHollow", 88, Color.WHITE, 700); a.add_theme_constant_override("line_spacing", -26); a.add_theme_color_override("font_shadow_color", Color(INK, 0.5)); a.add_theme_constant_override("shadow_offset_y", 5); a.add_theme_constant_override("shadow_outline_size", 14); v.add_child(a)
	var s := label("A snow day with nowhere to be.", 22, Color.WHITE, 500); s.add_theme_color_override("font_outline_color", Color(INK, 0.55)); s.add_theme_constant_override("outline_size", 7); v.add_child(s)
	var g := Control.new(); g.custom_minimum_size.y = 8; v.add_child(g)
	var b := button("Go outside", G.main.start_play, true, 26); v.add_child(b)
	v.add_child(button("Snowball fight", func() -> void: show_fight(show_title))); v.add_child(button("Wardrobe", func() -> void: show_wardrobe())); v.add_child(button("Settings", func() -> void: show_settings(show_title))); v.add_child(button("Quit", G.main.quit)); _focus(b)

func show_pause() -> void:
	var v := _open("pause", Control.PRESET_CENTER, Vector2.ZERO, 330); var t := label("Catching your breath", 30, INK, 700); t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(t)
	var b := button("Back to the snow", G.main.resume, true); v.add_child(b)
	if G.fight.state != "off": v.add_child(button("Leave the fight", func() -> void: G.fight.leave(); G.main.resume()))
	v.add_child(button("Controls", func() -> void: show_controls(show_pause))); v.add_child(button("Settings", func() -> void: show_settings(show_pause)))
	v.add_child(button("Title screen", G.main.to_title)); v.add_child(button("Quit", G.main.quit)); _focus(b)

func show_fight(back: Callable) -> void:
	var v := _open("fight", Control.PRESET_CENTER, Vector2.ZERO, 470); var t := label("Snowball fight!", 34, ROSE, 700); t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(t)
	var d := label("You, Juniper and Bram against Wren, Otis and Pip.\nFirst team to %d bonks wins." % Fight.GOAL, 18, INK, 500); d.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(d)
	var first: Button
	for q: Array in [["Gentle", "Slow, wobbly throws. Good with a mug in one hand."], ["Playful", "They duck, they dodge, they giggle."], ["Rascally", "Quick arms and suspiciously good aim."]]:
		var i: int = ["Gentle", "Playful", "Rascally"].find(q[0]); var b := button(q[0], func() -> void: G.cfg.difficulty = i; G.main.save_cfg(); G.main.start_fight(), i == G.cfg.difficulty); v.add_child(b); if i == G.cfg.difficulty: first = b
		var l := label(q[1], 15, MUTE.darkened(0.12), 500); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	v.add_child(button("Not now", back)); _back = back; _focus(first)

func show_controls(back: Callable) -> void:
	var v := _open("controls", Control.PRESET_CENTER, Vector2.ZERO, 660); v.add_theme_constant_override("separation", 5); v.add_child(label("Controls", 30, INK, 700))
	var g := GridContainer.new(); g.columns = 3; g.add_theme_constant_override("h_separation", 34); g.add_theme_constant_override("v_separation", 3); v.add_child(g)
	for r: Array in [["", "Keyboard & mouse", "Gamepad"], ["Walk / run", "W A S D / Shift", "Left stick / LB"], ["Look", "Mouse", "Right stick"], ["Throw (hold to wind up)", "Left click", "RT"], ["Pack snowballs", "Right click or R", "LT"], ["Duck", "Ctrl or C", "B"], ["Hop", "Space", "A"], ["Use, sit, sip, pet, ring", "E", "X"], ["Roll a snowball / set it down", "F", "Y"], ["Build a snow wall (3 balls)", "Q", "RB"], ["Snow angel", "X", "D-pad down"], ["Show or hide the list", "Tab", "D-pad up"], ["Hide everything for a photo", "H", "D-pad right"]]:
		for i in 3: g.add_child(label(r[i], 18, INK if i == 0 else (MUTE.darkened(0.15) if r[0] != "" else ROSE), 600 if r[0] == "" else 500))
	var b := button("Back", back, true); v.add_child(b); _back = back; _focus(b)

func _row(v: Control, t: String, c: Control) -> void:
	var h := HBoxContainer.new(); var l := label(t, 20, INK, 500); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(l); c.custom_minimum_size.x = 230; h.add_child(c); v.add_child(h)
func _slider(key: String, lo: float, hi: float) -> HSlider:
	var s := HSlider.new(); s.min_value = lo; s.max_value = hi; s.step = 0.05; s.value = G.cfg[key]; s.custom_minimum_size.y = 34
	var a := sb(Color("e6d5bb"), 6, 4, 0); var f := sb(ROSE, 6, 4, 0); s.add_theme_stylebox_override("slider", a); s.add_theme_stylebox_override("grabber_area", f); s.add_theme_stylebox_override("grabber_area_highlight", f)
	var im := Image.create(26, 26, false, Image.FORMAT_RGBA8)
	for y in 26: for x in 26: var d := Vector2(x - 12.5, y - 12.5).length(); im.set_pixel(x, y, Color(Color.WHITE if d < 9.0 else ROSE, clampf(12.5 - d, 0, 1)))
	var tx := ImageTexture.create_from_image(im); for n in ["grabber", "grabber_highlight", "grabber_disabled"]: s.add_theme_icon_override(n, tx)
	s.value_changed.connect(func(x: float) -> void: G.cfg[key] = x; G.sfx.apply(); G.main.save_cfg()); return s
func _cycle(key: String, names: Array, after := Callable()) -> Button:
	var b: Button; var cur := func() -> int: return int(G.cfg[key])
	b = button(names[cur.call()], func() -> void: G.cfg[key] = (cur.call() + 1) % names.size() if not G.cfg[key] is bool else not G.cfg[key]; b.text = names[cur.call()]; G.main.save_cfg(); if after.is_valid(): after.call(), false, 18); return b
func show_settings(back: Callable) -> void:
	var v := _open("settings", Control.PRESET_CENTER, Vector2.ZERO, 520); v.add_child(label("Settings", 30, INK, 700)); var ms := _slider("music", 0, 1)
	_row(v, "Music", ms); _row(v, "Sounds", _slider("sound", 0, 1)); _row(v, "Look speed", _slider("sens", 0.2, 2.5)); _row(v, "Flip up/down look", _cycle("invert", ["Off", "On"]))
	_row(v, "Aim help", _cycle("aim_help", ["Off", "On"])); _row(v, "Time of day", _cycle("time", ["Drifts by", "Golden hour", "Dusk", "Starry night"]))
	_row(v, "Screen", _cycle("fullscreen", ["Window", "Full screen"], G.main.apply_cfg)); _row(v, "Picture quality", _cycle("quality", ["Light", "Cozy", "Lavish"], G.main.apply_cfg))
	var b := button("Back", back, true); v.add_child(b); _back = back; _focus(ms)

func show_wardrobe() -> void:
	var v := _open("wardrobe", Control.PRESET_CENTER_LEFT, Vector2(70, 0), 380); G.main.wardrobe(true)
	var p := panel(Color("fdf1dd"), 28, 24); p.mouse_filter = Control.MOUSE_FILTER_STOP; v.add_child(p); var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 10); p.add_child(c); c.add_child(label("Bundle up", 32, INK, 700))
	for q: Array in [["Coat", "coat", G.COATS], ["Scarf", "scarf", G.SCARVES]]:
		c.add_child(label(q[0], 18, MUTE.darkened(0.15), 600)); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 7); c.add_child(h)
		for i in q[2].size():
			var b := Button.new(); b.custom_minimum_size = Vector2(38, 38); var col: Color = q[2][i]; var key: String = q[1]
			for s in ["normal", "hover", "pressed"]:
				var x := sb(col, 19, 4, 3); if G.cfg[key] == i: x.set_border_width_all(4); x.border_color = INK
				elif s == "hover": x.set_border_width_all(3); x.border_color = Color.WHITE
				b.add_theme_stylebox_override(s, x)
			var fx := sb(col, 19, 4, 0); fx.set_border_width_all(4); fx.border_color = Color("f0b040"); b.add_theme_stylebox_override("focus", fx)
			b.pressed.connect(func() -> void: G.cfg[key] = i; G.sfx.ui("click"); G.main.save_cfg(); G.main.dress_player(); show_wardrobe()); h.add_child(b)
	c.add_child(label("Hat", 18, MUTE.darkened(0.15), 600)); c.add_child(_cycle("hat", G.HATS, G.main.dress_player))
	var bk := func() -> void: G.main.wardrobe(false); show_title()
	var b := button("Looks warm", bk, true); c.add_child(b); _back = bk; _focus(b)

func back() -> void: if _menu_name not in ["", "title", "pause"] and _back.is_valid(): _back.call()
