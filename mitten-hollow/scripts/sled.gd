class_name Sled
extends Node3D
## A wooden sled that knows the way down.

var rider: Player; var guest: Npc; var vel := 0.0; var yaw := PI; var home := Vector3.ZERO; var idle := 0.0; var top_y := 0.0; var slow := 0.0; var _tilt := Basis(); var vy := 0.0; var air := false

var _which := 0; var _body: MeshInstance3D; var _paint := "?"
func setup(p: Vector3, which := 0) -> void:
	home = p; position = p; rotation.y = yaw; _which = which; if which: MK.soon(paint.bind(""))
	else: paint("")
## The runners in another colour, from the shop with the sleds.
func paint(how: String) -> void:
	if how == _paint: return
	_paint = how; if _body: _body.queue_free()
	var candy := how == "candy"; var m := MK.new(); var w := Color("b5764a") if how != "2f3b78" else Color("6d6a9a"); var red: Color = [Color("c8433f"), Color("4a6fb5"), Color("e2a13a"), Color("3f7f6b")][_which] if how == "" else (Color("d9433f") if candy else Color(how))
	m.of(MK.WOOD); for i in 4: m.box(Transform3D(Basis(), Vector3((i - 1.5) * 0.125, 0.20, 0.05)), Vector3(0.056, 0.022, 0.56), 0.018, w.lightened(0.05 * (i % 2)))
	for z: float in [-0.3, 0.35]: m.box(Transform3D(Basis(), Vector3(0, 0.165, z)), Vector3(0.25, 0.02, 0.04), 0.015, w.darkened(0.15))
	m.of(MK.GLAZE)
	for s: float in [-1.0, 1.0]:
		m.tube([Vector3(s * 0.22, 0.035, 0.62), Vector3(s * 0.22, 0.025, 0.0), Vector3(s * 0.22, 0.025, -0.45), Vector3(s * 0.22, 0.07, -0.65), Vector3(s * 0.21, 0.18, -0.76), Vector3(s * 0.20, 0.28, -0.70)], 0.026, red, 7)
		for z: float in [-0.3, 0.35]: m.cyl(Vector3(s * 0.22, 0.03, z), Vector3(s * 0.21, 0.17, z), 0.02, 0.02, red, 6)
	m.tube([Vector3(-0.20, 0.27, -0.70), Vector3(0.20, 0.27, -0.70)], 0.022, red, 6)
	m.of(MK.KNIT).tube([Vector3(-0.19, 0.27, -0.70), Vector3(-0.10, 0.33, -0.42), Vector3(0.0, 0.36, -0.33), Vector3(0.10, 0.33, -0.42), Vector3(0.19, 0.27, -0.70)], 0.012, Color("e9dcc3"), 5)
	if candy: for s: float in [-1.0, 1.0]: for i in 6: m.of(MK.GLAZE).cyl(Vector3(s * 0.22, 0.032, 0.52 - i * 0.18), Vector3(s * 0.22, 0.032, 0.43 - i * 0.18), 0.031, 0.031, Color("fff6ee"), 7)
	if how == "2f3b78": for i in 9: m.of(MK.GLASS).ball(Vector3(-0.19 + (i * 5 % 9) * 0.047, 0.226, -0.40 + i * 0.11), Vector3(0.022, 0.012, 0.022), Color("ffe9a0"), 5, 0.9)
	_body = m.cubes(0.035, G.soft_mat); add_child(_body)

func mount(p: Player) -> void:
	rider = p; p.mode = "sled"; p.sled = self; p.charge = -1.0; vel = maxf(vel, 1.2); slow = 0.0; top_y = position.y; air = false; vy = 0.0
	p.cam_yaw = yaw; G.sfx.play("scoop", position); guest = G.friends.board(self); if guest: guest.mode = "sled"; guest.vel = Vector3.ZERO; guest.mug = 0.0; guest.cheer = 0.0; guest.wave = 0.0; G.friends.stop(); guest.say("Okay okay okay okay okay!", 2.4)
	if G.dog.position.distance_to(position) < 12.0: G.dog._woof()

func dismount() -> void:
	var p := rider; rider = null; p.sled = null; p.tip = 0.0; p.mode = "free"; p.vel = G.fwd(yaw) * vel * 0.4
	p.position = G.world.push_out(position + Basis(Vector3.UP, yaw) * Vector3(0.6, 0, 0), 0.27); p.position.y = G.world.ground(p.position.x, p.position.z)
	var drop := top_y - position.y
	if guest:
		var q := guest; guest = null; q.mode = "free"; q.tip = 0.0; q.vel = Vector3.ZERO; q.position = G.world.push_out(position + Basis(Vector3.UP, yaw) * Vector3(-0.7, 0, 0.3), 0.27); q.position.y = G.world.ground(q.position.x, q.position.z); G.friends.landed(q, drop)
	if drop > 6.0: G.main.task("sled"); p.cheer = 1.2
	idle = 0.0

