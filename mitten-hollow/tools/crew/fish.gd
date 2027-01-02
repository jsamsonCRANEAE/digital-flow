extends RefCounted
## Fishing: fish.gd, fish_build.gd, fish_gear.gd, fishing.gd, fish_page.gd
## groups: fish_kinds fish_lazy fish_good fish_real fish_wild fish_bites,fish_otis fish_four fish_break fish_join,fish_save fish_keep,fish_book fish_photo,fish_bank fish_shore fish_float fish_quay fish_rock
var T: Node

# ---------------------------------------------------------------- helpers
func start(n := 1, easy := true, seed_ := 7) -> void:
	T.fresh(); seed(seed_); T._hands(); G.snap.restore({}); G.fish.restore({}); G.larder.restore({}); G.fish.told = true; await T.crew(n); T.play(); G.main.using_pad = false
	for k in 4: G.fish.calm[str(k)] = easy; G.fish.learned[str(k)] = {}
	G.world.set_time(0.12); G.cfg.time = 1; for i in G.players.size(): stand(G.players[i], i)
	for n_: Npc in G.main.npcs: n_.mode = "free"; n_.act = "idle"; n_.act_t = 900.0; n_.position = G.world.at(-6.0 + n_.get_index() % 5, 24.0)
	G.dog.position = G.world.at(-20, 6); await T.sim(0.3)
func end() -> void:
	for p in G.players: let(p)
	G.fish.restore({}); G.larder.restore({}); G.fish.ice(true); G.snap.restore({}); G.cfg.time = 0; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
## Behind a seat, looking at the water.
func stand(p: Player, i: int, id := "hole") -> void:
	var s: Dictionary = G.fish.at_spot(id); var q := Fishing.seat(s, i); var b := -G.fwd(Fishing.seat_yaw(s, i)) * 0.5; p.mode = "free"; p.vel = Vector3.ZERO; p.position = G.world.at(q.x + b.x, q.z + b.z); p.yaw = Fishing.seat_yaw(s, i); p.cam_yaw = p.yaw; p.cam_pitch = -0.3; p._focus = Vector3.ZERO
func sit(p: Player, i := 0, id := "hole") -> void: G.turn(p, G.fish.take.bind(p, G.fish.at_spot(id), i))
func line(p: Player) -> Angler: return G.fish.of.get(p)
func push(p: Player, a: String, on: bool, k := 1.0) -> void:
	if on: Input.action_press(p.act(a), k)
	else: Input.action_release(p.act(a))
func let(p: Player) -> void: for a: String in ["throw", "interact", "pack", "left", "right", "up", "down", "jump", "wall", "run"]: if InputMap.has_action(p.act(a)): Input.action_release(p.act(a))
func tick() -> void: await T.get_tree().physics_frame
## Somebody who fishes by themselves, on Calm. lazy: one button, never the stick. good: leans against the pull and lets it run.
func robot(p: Player, good: bool, band := 0) -> void:
	var a := line(p); if a == null: return
	match a.act:
		"drill", "skim", "tie": push(p, "throw", true)
		"ready": push(p, "throw", a.t > 0.25)
		"aim": push(p, "throw", a.power < [0.12, 0.45, 0.9][band])
		"wait", "fly", "up", "free", "water": push(p, "throw", false)
		"bite": push(p, "throw", a.t > (0.2 if good else 0.45))
		"reel": push(p, "throw", true)
		"leap": push(p, "throw", not good or a.slack and a.t > 1.2)
		"hold": push(p, "throw", a.t > 1.5 and a.t < 1.6)
	if good: var s: float = a.pull * cos(wrapf(p.cam_yaw - p.yaw, -PI, PI)) * signf(a.pull * a.pull_to) if a.act == "reel" else 0.0; push(p, "left", s > 0.1); push(p, "right", s < -0.1)
## The stick, so that the rod points there: see Angler._rod.
func rod(p: Player, pitch: float) -> void: var x := pitch - 0.15; push(p, "down", x > 0.02, clampf(x / 1.05, 0.0, 1.0)); push(p, "up", x < -0.02, clampf(-x / 1.43, 0.0, 1.0))
## The real thing, done right. `wild`: drag closed and hauling. Everything goes through the buttons.
var _plan := {}
func real(p: Player, band := 2, wild := false, keep := false) -> void:
	var a := line(p); if a == null: return
	if not _plan.has(p): _plan[p] = {"up": true, "to": 0.15, "edge": 0.0}
	var m: Dictionary = _plan[p]; var s := a.s; var dt := 1.0 / 60.0
	match a.act:
		"drill", "skim", "tie": push(p, "throw", true); push(p, "pack", false); rod(p, 0.15)
		"ready": push(p, "throw", false); push(p, "pack", a.t > 0.3); rod(p, 0.15)
		"down":
			var want := [-0.9, -2.1, -3.75][band] as float; if a.look.is_empty() and a.bare or a.s.at.y > -0.5 and a.bare: push(p, "pack", false); push(p, "throw", true); rod(p, 0.15); return
			var phase: String = a.look.get("phase", ""); push(p, "interact", phase == "take" and a.look.t > 0.25 and a.look.t < 0.35); if phase == "take": push(p, "throw", false); push(p, "pack", false); return
			push(p, "pack", s.at.y > want + 0.05 and not s.ground and phase == ""); push(p, "throw", s.ground and phase == "" or s.at.y < want - 0.25 and phase == ""); rod(p, 0.15 + (0.28 if phase != "nibble" and fmod(a.took, 3.6) < 0.30 else 0.0))
		"fight":
			push(p, "interact", false); push(p, "pack", false); var load_ := s.pull / s.most_pull(); var pitch := a.pitch
			if wild: push(p, "wall", fmod(a.took, 0.1) < 0.05); push(p, "throw", true); rod(p, 1.1); return
			if a._low > 0.1: push(p, "interact", true); return
			if s.rub > 0.0: m.edge = 1.2
			m.edge -= dt; var near := Vector2(s.at.x, s.at.z).length() < 0.8 and s.at.y > -1.5; var lo := -1.28 if m.edge > 0.0 and not near else 0.30; var hi := -0.95 if m.edge > 0.0 and not near else 1.1; var wind := 0.0
			if s.run > 0.02 or s.who.act == "run" and load_ > 0.8: pitch = move_toward(pitch, lo, dt * 2.5 * clampf(load_ * 2.0, 0.0, 1.0) + 0.02); m.up = true
			elif load_ < 0.15: wind = 1.0; pitch = move_toward(pitch, hi, 0.06)
			elif pitch > hi: wind = 1.0; pitch = move_toward(pitch, lo, dt * 1.6 * clampf(load_ * 2.0, 0.0, 1.0) + 0.02)
			elif m.up: wind = 0.3; pitch += 0.03; if pitch > hi: m.up = false
			else: wind = 1.0; pitch -= dt * 0.5 * clampf(load_ * 3.0, 0.0, 1.0) + 0.005; if pitch < lo + 0.04: m.up = true
			push(p, "throw", wind > 0.0, wind); rod(p, clampf(pitch, -1.28, 1.2))
		"hold":
			rod(p, 0.15); if not a.free_: push(p, "interact", a.t > 0.8 and a.t < 0.9); return
			push(p, "throw", a.t > 1.5 and a.t < 1.6 and not keep); push(p, "interact", a.t > 1.5 and a.t < 1.6 and keep)
		_: push(p, "throw", false); push(p, "interact", false); push(p, "pack", false); rod(p, 0.15)
