extends RefCounted
## The railway to the sea: station.gd, train.gd, carriage.gd, line.gd, and the way outside the windows
## groups: tr_sums,tr_truth,tr_solid tr_turn tr_platform tr_look tr_alone tr_doze tr_four tr_oneway tr_join tr_ends tr_save tr_closed tr_smooth tr_town1 tr_town2 tr_town4
## not on windows: tr_truth
var T: Node

func start(n := 1) -> void: # without a place at the other end, unless the check brings one: see seaside() and town()
	T.fresh(); T._hands(); G.places.home(); G.places._put_away(); G.places.maps.erase("harbour"); G.line.home(); G.line.rides = 0; G.line.sold = 0; await T.crew(n); T.play(); G.main.using_pad = false
	for i in G.players.size(): at(G.players[i], 2.0 + i * 1.2, -7.0 - 2.4)
	var t0 := Time.get_ticks_msec(); while not (G.line.train.whole and G.line.cab.whole() and not Line.still()): await T.frames(1)
	if Time.get_ticks_msec() - t0 > 300: print("    everything was modelled after another %d ms" % (Time.get_ticks_msec() - t0))
	await T.sim(0.2)
func end() -> void: G.places.maps.harbour = Harbour; G.line.home(); G.places.home(); G.places._put_away(); G.places.been = {}; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
## Somewhere near the station, in its own metres.
func at(p: Player, x: float, z: float, yaw := PI) -> void: p.mode = "free"; p.vel = Vector3.ZERO; p.position = G.world.at(Station.AT.x + x, Station.AT.z + z); p.yaw = yaw; p.cam_yaw = yaw; p.reset_physics_interpolation()
func says(p: Player) -> Array: var o: Array = []; G.turn(p, func() -> void: o.assign(G.main.options())); return o
func does(p: Player, second := false) -> void: var o := says(p); G.turn(p, o[5 if second else 2])
func aboard(p: Player) -> bool: return Carriage.here(p)
func get_in(p: Player) -> void: at(p, Train.DOORS[1], -2.5); await T.sim(0.1); does(p); await T.sim(1.0)
## Time flies, until `what` is so or `most` seconds are over.
func until(what: Callable, most: float) -> float:
	var s := 0.0; while s < most and not what.call(): await T.sim(0.25); s += 0.25
	return s

## A seaside to arrive at, with a platform of its own: as little as a place can be.
class Seaside:
	static func ground(x: float, z: float) -> float: var r := Station.rise(x, z - 20.0); return 0.25 + r if r > -50.0 else 0.0
	static func walkable(x: float, z: float) -> bool: return absf(x) < 40.0 and absf(z) < 40.0
	static func solids() -> Array: return Station.solids().map(func(q: Array) -> Array: return ["box", q[0], q[1] + 20.0, q[2], q[3], 0.0, 0.25 + q[4]])
	static func lamps() -> Array: return []
	static func parts() -> Array: return []
	static func stop() -> Array: return [Vector3(-6.2, 1.0, 16.4), 0.0, Transform3D(Basis(), Vector3(0, 0.25, 20.0)), "SEASIDE"]
## The same, but the rails end there.
class Terminus extends Seaside:
	static func stop() -> Array: return Seaside.stop() + [{"end": true}]
func seaside() -> void: G.places._put_away(); G.places.maps.harbour = Seaside
func sit(p: Player, i: int) -> void: G.line.cab.use(p, i); p.cozy = 1.0
func away(p: Player) -> bool: return Places.there(p)
func out_here(p: Player) -> bool: return not Places.there(p) and not House.here(p)

# ---------------------------------------------------------------- numbers that stand in two places, and words that have to be true
func number(src: String, n: String) -> float: var at_ := src.find(n + " = "); return src.substr(at_ + n.length() + 3, 12).to_float() if at_ >= 0 else NAN
func t_tr_sums() -> void:
	var sh := FileAccess.get_file_as_string("res://shaders/ride.gdshader"); T.ok(number(sh, "SEA") == Line.SEA and number(sh, "TUN0") == Line.TUN0 and number(sh, "TUN1") == Line.TUN1, "the picture and the line agree how far it is, and where the tunnel lies"); T.ok("%.1f" % Line.GALLERY[0] in sh and "s + 50.0, -16.0 - s" in sh, "and about the small ones")
	var rt := FileAccess.get_file_as_string("res://shaders/rt.gdshaderinc"); T.ok("vec3(53.5, 0.0, 54.25)" in rt and Carriage.O == Vector3(53.5, 0.0, 54.25) and CarriageBuild.AT == [-4.1, 0.0, 4.1] and "p.z > 50.75 && p.x > 43.25 && p.x < 60.75 && p.z < 57.75" in rt and Carriage.CARVE.position.x == 43.25 and Carriage.CARVE.end.x == 60.75 and Carriage.CARVE.end.z == 57.75, "the light knows where the carriage is"); T.ok("[43.25, -2.0, 50.75], [60.75, 4.75, 57.75]" in FileAccess.get_file_as_string("res://tools/make_grid.py"), "and so does the bake")
	var was := -1.0; var good := true; for i in 751: var m := Line.metres(i * 0.1); good = good and m >= was and absf((Line.metres(i * 0.1 + 0.05) - Line.metres(i * 0.1 - 0.05)) / 0.1 - Line.speed(i * 0.1)) < 0.12; was = m
	T.ok(good and absf(Line.metres(0.0)) < 0.001 and absf(Line.metres(Line.RIDE) - Line.SEA) < 0.01, "gently off, gently in, and %.0f km/h between" % (Line.TOP * 3.6)); T.ok(Station.CLOCK.y > 0.0 and Train.DOORS.all(func(x: float) -> bool: return absf(x) < Station.LONG - 0.5), "both doors open onto the platform (%s)" % [Train.DOORS]); T.ok(Train.NOSE + Train.TAIL > Station.WEST + 1.0 and Train.NOSE < Station.EAST - 1.0, "and all of the train fits between the tunnels"); T.ok(Line.HOLD < Line.TUN1 - 20.0 - Line.LAMP and Line.HOLD > Line.TUN0 + 20.0, "where it waits it is dark all round")
	var L := G.line; T.ok(L.darkness(740.0) > 0.99 and L.darkness(Line.SEA * 2.0 - 740.0) > 0.99 and L.darkness(0.0) == 0.0 and L.darkness(300.0) == 0.0 and L.darkness(46.0) > 0.9 and L.darkness(Line.SEA * 2.0 - 30.0) > 0.9, "dark in the tunnels, on the way there and back"); var hours := [[0.0, 9.0], [0.90, 6.75], [0.36, 17.0], [0.64, 23.0], [0.78, 4.0]]; var w := G.world; var tod := w.tod; var right := true; for q: Array in hours: w.tod = q[0]; right = right and absf(Station.hour() - q[1]) < 0.02
	w.tod = tod; T.ok(right, "the clock goes by the sun")
