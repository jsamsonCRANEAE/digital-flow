class_name Seal
extends Animal
## Harbour seals. On land a seal is a cushion with opinions: it lies like a banana, scratches its belly, and moves by throwing its front half forward and
## letting the rest catch up. In the water it is somebody else altogether. Wave, hop or lie down, and it thinks about that for a moment and does the same.
## Its place: {"at": where it lies, "yaw": which way, "sea": where it slides in, "wide": how far round there it swims, "tone": 0 grey, 1 brown, 2 a pup}

enum {Y, PITCH, ROLL, CHEST, NECK, NOD, TURN, TILT, REAR, TAIL, FL, FR, SL, SR, FAN, FLAT, SHUT, SWAY}
const QUICK: Array[float] = [3.0, 1.6, 1.5, 2.4, 2.1, 2.6, 1.7, 1.8, 2.2, 1.9, 2.8, 2.8, 2.4, 2.4, 2.0, 4.0, 2.5, 1.8]
## How it lies, sits and hangs: the height of its middle over where it lies, nose up, rolled over | chest, neck, chin | turn, tilt | back end, tail up | flippers out (left,
## right), flippers back | toes spread, squashed, eyes shut, bent to a side
const POSE := {
	"flat":   [0.00, 0.00, 0.00,  0.02, -0.10, -0.12, 0.0, 0.0, 0.00, 0.06,  0.25, 0.25, 0.75, 0.75,  0.0, 0.05, 1.0, 0.10],
	"banana": [0.00, 0.00, 0.00,  0.20,  0.42,  0.02, 0.0, 0.0, 0.26, 0.56,  0.30, 0.30, 0.55, 0.55,  0.7, 0.00, 0.45, 0.0],
	"up":     [0.02, 0.00, 0.00,  0.34,  0.46, -0.12, 0.0, 0.0, 0.06, 0.16,  0.55, 0.55, 0.05, 0.05,  0.2, -0.02, 0.0, 0.0],
	"side":   [0.00, 0.00, 1.12,  0.06,  0.10,  0.10, 0.0, -0.45, 0.10, 0.34,  0.35, 1.05, 0.35, 0.20,  0.9, 0.02, 0.25, -0.16],
	"wave":   [0.00, 0.05, 0.72,  0.14,  0.34,  0.02, 0.0, -0.35, 0.14, 0.40,  0.40, 1.35, 0.20, -0.20,  0.9, 0.0, 0.0, -0.10],
	"back":   [0.01, 0.00, 2.95,  -0.05, -0.16, 0.10, 0.0, 0.0, -0.10, -0.20,  1.10, 1.10, 0.10, 0.10,  1.0, 0.06, 0.55, 0.12],
	"swim":   [-0.24, 0.02, 0.00,  0.10,  0.24, 0.04, 0.0, 0.0, 0.00, -0.05,  0.15, 0.15, 1.15, 1.15,  0.3, 0.0, 0.0, 0.0],
	"dive":   [-1.15, -0.10, 0.00,  0.0,  0.0, 0.0, 0.0, 0.0, 0.00, 0.0,  0.12, 0.12, 1.25, 1.25,  0.3, 0.0, 0.0, 0.0],
	"peek":   [-0.45, 1.22, 0.00,  0.06, -0.52, -0.52, 0.0, 0.0, 0.00, 0.0,  0.50, 0.50, 0.30, 0.30,  0.5, 0.0, 0.0, 0.0],
	"jump":   [-0.20, 1.15, 0.00,  0.10, -0.40, -0.40, 0.0, 0.0, -0.05, -0.1,  1.20, 1.20, 0.00, 0.00,  0.9, 0.0, 0.0, 0.0],
	"clap":   [-0.38, 1.15, 0.00,  0.10, -0.46, -0.50, 0.0, 0.0, 0.00, 0.0,  0.95, 0.95, -0.40, -0.40,  0.9, 0.0, 0.2, 0.0],
	"float":  [-0.12, 0.10, 3.05,  0.05, -0.30, -0.10, 0.0, 0.0, 0.10, -0.25,  1.05, 1.05, 0.10, 0.10,  1.0, 0.0, 0.45, 0.0],
	"stroke": [0.00, 0.00, 0.22,  0.16,  0.40, 0.10, 0.0, 0.25, 0.10, 0.30,  0.35, 0.60, 0.40, 0.20,  0.8, 0.03, 0.9, -0.08]}
