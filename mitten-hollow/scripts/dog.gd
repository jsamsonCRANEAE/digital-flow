class_name Dog
extends Node3D
## Biscuit. Believes every snowball can be fetched. Has never once fetched a snowball.

var mode := "follow"; var t := 0.0; var goal := Vector3.ZERO; var vel := Vector3.ZERO; var yaw := 0.0; var ph := 0.0; var happy := 0.0; var pet := 0.0
var body: Node3D; var head: Node3D; var tail: Node3D; var legs: Array[Node3D] = []; var tongue: MeshInstance3D; var ears: Array[Node3D] = []
var _t := 0.0; var _stride := 0.0; var _bark := 6.0; var _dig := 0.0; var _stuck := 0.0; var _side := 1.0; var _was := Vector3.ZERO; var _y := 0.0; var _vy := 0.0
var W := {}; var _pose := Moves.Pose.new(Moves.DOG); var _shot: Moves.Clip; var _shot_t := 0.0; var _hop := 0.0; var _hop_t := 0.43; var _hop_at := 0.0; var _wag := 0.0; var _eye := 0.0; var _slope := 0.0; var _sway := 0.0; var _swayv := 0.0; var _was_yaw := 0.0

func _ready() -> void:
	var m := G.lined(1.0); var tan := Color("d99a55"); var cream := Color("fbeed6"); var dk := Color("3a2a26")
	body = Node3D.new(); add_child(body)
	var b := MK.new().of(MK.FUR).ball(Vector3(0, 0.36, 0.02), Vector3(0.165, 0.165, 0.27), tan, 16).ball(Vector3(0, 0.33, -0.12), Vector3(0.15, 0.17, 0.15), cream, 14).ball(Vector3(0, 0.29, 0.04), Vector3(0.14, 0.12, 0.23), cream, 14).ball(Vector3(0, 0.37, 0.18), Vector3(0.155, 0.155, 0.14), tan, 14)
	body.add_child(b.cubes(0.025, m, true, true))
	head = Node3D.new(); head.position = Vector3(0, 0.53, -0.24); body.add_child(head)
	var h := MK.new().of(MK.FUR).ball(Vector3(0, 0.02, -0.02), Vector3(0.155, 0.142, 0.148), tan, 16).ball(Vector3(0, -0.035, -0.12), Vector3(0.088, 0.066, 0.095), cream, 12).ball(Vector3(0.075, -0.03, -0.075), Vector3(0.07, 0.07, 0.07), cream, 10).ball(Vector3(-0.075, -0.03, -0.075), Vector3(0.07, 0.07, 0.07), cream, 10)
	h.of(MK.LEATHER).ball(Vector3(0, -0.008, -0.212), Vector3(0.027, 0.021, 0.018), dk, 9)
	for s: float in [-1.0, 1.0]:
		h.of(MK.PLAIN).ball(Vector3(s * 0.06, 0.04, -0.148), Vector3(0.019, 0.024, 0.012), dk, 9).ball(Vector3(s * 0.06 + 0.006, 0.049, -0.159), Vector3(0.006, 0.006, 0.004), Color.WHITE, 6, 0.8).of(MK.FUR).ball(Vector3(s * 0.055, 0.082, -0.128), Vector3(0.022, 0.012, 0.014), cream, 7)
		var e := Node3D.new(); e.position = Vector3(s * 0.095, 0.115, 0.0); head.add_child(e); ears.append(e)
		e.add_child(MK.new().of(MK.EAR).lathe([Vector2(0.055, -0.02), Vector2(0.045, 0.04), Vector2(0.018, 0.095), Vector2(0.001, 0.108)], Transform3D(Basis.from_scale(Vector3(1, 1, 0.5)), Vector3.ZERO), tan.darkened(0.08), 10).ball(Vector3(0, 0.03, -0.018), Vector3(0.028, 0.045, 0.014), Color("f2c3ad"), 8).cubes(0.025, m, true, true))
	head.add_child(h.cubes(0.025, m, true, true))
	tongue = MK.new().box(Transform3D(Basis(Vector3.RIGHT, 0.5), Vector3(0, -0.10, -0.165)), Vector3(0.024, 0.036, 0.007), 0.006, Color("f28a92")).cubes(0.025, m); head.add_child(tongue)
	tail = Node3D.new(); tail.position = Vector3(0, 0.46, 0.27); body.add_child(tail)
	tail.add_child(MK.new().of(MK.FUR).tube([Vector3(0, 0, 0), Vector3(0, 0.10, 0.045), Vector3(0, 0.185, 0.02), Vector3(0, 0.20, -0.055), Vector3(0, 0.15, -0.09)], 0.06, tan, 10, 0, 0, 0.035).ball(Vector3(0, 0.145, -0.09), Vector3.ONE * 0.045, cream, 8).cubes(0.025, m, true, true))
	for p: Vector3 in [Vector3(-0.09, 0.27, -0.13), Vector3(0.09, 0.27, -0.13), Vector3(-0.09, 0.27, 0.17), Vector3(0.09, 0.27, 0.17)]:
		var l := Node3D.new(); l.position = p; body.add_child(l); legs.append(l)
		if legs.size() == 4: wear("", false)
		l.add_child(MK.new().of(MK.FUR).cyl(Vector3(0, -0.23, 0), Vector3(0, 0.03, 0), 0.04, 0.062, tan, 9).ball(Vector3(0, -0.235, -0.015), Vector3(0.05, 0.038, 0.06), cream, 9).cubes(0.025, m, true, true))