func t_tr_truth() -> void:
	await start(2); var sh := FileAccess.get_file_as_string("res://shaders/ride.gdshader"); var L := G.line; var P := G.players; var say := func(s: String) -> bool: return Line.SIGHTS.any(func(q: Array) -> bool: return s in q[3])
	T.ok(say.call("Twelve arches") and int((number(sh, "GAP1") - number(sh, "GAP0")) / 13.0) == 12 and "mod(q - GAP0, 13.0)" in sh, "twelve arches, counted"); T.ok(say.call("Two hundred metres") and Line.TUN1 - Line.TUN0 == 200.0 and Line.LAMP == 16.0 and "mod(p.x + 8.0, 16.0)" in sh, "two hundred metres, a lamp every sixteen"); T.ok("vec2(262.0, -11.5)" in sh, "a deer on the left"); var tun := Line.SIGHTS.filter(func(q: Array) -> bool: return "Look to the left" in q[3])[0] as Array; T.ok(tun[2] < Line.TUN1 and tun[1] > Line.TUN0, "said just before it gets light")
	L.cab.use(P[0], 0); await T.sim(0.2); var a := L.truths(P[0]); T.ok(a.any(func(s: String) -> bool: return "There are 2 of us" in s), "one of you and one tortoise: %s" % [a]); T.ok(not a.any(func(s: String) -> bool: return "Dogs" in s or "every one of them" in s or "cocoa" in s or "behind us" in s), "nothing that is not so yet"); L.rides = 1; P[0].mug = 20.0; L._beside(G.dog, P[0]); a = L.truths(P[0]); T.ok(a.any(func(s: String) -> bool: return "Dogs travel free" in s) and a.any(func(s: String) -> bool: return "1 time so far" in s) and a.any(func(s: String) -> bool: return "cocoa is hot" in s), "and what is, as soon as it is so")
	under_way(200.0, true); await T.sim(0.2); a = L.truths(P[0]); T.ok(a.any(func(s: String) -> bool: return "sea is behind us" in s) and not a.any(func(s: String) -> bool: return "look to the left" in s), "on the way home"); var r := Station.rows(L); T.ok(r.any(func(q: Array) -> bool: return q[0] == "So far" and q[1] == "1 journey. All of them arrived.") and absf(Line.RIDE - 75.0) < 0.01, "the timetable: %s" % [r.map(func(q: Array) -> String: return q[0] + ": " + q[1])]); L.rides = 0; T.ok(not Station.rows(L).any(func(q: Array) -> bool: return q[0] == "So far"), "no journeys, nothing said about them"); await end()

func t_tr_turn() -> void: # out of a terminus there is only one way
	await start(); var L := G.line; var p := G.player; G.places.maps.harbour = Terminus; var sh := FileAccess.get_file_as_string("res://shaders/ride.gdshader"); T.ok(number(sh, "HILL0") == Line.HILL0 and number(sh, "HILL1") == Line.HILL1, "a small tunnel behind the harbour, in both"); T.ok(fmod(Line.SEA * 2.0 - Line.TURN * 2.0, Line.LAMP) == 0.0 and L.darkness(Line.TURN) > 0.99, "where it turns round, every lamp and every brick is where it was"); L.at = 1; var good := L.where(0.0).is_equal_approx(Vector2(Line.SEA, 0.0)) and L.where(Line.HOME).is_equal_approx(Vector2(Line.SEA * 2.0, 0.0)); var back := 0.0; var jump := 0
	for i in int(Line.HOME * 10.0):
		var a := L.where(i * 0.1); var b := L.where(i * 0.1 + 0.1); back = minf(back, a.y)
		if absf(b.x - a.x) > 2.1: jump += 1; good = good and absf(a.y) < 0.01 and absf(b.y) < 0.01 and absf(Line.folded(a.x) - Line.folded(b.x)) < 0.01
		else: good = good and absf((b.x - a.x) / 0.1 - (a.y + b.y) * 0.5) < 0.15 and absf(b.y - a.y) < 0.5
	T.ok(good and jump == 1 and back < -15.0, "backwards to the tunnel, a rest, and forwards: %.1f seconds" % Line.HOME); T.ok("%d back" % roundi(Line.HOME) in L.journey() and "%d seconds there" % roundi(Line.RIDE) in L.journey(), L.journey()); L.at = 0
	L.at = 1; L.along = Line.SEA; await get_in_far(p); T.ok(aboard(p) and L.at == 1, "in, at the far end"); sit(p, 0); L.tell(p); await until(func() -> bool: return L.act == "go", 20.0); var g := L.train.gone; var x := L.train.position.x; await T.sim(4.0); L.train.step(0.0, L.v, true); T.ok(L.v < -0.5 and L.train.gone < g - 1.0 and L.train.position.x < x - 1.0 and absf(angle_difference(L.train._wheels[0].rotation.z, -L.train.gone / Train.R)) < 0.1, "the wheels go back with it (%.1f m, %.1f m a second)" % [L.train.gone - g, L.v]); T.ok(L.truths(p).any(func(q: String) -> bool: return "backwards" in q) and not L.truths(p).any(func(q: String) -> bool: return "ring" in q), "and Punch says so")
	var s := await until(func() -> bool: return L.act == "wait", 110.0); T.ok(L.at == 0 and absf(s + 4.0 - Line.HOME) < 1.5 and L.train.position.x > Station.AT.x and aboard(p), "home after %.1f seconds, engine first" % (s + 4.0)); await end()
## In at the other end: somebody has to be there first.
func get_in_far(p: Player) -> void:
	G.line._call_far(); await ready_far(); G.line.land(p, 1); await T.sim(0.2); p.position = G.line.far.to_global(Vector3(Train.DOORS[1], 0.0, -2.4)); p.position.y = G.world.ground(p.position.x, p.position.z); await T.sim(0.1); does(p); await T.sim(1.0)
func ready_far() -> void: var t0 := Time.get_ticks_msec(); while not (G.line.ready_(1) and G.line.far != null and not Line.still()) and Time.get_ticks_msec() - t0 < 400000: await T.frames(1); G.line._call_far()

