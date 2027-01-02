extends RefCounted
## The harbour town with everything in it: sea, animals, fishing (scripts/shoreline.gd).
## groups: sd_seams sd_join,sd_seals sd_seats,sd_gone sd_catch
var T: Node
const M := Vector3(0, 0, 2048)

func start(n := 1) -> bool:
	T.fresh(); T._hands(); G.places._put_away(); if n > 1: await T.crew(n)
	T.play(); G.main.using_pad = false; G.places.call_for("harbour"); var t0 := Time.get_ticks_msec()
	while not (G.places.ready_("harbour") and Sea.me and Sea.me.ready_ok and SeaLife.me and SeaLife.me.ready_ok) and Time.get_ticks_msec() - t0 < 100000: await T.frames(1)
	return G.places.ready_("harbour") and Sea.me != null and Sea.me.ready_ok and SeaLife.me != null and SeaLife.me.ready_ok
func end() -> void: G.places.home(); G.places._put_away(); G.places.been = {}; await T.frames(3); T.tidy(); T.play(); await T.sim(0.2); T._hands_off()
func over(p: Player, name_: String) -> void: G.places.arrive(p, Harbour.spots()[name_]); await T.sim(0.1)
func my_spots() -> Array: return G.fish.spots.filter(func(s: Dictionary) -> bool: return str(s.id).begins_with("harbour_"))

func t_sd_seams() -> void: # the ground is made of 16 pieces. Where two of them meet, every step needs its riser, once
	Harbour.survey(); var has := {}; var want := {}; var N := Harbour.N; var c := 0.25
	for cj in 4: for ci in 4:
		var a := HarbourBuild.ground(ci, cj); var V: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var W: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		for q in range(0, V.size(), 4):
			var ax := 0 if absf(W[q].x) > 0.5 else (2 if absf(W[q].z) > 0.5 else -1); if ax < 0: continue
			var at := V[q][ax]; if absf(at) > 33.0 or absf(at / 32.0 - roundf(at / 32.0)) > 0.0001: continue
			var k := "%s %d" % ["x" if ax == 0 else "z", roundi(at)]; var o := 2 - ax; has[k] = has.get(k, 0.0) + (absf(V[q][o] - V[q + 1][o]) - 0.004) * (absf(V[q].y - V[q + 2].y) - 0.002)
	for s: int in [-1, 0, 1]: for i in N: # what there has to be
		var m := (s + 2) * 128; var x := absf(Harbour._t[i * N + m] - Harbour._t[i * N + m - 1]) * c; var z := absf(Harbour._t[m * N + i] - Harbour._t[(m - 1) * N + i]) * c; want["x %d" % (s * 32)] = want.get("x %d" % (s * 32), 0.0) + x; want["z %d" % (s * 32)] = want.get("z %d" % (s * 32), 0.0) + z
	for k: String in want: T.ok(absf(has.get(k, 0.0) - want[k]) < 0.02 * want[k] + 0.05, "seam %s: %.1f of %.1f square metres of wall" % [k, has.get(k, 0.0), want[k]])
func t_sd_join() -> void:
	var t0 := Time.get_ticks_msec(); T.ok(await start(), "the town is there, with its sea and everybody in it (%.1f s)" % ((Time.get_ticks_msec() - t0) / 1000.0))
	for q: Array in [["under the pier", -23.5, -20.0], ["beside the quay", 0.0, -6.0], ["by the mole", 24.0, -24.0], ["out in the bay", -10.0, -60.0]]: T.ok(Sea.depth(M + Vector3(q[1], 0, q[2])) > 0.8, "there is water %s (%.1f m)" % [q[0], Sea.depth(M + Vector3(q[1], 0, q[2]))])
	for q: Array in [["the quay", 0.0, 3.0], ["the market", 10.0, 3.0], ["the mole", 31.0, -14.0], ["the sand", -40.0, 0.0]]: T.ok(Sea.depth(M + Vector3(q[1], 0, q[2])) < 0.0, "%s is dry" % q[0])
	T.ok(Sea.me.loose(5.0, -12.0) < 0.6 and Sea.me.loose(0.0, -80.0) > 0.9, "calm in the harbour (%.2f), lively outside (%.2f)" % [Sea.me.loose(5.0, -12.0), Sea.me.loose(0.0, -80.0)])
	var s := Shoreline.stop(); T.ok(G.places.away.open(M.x + s[0].x, M.z + s[0].z), "whoever gets off the train stands on the platform"); await end()
func t_sd_seals() -> void:
	await start(); var l := SeaLife.me; var wet := 0
	for a in l.all:
		if a is Seal: var b: Vector3 = (a as Seal).bed; T.ok(b.y > 0.05 and b.y < 1.3 and Harbour.SLIP.has_point(Vector2(b.x - M.x, b.z - M.z)), "%s lies on the ramp, dry (%.2f m up)" % [a.called, b.y]); T.ok(Sea.depth((a as Seal).way) > 0.8, "and has water to slide into (%.1f m)" % Sea.depth((a as Seal).way))
		if a is Otter and Sea.depth((a as Otter).home) > 1.0: wet += 1
		if a is Crab: var h: Vector3 = (a as Crab).hole; T.ok(h.y > 0.02 and h.y < 1.3, "a crab lives on dry sand (%.2f m)" % h.y)
	T.ok(wet == 4, "four otters in deep water (%d)" % wet); var p := G.player; await over(p, "seals"); var s: Seal = null
	for a in l.all: if a is Seal and a.act == "rest": s = a
	T.ok(s != null, "somebody is at home"); if s: var q := G.world.push_out(s.position + Vector3(0.1, 0, 0), 0.27); T.ok(G.flat(q - s.position).length() > 0.5, "nobody walks through a seal (%.2f m)" % G.flat(q - s.position).length()); p.position = s.position + Vector3(0, 0, 1.2); p.vel = Vector3.ZERO; await T.sim(0.3); var o := G.main.options() as Array; T.ok(o.size() > 1, "and it can be greeted: %s" % str(o.slice(0, 2)))
	await end()
