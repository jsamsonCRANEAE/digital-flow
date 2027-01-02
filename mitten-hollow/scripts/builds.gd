class_name Builds
extends Node3D
## Things made of snow: rolled balls, snowmen, and the little walls you hide behind.

class Wall:
	extends Node3D
	var hp := 6; var max_hp := 6; var alive := true; var box: Dictionary; var half := 0.8; var wob := 0.0; var fort := false; var _t := 0.0
	func hurt() -> void:
		hp -= 1; wob = 1.0
		if hp <= 0 and alive:
			alive = false; G.world.boxes.erase(box); G.sfx.play("crumble", position, 0.0)
			for i in 5: G.fx.burst(position + basis.x * randf_range(-half, half) + Vector3.UP * randf_range(0.2, 0.7), Vector3.UP * 0.5, 1.3)
	func _process(dt: float) -> void:
		_t += dt; wob = maxf(0.0, wob - dt * 3.0)
		var k := (0.72 + 0.28 * float(hp) / max_hp) if alive else 0.02
		scale = Vector3(1, G.damp(scale.y, k, 9.0, dt), 1); rotation.z = sin(_t * 40.0) * wob * 0.02
		if not alive and scale.y < 0.05:
			if fort: visible = false
			else: G.builds.walls.erase(self); queue_free()
	func restore() -> void:
		if not alive: G.world.boxes.append(box)
		hp = max_hp; alive = true; visible = true

class Pile:
	extends Node3D
	var radii: Array[float] = []; var parts: Array[Node3D] = []; var col: Dictionary; var wob := 0.0; var done := false; var _t := 0.0; var spin := 0.0; var bob := 0.0
	func top() -> float:
		var y := 0.0
		for r in radii: y += r * 1.62
		return y
	func _process(dt: float) -> void:
		_t += dt; wob = maxf(0.0, wob - dt * 1.3); bob = maxf(0.0, bob - dt)
		for i in parts.size():
			parts[i].rotation.z = sin(_t * 13.0 + i) * 0.09 * wob * (i + 1) + sin(_t * 9.0) * 0.12 * minf(1, bob) * i
			parts[i].rotation.x = cos(_t * 11.0 + i) * 0.05 * wob * (i + 1)

var walls: Array[Wall] = []; var piles: Array[Pile] = []; var _ball_mesh: ArrayMesh; var _wall_mesh := {}

func setup() -> void:
	_ball_mesh = Vox.new().sample(MK.new().ball(Vector3.ZERO, Vector3.ONE, G.SNOW, 26).ball(Vector3(0.12, 0.1, 0.08), Vector3(0.93, 0.92, 0.95), G.SNOW, 16).ball(Vector3(-0.1, 0.02, -0.12), Vector3(0.93, 0.95, 0.92), G.SNOW, 16), 0.13).mesh(0.13, G.snow_mat, true)
	# the two forts, and a few lonely walls in the middle to be brave behind
	for s: float in [-1.0, 1.0]:
		for q: Vector2 in [Vector2(10.5, -5.4), Vector2(11.2, 0.0), Vector2(10.5, 5.4), Vector2(5.6, -3.0), Vector2(5.6, 3.2)]: _wall(World.ARENA.x + q.x * s, World.ARENA.y + q.y, PI / 2, 1.15, true)
	_wall(0, 30, 0, 0.82, false); (walls.pop_back() as Wall).free(); G.world.boxes.pop_back()     # warm the cache, so your first wall goes up without a stutter
	for q: Vector2 in [Vector2(0, 0.2), Vector2(0.4, -7.4), Vector2(-0.4, 7.6)]: _wall(World.ARENA.x + q.x, World.ARENA.y + q.y, PI / 2, 1.0, true)

func _wall(x: float, z: float, yaw: float, half: float, fort: bool) -> Wall:
	var w := Wall.new(); var m := MK.new(); var n := int(round(half * 2 / 0.56)); var bw := half * 2 / n
	for r in 2:
		var cnt := n if r == 0 else n - 1
		for i in cnt:
			var xx := (i - (cnt - 1) / 2.0) * bw
			m.box(Transform3D(Basis(Vector3.UP, sin(i * 5.1 + r) * 0.06), Vector3(xx, 0.20 + r * 0.42, 0)), Vector3(bw * 0.54, 0.25, 0.25 - r * 0.02), 0.11, G.SNOW.darkened(0.03 * ((i + r) % 2)), 0, 0, 2, 0.03)
	for i in n * 2: m.ball(Vector3((i - n + 0.5) * bw * 0.5, 0.03, 0.22 * (1 if i % 2 else -1)), Vector3(0.2, 0.09, 0.14), G.SNOW, 8)
	if not _wall_mesh.has(half): _wall_mesh[half] = Vox.new().sample(m, 0.0625).mesh(0.0625, G.snow_mat, true)
	var mi := MeshInstance3D.new(); mi.mesh = _wall_mesh[half]; mi.layers = 3; w.add_child(mi); w.half = half; w.fort = fort; w.max_hp = 14 if fort else 6; w.hp = w.max_hp
	w.position = G.world.at(x, z, -0.03); w.rotation.y = yaw; add_child(w)
	w.box = G.world.obox(x, z, half, 0.25, yaw, 0.84, "wall", w); walls.append(w); return w

