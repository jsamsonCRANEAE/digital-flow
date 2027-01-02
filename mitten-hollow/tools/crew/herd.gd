extends RefCounted
## Six unicorns in the woods: who is about, how to come close, how they run, who rides which, and what the friends say.
## groups: herd_days,herd_save,herd_spots herd_shy,herd_flee herd_ride herd_night,herd_say herd_wall herd_trips
var T: Node

func start(about := ["fern"], found := []) -> void: T.fresh(); T._hands(); G.days.n = 5; G.herd.restore({"found": found, "about": about, "day": 5}); T.play(); G.main.using_pad = false
func end() -> void:
	for a: String in G.main.acts: Input.action_release(a)
	G.herd.found = []; G.herd.about = []; for w in G.herd.out.duplicate(): G.herd._send_off(w)
	G.herd.day = 0; T.tidy(); T.play(); T._hands_off()
func of(k: String) -> Wild:
	for w in G.herd.out: if w.id == k: return w
	return null

func t_herd_days() -> void: # sixty mornings, without a hollow
	start([]); var h := G.herd; h.found = []; h.day = 0; var seen := {}; var bad := 0; var early := 0; var most := 0; var gap := {}
	for n in range(1, 61):
		h.draw_lots(n); var a := h.about.duplicate(); if a.is_empty() or a.all(h.at_night): bad += 1
		if "honey" in a: early += 1
		most = maxi(most, a.size())
		for k: String in a: gap[k] = maxi(gap.get(k, 0), n - seen.get(k, 0)); seen[k] = n
		h.draw_lots(n); if a != h.about: bad += 100
	T.ok(bad == 0, "sixty days: somebody is about on every one of them, and by daylight (%d)" % bad); T.ok(most <= 3 and seen.size() == 5 and early == 0, "one to three at a time; the golden one waits (%d, %s)" % [most, str(seen.keys())]); T.ok(gap.values().max() <= 9, "nobody stays away for long: %d days at most" % gap.values().max())
	h.found = ["frost", "conker", "fern", "rosehip"]; h.about = []; h.draw_lots(70); T.ok(h.about == ["midnight"], "one left, a night one (%s)" % str(h.about)); h.found.append("midnight"); h.draw_lots(71); T.ok(h.about == ["honey"], "five home: the golden one shows itself"); h.found.append("honey"); h.draw_lots(72); T.ok(h.about.is_empty() and h.note() == "All six of them are home.", "and then the woods are quiet"); end()
func t_herd_save() -> void:
	start(["frost", "conker"], ["fern", "rosehip"]); await T.frames(2); var h := G.herd; T.ok(h.out.size() == 4, "two in the woods, two at home (%d)" % h.out.size()); var s := h.dump(); var st := Store.new(); var path := "user://herd_test.cfg"; st.save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "herd": s}}); var back: Dictionary = Store.new().open(path).day.herd; T.ok(back == s, "through the save file and back"); DirAccess.remove_absolute(ProjectSettings.globalize_path(path)); var at := of("frost").position
	h.restore({}); T.ok(h.found.is_empty() and h.out.all(func(w: Wild) -> bool: return not w.met), "a new start: all of them wild"); h.restore(back); T.ok(of("fern").met and of("rosehip").met and of("frost") != null and of("frost").position.distance_to(at) < 0.1, "back from the save, everybody where they were"); h.restore({"found": ["pony", 7, "fern"], "about": ["x"], "day": 5}); T.ok(h.found == ["fern"], "nonsense in a save does no harm"); T.ok(G.world.push_out(of("fern").position, 0.36).distance_to(of("fern").position) < 0.05, "the meadow is open snow"); end()
