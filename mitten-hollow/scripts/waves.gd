class_name Waves
extends Node3D
## They want our cocoa. Snowmen come hopping out of the pines, wave after wave, and all they want is to be warm. A snowball
## or two and they fall apart; let one through and it takes a mug and runs for it. Hit it before it is over the edge and you get
## the mug back. When the last mug is gone, so is the evening. Keep one for twelve waves, and they come back once more, and say please.

const POT := Vector2(-8.4, 0.0)            # the kettle, seen from the middle of the arena
const MUGS := 5; const EVENING := 12
const KIND := {                            # radii, snowballs it takes, speed, hat
	"small": [[0.30, 0.22, 0.17], 1, 2.05, 5], "quick": [[0.27, 0.21, 0.17], 1, 3.1, 7], "plain": [[0.42, 0.31, 0.23], 2, 1.45, 6], "grump": [[0.40, 0.31, 0.24], 2, 1.35, 11], "king": [[0.86, 0.62, 0.46], 7, 0.85, 1]}

class Hopper:
	var q: Builds.Pile; var what := ""; var hp := 1; var speed := 1.0; var beat := 0.0; var going := Vector3.ZERO; var position := Vector3.ZERO; var up := 0.0; var act := "come"; var mug: Node3D; var arm := -1.0; var cool := 0.0; var way := 0.0; var ring: MeshInstance3D; var out := Vector3.ZERO; var slow := 0.0; var over := 0.0
	func middle() -> Vector3: return position + Vector3.UP * (up + q.top() * 0.5)
	## Where its middle will be in a moment. It may be up on a hop now, or coming down from a wall, and a throw takes a while.
	func soon(t := 0.35) -> Vector3:
		var there := position + going * t; var near := false
		for w in G.builds.walls: near = near or w.alive and G.flat(w.position - there).length() < 1.25
		var goes := 0.95 if near else 0.0
		return position + Vector3.UP * (goes + (over - goes) * exp(-7.0 * t) + 0.10 + q.top() * 0.5)

var n := 0; var mugs := MUGS; var lost := false; var all: Array[Hopper] = []; var left := 0; var _next := 0.0; var _rest := 1.2; var _queue: Array[String] = []; var _cups: Array[Node3D] = []; var _t := 0.0; var _smoke := 0.0; var _ball: MeshInstance3D
var won := false; var late := false; var show := -1.0; var done := false      # twelve waves kept; staying up; how far the goodbye is
var hands := 1; var before := -1; var guests: Array[Hopper] = []             # how many of you there are, and your record before tonight

func pot() -> Vector3: return G.world.at(World.ARENA.x + POT.x, World.ARENA.y + POT.y)
func post(i: int) -> Vector3: return pot() + [Vector3(1.9, 0, 0.6), Vector3(1.3, 0, -2.5), Vector3(1.3, 0, 2.7), Vector3(-1.2, 0, 2.4), Vector3(-1.2, 0, -2.4)][clampi(i, 0, 4)]

func setup() -> void:
	MK.soon(_kit)
	for w: String in KIND: G.builds.cast(KIND[w][0], KIND[w][3])      # model them now, not in the middle of a throw
