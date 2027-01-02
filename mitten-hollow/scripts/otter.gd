class_name Otter
extends Animal
## Sea otters, two by two. They live on their backs, hold paws so as not to lose each other, and use their bellies as a table.
## Their place: {"at": the middle of where they drift, "wide": how far they drift}. One of the two leads (mate.lead), the other lies beside it.

enum {Y, PITCH, ROLL, NECK, TURN, TILT, AL, AR, IL, IR, FEET, KICK, TAIL, SHUT, BEND}
const QUICK: Array[float] = [1.6, 1.3, 1.6, 2.2, 1.9, 1.8, 3.2, 3.2, 2.6, 2.6, 1.8, 2.6, 1.5, 2.5, 1.5]
## Height, nose up, rolled over | neck up, turned, tilted | arms up (left, right), arms in | feet up, kicking, tail, eyes shut, bent to a side
const POSE := {
	"rest": [0.00, 0.04, 0.0,  0.36, 0.0, 0.0,  0.26, 0.26, 1.0, 1.0,  0.75, 0.0, 0.1, 0.0, 0.0],
	"hold": [-0.01, 0.0, 0.0,  0.10, 0.0, 0.0,  0.45, 0.45, 0.9, 0.9,  0.55, 0.0, 0.0, 1.0, 0.0],
	"crack": [0.00, 0.10, 0.0,  0.62, 0.0, 0.0,  1.1, 1.1, 0.75, 0.75,  0.85, 0.0, 0.1, 0.0, 0.0],
	"eat":  [0.00, 0.08, 0.0,  0.70, 0.0, 0.1,  1.25, 1.25, 1.15, 1.15,  0.80, 0.0, 0.1, 0.35, 0.0],
	"rub":  [0.01, 0.05, 0.0,  0.45, 0.0, 0.0,  1.45, 1.45, 1.25, 1.25,  0.70, 0.0, 0.1, 0.8, 0.0],
	"wave": [0.02, 0.10, 0.0,  0.66, 0.0, 0.15,  0.28, 1.55, 0.9, -0.25,  0.75, 0.0, 0.1, 0.0, 0.0],
	"lie":  [0.00, 0.00, 0.0,  0.22, 0.0, 0.0,  1.25, 1.25, -0.9, -0.9,  0.45, 0.0, 0.0, 0.6, 0.0],
	"up":   [0.02, 0.12, 0.0,  0.72, 0.0, 0.0,  0.30, 0.30, 1.1, 1.1,  0.70, 0.0, 0.15, 0.0, 0.0],
	"stroke": [0.0, 0.05, 0.0,  0.45, 0.0, 0.25,  0.95, 0.95, 0.5, 0.5,  0.95, 0.0, 0.1, 0.9, 0.0]}
const COAT := Color("6e4d36"); const FACE := Color("c9ab84"); const DARK := Color("463026")

var mate: Otter; var lead := false; var home := Vector3.ZERO; var wide := 2.0; var side := 1.0; var pose := "rest"; var goal := Vector3.ZERO; var turn := ""; var turn_t := 0.0; var spin := 0.0; var _quick := PackedFloat32Array(QUICK)
var arms: Array[Node3D] = []; var feet: Array[Node3D] = []; var tail: Node3D; var shell: Node3D; var stone: MeshInstance3D; var _tap := 0.0; var _taps := 0; var _kick := 0.0; var _near := 0.0

static func pair(l: SeaLife, q: Dictionary) -> Array[Animal]:
	var a := Otter.new(); var b := Otter.new(); a.lead = true; a.side = -1.0; a.mate = b; b.mate = a; a.make(l, q); b.make(l, q); return [a, b]
func make(l: SeaLife, q: Dictionary) -> Animal:
	super.make(l, q); kind = "otter"; called = "the otter"; tall = 0.7; mid = 0.1; room = 0.20; near = 1.75; home = l.O + (q.at as Vector3); wide = q.get("wide", 2.0); _build(); wake(); return self
