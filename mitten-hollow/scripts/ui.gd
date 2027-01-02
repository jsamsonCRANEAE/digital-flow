class_name UI
extends CanvasLayer
## Pixel-cornered paper panels, a small HUD, speech bubbles and menus. Built in code; works with mouse or gamepad.

const INK := Color("3b3350"); const PAPER := Color("fff8ec"); const ROSE := Color("d9534a"); const PINE := Color("3f7f6b"); const SKY := Color("4a78c4"); const MUTE := Color("8a8098")
var root: Control; var panes: Control; var frost: ColorRect; var frost_mat: ShaderMaterial; var _frost := 0.0
var fonts := {}; var hud: Control; var prompt: PanelContainer; var prompt_l: Label; var prompt_k: Label; var toast_p: PanelContainer; var toast_l: Label; var _toast := 0.0
var tray: Tray; var list_p: PanelContainer; var list_box: VBoxContainer; var ammo: Control; var dot: Control; var score_p: Control; var s_l: Label; var s_r: Label; var s_t: Label; var s_n: Array[Label] = []; var _pips: Control; var prize_p: PanelContainer; var big_l: Label; var ban: PanelContainer; var ban_a: Label; var ban_b: Label; var _ban := 0.0
var _hit := 0.0; var bubbles := {}; var title: Control; var desks: Control; var list_open := true; var _ammo_pop := 0.0; var _last_ammo := 0; var hint: Label

## The page that is open, its name, and the way back: the one for everybody, or the one at the desk whose turn it is (desk.gd).
var _all := [null, "", Callable()]
var menu: Control:
	get: return Desk.now.menu if Desk.now else _all[0]
	set(v): _all[0] = v
var _menu_name: String:
	get: return Desk.now.page if Desk.now else _all[1]
	set(v):
		if Desk.now: Desk.now.page = v
		else: _all[1] = v
var _back: Callable:
	get: return Desk.now.back if Desk.now else _all[2]
	set(v):
		if Desk.now: Desk.now.back = v
		else: _all[2] = v

func font(w: int) -> Font:       # one readable pixel face for everything; the chunky one is only for the name on the door
	if w < 900: return preload("res://fonts/Jersey15.ttf")
	if not fonts.has(w):
		var f := FontVariation.new(); f.base_font = preload("res://fonts/PixelifySans.ttf"); var ts := TextServerManager.get_primary_interface(); f.variation_opentype = {ts.name_to_tag("wght"): 700}; f.opentype_features = {ts.name_to_tag("liga"): 0}; fonts[w] = f
	return fonts[w]
const U := 4                     # one interface pixel
static var _skins := {}
## A panel with stair-stepped corners, a lit top edge, a shaded bottom edge and a hard little shadow.
static func sb(c: Color, r := 18, pad := 14, shadow := 8, edge := Color(0, 0, 0, 0), grow := 0) -> StyleBoxTexture:
	var cut: Array = [3, 2, 1] if r >= 24 else ([2, 1] if r >= 12 else [1]); var n := cut.size(); var m := (n + 2) * U; var sh := U if shadow > 0 else 0; var w := m * 2 + U
	var key := [c, n, sh, edge]
	if not _skins.has(key):
		var im := Image.create(w, w + sh, false, Image.FORMAT_RGBA8); var k := w / U
		for y in k: for x in k:
			var ex := mini(x, k - 1 - x); var ey := mini(y, k - 1 - y); var ins: int = cut[ey] if ey < n else 0
			if ex < ins: continue
			if sh > 0: im.fill_rect(Rect2i(x * U, y * U + sh, U, U), Color(0.12, 0.10, 0.25, 0.30 * c.a))
		for y in k: for x in k:
			var ex := mini(x, k - 1 - x); var ey := mini(y, k - 1 - y); var ins: int = cut[ey] if ey < n else 0
			if ex < ins: continue
			var up_in: int = (cut[ey - 1] if ey - 1 < n else 0) if ey > 0 else 99; var rim := ex == ins or ex < up_in; var q := c
			if rim and edge.a > 0.0: q = edge
			elif rim and c.a > 0.0: q = c.darkened(0.16) if y > k / 2 else (c.lightened(0.35) if y < n + 1 and (ey == 0 or ex < up_in) else c)
			im.fill_rect(Rect2i(x * U, y * U, U, U), q)
		_skins[key] = ImageTexture.create_from_image(im)
	var s := StyleBoxTexture.new(); s.texture = _skins[key]; s.texture_margin_left = m; s.texture_margin_right = m; s.texture_margin_top = m; s.texture_margin_bottom = m + sh
	s.expand_margin_bottom = sh + grow; s.expand_margin_left = grow; s.expand_margin_right = grow; s.expand_margin_top = grow
	s.set_content_margin_all(pad); s.content_margin_left = pad * 1.35; s.content_margin_right = pad * 1.35; return s
## A round blob made of squares.
static func disc(ci: CanvasItem, c: Vector2, n: int, u: float, col: Color) -> void:
	for y in range(-n, n + 1): var h := floorf(sqrt((n + 0.4) * (n + 0.4) - y * y)); ci.draw_rect(Rect2(c.x - (h + 0.5) * u, c.y + (y - 0.5) * u, (2 * h + 1) * u, u), col)
func label(t: String, sz: int, c := INK, w := 500) -> Label:
	var l := Label.new(); l.text = Stuff.re(t); l.add_theme_font_override("font", font(w)); l.add_theme_font_size_override("font_size", sz if w >= 900 else roundi(sz * 1.2)); l.add_theme_color_override("font_color", c); return l
func panel(c := PAPER, r := 18, pad := 14) -> PanelContainer:
	var p := PanelContainer.new(); p.add_theme_stylebox_override("panel", sb(c, r, pad)); p.mouse_filter = Control.MOUSE_FILTER_IGNORE; return p

func button(t: String, cb: Callable, primary := false, sz := 22) -> Button:
	var b := Button.new(); b.text = Stuff.re(t); b.add_theme_font_override("font", font(600)); b.add_theme_font_size_override("font_size", roundi(sz * 1.2))
	var base := ROSE if primary else PAPER; var ink := Color.WHITE if primary else INK
	for s: Array in [["normal", base], ["hover", base.lightened(0.10) if primary else Color("ffe9c9")], ["pressed", base.darkened(0.08)], ["disabled", Color(base, 0.5)]]: b.add_theme_stylebox_override(s[0], sb(s[1], 22, 11, 5))
	b.add_theme_stylebox_override("focus", Edge.frame())
	for s in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]: b.add_theme_color_override(s, ink)
	b.pressed.connect(func() -> void: G.sfx.ui("click"); if cb.is_valid(): cb.call()); b.mouse_entered.connect(func() -> void: G.sfx.ui("hover")); return b

func setup() -> void:
	layer = 5
	root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; add_child(root)
	frost = ColorRect.new(); frost.set_anchors_preset(Control.PRESET_FULL_RECT); frost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frost_mat = ShaderMaterial.new(); frost_mat.shader = preload("res://shaders/frost.gdshader"); frost_mat.set_shader_parameter("noise_tex", G.noise_tex); frost.material = frost_mat; root.add_child(frost)
	panes = Control.new(); panes.set_anchors_preset(Control.PRESET_FULL_RECT); panes.mouse_filter = Control.MOUSE_FILTER_IGNORE; panes.visible = false; root.add_child(panes)      # one for each view of a split screen
	desks = Control.new(); desks.set_anchors_preset(Control.PRESET_FULL_RECT); desks.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(desks)      # everybody's own pages
	hud = Control.new(); hud.set_anchors_preset(Control.PRESET_FULL_RECT); hud.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(hud)
	dot = Control.new(); dot.set_anchors_preset(Control.PRESET_CENTER); dot.mouse_filter = Control.MOUSE_FILTER_IGNORE; dot.draw.connect(func() -> void: draw_dot(dot, G.player, _hit)); hud.add_child(dot)
	ammo = Control.new(); ammo.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); ammo.mouse_filter = Control.MOUSE_FILTER_IGNORE; ammo.draw.connect(func() -> void: draw_ammo(ammo, G.player, _ammo_pop)); hud.add_child(ammo)
	_ask = make_prompt(); prompt = _ask[0]; prompt_k = _ask[1]; prompt_l = _ask[2]; prompt_2 = _ask[3]; prompt_k2 = _ask[4]; prompt_l2 = _ask[5]
	tray = Tray.make(hud); tray.ask = tray.put(prompt); tray.balls = ammo; prompt.visible = false
	toast_p = panel(Color(INK, 0.86), 18, 8); toast_l = label("", 18, Color.WHITE, 500); toast_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; toast_p.add_child(toast_l); tray.toast = tray.put(toast_p); toast_p.modulate.a = 0.0
	cone_p = panel(Color(PAPER, 0.93), 16, 9); cone_p.set_anchors_preset(Control.PRESET_TOP_RIGHT); cone_p.grow_horizontal = Control.GROW_DIRECTION_BEGIN; hud.add_child(cone_p); cone_p.modulate.a = 0.0
	list_p = panel(Color(PAPER, 0.93), 18, 13); list_box = VBoxContainer.new(); list_box.add_theme_constant_override("separation", 3); list_p.add_child(list_box); list_p.position = Vector2(22, 20); hud.add_child(list_p)
	hint = label("", 15, Color(1, 1, 1, 0.92), 500); hint.add_theme_color_override("font_outline_color", Color(INK, 0.55)); hint.add_theme_constant_override("outline_size", 5); hint.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); hint.grow_vertical = Control.GROW_DIRECTION_BEGIN; hint.position = Vector2(24, -20); hud.add_child(hint); hint.offset_left = 24; hint.offset_bottom = -18; hint.offset_top = -18; tray.hint = hint
	photo_l = Photo.new(); photo_l.add_theme_font_override("font", font(500)); photo_l.add_theme_font_size_override("font_size", 18); photo_l.add_theme_color_override("font_outline_color", Color(INK, 0.7)); photo_l.add_theme_constant_override("outline_size", 6); photo_l.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); photo_l.grow_vertical = Control.GROW_DIRECTION_BEGIN; photo_l.visible = false; root.add_child(photo_l); photo_l.offset_left = 24; photo_l.offset_bottom = -18; photo_l.offset_top = -18
	# scoreboard
	score_p = HBoxContainer.new(); score_p.add_theme_constant_override("separation", 8); score_p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	s_l = label("0", 36, Color.WHITE, 700); s_r = label("0", 36, Color.WHITE, 700); s_t = label("2:30", 22, INK, 600)
	for q: Array in [["Mittens", s_l, ROSE], [null, s_t, PAPER], ["Snowcaps", s_r, SKY]]:
		var p := panel(q[2], 16, 7); var v := VBoxContainer.new(); v.add_theme_constant_override("separation", -7); v.alignment = BoxContainer.ALIGNMENT_CENTER; p.add_child(v); p.custom_minimum_size = Vector2(112 if q[0] else 84, 0)
		if q[0]: var l := label(q[0], 15, Color(1, 1, 1, 0.92), 500); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l); s_n.append(l)
		q[1].horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(q[1]); score_p.add_child(p)
	_dock(score_p, Control.PRESET_CENTER_TOP, Vector2(0, 18)); score_p.visible = false
	_pips = Control.new(); _pips.mouse_filter = Control.MOUSE_FILTER_IGNORE; score_p.add_child(_pips); _pips.top_level = true; _pips.draw.connect(func() -> void: # one square for every round won
		var a := score_p.get_global_rect(); for t in 2: for i in Fight.FIRST: _pips.draw_rect(Rect2((a.position.x + 40 + i * 18) if t == 0 else (a.end.x - 54 - i * 18), a.end.y + 5, 14, 9), (ROSE if t == 0 else SKY) if G.fight.wins[t] > i else Color(1, 1, 1, 0.4)))
	big_l = label("", 92, Color.WHITE, 700); big_l.add_theme_color_override("font_outline_color", INK); big_l.add_theme_constant_override("outline_size", 18); big_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _dock(big_l, Control.PRESET_CENTER, Vector2(0, -110)); big_l.modulate.a = 0
	var bn := make_banner(30, 18, 12); ban = bn[0]; ban_a = bn[1]; ban_b = bn[2]; tray.ban = tray.put(ban); ban.visible = false
	menu = Control.new(); menu.set_anchors_preset(Control.PRESET_FULL_RECT); menu.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(menu)
	fps_l = label("", 17, Color.WHITE, 500); fps_l.add_theme_color_override("font_outline_color", INK); fps_l.add_theme_constant_override("outline_size", 6); fps_l.set_anchors_preset(Control.PRESET_TOP_RIGHT); fps_l.grow_horizontal = Control.GROW_DIRECTION_BEGIN; fps_l.offset_right = -16; fps_l.offset_top = 10; fps_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; root.add_child(fps_l)
	veil = ColorRect.new(); veil.color = Color(Color("141a3c"), 0.0); veil.set_anchors_preset(Control.PRESET_FULL_RECT); veil.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(veil)
	var nv := VBoxContainer.new(); nv.set_anchors_preset(Control.PRESET_CENTER); nv.grow_horizontal = Control.GROW_DIRECTION_BOTH; nv.grow_vertical = Control.GROW_DIRECTION_BOTH; root.add_child(nv); night_v = nv; nv.modulate.a = 0.0
	night_a = label("", 64, Color("fff3df"), 700); night_b = label("", 24, Color("b9c6ee"), 500)
	for l: Label in [night_a, night_b]: l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; nv.add_child(l)

