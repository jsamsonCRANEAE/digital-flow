extends RefCounted
## The harbour town: harbour.gd (the map) and harbour_build.gd (the models), on a stage of their own.
## groups: town_map town_walk town_trap town_things town_play town_time
var T: Node

const COL := [Color("8f8c93"), Color("b3aeaa"), Color("e8cf98"), Color("7ea356"), Color("a87a4c"), Color("a87a4c"), Color("c9b48a"), Color("77706c"), Color("2f5f74"), Color("c8c2ba")]
func out(f: String) -> String: return OS.get_user_data_dir().path_join(f)

func t_town_map() -> void: # the ground from above, as a map: north is up
	var t0 := Time.get_ticks_msec(); WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(func(_i: int) -> void: Harbour.survey(), 3)); print("    surveyed in %d ms" % (Time.get_ticks_msec() - t0))
	var im := Image.create(1024, 1024, false, Image.FORMAT_RGB8); var n := Harbour.N
	for j in 1024: for i in 1024:
		var k := (j / 2) * n + i / 2; var x := -64.0 + (i + 0.5) / 8.0; var z := -64.0 + (j + 0.5) / 8.0; var h: float = Harbour._h[k]; var c: Color = COL[Harbour._m[k]]
		c = c.darkened(clampf((Harbour._gx[k] + Harbour._gz[k]) * 0.35, 0.0, 0.5)).lightened(clampf(h * 0.03, 0.0, 0.4)) if h > 0.0 else c.lerp(Color("2b6c8f"), 0.5)
		if (i / 2) > 0 and absf(h - Harbour._h[k - 1]) > 0.35 or k >= n and absf(h - Harbour._h[k - n]) > 0.35: c = c.darkened(0.6)
		if absf(Harbour.room(x, z)) < 0.12: c = Color.RED
		if i % 80 == 32 and j % 8 < 4 or j % 80 == 32 and i % 8 < 4: c = c.lerp(Color.BLACK, 0.3)
		im.set_pixel(i, j, c)
	for id: String in Harbour.HOUSES:
		var xf := Harbour.house(id); var w: float = Harbour.HOUSES[id][2]
		for a in 60: for q: Vector3 in [Vector3(lerpf(-w, w, a / 59.0), 0, 2.875), Vector3(lerpf(-w, w, a / 59.0), 0, -2.875), Vector3(w, 0, lerpf(-2.875, 2.875, a / 59.0)), Vector3(-w, 0, lerpf(-2.875, 2.875, a / 59.0))]: var p := xf * q; im.set_pixel(int((p.x + 64.0) * 8.0), int((p.z + 64.0) * 8.0), Color.BLUE)
	im.save_png(out("map.png")); T.ok(Harbour.known(), "the map is drawn")

# ---------------------------------------------------------------- walking it
func land() -> Place: # the town without anything to look at: ground and walls
	Harbour.survey(); var pl := Place.make("harbour", Harbour, Vector3.ZERO)
	for s: Array in Harbour.solids():
		if s[0] == "circle": pl.circle(s[1], s[2], s[3], s[4])
		else: pl.obox(s[1], s[2], s[3], s[4], s[5], s[6])
	return pl
func t_town_walk() -> void: # a child of 27 cm walks every way, from corner to corner
	var pl := land(); var R: Dictionary = Harbour.routes(); var sum := 0.0
	for n: String in R:
		var l: PackedVector3Array = R[n]; var p := pl.push_out(l[0], 0.27); var lost := ""; var high := 0.0; var wide := 0.0; if p.distance_to(l[0]) > 0.3: lost = "the beginning is inside something, %.2f m" % p.distance_to(l[0])
		for i in range(1, l.size()):
			var t := 0; var stuck := 0; while G.flat(p - l[i]).length() > 0.25 and t < 4000:
				t += 1; var d := G.flat(l[i] - p).normalized(); var side := d.cross(Vector3.UP) * (0.0 if stuck < 12 else (1.0 if stuck / 120 % 2 == 0 else -1.0)); var q := pl.push_out(p + (d + side).normalized() * 0.05, 0.27); q.y = pl.ground(q.x, q.z)
				high = maxf(high, q.y - p.y); stuck = stuck + 1 if (q - p).dot(d) < 0.01 else maxi(0, stuck - 2); sum += 0.05; p = q
			wide = maxf(wide, G.flat(p - l[i]).length()); if t >= 4000: lost = "stuck on the way to %s, at %s" % [l[i], p]; break
		T.ok(lost == "" and high < 0.3, "%s: %d corners, highest step %.2f m %s" % [n, l.size(), high, lost])
	print("    %.0f m walked" % sum); var bad := []; var S: Dictionary = Harbour.spots()
	for n: String in S:
		var at: Vector3 = S[n][0]; var sits := n.begins_with("bench") or n.begins_with("deckchair"); var q := pl.push_out(Vector3(at.x, pl.ground(at.x, at.z), at.z), 0.27); var far := G.flat(q - at).length()
		if not sits and far > 0.08: bad.append("%s %s is %.2f m inside something" % [n, at, far])
		elif sits and far > 1.1: bad.append("%s %s: no way to get up from it (%.2f)" % [n, at, far])
	for b: String in bad: print("    ", b)
	T.ok(bad.is_empty(), "%d places with a name, %d of them blocked" % [S.size(), bad.size()]); pl.free()
