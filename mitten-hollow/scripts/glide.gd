class_name Glide
extends Node3D
## What somebody has under their feet on Grandfather Hill, and how it goes: a sled, a snowboard or a pair of skis. It hangs on the child who rides it.
##   Sled   heavy and patient. Slides wide round the bends, forgives everything, and is hard to stop
##   Board  stands sideways, leans into long curves, jumps highest, spins best, and can butter: press nose or tail into the snow and turn on it
##   Skis   the sharpest edge and the quickest tuck. Turns when you think of it
## Nobody gets hurt: whoever meets a tree sits in the snow for a moment, laughs, and goes on.

const KINDS := ["sled", "board", "skis"]
const HOW := {
	"sled": {"name": "Sled", "say": "Heavy and patient. Hold on.", "grip": 7.0, "hold": 1.2, "keep": 0.35, "rub": 0.030, "drag": 0.0054, "turn": 1.25, "hop": 2.5, "spin": 2.6},
	"board": {"name": "Snowboard", "say": "Long curves, high jumps.", "grip": 13.0, "hold": 2.5, "keep": 0.75, "rub": 0.033, "drag": 0.0058, "turn": 1.75, "hop": 4.0, "spin": 6.6},
	"skis": {"name": "Skis", "say": "Quick feet, sharp turns.", "grip": 17.0, "hold": 4.0, "keep": 0.80, "rub": 0.028, "drag": 0.0057, "turn": 2.1, "hop": 3.4, "spin": 5.8}}
const G_ := 10.3; const FLOAT := 7.6      # what pulls you down the hill, and what pulls you out of the air: a little less, so that there is time for something
var who: Kid; var kind := "skis"; var yaw := 0.0; var v := Vector3.ZERO; var vy := 0.0; var air := false; var held := false      # held: waiting at the start
var steer := 0.0; var low := 0.0; var lean := 0.0; var brake := 0.0; var tuck := false; var hop := 0.0; var _had := false; var air_t := 0.0; var spin := 0.0; var spun := 0.0; var grab := 0.0; var turned := false      # turned: riding backwards
var tumble := 0.0; var slow := 0.0; var top := 0.0; var up := Vector3.UP; var drop := 0.0; var push := 0.0; var _gear: Node3D; var _poles: Array = []; var _snow := 0.0; var _wob := 0.0; var _t := 0.0; var tumbles := 0
var tricks := Tricks.new(); var at := Vector3.ZERO      # at: where the board is; the child turns over round its own middle
var flip := 0.0; var flipv := 0.0; var held_ := 0.0; var now := ""; var grabbed: Array = []; var was_turned := false; var press := 0.0; var nose := true; var b_t := 0.0; var b_spun := 0.0; var out := false; var air_best := 0.0

static func on(k: Kid, kind_: String, yaw_: float) -> Glide:
	if k.ride: k.ride.off()
	var r := Glide.new(); r.who = k; r.kind = kind_ if kind_ in KINDS else "skis"; r.yaw = yaw_; k.add_child(r); k.ride = r; r.at = k.position; k.mode = "glide"; k.charge = -1.0; k.pack_t = -1.0; k.mug = 0.0; k.crouch = false; k.grounded = true; k.vel = Vector3.ZERO; k.vy = 0.0; r._dress(); r.up = G.world.normal(k.position.x, k.position.z)
	if k is Player: k.cam_yaw = yaw_; G.sfx.play("clink", k.position, -8.0, 0.8)
	return r
func off() -> void:
	for q: Node in _poles: if is_instance_valid(q): q.queue_free()
	who.ride = null; who.tip = 0.0; who.basis = Basis.IDENTITY; if who.mode == "glide": who.mode = "free"; who.vel = v * 0.25
	if at.distance_to(who.position) > 2.5: at = who.position      # somebody has put you elsewhere
	who.position = G.world.at(at.x, at.z); who.grounded = true; queue_free()
