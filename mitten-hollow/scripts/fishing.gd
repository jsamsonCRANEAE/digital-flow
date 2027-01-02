class_name Fishing
extends Node3D
## Fishing, for one to four at once. One button, one stick: hold and let go to cast, wait, press when the float goes under, hold to reel in.
## The stick leans against the pull, which is quicker and never needed. When the fish leaps, let go for a moment: the drawing in the fish book gets prettier.
## The line never breaks, a bite you miss costs nothing, and every fish swims off again. There is no hook: they hold on to a crumb of bread because they are curious.
##
## Where you can fish is a list of plain descriptions, so that a new place is one call, `G.fish.add({...})`:
##   id, name      "quay", "the quay"
##   live          who lives there: ["sea"], see fish.gd
##   water         the middle of the water, at its surface           room    how far the float may lie from there
##   seats         [{"at": where you stand or sit, "yaw": where you look, "sit": true}, ...]: one for each who can fish there at the same time
##   down          true: a hole. Holding the button lets the line down. Without it you throw: the longer, the further out (near, far: metres from the seat)
##   bands         three words for how deep or how far. Leave it out, and it gets those that fit
##   rod           how long the rod is (1.0), and on: a Node3D all of this is measured from, if it moves, like a boat
##   shut          true: not now
## Nobody walks there by themselves: whoever stands near a free seat is asked. What is drawn there (stools, a pier) belongs to whoever adds the place.

const HOLE := Vector3(-28.0, World.ICE_Y, -3.9); const HOLE_R := 0.62; const SIT := 1.27      # the hole in the ice: where, how wide, and how far from its middle you sit
const LEAPS := [0.64, 0.30]; const WINDOW := [1.6, 2.6, 1e9]      # how much line is out when it leaps; and how long a bite waits for you, the first, second and third time
const DOWN := ["just under the ice", "half way down", "down by the stones"]; const OUT := ["close by", "a good way out", "far out, where it's deep"]
const DROP := Color("d5ecf6")

## One of you with a rod.
class Angler:
	var p: Player; var spot: Dictionary; var i := 0; var act := "ready"; var t := 0.0; var on := false; var was := true; var press := false; var mv := Vector2.ZERO; var away := 0.0
	var power := 0.0; var band := 0; var side := 0.0; var f := Vector3.ZERO; var from := Vector3.ZERO; var to := Vector3.ZERO      # the cast, the float, and where it flies
	var kind := ""; var cm := 0.0; var art := 0; var leap := 0; var due := 0.0; var nibs := 0; var jigs := 0; var miss := 0; var gone := Vector3.ZERO      # who is coming, and when
	var d := 1.0; var pull := 0.0; var pull_to := 0.0; var pull_t := 0.0; var strain := 0.0; var lean := 0.0; var slack := false; var late := 0.0; var helped := 0.0      # how much line is out, and who pulls where
	var new := false; var big := false; var took := 0.0; var hush := 0.0; var cam := 0.0; var face := 0.0; var side_ := 1.0; var turn := Vector2(NAN, 0.0); var crank := 0.0; var aim := Vector2(0.0, 0.45); var bend := Vector2.ZERO; var card: Control
	var kit: Node3D; var rod: Node3D; var joints: Array[Node3D] = []; var reel: Node3D; var bob: Node3D; var line: MultiMeshInstance3D; var ring: MeshInstance3D; var hint: MultiMeshInstance3D; var shade: Node3D; var fish: FishBuild.Body

var of := {}; var spots: Array[Dictionary] = []      # player -> Angler; and every place there is
var seen := {}; var casts := 0; var told := false; var full: Array = []; var _wait := {}; var _last := {}      # the fish book: kind -> {by, day, n, cm, cm_by, art}; and who has been waiting longest for you
var frozen := true; var place: Node3D; var idle: Array[Node3D] = []; var _col := {}; var _rings: MultiMeshInstance3D; var _rip: Array = []; var _t := 0.0; var _trail := {}
static var _lamp := {}

## The lantern has to be known before the light is laid out: called by World, like House.light_up.
static func light_up(w: World) -> void: _lamp = {"p": seat_at(-45.0, 1.42) + Vector3(0, 0.30, 0), "col": Color("ffae55"), "e": 1.15, "r": 7.5, "had": 1.15}; w.lamps.append(_lamp)
## Round the hole, in degrees from the first stool. 0 looks out over the pond.
static func seat_at(deg: float, far: float) -> Vector3: return HOLE + Vector3(0.8, 0, -0.6).rotated(Vector3.UP, -deg_to_rad(deg)) * far

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; process_priority = 20; physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; var q := PlaneMesh.new(); q.size = Vector2.ONE * 2.0; mm.mesh = q; mm.instance_count = 24; mm.visible_instance_count = 0
	_rings = MultiMeshInstance3D.new(); _rings.multimesh = mm; var m := ShaderMaterial.new(); m.shader = preload("res://shaders/ripple.gdshader"); m.render_priority = 1; _rings.material_override = m; _rings.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _rings.custom_aabb = AABB(Vector3(-4000, -50, -4000), Vector3(8000, 200, 8000)); add_child(_rings)
	_hole(); ice(true)

# ---------------------------------------------------------------- places
func add(s: Dictionary) -> void:
	drop(s.id); s = s.duplicate(); s.merge({"name": "the water", "live": ["pond"], "room": 2.0, "down": false, "rod": 1.0, "on": null, "shut": false, "near": 1.6, "far": 5.0}); if not s.has("bands"): s.bands = DOWN if s.down else OUT
	spots.append(s)
func drop(id: String) -> void:
	for p: Variant in of.keys(): if of[p].spot.id == id: lose(p)
	spots = spots.filter(func(s: Dictionary) -> bool: return s.id != id)
func at_spot(id: String) -> Dictionary:
	for s in spots: if s.id == id: return s
	return {}
## Is there anywhere to fish today?
func open() -> bool: return spots.any(func(s: Dictionary) -> bool: return not s.shut)
## Which waters the fish book has pages for: those you can get to, and those you have met somebody from.
func waters() -> Array: return Fish.WATER.keys().filter(func(w: String) -> bool: return spots.any(func(s: Dictionary) -> bool: return w in s.live) or seen.keys().any(func(k: String) -> bool: return Fish.KINDS.has(k) and Fish.KINDS[k]["in"] == [w]))
static func _xf(s: Dictionary) -> Transform3D: var n: Variant = s.on; return (n as Node3D).global_transform if n != null and is_instance_valid(n) else Transform3D.IDENTITY
static func seat(s: Dictionary, i: int) -> Vector3: return _xf(s) * (s.seats[i].at as Vector3)
static func seat_yaw(s: Dictionary, i: int) -> float: return float(s.seats[i].yaw) + _xf(s).basis.get_euler().y
static func surface(s: Dictionary) -> Vector3: return _xf(s) * (s.water as Vector3)
## The pond: frozen, with a hole in it, or open, to be fished from the bank. Whoever turns the seasons says so.
func ice(on: bool) -> void:
	frozen = on; place.visible = on; _lamp.e = float(_lamp.get("had", 1.0)) if on else 0.0; G.world.ice_mat.set_shader_parameter("hole", Vector3(HOLE.x, HOLE.z, HOLE_R if on else 0.0))
	if on:
		drop("bank"); var l := []; for k in 4: var at_ := seat_at(k * 90.0, SIT); l.append({"at": Vector3(at_.x, World.ICE_Y, at_.z), "yaw": G.yaw_of(HOLE - at_), "sit": true})
		add({"id": "hole", "name": "the hole in the ice", "live": ["pond"], "water": HOLE + Vector3.DOWN * 0.09, "room": 0.26, "down": true, "seats": l, "rod": 0.86})
		if _col.is_empty(): _col = G.world.dyn_circle(HOLE.x, HOLE.z, HOLE_R + 0.10, 0.45, "solid", null)
		for k in 4: if idle.size() <= k: idle.append(_resting(k))
	else:
		drop("hole"); if not _col.is_empty(): G.world.dyn.erase(_col); _col = {}
		var l := []; for deg: float in [-6.0, 6.0, 22.0, 34.0]: # four places on the near bank, a step from the water
			var dir := Vector2.from_angle(deg_to_rad(deg)); var r := 9.0; while r < 20.0 and G.world.on_ice(-36.0 + dir.x * r, 2.0 + dir.y * r): r += 0.1
			var q := Vector2(-36.0, 2.0) + dir * (r + 0.35); l.append({"at": G.world.at(q.x, q.y), "yaw": G.yaw_of(Vector3(-dir.x, 0, -dir.y)), "sit": false})
		add({"id": "bank", "name": "the pond", "live": ["pond"], "water": Vector3(-36.0, World.ICE_Y, 2.0), "room": 8.0, "near": 1.8, "far": 6.0, "rod": 1.25, "seats": l})

