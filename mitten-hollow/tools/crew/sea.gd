extends RefCounted
## The sea and who lives in it: sea.gd, sea_life.gd, animal.gd and the kinds. They have a place of their own to be tried out in: a quay, a slip, rocks, a beach.
## groups: sea_level,sea_shore sea_rest sea_seals sea_birds,sea_otters sea_deep,sea_crabs sea_answer,sea_far sea_hands,sea_cost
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
		var s := Sea.make(p.O, ground, {"rect": Rect2(-80, -90, 160, 130), "calm": [[Rect2(-22, -30, 60, 40), 0.22, 14.0]], "lamps": lamps(), "now": true}); p.add_child(s); p.things.sea = s; var l := SeaLife.make(p.O, spots(), p.dyn); p.add_child(l); p.things.life = l
	static func offer(_pl: Place, p: Player) -> Array: return SeaLife.me.offer(p, true) if SeaLife.me else []
	static func bye(p: Place) -> void: p.things.sea.queue_free(); p.things.life.queue_free()

const M := Vector3(0, 0, 2048)
var life: SeaLife; var sea: Sea
func start(n := 1) -> void:
	T.fresh(); T._hands(); G.places._put_away(); G.places.maps.cove = Cove; if n > 1: await T.crew(n)
	T.play(); G.main.using_pad = false; G.places.call_for("cove"); var t0 := Time.get_ticks_msec()
	while not G.places.ready_("cove") and Time.get_ticks_msec() - t0 < 60000: await T.frames(1)
	life = SeaLife.me; sea = Sea.me
	while not life.ready_ok and Time.get_ticks_msec() - t0 < 90000: await T.frames(1)
	for p in G.players: put(p, 0.0, 4.0)
	await T.sim(0.2)
func end() -> void:
	for a: Animal in (SeaLife.me.all if SeaLife.me else []): if not a.position.is_finite() or Array(a.Q).any(func(q: float) -> bool: return not is_finite(q)): T.ok(false, "%s is nowhere" % a.kind)
	G.places.home(); G.places._put_away(); G.places.maps.erase("cove"); G.places.been = {}; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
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
	T.ok(sea.rings.size() == Sea.RINGS, "ten rings at once, no more"); await T.sim(3.5); T.ok(sea.rings.is_empty(), "and then it is smooth again"); var lie := Sea.lie(M + Vector3(0, 0, -50), 0.3, 6.0, 2.0); T.ok(absf(lie.x) < 0.2 and absf(lie.z) < 0.2, "a boat leans a little (%.3f, %.3f)" % [lie.x, lie.z]); var other := Sea.make(M, Cove.ground, {"rect": Rect2(-20, -20, 40, 40)}); G.main.add_child(other); t0 = Time.get_ticks_msec(); while not other.ready_ok and Time.get_ticks_msec() - t0 < 20000: await T.frames(1)
	T.ok(other.ready_ok and absf(other._pick(other._land, 0.0, -10.0) + 3.6) < 0.05, "measured on a spare core, the same"); other.free(); Sea.me = sea; await end(); T.ok(Sea.me == null and SeaLife.me == null, "and it is gone with its place")

# ---------------------------------------------------------------- who lives there
## Lets time go by and looks at everybody four times a second: nobody sinks, and nobody stands in anybody.
func watch_all(secs: float, each := Callable()) -> Dictionary:
	var o := {"sunk": [], "in": [], "least": 9.0, "acts": {}}
	for i in int(secs * 4.0):
		await T.sim(0.25); if each.is_valid(): each.call()
		for a: Animal in life.all:
			if not a.visible: continue
			var y := G.world.ground(a.position.x, a.position.z); if not a.position.is_finite() or not a.body.transform.is_finite() or Array(a.Q).any(func(q: float) -> bool: return not is_finite(q) or absf(q) > 12.0): o.sunk.append("%s %s is nowhere" % [a.kind, a.act])
			var k := "%s %s" % [a.kind, a.act]; o.acts[k] = int(o.acts.get(k, 0)) + 1
			if a is Seal and a.act in ["rest", "go", "climb"] and a.position.y < y - 0.05 or a is Shorebird and a.position.y < maxf(y, minf(Sea.at(a.position), 0.0)) - 0.08 or a is Crab and absf(a.position.y - y) > 0.10 or a is Otter and absf(a.body.global_position.y - Sea.at(a.position)) > 0.12 or a is Seal and a.act == "peek" and a.Q[Seal.PITCH] > 1.0 and a.Q[Seal.Y] > -0.5 and a.head.global_position.y < Sea.at(a.position) - 0.02: o.sunk.append("%s %s at %.2f, ground %.2f" % [a.kind, a.act, a.position.y, y])
			for b: Animal in life.all:
				if b == a: break
				if not b.visible or a.act == "fly" or b.act == "fly" or a == life.whale or b == life.whale or a is Dolphin and not (a as Dolphin).here() or b is Dolphin and not (b as Dolphin).here(): continue
				var l := a.position.distance_to(b.position); if l < (0.22 if a is Shorebird else 0.30) and a.kind == b.kind or l < 0.2: o.in.append("%s %s and %s %s, %.2f" % [a.kind, a.act, b.kind, b.act, l])
				if a.kind == b.kind: o.least = minf(o.least, l)
	return o