var _neck: MeshInstance3D; var _cap: MeshInstance3D; var _worn := "?"
## His collar, or a bandana from the shop, and a hat if you bought him one.
func wear(id: String, hat: bool) -> void:
	if _worn == id + str(hat): return
	_worn = id + str(hat); var m := G.lined(1.0); var c := Color("d9534a") if id == "" else Color(Goods.item(id)[5] as String); if _neck: _neck.queue_free()
	var b := MK.new().of(MK.KNIT).torus(Vector3(0, 0.44, -0.18), 0.125, 0.032, c, 16, 7, 0, 0, Vector3(0.75, 0, 0)).of(MK.BRASS).ball(Vector3(0, 0.335, -0.285), Vector3(0.03, 0.03, 0.02), Color("f0c050"), 8).of(MK.KNIT).box(Transform3D(Basis(Vector3.RIGHT, 0.3), Vector3(0, 0.36, -0.275)), Vector3(0.07, 0.05, 0.012), 0.01, c)
	if id != "": b.of(MK.CLOTH).cyl(Vector3(0, 0.40, -0.265), Vector3(0, 0.27, -0.300), 0.115, 0.02, c, 12).ball(Vector3(-0.045, 0.375, -0.375), Vector3.ONE * 0.016, Color("fff6e6"), 5).ball(Vector3(0.045, 0.365, -0.37), Vector3.ONE * 0.016, Color("fff6e6"), 5).ball(Vector3(0, 0.325, -0.37), Vector3.ONE * 0.016, Color("fff6e6"), 5)
	_neck = b.cubes(0.025, m, true, true); body.add_child(_neck); if _cap: _cap.queue_free(); _cap = null
	if hat: _cap = MK.new().of(MK.KNIT).lathe([Vector2(0.092, 0.10), Vector2(0.088, 0.155), Vector2(0.060, 0.20), Vector2(0.001, 0.215)], Transform3D(Basis(Vector3.BACK, 0.10), Vector3(0, 0.02, -0.02)), Color("d9534a"), 14).torus(Vector3(0.0, 0.128, -0.02), 0.090, 0.024, Color("fff6e6"), 16, 6).of(MK.FUR).ball(Vector3(-0.022, 0.250, -0.02), Vector3.ONE * 0.040, Color("fff6e6"), 8).cubes(0.022, m, true, true); head.add_child(_cap)

