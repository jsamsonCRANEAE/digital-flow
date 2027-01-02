class_name Dolphin
extends Swimmer
## Dolphins keep a boat company because it is fun. They swim beside it, and every few moments one of them has to see what is going on up there.
## `with` says where the boat is and how fast it goes; SeaLife sees to that.

var side := 1.0; var ahead := 1.0; var deep := 0.0; var vy := 0.0; var turn := ""; var turn_t := 0.0; var leap_in := 4.0; var sp := 0.0; var _out := false; var _roll := 0.0; var fluke: Node3D; var _gone := 1.0; var size := 1.0
var with := Callable()           # -> [where, how fast]. While there is nobody to swim with, they are not here

func make(l: SeaLife, q: Dictionary) -> Animal:
	super.make(l, q); kind = "dolphin"; called = "the dolphin"; tall = 1.3; mid = 0.1; room = 0.9; sees = 130.0; side = q.get("side", 1.0); ahead = q.get("ahead", 1.0); size = q.get("size", 1.0); _build(); body.visible = false; return self
func _build() -> void:
	var c := Color("5d7188"); var dark := Color("3d4d63"); var pale := Color("d3d8d9"); var v := 0.034; body.scale = Vector3.ONE * size
	var a := joint(body, Vector3.ZERO); part(a, "dolphin_head", v, func() -> MK:
		var m := MK.new().of(MK.LEATHER).ball(Vector3(0, 0.030, -0.06), Vector3(0.150, 0.155, 0.190), c, 17).ball(Vector3(0, 0.0, 0.26), Vector3(0.195, 0.195, 0.330), c, 18).ball(Vector3(0, 0.060, 0.24), Vector3(0.160, 0.155, 0.320), dark, 15).cyl(Vector3(0, -0.012, -0.16), Vector3(0, -0.022, -0.36), 0.070, 0.040, c, 11).ball(Vector3(0, -0.022, -0.36), Vector3(0.042, 0.034, 0.035), c, 8)
		m.ball(Vector3(0, -0.080, 0.18), Vector3(0.150, 0.130, 0.330), pale, 15).cyl(Vector3(0, -0.046, -0.12), Vector3(0, -0.044, -0.35), 0.056, 0.030, pale, 9); return m)
	head = a; eyes = joint(a, Vector3(0, 0.012, -0.095)); part(eyes, "dolphin_eyes", 0.015, func() -> MK:
		var m := MK.new()
		for s: float in [-1.0, 1.0]: m.of(MK.GLAZE).ball(Vector3(s * 0.140, 0, 0), Vector3(0.018, 0.022, 0.024), Color("1c1a22"), 8).of(MK.PLAIN).ball(Vector3(s * 0.154, 0.010, -0.008), Vector3(0.006, 0.007, 0.007), Color.WHITE, 5, 0.9)
		return m, false)
	for s: float in [-1.0, 1.0]: var f := joint(a, Vector3(s * 0.150, -0.085, 0.16)); f.rotation = Vector3(0, s * -0.95, s * -0.60); part(f, "dolphin_fin%d" % int(s), v, func() -> MK: return MK.new().of(MK.LEATHER).ball(Vector3(s * 0.08, 0, 0), Vector3(0.110, 0.030, 0.075), dark, 10).ball(Vector3(s * 0.18, 0, 0.030), Vector3(0.075, 0.022, 0.042), dark, 8))
	var b := joint(body, Vector3.ZERO); part(b, "dolphin_back", v, func() -> MK:
		var m := MK.new().of(MK.LEATHER).ball(Vector3(0, 0, 0.0), Vector3(0.190, 0.190, 0.380), c, 18).ball(Vector3(0, 0.058, 0.0), Vector3(0.155, 0.150, 0.370), dark, 15).ball(Vector3(0, -0.075, -0.02), Vector3(0.140, 0.125, 0.330), pale, 13)
		for i in 5: m.ball(Vector3(0, 0.200 + i * 0.042, 0.020 + i * i * 0.009 + i * 0.016), Vector3(0.026 - i * 0.002, 0.046, 0.115 - i * 0.019), dark, 9)
		return m)
	var d := joint(body, Vector3.ZERO); part(d, "dolphin_stem", v, func() -> MK: return MK.new().of(MK.LEATHER).ball(Vector3(0, 0, -0.04), Vector3(0.130, 0.140, 0.330), c, 14).ball(Vector3(0, 0.030, -0.02), Vector3(0.105, 0.112, 0.320), dark, 12).cyl(Vector3(0, 0, 0.08), Vector3(0, 0, 0.38), 0.085, 0.045, c, 9))
	fluke = joint(body, Vector3.ZERO); part(fluke, "dolphin_fluke", v, func() -> MK:
		var m := MK.new().of(MK.LEATHER).ball(Vector3(0, 0, -0.02), Vector3(0.060, 0.040, 0.110), dark, 9)
		for s: float in [-1.0, 1.0]: m.ball(Vector3(s * 0.130, 0, 0.070), Vector3(0.150, 0.024, 0.075), dark, 10, 0, 0, Vector3(0, s * -0.42, 0))
		return m)
	parts = [[a, 0.0], [b, 0.66], [d, 1.16], [fluke, 1.58]]

func here() -> bool: return body.visible
func wake() -> void: body.visible = false; line.resize(0); turn = ""; _out = false; _shade(false)
func doing() -> Array: return ["air"] if _out else ["swim"]
func voice(db := -8.0) -> void: say("dolphin", "peep_fox", db, 1.9)
func saw(p: Player, what: String) -> void:
	if turn != "" or not here(): return
	pal = p; turn = what; turn_t = -randf_range(0.3, 0.8)