## It is built lying on its back: belly up, head at the -z end and looking down over its own feet.
func _build() -> void:
	var v := 0.022
	part(body, "otter_body", v, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(0, 0, -0.10), Vector3(0.140, 0.118, 0.215), COAT, 16).ball(Vector3(0, 0, 0.14), Vector3(0.148, 0.118, 0.225), COAT, 16).ball(Vector3(0, 0.030, -0.20), Vector3(0.116, 0.092, 0.110), COAT.lerp(FACE, 0.55), 12).ball(Vector3(0, 0.032, 0.02), Vector3(0.114, 0.092, 0.215), COAT.lightened(0.10), 12))
	head = joint(body, Vector3(0, 0.030, -0.315)); eyes = joint(head, Vector3(0, 0.052, 0.085))
	part(head, "otter_head", 0.020, func() -> MK:
		var face := Color(FACE, 0.0); var m := MK.new().of(MK.PLAIN).ball(Vector3(0, 0.030, 0.0), Vector3(0.108, 0.096, 0.100), face, 15).ball(Vector3(0, 0.030, -0.040), Vector3(0.104, 0.092, 0.080), Color(COAT.lerp(FACE, 0.35), 0.0), 13).ball(Vector3(-0.034, 0.008, 0.082), Vector3(0.042, 0.034, 0.034), Color(FACE.lightened(0.25), 0.0), 9).ball(Vector3(0.034, 0.008, 0.082), Vector3(0.042, 0.034, 0.034), Color(FACE.lightened(0.25), 0.0), 9)
		for s: float in [-1.0, 1.0]: m.ball(Vector3(s * 0.100, 0.066, -0.020), Vector3(0.022, 0.022, 0.014), DARK, 7)
		return m.of(MK.LEATHER).ball(Vector3(0, 0.028, 0.104), Vector3(0.020, 0.014, 0.014), Color("2a1f22"), 8))
	part(eyes, "otter_eyes", 0.007, func() -> MK:
		var m := MK.new()
		for s: float in [-1.0, 1.0]:
			m.of(MK.GLAZE).ball(Vector3(s * 0.052, 0, 0), Vector3(0.021, 0.023, 0.015), Color("1d1518"), 9).of(MK.PLAIN).ball(Vector3(s * 0.052 + 0.006, 0.009, 0.015), Vector3(0.0042, 0.0042, 0.0035), Color.WHITE, 5, 0.9)
			for i in 3: m.cyl(Vector3(s * 0.050, -0.046 - i * 0.008, 0.010), Vector3(s * (0.125 - i * 0.010), -0.040 - i * 0.022, 0.012), 0.0026, 0.0022, Color("fffaf0"), 4)
		return m, false)
	for s: float in [-1.0, 1.0]:
		var a := joint(body, Vector3(s * 0.112, 0.052, -0.135)); arms.append(a); part(a, "otter_arm", 0.020, func() -> MK: return MK.new().of(MK.FUR).cyl(Vector3.ZERO, Vector3(0, 0, 0.125), 0.036, 0.030, COAT, 9).ball(Vector3(0, 0, 0.140), Vector3(0.034, 0.030, 0.034), DARK, 9))
		var f := joint(body, Vector3(s * 0.070, 0.020, 0.315)); feet.append(f); part(f, "otter_foot", 0.020, func() -> MK: return MK.new().of(MK.FUR).cyl(Vector3(0, 0, -0.03), Vector3(0, 0, 0.060), 0.044, 0.032, COAT, 9).ball(Vector3(0, 0, 0.120), Vector3(0.050, 0.018, 0.075), DARK, 9))
	head.scale = Vector3.ONE * 1.14; tail = joint(body, Vector3(0, -0.015, 0.330)); part(tail, "otter_tail", v, func() -> MK: return MK.new().of(MK.FUR).tube([Vector3(0, 0, -0.03), Vector3(0, 0.0, 0.14), Vector3(0, 0.005, 0.30)], 0.046, COAT.darkened(0.06), 9, 0, 0, 0.020))
	shell = joint(body, Vector3(0, 0.130, -0.015)); part(shell, "otter_shell", 0.014, func() -> MK: return MK.new().of(MK.GLAZE).ball(Vector3.ZERO, Vector3(0.052, 0.022, 0.040), Color("4a5a78"), 9).ball(Vector3(0, 0.012, 0.004), Vector3(0.036, 0.014, 0.026), Color("e9dcc8"), 7)); shell.visible = false
	stone = part(arms[1], "otter_stone", 0.014, func() -> MK: return MK.new().of(MK.STONE).ball(Vector3(0, -0.006, 0.180), Vector3(0.036, 0.028, 0.032), Color("8d8a92"), 8)); stone.visible = false

func wake() -> void:
	act = "rest"; pose = "rest"; t = randf_range(4.0, 12.0); turn = ""; spin = 0.0; vel = Vector3.ZERO; shell.visible = false; stone.visible = false; _near = 0.0
	if lead: position = home; yaw = randf() * TAU; goal = home
	else: yaw = mate.yaw; position = _beside()
	position.y = Sea.at(position); reset_physics_interpolation()
