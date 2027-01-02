class_name Line
extends Node3D
## The railway from the hollow to the sea and back: where the train is, who is on it, and how nobody is ever left behind.
## One number, `along`, says everything: what the windows show (ride.gdshader), how the wheels turn, and where the train stands. The hollow lies at metre 0, the
## sea at metre SEA. Where the rails end at the sea (`end`, see below), the train backs out again the way it came, as far as the long tunnel; there it turns round
## in the dark, at metre TURN, and runs home forwards. From then on `along` counts up again on the far side of the ring, SEA * 2 - TURN and so on to SEA * 2, which
## is the hollow: the same country, mirrored. Where there is a tunnel at both ends of the other platform, it simply goes all the way round the ring.
##
## Who is aboard is simply who stands in the carriage. Nobody is written down in a list, so nobody can be forgotten in one: whoever goes home, to bed or to the
## title page is off the train at that moment, and a train with nobody in it finds its own way to the next station.
##
## Another end: `to` is the id of a place (places.gd). Its map may have `stop()`, which hands back [where you get off, which way you look], and, if it has a
## station of its own, more: a Transform3D for it, its name, and how it is made: {"bare": true} if the place has built one itself, {"end": true} if the rails end
## there (station.gd). Without such a place the train goes round and comes back to the same platform.

const SEA := 1122.0; const RIDE := 75.0; const RAMP := 18.0; const TOP := SEA / (RIDE - RAMP)      # metres one way, seconds one way, how long it takes to get up speed, and the speed
const TUN0 := 640.0; const TUN1 := 840.0; const LAMP := 16.0; const HOLD := 772.0                  # the long tunnel, the lamps in it, and from where on it waits for what is not ready yet. The same numbers are in ride.gdshader
const TURN := 738.0; const QUICK := 9.0; const REST := 2.6      # where it turns round, how hard it brakes for that and sets off again, and how long it takes. TURN has to lie the same way between two lamps on both sides of the ring
const WAIT := 22.0; const LATE := 9.0; const SIGHT := 60.0      # so long it stands after the last one has got in; so long it waits for somebody who is on the platform; and from how far off you can see it
const CABIN := Train.NOSE + Train.CAR[1] - 3.0                  # where the middle of the carriage you sit in comes to stand, measured from the middle of the platform
const CLOSED := "The line to the sea is closed just now. The train stays here with you."
var to := "harbour"; var names := ["Mitten Hollow", "the sea"]
var at := 0; var act := "wait"; var t := 0.0; var along := 0.0; var v := 0.0; var push := 0.0      # where it stands, or came from; "wait" or "go"; seconds under way; and so on
var since := -1.0; var told := false; var late := 0.0; var fresh := false; var called := [false, false]      # seconds since somebody got in (less than 0: nobody has); has somebody told the driver; they have just arrived
var rides := 0; var sold := 0; var been := false
var hollow: Station; var far: Station; var train: Train; var cab: Carriage
var _dark := {}; var _stamped := {}; var _said := {}; var _ask := 0.0; var _begun := -1.0; var _stray := 0.0; var _quiet := 0.0; var _held := 0.0; var _mark := {}; var _greet := 0.0; var _shown := {}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; hollow = Station.make("MITTEN HOLLOW"); hollow.position = Station.AT; add_child(hollow); Station.fell(G.world); train = Train.new(); add_child(train); cab = Carriage.new(self); add_child(cab); _put_train(); train.reset_physics_interpolation()
## The sound if there is one by that name, or else the closest thing we have.
const LIKE := {"train_chuff": ["whoof", 0.7], "train_clack": ["board1", 0.7], "whistle": ["hoho", 2.0], "whistle_short": ["hoho", 2.3], "train_brake": ["hiss", 0.6], "stamp": ["click", 0.7]}
func noise(n: String, where: Vector3, db := 0.0, pitch := 1.0) -> void:
	if G.sfx.bank.has(n): G.sfx.play(n, where, db, pitch)
	elif LIKE.has(n) and G.sfx.bank.has(LIKE[n][0]): G.sfx.play(LIKE[n][0], where, db, pitch * LIKE[n][1])

## Like MK.soon, but one thing after the other: until the railway has been baked there is a lot of it, and nobody else should have to wait for a free core.
static var _queue: Array = []; static var _busy := false
static func soon(make: Callable, then := Callable()) -> Variant:
	var was := MK.defer; var keep := MK.later; MK.defer = true; MK.later = []; var o: Variant = make.call(); _queue.append([MK.later, then]); MK.defer = was; MK.later = keep; if not _busy: _work()
	return o
