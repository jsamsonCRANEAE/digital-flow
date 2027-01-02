extends RefCounted
## Fights: checks, and stand-in players that press the real buttons. A stand-in sees the world a little late, aims with a hand that shakes,
## and has habits (`--style`). `--test=fights_many --who=avg --style=open --n=6 --lv=1 --game=0 --crew=1 --seed=1`
## groups: fights_input fights_window fights_help fights_late,fights_evening fights_pairs,fights_watch fights_close
var T: Node

## aim: how far off the hand is (degrees), lag: how late picture and buttons are together (s), rt: reaction (s), gold / catch: how often they try,
## gsd / csd: how unsteady their timing is (s), rest: pause between throws, turn: how fast they can look round (rad/s), drop: how often they run for the middle
const WHO := {
	"kid": {"aim": 6.0, "lag": 0.10, "rt": 0.45, "gold": 0.4, "gsd": 0.17, "catch": 0.3, "csd": 0.18, "rest": [0.7, 2.0], "turn": 2.2, "drop": 0.7},
	"mug": {"aim": 4.0, "lag": 0.10, "rt": 0.35, "wait": 0.3, "gold": 0.2, "gsd": 0.10, "catch": 0.0, "csd": 0.12, "rest": [1.0, 2.5], "turn": 2.5, "drop": 0.3},
	"avg": {"aim": 2.2, "lag": 0.06, "rt": 0.28, "gold": 0.5, "wait": 0.6, "gsd": 0.075, "catch": 0.4, "csd": 0.08, "rest": [0.2, 0.9], "turn": 5.0, "drop": 0.6},
	"vet": {"aim": 0.8, "lag": 0.04, "rt": 0.20, "gold": 0.95, "gsd": 0.045, "catch": 0.85, "csd": 0.045, "rest": [0.0, 0.2], "turn": 12.0, "drop": 0.8}}