var home := false                # he has been asked to stay in and mind the fire
func to_rug() -> void: position = House.O + Vector3(-1.75, 0.07, 0.95); yaw = -0.6; vel = Vector3.ZERO; mode = "follow"; pet = 0.0; reset_physics_interpolation()
var _best := INF; var _since := 0.0 # how close he has come to the ball, and how long ago that was
var pal: Player                  # with several of you he keeps to one: the last who petted him or threw for him, or whoever is much closer
func ball_landed(p: Vector3) -> void:
	if mode in ["follow", "chase"] and pet <= 0.0 and not House.here(self) and not G.player.in_fight and position.distance_to(p) < 34.0 and World.within(p.x, p.z) == Vector2(p.x, p.z):
		pal = G.player; mode = "chase"; goal = p; t = 6.0; happy = 1.0; _best = INF; _since = 0.0

func do_pet() -> void:
	pal = G.player; pet = 2.6; mode = "follow"; vel = Vector3.ZERO; happy = 4.0
	G.fx.hearts(position + Vector3.UP * 0.7, 7); G.sfx.play("pant", position, -2.0); G.sfx.play("bark", position, -9.0, 1.2)
	G.days.tally("pets"); G.main.task("dog")

func _process(dt: float) -> void:
	var near := G.nearest(position); var d := position.distance_to(pal.position) if pal else INF
	if near != pal and pet <= 0.0 and (position.distance_to(near.position) < d * 0.35 or d > 25.0 and G.far(position) < 12.0): pal = near
	G.be(pal); _live(dt); G.home()