const LAZY := ["banana", "flat", "side", "banana", "up", "back"]
const TONES := [[Color("98a2ae"), Color("5c6878"), Color("d9d8d2")], [Color("a48d74"), Color("69563f"), Color("dccdb4")], [Color("f0e9dc"), Color("d9cdb8"), Color("fbf7ee")]]

var bed := Vector3.ZERO; var bed_yaw := 0.0; var way := Vector3.ZERO; var wide := 5.0; var size := 1.0; var pose := "banana"; var wet := 0.0; var away := 0.0
var chest: Node3D; var neck: Node3D; var belly: Node3D; var rear: Node3D; var tail: Node3D; var flip: Array[Node3D] = []; var toes: Array[Node3D] = []
var goal := Vector3.ZERO; var turn := ""; var turn_t := 0.0; var _ph := 0.0; var _vy := 0.0; var _quick := PackedFloat32Array(QUICK); var _mat: ShaderMaterial; var _hops := 0; var _ripple := 0.0; var _home := false; var _shy := 0.0

func make(l: SeaLife, q: Dictionary) -> Animal:
	super.make(l, q); kind = "seal"; var tone: int = q.get("tone", 0); size = q.get("size", 0.72 if tone == 2 else 1.0); called = "the seal" if tone != 2 else "the seal pup"; tall = 0.85 * size; mid = 0.30; room = 0.62 * size; near = 1.55
	bed = l.O + (q.at as Vector3); bed.y = G.world.ground(bed.x, bed.z); bed_yaw = q.get("yaw", 0.0); way = l.O + (q.sea as Vector3); way.y = 0.0; wide = q.get("wide", 5.0); _build(tone); wake(); return self
