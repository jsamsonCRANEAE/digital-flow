class_name Kid
extends Node3D
## A bundled-up child: body, movement, footprints and all the hand-animated poses.
## Player and Npc only decide what to do; everything they can do lives here.

const WALK := 3.3
const RUN := 5.6
const VX := 0.025                # one body voxel, in metres
var kname := "Kid"
var team := 0
var look := {}
var size := 1.0
# intent
var wish := Vector3.ZERO
var run := false
var crouch := false
var face := NAN                  # yaw to face regardless of walking direction
var look_at_p := Vector3.INF
# state
var mode := "free"               # free, sit, sled, angel, roll
var vel := Vector3.ZERO
var vy := 0.0
var grounded := true
var yaw := 0.0
var ammo := 3
var pack_t := -1.0
var charge := -1.0
var stun := 0.0
var safe := 0.0
var plop := 0.0
var mug := 0.0                   # seconds of cocoa left in hand
var warm := 0.0                  # cocoa glow: quicker hands
var wave := 0.0
var cheer := 0.0
var in_fight := false
var skating := false
# rig
var body: Node3D; var head: Node3D; var arm_l: Node3D; var arm_r: Node3D; var leg_l: Node3D; var leg_r: Node3D
var eyes: MeshInstance3D; var cap: MeshInstance3D; var ball_mi: MeshInstance3D; var mug_mi: MeshInstance3D; var tail1: Node3D; var tail2: Node3D
var ring: MeshInstance3D; var mat: ShaderMaterial; var scarf_mat: ShaderMaterial
var P := {"al": 0.0, "alz": 0.0, "ar": 0.0, "arz": 0.0, "ll": 0.0, "lr": 0.0, "y": 0.0, "bx": 0.0, "bz": 0.0, "hx": 0.0, "hy": 0.0, "hz": 0.0}
var _phase := 0.0; var _stride := 0.0; var _foot := 1; var _throw := 1.0; var _wob := 0.0; var _wobv := 0.0; var _blink := 2.0; var _breath := 1.0
var lift := 0.0; var _t := randf() * 10.0; var _squash := 0.0; var _sqv := 0.0; var _tail := Vector2.ZERO; var _capv := 0.0; var _sip := 0.0; var _air := 0.0

const SKINS := [Color("f6d3b8"), Color("e8b48f"), Color("c98d66"), Color("8f5d42"), Color("f9dcc6")]

