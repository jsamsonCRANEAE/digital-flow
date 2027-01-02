class_name Fight
extends Node
## Mittens vs. Snowcaps, three or four a side, in one of three games: best of three short rounds, guard your snowman, or everybody
## together against the snowmen who want the cocoa (waves.gd). Several players are all Mittens, or are split over both teams; friends from
## the hollow fill the empty places, and whoever is left over cheers. One button plays it again.

const KINDS := ["bonks", "guard", "waves"]
const GAMES := ["Best of three", "Guard the snowman", "They want our cocoa!"]
const TIME := 60.0; const FIRST := 2      # seconds in a round, rounds to win
const SNOW := 20; const GUARD_TIME := 75.0                  # how much snow is on a snowman you guard
var state := "off"               # off, count, play, rest, end
var kind := "bonks"; var wins := [0, 0]; var round_n := 0; var last := false; var _over := 0.0; var _goal := 8      # last: it is level, and the next bonk decides
var score := [0, 0]; var time := TIME; var count := 0.0; var mine := 0; var streak := 0; var _end := 0.0; var _tick := 9; var sum := [0, 0]
var warm_team: Array[Kid] = []; var cool_team: Array[Kid] = []; var fan: Npc; var rounds := 0; var even := false      # even: players on both sides, so friends on both sides throw equally well
var men: Array = [null, null]; var guards: Array = [null, null]; var waves: Waves; var drop := {}; var _drop := 12.0; var _said := {}; var prizes: Array = []

## Who plays with whom: [Mittens, Snowcaps], as places at the table. Against each other the pairs change every fight, so that everybody
## gets to play with everybody.
static func sides(n: int, rivals: bool, round_: int) -> Array:
	if not rivals or n < 2: return [range(n), []]
	if n == 2: return [[0], [1]]
	if n == 3: var a := round_ % 3; return [[a], [(a + 1) % 3, (a + 2) % 3]]
	var with := 1 + round_ % 3; return [[0, with], [1, 2, 3].filter(func(i: int) -> bool: return i != with)]
static func strong(n: int) -> int: return 3 if n < 3 else 4      # how many a side

## Ten ways to share out five friends: the first two are Mittens, the others are not. In ten matches everybody is with you four times.
static func order(i: int) -> Array:
	var j := posmod(i, 10); var a := j * 2 % 5; var b := (a + (1 if j < 5 else 2)) % 5
	return [mini(a, b), maxi(a, b)] + range(5).filter(func(k: int) -> bool: return k != a and k != b)
func friends_now(key: String) -> Array: return order(int(G.main.stats.get(key, 0))).map(func(i: int) -> Npc: return G.main.npcs[i])

## [Mittens, Snowcaps, whoever watches] for the next fight.
func line_up() -> Array:
	if KINDS[G.cfg.game] == "waves": # all of you, and a friend or two when you are few
		var us: Array[Kid] = []; var none: Array[Kid] = []; us.append_array(G.about()); us.append_array(friends_now("evenings").slice(0, maxi(0, 3 - G.about().size()))); return [us, none, null]
	var who := sides(G.about().size(), G.cfg.rivals, rounds); var size := strong(G.about().size()); var warm: Array[Kid] = []; var cool: Array[Kid] = []; var rest: Npc = null
	for i: int in who[0]: warm.append(G.about()[i])
	for i: int in who[1]: cool.append(G.about()[i])
	for n: Npc in friends_now("pairs"): # other friends beside you every time
		if warm.size() < size: warm.append(n)
		elif cool.size() < size: cool.append(n)
		else: rest = n
	return [warm, cool, rest]
func who_plays() -> String:
	var a := line_up(); var say := func(t: Array) -> String: var n := t.map(func(k: Kid) -> String: return k.kname); return "%s and %s" % [", ".join(n.slice(0, -1)), n[-1]]
	if a[1].is_empty(): return "%s guard the kettle." % say.call(a[0])
	return "%s against %s.%s" % [say.call(a[0]), say.call(a[1]), "" if a[2] == null else " %s cheers." % a[2].kname]

## Bonks that take a round: more of you throw more.
static func goal() -> int: return 8 if strong(G.about().size()) == 3 else 12
func rules() -> String: return ["First to %d bonks takes the round. Two rounds win." % goal(), "Knock the snow off theirs. Keep yours standing.", "Keep them off your mugs for %d waves. They only want to get warm." % Waves.EVENING][G.cfg.game]