class Hand:
	var p: Player; var o := {}; var style := "open"; var down := {}; var t := 0.0; var rest := 0.5; var foe: Object; var plan := {}; var c0 := -1.0; var known: Balls.Ball; var at := INF; var trail := {}; var goes := {}; var sid := randf() * 9.0; var fill := 0
	var n := {"throws": 0, "body": 0, "ghost": 0, "wall": 0, "caught": 0, "try": 0, "got": 0, "seen": 0, "goldtry": 0, "wait": 0.0, "low": 0.0, "stunned": 0.0}; var _fly := []; var _safe := {}; var _catch := {}
	func key(a: String, on: bool) -> void:
		var q := p.act(a)
		if on and not down.has(q): Input.action_press(q); down[q] = true
		elif not on and down.has(q): Input.action_release(q); down.erase(q)
	func still() -> void: for q: String in ["throw", "pack", "crouch", "run", "wall", "up", "down", "left", "right"]: key(q, false)
	func walk(d: Vector3) -> void:
		var l := Basis(Vector3.UP, -p.cam_yaw) * d
		for q: Array in [["right", l.x], ["left", -l.x], ["down", l.z], ["up", -l.z]]:
			var a := p.act(q[0]); if q[1] > 0.05: Input.action_press(a, q[1]); down[a] = true
			elif down.has(a): Input.action_release(a); down.erase(a)
	func go(to: Vector3, near := 0.5) -> bool:
		var d := G.flat(to - p.position); if d.length() < near: walk(Vector3.ZERO); return true
		walk(d.normalized()); key("run", d.length() > 1.5); return false
	## Where somebody seems to be: a moment ago, plus a guess at where they are heading.
	func seems(k: Object) -> Array:
		if not trail.has(k): trail[k] = []
		var h: Array = trail[k]; return h[maxi(0, h.size() - 1 - int((o.lag + 0.08) * 60.0))] if h.size() else [k.chest() if k is Kid else k.soon(0.0), k.vel if k is Kid else k.going]
	func look(dt: float) -> void:
		var all: Array = (G.fight.cool_team if p.team == 0 else G.fight.warm_team).duplicate(); if G.fight.waves: all.append_array(G.fight.waves.all)
		for k: Object in all: if not trail.has(k): trail[k] = []
		for k: Object in trail.keys():
			if not k in all: trail.erase(k); continue
			trail[k].append([k.chest(), G.flat(k.vel)] if k is Kid else [k.soon(0.35), k.going]); if trail[k].size() > 40: trail[k].pop_front()
		# what became of every snowball
		for q: Array in _fly.duplicate():
			var b: Balls.Ball = q[0]; if b in G.balls.live: q[1] = b.p; continue
			_fly.erase(q); if b.struck and b.struck.in_fight: n["caught" if int(b.struck.tally.get("catch", 0)) > int(_catch.get(b.struck, 0)) else ("ghost" if _safe.get(b.struck, 0.0) > 0.0 else "body")] += 1
			elif not G.world.touch(b.p, b.r + 0.05).is_empty() and G.world.touch(b.p, b.r + 0.05).kind == "wall": n.wall += 1
		for k in all: if k is Kid: _safe[k] = k.safe; _catch[k] = int(k.tally.get("catch", 0))
	func clear(v: Vector3, to: Vector3) -> bool: # does the dotted line get there?
		var q := p.hand(); var u := v
		for i in 60:
			u.y -= Balls.GRAV * 0.03; q += u * 0.03; if q.distance_to(to) < 0.7: return true
			if G.world.ground(q.x, q.z) > q.y or not G.world.touch(q, 0.08).is_empty(): return false
		return false
	func exposed(k: Kid) -> bool:
		if k.plop > 0.0: return false
		var a: Array = seems(k); var v := Balls.solve(p.hand(), a[0], 21.0); return v != Vector3.ZERO and clear(v, a[0])
	## Nobody sees what happens behind their back: a snowman counts from the moment it is in the picture, takes a mug, or has been about for a while.
	var born := {}
	func noticed(h: Waves.Hopper) -> bool:
		if not born.has(h): born[h] = t
		if born[h] < -1.0: return true
		var to := G.flat(h.position - p.position); if h.mug or t - born[h] > 1.6 + o.rt * 2.0 or absf(wrapf(G.yaw_of(to) - p.cam_yaw, -PI, PI)) < 0.8: born[h] = -99.0; return true
		return false
	func choose() -> Object:
		var f := G.fight; var best: Object = null; var bd := INF
		if f.waves:
			for h in f.waves.all:
				var d := h.position.distance_to(f.waves.pot()) - (9.0 if h.mug else 0.0)
				if d < bd and h.position.distance_to(p.position) < 20.0 and noticed(h): bd = d; best = h
			return best
		for k: Kid in (f.cool_team if p.team == 0 else f.warm_team):
			if k.plop > 0.0: continue
			var d2 := k.position.distance_to(p.position) + (0.0 if exposed(k) else 14.0)
			if d2 < bd: bd = d2; best = k
		return best
	func home() -> Vector3:
		var f := G.fight; var s := 1.0 if p.team else -1.0; var c := Vector3(World.ARENA.x, 0, World.ARENA.y); var row: float = [0.0, -4.0, 4.0, 7.0][p.seat]
		if f.waves: return f.waves.post(p.seat) + (Vector3(sin(t * 1.1 + sid), 0, cos(t * 0.8 + sid)) * 0.8 if style != "camp" else Vector3.ZERO)
		match style:
			"camp", "duck", "hide", "farmduck": return c + Vector3(s * 11.95, 0, 0.0 if p.seat == 0 else (-5.4 if p.seat == 1 else 5.4))
			"close", "spam": return c + Vector3(-s * 4.0, 0, -1.0 + sin(t * 0.9 + sid) * 5.0)
			"flank": return c + Vector3(-s * 12.5, 0, sin(t * 0.7 + sid) * 7.0)
			"afk": return p.position
		return c + Vector3(s * 11.6, 0, -1.8 + row + sin(t * 1.0 + sid) * 1.7)
	func tick(dt: float) -> void:
		t += dt; look(dt); var f := G.fight
		if not p.in_fight or f.state != "play" or style == "afk": still(); c0 = -1.0; plan = {}; return
		if p.stun > 0.0: n.stunned += dt; still(); c0 = -1.0; plan = {}; rest = maxf(rest, o.rt); known = null; at = INF; return      # lets go, collects themselves
		# a snowball is coming
		if p.soon < 0.75:
			var b: Balls.Ball = null; var bt := INF
			for q in G.balls.live:
				if q.team < 0 or q.team == p.team: continue
				var bd := G.flat(p.position - q.p).length() / maxf(1.0, G.flat(q.v).length())
				if bd < bt and G.flat(q.v).dot(p.position - q.p) > 0.0: bt = bd; b = q
			if b and b != known:
				known = b; n.seen += 1; at = INF; var w: float = Player.CATCH[G.cfg.difficulty]
				if randf() < o.catch: # knows it: aims for the middle of the window. New to it: waits for blue
					at = t + maxf(p.soon - w * 0.5, o.rt + o.lag) + randfn(0.0, o.csd) if not o.get("react", false) else t + maxf(0.0, p.soon - w) + o.rt + o.lag + randfn(0.0, 0.04)
		if at < INF:
			if known and known in G.balls.live: p.cam_yaw = G.damp_ang(p.cam_yaw, G.yaw_of(-known.v), 12.0, dt)
			walk(Vector3.ZERO); key("crouch", false); if t >= at: key("pack", true); n["try"] += 1; at = INF; fill = 0; return
			if known == null or not known in G.balls.live: at = INF
			key("pack", false); return
		rest -= dt; var busy := p.charge >= 0.0; var low := style in ["camp", "duck", "hide", "farmduck"]
		# where to be
		var drop := f.drop; var want := false
		if not drop.is_empty() and drop.t > 1.0 + o.rt and p.special == "" and style not in ["hide"] and G.flat(drop.p - p.position).length() < (30.0 if style == "rush" else 13.0):
			if not goes.has(drop.node): goes[drop.node] = randf() < (1.0 if style == "rush" else (0.0 if low else o.drop))
			want = goes[drop.node]
		if want: go(drop.p, 0.2)
		else: go(home(), 0.45 if low else 0.25)
		var there := G.flat(home() - p.position).length() < 0.8
		key("crouch", low and there and not want and not (style in ["camp"] and p.charge >= 0.9 or false))
		if p.crouch: n.low += dt
		if style == "hide": key("throw", false); return
		# snow in the mittens
		var throwing: bool = down.has(p.act("throw"))
		if not throwing and p.ammo == 0 and fill == 0: fill = int(o.get("fill", 3))
		if not throwing and low and p.ammo < 3 and fill == 0: fill = 5
		if fill > 0 and p.ammo >= fill: fill = 0
		key("pack", fill > 0 and not throwing)
		if fill > 0 or rest > 0.0: return
		if style == "spam": # click, click, click
			var k := choose(); if k == null: return
			_aim(k, 9.5 + 11.5 * 0.25, dt, 99.0); if p.ammo > 0: Input.action_press(p.act("throw")); down[p.act("throw")] = true; rest = 0.10; _count.call_deferred()
			if down.has(p.act("throw")): key("throw", false)
			return
		if not throwing:
			if p.ammo <= 0: return
			foe = choose(); if foe == null and not style.begins_with("farm"): n.wait += dt; return
			var w: float = Player.GOLD[G.cfg.difficulty]; var g: bool = randf() < o.gold; plan = {"gold": g, "e": Vector2(randfn(0, o.aim), randfn(0, o.aim * 0.6)) * PI / 180.0, "over": 0.0}
			plan.at = (w * 0.5 + randfn(0.0, o.gsd) if not o.get("react", false) else o.rt + o.lag + randfn(0.0, 0.04)) if g else -randf_range(0.04, 0.30)
			n.goldtry += int(g); key("throw", true); c0 = -1.0; return
		if c0 < 0.0 and p.charge >= 0.0: c0 = t
		if c0 < 0.0: return
		var whole := 0.34 if p.blizzard > 0.0 else (0.55 if p.warm > 0.0 else 0.75); var due: float = t - c0 >= whole + plan.at
		var sp := p.aim_vel(1.0 if plan.gold else p.charge).length(); if plan.gold and not p.golden(): sp = 21.0 * 1.22
		var g: Npc = f.guards[1 - p.team] if f.kind == "guard" else null; var clear_ := g == null or g._shy > 1.0
		if (style.begins_with("farm") or style == "mix" and clear_) and f.kind == "guard" and f.men[1 - p.team]: _aim(null, sp, dt, o.turn, f.men[1 - p.team].position + Vector3.UP * 1.5)
		else:
			var lost: bool = foe == null or foe is Kid and foe.plop > 0.0 or not foe is Kid and not foe in f.waves.all; if lost: foe = choose()
			if style == "mix" and g and not clear_: foe = g
			if foe == null:
				plan.over += dt
				if plan.over > 0.8: due = true
			else:
				_aim(foe, sp, dt, o.turn)
				if foe is Kid and due and plan.over < o.get("wait", 0.0) and not exposed(foe): plan.over += dt; due = false; foe = choose()
		if due: key("throw", false); rest = randf_range(o.rest[0], o.rest[1]) * (0.4 if p.blizzard > 0.0 else 1.0); _count.call_deferred()
	func _count() -> void:
		for i in 3: await G.main.get_tree().physics_frame
		for b in G.balls.live: if b.who == p and not _fly.any(func(q: Array) -> bool: return q[0] == b): _fly.append([b, b.p]); n.throws += 1
	func _aim(k: Object, sp: float, dt: float, turn: float, at_ := Vector3.INF) -> void:
		var to := at_; if k: var a := seems(k); var far := G.flat(a[0] - p.position).length(); to = a[0] + a[1] * (far / sp + o.lag) * o.get("lead", 0.8)
		var was := p.yaw; p.yaw = p.cam_yaw; var v := Balls.solve(p.hand(), to, sp); p.yaw = was; if v == Vector3.ZERO: v = to - p.hand()
		var e: Vector2 = plan.get("e", Vector2.ZERO); var y := G.yaw_of(v) + e.x; var x := asin(clampf(v.normalized().y, -1, 1)) - 0.13 + e.y
		p.cam_yaw += clampf(wrapf(y - p.cam_yaw, -PI, PI), -turn * dt, turn * dt); p.cam_pitch = move_toward(p.cam_pitch, clampf(x, -1.1, 0.7), turn * dt)

