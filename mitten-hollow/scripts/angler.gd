class_name Angler
extends RefCounted
## One of you with a rod. What it looks like is fish_show.gd; the sums are line_sim.gd; the numbers tackle.gd. There are two ways, and each of you has their own:
##
## Real   the whole thing. Drill, skim, let the bait down, lift and wait, feel the bite, strike, and then a fish that has its own ideas.
##        stick: the rod (back lifts it, forward lowers it, to the side leads)     throw: wind     pack: let line out     interact: strike     run, wall: drag looser, tighter
## Calm   one button and one stick. The game sees to drag, strike and depth, the line holds, and the fish always comes.
##
## ready, aim, fly, wait, bite, reel, leap: Calm.     drill, skim, tie: work with your hands.     swing, down, fight: Real.     up, hold, water, free, pack: both, once somebody is out.

const LEAPS := [0.64, 0.30]; const WINDOW := [1.6, 2.6, 1e9]      # Calm: how much line is out when it bolts; how long a bite waits for you, the first, second and third time
const ICE := 0.30; const A_TURN := 0.022      # S: a sharp hand auger goes 1.5 to 3 cm a second, two turns or so. 30 cm of ice carries everybody here three times over
const AIR := 10.0                # S: seconds out of the water that do a fish no harm

var p: Player; var spot: Dictionary; var i := 0; var real := true; var act := "ready"; var t := 0.0; var took := 0.0
var on := false; var was := true; var press := false; var mv := Vector2.ZERO; var out_ := false; var strike := false; var click := 0; var away := 0.0      # the hands, read by Fishing.hands
var kind := ""; var cm := 0.0; var grams := 0.0; var art := 0; var new := false; var big := false; var hooked_well := 0.0; var stays := false; var free_ := true      # who it is, and whether it comes home with you
# Calm
var power := 0.0; var band := 0; var side := 0.0; var f := Vector3.ZERO; var from := Vector3.ZERO; var to := Vector3.ZERO; var leap := 0; var due := 0.0; var nibs := 0; var jigs := 0; var miss := 0; var gone := Vector3.ZERO
var d := 1.0; var pull := 0.0; var pull_to := 1.0; var pull_t := 0.0; var strain := 0.0; var lean := 0.0; var slack := false; var late := 0.0; var helped := 0.0; var hush := 0.0; var crank := 0.0
# Real
var s: LineSim; var pitch := 0.15; var yaw := 0.0; var flick := 0.0; var set_ := "all"; var bare := false      # the sums; where the rod points; a strike under way; which ready-made set; and whether somebody has eaten the bait
var look := {}; var come := 6.0; var stir := 0.0; var still := 0.0; var nobody := 0.0; var _low := 0.0; var _ticks := 0.0; var fight := 0.0; var deepest := 0.0      # who is looking at it: {kind, cm, like, phase, taps, gap}; when the next one comes; how much it moves; how long it has hung still
var cut := 0.0; var turned := 0.0; var _stick := NAN; var scoops := 0; var air := 0.0; var rest := 0.0; var tied := 0.0

func _init(p_: Player, spot_: Dictionary, i_: int, real_: bool, set__: String) -> void: p = p_; spot = spot_; i = i_; real = real_; set_ = Tackle.set_for(set__, not spot_.down); _rig()
func _rig() -> void:
	var q: Dictionary = Tackle.SETS[set_]; s = LineSim.new(); s.deep = spot.get("deep", 4.0); s.high = Fishing.seat(spot, i).y - Fishing.hole(spot, i).y; s.wide = spot.get("wide", float(spot.get("far", 5.0)) * 3.5); var blow: float = G.world.air.wind * 1.9; s.wind = _wind_here(Vector3(0.35, 0, 0.94) * blow); s.ice = ICE if spot.down else 0.0; s.hole = 0.10 if spot.down else 0.0; s.hold_it(pitch, yaw); s.rig(q.rod, q.line, q.bait); s.drag *= float(q.get("drag", 1.0)); bare = false      # braid holds far more than a soft lip, so the drag starts lower
## The wind comes in from the sea, over the heads of the waves.
func _wind_here(v: Vector3) -> Vector3: var y := Fishing.seat_yaw(spot, i); return Vector3(v.dot(G.fwd(y).cross(Vector3.UP)), 0, v.dot(G.fwd(y)))
func go(what: String) -> void: act = what; t = 0.0; press = false
func sitting() -> bool: return spot.seats[i].get("sit", false)
func fwd() -> Vector3: return G.fwd(p.yaw)
func right() -> Vector3: return G.fwd(p.yaw).cross(Vector3.UP)
## The middle of the water this one fishes in: a hole of their own, or what everybody shares.
func water() -> Vector3:
	if spot.down or not real: return Fishing.hole(spot, i)
	var o := Fishing.seat(spot, i); return Vector3(o.x, Fishing.hole(spot, i).y, o.z)      # the sums count from your own feet there
