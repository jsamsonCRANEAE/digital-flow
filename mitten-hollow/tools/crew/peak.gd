extends RefCounted
## Grandfather Hill: the land, the lift, riding down, and the mini game.
## groups: peak_land peak_lift peak_ride peak_tricks peak_butter,peak_names peak_race peak_four peak_steer
var T: Node
func t_peak_land() -> void: # one piece with the hollow, a way down without holes, and nobody gets lost
	T.fresh(); var w := G.world; T.ok(Peak.nx > 0 and Peak.H.size() == Peak.nx * Peak.nz, "the mountain is there"); var worst := 0.0; for x in range(-7, 87): worst = maxf(worst, absf(w.height(x, Peak.SEAM - 0.002) - w.height(x, Peak.SEAM + 0.002)))
	T.ok(worst < 0.02, "no step where it meets the hollow (%.3f m)" % worst); T.ok(absf(w.height(10, -60) - w._raw(10, -60)) < 0.3 and w.height(4, -53) > 11.0, "and Big Hill is as it always was (%.1f m)" % w.height(4, -53)); var steep := 0.0; var s := 10.0
	while s < 430.0:
		if not Peak.info.jumps.any(func(j: Array) -> bool: return absf(s - float(j[0]) + 1.0) < 3.0): steep = maxf(steep, rad_to_deg(acos(w.normal(Peak.mid(s), -50.0 - s).y)))
		s += 2.0
	T.ok(steep < 50.0, "the run is never a wall (%.0f degrees)" % steep); T.ok(w.height(Peak.mid(430), -480.0) > 75.0, "%.0f m above the hollow" % w.height(Peak.mid(430), -480.0)); T.ok([Vector2(4, -61), Vector2(-2, -64), Vector2(8, -73), Vector2(4, -75)].all(func(q: Vector2) -> bool: return World.within(q.x, q.y) == q), "behind Big Hill you can walk about"); var q := World.within(300.0, -300.0); T.ok(Peak.inside(q.x, q.y), "you cannot walk off it")
	var stuck := []; for g: Array in Peak.info.gates: var p := Vector3(g[1], 0, -50.0 - g[0]); p.y = w.ground(p.x, p.z); if w.push_out(p, 0.3).distance_to(p) > 0.01: stuck.append(g)
	T.ok(stuck.is_empty(), "no tree stands in a gate %s" % [stuck])

func start(n := 1) -> void: T.fresh(); T._hands(); G.cfg.rivals = false; await T.crew(n); G.peak_game.restore({"been": true, "told": true}); T.play(); G.main.using_pad = false; await T.sim(0.2)
func end() -> void:
	G.peak_game.stop(); for p in G.players: G.peak_game.lose(p); p.mode = "free"; p.position = G.world.at(p.seat, 28)
	G.peak_game.restore({}); Desk.clear(); T.tidy(); T.play(); await T.sim(0.2); T._hands_off()
func t_peak_lift() -> void: # from the yard to the top, with the button, and nothing left behind
	await start(); var p := G.player; var l := G.lift; p.position = l.foot * Vector3(-1.0, 0, 3.0); await T.sim(0.3); var o: Array = G.main.options(); T.ok(o[1] == "Take the lift" and o[4].begins_with("Ride: "), "at the lift: %s / %s" % [o[1], o[4]]); T.key(KEY_E, true); await T.sim(0.1); T.key(KEY_E, false); var t := 0.0
	while p.mode != "lift" and t < 12.0: await T.sim(0.1); t += 0.1
	T.ok(p.mode == "lift" and t < 6.0, "you sit after %.1f s" % t); t = 0.0; var low := 99.0; var jump := 0.0; var was := p.position; var high := 0.0
	while p.mode == "lift" and t < 90.0: await T.sim(0.05); t += 0.05; jump = maxf(jump, was.distance_to(p.position) if p.mode == "lift" else 0.0); was = p.position; low = minf(low, p.position.y - G.world.ground(p.position.x, p.position.z)); high = maxf(high, p.position.y - G.world.ground(p.position.x, p.position.z))
	T.ok(p.mode == "free" and Downhill.top(p.position), "up in %.0f s" % t); T.ok(jump < 0.9 and low > -0.1, "smoothly, %.1f to %.1f m above the snow (%.2f m at once)" % [low, high, jump]); T.ok(p.position.y > 75.0 and G.lift.chairs.all(func(c: Dictionary) -> bool: return c.on.all(func(k: Variant) -> bool: return k == null)), "%.0f m up, and the chair is free again" % p.position.y); await end()
