class_name World
extends Node3D
## The hollow itself: hills, pines, cabins, the pond, the fire, and the slow turning of the day.

const N := 221
const STEP := 0.8
const ORG := -88.0
const ICE_Y := -0.42
const HOME := Vector2(0, -6)
const REACH := 60.0
const FIRE := Vector3(0, 0, 0)
const ARENA := Vector2(36, 0)
const COCOA := Vector2(-7.6, -5.6)
const BIG_PINE := Vector2(8.5, -9.5)
const HILL_TOP := Vector2(4, -53)

var H := PackedFloat32Array()
var nz := FastNoiseLite.new()
var circles: Array = []          # {x,z,r,h,kind,ref}
var boxes: Array = []            # {x,z,hx,hz,c,s,h,kind,ref}
var dyn: Array = []              # moving or breakable colliders, same shapes as circles
var _grid := {}
var tod := 0.19                  # time of day, 0..1
var night := 0.0
var aurora := 0.0
var finale := 0.0
var sun: DirectionalLight3D
var env: Environment
var sky_mat: ShaderMaterial
var snow_mat: ShaderMaterial
var ice_mat: ShaderMaterial
var lamps: Array[OmniLight3D] = []
var glow_mats: Array[ShaderMaterial] = []
var fire_light: OmniLight3D
var flake_mat: ShaderMaterial
var trees: Array = []            # {pos, mm, i, snow, shake, seed}
var chimneys: Array[Vector3] = []
var seats: Array[Vector3] = []
var lanterns: Array = []
var _smoke_t := 0.0
var _spark_t := 0.0
var _t := 0.0

func setup() -> void:
	nz.seed = 11; nz.frequency = 0.035; nz.fractal_octaves = 3
	H.resize(N * N)
	for j in N: for i in N: H[j * N + i] = _raw(ORG + i * STEP, ORG + j * STEP)
	_build_env()
	_build_ground()
	_build_pond()
	_build_village()
	_build_forest()
	_build_far()
	_build_snowfall()
	set_time(tod)

# ---------------------------------------------------------------- terrain
func _raw(x: float, z: float) -> float:
	var h := nz.get_noise_2d(x, z) * 1.7
	h *= smoothstep(7.0, 30.0, Vector2(x, z - 3).length())
	var da := maxf(absf(x - ARENA.x) - 16.0, absf(z - ARENA.y) - 12.5)
	h = lerpf(0.05, h, smoothstep(0.0, 9.0, da))
	var t := clampf((-13.0 - z) / 38.0, 0.0, 1.0)
	h += 13.5 * t * t * (3.0 - 2.0 * t) * exp(-pow((x - HILL_TOP.x) / (12.0 + 4.0 * t), 2.0))
	var r := Vector2(x - HOME.x, z - HOME.y).length()
	h += smoothstep(56.0, 88.0, r) * 17.0 + smoothstep(54.0, 80.0, r) * nz.get_noise_2d(x * 1.9 + 90, z * 1.9) * 5.0
	var pd := Vector2((x + 36.0) / 14.0, (z - 2.0) / 10.5).length() + nz.get_noise_2d(x * 2.2 + 40, z * 2.2) * 0.16
	return lerpf(-1.25, h, smoothstep(0.72, 1.22, pd))

func height(x: float, z: float) -> float:
	var fx := clampf((x - ORG) / STEP, 0.0, N - 1.001); var fz := clampf((z - ORG) / STEP, 0.0, N - 1.001)
	var i := int(fx); var j := int(fz)
	fx -= i; fz -= j
	var k := j * N + i
	return lerpf(lerpf(H[k], H[k + 1], fx), lerpf(H[k + N], H[k + N + 1], fx), fz)

func on_ice(x: float, z: float) -> bool: return x < -18.0 and height(x, z) < ICE_Y
func ground(x: float, z: float) -> float:
	var h := height(x, z)
	return maxf(h, ICE_Y) if x < -18.0 else h
func normal(x: float, z: float) -> Vector3:
	return Vector3(ground(x - 0.5, z) - ground(x + 0.5, z), 1.0, ground(x, z - 0.5) - ground(x, z + 0.5)).normalized()
func at(x: float, z: float, up := 0.0) -> Vector3: return Vector3(x, ground(x, z) + up, z)

func _build_ground() -> void:
	snow_mat = ShaderMaterial.new(); snow_mat.shader = preload("res://shaders/snow.gdshader")
	snow_mat.set_shader_parameter("noise_tex", G.noise_tex)
	snow_mat.set_shader_parameter("trail", G.trails.get_texture())
	snow_mat.set_shader_parameter("trail_px", 1.0 / G.trails.px)
	var C := 22
	for cj in 10: for ci in 10:
		var st_v := PackedVector3Array(); var st_n := PackedVector3Array(); var st_i := PackedInt32Array()
		for j in C + 1: for i in C + 1:
			var gi := ci * C + i; var gj := cj * C + j
			var x := ORG + gi * STEP; var z := ORG + gj * STEP
			st_v.append(Vector3(x, H[gj * N + gi], z))
			var l := H[gj * N + maxi(gi - 1, 0)]; var r := H[gj * N + mini(gi + 1, N - 1)]
			var u := H[maxi(gj - 1, 0) * N + gi]; var d := H[mini(gj + 1, N - 1) * N + gi]
			st_n.append(Vector3(l - r, STEP * 2.0, u - d).normalized())
		for j in C: for i in C:
			var q := j * (C + 1) + i
			st_i.append_array([q, q + 1, q + C + 2, q, q + C + 2, q + C + 1])
		var arr := []; arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = st_v; arr[Mesh.ARRAY_NORMAL] = st_n; arr[Mesh.ARRAY_INDEX] = st_i
		var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		m.surface_set_material(0, snow_mat)
		var mi := MeshInstance3D.new(); mi.mesh = m; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

func _build_pond() -> void:
	ice_mat = ShaderMaterial.new(); ice_mat.shader = preload("res://shaders/ice.gdshader")
	ice_mat.set_shader_parameter("noise_tex", G.noise_tex)
	ice_mat.set_shader_parameter("trail", G.trails.get_texture())
	var p := PlaneMesh.new(); p.size = Vector2(38, 30)
	var mi := MeshInstance3D.new(); mi.mesh = p; mi.material_override = ice_mat
	mi.position = Vector3(-36, ICE_Y, 2); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

# ---------------------------------------------------------------- colliders
func _cell(x: float, z: float) -> Vector2i: return Vector2i(floori(x / 8.0), floori(z / 8.0))
func circle(x: float, z: float, r: float, h: float, kind := "solid", ref: Variant = null) -> Dictionary:
	var o := {"x": x, "z": z, "r": r, "h": ground(x, z) + h, "kind": kind, "ref": ref}
	circles.append(o)
	for dx in range(-1, 2): for dz in range(-1, 2):
		var k := _cell(x + dx * (r + 0.6), z + dz * (r + 0.6))
		if not _grid.has(k): _grid[k] = []
		if not _grid[k].has(o): _grid[k].append(o)
	return o
