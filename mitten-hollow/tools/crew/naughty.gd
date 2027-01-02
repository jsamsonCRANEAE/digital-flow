extends RefCounted
## Stars for mischief: naughty.gd
## groups: naughty_stars,naughty_sorry naughty_storm naughty_four,naughty_stop naughty_places
var T: Node

func start(n := 1) -> void:
	T.fresh(); T._hands(); G.cfg.mischief = true; G.naughty.restore({}); await T.crew(n); T.play(); G.main.using_pad = false; await T.sim(0.2)
	for i in G.players.size(): var p := G.players[i]; p.position = G.world.at(2.0 + i * 2.0, 12.0); p.mode = "free"
func end() -> void: G.naughty.restore({}); G.cfg.mischief = true; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
func pal(name_: String) -> Npc: return G.friends.npc(name_)
## A real snowball, from two steps away, straight at somebody.
func bonk(p: Player, k: Node3D) -> void:
	var had: int = G.main.stats.hits; G.balls.clear(); await T.sim(0.32)      # two hits within a blink count as one, and nobody throws that fast
	for again in 8: # they do walk about, and there are benches: from whichever side is free
		var side := Vector3(2.0, 0, 0.4).rotated(Vector3.UP, again * TAU / 8.0); p.position = G.world.at(k.position.x + side.x, k.position.z + side.z); var to := k.position + Vector3.UP * 0.7; var from := p.position + Vector3.UP * 0.9 + (to - p.position).normalized() * 0.6
		if again < 7 and G.world.blocked(from, to): continue
		G.balls.spawn(p, from, (to - from).normalized() * 12.0); await T.sim(0.36); if G.main.stats.hits > had: return
func t_naughty_stars() -> void:
	await start(); var p := G.player; var q := G.naughty; var n := pal("Pip"); T.ok(q.stars(p) == 0, "nobody starts with a star"); var l := [0]
	for i in 9: n.mode = "free"; n.stun = 0.0; await bonk(p, n); l.append(q.stars(p)); if q.stars(p) == 1: T.ok("cheeky" in G.ui.toast_l.text and "Pip" in G.ui.toast_l.text, "you are told (%s)" % G.ui.toast_l.text.replace("\n", " "))
	T.ok(l.slice(0, 9) == [0, 1, 2, 2, 3, 3, 4, 4, 4], "one, two, three, four (%s)" % str(l)); T.ok(l[9] == 5 or q.on(), "and five"); await T.sim(0.1); T.ok(q.on() and q.who == p, "then they come"); await end()
	# what does not count
	await start(); n = pal("Bram"); G.cfg.mischief = false; await bonk(G.player, n); T.ok(G.naughty.stars(G.player) == 0, "switched off, nobody counts"); G.cfg.mischief = true; G.main._guide = 1; G.naughty.hit(G.player, n); T.ok(G.naughty.stars(G.player) == 0, "nor in the first lesson"); G.main._guide = 0
	# it fades
	for i in 2: await bonk(G.player, n)
	T.ok(G.naughty.stars(G.player) == 2, "two stars"); n.position = G.world.at(-30, 20); G.player.position = G.world.at(10, 14); for x: Npc in G.main.npcs: x.rascal = 0.0
	await T.sim(25.5); T.ok(G.naughty.stars(G.player) == 1, "behave, and one goes out"); await T.sim(25.0); T.ok(G.naughty.stars(G.player) == 0, "and the other"); await end()