func _kit() -> void: # the kettle and its mugs
	var m := MK.new(); var p := pot(); var iron := Color("4a4f5c"); var wood := Color("8a5f3f")
	for i in 3: var a := TAU * i / 3.0 + 0.5; m.of(MK.WOOD).cyl(Vector3(cos(a) * 0.52, 0.0, sin(a) * 0.52), Vector3(cos(a) * 0.05, 1.22, sin(a) * 0.05), 0.035, 0.03, wood, 6, 0, 0.7)
	m.of(MK.IRON).lathe([Vector2(0.001, 0.30), Vector2(0.20, 0.32), Vector2(0.30, 0.46), Vector2(0.29, 0.64), Vector2(0.25, 0.68), Vector2(0.23, 0.62), Vector2(0.001, 0.61)], Transform3D(), iron, 20); m.cyl(Vector3(0, 0.66, 0), Vector3(0, 1.2, 0), 0.012, 0.012, iron, 5); m.ball(Vector3(0, 0.60, 0), Vector3(0.22, 0.03, 0.22), Color("6d4030"), 12)
	for i in 5: var a := TAU * i / 5.0; m.of(MK.WOOD).cyl(Vector3(cos(a) * 0.26, 0.05, sin(a) * 0.26), Vector3(-cos(a) * 0.05, 0.13, -sin(a) * 0.05), 0.045, 0.04, wood.darkened(0.3), 6)
	for i in 6: var a := TAU * i / 6.0; m.ball(Vector3(cos(a) * 0.11, 0.14 + 0.05 * (i % 2), sin(a) * 0.11), Vector3(0.07, 0.10, 0.07), Color("ffb35c"), 7, 2.6)
	m.of(MK.WOOD).box(Transform3D(Basis(), Vector3(0.95, 0.30, 0.0)), Vector3(0.17, 0.03, 0.62), 0.02, wood); for z: float in [-0.5, 0.5]: m.box(Transform3D(Basis(), Vector3(0.95, 0.14, z)), Vector3(0.12, 0.15, 0.035), 0.02, wood.darkened(0.12))
	var node := m.cubes(0.04, G.snow_mat, true, true); add_child(node); node.position = p
	for i in MUGS: var c := _cup(); add_child(c); c.position = p + Vector3(0.95, 0.33, (i - 2) * 0.24); _cups.append(c)
static func _cup() -> Node3D: var m := MK.new(); var red := Color("e2604f"); m.lathe([Vector2(0.001, 0.0), Vector2(0.075, 0.0), Vector2(0.085, 0.16), Vector2(0.06, 0.16), Vector2(0.06, 0.12), Vector2(0.001, 0.12)], Transform3D(), red, 12); m.torus(Vector3(0.10, 0.08, 0), 0.04, 0.016, red, 8, 4); return m.cubes(0.025, G.snow_mat, true, true)

## What comes in wave k: more of them, and now and then something new. From the fourth on a few quick ones take the long way round.
static func plan(k: int, players: int, hard: int) -> Array[String]:
	var out: Array[String] = []; var many := roundi(minf(3.0 + 2.0 * k, 5.5 + k) * (0.45 + 0.55 * players) * [0.66, 1.0, 1.35][hard])
	for i in many: out.append("small" if (i + k) % 3 == 0 else ("grump" if k >= 3 and (i + k) % 5 == 1 else ("plain" if k >= 2 else "small")))
	var quick := 0 if k < 4 else roundi((1.0 + (k - 4) / 4.0) * (0.45 + 0.55 * players) * [0.45, 1.2, 1.9][hard])
	for i in mini(quick, many): out[(i * 2 + 1) * many / (quick * 2)] = "quick"
	if k % 5 == 0 or k == EVENING: out.insert(out.size() / 2, "king")
	return out
## Seconds between two of them: closer together every wave, and with every one of you.
func _gap() -> float: return maxf(0.45, 1.85 - n * 0.085) * [1.5, 1.0, 0.76][G.cfg.difficulty] / (0.45 + 0.55 * hands)

func _wave() -> void:
	if n == 3: G.main.task("mugs")
	if n > 0: G.fight.let_in()
	hands = maxi(1, G.fight.warm_team.filter(func(k: Kid) -> bool: return k is Player).size())
	n += 1; _queue = plan(n, hands, G.cfg.difficulty); left = _queue.size(); _next = 0.4
	if n > 1 and n % 3 == 1 and mugs < MUGS: mugs += 1; _shelf(); G.ui.toast("Somebody washed a mug: one more!", 2.4)
	G.ui.big("Wave %d" % n if n != EVENING else "The last wave!"); G.sfx.ui("wave", -2.0); G.ui.pop_score(1); G.ui.pop_score(0)
	if _queue.has("king"): G.ui.toast("The ground is shaking a bit. Something large is coming.", 3.0)
	elif n == 4: G.ui.toast("Quick ones, in purple caps! They come round the side", 3.0)
	elif n == 3: G.ui.toast("Some of them throw back now!  You can catch those", 3.0)

