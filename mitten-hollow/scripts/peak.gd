class_name Peak
extends Node3D
## Grandfather Hill: the mountain behind the hollow, and the long slope down. Its shape comes out of tools/peak.py as plain data (baked/peak.dat):
## heights, the line of the run, the Pine Alley, jumps, flags, lanterns, lift and trees. Here it becomes land, forest, light and a view.
## The slope ends at z = -50 in the hollow; `s` counts the metres from there up the run, TOP is where the lift lets you off.

const DAT := "res://baked/peak.dat"
const RECT := Rect2(-8, -504, 96, 448); const SEAM := -72.0      # north of the seam the heights are the mountain's own
const LAKE := 1 << 9; const SKY := 1 << 14                       # layers: the paper mountains round the hollow, and the ones you see from up here
const FINE := 78.0                                               # so far off, steps of a quarter of a metre are no longer worth drawing
static var H := PackedFloat32Array(); static var nx := 0; static var nz := 0; static var line := PackedFloat32Array(); static var info := {}; static var alley := PackedFloat32Array()
var home_h := PackedFloat32Array(); var trees := PackedFloat32Array(); var far := PackedFloat32Array(); var wood := PackedFloat32Array()
var mat: ShaderMaterial; var trails: Trails; var env: Environment; var lamp0 := 0

## Before the hollow is built: the corner the run comes down in belongs to both.
func read(w: World) -> void:
	if not FileAccess.file_exists(DAT): push_error("no mountain"); return
	var b := FileAccess.get_file_as_bytes(DAT).decompress_dynamic(1 << 26, FileAccess.COMPRESSION_GZIP); var n := b.decode_u32(0); info = JSON.parse_string(b.slice(4, 4 + n).get_string_from_utf8()); var at := 4 + n
	var part := {}; for q: Array in info.parts: part[q[0]] = b.slice(at, at + int(q[1]) * 4).to_float32_array(); at += int(q[1]) * 4
	H = part.h; home_h = part.home; trees = part.trees; far = part.far; wood = part.wood; nx = int(info.nx); nz = int(info.nz); line = PackedFloat32Array(); for q: Array in info.line: line.append_array(q)
	alley = PackedFloat32Array(); for q: Array in info.alley: alley.append_array(q)
	w.H = home_h.duplicate()

# ---------------------------------------------------------------- the shape of it
static func has(x: float, z: float) -> bool: return z < SEAM and x > -8.0 and x < 88.0 and nx > 0
static func height(x: float, z: float) -> float:
	var fx := clampf((x + 8.0) / World.STEP, 0.0, nx - 1.001); var fz := clampf((z + 504.0) / World.STEP, 0.0, nz - 1.001); var i := int(fx); var j := int(fz); fx -= i; fz -= j; var k := j * nx + i
	return lerpf(lerpf(H[k], H[k + 1], fx), lerpf(H[k + nx], H[k + nx + 1], fx), fz)
static func up(p: Vector3) -> float: return -50.0 - p.z                                                   # metres up the run
static func on(n: Node3D) -> bool: return n.position.z < -58.0 and n.position.x > -6.0 and n.position.x < 86.0 and not (n.position.x < 21.0 and n.position.z > -79.0)      # out of the hollow and on the mountain. Behind Big Hill is still home
static func _line(s: float, c: int) -> float: var f := clampf(s / 2.0, 0.0, line.size() / 4 - 1.001); var i := int(f); return lerpf(line[i * 4 + c], line[i * 4 + 4 + c], f - i)
static func mid(s: float) -> float: return _line(s, 1)
static func half(s: float) -> float: return _line(s, 2)
static func level(s: float) -> float: return _line(s, 3)
static func side(s: float) -> float: var f := clampf((s - alley[0]) / 2.0, 0.0, alley.size() / 2 - 1.001); var i := int(f); return lerpf(alley[i * 2 + 1], alley[i * 2 + 3], f - i)
static func in_alley(s: float) -> bool: return s > alley[0] and s < alley[alley.size() - 2]
## Where the lift's rope runs, t from 0 (valley) to 1 (top).
static func rope(t: float) -> Vector2: var l: Array = info.lift; return Vector2(lerpf(l[0], l[2], t), lerpf(l[1], l[3], t))
static func rope_x(z: float) -> float: var l: Array = info.lift; return lerpf(l[0], l[2], clampf((z - l[1]) / (l[3] - l[1]), 0.0, 1.0))
## As far as you can go: the run with its woods, and the lane of the lift.
static func within(x: float, z: float) -> Vector2:
	var s := clampf(-50.0 - z, 0.0, 440.0); var c := mid(s); return Vector2(clampf(x, maxf(-5.0, c - half(s) - 16.0 - 14.0 * smoothstep(48.0, 30.0, s)), minf(85.0, maxf(c + half(s) + 14.0, rope_x(z) + 6.0))), clampf(z, -499.0, -44.0))
