class_name Player
extends Kid
## You, or a friend beside you on the sofa. Keyboard + mouse or a gamepad, a springy camera, and a dotted arc to help you aim.

enum {LOST = -3, ANY, KEYS}       # `dev`: a controller's number, or one of these. ANY = you play alone and everything in reach is yours; LOST = a controller fell asleep
var dev := ANY; var brand := 0; var title := ""; var guid := ""; var seat := 0      # which place at the table, 0 to 3
var was := LOST; var slept := 0.0; var quiet := 0.0      # the number their controller had before it went quiet, and when that was; how long nobody has touched it
var peg := 0; var nap := 0.0      # whose clothes these are: 0 lives here, 1 to 3 are guests. And how long a controller that went quiet may still come back
var outfit := [0, 0, 0, 0, 3]; var bonks := 0; var streak := 0; var chain := 0.0; var cool := 0.0
## The name of one of your own buttons. Alone that is the plain action; together everyone has a set, "throw@2".
func act(a: String) -> String: return a if dev == ANY else a + "@" + str(seat)
## One tap, one action: physics and frame code both read these keys, so whoever acts first claims it.
var second := false              # does the button that rolls snowballs have something else to do just now? "Go to bed", "Stay at home": see Main._interact
func tap(a: String) -> bool:
	if cool > 0.0 or not Input.is_action_just_pressed(act(a)): return false
	cool = 0.2; return true
func on(a: String) -> bool: return Input.is_action_pressed(act(a))
func hit(a: String) -> bool: return Input.is_action_just_pressed(act(a))
func paint() -> Color: return G.COATS[outfit[0]]
## Only your own view shows where you aim: each has a layer to itself.
func sit_down(at_: int) -> void: seat = at_; for m: VisualInstance3D in [dots, land]: m.layers = 1 << (10 + seat)

var cam_yaw := 0.6; var cam_pitch := -0.16; var cam: Camera3D
var dist := 4.2; var shake := 0.0; var sled: Sled; var dots: MultiMeshInstance3D; var land: MeshInstance3D
var lens_up := false; var lens_arms := [2.05, 0.42, 0.0]            # holding a camera to your eye, and how
var kit := {"breath": "", "ball": "", "carry": ""}      # sweets, snow and things on a string: see goods.gd
var roll: Dictionary = {}; var cozy := 0.0; var idle := 0.0; var skated := 0.0
var full := -1.0; var soon := INF       # how long the wind-up has been complete, and when the next snowball reaches you
var _aim_mat: StandardMaterial3D; var _focus := Vector3.ZERO; var _fov := 58.0; var _hold := 0.0; var _want_throw := false; var _side := 0.5; var _swing := 0.0; var _swing_to := 0.0

var _looked := 0.0               # how long your own hand on the camera still counts
## Carried along: the camera comes round behind you, unless you are looking at something.
func settle(y: float, pitch: float, dt: float) -> void:
	if G.snap and G.snap.up(self): return
	_looked = maxf(0.0, _looked - dt); if _looked <= 0.0: cam_yaw = G.damp_ang(cam_yaw, y, 1.9, dt); cam_pitch = G.damp(cam_pitch, pitch, 1.4, dt)

static var _spot: ArrayMesh      # where your throw will land, the same for everybody
func _ready() -> void:
	cam = Camera3D.new(); cam.fov = 58; cam.near = 0.08; cam.far = 420; get_parent().add_child.call_deferred(cam)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
	var sm := BoxMesh.new(); sm.size = Vector3.ONE * 0.055; mm.mesh = sm; mm.instance_count = 26
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.albedo_color = Color(1.0, 0.62, 0.35, 0.85); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.disable_fog = true
	_aim_mat = m; dots = MultiMeshInstance3D.new(); dots.multimesh = mm; dots.material_override = m; dots.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; dots.top_level = true; dots.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF; dots.visible = false; add_child(dots)
	if _spot == null: _spot = Vox.new().sample(MK.new().torus(Vector3.ZERO, 0.24, 0.02, Color.WHITE, 24, 5), 0.05).mesh(0.05)
	land = MeshInstance3D.new(); land.mesh = _spot; land.material_override = m; land.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; land.top_level = true; land.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF; land.visible = false; add_child(land); sit_down(seat)