func obox(x: float, z: float, hx: float, hz: float, yaw: float, h: float, kind := "solid", ref: Variant = null) -> Dictionary:
	var o := {"x": x, "z": z, "hx": hx, "hz": hz, "c": cos(yaw), "s": sin(yaw), "h": ground(x, z) + h, "kind": kind, "ref": ref}
	boxes.append(o); return o
func dyn_circle(x: float, z: float, r: float, h: float, kind: String, ref: Variant) -> Dictionary:
	var o := {"x": x, "z": z, "r": r, "h": ground(x, z) + h, "kind": kind, "ref": ref}
	dyn.append(o); return o

static func _box_local(b: Dictionary, x: float, z: float) -> Vector2:
	var dx: float = x - b.x; var dz: float = z - b.z
	return Vector2(dx * b.c - dz * b.s, dx * b.s + dz * b.c)
static func _box_world(b: Dictionary, l: Vector2) -> Vector2:
	return Vector2(b.x + l.x * b.c + l.y * b.s, b.z - l.x * b.s + l.y * b.c)

## Slide a body of radius r out of anything solid.
func push_out(p: Vector3, r: float) -> Vector3:
	var near: Array = _grid.get(_cell(p.x, p.z), [])
	for lst: Array in [near, dyn]:
		for o: Dictionary in lst:
			if p.y > o.h: continue
			var dx: float = p.x - o.x; var dz: float = p.z - o.z; var rr: float = o.r + r
			var d2 := dx * dx + dz * dz
			if d2 < rr * rr:
				var d := sqrt(d2)
				if d < 0.001: p.x += rr; continue
				p.x = o.x + dx / d * rr; p.z = o.z + dz / d * rr
	for b: Dictionary in boxes:
		if absf(p.x - b.x) > b.hx + b.hz + r or absf(p.z - b.z) > b.hx + b.hz + r or p.y > b.h: continue
		var l := _box_local(b, p.x, p.z)
		var q := Vector2(clampf(l.x, -b.hx, b.hx), clampf(l.y, -b.hz, b.hz))
		var e := l - q
		var dl := e.length()
		if dl > r: continue
		if dl > 0.0001: l = q + e / dl * r
		elif b.hx - absf(l.x) < b.hz - absf(l.y): l.x = signf(l.x) * (b.hx + r)
		else: l.y = signf(l.y) * (b.hz + r)
		var w := _box_world(b, l)
		p.x = w.x; p.z = w.y
	var v := Vector2(p.x - HOME.x, p.z - HOME.y)
	if v.length() > REACH: v = v.normalized() * REACH; p.x = HOME.x + v.x; p.z = HOME.y + v.y
	return p

## What does a snowball at p touch? Returns the collider or {}.
func touch(p: Vector3, r: float) -> Dictionary:
	for lst: Array in [_grid.get(_cell(p.x, p.z), []), dyn]:
		for o: Dictionary in lst:
			if p.y > o.h + r * 0.5: continue
			var dx: float = p.x - o.x; var dz: float = p.z - o.z; var rr: float = o.r + r
			if o.kind == "tree":  # canopies are wide low down and narrow at the top
				var k := clampf((o.h - p.y) / 5.0, 0.0, 1.0)
				rr = maxf(rr, o.ref.wide * k) if p.y > ground(o.x, o.z) + 0.8 else rr
			if dx * dx + dz * dz < rr * rr: return o
	for b: Dictionary in boxes:
		if p.y > b.h + r: continue
		var l := _box_local(b, p.x, p.z)
		if absf(l.x) < b.hx + r and absf(l.y) < b.hz + r: return b
	return {}

## True when a straight line is blocked (used by the AI and the camera).
func blocked(a: Vector3, b: Vector3) -> bool:
	var n := int(a.distance_to(b) / 0.45) + 1
	for i in range(1, n):
		var p := a.lerp(b, float(i) / n)
		if ground(p.x, p.z) > p.y or not touch(p, 0.02).is_empty(): return true
	return false

# ---------------------------------------------------------------- village
const LOG := Color("7a5138"); const LOG2 := Color("8c6044"); const DARK := Color("4a3226"); const STONE := Color("8d8a92"); const PANE := Color("ffcf7a")

func _build_village() -> void:
	var S := MK.new()     # everything static that does not glow at night only
	var W := MK.new()     # windows & lamp glass (their glow follows the evening)
	for d: Array in [[-16.5, 9.5, -2.1, 3.0, Color("b5524a")], [1.0, 19.0, 3.05, 3.4, Color("4b7f77")], [16.5, 13.5, 2.35, 2.9, Color("c98a3c")], [-16.5, -14.5, -0.85, 2.8, Color("5a6ca8")]]:
		_cabin(S, W, d[0], d[1], d[2], d[3], d[4])
	_cocoa_hut(S, W)
	_campfire(S)
	_big_pine(S, W)
	_sled_station(S)
	_arena_dressing(S)
	# benches by the pond & lookout
	for b: Array in [[-21.0, -2.5, -1.4], [-24.0, 12.0, -0.9], [-27, -34, 2.4], [10.5, -51.0, 3.3]]:
		_bench(S, b[0], b[1], b[2])
	# lamp posts and garlands around the green
	var posts := [Vector2(-10, 4), Vector2(-5.5, 11), Vector2(7, 11), Vector2(12, 4.5), Vector2(12.5, -4), Vector2(3, -12), Vector2(-12.5, -9)]
	for p: Vector2 in posts: _lamp(S, W, p.x, p.y)
	_garland(S, W, posts[0], posts[1]); _garland(S, W, posts[1], posts[2]); _garland(S, W, posts[2], posts[3]); _garland(S, W, posts[3], posts[4])
	for p: Vector2 in [Vector2(20, -3.5), Vector2(-19.5, 2.5), Vector2(-2, -17), Vector2(20.5, 4)]: _lamp(S, W, p.x, p.y)
	# split-rail fences
	_fence(S, [Vector2(-22, 15), Vector2(-17, 18), Vector2(-11, 18.5)]); _fence(S, [Vector2(9, 21), Vector2(14, 20), Vector2(20, 18)])
	_fence(S, [Vector2(-4, -16), Vector2(-7, -19), Vector2(-12, -21)])
	# little boulders with snow caps
	var rng := RandomNumberGenerator.new(); rng.seed = 5
	for i in 34:
		var a := rng.randf() * TAU; var r := rng.randf_range(22, 58)
		var x := HOME.x + cos(a) * r; var z := HOME.y + sin(a) * r
		if _reserved(x, z, 2.0): continue
		var s := rng.randf_range(0.4, 1.25)
		S.ball(at(x, z, s * 0.15), Vector3(s, s * 0.7, s * 0.85), STONE.darkened(rng.randf() * 0.25), 12, 0, 1, Vector3(0, a * 3, 0))
		circle(x, z, s * 0.8, s * 0.8)
	add_child(S.node(G.soft_mat))
	var wm := G.soft(0.0)
	var wn := W.node(wm, false); add_child(wn)
	glow_mats.append(wm)

