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
const CELL := 0.25               # ground voxels: this wide...
const RISE := 0.125              # ...and this tall
const PINES := [0.9, 1.1, 1.3, 1.5, 1.7]
const BAKED := "res://baked/hollow.dat"

var H := PackedFloat32Array(); var peak: Peak
var nz := FastNoiseLite.new()
var circles: Array = []          # {x,z,r,h,kind,ref}
var boxes: Array = []            # {x,z,hx,hz,c,s,h,kind,ref}
var roofs: Array = []            # what you can walk under, but nobody can fly through: boxes again
var dyn: Array = []              # moving or breakable colliders, same shapes as circles
var _grid := {}
var tod := 0.19                  # time of day, 0..1
var stage := -1.0               # the title has a light of its own, whatever the clock says. Below zero: none
func lend(light: float) -> void: if absf(light - stage) > 0.0005: stage = light; set_time(tod)
var night := 0.0; var sky_up := Color("6f8fd0"); var sky_low := Color("e8c8d8")      # as the light tracer sees it
var aurora := 0.0
var finale := 0.0
var hurry := -1.0               # a time of day the sky is on its way to, whatever the settings say
var air: Dictionary = Days.SKY.soft: set = _set_air
var mist := 0.35                 # how thick the low snow mist is
var sun: DirectionalLight3D
var env: Environment
var wenv: WorldEnvironment
var sky_mat: ShaderMaterial
var snow_mat: ShaderMaterial
var ice_mat: ShaderMaterial
var lamps: Array = []            # {p, col, e, r}: read by the ray tracer (Rays)
var parts: Array = []            # everything static: {key, mk, xf, s, rt}
var baked := {}                  # key -> mesh arrays, made by tools/bake.sh
var _meshes := {}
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
	peak = Peak.new(); add_child(peak); if not OS.get_cmdline_user_args().has("--heights"): peak.read(self)
	if FileAccess.file_exists(BAKED) and not OS.get_cmdline_user_args().has("--bake"):
		var f := FileAccess.open_compressed(BAKED, FileAccess.READ, FileAccess.COMPRESSION_ZSTD); if f: baked = f.get_var()
	_build_env()
	_build_ground()
	_build_pond()
	_build_village()
	_build_forest()
	_build_undergrowth()
	_build_far()
	_build_snowfall()
	if Peak.nx > 0: peak.build(self); peak.air_of(self)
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
	h = lerpf(Lane.LEVEL, h, smoothstep(0.0, 8.0, Lane.off(x, z)))      # a shelf in the hillside for Lantern Lane
	h = Station.level(x, z, h)      # and another one for the railway, once it has been baked: station.gd
	var pd := Vector2((x + 36.0) / 14.0, (z - 2.0) / 10.5).length() + nz.get_noise_2d(x * 2.2 + 40, z * 2.2) * 0.16
	return lerpf(-1.25, h, smoothstep(0.72, 1.22, pd))

func height(x: float, z: float) -> float:
	if z < Peak.SEAM and Peak.has(x, z): return Peak.height(x, z)
	var fx := clampf((x - ORG) / STEP, 0.0, N - 1.001); var fz := clampf((z - ORG) / STEP, 0.0, N - 1.001)
	var i := int(fx); var j := int(fz)
	fx -= i; fz -= j
	var k := j * N + i
	return lerpf(lerpf(H[k], H[k + 1], fx), lerpf(H[k + N], H[k + N + 1], fx), fz)

## Two questions: is this the pond (nothing is built, hidden or planted there)? And is it slippery?
func on_pond(x: float, z: float) -> bool: return x < -18.0 and z < Places.FAR and not House.has(x, z) and height(x, z) < ICE_Y
func on_ice(x: float, z: float) -> bool: return on_pond(x, z) and G.season.frozen()
func on_water(x: float, z: float) -> bool: return wade > 0.0 and on_pond(x, z) and Vector2((x + 36.0) / 14.0, (z - 2.0) / 10.5).length() < 1.3      # (there are other low places in the west, and no water in them)
var wade := 0.0                  # how deep you stand in the pond when it is open (season.gd)
func ground(x: float, z: float) -> float:
	if House.has(x, z): return House.floor_at(x, z)
	if z > Places.FAR: return G.places.away.ground(x, z) if G.places.away else 0.0
	if z > 42.0 and Station.has(x, z): return Station.up(x, z)
	var h := height(x, z)
	return maxf(h, ICE_Y - wade) if x < -18.0 else h
func normal(x: float, z: float) -> Vector3:
	if House.has(x, z): return Vector3.UP
	if z > Places.FAR: return G.places.away.normal(x, z) if G.places.away else Vector3.UP
	return Vector3(ground(x - 0.5, z) - ground(x + 0.5, z), 1.0, ground(x, z - 0.5) - ground(x, z + 0.5)).normalized()
func at(x: float, z: float, up := 0.0) -> Vector3: return Vector3(x, ground(x, z) + up, z)

func _build_ground() -> void:
	snow_mat = ShaderMaterial.new(); snow_mat.shader = preload("res://shaders/snow.gdshader")
	snow_mat.set_shader_parameter("noise_tex", G.noise_tex)
	snow_mat.set_shader_parameter("trail", G.trails.get_texture())
	snow_mat.set_shader_parameter("trail_px", 1.0 / G.trails.px)
	var nm := Image.create(N, N, false, Image.FORMAT_RGF)   # the smooth slope under the steps keeps hills readable
	for j in N: for i in N:
		var n := Vector3(H[j * N + maxi(i - 1, 0)] - H[j * N + mini(i + 1, N - 1)], STEP * 2.0, H[maxi(j - 1, 0) * N + i] - H[mini(j + 1, N - 1) * N + i]).normalized()
		nm.set_pixel(i, j, Color(n.x, n.z, 0))
	snow_mat.set_shader_parameter("slope", ImageTexture.create_from_image(nm)); snow_mat.set_shader_parameter("slope_rect", Vector4(ORG - STEP * 0.5, ORG - STEP * 0.5, N * STEP, N * STEP))
	for cj in 11: for ci in 11:
		if cj < 2 and ci > 4 and Peak.nx > 0: continue      # the mountain begins here: Peak.build
		var key := "ground_%d_%d" % [ci, cj]
		var arr: Array = baked[key] if baked.has(key) else ground_arrays(ci, cj)
		if (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).is_empty(): continue
		var mi := MeshInstance3D.new(); mi.mesh = Vox.build(arr, snow_mat); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

## Height of the snow you see: the smooth hollow, rounded to little steps.
func top(x: float, z: float) -> float:
	if House.has(x, z): return House.floor_at(x, z)
	if z > Places.FAR or z > 42.0 and Station.has(x, z): return ground(x, z)
	return floorf((height((floorf(x / CELL) + 0.5) * CELL, (floorf(z / CELL) + 0.5) * CELL) + 0.09) / RISE) * RISE

## How far the stepped snow stands above (or below) the smooth ground at p.
func lift(p: Vector3) -> float: return 0.0 if on_pond(p.x, p.z) else top(p.x, p.z) - ground(p.x, p.z)

## One 16 m square of stepped snow. Level patches become single rectangles.
func ground_arrays(ci: int, cj: int, cube := 0.0, skirt := 0.0) -> Array:
	var x0 := ORG + ci * 16.0; var z0 := ORG + cj * 16.0; var mid := Vector2(x0 + 8.0 - HOME.x, z0 + 8.0 - HOME.y).length()
	var c := cube if cube > 0.0 else (CELL if mid < 72.0 or Lane.off(x0 + 8.0, z0 + 8.0) < 12.0 else CELL * 4.0); var n := int(16.0 / c)
	var h := PackedFloat32Array(); h.resize((n + 2) * (n + 2))
	for j in n + 2: for i in n + 2: h[j * (n + 2) + i] = floorf((height(x0 + (i - 0.5) * c, z0 + (j - 0.5) * c) + 0.09) / RISE) * RISE if not Station.hole(x0 + (i - 0.5) * c, z0 + (j - 0.5) * c) else -99.0
	return _steps(h, n, n, x0, z0, c, skirt)
## Any field of heights as steps: f has w x d cells of c metres, and may have holes (NAN).
static func steps_of(f: PackedFloat32Array, w: int, d: int, x0: float, z0: float, c: float, rise: float, skirt: float) -> Array:
	var h := PackedFloat32Array(); h.resize((w + 2) * (d + 2))
	for j in d + 2: for i in w + 2: var v := f[clampi(j - 1, 0, d - 1) * w + clampi(i - 1, 0, w - 1)]; h[j * (w + 2) + i] = floorf(v / rise) * rise if not is_nan(v) else -99.0
	return _steps(h, w, d, x0, z0, c, skirt)
