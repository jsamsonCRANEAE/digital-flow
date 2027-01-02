class_name Santa
extends Kid
## Is not here. If you think you saw somebody in a red hat behind the bakery, you had better have a mug of cocoa and sit down.
## House rules: he never hides where you can watch him do it, never startles anybody, never waits for a certain day, and always leaves something.

const LOOK := {"coat": Color("cf3a36"), "scarf": Color("fff6ea"), "skin": 0, "hair": Color("fbf6ee"), "hair_style": 0, "hat": Kid.SANTA_HAT, "hat_col": Color("cf3a36"), "mitt": Color("3f7f5c"), "pants": Color("a92e2e"), "boots": Color("2f2a30"), "pitch": 0.6}
const ALMOST := ["Ho ho! Nearly.", "Good arm!", "Ho ho... not here!"]

var act := "away"; var t := 25.0; var where := ""; var drop := Vector3.ZERO; var out := Vector3.ZERO; var hid := Vector3.ZERO; var finds := 0; var sights := 0; var parcels: Array = []; var last := ""
var _eyes := 0.0; var _bell := 3.0; var _boxes: Array[MeshInstance3D] = []; var who: Player; var _puffed := 0.0

func _ready() -> void:
	kname = "Somebody"; size = 1.22; dress(LOOK); visible = false; mode = "hide"; ring.visible = false
	# a white beard, a belt with a buckle, and a good deal of gingerbread
	var b := MK.new().of(MK.FUR).ball(Vector3(0, -0.145, -0.155), Vector3(0.155, 0.115, 0.080), Color("fffaf2"), 14).ball(Vector3(0, -0.235, -0.150), Vector3(0.100, 0.100, 0.062), Color("fffaf2"), 12)
	for s: float in [-1.0, 1.0]: b.ball(Vector3(s * 0.066, -0.070, -0.232), Vector3(0.062, 0.028, 0.026), Color.WHITE, 9, 0, 0, Vector3(0, 0, -s * 0.30)).ball(Vector3(s * 0.185, -0.075, -0.085), Vector3(0.045, 0.095, 0.075), Color("fffaf2"), 9).ball(Vector3(s * 0.088, 0.072, -0.222), Vector3(0.045, 0.014, 0.014), Color.WHITE, 7)
	head.add_child(b.cubes(VX, mat, true, true))
	var c := MK.new().of(MK.KNIT).ball(Vector3(0, 0.455, -0.055), Vector3(0.262, 0.185, 0.235), LOOK.coat, 20).of(MK.LEATHER).torus(Vector3(0, 0.455, -0.035), 0.252, 0.030, Color("2f2a30"), 26, 6, 0, 0, Vector3.ZERO, Vector3(1.03, 1.1, 1.0)).of(MK.BRASS).box(Transform3D(Basis(), Vector3(0, 0.455, -0.298)), Vector3(0.048, 0.042, 0.012), 0.008, Color("f0c050")).of(MK.FUR).box(Transform3D(Basis(), Vector3(0, 0.575, -0.232)), Vector3(0.026, 0.080, 0.022), 0.012, Color("fffaf2"))
	body.add_child(c.cubes(VX, mat, true, true))

func _gift() -> MeshInstance3D:
	var c: Array = [[Color("cf3a36"), Color("fff6e6")], [Color("3f7f5c"), Color("f0c050")], [Color("4a6fb5"), Color("fff6e6")], [Color("8a5cc0"), Color("ffd069")]].pick_random(); var b := MK.new().of(MK.CLOTH).box(Transform3D(Basis(), Vector3(0, 0.13, 0)), Vector3(0.15, 0.125, 0.15), 0.01, c[0])
	b.box(Transform3D(Basis(), Vector3(0, 0.13, 0)), Vector3(0.155, 0.13, 0.03), 0.01, c[1], 0.12).box(Transform3D(Basis(), Vector3(0, 0.13, 0)), Vector3(0.03, 0.13, 0.155), 0.01, c[1], 0.12).ball(Vector3(-0.055, 0.29, 0), Vector3(0.060, 0.038, 0.028), c[1], 8, 0.15, 0, Vector3(0, 0, -0.5)).ball(Vector3(0.055, 0.29, 0), Vector3(0.060, 0.038, 0.028), c[1], 8, 0.15, 0, Vector3(0, 0, 0.5))
	return b.cubes(0.03, G.lined(1.0), true, true)