func in_water() -> bool: return true
func can_pet(p: Player) -> bool: return spin <= 0.0 and G.flat(p.position - position).length() < near and p.position.y - position.y < 1.5
func voice(db := -8.0) -> void: say("otter", "peep_duckling", db, 1.15)
func doing() -> Array: return (["nap"] if pose == "hold" else []) + (["play"] if turn != "" or spin > 0.0 else []) + (["eat"] if pose in ["crack", "eat"] else []) + ["swim"]
func saw(p: Player, what: String) -> void:
	if turn != "" or pet > 0.0 or spin > 0.0: return
	pal = p; turn = what; turn_t = -randf_range(0.4, 1.0)
func startled(_p: Player) -> void: if pose == "hold": pose = "up"; t = 3.0
## Where the second of the two lies: at arm's length, the same way round, and a little askew.
func _beside() -> Vector3: var s := Basis(Vector3.UP, mate.yaw) * Vector3(0.40, 0, 0.03 * sin(_t * 0.4)); return mate.position + s

func step(dt: float) -> void:
	tick(dt); var show := pose; var p := G.nearest(position); var far := G.flat(p.position - position).length()
	if lead: _drift(p, far, dt)
	else: # never far from the other
		var d := G.flat(_beside() - position); vel = vel.lerp(d.limit_length(1.2) * 1.6 + mate.vel * 0.6, 1.0 - exp(-3.0 * dt)); turn_to(mate.yaw + 0.06 * sin(_t * 0.5), 1.6, dt)
	position += vel * dt; position.y = Sea.at(position)
	if spin > 0.0: # once round, to wash the table
		spin -= dt; show = "up"; if spin <= 0.0: Sea.ring(position, 0.4); V[ROLL] = 0.0; Q[ROLL] = 0.0
	elif turn != "":
		turn_t += dt; show = "up"
		if turn_t > 0.0: match turn:
			"wave":
				show = "wave"
				if turn_t > 3.0: turn = ""
			"lie":
				show = "lie"
				if turn_t > 6.0: turn = ""
			_: turn = ""; spin = 1.5; Sea.splash(position, 0.4); voice()
	elif pet > 0.0: show = "stroke"
	else:
		if t < 0.0: _next(far)
		if pose == "crack": _crack(dt)
		if pose == "hold" and mate.turn != "": pose = "up"; t = 4.0
	_bodywork(show, p, far, dt)
func _next(far: float) -> void:
	shell.visible = false; stone.visible = false; var r := randf(); t = randf_range(6.0, 13.0)
	if pose == "crack": pose = "eat"; t = 3.6; stone.visible = false; voice(-12.0); return
	if pose == "eat": spin = 1.5; pose = "rest"; Sea.ring(position, 0.6); return      # crumbs
	if r < 0.30: pose = "crack"; _taps = randi_range(7, 12); _tap = 1.0; t = 20.0; shell.visible = true; stone.visible = true
	elif r < 0.52: pose = "rub"; t = randf_range(4.0, 7.0)
	elif r < 0.78 and far > 3.0 and not mate.pose in ["crack", "eat"]: pose = "hold"; t = randf_range(12.0, 24.0); mate.pose = "hold"; mate.t = t + 1.0; mate.shell.visible = false; mate.stone.visible = false
	else: pose = "rest"
## Tock, tock, tock: the shell on its belly, and a stone in its paws.
func _crack(dt: float) -> void:
	_tap -= dt * 2.6
	if _tap < 0.0:
		_tap = 1.0; _taps -= 1; V[AL] = 0.0; V[AR] = 0.0; V[Y] -= 0.10; V[NECK] += 0.6; if G.far(position) < 26.0: G.sfx.play("clink", position, -19.0, 1.7); if _taps % 3 == 0: Sea.ring(position, 0.22)
		if _taps <= 0: t = -0.01; G.fx.emit(Fx.CLUMP, shell.global_position, Vector3(0.4, 1.6, 0.2), 0.6, 0.03, 9.0, 0.5, 0.0, Color("5b6b88"))
## They go where the water takes them, and come and have a look at somebody who sits still.
func _drift(p: Player, far: float, dt: float) -> void:
	_near = move_toward(_near, 1.0 if life.calm(p) > 3.0 and far < 11.0 else 0.0, dt * 0.25); var to := home + Vector3(sin(_t * 0.043), 0, cos(_t * 0.031)) * wide
	if _near > 0.5: var q := p.position + G.flat(home - p.position).normalized() * 0.9; to = _afloat(q)
	var d := G.flat(to - position); var sp := 0.10 if _near <= 0.5 else clampf(d.length() * 0.6, 0.0, 0.55)
	if d.length() > wide * 1.6 + 1.0 and _near <= 0.5: sp = 0.5
	_kick = G.damp(_kick, smoothstep(0.15, 0.45, sp), 2.0, dt); var go := d.normalized() * sp if d.length() > 0.25 else Vector3.ZERO
	if spin <= 0.0 and pet <= 0.0:
		vel = vel.lerp(go * (0.8 + 0.5 * sin(_ph_kick) * _kick), 1.0 - exp(-1.2 * dt))
		if sp > 0.2 and d.length() > 0.6: turn_to(G.yaw_of(d), 0.9, dt)
	else: vel = vel.lerp(Vector3.ZERO, 1.0 - exp(-2.0 * dt))
	_ph_kick += dt * 6.0; if Sea.depth(position) < 0.35 or Sea.land_at(position) < 0.45: vel = vel.lerp(G.flat(home - position).normalized() * 0.5, 1.0 - exp(-4.0 * dt))
