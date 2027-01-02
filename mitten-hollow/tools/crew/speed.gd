extends RefCounted
## Speed: where the time goes, and what the frame-rate keeper does on cards nobody here owns.
## groups: speed_pace,speed_stalls speed_away,speed_feet,speed_rows,speed_bench
var T: Node

# ---------------------------------------------------------------- who costs what on the processor
var cost := {}                      # name -> PackedInt64Array of microseconds, one entry a frame
var off: Array[Node] = []           # nodes whose _process we call ourselves
var frame := {}
var total := PackedInt64Array(); var worst: Array = []

func _name(n: Object) -> String:
	var s: Script = n.get_script(); if s == null: return "engine"
	var g := s.get_global_name(); if g != &"": return g
	return s.resource_path.get_file() if s.resource_path != "" else "Builds inner"

func _tick(n: Node) -> void: pass

## One rendered frame's worth of script work, each script on its own clock.
func _turn(dt: float) -> void:
	var list: Array[Node] = []; var st: Array[Node] = [G.main]
	while not st.is_empty():
		var n: Node = st.pop_back()
		if n != T and n.get_script() != null and n.has_method("_process") and (n.is_processing() or n.has_meta("mine")) and not n.is_queued_for_deletion():
			if n.is_processing(): n.set_process(false); n.set_meta("mine", 1); off.append(n)
			list.append(n)
		st.append_array(n.get_children())
	list.sort_custom(func(a: Node, b: Node) -> bool: return a.process_priority < b.process_priority)
	for n in list:
		if not is_instance_valid(n) or not n.can_process(): continue
		var k := _name(n); var t := Time.get_ticks_usec(); n._process(dt); _add(k, Time.get_ticks_usec() - t)
func _add(k: String, us: int) -> void: frame[k] = int(frame.get(k, 0)) + us

## The same steps as Main._physics_process, in the same order, each on its own clock.
func _step(dt: float) -> void:
	var m := G.main; if G.main.get_tree().paused: return
	var c := func(k: String, f: Callable) -> void: var t := Time.get_ticks_usec(); f.call(); _add(k, Time.get_ticks_usec() - t)
	var playing: bool = m.state == "play"
	for p in G.players:
		G.be(p)
		if playing and (not m.bot or m.drive): c.call("step player.control", p.control.bind(dt))
		elif not playing: p.wish = Vector3.ZERO; p.face = NAN; p.charge = -1.0
	for n in m.npcs: G.be(G.nearest(n.position)); c.call("step npc.think", n.think.bind(dt))
	G.home()
	for k in G.kids: c.call("step kid.step", k.step.bind(dt))
	for p in G.players: G.be(p); c.call("step builds", G.builds.step.bind(p, dt))
	for s in m.sleds: G.home(); c.call("step sled", s.step.bind(dt))
	G.home(); c.call("step unicorn", G.uni.step.bind(dt)); c.call("step santa", G.santa.tick.bind(dt))
	G.home(); c.call("step balls", G.balls.step.bind(dt)); G.home(); c.call("step fight", G.fight.step.bind(dt)); c.call("step ink", G.ink._physics_process.bind(dt))

func _pct(a: PackedInt64Array, q: float) -> float: var b := a.duplicate(); b.sort(); return b[clampi(int(b.size() * q), 0, b.size() - 1)] / 1000.0