func dress(d: Dictionary) -> void:
	look = d
	if body: body.queue_free()
	mat = G.soft(0.9); scarf_mat = G.soft(0.9)
	scarf_mat.set_shader_parameter("tint", d.scarf)
	body = Node3D.new(); add_child(body)
	var coat: Color = d.coat; var skin: Color = SKINS[d.skin]; var hair: Color = d.hair; var dark := Color("40332f")
	# coat: a soft bell with a fluffy hem and toggles
	var t := MK.new()
	t.lathe([Vector2(0.001, 0.29), Vector2(0.20, 0.29), Vector2(0.245, 0.31), Vector2(0.243, 0.40), Vector2(0.222, 0.52), Vector2(0.195, 0.64), Vector2(0.155, 0.73), Vector2(0.09, 0.78), Vector2(0.001, 0.79)], Transform3D(Basis.from_scale(Vector3(1.05, 1, 0.94)), Vector3.ZERO), coat, 22)
	t.torus(Vector3(0, 0.315, 0), 0.222, 0.042, Color("f3ead9"), 22, 7, 0, 0, Vector3.ZERO, Vector3(1.05, 0.9, 0.94))
	for k in 3: t.cyl(Vector3(-0.035, 0.44 + k * 0.095, -0.222 + k * 0.012), Vector3(0.035, 0.44 + k * 0.095, -0.222 + k * 0.012), 0.014, 0.014, Color("f1dfb8"), 7)
	for s: float in [-1.0, 1.0]: t.box(Transform3D(Basis(Vector3.UP, -s * 0.45), Vector3(s * 0.12, 0.42, -0.202)), Vector3(0.05, 0.04, 0.014), 0.012, coat.darkened(0.14))
	body.add_child(t.cubes(VX, mat))
	# scarf on its own so teams can recolour it
	var sc := MK.new()
	sc.torus(Vector3(0, 0.755, 0), 0.135, 0.062, Color.WHITE, 20, 8, 0, 0, Vector3(0.10, 0, 0.05), Vector3(1.08, 0.95, 1.0))
	sc.torus(Vector3(0, 0.80, 0), 0.12, 0.05, Color(0.93, 0.93, 0.93), 20, 8, 0, 0, Vector3(-0.06, 0, -0.06))
	body.add_child(sc.cubes(VX, scarf_mat))
	tail1 = Node3D.new(); tail1.position = Vector3(-0.09, 0.76, 0.15); body.add_child(tail1)
	tail1.add_child(MK.new().box(Transform3D(Basis(), Vector3(0, -0.11, 0)), Vector3(0.052, 0.125, 0.018), 0.017, Color.WHITE).cubes(VX, scarf_mat))
	tail2 = Node3D.new(); tail2.position = Vector3(0, -0.215, 0); tail1.add_child(tail2)
	var fr := MK.new().box(Transform3D(Basis(), Vector3(0, -0.09, 0)), Vector3(0.05, 0.10, 0.017), 0.016, Color(0.86, 0.86, 0.86))
	for k in 4: fr.cyl(Vector3(-0.036 + k * 0.024, -0.18, 0), Vector3(-0.036 + k * 0.024, -0.235, 0), 0.009, 0.007, Color.WHITE, 5)
	tail2.add_child(fr.cubes(VX, scarf_mat))
	# head
	head = Node3D.new(); head.position = Vector3(0, 0.99, 0); body.add_child(head)
	var h := MK.new(); var R := 0.232
	h.ball(Vector3.ZERO, Vector3(R * 1.07, R * 0.98, R), skin, 22)
	for s: float in [-1.0, 1.0]:
		h.ball(Vector3(s * 0.244, -0.02, 0.01), Vector3(0.03, 0.045, 0.035), skin.darkened(0.05), 8)
	# a face in a handful of pixels: cheeks, a button nose, a smile
	var blush := skin.lerp(Color("f0504f"), 0.45); var lip := Color("8a3a38")
	for x: int in [5, 6]: for y: int in [-3, -2]: _face(h, x, y, R, blush); _face(h, -x - 1, y, R, blush)
	for x: int in [-1, 0]: h.dot(Vector3i(x, -2, _surf(x, -2, R) - 1), VX, skin.lerp(Color("ee6a5e"), 0.35))
	for x: int in [-2, -1, 0, 1]: _face(h, x, -5, R, lip)
	_face(h, -3, -4, R, lip); _face(h, 2, -4, R, lip)
	_hair(h, d.hair_style, hair, R); _hat(h, d.hat, d.hat_col, R)
	head.add_child(h.cubes(VX, mat))
	var e := MK.new()
	for x: int in [3, 4]:
		for q in 6:
			var z := _surf(x, 0, R) - q / 3; var c := Color.WHITE if x == 4 and q % 3 == 2 else Color("2c2230")
			e.dot(Vector3i(x, q % 3 - 1, z), VX, c, 0.25 if c == Color.WHITE else 0.0); e.dot(Vector3i(-x - 1 if c != Color.WHITE else -4, q % 3 - 1, _surf(3, 0, R) - q / 3 if c == Color.WHITE else z), VX, c, 0.25 if c == Color.WHITE else 0.0)
	eyes = e.cubes(VX, mat, false); eyes.position = Vector3(0, 0, 0.6 * VX); head.add_child(eyes)
	cap = MK.new().ball(Vector3(0, 0.05, 0), Vector3(0.2, 0.09, 0.19), G.SNOW, 14).ball(Vector3(0.09, 0.0, -0.10), Vector3(0.09, 0.06, 0.08), G.SNOW, 10).ball(Vector3(-0.11, 0.01, 0.03), Vector3(0.1, 0.07, 0.1), G.SNOW, 10).cubes(VX, G.soft_mat)
	cap.position = Vector3(0, 0.24, 0); cap.visible = false; head.add_child(cap)
	# limbs
	var trim := Color("f3ead9")
	for s: float in [-1.0, 1.0]:
		var a := Node3D.new(); a.position = Vector3(s * 0.185, 0.69, 0); body.add_child(a)
		var am := MK.new().lathe([Vector2(0.001, -0.27), Vector2(0.066, -0.265), Vector2(0.076, -0.18), Vector2(0.07, -0.04), Vector2(0.05, 0.03), Vector2(0.001, 0.05)], Transform3D(), coat.darkened(0.03), 12)
		am.torus(Vector3(0, -0.262, 0), 0.056, 0.024, trim, 12, 6).ball(Vector3(0, -0.325, 0), Vector3(0.063, 0.072, 0.058), d.mitt, 12).ball(Vector3(-s * 0.052, -0.30, -0.02), Vector3(0.026, 0.04, 0.026), d.mitt, 8)
		a.add_child(am.cubes(VX, mat))
		var l := Node3D.new(); l.position = Vector3(s * 0.098, 0.34, 0); body.add_child(l)
		var lm := MK.new().cyl(Vector3(0, -0.2, 0), Vector3(0, 0.04, 0), 0.078, 0.088, d.pants, 11)
		lm.lathe([Vector2(0.001, -0.335), Vector2(0.075, -0.335), Vector2(0.085, -0.30), Vector2(0.083, -0.18), Vector2(0.092, -0.165), Vector2(0.092, -0.135), Vector2(0.07, -0.13)], Transform3D(), d.boots, 12).ball(Vector3(0, -0.29, -0.062), Vector3(0.075, 0.05, 0.092), d.boots, 12).torus(Vector3(0, -0.145, 0), 0.078, 0.022, trim, 12, 6)
		l.add_child(lm.cubes(VX, mat))
		if s < 0: arm_l = a; leg_l = l
		else: arm_r = a; leg_r = l
	ball_mi = MK.new().ball(Vector3.ZERO, Vector3.ONE * 0.085, G.SNOW, 12).cubes(VX, G.soft_mat); ball_mi.position = Vector3(0, -0.41, -0.02); ball_mi.visible = false; arm_r.add_child(ball_mi)
	var mm := MK.new(); World._mug(mm, Vector3(0, -0.06, 0), Color("e8c25a"), 1.0); mug_mi = mm.cubes(VX, mat); mug_mi.position = Vector3(-0.02, -0.38, -0.05); mug_mi.rotation.x = -1.35; mug_mi.visible = false; arm_r.add_child(mug_mi)
	if ring == null:
		ring = MK.new().torus(Vector3.ZERO, 0.42, 0.03, Color.WHITE, 28, 6, 0.9, 0, Vector3.ZERO, Vector3(1, 0.5, 1)).cubes(0.05, G.soft(0.0), false); ring.visible = false; add_child(ring)
	body.scale = Vector3.ONE * size

