class_name LineSim
extends RefCounted
## A rod, a line, and perhaps somebody at the other end: only numbers, no picture. Metres, seconds, newtons, kilograms. All numbers are in tackle.gd.
##
## Where: the water lies at y = 0. x is to the right of whoever holds the rod, z away from them. In the ice the hole is at 0, 0.
## The pull in the line is never decided, it comes out: the rod and the line are two springs one after the other, stretched by however much further the fish is
## than there is line. The drag lets line go when the pull gets larger than it, plus what the rings of the rod rub. Whatever is larger than the line can hold breaks it.

const SUB := 4                   # steps in one step of the game: a fish on a short line is a quick spring
const SOFT := 1.6                # how the rod stiffens as it bends: at 0.79 of its length there is nothing left to bend

# the tackle
var rod: Dictionary; var line: Dictionary; var bait: Dictionary; var drag := 8.0; var strong := 30.0; var new_ := 30.0      # N: what the reel is set to, what the line still holds, and what it held when it was new
# the hands
var hand := Vector3(0.10, 0.66, -0.70); var point := Vector3(0, 0.3, 0.95); var open := false; var crank := 0.0; var thumb := 0.0      # where the grip is, where the rod points, line running freely, how fast the reel turns (0 to 1), and a mitten on the spool
# the water
var deep := 4.0; var ice := 0.0; var hole := 0.0; var room := 11.0      # how deep it is; how thick the ice, and how wide the hole in it (0: open water); how far until the reeds begin
# what comes out
var tip := Vector3.ZERO; var at := Vector3.ZERO; var vel := Vector3.ZERO; var out := 0.0; var pull := 0.0; var most := 0.0; var bend := 0.0; var high := 1.0; var flying := false; var wind := Vector3.ZERO; var wide := 40.0; var flt := Vector3.ZERO; var speed := 0.0; var drift := Vector3.ZERO; var leapt := 0; var snag := false; var run := 0.0; var wound := 0.0; var slack := 0.0; var rub := 0.0; var tug := Vector3.ZERO; var ground := false
var who: Fighter; var broke := false; var _slipping := false; var _tap := 0.0; var _angle := 0.0; var _up := Vector3.UP; var _down := Vector3.DOWN; var was_tip := Vector3.ZERO; var lift := 0.0

func rig(rod_: String, line_: String, bait_: String) -> LineSim:
	rod = Tackle.RODS[rod_]; line = Tackle.LINES[line_]; bait = Tackle.BAITS[bait_]; new_ = Tackle.holds(line_); strong = new_; drag = new_ * Tackle.DRAG_SHARE; reset(); return self
func reset() -> void: who = null; broke = false; pull = 0.0; most = 0.0; out = 0.25 if hole > 0.0 else 0.6; flying = false; speed = 0.0; leapt = 0; snag = false; vel = Vector3.ZERO; slack = 0.0; run = 0.0; wound = 0.0; ground = false; place(); at = tip + Vector3.DOWN * out; was_tip = tip
func place() -> void: tip = hand + point * float(rod.long)
## How somebody on a stool holds a short rod: up and down (radians above level), and to the side. All the way down they lean forward, and the tip goes through the hole.
func hold_it(pitch: float, yaw: float) -> void:
	point = Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)); hand = Vector3(0.10, 0.66, -0.70); if hole <= 0.0: hand = Vector3(0.14, high + 0.95, 0.30)
	if pitch > -0.25 or hole <= 0.0: return
	var k := clampf((-0.25 - pitch) / 1.05, 0.0, 1.0); var over := Vector3(0.10 + sin(yaw) * 0.97 * float(rod.long), 0.66 - 0.247 * float(rod.long), -0.70 + cos(yaw) * 0.97 * float(rod.long)); var in_ := pow(k, 0.6); hand = Vector3(lerpf(over.x, sin(yaw) * hole * 0.6, in_), lerpf(over.y, -ice - 0.20, k), lerpf(over.z, 0.0, in_)) - point * float(rod.long)
func worn(k: float) -> void: strong = maxf(new_ * 0.25, strong - new_ * k)

