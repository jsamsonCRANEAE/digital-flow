extends RefCounted
## Santa in the open: the letter, the landing, something for everybody, the round of the eight chimneys, and goodbye.
## groups: visit_letter visit_fly,visit_gifts visit_ride visit_ride4 visit_bye,visit_save visit_night visit_buttons visit_cost visit_ring visit_ring4
var T: Node

## Night, and nobody has ever been here.
func evening(day := 3) -> void:
	T.fresh(); G.days.n = day; G.visit.restore({}); G.santa.restore({}); G.santa._gone(999.0); G.uni.met = true; G.uni.title = "Marshmallow"; G.cat.met = true; G.cat.title = "Snowdrop"; G.goods.own = {}; G.goods.use = {}; G.goods.furnish(); T.play(); G.world.hurry = 0.64; G.world.set_time(0.64); T.at(6.0, -0.4, 0.0)
	for i in G.players.size(): G.players[i].position = G.world.at(5.0 + i * 0.9, -0.2)
## He is on his way in, `left` metres from where he stops.
func coming(left := 30.0) -> void:
	await T.frames(2); G.visit.begin(); await T.sim(0.2); G.visit.t = 0.0; await T.sim(0.1); var z := G.visit.z; z.s = z.path.get_baked_length() - left; z.v = 9.0; await T.sim(0.1)
func landed() -> void:
	await coming(12.0); for i in 600: await T.sim(0.05); if G.visit.act == "here": break
func gifts_out(secs := 60.0) -> void: for i in int(secs * 4.0): await T.sim(0.25); if G.visit.line.is_empty() and G.visit.flights.is_empty(): break
func gone() -> void: G.visit.restore({}); G.world.hurry = -1.0; G.goods.own = {}; G.goods.use = {}; for p in G.players: p.kit.carry = ""; G.goods.carry(p)
func said(t: String) -> bool: return Said.lines.any(func(q: Variant) -> bool: return t == q[1])

# ---------------------------------------------------------------- the letter
func t_visit_letter() -> void:
	evening(1); var v := G.visit; var p := G.player; G.world.hurry = -1.0; G.world.set_time(Days.MORNING)
	T.ok(not v.letter() and v.offer(p).is_empty(), "nobody gets letters on the first morning")
	for i in 5: G.main.done[Main.TASKS[i][0]] = Main.TASKS[i][2]
	T.ok(v.letter(), "after half the first list, the flag goes up"); G.main._guide = 1; T.ok(not v.letter(), "but never in the middle of the first lesson"); G.main._guide = 0
	await T.sim(1.5); v._wait = 0.0; G.ui.hush(); await T.sim(1.0); T.ok(G.ui.toast_l.text.begins_with("The flag on your mailbox"), "and you are told once (%s)" % G.ui.toast_l.text)
	T.ok(absf(G.days.flag.rotation.x) < 0.2, "and it is up for everybody to see (%.2f)" % G.days.flag.rotation.x)
	var b := v.box(); p.position = G.world.at(b.x - 0.5, b.z - 0.7); var o: Array = G.main.options(); T.ok(o.size() > 1 and o[1] == "Read the letter", "standing by the mailbox you can read it (%s)" % str(o.slice(0, 2)))
	var d := G.days.door(); p.position = d; T.ok(G.main.options()[1] == "Go to bed", "by the door you still go to bed")
	o = v.offer(p); p.position = G.world.at(b.x - 0.5, b.z - 0.7); (G.main.options()[2] as Callable).call(); await T.frames(3)
	T.ok(G.ui._menu_name == "letter" and G.main.state == "pause", "the page opens"); var page: Control = G.ui.menu.get_child(0); var r := page.get_global_rect(); T.ok(r.position.y >= 0.0 and r.end.y <= G.ui.menu.get_viewport_rect().size.y, "and fits on the screen (%d of %d high)" % [r.size.y, G.ui.menu.get_viewport_rect().size.y])
	v._later(); await T.frames(2); T.ok(G.main.state == "play" and not v.asked and not v.letter() and v.can_ask(), "another evening is fine, and the mailbox stays open")
	o = v.offer(p); T.ok(o[1] == "Write to Santa", "from now on you write (%s)" % o[1]); (o[2] as Callable).call(); await T.frames(2); v.send(); await T.frames(2)
	T.ok(v.asked and G.main.state == "play" and G.world.hurry == 0.64, "the evening comes by itself"); T.ok(v.offer(p).is_empty(), "one letter is enough")
	var t := 0.0
	while v.act == "" and t < 25.0: await T.sim(0.25); t += 0.25
	T.ok(v.act == "bells" and t < 15.0, "bells %.1f seconds after the letter" % t); await T.sim(8.0); T.ok(v.act == "in" and v.z.visible and G.santa.visible, "and then he comes in over the hill")
	t = 0.0
	while v.act == "in" and t < 60.0: await T.sim(0.25); t += 0.25
	T.ok(v.act == "here", "he lands after %.0f seconds" % t); T.ok(v.came == 1 and v.was == 1, "one visit"); gone()

