class_name Downhill
extends Node
## "The Long Way Down": the mini game on Grandfather Hill. Whoever is at the top goes together: three, two, one, and down between the flags to the gate at the
## bottom. Every flag gate gives a little push, and one after the other they ring higher and higher. Jumps, turns in the air and grabs push as well.
## House rules: nobody loses. Everybody hears what they did best, and it is true. Your own best run comes along as a figure of light, if you want company.
## Nothing runs out and nothing waits for a certain day. The way back up is the lift, or a blink.

const FRIENDS := {"Wren": ["skis", 1.02, "Race you. Loser carries the cocoa."], "Pip": ["sled", 0.97, "I'm going FIRST! Or second! I'm GOING!"], "Juniper": ["board", 0.98, "Ready? The snow is."], "Otis": ["skis", 0.93, "I take the long curves. You see more."], "Bram": ["sled", 0.95, "I don't brake. I've never learnt how."]}
const START := 424.0; const GOAL := 30.0; const MOST := 4
var act := ""                    # "", count, run, done
var racers: Array = []; var t := 0.0; var clock := 0.0; var gates: Array = []; var best := {}; var gear := {}; var runs := 0; var been := false; var ghosts := {}; var said := ""
var _count := 0; var _after := 0.0; var _ghost := {}; var _flags: Array = []; var _save := 0.0

func setup() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; for g: Array in Peak.info.get("gates", []): gates.append([float(g[0]), float(g[1])])
	var f := FileAccess.open("user://downhill.dat", FileAccess.READ); if f: var d: Variant = f.get_var(); if d is Dictionary: for k: Variant in d: if k is String and d[k] is PackedFloat32Array and (d[k] as PackedFloat32Array).size() < 9000: ghosts[k] = d[k]
func kind_of(k: Kid) -> String: return gear.get(str((k as Player).peg), "skis") if k is Player else FRIENDS.get(k.kname, ["skis"])[0]
func next_kind(p: Player) -> void:
	var i := (Glide.KINDS.find(kind_of(p)) + 1) % 3; gear[str(p.peg)] = Glide.KINDS[i]; var q: Dictionary = Glide.HOW[Glide.KINDS[i]]; G.sfx.play("clink", p.position, -8.0, 0.8 + 0.1 * i); G.ui.toast("%s. %s" % [q.name, q.say], 2.5, true)
	if p.mode == "glide": Glide.on(p, Glide.KINDS[i], p.ride.yaw); p.ride.tricks.show_ = _line.bind(p)
static func top(p: Vector3) -> bool: return Peak.up(p) > 412.0 and Peak.up(p) < 455.0 and p.x < 75.0
static func gate() -> Vector3: var x := Peak.mid(START); return G.world.at(x, -50.0 - START)
static func board_at() -> Vector3: var g := gate(); return G.world.at(g.x + 7.6, g.z - 2.0)
## You have just got off the lift.
func arrived(p: Player) -> void:
	if not been: been = true; G.days.note("Went up Grandfather Hill on the lift. You can see all the way home from there."); G.main.save_game()
	p.cam_yaw = G.yaw_of(gate() - p.position); p.yaw = p.cam_yaw; if act == "": G.ui.toast("%s gets you going on your %s. %s is for another one." % [Keys.of("interact", p), Glide.HOW[kind_of(p)].name.to_lower(), Keys.of("roll", p)], 5.0)

