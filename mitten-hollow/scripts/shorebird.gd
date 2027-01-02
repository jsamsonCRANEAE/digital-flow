class_name Shorebird
extends Animal
## Puffins and gulls. Both stand about on things and fly a little way to stand about on something else.
## A puffin whirrs, lands with its feet first and sometimes its beak, and is curious about everybody. A gull steals nothing. It only looks as if it might,
## and if you look back, it was never interested.
## Their place: {"perch": [[where, which way], ...], "n": how many of them}. There have to be more perches than birds.

enum {Y, PITCH, ROLL, NECK, TURN, TILT, OPEN, LL, LR, TAIL, BEAK, FLAT, OUT}
const QUICK: Array[float] = [3.0, 2.6, 2.2, 3.4, 3.2, 3.0, 3.0, 4.0, 4.0, 2.4, 6.0, 4.0, 3.0]
## Height, leaning back, leaning over | neck up, turned, tilted | wings open, legs (left, right) | tail up, beak open, squashed, neck stretched
const PUFFIN := {
	"stand": [0.0, 0.00, 0.0,  0.00, 0.0, 0.0,  0.00, 0.0, 0.0,  0.0, 0.0, 0.0, 0.0],
	"walk":  [0.0, -0.16, 0.0,  0.12, 0.0, 0.0,  0.03, 0.0, 0.0,  0.0, 0.0, 0.0, 0.3],
	"bow":   [-0.01, -0.55, 0.0,  0.10, 0.0, 0.0,  0.10, 0.1, 0.1,  0.2, 0.0, 0.0, 0.2],
	"preen": [0.0, 0.05, 0.0,  -0.55, 2.2, 0.3,  0.20, 0.0, 0.0,  0.0, 0.2, 0.0, 0.2],
	"flap":  [0.02, 0.20, 0.0,  0.10, 0.0, 0.0,  0.92, 0.0, 0.0,  -0.1, 0.0, 0.0, 0.3],
	"nap":   [-0.035, 0.05, 0.0,  -0.50, 2.5, 0.0,  0.00, 0.0, 0.0,  0.0, 0.0, 0.10, -0.6],
	"stroke": [-0.01, 0.04, 0.0,  0.20, 0.0, 0.28,  0.05, 0.0, 0.0,  0.1, 0.1, 0.03, 0.2],
	"fly":   [0.0, -1.22, 0.0,  1.05, 0.0, 0.0,  1.00, 2.3, 2.3,  0.0, 0.0, 0.0, 0.0],
	"land":  [0.0, -0.25, 0.0,  0.20, 0.0, 0.0,  1.00, -0.9, -0.9,  -0.3, 0.1, 0.0, 0.0],
	"lie":   [-0.075, -1.15, 0.0,  0.85, 0.0, 0.3,  0.85, 1.9, 1.9,  0.1, 0.0, 0.05, 0.0]}
const GULL := {
	"stand": [0.0, 0.10, 0.0,  0.00, 0.0, 0.0,  0.00, 0.0, 0.0,  0.0, 0.0, 0.0, 0.0],
	"walk":  [0.0, 0.00, 0.0,  -0.10, 0.0, 0.0,  0.00, 0.0, 0.0,  0.0, 0.0, 0.0, 0.3],
	"lean":  [-0.03, -0.22, 0.0,  0.02, 0.0, 0.0,  0.04, 0.2, 0.2,  0.1, 0.0, 0.0, 1.0],
	"call1": [-0.01, -0.30, 0.0,  -0.75, 0.0, 0.0,  0.10, 0.2, 0.2,  0.2, 0.5, 0.0, 0.6],
	"call2": [0.01, 0.28, 0.0,  0.95, 0.0, 0.0,  0.14, 0.0, 0.0,  -0.1, 1.0, 0.0, 1.0],
	"preen": [0.0, 0.08, 0.0,  -0.45, 2.3, 0.2,  0.16, 0.0, 0.0,  0.0, 0.2, 0.0, 0.2],
	"nap":   [-0.06, 0.05, 0.0,  -0.30, 2.7, 0.0,  0.00, 0.0, 0.0,  0.0, 0.0, 0.08, -0.7],
	"flap":  [0.03, 0.25, 0.0,  0.10, 0.0, 0.0,  0.95, 0.0, 0.0,  -0.2, 0.3, 0.0, 0.4],
	"stroke": [-0.02, 0.04, 0.0,  0.05, 0.0, 0.3,  0.03, 0.0, 0.0,  0.0, 0.0, 0.03, -0.2],
	"fly":   [0.0, -0.04, 0.0,  0.00, 0.0, 0.0,  1.00, 1.5, 1.5,  0.0, 0.0, 0.0, 0.5],
	"land":  [0.0, 0.60, 0.0,  -0.45, 0.0, 0.0,  1.00, -0.5, -0.5,  -0.6, 0.0, 0.0, 0.2],
	"lie":   [-0.10, 0.02, 0.0,  0.10, 0.0, 0.5,  0.35, 0.0, 0.0,  0.1, 0.0, 0.05, 0.3]}