static func _steps(h: PackedFloat32Array, n: int, m: int, x0: float, z0: float, c: float, skirt: float) -> Array:
	var V := PackedVector3Array(); var NN := PackedVector3Array(); var I := PackedInt32Array()
	var quad := func(a: Vector3, b: Vector3, d: Vector3, e: Vector3, nn: Vector3) -> void:
		var q := V.size(); V.append(a); V.append(b); V.append(d); V.append(e)
		for k in 4: NN.append(nn)
		I.append_array([q, q + 1, q + 2, q, q + 2, q + 3])
	var used := PackedByteArray(); used.resize(n * m)
	for j in m: for i in n:
		if used[j * n + i] or h[(j + 1) * (n + 2) + i + 1] < -50.0: continue
		var y := h[(j + 1) * (n + 2) + i + 1]; var w := 1; var d := 1
		while i + w < n and not used[j * n + i + w] and h[(j + 1) * (n + 2) + i + w + 1] == y: w += 1
		var go := true
		while go and j + d < m:
			for k in w: if used[(j + d) * n + i + k] or h[(j + d + 1) * (n + 2) + i + k + 1] != y: go = false; break
			if go: d += 1
		for b in d: for k in w: used[(j + b) * n + i + k] = 1
		var a := Vector3(x0 + i * c - 0.002, y, z0 + j * c - 0.002); var e := Vector3(w * c + 0.004, 0, d * c + 0.004)
		quad.call(a, a + Vector3(e.x, 0, 0), a + e, a + Vector3(0, 0, e.z), Vector3.UP)
	for ax in 2: for line in (n if ax == 0 else m): # the little risers, joined along each contour
		var run := [0, 0.0, 0.0]; var long := m if ax == 0 else n
		for k in long + 1:
			var lo := 0.0; var hi := 0.0
			if k < long:
				var i := line if ax == 0 else k; var j := k if ax == 0 else line
				lo = h[(j + 1) * (n + 2) + i + 1]; hi = h[(j + 1) * (n + 2) + i + 2] if ax == 0 else h[(j + 2) * (n + 2) + i + 1]
			if minf(lo, hi) < -50.0: lo = maxf(lo, hi) - skirt if lo < hi else lo; hi = lo - skirt if hi < -50.0 else hi      # the rim of a hole
			if k == long or lo != run[1] or hi != run[2]:
				if run[1] != run[2]:
					var y0 := minf(run[1], run[2]) - 0.002; var y1 := maxf(run[1], run[2]); var up_side: bool = run[2] > run[1]
					if ax == 0:
						var x := x0 + (line + 1) * c; var za: float = z0 + run[0] * c - 0.002; var zb := z0 + k * c + 0.002
						if up_side: quad.call(Vector3(x, y1, za), Vector3(x, y1, zb), Vector3(x, y0, zb), Vector3(x, y0, za), Vector3.LEFT)
						else: quad.call(Vector3(x, y1, zb), Vector3(x, y1, za), Vector3(x, y0, za), Vector3(x, y0, zb), Vector3.RIGHT)
					else:
						var z := z0 + (line + 1) * c; var xa: float = x0 + run[0] * c - 0.002; var xb := x0 + k * c + 0.002
						if up_side: quad.call(Vector3(xb, y1, z), Vector3(xa, y1, z), Vector3(xa, y0, z), Vector3(xb, y0, z), Vector3.FORWARD)
						else: quad.call(Vector3(xa, y1, z), Vector3(xb, y1, z), Vector3(xb, y0, z), Vector3(xa, y0, z), Vector3.BACK)
				run = [k, lo, hi]
	if skirt > 0.0: # a hem all round, so that no sky shows where a fine square meets a coarse one
		for k in n: for e in 2: var j := 0 if e == 0 else m - 1; var y := h[(j + 1) * (n + 2) + k + 1]; var z := z0 + (0.0 if e == 0 else m * c); var xa := x0 + k * c; var xb := xa + c; if y > -50.0: quad.call(Vector3(xb if e == 0 else xa, y, z), Vector3(xa if e == 0 else xb, y, z), Vector3(xa if e == 0 else xb, y - skirt, z), Vector3(xb if e == 0 else xa, y - skirt, z), Vector3.FORWARD if e == 0 else Vector3.BACK)
		for k in m: for e in 2: var i := 0 if e == 0 else n - 1; var y := h[(k + 1) * (n + 2) + i + 1]; var x := x0 + (0.0 if e == 0 else n * c); var za := z0 + k * c; var zb := za + c; if y > -50.0: quad.call(Vector3(x, y, za if e == 0 else zb), Vector3(x, y, zb if e == 0 else za), Vector3(x, y - skirt, zb if e == 0 else za), Vector3(x, y - skirt, za if e == 0 else zb), Vector3.LEFT if e == 0 else Vector3.RIGHT)
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = NN; arr[Mesh.ARRAY_INDEX] = I
	return arr

func _build_pond() -> void:
	ice_mat = ShaderMaterial.new(); ice_mat.shader = preload("res://shaders/ice.gdshader")
	ice_mat.set_shader_parameter("noise_tex", G.noise_tex)
	ice_mat.set_shader_parameter("trail", G.trails.get_texture())
	var p := PlaneMesh.new(); p.size = Vector2(38, 30)
	var mi := MeshInstance3D.new(); mi.mesh = p; mi.material_override = ice_mat
	mi.position = Vector3(-36, ICE_Y, 2); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi); ice_mat.set_shader_parameter("bed", _pond_bed())

## What lies at the bottom: round stones in three greys, drawn once into a small picture (12.5 cm a square). Red = height, green = colour.
func _pond_bed() -> ImageTexture:
	var im := Image.create(304, 240, false, Image.FORMAT_RG8); var r := RandomNumberGenerator.new(); r.seed = 12
	for i in 700:
		var c := Vector2(r.randf() * 304.0, r.randf() * 240.0); var k := r.randf_range(2.0, 4.0) if i % 5 else r.randf_range(4.5, 7.5); var tall := r.randf_range(0.5, 0.95) * minf(1.0, k / 6.0); var hue := 1 + r.randi() % 3; var wide := r.randf_range(0.7, 1.3)
		for y in range(maxi(0, int(c.y - k * 1.4)), mini(240, int(c.y + k * 1.4) + 1)): for x in range(maxi(0, int(c.x - k * 1.4)), mini(304, int(c.x + k * 1.4) + 1)):
			var d := Vector2((x + 0.5 - c.x) * wide, (y + 0.5 - c.y) / wide).length() / k; if d >= 1.0: continue
			var h := roundf(tall * sqrt(1.0 - d * d) * 10.0) / 10.0; if h > im.get_pixel(x, y).r: im.set_pixel(x, y, Color(h, (hue + 0.1) / 255.0, 0))
	for i in 90: im.set_pixel(r.randi() % 304, r.randi() % 240, Color(0.03, 4.1 / 255.0, 0))      # last autumn's leaves
	return ImageTexture.create_from_image(im)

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
## A tree on the mountain: solid, but nobody has to know it by name.
func trunk(x: float, z: float, r: float, h: float) -> void:
	var o := {"x": x, "z": z, "r": r, "h": ground(x, z) + h, "kind": "solid", "ref": null}
	for dx in range(-1, 2): for dz in range(-1, 2):
		var k := _cell(x + dx * (r + 0.6), z + dz * (r + 0.6)); if not _grid.has(k): _grid[k] = []
		if not _grid[k].has(o): _grid[k].append(o)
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
	if House.has(p.x, p.z): return House.push_out(p, r)
	if p.z > Places.FAR: return G.places.away.push_out(p, r) if G.places.away else p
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
	var v := within(p.x, p.z); return Vector3(v.x, p.y, v.y)

## The nearest place you may be: anywhere in the round hollow, or in Lantern Lane, which sticks out of it.
static func within(x: float, z: float) -> Vector2:
	if z > Places.FAR: return G.places.away.within(x, z) if G.places.away else Vector2(x, z)
	var p := Vector2(x, z); var v := p - HOME
	if v.length() <= REACH or Lane.off(x, z) <= 0.0 or House.has(x, z) or Peak.nx > 0 and Peak.inside(x, z): return p
	if Peak.nx > 0 and z < -56.0 and x > -12.0: return Peak.within(x, z)
	if Peak.nx > 0 and Peak.YARD.grow(5.0).has_point(p): return p.clamp(Peak.YARD.position, Peak.YARD.end)
	var a := HOME + v.normalized() * REACH; var b := p.clamp(Lane.RECT.position, Lane.RECT.end); return a if a.distance_squared_to(p) < b.distance_squared_to(p) else b

## What does a snowball at p touch? Returns the collider or {}.
func touch(p: Vector3, r: float) -> Dictionary:
	if House.has(p.x, p.z): return {}
	if p.z > Places.FAR: return G.places.away.touch(p, r) if G.places.away else {}
	for lst: Array in [_grid.get(_cell(p.x, p.z), []), dyn]:
		for o: Dictionary in lst:
			if p.y > o.h + r * 0.5: continue
			var dx: float = p.x - o.x; var dz: float = p.z - o.z; var rr: float = o.r + r
			if o.kind == "tree":  # canopies are wide low down and narrow at the top
				var k := clampf((o.h - p.y) / 5.0, 0.0, 1.0)
				rr = maxf(rr, o.ref.wide * k) if p.y > ground(o.x, o.z) + 0.8 else rr
			if dx * dx + dz * dz < rr * rr: return o
	for b: Dictionary in boxes:
		if p.y > b.h + r or absf(p.x - b.x) > b.hx + b.hz + r or absf(p.z - b.z) > b.hx + b.hz + r: continue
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

