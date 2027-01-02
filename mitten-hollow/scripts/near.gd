class_name Near
extends Node3D
## Things right in front of the lens: snowy pine boughs that lean into the frame when you stop to look,
## and big soft flakes drifting past. The camera's focus is handled here too, since it is what blurs them.

const VS := 0.014
var want := 0.0; var show := 0.0; var boughs: Array[Node3D] = []; var focus: CameraAttributesPractical; var flakes: MultiMeshInstance3D
var _sway := Vector2.ZERO; var _last := Vector2.ZERO; var _t := 0.0; var _far := 60.0

static func bough(seed_: int, lights: bool) -> MK:
	var r := RandomNumberGenerator.new(); r.seed = seed_; var m := MK.new(); var pts := []
	for i in 9: var t := i / 8.0; pts.append(Vector3(t * 0.62, -0.20 * t * t + 0.03 * sin(t * 5.0), 0.03 * sin(t * 4.0 + seed_)))
	m.of(MK.WOOD).tube(pts, 0.016, Color("5a4032"), 6, 0, 0.8, 0.007).of(MK.NEEDLE)
	for i in range(1, 9):
		for s: float in [-1.0, 1.0]:
			var p: Vector3 = pts[i]; var l := lerpf(0.20, 0.085, i / 8.0) * r.randf_range(0.85, 1.15); var a := s * r.randf_range(0.65, 0.95); var d := Vector3(cos(a), sin(a) * 0.72 - 0.16, r.randf_range(-0.35, 0.35)).normalized()
			var g := Color("2b4d42").lightened(r.randf_range(0.0, 0.07)); var e := p + d * l; var x := d.cross(Vector3.FORWARD).normalized()
			m.box(Transform3D(Basis(d, x, d.cross(x)), p + d * l * 0.5), Vector3(l * 0.55, 0.017, 0.017), 0.010, g, 0, 0.0)
			if (i + int(s)) % 3 != 0: m.ball(p + d * l * 0.55 + Vector3(0, 0.020, 0), Vector3(l * 0.42, 0.013, 0.026), G.SNOW, 8)
			for k in 3: var q := p.lerp(e, 0.3 + k * 0.28); for z: float in [-1.0, 1.0]: m.box(Transform3D(Basis(d, x, d.cross(x)), q + x * z * 0.028 + d * 0.014), Vector3(0.026, 0.017, 0.012), 0.004, g.darkened(0.08 * k))
	if lights:
		for i in 3: m.of(MK.GLASS).ball(pts[2 + i * 2] - Vector3(0, 0.06, 0), Vector3(0.021, 0.028, 0.021), [Color("ffd36b"), Color("ff8f6b"), Color("8fc4ff")][i], 8, 1.5)
	return m

func setup() -> void:
	var mat := G.season.bough()
	for i in 3:
		var b := Node3D.new(); var mi := bough(4 + i * 3, i != 1).cubes(VS, mat, false); mi.scale.x = 1.0 if i != 1 else -1.0
		b.add_child(mi); add_child(b); boughs.append(b)
	focus = CameraAttributesPractical.new(); focus.dof_blur_near_enabled = true; focus.dof_blur_far_enabled = true; if G.rays.fancy: G.cam.attributes = focus
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; var q := QuadMesh.new(); q.size = Vector2.ONE; mm.mesh = q; mm.instance_count = 46
	for i in 46: mm.set_instance_transform(i, Transform3D()); mm.set_instance_custom_data(i, Color(randf(), randf(), randf(), randf()))
	var m: ShaderMaterial = G.world.flake_mat.duplicate(); G.world.flakes.append(m); m.set_shader_parameter("box", Vector3(5.0, 3.6, 5.0)); m.set_shader_parameter("close", 1.0); m.set_shader_parameter("amount", 1.0); m.render_priority = 4
	flakes = MultiMeshInstance3D.new(); flakes.multimesh = mm; flakes.material_override = m; flakes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; flakes.custom_aabb = AABB(Vector3(-300, -100, -300), Vector3(600, 300, 600)); add_child(flakes)
	process_priority = 60; top_level = true