# ---------------------------------------------------------------- the platform
func hold(p: Player, a: String, secs: float) -> void: Input.action_press(p.act(a), 1.0); await T.sim(secs); Input.action_release(p.act(a))
func t_tr_platform() -> void:
	await start(); var p := G.player; var L := G.line; var st := L.hollow; G.dog.home = true
	p.position = G.world.at(Station.AT.x + 6.7, Station.AT.z - 11.0); p.cam_yaw = PI; await hold(p, "up", 2.2); var q := st.to_local(p.position); T.ok(q.z > -6.0 and absf(q.y - Station.HIGH) < 0.02, "up the steps and onto the boards (%s)" % q)
	p.position = G.world.at(Station.AT.x + 9.3, Station.AT.z - 11.0); p.cam_yaw = PI; await hold(p, "up", 2.2); q = st.to_local(p.position); T.ok(q.y < 0.3 and q.z < -6.0, "but not up where there are none (%s)" % q); at(p, 9.3, -4.0, -PI / 2); await hold(p, "up", 0.8); q = st.to_local(p.position); T.ok(q.x > 9.5 and q.y < 0.3 and p.grounded, "you can hop down at the end (%s)" % q)
	at(p, Station.BELL.x + 0.2, -3.6); await T.sim(0.1); T.ok(says(p)[1] == "Ring the bell", "%s" % says(p)[1]); does(p); T.ok(st.swing > 0.5 and not L.called[0], "ding. It is here already"); at(p, Station.BOARD.x, -4.9); await T.sim(0.1); T.ok(says(p)[1] == "Read the timetable", "%s" % says(p)[1]); does(p); await T.frames(3); T.ok(G.ui._menu_name == "timetable" and G.main.state == "pause", "a page"); G.ui.back(); await T.frames(2); T.ok(G.main.state == "play", "and away")
	at(p, Station.SEAT[0].x, Station.SEAT[0].z + 0.6); await T.sim(0.1); T.ok(says(p)[1] == "Sit on the bench", "%s" % says(p)[1]); does(p); await T.sim(1.0); T.ok(p.mode == "sit" and says(p)[1] == "Doze off until the sea", "%s" % [says(p)]); p.stand_up(); await T.sim(0.5); q = st.to_local(p.position); T.ok(p.mode == "free" and absf(q.y - Station.HIGH) < 0.05 and q.z > -5.3, "up again, on the boards (%s)" % q)
	at(p, Train.NOSE - 4.9, -1.7); p.position.y = Station.AT.y; await T.sim(0.1); T.ok(says(p).size() > 1 and says(p)[1] == "Say hello to Ember", "%s" % [says(p)]); does(p); T.ok(G.ui.bubbles.has(L.train.driver), "somebody is driving"); await T.sim(0.2)
	# the train comes in, and you are in the way
	L.at = 1; L.act = "go"; L.t = Line.RIDE - 9.0; await T.sim(0.1); at(p, -4.0, 0.0); var s := 0.0; while L.act == "go" and s < 20.0: p.position.z = lerpf(p.position.z, Station.AT.z, 0.5) if s < 6.0 else p.position.z; await T.sim(0.1); s += 0.1
	q = st.to_local(p.position); T.ok(L.act == "wait" and absf(q.z) > 1.4 and q.y > -0.9 and p.stun <= 0.0 and p.plop <= 0.0, "set down beside the rails, unharmed (%s)" % q); await end()
func t_tr_look() -> void:
	await start(); var p := G.player; var L := G.line; await get_in(p); var bad := []; for i in L.cab.seats.size():
		L.cab.use(p, i); await T.sim(0.1); if p.position.distance_to(Carriage.O + L.cab.seats[i][0]) > 0.3: bad.append("%d moved" % i)
		if p.mode == "sit": L.cab.rise(p)
		else: p.stand_up()
		await T.sim(0.1); var q := p.position - Carriage.O; var r := Carriage.push_out(p.position, 0.25); if p.mode != "free" or r.distance_to(p.position) > 0.05 or absf(q.z) > 0.65 or absf(q.y) > 0.02: bad.append("%d up at %s" % [i, q])
	T.ok(bad.is_empty(), "%d seats, in and out of each %s" % [L.cab.seats.size(), bad]); p.position = C(4.6, 0, 0.0); p._swing = 0.0; p.cam_yaw = PI / 2; await hold(p, "up", 6.0); var q := p.position - Carriage.O; T.ok(q.x < -7.5 and q.x > CarriageBuild.END and absf(q.z) < 1.4, "down the whole carriage, through the door, and out onto the little platform (%s)" % q); await hold(p, "up", 0.5); T.ok(p.position.x - Carriage.O.x > CarriageBuild.END + 0.2, "no further than the railing"); T.ok(aboard(p), "still aboard")
	var was := 0; for i in 60: # wherever you walk and look, the camera stays inside
		p.position = Carriage.push_out(C(randf_range(-8.0, 6.3), 0, randf_range(-1.8, 1.8)), 0.27); p.cam_yaw = randf() * TAU; p.cam_pitch = randf_range(-0.9, 0.5); p._focus = Vector3.ZERO; await T.frames(3); var c := p.cam.global_position - Carriage.O; if c.y < 0.0 or c.y > 4.4 or absf(c.z) > 3.3 or c.x > 6.5 or c.x < -10.2 or c.x > -6.3 and (absf(c.z) > 1.9 or c.y > 2.9): was += 1; print("      ", p.position - Carriage.O, " ", c)
	T.ok(was == 0, "the camera never leaves the train (%d times)" % was); sit(p, 16); under_way(950.0); await T.sim(0.8); T.ok(says(p)[1] == "Look out of the window", "%s" % [says(p)]); does(p); await T.sim(1.5); var e := p.cam.global_position - Carriage.O; T.ok(e.z < -1.2 and G.fwd(p.cam.global_rotation.y).z < -0.5, "your nose at the window, and the sea in front of you (%s)" % e); T.ok(says(p)[1] == "Lean back" and says(p)[4] == "Doze off until the sea", "%s" % [says(p)]); does(p); await T.sim(1.5); T.ok((p.cam.global_position - Carriage.O).z > -0.9 and p.mode == "sit", "and back"); does(p); p.stand_up(); await T.sim(0.3); T.ok(L.cab.gaze.is_empty() and p.mode == "free", "whoever gets up has stopped looking"); await end()

