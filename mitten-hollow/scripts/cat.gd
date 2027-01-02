class_name Cat
extends Node3D
## Wears four white mittens and has never lost one. Does not follow you. Run at it and it leaves; sit still, and it may decide about you.
## House rules: trust only ever grows, no snowball ever hits the cat, and once asleep on your lap it stays as long as you do.

const CALLS := {"Juniper": "Clover", "Bram": "Soup", "Wren": "Captain", "Otis": "Dusk", "Pip": "Tiger"}      # everybody has a name for it
const OWN := ["Mitten", "Snowdrop", "Kitty"]
const FUR := Color("4b4859"); const MITT := Color("fbf4ea")

var pal: Player         # whoever it is thinking about: the nearest of you, and on a lap only that lap
var trust := 0          # 0 a stranger, 1 has let you pet it, 2 has slept on your lap
var title := ""; var met := false; var blinked := false
var act := "rest"; var t := 0.0; var how := "sit"; var spot := {}; var spots: Array = []; var perched := false
var calm := 0.0; var pet := 0.0; var purr := 0.0; var vel := Vector3.ZERO; var yaw := 0.0; var goal := Vector3.ZERO; var leap := {}; var then := ""
var body: Node3D; var head: Node3D; var eyes: Node3D; var legs: Array[Node3D] = []; var ears: Array[Node3D] = []; var tail: Array[Node3D] = []
var W := {}; var _pose := Moves.Pose.new(Moves.CAT); var _shot: Moves.Clip; var _shot_t := 0.0; var _t := 0.0; var _ph := 0.0; var _stride := 0.0; var _stuck := 0.0; var _side := 1.0; var _was := Vector3.ZERO; var _lost := 0.0
var _slow := 0.0; var _wink := 3.0; var _eye := 0.0; var _nod := 0.0; var _slope := 0.0; var _whip := 0.0; var _whipv := 0.0; var _was_yaw := 0.0; var _hum := 0.0; var _breath := 0.0; var _lap_t := 0.0; var _said := 0.0; var _go_fast := false

func _ready() -> void:
	var m := G.lined(1.0); var dk := FUR.darkened(0.14); var v := 0.02
	body = Node3D.new(); add_child(body)
	body.add_child(MK.new().of(MK.FUR).ball(Vector3(0, 0.27, 0.02), Vector3(0.105, 0.112, 0.20), FUR, 16).ball(Vector3(0, 0.275, 0.12), Vector3(0.112, 0.115, 0.115), FUR, 14).ball(Vector3(0, 0.285, -0.11), Vector3(0.088, 0.105, 0.10), FUR, 14)
		.ball(Vector3(0, 0.262, -0.158), Vector3(0.062, 0.082, 0.062), MITT, 12).ball(Vector3(0, 0.20, -0.02), Vector3(0.062, 0.05, 0.15), MITT, 12).cubes(v, m, true, true))
	head = Node3D.new(); head.position = Vector3(0, 0.385, -0.175); body.add_child(head)
	var h := MK.new().of(MK.FUR).ball(Vector3(0, 0.025, -0.02), Vector3(0.122, 0.104, 0.108), FUR, 16).ball(Vector3(0, -0.018, -0.098), Vector3(0.056, 0.042, 0.046), MITT, 12).ball(Vector3(0, 0.03, -0.112), Vector3(0.017, 0.05, 0.02), MITT, 8)
	h.ball(Vector3(0, 0.002, -0.142), Vector3(0.016, 0.012, 0.012), Color("f29aa0"), 8)
	head.add_child(h.cubes(v, m, true, true))
	eyes = Node3D.new(); eyes.position = Vector3(0, 0.036, -0.118); head.add_child(eyes); var e := MK.new()
	for s: float in [-1.0, 1.0]:
		e.ball(Vector3(s * 0.054, 0, 0), Vector3(0.027, 0.028, 0.014), Color("cfe06a"), 10, 0.12).ball(Vector3(s * 0.052, 0, -0.012), Vector3(0.011, 0.024, 0.006), Color("241f2b"), 8).ball(Vector3(s * 0.052 + 0.009, 0.012, -0.018), Vector3(0.006, 0.006, 0.004), Color.WHITE, 6, 0.8)
		var q := Node3D.new(); q.position = Vector3(s * 0.076, 0.095, 0.0); head.add_child(q); ears.append(q)
		q.add_child(MK.new().of(MK.EAR).lathe([Vector2(0.048, -0.02), Vector2(0.040, 0.02), Vector2(0.018, 0.07), Vector2(0.001, 0.09)], Transform3D(Basis.from_scale(Vector3(1, 1, 0.6)), Vector3.ZERO), dk, 10).ball(Vector3(0, 0.018, -0.02), Vector3(0.024, 0.034, 0.012), Color("e8a6a4"), 8).cubes(v, m, true, true))
	eyes.add_child(e.cubes(0.011, m))
	var up := body; var at := Vector3(0, 0.325, 0.20)
	for k in 5: # five short pieces, so that it can curl
		var q := Node3D.new(); q.position = at; up.add_child(q); tail.append(q); at = Vector3(0, 0, 0.068); up = q; var r := 0.030 - 0.0012 * k
		q.add_child(MK.new().of(MK.FUR).cyl(Vector3(0, 0, -0.012), Vector3(0, 0, 0.072), r, r - 0.001, MITT if k == 4 else FUR, 9).ball(Vector3(0, 0, 0.066), Vector3.ONE * r, MITT if k == 4 else FUR, 8).cubes(v, m, true, true))
	for p: Vector3 in [Vector3(-0.058, 0.20, -0.12), Vector3(0.058, 0.20, -0.12), Vector3(-0.062, 0.20, 0.13), Vector3(0.062, 0.20, 0.13)]:
		var l := Node3D.new(); l.position = p; body.add_child(l); legs.append(l)
		l.add_child(MK.new().of(MK.FUR).cyl(Vector3(0, -0.11, 0), Vector3(0, 0.03, 0), 0.030, 0.043, FUR, 9).cyl(Vector3(0, -0.18, 0), Vector3(0, -0.10, 0), 0.032, 0.032, MITT, 9).ball(Vector3(0, -0.176, -0.014), Vector3(0.036, 0.028, 0.044), MITT, 9).cubes(v, m, true, true))
	_places(); morning()

