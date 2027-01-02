extends RefCounted
## What makes week three as warm as day one: measured, and the lines that are not true.
## groups: stories_truth stories_words,stories_oldsave,stories_real stories_worn stories_evening,stories_after stories_couch
var T: Node

# ---------------------------------------------------------------- calibration: how much is said to somebody who walks about for ten minutes
const ROUND := [Vector2(3, 7), Vector2(-6, -2.5), Vector2(-12, 3), Vector2(-29, 3), Vector2(-14, 8), Vector2(0, 13), Vector2(8, -4), Vector2(3, 6), Vector2(7, 15), Vector2(12, 29), Vector2(22, 36), Vector2(33, 34.5), Vector2(44, 36), Vector2(30, 37), Vector2(13, 30), Vector2(7, 16)]
func t_stories_walk() -> void: await _walk(11)
func t_stories_walk2() -> void: await _walk(22)
func t_stories_walk3() -> void: await _walk(33)
func _walk(sd: int) -> void:
	T.fresh(); seed(sd); G.santa.restore({}); G.santa.morning(); G.goods.paid = {}; G.goods.cones = 0; G.goods.been = true; G.friends.reset(); for n: String in G.friends.st: G.friends.st[n].s = "rest"
	var d := G.days; d.turn(); G.main._morning(); G.main.state = "play"; var p := G.player; var i := 0; var said := {}; var was := {}; var texts := {}; var rep := 0; var hides := 0; var act := ""; var stuck := 0.0; var from := p.position; var got := 0; var rest := 0.0
	for f in 60 * 600:
		var to: Vector2 = ROUND[i % ROUND.size()]; var v := Vector3(to.x, 0, to.y) - G.flat(p.position)
		if rest > 0.0: rest -= 1.0 / 60.0; p.wish = Vector3.ZERO; p.cam_yaw += 0.6 / 60.0
		elif v.length() < 1.2: i += 1; stuck = 0.0; rest = 6.0
		else:
			p.wish = v.normalized(); p.cam_yaw = G.damp_ang(p.cam_yaw, G.yaw_of(v), 3.0, 1.0 / 60.0); p.run = v.length() > 9.0
			if p.vel.length() < 0.5: stuck += 1.0 / 60.0
			if stuck > 1.5: p.wish = p.wish.rotated(Vector3.UP, 1.4)
			if stuck > 4.0: p.position = G.world.at(to.x, to.y); stuck = 0.0
		await T.get_tree().physics_frame
		for k: Node3D in G.ui.bubbles:
			var b: Dictionary = G.ui.bubbles[k]; if was.get(k) == b.p: continue
			was[k] = b.p; if k is Npc: said[k.kname] = int(said.get(k.kname, 0)) + 1; rep += int(texts.has(k.kname + b.s)); texts[k.kname + b.s] = 1
		if G.santa.act != act: act = G.santa.act; hides += int(act == "hide")
		for q: Vector3 in G.santa.parcels: if G.flat(q - p.position).length() < 12.0: p.position = q; got += 1; break
	print("    walk %d: ten minutes, %d hellos %s, %d said twice; santa hid %d times, was met %d times, parcels opened %d; cones %d (%s); walked %d m" % [sd, said.values().reduce(func(a: int, b: int) -> int: return a + b, 0), said, rep, hides, G.santa.sights, G.santa.finds, G.goods.cones, G.goods.paid, d.log.get("walked", 0)])
	T.ok(true, "measured")

# ---------------------------------------------------------------- a hundred days of four kinds of player, through the real code
## hellos a day, how likely they are to hear an open story, talks more, how likely a favour gets done, ideas ticked, finds the surprise, goes to the Lane, wild cones, parcels a day, matches a day
const KINDS := {
	"ten minutes": {"hello": 9, "story": 0.7, "talk": 2, "favour": 0.5, "ideas": 3, "gift": 0.7, "lane": 0.3, "wild": 3, "santa": 0.3, "fights": 0.3},
	"everything": {"hello": 22, "story": 1.0, "talk": 8, "favour": 1.0, "ideas": 5, "gift": 1.0, "lane": 1.0, "wild": 8, "santa": 1.5, "fights": 2.0},
	"only fights": {"hello": 3, "story": 0.15, "talk": 0, "favour": 0.1, "ideas": 0, "gift": 0.2, "lane": 0.0, "wild": 1, "santa": 0.0, "fights": 4.0},
	"only shops": {"hello": 5, "story": 0.3, "talk": 1, "favour": 0.2, "ideas": 1, "gift": 0.6, "lane": 1.0, "wild": 6, "santa": 0.5, "fights": 0.0}}
var R := RandomNumberGenerator.new(); var seen := {}; var fresh_today := 0; var lines_today := 0; var twice := 0; var first_twice := 0; var per_line := {}; var news := []; var news_of := {}
func _new(id: String) -> bool:
	if seen.has(id): return false
	seen[id] = G.days.n; fresh_today += 1; var k := id.get_slice(":", 0); news_of[k] = G.days.n; return true
func _line(n: String, id: String, text: String) -> void:
	lines_today += 1; var had := per_line.has(n + text); per_line[n + text] = int(per_line.get(n + text, 0)) + 1
	if had: twice += 1; first_twice = G.days.n if first_twice == 0 else first_twice
	_new(id)
var quiet := 0; var evenings := []
func _greet(x: Npc) -> void: # walking past
	var f := G.friends; var n := x.kname; var waiting := f.hello_waits(n); var y := f.greeting(x)
	if y == "": quiet += 1
	else: _line(n, ("mem:%s:%s" % [n, f.last[n][0]]) if waiting else "chat:%s:%s" % [n, y], y)
	if not x._hailed: x._hailed = true; G.main.task("hello")
func _press(x: Npc) -> void: # walking up and pressing the button
	var f := G.friends; if f.ready(x): return
	f.talk(x); var y: String = f.lines[0] if not f.lines.is_empty() else ""; f.stop(); if y != "": _line(x.kname, "chat:%s:%s" % [x.kname, y], y)