func look_input(d: Vector2) -> void:
	if d.length_squared() > 0.000004: _swing = 0.0; _looked = 3.0      # you know best where to look
	if G.snap: d *= G.snap.steady(self)
	cam_yaw -= d.x; cam_pitch = clampf(cam_pitch - d.y * (-1.0 if G.cfg.invert else 1.0), -1.15, 0.75)
	idle = 0.0; Chat.touched(self, d)

var _dash := false; var _ducked := false; var turning := 0.0      # how long a key has been turning you: see Keys.ease_in
## What you pressed a moment too early is not forgotten: a click, a hop or a grab counts for MEMORY seconds, and a button you never let go of
## (through a bonk, through "3, 2, 1") takes up where it was.
const MEMORY := 0.15
var _late := 0.0; var _hop := 0.0; var _grab := 0.0; var _still := false
## Back from a menu: the button that closed it must not make you duck.
func let_go() -> void: _ducked = InputMap.has_action(act("crouch")) and on("crouch"); _dash = false; _want_throw = false; _late = 0.0; _hop = 0.0; _grab = 0.0; _still = false

func control(dt: float) -> void:
	_late = maxf(0.0, _late - dt); _hop = maxf(0.0, _hop - dt); _grab = maxf(0.0, _grab - dt)
	var stick: Vector2 = Keys.ease_in(self, G.party.steer(self, "look_"), dt)
	# slower up and down, and slower while you aim: a thumb is not a wrist
	if stick.length() > 0.05 and (G.house == null or G.house.tv.holder != self): look_input(stick * stick.length() * Vector2(1.0, 0.75) * dt * (2.9 if charge < 0.0 else 1.7) * G.cfg.sens)
	var mv: Vector2 = G.party.steer(self)
	wish = Basis(Vector3.UP, cam_yaw) * Vector3(mv.x, 0, mv.y)
	# click the left stick to run until you stop, or hold the shoulder button
	if hit("dash"): _dash = not _dash
	_ducked = _ducked and on("crouch")
	crouch = on("crouch") and not _ducked and mode == "free"; if mv.length() < 0.3 or crouch: _dash = false
	run = (_dash or on("run")) and mode in ["free", "ride"]
	face = NAN; look_at_p = G.friends.who.position + Vector3.UP * G.friends.who.size if G.friends.who and G.friends.talker == self else Vector3.INF
	if mv.length() > 0.1 or charge >= 0.0: idle = 0.0
	if G.snap and G.snap.up(self): G.snap.hands(self, dt); return
	if G.cook and G.cook.up(self): wish = Vector3.ZERO; charge = -1.0; _want_throw = false; G.cook.hands(self, mv); return
	if G.naughty and G.naughty.holds(self): wish = Vector3.ZERO; charge = -1.0; _want_throw = false; return
	if G.house and G.house.tv.holder == self: wish = Vector3.ZERO; G.house.tv.hands(self, dt, mv, stick); return
	if G.fish and G.fish.at(self): wish = Vector3.ZERO; G.fish.hands(self, dt, mv); return
	if HarbourPlay.on(self): wish = Vector3.ZERO; HarbourPlay.me.hands(self, dt, mv); return
	if mode in ["sit", "rest"]:
		if mv.length() > 0.4 and (mode == "sit" or cozy > 0.8) or hit("jump"): stand_up()
		return
	if mode == "angel":
		if (mv.length() > 0.4 or hit("jump")) and _air > 1.0:
			var good := _air > 2.2; get_up()
			if good: G.main.task("angel")
		return
	if mode in ["sled", "glide", "queue"]: charge = -1.0 if mode != "sled" else charge; return
	if mode == "sleigh": G.visit.hands(self); return
	if mode == "pillion": return
	if mode == "lift": _hop = 0.0
	elif hit("jump"): _hop = MEMORY
	if _hop > 0.0 and grounded and can_act(): _hop = 0.0; hop()
	if House.here(self): charge = -1.0; pack_t = -1.0; _want_throw = false; return      # no snow in the house
	if mode == "roll":
		if tap("roll") or tap("interact"): G.builds.set_down(self)
		return
	if G.fight.state == "count" and in_fight: wish = Vector3.ZERO
	if can_act() and mode == "free" and grounded and not in_fight and not (G.friends.asking and G.friends.talker == self) and not second and tap("roll"): G.builds.start_roll(self)
	if hit("wall") and can_act() and mode == "free" and grounded: G.builds.place_wall(self)
	if hit("angel") and not in_fight: lie_down()
	soon = G.balls.coming(self) if in_fight and G.fight.state == "play" else INF
	if hit("pack") and soon < 0.75: _grab = MEMORY
	if _grab > 0.0 and soon < 0.75 and _reach <= 0.0 and can_act(): _grab = 0.0; reach_out(CATCH[G.cfg.difficulty])
	elif on("pack") and _reach <= 0.0: start_pack()
	# hold to wind up, let go to throw. An empty mitten scoops one up first, so a click always does something.
	var wait := in_fight and G.fight.state == "count"
	if wait: _want_throw = false; _still = true
	elif _still and can_act() or _late > 0.0 and can_act(): _want_throw = on("throw") or not _still; _still = false; _late = 0.0
	if not on("throw"): _still = false
	if hit("throw") and not wait:
		_want_throw = true
		if ammo > 0: pack_t = -1.0   # a throw always beats packing
	if _want_throw and not on("throw"):
		if charge >= 0.0: _release(); _want_throw = false
		elif pack_t < 0.0 and ammo > 0 and can_act(): charge = 0.25; _release(); _want_throw = false
		elif pack_t < 0.0 and not can_act(): _want_throw = false; _late = MEMORY
	if _want_throw and can_act() and pack_t < 0.0:
		if ammo <= 0: start_pack()
		elif on("throw"):
			mug = 0.0
			charge = minf(1.0, maxf(charge, 0.0) + dt / (0.34 if blizzard > 0.0 else (0.55 if warm > 0.0 else 0.75)))
	if not can_act(): charge = -1.0
	if charge < 1.0: full = -1.0
	elif full < 0.0: full = 0.0; G.sfx.ui("gold", -4.0); G.pad.buzz(0.12, 0.0, 0.04)
	else: full += dt
	if charge >= 0.0: face = cam_yaw