# ---------------------------------------------------------------- places worth sitting
func _places() -> void:
	var w := G.world; var hut := w._xf(World.COCOA.x, World.COCOA.y, 0.93); var home := w._xf(1.0, 19.0, 3.05); var ju := w._xf(16.5, 13.5, 2.35); var be := w._xf(-21.0, -2.5, -1.4)
	_place("hut", hut, Vector3(1.14, 1.11, 0.66), Vector3(1.14, 0, 1.75), 0.0); _place("porch", home, Vector3(-0.66, 0.36, 3.05), Vector3(-0.66, 0, 4.3), 0.0); _place("porch2", ju, Vector3(0.62, 0.36, 3.05), Vector3(0.62, 0, 4.3), 0.0); _place("bench", be, Vector3(0.45, 0.50, 0.0), Vector3(0.45, 0, 0.95), 0.0)
	for k: int in [0, 2]: # the middle of a log, between two seats
		var a := PI / 4 + k * PI / 2; var c := Vector3(cos(a), 0, sin(a)); var at := w.at(c.x * 2.9, c.z * 2.9, 0.46); spots.append({"name": "log", "pos": at, "foot": w.at(c.x * 4.0, c.z * 4.0), "yaw": G.yaw_of(-c)})
func _place(n: String, xf: Transform3D, p: Vector3, foot: Vector3, turn: float) -> void:
	var f := xf * foot; spots.append({"name": n, "pos": xf * p, "foot": G.world.at(f.x, f.z), "yaw": G.yaw_of(xf.basis.z) + turn})
var home := false                # it has agreed to live indoors, which is not the same as being told to
var den: Array = [["rug", Vector3(-1.35, 0.08, 0.50), Vector3(-0.8, 0, 0.6), -1.2], ["couch", Vector3(1.10, 0.47, -1.36), Vector3(0.35, 0, -1.36), PI / 2], ["window", Vector3(-1.85, 0.47, -5.18), Vector3(-1.6, 0, -4.5), 0.0], ["chair", Vector3(-0.78, 0.47, 1.75), Vector3(-1.5, 0, 1.75), PI / 2], ["basket", Vector3(6.15, 0.14, 2.95), Vector3(5.3, 0, 2.9), 2.0]].map(func(q: Array) -> Dictionary: return {"name": q[0], "pos": House.O + q[1], "foot": House.O + q[2], "yaw": q[3]})
func move_in() -> void: lap_off(); act = "rest"; leap = {}; vel = Vector3.ZERO; pet = 0.0; spot = den[0]; _perch(); reset_physics_interpolation()
func lap_off() -> void: then = ""; if act == "lap": act = "here"
func _pick() -> Dictionary: # somewhere else, warm at night, and not where you are stomping about
	if House.here(self): return den.filter(func(s: Dictionary) -> bool: return s != spot and not G.players.any(func(p: Player) -> bool: return G.flat(p.position - s.pos).length() < 0.6)).pick_random()
	var best := {}; var top := -9.0
	for s: Dictionary in spots:
		if s == spot: continue
		var v := randf() * 2.0 - position.distance_to(s.pos) * 0.03; if G.player.in_fight: v = 5.0 if s.name == "hut" else 0.0
		if G.world.night > 0.5 and s.name in ["log", "porch"]: v += 1.2
		if G.far(s.foot) < 3.0: v -= 2.0
		if v > top: top = v; best = s
	return best