func begin() -> void:
	if state == "end": leave()
	if state != "off": return
	kind = KINDS[G.cfg.game]; _was = {}
	for pl in G.about(): _up(pl)
	G.friends.stop(); _goal = goal()
	wins = [0, 0]; sum = [0, 0]; round_n = 0; mine = 0; prizes = []; _said = {}
	G.peak_game.stop(); G.naughty.morning(); var who := line_up(); rounds += 1; var turn_ := "evenings" if kind == "waves" else "pairs"; G.main.stats[turn_] = int(G.main.stats.get(turn_, 0)) + 1; warm_team = who[0]; cool_team = who[1]; fan = who[2]; even = not cool_team.is_empty() and cool_team[0] is Player
	for k in warm_team + cool_team: k.tally = {}
	if fan: # somebody has to do the cheering
		if fan.mode in ["sit", "angel"]: fan.get_up()
		fan.seat = -1; fan.act = "post"; fan.goal = Vector3(World.ARENA.x - 17.6, 0, World.ARENA.y - 2.4); fan.act_t = 999.0; fan.stuck = 0.0
	if kind == "waves": waves = Waves.new(); add_child(waves); waves.setup()
	G.world.bell_swing = 0.7; G.sfx.play("bell", G.world.bell.position, 2.0)
	_line(); G.ui.fight_hud(true)

## Whatever you were doing, you are on your feet now.
func _up(pl: Player) -> void:
	if pl.mode == "sled": pl.sled.dismount()
	if pl.mode in ["glide", "lift", "queue"]: G.peak_game.lose(pl)
	if pl.mode in ["ride", "pillion"]: G.turn(pl, pl.mount.lose.bind(pl))
	if pl.mode == "roll": G.builds.set_down(pl)
	if G.house: G.house.forget(pl)      # no half open door
	if pl.mode in ["sit", "angel", "rest"]: pl.mode = "free"
	pl.bonks = 0

## Who logged in during the match, or whose controller was away for a while, is in from the next round (or the next wave) on: on the side they
## were on before, or where players are fewer. A friend makes room, and a friend steps in where somebody went home. Who was in this very match a
## moment ago does not wait: their place is still warm.
var _was := {}      # which side somebody was on: peg -> team
func let_in(back_only := false) -> void:
	var there := func(side: Array[Kid]) -> int: return side.filter(func(k: Kid) -> bool: return k is Player).size()
	var versus: bool = there.call(cool_team) > 0 or 1 in _was.values()
	for p in G.players:
		if p.in_fight or back_only and not _was.has(p.peg): continue
		var t: int = 0 if not versus else int(_was.get(p.peg, 1 if there.call(cool_team) < there.call(warm_team) else 0)); var side := cool_team if t == 1 else warm_team
		if kind != "waves" and side.size() >= maxi(warm_team.size(), cool_team.size()):
			var i := side.rfind_custom(func(k: Kid) -> bool: return k is Npc)
			if i >= 0: var n: Npc = side[i]; side.remove_at(i); n.set_team(t, false); n.fresh(); n.crouch = false; n.leave_fight()
		side.append(p); G.friends.stop() if G.friends.talker == p else null; _up(p); p.tally = {}
		if kind != "waves" and not back_only: continue      # _line puts everybody in their place
		var s := -1.0 if t == 0 else 1.0; var q := waves.post(warm_team.size() - 1) if waves else Vector3(World.ARENA.x + s * 13.2, 0, World.ARENA.y + [0.0, -4.6, 4.6, 1.7][clampi(side.size() - 1, 0, 3)])
		p.set_team(t, true); p.fresh(); q = G.world.push_out(q, 0.3); p.position = G.world.at(q.x, q.z); p.vel = Vector3.ZERO; p.yaw = PI / 2 * s; p.cam_yaw = p.yaw; p.ammo = 4; p.charge = -1.0; p.mug = 0.0; p.pack_t = -1.0; p.safe = 1.6; p.reset_physics_interpolation()
	if kind == "waves" or back_only: return
	while warm_team.size() != cool_team.size():
		var spare := G.main.npcs.filter(func(n: Npc) -> bool: return not n in warm_team and not n in cool_team); if spare.is_empty(): break
		if fan == spare[0]: fan = null
		if spare[0].mode in ["sit", "angel"]: spare[0].get_up(); spare[0].seat = -1
		spare[0].tally = {}; (warm_team if warm_team.size() < cool_team.size() else cool_team).append(spare[0])
	even = there.call(cool_team) > 0
## A match is on. Whoever is not in it goes on with their day, and may cheer.
func busy() -> bool: return state in ["count", "play", "rest"]
func cheer_on(p: Player) -> void: p.cheer = 1.6; if fan: fan.cheer = 1.6