func t_tr_alone() -> void:
	await start(); var p := G.player; var L := G.line; T.ok(L.act == "wait" and L.at == 0 and L.train.visible, "it stands there"); at(p, Train.DOORS[1], -2.5); await T.sim(0.1); T.ok(says(p).size() > 1 and says(p)[1] == "Get in", "%s" % [says(p).slice(0, 2)])
	does(p); await T.sim(1.0); T.ok(aboard(p) and L.aboard().size() == 1, "inside (%s)" % (p.position - Carriage.O)); T.ok(absf(p.position.y) < 0.01 and p.mode == "free", "on its floor"); print("      ", says(p).slice(0, 5)); await T.sim(2.0); T.ok(L.act == "wait", "it does not run off")
	var i := L.cab.seat(p); print("      seat ", i)
	p.position = Carriage.O + Vector3(-4.6, 0, -0.3); await T.sim(0.1); print("      ", says(p).slice(0, 5)); does(p); await T.sim(0.8); T.ok(p.mode == "sit", "sitting"); print("      ", says(p).slice(0, 5)); does(p); var s := await until(func() -> bool: return L.act == "go", 5.0); T.ok(L.act == "go", "off we go (%.1f s)" % s)
	s = await until(func() -> bool: return L.act == "wait", 120.0); T.ok(L.at == 1 and absf(s - Line.RIDE) < 2.0, "there, after %.1f seconds" % s); T.ok(aboard(p) and p.mode == "sit", "still in your seat"); print("      ", says(p).slice(0, 5)); does(p); await T.sim(1.0); T.ok(not aboard(p) and p.position.distance_to(Station.AT) < 12.0, "and out (%s)" % p.position); await end()

# ---------------------------------------------------------------- eyes shut
func t_tr_doze() -> void:
	await start(); var p := G.player; var L := G.line; await get_in(p); sit(p, 0); under_way(60.0); await T.sim(0.2); L._begun = 0.0; L.doze(p); await T.sim(1.5); T.ok(L.dozing(p) and aboard(p) and L._dark[p].r.color.a > 0.99, "it stays dark while the other end is not ready"); T.ok(says(p).is_empty(), "no buttons in your sleep"); var s := await until(func() -> bool: return not L.dozing(p), 10.0); T.ok(out_here(p) and p.mode == "free" and p.position.distance_to(Station.AT) < 12.0, "then you are there (%.1f s)" % s); s = await until(func() -> bool: return L.act == "wait", 40.0); T.ok(L.at == 1 and s < 20.0, "and the train comes in behind you, empty (%.1f s)" % s)
	seaside(); L.home(); at(p, Station.SEAT[1].x, Station.SEAT[1].z + 0.6); await T.sim(0.1); does(p); await T.sim(1.0); does(p); s = await until(func() -> bool: return away(p), 20.0); T.ok(away(p) and absf(p.position.y - 1.0) < 0.05, "from the bench to the seaside (%.1f s, %s)" % [s, p.position - Places.AT]); await until(func() -> bool: return not L.dozing(p), 5.0); T.ok(L.act == "wait" and L.at == 0 and L._dark.is_empty(), "the train never moved"); T.ok(L.far != null and L.stand(1) == L.far, "there is a platform here as well")
	p.position = L.far.to_global(Station.SEAT[0] + Vector3(0, 0, 0.6)); await T.sim(0.1); T.ok(says(p).size() > 1 and says(p)[1] == "Sit on the bench", "%s" % [says(p)]); does(p); await T.sim(1.0); T.ok(says(p)[1] == "Doze off until Mitten Hollow", "%s" % [says(p)]); does(p); await until(func() -> bool: return not away(p), 20.0); T.ok(out_here(p), "and home the same way"); await end()
func t_tr_four() -> void: # two ride, one sleeps, one stays
	await start(4); var P := G.players; var L := G.line; seaside(); for i in 3: await get_in(P[i])
	T.ok(L.aboard().size() == 3 and not aboard(P[3]), "three get in"); for i in 3: for j in i: if P[i].position.distance_to(P[j].position) < 0.3: T.ok(false, "%d stands in %d" % [i, j])
	sit(P[0], 0); sit(P[1], 1); sit(P[2], 16); at(P[3], -2.0, -4.0); L.tell(P[0]); var s := await until(func() -> bool: return L.act == "go", 20.0); T.ok(s > Line.LATE - 1.0 and s < Line.LATE + 4.0, "it waits for the one on the platform, but not for ever (%.1f s)" % s); T.ok(L.train._guests.filter(func(n: Node3D) -> bool: return n.visible).size() == 3, "three heads at the windows"); await T.sim(6.0); L.doze(P[2]); s = await until(func() -> bool: return away(P[2]), 20.0); T.ok(away(P[2]) and aboard(P[0]) and aboard(P[1]) and out_here(P[3]) and L.act == "go", "one is there, two are on the way, one is at home"); await T.sim(1.0)
	s = await until(func() -> bool: return L.act == "wait", 90.0); T.ok(L.at == 1 and aboard(P[0]) and aboard(P[1]), "the other two saw all of it"); await T.sim(Line.WAIT + 6.0); T.ok(L.act == "wait", "nobody is hurried out of their seat"); L.off(P[0]); L.off(P[1]); await T.sim(1.2); T.ok(away(P[0]) and away(P[1]) and P[0].position.distance_to(P[1].position) > 0.4, "off they get"); T.ok(L.sold == 2, "two tickets stamped; whoever sleeps needs none (%d)" % L.sold); await end()
func t_tr_oneway() -> void: # one goes, one stays, and then the other way round
	await start(2); var P := G.players; var L := G.line; seaside(); await get_in(P[0]); at(P[1], 2.0, -14.0); sit(P[0], 0); L.tell(P[0]); await until(func() -> bool: return L.act == "go", 20.0); await T.sim(13.0); T.ok(not L.train.visible, "gone into the tunnel"); at(P[1], Station.BELL.x + 0.2, -3.6); await T.sim(0.1); T.ok(says(P[1])[1] == "Ring for the train", "%s" % says(P[1])[1]); does(P[1]); T.ok(L.called[0], "it will remember"); await until(func() -> bool: return L.act == "wait", 90.0); T.ok(L.at == 1, "the sea first"); L.off(P[0]); await T.sim(1.2); T.ok(away(P[0]), "one is off")
	var s := await until(func() -> bool: return L.act == "wait" and L.at == 0, 60.0); T.ok(L.at == 0 and s < 30.0 and L.train.visible, "then it comes back for the other (%.0f s)" % s); await get_in(P[1]); sit(P[1], 4); L.tell(P[1]); await until(func() -> bool: return L.act == "go", 20.0); await T.sim(3.0); P[0].position = L.far.to_global(Station.BELL + Vector3(0.2, 0, -0.5)); await T.sim(0.1); T.ok(says(P[0])[1] == "Ring for the train", "%s" % [says(P[0])]); does(P[0]); await until(func() -> bool: return L.act == "wait", 90.0); T.ok(L.at == 1 and aboard(P[1]), "here comes the other one"); await T.sim(1.0); T.ok(says(P[1])[1] == "Get off: the sea", "%s" % [says(P[1])]); does(P[1]); await T.sim(1.0); P[0].position = L.far.to_global(Vector3(Train.DOORS[1], Station.HIGH, -2.5)); await T.sim(0.1); does(P[0]); await T.sim(1.0); T.ok(aboard(P[0]) and away(P[1]), "and they change places")
	L.tell(P[0]); await until(func() -> bool: return L.act == "go", 20.0); await until(func() -> bool: return L.act == "wait", 90.0); L.off(P[0]); await T.sim(1.0); T.ok(out_here(P[0]) and away(P[1]) and L.at == 0, "one at home, one by the sea, as it was, only the other way round"); P[1].position = L.far.to_global(Station.BELL + Vector3(0.2, 0, -0.5)); await T.sim(0.1); does(P[1]); s = await until(func() -> bool: return L.act == "wait" and L.at == 1, 60.0); T.ok(s < 30.0, "called from there, it comes (%.0f s)" % s); await end()