## Each new day it is somewhere; if it trusts you, on your doorstep.
func morning() -> void:
	if home: calm = 0.0; purr = 0.0; move_in(); spot = den.pick_random(); _perch(); return
	act = "rest"; leap = {}; vel = Vector3.ZERO; calm = 0.0; pet = 0.0; purr = 0.0; spot = spots[1] if trust > 0 and randf() < 0.6 else spots[[0, 3, 4, 5].pick_random()]; _perch()
var _sat := {}
func _perch() -> void: _sat = spot; position = spot.pos; yaw = spot.yaw; perched = true; how = ["sit", "loaf", "loaf", "nap"].pick_random(); t = randf_range(14, 40)

# ---------------------------------------------------------------- you and the cat
func called(by := "") -> String: return title if title != "" else CALLS.get(by, "the cat")
func christen(n: String) -> void:
	if n == title: return
	G.friends.cat_named(n); title = n; G.sfx.play("mrrp", position, -4.0); G.sfx.ui("done", -5.0); G.ui.toast("%s it is. The cat pretends not to have heard." % n, 4.0); G.days.note("Named the cat %s." % n); G.main.save_game()
func can_pet() -> bool:
	if pet > 0.0 or not leap.is_empty() or G.player.in_fight: return false
	if act == "lap": return _lap_t > 1.2 and (pal == G.player or G.flat(position - G.player.position).length() < 1.6)
	return (act == "here" or trust > 0 and act == "rest") and G.flat(position - G.player.position).length() < (1.6 if perched or G.player.mode == "sit" else 1.3) and absf(position.y - G.player.position.y) < 1.4
func ask() -> String: return "Hold out a mitten" if trust == 0 else "Pet %s" % called()
func do_pet() -> void:
	if act != "lap": pal = G.player
	pet = 3.0; vel = Vector3.ZERO; t = maxf(t, 12.0); G.player.pack_t = -1.0
	if G.player.mode == "free": G.player.act_out("reach" if position.y - G.player.position.y < 0.3 else "reach_up"); _beside(4.0)
	if trust == 0: trust = 1; G.sfx.ui("pickup", -6.0); G.ui.toast("It thought about it, and then it put its head in your mitten.", 4.5)
	G.fx.hearts(position + Vector3.UP * 0.5, 5); G.sfx.play("mrrp", position, -5.0, randf_range(0.95, 1.08)); G.days.tally("strokes"); G.main.task("cat")
## The camera comes round until your own back is no longer in the way.
func _beside(k: float) -> void:
	var p := G.player; var y := G.yaw_of(G.flat(position - p.position)); var s := 1.0 if wrapf(p.cam_yaw - y, -PI, PI) >= 0.0 else -1.0
	for a: float in [s * 1.5, -s * 1.5, s * 1.0, -s * 1.0, s * 0.7]: if p.clear_view(y + a, -0.26): p.look_in(y + a, -0.26, 2.6, k); return
## A snowball comes by. It never lands.
func dodge(p: Vector3, v: Vector3) -> void:
	if not leap.is_empty() or act == "lap" or p.distance_to(position + Vector3.UP * 0.2) > 0.95: return
	calm = 0.0; if perched: how = "loaf"; _slow = 0.0; G.sfx.play("mrrp", position, -8.0, 1.25); return
	var s := v.normalized().cross(Vector3.UP); if s.dot(position - p) < 0.0: s = -s
	var to := G.world.push_out(position + G.flat(s) * 1.1, 0.2); _leap(G.world.at(to.x, to.z), 0.5, "leave"); G.sfx.play("mrrp", position, -8.0, 1.25)