func _talk(x: Npc) -> void:
	var f := G.friends; var n := x.kname; var s: Dictionary = f.st[n]
	if n == "Otis" and f.wants("Juniper") == "ask": _new("story:asked"); s = f.st.Juniper; s.s = "open"; G.goods.pay("story"); return
	if s.s == "open":
		var c: Dictionary = Friends.STORY[n][s.i]; if c.has("choice"): f.choice = "kept" if R.randf() < 0.5 else "told"; f.due = true
		f.who = x; f._heard(n, c); f.stop(); _new("story:%s:%d" % [n, s.i]); return
	_greet(x)
func _did(what: String) -> void: # the tallies that go with a thing done
	var d := G.days
	match what:
		"sled": d.peak("sled", R.randf_range(9, 16)); G.main.task("view")
		"skate": d.tally("skated", R.randf_range(80, 700))
		"snowman": d.tally("snowmen")
		"dog": for i in R.randi_range(1, 4): d.tally("pets"); G.main.task("dog")
		"ride": d.tally("rode", R.randf_range(60, 700)); d._add(d.mine(), "passed", ["Bram", "Wren"].pick_random(), 2.0)
		"uni": d._add(d.log, "beside", ["Juniper", "Otis", "Pip"].pick_random(), 9.0)
		"view": d.tally("atop", 8.0)
		"cat": if R.randf() < 0.5: G.main.task("lap")
	if what == "fight": _fight(); return
	if what != "dog": G.main.task(what)
func _fight() -> void:
	var w := R.randf() < 0.55; var pal: Array = Days._shuffled(Friends.STORY.keys(), R.randi()); if R.randf() < 0.25: G.days.log.waves = R.randi_range(2, 6); G.days.mine().kettle = {"wave": G.days.log.waves, "with": pal.slice(0, 2)}
	else:
		G.days.log.fight = [2, R.randi() % 2] if w else [R.randi() % 2, 2]; G.days.mine().side = {"won": 1 if w else -1, "with": pal.slice(0, 2), "against": pal.slice(2)}
		for n: String in ["Wren", "Otis", "Pip"]: for i in R.randi_range(0, 5): G.days.about("by", n); if G.days.log.by[n] == 1.0: G.main.task("bonk")
	G.main.task("fight")
func _live(kind: String, days: int, sd: int) -> Dictionary:
	var q: Dictionary = KINDS[kind]; T.fresh(); seed(sd); R.seed = sd; var d := G.days; var f := G.friends; var g := G.goods; d.sow = sd * 7919 + 1
	seen = {}; per_line = {}; twice = 0; first_twice = 0; news = []; news_of = {}; g.own = {}; g.use = {}; g.cones = Goods.START; g.paid = {}; g.been = true; g.posies = 0; g.given = {}; G.uni.met = false; G.uni.title = ""; G.cat.trust = 0; G.cat.title = ""; quiet = 0; evenings = []; G.santa.restore({})
	var ends := {}; var all_owned := 0; var earned := 0; var share := []; var keep := Goods.LIST.filter(func(z: Array) -> bool: return Goods.keeps(z)); var purse := []; var stale := 0; var diary_lost := 0; var diary_days := 0; var seen_top := 0
	for day in days:
		fresh_today = 0; lines_today = 0; var t0 := twice; var c0 := g.cones; var spent := 0
		_new("sky:" + d.sky_of(d.n)); for x: Npc in G.main.npcs: x._hailed = false
		# the surprise
		if d.gift != "" and R.randf() < q.gift:
			_new("gift:" + d.gift); if d.gift in ["lanterns", "stars"]: d.found = true; d.log.gift = d.gift; d.gifts.erase(d.gift)
			else: d.gift_at = Vector2(8, 30); d._find(); if d.log.has("trinket"): _new("trinket:" + d.log.trinket)
		# the list
		var todo: Array = d.today.duplicate() if d.n > 1 else ["cocoa", "dog", "snowman", "angel", "sled", "skate"]
		for k: String in d.today: _new("idea:" + k)
		for i in mini(q.ideas, todo.size()): var k: String = todo.pop_at(R.randi() % todo.size()); var it := Days.item(k); for z in (it[3] if it[1] != "dog" else 1): _did(it[1])
		for i in int(q.fights) + int(R.randf() < fmod(q.fights, 1.0)): _fight()
		if int(q.fights) >= 1 and R.randf() < 0.5: G.main.task("catch"); d.about("caught", "You")
		for i in q.wild: g.earn(1)
		if d.n <= 12 and kind != "only fights" and G.main.count("mittens") < 8 and R.randf() < 0.7: G.main.task("mittens")
		for i in int(q.santa) + int(R.randf() < fmod(q.santa, 1.0)): d.fact("santa", "behind a pine"); d.fact("saw", true); g.pay("santa"); G.santa.finds += 1; _new("santa:%d" % mini(3, G.santa.finds))
		# friends
		for n: String in Friends.STORY: if R.randf() < 0.5: d.about("near", n, R.randf_range(20, 160))
		for x: Npc in G.main.npcs: if f.st[x.kname].s == "open" and R.randf() < q.story or x.kname == "Otis" and f.wants("Juniper") == "ask" and R.randf() < q.favour: _talk(x)
		for n: String in Friends.STORY: if f.wants(n) not in ["", "ask"] and R.randf() < q.favour: f.st[n].s = "open"; g.pay("story"); if R.randf() < q.story: _talk(f.npc(n))
		for i in q.hello: _greet(G.main.npcs.pick_random())
		for i in q.talk: _press(G.main.npcs.pick_random())
		if f.eve.s == "open" and R.randf() < q.story: f.eve.invited(); _new("story:invite")
		if f.eve.s == "want" and R.randf() < q.favour: f.eve._m = 6; f.eve.finish(); _new("story:evening"); evenings.append(d.n)
		for n: String in Friends.STORY: if f.finished(n) and not ends.has(n): ends[n] = d.n
		# the Lane
		if R.randf() < q.lane:
			G.main.task("lane"); d.fact("lane", true); if not G.uni.met: G.uni.met = true; _new("uni"); G.uni.title = "Comet"; d.mark("uni")
			for s in (12 if kind == "only shops" else 3): var id: String = Goods.SHOP.keys().pick_random(); var li: String = Goods.SHOP[id][2][(d.n + 1 + absi(hash(id))) % 3]; _new("keeper:" + li)
			var shelf: Array = keep.filter(func(z: Array) -> bool: return not g.own.has(z[0])); shelf.sort_custom(func(a: Array, b: Array) -> bool: return a[3] < b[3])
			var bought := 0
			while not shelf.is_empty() and bought < (1 if kind == "ten minutes" else 3):
				var can: Array = shelf.filter(func(z: Array) -> bool: return z[3] <= g.cones); if can.is_empty(): break
				var z: Array = can.pick_random(); g.cones -= z[3]; spent += z[3]; g.own[z[0]] = true; d.fact("bought", z[2]); shelf.erase(z); bought += 1; _new("item:" + z[0])
			if shelf.is_empty() and all_owned == 0: all_owned = d.n
		if G.cat.trust == 0 and d.n > 3 and R.randf() < 0.4 and kind in ["everything", "ten minutes"]: G.cat.trust = 1; _new("cat")
		elif G.cat.trust == 1 and R.randf() < 0.3: G.cat.trust = 2; G.cat.title = "Mitten"; _new("cat:lap")
		earned += g.cones - c0 + spent; purse.append(g.cones); news.append(fresh_today); share.append(float(twice - t0) / maxf(1.0, lines_today))
		var full := _whole_story(); diary_days += 1; diary_lost += int(full > 6)
		d.turn(); g.paid = {}; g.given = {}
	return {"ends": ends, "first": first_twice, "owned": all_owned, "own": g.own.size(), "earned": earned, "purse": purse, "news": news, "share": share, "top": f.tired.values().map(func(z: Array) -> int: return z[0]).max() if f.tired.size() else 0, "quiet": quiet, "eve": evenings.duplicate(), "lines": per_line.size(), "of": news_of.duplicate(), "cut": float(diary_lost) / diary_days, "seen": seen.size()}