func _build(tone: int) -> void:
	var c: Color = TONES[tone][0]; var spot: Color = TONES[tone][1]; var pale: Color = TONES[tone][2]; var v := 0.025; var k := "seal%d_" % tone; body.scale = Vector3.ONE * size
	_mat = G.lined(1.0)
	# dark freckles on the back, dabbed on the round shape before it becomes cubes
	var dab := func(m: MK, mid_: Vector3, r: Vector3, n: int, seed_: int) -> void:
		for i in n: var a := fmod((i + seed_) * 2.39996, TAU); var u := 0.02 + 0.95 * fmod((i * 7 + seed_) * 0.618, 1.0); var d := Vector3(cos(a) * sqrt(1.0 - u * u), u, sin(a) * sqrt(1.0 - u * u)); m.ball(mid_ + d * r * 0.985, Vector3.ONE * (0.017 + 0.012 * fmod(i * 0.37, 1.0)), spot, 6)
	chest = joint(body, Vector3(0, 0, -0.02)); neck = joint(chest, Vector3(0, 0.02, -0.26)); head = joint(neck, Vector3(0, 0.055, -0.14)); belly = joint(body, Vector3(0, 0, 0.0)); rear = joint(belly, Vector3(0, -0.015, 0.26)); tail = joint(rear, Vector3(0, -0.02, 0.27)); eyes = joint(head, Vector3(0, 0.030, -0.085))
	part(chest, k + "chest", v, func() -> MK: var m := MK.new().of(MK.FUR).ball(Vector3(0, 0, -0.09), Vector3(0.190, 0.180, 0.255), c, 18).ball(Vector3(0, -0.045, -0.11), Vector3(0.155, 0.140, 0.215), pale, 14); dab.call(m, Vector3(0, 0, -0.09), Vector3(0.190, 0.180, 0.255), 16, 1); return m)
	part(belly, k + "belly", v, func() -> MK: var m := MK.new().of(MK.FUR).ball(Vector3(0, 0, 0.10), Vector3(0.205, 0.188, 0.265), c, 18).ball(Vector3(0, -0.045, 0.09), Vector3(0.168, 0.148, 0.225), pale, 14); dab.call(m, Vector3(0, 0, 0.10), Vector3(0.205, 0.188, 0.265), 18, 5); return m)
	part(rear, k + "rear", v, func() -> MK: var m := MK.new().of(MK.FUR).ball(Vector3(0, 0, 0.07), Vector3(0.152, 0.140, 0.235), c, 15).ball(Vector3(0, -0.035, 0.06), Vector3(0.122, 0.108, 0.195), pale, 12); dab.call(m, Vector3(0, 0, 0.07), Vector3(0.152, 0.140, 0.235), 11, 9); return m)
	part(tail, k + "tail", v, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(0, 0, 0.02), Vector3(0.082, 0.072, 0.115), c, 11).ball(Vector3(0, 0.012, 0.12), Vector3(0.024, 0.016, 0.040), spot, 7))
	part(neck, k + "neck", v, func() -> MK: var m := MK.new().of(MK.FUR).ball(Vector3(0, 0.010, -0.035), Vector3(0.140, 0.138, 0.165), c, 15).ball(Vector3(0, -0.035, -0.055), Vector3(0.112, 0.105, 0.135), pale, 12); dab.call(m, Vector3(0, 0.010, -0.035), Vector3(0.140, 0.138, 0.165), 7, 3); return m)
	part(head, k + "head", 0.021, func() -> MK:
		var m := MK.new().of(MK.FUR).ball(Vector3(0, 0.012, -0.030), Vector3(0.118, 0.108, 0.118), c, 16).ball(Vector3(0, -0.028, -0.055), Vector3(0.092, 0.070, 0.090), pale, 12); dab.call(m, Vector3(0, 0.012, -0.030), Vector3(0.118, 0.108, 0.118), 5, 11)
		m.ball(Vector3(-0.030, -0.026, -0.138), Vector3(0.037, 0.031, 0.034), pale, 9).ball(Vector3(0.030, -0.026, -0.138), Vector3(0.037, 0.031, 0.034), pale, 9).ball(Vector3(0, 0.000, -0.132), Vector3(0.036, 0.022, 0.032), c, 8)
		for s: float in [-1.0, 1.0]: m.ball(Vector3(s * 0.108, 0.018, 0.012), Vector3(0.012, 0.012, 0.012), spot, 5)      # no ears, only a little hole on each side
		return m.of(MK.LEATHER).ball(Vector3(0, 0.002, -0.166), Vector3(0.020, 0.013, 0.012), Color("2b2430"), 7))
	part(eyes, k + "eyes", 0.0095, func() -> MK:
		var m := MK.new()
		for s: float in [-1.0, 1.0]:
			m.of(MK.GLAZE).ball(Vector3(s * 0.062, 0, -0.008), Vector3(0.031, 0.034, 0.024), Color("1c1620"), 12).of(MK.PLAIN).ball(Vector3(s * 0.056 + 0.012, 0.014, -0.028), Vector3(0.009, 0.010, 0.007), Color.WHITE, 6, 0.9).ball(Vector3(s * 0.066 - 0.006, -0.012, -0.029), Vector3(0.005, 0.005, 0.004), Color("b9c4d6"), 5, 0.4)
		return m, false)
	part(head, k + "beard", 0.0085, func() -> MK:
		var m := MK.new()
		for s: float in [-1.0, 1.0]:
			for i in 4: m.cyl(Vector3(s * 0.050, -0.018 - i * 0.008, -0.150), Vector3(s * (0.135 - i * 0.008), -0.012 - i * 0.022, -0.165 + 0.02 * i), 0.0036, 0.0030, Color("f4efe4"), 4)
		return m, false)
	for s: float in [-1.0, 1.0]:
		var f := joint(chest, Vector3(s * 0.150, -0.075, -0.13)); flip.append(f)
		part(f, k + "flip%d" % int(s), 0.020, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(s * 0.075, 0, 0.010), Vector3(0.095, 0.021, 0.050), c.lerp(spot, 0.45), 10).ball(Vector3(s * 0.145, 0, 0.018), Vector3(0.050, 0.016, 0.046), spot, 9))
		var e := joint(tail, Vector3(s * 0.035, 0, 0.09)); toes.append(e)
		part(e, k + "toe%d" % int(s), 0.020, func() -> MK:
			var m := MK.new().of(MK.FUR).ball(Vector3(0, 0, 0.060), Vector3(0.036, 0.024, 0.075), c.lerp(spot, 0.4), 9)
			for i in 3: m.ball(Vector3(s * (i - 0.7) * 0.026, 0, 0.140 - absf(i - 1.0) * 0.012), Vector3(0.016, 0.014, 0.048), spot, 6)
			return m)
	for n: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false): n.material_override = _mat      # its own coat: wet or dry

