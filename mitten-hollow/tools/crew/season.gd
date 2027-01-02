extends RefCounted
## The seasons: season.gd, and the shaders that ask it.
## groups: season_year season_warm season_stuff season_same,season_cover season_save season_turn,season_four,season_desk season_says season_games,season_flowers season_ideas
## not on windows: season_same
var T: Node

func _in(n: String) -> void: T.fresh(); G.season.restore(n)
func _out() -> void: G.season.restore("winter"); T.fresh(); T.tidy(); T.play(); await T.sim(0.2)
# ---------------------------------------------------------------- where is what
## The shaders do the same sums. Read as text, because there is no graphics card here; `--shot=fseasonsame` asks the real thing.
func t_season_same() -> void:
	var t := FileAccess.get_file_as_string("res://shaders/season.gdshaderinc"); var bad := []
	for q: Array in [["const float FRONT = %.1f;" % Season.FRONT, 1], ["const float PATCH = %.4f;" % Season.PATCH, 1], ["smoothstep(8.0, 20.0, -50.0 - p.y - 24.0 * smoothstep(21.0, 14.0, p.x))", 1], ["(p + 88.0) / %.1f" % Season.WIDE, 1], ["p * 0.021", 1], ["- 0.5) * 9.0) / FRONT, 0.0, 1.0)", 1], ["smoothstep(0.2, 0.8, textureLod(g_noise, p * PATCH, 0.0).r)", 1], ["g_season.z > 9000.0", 1]]:
		if t.count(q[0]) != q[1]: bad.append(q[0])
	T.ok(bad.is_empty(), "the shaders count with the same numbers %s" % [bad]); var src := FileAccess.get_file_as_string("res://scripts/season.gd")
	for q: String in ["smoothstep(8.0, 20.0, -50.0 - z - 24.0 * (1.0 - smoothstep(14.0, 21.0, x)))", "_grain(x, z, 0.021, 1) - 0.5) * 9.0) / FRONT, 0.0, 1.0)", "smoothstep(0.2, 0.8, _grain(x, z, PATCH, 0))", "reach > 9000.0"]: if not q in src: T.ok(false, "the script counts differently: %s" % q)
	T.ok(Season.NAMES.size() == 4 and Season.NAMES[G.season.now] == "winter" and G.season.idle(), "it is winter until somebody asks for something else")
func t_season_cover() -> void:
	var z := G.season; T.fresh(); T.ok(z.cover(3, 20) == 1.0 and z.snow(3, 20) and z.matter(3, 20) == "snow" and z.matter(-36, 2) == "ice", "winter: snow everywhere, ice on the pond")
	for n: String in Season.NAMES: # the run on the mountain
		z.restore(n); var least := 1.0; for i in 200: var q := 20.0 + i * 2.1; var c := Peak.mid(q); for e: float in [-1.0, -0.5, 0.0, 0.5, 1.0]: least = minf(least, z.cover(c + Peak.half(q) * e, -50.0 - q))
		T.ok(least >= 1.0, "%s: the whole run on Grandfather Hill is white (%.2f)" % [n, least])
	z.restore("spring"); var white := 0; var all := 0; var bare := 0
	for i in 110: for j in 110: var x := -55.0 + i; var y := -61.0 + j; if Vector2(x, y + 6.0).length() < 50.0 and not G.world.on_pond(x, y) and y > -14.0: all += 1; white += int(z.snow(x, y)); bare += int(z.matter(x, y) == "earth")
	T.ok(white > all * 0.2 and white < all * 0.5, "first thaw: %d %% of the hollow is still white, %d %% is bare earth" % [white * 100 / all, bare * 100 / all])
	var run := 0; for i in 38: if z.snow(4.0, -52.0 + i) and z.snow(2.6, -52.0 + i) and z.snow(5.4, -52.0 + i): run += 1
	T.ok(run == 38, "but the sled run on Big Hill is white from top to bottom (%d of 38)" % run); T.ok(z.cover(Friends.SKY_SPOT.x, Friends.SKY_SPOT.y) >= 1.0, "there is snow where Otis lies down in it"); T.ok(z.matter(0, 3) != "snow" and z.cover(0.0, 0.0) <= 0.0, "and none round the fire"); var d := G.days.door(); T.ok(not z.snow(d.x, d.z), "or on your doorstep")
	T.ok(z.matter(-36, 2) == "ice" and G.world.on_ice(-36, 2) and G.world.on_pond(-36, 2), "the ice stays for now")
	z.restore("summer"); var left := 0; for i in 40: for j in 40: if absf(-40.0 + i * 2 - 4.0) > 13.0: left += int(z.snow(-40.0 + i * 2, -30.0 + j * 2))
	T.ok(left == 0 and z.snow(4.0, -30.0) and z.cover(4.0, 2048.0) == 0.0, "summer: none at all in the hollow, but for the run on Big Hill; and none by the sea"); await _out()