func make_banner(a: int, b: int, pad: int) -> Array:
	var p := panel(Color(PAPER, 0.95), 18, pad); var v := BoxContainer.new(); v.add_theme_constant_override("separation", 12); p.add_child(v); var o: Array = [p, label("", a, ROSE, 700), label("", b, INK, 500)]
	for i in 2: (o[i + 1] as Label).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; (o[i + 1] as Label).vertical_alignment = VERTICAL_ALIGNMENT_CENTER; v.add_child(o[i + 1])
	return o
## On the mountain that corner says how fast you are, and in a run together how long it has been, and where you lie.
func _dial(c: Control, who: Player) -> void:
	if who.ride == null: return
	var f := font(700); var say := func(t: String, y: float, sz: int, col: Color) -> void: var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x; c.draw_string_outline(f, Vector2(-24 - w, y), t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, 8, Color(INK, 0.8)); c.draw_string(f, Vector2(-24 - w, y), t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, col)
	say.call("%d km/h" % roundi(who.ride.speed() * 3.6), -24.0, 25, Color.WHITE); var s: String = G.peak_game.dial(who); if s != "": say.call(s, -54.0, 21, Color("ffe08a"))
## A button and what it does, twice if need be: [panel, key, text, second half, key, text].
func make_prompt() -> Array:
	var p := panel(PAPER, 20, 9); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); p.add_child(h)
	var k := label("E", 18, Color.WHITE, 700); k.add_theme_stylebox_override("normal", sb(ROSE, 9, 5, 0)); h.add_child(k); var l := label("", 20, INK, 500); h.add_child(l)
	var two := HBoxContainer.new(); two.add_theme_constant_override("separation", 10); h.add_child(two); var gap := Control.new(); gap.custom_minimum_size.x = 14; two.add_child(gap)
	var k2 := label("F", 18, Color.WHITE, 700); k2.add_theme_stylebox_override("normal", sb(SKY, 9, 5, 0)); two.add_child(k2); var l2 := label("", 20, INK, 500); two.add_child(l2)
	return [p, k, l, two, k2, l2]
func fill_prompt(a: Array, k: String, t: String, k2: String, t2: String) -> void:
	a[0].visible = t != ""
	if t != "" and (a[2].text != t or a[1].text != k or a[5].text != t2): a[2].text = t; a[1].text = k; a[5].text = t2; a[4].text = k2; a[3].visible = t2 != ""; redock(a[0])

var veil: ColorRect; var night_v: VBoxContainer; var night_a: Label; var night_b: Label
## Eyes closed (1) or open (0). Await it.
func dim(to: float, secs: float) -> void:
	var tw := create_tween().set_parallel(); tw.tween_property(veil, "color:a", to, secs); if to < 1.0: tw.tween_property(night_v, "modulate:a", 0.0, secs * 0.5)
	await tw.finished
func night_text(n: int, sky: String) -> void: night_a.text = "Day %d" % n; night_b.text = sky; create_tween().tween_property(night_v, "modulate:a", 1.0, 0.9)

func _dock(c: Control, preset: int, off: Vector2) -> void: dock(c, preset, off, hud)
func dock(c: Control, preset: int, off: Vector2, to: Control) -> void:
	to.add_child(c); c.set_anchors_preset(preset); c.grow_horizontal = Control.GROW_DIRECTION_BOTH; c.grow_vertical = Control.GROW_DIRECTION_BEGIN if preset == Control.PRESET_CENTER_BOTTOM else (Control.GROW_DIRECTION_END if preset == Control.PRESET_CENTER_TOP else Control.GROW_DIRECTION_BOTH)
	c.set_meta("off", off); c.set_meta("home", off); redock(c)
func redock(c: Control) -> void: # containers only grow on their own; collapse to the anchor so they re-centre
	if c.get_parent() is Tray: c.reset_size(); return      # it finds its own place
	var off: Vector2 = c.get_meta("off"); c.offset_left = off.x; c.offset_right = off.x; c.offset_top = off.y; c.offset_bottom = off.y

# ---------------------------------------------------------------- HUD
## What happens in one player's turn is told to that player; anything else to the whole sofa.
## One thing at a time: see news.gd. `now` is for an answer to what somebody just pressed.
func toast(t: String, d := 2.5, now := false) -> void: _tell(t, d, now, "")
var mail := {}      # each player's own messages
func news(p: Player, to: Node) -> News:
	if not mail.has(p): mail[p] = News.new(p)
	return (mail[p] as News).at(to)
func _tell(t: String, d: float, now: bool, big_: String) -> void:
	t = Stuff.re(t); big_ = Stuff.re(big_)
	if not (G.split and G.split.on): news(G.players[0], self).post(t, d, now, big_); return
	if G.acting: news(G.player, G.split.panes[G.player.seat]).post(t, d, now, big_); return
	if big_ == "": toast_l.text = t
	else: ban_a.text = big_; ban_b.text = t
	for q in G.split.panes: news(q.who, q).post(t, d, now, big_)      # each reads it in their own view, and nothing lies across the line between them
## Can somebody read this right now? And has everybody read everything?
func telling(t: String) -> bool: return mail.values().any(func(q: News) -> bool: return q.up.get("t", "") == t)
func quiet() -> bool: return mail.values().all(func(q: News) -> bool: return q.idle())
func hush() -> void: for q: News in mail.values(): q.clear()
func fit(t: String, w: int) -> String: return "\n".join(Array(t.split("\n")).map(func(q: String) -> String: return fold(q, w * 2)))
func _own() -> bool: return G.acting and G.split and G.split.on
func splat(p: Player) -> void:
	if G.split.on: G.split.panes[p.seat].splat()
	else: _frost = 1.0; frost_mat.set_shader_parameter("seed", randf())
func hitmark(p: Player) -> void:
	if G.split.on: G.split.panes[p.seat].hitmark()
	else: _hit = 1.0
func big(t: String) -> void:
	big_l.text = Stuff.re(t); big_l.modulate.a = 1.0; big_l.pivot_offset = big_l.get_minimum_size() / 2; big_l.scale = Vector2.ONE * 1.5
	var tw := create_tween(); tw.tween_property(big_l, "scale", Vector2.ONE, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT); tw.tween_property(big_l, "modulate:a", 0.0, 0.35).set_delay(0.3)
func banner(a: String, b: String, d := 6.0) -> void: _tell(b, d, false, a)
var cone_p: PanelContainer; var _cone := 0.0; var _cones := -1
## The purse shows itself when something goes in or out, and as long as you are where the shops are.
func purse(_n := 0) -> void: _cone = 3.5
func _purse(dt: float) -> void:
	_cone -= dt; var on := _cone > 0.0 or G.players.any(func(p: Player) -> bool: return p.mode != "sleigh" and Lane.inside(p.position, 1.5)); cone_p.modulate.a = move_toward(cone_p.modulate.a, 1.0 if on and G.fight.state == "off" else 0.0, dt * 4.0); cone_p.visible = cone_p.modulate.a > 0.0
	if _cones != G.goods.cones: _cones = G.goods.cones; for c in cone_p.get_children(): cone_p.remove_child(c); c.queue_free()
	if cone_p.get_child_count() == 0: cone_p.add_child(Shelf.purse()); cone_p.offset_right = -22; cone_p.offset_left = -22
	cone_p.offset_top = 104 if G.cfg.fps else (48 if G.split.on else 20);      # below the name of whoever has that corner
	cone_p.offset_bottom = cone_p.offset_top
func fight_hud(on: bool) -> void:
	score_p.visible = on; if prize_p: prize_p.queue_free(); prize_p = null; for q in G.split.panes: q.hush()
	if not on: return
	var w := G.fight.kind == "waves"; s_n[0].text = "Mugs" if w else "Mittens"; s_n[1].text = "Wave" if w else "Snowcaps"; s_l.text = str(points(0)); s_r.text = str(points(1)); fight_marks()
