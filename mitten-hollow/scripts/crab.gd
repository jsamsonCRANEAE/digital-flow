class_name Crab
extends Animal
## Shore crabs. They go sideways, because that is how their knees bend. If you run they are gone: under the sand, with two eyes looking out. If you sit
## still for a while they come and see what you are.
## Their place: {"at": a hole in the sand, or beside a stone, "wide": how far round it they wander}

enum {Y, PITCH, ROLL, CL, CR, GL, GR, EYES, FLAT}
const QUICK: Array[float] = [3.0, 3.0, 3.0, 3.4, 3.4, 4.0, 4.0, 2.4, 4.0]
## Height, leaning back, leaning over | claws up (left, right), claws open | eyes up, squashed
const POSE := {
	"stand": [0.0, 0.05, 0.0,  0.25, 0.25, 0.2, 0.2,  1.0, 0.0],
	"run":   [0.014, 0.0, 0.0,  0.10, 0.10, 0.1, 0.1,  0.8, 0.0],
	"up":    [0.020, 0.42, 0.0,  1.25, 1.25, 0.9, 0.9,  1.1, 0.0],
	"wave":  [0.012, 0.25, 0.0,  0.45, 1.30, 0.3, 0.8,  1.1, 0.0],
	"eat":   [0.0, 0.10, 0.0,  0.55, 0.30, 0.3, 0.2,  0.9, 0.0],
	"hide":  [-0.098, 0.0, 0.0,  -0.2, -0.2, 0.0, 0.0,  1.35, 0.0],
	"lie":   [-0.022, 0.0, 0.0,  -0.1, -0.1, 0.8, 0.8,  0.5, 0.05],
	"stroke": [-0.012, 0.10, 0.0,  0.15, 0.15, 0.1, 0.1,  0.35, 0.04]}

var hole := Vector3.ZERO; var wide := 2.5; var pose := "stand"; var goal := Vector3.ZERO; var turn := ""; var turn_t := 0.0; var _ph := 0.0; var _quick := PackedFloat32Array(QUICK); var _vy := 0.0; var _hops := 0; var _bold := 0.0; var _way := 1.0
var legs: Array[Node3D] = []; var claws: Array[Node3D] = []; var snips: Array[Node3D] = []

func make(l: SeaLife, q: Dictionary) -> Animal:
	super.make(l, q); kind = "crab"; called = "the crab"; tall = 0.22; mid = 0.08; room = 0.20; near = 1.15; sees = 26.0; hole = l.O + (q.at as Vector3); hole.y = G.world.ground(hole.x, hole.z); wide = q.get("wide", 2.5); _build(int(q.get("tone", 0))); wake(); return self
func _build(tone: int) -> void:
	var c: Color = [Color("d9663c"), Color("5f7f6a"), Color("c9913f")][tone % 3]; var pale := c.lightened(0.35); var k := "crab%d_" % (tone % 3); var v := 0.0125
	part(body, k + "shell", v, func() -> MK:
		var m := MK.new().of(MK.LEATHER).ball(Vector3(0, 0, 0), Vector3(0.100, 0.042, 0.072), c, 14).ball(Vector3(0, -0.012, 0.0), Vector3(0.086, 0.032, 0.062), pale, 11)
		for i in 5: m.ball(Vector3((i - 2) * 0.030, 0.012, -0.062 + absf(i - 2.0) * 0.008), Vector3(0.010, 0.010, 0.012), c.darkened(0.15), 5)      # little teeth along the front
		for q: Vector3 in [Vector3(-0.030, 0.038, 0.006), Vector3(0.030, 0.038, 0.006), Vector3(0, 0.040, 0.030)]: m.ball(q, Vector3(0.016, 0.006, 0.014), c.darkened(0.18), 6)
		return m)
	head = joint(body, Vector3(0, 0.024, -0.056)); eyes = head
	part(head, k + "eyes", 0.0085, func() -> MK:
		var m := MK.new()
		for s: float in [-1.0, 1.0]: m.of(MK.LEATHER).cyl(Vector3(s * 0.026, 0, 0), Vector3(s * 0.030, 0.040, -0.004), 0.007, 0.006, pale, 6).of(MK.GLAZE).ball(Vector3(s * 0.030, 0.048, -0.006), Vector3(0.014, 0.015, 0.014), Color("1d181c"), 8).of(MK.PLAIN).ball(Vector3(s * 0.030 + 0.004, 0.054, -0.019), Vector3(0.004, 0.005, 0.004), Color.WHITE, 5, 0.9)
		return m, false)
	for s: float in [-1.0, 1.0]:
		for i in 3:
			var j := joint(body, Vector3(s * 0.080, 0.0, -0.022 + i * 0.030)); j.rotation.y = s * (0.35 - i * 0.40); legs.append(j)
			part(j, k + "leg%d" % int(s), 0.0105, func() -> MK: return MK.new().of(MK.LEATHER).cyl(Vector3.ZERO, Vector3(s * 0.055, 0.030, 0), 0.0125, 0.0105, c, 6).cyl(Vector3(s * 0.055, 0.030, 0), Vector3(s * 0.098, -0.052, 0), 0.0105, 0.0050, c.darkened(0.12), 6))
		var a := joint(body, Vector3(s * 0.078, 0.004, -0.050)); claws.append(a)
		part(a, k + "claw%d" % int(s), v, func() -> MK: return MK.new().of(MK.LEATHER).cyl(Vector3.ZERO, Vector3(s * 0.042, 0.0, -0.035), 0.016, 0.014, c, 7).ball(Vector3(s * 0.038, 0.004, -0.066), Vector3(0.028 if s > 0 else 0.024, 0.022, 0.036), c, 9).cyl(Vector3(s * 0.026, 0.002, -0.090), Vector3(s * 0.020, 0.002, -0.128), 0.012, 0.005, pale, 6))
		var n := joint(a, Vector3(s * 0.050, 0.004, -0.088)); snips.append(n); part(n, k + "snip", 0.0105, func() -> MK: return MK.new().of(MK.LEATHER).cyl(Vector3.ZERO, Vector3(0, 0.002, -0.040), 0.012, 0.005, pale, 6))

