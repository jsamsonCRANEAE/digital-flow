extends RefCounted
## The Full Basket from the inside: grocery.gd, grocery_build.gd, stock.gd, basket.gd, hotcorner.gd, shopper.gd
## groups: sp_room,sp_in sp_buy,sp_four sp_ends sp_warm sp_folk sp_talk sp_look sp_keys
var T: Node
const S := Grocery.O

func start(n := 1, alone := true) -> void:
	T.fresh(); T._hands(); G.larder.restore({}); G.goods.cones = 40; await T.crew(n); T.play(); G.main.using_pad = false; G.grocery.begin(); G.grocery.folk.closed = alone; G.grocery.folk.clear()
	var t0 := Time.get_ticks_msec(); while not G.grocery.whole(): await T.frames(1)
	if Time.get_ticks_msec() - t0 > 300: print("    the shop was built after another %d ms" % (Time.get_ticks_msec() - t0))
	await T.sim(0.2)
func end() -> void: G.larder.restore({}); T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
func at(p: Player, x: float, z: float, yaw := 0.0) -> void: p.mode = "free"; p.vel = Vector3.ZERO; p.position = S + Vector3(x, 0, z); p.yaw = yaw; p.cam_yaw = yaw; p.cam_pitch = -0.18; p._focus = Vector3.ZERO; p._swing = 0.0; p.reset_physics_interpolation()
func says(p: Player) -> Array: var o: Array = []; G.turn(p, func() -> void: o.assign(G.main.options())); return o
func does(p: Player, second := false) -> void: var o := says(p); G.turn(p, o[5 if second else 2])

func t_sp_room() -> void:
	await start(); var w := G.world; var lo := 99.0
	for i in 26: for j in 20: lo = minf(lo, w.height(-60.25 + i * 0.5, -67.75 + j * 0.5))
	T.ok(lo > 4.5, "the hill is %.1f m high where the room is" % lo); T.ok(w.lamps.size() < 120, "%d lamps" % w.lamps.size())
	var g := G.grocery; var all := {}; for s in g.spots: all[s.id] = true
	var miss := Foods.LIST.keys().filter(func(k: String) -> bool: return not all.has(k)); T.ok(miss.is_empty() and all.has("fish"), "everything in the cook book lies somewhere (%d kinds, %d places, missing %s)" % [all.size(), g.spots.size(), miss])
	for season in 4: for id: String in Stock.SEASON[season]: T.ok(Stock.spots(season).any(func(s: Stock.Spot) -> bool: return s.id == id), "%s is on the table in %s" % [id, Season.NAMES[season]])
	for id: String in all: if not Stock.SAYS.has(id): T.ok(false, "nobody has anything to say about %s" % id)
	# can you stand in front of everything, and get there from the door?
	var seen := {}; var todo: Array = [Vector2i(-6, 14)]; var at_ := func(c: Vector2i) -> Vector3: return S + Vector3(c.x * 0.25, 0, c.y * 0.25)
	while not todo.is_empty():
		var c: Vector2i = todo.pop_back(); if seen.has(c) or absi(c.x) > 24 or absi(c.y) > 18: continue
		if G.flat(Grocery.push_out(at_.call(c), 0.27) - at_.call(c)).length() > 0.02: continue
		seen[c] = true; for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]: todo.append(c + d)
	print("    ", seen.size(), " squares to stand on")
	for s in g.spots:
		var near := INF; for c: Vector2i in seen: near = minf(near, G.flat(at_.call(c) - S - s.eye).length())
		if near > 1.3: T.ok(false, "%s %s: %.2f m" % [s.id, s.dept, near])
	T.ok(Grocery.SEATS.all(func(q: Array) -> bool: return seen.keys().any(func(c: Vector2i) -> bool: return G.flat(at_.call(c) - S - q[0]).length() < 0.80)), "and to every seat")
	var tri := 0; for n: MultiMeshInstance3D in g.heaps.values(): var q: int = (n.multimesh.mesh.surface_get_array_index_len(0) / 3); tri += q * n.multimesh.instance_count
	var room := 0; for n: Node in g.get_children(): if n is MeshInstance3D and n.mesh is ArrayMesh: room += (n.mesh as ArrayMesh).surface_get_array_index_len(0) / 3
	print("    triangles: %d on the shelves in %d heaps, %d the room itself" % [tri, g.heaps.size(), room])
	T.ok(Grocery.unknown.is_empty(), "every sign can be written out %s" % [Grocery.unknown]); await end()