func ball_landed(p: Vector3) -> void:
	if act in ["rest", "here"] and leap.is_empty() and pet <= 0.0 and trust > 0 and position.y - G.world.ground(p.x, p.z) < 0.7 and position.distance_to(p) < 6.0 and position.distance_to(p) > 1.0 and not G.player.in_fight and randf() < 0.65: _down("hunt"); goal = p; t = 5.0
## Sit still, that is all.
func _lap(p: Player) -> Vector3: return p.shown() + Basis(Vector3.UP, p.yaw) * Vector3(0.03 * lap_side, 0.42, -0.27)
var lap_side := 1; var offered := false      # has the name been asked for on this lap?
func _onto(p: Player) -> void: # head towards the empty side of the log, where there is something to see and the camera has room
	var side := Basis(Vector3.UP, p.yaw).x; var near := 9.0
	for s: Vector3 in G.world.seats:
		var d := G.flat(s - p.position); if d.length() > 0.3 and d.length() < near: near = d.length(); lap_side = 1 if d.dot(side) > 0.0 else -1
	act = "lap"; offered = false; _leap(_lap(p), 0.45, "lap"); _lap_t = 0.0; p.look_in(p.yaw + PI + lap_side * 1.05, -0.24, 3.5, 1.3)
func _still() -> bool: var p := G.player; return p.vel.length() < 0.4 and p.charge < 0.0 and not p.in_fight and p.mode in ["free", "sit", "angel", "rest"]

func _leap(to: Vector3, h := 0.35, next := "") -> void:
	var d := position.distance_to(to); leap = {"from": position, "to": to, "t": 0.0, "secs": 0.30 + d * 0.13, "h": maxf(h, to.y - position.y + 0.22)}; then = next; vel = Vector3.ZERO; perched = false; var f := G.flat(to - position); if f.length() > 0.1: yaw = G.yaw_of(f)
func _down(next: String) -> void: # off whatever it sits on, then on with it
	act = next
	if perched: var f: Vector3 = _sat.foot; _leap(f, 0.18, next)      # _sat, not spot: spot may already be the next place
func _leave() -> void: spot = _pick(); _down("go"); t = 40.0; _stuck = 0.0; _lost = 0.0; calm = 0.0

func _process(dt: float) -> void:
	var inside := House.here(self); if home != inside and act != "lap" and G.main.state == "play": if home: move_in()
	if not home and inside and act != "lap" and G.main.state == "play": spot = spots[1]; act = "rest"; leap = {}; _perch(); reset_physics_interpolation()      # out by its own door
	if inside and not G.players.any(func(p: Player) -> bool: return House.here(p)): return
	var near := G.nearest(position); if pal == null: pal = near
	if near != pal and act != "lap" and then != "lap" and pet <= 0.0 and position.distance_to(near.position) < position.distance_to(pal.position) - 1.5: pal = near
	G.be(pal); _live(dt); G.home()
## Its friend has gone indoors.
func lose(p: Player) -> void:
	if pal != p: return
	pal = G.players[0]; if act == "lap" or then == "lap": position = G.world.at(position.x, position.z); act = "here"; t = 14.0; leap = {}; then = ""; perched = false