## From the sums to the world: they count from the hole, to the right, up, and away from whoever sits there.
func w(v: Vector3) -> Vector3: return water() + right() * v.x + Vector3.UP * v.y + fwd() * v.z
func open() -> bool: return not spot.down or G.fish.drilled(spot, i)
func say(t_: String, secs := 3.0, now := false) -> void: G.ui.toast(t_, secs, now)
func play(n: String, at: Vector3, db := 0.0, pitch_ := 1.0) -> void: G.sfx.play(n, at, db, pitch_)
func buzz(weak: float, strong: float, secs: float) -> void: G.pad.buzz(weak, strong, secs, p)

# ---------------------------------------------------------------- one step
func step(dt: float) -> void:
	t += dt; took += dt; press = on and not was; was = on; var own := not G.snap.up(p)
	match act:
		"ready": _ready_(dt)
		"drill": _drill(dt)
		"skim": _skim(dt)
		"tie": _tie(dt)
		"swing": _swing(dt)
		"down": _down(dt, own)
		"fight": _fight(dt, own)
		"aim", "fly", "wait", "bite", "reel", "leap": _calm(dt, own)
		"up": if t > 0.95: go("hold"); G.fish.met(self)
		"hold": _hold(dt, own)
		"water": _water(dt)
		"free": if t > (2.0 if spot.down else 2.9): G.fish.view.bare(self); _again()
		"pack": _pack()
	p.look_at_p = G.fish.view.eyes_at(self); hush = move_toward(hush, 1.0 if act == "wait" and t > due - 1.0 or act == "down" and look.get("phase", "") in ["nibble", "take"] else 0.0, dt * 1.6)
	on = false; mv = Vector2.ZERO; out_ = false; strike = false; click = 0
func _again() -> void:
	go("ready"); was = true; look = {}; come = 5.0; s.who = null; kind = ""
	if s.broke or s.strong < s.new_ * 0.6: go("tie"); tied = 0.0
	elif G.fish.rumour_due(self): G.fish.rumour_to(self)
func _ready_(dt: float) -> void:
	if not open(): go("drill"); cut = 0.0; G.fish.teach(self, "drill"); return
	away = away + dt if mv.length() > 0.5 and not on and t > 0.3 else 0.0; if away > 0.18: G.fish.rise(p); return
	if real:
		if not spot.down:
			G.fish.teach(self, "throw"); pitch = move_toward(pitch, 0.35, dt * 3.0); yaw = move_toward(yaw, 0.0, dt * 2.0); s.hold_it(pitch, yaw); s.place(); s.pull = 0.0; s.bend = 0.0; if press: go("swing")
			return
		G.fish.teach(self, "sink"); if press or out_ and t > 0.25: go("down"); s.reset(); s.open = true; come = randf_range(3.5, 7.0); nobody = 0.0; deepest = 0.0; play("plop", water(), -12.0, 1.3)
	elif press: go("aim"); power = 0.0; band = 0; side = 0.0

# ---------------------------------------------------------------- work
## The auger turns with the stick, round and round, or by itself while you hold the button.
func _drill(dt: float) -> void:
	var by := 0.0; if mv.length() > 0.6: var a := mv.angle(); by = absf(wrapf(a - _stick, -PI, PI)) / TAU if not is_nan(_stick) else 0.0; _stick = a; by = minf(by, dt * 2.6)
	else: _stick = NAN
	if on: by = maxf(by, dt * 1.25)
	var old := turned; turned += by; cut += by * A_TURN * (1.0 if real else 1.6); var at_ := water()
	if by > 0.0:
		if int(turned * 2.0) != int(old * 2.0): play("auger%d" % (randi() % 2), at_, -9.0, randf_range(0.55, 0.75)); buzz(0.12, 0.10, 0.06)
		if randf() < dt * 30.0: G.fx.emit(Fx.CLUMP, at_ + Fx.rnd(0.08) + Vector3.UP * 0.08, Vector3(randf_range(-0.8, 0.8), randf_range(0.5, 1.3), randf_range(-0.8, 0.8)), 0.7, randf_range(0.02, 0.045), 7.0, 0.8, 0.0, Color("dcedf6"))
	if mv.length() > 0.5 and not on and by < dt * 0.2 and t > 0.5: away += dt; if away > 0.8: G.fish.rise(p); return
	if by >= dt * 0.2: away = 0.0
	if cut >= ICE: go("skim"); scoops = 0; G.fish.drill(spot, i); G.fish.view.splash(at_, 0.7); play("splash", at_, -7.0, 0.9); buzz(0.3, 0.6, 0.18); G.fish.teach(self, "skim")