func t_sp_in() -> void:
	await start(); var p := G.player; var q := Grocery.porch(); p.mode = "free"; p.position = q; await T.sim(0.1); var o := says(p); T.ok(o[1] == "Go into The Full Basket" and o[4] == "Ask at the counter", "the door says %s" % [o.slice(0, 2)])
	G.dog.home = false; G.dog.pal = p; G.dog.position = q + Vector3(0.8, 0, 0); G.dog.mode = "follow"; does(p); await T.sim(1.2); T.ok(House.room(p) == 3 and G.grocery.visible, "inside (%s)" % [p.position - S]); T.ok(House.room(G.dog) == 3, "and the dog on the mat"); at(p, 3.0, 2.8); await T.sim(2.0); T.ok(G.flat(G.dog.position - S - Grocery.MATS[0]).length() < 0.6, "where he stays (%s)" % [G.dog.position - S])
	at(p, GroceryBuild.DOOR, 3.9); await T.sim(0.2); o = says(p); T.ok(o[1] == "Go outside", "and out again"); does(p); await T.sim(1.2); T.ok(House.room(p) == 0 and G.flat(p.position - q).length() < 1.0 and House.room(G.dog) == 0, "both of you"); T.ok(not G.grocery.visible, "nobody sees it now"); await end()

## Somebody goes there, looks at it, and presses the button.
func stand(p: Player, s: Stock.Spot) -> void:
	var q := S
	for d: float in [0.75, 0.9, 1.05, 1.2]:
		q = S + s.eye * Vector3(1, 0, 1) + s.out * d; if G.flat(Grocery.push_out(q, 0.27) - q).length() < 0.02: break
	q = Grocery.push_out(q, 0.27); at(p, q.x - S.x, q.z - S.z, G.yaw_of(S + s.eye - q)); p.cam_pitch = asin(clampf((s.eye.y - 0.95) / 1.9, -0.55, 0.55)) - 0.20
func fetch(p: Player, id: String) -> bool:
	for s in G.grocery.spots:
		if s.id != id: continue
		stand(p, s); await T.sim(0.1); var o := says(p); if G.grocery.carry.cart(p).eye != s: continue
		var n := G.grocery.carry.cart(p).items.size(); G.turn(p, o[2]); var t := 0.0
		while t < 8.0 and G.grocery.carry.cart(p).items.size() == n: await T.sim(0.2); t += 0.2
		return G.grocery.carry.cart(p).items.size() == n + 1
	return false
func till(p: Player) -> void: at(p, Basket.DESK.x + 0.1, Basket.DESK.z + 0.1)

func t_sp_buy() -> void: # a whole recipe, alone: every one of them, from the list to the shelf at home
	await start(); var p := G.player; var c := G.grocery.carry; at(p, -0.85, 3.5, PI); await T.sim(0.1); var o := says(p); T.ok(o[1] == "Take a basket", "a basket by the door (%s)" % [o.slice(0, 2)]); does(p); await T.sim(0.3); T.ok(c.cart(p).kind == "basket" and c.cart(p).node != null, "in your hand")
	G.cook.plan = "soup"; var l := Cook.missing("soup"); T.ok(l.size() == 8, "%d things on the list" % l.size()); at(p, 0.0, 0.0); await T.sim(0.6); T.ok(c.lists.has(p) and c.marks.filter(func(m: Node3D) -> bool: return m.visible).size() == 8, "the list is in the corner, with an arrow over each of them"); var had := G.goods.cones; var cost := Grocer.cost(l)
	for id: String in l: T.ok(await fetch(p, id), "took the %s" % Stock.said(id))
	T.ok(c.list().is_empty() and Grocer.list().size() == 8 and G.larder.food.is_empty(), "all in the basket, and not yet yours"); stand(p, c.spot_of("carrot")); await T.sim(0.1); o = says(p); T.ok(o.size() > 4 and o[4] == "Put one back", "one can go back"); does(p, true); await T.sim(0.5); T.ok(c.list() == ["carrot"], "then it is on the list again"); await fetch(p, "carrot")
	at(p, 3.95, 2.5); await T.sim(0.1); o = says(p); var w := o.find("Weigh the carrots"); T.ok(w > 0, "the scale says %s" % [o.filter(func(x: Variant) -> bool: return x is String)])
	if w > 0: G.turn(p, o[w + 1])
	await T.sim(1.6); T.ok(absf(c._needle) > 0.5 and c.cart(p).note.contains("grams"), "%s" % c.cart(p).note); await T.sim(3.0)
	till(p); await T.sim(0.1); o = says(p); T.ok(o[1] == "Pay: %s" % Basket.cones(cost), "the till: %s" % o[1]); does(p); T.ok(G.goods.cones == had - cost and Cook.missing("soup").is_empty(), "paid, and on your shelf at home that very moment"); T.ok(p.mode == "till", "you stand there"); var t := 0.0
	while p.mode == "till" and t < 20.0: await T.sim(0.25); t += 0.25
	T.ok(p.mode == "free" and c.cart(p).items.is_empty() and c.cart(p).bag != null, "packed after %.1f seconds" % t); print("    Barley said: ", Said.lines.slice(-3)); at(p, GroceryBuild.DOOR, 3.9); await T.sim(0.1); does(p); await T.sim(1.2); T.ok(House.room(p) == 0 and is_instance_valid(c.cart(p).bag) and c.cart(p).bag.is_visible_in_tree(), "out of the door with a full bag")
	G.house._through(p, true); await T.sim(0.2); T.ok(c.cart(p).bag == null and p.grips.is_empty(), "unpacked at home"); G.house._through(p, false)
	var missed := []; for id: String in Recipes.BOOK: # and the other twenty-five, without the walking
		G.larder.restore({}); G.goods.cones = 40; G.cook.plan = id; G.grocery._through(p, true); await T.sim(0.1)
		for k: String in Cook.missing(id):
			var got: bool = await fetch(p, k); if not got: missed.append([id, k])
		till(p); await T.sim(0.05); G.grocery.carry.pay(p); p.mode = "free"; await T.sim(0.05); if not Cook.missing(id).is_empty(): missed.append([id, Cook.missing(id)])
	T.ok(missed.is_empty(), "all %d recipes can be shopped for: %s" % [Recipes.BOOK.size(), missed]); G.cook.plan = ""; await end()

