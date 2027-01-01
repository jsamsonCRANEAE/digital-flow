extends RefCounted
## Your home from the inside.
## groups: home_door,home_walk,home_save home_seats home_couch,home_things home_sleep home_tv,home_web,home_music home_ghost home_fight,home_join,home_title,home_nest
var T: Node
func into(at: Vector3, yaw: float, pitch := -0.2) -> void: var p := G.player; p.mode = "free"; p.position = House.O + at; p.position.y = G.world.ground(p.position.x, p.position.z); p.yaw = yaw; p.cam_yaw = yaw; p.cam_pitch = pitch; p.vel = Vector3.ZERO; p._focus = Vector3.ZERO; p.reset_physics_interpolation(); p._was_at = p.position
func look(from: Vector3, to: Vector3, fov := 62.0) -> void: var c := Camera3D.new(); c.fov = fov; c.far = 40; c.set_cull_mask_value(9, false); T.add_child(c); c.global_position = House.O + from; c.look_at(House.O + to); c.make_current(); c.reset_physics_interpolation(); G.ui.visible = false; G.main.photo = true
func day(t: float) -> void: T.fresh(); G.world.set_time(t); T.play()

func start(n := 1) -> void: T.fresh(); T._hands(); G.cfg.rivals = false; await T.crew(n); G.house.mood = 0; G.house.been = true; G.house.slept = false; T.play(); G.main.using_pad = false; await T.sim(0.2)
func end() -> void:
	Desk.clear(); for p in G.players: G.house.forget(p); p.mode = "free"; p.position = G.world.at(0, 28)
	G.house.tv.turn(-1); if G.main.state == "pause": G.main.resume()
	T.tidy(); T.play(); await T.sim(0.2); T._hands_off()
func press(k: Key) -> void: T.key(k, true); await T.sim(0.1); T.key(k, false)

func t_home_door() -> void: # in and out, with the keys
	await start(); var p := G.player; var d := G.days.door(); p.position = G.world.at(d.x, d.z); await T.sim(0.3); var o: Array = G.main.options(); T.ok(o.size() > 4 and o[1] == "Go inside" and o[4] == "Go to bed", "at your door: %s" % [[o[1], o[4]] if o.size() > 4 else o]); await press(KEY_E); await T.sim(1.2); T.ok(House.here(p) and G.house._veil.is_empty(), "E: you are inside"); T.ok(absf(p.position.y - House.O.y) < 0.05 and House.push_out(p.position, 0.25).distance_to(p.position) < 0.05, "on the floor, with room to stand"); T.ok(p.cam.far < 40.0 and not p.cam.get_cull_mask_value(9), "it does not snow in here")
	var had := G.builds.walls.size(); T.key(KEY_F, true); await T.sim(0.1); T.key(KEY_F, false); T.key(KEY_Q, true); await T.sim(0.1); T.key(KEY_Q, false); await T.sim(0.2); T.ok(p.mode == "free" and G.builds.walls.size() == had, "no snow walls in the hall"); p.position = House.O + Vector3(3.4, 0, 4.7); await T.sim(0.2); o = G.main.options(); T.ok(o.size() > 1 and o[1] == "Go outside", "at the door again (%s)" % [o.slice(1, 2)]); await press(KEY_E); await T.sim(1.2); T.ok(not House.here(p) and G.flat(p.position - G.days.step_out()).length() < 1.5 and p.cam.far > 400.0, "and out into the snow"); await end()