func _dress() -> void:
	var c: Color = who.look.get("coat", Color("c8453f")); var b: Color = who.look.get("scarf", Color("f3e6cf")); _gear = Node3D.new(); add_child(_gear); var m := G.soft_mat
	match kind:
		"sled": var s := Sled.new(); s._which = who.seat if who is Player else 2; s.paint(Goods.item(G.goods.use.sled)[5] if G.goods.use.get("sled", "") != "" and who is Player and who.seat == 0 else ""); _gear.add_child(s)
		"board": _gear.add_child(PeakBuild.board(c, b).cubes(0.03, m))
		"skis":
			for s: float in [-1.0, 1.0]: var q := PeakBuild.ski(c, b).cubes(0.026, m); q.position.x = s * 0.115; _gear.add_child(q)
			for a: Node3D in [who.arm_l, who.arm_r]: var q := PeakBuild.pole().cubes(0.024, m); q.position = Vector3(0, -0.37, -0.02); q.rotation.x = -0.75; a.add_child(q); _poles.append(q)

func speed() -> float: return v.length()
func facing() -> float: return yaw + spun + b_spun + (PI if turned else 0.0)
func buttering() -> bool: return b_t > 0.0
## One step. What the hands say: steer -1..1, pitch -1 (forward)..1, tuck, brake, hop (held down: let go and you fly), a b c d (grabs; b on the snow: butter).
func step(dt: float, c: Dictionary) -> void:
	var q: Dictionary = HOW[kind]; var w := G.world; var p := at if at.distance_to(who.position) < 2.5 else who.position; _t += dt; tumble = maxf(0.0, tumble - dt); push = maxf(0.0, push - dt); var free := tumble <= 0.0 and not held
	steer = G.damp(steer, c.get("steer", 0.0) if free else 0.0, 11.0, dt); var pitch: float = c.get("pitch", 0.0) if free else 0.0; tuck = c.get("tuck", false) and free and not buttering(); brake = G.damp(brake, 1.0 if c.get("brake", false) and free and not air and not buttering() else 0.0, 9.0, dt); var want_hop: bool = c.get("hop", false) and free
	low = G.damp(low, 1.0 if want_hop and not air else (0.75 if tuck else (0.35 if not air else 0.25)), 9.0, dt); var sp := v.length(); var f := G.fwd(yaw); var r := Basis(Vector3.UP, yaw) * Vector3.RIGHT; tricks.live = air or buttering(); tricks.tick(dt)
	if not air:
		var n := w.normal(p.x, p.z); up = up.lerp(n, 1.0 - exp(-14.0 * dt)).normalized(); var deep := _deep(p)
		if held: v = Vector3.ZERO
		else: v += Vector3(n.x, 0, n.z) * n.y * G_ * dt                                     # downhill
		if c.get("b", false) and free and kind != "sled" and sp > 2.0 and deep < 0.5 and (buttering() or b_t > -0.25): _butter(dt, pitch, q)
		elif buttering(): _set_down()
		else: b_t = minf(0.0, b_t + dt); press = G.damp(press, 0.0, 9.0, dt)
		if buttering(): # no edge in the snow: it goes wherever it was going, and turns on its nose like a coin
			v -= v.normalized() * minf(sp, (0.055 * G_ + 0.004 * sp * sp) * dt); if sp > 1.0: yaw = lerp_angle(yaw, G.yaw_of(v), 1.0 - exp(-5.0 * dt))
			lean = G.damp(lean, 0.0, 6.0, dt); _mark(dt, sp, 5.0, 0.0)
		else:
			var vf := v.dot(f); var vl := v.dot(r); var lost := minf(absf(vl), (q.grip + q.hold * absf(vl)) * dt) * signf(vl); vl -= lost
			vf = signf(vf) * sqrt(vf * vf + (2.0 * absf(vl) * absf(lost) + lost * lost) * q.keep) if absf(vf) > 0.05 else vf      # an edge turns the slide into speed again
			var rub: float = (q.rub + deep * 0.10 + (0.10 if w.on_ice(p.x, p.z) and kind != "sled" else 0.0)) * G_ + q.drag * (0.72 if tuck else 1.0) * vf * vf + brake * (6.5 if kind != "sled" else 4.0) + (5.0 if tumble > 0.0 else 0.0); vf -= signf(vf) * minf(absf(vf), rub * dt)
			if free and sp < 3.2 and (tuck or c.get("go", false)): vf += 4.6 * dt; push = 0.3             # push off: with the poles, with one foot, with both mittens
			v = f * vf + r * vl; yaw -= steer * q.turn / (1.0 + 0.045 * sp) * (1.0 + 0.5 * brake) * clampf(0.35 + sp * 0.3, 0.0, 1.0) * dt
			lean = G.damp(lean, clampf(steer * (0.10 + sp * 0.030), -0.62, 0.62), 8.0, dt); _mark(dt, sp, absf(lost) / maxf(dt, 0.001) + brake * sp, deep)
		_wob = G.damp(_wob, 0.0, 3.0, dt)
		if _had and not want_hop and hop > 0.03 and free:
			var wound := hop; var turning := b_v if buttering() else 0.0; var pressed := buttering(); if pressed: _set_down(true)
			vy = maxf(vy, 0.0); _lift(p); out = pressed; _pop(wound, pitch, turning * 0.8, q)
		hop = hop + dt if want_hop else 0.0
	else: _fly(dt, c, pitch, q)
	_had = want_hop
	# where that leads
	var want := p + v * dt; var t := w.push_out(want, 0.34); var in_ := World.within(t.x, t.z); var hit := Vector3(t.x - want.x, 0, t.z - want.z)
	if absf(in_.x - t.x) + absf(in_.y - t.z) > 0.001: hit = Vector3(in_.x - t.x, 0, in_.y - t.z); t.x = in_.x; t.z = in_.y; v = v * 0.96 + hit.normalized() * 1.5
	elif hit.length() > 0.002:
		var n := hit.normalized(); var hard := -v.dot(n); if hard > 0.0: v += n * hard * 1.25
		if hard > 6.0: _tumble(t + Vector3.UP * 0.5)
		elif hard > 2.0: v *= 0.86; _wob = 0.4; G.sfx.play("step%d" % (randi() % 5), t, -4.0, 0.7)
	for o in G.kids: if o != who and o.mode == "glide" and o.ride and absf(o.position.y - p.y) < 1.2: var d := G.flat(t - o.position); var l := d.length(); if l < 0.85 and l > 0.01: t += d / l * (0.85 - l) * 0.5; v += d / l * 1.6 * dt * 10.0      # shoulder to shoulder
	var g := w.ground(t.x, t.z)
	if air:
		vy -= FLOAT * dt; t.y = p.y + vy * dt; drop = maxf(drop, t.y - g)
		if t.y <= g: t.y = g; at = t; _land(g)
	else:
		var climb := (g - p.y) / maxf(dt, 0.001)
		if _new > 0: _new -= 1; vy = climb; t.y = g      # has only just been put here
		elif climb < vy - 2.2 and sp > 6.0: # off the lip; whoever butters over it keeps turning
			var turning := b_v * 0.8 if buttering() else 0.0; var pressed := buttering(); if pressed: _set_down(true)
			var wound := hop; _lift(p); spin = turning; out = pressed
			if wound > 0.06 and free: _pop(wound, pitch, turning, q)      # held down all the way up the ramp: it goes off by itself on the lip
			t.y = p.y + vy * dt
		else: vy = climb; t.y = g
	at = t; top = maxf(top, sp); slow = slow + dt if sp < 0.5 and not air and not held else 0.0; who.vel = Vector3(v.x, 0, v.z); who.vy = vy if air else 0.0; who.grounded = not air; who.yaw = facing(); who.tip = -lean if kind != "board" else 0.0
	_show()