## How long the page would be if nothing were left out.
func _whole_story() -> int:
	var l := G.days.log; var o: int = (l.get("heard", []) as Array).size(); var did: Dictionary = l.get("did", {})
	o += int(did.has("lap") or did.has("cat")) + int(G.days.found) + int(l.has("bought") or l.has("lane")) + int(l.has("santa")) + int(l.get("rode", 0.0) > 40.0 or did.has("uni")) + int(l.has("posy")) + int(l.has("wish")) + int(l.has("waves")) + int(l.has("fight")) + int(l.has("by"))
	o += int(l.has("near")) + int(l.get("sled", 0.0) > 6.0) + int(l.get("snowmen", 0.0) > 0.0) + int(l.get("pets", 0.0) > 0.0) + int(l.get("skated", 0.0) > 60.0) + int(l.get("walked", 0.0) > 300.0); return o
func _mean(a: Array) -> float: return 0.0 if a.is_empty() else float(a.reduce(func(x: float, y: float) -> float: return x + y, 0.0)) / a.size()
func _pool() -> Dictionary: # everything there is
	var o := {"chat": 0, "say": 25, "mem": 0, "memlines": 0, "story": 0, "old": 5, "idea": Days.POOL.size(), "gift": Days.GIFTS.size(), "trinket": Days.TRINKETS.size(), "sky": 5, "keeper": Lane.SHOPS.size() * 3, "item": Goods.LIST.filter(func(z: Array) -> bool: return Goods.keeps(z)).size()}
	for f: Array in Main.FRIENDS: o.chat += f[10].size() + Friends.CHAT[f[0]].size() + Friends.CAT[f[0]].size() + Friends.CAT_NAMED[f[0]].size() + Friends.CAT_MINE[f[0]].size() + Friends.AFTER[f[0]].size(); o.mem += Friends.MEM[f[0]].size(); o.story += Friends.STORY[f[0]].size(); for k: String in Friends.MEM[f[0]]: o.memlines += Friends.MEM[f[0]][k].size()
	return o
## The last day that ends a week with seven new things or more in it.
func _dry(a: Array) -> int:
	for i in range(a.size() - 7, -1, -1): if _mean(a.slice(i, i + 7)) >= 1.0: return i + 7
	return 0
var worst := 0
func _study(kind: String) -> void:
	var N := 12; var D := 100; var all := []
	for s in N: all.append(_live(kind, D, 100 + s * 17)); await T.frames(1)
	var bin := func(key: String, a: int, b: int) -> String: return "%.2f" % _mean(all.map(func(r: Dictionary) -> float: return _mean((r[key] as Array).slice(a, b))))
	print("    == %s (%d games of %d days)" % [kind, N, D])
	print("       new things a day: days 1-7 %s, 8-14 %s, 15-21 %s, 22-35 %s, 36-60 %s, 61-100 %s" % [bin.call("news", 0, 7), bin.call("news", 7, 14), bin.call("news", 14, 21), bin.call("news", 21, 35), bin.call("news", 35, 60), bin.call("news", 60, 100)])
	print("       lines you had heard before: week 1 %s, week 2 %s, week 3 %s, week 4-5 %s, day 36-60 %s, 61-100 %s" % [bin.call("share", 0, 7), bin.call("share", 7, 14), bin.call("share", 14, 21), bin.call("share", 21, 35), bin.call("share", 35, 60), bin.call("share", 60, 100)])
	var dry := all.map(func(r: Dictionary) -> int: return _dry(r.news)); dry.sort()
	var ends := {}; for n: String in Friends.STORY: var e := all.filter(func(r: Dictionary) -> bool: return r.ends.has(n)).map(func(r: Dictionary) -> int: return r.ends[n]); e.sort(); ends[n] = "%s (%d of %d)" % [("%d-%d, median %d" % [e[0], e[-1], e[e.size() / 2]]) if e.size() else "never", e.size(), N]
	var last := all.map(func(r: Dictionary) -> int: return r.ends.values().max() if r.ends.size() == 5 else 999); last.sort()
	print("       stories end on day ", ends, "; all five by day ", last)
	print("       last day with one new thing a day (7-day mean): ", dry, "; first line said twice on day ", all.map(func(r: Dictionary) -> int: return r.first), "; most often heard line ", all.map(func(r: Dictionary) -> int: return r.top), " times; hellos that were only a wave ", all.map(func(r: Dictionary) -> int: return r.quiet), "; the evening on day ", all.map(func(r: Dictionary) -> Array: return r.eve))
	worst = all.map(func(r: Dictionary) -> int: return r.top).max()
	var ow := all.map(func(r: Dictionary) -> int: return r.owned); print("       everything owned on day ", ow, "; things owned at the end ", all.map(func(r: Dictionary) -> int: return r.own), "; earned a day %.1f; purse on day 100 " % (_mean(all.map(func(r: Dictionary) -> float: return r.earned)) / D), all.map(func(r: Dictionary) -> int: return r.purse[-1]))
	var of := {}; for r: Dictionary in all: for k: String in r.of: of[k] = maxi(of.get(k, 0), r.of[k])
	print("       the last new one of each kind, latest of all games: ", of); print("       days whose diary page leaves something out: %.0f%%" % (100.0 * _mean(all.map(func(r: Dictionary) -> float: return r.cut))))