# ---------------------------------------------------------------- where nobody would think of looking
## [what to call it, where he stands, which way he looks, where a parcel would be in nobody's way, on his knees]
func places(p: Player) -> Array:
	var o: Array = []; var w := G.world; var me := Vector3(p.position.x, 0, p.position.z)
	for s: Array in Lane.SHOPS:
		if Lane.cart(s): continue
		var xf := Lane.xf(s); var a := xf * Vector3(-Lane.W + 0.35, 0, -Lane.D - 0.55); var b := xf * Vector3(-Lane.W - 0.60, 0, Lane.D + 0.5); o.append(["behind " + Goods.SHOP[s[0]][0], a, G.yaw_of(xf.basis.z), b, false])
	var hide := func(n: String, at: Vector3, r: float, low: bool) -> void: # on the far side of something, seen from you
		var d := G.flat(at - me); if d.length() < 5.0: return
		d = d.normalized(); var side := d.cross(Vector3.UP); o.append([n, at + d * r - side * (0.0 if low else minf(0.30, r * 0.5)), G.yaw_of(-d), at + d * (r + 0.2) + side * 0.9, low])
	hide.call("behind the fountain", Vector3(Lane.MID.x, 0, Lane.MID.y), 2.15, false); hide.call("behind the stable", Vector3(Lane.STABLE.x, 0, Lane.STABLE.y), 3.6, false); hide.call("behind the big pine", Vector3(World.BIG_PINE.x, 0, World.BIG_PINE.y), 2.2, false); hide.call("behind the cocoa hut", Vector3(World.COCOA.x, 0, World.COCOA.y), 2.5, false)
	for q: Vector2 in [Vector2(26.2, 33.4), Vector2(31.6, 38.6), Vector2(37.0, 33.4), Vector2(42.4, 38.6), Vector2(5.4, 21.5)]: hide.call("behind a lamp post. It did not hide much", Vector3(q.x, 0, q.y), 0.55, false)
	for q: Dictionary in w.trees: if G.flat(q.pos - me).length() < 24.0: hide.call("behind a pine", Vector3(q.pos.x, 0, q.pos.z), 1.15, false)
	return o

func _fits(o: Array, any := false) -> bool:
	var a: Vector3 = o[1]; if World.within(a.x, a.z) != Vector2(a.x, a.z) and not any: return false
	if G.flat(G.world.push_out(a, 0.26) - a).length() > 0.05 or G.world.on_pond(a.x, a.z): return false
	if G.kids.any(func(k: Kid) -> bool: return G.flat(k.position - a).length() < 5.0): return false
	var h := G.world.at(a.x, a.z, 0.8); return not G.seen(h, 55.0) and not G.eyes().any(func(c: Camera3D) -> bool: return (-c.global_basis.z).angle_to(h - c.global_position) < 1.05)      # nor at the edge of your eye, if you are just turning round

func _come() -> void:
	var p: Player = G.players.pick_random(); if p.in_fight or p.mode == "sled": t = 8.0; return
	var o := places(p).filter(func(q: Array) -> bool: var d := G.flat(q[1] - p.position).length(); return q[0] != last and d > 8.0 and d < 27.0 and _fits(q))
	if o.is_empty(): t = 6.0; return
	# a kind of place first, then one of that kind: there are many more pines than fountains
	var kinds := {}; for q: Array in o: kinds.get_or_add(q[0], []).append(q)
	hide_at(kinds.values().pick_random().pick_random(), p)