## The hop. Whoever leans to one side with the button held has wound up, and starts with a swing.
func _pop(wound: float, pitch: float, turning: float, q: Dictionary) -> void:
	var power := 0.72 + 0.5 * clampf(wound / 0.55, 0.0, 1.0); vy += q.hop * power; spin = turning - steer * q.spin * (0.55 + 0.45 * power); flipv = pitch * 4.6 * (0.0 if kind == "sled" else 1.0); _idle_p = true; _idle_s = true; G.sfx.play("step%d" % (randi() % 5), at, -6.0, 0.8); if who is Player: G.pad.buzz(0.25, 0.1, 0.06, who)
const MIDDLE := 0.58; var _knees := 0.0
func _show() -> void: # the child and what is under it, leaning with the slope, turning over in the air
	var b := Basis(Quaternion(Vector3.UP, up)) if up.dot(Vector3.UP) < 0.9999 else Basis.IDENTITY; if absf(flip) > 0.001: b = b * Basis(Basis(Vector3.UP, yaw) * Vector3.RIGHT, flip) * Basis(Basis(Vector3.UP, yaw) * Vector3.BACK, 0.38 * sin(flip * 0.5) * clampf(spin * 0.25, -1.0, 1.0))
	who.basis = b; who.position = at + (b * Vector3.UP * -MIDDLE + Basis(Quaternion(Vector3.UP, up)) * Vector3.UP * MIDDLE if absf(flip) > 0.001 else Vector3.ZERO)
	var roll := -lean * 0.8 + _wob * sin(_t * 17.0) * 0.3; var dip := press * 0.27 * (-1.0 if nose != turned else 1.0); var g := Basis(Vector3.UP, facing()) * Basis(Vector3.BACK, roll) * Basis(Vector3.RIGHT, dip) * Basis(Vector3.UP, (-0.95 if steer <= 0.0 else 0.95) * brake * (1.0 if kind == "board" else 0.0))
	if air and now != "" and kind == "board": g = g * Basis(Vector3.RIGHT, {"Method": 0.5, "Nose Grab": -0.28, "Tail Grab": 0.28}.get(now, 0.0)) * Basis(Vector3.UP, 0.5 if now == "Shifty" else 0.0) * Basis(Vector3.BACK, {"Indy": 0.22, "Melon": -0.22, "Stalefish": -0.3}.get(now, 0.0))
	_knees = lerpf(_knees, (0.22 if now != "" or absf(flip) > 0.4 else 0.11) if air else 0.0, 0.25); _gear.transform = Transform3D(g, Vector3(0, press * 0.10 + _knees, 0))      # pulled up with the legs
	if kind == "skis" and _gear.get_child_count() > 1: # a wedge to brake with, wide for a spread eagle, one forward and one back for a daffy
		var wide := 0.20 if now in ["Spread Eagle", "Cossack"] else 0.0; var cross := 0.5 if now in ["Iron Cross", "Japan"] else 0.0
		for i in 2: var s := -1.0 if i == 0 else 1.0; var k := _gear.get_child(i) as Node3D; k.rotation = Vector3(0.85 * s if now == "Daffy" else 0.0, s * brake * 0.42 - s * wide * 2.4 - s * cross, 0); k.position = Vector3(s * (0.115 + 0.08 * brake + wide), 0.04 * i * signf(cross), 0.3 * s if now == "Daffy" else 0.0)

