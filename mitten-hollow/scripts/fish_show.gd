class_name FishShow
extends Node3D
## What you see of the fishing: the camp on the ice, rods, lines, rings on the water, the fish in your mittens, the box of ice, and where your eyes are.
## Decides nothing. What happens is in angler.gd.

const BESIDE := 0.62             # the camera looks past your shoulder at the hole, from a little to the side
const DROP := Color("d5ecf6")
## The things of one of you.
class Kit:
	var root: Node3D; var rod: Node3D; var joints: Array[Node3D] = []; var reel: Node3D; var bob: Node3D; var bait: Node3D; var spring: Node3D; var line: MultiMeshInstance3D; var ring: MeshInstance3D; var hint: MultiMeshInstance3D; var shade: Node3D; var fish: FishBuild.Body
	var auger: Node3D; var ladle: Node3D; var box: Node3D; var lid: Node3D; var parcel: Node3D; var card: Control; var gauge: Control; var aim := Vector2(0.0, 0.45); var bend := Vector2.ZERO; var cam := 0.0; var face := 0.0; var side := 1.0; var turn := Vector2(NAN, 0.0); var droop := 0.0; var droop_v := 0.0; var tug_ := 0.0; var off := 0.0
var kits := {}; var place: Node3D; var idle: Array[Node3D] = []; var _open: Array[Node3D] = []; var _rings: MultiMeshInstance3D; var _rip: Array = []; var _t := 0.0; var _pass: Node3D; var _pass_t := -1.0; var _pass_way := [Vector3.ZERO, Vector3.ZERO]; var _pack: Node3D; var _bearer: Player

func _ready() -> void:
	process_priority = 20
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; var q := PlaneMesh.new(); q.size = Vector2.ONE * 2.0; mm.mesh = q; mm.instance_count = 24; mm.visible_instance_count = 0
	_rings = MultiMeshInstance3D.new(); _rings.multimesh = mm; var m := ShaderMaterial.new(); m.shader = preload("res://shaders/ripple.gdshader"); m.render_priority = 1; _rings.material_override = m; _rings.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _rings.custom_aabb = AABB(Vector3(-4000, -50, -4000), Vector3(8000, 200, 8000)); add_child(_rings)

# ---------------------------------------------------------------- the camp
const SEATS := ["stool", "crate", "log", "churn"]
func camp(on: bool) -> void:
	if place == null and on: _build_camp()
	if place: place.visible = on
func _build_camp() -> void:
	place = Node3D.new(); place.position = Fishing.CAMP; add_child(place)
	for q: Array in [["lantern", 0.0, 0.0, 0.0], ["heap", 0.0, 0.0, 0.0], ["bucket", 43.0, 1.75, 0.9], ["sign", 58.0, 2.75, 0.0], ["blocks", 132.0, 2.45, 0.3], ["stool", 0.0, Fishing.SIT, 0.0], ["crate", 90.0, Fishing.SIT, 0.0], ["log", 180.0, Fishing.SIT, 0.0], ["churn", 270.0, Fishing.SIT, 0.0]]:
		var n := FishGear.piece(q[0]); var a := Fishing.round_(q[1], q[2]) - Fishing.CAMP; n.position = a + Vector3.UP * (0.05 if q[0] == "lantern" else 0.0); n.rotation.y = (G.yaw_of(-a) if q[2] > 0.0 else 0.0) + q[3]; if q[0] == "sign": n.rotation.y = G.yaw_of(Vector3(-1, 0, -0.15))
		place.add_child(n)
	for k in 4: idle.append(_resting(k))
## A rod that waits for somebody, stuck in a little heap of snow beside its seat.
func _resting(k: int) -> Node3D:
	var n := Node3D.new(); var a := Fishing.round_(k * 90.0 + 16.0, Fishing.SIT + 0.28) - Fishing.CAMP; n.position = a; n.rotation = Vector3(1.22, G.yaw_of(-a), 0.10 * (k % 2)); place.add_child(n); var r := _rod(Color("c9b28a"), 0.80); n.add_child(r[0]); (r[0] as Node3D).position.z = -0.12; return n
## Open water wherever somebody has drilled today; elsewhere a round patch of new ice shows where a hole was.
func holes() -> void:
	for n in _open: n.queue_free()
	_open = []; var s := G.fish.at_spot("hole"); if s.is_empty() or place == null: return
	for i in 4:
		var n := Node3D.new(); n.position = Fishing.hole(s, i) - Fishing.CAMP; n.rotation.y = i * 1.3; place.add_child(n); _open.append(n)
		if not G.fish._holes.has("hole %d" % i): var c := FishGear.piece("patch"); c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; c.layers = 1; n.add_child(c); continue
		var wa := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2.ONE * (Fishing.HOLE_R * 2.0 + 0.05); wa.mesh = pm; var m := ShaderMaterial.new(); m.shader = preload("res://shaders/hole.gdshader"); m.set_shader_parameter("wide", Fishing.HOLE_R); wa.material_override = m; wa.position.y = -0.07; wa.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.add_child(wa)
		for id: String in ["wall", "rim"]: var c := FishGear.piece(id); c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; c.layers = 1; n.add_child(c)
## [the whole rod, its joints, the crank]. `k`: how long.
static func _rod(c: Color, k: float) -> Array:
	var root := Node3D.new(); root.add_child(FishGear.piece("grip")); var crank := FishGear.piece("crank"); crank.position = Vector3(0.0, -0.042, -0.05); root.add_child(crank); var up := root; var js: Array[Node3D] = []; var z: float = -float(FishGear.JOINTS[0])
	for i in 3:
		var j := Node3D.new(); j.position.z = z; up.add_child(j); var n := FishGear.piece("rod%d" % (i + 1)); n.scale.z = k; j.add_child(n); var w := FishGear.piece("wrap", FishGear.dyed(c)); w.scale = Vector3(1.0 - i * 0.16, 1.0 - i * 0.16, k); j.add_child(w); js.append(j); up = j; z = -float(FishGear.JOINTS[i + 1]) * k
	var end := Node3D.new(); end.position.z = z; up.add_child(end); js.append(end); return [root, js, crank]