const YARD := Rect2(20, -50, 45, 20)                             # in front of the lift
static func inside(x: float, z: float) -> bool: return YARD.has_point(Vector2(x, z)) or z < -44.0 and z > -499.5 and within(x, z).is_equal_approx(Vector2(x, z))

# ---------------------------------------------------------------- snow
## [key, column, row, cube]: close to where somebody can be the steps are as fine as in the hollow.
static func chunks() -> Array:
	var o := []; for cj in range(-26, 2): for ci in range(5, 11):
		var x := World.ORG + ci * 16.0 + 8.0; var z := World.ORG + cj * 16.0 + 8.0; var s := clampf(-50.0 - z, 0.0, 440.0)
		if x > mid(s) - half(s) - 17.0 and x < mid(s) + half(s) + 15.0 or absf(x - rope_x(z)) < 11.0: o.append(["peak_%d_%d" % [ci, cj], ci, cj, World.CELL])
		o.append(["peakfar_%d_%d" % [ci, cj], ci, cj, World.CELL * 4.0])
	return o
func build(w: World) -> void:
	trails = Trails.new(); trails.area = RECT; trails.px_per_m = 0.0; add_child(trails); G.trails.also = trails
	var nm := Image.create(nx, nz, false, Image.FORMAT_RGF); var st := World.STEP
	for j in nz: for i in nx: var n := Vector3(H[j * nx + maxi(i - 1, 0)] - H[j * nx + mini(i + 1, nx - 1)], st * 2.0, H[maxi(j - 1, 0) * nx + i] - H[mini(j + 1, nz - 1) * nx + i]).normalized(); nm.set_pixel(i, j, Color(n.x, n.z, 0))
	mat = w.snow_mat.duplicate(); mat.set_shader_parameter("trail", trails.get_texture()); mat.set_shader_parameter("trail_rect", Vector4(RECT.position.x, RECT.position.y, RECT.size.x, RECT.size.y)); mat.set_shader_parameter("slope", ImageTexture.create_from_image(nm)); mat.set_shader_parameter("slope_rect", Vector4(-8.0 - st * 0.5, -504.0 - st * 0.5, nx * st, nz * st))
	var all := chunks(); var fine := {}; for q: Array in all: if q[3] < 0.5: fine[Vector2i(q[1], q[2])] = true
	for q: Array in all:
		var a: Array = w.baked[q[0]] if w.baked.has(q[0]) else w.ground_arrays(q[1], q[2], q[3], 0.9); if (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).is_empty(): continue
		var m := MeshInstance3D.new(); m.mesh = Vox.build(a, mat); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if q[3] < 0.5: m.visibility_range_end = FINE
		elif fine.has(Vector2i(q[1], q[2])): m.visibility_range_begin = FINE
		if m.visibility_range_begin + m.visibility_range_end > 0.0: _lod.append([m, m.visibility_range_begin, m.visibility_range_end])
		add_child(m)
	_land(w); _forest(w); _furnish(w); _paper(w)