var b_v := 0.0; var _new := 3
## Weight on the nose or on the tail, the other end in the air.
func _butter(dt: float, pitch: float, q: Dictionary) -> void:
	if b_t <= 0.0: b_t = 0.0; b_spun = 0.0; b_v = 0.0; nose = pitch < 0.25; G.sfx.play("scoop", at, -8.0, 0.8); who._sqv += 1.5; if who is Player: G.pad.buzz(0.2, 0.05, 0.08, who)
	b_t += dt; if absf(pitch) > 0.5 and b_t < 0.5: nose = pitch < 0.0
	press = G.damp(press, 1.0, 10.0, dt); b_v = G.damp(b_v, -steer * q.spin * 0.95, 8.0, dt); b_spun += b_v * dt; _wob = maxf(_wob, clampf((b_t - 2.4) * 0.5, 0.0, 0.9)); if who is Player and Engine.get_physics_frames() % 6 == 0: G.pad.buzz(0.10 + 0.05 * absf(b_v), 0.0, 0.1, who)
	if b_t > 3.6: _set_down()                                                                # nobody can do that for ever
func _set_down(hop_ := false) -> void:
	var n := roundi(b_spun / PI); var slip := absf(b_spun - n * PI); var q := {"nose": nose, "half": n, "secs": b_t, "switch": turned}
	if b_t > 0.30: tricks.add(Tricks.butter_name(q), Tricks.butter_worth(q))
	if n % 2 != 0: turned = not turned
	if slip > 1.05 and not hop_: v *= 0.86; _wob = 1.0
	spun = 0.0; b_spun = 0.0; b_t = -0.35; who._sqv -= 1.5