func opt(k: String, d: Variant) -> Variant:
	for a: String in T.args: if a.begins_with("--%s=" % k): var s := a.substr(k.length() + 3); return s if d is String else (float(s) if d is float else int(s))
	return d

func hand(p: Player, who: String, style: String) -> Hand:
	var h := Hand.new(); h.p = p; h.o = WHO[who].duplicate(); h.style = style
	for k: String in ["aim", "lag", "rt", "gold", "gsd", "catch", "csd", "drop", "wait", "lead", "turn"]: var v: float = opt(k, -1.0); if v >= 0.0: h.o[k] = v
	if T.args.has("--react"): h.o.react = true
	if h.style == "camp" or h.style == "open" and who == "vet": if not h.o.has("wait"): h.o.wait = 1.2
	return h

## Turn off what a match does not need, so that more of them fit into a minute.
func lean() -> void:
	for q: Node in [G.dog, G.near, G.mirror, G.words, G.trails]: if q: q.set_process(false); q.set_physics_process(false)

func match_(hands: Array, limit: float) -> Dictionary:
	var f := G.fight; f.begin(); var tm := 0.0; var was := "count"; var t0 := 0.0; var R := []; var W := []; var sc := [0, 0]; var wn := 0; var mug0 := 5; var took := {}
	while f.state in ["count", "play", "rest"] and tm < limit:
		await T.get_tree().physics_frame; tm += 1 / 60.0
		if f.state != was:
			if was == "play" and f.kind != "waves": R.append([f.score[0], f.score[1], snappedf(tm - t0, 0.1)])
			if f.state == "play": t0 = tm
			was = f.state
		if f.waves and f.waves.mugs < mug0: took[f.waves.n] = int(took.get(f.waves.n, 0)) + 1
		if f.waves: mug0 = f.waves.mugs
		if f.waves and f.waves.n != wn: wn = f.waves.n; W.append([snappedf(tm, 1), f.waves.mugs])
		for h: Hand in hands: h.tick(1 / 60.0)
	if f.kind != "waves" and was == "play": R.append([f.score[0], f.score[1], snappedf(tm - t0, 0.1)])
	for h: Hand in hands: h.still()
	return {"wins": f.wins.duplicate(), "sum": f.sum.duplicate(), "t": snappedf(tm, 0.1), "rounds": R, "waves": W, "wave": wn, "took": took, "won": f.waves != null and f.waves.won}