var gull := false; var perches: Array = []; var at := 0; var pose := "stand"; var P := PUFFIN; var turn := ""; var turn_t := 0.0; var goal := Vector3.ZERO; var air := {}; var _ph := 0.0; var _beat := 0.0; var _quick := PackedFloat32Array(QUICK); var _hops := 0; var _vy := 0.0; var _caught := 0.0; var _shy := 0.0
var neck: Node3D; var jaw: Node3D; var tail: Node3D; var wings: Array[Node3D] = []; var tips: Array[Node3D] = []; var legs: Array[Node3D] = []

static func flock(l: SeaLife, q: Dictionary, is_gull: bool) -> Array[Animal]:
	var o: Array[Animal] = []; var spots: Array = (q.perch as Array).map(func(p: Array) -> Array: return [l.O + (p[0] as Vector3), float(p[1]) if p.size() > 1 else 0.0, null])
	for i in mini(int(q.get("n", 3)), spots.size() - 1): var b := Shorebird.new(); b.gull = is_gull; b.perches = spots; b.at = i; o.append(b.make(l, q))
	return o
func make(l: SeaLife, q: Dictionary) -> Animal:
	super.make(l, q); kind = "gull" if gull else "puffin"; called = "the " + kind; P = GULL if gull else PUFFIN; tall = 0.5 if gull else 0.38; mid = 0.30 if gull else 0.20; room = 0.26; near = 1.35; sees = 60.0 if gull else 42.0
	if gull: _gull()
	else: _puffin()
	wake(); return self
func _puffin() -> void:
	var v := 0.02; var dark := Color("2e3040"); var white := Color("fbf7f0"); var red := Color("f07a2c")
	part(body, "puffin_body", v, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(0, 0.015, 0.020), Vector3(0.098, 0.128, 0.098), dark, 15).ball(Vector3(0, -0.005, -0.022), Vector3(0.080, 0.110, 0.082), white, 13).ball(Vector3(0, 0.095, 0.0), Vector3(0.076, 0.046, 0.076), dark, 12))
	neck = joint(body, Vector3(0, 0.105, -0.005)); head = joint(neck, Vector3(0, 0.060, -0.012)); jaw = joint(head, Vector3(0, -0.022, -0.058)); eyes = joint(head, Vector3(0, 0.014, -0.018)); tail = joint(body, Vector3(0, -0.070, 0.095))
	part(head, "puffin_head", 0.018, func() -> MK:
		var m := MK.new().of(MK.FUR).ball(Vector3.ZERO, Vector3(0.072, 0.072, 0.078), dark, 14)
		for s: float in [-1.0, 1.0]: m.ball(Vector3(s * 0.036, -0.004, -0.018), Vector3(0.042, 0.046, 0.050), white, 11)
		m.of(MK.GLAZE).ball(Vector3(0, 0.006, -0.088), Vector3(0.020, 0.036, 0.026), Color("56688a"), 9).ball(Vector3(0, 0.004, -0.106), Vector3(0.019, 0.034, 0.014), Color("f6d36a"), 8).ball(Vector3(0, -0.001, -0.126), Vector3(0.017, 0.028, 0.026), red, 9); return m)
	part(jaw, "puffin_jaw", 0.014, func() -> MK: return MK.new().of(MK.GLAZE).ball(Vector3(0, -0.008, -0.040), Vector3(0.014, 0.012, 0.040), red.darkened(0.12), 8))
	part(eyes, "puffin_eyes", 0.009, func() -> MK:
		var m := MK.new()
		for s: float in [-1.0, 1.0]: m.ball(Vector3(s * 0.073, 0, 0), Vector3(0.009, 0.018, 0.017), red, 8).ball(Vector3(s * 0.078, 0.001, 0), Vector3(0.010, 0.012, 0.011), Color("211a20"), 8).ball(Vector3(s * 0.086, 0.006, -0.004), Vector3(0.004, 0.005, 0.004), Color.WHITE, 5, 0.9)
		return m, false)
	part(tail, "puffin_tail", 0.016, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(0, -0.006, 0.018), Vector3(0.042, 0.018, 0.042), dark, 8))
	_limbs(dark, dark.lightened(0.06), 0.090, 0.075, 0.105, 0.085, 0.060, Vector3(0.088, 0.060, 0.010), red, 0.050, 0.052); body.position.y = 0.17