func _hole() -> void:
	place = Node3D.new(); place.position = HOLE; add_child(place); var w := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2.ONE * (HOLE_R * 2.0 + 0.08); w.mesh = pm; var m := ShaderMaterial.new(); m.shader = preload("res://shaders/hole.gdshader"); w.material_override = m; w.position.y = -0.09; w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; place.add_child(w)
	for q: Array in [["wall", 0.0, 0.0, 0.0], ["rim", 0.0, 0.0, 0.0], ["stool", 0.0, SIT, 0.0], ["crate", 90.0, SIT, 0.0], ["log", 180.0, SIT, 0.0], ["churn", 270.0, SIT, 0.0], ["lantern", -45.0, 1.42, 0.4], ["bucket", 43.0, 1.36, 0.9], ["sign", 62.0, 2.35, 1.15], ["saw", 128.0, 1.95, 0.5], ["blocks", 138.0, 2.25, 0.3]]:
		var n := FishGear.piece(q[0]); var a := seat_at(q[1], q[2]) - HOLE if q[2] > 0.0 else Vector3.ZERO; n.position = a; n.rotation.y = (G.yaw_of(-a) if q[2] > 0.0 else 0.0) + q[3]; if q[0] in ["sign"]: n.rotation.y = G.yaw_of(Vector3(-1, 0, -0.25)) - 0.25
		if q[0] == "saw": n.rotation = Vector3(0.16, 0.7, 0.10)
		if q[0] in ["wall", "rim"]: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.layers = 1
		place.add_child(n)
## A rod that waits for somebody, stuck in a little heap of snow beside its seat.
func _resting(k: int) -> Node3D:
	var n := Node3D.new(); var a := seat_at(k * 90.0 + 17.0, SIT + 0.30) - HOLE; n.position = a; n.rotation = Vector3(1.22, G.yaw_of(-a), 0.10 * (k % 2)); place.add_child(n); var rod := _rod(Color("c9b28a"), 0.86); n.add_child(rod[0]); (rod[0] as Node3D).position.z = -0.12; return n
## [the whole rod, its joints, the crank]. `k`: how long.
static func _rod(c: Color, k: float) -> Array:
	var root := Node3D.new(); root.add_child(FishGear.piece("grip")); var crank := FishGear.piece("crank"); crank.position = Vector3(0.0, -0.042, -0.05); root.add_child(crank); var up := root; var js: Array[Node3D] = []; var z: float = -float(FishGear.JOINTS[0])
	for i in 3:
		var j := Node3D.new(); j.position.z = z; up.add_child(j); var n := FishGear.piece("rod%d" % (i + 1)); n.scale.z = k; j.add_child(n); var w := FishGear.piece("wrap", FishGear.dyed(c)); w.scale = Vector3(1.0 - i * 0.16, 1.0 - i * 0.16, k); j.add_child(w); js.append(j); up = j; z = -float(FishGear.JOINTS[i + 1]) * k
	var tip := Node3D.new(); tip.position.z = z; up.add_child(tip); js.append(tip); return [root, js, crank]

# ---------------------------------------------------------------- sitting down, getting up
func at(p: Player) -> bool: return of.has(p)
func _taken(s: Dictionary, i: int) -> bool: return of.values().any(func(a: Angler) -> bool: return a.spot.id == s.id and a.i == i)
## The nearest free seat within reach: [spot, which], or nothing.
func near(p: Player) -> Array:
	var best := 1.25; var o: Array = []
	for s in spots:
		if s.shut: continue
		for i in (s.seats as Array).size(): var l := seat(s, i).distance_to(p.position); if l < best and not _taken(s, i): best = l; o = [s, i]
	return o
func take(p: Player, s: Dictionary, i: int) -> void:
	if at(p) or _taken(s, i): return
	var a := Angler.new(); a.p = p; a.spot = s; a.i = i; of[p] = a; p.pack_t = -1.0; p.charge = -1.0; p.crouch = false; p.mug = 0.0; if G.friends.talker == p: G.friends.stop()
	_put(a); if s.seats[i].get("sit", false): p.sit_at(seat(s, i), G.fwd(seat_yaw(s, i)))
	p._sqv -= 2.0; p.reset_physics_interpolation(); p._was_at = p.position; p.cam_yaw = lerp_angle(p.cam_yaw, seat_yaw(s, i), 0.35); p.look_in(seat_yaw(s, i), -0.50, 1.1, 4.5); _build(a); G.sfx.play("cushion", p.position, -7.0)
	if s.id == "hole" and i < idle.size(): idle[i].visible = false
	if not told: told = true; G.ui.toast("There is no hook on the line, just a crumb of bread. They hold on because they are curious, and then they swim home.", 7.0)
	var h := rumour(s); if h != "": G.ui.toast(h, 5.0)
func _put(a: Angler) -> void: # a boat carries you along
	var sit: bool = a.spot.seats[a.i].get("sit", false); a.p.position = seat(a.spot, a.i) + Vector3.UP * (0.02 if sit else 0.0); a.p.vel = Vector3.ZERO; a.p.yaw = seat_yaw(a.spot, a.i)
func _build(a: Angler) -> void:
	a.kit = Node3D.new(); add_child(a.kit); var c: Color = a.p.paint(); var r := _rod(c, a.spot.rod); a.rod = r[0]; a.joints.assign(r[1]); a.reel = r[2]; a.kit.add_child(a.rod); a.bob = Node3D.new(); a.kit.add_child(a.bob); a.bob.add_child(FishGear.piece("bob")); a.bob.add_child(FishGear.piece("bobcap", FishGear.dyed(c)))
	a.line = FishGear.beads(10, Color(0.93, 0.91, 0.85)); a.kit.add_child(a.line); a.ring = FishGear.piece("ring", FishGear.plain(FishGear.GOLD), false); a.ring.visible = false; a.kit.add_child(a.ring); a.hint = FishGear.beads(5, FishGear.GOLD); a.hint.visible = false; a.kit.add_child(a.hint); a.shade = FishGear.shade(); a.shade.visible = false; a.kit.add_child(a.shade)
	a.f = _rest(a)