## The country round about, as far as the eye goes from the top: six-metre cubes, and trees that are not much more than that.
static func land_arrays(f: PackedFloat32Array) -> Array: var q: Array = info.far; return World.steps_of(f, int(q[3]), int(q[4]), q[0], q[1], q[2], 0.75, 3.0)
func _land(w: World) -> void:
	var q: Array = info.far; var a: Array = w.baked["peakland"] if w.baked.has("peakland") else land_arrays(far); var m := MeshInstance3D.new(); var fm: ShaderMaterial = w.snow_mat.duplicate(); var fx := int(q[3]); var fz := int(q[4])
	var nm := Image.create(fx, fz, false, Image.FORMAT_RGF); var at := func(i: int, j: int) -> float: var v := far[clampi(j, 0, fz - 1) * fx + clampi(i, 0, fx - 1)]; return v if not is_nan(v) else far[0]
	for j in fz: for i in fx: if not is_nan(far[j * fx + i]): var n := Vector3(at.call(i - 1, j) - at.call(i + 1, j), q[2] * 2.0, at.call(i, j - 1) - at.call(i, j + 1)).normalized(); nm.set_pixel(i, j, Color(n.x, n.z, 0))
	var none := Image.create(2, 2, false, Image.FORMAT_L8); fm.set_shader_parameter("trail", ImageTexture.create_from_image(none)); fm.set_shader_parameter("slope", ImageTexture.create_from_image(nm)); fm.set_shader_parameter("slope_rect", Vector4(q[0], q[1], fx * q[2], fz * q[2]))
	m.mesh = Vox.build(a, fm); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)

## Seen from the village the top is lost in the haze. So there it stands as the other mountains do, cut out of paper, where the real one is.
func _paper(w: World) -> void:
	var n := FastNoiseLite.new(); n.seed = 5; n.frequency = 0.05; var m := MK.new(); var prev := Vector3.ZERO
	for i in 81:
		var x := -130.0 + i * 4.0; var d := absf(x - 27.0); var h := 74.0 * exp(-pow(d / 62.0, 1.55)) + 20.0 + 6.0 * n.get_noise_1d(x * 1.0) * smoothstep(4.0, 30.0, d) + 3.0 * n.get_noise_1d(x * 4.0) * smoothstep(0.0, 12.0, d); h *= smoothstep(-132.0, -96.0, x) * smoothstep(192.0, 150.0, x); var p := Vector3(x, h, -306.0)
		if i > 0: m.quad(Vector3(prev.x, -14, prev.z), Vector3(p.x, -14, p.z), p, prev, Color("a7b6d4"))
		prev = p
	var pm := StandardMaterial3D.new(); pm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; pm.cull_mode = BaseMaterial3D.CULL_DISABLED; pm.disable_fog = true; pm.set_meta("deep", false); w.far_mats.append(pm); var mi := m.node(pm, false); mi.layers = LAKE; add_child(mi)

