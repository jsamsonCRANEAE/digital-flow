extends RefCounted
## The sea and who lives in it: sea.gd, sea_life.gd, animal.gd and the kinds. They have a place of their own to be tried out in: a quay, a slip, rocks, a beach.
## groups: sea_level,sea_shore sea_rest,sea_seals sea_birds,sea_otters sea_deep,sea_crabs sea_answer,sea_far sea_hands,sea_cost
var T: Node

class Cove:
	const QUAY := 1.2; const SAND := Color("e6d3a8"); const STONE := Color("8b8791")
	const ROCKS := [[-16.0, -15.0, 2.6, 1.3], [-12.6, -17.4, 1.7, 0.7], [-19.6, -18.0, 2.0, 0.9], [25.0, -20.0, 2.4, 1.1], [28.4, -22.6, 1.7, 1.5], [22.0, -24.0, 1.4, 0.5]]
	static func ground(x: float, z: float) -> float:
		var h := lerpf(-3.6, -11.0, smoothstep(-34.0, -76.0, z))
		if z > -40.0: # the beach, west of the quay, and how it sinks away
			var b := clampf(0.115 * (z + 9.0 + 2.2 * sin(x * 0.13)) + 0.06 * sin(x * 0.9 + z * 0.5), -3.6, 1.35); h = maxf(h, lerpf(b, h, smoothstep(-24.0, -14.0, x)))
		if x >= -22.0 and z >= -2.0: h = QUAY
		if x >= 8.0 and x < 14.0 and z < 4.0 and z > -14.0: h = maxf(-3.6, QUAY - (4.0 - z) * 0.165)
		if x >= 34.0 and x < 38.0 and z >= -30.0: h = 1.7
		for r: Array in ROCKS: var d := Vector2(x - r[0], z - r[1]).length() / float(r[2]); if d < 1.5: h = maxf(h, lerpf(r[3], -2.6, smoothstep(0.35, 1.5, d + 0.10 * sin(x * 3.1 + z * 2.3))))
		return h
	static func walkable(x: float, z: float) -> bool: return ground(x, z) > -0.35
	static func home() -> Vector2: return Vector2(0, 4)
	static func solids() -> Array: return []
	static func lamps() -> Array: return [-18.0, -8.0, 4.0, 18.0, 30.0].map(func(x: float) -> Dictionary: return {"p": Vector3(x, QUAY + 2.6, 0.6), "col": Color("ffb45e"), "e": 1.6, "r": 9.0})
	static func meshes() -> Array: return [["floor", _floor, func() -> Material: return G.soft(0.0)]]
	static func _floor() -> Array:
		var x0 := -64.0; var z0 := -40.0; var c := 0.25; var w := 448; var d := 272; var f := PackedFloat32Array(); f.resize(w * d); for j in d: for i in w: f[j * w + i] = maxf(ground(x0 + (i + 0.5) * c, z0 + (j + 0.5) * c), -4.0)
		var arr := World.steps_of(f, w, d, x0, z0, c, 0.0625, 0.0); var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var C := PackedColorArray(); var U := PackedVector2Array(); var U2 := PackedVector2Array(); C.resize(V.size()); U.resize(V.size()); U2.resize(V.size())
		for q in range(0, V.size(), 4):
			var m := (V[q] + V[q + 2]) * 0.5; var hard := m.x > -22.1 and (m.y > 1.1 or m.z > -14.0 and m.x > 7.9 and m.x < 14.1 or m.z > -2.2) or ROCKS.any(func(r: Array) -> bool: return Vector2(m.x - r[0], m.z - r[1]).length() < float(r[2]) * 1.4)
			for k in 4: C[q + k] = STONE if hard else SAND; U[q + k] = Vector2(0.25, (MK.PLAIN) * 32768.0)
		arr[Mesh.ARRAY_COLOR] = C; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_TEX_UV2] = U2; return arr
	static func parts() -> Array:
		var o := [["posts", _posts, Transform3D(), 0.0625, true]]; for l: Dictionary in lamps(): o.append(["lamp", _lamp, Transform3D(Basis(), l.p), 0.04, false])
		return o
	static func _posts() -> MK:
		var n := MK.new().of(MK.WOOD); for x in range(-20, 34, 4): if x < 6 or x > 14: n.cyl(Vector3(x, -1.0, -2.3), Vector3(x, 1.75, -2.3), 0.16, 0.15, Color("6b4a38"), 8)
		return n.box(Transform3D(Basis(), Vector3(-7.0, 1.30, -1.95)), Vector3(14.9, 0.10, 0.10), 0.02, Color("7a5138"))
	static func _lamp() -> MK: return MK.new().of(MK.IRON).cyl(Vector3(0, -2.6, 0), Vector3(0, -0.2, 0), 0.05, 0.04, Color("3a3f4c"), 7).of(MK.GLASS).ball(Vector3.ZERO, Vector3.ONE * 0.16, Color("ffc979"), 10, 1.5)
	static func spots() -> Dictionary:
		return {"seals": [{"at": Vector3(9.2, 0, 0.6), "yaw": 0.7, "sea": Vector3(10.4, 0, -8.6), "tone": 0}, {"at": Vector3(11.2, 0, 1.9), "yaw": -0.6, "sea": Vector3(11.2, 0, -8.8), "tone": 1}, {"at": Vector3(13.0, 0, 0.2), "yaw": 1.5, "sea": Vector3(11.8, 0, -8.6), "tone": 0}, {"at": Vector3(9.6, 0, 3.0), "yaw": -0.2, "sea": Vector3(10.8, 0, -8.4), "tone": 2}],
			"otters": [{"at": Vector3(-6, 0, -8), "wide": 1.6}, {"at": Vector3(2.5, 0, -13), "wide": 1.6}], "puffins": {"n": 4, "perch": [[Vector3(-16.0, 0, -15.0), 2.0], [Vector3(-15.4, 0, -15.6), 0.5], [Vector3(-12.6, 0, -17.4), 1.0], [Vector3(-19.6, 0, -18.0), 1.0], [Vector3(-13.0, 0, -0.4), 0.0], [Vector3(-11.6, 0, 0.2), 0.4], [Vector3(-16.5, 0, -14.4), 3.0], [Vector3(25.0, 0, -20.0), 1.0]]},
			"gulls": {"n": 3, "perch": [-20.0, -16.0, -12.0, -4.0, 0.0, 4.0, 16.0].map(func(x: float) -> Array: return [Vector3(x, 1.75, -2.3), 0.0])}, "crabs": [{"at": Vector3(-31, 0, -5), "tone": 0}, {"at": Vector3(-33.5, 0, -3.5), "tone": 1}, {"at": Vector3(-36, 0, -5.5), "tone": 2}, {"at": Vector3(-29.5, 0, -2.5), "tone": 0}],
			"dolphins": {"n": 3, "from": Vector3(-56, 0, -32), "to": Vector3(62, 0, -38)}, "whale": {"from": Vector3(-30, 0, -150), "to": Vector3(60, 0, -165)}}
	static func begin(p: Place) -> void:
		var s := Sea.make(p.O, ground, {"rect": Rect2(-80, -90, 160, 130), "calm": [[Rect2(-22, -30, 60, 40), 0.22, 14.0]], "lamps": lamps(), "now": true}); p.add_child(s); p.things.sea = s; var l := SeaLife.make(p.O, spots()); p.add_child(l); p.things.life = l
	static func offer(_pl: Place, p: Player) -> Array: return SeaLife.me.offer(p, true) if SeaLife.me else []
	static func bye(p: Place) -> void: p.things.sea.queue_free(); p.things.life.queue_free()