## Up and away. Whoever was on the line lets go and swims home.
func rise(p: Player) -> void:
	if not at(p): return
	var a: Angler = of[p]; var back := -G.fwd(p.yaw); lose(p); p.mode = "free"; var q := G.world.push_out(p.position + back * 0.55, 0.27); var y := p.position.y; p.position = G.world.at(q.x, q.z) if absf(G.world.ground(q.x, q.z) - y) < 0.7 else Vector3(a.p.position.x, y, a.p.position.z); p.vel = Vector3.ZERO; p._sqv += 3.0; p.cool = maxf(p.cool, 0.25)
## Gone, whatever happened to them: called to a fight, to bed, or off home. Nothing is left lying about.
func lose(p: Variant) -> void:
	if not of.has(p): return
	var a: Angler = of[p]; of.erase(p); if a.fish: _splash(surface(a.spot) if a.act in ["up", "hold"] else a.f, 0.6)
	_hide(a); a.kit.queue_free(); if a.spot.id == "hole" and a.i < idle.size(): idle[a.i].visible = true
	if is_instance_valid(p) and not G.snap.up(p): p.lens_up = false
func clear() -> void: for p: Variant in of.keys(): lose(p)
func _fine(p: Variant) -> bool:
	if not is_instance_valid(p) or not p in G.players or G.main.state in ["title", "sleep"]: return false
	var a: Angler = of[p]; var sit: bool = a.spot.seats[a.i].get("sit", false); return p.mode == ("sit" if sit else "free") and not p.in_fight and p.plop <= 0.0 and not House.here(p) and not G.naughty.busy(p) and not a.spot.shut and (a.spot.on != null or G.flat(p.position - seat(a.spot, a.i)).length() < 1.0)

# ---------------------------------------------------------------- who is down there
func _hour() -> String: return Fish.hour(G.world.tod)
func _sky() -> String: return G.days.sky_of(G.days.n)
## Who takes the crumb? Somebody you have not met goes first, at the latest after one other. So it is never luck alone.
func pick(s: Dictionary, band: int, p: Player) -> String:
	var l := Fish.about(s.live, _hour(), _sky(), band); if l.is_empty(): l = Fish.about(s.live, _hour(), _sky(), 0)
	if l.is_empty(): l = Fish.living(s.live[0])
	var fresh := l.filter(func(k: String) -> bool: return not seen.has(k)); var due := fresh.filter(func(k: String) -> bool: return int(_wait.get(k, 0)) > 0); var was: String = _last.get(p.peg, ""); var on_way := of.values().map(func(a: Angler) -> String: return a.kind if a.p != p else ""); var k := ""
	due = due.filter(func(x: String) -> bool: return not x in on_way)
	if not due.is_empty(): due.sort_custom(func(x: String, y: String) -> bool: return int(_wait[x]) > int(_wait[y])); k = due[0]
	else:
		var bag: Array = []; for x: String in l: for n in (3 if x in fresh else 1) if x != was or l.size() == 1 else 0: bag.append(x)
		k = bag.pick_random() if not bag.is_empty() else l[0]
	for x: String in fresh: if x != k: _wait[x] = int(_wait.get(x, 0)) + 1
	_last[p.peg] = k; return k
## Mostly middling, now and then a big one.
static func size_of(k: String) -> float: var q: Array = Fish.KINDS[k].cm; var r := randf() * 0.55 + randf() * 0.25 if randf() > 0.15 else randf_range(0.7, 1.0); return lerpf(q[0], q[1], r)
## Somebody here whom nobody has met, and where to look: first whoever is about right now, then later today, then another day.
func rumour(s: Dictionary, n := 0) -> String:
	var l := Fish.KINDS.keys().filter(func(k: String) -> bool: return not seen.has(k) and (Fish.KINDS[k]["in"] as Array).any(func(w: String) -> bool: return w in s.live)); if l.is_empty(): return ""
	var rank := func(k: String) -> int: var q: Dictionary = Fish.KINDS[k]; return 0 if Fish.likes(k, _hour(), _sky()) else (1 if not q.has("sky") or Fish.weather(_sky()) in q.sky else 2)
	var best := 3; for k: String in l: best = mini(best, rank.call(k))
	l = l.filter(func(k: String) -> bool: return rank.call(k) == best); var k: String = l[n % l.size()]; var deep: String = s.bands[Fish.KINDS[k].deep[0]]
	return "%s was here a moment ago, %s." % [Friends._cap(Fish.KINDS[k].who), deep] if best == 0 else Fish.trace(k, s.bands)

# ---------------------------------------------------------------- hands
## Called by Player.control instead of everything else.
func hands(p: Player, _dt: float, mv: Vector2) -> void:
	var a: Angler = of[p]; p.charge = -1.0; p.pack_t = -1.0; p._want_throw = false; p.run = false; p.idle = 0.0; a.on = p.on("throw") or p.on("interact"); a.mv = mv; if p.hit("jump"): rise(p)
## The book, and another try with more line or less. Everything else is the one button.
func offer(p: Player) -> Array:
	if not at(p): var n := near(p); return [] if n.is_empty() or p.mode != "free" else ["interact", "Sit down and fish" if n[0].seats[n[1]].get("sit", false) else "Fish here", take.bind(p, n[0], n[1])]
	var a: Angler = of[p]; var none := Callable()
	match a.act:
		"ready": return ["throw", "Hold to let the line down" if a.spot.down else "Hold to cast", none, "roll", "The fish book", read.bind(p)]
		"aim": return ["throw", "Let go: %s" % a.spot.bands[a.band], none]
		"wait": return ["throw", "Jiggle the line", none, "roll", "Try another depth" if a.spot.down else "Cast again", back.bind(p)] if a.t < a.due - 2.6 else ["throw", "Wait...", none]
		"bite": return ["throw", "Now!", none]
		"reel": return ["throw", "Hold to reel in", none] + (["left" if _screen(a) > 0.0 else "right", "Lean the other way", none] if a.t > 1.0 and absf(a.pull) > 0.35 and a.lean < 0.2 else [])
		"leap": return ["throw", "Let go!" if not a.slack else "Beautiful!", none]
		"hold": return ["throw", "Let it swim", none] + (["photo", "Take a picture", none] if not G.snap.cams.is_empty() else []) if a.t > 0.5 else []
	return []
func read(p: Player) -> void: G.main.hold(p, FishPage.open.bind(G.main.resume))
func back(p: Player) -> void: var a: Angler = of[p]; if a.act == "wait": _to(a, "ready"); G.sfx.play("clink", p.position, -14.0, 1.5); a.f = _rest(a)
## Which way the fish pulls on your own screen: plus is to the right.
func _screen(a: Angler) -> float: return a.pull * cos(wrapf(a.p.cam_yaw - seat_yaw(a.spot, a.i), -PI, PI))

# ---------------------------------------------------------------- step by step
func _to(a: Angler, act: String) -> void: a.act = act; a.t = 0.0; a.press = false
func step(dt: float) -> void:
	for p: Variant in of.keys():
		if not _fine(p): lose(p); continue
		G.turn(p, _step.bind(of[p], dt))
