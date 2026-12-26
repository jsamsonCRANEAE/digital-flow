class_name Wild
extends Unicorn
## One of the unicorns nobody owns. It hides among the pines, hears you coming, and leaves if you hurry.
## House rules: it only ever moves on, never away for good; walking up to it slowly always works, and nothing thrown ever bothers it.

const HEARS := 15.0; const LOUD := 4.3      # metres, and how fast is too fast
var id := ""; var friend: Player; var spot := 0; var fleeing := false; var _calm := 0.0; var _hum := 3.0; var _print := 0.0

func _init(k: String) -> void: id = k; var q: Dictionary = Herd.KINDS[k]; coat = q.coat; hair = q.hair; gold = q.gold; rug = q.rug; title = q.name; offered = true
func called() -> String: return title if met else "the unicorn"
func morning() -> void:
	if rider: dismount()
	act = "stay"; t = randf_range(3, 9); vel = Vector3.ZERO; sp = 0.0; pet = 0.0; vy = 0.0; air = false; pal = null; friend = null; fleeing = false; _shot = null; _calm = 0.0; _rug.visible = met
	if met: post = G.herd.meadow(id); position = post; yaw = randf() * TAU
	else: post = Vector3.INF; var q: Vector2 = Herd.KINDS[id].spots[spot]; position = G.world.at(q.x, q.y); yaw = G.yaw_of(-position)
	goal = position; _was = position; reset_physics_interpolation()
func offer(p: Player) -> Array:
	if met: return super.offer(p)
	return ["interact", "Hold out your mitten", befriend] if near(p) > 0 and not fleeing and not p.in_fight else []
func befriend() -> void:
	met = true; pal = G.player; friend = G.player; happy = 6.0; t = 6.0; act = "stay"; fleeing = false; _rug.visible = true; act_out("rear"); G.player.pack_t = -1.0; G.player.cheer = 1.4
	G.sfx.play("pack", position, -8.0, 1.3); G.sfx.play("whinny", position, -2.0, 1.1); G.sfx.play("shimmer", position, -3.0); G.fx.sparkle(position + Vector3.UP * 1.1, 34, hair[0]); G.fx.hearts(position + Vector3.UP * 1.3, 9); G.herd.met(self)
func mount(p: Player) -> void:
	if rider: return
	friend = p; post = Vector3.INF; super.mount(p)
func lose(p: Player) -> void:
	super.lose(p); if friend == p: friend = null
func _tell(m: float) -> void: G.days.tally("strayed", m)

func _live(dt: float) -> void:
	if met: # whoever rode it last has company for the rest of the day; everybody else finds it in the meadow
		if friend and is_instance_valid(friend) and friend in G.players: pal = friend; post = Vector3.INF
		else: post = G.herd.meadow(id)
		super._live(dt); return
	_hum -= dt; _calm = maxf(0.0, _calm - dt)
	if fleeing: _trot_off(dt); return
	var near_ := 1e9; for p in G.players:
		var d := G.flat(p.position - position).length(); near_ = minf(near_, d); var up := p.position.y - G.world.ground(p.position.x, p.position.z) > 2.0
		if d < HEARS and _calm <= 0.0 and (p.vel.length() > LOUD or up) and p.mode != "sleigh": _spook(p); return
	if near_ < 26.0:
		if _hum < 0.0: _hum = randf_range(7.0, 11.0); G.sfx.play("shimmer", position, -14.0, randf_range(1.25, 1.5))
		_print -= dt; if _print < 0.0: _print = 0.16; var q := G.herd.track(position).pick_random() as Vector3; G.fx.emit(Fx.SPARK, q + Fx.rnd(0.07), Vector3(0, randf_range(0.2, 0.55), 0), randf_range(1.0, 1.8), randf_range(0.07, 0.13), 0.0, 0.7, 0.0, hair.pick_random())
	var d := G.flat(pal.position - position)
	if near_ < 9.0:
		yaw = G.damp_ang(yaw, G.yaw_of(d), 1.6, dt); if _hello <= 0.0: _hello = 14.0; act_out("nod"); G.sfx.play("nicker", position, -9.0, 1.1)
		if act == "nibble": act = "stay"; t = 4.0
	elif t < 0.0: act = "nibble" if act != "nibble" and randf() < 0.6 else "stay"; t = randf_range(4.0, 9.0)
	sp = G.damp(sp, 0.0, 5.0, dt); _go(dt, 0.36)
## Too fast, too loud. It goes and stands behind some other trees nearby.
func _spook(p: Player) -> void:
	var S: Array = Herd.KINDS[id].spots; var best := spot; var far := -1.0
	for i in S.size(): var a := G.world.at(S[i].x, S[i].y); var d := G.far(a); if i != spot and d > far: far = d; best = i
	spot = best; goal = G.world.at(S[spot].x, S[spot].y); fleeing = true; act = "come"; t = 14.0; _stuck = 0.0; act_out("toss"); G.sfx.play("snort", position, -6.0, 1.1); G.fx.sparkle(position + Vector3.UP * 0.6, 14, hair[1]); G.turn(p, G.herd.heard)
func _trot_off(dt: float) -> void:
	var e := G.flat(goal - position); if e.length() < 0.7: fleeing = false; act = "stay"; t = 6.0; _calm = 1.0; return
	if t < 0.0 and not G.seen(position + Vector3.UP, 60.0): position = goal; reset_physics_interpolation(); return
	var want := e.normalized(); if vel.length() < sp * 0.35 and sp > 0.6: _stuck += dt
	else: _stuck = maxf(0.0, _stuck - dt * 0.3)
	if _stuck > 0.25: want = want.rotated(Vector3.UP, _side * 1.35)
	if _stuck > 2.4: _side = -_side; _stuck = 0.3
	for a: float in [0.0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4, 1.9]:
		var w := want.rotated(Vector3.UP, a * _side); if G.world.touch(position + w * 1.0 + Vector3.UP * 0.4, 0.34).is_empty(): want = w; break
	yaw = G.damp_ang(yaw, G.yaw_of(want), 6.0, dt); sp = G.damp(sp, minf(8.2, 1.4 + e.length()), 2.8, dt); _go(dt, 0.36)