func t_peak_ride() -> void: # down on each of the three, by the buttons a player has; the pilot only looks ahead
	for kind: String in Glide.KINDS:
		await start(); var p := G.player; var g := G.peak_game; g.gear[str(p.peg)] = kind; p.position = Downhill.gate() + Vector3(0, 0, -5); await T.sim(0.2); g.get_on(p); T.ok(p.mode == "glide" and p.ride.kind == kind, "on with it: %s" % kind); var r := {"side": 0.0, "next": 0, "alley": false}; var t := 0.0; var out := 0; var fast := 0.0; var air := 0.0; var bad := ""
		while Peak.up(p.position) > 26.0 and t < 80.0:
			var s := Peak.up(p.position); while r.next < g.gates.size() and s < g.gates[r.next][0]: r.next += 1
			var c: Dictionary = g._mind(p, r, 0.05); Input.action_press(p.act("up"), 1.0); for a: String in ["left", "right"]: Input.action_release(p.act(a))
			if absf(c.steer) > 0.04: Input.action_press(p.act("right" if c.steer > 0.0 else "left"), 0.18 + 0.82 * absf(c.steer))
			await T.sim(0.05); t += 0.05; fast = maxf(fast, p.ride.speed()); if p.ride.air: air += 0.05
			if absf(p.position.x - Peak.mid(s)) > Peak.half(s) + 7.0: out += 1
			if not is_finite(p.position.x) or p.position.y < G.world.ground(p.position.x, p.position.z) - 0.2: bad = "fell through at %.0f" % s; break
		for a: String in ["left", "right", "up"]: Input.action_release(p.act(a))
		T.ok(bad == "" and t < 60.0 and t > 24.0, "%s: down in %.1f s, %d km/h at most, %.1f s in the air, %d tumbles %s" % [kind, t, roundi(fast * 3.6), air, p.ride.tumbles, bad]); T.ok(out < 5, "the gully keeps you in (%d)" % out); await end()

func let_go(p: Player) -> void: for a: String in ["left", "right", "up", "down", "jump", "throw", "pack", "interact", "roll", "run", "crouch"]: Input.action_release(p.act(a))
## Over the big ramp at 232 with what `hold` says: [button, strength, from, to] in seconds of flight. Gives back what the line says then.
func fly(p: Player, kind: String, hold: Array, hop := true, speed := 15.0) -> Array:
	var j: Array = Peak.info.jumps[2]; let_go(p); p.position = G.world.at(j[1], -50.0 - float(j[0]) - 16.0); Glide.on(p, kind, PI); var r := p.ride; r.v = Vector3(0, 0, speed); r.tricks.show_ = Callable(); var t := 0.0
	while not r.air and t < 3.0 or Peak.up(r.at) > float(j[0]) + 4.0: # a good rider sinks down before the lip and lets go on it
		if hop and Peak.up(r.at) > float(j[0]) + 0.9 and Peak.up(r.at) < float(j[0]) + 7.5: Input.action_press(p.act("jump"), 1.0)
		else: Input.action_release(p.act("jump"))
		await T.sim(1.0 / 60.0); t += 1.0 / 60.0
	t = 0.0
	while r.air and t < 4.0:
		for h: Array in hold:
			if t >= h[2] and t < h[3]: Input.action_press(p.act(h[0]), h[1])
			else: Input.action_release(p.act(h[0]))
		await T.sim(1.0 / 60.0); t += 1.0 / 60.0
	let_go(p); return [" + ".join(PackedStringArray(r.tricks.line)), r.tricks.sum, t, r.tumble > 0.0, r.turned]