# ---------------------------------------------------------------- the sums
## How far the tip is bent, as a part of the rod's length, by a load across it. At the load called `third` exactly a third.
static func bent(load_: float, third: float) -> float:
	if load_ <= 0.0: return 0.0
	var f := load_ / third; var k := 3.0 * (1.0 - SOFT / 9.0); return (-k + sqrt(k * k + 4.0 * SOFT * f * f)) / (2.0 * SOFT * f)
static func load_of(x: float, third: float) -> float: return third * 3.0 * (1.0 - SOFT / 9.0) * x / maxf(1.0 - SOFT * x * x, 0.0001)
## What the reel lets through: the drag, and the rings on top, the more the line turns over the rod.
func most_pull(moving := true) -> float: return (drag + thumb * 25.0) * exp(Tackle.RUB * (_angle if hole > 0.0 else minf(_angle, PI * 0.6))) * (1.0 if moving else Tackle.STICKY)
## How much rod and line give way under a pull.
func give(t: float) -> float: var s := sin(minf(_angle, PI * 0.5)); return float(rod.long) * bent(t * s, rod.third) * s + maxf(out, 0.05) * t * float(line.give) / new_
func _pull_for(more: float) -> float:
	if more <= 0.0: return 0.0
	var lo := 0.0; var hi := new_ * 1.4
	for i in 13:
		var m := (lo + hi) * 0.5
		if give(m) > more: hi = m
		else: lo = m
	return (lo + hi) * 0.5
## From the tip to somebody's mouth: straight, or round the lower edge of the ice. [how far, which way it leaves the rod, which way it pulls at the other end, how sharply it turns at the edge]
func path(to: Vector3) -> Array:
	var d := to - tip; var l := maxf(d.length(), 0.001)
	if hole > 0.0 and to.y < -ice and tip.y > -ice:
		var q := tip + d * ((-ice - tip.y) / d.y); var far := Vector2(q.x, q.z)
		if far.length() > hole:
			var side := Vector2(to.x, to.z).normalized() * hole; var e := Vector3(side.x, -ice, side.y); var a := e - tip; var b := to - e; var la := maxf(a.length(), 0.001); var lb := maxf(b.length(), 0.001); return [la + lb, a / la, -b / lb, (a / la).angle_to(b / lb)]
	return [l, d / l, -d / l, 0.0]
## How much line there is between the tip and the bait when it hangs at this depth.
func hanging(y: float) -> float: return tip.distance_to(Vector3(0, minf(0.0, tip.y), 0)) + maxf(0.0, -y) if tip.y > 0.0 else tip.distance_to(Vector3(0, y, 0))

# ---------------------------------------------------------------- one step
func step(dt: float) -> void:
	run = 0.0; wound = 0.0; most = 0.0; rub = 0.0; var h := dt / SUB; var from := was_tip; place(); var to := tip; lift = (to.y - from.y) / dt
	for i in SUB:
		tip = from.lerp(to, float(i + 1) / SUB)
		if who: _fight(h)
		elif hole <= 0.0: _open_water(h)
		else: _hang(h)
	was_tip = to; run /= dt; wound /= dt; slack = slack + dt if pull < 0.12 and who else 0.0
## Nobody there: the bait sinks, hangs, or lies on the bottom. It is so light that it simply goes where the line lets it.
func _hang(h: float) -> void:
	var p := path(at); _angle = point.angle_to(p[1]); var g := float(bait.g) / 1000.0 * 9.8 * 0.9; var wet := at.y < 0.0; var v := Tackle.sink(bait.g) if wet else 3.0
	if open and not wet: at = at.move_toward(Vector3(0, -0.01, 0) if tip.y > 0.0 else tip + Vector3.DOWN * 0.1, v * h); out = tip.distance_to(at); pull = 0.0; bend = 0.0; vel = Vector3.ZERO; return
	if crank > 0.0: var w: float = crank * float(rod.turns) * float(rod.gain) * h; out = maxf(0.12, out - w); wound += w
	var home := Vector3(0, 0, 0) if tip.y > 0.0 else Vector3(tip.x, 0, tip.z); var reach := out - tip.distance_to(home) if tip.y > 0.0 and out > tip.distance_to(home) else -1.0
	if reach < 0.0: at = at.lerp(tip + Vector3.DOWN * out, 1.0 - exp(-20.0 * h)); pull = g; ground = false
	else: # in the water, straight under the hole
		at.x = lerpf(at.x, home.x, 1.0 - exp(-6.0 * h)); at.z = lerpf(at.z, home.z, 1.0 - exp(-6.0 * h)); var low := maxf(-reach, -deep) if not open else -deep; var free := v * h
		if at.y > low: at.y = maxf(low, at.y - free)      # it sinks
		if not open and at.y < -reach: at.y = -reach      # lifted
		ground = at.y <= -deep + 0.005; if open: out = tip.distance_to(home) - at.y
		pull = g if not ground and -at.y >= reach - 0.01 and not open else (0.0 if not open else g * 0.1)
	pull = maxf(0.0, pull + tug.y * -1.0) if pull > 0.0 or tug.y < 0.0 else 0.0; most = maxf(most, pull); bend = float(rod.long) * bent(pull, rod.third); vel = Vector3.ZERO