func wake() -> void:
	act = "rest"; pose = LAZY.pick_random(); t = randf_range(6.0, 20.0); position = bed; yaw = bed_yaw + randf_range(-0.25, 0.25); vel = Vector3.ZERO; high = 0.0; wet = 0.0; turn = ""; _hops = 0; _shadow(false); reset_physics_interpolation()
func in_water() -> bool: return act in ["swim", "peek", "show"] and high == 0.0 and position.y < 0.6 and Sea.depth(position) > 0.25
func can_pet(p: Player) -> bool: return act == "rest" and G.flat(p.position - position).length() < near and absf(p.position.y - position.y) < 1.0
func doing() -> Array:
	var o := []; if _vy != 0.0: o.append("air")
	if act == "swim": o.append("swim")
	if turn != "": o.append("play")
	if pose in ["flat", "banana"] and act == "rest": o.append("nap")
	return o
func voice(db := -6.0) -> void: say("seal", "snort", db, 0.62 / size)

# ---------------------------------------------------------------- it has seen you
func saw(p: Player, what: String) -> void:
	if turn != "" or pet > 0.0 or act in ["go", "slide", "climb"]: return
	pal = p; turn = what; turn_t = -randf_range(0.45, 0.95); _hops = 0      # first it has to think about it
	if act == "swim": act = "peek"; t = 6.0
func startled(p: Player) -> void:
	if act != "rest" or pet > 0.0 or _shy > 0.0: return
	pal = p; _shy = 9.0; pose = "up"; t = 0.6; away = 1.0; voice(-4.0)
func _play(dt: float) -> String:
	turn_t += dt; var sea := in_water(); if turn_t < 0.0: return "peek" if sea else "up"
	match turn:
		"wave":
			if turn_t > 3.4: turn = ""
			return "clap" if sea else "wave"
		"lie":
			if turn_t > 6.5: turn = ""
			return "float" if sea else "back"
		_: # three hops. In the water one good one
			if _vy == 0.0 and high <= 0.0:
				if _hops >= (1 if sea else 3) or turn_t > 5.0: turn = ""; return "peek" if sea else "up"
				_hops += 1; _vy = 3.3 if sea else 1.55 - 0.15 * _hops; high = 0.001; V[FLAT] -= 2.5
				if sea: Sea.splash(position, 0.7)
			return "jump" if sea else "up"
	return "peek" if sea else "up"