func place_wall(k: Kid) -> void:
	var yaw := (k as Player).cam_yaw if k is Player else k.yaw
	if k.ammo < 3: G.ui.toast("Pack 3 snowballs to build a wall", 1.6, true); return
	var p := k.position + G.fwd(yaw) * 1.15
	if G.world.on_pond(p.x, p.z) or not G.world.touch(p + Vector3.UP * 0.4, 0.45).is_empty(): G.ui.toast("Not enough room here", 1.4, true); return
	var mine := walls.filter(func(w: Wall) -> bool: return not w.fort and w.alive)
	if mine.size() >= 14: mine[0].hp = 1; mine[0].hurt()
	k.ammo -= 3
	var w := _wall(p.x, p.z, yaw, 0.82, false); w.scale.y = 0.05
	G.sfx.play("pack", p, 0.0, 0.7); G.fx.burst(p + Vector3.UP * 0.2, Vector3.UP, 1.4); if k is Player: Lesson.learn(k, "wall"); G.main.task("wall")

# ---------------------------------------------------------------- rolling & snowmen
func _new_ball(r: float) -> Node3D:
	var n := MeshInstance3D.new(); n.mesh = _ball_mesh; n.layers = 3; n.scale = Vector3.ONE * r / 1.03; var h := Node3D.new(); h.add_child(n); return h

func start_roll(k: Player) -> void:
	if G.world.on_pond(k.position.x, k.position.z): G.ui.toast("You need deeper snow to roll one", 1.5, true); return
	var n := _new_ball(0.17); n.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; add_child(n)
	k.mode = "roll"; k.roll = {"node": n, "r": 0.17, "s": 0.0}
	G.sfx.play("scoop", k.position); _place_roll(k, 0.0); n.reset_physics_interpolation()

func _place_roll(k: Player, d: float) -> void:
	var o := k.roll; var p: Vector3 = k.position + G.fwd(k.yaw) * (0.34 + o.r)
	o.node.position = G.world.at(p.x, p.z, o.r * 0.9)
	if d > 0.0: (o.node.get_child(0) as Node3D).global_rotate(Basis(Vector3.UP, k.yaw) * Vector3.LEFT, d / o.r)

func pile_near(p: Vector3, reach := 1.25) -> Pile:
	for q in piles:
		if not q.done and q.radii.size() < 3 and G.flat(q.position - p).length() < reach + q.radii[0]: return q
	return null

func step(k: Player, dt: float) -> void:
	if k.mode != "roll" or k.roll.is_empty(): return
	var o := k.roll; var d := G.flat(k.vel).length() * dt
	if G.world.on_pond(k.position.x, k.position.z): d *= 0.0
	o.r = minf(0.62, o.r + d * 0.03 * (0.75 / (0.4 + o.r))); o.s += d
	(o.node.get_child(0) as Node3D).scale = Vector3.ONE * o.r / 1.03
	_place_roll(k, G.flat(k.vel).length() * dt)
	if o.s > 0.10: o.s = 0.0; G.trails.dab(o.node.position, o.r * 0.95, 0.5)