func t_sea_rest() -> void:
	await start(); put(G.player, 2.0, 3.0); await T.sim(0.5); T.ok(life.all.size() == 4 + 4 + 4 + 3 + 4 + 3 + 1, "%d animals" % life.all.size()); var o := await watch_all(150.0)
	T.ok(o.sunk.is_empty(), "nobody sinks (%s)" % [o.sunk.slice(0, 3)]); T.ok(o.in.is_empty(), "nobody stands in anybody, in two and a half minutes (%s; nearest %.2f m)" % [o.in.slice(0, 3), o.least]); T.ok(o.acts.size() > 9, "they have things to do: %s" % [o.acts])
	# somebody goes away for a while, and everybody is where they belong
	put(G.player, -60.0, 2.0); await T.sim(1.0); T.ok(not of("seal").any(func(a: Animal) -> bool: return a.visible), "from the far end of the beach nobody can see the seals"); for a: Animal in life.all: if not a.visible: a.set_meta("here", -999999)
	put(G.player, 2.0, 3.0); await T.sim(0.3); var far := 0.0; for s: Seal in of("seal"): far = maxf(far, flat(s.position, s.bed))
	T.ok(far < 0.4, "and when you come back, everybody is at home (%.2f m)" % far); await end()
func t_sea_seals() -> void: # down the slip, a swim, and up again
	await start(); put(G.player, 11.0, 7.0); await T.sim(0.5); var s: Seal = of("seal")[0]; for q: Seal in of("seal"): q.t = 999.0
	s._leave(); var seen := {}; var wet := false; var deep := 0.0; var up := 0.0; var t := 0.0; var peeked := false; var fast := 0.0
	while t < 280.0: # up to a minute of swimming, and as many looks out of the water as it likes
		await T.sim(0.1); t += 0.1; seen[s.act] = seen.get(s.act, 0.0) + 0.1; deep = minf(deep, s.position.y); fast = maxf(fast, s.vel.length() if s.act == "slide" else 0.0); wet = wet or s.wet > 0.9; if s.act == "peek": peeked = true; up = maxf(up, s.head.global_position.y - Sea.at(s.position))
		for q: Seal in of("seal"): if q != s: q.t = 999.0; q.turn = ""
		if s.act == "rest" and seen.has("climb"): break
	T.ok(["go", "slide", "swim", "climb", "rest"].all(func(k: String) -> bool: return seen.has(k)), "it wriggles, slides, swims, climbs out (%s)" % [seen]); T.ok(flat(s.position, s.bed) < 0.25, "and lies where it lay (%.2f m, after %.0f s)" % [flat(s.position, s.bed), t]); T.ok(wet and fast > 2.0, "wet, and %.1f m/s on its belly" % fast)
	s.act = "peek"; s.t = 9.0; s.position = s.way; await T.sim(2.0); T.ok(s.head.global_position.y > Sea.at(s.position) + 0.05 and s.body.global_position.y < Sea.at(s.position), "the head looks out of the water, the rest hangs below (%.2f, %.2f)" % [s.head.global_position.y, s.body.global_position.y])
	var o: Seal = of("seal")[1]; s.act = "go"; T.ok(not life.slip_free(o), "one at a time on the slip"); s.wake(); G.player.position = s.position + Vector3(0, 0, 2.2); G.player.vel = Vector3(0, 0, -5.0); var was := s.act; for i in 30: G.player.vel = Vector3(0, 0, -5.0); G.player.mode = "free"; await T.sim(0.02)
	G.player.vel = Vector3.ZERO; put(G.player, 11.0, 9.0); await T.sim(6.0); T.ok(was == "rest" and s.act != "rest", "run at it, and it goes for a swim (%s)" % s.act); await end()