# ---------------------------------------------------------------- the way there and back
func _grid() -> PackedByteArray: var f := FileAccess.open_compressed(Rays.DAT, FileAccess.READ, FileAccess.COMPRESSION_ZSTD); f.get_buffer(256 * 16); return f.get_buffer(Rays.GRID.x * Rays.GRID.y * Rays.GRID.z * 2)
func _full(g: PackedByteArray, p: Vector3) -> bool: var q := Vector3i(((p - Rays.ORIGIN) / 0.25).floor()); return q.x >= 0 and q.y >= 0 and q.z >= 0 and q.x < Rays.GRID.x and q.y < Rays.GRID.y and q.z < Rays.GRID.z and g[(q.z * Rays.GRID.y * Rays.GRID.x + q.y * Rays.GRID.x + q.x) * 2] != 0
func t_visit_fly() -> void:
	evening(); var g := _grid(); T.ok(_full(g, Vector3(10.6, 2.0, -9.5)) and not _full(g, Vector3(0, 20, 0)), "the map knows the big pine from the sky"); var v := G.visit; var z := Sleigh.make(); v.add_child(z); var hits := []; var posts := []; var steep := 0.0; var jump := 0.0; var gap := 0.0; var secs := []
	for q: Array in [["in", Visit.COME + Visit.LAND], ["round", Visit.RISE + Visit.ROUND + Visit.LAND], ["away", Visit.RISE + Visit.AWAY]]:
		z.place(G.world.at(3.0, -4.9), PI / 2); z.follow(Sleigh.way(q[1]), 9.0, 12.0 if q[0] == "in" else 0.0); var n := 0; var was := z.position; var wasd: Vector3 = z.deer[3].position
		while not z.done() and n < 12000:
			z.step(1.0 / 60.0); n += 1; if n > 1: jump = maxf(jump, z.position.distance_to(was) - z.v / 60.0); jump = maxf(jump, z.deer[3].position.distance_to(wasd) - z.v / 60.0 * 2.2)
			was = z.position; wasd = z.deer[3].position; steep = maxf(steep, absf(z.pitch)); if n % 4 != 0: continue
			var pts: Array[Vector3] = []; for i in 4: for h: float in [0.6, 1.2]: pts.append(z.deer[i].position + Vector3.UP * h)
			for x: float in [-0.75, 0.0, 0.75]: for w: float in [-0.9, 0.2, 1.4]: for h: float in [0.5, 1.2, 1.9]: pts.append(z.seat(Vector3(x, h, w)))
			for a in pts: if _full(g, a) and a.y - G.world.ground(a.x, a.z) > 0.45: hits.append([q[0], roundi(z.s), a.snappedf(0.1)])
			for c: Dictionary in G.world.circles: if c.h > 1.5: for a in pts: if a.y - G.world.ground(a.x, a.z) < c.h and Vector2(a.x - c.x, a.z - c.z).length() < c.r + 0.10: posts.append([q[0], roundi(z.s), c.kind])
			if q[0] != "away" and z.done(): gap = Vector2(z.position.x - 3.0, z.position.z + 4.9).length()
		secs.append("%s %.0f s, %.0f m" % [q[0], n / 60.0, z.path.get_baked_length()])
	T.ok(hits.is_empty(), "neither sleigh nor reindeer touch a tree or a roof: %s %s" % [", ".join(secs), str(hits.slice(0, 5))]); T.ok(posts.is_empty(), "nor a lamp post %s" % str(posts.slice(0, 5))); T.ok(steep < 0.62, "never steeper than %d degrees" % roundi(rad_to_deg(steep))); T.ok(jump < 0.06, "and no step is a jump (%.3f m)" % jump)
	z.queue_free(); var c := Sleigh.way(Visit.RISE + Visit.ROUND + Visit.LAND); var far := []; for q: Array in Visit.HOUSES: var ch := Visit.chimney(q[0]); var at := c.sample_baked(c.get_closest_offset(Vector3(ch.x, 9.3, ch.z))); far.append(G.flat(at - ch).length())
	T.ok(far.max() < 1.2, "all eight chimneys lie right below the way (%.1f m beside at most)" % far.max()); var o := []; for q: Array in Visit.HOUSES: o.append(c.get_closest_offset(Visit.chimney(q[0]) + Vector3.UP * 4.0)); var s := o.duplicate(); s.sort(); T.ok(o == s, "in the order he likes best %s" % str(o.map(func(x: float) -> int: return roundi(x))))
	for i in 8: var d := Visit.doorstep(i); T.ok(G.world.push_out(d, 0.12).distance_to(d) < 0.25 and G.flat(d - Visit.chimney(i)).length() < 7.5, "house %d has a doorstep (%.1f m from its chimney)" % [i, G.flat(d - Visit.chimney(i)).length()])
	gone()