# ---------------------------------------------------------------- one of you sits down
func kit(a: Angler) -> Kit: return kits.get(a)
func build(a: Angler) -> void:
	var k := Kit.new(); kits[a] = k; k.root = Node3D.new(); add_child(k.root); var c: Color = a.p.paint(); var r := _rod(c, 0.78 if a.spot.down else (_far(a) if a.real else float(a.spot.rod))); k.rod = r[0]; k.joints.assign(r[1]); k.reel = r[2]; k.root.add_child(k.rod); k.bob = Node3D.new(); k.root.add_child(k.bob); k.bob.add_child(FishGear.piece("bob")); k.bob.add_child(FishGear.piece("bobcap", FishGear.dyed(c)))
	k.bait = FishGear.piece("jig"); k.root.add_child(k.bait); k.spring = Node3D.new(); k.joints[3].add_child(k.spring); k.spring.add_child(FishGear.piece("spring")); k.line = FishGear.beads(10, Color(0.93, 0.91, 0.85)); k.root.add_child(k.line); k.ring = FishGear.piece("ring", FishGear.plain(FishGear.GOLD), false); k.ring.visible = false; k.root.add_child(k.ring)
	k.hint = FishGear.beads(5, FishGear.GOLD); k.hint.visible = false; k.root.add_child(k.hint); k.shade = FishGear.shade(); k.shade.visible = false; k.root.add_child(k.shade)
	if a.spot.down: k.auger = FishGear.piece("auger"); k.ladle = FishGear.piece("ladle"); k.root.add_child(k.auger); k.root.add_child(k.ladle); if a.i < idle.size(): idle[a.i].visible = false
	k.box = _box(); k.root.add_child(k.box); k.lid = k.box.get_node("lid"); k.parcel = FishGear.piece("parcel"); k.parcel.visible = false; k.root.add_child(k.parcel)      # a box for whoever comes home
	k.box.position = Fishing.seat(a.spot, a.i) + a.fwd() * (0.30 if a.spot.down else -0.30) + a.right() * 0.66; k.box.rotation.y = a.p.yaw - 0.15
	a.f = tip(a) + Vector3.DOWN * 0.3; k.aim = Vector2(0, 0.42)
## The long rod for open water, as long as the table says: the parts are as long as in _point.
static func _far(a: Angler) -> float: return (float(a.s.rod.long) + 0.15 - 0.16) / 0.64
## How high the water stands just there: the sea goes up and down.
static func _top(a: Angler, q: Vector3) -> float: return Sea.at(q) if Sea.me and "sea" in a.spot.live else a.water().y
static func _box() -> Node3D:
	var n := Node3D.new(); n.add_child(FishGear.piece("box")); n.add_child(FishGear.piece("iced")); var l := Node3D.new(); l.name = "lid"; l.position = Vector3(0, 0.235, -0.135); l.add_child(FishGear.piece("lid")); n.add_child(l); return n
func drop(a: Angler) -> void:
	var k := kit(a); if k == null: return
	hide_card(a); if is_instance_valid(k.gauge): k.gauge.queue_free()
	kits.erase(a); k.root.queue_free(); if a.spot.id == "hole" and a.i < idle.size(): idle[a.i].visible = true
func body(a: Angler) -> FishBuild.Body: var k := kit(a); return k.fish if k and is_instance_valid(k.fish) else null
func dress(a: Angler) -> void: bare(a); var k := kit(a); k.fish = FishBuild.body(a.kind, a.cm); k.root.add_child(k.fish)
func bare(a: Angler) -> void: var k := kit(a); if k and k.fish: k.fish.queue_free(); k.fish = null
func swims_off(a: Angler) -> void: var k := kit(a); splash(a.to, 0.55); G.sfx.play("splash", a.to, -5.0, 1.1); a.p.wave = 1.2; a.gone = a.to + a.right() * (1.0 if randf() < 0.5 else -1.0) * 3.0 + a.fwd() * 2.4; if k.fish: k.fish.visible = false

# ---------------------------------------------------------------- every picture
func tip(a: Angler) -> Vector3: var k := kit(a); return k.joints[3].global_position if k and k.joints[3].is_inside_tree() else a.p.position + Vector3.UP
func eyes_at(a: Angler) -> Vector3:
	var b := body(a); if b and a.act in ["leap", "up", "hold"]: return b.global_position
	return a.water() if a.spot.down else a.f
static func _mitt(n: Node3D) -> Vector3: return n.get_global_transform_interpolated() * Vector3(0, -0.335, -0.01)
func _process(dt: float) -> void:
	_t += dt; var far := G.eye_far(Fishing.CAMP); var lamp := Fishing._lamp; if not lamp.is_empty() and G.fish.frozen and far < 40.0: lamp.e = float(lamp.had) * (1.0 + 0.05 * sin(_t * 9.0) + 0.04 * sin(_t * 14.3 + 1.0))
	if place: place.visible = G.fish.frozen and far < 90.0
	for a: Angler in kits: if is_instance_valid(a.p) and a.p in G.players: _draw(a, kits[a], dt)
	_ripples(dt); _gliding(dt); _carry()
func _draw(a: Angler, k: Kit, dt: float) -> void:
	var p := a.p; if not k.rod.is_inside_tree(): return
	var done := a.act in ["up", "hold", "water", "free", "pack"]; var work := a.act in ["drill", "skim"]; var deep := a.act in ["down", "fight", "swing"]
	_arms(a, k, done, work, deep); _point(a, k, dt, done, work, deep); _float(a, k, dt, deep); _ring(a, k); _shade(a, k, dt, deep); _fish(a, k, dt); _tools(a, k); _string(a, k, done, work, deep)
	if k.parcel: _packing(a, k)
	if a.act == "hold":
		if not is_instance_valid(k.card) or k.card.get_parent() != _tray(p): card(a)      # somebody came or went, and the views were dealt out anew
		k.card.visible = not G.snap.up(p) and Desk.of(p) == null and not G.main.photo
	_gauge(a, k, deep)