## Many matches in a row, one line of numbers each. Not part of the suite.
func t_fights_many() -> void:
	var n: int = opt("n", 4); var lv: int = opt("lv", 1); var game: int = opt("game", 0); var cr: int = opt("crew", 1); var who: String = opt("who", "avg"); var style: String = opt("style", "open"); var sd: int = opt("seed", 1); var clones: String = opt("clones", ""); var secs: float = opt("limit", 420.0)
	T.fresh(); G.cfg.close = not T.args.has("--loose"); G.cfg.rivals = T.args.has("--apart"); G.cfg.game = game; G.cfg.difficulty = lv; G.cfg.aim_help = not T.args.has("--nohelp"); if cr > 1: await T.crew(cr)
	G.main.drive = true; lean(); var names := G.main.npcs.map(func(x: Npc) -> String: return x.kname)
	for i in n:
		seed(sd * 1000 + i); G.main.stats.pairs = sd * 6 - 6 + i; G.main.stats.evenings = sd * 3 - 3 + i; if clones != "": for j in G.main.npcs.size(): G.main.npcs[j].kname = clones if j >= 2 else names[j]
		var hs := []; for p in G.players: hs.append(hand(p, who.split(",")[p.seat % who.split(",").size()], style.split(",")[p.seat % style.split(",").size()]))
		var r := await match_(hs, secs); var f := G.fight; var tl := func(k: Kid) -> Dictionary: return k.tally.duplicate()
		var out := {"who": who, "style": style, "lv": lv, "game": game, "side": f.warm_team.filter(func(k: Kid) -> bool: return k is Npc).map(func(k: Kid) -> String: return k.kname), "crew": cr, "clones": clones, "close": G.cfg.close, "r": r, "you": hs.map(func(h: Hand) -> Dictionary: var d: Dictionary = h.n.duplicate(); d.tally = h.p.tally.duplicate(); return d), "us": {}, "them": {}}
		for j in G.main.npcs.size(): var k: Npc = G.main.npcs[j]; if k.in_fight: out["us" if k.team == 0 else "them"][names[j]] = tl.call(k)
		print("FM ", JSON.stringify(out)); f.leave(); await T.sim(0.2)
	for j in G.main.npcs.size(): G.main.npcs[j].kname = names[j]
	G.main.drive = false; T.ok(true, "played")

# ---------------------------------------------------------------- how it feels in the hand
func down_(a: String) -> void: Input.action_press(a)
func up_(a: String) -> void: Input.action_release(a)
func t_fights_input() -> void:
	await T._bout(); var p := G.player; var f := G.fight; T._hands(); T.at(World.ARENA.x - 4.0, World.ARENA.y + 9.0, -PI / 2, -0.05); f.time = 50.0; await T.sim(0.2); p.ammo = 6
	# button to ball
	var tick := T.get_tree(); down_("throw"); await tick.physics_frame; await tick.physics_frame; up_("throw"); var k := 0; while G.balls.live.is_empty() and k < 30: await tick.physics_frame; k += 1
	T.ok(k <= 2, "from letting go to a ball in the air: %d steps of 1/60 s" % k); await T.sim(0.5); G.balls.clear()
	# you hold the button, somebody bonks you, you are still holding it
	down_("throw"); await T.sim(0.4); p.bonk(Vector3.LEFT); await T.sim(0.9); T.ok(p.charge > 0.3, "bonked while winding up, button still held: half a second after you can act again your arm is on its way back (charge %.2f)" % p.charge); up_("throw"); await T.sim(0.1); G.balls.clear()
	# a click while you still shake your head
	await T.sim(1.0); p.ammo = 6; p.bonk(Vector3.LEFT); await T.sim(0.27); var a := p.ammo; down_("throw"); await T.sim(0.06); up_("throw"); await T.sim(0.4); T.ok(p.ammo < a, "a click in the last 0.1 s of being bonked still throws"); G.balls.clear()
	# a hop asked for just before landing
	await T.sim(1.0); down_("jump"); await T.sim(0.05); up_("jump"); var g := 0; while not p.grounded and g < 200: await tick.physics_frame; g += 1
	await T.sim(0.3); down_("jump"); await T.sim(0.05); up_("jump"); await T.sim(g / 60.0 - 0.05 - 0.08); down_("jump"); await T.sim(0.03); up_("jump"); var air := p.grounded; await T.sim(0.14); T.ok(not air and not p.grounded, "a hop pressed 0.08 s before landing still hops")
	# a hold that starts during the countdown
	T._hands_off(); f.leave(); f.begin(); T._hands(); await T.sim(2.0); p.ammo = 4; down_("throw"); while f.state == "count": await tick.physics_frame
	await T.sim(0.6); T.ok(p.charge > 0.3, "holding the button through \"3, 2, 1\" winds up when it says go (charge %.2f)" % p.charge); up_("throw"); T._hands_off(); f.leave()

