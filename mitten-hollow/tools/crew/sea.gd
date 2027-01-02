extends RefCounted
## The sea and who lives in it: sea.gd, sea_life.gd, animal.gd. They stand on a stage of their own, two kilometres to the south: a quay, a slip, rocks, a beach.
## groups: sea_level
var T: Node

const M := Vector3(0, 0, 2048); const QUAY := 1.2; const SAND := Color("e6d3a8"); const STONE := Color("9b97a0")
const ROCKS := [[-16.0, -15.0, 2.6, 1.3], [-12.6, -17.4, 1.7, 0.7], [-19.6, -18.0, 2.0, 0.9], [25.0, -20.0, 2.4, 1.1], [28.4, -22.6, 1.7, 1.5], [22.0, -24.0, 1.4, 0.5]]
static func land(x: float, z: float) -> float:
	var h := lerpf(-3.6, -11.0, smoothstep(-34.0, -76.0, z))
	if z > -40.0: # the beach, west of the quay, and how it sinks away
		var b := clampf(0.115 * (z + 9.0 + 2.2 * sin(x * 0.13)) + 0.06 * sin(x * 0.9 + z * 0.5), -3.6, 1.35); h = maxf(h, lerpf(b, h, smoothstep(-24.0, -14.0, x)))
	if x >= -22.0 and z >= -2.0: h = QUAY
	if x >= 8.0 and x < 14.0 and z < 4.0 and z > -14.0: h = maxf(-3.6, QUAY - (4.0 - z) * 0.165)
	if x >= 34.0 and x < 38.0 and z >= -30.0: h = 1.7
	for r: Array in ROCKS: var d := Vector2(x - r[0], z - r[1]).length() / float(r[2]); if d < 1.5: h = maxf(h, lerpf(r[3], -2.6, smoothstep(0.35, 1.5, d + 0.10 * sin(x * 3.1 + z * 2.3))))
	return h

var sea: Sea; var stage: Node3D
func build(light := 0.20, all := true) -> void:
	T.play(); G.main.photo = true; G.main.state = "x"; G.world.air = Days.SKY.soft; G.world.set_time(light); G.world.set_process(false); G.fx.custom_aabb = AABB(Vector3(-300, -60, -300), Vector3(600, 200, 2700))
	stage = Node3D.new(); G.main.add_child(stage); var lamps := []; for x: float in [-18.0, -8.0, 4.0, 18.0, 30.0]: lamps.append({"p": Vector3(x, QUAY + 2.6, 0.6), "col": Color("ffb45e"), "e": 1.6, "r": 9.0})
	sea = Sea.make(M, land, {"rect": Rect2(-80, -90, 160, 130), "calm": [[Rect2(-22, -30, 60, 40), 0.22, 14.0]], "lamps": lamps, "now": true}); stage.add_child(sea)
	if all: _ground(); for l: Dictionary in lamps: _lamp(l.p)
	await T.frames(2)
func _ground() -> void:
	var x0 := -64.0; var z0 := -40.0; var c := 0.25; var w := 448; var d := 272; var f := PackedFloat32Array(); f.resize(w * d); for j in d: for i in w: f[j * w + i] = maxf(land(x0 + (i + 0.5) * c, z0 + (j + 0.5) * c), -4.0)
	var arr := World.steps_of(f, w, d, x0, z0, c, 0.0625, 0.0); var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var C := PackedColorArray(); var U := PackedVector2Array(); var U2 := PackedVector2Array(); C.resize(V.size()); U.resize(V.size()); U2.resize(V.size())
	for q in range(0, V.size(), 4):
		var m := (V[q] + V[q + 2]) * 0.5; var hard := m.x > -22.1 and (m.y > 1.1 or m.z > -14.0 and m.x > 7.9 and m.x < 14.1 or m.z > -2.2) or ROCKS.any(func(r: Array) -> bool: return Vector2(m.x - r[0], m.z - r[1]).length() < float(r[2]) * 1.4)
		for k in 4: C[q + k] = STONE if hard else SAND; U[q + k] = Vector2(0.25, (MK.STONE if hard else MK.PLAIN) * 32768.0)
	arr[Mesh.ARRAY_COLOR] = C; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_TEX_UV2] = U2; var mi := MeshInstance3D.new(); mi.mesh = Vox.build(arr, G.soft(0.0)); mi.position = M; stage.add_child(mi)
	var n := MK.new().of(MK.WOOD); for x in range(-20, 34, 4): if x < 6 or x > 14: n.cyl(Vector3(x, -1.0, -2.3), Vector3(x, 1.75, -2.3), 0.16, 0.15, Color("6b4a38"), 8)
	n.box(Transform3D(Basis(), Vector3(-7.0, 1.30, -1.95)), Vector3(14.9, 0.10, 0.10), 0.02, Color("7a5138")); var b := n.cubes(0.0625, G.soft(0.2), true); b.position = M; stage.add_child(b)