func _gull() -> void:
	var v := 0.022; var white := Color("fbf8f2"); var grey := Color("a9b4c4"); var yellow := Color("f2bf3f")
	part(body, "gull_body", v, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(0, 0, 0.010), Vector3(0.100, 0.098, 0.185), white, 16).ball(Vector3(0, 0.025, 0.045), Vector3(0.096, 0.082, 0.165), grey, 14).ball(Vector3(0, 0.020, -0.110), Vector3(0.080, 0.080, 0.085), white, 12))
	neck = joint(body, Vector3(0, 0.055, -0.135)); head = joint(neck, Vector3(0, 0.125, -0.030)); jaw = joint(head, Vector3(0, -0.014, -0.064)); eyes = joint(head, Vector3(0, 0.014, -0.030)); tail = joint(body, Vector3(0, 0.005, 0.175))
	part(neck, "gull_neck", v, func() -> MK: return MK.new().of(MK.FUR).cyl(Vector3(0, -0.03, 0.01), Vector3(0, 0.125, -0.025), 0.068, 0.056, white, 12))
	part(head, "gull_head", 0.019, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3.ZERO, Vector3(0.067, 0.062, 0.080), white, 14).of(MK.GLAZE).cyl(Vector3(0, -0.002, -0.070), Vector3(0, -0.004, -0.150), 0.022, 0.017, yellow, 8).ball(Vector3(0, -0.014, -0.150), Vector3(0.013, 0.020, 0.014), yellow, 7))
	part(jaw, "gull_jaw", 0.014, func() -> MK: return MK.new().of(MK.GLAZE).cyl(Vector3(0, -0.008, 0.0), Vector3(0, -0.008, -0.072), 0.013, 0.009, yellow.darkened(0.06), 7).ball(Vector3(0, -0.014, -0.060), Vector3(0.011, 0.008, 0.011), Color("d8402e"), 6))
	part(eyes, "gull_eyes", 0.009, func() -> MK:
		var m := MK.new()
		for s: float in [-1.0, 1.0]: m.ball(Vector3(s * 0.058, 0, 0), Vector3(0.012, 0.017, 0.016), Color("f4e08a"), 8, 0.1).ball(Vector3(s * 0.066, 0, -0.003), Vector3(0.008, 0.009, 0.008), Color("1d181c"), 7).ball(Vector3(s * 0.060, 0.016, -0.004), Vector3(0.014, 0.006, 0.024), white.darkened(0.12), 7)      # a brow, which makes all the difference
		return m, false)
	part(tail, "gull_tail", v, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(0, 0, 0.055), Vector3(0.062, 0.018, 0.085), white, 10))
	_limbs(grey, Color("343845"), 0.215, 0.240, 0.20, 0.155, 0.095, Vector3(0.085, 0.045, -0.030), Color("f0a46a"), 0.110, 0.060); body.position.y = 0.215