func _process(dt: float) -> void:
	_t += dt; var cam := G.cam; var on: bool = G.cfg.lens and G.pace.level > 0
	if cam == null or not cam.is_inside_tree(): return
	var st: String = G.main.state; var p := G.player
	var indoors := (House.here(p) or Places.there(p)) and st != "title"; want = 0.0; if indoors or G.words.showing >= 0 or G.split.on or Bench.on: show = 0.0      # half a screen has no room for boughs
	if indoors or G.words.showing >= 0 or G.split.on or Bench.on: pass
	elif st == "title": pass      # the washing line hangs where the boughs would be
	elif G.cfg.calm: show = 0.0
	elif Chat.of(p) > 0.0: pass      # nothing hangs in front of somebody who is telling you something
	elif on and st == "play" and p.mode == "sit": want = smoothstep(1.5, 4.0, p.cozy)
	elif on and st == "play" and (G.main.photo or p.idle > 9.0) and p.mode == "free" and not p.in_fight and p.vel.length() < 0.2: want = 0.8
	show = G.damp(show, want, 2.2 if want > show else 5.0, dt)
	global_transform = cam.global_transform
	var e := cam.global_basis.get_euler(); var now := Vector2(e.y, e.x); var dv := Vector2(wrapf(now.x - _last.x, -PI, PI), now.y - _last.y); _last = now
	_sway = (_sway + dv.limit_length(0.2) * 0.55) * exp(-6.0 * dt)
	var vs := get_viewport().get_visible_rect().size; var hh := 0.8 * tan(deg_to_rad(cam.fov) * 0.5); var hw := hh * vs.x / maxf(vs.y, 1.0)
	for i in 3:
		var b := boughs[i]; b.visible = show > 0.01; if not b.visible: continue
		var side: float = [-1.0, 1.0, -1.0][i]; var away := (1.0 - show) * 0.6
		var home: Vector3 = [Vector3(-hw - 0.22, hh + 0.10, -0.80), Vector3(hw + 0.16, hh + 0.10, -0.84), Vector3(-hw - 0.42, hh - 0.22, -0.74)][i]
		if st == "title": home += [Vector3(-0.16, 0.10, 0), Vector3.ZERO, Vector3(-1.0, 0, 0)][i]     # leave room for the name and the buttons
		b.position = home + Vector3(side * away + _sway.x * 0.5, away * 0.5 - _sway.y * 0.5, 0)
		b.rotation = Vector3(0.1, 0.0, [-0.16, 0.20, 0.10][i] + sin(_t * (0.8 + i * 0.17) + i) * 0.022 + _sway.x * side * 0.5)
	flakes.visible = on and st in ["play", "title", "pause", "opening"] and not indoors
	# focus: never on you, always on what is nearer than you or far beyond
	var sharp := on and House.room(p) != 2; focus.dof_blur_near_enabled = sharp; focus.dof_blur_far_enabled = sharp      # on the train you look through a pane right in front of you
	var title := st == "title" and not Bench.on; var near := 1.5 if title else clampf(p.dist * 0.42, 0.3, 1.5)
	focus.dof_blur_near_distance = near; focus.dof_blur_near_transition = near * 0.7
	_far = G.damp(_far, 15.0 if title else (22.0 if p.mode == "sit" or G.main.photo else (30.0 if p.charge >= 0.0 else 48.0)), 2.0, dt)
	focus.dof_blur_far_distance = _far; focus.dof_blur_far_transition = _far * 1.3; focus.dof_blur_amount = 0.045 if title else 0.03
	if G.cook and G.cook.up(p): G.cook.sharp(p, focus); return      # the pan is sharp
	var c := Chat.of(p) if not title else 0.0      # a talk: your friend is sharp, what is behind them is not
	if c > 0.0: var g := Chat.gap(p); focus.dof_blur_far_distance = lerpf(_far, g + 1.3, c); focus.dof_blur_far_transition = lerpf(_far * 1.3, 5.0, c); focus.dof_blur_near_distance = lerpf(near, 0.9, c); focus.dof_blur_near_transition = focus.dof_blur_near_distance * 0.7; focus.dof_blur_amount = lerpf(0.03, 0.055, c)