## Everybody to their places: the start of a round.
func _line() -> void:
	if round_n > 0: let_in()
	state = "count"; count = 3.6 if round_n == 0 else 2.9; _tick = 4; round_n += 1; last = false; _over = 0.0; time = GUARD_TIME if kind == "guard" else TIME; streak = 0
	score = [SNOW, SNOW] if kind == "guard" else [0, 0]; G.balls.clear(); _clear_drop(); _drop = randf_range(9.0, 13.0); _clear_men()
	for w in G.builds.walls: if w.fort: w.restore()
	if kind == "guard": for t in 2: men[t] = G.builds.figure(World.ARENA.x + (13.4 if t else -13.4), World.ARENA.y, -PI / 2 if t == 0 else PI / 2, [0.64, 0.47, 0.34], 1 if t == 0 else 4, 0.95); var o := ring(t, 0.95); men[t].add_child(o); o.position.y = 0.07
	for t in 2: guards[t] = _softest(warm_team if t == 0 else cool_team) if kind == "guard" else null
	for t in 2:
		var list := warm_team if t == 0 else cool_team; var s := -1.0 if t == 0 else 1.0; var size := maxi(3, list.size())
		for i in list.size():
			var k := list[i]; if k.mode in ["sit", "angel", "rest"]: k.mode = "free"
			k.set_team(t, true); k.fresh()
			var z: float = ([0.0, -4.6, 4.6] if size == 3 else [-1.7, 1.7, -5.4, 5.4])[i]; var x := 13.2 - (0.0 if i else 0.4)
			if kind == "guard" and absf(z) < 2.0: x = 12.0; z = z if z != 0.0 else 1.7
			if kind == "waves": x = Waves.POT.x * -1.0 - 1.6; z = [0.0, -2.6, 2.6, -4.6][i]
			k.position = G.world.at(World.ARENA.x + s * x, World.ARENA.y + z); k.vel = Vector3.ZERO; k.vy = 0.0; k.grounded = true
			k.yaw = PI / 2 * s; k.plop = 0.0; k.stun = 0.0; k.safe = 0.0; k.cheer = 0.0; k.wave = 0.0
			if k is Npc: k.enter_fight()
	for pl in G.players: if pl.in_fight: pl.cam_yaw = -PI / 2 if pl.team == 0 else PI / 2; pl.cam_pitch = -0.16; pl.ammo = 4; pl.charge = -1.0; pl.mug = 0.0; pl.pack_t = -1.0; pl.streak = 0

func claim_cover(k: Kid) -> Dictionary:
	var s := -1.0 if k.team == 0 else 1.0; var best: Dictionary = {}; var bs := -INF
	var used := []
	for o in (warm_team if k.team == 0 else cool_team): if o != k and o is Npc and not o.cover.is_empty(): used.append(o.cover.ref)
	for w in G.builds.walls:
		if not w.alive or used.has(w) or absf(w.position.x - World.ARENA.x) > 14 or absf(w.position.z - World.ARENA.y) > 11: continue
		var side: float = (w.position.x - World.ARENA.x) * s
		if side < -1.0: continue
		var sc := randf() * 7.0 - k.position.distance_to(w.position) * 0.35 - (2.5 if side < 2.0 else 0.0)
		if sc > bs: bs = sc; best = {"ref": w, "owner": k, "pos": w.position + Vector3(s * 0.72, 0, 0)}
	return best

## Whoever catches best stands in front of the snowman.
func _softest(side: Array[Kid]) -> Npc:
	var best: Npc = null
	for k in side: if k is Npc and (best == null or k._style()[6] > best._style()[6]): best = k
	return best

## Nobody in front of that snowman just now: bonked, or still finding their hat.
func clear_way(t: int) -> bool: return guards[t] == null or guards[t].plop > 0.0 or guards[t]._shy > 0.0

## Rivals share their attention: only so many may pick on one player at once.
func pick_foe(k: Kid) -> Kid:
	var foes := cool_team if k.team == 0 else warm_team; var best: Kid = null; var bs := INF
	for f in foes:
		if f.plop > 0.0 or f.safe > 0.6: continue
		if f is Player and k is Npc:
			var on_me := 0; for o in (warm_team if k.team == 0 else cool_team): if o is Npc and o != k and o.foe == f: on_me += 1
			if on_me >= [1, 2, 3][G.cfg.difficulty] or time > (GUARD_TIME if kind == "guard" else TIME) - 3.0: continue
		var d := f.position.distance_to(k.position) + randf() * 5.0 + (3.0 if f.crouch else 0.0)
		if d < bs and d < 32.0: bs = d; best = f
	return best

func on_hit(a: Kid, b: Kid, ball: Balls.Ball = null) -> void:
	if state != "play" or b == null or not b.in_fight: return
	if b is Player: b.streak = 0; G.sfx.ui("ouch", -4.0); if not a is Player: streak = 0
	b.note("ow")
	if a == null or not a.in_fight or a.team == b.team: return
	var pts := 2 if ball and ball.back else 1
	if fan and fan.mode == "free" and randf() < 0.5: fan.cheer = 1.2
	credit(a, pts, b.chest() + Vector3.UP * 0.5, ball)
	if a is Npc and not b is Player: G.sfx.ui("point" if a.team == 0 else "ouch", -12.0)
	if kind == "guard" and b == guards[b.team] and men[b.team] and state == "play": # whoever stands in front of it falls right against it
		score[b.team] = maxi(1, score[b.team] - 1); men[b.team].wob = 1.0; G.ui.pop_score(b.team); a.note("chip"); G.fx.burst(b.chest(), Vector3.UP, 1.2)
		if a is Player and not _said.has("fell"): _said.fell = true; tell(a, "%s fell right against it. The way is clear!" % b.kname, 2.4)
	if kind != "bonks": return
	score[a.team] = mini(_goal, score[a.team] + pts); G.ui.pop_score(a.team)
	if score[a.team] >= _goal or last: _round_over(a.team)