## Leaning forward to go fast, or sitting in a bend as the ground drops away, is not a trick yet: in the air the stick has to come home once, or you wound up before the hop.
var _idle_p := false; var _idle_s := false
func _fly(dt: float, c: Dictionary, pitch: float, q: Dictionary) -> void:
	var side: float = steer; if absf(pitch) < 0.3: _idle_p = true
	elif not _idle_p: pitch = 0.0
	if absf(c.get("steer", 0.0)) < 0.3: _idle_s = true
	elif not _idle_s and air_t < 0.22: side = 0.0
	side = signf(side) * clampf((absf(side) - 0.45) / 0.25, 0.0, 1.0)      # a light push is only steering, and nobody spins by accident
	air_t += dt; var near := at.y - G.world.ground(at.x, at.z) < 1.3 and vy < 0.0; var full := TAU if kind == "sled" else PI
	spin = G.damp(spin, -side * q.spin, 6.0 if absf(side) > 0.2 else 3.0, dt); if absf(side) < 0.25 and (near or air_t > 0.8): var to := roundf((spun + spin * 0.12) / full) * full; spun = lerpf(spun, to, 1.0 - exp(-10.0 * dt)); spin = G.damp(spin, 0.0, 9.0, dt)
	elif vy < 0.0 and at.y - G.world.ground(at.x, at.z) < -vy * 0.32: var to := roundf(spun / full) * full if absf(spun) > 2.0 else 0.0; var k := 2.5 if absf(spun) > 2.0 else 11.0; spun = lerpf(spun, to, 1.0 - exp(-k * dt)); spin = G.damp(spin, 0.0, k * 1.6, dt)      # still pushing when the snow comes: a little help for who is really spinning, all of it for who never meant to
	spun += spin * dt; if kind != "sled": flipv = G.damp(flipv, pitch * 7.6, 6.0 if absf(pitch) > 0.3 else 2.0, dt) if absf(pitch) > 0.3 or absf(flip) > 0.9 and not near else G.damp(flipv, 0.0, 7.0, dt)
	if absf(pitch) < 0.3 and absf(flip) > 0.05: # helps you round the last bit, or back from the first
		var to := roundf((flip + flipv * 0.10) / TAU) * TAU; if near or absf(flip - to) < 1.0: flip = lerpf(flip, to, 1.0 - exp(-9.0 * dt)); flipv = G.damp(flipv, 0.0, 9.0, dt)
	flip += flipv * dt; var h := Tricks.holds(kind, c.get("a", false), c.get("b", false), c.get("c", false), c.get("d", false)) if air_t > 0.06 else ""
	if h != now: held_ = 0.0 if h != "" else held_; now = h
	if h != "": held_ += dt; grab += dt; if held_ > 0.16 and (grabbed.is_empty() or grabbed[-1] != h): grabbed.append(h); if who is Player: G.pad.buzz(0.0, 0.22, 0.05, who); G.sfx.play("cushion", at, -14.0, 1.3)
	lean = G.damp(lean, 0.0, 5.0, dt); up = up.lerp((Vector3.UP * 1.2 + v.normalized() * 0.22).normalized(), 1.0 - exp(-2.4 * dt)).normalized(); hop = 0.0; press = G.damp(press, 0.0, 12.0, dt)
func _deep(p: Vector3) -> float: # off the run the snow is soft
	var s := Peak.up(p); if s < 30.0 or s > 424.0: return 0.0
	var a := absf(p.x - Peak.mid(s)) - Peak.half(s) - 3.0; if Peak.in_alley(s): a = minf(a, absf(p.x - Peak.side(s)) - 3.4)
	return clampf(a / 4.0, 0.0, 1.0)