func _step(a: Angler, dt: float) -> void:
	var p := a.p; a.t += dt; a.took += dt; _put(a); p.cozy = minf(p.cozy, 0.9); p.face = p.yaw; a.press = a.on and not a.was; a.was = a.on; var own := not G.snap.up(p); var right := G.fwd(p.yaw).cross(Vector3.UP); var w := surface(a.spot)
	p.look_at_p = a.f if not a.act in ["hold", "leap", "up"] else (a.fish.global_position if a.fish else a.f); a.hush = move_toward(a.hush, 1.0 if a.act == "wait" and a.t > a.due - 1.0 else 0.0, dt * 1.6)
	match a.act:
		"ready":
			if a.press: _to(a, "aim"); a.power = 0.0; a.band = 0; a.side = 0.0
			a.away = a.away + dt if a.mv.length() > 0.5 and not a.on and a.t > 0.3 else 0.0; if a.away > 0.18: rise(p); return
		"aim":
			a.power = minf(1.0, a.power + dt / 1.5); a.side = G.damp(a.side, (Basis(Vector3.UP, p.cam_yaw) * Vector3(a.mv.x, 0, a.mv.y)).dot(right), 6.0, dt); var b := clampi(int(a.power * 3.0), 0, 2)
			if b != a.band: a.band = b; G.sfx.play("clink", p.position, -17.0, 1.3 + 0.2 * b); G.pad.buzz(0.10, 0.0, 0.03, p)
			if not a.on and own: a.from = _tip(a); a.to = _land(a); casts += 1; _to(a, "fly"); p.act_out("tell_open"); G.sfx.play("throw", a.from, -12.0, 1.35)
		"fly":
			var long := 0.42 + a.from.distance_to(a.to) * 0.06; var u := minf(1.0, a.t / long); a.f = a.from.lerp(a.to, u) + Vector3.UP * sin(PI * u) * (0.34 + a.from.distance_to(a.to) * 0.14); if u >= 1.0: _dropped(a)
		"wait":
			if a.press and a.t < a.due - 2.6 and a.jigs < 5: a.jigs += 1; a.due = maxf(a.t + 2.7, a.due - 0.55); _ripple(a.to, 0.22, 0.5); G.sfx.play("clink", a.to, -20.0, 0.9)
			var left := a.due - a.t; var n := (1 if left < 2.0 else 0) + (1 if left < 1.45 else 0); if n > a.nibs: a.nibs = n; _ripple(a.to, 0.30, 0.8); G.pad.buzz(0.18, 0.0, 0.05, p); G.sfx.play("clink", a.to, -15.0, 0.62 + 0.08 * n)
			if left < 1.0: G.sfx._dip_t = maxf(G.sfx._dip_t, 0.2)
			if left <= 0.0 and own: _to(a, "bite"); _splash(a.to, 0.45); G.sfx.play("gold", a.to, -3.0, 0.75); G.pad.buzz(0.25, 0.85, 0.30, p); p._sqv -= 2.0
		"bite": # holding the button all along is as good as pressing it
			if int(a.t * 2.5) != int((a.t - dt) * 2.5): _ripple(a.to, 0.34, 0.9); G.pad.buzz(0.10, 0.35, 0.09, p)
			if own and (a.press or a.on and a.t > 0.30): _to(a, "reel"); a.d = 1.0; a.leap = 0; a.art = 0; a.pull = 0.0; a.pull_to = 1.0 if randf() < 0.5 else -1.0; a.pull_t = 1.4; a.helped = 0.0; G.sfx.ui("caught", -6.0, 1.1); G.pad.buzz(0.4, 0.5, 0.12, p); p._sqv += 2.5; _woof(p)
			elif a.t > WINDOW[mini(a.miss, 2)]: a.miss += 1; _to(a, "wait"); a.due = randf_range(3.0, 4.0); a.nibs = 0; a.jigs = 9; G.ui.toast(["It had a taste. It's still there.", "It had another taste. It likes the bread."][mini(a.miss, 2) - 1], 2.2, true)
		"reel": _reel(a, dt, right, w)
		"leap":
			var long := 1.5; var u := a.t / long; if u > 0.12 and u < 0.90 and not a.on and not a.slack: a.slack = true; a.art += 1; G.sfx.ui("gold", -2.0, 1.1); G.sfx.ui("shimmer", -8.0, 1.2); G.pad.buzz(0.35, 0.1, 0.10, p); if a.fish: G.fx.sparkle(a.fish.global_position, 16)
			if u >= 1.0: _splash(a.f, 1.0); G.sfx.play("scoop", a.f, -2.0, 0.8); G.pad.buzz(0.15, 0.6, 0.16, p); _bare(a); _to(a, "reel")
		"up": if a.t > 0.95: _to(a, "hold"); _met(a)
		"hold":
			if a.press and own and a.t > 0.6 or a.t > 30.0 and own: _to(a, "free"); a.from = a.fish.global_position; a.to = w + (a.to - w).limit_length(float(a.spot.room) * 0.5); G.sfx.play("throw", a.from, -12.0, 1.2); _hide(a); p.look_in(p.yaw, -0.50, 1.2, 4.5)
		"free":
			if a.t > 0.62 and a.fish and a.fish.visible: a.fish.visible = false; a.fish.air = false; _splash(a.to, 0.9); G.sfx.play("scoop", a.to, -3.0, 0.9); p.wave = 1.4; a.f = a.to; a.gone = Vector3(a.to.x, 0, a.to.z) + right * (1.0 if randf() < 0.5 else -1.0) * 3.0 + G.fwd(p.yaw) * 2.4
			if a.t > 2.0: _bare(a); _to(a, "ready"); if a.new: var h := rumour(a.spot, int(seen.size())); if h != "" and G.ui.quiet(): G.ui.toast(h, 5.0)
	if not posing(p): a.turn.x = NAN
	a.on = false; a.mv = Vector2.ZERO