func set_down(k: Player) -> void:
	var o := k.roll; k.roll = {}; k.mode = "free"
	if o.is_empty(): return
	var n: Node3D = o.node; var p := n.position; n.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_INHERIT
	if o.r >= 0.6: G.main.task("bigball")
	if o.r < 0.24: G.fx.burst(p, Vector3.UP, 1.0); n.queue_free(); G.ui.toast("Roll it a bit further so it grows", 1.8, true); return
	var q := pile_near(p)
	if q == null:
		q = Pile.new(); q.position = G.world.at(p.x, p.z); add_child(q); piles.append(q)
		remove_child(n); q.add_child(n); n.position = Vector3(0, o.r * 0.86, 0); q.radii.append(o.r); q.parts.append(n)
		q.col = G.world.dyn_circle(p.x, p.z, o.r * 0.92, o.r * 1.8, "snowman", q)
		G.sfx.play("hit1", p, -3.0, 0.7); G.fx.kick(p, Vector3.ZERO, 8, 0.2)
		if G.main.count("snowman") == 0: G.ui.toast("Lovely! Roll two more and stack them", 3.0)
	else:
		var r: float = clampf(o.r, 0.2, q.radii.back() * 0.80)
		(n.get_child(0) as Node3D).scale = Vector3.ONE * r / 1.03
		var y := q.top() + r * 0.72; var gp := n.global_position
		remove_child(n); q.add_child(n); n.position = q.to_local(gp)
		q.radii.append(r); q.parts.append(n); q.col.h = q.position.y + q.top()
		var tw := create_tween(); var from := n.position
		tw.tween_method(func(t: float) -> void: n.position = from.lerp(Vector3(0, y, 0), t) + Vector3.UP * sin(t * PI) * 0.6, 0.0, 1.0, 0.45).set_trans(Tween.TRANS_SINE)
		tw.tween_callback(func() -> void: q.wob = 0.8; G.sfx.play("hit2", q.position, -2.0, 0.75); G.fx.burst(q.to_global(Vector3(0, y - r, 0)), Vector3.UP, 0.8); if q.radii.size() == 3: var turn := G.yaw_of((k.position if is_instance_valid(k) else G.player.position) - q.position); G.turn(k if is_instance_valid(k) else G.player, _finish.bind(q, turn, randi())))

func _finish(q: Pile, yaw: float, style: int, quiet := false) -> void:
	q.done = true; q.rotation.y = yaw; q.col.h = q.position.y + q.top()
	var r := q.radii[2]; var b := q.radii[1]; var hd := MK.new(); var bd := MK.new(); var coal := Color("2c2a33")
	for s: float in [-1.0, 1.0]: hd.ball(Vector3(s * r * 0.36, r * 0.24, -r * 0.90), Vector3(0.14, 0.17, 0.09) * r, coal, 9); hd.ball(Vector3(s * r * 0.62, -r * 0.12, -r * 0.80), Vector3(0.17, 0.11, 0.05) * r, Color("f2a3a0"), 8)
	hd.cyl(Vector3(0, 0.05 * r, -0.9 * r), Vector3(0.05 * r, -0.02 * r, -1.75 * r), 0.15 * r, 0.02 * r, Color("ee8434"), 9)
	for i in 5: var a := (i - 2) * 0.24; hd.ball(Vector3(sin(a) * r * 0.95, -r * (0.40 - absf(i - 2.0) * 0.055), -cos(a) * r * 0.90), Vector3.ONE * r * 0.065, coal, 6)
	var hc: Color = [Color("35405e"), Color("c8433f"), Color("3f7f6b"), Color("8a5aa8")][style % 4]; var top := r * 0.72
	hd.of(MK.KNIT); bd.of(MK.KNIT)
	match (style / 4) % 3:
		0: hd.cyl(Vector3(0, top, 0), Vector3(0, top + 0.09 * r, 0), r * 1.02, r * 1.02, hc, 20, 0, 0.8); hd.cyl(Vector3(0, top, 0), Vector3(0, top + r * 0.95, 0), r * 0.64, r * 0.68, hc, 20, 0, 0.8); hd.torus(Vector3(0, top + r * 0.17, 0), r * 0.64, r * 0.07, Color("f0c050"), 20, 6)
		1: hd.lathe([Vector2(r * 1.0, r * 0.42), Vector2(r * 0.95, r * 0.75), Vector2(r * 0.6, r * 1.12), Vector2(0.001, r * 1.25)], Transform3D(), hc, 20); hd.torus(Vector3(0, r * 0.5, 0), r * 0.95, r * 0.15, Color("f6efe2"), 20, 7); hd.ball(Vector3(0, r * 1.38, 0), Vector3.ONE * r * 0.28, Color("f6efe2"), 10)
		_: hd.of(MK.IRON).lathe([Vector2(r * 1.0, r * 0.6), Vector2(r * 0.8, r * 0.95), Vector2(r * 0.85, r * 1.5), Vector2(0.001, r * 1.52)], Transform3D(), Color("9aa3ae"), 18); hd.torus(Vector3(0, r * 0.62, 0), r * 0.98, r * 0.05, Color("7c8590"), 18, 6)
	bd.torus(Vector3(0, b * 0.74, 0), b * 0.66, b * 0.17, hc.lightened(0.1), 22, 8); bd.box(Transform3D(Basis(Vector3.FORWARD, 0.14), Vector3(b * 0.34, b * 0.36, -b * 0.93)), Vector3(b * 0.13, b * 0.42, b * 0.05), b * 0.045, hc.lightened(0.1))
	bd.of(MK.STONE); for i in 3: bd.ball(Vector3(0, b * (0.36 - i * 0.36), -b * sqrt(1.0 - pow(0.36 - i * 0.36, 2)) * 0.99), Vector3.ONE * b * 0.085, coal, 7)
	for s: float in [-1.0, 1.0]:
		var e := Vector3(s * b * 2.05, b * (0.95 if s > 0 else 0.35), 0); bd.of(MK.WOOD).cyl(Vector3(s * b * 0.8, b * 0.22, 0), e, 0.03, 0.018, Color("6b4a3a"), 6, 0, 0.7)
		for d: Vector3 in [Vector3(s * 0.12, 0.11, 0.03), Vector3(s * 0.15, 0.0, -0.05)]: bd.cyl(e - Vector3(s * 0.05, 0.02, 0), e + d, 0.016, 0.01, Color("6b4a3a"), 5)
	q.parts[2].add_child(hd.cubes(0.04, G.snow_mat, true, true)); q.parts[1].add_child(bd.cubes(0.04, G.snow_mat, true, true))
	if quiet: return
	q.bob = 2.2; q.wob = 1.0
	var tp := q.position + Vector3.UP * (q.top() + 0.3)
	G.fx.sparkle(tp, 26); G.fx.hearts(tp, 4); G.sfx.play("pickup", q.position, -2.0)
	G.days.tally("snowmen"); G.main.task("snowman"); G.main.save_game()
	for k in G.kids: if k is Npc and k.position.distance_to(q.position) < 14.0 and not k.in_fight and k.mode == "free": k.cheer = 1.6