func fight_marks() -> void: _pips.visible = G.fight.kind != "waves"; _pips.queue_redraw()
func points(t: int) -> int: return G.fight.score[t] if G.fight.kind != "waves" else ((G.fight.waves.mugs if t == 0 else G.fight.waves.n) if G.fight.waves else 0)
## What everybody was best at. The friends keep cheering behind it, and one button starts the next one.
func show_prizes(a: String, b: String, list: Array) -> void:
	if prize_p: prize_p.queue_free()
	_ban = -1.0; ban.visible = false; prize_p = panel(Color("fdf1dd"), 26, 20); var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 5); prize_p.add_child(v)
	for q: Array in [[a, 34, ROSE, 700], [b, 17, MUTE.darkened(0.15), 500]]: var l := label(q[0], q[1], q[2], q[3]); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	if not G.split.on: var gap := Control.new(); gap.custom_minimum_size.y = 4; v.add_child(gap)
	if G.split.on: # everybody finds their own prize in their own part of the screen, and the buttons stay in sight
		for r: Array in list: if r[0] is Player: G.fight.tell(r[0], "%s:  %s" % [r[1], r[2]], 38.0)
		list = []
	for r: Array in list:
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 12); v.add_child(h); var c := ColorRect.new(); c.color = r[0].look.get("coat", ROSE); c.custom_minimum_size = Vector2(12, 12); c.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(c)
		var n := label(r[0].kname, 18, INK, 600); n.custom_minimum_size.x = 96; h.add_child(n); var w := label(r[1], 18, PINE, 600); w.custom_minimum_size.x = 230; h.add_child(w); var k := label(r[2], 16, MUTE.darkened(0.12), 500); k.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; k.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(k)
	var e := label("Once more? Or just wander off.", 14, MUTE.darkened(0.05), 500); e.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(e)
	if G.split.on or G.fight.kind == "waves": _dock(prize_p, Control.PRESET_CENTER_TOP, Vector2(0, 108))
	else: prize_p.custom_minimum_size.x = 400; _dock(prize_p, Control.PRESET_CENTER_LEFT, Vector2(22, 0)); prize_p.grow_horizontal = Control.GROW_DIRECTION_END; prize_p.offset_left = 22.0; prize_p.offset_right = 22.0      # beside the picture of everybody: see group.gd
	prize_p.modulate.a = 0.0; create_tween().tween_property(prize_p, "modulate:a", 1.0, 0.4)
func pop_score(t: int) -> void:
	var l := s_l if t == 0 else s_r; l.text = str(points(t)); l.pivot_offset = l.size / 2; l.scale = Vector2.ONE * 1.6; create_tween().tween_property(l, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
func pad_mode() -> bool: return G.main.using_pad

func refresh_list() -> void:
	for c in list_box.get_children(): list_box.remove_child(c); c.queue_free()
	var d := G.days; var rows: Array = []; var done := 0      # [text, how many so far, how many, done]
	var more := 0
	if d == null or d.n == 1:
		for t: Array in Main.first(): rows.append([t[1], G.main.count(t[0]), t[2], G.main.is_done(t[0]), Main.HOW[t[0]]])
		more = rows.filter(func(r: Array) -> bool: return not r[3]).size()
	else: for k: String in d.today: var it := Days.item(k); rows.append([it[2], int(d.got.get(k, 0)), it[3], d.done(k)])
	for r: Array in rows: if r[3]: done += 1
	list_box.add_child(label("A Perfect Snow Day   %d/%d" % [done, rows.size()] if d == null or d.n == 1 else "Day %d   %d/%d" % [d.n, done, rows.size()], 19, ROSE, 700))
	if not list_open: list_p.reset_size.call_deferred(); return
	if d and d.n > 1: list_box.add_child(label("A good day. The rest is a bonus." if d.good else "Any three make a good day", 15, PINE if d.good else MUTE.darkened(0.1), 500))
	var open := 0
	for r: Array in rows:
		if r.size() > 4 and not r[3]: # on the first day three at a time, and what you have begun by yourself
			if open >= 3 and r[1] == 0: continue
			open += 1; more -= 1
		list_box.add_child(tick_row(r[0] + ("" if r[2] <= 1 or r[3] else "  %d/%d" % [r[1], r[2]]), r[3]))
		if r.size() > 4 and not r[3]: var how := label("      " + r[4], 14, MUTE.darkened(0.2), 500); list_box.add_child(how)
	if more > 0: list_box.add_child(label("and %d more, whenever you like" % more, 15, MUTE.darkened(0.1), 500))
	if d and d.n > 1 and G.main.count("mittens") < 8: list_box.add_child(label("Lost mittens  %d/8" % G.main.count("mittens"), 15, MUTE.darkened(0.1), 500))
	if G.friends: for f: String in G.friends.favours().slice(0, 4): list_box.add_child(label(f, 15, SKY.darkened(0.1), 500))
	list_p.reset_size.call_deferred()
func tick_row(s: String, ok: bool, faded := true) -> HBoxContainer:
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 8)
	var ic := Control.new(); ic.custom_minimum_size = Vector2(16, 22); ic.draw.connect(func() -> void:
		ic.draw_rect(Rect2(1, 5, 14, 14), PINE if ok else Color(MUTE, 0.75))
		if not ok: ic.draw_rect(Rect2(3, 7, 10, 10), PAPER)
		else: for q: Vector2 in [Vector2(3, 11), Vector2(5, 13), Vector2(7, 11), Vector2(9, 9), Vector2(11, 7)]: ic.draw_rect(Rect2(q, Vector2(2, 3)), Color.WHITE))
	row.add_child(ic); row.add_child(label(s, 17, MUTE if ok and faded else INK, 500)); return row

## A ring of squares with a dark edge, so that it shows on snow by day and by night.
func _ring(ci: Control, n: int, r: float, u: float, c: Color, edge: float) -> void:
	for i in n: var a := -PI / 2 + TAU * i / n; ci.draw_rect(Rect2((Vector2(cos(a), sin(a)) * r).snapped(Vector2(2, 2)) - Vector2.ONE * (u / 2 + 2), Vector2.ONE * (u + 4)), Color(INK, edge))
	for i in n: var a := -PI / 2 + TAU * i / n; ci.draw_rect(Rect2((Vector2(cos(a), sin(a)) * r).snapped(Vector2(2, 2)) - Vector2.ONE * u / 2, Vector2.ONE * u), c)
func draw_dot(dot: Control, who: Player, hit: float) -> void:
	if Chat.of(who) > 0.3: return      # nobody aims at a friend who is talking
	var on := who.charge >= 0.0
	disc(dot, Vector2.ZERO, 1, 3.0 if on else 2.0, Color(INK, 0.35)); dot.draw_rect(Rect2(-2, -2, 4, 4) if on else Rect2(-1.5, -1.5, 3, 3), Color(1, 1, 1, 0.95 if on else 0.75))
	var gold := on and who.golden()
	if on: # sixteen little squares light up as you wind up, and all of them jump out in gold when the moment has come
		if gold: _ring(dot, 16, 22.0, 6.0, Color("ffc21a"), 0.85)
		else: for i in 16: var a := -PI / 2 + TAU * i / 16.0; dot.draw_rect(Rect2((Vector2(cos(a), sin(a)) * 17).snapped(Vector2(2, 2)) - Vector2(2, 2), Vector2(4, 4)), Color("ff8f3f") if i < who.charge * 16.0 else Color(1, 1, 1, 0.22))
	if who.soon < 0.75: # a snowball on its way: squares close in, and when they turn solid blue it is time to catch
		var now: bool = who.soon < Player.CATCH[G.cfg.difficulty]
		if now: _ring(dot, 12, 30.0 + 44.0 * who.soon, 8.0, Color("38a6ff"), 0.85)
		else: _ring(dot, 12, 30.0 + 70.0 * who.soon, 6.0, Color(0.72, 0.88, 1.0, 0.8), 0.35)
	if hit > 0.0:
		for a: float in [PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4]: for i in 3: dot.draw_rect(Rect2(Vector2(cos(a), sin(a)) * (13 + i * 5 + 10 * (1 - hit)) - Vector2(2, 2), Vector2(4, 4)), Color(ROSE, hit))

func draw_ammo(ammo: Control, who: Player, pop: float) -> void:
	G.naughty.draw(ammo, who)
	if who.mode == "glide": _dial(ammo, who); return
	var n := who.ammo; var m := who.max_ammo()
	for i in m:
		var c := Vector2(-44 - (m - 1 - i) * 33, -42); var u := 3.0 + (pop if i == n - 1 else 0.0)
		Edge.ball(ammo, c, u, i < n)
		if i == n - 1 and who.special == "giant": disc(ammo, c + Vector2(0, -10), 7, u, Color("e2604f")); disc(ammo, c + Vector2(0, -10), 6, u, Color.WHITE)
		elif i == n - 1 and who.special == "triple": for s: Vector2 in [Vector2(-8, 5), Vector2(8, 5), Vector2(0, -8)]: disc(ammo, c + s, 2, u, Color("ffd36b"))
		elif i < n: disc(ammo, c, 4, u, Color("ff9a4d") if who.back and i == n - 1 else (Color("8fd6ff") if who.blizzard > 0.0 else Stuff.tone(who, false))); disc(ammo, c + Vector2(-u * 0.5, -u * 0.5), 3, u, Color("ffd9a0") if who.back and i == n - 1 else Stuff.tone(who, true))
		if i == n and who.pack_t >= 0.0: disc(ammo, c, int(clampf(who.pack_t / 0.5, 0, 1) * 4.0), u, Color("ffd9a0"))

## Long lines break where the halves come out even.
static func fold(t: String, w := 42) -> String:
	var n := ceili(t.length() / float(w)); if n < 2: return t
	var o := ""; var row := ""; var goal := t.length() / float(n)
	for q: String in t.split(" "):
		if row != "" and row.length() + q.length() * 0.5 > goal and n > 1: o += row + "\n"; row = q; n -= 1
		else: row = q if row == "" else row + " " + q
	return o + row
func say(k: Node3D, t: String, d: float) -> void:
	if k is Kid: (k as Kid).mien.speak(t)
	if bubbles.has(k): bubbles[k].p.queue_free()
	var p := bubble(k, t); if low(): tray.put(p); tray.said.append(p)
	else: hud.add_child(p); hud.move_child(p, 0)
	bubbles[k] = {"p": p, "t": d, "d": d, "s": t}