const M := Vector3(0, 0, 2048)
var life: SeaLife; var sea: Sea
func start(n := 1) -> void:
	T.fresh(); T._hands(); G.places._put_away(); G.places.maps.cove = Cove; if n > 1: await T.crew(n)
	T.play(); G.main.using_pad = false; G.places.call_for("cove"); for i in 900: if not G.places.ready_("cove"): await T.frames(1)
	life = SeaLife.me; sea = Sea.me; for i in 900: if not life.ready_ok: await T.frames(1)
	for p in G.players: put(p, 0.0, 4.0)
	await T.sim(0.2)
func end() -> void: G.places.home(); G.places._put_away(); G.places.maps.erase("cove"); G.places.been = {}; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
## Somebody stands there, and does nothing.
func put(p: Player, x: float, z: float, yaw := 0.0) -> void: p.mode = "free"; p.vel = Vector3.ZERO; p.wish = Vector3.ZERO; p.position = Vector3(x, G.world.ground(x, 2048.0 + z), 2048.0 + z); p.yaw = yaw; p.cam_yaw = yaw; p.cam_pitch = -0.2; p.reset_physics_interpolation()
func of(kind: String) -> Array: return life.all.filter(func(a: Animal) -> bool: return a.kind == kind)
func flat(a: Vector3, b: Vector3) -> float: return G.flat(a - b).length()

