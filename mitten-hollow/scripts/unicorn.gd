class_name Unicorn
extends Node3D
## Lives in the round stable at the far end of Lantern Lane, and has been waiting for somebody with an apple.
## House rules: it never leaves you behind, never throws anybody off, and steps aside when you want to get past.

const NAMES := [["Marzipan", "says Bram"], ["Moonbeam", "says Otis"], ["Comet", "says Wren"], ["Bramble", "says Juniper"], ["Sir Sparkle", "says Pip. Loudly"], ["Starling", "says nobody yet"], ["Snowdrop", "says nobody yet"], ["Clementine", "says nobody yet"]]
const COAT := Color("f7f0fb"); const HAIR := [Color("ff6fa6"), Color("a87bf0"), Color("63bdf7"), Color("7fe0b4"), Color("ffd35c")]; const GOLD := Color("ffd069")
const BACK := 0.47                       # how high a child's boots would be, sitting on its back
const TROT := 4.6; const GALLOP := 9.4

var coat := COAT; var hair: Array = HAIR; var gold := GOLD; var rug := Color("8a5cc0")      # its cousins in the woods have their own
var stays := false                       # asked to wait in the yard: see Pets.other
var post := Vector3.INF                  # where it lives, if that is not simply beside you
var rider: Player; var pal: Player       # who sits on it, and who it keeps an eye on
var met := false; var title := ""; var offered := false; var rides := 0
var act := "stay"; var t := 4.0; var goal := Vector3.ZERO; var vel := Vector3.ZERO; var sp := 0.0; var yaw := 0.0; var vy := 0.0; var air := false; var pet := 0.0; var happy := 0.0
var body: Node3D; var neck: Node3D; var head: Node3D; var tail: Node3D; var eyes: Node3D; var legs: Array[Node3D] = []; var ears: Array[Node3D] = []
var W := {}; var _pose := Moves.Pose.new(Moves.UNI); var _shot: Moves.Clip; var _shot_t := 0.0; var _t := 0.0; var _ph := 0.0; var _stuck := 0.0; var _side := 1.0; var _was := Vector3.ZERO; var _was_yaw := 0.0; var _sway := 0.0; var _swayv := 0.0
var _slope := 0.0; var _look := Vector2.ZERO; var _wink := 3.0; var _leap_u := 0.0; var _beat := [false, false, false, false]; var _bow: Node3D; var _hello := 0.0; var _said := 0.0; var _far := 0.0; var _best := INF; var _idle := 0.0; var _rug: MeshInstance3D; var _off := 0.0

