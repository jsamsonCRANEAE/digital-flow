extends RefCounted
## A second place in the same world: place.gd, places.gd, the third light grid.
## groups: larder pl_stand,pl_walk pl_four,pl_again pl_night,pl_save pl_along,pl_fight pl_roof
var T: Node

## An empty test place: a square of 40 m, two steps up, a wall, a post, and the sea all round.
class Testland:
	static func ground(x: float, z: float) -> float: return 0.0 if z < 4.0 else (1.0 if z < 10.0 else 2.0) if absf(x) < 20.0 and absf(z) < 20.0 else -2.0
	static func walkable(x: float, z: float) -> bool: return absf(x) < 20.0 and absf(z) < 20.0
	static func solids() -> Array: return [["circle", 3.0, 0.0, 0.4, 3.0], ["box", -6.0, 0.0, 2.0, 0.5, 0.4, 2.5]]
	static func lamps() -> Array: return [{"p": Vector3(3.0, 3.0, 0.0), "col": Color("ffb765"), "e": 1.6, "r": 9.0}]
	static func home() -> Vector2: return Vector2(0, 0)
	static func meshes() -> Array: return [["floor", _floor, G.soft_mat]]
	static func _floor() -> Array:
		var m := MK.new().of(MK.STONE); for q: Array in [[-20.0, 4.0, 0.0], [4.0, 10.0, 1.0], [10.0, 20.0, 2.0]]: m.box(Transform3D(Basis(), Vector3(0, q[2] - 0.5, (q[0] + q[1]) * 0.5)), Vector3(20.0, 0.5, (q[1] - q[0]) * 0.5), 0.01, Color("c9b79a"))
		return Vox.outward(Vox.new().sample(m, 0.25).arrays(0.25), true)
	static func parts() -> Array: return [["post", func() -> MK: return MK.new().of(MK.WOOD).cyl(Vector3.ZERO, Vector3(0, 3, 0), 0.4, 0.4, Color("7a5138"), 10), Transform3D(Basis(), Vector3(3, 0, 0)), 0.0625, true], ["wall", func() -> MK: return MK.new().of(MK.STONE).box(Transform3D(Basis(), Vector3(0, 1.25, 0)), Vector3(2.0, 1.25, 0.5), 0.05, Color("b0593f")), Transform3D(Basis(Vector3.UP, 0.4), Vector3(-6, 0, 0)), 0.0625, true]]
	static func offer(_pl: Place, p: Player) -> Array: return ["interact", "Ring the test bell", func() -> void: p.set_meta("rang", true)] if absf(p.position.x) < 2.0 and p.position.z < 2048.0 else []
func start(n := 1) -> void: T.fresh(); T._hands(); G.places._put_away(); G.places.maps.test = Testland; await T.crew(n); T.play(); G.main.using_pad = false; await T.sim(0.2)
func end() -> void: G.places.home(); G.places._put_away(); G.places.maps.erase("test"); G.places.been = {}; T.tidy(); T.play(); await T.sim(0.2); T._hands_off()
func build() -> bool:
	var ok: bool = G.places.call_for("test"); var t0 := Time.get_ticks_msec(); while not G.places.ready_("test") and Time.get_ticks_msec() - t0 < 60000: await T.frames(1)
	return ok
func over(p: Player, at := Vector3.ZERO) -> void: G.places.arrive(p, [at, 0.0]); await T.sim(0.1)