# ---------------------------------------------------------------- the water
func t_sea_level() -> void:
	var src := FileAccess.get_file_as_string("res://shaders/sea.gdshaderinc"); var re := RegEx.create_from_string("vec4\\(\\s*([-0-9.]+),\\s*([-0-9.]+),\\s*([-0-9.]+),\\s*([-0-9.]+)\\)"); var from := src.find("const vec4 WAVE[5]"); var got := []
	for m in re.search_all(src.substr(from, src.find("};", from) - from)): got.append([float(m.get_string(1)), float(m.get_string(2)), float(m.get_string(3)), float(m.get_string(4))])
	T.ok(got.size() == 5 and got == Sea.WAVE, "the shader and the script know the same five waves (%d read)" % got.size())
	for w: Array in Sea.WAVE: var turns: float = w[2] * Sea.ROUND / TAU; if absf(turns - roundf(turns)) > 1e-3: T.ok(false, "a wave that jumps when the clock begins again: %.4f turns" % turns)
	T.ok("h += WAVE[i].w * sin(dot(p, WAVE[i].xy) + clock * WAVE[i].z)" in src and "wave(p) * land(p).b" in src, "and put them together the same way"); var far := 0.0; for i in 400: var x := randf_range(-90, 90); var z := randf_range(-90, 90); var t := randf() * 600.0; far = maxf(far, absf(Sea.level(x, z, t) - Sea.level(x, z, t + Sea.ROUND))); if absf(Sea.level(x, z, t)) > 0.2971: T.ok(false, "too high")
	T.ok(far < 0.002, "after ten minutes it begins again, and nobody can see where (%.4f m)" % far)