## A walk through every room: from the mat, everywhere, in steps of a quarter of a metre. What can you reach, and what stops you?
func t_home_walk() -> void:
	var seen := {}; var todo: Array[Vector2i] = [Vector2i(14, 14)]; seen[todo[0]] = true; var high := 0.0; var bad := 0
	while not todo.is_empty():
		var c: Vector2i = todo.pop_back(); var a := House.O + Vector3(c.x * 0.25, 0, c.y * 0.25); a.y = House.floor_at(a.x, a.z); high = maxf(high, a.y - House.O.y)
		for d: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var e := c + d; if seen.has(e): continue
			var q := House.O + Vector3(e.x * 0.25, 0, e.y * 0.25); q.y = a.y; if not House.has(q.x, q.z) or absf(q.x - House.O.x) > House.X or absf(q.z - House.O.z) > House.Z: continue
			if G.flat(House.push_out(q, 0.25) - q).length() > 0.04: continue
			var y := House.floor_at(q.x, q.z); if absf(y - a.y) > 0.30: bad += 1; continue
			seen[e] = true; todo.append(e)
	T.ok(seen.size() > 500, "%d places to stand" % seen.size()); T.ok(high > House.LOFT - 0.01, "the stairs lead up to the loft (%.1f m)" % high); T.ok(bad == 0, "and nowhere can you step over an edge (%d)" % bad)
	var get := func(at: Vector3, r: float) -> bool: return seen.keys().any(func(c: Vector2i) -> bool: var q := Vector3(c.x * 0.25, 0, c.y * 0.25); var y := House.floor_at(q.x + House.O.x, q.z + House.O.z) - House.O.y; return Vector2(q.x - at.x, q.z - at.z).length() < r and absf(y - at.y) < 0.9)
	var no := []; for s: Array in House.SPOTS: if not get.call(s[1], s[2] * 0.8): no.append(s[0])
	for i in House.SEATS.size(): if not get.call(House.SEATS[i][1], 1.6 if House.SEATS[i][0] == "bed" else 1.1): no.append("%s %d" % [House.SEATS[i][0], i])
	T.ok(no.is_empty(), "every seat, bed and thing to do can be reached %s" % [no])
func t_home_seats() -> void: # sit and lie on everything, and get up again
	await start(); var p := G.player; var h := G.house; var bad := []; var texts := {}
	for i in House.SEATS.size():
		var s: Array = House.SEATS[i]; h.use(p, i); await T.sim(0.9); if p.mode != s[3]: bad.append("%d: %s" % [i, p.mode]); continue
		if p.position.distance_to(House.O + (s[1] as Vector3)) > 0.1: bad.append("%d slid away" % i)
		var o: Array = G.main.options(); texts[s[0]] = o.filter(func(x: Variant) -> bool: return x is String and x.length() > 9); await press(KEY_SPACE); await T.sim(0.3)
		if p.mode != "free" or House.push_out(p.position, 0.24).distance_to(p.position) > 0.08 or absf(p.position.y - House.floor_at(p.position.x, p.position.z)) > 0.1: bad.append("%s %d: got up at %s" % [s[0], i, (p.position - House.O).snappedf(0.1)])
	T.ok(bad.is_empty(), "%d places to sit and lie, up and down again %s" % [House.SEATS.size(), bad]); T.ok("Turn on the TV" in texts.couch and "Sleep until morning" in texts.bed, "from the couch you can turn on the TV, and in bed you can sleep (%s)" % [texts]); await end()
func t_home_couch() -> void: # four of you on one couch, and nobody on somebody's lap
	await start(4); var P := G.players; var h := G.house; for i in 4: P[i].position = House.O + Vector3(0.3, 0, -3.6 + i * 0.75)
	await T.sim(0.3); for p in P: G.turn(p, func() -> void: var o: Array = h.offer(p); if o.size() > 2: (o[2] as Callable).call())
	await T.sim(0.6); T.ok(P.all(func(p: Player) -> bool: return p.mode == "sit") and range(4).all(func(i: int) -> bool: return range(i).all(func(j: int) -> bool: return P[i].position.distance_to(P[j].position) > 0.6)), "four on the couch, side by side"); T.ok(not h._free(4, null), "nobody can lie down on them"); T.ok(G.split.eyes.all(func(e: Camera3D) -> bool: return e.far < 40.0), "four views of the living room"); G.turn(P[0], P[0].stand_up); P[1].position = G.world.at(0, 28); P[1].mode = "free"; await T.sim(0.3); T.ok(G.split.eyes[1].far > 400.0 and G.split.eyes[1].get_cull_mask_value(9) and G.split.eyes[2].far < 40.0, "one outside, the others in: each view for itself"); await end()
