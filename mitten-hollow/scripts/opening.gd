class_name Opening
extends Node
## The very first morning, about eight seconds long: from Big Hill over the waking village down to you, and then somebody throws a snowball.
## Once for every new save, any button skips it, and never with a calm picture, with several of you, or on the way to a fight.
## main.gd asks run() every picture. While it plays the state is "opening": no display, no controls, no lesson, and Biscuit does as he likes.

const START := Vector3(3.6, 0.0, 4.4)      # where a new save begins; the flight ends behind you there
const SECS := 7.3; const THROW := 6.75; const MOST := 9.0
static var _first := false; static var force := false      # force: for the tests, where nothing plays by itself
var t := 0.0; var pos := PackedVector3Array(); var look := PackedVector3Array(); var tod := 0.0; var pip: Npc; var thrown := false; var hint: CanvasLayer; var _l: Label
static var now: Opening

static func run(dt: float) -> bool:
	var m := G.main
	if m.state == "title": _first = not G.cfg.has("met"); return false
	if _first and m.state == "play": _first = false; if (m.probe == null or force) and not G.cfg.calm and not G.party.together() and G.fight.state == "off" and G.days.n == 1 and G.flat(G.player.position - START).length() < 3.0: now = Opening.new(); m.add_child(now); now._begin()
	if now == null or m.state != "opening": return false
	now._tick(dt); return true

func _begin() -> void:
	G.main.state = "opening"; G.main.lesson.hold = true; process_mode = Node.PROCESS_MODE_ALWAYS; tod = G.world.tod; var p := G.player; p._focus = Vector3.DOWN * 99.0; for i in 6: p._camera(0.5)      # where your own view will be when it is over
	var e := p.cam.global_transform; pip = _friend(p); var g := G.world
	for q: Array in [[Vector2(3.0, -61.0), 5.5], [Vector2(9.0, -40.0), 9.5], [Vector2(18.5, -16.0), 9.0], [Vector2(16.0, 5.0), 4.6]]: pos.append(g.at(q[0].x, q[0].y, q[1]))
	pos.append(e.origin); look = PackedVector3Array([Vector3(1.0, 3.0, -8.0), Vector3(0.0, 1.5, -2.0), Vector3(0.0, 1.0, 1.0), p.position + Vector3.UP * 1.0, e.origin - e.basis.z * 6.0])
	hint = CanvasLayer.new(); hint.layer = 5; add_child(hint); _l = G.ui.label("Any button: straight to the snow", 17, Color(1, 1, 1, 0.9), 600); _l.modulate.a = 0.0; hint.add_child(_l); _l.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 26); _place(0.0)

## Somebody has been up for a while and stands a few steps before you. From up on the hill nobody sees how they got there.
func _friend(p: Player) -> Npc:
	var n := G.friends.npc("Pip"); if n.mode not in ["free", "sit"]: return null
	for a: float in [0.42, -0.42, 0.62, -0.62, 0.2]:
		var d := G.fwd(p.cam_yaw + a) * 5.2; var q := G.world.at(p.position.x + d.x, p.position.z + d.z)
		if G.world.push_out(q, 0.35).distance_to(q) > 0.05 or G.world.blocked(q + Vector3.UP, p.position + Vector3.UP) or G.kids.any(func(k: Kid) -> bool: return k != n and G.flat(k.position - q).length() < 0.9): continue
		if n.mode == "sit": n.mode = "free"; n.seat = -1
		n.position = q; n.goal = q; n.act = "post"; n.act_t = 14.0; n.vel = Vector3.ZERO; n.yaw = G.yaw_of(-d); n.hello = 30.0; n.mug = 0.0; n.reset_physics_interpolation(); return n
	return null

func _place(x: float) -> void:
	var u := smoothstep(0.0, 1.0, x) * (pos.size() - 1); var i := mini(int(u), pos.size() - 2); var f := u - i; var c := func(a: PackedVector3Array) -> Vector3: return a[i].cubic_interpolate(a[i + 1], a[maxi(i - 1, 0)], a[mini(i + 2, a.size() - 1)], f)
	G.cam.global_transform = Transform3D(Basis(), c.call(pos)).looking_at(c.call(look)); G.cam.fov = lerpf(48.0, 58.0, x)
	G.world.lend(fposmod(0.885 + fposmod(tod - 0.885, 1.0) * smoothstep(0.0, 0.85, x), 1.0))      # the sun comes up on the way
func _tick(dt: float) -> void:
	t += dt; var p := G.player; _place(minf(t / SECS, 1.0)); _l.modulate.a = smoothstep(0.8, 1.6, t) * smoothstep(SECS, SECS - 0.8, t) * 0.85; p.idle = 0.0
	if pip and not thrown and t > THROW - 0.9:
		pip.charge = clampf((t - THROW + 0.9) / 0.85, 0.0, 1.0); pip.face = G.yaw_of(p.position - pip.position)
		if t >= THROW: thrown = true; pip.ammo = maxi(pip.ammo, 1); p.safe = 0.0; pip.throw_at(Balls.solve(pip.hand(), p.position + Vector3.UP * 1.02, 11.5))
	if p.stun > 0.0: _over(true)
	elif t > MOST or pip == null and t >= SECS: _over(false)
func _over(hit: bool) -> void:
	if G.main.state != "opening": return
	G.main.state = "play"; G.main.lesson.hold = false; G.main._t = 0.0; G.world.lend(-1.0); G.player._focus = Vector3.DOWN * 99.0; G.player.let_go(); G.player._camera(0.016)
	if pip: pip.charge = -1.0; if hit: pip.say("Good morning! That was your hat!", 3.6); pip.giggle = 1.8; pip.act_t = 5.0; G.ui.splat(G.player)
	now = null; queue_free()

## Any key, any button, any click. The one that skipped does nothing else.
func _input(e: InputEvent) -> void:
	if t < 0.3 or not e.is_pressed() or e.is_echo() or not (e is InputEventKey or e is InputEventMouseButton or e is InputEventJoypadButton): return
	get_viewport().set_input_as_handled(); _over(false)