## Let go: off it flies, so high and so far to the side. What the air and the wind leave of it is worked out on the way.
func throw(v: float, up: float, aside: float) -> void: flying = true; open = true; vel = Vector3(sin(aside) * cos(up), sin(up), cos(aside) * cos(up)) * v; at = tip
func _open_water(h: float) -> void:
	_angle = point.angle_to((at - tip).normalized()); var g := float(bait.g) / 1000.0; var rig_: String = bait.get("rig", "lure"); var was := at
	if flying:
		var w := vel - wind; vel += (Vector3.DOWN * 9.8 - w * w.length() * Tackle.air(bait.g)) * h; at += vel * h; if at.z > wide: at.z = wide; vel.z = 0.0      # a finger on the spool stops it short of the other side
		out = tip.distance_to(at); pull = 0.05; if at.y <= 0.0: at.y = 0.0; flying = false; flt = at; vel = Vector3.ZERO; out += 0.3; speed = 0.0
		return
	if crank > 0.0: var w: float = crank * float(rod.turns) * float(rod.gain) * pow(clampf(1.0 - pull / float(rod.winch), 0.0, 1.0), 2.0) * h; out = maxf(0.5, out - w); wound += w
	var hangs := flt if rig_ == "float" else at; var d := tip.distance_to(hangs); if open: out = maxf(out, d + 0.15)
	if snag: # round a stone. Nothing moves but the rod
		pull = _pull_for(d - out); if pull > most_pull(): out = d - give(most_pull()); pull = most_pull()
		most = maxf(most, pull); bend = float(rod.long) * bent(pull * sin(minf(_angle, PI * 0.5)), rod.third); speed = 0.0; return
	var tight := d > out; var to := (tip - hangs).normalized(); var moved := (d - out) if tight else 0.0
	match rig_:
		"float":
			if tight: flt += to * moved; flt.y = maxf(0.0, flt.y) if Vector2(flt.x, flt.z).length() < 1.6 else 0.0
			flt += drift * h; flt.z = clampf(flt.z, 0.9, wide); var low := flt + Vector3.DOWN * minf(float(bait.get("under", 1.0)), deep - 0.05); at.x = lerpf(at.x, low.x, 1.0 - exp(-2.5 * h)); at.z = lerpf(at.z, low.z, 1.0 - exp(-2.5 * h)); at.y = maxf(low.y, at.y - Tackle.sink(2.0) * h) if at.y > low.y else low.y
			pull = (0.06 + 0.5 * speed * speed) if tight else 0.0
		"lead":
			if tight and moved > 0.0 and (_pull_for(moved) > g * 9.8 * 0.55 or at.y > -deep + 0.1): at += to * moved
			at.y = maxf(-deep, at.y - 1.5 * h) if Vector2(at.x, at.z).length() > 1.2 else at.y; pull = minf(_pull_for(maxf(0.0, d - out)), g * 9.8 * 0.8) if d > out else 0.0
		_: # a spoon sinks when it is left alone, holds its depth at a walking pace, and comes up when it is wound fast
			if tight: at += to * moved
			if Vector2(at.x, at.z).length() > 1.0: at.y = clampf(at.y - Tackle.sink(bait.g) * 0.55 * h * (1.0 - clampf(speed / 1.5, 0.0, 1.0)), -deep, 0.0)
			pull = g * 9.8 * 0.25 + 0.45 * speed * speed if tight else 0.0
	at.z = maxf(at.z, 0.35); speed = lerpf(speed, at.distance_to(was) / h, 1.0 - exp(-6.0 * h)); ground = at.y <= -deep + 0.02 and rig_ != "float"; pull = pull + maxf(0.0, -tug.y) if tight or tug.y < 0.0 else pull; most = maxf(most, pull); bend = float(rod.long) * bent(pull * sin(minf(_angle, PI * 0.5)), rod.third); vel = Vector3.ZERO