func t_pl_stand() -> void:
	await start(); T.ok(G.places.away == null and G.world.ground(0, 2048) == 0.0, "nobody is there, and nothing is either"); T.ok(not G.places.call_for("nowhere"), "a place nobody has heard of"); T.ok(await build() and G.places.away.whole, "built"); var w := G.world
	T.ok(w.ground(0, 2048) == 0.0 and w.ground(0, 2054) == 1.0 and w.ground(0, 2062) == 2.0, "the world asks the place how high it is"); T.ok(w.ground(4, 6) == w.top(4, 6) or absf(w.ground(4, 6) - w.top(4, 6)) < 0.2, "and itself about the hollow"); T.ok(w.touch(Vector3(3, 1, 2048), 0.1).get("r", 0.0) == 0.4 and w.touch(Vector3(0, 1, 2048), 0.1).is_empty(), "a post is a post"); T.ok(w.push_out(Vector3(3.1, 0, 2048), 0.27).distance_to(Vector3(3, 0, 2048)) > 0.65, "and keeps you out"); var v: Vector2 = World.within(23.0, 2048.0); T.ok(G.places.away.open(v.x, v.y) and v.distance_to(Vector2(23, 2048)) < 4.0, "the edge sends you back, not home (%s)" % v); T.ok(not w.on_ice(-36, 2050), "no ice here"); await end()
func t_pl_walk() -> void:
	await start(); await build(); var p := G.player; await over(p); T.ok(Places.there(p) and absf(p.position.y) < 0.01 and G.places.been.has("test"), "here you are"); await T.frames(2); T.ok(p.cam.environment == G.places._env and p.cam.far > 800.0, "with another air to breathe"); var o: Array = G.main.options(); T.ok(o.size() > 1, "%s" % [o.slice(0, 2)])
	var a := p.position; p.cam_yaw = PI; Input.action_press(p.act("up"), 1.0); await T.sim(2.5); Input.action_release(p.act("up")); T.ok(p.position.distance_to(a) > 4.0 and p.position.y > 0.9, "walking, and up the step (%s)" % p.position); var q := p.position; for i in 30: p.position = G.world.push_out(p.position + Vector3(1.0, 0, 0), 0.27)
	T.ok(p.position.x < 20.3 and p.position.z > 2000.0, "nobody falls off the edge (%.1f)" % p.position.x); p.position = q; G.places.home(); await T.sim(0.2); T.ok(not Places.there(p) and p.cam.environment == null, "and back"); await end()
func t_pl_four() -> void: # two there, two at home
	await start(4); await build(); var P := G.players; await over(P[1]); await over(P[3]); T.ok(Places.same(P[1], P[3]) and not Places.same(P[0], P[1]) and Places.same(P[0], P[2]), "two and two"); T.ok(P[1].position.distance_to(P[3].position) > 0.5, "nobody stands in anybody"); await T.sim(0.5); T.ok(G.split.eyes[1].environment == G.places._env and G.split.eyes[0].environment != G.places._env, "each with their own sky"); G.party.leave(P[3]); await T.sim(0.3); T.ok(G.places.anybody() and G.places.away != null, "one goes home, one stays"); G.party.leave(G.players[1]); await T.sim(1.0); T.ok(not G.places.anybody(), "and now nobody"); G.places._empty = 59.5; await T.sim(1.0); T.ok(G.places.away == null, "after a minute it is put away"); T.ok(G.world.lamps.size() == G.rays._own, "with its lamps"); await end()
func t_pl_again() -> void:
	await start(); var t0 := Time.get_ticks_msec(); for i in 12: await build(); G.places._put_away(); await T.frames(2)
	T.ok(G.places.away == null and G.world.lamps.size() == G.rays._own, "twelve times there and gone (%d ms each)" % ((Time.get_ticks_msec() - t0) / 12)); G.places.call_for("test"); await T.frames(1); G.places._put_away(); await T.sim(0.5); T.ok(G.places.away == null, "and once before it was finished"); await end()
func t_pl_night() -> void:
	await start(2); await build(); await over(G.players[1]); T.ok(Places.there(G.players[1]), "one is away"); G.main._morning(); await T.sim(0.2); T.ok(G.players.all(func(p: Player) -> bool: return not Places.there(p)), "in the morning everybody is at home"); await over(G.players[0]); G.main.to_title(); T.ok(not Places.there(G.players[0]), "and on the title page, too"); await end()
func t_pl_save() -> void:
	await start(); G.places.been = {"test": true}; var d := G.places.dump(); var path := "user://places_test.cfg"; var st := Store.new(); st.save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "places": d}}); var b: Dictionary = st.open(path).day.get("places", {}); G.places.restore({}); T.ok(G.places.been.is_empty(), "an older save has been nowhere"); G.places.restore(b); T.ok(G.places.been == {"test": true}, "where you have been is remembered"); DirAccess.remove_absolute(ProjectSettings.globalize_path(path)); st.free(); await end()