func _live(dt: float) -> void:
	_t += dt; happy = maxf(0.0, happy - dt * 0.6); pet = maxf(0.0, pet - dt); t -= dt; _bark -= dt
	var pl := G.player
	var want := Vector3.ZERO; var sp := 0.0; var sit := false
	var inside := House.here(self); var gone := G.away(pl) and mode != "sleigh"; var waits := House.room(self) == 3; var same := House.room(pl) == House.room(self) and not gone and not waits; if home and not inside and pet <= 0.0 and mode != "sleigh": to_rug(); inside = true; same = House.room(pl) == 1
	if inside and not same and not G.players.any(func(q: Player) -> bool: return House.here(q)): return      # asleep on the rug, and nobody is there to see it
	var dp := G.flat((pl.position if same else (G.grocery.mat(self) if waits else House.O + Vector3(-1.75, 0, 0.95) if inside else (G.lift.waiting() if gone else G.days.door()))) - position); var far := dp.length()
	if pet > 0.0: # on its own lines: a one-line "if" at the end would take the elif below for itself
		sit = true; yaw = G.damp_ang(yaw, G.yaw_of(dp), 8.0, dt)
		if randf() < dt * 3.0: G.fx.hearts(position + Vector3.UP * 0.65, 1)
	elif mode == "sleigh": sit = true; _y = 0.0; _vy = 0.0; happy = minf(happy, 0.9)
	elif mode == "chase":
		var d := G.flat(goal - position)
		if d.length() < _best - 0.04: _best = d.length(); _since = 0.0
		else: _since += dt
		# a snowman, a wall or a pine may stand where it landed: then he digs as close as he can get
		if d.length() < 0.5 or (_since > 0.4 and d.length() < minf(4.0, _best + 0.9)): mode = "dig"; _dig = 1.5; vel = Vector3.ZERO
		elif t < 0.0: mode = "follow"
		else: want = d.normalized(); sp = 7.4
	elif mode == "dig":
		_dig -= dt; if G.flat(goal - position).length() > 0.3: yaw = G.damp_ang(yaw, G.yaw_of(goal - position), 9.0, dt)
		if randf() < dt * 15.0: G.fx.kick(position + G.fwd(yaw) * 0.4 + Vector3.UP * 0.1, -G.fwd(yaw) * 6.0, 2, 0.18)
		if _dig < 0.0: mode = "follow"; G.trails.dab(position + G.fwd(yaw) * 0.4, 0.25, 0.8); happy = 1.5; act_out("shake"); G.main.task("fetch"); if randf() < 0.6: _woof()
	else:
		if pl.in_fight and not inside: # watches from the bell
			var d := G.flat(Vector3(World.ARENA.x - 18.5, 0, 2.5) - position)
			if d.length() > 1.0: want = d.normalized(); sp = clampf(d.length(), 2.5, 6.4)
			else: sit = true; yaw = G.damp_ang(yaw, -PI / 2, 5.0, dt)
		elif pl.mode == "sled" and same: # beside the sled, never behind it, where he would fill the picture
			var l := Basis(Vector3.UP, -pl.yaw) * -dp; var d := Vector3((2.1 if l.x >= 0.0 else -2.1) - l.x, 0, -l.z)      # where he is, seen from the sled
			if absf(d.x) > 0.7 and l.z > 0.5: d.z = -absf(d.x) * 0.5      # out to the side first
			if d.length() > 0.5: want = Basis(Vector3.UP, pl.yaw) * d.normalized(); sp = clampf(maxf(d.length() * 2.5, pl.sled.vel + 1.0), 2.0, 9.5)
		elif far > 34.0 and same and not inside: position = G.world.at(pl.position.x - 9.0 * sin(pl.yaw + 0.7) * -1.0, pl.position.z + 9.0 * cos(pl.yaw + 0.7)); position = G.world.push_out(position, 0.3)
		elif far > 7.0: want = dp.normalized(); sp = 7.4 if pl.mode != "ride" else 10.0
		elif far > 2.3 and (pl.vel.length() > 0.5 or far > 3.4): want = dp.normalized(); sp = clampf(maxf(far * 1.3, pl.vel.length() + (far - 2.6) * 1.2), 2.0, 7.4 if pl.mode != "ride" else 10.0)     # keeps pace with a running child
		else: sit = (pl.vel.length() < 0.4 or not same) and far < 3.6; if sit and far > 0.6: yaw = G.damp_ang(yaw, G.yaw_of(dp), 3.0, dt)
	if want != Vector3.ZERO:
		# judged by the ground really covered: pressed into a corner he still "runs"
		if G.flat(position - _was).length() < sp * dt * 0.35: _stuck += dt
		else: _stuck = maxf(0.0, _stuck - dt * 0.25)
		if _stuck > 0.25: want = want.rotated(Vector3.UP, _side * 1.35)
		if _stuck > 2.2: _side = -_side; _stuck = 0.3
		for a: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5, 2.0]:
			var w := want.rotated(Vector3.UP, a * _side)
			if G.world.touch(position + w * 0.8 + Vector3.UP * 0.3, 0.24).is_empty(): want = w; break
	else: _stuck = 0.0
	_was = position
	vel = G.dampv(vel, want * sp, 5.0 if not G.world.on_ice(position.x, position.z) else 1.6, dt)
	var p := G.world.push_out(position + vel * dt, 0.22)
	vel = G.flat(p - position) / maxf(dt, 0.001) if dt > 0.0 and p.distance_to(position + vel * dt) > 0.01 else vel
	_vy -= 14.0 * dt; _y = maxf(0.0, _y + _vy * dt); if _y == 0.0: _vy = 0.0
	if happy > 1.0 and _y == 0.0 and pet <= 0.0 and randf() < dt * 1.5: _vy = 3.0; _hop_t = 0.43
	var g := G.world.ground(p.x, p.z)
	position = Vector3(p.x, G.damp(position.y, g, 20.0, dt) if absf(position.y - g) < 3.0 else g, p.z)
	if mode == "sleigh" and G.visit.z: position = G.visit.z.shown(Sleigh.DOG) + Vector3.DOWN * 0.02; vel = Vector3.ZERO; yaw = G.visit.z.yaw      # ears in the wind
	var v := vel.length()
	if v > 0.4: yaw = G.damp_ang(yaw, G.yaw_of(vel), 9.0, dt)
	var C := Moves.dog; var go := smoothstep(0.15, 1.2, v); var fast := smoothstep(3.6, 5.4, v); var u := fposmod(ph, 1.0)
	ph += v * dt / lerpf(C.trot.metres, C.gallop.metres, fast); _stride += v * dt
	if _stride > 0.34 and not G.world.on_pond(position.x, position.z):
		_stride = 0.0; var side := Basis(Vector3.UP, yaw) * Vector3(0.08, 0, 0)
		G.trails.dab(position + side, 0.06, 0.6); G.trails.dab(position - side + G.fwd(yaw) * 0.15, 0.06, 0.6)
		if v > 4.0: G.fx.kick(position, -vel * 0.5, 2, 0.14); G.sfx.play("step%d" % (randi() % 5), position, -17.0, 1.4)
	# the same layered clips the children use
	var P := _pose; P.mix(C.idle, _t / C.idle.secs); P.mix(C.trot, u, go * (1.0 - fast)); P.mix(C.gallop, u, go * fast)
	var si := _w("sit", sit and pet <= 0.0, 0.3, dt); P.mix(C.sit, _t / C.sit.secs, si)
	var be := _w("beg", sit and pet <= 0.0 and pl.mug > 0.0 and far < 2.6 and fmod(_t, 13.0) < 5.0, 0.3, dt); P.mix(C.beg, _t / C.beg.secs, be)
	P.mix(C.petted, _t / C.petted.secs, _w("pet", pet > 0.0, 0.3, dt)); P.mix(C.dig, _t / C.dig.secs, _w("dig", mode == "dig", 0.18, dt))
	if _y > 0.0: _hop += dt / maxf(_hop_t, 0.1)
	else: _hop = 0.0
	if _y > 0.0: _hop_at = minf(_hop, 1.0)
	P.mix(C.hop, _hop_at, _w("hop", _y > 0.02, 0.05, dt, 0.1))
	if _shot != null:
		_shot_t += dt; var k := smoothstep(0.0, 0.06, _shot_t) * smoothstep(_shot.secs, _shot.secs * 0.75, _shot_t); P.mix(_shot, _shot_t / _shot.secs, k)
		if _shot_t >= _shot.secs: _shot = null
	var x := P.v; var pn := G.world.normal(p.x, p.z); var slope := asin(clampf(-pn.dot(G.fwd(yaw)), -0.7, 0.7)); _slope = G.damp(_slope, slope, 12.0, dt)
	var turn := wrapf(yaw - _was_yaw, -PI, PI) / maxf(dt, 0.001); _was_yaw = yaw; _swayv += ((clampf(turn * 0.03 * v / 5.0, -0.22, 0.22) - _sway) * 120.0 - _swayv * 13.0) * minf(dt, 0.03); _sway += _swayv * minf(dt, 0.03)
	body.position = Vector3(0, _y + x[Moves.DY], 0); body.scale = Vector3(1.0 - x[Moves.DSQ] * 0.5, 1.0 + x[Moves.DSQ], 1.0 - x[Moves.DSQ] * 0.5)
	body.rotation = Vector3(_slope + x[Moves.DBX], yaw + x[Moves.DBY], x[Moves.DBZ] + _sway)
	for i in 4: legs[i].rotation.x = x[Moves.FL + i * 2]; legs[i].position.y = 0.27 + x[Moves.FLY + i * 2]
	_eye = G.damp(_eye, clampf(wrapf(G.yaw_of(dp) - yaw, -PI, PI), -0.8, 0.8) * (0.7 if sit else 0.15), 7.0, dt)
	head.rotation = Vector3(x[Moves.DHX], x[Moves.DHY] + _eye, x[Moves.DHZ] - _sway * 0.6); head.position.y = 0.53 + x[Moves.DHYO]
	_wag += dt * (9.0 + happy * 8.0); tail.rotation = Vector3(x[Moves.TX], 0, x[Moves.TZ] + sin(_wag) * (0.10 + 0.28 * minf(1.0, happy)))
	ears[0].rotation.x = x[Moves.EL]; ears[1].rotation.x = x[Moves.ER]
	tongue.visible = v > 3.0 or happy > 0.4 or pet > 0.0
	if _bark < 0.0: _bark = randf_range(14, 34); if far < 14.0 and randf() < 0.6 and G.main.state == "play": _woof()

func _woof() -> void: G.sfx.play("bark", position, -6.0, randf_range(0.95, 1.1)); act_out("bark"); happy = maxf(happy, 0.8)
func act_out(n: String) -> void: _shot = Moves.dog[n]; _shot_t = 0.0
func _w(n: String, on: bool, secs: float, dt: float, out := -1.0) -> float:
	var x := move_toward(W.get(n, 0.0) as float, 1.0 if on else 0.0, dt / (secs if on or out < 0.0 else out)); W[n] = x; return x * x * (3.0 - 2.0 * x)