# ---------------------------------------------------------------- kept with the days
func z_(s: int) -> void: G.season.set_(s)
func t_season_save() -> void:
	T.fresh(); var d := G.days; var p := "user://season_check.cfg"; var s := Store.new()
	var old := d.dump(); old.erase("season"); G.season.restore("spring"); d.restore(old); T.ok(G.season.now == Season.WINTER and G.season.idle(), "a save from before there were seasons opens in winter")
	G.season.restore("spring"); var tree := {"settings": {}, "day": {"days": d.dump()}}; T.ok(s.save(p, tree), "saved"); var back := s.open(p); T.ok(back.day.days.season == "spring" and s.odd == 0, "spring is in the file and comes out of it"); G.season.restore(""); d.restore(back.day.days); T.ok(G.season.now == Season.SPRING and not G.season.turning(), "and it is spring when the game opens, all over the place")
	z_(Season.WINTER); G.season.next = Season.SPRING; d.turn(); tree = {"settings": {}, "day": {"days": d.dump()}}; s.save(p, tree); G.season.restore(""); back = s.open(p); d.restore(back.day.days); T.ok(G.season.now == Season.SPRING and G.season.was == Season.WINTER and G.season.turning() and G.season.reach < 0.0, "asked for it and stopped for the day: it waits at the door tomorrow")
	z_(Season.SPRING); tree.day.days.season_was = ""; tree.day.days.season = "monsoon"; s.save(p, tree); back = s.open(p); d.restore(back.day.days); T.ok(G.season.now == Season.WINTER and d.n == int(tree.day.days.n), "a season nobody knows: winter, and not a day is lost")
	# every page of the diary keeps its own weather
	_in("spring"); d.n = 5; var k := d.sky_of(5); var name_ := Days.sky_name(k, "spring"); T.ok(d.sky().name == name_ and name_ != "" and (name_ != Days.sky_name(k) or k in ["wind", "first"]), "day 5 in spring: %s" % name_)
	d.turn(); G.season.restore("winter"); T.ok(d.book[-1].season == "spring" and Days.sky_name(d.book[-1].sky, d.book[-1].season) == name_, "its page says so in winter, too"); T.ok(Days.sky_name("soft", "") == "Soft snowfall", "old pages are as they were")
	s.free(); for f: String in DirAccess.get_files_at("user://"): if f.begins_with("season_check"): DirAccess.remove_absolute("user://" + f)
	await _out()

# ---------------------------------------------------------------- asking for one
func _push(n: String) -> bool:
	for b: Button in G.ui.menu.find_children("*", "Button", true, false): if b.text.begins_with(n) and not b.is_queued_for_deletion() and b.is_visible_in_tree(): b.pressed.emit(); return true
	return false
func t_season_turn() -> void:
	T.fresh(); var z := G.season; var d := G.days; var m := G.main; d.n = 3; m.pause(); G.ui.show_bed(m.resume); await T.frames(3)
	var said: String = T._texts(); var kind := d.sky_of(4); T.ok(Days.FORECAST[kind] in said, "at bedtime: tomorrow's weather, as it is in winter"); T.ok(_push("Spring"), "and a button for spring"); await T.frames(3); said = T._texts(); T.ok(SeasonSays.forecast(kind, Season.SPRING) in said and z.now == Season.WINTER and z.next < 0, "a look at it changes the forecast, and nothing else")
	T.ok(_push("Winter"), "you can change your mind"); await T.frames(3); _push("Spring"); await T.frames(3); T.ok(_push("Sleep until morning"), "good night"); await T.sim(1.5); T.ok(m.state == "sleep", "eyes close"); await T.sim(4.6)
	T.ok(m.state == "play" and d.n == 4 and z.now == Season.SPRING and z.was == Season.WINTER and z.turning(), "day 4 is a spring day, and it has only just set out (%.1f m)" % z.reach); T.ok(d.book[-1].season == "winter", "yesterday was winter"); var o := Vector2(d.door().x, d.door().z)
	T.ok(z.at(o.x, o.y) == Season.SPRING or z.reach < 8.0, "first the doorstep"); T.ok(z.at(-20, -25) == Season.WINTER and z.cover(-20, -25) >= 1.0, "across the hollow it is still winter"); T.ok(d.log.get("came", "") == "spring" and "Spring went out of our door" in " ".join(d.story()), "the diary has noticed")
	var was := z.reach; await T.sim(5.0); T.ok(z.reach > was + 10.0, "on it walks (%.0f m after five seconds)" % z.reach); var t := 5.0; while z.turning() and t < 90.0: await T.sim(1.0); t += 1.0
	T.ok(not z.turning() and z.was == Season.SPRING and t < 40.0, "all the way up the hill in %.0f seconds" % t); T.ok(m.npcs.all(func(x: Npc) -> bool: return SeasonSays.weather(x.kname, [], x.position) == [SeasonSays.CAME[Season.SPRING][x.kname]]), "everybody has seen it go by")
	# nobody outside: it waits at the door
	z.next = Season.WINTER; z.turn(); var p := G.player; p.position = House.O + Vector3(0, 0, 0); await T.sim(2.0); T.ok(House.here(p) and z.reach < 0.0 and z._t == 0.0, "while everybody is in, it waits at the door"); p.position = d.step_out(); await T.sim(3.0); T.ok(z.reach > 0.0, "and goes when somebody steps out")
	# a night in the middle of it, and then nothing but winter
	d.turn(); T.ok(not z.turning() and z.idle(), "a night later it has arrived: winter, and no shader asks any further"); z.next = Season.WINTER; z.turn(); T.ok(z.idle() and not z.turning(), "asking for what is there changes nothing")
	var start := Anew.new(); start = null; z.restore("spring"); Anew.wipe(); T.ok(z.idle(), "starting over starts in winter"); await _out()
func t_season_four() -> void: # everybody is asked
	T.fresh(); await T.crew(3); T.play(); var m := G.main; var z := G.season; G.ui.show_bed(m.resume); _push("Spring"); await T.frames(3); m.bot = false; m.state = "pause"; get_tree_().paused = true; _push("Sleep until morning"); await T.frames(3)
	T.ok(G.ui._menu_name == "ask" and "wake up in spring" in T._texts(), "the question names the season"); T.ok(z.now == Season.WINTER and z.next < 0, "nothing has happened yet"); G.party.pages._no(G.players[1]); m.bot = true; await T.frames(3); T.ok(z.next < 0 and z.now == Season.WINTER and m.state == "play", "one of them would rather not: it stays winter")
	get_tree_().paused = false; await _out()
func get_tree_() -> SceneTree: return T.get_tree()

func _btn(d: Desk, n: String) -> Button:
	for b: Button in d.menu.find_children("*", "Button", true, false): if b.text == n and not b.is_queued_for_deletion(): return b
	return null
