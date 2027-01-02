class_name Lift
extends Node3D
## The chairlift up Grandfather Hill. Room for four on every chair, so whoever plays together rides together. It slows down where you get on and off,
## and waits a little if somebody is still on the way. Friends use it as well.

const FAST := 8.2; const SLOW := 1.5; const SPAN := 25.0; const ARM := 1.6      # metres a second between the stations and inside them; from chair to chair; from the middle to either rope
var chairs: Array = []           # {node, bar, rug, t, on: [who sits where], d, swing}
var long := 0.0; var lap := 0.0  # metres from wheel to wheel; seconds for the whole round
var line: Curve3D; var go := 1.0; var _times := PackedFloat32Array(); var _t := 0.0; var _hum := 0.0; var wait := 0.0
var foot: Transform3D; var peak: Transform3D      # the two stations, looking up the rope
const ON := 3.4; const OFF := 5.2                  # so far in front of the lower wheel you sit down, and so far short of the upper one you get up

func build(w: World) -> void:
	var a := Peak.rope(0.0); var b := Peak.rope(1.0); var d := b - a; var yaw := atan2(-d.x, -d.y); long = d.length(); var side := Basis(Vector3.UP, yaw)
	foot = Transform3D(side, Vector3(a.x, w.height(a.x, a.y) + 0.04, a.y)); peak = Transform3D(side, Vector3(b.x, w.height(b.x, b.y) + 0.04, b.y))
	line = Curve3D.new(); line.add_point(foot.origin + Vector3.UP * PeakBuild.WHEEL); w.part("liftfoot", PeakBuild.station(false), foot * Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO), 0.0625); w.part("lifttop", PeakBuild.station(true), peak, 0.0625); var mast := PeakBuild.tower()
	for q: Array in Peak.info.towers: var g := Vector3(q[0], w.height(q[0], q[1]), q[1]); w.part("lifttower", mast, Transform3D(side, g), 0.0625); line.add_point(g + Vector3.UP * PeakBuild.MAST); w.trunk(q[0], q[1], 0.75, 5.0)
	line.add_point(peak.origin + Vector3.UP * PeakBuild.WHEEL)
	for s: Transform3D in [foot, peak]: w.roofs.append({"x": s.origin.x, "z": s.origin.z, "hx": 3.4, "hz": 2.7, "c": cos(yaw), "s": sin(yaw), "h": s.origin.y + 6.6})
	for s: Transform3D in [foot, peak]: for x: float in [-3.1, 3.1]: for z: float in [-2.4, 2.4]: var q := s * Vector3(x, 0, z); w.trunk(q.x, q.z, 0.22, 5.0)
	# the rope itself, both ways, with a little slack between the masts
	var m := MK.new().of(MK.IRON)
	for r: float in [-ARM, ARM]:
		var pts := []; var n := int(long / 6.0)
		for i in n + 1: pts.append(rope_at(long * i / n) + side.x * r)
		for i in n: m.cyl(pts[i], pts[i + 1], 0.026, 0.026, PeakBuild.IRON.darkened(0.2), 4)
	var rope := MeshInstance3D.new(); rope.mesh = m.mesh(G.soft(0.6)); rope.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(rope)
	# how far a chair has come after so many seconds: slow near the wheels, fast between them
	var turn := PI * ARM; var all := long * 2.0 + turn * 2.0; var x := 0.0; lap = 0.0; _times = PackedFloat32Array()
	while x < all: _times.append(x); var near := minf(absf(fposmod(x + turn * 0.5 + 8.0, long + turn) - 8.0), absf(fposmod(x + turn * 0.5, long + turn) - long - turn)); x += lerpf(SLOW, FAST, smoothstep(9.0, 34.0, near)) * 0.1; lap += 0.1
	_times.append(all); var n := roundi(lap / 3.9)
	for i in n:
		var c := Node3D.new(); c.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; add_child(c); var q := MeshInstance3D.new(); q.mesh = w.shared("liftchair", PeakBuild.chair(), 0.045); q.layers = 3; c.add_child(q)
		var ba := MeshInstance3D.new(); ba.mesh = w.shared("liftbar", PeakBuild.bar(), 0.04); c.add_child(ba); var rug := MeshInstance3D.new(); rug.mesh = w.shared("liftrug", PeakBuild.blanket(), 0.04); rug.visible = false; c.add_child(rug)
		chairs.append({"node": c, "bar": ba, "rug": rug, "t": lap * i / n, "on": [null, null, null, null], "d": 0.0, "swing": 0.0, "up": 0.0})
	_t = 0.0; _place(0.0)

