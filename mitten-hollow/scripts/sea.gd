class_name Sea
extends Node3D
## The sea of a place: the sheet of water (shaders/sea.gdshaderinc), how high it stands anywhere, and the rings where something fell in.
## It hangs on the middle of the place, its own height is that of the still water, and everything is reckoned from there. One at a time.
## From outside (p is a spot in the world, and without a sea all of it says nothing):
##   Sea.at(p)                     how high the water stands there now          Sea.lie(p, yaw, long, wide)   how a boat lies: x nose up, y height, z heel
##   Sea.depth(p), Sea.land_at(p)  how deep, and how far to the land            Sea.ring(p, 0.3), Sea.splash(p, 1.0, vel)
##   Sea.me.under[thing] = [p, yaw, long]   a dark shape below the surface: a fish, a seal. erase(thing) takes it away. Ten at once
##   Sea.me.stir = 1.0             how much wind there is: the waves, in the picture and in the sums

## The five waves, the same as in the shader: kx, kz, how fast (whole turns in 600 seconds), how high.
const WAVE := [[0.1106, 0.3527, 1.183333, 0.085], [-0.2855, 0.4945, 1.476549, 0.100], [0.6180, 0.5990, 1.801180, 0.060], [-1.1020, 0.9600, 2.345723, 0.034], [0.5100, -2.2710, 2.963569, 0.018]]
const ROUND := 600.0             # seconds until the clock may begin again without anybody noticing
const RINGS := 10; const LAMPS := 12; const NEAR := 700.0      # rings and lamps at once; how near somebody has to be for the sea to do anything

static var me: Sea; static var clock := 0.0
var O := Vector3.ZERO            # the middle of the place, in the world
var mat: ShaderMaterial; var sheet: MeshInstance3D; var ready_ok := false; var stir := 1.0
var lamps: Array = []            # {p (from the middle), col, e, r}, like World.lamps. The twelve nearest to somebody's eye are mirrored
var rings: Array = []            # [x, z, how old, how strong]
var under := {}                  # whoever swims below: thing -> [place in the world, which way, how long]
var rect := Rect2(-80, -80, 160, 160); var cell := 0.5; var _w := 0; var _d := 0; var _free := PackedFloat32Array(); var _land := PackedFloat32Array(); var _far := PackedFloat32Array(); var _beach := PackedFloat32Array()
var _plain := -1; var _look := 0.0; var _sky := []

## `ground` says how high the land is at (x, z), from the middle and from the still water: below zero it is under water. It is asked on a spare core, so
## it may only reckon. `o`: rect (what part is worth a map, Rect2), cell (metres a square), calm ([[Rect2, how free the waves are in it, how wide the
## seam], ...]), hard ([Rect2, ...], flat but of stone), lamps, wall and sand (colours), now (do not use a spare core: for checks).
static func make(at: Vector3, ground: Callable, o := {}) -> Sea:
	var s := Sea.new(); s.name = "Sea"; s.O = at; s.top_level = true; s.position = at; s.rect = o.get("rect", s.rect); s.cell = o.get("cell", s.cell); s.lamps = o.get("lamps", [])
	s.mat = ShaderMaterial.new(); s._dress(); for k: String in ["wall", "sand", "deep", "shallow"]: if o.has(k): s.mat.set_shader_parameter(k, o[k])
	s.sheet = MeshInstance3D.new(); s.sheet.mesh = _mesh(); s.sheet.material_override = s.mat; s.sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; s.sheet.custom_aabb = AABB(Vector3(-2200, -1, -2200), Vector3(4400, 2, 4400)); s.sheet.visible = false; s.add_child(s.sheet)
	s._w = int(s.rect.size.x / s.cell); s._d = int(s.rect.size.y / s.cell); var work := Sea._survey.bind(ground, s.rect, s.cell, s._w, s._d, o.get("calm", []), o.get("hard", []))
	if o.get("now", false): s._mapped(work.call())
	else: G.dark.alone(work, s._mapped)      # a Callable of somebody who has gone is not valid any more, and is not called
	return s
func _enter_tree() -> void: me = self
func _exit_tree() -> void: if me == self: me = null
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE; physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF

# ---------------------------------------------------------------- how high it stands
## How far the water stands above its still height at (x, z), reckoned from the middle of the place, at the time t. The shader does the same sum.
static func level(x: float, z: float, t: float) -> float:
	var h := 0.0
	for w: Array in WAVE: h += w[3] * sin(x * w[0] + z * w[1] + t * w[2])
	return h * (me.stir * me.loose(x, z) if me else 1.0)
