class_name Meadow
extends Node3D
## What comes up when the snow goes: flowers along the warm walls, round the lamps and beside the paths, and whoever comes to visit them.
## They rise out of the ground as the new season walks past, and sink back in front of the next one (`grows` in tree.gdshaderinc).
## Nothing of this is made before a season needs it, so all winter it costs nothing.

const FINE := 0.02; const COARSE := 0.05; const NEAR := 15.0; const FAR := 46.0      # cubes up close and further off, and from where on they are too small to see
const WHAT := {Season.SPRING: ["daffodil", "tulip", "crocus"], Season.SUMMER: ["poppy", "cornflower", "daisy"], Season.AUTUMN: ["toadstool", "aster", "pumpkin"]}
const GUESTS := 7                 # butterflies, at most
var _spots: Array = []; var _beds := {}; var guests: Array = []; var _t := 0.0

## Whatever season is here, or on its way, gets its flowers.
func dress() -> void:
	for s: int in [G.season.was, G.season.now]: if WHAT.has(s) and not _beds.has(s): _plant(s)
	for s: int in _beds: _show(s)
	if G.season.now in [Season.SPRING, Season.SUMMER] and guests.is_empty(): _invite()
	set_process(G.season.now in [Season.SPRING, Season.SUMMER]); if not is_processing(): for q: Dictionary in guests: (q.node as Node3D).visible = false
	if G.season.now == Season.AUTUMN and _steps.is_empty(): _doorsteps()
	for n in _steps: n.visible = G.season.now == Season.AUTUMN and not G.season.turning()

func _show(s: int) -> void: for n: MultiMeshInstance3D in _beds[s]: n.visible = s in [G.season.was, G.season.now]

# ---------------------------------------------------------------- where
func _room(x: float, z: float) -> bool:
	var w := G.world; if Vector2(x, z).distance_to(World.HOME) > 53.0 or w.on_pond(x, z) or House.has(x, z) or maxf(absf(x - World.ARENA.x) - 16.0, absf(z - World.ARENA.y) - 12.5) < 0.0 or Vector2(x, z).length() < 4.6: return false
	return G.season.bare(x, z) < 0.34 and G.season.stays(x, z) < 0.5 and w.touch(w.at(x, z, 0.15), 0.14).is_empty() and not _spots.any(func(q: Vector3) -> bool: return Vector2(q.x - x, q.z - z).length_squared() < 0.20)
func _spot(x: float, z: float) -> void: if _room(x, z): _spots.append(Vector3(x, G.world.top(x, z) - 0.05, z))
func _find() -> void:
	var w := G.world; var r := RandomNumberGenerator.new(); r.seed = 31
	for b: Dictionary in w.boxes: # all along the houses
		if b.hx < 1.2 or b.kind == "wall": continue
		for side in 4:
			var long: float = b.hx if side < 2 else b.hz; var away: float = b.hz if side < 2 else b.hx
			for k in int(long * 2.6): var u := (k + r.randf()) / int(long * 2.6) * 2.0 - 1.0; var e := away + r.randf_range(0.22, 0.75); var q := World._box_world(b, Vector2(u * long, e * (1.0 if side % 2 else -1.0)) if side < 2 else Vector2(e * (1.0 if side % 2 else -1.0), u * long)); if r.randf() < 0.62: _spot(q.x, q.y)
	for c: Dictionary in w.circles: # at the foot of lamps, fences and boulders
		if c.kind in ["lamp", "fence", "bench"] or c.kind == "solid" and c.r > 0.3: for k in (3 if c.kind == "lamp" else 1): var a := r.randf() * TAU; var d: float = c.r + r.randf_range(0.18, 0.42); if r.randf() < (0.8 if c.kind == "lamp" else 0.35): _spot(c.x + cos(a) * d, c.z + sin(a) * d)
	for l: Array in Season.WAYS: for i in l.size() - 1:
		var a: Vector2 = l[i]; var b: Vector2 = l[i + 1]; var o := (b - a).normalized().orthogonal()
		for k in int(a.distance_to(b) / 1.3): if r.randf() < 0.5: var q := a.lerp(b, r.randf()) + o * r.randf_range(1.3, 2.3) * (1.0 if r.randf() < 0.5 else -1.0); _spot(q.x, q.y)
	for k in 44: var a := r.randf() * TAU; var d := r.randf_range(1.20, 1.42); _spot(-36.0 + cos(a) * 14.0 * d, 2.0 + sin(a) * 10.5 * d)      # round the pond
	for k in 9: # and a few whole troops, out in the grass
		var c := Vector2.from_angle(r.randf() * TAU) * r.randf_range(11.0, 46.0) + World.HOME; for i in 12: var q := c + Vector2.from_angle(r.randf() * TAU) * sqrt(r.randf()) * 2.2; _spot(q.x, q.y)