func _live(dt: float) -> void:
	if G.main.state == "title" and act != "rest": morning()
	_t += dt; t -= dt; pet = maxf(0.0, pet - dt); _said -= dt; var pl := G.player; var dp := G.flat(pl.position - position); var far := dp.length(); var want := Vector3.ZERO; var sp := 0.0; var show := ""
	var rush := pl.vel.length() > 4.2 and pl.mode in ["free", "sled", "ride"]
	if far < 7.5 and _still(): calm += dt * (1.0 + 0.7 * trust)
	else: calm = maxf(0.0, calm - dt * (3.0 if rush and far < 7.0 else 0.25))
	if not leap.is_empty(): _fly(dt)
	elif act == "lap":
		_lap_t += dt
		if pl.mode != "sit" or pl.in_fight: # you are up, so it is too
			var s := pl.position + Basis(Vector3.UP, pl.yaw) * Vector3(0.75, 0, -0.2); s = G.world.push_out(s, 0.2); _leap(G.world.at(s.x, s.z), 0.25, "here"); t = 14.0
		else:
			position = _lap(pl); yaw = pl.yaw + PI * 0.5 * lap_side; pl.lap = lap_side; show = "knead" if _lap_t < 4.5 else "nap"
			if _lap_t > 2.0 and trust < 2: trust = 2; G.ui.toast("Don't move.", 3.5); G.main.save_game()
			if _lap_t > 2.0 and _lap_t - dt <= 2.0: G.main.task("lap")
	elif pet > 0.0:
		if not perched: yaw = G.damp_ang(yaw, G.yaw_of(dp) + 0.5, 6.0, dt)
		if pl.mode == "free": pl.yaw = G.damp_ang(pl.yaw, G.yaw_of(-dp), 6.0, dt) if pl.vel.length() < 0.6 else pl.yaw
		if randf() < dt * 1.6: G.fx.hearts(position + Vector3.UP * 0.45, 1)
	elif pl.in_fight and act not in ["go", "rest"]: _leave()
	else: match act: # (no one-line "if" at the end of a branch above: the next elif would belong to it)
		"rest":
			show = how
			if pl.in_fight and position.distance_to(G.world.bell.position) < 26.0 and spot.name != "hut": _leave()
			elif rush and far < 4.2 and trust < 2 and position.y - pl.position.y < 0.9: G.sfx.play("mrrp", position, -9.0, 1.2); _leave()
			else: _decide(far, dt)
			if t < 0.0 and act == "rest":
				t = randf_range(14, 45); var r := randf()
				if r < 0.36 and far > 4.0: act_out("stretch"); _leave()
				elif r < 0.50 and G.dog.vel.length() < 0.2 and G.dog.position.distance_to(position) < 14.0 and position.y - G.dog.position.y < 0.8: _down("buddy"); t = 30.0
				else: how = ["sit", "loaf", "nap", "groom"].filter(func(x: String) -> bool: return x != how).pick_random(); if how == "groom": t = randf_range(5, 9)
		"go":
			var d := G.flat(spot.foot - position); _go_fast = rush and far < 9.0 or pl.in_fight
			if d.length() < 0.35: _leap(spot.pos, 0.3, "rest"); t = randf_range(16, 40); how = "sit"
			else: want = d.normalized(); sp = 4.8 if _go_fast else (2.2 if d.length() > 9.0 else 0.95)
			_lost = _lost + dt if _stuck > 0.3 else maxf(0.0, _lost - dt); if _lost > 4.0 or t < 0.0: _slip()
		"visit": # its own idea entirely
			if rush and far < 5.0 and trust < 2: _leave()
			elif far > 13.0 or t < 0.0: _leave()
			elif pl.vel.length() > 0.8: show = "sit"; yaw = G.damp_ang(yaw, G.yaw_of(dp), 4.0, dt)      # waits to see what you are up to
			elif far > 0.78: want = dp.normalized(); sp = 2.2 if trust > 1 and far > 3.0 else 0.95
			else:
				act = "here"; t = 26.0; act_out("rub"); _lap_t = 0.0; if trust > 0: _purr_now(3.0)
				if pl.mode == "free" and pl.idle > 1.5: _beside(1.6)
		"here":
			show = "sit"; _lap_t += dt; if far > 0.3: yaw = G.damp_ang(yaw, G.yaw_of(dp), 3.0, dt)
			if pl.vel.length() > 1.0 and far > 2.2 or t < 0.0 and far > 1.2 or rush and trust < 2 and far < 3.0: _leave()
			elif t < 0.0: t = 20.0; act_out("rub")
			elif pl.mode == "sit" and trust > 0 and pl.cozy > 2.0 and _lap_t > 2.6 and far < 1.8 and _still(): _onto(pl)
			elif far > 1.5 and far < 6.0 and calm > 2.5: act = "visit"; t = 20.0
			elif pl.vel.length() > 0.6 and far < 0.42: var s := G.world.push_out(position - dp.normalized() * 0.7, 0.2); _leap(G.world.at(s.x, s.z), 0.2, "here")
		"buddy": # Biscuit thinks this is the best thing that has ever happened
			var q := G.dog.position + Basis(Vector3.UP, G.dog.yaw) * Vector3(0.40, 0, 0.05); var d := G.flat(q - position)
			if G.dog.vel.length() > 0.8 or t < 0.0 or rush and far < 3.0: _leave()
			elif d.length() > 0.14 and how != "by": want = d.normalized(); sp = minf(1.1, 0.3 + d.length() * 2.0); how = "near"
			else:
				if how != "by": how = "by"; act_out("rub"); G.dog.happy = 1.6; G.fx.hearts(G.dog.position + Vector3.UP * 0.6, 2)
				yaw = G.damp_ang(yaw, G.dog.yaw, 5.0, dt); show = "sit" if t > 18.0 else "loaf"; _decide(far, dt)
		"hunt":
			var d := G.flat(goal - position); yaw = G.damp_ang(yaw, G.yaw_of(d), 8.0, dt)
			if d.length() > 1.15:
				want = d.normalized(); sp = 3.0; _lap_t = 0.0
				if t < 0.0: _leave()
			else:
				show = "stalk"; _lap_t += dt
				if _lap_t > 0.85: _leap(G.world.at(goal.x, goal.z), 0.5, "caught")
		"caught": act = "here"; t = 9.0; _lap_t = 0.0; G.fx.burst(position + Vector3.UP * 0.08, Vector3.UP, 0.7); G.trails.dab(position + G.fwd(yaw) * 0.15, 0.2, 0.7); act_out("flick")
		_: _leave()
	_walk(want, sp, dt); _look(dp, far, dt); _animate(show, dt)
	if not met and G.main.state == "play" and G.main._guide != 1 and far < 11.0 and G.ui.quiet() and not pl.in_fight and G.cam.is_position_in_frustum(position + Vector3.UP * 0.2) and not G.world.blocked(G.cam.global_position, position + Vector3.UP * 0.35):
		met = true; G.ui.toast("A cat in four white mittens! Don't run at it. Stand still, and let it decide.", 7.0); G.sfx.play("meow", position, -3.0); G.main.save_game()