func t_sea_birds() -> void:
	await start(); put(G.player, -11.0, 5.0); await T.sim(0.5); var b: Shorebird = of("puffin")[0]; b._fly(5); var top := 0.0; var t := 0.0; while not b.air.is_empty() and t < 9.0: await T.sim(0.05); t += 0.05; top = maxf(top, b.position.y)
	await T.sim(0.4); T.ok(top > 1.8 and b.position.distance_to(b._top(5)) < 0.06 and b.act == "stand", "up, across, and down on its feet (%.1f m high, %.1f s, %.2f m off)" % [top, t, b.position.distance_to(b._top(5))]); var same := 0
	for i in 60:
		await T.sim(0.5)
		for q: Array in [of("puffin"), of("gull")]: var on := q.map(func(x: Shorebird) -> int: return x.at); on.sort(); for k in on.size() - 1: same += 1 if on[k] == on[k + 1] else 0
	T.ok(same == 0, "never two birds on one perch"); var g: Shorebird = of("gull")[0]; put(G.player, g.position.x + 1.0, 1.5); g.air = {}; g.t = 9.0; g.pose = "stand"; G.cam.global_position = g.position + Vector3(1.5, 0.3, 3.0); G.main.state = "x"; G.cam.look_at(g.position + Vector3(0, 0, 9.0)); g.t = 9.0; await T.sim(2.0); var stare := absf(wrapf(G.yaw_of(G.player.position - g.position) - g.yaw - g.Q[Shorebird.TURN], -PI, PI)); var c0 := g._caught
	G.cam.look_at(g.position + Vector3.UP * 0.3); g.t = 9.0; await T.sim(1.5); T.ok(c0 < 0.1 and g._caught > 0.9 and stare < 0.5, "a gull looks at you (%.2f) until you look at it" % stare); G.main.state = "play"; await end()
func t_sea_otters() -> void:
	await start(); put(G.player, -6.0, 5.0); var o := of("otter"); var a: Otter = o[0]; var b: Otter = o[1]; var most := 0.0; var least := 9.0; var far := 0.0; var poses := {}; for i in 240: await T.sim(0.25); most = maxf(most, flat(a.position, b.position)); least = minf(least, flat(a.position, b.position)); far = maxf(far, flat(a.position, a.home)); poses[a.pose] = true; poses[b.pose] = true
	T.ok(most < 0.62 and least > 0.25, "always two, side by side (%.2f to %.2f m)" % [least, most]); T.ok(far < 3.2, "and they stay in their corner (%.1f m)" % far); T.ok(poses.size() >= 3, "%s" % [poses.keys()]); b.t = 99.0; a.pose = "crack"; a._taps = 3; a._tap = 1.0; a.t = 20.0; await T.sim(2.5); T.ok(a.pose in ["eat", "rest"], "tock, tock, tock, and dinner (%s)" % a.pose)
	put(G.player, 9.0, -5.6); a.home = M + Vector3(11.0, 0, -12.0); a.position = a.home; await T.sim(40.0, func() -> void: G.player.vel = Vector3.ZERO); T.ok(flat(a.position, G.player.position) < 3.4, "sit still at the water's edge, and they come and look (%.1f m)" % flat(a.position, G.player.position)); await end()