# ---------------------------------------------------------------- what the buttons do
func offer(p: Player, last := false) -> Array: # last: nothing else is going on here, and you could always put your skis on
	if p.mode in ["lift", "queue"]: return G.lift.offer(p)
	var name_: String = Glide.HOW[kind_of(p)].name; var next_: String = Glide.HOW[Glide.KINDS[(Glide.KINDS.find(kind_of(p)) + 1) % 3]].name; var here := Peak.on(p)
	if p.mode == "glide":
		if p.ride.held: return []
		if p.ride.slow > 1.2 and p.ride._deep(p.position) > 0.3: return ["interact", "Back to the run", back.bind(p)]
		if act == "" and top(p.position) and G.flat(p.position - gate()).length() < 13.0 and p.ride.speed() < 7.0: return ["interact", "Ready? The Long Way Down", gather.bind(p), "roll", "Swap to: %s" % next_, next_kind.bind(p)]
		if G.lift.near_foot(p.position) and p.ride.speed() < 6.0: return ["interact", "Take the lift", G.lift.call_.bind(p)]
		if p.ride.speed() < 2.2 and not p.ride.air: return ["interact", "Step off", p.ride.off] + (["roll", "Swap to: %s" % next_, next_kind.bind(p)] if act == "" else [])
		return []
	if p.mode != "free": return []
	if _after > 0.0 and not here and Peak.up(p.position) > -14.0 and p.position.x > 12.0: return ["interact", "Up again, right away", again.bind(p), "roll", "Swap to: %s" % next_, next_kind.bind(p)]
	if G.lift.near_foot(p.position): return G.lift.offer(p) + ["roll", "Ride: %s" % name_, next_kind.bind(p)]
	if here and top(p.position) and G.flat(p.position - board_at()).length() < 1.7: return ["interact", "Look at the tricks", G.main.hold.bind(p, help.bind(G.main.resume)), "roll", "Swap to: %s" % next_, next_kind.bind(p)]
	if here and last: return ["interact", "%s on" % name_ if kind_of(p) != "sled" else "Climb on the sled", get_on.bind(p), "roll", "Swap to: %s" % next_, next_kind.bind(p)]
	return []
func get_on(p: Player) -> void: Glide.on(p, kind_of(p), G.yaw_of(gate() - p.position) if top(p.position) and G.flat(gate() - p.position).length() > 5.0 else _down(p.position)); p.ride.tricks.show_ = _line.bind(p); if top(p.position): p.ride.v = G.fwd(p.ride.yaw) * 2.0
static func _down(p: Vector3) -> float: var s := Peak.up(p); var a := Vector3(Peak.mid(maxf(0.0, s - 12.0)), 0, p.z + 12.0) - p; return G.yaw_of(a)
## Out of the trees, and on.
func back(k: Kid) -> void:
	var s := Peak.up(k.position); var x := Peak.mid(s); G.fx.burst(k.position + Vector3.UP * 0.4, Vector3.UP, 1.4); k.position = G.world.at(x, k.position.z); k.ride.yaw = _down(k.position); k.ride.v = G.fwd(k.ride.yaw) * 3.0; k.ride.slow = 0.0; k.ride.tumble = 0.0; k.ride.up = Vector3.UP; k.reset_physics_interpolation(); G.sfx.play("scoop", k.position, -4.0)
func again(p: Player) -> void: G.house.veil(p, func() -> void: _up_there(p))
func _up_there(p: Player) -> void:
	if p.ride: p.ride.off()
	var g := gate(); var q := g + Vector3((p.seat - 1.5) * 1.6, 0, -6.0); q = G.world.push_out(q, 0.3); p.mode = "free"; p.position = G.world.at(q.x, q.z); p.vel = Vector3.ZERO; p.reset_physics_interpolation(); get_on(p); p.ride.v = Vector3.ZERO; p.cam_yaw = p.ride.yaw; p._focus = Vector3.ZERO

