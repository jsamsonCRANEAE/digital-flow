class_name Sleigh
extends Node3D
## A red sleigh, and four reindeer who know the way. Moves along a curve; who drives, who sits in it and where it goes is up to visit.gd.

const TEAM := [["Thimble", "Sneezes when it is happy. It is sneezing now."], ["Nutmeg", "Knows every chimney by its smell."], ["Bilberry", "Carries the lantern, and takes that very seriously."], ["Noodle", "Has never once looked where it was going."]]
const SEATS := [Vector3(-0.31, 0.50, 0.30), Vector3(0.31, 0.50, 0.30), Vector3(-0.31, 0.66, 0.86), Vector3(0.31, 0.66, 0.86)]; const DRIVER := Vector3(-0.24, 0.50, -0.34); const DOG := Vector3(0.30, 0.52, -0.36); const SACK := Vector3(0, 0.62, 1.30)
const RED := Color("b8332f"); const GOLD := Color("f0c050"); const CREAM := Color("fff3df")

## One of the four. It borrows the unicorn's way of walking, and would like you not to mention it.
class Deer extends Node3D:
	const COAT := Color("8d654a"); const DARK := Color("604434"); const RUFF := Color("efe3cf"); const HORN := Color("d8c49c")
	var body := Node3D.new(); var neck := Node3D.new(); var head := Node3D.new(); var tail := Node3D.new(); var eyes := Node3D.new(); var legs: Array[Node3D] = []; var ears: Array[Node3D] = []
	var kname := ""; var pet := 0.0; var yaw := 0.0; var look := Vector2.ZERO; var sp := 0.0; var up := 0.0; var pitch := 0.0; var bank := 0.0
	var _pose := Moves.Pose.new(Moves.UNI); var W := {}; var _shot: Moves.Clip; var _shot_t := 0.0; var _t := randf() * 9.0; var _ph := randf(); var _wink := randf() * 4.0; var _look := Vector2.ZERO; var _todo := randf_range(3.0, 9.0); var _nib := 0.0; var _beat := [true, true, true, true]
	func make(i: int, lantern: bool) -> Deer:
		kname = TEAM[i][0]; var m := G.lined(1.0); var v := 0.03; var c := [COAT, COAT.lightened(0.07), COAT.darkened(0.08), COAT.lightened(0.03)][i] as Color
		add_child(body)
		body.add_child(MK.new().of(MK.FUR).ball(Vector3(0, 0.575, 0.01), Vector3(0.175, 0.175, 0.33), c, 18).ball(Vector3(0, 0.60, -0.20), Vector3(0.172, 0.190, 0.170), c, 16).ball(Vector3(0, 0.595, 0.21), Vector3(0.182, 0.185, 0.180), c.darkened(0.06), 16).ball(Vector3(0, 0.49, 0.02), Vector3(0.14, 0.12, 0.27), RUFF, 14).ball(Vector3(0, 0.55, -0.315), Vector3(0.125, 0.150, 0.085), RUFF, 13).ball(Vector3(0, 0.62, 0.375), Vector3(0.085, 0.095, 0.035), RUFF, 9)
			.of(MK.KNIT).torus(Vector3(0, 0.585, -0.10), 0.196, 0.026, RED, 26, 6, 0, 0, Vector3(PI / 2, 0, 0)).lathe([Vector2(0.192, -0.11), Vector2(0.200, 0.0), Vector2(0.192, 0.11)], Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(0, 0.590, 0.09)), RED.darkened(0.08), 24).torus(Vector3(0, 0.590, 0.205), 0.196, 0.014, GOLD, 24, 6, 0, 0, Vector3(PI / 2, 0, 0))
			.of(MK.BRASS).ball(Vector3(0.200, 0.60, -0.10), Vector3.ONE * 0.032, GOLD, 8, 0.12).ball(Vector3(-0.200, 0.60, -0.10), Vector3.ONE * 0.032, GOLD, 8, 0.12).ball(Vector3(0.150, 0.735, -0.10), Vector3.ONE * 0.028, GOLD, 8, 0.12).ball(Vector3(-0.150, 0.735, -0.10), Vector3.ONE * 0.028, GOLD, 8, 0.12).cubes(v, m, true, true))
		neck.position = Vector3(0, 0.68, -0.27); body.add_child(neck)
		var n := MK.new().of(MK.FUR).tube([Vector3(0, -0.05, 0.02), Vector3(0, 0.11, -0.07), Vector3(0, 0.27, -0.14)], 0.118, c, 14, 0, 0, 0.088)
		for k in 6: n.ball(Vector3(0.040 * (1 if k % 2 else -1), lerpf(-0.10, 0.19, k / 5.0), lerpf(-0.075, -0.185, k / 5.0)), Vector3(0.082, 0.070, 0.060), RUFF, 9)
		n.of(MK.KNIT).torus(Vector3(0, 0.055, -0.045), 0.128, 0.024, RED, 20, 6, 0, 0, Vector3(-0.42, 0, 0)).of(MK.BRASS).ball(Vector3(0, -0.005, -0.195), Vector3(0.042, 0.044, 0.042), GOLD, 9, 0.15)
		neck.add_child(n.cubes(v, m, true, true)); head.position = Vector3(0, 0.31, -0.15); neck.add_child(head)
		var h := MK.new().of(MK.FUR).ball(Vector3(0, 0.030, -0.040), Vector3(0.112, 0.108, 0.135), c, 16).cyl(Vector3(0, 0.010, -0.10), Vector3(0, -0.050, -0.265), 0.088, 0.066, c, 13).ball(Vector3(0, -0.052, -0.262), Vector3(0.074, 0.060, 0.058), RUFF, 12).of(MK.LEATHER).ball(Vector3(0, -0.030, -0.315), Vector3(0.036, 0.026, 0.018), Color("3a2a2c"), 8)
		h.of(MK.WOOD)
		for s: float in [-1.0, 1.0]: # antlers: a beam that sweeps back and up again, and four tines
			var a := [Vector3(s * 0.045, 0.105, -0.01), Vector3(s * 0.135, 0.215, 0.095), Vector3(s * 0.205, 0.365, 0.110), Vector3(s * 0.190, 0.510, 0.020), Vector3(s * 0.130, 0.590, -0.065)]
			h.tube(a, 0.024, HORN, 7, 0, 0, 0.013).cyl(Vector3(s * 0.065, 0.135, 0.015), Vector3(s * 0.080, 0.215, -0.130), 0.017, 0.010, HORN, 6).cyl(Vector3(s * 0.195, 0.345, 0.110), Vector3(s * 0.265, 0.440, 0.165), 0.016, 0.010, HORN, 6).cyl(Vector3(s * 0.200, 0.440, 0.070), Vector3(s * 0.285, 0.545, 0.050), 0.016, 0.010, HORN, 6).cyl(Vector3(s * 0.180, 0.530, 0.0), Vector3(s * 0.215, 0.640, -0.015), 0.015, 0.009, HORN, 6)
		if lantern: # hung between them, so that everybody behind can see where they are going
			h.of(MK.IRON).cyl(Vector3(-0.185, 0.500, 0.02), Vector3(0.185, 0.500, 0.02), 0.010, 0.010, Color("4a3f44"), 5).cyl(Vector3(0, 0.500, 0.02), Vector3(0, 0.440, 0.02), 0.008, 0.008, Color("4a3f44"), 5).cyl(Vector3(0, 0.425, 0.02), Vector3(0, 0.445, 0.02), 0.052, 0.020, GOLD, 9).cyl(Vector3(0, 0.300, 0.02), Vector3(0, 0.318, 0.02), 0.050, 0.050, GOLD, 9).of(MK.GLASS).cyl(Vector3(0, 0.318, 0.02), Vector3(0, 0.425, 0.02), 0.044, 0.044, Color("ffd27a"), 9, 1.3)
		head.add_child(h.cubes(0.024, m, true, true)); eyes.position = Vector3(0, 0.040, -0.090); head.add_child(eyes); var e := MK.new()
		for s: float in [-1.0, 1.0]:
			e.of(MK.PLAIN).ball(Vector3(s * 0.102, 0, 0), Vector3(0.018, 0.040, 0.030), Color("2a1c1c"), 10).ball(Vector3(s * 0.117, 0.015, -0.010), Vector3(0.006, 0.012, 0.010), Color.WHITE, 6, 0.8)
			var q := Node3D.new(); q.position = Vector3(s * 0.085, 0.085, 0.025); head.add_child(q); ears.append(q)
			q.add_child(MK.new().of(MK.EAR).lathe([Vector2(0.022, -0.02), Vector2(0.034, 0.045), Vector2(0.018, 0.105), Vector2(0.001, 0.130)], Transform3D(Basis(Vector3.BACK, -s * 1.15) * Basis.from_scale(Vector3(1, 1, 0.55)), Vector3.ZERO), c, 10).cubes(0.022, m, true, true))
		eyes.add_child(e.cubes(0.013, m, false)); tail.position = Vector3(0, 0.66, 0.36); body.add_child(tail); tail.add_child(MK.new().of(MK.FUR).ball(Vector3(0, 0.0, 0.03), Vector3(0.050, 0.075, 0.045), RUFF, 9).cubes(v, m, true, true))
		for p: Vector3 in [Vector3(-0.100, 0.44, -0.235), Vector3(0.100, 0.44, -0.235), Vector3(-0.100, 0.44, 0.255), Vector3(0.100, 0.44, 0.255)]:
			var q := Node3D.new(); q.position = p; body.add_child(q); legs.append(q)
			q.add_child(MK.new().of(MK.FUR).cyl(Vector3(0, -0.36, 0), Vector3(0, 0.05, 0), 0.044, 0.080, DARK, 10).ball(Vector3(0, -0.345, 0), Vector3(0.062, 0.045, 0.064), RUFF, 9).of(MK.LEATHER).cyl(Vector3(0, -0.44, -0.006), Vector3(0, -0.375, 0), 0.066, 0.052, Color("33272a"), 10).cubes(0.025, m, true, true))
		return self
	func act_out(n: String) -> void: _shot = Moves.uni[n]; _shot_t = 0.0
	func _w(n: String, on: bool, secs: float, dt: float) -> float: var x := move_toward(W.get(n, 0.0) as float, 1.0 if on else 0.0, dt / secs); W[n] = x; return x * x * (3.0 - 2.0 * x)
	## `flying`: legs run on air. Standing about it nibbles, nods, and sneezes.
	func step(dt: float, flying: bool) -> void:
		var C := Moves.uni; var P := _pose; _t += dt; pet = maxf(0.0, pet - dt); _nib = maxf(0.0, _nib - dt); var still := sp < 0.15 and not flying
		if still: _todo -= dt; if _todo < 0.0: _todo = randf_range(4.0, 11.0); if randf() < 0.5: _nib = randf_range(2.5, 5.0) if pet <= 0.0 else 0.0
		if still and _shot == null and _nib <= 0.0 and randf() < dt * 0.10: act_out(["nod", "toss"].pick_random()); if randf() < 0.4: G.sfx.play("snort", global_position, -12.0, randf_range(1.15, 1.35))
		var go := smoothstep(0.08, 0.7, sp); var tr := smoothstep(1.6, 2.7, sp); var ga := smoothstep(4.0, 5.6, sp); if flying: go = 1.0; tr = 1.0; ga = 1.0
		var stride: float = lerpf(lerpf(C.walk.metres, C.trot.metres, tr), C.gallop.metres, ga); _ph += (sp if not flying else clampf(sp * 0.62, 3.6, 6.6)) * dt / stride; var u := fposmod(_ph, 1.0)
		P.mix(C.idle, _t / C.idle.secs); P.mix(C.walk, u, go); P.mix(C.trot, u, go * tr); P.mix(C.gallop, u, go * ga)
		P.mix(C.nibble, _t / C.nibble.secs, _w("nibble", _nib > 0.0 and still, 0.7, dt)); P.mix(C.petted, _t / C.petted.secs, _w("pet", pet > 0.0, 0.4, dt))
		if _shot != null: _shot_t += dt; P.mix(_shot, _shot_t / _shot.secs, smoothstep(0.0, 0.08, _shot_t) * smoothstep(_shot.secs, _shot.secs - 0.15, _shot_t) * (1.0 - tr if _shot.name != "rear" else 1.0)); if _shot_t >= _shot.secs: _shot = null
		var x := P.v; body.position = Vector3(0, x[Moves.DY], 0); body.scale = Vector3(1.0 - x[Moves.DSQ] * 0.5, 1.0 + x[Moves.DSQ], 1.0 - x[Moves.DSQ] * 0.5); body.rotation = Vector3(pitch + x[Moves.DBX], yaw + x[Moves.DBY], x[Moves.DBZ] + bank)
		for i in 4: legs[i].rotation.x = x[Moves.FL + i * 2]; legs[i].position.y = 0.44 + x[Moves.FLY + i * 2]
		_look = _look.lerp(look if _nib <= 0.0 else Vector2.ZERO, 1.0 - exp(-4.0 * dt)); neck.rotation = Vector3(x[Moves.NX], x[Moves.NY] + _look.x * 0.5, x[Moves.NZ]); head.rotation = Vector3(x[Moves.DHX] + _look.y, x[Moves.DHY] + _look.x * 0.45, x[Moves.DHZ]); head.position.y = 0.31 + x[Moves.DHYO]
		tail.rotation = Vector3(x[Moves.TX] * 0.4, 0, x[Moves.TZ]); ears[0].rotation.x = x[Moves.EL]; ears[1].rotation.x = x[Moves.ER]; _wink -= dt; if _wink < 0.0: _wink = randf_range(2.0, 5.5)
		eyes.scale.y = G.damp(eyes.scale.y, 0.14 if _wink < 0.12 or x[Moves.NB] > 0.5 else 1.0, 30.0, dt)
		if flying or sp < 0.35: _beat = [true, true, true, true]; return
		for i in 4: # on the ground it leaves prints and makes a noise, like anybody
			var on: bool = legs[i].position.y - 0.44 + (1.0 - cos(legs[i].rotation.x)) * 0.44 < 0.028
			if on and not _beat[i]: var at := position + Basis(Vector3.UP, yaw) * Vector3(legs[i].position.x, 0, legs[i].position.z); G.trails.dab(at, 0.08, 0.7); if randf() < 0.5: G.sfx.play("hoof%d" % (randi() % 3), at, -16.0, randf_range(0.95, 1.12))
			_beat[i] = on