static func _work() -> void:
	_busy = true; while not _queue.is_empty(): var q: Array = _queue.pop_front(); await MK._fill(q[0], q[1])
	_busy = false
static func still() -> bool: return _busy      # is something still being made?

# ---------------------------------------------------------------- where is what
func aboard() -> Array[Player]: return G.players.filter(func(p: Player) -> bool: return Carriage.here(p))
func on_the_way(p: Player) -> bool: return act == "go" and Carriage.here(p)
func name_of(e: int) -> String: return names[e]
func real() -> bool: return G.places != null and G.places.maps.has(to)      # is there another end, or do we go round in a circle?
## How far it has come after so many seconds, one way: gathering speed for a while, and losing it again before the end.
static func metres(s: float) -> float: return run(s, SEA, RAMP, RAMP).x
static func speed(s: float) -> float: return run(s, SEA, RAMP, RAMP).y
## The same for any stretch: how far, and how fast. `up` and `down` are the seconds it needs to get going and to stop.
static func run(s: float, far_: float, up: float, down: float) -> Vector2:
	var all := far_ / TOP + (up + down) * 0.5; var u := clampf(s / up, 0.0, 1.0); if s < up: return Vector2(TOP * up * (u * u * u - 0.5 * u * u * u * u), TOP * smoothstep(0.0, 1.0, u))
	u = clampf((all - s) / down, 0.0, 1.0); return Vector2(TOP * (s - up * 0.5), TOP) if s < all - down else Vector2(far_ - TOP * down * (u * u * u - 0.5 * u * u * u * u), TOP * smoothstep(0.0, 1.0, u))
const BACK := (SEA - TURN) / TOP + (RAMP + QUICK) * 0.5; const HOME := BACK + REST + TURN / TOP + (QUICK + RAMP) * 0.5      # seconds until it has backed into the tunnel; and until it is home
## Does it have to turn round on the way home?
func turns() -> bool: return real() and how().get("end", false)
func how() -> Dictionary: var s := _stop(); return s[4] if s.size() > 4 else {}
func lasts() -> float: return HOME if at == 1 and turns() else RIDE
func journey() -> String: return ("%d seconds there, and %d back, because Kettle has to turn round. None at all, if you doze off." % [roundi(RIDE), roundi(HOME)]) if turns() else "%d seconds. None at all, if you doze off." % roundi(RIDE)
## Where it is after so many seconds under way, from wherever it set out; and how fast. Less than nothing is backwards.
func where(s: float) -> Vector2:
	if at == 0 or not turns(): return run(s, SEA, RAMP, RAMP) + Vector2(at * SEA, 0)
	if s < BACK: var r := run(s, SEA - TURN, RAMP, QUICK); return Vector2(SEA - r.x, -r.y)
	return run(maxf(0.0, s - BACK - REST), TURN, QUICK, RAMP) + Vector2(SEA * 2.0 - TURN, 0)
func _offset() -> float: return fposmod(along + SEA * 0.5, SEA) - SEA * 0.5      # from the nearer one of the two platforms
static func folded(w: float) -> float: var m := fposmod(w, SEA * 2.0); return m if m < SEA else SEA * 2.0 - m
## How dark it is at the windows, 0 to 1: the long tunnel, and the two short ones beside the hollow.
func darkness(w: float) -> float:
	var s := fposmod(w + SEA, SEA * 2.0) - SEA; var d := 0.0
	for q: Array in [[TUN0, TUN1], [-TUN1, -TUN0], [GALLERY[0], GALLERY[1]], [GALLERY[2], GALLERY[3]], [HILL0, HILL1], [-HILL1, -HILL0]]: d = maxf(d, smoothstep(q[0] - 4.0, q[0] + 5.0, s) * (1.0 - smoothstep(q[1] - 5.0, q[1] + 4.0, s)))
	return d
