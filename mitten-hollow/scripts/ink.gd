class_name Ink
extends Node3D
## The hollow is lightly inked: hatching in the shade, a line round your friends. Ring the bell and the ink runs out across the
## snow; while a snowball fight lasts everything is drawn bolder, with impact stars, speed lines and a sound word or two.

const EVERYDAY := [0.0, 0.42, 0.85]; const FIGHT := [0.0, 1.0, 1.25]      # Off, Soft, Bold
const WORDS := ["POFF!", "FWUMP!", "PAFF!", "THWAP!", "BONK!", "FLOOMP!", "SPLAT!"]
const FRAME := 0.16              # the lines are redrawn about six times a second, like animation on fours
var fight := 0.0; var radius := 0.0; var centre := Vector2(World.ARENA.x, World.ARENA.y); var strain := 0.0
var _t := 0.0; var _n := 0; var stars: Array[Dictionary] = []; var words: Array[Dictionary] = []; var _streaks: Array[MeshInstance3D] = []; var _lines: ColorRect; var _lines_mat: ShaderMaterial; var _next := 0; var _said := -1

static var _hull: ShaderMaterial
## Everything that may carry an ink line shares this second pass.
static func hull() -> ShaderMaterial:
	if _hull == null: _hull = ShaderMaterial.new(); _hull.shader = preload("res://shaders/hull.gdshader")
	return _hull

func setup() -> void:
	for i in 5:
		var m := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2.ONE; m.mesh = q; var mt := ShaderMaterial.new(); mt.shader = preload("res://shaders/impact.gdshader"); mt.render_priority = 3; m.material_override = mt
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.visible = false; add_child(m); stars.append({"n": m, "m": mt, "t": 9.0})
		var l := Label3D.new(); l.font = G.ui.font(900); l.font_size = 120; l.outline_size = 34; l.outline_modulate = Color("241f3d"); l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.no_depth_test = true; l.render_priority = 5; l.outline_render_priority = 4; l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		l.pixel_size = 0.0036; l.visible = false; add_child(l); words.append({"n": l, "t": 9.0, "p": Vector3.ZERO, "k": 1.0})
	var im := ImmediateMesh.new(); im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)      # two crossed strips, one metre long, trailing behind the ball
	for ax: Vector3 in [Vector3.RIGHT, Vector3.UP]:
		for q: Array in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]: im.surface_set_uv(Vector2(q[0], q[1])); im.surface_add_vertex(ax * (q[1] - 0.5) * 0.24 + Vector3(0, 0, q[0]))
	im.surface_end(); var sm := ShaderMaterial.new(); sm.shader = preload("res://shaders/streak.gdshader"); sm.render_priority = 2
	for i in 14: var m := MeshInstance3D.new(); m.mesh = im; m.material_override = sm; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.visible = false; m.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; add_child(m); _streaks.append(m)
	_lines = ColorRect.new(); _lines.set_anchors_preset(Control.PRESET_FULL_RECT); _lines.mouse_filter = Control.MOUSE_FILTER_IGNORE; _lines_mat = ShaderMaterial.new(); _lines_mat.shader = preload("res://shaders/focus.gdshader"); _lines.material = _lines_mat; _lines.visible = false
	G.ui.root.add_child(_lines); G.ui.root.move_child(_lines, 0)

func level() -> int: return clampi(int(G.cfg.ink), 0, 2)
func bold() -> bool: return level() > 0 and fight > 0.35