func t_naughty_sorry() -> void:
	await start(); var p := G.player; var a := pal("Otis"); var b := pal("Juniper"); a.position = G.world.at(4, 10); b.position = G.world.at(-4, 9); for i in 3: await bonk(p, a)
	await bonk(p, b); T.ok(G.naughty.stars(p) == 3, "three stars, for two people (%d)" % G.naughty.stars(p)); p.position = G.world.at(a.position.x + 1.2, a.position.z); a.stun = 0.0; await T.sim(0.05); var o: Array = G.main.options(); T.ok(o.size() > 2 and o[1] == "Say sorry to Otis", "%s" % [o.slice(0, 2)])
	G.turn(p, o[2]); T.ok(G.naughty.stars(p) == 1, "what you did to Otis is forgotten, what you did to Juniper is not (%d)" % G.naughty.stars(p)); T.ok(a.rascal == 0.0, "and Otis stops throwing"); p.position = G.world.at(b.position.x + 1.2, b.position.z); b.stun = 0.0; await T.sim(0.05); o = G.main.options(); T.ok(o.size() > 2 and o[1] == "Say sorry to Juniper", "%s" % [o.slice(0, 2)]); G.turn(p, o[2]); await T.sim(0.1); T.ok(G.naughty.stars(p) == 0, "all made up"); T.ok(G.main.npcs.all(func(x: Npc) -> bool: return x.rascal <= 0.0), "nobody is after you any more")
	# somebody behind a counter
	var k: Keeper = G.main.keepers.values()[10]; var was := 0; p.position = G.world.at(k.position.x, k.position.z) + G.fwd(k.yaw) * 2.2; var from := p.position + Vector3.UP * 1.1; G.balls.spawn(p, from, (k.position + Vector3.UP * 0.85 - from).normalized() * 12.0); await T.sim(0.5); T.ok(G.naughty.stars(p) == 1, "shopkeepers count, too (%s: %d)" % [k.kname, G.naughty.stars(p)]); await end()
func t_naughty_storm() -> void:
	await start(); var p := G.player; var q := G.naughty; var at := p.position; var homes := {}; for k: Keeper in G.main.keepers.values(): homes[k] = k.transform
	p.ammo = 1; q.book(p).by = {"Pip": 9}; q._rate(p); await T.sim(0.1); T.ok(q.on(), "five stars"); T.ok(q.crowd.size() >= 17, "%d of them, %d shopkeepers and Santa: %s" % [q.crowd.size(), q.crowd.filter(func(m: Dictionary) -> bool: return m.k is Keeper).size(), q.crowd.any(func(m: Dictionary) -> bool: return m.k is Santa)]); T.ok(G.ui.ban_a.text == "Five stars", "%s / %s" % [G.ui.ban_a.text, G.ui.ban_b.text]); T.ok(G.main.options().is_empty(), "no time for anything else")
	await T.sim(6.0); var round_ := func() -> int: return q.crowd.filter(func(m: Dictionary) -> bool: return G.flat(m.k.position - p.position).length() < 9.5).size()
	for i in 8: if round_.call() < q.crowd.size() - 2: await T.sim(0.5)      # some have farther to run
	var near: int = round_.call(); T.ok(near >= q.crowd.size() - 2, "they stand all round you (%d of %d)" % [near, q.crowd.size()]); var gap := 0.0; var l := q.crowd.map(func(m: Dictionary) -> float: return atan2(m.k.position.x - p.position.x, m.k.position.z - p.position.z)); l.sort(); for i in l.size(): gap = maxf(gap, wrapf(l[(i + 1) % l.size()] - l[i], 0.0, TAU)); T.ok(gap < 1.6, "no way out (widest gap %d degrees)" % rad_to_deg(gap))
	Input.action_press(p.act("up"), 1.0); var from := p.position; await T.sim(1.0); Input.action_release(p.act("up")); T.ok(p.position.distance_to(from) > 0.3, "you can still try to run (%.1f m)" % p.position.distance_to(from)); var many := 0; var t := 7.0
	while q.act == "come" and t < 20.0: many = maxi(many, G.balls.live.size()); await T.sim(0.05); t += 0.05
	T.ok(q.act == "down" and p.mode == "angel", "down after %.1f s, under %d snowballs, %d in the air at once" % [t, q.hits, many]); T.ok(q.hits > 35, "that is a lot of snow"); T.ok(p.heavy == 1.0 and q._heap != null, "all over you"); await T.sim(1.5); Input.action_press(p.act("up"), 1.0); await T.sim(0.5); T.ok(p.mode == "angel", "no getting up"); Input.action_release(p.act("up"))
	var dark := 0.0; var slept := false; while q.on() and t < 40.0: dark = maxf(dark, q._lid.color.a if q._lid else 0.0); slept = slept or dark > 0.99 and q._word.modulate.a > 0.9; await T.sim(0.05); t += 0.05
	T.ok(dark > 0.99 and slept, "everything goes dark"); T.ok(House.here(p) and p.mode == "rest" and p.position.y > House.O.y + House.LOFT - 0.2, "and you wake up in bed, upstairs"); T.ok(p.ammo == p.max_ammo() and p.stun == 0.0 and p.plop == 0.0 and p.heavy == 0.0 and q._stuck.is_empty() and p.warm > 60.0, "as good as new"); T.ok(q.stars(p) == 0, "and no stars"); T.ok("bed" in G.ui.toast_l.text and "coal" in G.ui.toast_l.text, G.ui.toast_l.text.replace("\n", " ")); T.ok(q._coal != null and q._coal.position.distance_to(p.position) < 2.5, "there is the coal")
	await T.sim(9.0); T.ok(homes.keys().all(func(k: Keeper) -> bool: return k.position.distance_to(homes[k].origin) < 0.1 and absf(k.yaw - homes[k].basis.get_euler().y) < 7.0), "the shops are open again"); T.ok(G.santa.act != "storm" and not G.santa.visible, "Santa was never here"); T.ok(G.main.npcs.all(func(n: Npc) -> bool: return n.mode in ["free", "sit", "angel"] and n.rascal <= 0.0), "and the others go about their day")
	G.turn(p, p.stand_up); await T.sim(0.3); T.ok(p.mode == "free", "up you get"); T.ok(G.days.log.get("buried", 0.0) == 1.0, "the diary will know"); var d := G.naughty.dump(); T.ok(d == {"times": 1}, "and so does the save"); G.house.go(p, false); await T.sim(1.2); T.ok(not House.here(p) and p.heavy == 0.0, "and out again"); var n := pal("Wren"); n.stun = 0.0; n.mode = "free"; await bonk(p, n); T.ok(q.stars(p) == 1, "it starts from the beginning"); await end()