# ---------------------------------------------------------------- the sleigh itself
var deer: Array[Deer] = []; var body := Node3D.new(); var sack: MeshInstance3D; var reins: Array[MeshInstance3D] = []
var path: Curve3D; var s := 0.0; var v := 0.0; var top := 8.0; var flying := false; var yaw := PI / 2; var pitch := 0.0; var bank := 0.0; var vel := Vector3.ZERO; var _bell := 0.0; var _was := Vector3.ZERO; var cols: Array = []
const AHEAD := [2.35, 2.35, 3.80, 3.80]; const WIDE := 0.43

static func make() -> Sleigh:
	var z := Sleigh.new(); z.name = "Sleigh"; z.add_child(z.body); var m := MK.new(); var dk := RED.darkened(0.18)
	# a curl in front, a high back, gold along every edge, and room for five and a sack
	m.of(MK.GLAZE).box(Transform3D(Basis(), Vector3(0, 0.36, 0.30)), Vector3(0.58, 0.05, 0.98), 0.03, dk)
	for q: float in [-1.0, 1.0]:
		m.box(Transform3D(Basis(), Vector3(q * 0.60, 0.56, 0.42)), Vector3(0.035, 0.20, 0.90), 0.03, RED).box(Transform3D(Basis(), Vector3(q * 0.60, 0.82, 0.88)), Vector3(0.035, 0.14, 0.44), 0.05, RED).tube([Vector3(q * 0.60, 0.42, -0.45), Vector3(q * 0.59, 0.60, -0.78), Vector3(q * 0.57, 0.86, -0.90), Vector3(q * 0.55, 1.00, -0.76), Vector3(q * 0.54, 0.94, -0.62)], 0.050, RED, 9)
		m.of(MK.BRASS).tube([Vector3(q * 0.60, 0.95, 1.32), Vector3(q * 0.60, 0.98, 0.70), Vector3(q * 0.60, 0.80, 0.36), Vector3(q * 0.60, 0.775, -0.40), Vector3(q * 0.59, 0.90, -0.78)], 0.026, GOLD, 7, 0.06)
		m.of(MK.IRON).tube([Vector3(q * 0.50, 0.05, 1.45), Vector3(q * 0.50, 0.03, 0.9), Vector3(q * 0.50, 0.03, -0.7), Vector3(q * 0.50, 0.10, -1.08), Vector3(q * 0.49, 0.30, -1.30), Vector3(q * 0.48, 0.48, -1.22), Vector3(q * 0.48, 0.44, -1.08)], 0.032, GOLD, 7)
		for w: float in [-0.45, 0.30, 1.05]: m.cyl(Vector3(q * 0.50, 0.04, w), Vector3(q * 0.44, 0.34, w), 0.024, 0.024, GOLD, 6)
		# a lamp on each side
		m.of(MK.IRON).cyl(Vector3(q * 0.63, 0.78, -0.52), Vector3(q * 0.72, 1.02, -0.56), 0.016, 0.016, Color("4a3f44"), 6).cyl(Vector3(q * 0.72, 1.00, -0.56), Vector3(q * 0.72, 1.04, -0.56), 0.070, 0.030, GOLD, 9).cyl(Vector3(q * 0.72, 0.84, -0.56), Vector3(q * 0.72, 0.865, -0.56), 0.066, 0.066, GOLD, 9).of(MK.GLASS).cyl(Vector3(q * 0.72, 0.865, -0.56), Vector3(q * 0.72, 1.00, -0.56), 0.056, 0.056, Color("ffc766"), 9, 1.5); m.of(MK.GLAZE)
	m.box(Transform3D(Basis(Vector3.RIGHT, 0.35), Vector3(0, 0.62, -0.72)), Vector3(0.56, 0.24, 0.035), 0.03, RED).box(Transform3D(Basis(Vector3.RIGHT, -0.18), Vector3(0, 0.80, 1.36)), Vector3(0.57, 0.38, 0.04), 0.05, RED)
	m.of(MK.KNIT).box(Transform3D(Basis(), Vector3(0, 0.44, -0.30)), Vector3(0.52, 0.07, 0.17), 0.06, Color("3f7f5c")).box(Transform3D(Basis(), Vector3(0, 0.44, 0.34)), Vector3(0.52, 0.07, 0.18), 0.06, Color("3f7f5c")).box(Transform3D(Basis(), Vector3(0, 0.56, 0.92)), Vector3(0.52, 0.11, 0.17), 0.06, Color("3f7f5c"))
	m.of(MK.PLAIN).ball(Vector3(0, 0.99, 1.38), Vector3(0.50, 0.05, 0.09), G.SNOW, 12)
	z.body.add_child(m.cubes(0.04, G.lined(1.0), true, true))
	z.sack = bag(); z.sack.position = SACK; z.body.add_child(z.sack)
	for i in 4: var d := Deer.new().make(i, i == 2); z.deer.append(d); z.add_child(d); d.top_level = true; d.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	for i in 2:
		var r := MeshInstance3D.new(); var c := BoxMesh.new(); c.size = Vector3(0.022, 0.022, 1.0); r.mesh = c; r.material_override = G.soft(0.0); (r.material_override as ShaderMaterial).set_shader_parameter("tint", Color("6a4030")); r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.top_level = true; r.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; z.add_child(r); z.reins.append(r)
	z.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; return z
