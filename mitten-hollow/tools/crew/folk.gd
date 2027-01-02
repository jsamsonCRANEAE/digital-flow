extends RefCounted
## The people of the harbour town: harbour_folk.gd
## groups: folk_day folk_talk,folk_true folk_train play_alone play_four
var T: Node
var f: HarbourFolk; var pl: Place

func start(n := 1) -> void:
	T.fresh(); T._hands(); await T.crew(n); T.play(); G.main.using_pad = false; G.places.been = {}; G.places._put_away(); G.places.call_for("harbour"); var t0 := Time.get_ticks_msec(); while not G.places.ready_("harbour") and Time.get_ticks_msec() - t0 < 250000: await T.frames(1)
	Harbour.survey(); pl = G.places.away; f = pl.things.folk; while not f.ready_ok: await T.frames(1)
	await T.frames(4); print("    ready after %.1f s" % ((Time.get_ticks_msec() - t0) / 1000.0))
func end() -> void: G.places.home(); G.places._put_away(); G.places.been = {}; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
## The clock on the wall, without waiting for it.
func clock(h: float) -> void: for i in 400: G.world.set_time(i / 400.0); if absf(wrapf(Station.hour() - h, -12.0, 12.0)) < 0.06: return
func stand(p: Player, at: Vector3) -> void: p.mode = "free"; p.vel = Vector3.ZERO; var q := pl.push_out(at, 0.27); p.position = Vector3(q.x, pl.ground(q.x, q.z), q.z); p.reset_physics_interpolation()

func t_folk_day() -> void: # everybody walks their whole day, and nobody takes a short cut through a house or the sea
	await start(); G.places.arrive(G.player, Harbour.spots().arrival); await T.sim(0.2); f.set_process(false); T.ok(f.all.size() == 5 and f.ways.get_point_count() > 250, "five of them, %d points to walk by" % f.ways.get_point_count())
	var shut := []; for i: int in f.ways.get_point_ids(): for j: int in f.ways.get_point_connections(i): if j > i and not f._clear(f.ways.get_point_position(i), f.ways.get_point_position(j)): shut.append(f.ways.get_point_position(i).snapped(Vector3.ONE * 0.1))
	T.ok(shut.is_empty(), "nothing stands in the way anywhere %s" % [shut.slice(0, 40)])
	for id: String in f.all: # the net has no loose ends for where they go
		var o: Node3D = f.all[id]; var r: HarbourFolk.Round = o.round_; o.set_process(false); o.set_physics_process(false); var far := 0.0; var bad := 0; var slow := ""; var legs: Array = HarbourFolk.DAY[id].map(func(q: Array) -> String: return q[1]); legs.append(legs[0]); legs.append_array(["platform", legs[1]]); f._put(id, legs[0]); o.visible = true
		for i in range(1, legs.size()):
			r.go(legs[i], o.position - pl.O); var t := 0.0; var was := o.position
			while not r.here and t < 240.0:
				if o is Kid: o._physics_process(1.0 / 60.0)
				else: o._process(1.0 / 60.0)
				t += 1.0 / 60.0; o.visible = true; if int(t * 60.0) % 6 == 0:
					if not pl.open(o.position.x, o.position.z) or absf(o.position.y - pl.ground(o.position.x, o.position.z)) > 0.35: bad += 1
					for b: Dictionary in pl.boxes.get(Place._sq(o.position.x, o.position.z), []): var l := World._box_local(b, o.position.x, o.position.z); if absf(l.x) < b.hx and absf(l.y) < b.hz and o.position.y < b.h: bad += 1
				far += G.flat(o.position - was).length(); was = o.position
			if t >= 240.0: slow += " never got to %s (stands at %s)" % [legs[i], o.position - pl.O]
		T.ok(slow == "" and bad == 0, "%s: %d ways, %.0f m, %d moments in a wall or in the sea%s" % [id, legs.size() - 1, far, bad, slow])
	await end()