func _top() -> void:
	var a := per_line.keys(); a.sort_custom(func(x: String, y: String) -> bool: return per_line[x] > per_line[y]); print("       heard most (last game): ", a.slice(0, 6).map(func(x: String) -> String: return "%d x %s" % [per_line[x], x]))
func t_stories_ten() -> void: print("    pool: ", _pool()); await _study("ten minutes"); _top(); T.ok(true, "measured")
func t_stories_worn() -> void: # the check itself: a hundred days of ten minutes, and no sentence is worn out
	await _study("ten minutes"); T.ok(worst <= 8 and worst > 0, "in 12 games of 100 days nobody said the same sentence more than %d times (8 is the most)" % worst)
func t_stories_all() -> void: await _study("everything"); _top(); T.ok(true, "measured")
func t_stories_fighter() -> void: await _study("only fights"); T.ok(true, "measured")
func t_stories_shopper() -> void: await _study("only shops"); T.ok(true, "measured")

# ---------------------------------------------------------------- is it true? Every check here says what ought to be so; those that fail are lines that are not true
## Of 300 mornings after the same day, on how many does somebody say this?
func _odds(log: Dictionary, n: String, bit: String) -> int:
	var f := G.friends; var hits := 0; var was := G.days.sow
	for s in 300: G.days.sow = 1000 + s * 31; f.last = {}; f.recall = {}; f.remember(log); hits += int(bit in f.recall.get(n, ""))
	G.days.sow = was; f.last = {}; f.recall = {}; return hits
func _still(x: Npc, at: Vector3) -> void: x.get_up(); x.mode = "free"; x.position = at; x.goal = at; x.act = "idle"; x.act_t = 999.0; x.hello = 999.0; x.vel = Vector3.ZERO
func _hat(x: Npc) -> int:
	var c := 0; for i in 60: c += int("The hat's still on" in G.friends._chat(x))
	return c