func _ready() -> void:
	var m := G.lined(1.0); var v := 0.03; var shade := coat.darkened(0.05)
	body = Node3D.new(); add_child(body)
	body.add_child(MK.new().of(MK.FUR).ball(Vector3(0, 0.575, 0.01), Vector3(0.185, 0.185, 0.33), coat, 18).ball(Vector3(0, 0.59, -0.20), Vector3(0.178, 0.195, 0.175), coat, 16).ball(Vector3(0, 0.595, 0.21), Vector3(0.190, 0.190, 0.185), coat, 16).ball(Vector3(0, 0.50, 0.02), Vector3(0.15, 0.13, 0.27), shade, 14)
		.of(MK.EAR).ball(Vector3(0.17, 0.62, 0.27), Vector3(0.03, 0.05, 0.05), hair[4], 7, 0.25).ball(Vector3(-0.17, 0.62, 0.27), Vector3(0.03, 0.05, 0.05), hair[4], 7, 0.25).cubes(v, m, true, true))
	# a quilted rug, so that nobody sits in the cold
	_rug = MK.new().of(MK.KNIT).lathe([Vector2(0.205, -0.15), Vector2(0.212, 0.0), Vector2(0.205, 0.15)], Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(0, 0.575, 0.02)), rug, 26).torus(Vector3(0, 0.575, -0.135), 0.210, 0.016, gold, 26, 6, 0, 0, Vector3(PI / 2, 0, 0)).torus(Vector3(0, 0.575, 0.175), 0.210, 0.016, gold, 26, 6, 0, 0, Vector3(PI / 2, 0, 0)).cubes(v, m, true, true); body.add_child(_rug)
	neck = Node3D.new(); neck.position = Vector3(0, 0.68, -0.27); body.add_child(neck)
	var n := MK.new().of(MK.FUR).tube([Vector3(0, -0.05, 0.02), Vector3(0, 0.12, -0.05), Vector3(0, 0.30, -0.13)], 0.125, coat, 14, 0, 0, 0.092)
	n.of(MK.CLOTH); for i in 8: var k := i / 7.0; n.ball(Vector3(0.030 * (1 if i % 2 else -1), lerpf(-0.03, 0.42, k), lerpf(0.155, -0.030, k)), Vector3(0.074, 0.078, 0.082), hair[i % 4], 9).ball(Vector3(0.105 * (1 if i % 2 else -1), lerpf(-0.06, 0.34, k), lerpf(0.075, -0.075, k)), Vector3(0.034, 0.085, 0.052), hair[(i + 1) % 4], 8)
	neck.add_child(n.cubes(v, m, true, true))
	head = Node3D.new(); head.position = Vector3(0, 0.34, -0.15); neck.add_child(head)
	var h := MK.new().of(MK.FUR).ball(Vector3(0, 0.035, -0.045), Vector3(0.122, 0.118, 0.142), coat, 16).cyl(Vector3(0, 0.015, -0.10), Vector3(0, -0.045, -0.235), 0.098, 0.076, coat, 13).ball(Vector3(0, -0.050, -0.240), Vector3(0.082, 0.068, 0.062), Color("ffd3dc"), 12)
	h.of(MK.LEATHER).ball(Vector3(0.036, -0.035, -0.296), Vector3(0.012, 0.012, 0.010), Color("c9808f"), 6).ball(Vector3(-0.036, -0.035, -0.296), Vector3(0.012, 0.012, 0.010), Color("c9808f"), 6)
	h.of(MK.CLOTH).ball(Vector3(0.0, 0.150, -0.01), Vector3(0.072, 0.056, 0.090), hair[0], 9).ball(Vector3(0.052, 0.110, -0.120), Vector3(0.046, 0.066, 0.036), hair[1], 8).ball(Vector3(-0.040, 0.122, -0.115), Vector3(0.042, 0.052, 0.036), hair[2], 8)
	head.add_child(h.cubes(0.025, m, true, true))
	# the horn: a gold and cream twist, with a light of its own
	var o := MK.new().of(MK.GLASS); var tip := Vector3(0, 0.27, -0.13); for i in 9: var k := i / 9.0; o.cyl(tip * k, tip * (k + 0.13), lerpf(0.040, 0.010, k), lerpf(0.036, 0.007, k), gold if i % 2 == 0 else Color("fff3d0"), 8, 1.15)
	var hn := o.cubes(0.018, m, false); hn.position = Vector3(0, 0.125, -0.115); head.add_child(hn)
	eyes = Node3D.new(); eyes.position = Vector3(0, 0.040, -0.095); head.add_child(eyes); var e := MK.new()
	for s: float in [-1.0, 1.0]:
		e.of(MK.PLAIN).ball(Vector3(s * 0.112, 0, 0), Vector3(0.018, 0.043, 0.032), Color("3a2a4c"), 10).ball(Vector3(s * 0.120, -0.014, -0.004), Vector3(0.014, 0.018, 0.018), Color("8a6ad0"), 7, 0.15).ball(Vector3(s * 0.128, 0.016, -0.010), Vector3(0.006, 0.012, 0.010), Color.WHITE, 6, 0.8)
		var q := Node3D.new(); q.position = Vector3(s * 0.078, 0.120, 0.020); head.add_child(q); ears.append(q)
		q.add_child(MK.new().of(MK.EAR).lathe([Vector2(0.030, -0.02), Vector2(0.036, 0.035), Vector2(0.018, 0.085), Vector2(0.001, 0.105)], Transform3D(Basis(Vector3.BACK, -s * 0.25) * Basis.from_scale(Vector3(1, 1, 0.6)), Vector3.ZERO), coat, 10).ball(Vector3(s * 0.006, 0.035, -0.018), Vector3(0.017, 0.032, 0.010), Color("ffc4d2"), 7).cubes(0.022, m, true, true))
	eyes.add_child(e.cubes(0.013, m, false))
	tail = Node3D.new(); tail.position = Vector3(0, 0.68, 0.37); body.add_child(tail); var l := MK.new().of(MK.CLOTH)
	for i in 4: var x := (i - 1.5) * 0.042; var z := 0.03 * (i % 2); l.tube([Vector3(0, 0, 0), Vector3(x * 0.7, 0.035, 0.09 + z), Vector3(x * 1.3, -0.11, 0.185 + z), Vector3(x * 1.5, -0.30, 0.170 + z), Vector3(x * 0.6, -0.44, 0.215 + z)], 0.050, hair[i], 8, 0, 0, 0.022)
	tail.add_child(l.cubes(v, m, true, true))
	for p: Vector3 in [Vector3(-0.105, 0.44, -0.235), Vector3(0.105, 0.44, -0.235), Vector3(-0.105, 0.44, 0.255), Vector3(0.105, 0.44, 0.255)]:
		var q := Node3D.new(); q.position = p; body.add_child(q); legs.append(q)
		q.add_child(MK.new().of(MK.FUR).cyl(Vector3(0, -0.36, 0), Vector3(0, 0.05, 0), 0.052, 0.085, coat, 10).ball(Vector3(0, -0.335, 0), Vector3(0.070, 0.055, 0.072), coat.lerp(Color.WHITE, 0.6), 9).of(MK.BRASS).cyl(Vector3(0, -0.44, -0.004), Vector3(0, -0.365, 0), 0.068, 0.058, gold, 10).cubes(0.025, m, true, true))
	morning()