func _plant(s: int) -> void:
	if _spots.is_empty(): _find()
	var mat := ShaderMaterial.new(); mat.shader = preload("res://shaders/plant.gdshader"); mat.set_shader_parameter("springy", 1.0); mat.set_shader_parameter("grows", float(s))
	var r := RandomNumberGenerator.new(); r.seed = 50 + s; var by := {}; _beds[s] = []; var drift := FastNoiseLite.new(); drift.seed = 9 + s; drift.frequency = 0.07
	for q: Vector3 in _spots: # the same kind stands together
		var kind := clampi(int((drift.get_noise_2d(q.x, q.z) + 0.32) * 4.7 + r.randf() * 0.5), 0, 2); if kind == 2 and s == Season.AUTUMN and r.randf() < 0.6: kind = 1
		var key := Vector3i(floori(q.x / 16.0), floori(q.z / 16.0), kind * 2 + r.randi() % 2); if not by.has(key): by[key] = []
		by[key].append(Transform3D(Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3.ONE * r.randf_range(0.85, 1.25)), q))
	var beds := {}; var speck := QuadMesh.new(); speck.size = Vector2.ONE * 0.001 # which beds are waiting for which model, and what stands there meanwhile
	for key: Vector3i in by: for lo in 2:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = speck; mm.instance_count = by[key].size(); for i in by[key].size(): mm.set_instance_transform(i, by[key][i])
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.layers = 3; mi.visibility_range_begin = [0.0, NEAR][lo]; mi.visibility_range_end = [NEAR, FAR][lo]; add_child(mi); _beds[s].append(mi)
		var which := key.z * 2 + lo; if not beds.has(which): beds[which] = []
		beds[which].append(mm)
	for which: int in beds: # modelled on spare cores, while everybody is still asleep
		var box := {"n": null}; var kind: String = WHAT[s][which / 4]; var twin := which / 2 % 2
		box.n = MK.soon(func() -> MeshInstance3D: return flower(kind, twin).cubes([FINE, COARSE][which % 2], mat), func() -> void:
			if is_instance_valid(box.n): for mm: MultiMesh in beds[which]: mm.mesh = (box.n as MeshInstance3D).mesh
			if is_instance_valid(box.n): (box.n as MeshInstance3D).queue_free())
		(box.n as MeshInstance3D).visible = false; add_child(box.n)