## Somebody has it. Two springs and a fish between them.
func _fight(h: float) -> void:
	var p := path(at); _angle = point.angle_to(p[1]); _down = p[1]; _up = p[2]
	if crank > 0.0: var w: float = crank * float(rod.turns) * float(rod.gain) * pow(clampf(1.0 - pull / float(rod.winch), 0.0, 1.0), 2.0) * h; out = maxf(0.10, out - w); wound += w
	if open and thumb <= 0.0: out = maxf(out, p[0] - give(0.35))
	var t := _pull_for(float(p[0]) - out); var top := most_pull(_slipping)
	if t > top: # the drag gives way. The spool has to get going first, so a sudden jerk is felt before it does
		_slipping = true; top = most_pull(); var want := (float(p[0]) - give(top)) - out; var can := (run_speed + 260.0 * h) * h; var s := clampf(want, 0.0, can); out += s; run_speed = s / h; run += s; t = _pull_for(float(p[0]) - out)
	else: _slipping = false; run_speed = 0.0
	pull = t; most = maxf(most, t); if p[3] > 0.05: var v := vel.length(); var k: float = t * float(p[3]) * (0.25 + v); rub += k * h; worn(k * h * 0.00009 * float(line.get("thin", 1.0)))
	if t > strong: broke = true; return
	bend = float(rod.long) * bent(t * sin(minf(_angle, PI * 0.5)), rod.third)
	var f := who; var acc := (f.push() + _up * t - vel * vel.length() * f.slick) / (f.kg * 1.2); if f.air: acc = Vector3.DOWN * 9.8 + _up * t / f.kg
	vel += acc * h; vel = vel.limit_length(f.top * 1.3); at += vel * h; if f.air and at.y < 0.0 and vel.y < 0.0: f.air = false; vel *= 0.4; f.go("run", 0.8)
	if not f.air: _walls(f)
var run_speed := 0.0
## The bottom, the ice, and the sides of the hole.
func _walls(f: Fighter) -> void:
	if at.y < -deep + f.long * 0.2: at.y = -deep + f.long * 0.2; vel.y = maxf(0.0, vel.y)
	if hole <= 0.0: # the sea is wide, but there is a wall at your feet
		if at.z < 0.9: at.z = 0.9; vel.z = maxf(0.0, vel.z)
		if at.z > wide + 25.0: at.z = wide + 25.0; vel.z = minf(0.0, vel.z); if f.act == "run": f.go("rest", 2.0)
		if absf(at.x) > wide * 0.7 + 6.0: at.x = signf(at.x) * (wide * 0.7 + 6.0); vel.x = 0.0; if f.act == "run": f.go("rest", 2.0)
		at.y = minf(at.y, 0.0); return
	var r := Vector2(at.x, at.z); if r.length() > room: var n := r.normalized(); at.x = n.x * room; at.z = n.y * room; var w := vel.x * n.x + vel.z * n.y; if w > 0.0: vel -= Vector3(n.x, 0, n.y) * w; f.goal = Vector3(-n.y, 0, n.x) * (1.0 if f.goal.dot(Vector3(-n.y, 0, n.x)) > 0.0 else -1.0); if f.act == "run": f.go("rest", 2.2)      # the reeds. It stops to think
	if hole <= 0.0: return
	var lid := -ice - f.long * 0.10
	if at.y > lid:
		if r.length() < hole: # its head is in the hole
			at.y = minf(at.y, 0.02); if at.y > -ice: var c := r.limit_length(hole * 0.45); at.x = c.x; at.z = c.y; vel.x *= 0.5; vel.z *= 0.5
		else: at.y = lid; vel.y = minf(0.0, vel.y)