## A ribbon from the shop with the badger in it.
func wear(yes: bool) -> void:
	if yes == (_bow != null): return
	if _bow: _bow.queue_free(); _bow = null; return
	var rose := Color("ff5f8f"); var k := MK.new().of(MK.CLOTH).torus(Vector3(0, 0.10, -0.035), 0.118, 0.020, rose, 18, 6, 0, 0, Vector3(-0.42, 0, 0)).ball(Vector3(-0.055, 0.045, -0.178), Vector3(0.055, 0.042, 0.022), rose, 9, 0, 0, Vector3(0, 0, 0.35)).ball(Vector3(0.055, 0.045, -0.178), Vector3(0.055, 0.042, 0.022), rose, 9, 0, 0, Vector3(0, 0, -0.35)).ball(Vector3(0, 0.042, -0.190), Vector3.ONE * 0.026, rose.lightened(0.3), 8)
	k.cyl(Vector3(-0.012, 0.03, -0.185), Vector3(-0.05, -0.075, -0.185), 0.018, 0.024, rose, 6).cyl(Vector3(0.012, 0.03, -0.185), Vector3(0.05, -0.075, -0.185), 0.018, 0.024, rose, 6)
	_bow = k.cubes(0.024, G.lined(1.0), true, true); neck.add_child(_bow)

# ---------------------------------------------------------------- you and the unicorn
func shown() -> Vector3: return get_global_transform_interpolated().origin if is_inside_tree() else position
func _yard() -> Vector3: var q := G.days.home * Vector3(3.6, 0, 7.2); return G.world.at(q.x, q.z)
static func home() -> Vector3: return G.world.at(Lane.STABLE.x, Lane.STABLE.y)
func called() -> String: return title if title != "" else "the unicorn"
## Each morning a friend waits outside your door. A stranger waits in the stable.
func morning() -> void:
	if rider: dismount()
	act = "stay"; t = randf_range(4, 9); vel = Vector3.ZERO; sp = 0.0; pet = 0.0; vy = 0.0; air = false; pal = null; _shot = null
	if met and G.days: var q := G.days.home * Vector3(3.6, 0, 7.2); position = G.world.at(q.x, q.z); yaw = G.yaw_of(G.days.home.basis * Vector3(-1.0, 0, 0.6))
	else: position = home(); yaw = PI / 2
	goal = position; _was = position; _rug.visible = met; reset_physics_interpolation()

## 1 at its nose, 2 at its side, 0 too far away.
func near(p: Player) -> int:
	if rider or air or absf(position.y - p.position.y) > 0.9: return 0
	var l := Basis(Vector3.UP, -yaw) * G.flat(p.position - position)
	if Vector2(l.x, l.z + 0.55).length() < 1.05 and l.z < -0.42: return 1
	return 2 if Vector2(maxf(absf(l.x) - 0.1, 0.0), maxf(absf(l.z) - 0.35, 0.0)).length() < 0.95 else 0