func t_sp_four() -> void: # four of you, each with something else on your mind
	await start(4); var P := G.players; var c := G.grocery.carry; for p in P: G.grocery._through(p, true)
	await T.sim(0.4); G.cook.plan = "shepherd"; var l := Cook.missing("shepherd"); var i := 0
	for k: String in ["basket", "trolley", "small"]: c.basket(P[i], k); i += 1
	T.ok(not c.free_("small") and c._parked.small.visible == false, "one trolley each"); i = 0
	for id: String in l: T.ok(await fetch(P[i % 4], id), "%s took the %s" % [P[i % 4].kname, Stock.said(id)]); i += 1
	T.ok(c.cart(P[3]).kind == "arms" and c.cart(P[3]).size() == 2, "two things in the arms of the fourth"); await T.sim(0.6)
	for p in P: T.ok(c.cart(p).items.all(func(q: Dictionary) -> bool: return (q.n as Node3D).global_position.distance_to(p.position) < 1.5), "what %s carries is with them" % p.kname)
	for p in P: p.wish = Vector3.ZERO
	at(P[1], 0.0, 0.0, 0.0); await T.sim(0.3); var q := P[1].position; G.main.drive = false
	for j in 200: P[1].wish = Vector3(0, 0, -1); P[1].yaw = 0.0; await T.get_tree().physics_frame
	G.main.drive = true; T.ok(Grocery.push_out(c.cart(P[1]).node.global_position, 0.22).distance_to(c.cart(P[1]).node.global_position) < 0.12, "a trolley does not go through the counter (%s)" % [c.cart(P[1]).node.global_position - S]); print("    went ", P[1].position - q)
	var had := G.goods.cones; var sum: int = P.reduce(func(n: int, p: Player) -> int: return n + Basket.worth(c.cart(p)), 0)
	for p in P: till(p); p.position.x += p.seat * 0.1; c.pay(p)
	T.ok(G.goods.cones == had - sum and Cook.missing("shepherd").is_empty(), "all four pay at once: %d cones" % sum); await T.sim(8.0); T.ok(P.all(func(p: Player) -> bool: return p.mode == "free" and c.cart(p).bag != null), "and all four have a bag"); G.cook.plan = ""; await end()

