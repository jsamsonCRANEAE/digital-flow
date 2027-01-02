class_name FishGear
extends RefCounted
## What you fish with, and what stands round the hole in the ice: modelled once, on spare cores, and shared by everybody. Rods point along -z, like everybody's nose.

const CORK := Color("c99a62"); const ROD := Color("6a4630"); const STEEL := Color("aab2bd"); const IRON := Color("3c4256"); const WOOD := Color("a8764a"); const WOOD2 := Color("8a5c3a"); const GOLD := Color("ffc94a")
const JOINTS := [0.16, 0.20, 0.22, 0.22]      # how long each part of the rod is; it bends between them
static var _mesh := {}; static var _wait := {}; static var _mats := {}

static func _bx(m: MK, at: Vector3, h: Vector3, c: Color, r := 0.01, turn := Vector3.ZERO, glow := 0.0) -> MK: return m.box(Transform3D(Basis.from_euler(turn), at), h, minf(r, minf(h.x, minf(h.y, h.z)) * 0.5), c, glow)
static func shape(id: String) -> MK:
	var m := MK.new(); var r := RandomNumberGenerator.new(); r.seed = 7
	match id:
		"grip": m.of(MK.WOOD).cyl(Vector3(0, 0, 0.13), Vector3(0, 0, -0.16), 0.019, 0.017, CORK, 10).of(MK.BRASS).cyl(Vector3(0, 0, 0.135), Vector3(0, 0, 0.115), 0.022, 0.022, STEEL, 10).cyl(Vector3(-0.022, -0.042, -0.05), Vector3(0.022, -0.042, -0.05), 0.033, 0.033, STEEL, 14).cyl(Vector3(0, -0.005, -0.05), Vector3(0, -0.04, -0.05), 0.010, 0.010, IRON, 6)
		"crank": m.of(MK.BRASS).cyl(Vector3(0.022, 0, 0), Vector3(0.042, 0, 0), 0.008, 0.008, IRON, 6); _bx(m, Vector3(0.042, 0.018, 0), Vector3(0.006, 0.026, 0.006), IRON); m.of(MK.WOOD).cyl(Vector3(0.042, 0.042, 0), Vector3(0.068, 0.042, 0), 0.011, 0.011, CORK, 8)
		"rod1": m.of(MK.WOOD).cyl(Vector3.ZERO, Vector3(0, 0, -0.205), 0.012, 0.011, ROD, 8)
		"rod2": m.of(MK.WOOD).cyl(Vector3.ZERO, Vector3(0, 0, -0.225), 0.010, 0.009, ROD, 8)
		"rod3": m.of(MK.WOOD).cyl(Vector3.ZERO, Vector3(0, 0, -0.225), 0.008, 0.006, ROD, 8).of(MK.BRASS).ball(Vector3(0, 0.004, -0.222), Vector3.ONE * 0.011, STEEL, 6)
		"wrap": for z: float in [-0.012, -0.10, -0.19]: m.of(MK.KNIT).cyl(Vector3(0, 0, z + 0.010), Vector3(0, 0, z - 0.010), 0.0165, 0.0165, Color.WHITE, 8)      # in the colour of your coat
		"bob": m.of(MK.GLAZE).ball(Vector3.ZERO, Vector3(0.032, 0.030, 0.032), Color("fff8ea"), 12).of(MK.WOOD).cyl(Vector3(0, -0.07, 0), Vector3(0, 0.075, 0), 0.006, 0.006, ROD, 6)
		"bobcap": m.of(MK.GLAZE).ball(Vector3(0, 0.014, 0), Vector3(0.036, 0.024, 0.036), Color.WHITE, 12)
		"ring": m.torus(Vector3.ZERO, 0.24, 0.022, Color.WHITE, 28, 6)
		"stool": # with a knitted cushion
			for k in 3: var a := k * TAU / 3.0 + 0.5; m.of(MK.WOOD).cyl(Vector3(cos(a) * 0.20, 0, sin(a) * 0.20), Vector3(cos(a) * 0.12, 0.34, sin(a) * 0.12), 0.026, 0.030, WOOD2, 8)
			m.of(MK.WOOD).cyl(Vector3(0, 0.33, 0), Vector3(0, 0.385, 0), 0.215, 0.215, WOOD, 20).of(MK.KNIT).ball(Vector3(0, 0.395, 0), Vector3(0.20, 0.050, 0.20), Color("c8433f"), 18); for k in 8: var a := k * TAU / 8.0; m.ball(Vector3(cos(a) * 0.12, 0.437, sin(a) * 0.12), Vector3(0.026, 0.012, 0.026), Color("f3dfb2"), 6)
		"crate":
			m.of(MK.WOOD); for s: float in [-1.0, 1.0]: for k in 3: _bx(m, Vector3(0, 0.075 + k * 0.125, s * 0.185), Vector3(0.215, 0.052, 0.014), WOOD if k % 2 else Color("b8875a")); _bx(m, Vector3(s * 0.205, 0.075 + k * 0.125, 0), Vector3(0.014, 0.052, 0.185), WOOD2 if k % 2 else WOOD)
			for s: float in [-1.0, 1.0]: for t: float in [-1.0, 1.0]: _bx(m, Vector3(s * 0.188, 0.19, t * 0.168), Vector3(0.022, 0.19, 0.022), WOOD2)
			for k in 4: _bx(m, Vector3(-0.158 + k * 0.105, 0.400, 0), Vector3(0.046, 0.015, 0.205), WOOD if k % 2 else Color("b8875a"))
			m.of(MK.KNIT); _bx(m, Vector3(0, 0.425, 0), Vector3(0.16, 0.012, 0.15), Color("3f7f6b"), 0.01)
		"log": m.of(MK.WOOD_Y).cyl(Vector3(0, 0, 0), Vector3(0, 0.40, 0), 0.215, 0.200, Color("7a5138"), 18, 0, 0.0).cyl(Vector3(0, 0.395, 0), Vector3(0, 0.42, 0), 0.185, 0.185, Color("d8ab74"), 18).torus(Vector3(0, 0.418, 0), 0.11, 0.008, Color("b5854f"), 16, 4).torus(Vector3(0, 0.418, 0), 0.055, 0.008, Color("b5854f"), 10, 4).ball(Vector3(0.19, 0.17, 0.08), Vector3(0.05, 0.05, 0.05), Color("7a5138"), 8).ball(Vector3(0.0, 0.03, 0.0), Vector3(0.26, 0.05, 0.26), G.SNOW, 14)
		"churn": # an old milk churn with a folded blanket on top
			m.of(MK.BRASS).lathe([Vector2(0.001, 0), Vector2(0.185, 0.0), Vector2(0.195, 0.03), Vector2(0.185, 0.26), Vector2(0.13, 0.33), Vector2(0.14, 0.385), Vector2(0.001, 0.39)], Transform3D(), Color("8f9aa8"), 20).torus(Vector3(0, 0.05, 0), 0.19, 0.012, Color("6f7a88"), 20, 5).torus(Vector3(0, 0.24, 0), 0.188, 0.012, Color("6f7a88"), 20, 5)
			m.of(MK.CLOTH); _bx(m, Vector3(0, 0.405, 0), Vector3(0.19, 0.022, 0.17), Color("4a6fb5"), 0.02); _bx(m, Vector3(0, 0.432, 0), Vector3(0.18, 0.014, 0.16), Color("ece2cf"), 0.012)
		"bucket": # with water in it. Somebody always brings one, and nobody has ever put a fish in
			m.of(MK.BRASS).lathe([Vector2(0.001, 0.01), Vector2(0.105, 0.01), Vector2(0.145, 0.25), Vector2(0.155, 0.262), Vector2(0.135, 0.262), Vector2(0.128, 0.20)], Transform3D(), STEEL, 20).torus(Vector3(0, 0.16, 0), 0.134, 0.007, Color("8a92a0"), 18, 5).of(MK.GLASS).cyl(Vector3(0, 0.19, 0), Vector3(0, 0.215, 0), 0.126, 0.126, Color("3f7f9a"), 18)
			var p := []; for k in 11: var a := PI * k / 10.0; p.append(Vector3(cos(a) * 0.15, 0.25 + sin(a) * 0.055, 0.02 + sin(a) * 0.13))
			m.of(MK.IRON).tube(p, 0.007, IRON, 5)
		"lantern":
			m.of(MK.IRON).cyl(Vector3(0, 0, 0), Vector3(0, 0.035, 0), 0.10, 0.085, IRON, 14).lathe([Vector2(0.085, 0.245), Vector2(0.09, 0.265), Vector2(0.045, 0.315), Vector2(0.03, 0.35), Vector2(0.001, 0.355)], Transform3D(), IRON, 14); for k in 4: var a := k * TAU / 4.0 + PI / 4.0; m.cyl(Vector3(cos(a) * 0.078, 0.03, sin(a) * 0.078), Vector3(cos(a) * 0.078, 0.25, sin(a) * 0.078), 0.008, 0.008, IRON, 5)
			var p := []; for k in 9: var a := PI * k / 8.0; p.append(Vector3(cos(a) * 0.06, 0.34 + sin(a) * 0.075, 0))
			m.tube(p, 0.007, IRON, 5).of(MK.GLASS).cyl(Vector3(0, 0.05, 0), Vector3(0, 0.235, 0), 0.062, 0.062, Color("ffd58a"), 12, 1.5).ball(Vector3(0, 0.12, 0), Vector3(0.03, 0.055, 0.03), Color("fff3d0"), 8, 2.2)
		"sign": # a wooden fish on a post, so that you find the place from the shore
			m.of(MK.WOOD).cyl(Vector3(0, -0.02, 0), Vector3(0.01, 1.12, 0), 0.038, 0.032, WOOD2, 8); m.ball(Vector3(0, 1.03, 0.045), Vector3(0.27, 0.125, 0.022), Color("5f9ab0"), 18); _bx(m, Vector3(0.29, 1.03, 0.045), Vector3(0.055, 0.055, 0.018), Color("5f9ab0"), 0.005, Vector3(0, 0, 0.78)); _bx(m, Vector3(0.335, 1.03, 0.045), Vector3(0.03, 0.10, 0.018), Color("4f86a0"), 0.005)
			_bx(m, Vector3(-0.02, 1.15, 0.045), Vector3(0.07, 0.03, 0.016), Color("d9534a")); m.ball(Vector3(-0.17, 1.065, 0.064), Vector3(0.026, 0.026, 0.012), Color("fff3df"), 8).ball(Vector3(-0.172, 1.065, 0.074), Vector3(0.012, 0.012, 0.010), Color("1c1a26"), 6); for k in 3: m.ball(Vector3(-0.03 + k * 0.075, 1.01, 0.066), Vector3(0.018, 0.045, 0.008), Color("86bccb"), 6)
			m.of(MK.SNOWY).ball(Vector3(-0.02, 1.185, 0.03), Vector3(0.13, 0.026, 0.045), G.SNOW, 10).ball(Vector3(0, 0.02, 0), Vector3(0.20, 0.085, 0.18), G.SNOW, 12)
		"heap": m.of(MK.SNOWY).ball(Vector3(0, 0.0, 0), Vector3(0.24, 0.075, 0.24), G.SNOW, 14).ball(Vector3(0.14, 0.0, 0.1), Vector3(0.14, 0.05, 0.12), G.SNOW, 10)
		"patch": m.of(MK.GLASS).cyl(Vector3(0, -0.005, 0), Vector3(0, 0.012, 0), Fishing.HOLE_R, Fishing.HOLE_R, Color("bcdcea"), 20, 0.02); m.of(MK.SNOWY); for k in 11: var a := k * TAU / 11.0; m.ball(Vector3(cos(a) * 0.19, 0.0, sin(a) * 0.19), Vector3(0.045, 0.022, 0.04), G.SNOW, 6)
		"auger": # a hand auger: a spiral with two blades, and a bent handle to go round with
			m.of(MK.IRON).cyl(Vector3(0, 0.0, 0), Vector3(0, 0.62, 0), 0.016, 0.016, IRON, 8).cyl(Vector3(0, 0.62, 0), Vector3(0.11, 0.68, 0), 0.014, 0.014, IRON, 6).cyl(Vector3(0.11, 0.68, 0), Vector3(0.11, 0.86, 0), 0.014, 0.014, IRON, 6).cyl(Vector3(0.11, 0.86, 0), Vector3(0, 0.92, 0), 0.014, 0.014, IRON, 6).cyl(Vector3(0, 0.92, 0), Vector3(0, 1.0, 0), 0.014, 0.014, IRON, 6)
			m.of(MK.WOOD).cyl(Vector3(0.11, 0.70, 0), Vector3(0.11, 0.84, 0), 0.024, 0.024, CORK, 10).ball(Vector3(0, 1.02, 0), Vector3(0.045, 0.030, 0.045), Color("c8433f"), 10); var p := []; for k in 33: var a := k * TAU / 11.0; p.append(Vector3(cos(a) * 0.085, 0.01 + k * 0.0125, sin(a) * 0.085))
			m.of(MK.BRASS).tube(p, 0.022, Color("d9793a"), 6).cyl(Vector3(0, 0.0, 0), Vector3(0, 0.03, 0), 0.105, 0.11, STEEL, 14)
		"ladle": m.of(MK.WOOD).cyl(Vector3(0, 0, 0.06), Vector3(0, 0, -0.34), 0.014, 0.012, CORK, 8).of(MK.BRASS).cyl(Vector3(0, 0, -0.34), Vector3(0, -0.01, -0.56), 0.008, 0.008, STEEL, 6).lathe([Vector2(0.001, -0.045), Vector2(0.05, -0.038), Vector2(0.075, 0.0), Vector2(0.068, 0.006), Vector2(0.045, -0.026)], Transform3D(Basis(), Vector3(0, -0.01, -0.62)), STEEL, 16)
		"jig": m.of(MK.GLAZE).ball(Vector3(0, 0.0, 0), Vector3(0.016, 0.018, 0.016), Color("f07d2e"), 8).of(MK.BRASS).tube([Vector3(0, -0.01, 0), Vector3(0, -0.045, 0), Vector3(0, -0.058, -0.014), Vector3(0, -0.045, -0.026)], 0.005, STEEL, 5).of(MK.PLAIN).ball(Vector3(0, -0.052, -0.012), Vector3(0.009, 0.016, 0.009), Color("f3e3bd"), 6)
		"spring": m.of(MK.BRASS).cyl(Vector3.ZERO, Vector3(0, 0, -0.125), 0.0045, 0.0045, STEEL, 5).of(MK.GLAZE).ball(Vector3(0, 0, -0.130), Vector3.ONE * 0.013, Color("ff5a3c"), 8)
		"box": # wood outside, tin inside, rope to carry it by
			m.of(MK.WOOD); for s: float in [-1.0, 1.0]: for k in 2: _bx(m, Vector3(0, 0.065 + k * 0.105, s * 0.135), Vector3(0.235, 0.049, 0.014), [WOOD, Color("b8875a")][k]); _bx(m, Vector3(s * 0.222, 0.065 + k * 0.105, 0), Vector3(0.014, 0.049, 0.135), [Color("b8875a"), WOOD][k])
			_bx(m, Vector3(0, 0.012, 0), Vector3(0.235, 0.012, 0.145), WOOD2); for s: float in [-1.0, 1.0]: for t: float in [-1.0, 1.0]: _bx(m, Vector3(s * 0.232, 0.115, t * 0.145), Vector3(0.012, 0.112, 0.012), STEEL, 0.003)
			m.of(MK.KNIT); for s: float in [-1.0, 1.0]: m.tube([Vector3(s * 0.238, 0.16, -0.07), Vector3(s * 0.275, 0.12, -0.03), Vector3(s * 0.275, 0.12, 0.03), Vector3(s * 0.238, 0.16, 0.07)], 0.011, Color("e8d9a0"), 6)
		"iced": m.of(MK.GLASS); for k in 26: var s := r.randf_range(0.022, 0.036); _bx(m, Vector3(r.randf_range(-0.19, 0.19), r.randf_range(0.10, 0.165), r.randf_range(-0.10, 0.10)), Vector3.ONE * s, [Color("c6e4f0"), Color("e6f4fa"), Color("a9d2e6")][k % 3], 0.006, Vector3(r.randf(), r.randf() * 3.0, r.randf()), 0.05)
		"lid":
			m.of(MK.WOOD); for k in 3: _bx(m, Vector3(0, 0.016, 0.045 + k * 0.092), Vector3(0.245, 0.014, 0.044), [WOOD, Color("b8875a"), WOOD][k])
			for s: float in [-1.0, 1.0]: _bx(m, Vector3(s * 0.17, 0.034, 0.137), Vector3(0.018, 0.007, 0.140), WOOD2)
			m.of(MK.PLAIN).ball(Vector3(0, 0.034, 0.137), Vector3(0.075, 0.007, 0.036), Color("5f9ab0"), 12); _bx(m, Vector3(0.088, 0.034, 0.137), Vector3(0.020, 0.006, 0.030), Color("5f9ab0"))
		"straps": m.of(MK.LEATHER); for s: float in [-1.0, 1.0]: m.tube([Vector3(s * 0.14, 0.22, 0.14), Vector3(s * 0.15, 0.30, 0.26), Vector3(s * 0.16, 0.16, 0.44), Vector3(s * 0.15, 0.02, 0.30), Vector3(s * 0.14, 0.03, 0.15)], 0.016, Color("7a4a30"), 6)
		"parcel": m.of(MK.CLOTH).ball(Vector3.ZERO, Vector3(0.155, 0.045, 0.058), Color("f4ead2"), 14); _bx(m, Vector3(0.165, 0, 0), Vector3(0.022, 0.026, 0.038), Color("e9dcc0")); _bx(m, Vector3(-0.165, 0, 0), Vector3(0.022, 0.026, 0.038), Color("e9dcc0")); m.of(MK.KNIT); for x: float in [-0.07, 0.07]: m.torus(Vector3(x, 0, 0), 0.050, 0.006, Color("c8433f"), 14, 5, 0, 0, Vector3(0, 0, PI / 2))
		"rim": # what came out of the hole lies round it: blocks of ice, crumbs and a little snow
			for k in 20: var a := k * TAU / 20.0 + r.randf_range(-0.05, 0.05); var o := Fishing.HOLE_R + r.randf_range(0.02, 0.07); var s := r.randf_range(0.022, 0.044); m.of(MK.SNOWY).ball(Vector3(cos(a) * o, s * 0.25, sin(a) * o), Vector3(s * 1.5, s, s * 1.3), G.SNOW.lerp(Color("bcd8ea"), r.randf() * 0.7), 7, 0, 0, Vector3(0, a, 0))
			for k in 7: var a := r.randf_range(0.2, 2.4); var o := Fishing.HOLE_R + r.randf_range(0.10, 0.20); var s := r.randf_range(0.02, 0.036); m.of(MK.GLASS); _bx(m, Vector3(cos(a) * o, s * 0.8, sin(a) * o), Vector3(s * 1.5, s, s), [Color("a9d2e6"), Color("c6e4f0"), Color("8fc0da")][k % 3], 0.008, Vector3(r.randf_range(-0.3, 0.3), a * 2.0, r.randf_range(-0.3, 0.3)), 0.03)
		"wall": for k in 2: m.of(MK.GLASS).lathe([Vector2(Fishing.HOLE_R + 0.01, -0.16 + k * 0.08), Vector2(Fishing.HOLE_R + 0.01, -0.08 + k * 0.08)], Transform3D(), [Color("6fb0cc"), Color("a4d3e6")][k], 48, 0.05)
		"blocks": for k in 5: var s := r.randf_range(0.10, 0.15); m.of(MK.GLASS); _bx(m, [Vector3(0, 0.12, 0), Vector3(0.28, 0.10, 0.05), Vector3(0.13, 0.33, 0.02), Vector3(-0.25, 0.09, 0.10), Vector3(0.08, 0.10, 0.27)][k], Vector3(s, s * 0.85, s * 0.9), [Color("a9d2e6"), Color("8fc0da"), Color("c6e4f0")][k % 3], 0.012, Vector3(0, k * 0.9, r.randf_range(-0.10, 0.10)), 0.03); m.of(MK.SNOWY).ball(Vector3(0.05, 0.0, 0.08), Vector3(0.48, 0.06, 0.36), G.SNOW, 12)
	return m