func t_sea_deep() -> void:
	await start(); put(G.player, 0.0, 1.0); await T.sim(0.3); T.ok(life.pod.size() == 3 and not life.pod.any(func(d: Dolphin) -> bool: return d.here()), "no dolphins without a boat"); var boat := Node3D.new(); G.main.add_child(boat); boat.position = M + Vector3(-30, 0, -24); life.follow_node(boat); var leaps := 0; var was := {}; var off := 0.0; var high := 0.0; var n := 0; var near_ := 9.0
	for i in 1500:
		boat.position.x += 3.4 / 60.0; await T.sim(0.0167); if i < 360: continue
		for d in life.pod:
			n += 1 if d.here() else 0; off = maxf(off, flat(d.position, boat.position)); high = maxf(high, d.deep); leaps += 1 if d._out and not was.get(d, false) else 0; was[d] = d._out
			for e in life.pod: if e != d: near_ = minf(near_, d.position.distance_to(e.position))
	T.ok(n == 3420 and off < 9.0, "three of them keep it company (never farther than %.1f m)" % off); T.ok(leaps >= 3 and high > 0.7, "%d leaps in 19 s, the highest %.1f m" % [leaps, high]); T.ok(near_ > 0.45, "and nobody swims through anybody (%.2f m)" % near_)
	var d := life.pod[0]; d.vy = 4.8; await T.sim(0.5); var back := d.parts[2][0] as Node3D; T.ok((d.parts[0][0] as Node3D).global_basis.y.y > 0.3 and back.global_basis.y.y > 0.3, "right side up"); boat.free(); await T.sim(4.5); T.ok(not life.pod.any(func(q: Dolphin) -> bool: return q.here()), "no boat, no dolphins"); life.unfollow(); life.come_by(); await T.sim(2.0); T.ok(life.pod.any(func(q: Dolphin) -> bool: return q.here()), "now and then they come by all the same")
	var w := life.whale; life._next_whale = 0.01; await T.sim(0.2); T.ok(w.show, "and far out somebody breathes"); var top := 0.0; var tail := 0.0; var t := 0.0; var blows := 0; while w.show and t < 120.0: await T.sim(0.25); t += 0.25; blows = w._blown; top = maxf(top, (w.parts[2][0] as Node3D).global_position.y); tail = maxf(tail, w.fluke.global_position.y)
	T.ok(blows == 3 and top > -0.6 and top < 1.2 and tail > 1.6, "three breaths, a long back, and the tail %.1f m up (%.0f s)" % [tail, t]); T.ok(life._next_whale < 271.0 and life._next_whale > 100.0, "it will be back in %.0f s" % life._next_whale); await end()
func t_sea_crabs() -> void:
	await start(); put(G.player, -31.0, -1.0); var c: Crab = of("crab")[0]; c.t = 0.0; var side := 0.0; var n := 0; var close := 9.0
	for i in 440:
		await T.sim(0.05)
		for q: Crab in of("crab"): close = minf(close, flat(q.position, G.player.position))
		if c.vel.length() > 0.3: n += 1; side += absf(G.fwd(c.yaw).dot(c.vel.normalized()))
	T.ok(n > 5 and side / maxf(n, 1) < 0.35, "sideways (%.2f of the way straight ahead, in %d looks)" % [side / maxf(n, 1), n]); T.ok(close < 1.1, "sit still, and somebody comes to look at you (%.2f m)" % close); for i in 20: G.player.vel = Vector3(4.9, 0, 0); await T.sim(0.02)
	G.player.vel = Vector3.ZERO; put(G.player, -31.0, 1.5); await T.sim(1.6); var hid := of("crab").filter(func(q: Crab) -> bool: return q.act in ["hide", "flee"]).size(); T.ok(hid >= 2, "run, and they are gone (%d of 4)" % hid); c = of("crab").filter(func(q: Crab) -> bool: return q.act == "hide")[0]; T.ok(c.body.global_position.y < c.position.y + 0.03, "under the sand up to the eyes"); await T.sim(16.0); T.ok(c.act != "hide", "and out again"); await end()
func t_sea_answer() -> void: # wave, hop, lie down: they think about it, and do the same
	await start(); var p := G.player; var got := {}
	for what: String in ["wave", "hop", "lie"]:
		put(p, 10.5, 5.0); for s: Seal in of("seal"): s.wake(); s.t = 99.0
		await T.sim(1.5)
		match what:
			"wave": p.wave = 2.0
			"hop": p.hop()
			"lie": p.lie_down()
		var hops := 0; var flipper := 0.0; var over := 0.0
		for i in 50:
			await T.sim(0.1)
			for s: Seal in of("seal"): if s.turn == what: got[what] = int(got.get(what, 0)) + 1; flipper = maxf(flipper, s.Q[Seal.FR]); over = maxf(over, s.Q[Seal.ROLL]); hops = maxi(hops, s._hops)
		match what:
			"wave": T.ok(got.get("wave", 0) > 0 and flipper > 1.2, "you wave, and a flipper waves back (%.2f)" % flipper)
			"hop": T.ok(got.get("hop", 0) > 0 and hops == 3, "you hop, and it hops. Three times (%d)" % hops)
			"lie": T.ok(got.get("lie", 0) > 0 and over > 2.5, "you lie down, and it rolls on its back (%.2f)" % over)
		if p.mode == "angel": p.get_up()
	put(p, -6.0, 1.0); for a: Otter in of("otter"): a.wake()
	await T.sim(1.5); p.wave = 2.0; await T.sim(1.6); var o: Otter = of("otter")[0]; T.ok(o.turn == "wave" and o.Q[Otter.AR] > 1.0, "the otters wave"); await T.sim(4.0); p.hop(); await T.sim(1.5); T.ok(o.spin > 0.0 or of("otter")[1].spin > 0.0, "and roll over"); put(p, -13.0, 2.5); for b: Shorebird in of("puffin"): b.air = {}; b.turn = ""
	await T.sim(1.0); var b: Shorebird = of("puffin")[0]; b.position = M + Vector3(-13.0, 1.2, 0.5); b.act = "stand"; p.wave = 0.0; await T.sim(0.1); p.wave = 2.0; await T.sim(1.3); T.ok(b.turn == "wave" and b.Q[Shorebird.OPEN] > 0.5, "a puffin has wings for that (%.2f)" % b.Q[Shorebird.OPEN]); await end()