func t_sp_ends() -> void: # whatever comes between: nothing is lost, nothing is left over
	for how: String in ["asked", "back", "bed", "title", "off", "home", "fight", "midpay"]:
		await start(2); var P := G.players; var p := P[0] if how != "off" else P[1]; var c := G.grocery.carry; var g := G.grocery; g._through(p, true); await T.sim(0.2); c.basket(p, "basket"); await fetch(p, "apple"); await fetch(p, "honey"); var had := G.goods.cones; T.ok(c.cart(p).items.size() == 2, "%s: two things in the basket" % how)
		match how:
			"asked", "back":
				at(p, GroceryBuild.DOOR, 3.9); await T.sim(0.1); does(p); await T.sim(2.4); T.ok(House.room(p) == 3 and G.flat(g.barley.position - p.position).length() < 2.0, "Barley comes after you (%.1f m)" % G.flat(g.barley.position - p.position).length()); var o := says(p); T.ok(o[1] == "Write it down, please" and o[4] == "Put it back", "and asks"); does(p, how == "back"); await T.sim(1.4); T.ok(House.room(p) == 0, "off you go")
				if how == "asked": T.ok(G.goods.cones == had - 2 and G.larder.have("honey") > 0, "it was written down")
				else: T.ok(G.goods.cones == had and G.larder.food.is_empty(), "it went back")
			"bed": await G.main.sleep(); await T.sim(0.5); T.ok(House.room(p) != 3 and G.goods.cones >= had, "a new day")
			"title": G.main.to_title(); await T.frames(3); T.ok(House.room(p) != 3, "back at the title"); T.play()
			"off": G.party.leave(p); await T.sim(0.3); T.ok(G.players.size() == 1, "somebody switched off")
			"home": g._through(p, false); await T.sim(0.3)
			"fight": G.main.start_fight(); await T.sim(0.5); T.ok(G.players.all(func(q: Player) -> bool: return not Grocery.here(q)), "a snowball fight"); G.fight.leave()
			"midpay": till(p); c.pay(p); await T.sim(0.9); g._through(p, false); await T.sim(0.4); T.ok(G.larder.have("honey") > 0 and G.goods.cones == had - 2, "called away at the till: it is yours")
		await T.sim(0.6); if how != "off": T.ok(c.cart(p).items.is_empty() and c.cart(p).kind == "", "%s: no basket in the snow" % how)
		T.ok(G.larder.food.values().all(func(n: int) -> bool: return n >= 0) and p_free(), "%s: your hands are your own" % how); await T.frames(2); var left := c.get_children().filter(func(n: Node) -> bool: return n is MeshInstance3D and not n.is_queued_for_deletion()).size(); T.ok(left <= (1 if how == "asked" or how == "midpay" else 0), "%s: nothing lies about (%d things)" % [how, left]); await end()
func p_free() -> bool: return G.players.all(func(p: Player) -> bool: return p.mode != "till")

func t_sp_warm() -> void: # the warm corner: order, carry, sit, eat; here, by the fire, at home, and tomorrow
	await start(); var p := G.player; var g := G.grocery; var w := g.warm
	for season in 4: for day in 6: for id: String in HotCorner.menu(season, day): if not HotCorner.DISH.has(id): T.ok(false, "nobody can cook %s" % id)
	T.ok(HotCorner.in_it("chowder") == ["milk", "gluten", "fish"], "on the label of the chowder: %s" % [HotCorner.in_it("chowder")]); T.ok(HotCorner.in_it("peasoup").has("celery") and HotCorner.in_it("roast").is_empty(), "celery in the pea soup, nothing in the potatoes")
	var had := G.goods.cones; at(p, HotCorner.FRONT, HotCorner.AT[4], PI / 2); await T.sim(0.2); var o := says(p); T.ok(o[1].begins_with(HotCorner.named(w.today[4])), "the kettle: %s" % o[1]); does(p); T.ok(G.goods.cones == had - 2 and w.mine(p) == [w.today[4]], "ordered, paid, and yours")
	var t := 0.0
	while w.waiting(p) and t < 15.0: await T.sim(0.2); t += 0.2
	T.ok(t < 8.0, "Millet took %.1f seconds" % t); await T.sim(0.3); T.ok(is_instance_valid(w.held[p][1]) and p.grips.size() == 3, "in both hands")
	g.use(p, 1); await T.sim(1.0); o = says(p); T.ok(o[1].begins_with("Eat the"), "on the stool: %s" % o[1]); does(p); t = 0.0
	while not w.mine(p).is_empty() and t < 60.0: await T.sim(0.5); t += 0.5
	T.ok(w.mine(p).is_empty() and not G.feast.eaters.has(p) and p.grips.is_empty(), "eaten in %.0f seconds" % t); p.stand_up(); await T.sim(0.2); T.ok(p.mode == "free" and Grocery.here(p), "and up again")
	for i in 3: w.order(p, ["shepherd", "roast", "fishpie"][i])
	t = 0.0
	while w.waiting(p) and t < 30.0: await T.sim(0.5); t += 0.5
	T.ok(w.mine(p).size() == 3, "three more to take along (%.0f s)" % t); g._through(p, false); await T.sim(0.5); T.ok(is_instance_valid(w.held[p][1]) and (w.held[p][1] as Node3D).is_visible_in_tree() and not g.visible, "carried through the snow, where everybody can see it"); var s := G.world.seats[2]; p.position = s; p.sit_at(s, -s); await T.sim(1.0); o = says(p); T.ok(o[1] == "Eat the lentil pie", "by the campfire: %s" % o[1]); does(p); await T.sim(3.0); p.stand_up(); await T.sim(0.3); T.ok(w.mine(p).size() == 3 and p.grips.size() == 3, "somebody called, and the pie waits")
	G.house._through(p, true); await T.sim(0.2); G.house.use(p, 0); await T.sim(1.0); does(p); t = 0.0
	while w.mine(p).size() == 3 and t < 60.0: await T.sim(0.5); t += 0.5
	T.ok(w.mine(p) == ["roast", "fishpie"], "one eaten on the couch"); var d := g.dump(); g.restore(JSON.parse_string(JSON.stringify(d))); T.ok(w.mine(p) == ["roast", "fishpie"], "the rest is still there tomorrow"); g.restore({}); T.ok(w.mine(p).is_empty() and not g.been, "an older save has never been here")
	p.stand_up(); await T.sim(0.3); g._through(p, true); at(p, -3.55, 1.72, PI / 2); await T.sim(0.2); o = says(p); T.ok(o[1] == "Ask for a biscuit", "and a biscuit"); does(p); T.ok(w.mine(p) == ["biscuit"], "for nothing"); await end()