## Everything there is to do, with the names of your own buttons.
func help(back_: Callable) -> void:
	var ui := G.ui; var p := G.player; var kind := kind_of(p); var v := ui._open("tricks", Control.PRESET_CENTER, Vector2.ZERO, 700); v.add_theme_constant_override("separation", 5); var h := HBoxContainer.new(); v.add_child(h); var a := ui.label("Tricks: %s" % Glide.HOW[kind].name, 28, UI.ROSE, 700); a.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(a)
	h.add_child(ui.button("Show: %s" % Glide.HOW[Glide.KINDS[(Glide.KINDS.find(kind) + 1) % 3]].name, func() -> void: next_kind(p); G.ui.hush(); help(back_), false, 17)); var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 22); g.add_theme_constant_override("v_separation", 3); v.add_child(g); var k := func(s: String) -> String: return Keys.of(s, p)
	var l := [["Hold %s, let go" % k.call("jump"), "Hop. Longer is higher"], ["Left or right, before you hop", "Winds you up: you start with a swing"], ["Left and right in the air", "Spin: 180, 360, 540 ..."]]; if kind != "sled": l.append(["Forward or back in the air", "Frontflip, backflip. With a spin: Rodeo, Cork"])
	var n: Dictionary = Tricks.GRABS[kind]; for q: Array in [["a", "throw"], ["b", "pack"], ["c", "interact"], ["d", "roll"]]: l.append(["%s in the air" % k.call(q[1]), n[q[0]]])
	l.append(["Two of them at once", "%s, %s, %s ..." % [n.ab, n.ac, n.bd]]); if kind != "sled": l.append(["Hold %s on the snow" % k.call("pack"), "Butter. Forward: on the nose, back: on the tail"]); l.append(["Left and right on a butter", "Turns you on the spot. %s pops you out of it" % k.call("jump")])
	l.append(["One thing after the other", "A line. It counts times as many things as it has"])
	for q: Array in l: g.add_child(ui.label(q[0], 17, UI.INK, 700)); g.add_child(ui.label(q[1], 17, UI.INK, 500))
	if ghosts.keys().any(func(q: String) -> bool: return q.begins_with("%d_" % p.peg)): v.add_child(ui.button("Your best run comes along: %s" % ("yes" if G.cfg.get("ghost", true) else "no"), func() -> void: G.cfg.ghost = not G.cfg.get("ghost", true); G.main.save_cfg(); help(back_), false, 18))
	v.add_child(ui.button("Back", back_, true)); ui._back = back_; ui._focus(v.get_child(-1))

# ---------------------------------------------------------------- a run together
func gather(_p: Player = null) -> void:
	if act != "": return
	racers.clear(); for p in G.players: if top(p.position) and p.mode in ["free", "glide"]: _enter(p)
	if racers.is_empty(): return
	if G.cfg.get("rivals", true): # somebody who happens to be about keeps you company
		var free: Array = G.main.npcs.filter(func(n: Npc) -> bool: return FRIENDS.has(n.kname) and n.mode == "free" and not n.in_fight and G.friends.who != n and n.rascal <= 0.0 and n.plop <= 0.0 and G.visit.act == "" and not G.players.any(func(p: Player) -> bool: return not Peak.on(p) and p.position.distance_to(n.position) < 16.0)); free.shuffle()
		for n: Npc in free.slice(0, clampi(3 - racers.size(), 0, 2)): _enter(n)
	for i in racers.size(): var r: Dictionary = racers[i]; var k: Kid = r.k; var x := Peak.mid(START) + (i - (racers.size() - 1) * 0.5) * 2.3; k.position = G.world.at(x, -50.0 - START - 1.6); var y := G.yaw_of(Vector3(Peak.mid(START - 14.0) - Peak.mid(START), 0, 14.0)); Glide.on(k, kind_of(k), y); k.ride.held = true; k.ride.tricks.show_ = _line.bind(k); k.reset_physics_interpolation(); if k is Player: k.cam_yaw = y; k.cam_pitch = -0.16; k._focus = Vector3.ZERO
	act = "count"; t = 0.0; _count = 4; clock = 0.0; runs += 1; _ghosts(); G.sfx.play("bell", gate() + Vector3.UP * 3, 0.0); var f: Array = racers.filter(func(r: Dictionary) -> bool: return r.k is Npc); if not f.is_empty(): f[0].k.say(FRIENDS[f[0].k.kname][2], 3.0)
func _enter(k: Kid) -> void:
	if k is Npc: k.charge = -1.0; k.mug = 0.0
	racers.append({"k": k, "t": 0.0, "done": false, "gates": 0, "next": 0, "row": 0, "best_row": 0, "air": 0.0, "best_line": 0, "line_name": "", "trick": 0, "trick_name": "", "style": 0, "place": 0, "path": PackedFloat32Array(), "side": randf_range(-1.5, 1.5), "alley": randf() < 0.3, "early": false, "title": ""})
