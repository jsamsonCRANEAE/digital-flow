class_name Clerk
extends Keeper
## Somebody who works in The Full Basket: Barley at the till, and Millet, who helps out at the warm corner. Made like the keepers in the Lane, with feet,
## because in here they walk about. Measured in the world's metres (top_level).

var shop: Grocery; var feet: Array[Node3D] = []; var way := PackedVector3Array(); var k := 0; var goal := Vector3.INF; var post := Vector3.ZERO; var face_to := Vector3.INF; var eyes_on := Vector3.INF; var busy := 0.0; var quick := 1.5
var hands := [Vector3.INF, Vector3.INF]      # where the left and the right paw have something to do
var arm2: Node3D; var _step := 0.0; var _go := 0.0; var _sway := 0.0; var _hand := [0.0, 0.0]; var _looked := 0.0

func make(who: String, at: Vector3) -> void:
	top_level = true; id = who; kname = {"barley": "Barley", "millet": "Millet"}[who]; look = {"coat": Color("4f8a4a") if who == "barley" else Color("c9605f")}; post = at; position = at; rotation.y = yaw
	var small := who == "millet"; var fur := Color("e2aa62") if not small else Color("cfc3b2"); var pale := Color("fdf3e0"); var dk := Color("2c2230"); var m := G.lined(0.9); var V := 0.03; var z := 0.88 if small else 1.0
	body = Node3D.new(); add_child(body); body.scale = Vector3.ONE * z
	var b := MK.new().of(MK.FUR).lathe([Vector2(0.001, 0.06), Vector2(0.25, 0.07), Vector2(0.30, 0.22), Vector2(0.27, 0.46), Vector2(0.18, 0.68), Vector2(0.001, 0.72)], Transform3D(), fur, 16).ball(Vector3(0, 0.40, -0.12), Vector3(0.20, 0.27, 0.18), pale, 14)
	b.of(MK.CLOTH).box(Transform3D(Basis(Vector3.RIGHT, -0.08), Vector3(0, 0.34, -0.295)), Vector3(0.18, 0.21, 0.018), 0.015, look.coat).torus(Vector3(0, 0.55, 0), 0.225, 0.022, look.coat, 18, 6).box(Transform3D(Basis(), Vector3(0.07, 0.30, -0.318)), Vector3(0.055, 0.045, 0.008), 0.004, (look.coat as Color).lightened(0.25))
	body.add_child(_lit(b).cubes(V, m, true, true)); head = Node3D.new(); head.position = Vector3(0, 0.90, -0.02); body.add_child(head); var h := MK.new().of(MK.FUR)
	h.ball(Vector3.ZERO, Vector3(0.247, 0.223, 0.235), fur, 18); for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.17, 0.18, 0.02), Vector3(0.075, 0.075, 0.05), fur.darkened(0.05), 10).ball(Vector3(q * 0.17, 0.18, -0.02), Vector3(0.045, 0.045, 0.03), Color("f0b8b4"), 8).ball(Vector3(q * 0.165, -0.075, -0.085), Vector3(0.125, 0.115, 0.125), pale, 12)
	h.ball(Vector3(0, 0.15, -0.10), Vector3(0.05, 0.09, 0.14), Color("b5763a") if not small else Color("8f8578"), 10).ball(Vector3(0, -0.055, -0.20), Vector3(0.10, 0.075, 0.09), pale, 11).of(MK.LEATHER).ball(Vector3(0, -0.02, -0.275), Vector3(0.040, 0.030, 0.028), Color("d98a8a"), 8)
	if small: h.of(MK.CLOTH).lathe([Vector2(0.18, 0.17), Vector2(0.18, 0.24), Vector2(0.22, 0.31), Vector2(0.16, 0.37), Vector2(0.001, 0.38)], Transform3D(), Color("fffaf0"), 14, 0, 0, 6, 0.10)      # a paper hat, folded this morning
	else: h.of(MK.WOOD).cyl(Vector3(0.20, 0.11, -0.16), Vector3(0.30, 0.12, 0.08), 0.014, 0.012, Color("e0a63f"), 6)      # a pencil behind the ear
	head.add_child(_lit(h).cubes(V, m, true, true)); var e := MK.new(); for q: float in [-1.0, 1.0]: e.of(MK.PLAIN).ball(Vector3(q * 0.09, 0.045, -0.228), Vector3(0.032, 0.040, 0.016), dk, 8).ball(Vector3(q * 0.09 + 0.012, 0.062, -0.245), Vector3.ONE * 0.012, Color.WHITE, 5, 0.8)
	eyes = e.cubes(0.015, m, false); head.add_child(eyes)
	for q: float in [-1.0, 1.0]:
		var a := Node3D.new(); a.position = Vector3(q * 0.22, 0.56, -0.02); a.rotation.z = q * 0.25; body.add_child(a); a.add_child(MK.new().of(MK.FUR).cyl(Vector3.ZERO, Vector3(0, -0.25, -0.03), 0.062, 0.056, fur, 9).ball(Vector3(0, -0.275, -0.04), Vector3.ONE * 0.066, pale, 9).cubes(V, m, true, true)); if q > 0: arm = a
		else: arm2 = a
		var f := Node3D.new(); f.position = Vector3(q * 0.11 * z, 0, 0); add_child(f); feet.append(f); f.add_child(MK.new().of(MK.FUR).ball(Vector3(0, 0.04, -0.06), Vector3(0.075, 0.045, 0.115) * z, Color("d98a8a").lerp(pale, 0.3), 9).cubes(V, m, true, true))