func t_pl_along() -> void: # Biscuit and the small ones
	await start(); await build(); var p := G.player; var f := G.pets.add("fox", "Pepper"); f.pal = p; G.pets.line_up(); G.dog.pal = p; G.dog.home = false; G.dog.mode = "follow"; await T.sim(0.3); await over(p); await T.sim(1.0); T.ok(Places.there(G.dog) and Places.there(f), "they come along"); T.ok(G.places.deserted(), "and the hollow holds its breath"); var was := G.friends.npc("Pip").position; await T.sim(1.0); T.ok(G.friends.npc("Pip").position == was, "until you are back"); p.cam_yaw = PI; Input.action_press(p.act("up"), 1.0); await T.sim(1.5); Input.action_release(p.act("up")); await T.sim(2.0); T.ok(G.flat(f.position - p.position).length() < 3.0 and G.flat(G.dog.position - p.position).length() < 6.0, "walking behind you (%.1f m, %.1f m)" % [G.flat(f.position - p.position).length(), G.flat(G.dog.position - p.position).length()]); G.places.home(); await T.sim(0.5); T.ok(not Places.there(f) and not Places.there(G.dog) and not G.places.deserted(), "and home again"); G.pets.restore({}); await end()
func t_pl_fight() -> void: # the bell rings for whoever can hear it
	await start(3); await build(); var P := G.players; await over(P[1]); var at := P[1].position; G.fight.begin(); await T.sim(0.5); T.ok(P[0].in_fight and P[2].in_fight and not P[1].in_fight and P[1].position.distance_to(at) < 0.5, "two fight, one walks by the sea"); await T.sim(3.0); T.ok(not P[1].in_fight and Places.there(P[1]), "and is left in peace"); G.fight.leave(); await T.sim(0.3); await end()
## Not a check: writes a place down, models and light. PLACE=harbour tools/bake_place.sh
func t_pl_bake() -> void:
	var id := OS.get_environment("PLACE"); var map: GDScript = G.places.maps.get(id); if map == null: T.ok(false, "no place called %s" % id); return
	var o := {}; var n := 0; var t0 := Time.get_ticks_msec(); var tris := 0; var out: String = T.out
	if map.get_script_method_list().any(func(m: Dictionary) -> bool: return m.name == "meshes"): for q: Array in map.meshes(): o[q[0]] = (q[1] as Callable).call(); tris += (o[q[0]] as Array)[Mesh.ARRAY_INDEX].size() / 3
	var l: Array = map.parts(); var keys := {}; for q: Array in l: if not keys.has(q[0]): keys[q[0]] = q
	var todo := keys.values(); var res := []; res.resize(todo.size()); var vox := []; vox.resize(todo.size()); WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(func(i: int) -> void: var mk: MK = (todo[i][1] as Callable).call(); vox[i] = Vox.new().sample(mk, todo[i][3]); res[i] = Vox.outward(vox[i].arrays(todo[i][3]), true), todo.size()))
	for i in todo.size(): o[todo[i][0]] = res[i]; tris += (res[i] as Array)[Mesh.ARRAY_INDEX].size() / 3
	for q: Array in l: if q[4]: T._cells(n, vox[todo.find(keys[q[0]])], q[3], q[2], false); n += 1
	var tops := PackedFloat32Array(); for j in 512: for i in 512: tops.append(map.ground(-64.0 + (i + 0.5) * 0.25, -64.0 + (j + 0.5) * 0.25))
	FileAccess.open(out.path_join("tops.f32"), FileAccess.WRITE).store_buffer(tops.to_byte_array())
	var f := FileAccess.open_compressed("res://baked/%s.dat" % id, FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD); f.store_var(o); f.close(); T.ok(true, "%s: %d models, %d triangles, %d pieces in the light, %.1f s" % [id, o.size(), tris, n, (Time.get_ticks_msec() - t0) / 1000.0])