func t_stories_truth() -> void:
	T.fresh(); var f := G.friends; var d := G.days; var m := G.main; var p := G.player; var w := G.world; var none := func(k: int, what: String) -> void: T.ok(k == 0, "%s (said on %d of 300 mornings)" % [what, k])
	# a day with nothing in it
	var made_up := 0; for i in 40: d.turn(); m._morning(); await T.sim(0.5); d.turn(); made_up += f.recall.size(); m._morning()
	T.ok(made_up == 0, "80 days slept through: nobody makes anything up (%d lines)" % made_up)
	# sledding is not going up for the view
	T.fresh(); p.position = w.at(4.0, -52.0); m.sled.mount(p); await T.sim(9.0); if m.sled.rider: m.sled.dismount()
	T.ok(d.log.did.has("view"), "the old log would say: seen the view"); none.call(_odds(d.log, "Otis", "for the view"), "went sledding, never stopped for the view; Otis: 'You went up Big Hill for the view yesterday'")
	T.fresh(); f.npc("Otis").position = w.at(-14, 24); T.at(World.HILL_TOP.x, World.HILL_TOP.y + 3.0, 0.0); await T.sim(8.0); T.ok(_odds(d.log, "Otis", "for the view") > 250, "stood on top and looked for eight seconds: now Otis has something to say about it")
	# somebody else's lap, somebody else's snowballs
	T.fresh(); await T.crew(2); var P := G.players; for x: Npc in m.npcs: _still(x, w.at(-20 + m.npcs.find(x) * 3, 36))
	G.turn(P[1], func() -> void: m.task("cat"); m.task("lap"); for i in 3: m.on_hit(P[1], f.npc("Pip")))
	f.last = {}; f.remember(d.log); T.ok(f.others.has("1") and f.others["1"].values().any(func(l: String) -> bool: return "yesterday" in l) and f.recall.values().all(func(l: String) -> bool: return "onked" not in l), "each hears about their own day: %s" % [f.others.get("1", {})])
	G.be(P[1]); var pip1 := f.hello("Pip"); G.be(P[0]); var pip0 := f.hello("Pip"); G.home(); T.ok(pip1 != "" and pip0 == "", "Pip says it to the second player, and nothing to the first"); f.recall = {}; f.others = {}; f.aired = {}
	P[1].position = w.at(10, 40); P[0].position = w.at(0, 30); await T.sim(0.3); G.party.leave(P[1]); await T.sim(0.3); T.ok(G.players.size() == 1 and P[0].bonks == 0, "the second player did it all, and went home")
	none.call(_odds(d.log, "Juniper", "asleep on you"), "Juniper to the first player: 'fell asleep on you yesterday?'"); none.call(_odds(d.log, "Pip", "onked me") + _odds(d.log, "Pip", "You got me"), "Pip to the first player: 'You bonked me three times'")
	# two of you walk 1 km each
	T.ok(Friends.facts({"us": true, "walked": 2000.0}, "Bram").get("walked", "") == "", "two of you walk 1 km each; Bram: 'You walked %s km yesterday'" % Friends.facts({"us": true, "walked": 2000.0}, "Bram").get("walked", ""))
	# three of you, and one goes home in the middle of a match
	T.fresh(); await T.crew(3); G.cfg.rivals = false; G.cfg.game = 0; m.start_fight(); await T.sim(4.5); var bram := f.npc("Bram"); T.ok(bram in G.fight.cool_team, "with three of you Bram is a Snowcap"); G.party.leave(G.players[2]); await T.sim(0.2); G.fight.wins = [2, 0]; G.fight._finish(); await T.sim(0.2)
	none.call(_odds(d.log, "Bram", "We won"), "Bram lost, and says 'We won yesterday'"); T.ok(_odds(d.log, "Bram", "You beat us") > 60, "Bram says who beat whom"); G.fight.leave(); T.tidy()
	# a red hat that nobody saw
	T.fresh(); var s := G.santa; s.restore({}); T.at(-5, 38, PI); var wren := f.npc("Wren"); await T.sim(0.3); s.hide_at(["behind the big pine", Vector3(6, 0, -12), 0.0, Vector3(7, 0, -12), false], p); await T.sim(0.1); G.balls.spawn(wren, s.position + Vector3(0, 1.0, 5.0), Vector3(0, 0.6, -14.0)); await T.sim(0.6)
	T.ok(not d.log.has("santa"), "Wren's snowball finds the red hat, %d m behind your back" % roundi(p.position.distance_to(s.hid))); none.call(_odds(d.log, "Wren", "You saw him"), "Wren: 'You saw him behind the big pine?'"); s.morning(); s.restore({})
	T.fresh(); s.restore({}); T.at(-5, 12, 0.0, -0.02); await T.sim(0.6); s.hide_at(["behind the bakery", Vector3(-5, 0, 3.5), PI, Vector3(-3.6, 0, 3.5), false], p); await T.sim(2.4); var want := _odds(d.log, "Wren", "You saw him") + _odds(d.log, "Pip", "I KNEW IT") + _odds(d.log, "Juniper", "You saw WHO"); T.ok(d.log.get("saw", false) and want > 90, "looked straight at him: they want to know (%d of 300)" % want); s.morning(); s.restore({})
	# sitting about, without sitting
	T.fresh(); none.call(_odds({"near": {"Bram": 120.0}}, "Bram", "sitting about"), "stood near Bram for two minutes and never sat down; Bram: 'Good sitting about yesterday'")
	# a unicorn met at the far end of the lane, then straight to bed
	T.fresh(); for x: Npc in m.npcs: _still(x, w.at(-20 + m.npcs.find(x) * 3, 20))
	G.uni.restore({}); T.at(47.5, 36, 0); await T.sim(0.2); G.uni.befriend(); var near := INF; for x: Npc in m.npcs: near = minf(near, x.position.distance_to(G.uni.position))
	none.call(_odds(d.log, "Otis", "stood next to me") + _odds(d.log, "Juniper", "in my pocket"), "nobody was within %d m of the unicorn; 'stood next to me', 'put its nose in my pocket'" % roundi(near)); G.uni.restore({})
	# Wren, chapter three, told by the pond
	T.fresh(); f.st.Wren = {"i": 2, "s": "open", "day": 0, "v": 0}; T.ok(not Friends.STORY.Wren[2].say.any(func(l: String) -> bool: return "You did" in l), "heard anywhere, without ever having seen a practice throw: %s" % [Friends.STORY.Wren[2].say])
	# Juniper's snowman, two weeks later
	T.fresh(); f.choice = "kept"; f.due = true; f._gift_snowman(); var jun := f.npc("Juniper"); f.st.Juniper = {"i": 4, "s": "end", "day": 1, "v": 0}
	T.ok(_hat(jun) > 0, "Juniper walks past the snowman"); for i in 13: G.builds.restore([[-20.0 + i * 2.0, 34.0, 0.0, 0.5, 0.38, 0.28]])
	G.builds.night(); await T.frames(2); var left := _hat(jun); T.ok(left == 0, "thirteen snowmen later it is gone, and nobody says 'The hat's still on' (%d)" % left)
	# the second flower
	T.fresh(); var x2 := f.npc("Wren"); G.goods.posies = 1; G.goods.give_posy(x2); d.turn(); G.goods.posies = 1; G.goods.give_posy(x2); none.call(_odds(d.log, "Wren", "Nobody ever gave me a flower before"), "the second flower for Wren; 'Nobody ever gave me a flower before'")
	# blue sky at night
	T.fresh(); while d.sky_of(d.n) != "clear" or d.n == 1: d.n += 1
	w.air = d.sky(); w.set_time(0.64); await T.sim(0.2); for x: Npc in m.npcs: _still(x, w.at(-20 + m.npcs.find(x) * 3, 36)); f.st[x.kname].s = "rest"
	f.recall = {}; bram._hailed = false; bram.position = w.at(6, 30); bram.goal = bram.position; bram.hello = 0.0; T.at(6, 32, 0); w.set_time(0.64); await T.sim(0.3); var said: String = G.ui.bubbles[bram].s if G.ui.bubbles.has(bram) else "nothing"; T.ok("Blue sky" not in said, "night is %.1f, and Bram says: %s" % [w.night, said])
	# what they go on saying when it is no longer so
	T.fresh(); for n: String in f.st: f.st[n].i = Friends.STORY[n].size(); f.st[n].s = "end"
	G.goods.use["d_hat"] = true; var o := {}; for i in 400: for n: String in ["Otis", "Pip"]: var l := f._chat(f.npc(n)); o[l] = int(o.get(l, 0)) + 1
	T.ok(o.has("Biscuit has a HAT! I SAID he should! I SAID so!"), "but Pip has noticed the hat"); T.ok(not o.has("I lost a mitten. Then I lost seven more."), "Otis has told you the mittens were never lost, and still says so (%d of 400 chats)" % o.get("I lost a mitten. Then I lost seven more.", 0)); T.ok(not o.has("Can Biscuit wear a hat? He should."), "Biscuit wears the hat, and Pip still asks (%d of 400)" % o.get("Can Biscuit wear a hat? He should.", 0)); G.goods.use = {}
	T.fresh(); G.uni.title = ""; f.recall = {}; f.last = {}; f.remember({"rode": 400.0}); var stale: Array = f.recall.values(); G.uni.christen("Comet"); T.ok(not f.recall.values().any(func(l: String) -> bool: return "the unicorn" in l), "named this morning, still: %s" % [stale]); G.uni.restore({})