## Every square of 25 cm: can you get there, can you get back from there, and does a hop over a fence end somewhere bad?
func t_town_trap() -> void:
	Harbour.survey(); var n := Harbour.N; var g := Harbour._h; var B := PackedFloat32Array(); B.resize(n * n); B.fill(-99.0); var open := PackedByteArray(); open.resize(n * n)
	for k in n * n: open[k] = int(Harbour.walkable(-64.0 + (k % n + 0.5) * 0.25, -64.0 + (k / n + 0.5) * 0.25))
	for s: Array in Harbour.solids():
		var ball: bool = s[0] == "circle"; var r: float = s[3] + 0.27 if ball else s[3] + s[4] + 0.4; var b := {} if ball else {"x": s[1], "z": s[2], "c": cos(s[5]), "s": sin(s[5])}
		for j in range(maxi(0, int((s[2] - r + 64.0) * 4.0)), mini(n, int((s[2] + r + 64.0) * 4.0) + 1)): for i in range(maxi(0, int((s[1] - r + 64.0) * 4.0)), mini(n, int((s[1] + r + 64.0) * 4.0) + 1)):
			var x := -64.0 + (i + 0.5) * 0.25; var z := -64.0 + (j + 0.5) * 0.25; var hit := false
			if ball: hit = Vector2(x - s[1], z - s[2]).length() < r
			else: var l := World._box_local(b, x, z); hit = (l - Vector2(clampf(l.x, -s[3], s[3]), clampf(l.y, -s[4], s[4]))).length() < 0.27
			if hit: B[j * n + i] = maxf(B[j * n + i], s[4] if ball else s[6])
	var fine := func(k: int) -> bool: return open[k] and g[k] > B[k]
	var from := Vector2i(int((0.0 + 64.0) * 4.0), int((51.0 + 64.0) * 4.0)); var start := from.y * n + from.x; T.ok(fine.call(start), "the train stops somewhere sensible"); var step := [1, -1, n, -n, n + 1, n - 1, -n + 1, -n - 1]
	var go := func(a: int, hop: float) -> Array: # where can you be next: one square on, or over something low and down
		var o := []; var y := g[a] + hop
		for d: int in step:
			var k := a + d; if not open[k] or y <= B[k]: continue
			if g[k] > B[k]: if hop == 0.0 or g[k] <= y: o.append(k)
			if g[k] > B[k]: continue
			for i in range(2, 9): # in the air, over a wall
				k = a + d * i; if not open[k] or y <= B[k]: break
				if g[k] > B[k]: o.append(k); break
		return o
	var seen := func(hop: bool) -> Dictionary:
		var s := {start: true}; var q := [start]
		while not q.is_empty():
			var a: int = q.pop_back(); var l: Array = go.call(a, 0.0); if hop: l += go.call(a, 0.85); l += go.call(a, 1.55)
			for k: int in l: if not s.has(k): s[k] = true; q.append(k)
		return s
	var walk: Dictionary = seen.call(false); var all: Dictionary = seen.call(true); var back := {}
	for a: int in all: for k: int in go.call(a, 0.0): back.get_or_add(k, []).append(a)
	var home := {start: true}; var q := [start]
	while not q.is_empty():
		var a: int = q.pop_back(); for k: int in back.get(a, []): if not home.has(k): home[k] = true; q.append(k)
	var lost := []; for k: int in all: if not home.has(k): lost.append(k)
	var climb := []; for a: int in walk: for d: int in step: if fine.call(a + d) and g[a + d] - g[a] > 0.7 and g[a] > B[a + d]: climb.append(a)
	var im := Image.create(n, n, false, Image.FORMAT_RGB8); for k in n * n: im.set_pixel(k % n, k / n, Color(0.15, 0.3, 0.4) if not open[k] else (Color(0.25, 0.2, 0.2) if not fine.call(k) else (Color(0.5, 0.75, 0.5) if walk.has(k) else (Color.YELLOW if all.has(k) else Color.MAGENTA))))
	for k: int in lost: im.set_pixel(k % n, k / n, Color.RED)
	for k: int in climb: im.set_pixel(k % n, k / n, Color.BLUE)
	im.resize(1024, 1024, Image.INTERPOLATE_NEAREST); im.save_png(out("trap.png")); var at := func(l: Array) -> Array: return l.filter(func(k: int) -> bool: return l.size() < 30 or k % 7 == 0).slice(0, 12).map(func(k: int) -> Vector3: return Vector3(-64.0 + (k % n + 0.5) * 0.25, g[k], -64.0 + (k / n + 0.5) * 0.25))
	var room := 0; for k in n * n: room += int(fine.call(k))
	print("    %d of %d squares can be walked to (%.0f square metres), %d more with a hop" % [walk.size(), room, walk.size() / 16.0, all.size() - walk.size()]); T.ok(lost.is_empty(), "nowhere you cannot walk home from (%d squares %s)" % [lost.size(), at.call(lost)]); T.ok(climb.size() < 12, "nobody walks up a wall (%d squares %s)" % [climb.size(), at.call(climb)]); T.ok(walk.size() > room * 0.97, "and hardly a corner is closed")