func t_sd_seats() -> void:
	await start(); var n := 0; T.ok(my_spots().size() == 4, "quay, mole, pier and rocks")
	for s: Dictionary in my_spots(): for i: int in s.seats.size():
		var at: Vector3 = Fishing.seat(s, i); var d := Basis(Vector3.UP, Fishing.seat_yaw(s, i)) * Vector3.FORWARD; var short := Sea.depth(at + d * float(s.near)); var long := Sea.depth(at + d * float(s.far)); n += 1
		T.ok(G.places.away.open(at.x, at.z) and short > 0.5 and long > 0.8, "%s %d: you can stand there, and throw short (%.1f m deep) and long (%.1f m)" % [s.name, i, short, long])
	T.ok(n == 14, "%d places to fish from" % n); await end()
func t_sd_gone() -> void: # the town goes away, and takes everything of its own with it
	await start(2); var p := G.player; await over(p, "fish quay 0"); await T.sim(0.3); T.ok((G.main.options() as Array).size() > 1, "asked: %s" % str((G.main.options() as Array).slice(0, 2))); G.places.home(); await T.sim(0.2); G.places._put_away(); await T.frames(4)
	T.ok(Sea.me == null and SeaLife.me == null and my_spots().is_empty(), "no sea, no animals and no fishing places are left"); T.ok(not G.fish.spots.is_empty(), "but the pond at home still has its own"); T.ok(await start(), "and it can be there again"); await end()
## How many fish have been on a hook. Some are only met (a lumpsucker going by), and the same kind can bite twice.
func caught() -> int:
	var n := 0
	for k: String in G.fish.seen: if not Fish.KINDS[k].has("watch"): n += int(G.fish.seen[k].get("n", 1))
	return n
func t_sd_catch() -> void: # the robot from the fishing checks, on the quay
	await start(); var p := G.player; var f: RefCounted = load("res://tools/crew/fish.gd").new(); f.T = T; G.fish.calm[str(p.peg)] = true      # this robot only knows the one button
	for k: String in ["quay", "pier"]:
		await over(p, "fish %s 0" % k); await T.sim(0.3); var o := G.main.options() as Array; T.ok(o.size() > 2 and str(o[1]).to_lower().contains("fish"), "on the %s somebody asks: %s" % [k, str(o.slice(0, 2))]); var s := caught()
		if o.size() > 2: (o[2] as Callable).call()
		for i in 9000: f.robot(p, true); await f.tick(); if caught() > s: break
		T.ok(caught() > s, "and something from the sea is in the book: %s" % str(G.fish.seen.keys())); T.ok(G.fish.seen.keys().all(func(x: String) -> bool: return "sea" in Fish.of(x)["in"]), "nothing from the pond"); G.fish.lose(p); p.mode = "free"
	await end()

# ---------------------------------------------------------------- pictures
func stage(tod := 0.24) -> void:
	T.fresh(); T.play(); G.main.photo = true; G.ui.hud.visible = false; G.world.air = {"name": "", "flakes": 0.0, "swell": 0.0, "cloud": 0.0, "blue": 0.35, "wind": 0.0, "mist": 0.05, "near": 90.0, "far": 620.0, "big": 1.0, "warm": 1.0}; G.places.call_for("harbour")
	for i in 6000: if not (G.places.ready_("harbour") and Sea.me and Sea.me.ready_ok and SeaLife.me and SeaLife.me.ready_ok): await T.frames(1)
	G.world.set_time(tod); G.cfg.time = 0; await over(G.player, "fish quay 1"); await T.sim(1.0)
func eye(a: Vector3, b: Vector3, fov := 55.0) -> void:
	G.main.state = "x"; await T.frames(2); G.cam.attributes = null; G.cam.fov = fov; G.cam.global_transform = Transform3D(Basis(), a + M).looking_at(b + M); await T.sim(0.5); await T.frames(8); G.cam.global_transform = Transform3D(Basis(), a + M).looking_at(b + M); await T.frames(3)
func s_sd_over() -> void: await stage(0.12); await eye(Vector3(-34, 24, -46), Vector3(4, 2, 14), 54.0)
func s_sd_slip() -> void: await stage(0.20); await eye(Vector3(-8.6, 2.6, -4.6), Vector3(-13.0, 0.6, 0.8), 52.0)
func s_sd_mole() -> void: await stage(0.16); await eye(Vector3(20.0, 3.2, -4.0), Vector3(38, 6.0, -48), 56.0)
func s_sd_east() -> void: await stage(0.12); await eye(Vector3(30.0, 4.2, -20.0), Vector3(90, 3.0, 20), 60.0)
func s_sd_out() -> void: await stage(0.24); await eye(Vector3(30.0, 4.2, -20.0), Vector3(60, 3.0, -90), 60.0)
func s_sd_dry() -> void: await stage(0.20); Sea.me.hide(); await eye(Vector3(-8.6, 2.6, -4.6), Vector3(-13.0, 0.6, 0.8), 52.0)