## Wings are made spread, and folded by turning them: back along the flank, and on edge.
func _limbs(c: Color, tip: Color, l1: float, l2: float, w1: float, w2: float, w3: float, at_: Vector3, foot: Color, leg: float, apart: float) -> void:
	for s: float in [-1.0, 1.0]:
		var w := joint(body, Vector3(s * at_.x, at_.y, at_.z)); wings.append(w); part(w, kind + "_wing%d" % int(s), 0.018, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(s * l1 * 0.5, 0, w1 * 0.18), Vector3(l1 * 0.62, 0.018, w1 * 0.50), c, 11))
		var h := joint(w, Vector3(s * l1, 0, 0)); h.set_meta("out", l1); tips.append(h); part(h, kind + "_tip%d" % int(s), 0.018, func() -> MK: return MK.new().of(MK.FUR).ball(Vector3(s * l2 * 0.38, 0, w2 * 0.22), Vector3(l2 * 0.55, 0.015, w2 * 0.50), c, 10).ball(Vector3(s * l2 * 0.82, 0, w2 * 0.30), Vector3(l2 * 0.30, 0.013, w3 * 0.50), tip, 8))
		var q := joint(body, Vector3(s * apart, -leg * 0.9 - (0.055 if gull else 0.075), 0.005 if gull else -0.01)); legs.append(q); q.set_meta("y", q.position.y); part(q, kind + "_leg", 0.016, func() -> MK: return MK.new().of(MK.LEATHER).cyl(Vector3(0, -leg * 0.25, 0), Vector3(0, leg * 0.9, 0), 0.013, 0.014, foot, 6).ball(Vector3(0, -leg * 0.25 + 0.002, -0.020), Vector3(0.030, 0.011, 0.040), foot, 8))

func body_y() -> float: return 0.215 if gull else 0.17
func spot() -> Array: return perches[at]
func wake() -> void:
	if perches[at][2] == null or not is_instance_valid(perches[at][2]): perches[at][2] = self
	act = "stand"; pose = "stand"; t = randf_range(3.0, 9.0); position = _top(at); yaw = spot()[1]; vel = Vector3.ZERO; air = {}; high = 0.0; turn = ""; _vy = 0.0; goal = position; reset_physics_interpolation()
## A perch is as high as it says, or as the ground there, or as the water.
func _top(i: int) -> Vector3:
	var p: Vector3 = perches[i][0]; var g := G.world.ground(p.x, p.z); return Vector3(p.x, maxf(p.y, g) if g > 0.0 or p.y > life.O.y + 0.3 else Sea.at(p), p.z)
func can_pet(p: Player) -> bool: return act == "stand" and air.is_empty() and G.flat(p.position - position).length() < near and absf(position.y - p.position.y) < 1.5
func voice(db := -6.0) -> void:
	if gull: say("gull", "peep_penguin", db, 1.5)
	else: say("puffin", "peep_penguin", db, 0.62)
func doing() -> Array: return (["air"] if not air.is_empty() or _vy != 0.0 else []) + (["nap"] if pose == "nap" else []) + (["play"] if turn != "" else [])
func saw(p: Player, what: String) -> void:
	if turn != "" or pet > 0.0 or not air.is_empty(): return
	pal = p; turn = what; turn_t = -randf_range(0.3, 0.9) * (1.6 if gull else 1.0); _hops = 0
func startled(p: Player) -> void:
	if not air.is_empty() or _shy > 0.0 or pet > 0.0: return
	_shy = 6.0; voice(-4.0); _away(p)
func _away(p: Player) -> void: # the free perch that is farthest from whoever it was, and not too far
	var best := -1; var most := 0.0
	for i in perches.size(): var d := _top(i).distance_to(position); if _free(i) and d < 34.0: var m := (_top(i).distance_to(p.position) if p else 10.0) - d * 0.35 + randf() * 6.0; if m > most: most = m; best = i
	if best >= 0: _fly(best)