func _surf(x: int, y: int, R: float) -> int:   # which cube of the round head faces you at this pixel
	var px := (x + 0.5) * VX / (R * 1.07); var py := (y + 0.5) * VX / (R * 0.98)
	return floori((-R * sqrt(maxf(0.05, 1.0 - px * px - py * py)) + VX * 0.3) / VX)
func _face(h: MK, x: int, y: int, R: float, c: Color) -> void:
	for z in 2: h.dot(Vector3i(x, y, _surf(x, y, R) + z), VX, c)

func _hair(h: MK, style: int, c: Color, R: float) -> void:
	for k in 5: h.ball(Vector3((k - 2) * 0.062, 0.098 - absf(k - 2.0) * 0.008, -0.192 + absf(k - 2.0) * 0.022), Vector3(0.045, 0.038, 0.03), c, 8, 0, 0, Vector3(0, 0, (k - 2) * -0.35))
	h.ball(Vector3(0, 0.02, 0.055), Vector3(R * 1.03, R * 0.95, R * 0.88), c, 16)
	match style:
		1:
			for s: float in [-1.0, 1.0]: h.ball(Vector3(s * 0.235, -0.10, 0.07), Vector3(0.062, 0.095, 0.06), c, 10, 0, 0, Vector3(0, 0, s * 0.3)); h.torus(Vector3(s * 0.215, -0.03, 0.065), 0.03, 0.016, Color("f0c050"), 10, 6)
		2:
			for s: float in [-1.0, 1.0]: h.ball(Vector3(s * 0.20, -0.07, 0.075), Vector3(0.062, 0.13, 0.085), c, 12)
			h.ball(Vector3(0, -0.075, 0.12), Vector3(0.2, 0.15, 0.12), c, 12)
		3:
			for k in 5: h.ball(Vector3((k - 2) * 0.07, -0.12, 0.17 - absf(k - 2.0) * 0.02), Vector3(0.05, 0.05, 0.05), c, 8)