# ---------------------------------------------------------------- everybody gets something
func t_visit_gifts() -> void:
	evening(); var v := G.visit; var p := G.player; var men := [G.builds.figure(5.0, -5.0, 0.0, [0.5, 0.36, 0.26], 1, 1.8), G.builds.figure(6.3, -4.0, 0.0, [0.5, 0.36, 0.26], 2, 1.8)]; var wall: Builds.Wall = G.builds._wall(10.0, -5.0, 0.3, 0.84, false); G.uni.position = G.world.at(12.0, -5.4); await landed(); T.ok(not is_instance_valid(wall) or not wall.alive, "a snow wall on the runway is snow again"); T.ok(G.flat(G.uni.position - Vector3(12.0, 0, -5.4)).length() > 0.5, "and nobody has run over Marshmallow"); T.ok(v.act == "here" and G.flat(v.z.position - Vector3(3, 0, -4.9)).length() < 0.2, "the sleigh stands between the fire and the big pine (%s)" % v.z.position.snappedf(0.1))
	T.ok(men.all(func(q: Builds.Pile) -> bool: return G.flat(q.position - v.z.position).length() > 1.7 and G.flat(q.position - Visit.SPOT).length() > 0.95 and absf(q.position.x - q.col.x) < 0.05), "two snowmen in the way have stepped aside, whole")
	await T.sim(2.2); T.ok(G.santa.mode == "free" and G.flat(G.santa.position - Visit.SPOT).length() < 0.6, "Santa has climbed down"); var o := v.offer(p)
	p.position = G.world.at(6.2, -2.4); await T.sim(1.0); o = v.offer(p); T.ok(o.size() > 1 and o[1] == "Open your present", "yours is ready at once (%s)" % str(o.slice(0, 2))); (o[2] as Callable).call(); await T.frames(2)
	T.ok(G.goods.has("globe") and G.goods.use.get("globe", false), "the first one is the globe"); T.ok(G.days.mine().get("present", "") == Goods.SANTA[0][2] and G.days.log.visit, "and the diary knows"); T.ok(v.offer(p).is_empty() or v.offer(p)[1] != "Open your present", "one each")
	await gifts_out(); for n: Npc in G.main.npcs: T.ok(said(Visit.FOR[n.kname][0]), "%s has opened theirs, standing %.1f m from him" % [n.kname, G.flat(n.position - G.santa.position).length()])
	T.ok(v.boxes.size() >= 7, "%d parcels lie on the snow, Biscuit's and the others' too" % v.boxes.size()); var near := 9.0; for a: Npc in G.main.npcs: for b: Npc in G.main.npcs: if a != b: near = minf(near, a.position.distance_to(b.position))
	T.ok(near > 0.45, "nobody stands in anybody (%.2f m)" % near); var d := v.z.deer[0]; p.position = d.position + Vector3(0, 0, 1.0); o = v.offer(p); T.ok(o.size() > 1 and o[1] == "Pet Noodle" or o[1] in ["Pet Thimble", "Pet Nutmeg", "Pet Bilberry"], "reindeer like to be petted (%s)" % o[1]); (o[2] as Callable).call(); await T.sim(0.5); T.ok(v.z.deer.any(func(q: Sleigh.Deer) -> bool: return q.pet > 0.0), "and lean into it")
	var ball := G.balls.spawn(p, G.santa.position + Vector3(0, 1.0, 3.0), Vector3(0, 0.5, -9.0)); await T.sim(1.0); T.ok(G.santa.stun <= 0.0 and G.santa.mode == "free", "a snowball has never hit him"); ball = null
	# what there is to get, one evening after the other
	var got := []; for i in 80:
		var q := v.pick(); if q.is_empty(): break
		got.append(q[0]); G.goods.own[q[0]] = true
	T.ok(got.slice(0, 3) == ["canes", "cracker", "deerloon"], "then the canes, the nutcrackers and the balloon %s" % str(got.slice(0, 5))); T.ok(got.size() > 20 and v.pick().is_empty(), "then things from the shops, %d in all" % got.size())
	v.got = {}; var cones := G.goods.cones; var posy := G.goods.posies; v.open(p); T.ok(G.goods.cones == cones + 15 and G.goods.posies == posy + 1, "and whoever has everything gets cones, and a flower to give away"); G.goods.posies = posy
	for q: Array in Goods.SANTA: T.ok(Shelf.PIX.has(q[0]) and Goods.item(q[0]) == q and (Shelf.PIX[q[0]] as Array).all(func(s: String) -> bool: return s.length() == (Shelf.PIX[q[0]][0] as String).length() and s.length() <= 12), "%s has a picture; it is called %s" % [q[0], Goods.spoken(q[2])])
	gone(); for q: Builds.Pile in men: G.world.dyn.erase(q.col); q.queue_free()