func _reserved(x: float, z: float, m: float) -> bool:
	var p := Vector2(x, z)
	if p.length() < 20 + m or p.distance_to(Vector2(0, 14)) < 13 + m: return true
	if absf(x - ARENA.x) < 18 + m and absf(z - ARENA.y) < 14.5 + m: return true
	if Vector2((x + 36) / 17.0, (z - 2) / 13.5).length() < 1.0 + m * 0.05: return true
	if absf(x - HILL_TOP.x) < 7.5 + m and z < -8: return true
	for c: Vector2 in [Vector2(-16.5, 9.5), Vector2(16.5, 13.5), Vector2(-16.5, -14.5), Vector2(-27, -34), Vector2(0, 40)]:
		if p.distance_to(c) < 5.5 + m: return true
	# keep the footpaths open
	for s: Array in [[Vector2(12, 0), Vector2(20, 0)], [Vector2(-10, 0), Vector2(-22, 1)], [Vector2(0, 20), Vector2(0, 40)], [Vector2(-10, -12), Vector2(-27, -33)]]:
		if Geometry2D.get_closest_point_to_segment(p, s[0], s[1]).distance_to(p) < 2.0 + m: return true
	return false

func _xf(x: float, z: float, yaw: float, up := 0.0) -> Transform3D: return Transform3D(Basis(Vector3.UP, yaw), at(x, z, up))

func _cabin(S: MK, W: MK, x: float, z: float, yaw: float, w: float, accent: Color) -> void:
	var c := MK.new(); var g := MK.new()
	var d := 2.4; var wall := 2.1
	c.box(Transform3D(Basis(), Vector3(0, 0.12, 0)), Vector3(w + 0.25, 0.3, d + 0.25), 0.1, STONE)
	c.box(Transform3D(Basis(), Vector3(0, 0.4 + wall / 2, 0)), Vector3(w - 0.12, wall / 2 + 0.1, d - 0.12), 0.05, DARK)
	for k in 7:                                     # stacked logs, notched at the corners
		var y := 0.55 + k * 0.3
		var cc := LOG if k % 2 == 0 else LOG2
		for s: float in [-1.0, 1.0]:
			c.cyl(Vector3(-w - 0.28, y, s * d), Vector3(w + 0.28, y, s * d), 0.165, 0.165, cc, 9, 0, 0.6)
			c.cyl(Vector3(s * w, y + 0.12, -d - 0.28), Vector3(s * w, y + 0.12, d + 0.28), 0.165, 0.165, cc.darkened(0.06), 9, 0, 0.6)
	# gables and roof (ridge along x), with a duvet of snow
	var top := 0.4 + wall + 0.12; var rise := 1.75
	for s: float in [-1.0, 1.0]:
		c.quad(Vector3(s * (w - 0.02), top, -d), Vector3(s * (w - 0.02), top, d), Vector3(s * (w - 0.02), top + rise, 0.01), Vector3(s * (w - 0.02), top + rise, -0.01), LOG2)
		c.quad(Vector3(s * (w - 0.03), top, d), Vector3(s * (w - 0.03), top, -d), Vector3(s * (w - 0.03), top + rise, -0.01), Vector3(s * (w - 0.03), top + rise, 0.01), LOG2)
	var ang := atan2(rise, d); var sl := Vector2(d, rise).length() / 2.0 + 0.32
	for s: float in [-1.0, 1.0]:
		var b := Basis(Vector3.RIGHT, s * ang)
		var mid := Vector3(0, top + rise / 2 - 0.08, s * (d / 2 + 0.16))
		c.box(Transform3D(b, mid), Vector3(w + 0.55, 0.07, sl), 0.05, accent.darkened(0.25))
		c.box(Transform3D(b, mid + b.y * 0.23), Vector3(w + 0.62, 0.21, sl + 0.05), 0.19, G.SNOW, 0, 0, 7, 0.09)
	# chimney
	c.box(Transform3D(Basis(), Vector3(w * 0.5, top + rise + 0.1, -0.7)), Vector3(0.36, 0.95, 0.36), 0.06, STONE.lerp(Color("9a6455"), 0.5))
	c.box(Transform3D(Basis(), Vector3(w * 0.5, top + rise + 1.08, -0.7)), Vector3(0.44, 0.12, 0.44), 0.09, G.SNOW)
	# door, porch and wreath on the +z side
	c.box(Transform3D(Basis(), Vector3(0, 1.2, d + 0.14)), Vector3(0.52, 0.9, 0.08), 0.05, accent)
	c.torus(Vector3(0, 1.55, d + 0.27), 0.2, 0.065, Color("3f6b4a"), 16, 6, 0, 0.5, Vector3(PI / 2, 0, 0)); c.ball(Vector3(0, 1.36, d + 0.33), Vector3(0.07, 0.05, 0.04), Color("d9534a"), 8)
	c.ball(Vector3(0.36, 1.15, d + 0.25), Vector3.ONE * 0.045, Color("e8c25a"), 8)
	c.box(Transform3D(Basis(), Vector3(0, 0.22, d + 0.75)), Vector3(1.1, 0.12, 0.6), 0.07, LOG2, 0, 0.8)
	for s: float in [-1.0, 1.0]:
		c.cyl(Vector3(s * 1.0, 0.2, d + 1.2), Vector3(s * 1.0, 2.35, d + 1.2), 0.07, 0.07, LOG)
	c.box(Transform3D(Basis(Vector3.RIGHT, 0.22), Vector3(0, 2.46, d + 0.72)), Vector3(1.3, 0.06, 0.78), 0.05, accent.darkened(0.25))
	c.box(Transform3D(Basis(Vector3.RIGHT, 0.22), Vector3(0, 2.6, d + 0.74)), Vector3(1.34, 0.13, 0.8), 0.12, G.SNOW, 0, 0, 4, 0.05)
	# windows
	for p: Array in [[Vector3(-w * 0.62, 1.55, d + 0.17), 0.0], [Vector3(w * 0.62, 1.55, d + 0.17), 0.0], [Vector3(w + 0.17, 1.55, 0.3), PI / 2], [Vector3(-w - 0.17, 1.55, -0.2), -PI / 2], [Vector3(0.2, 1.55, -d - 0.17), PI]]:
		var t := Transform3D(Basis(Vector3.UP, p[1]), p[0])
		g.box(t, Vector3(0.40, 0.40, 0.03), 0.02, PANE, 1.0)
		for s: float in [-1.0, 1.0]:
			c.box(t * Transform3D(Basis(), Vector3(s * 0.43, 0, 0.02)), Vector3(0.05, 0.48, 0.05), 0.02, Color("e9dcc3")); c.box(t * Transform3D(Basis(), Vector3(0, s * 0.43, 0.02)), Vector3(0.48, 0.05, 0.05), 0.02, Color("e9dcc3"), 0, 1)
			c.box(t * Transform3D(Basis(), Vector3(s * 0.68, 0, 0.0)), Vector3(0.17, 0.46, 0.035), 0.02, accent)
		c.box(t * Transform3D(Basis(), Vector3(0, 0, 0.03)), Vector3(0.025, 0.42, 0.03), 0.01, Color("e9dcc3")); c.box(t * Transform3D(Basis(), Vector3(0, 0, 0.03)), Vector3(0.42, 0.025, 0.03), 0.01, Color("e9dcc3"))
		c.box(t * Transform3D(Basis(), Vector3(0, -0.44, 0.13)), Vector3(0.5, 0.07, 0.12), 0.06, G.SNOW)
	# fairy lights along the eaves
	var cols := [Color("ff8f6b"), Color("ffd36b"), Color("8fd6a0"), Color("7fb8ff"), Color("ff9ec2")]
	for k in 17:
		var xx := lerpf(-w - 0.5, w + 0.5, k / 16.0)
		g.ball(Vector3(xx, top - 0.27 - 0.06 * absf(sin(k * PI / 4)), d + 0.48), Vector3.ONE * 0.06, cols[k % 5], 6, 1.6)
	var xf := _xf(x, z, yaw)
	S.append(c, xf); W.append(g, xf)
	obox(x, z, w + 0.25, d + 0.25, yaw, 3.6)
	var chim := xf * Vector3(w * 0.5, top + rise + 1.3, -0.7); chimneys.append(chim)
	_glow_light(xf * Vector3(0, 1.7, d + 1.4), Color("ffb765"), 1.5, 7.0)
	for s: float in [-1.0, 1.0]:
		var pp := xf * Vector3(s * 1.0, 0, d + 1.2); circle(pp.x, pp.z, 0.1, 2.3)