static func bag() -> MeshInstance3D:
	var m := MK.new().of(MK.CLOTH).ball(Vector3(0, 0.30, 0), Vector3(0.42, 0.36, 0.30), Color("8a5a3a"), 16).ball(Vector3(0.05, 0.58, 0.0), Vector3(0.27, 0.16, 0.20), Color("9a6846"), 13)
	for q: Array in [[Vector3(-0.15, 0.74, 0.02), Color("4a6fb5"), 0.4], [Vector3(0.13, 0.78, -0.03), Color("3f7f5c"), -0.3], [Vector3(0.0, 0.86, 0.06), Color("cf3a36"), 0.1]]: m.box(Transform3D(Basis(Vector3.BACK, q[2]), q[0]), Vector3(0.10, 0.10, 0.10), 0.01, q[1]).box(Transform3D(Basis(Vector3.BACK, q[2]), q[0]), Vector3(0.105, 0.105, 0.022), 0.01, CREAM)
	return m.cubes(0.036, G.lined(1.0), true, true)

## A curve through some points. Up to 1 m the height is meant above the snow, from there on above the sea.
static func way(pts: Array) -> Curve3D:
	var q := PackedVector3Array(); for p: Vector3 in pts: q.append(p if p.y >= 1.0 else Vector3(p.x, G.world.ground(p.x, p.z) + p.y, p.z))
	var c := _through(q); var l := c.get_baked_length(); var n := roundi(l / 2.0); q = PackedVector3Array(); for i in n + 1: q.append(c.sample_baked(l * i / n, true))
	for k in 6: # round off the bends, as long as nobody has to stand on them
		var r := q.duplicate(); for i in range(1, n): if q[i].y - G.world.ground(q[i].x, q[i].z) > 1.2: r[i] = (q[i - 1] + q[i] * 2.0 + q[i + 1]) / 4.0
		q = r
	return _through(q)