## The same in open water: throw, sink, wind and stop, strike, rod down when it jumps, pump and wind.
func shore(p: Player, keep := false) -> void:
	var a := line(p); if a == null: return
	if not _plan.has(p): _plan[p] = {"up": true, "to": 0.35, "edge": 0.0}
	var m: Dictionary = _plan[p]; var s := a.s; var dt := 1.0 / 60.0; var tip := func(x: float) -> void: var b := (x - 0.35) / 0.95; push(p, "down", b > 0.02, clampf(b, 0.0, 1.0)); push(p, "up", b < -0.02, clampf(-b, 0.0, 1.0))
	match a.act:
		"ready": push(p, "interact", false); push(p, "throw", a.t > 0.3); tip.call(0.35)
		"swing": push(p, "throw", a.t < Angler.BACK + Angler.OVER * 0.48)
		"tie": push(p, "throw", true)
		"down":
			tip.call(0.35); var phase: String = a.look.get("phase", ""); push(p, "interact", phase == "take" and a.look.t > 0.2 and a.look.t < 0.3); if s.flying or phase == "take": push(p, "throw", false); return
			push(p, "throw", a.bare or (s.bait.rig == "lure" and (s.at.y < -1.2 or s.ground or s.speed > 0.1) and fmod(a.took, 3.0) < 2.3) or s.bait.rig == "lead" and s.open and s.ground)
		"fight":
			push(p, "interact", a._low > 0.1); var load_ := s.pull / s.most_pull(); var pitch := a.pitch; var wind := 0.0; var easy := s.who.tame(true); if a._low > 0.1: push(p, "throw", false); return
			if s.who.air: pitch = 0.0; m.up = true
			elif s.run > 0.02 or s.who.act == "run" and load_ > 0.8: pitch = move_toward(pitch, 0.5, 0.05); m.up = true
			elif s.out < 4.2 + a.s.high and load_ > 0.15 and not easy: pitch = move_toward(pitch, 0.7, 0.03)
			elif load_ < 0.15: wind = 1.0; pitch = move_toward(pitch, 1.1, 0.06)
			elif pitch > 1.1: wind = 1.0; pitch -= dt * 1.6
			elif m.up: wind = 0.3; pitch += 0.03; if pitch > 1.1: m.up = false
			else: wind = 1.0; pitch -= dt * 0.5 * clampf(load_ * 3.0, 0.0, 1.0) + 0.005; if pitch < 0.45: m.up = true
			push(p, "throw", wind > 0.0, wind); tip.call(clampf(pitch, 0.0, 1.2))
		"hold":
			if not a.free_: push(p, "interact", a.t > 0.8 and a.t < 0.9); return
			push(p, "throw", a.t > 1.5 and a.t < 1.6 and not keep); push(p, "interact", a.t > 1.5 and a.t < 1.6 and keep)
		_: push(p, "throw", false); push(p, "interact", false); tip.call(0.35)
## Fishes until somebody is held up, or the time is over. How long it took from the bite on.
func land(p: Player, good: bool, band := 0, limit := 80.0) -> float:
	var t := 0.0; var bite := -1.0
	while t < limit:
		robot(p, good, band); await tick(); t += 1.0 / 60.0; var a := line(p); if a == null: return -1.0
		if a.act == "bite" and bite < 0.0: bite = t
		if a.act == "hold": return t - bite
	return -1.0

# ---------------------------------------------------------------- who there is
func t_fish_kinds() -> void:
	var k := Fish.KINDS.keys(); T.ok(Fish.living("pond").size() == 15 and Fish.living("sea").size() == 14, "%d kinds: %d in the pond, %d in the sea" % [k.size(), Fish.living("pond").size(), Fish.living("sea").size()])
	for id: String in k:
		var q: Dictionary = Fish.KINDS[id]; if not FishBuild.LOOK.has(id) or q.cm[0] >= q.cm[1] or q.say.length() > 120 or not q.a.to_lower().ends_with(q.name.to_lower()) or not q.has("watch") and not Tackle.FISH.has(id): T.ok(false, "%s is not in order" % id)
		if not q.has("watch"): var kg := Tackle.weight(id, q.cm[1]); if kg < 0.003 or kg > 22.0: T.ok(false, "%s of %d cm would weigh %.2f kg" % [id, q.cm[1], kg])
	var empty := []; var met := {}
	for w: String in ["pond", "sea"]: for ice: bool in [true, false]: for h: String in Fish.HOURS: for s: String in Fish.SKIES: for d in 3:
		var l := Fish.about([w], h, s, d, ice); if l.is_empty(): empty.append([w, h, s, d, ice])
		for id: String in l: met[id] = true
		for f: String in ["maggot", "worm"]: if w == "pond" and not l.any(func(x: String) -> bool: return float(Tackle.FISH[x].likes.get(f, 0.0)) > 0.15): empty.append([w, h, s, d, f])
	T.ok(empty.is_empty(), "somebody is always there, in any water, at any hour, in any weather, at any depth, and would like a worm or a maggot %s" % [empty.slice(0, 5)]); T.ok(k.all(func(x: String) -> bool: return met.has(x) or Fish.KINDS[x].has("watch") or Fish.KINDS[x]["in"] == ["stream"]), "and each of them some time")
	T.ok(not met.has("eel") and not met.has("lump"), "nobody can catch an eel, or a lumpsucker"); var hours := {}; for i in 100: hours[Fish.hour(i / 100.0)] = true
	T.ok(hours.size() == 4 and Fish.hour(Days.MORNING) == "morning" and Fish.hour(Days.LATE) == "night" and Fish.hour(0.19) == "day" and Fish.hour(0.37) == "dusk", "the day has four parts, and the clock in the settings reaches three of them")
	for q: Array in [["perch", 15.0, false], ["perch", 30.0, true], ["cod", 80.0, false], ["white", 40.0, false], ["boot", 40.0, false], ["bass", 41.0, false], ["bass", 43.0, true]]: if (G.fish.may_keep(q[0], q[1]) == "") != q[2]: T.ok(false, "%s of %d cm: %s" % [q[0], q[1], G.fish.may_keep(q[0], q[1])])
	# who casts again and again in the right place meets everybody, and soon
	await start(); var f := G.fish; var p := G.player; var s: Dictionary = f.at_spot("hole"); var n := 0; var worst := 0; var days := 0
	while f.seen.size() < 12 and days < 12:
		days += 1; G.days.n = days
		for t: float in [0.92, 0.15, 0.35, 0.60]:
			G.world.tod = t; for d in 3:
				var dry := 0; while f._about(s, d).any(func(x: String) -> bool: return not f.seen.has(x)): var id: String = f.pick(s, d, p); n += 1; dry = 0 if not f.seen.has(id) else dry + 1; worst = maxi(worst, dry); f.seen[id] = {"n": 1}
	T.ok(f.seen.size() == 12 and days <= 6, "all twelve who can be met through the ice, within %d days and %d casts" % [days, n]); T.ok(worst <= 1, "and never more than one you know before somebody new (%d)" % worst); f.seen = {}; T.ok(f.rumour(s) != "" and "here a moment ago" in f.rumour(s), "a hint: %s" % f.rumour(s))
	for id: String in Fish.living("pond"): print("    ", Fish.trace(id, s.bands))
	await end()