func t_peak_tricks() -> void:
	await start(); var p := G.player; var got := {}
	for q: Array in [["board", [["left", 1.0, 0.05, 0.5]], "180|360", "a spin"], ["board", [["left", 1.0, 0.05, 1.0]], "360|540", "a longer one"], ["board", [["down", 1.0, 0.05, 0.85]], "Backflip", "a backflip"], ["board", [["throw", 1.0, 0.1, 0.7]], "Indy", "a grab"], ["board", [["throw", 1.0, 0.1, 0.4], ["pack", 1.0, 0.42, 0.8]], "Indy to Melon", "one after the other"], ["board", [["throw", 1.0, 0.1, 0.8], ["interact", 1.0, 0.1, 0.8]], "Method", "two at once"], ["board", [["left", 1.0, 0.05, 1.0], ["down", 1.0, 0.05, 0.85]], "Cork|Backflip", "a cork"], ["skis", [["up", 1.0, 0.05, 0.85]], "Frontflip", "a frontflip"], ["skis", [["interact", 1.0, 0.1, 0.7]], "Spread Eagle", "on skis"], ["skis", [["right", 1.0, 0.05, 0.8], ["roll", 1.0, 0.2, 0.8]], "360 Daffy|180 Daffy|540 Daffy", "turn and grab"], ["sled", [["throw", 1.0, 0.1, 0.7]], "No Hands", "on the sled"]]:
		var o: Array = await fly(p, q[0], q[1]); var ok := false; for w: String in q[2].split("|"): ok = ok or w in o[0]
		T.ok(ok and not o[3], "%s, %s: %s, %d points, %.2f s of air%s" % [q[0], q[3], o[0] if o[0] != "" else "nothing", o[1], o[2], ", TUMBLED" if o[3] else ""]); got[o[0]] = true; await T.sim(0.3)
	T.ok(got.size() >= 9, "%d different things" % got.size()); var bad: Array = await fly(p, "board", [["down", 1.0, 0.05, 4.0]]); print("    whoever does not stop in time: ", bad); var fine: Array = await fly(p, "board", []); T.ok(not fine[3], "and who does nothing just lands (%s, %.1f s)" % [fine[0], fine[2]]); await end()
func t_peak_butter() -> void:
	await start(); var p := G.player; p.position = G.world.at(Peak.mid(415), -50.0 - 415.0); Glide.on(p, "board", PI); var r := p.ride; r.tricks.show_ = Callable(); r.v = Vector3(0, 0, 9.0); await T.sim(0.2); Input.action_press(p.act("pack"), 1.0); Input.action_press(p.act("down"), 1.0); await T.sim(0.8); T.ok(r.buttering() and not r.nose and r.press > 0.8, "left trigger on the snow, and back: on the tail"); Input.action_press(p.act("left"), 1.0); await T.sim(0.55); let_go(p); await T.sim(0.1)
	T.ok(r.tricks.line.size() == 1 and "Tail Butter" in r.tricks.line[0] and ("180" in r.tricks.line[0] or "360" in r.tricks.line[0]), "turned on it: %s" % [r.tricks.line]); T.ok(r.speed() > 5.0 and r.tumble <= 0.0, "and on you go (%d km/h)" % roundi(r.speed() * 3.6))
	await T.sim(0.45); Input.action_press(p.act("pack"), 1.0); Input.action_press(p.act("up"), 1.0); await T.sim(0.45); Input.action_press(p.act("right"), 1.0); Input.action_press(p.act("jump"), 1.0); await T.sim(0.3); Input.action_release(p.act("jump")); Input.action_release(p.act("pack")); Input.action_release(p.act("up")); await T.sim(0.1); T.ok(r.air, "popped out of it"); Input.action_press(p.act("throw"), 1.0); await T.sim(0.3); let_go(p); var t := 0.0
	while r.air and t < 3.0: await T.sim(0.05); t += 0.05
	T.ok(r.tricks.line.size() >= 3, "all one line: %s" % r.tricks.text()); T.ok(r.tricks.points() == r.tricks.sum * r.tricks.line.size(), "%d points" % r.tricks.points()); var was := r.tricks.points(); r.tricks.live = false; r.tricks.tick(1.0); T.ok(not r.tricks.line.is_empty(), "it waits a moment"); r.tricks.tick(1.0); T.ok(r.tricks.line.is_empty() and r.tricks.best == was and r.tricks.total == was, "then it is counted: %d" % r.tricks.total); await end()