# ---------------------------------------------------------------- the real harbour, from end to end
func town() -> void: G.places.maps.harbour = Harbour
## Is somebody standing where nobody can stand: in something solid, off the edge, or in the train?
func stuck(k: Node3D) -> String:
	var at_ := k.position; if Places.there(k):
		var o: Vector3 = at_ - Places.AT; if G.world.push_out(at_, 0.2).distance_to(at_) > 0.06: return "in something at %s" % o
		if Harbour.room(o.x, o.z) < 0.15: return "off the edge at %s" % o
		if absf(at_.y - G.world.ground(at_.x, at_.z)) > 0.35: return "not on the ground at %s" % o
	if G.line.train.visible and not House.here(k): var q := G.line.train.to_local(at_); if q.x < 0.1 and q.x > Train.TAIL and absf(q.z) < 1.2 and q.y > -1.0 and q.y < 2.5: return "in the train at %s" % q
	return ""
func all_well(what: String) -> void:
	var bad := []; for k: Node3D in G.players + [G.dog] + G.pets.all: var w := stuck(k); if w != "": bad.append([k, w])
	T.ok(bad.is_empty(), "%s: nobody is stuck anywhere %s" % [what, bad])
## Watches the train for as long as `what` is not so: is anything of it drawn where it should not be?
func watch(what: Callable, most: float) -> Array:
	var s := 0.0; var low := INF; var high := -INF; while s < most and not what.call():
		await T.sim(0.1); s += 0.1; var t := G.line.train; if not t.visible or t.position.z < Places.FAR: continue
		for q: Array in t._units: if (q[2][0] as Node3D).visible: low = minf(low, maxf(t.position.x + q[1], t._cut.x)); high = maxf(high, minf(t.position.x + q[0], t._cut.y))
		for n: Node3D in t._guests + [t.driver]: if n.visible: low = minf(low, n.global_position.x); high = maxf(high, n.global_position.x)
	return [s, low, high]
func there_and_back(n: int) -> void:
	await start(n); town(); var L := G.line; var P := G.players; G.dog.home = false; G.dog.pal = P[0]; await get_in(P[0]); for i in range(1, n): await get_in(P[i])
	for i in n: sit(P[i], [0, 1, 16, 8][i])
	await ready_far(); var lamps := G.world.lamps.size(); T.ok(L.far != null and L.far.bare() and L.far.get_child_count() == 3 and lamps <= 128, "a bell, its arm and a timetable, and nothing else (%d things, %d lamps altogether)" % [L.far.get_child_count(), lamps]); L.tell(P[0]); await until(func() -> bool: return L.act == "go", 20.0)
	var w := await watch(func() -> bool: return L.act == "wait", 100.0); var mouth: float = Harbour.TRACK[0].x; T.ok(L.at == 1 and w[1] > mouth - 0.5 and w[2] < Harbour.TRACK[1].x - 0.9, "in it comes: drawn from %.2f to %.2f, between the mouth (%.0f) and the buffers (%.1f)" % [w[1], w[2], mouth, Harbour.TRACK[1].x - 0.85])
	for p in P: L.off(p)
	await T.sim(1.5); T.ok(P.all(away) and Places.there(G.dog), "everybody out, and the dog"); all_well("on the platform"); for i in n: for j in i: if P[i].position.distance_to(P[j].position) < 0.4: T.ok(false, "%d stands in %d" % [i, j])
	var p := P[0]; var far := L.far; var go := func(at_: Vector3) -> void: p.mode = "free"; p.position = far.to_global(at_); p.position.y = G.world.ground(p.position.x, p.position.z); await T.sim(0.15)
	await go.call(far.bell_at + Vector3(0.1, 0, -0.5)); T.ok(says(p).size() > 1 and says(p)[1] == "Ring the bell" and stuck(p) == "", "the bell: %s" % [says(p).slice(0, 2)]); does(p); T.ok(far.swing > 0.5, "ding"); await go.call(far.board_at + Vector3(0, 0, -0.6)); T.ok(says(p).size() > 1 and says(p)[1] == "Read the timetable" and stuck(p) == "", "the timetable: %s" % [says(p).slice(0, 2)]); await go.call(Vector3(Train.NOSE - 4.9, 0, -2.1)); T.ok(says(p).size() > 1 and says(p)[1] == "Say hello to Ember" and stuck(p) == "", "the driver: %s" % [says(p).slice(0, 2)])
	var seat: Vector3 = far.seats[2]; await go.call(seat + Vector3(0, 0, 0.55)); T.ok(far.seats.size() == 6 and says(p).size() > 1 and says(p)[1] == "Sit on the bench" and stuck(p) == "", "three benches: %s" % [says(p).slice(0, 2)]); does(p); await T.sim(1.0); T.ok(p.mode == "sit" and says(p)[1] == "Doze off until Mitten Hollow", "%s" % [says(p).slice(0, 2)]); p.stand_up(); await T.sim(0.4); all_well("up again")
	for q in P: q.mode = "free"; q.position = far.to_global(Vector3(Train.DOORS[1] + 0.2, 0, -2.4)); q.position.y = G.world.ground(q.position.x, q.position.z); await T.sim(0.1); T.ok(says(q).size() > 1 and says(q)[1] == "Get in", "%s" % [says(q).slice(0, 2)]); does(q); await T.sim(1.0)
	T.ok(P.all(aboard) and House.room(G.dog) == 2, "all in again"); for i in n: sit(P[i], [0, 1, 16, 8][i])
	L.tell(p); await until(func() -> bool: return L.act == "go", 20.0); var x := L.train.position.x; w = await watch(func() -> bool: return not L.train.visible or L.along > Line.SEA, 30.0); T.ok(w[1] > mouth - 0.5 and w[2] < Harbour.TRACK[1].x - 0.9 and L.train.position.x < x - 20.0, "out it goes, backwards, into the same tunnel: drawn from %.2f to %.2f" % [w[1], w[2]]); var s := await until(func() -> bool: return L.act == "wait", 100.0); T.ok(L.at == 0 and P.all(aboard), "home (%.0f s)" % (s + w[0]))
	for q in P: L.off(q)
	await T.sim(1.5); T.ok(P.all(out_here) and House.room(G.dog) == 0, "out"); all_well("back in the hollow"); await end()