## Chips and slush have to come out, or the bait lies on them. Three spoonfuls.
func _skim(dt: float) -> void:
	if t > 0.55 and (on or not real): scoops += 1; t = 0.0; var at_ := water(); play("ladle", at_, -6.0, randf_range(0.9, 1.15)); buzz(0.15, 0.0, 0.06); for k in 9: G.fx.emit(Fx.CLUMP, at_ + Fx.rnd(0.06) + Vector3.UP * 0.25, right() * randf_range(0.6, 1.3) + Vector3.UP * randf_range(0.8, 1.5), 0.8, randf_range(0.02, 0.04), 7.5, 0.5, 0.0, Color("d4e8f2"))
	if scoops >= 3 and t > 0.3: play("done", at_hole(), -14.0, 1.3); _again()
	var _d := dt
func at_hole() -> Vector3: return water()
## Wet the knot before you pull it tight, or it gets hot and weak. Then everything is new: hooks and line never run out.
func _tie(dt: float) -> void:
	if t < 0.3: G.fish.teach(self, "tie")
	tied += dt * (1.0 if on or not real else 0.0); if tied > 1.5: _rig(); play("clink", p.position, -12.0, 1.4); buzz(0.2, 0.0, 0.08); _again()

# ---------------------------------------------------------------- Real: a throw
const BACK := 0.55; const OVER := 0.38      # seconds: until the rod is all the way back, and then over your shoulder to the front
## Hold, and the rod goes back and then comes over by itself. Let go as it passes your ear: too early and it goes up like a lark, too late and it slaps the water.
func _swing(dt: float) -> void:
	var old := t - dt; var u := clampf((t - BACK) / OVER, 0.0, 1.0); pitch = lerpf(0.35, 2.35, smoothstep(0.0, BACK, t)) if t < BACK else lerpf(2.35, 0.15, u); yaw = move_toward(yaw, clampf(-wrapf(p.cam_yaw - p.yaw, -PI, PI) + mv.x * 0.35, -0.75, 0.75), dt * 2.5); s.hold_it(pitch, yaw); s.place(); s.bend = float(s.rod.long) * 0.30 * sin(PI * u)
	if old < BACK and t >= BACK: play("swish", p.position, -10.0, 1.2)
	if on and u < 1.0: return
	var v := Tackle.leaves(s.rod, s.bait.g); var up := Tackle.lets_go(u) if t >= BACK else 0.6; v *= Tackle.swung(u) if t >= BACK else 0.20 + 0.45 * t / BACK      # before the rod comes over, it is only flicked out
	s.who = null; s.broke = false; s.snag = false; s.leapt = 0; s.throw(v, up, yaw); _edge = _shore(); _wet = Vector3(0, 0, _edge); bail = true; look = {}; bare = false; come = randf_range(2.0, 5.0); nobody = 0.0; deepest = 0.0; stir = 0.0; still = 0.0; p.act_out("throw" if Moves.kid.has("throw") else "point"); play("swish", p.position, -7.0, 0.9); buzz(0.2, 0.0, 0.06); thrown = u; go("down")
var bail := false; var thrown := 0.0; var landed := 0.0

# ---------------------------------------------------------------- Real: nobody on it yet
## Where the rod goes. A push or a pull of the stick moves it as fast as the thumb does; keys move it at an even pace. A strike is a jerk.
func _rod(dt: float) -> void:
	var cam := Basis(Vector3.UP, p.cam_yaw - p.yaw) * Vector3(mv.x, 0, mv.y); var back := clampf(cam.z, -1.0, 1.0); var aside := clampf(cam.x, -1.0, 1.0); var quick := 7.0 if p.dev >= 0 or p.dev == Player.ANY and G.main.using_pad else 3.0; if not spot.down: quick *= 0.6      # a long rod
	if strike and flick <= 0.0 and (act != "fight" or spot.down and _low <= 0.0): flick = 0.26; play("swish", p.position, -13.0, 1.5)
	flick = maxf(0.0, flick - dt); var want := 0.15 + (back * 1.05 if back > 0.0 else back * 1.43) if spot.down else 0.35 + back * 0.95; var calm := 1.0 - 0.65 * float(act == "fight" and s.pull < 1.0 and want < pitch)      # nobody drops the rod on a slack line
	pitch = move_toward(pitch, minf(1.25, pitch + 1.0) if flick > 0.0 else want, dt * (9.0 if flick > 0.0 else quick * calm)); yaw = move_toward(yaw, aside * (0.8 if spot.down else 1.15), dt * quick * 0.7); s.hold_it(clampf(pitch, -1.30, 1.25), yaw)
	s.crank = Input.get_action_strength(p.act("throw")) * (0.6 if act == "down" and not spot.down else 1.0) if on else (1.0 if flick > 0.0 and not spot.down and act == "down" else 0.0); s.open = out_ or s.flying or bail; if s.crank > 0.0 and not s.flying: bail = false
	if click != 0: s.drag = clampf(s.drag + click * s.new_ * 0.04, s.new_ * 0.04, s.new_ * 0.9); play("ratchet", p.position, -9.0, 1.0 + 0.12 * click); buzz(0.1, 0.0, 0.02); helped = 2.0