func _cocoa_hut(S: MK, W: MK) -> void:
	var c := MK.new(); var g := MK.new()
	var red := Color("c4554a"); var cream := Color("f1e4c8")
	c.box(Transform3D(Basis(), Vector3(0, 0.5, 0.55)), Vector3(1.35, 0.52, 0.28), 0.06, LOG2)
	c.box(Transform3D(Basis(), Vector3(0, 1.05, 0.6)), Vector3(1.5, 0.06, 0.42), 0.05, Color("a87a55"))
	c.box(Transform3D(Basis(), Vector3(0, 1.15, -0.75)), Vector3(1.35, 1.15, 0.08), 0.05, LOG)
	for s: float in [-1.0, 1.0]:
		c.box(Transform3D(Basis(), Vector3(s * 1.33, 1.15, -0.1)), Vector3(0.06, 1.15, 0.7), 0.04, LOG)
		c.cyl(Vector3(s * 1.36, 0, 0.85), Vector3(s * 1.36, 2.3, 0.85), 0.06, 0.06, cream)
	var b := Basis(Vector3.RIGHT, 0.32)
	for k in 9: c.box(Transform3D(b, Vector3((k - 4) * 0.345, 2.42, 0.25)), Vector3(0.175, 0.045, 1.35), 0.03, red if k % 2 == 0 else cream)
	c.box(Transform3D(b, Vector3(0, 2.58, 0.0)), Vector3(1.6, 0.15, 1.05), 0.14, G.SNOW, 0, 0, 6, 0.07)
	for k in 9: c.ball(Vector3((k - 4) * 0.345, 1.99, 1.53), Vector3(0.17, 0.12, 0.04), red if k % 2 == 0 else cream, 10)
	# mugs, a copper pot, a sign shaped like a mug
	for k in 4: _mug(c, Vector3(-1.05 + k * 0.26, 1.11, 0.72), [Color("e8c25a"), Color("6fa3c9"), Color("d9736a"), Color("7fae83")][k], 1.0)
	c.lathe([Vector2(0.001, 0), Vector2(0.22, 0.02), Vector2(0.27, 0.14), Vector2(0.24, 0.3), Vector2(0.27, 0.33), Vector2(0.24, 0.33), Vector2(0.001, 0.29)], Transform3D(Basis(), Vector3(0.62, 1.11, 0.55)), Color("c47a4a"), 18)
	c.cyl(Vector3(0, 2.75, 0.75), Vector3(0, 3.0, 0.75), 0.04, 0.04, LOG)
	_mug(c, Vector3(0, 2.98, 0.75), cream, 3.4)
	g.ball(Vector3(0, 2.0, 0.35), Vector3(0.11, 0.14, 0.11), Color("ffcf7a"), 10, 2.0)
	var xf := _xf(COCOA.x, COCOA.y, 0.93)
	S.append(c, xf); W.append(g, xf)
	obox(COCOA.x, COCOA.y, 1.5, 0.95, 0.93, 2.6)
	_glow_light(xf * Vector3(0, 1.8, 1.0), Color("ffc27a"), 1.6, 6.0)

static func _mug(c: MK, p: Vector3, col: Color, k: float) -> void:
	c.lathe([Vector2(0.001, 0), Vector2(0.055 * k, 0.0), Vector2(0.065 * k, 0.02 * k), Vector2(0.068 * k, 0.13 * k), Vector2(0.058 * k, 0.13 * k), Vector2(0.056 * k, 0.112 * k)], Transform3D(Basis(), p), col, 14)
	c.lathe([Vector2(0.057 * k, 0.111 * k), Vector2(0.001, 0.114 * k)], Transform3D(Basis(), p), Color("5a3526"), 14)
	c.torus(p + Vector3(0.08 * k, 0.068 * k, 0), 0.035 * k, 0.011 * k, col, 12, 6, 0, 0, Vector3(PI / 2, 0, 0))
	for m: Vector3 in [Vector3(0.015, 0.12, 0.015), Vector3(-0.02, 0.12, -0.008)]: c.box(Transform3D(Basis(Vector3.UP, 0.5), p + m * k), Vector3(0.015, 0.011, 0.015) * k, 0.006 * k, Color("fff7ea"))