func _lift(_p: Vector3) -> void: air = true; air_t = 0.0; spun = 0.0; spin = 0.0; grab = 0.0; held_ = 0.0; now = ""; grabbed = []; drop = 0.0; flip = 0.0; flipv = 0.0; out = false; was_turned = turned; _idle_p = false; _idle_s = false; who._sqv += 2.0
func _land(g: float) -> void:
	air = false; var full := TAU if kind == "sled" else PI; var times := roundi(spun / full); var slip := absf(spun - times * full); var over := roundi(flip / TAU); var tilt := absf(flip - over * TAU); var n := G.world.normal(at.x, at.z); var hard := -vy - Vector3(v.x, 0, v.z).dot(Vector3(n.x, 0, n.z))      # how much of the fall the slope does not take away
	var clean := slip < 0.75 and tilt < 0.8; who._sqv -= clampf(hard * 0.8, 1.0, 7.0); vy = 0.0; now = ""; air_best = maxf(air_best, air_t)
	if clean and air_t > 0.32: var q := {"half": times * (2 if kind == "sled" else 1), "way": signf(spun), "flips": over, "grabs": grabbed, "held": grab, "secs": air_t, "switch": was_turned, "out": out, "kind": kind}; tricks.add(Tricks.jump_name(q), Tricks.jump_worth(q)); v += v.normalized() * clampf(Tricks.jump_worth(q) / 420.0, 0.0, 2.4) if Tricks.jump_name(q) != "" else Vector3.ZERO
	if kind != "sled" and times % 2 != 0: turned = not turned
	yaw += clampf(spun - times * full, -0.5, 0.5); spun = 0.0; flip = 0.0; flipv = 0.0
	if slip > 1.25 or tilt > 1.2: _tumble(at + Vector3.UP * 0.3)
	elif not clean: v *= 0.72; _wob = 1.0
	if air_t > 0.28: G.fx.burst(Vector3(at.x, g, at.z), Vector3.UP, clampf(0.6 + hard * 0.12, 0.6, 1.9)); G.sfx.play("hit1", at, clampf(-14.0 + hard * 1.6, -14.0, -2.0), 0.7); if who is Player: G.pad.buzz(0.2, clampf(hard * 0.09, 0.15, 0.7), 0.14, who)
func _tumble(where: Vector3) -> void:
	if tumble > 0.0 or held: return
	tumble = 1.25; tumbles += 1; v *= 0.18; who.plop = 1.15; who.giggle = 1.4; turned = false; spun = 0.0; flip = 0.0; b_t = 0.0; b_spun = 0.0; press = 0.0; tricks.lost(); G.fx.burst(where, Vector3.UP, 2.2); G.sfx.play("hit0", where, -2.0, 0.9); if who is Player: who.shake = 0.35 if not G.cfg.calm else 0.0; G.pad.buzz(0.5, 0.9, 0.25, who)

## Lines in the snow, and what flies off the edge.
func _mark(dt: float, sp: float, slide: float, deep: float) -> void:
	if sp < 0.7: return
	var p := at; var side := Basis(Vector3.UP, facing()) * Vector3.RIGHT; var n := int(sp * dt / 0.08) + 1; var wide := clampf(slide * 0.012, 0.0, 0.14); var dir := v.normalized()
	for i in n:
		var o := p - dir * sp * dt * i / n
		match kind:
			"skis": G.trails.dab(o + side * 0.115, 0.045 + wide * 0.5, 0.75); G.trails.dab(o - side * 0.115, 0.045 + wide * 0.5, 0.75)
			"board": G.trails.dab(o, 0.075 + wide, 0.75)
			_: G.trails.dab(o + side * 0.22, 0.055 + wide * 0.4, 0.7); G.trails.dab(o - side * 0.22, 0.055 + wide * 0.4, 0.7)
	_snow += (slide * 0.55 + sp * 0.16 + deep * sp * 0.6 + brake * sp * 1.2) * dt * (1.0 if G.eye_far(p) < 40.0 else 0.0); var away := Basis(Vector3.UP, yaw) * Vector3.RIGHT * (signf(v.dot(Basis(Vector3.UP, yaw) * Vector3.RIGHT)) if slide > 2.0 else (1.0 if randf() < 0.5 else -1.0))
	while _snow > 1.0:
		_snow -= 1.0; var at := p + away * 0.16 + Vector3.UP * 0.05 - dir * 0.2; G.fx.emit(Fx.POWDER, at, dir * sp * 0.42 + away * (1.2 + slide * 0.10) + Vector3.UP * (0.5 + randf() * (0.8 + slide * 0.05)), randf_range(0.35, 0.7), randf_range(0.14, 0.26) + slide * 0.006, 2.4, 1.6, 0.5, Color(1, 1, 1, 0.55))
		if randf() < 0.35: G.fx.emit(Fx.CLUMP, at, dir * sp * 0.5 + away * (1.0 + slide * 0.10) + Vector3.UP * randf_range(0.8, 2.0), 0.6, randf_range(0.03, 0.06), 9.0, 0.6)