## Do friends' words lie along the bottom, or hang over their heads? Settings > Playing. In the first case somebody who speaks has a small sign.
static func low() -> bool: return int(G.cfg.get("words_at", 0)) == 0
func bubble(k: Node3D, t: String) -> PanelContainer:
	if low(): var q := panel(Color(PAPER, 0.95), 14, 6); q.set_meta("who", k); var w := HBoxContainer.new(); w.add_theme_constant_override("separation", 9); q.add_child(w); var a := label(k.kname, 16, (k.look.coat as Color).darkened(0.2), 700); a.size_flags_vertical = Control.SIZE_SHRINK_BEGIN; w.add_child(a); w.add_child(label(fold(t, 52), 16, INK, 500)); return q
	var p := panel(PAPER, 16, 9); var v := VBoxContainer.new(); v.add_theme_constant_override("separation", -3); v.add_child(label(k.kname, 13, (k.look.coat as Color).darkened(0.2), 700)); v.add_child(label(fold(t), 17, INK, 500)); p.add_child(v)
	p.draw.connect(func() -> void: var c := Vector2(p.size.x / 2, p.size.y); for i in 3: p.draw_rect(Rect2(c + Vector2(-10 + i * 4, i * 4), Vector2(20 - i * 8, 4)), PAPER))
	return p
func place_bubble(k: Node3D, p: Control, b: Dictionary, eye: Camera3D, zoom: Vector2, area: Vector2, off := Vector2.ZERO) -> void:
	var w: Vector3 = k.head.get_global_transform_interpolated().origin + Vector3.UP * 0.62; var d := eye.global_position.distance_to(w)
	if p.get_parent() is Tray: # along the bottom: heard by whoever is near, and by whoever is being talked to
		p.visible = d < 9.0 or G.friends.who == k and G.friends.talker == (p.get_parent() as Tray).who.call(); p.modulate.a = clampf(minf((b.d - b.t) * 6.0, b.t * 3.0), 0, 1); return
	p.visible = not eye.is_position_behind(w) and d < 18.0
	if p.visible: p.position = (eye.unproject_position(w) * zoom - Vector2(p.size.x / 2, p.size.y)).clamp(Vector2(12, 46 if G.split.on else 12), area - p.size - Vector2(12, 60)); p.modulate.a = clampf(minf((b.d - b.t) * 6.0, b.t * 3.0), 0, 1) * clampf((18.0 - d) / 4.0, 0, 1)
	if p.visible and cone_p.visible and Rect2(p.position + off, p.size).intersects(Rect2(cone_p.position, cone_p.size).grow(6)): p.position.y = cone_p.position.y + cone_p.size.y + 10.0 - off.y      # not on top of the purse
	if p.visible and not G.split.on and list_p.visible and list_open and Rect2(p.position, p.size).intersects(Rect2(list_p.position, list_p.size)): p.position.x = list_p.position.x + list_p.size.x + 10.0      # nor behind the list

var fps_l: Label; var photo_l: Photo; var _times := PackedFloat32Array(); var _fps_t := 0.0
## F3: frames a second, how long the graphics card works on one, and the slowest frame of the last second.
func _count(dt: float) -> void:
	fps_l.visible = G.cfg.fps; if not G.cfg.fps: return
	_times.append(dt * 1000.0); _fps_t += dt; if _fps_t < 0.5: return
	var s := 0.0; var worst := 0.0; for x in _times: s += x; worst = maxf(worst, x)
	var gpu := G.pace.busy(); var vp: Viewport = G.pace.ports()[-1]
	fps_l.text = "%d fps\n%.1f ms a frame, slowest %.1f%s\ndrawn at %d%%" % [roundi(1000.0 * _times.size() / maxf(s, 0.001)), s / _times.size(), worst, "\ngraphics card %.1f ms" % gpu if gpu > 0.0 else "", roundi(vp.scaling_3d_scale * 100.0)]
	_times.clear(); _fps_t = 0.0
func _process(dt: float) -> void:
	_count(dt)
	var playing := G.main.state == "play"
	hud.visible = playing and not G.main.photo and not G.main.lesson.hold
	_frost = maxf(0.0, _frost - dt * 0.55); frost_mat.set_shader_parameter("amount", _frost if playing else 0.0); frost_mat.set_shader_parameter("dim", 1.0 if _menu_name not in ["", "title", "wardrobe", "words"] else 0.0)
	if G.words.showing >= 0 and is_instance_valid(wipe): wipe.queue_redraw()
	_hit = maxf(0.0, _hit - dt * 3.0)
	if G.split.on: _toast = 0.0; _ban = minf(_ban, 0.0) - dt
	else: news(G.players[0], self).tick(dt, hud.visible)
	toast_p.modulate.a = move_toward(toast_p.modulate.a, 1.0 if _toast > 0 else 0.0, dt * 5.0); toast_p.visible = toast_p.modulate.a > 0.0
	ban.modulate.a = move_toward(ban.modulate.a, 1.0 if _ban > 0 else 0.0, dt * 4.0); if _ban < -0.5: ban.visible = false
	if G.player.ammo != _last_ammo: if G.player.ammo > _last_ammo: _ammo_pop = 1.0
	_last_ammo = G.player.ammo; _ammo_pop = maxf(0.0, _ammo_pop - dt * 4.0)
	var solo := not G.split.on; var busy: bool = G.snap.up(G.players[0]) or G.fish.at(G.players[0]); dot.queue_redraw(); ammo.queue_redraw(); ammo.visible = solo and G.player.mode in ["free", "glide"] and not busy; dot.visible = solo and G.player.mode == "free" and not busy; if not solo: prompt.visible = false
	_wave += dt; place_signs(signs, hud, playing and solo and not G.naughty.on() and not G.snap.up(G.players[0]) and G.fight.state == "off" and G.main._guide != 1, G.cam, Vector2.ONE, bubbles.values().map(func(q: Dictionary) -> Control: return q.p))
	hint.visible = solo and G.cfg.get("hints", true); _pin_list(solo); if G.goods: _purse(dt)
	if G.fight.state != "off": var s := ceili(G.fight.time); s_t.text = ("%d left" % G.fight.waves.left if G.fight.waves and G.fight.waves.left > 0 else "") if G.fight.kind == "waves" else ("Next!" if G.fight.last else "%d:%02d" % [s / 60, s % 60])
	for k: Node3D in bubbles.keys():
		var b: Dictionary = bubbles[k]; b.t -= dt; var p: PanelContainer = b.p
		if b.t <= 0.0: p.queue_free(); bubbles.erase(k); continue
		if solo: place_bubble(k, p, b, G.cam, Vector2.ONE, hud.size)
		else: p.visible = false

## The list hangs top left. On a split screen it belongs to nobody's view: it is pinned to the empty quarter, or to the middle when somebody asks for it.
func _pin_list(solo: bool) -> void:
	list_p.visible = G.fight.state == "off" and G.visit.act != "up" and (solo or list_open or G.players.size() == 3) and not (G.players.size() == 1 and (House.here(G.players[0]) or G.cook.up(G.players[0])))
	if solo: list_p.position = Vector2(22, 20)
	elif G.players.size() == 3: list_p.position = (G.split.spare.position + Vector2((G.split.spare.size.x - list_p.size.x) * 0.5, clampf((G.split.spare.size.y - list_p.size.y) * 0.4, 8.0, maxf(8.0, G.split.spare.size.y * 0.62 - list_p.size.y)))).round()
	else: list_p.position = Vector2(roundf((hud.size.x - list_p.size.x) / 2), 16)

var _ask: Array = []; var prompt_2: HBoxContainer; var prompt_k2: Label; var prompt_l2: Label
func set_prompt(k: String, t: String, k2 := "", t2 := "") -> void:
	t = Stuff.re(t); t2 = Stuff.re(t2)
	if _own(): G.split.panes[G.player.seat].set_prompt(k, t, k2, t2)
	else: fill_prompt(_ask, k, t, k2, t2)

## Three little dots over whoever has something to tell you; red ones when they are waiting for you somewhere.
var signs := {}
func place_signs(signs: Dictionary, host: Control, on: bool, eye: Camera3D, zoom: Vector2, boxes: Array) -> void:
	for n: Npc in G.main.npcs:
		var red := G.friends.posted(n); var show := on and (red or G.friends.ready(n)) and G.friends.who != n and not bubbles.has(n) and not n.in_fight and n.mode not in ["sled", "sleigh"] and G.visit.act == ""; var talks := low() and bubbles.has(n) and not n.in_fight and G.main.state == "play"; show = show or talks
		if show and not signs.has(n):
			var c := Control.new(); c.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.size = Vector2(44, 32); host.add_child(c); host.move_child(c, 0); signs[n] = c
			c.draw.connect(func() -> void:
				c.draw_rect(Rect2(4, 0, 36, 24), PAPER); c.draw_rect(Rect2(0, 4, 44, 16), PAPER); c.draw_rect(Rect2(16, 24, 12, 4), PAPER); c.draw_rect(Rect2(20, 28, 4, 4), PAPER)
				for i in 3: c.draw_rect(Rect2(9 + i * 10, 10 - (3 if int(_wave * 5.0) % 6 == i else 0), 6, 6), c.get_meta("col", INK)))
		if not signs.has(n): continue
		var s: Control = signs[n]; var w := n.head.get_global_transform_interpolated().origin + Vector3.UP * 0.62; var d := eye.global_position.distance_to(w); var far := 60.0 if red else 26.0
		s.visible = show and not eye.is_position_behind(w) and d < far
		if s.visible: s.set_meta("col", (n.look.coat as Color).darkened(0.2) if talks else (ROSE if red else INK)); s.position = (eye.unproject_position(w) * zoom - Vector2(22, 32)).round(); s.modulate.a = clampf((far - d) / 5.0, 0.0, 1.0); s.queue_redraw()
		if not low(): for q: Control in boxes: if q.visible and q.get_rect().intersects(s.get_rect()): s.visible = false
var _wave := 0.0

# ---------------------------------------------------------------- menus
func close() -> void:
	for c in menu.get_children(): c.queue_free()
	_menu_name = ""; _back = Callable() if Desk.now else _back; if G.words and Desk.now == null: G.words.close()
func _open(n: String, anchor: int, off: Vector2, w := 0) -> VBoxContainer:
	close(); _menu_name = n
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 11); v.alignment = BoxContainer.ALIGNMENT_CENTER; v.custom_minimum_size.x = w; menu.add_child(v)
	if anchor == Control.PRESET_CENTER:
		menu.remove_child(v); var p := panel(Color("fdf1dd"), 30, 28); p.mouse_filter = Control.MOUSE_FILTER_STOP; p.add_child(v); menu.add_child(p); p.set_anchors_preset(anchor); p.grow_horizontal = Control.GROW_DIRECTION_BOTH; p.grow_vertical = Control.GROW_DIRECTION_BOTH; p.offset_left = off.x; p.offset_right = off.x; p.offset_top = off.y; p.offset_bottom = off.y
	else: v.set_anchors_preset(anchor); v.grow_vertical = Control.GROW_DIRECTION_BOTH; v.offset_left = off.x; v.offset_top = off.y; v.offset_bottom = off.y
	return v