func racer(k: Kid) -> Dictionary:
	for r in racers: if r.k == k: return r
	return {}
## What stands in the corner: the clock, and who is ahead of you.
func dial(p: Player) -> String:
	var r := racer(p); if r.is_empty() or act not in ["run", "done"]: return ""
	if racers.size() < 2: return "%.1f" % r.t
	var s := Peak.up(p.position); var n: int = r.place if r.done else 1 + racers.filter(func(q: Dictionary) -> bool: return q != r and is_instance_valid(q.k) and (q.done or Peak.up(q.k.position) < s)).size(); return "%s   %.1f" % [["1st", "2nd", "3rd", "4th", "5th", "6th"][clampi(n - 1, 0, 5)], r.t]
## Somebody goes: up the lift, into the house, home.
func lose(k: Kid) -> void:
	var r := racer(k); if k.ride: k.ride.off()
	G.lift.leave(k); if not r.is_empty(): racers.erase(r)
	if racers.filter(func(q: Dictionary) -> bool: return q.k is Player).is_empty(): stop()
func stop() -> void:
	for r in racers: if is_instance_valid(r.k) and r.k.ride: r.k.ride.held = false; if r.k is Npc: r.k.ride.off()
	racers.clear(); act = ""; for p: Variant in _ghost: if is_instance_valid(_ghost[p].node): _ghost[p].node.queue_free()
	_ghost.clear()

var told := false; var _hint := 45.0
func step(dt: float) -> void:
	_after = maxf(0.0, _after - dt); if not told and not been and G.main.state == "play" and G.days.n > 1: # once, and never again
		_hint -= dt; if _hint < 0.0: _hint = 8.0; var p := G.players[0]; if G.ui.quiet() and p.mode == "free" and not p.in_fight and not House.here(p): told = true; G.turn(p, func() -> void: G.ui.toast("There is a lift now, behind the snowball arena. It goes up and up and up.", 7.0)); G.main.save_game()
	for k in G.kids.duplicate():
		if k.mode != "glide" or k.ride == null: continue
		if k is Player: G.be(k)
		k.ride.step(dt, _hands(k, dt))
	G.home()
	match act:
		"count":
			t += dt; var left := 3 - int(t / 0.9); if left != _count and left > 0: _count = left; G.ui.big(str(left)); G.sfx.ui("tick", -4.0, 1.0)
			if t >= 2.7:
				act = "run"; clock = 0.0; G.ui.big("Go!"); G.sfx.play("bell", gate() + Vector3.UP * 3, 2.0, 1.3)
				for r in racers: r.k.ride.held = false; r.k.ride.v = G.fwd(r.k.ride.yaw) * 2.6; r.k.ride.push = 0.6
		"run":
			clock += dt; for r in racers.duplicate(): _follow(r, dt)
			var you := racers.filter(func(r: Dictionary) -> bool: return r.k is Player); if you.is_empty(): stop(); return
			t = t + dt if you.all(func(r: Dictionary) -> bool: return r.done) else 0.0
			if t > 1.2: _results()
		"done":
			t += dt; for r in racers: if r.k is Npc and not r.done: _follow(r, dt)
			if t > 9.0 and racers.all(func(r: Dictionary) -> bool: return r.done or r.k is Player) or t > 40.0: stop()
	for r in racers: if r.k is Npc and not r.done and r.k.ride and r.k.ride.slow > 2.0 and act in ["run", "done"]: back(r.k)
	_show_ghosts()
func _follow(r: Dictionary, dt: float) -> void:
	var k: Kid = r.k; if not is_instance_valid(k) or k.ride == null: racers.erase(r); return
	var s := Peak.up(k.position); if r.done: if k is Npc and k.ride.speed() < 1.2 or k is Npc and clock - r.t > 9.0: k.ride.off(); k.act = "idle"; k.act_t = 2.0
	if r.done: return
	r.t = clock; if k is Player and (r.path as PackedFloat32Array).size() < int(clock * 5.0) * 4 + 4: r.path.append_array([k.position.x, k.position.y, k.position.z, k.ride.facing()])
	while r.next < gates.size() and s < gates[r.next][0]:
		var g: Array = gates[r.next]; var hit := absf(k.position.x - float(g[1])) < 2.25; r.next += 1
		if hit: r.gates += 1; r.row += 1; r.best_row = maxi(r.best_row, r.row); k.ride.v *= 1.0 + 0.055 / (1.0 + k.ride.speed() * 0.04); _ring(k, r.row, g)
		else: r.row = 0
	if s <= GOAL: _home(r)
