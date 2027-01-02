class_name Conductor
extends Keeper
## The two who run the train. Punch, a tortoise behind a cap, goes from seat to seat, stamps tickets and only says what is true. Ember, a squirrel, drives:
## you see it at the window of the engine, and it waves. They are made like the keepers of the shops (keeper.gd), and move like them.

const WHO := {"punch": ["Punch", "35477a"], "ember": ["Ember", "b8332f"]}
const FAST := 0.95; const REACH := 0.95      # how fast a tortoise walks, and how near it comes to be heard
var goal := Vector3.INF; var tail: Node3D; var _step := 0.0; var _wait := 0.0; var _side := 1.0

func be_(who: String) -> void:
	id = who; kname = WHO[who][0]; look = {"coat": Color(WHO[who][1] as String)}; var m := G.lined(0.9); var V := 0.03; var dk := Color("2c2230"); var gold := Color("f0c050"); var punch := who == "punch"
	var skin := Color("8da06a") if punch else Color("c4602f"); var pale := Color("d9d4a4") if punch else Color("fbe6cf"); body = Node3D.new(); add_child(body); var b := MK.new()
	if punch: # a shell is a very good coat. It wears a waistcoat over the front of it
		b.of(MK.STONE).lathe([Vector2(0.001, 0.02), Vector2(0.24, 0.03), Vector2(0.33, 0.20), Vector2(0.31, 0.42), Vector2(0.20, 0.60), Vector2(0.001, 0.66)], Transform3D(Basis(), Vector3(0, 0, 0.05)), Color("7a5a3a"), 18); for i in 22: var a := i * 2.4; var y := 0.10 + 0.44 * i / 22.0; var r := 0.345 - 0.28 * pow(maxf(0.0, y - 0.22), 1.4) * 2.0; b.ball(Vector3(cos(a) * r, y, 0.05 + sin(a) * r), Vector3(0.075, 0.07, 0.075), Color("a07a4a") if i % 3 else Color("5f4630"), 7)
		b.of(MK.CLOTH).ball(Vector3(0, 0.33, -0.10), Vector3(0.235, 0.27, 0.20), look.coat, 16).ball(Vector3(0, 0.50, -0.20), Vector3(0.085, 0.10, 0.10), Color("f6efe2"), 9)
	else:
		b.of(MK.FUR).lathe([Vector2(0.001, 0), Vector2(0.21, 0), Vector2(0.25, 0.16), Vector2(0.23, 0.40), Vector2(0.15, 0.62), Vector2(0.001, 0.66)], Transform3D(), skin, 16).ball(Vector3(0, 0.34, -0.10), Vector3(0.16, 0.25, 0.15), pale, 14).of(MK.CLOTH); HouseBuild._b(b, -0.17, 0.17, 0.05, 0.40, -0.285, -0.245, Color("3f5f8a"), 0.01); b.of(MK.KNIT).torus(Vector3(0, 0.56, 0), 0.175, 0.045, look.coat, 18, 7)
		tail = Node3D.new(); tail.position = Vector3(0, 0.12, 0.20); body.add_child(tail); tail.add_child(_lit(MK.new().of(MK.FUR).tube([Vector3(0, 0, 0), Vector3(0, 0.20, 0.20), Vector3(0, 0.52, 0.24), Vector3(0, 0.78, 0.12), Vector3(0, 0.84, 0.26)], 0.10, skin.lightened(0.05), 9, 0, 0, 0.13)).cubes(V, m, true, true))
	b.of(MK.BRASS); for k in 3: b.ball(Vector3(0.075 if punch else 0.0, 0.20 + k * 0.11, -0.29 - 0.008 * (1 - absi(k - 1))), Vector3.ONE * 0.022, gold, 6, 0.1)
	body.add_child(_lit(b).cubes(V, m, true, true)); head = Node3D.new(); head.position = Vector3(0, 0.84, -0.06 if punch else -0.02); body.add_child(head); var h := MK.new()
	if punch: h.of(MK.LEATHER).cyl(Vector3(0, -0.26, 0.05), Vector3(0, -0.05, 0.0), 0.10, 0.11, skin.darkened(0.08), 11).ball(Vector3.ZERO, Vector3(0.20, 0.185, 0.215), skin, 18).ball(Vector3(0, -0.075, -0.10), Vector3(0.155, 0.085, 0.15), pale, 12).ball(Vector3(0.05, -0.015, -0.225), Vector3.ONE * 0.016, dk, 5).ball(Vector3(-0.05, -0.015, -0.225), Vector3.ONE * 0.016, dk, 5)
	else:
		h.of(MK.FUR).ball(Vector3.ZERO, Vector3(0.215, 0.20, 0.205), skin, 18).ball(Vector3(0, -0.06, -0.155), Vector3(0.105, 0.075, 0.09), pale, 11).of(MK.LEATHER).ball(Vector3(0, -0.03, -0.245), Vector3(0.032, 0.026, 0.024), dk, 8).of(MK.FUR); for q: float in [-1.0, 1.0]: h.cyl(Vector3(q * 0.15, 0.12, 0.02), Vector3(q * 0.20, 0.34, 0.03), 0.07, 0.015, skin.darkened(0.08), 8).ball(Vector3(q * 0.11, -0.07, -0.10), Vector3(0.10, 0.08, 0.10), pale, 9)
	# the cap: dark blue for the one, red for the other, with a badge that is always polished
	var cap := look.coat as Color; h.of(MK.CLOTH).cyl(Vector3(0, 0.115, 0.0), Vector3(0, 0.195, 0.005), 0.185, 0.19, cap.darkened(0.15), 18).lathe([Vector2(0.19, 0.19), Vector2(0.245, 0.23), Vector2(0.235, 0.27), Vector2(0.001, 0.285)], Transform3D(Basis(Vector3.RIGHT, -0.08), Vector3.ZERO), cap, 20).of(MK.BRASS).torus(Vector3(0, 0.135, 0.0), 0.188, 0.012, gold, 20, 5).ball(Vector3(0, 0.205, -0.195), Vector3(0.035, 0.035, 0.014), gold, 8, 0.2).of(MK.LEATHER).box(Transform3D(Basis(Vector3.RIGHT, 0.30), Vector3(0, 0.115, -0.215)), Vector3(0.135, 0.012, 0.065), 0.01, dk)
	head.add_child(_lit(h).cubes(V, m, true, true)); var e := MK.new(); var ez := -0.198 if punch else -0.19; for q: float in [-1.0, 1.0]: e.of(MK.PLAIN).ball(Vector3(q * 0.085, 0.035, ez), Vector3(0.028, 0.036, 0.016), dk, 8).ball(Vector3(q * 0.085 + 0.011, 0.05, ez - 0.015), Vector3.ONE * 0.011, Color.WHITE, 5, 0.8)
	eyes = e.cubes(0.015, m, false); head.add_child(eyes)
	for q: float in [-1.0, 1.0]:
		var a := Node3D.new(); a.position = Vector3(q * 0.23, 0.50, -0.05); a.rotation.z = q * 0.25; body.add_child(a); var am := MK.new().of(MK.CLOTH if punch else MK.FUR).cyl(Vector3.ZERO, Vector3(0, -0.20, -0.03), 0.065, 0.055, cap if punch else skin, 9).of(MK.LEATHER if punch else MK.FUR).ball(Vector3(0, -0.24, -0.04), Vector3.ONE * 0.062, skin, 9)
		if punch and q > 0.0: am.of(MK.BRASS).cyl(Vector3(0, -0.28, -0.10), Vector3(0, -0.24, -0.02), 0.02, 0.02, gold, 6).ball(Vector3(0, -0.29, -0.13), Vector3(0.03, 0.03, 0.03), gold, 7)      # what it stamps with
		a.add_child(am.cubes(V, m, true, true)); if q > 0.0: arm = a
	if punch: for q: float in [-1.0, 1.0]: var f := MK.new().of(MK.LEATHER).ball(Vector3(q * 0.13, 0.03, -0.10), Vector3(0.09, 0.05, 0.12), skin.darkened(0.12), 9).cubes(V, m, true, true); add_child(f)