## How long after the squares turn blue (or the ring gold) you may let the button follow, at each level: what is left of it is reaction, picture and radio together.
func t_fights_window() -> void:
	for lv in 3:
		await T._bout(0, lv); var p := G.player; var n: Npc = T._foe(); T._hands(); var good := []; var pale := []
		for d in range(0, 11): for from: float in [Player.CATCH[lv], 0.75]:
			var wait_ := d * 0.05 if from < 0.7 else 0.05 + d * 0.07; T._stand(n, 5.0, 9.0); T.at(World.ARENA.x - 5.0, World.ARENA.y + 9.0, -PI / 2, -0.05); p.safe = 0.0; p.stun = 0.0; p.ammo = 2; p.back = false; p._reach = 0.0; p.catch_t = 0.0; G.fight.score = [0, 0]; G.fight.time = 50.0; await T.sim(0.1)
			T._toss(n, p, 13.0); var t := 0.0; while p.soon > from and t < 2.0: await T.get_tree().physics_frame; t += 1 / 60.0
			if wait_ > 0.0: await T.sim(wait_)
			down_("pack"); await T.sim(0.04); up_("pack"); await T.sim(1.0); if p.back: (good if from < 0.7 else pale).append(snappedf(wait_, 0.01))
			G.balls.clear()
		var need := 0.35; T.ok(not good.is_empty() and good.max() >= need and good.min() <= 0.01 and Player.GOLD[lv] >= need, "level %d: catch: pressing up to %.2f s after blue works (0.25 s of reaction and 0.10 s of TV and radio need %.2f); after the first pale square %s; gold lasts %.2f s" % [lv, good.max() if good else 0.0, need, "%.2f to %.2f" % [pale.min(), pale.max()] if pale else "-", Player.GOLD[lv]])
		T._hands_off(); G.fight.leave()

## The help with aiming: how many of 40 throws with a shaking hand touch somebody, by distance, with and without it.
func t_fights_help() -> void:
	await T._bout(); var p := G.player; var n: Npc = T._foe(); seed(5); var worse := []
	for walk_: float in [0.0, 3.3]:
		for d: float in [8.0, 14.0, 20.0]:
			var row := "    %s %2.0f m: " % ["walking" if walk_ > 0.0 else "still  ", d]
			for e: float in [1.0, 2.0, 4.0, 8.0]:
				var got := []
				for help: int in 2: # the same forty shaking hands, once without the help and once with it
					var hand := RandomNumberGenerator.new(); hand.seed = hash([walk_, d, e])
					G.fight.state = "play"; G.fight.score = [0, 0]; G.fight.time = 50.0; G.fight.last = false; G.balls.clear(); T._stand(n, -10.0 + d, 9.0); T.at(World.ARENA.x - 10.0, World.ARENA.y + 9.0, -PI / 2, -0.05); n.plop = 0.0; await T.sim(0.05); var mine := []
					n.vel = Vector3(0, 0, -walk_); var away := INF
					for i in 40: # aimed by somebody who leads a walker about right, off by e degrees
						p.ammo = 6; var to := n.chest() + n.vel * d / 21.0 * 0.8; var v := Balls.solve(p.hand(), to, 21.0).rotated(Vector3.UP, deg_to_rad(hand.randfn(0, e))); v = v.rotated(Vector3.RIGHT.rotated(Vector3.UP, p.cam_yaw), deg_to_rad(hand.randfn(0, e * 0.6))); if help == 1: v = p._assist(v)
						p.throw_at(v); mine.append(G.balls.live.back())
					for i in int(d / 21.0 * 60.0) + 30: n.stun = 99.0; n.vel = Vector3.ZERO; n.position += Vector3(0, 0, -walk_ / 60.0); await T.get_tree().physics_frame
					var c := 0; for b: Balls.Ball in mine: c += int(b.struck == n)
					row += " %s%3d%%" % ["" if not help else ">", roundi(c / 0.4)]; got.append(c)
				if got[1] < got[0] - 2: worse.append("%s %.0f m, %.0f degrees: %d of 40 without, %d with" % ["walking" if walk_ > 0.0 else "still", d, e, got[0], got[1]])
				row += "  |"
			print(row)
	T.ok(worse.is_empty(), "off by 1, 2, 4 or 8 degrees: the help never costs a hit %s" % [worse]); G.fight.leave()

## The view beside a snow wall: how often is there snow between the lens and your own head?
func t_fights_view() -> void:
	await T._bout(); var p := G.player; seed(3); var tot := {}; var bad := {}; G.fight.time = 50.0
	for w: Builds.Wall in G.builds.walls: for side: float in [-1.0, 1.0]: for off: float in [-0.8, 0.0, 0.8]: for y in 8: for duck: bool in [false, true]: for pitch: float in [-0.35, -0.16, 0.05, 0.2]:
		var at_ := w.position + w.basis.z.normalized() * side * 0.72 + w.basis.x.normalized() * off; p.mode = "free"; p.position = G.world.at(at_.x, at_.z); p.crouch = duck; p.charge = 1.0 if y % 2 else -1.0; p.cam_yaw = y * PI / 4; p.cam_pitch = pitch; p.vel = Vector3.ZERO; p.reset_physics_interpolation(); p._focus = Vector3.ZERO; p.dist = 2.9 if p.charge > 0.0 else (3.4 if duck else 4.1); p._side = 0.62 if p.charge > 0.0 else 0.38
		p._camera(0.0001); var c := p.cam.global_position; var head := p.position + Vector3.UP * p.height_now() * 0.85; var k := "%s %+.2f" % ["ducking" if duck else "standing", pitch]; tot[k] = int(tot.get(k, 0)) + 1; var hit := false
		for i in 40: var q := c.lerp(head, i / 40.0); if not G.world.touch(q, 0.0).is_empty(): hit = true; break
		bad[k] = int(bad.get(k, 0)) + int(hit); if y == 7: await T.get_tree().process_frame if off == 0.8 else null
	for k: String in tot: print("    %s: %d of %d views (%.0f %%) look through snow at your own head" % [k, bad[k], tot[k], 100.0 * bad[k] / tot[k]])
	T.ok(bad.values().max() < 1, "beside a wall you always see yourself"); p.charge = -1.0; p.crouch = false; G.fight.leave()