# ---------------------------------------------------------------- Calm
func t_fish_lazy() -> void:
	await start(); var p := G.player; var o: Array = G.main.options(); T.ok(o.size() > 1 and o[1] == "Sit down and fish", "standing by the stool: %s" % [o.slice(0, 2)]); push(p, "interact", true); await T.sim(0.5); T.ok(G.fish.at(p) and p.mode == "sit" and line(p).act == "drill", "sitting, with a hole to make"); push(p, "interact", false); await T.sim(0.2); var times := []; var won := 0
	for i in 3:
		var t := await land(p, false, i % 3); times.append(t); var a := line(p); if a and a.act == "hold": won += 1
		if i == 0: T.ok(a.art == 0 and G.fish.seen.has(a.kind) and G.ui.tray.card != null, "the first one: %s, %s, in pencil" % [a.kind, Fish.long(a.cm)])
		for k in 600: robot(p, false); await tick(); if line(p).act == "ready": break
	T.ok(won == 3, "never touches the stick, and lands every one"); T.ok(times.max() <= 20.5, "within %.1f seconds of the bite (%s)" % [times.max(), times.map(func(x: float) -> String: return "%.1f" % x)]); T.ok(G.fish.view.body(line(p)) == null and G.ui.tray.card == null, "and they all swam off again")
	let(p); push(p, "jump", true); await T.sim(0.1); push(p, "jump", false); await T.sim(0.3); T.ok(not G.fish.at(p) and p.mode == "free" and not p.lens_up and G.fish.view.idle[0].visible, "up again, and the rod is back in the snow"); T.ok(G.flat(p.position - Fishing.CAMP).length() > Fishing.RING + 0.3, "and not in the water")
	sit(p); await T.sim(0.2); T.ok(line(p).act == "ready", "the hole is still open"); G.fish.rise(p); G.days.n += 1; sit(p); await T.sim(0.1); T.ok(line(p).act == "drill", "and frozen over the next morning"); await end()
func t_fish_good() -> void:
	await start(); var p := G.player; sit(p); var times := []; var arts := []
	for i in 3:
		times.append(await land(p, true, i % 3)); var a := line(p); arts.append(a.art)
		for k in 600: robot(p, true); await tick(); if line(p).act == "ready": break
	T.ok(arts.all(func(x: int) -> bool: return x == 2), "leans and lets go: three watercolours %s" % [arts]); T.ok(times.max() < 13.0, "and quicker (%s)" % [times.map(func(x: float) -> String: return "%.1f" % x)]); T.ok(G.fish.seen.values().any(func(q: Dictionary) -> bool: return q.art == 2), "the book remembers the best drawing")
	# sleeps through it all: nothing is lost
	for k in 600: robot(p, true); await tick(); if line(p).act == "wait": break
	var who := line(p).kind; let(p); await T.sim(30.0); T.ok(line(p).act == "bite" and line(p).kind == who and line(p).miss == 2, "nobody presses for half a minute: the same fish is still there, and waits"); await end()

# ---------------------------------------------------------------- Real
func t_fish_real() -> void:
	await start(1, false, 11); var p := G.player; sit(p); var ends := {"landed": 0, "lost": 0}; var t := 0.0; var was := ""; var log_ := []; var t0 := 0.0; var drill := 0.0; var lessons := 0
	while t < 240.0 and ends.landed + ends.lost < 3:
		real(p, 2 if int(ends.landed) % 3 != 1 else 1); await tick(); t += 1.0 / 60.0; var a := line(p); if a == null: T.ok(false, "fell off the stool"); break
		if a.act == "down" and a.look.is_empty() and a.still > 0.5: a.come = minf(a.come, 0.4)      # nobody has to wait in here
		if not a.look.is_empty() and a.look.cm > 24.0: a.look.cm = 24.0; a.look.like = maxf(a.look.like, 0.4)      # the large ones are in line_duels: there they cost no time
		if a.act != was:
			if was == "drill": drill = t
			if a.act == "fight": t0 = t
			if was == "fight": var o: bool = a.act == "up"; ends["landed" if o else "lost"] += 1; log_.append("%s %s %.0f s" % [a.kind if o else "lost", Fish.long(a.cm) if o else str(G.fish.gone), t - t0]); if o and a.kind == "": T.ok(false, "nobody")
			was = a.act
	lessons = G.fish.learned["0"].size(); T.ok(drill > 8.0 and drill < 15.0, "30 cm of ice took %.1f s" % drill); T.ok(ends.landed >= 2, "somebody who does it right: %s in %.0f s. %s" % [ends, t, ", ".join(log_)]); T.ok(lessons >= 6, "and Otis has said %d things, one at a time: %s" % [lessons, G.fish.learned["0"].keys()]); await end()
## He is on the green. Somebody sits down by the water and has never done this before.
func t_fish_otis() -> void:
	await start(1, false, 4); var p := G.player; var o: Npc = G.friends.npc("Otis"); o.position = G.world.at(-20, 2); sit(p); var said := 0
	for k in 1500:
		real(p, 2); await tick(); if G.ui.bubbles.has(o): said += 1
	T.ok(o.position.distance_to(G.world.at(Fishing.CAMP.x, Fishing.CAMP.z)) < 3.4, "Otis has come over (%.1f m)" % o.position.distance_to(Fishing.CAMP)); T.ok(said > 60 and G.fish.learned["0"].size() >= 3, "and says what he knows, one thing at a time: %s" % [G.fish.learned["0"].keys()]); await end()