func hide_at(q: Array, p: Player) -> void:
	who = p; where = q[0]; last = where; hid = G.world.at(q[1].x, q[1].z); position = hid; yaw = q[2]; drop = G.world.push_out(q[3], 0.3); drop = G.world.at(drop.x, drop.z); crouch = q[4]; peeking = not crouch; act = "hide"; t = randf_range(55, 90); _eyes = 0.0; _bell = 1.5; visible = true; mode = "hide"; vel = Vector3.ZERO; reset_physics_interpolation()

# ---------------------------------------------------------------- simulation
func tick(dt: float) -> void:
	if G.main.state == "title": if act not in ["away", "visit"]: _gone(20.0)
	if G.main.state != "play": return
	t -= dt; _puffed = maxf(0.0, _puffed - dt); _pick_up()
	if act == "away":
		if t < 0.0: _come()
		return
	step(dt); if act in ["visit", "storm"]: return      # everybody may see him tonight: visit.gd
	if act in ["shh", "laugh"]: _tell()
	who = G.nearest(position); var d := G.flat(who.position - position); var far := d.length()
	if act == "hide":
		_bell -= dt; if _bell < 0.0: _bell = randf_range(4.0, 8.0); G.sfx.play("jingle", position, -13.0, randf_range(0.95, 1.05))
		look_at_p = who.position + Vector3.UP * who.size
		if who.in_fight or t < 0.0 and not G.seen(position + Vector3.UP * 0.8, 40.0): _gone(randf_range(30, 80)); return
		if _caught(dt) or far < 5.0: _noticed()
	elif act == "shh":
		yaw = G.damp_ang(yaw, G.yaw_of(d), 7.0, dt); if t < 1.25 and _puffed <= 0.0: _swirl(dt)
		if t < 0.0: _vanish()
	elif act == "laugh":
		yaw = G.damp_ang(yaw, G.yaw_of(d), 7.0, dt); _swirl(dt); if t < 0.0: _vanish()

## Somebody is looking straight at him, and nothing stands between.
func _caught(dt: float) -> bool:
	var see := false; var at := position + Vector3.UP * (1.15 if not crouch else 0.8)
	for p in G.players:
		if not p.cam.is_inside_tree(): continue      # somebody who has only just come in
		var c := p.cam.global_position; var d := at - c; if d.length() > 17.0 or (-p.cam.global_basis.z).angle_to(d) > 0.30: continue
		var free := true; for i in 12: var q := c + d * (0.08 + 0.84 * i / 12.0); if not G.world.touch(q, 0.02).is_empty() and q.distance_to(at) > 1.0: free = false; break
		if free: see = true; who = p
	_eyes = maxf(0.0, _eyes + (dt if see else -dt * 0.5)); return _eyes > 0.9
func _noticed() -> void:
	act = "shh"; t = 2.3; peeking = false; crouch = false; act_out("shh"); look_at_p = who.position + Vector3.UP * who.size; sights += 1; G.sfx.play("shh", position, -4.0); G.ui.say(self, "Shh.", 1.8)
## Only somebody who really looked at him has seen him.
func _saw(p: Player) -> bool:
	if not p.cam.is_inside_tree(): return false
	var c := p.cam.global_position; var at := position + Vector3.UP * 0.9; var d := at - c; return d.length() < 24.0 and (-p.cam.global_basis.z).angle_to(d) < 0.55 and not G.world.blocked(c, at)
func _tell() -> void: for p in G.players: if not G.days.mine(p).has("saw") and _saw(p): G.days.fact("santa", where, p); G.days.fact("saw", true, p)
## A snowball came close. Nobody has ever hit him, and nobody has ever been told off for trying.
func dodge(p: Vector3) -> void:
	if act == "storm": return
	if act == "visit" and mode == "free" and _puffed <= 0.0 and p.distance_to(position + Vector3.UP * 0.8) < 1.5: _puffed = 3.0; giggle = 1.0; G.sfx.play("hoho", position, -3.0); G.ui.say(self, ALMOST.pick_random(), 1.4); return
	if act not in ["hide", "shh"] or p.distance_to(position + Vector3.UP * 0.8) > 1.5: return
	if act == "hide": sights += 1
	act = "laugh"; t = 1.0; peeking = false; crouch = false; giggle = 1.0; G.sfx.play("hoho", position, -3.0); G.ui.say(self, ALMOST.pick_random(), 1.4)