## Changes whenever anything that gets baked changes; the bake test compares it with the file.
## Rounded to 1/20 mm, because sin and cos differ in the last digit between Linux and Windows.
func fingerprint() -> int:
	var h := [N, STEP, CELL, RISE, hash(H)]
	for p: Dictionary in parts: h.append_array([p.key, p.s, p.rt, _round(PackedVector3Array([p.xf.basis.x, p.xf.basis.y, p.xf.basis.z, p.xf.origin])), _round(p.mk.v), hash(p.mk.c), hash(p.mk.u2), hash(p.mk.u)])
	for t: Dictionary in trees: h.append_array([t.k, _round(PackedVector3Array([t.xf.basis.x, t.xf.basis.y, t.xf.basis.z, t.xf.origin]))])
	return hash(h)
static func _round(v: PackedVector3Array) -> int:
	var o := PackedInt32Array(); for q in v: o.append(roundi(q.x * 20000.0 + 0.137)); o.append(roundi(q.y * 20000.0 + 0.137)); o.append(roundi(q.z * 20000.0 + 0.137))      # a little beside the round numbers, or the last digit decides, and that one differs from computer to computer
	return hash(o)

## Register a static model. `rt` puts it in the ray grid; thin things use the sun's shadow map instead.
func part(key: String, mk: MK, xf := Transform3D(), s := 0.0625, rt := true, mat: Material = null) -> MeshInstance3D:
	parts.append({"key": key, "mk": mk, "xf": xf, "s": s, "rt": rt})
	var mi := MeshInstance3D.new(); mi.mesh = _cubes(key, mk, s, mat if mat else G.season.coat(key)); mi.transform = xf
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if rt else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	mi.layers = 1 if rt else 3
	if rt: chunky.append(mi)
	add_child(mi); if not key.begins_with("home_"): standing.append([mi, (xf * mi.mesh.get_aabb()).grow(1.0), false])
	return mi
func shared(key: String, mk: MK, s: float) -> ArrayMesh: # a model that moves about, or stands in many places
	if not parts.any(func(p: Dictionary) -> bool: return p.key == key): parts.append({"key": key, "mk": mk, "xf": Transform3D(), "s": s, "rt": false})
	return _cubes(key, mk, s, G.soft_mat if not key.begins_with("rail_") else G.season.coat(key))
func cubes_of(key: String, mat: Material) -> ArrayMesh: # one of the parts that are used many times over
	if not _meshes.has(key) and not baked.has(key): for p: Dictionary in parts: if p.key == key: return _cubes(key, p.mk, p.s, mat)
	return _cubes(key, null, 0.0, mat)
func _cubes(key: String, mk: MK, s: float, mat: Material) -> ArrayMesh:
	if not _meshes.has(key): _meshes[key] = Vox.build(baked[key], mat) if baked.has(key) else Vox.new().sample(mk, s).mesh(s, mat)
	return _meshes[key]

func _build_village() -> void:
	var S := MK.new()     # stones and logs that line up with the world
	for d: Array in [[-16.5, 9.5, -2.1, 3.0, Color("b5524a")], [1.0, 19.0, 3.05, 3.4, Color("4b7f77")], [16.5, 13.5, 2.35, 2.9, Color("c98a3c")], [-16.5, -14.5, -0.85, 2.8, Color("5a6ca8")]]:
		_cabin(d[0], d[1], d[2], d[3], d[4])
	_cocoa_hut()
	_campfire(S)
	_big_pine()
	_sled_station()
	_arena_dressing()
	# benches by the pond & lookout
	for b: Array in [[-21.0, -2.5, -1.4], [-24.0, 12.0, -0.9], [-27, -34, 2.4], [10.5, -51.0, 3.3]]:
		_bench(b[0], b[1], b[2])
	# lamp posts and garlands around the green
	var posts := [Vector2(-10, 4), Vector2(-5.5, 11), Vector2(7, 11), Vector2(12, 4.5), Vector2(12.5, -4), Vector2(3, -12), Vector2(-12.5, -9)]
	for p: Vector2 in posts: _lamp(p.x, p.y)
	for i in 4: _garland(i, posts[i], posts[i + 1])
	for p: Vector2 in [Vector2(20, -3.5), Vector2(-19.5, 2.5), Vector2(-2, -17), Vector2(20.5, 4)]: _lamp(p.x, p.y)
	# split-rail fences
	_fence(0, [Vector2(-22, 15), Vector2(-17, 18), Vector2(-11, 18.5)]); _fence(1, [Vector2(9, 21), Vector2(14, 20), Vector2(20, 18)])
	_fence(2, [Vector2(-4, -16), Vector2(-7, -19), Vector2(-12, -21)])
	Lane.build(self)
	# little boulders with snow caps
	var rng := RandomNumberGenerator.new(); rng.seed = 5; var R := MK.new()
	for i in 34:
		var a := rng.randf() * TAU; var r := rng.randf_range(22, 58)
		var x := HOME.x + cos(a) * r; var z := HOME.y + sin(a) * r
		if _reserved(x, z, 2.0): continue
		var s := rng.randf_range(0.4, 1.25); var grey := rng.randf() * 0.25; if Lane.clear(x, z, 1.5): continue
		R.of(MK.STONE).ball(at(x, z, s * 0.15), Vector3(s, s * 0.7, s * 0.85), STONE.darkened(grey), 12, 0, 1, Vector3(0, a * 3, 0))
		circle(x, z, s * 0.8, s * 0.8)
	part("camp", S); part("rocks", R, Transform3D(), 0.125)
	House.build(self); House.light_up(self); Fishing.light_up(self); Station.plan(self); Carriage.plan(self); Grocery.plan(self)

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

func _cabin(x: float, z: float, yaw: float, w: float, accent: Color) -> void:
	var c := MK.new(); var g := MK.new()
	var d := 2.4; var wall := 2.1
	c.of(MK.STONE).box(Transform3D(Basis(), Vector3(0, 0.12, 0)), Vector3(w + 0.25, 0.3, d + 0.25), 0.1, STONE).of(MK.WOOD)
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
	c.of(MK.STONE).box(Transform3D(Basis(), Vector3(w * 0.5, top + rise + 0.1, -0.7)), Vector3(0.36, 0.95, 0.36), 0.06, STONE.lerp(Color("9a6455"), 0.5)).of(MK.WOOD)
	c.box(Transform3D(Basis(), Vector3(w * 0.5, top + rise + 1.08, -0.7)), Vector3(0.44, 0.12, 0.44), 0.09, G.SNOW)
	# door, porch and wreath on the +z side
	c.box(Transform3D(Basis(), Vector3(0, 1.2, d + 0.14)), Vector3(0.52, 0.9, 0.08), 0.05, accent)
	c.of(MK.NEEDLE).torus(Vector3(0, 1.55, d + 0.27), 0.2, 0.065, Color("3f6b4a"), 16, 6, 0, 0.5, Vector3(PI / 2, 0, 0)); c.ball(Vector3(0, 1.36, d + 0.33), Vector3(0.07, 0.05, 0.04), Color("d9534a"), 8)
	c.of(MK.BRASS).ball(Vector3(0.36, 1.15, d + 0.25), Vector3.ONE * 0.045, Color("e8c25a"), 8).of(MK.WOOD)
	c.box(Transform3D(Basis(), Vector3(0, 0.22, d + 0.75)), Vector3(1.1, 0.12, 0.6), 0.07, LOG2, 0, 0.8)
	for s: float in [-1.0, 1.0]:
		c.cyl(Vector3(s * 1.0, 0.2, d + 1.2), Vector3(s * 1.0, 2.35, d + 1.2), 0.07, 0.07, LOG)
	c.box(Transform3D(Basis(Vector3.RIGHT, 0.22), Vector3(0, 2.46, d + 0.72)), Vector3(1.3, 0.06, 0.78), 0.05, accent.darkened(0.25))
	c.box(Transform3D(Basis(Vector3.RIGHT, 0.22), Vector3(0, 2.6, d + 0.74)), Vector3(1.34, 0.13, 0.8), 0.12, G.SNOW, 0, 0, 4, 0.05)
	# windows
	for p: Array in [[Vector3(-w * 0.62, 1.55, d + 0.17), 0.0], [Vector3(w * 0.62, 1.55, d + 0.17), 0.0], [Vector3(w + 0.17, 1.55, 0.3), PI / 2], [Vector3(-w - 0.17, 1.55, -0.2), -PI / 2], [Vector3(0.2, 1.55, -d - 0.17), PI]]:
		var t := Transform3D(Basis(Vector3.UP, p[1]), p[0])
		g.of(MK.GLASS).box(t, Vector3(0.40, 0.40, 0.03), 0.02, PANE, 1.0)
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
	part("cabin%d" % chimneys.size(), c.append(g, Transform3D()), xf)
	obox(x, z, w + 0.25, d + 0.25, yaw, 3.6)
	var chim := xf * Vector3(w * 0.5, top + rise + 1.3, -0.7); chimneys.append(chim)
	_glow_light(xf * Vector3(0, 1.7, d + 1.4), Color("ffb765"), 1.5, 7.0)
	for s: float in [-1.0, 1.0]:
		var pp := xf * Vector3(s * 1.0, 0, d + 1.2); circle(pp.x, pp.z, 0.1, 2.3)