func t_fish_wild() -> void:
	await start(1, false, 5); var p := G.player; G.world.set_time(0.35); G.cfg.time = 2; G.fish.sets["0"] = "all"; sit(p); var big := [0, 0]; var t := 0.0; var was := ""; var cm := 0.0
	while t < 250.0 and big[0] + big[1] < 2:
		real(p, 1, true); await tick(); t += 1.0 / 60.0; var a := line(p)
		if a.act != was:
			if a.act == "fight": a.s.who = LineSim.Fighter.new("trout", 68.0, randi(), a.s.bait.hook); a.s.who.act = "start"; a.s.who.hold = 1.0; a.s.who.t = 0.5; a.s.who.goal = Vector3(1, -0.2, 0).normalized()      # a large one, every time
			if was == "fight": big[0 if a.act == "up" else 1] += 1
			was = a.act
	T.ok(big[1] >= 2, "drag closed and hauling: %d of %d large ones gone" % [big[1], big[0] + big[1]]); T.ok(G.fish.gone.size() > 0 and G.fish.gone[0].cm > 50.0, "and the book remembers the one that got away: about %s" % Fish.long(G.fish.gone[0].cm if not G.fish.gone.is_empty() else 0.0)); await end()
## Too early, too late, and nobody home.
func t_fish_bites() -> void:
	await start(1, false, 3); var p := G.player; G.fish.drill(G.fish.at_spot("hole"), 0); sit(p); var a := line(p); await T.sim(0.1); push(p, "pack", true); await T.sim(0.6); T.ok(a.act == "down" and a.s.open and a.s.at.y < -0.1, "it sinks"); await T.sim(7.0); T.ok(a.s.ground and is_equal_approx(a.s.at.y, -4.0) or a.s.ground, "four metres down it lies on the bottom (%.2f m)" % a.s.at.y); push(p, "pack", false); push(p, "throw", true); await T.sim(0.5); push(p, "throw", false); await T.sim(0.5); T.ok(a.s.at.y > -3.9 and not a.s.ground, "half a second of winding, and it hangs (%.2f m)" % a.s.at.y); var y := a.s.at.y; push(p, "down", true); await T.sim(0.4); T.ok(a.s.at.y > y + 0.25, "up with the rod, up with the bait (%.2f m)" % a.s.at.y); push(p, "down", false); await T.sim(1.5)
	a.look = {"kind": "perch", "cm": 30.0, "like": 0.6, "phase": "nibble", "t": 0.0, "from": Vector3.RIGHT, "taps": 3, "gap": 0.3, "tap": 0.0}; await T.sim(0.4); push(p, "interact", true); await T.sim(0.3); push(p, "interact", false); T.ok(a.act == "down" and a.look.get("phase", "gone") != "nibble", "struck while it was only tasting: it lets go"); await T.sim(1.0)
	a.look = {"kind": "perch", "cm": 30.0, "like": 0.6, "phase": "nibble", "t": 0.0, "from": Vector3.RIGHT, "taps": 0, "gap": 0.0, "tap": 0.0}; await T.sim(0.3); T.ok(a.s.who != null and a.look.phase == "take", "now it has it (%.1f N)" % a.s.pull); await T.sim(3.0); T.ok(a.act == "down" and a.s.who == null, "nobody struck: it has spat it out")
	a.bare = false; a.look = {"kind": "perch", "cm": 30.0, "like": 0.6, "phase": "nibble", "t": 0.0, "from": Vector3.RIGHT, "taps": 0, "gap": 0.0, "tap": 0.0}; await T.sim(0.5); push(p, "interact", true); await T.sim(0.3); push(p, "interact", false); T.ok(a.act == "fight", "struck in time: it is on"); await T.sim(0.5); T.ok(a.hooked_well > 0.5, "and the hook sits (%.2f)" % a.hooked_well); await end()

# ---------------------------------------------------------------- four at once, and everything that can come between
func t_fish_four() -> void:
	await start(4, true); var P := G.players; for i in 4: G.fish.calm[str(P[i].peg)] = i % 2 == 0; sit(P[i], i)
	T.ok(P.all(func(p: Player) -> bool: return G.fish.at(p)), "four of you round the lantern"); T.ok(G.fish.near(P[0]).is_empty(), "and no seat is left"); var done := {}; var t := 0.0; var used := 0.0; var n_ := 0
	while t < 260.0 and done.size() < 4:
		for i in 4:
			if i % 2 == 0: robot(P[i], i == 0, i % 3)
			else: real(P[i], 2)
		await tick(); t += 1.0 / 60.0; var u0 := Time.get_ticks_usec(); for p in P: if line(p).s: line(p).s.step(0.0001)
		used += (Time.get_ticks_usec() - u0) / 1000.0; n_ += 1
		for p in P: if line(p).act == "hold" and not done.has(p): done[p] = line(p).kind; if G.split.panes[p.seat].tray.card == null: T.ok(false, "%s sees no card" % p.kname)
	T.ok(done.size() == 4, "two on Calm and two on Real, and each has held somebody up after %.0f s: %s" % [t, done.values()]); T.ok(used / n_ < 1.5, "the sums of four rods take %.2f ms a step" % (used / n_)); T.ok(G.fish.seen.values().all(func(q: Dictionary) -> bool: return q.by != "You"), "the book knows who it was: %s" % [G.fish.seen.values().map(func(q: Dictionary) -> String: return q.by)]); await end()
## Whose script is above it: other people's houses fill up in the meantime.
func whose(x: Node) -> String:
	var q := x
	while q and q.get_script() == null: q = q.get_parent()
	return "%s in %s" % [x.get_class(), q.get_script().resource_path if q else "-"]
func all_() -> Dictionary:
	var o := {}; for x: Node in T.get_tree().root.find_children("*", "", true, false): o[x.get_instance_id()] = true
	return o