func t_town_things() -> void: # the lists say what Place expects
	Harbour.survey(); var P: Array = Harbour.parts(); var L: Array = Harbour.lamps(); var S: Array = Harbour.solids(); T.ok(P.all(func(q: Array) -> bool: return q.size() == 5 and q[1] is Callable and q[2] is Transform3D and q[3] is float and q[4] is bool), "%d parts" % P.size()); var keys := {}; for q: Array in P: keys[q[0]] = true
	T.ok(L.size() <= 40, "%d lamps, %d walls and posts, %d models" % [L.size(), S.size(), keys.size()]); T.ok(S.all(func(s: Array) -> bool: return s.size() == (5 if s[0] == "circle" else 7)), "walls as agreed"); T.ok(Harbour.routes().size() >= 8 and Harbour.perches().size() >= 10 and Harbour.waters().size() == 4, "ways, perches, ponds")
	var t := 0.0; for i in 20000: t += Harbour.ground(-20.0 + i * 0.002, i * 0.002)
	var t0 := Time.get_ticks_usec(); for i in 20000: t += Harbour.ground(-20.0 + i * 0.002, i * 0.002)
	var a := Time.get_ticks_usec(); for i in 200: t += Harbour.lay(-20.0 + i * 0.2, i * 0.2).x
	print("    the ground answers in %.2f microseconds, %.0f while it is still thinking" % [(a - t0) / 20000.0, (Time.get_ticks_usec() - a) / 200.0])