## The golden moment: just as your arm is all the way back. Let go then, and the ball flies faster than anybody can duck.
## Both moments are long enough for somebody who waits for the colour (a quarter of a second) in front of a television that shows it late
## (a tenth), on every level. A shade too early (EARLY) is golden as well.
const GOLD := [0.50, 0.44, 0.38]; const CATCH := [0.60, 0.52, 0.48]; const EARLY := 0.05
func golden() -> bool: return full >= 0.0 and full < GOLD[G.cfg.difficulty] and charge >= 1.0
func facing() -> float: return cam_yaw
func caught(b: Balls.Ball) -> void: super.caught(b); back = true; G.pad.buzz(0.7, 0.5, 0.16, self)

func aim_vel(c: float) -> Vector3:
	var pitch := clampf(cam_pitch + 0.13, -1.0, 1.1)
	var d := Basis(Vector3.UP, cam_yaw) * Vector3(0, sin(pitch), -cos(pitch))
	return d * lerpf(9.5, 21.0, c) * (1.22 if golden() else 1.0)

func _release() -> void:
	yaw = cam_yaw; var gold := golden(); var v := aim_vel(charge)
	if full < 0.0 and charge < 1.0 and charge > 1.0 - EARLY / 0.75: gold = true; v = aim_vel(1.0) * 1.22
	if G.cfg.aim_help: v = _assist(v)
	shake = 0.05 + charge * 0.06; G.pad.buzz(0.25 + charge * 0.4, 0.0, 0.08)
	throw_at(v, gold)
	if gold: note("gold"); G.sfx.ui("point", -7.0, 1.7); G.pad.buzz(0.5, 0.2, 0.09)