const GALLERY := [31.0, 62.0, -50.0, -16.0]; const HILL0 := 1060.0; const HILL1 := 1097.0      # beside the hollow, and behind the harbour
func trees(w: float) -> float: var q := folded(w); return 0.85 * smoothstep(50.0, 90.0, q) * (1.0 - smoothstep(415.0, 440.0, q)) + 0.25 * smoothstep(585.0, 600.0, q) * (1.0 - smoothstep(630.0, 640.0, q))
## The station whose platform can be seen from metre w.
func station_at(w: float) -> Station: var s := fposmod(w + SEA, SEA * 2.0) - SEA; return hollow if absf(s) < 110.0 else ((far if real() else hollow) if absf(s) > SEA - 110.0 else null)
func end_of(p: Player) -> int: return (1 if Places.there(p) else 0) if real() else at
func stand(e: int) -> Station: return hollow if e == 0 or not real() else far
## Where animals wait for you that are too large for a door.
func waiting() -> Vector3: return G.world.at(Station.AT.x + 3.0, Station.AT.z + Station.FOOT - 1.4)
func whereabouts() -> String:
	if act == "wait": return "Here, and warm inside." if stand(at) == stand(0) else "By the sea. Ring for it."
	return "On its way to %s." % name_of(1 - at) if not called[at] else "On its way. It comes back for you."

# ---------------------------------------------------------------- getting on and off
## The other end is being built while you ride. False: it cannot be reached today.
func _call_far() -> bool:
	if _begun < 0.0: _begun = 0.0
	return G.places.call_for(to) if real() else true
func ready_(e: int) -> bool: return e == 0 or (G.places.ready_(to) if real() else _begun > 3.0)
func board(p: Player) -> void:
	if act != "wait" or p.mode != "free" or p.in_fight or dozing(p): return
	if at == 0 and not _call_far(): G.ui.toast("Punch shakes its head. " + CLOSED, 5.0); return
	G.sfx.play("door", p.position, -4.0); G.house.veil(p, _in.bind(p))
func _in(p: Player) -> void:
	if act != "wait": G.ui.toast("It has just left. Ring the bell, and it comes back for you.", 4.0); return
	put_in(p, Vector3(CarriageBuild.DOOR + [0.0, 0.5, -0.5, 0.0][p.seat], 0, [-0.9, -0.5, -0.5, 0.0][p.seat]), PI * 0.5 + 0.35); since = 0.0; fresh = false; late = 0.0; G.pad.tick(p); _greet = 1.2
	if not been: been = true; G.days.note("Took the train for the first time. The engine is called Kettle, and the seats are red."); G.main.save_game()
func put_in(p: Player, where: Vector3, y: float) -> void:
	p.mode = "free"; p.vel = Vector3.ZERO; p.vy = 0.0; p.grounded = true; p.crouch = false; var q := Carriage.push_out(Carriage.O + where, 0.27); p.position = q; p.yaw = y; p.cam_yaw = y; p.cam_pitch = -0.16; p._focus = Vector3.ZERO; p.reset_physics_interpolation(); p._was_at = p.position; _bring(p)
func off(p: Player) -> void:
	if act != "wait" or dozing(p): return
	G.sfx.play("door", p.position, -4.0); G.house.veil(p, func() -> void: if act == "wait" and Carriage.here(p): land(p, at))
## Out onto the platform, at either end.
func land(p: Player, e: int) -> void:
	cab.gaze.erase(p); _stamped.erase(p)
	if e == 1 and real(): G.places.arrive(p, _stop().slice(0, 2)); _bring(p); return
	p.mode = "free"; p.vel = Vector3.ZERO; p.vy = 0.0; p.grounded = true; p.crouch = false; var q := G.world.push_out(Station.AT + Vector3(Train.DOORS[1] + [0.0, 0.8, -0.8, 1.6][p.seat], 0, -3.4), 0.27); p.position = G.world.at(q.x, q.z); p.yaw = 0.25; p.cam_yaw = 0.25; p.cam_pitch = -0.14; p._focus = Vector3.ZERO; p.reset_physics_interpolation(); p._was_at = p.position; _bring(p)
var _map: GDScript; var _said_so := []
func _stop() -> Array:
	var m: GDScript = G.places.maps.get(to); if m != _map or _said_so.is_empty(): _map = m; _said_so = m.stop() if m and m.get_script_method_list().any(func(d: Dictionary) -> bool: return d.name == "stop") else [Vector3.ZERO, 0.0]
	return _said_so
## Biscuit and the small ones come through the door with whoever they belong to.
func _bring(p: Player) -> void: for q: Node3D in [G.dog] + G.pets.all: if _with(q) == p and (Places.there(q) == Places.there(p)) and House.room(q) != House.room(p): _beside(q, p)
func _with(q: Node3D) -> Player: var p: Variant = q.get("pal"); return null if q.get("home") or not is_instance_valid(p) or not p in G.players or q == G.dog and G.dog.mode == "sleigh" else p as Player
func _beside(q: Node3D, p: Player) -> void:
	var a := G.world.push_out(p.position + Basis(Vector3.UP, p.yaw) * Vector3(randf_range(-0.7, 0.7), 0, randf_range(0.4, 0.9)), 0.2); q.set("vel", Vector3.ZERO); q.position = Vector3(a.x, G.world.ground(a.x, a.z), a.z); if q == G.dog: G.dog.mode = "follow"
	q.reset_physics_interpolation()