## The same for a spot in the world, now: as high as something floats there.
static func at(p: Vector3) -> float: return me.O.y + level(p.x - me.O.x, p.z - me.O.z, clock) if me else 0.0
## How something lies on the water that is `long` and `wide` metres: the height, and how it leans (x: nose up, y: to its left).
static func lie(p: Vector3, yaw: float, long: float, wide: float) -> Vector3:
	var f := G.fwd(yaw) * long * 0.5; var s := Vector3(-f.z, 0, f.x).normalized() * wide * 0.5; var a := at(p + f); var b := at(p - f); var l := at(p - s); var r := at(p + s)
	return Vector3(atan2(a - b, long), (a + b + l + r) * 0.25, atan2(r - l, wide))
## Water here, and how deep? How far to the land?
static func depth(p: Vector3) -> float: return -me._pick(me._land, p.x - me.O.x, p.z - me.O.z) if me else 0.0
static func land_at(p: Vector3) -> float: return me._pick(me._far, p.x - me.O.x, p.z - me.O.z) if me else 0.0
## How freely the waves may run at (x, z): 1 outside, less in a harbour and near a beach.
func loose(x: float, z: float) -> float: return _pick(_free, x, z) if ready_ok else 1.0
func _pick(a: PackedFloat32Array, x: float, z: float) -> float:
	if a.is_empty(): return 0.0
	var fx := clampf((x - rect.position.x) / rect.size.x * _w - 0.5, 0.0, _w - 1.001); var fz := clampf((z - rect.position.y) / rect.size.y * _d - 0.5, 0.0, _d - 1.001); var i := int(fx); var j := int(fz); fx -= i; fz -= j; var k := j * _w + i
	return lerpf(lerpf(a[k], a[k + 1], fx), lerpf(a[k + _w], a[k + _w + 1], fx), fz)

# ---------------------------------------------------------------- the map of the shore
## Once, on a spare core: how high the land is, how far away it is, how free the waves are, and how flat the beach. A few tenths of a second.
static func _survey(ground: Callable, r: Rect2, c: float, w: int, d: int, calm: Array, hard := []) -> Array:
	var H := PackedFloat32Array(); H.resize(w * d); var X := PackedFloat32Array(); X.resize(w * d); X.fill(1e6); var Z := X.duplicate()
	for j in d: for i in w: H[j * w + i] = clampf(ground.call(r.position.x + (i + 0.5) * c, r.position.y + (j + 0.5) * c), -60.0, 60.0)
	# where land and water meet between two squares, the meeting place is looked up to a few centimetres
	for j in d: for i in w:
		var a := H[j * w + i] > 0.0
		for q: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
			if i + q.x >= w or j + q.y >= d: continue
			var k2 := (j + q.y) * w + i + q.x; if (H[k2] > 0.0) == a: continue
			var p := Vector2(r.position.x + (i + 0.5) * c, r.position.y + (j + 0.5) * c); var lo := 0.0; var hi := 1.0
			for n in 5:
				var m := (lo + hi) * 0.5
				if (ground.call(p.x + q.x * c * m, p.y + q.y * c * m) > 0.0) == a: lo = m
				else: hi = m
			p += Vector2(q) * c * (lo + hi) * 0.5; for k: int in [j * w + i, k2]: _nearer(X, Z, k, p.x, p.y, r.position.x + (k % w + 0.5) * c, r.position.y + (k / w + 0.5) * c)
	# and then handed on from square to square, there and back
	for turn in 2:
		for jj in d:
			var j := jj if turn == 0 else d - 1 - jj; var up := -1 if turn == 0 else 1; var z := r.position.y + (j + 0.5) * c
			if j + up >= 0 and j + up < d: for i in w: for e: int in [-1, 0, 1]: if i + e >= 0 and i + e < w: var k := (j + up) * w + i + e; if X[k] < 1e5: _nearer(X, Z, j * w + i, X[k], Z[k], r.position.x + (i + 0.5) * c, z)
			for i in range(1, w): var k := j * w + i - 1; if X[k] < 1e5: _nearer(X, Z, k + 1, X[k], Z[k], r.position.x + (i + 0.5) * c, z)
			for i in range(w - 2, -1, -1): var k := j * w + i + 1; if X[k] < 1e5: _nearer(X, Z, k - 1, X[k], Z[k], r.position.x + (i + 0.5) * c, z)
	var D := PackedFloat32Array(); D.resize(w * d); var F := PackedFloat32Array(); F.resize(w * d); var B := PackedFloat32Array(); B.resize(w * d); var im := Image.create(w, d, false, Image.FORMAT_RGBAH)
	for j in d: for i in w:
		var k := j * w + i; var x := r.position.x + (i + 0.5) * c; var z := r.position.y + (j + 0.5) * c; var far := minf(Vector2(X[k] - x, Z[k] - z).length(), 99.0); D[k] = far if H[k] <= 0.0 else -far
		var f := 1.0; for q: Array in calm: var b: Rect2 = q[0]; var e := Vector2(absf(x - b.get_center().x), absf(z - b.get_center().y)) - b.size * 0.5; f = minf(f, lerpf(q[1], 1.0, smoothstep(0.0, q[2], e.max(Vector2.ZERO).length() + minf(maxf(e.x, e.y), 0.0))))
		F[k] = f * lerpf(0.30, 1.0, smoothstep(0.0, 1.8, -H[k]))      # waves grow small where it is shallow
		# flat or steep? Half a metre of water, or of land, tells: it is far from the edge on a beach, and right at it on a quay
		var g := ground.call(X[k] + (x - X[k]) / maxf(far, 0.01) * 0.8, Z[k] + (z - Z[k]) / maxf(far, 0.01) * 0.8) as float if far < 12.0 and far > 0.01 else 9.0; B[k] = 1.0 - smoothstep(0.22, 0.60, absf(g))
		if hard.any(func(q: Rect2) -> bool: return q.has_point(Vector2(x, z))): B[k] *= 0.4      # a ramp of stone is as flat as a beach, but less runs up it
		im.set_pixel(i, j, Color(H[k], D[k], F[k], B[k]))
	return [im, H, D, F, B]