# ---------------------------------------------------------------- what they look like
static func flower(kind: String, twin: int) -> MK:
	var m := MK.new(); var r := RandomNumberGenerator.new(); r.seed = hash([kind, twin]) & 0xffff; var leaf := Color("5d9a44"); var many: int = {"daffodil": 4, "tulip": 4, "crocus": 6, "poppy": 4, "cornflower": 5, "daisy": 6, "toadstool": 3, "aster": 7, "pumpkin": 2}[kind]
	for i in many:
		var a := i * 2.4 + twin; var d := 0.05 + 0.055 * sqrt(float(i)); var foot := Vector3(cos(a) * d, -0.03, sin(a) * d); var lean := Vector3(cos(a), 0, sin(a)) * r.randf_range(0.02, 0.06); var h := r.randf_range(0.9, 1.1)
		match kind:
			"daffodil":
				var top := foot + lean * 1.4 + Vector3.UP * 0.34 * h; m.tube([foot, foot + Vector3.UP * 0.18 + lean * 0.4, top], 0.011, leaf, 5); _blades(m, foot, lean, 0.24, leaf)
				var face := (lean.normalized() + Vector3.UP * 0.35).normalized(); var x := face.cross(Vector3.UP).normalized(); var y := x.cross(face); var pale := Color("ffe14a") if twin == 0 else Color("fff6c8")
				for k in 6: var q := TAU * k / 6.0; m.ball(top + (x * cos(q) + y * sin(q)) * 0.048 + face * 0.01, Vector3(0.030, 0.030, 0.030), pale, 7)
				m.cyl(top, top + face * 0.062, 0.022, 0.030, Color("ff9a2a"), 8)
			"tulip":
				var top := foot + lean * 1.2 + Vector3.UP * 0.33 * h; m.tube([foot, foot + Vector3.UP * 0.17 + lean * 0.4, top], 0.012, leaf, 5); _blades(m, foot, lean, 0.21, leaf.darkened(0.08))
				var c: Color = [[Color("e8404a"), Color("ff7a5c")], [Color("f58ab4"), Color("ffd0dc")]][twin][i % 2]; m.lathe([Vector2(0.002, -0.01), Vector2(0.040, 0.012), Vector2(0.046, 0.050), Vector2(0.034, 0.088), Vector2(0.020, 0.090), Vector2(0.002, 0.050)], Transform3D(Basis(), top), c, 8, 0, 0, 3, 0.16)
			"crocus":
				var top := foot + lean * 0.6 + Vector3.UP * 0.085 * h; m.tube([foot, top], 0.011, Color("dfe8c8"), 5); _blades(m, foot, lean, 0.11, leaf.darkened(0.15))
				var c: Color = [[Color("8a5ad0"), Color("a884e6")], [Color("fbf7ff"), Color("ffc93a")]][twin][i % 2]; m.lathe([Vector2(0.002, 0.0), Vector2(0.026, 0.018), Vector2(0.034, 0.056), Vector2(0.026, 0.078), Vector2(0.016, 0.070), Vector2(0.002, 0.030)], Transform3D(Basis(), top), c, 7, 0, 0, 3, 0.2); m.ball(top + Vector3.UP * 0.055, Vector3(0.011, 0.026, 0.011), Color("ff8f1e"), 6)
			"poppy", "cornflower", "daisy":
				var tall: float = {"poppy": 0.36, "cornflower": 0.38, "daisy": 0.24}[kind] * h; var top := foot + lean * 1.8 + Vector3.UP * tall; m.tube([foot, foot + Vector3.UP * tall * 0.55 + lean * 0.5, top], 0.009, leaf.darkened(0.1), 5); _blades(m, foot, lean, tall * 0.5, leaf)
				var c: Color = {"poppy": [Color("ee3b2f"), Color("ff6a4a")], "cornflower": [Color("4a6fe0"), Color("7a96f0")], "daisy": [Color("ffffff"), Color("fff0f4")]}[kind][twin]
				if kind == "poppy": m.lathe([Vector2(0.002, 0.0), Vector2(0.034, 0.008), Vector2(0.056, 0.040), Vector2(0.040, 0.036), Vector2(0.002, 0.014)], Transform3D(Basis(Vector3.RIGHT, 0.25), top), c, 8, 0, 0, 4, 0.12); m.ball(top + Vector3.UP * 0.022, Vector3(0.016, 0.014, 0.016), Color("2c2230"), 6)
				else: for k in 7: var q := TAU * k / 7.0; m.ball(top + Vector3(cos(q) * 0.038, 0.004, sin(q) * 0.038), Vector3(0.021, 0.012, 0.021), c, 6)
				if kind != "poppy": m.ball(top + Vector3.UP * 0.010, Vector3(0.019, 0.014, 0.019), Color("ffd23a") if kind == "daisy" else Color("35408f"), 6)
			"toadstool":
				var k := [1.0, 0.7, 0.5][i] as float; foot = Vector3(cos(a) * 0.14, -0.03, sin(a) * 0.14) * (0.2 if i == 0 else 1.0); m.cyl(foot, foot + Vector3.UP * 0.17 * k, 0.030 * k, 0.022 * k, Color("f6efdc"), 8)
				var c := Color("d8392c") if twin == 0 else Color("b9793e"); m.lathe([Vector2(0.002, 0.13), Vector2(0.10, 0.13), Vector2(0.094, 0.165), Vector2(0.06, 0.205), Vector2(0.002, 0.222)], Transform3D(Basis.from_scale(Vector3.ONE * k), foot), c, 12)
				if twin == 0: for q in 7: var b := q * 2.4; m.ball(foot + Vector3(cos(b) * 0.068, 0.188 - 0.02 * (q % 2), sin(b) * 0.068) * k, Vector3.ONE * 0.014, Color("fff8ea"), 6)
			"aster":
				var top := foot * 1.5 + lean * 1.5 + Vector3.UP * 0.22 * h; m.tube([foot, top], 0.009, Color("6f8a3c"), 5); var c: Color = [Color("9a6ad0"), Color("e07aa8")][twin]
				for k in 7: var q := TAU * k / 7.0; m.ball(top + Vector3(cos(q) * 0.034, 0.0, sin(q) * 0.034), Vector3(0.019, 0.011, 0.019), c, 6)
				m.ball(top + Vector3.UP * 0.008, Vector3(0.017, 0.013, 0.017), Color("ffcf4a"), 6)
			"pumpkin":
				var k := 1.0 if i == 0 else 0.6; var p := Vector3(0.0 if i == 0 else 0.23, 0.10 * k - 0.03, 0.0 if i == 0 else 0.10); m.ball(p, Vector3(0.155, 0.115, 0.155) * k, [Color("ee8a2c"), Color("d9a03a")][(i + twin) % 2], 16)
				for q in 7: var b := TAU * q / 7.0; m.ball(p + Vector3(cos(b), 0, sin(b)) * 0.085 * k, Vector3(0.085, 0.112, 0.085) * k, [Color("f29a38"), Color("e0ab48")][(i + twin) % 2], 10)
				m.tube([p + Vector3.UP * 0.10 * k, p + Vector3(0.01, 0.155, 0.01) * k, p + Vector3(0.05, 0.18, 0.02) * k], 0.016 * k, Color("6d7a3a"), 5)
	return m