func tell(p: Player) -> void:
	if act != "wait" or told: return
	if at == 0 and not _call_far(): G.ui.toast(CLOSED, 5.0); return
	told = true; fresh = false; since = maxf(since, 0.0); G.sfx.play("clink", p.position, -6.0, 1.3); train.whistle(true); noise("whistle_short", Carriage.O + Vector3(9, 2, 0), -8.0); G.ui.toast("The pipe says: \"All right! Mind the step.\"", 2.6, true)
func toot(p: Player) -> void: train.whistle(act == "wait"); noise("whistle", Carriage.O + Vector3(9, 2, 0), -6.0); train.driver.wave = 2.0; if _shown.get("toot") != p: _shown.toot = p; G.ui.toast("The pipe says: \"Like this?\"", 2.0)
func ring(p: Player) -> void:
	var e := end_of(p); var s := stand(e); if s: s.ring()
	if act == "wait" and at == e or not real() and act == "wait": train.whistle(true); G.ui.toast("The train is standing right here. It whistles back anyway.", 3.0); return
	called[e] = true; var on := aboard(); G.ui.toast("It is on its way to you." if act == "go" and 1 - at == e else ("It takes %s to %s first. Then it comes back for you." % [_names(on), name_of(1 - at)] if act == "go" and not on.is_empty() else "Far away, somebody whistles. It is coming."), 4.0)
static func _names(l: Array[Player]) -> String: var a := l.map(func(p: Player) -> String: return p.kname); return a[0] if a.size() == 1 else ", ".join(a.slice(0, -1)) + " and " + a[-1]

# ---------------------------------------------------------------- dozing off, each on their own
func dozing(p: Player) -> bool: return _dark.has(p)
## Eyes shut, and when you open them you are there. It stays dark until the other end is ready. Works on the train, and on the bench of a platform.
func doze(p: Player) -> void:
	if dozing(p) or G.house._veil.has(p) or p.in_fight: return
	var e := 1 - at if Carriage.here(p) else 1 - end_of(p)
	if e == 1 and not _call_far(): G.ui.toast(CLOSED, 5.0); return
	var r := ColorRect.new(); r.color = Color(UI.INK, 0.0); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; G.ui.root.add_child(r); _dark[p] = {"r": r, "t": 0.0, "e": e, "up": -1.0, "aboard": Carriage.here(p)}; p.let_go(); cab.gaze.erase(p)
	for o in aboard(): if o != p and not dozing(o): G.turn(o, func() -> void: G.ui.toast("%s has dozed off. See you at %s." % [p.kname, name_of(e)], 3.0))
func wake(p: Player) -> void: if _dark.has(p): _dark[p].r.queue_free(); _dark.erase(p)
func _sleepers(dt: float) -> void:
	for p: Variant in _dark.keys():
		var d: Dictionary = _dark[p]; if not is_instance_valid(p) or not p in G.players or G.main.state not in ["play", "pause"] or p.in_fight or d.up < 0.0 and Carriage.here(p) != d.aboard: d.r.queue_free(); _dark.erase(p); continue
		d.t += dt
		if d.up < 0.0 and d.t > 0.9:
			if ready_(d.e): d.up = 0.0; G.turn(p, land.bind(p, d.e)); G.turn(p, func() -> void: G.ui.toast("%s. You slept all the way." % Friends._cap(name_of(d.e)), 3.0))
			elif d.t > 45.0 or d.e == 1 and not _call_far(): d.up = 0.0; G.turn(p, func() -> void: G.ui.toast(CLOSED, 5.0))      # it did not work out: you wake up where you were
		if d.up >= 0.0: d.up += dt
		var r: ColorRect = d.r; r.color.a = smoothstep(0.0, 0.6, d.t) * (1.0 if d.up < 0.0 else smoothstep(0.75, 0.15, d.up)); var a: Control = G.split.panes[p.seat] if G.split.on and p.seat < G.split.panes.size() else G.ui.root; r.position = a.position if a != G.ui.root else Vector2.ZERO; r.size = a.size
		if d.up > 0.8: wake(p)