## Biscuit has an opinion about this.
func _woof(p: Player) -> void: if G.dog and G.dog.position.distance_to(p.position) < 7.0 and not House.here(G.dog): G.sfx.play("bark", G.dog.position, -9.0)
## Reeling in. Holding the button always gets there, in a quarter of a minute; the stick against the pull halves it. Let go, and it rests, and swims off a little.
func _reel(a: Angler, dt: float, right: Vector3, w: Vector3) -> void:
	var p := a.p; a.late = 0.28 if a.on else maxf(0.0, a.late - dt); a.pull_t -= dt; if a.pull_t < 0.0: a.pull_t = randf_range(1.5, 2.6); a.pull_to = -signf(a.pull_to) * randf_range(0.65, 1.0) if randf() < 0.72 else a.pull_to * 0.9
	a.pull = move_toward(a.pull, a.pull_to, dt * 2.6); var stick := (Basis(Vector3.UP, p.cam_yaw) * Vector3(a.mv.x, 0, a.mv.y)).dot(right); a.lean = clampf(-stick * signf(a.pull_to), -1.0, 1.0); if a.lean > 0.3: a.helped += dt
	var k := (1.0 + 1.25 * maxf(0.0, a.lean) - 0.25 * maxf(0.0, -a.lean)) / 13.2; a.d = clampf(a.d - dt * k, 0.0, 1.0) if a.late > 0.0 else minf(1.0, a.d + dt * 0.03); a.strain = G.damp(a.strain, (0.75 + 0.25 * absf(a.pull)) if a.late > 0.0 else 0.25, 6.0, dt)
	a.f = a.to.lerp(w + (a.to - w) * 0.35 if a.spot.down else seat(a.spot, a.i) * Vector3(1, 0, 1) + G.fwd(p.yaw) * float(a.spot.near) * 0.55 + Vector3.UP * w.y, 1.0 - a.d) + right * a.pull * (0.20 if a.spot.down else 0.9) * (0.4 + 0.6 * a.d); a.f.y = w.y
	var q := G.flat(a.f - w); if q.length() > float(a.spot.room) + 0.12 and a.spot.down: q = q.limit_length(float(a.spot.room) + 0.12); a.f = Vector3(w.x + q.x, w.y, w.z + q.z)
	var was := a.crank; a.crank += dt * (9.0 + 7.0 * maxf(0.0, a.lean)) * (1.0 if a.late > 0.0 else -0.25); if int(a.crank / 1.3) != int(was / 1.3) and a.late > 0.0: G.sfx.play("clink", p.position, -21.0, 1.9 + 0.2 * a.lean)
	if int(a.t * 3.0) != int((a.t - dt) * 3.0): _ripple(a.f, 0.34, 0.6); if randf() < 0.6: _splash(a.f, 0.22); G.pad.buzz(0.10 + 0.10 * absf(a.pull), 0.14, 0.08, p)
	if a.leap < LEAPS.size() and a.d < LEAPS[a.leap] and a.t > 0.5: a.leap += 1; a.slack = false; _dress(a); a.fish.air = true; a.from = a.f; _to(a, "leap"); _splash(a.f, 1.0); G.sfx.play("scoop", a.f, -1.0, 1.15); G.sfx.play("throw", a.f, -8.0, 0.8); G.pad.buzz(0.5, 0.3, 0.14, p); return
	if a.d <= 0.0: _dress(a); a.from = a.f; _splash(a.f, 0.9); G.sfx.play("scoop", a.f, -2.0, 1.0); a.side_ = _roomier(a); _to(a, "up")

func _dropped(a: Angler) -> void:
	a.f = a.to; _ripple(a.to, 0.45, 1.0); _splash(a.to, 0.3); G.sfx.play("scoop", a.to, -9.0, 1.7); _to(a, "wait"); a.kind = pick(a.spot, a.band, a.p); a.cm = size_of(a.kind); FishBuild.soon(a.kind); a.due = randf_range(4.6, 7.2); a.nibs = 0; a.jigs = 0; a.miss = 0; a.gone = a.to + Vector3(randf_range(-1.0, 1.0), 0, randf_range(-1.0, 1.0)).normalized() * 4.6
func _dress(a: Angler) -> void: _bare(a); a.fish = FishBuild.body(a.kind, a.cm); a.kit.add_child(a.fish)
func _bare(a: Angler) -> void: if a.fish: a.fish.queue_free(); a.fish = null
func _land(a: Angler) -> Vector3:
	var w := surface(a.spot); var at_ := seat(a.spot, a.i); var f := G.fwd(seat_yaw(a.spot, a.i)); var r := f.cross(Vector3.UP); var o: Vector3
	if a.spot.down: o = w - f * 0.12 + r * clampf(a.side, -1.0, 1.0) * 0.18
	else: o = at_ + f.rotated(Vector3.UP, -clampf(a.side, -1.0, 1.0) * 0.55) * lerpf(a.spot.near, a.spot.far, a.power); o.y = w.y; o = w + G.flat(o - w).limit_length(a.spot.room)
	return o
## The camera looks at you from the side where nobody sits.
func _roomier(a: Angler) -> float:
	var best := 1.0; var least := INF; for s: float in [1.0, -1.0]:
		var at_ := _portrait(a, s, 1.0).origin; var c := 0.0; for k: Kid in G.kids: if k != a.p: c += maxf(0.0, 1.6 - k.position.distance_to(at_))
		if a.p._cam_hit(at_): c += 3.0
		if c < least - 0.01: least = c; best = s
	return best

# ---------------------------------------------------------------- somebody new
func _met(a: Angler) -> void:
	var p := a.p; var k := a.kind; a.new = not seen.has(k); if a.new: seen[k] = {"by": p.kname, "day": G.days.n, "n": 0, "cm": 0.0, "cm_by": p.kname, "art": 0}
	var q: Dictionary = seen[k]; a.big = not a.new and a.cm > float(q.cm); q.n = int(q.n) + 1; if a.cm > float(q.cm): q.cm = snappedf(a.cm, 0.1); q.cm_by = p.kname
	q.art = maxi(int(q.art), a.art); _wait.erase(k); p.cheer = 0.0; p.giggle = 0.0
	G.days.about("fish", k, 1.0, p)
	for l: Dictionary in [G.days.log, G.days.mine(p)] if G.main.state == "play" else []:
		if a.cm > float(l.get("fish_cm", 0.0)): l.fish_cm = snappedf(a.cm, 0.1); l.fish_top = k
		if a.new: l.fish_new = l.get("fish_new", []) + [k]
	G.main.task("fish"); G.sfx.ui("win" if a.new else "done", -6.0, 1.0 if a.new else 1.1); G.pad.buzz(0.3, 0.3, 0.2, p); if a.new or a.art == 2: G.fx.sparkle(p.position + Vector3.UP * 0.9 + G.fwd(p.yaw) * 0.3, 18)
	for n: Npc in G.main.npcs: if n.mode == "free" and not n.in_fight and n.position.distance_to(p.position) < 9.0: n.cheer = 1.6
	for w: String in Fish.KINDS[k]["in"]: if w in a.spot.live and not w in full and Fish.living(w).all(func(x: String) -> bool: return seen.has(x)): full.append(w); G.ui.banner("%s has no strangers left" % Fish.WATER[w], "All %d of them have looked at you, and you at them." % Fish.living(w).size(), 7.0); G.goods.pay("goodday")
	_tell(a); G.main.save_game()
## The card at the bottom edge: who that is.
func _tell(a: Angler) -> void:
	var tray := _tray(a.p); _hide(a); a.card = FishPage.card(a.kind, a.cm, a.art, a.new, a.big, tray.size.y < 420.0); tray.card = tray.put(a.card)
func _tray(p: Player) -> Tray: return G.split.panes[p.seat].tray if G.split.on and p.seat < G.split.panes.size() else G.ui.tray

func _hide(a: Angler) -> void:
	if not is_instance_valid(a.card): a.card = null; return
	var t := a.card.get_parent() as Tray; if t and t.card == a.card: t.card = null
	a.card.queue_free(); a.card = null

# ---------------------------------------------------------------- pictures of it
## Everybody with a fish in the air or in their mittens, for Snap.everybody. Whoever takes their own picture is in it, too.
func subjects(but: Player) -> Array:
	var o := []; for a: Angler in of.values():
		if a.fish and a.fish.visible and a.act in ["leap", "up", "hold"]: o.append(["fish", Fish.a(a.kind), a.fish.global_position, maxf(0.20, a.fish.long * 0.62), a.fish])
		if a.p == but and posing(but): o.append(["player", but.kname if but.kname != "You" else "you", but.position + Vector3.UP * 0.62, 0.8, but])
	return o