## Somebody's snowball did something worth counting.
func credit(a: Kid, pts: int, at: Vector3, ball: Balls.Ball = null, chain := true) -> void:
	a.note("bonk", pts); sum[a.team] += pts
	if not a is Player: return
	var p := a as Player; if p == G.players[0]: mine += pts
	if p.chain <= 0.0: p.streak = 0
	p.bonks += pts
	if chain: p.streak = p.streak + 1 if p.blizzard <= 0.0 else 0; p.chain = 9.0
	streak = p.streak
	G.sfx.ui("point", 0.0, 1.0 + clampf(streak - 1, 0, 4) * 0.09); G.ui.hitmark(p); G.fx.sparkle(at, 18 if ball and ball.gold else 10)
	var need := 8 if kind == "waves" else 3
	if p.blizzard <= 0.0 and p.streak >= need: p.streak = 0; p.blizzard = 5.0; p.note("blizzard"); G.sfx.ui("shimmer", 0.0, 0.8); G.sfx.ui("go", -4.0, 1.2); G.pad.buzz(0.8, 0.4, 0.4, p); tell(p, "Blizzard!  Throw, throw, throw!", 2.0)
	elif ball and ball.back and pts > 1: tell(p, "Caught it, threw it back: counts double!", 1.6)
	elif chain and p.blizzard <= 0.0 and p.streak == need - 1: tell(p, "%s in a row!  One more makes a blizzard" % ["Two", "Seven"][int(need == 8)], 1.6)
func tell(p: Player, t: String, d: float) -> void: G.turn(p, func() -> void: G.ui.toast(t, d))

func on_catch(k: Kid, b: Balls.Ball) -> void:
	G.days.about("caught", k.kname)      # for tomorrow's talk: who caught how many, and whose it was
	if k is Player and b.who is Npc: G.days.about("caught_from", b.who.kname)
	elif k is Npc and b.who is Player: G.days.about("caught_yours", k.kname)
	if k is Player: tell(k, "Caught!  Throw it back: it counts double", 1.8); G.main.task("catch")
	elif b.who is Player and k == guards[k.team] and not _said.has("guard"): _said.guard = true; tell(b.who, "%s is guarding it. Bonk them, then throw!" % k.kname, 3.0)
	elif b.who is Player: tell(b.who, "%s caught it!" % k.kname, 1.4)
	G.ink.hit(k.chest() + G.fwd(k.facing()) * 0.35, b.v.normalized(), 1 - b.team, false, "GOT IT!")