func _ring(k: Kid, row: int, g: Array) -> void:
	var at := G.world.at(g[1], -50.0 - float(g[0]), 1.0); G.fx.sparkle(at, 8, Color("ffe08a")); if not k is Player: return
	var steps := [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]; var note: float = pow(2.0, steps[mini(row - 1, steps.size() - 1)] / 12.0) * 0.75; G.sfx.ui("point", -7.0, note) if not G.split.on else G.sfx.play("point", k.position, -2.0, note); G.pad.buzz(0.12, 0.05, 0.05, k)
	if row in [5, 10, 15]: G.turn(k, func() -> void: G.ui.toast("%d gates in a row!" % row, 1.2, true))
## The line you are on, small and at the bottom; gold when it is counted.
func _line(s: String, done: bool, k: Kid) -> void:
	if not is_instance_valid(k) or k.ride == null: return
	if done and k.ride.tricks.total > 0: G.fx.sparkle(k.position + Vector3.UP * 0.5, clampi(8 + k.ride.tricks.best / 60, 8, 34)); k.cheer = 0.8 if not k.ride.air else 0.0
	if not k is Player: return
	if done: G.sfx.play("gold", k.position, -7.0, 1.0)
	else: G.sfx.play("point", k.position, -9.0, 0.9 + 0.12 * minf(k.ride.tricks.line.size(), 6.0))
	G.turn(k, func() -> void: G.ui.toast(s, 1.8 if done else 1.2, true))
func _home(r: Dictionary) -> void:
	r.done = true; r.t = clock; if r.k.ride: var q: Tricks = r.k.ride.tricks; q.bank(); r.style = q.total; r.trick = q.single; r.trick_name = q.single_name; r.best_line = q.best; r.line_name = q.best_name; r.air = r.k.ride.air_best
	r.place = racers.filter(func(q: Dictionary) -> bool: return q.done).size(); var k: Kid = r.k; k.cheer = 2.2; G.fx.sparkle(k.position + Vector3.UP, 24, Color("ffe08a")); G.sfx.play("yay", k.position, -4.0, k.look.pitch if k.look.has("pitch") else 1.0)
	if k is Player: G.sfx.play("bell", k.position, -4.0, 1.2); G.main.task("downhill"); G.days.peak("down", k.ride.top)

# ---------------------------------------------------------------- at the bottom
func _results() -> void:
	act = "done"; t = 0.0; _after = 45.0; var you: Array = racers.filter(func(r: Dictionary) -> bool: return r.k is Player); _titles(you)
	for r: Dictionary in you:
		var p: Player = r.k; var key := "%d_%s" % [p.peg, p.ride.kind if p.ride else kind_of(p)]; var had: float = best.get(key, 0.0); var news: bool = had <= 0.0 or r.t < had
		if news: best[key] = snappedf(r.t, 0.01); ghosts[key] = r.path; _write()
		var l := PackedStringArray(); if racers.size() > 1: l.append("%s down" % ["First", "Second", "Third", "Fourth", "Fifth", "Sixth"][clampi(r.place - 1, 0, 5)])
		l.append("your fastest so far" if news and had > 0.0 else ("your first time" if had <= 0.0 else "your best is %.1f" % had)); l.append("%d of %d gates" % [r.gates, gates.size()]); G.goods.pay("down", 1); var line := ", ".join(l); line = line[0].to_upper() + line.substr(1) + "."
		if r.best_line > 0: # and what you did on the way
			var lk := "line_%d" % p.peg; var record: bool = r.best_line > float(best.get(lk, 0.0)); if record: best[lk] = float(r.best_line)
			line += " %d for tricks%s." % [r.style, ", with your best line ever" if record and r.best_line > 400 else ""]
		if r.title != "": line += "\n" + r.title
		G.turn(p, func() -> void: G.ui.banner("%.1f seconds" % r.t, line, 8.0))
	G.main.save_game(); var f: Array = racers.filter(func(r: Dictionary) -> bool: return r.k is Npc and r.done); if not f.is_empty(): var n: Npc = f[0].k; var ahead: bool = you.any(func(r: Dictionary) -> bool: return r.t < f[0].t); n.say("You were faster. I had the nicer curves." if ahead else "I was down first! I waited, though. That counts, too.", 4.0)