## With both hands full of fish the camera stands on the ice in front of you, and takes the picture by itself.
func posing(p: Player) -> bool: return of.has(p) and of[p].act == "hold" and G.snap.up(p)
func stand(p: Player) -> Transform3D:
	var a: Angler = of[p]; if is_nan(a.turn.x): a.turn = Vector2(p.cam_yaw, p.cam_pitch)
	var half := tan(deg_to_rad(Gear.fov(G.snap.of[p].cam)) * 0.5); var t := _portrait(a, a.side_, clampf(0.66 / half, 1.3, 4.2) / 2.0, 0.66); var turn := Vector2(wrapf(p.cam_yaw - a.turn.x, -PI, PI), p.cam_pitch - a.turn.y).limit_length(1.2) * 0.3
	return Transform3D(Basis(Vector3.UP, turn.x) * t.basis * Basis(Vector3.RIGHT, turn.y), t.origin)
func _portrait(a: Angler, s: float, k: float, look := 0.50) -> Transform3D:
	var base := seat(a.spot, a.i); var at_ := base + Basis(Vector3.UP, a.p.yaw + s * 0.40) * Vector3(0, 0, -2.0 * k) + Vector3.UP * (0.92 + 0.14 * k); var high := 0.0 if a.spot.seats[a.i].get("sit", false) else 0.30
	return Transform3D(Basis(), at_ + Vector3.UP * high).looking_at(base + Vector3.UP * (look + high))

## Your eyes: over your shoulder at the float, closer while you hold your breath, and then from the front. Called last by Player._camera.
func shoot(p: Player, dt: float) -> void:
	var a: Angler = of.get(p); if a == null: return
	var calm: bool = G.cfg.calm; a.cam = 1.0 if calm else move_toward(a.cam, 1.0, dt / 0.9); a.face = move_toward(a.face, 1.0 if a.act == "hold" or a.act == "up" and a.t > 0.25 or a.act == "free" and a.t < 0.15 else 0.0, dt * (99.0 if calm else 1.5)); var h := smoothstep(0.0, 1.0, a.hush)
	var sit: bool = a.spot.seats[a.i].get("sit", false); var b := Basis(Vector3.UP, p.cam_yaw) * Basis(Vector3.RIGHT, p.cam_pitch); var foc := p.shown() + Vector3.UP * (1.06 if sit else 1.42) + b.x * 0.46; var far := (2.15 if a.spot.down else 2.7) - 0.35 * h; var r := far
	for n in range(1, 9): var q := foc + b.z * far * n / 8.0; if G.world.ground(q.x, q.z) + 0.2 > q.y or p._cam_hit(q): r = maxf(0.6, far * (n - 1) / 8.0); break
	var t := Transform3D(b, foc + b.z * r); var fov := 56.0 - 7.0 * h; var e := smoothstep(0.0, 1.0, a.face); if e > 0.0: t = t.interpolate_with(_portrait(a, a.side_, 1.0), e); fov = lerpf(fov, 42.0, e)
	var k := smoothstep(0.0, 1.0, a.cam); p.cam.global_transform = p.cam.global_transform.interpolate_with(t, k); p.cam.fov = lerpf(p.cam.fov, fov, k)

# ---------------------------------------------------------------- what you see
func _tip(a: Angler) -> Vector3: return (a.joints[3].global_position if a.joints[3].is_inside_tree() else a.p.position + Vector3.UP)
func _rest(a: Angler) -> Vector3: return _tip(a) + Vector3.DOWN * 0.30
static func _mitt(n: Node3D) -> Vector3: return n.get_global_transform_interpolated() * Vector3(0, -0.335, -0.01)
func _process(dt: float) -> void:
	_t += dt; var far := G.eye_far(HOLE); if not _lamp.is_empty() and frozen and far < 40.0: _lamp.e = float(_lamp.had) * (1.0 + 0.05 * sin(_t * 9.0) + 0.04 * sin(_t * 14.3 + 1.0))
	place.visible = frozen and far < 90.0
	for p: Variant in of.keys(): if is_instance_valid(p) and p in G.players: _show(of[p], dt)
	_ripples(dt)