# ---------------------------------------------------------------- every step
func step(dt: float) -> void:
	if _begun >= 0.0: _begun += dt
	var on := aboard(); _sleepers(dt); _ask -= dt
	if _ask < 0.0: # keep the other end awake for as long as somebody is on the way there, or means to go
		_ask = 1.0; if not on.is_empty() and (at == 0 or act == "wait" and at == 1) or _dark.values().any(func(d: Dictionary) -> bool: return d.e == 1): _call_far()
	_build_far()
	if act == "wait": _waiting(on, dt)
	else: _going(on, dt)
	_put_train(); _stray -= dt; if _stray < 0.0: _stray = 0.5; _strays()
	_make_way(); _punch(on, dt); var l: Array = []; for p in on: l.append(p)
	train.guests(l)
func _waiting(on: Array[Player], dt: float) -> void:
	v = 0.0; push = 0.0; if at == 1 and real() and not on.is_empty(): called[1] = false
	if stand(0) == stand(1): called[1 - at] = false      # going round in a circle, it is always here
	if on.is_empty(): # nobody in it: it stands here until somebody rings at the other end
		told = false; since = -1.0; fresh = false; if called[1 - at]: _leave()
		return
	if called[1 - at] and since < 0.0: since = 0.0; fresh = false; for p in on: G.turn(p, func() -> void: G.ui.toast("Somebody has rung at %s. The train goes back in a moment." % name_of(1 - at), 5.0))
	if since < 0.0: return      # they have just arrived, and take their time
	since += dt; if not (told and since > 1.2 or since > WAIT) or on.all(dozing): return
	var s := stand(at); var coming := G.players.any(func(p: Player) -> bool: return not p in on and not dozing(p) and p.mode in ["free", "sit"] and not p.in_fight and s != null and Places.there(p) == (s.global_position.z > Places.FAR) and s.to_local(p.position).length() < 15.0)
	if coming and late < LATE: late += dt; return      # somebody is still on the platform: it can wait a little
	_leave()
func _leave() -> void:
	if at == 0 and not _call_far():
		told = false; since = -1.0; for p in aboard(): G.turn(p, func() -> void: G.ui.toast(CLOSED, 5.0))
		return
	if at == 1 and turns(): train.backs()
	else: train.whistle()
	act = "go"; t = 0.0; told = false; since = -1.0; late = 0.0; fresh = false; called[1 - at] = false; _quiet = 0.0; _held = 0.0; _said.clear(); _stamped.clear(); _mark.clear(); if at == 1: _begun = -1.0
func _going(on: Array[Player], dt: float) -> void:
	var e := 1 - at; var was := v; t += dt
	if on.is_empty() or on.all(dozing): # nobody looks out of the window, so it need not take the long way
		_quiet += dt; if _quiet > 2.0 and absf(_offset()) > SIGHT - 1.0: t = maxf(t, lasts() - 11.4)
		if on.is_empty() and _quiet > 2.0 and absf(_offset()) > SIGHT - 1.0 and not ready_(e): at = e; e = 1 - at; t = lasts() - 11.4; called[at] = false      # and where there is nowhere to come in, it turns back
	else: _quiet = 0.0
	if not ready_(e) and not on.is_empty() and where(t).x > HOLD and where(t).x < TUN1 - 20.0: # not built yet: another few metres of tunnel, as often as it takes
		t -= LAMP / TOP; _held += LAMP / TOP; if _held > 30.0: at = e; t = BACK + REST + QUICK if turns() else RIDE - t; _held = -1e9; for p in on: G.turn(p, func() -> void: G.ui.toast("Punch looks at its watch. The line is closed today, so the train takes you home.", 6.0)); e = 1 - at
	var q := where(t); along = q.x; v = q.y; push = (v - was) / maxf(dt, 0.001); if t < lasts(): return
	act = "wait"; at = e; t = 0.0; v = 0.0; push = 0.0; along = at * SEA; called[at] = false; fresh = true; since = -1.0; told = false; if not on.is_empty(): rides += 1
	noise("train_brake", train.global_position, -4.0); for p in on: if not dozing(p): G.turn(p, func() -> void: G.ui.banner(Friends._cap(name_of(at)), ["Home again. Mind the step.", "This is as far as the rails go. Mind the step."][at], 4.5) if real() else G.ui.banner("All the way round", "And there is the same platform. It looks pleased to see you.", 4.5))
	noise("train_brake", Carriage.O, -10.0)
	if not on.is_empty(): G.main.save_game()
