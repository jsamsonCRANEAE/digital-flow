extends RefCounted
## What makes week three as warm as day one: measured, and the lines that are not true.
## groups: 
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
func _tpl(n: String, key: String, said: String) -> String:
	for i in Friends.MEM[n][key].size(): var l: String = Friends.MEM[n][key][i]; var big := ""; for q in l.split("{"): var z := q.get_slice("}", 1) if "}" in q else q; if z.length() > big.length(): big = z
	return "mem:%s:%s" % [n, key]
func _greet(x: Npc) -> void:
	var f := G.friends; var n := x.kname; var y := f.hello(n)
	if y != "": _line(n, "mem:%s:%s" % [n, f.last[n][0]], y); x._hailed = true; return
	if G.days.n > 1 and not x._hailed: var sk := G.days.sky_of(G.days.n); _line(n, "say:%s:%s" % [sk, n], Days.SAY[sk][n]); x._hailed = true; G.main.task("hello"); return
	var c := f._chat(x); _line(n, "old:" + n if c == f.old(n) else "chat:%s:%s" % [n, c], c)
	if not x._hailed: x._hailed = true; G.main.task("hello")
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
		"ride": d.tally("rode", R.randf_range(60, 700))
		"cat": if R.randf() < 0.5: G.main.task("lap")
	if what == "fight": _fight(); return
	if what != "dog": G.main.task(what)
func _fight() -> void:
	var w := R.randf() < 0.55; if R.randf() < 0.25: G.days.log.waves = R.randi_range(2, 6)
	else:
		G.days.log.fight = [2, R.randi() % 2] if w else [R.randi() % 2, 2]
		for n: String in ["Wren", "Otis", "Pip"]: for i in R.randi_range(0, 5): G.days.about("by", n); if G.days.log.by[n] == 1.0: G.main.task("bonk")
	G.main.task("fight")
func _live(kind: String, days: int, sd: int) -> Dictionary:
	var q: Dictionary = KINDS[kind]; T.fresh(); seed(sd); R.seed = sd; var d := G.days; var f := G.friends; var g := G.goods; d.sow = sd * 7919 + 1
	seen = {}; per_line = {}; twice = 0; first_twice = 0; news = []; news_of = {}; g.own = {}; g.use = {}; g.cones = Goods.START; g.paid = {}; g.been = true; g.posies = 0; g.given = {}; G.uni.met = false; G.uni.title = ""; G.cat.trust = 0; G.cat.title = ""; f._bag = {}; G.santa.restore({})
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
		if int(q.fights) >= 1 and R.randf() < 0.5: G.main.task("catch")
		for i in q.wild: g.earn(1)
		if d.n <= 12 and kind != "only fights" and G.main.count("mittens") < 8 and R.randf() < 0.7: G.main.task("mittens")
		for i in int(q.santa) + int(R.randf() < fmod(q.santa, 1.0)): d.log.santa = "behind a pine"; g.pay("santa"); G.santa.finds += 1; _new("santa:%d" % mini(3, G.santa.finds))
		# friends
		for n: String in Friends.STORY: if R.randf() < 0.5: d.about("near", n, R.randf_range(20, 160))
		for x: Npc in G.main.npcs: if f.st[x.kname].s == "open" and R.randf() < q.story or x.kname == "Otis" and f.wants("Juniper") == "ask" and R.randf() < q.favour: _talk(x)
		for n: String in Friends.STORY: if f.wants(n) not in ["", "ask"] and R.randf() < q.favour: f.st[n].s = "open"; g.pay("story"); if R.randf() < q.story: _talk(f.npc(n))
		for i in q.hello + q.talk: _greet(G.main.npcs.pick_random())
		for n: String in Friends.STORY: if f.finished(n) and not ends.has(n): ends[n] = d.n
		# the Lane
		if R.randf() < q.lane:
			G.main.task("lane"); d.log["lane"] = true; if not G.uni.met: G.uni.met = true; _new("uni"); G.uni.title = "Comet"; d.mark("uni")
			for s in (12 if kind == "only shops" else 3): var id: String = Goods.SHOP.keys().pick_random(); var li: String = Goods.SHOP[id][2][(d.n + 1 + absi(hash(id))) % 3]; _new("keeper:" + li)
			var shelf: Array = keep.filter(func(z: Array) -> bool: return not g.own.has(z[0])); shelf.sort_custom(func(a: Array, b: Array) -> bool: return a[3] < b[3])
			var bought := 0
			while not shelf.is_empty() and bought < (1 if kind == "ten minutes" else 3):
				var can: Array = shelf.filter(func(z: Array) -> bool: return z[3] <= g.cones); if can.is_empty(): break
				var z: Array = can.pick_random(); g.cones -= z[3]; spent += z[3]; g.own[z[0]] = true; d.log["bought"] = z[2]; shelf.erase(z); bought += 1; _new("item:" + z[0])
			if shelf.is_empty() and all_owned == 0: all_owned = d.n
		if G.cat.trust == 0 and d.n > 3 and R.randf() < 0.4 and kind in ["everything", "ten minutes"]: G.cat.trust = 1; _new("cat")
		elif G.cat.trust == 1 and R.randf() < 0.3: G.cat.trust = 2; G.cat.title = "Mitten"; _new("cat:lap")
		earned += g.cones - c0 + spent; purse.append(g.cones); news.append(fresh_today); share.append(float(twice - t0) / maxf(1.0, lines_today))
		var full := _whole_story(); diary_days += 1; diary_lost += int(full > 6)
		d.turn(); g.paid = {}; g.given = {}
	return {"ends": ends, "first": first_twice, "owned": all_owned, "own": g.own.size(), "earned": earned, "purse": purse, "news": news, "share": share, "top": per_line.values().max() if per_line.size() else 0, "lines": per_line.size(), "of": news_of.duplicate(), "cut": float(diary_lost) / diary_days, "seen": seen.size()}