func t_folk_talk() -> void:
	await start(4); var P := G.players; for p in P: G.places.arrive(p, Harbour.spots().arrival)
	clock(10.5); for id: String in f.all: f._put(id, f._now(id))
	await T.sim(0.6); T.ok(f._now("marit") == "board" and f._now("nils") == "crabs" and f._now("tove") == "tea", "half past ten: everybody is where they always are"); var m: Node3D = f.all.marit; var k: Node3D = f.all.nils; stand(P[0], m.position + Vector3(0.6, 0, -1.3)); stand(P[1], k.position + Vector3(0, 0, 1.3)); stand(P[2], m.position + Vector3(-0.8, 0, -1.2)); stand(P[3], pl.O + Vector3(0, 0, 42)); await T.sim(0.5)
	var o := HarbourFolk.offer(pl, P[0]); T.ok(o.size() == 3 and o[1] == "Talk to Marit", "%s" % [o.slice(0, 2)]); var heard := {}; for turn in 7:
		G.turn(P[0], o[2]); await T.sim(0.1); var c: Dictionary = f.chats[P[0]]; heard[c.lines[-1]] = true; if turn == 0: T.ok(HarbourFolk.offer(pl, P[2]).is_empty(), "one at a time: the other one waits"); G.turn(P[1], HarbourFolk.offer(pl, P[1])[2]); T.ok(f.chats.size() == 2 and f.chats[P[1]].one == k, "and two talks at once are no trouble"); f._end(P[1])
		while f.chats.has(P[0]): G.turn(P[0], f._next.bind(P[0])); await T.frames(1)
	T.ok(heard.size() >= 5, "%d different things to say" % heard.size()); T.ok(f.met("marit") and (G.places.dump().been as Dictionary)["harbour folk"].met.has("marit"), "and whom you have met goes into the save")
	G.turn(P[0], f.talk.bind(P[0], m)); stand(P[0], m.position + Vector3(0, 0, 9)); await T.sim(0.3); T.ok(not f.chats.has(P[0]), "walk away, and it is over"); G.turn(P[1], f.talk.bind(P[1], k)); G.party.leave(P[1]); await T.sim(0.3); T.ok(f.chats.is_empty(), "switch off in the middle of a sentence: nothing breaks")
	for id: String in f.all: f.all[id].visible = true; f.all[id].round_.go("platform", f.all[id].position - pl.O)
	var t0 := Time.get_ticks_usec(); for i in 600: f._process(1.0 / 60.0); for id: String in f.all: if id != "nils": f.all[id]._process(1.0 / 60.0)
	print("    all of them walking: %.0f microseconds a picture" % ((Time.get_ticks_usec() - t0) / 600.0))
	var nobody := true; for id: String in f.all: clock(23.0); nobody = nobody and (id == "tove") == (f._now(id) != "home")
	T.ok(nobody, "at eleven at night only the goose is up"); clock(10.5); await end()