static func _blades(m: MK, foot: Vector3, lean: Vector3, h: float, c: Color) -> void:
	for s: float in [-1.0, 1.0]: var o := Vector3(-lean.z * s, 0, lean.x * s); m.tube([foot + o * 0.3, foot + o * 0.9 + Vector3.UP * h * 0.6, foot + o * 2.0 + Vector3.UP * h], 0.011, c, 5, 0, 0, 0.005)

## Autumn, by every door: pumpkins, and one of them has a face with a light in it.
var _steps: Array[Node3D] = []
func _doorsteps() -> void:
	for b: Array in [[-16.5, 9.5, -2.1], [1.0, 19.0, 3.05], [16.5, 13.5, 2.35], [-16.5, -14.5, -0.85]]:
		var xf := G.world._xf(b[0], b[1], b[2]); for q: Array in [[Vector3(-1.52, 0, 3.55), 0, 1.0], [Vector3(-1.95, 0, 3.25), 1, 0.8], [Vector3(1.50, 0, 3.50), 1, 1.15]]:
			var p: Vector3 = xf * (q[0] as Vector3); if b[0] == 1.0 and q[0].x > 0.0: continue      # there is your mailbox
			var n := Node3D.new(); n.position = Vector3(p.x, G.world.top(p.x, p.z) - 0.03, p.z); n.rotation.y = b[2] + (0.25 if q[0].x > 0.0 else -0.25); n.scale = Vector3.ONE * float(q[2]); add_child(n); _steps.append(n); n.add_child(MK.soon(func() -> MeshInstance3D: return _lantern(q[1] == 0).cubes(0.028, G.soft_mat)))