func rope_at(d: float) -> Vector3: # straight from mast to mast, and a hand's breadth lower in between
	var n := line.point_count - 1; var f := clampf(d / long, 0.0, 1.0) * n; var i := mini(int(f), n - 1); f -= i; var p := line.get_point_position(i).lerp(line.get_point_position(i + 1), f); p.y -= 1.5 * f * (1.0 - f); return p
## Where a chair is after x metres of the round: up on the left, round the wheel, down on the right, round the other one.
func spot(x: float) -> Transform3D:
	var turn := PI * ARM; var side := foot.basis
	if x < long: var p := rope_at(x); return Transform3D(side, p - side.x * ARM)
	x -= long; if x < turn: var a := x / ARM; var c := rope_at(long); return Transform3D(side * Basis(Vector3.UP, -a), c - side.z * sin(a) * ARM * 0.0 + side * Vector3(-cos(a), 0, -sin(a)) * ARM)
	x -= turn; if x < long: var p := rope_at(long - x); return Transform3D(side * Basis(Vector3.UP, PI), p + side.x * ARM)
	x -= long; var a := x / ARM; return Transform3D(side * Basis(Vector3.UP, PI - a), rope_at(0.0) + side * Vector3(cos(a), 0, sin(a)) * ARM)
func far_at(t: float) -> float: var f := fposmod(t, lap) * 10.0; var i := mini(int(f), _times.size() - 2); return lerpf(_times[i], _times[i + 1], f - i)

# ---------------------------------------------------------------- getting on and off
static func seat(i: int) -> Vector3: return Vector3(-1.0 + i * 0.667, 0.0, 0.02)
func where() -> Vector3: return foot * Vector3(-ARM, 0, -ON)                     # the spot where you wait for it
func waiting() -> Vector3: var q := foot * Vector3(-6.5, 0, 4.5); return G.world.at(q.x, q.z)
func near_foot(p: Vector3) -> bool: return G.flat(p - foot.origin).length() < 6.0 and absf(p.y - foot.origin.y) < 2.0
func near_top(p: Vector3) -> bool: return G.flat(p - peak.origin).length() < 7.0 and absf(p.y - peak.origin.y) < 2.5
var queue: Array = []            # who stands at the line
func call_(k: Kid) -> void:
	if k in queue or k.mode != "free" and k.mode != "glide": return
	if k.mode == "glide" and k.ride: k.ride.off()
	queue.append(k); k.mode = "queue"; k.vel = Vector3.ZERO; if k is Player: G.sfx.play("bell", foot.origin + Vector3.UP * 2, -16.0, 1.5); k.charge = -1.0; k.pack_t = -1.0; G.main.task("lift")
func leave(k: Kid) -> void: # out of the queue, or off the chair in the middle of nowhere because the game wants you elsewhere
	queue.erase(k); for c: Dictionary in chairs: for i in 4: if c.on[i] == k: c.on[i] = null
	if k.mode in ["lift", "queue"]: k.mode = "free"; k.chair = {}
func chair_of(k: Kid) -> Dictionary:
	for c: Dictionary in chairs: if k in c.on: return c
	return {}
func _sit(c: Dictionary, k: Kid) -> void:
	var free := range(4).filter(func(i: int) -> bool: return c.on[i] == null); if free.is_empty(): return
	var i: int = [1, 2, 0, 3].filter(func(q: int) -> bool: return q in free)[0]; c.on[i] = k; queue.erase(k); k.mode = "lift"; k.chair = {"c": c, "i": i}; k.vel = Vector3.ZERO; if k is Player: k.cozy = 0.0
	G.sfx.play("cushion", k.position, -8.0); c.swing = 0.10
	if k is Player: k.cam_yaw = foot.basis.get_euler().y + 2.45; k.cam_pitch = -0.13; k._focus = Vector3.ZERO; G.pad.tick(k)      # from in front: you, and behind you the valley
func _stand(c: Dictionary, i: int) -> void:
	var k: Kid = c.on[i]; c.on[i] = null; if not is_instance_valid(k): return
	var p := peak * Vector3(-ARM - 1.5 + (i - 1.5) * 0.35, 0, OFF - 0.9 + (i - 1.5) * 0.75); p = G.world.push_out(p, 0.27); k.mode = "free"; k.chair = {}; k.position = G.world.at(p.x, p.z); k.yaw = peak.basis.get_euler().y + PI * 0.5; k.vel = Vector3.ZERO; k.reset_physics_interpolation()
	if k is Player: k.cam_yaw = k.yaw; k.cam_pitch = -0.16; G.pad.tick(k); G.turn(k, G.peak_game.arrived.bind(k))
