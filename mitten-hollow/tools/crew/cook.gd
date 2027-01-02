extends RefCounted
## Cooking: heat.gd, foods.gd, recipes.gd, craft.gd, cook.gd, grocer.gd, feast.gd
## groups: ck_pan,ck_supper ck_shop,ck_stop ck_four ck_a ck_b ck_c ck_d ck_e ck_f ck_g ck_h
var T: Node

func stock() -> void:
	for k: String in Foods.LIST: G.larder.put(k, 6)
	G.larder.fish.clear(); for k: String in ["perch", "trout", "white", "char", "herring", "pike"]: G.larder.pack(k, 420.0, 34.0, "You", "the pond")
func start(n := 1) -> void:
	T.fresh(); T._hands(); G.cook.restore({}); stock(); await T.crew(n); T.play(); G.main.using_pad = false; await T.sim(0.2)
func end() -> void: G.cook.restore({}); G.larder.restore({}); T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
## To the stove or the fire, all of you.
func to(at: String, id: String) -> void:
	for p in G.players:
		p.mode = "free"; p.position = G.world.at(1.8 + p.seat * 0.6, 2.6); if at == "home": G.house._through(p, true)
	G.cook.begin(G.players[0], at, id); for p in G.players.slice(1): G.cook.join(p, at)
## Somebody who reads the prompts and presses the button, and nothing else. `until`: stop at this step.
func robot(secs: float, until := -1, slow := 1) -> int:
	var j: Cook.Job = G.cook.jobs.values()[0]; var n := int(secs * 60.0)
	for i in n:
		for h: Cook.Hand in G.cook.of.values():
			if h.act == null: continue
			var a := h.act; var wait: bool = a.verb in ["fry", "grill"] and a.st.has("in") and a.st.get("off", -1.0) < 0.0 and not G.cook._done(j.items[a.what], a) and ((j.items[a.what] as Craft.Item).bit.brown[0] < 0.42 or int(a.st.flips) > 0)
			var down: bool = i % 40 < 34 and not wait if slow < 9 else false; var was: bool = Input.is_action_pressed(h.p.act("interact")); if down and not was: Input.action_press(h.p.act("interact"))
			if was and not down: Input.action_release(h.p.act("interact"))
		await T.get_tree().physics_frame
		if not j.open() or G.cook.jobs.is_empty(): return i
		if until >= 0 and range(until).all(func(k: int) -> bool: return j.ok[k]): return i
	for h: Cook.Hand in G.cook.of.values(): if h.act: print("    stuck at ", h.act.verb, " ", h.act.what, " hit ", h.act.hit, "/", h.act.want, " units ", h.act.units, " s ", h.s, " there ", h.there, " unit ", h.unit, " st ", h.act.st.keys(), " pos ", h.p.position, " to ", h.to.origin)
	return -1
func t_ck_pan() -> void:
	await start(); G.main.drive = false; to("home", "perch"); var j: Cook.Job = G.cook.jobs.home; T.ok(G.cook.up(G.player) and G.player.mode == "cook", "at the stove"); var i := await robot(120.0); T.ok(i > 0, "done in %.0f seconds: %s" % [i / 60.0, j.ok]); T.ok(G.cook.dishes.size() == 1 and G.cook.jobs.is_empty(), "one dish"); await end()

## Every recipe, alone, with one button.
func all(ids: Array, n := 1) -> void:
	await start(n); G.main.drive = false; var slow := []; G.days.today = ["cook"]; G.days.got = {}
	for id: String in ids:
		for at: String in Recipes.of(id)["at"]:
			stock(); var had := G.cook.dishes.size(); to(at, id); var i := await robot(260.0); slow.append("%s %s %d s" % [id, at, i / 60]); var good: bool = i > 0 and G.cook.jobs.is_empty() and (G.cook.dishes.size() == had + 1 or had == 9); T.ok(good, "%s at the %s: %d seconds, %s" % [Recipes.named(id), at, i / 60, G.cook.dishes.back().how if good else "no"]); if not good: for p in G.players: G.cook.lose(p)
			if not good: for j: Cook.Job in G.cook.jobs.values(): G.cook._put_away(j)
			G.cook.jobs.clear(); await T.sim(0.2)
	T.ok(G.days.done("cook"), "and the daily list has noticed"); await end()