func step(dt: float) -> void:
	_t += dt; _smoke -= dt; if _smoke <= 0.0: _smoke = 0.35; G.fx.emit(Fx.POWDER, pot() + Vector3(randf_range(-0.1, 0.1), 0.75, randf_range(-0.1, 0.1)), Vector3(0.1, 0.5, 0.05), 1.6, 0.16, -0.1, 0.4, 0.25, Color(1, 0.98, 0.95, 0.35))
	if show >= 0.0: _goodbye(dt); return
	if mugs <= 0 and not all.any(func(h: Hopper) -> bool: return h.mug != null): lost = true; return
	if _queue.is_empty() and all.is_empty():
		if n >= EVENING and not won and _rest < 2.0: won = true; show = 0.0; return
		_rest -= dt; if _rest <= 0.0: _rest = 3.0; _wave()
		return
	if not _queue.is_empty():
		_next -= dt; if _next <= 0.0 and all.size() < 10 + 2 * hands: _come(_queue.pop_front()); _next = _gap()
	for h in all.duplicate(): _hop(h, dt)
	if _queue.is_empty() and all.is_empty() and mugs > 0: G.sfx.ui("done", -5.0, 1.2)

func _come(what: String) -> void:
	var k: Array = KIND[what]; var h := Hopper.new(); h.what = what; h.hp = k[1] + (hands - 1) * 2 if what == "king" else k[1]; h.speed = k[2] * (1.0 + minf(n, 16) * 0.055); h.beat = randf()
	var wide := minf(1.0 + n * 0.12, 2.5); var a: float = randf_range(-wide, wide) if what != "quick" else randf_range(1.5, 2.3) * [-1, 1].pick_random()      # at first only from where you are looking
	var p := Vector2(World.ARENA.x + POT.x, World.ARENA.y + POT.y) + Vector2(cos(a), sin(a)) * (19.0 if absf(a) < 1.1 else 12.5); p.x = clampf(p.x, World.ARENA.x - 17.0, World.ARENA.x + 14.5); p.y = clampf(p.y, World.ARENA.y - 12.0, World.ARENA.y + 12.0)
	h.position = G.world.at(p.x, p.y); h.out = h.position; h.q = G.builds.figure(p.x, p.y, 0.0, k[0], k[3]); h.q.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; h.q.reset_physics_interpolation(); h.cool = randf_range(1.0, 2.5); h.way = randf_range(-0.5, 0.5); h.ring = G.fight.ring(2, k[0][0] + 0.18); add_child(h.ring); h.ring.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; h.ring.position = h.position; h.ring.reset_physics_interpolation(); all.append(h)
	G.fx.burst(h.position + Vector3.UP * 0.4, Vector3.UP, 1.3); G.sfx.play("hit1", h.position, -6.0, 0.7)