func t_season_desk() -> void: # in your own part of the screen, with your own buttons
	T.fresh(); await T.crew(4); T.play(); var p := G.players[2]; G.main.hold(p, G.ui.show_bed.bind(G.main.resume)); await T.frames(4); var d := Desk.of(p); T.ok(d != null and d.page == "bed", "the page lies in their own view")
	d.run(func() -> void: _btn(d, "Spring").pressed.emit()); await T.frames(4); T.ok(d.held() and (d.mine as Button).text == "Spring" and G.main.state == "play", "they stay on the button they pressed, and the others play on")
	d.run(func() -> void: _btn(d, "Sleep until morning").pressed.emit()); await T.sim(6.0); T.ok(G.season.now == Season.SPRING and G.main.state == "play" and Desk.open_.is_empty(), "off to bed, and up in spring"); await _out()

# ---------------------------------------------------------------- what is said
func t_season_says() -> void:
	_in("spring"); var f := G.friends; var bad := []; var few := []; G.goods.been = true; G.uni.met = true; G.days.turned = 2; G.days.n = 9
	for s: String in Friends.STORY: f.st[s].s = "end"; f.st[s].i = Friends.STORY[s].size()
	for night: float in [0.0, 1.0]:
		G.world.night = night
		for x: Npc in G.main.npcs:
			x.position = G.world.at(3.0, 5.0); var l := f._chats(x); for q: String in l + f._weather(x.kname): if SeasonSays.cold(q) or SeasonSays.wintry(q): bad.append([x.kname, q])
			if l.size() < 14: few.append([x.kname, l.size()])
	T.ok(bad.is_empty(), "in spring nobody on the green talks about snow on the ground %s" % [bad.slice(0, 5)]); T.ok(few.is_empty(), "and everybody has enough to say %s" % [few])
	var pip := f.npc("Pip"); pip.position = G.world.at(4.0, -40.0); T.ok(f._chats(pip).any(SeasonSays.cold), "on Big Hill, where there is some, they do"); var kinds := Days.SKY.keys() + Days.LATER.keys(); var holes := []
	for k: String in kinds:
		var a: Dictionary = Days.SKY.get(k, Days.LATER.get(k)); var b: Dictionary = SeasonSays.SKY[Season.SPRING].get(k, {}); for q: String in a: if not b.has(q): holes.append([k, q])
		if SeasonSays.cold(b.name + SeasonSays.FORECAST[Season.SPRING].get(k, "snow")): holes.append(k)
		for x: Npc in G.main.npcs: if SeasonSays.cold(SeasonSays.WEATHER[Season.SPRING][k].get(x.kname, "snow")): holes.append([k, x.kname])
	T.ok(holes.is_empty(), "six kinds of weather, each with a name, a forecast and five opinions %s" % [holes.slice(0, 4)])
	var ideas := Days.POOL.map(func(q: Array) -> Array: return Days.item(q[0])); T.ok(ideas.size() == Days.POOL.size() and ideas.all(func(q: Array) -> bool: return q.size() == 5 and not "snow angel" in q[2]), "ideas are called what they are"); var same := true; for i in ideas.size(): same = same and ideas[i][0] == Days.POOL[i][0] and ideas[i][1] == Days.POOL[i][1] and ideas[i][3] == Days.POOL[i][3]
	T.ok(same, "and are done the same way"); G.days.log = {"walked": 900.0, "indoors": 90.0, "rode": 90.0}; T.ok(not G.days.story().any(SeasonSays.cold), "the diary: %s" % [G.days.story()]); T.ok(SeasonSays.gift(["angels", "heap"]) == "heap" and SeasonSays.gift(["angels"]) == "angels", "a ring of snow angels waits for more snow")
	var ev := Lines.EVENING.filter(func(q: Array) -> bool: return f._so(q[0])); T.ok(not ev.any(func(q: Array) -> bool: return "winter OVER" in q[1]) and ev.any(func(q: Array) -> bool: return "at bedtime" in q[1]), "the evening by the fire knows, too")
	G.season.restore("winter"); T.ok(f._chats(pip).any(SeasonSays.cold) and Days.item("angel")[2] == "Make a snow angel" and SeasonSays.sift(["Listen... you can hear the snow land."], Vector3.ZERO).size() == 1, "in winter not a word is different"); await _out()

# ---------------------------------------------------------------- and the games are as they were
func t_season_games() -> void:
	_in("spring"); var p := G.player; var z := G.season; var at := Vector2.ZERO
	for i in 400: var x := 4.0 + (i % 20) * 0.5; var y := 24.0 + (i / 20) * 0.5; if z.matter(x, y) == "grass" and z.matter(x + 1.0, y) == "grass" and G.world.touch(G.world.at(x, y, 0.3), 1.2).is_empty(): at = Vector2(x, y); break
	T.ok(at != Vector2.ZERO, "a green spot at %s" % at); T.at(at.x, at.y, 0.0); p.ammo = 0; p.start_pack(); await T.sim(1.2); T.ok(p.ammo > 0, "snowballs can be packed anywhere"); G.turn(p, G.builds.start_roll.bind(p)); T.ok(p.mode == "roll", "and rolled"); G.builds.set_down(p); p.mode = "free"
	p.ammo = 3; var n := G.builds.walls.size(); G.turn(p, G.builds.place_wall.bind(p)); T.ok(G.builds.walls.size() == n + 1, "a wall goes up"); T.at(at.x, at.y, 0.0); await T.sim(0.2); T.ok(SeasonSays.lie_down(p) == "Lie down in the grass", "and lying down is called what it is")
	G.fx.life.fill(0.0); G.fx.kick(p.position, Vector3.ZERO, 3); T.ok(G.fx.col[posmod(G.fx.head - 1, Fx.MAX)].g < 0.95, "whoever runs here kicks up grass, not powder"); T.ok(not z.breath(p), "nobody sees their breath"); z.restore("winter"); T.ok(z.breath(p), "in winter they do"); z.restore("spring")
	p.vel = Vector3.ZERO; G.fight.begin(); await T.sim(2.0); T.ok(G.fight.state != "off", "the bell still means a snowball fight"); G.fight.leave(); var t: Dictionary = G.world.trees[3]; t.snow = 1.0; T.ok(G.world.shake_tree(t), "there is snow to shake off the pines"); await T.sim(0.5); await _out()