func _wind(dt: float) -> void: # the handle turns as fast as line comes in
	var old := crank; crank += s.wound / maxf(float(s.rod.gain), 0.01) * TAU * dt if s.wound > 0.01 else s.crank * dt * 3.0; if int(crank / 1.6) != int(old / 1.6): play("ratchet", p.position, -14.0, randf_range(0.96, 1.04))
func _down(dt: float, own: bool) -> void:
	if own: _rod(dt)
	var was_up := s.flying; var y0 := s.at.y; s.tug = Vector3.ZERO; var tug := _visit(dt); if act != "down": return
	s.tug = tug; if s.who: s.who.struck = flick > 0.0 and not spot.down; s.who.think(s, dt)
	s.step(dt); _wind(dt); var v := absf(s.at.y - y0) / dt; stir = lerpf(stir, clampf(v / 0.8, 0.0, 1.0), 1.0 - exp(-1.6 * dt)); still = still + dt if v < 0.06 and s.at.y < -0.25 and not s.open else 0.0
	if not spot.down: _out_there(dt, was_up)
	if s.at.y > y0 + 0.001 or s.ground: _low = 0.0
	deepest = minf(deepest, s.at.y); if s.ground and not s.open: G.fish.teach(self, "bottom")
	elif s.at.y < -0.4 and s.open: G.fish.teach(self, "stop")
	elif still > 1.0 and deepest < -1.0: G.fish.teach(self, "jig")
	if s.who: # somebody has it in the mouth
		var e := s.who.hooked(s, dt); if e == "hooked": _hooked(); return
	if s.out < 0.50 and s.crank > 0.1 and deepest < -0.3 or not spot.down and not s.flying and s.crank > 0.1 and s.out < s.tip.y + 1.1: # up again
		if bare: bare = false; play("clink", p.position, -14.0, 1.2); say("A fresh one on.", 1.6, true)
		look = {}; s.who = null; go("ready"); was = true
## In open water: what moves counts, not only what goes up and down; and things you can get caught on.
func _out_there(dt: float, was_up: bool) -> void:
	var rig_: String = s.bait.rig; stir = clampf(s.speed / 1.3, 0.0, 1.0); still = still + dt if s.speed < 0.12 and s.at.y < -0.15 and not s.flying else 0.0
	_bed(dt)
	if was_up and not s.flying:
		while Sea.me and Sea.me.ready_ok and Sea.depth(w(s.at)) < 0.4 and Vector2(s.at.x, s.at.z).length() > 3.0: s.at = s.at.move_toward(Vector3(0, s.at.y, 0), 0.5); s.flt = Vector3(s.at.x, 0, s.at.z)      # on the stones over there? It slides in
		landed = Vector2(s.at.x, s.at.z).length(); G.fish.view.splash(w(Vector3(s.at.x, 0, s.at.z)), 0.45 if rig_ != "lead" else 0.9); play("plop", p.position, -14.0 if landed > 15.0 else -8.0, 0.9); if rig_ == "float": bail = false; s.out = maxf(s.out, 0.0) + 0.6
		G.fish.teach(self, "cast_early" if thrown > 0.0 and thrown < 0.22 else ("cast_late" if thrown > 0.86 else {"lure": "count", "float": "float", "lead": "lead"}[rig_]))
	if s.flying: return
	if rig_ == "lure" and s.at.y < -1.0: G.fish.teach(self, "move")
	if s.ground and s.speed > 0.25 and not s.snag and spot.get("rocks", false) and randf() < dt * 0.10: s.snag = true; G.fish.teach(self, "snag", true)
	if s.snag: if strike and randf() < 0.45: s.snag = false; say("It's loose.", 1.5, true)
## How deep it is just there, if there is a real sea bed; and nobody swims through a wall.
func _bed(dt: float) -> void:
	if spot.down or Sea.me == null or not Sea.me.ready_ok: return
	var d_ := Sea.depth(w(Vector3(s.at.x, 0, s.at.z))); if d_ > 0.5: s.deep = move_toward(s.deep, d_, dt * 3.0); _wet = s.at; return
	if s.who and act == "fight": s.at = Vector3(_wet.x, s.at.y, _wet.z); s.vel *= Vector3(-0.3, 1, -0.3); s.who.goal = -s.who.goal
var _wet := Vector3(0, 0, 2); var _edge := 2.8
## From how far away the net reaches it. On the rocks the water only begins a few steps out.
func _shore() -> float:
	var d_ := 1.0; if spot.down or Sea.me == null or not Sea.me.ready_ok: return 2.8
	while d_ < 9.0 and Sea.depth(w(Vector3(0, 0, d_))) < 0.6: d_ += 0.5
	return maxf(2.8, d_ + 1.3)