## Hop, squash, hop. They only get anywhere while they are in the air.
func _hop(h: Hopper, dt: float) -> void:
	h.cool -= dt; h.slow = maxf(0.0, h.slow - dt); var goal := pot() if h.act == "come" else h.out; var d := G.flat(goal - h.position); var rate := 1.5 if h.what != "king" else 1.0
	if h.arm >= 0.0: _throw(h, dt); return
	var was := h.beat; h.beat += dt * rate * (0.35 if h.slow > 0.0 else 1.0); var u := fposmod(h.beat, 1.0); var air := u > 0.28; var hop := sin((u - 0.28) / 0.72 * PI) if air else 0.0
	var dir := d.normalized().rotated(Vector3.UP, sin(h.beat * 1.1 + h.way * 9.0) * 0.45 * clampf(d.length() / 8.0, 0.0, 1.0)) if d.length() > 0.01 else Vector3.ZERO
	h.going = dir * h.speed * (0.72 if h.act == "flee" else 1.0) if air else Vector3.ZERO; h.position += h.going * dt / 0.72 * (0.35 if h.slow > 0.0 else 1.0); h.position.y = G.world.ground(h.position.x, h.position.z)
	var hurdle := 0.0; for w in G.builds.walls: if w.alive and G.flat(w.position - h.position).length() < 1.25: hurdle = 0.95      # they jump the walls rather well
	h.over = G.damp(h.over, hurdle, 7.0, dt); h.up = hop * (0.30 if h.what != "king" else 0.42) + h.over
	if int(floorf(was)) != int(floorf(h.beat)): G.fx.kick(h.position, Vector3.ZERO, 3 if h.what != "king" else 10, 0.14); if G.far(h.position) < 16.0: G.sfx.play("step%d" % (randi() % 5), h.position, -9.0 if h.what != "king" else 0.0, 0.8 if h.what != "king" else 0.5); if h.mug: G.sfx.play("clink", h.position, 1.0, randf_range(0.95, 1.05))
	if h.what == "king" and int(floorf(was)) != int(floorf(h.beat)): for p in G.players: if p.position.distance_to(h.position) < 14.0: p.shake = maxf(p.shake, 0.10)
	var q := h.q; h.ring.position = h.position + Vector3.UP * 0.06; q.position = h.position + Vector3.UP * h.up; var s := 1.0 + (hop * 0.10 if air else -0.16 * sin(u / 0.28 * PI)); q.scale = Vector3(2.0 - s, s, 2.0 - s) if s > 0.0 else Vector3.ONE; if dir != Vector3.ZERO: q.rotation.y = lerp_angle(q.rotation.y, G.yaw_of(dir), 1.0 - exp(-8.0 * dt))
	if h.mug: h.mug.position = h.position + Vector3.UP * (h.up + q.top() + 0.12); h.mug.rotation.z = sin(h.beat * 6.0) * 0.2
	if h.act == "come":
		if h.what in ["grump", "king"] and h.cool <= 0.0 and d.length() > 3.0 and not air: var p := G.nearest(h.position); if p.position.distance_to(h.position) < 13.0 and p.safe <= 0.0: h.arm = 0.0; return
		if d.length() < 1.0: _steal(h)
	elif d.length() < 1.0: # over the edge, and a little warmer
		if h.mug: h.mug.queue_free(); h.mug = null
		G.fx.burst(h.position + Vector3.UP * 0.4, Vector3.UP, 1.0); _drop(h)

func _steal(h: Hopper) -> void:
	h.act = "flee"; if mugs <= 0: return
	mugs -= 1; _shelf(); h.mug = _cup(); add_child(h.mug); h.mug.scale = Vector3.ONE * 1.5; h.mug.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; G.ui.pop_score(0); G.sfx.ui("thief", -2.0)
	G.ui.toast("It took a mug!  Get it before it's gone" if mugs > 0 else "The last mug!  Quick, stop it", 2.2)
func _shelf() -> void: for i in _cups.size(): _cups[i].visible = i < mugs

## A grumpy one stops, leans back, and lets go. You can see it coming, and you can catch it.
func _throw(h: Hopper, dt: float) -> void:
	h.arm += dt; h.going = Vector3.ZERO; var p := G.nearest(h.position); h.q.rotation.y = lerp_angle(h.q.rotation.y, G.yaw_of(p.position - h.position), 1.0 - exp(-10.0 * dt)); h.q.rotation.x = 0.22 * smoothstep(0.0, 0.7, h.arm); h.q.position = h.position; h.up = 0.0
	if h.arm < 0.85: return
	h.arm = -1.0; h.q.rotation.x = 0.0; h.cool = randf_range(3.0, 5.0) / (1.0 + n * 0.03)
	var from := h.position + Vector3.UP * h.q.top() * 0.8 + G.flat(p.position - h.position).normalized() * h.q.radii[0]
	for i in (3 if h.what == "king" else 1):
		var aim := p.chest() + Vector3(randfn(0, 0.22), randfn(0, 0.12), randfn(0, 0.22)) + (Vector3((i - 1) * 1.1, 0, (i - 1) * 1.1) if h.what == "king" else Vector3.ZERO); var v := Balls.solve(from, aim, clampf(G.flat(aim - from).length() * 0.95, 9.5, 13.0)); if v == Vector3.ZERO: continue
		var b := G.balls.spawn(null, from, v); b.team = 1
	G.sfx.play("throw", from, -4.0, 0.8)

