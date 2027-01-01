class_name Balls
extends Node3D
## Every snowball in flight.

const GRAV := 11.0
class Ball:
	var p: Vector3; var v: Vector3; var who: Kid; var team := -1; var age := 0.0; var node: MeshInstance3D; var r := 0.09; var tint := Color.WHITE; var gold := false
	var perfect := false; var back := false; var big := false; var near := {}; var mob := false; var struck: Kid; var saver: Kid      # saver: who is jumping in front of a snowman to catch it
var live: Array[Ball] = []
var _mesh: ArrayMesh; var _pool: Array[MeshInstance3D] = []

func _ready() -> void:
	_mesh = Vox.new().sample(MK.new().ball(Vector3.ZERO, Vector3(0.095, 0.09, 0.092), G.SNOW, 12), 0.032).mesh(0.032, G.snow_mat, true)

## Launch velocity that lands on `to` at the given speed (flat arc), or ZERO if out of reach.
static func solve(from: Vector3, to: Vector3, sp: float) -> Vector3:
	var d := to - from; var x := Vector2(d.x, d.z).length(); var y := d.y
	if x < 0.2: return d.normalized() * sp
	var s2 := sp * sp
	var disc := s2 * s2 - GRAV * (GRAV * x * x + 2.0 * y * s2)
	if disc < 0.0: return Vector3.ZERO
	var th := atan((s2 - sqrt(disc)) / (GRAV * x))
	return Vector3(d.x / x * cos(th), sin(th), d.z / x * cos(th)) * sp

func spawn(who: Kid, p: Vector3, v: Vector3) -> Ball:
	var b := Ball.new(); b.p = p; b.v = v; b.who = who; b.team = who.team if who and who.in_fight else -1
	b.node = _pool.pop_back() if not _pool.is_empty() else null
	if b.node == null: b.node = MeshInstance3D.new(); b.node.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; b.node.mesh = _mesh; b.node.layers = 3; add_child(b.node)
	b.tint = G.goods.snow_of(who); b.gold = who is Player and who.kit.ball == "b_gold"; b.node.material_override = G.goods.paint_of(b.tint); b.node.visible = true; b.node.position = p; b.node.reset_physics_interpolation()
	b.node.scale = Vector3.ONE; Badge.rim(b); live.append(b); return b
func dye(b: Ball, c: Color) -> void: b.tint = c; b.node.material_override = G.goods.paint_of(c)
## One for two arms: slow, and nobody anywhere near stays dry.
func grow(b: Ball) -> void: b.big = true; b.r = 0.30; b.v *= 0.9; b.node.scale = Vector3.ONE * 3.3

## Seconds until a snowball from the other side reaches you, or INF.
func coming(k: Kid) -> float:
	var best := INF
	for b in live:
		if b.team < 0 or b.team == k.team or b.big: continue
		var f := G.flat(b.v); var t := G.flat(k.position - b.p).dot(f) / maxf(1.0, f.length_squared()); if t < 0.0 or t > best or t > 1.2: continue
		var at := b.p + b.v * t + Vector3.DOWN * 0.5 * GRAV * t * t; var y := at.y - k.position.y - k.vel.y * t
		if G.flat(at - k.position - k.vel * t).length() < 0.62 and y > -0.25 and y < k.height_now() + 0.25: best = t
	return best

## Somebody left the game while their snowball was still in the air.
func forget(p: Player) -> void:
	for b in live:
		b.near.erase(p); if b.who == p: b.who = null
		if b.struck == p: b.struck = null
func clear() -> void:
	for b in live: b.node.visible = false; _pool.append(b.node)
	live.clear()

func step(dt: float) -> void:
	for i in range(live.size() - 1, -1, -1):
		var b := live[i]
		b.age += dt
		if b.who is Player: G.be(b.who)
		else: G.home()
		var n := clampi(int(b.v.length() * dt / 0.12) + 1, 1, 8)
		var done := b.age > 8.0
		for s in n:
			if done: break
			var h := dt / n
			b.v.y -= GRAV * h; b.p += b.v * h
			done = _check(b)
		b.node.position = b.p; b.node.rotate_x(dt * 9.0)
		if not done and int(b.age * 60.0) % 3 == 0: G.fx.emit(Fx.POWDER, b.p, b.v * 0.05, 0.35, 0.10, 0.5, 1.0, 0.12, Color(b.tint, 0.45))
		if b.gold and randf() < dt * 50.0: G.fx.emit(Fx.SPARK, b.p + Fx.rnd(0.05), b.v * 0.08, 0.6, 0.09, 1.0, 0.8, 0.0, Color(1, 0.85, 0.45))
		if done and b.tint != Color.WHITE: for q in 9: G.fx.emit(Fx.CLUMP, b.p, -b.v * 0.08 + Fx.rnd(1.6) + Vector3.UP, 0.7, randf_range(0.03, 0.06), 7.0, 0.5, 0.0, b.tint)
		if done and b.big: _splash(b)
		if done: for k: Kid in b.near: if k != b.struck and is_instance_valid(k): k.note("dodge")
		if done: b.node.visible = false; _pool.append(b.node); live.remove_at(i)