func _campfire(S: MK) -> void:
	for k in 11:
		var a := TAU * k / 11.0
		S.ball(at(cos(a) * 0.95, sin(a) * 0.95, 0.08), Vector3(0.24, 0.19, 0.2), STONE.darkened(0.1 + 0.15 * (k % 3) / 2.0), 10, 0, 0.6, Vector3(0, a, 0))
	S.ball(at(0, 0, -0.02), Vector3(0.85, 0.08, 0.85), Color("3a2c2a"), 14)
	for k in 6:
		var a := TAU * k / 6.0 + 0.3
		S.cyl(at(cos(a) * 0.62, sin(a) * 0.62, 0.08), at(cos(a + 2.7) * 0.12, sin(a + 2.7) * 0.12, 0.62), 0.09, 0.075, DARK if k % 2 else Color("5c3a28"), 8, 0.02)
	circle(0, 0, 1.05, 0.8, "fire")
	for k in 4:
		var a := PI / 4 + k * PI / 2
		var p := Vector3(cos(a) * 2.9, 0, sin(a) * 2.9)
		var t := Vector3(-sin(a), 0, cos(a))
		S.cyl(at(p.x, p.z, 0.2) - t * 0.95, at(p.x, p.z, 0.2) + t * 0.95, 0.24, 0.24, LOG2, 12, 0, 0.75)
		for s: float in [-0.45, 0.45]: seats.append(at(p.x, p.z, 0.0) + t * s)
		for s: float in [-0.7, 0.0, 0.7]: circle(p.x + t.x * s, p.z + t.z * s, 0.26, 0.45, "seat")
	for k in 4:
		var f := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(1.5, 1.9) * [1.0, 0.8, 0.62, 0.85][k]; q.center_offset = Vector3(0, q.size.y / 2, 0)
		f.mesh = q; f.position = at([0.0, 0.18, -0.2, -0.05][k], [0.0, 0.12, 0.1, -0.2][k], 0.08)
		var m := ShaderMaterial.new(); m.shader = preload("res://shaders/flame.gdshader"); m.set_shader_parameter("noise_tex", G.noise_tex); m.set_shader_parameter("seed", k * 0.37)
		f.material_override = m; f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(f)
	fire_light = OmniLight3D.new(); fire_light.position = at(0, 0, 1.15); fire_light.light_color = Color("ff9a4a"); fire_light.omni_range = 13.0; fire_light.omni_attenuation = 1.3
	fire_light.shadow_enabled = true; fire_light.shadow_bias = 0.08
	add_child(fire_light)

func _big_pine(S: MK, W: MK) -> void:
	var p := at(BIG_PINE.x, BIG_PINE.y)
	var xf := Transform3D(Basis(), p)
	S.cyl(p, p + Vector3(0, 2.2, 0), 0.42, 0.3, DARK, 12)
	var cols := [Color("ffd36b"), Color("ff8f6b"), Color("8fd6ff"), Color("ffe9b0"), Color("ff9ec2")]
	var h := 1.1
	for k in 6:
		var r := 3.1 - k * 0.47; var th := 2.35 - k * 0.14
		S.lathe([Vector2(0.05, h + 0.25), Vector2(r * 0.72, h + 0.12), Vector2(r, h - 0.18), Vector2(r * 0.93, h + 0.1), Vector2(r * 0.55, h + th * 0.45), Vector2(r * 0.2, h + th * 0.85), Vector2(0.01, h + th)], xf, Color("2f5f4c").lightened(k * 0.02), 40, 0, 0.62, 10, 0.07)
		for q in 13 - k * 2:
			var a := TAU * q / (13 - k * 2) + k * 0.7
			W.ball(p + Vector3(cos(a) * r * 0.965, h - 0.02 + 0.1 * sin(q * 2.0), sin(a) * r * 0.965), Vector3.ONE * 0.085, cols[(q + k) % 5], 7, 1.8)
		h += th * 0.56
	# a star on top
	var tip := p + Vector3(0, h + 1.05, 0)
	for k in 5:
		var a := PI / 2 + TAU * k / 5
		W.cyl(tip, tip + Vector3(cos(a) * 0.42, sin(a) * 0.42, 0), 0.14, 0.01, Color("ffd873"), 6, 2.2)
	circle(BIG_PINE.x, BIG_PINE.y, 1.0, 7.0, "bigpine")
	_glow_light(p + Vector3(-2.6, 1.6, 2.6), Color("ffc98a"), 1.2, 8.0)

func _sled_station(S: MK) -> void:
	var p := HILL_TOP
	_sign(S, p.x + 3.2, p.y + 1.5, 2.9, Color("5f86d1")); _sign(S, 7.6, -15.0, 0.5, Color("d9534a"))
	for k in 5:                                    # flags down the run
		for s: float in [-1.0, 1.0]:
			var z := -46.0 + k * 7.0; var x := HILL_TOP.x + s * 6.0
			var q := at(x, z)
			S.cyl(q, q + Vector3(0, 1.5, 0), 0.035, 0.03, Color("e9dcc3"), 6)
			S.quad(q + Vector3(0, 1.5, 0), q + Vector3(0, 1.12, 0), q + Vector3(0.5, 1.28, 0.05), q + Vector3(0.5, 1.33, 0.05), G.WARM if (k % 2 == 0) else G.COOL)
			S.quad(q + Vector3(0.5, 1.33, 0.05), q + Vector3(0.5, 1.28, 0.05), q + Vector3(0, 1.12, 0), q + Vector3(0, 1.5, 0), G.WARM if (k % 2 == 0) else G.COOL)

func _sign(S: MK, x: float, z: float, yaw: float, col: Color) -> void:
	var xf := _xf(x, z, yaw); var c := MK.new()
	c.cyl(Vector3(0, 0, 0), Vector3(0, 1.45, 0), 0.07, 0.06, LOG)
	c.box(Transform3D(Basis(Vector3.FORWARD, 0.04), Vector3(0, 1.15, 0.07)), Vector3(0.52, 0.24, 0.04), 0.03, LOG2)
	c.box(Transform3D(Basis(Vector3.FORWARD, 0.04), Vector3(0, 1.41, 0.07)), Vector3(0.54, 0.06, 0.09), 0.055, G.SNOW)
	c.tube([Vector3(-0.3, 1.06, 0.12), Vector3(0.15, 1.06, 0.12), Vector3(0.27, 1.1, 0.12), Vector3(0.3, 1.2, 0.12)], 0.022, col); c.tube([Vector3(-0.25, 1.17, 0.12), Vector3(0.2, 1.17, 0.12)], 0.02, col)
	S.append(c, xf); circle(x, z, 0.12, 1.4)

func _bench(S: MK, x: float, z: float, yaw: float) -> void:
	var c := MK.new()
	c.box(Transform3D(Basis(), Vector3(0, 0.42, 0)), Vector3(0.85, 0.05, 0.24), 0.04, LOG2, 0, 0.9)
	c.box(Transform3D(Basis(Vector3.RIGHT, -0.2), Vector3(0, 0.78, -0.27)), Vector3(0.85, 0.16, 0.035), 0.03, LOG2, 0, 1)
	for s: float in [-0.65, 0.65]:
		c.box(Transform3D(Basis(), Vector3(s, 0.2, 0)), Vector3(0.05, 0.22, 0.22), 0.03, DARK); c.box(Transform3D(Basis(Vector3.RIGHT, -0.2), Vector3(s, 0.66, -0.25)), Vector3(0.04, 0.3, 0.03), 0.02, DARK)
	S.append(c, _xf(x, z, yaw)); circle(x, z, 0.45, 0.6, "bench")