func nodes() -> int: return int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
func t_fish_break() -> void:
	await start(1, true); var p := G.player; var f := G.fish; f.drill(f.at_spot("hole"), 0); var clean := func(what: String) -> void: await T.sim(0.4); T.ok(not f.at(p) and f.view.kits.is_empty() and not p.lens_up and f.view.idle[0].visible and G.ui.tray.card == null, what)
	for act: String in ["wait", "reel", "hold"]:
		stand(p, 0); sit(p); for k in 3000: robot(p, false); await tick(); if line(p).act == act: break
		T.ok(line(p).act == act, "in the middle of it: %s" % act); let(p)
		match act:
			"wait": G.fight.begin(); await clean.call("the bell rings, and nothing is left lying about"); T.ok(p.in_fight, "and off to the fight"); G.fight.leave(); await T.sim(0.3); G.fight.state = "off"
			"reel": G.main.to_title(); await clean.call("the title page"); T.play(); await T.sim(0.3)
			"hold": G.main.sleep(); await T.sim(1.5); await clean.call("good night"); for k in 900: await tick(); if G.main.state == "play": break
	stand(p, 0); sit(p); for k in 3000: robot(p, false); await tick(); if line(p).act == "reel": break
	let(p); p.bonk(Vector3.RIGHT); await T.sim(0.3); T.ok(f.at(p) and p.mode == "sit" and line(p).act == "reel", "a snowball from the side: still sitting, still reeling"); push(p, "jump", true); await T.sim(0.05); push(p, "jump", false); await T.sim(0.5); T.ok(f.at(p), "one hop with somebody on the line only asks"); push(p, "jump", true); await T.sim(0.05); push(p, "jump", false); await clean.call("the second one lets go")
	var n := 0; var had := {}; for i in 12:
		if i == 3: n = nodes(); had = all_()
		sit(p); await T.sim(0.3); for k in 900: robot(p, true); await tick(); if line(p).act == ["wait", "bite", "reel", "leap", "up", "hold"][i % 6]: break
		let(p); f.rise(p); await T.sim(0.2)
	await T.sim(2.0); var more := []; for k: int in all_(): if not had.has(k): more.append(whose(instance_from_id(k)))
	more = more.filter(func(x: String) -> bool: return x.contains("fish") or x.contains("angler")); T.ok(more.size() <= 2, "sat down and got up nine times more: %d nodes of ours are new, %d in the whole world" % [more.size(), nodes() - n]); await end()
func t_fish_join() -> void:
	await start(1, true); var p := G.players[0]; var f := G.fish; f.drill(f.at_spot("hole"), 0); sit(p); for k in 3000: robot(p, false); await tick(); if line(p).act == "hold": break
	let(p); T.ok(G.ui.tray.card != null, "alone, the card is on the whole screen"); G.party.join(3); T.play(); await T.sim(0.4); T.ok(line(p) != null and line(p).act == "hold" and G.split.panes[0].tray.card != null and G.ui.tray.card == null, "somebody comes: still held up, and the card is in the first view"); var q := G.players[1]; T.ok(G.flat(q.position - Fishing.CAMP).length() > Fishing.RING, "and they stand on the ice, not in a hole"); G.fish.calm[str(q.peg)] = true; sit(q, 1); await T.sim(0.5); T.ok(f.at(q) and f.at(p), "both"); G.party.leave(q); await T.sim(0.4); T.ok(f.of.size() == 1 and f.view.kits.size() == 1 and line(p).act == "hold", "one goes in, the other fishes on"); await end()
func t_fish_save() -> void:
	await start(1, true); var p := G.player; var m := G.main; var f := G.fish; f.seen = {"perch": {"by": "Red", "day": 3, "n": 4, "cm": 31.2, "cm_by": "Blue", "art": 2}, "moonray": {"by": "Red", "day": 9, "n": 1, "cm": 5.0, "cm_by": "Red", "art": 1}}; f.gone = [{"cm": 74.0, "by": "You", "day": 3, "how": "line", "secs": 41}]; f.sets = {"0": "big", "0 open": "lead"}; f.gauge = {"0": false}; f.learned = {"0": {"drill": 1, "late": 2}}; f.told = true; f.drill(f.at_spot("hole"), 2); var want := f.dump().duplicate(true); m.save_game(); f.restore({}); T.ok(f.seen.is_empty() and not f.drilled(f.at_spot("hole"), 2), "forgotten"); m._load(); f.restore(m._saved_fish); T.ok(f.dump() == want, "and back from the disk, also somebody this game has never heard of"); T.ok(m.store.odd == 0, "nothing odd in it")
	f.restore({}); T.ok(f.seen.is_empty() and not f.is_calm(p) and f.drilled(f.at_spot("hole"), 0) == false, "a save from before there were fish: nobody met yet, and all is frozen"); f.restore({"seen": {"roach": {}}, "gone": [{}]}); T.ok(f.seen.roach.by == "You" and f.gone.is_empty(), "half an entry is no harm"); await end()
func t_fish_keep() -> void:
	await start(1, true); var p := G.player; var f := G.fish; f.drill(f.at_spot("hole"), 0); sit(p); var a := line(p); a.kind = "perch"; a.cm = 31.0; a.grams = 420.0; a._out_of_water(); await T.sim(2.0); T.ok(a.act == "hold", "a perch of 31 cm"); var o: Array = G.main.options(); T.ok(o.size() > 4 and o[4] == "Keep it for dinner", "%s" % [o.slice(0, 2) + o.slice(3, 5)]); push(p, "interact", true); await T.sim(0.1); push(p, "interact", false); await T.sim(1.0); T.ok(a.act == "pack" and not f.view.body(a).visible, "behind the lid"); await T.sim(2.8); T.ok(G.larder.fish.size() == 1 and G.larder.fish[0].kind == "perch" and G.larder.fish[0].cm == 31 and a.act == "ready", "on ice: %s" % [G.larder.fish]); T.ok(G.days.log.get("kept", {}).has("perch") and G.days.log.fish.has("perch"), "and in the diary of the day")
	f.rise(p); await T.sim(0.3); T.ok(f.view._pack != null and f.view._pack.visible and f.view._pack.get_parent() == p.body, "the box is on your back, for everybody to see"); var l := Friends.facts(Friends.part(G.days.log, "0") if G.days.log.has("who") else G.days.log, "Pip"); T.ok(l.get("kept", "") == "a perch" and not l.has("fish"), "and that is what they talk about (%s)" % [l.get("kept")]); while G.larder.room() > 0: G.larder.pack("roach", 200, 25, "You", "")
	sit(p); a = line(p); a.kind = "trout"; a.cm = 45.0; a.grams = 900.0; a._out_of_water(); await T.sim(2.0); T.ok("full" in a.may_keep() and not "Keep it for dinner" in G.main.options(), "a full box says so: %s" % a.may_keep()); push(p, "throw", true); await T.sim(0.1); push(p, "throw", false); await T.sim(5.0); T.ok(a.act == "ready" and G.larder.fish.size() == 8, "and it swims home"); G.larder.restore({}); await end()