func t_stories_words() -> void: # nothing broken in any sentence, whatever was bought or done
	T.fresh(); var f := G.friends; var bad := {}; var rx := RegEx.create_from_string("(?i)the the |the what the|the how the|the lantern lane|(?-i)for biscuit|\\{|null|  ")
	for q: Array in Goods.LIST: if Goods.keeps(q): for n: String in ["Bram", "Pip"]:
		f.last = {}; f.recall = {}; var x: String = Friends.facts({"bought": q[2]}, n).bought; var l: String = Friends._cap((Friends.MEM[n].bought[0] as String).replace("{x}", x)); if rx.search(l): bad[l] = 1
	T.ok(bad.is_empty(), "%d broken sentences about things bought: %s" % [bad.size(), bad.keys()])
	G.days.log = {"bought": "Lantern Lane"}; T.ok(not "Lantern Lane from Lantern Lane." in " ".join(G.days.story()), "the diary: %s" % [G.days.story()])
	R.seed = 5; bad = {}; var lines := 0
	for i in 4000: # any day anybody could have
		var did := {}; for k: String in ["ding", "bigpine", "hiss", "trees", "angel", "stars", "view", "bench", "fetch", "wall", "bigball", "cocoa", "mittens", "cat", "lap", "uni"]: if R.randf() < 0.3: did[k] = R.randi_range(1, 9)
		var log := {"did": did}; for q: Array in [["walked", 9000.0], ["skated", 3000.0], ["sled", 19.0], ["snowmen", 4.0], ["pets", 20.0], ["rode", 4000.0]]: if R.randf() < 0.4: log[q[0]] = R.randf() * q[1]
		if R.randf() < 0.4: log.by = {["Juniper", "Bram", "Wren", "Otis", "Pip"][R.randi() % 5]: float(R.randi_range(1, 30))}
		if R.randf() < 0.3: log.fight = [R.randi() % 3, R.randi() % 3]
		if R.randf() < 0.3: log.gift = Days.GIFTS.keys()[R.randi() % 8]
		G.days.sow = i; f.last = {}; f.recall = {}; f.remember(log); for l: String in f.recall.values(): lines += 1; if rx.search(l) or RegEx.create_from_string("\\b(0|1) metres|\\b(0|1) times").search(l): bad[l] = 1
	T.ok(bad.is_empty(), "%d lines about 4000 made-up days, none half filled: %s" % [lines, bad.keys().slice(0, 4)]); G.days.sow = 7
	var deaf := []; for n: String in Friends.MEM: var got := Friends.facts({"kettle": {"wave": 6, "with": ["Juniper", "Bram"]}, "lane": true, "catches": 4.0}, n); if not got.keys().any(func(k: String) -> bool: return Friends.MEM[n].has(k)): deaf.append(n)
	T.ok(deaf.is_empty(), "six waves, four catches and a walk down the lane, and nothing to say about it: %s" % [deaf])
	var sum := 0; var most := 0; var once := []; for q: Array in Goods.LIST: if Goods.keeps(q): sum += q[3]; most = maxi(most, q[3])
	var cap := 0; for k: String in Goods.PAY: if k != "mittens": cap += Goods.PAY[k][0] * mini(Goods.PAY[k][1], 5 if k == "line" else 99)
	print("    economy: %d things to keep cost %d cones, dearest %d; most a day can pay %d + 10 under the pines, of which santa %d" % [Goods.LIST.filter(func(q: Array) -> bool: return Goods.keeps(q)).size(), sum, most, cap, Goods.PAY.santa[0] * Goods.PAY.santa[1]])

## Old saves: what they do not know for certain is not said, and lines made by an older game are made again.
func t_stories_oldsave() -> void:
	T.fresh(); var f := G.friends; var d := G.days; var log := {"did": {"view": 2, "sled": 2, "uni": 1, "angel": 1}, "sled": 13.0, "rode": 500.0, "santa": "behind the fountain", "near": {"Bram": 200.0}}
	var talk := {}; for i in 200: d.sow = 50 + i; f.last = {}; f.tired = {}; f.remember(log); for l: String in f.recall.values(): talk[l] = 1
	T.ok(talk.size() > 3 and talk.keys().all(func(l: String) -> bool: return "for the view" not in l and "saw" not in l.to_lower() and "waved a spoon" not in l and "raced you" not in l and "next to me" not in l and "my pocket" not in l), "a log from 3.7: %d different lines, all of them certain" % talk.size())
	log.us = true; f.remember(log); T.ok(f.recall.is_empty() and f.others.is_empty(), "a day with several of you and no names in it: nobody guesses whose day it was"); T.ok(f._best("Pip")[0] == 0, "nor whose record")
	d.sow = 7; d.n = 5; d.book = [{"n": 4, "sky": "soft", "did": [], "lines": [], "log": {"did": {"view": 1, "ding": 1}, "sled": 12.0}}]; var s := f.dump().duplicate(true); for k in ["v", "others", "src", "tired", "olds", "man", "eve", "blue"]: s.erase(k)
	s.recall = {"Otis": "You went up Big Hill for the view yesterday. Most people only go up to come down.", "Wren": "You rang the bell with a snowball yesterday. I heard it from HOME."}; s.aired = {}; f.reset(); f.restore(s)
	T.ok("for the view" not in f.hello("Otis"), "a line that an older game had ready is made again"); T.ok(f.hello("Wren") != "", "and what is true is still said: %s" % f.recall.get("Wren"))
	for n: String in Friends.STORY: s.st[n] = {"i": Friends.STORY[n].size(), "s": "end", "day": 3, "v": 0}
	f.reset(); f.restore(s); T.ok(f.eve.s == "open" and f.ready(f.npc("Juniper")), "all five stories told long ago: Juniper has something to ask"); T.fresh()

# ---------------------------------------------------------------- the evening with everybody
func _all_told(day: int, choice: String) -> void:
	T.fresh(); var f := G.friends; for n: String in Friends.STORY: f.st[n] = {"i": Friends.STORY[n].size(), "s": "end", "day": day - 1, "v": 0}
	f.choice = choice; G.days.n = day - 1; G.days.turn(); G.main._morning(); await T.sim(0.2)
func _tap(p: Player, want: String) -> bool: # presses what the prompt offers, if it is that
	var o := []; G.turn(p, func() -> void: o.append(G.main.options())); if o[0].size() < 3 or not (o[0][1] as String).begins_with(want): return false
	G.turn(p, o[0][2]); return true