# ---------------------------------------------------------------- the round
func t_visit_ride() -> void:
	evening(); var v := G.visit; var p := G.player; await landed(); await gifts_out(); p.position = G.world.at(3.2, -3.4); await T.sim(0.3); var o := v.offer(p); T.ok(o.size() > 1 and o[1] == "Climb in", "there is a seat (%s)" % str(o.slice(0, 2))); (o[2] as Callable).call(); await T.sim(0.8)
	T.ok(p.mode == "sleigh" and G.flat(p.position - v.z.seat(Sleigh.SEATS[0])).length() < 0.1, "you sit"); o = G.main.options(); T.ok(o[1] == "Off we go!" and o[4] == "Climb out", "and say when")
	v.climb_out(p); await T.sim(0.8); T.ok(p.mode == "free" and v.seats == [null, null, null, null], "or climb out again"); v.board(p); await T.sim(0.7); G.dog.mode = "follow"; G.dog.pet = 0.0; G.dog.position = G.world.at(3.0, -2.8); v.go(p); await T.sim(1.0)
	T.ok(v.act == "up" and v.seats.all(func(k: Variant) -> bool: return k != null) and v.seats[1].kname == "Pip", "Pip, %s and %s would not miss it" % [v.seats[2].kname, v.seats[3].kname]); T.ok(G.dog.mode == "sleigh", "Biscuit sits next to Santa")
	var t := 0.0; var high := 0.0; var want := [0, 3, 6]; var early := false; var least := 9.0; var side := 0.0
	var heard := {}
	while v.act == "up" and t < 150.0:
		if G.ui.bubbles.has(G.santa): heard[G.ui.bubbles[G.santa].s] = true
		await T.sim(1.0 / 60.0); t += 1.0 / 60.0; high = maxf(high, v.z.position.y); if v.act != "up": break
		var h := v.next_house(); if h >= 0 and not h in want and absf(v.off[h] - Visit.AHEAD - v.z.s) < 0.5: v.drop(p)
		if h == 6 and not early and v.off[6] - Visit.AHEAD - v.z.s < 9.0: early = true; v.drop(p)
		least = minf(least, p.position.y - G.world.ground(p.position.x, p.position.z) if v.z.s > 40.0 and v.z.s < 400.0 else 9.0); side = maxf(side, p.position.distance_to(v.z.seat(Sleigh.SEATS[0]) + Vector3.DOWN * 0.4 * p.size))
	T.ok(Visit.HOUSES.all(func(q: Array) -> bool: return heard.has(q[1])), "he has something to say about every house (%d of 8)" % Visit.HOUSES.filter(func(q: Array) -> bool: return heard.has(q[1])).size())
	T.ok(v.act == "here" and t < 110.0, "round and back in %.0f seconds, %.0f m up at the highest" % [t, high]); T.ok(side < 0.02, "nobody slides about in the seat"); await T.sim(1.2)
	T.ok(v.went == ["santa", "in", "in", "santa", "in", "in", "door", "in"], "five down the chimney, one on the doorstep, and Santa saw to the other two: %s" % str(v.went)); T.ok(p.mode == "free" and absf(p.position.y - G.world.ground(p.position.x, p.position.z)) < 0.1 and G.main.npcs.all(func(n: Npc) -> bool: return n.mode == "free") and G.dog.mode == "follow", "everybody has solid snow under their boots again")
	T.ok(int(G.days.mine().sleigh) == 6 and G.days.mine().flew.size() == 3 and v.hearth and v.rides == 1, "the diary: six parcels, three friends beside you, and one down your own chimney"); T.ok(Friends.facts(G.days.mine(), "Pip").has("flew") and Friends.facts(G.days.mine(), "Bram").has("sleigh"), "Pip was there; Bram saw it from below")
	v.board(p); await T.sim(0.7); v.go(p); await T.sim(1.0); T.ok(v.act == "up", "and once more, if you like"); G.main._drop(p); T.ok(p.mode == "free" and p.position.y < 1.0, "whoever stops playing up there stands on the green"); var c := G.goods.cones; G.main._morning(); await T.sim(0.5)
	T.ok(v.act == "" and v.z == null and G.goods.cones == c + 10 and not v.hearth and v.owe.has("0"), "next morning: a parcel in the fireplace, and the unopened present under the big pine"); T.ok(not G.santa.visible and G.main.npcs.all(func(n: Npc) -> bool: return n.mode != "sleigh"), "and nobody sits in the air")
	gone()