func t_naughty_four() -> void:
	await start(4); var q := G.naughty; var P := G.players; var p := P[2]; for i in 4: P[i].position = G.world.at(-2.0 + i * 3.0, 13.0)
	q.book(p).by = {"Wren": 9}; q.book(P[1]).by = {"Bram": 2}; q._rate(P[1], pal("Bram")); q._rate(p); await T.sim(0.2); T.ok(q.on() and q.who == p and q.stars(P[1]) == 2 and q.stars(P[0]) == 0, "everybody has stars of their own"); T.ok("Five stars" in G.split.panes[2].ban_a.text and not "Five" in G.split.panes[0].ban_a.text, "only one of you is in trouble")
	await T.sim(8.0); T.ok(P[0].heavy == 0.0 and P[3].heavy == 0.0 and p.heavy > 0.3, "and only one of you gets the snow (%.1f)" % p.heavy); var at := P[0].position; var t := 0.0; while q.act != "dark" and t < 12.0: await T.sim(0.1); t += 0.1
	await T.sim(1.0); var pane: Control = G.split.panes[2]; T.ok(q._lid != null and q._lid.position.distance_to(pane.position) < 1.0 and q._lid.size.distance_to(pane.size) < 1.0, "the dark covers one view"); T.ok(P[0].position.distance_to(at) < 0.5 and P[0].mode == "free", "the others play on"); while q.on() and t < 30.0: await T.sim(0.1); t += 0.1
	T.ok(House.here(p) and not House.here(P[0]), "one in bed, three in the snow"); await T.sim(8.0)
	# all four at once: one after the other, and there is a bed for each
	for x in P: q.of.erase(x); x.mode = "free"
	for i in [0, 1]: P[i].position = G.world.at(i * 5.0, 13.0); q.book(P[i]).by = {"Pip": 9}; q._rate(P[i])
	t = 0.0; while not (House.here(P[0]) and House.here(P[1]) and not q.on()) and t < 70.0: await T.sim(0.25); t += 0.25
	T.ok(House.here(P[0]) and House.here(P[1]), "two more, one after the other (%.0f s)" % t); var beds := [P[0], P[1]].map(func(x: Player) -> Vector3: return x.position); T.ok(beds[0].distance_to(beds[1]) > 0.5, "not in the same bed"); await end()