func _focus(c: Control) -> void:
	if c and Desk.now: Desk.now.pick(c)
	elif c and pad_mode(): c.grab_focus.call_deferred()

func focus_first() -> void:
	for b in menu.find_children("*", "BaseButton", true, false): if (b as Control).is_visible_in_tree(): (b as Control).grab_focus(); return

func show_title() -> void:
	var v := _open("title", Control.PRESET_TOP_LEFT, Vector2(Knit.LEFT, 44.0 + Knit.HIGH), 456); v.grow_vertical = Control.GROW_DIRECTION_END; var sign := Knit.new(); menu.add_child(sign); menu.move_child(sign, 0); v.add_theme_constant_override("separation", 9)
	var s := label("A snow day with nowhere to be." if G.days.n == 1 else G.days.title(), 22, Color.WHITE, 500); s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; s.add_theme_color_override("font_outline_color", Color(INK, 0.75)); s.add_theme_constant_override("outline_size", 8); v.add_child(s)
	var b := button("Go outside", G.main.start_play, true, 25); v.add_child(b); var two := GridContainer.new(); two.columns = 2; two.add_theme_constant_override("h_separation", 10); two.add_theme_constant_override("v_separation", 9); v.add_child(two)
	var rest := [["Play together", func() -> void: show_together(show_title)], ["Snowball fight", func() -> void: show_fight(show_title)], ["Wardrobe", func() -> void: show_wardrobe()], ["Diary", func() -> void: show_diary(show_title)] if G.days.n > 1 else ["Controls", func() -> void: show_controls(show_title)], ["Settings", func() -> void: show_settings(show_title)], ["Quit", G.main.quit]]
	for q: Array in rest: var c := button(q[0], q[1], false, 19); c.size_flags_horizontal = Control.SIZE_EXPAND_FILL; two.add_child(c)
	_focus(b); var sofa := Seats.new(); menu.add_child(sofa); sofa.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); sofa.grow_horizontal = Control.GROW_DIRECTION_BEGIN; sofa.grow_vertical = Control.GROW_DIRECTION_BEGIN; sofa.offset_left = -26; sofa.offset_top = -18; sofa.offset_right = -26; sofa.offset_bottom = -18
	pad_l = label("", 16, Color.WHITE, 500); pad_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; pad_l.add_theme_color_override("font_outline_color", Color(INK, 0.75)); pad_l.add_theme_constant_override("outline_size", 7); v.add_child(pad_l); pad_note()

var pad_l: Label
func pad_note() -> void: if is_instance_valid(pad_l): pad_l.text = G.pad.hello() if not G.party or not G.party.together() else "Playing: %s" % G.party.names()

func show_pause(note := "") -> void:
	if Desk.now: Desk.pause(note); return
	var v := _open("pause", Control.PRESET_CENTER, Vector2.ZERO, 330); var t := label("Catching your breath", 30, INK, 700); t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(t)
	if note == "": note = G.party.pages.hint()
	if note != "": var l := label(note, 17, INK, 500); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	var b := button(SeasonSays.outside(), G.main.resume, true); v.add_child(b)
	if G.party.together():
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); v.add_child(h)
		h.add_child(button("Log off %s" % G.party.asked().kname, func() -> void: G.party.leave(G.party.asked()); G.main.resume(), false, 19)); h.add_child(button("Who is playing", G.party.pages.list.bind(show_pause), false, 19)); for c: Control in h.get_children(): c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if G.fight.state != "off": v.add_child(button("Leave the fight", func() -> void: G.fight.leave(); G.main.resume()))
	if G.house and G.house.tv.tube.music() and G.house.tv.web(): v.add_child(button("Music: pause" if G.house.tv.tube.playing() else "Music: play", func() -> void: G.house.tv.tube.play(); show_pause()))
	if G.peak_game and Peak.on(G.party.asked()): v.add_child(button("Tricks", func() -> void: G.turn(G.party.asked(), G.peak_game.help.bind(show_pause))))
	v.add_child(button("Diary", func() -> void: show_diary(show_pause))); v.add_child(button("Your things", func() -> void: Shelf.who = G.party.asked(); Shelf.things(show_pause))); if G.snap and not G.snap.cams.is_empty(): v.add_child(button("Your pictures", CamPage.album.bind(show_pause, 0))); v.add_child(button("Play together", func() -> void: show_together(show_pause))); v.add_child(button("Controls", func() -> void: show_controls(show_pause))); v.add_child(button("Settings", func() -> void: show_settings(show_pause)))
	v.add_child(button("Title screen", G.main.to_title)); v.add_child(button("Quit", G.main.quit)); _focus(b)

func show_fight(back: Callable) -> void:
	var v := _open("fight", Control.PRESET_CENTER, Vector2.ZERO, 640); v.add_theme_constant_override("separation", 8); var t := label("Snowball fight!", 32, ROSE, 700); t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(t)
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 8); v.add_child(row); var waves: bool = Fight.KINDS[G.cfg.game] == "waves"
	for i in Fight.GAMES.size(): # which game? The red one is chosen
		var b := button(Fight.GAMES[i], func() -> void: G.cfg.game = i; G.main.save_cfg(); show_fight(back); _focus.call_deferred(menu.find_child("Game%d" % i, true, false)), i == G.cfg.game, 16); b.name = "Game%d" % i; b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; row.add_child(b)
	Edge.mark(row, G.cfg.game)
	var d := label("", 18, INK, 500); d.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; d.text = G.fight.rules() + "\n" + G.fight.who_plays(); v.add_child(d)
	var two := HBoxContainer.new(); two.add_theme_constant_override("separation", 8)
	if not waves:
		if G.party.together(): two.add_child(_cycle("rivals", ["All of you on one team", "Against each other"], func() -> void: d.text = G.fight.rules() + "\n" + G.fight.who_plays()))
		two.add_child(_cycle("close", ["Keep it close:  off", "Keep it close:  on"])); v.add_child(two); for c: Control in two.get_children(): c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	else: two.free()
	var first: Button
	for q: Array in [["Gentle", "Slow, wobbly throws. Good with a mug in one hand."], ["Playful", "They duck, they dodge, they giggle."], ["Rascally", "Quick arms and suspiciously good aim."]] if not waves else [["Gentle", "A few at a time. Room for a chat."], ["Playful", "More of them, and quicker on their... on their snow."], ["Rascally", "So many carrots."]]:
		var i: int = ["Gentle", "Playful", "Rascally"].find(q[0]); var b := button(q[0], func() -> void: G.cfg.difficulty = i; G.main.save_cfg(); G.party.pages.ask("%%s rings the bell for a snowball fight:\n%s, %s." % [Fight.GAMES[G.cfg.game], str(q[0]).to_lower()], G.main.start_fight), i == G.cfg.difficulty); v.add_child(b); if i == G.cfg.difficulty: first = b
		var l := label(q[1], 15, MUTE.darkened(0.12), 500); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	v.add_child(button("Not now", back)); _back = back; _focus(first)

## One page of the diary, as a column of labels.
func _page(v: Control, p: Dictionary) -> void:
	Stuff.plain = true      # every page in the words of its own day
	var h := HBoxContainer.new(); v.add_child(h); var a := label("Day %d" % p.n, 34, ROSE, 700); a.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(a)
	var b := label(Days.sky_name(p.sky, p.get("season", "")) + ("   ·   a good day" if p.good else ""), 18, PINE if p.good else MUTE.darkened(0.1), 500); b.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(b)
	for s: String in p.lines: var l := label(s, 20, INK, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 520; v.add_child(l)
	if not p.did.is_empty():
		var g := GridContainer.new(); g.columns = 2 if p.did.size() > 5 else 1; g.add_theme_constant_override("h_separation", 26); g.add_theme_constant_override("v_separation", 1); v.add_child(g)
		for s: String in p.did: g.add_child(tick_row(s, true, false))
	Stuff.plain = false

func show_bed(back: Callable, pick := -1) -> void:
	var v := _open("bed", Control.PRESET_CENTER, Vector2.ZERO, 560); v.add_theme_constant_override("separation", 7); _page(v, G.days.page())      # the fullest page there is
	var s := SeasonSays.page(v, func(i: int) -> void: show_bed(back, i), pick)
	var b := button("Sleep until morning", SeasonSays.ask.bind(pick, false), true); v.add_child(b); var two := HBoxContainer.new(); two.add_theme_constant_override("separation", 10); v.add_child(two); two.add_child(button("Sleep, and stop for today", SeasonSays.ask.bind(pick, true))); two.add_child(button("Not yet", back)); _back = back
	for c: Control in two.get_children(): c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var x := two.get_child(0) as Control; var y := two.get_child(1) as Control; x.focus_neighbor_right = x.get_path_to(y); y.focus_neighbor_left = y.get_path_to(x)      # by itself the engine would rather go back up
	_focus(b if pick < 0 else s)

func show_diary(back: Callable, i := -1, held := 0) -> void:
	var all := G.days.book + [G.days.page()]; if i < 0: i = all.size() - 1
	var v := _open("diary", Control.PRESET_CENTER, Vector2.ZERO, 560); _page(v, all[i])
	if i == all.size() - 1: v.add_child(label(G.days.sums(), 16, MUTE.darkened(0.1), 500))
	var b := button("Close", back, true); var e: Button; var l: Button
	if all.size() > 1: # turn the pages; the button you hold keeps its place
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 12); v.add_child(h)
		if i > 0: e = button("Earlier", func() -> void: show_diary(back, i - 1, -1)); e.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(e)
		if i < all.size() - 1: l = button("Later", func() -> void: show_diary(back, i + 1, 1)); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(l)
	var fr := HBoxContainer.new(); fr.add_theme_constant_override("separation", 12); v.add_child(fr); fr.add_child(button("Friends", func() -> void: show_friends(func() -> void: show_diary(back, i, 2)))); if held == 2: _focus(fr.get_child(0))
	if not Said.lines.is_empty(): fr.add_child(button("What they said", func() -> void: Said.page(func() -> void: show_diary(back, i, 3)))); if held == 3: _focus(fr.get_child(-1))
	if not G.fish.seen.is_empty(): fr.add_child(button("The fish book", func() -> void: FishPage.open(func() -> void: show_diary(back, i, 4)))); if held == 4: _focus(fr.get_child(-1))
	for c: Control in fr.get_children(): c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(b); _back = back; if held < 2: _focus(b if held == 0 else (e if e and (held < 0 or not l) else l))