static func _through(q: PackedVector3Array) -> Curve3D:
	var c := Curve3D.new(); c.bake_interval = 0.25; var n := q.size() - 1
	for i in n + 1: var a := (q[mini(i + 1, n)] - q[maxi(i - 1, 0)]) / 6.0 * (2.0 if i in [0, n] else 1.0); c.add_point(q[i], -a, a)
	return c
## Set out along a curve. It gathers speed by itself, and slows down before the end.
var _slip: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]; var _turn := 0.0      # from where they stood to where the curve wants them: gone after a few steps
func follow(c: Curve3D, fast: float, speed := 0.0) -> void:
	path = c; s = 0.0; top = fast; v = speed; _slip.fill(Vector3.ZERO); _turn = 0.0; if speed > 0.0: return
	var was := [position] + deer.map(func(d: Deer) -> Vector3: return d.position); var y := yaw; step(0.0001); _turn = wrapf(y - yaw, -PI, PI); for i in 5: _slip[i] = was[i] - (position if i == 0 else deer[i - 1].position)
func done() -> bool: return path == null or s >= path.get_baked_length() - 0.05
func _at(q: float) -> Vector3: return path.sample_baked(clampf(q, 0.0, path.get_baked_length()), true)
func place(at: Vector3, y: float) -> void:
	path = null; v = 0.0; vel = Vector3.ZERO; yaw = y; pitch = 0.0; bank = 0.0; flying = false; position = at; var f := G.fwd(y); var r := f.cross(Vector3.UP)
	for i in 4: var d := deer[i]; var q: Vector3 = at + f * AHEAD[i] + r * WIDE * (-1.0 if i % 2 == 0 else 1.0); d.position = G.world.at(q.x, q.z); d.yaw = y; d.pitch = 0.0; d.bank = 0.0; d.sp = 0.0
	body.rotation = Vector3(0, y, 0); fresh()