func _cocoa_hut() -> void:
	var c := MK.new(); var g := MK.new()
	var red := Color("c4554a"); var cream := Color("f1e4c8")
	c.of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 0.5, 0.55)), Vector3(1.35, 0.52, 0.28), 0.06, LOG2)
	c.box(Transform3D(Basis(), Vector3(0, 1.05, 0.6)), Vector3(1.5, 0.06, 0.42), 0.05, Color("a87a55"))
	c.box(Transform3D(Basis(), Vector3(0, 1.15, -0.75)), Vector3(1.35, 1.15, 0.08), 0.05, LOG)
	for s: float in [-1.0, 1.0]:
		c.box(Transform3D(Basis(), Vector3(s * 1.33, 1.15, -0.1)), Vector3(0.06, 1.15, 0.7), 0.04, LOG)
		c.cyl(Vector3(s * 1.36, 0, 0.85), Vector3(s * 1.36, 2.3, 0.85), 0.06, 0.06, cream)
	var b := Basis(Vector3.RIGHT, 0.32)
	c.of(MK.CLOTH)
	for k in 9: c.box(Transform3D(b, Vector3((k - 4) * 0.345, 2.42, 0.25)), Vector3(0.175, 0.045, 1.35), 0.03, red if k % 2 == 0 else cream)
	c.box(Transform3D(b, Vector3(0, 2.58, 0.0)), Vector3(1.6, 0.15, 1.05), 0.14, G.SNOW, 0, 0, 6, 0.07)
	for k in 9: c.ball(Vector3((k - 4) * 0.345, 1.99, 1.53), Vector3(0.17, 0.12, 0.04), red if k % 2 == 0 else cream, 10)
	# mugs, a copper pot, a sign shaped like a mug
	for k in 4: _mug(c, Vector3(-1.05 + k * 0.26, 1.11, 0.72), [Color("e8c25a"), Color("6fa3c9"), Color("d9736a"), Color("7fae83")][k], 1.0)
	c.of(MK.BRASS).lathe([Vector2(0.001, 0), Vector2(0.22, 0.02), Vector2(0.27, 0.14), Vector2(0.24, 0.3), Vector2(0.27, 0.33), Vector2(0.24, 0.33), Vector2(0.001, 0.29)], Transform3D(Basis(), Vector3(0.62, 1.11, 0.55)), Color("c47a4a"), 18).of(MK.WOOD)
	c.cyl(Vector3(0, 2.75, 0.75), Vector3(0, 3.0, 0.75), 0.04, 0.04, LOG)
	_mug(c, Vector3(0, 2.98, 0.75), cream, 3.4)
	g.of(MK.GLASS).ball(Vector3(0, 2.0, 0.35), Vector3(0.11, 0.14, 0.11), Color("ffcf7a"), 10, 2.0)
	var xf := _xf(COCOA.x, COCOA.y, 0.93)
	part("hut", c.append(g, Transform3D()), xf, 0.05)
	obox(COCOA.x, COCOA.y, 1.5, 0.95, 0.93, 2.6)
	_glow_light(xf * Vector3(0, 1.8, 1.0), Color("ffc27a"), 1.6, 6.0)

static func _mug(c: MK, p: Vector3, col: Color, k: float) -> void:
	c.of(MK.GLAZE).lathe([Vector2(0.001, 0), Vector2(0.055 * k, 0.0), Vector2(0.065 * k, 0.02 * k), Vector2(0.068 * k, 0.13 * k), Vector2(0.058 * k, 0.13 * k), Vector2(0.056 * k, 0.112 * k)], Transform3D(Basis(), p), col, 14)
	c.lathe([Vector2(0.057 * k, 0.111 * k), Vector2(0.001, 0.114 * k)], Transform3D(Basis(), p), Color("5a3526"), 14)
	c.torus(p + Vector3(0.08 * k, 0.068 * k, 0), 0.035 * k, 0.011 * k, col, 12, 6, 0, 0, Vector3(PI / 2, 0, 0))
	for m: Vector3 in [Vector3(0.015, 0.12, 0.015), Vector3(-0.02, 0.12, -0.008)]: c.box(Transform3D(Basis(Vector3.UP, 0.5), p + m * k), Vector3(0.015, 0.011, 0.015) * k, 0.006 * k, Color("fff7ea"))

func _campfire(S: MK) -> void:
	for k in 11:
		var a := TAU * k / 11.0
		S.of(MK.STONE).ball(at(cos(a) * 0.95, sin(a) * 0.95, 0.08), Vector3(0.24, 0.19, 0.2), STONE.darkened(0.1 + 0.15 * (k % 3) / 2.0), 10, 0, 0.6, Vector3(0, a, 0))
	S.of(MK.PLAIN).ball(at(0, 0, -0.02), Vector3(0.85, 0.08, 0.85), Color("3a2c2a"), 14).of(MK.WOOD)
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
		var f := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(1.25, 1.5) * [1.0, 0.8, 0.62, 0.85][k]; q.center_offset = Vector3(0, q.size.y / 2, 0)
		f.mesh = q; f.position = at([0.0, 0.18, -0.2, -0.05][k], [0.0, 0.12, 0.1, -0.2][k], 0.08)
		var m := ShaderMaterial.new(); m.shader = preload("res://shaders/flame.gdshader"); m.set_shader_parameter("noise_tex", G.noise_tex); m.set_shader_parameter("seed", k * 0.37)
		f.material_override = m; f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(f)
	lamps.push_front({"p": at(0, 0, 0.95), "col": Color("ff8a3a"), "e": 2.7, "r": 15.0, "fire": true})

func _big_pine() -> void:
	var S := MK.new(); var W := MK.new()
	var p := at(BIG_PINE.x, BIG_PINE.y)
	var xf := Transform3D()
	S.of(MK.WOOD).cyl(Vector3(0, -0.2, 0), Vector3(0, 2.2, 0), 0.42, 0.3, DARK, 12).of(MK.NEEDLE); W.of(MK.GLASS)
	var cols := [Color("ffd36b"), Color("ff8f6b"), Color("8fd6ff"), Color("ffe9b0"), Color("ff9ec2")]
	var h := 1.1
	for k in 6:
		var r := 3.1 - k * 0.47; var th := 2.35 - k * 0.14
		S.lathe([Vector2(0.05, h + 0.25), Vector2(r * 0.72, h + 0.12), Vector2(r, h - 0.18), Vector2(r * 0.93, h + 0.1), Vector2(r * 0.55, h + th * 0.45), Vector2(r * 0.2, h + th * 0.85), Vector2(0.01, h + th)], xf, Color("2f5f4c").lightened(k * 0.02), 40, 0, 0.62, 10, 0.07)
		for q in 13 - k * 2:
			var a := TAU * q / (13 - k * 2) + k * 0.7
			W.ball(Vector3(cos(a) * r * 0.965, h - 0.02 + 0.1 * sin(q * 2.0), sin(a) * r * 0.965), Vector3.ONE * 0.085, cols[(q + k) % 5], 7, 1.8)
		h += th * 0.56
	# a star on top
	var tip := Vector3(0, h + 1.05, 0)
	for k in 5:
		var a := PI / 2 + TAU * k / 5
		W.cyl(tip, tip + Vector3(cos(a) * 0.42, sin(a) * 0.42, 0), 0.14, 0.01, Color("ffd873"), 6, 2.2)
	part("bigpine", S.append(W, Transform3D()), Transform3D(Basis(), p.snapped(Vector3.ONE * 0.1)), 0.1)
	circle(BIG_PINE.x, BIG_PINE.y, 1.0, 7.0, "bigpine")
	_glow_light(p + Vector3(-2.6, 1.6, 2.6), Color("ffc98a"), 1.2, 8.0)

func _sled_station() -> void:
	var p := HILL_TOP; var S := MK.new()
	_sign(p.x + 3.2, p.y + 1.5, 2.9, Color("5f86d1")); _sign(7.6, -15.0, 0.5, Color("d9534a"))
	for k in 5:                                    # flags down the run
		for s: float in [-1.0, 1.0]:
			var z := -46.0 + k * 7.0; var x := HILL_TOP.x + s * 6.0
			var q := at(x, z)
			S.of(MK.WOOD).cyl(q, q + Vector3(0, 1.5, 0), 0.035, 0.03, Color("e9dcc3"), 6).of(MK.CLOTH)
			S.quad(q + Vector3(0, 1.5, 0), q + Vector3(0, 1.12, 0), q + Vector3(0.5, 1.28, 0.05), q + Vector3(0.5, 1.33, 0.05), G.WARM if (k % 2 == 0) else G.COOL)
			S.quad(q + Vector3(0.5, 1.33, 0.05), q + Vector3(0.5, 1.28, 0.05), q + Vector3(0, 1.12, 0), q + Vector3(0, 1.5, 0), G.WARM if (k % 2 == 0) else G.COOL)
	part("flags", S, Transform3D(), 0.0625, false)