func show_controls(back: Callable) -> void:
	var v := _open("controls", Control.PRESET_CENTER, Vector2.ZERO, 660); v.add_theme_constant_override("separation", 5); v.add_child(label("Controls", 30, INK, 700))
	var g := GridContainer.new(); g.columns = 3; g.add_theme_constant_override("h_separation", 34); g.add_theme_constant_override("v_separation", 3); v.add_child(g)
	var brand: String = ["Xbox", "PlayStation", "Nintendo"][G.pad.brand]
	for r: Array in [["", "Keyboard & mouse", "%s controller" % brand], ["Walk", Keys.said("walk", "k"), Keys.said("walk", "p")], ["Look", "Mouse, or %s" % Keys.said("look", "k"), Keys.said("look", "p")], ["Run", Keys.all("run", "k") + ("" if Keys.all("dash", "k") == "" else ", or tap %s" % Keys.all("dash", "k")), "Hold %s%s" % [Keys.all("run", "p"), "" if Keys.all("dash", "p") == "" else ", or %s" % Keys._low(Keys.all("dash", "p"))]], Keys.row("Throw (hold to wind up)", "throw"), Keys.row("Pack snowballs", "pack"), ["In a fight: golden throw", "Let go when the ring is gold", "The same"], ["In a fight: catch", "%s as it reaches you" % Keys.name_of(Keys.map.pack.k[0]), "%s as it reaches you" % Keys.name_of(Keys.map.pack.p[0])],
		Keys.row2("Duck / hop", "crouch", "jump"), Keys.row("Use, sit, pet, ring", "interact"), Keys.row("Roll a snowball / set it down", "roll"), Keys.row("Build a snow wall (3 balls)", "wall"), Keys.row("Snow angel", "angel"),
		Keys.row("Show or hide the list", "list"), Keys.row("Camera (keep it down: hide everything)", "photo"), Keys.row("Pause", "menu"), ["Frame counter", "F3", "In settings"]]:
		for i in 3: g.add_child(label(r[i], 18, INK if i == 0 else (MUTE.darkened(0.15) if r[0] != "" else ROSE), 600 if r[0] == "" else 500))
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 12); v.add_child(h); var b := button("Back", back, true); h.add_child(b); h.add_child(button("Change buttons", Buttons.open.bind(show_controls.bind(back)))); h.add_child(button("One is missing", Seek.open.bind(show_controls.bind(back)))); for c: Control in h.get_children(): c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_back = back; _focus(b)

func _row(v: Control, t: String, c: Control) -> void:
	var h := HBoxContainer.new(); var l := label(t, 20, INK, 500); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(l); c.custom_minimum_size.x = 210; h.add_child(c); v.add_child(h)
func _slider(key: String, lo: float, hi: float) -> HSlider:
	var s := HSlider.new(); s.min_value = lo; s.max_value = hi; s.step = 0.05; s.value = G.cfg[key]; s.custom_minimum_size.y = 34
	var a := sb(Color("e6d5bb"), 6, 4, 0); var f := sb(ROSE, 6, 4, 0); s.add_theme_stylebox_override("slider", a); s.add_theme_stylebox_override("grabber_area", f); s.add_theme_stylebox_override("grabber_area_highlight", sb(Color("f0b040"), 6, 4, 0))
	# the knob; a bigger golden one when it is picked, or a controller could not tell where it is
	for q: Array in [[24, ROSE, ["grabber", "grabber_disabled"]], [32, Color("f0b040"), ["grabber_highlight"]]]:
		var k: int = q[0] / 4; var im := Image.create(q[0], q[0], false, Image.FORMAT_RGBA8)
		for y in k: for x in k: var e := mini(mini(x, k - 1 - x), mini(y, k - 1 - y)); if mini(x, k - 1 - x) + mini(y, k - 1 - y) > 0: im.fill_rect(Rect2i(x * 4, y * 4, 4, 4), Color.WHITE if e > (1 if q[0] == 32 else 0) else (INK if e == 0 and q[0] == 32 else q[1]))
		var tx := ImageTexture.create_from_image(im); for n: String in q[2]: s.add_theme_icon_override(n, tx)
	s.value_changed.connect(func(x: float) -> void: G.cfg[key] = x; G.sfx.apply(); G.main.save_cfg()); return s
func _cycle(key: String, names: Array, after := Callable()) -> Button:
	var b: Button; var cur := func() -> int: return int(G.cfg[key])
	b = button(names[cur.call()], Callable(), false, 18); b.set_meta("key", key)      # a function only knows what a variable held when it was written down, so the button has to exist first
	b.pressed.connect(func() -> void: G.cfg[key] = G.goods.next(key, cur.call(), 1) if key == "hat" else ((cur.call() + 1) % names.size() if not G.cfg[key] is bool else not G.cfg[key]); b.text = names[cur.call()]; G.main.save_cfg(); if after.is_valid(): after.call()); return b
func show_settings(back: Callable, tab := 0) -> void: # two pages in one: both are built, one is shown
	var w := _open("settings", Control.PRESET_CENTER, Vector2.ZERO, 980); w.add_theme_constant_override("separation", 12); var ms := _slider("music", 0, 1); var pages: Array[Control] = []; var tabs := HBoxContainer.new(); tabs.add_theme_constant_override("separation", 8)
	var top := HBoxContainer.new(); w.add_child(top); var t := label("Settings", 30, INK, 700); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(t); top.add_child(tabs)
	var turn := func(i: int) -> void:
		for k in pages.size():
			pages[k].visible = k == i; var b := tabs.get_child(k) as Button; for s: String in ["normal", "hover"]: b.add_theme_stylebox_override(s, sb(PAPER if k != i else Color("ffe9c9"), 22, 7, 5))
		Edge.mark(tabs, i)
	for q: String in ["Sound and picture", "Playing"]: tabs.add_child(button(q, turn.bind(tabs.get_child_count()), false, 17))
	var side: Array[VBoxContainer] = []; var v: VBoxContainer
	for i in 2:
		var cols := HBoxContainer.new(); cols.add_theme_constant_override("separation", 44); w.add_child(cols); pages.append(cols)
		for k in 2: v = VBoxContainer.new(); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; v.add_theme_constant_override("separation", 7); cols.add_child(v); side.append(v)
	# sound and picture
	v = side[0]; _row(v, "Music", ms); _row(v, "Sounds", _slider("sound", 0, 1)); _row(v, "Voices", _slider("voices", 0, 1)); _row(v, "Wind and fire", _slider("around", 0, 1)); _row(v, "Menu", _slider("menu", 0, 1)); _row(v, "Time of day", _cycle("time", ["Drifts by", "Golden hour", "Dusk", "Starry night"]))
	var blur := _cycle("blur", ["Off", "Soft", "Full"], G.main.apply_cfg); var lens := _cycle("lens", ["Off", "On"]); var still := func() -> void: for b: Button in [blur, lens]: b.modulate.a = 0.5 if G.cfg.calm else 1.0
	_row(v, "Calm picture", _cycle("calm", ["Off", "On"], func() -> void: still.call(); G.main.apply_cfg())); _row(v, "Motion blur", blur); _row(v, "Ink", _cycle("ink", ["Off", "Soft", "Bold"])); _row(v, "Lens and foreground", lens); still.call()
	v.add_child(label("Calm: no shaking, zooming, blur, speed lines or boughs.", 15, MUTE.darkened(0.15), 500))
	v = side[1]; _row(v, "Picture", _cycle("quality", ["Light", "High", "Ultra", "Extreme"], G.main.apply_cfg)); _row(v, "What makes it real", button("Twelve words", func() -> void: show_words(func() -> void: show_settings(back)), false, 18)); _row(v, "Screen", _cycle("fullscreen", ["Window", "Full screen"], G.main.apply_cfg))
	_row(v, "Keep it smooth", _cycle("smooth", ["Off", "On"], G.main.apply_cfg)); _row(v, "Frame counter (F3)", _cycle("fps", ["Off", "On"])); Awake.rows(v, show_settings.bind(back))
	if not G.rays.fancy: v.add_child(label("This PC is using the simple renderer:\nno traced light or motion blur.", 15, MUTE.darkened(0.15), 500))
	# playing
	v = side[2]; _row(v, "Look speed", _slider("sens", 0.2, 2.5)); _row(v, "Flip up/down look", _cycle("invert", ["Off", "On"])); _row(v, "Aim help", _cycle("aim_help", ["Off", "On"])); _row(v, "Friends' words stay", _cycle("talk", ["Quick", "Comfortable", "Long", "Until I press"])); _row(v, "Friends' words show", _cycle("words_at", ["At the bottom", "Over their heads"])); _row(v, "Stars for mischief", _cycle("mischief", ["Off", "On"])); _row(v, "This game", button("Made with", func() -> void: Thanks.page(show_settings.bind(back, 1)), false, 18)); _row(v, "From day one", button("Start over", Anew.page.bind(show_settings.bind(back, 1)), false, 18))
	v = side[3]; _row(v, "Which button does what", button("Controls", show_controls.bind(show_settings.bind(back, 1)), false, 18)); _row(v, "Other buttons", button("Change buttons", Buttons.open.bind(show_settings.bind(back, 1)), false, 18)); _row(v, "Controller rumble", _cycle("rumble", ["Off", "Soft", "Full"], func() -> void: G.pad.sample())); _row(v, "Controller names", _cycle("buttons", ["Automatic", "Xbox", "PlayStation", "Nintendo"], G.pad.refresh))
	var tall: float = maxf(pages[0].get_combined_minimum_size().y, pages[1].get_combined_minimum_size().y); for c in pages: c.custom_minimum_size.y = tall
	turn.call(tab); var b := button("Back", back, true); w.add_child(b); _back = back; _focus(ms if tab == 0 else tabs.get_child(1))