func fresh() -> void: reset_physics_interpolation(); for d in deer: d.reset_physics_interpolation()
func seat(i: Vector3) -> Vector3: return position + body.basis * i
## The same between two ticks, for whoever moves with the picture.
func shown(i: Vector3) -> Vector3: return get_global_transform_interpolated().origin + body.basis * i
## They have arrived, and stand where they stand.
func rest() -> void: path = null; v = 0.0; vel = Vector3.ZERO; flying = false; bank = 0.0; pitch = 0.0; body.rotation = Vector3(0, yaw, 0)

func step(dt: float) -> void:
	if path:
		_turn *= exp(-3.0 * dt); for i in 5: _slip[i] *= exp(-3.0 * dt)
		var l := path.get_baked_length(); var want := minf(top, sqrt(maxf(0.0, 2.0 * 3.2 * (l - s))) + 0.25); v = move_toward(v, want, (4.2 if v < want else 9.0) * dt); s = minf(l, s + v * dt)
		var p := _at(s); var f := (_at(s + 0.6) - _at(s - 0.6)); if s + 0.6 > l: f = _at(l) - _at(l - 1.2)
		var g := G.world.ground(p.x, p.z); var was := yaw; flying = p.y > g + 0.12; p.y = maxf(p.y, g)
		vel = f.normalized() * v; position = p + _slip[0]; yaw = G.yaw_of(f) + _turn; pitch = G.damp(pitch, atan2(f.y, G.flat(f).length()) if flying else asin(clampf(-G.world.normal(p.x, p.z).dot(G.fwd(yaw)), -0.5, 0.5)), 6.0, dt)
		bank = G.damp(bank, clampf(wrapf(yaw - was, -PI, PI) / maxf(dt, 0.001) * 0.42, -0.5, 0.5) if flying else 0.0, 4.0, dt); body.rotation = Vector3(pitch, yaw, bank)
		for i in 4:
			var d := deer[i]; var o: float = s + AHEAD[i]; var q := _at(o); var e := _at(o + 0.5) - _at(o - 0.5)
			if o + 0.5 > l: e = _at(l) - _at(l - 1.0); q += e.normalized() * maxf(0.0, o - l)
			var side := G.flat(e).normalized().cross(Vector3.UP); q += side * WIDE * (-1.0 if i % 2 == 0 else 1.0); var gd := G.world.ground(q.x, q.z); var fly := q.y > gd + 0.12; q.y = maxf(q.y, gd)
			d.position = q + _slip[i + 1]; d.yaw = G.yaw_of(e) + _turn; d.sp = v; d.bank = bank * 0.8; d.pitch = G.damp(d.pitch, atan2(e.y, G.flat(e).length()) if fly else 0.0, 8.0, dt); d.step(dt, fly)
		_ring(dt)
	else: for d in deer: d.sp = 0.0; d.pitch = G.damp(d.pitch, 0.0, 6.0, dt); d.bank = 0.0; d.step(dt, false)
	if _was.distance_to(position) > 4.0: fresh()
	_was = position