## Both arms, each picture: see Kid._animate.
func _arms(a: Angler, k: Kit, done: bool, work: bool, deep: bool) -> void:
	var p := a.p; var go := sin(a.crank); var go2 := cos(a.crank); var turning := a.act == "reel" or deep and absf(a.s.wound) > 0.01; if not turning: go = 0.0; go2 = 0.0
	p.lens_up = true; if G.snap.up(p) and a.act != "hold": return
	if a.act == "drill": p.lens_arms = [1.02 + 0.20 * sin(a.turned * TAU), 0.42 + 0.20 * cos(a.turned * TAU), 0.0, 1.22 - 0.10 * sin(a.turned * TAU), -0.40, 0.0]
	elif a.act == "skim": var u := clampf(a.t / 0.55, 0.0, 1.0); p.lens_arms = [0.70, 0.30, 0.0, lerpf(0.55, 1.35, sin(PI * u)), lerpf(-0.2, 0.55, smoothstep(0.5, 1.0, u)), 0.0]
	elif a.act == "tie": p.lens_arms = [1.45 + 0.08 * sin(a.tied * 14.0), 0.62, 0.0, 1.45 + 0.08 * cos(a.tied * 14.0), -0.62, 0.0]
	elif a.act == "water" or a.act == "free" and a.spot.down: p.lens_arms = [0.78 + 0.03 * sin(a.t * 6.0), 0.36, 0.0]; p.lens_up = a.act == "water" or a.t < 1.1
	elif a.act == "pack": var u := a.t; p.lens_arms = [0.95 + 0.14 * sin(u * 9.0) * float(u > 0.6 and u < 2.4), 0.05, 0.0, 0.95 + 0.14 * cos(u * 9.0) * float(u > 0.6 and u < 2.4), -0.62, 0.0]
	elif done: var wide := lerpf(0.34, -0.30, smoothstep(0.25, 1.0, Fish.metres(a.cm))); p.lens_arms = [1.62 + 0.05 * sin(a.t * 5.0), wide, 0.0]; p.lens_up = a.act != "free" or a.t < 0.5
	elif deep: var up := clampf(a.pitch, -1.1, 1.2 if a.act != "swing" else 2.3); p.lens_arms = [1.02 + 0.30 * up + 0.15 * go, 0.55 + 0.12 * go2, 0.0, 1.02 + 0.48 * up, -0.12 + a.yaw * 0.5, 0.0]
	else: var up := k.aim.y; p.lens_arms = [1.10 + 0.16 * go + up * 0.35, 0.55 + 0.12 * go2, 0.0, 0.92 + up * 0.55, -0.10, 0.0]
	if G.fish.posing(p) and CamBuild._held.has(p): CamBuild.hold(p, "", false); p.lens_up = true
## Where the rod points, and how it bends. In Real both come out of the sums.
func _point(a: Angler, k: Kit, dt: float, done: bool, work: bool, deep: bool) -> void:
	var p := a.p; var grip := _mitt(p.arm_r); var fresh := a.took < 0.1; var b: Basis; var at_ := grip; var load_ := 0.0; var aside := 0.0; var bow: Array = [0.15, 0.32, 0.53]
	if done or work or a.act == "tie": # laid down beside you
		b = Basis(Vector3.UP, p.yaw + 0.35); var down := Fishing.seat(a.spot, a.i) + Basis(Vector3.UP, p.yaw) * Vector3(-0.44, 0.03, -0.05); at_ = down if a.act != "up" else grip.lerp(down, smoothstep(0.0, 0.5, a.t))
		if a.act == "tie": at_ = grip; b = Basis(Vector3.UP, p.yaw + 0.5) * Basis(Vector3.RIGHT, 0.5)
	elif deep or a.real:
		var to := a.w(a.s.tip) - grip; b = Basis.looking_at(to.normalized(), Vector3.UP if absf(to.normalized().y) < 0.97 else G.fwd(p.yaw)); k.rod.scale = Vector3.ONE; var long := 0.16 + 0.64 * (0.78 if a.spot.down else _far(a)); k.rod.scale.z = clampf(to.length() / long, 0.8, 1.5); bow = a.s.rod.bow
		var x := a.s.bend / float(a.s.rod.long) + (0.0 if a.s.who and a.act == "fight" else 0.02); var dir := b.inverse() * (a.water() + Vector3.DOWN * 0.2 - a.w(a.s.tip)).normalized() if a.s.tip.y > -0.1 and a.spot.down else b.inverse() * (a.w(a.s.at) - a.w(a.s.tip)).normalized(); load_ = x * 1.9 * maxf(0.0, -dir.y); aside = x * 1.9 * -dir.x
	else:
		var flat := G.flat((a.to if a.act == "wait" else a.f if not a.act in ["ready", "aim"] else a.water()) - grip); var yaw := G.yaw_of(flat) if flat.length() > 0.15 else p.yaw; var pitch := 0.42
		match a.act:
			"aim": pitch = lerpf(0.42, 1.05, a.power)
			"fly": pitch = 0.10
			"wait": pitch = 0.34 + 0.012 * sin(_t * 1.7)
			"bite": pitch = 0.16
			"reel": pitch = 0.62 + 0.10 * a.strain + 0.03 * sin(a.crank); yaw += a.lean * signf(a.pull_to) * 0.25
			"leap": pitch = 0.30 if a.slack else 0.72
		k.aim = Vector2(lerp_angle(k.aim.x, wrapf(yaw - p.yaw, -0.9, 0.9), 1.0 - exp(-9.0 * dt)), G.damp(k.aim.y, pitch, 14.0 if a.act == "fly" else 8.0, dt)); b = Basis(Vector3.UP, p.yaw + k.aim.x) * Basis(Vector3.RIGHT, k.aim.y)
		match a.act:
			"bite": load_ = 0.28 + 0.16 * sin(a.t * 22.0)
			"reel": load_ = 0.75 * a.strain + 0.05 * sin(a.t * 9.0); aside = a.pull * 0.25
			"leap": load_ = 0.05 if a.slack else 0.30
			"wait": load_ = 0.02 + (0.06 * maxf(0.0, sin((a.due - a.t) * 11.0)) if a.nibs > 0 and a.due - a.t > 1.0 else 0.0)
			"fly": load_ = -0.10 * (1.0 - minf(1.0, a.t * 4.0))
	var stretch := k.rod.scale.z if deep or a.real and not done and not work else 1.0
	k.rod.global_transform = Transform3D(b, at_) if fresh or deep else k.rod.global_transform.orthonormalized().interpolate_with(Transform3D(b, at_), 1.0 - exp(-24.0 * dt)); k.rod.scale = Vector3(1, 1, stretch)
	k.bend = k.bend.lerp(Vector2(load_, aside), 1.0 - exp(-(30.0 if deep else 12.0) * dt)); for i in 3: k.joints[i].rotation = Vector3(-clampf(k.bend.x, -0.3, 1.15) * float(bow[i]), clampf(k.bend.y, -0.9, 0.9) * float(bow[i]), 0)
	k.reel.rotation.x = -a.crank
	# the soft wire at the very tip: it nods when somebody pulls, and springs up when somebody lifts the bait
	var heavy := clampf(a.s.pull / 0.55, 0.0, 1.0) if deep else 0.05; if deep and not a.s.ground and a.s.pull > 0.0: heavy = maxf(heavy, 0.16)
	k.droop_v += ((heavy * 1.25 - k.droop) * 260.0 - k.droop_v * 11.0) * minf(dt, 0.03); k.droop = clampf(k.droop + k.droop_v * minf(dt, 0.03), -0.25, 1.4); k.spring.rotation = Vector3(-k.droop, 0, 0); k.spring.visible = a.real