func t_season_flowers() -> void:
	T.fresh(); var z := G.season; z.restore("winter"); var w := G.world; var d := G.days.door(); if z.meadow: T.ok(not z.meadow.is_processing() and z.meadow._beds.values().all(func(a: Array) -> bool: return a.all(func(n: Node3D) -> bool: return not n.visible)), "no flowers in winter")
	z.restore("spring"); var m := z.meadow; T.ok(m != null and m._spots.size() > 120 and m._beds.has(Season.SPRING), "%d clumps come up in spring" % m._spots.size()); var bad := []
	for q: Vector3 in m._spots: if w.on_pond(q.x, q.z) or House.has(q.x, q.z) or Vector2(q.x - d.x, q.z - d.z).length() < 0.7 or not w.touch(w.at(q.x, q.z, 0.15), 0.1).is_empty() or absf(q.y + 0.05 - w.top(q.x, q.z)) > 0.01: bad.append(q)
	T.ok(bad.is_empty(), "none in a wall, on the ice or on your doorstep %s" % [bad.slice(0, 3)]); for i in 4000: if not MK._jobs.is_empty() or i < 5: await T.frames(1)
	await T.frames(4); T.ok(m._beds[Season.SPRING].all(func(n: MultiMeshInstance3D) -> bool: return n.multimesh.mesh is ArrayMesh), "and they have all been modelled"); var q: Vector3 = m._spots[30]; T.at(q.x + 3.0, q.z + 3.0, 0.0); G.world.set_time(0.1); G.world.air = SeasonSays.SKY[1].clear
	var seen := 0
	for i in 120:
		if seen >= 2: break
		await T.sim(0.5); seen = maxi(seen, m.guests.filter(func(g: Dictionary) -> bool: return g.node.visible).size())
	T.ok(seen >= 2, "butterflies come by (%d at once)" % seen); var long := 0.0; for i in 60: await T.sim(1.0); for g: Dictionary in m.guests: if g.node.visible: long = maxf(long, -float(g.t))
	T.ok(long < 8.0, "and none of them stays on one flower for ever (%.0f s at most)" % long); G.world.set_time(0.64); await T.sim(0.3); T.ok(m.guests.all(func(g: Dictionary) -> bool: return not g.node.visible), "and sleep at night"); z.restore("winter"); T.ok(not m.is_processing() and m._beds[Season.SPRING].all(func(n: Node3D) -> bool: return not n.visible), "winter again: nothing of it is left to draw"); await _out()

# ---------------------------------------------------------------- summer and autumn
func t_season_year() -> void: # once round, four of you, a snowman in the grass and a game in every season
	T.fresh(); await T.crew(4); T.play(); var z := G.season; var home := G.builds.piles.size(); G.builds.restore([[10.0, 34.0, 0.4, 0.5, 0.4, 0.3]]); var man := var_to_str(G.builds.dump())
	for s: int in [Season.SPRING, Season.AUTUMN, Season.SUMMER, Season.WINTER]:
		z.next = s; G.days.turn(); G.main._morning(); T.play(); var t := 0.0; while z.turning() and t < 60.0: await T.sim(1.0); t += 1.0
		T.ok(z.now == s and not z.turning() and G.fish.frozen == (s < Season.SUMMER), "%s has come (%.0f s), and the pond is %s" % [Season.NAMES[s], t, "frozen" if G.fish.frozen else "open"]); G.cfg.game = s % Fight.GAMES.size(); G.main.start_fight(); await T.sim(9.0); T.ok(G.fight.state in ["count", "play", "rest"], "%s can be played (%s)" % [Stuff.re(Fight.GAMES[G.cfg.game]), G.fight.state]); G.fight.leave(); await T.sim(0.5)
	T.ok(z.idle() and G.builds.piles.size() >= home + 1 and var_to_str(G.builds.dump()).contains(man.trim_prefix("[").trim_suffix("]")), "a year later the snowman stands where it stood"); G.cfg.game = 0; await _out()