## Up it goes, if it is down here.
func leap(strong := 1.0) -> void: if here() and not _out and turn in ["", "hop"]: vy = randf_range(4.3, 5.0) * strong; leap_in = randf_range(6.0, 11.0)
func _shade(yes: bool) -> void:
	if Sea.me == null: return
	if yes: Sea.me.under[self] = [behind(0.8 * size), yaw, 2.2 * size]
	else: Sea.me.under.erase(self)

func step(dt: float) -> void:
	tick(dt); var w: Array = with.call() if with.is_valid() else []; _gone = _gone + dt if w.is_empty() else 0.0
	if here() and not _out and _gone > 2.5: wake()
	if not here():
		if w.is_empty(): return
		var s: Vector3 = w[0] + Basis(Vector3.UP, randf() * TAU) * Vector3(0, 0, 9.0); yaw = G.yaw_of(w[0] - s); deep = -1.2; vy = 0.0; lay(Vector3(s.x, Sea.at(s) - 1.2, s.z), G.fwd(yaw)); body.visible = true; leap_in = randf_range(1.5, 5.0); reset_physics_interpolation(); voice()
	var go: Vector3 = w[1] if not w.is_empty() else G.fwd(yaw) * 3.0; var slow := go.length() < 0.5; var to: Vector3
	if w.is_empty(): to = position + G.fwd(yaw) * 4.0
	elif slow: var a := _t * 0.42 * side + side; to = w[0] + Vector3(cos(a), 0, sin(a)) * (3.6 + ahead * 0.5)      # round and round the boat, until it goes on
	else: var f := go.normalized(); to = w[0] + f * (1.2 + ahead + 0.8 * sin(_t * 0.5 + side)) + Basis(Vector3.UP, PI / 2) * f * side * (2.6 + 0.4 * sin(_t * 0.31))
	var d := G.flat(to - position); var want := (go if not slow else Vector3.ZERO) + d.limit_length(3.0) * 1.1; want = want.limit_length(8.0); if _out: want = vel.normalized() * maxf(vel.length(), 3.4)
	if turn in ["wave"] and turn_t > 0.0 and not _out: want *= 0.25
	vel = vel.lerp(want, 1.0 - exp(-(2.0 if not _out else 0.6) * dt)); if vel.length() > 0.25: turn_to(G.yaw_of(vel), 4.0 if not _out else 0.5, dt)
	_act(dt)
	# up and down. Above the water it falls like everybody else; below, it goes where it likes
	var top := Sea.at(position); var was := deep; var lean := 0.0
	if deep > 0.0 or vy > 1.5: vy -= (9.8 if deep > 0.0 else 1.0) * dt; deep += vy * dt
	else: var goal := -0.34 + 0.30 * sin(_t * 0.9 + side) - 0.25 if turn != "wave" else -0.1; vy = vy + ((goal - deep) * 5.0 - vy * 3.2) * dt; deep += vy * dt; lean = 1.0
	if was <= 0.0 and deep > 0.0 and vy > 1.5:
		_out = true; Sea.splash(position, 0.9 * size, vel * 0.5)
		if randf() < 0.5: voice(-7.0)
	elif was > 0.0 and deep <= 0.0 and _out: _out = false; Sea.splash(position, 1.4 * size, vel * 0.6); vy *= 0.55
	var q := position + vel * dt; q.y = top + deep; swim_to(q); _shade(deep < -0.30)
	_pose(dt, lean)
func _act(dt: float) -> void:
	leap_in -= dt; if leap_in < 0.0 and turn == "": leap()
	if turn == "": return
	turn_t += dt; if turn_t < 0.0: return
	match turn:
		"hop": leap(1.05); turn = ""
		"lie":
			if turn_t > 4.0: turn = ""
		_:
			if turn_t > 3.2: turn = ""; voice()
func _pose(dt: float, lean: float) -> void:
	var beat := sin(_t * (5.0 + vel.length() * 0.9)) * lerpf(0.35, 1.0, lean); var up := turn == "wave" and turn_t > 0.0 and not _out; _roll = G.damp(_roll, PI if turn == "lie" and turn_t > 0.0 and not _out else 0.0, 3.0, dt); _look.x = G.damp(_look.x, 1.0 if up else 0.0, 3.5, dt)
	for i in parts.size():
		var n: Node3D = parts[i][0]; var at_ := behind(parts[i][1] * size); var f := (behind(maxf(0.0, parts[i][1] * size - 0.25)) - behind(parts[i][1] * size + 0.25)).normalized(); if f.length() < 0.5: f = G.fwd(yaw)
		at_.y += beat * 0.035 * i * i * 0.5; f = f.rotated(Basis(Vector3.UP, yaw).x, beat * 0.10 * i - (0.0 if i < 3 else 0.25 * cos(_t * (5.0 + vel.length() * 0.9))))
		if _look.x > 0.01: # it stands in the water and has a look at you
			f = f.slerp((Vector3.UP * 3.0 + G.fwd(yaw)).normalized(), _look.x).normalized(); at_ = at_.lerp(position + Vector3(0, 0.55 - deep * 0.6, 0) - f * parts[i][1] * size, _look.x)
		set_part(n, at_ , f, _roll)
	if _look.x > 0.5 and fmod(_t, 0.7) < dt: Sea.ring(position, 0.5)
	blink(0.0, dt)