func end_of(a: Angler, k: Kit) -> Vector3: return k.spring.global_transform * Vector3(0, 0, -0.13) if a.real else tip(a)
func _float(a: Angler, k: Kit, dt: float, deep: bool) -> void:
	var wa := a.water(); var t := end_of(a, k); var bobs: bool = a.real and a.s.bait.get("rig", "") == "float"; k.bob.visible = not a.real and a.act in ["ready", "aim", "fly", "wait", "bite"] or bobs and (a.act in ["ready", "swing"] or a.act == "down" and a.look.get("phase", "") != "take"); k.bait.visible = a.real and (a.act == "ready" or deep and a.s.who == null and a.s.at.y > -0.06) and not a.bare and not bobs
	if a.real:
		if a.act in ["ready", "swing"]: a.f = a.f.lerp(t + Vector3(sin(_t * 2.1) * 0.02, -0.20, cos(_t * 1.7) * 0.02), 1.0 - exp(-10.0 * dt))
		elif deep and bobs and a.s.who == null and not a.s.flying: # a nod for every tap, and under it goes when somebody means it
			a.f = a.w(a.s.flt); var dip := 0.0; if a.look.get("phase", "") == "nibble": dip = 0.10 * clampf(float(a.look.tap) / 0.09, 0.0, 1.0)
			a.f.y = maxf(a.f.y, _top(a, a.f)) - dip; k.bob.rotation = Vector3(sin(_t * 1.9) * 0.12, 0, cos(_t * 1.5) * 0.12)
		elif deep: a.f = a.w(a.s.at); if a.s.flying: k.bob.rotation.x += dt * 9.0
		if bobs: k.bob.global_position = a.f; k.bob.scale = Vector3.ONE * clampf(a.f.distance_to(t) / 7.0, 1.0, 3.2)      # far out it is a little larger, or nobody could see it
		k.bait.global_position = a.f; return
	match a.act:
		"ready", "aim": a.f = a.f.lerp(t + Vector3(sin(_t * 2.1) * 0.02, -0.30, cos(_t * 1.7) * 0.02), 1.0 - exp(-10.0 * dt)); k.bob.rotation = Vector3.ZERO
		"fly": k.bob.rotation.x += dt * 9.0
		"wait":
			var left := a.due - a.t; var dip := 0.0; if left > 1.0 and left < 2.0: dip = 0.035 * maxf(0.0, sin((2.0 - left) * 11.4)) * smoothstep(1.0, 1.15, left)
			var still := 1.0 - a.hush; a.f = a.to + Vector3(sin(_t * 0.9) * 0.012 * still, 0.006 + sin(_t * 2.3) * 0.007 * still - dip, cos(_t * 0.7) * 0.012 * still); k.bob.rotation = Vector3(sin(_t * 1.9) * 0.10, 0, cos(_t * 1.5) * 0.10) * still
		"bite": a.f = a.to + Vector3(sin(a.t * 9.0) * 0.02, -0.11 + 0.03 * sin(a.t * 13.0), 0)
	var sunk := Vector3.DOWN * (0.07 if a.spot.down and a.act in ["wait", "bite"] else 0.0); k.bob.global_position = a.f + sunk; var _w := wa
## The line, from the tip to whatever hangs on it, and no further than the water.
func _string(a: Angler, k: Kit, done: bool, work: bool, deep: bool) -> void:
	var from := end_of(a, k); var end := a.f; var sag := 0.0; var wa := a.water(); k.line.visible = not work and a.act != "tie" and (not done or a.act == "up")
	match a.act:
		"fly": sag = -0.10
		"wait": sag = 0.04 + 0.02 * from.distance_to(a.f); end = a.f + Vector3.UP * 0.0
		"bite", "reel": end.y = wa.y - (0.07 if a.spot.down else 0.0)
		"leap", "up":
			if k.fish: end = k.fish.global_position + k.fish.global_basis.z * -0.38 * k.fish.long
			elif a.spot.down: end = wa + Vector3.DOWN * 0.07
			sag = 0.10 if a.slack else 0.02
	if deep and not a.spot.down and a.act != "swing": # down to where it goes into the water. In the air it trails behind, and when it is loose it hangs in a bow
		end = a.w(a.s.at) if not k.bob.visible else a.f; var top := _top(a, end); if end.y < top: end = from.lerp(end, clampf((from.y - top) / maxf(from.y - end.y, 0.05), 0.0, 1.0))
		sag = clampf(0.02 * from.distance_to(end), 0.0, 0.5) * (1.0 if a.s.pull < 0.3 else 0.25) * (-0.6 if a.s.flying else 1.0)
	if deep and a.s.at.y < -0.05 and a.spot.down: # it disappears in the hole, where the ice turns it
		var q := a.s.path(a.s.at); var dir: Vector3 = q[1]; var l := maxf(0.0, (a.s.tip.y + 0.07) / maxf(-dir.y, 0.05)); var e := a.s.tip + dir * l; var r := Vector2(e.x, e.z).limit_length(Fishing.HOLE_R * 0.9); end = a.w(Vector3(r.x, -0.07, r.y)); if a.s.tip.y < 0.0: k.line.visible = false
		sag = clampf((a.s.out - float(q[0])) * 0.4, 0.0, 0.16)
	var n := k.line.multimesh.instance_count; var wide := clampf(a.p.cam.global_position.distance_to(end) * 0.0016, 0.0035, 0.02) if not G.split.on else 0.005; for i in n:
		var u0 := float(i) / n; var u1 := float(i + 1) / n; var q0 := from.lerp(end, u0) + Vector3.DOWN * sag * 4.0 * u0 * (1.0 - u0); var q1 := from.lerp(end, u1) + Vector3.DOWN * sag * 4.0 * u1 * (1.0 - u1); var l := q0.distance_to(q1); var dir := (q1 - q0) / maxf(l, 0.0001)
		k.line.multimesh.set_instance_transform(i, Transform3D(Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT) * Basis.from_scale(Vector3(wide, wide, l + 0.002)), (q0 + q1) * 0.5) if l > 0.0005 else Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), q0))