func t_season_warm() -> void:
	for n: String in ["summer", "autumn"]:
		_in(n); var w := G.world; var p := G.player; var z := G.season; T.ok(not w.on_ice(-36, 2) and w.on_water(-36, 2) and w.on_pond(-36, 2) and not G.fish.frozen and absf(w.ground(-36, 2) - (World.ICE_Y - 0.30)) < 0.01, "%s: the pond is open, and knee-deep" % n)
		T.at(-30.0, 2.0, 0.0); await T.sim(0.2); var from := p.position; await T.sim(3.0, func() -> void: p.wish = Vector3(-1, 0, 0)); p.wish = Vector3.ZERO; var far := from.distance_to(p.position); T.ok(far > 3.0 and far < 9.0 and not p.skating, "you can paddle through it (%.1f m in three seconds)" % far); p.lie_down(); T.ok(p.mode == "free", "and nobody lies down in it")
		var out := true; for a in 12: # and out of it again, on every side
			T.at(-36.0, 2.0, 0.0); var d := Vector3(cos(a * TAU / 12.0), 0, sin(a * TAU / 12.0)); await T.sim(12.0, func() -> void: p.wish = d); p.wish = Vector3.ZERO; out = out and not w.on_water(p.position.x, p.position.z)
		T.ok(out, "and out of it on every side"); var bank: Array = G.fish.spots.filter(func(s: Dictionary) -> bool: return s.id == "bank"); T.ok(bank.size() == 1 and (bank[0].seats as Array).all(func(s: Dictionary) -> bool: return not w.on_pond(s.at.x, s.at.z)), "whoever fishes stands on the bank")
		var x: Npc = G.main.npcs[2]; x.act = "skate"; x.mode = "free"; x.act_t = 20.0; await T.sim(0.1); T.ok(x.act == "stroll", "friends find something better than skating"); var bad := []
		for q: Npc in G.main.npcs: for l: String in G.friends._chats(q) + G.friends._weather(q.kname): if SeasonSays.cold(l) and w.top(q.position.x, q.position.z) > -99.0 and G.season.cover(q.position.x, q.position.z) < 0.01 or SeasonSays.wintry(l): bad.append(l)      # up on the white run there is something to talk about
		T.ok(bad.is_empty(), "nobody talks about snow %s" % [bad.slice(0, 4)]); var holes := []
		for k: String in Days.SKY.keys() + Days.LATER.keys(): if SeasonSays.cold(SeasonSays.SKY[z.now].get(k, {}).get("name", "snow") + SeasonSays.FORECAST[z.now].get(k, "snow")) or SeasonSays.WEATHER[z.now].get(k, {}).size() != 5 or SeasonSays.SKY[z.now][k].size() < Days.SKY.soft.size(): holes.append(k)
		T.ok(holes.is_empty() and SeasonSays.CAME[z.now].size() == 5 and SeasonSays.TALK[z.now].size() == 5, "six kinds of weather with everything that belongs to them %s" % [holes])
		var said := " ".join(Days.POOL.filter(func(q: Array) -> bool: return SeasonSays.possible(q[0])).map(func(q: Array) -> String: return Days.item(q[0])[2])); T.ok(not "now" in said.to_lower().replace("snowcaps", "") and not "Skate" in said, "the ideas: %s" % said); var seen := {}
		for d in 40: G.days.turn(); for k: String in G.days.today: seen[k] = true
		T.ok(not seen.has("skate") and not seen.has("glide") and seen.has("paddle") and seen.has("leaves") == (n == "autumn") and seen.has("flies") == (n == "summer"), "forty days of ideas, and all of them can be done (%d kinds)" % seen.size())
	G.season.restore("winter"); T.ok(G.world.on_ice(-36, 2) and G.fish.frozen and absf(G.world.ground(-36, 2) - World.ICE_Y) < 0.001 and SeasonSays.possible("skate") and not SeasonSays.possible("leaves"), "and in winter it is frozen again"); await _out()
func t_season_stuff() -> void: # what is thrown, what it is called, and the heaps
	_in("winter"); T.ok(Stuff.at(Vector3.ZERO) == Stuff.SNOW and Stuff.re("Build a snow wall") == "Build a snow wall", "snow is snow"); _in("summer"); T.ok(Stuff.at(Vector3.ZERO) == Stuff.HAY and Stuff.at(Vector3(Peak.mid(200), 30, -250)) == Stuff.SNOW, "hay in summer, and snow up on the hill"); var b := G.ui.button("Snowball fight", func() -> void: pass); T.ok(b.text == "Hay fight" and Stuff.re("With a SNOWBALL. One throw.") == "With a HAY BALL. One throw." and Stuff.re("Guard the snowman") == "Guard the scarecrow" and Stuff.re("Snowcaps") == "Snowcaps", "it is called what it is"); b.free()
	T.ok(Stuff.re("My first morning here, there was a snowman by my door.").contains("snowman"), "but what was a snowman once stays one"); var left := []
	for f: String in ["fight", "ui", "keys", "days", "lesson", "nearby", "builds", "main", "waves"]: # every line that is shown somewhere
		for m: RegExMatch in RegEx.create_from_string("\"([^\"]*)\"").search_all(FileAccess.get_file_as_string("res://scripts/%s.gd" % f)): var l := Stuff.re(m.get_string(1)); if " " in l and RegEx.create_from_string("(?i)snow(ball|man|men| wall| angel)").search(l) and not l.contains(" once "): left.append(l)
	T.ok(left.is_empty(), "no snowball is left in the words %s" % [left.slice(0, 4)]); G.days.log = {"snowmen": 1.0, "fight": [8, 5]}; var story := " ".join(G.days.story()); T.ok("scarecrow" in story and "hay fight" in story, "the diary: %s" % story); var pg := G.days.page(); G.season.restore("winter"); T.ok("scarecrow" in " ".join(pg.lines), "and that page stays as it is"); T.ok(Stuff.as_of("You caught a snowball yesterday!", "autumn") == "You caught a leaf ball yesterday!", "friends remember it as it was")
	_in("autumn"); await T.sim(0.5); var h := G.season.heaps; T.ok(h != null and h.visible and h.all.size() == Heaps.ABOUT.size() and h.all.all(func(q: Dictionary) -> bool: return not G.world.on_pond(q.p.x, q.p.z) and G.world.touch(q.p + Vector3.UP * 0.35, 0.3).is_empty()), "%d heaps of leaves, in nobody's way" % h.all.size()); var p := G.player
	for x: Npc in G.main.npcs: x.position = G.world.at(0.0, 40.0); x.act = "x"; x.act_t = 99.0
	G.dog.position = G.world.at(0, 44); var q: Dictionary = h.all[2]; T.at(q.p.x + 1.9, q.p.z + 0.6, 0.0); p.yaw = 0.0; G.days.today = ["leaves"]; G.days.got = {}; await T.sim(0.3); var o: Array = G.main.options(); T.ok(o.size() > 2 and o[1] == "Jump into the leaves", "beside one you are asked"); G.turn(p, o[2]); await T.sim(1.0)
	T.ok(G.flat(p.position - q.p).length() < 0.4 and q.full < 0.2 and p.plop > 0.0, "right into the middle, from any side"); T.ok(G.days.done("leaves"), "and the list has noticed"); await T.sim(3.0); T.ok(p.mode == "free" and p.plop == 0.0, "up again"); await T.sim(40.0); T.ok(q.full > 0.95, "a while later it is as high as before")
	p.ammo = 2; var ball := G.balls.spawn(p, p.chest(), Vector3(0, 2, -9)); await T.sim(1.5); T.ok(not ball in G.balls.live, "leaf balls fly like snowballs"); G.season.restore("spring"); T.ok(not h.visible, "no heaps in spring"); await _out()