func t_visit_ride4() -> void:
	T.fresh(); await T.crew(4); evening(); var v := G.visit; await landed(); for p in G.players: v.open(p)
	T.ok(G.players.map(func(p: Player) -> String: return G.days.mine(p).get("present", "")) == Goods.SANTA.map(func(q: Array) -> String: return q[2]), "four of you, four different presents"); T.ok(G.players[3].kit.carry == "deerloon" and G.goods.use.globe, "each is on show")
	for i in 3: v.board(G.players[i])
	await T.sim(0.7); v.go(G.players[0]); await T.sim(0.3); T.ok(v.act == "here" and v._said.has("wait"), "he asks after the fourth"); v.go(G.players[0]); await T.sim(0.5); T.ok(v.act == "up" and G.players[3].mode == "free" and v.seats[3] is Npc, "and leaves without them if that is what you want; Pip gets the seat"); G.main._drop(G.players[1]); G.party.leave(G.players[1]); await T.sim(0.5); T.ok(G.players.size() == 3 and v.seats[1] == null, "switching a controller off up there is fine")
	var t := 0.0
	while v.act == "up" and t < 150.0:
		await T.sim(1.0 / 60.0); t += 1.0 / 60.0; if v.act != "up": break
		var h := v.next_house(); if h >= 0 and absf(v.off[h] - Visit.AHEAD - v.z.s) < 0.6: for p in G.players: if p.mode == "sleigh": v._cool[p] = 0.0; v.drop(p)
	await T.sim(1.0); T.ok(v.went.count("in") == 8 and int(G.days.mine(G.players[0]).sleigh) == 8 and int(G.days.mine(G.players[1]).sleigh) == 8, "two of you: sixteen parcels for eight houses"); T.ok(not G.days.mine(G.players[2]).has("sleigh"), "who stayed below did not fly"); gone(); T.tidy()

# ---------------------------------------------------------------- goodbye, and what stays
func t_visit_bye() -> void:
	evening(); var v := G.visit; var p := G.player; await landed(); await T.sim(1.8); p.position = G.world.at(6.2, -2.4); await T.sim(0.4); await gifts_out(); await T.sim(3.6); v.got["0"] = true; var o := v.offer(p); T.ok(not (o.size() > 1 and o[1] == "Wave Santa off"), "nobody waves him off by accident"); await T.sim(45.0); o = v.offer(p); T.ok(o.size() > 1 and o[1] == "Wave Santa off", "only you say when he goes (%s)" % str(o.slice(0, 2))); v.got = {}; await T.sim(20.0); T.ok(v.act == "here", "he stays as long as you like")
	(o[2] as Callable).call(); T.ok(v.act == "bye" and v.owe.has("0"), "your present stays behind"); var t := 0.0
	while v.act == "bye" and t < 60.0: await T.sim(0.25); t += 0.25
	T.ok(v.act == "" and v.z == null and not G.santa.visible and t < 45.0, "gone after %.0f seconds" % t); T.ok(G.world.dyn.all(func(c: Dictionary) -> bool: return c.kind != "sleigh"), "nothing solid is left standing about"); await T.sim(9.0); T.ok(v.bits.size() == 8 and v.flights.is_empty(), "%d small parcels have come down on the green" % v.bits.size())
	T.ok(v.bits.all(func(m: Node3D) -> bool: return G.world.push_out(m.position, 0.2).distance_to(m.position) < 0.25), "where you can reach them"); var c := G.goods.cones; p.position = v.bits[0].position; await T.sim(0.2); T.ok(G.goods.cones == c + 2 and v.bits.size() == 7, "two cones in each")
	p.position = v._under["0"].position; await T.sim(0.2); T.ok(G.goods.has("globe") and v.owe.is_empty(), "the present under the big pine is yours"); T.ok(not v.can_ask(), "once an evening is enough for four reindeer"); c = G.goods.cones; G.main._morning(); T.ok(G.goods.cones == c + 14, "Biscuit brings in the rest"); G.days.n += 1; T.ok(v.can_ask(), "and the next day you can write again")
	G.world.hurry = 0.64; G.world.set_time(0.64); v.asked = true; await T.sim(4.0); T.ok(v.act == "bells", "he comes every time you ask"); gone()
func t_visit_save() -> void:
	evening(); var v := G.visit; await landed(); var st := Store.new(); var path := "user://visit_test.cfg"; var tree := {"settings": G.cfg.duplicate(true), "day": {"done": {}, "stats": {}, "finale": false, "men": [], "days": G.days.dump(), "friends": G.friends.dump(), "goods": G.goods.dump(), "cat": G.cat.dump(), "uni": G.uni.dump(), "santa": G.santa.dump(), "visit": v.dump()}}
	st.save(path, tree); var d: Dictionary = Store.new().open(path).day; T.ok(d.visit.came == 1 and d.visit.owe.has("0") and not d.visit.asked, "switching off while he is here: your present is kept (%s)" % str(d.visit)); T.ok(d.days.log.get("visit", false) and d.days.log.heard.size() > 0, "and the diary remembers")
	v.restore(d.visit); await T.sim(0.3); T.ok(v.act == "" and v._under.has("0") and v.z == null and G.santa.act == "away", "next time it lies under the big pine"); v.restore({}); await T.sim(0.1); T.ok(v._under.is_empty() and v.letter(), "a save from before he ever came has a letter in the box")
	await coming(200.0); T.ok(v.dump().asked and v.dump().came == 0, "switching off before he lands: he still means to come"); G.main.to_title(); await T.frames(3); T.ok(v.act == "" and v.asked and not G.santa.visible, "the title page waves him round once more"); G.main.start_play(); await T.sim(5.0); T.ok(v.act == "bells", "and here he is again"); v.restore({}); DirAccess.remove_absolute(ProjectSettings.globalize_path(path)); gone()