static func _nearer(X: PackedFloat32Array, Z: PackedFloat32Array, k: int, px: float, pz: float, x: float, z: float) -> void:
	if (px - x) * (px - x) + (pz - z) * (pz - z) < (X[k] - x) * (X[k] - x) + (Z[k] - z) * (Z[k] - z): X[k] = px; Z[k] = pz
func _mapped(r: Array) -> void:
	_land = r[1]; _far = r[2]; _free = r[3]; _beach = r[4]; mat.set_shader_parameter("shore", ImageTexture.create_from_image(r[0])); mat.set_shader_parameter("shore_rect", Vector4(rect.position.x, rect.position.y, _w * cell, _d * cell)); rect.size = Vector2(_w, _d) * cell; ready_ok = true

# ---------------------------------------------------------------- the sheet
## Small squares in the middle, larger ones farther out: half a metre, one, two, four, and then hardly any. It follows each eye by itself.
static func _mesh() -> ArrayMesh:
	var V := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var was := 0.0
	for q: Array in [[0.5, 16.0], [1.0, 32.0], [2.0, 64.0], [4.0, 128.0], [32.0, 512.0], [128.0, 1536.0]]:
		var c: float = q[0]; var R: float = q[1]; var n := int(R * 2.0 / c); var at_ := {}
		for j in n + 1: for i in n + 1:
			var x := -R + i * c; var z := -R + j * c; if maxf(absf(x), absf(z)) < was - 0.01: continue
			var o := Vector2.ZERO; if c < 4.0 and (i in [0, n] and j % 2 == 1): o = Vector2(0, c)
			elif c < 4.0 and (j in [0, n] and i % 2 == 1): o = Vector2(c, 0)
			at_[j * (n + 1) + i] = V.size(); V.append(Vector3(x, 0, z)); U.append(o)
		for j in n: for i in n:
			if maxf(absf(-R + (i + 0.5) * c), absf(-R + (j + 0.5) * c)) < was: continue
			var a: int = at_[j * (n + 1) + i]; var b: int = at_[j * (n + 1) + i + 1]; var d: int = at_[(j + 1) * (n + 1) + i + 1]; var e: int = at_[(j + 1) * (n + 1) + i]; I.append_array([a, b, d, a, d, e])
		was = R
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); return m
## With Picture on Light, or when the frame-rate keeper asks for it, the plain one.
func _dress() -> void:
	var p := 1 if G.pace and G.pace.shown < 1 else 0; if p == _plain: return
	_plain = p; mat.shader = preload("res://shaders/sea_light.gdshader") if p else preload("res://shaders/sea.gdshader")