## A ring in the snow says whose it is: white on white is hard to see. Gold for the uninvited.
var _rings := {}
func ring(t: int, r: float) -> MeshInstance3D:
	var key := "%d %.1f" % [t, r]
	if t < 2: var g := MeshInstance3D.new(); g.mesh = Badge.ring(t, r); var k := G.soft(0.0); k.set_shader_parameter("tint", Badge.tone(t)); g.material_override = k; g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return g
	if not _rings.has(key): var m := MK.new().torus(Vector3.ZERO, r, 0.035, Color.WHITE, 28, 6, 0.9, 0, Vector3.ZERO, Vector3(1, 0.5, 1)).cubes(0.05, G.soft(0.0), false); (m.mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("tint", Color("ffc62e") if t > 1 else (G.WARM.lightened(0.25) if t == 0 else G.COOL.lightened(0.3))); _rings[key] = m.mesh; m.free()
	var o := MeshInstance3D.new(); o.mesh = _rings[key]; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return o

## Is something of ours in the way of this ball?
func stopped(b: Balls.Ball) -> bool:
	if state != "play": return false
	if kind == "waves": return waves.stopped(b)
	if kind == "guard" and b.team >= 0:
		var q: Builds.Pile = men[1 - b.team]; if q == null or not _hits(q, b.p, b.r): return false
		if b.saver and b.saver.plop <= 0.0 and not b.big and G.flat(b.saver.position - b.p).length() < 2.6: # not on their watch
			b.saver.caught(b); on_catch(b.saver, b)
			return true
		if not b.big: _chip(1 - b.team, b)
		return true
	return false
func _hits(q: Builds.Pile, at: Vector3, r: float) -> bool:
	var y := at.y - q.position.y; return y < q.top() * q.scale.y + r and G.flat(at - q.position).length() < (q.radii[0] + 0.04 if y < q.radii[0] * 1.9 * q.scale.y else q.radii[1]) * q.scale.x + r
func _chip(t: int, b: Balls.Ball) -> void:
	var q: Builds.Pile = men[t]; var n := (3 if b.big else (2 if b.perfect else 1)) * (2 if b.back else 1); score[t] = maxi(0, score[t] - n)
	q.wob = 1.0; q.scale = Vector3.ONE * lerpf(0.70, 1.0, float(score[t]) / SNOW); q.col.r = 0.57 * q.scale.x
	G.fx.burst(b.p, -b.v.normalized(), 1.5 if n > 1 else 1.1); G.sfx.play("hit%d" % (randi() % 3), b.p, 1.0, 0.8); G.ink.hit(b.p, b.v.normalized(), b.team, n > 1); G.ui.pop_score(t)
	if b.who: credit(b.who, n, b.p, b, false); b.who.note("chip", n)
	if score[t] <= 0:
		for i in 9: G.fx.burst(q.position + Vector3(randf_range(-0.6, 0.6), randf_range(0.2, 2.0), randf_range(-0.6, 0.6)), Vector3.UP, 1.6)
		G.sfx.play("crumble", q.position, 4.0, 0.7); G.world.dyn.erase(q.col); q.queue_free(); men[t] = null; _round_over(1 - t)
	elif last: _round_over(1 - t)
func splashed(b: Balls.Ball) -> void:
	if state != "play": return
	if kind == "waves": waves.splashed(b); return
	if kind == "guard" and men[1 - b.team] and G.flat(men[1 - b.team].position - b.p).length() < 2.4: _chip(1 - b.team, b)

# ---------------------------------------------------------------- things that land in the middle
const DROPS := {"giant": "A giant snowball!  Slow, but nobody nearby stays dry", "triple": "Three at once, four times", "cocoa": "Hot cocoa!  Quick feet, quick hands"}
func _drops(dt: float) -> void:
	if drop.is_empty():
		_drop -= dt; if _drop > 0.0: return
		var at := Vector3.ZERO; for i in 12:
			at = G.world.at(World.ARENA.x + randf_range(-2.4, 2.4) + (-3.0 if kind == "waves" else 0.0), World.ARENA.y + randf_range(-9.0, 9.0))
			if G.world.push_out(at + Vector3.UP * 0.2, 0.7).distance_to(at + Vector3.UP * 0.2) < 0.05: break
		launch(DROPS.keys().pick_random(), at); return
	drop.t += dt; var n: Node3D = drop.node; var h := maxf(0.0, 9.0 - drop.t * 3.6); var down := h <= 0.0
	n.position = drop.p + Vector3(sin(drop.t * 2.0) * 0.25 * minf(1.0, h), h + (sin(drop.t * 3.0) * 0.06 + 0.12 if down else 0.0), 0); n.rotation.y = drop.t * 0.9; n.rotation.z = sin(drop.t * 2.3) * 0.12 * minf(1.0, h)
	if down and not drop.down: drop.down = true; (n.get_child(1) as Node3D).visible = false; G.fx.burst(drop.p, Vector3.UP, 1.0); G.sfx.play("hit1", drop.p, -4.0, 0.8)
	if randf() < dt * 14.0: G.fx.emit(Fx.SPARK, n.position + Fx.rnd(0.4) + Vector3.UP * 0.3, Vector3(0, 0.6, 0), 0.9, 0.12, 0.0, 0.5, 0.0, Color(1, 0.88, 0.5))
	if h > 1.2: return
	for k in warm_team + cool_team: if k.plop <= 0.0 and G.flat(k.position - drop.p).length() < 0.95: take(k); return
	if drop.t > 26.0: _clear_drop(); _drop = 5.0
func _present(what: String) -> Node3D: # what hangs on the parachute, and the parachute
	var n := Node3D.new(); var m := MK.new(); var c := MK.new(); var red := Color("e2604f")
	match what:
		"giant": m.ball(Vector3(0, 0.34, 0), Vector3.ONE * 0.34, G.SNOW, 18); m.torus(Vector3(0, 0.34, 0), 0.33, 0.045, red, 20, 6)
		"triple": for i in 3: var a := TAU * i / 3.0; m.ball(Vector3(cos(a) * 0.19, 0.17, sin(a) * 0.19), Vector3.ONE * 0.17, [Color("ffd36b"), Color("9cc4ff"), Color("ffb0a0")][i], 12)
		_: m.lathe([Vector2(0.001, 0.0), Vector2(0.19, 0.0), Vector2(0.21, 0.36), Vector2(0.17, 0.36), Vector2(0.16, 0.30), Vector2(0.001, 0.30)], Transform3D(), red, 18); m.torus(Vector3(0.23, 0.19, 0), 0.09, 0.03, red, 12, 5); m.ball(Vector3(0, 0.33, 0), Vector3(0.13, 0.05, 0.13), Color("fff3e0"), 10)
	c.lathe([Vector2(0.62, 1.25), Vector2(0.55, 1.46), Vector2(0.32, 1.62), Vector2(0.001, 1.68), Vector2(0.001, 1.60), Vector2(0.30, 1.54), Vector2(0.50, 1.40)], Transform3D(), Color("ffd36b"), 20); for i in 4: var a := TAU * i / 4.0 + 0.4; c.cyl(Vector3(cos(a) * 0.18, 0.45, sin(a) * 0.18), Vector3(cos(a) * 0.58, 1.27, sin(a) * 0.58), 0.014, 0.014, Color("f6efe2"), 5)
	n.add_child(m.cubes(0.04, G.snow_mat, true, true)); n.add_child(c.cubes(0.04, G.snow_mat, true, true)); return n
func launch(what: String, at: Vector3) -> void:
	var n: Node3D = MK.soon(_present.bind(what)); n.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; add_child(n); n.position = at + Vector3.UP * 9.0; n.reset_physics_interpolation()
	drop = {"node": n, "what": what, "p": at, "t": 0.0, "down": false}; G.sfx.play("shimmer", at, 0.0, 1.2)
	if not _said.has("drop"): _said.drop = true; G.ui.toast("Something is coming down in the middle!", 2.6)
func take(k: Kid) -> void:
	var what: String = drop.what; k.note("find"); G.fx.sparkle(drop.p + Vector3.UP * 0.4, 22); G.sfx.play("pickup", drop.p, 0.0)
	match what:
		"giant": k.special = "giant"; k.loads = 1; k.ammo = maxi(k.ammo, 1); k.pack_t = -1.0
		"triple": k.special = "triple"; k.loads = 4; k.ammo = k.max_ammo(); k.pack_t = -1.0
		_: k.warm = maxf(k.warm, 14.0); k.zest = maxf(k.zest, 8.0); k.ammo = k.max_ammo()
	if k is Player: tell(k, DROPS[what], 2.6); G.pad.buzz(0.4, 0.2, 0.15, k)
	elif k.team == 1: G.ui.toast("%s got the %s!" % [k.kname, {"giant": "giant snowball", "triple": "three-at-once", "cocoa": "cocoa"}[what]], 1.8)
	_clear_drop(); _drop = randf_range(12.0, 17.0)
func _clear_drop() -> void: if not drop.is_empty(): drop.node.queue_free(); drop = {}
func _clear_men() -> void:
	for t in 2: if men[t]: G.world.dyn.erase(men[t].col); men[t].queue_free(); men[t] = null

# ---------------------------------------------------------------- how it ends, and how it starts again
func _round_over(win: int) -> void:
	if state != "play": return
	if win >= 0: wins[win] += 1
	if wins.max() >= FIRST or round_n >= 3: _finish(); return
	state = "rest"; _end = 4.6; G.ui.fight_marks(); _rest(win)
	G.sfx.ui("win" if win == 0 or even and win >= 0 else "done", -5.0, 1.15)
	G.ui.banner(["This round goes to the Mittens", "This round goes to the Snowcaps", "Nobody's round. Everybody's cold."][win if win >= 0 else 2], "%d - %d%s" % [wins[0], wins[1], tip()], 4.4)
func _rest(win: int) -> void:
	for k in warm_team + cool_team:
		k.charge = -1.0; k.crouch = false; k.face = NAN; k.plop = 0.0; k.blizzard = 0.0; k.pack_t = -1.0
		if win == -1 or k.team == win: k.cheer = 3.6
		else: k.giggle = 2.0
	if fan: fan.cheer = 3.0
## One thing worth trying next, and only what you have not done yet.
func tip() -> String:
	var got := func(k: String) -> bool: return G.players.any(func(p: Player) -> bool: return p.tally.has(k))
	if kind == "guard" and not _said.has("clear"): _said.clear = true; return "\nTry this: bonk whoever stands in front of the snowman, then throw at it"
	if not got.call("gold") and not _said.has("gold"): _said.gold = true; return "\nTry this: let go the moment the ring turns gold"
	if not got.call("catch") and not _said.has("catch"): _said.catch = true; return "\nTry this: %s just before a snowball lands, and you catch it" % G.main.key("pack")
	if not got.call("find") and not _said.has("find"): _said.find = true; return "\nTry this: run for what lands in the middle"
	return ""

func _finish() -> void:
	state = "end"; _end = 40.0; _over = 0.0; _clear_drop(); var win := -1
	if kind == "waves": win = 0
	else: win = 0 if wins[0] > wins[1] else (1 if wins[1] > wins[0] else -1)
	_rest(win); prizes = awards()
	for k in warm_team + cool_team:
		if win == -1 or k.team == win: k.cheer = 6.0
		else: k.wave = 5.0
	if fan: fan.cheer = 6.0
	G.sfx.ui("win" if win == 0 or even else "done", 0.0); G.sfx.play("yay", G.players[0].position, -2.0)
	for i in 60: G.fx.emit(Fx.SPARK, G.players[i % G.players.size()].position + Vector3(randf_range(-6, 6), randf_range(3, 6), randf_range(-6, 6)), Fx.rnd(0.6), randf_range(1.5, 3.5), randf_range(0.1, 0.24), 0.9, 0.8, 0.0, [G.WARM.lightened(0.3), Color("ffd36b"), Color("8fc4ff"), Color("9fe0b0")][i % 4])
	var s := G.main.stats
	if kind == "waves": _evening()
	else:
		G.ui.show_prizes(["The Mittens win!", "The Snowcaps win!", "A perfect tie!"][win if win >= 0 else 2], "%d - %d" % [wins[0], wins[1]] + ("" if win == 0 or even else "   ·   Warm hands, cold noses"), prizes); G.days.log.fight = [wins[0], wins[1]]; G.days.log.match = {"game": kind, "with": _names(warm_team), "against": _names(cool_team), "rounds": [wins[0], wins[1]], "level": int(G.cfg.difficulty)}
		if warm_team.size() > 3 or fan or not usual(): G.days.log.mixed = true      # not the usual teams: friends' lines about it would not be true
		else: G.days.log.erase("mixed")
	if kind != "waves": Group.take()
	G.ui.fight_marks(); G.main.task("fight"); if kind != "waves": s.fights += 1; s.wins += int(win == 0)
	G.main.save_game()

## Everybody is best at something. All of it counted, none of it made up: whoever stands out most in a thing gets it, players first.
const PRIZES := {"catch": ["Softest hands", "%d caught", "%d caught", 2.6], "gold": ["Golden arm", "%d perfect throw", "%d perfect throws", 1.5], "chip": ["Snowman trouble", "%d off the snowman", "%d off the snowman", 1.0], "bonk": ["Busiest mittens", "%d bonk", "%d bonks", 1.0], "find": ["First to the middle", "%d find", "%d finds", 1.9], "blizzard": ["A one-person blizzard", "%d time", "%d times", 2.4], "save": ["Keeper of the mugs", "%d mug saved", "%d mugs saved", 2.8], "dodge": ["Hard to hit", "%d just missed", "%d just missed", 0.7], "ow": ["Best snowball magnet", "bonked %d time", "bonked %d times", 0.6], "thrown": ["Never out of snow", "%d thrown", "%d thrown", 0.4]}
func awards() -> Array:
	var all: Array[Kid] = []; for k in warm_team + cool_team: if k is Player: all.append(k)
	var you := all.size(); var rest: Array[Kid] = []; for k in warm_team + cool_team: if k is Npc: rest.append(k)
	rest.sort_custom(func(a: Kid, b: Kid) -> bool: return int(a.tally.get("bonk", 0)) > int(b.tally.get("bonk", 0))); all.append_array(rest)
	var out := []; var gone := {}; var mean := {}
	for t: String in PRIZES: var n := 0.0; for k in all: n += int(k.tally.get(t, 0)); mean[t] = n / maxi(1, all.size())
	for i in mini(all.size(), maxi(3, you)):
		var k := all[i]; var best := ""; var bs := 0.0
		for t: String in PRIZES:
			var n := int(k.tally.get(t, 0)); if n <= 0 or gone.has(t): continue
			var v: float = n / (mean[t] + 0.6) * PRIZES[t][3]; if v > bs: bs = v; best = t
		if best == "": out.append([k, "Good company", "always"]); continue
		gone[best] = true; var n := int(k.tally[best]); out.append([k, PRIZES[best][0], (PRIZES[best][1] if n == 1 else PRIZES[best][2]) % n])
	return out

func ready() -> bool: return state == "end" and _over > 1.2      # not with the last throw still in your fingers
func again() -> void:
	if state != "end": return
	if can_stay(): stay_up()
	else: leave(); begin()

# ---------------------------------------------------------------- an evening with the cocoa
static func _names(side: Array[Kid]) -> Array: return side.filter(func(k: Kid) -> bool: return k is Npc).map(func(k: Kid) -> String: return k.kname)
## Twelve waves are the evening. After that the same button means: a little longer.
func can_stay() -> bool: return kind == "waves" and waves != null and waves.won and not waves.late
func more() -> String: return "Stay up late" if can_stay() else "Again!"
func stay_up() -> void:
	state = "play"; prizes = []; _over = 0.0; waves.stay(); G.ui.fight_hud(true)
	for k in warm_team: k.cheer = 0.0; k.wave = 0.0
## How it went: for the page at the end, the records and the diary. A record belongs to a level and to how many you were, and it is only
## mentioned when it is beaten. `wave` is the furthest anybody ever got, as it always was.
func _evening() -> void:
	var s := G.main.stats; var w := waves; var old := int(s.get("wave", 0)); s.wave = maxi(old, w.n); G.days.log.waves = maxi(int(G.days.log.get("waves", 0)), w.n)
	var all: Dictionary = s.waves if s.get("waves") is Dictionary else {}; var key := "%d-%d" % [int(G.cfg.difficulty), w.hands]
	if w.before < 0: w.before = int(all.get(key, 0))
	all[key] = maxi(int(all.get(key, 0)), w.n); s.waves = all
	var saved := {}; for k in warm_team: if k.tally.has("save"): saved[k.kname] = int(k.tally.save)
	G.days.log.cocoa = {"wave": w.n, "mugs": w.mugs, "won": w.won, "late": w.late, "with": _names(warm_team), "saved": saved, "level": int(G.cfg.difficulty)}
	var line := "The snowmen got their cocoa. They loved it, and only melted a little."; var title := "Wave %d" % w.n
	if w.late: line = "You stayed up late. The snowmen got the last of the cocoa, and they loved it."
	elif w.won: title = "The cocoa is safe!"; line = "%s. The snowmen had one too. They only had to ask." % ("One mug left over" if w.mugs == 1 else "%d mugs left over" % w.mugs)
	G.ui.show_prizes(title, line + ("\nYour best yet!" if w.before > 0 and w.n > w.before else ""), prizes)

## Juniper and Bram with you, the other three against you.
func usual() -> bool: return G.main.npcs.size() == 5 and warm_team.has(G.main.npcs[0]) and warm_team.has(G.main.npcs[1]) and cool_team.has(G.main.npcs[2]) and cool_team.has(G.main.npcs[3]) and cool_team.has(G.main.npcs[4])

## "you landed 5", or everybody's by name.
func landed() -> String: return "you landed %d" % mine if G.players.size() < 2 else "   ".join(G.players.map(func(p: Player) -> String: return "%s %d" % [p.kname, p.bonks]))

## A player goes home in the middle of it. The rest play on.
func without(p: Player) -> void:
	if state == "off": return
	if p.in_fight: _was[p.peg] = p.team
	warm_team.erase(p); cool_team.erase(p); p.set_team(p.team, false); p.fresh()
func leave() -> void:
	if state == "off": return
	state = "off"; G.ui.fight_hud(false); if fan: fan.act_t = 1.0; fan = null
	_clear_drop(); _clear_men(); if waves: waves.queue_free(); waves = null
	for k in warm_team + cool_team:
		k.set_team(k.team, false); k.crouch = false; k.fresh()
		if k is Npc: k.leave_fight()

func step(dt: float) -> void:
	for p in G.players: p.chain = maxf(0.0, p.chain - dt)
	if state != "off" and not _was.is_empty() and G.about().any(func(p: Player) -> bool: return not p.in_fight and _was.has(p.peg)): let_in(true)
	if busy(): for p in G.about(): if not p.in_fight and not _said.has(p): _said[p] = true; tell(p, "A match is on. You are in from the next %s!" % ("wave" if waves else "round" if round_n < 3 else "one"), 4.0)
	match state:
		"count":
			count -= dt; var c := ceili(count - 0.6)
			if c < _tick and c > 0: _tick = c; G.ui.big(str(c)); G.sfx.ui("count", 0.0, 1.0)
			if count <= 0.6 and _tick > 0:
				_tick = 0; G.ui.big("Snowballs!"); G.sfx.ui("go"); state = "play"; var who := [warm_team.back()] if not warm_team.is_empty() else []; if not cool_team.is_empty(): who.append(cool_team.back() if cool_team[0] is Player else cool_team[0])
				for k: Kid in who: k.act_out("point")      # "there they are!"
		"play":
			for p in G.players: if p.in_fight and G.flat(p.position - Vector3(World.ARENA.x, 0, World.ARENA.y)).length() > 30.0: G.be(p); G.ui.toast("The fight is back the other way!", 0.5); G.home()
			if waves == null or waves.show < 0.0: _drops(dt)
			if kind != "waves": _clock(dt); return
			waves.step(dt); if waves.lost or waves.done: waves.done = false; _finish()
		"rest":
			_end -= dt
			if _end <= 0.0: _line(); G.ui.fight_hud(true)
		"end":
			_end -= dt; _over += dt      # nobody has to press anything to stop: just wander off
			if _end <= 0.0 or ready() and G.players.all(func(p: Player) -> bool: return G.flat(p.position - Vector3(World.ARENA.x, 0, World.ARENA.y)).length() > 18.5): leave()
func _clock(dt: float) -> void:
	time = maxf(0.0, time - dt); var before := time + dt
	for s: float in [3.0, 2.0, 1.0]: if not last and before > s and time <= s: G.sfx.ui("count", -6.0, 1.3)
	if time > 0.0: return
	if score[0] != score[1] and not last: _round_over(0 if score[0] > score[1] else 1)
	elif not last: last = true; G.ui.big("Next one wins!"); G.sfx.ui("go", -3.0, 0.9)
	else: _over += dt; if _over > 25.0: _round_over(-1)
## The side that is behind, if it is behind by enough to matter. Its friends try a little harder.
func behind() -> int:
	if not G.cfg.close or kind == "waves": return -1
	var d: int = score[0] - score[1]; var need := 2 if kind == "bonks" else 3; return 1 if d >= need else (0 if d <= -need else -1)
## What else a throw may be meant for, besides people: [where, how it moves].
func marks(p: Player) -> Array:
	if state != "play" or not p.in_fight: return []
	if kind == "waves": return waves.all.map(func(h: Waves.Hopper) -> Array: return [h.soon(), h.going * 0.48])
	if kind == "guard" and men[1 - p.team]: return [[men[1 - p.team].position + Vector3.UP * 1.1, Vector3.ZERO]]
	return []
## Where a friend throws in "Guard the snowman": at people while somebody stands in front of it, and at the snowman as soon as the way is clear.
func mark(k: Kid) -> Vector3:
	var h := behind(); if kind != "guard" or men[1 - k.team] == null or randf() > (0.9 if h == k.team or clear_way(1 - k.team) else ((0.55 if h < 0 else 0.3) if even else (0.35 if k.team == 0 else 0.6))): return Vector3.INF
	return men[1 - k.team].position + Vector3.UP * 1.45