func t_herd_spots() -> void:
	start([])
	for k: String in Herd.KINDS: for s: Vector2 in Herd.KINDS[k].spots:
		var p := G.world.at(s.x, s.y); var q := G.world.push_out(p, 0.36); var n := 0
		for i in 24: var c := s + Vector2.from_angle(i * TAU / 24.0) * 12.0; if World.within(c.x, c.y) != c or G.world.blocked(G.world.at(c.x, c.y, 1.3), p + Vector3.UP * 0.7): n += 1
		var see := 0; for i in 24: var c := s + Vector2.from_angle(i * TAU / 24.0) * 3.0; if not G.world.blocked(G.world.at(c.x, c.y, 1.3), p + Vector3.UP * 0.8): see += 1
		if see < 12: T.ok(false, "%s at %s stands in the branches: seen from %d of 24 sides, three steps away" % [k, str(s), see])
		if q.distance_to(p) > 0.05 or n < 13 or G.world.on_pond(s.x, s.y) or World.within(s.x, s.y) != s: T.ok(false, "%s at %s: %.2f m off, hidden from %d of 24 sides" % [k, str(s), q.distance_to(p), n])
	var W := G.world; var seen := {Vector2i(0, 8): true}; var todo: Array[Vector2i] = [Vector2i(0, 8)]      # walk everywhere from the fire, in steps of half a metre
	while not todo.is_empty():
		var c: Vector2i = todo.pop_back(); var h := W.ground(c.x * 0.5, c.y * 0.5)
		for d: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var e := c + d; if seen.has(e): continue
			var q := Vector3(e.x * 0.5, 0, e.y * 0.5); q.y = W.ground(q.x, q.z); if absf(q.y - h) > 0.8 or G.flat(W.push_out(q, 0.27) - q).length() > 0.05: continue
			seen[e] = true; todo.append(e)
	for k: String in Herd.KINDS: for s: Vector2 in Herd.KINDS[k].spots: if not range(-2, 3).any(func(x: int) -> bool: return range(-2, 3).any(func(y: int) -> bool: return seen.has(Vector2i((s * 2.0).round()) + Vector2i(x, y)))): T.ok(false, "no way on foot to %s at %s" % [k, str(s)])
	T.ok(seen.size() > 15000, "and you can walk to every one of them (%d steps looked at)" % seen.size())
	var M := Herd.KINDS.keys().map(func(k: String) -> Vector3: return G.herd.meadow(k)); var near := 99.0
	for i in 6: for j in i: near = minf(near, M[i].distance_to(M[j]))
	T.ok(near > 1.5, "every hiding place is free and among trees; the meadow has room for six (%.1f m apart)" % near); end()

func t_herd_shy() -> void: # slowly, with the keys
	start(); var w := of("fern"); var p := G.player; await T.sim(0.5); var a := w.position; T.ok(w != null and not w.met and w.body.visible, "one in the woods past the quiet bench"); T.ok(w._marks != null and w._marks.get_child_count() > 6 and G.herd.track(a)[-1].distance_to(a) > 14.0, "prints of light lead there (%d)" % (w._marks.get_child_count() if w._marks else 0)); var o := (G.world.HOME - Vector2(a.x, a.z)).normalized(); var q := G.world.push_out(G.world.at(a.x + o.x * 9.0, a.z + o.y * 9.0), 0.3); T.at(q.x, q.z, 0.0); var t := 0.0; T.key(KEY_W, true)
	while G.flat(w.position - p.position).length() > 1.2 and t < 12.0 and not w.fleeing: p.cam_yaw = G.yaw_of(w.position - p.position) + (0.6 * sin(t * 2.0) if t > 4.0 else 0.0); await T.sim(0.1); t += 0.1
	T.key(KEY_W, false); await T.sim(0.3); T.ok(w.position.distance_to(a) < 1.0 and not w.fleeing, "walking up to it: it stays (%.1f s, %.1f m away)" % [t, G.flat(w.position - p.position).length()]); o = Vector2.ZERO; var u: Array = G.main.options(); T.ok(u.size() > 1 and u[1] == "Hold out your mitten", "hold out your mitten (%s)" % str(u.slice(0, 2))); var c := G.goods.cones; T.key(KEY_E, true); await T.sim(0.1); T.key(KEY_E, false); await T.sim(0.4)
	T.ok(w._marks == null and w.met and G.herd.found == ["fern"] and G.herd.about.is_empty(), "a friend"); T.ok(G.ui.ban_a.text == "Fern", "it has a name of its own"); T.ok(G.goods.cones == c + 5, "and five cones"); T.ok(G.days.log.get("wild", "") == "Fern", "the diary knows"); T.ok(G.days.lines().any(func(l: String) -> bool: return "Fern came." in l) if G.days.has_method("lines") else true, "and says so"); await T.sim(3.0); T.at(0, 14, 0.0); t = 0.0
	while G.flat(w.position - p.position).length() > 6.0 and t < 25.0: await T.sim(0.2); t += 0.2
	T.ok(G.flat(w.position - p.position).length() <= 6.0, "and walks with you today (%.0f s)" % t); end()