func _process(dt: float) -> void:
	var near := INF; var eye: Array[Vector3] = []; var far := 0.0; for c in G.eyes(): if c.is_inside_tree(): var l := c.global_position.distance_to(O); near = minf(near, l); if l < NEAR * 2.0: eye.append(c.global_position - O); far = maxf(far, c.far)
	sheet.visible = ready_ok and near < NEAR * 2.0; if near > NEAR * 2.0: rings.clear(); return
	clock = fposmod(clock + dt, ROUND); _dress(); mat.set_shader_parameter("clock", clock); mat.set_shader_parameter("stir", stir); mat.set_shader_parameter("reach", far * 0.96); mat.set_shader_parameter("traced", G.rays.vox3 != G.rays._none)
	var sm: ShaderMaterial = G.world.sky_mat; var sky := ["low", "mid", "top", "orb"].map(func(k: String) -> Variant: return sm.get_shader_parameter(k)); if sky != _sky: _sky = sky; for i in 4: mat.set_shader_parameter(["low", "mid", "top", "orb"][i], sky[i])
	for r: Array in rings: r[2] += dt
	rings = rings.filter(func(r: Array) -> bool: return r[2] < 1.6 + r[3]); _hand("ring", rings.map(func(r: Array) -> Vector4: return Vector4(r[0], r[1], r[2], r[3])), "rings", RINGS)
	for k: Variant in under.keys(): if not is_instance_valid(k): under.erase(k)
	_hand("under", under.values().map(func(q: Array) -> Vector4: return Vector4(q[0].x - O.x, q[0].z - O.z, q[1], q[2])), "under", RINGS)
	_look -= dt; if _look <= 0.0 and not eye.is_empty(): _look = 0.5; _light(eye)
## Which lamps are mirrored? Those nearest to somebody, and that changes slowly.
func _light(eye: Array[Vector3]) -> void:
	var l: Array = lamps if G.world.night > 0.1 else []
	if l.size() > LAMPS:
		var dist := func(o: Dictionary) -> float: return eye.map(func(e: Vector3) -> float: return e.distance_squared_to(o.p)).min()
		l = l.duplicate(); l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return dist.call(a) < dist.call(b))
	_hand("lamp", l.map(func(o: Dictionary) -> Vector4: return Vector4(o.p.x, o.p.y, o.p.z, o.r)), "lamp_at", LAMPS)
	mat.set_shader_parameter("lamp_col", _fill(l.map(func(o: Dictionary) -> Vector4: var c: Color = o.col.srgb_to_linear(); return Vector4(c.r, c.g, c.b, 1.0) * float(o.e)), LAMPS))
var _had := {}
func _hand(n: String, a: Array, to: String, most: int) -> void: # most of the time there is nothing to say
	if a.is_empty() and int(_had.get(n, -1)) == 0: return
	_had[n] = mini(a.size(), most); mat.set_shader_parameter(n + "_n", _had[n]); mat.set_shader_parameter(to, _fill(a, most))
static func _fill(a: Array, n: int) -> PackedVector4Array:
	var o := PackedVector4Array(); o.resize(n); for i in mini(n, a.size()): o[i] = a[i]
	return o

# ---------------------------------------------------------------- something falls in, or comes up
## Rings on the water. strong: 0.3 a fish has looked out, 1 a seal went in, 2.5 a whale.
static func ring(p: Vector3, strong := 1.0) -> void:
	if me == null: return
	if me.rings.size() >= RINGS: me.rings.pop_front()
	me.rings.append([p.x - me.O.x, p.z - me.O.z, 0.0, strong])
## Rings, drops, and a sound.
static func splash(p: Vector3, strong := 1.0, along := Vector3.ZERO) -> void:
	if me == null: return
	var q := Vector3(p.x, at(p), p.z); ring(q, strong); G.sfx.play("splash" if G.sfx.bank.has("splash") else "hit%d" % (randi() % 3), q, -14.0 + 7.0 * strong, 1.25 / (0.6 + 0.4 * strong))
	var n := int(7 + 12 * strong); for i in n: var a := TAU * i / n; var d := Vector3(cos(a), 0, sin(a)); G.fx.emit(Fx.CLUMP, q + d * 0.16 * strong, d * randf_range(0.5, 1.2) * (0.5 + strong * 0.6) + along * 0.35 + Vector3.UP * randf_range(1.2, 2.9) * (0.6 + 0.4 * strong), randf_range(0.45, 0.85), randf_range(0.035, 0.075) * (0.7 + 0.5 * strong), 9.0, 0.4, 0.0, Color(0.82, 0.93, 0.96))
	for i in int(4 * strong): G.fx.emit(Fx.POWDER, q + Fx.rnd(0.15 * strong), along * 0.2 + Vector3.UP * randf_range(0.5, 1.3) * strong + Fx.rnd(0.4), randf_range(0.5, 0.9), 0.30 * strong, 1.6, 1.8, 0.7, Color(0.9, 0.96, 0.98, 0.6))