## What the list suggests in summer can be done, and the list notices.
func t_season_ideas() -> void:
	_in("summer"); await T.sim(0.5); var p := G.player; G.main.drive = true; var s := Vector3.ZERO
	for i in 60: var a := i * TAU / 60.0; var q := Vector3(-36.0 + cos(a) * 7.0, 0, 2.0 + sin(a) * 6.0); if G.world.on_water(q.x, q.z): s = q; break
	T.ok(s != Vector3.ZERO, "the pond is open"); T.at(s.x, s.z, 0.0); G.days.today = ["paddle", "flies"]; G.days.got = {}; var u := 0.0
	while u < 60.0 and not G.days.done("paddle"): p.cam_yaw += 0.03; Input.action_press(p.act("up"), 1.0); await T.sim(0.1); u += 0.1
	Input.action_release(p.act("up")); T.ok(G.days.done("paddle"), "round and round through the water, and the list has noticed (%.0f s)" % u)
	T.at(-6.0, 20.0, 0.0); G.world.set_time(0.62); await T.sim(1.0); u = 0.0
	while u < 60.0 and not G.days.done("flies"): await T.sim(0.5); u += 0.5
	T.ok(G.days.done("flies"), "standing still in the dark, among fireflies (%.0f s)" % u); await _out()

# ---------------------------------------------------------------- pictures
## Where the camera stands for the pictures that are compared: [from, to, lens, time of day].
const VIEWS := {
	"green": [Vector3(9.5, 2.6, 11.5), Vector3(-1.5, 0.9, -2.0), 55.0, 0.10], "pond": [Vector3(-22.5, 2.6, 13.5), Vector3(-36.5, -1.0, -1.0), 58.0, 0.14], "foot": [Vector3(33.0, 4.2, -33.0), Vector3(36.0, 5.5, -72.0), 58.0, 0.08],
	"roof": [Vector3(5.6, 5.2, 11.4), Vector3(1.0, 3.2, 18.4), 48.0, 0.10], "close": [Vector3(6.0, 1.3, 8.0), Vector3(4.2, 0.0, 5.0), 50.0, 0.10], "lane": [Vector3(21.5, 2.6, 37.2), Vector3(40.0, 1.4, 35.5), 60.0, 0.12], "bighill": [Vector3(-4.0, 3.2, -6.0), Vector3(4.0, 7.0, -40.0), 60.0, 0.06],
	"dusk": [Vector3(-10.5, 2.6, 13.5), Vector3(2.0, 1.2, 0.0), 58.0, 0.37], "night": [Vector3(9.0, 2.6, 10.5), Vector3(-2.0, 1.4, -3.0), 58.0, 0.64], "air": [Vector3(26.0, 27.0, 44.0), Vector3(-6.0, 0.0, -6.0), 60.0, 0.12], "top": [Vector3(30.0, 84.0, -470.0), Vector3(14.0, 0.0, -30.0), 50.0, 0.12],
}
## Nobody moves, nothing falls, nothing flickers: two pictures of the same thing are the same to the last dot.
func _still() -> void:
	T.play(); G.main.state = "x"; G.main.photo = true; G.ui.hud.visible = false; G.world.flake_mat.set_shader_parameter("amount", 0.0); G.world.set_process(false); G.world.flicker = 1.0; G.near.set_process(false); G.near.flakes.visible = false; G.cfg.time = 1
	G.trails.fresh(); G.fx.visible = false; G.rays.set_process(false)
	for k: Node3D in G.kids + [G.dog, G.cat, G.uni, G.dragon, G.santa]: if k: k.visible = false; k.process_mode = Node.PROCESS_MODE_DISABLED
	for k: Node3D in G.main.keepers.values(): k.visible = false; k.process_mode = Node.PROCESS_MODE_DISABLED
	for i in 32: G.rays._dyn_im.set_pixel(i, 0, Color(0, 0, 0, 0))
	G.rays.dyn.update(G.rays._dyn_im)
func _view(n: String) -> void:
	var q: Array = VIEWS[n]; G.cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; G.cam.fov = q[2]; G.cam.global_transform = Transform3D(Basis(), q[0]).looking_at(q[1]); G.world.night_over(); G.world.set_time(q[3])
	var L: Array = G.world.lamps; var k := lerpf(0.30, 1.9, smoothstep(0.0, 0.7, G.world.night))      # as rays.gd does, without the flicker
	for i in mini(L.size(), 128): var o: Dictionary = L[i]; var e: float = o.e * (1.0 if o.has("own") else k if not o.has("fire") else 1.0 + 1.1 * G.world.night); var c: Color = o.col.srgb_to_linear(); G.rays._lamp_im.set_pixel(i, 0, Color(o.p.x, o.p.y, o.p.z, o.r)); G.rays._lamp_im.set_pixel(i, 1, Color(c.r * e, c.g * e, c.b * e, 1))
	G.rays.lampt.update(G.rays._lamp_im)
func _shot(n: String, as_: String) -> void: _view(n); T._cap(false); await T.frames(3); await T.snap(as_); T._cap(true)
func _list(d: String) -> PackedStringArray:
	for a: String in T.args: if a.begins_with("--views="): return a.substr(8).split(",")
	return d.split(",")
func s_keep() -> void: # winter, to lay beside winter from before the seasons
	_still(); await T.wait(0.5); var tag := "keep"
	for a: String in T.args: if a.begins_with("--tag="): tag = a.substr(6)
	for n in _list("green,pond,foot,roof,close,lane,bighill,dusk,night"): await _shot(n, "%s_%s" % [tag, n])
	_view("green")