func _hat(h: MK, style: int, c: Color, R: float) -> void:
	var trim := Color("f6efe2")
	var dome := func(col: Color) -> void: h.lathe([Vector2(R * 1.13, 0.085), Vector2(R * 1.12, 0.14), Vector2(R * 0.98, 0.21), Vector2(R * 0.66, 0.268), Vector2(R * 0.3, 0.292), Vector2(0.001, 0.296)], Transform3D(), col, 22)
	var brim := func(col: Color) -> void: h.torus(Vector3(0, 0.105, 0), R * 1.06, 0.036, col, 24, 8, 0, 0, Vector3(0.06, 0, 0), Vector3(1.0, 1.25, 1.0))
	match style:
		0:
			dome.call(c); brim.call(trim)
			h.ball(Vector3(0, 0.335, 0), Vector3.ONE * 0.07, trim, 10)
			for k in 14:
				var a := k * 2.4; var y := 1.0 - 2.0 * (k + 0.5) / 14.0; var r := sqrt(1 - y * y)
				h.ball(Vector3(cos(a) * r, y, sin(a) * r) * 0.052 + Vector3(0, 0.335, 0), Vector3.ONE * 0.034, trim.darkened(0.04 * (k % 3)), 6)
		1:
			dome.call(c); brim.call(c.darkened(0.12))
			for s: float in [-1.0, 1.0]: h.ball(Vector3(s * 0.155, 0.27, 0), Vector3(0.075, 0.075, 0.045), c, 12); h.ball(Vector3(s * 0.155, 0.268, -0.03), Vector3(0.045, 0.045, 0.024), trim, 10)
		2:
			dome.call(c)
			h.box(Transform3D(Basis(Vector3.RIGHT, -0.25), Vector3(0, 0.165, -0.225)), Vector3(0.155, 0.075, 0.035), 0.033, trim)
			for s: float in [-1.0, 1.0]: h.box(Transform3D(Basis(Vector3.FORWARD, -s * 0.12), Vector3(s * 0.248, -0.005, 0.02)), Vector3(0.036, 0.125, 0.085), 0.034, trim); h.tube([Vector3(s * 0.25, -0.11, 0.02), Vector3(s * 0.235, -0.2, 0.0), Vector3(s * 0.24, -0.25, -0.01)], 0.009, c.darkened(0.2), 5)
			h.torus(Vector3(0, 0.10, 0.02), R * 1.06, 0.03, trim, 22, 7)
		3:
			brim.call(trim)
			h.lathe([Vector2(R * 1.1, 0.09), Vector2(R * 1.02, 0.18), Vector2(R * 0.74, 0.28), Vector2(R * 0.45, 0.37)], Transform3D(), c, 20)
			h.tube([Vector3(0, 0.33, 0), Vector3(0, 0.40, 0.02), Vector3(0.02, 0.455, 0.09), Vector3(0.04, 0.44, 0.17), Vector3(0.05, 0.38, 0.225)], 0.112, c, 14, 0, 0, 0.03); h.ball(Vector3(0.05, 0.345, 0.235), Vector3.ONE * 0.05, Color("f0c050"), 10)
		4:
			h.ball(Vector3(0, 0.06, 0.02), Vector3(R * 1.09, R * 0.96, R * 1.04), look.hair, 18)
			var arc := []
			for k in 13: var a := PI * k / 12.0; arc.append(Vector3(cos(a) * 0.262, sin(a) * 0.262 + 0.01, 0.0))
			h.tube(arc, 0.017, c.darkened(0.2), 7)
			for s: float in [-1.0, 1.0]: h.ball(Vector3(s * 0.258, 0.0, 0), Vector3(0.05, 0.085, 0.085), c, 12); h.ball(Vector3(s * 0.28, 0.0, 0), Vector3(0.045, 0.06, 0.06), c.lightened(0.15), 10)

