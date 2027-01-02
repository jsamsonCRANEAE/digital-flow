class_name Telly
extends Node3D
## The big screen in the living room. It has channels of its own that need nothing at all, and what it shows lights up the room.

const W := 2.90; const H := 1.63      # sixteen to nine
const OWN := [["Fireplace", "A second fire. This one needs no logs."], ["Fish", "They swim. That's the whole story."], ["Night train", "Out of the window, through the snow."], ["Snowfall", "Like outside, but slower."]]
const WEB := [["YouTube", "https://www.youtube.com/", "The real one. It needs the internet."], ["YouTube Kids", "https://www.youtubekids.com/", "Made for children. Not in every country."], ["Spotify", "https://open.spotify.com/", "Music. Sign in once, and it remembers."]]
const IDEAS := ["Crackling fire", "Cozy winter music", "Funny cats", "How to build an igloo"]
const KEYS := ["abcdefghij", "klmnopqrst", "uvwxyz0123", "456789"]
var on := false; var show_ := 0; var power := 0.0; var glow := Color("ffb060"); var _t := 0.0; var _m: MeshInstance3D; var _mat: ShaderMaterial
var tube := Tube.new(); var holder: Player; var dot := Vector2(0.5, 0.5); var _sent := 0.0; var _alone := 0.0; var _word := ""; var _roll := 0.0; var _pic: ImageTexture

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; _m = MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(W, H); _m.mesh = q; _m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _mat = ShaderMaterial.new(); _mat.shader = preload("res://shaders/telly.gdshader"); _mat.set_shader_parameter("noise_tex", G.noise_tex); _m.material_override = _mat; add_child(_m); _look()
	add_child(tube); tube.lost.connect(_lost)
func web() -> bool: return on and show_ == 4
func turn(to: int) -> void:
	if to != 4 and tube.state != Tube.OFF: tube.stop()
	if to != 4: holder = null
	on = to >= 0; if on: show_ = to; G.sfx.play("clink", global_position, -14.0, 1.6 if on else 1.1); _look()
func _look() -> void: _mat.set_shader_parameter("show", -1 if not on else (3 if show_ == 4 and tube.frames == 0 else show_))
## Off to the real website. `by` holds the remote.
func surf(to: String, by: Player) -> void:
	if not tube.go(to): G.ui.toast("The TV needs a browser for that: Edge or Chrome on this PC.", 5.0, true); return
	turn(4); take(by); if tube.state != Tube.ON: G.ui.toast("The TV is looking for its programme. One moment.", 5.0, true)
func _lost(why: String) -> void: turn(-1); for p in G.players: if House.here(p): G.turn(p, func() -> void: G.ui.toast(why + " The TV is off.", 4.0, true))
func _process(dt: float) -> void:
	_t += dt; power = move_toward(power, 1.0 if on else 0.0, dt * 3.0); _mat.set_shader_parameter("power", power); if holder and (not is_instance_valid(holder) or not holder in G.players or not House.here(holder)): holder = null
	_mat.set_shader_parameter("dot_", Vector3(dot.x, dot.y, 1.0 if holder and web() else 0.0)); if not on: return
	if show_ == 4:
		if tube.pic != _pic: _pic = tube.pic; _mat.set_shader_parameter("pic", _pic); _look()
		glow = tube.glow if tube.frames > 0 else Color("9fb4e8"); _alone = 0.0 if G.players.any(func(p: Player) -> bool: return House.room(p) == 1) else _alone + dt; tube.rest(_alone > 1.5 and not tube.music()); return      # music goes on while you are out in the snow
	var c: Color = [Color("ff9040"), Color("3f8fd0"), Color("5a6fb8"), Color("9fb4e8")][show_]; glow = c * (1.0 + 0.12 * sin(_t * [9.0, 0.7, 1.3, 0.5][show_]) + 0.08 * sin(_t * [15.7, 1.9, 4.1, 0.9][show_]))

# ---------------------------------------------------------------- the remote control
func take(p: Player) -> void:
	holder = p; dot = Vector2(0.5, 0.5); p.let_go(); var m := _mouse(p)
	G.turn(p, func() -> void: G.ui.toast(("Move the mouse and click. %s goes back, %s puts the remote down." % [Keys.mid("crouch", p), Keys.mid("menu", p)]) if m else ("%s moves the pointer, %s presses, %s goes back. %s puts the remote down." % [Friends._cap(Keys.walk(p)), Keys.mid("jump", p), Keys.mid("crouch", p), Keys.of("menu", p)]), 7.0, true))
func drop() -> void: if holder: holder.let_go(); holder = null
static func _mouse(p: Player) -> bool: return p.dev == Player.KEYS or p.dev == Player.ANY and not G.main.using_pad
func nudge(by: Vector2) -> void: dot = (dot + by).clamp(Vector2(0.004, 0.006), Vector2(0.996, 0.994)); _point()
func roll(by: float) -> void: tube.wheel(dot, by)
func _point() -> void: if _t - _sent > 0.03: _sent = _t; tube.point(dot)
## What the holder's buttons do. They sit where they sat; only their thumbs are busy.
func hands(p: Player, dt: float, mv: Vector2, eye: Vector2) -> void:
	if mv.length() > 0.12: nudge(mv * mv.length() * Vector2(0.62, 1.0) * dt * (1.6 if p.on("run") else 0.9))
	if absf(eye.y) > 0.25: _roll += dt; if _roll > 0.05: _roll = 0.0; tube.wheel(dot, eye.y * 95.0)
	var m := _mouse(p); if p.hit("jump") or m and p.hit("throw"): tube.point(dot); tube.press(dot); G.sfx.ui("click", -12.0, 1.2)
	if p.hit("crouch"): tube.back()
	if p.tap("interact"): tube.play()
	if p.tap("roll"): G.main.hold(p, search)
	if p.hit("pack") if m else p.hit("throw"): tube.key("f")
	if not m and p.hit("pack"): tube.hush()
	if p.hit("wall"): tube.skip(true)
	elif p.hit("run") and not m and mv.length() < 0.2: tube.skip(false)