func t_herd_flee() -> void: # and running
	start(["rosehip"]); var w := of("rosehip"); var p := G.player; await T.sim(0.5); G.ui.hush(); var a := w.position; var s := w.spot; var o := (G.world.HOME - Vector2(a.x, a.z)).normalized(); var q := G.world.push_out(G.world.at(a.x + o.x * 20.0, a.z + o.y * 20.0), 0.3); T.at(q.x, q.z, 0.0); T.key(KEY_W, true); T.key(KEY_SHIFT, true); var t := 0.0; var close := 99.0
	while not w.fleeing and t < 8.0: p.cam_yaw = G.yaw_of(w.position - p.position); await T.sim(0.05); t += 0.05; close = minf(close, G.flat(w.position - p.position).length())
	T.key(KEY_W, false); T.key(KEY_SHIFT, false); T.ok(w.fleeing and close > 9.0, "running: it hears you, %.0f m away" % close); await T.sim(0.6); T.ok("Walk" in G.ui.toast_l.text, "and you are told why (%s)" % G.ui.toast_l.text); t = 0.0
	while w.fleeing and t < 20.0: await T.sim(0.1); t += 0.1
	T.ok(not w.fleeing and w.spot != s and w.position.distance_to(G.world.at(Herd.KINDS.rosehip.spots[w.spot].x, Herd.KINDS.rosehip.spots[w.spot].y)) < 1.5, "it stops behind other trees nearby, %.0f s later" % t); T.ok(w in G.herd.out and w.body.visible, "it is not gone"); end()
func t_herd_ride() -> void:
	T.fresh(); T._hands(); await T.crew(3); var P := G.players; G.days.n = 5; G.herd.restore({"found": ["fern", "conker"], "about": ["frost"], "day": 5}); T.play(); G.uni.met = true; G.uni.morning(); var a := of("fern"); var b := of("conker"); await T.sim(0.3); P[0].position = a.position + Vector3(0.8, 0, 0.1); P[1].position = b.position + Vector3(0.8, 0, 0.1); a.yaw = 0.0; b.yaw = 0.0; await T.sim(0.1)
	var o := a.offer(P[0]); T.ok(o.size() > 1 and ("Fern" in o[1]), "%s" % str(o.slice(0, 2))); a.mount(P[0]); b.mount(P[1]); G.uni.mount(P[2]); await T.sim(0.5); T.ok(P.all(func(p: Player) -> bool: return p.mode == "ride") and P[0].mount == a and P[1].mount == b and P[2].mount == G.uni, "three of you, three unicorns"); T.ok(P[0].position.distance_to(P[1].position) > 1.0 and P[0].position.distance_to(a.position) < 0.8, "each on their own")
	T.ok(b.offer(P[0]).is_empty(), "nobody takes a unicorn from under somebody"); a.dismount(); await T.sim(0.2); T.ok(P[0].mode == "free" and P[1].mode == "ride", "one gets off, the others ride on"); P[0].position = G.world.at(-6, 14); var t := 0.0
	while G.flat(a.position - P[0].position).length() > 6.0 and t < 20.0: await T.sim(0.2); t += 0.2
	T.ok(t < 20.0, "yours stays with you (%.0f s)" % t); G.party.leave(P[1]); await T.sim(0.3); T.ok(b.rider == null and b.friend == null, "somebody goes in: the unicorn is free"); G.main._morning(); T.ok(G.players.all(func(p: Player) -> bool: return p.mode == "free") and a.position.distance_to(G.herd.meadow("fern")) < 0.1, "in the morning it is in the meadow"); G.main.start_fight(); T.ok(G.players.all(func(p: Player) -> bool: return p.mode == "free"), "and fights are on foot"); G.fight.leave(); G.uni.restore({}); end()