func step(dt: float) -> void:
	var g := G.world.ground(position.x, position.z)
	if rider:
		G.be(rider); var steer := Input.get_axis(rider.act("left"), rider.act("right")); var push := Input.get_axis(rider.act("down"), rider.act("up"))
		if G.main.bot and not G.main.drive: steer = G.main.bot_steer; push = 1.0
		var n := G.world.normal(position.x, position.z); var f := G.fwd(yaw)
		var ice := G.world.on_ice(position.x, position.z)
		if not air:
			vel += n.dot(f) * 11.5 * dt                       # gravity along the slope
			if vel < 2.6 and push > 0.0: vel += push * 4.2 * dt
			if push < 0.0: vel -= signf(vel) * minf(absf(vel), 7.0 * dt)
			vel -= vel * ((0.13 if not G.goods.use.get("s_wax", false) else 0.105) if not ice else 0.05) * dt + signf(vel) * minf(absf(vel), 0.55 * dt)
			vel = clampf(vel, -3.0, 19.0 if not G.goods.use.get("s_wax", false) else 20.5)
			yaw -= steer * dt * lerpf(1.9, 1.0, clampf(vel / 16.0, 0, 1)) * clampf(absf(vel) / 2.0, 0.2, 1.0)
		var want := position + G.fwd(yaw) * vel * dt
		var q := G.world.push_out(want, 0.42)
		if G.flat(q - want).length() > 0.004:
			var bump := absf(vel); vel *= 0.55 if bump > 3.0 else 0.8
			if bump > 5.0: G.fx.burst(position + Vector3.UP * 0.4 + G.fwd(yaw) * 0.6, -G.fwd(yaw), 1.8); G.sfx.play("hit0", position); rider.shake = 0.4; G.pad.buzz(0.4, 0.9, 0.25)
		g = G.world.ground(q.x, q.z)
		if air: vy -= 11.0 * dt; q.y = position.y + vy * dt
		else:
			var climb := (g - position.y) / maxf(dt, 0.001)
			if climb < vy - 3.2 and vel > 7.0: air = true; q.y = position.y + vy * dt
			else: vy = climb; q.y = g
		if q.y <= g:
			if air and vy < -2.0: G.fx.burst(q, Vector3.UP, 1.8); G.sfx.play("hit1", q, -2.0, 0.7); rider._sqv -= 6.0; rider.shake = 0.25; G.pad.buzz(0.3, 0.6, 0.18)
			air = false; q.y = g
		position = q
		if not air and vel > 1.0:
			var r := Basis(Vector3.UP, yaw) * Vector3(0.22, 0, 0)
			var steps := int(vel * dt / 0.07) + 1
			for i in steps: var o := G.fwd(yaw) * vel * dt * i / steps; G.trails.dab(position + r - o, 0.055, 0.7); G.trails.dab(position - r - o, 0.055, 0.7)
			if vel > 3.0:
				for s: float in [-1.0, 1.0]: # low plumes thrown outwards, so the spray never hides the rider
					var away := r * s * (9.0 + absf(steer) * 12.0)
					if Engine.get_physics_frames() % 2 == 0: G.fx.kick(position + r * s * 1.3 + Vector3.UP * 0.04, G.fwd(yaw) * vel * 1.6 + away, 1, 0.07 + 0.006 * vel)
					if randf() < vel * dt * 1.1: G.fx.emit(Fx.CLUMP, position + r * s * 1.4 + Vector3.UP * 0.05, G.fwd(yaw) * vel * 0.55 + away * 0.5 + Vector3.UP * randf_range(0.8, 1.9), 0.6, randf_range(0.03, 0.06), 9.0, 0.6)
		if guest: # holding on behind you
			guest.position = position + Vector3.UP * 0.16 + basis.z * 0.40; guest.yaw = yaw; guest.vel = G.fwd(yaw) * vel; guest.tip = rider.tip * 0.8
			if vel > 9.0 and randf() < dt * 0.5 and not G.ui.bubbles.has(guest): guest.say(["Aaaaaah!", "WHEEEEE!", "I can only see your hat!", "Is it over? Don't let it be over!"].pick_random(), 1.6); G.sfx.play("yay", position, -4.0, guest.look.pitch)
		rider.position = position + Vector3.UP * 0.16 - (basis.z * 0.13 if guest else Vector3.ZERO); rider.yaw = yaw; rider.vel = G.fwd(yaw) * vel; G.days.peak("sled", vel)
		rider.tip = G.damp(rider.tip, -steer * 0.30, 6.0, dt)
		rider.cam_yaw = G.damp_ang(rider.cam_yaw, yaw, 2.6, dt); rider.cam_pitch = G.damp(rider.cam_pitch, -0.20, 1.6, dt)
		slow = slow + dt if absf(vel) < 0.7 and push <= 0.0 else 0.0
		if not air and (rider.tap("interact") or rider.tap("jump")): dismount()
		elif slow > 0.8 and top_y - position.y > 3.0: dismount()
	else:
		vel = 0.0; position.y = g; idle += dt
		if position.distance_to(home) > 2.0 and idle > 9.0 and G.far(position) > 9.0:
			G.fx.burst(position + Vector3.UP * 0.2, Vector3.UP, 1.2); position = home; yaw = PI
	var nn := G.world.normal(position.x, position.z) if not air else Vector3.UP
	var up := nn.lerp(Vector3.UP, 0.15).normalized(); var fw := G.fwd(yaw); var x := fw.cross(up).normalized()
	_tilt = _tilt.slerp(Basis(x, up, x.cross(up)).orthonormalized(), 1.0 - exp(-12.0 * dt)); basis = _tilt