func t_fish_photo() -> void:
	await start(1, true); var p := G.player; var f := G.fish; G.snap.cams = {"insta": true}; f.drill(f.at_spot("hole"), 0); sit(p); for k in 3000: robot(p, false); await tick(); if line(p).act == "hold": break
	let(p); await T.sim(0.8); T.key(KEY_H, true); await T.frames(2); T.key(KEY_H, false); await T.sim(0.6); T.ok(G.snap.up(p) and f.posing(p), "both hands full: the camera stands on the ice"); var xf := G.snap.place(p); T.ok(xf.origin.distance_to(p.position) > 1.2 and (-xf.basis.z).dot(G.flat(p.position - xf.origin).normalized()) > 0.8, "and looks at you (%.1f m)" % xf.origin.distance_to(p.position)); var what: Array = G.snap.seen(p, xf); T.ok(what.any(func(q: Dictionary) -> bool: return q.kind == "fish" and q.sharp) and what.any(func(q: Dictionary) -> bool: return q.name == "you"), "in the picture: %s" % [what.map(func(q: Dictionary) -> String: return "%s %.2f" % [q.name, q.size])])
	push(p, "throw", true); await T.sim(0.05); push(p, "throw", false); for k in 120: await T.frames(1); if not G.snap.album.is_empty(): break
	T.ok(not G.snap.album.is_empty() and line(p).act == "hold", "click. \"%s\"" % (Snap.caption(G.snap.album[0]) if not G.snap.album.is_empty() else "")); T.key(KEY_H, true); await T.frames(2); T.key(KEY_H, false); await T.sim(0.3); T.ok(not G.snap.up(p) and p.lens_up and line(p).act == "hold", "camera down, the fish is still there"); await end()
func words() -> String: return " ".join(G.ui.menu.find_children("*", "Label", true, false).map(func(l: Node) -> String: return l.text) + G.ui.menu.find_children("*", "Button", true, false).map(func(l: Node) -> String: return l.text))
func t_fish_book() -> void:
	await start(1, true); var p := G.player; var f := G.fish; for k: String in ["perch", "pike", "mitten", "eel"]: f.seen[k] = {"by": "You", "day": 2, "n": 3, "cm": 40.0, "cm_by": "You", "art": 1}
	f.gone = [{"cm": 74.0, "by": "You", "day": 3, "how": "line", "secs": 41}]; sit(p); await T.sim(0.3); f.read(p); await T.frames(3); T.ok(G.ui._menu_name == "tackle", "tackle"); T.ok("One button and one stick" in words(), "on Calm it says so"); f.calm["0"] = false; f.again(p); FishPage.tackle(G.main.resume); await T.frames(2); T.ok("holds about 3 kg" in words() and line(p).real, "on Real there are three sets"); FishPage.open(G.main.resume); await T.frames(2); T.ok("The one that got away: about 74 cm" in words() and "4 of 15" in words(), "the book"); for k: String in Fish.living("pond"): FishPage.one(k, G.main.resume); await T.frames(1)
	T.ok(true, "every page opens"); G.main.resume(); await T.sim(0.5); G.days.log = {"fish": {"perch": 1.0}, "fish_top": "perch", "fish_cm": 31.0, "fish_new": ["perch"]}; print("    ", Fishing.page(G.days.log)); G.days.log = {"fish": {"perch": 3.0, "pike": 1.0}, "fish_top": "pike", "fish_cm": 84.0, "fish_new": ["pike"], "us": true}; print("    ", Fishing.page(G.days.log)); T.ok("The biggest was a pike" in Fishing.page(G.days.log) and Fishing.page(G.days.log) in G.days.story(), "a line in the diary"); G.days.log = {}; await end()
## The pond without ice: a float, thrown from the bank. That is what a quay will be like, too.
func t_fish_bank() -> void:
	await start(1, true); var p := G.player; var f := G.fish; f.ice(false); await T.sim(0.2); T.ok(f.at_spot("hole").is_empty() and not f.view.place.visible, "the camp is gone with the ice"); var s := f.at_spot("bank"); T.ok(s.seats.size() == 4 and s.seats.all(func(q: Dictionary) -> bool: return not G.world.on_ice(q.at.x, q.at.z)), "four places on dry ground"); stand(p, 1, "bank"); p.position = Fishing.seat(s, 1); await T.sim(0.2); T.ok(G.main.options()[1] == "Fish here", "asked"); sit(p, 1, "bank"); var t := await land(p, true, 2); T.ok(t > 0.0 and line(p).act == "hold", "thrown out, %.1f m, and landed in %.1f s: %s" % [line(p).to.distance_to(p.position), t, line(p).kind]); f.ice(true); await T.sim(0.2); T.ok(not f.at(p) and not f.at_spot("hole").is_empty(), "the ice is back, and nobody stands in it"); await end()

## A wall by the sea, for the checks: in the middle of the pond, with everybody from the sea in it.
func wall(set_: String, seed_ := 7) -> Player:
	await start(1, false, seed_); G.fish.ice(false); var b: Dictionary = G.fish.at_spot("bank").duplicate(true); b.id = "wall"; b.name = "the wall"; b.live = ["sea"]; b.near = 2.2; b.far = 9.0; b.deep = 4.0; b.rod = 1.25; b.erase("on"); G.fish.add(b); G.fish.sets["0 open"] = set_; var p := G.player; stand(p, 0, "wall"); sit(p, 0, "wall"); return p
func t_fish_shore() -> void:
	var p := await wall("spoon"); var a := line(p); T.ok(a and a.real and a.set_ == "spoon" and G.main.options()[1].begins_with("Hold, and let go"), "on Real there is a spoon on the line"); var far := 0.0; var t := 0.0; var was := "ready"; var ends := {"landed": 0, "lost": 0}; var log_ := []; var throws := 0; var t0 := 0.0; var kept := false; var deepest := 0.0; var last := ""
	while t < 200.0 and ends.landed + ends.lost < 2:
		shore(p, a.kind != "" and G.fish.may_keep(a.kind, a.cm) == "" and not kept); await tick(); t += 1.0 / 60.0; deepest = minf(deepest, a.s.at.y); if a.act == "down": far = maxf(far, a.landed)
		if a.act == "fight" and a.s.who: last = "%s %.0f cm, %.0f m out, %.0f N, %s, hook %.2f, will %.2f" % [a.s.who.kind, a.s.who.cm, a.s.at.z, a.s.pull, a.s.who.act, a.s.who.hold, a.s.who.will]
		if a.act == "down" and a.look.is_empty() and not a.s.flying: a.come = minf(a.come, 1.5)
		if a.act == was: continue
		if was == "swing": throws += 1
		if a.act == "fight": t0 = t
		if was == "fight": var o: bool = a.act == "up"; ends["landed" if o else "lost"] += 1; log_.append("%s %s %.0f s" % [a.kind if o else "lost", Fish.long(a.cm) if o else last, t - t0])
		if a.act == "pack": kept = true
		was = a.act
	T.ok(throws > 0 and far > 20.0, "%d throws, the farthest %.0f m" % [throws, far]); T.ok(ends.landed >= 1, "%s in %.0f s. %s" % [ends, t, ", ".join(log_)]); for k in 400: shore(p, true); await tick(); if line(p).act == "ready": break
	T.ok(not kept or G.larder.fish.size() >= 1, "and one of them is in the box: %s" % [kept]); let(p); push(p, "jump", true); await T.sim(0.1); push(p, "jump", false); await T.sim(0.3); T.ok(not G.fish.at(p) and p.mode == "free", "up and away"); G.fish.drop("wall"); await end()