func t_peak_names() -> void: # every button has something to hold, on every one of them, and a name of its own
	var all := {}; for k: String in Glide.KINDS: for q: Array in [[true, false, false, false], [false, true, false, false], [false, false, true, false], [false, false, false, true], [true, true, false, false], [true, false, true, false], [true, false, false, true], [false, true, true, false], [false, true, false, true], [false, false, true, true]]: var n := Tricks.holds(k, q[0], q[1], q[2], q[3]); all[k + n] = true; if n == "": T.ok(false, "%s %s has no name" % [k, q])
	T.ok(all.size() >= 20, "%d grabs" % all.size()); var b := {"kind": "board", "way": 1.0, "grabs": [], "secs": 1.0, "half": 0, "flips": 0, "switch": false}; var s := {}; for h in range(-6, 7): for f in range(-2, 3): var q := b.duplicate(); q.half = h; q.way = signf(h); q.flips = f; q.grabs = ["Indy"]; s[Tricks.jump_name(q)] = Tricks.jump_worth(q)
	T.ok(s.size() > 30 and s.values().all(func(w: int) -> bool: return w > 0), "%d jumps with one grab alone, e.g. %s" % [s.size(), s.keys().slice(20, 24)])
	await start(); G.peak_game.help(G.main.resume); await T.frames(3); T.ok(G.ui._menu_name == "tricks" and "Butter" in T._texts() and "Cork" in T._texts() and (G.ui.menu.get_child(-1) as Control).size.y <= 720.0, "the page that explains it fits (%d)" % (G.ui.menu.get_child(-1) as Control).size.y); G.main.resume(); await end()
func t_peak_race() -> void: # with two friends, from the word go to the last one down
	await start(); G.cfg.rivals = true; var p := G.player; var g := G.peak_game; p.position = Downhill.gate() + Vector3(1, 0, -4); G.main.npcs.map(func(n: Npc) -> void: n.mode = "free"; n.act = "idle"; n.position = G.world.at(-10, 10)); await T.sim(0.2); g.get_on(p); await T.sim(0.2); var o: Array = G.main.options(); T.ok(o.size() > 2 and o[1].begins_with("Ready?"), "at the gate: %s" % [o.slice(0, 2)]); g.gather(p); T.ok(g.act == "count" and g.racers.size() == 3, "three of you"); await T.sim(1.0); T.ok(p.ride.held and p.ride.speed() < 0.1, "nobody leaves before the bell"); await T.sim(2.0); T.ok(g.act == "run", "go"); var r: Dictionary = g.racer(p); var t := 0.0
	var purse: int = G.goods.paid.get("down", 0)
	while g.act == "run" and t < 90.0:
		var c: Dictionary = g._mind(p, r, 0.05); let_go(p); Input.action_press(p.act("up"), 1.0); if absf(c.get("steer", 0.0)) > 0.04: Input.action_press(p.act("right" if c.steer > 0.0 else "left"), 0.18 + 0.82 * absf(c.steer))
		await T.sim(0.05); t += 0.05
	let_go(p); T.ok(g.act == "done" and r.done, "down after %.1f s, %d of %d gates, %d in a row, %d for tricks" % [r.t, r.gates, g.gates.size(), r.best_row, r.style]); T.ok(r.gates >= g.gates.size() / 2, "the gates lie on the way"); T.ok(G.ui._ban > 0.0 and "seconds" in G.ui.ban_a.text, "%s / %s" % [G.ui.ban_a.text, G.ui.ban_b.text.replace("\n", " ")]); T.ok(g.best.size() > 0 and g.ghosts.size() > 0, "your time is kept, and your run"); var late := 0.0; while late < 35.0 and g.act != "" and not g.racers.all(func(q: Dictionary) -> bool: return q.done): await T.sim(0.5); late += 0.5
	T.ok(int(G.days.log.get("did", {}).get("downhill", 0)) == 1 and G.goods.paid.get("down", 0) > purse, "it counts for the day, and there is something for it (%d, then %d)" % [purse, G.goods.paid.get("down", 0)])
	T.ok(G.days.log.get("down", 0.0) > 8.0, "the diary knows how fast (%.0f km/h)" % (G.days.log.get("down", 0.0) * 3.6))
	if late >= 35.0: for q: Dictionary in g.racers: print("    still out: %s s%.0f x%.1f %s" % [q.k.kname, Peak.up(q.k.position), q.k.position.x, [q.done, q.k.mode, q.k.ride.speed() if q.k.ride else -1.0, q.k.ride.slow if q.k.ride else -1.0, q.k.ride.tumble if q.k.ride else -1.0, q.k.ride.air if q.k.ride else false, q.k.ride.held if q.k.ride else false, g.t, g.act]])
	T.ok(late < 35.0, "the others arrive, too, %.1f s later at most" % late); await T.sim(1.0); o = g.offer(p); print("    then: ", o.slice(0, 2)); await T.sim(12.0); T.ok(G.main.npcs.all(func(n: Npc) -> bool: return n.ride == null and n.mode != "glide"), "and go about their day"); await end()