func t_tr_town1() -> void: await there_and_back(1)
func t_tr_town4() -> void: await there_and_back(4)
func t_tr_town2() -> void: # one goes and the other is called for; a nap each way; everybody home at night
	await start(2); town(); var P := G.players; var L := G.line; at(P[0], Station.SEAT[1].x, Station.SEAT[1].z + 0.6); await T.sim(0.1); does(P[0]); await T.sim(1.0); does(P[0]); var t0 := Time.get_ticks_msec(); while not away(P[0]) and Time.get_ticks_msec() - t0 < 200000: await T.frames(1)
	await ready_far(); await T.sim(1.2); T.ok(away(P[0]) and out_here(P[1]) and L.at == 0, "asleep on the bench in the hollow, awake by the sea"); all_well("one here, one there"); P[0].mode = "free"; P[0].position = L.far.to_global(L.far.bell_at + Vector3(0.1, 0, -0.5)); P[0].position.y = G.world.ground(P[0].position.x, P[0].position.z); await T.sim(0.1); T.ok(says(P[0])[1] == "Ring for the train", "%s" % [says(P[0]).slice(0, 2)]); does(P[0]); var s := await until(func() -> bool: return L.act == "wait" and L.at == 1, 60.0); T.ok(L.at == 1 and L.train.visible and L.train.position.z > Places.FAR, "rung for, and here it is (%.0f s)" % s); all_well("it came in"); G.main._morning(); await T.sim(0.5); T.ok(P.all(out_here) and L.at == 0 and L.train.visible and L.train.position.z < 100.0, "and in the morning everybody is at home, the train as well"); await end()

# ---------------------------------------------------------------- coming and going in the middle of it all
func t_tr_join() -> void:
	await start(2); var L := G.line; await get_in(G.players[0]); await get_in(G.players[1]); var q := G.party.join(50); await T.sim(0.3); T.ok(q != null and aboard(q) and Carriage.push_out(q.position, 0.25).distance_to(q.position) < 0.06, "whoever joins stands in the carriage with you"); under_way(300.0); await T.sim(0.2); var r := G.party.join(51); await T.sim(0.3); T.ok(r != null and aboard(r), "also at sixty kilometres an hour"); T.ok(G.players.all(aboard), "all four")
	G.party.leave(G.players[3]); await T.sim(0.3); L.doze(G.players[2]); await T.sim(0.15); G.party.leave(G.players[2]); await T.sim(0.5); T.ok(G.players.size() == 2 and L._dark.is_empty() and L.act == "go", "one goes home, one in the middle of falling asleep"); L.cab.use(G.players[1], 16); L.cab.look(G.players[1]); await T.sim(0.3); G.party.leave(G.players[1]); await T.sim(0.5); T.ok(L.cab.gaze.is_empty() and L.aboard().size() == 1, "one with their nose at the window")
	q = G.party.join(52); at(q, 3.0, -12.0); await T.sim(0.2); G.party.leave(G.players[0]); await T.sim(0.3); T.ok(G.players.size() == 1 and L.aboard().is_empty(), "the last one on the train goes home"); G.dog.home = false; G.dog.pal = G.players[0]; L._beside(G.dog, G.players[0]); var s := await until(func() -> bool: return L.act == "wait", 60.0); T.ok(L.act == "wait" and s < 20.0, "and the train finds its own way (%.1f s)" % s); await end()
	await start(2); await get_in(G.players[0]); L = G.line; L.tell(G.players[0]); await T.sim(0.1); G.party.leave(G.players[0]); await T.sim(3.0); T.ok(L.act == "wait" and not L.told and L.aboard().is_empty(), "told the driver, and went home: it stays where it is"); await end()
func t_tr_ends() -> void:
	for how: String in ["bed", "title", "fight", "anew"]:
		await start(2); var P := G.players; var L := G.line; seaside(); G.dog.home = false; G.dog.pet = 0.0; at(P[1], 9.0, -30.0); at(P[0], Train.DOORS[1], -3.0); G.dog.position = P[0].position + Vector3(0.8, 0, 0); G.dog.mode = "follow"; G.dog.pal = P[0]; await T.sim(0.2); await get_in(P[0]); await T.sim(0.6); T.ok(House.room(G.dog) == 2, "%s: Biscuit has come along (%s, %s)" % [how, G.dog.position, G.dog.mode]); sit(P[0], 0); at(P[1], 2.0, -12.0); under_way(500.0); await T.sim(0.5)
		match how:
			"bed": G.main._morning()
			"title": G.main.to_title()
			"fight": G.fight.begin()
			"anew": G.line.restore({}); G.line.home()
		await T.sim(0.6)
		if how == "fight": T.ok(aboard(P[0]) and not P[0].in_fight and P[1].in_fight and L.act == "go", "who is on the train is left in peace"); G.fight.leave(); var s := await until(func() -> bool: return L.act == "wait", 90.0); T.ok(L.at == 1 and aboard(P[0]), "and arrives (%.0f s)" % s); await end(); continue
		T.ok(P.all(out_here) and L.act == "wait" and L.at == 0 and L.train.visible and not L.cab.visible, "%s: everybody is at home, and so is the train" % how); T.ok(House.room(G.dog) != 2 and not Places.there(G.dog), "and the dog (%s)" % G.dog.position); await end()
	await start(1); var p := G.player; await get_in(p); G.line.doze(p); await T.sim(0.2); G.main._morning(); await T.sim(1.5); T.ok(G.line._dark.is_empty() and out_here(p), "a new day in the middle of a nap"); G.fight.begin(); await T.sim(0.5); T.ok(p.in_fight, "and the bell is still a bell"); G.fight.leave(); await end()