## One thing for everybody, and only what is true: the best of all of you at something, or something worth telling.
func _titles(you: Array) -> void:
	var left := you.duplicate(); var give := func(by: Callable, text: Callable) -> void:
		if left.is_empty(): return
		var b: Dictionary = left.reduce(func(a: Dictionary, c: Dictionary) -> Dictionary: return c if by.call(c) > by.call(a) else a); if by.call(b) <= 0.0 or you.any(func(o: Dictionary) -> bool: return o != b and by.call(o) >= by.call(b)): return
		b.title = text.call(b); left.erase(b)
	give.call(func(r: Dictionary) -> float: return r.best_line if r.best_line > 500 else 0, func(r: Dictionary) -> String: return "The line of the day: %s." % r.line_name)
	give.call(func(r: Dictionary) -> float: return r.trick, func(r: Dictionary) -> String: return "Best trick: %s." % r.trick_name)
	give.call(func(r: Dictionary) -> float: return r.gates, func(r: Dictionary) -> String: return "The cleanest line: %d gates in a row." % r.best_row if r.best_row > 2 else "The most gates.")
	give.call(func(r: Dictionary) -> float: return r.air, func(r: Dictionary) -> String: return "The longest jump: %.1f seconds of sky." % r.air)
	give.call(func(r: Dictionary) -> float: return r.k.ride.top if r.k.ride else 0.0, func(r: Dictionary) -> String: return "The fastest of all: %d km/h." % roundi(r.k.ride.top * 3.6))
	give.call(func(r: Dictionary) -> float: return r.k.ride.tumbles if r.k.ride else 0, func(r: Dictionary) -> String: return "Took the most snow home.")
	for r: Dictionary in left: r.title = "Went %d km/h, and saw the most of the way." % roundi((r.k.ride.top if r.k.ride else 0.0) * 3.6)
func _write() -> void:
	var f := FileAccess.open("user://downhill.dat", FileAccess.WRITE); if f: f.store_var(ghosts)

# ---------------------------------------------------------------- hands
func _hands(k: Kid, dt: float) -> Dictionary:
	if k is Player: var p: Player = k; var mv: Vector2 = G.party.steer(p); return {"steer": mv.x, "tuck": p.on("run") or mv.y < -0.55, "brake": p.on("crouch") or mv.y > 0.55, "hop": p.on("jump"), "go": mv.y < -0.3, "pitch": mv.y if absf(mv.y) > 0.3 else 0.0, "a": p.on("throw"), "b": p.on("pack"), "c": p.on("interact"), "d": p.on("roll")}
	var r := racer(k); return _mind(k, r, dt)