func t_peak_four() -> void: # all four on one chair, and down together
	await start(4); var P := G.players; var l := G.lift; for p in P: p.position = l.foot * Vector3(-3.0 + p.seat * 0.9, 0, 3.5)
	await T.sim(0.2); for p in P: G.turn(p, l.call_.bind(p))
	var t := 0.0; while not P.all(func(p: Player) -> bool: return p.mode == "lift") and t < 20.0: await T.sim(0.1); t += 0.1
	T.ok(P.all(func(p: Player) -> bool: return p.mode == "lift"), "all four sit after %.1f s" % t); var c := l.chair_of(P[0]); T.ok(P.all(func(p: Player) -> bool: return l.chair_of(p) == c), "on one chair, side by side"); await T.sim(3.0); T.ok(G.dog.position.distance_to(l.waiting()) < 40.0 and not Peak.on(G.dog), "Biscuit stays below"); for p in P: G.turn(p, l.doze.bind(p))
	await T.sim(1.5); T.ok(P.all(func(p: Player) -> bool: return Downhill.top(p.position) and p.mode == "free"), "a blink, and all four are at the top"); for p in P: G.turn(p, G.peak_game.get_on.bind(p)); p.position = Downhill.gate() + Vector3(p.seat - 1.5, 0, -4)
	await T.sim(0.1); G.turn(P[2], G.peak_game.gather.bind(P[2])); T.ok(G.peak_game.racers.size() == 4, "four at the gate"); await T.sim(6.0); T.ok(P.all(func(p: Player) -> bool: return Peak.up(p.position) < Downhill.START), "and off"); G.party.leave(P[3]); await T.sim(0.5); T.ok(G.peak_game.racers.size() == 3 and G.players.size() == 3, "one has to go home: the others race on"); G.fight.begin(); await T.sim(0.5); T.ok(G.players.all(func(p: Player) -> bool: return p.in_fight and p.ride == null and p.basis.is_equal_approx(Basis.IDENTITY)), "the bell rings for a snowball fight: everybody is there, on their feet"); G.fight.leave(); await end()

func look(from: Vector3, to: Vector3, fov := 62.0) -> void:
	var c := Camera3D.new(); c.fov = fov; c.far = 1500; c.near = 0.1; T.add_child(c); c.global_position = from; c.look_at(to); c.make_current(); c.reset_physics_interpolation(); G.ui.visible = false; G.main.photo = true; if from.z < -62.0: c.environment = G.world.peak.env; c.set_cull_mask_value(10, false)
	else: c.set_cull_mask_value(15, false)
func on_run(s: float, off := 0.0, up := 0.0) -> Vector3: var x := Peak.mid(s) + off; return G.world.at(x, -50.0 - s, up)
func day(t: float) -> void: T.fresh(); G.world.set_time(t); T.play(); await T.frames(2)
func s_peak_top() -> void: await day(0.16); G.world.peak.env.fog_light_color = G.world.env.fog_light_color; look(on_run(438, -6, 7.0), on_run(250, 8, 0.0)); await T.frames(6)
func s_peak_down() -> void: await day(0.16); look(on_run(330, 2, 2.4), on_run(290, 0, 0.5)); await T.frames(6)
func s_peak_foot() -> void: await day(0.16); look(G.world.at(26, -22, 3.2), Vector3(38, 8, -90)); await T.frames(6)
func s_peak_night() -> void: await day(0.62); look(on_run(438, -6, 7.0), on_run(200, 4, 0.0)); await T.frames(6)