## The shop alone, without the rest of the game, as fast as it goes. What everybody does is counted.
func run(secs: float, each := Callable()) -> Dictionary:
	var g := G.grocery; var f := g.folk; var dt := 1.0 / 30.0; var o := {"most": 0, "sum": 0, "n": 0, "close": 0, "inside": 0, "pairs": 0, "us": 0, "worst": 0, "still": {}, "long": 0.0, "who": {}, "says": 0, "wall": 0, "max": 0.0, "out": 0, "slow": {}}; var n := int(secs / dt); var born := {}; var last := {}
	for i in n:
		g._t += dt; G.world.set_time(fmod(0.05 + 0.4 * i / n, 1.0)); for x: Npc in G.main.npcs: if f.has(x): G.be(G.players[0]); x.think(dt); x.step(dt)
		G.home(); var t0 := Time.get_ticks_usec(); g._physics_process(dt); var us := Time.get_ticks_usec() - t0; o.us += us; o.worst = maxi(o.worst, us); if us > 4000: o.slow[snappedf(i * dt, 0.1)] = [us / 1000, f.who.map(func(x: Shoppers.Shopper) -> String: return "%s %s" % [x.n, x.todo[0][0] if not x.todo.is_empty() else ""])]
		if each.is_valid(): each.call(i * dt)
		var l := f.about(); o.most = maxi(o.most, l.size()); o.sum += l.size(); o.n += 1
		for a in l:
			o.who[a.n] = true; if not born.has(a): born[a] = i
			if a.seat >= 0: continue
			var q := Grocery.push_out(a.k.position, 0.10); if G.flat(q - a.k.position).length() > 0.02 or not Grocery.here(a.k): o.wall += 1
			for b in l: if b != a and b.seat < 0: o.pairs += 1; var d := G.flat(a.k.position - b.k.position).length(); if d < 0.36: o.close += 1
			if not last.has(a) or G.flat(last[a][0] - a.k.position).length() > 0.3 or a.todo.size() != last[a][2]: last[a] = [a.k.position, i, a.todo.size()]
			elif (i - int(last[a][1])) * dt > 45.0: o.still[a.n] = [a.todo[0] if not a.todo.is_empty() else "", a.stage, a.k.position - S, a.stand]
		for a: Variant in born.keys(): if not a in f.who: o.max = maxf(o.max, (i - int(born[a])) * dt); born.erase(a); last.erase(a)
		if i % 90 == 0: await T.get_tree().process_frame
	return o
func t_sp_folk() -> void: # customers, for an hour of their time
	await start(1, false); var g := G.grocery; var f := g.folk; G.world.set_time(0.05); g._through(G.player, true); at(G.player, 0.0, 1.9, 0.4); var secs := float(OS.get_environment("SECS")) if OS.has_environment("SECS") else 900.0
	var o := await run(secs); print("    %d s: %s" % [secs, {"most": o.most, "mean": snappedf(float(o.sum) / o.n, 0.1), "ms": snappedf(o.us / 1000.0 / o.n, 0.001), "worst ms": snappedf(o.worst / 1000.0, 0.1), "steps over 4 ms": o.slow.size(), "close %": snappedf(100.0 * o.close / maxf(1.0, o.pairs), 0.01), "in walls": o.wall, "longest visit": o.max, "stats": f.stats, "who": o.who.keys()}]); print("    slow: ", str(o.slow).left(900))
	T.ok(o.most >= 4 and o.most <= 8, "never more than %d at once" % o.most); T.ok(f.stats.paid > secs / 60.0, "%d paid" % f.stats.paid); T.ok(o.still.is_empty(), "nobody is stuck: %s" % [o.still]); T.ok(float(o.close) / maxf(1.0, o.pairs) < 0.004, "nobody stands in anybody (%.2f %%)" % (100.0 * o.close / maxf(1.0, o.pairs))); T.ok(o.wall == 0, "nor in a shelf (%d)" % o.wall); T.ok(o.max < 420.0, "the longest visit took %.0f s" % o.max)
	f.clear(); f._came.clear(); f.awake = true; f._next = 999.0; f.invite("Mo"); var b := {}; o = await run(70.0, func(t: float) -> void:
		for s in f.about(): b[s.n] = [s.kind, s.todo[0] if not s.todo.is_empty() else []])
	T.ok(b.has("Mo") and b.has("Tansy"), "Mo brings Tansy: %s" % [b])
	g._through(G.player, false); await T.sim(0.5); T.ok(f.about().is_empty(), "when you have gone, the room is empty"); f.clear(); T.ok(f.who.is_empty() and G.main.npcs.all(func(x: Npc) -> bool: return not Grocery.here(x) and x.visible) and G.main.keepers.values().all(func(k: Keeper) -> bool: return k.id == "grocer" or k.position.distance_to(Lane.behind(Lane.shop(k.id))) < 0.1), "and everybody is where they belong"); var t0 := Time.get_ticks_usec(); for i in 600: g._physics_process(1.0 / 60.0); g._process(1.0 / 60.0)
	var idle := (Time.get_ticks_usec() - t0) / 600000.0; print("    nobody in there: %.3f ms a step" % idle); T.ok(idle < 0.25, "and costs next to nothing"); await end()