## Where a frame of a match goes: how long 600 steps take with this and that switched off
func t_fights_speed() -> void:
	T.fresh(); G.cfg.game = 0; G.fight.begin(); await T.sim(4.0)
	var run := func(what: String) -> void: var t0 := Time.get_ticks_usec(); await T.sim(10.0); print("    %-28s %.2f ms a step" % [what, (Time.get_ticks_usec() - t0) / 600000.0]); G.fight.time = 60.0; G.fight.score = [0, 0]
	await run.call("everything")
	for q: Array in [["fx", G.fx], ["cat", G.cat], ["trails", G.trails], ["ink", G.ink], ["ui", G.ui], ["days", G.days], ["world", G.world], ["friends", G.friends], ["sfx", G.sfx]]:
		var n: Node = q[1]; if n: n.process_mode = Node.PROCESS_MODE_DISABLED; await run.call("also without " + q[0])
	for k: Node in G.main.keepers.values(): k.process_mode = Node.PROCESS_MODE_DISABLED
	await run.call("also without keepers"); T.ok(true, "measured"); G.fight.leave()

# ---------------------------------------------------------------- 4.0
func _off(d: int) -> void: # what the engine does when a controller vanishes
	for a in 6: T.dev = d; T._ja(a, 0.0)
	for b in 15: T.dev = d; T._jb(b, false)
	await T.frames(2); Input.joy_connection_changed.emit(d, false)
func _sofa(n: int, rivals := false) -> void: T.fresh(); T._hands(); G.cfg.rivals = rivals; G.cfg.stacked = false; await T.crew(n); T.spread(0, 30); await T.sim(0.3)
func _home() -> void:
	if G.main.state == "pause": G.main.resume()
	G.fight.leave(); G.cfg.rivals = false; G.cfg.game = 0; T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
func _next_round() -> void: G.fight.score = [7, 0]; G.fight.time = 0.02; await T.sim(5.6)
func t_fights_late() -> void: # who logs in, or comes back, in the middle of a match; and who has nothing to do with it
	var f := G.fight; G.cfg.game = 0; await _sofa(2); G.main.start_fight(); await T.sim(4.5); await T.by(5, JOY_BUTTON_A); await T.sim(0.4); var p := G.players[2]; T.ok(f.state == "play" and not p.in_fight, "who joins now is not in it yet")
	p.position = G.world.at(0, 30); p.cam_yaw = 1.0; p.mug = 60.0; await T.sim(0.2); var b := G.world.bell.position; p.position = G.world.at(b.x + 1.2, b.z); G.dog.position = G.world.at(0, 20); await T.sim(0.3); await T.by(5, JOY_BUTTON_X); T.ok(G.main.state == "play" and f.state == "play", "at the bell they ring it for the others, and nobody's match stops (%s)" % G.main.state)
	p.cam_yaw = 1.0; f._round_over(0); await T.sim(1.0); T.ok(absf(p.cam_yaw - 1.0) < 0.05 and p.mug > 0.0, "the end of a round leaves their view and their mug alone (%.2f, %.0f)" % [p.cam_yaw, p.mug]); await T.sim(4.2); T.ok(f.round_n == 2 and p.in_fight and p.team == 0 and p.position.distance_to(G.world.at(World.ARENA.x, World.ARENA.y)) < 16.0, "round two: they are in it"); T.ok(f.warm_team.size() == 3 and f.cool_team.size() == 3, "a friend made room: still three against three (%d, %d)" % [f.warm_team.size(), f.cool_team.size()]); T.ok(G.main.npcs.all(func(n: Npc) -> bool: return n.in_fight == (n in f.warm_team or n in f.cool_team)), "and that friend really is out of it")
	await T.by(7, JOY_BUTTON_A); await T.sim(0.4); await T.sim(3.0); f.wins = [1, 0]; f.round_n = 2; f._round_over(1); await T.sim(5.4); T.ok(f.round_n == 3 and G.players.size() == 4 and G.players[3].in_fight and f.warm_team.size() == f.cool_team.size(), "a fourth: in for round three, %d against %d" % [f.warm_team.size(), f.cool_team.size()]); await _home()
	# a flat battery: away for ten seconds, on their own side again
	for rivals: bool in [false, true]:
		await _sofa(3, rivals); G.main.start_fight(); await T.sim(4.5); var t: int = G.players[2].team; await _off(5); await T.sim(10.0); var gone := G.players.size() == 2; await T.by(5, JOY_BUTTON_A); await T.sim(0.4); f.wins = [0, 0]; f.round_n = 1; f.score = [0, 0]; f._round_over(0) if f.state == "play" else null; await T.sim(5.6)
		T.ok(gone and G.players.size() == 3 and G.players[2].in_fight and G.players[2].team == t and f.warm_team.size() == f.cool_team.size(), "%s: back after ten seconds, in the next round, on side %d as before (%d against %d)" % ["against each other" if rivals else "together", t, f.warm_team.size(), f.cool_team.size()]); await _home()
	# the cocoa: from the next wave on
	G.cfg.game = 2; await _sofa(2); G.main.start_fight(); await T.sim(6.5); await T.by(5, JOY_BUTTON_A); await T.sim(0.4); var w := f.waves; T.ok(not G.players[2].in_fight, "nor in the middle of a wave"); w._queue.clear(); for h in w.all.duplicate(): w._drop(h)
	w._rest = 0.2; await T.sim(0.8); T.ok(w.n == 2 and G.players[2].in_fight and w.hands == 3 and G.flat(G.players[2].position - w.pot()).length() < 5.0, "wave two: they stand by the kettle, and it counts three of you"); await _home()