static func _lantern(face: bool) -> MK:
	var m := MK.new(); var c := Color("e8862a") if face else Color("dba23c"); m.ball(Vector3(0, 0.19, 0), Vector3(0.20, 0.185, 0.20), c.darkened(0.12), 18); for i in 9: var a := TAU * i / 9.0; m.ball(Vector3(cos(a) * 0.115, 0.19, sin(a) * 0.115), Vector3(0.115, 0.185, 0.115), c.lightened(0.04 * (i % 2)), 12)
	m.tube([Vector3(0, 0.34, 0), Vector3(0.01, 0.43, 0.01), Vector3(0.06, 0.47, 0.02)], 0.026, Color("6d7a3a"), 6); if not face: return m
	m.of(MK.GLASS); var w := Color("ffc94a"); for s: float in [-1.0, 1.0]: m.box(Transform3D(Basis(Vector3.BACK, s * 0.78), Vector3(s * 0.082, 0.235, 0.198)), Vector3(0.036, 0.036, 0.030), 0.002, w, 1.5)
	for i in 5: m.box(Transform3D(Basis(), Vector3((i - 2) * 0.047, 0.125 + 0.011 * absf(i - 2.0) + 0.012 * (i % 2), 0.203 - 0.010 * absf(i - 2.0))), Vector3(0.022, 0.018, 0.030), 0.002, w, 1.5)
	return m

# ---------------------------------------------------------------- butterflies
func _invite() -> void:
	var wings := [Color("ffd23a"), Color("fdfaf0"), Color("7fb0ff"), Color("ff9a5c")]
	for i in GUESTS:
		var n := Node3D.new(); n.visible = false; add_child(n); var c: Color = wings[i % 4]; var two: Array = []
		for s: float in [-1.0, 1.0]:
			var h := Node3D.new(); n.add_child(h); two.append(h); h.add_child(MK.soon(func() -> MeshInstance3D:
				var m := MK.new().of(MK.EAR).box(Transform3D(Basis(Vector3.UP, 0.25 * s), Vector3(0.042 * s, 0, -0.018)), Vector3(0.036, 0.006, 0.032), 0.005, c, 0.06).box(Transform3D(Basis(Vector3.UP, -0.2 * s), Vector3(0.034 * s, 0, 0.034)), Vector3(0.026, 0.006, 0.024), 0.005, c.darkened(0.10), 0.06)
				m.ball(Vector3(0.062 * s, 0, -0.034), Vector3(0.014, 0.008, 0.014), Color("3a2c34"), 6); return m.cubes(0.012, G.soft_mat)))
		guests.append({"node": n, "wings": two, "home": Vector3.ZERO, "at": Vector3.ZERO, "to": Vector3.ZERO, "t": 0.0, "ph": randf() * TAU, "rest": 0.0})
func _process(dt: float) -> void:
	if _spots.is_empty() or G.main.state not in ["play", "title"]: return
	_t += dt; if G.season.now == Season.SUMMER: _sparks(dt)
	var fine: bool = G.world.night < 0.3 and G.world.air.wind < 1.0
	for q: Dictionary in guests:
		var n: Node3D = q.node; var far: float = G.eye_far(q.at) if q.home != Vector3.ZERO else INF
		if far > 24.0 or not fine or not n.visible: # out of sight, or hidden since last night or last winter: another flower, near somebody
			n.visible = false; q.t -= dt; if not fine or q.t > 0.0: continue
			q.t = randf_range(0.3, 2.0); var s: Vector3 = _spots.pick_random(); var d := G.eye_far(s)
			for k in 14: if d < 5.0 or d > 19.0: s = _spots.pick_random(); d = G.eye_far(s)      # it looks round for a while: there are more flowers far away than near you
			if d < 5.0 or d > 19.0 or G.season.come(s.x, s.z) < 1.0: continue
			q.home = s; q.at = s + Vector3.UP * 0.5; q.to = q.at; n.position = q.at; n.visible = true; continue
		q.t -= dt
		if q.rest > 0.0: q.rest = maxf(0.0, q.rest - dt)      # and not below: less than nothing means "on its way to sit down", and it would sit for ever
		elif q.t < 0.0: # on to the next blossom; now and then it sits down on one
			q.t = randf_range(0.7, 1.8); if randf() < 0.22: q.home = _next(q.home); q.to = q.home + Vector3.UP * 0.36; q.rest = -1.0
			else: q.to = q.home + Vector3(randf_range(-1.3, 1.3), randf_range(0.35, 1.25), randf_range(-1.3, 1.3)); q.rest = 0.0
		var was: Vector3 = q.at; var flap := 1.0
		if q.rest < 0.0 and was.distance_to(q.to) < 0.06: q.rest = randf_range(1.5, 4.0)
		if q.rest > 0.0 or q.rest < 0.0 and was.distance_to(q.to) < 0.06: flap = 0.15
		else: q.at = was.move_toward(q.to, dt * 0.9) + Vector3(sin(_t * 3.1 + q.ph), sin(_t * 7.3 + q.ph * 2.0) * 1.3, cos(_t * 2.7 + q.ph)) * dt * 0.35
		var v: Vector3 = q.at - was; n.position = q.at; if Vector2(v.x, v.z).length() > 0.0005: n.rotation.y = G.damp_ang(n.rotation.y, G.yaw_of(v), 5.0, dt)
		var up := 0.35 + 0.85 * absf(sin(_t * (17.0 if flap > 0.5 else 2.2) + q.ph)) if flap > 0.5 else 1.0 + 0.3 * sin(_t * 1.6 + q.ph)
		(q.wings[0] as Node3D).rotation.z = -up; (q.wings[1] as Node3D).rotation.z = up