func _sign(x: float, z: float, yaw: float, col: Color) -> void:
	var xf := _xf(x, z, yaw); var c := MK.new()
	c.of(MK.WOOD).cyl(Vector3(0, 0, 0), Vector3(0, 1.45, 0), 0.07, 0.06, LOG)
	c.box(Transform3D(Basis(Vector3.FORWARD, 0.04), Vector3(0, 1.15, 0.07)), Vector3(0.52, 0.24, 0.04), 0.03, LOG2)
	c.box(Transform3D(Basis(Vector3.FORWARD, 0.04), Vector3(0, 1.41, 0.07)), Vector3(0.54, 0.06, 0.09), 0.055, G.SNOW)
	c.tube([Vector3(-0.3, 1.06, 0.12), Vector3(0.15, 1.06, 0.12), Vector3(0.27, 1.1, 0.12), Vector3(0.3, 1.2, 0.12)], 0.022, col); c.tube([Vector3(-0.25, 1.17, 0.12), Vector3(0.2, 1.17, 0.12)], 0.02, col)
	part("sign_" + col.to_html(false), c, xf, 0.045, false); circle(x, z, 0.12, 1.4)

func _bench(x: float, z: float, yaw: float) -> void:
	var c := MK.new()
	c.of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 0.42, 0)), Vector3(0.85, 0.05, 0.24), 0.04, LOG2, 0, 0.9)
	c.box(Transform3D(Basis(Vector3.RIGHT, -0.2), Vector3(0, 0.78, -0.27)), Vector3(0.85, 0.16, 0.035), 0.03, LOG2, 0, 1)
	for s: float in [-0.65, 0.65]:
		c.box(Transform3D(Basis(), Vector3(s, 0.2, 0)), Vector3(0.05, 0.22, 0.22), 0.03, DARK); c.box(Transform3D(Basis(Vector3.RIGHT, -0.2), Vector3(s, 0.66, -0.25)), Vector3(0.04, 0.3, 0.03), 0.02, DARK)
	part("bench", c, _xf(x, z, yaw), 0.05); circle(x, z, 0.45, 0.6, "bench")

func _lamp(x: float, z: float) -> void:
	var S := MK.new(); var W := S; var at_p := at(x, z).snapped(Vector3(0.0625, 0.001, 0.0625)); var p := Vector3.ZERO
	var iron := Color("3c4256")
	S.of(MK.IRON).cyl(p, p + Vector3(0, 0.35, 0), 0.14, 0.09, iron); S.cyl(p + Vector3(0, 0.3, 0), p + Vector3(0, 2.7, 0), 0.05, 0.04, iron)
	S.torus(p + Vector3(0, 2.35, 0), 0.07, 0.03, iron, 10, 6)
	S.cyl(p + Vector3(0, 2.68, 0), p + Vector3(0, 2.76, 0), 0.16, 0.17, iron); S.lathe([Vector2(0.24, 3.1), Vector2(0.2, 3.16), Vector2(0.001, 3.34)], Transform3D(Basis(), p), iron, 10)
	S.lathe([Vector2(0.001, 3.12), Vector2(0.235, 3.15), Vector2(0.21, 3.27), Vector2(0.09, 3.38), Vector2(0.001, 3.4)], Transform3D(Basis(), p), G.SNOW, 12)
	W.of(MK.GLASS).lathe([Vector2(0.12, 2.76), Vector2(0.17, 2.92), Vector2(0.16, 3.1)], Transform3D(Basis(), p), Color("ffd58a"), 10, 1.7)
	part("lamp", S, Transform3D(Basis(), at_p), 0.0625, false); circle(x, z, 0.1, 3.2, "lamp")
	_glow_light(at_p + Vector3(0, 2.75, 0), Color("ffc27a"), 1.5, 8.0)

func _garland(id: int, a2: Vector2, b2: Vector2, shines := true) -> void:
	var S := MK.new(); var W := S
	var a := at(a2.x, a2.y, 3.2); var b := at(b2.x, b2.y, 3.2)
	var pts := []
	for k in 17:
		var t := k / 16.0
		pts.append(a.lerp(b, t) - Vector3(0, 0.55 * 4 * t * (1 - t), 0))
	S.tube(pts, 0.012, Color("33404a"), 4)
	var cols := [Color("ffd36b"), Color("ff8f6b"), Color("8fd6a0"), Color("8fc4ff"), Color("ff9ec2")]
	W.of(MK.GLASS)
	for k in range(1, 16): W.ball(pts[k] - Vector3(0, 0.07, 0), Vector3(0.055, 0.075, 0.055), cols[k % 5], 7, 1.7)
	part("garland%d" % id, S, Transform3D(), 0.045, false); if shines: lamps.append({"p": pts[8] - Vector3(0, 0.1, 0), "col": Color("ffa860"), "e": 0.7, "r": 7.0})

func _fence(id: int, pts: Array) -> void:
	var S := MK.new()
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]; var b: Vector2 = pts[i + 1]
		var n := int(a.distance_to(b) / 1.7) + 1
		for k in n:
			var p := a.lerp(b, float(k) / n); var q := a.lerp(b, float(k + 1) / n)
			S.of(MK.WOOD).cyl(at(p.x, p.y, -0.1), at(p.x, p.y, 0.95), 0.075, 0.065, LOG, 7, 0, 1); S.ball(at(p.x, p.y, 0.97), Vector3(0.1, 0.06, 0.1), G.SNOW, 8)
			for y: float in [0.38, 0.72]: S.cyl(at(p.x, p.y, y), at(q.x, q.y, y + 0.03), 0.045, 0.04, LOG2, 6, 0, 1)
			for m: float in [0.0, 0.5]: var r := p.lerp(q, m); circle(r.x, r.y, 0.3, 0.8, "fence")
	part("fence%d" % id, S, Transform3D(), 0.0625, false)

func _arena_dressing() -> void:
	var S := MK.new()
	# tall team banners and a brass bell on a frame
	for s: Array in [[-15.0, G.WARM], [15.0, G.COOL]]:
		for z: float in [-9.5, 9.5]:
			var p := at(ARENA.x + s[0], ARENA.y + z)
			S.of(MK.WOOD).cyl(p, p + Vector3(0, 3.4, 0), 0.06, 0.05, Color("e9dcc3"), 8); S.of(MK.BRASS).ball(p + Vector3(0, 3.45, 0), Vector3.ONE * 0.09, Color("e8c25a"), 8)
			S.of(MK.CLOTH).box(Transform3D(Basis(), p + Vector3(0, 2.55, 0.42)), Vector3(0.03, 0.75, 0.38), 0.02, s[1]); S.ball(p + Vector3(0, 2.6, 0.42), Vector3(0.05, 0.2, 0.2), G.SNOW, 10)
			circle(p.x, p.z, 0.1, 3.0)
	var x := ARENA.x - 18.5; var z := 6.0
	var c := MK.new().of(MK.WOOD)
	for s: float in [-0.55, 0.55]: c.cyl(Vector3(s, 0, 0), Vector3(s, 1.75, 0), 0.075, 0.07, LOG, 8, 0, 0.6)
	c.cyl(Vector3(-0.75, 1.72, 0), Vector3(0.75, 1.72, 0), 0.07, 0.07, LOG2, 8, 0, 1)
	c.box(Transform3D(Basis(), Vector3(0, 1.82, 0)), Vector3(0.72, 0.07, 0.11), 0.06, G.SNOW)
	part("banners", S, Transform3D(), 0.0625, false); part("bellframe", c, _xf(x, z, PI / 2), 0.05, false)
	circle(x, z - 0.55, 0.12, 1.7); circle(x, z + 0.55, 0.12, 1.7)
	bell = MK.new().of(MK.BRASS).lathe([Vector2(0.24, -0.42), Vector2(0.2, -0.34), Vector2(0.15, -0.16), Vector2(0.11, -0.05), Vector2(0.001, 0.0)], Transform3D(), Color("e0b04a"), 18, 0.12).lathe([Vector2(0.23, -0.42), Vector2(0.10, -0.1), Vector2(0.001, -0.08)], Transform3D(), Color("7a5a2a"), 14).ball(Vector3(0, -0.42, 0), Vector3.ONE * 0.055, DARK, 8).cubes(0.04, G.soft_mat)
	bell.position = at(x, z, 1.66); add_child(bell)
var bell: MeshInstance3D
var bell_swing := 0.0
var flicker := 1.0
var _look := 0
var plants: Array = []           # [kind, where], for the tests