## A snowball landed on someone.
func hit(p: Vector3, dir: Vector3, team: int, big: bool, word := "") -> void:
	if not bold() or G.eye_far(p) > 30.0: return
	var eye: Camera3D = G.eyes()[0]
	for c in G.eyes(): if c.global_position.distance_to(p) < eye.global_position.distance_to(p): eye = c
	var far := p.distance_to(eye.global_position); var near := clampf(far / 7.0, 0.55, 1.6); var tone := Color("ffd9cf") if team == 0 else Color("cfe0ff")
	var s: Dictionary = stars[_next % stars.size()]; s.t = 0.0; s.n.position = p - dir * 0.12 + (eye.global_position - p).normalized() * 0.3; s.n.scale = Vector3.ONE * (1.35 if big else 1.0) * near; s.m.set_shader_parameter("seed", randf()); s.m.set_shader_parameter("tone", tone); s.n.visible = true
	if far > 2.2:
		var w: Dictionary = words[_next % words.size()]; var i := randi() % WORDS.size(); if i == _said: i = (i + 1) % WORDS.size()
		_said = i; w.t = 0.0; w.p = p + Vector3.UP * 0.55 + eye.global_basis.x * randf_range(0.25, 0.5) * (1 if randf() < 0.5 else -1); w.k = near * randf_range(0.9, 1.1); w.n.text = WORDS[i] if word == "" else word; w.n.modulate = Color("ff9a86") if team == 0 else Color("9cc4ff"); w.n.visible = true
	_next += 1

func _physics_process(_dt: float) -> void: # speed lines ride along with the snowballs
	var on: bool = bold() and not G.cfg.calm; var i := 0
	if on:
		for b in G.balls.live:
			if i >= _streaks.size(): break
			var m := _streaks[i]; var sp := b.v.length(); if sp < 6.0 or b.age < 0.05: continue
			var z := -b.v / sp; var x := Vector3.UP.cross(z).normalized(); var ln := minf(sp * 0.075, b.age * sp)
			m.transform = Transform3D(Basis(x, z.cross(x), z * ln), b.p + z * 0.06)
			if not m.has_meta("ball") or m.get_meta("ball") != b: m.set_meta("ball", b); m.reset_physics_interpolation()
			m.visible = true; i += 1
	for j in range(i, _streaks.size()): _streaks[j].visible = false; _streaks[j].set_meta("ball", null)

## How hard one player is going at it: a full wind-up in a fight, or a fast run on the sled.
func rush(p: Player) -> float:
	if G.cfg.calm or level() == 0 or G.main.state != "play" or G.main.photo: return 0.0
	return maxf(smoothstep(0.55, 1.0, p.charge) * 0.8 * fight, smoothstep(8.5, 14.0, p.vel.length()) * 0.75 if p.mode in ["sled", "glide"] else 0.0)

func _process(dt: float) -> void:
	if not get_tree().paused: _t += dt
	_n = int(_t / FRAME) % 64
	var on := G.fight.state in ["count", "play", "end"] and G.main.state != "title"; var lv := level()
	if on and fight <= 0.0: radius = 0.0; centre = Vector2(G.world.bell.position.x, G.world.bell.position.z)
	fight = move_toward(fight, 1.0 if on else 0.0, dt / (0.4 if on else 3.0)); radius = minf(radius + dt * (10.0 + radius * 1.1), 200.0) if on else radius
	Rays.put("g_ink", Vector4(EVERYDAY[lv], lerpf(EVERYDAY[lv], FIGHT[lv], smoothstep(0.0, 1.0, fight)), _n if on and not G.cfg.calm else 0, 0)); Rays.put("g_inkring", Vector4(centre.x, centre.y, radius, 0))
	for s in stars:
		if s.t < 0.36: s.t += dt; s.m.set_shader_parameter("age", s.t / 0.36); if s.t >= 0.36: s.n.visible = false
	for w in words:
		if w.t < 0.8:
			w.t += dt; var u: float = w.t / 0.8; var pop := lerpf(1.7, 1.0, 1.0 - pow(1.0 - minf(u * 5.0, 1.0), 3.0)) if u < 0.2 else 1.0
			w.n.position = w.p + Vector3.UP * 0.35 * sqrt(u); w.n.scale = Vector3.ONE * w.k * pop; w.n.modulate.a = smoothstep(1.0, 0.72, u); w.n.outline_modulate.a = w.n.modulate.a; if u >= 1.0: w.n.visible = false
	# focus lines: a full wind-up in a fight, or a fast run on the sled
	var want := 0.0 if G.split.on else rush(G.player)
	strain = G.damp(strain, want, 9.0, minf(dt, 0.05)); _lines.visible = strain > 0.02
	if _lines.visible: _lines_mat.set_shader_parameter("amount", strain); _lines_mat.set_shader_parameter("frame", float(_n)); _lines_mat.set_shader_parameter("size", _lines.size)