func t_visit_night() -> void:
	evening(1); var v := G.visit; G.world.set_time(0.64); await T.sim(60.0); T.ok(v.act == "", "not by himself on the very first night"); evening(2); for i in 100: await T.sim(1.0); if v.act != "": break
	T.ok(v.act != "", "but on the second, unasked, if you never read the letter"); gone(); evening(4); v.came = 1; await T.sim(60.0); T.ok(v.act == "", "after that he waits to be asked")
	evening(5); v.read = true; await T.sim(60.0); T.ok(v.act == "", "and whoever said \"some other evening\" is left in peace"); gone(); evening(4); v.came = 1
	v.asked = true; G.main.start_fight(); await T.sim(8.0); T.ok(v.act == "" and G.fight.state != "off", "never into the middle of a snowball fight"); G.fight.leave(); await T.sim(4.0); T.ok(v.act == "bells", "but right after"); gone()
	evening(3); await landed(); v.board(G.player); await T.sim(0.8); v.go(G.player); await T.sim(9.0); T.ok(v.act == "up" and G.player.position.y > 5.0, "high up"); G.main.start_fight(); await T.sim(2.0); T.ok(v.act == "here" and G.player.in_fight and G.player.mode == "free" and G.flat(G.player.position - Vector3(World.ARENA.x, 0, World.ARENA.y)).length() < 20.0 and G.main.npcs.all(func(n: Npc) -> bool: return n.mode != "sleigh"), "somebody rings the bell: down at once, and into the snow"); T.ok(v.went.all(func(s: String) -> bool: return s != ""), "Santa sees to the other houses"); G.fight.leave(); await T.sim(1.0); gone()
	G.friends.eve.s = "want"; evening(5); G.friends.eve.s = "want"; v.came = 0; T.ok(G.friends.eve.on(), "Juniper's evening"); await T.sim(50.0); T.ok(v.act == "", "is not interrupted"); v.send(); T.ok(not G.friends.eve.on(), "unless you ask him over: then the fire waits"); G.friends.eve.reset(); gone()

## The golden ring has to be where you can see it, at the moment that counts, from every seat and in every view.
func _rings(n: int) -> void:
	if n > 1: T.fresh(); await T.crew(n)
	evening(); var v := G.visit; await landed(); G.ui.hush(); v.line = []; v._said.all = true; v._said.who = true; v.t = 0.0; await T.sim(1.5); for p in G.players: v.board(p)
	await T.sim(0.8); v.go(G.players[0]); var good := {}; var all := {}; var t := 0.0; var worst := {}
	while v.act == "up" and t < 60.0:
		await T.frames(1); t += 1.0 / 60.0; var h := v.next_house(); if h < 0 or v.act != "up": break
		if absf(v.off[h] - Visit.AHEAD - v.z.s) > 2.9: continue
		for p in G.players:
			var ask: Control = G.split.panes[p.seat].ask[0] if n > 1 else G.ui.prompt; var see := Vector2(640, 360) if n > 1 else Vector2(1280, 720); var free := 0      # as on a television: without a screen the window here is a square
			var y: float = ask.get_meta("off").y; var r := Rect2(see.x / 2 - ask.size.x / 2, see.y + y - ask.size.y, ask.size.x, ask.size.y); var f := see.y / 2 / tan(deg_to_rad(p.cam.fov) / 2)
			for i in 8:
				var e := i * TAU / 8.0; var w := p.cam.global_transform.affine_inverse() * (v._ring.position + Vector3(cos(e), 0, sin(e)) * 0.95 * v._ring.scale.x); var q := see / 2 + Vector2(w.x, -w.y) / maxf(0.01, -w.z) * f; if w.z < 0.0 and Rect2(Vector2.ZERO, see).has_point(q) and not (ask.visible and r.has_point(q)): free += 1
			var k := [p.seat, h]; all[k] = int(all.get(k, 0)) + 1; good[k] = int(good.get(k, 0)) + int(free >= 5)
	var bad := []; var sum := 0.0
	for k: Array in all: var u: float = float(good[k]) / all[k]; sum += u; if u < 0.6: bad.append("seat %d house %d: %d%%" % [k[0], k[1], roundi(u * 100.0)])
	T.ok(all.size() == 8 * n, "eight houses for each of %d" % n); T.ok(bad.is_empty(), "the ring can be seen for %d%% of the golden moment on average, never for less than 60%%: %s" % [roundi(sum / maxf(1.0, all.size()) * 100.0), str(bad)]); gone(); T.tidy()
func t_visit_ring() -> void: await _rings(1)
func t_visit_ring4() -> void: await _rings(4)