# ---------------------------------------------------------------- after the last wave
## It is quiet. Then they come back, all together and slowly, and this time they ask. Everybody gets a mug, and the sky joins in.
const LIGHTS := [Color("ffd36b"), Color("ff9a86"), Color("9cc4ff"), Color("9fe0b0"), Color("d9b3ff")]
func _goodbye(dt: float) -> void:
	var was := show; var p := pot(); show += dt
	var now := func(t: float) -> bool: return was < t and was + dt >= t
	if now.call(0.02):
		G.fight._clear_drop(); G.balls.clear(); G.ui.big("That was the last one!"); G.sfx.ui("win", -2.0)
		for k in G.fight.warm_team: k.cheer = 2.6; if k is Player: k.blizzard = 0.0; k.look_in(-PI / 2, 0.02, 3.4, 1.6)
	if now.call(2.0): for i in 9: _invite(i)
	if now.call(2.6): G.ui.toast("Here they are again. This time they are saying please.", 3.4)
	for h in guests: _visit(h, dt)
	if now.call(6.2):
		G.ui.toast("A mug for everybody. They only had to ask!", 3.6); G.sfx.play("sip", p, 2.0, 0.9)
		for h in guests: h.mug = _cup(); add_child(h.mug); h.mug.scale = Vector3.ONE * (1.5 if h.what != "king" else 2.4); G.fx.hearts(h.middle() + Vector3.UP * 0.6, 3)
		for k in G.fight.warm_team: k.cheer = 4.5
	for i in 9: if now.call(6.8 + i * 0.42): _light(p + Vector3(randf_range(6.0, 13.0), randf_range(6.5, 10.0), randf_range(-8.0, 8.0)), LIGHTS[i % LIGHTS.size()])
	if show >= 11.4 and not done: done = true
func _invite(i: int) -> void: # in a half circle round the kettle, the big one in the middle
	var h := Hopper.new(); h.what = "king" if i == 4 else ["plain", "small", "grump"][i % 3]; var k: Array = KIND[h.what]; var a := (i - 4) * 0.30; var far := 7.0 if i == 4 else 6.0
	var to := pot() + Vector3(cos(a), 0, sin(a)) * far; var from := pot() + Vector3(cos(a), 0, sin(a)) * (far + 7.5); h.out = G.world.at(to.x, to.z); h.position = G.world.at(from.x, from.z); h.speed = 2.6; h.beat = i * 0.37; h.act = "guest"
	h.q = G.builds.figure(h.position.x, h.position.z, PI / 2, k[0], k[3]); h.q.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; h.q.reset_physics_interpolation(); guests.append(h); G.fx.burst(h.position + Vector3.UP * 0.4, Vector3.UP, 1.0)
func _visit(h: Hopper, dt: float) -> void:
	var d := G.flat(h.out - h.position); var going := d.length() > 0.12; h.beat += dt * (1.5 if h.what != "king" else 1.1); var u := fposmod(h.beat, 1.0); var hop := sin((u - 0.28) / 0.72 * PI) if u > 0.28 else 0.0
	if going and u > 0.28: h.position += d.normalized() * minf(h.speed * dt / 0.72, d.length()); h.position.y = G.world.ground(h.position.x, h.position.z)
	h.up = hop * (0.30 if going else 0.07); var s := 1.0 + hop * 0.08; h.q.position = h.position + Vector3.UP * h.up; h.q.scale = Vector3(2.0 - s, s, 2.0 - s); h.q.rotation.y = lerp_angle(h.q.rotation.y, G.yaw_of(pot() - h.position), 1.0 - exp(-6.0 * dt))
	if h.mug: h.mug.position = h.position + Vector3.UP * (h.up + h.q.top() + 0.12); if randf() < dt * 3.0: G.fx.emit(Fx.POWDER, h.mug.position + Vector3.UP * 0.3, Vector3(0, 0.5, 0), 1.2, 0.12, -0.1, 0.4, 0.25, Color(1, 0.98, 0.95, 0.4))