func t_ck_a() -> void: await all(Recipes.BOOK.keys().slice(0, 3))
func t_ck_b() -> void: await all(Recipes.BOOK.keys().slice(3, 6))
func t_ck_c() -> void: await all(Recipes.BOOK.keys().slice(6, 9))
func t_ck_d() -> void: await all(Recipes.BOOK.keys().slice(9, 12))
func t_ck_e() -> void: await all(Recipes.BOOK.keys().slice(12, 15))
func t_ck_f() -> void: await all(Recipes.BOOK.keys().slice(15, 18))
func t_ck_g() -> void: await all(Recipes.BOOK.keys().slice(18, 21))
func t_ck_h() -> void: await all(Recipes.BOOK.keys().slice(21, 99))

func _cam(eye: Vector3, mid: Vector3) -> void: G.main.state = "x"; G.cam.fov = 45.0; G.cam.global_transform = Transform3D(Basis(), eye).looking_at(mid)
func s_ck_foods() -> void: # everything from the shop, in rows
	T.fresh(); G.main.photo = true; G.world.set_time(0.19); var i := 0; var o := G.world.at(0.0, 30.0, 0.0)
	for id: String in Foods.LIST.keys(): var n := Foods.put("g_" + id, Foods.whole.bind(id)); G.cook.add_child(n); n.position = o + Vector3((i % 10 - 4.5) * 0.26, 0.9 - 0.0 * (i / 10), (i / 10) * 0.30 - 0.5); i += 1
	for k: String in ["perch", "trout", "char", "mackerel", "flounder", "pike"]: var n := Foods.put("fish_" + k, Foods.fish.bind(k)); G.cook.add_child(n); n.position = o + Vector3((i % 10 - 4.5) * 0.40 - 0.3, 0.9, 0.85); i += 1
	await T.wait(3.0); _cam(o + Vector3(0, 2.35, 2.1), o + Vector3(0, 0.9, 0.12)); await T.frames(3)
func _shot_at(at: String, id: String, step: int, secs: float, n := 1) -> void:
	await start(n); G.main.drive = false; G.main.photo = false; G.world.set_time(0.19 if at == "home" else 0.64); G.cfg.time = 0 if at == "home" else 3; to(at, id); if step > 0: await robot(200.0, step)
	await robot(secs); print("    night ", G.world.night, " tod ", G.world.tod)
func s_ck_grill() -> void: await _shot_at("fire", "grate", 4, 8.0)
func s_ck_fillet() -> void: await _shot_at("home", "perch", 0, 1.9)
func s_ck_pan() -> void: await _shot_at("home", "perch", 4, 9.0)
func t_ck_supper() -> void: # everybody comes, is served, eats, and remembers
	await start(); G.main.drive = false; G.cook.known = {}; var p := G.player
	for id: String in ["mushroom", "perch"]: G.cook.dishes.append({"id": id, "by": ["You"], "day": 1, "at": "fire", "how": {"brown": 0.5}, "fish": {"kind": "perch", "by": "You", "where": "the pond"}}); G.cook.book[id] = {"n": 1, "day": 1, "by": ["You"], "for": []}
	p.mode = "free"; p.position = G.world.at(-3.0, -2.6); await T.sim(0.2); T.ok(G.feast.offer(p)[1] == "Ring for supper", "the triangle by the fire"); G.feast.ring(p, true); T.ok(G.feast.guests.size() == 11 and G.feast.menu.size() == 4, "eleven are on their way, and two of them bring something (%d, %s)" % [G.feast.guests.size(), G.feast.menu.map(func(d: Dictionary) -> String: return d.id)])
	var given := 0; var t := 0.0; while G.feast.act in ["come", "serve"] and t < 90.0: # a player who carries plates
		t += 0.5; await T.sim(0.5); if given >= 4: continue
		var o: Array = []
		if not G.feast.hold.has(p):
			p.position = G.world.at(Feast.WEST.x + Feast.LONG + 1.7, Feast.WEST.z); o = G.feast.offer(p); if o.size() > 2 and o[1].begins_with("Take a plate"): o[2].call()
		else:
			var l: Array = G.feast._hungry(); if l.is_empty(): continue
			l = [l[int(t * 2.0) % l.size()]]
			p.position = G.world.at(l[0].k.global_position.x, l[0].k.global_position.z + 0.6 * signf(l[0].k.global_position.z - Feast.WEST.z)); o = G.feast.offer(p); if o.size() > 2 and o[1].begins_with("For "): o[2].call(); given += int(not G.feast.hold.has(p))
	T.ok(given >= 3 and G.feast.act == "eat", "%d plates carried, everybody has one after %.0f seconds (%s)" % [given, t, G.feast.guests.filter(func(g: Feast.Guest) -> bool: return not g.here or g.plate == null).map(func(g: Feast.Guest) -> String: return "%s %s %s" % [g.n, g.here, g.k.position])]); T.ok(G.feast.guests.all(func(g: Feast.Guest) -> bool: return g.here and g.plate != null and Feast.likes(g.n, g.dish) >= 0), "and nobody got what they don't eat")
	t = 0.0; while G.feast.act == "eat" and t < 120.0: t += 0.5; await T.sim(0.5)
	T.ok(G.feast.act == "glow" and G.feast.guests.all(func(g: Feast.Guest) -> bool: return g.u >= 1.0 and g.said), "they ate it all up in %.0f seconds, and each of them said something" % t); T.ok(G.cook.dishes.is_empty() and G.cook.known.size() == 2, "two new recipes in the book: %s" % [G.cook.known.keys()]); T.ok((G.cook.book.mushroom["for"] as Array).size() > 1, "the book knows who had the mushrooms: %s" % [G.cook.book.mushroom["for"]])
	var log: Dictionary = G.days.mine(p); T.ok(Friends.facts(log, "Pip").get("supper", "") != "" and Friends.facts({"supper": {}}, "Pip").get("supper", "") == "", "Pip will speak of the %s" % Friends.facts(log, "Pip").get("supper", "")); G.feast.over(); await T.sim(0.5); T.ok(not G.feast.busy() and G.main.npcs.all(func(n: Npc) -> bool: return n.grips.is_empty() and n.mode == "free") and G.main.keepers.grocer.position.distance_to(Lane.behind(Lane.shop("grocer"))) < 0.1, "and everybody is where they were"); await end()
