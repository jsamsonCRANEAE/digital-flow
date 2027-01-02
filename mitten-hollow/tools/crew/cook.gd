extends RefCounted
## Cooking: heat.gd, foods.gd, recipes.gd, craft.gd, cook.gd, grocer.gd, feast.gd
## groups: ck_heat ck_pan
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
	await start(n); G.main.drive = false; var slow := []
	for id: String in ids:
		for at: String in Recipes.of(id)["at"]:
			stock(); var had := G.cook.dishes.size(); to(at, id); var i := await robot(260.0); slow.append("%s %s %d s" % [id, at, i / 60]); var good: bool = i > 0 and G.cook.jobs.is_empty() and (G.cook.dishes.size() == had + 1 or had == 9); T.ok(good, "%s at the %s: %d seconds, %s" % [Recipes.named(id), at, i / 60, G.cook.dishes.back().how if good else "no"]); if not good: for p in G.players: G.cook.lose(p)
			if not good: for j: Cook.Job in G.cook.jobs.values(): G.cook._put_away(j)
			G.cook.jobs.clear(); await T.sim(0.2)
	await end()
func t_ck_a() -> void: await all(Recipes.BOOK.keys().slice(0, 6))
func t_ck_b() -> void: await all(Recipes.BOOK.keys().slice(6, 12))
func t_ck_c() -> void: await all(Recipes.BOOK.keys().slice(12, 18))
func t_ck_d() -> void: await all(Recipes.BOOK.keys().slice(18))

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