func offer(p: Player) -> Array:
	var k := near(p); if k == 0 or p.in_fight or pet > 0.0: return []
	if not met: return ["interact", "Hold out a star apple", befriend]
	if title == "" and not offered: return ["interact", "Give the unicorn a name", G.main._name_uni]
	if k == 1 and self == G.uni: return ["interact", "Pet %s" % called(), do_pet] + G.pets.other(self, p)
	return ["interact", "Pet %s" % called(), do_pet] if k == 1 else ["interact", "Climb on %s" % (called() if title != "" else "the unicorn"), mount.bind(p)]

func befriend() -> void:
	met = true; pal = G.player; happy = 6.0; t = 6.0; act = "stay"; _rug.visible = true; act_out("rear"); G.player.pack_t = -1.0
	G.sfx.play("pack", position, -8.0, 1.3)
	G.sfx.play("whinny", position, -1.0); G.sfx.play("shimmer", position, -4.0); G.fx.sparkle(position + Vector3.UP * 1.1, 34, Color("ffd9f0")); G.fx.hearts(position + Vector3.UP * 1.3, 9); G.player.cheer = 1.4
	G.ui.banner("A friend for life", "It would like to come home with you.", 5.0); G.days.note("Met a unicorn at the far end of Lantern Lane. A real one. It likes star apples."); G.days.mark("uni"); G.goods.furnish(); G.main.save_game()
func christen(n: String) -> void:
	offered = true; if n == title: return
	G.friends.uni_named(n); title = n; act_out("nod"); happy = 4.0; G.sfx.play("nicker", position, -2.0); G.sfx.ui("done", -5.0); G.ui.toast("%s nods. Twice. That must be the name." % n, 4.0); G.days.note("The unicorn is called %s now." % n); G.main.save_game()
func do_pet() -> void:
	pal = G.player; pet = 3.0; act = "stay"; t = 5.0; happy = 4.0; vel = Vector3.ZERO; sp = 0.0; goal = position; G.player.pack_t = -1.0;
	G.fx.hearts(position + Vector3.UP * 1.25, 7); G.sfx.play("nicker", position, -3.0, randf_range(0.95, 1.06)); G.main.task("uni")

func mount(p: Player) -> void:
	if rider: return
	G.friends.stop(); rider = p; pal = p; p.mode = "ride"; p.mount = self; p.charge = -1.0; p.pack_t = -1.0; p.crouch = false; p.grounded = true; p.vy = 0.0; pet = 0.0; _shot = null; act = "ride"; rides += 1; _off = 0.35; p.mug = 0.0
	G.sfx.play("nicker", position, -5.0, 1.05); G.sfx.play("scoop", position, -10.0); G.fx.sparkle(position + Vector3.UP, 12, Color("ffd9f0")); G.main.task("ride"); happy = 3.0; _place_rider()
	if rides == 1 and self == G.uni: G.be(p); G.ui.toast("Hold %s to gallop, %s to leap" % [G.main.key("run"), G.main.key("jump")], 5.0)
func dismount() -> void:
	var p := rider; if p == null: return
	rider = null; p.mode = "free"; p.tip = 0.0; p.charge = -1.0; p.vy = 0.0; act = "stay"; t = 6.0; goal = position; var best := Vector3.INF; var far := INF
	for q: Vector3 in [Vector3(-0.75, 0, 0.0), Vector3(0.75, 0, 0.0), Vector3(-0.75, 0, 0.5), Vector3(0.75, 0, 0.5), Vector3(0, 0, 1.0)]: # the side where there is room
		var a := position + Basis(Vector3.UP, yaw) * q; var b := G.world.push_out(a, 0.27); var d := G.flat(b - a).length() + absf(G.world.ground(b.x, b.z) - position.y) * 0.5; if d < far - 0.05: far = d; best = b
	p.position = Vector3(best.x, G.world.ground(best.x, best.z), best.z); p.vel = vel * 0.3; p.grounded = true; p._sqv += 3.0; G.sfx.play("step%d" % (randi() % 5), p.position, -8.0); if air: air = false; position.y = G.world.ground(position.x, position.z); vy = 0.0
## Somebody is going home, or to a fight.
func lose(p: Player) -> void:
	if rider == p: dismount()
	if pal == p: pal = null