## Gold: now. Only on Calm, and only the one it is for sees it.
func _ring(a: Angler, k: Kit) -> void:
	var w := a.water(); var bits := 1 << (10 + a.p.seat); k.ring.layers = bits; k.hint.layers = bits; k.ring.visible = a.act == "bite" or a.act == "leap" and not a.slack and a.t > 0.12 and a.t < 1.35
	if k.ring.visible and (a.act == "bite" or a.spot.down): k.ring.global_transform = Transform3D(Basis.from_scale(Vector3.ONE * (1.06 + 0.12 * sin(a.t * 10.0))), Vector3(a.to.x, w.y + (0.10 if a.spot.down else 0.03), a.to.z))
	elif k.ring.visible and k.fish: k.ring.global_transform = Transform3D(a.p.cam.global_basis.orthonormalized() * Basis(Vector3.RIGHT, PI / 2) * Basis.from_scale(Vector3.ONE * (0.75 + k.fish.long * 1.5 + 0.10 * sin(a.t * 12.0))), k.fish.global_position)
	# a small arrow on the water: lean this way. Bright when you do
	k.hint.visible = a.act == "reel" and absf(a.pull) > 0.3 and (a.helped < 12.0 or a.lean > 0.2); if not k.hint.visible: return
	var r := a.right() * -signf(a.pull_to); var fo := a.fwd(); var o := Vector3(w.x if a.spot.down else a.f.x, w.y + (0.10 if a.spot.down else 0.06), w.z if a.spot.down else a.f.z) + r * (0.34 + 0.05 * sin(a.t * 8.0)); var big := 0.030 if a.lean < 0.2 else 0.044
	for i in 5: var v: Array = [[0.0, -0.10], [0.05, -0.05], [0.10, 0.0], [0.05, 0.05], [0.0, 0.10]][i]; k.hint.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * big), o + r * float(v[0]) + fo * float(v[1])))
## A dark shape under the ice. The deeper it is, the less there is to see.
func _shade(a: Angler, k: Kit, dt: float, deep: bool) -> void:
	var m: StandardMaterial3D = k.shade.get_meta("mat"); var w := a.water(); var was := k.shade.position; var to := was; var ink := 0.0; var left := a.due - a.t; var c := a.to
	if deep:
		if a.act == "fight": to = a.w(Vector3(a.s.at.x, 0, a.s.at.z)); ink = 0.62 * exp(a.s.at.y * 0.38)
		elif not a.look.is_empty(): # it comes, looks at it from all sides, and is very still just before it bites
			var u := clampf(1.0 - float(a.look.t) / 1.8, 0.0, 1.0) if a.look.phase == "look" else 0.0; var ang := _t * (1.1 if a.look.phase == "look" else 0.15); var near := Vector3(cos(ang), 0, sin(ang)) * (0.34 if a.look.phase == "look" else 0.10); to = a.w(near.lerp(a.look.from, u * u)); ink = 0.55 * exp(a.s.at.y * 0.38) * (1.0 - u)
	else:
		match a.act:
			"wait": var u := clampf((a.due - 1.0 - a.t) / 3.2, 0.0, 1.0); var ang := atan2(a.gone.z - c.z, a.gone.x - c.x) + u * 2.6 + 0.6; var r := lerpf(0.20, 4.6, u * u); to = c + Vector3(cos(ang) * r, 0, sin(ang) * r); ink = 0.52 * smoothstep(1.0, 0.75, u) * smoothstep(0.55, 1.15, left)
			"bite": to = c + Vector3(sin(a.t * 3.0), 0, cos(a.t * 3.0)) * 0.10; ink = 0.35
			"reel": to = (a.f if not a.spot.down else w + a.right() * a.pull * 1.6 * a.d + a.fwd() * a.d) + Vector3(sin(_t * 5.0), 0, cos(_t * 4.0)) * 0.05; ink = 0.55 * (1.0 - 0.6 * a.d)
			"free": if a.t > 0.62: var u := (a.t - 0.62) / 1.38; to = a.to.lerp(Vector3(a.gone.x, a.to.y, a.gone.z), u * u); ink = 0.5 * (1.0 - u)
	m.albedo_color.a = move_toward(m.albedo_color.a, ink, dt * 2.0); k.shade.visible = m.albedo_color.a > 0.01; to.y = w.y + 0.008 if a.spot.down else _top(a, to) + 0.02; if not k.shade.visible: k.shade.position = to; return
	var go := G.flat(to - was); k.shade.position = to; _swim(k.shade, go, a.cm, dt)