## How long the page would be if nothing were left out.
func _whole_story() -> int:
	var l := G.days.log; var o: int = (l.get("heard", []) as Array).size(); var did: Dictionary = l.get("did", {})
	o += int(did.has("lap") or did.has("cat")) + int(G.days.found) + int(l.has("bought") or l.has("lane")) + int(l.has("santa")) + int(l.get("rode", 0.0) > 40.0 or did.has("uni")) + int(l.has("posy")) + int(l.has("wish")) + int(l.has("waves")) + int(l.has("fight")) + int(l.has("by"))
	o += int(l.has("near")) + int(l.get("sled", 0.0) > 6.0) + int(l.get("snowmen", 0.0) > 0.0) + int(l.get("pets", 0.0) > 0.0) + int(l.get("skated", 0.0) > 60.0) + int(l.get("walked", 0.0) > 300.0); return o
func _mean(a: Array) -> float: return 0.0 if a.is_empty() else float(a.reduce(func(x: float, y: float) -> float: return x + y, 0.0)) / a.size()
func _pool() -> Dictionary: # everything there is
	var o := {"chat": 0, "say": 25, "mem": 0, "memlines": 0, "story": 0, "old": 5, "idea": Days.POOL.size(), "gift": Days.GIFTS.size(), "trinket": Days.TRINKETS.size(), "sky": 5, "keeper": 36, "item": Goods.LIST.filter(func(z: Array) -> bool: return Goods.keeps(z)).size()}
	for f: Array in Main.FRIENDS: o.chat += f[10].size() + Friends.CHAT[f[0]].size() + Friends.CAT[f[0]].size() + Friends.CAT_NAMED[f[0]].size() + Friends.CAT_MINE[f[0]].size() + Friends.AFTER[f[0]].size(); o.mem += Friends.MEM[f[0]].size(); o.story += Friends.STORY[f[0]].size(); for k: String in Friends.MEM[f[0]]: o.memlines += Friends.MEM[f[0]][k].size()
	return o
## The last day that ends a week with seven new things or more in it.
func _dry(a: Array) -> int:
	for i in range(a.size() - 7, -1, -1): if _mean(a.slice(i, i + 7)) >= 1.0: return i + 7
	return 0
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
	print("       last day with one new thing a day (7-day mean): ", dry, "; first line said twice on day ", all.map(func(r: Dictionary) -> int: return r.first), "; most often heard line ", all.map(func(r: Dictionary) -> int: return r.top), " times")
	var ow := all.map(func(r: Dictionary) -> int: return r.owned); print("       everything owned on day ", ow, "; things owned at the end ", all.map(func(r: Dictionary) -> int: return r.own), "; earned a day %.1f; purse on day 100 " % (_mean(all.map(func(r: Dictionary) -> float: return r.earned)) / D), all.map(func(r: Dictionary) -> int: return r.purse[-1]))
	var of := {}; for r: Dictionary in all: for k: String in r.of: of[k] = maxi(of.get(k, 0), r.of[k])
	print("       the last new one of each kind, latest of all games: ", of); print("       days whose diary page leaves something out: %.0f%%" % (100.0 * _mean(all.map(func(r: Dictionary) -> float: return r.cut))))