func t_home_things() -> void:
	await start(); var p := G.player; var h := G.house; var go := func(s: String) -> Array:
		for q: Array in House.SPOTS: if q[0] == s: p.mode = "free"; p.mug = 0.0; p.position = House.push_out(House.O + (q[1] as Vector3), 0.27); return h.offer(p)
		return []
	var o: Array = go.call("cocoa"); T.ok(o[1] == "Pour a cocoa", "at the stove"); o[2].call(); T.ok(p.mug > 60.0, "a cocoa"); o = go.call("cookie"); T.ok(o[1] == "Take a cookie", "at the jar"); o[2].call(); o = go.call("log"); T.ok(o[1] == "Put a log on", "at the fire"); o[2].call(); T.ok(h._log > 30.0 and go.call("log").is_empty() or go.call("log")[1] != "Put a log on", "one at a time"); var m: int = h.mood; o = go.call("dim"); o[2].call(); T.ok(h.mood == (m + 1) % 3, "the lamps: %s" % House.MOODS[h.mood][0])
	o = go.call("tv"); T.ok(o[1] == "Turn on the TV", "the TV"); o[2].call(); await T.frames(3); T.ok(T.page(p) == "telly", "what's on? (%s)" % T.page(p)); h.tv.turn(1); G.main.resume(); await T.sim(0.5); T.ok(h.tv.on and h.tv.power > 0.9 and G.house._lamps.tv.e > 0.5, "fish, and their light in the room"); await end()
func t_home_sleep() -> void: # to bed upstairs, and awake up there
	await start(2); var h := G.house; var n := G.days.n; h.use(G.players[0], 15); await T.sim(1.0); var o: Array = h.offer(G.players[0]); T.ok(o[1] == "Sleep until morning", "in bed"); h.slept = true; G.main.sleep(); await T.sim(8.0); T.ok(G.days.n == n + 1 and G.main.state == "play", "a new day (%d)" % G.days.n); T.ok(G.players.all(func(p: Player) -> bool: return p.mode == "rest" and p.position.y > House.O.y + 2.0) and G.players[0].position.distance_to(G.players[1].position) > 0.7, "you wake up where you went to sleep, each in your own place"); G.main.sleep(); await T.sim(8.0); T.ok(G.players.all(func(p: Player) -> bool: return not House.here(p)), "from the door it is as it always was"); await end()
func t_home_save() -> void:
	var h := G.house; h.been = true; h.mood = 2; var s := h.dump(); var st := Store.new(); var path := "user://home_test.cfg"; st.save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "house": s}}); var back: Dictionary = Store.new().open(path).day.house; T.ok(back == s, "through the save file and back %s" % back); DirAccess.remove_absolute(ProjectSettings.globalize_path(path)); h.restore({}); T.ok(not h.been and h.mood == 0, "a new start")
	var w := G.world; var low := INF
	for x in range(-62, -45): for z in range(44, 58): low = minf(low, w.height(x, z))
	T.ok(low > House.O.y + HouseBuild.RIDGE + 0.4 or range(-62, -45).all(func(a: int) -> bool: return range(44, 58).all(func(b: int) -> bool: return w.height(a, b) > House.O.y + HouseBuild.roof(b - House.O.z) + 0.5)), "the hill covers all of it (%.1f m at the lowest)" % low); T.ok(Vector2(House.O.x - World.HOME.x, House.O.z - World.HOME.y).length() - 9.0 > World.REACH, "and nobody walks into it from outside")