func t_town_play() -> void: # a real child gets off the train, walks down to the water, and everything that moves by itself does
	T.fresh(); T._hands(); await T.crew(1); T.play(); G.main.using_pad = false; G.places.call_for("harbour"); var t0 := Time.get_ticks_msec(); while not G.places.ready_("harbour") and Time.get_ticks_msec() - t0 < 240000: await T.frames(1)
	T.ok(G.places.ready_("harbour"), "there it is (%.1f s)" % ((Time.get_ticks_msec() - t0) / 1000.0)); Harbour.survey(); var p := G.player; var S: Dictionary = Harbour.spots(); var O := G.places.away.O; G.places.arrive(p, S.arrival); await T.sim(0.2); T.ok(Places.there(p) and absf(p.position.y - Harbour.STATION) < 0.1, "on the platform (%s)" % (p.position - O))
	var l: PackedVector3Array = Harbour.routes().arrival; var secs := 0.0; var lift := 0.0; Input.action_press(p.act("up"), 1.0)
	for q in l: while G.flat(q + O - p.position).length() > 0.5 and secs < 60.0: p.cam_yaw = G.yaw_of(q + O - p.position); await T.sim(0.1); secs += 0.1; lift = maxf(lift, absf(p.lift))
	Input.action_release(p.act("up")); await T.sim(0.3); T.ok(p.position.z - O.z < 1.5 and absf(p.position.y - Harbour.QUAY) < 0.1, "down all the stairs to the water in %.0f seconds (%s)" % [secs, p.position - O])
	var live: HarbourLive = G.places.away.things.live; T.ok(live.of.size() > 50 and live.of.ferry.size() == 1 and live.of.hand_0.size() == 9, "%d kinds of things have a name" % live.of.size()); var boat: MeshInstance3D = live.of.trawler[0]; var a := boat.transform; var lens: MeshInstance3D = live.of.lens[0]; var r := lens.rotation.y; await T.sim(1.0); T.ok(boat.transform != a and absf(lens.rotation.y - r) > 0.1, "boats rock, the lamp turns")
	G.world.set_time(0.25); await T.sim(1.0); var h0: MeshInstance3D = live.of.hand_0[0]; var want := fposmod(0.25 * 24.0 + 9.0, 12.0) * TAU / 12.0; T.ok(absf(wrapf(-(live._rest[h0].basis.inverse() * h0.transform.basis).orthonormalized().get_euler().z - want, -PI, PI)) < 0.2, "the clocks show what the sky shows"); T.ok(not live.beams.visible, "no beam by day"); G.world.set_time(0.62); await T.sim(0.3); T.ok(live.beams.visible, "and one at night")
	var f := live.take("ferry"); var at := f.transform; await T.sim(0.5); T.ok(f.transform == at, "whoever takes the ferry has it to themselves"); live.give_back(f); G.places.home(); G.places._put_away(); T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
func t_town_time() -> void: # built from nothing, without the baked file, while the game goes on
	T.fresh(); T.play(); G.places.maps.harbour_raw = Harbour; var t0 := Time.get_ticks_msec(); var worst := 0; var last := Time.get_ticks_usec(); G.places.call_for("harbour_raw"); print("    the first frame took %d ms" % ((Time.get_ticks_usec() - last) / 1000)); last = Time.get_ticks_usec(); var slow := 0
	while not G.places.ready_("harbour_raw") and Time.get_ticks_msec() - t0 < 200000: await T.frames(1); var d := (Time.get_ticks_usec() - last) / 1000; worst = maxi(worst, d); slow += int(d > 50); last = Time.get_ticks_usec()
	T.ok(G.places.ready_("harbour_raw"), "built in %.1f s, the longest picture took %d ms, %d of them longer than 50" % [(Time.get_ticks_msec() - t0) / 1000.0, worst, slow]); G.places._put_away(); G.places.maps.erase("harbour_raw"); await T.sim(0.2)
func t_town_count() -> void: # how heavy each piece is, from what has been baked
	var f := FileAccess.open_compressed("res://baked/harbour.dat", FileAccess.READ, FileAccess.COMPRESSION_ZSTD); var d: Dictionary = f.get_var(); var l := []; var sum := 0; var far := 0; var times := {}; for q: Array in Harbour.parts(): times[q[0]] = int(times.get(q[0], 0)) + 1
	for k: String in d:
		var n: int = (d[k] as Array)[Mesh.ARRAY_INDEX].size() / 3 * int(times.get(k, 1)); if k.ends_with("_far"): far += n
		else: l.append([n, int(times.get(k, 1)), k]); sum += n
	l.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0]); for q: Array in l.slice(0, 60): print("    %7d  %3d  %s" % q)
	T.ok(sum < 1200000, "%d triangles if everything were close, and %d in the coarse twins" % [sum, far])