# ---------------------------------------------------------------- every step
func step(dt: float) -> void:
	tick(dt); _shy = maxf(0.0, _shy - dt); wet = maxf(0.0, wet - dt / 45.0) if not in_water() else 1.0; var show := pose
	if high > 0.0 or _vy != 0.0: # thrown itself into the air; it does not stay there long
		_vy -= 9.8 * dt; high = maxf(0.0, high + _vy * dt)
		if high <= 0.0:
			_vy = 0.0; V[FLAT] += 3.2; V[CHEST] -= 1.5
			if act == "peek": Sea.splash(position, 1.0)
			else: G.sfx.play("hit%d" % (randi() % 3), position, -16.0, 0.6); G.fx.kick(position + G.fwd(yaw) * 0.2, Vector3.UP * 0.5, 2, 0.10)
	if turn != "" and act in ["rest", "peek"]: show = _play(dt); _face(3.0, dt)
	elif pet > 0.0: show = "stroke"; away = 0.0
	else: match act:
		"rest":
			var p := G.nearest(position); var far := p.position.distance_to(position)
			if t < 0.0: _next(p, far)
			if away > 0.0:
				show = "up"; away -= dt
				if away <= 0.0: _leave()
			elif far < 5.5 and pose in ["flat", "banana", "side"] and p.vel.length() > 0.5 and fmod(_t, 9.0) < 5.0: show = "up"      # who is that?
			if far > 1.2 and absf(wrapf(yaw - bed_yaw, -PI, PI)) > 0.5: turn_to(bed_yaw, 0.6, dt)
		"go": _wriggle(dt); show = "up"
		"slide": _slide(dt); show = "swim"
		"swim": show = _swim(dt)
		"peek":
			_face(1.6, dt); _float(dt); show = "peek"; vel = vel.lerp(Vector3.ZERO, 1.0 - exp(-2.0 * dt))
			if t < 0.0: act = "swim"; t = maxf(_back, 3.0); _aim(); Sea.ring(position, 0.5)
		"climb": _wriggle(dt); show = "up"
	if act in ["swim", "peek"]: _float(dt)
	position += vel * dt; _bodywork(show, dt)
func _next(p: Player, far: float) -> void:
	t = randf_range(7.0, 20.0); var was := pose
	if randf() < 0.30 and life.slip_free(self) and far > 1.8: _leave(); return
	if far < 12.0 and randf() < 0.35: voice(-10.0)
	while pose == was: pose = LAZY.pick_random()
func _leave() -> void:
	if not life.slip_free(self): away = 0.8; return
	act = "go"; away = 0.0; pose = "up"; t = 30.0; _home = false; voice(-6.0)
func _face(k: float, dt: float) -> void: if pal and is_instance_valid(pal): turn_to(G.yaw_of(pal.position - position), k * (0.35 if not in_water() else 1.0), dt)
## Front half forward, and the rest catches up. It gets on in jerks, not in a line.
func _wriggle(dt: float) -> void:
	var to := (bed if act == "climb" else way) - position; var flat := G.flat(to); var deep := Sea.depth(position); turn_to(G.yaw_of(flat), 2.2, dt); _ph += dt * 1.55
	var push := pow(maxf(0.0, sin(_ph * TAU)), 1.5); var sp := 1.9 * size * push * clampf(flat.length() * 1.5, 0.3, 1.0); vel = vel.lerp(G.fwd(yaw) * sp, 1.0 - exp(-12.0 * dt)); _on(dt)
	if fposmod(_ph, 1.0) < fposmod(_ph - dt * 1.55, 1.0): # chest down
		V[FLAT] += 1.6; if G.far(position) < 16.0: G.sfx.play("step%d" % (randi() % 5), position, -11.0, 0.55); G.fx.kick(position + G.fwd(yaw) * 0.3 * size, vel * 0.2, 1, 0.08); G.trails.dab(position, 0.17 * size, 0.35)
	if act == "go":
		if deep > 0.02 or t < 28.6 and slope() < -0.10: act = "slide"; vel = G.fwd(yaw) * 1.3
		elif t < 0.0: wake()
	elif flat.length() < 0.16: act = "rest"; pose = "flat"; t = randf_range(8.0, 18.0); vel = Vector3.ZERO; voice(-9.0)
	elif t < -30.0: wake()