## Where to look from, so that the screen fills your part of the television in front of you.
func seat(p: Player) -> Array:
	var a: Vector2 = G.split.panes[p.seat].size if G.split.on and p.seat < G.split.panes.size() else p.get_viewport().get_visible_rect().size; var asp := a.x / maxf(1.0, a.y); var f := 46.0; var real := Split.fov_for(f, asp) if G.split.on else f; var k := tan(deg_to_rad(real) / 2.0)
	var d := maxf(H / 2.0 / k / 0.87, W / 2.0 / (k * asp)) * 1.04; var down := minf(d * k * 0.97 - H / 2.0, H * 0.10)      # room below the picture for the two buttons: a player's own controls are along its bottom edge
	return [Transform3D(Basis(Vector3.UP, PI / 2), global_position + Vector3(d, -down, 0)), f]

## One button, whether you stand in front of it or sit on the couch.
func offer(p: Player) -> Array:
	if holder == p: return ["interact", "Play or pause", Callable(), "roll", "Search", Callable()]
	if web(): return ["interact", "Take the remote", take.bind(p), "roll", "Another channel", G.main.hold.bind(p, page)]
	return ["interact", "The TV" if on else "Turn on the TV", G.main.hold.bind(p, page)]
func page() -> void:
	var ui := G.ui; var who := G.player; var v := ui._open("telly", Control.PRESET_CENTER, Vector2.ZERO, 640); v.add_theme_constant_override("separation", 9); v.add_child(ui.label("What's on?", 30, UI.ROSE, 700)); var first: Button; var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 14); g.add_theme_constant_override("v_separation", 8); v.add_child(g)
	for q: Array in WEB + OWN:
		var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 0); c.size_flags_horizontal = Control.SIZE_EXPAND_FILL; g.add_child(c); var i := OWN.find(q); var here := on and (show_ == i if i >= 0 else show_ == 4 and tube._want.begins_with(q[1]))
		var b := ui.button(q[0], (func() -> void: turn(i); G.main.resume()) if i >= 0 else (func() -> void: G.main.resume(); surf(q[1], who)), here, 20); c.add_child(b); c.add_child(ui.label(q[1] if i >= 0 else q[2], 15, UI.MUTE.darkened(0.15), 500)); if first == null or here: first = b
	if web() and tube.state == Tube.ON: v.add_child(ui.button("Sign in, with the keyboard", func() -> void: G.main.resume(); sign_in(), false, 20)); var l := ui.label("The browser comes to the front for that. Your password stays there, the game never sees it.", 15, UI.MUTE.darkened(0.15), 500); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	if on: v.add_child(ui.button("Turn it off", func() -> void: turn(-1); G.main.resume()))
	v.add_child(ui.button("Back", G.main.resume, true)); ui._back = G.main.resume; ui._focus(first)
func sign_in() -> void: holder = null; tube.step_out()
func search() -> void: _word = ""; _search()
func _go(what: String) -> void:
	if what.strip_edges() == "": return
	var l: Array = G.cfg.tv_asked; l.erase(what); l.push_front(what); G.cfg.tv_asked = l.slice(0, 4); G.main.save_cfg(); tube.look_for(what); G.main.resume()
func _search(at := "a") -> void:
	var ui := G.ui; var who := G.player; var v := ui._open("tvsearch", Control.PRESET_CENTER, Vector2.ZERO, 640); v.add_theme_constant_override("separation", 8); v.add_child(ui.label("What shall we listen to?" if tube.music() else "What shall we watch?", 28, UI.ROSE, 700)); ui._back = G.main.resume
	var box := LineEdit.new(); box.text = _word; box.placeholder_text = "..."; box.max_length = 60; box.add_theme_font_size_override("font_size", 24); box.add_theme_color_override("font_color", UI.INK); box.custom_minimum_size.y = 44; box.text_submitted.connect(_go); box.text_changed.connect(func(s: String) -> void: _word = s); v.add_child(box); var stay: Control
	if _mouse(who): stay = box; box.caret_column = _word.length()
	else:
		box.editable = false; box.focus_mode = Control.FOCUS_NONE; var g := GridContainer.new(); g.columns = 10; g.add_theme_constant_override("h_separation", 6); g.add_theme_constant_override("v_separation", 6); v.add_child(g)
		for c: String in "".join(KEYS): var b := ui.button(c, func() -> void: _word += c; _search(c), false, 19); b.custom_minimum_size = Vector2(56, 38); g.add_child(b); if c == at: stay = b
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); v.add_child(h)
		for q: Array in [["Space", " "], ["Delete", ""]]: var b := ui.button(q[0], func() -> void: _word = _word + " " if q[1] == " " else _word.left(-1); _search(q[0]), false, 19); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b); if q[0] == at: stay = b
	var asked: Array = G.cfg.tv_asked; var quick := GridContainer.new(); quick.columns = 2; quick.add_theme_constant_override("h_separation", 10); quick.add_theme_constant_override("v_separation", 6); v.add_child(quick)
	for s: String in (asked + IDEAS).slice(0, 4): var b := ui.button(s, _go.bind(s), false, 17); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; b.clip_text = true; quick.add_child(b)
	v.add_child(ui.button("Look for it", func() -> void: _go(_word), true)); v.add_child(ui.button("Back", G.main.resume, false, 18)); ui._focus(stay); if _mouse(who): box.grab_focus.call_deferred()