func _free(i: int) -> bool: return i != at and (perches[i][2] == null or not is_instance_valid(perches[i][2]) or perches[i][2] == self)
## Up, across, and down again: four points and a curve through them.
func _fly(i: int) -> void:
	if perches[at][2] == self: perches[at][2] = null
	at = i; perches[i][2] = self; var a := position; var b := _top(i); var d := a.distance_to(b); var f := G.fwd(yaw); var h := (1.6 + d * 0.16) if gull else (0.9 + d * 0.10)
	var s := Basis(Vector3.UP, PI / 2) * G.flat(b - a).normalized() * d * (0.22 if gull else 0.10) * (1.0 if randf() < 0.5 else -1.0); var down := G.flat(b - a).normalized() if d > 0.5 else f
	air = {"a": a, "b": a + f * minf(1.2, d * 0.3) + Vector3.UP * h + s, "c": b - down * minf(2.2, d * 0.4) + Vector3.UP * (h * 0.55) + s * 0.4, "d": b, "u": 0.0, "secs": 0.9 + d / (5.4 if gull else 6.2), "was": a}; act = "fly"; turn = ""; V[Y] -= 0.5; V[OPEN] += 6.0; vel = Vector3.ZERO
	G.sfx.play("flap", position, -16.0 if gull else -20.0, 1.1 if gull else 1.8); if G.world.ground(a.x, a.z) < life.O.y: Sea.splash(a, 0.4)
func _bez(u: float) -> Vector3: var w := 1.0 - u; return air.a * w * w * w + air.b * 3.0 * w * w * u + air.c * 3.0 * w * u * u + air.d * u * u * u

func step(dt: float) -> void:
	tick(dt); _shy = maxf(0.0, _shy - dt); var p := G.nearest(position); var far := p.position.distance_to(position); var show := pose
	if _vy != 0.0 or high > 0.0:
		_vy -= 9.8 * dt; high = maxf(0.0, high + _vy * dt)
		if high <= 0.0: _vy = 0.0; V[FLAT] += 2.6
	if not air.is_empty(): show = _wing(dt)
	elif turn != "": show = _play(dt)
	elif pet > 0.0: show = "stroke"; turn_to(G.yaw_of(pal.position - position), 3.0, dt); vel = Vector3.ZERO
	elif act == "walk": show = "walk"; _waddle(dt)
	else: show = _idle(p, far, dt)
	if air.is_empty() and act != "walk": position.y = G.damp(position.y, _top(at).y if G.flat(position - (spot()[0] as Vector3)).length() < 0.3 else maxf(G.world.ground(position.x, position.z), Sea.at(position)), 14.0, dt)
	_bodywork(show, p, far, dt)
func _idle(p: Player, far: float, dt: float) -> String:
	if gull and far < 9.0 and pose != "nap" and pose != "call1" and pose != "call2": # it has seen your cocoa. You have seen it. It has seen nothing
		var c := p.cam; var on := c.is_inside_tree() and (-c.global_basis.z).dot((position + Vector3.UP * 0.3 - c.global_position).normalized()) > 0.965; _caught = move_toward(_caught, 1.0 if on else 0.0, dt * (3.0 if on else 0.5))
		if _caught < 0.5: pose = "lean" if far < 5.0 or p.mug > 0.0 else "stand"; turn_to(G.yaw_of(p.position - position) + 1.1 * signf(sin(_t * 0.13)), 1.5, dt)
		else: pose = "stand"
	if t < 0.0: _next(p, far)
	if pose == "call1" and t < 0.8: pose = "call2"; voice(-3.0)
	return pose
func _next(p: Player, far: float) -> void:
	t = randf_range(3.0, 8.0); var r := randf(); var friend := life.calm(p) > 2.0
	if gull:
		if r < 0.16: pose = "call1"; t = 2.0
		elif r < 0.34: pose = "preen"
		elif r < 0.44 and far > 8.0: pose = "nap"; t = randf_range(10.0, 20.0)
		elif r < 0.66: pose = "stand"; _away(null)
		else: pose = "stand"
		return
	if friend and far < 7.0 and far > 1.1 and absf(p.position.y - position.y) < 0.9 and _path(p.position + G.flat(position - p.position).normalized() * 0.75): return      # who are you, and what is in your pockets?
	if r < 0.20: pose = "bow"; t = 1.4; voice(-9.0)
	elif r < 0.38: pose = "preen"
	elif r < 0.50: pose = "flap"; t = 1.6; G.sfx.play("flap", position, -24.0, 1.9)
	elif r < 0.60 and far > 6.0: pose = "nap"; t = randf_range(9.0, 18.0)
	elif r < 0.74: pose = "stand"; _away(null)
	elif r < 0.94 and G.world.ground(position.x, position.z) > life.O.y + 0.1: 
		var a := randf() * TAU; pose = "stand"; _path((spot()[0] as Vector3) + Vector3(cos(a), 0, sin(a)) * randf_range(0.4, 1.3))
	else: pose = "stand"