func wake() -> void: act = "stand"; pose = "stand"; t = randf_range(2.0, 6.0); position = hole; goal = hole; yaw = randf() * TAU; vel = Vector3.ZERO; turn = ""; high = 0.0; _vy = 0.0; reset_physics_interpolation()
func can_pet(p: Player) -> bool: return not act in ["flee", "hide"] and G.flat(p.position - position).length() < near and absf(p.position.y - position.y) < 0.8
func voice(db := -10.0) -> void: say("crab", "clink", db - 8.0, 2.2)
func doing() -> Array: return (["hide"] if act == "hide" else []) + (["play"] if turn != "" else [])
func saw(p: Player, what: String) -> void:
	if turn != "" or pet > 0.0 or act in ["flee", "hide"]: return
	pal = p; turn = what; turn_t = -randf_range(0.2, 0.6); _hops = 0; vel = Vector3.ZERO
func startled(_p: Player) -> void:
	if act in ["flee", "hide"] or pet > 0.0: return
	act = "flee"; goal = hole; t = 5.0; turn = ""; _bold = 0.0; voice()

func step(dt: float) -> void:
	tick(dt); var p := G.nearest(position); var far := G.flat(p.position - position).length(); var show := pose; var calm := life.calm(p)
	if _vy != 0.0 or high > 0.0:
		_vy -= 9.8 * dt; high = maxf(0.0, high + _vy * dt)
		if high <= 0.0: _vy = 0.0; V[FLAT] += 2.0
	if turn != "": show = _play(dt); _face(p, 6.0, dt)
	elif pet > 0.0: show = "stroke"; _face(p, 2.0, dt); vel = Vector3.ZERO
	else: match act:
		"flee", "walk":
			show = "run"; if _scuttle(goal, 3.0 if act == "flee" else (0.55 if _bold <= 0.0 else 0.75), dt):
				if act == "flee": act = "hide"; t = randf_range(7.0, 12.0); G.fx.kick(position, Vector3.UP * 0.4, 3, 0.10)
				else: act = "stand"; pose = ["stand", "eat", "stand"].pick_random(); t = randf_range(1.5, 5.0); if _bold > 0.0: pose = "up"; t = 2.2; voice()
		"hide":
			show = "hide"; vel = Vector3.ZERO; if t < 0.0 and (far > 3.0 or calm > 1.5): act = "stand"; pose = "stand"; t = 1.5; G.fx.kick(position, Vector3.UP * 0.4, 2, 0.08)
		_:
			vel = Vector3.ZERO
			if calm > 2.5 and far < 7.0 and far > 0.85 and t < 1.2: # somebody who sits still. Closer, a little at a time, and never straight
				_bold = 6.0; var d := G.flat(position - p.position).normalized(); _way = -_way; var to := p.position + d.rotated(Vector3.UP, _way * 0.45) * maxf(0.62, far - randf_range(0.7, 1.4)); if _dry(to) and life.clear(self, to): goal = to; act = "walk"; t = 4.0
				else: t = 2.0
			elif t < 0.0:
				_bold = 0.0; var a := randf() * TAU; var to := hole + Vector3(cos(a), 0, sin(a)) * randf_range(0.3, 1.0) * wide; if _dry(to) and life.clear(self, to): goal = to; act = "walk"; t = 5.0
				else: t = 0.5
			if far < 5.0 and calm > 1.0: _face(p, 2.0, dt)
	position += vel * dt; position.y = G.damp(position.y, _floor(position), 24.0, dt); _bodywork(show, dt)