func s_lift_foot() -> void: await day(0.16); look(G.world.at(38, -33, 3.2), G.lift.foot.origin + Vector3(-1, 2.2, -2), 60.0); await T.frames(6)
func s_lift_top() -> void: await day(0.16); look(G.lift.peak * Vector3(-2, 7.0, -9.0), Vector3(30, 20, -60), 58.0); await T.frames(6)
func s_lift_ride() -> void:
	await day(0.60); var p := G.player; var c: Dictionary = G.lift.chairs[0]; for q: Dictionary in G.lift.chairs: if q.d > 200.0 and q.d < 226.0: c = q
	G.lift._sit(c, p); for n: Npc in G.main.npcs.slice(0, 2): G.lift._sit(c, n)
	await T.sim(1.6); G.ui.hush(); G.ui.list_open = false; await T.frames(6)
func s_ride(kind: String, s: float, off := 0.0) -> void:
	await day(0.16); var p := G.player; p.position = on_run(s, off); G.peak_game.gear[str(p.peg)] = kind; Glide.on(p, kind, PI); p.ride.v = Vector3(0, 0, 13.0); G.main.bot = true; await T.sim(0.9); G.ui.hush(); await T.frames(4)
func s_ride_skis() -> void: await s_ride("skis", 210.0)
func s_ride_board() -> void: await s_ride("board", 380.0)
func s_ride_sled() -> void: await s_ride("sled", 130.0)
## Whoever only steers, and never stops steering, does not fall. Four runs down with somebody who knows nothing about tricks.
func t_peak_steer() -> void:
	await start(); G.cfg.rivals = false; var p := G.player; var falls := 0; var jumps := 0; var j: Array = Peak.info.jumps[2]
	for q: Array in [["board", 1.0, 13.0], ["board", -1.0, 9.0], ["skis", 1.0, 14.0], ["skis", -1.0, 10.0], ["sled", 1.0, 13.0], ["board", 0.4, 15.0], ["skis", -0.4, 12.0], ["board", 1.0, 11.0]]:
		p.position = G.world.at(j[1], -50.0 - float(j[0]) - 11.0); Glide.on(p, q[0], PI); var r := p.ride; r.v = Vector3(0, 0, q[2]); var t := 0.0; while (not r.air or Peak.up(r.at) > float(j[0]) + 4.0) and t < 3.0: await T.sim(1.0 / 60.0); t += 1.0 / 60.0
		jumps += int(r.air); await T.sim(0.5); Input.action_press(p.act("right" if q[1] > 0.0 else "left"), absf(q[1])); t = 0.0; while r.air and t < 5.0: await T.sim(1.0 / 60.0); t += 1.0 / 60.0 # starts to steer half way
		if r.tumble > 0.0: falls += 1; print("    fell: ", q)
		T._hands(); let_go(p); r.off(); await T.sim(0.2)
	T.ok(jumps == 8, "eight times over the big one (%d)" % jumps); T.ok(falls <= 1, "steering throws nobody off (%d of 8)" % falls); await end()
## Six at once, each in the middle of something, to look at how they stand.
func line_up(l: Array) -> void:
	await day(0.14); var k: Array = G.main.npcs.slice(0, 5) + [G.player]; G.main.bot = true; var mid := Downhill.gate() + Vector3(0, 0, -9)
	for i in mini(l.size(), 6):
		var q: Dictionary = l[i]; var n: Kid = k[i]; n.position = G.world.at(mid.x - 3.4 + i * 1.36, mid.z); n.mode = "free"; var r := Glide.on(n, q.kind, PI + float(q.get("turn", 0.5))); r.held = true; n.set_process(true); n.set_meta("pose", q)
	for f in 40:
		for i in mini(l.size(), 6):
			var q: Dictionary = l[i]; var r: Glide = (k[i] as Kid).ride; if r == null: continue
			r.held = true; r.v = Vector3(0, 0, 0.01); for c: String in q: if c in r and c != "kind": r.set(c, q[c])
			if q.get("air", false): r.at.y = G.world.ground(r.at.x, r.at.z) + 0.7; r.air_t = 0.3; r.vy = 0.0
			r._show(); r.who.yaw = r.facing()
		await T.get_tree().physics_frame
	G.main.set_physics_process(false); look(mid + Vector3(0.6, 1.25, 5.2), mid + Vector3(0, 0.72, 0), 52.0); await T.frames(5)