## Runs `sec` seconds of game at 60 a second. Prints milliseconds a frame: middle, 95 in 100, 99 in 100 and the worst, and the names behind them.
func profile(title: String, sec: float, each := Callable()) -> void:
	cost = {}; total = PackedInt64Array(); worst = []; off = []; var tree := T.get_tree(); var n := int(sec * 60)
	G.main.set_physics_process(false); G.ink.set_physics_process(false); var obj0 := Performance.get_monitor(Performance.OBJECT_COUNT); var mem0 := Performance.get_monitor(Performance.MEMORY_STATIC); var real := PackedInt64Array(); var last := Time.get_ticks_usec()
	for i in n:
		await tree.physics_frame; frame = {}
		if each.is_valid(): each.call(i)
		var t := Time.get_ticks_usec(); _step(1 / 60.0); await tree.process_frame; _turn(1 / 60.0)
		var now := Time.get_ticks_usec(); real.append(now - last); last = now
		var sum := 0; for k: String in frame: sum += frame[k]
		total.append(sum); worst.append([sum, i, frame])
		for k: String in frame:
			if not cost.has(k): var z := PackedInt64Array(); z.resize(n); cost[k] = z
			cost[k][i] = frame[k]
	for q in off: if is_instance_valid(q): q.set_process(true); q.remove_meta("mine")
	G.main.set_physics_process(true); G.ink.set_physics_process(true)
	print("== %s: %d frames | scripts: middle %.2f, p95 %.2f, p99 %.2f, worst %.2f ms | whole loop: middle %.2f ms | objects %+d, memory %+.0f kB | nodes %d" % [title, n, _pct(total, 0.5), _pct(total, 0.95), _pct(total, 0.99), _pct(total, 1.0), _pct(real, 0.5), Performance.get_monitor(Performance.OBJECT_COUNT) - obj0, (Performance.get_monitor(Performance.MEMORY_STATIC) - mem0) / 1024.0, Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
	var names := cost.keys(); names.sort_custom(func(a: String, b: String) -> bool: return _pct(cost[a], 0.5) + _pct(cost[a], 1.0) * 0.02 > _pct(cost[b], 0.5) + _pct(cost[b], 1.0) * 0.02)
	for k: String in names.slice(0, 11): print("     %-20s middle %.3f  p99 %.2f  worst %.2f" % [k, _pct(cost[k], 0.5), _pct(cost[k], 0.99), _pct(cost[k], 1.0)])
	worst.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for w: Array in worst.slice(0, 5):
		var ks: Array = w[2].keys(); ks.sort_custom(func(a: String, b: String) -> bool: return w[2][a] > w[2][b]); var o := ""
		for k: String in ks.slice(0, 3): o += "%s %.2f  " % [k, w[2][k] / 1000.0]
		print("     slow frame %d: %.2f ms = %s" % [w[1], w[0] / 1000.0, o])

func _arg(k: String, d: String) -> String:
	for a: String in T.args: if a.begins_with("--" + k + "="): return a.substr(k.length() + 3)
	return d
func t_speed_quiet() -> void: seed(5); T.fresh(); T.at(3, 6, 0.6); await T.sim(2.0); await profile("quiet green", 20.0)
func t_speed_lane() -> void: seed(5); T.fresh(); T.at(30, 37, -PI / 2); await T.sim(2.0); await profile("shopping lane", 20.0)
func _go(kind: int, n: int, rivals: bool) -> void:
	seed(5); T.fresh(); G.cfg.rivals = rivals; G.cfg.difficulty = 1; G.cfg.game = kind; await T.crew(n); G.fight.begin(); await T.sim(4.0)
func _play(i: int) -> void: # everybody throws at whoever is nearest, all the time
	for p in G.players:
		var o: Variant = G.fight.pick_foe(p) if G.fight.waves == null else G.fight.waves.nearest_to(p.position)
		if o == null: continue
		var to: Vector3 = o.position; p.cam_yaw = G.yaw_of(to - p.position); p.yaw = p.cam_yaw; p.ammo = 6
		if (i + p.seat * 7) % 28 == 0 and p.stun <= 0.0: p.throw_at(Balls.solve(p.hand(), to + Vector3.UP * 0.8, 17.0))
func t_speed_fight1() -> void: await _go(0, 1, false); await profile("fight, one player (6 kids)", 30.0, _play); G.fight.leave()
func t_speed_fight4() -> void: await _go(0, 4, false); print("    in the fight: ", G.kids.filter(func(k: Kid) -> bool: return k.in_fight).size()); await profile("fight, four players", 30.0, _play); G.fight.leave(); G.cfg.rivals = false; T.tidy()
func t_speed_walk4() -> void: seed(5); T.fresh(); await T.crew(4); T.spread(-3.0, 9.0); await T.sim(2.0); await profile("four players, quiet", 20.0); T.tidy()
func _wave(n: int, k: int) -> void:
	await _go(2, n, false); var w := G.fight.waves; w.n = k - 1; w._queue.clear(); for x in w.all.duplicate(): w._drop(x)
	w._rest = 0.05; w.mugs = 5; var top := [0]
	await profile("cocoa, wave %d on, %d player(s)" % [k, n], 40.0, func(i: int) -> void:
		w.mugs = maxi(w.mugs, 3); top[0] = maxi(top[0], w.all.size()); if i % 3 == 0: _play(i / 3))
	print("    most snowmen at once %d, wave now %d, balls %d" % [top[0], w.n, G.balls.live.size()]); G.fight.leave(); G.cfg.game = 0
func t_speed_wave12() -> void: await _wave(1, 12)
func t_speed_wave12x4() -> void: await _wave(4, 12); T.tidy()

# ---------------------------------------------------------------- things that happen in the middle of play, and how long they hold up one frame
func _ms(f: Callable, times := 5) -> Array:
	var a := []; for i in times: var t := Time.get_ticks_usec(); f.call(); a.append((Time.get_ticks_usec() - t) / 1000.0); await T.frames(2)
	var first: float = a[0]; a.sort(); return [a[a.size() / 2], a[-1], first]
func _first_ball() -> float: var t := Time.get_ticks_usec(); G.balls.spawn(G.player, G.player.position + Vector3.UP * 20.0, Vector3.ZERO); return (Time.get_ticks_usec() - t) / 1000.0
const MOST := 8.0      # milliseconds one thing that happens in the middle of play may take out of a single picture, on the machine that runs the checks
var _tries := 0; var _low := {}      # a busy computer only ever makes it look slower: up to three goes, and the best of them counts
func t_speed_stalls() -> void:
	T.fresh(); T.at(2, 12, 0.0); await T.sim(1.5); var p := G.player; var m := G.main; var f := G.fight; var out := {}
	for w in ["giant", "triple", "cocoa"]: out["parachute: " + w] = await _ms(func() -> void: f.launch(w, G.world.at(28, 0)); f._clear_drop())
	f.launch("cocoa", G.world.at(28, 0)); var n: Node3D = f.drop.node; await _until(func() -> bool: return n.get_children().all(_whole)); T.ok(n.get_child_count() == 2 and n.get_children().all(_whole), "a parachute and what hangs on it"); f._clear_drop()
	out["cocoa game set up"] = await _ms(func() -> void: var w := Waves.new(); f.add_child(w); w.setup(); w.queue_free())
	for k: String in Waves.KIND: await _until(func() -> bool: return G.builds._casts.has("%s %d" % [Waves.KIND[k][0], Waves.KIND[k][3]])); out["cocoa snowman: " + k] = await _ms(func() -> void: G.builds.figure(0, -300, 0, Waves.KIND[k][0], Waves.KIND[k][3]).queue_free())
	var w2 := Waves.new(); f.add_child(w2); w2.setup(); await _until(func() -> bool: return w2.find_children("*", "MeshInstance3D", true, false).all(_whole)); T.ok(w2._cups.size() == Waves.MUGS and w2.find_children("*", "MeshInstance3D", true, false).size() == Waves.MUGS + 1 and w2.find_children("*", "MeshInstance3D", true, false).all(_whole), "a kettle and five mugs"); w2.queue_free()
	out["first snowball"] = [await _first_ball()]; out["first snowball"].append_array([0.0, 0.0]); G.naughty.restore({})
	out["five stars"] = await _ms(func() -> void: G.naughty.begin(p)); await _until(func() -> bool: return _whole(G.naughty._heap)); T.ok(_whole(G.naughty._heap), "a pile of snow, ready when it is needed"); G.naughty.stop(); out["a lump of coal"] = await _ms(func() -> void: G.naughty._coal = null; G.naughty.times = 1; G.naughty.coal(), 1); await _until(func() -> bool: return _whole(G.naughty._coal)); G.naughty.restore({})
	for c: String in Gear.CAMERAS: G.snap.cams[c] = true
	G.snap.bag(p).cam = "nikon"; out["a camera comes up"] = await _ms(func() -> void: G.snap.raise_(p)); out["another camera"] = await _ms(func() -> void: G.turn(p, G.snap.next_cam.bind(p)), 9); await _until(func() -> bool: return CamBuild._held.has(p) and _whole(CamBuild._held[p])); T.ok(CamBuild._held.has(p) and _whole(CamBuild._held[p]), "something to hold"); out["a camera goes down"] = await _ms(func() -> void: G.snap.lower(p))
	out["a picture on the wall"] = await _ms(_pinned); out["all your cameras on the shelf"] = await _ms(_shelved, 3); G.snap.restore({})
	var sewn := []; for i in 3: sewn.append((await _ms(func() -> void: G.cfg.coat = (int(G.cfg.coat) + 1) % 8; m.dress_player(), 1))[0]); await _until(func() -> bool: return p._job < 0)
	sewn.sort(); out["new coat"] = [sewn[1], sewn[2], sewn[0]]; G.cfg.coat = 0; m.dress_player(false)
	G.santa.position = G.world.at(4, 20); G.santa.drop = G.world.at(4, 21); out["Santa's parcel"] = await _ms(func() -> void: G.santa._vanish()); await _until(func() -> bool: return G.santa._boxes.all(_whole)); T.ok(G.santa._boxes.size() == 5 and G.santa._boxes.all(_whole), "parcels with something in them"); G.santa.morning()
	for i in 3:
		var took := []; for again in 3: # controllers that do not exist: two complaints a child, which would take longer than the child
			if again > 0: G.party.leave(G.players.back()); await T.frames(3)
			Engine.print_error_messages = false; took.append((await _ms(func() -> void: G.party.join([3, 5, 7][i]), 1))[0]); Engine.print_error_messages = true; await _until(func() -> bool: return G.players.back()._job < 0)
		took.sort(); out["child %d joins" % (i + 2)] = [took[1], took[2], took[0]]; var q: Player = G.players.back(); await _until(func() -> bool: return q._job < 0 and _whole(m.sleds.back()._body))
		T.ok(q.body.find_children("*", "MeshInstance3D", true, false).size() > 10 and q.body.find_children("*", "MeshInstance3D", true, false).all(_whole) and _whole(m.sleds.back()._body), "dressed from top to toe, with a sled")
	T.tidy(); T.play(); await T.sim(0.2)
	for k: String in out: _low[k] = minf(_low.get(k, INF), out[k][0]); out[k][0] = _low[k]
	if _tries < 2 and out.keys().any(func(k: String) -> bool: return out[k][0] >= MOST * (3.0 if "joins" in k else 1.0)): _tries += 1; print("    once more: something took long, or the computer is busy"); await t_speed_stalls(); return
	var ks := out.keys(); ks.sort_custom(func(a: String, b: String) -> bool: return out[a][0] > out[b][0])
	for k: String in ks: print("    %-34s middle %6.2f  worst %6.2f  first %6.2f ms" % [k, out[k][0], out[k][1], out[k][2]])
	var small := ks.filter(func(k: String) -> bool: return not "joins" in k); T.ok(small.all(func(k: String) -> bool: return out[k][0] < MOST), "nothing that turns up in the middle of play holds a picture up for %.0f ms (longest: %s, %.1f)" % [MOST, small[0], out[small[0]][0]])
	T.ok(ks.all(func(k: String) -> bool: return out[k][0] < MOST * 3.0), "and somebody joining, with a view of their own, not for %.0f (longest: %s, %.1f)" % [MOST * 3.0, ks[0], out[ks[0]][0]])
func _pinned() -> void: var w: Gallery = G.house.wall; w._turn[1] = 7; w._nail(1, {"n": 1, "cam": "leica"}, Image.create(560, 372, true, Image.FORMAT_RGB8), 7)
func _shelved() -> void:
	var w: Gallery = G.house.wall; for k: String in w._row.keys(): (w._row[k] as Node).queue_free()
	w._row.clear(); w.cameras()
func _whole(m: Node) -> bool: return not m is MeshInstance3D or m.mesh != null and (m.mesh as Mesh).get_surface_count() > 0
func _until(f: Callable, secs := 5.0) -> void: var t := Time.get_ticks_msec(); while not f.call() and Time.get_ticks_msec() - t < secs * 1000.0: await T.frames(1)
func t_speed_join() -> void: # where the time goes when somebody joins
	T.fresh(); await T.sim(1.0); var us := func(k: String, f: Callable) -> void: var t := Time.get_ticks_usec(); f.call(); print("    %-22s %.2f ms" % [k, (Time.get_ticks_usec() - t) / 1000.0])
	var p := Player.new(); p.seat = 1; p.peg = 1; p.outfit = [3, 4, 1, 1]; us.call("into the world", func() -> void: G.main.add_child(p)); us.call("clothes", func() -> void: G.main.dress(p)); us.call("a sled", func() -> void: G.main.add_sled(1)); us.call("pockets", func() -> void: G.goods.pockets(p)); p.kit.carry = "balloon"; us.call("pockets, a balloon", func() -> void: G.goods.carry(p)); p.kit.carry = ""; G.goods.lose(p); await T.frames(30); G.main.drop_sled(); p.cam.queue_free(); p.queue_free(); await T.frames(2)
	for i in 3:
		Engine.print_error_messages = false; us.call("all of it, %d" % (i + 2), func() -> void: G.party.join([3, 5, 7][i])); Engine.print_error_messages = true; await T.frames(30)      # controllers that do not exist: two complaints a child, which would take longer than the child
		for k in 2: us.call("  views", G.split.rebuild); us.call("  buttons", G.party.claim); us.call("  names", G.party._name); us.call("  words", G.ui.toast.bind("Somebody is here!", 3.0)); us.call("  list", G.ui.refresh_list); us.call("  land", func() -> void: Vox.new().sample(MK.new().torus(Vector3.ZERO, 0.24, 0.02, Color.WHITE, 24, 5), 0.05).mesh(0.05)); us.call("  pad", G.pad.tick.bind(G.players.back())); await T.frames(10)
	T.tidy()
func t_speed_leak() -> void: # ten quiet minutes, then ten matches: does it keep growing?
	T.fresh(); T.at(3, 6, 0.6); await T.sim(5.0); var see := func(t: String) -> void: print("    %-18s memory %.1f MB, objects %d, nodes %d, resources %d, orphans %d" % [t, Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, Performance.get_monitor(Performance.OBJECT_COUNT), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)])
	see.call("start"); for i in 4: await T.sim(60.0); see.call("%d quiet minutes" % (i + 1))
	for i in 4: G.fight.begin(); await T.sim(14.0); for k in 3: G.fight.launch("giant", G.world.at(28, 0)); await T.sim(1.0)
	G.fight.leave(); await T.sim(1.0); see.call("after 4 matches")
	for i in 4: G.fight.begin(); await T.sim(14.0); G.fight.leave(); await T.sim(1.0)
	see.call("after 8 matches")

# ---------------------------------------------------------------- the frame-rate keeper, on cards nobody here owns
## A made-up card: `full` = ms for a whole picture at the asked-for level; each level given up costs 0.45 of the one before (as in t_pace).
func _card(p: Pace, full: float) -> float: return full * p.k * p.k * pow(0.45, p.relief) + 0.8
func _shown(ms: float, hz: float) -> float: return ceilf(ms * hz / 1000.0 - 0.001) * 1000.0 / hz      # vsync: a picture waits for the next refresh
func t_speed_pace() -> void:
	# 1. a hard minute (an update in the background), then the card is quick again
	var p := Pace.new(); p.level = 2; var t := 0.0
	while t < 40.0: var ms := _card(p, 110.0); p.decide(ms, minf(ms / 1000.0, 0.4)); t += ms / 1000.0
	var low := [p.k, p.relief]; t = 0.0
	while t < 600.0: var ms := _card(p, 6.0); p.decide(ms, 1 / 60.0); t += 1 / 60.0; if p.relief == 0 and p.k == 1.0: break
	print("    busy: k %.2f relief %d; whole again after %.0f quick seconds" % [low[0], low[1], t]); T.ok(low[1] > 0 and p.relief == 0 and p.k == 1.0 and t < 60.0, "a card that is quick again gets its rays back within a minute"); p.free()
	# 2. every screen: what cards of all kinds end up showing
	for hz: float in [50.0, 60.0, 75.0, 100.0, 120.0, 144.0, 165.0, 240.0]:
		var worst := 1e9; var at := 0.0
		for full in range(12, 60, 2):
			var q := Pace.new(); q.level = 2; q.set("hz", hz); var last := 0.0; for i in 60 * 40: last = _card(q, full); q.decide(last, _shown(last, hz) / 1000.0)
			var fps := 1000.0 / _shown(last, hz); if fps < worst: worst = fps; at = last
			q.free()
		print("    %3.0f Hz: worst steady rate over 24 cards %.1f a second (picture takes %.1f ms)" % [hz, worst, at]); T.ok(worst >= minf(hz, 57.0), "%.0f Hz never settles under %.0f a second" % [hz, minf(hz, 57.0)])
	# 3. how long a bad first guess lasts
	for full: float in [40.0, 80.0, 160.0]:
		var q := Pace.new(); q.level = 2; t = 0.0; var changes := 0; while t < 120.0 and _card(q, full) > 16.7: var ms := _card(q, full); changes += int(q.decide(ms, minf(ms / 1000.0, 0.4))); t += ms / 1000.0
		print("    card %3.0f ms at Ultra: smooth after %.0f s and %d changes, at k %.2f relief %d" % [full, t, changes, q.k, q.relief]); T.ok(t < 16.0, "a card that needs %.0f ms is helped within 16 seconds" % full); q.free()
	# 4. nothing goes up and down on a card that stays the same, however uneven its pictures are and whatever a level costs on it
	var restless := 0; var tried := 0; var worst_ := ""; var rng := RandomNumberGenerator.new(); rng.seed = 3
	for hz: float in [60.0, 75.0, 144.0]:
		for share: float in [0.3, 0.45, 0.7]:
			for full: float in [8.0, 13.0, 17.0, 24.0, 38.0, 55.0, 90.0, 150.0]:
				var q := Pace.new(); q.level = 2; q.set("hz", hz); var late := 0; tried += 1; t = 0.0
				while t < 900.0: # a quarter of an hour, with the picture a little heavier or lighter as you look around
					var ms := (full * q.k * q.k * pow(share, q.relief) + 1.5) * (1.0 + 0.10 * sin(t * 0.21) + rng.randf_range(-0.06, 0.06)); var d := _shown(ms, hz) / 1000.0
					if q.decide(ms, minf(d, 0.4)) and t > 60.0: late += 1
					t += d
				if late > 2: restless += 1; worst_ = "%.0f ms, a level less costs x%.2f, %.0f Hz: %d changes" % [full, share, hz, late]
				q.free()
	print("    %d steady cards, a quarter of an hour each: %d keep changing %s" % [tried, restless, worst_]); T.ok(restless == 0, "a card that stays the same is left alone")
	# 5. the smallest picture is as small on every screen, and a wide one is not twice the work
	var least := []; var most := []
	for s: Vector2 in [Vector2(1920, 1080), Vector2(2560, 1440), Vector2(3440, 1440), Vector2(3840, 2160), Vector2(5120, 1440)]:
		var f: Callable = Callable(Pace, "size_of") if (Pace as GDScript).get_script_method_list().any(func(m: Dictionary) -> bool: return m.name == "size_of") else func(w: Vector2, tall: float, much: float) -> float: return clampf(minf(1.0, tall / w.y) * much, 0.3, 1.0)      # as it was in 3.6
		var a: float = f.call(s, 900.0, 0.5); var b: float = f.call(s, 1260.0, 1.0); least.append(s.x * s.y * a * a / 1e6); most.append(s.x * s.y * b * b / 1e6)
	print("    smallest pictures %s Mpix, Ultra %s Mpix" % [least.map(func(x: float) -> String: return "%.2f" % x), most.map(func(x: float) -> String: return "%.2f" % x)]); T.ok(least.max() < 0.45 and most.max() < 2.9, "the same number of pixels on every screen")
	# 6. nothing it did is written down as your choice, and an old save that has it starts fresh
	var m := G.main; T.fresh(); m.save_path = "user://speed_pace.cfg"; m.bot = false; G.cfg.quality = 2; G.cfg.tuned = Vector2(0.55, 2); G.pace.k = 0.5; G.pace.relief = 2; m._write(); G.pace.k = 1.0; G.pace.relief = 0
	m._load(); var head: bool = m.headless; m.headless = false; var was: String = m.state; m.state = "boot"; var full_: bool = G.cfg.fullscreen; m.bot = true; m.apply_cfg(); m.bot = false; m.state = was; m.headless = head; G.cfg.fullscreen = full_
	T.ok(G.pace.relief == 0 and G.pace.k == 1.0, "a 3.6 save that remembers a lowered picture starts fresh"); G.pace.k = 0.6; G.pace.relief = 1; m.save_cfg(); var c := ConfigFile.new(); c.load(m.save_path)
	T.ok(not c.has_section_key("settings", "tuned") and c.get_value("settings", "quality") == 2, "and what the keeper does is never saved"); m.bot = true; G.pace.fresh() if G.pace.has_method("fresh") else null; G.pace.relief = 0; G.pace.k = 1.0; DirAccess.remove_absolute(ProjectSettings.globalize_path(m.save_path))

# ---------------------------------------------------------------- nobody looks; the clock; Settings; "Measure this PC"
func _push(d: int, v: float) -> void: var e := InputEventJoypadMotion.new(); e.device = d; e.axis = JOY_AXIS_LEFT_Y; e.axis_value = v; Input.parse_input_event(e)
func t_speed_away() -> void:
	var m := G.main; T.fresh(); T._hands(); G.cfg.limit = 0; m._notification(m.NOTIFICATION_APPLICATION_FOCUS_IN); await T.frames(3)
	T.ok(Engine.max_fps >= 120, "in front: as many pictures as the screen wants (%d)" % Engine.max_fps)
	m._notification(m.NOTIFICATION_APPLICATION_FOCUS_OUT); await T.frames(3); T.ok(m.state == "pause" and Engine.max_fps <= 10, "alone, another window in front: a pause, and %d pictures a second" % Engine.max_fps)
	m._notification(m.NOTIFICATION_APPLICATION_FOCUS_IN); await T.frames(3); T.ok(m.state == "pause" and Engine.max_fps >= 120, "back again: the pause stays, the pictures come at once"); m.resume()
	await T.crew(2); m.bot = false; m._notification(m.NOTIFICATION_APPLICATION_FOCUS_OUT); await T.frames(3); T.ok(m.state == "play" and not T.get_tree().paused and Engine.max_fps >= 120, "two of you, and something pops up: nobody's game stops")
	var z := G.players[1].position; for i in 40: _push(3, -1.0 if i % 2 else -0.98); await T.sim(1.0)
	T.ok(m.state == "play" and Engine.max_fps >= 120 and G.players[1].position.distance_to(z) > 3.0, "forty seconds later the other one is still walking about (%.0f m)" % G.players[1].position.distance_to(z)); T.ok(G.players[1].quiet < 5.0, "and is not taken for somebody who has left")
	_push(3, 0.0); await T.sim(25.0); T.ok(m.state == "play" and Engine.max_fps <= 10, "nobody touches anything: few pictures, still no pause"); _push(3, -1.0); await T.frames(4); T.ok(Engine.max_fps >= 120, "one push, and it is all there"); _push(3, 0.0); await T.sim(185.0); T.ok(m.state == "pause", "three minutes later it is a pause after all")
	m._notification(m.NOTIFICATION_APPLICATION_FOCUS_IN); m.resume(); await T.frames(3); T._hands_off(); T.tidy()
	if "limit" in G.cfg: G.cfg.limit = 3; G.pace.get_child(0).apply(); T.ok(Engine.max_fps == 30 and is_equal_approx(G.pace.target, 30.0), "a limit of 30 is a limit of 30, and nothing is given up to be quicker than that"); G.cfg.limit = 0; G.pace.get_child(0).apply()
func t_speed_feet() -> void: # footprints last as long on every screen
	T.ok(G.trails.has_method("tiles"), "the snow fills up by the clock"); if not G.trails.has_method("tiles"): return
	for hz in [10, 30, 60, 144, 240]:
		var due := 0.0; var n := 0; for i in hz * 60: due += G.trails.tiles(1.0 / hz); n += int(due); due -= int(due)
		T.ok(absi(n - 3600) <= 2, "%d pictures a second: %d squares of snow in a minute" % [hz, n])
	T.play(); var a: int = G.trails._tile; await T.sim(1.0); var moved := posmod(G.trails._tile - a, 144); T.ok(absi(moved - 60) <= 3, "and in the game as well (%d in a second)" % moved); T.get_tree().paused = true; a = G.trails._tile; await T.frames(30); T.ok(G.trails._tile == a, "not while the game waits"); T.get_tree().paused = false
func t_speed_rows() -> void: # the three rows in Settings
	T.fresh(); G.ui.show_settings(G.ui.show_title); await T.frames(2); var keys := []; var go: Button = null
	for b: Button in G.ui.menu.find_children("*", "Button", true, false): if b.has_meta("key"): keys.append(b.get_meta("key")) 
	for b: Button in G.ui.menu.find_children("*", "Button", true, false): if b.text == "Measure this PC": go = b
	T.ok("vsync" in keys and "limit" in keys and go != null, "vsync, a limit, and Measure this PC"); if go == null: return
	var p: Control = G.ui.menu.get_child(0); T.ok(p.get_global_rect().size.y <= 712.0 and p.get_global_rect().position.y >= 0.0, "and the page still fits (%.0f high)" % p.get_global_rect().size.y)
	go.pressed.emit(); await T.frames(2); T.ok(G.ui._menu_name == "measure" and "nothing is sent anywhere" in _all(), "it says what it will do first"); G.ui.back(); await T.frames(2); T.ok(G.ui._menu_name == "settings", "and Back leads back"); G.ui.close(); T.play()
func _all() -> String:
	var o := ""; for l: Node in G.ui.menu.find_children("*", "", true, false): if (l is Label or l is Button) and not l.is_queued_for_deletion() and l.is_visible_in_tree(): o += l.text + " "
	return o
func _like() -> Array: var g := G.main; var p := G.players[0]; return [g.state, T.get_tree().paused, p.position, p.mode, snappedf(G.world.tod, 0.0001), G.cfg.duplicate(true), G.pace.k, G.pace.relief, G.players.size(), Engine.max_fps, G.cam.global_transform, G.cam.fov, G.main.npcs.map(func(n: Npc) -> Vector3: return n.position), T.get_tree().root.disable_3d, G.split.on, G.rays.twins.size(), g.get_child_count(), G.world.get_child_count(), T.get_tree().root.get_child_count()]
func t_speed_bench() -> void:
	if not ResourceLoader.exists("res://scripts/bench.gd"): T.ok(false, "Measure this PC"); return
	var B: GDScript = load("res://scripts/bench.gd"); DirAccess.remove_absolute(ProjectSettings.globalize_path(B.FILE)); T.fresh(); T.at(3, 6, 0.6); G.pace.relief = 1; G.pace.k = 0.7
	for many in [1, 3]:
		await T.crew(many); await T.sim(0.5); G.main.pause(); await T.frames(4); var was := _like(); var back := [0]; var home := func() -> void: back[0] += 1; G.ui.show_pause()
		var b: Node = B.start(home); b.speed = 0.02; await T.frames(12); T.ok(G.cam.global_position.distance_to((was[10] as Transform3D).origin) > 1.0 and G.ui._menu_name == "measuring", "off it goes, with %d of you" % many); G.ui.back(); await T.frames(6)
		T.ok(back[0] == 1 and not B.on and not FileAccess.file_exists(B.FILE), "stopped halfway: back where you were, and no half a file"); var now := _like(); for i in was.size(): if now[i] != was[i]: T.ok(false, "still as it was: %d (%s, now %s)" % [i, was[i], now[i]])
		b = B.start(home); b.speed = 0.02; b.patience = 1e9; await _until(func() -> bool: return not B.on, 60.0); await T.frames(4); T.ok(b == null or not is_instance_valid(b) or b.rows.size() == 28, "all the way round"); now = _like(); for i in was.size(): if now[i] != was[i]: T.ok(false, "still as it was: %d (%s, now %s)" % [i, was[i], now[i]])
		T.ok(now == was, "the game is as it was"); T.ok(G.ui._menu_name == "measured" and "suits" in _all(), "an offer: " + _all().left(90))
		var f := FileAccess.get_file_as_string(B.FILE); var lines := f.split("\r\n"); var n := Array(lines).filter(func(l: String) -> bool: return ["Light", "High", "Ultra", "Extreme"].any(func(q: String) -> bool: return l.begins_with(q))).size()
		T.ok(n == 28 and "Graphics:" in f and "Processor:" in f and "Suits this PC:" in f, "a file with all %d lines" % n); var who := OS.get_environment("USER"); T.ok((who == "" or not who in f) and not OS.get_user_data_dir() in f and not "/home" in f, "and nobody's name in it")
		DirAccess.remove_absolute(ProjectSettings.globalize_path(B.FILE)); G.ui.back(); await T.frames(2); G.main.resume(); T.tidy(); T.play()
	# it offers, you choose
	var x: Node = B.new(); G.main.add_child(x); x._back = G.ui.show_pause; for q in 4: for i in 7: x.rows.append({"level": q, "place": i, "views": [1, 1, 1, 1, 1, 2, 4][i], "middle": [3.0, 9.0, 14.0, 30.0][q] * [1, 1, 1, 1, 1, 1.4, 2.5][i]})
	T.ok(x.choose(1) == 2 and x.choose(4) == 0, "14 ms fits a 60 Hz screen, 30 does not; for four of you it is lighter"); G.cfg.quality = 3; x._done_page(2, 0); await T.frames(2); T.ok(G.cfg.quality == 3, "nothing changes by itself")
	for q: Button in G.ui.menu.find_children("*", "Button", true, false): if q.text == "Use Ultra": q.pressed.emit(); break
	T.ok(G.cfg.quality == 2, "until you press it"); x.queue_free(); G.pace.relief = 0; G.pace.k = 1.0; G.ui.close(); T.play()

# ---------------------------------------------------------------- drawing: what each picture costs on whatever draws this (only the proportions mean anything)
func _cpu() -> float: # processor seconds of this process so far, all threads: other programs on the machine do not disturb it
	var f := FileAccess.open("/proc/self/stat", FileAccess.READ); if f == null: return 0.0
	var w := f.get_buffer(1024).get_string_from_ascii().get_slice(") ", 1).split(" "); return (float(w[11]) + float(w[12])) / 100.0
func _draw_cost(n := 5) -> float:
	await T.frames(3); await RenderingServer.frame_post_draw; var c := _cpu(); for i in n: await RenderingServer.frame_post_draw
	return (_cpu() - c) / n * 1000.0
func _info(k: int) -> int: return RenderingServer.get_rendering_info(k)
func _compiles() -> Array: return [Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_CANVAS), Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_MESH), Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SURFACE), Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_DRAW), Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SPECIALIZATION)]
func s_speed_gpu() -> void:
	G.cfg.smooth = false; T.play(); T.at(5.5, 7.0, 0.65); await T.wait(0.6); T._cap(false)
	var base := {}; var say := func(t: String, v: float, of: float) -> void: print("    %-34s %6.0f ms  x%.2f" % [t, v, v / of])
	for q in [2, 0, 1, 2, 3]: G.cfg.quality = q; G.pace.apply(); base[q] = await _draw_cost(4)
	for q in [0, 1, 2, 3]: say.call(["Light", "High", "Ultra", "Extreme"][q], base[q], base[2])
	G.cfg.quality = 0; G.pace.k = 0.5; G.pace.apply(); say.call("Light at half size", await _draw_cost(4), base[2]); G.pace.k = 1.0; G.cfg.quality = 2; G.pace.apply(); var b := await _draw_cost(4); say.call("Ultra again", b, b)
	var l := G.rays.lens; l.enabled = false; say.call("Ultra, no lens at all", await _draw_cost(4), b); l.enabled = true
	G.rays.set_tier(Vector4(0, 2, 1, 0)); say.call("Ultra, no bounce rays", await _draw_cost(4), b); G.rays.set_tier(Vector4(4, 0, 1, 0)); say.call("Ultra, no sun rays", await _draw_cost(4), b); G.rays.set_tier(Vector4(0, 0, 0, 0)); say.call("Ultra, no rays", await _draw_cost(4), b); G.pace.apply()
	T.get_viewport().msaa_3d = Viewport.MSAA_DISABLED; say.call("Ultra, no antialiasing", await _draw_cost(4), b); G.pace.apply()
	G.world.sun.shadow_enabled = false; say.call("Ultra, no shadow map", await _draw_cost(4), b); G.world.sun.shadow_enabled = true
	G.near.focus.dof_blur_near_enabled = false; G.cfg.lens = false; say.call("Ultra, no focus or flakes", await _draw_cost(4), b); G.cfg.lens = true
	print("    memory on the card: %.0f MB (textures %.0f, meshes %.0f) at %s | %d draws, %d triangles" % [_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, _info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0, _info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0, T.get_viewport().get_visible_rect().size, _info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), _info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
## What is compiled when it is first seen. DRAW = the picture had to wait for it.
func s_speed_first() -> void:
	G.cfg.smooth = false; T._cap(false); await T.frames(3); print("    title: ", _compiles(), " %d ms since start" % Time.get_ticks_msec())
	T.play(); T.at(5.5, 7.0, 0.65); await T.frames(4); print("    first walk: ", _compiles())
	T.at(-22.5, 5.0, 1.35, -0.2); await T.frames(4); print("    pond: ", _compiles())
	T.at(21.5, 37.2, -PI / 2, 0.02); await T.frames(4); print("    lane: ", _compiles())
	G.main.pause(); await T.frames(4); print("    pause menu: ", _compiles()); G.main.resume()
	G.fight.begin(); await T.frames(4); print("    fight: ", _compiles()); G.fight.state = "play"; G.ink.fight = 1.0; G.ink.hit(G.player.position + G.fwd(G.player.yaw) * 4.0 + Vector3.UP, Vector3.FORWARD, 0, true); G.player.ammo = 3; G.player.throw_at(Vector3(4, 5, 4)); await T.frames(5); print("    first hit and throw: ", _compiles()); G.fight.leave()
	await T.crew(2); T._cap(false); await T.frames(4); print("    split screen: ", _compiles())
func s_speed_mem() -> void: # memory on the card, by picture size and setting; it does not depend on how fast the card is
	G.cfg.smooth = false; T.play(); T.at(5.5, 7.0, 0.65); T._cap(false); var mb := func(k: int) -> float: return _info(k) / 1048576.0
	for q in [0, 2, 3]: G.cfg.quality = q; G.pace.apply(); await T.frames(2); print("    level %d at %s: %.0f MB (textures %.0f, meshes %.0f), %d draws, %d triangles" % [q, DisplayServer.window_get_size(), mb.call(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED), mb.call(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED), mb.call(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED), _info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), _info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
func s_speed_bench() -> void: # the whole walk on whatever draws this; the file goes next to the pictures
	G.cfg.smooth = false; T.play(); await T.wait(0.3); G.main.pause(); T._cap(false); var b := Bench.start(G.ui.show_pause); b.speed = 0.01; b.patience = 1e9; var t := Time.get_ticks_msec()
	while Bench.on: await T.frames(1)
	print("    measured in %.0f s" % ((Time.get_ticks_msec() - t) / 1000.0)); var f := FileAccess.open(T.out.path_join("speed.txt"), FileAccess.WRITE); f.store_string(FileAccess.get_file_as_string(Bench.FILE)); f.close(); await T.frames(2)
func s_speed_walk() -> void: # what you see meanwhile, in the arena
	T.play(); await T.wait(0.3); G.main.pause(); var b := Bench.start(G.ui.show_pause); T._cap(true); b.speed = 1e6; await T.frames(3); b._at = 3; b._tell.text = "Ultra, in a snowball fight\n16 of 24"; await T.frames(3)
func s_speed_settings() -> void: T.play(); G.main.pause(); G.ui.show_settings(G.ui.show_pause); await T.wait(0.4)
func s_speed_page() -> void: T.play(); G.main.pause(); Bench.open(G.ui.show_pause); await T.wait(0.4)
func s_speed_offer() -> void:
	T.play(); G.main.pause(); await T.frames(2); var x := Bench.new(); G.main.add_child(x); x._back = G.ui.show_pause; for q in 4: for i in 7: x.rows.append({"level": q, "place": i, "views": [1, 1, 1, 1, 1, 2, 4][i], "middle": [3.0, 9.0, 14.0, 30.0][q] * [1, 1, 1, 1, 1, 1.4, 2.5][i]})
	x._done_page(1, 0); await T.wait(0.4)