## A station of its own at the other end, if its map says where.
func _build_far() -> void:
	var up: bool = real() and G.places.away != null and G.places.away.id == to and G.places.away.whole
	if not up: far = null; return      # it went away with its place
	if far != null or _stop().size() < 3: return
	var s := _stop(); far = Station.make(s[3] if s.size() > 3 else "THE SEA", how()); far.transform = s[2]; G.places.away.add_child(far)
## The one train there is, at whichever platform it is near.
func _put_train() -> void:
	var s := station_at(along); var d := _offset(); var near := s != null and is_instance_valid(s) and absf(d) < SIGHT; if near != train.visible: train.visible = near; train.reset_physics_interpolation()
	if near: var g := s.global_transform; train.transform = g * Transform3D(Basis(), Vector3(Train.NOSE + d, 0, 0)); if train.position.distance_to(_last) > 4.0: train.reset_physics_interpolation()
	_last = train.position; train.step(get_physics_process_delta_time(), v, near and G.eye_far(train.global_position) < 120.0); if near: train.within(s.west - Train.NOSE - d, s.east - Train.NOSE - d)
	_glow(near, d)
var _last := Vector3.INF; var _lit := {}
## Its windows light the platform they stand at.
func _glow(near: bool, d: float) -> void:
	if _lit.is_empty():
		_lit = {"w": G.world.lamps.filter(func(o: Dictionary) -> bool: return o.get("id", "") == "trainw")}
		for o: Dictionary in G.world.lamps: if o.get("id", "") == "trainf": _lit.f = o
	if not _lit.has("f"): return
	var k := clampf(1.0 - absf(d) / 24.0, 0.0, 1.0) if near and station_at(along) == hollow else 0.0; for o: Dictionary in _lit.w: o.e = 1.0 * k * lerpf(0.35, 1.0, G.world.night)
	_lit.f.e = 1.6 * k * lerpf(0.3, 1.0, G.world.night); _lit.f.p = Station.AT + Vector3(clampf(Train.NOSE + 1.2 + d, Station.WEST, Station.EAST), 1.9, 0)
## Anybody standing on the rails is set down beside them, gently: a train is stronger than you are, and this one is kind.
func _make_way() -> void:
	if not train.visible: return
	for k: Node3D in G.kids + [G.dog, G.cat] + G.pets.all:
		if k == null or House.here(k) or k is Kid and k.mode in ["sleigh", "pillion", "lift"]: continue
		var q := train.to_local(k.position); if q.x > 0.35 or q.x < Train.TAIL - 0.2 or absf(q.z) > 1.52 or q.y > 2.9 or q.y < -2.0: continue
		var side := -1.0 if q.z < 0.0 else 1.0; var w := train.to_global(Vector3(q.x, q.y, side * 1.53)); k.position = Vector3(w.x, k.position.y, w.z)
		if k is Player and absf(v) > 0.6 and _shown.get("way", -99.0) < G.main._t - 8.0: _shown.way = G.main._t; train.whistle(true); G.fx.kick(k.position, Vector3.ZERO, 6, 0.2); G.turn(k as Player, func() -> void: G.ui.toast("The train has set you down beside the rails. Very politely.", 3.0))
## An animal whose friend has got off, or on, or gone home, goes with them.
func _strays() -> void:
	for q: Node3D in [G.dog] + G.pets.all:
		var p := _with(q); var r := House.room(q); if p == null or p.mode not in ["free", "sit", "rest"]: continue
		if r != House.room(p) and (r == 2 or House.room(p) == 2) and not Places.there(p) and not Places.there(q): _beside(q, p)