## What it costs, on the main thread, while everybody is looking.
func t_visit_cost() -> void:
	evening(); var v := G.visit; await T.sim(1.0); var o := {}; var time := func(n: String, what: Callable) -> void: var t0 := Time.get_ticks_usec(); what.call(); o[n] = (Time.get_ticks_usec() - t0) / 1000.0
	time.call("bells", v.begin); await T.sim(3.0); time.call("arrives", v._arrive); v.z.s = v.z.path.get_baked_length() - 8.0; for i in 400: await T.sim(0.05); if v.act == "here": break
	v.line = []; v.t = 0.0; await T.sim(1.5); G.player.position = G.world.at(3.2, -3.2); v.board(G.player); await T.sim(0.8); time.call("off we go", v.go.bind(G.player)); var most := 0.0; var sum := 0.0; var n := 0
	while v.act == "up" and n < 6000: var t0 := Time.get_ticks_usec(); v.tick(1.0 / 60.0); var ms := (Time.get_ticks_usec() - t0) / 1000.0; most = maxf(most, ms); sum += ms; n += 1; if n % 60 == 0: await T.frames(1)
	print("    ms: ", o, "  each tick up there %.2f on average, %.1f at most" % [sum / n, most]); T.ok(o.values().max() < 120.0 and sum / n < 1.5, "the evening does not stutter"); gone()

## All of it with nothing but the buttons of a controller.
func t_visit_buttons() -> void:
	evening(); T._hands(); var v := G.visit; var p := G.player; G.main.using_pad = true; await landed(); p.position = G.world.at(6.2, -2.4); p.yaw = 0.0; p.cam_yaw = 0.0; await T.sim(5.0); await T.press(JOY_BUTTON_X); await T.sim(0.3); T.ok(G.goods.has("globe"), "X opens your present"); p.position = G.world.at(3.3, -3.3); await T.sim(0.6)
	T.ok(G.ui.prompt_l.text == "Climb in", "the prompt says so (%s)" % G.ui.prompt_l.text); await T.press(JOY_BUTTON_X); await T.sim(0.9); T.ok(p.mode == "sleigh", "X climbs in"); await T.press(JOY_BUTTON_A); await T.sim(0.9); T.ok(p.mode == "free", "A climbs out"); await T.press(JOY_BUTTON_X); await T.sim(0.9); await T.press(JOY_BUTTON_X); await T.sim(0.5); T.ok(v.act == "up", "X, and off")
	var t := 0.0; var how := 0
	while v.act == "up" and t < 150.0:
		await T.sim(1.0 / 60.0); t += 1.0 / 60.0; if v.act != "up": break
		var h := v.next_house(); if h >= 0 and not v.gave.has([0, h]) and absf(v.off[h] - Visit.AHEAD - v.z.s) < 1.2:
			how += 1; if how % 2: T._ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await T.sim(0.1); T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await T.sim(0.1)
			else: await T.press(JOY_BUTTON_X)
	await T.sim(1.0); T.ok(v.went.count("in") == 8, "the trigger or X, eight times: %s" % str(v.went)); T._hands_off(); G.main.using_pad = false; gone()

# ---------------------------------------------------------------- pictures
func look(from: Vector3, to: Vector3, fov := 52.0) -> void:
	var c := Camera3D.new(); c.fov = fov; c.far = 420; T.add_child(c); c.global_position = from; c.look_at(to); c.make_current(); c.reset_physics_interpolation(); G.ui.visible = false; G.main.photo = true
func s_visit_letter() -> void: evening(); var b := G.visit.box(); G.world.set_time(0.37); G.world.hurry = 0.37; G.player.position = G.world.at(b.x - 0.6, b.z - 0.9); await T.frames(8); G.visit.write(G.player); await T.frames(8)
func s_visit_air() -> void: evening(); await coming(66.0); var z := G.visit.z.position; look(Vector3(13, 2.2, 6), z + Vector3.UP * 0.5, 40.0); await T.frames(4)
func s_visit_land() -> void: evening(); await coming(13.0); look(Vector3(1.0, 2.6, 1.8), Vector3(7.5, 0.8, -5.0)); await T.frames(5)
func s_visit_here() -> void: evening(); await landed(); await T.sim(9.5); look(Vector3(1.4, 2.7, 2.4), Vector3(5.6, 0.7, -4.4), 58.0); await T.frames(4)
func s_visit_santa() -> void: evening(); await landed(); await T.sim(7.2); look(Vector3(6.9, 1.5, -1.0), Vector3(5.6, 0.85, -4.6), 50.0); await T.frames(4)
func _up(s: float) -> void:
	evening(); await landed(); G.visit.line = []; G.visit.t = 0.0; await T.sim(2.5); G.player.position = G.world.at(3.2, -3.4); G.dog.position = G.world.at(3.0, -2.8); G.visit.board(G.player); await T.sim(0.7); G.visit.go(G.player); await T.sim(0.6); G.visit.z.s = s; G.visit.z.v = 6.0; G.player.cam_yaw = G.visit.z.yaw; for i in 8: if G.visit.off[i] < s - 2.0: G.visit.went[i] = "in"
	G.ui.hush(); G.uni.visible = false