func _swirl(dt: float) -> void:
	for i in 2: var a := randf() * TAU; var r := randf_range(0.3, 0.8); G.fx.emit(Fx.POWDER, position + Vector3(sin(a) * r, randf_range(0.0, 1.6), cos(a) * r), Vector3(cos(a), 0.7, -sin(a)) * 1.6, 0.7, randf_range(0.2, 0.42), -0.6, 1.4, 0.5, Color(1, 1, 1, 0.7))
	if randf() < dt * 14.0: G.fx.emit(Fx.SPARK, position + Fx.rnd(0.5) + Vector3.UP * 0.8, Vector3.UP * 0.6, 0.9, 0.12, 0.0, 0.6, 0.0, Color("ffe08a"))
func _vanish() -> void:
	G.fx.burst(position + Vector3.UP * 0.7, Vector3.UP, 2.2); G.fx.sparkle(position + Vector3.UP * 0.9, 18); G.sfx.play("jingle", position, -5.0); G.sfx.play("shimmer", position, -9.0)
	var m: MeshInstance3D = MK.soon(_gift); G.main.add_child(m); m.position = drop; m.rotation.y = randf() * TAU; m.scale = Vector3.ONE * 0.01; m.create_tween().tween_property(m, "scale", Vector3.ONE, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).set_delay(0.25); parcels.append(drop); _boxes.append(m); _gone(randf_range(80, 240))
	if sights == 1: G.ui.toast("Was that...? He left something.", 4.0)
func _gone(wait: float) -> void: act = "away"; t = wait; visible = false; peeking = false; crouch = false; giggle = 0.0; if G.ui.bubbles.has(self): G.ui.bubbles[self].t = 0.0
func _pick_up() -> void:
	for i in range(parcels.size() - 1, -1, -1):
		if randf() < 0.03 and G.far(parcels[i]) < 26.0: G.fx.emit(Fx.SPARK, parcels[i] + Fx.rnd(0.25) + Vector3.UP * 0.4, Vector3(0, 0.3, 0), 1.0, 0.1, 0.0, 0.5, 0.0, Color("ffe08a"))
		for p in G.players: if p.mode in ["free", "roll", "ride"] and G.flat(p.position - parcels[i]).length() < (0.95 if p.mode != "ride" else 1.2) and absf(p.position.y - parcels[i].y) < 1.2: G.turn(p, _open.bind(i)); break
func _open(i: int) -> void:
	var at: Vector3 = parcels[i]; _boxes[i].queue_free(); _boxes.remove_at(i); parcels.remove_at(i); finds += 1; G.fx.sparkle(at + Vector3.UP * 0.4, 26); G.sfx.ui("pickup"); G.goods.pay("santa"); G.player.cheer = 1.2
	if finds >= 3 and not G.goods.own.has("redhat"): G.goods.own["redhat"] = true; G.goods.wear_hat(G.player, Kid.SANTA_HAT); G.ui.banner("A red felt hat", "It was in the parcel. It fits you very well.", 5.0); G.sfx.ui("win", -5.0); G.days.note("The third parcel had a red felt hat in it. I think I know whose.")
	else: G.ui.toast("Pine cones, still warm from somebody's pocket.", 3.5)
	G.main.save_game()
func morning() -> void:
	for m in _boxes: m.queue_free()
	_boxes = []; parcels = []; _gone(randf_range(25, 90))
func dump() -> Dictionary: return {"finds": finds, "sights": sights}
func restore(d: Dictionary) -> void: finds = int(d.get("finds", 0)); sights = int(d.get("sights", 0))