func t_sp_talk() -> void: # what they say is so, and you always go first
	await start(); var g := G.grocery; var f := g.folk; var p := G.player; g._through(p, true); at(p, 0.0, 0.0); f.awake = true; f._next = 999.0; G.cook.plan = ""; g.carry.basket(p, "basket"); await fetch(p, "leek")
	var s := f.invite("Linnea", true); at(p, 0.0, 1.0); f._put(s, Vector3(0.0, 0, 0.0), 0.0); s.todo = [["take", g.carry.spot_of("honey")]]; await T.sim(0.1); var o := says(p); T.ok(o.size() > 2 and o[1] == "Talk to Linnea", "somebody to talk to: %s" % [o.slice(0, 2)]); does(p); await T.sim(0.2); T.ok(Said.lines.back() == ["Linnea", ShopTalk.FIRST.Linnea], "first they say who they are: %s" % [Said.lines.back()])
	var here := s.k.position; await T.sim(1.5); T.ok(G.flat(s.k.position - here).length() < 0.15 and s.hush > 0.0, "and stand still for it"); G.larder.cooked("beetsoup"); await T.sim(0.1); var l := ShopTalk.lines(f, s, p); print("    ", l.map(func(q: Array) -> String: return q[1])); T.ok(l.any(func(q: Array) -> bool: return q[1].contains("beetroot soup")), "they know what you cooked"); T.ok(l.any(func(q: Array) -> bool: return (q[1] as String).to_lower().contains("leeks")), "and what is in your basket"); T.ok(l.any(func(q: Array) -> bool: return q[1].contains(HotCorner.said(g.warm.today[6]))), "and what is in the pan")
	for season in 4: G.season.set_(season); g.stock(); g.warm.lay(); for n: String in Shoppers.FOLK.keys() + ["Pip", "Merino"]: s.n = n; for i in 3: for q: Array in ShopTalk.lines(f, s, p): if (q[1] as String).length() > 120 or (q[1] as String).contains("{"): T.ok(false, "%s: %s" % [n, q[1]])
	G.season.set_(0); g.stock(); g.warm.lay(); s.n = "Linnea"; s.hush = 0.0; f.chats.clear(); var sh := f.invite("Runa", true); sh.todo = [["pay"], ["out"]]; sh.stage = 0; f._put(sh, Vector3(-1.9, 0, -0.9), 0.0); s.todo = [["pay"], ["out"]]; s.stage = 0; await T.sim(0.8); till(p); p.position.z += 0.5; await T.sim(2.5); till(p); await T.sim(0.1); o = says(p); T.ok(o[1].begins_with("Pay"), "two are at the till, and you can pay: %s" % o[1]); does(p); var t := 0.0
	while p.mode == "till" and t < 15.0: await T.sim(0.25); t += 0.25
	T.ok(p.mode == "free" and g.carry.cart(p).bag != null, "packed after %.1f s" % t); var near := INF; for q in f.about(): near = minf(near, G.flat(q.k.position - p.position).length()); T.ok(near > 0.4, "nobody stood in you (%.2f m)" % near)
	f.clear(); f.awake = true; var tall := f.invite("Ansel", true); var tiny := f.invite("Tansy", true); f._put(tall, Vector3(0.0, 0, 1.0), 0.0); f._put(tiny, Vector3(0.2, 0, -2.8), 0.0); tall.todo = [["take", g.carry.spot_of("bread")], ["out"]]; tall.stage = 0; tiny.todo = [["take", g.carry.spot_of("honey")], ["out"]]; tiny.stage = 0; var had := tiny.items.size(); var asked := false; t = 0.0
	while t < 20.0 and tiny.items.size() == had: await T.sim(0.25); t += 0.25; asked = asked or not tall.todo.is_empty() and tall.todo[0][0] == "help"
	T.ok(asked and tiny.items.size() == had + 1, "Ansel reaches the honey down for Tansy after %.1f s" % t)
	g._through(p, false); await T.sim(0.3); T.ok(f.met.Linnea.new == "leek", "they saw the leeks go out of the door"); f.clear(); G.days.n += 1; f.morning(); g._through(p, true); f.awake = true; f._next = 999.0; s = f.invite("Linnea", true); l = ShopTalk.lines(f, s, p); T.ok(l[0][1].contains("leeks"), "the next day: %s" % l[0][1]); T.ok(Friends.facts({"shopped": {"Pip": 1.0}}, "Pip").has("shop") and not Friends.facts({"shopped": {"Pip": 1.0}}, "Otis").has("shop"), "Pip remembers as well, if Pip was there")
	var d: Dictionary = JSON.parse_string(JSON.stringify(g.dump())); g.restore(d); T.ok(f.met.Linnea.saw == "leek" and g.last.id == "beetsoup", "and it is in the save"); G.main.keepers.grocer.visible = true; await end()