func s_pose_a() -> void: await line_up([{"kind": "skis", "tuck": true, "low": 0.8}, {"kind": "skis", "lean": 0.5, "steer": 1.0}, {"kind": "board", "low": 0.3}, {"kind": "board", "lean": -0.5, "steer": -1.0}, {"kind": "board", "press": 1.0, "b_t": 0.5, "nose": true}, {"kind": "sled", "low": 0.2}])
func s_pose_b() -> void: await line_up([{"kind": "board", "air": true, "now": "Indy"}, {"kind": "board", "air": true, "now": "Method"}, {"kind": "board", "air": true, "now": "Nose Grab", "flip": 0.0}, {"kind": "skis", "air": true, "now": "Spread Eagle"}, {"kind": "skis", "air": true, "now": "Daffy"}, {"kind": "board", "air": true, "flip": 2.2, "now": "Melon"}])

func s_flip(kind := "board", keys := [["down", 0.05], ["throw", 0.2]], at_ := 0.62) -> void: # in the middle of it, from the side
	await day(0.14); var p := G.player; var j: Array = Peak.info.jumps[2]; p.position = G.world.at(j[1], -50.0 - float(j[0]) - 12.0); Glide.on(p, kind, PI); var r := p.ride; r.v = Vector3(0, 0, 15.0); r.tricks.show_ = Callable(); var n := 0
	while not r.air and n < 200: Input.action_press(p.act("jump"), 1.0); await T.get_tree().physics_frame; n += 1
	Input.action_release(p.act("jump"))
	while r.air and r.air_t < at_:
		for k: Array in keys: if r.air_t > k[1]: Input.action_press(p.act(k[0]), 1.0)
		await T.get_tree().physics_frame
	G.main.set_physics_process(false); for k: Array in keys: Input.action_release(p.act(k[0]))
	print("FLIP ", r.air, " t ", r.air_t, " flip ", r.flip, " spun ", r.spun, " now ", r.now, " plop ", p.plop); await T.get_tree().physics_frame; await T.get_tree().physics_frame; var c: Vector3 = r.at + Vector3.UP * 0.6; look(c + Vector3(-3.4, 0.5, 1.6), c, 46.0); await T.frames(5)
func s_trick_board() -> void: await s_flip()
func s_trick_skis() -> void: await s_flip("skis", [["left", 0.05], ["interact", 0.15]], 0.55)

func s_peak_view() -> void: # from the top at night, the whole hollow below
	await day(0.63); var p := G.player; p.position = Downhill.gate() + Vector3(-7, 0, -3); p.cam_yaw = PI + 0.05; p.cam_pitch = -0.20; await T.sim(1.0); G.ui.hush(); G.ui.list_open = false; await T.frames(6)
func s_peak_far() -> void: await day(0.14); look(G.world.at(-6, 22, 5.0), Vector3(36, 24, -190), 50.0); await T.frames(6)
func s_ride_four() -> void:
	await T.crew(4); G.world.set_time(0.15); T.play(); var k := ["skis", "board", "sled", "board"]; for i in 4: var p := G.players[i]; p.position = on_run(300.0 - i * 5.0, [-3.0, 2.5, -1.0, 4.0][i]); Glide.on(p, k[i], PI); p.ride.v = Vector3(0, 0, 12.0)
	await T.sim(0.8); G.ui.hush(); await T.frames(5)
func s_tricks_page() -> void: await day(0.14); var p := G.player; p.position = Downhill.gate() + Vector3(-4, 0, -3); p.cam_yaw = PI; await T.sim(0.5); G.main.hold(p, G.peak_game.help.bind(G.main.resume)); await T.frames(8)
func s_peak_finish() -> void: await day(0.14); look(G.world.at(34, -24, 7.5), Vector3(37, 4, -92), 62.0); await T.frames(6)
func s_peak_hill() -> void: await day(0.14); look(G.world.at(-4, -16, 5.5), Vector3(20, 9, -70), 66.0); await T.frames(6)