func _swim(n: Node3D, go: Vector3, cm: float, dt: float) -> void: var size := Fish.metres(cm) * 1.4 + 0.1; n.scale = Vector3(size * 0.9, 1, size); (n.get_node("tail") as Node3D).rotation.y = sin(_t * 9.0) * 0.45; if go.length() > 0.0005: n.rotation.y = G.damp_ang(n.rotation.y, G.yaw_of(go), 9.0, dt)
## The one you see: leaping, swinging over, in your mittens, and home again.
func _fish(a: Angler, k: Kit, dt: float) -> void:
	if a.act == "fight" and not a.spot.down and a.s.who and a.s.who.air and k.fish == null: dress(a)
	if k.fish == null: return
	var p := a.p; var r := a.right(); var l := _mitt(p.arm_l); var m := _mitt(p.arm_r); var mid := (l + m) * 0.5 + a.fwd() * 0.07 + Vector3.UP * (0.035 + k.fish.long * 0.05); var held := Transform3D(Basis.looking_at(r.rotated(a.fwd(), 0.10), Vector3.UP), mid); var fish := k.fish
	match a.act:
		"fight": # out of the water, shaking its head, and gone again
			fish.visible = a.s.who != null and a.s.who.air; if not fish.visible: return
			var v := a.w(a.s.vel) - a.water(); v = v + a.fwd() * 0.01; var at_ := a.w(a.s.at); at_.y += _top(a, at_) - a.water().y; fish.air = true; fish.global_transform = Transform3D(Basis.looking_at(v.normalized(), Vector3.UP if absf(v.normalized().y) < 0.97 else r), at_); fish.wag(dt, 1.5, 20.0); _drip(at_, dt * 26.0)
		"leap":
			var u := clampf(a.t / 1.5, 0.0, 1.0); var high := 0.62 + fish.long * 0.45; var s := signf(a.pull_to); var at_ := a.from + r * s * (u - 0.5) * 0.36 + Vector3.UP * (4.0 * high * u * (1.0 - u) - 0.10); var v := r * s * 0.5 + Vector3.UP * (4.0 * high * (1.0 - 2.0 * u)) * 0.55; fish.air = true; fish.global_transform = Transform3D(Basis.looking_at(v.normalized(), Vector3.UP if absf(v.normalized().y) < 0.97 else -r * s), at_); fish.wag(dt, 1.5, 20.0, 0.5 * sin(u * 9.0)); _drip(at_, dt * 26.0)
		"up":
			var u := smoothstep(0.0, 1.0, a.t / 0.85); var at_ := (a.from + Vector3.DOWN * 0.1).lerp(held.origin, u) + Vector3.UP * sin(PI * u) * 0.35; var b := Basis.looking_at(Vector3.UP, a.fwd()).slerp(held.basis, smoothstep(0.35, 1.0, u)); fish.air = true; fish.global_transform = Transform3D(b, at_); fish.wag(dt, 1.1, 17.0); _drip(at_, dt * 20.0)
		"hold": var lively := (0.25 + 0.95 * maxf(0.0, sin(a.t * 1.7 - 0.4))) * (1.0 if a.t < 9.0 else 0.5); fish.air = false; fish.wag(dt, lively, 13.0); held.origin.y += 0.012 * lively * sin(a.t * 26.0); fish.global_transform = held; _drip(mid, dt * 2.5)
		"water": # head first into the hole, a hand round its tail, until it starts to push
			var u := smoothstep(0.0, 0.55, a.t); var wake := clampf((a.t - 0.5) / maxf(a.rest, 0.1), 0.0, 1.0); var to := Transform3D(Basis.looking_at((Vector3.DOWN + a.fwd() * 0.15).normalized(), a.fwd()), a.water() + Vector3.DOWN * (fish.long * 0.05 + 0.02 * sin(a.t * 3.0))); fish.global_transform = Transform3D(held.basis.orthonormalized().slerp(to.basis, u), held.origin.lerp(to.origin, u)); fish.wag(dt, 0.15 + 1.1 * wake * wake, 5.0 + 11.0 * wake)
		"free":
			if a.spot.down: return
			if a.t < 0.05: a.to.y = _top(a, a.to)
			if a.t > 0.62: if fish.visible: fish.visible = false; splash(a.to, 0.9); G.sfx.play("splash", a.to, -3.0, 0.9); p.wave = 1.4; a.gone = a.to + r * (1.0 if randf() < 0.5 else -1.0) * 3.0 + a.fwd() * 2.4
			var u := clampf(a.t / 0.62, 0.0, 1.0); var at_ := a.from.lerp(a.to + Vector3.DOWN * 0.1, u) + Vector3.UP * 1.3 * u * (1.0 - u); var v := (a.to - a.from) + Vector3.UP * 1.3 * (1.0 - 2.0 * u); fish.global_transform = Transform3D(Basis.looking_at(v.normalized(), Vector3.UP if absf(v.normalized().y) < 0.97 else r), at_); fish.wag(dt, 1.4, 20.0)
		"pack": var u := smoothstep(0.0, 0.6, a.t); var in_ := k.box.global_position + Vector3.UP * lerpf(0.42, 0.10, smoothstep(0.45, 0.8, a.t)); fish.global_transform = Transform3D(held.basis, held.origin.lerp(in_, u)); fish.wag(dt, 0.1, 6.0); if a.t > 0.75: fish.visible = false
func _drip(at_: Vector3, chance: float) -> void: if randf() < chance: G.fx.emit(Fx.CLUMP, at_ + Fx.rnd(0.10), Fx.rnd(0.3) + Vector3.UP * 0.2, 0.5, 0.025, 7.0, 0.4, 0.0, DROP)
func _tools(a: Angler, k: Kit) -> void:
	if k.auger == null: return
	var w := a.water(); k.auger.visible = a.act == "drill"; k.ladle.visible = a.act == "skim"
	if k.auger.visible: k.auger.global_transform = Transform3D(Basis(Vector3.UP, -a.turned * TAU), w + Vector3.DOWN * a.cut + Vector3(sin(a.turned * TAU), 0, cos(a.turned * TAU)) * 0.004)
	if k.ladle.visible: var u := clampf(a.t / 0.55, 0.0, 1.0); var g := _mitt(a.p.arm_r); var low := w + Vector3.DOWN * 0.05; var side := w + a.right() * 0.42 + Vector3.UP * 0.35; var e := low.lerp(side, smoothstep(0.35, 1.0, u)) + Vector3.UP * 0.22 * sin(PI * u); k.ladle.global_transform = Transform3D(Basis.looking_at((e - g).normalized(), Vector3.UP), g); k.ladle.scale = Vector3(1, 1, g.distance_to(e) / 0.62)
	if k.lid:
		var open := smoothstep(0.0, 0.4, a.t) * smoothstep(2.9, 2.5, a.t) if a.act == "pack" else 0.0
		k.lid.rotation.x = open * -1.75      # it opens towards you who are looking, so that nobody sees more than a lid