func set_team(t: int, on: bool) -> void:
	team = t; in_fight = on; ring.visible = on
	var c := (G.WARM if t == 0 else G.COOL) if on else (look.scarf as Color)
	scarf_mat.set_shader_parameter("tint", c)
	(ring.mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("tint", G.WARM.lightened(0.25) if t == 0 else G.COOL.lightened(0.3))

func height_now() -> float: return (0.86 if crouch or mode == "sit" or mode == "sled" or plop > 0.0 or pack_t >= 0.0 else 1.28) * size if mode != "angel" else 0.35
func chest() -> Vector3: return position + Vector3.UP * height_now() * 0.58
func hand() -> Vector3: return position + Basis(Vector3.UP, yaw) * Vector3(0.27, (1.12 if not crouch else 0.92) * size, -0.12)
func can_act() -> bool: return stun <= 0.0 and plop <= 0.0 and mode == "free"
func max_ammo() -> int: return 6

# ---------------------------------------------------------------- actions
func start_pack() -> bool:
	if pack_t >= 0.0 or ammo >= max_ammo() or not can_act() or charge >= 0.0 or not grounded: return false
	pack_t = 0.0
	G.sfx.play("scoop", position, -4.0, randf_range(0.9, 1.1))
	G.fx.kick(position + G.fwd(yaw) * 0.35 + Vector3.UP * 0.1, Vector3.UP, 4, 0.14)
	G.trails.dab(position + G.fwd(yaw) * 0.45, 0.16, 0.5)
	return true

func throw_at(v: Vector3) -> void:
	if ammo <= 0: return
	ammo -= 1; charge = -1.0; _throw = 0.0
	G.balls.spawn(self, hand(), v)
	G.sfx.play("throw", hand(), -3.0, randf_range(0.9, 1.15))

func bonk(dir: Vector3, big := false) -> void:
	_wobv += 9.0 if not big else 13.0
	_sqv -= 4.0
	cap.visible = true; _capv = 1.0
	charge = -1.0; pack_t = -1.0; safe = 1.6; wave = 0.0; mug = 0.0
	vel += G.flat(dir).normalized() * 2.2
	if in_fight and self != G.player: plop = 1.15
	else: stun = 0.4

func hop() -> void:
	if grounded and mode == "free" and stun <= 0.0 and plop <= 0.0: vy = 4.7; grounded = false; _sqv += 3.0

func lie_down() -> void:
	if mode == "free" and grounded and can_act(): mode = "angel"; _air = 0.0; vel = Vector3.ZERO; G.sfx.play("hit1", position, -8.0, 0.8); G.fx.burst(position + Vector3.UP * 0.15, Vector3.UP, 0.8)
func get_up() -> void:
	if mode == "angel": G.trails.angel(position, yaw); _sqv += 4.0
	mode = "free"

# ---------------------------------------------------------------- simulation
func step(dt: float) -> void:
	_t += dt
	stun = maxf(0.0, stun - dt); safe = maxf(0.0, safe - dt); wave = maxf(0.0, wave - dt); cheer = maxf(0.0, cheer - dt); warm = maxf(0.0, warm - dt)
	if plop > 0.0: plop = maxf(0.0, plop - dt); if plop == 0.0: _sqv += 5.0
	if mug > 0.0: mug = maxf(0.0, mug - dt)
	if pack_t >= 0.0:
		pack_t += dt * (1.7 if warm > 0.0 else 1.0)
		if pack_t > 0.5:
			pack_t = -1.0; ammo = mini(ammo + 1, max_ammo()); G.sfx.play("pack", position, -5.0, randf_range(0.92, 1.12))
	if mode == "free" or mode == "roll": _walk(dt)
	elif mode == "angel":
		_air += dt
		if int(_air * 3.0) != int((_air - dt) * 3.0): G.fx.kick(position + Vector3(randf_range(-0.7, 0.7), 0.1, randf_range(-0.7, 0.7)), Vector3.ZERO, 2); G.sfx.play("step%d" % (randi() % 5), position, -9.0, 0.8)
	_animate(dt)

func _walk(dt: float) -> void:
	var ice := G.world.on_ice(position.x, position.z) and grounded
	skating = ice and vel.length() > 0.6
	var top := RUN if run and not crouch else WALK
	if crouch: top = 1.7
	if pack_t >= 0.0: top *= 0.35
	if charge >= 0.0: top = minf(top, WALK) * 0.8
	if mode == "roll": top = minf(top, WALK) * 0.82
	if warm > 0.0: top *= 1.07
	if ice: top *= 1.35
	if stun > 0.0 or plop > 0.0: top = 0.0
	var n := G.world.normal(position.x, position.z)
	var w := wish.limit_length(1.0)
	top *= clampf(1.0 + n.dot(w) * 0.9, 0.55, 1.2)
	var k := (1.5 if w.length() > 0.1 else 0.45) if ice else (11.0 if w.length() > 0.1 else 9.0)
	if not grounded: k *= 0.25
	var h := G.dampv(Vector3(vel.x, 0, vel.z), w * top, k, dt)
	vel = Vector3(h.x, 0, h.z)
	var p := position + vel * dt
	p.y = position.y
	for o in G.kids:
		if o == self or o.mode == "sled": continue
		var d := G.flat(p - o.position); var dl := d.length()
		if dl < 0.5 and dl > 0.001 and absf(p.y - o.position.y) < 1.0: p += d / dl * (0.5 - dl) * 0.5
	var q := G.world.push_out(p, 0.27 * size)
	if q.distance_to(p) > 0.001:                      # lose the speed that points into the wall
		var pn := G.flat(q - p).normalized(); var into := vel.dot(pn)
		if into < 0.0: vel -= pn * into
	p = q
	var g := G.world.ground(p.x, p.z)
	if grounded:
		if p.y - g > 0.5: grounded = false
		else: p.y = g if g > p.y else lerpf(p.y, g, 1.0 - exp(-24.0 * dt))
	if not grounded:
		vy -= 13.0 * dt; p.y += vy * dt
		if p.y <= g:
			p.y = g; grounded = true
			if vy < -2.5: _sqv -= 5.0; G.fx.kick(p, Vector3.ZERO, 6, 0.2); G.sfx.play("step%d" % (randi() % 5), p, -1.0, 0.8); G.trails.dab(p, 0.26, 0.5)
			vy = 0.0
	position = p
	var sp := Vector2(vel.x, vel.z).length()
	if not is_nan(face): yaw = G.damp_ang(yaw, face, 14.0, dt)
	elif sp > 0.35 and w.length() > 0.05: yaw = G.damp_ang(yaw, G.yaw_of(vel), 10.0, dt)
	if grounded and sp > 0.2:
		_phase += sp * dt * (3.9 if not ice else 1.3) / size
		_stride += sp * dt
		if ice:
			if _stride > 0.12: _stride = 0.0; G.trails.dab(position + Basis(Vector3.UP, yaw) * Vector3(0.09 * _foot, 0, 0), 0.045, 0.35); if randf() < 0.05: _foot = -_foot
		elif _stride > (0.62 if run else 0.46) * size:
			_stride = 0.0; _foot = -_foot
			G.trails.boot(position + Basis(Vector3.UP, yaw) * Vector3(0.10 * _foot * size, 0, 0), G.yaw_of(vel) if sp > 0.5 else yaw)
			G.sfx.play("step%d" % (randi() % 5), position, (-7.0 if self == G.player else -14.0) + (2.0 if run else 0.0), randf_range(0.88, 1.12))
			if run: G.fx.kick(position + Vector3.UP * 0.05, -vel * 0.4, 3, 0.15)

func _animate(dt: float) -> void:
	lift = G.damp(lift, G.world.lift(position) if grounded and mode != "sled" else 0.0, 16.0, dt)
	var sp := Vector2(vel.x, vel.z).length() if mode != "sit" else 0.0
	var ice := skating
	var amp := clampf(sp / 4.0, 0.0, 1.15) * (0.85 if not ice else 0.45)
	var s := sin(_phase)
	var T := {"al": -s * amp * 0.85, "alz": -0.16, "ar": s * amp * 0.85, "arz": 0.16, "ll": s * amp, "lr": -s * amp, "y": absf(cos(_phase)) * 0.035 * minf(1.0, sp / 2.0), "bx": -clampf(sp * 0.028, 0, 0.17), "bz": s * 0.05 * minf(1, sp / 2.0), "hx": 0.0, "hy": 0.0, "hz": 0.0}
	if sp < 0.3: T.y += sin(_t * 2.1) * 0.006; T.alz -= sin(_t * 2.1) * 0.02; T.arz += sin(_t * 2.1) * 0.02
	if ice: T.alz = -0.75; T.arz = 0.75; T.bx = -0.24; T.bz = s * 0.16
	var k := 16.0
	if crouch: T.y -= 0.17; T.bx -= 0.30; T.ll += 0.75; T.lr += 0.75; T.hx += 0.24
	if pack_t >= 0.0: T.y -= 0.15; T.bx = -0.52; T.ll += 0.6; T.lr += 0.35; T.al = 1.25 + sin(_t * 26) * 0.13; T.ar = 1.25 - sin(_t * 26) * 0.13; T.alz = 0.42; T.arz = -0.42; T.hx = 0.1
	if mode == "roll": T.al = 1.35 + s * 0.12; T.ar = 1.35 - s * 0.12; T.bx = -0.3; T.hx = 0.2; T.alz = 0.05; T.arz = -0.05
	if charge >= 0.0: T.ar = 2.65 + charge * 0.55; T.arz = 0.35; T.al = 1.25; T.alz = -0.15; T.bx = 0.10 + charge * 0.14; T.hx = -0.1; k = 20.0
	if _throw < 1.0:
		_throw = minf(1.0, _throw + dt * 3.4)
		T.ar = lerpf(3.4, 0.4, minf(1.0, _throw * 2.6)); T.al = -0.5; T.bx = -0.32 * sin(_throw * PI); k = 34.0
	if mug > 0.0:
		_sip = fposmod(_sip + dt, 4.2); var up := smoothstep(0.0, 0.5, _sip) * smoothstep(1.7, 1.2, _sip)
		T.ar = 1.35 + up * 0.62; T.arz = -0.35 - up * 0.2; T.hx = up * 0.16; T.al = 1.05; T.alz = 0.35
		if _sip < dt and mug > 1.0: G.sfx.play("sip", position, -8.0 if self == G.player else -16.0)
	if wave > 0.0: T.ar = 2.85; T.arz = 0.35 + sin(_t * 11.0) * 0.38; T.hz = 0.08
	if cheer > 0.0: T.al = 2.9; T.ar = 2.9; T.alz = -0.3 + sin(_t * 12) * 0.2; T.arz = 0.3 - sin(_t * 12) * 0.2; T.y += absf(sin(_t * 7.5)) * 0.16; T.ll = 0.2; T.lr = -0.2
	if not grounded: T.al = 1.6; T.ar = 1.6; T.alz = -0.9; T.arz = 0.9; T.ll = 0.5; T.lr = -0.3
	if mode == "sit" or mode == "sled" or plop > 0.0:
		T.y = 0.06 if mode == "sit" else -0.16; T.ll = 1.45; T.lr = 1.45; T.bx = 0.06; T.bz = sin(_t * 1.1) * 0.02
		if mode == "sled": T.y = -0.12; T.al = 1.1; T.ar = 1.1; T.alz = 0.1; T.arz = -0.1; T.bz = P.bz
		elif mug <= 0.0 and wave <= 0.0 and cheer <= 0.0: T.al = 0.75; T.ar = 0.75; T.alz = 0.25; T.arz = -0.25
		if plop > 0.0: T.y = -0.22; T.bx = 0.22; T.al = -0.6; T.ar = -0.6; T.alz = -0.5; T.arz = 0.5
	if mode == "angel": T = {"al": 0.0, "alz": -1.5 - sin(_air * 4.4) * 0.75, "ar": 0.0, "arz": 1.5 + sin(_air * 4.4) * 0.75, "ll": 0.0, "lr": 0.0, "y": 0.0, "bx": 0.0, "bz": 0.0, "hx": 0.0, "hy": 0.0, "hz": sin(_air * 2.2) * 0.1}
	if look_at_p != Vector3.INF and mode != "angel":
		var d := look_at_p - position
		T.hy = clampf(wrapf(G.yaw_of(d) - yaw, -PI, PI), -1.1, 1.1); T.hx += clampf((d.y - 1.0 * size) / maxf(1.0, G.flat(d).length()), -0.5, 0.6)
	for key: String in P: P[key] = G.damp(P[key], T[key], k, dt)
	# springs: squash and wobble
	_sqv += (-_squash * 190.0 - _sqv * 13.0) * dt; _squash = clampf(_squash + _sqv * dt, -0.35, 0.35)
	_wobv += (-_wob * 120.0 - _wobv * 7.0) * dt; _wob += _wobv * dt
	body.scale = Vector3(1.0 - _squash * 0.5, 1.0 + _squash, 1.0 - _squash * 0.5) * size
	if mode == "angel":
		body.rotation = Vector3(G.damp(body.rotation.x, PI / 2, 12.0, dt), yaw, 0); body.position = Vector3(0, G.damp(body.position.y, 0.16 + lift, 12.0, dt), 0) + Basis(Vector3.UP, yaw) * Vector3(0, 0, -0.55 * size)
		leg_l.rotation = Vector3(0, 0, -0.18 - 0.17 * sin(_air * 4.4)); leg_r.rotation = Vector3(0, 0, 0.18 + 0.17 * sin(_air * 4.4))
	else:
		body.rotation = Vector3(P.bx + _wob * 0.22, yaw, P.bz + _wob * 0.3); body.position = Vector3(0, P.y * size + lift, 0)
		leg_l.rotation = Vector3(P.ll, 0, 0); leg_r.rotation = Vector3(P.lr, 0, 0)
	arm_l.rotation = Vector3(P.al, 0, P.alz); arm_r.rotation = Vector3(P.ar, 0, P.arz)
	head.rotation = Vector3(P.hx, P.hy, P.hz - _wob * 0.25)
	# scarf tail lags behind
	var lag := Vector2(clampf(sp * 0.22 + maxf(0.0, -vy) * 0.1, 0.0, 1.35), sin(_t * 5.0 + sp) * 0.05 * (1.0 + sp))
	_tail = _tail.lerp(lag, 1.0 - exp(-7.0 * dt))
	tail1.rotation = Vector3(-_tail.x - 0.12, 0, _tail.y); tail2.rotation = Vector3(-_tail.x * 0.35 + sin(_t * 6.0) * 0.06 * (1 + sp * 0.5), 0, _tail.y * 1.5)
	# eyes
	_blink -= dt
	if _blink < 0.0: _blink = randf_range(1.6, 4.5)
	var shut := _blink < 0.11 or stun > 0.0 or plop > 0.3 or (mode == "angel") or (mug > 0.0 and _sip > 0.4 and _sip < 1.5)
	eyes.scale.y = G.damp(eyes.scale.y, 0.16 if shut else 1.0, 34.0, dt)
	if cap.visible:
		_capv -= dt * 0.28; cap.scale = Vector3.ONE * clampf(_capv * 1.6, 0.01, 1.0)
		if _capv <= 0.0: cap.visible = false
	ball_mi.visible = (charge >= 0.0 or pack_t > 0.12) and ammo + int(pack_t > 0.0) > 0 and mug <= 0.0
	ball_mi.scale = Vector3.ONE * (clampf(pack_t * 2.0, 0.2, 1.0) if pack_t >= 0.0 else 1.0 + maxf(charge, 0.0) * 0.25)
	mug_mi.visible = mug > 0.0
	if ring.visible: ring.position = Vector3(0, 0.06 + lift, 0)
	_breath -= dt
	if _breath < 0.0:
		_breath = randf_range(2.2, 3.4) / (1.0 + sp * 0.35)
		if G.cam and position.distance_to(G.cam.global_position) < 16.0 and mode != "angel":
			var m := head.global_position + Basis(Vector3.UP, yaw + P.hy) * Vector3(0, -0.06, -0.3)
			for i in 2: G.fx.emit(Fx.SMOKE, m, Basis(Vector3.UP, yaw + P.hy) * Vector3(0, 0.12, -0.45) + vel * 0.6, 1.1, 0.10, -0.1, 1.5, 0.28, Color(1, 1, 1, 0.34))
	if warm > 0.0 and randf() < dt * 1.6: G.fx.emit(Fx.SPARK, chest() + Fx.rnd(0.35), Vector3(0, 0.5, 0), 0.9, 0.06, 0.0, 0.5, 0.0, Color(1, 0.72, 0.35))
	if mug > 0.0 and randf() < dt * 5.0: G.fx.emit(Fx.SMOKE, mug_mi.global_position + Vector3.UP * 0.1, Vector3(0, 0.4, 0), 1.2, 0.07, -0.05, 0.6, 0.16, Color(1, 1, 1, 0.4))