func s_thaw() -> void: # the same places, in any season: --season=spring --tag=x --views=a,b
	_still(); var tag := "thaw"; var s := "spring"
	for a: String in T.args: if a.begins_with("--tag="): tag = a.substr(6)
	for a: String in T.args: if a.begins_with("--season="): s = a.substr(9)
	var t0 := Time.get_ticks_usec(); G.season.restore(s); print("    drawn in %.0f ms" % ((Time.get_ticks_usec() - t0) / 1000.0)); G.season.place.get_image().save_png(T.out.path_join("place.png"))
	await T.wait(0.5)
	for n in _list("green,pond,foot,roof,close,lane,bighill,dusk,night"): await _shot(n, "%s_%s" % [tag, n])
func s_fseasoncost() -> void: # what a picture costs in winter and in spring, the same views by turns (`f`: no picture, only numbers). Here a processor draws it
	_still(); await T.wait(0.5); var tiers := {"Light": Vector4(0, 0, 0, 0), "Medium": Vector4(2, 1, 0, 0), "High": Vector4(4, 2, 1, 0)}; T._cap(false)
	var to := "spring"; for a: String in T.args: if a.begins_with("--season="): to = a.substr(9)
	var w := Season.NAMES.find(to); G.season.set_(w); await T.wait(1.0); G.season.set_(0)
	for q: String in tiers:
		G.rays.set_tier(tiers[q]); G.world.shadow_everything(G.rays.tier.y < 0.5); var sum := [0.0, 0.0]
		for v: String in _list("green,close,pond,foot,lane,air"):
			var best := [INF, INF]
			for k in 6:
				G.season.set_(w * (k % 2)); _view(v); await T.frames(2); var t0 := Time.get_ticks_usec(); await T.frames(2); best[k % 2] = minf(best[k % 2], (Time.get_ticks_usec() - t0) / 2000.0)
			sum[0] += best[0]; sum[1] += best[1]; print("    %s %s: winter %.0f ms, %s %.0f ms (%+.0f %%)" % [q, v, best[0], to, best[1], (best[1] / best[0] - 1.0) * 100.0])
		print("    %s, all: %+.1f %%" % [q, (sum[1] / sum[0] - 1.0) * 100.0])
func s_springday() -> void: T.fresh(); G.season.restore("spring"); G.days.n = 4; G.world.air = G.days.sky(); G.world.air = SeasonSays.SKY[1].soft; G.ui.refresh_list(); T.at(5.5, 7.0, 0.65); G.world.set_time(0.10); await T.wait(2.5); G.ui.toast("", 0.01); await T.wait(0.3)
func s_springshower() -> void: T.fresh(); G.season.restore("spring"); G.days.n = 4; G.world.air = SeasonSays.SKY[1].thick; G.main.photo = true; T.at(14.0, 24.0, 0.5); G.world.set_time(0.16); await T.wait(2.0)
func s_springwind() -> void: T.fresh(); G.season.restore("spring"); G.days.n = 4; G.world.air = SeasonSays.SKY[1].wind; G.main.photo = true; T.at(-8.0, 20.0, -0.5); G.world.set_time(0.24); await T.wait(2.0)
func s_springmist() -> void: T.fresh(); G.season.restore("spring"); G.days.n = 4; G.world.air = SeasonSays.SKY[1].mist; G.main.photo = true; T.at(-8.0, 20.0, -0.5); G.world.set_time(0.94); await T.wait(2.0)
func s_springbed() -> void: T.fresh(); G.days.n = 3; G.main.using_pad = true; T.at(1.0, 24.0, 0.0); await T.wait(0.3); G.main.pause(); G.ui.show_bed(G.main.resume); G.ui.show_bed(G.main.resume, 1); await T.wait(0.6)
## The turn, seen by whoever steps out of the door: --reach=2,9,20,45
func s_turnseason() -> void:
	T.fresh(); var at := PackedStringArray(["1", "8", "20", "45"]); var to := "spring"; var from := "winter"; for a: String in T.args: if a.begins_with("--reach="): at = a.substr(8).split(",")
	for a: String in T.args: if a.begins_with("--to="): to = a.substr(5)
	for a: String in T.args: if a.begins_with("--from="): from = a.substr(7)
	G.season.restore(from); G.season.next = Season.NAMES.find(to); G.days.turn(); G.main._morning(); G.main.photo = true; G.ui.hud.visible = false; T.play(); G.main.photo = true; G.ui.hud.visible = false; var p := G.player; p.cam_pitch = -0.22
	for q: String in at:
		while G.season.reach < float(q): await T.frames(1)
		T._cap(false); await T.frames(2); await T.snap("turn_%s_%s" % [to, q]); T._cap(true)
## Asks the graphics card itself: a small picture in which every dot is a spot of the hollow, drawn with season.gdshaderinc, laid beside what the script says.
func s_fseasonsame() -> void:
	G.season.restore("spring"); G.season.was = Season.WINTER; G.season.now = Season.SPRING; G.season.reach = 41.0; G.season._tell(); G.season.set_process(false)
	var v := SubViewport.new(); v.size = Vector2i(200, 200); v.render_target_update_mode = SubViewport.UPDATE_ALWAYS; G.main.add_child(v); var q := ColorRect.new(); q.size = Vector2(200, 200); v.add_child(q)
	var s := Shader.new(); s.code = "shader_type canvas_item;\n#include \"res://shaders/season.gdshaderinc\"\nvoid fragment() { vec2 p = vec2(-80.0, -150.0) + floor(UV * 200.0) * vec2(0.8, 1.2) + 0.17; vec4 at = season_place(p); float k = season_new(p); float c = season_cover(p, at, k); COLOR = vec4(clamp(c, 0.0, 1.0), k, c >= 1.0 || season_patch(p) < c ? 1.0 : 0.0, 1.0); }"
	var m := ShaderMaterial.new(); m.shader = s; q.material = m; await T.frames(6); await RenderingServer.frame_post_draw; var im := v.get_texture().get_image(); var off := [0.0, 0.0]; var other := 0
	for j in 200: for i in 200:
		var x := -80.0 + i * 0.8 + 0.17; var z := -150.0 + j * 1.2 + 0.17; var c := im.get_pixel(i, j); off[0] = maxf(off[0], absf(c.r - clampf(G.season.cover(x, z), 0.0, 1.0))); off[1] = maxf(off[1], absf(c.g - G.season.come(x, z))); other += int((c.b > 0.5) != G.season.snow(x, z))
	print("    shot same: 40000 spots, cover at most %.4f off, the front %.4f, another answer to 'is there snow' at %d" % [off[0], off[1], other])