func t_home_tv() -> void: # a PC without a browser, and the remote in your hand
	var had := OS.get_environment("MH_BROWSER"); OS.unset_environment("MH_BROWSER"); await start(2); var p := G.players[0]; var h := G.house; var tv := h.tv; h.use(p, 1); await T.sim(0.9); T.ok(OS.has_feature("windows") or Tube.browser() == "", "no browser on this one"); if Tube.browser() == "": G.turn(p, tv.surf.bind("https://www.youtube.com/", p)); T.ok(not tv.web() and tv.tube.state == Tube.OFF, "then the TV says so, and stays as it was")
	tv.on = true; tv.show_ = 4; tv.take(p); await T.sim(1.0); T.ok(p._lean > 0.9 and p.cam.global_position.distance_to((tv.seat(p)[0] as Transform3D).origin) < 0.2, "with the remote you sit in the front row (%.1f m)" % p.cam.global_position.distance_to(tv.global_position)); var d: Vector2 = tv.dot; T.key(KEY_D, true); await T.sim(0.4); T.key(KEY_D, false); T.ok(tv.dot.x > d.x + 0.05 and p.mode == "sit", "the pointer moves, you don't (%.2f)" % tv.dot.x); T.ok(G.main.options.call()[1] == "Play or pause", "and the button says what it does")
	T.key(KEY_F, true); await T.sim(0.1); T.key(KEY_F, false); await T.frames(3); T.ok(T.page(p) == "tvsearch" and G.main.state == "play", "F: what shall we watch? The other one plays on (%s)" % T.page(p)); Desk.clear(); await T.sim(0.3); T.key(KEY_ESCAPE, true); T.key(KEY_ESCAPE, false); await T.sim(0.8); T.ok(tv.holder == null and p._lean < 0.4 and T.page(p) == "", "Esc puts the remote down, and opens nothing"); tv.take(p); G.main._drop(p); p.position = G.world.at(0, 28); await T.sim(0.3); T.ok(tv.holder == null, "nobody takes the remote outside"); await end(); if had != "": OS.set_environment("MH_BROWSER", had)
func t_home_music() -> void: # the three houses, and what the remote does in each
	await start(); var p := G.player; var tv := G.house.tv; var x := tv.tube; T.ok(Telly.WEB.size() == 3 and Telly.WEB[2][0] == "Spotify", "Spotify is on the list"); var n := Tube._number(); T.ok(n > 1024 and n < 65536 and Tube._number() > 0, "a door with a number of our own (%d)" % n); x.state = Tube.ON; x.url = "https://open.spotify.com/"; T.ok(x.music() and not x.playing(), "that is music"); x.health = {"m": "playing"}; T.ok(x.playing(), "and it plays"); tv.on = true; tv.show_ = 4
	G.main.pause(); await T.frames(3); var has: bool = G.ui.menu.find_children("*", "Button", true, false).any(func(b: Button) -> bool: return b.text == "Music: pause"); T.ok(has, "the pause menu can stop it"); G.main.resume(); x.url = "https://www.youtube.com/"; T.ok(not x.music(), "YouTube is not"); x.state = Tube.OFF; x.health = {}; x.url = ""; tv.on = false; tv.show_ = 0; await end()
func t_home_web() -> void: # the whole way, with a real browser, if there is one to test with
	if not OS.has_environment("MH_BROWSER") or not OS.has_environment("MH_TV_URL"): T.ok(true, "no browser to try this with"); return
	await start(); var p := G.player; var h := G.house; var tv := h.tv; h.use(p, 1); await T.sim(0.9); G.turn(p, tv.surf.bind(OS.get_environment("MH_TV_URL"), p)); var t := Time.get_ticks_msec(); while tv.tube.frames < 30 and Time.get_ticks_msec() - t < 25000: await T.get_tree().create_timer(0.05, true, false, true).timeout
	T.ok(tv.web() and tv.tube.frames >= 30, "moving pictures after %.1f s" % ((Time.get_ticks_msec() - t) / 1000.0)); t = Time.get_ticks_msec(); var n: int = tv.tube.frames; await T.get_tree().create_timer(3.0, true, false, true).timeout; T.ok(true, "%d pictures a second" % ((tv.tube.frames - n) / 3)) if tv.tube.frames - n > 30 else print("    slow here: %d pictures in three seconds" % (tv.tube.frames - n)); tv.dot = Vector2(0.5, 0.9); tv._point(); T.key(KEY_SPACE, true); await T.sim(0.1); T.key(KEY_SPACE, false); await T.get_tree().create_timer(1.0, true, false, true).timeout
	tv.tube.still.save_png(OS.get_environment("MH_TV_OUT")); tv.tube.rest(true); await T.get_tree().create_timer(0.5, true, false, true).timeout; var pid: int = tv.tube._pid; tv.turn(-1); await T.get_tree().create_timer(2.5, true, false, true).timeout; T.ok(tv.tube.state == Tube.OFF and not OS.is_process_running(pid), "off is off: the browser is closed"); await end()