var _ph_kick := 0.0
## The nearest spot to q that is water enough for two.
func _afloat(q: Vector3) -> Vector3:
	for i in 14: var a := q.lerp(home, i / 13.0); if Sea.depth(a) > 0.45 and Sea.land_at(a) > 0.85: return a
	return home

func _bodywork(show: String, p: Player, far: float, dt: float) -> void:
	var to := PackedFloat32Array(POSE[show]); var ride := Sea.lie(position, yaw, 0.9, 0.3); to[PITCH] += ride.x; to[ROLL] += ride.z * 0.7
	var you := far < 14.0 and not show in ["hold", "crack", "eat", "rub", "stroke"]
	if you: # the face looks down over the feet, so what is in front of an otter is behind its head
		var d := face_of(p) - position; var a := wrapf(G.yaw_of(d) - yaw - PI, -PI, PI); _look = _look.lerp(Vector2(clampf(a, -1.2, 1.2), clampf(1.0 - absf(a) * 0.35, 0.0, 1.0)), 1.0 - exp(-3.0 * dt)); to[TURN] += _look.x; to[NECK] += 0.12 * _look.y
	else: _look = _look.lerp(Vector2.ZERO, 1.0 - exp(-2.0 * dt))
	match show:
		"crack": var u := 1.0 - _tap; var lift := sin(minf(u * 1.25, 1.0) * PI); to[AL] += 0.55 * lift; to[AR] += 0.75 * lift
		"eat": to[NECK] += 0.10 * sin(_t * 11.0); to[AL] += 0.10 * sin(_t * 11.0); to[AR] += 0.10 * sin(_t * 11.0)
		"rub": to[AL] += 0.28 * sin(_t * 9.0); to[AR] += 0.28 * sin(_t * 9.0 + 2.6); to[TILT] += 0.16 * sin(_t * 4.5); to[IL] += 0.2 * cos(_t * 9.0); to[IR] += 0.2 * cos(_t * 9.0 + 2.6)
		"wave": to[AR] += 0.20 * sin(turn_t * 10.0); to[IR] += 0.45 * sin(turn_t * 10.0)
		"stroke": to[FEET] += 0.3 * sin(_t * 9.0); to[BEND] += 0.10 * sin(_t * 2.2)
		"hold": # a paw in a paw
			var inner := AR if side < 0.0 else AL; var i2 := IR if side < 0.0 else IL; to[inner] = 0.35; to[i2] = -1.35
	to[KICK] = _kick * sin(_ph_kick); to[TAIL] += 0.12 * sin(_t * 0.9) + 0.25 * _kick * sin(_ph_kick * 0.5); to[BEND] += 0.05 * sin(_t * 0.6); to[Y] += 0.008 * sin(_t * 1.4); bend(to, _quick, 0.60, dt)
	var q := Q; var roll := q[ROLL] + (TAU * smoothstep(0.0, 1.0, 1.0 - spin / 1.5) if spin > 0.0 else 0.0); body.position = Vector3(0, 0.005 + q[Y], 0); body.rotation = Vector3(q[PITCH], yaw, roll)
	# seen from its belly the head bends up towards the feet
	head.rotation = Vector3(minf(q[NECK] * 1.4 - 1.0, 0.15), q[TURN], q[TILT]); head.position.y = 0.056 + 0.070 * q[NECK]
	arms[0].rotation = Vector3(-q[AL], q[IL] * 0.62, 0); arms[1].rotation = Vector3(-q[AR], -q[IR] * 0.62, 0)
	for i in 2: feet[i].rotation = Vector3(-q[FEET] * 0.8 + q[KICK] * 0.45 * (1.0 if i else -1.0), (-0.16 if i == 0 else 0.16), 0)
	tail.rotation = Vector3(-q[TAIL] * 0.4, q[BEND] * 2.0, 0); blink(clampf(q[SHUT], 0.0, 1.0), dt)