func _lamp(p: Vector3) -> void:
	var m := MK.new().of(MK.IRON).cyl(Vector3(0, -2.6, 0), Vector3(0, -0.2, 0), 0.05, 0.04, Color("3a3f4c"), 7).of(MK.GLASS).ball(Vector3.ZERO, Vector3.ONE * 0.16, Color("ffc979"), 10, 1.5); var n := m.cubes(0.04, G.soft(0.2), true); n.position = M + p; stage.add_child(n)
func look(from: Vector3, to: Vector3, fov := 58.0) -> void: G.cam.far = 900.0; G.cam.fov = fov; G.cam.global_transform = Transform3D(Basis(), M + from).looking_at(M + to); G.cam.reset_physics_interpolation(); G.ui.hud.visible = false
func close() -> void: stage.queue_free(); G.world.set_process(true); G.fx.custom_aabb = AABB(Vector3(-200, -50, -200), Vector3(400, 200, 400)); await T.frames(3)

# ---------------------------------------------------------------- the water
func t_sea_level() -> void:
	var src := FileAccess.get_file_as_string("res://shaders/sea.gdshaderinc"); var re := RegEx.create_from_string("vec4\\(\\s*([-0-9.]+),\\s*([-0-9.]+),\\s*([-0-9.]+),\\s*([-0-9.]+)\\)"); var from := src.find("const vec4 WAVE[5]"); var got := []
	for m in re.search_all(src.substr(from, src.find("};", from) - from)): got.append([float(m.get_string(1)), float(m.get_string(2)), float(m.get_string(3)), float(m.get_string(4))])
	T.ok(got.size() == 5 and got == Sea.WAVE, "the shader and the script know the same five waves (%d read)" % got.size())
	for w: Array in Sea.WAVE: var turns: float = w[2] * Sea.ROUND / TAU; if absf(turns - roundf(turns)) > 1e-3: T.ok(false, "a wave that jumps when the clock begins again: %.4f turns" % turns)

# ---------------------------------------------------------------- pictures
func s_seaday() -> void: await build(0.10); look(Vector3(-4, 3.4, 4.0), Vector3(3, 0.0, -20)); await T.wait(1.2)
func s_seadusk() -> void: await build(0.385); look(Vector3(2, 3.2, 1.0), Vector3(-10, 0.6, -30)); await T.wait(1.2)
func s_seanight() -> void: await build(0.64); look(Vector3(-30, 2.8, -13), Vector3(4, 0.8, -2)); await T.wait(1.2)
func s_seaquay() -> void: await build(0.12); look(Vector3(1.0, 1.9, -7.5), Vector3(-7, 0.0, -1.5), 50.0); await T.wait(1.2)
func s_seabeach() -> void: await build(0.12); look(Vector3(-30, 2.2, 1.0), Vector3(-38, -0.2, -12)); await T.wait(1.2)
func s_seafar() -> void: await build(0.20); look(Vector3(36, 9.0, -28), Vector3(-10, 4.0, -120)); await T.wait(1.2)