# ---------------------------------------------------------------- what is kept, and what if
func t_tr_save() -> void:
	await start(); var L := G.line; seaside(); L.rides = 7; L.sold = 12; L.been = true; L.at = 1; var d := L.dump(); var path := "user://line_test.cfg"; var st := Store.new(); st.save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "line": d}}); var b: Dictionary = st.open(path).day.get("line", {}); L.restore({}); T.ok(L.rides == 0 and L.at == 0 and not L.been and L.train.visible, "a save from before the railway: it stands there, new"); L.restore(b); T.ok(L.rides == 7 and L.sold == 12 and L.been and L.at == 1 and not L.train.visible, "what it has done, and where it stands"); T.ok(out_here(G.player), "you begin at home")
	L.ring(G.player); var s := await until(func() -> bool: return L.act == "wait" and L.at == 0, 40.0); T.ok(L.at == 0 and s < 25.0, "and one pull at the bell brings it (%.0f s)" % s); under_way(300.0); await T.sim(0.1); T.ok(L.dump().at == 1, "saved on the way: it has arrived by tomorrow"); L.restore({"at": 9, "rides": -3, "sold": "x"}) if false else null; DirAccess.remove_absolute(ProjectSettings.globalize_path(path)); st.free(); await end()
class Broken: # a place that is never finished
	static func ground(_x: float, _z: float) -> float: return 0.0
	static func walkable(_x: float, _z: float) -> bool: return true
	static func solids() -> Array: return []
	static func lamps() -> Array: return []
	static func parts() -> Array: return []
func t_tr_closed() -> void:
	await start(2); var p := G.player; var L := G.line; G.places.maps.test = Seaside; G.places.maps.harbour = Seaside; G.places.call_for("test"); await until(func() -> bool: return G.places.ready_("test"), 10.0); G.places.arrive(G.players[1], [Vector3.ZERO, 0.0]); await T.sim(0.2); at(p, Train.DOORS[1], -2.5); await T.sim(0.1); does(p); await T.sim(1.2); T.ok(not aboard(p) and out_here(p), "closed today: nobody gets in, and it says so"); G.places.home(); G.places._put_away(); G.places.maps.erase("test")
	G.places.maps.harbour = Broken; await get_in(p); G.places.away.set_process(false); G.places.away.whole = false; sit(p, 0); L.tell(p); await until(func() -> bool: return L.act == "go", 20.0); var s := await until(func() -> bool: return L.act == "wait", 200.0); T.ok(L.at == 0 and aboard(p) and s < 135.0 and s > 75.0, "never finished: it waits in the tunnel for a while, and takes you home (%.0f s)" % s); L.off(p); await T.sim(1.0); T.ok(out_here(p), "out")
	await get_in(p); G.places.away.set_process(false); G.places.away.whole = false; L.doze(p); s = await until(func() -> bool: return not L.dozing(p), 90.0); T.ok(aboard(p) and p.mode == "free" and s > 40.0, "asleep for a place that never comes: you wake up where you were (%.0f s)" % s); await end()
	await start(1); p = G.player; L = G.line; seaside(); await get_in(p); G.places.away.set_process(false); G.places.away.whole = false; sit(p, 0); L.tell(p); await until(func() -> bool: return L.act == "go", 20.0); await until(func() -> bool: return L._held > 6.0, 90.0); T.ok(L.darkness(L.along) > 0.99 and L.along < Line.TUN1, "a little longer in the tunnel (%.0f m)" % L.along); G.places.away.set_process(true); s = await until(func() -> bool: return L.act == "wait", 60.0); T.ok(L.at == 1 and s < 30.0, "and out into the light as soon as it is ready (%.0f s)" % s); await end()
func t_tr_smooth() -> void: # what it costs: when nobody is near, on the platform, and inside
	var t1 := Time.get_ticks_usec(); for q: Array in G.line.hollow.parts() + CarriageBuild.parts(): q[1].call()
	for c: Callable in [Train.engine, Train.tender, Train.carriage.bind(true), Train.carriage.bind(false), Train.wheels.bind(0.44, 0.6), Train.rods, Train.link, Train.cross]: c.call()
	print("    all its shapes, without the cubes: %.0f ms" % ((Time.get_ticks_usec() - t1) / 1000.0))
	await start(); var p := G.player; var L := G.line; await until(func() -> bool: return L.train.whole and L.cab.whole(), 30.0); var cost := func(n: int) -> float:
		var t0 := Time.get_ticks_usec(); for i in n: L.step(1.0 / 60.0); L.cab._process(1.0 / 60.0); L.train.driver._process(1.0 / 60.0); L.cab.punch._process(1.0 / 60.0); L.hollow._process(1.0 / 60.0)
		return (Time.get_ticks_usec() - t0) / 1000.0 / n
	p.position = G.world.at(-30.0, -30.0); await T.sim(0.3); var far_: float = cost.call(300); at(p, 2.0, -12.0); await T.sim(0.3); var near: float = cost.call(300); await get_in(p); sit(p, 0); under_way(200.0); await T.sim(0.3); var in_: float = cost.call(300); T.ok(far_ < 0.25 and near < 0.6 and in_ < 0.8, "%.2f ms far away, %.2f on the platform, %.2f aboard" % [far_, near, in_])
	seaside(); await end(); await start(); seaside(); await get_in(G.player); sit(G.player, 0); G.line.tell(G.player); var ms := []; var last := Time.get_ticks_usec(); for i in 5600:
		await T.get_tree().process_frame; var now := Time.get_ticks_usec(); if i > 5: ms.append([(now - last) / 1000.0, "%s %.0f m" % [G.line.act, G.line.along]])
		last = now
	ms.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0]); T.ok(G.line.at == 1, "the slowest pictures of a whole ride, with everybody working on these processors: %s, and half of them were under %.1f ms" % [ms.slice(0, 5), ms[ms.size() / 2][0]]); await end()

# ---------------------------------------------------------------- pictures
func eye(from: Vector3, to: Vector3, fov := 50.0) -> void: G.main.state = "x"; G.cam.global_transform = Transform3D(Basis(), from).looking_at(to); G.cam.fov = fov; G.cam.far = 420.0 if not Carriage.has(from.x, from.z) else 30.0
func day(t: float) -> void: G.cfg.time = 1; G.world.set_time(t); G.world.hurry = t
func stage(t: float, n := 1) -> void:
	await start(n); day(t); G.main.photo = true; G.ui.hush(); while not (G.line.train.whole and G.line.cab.whole()): await T.frames(1)
	await T.sim(0.5); day(t)