## If the throw would nearly brush a friend, bend it just enough to land. Kind, not magic.
func _assist(v: Vector3) -> Vector3:
	var best := 1.05; var out := v; var h := hand()
	var who: Array = G.fight.marks(self); for k in G.kids: if k != self and not (in_fight and (k.team == team or not k.in_fight)): who.append([k.chest(), G.flat(k.vel)])
	for q: Array in who:
		var t: float = G.flat(q[0] - h).length() / maxf(1.0, G.flat(v).length())
		if t > 2.0: continue
		var p := h + v * t + Vector3.DOWN * 0.5 * Balls.GRAV * t * t
		var tgt: Vector3 = q[0] + q[1] * t      # who walks keeps walking: anything less, and the help spoils a throw that was good
		var e := p.distance_to(tgt)
		if e < best: best = e; out = v if e < 0.22 else v + (tgt - p) / maxf(t, 0.15) * 0.85
	return out

func bonk(dir: Vector3, big := false) -> void:
	if mode == "sit" and not G.fish.at(self): stand_up()
	if mode == "roll": G.turn(self, func() -> void: G.builds.set_down(self))
	if mode == "angel": get_up()
	super.bonk(dir, big); shake = 0.3; G.pad.buzz(0.6, 0.9, 0.28, self); G.ui.splat(self); _want_throw = false; _still = on("throw")
	G.sfx.play("oof1", position, -5.0, 1.0)

func sit_at(p: Vector3, look_dir: Vector3) -> void:
	mode = "sit"; vel = Vector3.ZERO; position = p + Vector3.UP * 0.02; yaw = G.yaw_of(look_dir); charge = -1.0; cozy = 0.0
func stand_up() -> void:
	if House.here(self): G.house.rise(self); return
	mode = "free"; position = G.world.push_out(position + Basis(Vector3.UP, yaw) * Vector3(0, 0, -0.55), 0.27); _sqv += 3.0

func after(dt: float) -> void:
	if skating: skated += vel.length() * dt; G.days.tally("skated", vel.length() * dt); if skated > 60.0: skated = 0.0; G.main.task("skate")
	idle += dt
	if mode in ["sit", "rest"]: cozy += dt
	if mode == "glide" and ride: _chase(dt)
	# dotted arc
	var show := charge >= 0.0
	dots.visible = show; land.visible = show; _aim_mat.albedo_color = Color(1.0, 0.86, 0.25, 1.0) if golden() else Color(1.0, 0.62, 0.35, 0.85)
	if show:
		var p := hand() + shown() - position; var v := aim_vel(charge); var hit := false
		for i in 26:
			if not hit:
				for s in 3:
					v.y -= Balls.GRAV * 0.018; p += v * 0.018
					if G.world.ground(p.x, p.z) > p.y or not G.world.touch(p, 0.05).is_empty(): hit = true; break
			var sc := 0.0 if hit and i > 0 else lerpf(1.0, 0.45, i / 26.0)
			dots.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * maxf(sc, 0.001)), p))
		land.visible = hit; land.position = p + Vector3.UP * 0.05
	_camera(dt)

## In a talk the camera steps aside, so that you see who you are talking to and not your own hat.
var _lean := 0.0
func swing_to(k: Kid) -> void:
	if mode != "free": return
	var y := G.yaw_of(k.position - position); var s := 1.0 if wrapf(cam_yaw - y, -PI, PI) >= 0.0 else -1.0
	for i in 2:
		_swing_to = y + s * 0.62; var back := Basis(Vector3.UP, _swing_to) * Basis(Vector3.RIGHT, cam_pitch) * Vector3(0, 0, 1); var free := true
		for q: float in [1.6, 2.4, 3.2, 4.0]: if _cam_hit(position + Vector3.UP * 1.28 + back * q): free = false
		if free: break
		s = -s
	_swing = 1.6; _swing_k = 4.0; _swing_p = NAN
	if G.cfg.calm: cam_yaw = _swing_to; cam_pitch = clampf(cam_pitch, -0.30, -0.06); _swing = 0.0      # a cut
