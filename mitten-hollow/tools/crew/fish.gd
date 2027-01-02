extends RefCounted
## Fishing: fish.gd, fish_build.gd, fish_gear.gd, fishing.gd, fish_page.gd
## groups: fish_kinds,fish_words fish_lazy,fish_good fish_four fish_break fish_join fish_save,fish_book fish_photo fish_bank
var T: Node

# ---------------------------------------------------------------- helpers
func start(n := 1, seed_ := 7) -> void:
	T.fresh(); seed(seed_); T._hands(); G.snap.restore({}); G.fish.restore({}); G.fish.told = true; await T.crew(n); T.play(); G.main.using_pad = false
	G.world.set_time(0.12); G.cfg.time = 1; for i in G.players.size(): stand(G.players[i], i)
	for n_: Npc in G.main.npcs: n_.mode = "free"; n_.act = "idle"; n_.act_t = 900.0; n_.position = G.world.at(-6.0 + n_.get_index() % 5, 24.0)
	G.dog.position = G.world.at(-20, 6); await T.sim(0.3)
func end() -> void:
	for p in G.players: let(p)
	G.fish.restore({}); G.fish.ice(true); G.snap.restore({}); G.cfg.time = 0; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
## Behind a seat, looking at the water.
func stand(p: Player, i: int, id := "hole") -> void:
	var s: Dictionary = G.fish.at_spot(id); var q := Fishing.seat(s, i); var b := -G.fwd(Fishing.seat_yaw(s, i)) * 0.5; p.mode = "free"; p.vel = Vector3.ZERO; p.position = G.world.at(q.x + b.x, q.z + b.z); p.yaw = Fishing.seat_yaw(s, i); p.cam_yaw = p.yaw; p.cam_pitch = -0.3; p._focus = Vector3.ZERO
func line(p: Player) -> Fishing.Angler: return G.fish.of.get(p)
func push(p: Player, a: String, on: bool) -> void:
	if on: Input.action_press(p.act(a), 1.0)
	else: Input.action_release(p.act(a))
func let(p: Player) -> void: for a: String in ["throw", "interact", "left", "right", "up", "down", "jump"]: if InputMap.has_action(p.act(a)): Input.action_release(p.act(a))
## Somebody who fishes by themselves. lazy: one button, never the stick. good: leans against the pull and lets it leap.
func robot(p: Player, good: bool, band := 0) -> void:
	var a := line(p); if a == null: return
	match a.act:
		"ready": push(p, "throw", a.t > 0.25)
		"aim": push(p, "throw", a.power < [0.12, 0.45, 0.9][band])
		"wait", "fly", "up", "free": push(p, "throw", false)
		"bite": push(p, "throw", a.t > (0.2 if good else 0.45))
		"reel": push(p, "throw", true)
		"leap": push(p, "throw", not good or a.slack and a.t > 1.2)
		"hold": push(p, "throw", a.t > 1.5 and a.t < 1.6)
	if good: var s: float = G.fish._screen(a) * signf(a.pull * a.pull_to) if a.act == "reel" else 0.0; push(p, "left", s > 0.1); push(p, "right", s < -0.1)
## Fishes until somebody is held up, or the time is over. How long it took from the bite on.
func land(p: Player, good: bool, band := 0, limit := 60.0) -> float:
	var t := 0.0; var bite := -1.0
	while t < limit:
		robot(p, good, band); await T.get_tree().physics_frame; t += 1.0 / 60.0; var a := line(p); if a == null: return -1.0
		if a.act == "bite" and bite < 0.0: bite = t
		if a.act == "hold": return t - bite
	return -1.0

# ---------------------------------------------------------------- who there is
func t_fish_kinds() -> void:
	var k := Fish.KINDS.keys(); T.ok(k.size() == 20 and Fish.living("pond").size() == 13 and Fish.living("sea").size() == 10, "%d kinds: %d in the pond, %d in the sea" % [k.size(), Fish.living("pond").size(), Fish.living("sea").size()])
	for id: String in k: var q: Dictionary = Fish.KINDS[id]; if not FishBuild.LOOK.has(id) or q.cm[0] >= q.cm[1] or q.say.length() > 110 or not q.a.to_lower().ends_with(q.name.to_lower()): T.ok(false, "%s is not in order" % id)
	var empty := []; var met := {}
	for w: String in Fish.WATER: for h: String in Fish.HOURS: for s: String in Fish.SKIES: for d in 3:
		var l := Fish.about([w], h, s, d); if l.is_empty(): empty.append([w, h, s, d])
		for id: String in l: met[id] = true
	T.ok(empty.is_empty(), "somebody is always there, in any water, at any hour, in any weather, at any depth %s" % [empty]); T.ok(met.size() == k.size(), "and each of them some time")
	var hours := {}; for i in 100: hours[Fish.hour(i / 100.0)] = true
	T.ok(hours.size() == 4 and Fish.hour(Days.MORNING) == "morning" and Fish.hour(Days.LATE) == "night" and Fish.hour(0.19) == "day" and Fish.hour(0.37) == "dusk", "the day has four parts, and the clock in the settings reaches three of them")
	# who casts again and again in the right place meets everybody, and soon
	await start(); var f := G.fish; var p := G.player; var s: Dictionary = f.at_spot("hole"); var n := 0; var worst := 0; var days := 0
	while f.seen.size() < 13 and days < 12:
		days += 1; G.days.n = days
		for t: float in [0.92, 0.15, 0.35, 0.60]:
			G.world.tod = t; for d in 3:
				var dry := 0; while Fish.about(["pond"], f._hour(), f._sky(), d).any(func(x: String) -> bool: return not f.seen.has(x)): var id := f.pick(s, d, p); n += 1; dry = 0 if not f.seen.has(id) else dry + 1; worst = maxi(worst, dry); f.seen[id] = {"n": 1}
	T.ok(f.seen.size() == 13 and days <= 6, "everybody in the pond within %d days and %d casts" % [days, n]); T.ok(worst <= 1, "and never more than one you know before somebody new (%d)" % worst); f.seen = {}; T.ok(f.rumour(s) != "" and "here a moment ago" in f.rumour(s), "a hint: %s" % f.rumour(s))
	for id: String in Fish.living("pond"): print("    ", Fish.trace(id, s.bands))
	await end()