## You have been still for a while. First a slow blink, then perhaps more.
func _decide(far: float, dt: float) -> void:
	if calm > 2.0 and calm < 9.0 and _slow <= 0.0 and how != "nap" and calm - dt * 2.4 <= 2.0:
		_slow = 1.7; if far < 7.5 and not blinked and G.main.state == "play" and G.main._guide != 1: blinked = true; G.ui.toast("It looked at you and blinked, very slowly. From a cat, that is a kind word.", 5.5)
	if calm > 4.6 and far < 7.5 and G.main.state == "play" and not G.player.in_fight:
		if far < 0.8 and not perched: act = "here"; t = 26.0; _lap_t = 0.0
		else: _down("visit"); t = 24.0; if _said < 0.0: _said = 20.0; G.sfx.play("mrrp", position, -5.0)
	elif calm > 1.0 and how == "nap": how = "sit"; t = maxf(t, 8.0)
func _slip() -> void: # nobody is looking: it is simply there already, as cats are
	_lost = 0.0; _stuck = 0.0
	if G.far(position) > 9.0 and not G.seen(position + Vector3.UP * 0.2) and not G.seen(spot.pos): _perch(); act = "rest"
	else: spot = _pick(); t = 40.0
func _purr_now(s: float) -> void: _hum = maxf(_hum, s)

func _fly(dt: float) -> void:
	leap.t += dt; var u := minf(leap.t / leap.secs, 1.0); var a: Vector3 = leap.from; var b: Vector3 = leap.to; if then == "lap": b = _lap(G.player)
	position = a.lerp(b, smoothstep(0.0, 1.0, u) * 0.4 + u * 0.6); var h: float = leap.h; var rise := maxf(b.y - a.y, 0.0); position.y = lerpf(a.y, b.y, u) + 4.0 * u * (1.0 - u) * maxf(h - rise * 0.5, 0.08)
	if u < 1.0: return
	leap = {}; position = b; var next := then; then = ""; if next != "": act = next
	if act == "rest": perched = true; _sat = spot; vel = Vector3.ZERO
	elif act != "lap": G.fx.kick(position, Vector3.UP * 0.6, 3, 0.10); G.sfx.play("step%d" % (randi() % 5), position, -18.0, 1.7)
	if act == "leave": _leave()