## Look at whoever is nearest; walk, if there is somewhere to go. `speaks` is up to the line.
func _process(dt: float) -> void:
	if G.main.state != "play" or not is_visible_in_tree(): return
	if G.eye_far(global_position) > 32.0: return
	_t += dt; wave = maxf(0.0, wave - dt); joy = maxf(0.0, joy - dt); var at := global_position; var p: Player = null; var far := 99.0
	for q in G.players: var l := q.position.distance_to(at); if l < far: far = l; p = q
	var want := Vector2(sin(_t * 0.31) * 0.35, sin(_t * 0.43) * 0.06)
	if p and far < 8.0:
		var d := p.position - at; want = Vector2(clampf(wrapf(G.yaw_of(d) - global_rotation.y, -PI, PI), -1.0, 1.0), clampf((d.y + p.height_now() * 0.8 - 0.85) / maxf(far, 1.0), -0.35, 0.35)); if not _here and far < 6.5: _here = true; wave = 1.6
	elif far > 13.0: _here = false
	if goal != Vector3.INF:
		var d := G.flat(goal - position); if d.length() < 0.06: goal = Vector3.INF
		else: position += d.normalized() * minf(FAST * dt, d.length()); yaw = G.damp_ang(yaw, G.yaw_of(d), 5.0, dt); _step += dt * 7.0
	rotation.y = yaw; var walking := goal != Vector3.INF; _at = _at.lerp(want, 1.0 - exp(-5.0 * dt)); head.rotation = Vector3(_at.y + 0.04 * sin(_t * 1.3), _at.x, 0.06 * sin(_t * 0.7)); _w = move_toward(_w, 1.0 if wave > 0.0 else 0.0, dt * 4.0)
	arm.rotation = Vector3(0, 0, 0.25 + smoothstep(0.0, 1.0, _w) * (2.35 + 0.30 * sin(_t * 9.0))); body.rotation.z = 0.06 * sin(_step) if walking else G.damp(body.rotation.z, 0.0, 6.0, dt); body.position.y = absf(sin(_step)) * 0.025 * float(walking) + absf(sin(_t * 9.0)) * 0.07 * minf(joy, 1.0); body.scale = Vector3(1.0 - 0.010 * sin(_t * 2.0), 1.0 + 0.013 * sin(_t * 2.0), 1.0)
	if tail: tail.rotation = Vector3(0.08 * sin(_t * 1.1), 0, 0.12 * sin(_t * 0.8))
	_blink -= dt; if _blink < 0.0: _blink = randf_range(2.2, 6.0)
	eyes.scale.y = 0.15 if _blink < 0.13 else 1.0
func bonk(b: Balls.Ball) -> void: G.fx.burst(b.p, -b.v.normalized(), 0.8); joy = 0.8