## Bells, light behind the runners, and snow while they still touch it.
func _ring(dt: float) -> void:
	if v < 0.4: return
	_bell -= dt * clampf(v / 6.0, 0.4, 1.5); if _bell < 0.0: _bell = 0.34; G.sfx.play("jingle", position + Vector3.UP, 0.0 if flying else -5.0, randf_range(0.96, 1.05))
	if G.far(position) > 70.0: return
	for q: float in [-1.0, 1.0]:
		var at := position + body.basis * Vector3(q * 0.5, 0.05, 1.3)
		if flying:
			if randf() < dt * 26.0: G.fx.emit(Fx.SPARK, at + Fx.rnd(0.12), -vel * 0.12 + Vector3(0, -0.3, 0) + Fx.rnd(0.3), randf_range(1.2, 2.4), randf_range(0.08, 0.17), 0.05, 0.7, 0.0, [Color("ffe08a"), Color("fff6dc"), Color("ffc46a")].pick_random())
		else: G.trails.dab(at, 0.06, 0.8); if v > 2.5 and randf() < dt * 20.0: G.fx.kick(at, vel * 0.3, 1, 0.14)
func _process(_dt: float) -> void: # the reins, from Santa's mittens to the two in front
	if reins.is_empty() or not is_inside_tree(): return
	var b := body.global_transform if not is_physics_interpolated_and_enabled() else get_global_transform_interpolated() * body.transform
	for i in 2:
		var d := deer[2 + i]; var from := b * Vector3((-0.40 if i == 0 else -0.10), 0.98, -0.66); var to := d.get_global_transform_interpolated().origin + Vector3.UP * 0.78 - G.fwd(d.yaw) * 0.10; var l := to - from
		reins[i].global_transform = Transform3D(Basis.looking_at(l.normalized()) * Basis.from_scale(Vector3(1, 1, l.length())), from + l * 0.5)

## They stand still? Then they can be petted. The one nearest to you.
func near(p: Player) -> Deer:
	if path or p.mode != "free": return null
	var best: Deer = null; var bd := 1.25
	for d in deer: var q := G.flat(d.position - p.position).length(); if q < bd and d.pet <= 0.0: bd = q; best = d
	return best