func t_pl_store() -> void: var id := OS.get_environment("PLACE"); var f := FileAccess.open_compressed("res://baked/%s_grid.dat" % id, FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD); f.store_buffer(FileAccess.get_file_as_bytes(T.out.path_join("place.raw"))); f.close(); T.ok(true, "its light is stored")
func s_pl_look() -> void: await start(); await build(); G.world.set_time(0.22); var p := G.player; await over(p, Vector3(-1.0, 0, -3.0)); p.cam_yaw = PI + 0.5; await T.sim(1.0); await T.frames(6)
func s_pl_split() -> void: await start(2); await build(); G.world.set_time(0.66); await over(G.players[1], Vector3(1.0, 0, -4.0)); G.players[1].cam_yaw = PI - 0.4; G.players[0].position = G.world.at(3.0, 12.0); await T.sim(1.0); await T.frames(6)
func t_larder() -> void: # the shelf and the box, through the save and back
	T.fresh(); var l := G.larder; l.restore({}); l.put("potato", 3); T.ok(l.have("potato") == 3 and l.take("potato", 2) and not l.take("potato", 2) and l.have("potato") == 1, "potatoes: three, minus two, and not minus two more"); for i in Larder.BOX + 2: l.pack("perch", 300.0 + i, 25.0, "You", "pond")
	T.ok(l.fish.size() == Larder.BOX and l.room() == 0 and not l.pack("pike", 2000.0, 70.0), "%d fish fit on the ice, and then it is full" % Larder.BOX); var f: Dictionary = l.of("perch")[2]; T.ok(l.take_fish(f) and l.fish.size() == Larder.BOX - 1 and not l.take_fish(f), "one comes out, once"); l.cooked("chowder")
	var path := "user://larder_test.cfg"; var st := Store.new(); st.save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "larder": l.dump()}}); var d: Dictionary = st.open(path).day.get("larder", {}); l.restore({}); T.ok(l.fish.is_empty() and l.food.is_empty(), "an older save has an empty shelf"); l.restore(d); T.ok(l.have("potato") == 1 and l.fish.size() == Larder.BOX - 1 and l.fish[0].grams == 300 and l.made == {"chowder": 1}, "and everything is where it was"); l.restore({"fish": [3, {"grams": 2}, {"kind": "perch"}], "food": {}}); T.ok(l.fish.size() == 1, "nonsense in a save does no harm"); DirAccess.remove_absolute(ProjectSettings.globalize_path(path)); st.free(); l.restore({})
func t_pl_roof() -> void: # over the roof of the lift's station, not through it, from every side
	T.fresh(); T.play(); var d := G.dragon; d.restore({"met": true, "title": "Ember", "offered": true, "rides": 5}); var p := G.player; var c := G.lift.foot.origin; var box: AABB = (G.world.standing.filter(func(s: Array) -> bool: return Vector2((s[1] as AABB).get_center().x - c.x, (s[1] as AABB).get_center().z - c.z).length() < 2.0)[0][1] as AABB).grow(-1.0); var bad := 0; var over := 0
	for i in 12: # towards it, level with the roof
		var a := i * TAU / 12.0; d.position = G.world.at(c.x, c.z) + Vector3(sin(a) * 14.0, 0, cos(a) * 14.0); d.mount(p); d.position.y = c.y + 5.0; d.air = true; d.yaw = a; d.sp = 7.0; d.vy = 0.0; p.cam_yaw = a; Input.action_press("up")
		for k in 200:
			await T.sim(1.0 / 60.0); var q := d.position + Vector3(0, 0.75, 0); if box.grow(-0.25).has_point(q) and q.y > c.y + 4.9: bad += 1
			if Vector2(d.position.x - c.x, d.position.z - c.z).length() < 2.0 and d.position.y > box.end.y: over += 1
		Input.action_release("up")
	T.ok(bad == 0 and over > 0, "twelve times at the station roof: %d moments inside it, %d above it" % [bad, over]); G.main._drop(p); d.restore({}); T.tidy(); T.play()