func _walk(want: Vector3, sp: float, dt: float) -> void:
	if not leap.is_empty() or act == "lap" or perched: return
	if want != Vector3.ZERO: # the way Biscuit finds a way, with less faith in it
		if G.flat(position - _was).length() < sp * dt * 0.35: _stuck += dt
		else: _stuck = maxf(0.0, _stuck - dt * 0.25)
		if _stuck > 0.25: want = want.rotated(Vector3.UP, _side * 1.35)
		if _stuck > 2.2: _side = -_side; _stuck = 0.3
		for a: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5, 2.0]:
			var w := want.rotated(Vector3.UP, a * _side); if G.world.touch(position + w * 0.55 + Vector3.UP * 0.25, 0.18).is_empty(): want = w; break
	else: _stuck = 0.0
	_was = position; vel = G.dampv(vel, want * sp, 7.0, dt); var p := G.world.push_out(position + vel * dt, 0.16)
	if dt > 0.0 and p.distance_to(position + vel * dt) > 0.01: vel = G.flat(p - position) / dt
	var g := G.world.ground(p.x, p.z); position = Vector3(p.x, G.damp(position.y, g, 20.0, dt) if absf(position.y - g) < 1.5 else g, p.z)
	var v := vel.length(); if v > 0.25: yaw = G.damp_ang(yaw, G.yaw_of(vel), 9.0, dt)
	_stride += v * dt
	if _stride > 0.17 and not G.world.on_pond(p.x, p.z): # one neat line of prints, as cats do
		_stride = 0.0; _side_step = -_side_step; G.trails.dab(position + Basis(Vector3.UP, yaw) * Vector3(0.028 * _side_step, 0, 0), 0.042, 0.55)
		if v > 3.0: G.sfx.play("step%d" % (randi() % 5), position, -22.0, 1.8)
var _side_step := 1.0

func _look(dp: Vector3, far: float, dt: float) -> void: # watches you, or a flake, or nothing at all
	var on := far < 9.0 and act != "lap" and how != "nap" and (calm > 0.6 or act in ["visit", "here"] or fmod(_t, 11.0) < 5.0); var to := clampf(wrapf(G.yaw_of(dp) - yaw, -PI, PI), -1.15, 1.15) if on else sin(_t * 0.35) * 0.3 * float(act == "rest")
	if absf(wrapf(G.yaw_of(dp) - yaw, -PI, PI)) > 2.2: to = 0.0
	_eye = G.damp(_eye, to, 4.0, dt); _nod = G.damp(_nod, clampf(atan2(G.player.position.y + 0.9 - position.y - 0.4, maxf(far, 0.5)), -0.4, 0.6) if on else 0.0, 4.0, dt)
	_slow = maxf(0.0, _slow - dt); _wink -= dt; if _wink < -0.14: _wink = randf_range(2.5, 7.0)