func t_folk_true() -> void: # what they say about the town, counted again
	await start(); var n := 0; for s: Array in Harbour.STAIRS.filter(func(s: Array) -> bool: return s[0] > -4.0 and s[1] < 4.0): n += roundi((s[3] - s[2]) / 0.75)
	T.ok(n == HarbourFolk.STAIRS and Friends._count(29) == "29", "%d steps from the water to the station" % n); var count := func(w: String) -> int: return Harbour.THINGS.filter(func(q: Array) -> bool: return q[0] == w).size()
	T.ok(Harbour.HOUSES.size() == 16 and count.call("stall") == 3 and count.call("sailboat") == 3 and count.call("buoy") == 2 and Harbour.POOLS.size() == 3 and count.call("bottle") == 1 and count.call("hut") == 6, "houses, stalls, boats, pools"); T.ok(pl.things.life.pod.size() == 3 and pl.things.life.all.filter(func(a: Animal) -> bool: return a is Crab).size() == 4, "three dolphins, four crabs")
	T.ok(Harbour.THINGS.filter(func(q: Array) -> bool: return q[0] == "bench" and q[2].z < 2.0 and q[2].z > 0.0).size() == 2, "two benches by the water"); var long := ""; var bad := []
	for id: String in f.all: for h: float in [3.0, 9.0, 14.0, 20.0]:
		clock(h); f._put(id, f._now(id)); var l: Array = f._talks(id, G.player); if l.size() < 4: bad.append("%s at %d: only %d" % [id, h, l.size()])
		for q: Array in l: for s: String in q.slice(1): if s.length() > 92 or s == "" or "{" in s or "%" in s: bad.append(s)
		for s: String in [HarbourFolk.FIRST[id], f._greeting(id)]: if s.length() > 92: bad.append(s)
	T.ok(bad.is_empty(), "every sentence is finished and short %s" % [bad]); G.fish.seen = {"herring": {"by": "You", "day": 1, "n": 2, "cm": 24.0, "cm_by": "You", "art": 0}}; var t: Array = f._talks("marit", G.player); var met: Array = t.filter(func(q: Array) -> bool: return q[0] == "met"); T.ok(met.size() == 1 and "one kind of fish" in met[0][1], "%s" % [met]); print("    ", t.filter(func(q: Array) -> bool: return q[0] == "top")); G.fish.seen = {}; await end()
func t_folk_train() -> void: # one to four of you get off, and somebody is there
	for n in [1, 2, 3, 4]:
		await start(n); clock([10.0, 15.0, 23.0, 12.0][n - 1]); await T.sim(0.6); G.line.act = "go"; G.line.at = 0; f._meet_train(0.5); f._rounds(); T.ok(f._host != "", "the whistle, and %s goes up" % f._host); var was := f._host; G.line.act = "wait"; var said := Said.lines.size()
		for p in G.players: G.places.arrive(p, Harbour.spots().arrival)
		await T.sim(1.2); var o: Node3D = f.all[was]; T.ok(o.visible and G.players.all(func(p: Player) -> bool: return p.position.distance_to(o.position) < 9.0), "there they stand"); var l: Array = Said.lines.slice(said).filter(func(q: Array) -> bool: return q[0] == o.kname); T.ok(l.size() == 1 and (n == 1 or Friends._cap(Friends._count(n)) in l[0][1]), "%s" % [l]); T.ok(G.players.all(func(p: Player) -> bool: return pl.open(p.position.x, p.position.z)), "nobody is pushed off the platform")
		G.line.act = "wait"; await end()
# ---------------------------------------------------------------- harbour_play.gd
func push(p: Player, what: String, down: bool) -> void:
	if down: Input.action_press(p.act(what), 1.0)
	else: Input.action_release(p.act(what))
func fine(p: Player) -> bool: return p.mode == "free" and pl.open(p.position.x, p.position.z) and absf(p.position.y - pl.ground(p.position.x, p.position.z)) < 0.15 and pl.push_out(p.position, 0.27).distance_to(p.position) < 0.05
func press(p: Player) -> Array: # what the game itself would offer here, pressed
	G.be(p); var o: Array = G.main.options(); if o.size() > 2: o[2].call()
	G.home(); return o