func t_sea_far() -> void: # nobody is there: nobody does anything
	await start(2); var P := G.players; await T.sim(0.5); T.ok(life.busy > 10, "%d of them are awake" % life.busy); G.places.home(); await T.sim(0.5); T.ok(life.busy == 0 and not sea.sheet.visible, "everybody at home: nobody moves, and no water is drawn"); var at := life.all.map(func(a: Animal) -> Vector3: return a.position); var c := Sea.clock; await T.sim(1.0); T.ok(at == life.all.map(func(a: Animal) -> Vector3: return a.position) and Sea.clock == c, "not at all")
	G.places.arrive(P[1], [Vector3(2, 0, 3), 0.0]); await T.sim(0.5); T.ok(life.busy > 10 and sea.sheet.visible, "one of you comes back, and so do they"); T.ok(life.busy < life.all.size(), "but only those somebody can see (%d of %d)" % [life.busy, life.all.size()])
	G.places.home(); for i in 5: G.places._put_away(); await T.frames(1 + i * 7); G.places.call_for("cove"); await T.frames(4 + i * 9)
	G.places._put_away(); await T.sim(1.0); T.ok(SeaLife.me == null and Sea.me == null and Animal.asked.size() >= 0, "five times there and gone before anybody had settled in"); await end()
func t_sea_hands() -> void: # stroke them, photograph them, hear something true
	await start(); var p := G.player; var s: Seal = of("seal")[0]; SeaLife.restore({}); s.t = 99.0; var q := s.position + Vector3(-0.2, 0, 1.15); put(p, q.x, q.z - 2048.0); await T.sim(0.5); var o: Array = G.main.options(); T.ok(o.size() > 2 and o[1] == "Pet the seal", "%s" % [o.slice(0, 2)]); (o[2] as Callable).call(); await T.sim(0.6); T.ok(s.pet > 0.0 and s.Q[Seal.SHUT] > 0.5, "it shuts its eyes"); T.ok(SeaLife.known == {"seal": 1} and G.ui.toast_l.text != "", "and there is something true about it: %s" % SeaLife.FACTS.seal[0])
	SeaLife.restore({"seal": 2, "dragon": 4}); T.ok(SeaLife.dump() == {"seal": 2}, "what has been told is remembered"); SeaLife.restore({}); var f := life.faces(p); var names := {}; for r: Array in f: names[r[1]] = r[3]; if (r[2] as Vector3).distance_to((r[4] as Node3D).position) > 1.5 or r[0] != "animal" or float(r[3]) <= 0.0: T.ok(false, "%s is not where it is" % r[1])
	T.ok(names.has("the seal") and names.has("the seal pup") and names.has("the otter") and names.has("the gull"), "for the camera: %s" % [names]); var all := G.snap.everybody(p); T.ok(all.any(func(r: Array) -> bool: return r[4] == s), "and the camera knows them"); var e := G.world.push_out(s.position + Vector3(0.1, 0, 0), 0.27); T.ok(flat(e, s.position) > 0.6, "nobody walks through a seal (%.2f m)" % flat(e, s.position)); T.ok("nap" in s.doing() or s.pose != "banana", "and what they are doing: %s" % [Errands.doing(s)])
	put(p, -6.0, 1.5); p.cam_pitch = -0.3; await T.sim(1.5); p.cam.look_at(of("otter")[0].position); o = life.offer(p, true); T.ok(o.size() > 2 and "Wave to" in o[1], "too far away to touch: %s" % [o.slice(1, 2)]); if o.size() > 2: o[2].call(); T.ok(p.wave > 0.0, "and up goes your arm")
	await end()