## Only where it is dry, level, and nobody stands.
func _path(to: Vector3) -> bool:
	if absf(G.world.ground(to.x, to.z) - position.y) > 0.35 or G.world.ground(to.x, to.z) < life.O.y + 0.08 or not life.clear(self, to): return false
	goal = to; act = "walk"; t = 6.0; return true
func _waddle(dt: float) -> void:
	var d := G.flat(goal - position); turn_to(G.yaw_of(d), 6.0, dt); vel = vel.lerp(G.fwd(yaw) * minf(0.85, 0.25 + d.length()), 1.0 - exp(-8.0 * dt)); var q := position + vel * dt; _ph += vel.length() * dt / 0.16; var g := G.world.ground(q.x, q.z)
	if d.length() < 0.10 or t < 0.0 or not life.clear(self, q + vel.normalized() * 0.05) or g < life.O.y + 0.05 or absf(g - position.y) > 0.3: act = "stand"; pose = "stand"; vel = Vector3.ZERO; t = randf_range(3.0, 7.0); _strayed()
	else: position = Vector3(q.x, G.damp(position.y, g, 20.0, dt), q.z)
## A few steps aside are fine. Farther from home than that, and it goes back by air.
func _strayed() -> void:
	if G.flat(position - (spot()[0] as Vector3)).length() > 2.6: _away(null)
func _play(dt: float) -> String:
	turn_t += dt; if pal and is_instance_valid(pal): turn_to(G.yaw_of(pal.position - position), 3.0, dt)
	if turn_t < 0.0: return "stand"
	match turn:
		"wave":
			if turn_t > 2.2: turn = ""
			return "flap"
		"lie":
			if turn_t > 4.5: turn = ""
			return "lie"
		_:
			if _vy == 0.0 and high <= 0.0:
				if _hops >= 3: turn = ""; voice(-7.0)
				else: _hops += 1; _vy = 1.7; high = 0.001; V[OPEN] += 3.0; V[FLAT] -= 2.0
			return "stand"
	return "stand"

func _wing(dt: float) -> String:
	air.u += dt / air.secs; var u: float = minf(air.u, 1.0); var e := u * (0.55 + 0.45 * smoothstep(0.0, 0.35, u)) if u < 1.0 else 1.0; e = lerpf(e, u, u); air.d = _top(at); var was := position; position = _bez(e); vel = (position - was) / maxf(dt, 0.001)
	var go := G.flat(vel); var y := yaw; if go.length() > 0.4 and u < 0.90: turn_to(G.yaw_of(go), 6.0, dt)
	V[ROLL] += clampf(wrapf(yaw - y, -PI, PI) / maxf(dt, 0.001), -3.0, 3.0) * dt * 9.0
	if u >= 1.0: # down. A puffin needs a step or two to believe it
		air = {}; act = "stand"; pose = "stand"; t = randf_range(3.0, 8.0); vel = Vector3.ZERO; V[FLAT] += 3.4 if not gull else 1.8; V[PITCH] -= 7.0 if not gull else 2.0; G.sfx.play("step%d" % (randi() % 5), position, -18.0, 1.6); if G.world.ground(position.x, position.z) < life.O.y: Sea.splash(position, 0.5)
		return "stand"
	return "land" if u > (0.84 if gull else 0.80) else "fly"