func t_home_fight() -> void: # one lies on the couch, one holds the remote, one is in the doorway, and the fourth rings the bell
	await start(4); var P := G.players; var h := G.house; h.use(P[0], 4); h.use(P[1], 1); h.tv.show_ = 4; h.tv.on = true; h.tv.take(P[1]); P[3].position = G.days.step_out(); await T.sim(0.4); G.turn(P[3], h.go.bind(P[3], true)); G.cfg.game = 0; G.fight.begin(); await T.sim(1.5)
	T.ok(P.all(func(p: Player) -> bool: return p.in_fight and p.mode == "free" and not House.here(p) and p.position.distance_to(G.world.bell.position) < 32.0), "everybody is on their feet and out there %s" % [P.map(func(p: Player) -> Array: return [p.mode, House.here(p)])]); T.ok(h.tv.holder == null and h._veil.is_empty(), "nobody holds a remote, and no door is half open"); await T.sim(1.0); T.ok(P.all(func(p: Player) -> bool: return p.cam.far > 100.0 and p.cam.get_cull_mask_value(9)), "and everybody sees as far as ever"); await end()
func t_home_join() -> void: # somebody comes in while you are on the couch; and while you are in bed
	await start(1); var p := G.player; var h := G.house; G.party._typed = -99.0; await T.by(3, JOY_BUTTON_X); await T.sim(0.3); h.use(p, 1); await T.sim(0.4); await T.by(5, JOY_BUTTON_A); await T.sim(0.6); T.ok(G.players.size() == 2 and House.here(G.players[1]) and G.players[1].mode == "free" and absf(G.players[1].position.y - House.O.y) < 0.1, "the second one stands in the living room %s" % [G.players[-1].position - House.O]); T.ok(House.push_out(G.players[-1].position, 0.24).distance_to(G.players[-1].position) < 0.05, "and not in a chair"); G.party.leave(G.players[-1]); await T.sim(0.3)
	h.use(p, 17); await T.sim(0.4); G.party._typed = -99.0; await T.by(7, JOY_BUTTON_A); await T.sim(0.6); var q := G.players[-1]; T.ok(G.players.size() == 2 and House.here(q) and House.push_out(q.position, 0.24).distance_to(q.position) < 0.05, "or up in the loft with you, or downstairs, but never in a wall %s" % (q.position - House.O)); await T.sim(0.4); await end()
func t_home_title() -> void: # back to the title from the couch, and in again
	await start(2); var P := G.players; var h := G.house; h.use(P[0], 1); h.use(P[1], 15); h.tv.turn(2); await T.sim(0.6); G.main.to_title(); await T.sim(1.0); T.ok(G.main.state == "title" and G.players[0].cam.far > 100.0, "the title looks outside"); G.main.start_play() if G.main.has_method("start_play") else T.play(); await T.sim(1.0); T.ok(G.players.all(func(p: Player) -> bool: return p.mode in ["free", "sit", "rest"]) and h.tv.holder == null, "and everybody can go on %s" % [G.players.map(func(p: Player) -> Array: return [p.mode, House.here(p)])]); await end()

func t_home_nest() -> void: # the one thing on the list that asks for nothing
	await start(); var p := G.player; G.days.today = ["nest"]; G.days.got = {}; G.days.log = {}; T.ok(not G.days.done("nest"), "still to do"); G.house.use(p, 5); await T.sim(6.0); T.ok(not G.days.done("nest"), "sitting down is not enough"); await T.sim(3.5); T.ok(G.days.done("nest") and G.days.mine(p).get("indoors", 0.0) > 8.0, "feet up at home, and it counts"); await end()