## Who comes, looks, tries it, and takes it. Hands back how they pull at the line meanwhile.
func _visit(dt: float) -> Vector3:
	var deep := -s.at.y / s.deep; band = 0 if deep < 0.34 else (1 if deep < 0.74 else 2)
	if look.is_empty():
		if s.at.y > (-0.35 if spot.down else -0.2) or bare or s.flying or s.snag: return Vector3.ZERO
		come -= dt * (0.35 if s.open or stir > 0.9 else 1.0); if come > 0.0: return Vector3.ZERO
		var k: String = G.fish.pick(spot, band, p, s.bait.food, s.bait.hook); if k == "": come = 3.0; nobody += 3.0; if nobody > 20.0: nobody = 0.0; G.fish.teach(self, "nobody", true)
		if k == "": return Vector3.ZERO
		look = {"kind": k, "cm": maxf(Fishing.size_of(k), float(s.bait.hook) * Tackle.MOUTHFUL), "like": 0.0, "phase": "look", "t": 0.0, "from": Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized() * 4.0, "taps": 0, "gap": 0.0, "tap": 0.0}; kind = k; cm = look.cm; FishBuild.soon(k); return Vector3.ZERO
	var q: Dictionary = Tackle.FISH[look.kind]; var b: Array = q.bite; look.t += dt; var fast := absf(s.lift) > 1.3 and s.at.y < -0.2
	if s.at.y > (-0.2 if spot.down else -0.1) or look.phase != "take" and randf() < dt * float(q.shy) * G.fish.noise(self): return _leaves()
	match look.phase:
		"look" when not spot.down: # a spoon is chased, and taken as it slows down. A worm is found, and looked at for a while
			var lure: bool = s.bait.rig == "lure"; look.like += dt * ((0.75 - 0.9 * absf(stir - float(q.lively))) if lure else 0.5 - 1.3 * stir) * (1.0 - float(s.line.seen) * float(q.shy) * 0.4); if look.like < -1.2: return _leaves()
			if lure and look.like > 0.5 and (still > 0.05 + float(q.rest) * 0.2 or stir > 0.2 and randf() < dt * 0.45): _takes(q)
			elif not lure and look.t > 1.6 and look.like > 0.45 and still > float(q.rest) * 0.9: look.phase = "nibble"; look.t = 0.0; look.taps = randi_range(b[0][0], b[0][1]); look.gap = 0.2
		"look": # it wants to see something alive, and then it wants it to hold still
			look.like += dt * ((0.55 - 0.9 * absf(stir - float(q.lively))) * (1.0 - float(s.line.seen) * float(q.shy) * 0.5)); if look.like < -1.2: return _leaves()
			if look.t > 1.6 and look.like > 0.45 and still > float(q.rest) * 0.9: look.phase = "nibble"; look.t = 0.0; look.taps = randi_range(b[0][0], b[0][1]); look.gap = 0.2; G.fish.teach(self, "nibble")
		"nibble":
			if fast: look.like -= 0.5; look.phase = "look"; look.t = 0.0; G.fish.teach(self, "early"); return Vector3.ZERO if look.like > -0.3 else _leaves()
			look.gap -= dt; look.tap = maxf(0.0, look.tap - dt); if look.gap <= 0.0:
				if look.taps > 0: if s.bait.get("rig", "") == "float": G.fish.view.ripple(w(s.flt), 0.25, 0.7)
				if look.taps > 0: look.taps -= 1; look.tap = 0.09; look.gap = randf_range(b[2][0], b[2][1]); play("nibble", p.position, -14.0, randf_range(0.95, 1.1)); buzz(0.12 + 0.2 * minf(1.0, float(b[1])), 0.0, 0.04)
				else: _takes(q); return Vector3.ZERO
			if look.tap > 0.0: return Vector3.DOWN * float(b[1]) if b[3] <= 0 else Vector3.UP * 0.02
		"take":
			if s.who == null: return Vector3.ZERO
			buzz(0.10, 0.12 + 0.1 * minf(1.0, float(b[4]) / 3.0), 0.05) if fmod(look.t, 0.3) < dt else null; G.fish.teach(self, "strike")
			if look.t > float(b[5]): s.who = null; s.at = Vector3(0, s.at.y, 0) if spot.down else s.at; bare = randf() < 0.45 and s.bait.get("rig", "") != "lure"; G.fish.teach(self, "late" if not bare else "eaten"); look.like = 0.1; look.phase = "look"; look.t = -1.0; if bare: return _leaves()
	return Vector3.ZERO