func _shop(k: String) -> void: await start(); G.larder.restore({}); G.goods.cones = 24; G.cook.plan = "soup"; G.main.using_pad = false; G.main._shop("grocer"); await T.wait(2.0)
func s_ck_shop() -> void: await _shop("")
func s_ck_book() -> void: await start(); G.main.hold(G.player, CookPage.open.bind("home")); await T.wait(2.5)
func s_ck_recipe() -> void: await start(); G.larder.food.erase("leek"); G.cook.book.soup = {"n": 2, "day": 3, "by": ["You", "Honey"], "for": ["Pip", "Bram", "Otis"]}; G.main.hold(G.player, CookPage.recipe.bind("soup", "home", G.main.resume)); await T.wait(2.5)
func s_ck_lane() -> void: await start(); G.world.set_time(0.33); G.cfg.time = 2; G.main.photo = true; var s := Lane.shop("grocer"); var f := Lane.front(s); T.at(f.x - 2.2, f.z - 2.6, PI - 0.55, -0.06); await T.wait(1.5)
func s_ck_table() -> void: # the long table, when everybody has a plate
	await start(); G.main.photo = true; G.world.set_time(0.64); G.cfg.time = 3; for id: String in ["soup", "grate", "ashes", "crumble"]: G.cook.dishes.append({"id": id, "by": ["You"], "day": 1, "at": "fire", "how": {"brown": 0.5}, "fish": {"kind": "trout"}})
	G.player.mode = "free"; G.player.position = G.world.at(1.0, -2.5); G.feast.ring(G.player, true); await T.sim(1.0); for g: Feast.Guest in G.feast.guests: G.feast._sit(g); G.feast._pass_on()
	G.feast._join(G.player, 15); await T.sim(7.5); var w := Feast.WEST; _cam(Vector3(w.x - 3.3, 2.35, w.z + 3.3), Vector3(w.x + 0.15, 0.85, w.z - 0.1)); await T.frames(3)
## A strip of pictures, one for each step. CK=soup:home:1 (which, where, how many of you, and if you like: only this kind of step)
func s_ck_steps() -> void:
	var q := OS.get_environment("CK").split(":"); var id := q[0]; var at := q[1]; var n := int(q[2]) if q.size() > 2 else 1; await start(n); G.main.drive = false; G.world.set_time(0.19 if at == "home" else 0.64); G.cfg.time = 0 if at == "home" else 3; to(at, id); var j: Cook.Job = G.cook.jobs[at]; var shot := {}; var t := 0.0
	while G.cook.jobs.has(at) and t < 260.0:
		await robot(0.25); t += 0.25; var h: Cook.Hand = G.cook.of.get(G.players[0]); if h == null or h.act == null or not h.there or h.eye.distance_to(G.players[0].cam.global_position) > 0.25: continue
		var a := h.act; var late: bool = a.verb in ["fry", "grill", "roast", "bake", "plank", "smoke", "toast", "simmer"]; var key := "%02d_%s_%s" % [a.i, a.verb, a.what if a.what is String else a.names[mini(int(a.hit) / (3 if a.verb == "rub" else 1), a.names.size() - 1)]]
		if q.size() > 3 and a.verb != q[3]: continue
		if shot.has(a.i) or (a.t < 9.0 and not a.st.get("soft", false) and not a.st.has("said") if late else a.hit < a.want * 0.45): continue
		shot[a.i] = true; T._cap(false); await T.frames(2 + int(n > 1)); await T.snap("st_%s_%s" % [id, key]); T._cap(true)