## On its belly, head first. This is the best part of the day.
func _slide(dt: float) -> void:
	vel = vel.lerp(G.fwd(G.yaw_of(way - position) if G.flat(way - position).length() > 0.5 else yaw) * 3.4, 1.0 - exp(-1.6 * dt)); turn_to(G.yaw_of(vel), 5.0, dt); var deep := Sea.depth(position)
	if deep < 0.15: _on(dt)
	elif deep > 0.25: Sea.splash(position + G.fwd(yaw) * 0.3, 1.1 * size, vel); act = "swim"; wet = 1.0; t = randf_range(25.0, 60.0); pose = "swim"; _home = false; _aim(); Q[Y] = maxf(Q[Y], -0.3)
func _aim() -> void: # somewhere near, where it is deep enough
	for i in 12:
		var a := randf() * TAU; goal = way + Vector3(cos(a), 0, sin(a)) * randf_range(0.2, 1.0) * wide; if Sea.depth(goal) > 0.9 and Sea.land_at(goal) > 0.9 and life.clear(self, goal): return
	goal = way
## Under water it is a long dark shape; now and then the back shows; then a head looks out, and at you.
func _swim(dt: float) -> String:
	var d := G.flat(goal - position); var below := fmod(_t, 9.0) < 5.0 and not _home; turn_to(G.yaw_of(d), 2.4, dt); vel = vel.lerp(G.fwd(yaw) * (1.9 if d.length() > 0.8 else 0.7), 1.0 - exp(-2.2 * dt))
	_ripple -= dt; if _ripple < 0.0 and not below: _ripple = 0.55; Sea.ring(position - G.fwd(yaw) * 0.3, 0.35)
	if _home:
		if Sea.depth(position) < 0.30: act = "climb"; t = 0.0; vel *= 0.3; Sea.ring(position, 0.8); voice(-8.0)
		goal = bed if d.length() < 0.8 or G.flat(way - position).length() < 1.0 or goal == bed else way
	elif d.length() < 0.7 or t < 0.0:
		if t < 0.0 and life.slip_free(self): _home = true; goal = way
		elif randf() < 0.55 and G.far(position) < 30.0:
			act = "peek"; away = 0.0; pal = G.nearest(position); _back = t; t = randf_range(5.0, 11.0); Sea.ring(position, 0.7)
			if randf() < 0.4: voice(-12.0)
		else: _aim()
	return "dive" if below else "swim"
var _back := 0.0
## On the ground, or where that is under water, borne by the water.
func _on(dt: float) -> void: position.y = G.damp(position.y, maxf(G.world.ground(position.x, position.z), Sea.at(position) - 0.12) if Sea.me else G.world.ground(position.x, position.z), 20.0, dt)
func _float(dt: float) -> void: position.y = G.damp(position.y, Sea.at(position), 14.0, dt)
func _shadow(yes: bool) -> void:
	if Sea.me == null: return
	if yes: Sea.me.under[self] = [position, yaw, 1.5 * size]
	else: Sea.me.under.erase(self)