## Behind the lid it is rinsed and wrapped. What comes up again is a parcel, and that goes on the ice.
func _packing(a: Angler, k: Kit) -> void:
	k.parcel.visible = a.act == "pack" and a.t > 1.25 and a.t < 2.62; if a.act != "pack": return
	var at_ := k.box.global_position; if a.t > 0.8 and a.t < 1.3: _drip(at_ + Vector3.UP * 0.42, 0.5)
	if k.parcel.visible: var up := smoothstep(1.25, 1.6, a.t) * smoothstep(2.5, 2.05, a.t); k.parcel.global_transform = Transform3D(Basis(Vector3.UP, a.p.yaw + 0.2), at_ + Vector3.UP * lerpf(0.12, 0.46, up)); k.parcel.scale = Vector3(1, 1, 1) * clampf(0.7 + Fish.metres(a.cm) * 0.8, 0.8, 1.35)
## Whoever packed last has the box on their back on the way home, for everybody to see.
func _carry() -> void:
	var p := G.fish.carrier; var full: bool = G.larder != null and not G.larder.fish.is_empty(); if full and (not is_instance_valid(p) or not p in G.players): p = G.players[0]; G.fish.carrier = p
	var on: bool = full and is_instance_valid(p) and not G.fish.at(p) and not House.here(p) and not p.in_fight
	if not on: if is_instance_valid(_pack): _pack.visible = false
	if not on: return
	if not is_instance_valid(_pack) or _pack.get_parent() != p.body: if is_instance_valid(_pack): _pack.queue_free()
	if not is_instance_valid(_pack) or _pack.get_parent() != p.body: _pack = _box(); _pack.add_child(FishGear.piece("straps")); p.body.add_child(_pack); _pack.position = Vector3(0, 0.40, 0.335); _pack.rotation = Vector3(-0.06, PI, 0); _pack.scale = Vector3.ONE * 0.86
	_pack.visible = true
## An eel, or somebody else nobody fishes for: once across, right under you.
func passes(a: Angler, id: String) -> void:
	if _pass == null: _pass = FishGear.shade(); add_child(_pass)
	var q: Array = Fish.KINDS[id].cm; _pass.set_meta("cm", (float(q[0]) + float(q[1])) * 0.5); _pass.set_meta("id", id); var d := a.right() * (1.0 if randf() < 0.5 else -1.0); _pass_way = [a.water() - d * 3.4 + a.fwd() * 0.5, a.water() + d * 3.4 + a.fwd() * 0.1]; _pass_t = 0.0; _pass.position = _pass_way[0]
func _gliding(dt: float) -> void:
	if _pass == null or _pass_t < 0.0: return
	_pass_t += dt / 7.0; var u := _pass_t; var was := _pass.position; var side: Vector3 = (_pass_way[1] - _pass_way[0]).cross(Vector3.UP).normalized(); var at_: Vector3 = (_pass_way[0] as Vector3).lerp(_pass_way[1], u) + side * sin(u * 16.0) * 0.14; at_.y = _pass_way[0].y + 0.008; _pass.position = at_; (_pass.get_meta("mat") as StandardMaterial3D).albedo_color.a = 0.62 * sin(PI * clampf(u, 0.0, 1.0)); _swim(_pass, G.flat(at_ - was), _pass.get_meta("cm"), dt); if _pass.get_meta("id") == "eel": _pass.scale.x *= 0.45; _pass.scale.z *= 1.3
	_pass.visible = u < 1.0; if u >= 1.0: _pass_t = -1.0

# ---------------------------------------------------------------- water
func splash(at_: Vector3, k: float) -> void:
	if G.eye_far(at_) > 40.0: return
	for i in int(22 * k) + 2: var v := Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * 0.9 * k; v.y = randf_range(1.2, 2.9) * (0.45 + 0.55 * k); G.fx.emit(Fx.CLUMP, at_ + Fx.rnd(0.06), v, randf_range(0.4, 0.75), randf_range(0.022, 0.050), 8.5, 0.5, 0.0, DROP)
	for i in int(5 * k): G.fx.emit(Fx.POWDER, at_ + Fx.rnd(0.1), Vector3(0, 0.7 * k, 0) + Fx.rnd(0.3), 0.6, 0.16 * k + 0.06, 0.8, 1.5, 0.25, Color(0.86, 0.95, 1.0, 0.5))
	ripple(at_, 0.30 + 0.35 * k, 0.6 + 0.4 * k)
func ripple(at_: Vector3, wide: float, k: float) -> void:
	if Sea.me and G.flat(at_ - Sea.me.O).length() < 120.0: Sea.ring(at_, k * 0.5); return      # the sea makes its own rings
	_rip.append([at_, wide, k, 0.0]); if _rip.size() > 24: _rip.pop_front()
func _ripples(dt: float) -> void:
	var n := 0; var mm := _rings.multimesh; for q: Array in _rip: q[3] += dt / 1.15
	_rip = _rip.filter(func(q: Array) -> bool: return q[3] < 1.0); var low := 0.062 if G.fish.frozen else -0.006
	for q: Array in _rip: mm.set_instance_transform(n, Transform3D(Basis.from_scale(Vector3(q[1], 1.0, q[1])), Vector3(q[0].x, q[0].y - (low if q[0].z < Places.FAR else -0.006) + n * 0.0004, q[0].z))); mm.set_instance_custom_data(n, Color(q[3], q[2], floorf(float(q[1]) * 2.0 / 0.028), 0.0)); n += 1
	mm.visible_instance_count = n

# ---------------------------------------------------------------- your eyes
## The camera looks at you from the side where nobody sits.
func find_room(a: Angler) -> void:
	var k := kit(a); var least := INF; for s: float in [1.0, -1.0]:
		var at_ := _portrait(a, s, 1.0).origin; var c := 0.0; for q: Kid in G.kids: if q != a.p: c += maxf(0.0, 1.6 - q.position.distance_to(at_))
		if a.p._cam_hit(at_): c += 3.0
		if c < least - 0.01: least = c; k.side = s
func _portrait(a: Angler, s: float, k: float, look := 0.50) -> Transform3D:
	var base := Fishing.seat(a.spot, a.i); var at_ := base + Basis(Vector3.UP, a.p.yaw + s * 0.40) * Vector3(0, 0, -2.25 * k) + Vector3.UP * (0.92 + 0.14 * k); var high := 0.0 if a.sitting() else 0.30
	return Transform3D(Basis(), at_ + Vector3.UP * high).looking_at(base + Vector3.UP * (look + high))