func _light(at: Vector3, c: Color) -> void:
	for i in 42: var a := randf() * TAU; var y := randf_range(-1.0, 1.0); var r := sqrt(1.0 - y * y); G.fx.emit(Fx.SPARK, at, Vector3(cos(a) * r, y, sin(a) * r) * randf_range(3.4, 4.4), randf_range(1.1, 1.9), randf_range(0.16, 0.30), 0.9, 1.3, 0.0, c)
	G.sfx.play("shimmer", at, 0.0, randf_range(0.8, 1.3)); G.sfx.play("splat_far", at, -6.0, 0.6)
## Not tired yet. One washed mug, a moment to pack, and on it goes until the cocoa is gone.
func stay() -> void:
	late = true; show = -1.0; mugs = mini(MUGS, mugs + 1); _shelf(); _rest = 2.4; _part()
func _part() -> void:
	for h in guests: if is_instance_valid(h.q): G.fx.burst(h.position + Vector3.UP * 0.4, Vector3.UP, 1.0); h.q.queue_free(); if h.mug: h.mug.queue_free()
	guests.clear()

func stopped(b: Balls.Ball) -> bool:
	for h in guests: if G.fight._hits(h.q, b.p, b.r): h.q.wob = 1.0; G.fx.burst(b.p, -b.v.normalized(), 1.0); G.sfx.play("hit1", b.p, -2.0); return true      # they do not mind any more
	if b.team != 0: return false
	for h in all:
		if not G.fight._hits(h.q, b.p, b.r + 0.10): continue
		if not b.big: _hurt(h, b)
		return true
	return false
func splashed(b: Balls.Ball) -> void: for h in all.duplicate(): if h.position.distance_to(b.p) < 2.6: _hurt(h, b)
func _hurt(h: Hopper, b: Balls.Ball) -> void:
	var hit := (3 if b.big else (2 if b.perfect else 1)) * (2 if b.back else 1); h.hp -= hit; h.slow = 0.9; h.arm = -1.0; h.q.rotation.x = 0.0; h.q.wob = 1.0; h.cool = maxf(h.cool, 0.8)
	G.fx.burst(b.p, -b.v.normalized(), 1.2); G.sfx.play("hit%d" % (randi() % 3), b.p, 0.0, 0.9); G.ink.hit(b.p, b.v.normalized(), 0, h.hp <= 0)
	if b.who: G.fight.credit(b.who, 1, h.middle() + Vector3.UP * 0.4, b)
	if h.hp > 0: return
	for i in 4: G.fx.burst(h.position + Vector3(randf_range(-0.4, 0.4), 0.2 + i * 0.3, randf_range(-0.4, 0.4)), Vector3.UP, 1.3)
	G.sfx.play("crumble", h.position, 0.0 if h.what != "king" else 5.0, 1.15 if h.what != "king" else 0.6)
	if h.mug: h.mug.queue_free(); h.mug = null; mugs += 1; _shelf(); G.ui.pop_score(0); G.sfx.ui("pickup", -2.0, 1.2); if b.who: b.who.note("save"); G.ui.toast("Mug saved!", 1.6)
	_drop(h)
func _drop(h: Hopper) -> void: all.erase(h); left -= 1; h.q.queue_free(); h.ring.queue_free()
func nearest_to(p: Vector3) -> Hopper:
	var best: Hopper = null; var bd := INF; for h in all: var d := h.position.distance_to(p) - (6.0 if h.mug else 0.0); if d < bd: bd = d; best = h
	return best
func _exit_tree() -> void: for h in all + guests: if is_instance_valid(h.q): h.q.queue_free()