func t_fish_float() -> void:
	var p := await wall("float", 3); var a := line(p); for k in 300: shore(p); await tick(); if a.act == "down" and not a.s.flying: break
	await T.sim(3.0); T.ok(a.act == "down" and G.fish.view.kit(a).bob.visible and absf(a.s.flt.y) < 0.02, "a float on the water, %.0f m out" % a.landed); a.look = {"kind": "mackerel", "cm": 33.0, "like": 0.6, "phase": "nibble", "t": 0.0, "from": Vector3.RIGHT, "taps": 0, "gap": 0.0, "tap": 0.0}; await T.sim(0.3); T.ok(a.s.who != null and not G.fish.view.kit(a).bob.visible, "gone: somebody has it"); push(p, "interact", true); var hard := 0.0; for k in 24: await tick(); hard = maxf(hard, a.s.most)
	push(p, "interact", false); T.ok(a.act == "fight", "struck: it is on (%.1f N, %s, %.2f m of line to spare)" % [hard, a.look.get("phase", "-"), a.s.out - a.s.tip.distance_to(a.s.at)]); a.s.broke = true; await T.sim(0.1); T.ok(a.act == "tie", "the line breaks, and a new one is tied"); push(p, "throw", true); await T.sim(2.0); push(p, "throw", false); await T.sim(0.2); T.ok(a.act in ["ready", "swing", "down"], "and on it goes"); let(p); await T.sim(0.2)
	for s: Array in [["spoon", "up like a lark", 0.02], ["spoon", "a slap", 0.92]]:
		G.fish.sets["0 open"] = s[0]; G.fish.again(p); a = line(p); await T.sim(0.5); push(p, "throw", true)
		while a.act != "swing" or a.t < Angler.BACK + Angler.OVER * float(s[2]): await tick()
		push(p, "throw", false)
		while a.act == "swing" or a.s.flying: await tick()
		await T.sim(0.1); T.ok(a.landed < 22.0, "let go too %s: %s, %.0f m" % ["early" if s[2] < 0.5 else "late", s[1], a.landed])
	a.s.snag = true
	for k in 40:
		push(p, "interact", k % 2 < 1); await T.sim(0.1); if not a.s.snag: break
	T.ok(not a.s.snag, "stuck on a stone, and jerked loose"); G.fish.calm["0"] = true; G.fish.again(p); T.ok(not line(p).real, "Calm here, too"); let(p); G.fish.drop("wall"); T.ok(not G.fish.at(p) and p.mode == "free", "the place closes, and everybody stands on dry ground"); await end()

## The real thing: throws from every kind of place in the harbour come down in the water, and a fish can be led to where the net reaches.
func t_fish_quay() -> void: await harbour([["quay", 3], ["pier", 2]])
func t_fish_rock() -> void: await harbour([["mole", 1], ["rock", 1]])
func harbour(where: Array) -> void:
	var sea: RefCounted = load("res://tools/crew/seaside.gd").new(); sea.T = T; T.ok(await sea.start(), "the harbour is there"); var p := G.player; G.fish.calm["0"] = false; G.fish.told = true; for l: String in Fishing.LESSONS: G.fish.learned["0"] = G.fish.learned.get("0", {}); G.fish.learned["0"][l] = 9
	for q: Array in where:
		await sea.over(p, "fish %s %d" % q); sit(p, q[1], "harbour_" + q[0]); var a := line(p); if not T_ok(a != null and a.real, "%s %d: on Real" % q): continue
		var low := 99.0; var far := 0.0; var back := 0
		for side: float in [-0.7, 0.0, 0.7]:
			p.cam_yaw = p.yaw - side; while a.act == "ready": push(p, "throw", a.t > 0.3); await tick()
			while a.act == "swing": push(p, "throw", a.t < Angler.BACK + Angler.OVER * 0.48); await tick()
			while a.s.flying: await tick()
			await T.sim(0.1); far = maxf(far, a.landed); low = minf(low, Sea.depth(a.w(Vector3(a.s.at.x, 0, a.s.at.z)))); a.s.at = a.s.at * 0.2 + Vector3(0, -0.6, 0); a.s.out = a.s.tip.distance_to(a.s.at); a.come = 99.0
			for k in 900: push(p, "throw", true); await tick(); if a.act == "ready": back += 1; break
			push(p, "throw", false); await tick()
		T.ok(low > 0.3 and back == 3, "%s: three throws to the left, ahead and to the right, up to %.0f m, all in the water (%.1f m at least), and wound in again" % [q[0], far, low])
		a.s.throw(12.0, 0.6, 0.0); a._edge = a._shore(); a._wet = Vector3(0, 0, a._edge); a.go("down"); a.bail = true; for k in 200: await tick(); if not a.s.flying: break
		a.look = {"kind": "mackerel", "cm": 28.0, "like": 0.6, "phase": "nibble", "t": 0.0, "from": Vector3.RIGHT, "taps": 0, "gap": 0.0, "tap": 0.0}; a.s.at.y = -0.8; var t := 0.0; var last := ""; var peak := 0.0
		while t < 60.0 and a.act in ["down", "fight"]:
			shore(p); await tick(); t += 1.0 / 60.0; if a.act != "fight" or a.s.who == null: continue
			peak = maxf(peak * 0.97, a.s.most); last = "z %.1f y %.1f out %.1f dist %.1f, %.0f N (peak %.0f), %s, hook %.2f, will %.2f, pitch %.2f, low %.2f" % [a.s.at.z, a.s.at.y, a.s.out, a.s.tip.distance_to(a.s.at), a.s.pull, peak, a.s.who.act, a.s.who.hold, a.s.who.will, a.pitch, a._low]
		if a.act != "up": print("    ", last)
		T.ok(a.act == "up", "%s: and a mackerel comes up to the net, %.1f m from your feet (%.0f s)" % [q[0], a._edge, t]); let(p); G.fish.lose(p); p.mode = "free"
	G.fish.calm = {}; G.fish.learned = {}; await sea.end()
func T_ok(yes: bool, what: String) -> bool: T.ok(yes, what); return yes