## How a friend goes down: looks ahead along the run, aims for the gates, hops off the jumps, and never gets too far away from you.
func _mind(k: Kid, r: Dictionary, _dt: float) -> Dictionary:
	var g: Glide = k.ride; var s := Peak.up(k.position); var sp := g.speed(); var head := wrapf(g.yaw - PI, -PI, PI)      # 0 is straight down the hill
	if s < GOAL + 4.0: return {"steer": clampf((head - atan2(38.0 + 3.0 * float(r.get("side", 0.0)) - k.position.x, 14.0)) * 2.5, -1.0, 1.0), "brake": s < 14.0}
	if g.air: # hands still, unless it is for show
		var show_ := g.kind != "sled" and fposmod(float(r.get("side", 0.0)) * 7.3 + float(r.next) * 0.37, 1.0) < 0.3; var hold := g.air_t > 0.25 and g.air_t < 0.75
		return {"steer": signf(r.get("side", 1.0)) if show_ and g.air_t > 0.23 and absf(g.spun) < 2.5 and g.air_t < 0.9 else 0.0, "a": hold and r.get("side", 0.0) > 0.0, "b": hold and r.get("side", 0.0) <= 0.0}
	var ahead := 5.0 + 0.55 * sp; var x := Peak.mid(s - ahead) + float(r.get("side", 0.0)); var i: int = r.get("next", 0)
	if r.get("alley", false) and s - ahead > Peak.alley[0] - 4.0 and s - ahead < Peak.alley[Peak.alley.size() - 2] + 2.0: x = Peak.side(s - ahead)
	elif i < gates.size() and s - gates[i][0] < 26.0: x = lerpf(x, gates[i][1], 0.75); ahead = maxf(4.0, s - gates[i][0])
	var turn := clampf((head - atan2(x - k.position.x, ahead)) * 3.0, -1.0, 1.0)
	var you := INF; for q in racers: if q.k is Player: you = minf(you, Peak.up(q.k.position) - s)
	var pace: float = FRIENDS.get(k.kname, ["", 1.0])[1]; var gap := clampf(you / 30.0, -1.0, 1.0) if you < INF else 0.0      # behind you: gap < 0
	return {"steer": turn, "tuck": gap < 0.35 * pace and absf(turn) < 0.5, "brake": gap > 0.8 and sp > 8.0, "hop": _near_lip(s, k.position.x), "go": true}
static func _near_lip(s: float, x: float) -> bool:
	for j: Array in Peak.info.jumps: if absf(x - float(j[1])) < float(j[3]) and s > float(j[0]) + 1.3 and s < float(j[0]) + 7.0: return true
	return false

# ---------------------------------------------------------------- your own best run
func _ghosts() -> void:
	if not G.cfg.get("ghost", true): return
	for r in racers:
		if not r.k is Player: continue
		var p: Player = r.k; var key := "%d_%s" % [p.peg, kind_of(p)]; if not ghosts.has(key) or (ghosts[key] as PackedFloat32Array).size() < 40: continue
		var n := PeakBuild.shade(kind_of(p)); n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; add_child(n); for m: Node in n.find_children("*", "MeshInstance3D", true, false): (m as MeshInstance3D).layers = 1 << (10 + p.seat); (m as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_ghost[p] = {"node": n, "path": ghosts[key]}; n.visible = false
func _show_ghosts() -> void:
	for p: Variant in _ghost.keys():
		var g: Dictionary = _ghost[p]; var n: Node3D = g.node; if not is_instance_valid(n): _ghost.erase(p); continue
		var a: PackedFloat32Array = g.path; var f := clock * 5.0; var i := int(f); n.visible = act == "run" and (i + 1) * 4 + 3 < a.size() and is_instance_valid(p) and n.position.distance_to(p.position) > 1.6; if (i + 1) * 4 + 3 >= a.size(): continue
		f -= i; n.position = Vector3(a[i * 4], a[i * 4 + 1], a[i * 4 + 2]).lerp(Vector3(a[i * 4 + 4], a[i * 4 + 5], a[i * 4 + 6]), f); n.rotation.y = lerp_angle(a[i * 4 + 3], a[i * 4 + 7], f)

func dump() -> Dictionary: return {"best": best.duplicate(), "gear": gear.duplicate(), "runs": runs, "been": been, "told": told}
func restore(d: Dictionary) -> void:
	stop(); best = {}; for k: Variant in d.get("best", {}): if k is String: best[k] = float(d.best[k])
	gear = {}; for k: Variant in d.get("gear", {}): if k is String and d.gear[k] in Glide.KINDS: gear[k] = d.gear[k]
	runs = int(d.get("runs", 0)); been = bool(d.get("been", false)); told = bool(d.get("told", false)); _after = 0.0