# ---------------------------------------------------------------- simulation
func step(dt: float) -> void:
	_t += dt; t -= dt; pet = maxf(0.0, pet - dt); happy = maxf(0.0, happy - dt); _hello = maxf(0.0, _hello - dt); _said = maxf(0.0, _said - dt); _off = maxf(0.0, _off - dt)
	if self == G.uni: post = _yard() if stays and met else Vector3.INF
	if rider: G.be(rider); _ride(dt)
	else:
		if pal == null or not is_instance_valid(pal) or (pal != G.nearest(position) and pet <= 0.0 and position.distance_to(pal.position) > 25.0 and G.far(position) < 12.0): pal = G.nearest(position)
		G.be(pal); _live(dt)
	_animate(dt); if rider: _place_rider()
	G.home(); if _was.distance_squared_to(position) > 2.0: reset_physics_interpolation()
	_was = position

func _ride(dt: float) -> void:
	var r := rider; var w := r.wish; var k := minf(1.0, w.length()); var ice := G.world.on_ice(position.x, position.z) and not air; var aim := r.charge >= 0.0
	var top := GALLOP if r.run and not aim else TROT; if r.zest > 0.0: top *= 1.15
	if aim: yaw = G.damp_ang(yaw, r.cam_yaw, 7.0, dt); sp = G.damp(sp, maxf(0.0, w.dot(G.fwd(yaw))) * 3.0, 4.0, dt)
	elif k > 0.12: # a wide turn at a gallop, a tight one at a walk, and on the spot when standing
		var to := G.yaw_of(w); var off := absf(wrapf(to - yaw, -PI, PI)); yaw = G.damp_ang(yaw, to, (lerpf(6.5, 3.4, smoothstep(2.0, GALLOP, sp)) if not air else 1.2) * (0.5 if ice else 1.0), dt)
		sp = G.damp(sp, top * k * clampf(1.25 - off * 0.62, 0.12, 1.0), 2.4 if sp < top * k else 3.4, dt)
	else: sp = G.damp(sp, 0.0, 3.6 if not ice else 0.7, dt); if sp < 0.05: sp = 0.0
	_go(dt, 0.40)
	if not air and r.hit("jump") and r.cool <= 0.0: leap()
	r.vel = vel; _tell(vel.length() * dt)
	r.tip = G.damp(r.tip, clampf(_sway * 1.3, -0.25, 0.25), 6.0, dt)
	if _off <= 0.0 and not air and r.tap("interact"): dismount()
func _tell(m: float) -> void: G.days.tally("rode", m); G.days.peak("gallop", vel.length())      # for the diary
func leap() -> void: vy = 6.3; air = true; _leap_u = 0.0; G.sfx.play("snort", position, -6.0); G.sfx.play("shimmer", position, -12.0, 1.2); G.fx.sparkle(position + Vector3.UP * 0.3, 10, hair.pick_random())
func _place_rider() -> void:
	var b := body.transform * Transform3D(Basis(), Vector3(0, 0, 0.02)); rider.position = position + Vector3(0, BACK + body.position.y, 0) + G.fwd(yaw) * (0.02 + b.basis.z.y * 0.45); rider.yaw = yaw; rider.vel = vel

## Moves along `yaw` at `sp`, over the hills and round whatever stands in the way.
func _go(dt: float, wide: float) -> void:
	var want := position + G.fwd(yaw) * sp * dt; var q := G.world.push_out(want, wide); var lost := G.flat(q - want).length()
	if lost > 0.004 and sp > 0.5: sp = lerpf(sp, G.flat(q - position).length() / dt, 0.25)
	vel = G.flat(q - position) / dt; var g := G.world.ground(q.x, q.z)
	if air:
		vy -= 12.5 * dt; q.y = position.y + vy * dt
		if q.y <= g:
			air = false; q.y = g; if vy < -3.0: G.fx.kick(q, Vector3.UP * 1.5, 7, 0.24); G.fx.sparkle(q + Vector3.UP * 0.1, 8, hair.pick_random()); G.sfx.play("hoof0", q, -3.0, 0.8); if rider: rider._sqv -= 4.0; rider.shake = 0.10; G.pad.buzz(0.25, 0.4, 0.12)
			vy = 0.0
	else:
		var climb := (g - position.y) / dt
		if climb < vy - 3.6 and sp > 5.0: air = true; _leap_u = 0.35; q.y = position.y + vy * dt
		else: vy = clampf(climb, -6.0, 5.0); q.y = g if absf(g - position.y) > 1.0 else G.damp(position.y, g, 26.0, dt)
	position = q

