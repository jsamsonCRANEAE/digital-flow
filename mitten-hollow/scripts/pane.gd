class_name Pane
extends Control
## What one player needs to see on their own part of a split screen: prompts, messages, snowballs left, who is saying what, and frost when hit.

var who: Player; var frost: ColorRect; var frost_mat: ShaderMaterial; var _frost := 0.0; var lines: ColorRect; var lines_mat: ShaderMaterial; var _strain := 0.0
var dot: Control; var ammo: Control; var ask: Array = []; var tag: PanelContainer; var tag_l: Label; var toast_p: PanelContainer; var toast_l: Label; var _toast := 0.0; var _hit := 0.0; var _pop := 0.0; var _had := 0
var tray: Tray; var talk := {}; var signs := {}; var above: Control

func setup(p: Player) -> void:
	who = p; clip_contents = true; mouse_filter = Control.MOUSE_FILTER_IGNORE; var ui := G.ui; _had = p.ammo
	var sheet := func(path: String) -> Array: var m := ShaderMaterial.new(); m.shader = load(path); var c := ColorRect.new(); c.set_anchors_preset(Control.PRESET_FULL_RECT); c.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.material = m; c.visible = false; add_child(c); return [c, m]
	var a: Array = sheet.call("res://shaders/focus.gdshader"); lines = a[0]; lines_mat = a[1]; a = sheet.call("res://shaders/frost.gdshader"); frost = a[0]; frost_mat = a[1]; frost_mat.set_shader_parameter("noise_tex", G.noise_tex); frost_mat.set_shader_parameter("dim", 0.0)
	above = Control.new(); above.set_anchors_preset(Control.PRESET_FULL_RECT); above.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(above)
	dot = Control.new(); dot.set_anchors_preset(Control.PRESET_CENTER); dot.mouse_filter = Control.MOUSE_FILTER_IGNORE; dot.draw.connect(func() -> void: ui.draw_dot(dot, who, _hit)); add_child(dot)
	ammo = Control.new(); ammo.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); ammo.mouse_filter = Control.MOUSE_FILTER_IGNORE; ammo.scale = Vector2.ONE * 0.8; ammo.draw.connect(func() -> void: ui.draw_ammo(ammo, who, _pop)); add_child(ammo)
	tray = Tray.make(self); tray.balls = ammo; tray.who = func() -> Player: return who
	ask = ui.make_prompt(); tray.ask = tray.put(ask[0]); ask[0].visible = false; for i: int in [1, 2, 4, 5]: (ask[i] as Label).add_theme_font_size_override("font_size", 19 if i % 3 == 1 else 21)
	toast_p = ui.panel(Color(UI.INK, 0.86), 16, 6); toast_l = ui.label("", 16, Color.WHITE, 500); toast_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; toast_p.add_child(toast_l); tray.toast = tray.put(toast_p); toast_p.modulate.a = 0.0
	var bn := ui.make_banner(23, 15, 8); ban = bn[0]; ban_a = bn[1]; ban_b = bn[2]; tray.ban = tray.put(ban); ban.visible = false
	tag = PanelContainer.new(); tag.mouse_filter = Control.MOUSE_FILTER_IGNORE; tag_l = ui.label("", 17, Color.WHITE, 600); tag.add_child(tag_l); add_child(tag); tag.position = Vector2(14, 12); name_tag()

func name_tag() -> void:
	var c := who.paint(); tag.add_theme_stylebox_override("panel", UI.sb(c, 12, 4, 3)); tag_l.add_theme_color_override("font_color", UI.INK if c.get_luminance() > 0.5 else Color.WHITE); tag_l.text = who.kname; tag.reset_size()

var ban: PanelContainer; var ban_a: Label; var ban_b: Label; var _ban := 0.0
func fit(t: String, w: int) -> String: return "\n".join(Array(t.split("\n")).map(func(q: String) -> String: return UI.fold(q, w)))
func hush() -> void: _toast = 0.0
func splat() -> void: _frost = 1.0; frost_mat.set_shader_parameter("seed", randf())
func hitmark() -> void: _hit = 1.0
func set_prompt(k: String, t: String, k2: String, t2: String) -> void: G.ui.fill_prompt(ask, k, t, k2, t2)

func _process(dt: float) -> void:
	if not is_visible_in_tree() or not is_instance_valid(who) or who.seat >= G.split.eyes.size(): return
	Badge.tag(self)
	var playing := G.main.state == "play"; var show := playing and not G.main.photo and not G.main.lesson.hold and Desk.of(who) == null; var free := show and who.mode == "free"
	_frost = maxf(0.0, _frost - dt * 0.55); frost.visible = _frost > 0.0 and playing; frost_mat.set_shader_parameter("amount", _frost)
	_strain = G.damp(_strain, G.ink.rush(who), 9.0, minf(dt, 0.05)); lines.visible = _strain > 0.02; lines_mat.set_shader_parameter("amount", _strain); lines_mat.set_shader_parameter("frame", float(G.ink._n)); lines_mat.set_shader_parameter("size", size)
	_hit = maxf(0.0, _hit - dt * 3.0); G.ui.news(who, self).tick(dt, show); ban.modulate.a = move_toward(ban.modulate.a, 1.0 if _ban > 0.0 and show else 0.0, dt * 4.0); ban.visible = ban.modulate.a > 0.0 or _ban > 0.0
	toast_p.modulate.a = move_toward(toast_p.modulate.a, 1.0 if _toast > 0.0 and show else 0.0, dt * 5.0); toast_p.visible = toast_p.modulate.a > 0.0
	if who.ammo > _had: _pop = 1.0
	_had = who.ammo; _pop = maxf(0.0, _pop - dt * 4.0); tag.position.x = size.x - tag.size.x - 14.0 if position.x > 1.0 else 14.0; var eye_ := G.snap.up(who) or G.fish.at(who); dot.visible = free and not eye_; ammo.visible = free and not eye_ or show and who.mode == "glide"; dot.queue_redraw(); ammo.queue_redraw(); tag.visible = show; above.visible = show; if not show: ask[0].visible = false
	if who.dev == Player.LOST and show: G.ui.news(who, self).post("%s's controller is off.\nAny button on it brings it back." % who.kname, 0.5, true)
	# the same words over the same heads, seen from here
	var eye := G.split.eyes[who.seat]; var zoom := size / Vector2(G.split.ports[who.seat].size)
	for k: Node3D in talk.keys(): if not G.ui.bubbles.has(k) or G.ui.bubbles[k] != talk[k].b: talk[k].p.queue_free(); talk.erase(k)
	for k: Node3D in G.ui.bubbles:
		if not talk.has(k): talk[k] = {"b": G.ui.bubbles[k], "p": G.ui.bubble(k, G.ui.bubbles[k].s)}; if UI.low(): tray.put(talk[k].p); tray.said.append(talk[k].p)
		if talk[k].p.get_parent() == null: above.add_child(talk[k].p)
		G.ui.place_bubble(k, talk[k].p, talk[k].b, eye, zoom, size, position)
	G.ui.place_signs(signs, above, show and not G.naughty.on() and not eye_ and G.fight.state == "off" and G.main._guide != 1, eye, zoom, talk.values().map(func(q: Dictionary) -> Control: return q.p))