## The twelve words, one by one, on the real picture: left of the line without it, right of the line with it.
func show_words(back: Callable, first := 0) -> void:
	var v := _open("words", Control.PRESET_CENTER_LEFT, Vector2(34, 0), 430); var p := panel(Color("fdf1dd"), 24, 18); p.mouse_filter = Control.MOUSE_FILTER_STOP; v.add_child(p); var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 3); p.add_child(c)
	c.add_child(label("Twelve words", 26, INK, 700)); c.add_child(label("“Make it look real” says almost nothing. These do.", 14, MUTE.darkened(0.15), 500))
	var say := label("", 15, INK, 500); say.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; say.custom_minimum_size = Vector2(394, 62); say.vertical_alignment = VERTICAL_ALIGNMENT_CENTER; var here: Button; var names: Array[Label] = []
	for i in Words.LIST.size():
		var r := HBoxContainer.new(); r.add_theme_constant_override("separation", 6); var b := button("On", Callable(), false, 13); var tell := func() -> void: b.text = "On" if Words.on(i) else "Off"; b.modulate.a = 1.0 if Words.on(i) else 0.7
		var look := func() -> void:
			if G.words.showing != i: G.words.open(i); say.text = Words.LIST[i][1]
			for j in names.size(): names[j].add_theme_color_override("font_color", ROSE if j == i else INK)
		var l := label("%d   %s" % [i + 1, Words.LIST[i][0]], 16, INK, 600); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; l.mouse_filter = Control.MOUSE_FILTER_STOP; l.mouse_entered.connect(look); r.add_child(l); names.append(l)
		b.pressed.connect(func() -> void: G.cfg.words = int(G.cfg.words) ^ (1 << i); G.main.save_cfg(); tell.call(); G.words.apply()); b.custom_minimum_size.x = 74; for s in ["normal", "hover", "pressed"]: b.add_theme_stylebox_override(s, sb(PAPER if s == "normal" else Color("ffe9c9"), 10, 3, 2))
		tell.call(); b.mouse_entered.connect(look); b.focus_entered.connect(look); r.add_child(b); c.add_child(r); if i == first: here = b
	c.add_child(say)
	if not G.rays.fancy: c.add_child(label("The simple renderer has no mist, dark gaps or mirror,\nand a plainer film tone.", 14, MUTE, 500))
	elif G.pace.shown < 2: c.add_child(label("The second drawing in the ice needs Picture on Ultra." if G.pace.shown == 1 else "On Light, mist, dark gaps and the mirror are left out.", 14, MUTE, 500))
	var q := button("Back", back, true, 18); c.add_child(q); _back = back
	wipe = Control.new(); wipe.set_anchors_preset(Control.PRESET_FULL_RECT); wipe.mouse_filter = Control.MOUSE_FILTER_IGNORE; menu.add_child(wipe); menu.move_child(wipe, 0); wipe.draw.connect(_draw_wipe.bind(wipe))
	G.words.open(first); say.text = Words.LIST[first][1]; names[first].add_theme_color_override("font_color", ROSE); _focus(here)
var wipe: Control
func _draw_wipe(on: Control) -> void:
	var k := G.words.showing; if k < 0 or on != wipe: return
	var f := font(700); var tag := func(t: String, x: float, side: float) -> void:
		var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x; var r := Rect2(x + (8.0 if side > 0.0 else -w - 32.0), 18, w + 24, 36); wipe.draw_rect(r, Color(INK, 0.82)); wipe.draw_string(f, r.position + Vector2(12, 26), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color.WHITE)
	var name_: String = Words.LIST[k][0]
	if k >= Words.BLOOM: tag.call("without" if G.words.beat else name_, wipe.size.x * 0.66, 1.0); return
	var x := roundf(G.words.line * wipe.size.x); wipe.draw_rect(Rect2(x - 2, 0, 4, wipe.size.y), Color.WHITE); tag.call("without", x, -1.0); tag.call(name_, x, 1.0)

func show_wardrobe(at := "") -> void:
	var v := _open("wardrobe", Control.PRESET_CENTER_LEFT, Vector2(70, 0), 380); G.main.wardrobe(true)
	var here: Button; var p := panel(Color("fdf1dd"), 28, 24); p.mouse_filter = Control.MOUSE_FILTER_STOP; v.add_child(p); var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 10); p.add_child(c); c.add_child(label("Bundle up", 32, INK, 700))
	for q: Array in [["Coat", "coat", G.COATS], ["Scarf", "scarf", G.SCARVES]]:
		var head := label("%s: %s" % [q[0], Edge.colour(q[1], G.cfg[q[1]])], 18, MUTE.darkened(0.15), 600); c.add_child(head); var h := GridContainer.new(); h.columns = 8; h.add_theme_constant_override("h_separation", 7); h.add_theme_constant_override("v_separation", 7); c.add_child(h)
		for i in q[2].size():
			if not G.goods.wearable(q[1], i): continue
			var b := Button.new(); b.custom_minimum_size = Vector2(38, 38); var col: Color = q[2][i]; var key: String = q[1]
			for s in ["normal", "hover", "pressed"]:
				b.add_theme_stylebox_override(s, sb(col, 14, 4, 3, INK if G.cfg[key] == i else (Color.WHITE if s == "hover" else Color(0, 0, 0, 0))))
			b.add_theme_stylebox_override("focus", Edge.frame()); Edge.swatch(b, head, q[0], q[1], i)
			b.pressed.connect(func() -> void: G.cfg[key] = i; G.sfx.ui("click"); G.main.save_cfg(); G.main.dress_player(); show_wardrobe(key)); h.add_child(b)
			if at == key and G.cfg[key] == i: here = b      # stay on the colour just picked
	c.add_child(label("Hat", 18, MUTE.darkened(0.15), 600)); c.add_child(_cycle("hat", G.HATS, G.main.dress_player))
	if G.cfg.tone < 0: G.cfg.tone = Party.host()[4]      # from now on the hair can change by itself
	var tone: int = G.cfg.tone; var th := label("Skin: %d of %d" % [tone + 1, Kid.TONES.size()], 18, MUTE.darkened(0.15), 600); c.add_child(th); var tr := HBoxContainer.new(); tr.add_theme_constant_override("separation", 5); c.add_child(tr)
	for i in Kid.TONES.size():
		var b := Button.new(); b.custom_minimum_size = Vector2(28, 34); b.set_meta("tone", i); for s in ["normal", "hover", "pressed"]: b.add_theme_stylebox_override(s, sb(Kid.SKINS[Kid.TONES[i]], 10, 3, 3, INK if tone == i else (Color.WHITE if s == "hover" else Color(0, 0, 0, 0))))
		b.add_theme_stylebox_override("focus", Edge.frame()); var tell := func() -> void: th.text = "Skin: %d of %d" % [i + 1, Kid.TONES.size()]
		b.focus_entered.connect(tell); b.mouse_entered.connect(tell); b.pressed.connect(func() -> void: G.cfg.tone = i; G.sfx.ui("click"); G.main.save_cfg(); G.main.dress_player(); show_wardrobe("tone")); tr.add_child(b)
		if tone == i: b.icon = Edge.tick(); b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER; b.accessibility_name = "Skin %d, chosen" % (i + 1); Edge._ink(b, INK if (Kid.SKINS[Kid.TONES[i]] as Color).get_luminance() > 0.45 else Color.WHITE)
		if at == "tone" and tone == i: here = b
	c.add_child(label("Hair", 18, MUTE.darkened(0.15), 600)); c.add_child(_cycle("face", range(1, G.FACES.size() + 1).map(func(i: int) -> String: return "%d of %d" % [i, G.FACES.size()]), G.main.dress_player))
	var bk := func() -> void: G.main.wardrobe(false); show_title()
	var b := button("Looks warm", bk, true); c.add_child(b); _back = bk; _focus(here if here else b)

# ---------------------------------------------------------------- playing together
## Four places. A controller sits down by pressing its lower button, and from then on dresses its own child. See party.gd for the buttons.
func show_together(back: Callable) -> void:
	var v := _open("together", Control.PRESET_CENTER, Vector2.ZERO, 0); G.party.open(back); _back = G.party.away
	var t := label("Play together", 34, ROSE, 700); t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(t)
	var s := label("One to four of you on this screen. Every controller gets a child of its own, and one of you can use the keyboard and mouse.", 17, INK, 500); s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(s)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 14); h.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_child(h)
	for i in Party.MOST: h.add_child(_card(G.players[i] if i < G.players.size() else null, i == G.players.size()))
	var sees := label(Seek.line(), 17, PINE, 600); sees.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(sees)
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 14); row.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_child(row)
	var keys: Dictionary = Pad.NAMES[G.players[0].brand]; var pads := G.players[0].dev >= 0
	var go := button(("Go outside" if G.main.state == "title" else SeasonSays.outside()) + "   (%s)" % (keys.start if pads else "Enter"), G.party.go, true); row.add_child(go)
	if G.players.size() == 2: row.add_child(button("Views: %s   (%s)" % ["stacked" if G.cfg.stacked else "side by side", keys.r1 if pads else "Tab"], func() -> void: G.cfg.stacked = not G.cfg.stacked; G.main.save_cfg(); G.split.rebuild(); show_together(back)))
	row.add_child(button("Use a phone   (%s)" % ("LT or P" if pads else "P"), Phones.open.bind(show_together.bind(back)))); row.add_child(button("One is missing   (%s)" % (keys.back if pads else "click"), Seek.open.bind(show_together.bind(back)))); row.add_child(button("Back   (Esc)", G.party.away))
	for b: Button in row.get_children(): b.focus_mode = Control.FOCUS_NONE      # for the mouse; everything else has its own button

func _card(p: Player, next: bool) -> Control:
	var c := panel(PAPER if p else Color(PAPER, 0.45), 18, 12); c.custom_minimum_size = Vector2(218, 330); var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 2); c.add_child(v)
	var mid := func(l: Label) -> void: l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	if p == null:
		v.alignment = BoxContainer.ALIGNMENT_CENTER; if not next: return c
		mid.call(label("Room for one more", 19, INK, 600)); var g := Control.new(); g.custom_minimum_size.y = 8; v.add_child(g)
		mid.call(label("Press any button\non a controller", 18, ROSE, 500)); if G.party.who(Player.KEYS) == null: mid.call(label("or Space on the keyboard", 16, MUTE.darkened(0.15), 500))
		return c
	var pic := Control.new(); pic.custom_minimum_size = Vector2(0, 128); pic.draw.connect(func() -> void: portrait(pic, p.outfit, Vector2(roundf(pic.size.x / 2) - 42, 2), 6.0)); v.add_child(pic)
	var name_ := G.NAMES[p.outfit[0]] as String; mid.call(label(name_, 25, p.paint().darkened(0.25 if p.paint().get_luminance() > 0.4 else 0.0), 700))
	var lost := p.dev == Player.LOST; mid.call(label("Switched off." if lost else p.title.substr(0, 26), 14, ROSE if lost else MUTE.darkened(0.15), 500)); if lost: return c
	var k: Dictionary = Pad.NAMES[p.brand]; var keys := p.dev == Player.KEYS; var grid := GridContainer.new(); grid.columns = 2; grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER; grid.add_theme_constant_override("h_separation", 16); grid.add_theme_constant_override("v_separation", -3); v.add_child(grid)
	for q: Array in [["left, right", "coat"], ["up, down", "hat"], [Keys.cap(KEY_E) if keys else k.x, "scarf"], [Keys.cap(KEY_F) if keys else k.y, "hair"], [Keys.cap(KEY_Q) if keys else k.l1, "skin"], ["Backspace" if keys else (k.a if p.brand == Pad.NINTENDO else k.b), "leave" if G.party.together() else "go back"]]:
		grid.add_child(label(q[0], 15, ROSE, 500)); grid.add_child(label(q[1], 15, INK, 500))
	return c