func _leaves() -> Vector3: look = {}; s.who = null; come = randf_range(4.0, 9.0); kind = ""; return Vector3.ZERO
func _takes(q: Dictionary) -> void:
	s.leapt = 0; look.phase = "take"; look.t = 0.0; s.who = LineSim.Fighter.new(look.kind, look.cm, randi(), s.bait.hook); var b: Array = q.bite; s.who.sip = (Vector3.DOWN if b[3] < 0 else (Vector3.UP if b[3] > 0 else Vector3(randf_range(-1, 1), -0.3, randf_range(-1, 1)).normalized())) * float(b[4])
	s.flt = Vector3(s.at.x, 0, s.at.z) if s.bait.get("rig", "") != "float" else s.flt; s.out = s.tip.distance_to(s.at) if not spot.down else s.out      # out there it swims off with it, until the line is tight
func _hooked() -> void:
	go("fight"); fight = 0.0; hooked_well = 0.0; kind = look.kind; cm = look.cm; grams = Tackle.weight(look.kind, look.cm) * 1000.0; look = {}; p._sqv += 2.5; buzz(0.5, 0.8, 0.18); G.sfx.ui("caught", -7.0, 1.0); G.fish.woof(p)

# ---------------------------------------------------------------- Real: somebody on it
func _fight(dt: float, own: bool) -> void:
	if own: _rod(dt)
	else: s.crank = 0.0; s.open = false
	fight += dt; var o := s.who; o.think(s, dt); s.step(dt); _bed(dt); _wind(dt); var e := o.hooked(s, dt); var load_ := s.pull / maxf(s.strong, 0.1); strain = lerpf(strain, load_, 1.0 - exp(-10.0 * dt)); hush = 0.0
	if e == "set": hooked_well = o.hold; if o.hold < 0.4: G.fish.teach(self, "weak")
	# what you hear and feel: the drag sings, the tip knocks when it shakes its head
	_ticks += s.run * dt * 9.0 + o.shake * dt * 7.0; if _ticks > 1.0: _ticks = fmod(_ticks, 1.0); if s.run > 0.02: play("dragtick", p.position, -13.0 + minf(6.0, s.run * 2.0), 0.9 + minf(0.45, 0.5 * s.run * 0.3))
	if fmod(took, 0.10) < dt: buzz(clampf(s.run * 0.25 + o.shake * 0.5, 0.0, 0.7), clampf(load_ * 0.9, 0.0, 0.8), 0.11)
	if s.run > 0.3: G.fish.teach(self, "runs")
	elif s.rub > 0.0 and fight > 3.0: G.fish.teach(self, "edge")
	elif s.slack > 0.5: G.fish.teach(self, "slack")
	elif fight > 5.0 and s.pull > float(s.rod.winch) * 0.8: G.fish.teach(self, "pump")
	elif load_ > 0.75: G.fish.teach(self, "tight")
	if randf() < dt * 3.0 and Vector2(s.at.x, s.at.z).length() < 0.3 and s.at.y > -0.8: G.fish.view.splash(w(Vector3(0, 0, 0)), 0.25)
	if s.broke: _lost("line"); return
	if e == "off": _lost("hook"); return
	if o.air: G.fish.teach(self, "leap")
	elif not spot.down and fight > 8.0 and absf(s.at.x) > 4.0: G.fish.teach(self, "side")
	if o.air and not _aloft: G.fish.view.splash(w(Vector3(s.at.x, 0, s.at.z)), 0.9); play("splash", p.position, -6.0, 0.95); buzz(0.5, 0.3, 0.14)
	elif _aloft and not o.air: G.fish.view.splash(w(Vector3(s.at.x, 0, s.at.z)), 1.0); play("splash", p.position, -4.0, 0.8)
	_aloft = o.air
	# its head comes up in the hole, or it comes alongside, and it lets itself be led
	if o.tame(not spot.down) and (s.at.y > -0.12 if spot.down else Vector2(s.at.x, s.at.z).length() < _edge and s.at.y > -0.7): G.fish.teach(self, "land" if spot.down else "net"); _low += dt
	else: _low = 0.0; _net = false
	if _low > 0.0: o.hold = maxf(o.hold, 0.15)      # as good as landed: it does not come off in the last second
	if _low > 0.0 and strike: _net = true      # you reached for it a moment too soon? That counts
	if _low > 0.35 and (press or strike or _net or _low > 1.6): kind = o.kind; cm = o.cm; art = int(hooked_well >= 0.7) + int(o.loose < 1.2 and s.strong > s.new_ * 0.85); _out_of_water(); if fight > 60.0: play("yay", p.position, -6.0, p.look.get("pitch", 1.0))
var _aloft := false; var _net := false
func _lost(how: String) -> void:
	var o := s.who; G.fish.got_away(self, o, how); play("swish" if how == "hook" else "snap", p.position, -5.0, 0.7 if how == "hook" else 0.6); buzz(0.0, 0.0, 0.01); p._sqv -= 4.0; var far := s.at; s.who = null; kind = ""
	G.fish.teach(self, "broke" if how == "line" else "off"); look = {}; come = randf_range(7.0, 12.0); G.fish.view.bare(self)
	if how == "line": s.broke = true; go("tie"); tied = 0.0; was = true
	else: s.at = far; s.flt = Vector3(far.x, 0, far.z); s.leapt = 0; bail = false; s.broke = false; pitch = 0.6; go("down"); deepest = -1.0