func _empty(w: Waves) -> void: w._queue.clear(); for h in w.all.duplicate(): w._drop(h)
func t_fights_evening() -> void: # twelve waves, a goodbye, and a little longer for whoever likes
	var last := 0; var all_ := range(1, 13).map(func(k: int) -> int: return Waves.plan(k, 1, 1).size()); T.ok(Waves.EVENING == 12 and "king" in Waves.plan(12, 1, 1) and all_[3] >= 8 and all_[11] < all_[3] * 2.5, "twelve waves that grow evenly %s" % [all_])
	T.fresh(); T._hands(); var s := G.main.stats; s.wave = 14; s.erase("waves"); G.cfg.game = 2; G.cfg.difficulty = 1; var f := G.fight; f.begin(); await T.sim(6.0); var w := f.waves; for n in G.main.npcs: n.stun = 9999.0
	w.n = 12; w.mugs = 2; w._shelf(); _empty(w); w._rest = 3.0; await T.sim(1.4); T.ok(w.won and w.show >= 0.0 and f.state == "play", "the last snowman of wave twelve falls: that was it"); await T.sim(6.4); T.ok(w.guests.size() == 9 and w.guests.all(func(h: Waves.Hopper) -> bool: return G.flat(h.position - h.out).length() < 0.6 and h.mug != null), "nine come back, stand round the kettle and get a mug each"); T.ok(w.mugs == 2 and f.drop.is_empty(), "nobody touches yours")
	await T.sim(6.9); await T.frames(3); T.ok(f.state == "end" and "The cocoa is safe!" in T._hud() and "2 mugs left over" in T._hud(), "then the page that says so"); T.ok("Stay up late" in T._hud() and "Something else" in T._hud(), "stay up late, or something else"); T.ok(int(s.wave) == 14 and int(s.waves["1-1"]) == 12 and not "best" in T._hud(), "the old record of 14 stays, twelve is written down for this level and one player, and nobody rubs it in"); var c: Dictionary = G.days.log.cocoa; T.ok(c.won and not c.late and c.wave == 12 and c.with.size() == 2, "and what friends may talk about tomorrow: %s" % [c])
	await T.by(0, JOY_BUTTON_X); await T.sim(0.2); T.ok(f.state == "play" and f.waves == w and w.late and w.mugs == 3 and w.guests.is_empty(), "stay up late: the same evening goes on, with a washed mug"); await T.sim(3.2); T.ok(w.n == 13, "wave thirteen (%d)" % w.n); w.n = 15; _empty(w); w.mugs = 0; w._shelf(); await T.sim(1.6); await T.frames(3); T.ok(f.state == "end" and "Wave 15" in T._hud() and "stayed up late" in T._hud() and "Again!" in T._hud(), "until the cocoa is gone"); T.ok(int(s.wave) == 15 and int(s.waves["1-1"]) == 15, "further than ever, and written down"); f.leave()
	# a record is only mentioned when it is beaten
	for q: Array in [[9, 12, false], [16, 12, true]]: s.waves["1-1"] = q[1]; f.begin(); await T.sim(5.0); w = f.waves; w.n = q[0]; w._rest = 9.0; _empty(w); w.mugs = 0; await T.sim(0.2); await T.frames(3); T.ok(("best" in T._hud()) == q[2], "wave %d with a best of %d: %s" % [q[0], q[1], "said" if q[2] else "not a word"]); f.leave()
	for n in G.main.npcs: n.stun = 0.0
	s.erase("waves"); s.erase("wave"); G.cfg.game = 0; T._hands_off()

func t_fights_pairs() -> void: # who is with you when you play alone
	T.fresh(); var f := G.fight; var with := {}; var seen := {}; var ok_ := true; G.cfg.game = 0; G.main.stats.pairs = 0; var first := f.who_plays()
	for i in 10:
		var say := f.who_plays(); f.begin(); var a := f.warm_team.filter(func(k: Kid) -> bool: return k is Npc).map(func(k: Kid) -> String: return k.kname); ok_ = ok_ and f.warm_team.size() == 3 and f.cool_team.size() == 3 and a[0] in say.get_slice(" against ", 0) and a[1] in say.get_slice(" against ", 0) and f.usual() == (i == 0); a.sort(); seen[a] = true
		for q: String in a: with[q] = int(with.get(q, 0)) + 1
		f.leave()
	T.ok(first == "You, Juniper and Bram against Wren, Otis and Pip.", "the first match as always"); T.ok(seen.size() == 10 and with.size() == 5 and with.values().all(func(n: int) -> bool: return n == 4), "ten matches, ten line-ups, everybody with you four times %s" % [with]); T.ok(ok_, "the page says who it will be, and only the usual teams count as usual"); G.main.stats.pairs = 0

## The friend in front of the snowman: throws at it are caught until they are bonked, then the way is clear.
func t_fights_watch() -> void:
	await T._bout(1); var p := G.player; var f := G.fight; var g: Npc = f.guards[1]; T.ok(g != null and g in f.cool_team and f.guards[0] in f.warm_team, "somebody stands in front of each snowman (%s, %s)" % [f.guards[0].kname, g.kname]); seed(4)
	var hits := [0, 0]
	for part in 2: for i in 24:
		f.time = 60.0; f.score = [20, 20]; f._drop = 99.0; g.act = "guard"; g.plop = 0.0; g.stun = 0.0; g.safe = 0.0; g._save = 0.0; g._shy = 0.0 if part == 0 else 4.0; g._seen.clear(); g.ammo = 2; T.at(World.ARENA.x + 2.0, World.ARENA.y + 5.5, -PI / 2, 0.0); await T.sim(0.5); if part == 1: g._shy = 4.0
		p.ammo = 3; p.throw_at(Balls.solve(p.hand(), f.men[1].position + Vector3(0, 1.75, 0), 18.0)); await T.sim(0.9); hits[part] += int(f.score[1] < 20)
	f._said = {}; for i in 12: # the first catch says what to do about it, however it was caught
		g._shy = 0.0; g._save = 0.0; g.plop = 0.0; g.stun = 0.0; g.ammo = 2; T.at(World.ARENA.x + 2.0, World.ARENA.y + 5.5, -PI / 2, 0.0); await T.sim(0.4); p.ammo = 3; p.throw_at(Balls.solve(p.hand(), f.men[1].position + Vector3(0, 1.75, 0), 18.0)); await T.sim(0.8); if int(g.tally.get("catch", 0)) > 0 and f._said.has("guard"): break
	await T.frames(2); T.ok(f._said.has("guard") and "is guarding it" in T._hud(), "and the first catch says what to do about it")
	T.ok(hits[0] <= 12 and hits[1] >= 18, "24 throws at the snowman: %d land while they stand there, %d while they look for their hat" % hits); f.leave(); G.cfg.game = 0