func _check(b: Ball) -> bool:
	for k in G.kids:
		if k == b.who or b.mob and k != G.naughty.who: continue
		if b.team >= 0 and k.in_fight and k.team == b.team: continue
		var top := k.height_now()
		var y := clampf(b.p.y - k.position.y, 0.12, top - 0.1)
		var c := k.position + Vector3.UP * y
		if k.mode == "sleigh": continue      # up there you are out of reach
		if k.mode == "angel": c = k.position + G.fwd(k.yaw) * clampf((b.p - k.position).dot(G.fwd(k.yaw)), -0.6, 0.6) + Vector3.UP * 0.15
		var rr := 0.30 * k.size + b.r + (0.14 if k.catch_t > 0.0 else 0.0)
		if b.team >= 0 and k.in_fight and b.p.distance_squared_to(c) < 0.85 * 0.85: b.near[k] = true
		if b.p.distance_squared_to(c) < rr * rr:
			b.struck = k; if b.mob: G.naughty.struck(k, b); return true
			if k.catches(b): k.caught(b); G.fight.on_catch(k, b); return true
			G.fx.burst(b.p, -b.v.normalized(), 1.25); G.sfx.play("hit%d" % (randi() % 3), b.p, 0.0, randf_range(0.92, 1.1))
			if k.safe <= 0.0 or not k.in_fight:
				k.bonk(b.v, b.v.length() > 17.0); G.ink.hit(b.p, b.v.normalized(), b.team, b.v.length() > 17.0)
				if b.perfect and k is Npc: k.plop = maxf(k.plop, 1.75)
				G.main.on_hit(b.who, k, b)
			return true
	if G.fight.stopped(b): return true      # a snowman was in the way
	if b.who is Player and G.naughty.on(): for k: Keeper in G.main.keepers.values(): if b.p.distance_squared_to(k.position + Vector3.UP * 0.75) < 0.20: k.bonk(b); return true
	G.cat.dodge(b.p, b.v); G.santa.dodge(b.p)
	if b.p.distance_to(G.uni.position + Vector3.UP * 0.62) < 0.40 and G.uni.rider != b.who: # it thinks this is a very good idea
		G.fx.burst(b.p, -b.v.normalized(), 0.9); G.fx.sparkle(b.p, 10, Unicorn.HAIR.pick_random()); G.sfx.play("hit1", b.p); G.uni.happy = 3.0; if G.uni.act != "ride": G.uni.act_out("toss"); G.sfx.play("snort", b.p, -6.0)
		return true
	if G.dog.position.distance_to(b.p + Vector3.DOWN * 0.35) < 0.36 and b.who is Player:
		G.fx.burst(b.p, -b.v.normalized(), 1.0); G.sfx.play("hit1", b.p); G.dog.happy = 3.0; G.dog._woof(); return true
	if b.p.distance_squared_to(G.world.bell.position + Vector3.DOWN * 0.24) < 0.31 * 0.31: # ding!
		G.fx.burst(b.p, -b.v.normalized(), 0.8); G.main.ring_bell(); if b.who is Player: G.main.task("ding")
		elif b.who is Npc: G.friends.rang(b.who)
		return true
	var g := G.world.ground(b.p.x, b.p.z)
	if b.p.y < g + 0.03:
		G.fx.burst(Vector3(b.p.x, g + 0.05, b.p.z), G.world.normal(b.p.x, b.p.z), 0.9 if not b.mob else 0.3)
		G.sfx.play("splat_far", b.p, -5.0, randf_range(0.85, 1.15)); G.trails.dab(b.p, 0.17, 0.6)
		if b.who is Player: G.dog.ball_landed(b.p); G.cat.ball_landed(b.p)
		return true
	var o := G.world.touch(b.p, b.r)
	if not o.is_empty():
		G.fx.burst(b.p, -b.v.normalized(), 1.0 if not b.mob else 0.3); G.sfx.play("hit%d" % (randi() % 3), b.p, -4.0, randf_range(0.8, 1.0))
		match o.kind:
			"tree":
				if G.world.shake_tree(o.ref) and b.who is Player: G.main.task("trees", 1)
			"wall": if not b.mob: o.ref.hurt()
			"snowman": o.ref.wob = 1.0
			"shop": if b.who is Player and b.team < 0: _through(b)
			"fire":
				if b.who is Player: G.main.task("hiss")
				G.sfx.play("sip", b.p, 0.0, 1.4); for i in 8: G.fx.emit(Fx.SMOKE, b.p, Vector3(0, 1.2, 0) + Fx.rnd(0.3), 1.6, 0.3, -0.2, 0.6, 0.8, Color(1, 1, 1, 0.5))
			"bigpine": if b.who is Player: G.main.task("bigpine")
		return true
	return false

## Through the window and over the counter: was there somebody standing in the way?
func _through(b: Ball) -> void:
	for k: Keeper in G.main.keepers.values():
		var c := k.position + Vector3.UP * 0.75; var d := c - b.p; if d.length() > 1.9: continue
		var v := b.v.normalized(); var along := d.dot(v); if along > 0.0 and (d - v * along).length() < 0.48: k.bonk(b); return
func _splash(b: Ball) -> void:
	for i in 7: var a := TAU * i / 7.0; G.fx.burst(b.p + Vector3(cos(a), 0.25, sin(a)) * 0.6, Vector3(cos(a), 0.9, sin(a)), 1.7)
	G.sfx.play("crumble", b.p, 2.0, 0.8); G.sfx.play("hit0", b.p, 2.0, 0.6); G.trails.dab(b.p, 0.8, 1.0); G.ink.hit(b.p + Vector3.UP * 0.4, b.v.normalized(), b.team, true)
	for p in G.players: if p.position.distance_to(b.p) < 9.0: p.shake = maxf(p.shake, 0.28); G.pad.buzz(0.6, 0.6, 0.25, p)
	if b.team < 0: return
	for k in G.kids:
		if k == b.struck or not k.in_fight or k.team == b.team or k.safe > 0.0 or k.chest().distance_to(b.p) > 2.3: continue
		k.bonk(k.position - b.p, true); G.main.on_hit(b.who, k, b)
	for w in G.builds.walls.duplicate(): if w.alive and w.position.distance_to(b.p) < 2.0: w.hp = 1; w.hurt()
	G.fight.splashed(b)