func stand(a: Angler) -> Transform3D:
	var p := a.p; var k := kit(a); if is_nan(k.turn.x): k.turn = Vector2(p.cam_yaw, p.cam_pitch)
	var half := tan(deg_to_rad(Gear.fov(G.snap.of[p].cam)) * 0.5); var t := _portrait(a, k.side, maxf(clampf(0.66 / half, 1.3, 4.2), 3.0 if G.snap.of[p].cam.has("fixed") else 0.0) / 2.25, 0.66); var turn := Vector2(wrapf(p.cam_yaw - k.turn.x, -PI, PI), p.cam_pitch - k.turn.y).limit_length(1.2) * 0.3
	return Transform3D(Basis(Vector3.UP, turn.x) * t.basis * Basis(Vector3.RIGHT, turn.y), t.origin)
## Past your shoulder at the water, closer while you hold your breath, and then from the front. Called last by Player._camera.
func shoot(a: Angler, dt: float) -> void:
	var p := a.p; var k := kit(a); if k == null: return
	k.turn.x = NAN; var calm: bool = G.cfg.calm; var front := a.act in ["hold", "pack"] or a.act == "up" and a.t > 0.25; k.cam = 1.0 if calm else move_toward(k.cam, 1.0, dt / 0.9); k.face = move_toward(k.face, 1.0 if front else 0.0, dt * (99.0 if calm else 1.5)); var h := smoothstep(0.0, 1.0, a.hush)
	var b := Basis(Vector3.UP, p.cam_yaw) * Basis(Vector3.RIGHT, p.cam_pitch); var foc := p.shown() + Vector3.UP * (1.06 if a.sitting() else 1.42) + b.x * 0.46; var far := 2.7 - 0.35 * h; if a.spot.down: foc = a.water().lerp(p.shown(), 0.22) + Vector3.UP * 0.36; far = 2.65 - 0.45 * h
	var r := far; for n in range(1, 9): var q := foc + b.z * far * n / 8.0; if G.world.ground(q.x, q.z) + 0.2 > q.y or p._cam_hit(q): r = maxf(0.6, far * (n - 1) / 8.0); break
	var t := Transform3D(b, foc + b.z * r); var fov := 54.0 - 6.0 * h; k.off = move_toward(k.off, smoothstep(5.0, 28.0, a.f.distance_to(p.position)) if a.act in ["down", "fight"] and not a.spot.down else 0.0, dt * (99.0 if calm else 0.6)); fov -= 17.0 * k.off; var e := smoothstep(0.0, 1.0, k.face); if e > 0.0: t = t.interpolate_with(_portrait(a, k.side, 1.0), e); fov = lerpf(fov, 42.0, e)
	var c := smoothstep(0.0, 1.0, k.cam); p.cam.global_transform = p.cam.global_transform.interpolate_with(t, c); p.cam.fov = lerpf(p.cam.fov, fov, c)

# ---------------------------------------------------------------- on the glass
func _tray(p: Player) -> Tray: return G.split.panes[p.seat].tray if G.split.on and p.seat < G.split.panes.size() else G.ui.tray
## The card at the bottom edge: who that is.
func card(a: Angler) -> void:
	var tray := _tray(a.p); hide_card(a); kit(a).card = FishPage.card(a, tray.size.y < 420.0); tray.card = tray.put(kit(a).card)
func hide_card(a: Angler) -> void:
	var k := kit(a); if k == null or not is_instance_valid(k.card): return
	var t := k.card.get_parent() as Tray; if t and t.card == k.card: t.card = null
	k.card.queue_free(); k.card = null
## How much of what the line can hold is on it, where the drag lets go, and how much line is out. In the corner where the snowballs are otherwise.
func _gauge(a: Angler, k: Kit, deep: bool) -> void:
	var on: bool = deep and G.fish.gauge.get(str(a.p.peg), true) and not G.snap.up(a.p) and Desk.of(a.p) == null and G.main.state == "play" and not G.main.photo; var host: Control = G.split.panes[a.p.seat] if G.split.on and a.p.seat < G.split.panes.size() else G.ui.hud
	if on and (not is_instance_valid(k.gauge) or k.gauge.get_parent() != host):
		if is_instance_valid(k.gauge): k.gauge.queue_free()
		k.gauge = Control.new(); k.gauge.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); k.gauge.mouse_filter = Control.MOUSE_FILTER_IGNORE; if G.split.on: k.gauge.scale = Vector2.ONE * 0.8; k.gauge.offset_top = -40; k.gauge.offset_bottom = -40
		k.gauge.draw.connect(_ink.bind(a, k.gauge)); host.add_child(k.gauge)
	if is_instance_valid(k.gauge): k.gauge.visible = on; k.gauge.queue_redraw()
func _ink(a: Angler, c: Control) -> void:
	var s := a.s; var n := 14; var u := 11.0; var x0 := -24.0 - n * u; var y := -44.0; var load_ := clampf(s.pull / maxf(s.strong, 0.1), 0.0, 1.0); var f := G.ui.font(600); var say := func(t: String, at_: Vector2, sz: int, col: Color) -> void: c.draw_string_outline(f, at_, t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, 7, Color(UI.INK, 0.8)); c.draw_string(f, at_, t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, col)
	c.draw_rect(Rect2(x0 - 4, y - 4, n * u + 6, 20), Color(UI.INK, 0.72)); for i in n: c.draw_rect(Rect2(x0 + i * u, y, u - 3, 12), (Color("7fd0a0") if i < n * 0.5 else (Color("ffc861") if i < n * 0.78 else Color("ff6a55"))) if load_ * n > i + 0.3 else Color(1, 1, 1, 0.16))
	var at_ := x0 + clampf(s.most_pull() / maxf(s.strong, 0.1), 0.0, 1.0) * n * u; c.draw_rect(Rect2(at_ - 2, y - 9, 4, 22), Color("fff3df")); c.draw_rect(Rect2(at_ - 5, y - 12, 10, 4), Color("fff3df")); say.call("%.1f m" % maxf(0.0, s.out - 0.5), Vector2(x0 - 2, y - 16), 20, Color("fff3df") if s.run < 0.05 else Color("ffc861"))