## What the arms and legs do for every grab. (AL, AR reach forward; ALZ, ARZ sideways; LLZ, LRZ spread the legs)
const HOLD := {
	"board": {"any": {3: -0.62, 15: 1.25, 17: -0.25, 13: -1.9, 20: 0.20, 23: 0.20}, "Indy": {3: -0.66, 15: 1.15, 17: -0.15, 13: -2.1, 20: 0.22, 23: 0.22}, "Melon": {3: -0.40, 11: -0.55, 13: -0.10, 17: 2.1, 20: 0.22, 23: 0.22}, "Nose Grab": {3: -0.45, 5: 0.30, 11: 0.9, 13: -0.95, 17: 1.9, 20: 0.26, 23: 0.10}, "Tail Grab": {3: -0.45, 5: -0.30, 15: 0.9, 17: 0.95, 13: -1.9, 20: 0.10, 23: 0.26}, "Method": {3: 0.42, 11: -0.9, 13: -0.15, 17: 2.3, 20: 0.26, 23: 0.26}, "Stalefish": {3: -0.30, 15: -0.7, 17: 0.20, 13: -2.2, 20: 0.24, 23: 0.24}, "Roast Beef": {3: -0.55, 15: 1.0, 17: -0.7, 13: -2.2, 20: 0.24, 23: 0.24}, "Rocket": {3: -0.60, 5: 0.34, 11: 1.1, 13: -0.7, 15: 1.2, 17: -0.6, 20: 0.28, 23: 0.06}, "Shifty": {3: -0.12, 4: -0.55, 13: -1.5, 17: 1.5}},
	"skis": {"any": {3: -0.55, 11: 1.2, 15: 1.2, 20: 0.20, 23: 0.20}, "Spread Eagle": {3: 0.06, 11: 0.1, 15: 0.1, 13: -1.9, 17: 1.9, 21: -0.60, 24: 0.60}, "Daffy": {3: -0.10, 13: -1.5, 17: 1.5, 19: 0.95, 22: -0.85}, "Mute": {3: -0.60, 11: 1.25, 13: 0.45, 17: 2.0, 20: 0.22, 23: 0.22}, "Safety": {3: -0.50, 15: 0.9, 17: 0.25, 13: -2.0, 20: 0.22, 23: 0.22}, "Japan": {3: -0.45, 15: -0.6, 17: -0.2, 13: -2.1, 20: 0.26, 23: 0.16}, "Tail Grab": {3: 0.10, 15: -1.1, 17: 0.25, 13: -1.9, 20: 0.12, 23: 0.28}, "Cossack": {3: -0.75, 11: 1.3, 15: 1.3, 21: -0.70, 24: 0.70}, "Truck Driver": {3: -0.72, 11: 1.45, 15: 1.45, 13: -0.12, 17: 0.12, 20: 0.26, 23: 0.26}, "Iron Cross": {3: -0.08, 13: -1.57, 17: 1.57, 21: 0.14, 24: -0.14}},
	"sled": {"any": {}}}