func _show(a: Angler, dt: float) -> void:
	var p := a.p; if not a.rod.is_inside_tree(): return
	var w := surface(a.spot); var grip := _mitt(p.arm_r); var down := a.act in ["up", "hold", "free"]; var bits := 1 << (10 + p.seat); var to := a.to if a.act == "wait" else a.f
	# both arms, each frame: see Kid._animate
	p.lens_up = not (a.act == "free" and a.t > 0.5 and a.t < 1.9) and not (G.snap.up(p) and a.act != "hold"); var go := sin(a.crank) if a.act == "reel" else 0.0; var go2 := cos(a.crank) if a.act == "reel" else 0.0; if G.snap.up(p) and a.act != "hold": p.lens_up = true
	elif a.act == "hold" or a.act == "up" or a.act == "free": var wide := lerpf(0.34, -0.30, smoothstep(0.25, 1.0, Fish.metres(a.cm))); var lift := 1.62 + 0.05 * sin(a.t * 5.0); p.lens_arms = [lift, wide, 0.0]
	else: var up := a.aim.y; p.lens_arms = [1.10 + 0.16 * go + up * 0.35, 0.55 + 0.12 * go2, 0.0, 0.92 + up * 0.55, -0.10, 0.0]
	if posing(p) and CamBuild._held.has(p): CamBuild.hold(p, "", false); p.lens_up = true
	# the rod: where it points, and how it bends
	var flat := G.flat(to - grip); var yaw := G.yaw_of(flat) if flat.length() > 0.15 else p.yaw; var pitch := 0.42
	match a.act:
		"aim": pitch = lerpf(0.42, 1.05, a.power)
		"fly": pitch = 0.10
		"wait": pitch = 0.34 + (0.10 if a.jigs > 0 and a.press else 0.0) + 0.012 * sin(_t * 1.7)
		"bite": pitch = 0.16
		"reel": pitch = 0.62 + 0.10 * a.strain + 0.03 * go; yaw -= a.lean * signf(a.pull_to) * -0.25
		"leap": pitch = 0.30 if a.slack else 0.72
	a.aim = Vector2(lerp_angle(a.aim.x, wrapf(yaw - p.yaw, -0.9, 0.9), 1.0 - exp(-9.0 * dt)), G.damp(a.aim.y, pitch, 14.0 if a.act == "fly" else 8.0, dt)); var b := Basis(Vector3.UP, p.yaw + a.aim.x) * Basis(Vector3.RIGHT, a.aim.y); var at_ := grip
	if down: var side := seat(a.spot, a.i) + Basis(Vector3.UP, p.yaw) * Vector3(0.42, 0.03, -0.05); b = Basis(Vector3.UP, p.yaw + 0.35); at_ = side if a.act != "up" else grip.lerp(side, smoothstep(0.0, 0.5, a.t))
	a.rod.global_transform = a.rod.global_transform.interpolate_with(Transform3D(b, at_), 1.0 - exp(-30.0 * dt)) if a.took > 0.1 else Transform3D(b, at_)
	var k := 0.0; match a.act:
		"bite": k = 0.16 + 0.10 * sin(a.t * 22.0)
		"reel": k = 0.24 * a.strain + 0.03 * sin(a.t * 9.0)
		"leap": k = 0.05 if a.slack else 0.20
		"wait": k = 0.02 + (0.06 * maxf(0.0, sin((a.due - a.t) * 11.0)) if a.nibs > 0 and a.due - a.t > 1.0 else 0.0)
		"fly": k = -0.10 * (1.0 - minf(1.0, a.t * 4.0))
	a.bend = a.bend.lerp(Vector2(k, a.pull * 0.10 if a.act == "reel" else 0.0), 1.0 - exp(-12.0 * dt)); for i in 3: a.joints[i].rotation = Vector3(-a.bend.x * (0.5 + i * 0.5), -a.bend.y * (0.5 + i * 0.5), 0)
	a.reel.rotation.x = -a.crank
	# the float
	var tip := _tip(a); var y := w.y; a.bob.visible = not a.act in ["reel", "leap", "up", "hold", "free"]
	match a.act:
		"ready", "aim": a.f = a.f.lerp(tip + Vector3(sin(_t * 2.1) * 0.02, -0.30, cos(_t * 1.7) * 0.02), 1.0 - exp(-10.0 * dt)); a.bob.rotation = Vector3.ZERO
		"fly": a.bob.rotation.x += dt * 9.0
		"wait":
			var left := a.due - a.t; var dip := 0.0; if left > 1.0 and left < 2.0: dip = 0.035 * maxf(0.0, sin((2.0 - left) * 11.4)) * smoothstep(1.0, 1.15, left)
			var still := 1.0 - a.hush; a.f = a.to + Vector3(sin(_t * 0.9) * 0.012 * still, 0.006 + sin(_t * 2.3) * 0.007 * still - dip, cos(_t * 0.7) * 0.012 * still); a.bob.rotation = Vector3(sin(_t * 1.9) * 0.10, 0, cos(_t * 1.5) * 0.10) * still; a.f.y = a.f.y - (w.y - y)
		"bite": a.f = a.to + Vector3(sin(a.t * 9.0) * 0.03, -0.11 + 0.03 * sin(a.t * 13.0), 0)
	if not a.act in ["reel", "leap"]: a.bob.global_position = a.f
	_ring(a, w, bits); _shade(a, dt, w); _fish(a, dt, w)
	# and the line from one to the other
	var end := a.f; var sag := 0.0; a.line.visible = a.act != "hold" and a.act != "free"
	match a.act:
		"ready", "aim": sag = 0.0
		"fly": sag = -0.10
		"wait": sag = 0.05 + 0.03 * tip.distance_to(a.f); end = a.f + Vector3.UP * 0.07
		"bite", "reel": end.y = w.y
		"leap", "up": if a.fish: end = a.fish.global_position + a.fish.global_basis.z * -0.38 * a.fish.long; sag = 0.16 if a.slack else 0.02
	var n := a.line.multimesh.instance_count; var wide := clampf(p.cam.global_position.distance_to(end) * 0.0016, 0.0035, 0.02) if not G.split.on else 0.005; for i in n:
		var u0 := float(i) / n; var u1 := float(i + 1) / n; var q0 := tip.lerp(end, u0) + Vector3.DOWN * sag * 4.0 * u0 * (1.0 - u0); var q1 := tip.lerp(end, u1) + Vector3.DOWN * sag * 4.0 * u1 * (1.0 - u1); var l := q0.distance_to(q1); var dir := (q1 - q0) / maxf(l, 0.0001)
		a.line.multimesh.set_instance_transform(i, Transform3D(Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT) * Basis.from_scale(Vector3(wide, wide, l + 0.002)), (q0 + q1) * 0.5) if l > 0.0005 else Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), q0))
	if a.act != "hold": return
	if not is_instance_valid(a.card) or a.card.get_parent() != _tray(p): _tell(a)      # somebody came or went, and the views were dealt out anew
	a.card.visible = not G.snap.up(p) and Desk.of(p) == null and not G.main.photo
## Gold: now. Round the float when it goes under, and round the fish when it leaps. Only the one it is for sees it.
func _ring(a: Angler, w: Vector3, bits: int) -> void:
	a.ring.layers = bits; a.hint.layers = bits; a.ring.visible = a.act == "bite" or a.act == "leap" and not a.slack and a.fish != null and a.t > 0.12 and a.t < 1.35
	if a.act == "bite": a.ring.global_transform = Transform3D(Basis.from_scale(Vector3.ONE * (0.92 + 0.14 * sin(a.t * 10.0))), Vector3(a.to.x, w.y + 0.11 if a.spot.down else w.y + 0.03, a.to.z))
	elif a.ring.visible: a.ring.global_transform = Transform3D(a.p.cam.global_basis.orthonormalized() * Basis(Vector3.RIGHT, PI / 2) * Basis.from_scale(Vector3.ONE * (0.75 + a.fish.long * 1.5 + 0.10 * sin(a.t * 12.0))), a.fish.global_position)
	# a small arrow on the water: lean this way. Bright when you do
	a.hint.visible = a.act == "reel" and absf(a.pull) > 0.3 and (a.helped < 12.0 or a.lean > 0.2); if not a.hint.visible: return
	(a.hint.material_override as StandardMaterial3D).albedo_color = FishGear.GOLD; var s := -signf(a.pull_to); var r := G.fwd(a.p.yaw).cross(Vector3.UP) * s; var f := G.fwd(a.p.yaw); var o := Vector3(a.f.x, w.y + (0.13 if a.spot.down else 0.06), a.f.z) + r * (0.24 + 0.05 * sin(a.t * 8.0)); var big := 0.030 if a.lean < 0.2 else 0.044
	for i in 5: var v: Array = [[0.0, -0.10], [0.05, -0.05], [0.10, 0.0], [0.05, 0.05], [0.0, 0.10]][i]; a.hint.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * big), o + r * float(v[0]) + f * float(v[1])))
## A dark shape under the ice comes closer, circles once, and then you lose sight of it. That is when to hold your breath.
func _shade(a: Angler, dt: float, w: Vector3) -> void:
	var m: StandardMaterial3D = a.shade.get_meta("mat"); var was := a.shade.position; var to := was; var ink := 0.0; var left := a.due - a.t; var c := a.to
	match a.act:
		"wait": var u := clampf((a.due - 1.0 - a.t) / 3.2, 0.0, 1.0); var ang := atan2(a.gone.z - c.z, a.gone.x - c.x) + u * 2.6 + 0.6; var r := lerpf(0.20, 4.6, u * u); to = c + Vector3(cos(ang) * r, 0, sin(ang) * r); ink = 0.52 * smoothstep(1.0, 0.75, u) * smoothstep(0.55, 1.15, left)
		"bite": to = c + Vector3(sin(a.t * 3.0), 0, cos(a.t * 3.0)) * 0.10; ink = 0.35
		"reel": to = a.f + Vector3(sin(_t * 5.0), 0, cos(_t * 4.0)) * 0.05; ink = 0.55 * (1.0 - 0.6 * a.d)
		"free": if a.t > 0.62: var u := (a.t - 0.62) / 1.38; to = c.lerp(Vector3(a.gone.x, c.y, a.gone.z), u * u); ink = 0.5 * (1.0 - u)
	m.albedo_color.a = move_toward(m.albedo_color.a, ink, dt * 2.0); a.shade.visible = m.albedo_color.a > 0.01; if not a.shade.visible: a.shade.position = to; return
	var go := G.flat(to - was); to.y = w.y + 0.008 if not a.spot.down or G.flat(to - w).length() < HOLE_R else w.y + 0.096; a.shade.position = to; var size := Fish.metres(a.cm) * 1.5 + 0.1; if go.length() > 0.0005: a.shade.rotation.y = G.damp_ang(a.shade.rotation.y, G.yaw_of(go), 9.0, dt)
	a.shade.scale = Vector3(size * 0.9, 1, size); (a.shade.get_node("tail") as Node3D).rotation.y = sin(_t * 9.0) * 0.45