# ---------------------------------------------------------------- on the platform
func offer(p: Player) -> Array:
	if dozing(p): return [] if Places.there(p) or House.room(p) != 1 else []
	var e := end_of(p); var s := stand(e); if s == null or not is_instance_valid(s) or p.in_fight: return []
	var q := s.to_local(p.position); if not s.ground.has_point(Vector2(q.x, q.z)): return []
	var here := act == "wait" and stand(at) == s
	if p.mode == "sit":
		if not s.seats.any(func(a: Vector3) -> bool: return a.distance_to(q) < 0.5) or p.cozy < 0.8: return []
		return ["interact", "Doze off until %s" % name_of(1 - e), doze.bind(p), "roll", "Ring for the train", ring.bind(p)] if not here else ["interact", "Doze off until %s" % name_of(1 - e), doze.bind(p)]
	if p.mode != "free": return []
	if here: for i in 2: if Vector2(q.x - Train.DOORS[i], q.z + 2.25).length() < 1.15: return ["interact", "Get in", board.bind(p)]
	if here and Vector2(q.x - (Train.NOSE - 4.9), q.z + 1.6).length() < 1.7: return ["interact", "Say hello to Ember", hello.bind(p)]
	if Vector2(q.x - s.bell_at.x, q.z - s.bell_at.z).length() < 1.0: return ["interact", "Ring the bell" if here else "Ring for the train", ring.bind(p)]
	if Vector2(q.x - s.board_at.x, q.z - s.board_at.z).length() < 0.95: return ["interact", "Read the timetable", func() -> void: G.main.hold(p, s.table.bind(self, G.main.resume))]
	for a: Vector3 in s.seats: if Vector2(q.x - a.x, q.z - a.z - 0.25).length() < 0.62 and not G.players.any(func(o: Player) -> bool: return o != p and o.mode == "sit" and o.position.distance_to(s.to_global(a)) < 0.5): return ["interact", "Sit on the bench", func() -> void: p.sit_at(s.to_global(a), s.global_transform.basis.z)]
	return []
func hello(p: Player) -> void:
	var d := train.driver; d.wave = 2.2; d.joy = 1.0; train.whistle(true); var l := ["Hello! I'm Ember. This is Kettle. It likes you, you can tell by the lamps.", "Kettle runs on firewood and a little cocoa. The cocoa is for me.", "I drive. Punch does the talking. That's how we both like it.", "Up front you see everything first. Snow, mostly.", "Say when! Or just sit down. We notice."]
	G.ui.say(d, l[int(_shown.get("ember", 0)) % l.size()], 4.5); _shown.ember = int(_shown.get("ember", 0)) + 1; G.sfx.play("chirr", d.global_position, -6.0, 1.3); if p: G.pad.tick(p)

# ---------------------------------------------------------------- Punch. Everything it says is so
func _punch(on: Array[Player], dt: float) -> void:
	var c := cab.punch; if on.is_empty(): c.position = Carriage.HOME; c.goal = Vector3.INF; c.yaw = PI / 2; return
	_greet -= dt; if _greet < 0.0 and _greet > -1.0: _greet = -2.0; if act == "wait" and not fresh: _say("Welcome aboard. Sit where you like. We leave when you say so, or in a little while.")
	if act != "go" or t < 5.0: return
	var p: Player = null; for o in on: if not _stamped.has(o) and not dozing(o): p = o; break
	if p: # from one to the next, with its stamp
		var q := p.position - Carriage.O; if q.x < -6.4: _stamped[p] = true; return      # out there the wind would take the tickets
		var to_ := Vector3(clampf(q.x + (0.62 if c.position.x > q.x else -0.62), -5.9, 5.8), 0, 0.0); if absf(c.position.x - to_.x) > 0.25: c.goal = to_; _mark.erase(p); return
		c.goal = Vector3.INF; c.yaw = G.damp_ang(c.yaw, G.yaw_of(q - c.position), 5.0, dt); if not _mark.has(p): _mark[p] = 0.0; _say("Tickets, please.")
		_mark[p] += dt; if _mark[p] > 2.2: _stamped[p] = true; sold += 1; c.wave = 0.5; noise("stamp", p.position + Vector3.UP, -2.0); G.pad.buzz(0.3, 0.0, 0.06, p); G.turn(p, func() -> void: G.ui.toast("Ticket no. %d: %s to %s. Stamped." % [sold, name_of(at), name_of(1 - at)], 4.5))
		return
	if c.position.distance_to(HOME_) > 0.4 and c.goal == Vector3.INF: c.goal = HOME_
	elif c.goal == Vector3.INF: c.yaw = G.damp_ang(c.yaw, PI / 2, 3.0, dt)
	for q: Array in SIGHTS: if not _said.has(q[3]) and q[0] == at and along > q[1] and along < q[2] and (q.size() < 5 or q[4] == turns()): _said[q[3]] = true; if G.ui.bubbles.get(c) == null: _say(q[3])