## How the child stands on it: written over the pose by k.
func pose(p: Moves.Pose, k: float, C: Dictionary, clock: float) -> void:
	if k <= 0.0: return
	var M := Moves; var v_ := {}; var c := low; var fast := smoothstep(6.0, 15.0, v.length()); var bob := sin(clock * 9.0) * 0.012 * fast; var wob := _wob * sin(_t * 17.0)
	if kind == "sled":
		p.mix(C.sled, clock / C.sled.secs, k); p.mix(C.sled_whee, clock / C.sled_whee.secs, k * (1.0 if now != "" else 0.0)); if now in ["Superhero", "No Feet", "Nothing At All"]: p.v[M.LL] = lerpf(p.v[M.LL], -0.5 if now == "Superhero" else 0.7, k); p.v[M.LR] = lerpf(p.v[M.LR], -0.5 if now == "Superhero" else 0.7, k); p.v[M.BX] -= 0.7 * k if now == "Superhero" else 0.0
		p.v[M.Y] += 0.20 * k; p.v[M.BX] += (-0.16 * c + 0.10 * brake) * k; return
	if kind == "skis":
		v_ = {M.Y: 0.05 - 0.15 * c + bob, M.X: 0.0, M.Z: 0.02, M.BX: -0.16 - 0.34 * c, M.BY: 0.0, M.BZ: 0.14 * lean + 0.12 * wob, M.HX: 0.14 + 0.32 * c, M.HY: -0.35 * steer, M.HZ: 0.10 * lean, M.AL: 0.55 + 0.55 * c, M.AR: 0.55 + 0.55 * c, M.ALZ: -0.42 + 0.30 * (0.75 if tuck else 0.0), M.ARZ: 0.42 - 0.30 * (0.75 if tuck else 0.0), M.LL: 0.16 * c, M.LR: 0.16 * c, M.LLY: 0.12 * c, M.LRY: 0.12 * c, M.LLZ: -0.05 - 0.14 * brake - 0.10 * lean, M.LRZ: 0.05 + 0.14 * brake - 0.10 * lean}
		if push > 0.0: var s := sin(clock * 8.0); v_[M.AL] = 0.9 + 0.7 * s; v_[M.AR] = v_[M.AL]; v_[M.BX] = -0.30 - 0.14 * s
	else:
		v_ = {M.Y: 0.05 - 0.15 * c + bob, M.X: 0.0, M.Z: 0.0, M.BX: -0.10 - 0.22 * c - lean * 0.85 + 0.16 * brake, M.BY: -1.30, M.BZ: 0.10 * wob, M.HX: 0.10 + 0.15 * c, M.HY: 1.12, M.HZ: 0.0, M.AL: 0.25 + 0.3 * c, M.AR: 0.25 + 0.3 * c, M.ALZ: -0.95 - 0.25 * sin(clock * 2.3) * (1.0 - c), M.ARZ: 0.95 + 0.25 * sin(clock * 2.0) * (1.0 - c), M.LL: 0.0, M.LR: 0.0, M.LLY: 0.10 * c, M.LRY: 0.10 * c, M.LLZ: -0.34 - 0.10 * c, M.LRZ: 0.34 + 0.10 * c}
		if turned: v_[M.HY] = -1.12
	if buttering() or press > 0.05: # all the weight over one end
		var to := press * (1.0 if nose != turned else -1.0); if kind == "board": v_[M.BZ] += 0.34 * to; v_[M.Y] -= 0.05 * press; v_[M.LLY] = 0.14 * press * (1.0 if to > 0.0 else 0.0) + 0.05; v_[M.LRY] = 0.14 * press * (1.0 if to < 0.0 else 0.0) + 0.05; v_[M.ALZ] = -1.25 - 0.3 * to; v_[M.ARZ] = 1.25 - 0.3 * to
		else: v_[M.BX] -= 0.30 * to; v_[M.ALZ] = -1.1; v_[M.ARZ] = 1.1
	if air:
		v_[M.LLY] = 0.10 + 0.08 * c; v_[M.LRY] = v_[M.LLY]; v_[M.ALZ] -= 0.35; v_[M.ARZ] += 0.35; if absf(flip) > 0.4: v_[M.LLY] = 0.20; v_[M.LRY] = 0.20; v_[M.Y] += 0.03
		if now != "": var h: Dictionary = HOLD[kind].get(now, HOLD[kind].any); for ch: int in h: v_[ch] = h[ch]
	for ch: int in v_: p.v[ch] = lerpf(p.v[ch], v_[ch], k)