func _bodywork(show: String, p: Player, far: float, dt: float) -> void:
	var to := PackedFloat32Array(P[show]); to[Y] += high; var flying := not air.is_empty()
	if not show in ["preen", "nap", "call1", "call2", "fly", "land"]:
		var q := look_at_(face_of(pal if turn != "" and pal and is_instance_valid(pal) else p), 1.5) if far < 10.0 else Vector2(0.9 * sin(_t * 0.37) * smoothstep(0.1, 0.3, absf(sin(_t * 0.23))), 0.0)
		if gull: q = Vector2(1.3 * signf(sin(_t * 0.11)), 0.5) if _caught > 0.5 else q
		_look = _look.lerp(q, 1.0 - exp(-9.0 * dt)); to[TURN] += _look.x; to[NECK] += _look.y * 0.5
		if not gull: to[TILT] += 0.35 * sin(floorf(_t * 0.8) * 2.1)      # the head goes from one side to the other in jerks, as birds' heads do
	match show:
		"bow": to[NECK] += 0.25 * sin(_t * 9.0)
		"preen": to[NECK] += 0.12 * sin(_t * 10.0); to[BEAK] += 0.3 * sin(_t * 13.0)
		"stroke": to[TAIL] += 0.3 * sin(_t * 12.0); to[BEAK] += 0.1
		"call2": to[NECK] += 0.16 * sin(_t * 14.0); to[BEAK] += 0.35 * sin(_t * 14.0)
		"walk": var w := sin(_ph * PI); to[ROLL] += 0.20 * w; to[LL] += 0.7 * w; to[LR] -= 0.7 * w; to[Y] += 0.012 * absf(cos(_ph * PI)); to[NECK] += 0.10 * cos(_ph * TAU)
		"fly": to[PITCH] += clampf(vel.y * 0.10, -0.4, 0.5)
	to[FLAT] += 0.014 * sin(_t * 2.6); bend(to, _quick, 0.55, dt); var q := Q
	# a puffin beats its wings six times a second, and a gull three times and then thinks about it
	var flap := 0.0; if show in ["fly", "land", "flap"]: _beat += dt * ((3.0 if gull else 6.6) if show != "land" else (4.2 if gull else 7.5)); var k := 1.0 if not gull or show != "fly" or vel.y > 0.4 else smoothstep(-0.2, 0.5, sin(_t * 1.7)); flap = sin(_beat * TAU) * (0.62 if gull else 0.85) * k + 0.10
	var open := clampf(q[OPEN], 0.0, 1.1); body.position = Vector3(0, body_y() + q[Y] + (-0.035 * flap if flying else 0.0), 0); body.rotation = Vector3(q[PITCH], yaw, clampf(q[ROLL], -0.7, 0.7)); body.scale = Vector3(1.0 + 0.5 * q[FLAT], 1.0 - q[FLAT], 1.0 + 0.5 * q[FLAT])
	neck.rotation = Vector3(q[NECK] * 0.5, q[TURN] * 0.4, 0); neck.scale.y = 1.0 + (0.22 if gull else 0.08) * clampf(q[OUT], -1.0, 1.2); head.rotation = Vector3(q[NECK] * 0.5, q[TURN] * 0.6, q[TILT]); jaw.rotation.x = -0.55 * clampf(q[BEAK], 0.0, 1.3); tail.rotation = Vector3(-q[TAIL], 0, 0)
	for i in 2:
		var s := -1.0 if i == 0 else 1.0; var shut := Basis(Vector3.BACK, -s * 1.28) * Basis(Vector3.UP, -s * 1.52); var wide := Basis(Vector3.BACK, s * flap * open); if not gull: wide = wide * Basis(Vector3.RIGHT, 1.15 * clampf(-q[PITCH], 0.0, 1.0) if flying else 0.0)
		wings[i].basis = Basis(Quaternion(shut).slerp(Quaternion(wide.orthonormalized()), minf(open, 1.0))); tips[i].position.x = s * float(tips[i].get_meta("out")) * (0.45 + 0.55 * open); tips[i].rotation = Vector3(0, 0, s * (0.55 * sin(_beat * TAU - 0.9) * open if show in ["fly", "land", "flap"] else 0.0))
		legs[i].rotation.x = q[LL + i] - q[PITCH] * (0.85 if not flying else 0.0); legs[i].position.y = float(legs[i].get_meta("y")) - q[Y] * (0.0 if high > 0.0 or flying else 0.9)
	blink(1.0 if show == "nap" else (0.8 if show == "stroke" else 0.0), dt)