func _live(dt: float) -> void:
	var p := pal; var here := post.is_finite(); var mid := post if here else G.out(p); var d := G.flat(mid - position); var far := d.length(); var want := Vector3.ZERO; var fast := 0.0
	if not met: # it has noticed you, and hopes you have an apple
		if far < 9.0 and _hello <= 0.0: _hello = 14.0; act_out("nod" if far > 4.0 else "toss"); G.sfx.play("nicker", position, -5.0)
		if far < 6.0: yaw = G.damp_ang(yaw, G.yaw_of(d), 2.0, dt)
	elif pet > 0.0: # on its own lines, or the last "if" would take the "else" below for itself
		yaw = G.damp_ang(yaw, G.yaw_of(d), 5.0, dt)
		if randf() < dt * 2.4: G.fx.hearts(position + Vector3.UP * 1.2, 1)
	else:
		_far = _far + dt if far > 48.0 else 0.0
		if act != "come" or far < _best - 1.0: _best = far; _idle = 0.0
		else: _idle += dt; if _idle > 5.0: _far = 1.1      # no headway for five seconds, behind some fence: the same way out as from far away
		if _far > 1.0 and here:
			if not G.seen(position + Vector3.UP, 60.0) and not G.seen(post + Vector3.UP, 60.0): position = post; _far = 0.0; _best = INF; _idle = 0.0
		elif _far > 1.0 and not p.in_fight: # over the hills and far away: it comes round the next corner
			var a := p.cam_yaw + randf_range(-0.7, 0.7); var q := G.world.push_out(G.world.at(p.position.x + sin(a) * 22.0, p.position.z + cos(a) * 22.0), 0.5); var i := World.within(q.x, q.z); q = G.world.at(i.x, i.y); if not G.seen(q, 60.0) and (far > 48.0 or not G.seen(position + Vector3.UP, 60.0)): position = q; act = "come"; sp = 6.0; _best = INF; _idle = 0.0
		var wait := not here and (p.in_fight or p.mode == "sled" and far < 60.0)
		if act != "come" and far > 9.5 and not wait: act = "come"
		if act == "come":
			if far < 4.2 or wait:
				act = "stay"; t = randf_range(3, 7)
				if far < 4.2 and _said <= 0.0 and not here: _said = 25.0; G.sfx.play("nicker", position, -9.0)
			else: want = d.normalized(); fast = clampf(maxf((far - 3.0) * 0.8, p.vel.length() * 1.05 if not here else 0.0), 1.4, GALLOP)
		elif act == "stroll":
			var e := G.flat(goal - position); if e.length() < 0.5 or t < 0.0: act = "stay"; t = randf_range(4, 11)
			else: want = e.normalized(); fast = 1.15
		elif t < 0.0: # something to do: a nose in the snow, a few steps, a toss of the mane
			var r := randf(); if act == "nibble": act = "stay"; t = randf_range(3, 9)
			elif r < 0.40: act = "nibble"; t = randf_range(3.5, 8.0)
			elif r < 0.75 and far < 12.0: var a := randf() * TAU; var o := mid + Vector3(sin(a), 0, cos(a)) * randf_range(2.8, 6.0); var i := World.within(o.x, o.z); goal = G.world.push_out(G.world.at(i.x, i.y), 0.6); act = "stroll"; t = 9.0
			else: act = "stay"; t = randf_range(4, 9); act_out(["toss", "nod", "toss", "rear"][randi() % 4 if happy > 0.0 or randf() < 0.3 else randi() % 3]); if randf() < 0.35: G.sfx.play("snort", position, -10.0, randf_range(0.9, 1.1))
	# out of the way of whoever wants to get past
	for k in G.kids:
		var e := G.flat(position - k.position); if k.mode in ["free", "roll"] and e.length() < 0.72 and pet <= 0.0 and absf(k.position.y - position.y) < 1.0:
			var q := G.world.push_out(position + (e.normalized() if e.length() > 0.02 else Vector3.RIGHT) * minf(0.72 - e.length(), 2.6 * dt), 0.36); position = Vector3(q.x, G.world.ground(q.x, q.z), q.z)
	if want != Vector3.ZERO and _shot != null and _shot.name == "rear": want = Vector3.ZERO
	if want != Vector3.ZERO:
		if _held(want, fast): _stuck += dt
		else: _stuck = maxf(0.0, _stuck - dt * 0.3)
		if _stuck > 0.25: want = want.rotated(Vector3.UP, _side * 1.35)
		if _stuck > 2.4: _side = -_side; _stuck = 0.3
		for a: float in [0.0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4, 1.9]:
			var w := want.rotated(Vector3.UP, a * _side); if G.world.touch(position + w * 1.0 + Vector3.UP * 0.4, 0.34).is_empty(): want = w; break
		yaw = G.damp_ang(yaw, G.yaw_of(want), 5.0, dt); sp = G.damp(sp, fast * clampf(1.3 - absf(wrapf(G.yaw_of(want) - yaw, -PI, PI)) * 0.7, 0.1, 1.0), 2.6, dt)
	else: _stuck = 0.0; sp = G.damp(sp, 0.0, 5.0, dt); if sp < 0.05: sp = 0.0
	_go(dt, 0.36)