func _glow_light(p: Vector3, col: Color, energy: float, rng: float) -> void:
	lamps.append({"p": p, "col": col.lerp(Color("ff9a3c"), 0.6), "e": energy, "r": rng})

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
	var mat := ShaderMaterial.new(); mat.shader = preload("res://shaders/tree.gdshader")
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
	if Peak.nx > 0: # the mountain has a forest of its own, and the yard at its foot is open
		near = near.filter(func(o: Array) -> bool: return not (o[1] < -30.0 and o[0] > 21.0 and o[0] < 66.0) and not (o[1] < -46.0 and o[0] > 14.0)); far = far.filter(func(o: Array) -> bool: return not (o[1] < -44.0 and o[0] > -8.0))
	near = near.filter(func(o: Array) -> bool: return not Station.cleared(o[0], o[1], 1.6)); far = far.filter(func(o: Array) -> bool: return not Station.cleared(o[0], o[1], 2.4))
	near = near.filter(func(o: Array) -> bool: return not Lane.clear(o[0], o[1], 1.8))      # every number has been drawn by now, so the rest of the forest stands where it always stood
	for o: Array in far: # backdrop trees that you can walk up to from the lane are proper ones
		if Lane.off(o[0], o[1]) > 1.8 and Lane.off(o[0], o[1]) < 15.0 and near.all(func(q: Array) -> bool: return Vector2(q[0] - o[0], q[1] - o[1]).length() > 2.4): near.append([o[0], o[1], clampf(o[2] * 0.75, 0.9, 1.75), o[3], o[4]])
	far = far.filter(func(o: Array) -> bool: return Lane.off(o[0], o[1]) >= 15.0)
	for k in PINES.size(): # five sizes, sampled finely up close and coarsely far off
		var s: float = PINES[k]
		for lo in 2: parts.append({"key": "pine%d_%d" % [k, lo], "mk": pine_mesh(26, 4).scaled(s), "xf": Transform3D(), "s": 0.125 * (1 + lo), "rt": false})
		parts.append({"key": "far%d" % k, "mk": pine_mesh(12, 3).scaled(1.2 + k * 0.32), "xf": Transform3D(), "s": 0.375, "rt": false})
	for o: Array in near:
		var k := clampi(roundi((o[2] - 0.9) / 0.2), 0, 4); var s: float = PINES[k]; var turn := int(o[3] / TAU * 4.0) % 4
		var p := Vector3(snappedf(o[0], 0.125), snappedf(height(o[0], o[1]) - 0.1, 0.125), snappedf(o[1], 0.125)); var xf := Transform3D(Basis(Vector3.UP, turn * PI / 2), p)
		var t := {"pos": at(o[0], o[1]), "snow": 1.0, "shake": 0.0, "ph": o[4], "tint": fmod(o[4] * 7.3, 1.0), "wide": 1.25 * s, "s": s, "k": k, "xf": xf}
		var lods := []
		for lo in 2: lods.append(_cubes("pine%d_%d" % [k, lo], pine_mesh(26, 4).scaled(s) if not baked.has("pine%d_%d" % [k, lo]) else null, 0.125 * (1 + lo), mat))
		var mi := MeshInstance3D.new(); mi.mesh = lods[1]; mi.transform = xf; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi); t.node = mi; t.lods = lods; t.fine = false; chunky.append(mi); standing.append([mi, (xf * mi.mesh.get_aabb()).grow(0.6), false])
		trees.append(t); _tree_look(t)
		circle(o[0], o[1], 0.28 * s, 4.6 * s, "tree", t)
	var fmat := ShaderMaterial.new(); fmat.shader = preload("res://shaders/plant.gdshader"); fmat.set_shader_parameter("still", 1.0)
	for k in PINES.size():
		var mine := far.filter(func(o: Array) -> bool: return clampi(int((o[2] - 1.2) / 0.26), 0, 4) == k)
		var slices := {}   # cut the ring of backdrop trees like a pie, so the slices behind you are not drawn
		for o: Array in mine:
			var a := int((atan2(o[1] - HOME.y, o[0] - HOME.x) / TAU + 0.5) * 10.0)
			if not slices.has(a): slices[a] = []
			slices[a].append(o)
		for a: int in slices: _far_slice("far%d" % k, slices[a], fmat, k)
func _far_slice(key: String, mine: Array, fmat: Material, k: int) -> void:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = _cubes(key, pine_mesh(12, 3).scaled(1.2 + k * 0.32) if not baked.has(key) else null, 0.375, fmat); mm.instance_count = mine.size()
	for i in mine.size(): var o: Array = mine[i]; mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, int(o[3] / TAU * 4.0) % 4 * PI / 2), Vector3(o[0], height(o[0], o[1]) - 0.1, o[1]).snapped(Vector3.ONE * 0.375)))
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi); ring.append([mi, k])
var ring: Array = []      # the backdrop, slice by slice

## Dry grass, berry twigs, little bushes and reeds: the things that brush past the lens.
func _build_undergrowth() -> void:
	var r := RandomNumberGenerator.new(); r.seed = 77; var kinds := []
	var grass := MK.new(); var twig := MK.new(); var bush := MK.new(); var baby := pine_mesh(16, 3).scaled(0.24); var reed := MK.new(); var straw := Color("cfa766"); var bark := Color("6b4434")
	for i in 9: var a := i * 2.4; var l := r.randf_range(0.22, 0.44); grass.tube([Vector3(cos(a) * 0.05, -0.1, sin(a) * 0.05), Vector3(cos(a) * 0.08, l * 0.6, sin(a) * 0.08), Vector3(cos(a) * (0.12 + l * 0.25), l, sin(a) * (0.12 + l * 0.25))], 0.011, straw.darkened(r.randf() * 0.25), 4)
	for i in 5:
		var a := i * 1.9; var l := r.randf_range(0.40, 0.72); var e := Vector3(cos(a) * l * 0.42, l, sin(a) * l * 0.42); twig.tube([Vector3(0, -0.1, 0), Vector3(e.x * 0.4, l * 0.5, e.z * 0.4), e], 0.013, bark, 4)
		for k in 3: twig.ball(e * (0.60 + k * 0.19) + Vector3(sin(k * 2.0 + i), 0.0, cos(k * 2.0 + i)) * 0.045, Vector3.ONE * 0.020, Color("d8322f"), 7, 0.06)
	bush.ball(Vector3(0, 0.12, 0), Vector3(0.34, 0.26, 0.30), Color("3c6b4c"), 14, 0, 1.0).ball(Vector3(0.2, 0.08, 0.12), Vector3(0.22, 0.19, 0.2), Color("44755a"), 12, 0, 1.0)
	for i in 9: var a := i * 2.4; bush.ball(Vector3(cos(a) * 0.33, 0.12 + 0.12 * sin(i * 3.0), sin(a) * 0.30), Vector3.ONE * 0.035, Color("d8322f"), 7, 0.06)
	for i in 5: var a := i * 2.4; var l := r.randf_range(0.7, 1.15); var b := Vector3(cos(a), 0, sin(a)) * 0.11; reed.tube([b - Vector3.UP * 0.2, b * 1.4 + Vector3.UP * l], 0.012, straw.darkened(0.15), 4); reed.cyl(b * 1.4 + Vector3.UP * (l - 0.02), b * 1.45 + Vector3.UP * (l + 0.16), 0.028, 0.026, Color("6a3f28"), 7, 0, 0.6)
	var mat := ShaderMaterial.new(); mat.shader = preload("res://shaders/plant.gdshader"); mat.set_shader_parameter("springy", 1.0)
	for q: Array in [["grass", grass, 0.026, 420], ["twig", twig, 0.022, 150], ["bush", bush, 0.045, 80], ["baby", baby, 0.05, 60], ["reed", reed, 0.03, 90]]:
		for lo in 2: parts.append({"key": q[0] + ["", "_far"][lo], "mk": q[1], "xf": Transform3D(), "s": q[2] * [1.0, 2.5][lo], "rt": false})
		var by := {}; var n := 0; var tries := 0
		while n < q[3] and tries < 9000:
			tries += 1; var x := snappedf(r.randf_range(-60, 60), q[2]); var z := snappedf(r.randf_range(-62, 52), q[2])
			var pond := Vector2((x + 36.0) / 14.0, (z - 2.0) / 10.5).length()
			if q[0] == "reed":        # on its own line: an elif after "if a: if b: ..." belongs to the inner if
				if pond < 0.9 or pond > 1.3 or on_pond(x, z) or x > -23.0: continue
			elif _tidy(x, z, 0.9 if q[0] == "grass" else 1.5) or pond < 1.25 or on_pond(x, z) or on_pond(x + 1.2, z) or on_pond(x - 1.2, z) or on_pond(x, z + 1.2) or on_pond(x, z - 1.2) or nz.get_noise_2d(x * 2.2 + 11, z * 2.2) < 0.02: continue
			if Vector2(x - HOME.x, z - HOME.y).length() > 61.0 or Lane.clear(x, z, 0.7) or Station.trod(x, z): continue
			var key := Vector2i(floori(x / 16.0), floori(z / 16.0)); if not by.has(key): by[key] = []
			by[key].append(Transform3D(Basis(Vector3.UP, r.randi() % 4 * PI / 2), Vector3(x, snappedf(top(x, z), q[2]), z))); plants.append([q[0], by[key].back().origin]); n += 1
		for key: Vector2i in by:
			for lo in 2: # fine cubes up close; further off they would be smaller than a pixel, so use fewer and bigger ones
				var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = _cubes(q[0] + ["", "_far"][lo], q[1], q[2] * [1.0, 2.5][lo], mat); mm.instance_count = by[key].size()
				for i in by[key].size(): mm.set_instance_transform(i, by[key][i])
				var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.layers = 3; mi.visibility_range_begin = [0.0, 24.0][lo]; mi.visibility_range_end = [24.0, 62.0][lo]; add_child(mi)