func _lamp(S: MK, W: MK, x: float, z: float) -> void:
	var p := at(x, z)
	var iron := Color("3c4256")
	S.cyl(p, p + Vector3(0, 0.35, 0), 0.14, 0.09, iron); S.cyl(p + Vector3(0, 0.3, 0), p + Vector3(0, 2.7, 0), 0.05, 0.04, iron)
	S.torus(p + Vector3(0, 2.35, 0), 0.07, 0.03, iron, 10, 6)
	S.cyl(p + Vector3(0, 2.68, 0), p + Vector3(0, 2.76, 0), 0.16, 0.17, iron); S.lathe([Vector2(0.24, 3.1), Vector2(0.2, 3.16), Vector2(0.001, 3.34)], Transform3D(Basis(), p), iron, 10)
	S.lathe([Vector2(0.001, 3.12), Vector2(0.235, 3.15), Vector2(0.21, 3.27), Vector2(0.09, 3.38), Vector2(0.001, 3.4)], Transform3D(Basis(), p), G.SNOW, 12)
	W.lathe([Vector2(0.12, 2.76), Vector2(0.17, 2.92), Vector2(0.16, 3.1)], Transform3D(Basis(), p), Color("ffd58a"), 10, 1.7)
	circle(x, z, 0.1, 3.2, "lamp")
	_glow_light(p + Vector3(0, 2.75, 0), Color("ffc27a"), 1.5, 8.0)

func _garland(S: MK, W: MK, a2: Vector2, b2: Vector2) -> void:
	var a := at(a2.x, a2.y, 3.2); var b := at(b2.x, b2.y, 3.2)
	var pts := []
	for k in 17:
		var t := k / 16.0
		pts.append(a.lerp(b, t) - Vector3(0, 0.55 * 4 * t * (1 - t), 0))
	S.tube(pts, 0.012, Color("33404a"), 4)
	var cols := [Color("ffd36b"), Color("ff8f6b"), Color("8fd6a0"), Color("8fc4ff"), Color("ff9ec2")]
	for k in range(1, 16): W.ball(pts[k] - Vector3(0, 0.07, 0), Vector3(0.055, 0.075, 0.055), cols[k % 5], 7, 1.7)

func _fence(S: MK, pts: Array) -> void:
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]; var b: Vector2 = pts[i + 1]
		var n := int(a.distance_to(b) / 1.7) + 1
		for k in n:
			var p := a.lerp(b, float(k) / n); var q := a.lerp(b, float(k + 1) / n)
			S.cyl(at(p.x, p.y, -0.1), at(p.x, p.y, 0.95), 0.075, 0.065, LOG, 7, 0, 1); S.ball(at(p.x, p.y, 0.97), Vector3(0.1, 0.06, 0.1), G.SNOW, 8)
			for y: float in [0.38, 0.72]: S.cyl(at(p.x, p.y, y), at(q.x, q.y, y + 0.03), 0.045, 0.04, LOG2, 6, 0, 1)
			for m: float in [0.0, 0.5]: var r := p.lerp(q, m); circle(r.x, r.y, 0.3, 0.8, "fence")

func _arena_dressing(S: MK) -> void:
	# tall team banners and a brass bell on a frame
	for s: Array in [[-15.0, G.WARM], [15.0, G.COOL]]:
		for z: float in [-9.5, 9.5]:
			var p := at(ARENA.x + s[0], ARENA.y + z)
			S.cyl(p, p + Vector3(0, 3.4, 0), 0.06, 0.05, Color("e9dcc3"), 8); S.ball(p + Vector3(0, 3.45, 0), Vector3.ONE * 0.09, Color("e8c25a"), 8)
			S.box(Transform3D(Basis(), p + Vector3(0, 2.55, 0.42)), Vector3(0.03, 0.75, 0.38), 0.02, s[1]); S.ball(p + Vector3(0, 2.6, 0.42), Vector3(0.05, 0.2, 0.2), G.SNOW, 10)
			circle(p.x, p.z, 0.1, 3.0)
	var x := ARENA.x - 18.5; var z := 6.0
	var c := MK.new()
	for s: float in [-0.55, 0.55]: c.cyl(Vector3(s, 0, 0), Vector3(s, 1.75, 0), 0.075, 0.07, LOG, 8, 0, 0.6)
	c.cyl(Vector3(-0.75, 1.72, 0), Vector3(0.75, 1.72, 0), 0.07, 0.07, LOG2, 8, 0, 1)
	c.box(Transform3D(Basis(), Vector3(0, 1.82, 0)), Vector3(0.72, 0.07, 0.11), 0.06, G.SNOW)
	S.append(c, _xf(x, z, PI / 2))
	circle(x, z - 0.55, 0.12, 1.7); circle(x, z + 0.55, 0.12, 1.7)
	bell = MK.new().lathe([Vector2(0.24, -0.42), Vector2(0.2, -0.34), Vector2(0.15, -0.16), Vector2(0.11, -0.05), Vector2(0.001, 0.0)], Transform3D(), Color("e0b04a"), 18, 0.12).lathe([Vector2(0.23, -0.42), Vector2(0.10, -0.1), Vector2(0.001, -0.08)], Transform3D(), Color("7a5a2a"), 14).ball(Vector3(0, -0.42, 0), Vector3.ONE * 0.055, DARK, 8).node(G.soft_mat)
	bell.position = at(x, z, 1.66); add_child(bell)
var bell: MeshInstance3D
var bell_swing := 0.0

func _glow_light(p: Vector3, col: Color, energy: float, rng: float) -> void:
	var l := OmniLight3D.new(); l.position = p; l.light_color = col.lerp(Color("ff9a3c"), 0.6); l.omni_range = rng; l.omni_attenuation = 1.2; l.set_meta("e", energy)
	l.distance_fade_enabled = true; l.distance_fade_begin = 38.0; l.distance_fade_length = 12.0
	add_child(l); lamps.append(l)

# ---------------------------------------------------------------- forest
static func pine_mesh(segs: int, layers: int) -> MK:
	var m := MK.new()
	m.cyl(Vector3(0, -0.3, 0), Vector3(0, 1.3, 0), 0.2, 0.15, Color("5a4032"), 7)
	var h := 0.75
	for k in layers:
		var f := float(k) / layers
		var r := lerpf(1.55, 0.55, f); var th := lerpf(1.75, 1.35, f) * 4.0 / layers
		var g := Color("33654f").lerp(Color("3f7a5a"), f)
		m.lathe([Vector2(0.04, h + 0.3), Vector2(r, h - 0.12)], Transform3D(), g.darkened(0.35), segs, 0, 0.0, 6 + k % 2, 0.1)
		m.lathe([Vector2(r, h - 0.12), Vector2(r * 0.9, h + 0.1), Vector2(r * 0.52, h + th * 0.45), Vector2(r * 0.2, h + th * 0.82), Vector2(0.01, h + th)], Transform3D(), g, segs, 0, 1.0, 6 + k % 2, 0.1)
		h += th * 0.58
	return m