func t_sea_cost() -> void:
	await start(); put(G.player, 2.0, 3.0); await T.sim(1.0); life.follow(func() -> Array: return [M + Vector3(0, 0, -14), Vector3(0.6, 0, 0)]); await T.sim(6.0); life.set_physics_process(false); var t0 := Time.get_ticks_usec(); for i in 300: life._physics_process(1.0 / 60.0)
	var near_ := (Time.get_ticks_usec() - t0) / 300.0; T.ok(near_ < 3000.0, "%d animals at once: %.0f us a step here" % [life.busy, near_]); t0 = Time.get_ticks_usec(); for i in 300: sea._process(0.0)
	T.ok(true, "the water: %.0f us a picture" % ((Time.get_ticks_usec() - t0) / 300.0)); var v := PackedVector3Array(); t0 = Time.get_ticks_usec(); for i in 2000: Sea.at(M + Vector3(i * 0.01, 0, -20))
	T.ok(true, "how high does it stand here? %.1f us" % ((Time.get_ticks_usec() - t0) / 2000.0)); G.places.home(); await T.sim(0.5); t0 = Time.get_ticks_usec(); for i in 300: life._physics_process(1.0 / 60.0)
	var far := (Time.get_ticks_usec() - t0) / 300.0; T.ok(far < 40.0, "nobody there: %.1f us" % far); life.set_physics_process(true); var tris := 0; for a in life.all: for m: MeshInstance3D in a.find_children("*", "MeshInstance3D", true, false): if m.mesh: tris += m.mesh.surface_get_array_index_len(0) / 3
	T.ok(tris > 1000, "%d triangles for all of them, %d different shapes" % [tris, Animal.shapes.size()]); await end()

# ---------------------------------------------------------------- pictures
func scene(light: float, px := 0.0, pz := 5.0) -> void: await start(); G.main.photo = true; G.world.set_time(light); G.world.set_process(false); put(G.player, px, pz); await T.sim(0.3)
func look(from: Vector3, to: Vector3, fov := 58.0) -> void: G.main.state = "x"; G.cam.fov = fov; G.cam.global_transform = Transform3D(Basis(), M + from).looking_at(M + to); G.ui.hud.visible = false; await T.frames(2)
## Close to one of them: `off` in its own directions. It goes on living for a moment, and then holds still: a picture takes half a second here.
func near(a: Animal, off: Vector3, up: float, secs := 0.5, fov := 40.0) -> void:
	G.main.state = "x"; G.ui.hud.visible = false; await T.sim(secs); life.set_physics_process(false); var q := a.position + Basis(Vector3.UP, a.yaw) * off; G.cam.fov = fov; G.cam.global_transform = Transform3D(Basis(), q).looking_at(a.position + Vector3.UP * up); await T.frames(2)
func s_seaday() -> void: await scene(0.10); await look(Vector3(-4, 3.4, 4.0), Vector3(3, 0.0, -20))
func s_seadusk() -> void: await scene(0.385); await look(Vector3(2, 3.2, 1.0), Vector3(-10, 0.6, -30))
func s_seanight() -> void: await scene(0.64); await look(Vector3(-30, 2.8, -13), Vector3(4, 0.8, -2))
func s_seaquay() -> void: await scene(0.12); await look(Vector3(1.0, 1.9, -7.5), Vector3(-7, 0.0, -1.5), 50.0)
func s_seabeach() -> void: await scene(0.12, -34.0, 2.0); await look(Vector3(-30, 2.2, 1.0), Vector3(-38, -0.2, -12))
func s_seafar() -> void: await scene(0.20, 36.0, -26.0); await look(Vector3(36, 9.0, -28), Vector3(-10, 4.0, -120))
func s_seals() -> void: await scene(0.12, 11.0, 6.0); await look(Vector3(7.0, 2.4, -5.0), Vector3(11.0, 0.4, 1.0), 48.0)
## It stays in this pose until the picture is taken.
func hold(a: Animal, pose: String, yaw: float) -> void: a.act = "rest" if a is Seal else "stand" if not a is Otter else "rest"; a.set("pose", pose); a.t = 99.0; a.yaw = yaw; a.set("bed_yaw", yaw); a.vel = Vector3.ZERO
func s_seal1() -> void: await scene(0.10, 11.0, 7.5); var s := of("seal"); hold(s[0], "banana", 0.5); hold(s[3], "up", 0.2); await near(s[0], Vector3(-0.55, 0.62, -1.9), 0.26, 1.2, 40.0)
func s_sealface() -> void: await scene(0.16, 9.3, -2.2); var s := of("seal"); s[1].position.x = 12.6; hold(s[0], "up", 0.0); await near(s[0], Vector3(0.10, 0.62, -1.75), 0.42, 1.6, 30.0)
func s_seal2() -> void: await scene(0.12, 9.3, -2.4); var s := of("seal"); s[1].position.x = 12.4; hold(s[0], "up", 0.2); await T.sim(0.6); G.player.wave = 3.0; await near(s[0], Vector3(0.35, 0.80, -2.0), 0.28, 2.35, 44.0)
func s_seal3() -> void: # one in the water, looking out
	await scene(0.13, 11.0, 1.0); var s: Seal = of("seal")[0]; s.act = "peek"; s.t = 99.0; s.position = M + Vector3(11.0, 0, -10.5); s.yaw = PI; G.player.position = M + Vector3(11.0, -0.1, -7.0); s.wet = 1.0; await T.sim(1.6); Sea.ring(s.position, 0.8); await near(s, Vector3(0.5, 0.65, -2.1), 0.10, 0.7, 42.0)
