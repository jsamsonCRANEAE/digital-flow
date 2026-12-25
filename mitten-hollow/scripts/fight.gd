class_name Fight
extends Node
## Mittens vs. Snowcaps, three or four a side. First to twelve bonks, or most when the timer runs out.
## Several players are all Mittens, or are split over both teams; friends from the hollow fill the empty places, and whoever is left over cheers.

const GOAL := 12
const TIME := 150.0
var state := "off"               # off, count, play, end
var score := [0, 0]; var time := TIME; var count := 0.0; var mine := 0; var streak := 0; var _end := 0.0; var _tick := 9
var warm_team: Array[Kid] = []; var cool_team: Array[Kid] = []; var fan: Npc; var rounds := 0; var even := false      # even: players on both sides, so friends on both sides throw equally well

## Who plays with whom: [Mittens, Snowcaps], as places at the table. Against each other the pairs change every fight, so that everybody
## gets to play with everybody.
static func sides(n: int, rivals: bool, round_: int) -> Array:
	if not rivals or n < 2: return [range(n), []]
	if n == 2: return [[0], [1]]
	if n == 3: var a := round_ % 3; return [[a], [(a + 1) % 3, (a + 2) % 3]]
	var with := 1 + round_ % 3; return [[0, with], [1, 2, 3].filter(func(i: int) -> bool: return i != with)]
static func strong(n: int) -> int: return 3 if n < 3 else 4      # how many a side

## [Mittens, Snowcaps, whoever watches] for the next fight.
func line_up() -> Array:
	var who := sides(G.players.size(), G.cfg.rivals, rounds); var size := strong(G.players.size()); var warm: Array[Kid] = []; var cool: Array[Kid] = []; var rest: Npc = null
	for i: int in who[0]: warm.append(G.players[i])
	for i: int in who[1]: cool.append(G.players[i])
	for n: Npc in G.main.npcs: # Juniper and Bram stay Mittens as long as there is room
		if warm.size() < size: warm.append(n)
		elif cool.size() < size: cool.append(n)
		else: rest = n
	return [warm, cool, rest]
func who_plays() -> String:
	var a := line_up(); var say := func(t: Array) -> String: var n := t.map(func(k: Kid) -> String: return k.kname); return "%s and %s" % [", ".join(n.slice(0, -1)), n[-1]]
	return "%s against %s.%s" % [say.call(a[0]), say.call(a[1]), "" if a[2] == null else " %s cheers." % a[2].kname]

func begin() -> void:
	if state != "off": return
	for pl in G.players:
		if pl.mode == "sled": pl.sled.dismount()
		if pl.mode == "ride": G.uni.dismount()
		if pl.mode == "roll": G.builds.set_down(pl)
		if pl.mode in ["sit", "angel"]: pl.mode = "free"
		pl.bonks = 0; pl.streak = 0
	G.friends.stop()
	state = "count"; count = 3.6; _tick = 4; score = [0, 0]; time = TIME; mine = 0; streak = 0
	G.balls.clear()
	for w in G.builds.walls: if w.fort: w.restore()
	var who := line_up(); rounds += 1; warm_team = who[0]; cool_team = who[1]; fan = who[2]; even = cool_team[0] is Player; var size := warm_team.size()
	for t in 2:
		var list := warm_team if t == 0 else cool_team; var s := -1.0 if t == 0 else 1.0
		for i in list.size():
			var k := list[i]; k.set_team(t, true)
			k.position = G.world.at(World.ARENA.x + s * (13.2 - (0.0 if i else 0.4)), World.ARENA.y + ([0.0, -4.6, 4.6] if size == 3 else [-1.7, 1.7, -5.4, 5.4])[i]); k.vel = Vector3.ZERO; k.vy = 0.0; k.grounded = true
			k.yaw = PI / 2 * s; k.plop = 0.0; k.stun = 0.0; k.safe = 0.0
			if k is Npc: k.enter_fight()
	for pl in G.players: pl.cam_yaw = -PI / 2 if pl.team == 0 else PI / 2; pl.cam_pitch = -0.16; pl.ammo = 4; pl.charge = -1.0; pl.mug = 0.0; pl.pack_t = -1.0
	if fan: # somebody has to do the cheering
		if fan.mode in ["sit", "angel"]: fan.get_up()
		fan.seat = -1; fan.act = "post"; fan.goal = Vector3(World.ARENA.x - 17.6, 0, World.ARENA.y - 2.4); fan.act_t = TIME + 20.0; fan.stuck = 0.0
	G.world.bell_swing = 0.7; G.sfx.play("bell", G.world.bell.position, 2.0)
	G.ui.fight_hud(true)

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