var _swing_k := 4.0; var _swing_p := NAN
## The same for the cat, who is small and sits at your feet or on your lap. Touch the camera and it is yours again.
func look_in(y: float, pitch: float, secs: float, k: float) -> void: _swing_to = y; _swing_p = pitch; _swing = secs; _swing_k = k
func clear_view(y: float, pitch: float) -> bool:
	var back := Basis(Vector3.UP, y) * Basis(Vector3.RIGHT, pitch) * Vector3(0, 0, 1)
	return [1.0, 1.7, 2.4, 2.9].all(func(q: float) -> bool: var p := position + Vector3.UP * 1.1 + back * q; return not _cam_hit(p) and G.world.ground(p.x, p.z) + 0.3 < p.y)
func _camera(dt: float) -> void:
	var seated := mode == "sit"
	if _swing > 0.0: _swing -= dt; cam_yaw = G.damp_ang(cam_yaw, _swing_to, _swing_k, dt); cam_pitch = G.damp(cam_pitch, clampf(cam_pitch, -0.30, -0.06) if is_nan(_swing_p) else _swing_p, _swing_k, dt)
	var want: float = {"glide": 4.9 + minf(vel.length() * 0.09, 1.7), "lift": 5.4, "queue": 4.6, "sled": 5.2, "ride": 5.0, "pillion": 7.0, "sleigh": 6.4 if G.visit.act != "up" else 7.2}.get(mode, 4.1)
	if charge >= 0.0: want = 2.9
	elif mode == "roll": want = 4.7
	elif seated: want = 5.0 if lap == 0 else 2.9
	elif G.cat and G.cat.pal == self and mode == "free" and (G.cat.pet > 0.0 or G.cat.act == "here" and vel.length() < 0.6 and G.flat(G.cat.position - position).length() < 1.3): want = 2.9
	elif crouch: want = 3.4
	var eye_h := 1.28 if not crouch else 0.98
	if seated or mode == "sled": eye_h = 1.0 if lap == 0 else 0.86
	if want == 2.9 and mode == "free" and charge < 0.0: eye_h = 0.72      # down where the cat is
	if mode == "angel": eye_h = 0.5; want = 3.6
	var indoors := House.here(self); if indoors: want = {"sit": 3.9, "rest": 3.3}.get(mode, 3.7); eye_h = {"sit": 1.05, "rest": 0.55}.get(mode, 1.22); if mode == "sit" and House.at_tv(self): eye_h = 1.55; want = 3.4      # over your own hat, so that you see the screen
	if indoors and position.x > 0.0: var q := Carriage.view(mode); want = q.x; eye_h = q.y
	if indoors and position.z < 0.0: var q := Grocery.view(mode); want = q.x; eye_h = q.y
	if mode == "ride": eye_h = 1.12
	if mode == "glide": eye_h = 1.22
	if mode == "lift": eye_h = 1.05
	if mode in ["ride", "pillion"] and mount is Dragon: eye_h = 1.35; want = 6.2 if not mount.air else 7.4 + clampf(vel.length() * 0.08, 0.0, 1.0)
	if mode == "sleigh": eye_h = 1.55 if G.visit.act != "up" else 1.9
	_side = G.damp(_side, 0.62 if charge >= 0.0 else ((0.0 if G.visit.act != "up" else 1.7 * signf(G.visit.aboard.get(self, {"at": Vector3.RIGHT}).at.x)) if mode == "sleigh" else 0.0 if seated or mode in ["sled", "angel", "glide", "lift"] else (0.38 if mode != "ride" else 0.85)), 7.0, dt)
	if seated and idle > 5.0 and lap == 0: cam_yaw += dt * 0.05; cam_pitch = G.damp(cam_pitch, -0.14, 0.4, dt)
	if Group.last > 0 and G.fight.state == "end": _side = G.damp(_side, -1.95, 14.0, dt)      # the prizes hang on the left
	if G.naughty.busy(self) and G.naughty.act != "dark": # from further off and above, so that you can see all of them, and yourself in the middle
		if G.naughty.act == "come": want = 7.4; eye_h = 0.8
		else: want = 4.5; eye_h = 0.35
		_side = G.damp(_side, 0.0, 5.0, dt); if G.naughty.act == "down" or G.naughty.t < 2.5: cam_pitch = G.damp(cam_pitch, -0.38 if G.naughty.act == "come" else -0.66, 3.0, dt)
	elif mode == "angel": cam_pitch = G.damp(cam_pitch, -1.0, 2.0, dt)
	var b := Basis(Vector3.UP, cam_yaw) * Basis(Vector3.RIGHT, cam_pitch)
	var tgt := shown() + Vector3.UP * eye_h
	_focus = tgt if _focus.distance_to(tgt) > 6.0 else Vector3(G.damp(_focus.x, tgt.x, 18.0, dt), G.damp(_focus.y, tgt.y, 10.0, dt), G.damp(_focus.z, tgt.z, 18.0, dt))
	var from := _focus + b.x * _side
	dist = G.damp(dist, want, 6.0, dt)
	var d := dist
	for i in range(1, 14):
		var p := from + b.z * dist * i / 13.0
		if indoors and not House.clear(p): d = maxf(0.55, dist * (i - 1) / 13.0); break
		if not indoors and (G.world.ground(p.x, p.z) + 0.22 > p.y or _cam_hit(p)): d = maxf(0.7, dist * (i - 1) / 13.0); break
	var cp := from + b.z * d
	if not indoors: cp.y = maxf(cp.y, G.world.ground(cp.x, cp.z) + 0.25)
	shake = maxf(0.0, shake - dt * 0.6)
	cam.global_position = cp + b * Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * (shake * 0.12 if not G.cfg.calm else 0.0)
	cam.basis = b
	var sp := vel.length()
	_fov = G.damp(_fov, 58.0 + (6.0 if run and sp > 4 else 0.0) + (clampf(sp * 1.1, 0, 16) if mode in ["sled", "glide"] else 0.0) + (clampf(sp * 0.9 - 4.0, 0, 6) if mode == "ride" else 0.0) - (7.0 if charge >= 0.0 else 0.0) - (6.0 if seated else 0.0), 5.0, dt)
	if G.cfg.calm: _fov = 58.0
	cam.fov = _fov; if G.snap.up(self): G.snap.look(self); return
	if G.fish.at(self): G.fish.shoot(self, dt); return
	_lean = move_toward(_lean, 1.0 if G.house.tv.holder == self else 0.0, dt * 1.6); if _lean > 0.0: # a seat in the front row
		var s: Array = G.house.tv.seat(self); var k := smoothstep(0.0, 1.0, _lean); cam.global_transform = cam.global_transform.interpolate_with(s[0], k); cam.fov = lerpf(cam.fov, s[1], k)
	Chat.shoot(self, dt); G.cook.look(self, dt)

## On the way down the camera looks where you are going, and a little further down the steeper it gets. Touch it, and for a moment it is yours.
func _chase(dt: float) -> void:
	_looked = maxf(0.0, _looked - dt); if _looked > 1.6 or ride.held and _looked > 0.0: return
	var to := ride.yaw if ride.speed() < 2.0 else G.yaw_of(ride.v); cam_yaw = G.damp_ang(cam_yaw, to, 3.4 if not ride.air else 2.0, dt); var ahead := G.fwd(to); var fall := (G.world.ground(position.x + ahead.x * 9.0, position.z + ahead.z * 9.0) - G.world.ground(position.x, position.z)) / 9.0
	cam_pitch = G.damp(cam_pitch, clampf(atan(fall) * 0.85 - 0.16 - (0.10 if ride.air else 0.0), -0.75, 0.10), 2.4, dt)
func _cam_hit(p: Vector3) -> bool:
	for b: Dictionary in G.world.boxes:
		if p.y > b.h or b.kind == "wall": continue
		var l := World._box_local(b, p.x, p.z)
		if absf(l.x) < b.hx + 0.25 and absf(l.y) < b.hz + 0.25: return true
	return false