## Eyes shut for a moment, and there you are.
func doze(p: Player) -> void:
	var c := chair_of(p); if c.is_empty(): return
	for i in 4: if c.on[i] is Player and c.on[i] != p and not c.on[i].get("dozing"): G.turn(c.on[i], func() -> void: G.ui.toast("%s has dozed off, and is up already." % p.kname, 2.5))
	G.house.veil(p, func() -> void: if p.mode == "lift": _stand(c, c.on.find(p)))

func step(dt: float) -> void:
	# the whole lift stands still for a moment if somebody has sat down and somebody else is just coming
	var here := chairs.filter(func(c: Dictionary) -> bool: return c.d > ON - 0.5 and c.d < ON + 3.0 and c.on.any(func(k: Variant) -> bool: return k is Player)); var late := G.players.any(func(p: Player) -> bool: return p.mode in ["free", "glide"] and near_foot(p.position) and p.vel.length() < 7.0)
	if not here.is_empty() and late and wait < 7.0 and here[0].on.has(null): wait += dt; go = move_toward(go, 0.0, dt * 1.5)
	else: go = move_toward(go, 1.0, dt * 1.2); if here.is_empty(): wait = 0.0
	_t += dt * go; _place(dt)
	for k: Variant in queue.duplicate():
		if not is_instance_valid(k) or k.mode != "queue": queue.erase(k); continue
		var i := queue.find(k); var at := foot * Vector3(-ARM + [-0.33, 0.33, -1.0, 1.0][i % 4], 0, -ON + 0.1 + 0.9 * (i / 4)); k.position = G.world.at(G.damp(k.position.x, at.x, 9.0, dt), G.damp(k.position.z, at.z, 9.0, dt)); k.position.y = foot.origin.y if G.flat(k.position - foot.origin).length() < 3.6 else k.position.y; k.yaw = G.damp_ang(k.yaw, foot.basis.get_euler().y, 9.0, dt); k.vel = Vector3.ZERO
	_hum -= dt; if _hum < 0.0: _hum = 2.6; for s: Transform3D in [foot, peak]: if G.eye_far(s.origin) < 30.0: G.sfx.play("liftwheel", s.origin + Vector3.UP * 3, -15.0)
func _place(dt: float) -> void:
	for c: Dictionary in chairs:
		var d := far_at(c.t + _t); var before: float = c.d; c.d = d; var x := spot(d); c.swing = G.damp(c.swing, 0.0, 0.8, dt); var full: bool = c.on.any(func(k: Variant) -> bool: return k != null); var n: Node3D = c.node
		var tilt: float = (0.03 * sin(_t * 1.3 + c.t) + c.swing * sin(_t * 3.0)) * (1.0 if go > 0.1 else 0.3); x.basis = x.basis * Basis(Vector3.RIGHT, tilt); n.transform = Transform3D(x.basis, x.origin - x.basis.y * PeakBuild.HANG)
		if before > d + 100.0 or dt == 0.0: n.reset_physics_interpolation()
		c.up = move_toward(c.up, 1.0 if d < ON + 2.2 or d > long - OFF - 5.0 or not full else 0.0, dt * 1.6); c.bar.rotation.x = -1.35 * smoothstep(0.0, 1.0, c.up); c.bar.position = Vector3(0, 0.36, 0.34) - Basis(Vector3.RIGHT, c.bar.rotation.x) * Vector3(0, 0.36, 0.34); c.rug.visible = full and c.up < 0.15
		if before <= ON and d > ON and d < ON + 4.0: for k: Variant in queue.duplicate(): if is_instance_valid(k) and c.on.has(null): _sit(c, k)
		for i in 4:
			var k: Variant = c.on[i]; if k == null: continue
			if not is_instance_valid(k) or k.mode != "lift": c.on[i] = null; continue
			var q := n.transform * seat(i); k.position = q + n.transform.basis.y * -0.30; k.yaw = n.transform.basis.get_euler().y; k.vel = (q - k.get_meta("was", q)) / maxf(dt, 0.001) if dt > 0.0 else Vector3.ZERO; k.set_meta("was", q); if k is Player: k.cozy += dt
			if d > long - OFF: _stand(c, i)
## What the two buttons do here.
func offer(p: Player) -> Array:
	if p.mode == "queue": return ["jump", "Not yet", leave.bind(p)]
	if p.mode == "lift": return ["interact", "Doze off until the top", doze.bind(p)] if p.cozy > 2.0 else []
	if near_foot(p.position): return ["interact", "Take the lift", call_.bind(p)]
	return []