# ---------------------------------------------------------------- forest
const LOOK := [["pine%d_1", 0.0, 27.0], ["far%d", 27.0, 80.0], ["speck%d", 80.0, 0.0]]
func _forest(w: World) -> void:
	var fm := ShaderMaterial.new(); fm.shader = preload("res://shaders/plant.gdshader"); fm.set_shader_parameter("still", 1.0); var by := {}
	for k: int in [0, 2, 4]: w.parts.append({"key": "speck%d" % k, "mk": World.pine_mesh(8, 3).scaled(World.PINES[k]), "xf": Transform3D(), "s": 0.62, "rt": false})
	for i in trees.size() / 5:
		var x := trees[i * 5]; var z := trees[i * 5 + 1]; var s := trees[i * 5 + 2]; var k := clampi(roundi((s - 0.9) / 0.2), 0, 4); var key := Vector3i(floori(x / 24.0), floori(z / 24.0), k); if not by.has(key): by[key] = []
		by[key].append([Vector3(x, w.height(x, z) - 0.12, z), s, trees[i * 5 + 3]]); w.trunk(x, z, 0.30 * s, 4.4 * s)
	var woods := {}
	for i in wood.size() / 6:
		var out := maxf(maxf(-8.0 - wood[i * 6], wood[i * 6] - 88.0), maxf(-504.0 - wood[i * 6 + 1], wood[i * 6 + 1] + 50.0)); if out < 60.0: # close enough to the run to be looked at
			var s := wood[i * 6 + 2]; var n := Vector3i(floori(wood[i * 6] / 24.0), floori(wood[i * 6 + 1] / 24.0), clampi(roundi((s - 0.9) / 0.2), 0, 4)); if not by.has(n): by[n] = []
			by[n].append([Vector3(wood[i * 6], wood[i * 6 + 4] - 0.3, wood[i * 6 + 1]), s, wood[i * 6 + 3]]); continue
		var key := Vector2i(floori(wood[i * 6] / 110.0), floori(wood[i * 6 + 1] / 110.0)); if not woods.has(key): woods[key] = []      # (squares of 110 m)
		woods[key].append([Vector3(wood[i * 6], wood[i * 6 + 4] - 0.3, wood[i * 6 + 1]), wood[i * 6 + 2], wood[i * 6 + 3]])
	for key: Vector3i in by:
		for l: Array in LOOK:
			var k := key.z if l[0] != "speck%d" else key.z / 2 * 2; var own: float = {"pine%d_1": World.PINES[key.z], "far%d": 1.2 + key.z * 0.32, "speck%d": World.PINES[k]}[l[0]]; _many(w, l[0] % k, by[key], own, fm, l[1], l[2])
	w.parts.append({"key": "dot", "mk": World.pine_mesh(6, 2).scaled(1.7), "xf": Transform3D(), "s": 1.05, "rt": false}); for key: Vector2i in woods: _many(w, "dot", woods[key], 1.7, fm, 0.0, 0.0, SKY)
	# the pines at home: nobody ever saw them from further off than across the green. From up here a few cubes each will do
	var home := {}
	for t: Dictionary in w.trees:
		if t.node == null or t.xf.origin.z < SEAM - 1.0: continue
		var key := Vector3i(floori(t.xf.origin.x / 24.0), floori(t.xf.origin.z / 24.0), t.k); if not home.has(key): home[key] = []
		home[key].append([t.xf.origin, t.s, int(t.ph * 7.0) % 4]); (t.node as MeshInstance3D).visibility_range_end = HOMELY + 12.0
	for key: Vector3i in home: var k := key.z / 2 * 2; _many(w, "speck%d" % k, home[key], World.PINES[k], fm, HOMELY, 0.0)
	for q: Array in w.ring:
		var one: MultiMeshInstance3D = q[0]; var l := []; var k := int(q[1]) / 2 * 2; for i in one.multimesh.instance_count: var xf := one.multimesh.get_instance_transform(i); l.append([xf.origin, 1.2 + q[1] * 0.32, i % 4])
		one.visibility_range_end = HOMELY + 20.0; _many(w, "speck%d" % k, l, World.PINES[k], fm, HOMELY + 20.0, 0.0)
const HOMELY := 120.0
## With the screen in two or four each view has fewer dots to spend, so the finer trees and the finer snow can stop earlier.
var _lod: Array = []
func reach(f: float) -> void: for q: Array in _lod: (q[0] as GeometryInstance3D).visibility_range_begin = q[1] * f; (q[0] as GeometryInstance3D).visibility_range_end = q[2] * f
func _many(w: World, key: String, l: Array, own: float, fm: Material, from: float, to: float, layer := 1) -> void:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = w.cubes_of(key, fm); mm.instance_count = l.size()
	for i in l.size(): mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, l[i][2] * PI / 2).scaled(Vector3.ONE * l[i][1] / own), l[i][0]))
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.visibility_range_begin = from; mi.visibility_range_end = to; mi.layers = layer; add_child(mi); if from < HOMELY and from + to > 0.0: _lod.append([mi, from, to])