## Keep walkways, doorsteps, the green and the arena clear of plants.
func _tidy(x: float, z: float, m: float) -> bool:
	var p := Vector2(x, z); if Peak.nx > 0 and x > 19.0 and x < 67.0 and z < -30.0: return true      # the yard of the lift
	if p.length() < 7.5 + m or p.distance_to(Vector2(4.1, 8.5)) < 2.6 + m or (absf(x - ARENA.x) < 15.0 + m and absf(z - ARENA.y) < 11.0 + m) or (absf(x - HILL_TOP.x) < 5.5 + m and z < -10): return true
	for s: Array in [[Vector2(3, 0), Vector2(20, 0)], [Vector2(-3, 1), Vector2(-22, 1)], [Vector2(0, 3), Vector2(0, 40)], [Vector2(-3, -2), Vector2(-27, -33)], [Vector2(1, -4), Vector2(5, -16)], [Vector2(-4, 2.5), Vector2(-14, 8)], [Vector2(4, 3.5), Vector2(14, 11)]]:
		if Geometry2D.get_closest_point_to_segment(p, s[0], s[1]).distance_to(p) < 1.0 + m: return true
	for b: Dictionary in boxes: var l := _box_local(b, x, z); if absf(l.x) < b.hx + 0.4 and absf(l.y) < b.hz + 0.4: return true
	for o: Dictionary in circles: if Vector2(x - o.x, z - o.z).length() < o.r + 0.3: return true
	return false

## Without rays the sun needs everything in its shadow map; with them, only what moves or is thin.
func shadow_everything(on: bool) -> void:
	sun.shadow_caster_mask = 0xffffffff if on else 2
	for mi: GeometryInstance3D in chunky: mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
var chunky: Array[GeometryInstance3D] = []

func _tree_look(t: Dictionary) -> void:
	(t.node as MeshInstance3D).set_instance_shader_parameter("inst", Vector4(t.snow, t.shake * t.shake * 4.0, t.ph, t.tint))

var _busy_trees: Array = []
func shake_tree(t: Dictionary) -> bool:
	var had: float = t.snow
	t.shake = 1.0
	if not _busy_trees.has(t): _busy_trees.append(t)
	if had > 0.5:
		t.snow = 0.0
		G.sfx.play("snowfall_tree", t.pos + Vector3.UP * 2, -2.0); if G.season.shower(t): return true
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
			if i > 0 and not (Peak.nx > 0 and p.z < 0.0 and p.x > -95.0 and p.x < 190.0): m.quad(Vector3(prev.x, -14, prev.z), Vector3(p.x, -14, p.z), p, prev, L[2])
			prev = p
		var mat := StandardMaterial3D.new(); mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mat.cull_mode = BaseMaterial3D.CULL_DISABLED; mat.disable_fog = true
		mat.set_meta("deep", L[0] > 200); far_mats.append(mat)
		var mi := m.node(mat, false); mi.extra_cull_margin = 500; mi.layers = Peak.LAKE; add_child(mi)
var far_mats: Array[StandardMaterial3D] = []

func _build_snowfall() -> void:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
	var q := QuadMesh.new(); q.size = Vector2.ONE; mm.mesh = q; mm.instance_count = 2600
	for i in mm.instance_count:
		mm.set_instance_transform(i, Transform3D()); mm.set_instance_custom_data(i, Color(randf(), randf(), randf(), randf()))
	flake_mat = ShaderMaterial.new(); flake_mat.shader = preload("res://shaders/snowfall.gdshader"); flake_mat.render_priority = 3; flakes.append(flake_mat)
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = flake_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.custom_aabb = AABB(Vector3(-300, -100, -300), Vector3(600, 300, 600)); mi.layers = House.INDOORS      # a layer of its own: it does not snow in the kitchen
	add_child(mi)

# ---------------------------------------------------------------- light & sky
func _build_env() -> void:
	sun = DirectionalLight3D.new(); sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 62.0; sun.directional_shadow_split_1 = 0.25; sun.shadow_bias = 0.05; sun.shadow_normal_bias = 1.6; sun.shadow_opacity = 1.0; sun.shadow_blur = 0.8; sun.shadow_caster_mask = 2
	add_child(sun)
	env = Environment.new(); env.background_mode = Environment.BG_SKY
	sky_mat = ShaderMaterial.new(); sky_mat.shader = preload("res://shaders/sky.gdshader"); sky_mat.set_shader_parameter("noise_tex", G.noise_tex)
	var sky := Sky.new(); sky.sky_material = sky_mat; sky.radiance_size = Sky.RADIANCE_SIZE_32; sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.adjustment_enabled = true; tone(env, true)
	env.fog_enabled = true; env.fog_mode = Environment.FOG_MODE_DEPTH; env.fog_depth_begin = 40.0; env.fog_depth_end = 330.0; env.fog_depth_curve = 0.9; env.fog_sky_affect = 0.0
	env.glow_enabled = true; env.glow_intensity = 0.55; env.glow_strength = 1.0; env.glow_bloom = 0.04; env.glow_hdr_threshold = 1.05; env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	wenv = WorldEnvironment.new(); wenv.environment = env; add_child(wenv)

## How bright and dark are fitted onto a screen. ACES bends them the way film does; without it, whatever is too bright is simply cut off.
static func tone(e: Environment, aces: bool) -> void:
	if RenderingServer.get_rendering_device() == null: e.tonemap_mode = Environment.TONE_MAPPER_FILMIC if aces else Environment.TONE_MAPPER_LINEAR; e.tonemap_white = 3.0; e.tonemap_exposure = 0.72; e.adjustment_contrast = 1.04; e.adjustment_saturation = 1.08; return
	e.tonemap_mode = Environment.TONE_MAPPER_ACES if aces else Environment.TONE_MAPPER_LINEAR; e.tonemap_white = 6.0; e.tonemap_exposure = 0.65; e.adjustment_contrast = 1.12; e.adjustment_saturation = 1.15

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
	tod = fposmod(t, 1.0); var now := tod if stage < 0.0 else stage
	var a: Array = KEYS[0]; var b: Array = KEYS[1]
	var row := 0; for i in KEYS.size() - 1:
		if now >= KEYS[i][0] and now <= KEYS[i + 1][0]: a = KEYS[i]; b = KEYS[i + 1]; row = i; break
	var k: float = smoothstep(0.0, 1.0, (now - a[0]) / (b[0] - a[0]))
	var mixc := func(i: int) -> Color: return G.season.tone(Color(a[i]).lerp(Color(b[i]), k), row, k, i)
	night = lerpf(a[9], b[9], k); var dull: float = air.cloud * (1.0 - night)      # whatever the day was like, the nights are clear
	var top: Color = mixc.call(1); var mid: Color = mixc.call(2); var low: Color = mixc.call(3); var lc: Color = mixc.call(4); var amb: Color = mixc.call(6); var fog: Color = mixc.call(8)
	var blue: float = air.get("blue", 0.0) * (1.0 - night); if blue > 0.0: low = low.lerp(mid, blue); mid = mid.lerp(top, blue * 0.8); fog = fog.lerp(mid, blue * 0.7); lc = lc.lerp(Color(1.0, 0.95, 0.88), blue * 0.6)
	var warm: float = air.get("warm", 0.0) * (1.0 - night); if warm > 0.0: lc = lc.lerp(Color(1.0, 0.84, 0.62), warm * 0.45); low = low.lerp(Color("ffd9b8"), warm * 0.45); fog = fog.lerp(Color("f6dfd2"), warm * 0.35); amb = amb.lerp(Color("cdbfd8"), warm * 0.30)      # the light has turned
	if dull > 0.0: # overcast: less blue, softer and cooler light, and more of it from everywhere
		var grey := fog.lerp(Color(fog.get_luminance(), fog.get_luminance(), fog.get_luminance() * 1.05), 0.55); fog = fog.lerp(grey, dull); top = top.lerp(grey.darkened(0.16), dull); mid = mid.lerp(grey.darkened(0.05), dull); low = low.lerp(grey, dull); lc = lc.lerp(Color(0.92, 0.94, 1.0), dull * 0.7); amb = amb.lerp(Color(0.72, 0.76, 0.90), dull * 0.6)
	var moon := now > 0.44 and now < 0.86
	var el: float; var az: float
	if moon: el = lerpf(26, 40, sin((now - 0.44) / 0.42 * PI)); az = lerpf(-60, 30, (now - 0.44) / 0.42)
	else:
		var dt := now + 0.14 if now <= 0.44 else now - 0.86
		el = lerpf(12, 31.0 + G.season.higher(), sin(clampf(dt / 0.58, 0, 1) * PI)); az = lerpf(40, -62, dt / 0.58)
	sun.rotation_degrees = Vector3(-el, az + 160.0, 0)
	var dir := sun.basis.z
	sun.light_color = lc; sun.light_energy = lerpf(a[5], b[5], k) * lerpf(2.6, 1.7, night) * (1.0 - 0.62 * dull)
	env.ambient_light_color = amb; env.ambient_light_energy = lerpf(a[7], b[7], k) * 1.05 * (1.0 + 0.35 * dull)
	env.fog_light_color = fog; env.fog_light_energy = 1.0; env.fog_depth_begin = lerpf(air.near, 40.0, night * 0.6); env.fog_depth_end = lerpf(air.far, 330.0, night * 0.6)
	mist = lerpf(air.get("mist", 0.2), 0.30, night) + 0.40 * (1.0 - night) * maxf(smoothstep(0.88, 0.96, now), 1.0 - smoothstep(0.0, 0.10, now)) * (1.0 - air.get("blue", 0.0))      # it gathers before sunrise and lifts during the morning
	if G.rays and G.rays.lens: var l := G.rays.lens; var c := fog.srgb_to_linear() * lerpf(0.42, 0.30, night); l.mist_col = c; l.wind = air.wind
	aurora = clampf(maxf(smoothstep(0.9, 1.0, night), finale), 0, 1) * (1.0 if night > 0.5 else 0.0)
	for p: Array in [["top", top], ["mid", mid], ["low", low], ["orb", Color("eaf0ff") if moon else lc.lightened(0.25)], ["orb_dir", dir], ["night", night], ["aurora", aurora]]: sky_mat.set_shader_parameter(p[0], p[1])
	Rays.put("g_sun_dir", dir); var dim := lerpf(0.80, 0.95, night); sky_up = top.lerp(mid, 0.12) * dim; sky_low = low.lerp(mid, 0.5) * dim; Rays.put("g_sky_top", sky_up); Rays.put("g_sky_low", sky_low)
	RenderingServer.global_shader_parameter_set("g_ambient", amb); RenderingServer.global_shader_parameter_set("g_night", night)
	RenderingServer.global_shader_parameter_set("g_sun", Color(lc * sun.light_energy, 1.0 if sun.light_energy > 0.02 else 0.0))
	for m in far_mats: m.albedo_color = fog.lerp(mid, 0.75 if m.get_meta("deep") else 0.35).darkened(0.02 if m.get_meta("deep") else 0.10)