## Wants to go, faces the right way, and gets nowhere: judged by the ground really covered, not by its own speed, which gives up against a wall.
func _held(want: Vector3, fast: float) -> bool: return vel.length() < maxf(sp, minf(fast, 1.6)) * 0.35 and fast > 0.5 and absf(wrapf(G.yaw_of(want) - yaw, -PI, PI)) < 0.8
# ---------------------------------------------------------------- how it moves
func act_out(n: String) -> void: _shot = Moves.uni[n]; _shot_t = 0.0
func _w(n: String, on: bool, secs: float, dt: float, out := -1.0) -> float:
	var x := move_toward(W.get(n, 0.0) as float, 1.0 if on else 0.0, dt / (secs if on or out < 0.0 else out)); W[n] = x; return x * x * (3.0 - 2.0 * x)

func _animate(dt: float) -> void:
	var C := Moves.uni; var P := _pose; var v := vel.length(); var go := smoothstep(0.08, 0.7, v); var tr := smoothstep(1.6, 2.7, v); var ga := smoothstep(5.0, 6.6, v)
	var stride: float = lerpf(lerpf(C.walk.metres, C.trot.metres, tr), C.gallop.metres, ga); if not air: _ph += v * dt / stride
	var u := fposmod(_ph, 1.0)
	P.mix(C.idle, _t / C.idle.secs); P.mix(C.walk, u, go); P.mix(C.trot, u, go * tr); P.mix(C.gallop, u, go * ga)
	P.mix(C.nibble, _t / C.nibble.secs, _w("nibble", act == "nibble" and v < 0.3, 0.7, dt)); P.mix(C.petted, _t / C.petted.secs, _w("pet", pet > 0.0, 0.4, dt))
	if air: _leap_u = minf(1.0, _leap_u + dt / 1.05)
	P.mix(C.leap, _leap_u, _w("leap", air, 0.08, dt, 0.14))
	if _shot != null:
		_shot_t += dt; var k := smoothstep(0.0, 0.08, _shot_t) * smoothstep(_shot.secs, _shot.secs - 0.15, _shot_t); if _shot.name != "rear": k *= 1.0 - tr
		P.mix(_shot, _shot_t / _shot.secs, k); if _shot_t >= _shot.secs or air: _shot = null
	var x := P.v; var pn := G.world.normal(position.x, position.z) if not air else Vector3.UP; _slope = G.damp(_slope, asin(clampf(-pn.dot(G.fwd(yaw)), -0.6, 0.6)), 9.0, dt)
	var turn := wrapf(yaw - _was_yaw, -PI, PI) / maxf(dt, 0.001); _was_yaw = yaw; _swayv += ((clampf(turn * 0.030 * v / 5.0, -0.22, 0.22) - _sway) * 90.0 - _swayv * 12.0) * dt; _sway += _swayv * dt
	body.position = Vector3(0, x[Moves.DY], 0); body.scale = Vector3(1.0 - x[Moves.DSQ] * 0.5, 1.0 + x[Moves.DSQ], 1.0 - x[Moves.DSQ] * 0.5); body.rotation = Vector3(_slope + x[Moves.DBX], yaw + x[Moves.DBY], x[Moves.DBZ] + _sway)
	for i in 4: legs[i].rotation.x = x[Moves.FL + i * 2]; legs[i].position.y = 0.44 + x[Moves.FLY + i * 2]
	# it looks at whoever it is thinking about, first with the neck, then with the head
	var to := Vector2.ZERO; var who := pal if pal and is_instance_valid(pal) else null
	if who and rider == null and act != "nibble" and pet <= 0.0: var d := who.position - position; var f := G.flat(d).length(); if f < 11.0 and f > 0.7: to = Vector2(clampf(wrapf(G.yaw_of(d) - yaw, -PI, PI), -1.15, 1.15), clampf((d.y + 0.2 - 0.3) / f, -0.3, 0.3)) * (1.0 - 0.7 * tr)
	_look = _look.lerp(to, 1.0 - exp(-4.0 * dt))
	neck.rotation = Vector3(x[Moves.NX], x[Moves.NY] + _look.x * 0.55, x[Moves.NZ] - _sway * 0.5); head.rotation = Vector3(x[Moves.DHX] + _look.y, x[Moves.DHY] + _look.x * 0.45, x[Moves.DHZ] - _sway * 0.4); head.position.y = 0.34 + x[Moves.DHYO]
	tail.rotation = Vector3(x[Moves.TX], 0, x[Moves.TZ] - _sway * 0.8); ears[0].rotation.x = x[Moves.EL]; ears[1].rotation.x = x[Moves.ER]
	_wink -= dt; if _wink < 0.0: _wink = randf_range(2.0, 5.5)
	eyes.scale.y = G.damp(eyes.scale.y, 0.14 if _wink < 0.12 or x[Moves.NB] > 0.5 else 1.0, 30.0, dt)
	# hooves: a sound, a print, and in the print a bit of light
	var near_ := G.eye_far(position) < 34.0; if air or v < 0.35: _beat = [true, true, true, true]
	elif near_:
		for i in 4:
			var down: float = legs[i].position.y - 0.44 + (1.0 - cos(legs[i].rotation.x)) * 0.44; var on: bool = down < 0.028
			if on and not _beat[i]:
				var at := position + body.basis.orthonormalized() * Vector3(legs[i].position.x, 0, legs[i].position.z - sin(legs[i].rotation.x) * 0.4); G.trails.dab(at, 0.085, 0.75)
				G.sfx.play("hoof%d" % (randi() % 3) if not G.world.on_ice(at.x, at.z) else "hoof1", at, lerpf(-21.0, -11.0, smoothstep(1.0, 8.0, v)), randf_range(0.92, 1.08))
				if ga > 0.4: G.fx.kick(at, -vel * 0.3, 1, 0.17)
				if randf() < 0.35 + 0.4 * G.world.night: G.fx.emit(Fx.SPARK, G.world.at(at.x, at.z, 0.07) + Fx.rnd(0.05), Vector3(0, randf_range(0.15, 0.5), 0), randf_range(0.7, 1.5), randf_range(0.07, 0.13), 0.0, 0.8, 0.0, hair[randi() % 5])
			_beat[i] = on
	if near_ and randf() < dt * (0.5 + 3.0 * G.world.night) and (met or G.far(position) < 14.0): var h := head.global_transform * Vector3(0, 0.36, -0.23); G.fx.emit(Fx.SPARK, h + Fx.rnd(0.10), Vector3(0, 0.12, 0) + Fx.rnd(0.08), 1.1, randf_range(0.05, 0.10), 0.0, 0.6, 0.0, Color("ffe9a8"))

func note() -> String: return ["Lives at the far end of Lantern Lane, and likes apples.", "Follows me everywhere. Leaves light in the snow.", "Has carried me all over the hollow."][0 if not met else (1 if rides < 3 else 2)]
func dump() -> Dictionary: return {"met": met, "title": title, "offered": offered, "rides": rides}
func restore(d: Dictionary) -> void: met = d.get("met", false); title = str(d.get("title", "")).substr(0, 14); offered = d.get("offered", false); rides = int(d.get("rides", 0)); morning()