# ---------------------------------------------------------------- pictures
const SEA := """shader_type spatial;
#include "res://shaders/matter.gdshaderinc"
varying vec3 wp0;
void vertex() { wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() { // only a stage: a plain sheet that shows the sky, the town and a little of the bottom
	float dist = length(VERTEX); float ts = texel_for(0.0625, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y); vec3 N = vec3(0.0, 1.0, 0.0); vec3 sp = face_snap(wp0, N, ts); float b = grain(face_px(sp, N, ts)); vec2 p = sp.xz - vec2(0.0, 2048.0);
	float far = 1.0 - smoothstep(20.0, 160.0, dist); vec2 w = vec2(nz(p * 0.07), nz2(p * 0.05 + 0.3)) - 0.5; vec3 n = normalize(vec3(w.x * 0.35 * far, 1.0, w.y * 0.35 * far)); vec3 V = normalize(wp0 - CAMERA_POSITION_WORLD); vec3 R = reflect(V, n); R.y = abs(R.y);
	float fr = 0.04 + 0.96 * pow(1.0 - clamp(-dot(V, n), 0.0, 1.0), 5.0); vec3 seen = rt_sky(R); int id; vec3 hn; float t = dist < 90.0 ? rt_trace(sp + N * 0.05, R, 60.0, 60, id, hn) : -1.0; if (t > 0.0) { seen = rt_hit_light(sp + R * t, hn, id, b); }
	ALBEDO = vec3(0.0); ROUGHNESS = 1.0; SPECULAR = 0.0; IRRADIANCE = vec4(0.0, 0.0, 0.0, 1.0); EMISSION = mix(vec3(0.035, 0.115, 0.135) * (g_ambient.rgb * 0.8 + g_sun.rgb * 0.35), seen, fr) + g_sun.rgb * pow(max(dot(R, g_sun_dir), 0.0), 300.0) * 2.0 * far; ALPHA = clamp(0.55 + fr, 0.0, 1.0);
}"""
func stage(tod := 0.24) -> void:
	T.fresh(); T.play(); G.main.photo = true; G.ui.hud.visible = false; G.world.air = {"name": "", "flakes": 0.0, "swell": 0.0, "cloud": 0.0, "blue": 0.35, "wind": 0.0, "mist": 0.05, "near": 90.0, "far": 620.0, "big": 1.0, "warm": 1.0}; G.places.call_for("harbour")
	for i in 4000: if not G.places.ready_("harbour"): await T.frames(1)
	G.world.set_time(tod); G.cfg.time = 0; var m := MeshInstance3D.new(); var q := PlaneMesh.new(); q.size = Vector2(900, 700); m.mesh = q; var s := Shader.new(); s.code = SEA; var mat := ShaderMaterial.new(); mat.shader = s; m.material_override = mat; m.position = Vector3(0, 0, -290); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; G.places.away.add_child(m); G.places.arrive(G.player, [Harbour.at(0.0, 42.0), 0.0]); await T.sim(0.2)
## An eye anywhere in the town, looking at something.
func eye(a: Vector3, b: Vector3, fov := 55.0) -> void:
	var o := G.places.away.O; G.main.state = "x"; await T.frames(2); G.cam.attributes = null; G.cam.fov = fov; G.cam.global_transform = Transform3D(Basis(), a + o).looking_at(b + o); await T.sim(0.3); await T.frames(8); G.cam.global_transform = Transform3D(Basis(), a + o).looking_at(b + o); await T.frames(3)