const FINE := {"stool": 0.02, "crate": 0.02, "log": 0.025, "churn": 0.02, "bucket": 0.0175, "lantern": 0.0175, "sign": 0.025, "rim": 0.02, "wall": 0.02, "heap": 0.03, "patch": 0.025, "auger": 0.016, "ladle": 0.015, "jig": 0.0075, "spring": 0.0075, "box": 0.0175, "iced": 0.0175, "lid": 0.0175, "parcel": 0.015, "straps": 0.0175, "blocks": 0.03125, "ring": 0.045, "crank": 0.01, "bob": 0.0125, "bobcap": 0.0125}
## One of them. The node is there at once; if nobody has ever needed one, its cubes come a few pictures later.
static func piece(id: String, mat: Material = null, shadow := true) -> MeshInstance3D:
	if _mesh.has(id): var n := MeshInstance3D.new(); n.mesh = _mesh[id]; n.material_override = mat if mat else G.soft_mat; n.layers = 3 if shadow else 1; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return n
	var box := []; var n: MeshInstance3D = MK.soon(func() -> MeshInstance3D: return shape(id).cubes(FINE.get(id, 0.0125), G.soft_mat, shadow), func() -> void: if is_instance_valid(box[0]) and (box[0] as MeshInstance3D).mesh: _mesh[id] = (box[0] as MeshInstance3D).mesh); box.append(n)
	if mat: n.material_override = mat
	return n