func _out_of_water() -> void:
	G.fish.view.dress(self); from = water() if spot.down or not real else w(Vector3(s.at.x, 0, maxf(s.at.z, 1.0))); G.fish.view.splash(from, 0.9); play("splash", from, -4.0, 1.0); G.fish.view.find_room(self); air = 0.0; stays = false; free_ = not real; go("up")

# ---------------------------------------------------------------- in your mittens
func may_keep() -> String: return G.fish.may_keep(kind, cm)
func _hold(dt: float, own: bool) -> void:
	air += dt; if not own or t < 0.5: return
	if not free_: # no barb: a little turn, and it is out
		if press or strike or t > 4.0: free_ = true; t = 0.3; play("clink", p.position, -8.0, 1.5); buzz(0.15, 0.0, 0.05)
		return
	if t > 1.2: G.fish.teach(self, "wet")
	if press: _let_go()
	elif strike and may_keep() == "": stays = true; G.fish.view.hide_card(self); go("pack"); G.fish.teach(self, "keep")
	elif t > 30.0: _let_go()      # nobody is there. Then it helps itself
func _let_go() -> void:
	G.fish.view.hide_card(self); rest = 1.1 + (1.6 if real else 0.0) + clampf((air - AIR) * 0.06, 0.0, 2.0) + clampf(fight * 0.012, 0.0, 2.0); go("water" if sitting() and spot.down else "free"); from = water() + Vector3.UP * 0.55; to = water() if spot.down else Fishing.seat(spot, i) + fwd() * 1.35; to.y = Fishing.hole(spot, i).y; p.look_in(p.yaw + (G.fish.view.BESIDE if spot.down else 0.15), -0.55 if spot.down else -0.3, 1.2, 4.5); G.fish.teach(self, "home")
	if act == "free": play("swish", p.position, -12.0, 1.2)
## You hold it in the water, head down, until it goes by itself.
func _water(_dt: float) -> void:
	if t > 0.5 and fmod(t, 0.55) < _dt: G.fish.view.ripple(water(), 0.22, 0.5)
	if t > rest + 0.6: go("free"); t = 0.62; to = water(); G.fish.view.swims_off(self)
## Quick and kind, and behind the lid. Then rinsed, wrapped in paper, laid on ice, and the lid goes on.
func _pack() -> void:
	if t > 2.55 and stays: stays = false; if G.larder.pack(kind, grams if grams > 0.0 else Tackle.weight(kind, cm) * 1000.0, cm, p.kname, spot.name): G.days.about("kept", kind, 1.0, p); play("lid", p.position, -5.0, 1.0); G.fish.carrier = p; say("In the box, on ice. %s" % ("That was the last place." if G.larder.room() == 0 else "Room for %d more." % G.larder.room()), 3.0, true); G.main.save_game()
	if t > 3.2: G.fish.view.bare(self); _again()

# ---------------------------------------------------------------- Calm
func _calm(dt: float, own: bool) -> void:
	var wa := water(); var r := right()
	match act:
		"aim":
			power = minf(1.0, power + dt / 1.5); side = G.damp(side, _stick_to(r), 6.0, dt); var b := clampi(int(power * 3.0), 0, 2)
			if b != band: band = b; play("clink", p.position, -17.0, 1.3 + 0.2 * b); buzz(0.10, 0.0, 0.03)
			if not on and own: from = G.fish.view.tip(self); to = Fishing.land(self); go("fly"); p.act_out("tell_open"); play("swish", from, -12.0, 1.35)
		"fly":
			var long := 0.42 + from.distance_to(to) * 0.06; var u := minf(1.0, t / long); f = from.lerp(to, u) + Vector3.UP * sin(PI * u) * (0.34 + from.distance_to(to) * 0.14); if u >= 1.0: _dropped()
		"wait":
			if press and t < due - 2.6 and jigs < 5: jigs += 1; due = maxf(t + 2.7, due - 0.55); G.fish.view.ripple(to, 0.22, 0.5); play("nibble", to, -12.0, 1.2)
			var left := due - t; var n := (1 if left < 2.0 else 0) + (1 if left < 1.45 else 0); if n > nibs: nibs = n; G.fish.view.ripple(to, 0.30, 0.8); buzz(0.18, 0.0, 0.05); play("nibble", to, -7.0, 0.85 + 0.08 * n)
			if left < 1.0: G.sfx._dip_t = maxf(G.sfx._dip_t, 0.2)
			if left <= 0.0 and own: go("bite"); G.fish.view.splash(to, 0.45); play("gold", to, -3.0, 0.75); buzz(0.25, 0.85, 0.30); p._sqv -= 2.0
		"bite": # holding the button all along is as good as pressing it
			if int(t * 2.5) != int((t - dt) * 2.5): G.fish.view.ripple(to, 0.34, 0.9); buzz(0.10, 0.35, 0.09)
			if own and (press or on and t > 0.30): go("reel"); d = 1.0; leap = 0; art = 0; pull = 0.0; pull_to = 1.0 if randf() < 0.5 else -1.0; pull_t = 1.4; helped = 0.0; G.sfx.ui("caught", -6.0, 1.1); buzz(0.4, 0.5, 0.12); p._sqv += 2.5; G.fish.woof(p)
			elif t > WINDOW[mini(miss, 2)]: miss += 1; go("wait"); due = randf_range(3.0, 4.0); nibs = 0; jigs = 9; say(["It had a taste. It's still there.", "It had another taste. It likes it."][mini(miss, 2) - 1], 2.2, true)
		"reel": _reel(dt, r, wa)
		"leap": # it leaps, or under the ice it bolts. Let go for a moment
			var u := t / 1.5; if u > 0.12 and u < 0.90 and not on and not slack: slack = true; art += 1; G.sfx.ui("gold", -2.0, 1.1); G.sfx.ui("shimmer", -8.0, 1.2); buzz(0.35, 0.1, 0.10); G.fx.sparkle(wa + Vector3.UP * 0.25 if spot.down else G.fish.view.eyes_at(self), 14)
			if u >= 1.0: G.fish.view.splash(f, 1.0 if not spot.down else 0.5); play("splash", f, -4.0, 0.85); buzz(0.15, 0.6, 0.16); G.fish.view.bare(self); go("reel")