const HOME_ := Vector3(5.75, 0, -0.35)
func _say(s: String) -> void: G.ui.say(cab.punch, s, 5.0); G.sfx.play("hum", cab.punch.global_position, -12.0, 0.62)
## At the right moment, without being asked: [from which end, from metre, to metre, what]. They are about things that really stand there: see ride.gdshader.
## Backwards (the last one says so) they come in the other order. The last ones of all: only if it turns round, or only if it does not.
const SIGHTS := [[1, 1000.0, 1050.0, "We go backwards for a while. The gulls come along all the same.", true], [1, 1506.0, 1512.0, "This is where Kettle turns round. It likes to do that in the dark.", true], [1, 1540.0, 1590.0, "And now forwards.", true], [0, 1040.0, 1058.0, "One more small tunnel, and then the harbour.", true],
	[0, 250.0, 262.0, "There is a deer on the left, if you are quick. It always looks up."], [0, 395.0, 420.0, "Now the viaduct. Twelve arches. I have counted them."], [0, 655.0, 690.0, "The long tunnel. Two hundred metres, and a lamp every sixteen."], [0, 800.0, 828.0, "Look to the left now."], [0, 1015.0, 1035.0, "Those are the roofs of the town. We are nearly there."],
	[1, 1142.0, 1182.0, "The gulls come along for the first part. They always do.", false], [1, 1422.0, 1452.0, "The same tunnel, from the other side. It is still two hundred metres.", false], [1, 2162.0, 2197.0, "One more small tunnel, and we are home."]]
func chat(p: Player) -> void:
	var c := cab.punch; var l := truths(p); var left := l.filter(func(s: String) -> bool: return not _said.has(s)); if left.is_empty(): for s: String in l: _said.erase(s)
	var s: String = (left if not left.is_empty() else l)[0]; _said[s] = true; c.goal = Vector3.INF; c.wave = 0.8; _say(s)
func truths(p: Player) -> Array[String]:
	var on := aboard(); var o: Array[String] = []; var q := folded(along); var n := on.size() + 1
	o.append("It is %s by the station clock. I set mine by it." % Station.oclock()); o.append("There are %d of us in this carriage, and I am one of them." % n if n > 1 else "")
	if act == "wait": o.append("We leave when you tell the driver. The pipe is by the front door."); o.append("If you miss it, you ring, and it comes back. Nobody has to run.")
	else:
		if at == 0 and q < TUN1 and along < SEA: o.append("After the long tunnel, look to the left. I won't say why.")
		if at == 1 and along > SEA: o.append("The sea is behind us now. It will be there tomorrow.")
		if at == 1 and along < SEA: o.append("We are going backwards. It is the only way out of a harbour.")
		if darkness(along) > 0.9: o.append("It is dark outside because we are in a tunnel. It passes.")
		o.append("This is the last carriage. At the back is a small platform, and the best view there is.")
	if rides > 0: o.append("This line has taken people %d %s so far, and every one of them arrived." % [rides, "time" if rides == 1 else "times"])
	if House.room(G.dog) == 2: o.append("Dogs travel free. So does everybody else.")
	if on.any(func(x: Player) -> bool: return x.mode == "rest"): o.append("Somebody is lying down over there. I shall stamp quietly.")
	if p.mug > 0.0: o.append("Careful, the cocoa is hot. That is the point of it.")
	o.append("The rails end at the harbour. In the long tunnel Kettle turns round, every time, and nobody has ever seen it do so." if turns() else "The line is a ring. Stay in your seat, and it always brings you back."); return o.filter(func(s: String) -> bool: return s != "")

# ---------------------------------------------------------------- night, title, and what is kept
## Everybody is at home now: a night's sleep, the title page, starting over. The train comes back as well, empty.
func home() -> void:
	for p: Variant in _dark.keys(): _dark[p].r.queue_free()
	_dark.clear(); cab.gaze.clear(); for p in G.players: if Carriage.here(p): G.house.forget(p); G.house._through(p, false)
	act = "wait"; at = 0; t = 0.0; v = 0.0; push = 0.0; along = 0.0; since = -1.0; told = false; fresh = false; called = [false, false]; _begun = -1.0; _stamped.clear(); _said.clear(); _mark.clear(); _put_train(); _strays()
func dump() -> Dictionary: return {"at": at if act == "wait" else 1 - at, "rides": rides, "sold": sold, "been": been}
func restore(d: Dictionary) -> void: rides = int(d.get("rides", 0)); sold = int(d.get("sold", 0)); been = d.get("been", false); act = "wait"; at = clampi(int(d.get("at", 0)), 0, 1) if real() else 0; along = at * SEA; since = -1.0; told = false; fresh = false; called = [false, false]; if train: _put_train()