## Walk right up to them, or round the back: on Gentle they mind their own business, from Playful on they turn round.
func t_fights_close() -> void:
	var turned := []
	for lv in 3:
		await T._bout(0, lv); var p := G.player; seed(6); var n := 0
		for k: Npc in G.fight.cool_team: k.act = "hide"; k.act_t = 3.0
		for k in G.fight.warm_team: if k is Npc: k.position = G.world.at(World.ARENA.x - 13.0, World.ARENA.y + 9.0)
		for i in 90: # five metres behind them, doing nothing
			var k: Npc = G.fight.cool_team[0]; p.position = k.position + Vector3(4.0, 0, 0); p.safe = 0.0; p.stun = 0.0; G.fight.time = 50.0; G.fight.score = [0, 0]; await T.get_tree().physics_frame; if i > 30: n += int(G.fwd(k.yaw).dot((p.position - k.position).normalized()) > 0.7 and k.act == "answer")
		turned.append(n); G.fight.leave()
	T.ok(turned[0] == 0 and turned[1] > 40 and turned[2] > 40, "somebody behind them: Gentle, Playful, Rascally: %s of 59 moments facing you" % [turned]); G.cfg.difficulty = 1

func _pic(n: String) -> void: Engine.time_scale = 0.001; T._cap(false); await T.frames(3); await T.snap(n); T._cap(true)      # names with an f are films to the harness, so these take their own picture
func s_fights_evening() -> void: # the snowmen say please
	T.fresh(); G.cfg.game = 2; G.world.set_time(0.62); G.cfg.time = 3; G.fight.begin(); await T.sim(6.0); var w := G.fight.waves; _empty(w); w.n = 12; w._rest = 0.0; w.mugs = 3; w._shelf(); w.show = 0.0; w.won = true; G.fight._drop = 999.0
	T.at(w.pot().x - 1.6, w.pot().z + 1.4, -PI / 2, 0.03); await T.sim(8.6); G.ui._toast = 3.0; await _pic("fights_evening")
func s_fights_watch() -> void: # somebody jumps in front of their snowman
	T.fresh(); G.cfg.game = 1; G.world.set_time(0.19); G.fight.begin(); await T.sim(4.0); var f := G.fight; var g: Npc = f.guards[1]; f._drop = 999.0; T.at(World.ARENA.x + 7.4, World.ARENA.y + 3.2, -PI / 2 + 0.42, -0.02); var p := G.player; g._seen.clear(); seed(2)
	for i in 6: p.ammo = 3; g._shy = 0.0; g._save = 0.0; p.safe = 1.0; p.throw_at(Balls.solve(p.hand(), f.men[1].position + Vector3.UP * 1.7, 14.0)); await T.sim(0.30); if g._save > 0.0: break
	await T.sim(0.10); await _pic("fights_watch")

## Is the stand-in itself any good? One friend rooted to the spot, then one real match, every throw explained.
func t_fights_self() -> void:
	await T._bout(); var p := G.player; var n: Npc = T._foe(); seed(7); G.main.drive = true; var h := hand(p, "vet", "open"); var seen := {}; var said := 0
	for part in 2:
		if part == 1: G.fight.leave(); G.fight.begin(); h = hand(p, "vet", "open"); seen = {}; said = 0; await T.sim(3.7)
		for i in 60 * 25:
			if part == 0: T._stand(n, 6.0, 0.0 if i % 2 else 0.0); G.fight.score = [0, 0]; G.fight.time = 50.0
			await T.get_tree().physics_frame; h.tick(1 / 60.0)
			for b in G.balls.live:
				if b.who != p: continue
				if not seen.has(b): seen[b] = [INF, "", b.v, h.foe, p.position, b.perfect, b.p, h.foe.crouch if h.foe is Kid else false]
				for k: Kid in G.fight.cool_team: var dd := b.p.distance_to(k.chest()); if dd < seen[b][0]: seen[b][0] = dd; seen[b][1] = k.kname
		for b: Balls.Ball in seen:
			var q: Array = seen[b]; said += 1; if said > 14: break
			print("    part %d: v %s at %s gold %s for %s (ducking %s), closest %.2f m to %s, struck %s, ended %s near %s" % [part, q[2].snappedf(0.1), q[6].snappedf(0.1), q[5], q[3].kname if q[3] is Kid else "-", q[7], q[0], q[1], b.struck.kname if b.struck else "-", b.p.snappedf(0.1), G.world.touch(b.p, b.r + 0.05).get("kind", "-")])
		print("    part %d: %s %s" % [part, h.n, p.tally])
	h.still(); G.main.drive = false; T.ok(true, "explained"); G.fight.leave()