## The one you see: leaping, swinging over, in your mittens, and home again.
func _fish(a: Angler, dt: float, w: Vector3) -> void:
	if a.fish == null: return
	var p := a.p; var r := G.fwd(p.yaw).cross(Vector3.UP); var l := _mitt(p.arm_l); var m := _mitt(p.arm_r); var mid := (l + m) * 0.5 + G.fwd(p.yaw) * 0.07 + Vector3.UP * (0.035 + a.fish.long * 0.05); var held := Transform3D(Basis.looking_at(r.rotated(G.fwd(p.yaw), 0.10), Vector3.UP), mid)
	match a.act:
		"leap":
			var u := clampf(a.t / 1.5, 0.0, 1.0); var high := 0.62 + a.fish.long * 0.45; var s := signf(a.pull_to); var at_ := a.from + r * s * (u - 0.5) * 0.36 + Vector3.UP * (4.0 * high * u * (1.0 - u) - 0.10); var v := r * s * 0.5 + Vector3.UP * (4.0 * high * (1.0 - 2.0 * u)) * 0.55; a.fish.global_transform = Transform3D(Basis.looking_at(v.normalized(), Vector3.UP if absf(v.normalized().y) < 0.97 else -r * s), at_); a.fish.wag(dt, 1.5, 20.0, 0.5 * sin(u * 9.0))
			if randf() < dt * 26.0: G.fx.emit(Fx.CLUMP, at_ + Fx.rnd(0.10), Fx.rnd(0.4) + Vector3.UP * 0.3, 0.5, 0.028, 7.0, 0.4, 0.0, DROP)
		"up":
			var u := smoothstep(0.0, 1.0, a.t / 0.85); var at_ := (a.from + Vector3.DOWN * 0.1).lerp(held.origin, u) + Vector3.UP * sin(PI * u) * 0.35; var b := Basis.looking_at(Vector3.UP, G.fwd(p.yaw)).slerp(held.basis, smoothstep(0.35, 1.0, u)); a.fish.global_transform = Transform3D(b, at_); a.fish.wag(dt, 1.1, 17.0)
			if randf() < dt * 20.0: G.fx.emit(Fx.CLUMP, at_ + Fx.rnd(0.08), Fx.rnd(0.2), 0.5, 0.025, 7.0, 0.4, 0.0, DROP)
		"hold":
			var lively := 0.25 + 0.95 * maxf(0.0, sin(a.t * 1.7 - 0.4)) * (1.0 if a.t < 9.0 else 0.5); a.fish.wag(dt, lively, 13.0); held.origin.y += 0.012 * lively * sin(a.t * 26.0); a.fish.global_transform = held; if randf() < dt * 2.5: G.fx.emit(Fx.CLUMP, mid + Fx.rnd(0.12), Vector3.ZERO, 0.5, 0.022, 7.0, 0.2, 0.0, DROP)
		"free":
			var u := clampf(a.t / 0.62, 0.0, 1.0); var at_ := a.from.lerp(a.to + Vector3.DOWN * 0.1, u) + Vector3.UP * 1.3 * u * (1.0 - u); var v := (a.to - a.from) + Vector3.UP * 1.3 * (1.0 - 2.0 * u); a.fish.air = true; a.fish.global_transform = Transform3D(Basis.looking_at(v.normalized(), Vector3.UP if absf(v.normalized().y) < 0.97 else r), at_); a.fish.wag(dt, 1.4, 20.0)

# ---------------------------------------------------------------- water
func _splash(at_: Vector3, k: float) -> void:
	if G.eye_far(at_) > 40.0: return
	for i in int(22 * k) + 2: var v := Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * 0.9 * k; v.y = randf_range(1.2, 2.9) * (0.45 + 0.55 * k); G.fx.emit(Fx.CLUMP, at_ + Fx.rnd(0.07), v, randf_range(0.4, 0.75), randf_range(0.022, 0.050), 8.5, 0.5, 0.0, DROP)
	for i in int(5 * k): G.fx.emit(Fx.POWDER, at_ + Fx.rnd(0.1), Vector3(0, 0.7 * k, 0) + Fx.rnd(0.3), 0.6, 0.16 * k + 0.06, 0.8, 1.5, 0.25, Color(0.86, 0.95, 1.0, 0.5))
	_ripple(at_, 0.30 + 0.35 * k, 0.6 + 0.4 * k)
func _ripple(at_: Vector3, wide: float, k: float) -> void: _rip.append([at_, wide, k, 0.0]); if _rip.size() > 24: _rip.pop_front()
func _ripples(dt: float) -> void:
	var n := 0; var mm := _rings.multimesh; for q: Array in _rip: q[3] += dt / 1.15
	_rip = _rip.filter(func(q: Array) -> bool: return q[3] < 1.0); for q: Array in _rip: mm.set_instance_transform(n, Transform3D(Basis.from_scale(Vector3(q[1], 1.0, q[1])), Vector3(q[0].x, _level(q[0]) + 0.006 + n * 0.0004, q[0].z))); mm.set_instance_custom_data(n, Color(q[3], q[2], floorf(float(q[1]) * 2.0 / 0.028), 0.0)); n += 1
	mm.visible_instance_count = n
func _level(at_: Vector3) -> float:
	for a: Angler in of.values(): if G.flat(a.f - at_).length() < 1.5: return surface(a.spot).y
	return at_.y

# ---------------------------------------------------------------- remembering
## One line for the diary, about what really came up that day.
static func page(log: Dictionary) -> String:
	var all := 0; for k: String in log.fish: all += roundi(log.fish[k])
	var top: String = log.get("fish_top", ""); var cm: float = log.get("fish_cm", 0.0); var l: Array = (log.get("fish_new", []) as Array).filter(func(k: String) -> bool: return Fish.KINDS.has(k)); var us: bool = log.get("us", false)
	var s := "Held up %s, %s long, and let it swim home." % [Fish.a(top), Fish.long(cm)] if all < 2 else "%s up %s fish and let every one of them swim home. The biggest was %s, %s." % ["We held" if us else "Held", Friends._count(all), Fish.a(top), Fish.long(cm)]
	if l.size() > 1 or l.size() == 1 and all > 1: s += " Met %s for the first time." % (Fish.a(l[0]) if l.size() == 1 else ("%s and %s" % [Fish.a(l[0]), Fish.a(l[1])] if l.size() == 2 else "%s of them" % Friends._count(l.size())))
	return s
func dump() -> Dictionary: return {"seen": seen, "casts": casts, "told": told, "full": full, "wait": _wait}
func restore(d: Dictionary) -> void:
	clear(); seen = {}; var s: Dictionary = d.get("seen", {}); for k: String in s:
		var q: Dictionary = s[k]; seen[k] = q.merged({"by": "You", "day": 1, "n": 1, "cm": 0.0, "cm_by": "You", "art": 0}); seen[k].art = clampi(int(seen[k].art), 0, 2)
	casts = int(d.get("casts", 0)); told = bool(d.get("told", false)); full = (d.get("full", []) as Array).duplicate(); _wait = (d.get("wait", {}) as Dictionary).duplicate(); _last = {}