func S(x: float, y: float, z: float) -> Vector3: return Station.AT + Vector3(x, y, z)
func C(x: float, y: float, z: float) -> Vector3: return Carriage.O + Vector3(x, y, z)
## The train, so many metres on its way.
func under_way(m: float, back := false) -> void:
	var L := G.line; L._call_far(); L._begun = 9.0; L.at = 1 if back else 0; L.act = "go"; var goal := m + (Line.SEA if back else 0.0); var best := INF; L._quiet = 0.0; L.v = 0.0
	for i in int(L.lasts() * 20.0): var d := absf(L.where(i * 0.05).x - goal); if d < best: best = d; L.t = i * 0.05
func s_tr_day() -> void: await stage(0.16); var p := G.player; at(p, 4.0, -7.6, PI); p.yaw = PI + 0.5; await T.sim(0.4); eye(S(8.5, 3.6, -15.5), S(-0.5, 1.6, -2.0), 52.0); await T.frames(8)
func s_tr_night() -> void: await stage(0.60); var p := G.player; at(p, -6.0, -3.2, 2.6); await T.sim(0.6); eye(S(-13.5, 2.6, -7.5), S(1.0, 1.5, -1.8), 50.0); await T.frames(8)
func s_tr_engine() -> void: await stage(0.16); var p := G.player; at(p, 11.0, -2.6, -PI / 2 - 0.6); p.wave = 9.0; await T.sim(1.0); eye(S(17.6, 1.75, -2.9), S(11.2, 1.35, 0.1), 46.0); await T.frames(8)
func s_tr_in() -> void: await stage(0.16); await get_in(G.player); G.player.position = C(-0.2, 0, 0.3); await T.sim(0.5); eye(C(6.0, 1.95, 1.0), C(-3.0, 0.9, -0.5), 66.0); await T.frames(8)
func s_tr_end() -> void: await stage(0.33); await get_in(G.player); G.player.position = C(-7.7, 0, 0.2); under_way(300.0); G.player.yaw = PI / 2; await T.sim(1.0); G.player.position = C(-7.7, 0, 0.2); eye(C(-5.6, 1.62, 0.1), C(-8.6, 1.15, 0.0), 62.0); await T.frames(8)
func s_tr_sea() -> void: await stage(0.30); await get_in(G.player); var p := G.player; G.line.cab.use(p, 16); under_way(925.0); await T.sim(0.6); p.cam_yaw = 0.1; await T.sim(1.2); await T.frames(6)
## Nose against the glass, so many metres on the way, at some hour.
func pane(m: float, t: float, i: int, yaw := 0.0, pitch := -0.06) -> void:
	await stage(t); await get_in(G.player); var p := G.player; G.line.cab.use(p, i); under_way(m); await T.sim(0.3); G.line.cab.look(p); await T.sim(1.4); p._swing = 0.0; p.cam_yaw = G.line.cab.gaze[p].yaw + yaw; p.cam_pitch = pitch; G.ui.hud.visible = false; await T.sim(0.1); await T.frames(4)
func s_tr_arrive() -> void: await stage(0.60); at(G.player, 3.5, -3.2, 1.9); under_way(Line.SEA - 15.0, true); await T.sim(0.5); eye(S(5.5, 2.1, -3.6), S(-9.0, 1.7, -0.4), 52.0); await T.frames(6)
func s_tr_inside() -> void: await stage(0.62); await get_in(G.player); sit(G.player, 17); under_way(930.0); await T.sim(0.5); eye(C(5.3, 1.95, 1.0), C(-2.0, 1.0, -0.9), 64.0); await T.frames(8)
func s_tr_town() -> void: await stage(0.16); town(); var p := G.player; G.line._call_far(); await ready_far(); G.line.land(p, 1); G.line.at = 1; G.line.along = Line.SEA; await T.sim(0.6); p.position = Places.AT + Vector3(-1.0, 8.5, 51.0); await T.sim(0.3); eye(Places.AT + Vector3(-13.5, 11.2, 50.2), Places.AT + Vector3(4.0, 9.3, 53.4), 56.0); await T.frames(8)
func s_tr_pines() -> void: await pane(240.0, 0.16, 16)
func s_tr_gulls() -> void: await pane(930.0, 0.10, 16, -0.25)
## Cubes that can be looked through from one side: a sheet one cube thick whose two faces have cancelled each other out. Few is fine, a row of them is a slit.
func t_tr_solid() -> void:
	var all := []; for q: Array in CarriageBuild.parts(): all.append([q[0], q[1], q[2]])
	for q: Array in G.line.hollow.parts(): if not all.any(func(o: Array) -> bool: return o[0] == q[0]): all.append([q[0], q[1], q[3]])
	all.append_array([["engine", Train.engine, 0.05], ["tender", Train.tender, 0.05], ["car", Train.carriage.bind(false), 0.05], ["car2", Train.carriage.bind(true), 0.05], ["slide", CarriageBuild.slide, 0.04]]); var res := []; res.resize(all.size())
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(func(i: int) -> void:
		var mk: MK = all[i][1].call(); mk.tight = true; var v := Vox.new().sample(mk, all[i][2]); var bad := {}; var n := 0
		for k in v.pos.size():
			for d: Vector3i in Vox.DIRS:
				if v.at.has(v.pos[k] + d): continue
				var nn := v.nrm[k]; var l := nn.length(); if l <= 0.5 or nn.dot(Vector3(d)) / l >= -0.45: continue
				var far := int(1.6 / all[i][2]); if range(2, far).any(func(j: int) -> bool: return v.at.has(v.pos[k] + d * j)): continue      # only the inside of something hollow
				n += 1; var b := Vector3i((Vector3(v.pos[k]) / 8.0).floor()); bad[[b, d]] = int(bad.get([b, d], 0)) + 1
		var l := bad.keys(); l.sort_custom(func(a: Array, b: Array) -> bool: return bad[a] > bad[b]); res[i] = [n, v.pos.size(), l.slice(0, 5).map(func(q: Array) -> String: return "%s %s: %d" % [Vector3(q[0]) * 8.0 * all[i][2], q[1], bad[q]])], all.size()))
	for i in all.size(): print("    %s: %d of %d  %s" % [all[i][0], res[i][0], res[i][1], res[i][2]])
	var least := {"cab_shell": 330, "cab_seats": 120, "rail_bits": 250, "rail_deck": 1900, "rail_shed": 700, "slide": 20}; var bad := []; for i in all.size(): if least.has(all[i][0]) and res[i][0] > least[all[i][0]]: bad.append("%s: %d %s" % [all[i][0], res[i][0], res[i][2]])
	T.ok(bad.is_empty(), "no slits in the floor, the ceiling or the benches %s" % [bad])