## The same thing in somebody's own colour.
static func dyed(c: Color) -> ShaderMaterial:
	if not _mats.has(c): var m := G.soft(0.5); m.set_shader_parameter("tint", c); _mats[c] = m
	return _mats[c]
static func plain(c: Color) -> StandardMaterial3D:
	if not _mats.has([c]): var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.albedo_color = c; m.disable_fog = true; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA if c.a < 1.0 else BaseMaterial3D.TRANSPARENCY_DISABLED; _mats[[c]] = m
	return _mats[[c]]
## A row of little cubes that can be laid anywhere: a line, or a pointing hand.
static func beads(n: int, c: Color, shadow := false) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; var b := BoxMesh.new(); b.size = Vector3.ONE; mm.mesh = b; mm.instance_count = n; var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.material_override = plain(c); o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return o
## Somebody under the water, seen from above: a dark shape in two halves. Its nose points along -z.
static func shade() -> Node3D:
	var n := Node3D.new(); var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color = Color(0.02, 0.05, 0.10, 0.0); m.disable_fog = true; m.cull_mode = BaseMaterial3D.CULL_DISABLED; n.set_meta("mat", m); var tail := Node3D.new(); n.add_child(tail); tail.name = "tail"; tail.position.z = 0.10
	for half in 2:
		if not _mesh.has("shade%d" % half):
			var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var u := 0.0625; var rows: Array = [[-5, 1], [-4, 1], [-3, 2], [-2, 2], [-1, 2], [0, 2], [1, 1]] if half == 0 else [[0, 1], [1, 1], [2, 1], [3, 2], [4, 2]]
			for q: Array in rows: var w: float = float(q[1]) * 0.03125 + (0.0 if q[1] > 1 else 0.0); var z: float = float(q[0]) * u; for v: Vector3 in [Vector3(-w, 0, z), Vector3(w, 0, z), Vector3(w, 0, z + u), Vector3(-w, 0, z), Vector3(w, 0, z + u), Vector3(-w, 0, z + u)]: st.set_normal(Vector3.UP); st.add_vertex(v)
			_mesh["shade%d" % half] = st.commit()
		var i := MeshInstance3D.new(); i.mesh = _mesh["shade%d" % half]; i.material_override = m; i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; (n if half == 0 else tail).add_child(i)
	return n