func _build_forest() -> void:
	var mat := ShaderMaterial.new(); mat.shader = preload("res://shaders/tree.gdshader"); mat.set_shader_parameter("noise_tex", G.noise_tex)
	var rng := RandomNumberGenerator.new(); rng.seed = 21
	var near: Array = []; var far: Array = []
	var tries := 0
	while near.size() < 150 and tries < 6000:
		tries += 1
		var a := rng.randf() * TAU; var r := sqrt(rng.randf()) * 62.0
		var x := HOME.x + cos(a) * r; var z := HOME.y + sin(a) * r
		if _reserved(x, z, 1.6): continue
		if nz.get_noise_2d(x * 1.4 - 70, z * 1.4 + 20) < -0.08 and r < 50: continue
		var ok := true
		for o: Array in near: if Vector2(o[0] - x, o[1] - z).length() < 2.7: ok = false; break
		if ok: near.append([x, z, rng.randf_range(0.85, 1.75), rng.randf() * TAU, rng.randf()])
	for i in 720:
		var a := rng.randf() * TAU; var r := rng.randf_range(62.5, 90.0)
		var x := HOME.x + cos(a) * r; var z := HOME.y + sin(a) * r
		if absf(x) > 86 or absf(z) > 86: continue
		far.append([x, z, rng.randf_range(1.2, 2.5), rng.randf() * TAU, rng.randf()])
	for set_: Array in [[near, pine_mesh(22, 4), true], [far, pine_mesh(9, 3), false]]:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
		mm.mesh = (set_[1] as MK).mesh(mat); mm.instance_count = set_[0].size()
		var k := 0
		for o: Array in set_[0]:
			var s: float = o[2]
			mm.set_instance_transform(k, Transform3D(Basis(Vector3.UP, o[3]).scaled(Vector3(s, s * (0.92 + 0.25 * o[4]), s)), Vector3(o[0], height(o[0], o[1]) - 0.1, o[1])))
			mm.set_instance_custom_data(k, Color(1.0 if set_[2] else 0.82, 0, o[4], fmod(o[4] * 7.3, 1.0)))
			if set_[2]:
				var t := {"pos": at(o[0], o[1]), "mm": mm, "i": k, "snow": 1.0, "shake": 0.0, "ph": o[4], "tint": fmod(o[4] * 7.3, 1.0), "wide": 1.25 * s, "s": s}
				trees.append(t)
				circle(o[0], o[1], 0.28 * s, 4.6 * s, "tree", t)
			k += 1
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if set_[2] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

var _busy_trees: Array = []
func shake_tree(t: Dictionary) -> bool:
	var had: float = t.snow
	t.shake = 1.0
	if not _busy_trees.has(t): _busy_trees.append(t)
	if had > 0.5:
		t.snow = 0.0
		G.sfx.play("snowfall_tree", t.pos + Vector3.UP * 2, -2.0)
		for i in 46:
			var h: float = randf_range(0.8, 4.2) * t.s; var r: float = t.wide * (1.05 - h / (4.9 * t.s)); var a := randf() * TAU
			G.fx.emit(Fx.CLUMP if i % 3 == 0 else Fx.POWDER, t.pos + Vector3(cos(a) * r, h, sin(a) * r), Vector3(cos(a), 0, sin(a)) * randf_range(0.2, 0.9), randf_range(0.8, 1.5), randf_range(0.07, 0.16) if i % 3 == 0 else randf_range(0.4, 0.8), 3.4, 0.7, 0.4, Color(1, 1, 1, 0.8))
		return true
	return false

func _build_far() -> void:
	# paper-cut mountains, two layers deep
	for L: Array in [[150.0, 34.0, Color("aebbd6"), 3], [215.0, 62.0, Color("bcc6dd"), 9]]:
		var m := MK.new(); var n := FastNoiseLite.new(); n.seed = L[3]; n.frequency = 0.9
		var segs := 120
		var prev := Vector3.ZERO
		for i in segs + 1:
			var a := TAU * i / segs
			var h: float = L[1] * (0.42 + 0.58 * absf(n.get_noise_2d(cos(a) * 2.4, sin(a) * 2.4) * 1.5 + 0.35 * n.get_noise_2d(cos(a) * 9, sin(a) * 9)))
			var p := Vector3(cos(a) * L[0], h, sin(a) * L[0])
			if i > 0: m.quad(Vector3(prev.x, -14, prev.z), Vector3(p.x, -14, p.z), p, prev, L[2])
			prev = p
		var mat := StandardMaterial3D.new(); mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mat.cull_mode = BaseMaterial3D.CULL_DISABLED; mat.disable_fog = true
		mat.set_meta("deep", L[0] > 200); far_mats.append(mat)
		var mi := m.node(mat, false); mi.extra_cull_margin = 500; add_child(mi)
var far_mats: Array[StandardMaterial3D] = []

func _build_snowfall() -> void:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
	var q := QuadMesh.new(); q.size = Vector2.ONE; mm.mesh = q; mm.instance_count = 2600
	for i in mm.instance_count:
		mm.set_instance_transform(i, Transform3D()); mm.set_instance_custom_data(i, Color(randf(), randf(), randf(), randf()))
	flake_mat = ShaderMaterial.new(); flake_mat.shader = preload("res://shaders/snowfall.gdshader"); flake_mat.render_priority = 3
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = flake_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.custom_aabb = AABB(Vector3(-300, -100, -300), Vector3(600, 300, 600))
	add_child(mi)

# ---------------------------------------------------------------- light & sky
func _build_env() -> void:
	sun = DirectionalLight3D.new(); sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 62.0; sun.directional_shadow_split_1 = 0.25; sun.shadow_bias = 0.05; sun.shadow_normal_bias = 1.6; sun.shadow_opacity = 0.86; sun.shadow_blur = 1.4
	add_child(sun)
	env = Environment.new(); env.background_mode = Environment.BG_SKY
	sky_mat = ShaderMaterial.new(); sky_mat.shader = preload("res://shaders/sky.gdshader"); sky_mat.set_shader_parameter("noise_tex", G.noise_tex)
	var sky := Sky.new(); sky.sky_material = sky_mat; sky.radiance_size = Sky.RADIANCE_SIZE_32; sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.tonemap_white = 2.2; env.tonemap_exposure = 0.95
	env.fog_enabled = true; env.fog_mode = Environment.FOG_MODE_DEPTH; env.fog_depth_begin = 30.0; env.fog_depth_end = 290.0; env.fog_depth_curve = 0.95; env.fog_sky_affect = 0.0
	env.glow_enabled = true; env.glow_intensity = 0.55; env.glow_strength = 1.0; env.glow_bloom = 0.06; env.glow_hdr_threshold = 0.95; env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)

# t, top, mid, low, light colour, energy, ambient, ambient energy, fog, night
const KEYS := [
	[0.00, "5b97e0", "a9cbf0", "ffe3bd", "ffd3a0", 0.80, "8fb0ea", 0.52, "dfe0ec", 0.0],
	[0.22, "6796e4", "efbfd2", "ffc88f", "ffb676", 0.78, "8aa2e4", 0.50, "e9c3cc", 0.05],
	[0.36, "3c4a90", "b07fb2", "ff9a78", "ff8f6c", 0.50, "7480d0", 0.52, "a98cb6", 0.45],
	[0.44, "222e66", "5a5596", "c97a92", "c08ac0", 0.05, "5f6cbc", 0.52, "6d689c", 0.8],
	[0.52, "0c1a48", "263a80", "4a5ca0", "a3bcff", 0.36, "4a62c0", 0.50, "31447f", 1.0],
	[0.78, "0e1c4e", "28408a", "5266aa", "a3bcff", 0.36, "4a62c0", 0.50, "354b88", 1.0],
	[0.86, "3c5596", "a596be", "f3b6a4", "ffc0a0", 0.05, "7488d0", 0.52, "a598bd", 0.55],
	[0.94, "5c96e2", "c8d4ec", "ffe0c4", "ffddb4", 0.72, "90b0ea", 0.52, "e0dce6", 0.05],
	[1.00, "5b97e0", "a9cbf0", "ffe3bd", "ffd3a0", 0.80, "8fb0ea", 0.52, "dfe0ec", 0.0],
]