## Overnight: the forts are mended, small walls and half-built snowmen are gone, and only the twelve newest snowmen stay.
func night() -> void:
	for w: Wall in walls.duplicate():
		if w.fort: w.restore()
		else: G.world.boxes.erase(w.box); walls.erase(w); w.queue_free()
	var whole := piles.filter(func(q: Pile) -> bool: return q.done); var keep := whole.slice(maxi(0, whole.size() - 12))
	for q: Pile in piles.duplicate(): if not q in keep: G.world.dyn.erase(q.col); piles.erase(q); q.queue_free()

## A finished snowman that belongs to a game: not one of yours, so it is never saved. The parts are modelled once and copied after that.
var _casts := {}
func figure(x: float, z: float, yaw: float, radii: Array, style: int, wall := 0.0) -> Pile:
	var key := "%s %d" % [radii, style]
	if not _casts.has(key): _keep(key, _pattern(radii, style))
	var q := Pile.new(); q.position = G.world.at(x, z); q.rotation.y = yaw; add_child(q); q.done = true
	for i in 3: var n: Node3D = _casts[key][i].duplicate(); q.add_child(n); q.radii.append(radii[i]); q.parts.append(n)
	if wall > 0.0: q.col = G.world.dyn_circle(x, z, radii[0] * 0.9, wall, "snowman", q)
	return q
func _pattern(radii: Array, style: int) -> Pile:
	var t := Pile.new(); add_child(t); t.visible = false; t.col = {}
	for i in 3: var n := _new_ball(radii[i]); t.add_child(n); n.position = Vector3(0, radii[i] * 0.86 if i == 0 else t.top() + radii[i] * 0.72, 0); t.radii.append(radii[i]); t.parts.append(n)
	_finish(t, 0.0, style, true); return t
func _keep(key: String, t: Pile) -> void:
	if not _casts.has(key): _casts[key] = t.parts.map(func(n: Node3D) -> Node3D: return n.duplicate())
	t.queue_free()
## Model one before anybody needs it, on spare processor cores.
func cast(radii: Array, style: int) -> void:
	var key := "%s %d" % [radii, style]; if _casts.has(key): return
	var t: Array = [null]; MK.soon(func() -> void: t[0] = _pattern(radii, style), func() -> void: if is_inside_tree(): _keep(key, t[0]))
func _exit_tree() -> void: for k: String in _casts: for n: Node3D in _casts[k]: n.free()

func dump() -> Array:
	var o := []
	for q in piles: if q.done: o.append([q.position.x, q.position.z, q.rotation.y, q.radii[0], q.radii[1], q.radii[2]])
	return o.slice(maxi(0, o.size() - 12))
func restore(a: Array) -> void:
	for s: Array in a:
		var q := Pile.new(); q.position = G.world.at(s[0], s[1]); add_child(q); piles.append(q); var y := 0.0
		for i in 3:
			var r: float = s[3 + i]; var n := _new_ball(r); q.add_child(n)
			n.position = Vector3(0, r * 0.86 if i == 0 else q.top() + r * 0.72, 0); q.radii.append(r); q.parts.append(n)
		q.col = G.world.dyn_circle(s[0], s[1], q.radii[0] * 0.92, q.top(), "snowman", q); _finish(q, s[2], int(absf(s[0] * 31 + s[1] * 17)), true)