## A post or a pine between the camera and you dissolves around you, instead of hiding you.
var standing: Array = []         # [mesh, box, dissolving now]
var _veils := {}                 # material -> its dissolving twin
func _clear_view() -> void:
	var on: bool = G.main.state == "play"; var lines: Array[PackedVector3Array] = []
	for i in G.players.size():
		var p := G.players[i]; var chest := p.shown() + Vector3.UP * 0.80 if on else Vector3.ZERO; Rays.put(["g_focus", "g_focus2", "g_focus3", "g_focus4"][i], Vector4(chest.x, chest.y, chest.z, 0.62 if on else 0.0))
		if on and p.cam.is_inside_tree(): lines.append(PackedVector3Array([p.cam.global_position, chest]))
	for s: Array in standing:
		var hit := false
		for l in lines: if (s[1] as AABB).intersects_segment(l[0], l[1]) != null: hit = true; break
		if hit == s[2]: continue
		s[2] = hit; var mi: MeshInstance3D = s[0]; mi.material_override = _veil(mi.mesh.surface_get_material(0)) if hit else null
func _veil(m: Material) -> Material:
	if not _veils.has(m):
		var v: Material = null; var sm := m as ShaderMaterial
		if sm and sm.shader.resource_path in ["res://shaders/soft.gdshader", "res://shaders/tree.gdshader"]: v = sm.duplicate(); v.shader = load(sm.shader.resource_path.replace(".gdshader", "_veil.gdshader"))
		_veils[m] = v
	return _veils[m]

func _process(dt: float) -> void:
	_t += dt
	var mode: int = G.cfg.time
	if mode == 0 and hurry < 0.0: # twenty minutes from breakfast to starlight; then the night waits for you
		var waits := tod >= Days.LATE and tod < 0.86 or G.main.state != "play"; set_time(tod + (0.0 if waits else dt / (1950.0 * G.days.longer() * G.season.slow(tod))))
	else:
		var goal: float = hurry if hurry >= 0.0 else [0.0, 0.19, 0.37, 0.64][mode]
		var d := goal - tod
		if d < -0.002: d += 1.0
		if absf(d) > 0.002: set_time(tod + minf(d, dt * 0.09))
	var f := sin(_t * 9.1) * 0.10 + sin(_t * 14.7 + 1.0) * 0.08 + sin(_t * 23.3) * 0.05
	flicker = 1.0 + f
	if G.cam and G.cam.is_inside_tree(): # fine cubes near you, coarser ones far off; a few trees are checked each frame
		var sharp: float = 30.0 * [1.0, 1.0, 0.75, 0.5, 0.5][G.players.size() if G.split.on else 1]      # half the size on the screen, as good at half the distance
		for i in 12:
			_look = (_look + 1) % trees.size(); var t: Dictionary = trees[_look]; var fine: bool = G.eye_far(t.pos) < sharp * (1.1 if t.fine else 1.0)
			if fine != t.fine: t.fine = fine; (t.node as MeshInstance3D).mesh = t.lods[0 if fine else 1]
		_clear_view()
	flake_mat.set_shader_parameter("amount", air.flakes + air.swell * sin(_t * 0.03) + 0.25 * finale)
	if absf(bell_swing) > 0.001: bell_swing *= exp(-1.1 * dt); bell.rotation.z = sin(_t * 9.0) * bell_swing
	_smoke_t -= dt
	if _smoke_t <= 0.0:
		_smoke_t = 0.35
		for c in chimneys: G.fx.emit(Fx.SMOKE, c, Vector3(0.25 + randf() * 0.2, 0.75, 0.1), 5.0, 0.35, -0.02, 0.12, 1.7, Color(0.92, 0.92, 0.96, 0.42))
	if air.wind > 0.0 and G.cam and randf() < dt * 16.0 * G.players.size(): # loose snow races along the ground
		var by: Camera3D = G.eyes().pick_random(); var c := by.global_position + G.fwd(by.global_rotation.y) * randf_range(3.0, 13.0) + Fx.rnd(6.0); if not House.has(c.x, c.z) and G.season.gust(at(c.x, c.z, 0.12)): G.fx.emit(Fx.POWDER, at(c.x, c.z, 0.12), Vector3(5.5, 0.12, 0.6), 1.5, randf_range(0.18, 0.4), 0.0, 0.1, 0.5, Color(1, 1, 1, 0.42))
	_spark_t -= dt
	if _spark_t <= 0.0:
		_spark_t = randf_range(0.08, 0.3)
		G.fx.emit(Fx.SPARK, at(randf_range(-0.3, 0.3), randf_range(-0.3, 0.3), 0.7), Vector3(randf_range(-0.3, 0.3), randf_range(1.0, 2.2), randf_range(-0.3, 0.3)), randf_range(0.8, 1.8), 0.05, -0.2, 0.4, 0.0, Color(1.0, 0.62, 0.25))
	for i in range(_busy_trees.size() - 1, -1, -1):
		var t: Dictionary = _busy_trees[i]
		t.shake = maxf(0.0, t.shake - dt * 1.4); t.snow = minf(1.0, t.snow + dt / 70.0)
		_tree_look(t)
		if t.snow >= 1.0 and t.shake <= 0.0: _busy_trees.remove_at(i)
	for l: Dictionary in lanterns:
		l.t += dt
		var n: Node3D = l.node
		n.position += Vector3(sin(_t * 0.4 + l.ph) * 0.12, 0.62 + 0.2 * sin(l.ph), cos(_t * 0.3 + l.ph) * 0.12) * dt * smoothstep(0.0, 3.0, l.t)
		if n.position.y > 75: n.queue_free(); l.gone = true
	lanterns = lanterns.filter(func(l: Dictionary) -> bool: return not l.has("gone"))

var flakes: Array[ShaderMaterial] = []       # also the soft ones right by the lens
func _set_air(a: Dictionary) -> void:
	air = a; for m in flakes: m.set_shader_parameter("wind", a.wind); m.set_shader_parameter("big", a.big)
func night_over() -> void:
	hurry = -1.0; finale = 0.0
	for l: Dictionary in lanterns: (l.node as Node3D).queue_free()
	lanterns.clear()
	for t: Dictionary in _busy_trees: t.snow = 1.0; t.shake = 0.0; _tree_look(t)
	_busy_trees.clear()

func release_lanterns(n := 36) -> void:
	var mk := MK.new().lathe([Vector2(0.19, 0), Vector2(0.26, 0.18), Vector2(0.27, 0.42), Vector2(0.16, 0.58), Vector2(0.001, 0.62)], Transform3D(), Color("ffb35c"), 12, 1.5)
	var mat := G.soft(0.2); var mesh := Vox.new().sample(mk, 0.05).mesh(0.05, mat)
	for i in n:
		var a := randf() * TAU; var r := randf_range(3.0, 17.0)
		var mi := MeshInstance3D.new(); mi.mesh = mesh; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position = at(cos(a) * r, sin(a) * r, 0.8); add_child(mi)
		lanterns.append({"node": mi, "t": -randf() * 9.0, "ph": randf() * TAU})