func s_otter1() -> void: await scene(0.10, -6.0, 0.0); var o := of("otter"); hold(o[0], "crack", 0.3); hold(o[1], "rest", 0.3); o[0].shell.visible = true; o[0].stone.visible = true; o[0]._taps = 99; o[0].home = o[0].position; await near(o[0], Vector3(0.75, 0.95, 1.55), 0.05, 1.4, 48.0)
func s_otter3() -> void: await scene(0.10, -6.0, 5.0); var o := of("otter"); hold(o[0], "rest", 0.3); hold(o[1], "wave", 0.3); o[1].turn = "wave"; o[1].turn_t = 0.2; await near(o[0], Vector3(0.35, 0.42, 1.30), 0.06, 1.2, 38.0)
func s_otter2() -> void: await scene(0.10, -6.0, 5.0); var o := of("otter"); hold(o[0], "hold", 0.3); hold(o[1], "hold", 0.3); await near(o[0], Vector3(0.20, 1.35, 1.25), 0.0, 2.2, 50.0)
func s_puffin1() -> void:
	await scene(0.10, -12.5, 3.0); var b := of("puffin"); for i in 2: b[i].position = M + Vector3(-13.0 + i * 0.5, 1.2, 0.4 + 0.1 * i); b[i].perches[i][0] = b[i].position; hold(b[i], ["stand", "flap"][i], PI + 0.3 * i)
	await near(b[0], Vector3(0.0, 0.42, -1.05), 0.24, 0.9, 50.0)
func s_puffin2() -> void: await scene(0.10, -12.5, 3.0); var b: Shorebird = of("puffin")[0]; b._fly(4); await T.sim(1.25); await near(b, Vector3(-1.1, 0.25, -0.8), 0.20, 0.02, 44.0)
func s_gull1() -> void: await scene(0.12, -18.0, 1.0); var b: Shorebird = of("gull")[0]; hold(b, "lean", PI + 0.6); await near(b, Vector3(0.45, 0.55, -1.05), 0.28, 0.9, 46.0)
func s_gull2() -> void: await scene(0.12, -18.0, 6.5); var b: Shorebird = of("gull")[0]; hold(b, "call1", PI + 1.1); b.t = 1.0; await near(b, Vector3(-1.15, 0.35, -0.45), 0.32, 0.9, 46.0)
func s_crab1() -> void: await scene(0.12, -31.0, -2.0); var b: Crab = of("crab")[0]; hold(b, "up", PI + 0.3); await near(b, Vector3(0.12, 0.28, -0.62), 0.08, 0.6, 42.0)
func s_crab2() -> void: await scene(0.12, -31.0, 1.0); var b: Crab = of("crab")[1]; b.act = "walk"; b.goal = b.position + Vector3(1.5, 0, 0.3); b.t = 9.0; await near(b, Vector3(0.25, 0.30, -0.70), 0.05, 0.9, 42.0)
func s_dolphin1() -> void: await scene(0.12, 0.0, 0.0); var at := [M + Vector3(-12, 0, -20)]; life.follow(func() -> Array: at[0] += Vector3(4.0, 0, 0) / 60.0; return [at[0], Vector3(4.0, 0, 0)]); await T.sim(3.2); var d := life.pod[0]; d.vy = 4.9; life.pod[1].vy = 0.0; await T.sim(0.14); life.pod[2].vy = 4.6; await T.sim(0.42); await near(d, Vector3(-3.4, 0.4, -1.3), 0.35, 0.02, 46.0)
func s_dolphin2() -> void:
	await scene(0.12, 0.0, 0.0); life.follow(func() -> Array: return [M + Vector3(0, 0, -14), Vector3.ZERO]); await T.sim(4.0); G.player.wave = 3.0; for d in life.pod: d.turn = "wave"; d.turn_t = 0.0; d.vy = 0.0
	await near(life.pod[0], Vector3(1.0, 0.9, -2.6), 0.30, 1.6, 46.0)