## Somebody in fourteen by twenty squares.
static func portrait(ci: CanvasItem, o: Array, at: Vector2, u: float) -> void:
	var r := func(x: int, y: int, w: int, h: int, c: Color) -> void: ci.draw_rect(Rect2(at + Vector2(x, y) * u, Vector2(w, h) * u), Color(c, 1.0))
	var coat: Color = G.COATS[o[0]]; var scarf: Color = G.SCARVES[o[1]]; var f: Array = G.FACES[o[3]]; var skin: Color = Kid.SKINS[Kid.skin_of(o)]; var hair := Color(f[1] as String); var hat := scarf.darkened(0.05) if scarf.s > 0.25 else coat.darkened(0.12); var trim := Color("f3ead9"); var dark := Color("2c2230")
	r.call(3, 3, 8, 7, skin); r.call(3, 4, 8, 1, hair); for x: int in [2, 11]: r.call(x, 4, 1, 7 if f[2] in [1, 2] else 4, hair)
	for x: int in [5, 8]: r.call(x, 6, 1, 2, dark)
	for x: int in [4, 9]: r.call(x, 8, 1, 1, skin.lerp(Color("f0504f"), 0.45))
	r.call(6, 9, 2, 1, Color("8a3a38"))
	match int(o[2]):
		0: r.call(3, 2, 8, 2, hat); r.call(2, 3, 10, 1, hat.lightened(0.15)); r.call(6, 0, 2, 2, trim)
		1: r.call(3, 2, 8, 2, hat); r.call(2, 1, 2, 2, hat); r.call(10, 1, 2, 2, hat); r.call(2, 3, 10, 1, hat.darkened(0.1))
		2: r.call(3, 1, 8, 3, hat); r.call(1, 3, 2, 6, hat.darkened(0.1)); r.call(11, 3, 2, 6, hat.darkened(0.1)); r.call(3, 3, 8, 1, trim)
		3: r.call(3, 3, 8, 1, trim); r.call(4, 2, 6, 1, hat); r.call(5, 1, 5, 1, hat); r.call(7, 0, 4, 1, hat); r.call(11, 0, 1, 1, trim)
		5: r.call(3, 2, 8, 2, hair); r.call(2, 3, 10, 1, hat); for x: int in [3, 10]: r.call(x, -1, 1, 3, Color("9a6a45")); r.call(x + (-2 if x < 7 else 1), -2, 2, 1, Color("9a6a45")); r.call(x + (-2 if x < 7 else 2), -4, 1, 2, Color("9a6a45"))
		6: r.call(3, 2, 8, 2, hair); r.call(2, 3, 10, 1, hat); r.call(4, -4, 2, 6, trim); r.call(4, -3, 1, 4, Color("f2a7b4")); r.call(8, -1, 2, 3, trim); r.call(9, -2, 4, 2, trim)
		7: r.call(1, 2, 12, 1, dark); r.call(3, -3, 8, 5, dark); r.call(3, 1, 8, 1, hat); r.call(3, 3, 8, 1, hair)
		8: r.call(3, 2, 8, 2, hair); r.call(3, 1, 8, 2, Color("f0c050")); for x: int in [3, 6, 8, 10]: r.call(x, -1, 1, 2, Color("ffe9a0"))
		9: r.call(3, 1, 8, 3, hair); r.call(2, 2, 10, 1, Color("5d9a5a")); for x: int in [2, 5, 8, 11]: r.call(x, 1, 2 if x < 11 else 1, 2, [Color("ff9ec2"), Color("ffffff"), Color("ffd257"), Color("c9a3f0")][x / 3])
		10: r.call(0, 2, 14, 1, Color("4b3f94")); r.call(3, 1, 8, 1, Color("f0c050")); r.call(4, -1, 6, 2, Color("4b3f94")); r.call(5, -3, 4, 2, Color("4b3f94")); r.call(7, -4, 4, 1, Color("4b3f94")); r.call(6, -1, 1, 1, Color("ffe9a0")); r.call(3, 3, 8, 1, hair)
		11: r.call(2, 3, 10, 1, Color.WHITE); r.call(3, 1, 8, 2, Color("cf3a36")); r.call(5, 0, 7, 1, Color("cf3a36")); r.call(11, 1, 1, 1, Color("cf3a36")); r.call(11, 2, 2, 2, Color.WHITE)
		_: r.call(3, 2, 8, 2, hair); r.call(2, 3, 1, 2, hat); r.call(11, 3, 1, 2, hat); r.call(3, 1, 8, 1, hat); r.call(1, 5, 2, 3, hat); r.call(11, 5, 2, 3, hat)
	r.call(4, 18, 2, 1, Color("45507a")); r.call(8, 18, 2, 1, Color("45507a")); r.call(3, 19, 3, 1, Color("6b4a3a")); r.call(8, 19, 3, 1, Color("6b4a3a"))
	r.call(3, 11, 8, 2, coat); r.call(2, 13, 10, 4, coat); r.call(1, 12, 1, 4, coat.darkened(0.12)); r.call(12, 12, 1, 4, coat.darkened(0.12)); r.call(1, 16, 1, 1, scarf.darkened(0.06)); r.call(12, 16, 1, 1, scarf.darkened(0.06)); r.call(2, 17, 10, 1, trim)
	r.call(6, 13, 2, 4, coat.darkened(0.10)); r.call(3, 10, 8, 2, scarf); r.call(4, 12, 2, 3, scarf.darkened(0.08))

## Everything they have told you so far.
func show_friends(back: Callable) -> void:
	var v := _open("friends", Control.PRESET_CENTER, Vector2.ZERO, 600); v.add_child(label("Friends", 34, ROSE, 700))
	for n: Npc in G.main.npcs:
		var c := VBoxContainer.new(); c.add_theme_constant_override("separation", -2); v.add_child(c); c.add_child(label(n.kname, 20, (n.look.coat as Color).darkened(0.18), 700))
		for q: Array in [[G.friends.note(n.kname), INK], ["" if G.friends.wants(n.kname) == "" else Friends.STORY[n.kname][G.friends.heard(n.kname) - 1].ask, SKY.darkened(0.1)]]:
			Stuff.plain = q[1] == INK; if q[0] != "": var l := label(q[0], 18, q[1], 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 560; c.add_child(l)
	Stuff.plain = false
	if [G.cat.met, G.uni.met, G.dragon.met, not G.herd.found.is_empty(), not G.pets.all.is_empty()].count(true) > 2: v.add_child(button("The animals", show_animals.bind(show_friends.bind(back))))      # too many for the bottom of this page
	else: _animals(v, show_friends.bind(back))
	var b := button("Back", back, true); v.add_child(b); _back = back; _focus(b)
func show_animals(back: Callable) -> void:
	var v := _open("animals", Control.PRESET_CENTER, Vector2.ZERO, 600); v.add_child(label("The animals", 34, ROSE, 700)); _animals(v, show_animals.bind(back))
	var b := button("Back", back, true); v.add_child(b); _back = back; _focus(b)
## The cat, the unicorn, the dragon and whoever came out of the woods. `again` is the page to come back to after choosing a name.
func _animals(v: VBoxContainer, again: Callable) -> void:
	var pets := GridContainer.new(); pets.columns = 2; pets.add_theme_constant_override("h_separation", 14); pets.add_theme_constant_override("v_separation", 8); v.add_child(pets); var col := func() -> VBoxContainer: var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 3); c.custom_minimum_size.x = 293; pets.add_child(c); return c
	var animal := func(name_: String, note: String, paint: Color) -> VBoxContainer: var c: VBoxContainer = col.call(); c.add_child(label(name_, 20, paint, 700)); var l := label(note, 18, INK, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.size_flags_vertical = Control.SIZE_EXPAND_FILL; c.add_child(l); return c
	if G.cat.met: # and somebody else who lives here
		var c: VBoxContainer = animal.call(Friends._cap(G.cat.called()), G.cat.note(), Cat.FUR)
		if G.cat.trust > 1: c.add_child(button("Name the cat" if G.cat.title == "" else "Another name for %s" % G.cat.title, func() -> void: show_names(again), false, 18))
	if not G.pets.all.is_empty(): animal.call("The little ones", G.pets.note(), Color("b9713f"))
	if not G.herd.found.is_empty():
		animal.call("From the woods", ", ".join(G.herd.found.map(func(k: String) -> String: return Herd.KINDS[k].name)) + ". " + G.herd.note(), Color("4d8f7a"))
	if G.dragon.met:
		var c: VBoxContainer = animal.call(Friends._cap(G.dragon.called()), G.dragon.note(), Dragon.RED); c.add_child(button("Name the dragon" if G.dragon.title == "" else "Another name for %s" % G.dragon.title, func() -> void: G.dragon.name_page(again), false, 18))
	if G.uni.met:
		var c: VBoxContainer = animal.call(Friends._cap(G.uni.called()), G.uni.note(), Color("9a6fd0"))
		c.add_child(button("Name the unicorn" if G.uni.title == "" else "Another name for %s" % G.uni.title, func() -> void: show_names(again, true), false, 18))
	if pets.get_child_count() == 0: pets.queue_free()
## Everybody has a name for the cat. You decide.
func show_names(back: Callable, uni := false) -> void:
	var v := _open("names", Control.PRESET_CENTER, Vector2.ZERO, 460); v.add_child(label("What is the cat called?" if not uni else "What is the unicorn called?", 30, ROSE, 700)); var first: Button; var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 12); g.add_theme_constant_override("v_separation", 10); v.add_child(g)
	for n: String in (Cat.CALLS.values() + Cat.OWN if not uni else Unicorn.NAMES.map(func(q: Array) -> String: return q[0])):
		var by: Variant = Cat.CALLS.find_key(n) if not uni else null; var say_: String = "says %s" % by if by else "says nobody yet"; if uni: for q: Array in Unicorn.NAMES: if q[0] == n: say_ = q[1]
		var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 0); c.size_flags_horizontal = Control.SIZE_EXPAND_FILL; g.add_child(c)
		var b := button(n, func() -> void: (G.uni.christen(n) if uni else G.cat.christen(n)); back.call()); c.add_child(b); c.add_child(label(say_, 15, MUTE.darkened(0.1), 500)); if first == null: first = b
	var z := button("Let me think about it", back, true); v.add_child(z); _back = back; _focus(first)

func back() -> void: if _menu_name not in ["", "title", "pause"] and _back.is_valid(): _back.call()