# ---------------------------------------------------------------- one button, and nothing else
func t_fish_lazy() -> void:
	await start(); var p := G.player; G.main.drive = true; var o: Array = G.main.options(); T.ok(o.size() > 1 and o[1] == "Sit down and fish", "standing by the stool: %s" % [o.slice(0, 2)]); push(p, "interact", true); await T.sim(0.5); T.ok(G.fish.at(p) and p.mode == "sit" and line(p).act == "ready", "sitting, with a rod, and the button that did it does not cast"); push(p, "interact", false); await T.sim(0.2); var times := []; var won := 0
	for i in 6:
		var t := await land(p, false, i % 3); times.append(t); var a := line(p); if a and a.act == "hold": won += 1
		if i == 0: T.ok(a.art == 0 and G.fish.seen.has(a.kind) and G.ui.tray.card != null, "the first one: %s, %s, in pencil" % [a.kind, Fish.long(a.cm)])
		for k in 400: robot(p, false); await T.get_tree().physics_frame; if line(p).act == "ready": break
	T.ok(won == 6, "never touches the stick, and lands every one"); T.ok(times.max() <= 20.5, "within %.1f seconds of the bite (%s)" % [times.max(), times.map(func(x: float) -> String: return "%.1f" % x)]); T.ok(line(p).fish == null and G.ui.tray.card == null, "and they all swam off again")
	push(p, "jump", true); await T.sim(0.1); push(p, "jump", false); await T.sim(0.3); T.ok(not G.fish.at(p) and p.mode == "free" and not p.lens_up and G.fish.idle[0].visible, "up again, and the rod is back in the snow"); T.ok(G.flat(p.position - Fishing.HOLE).length() > Fishing.HOLE_R + 0.3, "and not in the water"); await end()
func t_fish_good() -> void:
	await start(); var p := G.player; G.main.drive = true; G.fish.take(p, G.fish.at_spot("hole"), 0); var times := []; var arts := []
	for i in 5:
		times.append(await land(p, true, i % 3)); var a := line(p); arts.append(a.art)
		for k in 400: robot(p, true); await T.get_tree().physics_frame; if line(p).act == "ready": break
	T.ok(arts.all(func(x: int) -> bool: return x == 2), "leans and lets go: five watercolours %s" % [arts]); T.ok(times.max() < 13.0, "and quicker (%s)" % [times.map(func(x: float) -> String: return "%.1f" % x)]); T.ok(G.fish.seen.values().any(func(q: Dictionary) -> bool: return q.art == 2), "the book remembers the best drawing")
	# sleeps through it all: nothing is lost
	for k in 400: robot(p, true); await T.get_tree().physics_frame; if line(p).act == "wait": break
	var who := line(p).kind; let(p); await T.sim(30.0); T.ok(line(p).act == "bite" and line(p).kind == who and line(p).miss == 2, "nobody presses for half a minute: the same fish is still there, and waits"); await end()

# ---------------------------------------------------------------- pictures
func scene(n := 1, tod := 0.12) -> void: await start(n, 5); G.cfg.time = 1 if tod < 0.3 else 3; G.world.set_time(tod); G.main.drive = true; G.main.photo = false; G.ui.list_p.visible = false; G.days.n = 3
## Goes on by itself until `act`, and then so many seconds more.
func until(p: Player, act: String, more := 0.0, good := true, band := 0) -> void:
	for k in 4000: robot(p, good, band); await T.get_tree().physics_frame; if line(p).act == act: break
	for k in int(more * 60.0):
		if act != "hold": robot(p, good, band)
		await T.get_tree().physics_frame
func s_hole() -> void: await scene(); var p := G.player; var q := Fishing.HOLE; p.position = G.world.at(q.x + 4.2, q.z + 1.6); p.cam_yaw = G.yaw_of(q - p.position) + 0.25; p.yaw = p.cam_yaw; p.cam_pitch = -0.32; await T.wait(2.0)
func s_sit() -> void: await scene(); var p := G.player; G.fish.take(p, G.fish.at_spot("hole"), 0); await T.sim(2.0); await T.wait(0.3)
func s_nighthole() -> void: await scene(1, 0.62); var p := G.player; G.fish.take(p, G.fish.at_spot("hole"), 0); await until(p, "wait", 1.5); await T.wait(0.3)
func s_bite() -> void: await scene(); var p := G.player; G.fish.take(p, G.fish.at_spot("hole"), 0); await until(p, "bite", 0.3); await T.wait(0.1)
func s_held() -> void: await scene(); var p := G.player; G.fish.take(p, G.fish.at_spot("hole"), 0); G.days.n = 3; await until(p, "hold", 2.0, true, 1); await T.wait(0.3)
func s_leap() -> void: await scene(); var p := G.player; G.fish.take(p, G.fish.at_spot("hole"), 0); await until(p, "leap", 0.55, true, 1); await T.wait(0.05)