func s_whale1() -> void: await scene(0.16, 36.0, -26.0); life.whale.come(); life.whale.s = Whale.BREATHS[0] - 2.0; life.whale._blown = 0; await T.sim(2.2); life.set_physics_process(false); await look(Vector3(36, 3.2, -28), Vector3(-18, 2.0, -150), 15.0)
func s_whale2() -> void: await scene(0.30, 36.0, -26.0); life.whale.come(); life.whale.s = Whale.LAST + Whale.LENGTH - 0.5; life.whale._blown = 3; await T.sim(1.0); life.set_physics_process(false); await look(Vector3(36, 3.2, -28), Vector3(26, 2.0, -158), 12.0)
func s_seal4() -> void: # everybody on the slip, doing something else
	await scene(0.14, 9.5, -2.6); var s := of("seal"); hold(s[0], "side", 0.4); hold(s[1], "back", 0.2); hold(s[2], "banana", 0.5); hold(s[3], "up", 0.0); await T.sim(1.2); life.set_physics_process(false); await look(Vector3(10.6, 1.9, -3.2), Vector3(11.0, 0.7, 1.4), 52.0)
func s_sealswim() -> void: # one swims by just under the surface, one goes in
	await scene(0.14, 11.0, 2.0); var s: Seal = of("seal")[0]; s.act = "swim"; s.t = 50.0; s.position = M + Vector3(12.2, 0, -12.0); s.yaw = 1.3; s._t = 9.0; s.goal = M + Vector3(4, 0, -14); await T.sim(1.3); var o: Seal = of("seal")[1]; o.position = M + Vector3(11.0, 0.3, -2.5); o.yaw = 0.0; o.act = "slide"; o.vel = Vector3(0, 0, -3.0); await T.sim(0.95); life.set_physics_process(false); await look(Vector3(14.5, 2.2, -14.0), Vector3(10.2, -0.1, -9.0), 50.0)
func s_sealight() -> void: G.cfg.quality = 0; await s_seaday(); G.cfg.quality = 0; G.pace.apply(); await T.frames(3)
func s_seafour() -> void: # four of them by the water
	await start(4); G.world.set_time(0.14); G.world.set_process(false); var P := G.players; put(P[0], 1.0, 0.5, 0.3); put(P[1], 11.0, -2.0, 0.1); put(P[2], -33.0, -3.0, 0.4); put(P[3], 36.0, -26.0, 0.5); await T.sim(1.2)
## How long a picture takes here, without a graphics card: an empty picture, one full of water (the plain sort, the whole, with rays), and one full of sand.
func s_seacost() -> void:
	await scene(0.14, 0.0, 1.0); await look(Vector3(0, 2.6, -5.0), Vector3(0, -2.0, -11.0)); T.get_viewport().disable_3d = false; T.get_tree().paused = true; var o := {}; life.visible = false; var pl := G.places.away
	for m: Node in pl.get_children(): if m is MeshInstance3D: m.visible = false
	var ground: MeshInstance3D = pl.things.floor
	for r in 3: for k in 5:
		sea.sheet.visible = k in [1, 2, 3]; ground.visible = k == 4; sea.mat.shader = load("res://shaders/sea_light.gdshader" if k == 1 else "res://shaders/sea.gdshader"); sea.mat.set_shader_parameter("traced", k == 3); await T.frames(2); var n: String = ["nothing", "Light", "High", "High with rays", "the sea floor"][k]
		for i in 5: var t0 := Time.get_ticks_usec(); await T.frames(1); RenderingServer.force_sync(); o[n] = minf(o.get(n, 1e9), (Time.get_ticks_usec() - t0) / 1000.0)
	print("    shot seacost ms a picture: ", o, ", rays ", G.rays.tier); T.get_tree().paused = false
func t_sea_map() -> void: G.places.maps.cove = Cove; T.ok(true, "for the bake: PLACE=cove")