## Fireflies, as soon as it gets dark: each glows, goes out, and glows again a little further on.
var _flies: Array = []; var _stood := {}; var _calm := {}
func _sparks(dt: float) -> void:
	var n := G.world.night; if n < 0.42 or G.main.state != "play": _flies.clear(); return
	while _flies.size() < 16: _flies.append([Vector3.INF, randf() * TAU, randf() * 2.0])
	for q: Array in _flies:
		q[2] -= dt; if q[0] == Vector3.INF or G.eye_far(q[0]) > 20.0: # a place in the grass, where somebody can see it
			var c := G.eyes().pick_random() as Camera3D; if c == null or not c.is_inside_tree(): continue
			var a := randf() * TAU; var d := randf_range(3.0, 13.0); var x := c.global_position.x + cos(a) * d; var z := c.global_position.z + sin(a) * d; if z > Places.FAR or House.has(x, z) or G.season.snow(x, z) or not G.world.touch(G.world.at(x, z, 0.5), 0.2).is_empty(): continue
			q[0] = G.world.at(x, z, randf_range(0.3, 1.4))
		q[0] += Vector3(sin(_t * 0.7 + q[1]), 0.5 * sin(_t * 1.1 + q[1] * 3.0), cos(_t * 0.6 + q[1] * 2.0)) * dt * 0.45
		for p: Player in _calm: # whoever stands still gets company: they come closer, one by one, and stay an arm's length away
			var e := G.flat(p.position - q[0]); var l := e.length(); if float(_calm[p]) > 1.0 and l > 1.6 + fmod(q[1], 1.0) * 2.0 and l < 15.0: q[0] += e / l * dt * (0.55 + 0.25 * fmod(q[1] * 7.0, 1.0)); break
		if q[2] < 0.0: q[2] = randf_range(0.9, 2.6); G.fx.emit(Fx.FLY, q[0], Vector3(sin(q[1]), 0.15, cos(q[1])) * 0.25, randf_range(1.2, 2.0), randf_range(0.13, 0.19), 0.0, 0.3, 0.0, Color(0.72, 0.95, 0.22))
	for p: Variant in _calm.keys(): if not is_instance_valid(p) or not p in G.players: _calm.erase(p)
	for p in G.players: # standing still among them for a while
		_calm[p] = float(_calm.get(p, 0.0)) + dt if p.mode == "free" and p.vel.length() < 0.2 else 0.0
		_stood[p] = float(_stood.get(p, 0.0)) + dt if p.mode == "free" and p.vel.length() < 0.2 and _flies.filter(func(q: Array) -> bool: return q[0] != Vector3.INF and (q[0] as Vector3).distance_to(p.position) < 7.0).size() >= 3 else 0.0
		if _stood[p] > 4.0: _stood[p] = -60.0; G.turn(p, G.main.task.bind("flies"))
func _next(from: Vector3) -> Vector3:
	for i in 12: var s: Vector3 = _spots.pick_random(); if s.distance_to(from) < 6.0: return s
	return from