# ---------------------------------------------------------------- how it moves
func _bodywork(show: String, dt: float) -> void:
	var to := PackedFloat32Array(POSE[show]); var land := not act in ["swim", "peek"]; var go := vel.length(); to[Y] += high
	if land: to[PITCH] += slope() * (0.0 if show in ["peek", "clap"] else 1.0)
	if show in ["up", "peek", "stroke", "wave", "clap", "jump"]: # round eyes, and they are on you
		var p := pal if (pet > 0.0 or turn != "") and pal and is_instance_valid(pal) else G.nearest(position); _look = _look.lerp(look_at_(face_of(p), 1.0) if p.position.distance_to(position) < 16.0 else Vector2(0.5 * sin(_t * 0.5), 0.0), 1.0 - exp(-4.0 * dt)); to[TURN] += _look.x; to[NOD] += _look.y * 0.5
		if show == "up" or show == "peek": to[TILT] += 0.28 * sin(_t * 0.7) * smoothstep(0.5, 1.0, sin(_t * 0.31))
	else: _look = _look.lerp(Vector2.ZERO, 1.0 - exp(-2.0 * dt))
	match show:
		"wave": to[FR] += 0.42 * sin(turn_t * 9.0); to[TILT] += 0.1 * sin(turn_t * 4.5)
		"clap": to[FL] += 0.5 * sin(turn_t * 10.0); to[FR] += 0.5 * sin(turn_t * 10.0); if sin(turn_t * 10.0) < 0.0 and sin((turn_t - dt) * 10.0) >= 0.0: Sea.ring(position, 0.5); G.sfx.play("hit%d" % (randi() % 3), position, -18.0, 1.6)
		"side": to[FR] += 0.30 * sin(_t * 11.0) * smoothstep(0.2, 0.6, sin(_t * 0.9)); to[SR] += 0.2 * sin(_t * 11.0) * smoothstep(0.2, 0.6, sin(_t * 0.9))      # an itch
		"back", "float": to[FL] += 0.35 * sin(_t * 3.2); to[FR] += 0.35 * sin(_t * 3.2); to[SWAY] += 0.10 * sin(_t * 1.6)
		"banana": to[TAIL] += 0.10 * sin(_t * 1.1); to[FAN] += 0.3 * sin(_t * 0.8)
		"stroke": to[TILT] += 0.10 * sin(_t * 3.0); to[FR] += 0.22 * sin(_t * 5.0)
		"swim", "dive": var w := sin(_t * (4.0 + go * 1.6)); to[SWAY] += 0.30 * w * clampf(go, 0.3, 1.2); to[Y] += 0.03 * sin(_t * 1.9)
	if act in ["go", "climb"]: # a wave that runs from the chest to the tail
		var u := _ph * TAU; to[CHEST] += 0.30 * sin(u - 0.5); to[NECK] -= 0.20 * sin(u - 0.5); to[Y] += 0.045 * maxf(0.0, sin(u)); to[REAR] += 0.30 * sin(u - 2.2); to[TAIL] += 0.35 * sin(u - 3.0); to[SL] = 0.5 * sin(u) + 0.3; to[SR] = to[SL]
	to[FLAT] += 0.018 * sin(_t * (1.5 if show != "stroke" else 2.2)); bend(to, _quick, 0.52 if land else 0.75, dt)
	var q := Q; body.position = Vector3(0, 0.185 * size + q[Y] * (size if q[Y] < 0.0 else 1.0), 0); body.rotation = Vector3(q[PITCH], yaw, q[ROLL]); body.scale = Vector3(1.0 + 0.5 * q[FLAT], 1.0 - q[FLAT], 1.0 + 0.3 * q[FLAT]) * size
	chest.rotation = Vector3(q[CHEST], q[SWAY] * 0.5, 0); neck.rotation = Vector3(q[NECK], q[TURN] * 0.55 + q[SWAY] * 0.4, q[TILT] * 0.4); head.rotation = Vector3(q[NOD], q[TURN] * 0.55, q[TILT] * 0.6)
	belly.rotation = Vector3(-q[REAR] * 0.45, -q[SWAY] * 0.5, 0); rear.rotation = Vector3(-q[REAR] * 0.7, -q[SWAY] * 1.1, 0); tail.rotation = Vector3(-q[TAIL], -q[SWAY] * 1.5, 0)
	flip[0].rotation = Vector3(0, q[SL], 0.6 - q[FL]); flip[1].rotation = Vector3(0, -q[SR], q[FR] - 0.6)
	for i in 2: toes[i].rotation = Vector3(0, (0.12 + 0.38 * q[FAN]) * (1.0 if i else -1.0), 0)
	blink(clampf(q[SHUT], 0.0, 1.0), dt); _mat.set_shader_parameter("tint", Color(1, 1, 1).lerp(Color(0.66, 0.70, 0.78), wet)); _shadow(act == "swim" and q[Y] < -0.5)