func t_play_alone() -> void:
	await start(); var p := G.player; var h: HarbourPlay = pl.things.play; var S: Dictionary = Harbour.spots(); G.places.arrive(p, S.arrival); var fov := p.cam.fov; f.set_process(false)
	stand(p, pl.O + (S["swing 0"][0] as Vector3)); await T.sim(0.1); var o := press(p); T.ok(o.size() > 2 and o[1] == "Swing" and HarbourPlay.on(p), "%s" % [o.slice(0, 2)]); var high := 0.0; var out := 0.0; push(p, "up", true); for i in 90: await T.sim(0.1); high = maxf(high, absf(h.swing[0][0])); out = maxf(out, p.position.y - pl.O.y - Harbour.ground(45.0, 20.0))
	push(p, "up", false); T.ok(high > 0.75 and high < 1.1 and p.mode == "sit", "as high as %.2f radians, and %.1f m over the sand" % [high, out]); while h.swing[0][1] < 1.2 or absf(h.swing[0][0]) > 0.3: await T.sim(1.0 / 60.0)
	push(p, "jump", true); await T.sim(0.05); push(p, "jump", false); var at := p.position; await T.sim(1.6); T.ok(fine(p) and p.position.distance_to(at) > 0.8, "jumping off in the middle: %.1f m, and on both feet" % p.position.distance_to(at)); await T.sim(9.0); T.ok(not h._held.has("swing0"), "the swing comes to rest by itself")
	stand(p, pl.O + (S["seesaw 0"][0] as Vector3)); await T.sim(0.1); o = press(p); T.ok(o[1] == "Sit on the seesaw", "%s" % [o.slice(0, 2)]); var lo := 9.0; var hi := -9.0; push(p, "up", true); for i in 50: await T.sim(0.1); lo = minf(lo, p.position.y); hi = maxf(hi, p.position.y)
	push(p, "up", false); T.ok(hi - lo > 0.45, "alone it goes up as well (%.2f m)" % (hi - lo)); push(p, "jump", true); await T.sim(0.05); push(p, "jump", false); await T.sim(0.4); T.ok(fine(p), "and off, next to it")
	stand(p, pl.O + (S["slide up"][0] as Vector3)); await T.sim(0.1); o = press(p); T.ok(o[1] == "Climb up and slide", "%s" % [o.slice(0, 2)]); await T.sim(1.4); var up := p.position.y; await T.sim(2.0); T.ok(up - p.position.y > 1.3 and fine(p) and not HarbourPlay.on(p), "up %.1f m, and down again" % (up - p.position.y))
	for i in 3:
		stand(p, pl.O + (S["telescope %d" % i][0] as Vector3)); await T.sim(0.1); o = press(p); await T.sim(0.3); T.ok(o[1] == "Look through the telescope" and absf(p.cam.fov - HarbourPlay.ZOOM) < 0.1, "a telescope: %.0f degrees" % p.cam.fov); var ray := pl.O + Vector3(0, 0, 0); ray = p.cam.global_position; var clear := 0
		for k in range(1, 40): var q := ray - p.cam.global_basis.z * k * 0.5; if pl.touch(q, 0.02).is_empty() and pl.ground(q.x, q.z) < q.y: clear += 1
		T.ok(clear > 36, "nothing in front of it"); await T.sim(0.8); push(p, "jump", true); await T.sim(0.05); push(p, "jump", false); await T.sim(0.5); T.ok(fine(p) and p.cam.fov > 40.0, "and the world is its own size again")
	var sat := 0
	for q: Array in Harbour.THINGS:
		if q[0] != "bench": continue
		stand(p, pl.O + Harbour.thing(q) * Vector3(0.3, 0, 0.75)); await T.sim(0.06); G.be(p); o = G.main.options(); G.home(); var ok: bool = o.size() > 2 and o[1] in ["Sit down", "Sit on the bench"]      # those on the platform belong to the line: there you can doze off until the train comes
		if ok: o[2].call(); await T.sim(0.1); p.stand_up(); await T.sim(0.15)
		sat += int(ok and fine(p)); if not ok or not fine(p): print("    bench at %s: %s, then at %s" % [Harbour.thing(q).origin, o.slice(0, 2), p.position - pl.O])
	var benches := Harbour.THINGS.filter(func(q: Array) -> bool: return q[0] == "bench").size(); T.ok(sat == benches, "%d of %d benches: down and up again" % [sat, benches]); T.ok(p.cam.fov >= fov - 8.0, "nothing is left behind"); await end()