func _top() -> void:
	var a := per_line.keys(); a.sort_custom(func(x: String, y: String) -> bool: return per_line[x] > per_line[y]); print("       heard most (last game): ", a.slice(0, 6).map(func(x: String) -> String: return "%d x %s" % [per_line[x], x]))
func t_stories_ten() -> void: print("    pool: ", _pool()); await _study("ten minutes"); _top(); T.ok(true, "measured")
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
func t_stories_truth() -> void:
	T.fresh(); var f := G.friends; var d := G.days; var m := G.main; var p := G.player; var w := G.world; var none := func(k: int, what: String) -> void: T.ok(k == 0, "%s (said on %d of 300 mornings)" % [what, k])
	# a day with nothing in it
	var made_up := 0; for i in 40: d.turn(); m._morning(); await T.sim(0.5); d.turn(); made_up += f.recall.size(); m._morning()
	T.ok(made_up == 0, "80 days slept through: nobody makes anything up (%d lines)" % made_up)
	# sledding is not going up for the view
	T.fresh(); p.position = w.at(4.0, -52.0); m.sled.mount(p); await T.sim(9.0); if m.sled.rider: m.sled.dismount()
	none.call(_odds(d.log, "Otis", "for the view"), "went sledding, never stopped for the view; Otis: 'You went up Big Hill for the view yesterday'")
	# somebody else's lap, somebody else's snowballs
	T.fresh(); await T.crew(2); var P := G.players; for x: Npc in m.npcs: _still(x, w.at(-20 + m.npcs.find(x) * 3, 36))
	G.turn(P[1], func() -> void: m.task("cat"); m.task("lap"); for i in 3: m.on_hit(P[1], f.npc("Pip")))
	P[1].position = w.at(10, 40); P[0].position = w.at(0, 30); await T.sim(0.3); G.party.leave(P[1]); await T.sim(0.3); T.ok(G.players.size() == 1 and P[0].bonks == 0, "the second player did it all, and went home")
	none.call(_odds(d.log, "Juniper", "asleep on you"), "Juniper to the first player: 'fell asleep on you yesterday?'"); none.call(_odds(d.log, "Pip", "onked me") + _odds(d.log, "Pip", "You got me"), "Pip to the first player: 'You bonked me three times'")
	# two of you walk 1 km each
	T.ok(Friends.facts({"us": true, "walked": 2000.0}, "Bram").get("walked", "") == "", "two of you walk 1 km each; Bram: 'You walked %s km yesterday'" % Friends.facts({"us": true, "walked": 2000.0}, "Bram").get("walked", ""))
	# three of you, and one goes home in the middle of a match
	T.fresh(); await T.crew(3); G.cfg.rivals = false; G.cfg.game = 0; m.start_fight(); await T.sim(4.5); var bram := f.npc("Bram"); T.ok(bram in G.fight.cool_team, "with three of you Bram is a Snowcap"); G.party.leave(G.players[2]); await T.sim(0.2); G.fight.wins = [2, 0]; G.fight._finish(); await T.sim(0.2)
	none.call(_odds(d.log, "Bram", "We won"), "Bram lost, and says 'We won yesterday'"); G.fight.leave(); T.tidy()
	# a red hat that nobody saw
	T.fresh(); var s := G.santa; s.restore({}); T.at(-5, 38, PI); var wren := f.npc("Wren"); await T.sim(0.3); s.hide_at(["behind the big pine", Vector3(6, 0, -12), 0.0, Vector3(7, 0, -12), false], p); await T.sim(0.1); G.balls.spawn(wren, s.position + Vector3(0, 1.0, 5.0), Vector3(0, 0.6, -14.0)); await T.sim(0.6)
	T.ok(not d.log.has("santa"), "Wren's snowball finds the red hat, %d m behind your back" % roundi(p.position.distance_to(s.hid))); none.call(_odds(d.log, "Wren", "You saw him"), "Wren: 'You saw him behind the big pine?'"); s.morning(); s.restore({})
	# sitting about, without sitting
	T.fresh(); none.call(_odds({"near": {"Bram": 120.0}}, "Bram", "sitting about"), "stood near Bram for two minutes and never sat down; Bram: 'Good sitting about yesterday'")
	# a unicorn met at the far end of the lane, then straight to bed
	T.fresh(); for x: Npc in m.npcs: _still(x, w.at(-20 + m.npcs.find(x) * 3, 20))
	G.uni.restore({}); T.at(47.5, 36, 0); await T.sim(0.2); G.uni.befriend(); var near := INF; for x: Npc in m.npcs: near = minf(near, x.position.distance_to(G.uni.position))
	none.call(_odds(d.log, "Otis", "stood next to me") + _odds(d.log, "Juniper", "in my pocket"), "nobody was within %d m of the unicorn; 'stood next to me', 'put its nose in my pocket'" % roundi(near)); G.uni.restore({})
	# Wren, chapter three, told by the pond
	T.fresh(); f.st.Wren = {"i": 2, "s": "open", "day": 0, "v": 0}; T.ok(not Friends.STORY.Wren[2].say.any(func(l: String) -> bool: return "You did" in l), "heard anywhere, without ever having seen a practice throw: %s" % [Friends.STORY.Wren[2].say])
	# Juniper's snowman, two weeks later
	T.fresh(); f.choice = "kept"; f.due = true; f._gift_snowman(); var gift: Builds.Pile = G.builds.piles[-1]; for i in 13: G.builds.restore([[-20.0 + i * 2.0, 34.0, 0.0, 0.5, 0.38, 0.28]])
	G.builds.night(); await T.frames(2); T.ok(is_instance_valid(gift) and gift in G.builds.piles, "thirteen snowmen later Juniper's is still there; Juniper: 'I walked past the snowman. The hat's still on.'")
	# the second flower
	T.fresh(); var x2 := f.npc("Wren"); G.goods.posies = 1; G.goods.give_posy(x2); d.turn(); G.goods.posies = 1; G.goods.give_posy(x2); none.call(_odds(d.log, "Wren", "Nobody ever gave me a flower before"), "the second flower for Wren; 'Nobody ever gave me a flower before'")
	# blue sky at night
	T.fresh(); while d.sky_of(d.n) != "clear" or d.n == 1: d.n += 1
	w.air = d.sky(); w.set_time(0.64); await T.sim(0.2); for x: Npc in m.npcs: _still(x, w.at(-20 + m.npcs.find(x) * 3, 36)); f.st[x.kname].s = "rest"
	f.recall = {}; bram._hailed = false; bram.position = w.at(6, 30); bram.goal = bram.position; bram.hello = 0.0; T.at(6, 32, 0); w.set_time(0.64); await T.sim(0.3); var said: String = G.ui.bubbles[bram].s if G.ui.bubbles.has(bram) else "nothing"; T.ok("Blue sky" not in said, "night is %.1f, and Bram says: %s" % [w.night, said])
	# what they go on saying when it is no longer so
	T.fresh(); for n: String in f.st: f.st[n].i = Friends.STORY[n].size(); f.st[n].s = "end"
	G.goods.use["d_hat"] = true; var o := {}; for i in 400: for n: String in ["Otis", "Pip"]: var l := f._chat(f.npc(n)); o[l] = int(o.get(l, 0)) + 1
	T.ok(not o.has("I lost a mitten. Then I lost seven more."), "Otis has told you the mittens were never lost, and still says so (%d of 400 chats)" % o.get("I lost a mitten. Then I lost seven more.", 0)); T.ok(not o.has("Can Biscuit wear a hat? He should."), "Biscuit wears the hat, and Pip still asks (%d of 400)" % o.get("Can Biscuit wear a hat? He should.", 0)); G.goods.use = {}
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
	var deaf := []; for n: String in Friends.MEM: var got := Friends.facts({"waves": 6, "lane": true, "did": {"catch": 4, "mugs": 1, "lane": 1, "company": 1, "ride": 1}}, n); if not got.keys().any(func(k: String) -> bool: return Friends.MEM[n].has(k)): deaf.append(n)
	T.ok(deaf.is_empty(), "six waves, four catches and a walk down the lane, and nothing to say about it: %s" % [deaf])
	var sum := 0; var most := 0; var once := []; for q: Array in Goods.LIST: if Goods.keeps(q): sum += q[3]; most = maxi(most, q[3])
	var cap := 0; for k: String in Goods.PAY: if k != "mittens": cap += Goods.PAY[k][0] * mini(Goods.PAY[k][1], 5 if k == "line" else 99)
	print("    economy: %d things to keep cost %d cones, dearest %d; most a day can pay %d + 10 under the pines, of which santa %d" % [Goods.LIST.filter(func(q: Array) -> bool: return Goods.keeps(q)).size(), sum, most, cap, Goods.PAY.santa[0] * Goods.PAY.santa[1]])