func t_herd_wall() -> void: # from twelve sides of the hollow, the way back to you: round houses, fences and hedges
	start([]); G.uni.met = true; G.uni.morning(); var p := G.player; var late := []; T.at(0, 14, 0.0)
	for i in 12:
		var a := i * TAU / 12.0; var q := G.world.push_out(G.world.at(sin(a) * 30.0, 14.0 + cos(a) * 30.0 if cos(a) < 0.5 else 14.0 + cos(a) * 22.0), 0.5); G.uni.position = G.world.at(q.x, q.z); G.uni.act = "come"; G.uni._stuck = 0.0; G.uni.pal = p; var t := 0.0
		while G.flat(G.uni.position - p.position).length() > 5.5 and t < 16.0: await T.sim(0.2); t += 0.2
		if t >= 16.0: late.append([Vector2(q.x, q.z).snappedf(0.1), Vector2(G.uni.position.x, G.uni.position.z).snappedf(0.1)])
	T.ok(late.is_empty(), "it finds its way to you from twelve sides (stuck: %s)" % str(late)); G.uni.restore({}); end()
## Thirty trips to you from anywhere: over the green, through the gate of the Lane, round cabins and fences.
func t_herd_trips() -> void:
	T.fresh(); T._hands(); T.play(); var u := G.uni; u.restore({"met": true, "title": "Comet", "offered": true, "rides": 5}); var p := G.player; var r := RandomNumberGenerator.new(); r.seed = int(OS.get_environment("TRIPS")) if OS.has_environment("TRIPS") else 1; var late := []; var secs := 0.0
	var spot := func() -> Vector3:
		for i in 200:
			var a := r.randf() * TAU; var d := sqrt(r.randf()) * 52.0; var q := G.world.at(World.HOME.x + cos(a) * d, World.HOME.y + sin(a) * d); if r.randf() < 0.25: q = G.world.at(r.randf_range(21, 51), r.randf_range(29, 43))
			if G.world.push_out(q, 0.6).distance_to(q) < 0.02: return q
		return G.world.at(0, 28)
	for i in 30:
		var a: Vector3 = spot.call(); var b: Vector3 = spot.call(); while a.distance_to(b) > 44.0 or a.distance_to(b) < 14.0: b = spot.call()
		p.position = b; p.vel = Vector3.ZERO; p.mode = "free"; u.position = a; u.vel = Vector3.ZERO; u.sp = 0.0; u.act = "come"; u._stuck = 0.0; u.pal = p; var t := 0.0; while G.flat(u.position - p.position).length() > 5.5 and t < 18.0: await T.sim(0.25); t += 0.25
		secs += t; if t >= 18.0: late.append([Vector2(a.x, a.z).snappedf(0.1), Vector2(b.x, b.z).snappedf(0.1), Vector2(u.position.x, u.position.z).snappedf(0.1)])
	T.ok(late.size() <= 2, "it comes to you from anywhere: %d of 30 trips took longer than 18 s, the others %.1f s %s" % [late.size(), secs / 30.0, late]); u.restore({}); end()