# ---------------------------------------------------------------- at the other end
## A fish on a line: how strong, how tired, and what it has in mind.
class Fighter:
	var kind := ""; var cm := 20.0; var kg := 0.2; var long := 0.2; var force := 4.0; var top := 3.0; var slick := 1.0; var wind := 8.0; var lasts := 15.0
	var fuel := 1.0; var will := 1.0; var act := "mouth"; var t := 0.0; var head := Vector3.DOWN; var goal := Vector3.DOWN; var work := 0.0; var air := false; var shown := false; var shake := 0.0; var runs := 0; var hold := 0.0; var best := 0.0; var set_t := 0.0; var age := 0.0; var loose := 0.0; var seen_t := 0.0
	var struck := false; var sip := Vector3.ZERO; var need := 3.0; var tear := 8.0; var q: Dictionary; var r := RandomNumberGenerator.new(); var _ph := 0.0
	func _init(kind_: String, cm_: float, seed_ := 1, hook := 1.0) -> void:
		kind = kind_; cm = cm_; q = Tackle.FISH[kind]; r.seed = seed_; kg = Tackle.weight(kind, cm); long = cm / 100.0; force = Tackle.force(kind, kg); top = maxf(0.25, Tackle.speed(kind, cm)); slick = force / (top * top); wind = Tackle.sprint(kg); lasts = Tackle.fight(kg) * float(q.get("lasts", 1.0)); kg = maxf(kg, 0.03)
		var m: Array = Tackle.MOUTH["hard" if cm >= float(q.get("hard", 999.0)) else q.mouth]; need = float(m[0]) * (0.6 + 0.4 * hook) * clampf(0.45 + cm / 55.0, 0.5, 1.3); tear = float(m[1]) + float(m[2]) * kg
	## Tired enough to be led by the nose. The very small ones always are.
	func tame(quay := false) -> bool: return will < 0.34 or kg < 0.06 or quay and kg < 0.45 and act != "run" and will < 0.8      # from a wall the light ones are simply swung in
	## What its tail does right now.
	func push() -> Vector3: return sip if act == "mouth" else head * force * work + Vector3(sin(_ph), 0, cos(_ph * 0.7)) * force * shake * 0.8
	func _way(s: LineSim, down: float, side: float) -> Vector3:
		var o := Vector3(s.at.x, 0, s.at.z); if o.length() < 0.25: o = Vector3(r.randf_range(-1, 1), 0, r.randf_range(-1, 1))
		o = o.normalized().rotated(Vector3.UP, r.randf_range(-0.9, 0.9)); return (o * maxf(side, 0.05) + Vector3.DOWN * down * (1.0 if s.at.y > -s.deep + 0.5 else 0.05)).normalized()
	func go(what: String, secs := 0.0) -> void: act = what; t = secs
	## Once a step. What it does next follows from how tired it is, how hard it is held, and how near the light it has come.
	func think(s: LineSim, dt: float) -> void:
		age += dt; t -= dt; _ph += dt * 24.0; var run_: Array = q.run; var held := clampf(s.pull / maxf(force, 0.01), 0.0, 2.0); shake = move_toward(shake, 0.0, dt * 2.0)
		if act == "mouth": work = 0.0; return
		will = maxf(0.0, will - dt / lasts * (0.30 + 0.70 * minf(held, 1.3)) * (0.7 + 0.6 * work)); var near := Vector2(s.at.x, s.at.z).length() < (1.1 if s.hole > 0.0 else 4.0) and s.at.y > -1.2 - s.ice
		match act:
			"start": work = 1.0; fuel -= dt / wind; if t <= 0.0: go("run", r.randf_range(0.5, 1.0) * wind)
			"run":
				work = (0.35 + 0.65 * will) * clampf(fuel * 4.0, 0.0, 1.0); fuel = maxf(0.0, fuel - dt / wind * work); if t <= 0.0 or fuel <= 0.03: runs += 1; go(["shake", "rest"][int(r.randf() > 0.55)], r.randf_range(0.5, 1.4))
			"shake": work = 0.25 * will; shake = 0.35 + 0.65 * will; fuel = maxf(0.0, fuel - dt / wind * 0.3); if t <= 0.0: go("rest", r.randf_range(0.8, 2.0) + (1.0 - will) * 1.5)
			"rest":
				work = 0.008 + minf(0.24 * will, held * 0.7); fuel = minf(1.0, fuel + dt / (wind * 1.6) * (0.25 + 0.75 * will))
				if t <= 0.0 and fuel > 0.30 and will > 0.10: goal = _way(s, run_[0], run_[1]); go("run", r.randf_range(0.35, 1.0) * wind * (0.3 + 0.7 * will))
				elif t <= 0.0: goal = _way(s, 0.1, 0.6); t = r.randf_range(1.0, 2.2); if will > 0.12 and r.randf() < 0.5: go("circle", r.randf_range(1.0, 2.4))
			"circle": work = 0.018 + minf(0.30 * will, held * 0.8); goal = goal.rotated(Vector3.UP, dt * 2.2); fuel = minf(1.0, fuel + dt / (wind * 3.5)); if t <= 0.0: go("rest", r.randf_range(0.6, 1.5))
		seen_t -= dt; if near and act != "run" and will > 0.22 and fuel > 0.22 and seen_t <= 0.0 and kg > 0.06: shown = true; goal = _way(s, run_[0] + 0.3, run_[1]); go("run", (0.20 + 0.5 * will) * wind); seen_t = 1.5 + 3.0 * (1.0 - will)      # it has seen the light, and you. Off again, a little shorter each time
		if will <= 0.04: work = 0.05; shake = 0.0
		if act == "run" and s.hole <= 0.0 and q.get("leaps", false) and s.at.y > -0.8 and will > 0.35 and fuel > 0.3 and s.leapt < 4 and r.randf() < dt * 1.6: air = true; s.leapt += 1; s.at.y = 0.02; s.vel = (Vector3(s.vel.x, 0, s.vel.z).limit_length(1.2) + Vector3.UP * minf(4.4, 2.2 + top * 0.35)); return
		if air: shake = 1.0; return
		if s.hole > 0.0 and s.at.y > -s.ice - 0.25 and act == "run": head = _turn(head, (goal * 0.2 + Vector3.DOWN).normalized(), dt * 9.0)      # out of the hole there is only one way
		# it turns its head where it wants, and a pull from the side turns it, too
		head = _turn(head, goal, dt * 3.4 * (0.3 + will)); if held > 0.5: head = _turn(head, s._up, dt * 1.4 * (held - 0.5) * (1.35 - will))
	static func _turn(a: Vector3, b: Vector3, by: float) -> Vector3:
		var w := a.angle_to(b); if w < 0.001: return b
		return (a.slerp(b, minf(1.0, by / w)) if w < 3.0 else (a + b.cross(Vector3.UP + Vector3.RIGHT * 0.1).normalized() * 0.2)).normalized()
	## The hook: how well it sits comes from how hard the strike was. Then slack lets it fall out (there is no barb), and too much force tears a soft lip.
	func hooked(s: LineSim, dt: float) -> String:
		if act == "mouth":
			if s.most > maxf(need * 0.45, sip.length() * (1.7 if s.hole > 0.0 else 1.3)) or struck and s.most > need * 0.45: best = s.most; set_t = 0.40; goal = _way(s, q.run[0], q.run[1]); head = goal; go("start", r.randf_range(0.3, 0.6)); return "hooked"
			return ""
		if set_t > 0.0:
			set_t -= dt; best = maxf(best, s.most); hold = clampf(best / need, 0.15, 1.0) * (0.5 if best > tear * 1.5 else 1.0)
			return "set" if set_t <= 0.0 else ""
		if s.slack > 0.30 and not air: loose += dt; hold -= dt * (0.55 - 0.40 * hold) * (1.0 + shake * 2.0) * float(q.get("slip", 1.0))
		if air and s.pull > need * 0.35: hold -= dt * 0.35      # it throws its head about in the air: on a tight line that gets the hook loose. So give it a little line then
		if s.most > tear: hold -= dt * (s.most / tear - 1.0) * 1.6
		return "off" if hold <= 0.0 else ""