## Rivals share their attention: only so many may pick on one player at once.
func pick_foe(k: Kid) -> Kid:
	var foes := cool_team if k.team == 0 else warm_team; var best: Kid = null; var bs := INF
	for f in foes:
		if f.plop > 0.0 or f.safe > 0.6: continue
		if f is Player and k is Npc:
			var on_me := 0; for o in (warm_team if k.team == 0 else cool_team): if o is Npc and o != k and o.foe == f: on_me += 1
			if on_me >= [1, 1, 2][G.cfg.difficulty] or time > TIME - 5.0: continue
		var d := f.position.distance_to(k.position) + randf() * 5.0 + (3.0 if f.crouch else 0.0)
		if d < bs and d < 32.0: bs = d; best = f
	return best

func on_hit(a: Kid, b: Kid) -> void:
	if state != "play" or a == null or not a.in_fight or not b.in_fight or a.team == b.team: return
	score[a.team] += 1
	G.ui.pop_score(a.team)
	if fan and fan.mode == "free" and randf() < 0.5: fan.cheer = 1.2
	if b is Player: b.streak = 0
	if a is Player:
		if a == G.players[0]: mine += 1
		a.bonks += 1; a.streak += 1; streak = a.streak; G.sfx.ui("point", 0.0, 1.0 + minf(streak - 1, 4) * 0.09); G.ui.hitmark(a); G.fx.sparkle(b.chest() + Vector3.UP * 0.5, 10)
		if streak >= 2: G.ui.toast(["Two in a row!", "Three in a row!", "On fire! ...on ice?", "Unstoppable!"][mini(streak - 2, 3)], 1.3)
	elif b is Player: streak = 0; G.sfx.ui("ouch", -4.0)
	else: G.sfx.ui("point" if a.team == 0 else "ouch", -12.0)
	if score[a.team] >= GOAL: _finish()

func _finish() -> void:
	state = "end"; _end = 7.5
	var win := 0 if score[0] > score[1] else (1 if score[1] > score[0] else -1)
	for k in warm_team + cool_team:
		k.charge = -1.0; k.crouch = false; k.face = NAN; k.plop = 0.0
		if win == -1 or k.team == win: k.cheer = 6.0
		else: k.wave = 5.0
	if fan: fan.cheer = 6.0
	G.sfx.ui("win" if win == 0 else "done", 0.0); G.sfx.play("yay", G.players[0].position, -2.0)
	for i in 60: G.fx.emit(Fx.SPARK, G.players[i % G.players.size()].position + Vector3(randf_range(-6, 6), randf_range(3, 6), randf_range(-6, 6)), Fx.rnd(0.6), randf_range(1.5, 3.5), randf_range(0.1, 0.24), 0.9, 0.8, 0.0, [G.WARM.lightened(0.3), Color("ffd36b"), Color("8fc4ff"), Color("9fe0b0")][i % 4])
	G.ui.banner(["The Mittens win!", "The Snowcaps win!", "A perfect tie!"][win if win >= 0 else 2], "%d - %d   ·   %s" % [score[0], score[1], landed()] + ("" if win == 0 or even else "\nWarm hands, cold noses. Cocoa's on us."), 6.5)
	G.days.log.fight = [score[0], score[1]]; if warm_team.size() > 3 or fan: G.days.log.mixed = true      # not the usual teams: friends' lines about it would not be true
	else: G.days.log.erase("mixed")
	G.main.task("fight"); G.main.stats.fights += 1; if win == 0: G.main.stats.wins += 1
	G.main.save_game()

## "you landed 5", or everybody's by name.
func landed() -> String: return "you landed %d" % mine if G.players.size() < 2 else "   ".join(G.players.map(func(p: Player) -> String: return "%s %d" % [p.kname, p.bonks]))

## A player goes home in the middle of it. The rest play on.
func without(p: Player) -> void:
	if state == "off": return
	warm_team.erase(p); cool_team.erase(p); p.set_team(p.team, false)
func leave() -> void:
	if state == "off": return
	state = "off"; G.ui.fight_hud(false); if fan: fan.act_t = 1.0; fan = null
	for k in warm_team + cool_team:
		k.set_team(k.team, false); k.crouch = false
		if k is Npc: k.leave_fight()

func step(dt: float) -> void:
	match state:
		"count":
			count -= dt; var c := ceili(count - 0.6)
			if c < _tick and c > 0: _tick = c; G.ui.big(str(c)); G.sfx.ui("count", 0.0, 1.0)
			if count <= 0.6 and _tick > 0: _tick = 0; G.ui.big("Snowballs!"); G.sfx.ui("go"); state = "play"; for k: Kid in [warm_team.back(), cool_team.back() if cool_team[0] is Player else cool_team[0]]: k.act_out("point")      # "there they are!"
		"play":
			time -= dt
			if time <= 0.0: time = 0.0; _finish()
			for p in G.players: if p.in_fight and G.flat(p.position - Vector3(World.ARENA.x, 0, World.ARENA.y)).length() > 30.0: G.be(p); G.ui.toast("The fight is back the other way!", 0.5); G.home()
		"end":
			_end -= dt
			if _end <= 0.0: leave()