func t_play_four() -> void:
	await start(4); var P := G.players; var h: HarbourPlay = pl.things.play; var S: Dictionary = Harbour.spots(); for p in P: G.places.arrive(p, S.arrival)
	f.set_process(false); for i in 2: stand(P[i], pl.O + (S["swing %d" % i][0] as Vector3)); await T.sim(0.1); press(P[i])
	stand(P[2], pl.O + (S["swing 0"][0] as Vector3)); await T.sim(0.1); G.be(P[2]); var o := HarbourPlay.offer(pl, P[2]); G.home(); T.ok(h.of.size() == 2 and (o.is_empty() or o[1] != "Swing"), "two swings, two children; the third one waits")
	for i in 2: stand(P[i + 2], pl.O + (S["seesaw %d" % i][0] as Vector3)); await T.sim(0.1); press(P[i + 2])
	T.ok(h.of.size() == 4, "and the others take the seesaw"); var hi := [-9.0, -9.0]; for i in 4: push(P[i], "up", true)
	for k in 60: await T.sim(0.1); for i in 2: hi[i] = maxf(hi[i], P[i + 2].position.y)
	for i in 4: push(P[i], "up", false)
	T.ok(hi[0] - Harbour.ground(43.8, 23.7) - pl.O.y > 0.45 and hi[1] - Harbour.ground(46.6, 23.7) - pl.O.y > 0.45, "up and down, both of them (%.2f, %.2f)" % [hi[0] - Harbour.ground(43.8, 23.7), hi[1] - Harbour.ground(46.6, 23.7)]); G.party.leave(P[3]); await T.sim(0.3); T.ok(h.of.size() == 3, "one goes home in the middle of it"); G.places.home(); await T.sim(0.4); T.ok(h.of.is_empty() and G.players.all(func(p: Player) -> bool: return p.mode == "free" and not Places.there(p)), "and now everybody"); await end()

## Pictures
func s_town_folk() -> void: # everybody side by side, on the quay
	await start(); clock(10.0); G.places.arrive(G.player, [Harbour.at(0.0, 42.0), 0.0]); f.set_process(false); var i := 0
	for id: String in f.all: var o: Node3D = f.all[id]; o.set_process(false); o.set_physics_process(false); f._put(id, "run"); var q := Harbour.at(-2.0 + i * 1.0, 3.6); o.position = pl.O + q; o.rotation.y = PI; o.set("yaw", PI); o.visible = true; o.reset_physics_interpolation(); i += 1
	if f.all.nils is Kid: f.all.nils.step(0.016)
	G.world.air = {"name": "", "flakes": 0.0, "swell": 0.0, "cloud": 0.0, "blue": 0.35, "wind": 0.0, "mist": 0.05, "near": 90.0, "far": 620.0, "big": 1.0, "warm": 1.0}; G.main.photo = true; G.ui.hud.visible = false; G.main.state = "x"; await T.frames(3); G.cam.attributes = null; G.cam.fov = 42.0; G.cam.global_transform = Transform3D(Basis(), pl.O + Vector3(0.0, 2.35, 8.1)).looking_at(pl.O + Vector3(0.0, 1.85, 3.6)); await T.frames(8)
func s_town_host() -> void: # the first thing you see
	await start(); clock(15.0); await T.sim(0.6); G.line.act = "go"; G.line.at = 0; f._meet_train(0.5); f._rounds(); G.line.act = "wait"; var p := G.player; G.places.arrive(p, [Harbour.at(0.2, 52.0), 0.0]); p.cam_yaw = -0.35; await T.sim(1.6); await T.frames(4)
func s_town_swing() -> void: await start(); clock(14.0); f.set_process(false); var p := G.player; G.places.arrive(p, Harbour.spots().arrival); stand(p, pl.O + (Harbour.spots()["swing 0"][0] as Vector3)); await T.sim(0.1); press(p); pl.things.play.swing[0] = [-0.2, 2.6]; await T.sim(0.35); G.main.photo = true; G.ui.hud.visible = false; G.main.state = "x"; await T.frames(2); var c := pl.O + Harbour.at(45.5, 19.9); G.cam.attributes = null; G.cam.fov = 50.0; G.cam.global_transform = Transform3D(Basis(), c + Vector3(-4.2, 1.9, 4.0)).looking_at(c + Vector3(0.2, 1.2, 0.2)); await T.frames(4)