func s_visit_ride() -> void: await _up(72.0); await T.sim(0.8); G.player.cam_yaw = G.visit.z.yaw; G.player.cam_pitch = -0.27; await T.frames(6)
func s_visit_drop() -> void:
	await _up(100.0); G.player.cam_yaw = G.visit.z.yaw
	while G.visit.off[2] - Visit.AHEAD - G.visit.z.s > 0.6: await T.sim(0.02)
	G.visit.drop(G.player); G.player.cam_yaw = G.visit.z.yaw - 0.35; G.player.cam_pitch = -0.36; await T.sim(0.55); await T.frames(4)
func s_visit_lane() -> void: await _up(120.0); await T.sim(0.8); G.player.cam_yaw = G.visit.z.yaw; G.player.cam_pitch = -0.30; await T.frames(6)
func s_visit_top() -> void: await _up(372.0); await T.sim(0.8); G.player.cam_yaw = G.visit.z.yaw - 0.9; G.player.cam_pitch = -0.30; G.player._looked = 5.0; await T.frames(6)
## One whole round, a picture every few seconds. The computer only draws what is kept.
func s_visit_film() -> void:
	evening(); G.main.bot = true; await landed(); await gifts_out(); var p := G.player; p.position = G.world.at(3.2, -3.4); G.dog.position = G.world.at(3.0, -2.8); await T.sim(1.0); G.visit.board(p); await T.sim(0.8); G.visit.go(p); T.get_viewport().disable_3d = true; var n := 0; var t := 0.0; var v := G.visit
	while v.act == "up" or t < 3.0:
		await T.get_tree().physics_frame; t += 1.0 / 60.0; if v.act == "up": var h := v.next_house(); if h >= 0 and h != 3 and absf(v.off[h] - Visit.AHEAD - v.z.s) < 0.5: v.drop(p)
		if t > 0.8 + n * 3.6: T.get_viewport().disable_3d = false; for i in 4: await T.frames(1); t += 0.1
		if not T.get_viewport().disable_3d: await T.snap("film%02d" % n); n += 1; T.get_viewport().disable_3d = true
	T.get_viewport().disable_3d = false; await T.frames(3)
func s_visit_mine() -> void: evening(); await landed(); G.player.position = G.world.at(6.3, -2.2); G.player.cam_yaw = 0.35; G.player.yaw = 0.0; await T.sim(5.2); await T.frames(4)
func s_visit_mine2() -> void: evening(); await landed(); G.player.position = G.world.at(6.3, -2.2); G.player.cam_yaw = 0.35; G.player.yaw = 0.0; await T.sim(5.2); G.visit.open(G.player); await T.sim(5.0); await T.frames(4)
func s_visit_globe() -> void:
	evening(); G.goods.own.globe = true; G.goods.use.globe = true; G.goods.furnish(); var d := G.days.home; await T.sim(0.5); look(d * Vector3(2.2, 1.7, 9.4), d * Vector3(3.4, 0.7, 6.2), 45.0); await T.frames(6)
func s_visit_view() -> void: await _up(372.0); G.visit._said.top = true; var v := G.visit; v.z.s = v.off[-1] + 118.0; v.z.v = 13.0; await T.sim(2.6); await T.frames(5)
func s_visit_side() -> void: await _up(330.0); await T.sim(0.3); G.uni.visible = false; var z := G.visit.z; look(z.position + Vector3(0, 1.4, 0) + G.fwd(z.yaw + 1.9) * 6.2, z.position + G.fwd(z.yaw) * 1.4 + Vector3.UP * 0.7, 55.0); await T.frames(3)
func s_visit_moon() -> void: evening(); await landed(); G.visit.line = []; G.visit.bye(); await T.sim(3.0); G.visit.z.s = 58.0; await T.sim(0.6); look(Vector3(2.0, 1.6, 5.0), G.visit.z.position + Vector3(0, 1.0, 0), 34.0); await T.frames(4)
func s_visit_four() -> void:
	T.fresh(); await T.crew(4); evening(); await landed(); G.visit.line = []; G.visit.t = 0.0; await T.sim(2.0); for p in G.players: G.visit.board(p)
	await T.sim(0.7); G.visit.go(G.players[0]); await T.sim(0.5); G.visit.z.s = 74.0; G.visit.z.v = 6.0; G.visit.went[0] = "in"; G.ui.hush(); await T.sim(0.8); for p in G.players: p.cam_yaw = G.visit.z.yaw; p.cam_pitch = -0.52      # where the game itself puts them
	await T.frames(6)
func s_visit_things() -> void:
	evening(); for q: String in ["globe", "canes", "cracker"]: G.goods.own[q] = true; G.goods.use[q] = true
	G.goods.furnish(); G.player.kit.carry = "deerloon"; G.goods.carry(G.player); G.world.set_time(0.60); var d := G.days.home; G.player.position = d * Vector3(0.7, 0, 8.4); G.player.position.y = G.world.ground(G.player.position.x, G.player.position.z); G.player.yaw = G.yaw_of(-d.basis.z); await T.sim(1.0); look(d * Vector3(-1.0, 2.4, 12.2), d * Vector3(-0.4, 1.0, 4.6), 52.0); await T.frames(8)
