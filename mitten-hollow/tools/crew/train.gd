extends RefCounted
## The railway to the sea: station.gd, train.gd, carriage.gd, line.gd, and the way outside the windows
## groups: tr_sums,tr_truth tr_platform,tr_look tr_alone tr_doze tr_four tr_oneway tr_join tr_ends tr_save,tr_closed tr_smooth
var T: Node

func start(n := 1) -> void:
	T.fresh(); T._hands(); G.places.home(); G.places._put_away(); G.line.home(); G.line.rides = 0; G.line.sold = 0; await T.crew(n); T.play(); G.main.using_pad = false
	for i in G.players.size(): at(G.players[i], 2.0 + i * 1.2, -7.0 - 2.4)
	await T.sim(0.2)
func end() -> void: G.places.maps.erase("harbour"); G.line.home(); G.places.home(); G.places._put_away(); G.places.been = {}; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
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

func t_tr_alone() -> void:
	await start(); var p := G.player; var L := G.line; T.ok(L.act == "wait" and L.at == 0 and L.train.visible, "it stands there"); at(p, Train.DOORS[1], -2.5); await T.sim(0.1); T.ok(says(p).size() > 1 and says(p)[1] == "Get in", "%s" % [says(p).slice(0, 2)])
	does(p); await T.sim(1.0); T.ok(aboard(p) and L.aboard().size() == 1, "inside (%s)" % (p.position - Carriage.O)); T.ok(absf(p.position.y) < 0.01 and p.mode == "free", "on its floor"); print("      ", says(p).slice(0, 5)); await T.sim(2.0); T.ok(L.act == "wait", "it does not run off")
	var i := L.cab.seat(p); print("      seat ", i)
	p.position = Carriage.O + Vector3(-4.6, 0, -0.3); await T.sim(0.1); print("      ", says(p).slice(0, 5)); does(p); await T.sim(0.8); T.ok(p.mode == "sit", "sitting"); print("      ", says(p).slice(0, 5)); does(p); var s := await until(func() -> bool: return L.act == "go", 5.0); T.ok(L.act == "go", "off we go (%.1f s)" % s)
	s = await until(func() -> bool: return L.act == "wait", 120.0); T.ok(L.at == 1 and absf(s - Line.RIDE) < 2.0, "there, after %.1f seconds" % s); T.ok(aboard(p) and p.mode == "sit", "still in your seat"); print("      ", says(p).slice(0, 5)); does(p); await T.sim(1.0); T.ok(not aboard(p) and p.position.distance_to(Station.AT) < 12.0, "and out (%s)" % p.position); await end()