# ---------------------------------------------------------------- the shop, the book
func t_ck_shop() -> void:
	await start(); var g := G.goods; G.larder.restore({}); g.cones = 30; G.cook.plan = "soup"; var k: Keeper = G.main.keepers.grocer; T.ok(k.kname == "Barley" and G.flat(Lane.front(Lane.shop("grocer")) - k.position).length() < 2.5, "Barley stands behind the counter"); var l := Grocer.list(); T.ok(l.size() == 8 and "fish" in l and Grocer.cost(l) == 10, "the list for the soup wrote itself: %s, %d cones" % [l, Grocer.cost(l)])
	var said := Grocer.buy_all("grocer"); T.ok(Grocer.list().is_empty() and g.cones == 20 and G.larder.fish.size() == 1, "all of it for ten (\"%s\")" % said); g.cones = 0; said = Grocer.buy("grocer", "honey"); T.ok(G.larder.have("honey") == 4 and g.cones == 0 and "plate" in said, "and nobody is sent away with an empty purse: \"%s\"" % said)
	var lost: Array = []; for id: String in Recipes.BOOK: for q: String in Recipes.of(id).need: if not Foods.LIST.has(q): lost.append([id, q])
	T.ok(lost.is_empty(), "everything in the book is in the shop %s" % [lost]); var dear := 0; for id: String in Recipes.BOOK: dear = maxi(dear, Recipes.of(id).need.reduce(func(a: int, q: String) -> int: return a + Foods.cost(q), 0) + (Grocer.ICE if Recipes.fishy(id) else 0))
	T.ok(dear <= 13, "the dearest dish costs %d cones, and a pack lasts for more than one" % dear); for q: Callable in [Grocer.open.bind("grocer"), CookPage.open.bind("home"), CookPage.open.bind("fire"), CookPage.recipe.bind("perch", "home", G.main.resume), CookPage.people.bind(G.main.resume), CookPage.supper]: G.main.hold(G.player, q); await T.frames(3); T.ok(G.ui._menu_name != "", "a page opens: %s" % G.ui._menu_name); G.main.resume()
	G.cook.known = {}; var o: Array = G.cook.drawer(G.player); o[2].call(); T.ok(G.cook.knows("shepherd") or not Recipes.BOOK.has("shepherd"), "a card in the drawer"); await end()
