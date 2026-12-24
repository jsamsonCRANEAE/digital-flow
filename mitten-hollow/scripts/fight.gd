class_name Fight
extends Node
## Mittens vs. Snowcaps, three a side. First to twelve bonks, or most when the timer runs out.

const GOAL := 12
const TIME := 150.0
var state := "off"               # off, count, play, end
var score := [0, 0]; var time := TIME; var count := 0.0; var mine := 0; var streak := 0; var _end := 0.0; var _tick := 9
var warm_team: Array[Kid] = []; var cool_team: Array[Kid] = []

func begin() -> void:
	if state != "off": return
	var pl := G.player
	if pl.mode == "sled": pl.sled.dismount()
	if pl.mode == "roll": G.builds.set_down(pl)
	if pl.mode in ["sit", "angel"]: pl.mode = "free"
	state = "count"; count = 3.6; _tick = 4; score = [0, 0]; time = TIME; mine = 0; streak = 0
	G.balls.clear()
	for w in G.builds.walls: if w.fort: w.restore()
	warm_team = [pl, G.main.npcs[0], G.main.npcs[1]]; cool_team = [G.main.npcs[2], G.main.npcs[3], G.main.npcs[4]]
	for t in 2:
		var list := warm_team if t == 0 else cool_team; var s := -1.0 if t == 0 else 1.0
		for i in 3:
			var k := list[i]; k.set_team(t, true)
			k.position = G.world.at(World.ARENA.x + s * (13.2 - (0.0 if i else 0.4)), World.ARENA.y + [0.0, -4.6, 4.6][i]); k.vel = Vector3.ZERO; k.vy = 0.0; k.grounded = true
			k.yaw = PI / 2 * s; k.plop = 0.0; k.stun = 0.0; k.safe = 0.0
			if k is Npc: k.enter_fight()
	pl.cam_yaw = -PI / 2; pl.cam_pitch = -0.16; pl.ammo = 4; pl.charge = -1.0; pl.mug = 0.0; pl.pack_t = -1.0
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

## Rivals share their attention: only so many may pick on you at once.
func pick_foe(k: Kid) -> Kid:
	var foes := cool_team if k.team == 0 else warm_team; var best: Kid = null; var bs := INF; var on_me := 0
	for o in (warm_team if k.team == 0 else cool_team): if o is Npc and o != k and o.foe == G.player: on_me += 1
	for f in foes:
		if f.plop > 0.0 or f.safe > 0.6: continue
		if f == G.player and k.team == 1 and (on_me >= [1, 1, 2][G.cfg.difficulty] or time > TIME - 5.0): continue
		var d := f.position.distance_to(k.position) + randf() * 5.0 + (3.0 if f.crouch else 0.0)
		if d < bs and d < 32.0: bs = d; best = f
	return best

func on_hit(a: Kid, b: Kid) -> void:
	if state != "play" or a == null or not a.in_fight or not b.in_fight or a.team == b.team: return
	score[a.team] += 1
	G.ui.pop_score(a.team)
	if a == G.player:
		mine += 1; streak += 1; G.sfx.ui("point", 0.0, 1.0 + minf(streak - 1, 4) * 0.09); G.ui.hitmark(); G.fx.sparkle(b.chest() + Vector3.UP * 0.5, 10)
		if streak >= 2: G.ui.toast(["Two in a row!", "Three in a row!", "On fire! ...on ice?", "Unstoppable!"][mini(streak - 2, 3)], 1.3)
	elif b == G.player: streak = 0; G.sfx.ui("ouch", -4.0)
	else: G.sfx.ui("point" if a.team == 0 else "ouch", -12.0)
	if score[a.team] >= GOAL: _finish()

func _finish() -> void:
	state = "end"; _end = 7.5
	var win := 0 if score[0] > score[1] else (1 if score[1] > score[0] else -1)
	for k in warm_team + cool_team:
		k.charge = -1.0; k.crouch = false; k.face = NAN; k.plop = 0.0
		if win == -1 or k.team == win: k.cheer = 6.0
		else: k.wave = 5.0
	G.sfx.ui("win" if win == 0 else "done", 0.0); G.sfx.play("yay", G.player.position, -2.0)
	for i in 60: G.fx.emit(Fx.SPARK, G.player.position + Vector3(randf_range(-6, 6), randf_range(3, 6), randf_range(-6, 6)), Fx.rnd(0.6), randf_range(1.5, 3.5), randf_range(0.1, 0.24), 0.9, 0.8, 0.0, [G.WARM.lightened(0.3), Color("ffd36b"), Color("8fc4ff"), Color("9fe0b0")][i % 4])
	G.ui.banner(["The Mittens win!", "The Snowcaps win!", "A perfect tie!"][win if win >= 0 else 2], "%d - %d   ·   you landed %d" % [score[0], score[1], mine] + ("" if win == 0 else "\nWarm hands, cold noses. Cocoa's on us."), 6.5)
	G.days.log.fight = [score[0], score[1]]; G.main.task("fight"); G.main.stats.fights += 1; if win == 0: G.main.stats.wins += 1
	G.main.save_game()

func leave() -> void:
	if state == "off": return
	state = "off"; G.ui.fight_hud(false)
	for k in warm_team + cool_team:
		k.set_team(k.team, false); k.crouch = false
		if k is Npc: k.leave_fight()

func step(dt: float) -> void:
	match state:
		"count":
			count -= dt; var c := ceili(count - 0.6)
			if c < _tick and c > 0: _tick = c; G.ui.big(str(c)); G.sfx.ui("count", 0.0, 1.0)
			if count <= 0.6 and _tick > 0: _tick = 0; G.ui.big("Snowballs!"); G.sfx.ui("go"); state = "play"; for k: Kid in [warm_team[1], cool_team[0]]: k.act_out("point")      # "there they are!"
		"play":
			time -= dt
			if time <= 0.0: time = 0.0; _finish()
			if G.flat(G.player.position - Vector3(World.ARENA.x, 0, World.ARENA.y)).length() > 30.0: G.ui.toast("The fight is back the other way!", 0.5)
		"end":
			_end -= dt
			if _end <= 0.0: leave()