func t_sea_shore() -> void:
	await start(); T.ok(sea.ready_ok and sea.O == M, "the shore has been measured"); T.ok(absf(Sea.depth(M + Vector3(0, 0, -10)) - 3.6) < 0.05 and Sea.depth(M + Vector3(0, 0, 5)) < -1.1, "it is %.1f m deep in front of the quay" % Sea.depth(M + Vector3(0, 0, -10)))
	T.ok(absf(Sea.land_at(M + Vector3(0, 0, -5)) - 3.0) < 0.06 and absf(Sea.land_at(M + Vector3(0, 0, -2.3)) - 0.3) < 0.06, "three metres from the wall, and thirty centimetres (%.2f, %.2f)" % [Sea.land_at(M + Vector3(0, 0, -5)), Sea.land_at(M + Vector3(0, 0, -2.3))])
	var calm := 0.0; var wild := 0.0; for i in 300: calm = maxf(calm, absf(Sea.level(0, -10, i * 0.7))); wild = maxf(wild, absf(Sea.level(0, -70, i * 0.7)))
	T.ok(calm < 0.08 and wild > 0.2, "a hand's breadth in the harbour, and knee-high outside (%.2f and %.2f m)" % [calm, wild]); var k := sea._w * int((-10.0 - sea.rect.position.y) / sea.cell) + int((-45.0 - sea.rect.position.x) / sea.cell); T.ok(sea._beach[k] > 0.6 and sea._beach[sea._w * int((-3.0 - sea.rect.position.y) / sea.cell) + int((0.0 - sea.rect.position.x) / sea.cell)] < 0.1, "a beach is flat and a quay is not (%.2f)" % sea._beach[k])
	var t0 := Time.get_ticks_msec(); Sea._survey(Cove.ground, Rect2(-80, -80, 160, 160), 0.5, 320, 320, []); T.ok(true, "measuring 160 x 160 m takes %d ms of a spare core" % (Time.get_ticks_msec() - t0)); T.ok(sea.sheet.visible and sea.sheet.mesh.surface_get_array_len(0) < 20000, "one sheet of %d corners and %d triangles" % [sea.sheet.mesh.surface_get_array_len(0), sea.sheet.mesh.surface_get_array_index_len(0) / 3])
	Sea.ring(M, 1.0); for i in 14: Sea.ring(M + Vector3(i, 0, -9), 1.0)
	T.ok(sea.rings.size() == Sea.RINGS, "ten rings at once, no more"); await T.sim(3.5); T.ok(sea.rings.is_empty(), "and then it is smooth again"); var lie := Sea.lie(M + Vector3(0, 0, -50), 0.3, 6.0, 2.0); T.ok(absf(lie.x) < 0.2 and absf(lie.z) < 0.2, "a boat leans a little (%.3f, %.3f)" % [lie.x, lie.z]); await end(); T.ok(Sea.me == null and SeaLife.me == null, "and it is gone with its place")

# ---------------------------------------------------------------- pictures
func scene(light: float, px := 0.0, pz := 5.0) -> void: await start(); G.main.photo = true; G.world.set_time(light); G.world.set_process(false); put(G.player, px, pz); await T.sim(0.3)
func look(from: Vector3, to: Vector3, fov := 58.0) -> void: G.main.state = "x"; G.cam.fov = fov; G.cam.global_transform = Transform3D(Basis(), M + from).looking_at(M + to); G.ui.hud.visible = false; await T.frames(2)
## Close to one of them: `off` in its own directions, and it goes on living for a moment.
func near(a: Animal, off: Vector3, up: float, secs := 0.5, fov := 40.0) -> void:
	G.main.state = "x"; G.ui.hud.visible = false; await T.sim(secs); var q := a.position + Basis(Vector3.UP, a.yaw) * off; G.cam.fov = fov; G.cam.global_transform = Transform3D(Basis(), q).looking_at(a.position + Vector3.UP * up); await T.frames(2)
func s_seaday() -> void: await scene(0.10); await look(Vector3(-4, 3.4, 4.0), Vector3(3, 0.0, -20))
func s_seadusk() -> void: await scene(0.385); await look(Vector3(2, 3.2, 1.0), Vector3(-10, 0.6, -30))
func s_seanight() -> void: await scene(0.64); await look(Vector3(-30, 2.8, -13), Vector3(4, 0.8, -2))
func s_seaquay() -> void: await scene(0.12); await look(Vector3(1.0, 1.9, -7.5), Vector3(-7, 0.0, -1.5), 50.0)
func s_seabeach() -> void: await scene(0.12, -34.0, 2.0); await look(Vector3(-30, 2.2, 1.0), Vector3(-38, -0.2, -12))
func s_seafar() -> void: await scene(0.20, 36.0, -26.0); await look(Vector3(36, 9.0, -28), Vector3(-10, 4.0, -120))
func s_seals() -> void: await scene(0.12, 11.0, 6.0); await look(Vector3(7.0, 2.4, -5.0), Vector3(11.0, 0.4, 1.0), 48.0)