## Sand as far as the water's edge, and a hand's breadth beyond.
func _floor(q: Vector3) -> float: return G.world.ground(q.x, q.z)
func _dry(q: Vector3) -> bool: var g := _floor(q); return g > life.O.y - 0.06 and absf(g - position.y) < 0.5 and G.flat(q - hole).length() < wide + 5.0
## Sideways: it turns its flank to where it wants to go, and off it is. True when it is there, or cannot get there.
func _scuttle(to: Vector3, sp: float, dt: float) -> bool:
	var d := G.flat(to - position); if d.length() < 0.07 or t < 0.0 and act != "flee": vel = Vector3.ZERO; return true
	if act == "flee" and t < -1.0: position = hole; return true
	var y := G.yaw_of(d); var a := y + PI / 2; var b := y - PI / 2; turn_to(a if absf(wrapf(a - yaw, -PI, PI)) < absf(wrapf(b - yaw, -PI, PI)) else b, 14.0, dt); vel = vel.lerp(d.normalized() * minf(sp, d.length() * 6.0) * (0.75 + 0.35 * sin(_ph * TAU * 0.5)), 1.0 - exp(-14.0 * dt)); var q := position + vel * dt * 2.0
	if act != "flee" and not (_dry(q) and life.clear(self, position + vel.normalized() * 0.08)): vel = Vector3.ZERO; return true
	return false
func _face(p: Player, k: float, dt: float) -> void: turn_to(G.yaw_of(p.position - position), k, dt)
func _play(dt: float) -> String:
	turn_t += dt; vel = Vector3.ZERO; if turn_t < 0.0: return "stand"
	match turn:
		"wave":
			if turn_t > 2.8: turn = ""
			return "wave"
		"lie":
			if turn_t > 5.0: turn = ""
			return "lie"
		_:
			if _vy == 0.0 and high <= 0.0:
				if _hops >= 3: turn = ""
				else: _hops += 1; _vy = 1.35; high = 0.001; voice()
			return "up"
	return "up"

func _bodywork(show: String, dt: float) -> void:
	var to := PackedFloat32Array(POSE[show]); to[Y] += high; var sp := vel.length(); _ph += sp * dt / 0.11
	match show:
		"wave": to[CR] += 0.55 * sin(turn_t * 8.0); to[GR] += 0.4 * sin(turn_t * 8.0)
		"up": to[GL] += 0.5 * sin(_t * 9.0); to[GR] += 0.5 * sin(_t * 9.0 + 1.0)
		"eat": var u := sin(_t * 4.0); to[CL] += 0.35 * u; to[CR] -= 0.35 * u; to[GL] += 0.3 * u
		"run": to[ROLL] += 0.06 * sin(_ph * TAU)
		"hide": to[EYES] += 0.15 * sin(_t * 2.0)
	bend(to, _quick, 0.5, dt); var q := Q; var n := G.world.normal(position.x, position.z); var low := q[Y]
	body.position = Vector3(0, 0.060 + low, 0); body.basis = Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, q[PITCH]) * Basis(Vector3.BACK, q[ROLL]) * Basis.from_scale(Vector3(1.0 + 0.5 * q[FLAT], 1.0 - q[FLAT], 1.0 + 0.5 * q[FLAT]))
	var go := clampf(sp * 2.2, 0.0, 1.0); var s := -1.0
	for i in 6: # two sets of three take turns
		s = -1.0 if i < 3 else 1.0; var u := _ph * TAU + (PI if (i % 2 == 0) == (i < 3) else 0.0); legs[i].rotation.z = s * (0.34 * maxf(0.0, sin(u)) * go + (high * 4.0 if high > 0.0 else 0.0) + (0.7 if show == "hide" else 0.0) - low * 2.5) + 0.30 * cos(u) * go
	for i in 2: claws[i].rotation = Vector3(q[CL + i], (1.0 if i == 0 else -1.0) * 0.25 * q[CL + i], 0); snips[i].rotation.y = (1.0 if i == 0 else -1.0) * 0.75 * clampf(q[GL + i], 0.0, 1.2)
	_wink -= dt; if _wink < -0.10: _wink = randf_range(2.0, 6.0)
	head.scale.y = maxf(0.25, q[EYES]) * (0.55 if _wink < 0.0 else 1.0); head.rotation.y = 0.0