func _animate(show: String, dt: float) -> void:
	var C := Moves.cat; var v := vel.length() if not perched and act != "lap" and leap.is_empty() else 0.0; var go := smoothstep(0.08, 0.5, v); var fast := smoothstep(1.4, 2.0, v); var run := smoothstep(3.4, 4.4, v); var u := fposmod(_ph, 1.0)
	_ph += v * dt / lerpf(lerpf(C.walk.metres, C.trot.metres, fast), C.run.metres, run)
	var P := _pose; P.mix(C.idle, _t / C.idle.secs); P.mix(C.walk, u, go * (1.0 - fast)); P.mix(C.trot, u, go * fast * (1.0 - run)); P.mix(C.run, u, go * run)
	if v > 0.3 or not leap.is_empty(): show = ""
	for n: String in ["sit", "loaf", "nap", "groom", "knead", "stalk"]: P.mix(C[n], _t / C[n].secs, _w(n, show == n, 0.45, dt, 0.28))
	P.mix(C.petted, _t / C.petted.secs, _w("pet", pet > 0.0 and act != "lap", 0.35, dt))
	if not leap.is_empty(): _w_at = clampf(leap.t / leap.secs, 0.0, 1.0)
	P.mix(C.leap, _w_at, _w("leap", not leap.is_empty(), 0.06, dt, 0.12))
	if _shot != null:
		_shot_t += dt; P.mix(_shot, _shot_t / _shot.secs, smoothstep(0.0, 0.14, _shot_t) * smoothstep(_shot.secs, _shot.secs * 0.8, _shot_t) * (1.0 - go)); if _shot_t >= _shot.secs: _shot = null
	var x := P.v; _flip = move_toward(_flip, -1.0 if act == "lap" and lap_side > 0 else 1.0, dt * 3.0)
	for k: int in [Moves.DBY, Moves.DBZ, Moves.DHY, Moves.DHZ, Moves.TZ, Moves.TS]: x[k] *= _flip      # on a lap the face goes to the outside
	var slope := 0.0; if not perched and act != "lap" and leap.is_empty(): slope = asin(clampf(-G.world.normal(position.x, position.z).dot(G.fwd(yaw)), -0.7, 0.7))
	_slope = G.damp(_slope, slope, 12.0, dt); body.position = Vector3(0, x[Moves.DY], 0); body.scale = Vector3(1.0 - x[Moves.DSQ] * 0.5, 1.0 + x[Moves.DSQ], 1.0 - x[Moves.DSQ] * 0.5); body.rotation = Vector3(_slope + x[Moves.DBX], yaw + x[Moves.DBY], x[Moves.DBZ])
	for i in 4: legs[i].rotation.x = x[Moves.FL + i * 2]; legs[i].position.y = 0.20 + x[Moves.FLY + i * 2]
	var awake := 1.0 - x[Moves.BK]; head.rotation = Vector3(x[Moves.DHX] + _nod * awake * (1.0 - go * 0.6), x[Moves.DHY] + _eye * awake * (1.0 - go * 0.5), x[Moves.DHZ]); head.position.y = 0.385 + x[Moves.DHYO]
	ears[0].rotation = Vector3(x[Moves.EL], 0, 0); ears[1].rotation = Vector3(x[Moves.ER], 0, 0)
	# the tail: the clip gives its shape, a slow wave and a little lag give it a mind of its own
	var turn := clampf(wrapf(yaw - _was_yaw, -PI, PI) / maxf(dt, 0.001), -8.0, 8.0); _was_yaw = yaw; _whipv += ((turn * 0.05 - _whip) * 70.0 - _whipv * 9.0) * minf(dt, 0.03); _whip += _whipv * minf(dt, 0.03)
	tail[0].basis = Basis(Vector3.RIGHT, -x[Moves.TX]) * Basis(Vector3.UP, x[Moves.TZ] + _whip)
	for k in range(1, 5): tail[k].rotation = Vector3(-x[Moves.TC] + sin(_t * 1.3 - k * 0.8) * 0.05, x[Moves.TS] + _whip * 0.6 + sin(_t * 1.9 - k * 0.9) * 0.05 * k * awake, 0)
	var shut := maxf(x[Moves.BK], maxf(sin(clampf(_slow / 1.7, 0.0, 1.0) * PI), 1.0 if _wink < 0.0 else 0.0)); eyes.scale.y = 1.0 - 0.9 * minf(shut * 1.25, 1.0)
	# purring, which you also feel in your hands
	_hum = maxf(0.0, _hum - dt); purr = move_toward(purr, 1.0 if act == "lap" and _lap_t > 0.8 or pet > 0.0 or _hum > 0.0 else 0.0, dt * 0.7); _breath += dt
	if G.sfx: G.sfx.purr(global_position, purr)
	if purr > 0.5 and _breath > 0.85 and (act == "lap" or pet > 0.0): _breath = 0.0; _in = not _in; G.pad.buzz(0.10 if _in else 0.06, 0.0, 0.62)
var _w_at := 0.0; var _in := false; var _flip := 1.0

func act_out(n: String) -> void: _shot = Moves.cat[n]; _shot_t = 0.0
func _w(n: String, on: bool, secs: float, dt: float, out := -1.0) -> float:
	var x := move_toward(W.get(n, 0.0) as float, 1.0 if on else 0.0, dt / (secs if on or out < 0.0 else out)); W[n] = x; return x * x * (3.0 - 2.0 * x)

var _bell: MeshInstance3D; var _ding := 0.0
## A collar with a bell the size of a pea.
func wear(yes: bool) -> void:
	if yes and _bell == null: _bell = MK.new().of(MK.KNIT).torus(Vector3(0, 0.318, -0.152), 0.076, 0.017, Color("4a6fb5"), 18, 6, 0, 0, Vector3(0.55, 0, 0)).of(MK.BRASS).ball(Vector3(0, 0.262, -0.222), Vector3.ONE * 0.026, Color("f0c050"), 9).cubes(0.014, G.lined(1.0), true, true); body.add_child(_bell)
	if _bell: _bell.visible = yes
func note() -> String: return ["Comes and goes. Runs from running. Seems to like people who sit still.", "Let me pet it. Everybody calls it something else.", "Has slept on my lap." if title != "" else "Has slept on my lap. Still needs a name."][trust]
func dump() -> Dictionary: return {"trust": trust, "title": title, "met": met, "blinked": blinked}
func restore(d: Dictionary) -> void: trust = clampi(int(d.get("trust", 0)), 0, 2); title = str(d.get("title", "")).substr(0, 14); met = d.get("met", false); blinked = d.get("blinked", false); morning()