func t_sp_look() -> void: # does everything lie in its crate?
	await start(); var g := G.grocery
	for season in 4:
		G.season.set_(season); g.stock(); await T.sim(0.1); while g._build > 0: await T.frames(1)
		for s in g.spots:
			var n: MultiMeshInstance3D = g.heaps[s.id]; var l: Array = n.get_meta("lie"); var box := n.multimesh.mesh.get_aabb()
			for i in s.n:
				var b: AABB = s.t.affine_inverse() * (l[s.first + i] as Transform3D) * box
				if s.how == "bin": break
				if b.position.y < -0.06 or b.end.y > 0.42 or absf(b.get_center().x) > s.size.x * 0.5 + 0.06 or absf(b.get_center().z) > s.size.y * 0.5 + 0.10: T.ok(false, "%s in %s: %s of %s" % [s.id, s.dept, b, box]); break
	T.ok(true, "looked at everything"); G.season.set_(0); await end()

func t_sp_keys() -> void: # with nothing but the keyboard: in, take two, put one back, pay, out
	await start(); var p := G.player; var g := G.grocery; p.mode = "free"; p.position = Grocery.porch(); await T.sim(0.3); await tap(KEY_E); await T.sim(1.3); T.ok(Grocery.here(p), "E at the door"); stand(p, g.carry.spot_of("apple")); await T.sim(0.3); await tap(KEY_E); await T.sim(0.5); await tap(KEY_E); await T.sim(0.5); T.ok(g.carry.cart(p).items.size() == 2, "E takes one, and another"); await tap(KEY_F); await T.sim(0.5); T.ok(g.carry.cart(p).items.size() == 1 and p.mode == "free", "F puts one back")
	till(p); await T.sim(0.3); await tap(KEY_E); await T.sim(6.0); T.ok(G.larder.have("apple") == 2 and g.carry.cart(p).bag != null, "E pays"); at(p, GroceryBuild.DOOR, 3.9); await T.sim(0.3); await tap(KEY_E); await T.sim(1.3); T.ok(House.room(p) == 0, "and E goes out"); await T.sim(0.3); await tap(KEY_F); await T.sim(0.5); T.ok(T.page(p) == "grocer", "F is the old counter: %s" % T.page(p)); G.main.resume(); await end()
func tap(k: int) -> void: T.key(k, true); await T.sim(0.06); T.key(k, false); await T.sim(0.1)