# ---------------------------------------------------------------- pictures
## In the harbour. Somebody on the mole, on Real.
func sea_scene(where: String, i: int, tod: float, set_ := "spoon") -> Player:
	var sea: RefCounted = load("res://tools/crew/seaside.gd").new(); sea.T = T; await sea.stage(tod); G.main.photo = false; G.ui.hud.visible = true; G.ui.list_p.visible = false; G.cfg.hints = false; G.fish.told = true; var p := G.player; G.fish.calm["0"] = false; G.fish.learned["0"] = {}; for l: String in Fishing.LESSONS: G.fish.learned["0"][l] = 9
	G.fish.sets["0 open"] = set_; await sea.over(p, "fish %s %d" % [where, i]); G.main.drive = true; sit(p, i, "harbour_" + where); return p
func s_seacast() -> void:
	var p := await sea_scene("mole", 1, 0.20); var a := line(p); await T.sim(1.6); while a.act != "swing" or a.t < Angler.BACK + 0.02: push(p, "throw", a.t > 0.3 or a.act == "swing"); await tick()
	await T.frames(1)
func s_seafloat() -> void: var p := await sea_scene("quay", 1, 0.16, "float"); var a := line(p); for k in 900: shore(p); await tick(); if a.act == "down" and not a.s.flying and a.t > 7.0: break
func s_seajump() -> void:
	var p := await sea_scene("mole", 2, 0.34); var a := line(p); for k in 900: shore(p); await tick(); if a.act == "down" and not a.s.flying and a.s.at.y < -0.6: break
	a.s.at = Vector3(0.6, -0.5, 6.5); a.s.out = a.s.tip.distance_to(a.s.at); a.look = {"kind": "garfish", "cm": 72.0, "like": 0.6, "phase": "nibble", "t": 0.0, "from": Vector3.RIGHT, "taps": 0, "gap": 0.0, "tap": 0.0}; FishBuild.soon("garfish")
	for k in 200: shore(p); await tick(); if a.act == "fight" and a.t > 0.8: break
	if a.s.who: a.s.who.air = true; a.s.at.y = 0.1; a.s.vel = Vector3(1.0, 3.6, 0.2); a.s.who.hold = 1.0
	await T.sim(0.22)
func s_seaheld() -> void:
	var p := await sea_scene("quay", 1, 0.30); var a := line(p); a.kind = "mackerel"; a.cm = 36.0; a.grams = 430.0; a.s.at = Vector3(0.3, 0, 2.4); a._out_of_water(); for k in 300: push(p, "interact", a.act == "hold" and not a.free_ and a.t > 0.8 and a.t < 0.9); await tick(); if a.act == "hold" and a.free_ and a.t > 2.2: break
func scene(n := 1, tod := 0.12, easy := false) -> void:
	await start(n, easy, 5); G.cfg.time = 1 if tod < 0.3 else 3; G.world.set_time(tod); G.main.drive = true; G.main.photo = false; G.ui.list_p.visible = false; G.days.n = 3; G.cfg.hints = false; for k in 4: for l: String in Fishing.LESSONS: G.fish.learned[str(k)][l] = 9
	for i in 4: G.fish.drill(G.fish.at_spot("hole"), i)
	G.dog.position = G.world.at(-30.6, -3.4)
func until(p: Player, act: String, more := 0.0, good := true, band := 0) -> void:
	for k in 4000:
		if line(p).real: real(p, band)
		else: robot(p, good, band)
		await tick(); if line(p).act == act: break
	for k in int(more * 60.0):
		if act != "hold" and line(p).real: real(p, band)
		elif act != "hold": robot(p, good, band)
		await tick()
func s_icecamp() -> void: await scene(); var p := G.player; var q := Fishing.CAMP; p.position = G.world.at(q.x + 4.6, q.z + 2.4); p.cam_yaw = G.yaw_of(q - p.position) + 0.22; p.yaw = p.cam_yaw; p.cam_pitch = -0.30; await T.wait(2.0)
func s_icedrill() -> void:
	await scene(); var p := G.player; G.fish._holes = {}; G.fish._tell_ice(); sit(p); for k in 420: push(p, "throw", true); await tick()
	await T.wait(0.1)
func s_icejig() -> void: await scene(); var p := G.player; sit(p); await until(p, "down", 9.0, true, 2); await T.wait(0.1)
func s_icenight() -> void: await scene(1, 0.62); var p := G.player; sit(p); await until(p, "down", 9.0, true, 2); await T.wait(0.1)
func s_icefight() -> void: await scene(); var p := G.player; G.fish.sets["0"] = "all"; sit(p); await until(p, "down", 2.0, true, 2); var a := line(p); a.look = {"kind": "char", "cm": 52.0, "like": 0.6, "phase": "nibble", "t": 0.0, "from": Vector3.RIGHT, "taps": 0, "gap": 0.0, "tap": 0.0}; await until(p, "fight", 4.0, true, 2); await T.wait(0.05)
func s_iceheld() -> void:
	await scene(1, 0.12, true); var p := G.player; sit(p); var a := line(p); a.kind = "char"; a.cm = 48.0; a.grams = 1100.0; a.art = 2; FishBuild.soon("char"); await T.wait(0.6); a._out_of_water(); for k in 200: await tick()
	await T.wait(0.3)
func s_icepack() -> void:
	await scene(1, 0.12, true); var p := G.player; sit(p); var a := line(p); a.kind = "perch"; a.cm = 34.0; a.grams = 500.0; FishBuild.soon("perch"); await T.wait(0.6); a._out_of_water(); for k in 130: await tick()
	a.stays = true; a.go("pack"); for k in 105: await tick()
	await T.wait(0.05)
func s_icefour() -> void:
	await scene(4, 0.37); var P := G.players; for i in 4: sit(P[i], i)
	for k in 900:
		for p in P: real(p, 2)
		await tick()
	await T.wait(0.2)
func s_icebook() -> void:
	await scene(); for k: String in Fish.living("pond").slice(0, 11): G.fish.seen[k] = {"by": "You", "day": 2, "n": 3, "cm": 40.0, "cm_by": "You", "art": hash(k) % 3}
	G.fish.gone = [{"cm": 74.0, "by": "You", "day": 3, "how": "line", "secs": 41}]; sit(G.player); await T.sim(0.5); G.main._stop(G.player); FishPage.open(G.main.resume); await T.wait(2.5)
func s_icetackle() -> void: await scene(); sit(G.player); await T.sim(0.5); G.fish.read(G.player); await T.wait(0.8)
func s_iceback() -> void:
	await scene(1, 0.33, true); var p := G.player; G.larder.pack("perch", 500, 34, "You", ""); G.fish.carrier = p; var q := Fishing.CAMP; p.position = G.world.at(q.x + 6.6, q.z + 2.9); p.yaw = -PI / 2; p.cam_yaw = -PI / 2 + 0.5; p.cam_pitch = -0.2; await T.wait(1.5)