## One whole evening and the morning after, by doing it.
func _evening(many: int, day: int, choice: String, save := false, away := false) -> void:
	var f := G.friends; var d := G.days; var m := G.main; var w := G.world; var e := f.eve; var tag := "%d of you, day %d, %s%s%s" % [many, day, choice, ", saved" if save else "", ", walked off" if away else ""]
	await _all_told(day, choice); if many > 1: await T.crew(many)
	var P := G.players; var jun := f.npc("Juniper"); var ok1: bool = e.s == "open" and f.ready(jun); P[0].position = jun.position + Vector3(1.2, 0, 1.2); await T.sim(0.1); f.talk(jun); for i in 6: await T.sim(0.5); if f.more(): f.next()
	T.ok(ok1 and e.s == "want" and f.favours().size() == 1 and "seat" in f.note("Juniper"), "%s: Juniper asks everybody to the fire" % tag); f.stop()
	if save: # close the game, open it again
		m.save_path = "user://probe_evening.cfg"; m.bot = false; m.save_game(); m.bot = true; f.reset(); d.turned = 0; m._load(); d.restore(m._saved_day); f.restore(m._saved_friends); T.ok(e.s == "want" and d.n == day and m.store.odd == 0, "%s: the save knows about it" % tag)
	T.spread(-9.0, 11.0); await T.sim(20.0); T.ok(not e.on() and m.npcs.any(func(n: Npc) -> bool: return n.mode != "sit"), "%s: by day everybody does as they please" % tag)
	w.set_time(0.64); var secs := 0; for i in 90: await T.sim(1.0); secs = i + 1; if m.npcs.all(func(n: Npc) -> bool: return n.mode == "sit" and n.act == "post"): break
	var free := range(8).filter(func(i: int) -> bool: return not m.npcs.any(func(n: Npc) -> bool: return n.seat == i)); T.ok(m.npcs.all(func(n: Npc) -> bool: return n.mode == "sit") and free.size() >= P.size() and f.posted(jun), "%s: all five at the fire after %d s, %d seats free %s" % [tag, secs, free.size(), m.npcs.filter(func(n: Npc) -> bool: return n.mode != "sit" or n.act != "post").map(func(n: Npc) -> String: return "%s %s %s at %s to %s, stuck %.1f, %.1f m" % [n.kname, n.mode, n.act, n.position.snappedf(0.1), n.goal.snappedf(0.1), n.stuck, G.flat(n.goal - n.position).length()])])
	if many == 1 and choice == "kept" and not away: await T.sim(60.0); T.ok(e.s == "want" and m.npcs.all(func(n: Npc) -> bool: return n.mode == "sit"), "%s: nobody minds waiting" % tag)
	for i in P.size(): var s := w.seats[free[i]]; P[i].mode = "free"; P[i].position = w.at(s.x * 1.12, s.z * 1.12); P[i].cam_yaw = G.yaw_of(-s); P[i].vel = Vector3.ZERO; T.ok(_tap(P[i], "Sit by the fire"), "%s: a seat for number %d" % [tag, i + 1]); await T.sim(0.2)
	for i in 80: await T.sim(0.1); if e.talking(): break
	T.ok(e.talking() and e._stump != null and P.all(func(p: Player) -> bool: return p.mug > 0.0), "%s: it begins, everybody has a mug, and Pip has a stump to sit on" % tag); var told := f.lines.duplicate(); var heard := {}; var bad := []; var speakers := {}; var up := false
	for i in 60:
		if f.kind != "evening": break
		heard[f.k] = 1; speakers[f.who.kname] = 1; var b: String = G.ui.bubbles[f.who].s if G.ui.bubbles.has(f.who) else ""; if b == "" or "{" in b or "|" in b or b.length() > 76: bad.append([f.k, b])
		if away and not up and f.k == 6: # somebody has to go indoors for a moment
			up = true; P[0].stand_up(); P[0].position = w.at(0, 16); await T.sim(0.5); T.ok(f.who == null and e.s == "want" and e.at == 6, "%s: get up in the middle, and it waits" % tag); await T.sim(3.0); var s := w.seats[free[0]]; P[0].position = w.at(s.x * 1.12, s.z * 1.12); _tap(P[0], "Sit by the fire"); await T.sim(3.0); T.ok(e.talking() and f.k == 6, "%s: and goes on where it was (%d)" % [tag, f.k])
		await T.sim(0.5); _tap(f.talker, "Go on")
	T.ok(bad.is_empty() and heard.size() >= told.size() - 1 and speakers.size() == 5, "%s: %d lines from all five %s" % [tag, told.size(), bad]); var text := " ".join(told); T.ok(("built Otis a snowman" in text) == (choice == "told") and ("winter." in text) == (choice == "kept") and Lines.MUGS[many - 1] + " mugs" in text, "%s: Juniper remembers your answer, and Bram counted the mugs" % tag)
	T.ok(e.s == "done" and d.turned == day + 1 and d.sky_of(day + 1) == "first" and Days.FORECAST[d.sky_of(day + 1)] != "" and d.story().any(func(l: String) -> bool: return "round one fire" in l) and w.lanterns.size() >= 20, "%s: it is in the diary, and tomorrow will be softer" % tag); await T.sim(4.0); T.ok(f.favours().is_empty(), "%s: off the list" % tag)
	# the morning after
	G.builds.restore([[-20.0, 30.0, 0.0, 0.5, 0.38, 0.28]]); var men := G.builds.piles.size(); var own := G.goods.own.size(); f.stop(); d.turn(); m._morning(); await T.sim(0.3); var t := d.turning
	T.ok(d.sky().name == "First light" and w.air.warm > 0.0 and t.beds.size() >= 4 and t.mitten.visible and G.builds.piles.size() == men and G.goods.own.size() == own and f.finished("Pip"), "%s: first light, %d beds of snowdrops, a mitten on the gatepost, and everything is still there" % [tag, t.beds.size()])
	T.ok(t.beds.all(func(b: Node3D) -> bool: return not w.on_pond(b.get_child(0).position.x, b.get_child(0).position.z)) and f.recall.values().size() >= 4, "%s: friends about yesterday: %s" % [tag, f.recall.values().slice(0, 2)])
	for p in P: p.mode = "free"; p.position = w.at(t.post.x + 0.6, t.post.z + 0.7); p.vel = Vector3.ZERO; T.ok(_tap(p, "Take the blue mitten") and p.peg in e.blue, "%s: one for %s" % [tag, p.kname]); p.position = w.at(12, 30)
	T.ok(not t.mitten.visible, "%s: everybody has one" % tag); P[0].position = w.at(t.post.x + 0.6, t.post.z + 0.7); T.ok(_tap(P[0], "Hang the mitten back") and t.mitten.visible and not P[0].peg in e.blue, "%s: and it can be hung back" % tag)
	if save: m.bot = false; m.save_game(); m.bot = true; var was := [d.turned, e.s, e.blue.duplicate()]; f.reset(); d.turned = 0; m._load(); d.restore(m._saved_day); f.restore(m._saved_friends); T.ok([d.turned, e.s, e.blue] == was and m.store.odd == 0 and d.sky().name == "First light", "%s: all of it is in the save" % tag); T.ok(e.s == "done", "%s: nobody asks twice" % tag); m.save_path = "user://hollow.cfg"; for q in DirAccess.get_files_at("user://"): if q.begins_with("probe_evening"): DirAccess.remove_absolute("user://" + q)
	if many > 1: T.tidy()
	T.fresh()