func bonk(_b: Balls.Ball) -> void: joy = 0.8
func go(to: Vector3, look_to := Vector3.INF, fast := 1.5) -> void: way = shop.way(position, to); k = 0; goal = to; face_to = look_to; quick = fast
func home(look_to := Vector3.INF) -> void: if goal.distance_to(post) > 0.05: go(post, look_to)
func there() -> bool: return goal == Vector3.INF or G.flat(goal - position).length() < 0.07
func step(dt: float) -> void: # where they are; called in steps, so that it is the same however fast the pictures come
	busy = maxf(0.0, busy - dt); var was := position
	while k < way.size() and G.flat(way[k] - position).length() < (0.16 if k < way.size() - 1 else 0.03): k += 1
	if k < way.size():
		var d := G.flat(way[k] - position); var v := d.normalized() * minf(quick * dt, d.length()); position += v; yaw = G.damp_ang(yaw, G.yaw_of(d), 9.0, dt); _step += v.length() * 8.0
	elif face_to != Vector3.INF: yaw = G.damp_ang(yaw, G.yaw_of(face_to - position), 6.0, dt)
	_go = move_toward(_go, 1.0 if was.distance_to(position) > 0.2 * dt else 0.0, dt * 6.0); rotation.y = yaw
func _process(dt: float) -> void:
	if G.main.state != "play" or head == null or not is_visible_in_tree(): return
	_t += dt; wave = maxf(0.0, wave - dt); joy = maxf(0.0, joy - dt); var to := eyes_on; var want := Vector2(sin(_t * 0.31) * 0.35, sin(_t * 0.43) * 0.06)
	if to == Vector3.INF: var p := G.nearest(position); if here_(p) and p.position.distance_to(position) < 4.5: to = p.position + Vector3.UP * p.height_now() * 0.8
	if to != Vector3.INF: var d := to - position; want = Vector2(clampf(wrapf(G.yaw_of(d) - yaw, -PI, PI), -1.1, 1.1), clampf((d.y - 0.95) / maxf(G.flat(d).length(), 0.6), -0.60, 0.40))
	_at = _at.lerp(want, 1.0 - exp(-6.0 * dt)); head.rotation = Vector3(_at.y + 0.04 * sin(_t * 1.3), _at.x, 0.06 * sin(_t * 0.7)); _w = move_toward(_w, 1.0 if wave > 0.0 else 0.0, dt * 4.0)
	for i in 2: var a := _step + PI * i; feet[i].position.z = sin(a) * 0.10 * _go; feet[i].position.y = maxf(0.0, cos(a)) * 0.05 * _go
	arm.rotation = Vector3(0.35 * _go * sin(_step), 0, 0.25 + smoothstep(0.0, 1.0, _w) * (2.3 + 0.3 * sin(_t * 10.0))); arm2.rotation = Vector3(-0.35 * _go * sin(_step), 0, -0.25)
	for i in 2: # a paw that has something to do reaches for it
		var at: Vector3 = hands[i]; _hand[i] = move_toward(_hand[i], 1.0 if at != Vector3.INF else 0.0, dt * 6.0); if at == Vector3.INF or _hand[i] <= 0.0: continue
		var n: Node3D = [arm2, arm][i]; var t: Vector3 = body.global_transform.affine_inverse() * at - n.position; if t.length() > 0.03: n.quaternion = n.quaternion.slerp(Quaternion(Vector3.DOWN, t.normalized()), _hand[i])
	var z := 0.88 if id == "millet" else 1.0; body.rotation.z = 0.05 * sin(_step) * _go; body.position.y = absf(cos(_step)) * 0.03 * _go + absf(sin(_t * 9.0)) * 0.07 * minf(joy, 1.0); body.scale = Vector3(1.0 - 0.010 * sin(_t * 2.0), 1.0 + 0.013 * sin(_t * 2.0), 1.0) * z
	_blink -= dt; if _blink < 0.0: _blink = randf_range(2.0, 5.5)
	eyes.scale.y = 0.15 if _blink < 0.12 else 1.0
static func here_(p: Player) -> bool: return Grocery.here(p)
func say(s: String, p: Player = null) -> void:
	if not visible and id == "barley": shop.millet.say(s, p); return      # Barley is out. Millet minds everything
	eyes_on = p.position + Vector3.UP * p.height_now() * 0.8 if p else Vector3.INF; _looked = 2.0; joy = maxf(joy, 0.6); G.ui.say(self, s, Friends.stay(s) + 0.3); Said.keep(kname, s); G.sfx.play("hum", position, -11.0, 1.1 if id == "barley" else 1.35)