# ---------------------------------------------------------------- nothing is lost
func t_ck_stop() -> void:
	await start(); G.main.drive = false; var p := G.player; var f0 := G.larder.fish.size(); var had := G.larder.have("potato"); to("home", "soup"); T.ok(G.larder.fish.size() == f0 - 1 and G.larder.have("potato") == had - 1, "the fish and the potatoes are on the counter"); G.cook.lose(p); T.ok(p.mode == "free" and G.cook.put_back("home") and G.larder.fish.size() == f0 and G.larder.have("potato") == had and G.cook.jobs.is_empty(), "and back on the shelf, if nobody has cut into anything")
	to("home", "soup"); await robot(60.0, 3); var j: Cook.Job = G.cook.jobs.home; var n := j.ok.count(true); T.ok(n >= 3 and not G.cook.put_back("home"), "%d steps done" % n); G.cook.lose(p); await T.sim(0.5); T.ok(p.mode == "free" and p.grips.is_empty() and not G.cook.up(p) and j.open(), "step back: it stands there")
	G.cook.join(p, "home"); await T.sim(0.5); G.fight.begin(); await T.sim(0.3); T.ok(p.in_fight and p.mode != "cook" and not G.cook.up(p), "the bell rings for a fight, and nobody is stuck at the stove (%s)" % p.mode); G.fight.leave(); await T.sim(0.3)
	p.mode = "free"; G.house._through(p, true); G.cook.join(p, "home"); await T.sim(0.5); G.main._morning(); await T.sim(0.3); T.ok(not G.cook.up(p) and G.cook.jobs.has("home") and j.ok.count(true) >= n, "a night, and the soup is still there"); G.cook.join(p, "home"); G.main.to_title(); await T.sim(0.2); T.ok(not G.cook.up(p) and p.mode == "free", "the title page"); T.play()
	var d: Dictionary = G.cook.dump(); var path := "user://cook_test.cfg"; var st := Store.new(); st.save(path, {"settings": G.cfg.duplicate(true), "day": {"days": G.days.dump(), "cook": d, "feast": {"heard": {"Pip": {"yes": ["pancakes"], "no": true}}, "suppers": 2}}}); var b: Dictionary = st.open(path).day; T.ok(st.odd == 0, "the save is well formed"); G.cook.restore({}); G.feast.restore({}); T.ok(G.cook.jobs.is_empty() and G.cook.book.is_empty() and G.feast.heard.is_empty(), "an older save has an empty kitchen")
	G.cook.restore(b.cook); G.feast.restore(b.feast); j = G.cook.jobs.home; T.ok(j.ok.count(true) >= n and j.fish.size() == 1 and j.food.size() == 7 and G.feast.heard.Pip.no, "and in the evening everything is where it was"); G.house._through(p, true); G.cook.join(p, "home"); var i := await robot(200.0); T.ok(i > 0 and G.cook.dishes.size() == 1, "and the soup gets done (%d seconds)" % (i / 60))
	G.cook.restore({"jobs": {"home": {"id": "nonsense"}, "moon": {"id": "soup"}, "fire": {"id": "soup", "ok": [true, 3]}}, "dishes": [{"id": "x"}], "book": {"y": {}}}); T.ok(G.cook.jobs.size() == 1 and G.cook.dishes.is_empty() and (G.cook.jobs.fire as Cook.Job).fish.size() == 1, "nonsense in a save does no harm"); DirAccess.remove_absolute(ProjectSettings.globalize_path(path)); st.free(); await end()
func t_ck_four() -> void: # four at one pot
	await start(4); G.main.drive = false; to("fire", "mushroom"); T.ok(G.cook.of.size() == 4, "four of you"); await robot(3.0); var at: Array = G.players.map(func(p: Player) -> Vector3: return p.position); var near := INF; for a in 4: for b in a: near = minf(near, (at[a] as Vector3).distance_to(at[b]))
	T.ok(near > 0.3, "nobody stands in anybody (%.2f m)" % near)
	var j: Cook.Job = G.cook.jobs.fire; await robot(150.0, 5); G.party.leave(G.players[3]); await T.sim(0.3); T.ok(G.cook.of.size() == 3, "one goes in, three go on"); var i := await robot(200.0); T.ok(i > 0 and G.cook.dishes.size() == 1 and G.cook.dishes[0].by.size() >= 4, "done, by %s" % [G.cook.dishes[0].by if not G.cook.dishes.is_empty() else []])
	for p in G.players: p.position = (G.feast.tables.fire.plates[p.seat] as Node3D).global_position + Vector3(0, 0, 0.5); G.feast.sit_to(p, G.feast._free_plate(p))
	T.ok(G.feast.eaters.size() == 3, "three plates on three knees"); await T.sim(26.0); T.ok(G.cook.book.mushroom["for"].size() == 3, "eaten: %s" % [G.cook.book.mushroom["for"]]); for p in G.players: p.stand_up()
	G.feast.tables.fire.t = 80.0; await T.sim(12.0); T.ok(not G.feast.tables.has("fire") and G.players.all(func(p: Player) -> bool: return p.grips.is_empty()), "the plates are washed up"); j = null; await end()
## Not a check: which models are not in baked/hollow.dat yet (they are made when the game starts), and which of those belong into the light grid.
func t_ck_unbaked() -> void:
	var f := FileAccess.open_compressed("res://baked/hollow.dat", FileAccess.READ, FileAccess.COMPRESSION_ZSTD); var b: Dictionary = f.get_var(); var new := []; var all := {}; for p: Dictionary in G.world.parts: all[p.key] = true; if not b.has(p.key): new.append("%s%s" % [p.key, " (and in the light grid)" if p.rt else ""])
	T.ok(true, "not baked: %s" % [new]); T.ok(true, "baked, and not used any more: %s" % [b.keys().filter(func(k: Variant) -> bool: return not all.has(k) and not str(k).begins_with("ground") and not str(k).begins_with("_"))])