func s_springflowers() -> void: # the same places from close by, in any season: --season=spring
	var s := "spring"; for a: String in T.args: if a.begins_with("--season="): s = a.substr(9)
	T.fresh(); var t0 := Time.get_ticks_usec(); G.season.restore(s); print("    the whole season in %.0f ms, %d clumps" % [(Time.get_ticks_usec() - t0) / 1000.0, G.season.meadow._spots.size()]); G.main.photo = true; G.ui.hud.visible = false; G.world.set_time(0.10); await T.wait(3.0); G.main.state = "x"; G.near.visible = false
	var tri := 0; for n: MultiMeshInstance3D in G.season.meadow._beds.values()[0]: if n.multimesh.mesh and n.visibility_range_begin == 0.0: tri += n.multimesh.instance_count * n.multimesh.mesh.get_faces().size() / 3
	print("    %d triangles in all of the fine ones" % tri)
	var c: Vector3 = G.season.meadow._spots[20]
	for q: Array in [["a", Vector3(4.6, 1.5, 11.6), Vector3(1.8, 0.5, 16.4), 48.0], ["b", Vector3(-9.0, 1.2, 9.8), Vector3(-14.6, 0.6, 9.6), 48.0], ["c", Vector3(21.0, 2.0, 12.0), Vector3(16.0, 0.8, 13.5), 52.0]]: _stand(q); T._cap(false); await T.frames(3); await T.snap("%s_flowers_%s" % [s, q[0]]); T._cap(true)
func _stand(q: Array) -> void: G.cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; G.cam.fov = q[3]; var a: Vector3 = q[1]; var b: Vector3 = q[2]; a.y += G.world.ground(a.x, a.z); b.y += G.world.ground(b.x, b.z); G.cam.global_transform = Transform3D(Basis(), a).looking_at(b)
func s_springbed4() -> void: # the page in a quarter of the screen
	T.fresh(); await T.crew(4); G.days.n = 3; for i in 4: var p := G.players[i]; p.position = G.world.at(-2.0 + i * 2.0, 24.0); p.cam_yaw = 0.0
	await T.wait(0.4); var p := G.players[1]; G.main.hold(p, func() -> void: G.ui.show_bed(G.main.resume)); await T.frames(3); var d := Desk.of(p); d.run(func() -> void: _btn(d, "Spring").pressed.emit()); await T.wait(0.8)
func s_springquad() -> void: # four of you in the spring
	T.fresh(); G.season.restore("spring"); await T.crew(4); var at := [[5.5, 7.0, 0.65], [-22.5, 5.0, 1.35], [21.5, 35.5, -PI / 2], [30.0, -26.0, -0.1]]; for i in 4: var p := G.players[i]; p.position = G.world.at(at[i][0], at[i][1]); p.cam_yaw = at[i][2]; p.cam_pitch = -0.14
	G.world.set_time(0.12); await T.wait(1.5)
func _stroll(n: String, sky: String, tod: float) -> void: T.fresh(); G.season.restore(n); G.days.n = 4; G.world.air = SeasonSays.SKY[Season.NAMES.find(n)][sky]; G.ui.refresh_list(); G.world.set_time(tod)
func s_autumnday() -> void: await _stroll("autumn", "soft", 0.12); T.at(4.2, 24.5, 0.35); G.main.photo = true; await T.wait(2.5); G.season.heaps.leap(G.player, G.season.heaps.all[0]); await T.wait(1.0)
func s_autumndoor() -> void: await _stroll("autumn", "clear", 0.30); T.at(-9.5, 7.5, 1.4); G.main.photo = true; await T.wait(2.5)
func s_summerpond() -> void: await _stroll("summer", "clear", 0.14); T.at(-27.5, 5.0, 1.2); G.main.photo = true; G.player.ammo = 3; var x := G.friends.npc("Pip"); x.position = G.world.at(-30.0, 3.2); x.act = "x"; x.act_t = 90.0; await T.wait(1.5)
func s_summernight() -> void: await _stroll("summer", "soft", 0.47); T.at(-7.0, 21.0, -0.5); G.main.photo = true; await T.wait(4.0)
func s_hayfight() -> void: G.season.restore("summer"); await T.s_clash()
func s_leaffight() -> void: G.season.restore("autumn"); await T.s_clash()
func s_warm() -> void: # a few at once, sparingly
	await s_hayfight(); T._cap(false); await T.frames(3); await T.snap("warm_hay"); T._cap(true); G.fight.leave(); await s_autumndoor(); T._cap(false); await T.frames(3); await T.snap("warm_door"); T._cap(true)
	_in("spring"); G.season.restore("summer"); G.main.photo = true; var st: Vector3 = Station.AT; T.at(st.x + 3.0, st.z - 15.0, PI + 0.1); G.world.set_time(0.12); await T.wait(1.0); T._cap(false); await T.frames(3); await T.snap("warm_station"); T._cap(true)
	G.season.restore("autumn"); G.main.photo = false; G.days.n = 3; G.main.using_pad = true; T.at(1.0, 24.0, 0.0); await T.wait(0.3); G.main.pause(); G.ui.show_bed(G.main.resume, 2); await T.wait(0.6)