func s_town_over() -> void: await stage(); await eye(Vector3(-34, 27, -42), Vector3(4, 2, 18), 52.0)
func s_town_over2() -> void: await stage(0.10); await eye(Vector3(60, 24, -38), Vector3(8, 0, 10), 55.0)
func s_town_front() -> void: await stage(0.10); await eye(Vector3(-4, 5.5, -24), Vector3(-1, 7.0, 20), 62.0)
func s_town_quay() -> void: await stage(); await eye(Vector3(-16.5, 3.2, 4.9), Vector3(6, 3.2, 3.0), 60.0)
func s_town_market() -> void: await stage(0.10); await eye(Vector3(5.5, 2.9, 7.2), Vector3(12.0, 2.3, 0.5), 60.0)
func s_town_up() -> void: await stage(); await eye(Vector3(-16.6, 2.9, 1.5), Vector3(-15.8, 6.0, 15), 62.0)
func s_town_down() -> void: await stage(0.10); await eye(Vector3(-0.3, 11.2, 44.0), Vector3(2.5, 3.5, 0), 60.0)
func s_town_middle() -> void: await stage(); await eye(Vector3(-12, 5.6, 16.2), Vector3(12, 5.6, 18.5), 62.0)
func s_town_top() -> void: await stage(); await eye(Vector3(3.5, 8.3, 28.6), Vector3(-16, 8.6, 33.0), 62.0)
func s_town_arch() -> void: await stage(0.10); await eye(Vector3(17.0, 2.9, 0.6), Vector3(16.1, 5.0, 14), 60.0)
func s_town_station() -> void: await stage(); await eye(Vector3(-9.5, 10.9, 39.9), Vector3(2, 11.6, 47), 65.0)
func s_town_platform() -> void: await stage(); await eye(Vector3(-13, 10.4, 52.3), Vector3(6, 10.2, 50.2), 62.0)
func s_town_mole() -> void: await stage(); await eye(Vector3(29.6, 3.5, -10), Vector3(38, 7.5, -50), 55.0)
func s_town_light() -> void: await stage(0.30); await eye(Vector3(31.0, 4.5, -33.5), Vector3(41.5, 9.5, -50), 62.0)
func s_town_park() -> void: await stage(0.10); await eye(Vector3(55.5, 7.6, 27.5), Vector3(41, 4.2, 14), 62.0)
func s_town_view() -> void: await stage(0.10); await eye(Vector3(42.0, 7.4, 17.5), Vector3(51, 5.2, 4), 60.0)
func s_town_beach() -> void: await stage(0.10); await eye(Vector3(-27.5, 3.4, -4.5), Vector3(-50, 1.2, 0), 62.0)
func s_town_pools() -> void: await stage(0.10); await eye(Vector3(-50.5, 2.4, -10), Vector3(-60, 0.6, -12), 60.0)
func s_town_garden() -> void: await stage(); await eye(Vector3(24.3, 8.2, 29.6), Vector3(23.7, 7.0, 36), 62.0)
func s_town_harbour() -> void: await stage(); await eye(Vector3(-5, 4.0, -31), Vector3(-2, 3.5, 6), 62.0)
func s_town_nquay() -> void: await stage(0.64); G.cfg.time = 3; await eye(Vector3(-16.5, 3.2, 4.9), Vector3(6, 3.2, 3.0), 60.0)
func s_town_nfront() -> void: await stage(0.64); G.cfg.time = 3; await eye(Vector3(6, 5.5, -24), Vector3(0, 7.0, 20), 62.0)
func s_town_ndown() -> void: await stage(0.64); G.cfg.time = 3; await eye(Vector3(-0.3, 11.2, 44.0), Vector3(2.5, 3.5, 0), 60.0)
func s_town_dusk() -> void: await stage(0.385); await eye(Vector3(-34, 20, -36), Vector3(6, 2, 16), 52.0)
func s_town_dmiddle() -> void: await stage(0.40); await eye(Vector3(-12, 5.6, 16.2), Vector3(12, 5.6, 18.5), 62.0)
func s_town_band() -> void: await stage(0.10); await eye(Vector3(-15.8, 2.9, 7.6), Vector3(-20.5, 3.0, 1.4), 60.0)
func s_town_boats() -> void: await stage(0.10); await eye(Vector3(-9.5, 2.6, -1.0), Vector3(-19.5, 1.6, -15), 62.0)
func s_town_trawler() -> void: await stage(0.10); await eye(Vector3(3.0, 2.2, -9.5), Vector3(11, 2.2, -3.5), 60.0)
func s_town_whale() -> void: await stage(0.10); await eye(Vector3(50.3, 7.0, 7.2), Vector3(46.3, 6.4, 13.2), 58.0)
func s_town_pond() -> void: await stage(0.10); await eye(Vector3(35.2, 5.9, 21.6), Vector3(42.5, 4.0, 15.5), 60.0)
func s_town_over3() -> void: await stage(0.05); await eye(Vector3(-46, 30, -30), Vector3(2, 0, 16), 55.0)
func s_town_snow() -> void: HarbourBuild.snowy = true; await stage(0.10); await eye(Vector3(-16, 12, -18), Vector3(0, 5.0, 16), 60.0); HarbourBuild.snowy = false
## As the players see it: the camera behind a child.
func s_town_walk() -> void: await stage(); var p := G.player; G.places.arrive(p, [Harbour.at(-0.5, 40.9), 0.0]); p.cam_pitch = -0.12; await T.sim(1.0); await T.frames(6)
func s_town_child() -> void: await stage(); var p := G.player; G.places.arrive(p, [Harbour.at(-9.5, 6.4), 0.0]); p.cam_yaw = -PI / 2 + 0.15; p.yaw = p.cam_yaw; p.cam_pitch = -0.08; await T.sim(1.0); await T.frames(6)