func set_time(t: float) -> void:
	tod = fposmod(t, 1.0)
	var a: Array = KEYS[0]; var b: Array = KEYS[1]
	for i in KEYS.size() - 1:
		if tod >= KEYS[i][0] and tod <= KEYS[i + 1][0]: a = KEYS[i]; b = KEYS[i + 1]; break
	var k: float = smoothstep(0.0, 1.0, (tod - a[0]) / (b[0] - a[0]))
	var mixc := func(i: int) -> Color: return Color(a[i]).lerp(Color(b[i]), k)
	night = lerpf(a[9], b[9], k)
	var top: Color = mixc.call(1); var mid: Color = mixc.call(2); var low: Color = mixc.call(3); var lc: Color = mixc.call(4); var amb: Color = mixc.call(6); var fog: Color = mixc.call(8)
	var moon := tod > 0.44 and tod < 0.86
	var el: float; var az: float
	if moon: el = lerpf(26, 40, sin((tod - 0.44) / 0.42 * PI)); az = lerpf(-60, 30, (tod - 0.44) / 0.42)
	else:
		var dt := tod + 0.14 if tod <= 0.44 else tod - 0.86
		el = lerpf(12, 31, sin(clampf(dt / 0.58, 0, 1) * PI)); az = lerpf(40, -62, dt / 0.58)
	sun.rotation_degrees = Vector3(-el, az + 160.0, 0)
	var dir := sun.basis.z
	sun.light_color = lc; sun.light_energy = lerpf(a[5], b[5], k)
	env.ambient_light_color = amb; env.ambient_light_energy = lerpf(a[7], b[7], k) * 1.05
	env.fog_light_color = fog; env.fog_light_energy = 1.0
	aurora = clampf(maxf(smoothstep(0.9, 1.0, night), finale), 0, 1) * (1.0 if night > 0.5 else 0.0)
	for p: Array in [["top", top], ["mid", mid], ["low", low], ["orb", Color("eaf0ff") if moon else lc.lightened(0.25)], ["orb_dir", dir], ["night", night], ["aurora", aurora]]: sky_mat.set_shader_parameter(p[0], p[1])
	ice_mat.set_shader_parameter("sky_low", low); ice_mat.set_shader_parameter("sky_high", top)
	RenderingServer.global_shader_parameter_set("g_ambient", amb); RenderingServer.global_shader_parameter_set("g_night", night)
	RenderingServer.global_shader_parameter_set("g_sun", lc * clampf(sun.light_energy, 0.15, 1.2))
	for m in far_mats: m.albedo_color = fog.lerp(mid, 0.75 if m.get_meta("deep") else 0.35).darkened(0.02 if m.get_meta("deep") else 0.10)

func _process(dt: float) -> void:
	_t += dt
	var mode: int = G.cfg.time
	if mode == 0: set_time(tod + dt / 960.0)
	else:
		var goal: float = [0.0, 0.19, 0.37, 0.64][mode]
		var d := goal - tod
		if d < -0.002: d += 1.0
		if absf(d) > 0.002: set_time(tod + minf(d, dt * 0.09))
	var f := sin(_t * 9.1) * 0.10 + sin(_t * 14.7 + 1.0) * 0.08 + sin(_t * 23.3) * 0.05
	fire_light.light_energy = (2.0 + night * 1.5) * (1.0 + f)
	for l in lamps: l.light_energy = l.get_meta("e") * lerpf(0.35, 1.7, smoothstep(0.0, 0.7, night))
	flake_mat.set_shader_parameter("amount", 0.45 + 0.3 * sin(_t * 0.03) + 0.25 * finale)
	if absf(bell_swing) > 0.001: bell_swing *= exp(-1.1 * dt); bell.rotation.z = sin(_t * 9.0) * bell_swing
	_smoke_t -= dt
	if _smoke_t <= 0.0:
		_smoke_t = 0.35
		for c in chimneys: G.fx.emit(Fx.SMOKE, c, Vector3(0.25 + randf() * 0.2, 0.75, 0.1), 5.0, 0.35, -0.02, 0.12, 1.7, Color(0.92, 0.92, 0.96, 0.42))
	_spark_t -= dt
	if _spark_t <= 0.0:
		_spark_t = randf_range(0.08, 0.3)
		G.fx.emit(Fx.SPARK, at(randf_range(-0.3, 0.3), randf_range(-0.3, 0.3), 0.7), Vector3(randf_range(-0.3, 0.3), randf_range(1.0, 2.2), randf_range(-0.3, 0.3)), randf_range(0.8, 1.8), 0.05, -0.2, 0.4, 0.0, Color(1.0, 0.62, 0.25))
	for i in range(_busy_trees.size() - 1, -1, -1):
		var t: Dictionary = _busy_trees[i]
		t.shake = maxf(0.0, t.shake - dt * 1.4); t.snow = minf(1.0, t.snow + dt / 70.0)
		t.mm.set_instance_custom_data(t.i, Color(t.snow, t.shake * t.shake * 4.0, t.ph, t.tint))
		if t.snow >= 1.0 and t.shake <= 0.0: _busy_trees.remove_at(i)
	for l: Dictionary in lanterns:
		l.t += dt
		var n: Node3D = l.node
		n.position += Vector3(sin(_t * 0.4 + l.ph) * 0.12, 0.62 + 0.2 * sin(l.ph), cos(_t * 0.3 + l.ph) * 0.12) * dt * smoothstep(0.0, 3.0, l.t)
		if n.position.y > 75: n.queue_free(); l.gone = true
	lanterns = lanterns.filter(func(l: Dictionary) -> bool: return not l.has("gone"))

func release_lanterns(n := 36) -> void:
	var mk := MK.new().lathe([Vector2(0.19, 0), Vector2(0.26, 0.18), Vector2(0.27, 0.42), Vector2(0.16, 0.58), Vector2(0.001, 0.62)], Transform3D(), Color("ffb35c"), 12, 1.5)
	var mat := G.soft(0.2); var mesh := mk.mesh(mat)
	for i in n:
		var a := randf() * TAU; var r := randf_range(3.0, 17.0)
		var mi := MeshInstance3D.new(); mi.mesh = mesh; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position = at(cos(a) * r, sin(a) * r, 0.8); add_child(mi)
		lanterns.append({"node": mi, "t": -randf() * 9.0, "ph": randf() * TAU})