func _stick_to(r: Vector3) -> float: return (Basis(Vector3.UP, p.cam_yaw) * Vector3(mv.x, 0, mv.y)).dot(r)
## Holding the button always gets there, in a quarter of a minute; the stick against the pull halves it. Let go, and it rests, and swims off a little.
func _reel(dt: float, r: Vector3, wa: Vector3) -> void:
	late = 0.28 if on else maxf(0.0, late - dt); pull_t -= dt; if pull_t < 0.0: pull_t = randf_range(1.5, 2.6); pull_to = -signf(pull_to) * randf_range(0.65, 1.0) if randf() < 0.72 else pull_to * 0.9
	pull = move_toward(pull, pull_to, dt * 2.6); lean = clampf(-_stick_to(r) * signf(pull_to), -1.0, 1.0); if lean > 0.3: helped += dt
	var k := (1.0 + 1.25 * maxf(0.0, lean) - 0.25 * maxf(0.0, -lean)) / 13.2; d = clampf(d - dt * k, 0.0, 1.0) if late > 0.0 else minf(1.0, d + dt * 0.03); strain = G.damp(strain, (0.75 + 0.25 * absf(pull)) if late > 0.0 else 0.25, 6.0, dt)
	if spot.down: f = wa + r * pull * 0.05
	else: f = to.lerp(Fishing.seat(spot, i) * Vector3(1, 0, 1) + fwd() * float(spot.near) * 0.55 + Vector3.UP * wa.y, 1.0 - d) + r * pull * 0.9 * (0.4 + 0.6 * d)
	f.y = wa.y; var old := crank; crank += dt * (9.0 + 7.0 * maxf(0.0, lean)) * (1.0 if late > 0.0 else -0.25); if int(crank / 1.3) != int(old / 1.3) and late > 0.0: play("ratchet", p.position, -13.0, 1.0 + 0.1 * lean)
	if int(t * 3.0) != int((t - dt) * 3.0): G.fish.view.ripple(f, 0.30, 0.6); buzz(0.10 + 0.10 * absf(pull), 0.14, 0.08); if randf() < 0.6: G.fish.view.splash(f, 0.22)
	if leap < LEAPS.size() and d < LEAPS[leap] and t > 0.5: leap += 1; slack = false; from = f; go("leap"); _bolts()
	elif d <= 0.0: grams = Tackle.weight(kind, cm) * 1000.0; fight = 12.0; _out_of_water()
func _bolts() -> void:
	G.fish.view.splash(f, 1.0 if not spot.down else 0.5); play("splash", f, -3.0, 1.05); play("throw", f, -8.0, 0.8); buzz(0.5, 0.3, 0.14); if not spot.down: G.fish.view.dress(self)
func _dropped() -> void:
	f = to; G.fish.view.ripple(to, 0.45, 1.0); G.fish.view.splash(to, 0.3); play("plop", to, -8.0, 1.0); go("wait"); kind = G.fish.pick(spot, band, p); cm = Fishing.size_of(kind); FishBuild.soon(kind); due = randf_range(4.6, 7.2); nibs = 0; jigs = 0; miss = 0; gone = to + Vector3(randf_range(-1.0, 1.0), 0, randf_range(-1.0, 1.0)).normalized() * 4.6