func t_stories_evening() -> void: await _evening(1, 9, "told", true); await _evening(1, 90, "kept", false, true)
func t_stories_couch() -> void: await _evening(2, 90, "kept", true); await _evening(4, 9, "told"); await _evening(3, 90, "told")
func t_stories_after() -> void: # the days after it: six kinds of weather, a little longer, and life goes on
	await _all_told(12, "kept"); var d := G.days; var f := G.friends; f.eve.s = "want"; f.eve.finish(); var skies := []; var bad := 0; var ahead := ""; var beds := []; var snow := G.world.top(0.0, 14.0)
	for i in 40: ahead = d.sky_of(d.n + 1); d.turn(); G.main._morning(); await T.frames(1); skies.append(d.sky_of(d.n)); bad += int(skies.back() != ahead) + int(skies.size() > 1 and skies[-1] == skies[-2]) + int(not d.sky().has("warm")); beds.append(d.turning.beds.size())
	T.ok(skies[0] == "first" and bad == 0 and Days.SKY.keys().all(func(k: String) -> bool: return skies.count(k) >= 5) and skies.count("first") >= 6, "forty days on: all six weathers, every forecast right (%s)" % [skies.slice(0, 8)]); T.ok(beds[0] >= 4 and beds[-1] == Turning.SPOTS.size(), "snowdrops: %d beds, then %d" % [beds[0], beds[-1]]); T.ok(is_equal_approx(d.longer(), 1.25) and G.world.top(0.0, 14.0) == snow, "a day is a quarter longer, and the snow has stayed"); T.ok(d.today.size() == 5 and d.gift != "", "lists and surprises go on")
	T.fresh(); T.ok(d.turned == 0 and d.sky_of(1) == "soft" and not d.turning.mitten.visible and d.turning.beds.is_empty(), "a new game starts in deep winter")

func s_stories_evening() -> void:
	await _all_told(12, "kept"); G.cat.restore({"trust": 2, "title": "Dusk", "met": true}); var f := G.friends; f.eve.s = "want"; G.cfg.time = 3; G.world.set_time(0.64); var p := G.player; T.at(3.0, 9.0, 0.2)
	for i in G.main.npcs.size(): var n: Npc = G.main.npcs[i]; f.eve.place(n); n.position = n.goal
	await T.sim(1.0); var s := G.world.seats[1]; p.position = G.world.at(s.x * 1.12, s.z * 1.12); p.sit_at(s, -s); await T.sim(2.0); f.eve.at = 0; for i in 12: if f.k < 11: f.next(); await T.sim(0.2)
	await T.sim(1.2); G.main.state = "x"; G.main.photo = true; G.cam.fov = 46.0; G.cam.global_transform = Transform3D(Basis(), G.world.at(3.6, 7.4, 2.7)).looking_at(Vector3(-0.3, 0.75, 0.0)); await T.frames(3)
func s_stories_morning() -> void:
	await _all_told(12, "kept"); var f := G.friends; f.eve.s = "want"; f.eve.finish(); G.days.turn(); G.main._morning(); G.main.photo = true; await T.sim(1.5); G.main.state = "x"; var q := G.days.turning.post; G.cam.fov = 44.0; G.cam.global_transform = Transform3D(Basis(), q + Vector3(2.5, 1.45, -2.2)).looking_at(q + Vector3(-0.3, 0.75, 0.6)); await T.frames(3)
func s_stories_drops() -> void:
	await _all_told(12, "kept"); var f := G.friends; f.eve.s = "want"; f.eve.finish(); G.days.turn(); G.main._morning(); G.main.photo = true; var b: Node3D = G.days.turning.beds[1].get_child(0); T.at(b.position.x + 0.5, b.position.z - 2.4, PI, -0.35); await T.sim(1.2); G.main.state = "x"; G.cam.fov = 40.0; G.cam.global_transform = Transform3D(Basis(), b.position + Vector3(0.9, 0.55, -1.7)).looking_at(b.position + Vector3(0.0, 0.12, 0.2)); await T.frames(3)
func s_stories_wake() -> void: # what you see when you wake up on that morning
	await _all_told(12, "kept"); var f := G.friends; f.eve.s = "want"; f.eve.finish(); G.days.turn(); G.main._morning(); G.main.photo = true; G.dog.position = G.world.at(8, 26); await T.sim(1.5); G.player.cam_yaw += 0.55; await T.sim(0.6)
func t_stories_real() -> void: # a real match and a real evening at the kettle, from the bell to the log
	for game in 3:
		T.fresh(); G.cfg.game = game; G.main.start_fight(); await T.sim(4.5); var fi := G.fight; var us: Array = fi.warm_team.filter(func(k: Kid) -> bool: return k is Npc).map(func(k: Kid) -> String: return k.kname)
		if game < 2: fi.wins = [2, 1]
		else: fi.waves.n = 5
		G.days.about("caught", "You"); fi._finish(); await T.sim(0.2); var mine := G.days.mine(); fi.leave(); G.days.turn(); var log: Dictionary = G.days.book[-1].log; var ok: bool = not log.has("who") and log.get("one", "") == "0"
		for n: String in Friends.STORY:
			var f := Friends.facts(log, n); var with: bool = n in us; var key: String = "" if game == 2 else ("won" + ("" if with == (n in ["Juniper", "Bram"]) else "2")); ok = ok and f.has("caught") and (f.has("waves" if with else "waves2") if game == 2 else f.has(key) or not n in mine.side.against + mine.side.with)
		T.ok(ok, "real fight, game %d with %s: the log knows who stood where (%s)" % [game, us, mine.get("side", mine.get("kettle"))])
	G.cfg.game = 0; T.fresh()