# ---------------------------------------------------------------- pictures
func eye(from: Vector3, to: Vector3, fov := 60.0) -> void: G.main.state = "x"; G.cam.global_transform = Transform3D(Basis(), S + from).looking_at(S + to); G.cam.fov = fov; G.cam.far = 34.0
func look(from: Vector3, to: Vector3, fov := 60.0, tod := 0.19, season := 0) -> void: await start(); G.season.set_(season); await T.sim(0.1); await T.wait(1.5); G.main.photo = true; G.world.set_time(tod); at(G.player, 0.2, 2.6); G.grocery._process(0.016); await T.sim(0.6); G.player.visible = false; G.ui.hud.visible = false; eye(from, to, fov); await T.frames(3)
func s_sp_all() -> void: await look(Vector3(-1.3, 2.35, 4.1), Vector3(0.8, 0.5, -2.0), 78.0)
func s_sp_back() -> void: await look(Vector3(0.9, 2.2, -2.6), Vector3(0.6, 0.6, 4.5), 80.0)
func s_sp_crates() -> void: await look(Vector3(2.3, 1.45, 2.1), Vector3(2.9, 0.75, 4.2), 60.0)
func s_sp_jars() -> void: await look(Vector3(1.9, 1.5, -2.5), Vector3(1.3, 1.05, -4.5), 62.0)
func s_sp_cold() -> void: await look(Vector3(3.9, 1.65, -1.9), Vector3(5.2, 0.85, -4.0), 62.0)
func s_sp_summer() -> void: await look(Vector3(2.4, 1.6, -0.1), Vector3(2.6, 0.6, 1.9), 60.0, 0.19, Season.SUMMER)
func s_sp_autumn() -> void: await look(Vector3(-0.9, 1.9, 0.6), Vector3(3.4, 0.5, 3.3), 62.0, 0.33, Season.AUTUMN)
func s_sp_night() -> void:
	await start(1, false); G.world.set_time(0.64); G.cfg.time = 3; var p := G.player; G.grocery._through(p, true); at(p, -0.4, 0.6, 0.5); p.cam_pitch = -0.2; await T.sim(9.0); at(p, -0.4, 0.6, 0.5); await T.sim(0.5)
func s_sp_split() -> void:
	await start(4, false); G.world.set_time(0.19); var P := G.players; for p in P: G.grocery._through(p, true)
	await T.sim(8.0); at(P[0], 2.9, 2.75, PI + 0.2); at(P[1], HotCorner.FRONT, 0.1, PI / 2); at(P[2], Basket.DESK.x, Basket.DESK.z, 0.0); G.grocery.carry.basket(P[2], "basket"); G.grocery.use(P[3], 1); await T.sim(1.0)
func s_sp_rack() -> void: await look(Vector3(3.9, 1.5, 1.2), Vector3(5.6, 0.85, 1.9), 62.0)
func s_sp_play() -> void: await start(); G.world.set_time(0.19); at(G.player, 2.9, 2.75, PI + 0.25); await T.sim(0.8)
func filled(ids: Array) -> Player:
	await start(); G.world.set_time(0.19); var p := G.player; G.grocery.carry.basket(p, "basket")
	for k: String in ids: await fetch(p, k)
	return p
func s_sp_shop() -> void:
	G.cook.plan = "soup"; var p := await filled(["onion", "potato", "lemon"]); stand(p, G.grocery.carry.spot_of("apple")); await T.sim(1.6)
func s_sp_pay() -> void:
	var p := await filled(["onion", "potato", "lemon", "carrot", "honey", "bread"]); till(p); await T.sim(0.6); G.grocery.carry.pay(p); await T.sim(1.9)
func s_sp_order() -> void:
	await start(); G.world.set_time(0.19); var p := G.player; at(p, HotCorner.FRONT, 0.1, PI / 2); await T.sim(0.3); G.grocery.warm.order(p, G.grocery.warm.today[4]); await T.sim(2.5)
func s_sp_folk() -> void:
	await start(1, false); G.world.set_time(0.19); var p := G.player; G.grocery._through(p, true); at(p, -1.1, 3.1, -0.35); await T.sim(14.0); at(p, -1.1, 3.1, -0.35); p.cam_pitch = -0.28; await T.sim(0.4)
func s_sp_eat() -> void:
	await start(1, false); G.world.set_time(0.37); G.cfg.time = 2; var p := G.player; var g := G.grocery; g._through(p, true); g.warm.pocket(p, g.warm.today[4]); await T.sim(6.0); p.mode = "free"; g.use(p, 1); p.cozy = 1.0; g.warm.eat(p); p.cam_yaw = p.yaw + 2.5; p.cam_pitch = -0.22; p._swing = 0.0; await T.sim(3.2)
func s_sp_lane() -> void:
	await start(1, false); G.world.set_time(0.33); G.cfg.time = 2; var q := Grocery.porch(); var p := G.player; p.mode = "free"; p.position = q + Vector3(-0.6, 0, -1.2); p.yaw = PI; p.cam_yaw = PI - 0.25; p.cam_pitch = -0.05; await T.sim(0.5); var s := G.grocery.folk.invite("Linnea"); G.grocery.folk._take_basket(s, "basket"); s.bag = G.grocery.thing("w_bag"); G.grocery.folk.add_child(s.bag); G.grocery.folk._put_basket(s); G.grocery.folk._leave(s); await T.sim(1.0)
func s_sp_hot() -> void: await look(Vector3(-1.2, 1.75, 1.6), Vector3(-5.2, 0.9, -0.5), 62.0)
func s_sp_till() -> void: await look(Vector3(-1.2, 1.6, 0.6), Vector3(-1.6, 0.9, -4.0), 62.0)