# ---------------------------------------------------------------- the lift, the gates, lanterns
func _furnish(w: World) -> void:
	lamp0 = w.lamps.size(); G.lift = Lift.new(); add_child(G.lift); G.lift.build(w)
	for q: Array in [[Downhill.START, false, 5.4], [Downhill.GOAL, true, 6.6]]: # where it begins, and where you have arrived
		var s: float = q[0]; var p := w.at(mid(s), -50.0 - s); var to := Vector3(mid(s - 6.0) - mid(s), 0, 6.0); w.part("portal%d" % int(q[1]), PeakBuild.portal(q[1], q[2]), Transform3D(Basis(Vector3.UP, atan2(to.x, to.z)), p), 0.0625)
		for e: float in [-q[2], q[2]]: w.trunk(p.x + e, p.z, 0.24, 4.3); _light(w, Vector3(p.x + e * 0.5, p.y + 4.0, p.z + 0.2), 0.9)
	var n := 0; for g: Array in info.gates:
		for e: float in [-2.1, 2.1]: var m := MeshInstance3D.new(); m.mesh = w.shared("flag%d" % (n % 2), PeakBuild.flag(PeakBuild.RED if n % 2 == 0 else PeakBuild.BLUE), 0.04); m.position = w.at(g[1] + e, -50.0 - g[0]); m.layers = 3; m.visibility_range_end = 150.0; add_child(m)
		n += 1
	for l: Array in info.lamps:
		var p := w.at(l[1], -50.0 - l[0]); var in_ := mid(l[0]) < p.x; w.part("lantern", PeakBuild.lantern(), Transform3D(Basis(Vector3.UP, PI if in_ else 0.0), p), 0.05, false); _light(w, p + Vector3(-0.52 if in_ else 0.52, 2.0, 0), 1.5); w.trunk(p.x, p.z, 0.1, 2.5)
	for t: Transform3D in [G.lift.foot, G.lift.peak]: _light(w, t * Vector3(0, 2.6, 1.2), 1.3)
	var a: Transform3D = G.lift.foot; for q: Array in [["rack", PeakBuild.rack(), a * Vector3(-5.4, 0, -1.2), 1.2, 1.9], ["hillsign", PeakBuild.sign_(), a * Vector3(-7.0, 0, 6.5), 0.5, 0.2]]: var p: Vector3 = q[2]; p.y = w.height(p.x, p.z); w.part(q[0], q[1], Transform3D(Basis(Vector3.UP, q[3]), p), 0.05); w.trunk(p.x, p.z, 0.5, 1.8)
	var o := w.at(mid(Downhill.START) + 7.6, -50.0 - Downhill.START - 2.0); w.part("hillsign", PeakBuild.sign_(), Transform3D(Basis(Vector3.UP, 0.0), o), 0.05); w.trunk(o.x, o.z, 0.3, 1.8)
	var b: Transform3D = G.lift.peak; var r := b * Vector3(-7.5, 0, 1.0); r.y = w.height(r.x, r.z); w.part("rack", PeakBuild.rack(), Transform3D(Basis(Vector3.UP, 0.3), r), 0.05); w.trunk(r.x, r.z, 0.5, 1.8)
static func _light(w: World, p: Vector3, e: float) -> void: w.lamps.append({"p": p, "col": Color("ffb765"), "e": e, "r": 9.0})

# ---------------------------------------------------------------- whose eyes are up here?
## From the top you see the whole hollow, lamps and all: the mist steps back, and behind it stand other mountains.
const SAME := ["ambient_light_color", "ambient_light_energy", "fog_light_color", "fog_light_energy", "fog_sun_scatter", "background_energy_multiplier", "tonemap_exposure", "tonemap_mode", "tonemap_white", "glow_enabled", "glow_intensity", "glow_strength", "glow_bloom", "glow_hdr_threshold", "glow_blend_mode", "adjustment_enabled", "adjustment_brightness", "adjustment_contrast", "adjustment_saturation", "adjustment_color_correction"]
var _seen := {}; var _share := 0.0
func _process(dt: float) -> void:
	var any := false; for p in G.players:
		var c := p.cam; if not is_instance_valid(c): continue
		var high := c.global_position.z < -62.0 and G.main.state != "title"; any = any or high
		if _seen.get(c) != high: _seen[c] = high; c.environment = env if high else null; c.set_cull_mask_value(10, not high); c.set_cull_mask_value(15, high); c.far = 1500.0 if high else 420.0
	_share -= dt; if any and env and _share < 0.0: _share = 0.25; for k: String in SAME: env.set(k, G.world.env.get(k))
	if any and trails.px_per_m == 0.0: trails.open(8.0 if G.cfg.quality < 1 else (12.0 if G.cfg.quality < 2 else 16.0))
func air_of(w: World) -> void: env = w.env.duplicate(); env.fog_depth_begin = 120.0; env.fog_depth_end = 1250.0; env.fog_depth_curve = 0.8