func t_herd_night() -> void:
	start(["midnight", "frost"]); T.ok(of("midnight") == null and of("frost") != null, "by day the dark one is nowhere"); G.world.set_time(0.62); await T.sim(2.5); var n := G.world.night; T.ok(n > 0.75 and of("midnight") != null, "after dark it stands there (night %.2f)" % n); T.at(0, 0, 0.0); G.world.set_time(0.19); await T.sim(2.5); T.ok(of("midnight") == null, "and is gone by daylight, unseen"); G.world.set_time(0.62); await T.sim(2.5); var w := of("midnight"); T.at(w.position.x + 1.0, w.position.z, 0.0); await T.sim(0.3); w.befriend(); G.world.set_time(0.19); await T.sim(2.5); T.ok(of("midnight") == w, "once it is your friend it stays by day, too"); end()
func t_herd_say() -> void:
	start(["fern", "honey"], ["frost"]); var F := G.friends; T.ok(F._so("w_fern") and not F._so("w_frost") and not F._so("w_rosehip") and not F._so("herd"), "they only speak of somebody who is about"); var said := 0
	for k: String in Herd.KINDS: for n: String in Lines.MORE: said += Lines.MORE[n].filter(func(q: Array) -> bool: return q[0] == "w_" + k).size()
	T.ok(Herd.KINDS.keys().all(func(k: String) -> bool: return Lines.MORE.values().filter(func(l: Array) -> bool: return l.any(func(q: Array) -> bool: return q[0] == "w_" + k)).size() == 2), "two friends know where each one hides (%d)" % said); T.ok("Fern" in Herd.KINDS.fern.name and G.herd.note().begins_with("One so far"), G.herd.note()); end()

func look(from: Vector3, to: Vector3, fov := 48.0) -> void: var c := Camera3D.new(); c.fov = fov; c.far = 420; T.add_child(c); c.global_position = from; c.look_at(to); c.make_current(); c.reset_physics_interpolation(); G.ui.visible = false; G.main.photo = true
func s_herd_all() -> void:
	T.fresh(); G.world.set_time(0.19); G.days.n = 9; G.herd.restore({"found": Herd.KINDS.keys(), "about": [], "day": 9}); T.play(); await T.wait(4.0); T.at(3.0, 13.5, 0.0)
	for i in 6: var w: Wild = G.herd.out[i]; w.post = Vector3.INF; w.friend = G.player; w.act = "stay"; w.t = 60.0; w.position = G.world.at(-3.6 + (i % 3) * 2.3 + (1.1 if i > 2 else 0.0), 10.2 if i < 3 else 8.0); w.yaw = PI + 0.7
	await T.sim(0.4); look(G.world.at(-3.4, 16.0, 2.0), G.world.at(-0.4, 9.2, 0.8), 46.0); await T.frames(8)
func s_herd_hide() -> void: T.fresh(); G.world.set_time(0.24); G.days.n = 9; G.herd.restore({"found": [], "about": ["rosehip"], "day": 9}); T.play(); await T.wait(3.0); var w := of("rosehip"); var o := (World.HOME - Vector2(w.position.x, w.position.z)).normalized(); var q := G.world.push_out(G.world.at(w.position.x + o.x * 10.5, w.position.z + o.y * 10.5), 0.3); T.at(q.x, q.z, G.yaw_of(w.position - q)); G.player.cam_pitch = -0.16; await T.sim(3.0); G.ui.hush(); await T.frames(8)
func s_herd_close() -> void: await s_herd_hide(); var w := of("rosehip"); var o := G.flat(G.player.position - w.position).normalized(); var q := G.world.push_out(w.position + o * 1.5, 0.3); T.at(q.x, q.z, G.yaw_of(w.position - q)); await T.sim(1.5); G.ui.hush(); await T.frames(6)
func s_herd_look() -> void: await s_herd_hide(); var w := of("rosehip"); var o := (World.HOME - Vector2(w.position.x, w.position.z)).normalized(); look(w.position + Vector3(o.x * 14.0 + 3.0, 3.4, o.y * 14.0), w.position + Vector3(o.x * 6.0, 0.2, o.y * 6.0), 55.0); G.player.visible = false; await T.frames(6)