func t_naughty_places() -> void: # on the ice, between the shops, on the mountain, in the middle of a ride, and lying in the snow
	for where: String in ["ice", "lane", "top", "ride", "angel"]:
		await start(); var p := G.player; var q := G.naughty
		match where:
			"ice": p.position = G.world.at(-36, 2)
			"lane": p.position = G.world.at(36.0, 36.0)
			"top": p.position = Downhill.gate() + Vector3(0, 0, -6)
			"ride": G.dragon.restore({"met": true}); G.dragon.position = G.world.at(6, 12); G.turn(p, G.dragon.mount.bind(p)); await T.sim(0.3)
			"angel": p.lie_down()
		q.book(p).by = {"Pip": 9}; q._rate(p); await T.sim(6.5); var near := q.crowd.filter(func(m: Dictionary) -> bool: return G.flat(m.k.position - p.position).length() < 11.0).size(); var t := 6.5; while q.on() and t < 30.0: await T.sim(0.1); t += 0.1
		T.ok(near >= 14 and House.here(p) and p.mode == "rest", "%s: %d of them find you, %d hits, and you wake up in bed" % [where, near, q.hits]); await end()
func t_naughty_stop() -> void: # whatever gets in between, nothing is left lying about
	for how: String in ["fight", "leave", "morning", "title"]:
		await start(2); var q := G.naughty; var p := G.players[1]; q.book(p).by = {"Pip": 9}; q._rate(p); await T.sim(0.1); T.ok(q.on(), "%s: it has begun" % how); await T.sim({"fight": 5.0, "leave": 12.9, "morning": 9.0, "title": 16.9}[how])
		match how:
			"fight": G.fight.begin()
			"leave": G.party.leave(p)
			"morning": G.main._morning()
			"title": G.main.to_title()
		await T.sim(0.2); var far := 0; for k: Keeper in G.main.keepers.values(): if Lane.off(k.position.x, k.position.z) > 2.0: far += 1
		T.ok(not q.on() and q.crowd.is_empty() and far == 0 and q._lid == null and q._heap == null and G.santa.act != "storm", "%s: everybody is back where they belong (%d are not)" % [how, far]); T.ok(G.players.all(func(x: Player) -> bool: return x.heavy == 0.0 and x.mode != "angel"), "%s: and you are on your feet" % how)
		if how == "fight": G.fight.leave()
		await end()
	var s := Store.new(); var path := "user://naughty_test.cfg"; s.save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "naughty": {"times": 3}}}); var d: Dictionary = Store.new().open(path).day; T.ok(d.get("naughty", {}) == {"times": 3}, "saved and found again"); G.naughty.restore({}); T.ok(G.naughty.times == 0 and G.naughty._coal == null, "an older save knows nothing of it")

# ---------------------------------------------------------------- pictures
func storm_to(secs: float, tod := 0.14, n := 1) -> void:
	T.fresh(); G.cfg.mischief = true; G.naughty.restore({}); if n > 1: await T.crew(n)
	T.play(); G.world.set_time(tod); var p := G.players[n - 1]; for i in G.players.size(): G.players[i].position = G.world.at(3.0 - i * 2.6, 13.0 + i * 0.8); G.players[i].cam_yaw = 0.25
	p.cam_pitch = -0.20; await T.sim(0.3); G.naughty.book(p).by = {"Pip": 9}; G.naughty._rate(p); await T.sim(secs); G.ui.list_open = false; G.ui.refresh_list(); await T.frames(5)
func s_naughty_ring() -> void: await storm_to(8.2)
func s_naughty_volley() -> void: await storm_to(11.5, 0.55)
func s_naughty_down() -> void: await storm_to(13.9)
func s_naughty_bed() -> void: await storm_to(20.6, 0.62)
func s_naughty_split() -> void: await storm_to(8.6, 0.14, 2)
func s_naughty_hud() -> void:
	T.fresh(); G.naughty.restore({}); T.play(); G.world.set_time(0.14); var p := G.player; var n := pal("Pip"); n.position = G.world.at(2.0, 9.0); p.position = G.world.at(3.0, 12.2); p.cam_yaw = 0.25; G.naughty.book(p).by = {"Pip": 3}; G.naughty.hit(p, n); await T.sim(0.9); G.ui.list_open = false; G.ui.refresh_list(); await T.frames(5)