func t_home_ghost() -> void: # off and on again at once; a browser left over from last time; and one that is left alone
	if not OS.has_environment("MH_BROWSER") or not OS.has_environment("MH_TV_URL"): T.ok(true, "no browser to try this with"); return
	await start(); var x := G.house.tv.tube; var url := OS.get_environment("MH_TV_URL"); var real := func(s: float) -> void: await T.get_tree().create_timer(s, true, false, true).timeout
	var up := func() -> bool:
		var e := Time.get_ticks_msec() + 20000
		while x.frames < 3 and Time.get_ticks_msec() < e: await T.get_tree().create_timer(0.1, true, false, true).timeout
		return x.frames >= 3
	T.ok(x.go(url) and x.opening(), "it opens"); T.ok(await up.call(), "there is a picture"); await real.call(4.5); T.ok(x.health.has("w") and (x.health.w == false or OS.get_environment("MH_BROWSER_ARGS").contains("--headless")), "it is an ordinary browser, and does not call itself a machine"); await real.call(0.5); T.ok(x._right and x.url.contains(url.get_file()), "of the page we asked for (%s)" % x.url); var a: int = x._pid; x.stop(); x.go(url); T.ok(await up.call() and x._pid != a and not OS.is_process_running(a), "off, and on again at once"); var b: int = x._pid; var door := Tube._door(); T.ok(FileAccess.file_exists(door), "the door is written down")
	x._ws = null; x._pid = -1; x.state = Tube.OFF; x._tidy(); await real.call(4.0); T.ok(not OS.is_process_running(b), "one that was left over is switched off at the next start"); T.ok(not FileAccess.file_exists(door), "and its note is gone"); x.go(url); await up.call(); var c: int = x._pid; x.stop(true); T.ok(not OS.is_process_running(c), "and nothing stays behind when the game goes"); await end()

func s_home_living() -> void: day(0.19); into(Vector3(0.0, 0, 3.6), 0.3); await T.sim(0.6); look(Vector3(5.6, 3.1, 3.6), Vector3(-1.5, 0.9, -1.6)); await T.frames(8)
func s_home_eve() -> void: day(0.62); G.house.tv.turn(0); into(Vector3(0.4, 0, 2.6), 0.6); await T.sim(1.0); look(Vector3(5.6, 3.1, 3.6), Vector3(-1.5, 0.9, -1.6)); await T.frames(8)
func s_home_kitchen() -> void: day(0.19); into(Vector3(4.6, 0, 0.6), 0.0); await T.sim(0.6); look(Vector3(-0.6, 2.6, 2.6), Vector3(5.2, 0.9, -2.8)); await T.frames(8)
func s_home_loft() -> void: day(0.62); into(Vector3(-4.2, 0, -2.0), PI / 2); await T.sim(0.6); look(Vector3(-3.55, 4.55, 0.9), Vector3(-6.0, 2.95, -3.2), 70.0); await T.frames(8)
func s_home_bed() -> void: day(0.72); var p := G.player; G.house.use(p, 17); await T.sim(3.0); G.ui.hush(); await T.frames(6)
func s_home_split() -> void: # two in, two out
	await T.crew(4); day(0.62); G.house.tv.turn(2); G.house.use(G.players[0], 1); G.house.use(G.players[1], 0); G.players[2].position = G.world.at(2, 12); G.players[3].position = G.world.at(-3, 14); await T.sim(0.8); G.ui.hush(); await T.frames(4)
func s_home_play() -> void: day(0.50); into(Vector3(3.2, 0, 2.6), 0.9); await T.sim(1.2); G.ui.hush(); await T.frames(8)
func s_home_web() -> void:
	day(0.62); var p := G.player; G.house.use(p, 1); G.house.tv.surf(OS.get_environment("MH_TV_URL"), p); var t := Time.get_ticks_msec(); while G.house.tv.tube.frames < 3 and Time.get_ticks_msec() - t < 60000: await T.frames(1)
	await T.sim(2.0); G.ui.hush(); await T.frames(6)
func s_home_sit() -> void: day(0.62); var p := G.player; G.house.tv.turn(2); G.house.use(p, 1); await T.sim(3.0); G.ui.hush(); await T.frames(6)
