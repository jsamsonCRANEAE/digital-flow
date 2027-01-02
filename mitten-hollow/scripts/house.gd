class_name House
extends Node3D
## Your home from the inside: where you can walk, sit and lie down, what you can do there, and the light through the day. What it looks like is in house_build.gd.
## Everybody comes and goes on their own. While one of you is in the kitchen, another may be out on the pond: it is all one world, and the house is a place in it.

const O := Vector3(-54.0, -2.0, 50.5); const X := HouseBuild.X; const Z := HouseBuild.Z; const LOFT := HouseBuild.LOFT; const EDGE := HouseBuild.EDGE
const CARVE := AABB(Vector3(-61.25, -2.0, 44.75), Vector3(14.5, 6.75, 11.5))      # the hole in the hill, for the light grid
const INDOORS := 1 << 8         # the layer the falling snow is on; nobody in here sees it
## What stands in the way: from x to x, from z to z, how high.
const SOLID := [[-7.2, -3.28, -5.7, 3.9, 2.55], [-3.46, -3.34, -5.7, 0.2, 3.5], [-3.46, -3.34, 1.4, 3.95, 3.5], [-4.34, -3.24, 0.18, 1.42, 9.0], [-5.03, -1.5, 3.82, 3.96, 3.5],
	[-3.4, -2.80, -5.45, -4.28, 2.2], [-3.4, -2.86, -4.2, -0.7, 2.4], [-3.4, -2.36, -0.4, 2.0, 0.6], [-3.4, -2.84, 2.2, 3.75, 1.9], [0.70, 1.92, -4.32, -0.68, 1.0], [-1.42, -0.48, -3.15, -1.85, 0.42], [-1.10, -0.15, 1.24, 2.26, 1.1], [-2.02, -1.48, 2.68, 3.22, 0.35],
	[-2.62, 1.42, -5.6, -4.92, 0.46], [1.84, 2.16, -0.10, 0.20, 1.8], [1.60, 2.95, -5.5, -4.05, 2.2], [3.0, 7.2, -5.6, -4.74, 0.95], [6.18, 7.2, -4.8, 0.12, 0.98], [6.12, 7.2, -0.92, 0.14, 1.9], [3.78, 4.92, -2.32, -1.18, 0.78],
	[5.24, 5.70, -1.98, -1.52, 0.45], [3.00, 3.46, -1.98, -1.52, 0.45], [4.12, 4.58, -0.86, -0.40, 0.45], [4.12, 4.58, -3.10, -2.64, 0.45], [-1.10, 1.05, 5.08, 5.7, 1.9], [4.9, 6.6, 5.0, 5.7, 0.4], [5.80, 6.52, 1.0, 1.70, 0.2], [5.80, 6.52, 2.6, 3.30, 0.2],
	[-7.0, -4.64, -5.15, -3.25, LOFT + 0.5], [-7.0, -4.64, -2.55, -0.65, LOFT + 0.5], [-7.0, -6.42, -3.14, -2.66, LOFT + 0.5], [-6.40, -5.45, 2.25, 3.15, LOFT + 0.35], [-7.0, -6.6, 1.45, 2.15, LOFT + 1.2]]
## Where you can sit or lie: what it is called, the place, which way you look (or where your feet point), sitting or lying, and which piece it belongs to.
const SEATS := [["couch", Vector3(1.12, 0.02, -3.63), Vector3.LEFT, "sit", 0], ["couch", Vector3(1.12, 0.02, -2.88), Vector3.LEFT, "sit", 0], ["couch", Vector3(1.12, 0.02, -2.12), Vector3.LEFT, "sit", 0], ["couch", Vector3(1.12, 0.02, -1.36), Vector3.LEFT, "sit", 0], ["couch", Vector3(1.08, 0.30, -2.50), Vector3.BACK, "rest", 0],
	["armchair", Vector3(-0.78, 0.02, 1.75), Vector3.LEFT, "sit", 1], ["window seat", Vector3(-1.90, 0.02, -5.12), Vector3.BACK, "sit", 2], ["window seat", Vector3(-0.60, 0.02, -5.12), Vector3.BACK, "sit", 2], ["window seat", Vector3(0.70, 0.02, -5.12), Vector3.BACK, "sit", 2],
	["table", Vector3(5.42, 0.02, -1.75), Vector3.LEFT, "sit", 3], ["table", Vector3(3.28, 0.02, -1.75), Vector3.RIGHT, "sit", 3], ["table", Vector3(4.35, 0.02, -0.68), Vector3.FORWARD, "sit", 3], ["table", Vector3(4.35, 0.02, -2.82), Vector3.BACK, "sit", 3], ["pouf", Vector3(-1.75, -0.08, 2.95), Vector3(-0.6, 0, -1), "sit", 4], ["beanbag", Vector3(-5.80, LOFT, 2.70), Vector3.RIGHT, "sit", 5],
	["bed", Vector3(-5.75, LOFT + 0.40, -4.64), Vector3.RIGHT, "rest", 6], ["bed", Vector3(-5.75, LOFT + 0.40, -3.76), Vector3.RIGHT, "rest", 6], ["bed", Vector3(-5.75, LOFT + 0.40, -2.04), Vector3.RIGHT, "rest", 7], ["bed", Vector3(-5.75, LOFT + 0.40, -1.16), Vector3.RIGHT, "rest", 7]]
const MOODS := [["Bright", 1.0, 1.0], ["Cozy", 0.55, 1.1], ["Only the fire", 0.0, 1.35]]

var been := false; var mood := 0; var slept := false
var wall: Gallery; var tv: Telly; var _veil := {}; var _lamps := {}; var _near := {}; var _t := 0.0; var _steam := 0.0; var _crackle := 0.0; var _far := 420.0; var _log := 0.0

# ---------------------------------------------------------------- where is what
static func has(x: float, z: float) -> bool: return x < -46.9 and z > 44.9 and x > -61.1 and z < 56.1 or Carriage.has(x, z) or Grocery.has(x, z)      # the train is a room in a hill as well, and so is the grocer's
## 0 out of doors, 1 at home, 2 on the train, 3 in The Full Basket. Two who are in the same room can see each other.
static func where(x: float, z: float) -> int: return 0 if not has(x, z) else (3 if z < 0.0 else (1 if x < 0.0 else 2))
static func room(k: Node3D) -> int: return where(k.position.x, k.position.z)
static func here(k: Node3D) -> bool: return has(k.position.x, k.position.z)
static func floor_at(x: float, z: float) -> float:
	if z < 0.0: return Grocery.O.y
	if x > 0.0: return Carriage.floor_at(x, z)
	var a := x - O.x; var b := z - O.z; if b <= 3.9: return O.y + (LOFT if a < EDGE + 0.06 else 0.0)
	return O.y + LOFT * clampf((-1.4 - a) / 3.6, 0.0, 1.0)      # the stairs
static func push_out(p: Vector3, r: float) -> Vector3:
	if p.z < 0.0: return Grocery.push_out(p, r)
	if p.x > 0.0: return Carriage.push_out(p, r)
	var q := p - O
	for turn in 2:
		for s: Array in SOLID:
			if q.y >= s[4] - 0.08 or s[4] > LOFT + 0.05 and s[4] < 3.4 and q.y < LOFT - 0.6: continue      # above it, or below what stands in the loft
			var c := Vector2(clampf(q.x, s[0], s[1]), clampf(q.z, s[2], s[3])); var d := Vector2(q.x, q.z) - c; var l := d.length()
			if l >= r: continue
			if l > 0.001: d = c + d / l * r; q.x = d.x; q.z = d.y
			else: # right inside: out by the shortest way
				var w := [q.x - s[0], s[1] - q.x, q.z - s[2], s[3] - q.z]; var i := w.find(w.min()); if i == 0: q.x = s[0] - r
				elif i == 1: q.x = s[1] + r
				elif i == 2: q.z = s[2] - r
				else: q.z = s[3] + r
		q.x = clampf(q.x, -X + r + 0.04, X - r - 0.04); q.z = clampf(q.z, -Z + r + 0.04, Z - r - 0.10)
	return q + O
## Room for the camera here?
static func clear(p: Vector3) -> bool:
	if p.z < 0.0: return Grocery.clear(p)
	if p.x > 0.0: return Carriage.clear(p)
	var q := p - O; if absf(q.x) > X - 0.22 or absf(q.z) > Z - 0.22 or q.y > HouseBuild.roof(q.z) - 0.32: return false
	for s: Array in [SOLID[3], SOLID[15], SOLID[18]]: if q.x > s[0] - 0.15 and q.x < s[1] + 0.15 and q.z > s[2] - 0.15 and q.z < s[3] + 0.15 and q.y < s[4] + 0.1: return false
	return q.y > floor_at(p.x, p.z) - O.y + 0.22

# ---------------------------------------------------------------- put together
static func build(w: World) -> void: HouseBuild.build(w, O)
static func light_up(w: World) -> void: # called before the light grid is laid out
	for q: Array in [["fire", Vector3(-2.75, 0.75, 0.80), Color("ff8a3a"), 1.5, 9.0], ["lamp", Vector3(2.0, 1.55, 0.05), Color("ffc07a"), 0.0, 8.0], ["table", Vector3(4.35, 1.95, -1.75), Color("ffcb8a"), 0.0, 8.0], ["loft", Vector3(-6.5, LOFT + 0.95, -2.9), Color("ffb56a"), 0.0, 8.0], ["tv", Vector3(-3.0, 1.5, -2.5), Color.WHITE, 0.0, 7.5],
		["sky", Vector3(-0.6, 2.1, -4.9), Color.WHITE, 0.0, 11.0], ["sky2", Vector3(5.4, 2.0, 2.2), Color.WHITE, 0.0, 9.0], ["tree", Vector3(2.35, 1.3, -4.2), Color("ffd0a0"), 0.0, 4.5]]:
		var o := {"p": O + q[1], "col": q[2], "e": q[3], "r": q[4], "own": true, "id": q[0]}; w.lamps.append(o)
func _ready() -> void:
	position = O; process_mode = Node.PROCESS_MODE_PAUSABLE; for o: Dictionary in G.world.lamps: if o.has("id"): _lamps[o.id] = o
	for q: Array in HouseBuild.WINDOWS: # what you see outside: the evening, some pines, and snow coming down
		var m := MeshInstance3D.new(); var u := QuadMesh.new(); u.size = Vector2(q[1] * 2.0 + 0.1, q[2] * 2.0 + 0.1); m.mesh = u; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m); m.position = q[0] - q[3] * 0.16; m.basis = Basis.looking_at(-q[3]) ; var s := ShaderMaterial.new(); s.shader = preload("res://shaders/window.gdshader"); s.set_shader_parameter("noise_tex", G.noise_tex); m.material_override = s
	for k in 4: # the fire
		var f := MeshInstance3D.new(); var u := QuadMesh.new(); u.size = Vector2(0.62, 0.78) * [1.0, 0.75, 0.6, 0.8][k]; u.center_offset = Vector3(0, u.size.y / 2, 0); f.mesh = u; f.position = Vector3([-3.05, -2.98, -3.02, -3.06][k], 0.28, 0.80 + [0.0, 0.17, -0.2, -0.05][k]); var m := ShaderMaterial.new(); m.shader = preload("res://shaders/flame.gdshader"); m.set_shader_parameter("noise_tex", G.noise_tex); m.set_shader_parameter("seed", 0.5 + k * 0.31); f.material_override = m; f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(f)
	wall = Gallery.new(); add_child(wall); tv = Telly.new(); add_child(tv); tv.position = Vector3(-3.232, 1.5, -2.5); tv.rotation.y = PI / 2

# ---------------------------------------------------------------- in and out
## A moment of dark, only in your own part of the screen, and you are on the other side of the door.
func go(p: Player, into: bool) -> void:
	if _veil.has(p) or p.in_fight or p.mode != "free": return
	if p.mode == "roll": G.builds.set_down(p)
	var r := ColorRect.new(); r.color = Color(UI.INK, 0.0); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; G.ui.root.add_child(r); _veil[p] = [r, 0.0, into]; p.let_go(); p.charge = -1.0; p.pack_t = -1.0; G.sfx.play("door", p.position, -4.0)
## Dark for a moment, and something has happened meanwhile.
func veil(p: Player, what: Callable) -> void:
	if _veil.has(p): return
	var r := ColorRect.new(); r.color = Color(UI.INK, 0.0); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; G.ui.root.add_child(r); _veil[p] = [r, 0.0, what]; p.let_go()
func _through(p: Player, into: bool) -> void:
	p.mode = "free"; p.vel = Vector3.ZERO; p.vy = 0.0; p.grounded = true; p.crouch = false
	if into: p.position = O + Vector3(3.4 + [0.0, -0.7, 0.7, 0.0][p.seat], 0, 3.7 + [0.0, 0.3, 0.3, 0.7][p.seat]); p.yaw = 0.35; p.cam_pitch = -0.22
	else: var q := G.world.push_out(G.days.step_out() + Basis(Vector3.UP, G.days.out_yaw()) * Vector3([0.0, 1.0, -1.0, 2.0][p.seat], 0, 0), 0.27); p.position = G.world.at(q.x, q.z); p.yaw = G.days.out_yaw(); p.cam_pitch = -0.12
	if not G.dog.home and House.here(G.dog) != into and G.dog.mode != "sleigh" and (G.dog.pal == p or not into and not G.players.any(func(o: Player) -> bool: return o != p and here(o))): var q := G.world.push_out(p.position + Basis(Vector3.UP, p.yaw) * Vector3(-0.8, 0, 0.2), 0.22); G.dog.position = G.world.at(q.x, q.z); G.dog.mode = "follow"; G.dog.vel = Vector3.ZERO; G.dog.reset_physics_interpolation()
	G.pets.follow(p, into); p.cam_yaw = p.yaw; p._focus = Vector3.ZERO; p.reset_physics_interpolation(); p._was_at = p.position
	if into and not been: been = true; G.days.note("Went inside and hung my coat on the third peg. Nobody was in a hurry."); G.main.save_game()
func forget(p: Player) -> void: if _veil.has(p): _veil[p][0].queue_free(); _veil.erase(p)
func _process(dt: float) -> void:
	_t += dt; for p: Player in _veil.keys():
		var v: Array = _veil[p]; var was: float = v[1]; v[1] += dt; if was < 0.28 and v[1] >= 0.28: G.turn(p, v[2] if v[2] is Callable else _through.bind(p, v[2]))
		var r: ColorRect = v[0]; r.color.a = smoothstep(0.0, 0.26, v[1]) * smoothstep(0.85, 0.42, v[1]); var a: Control = G.split.panes[p.seat] if G.split.on and p.seat < G.split.panes.size() else G.ui.root; r.position = a.position if a != G.ui.root else Vector2.ZERO; r.size = a.size; if v[1] > 0.85: forget(p)
	for p in G.players:
		if room(p) == 1 and p.mode in ["sit", "rest"] and G.main.state == "play": var was: float = G.days.mine(p).get("indoors", 0.0); G.days.tally("indoors", dt, p); if was < 8.0 and was + dt >= 8.0: G.turn(p, G.main.task.bind("nest"))
	var inside := G.players.filter(func(p: Player) -> bool: return room(p) == 1); visible = not inside.is_empty() or G.main.state != "play"
	for p in G.players: # nobody in here looks further than the walls
		var on := here(p); if _near.get(p, false) != on: _near[p] = on; if on: _far = maxf(_far, p.cam.far)
		if on: p.cam.far = 34.0
		elif p.cam.far < 100.0: p.cam.far = _far
		p.cam.set_cull_mask_value(9, not on)
	for p: Variant in _near.keys(): if not is_instance_valid(p) or not p in G.players: _near.erase(p)
	_shine(dt); if inside.is_empty(): return
	_steam -= dt; if _steam < 0.0: _steam = 0.5; G.fx.emit(Fx.SMOKE, O + Vector3(6.39, 1.20, -5.10), Vector3(-0.08, 0.35, 0), 1.5, 0.05, -0.03, 0.6, 0.10, Color(1, 1, 1, 0.30))
	_crackle -= dt; if _crackle < 0.0: _crackle = randf_range(0.25, 1.1); G.fx.emit(Fx.SPARK, O + Vector3(-2.95, 0.5, randf_range(0.5, 1.1)), Vector3(randf_range(0.0, 0.25), randf_range(0.5, 1.1), 0), 0.9, 0.05, 0.1, 0.5, 0.0, Color("ffb35c"))
	_log = maxf(0.0, _log - dt)
## The sky through the windows, the lamps, the fire and the television, each with its share.
func _shine(_dt: float) -> void:
	var n := G.world.night; var k: Array = MOODS[mood]; var on: float = k[1] * lerpf(0.65, 1.0, smoothstep(0.1, 0.6, n)); var up := G.world.sky_up; var low := G.world.sky_low; var sky := low.lerp(up, 0.4); var l := maxf(0.02, sky.get_luminance())
	_lamps.sky.col = sky.lightened(0.25); _lamps.sky.e = lerpf(2.6, 0.45, n); _lamps.sky2.col = _lamps.sky.col; _lamps.sky2.e = _lamps.sky.e * 0.75
	_lamps.lamp.e = 1.9 * on; _lamps.table.e = 2.1 * on; _lamps.loft.e = 1.7 * maxf(on, 0.18); _lamps.tree.e = 0.45 * k[2]; _lamps.fire.e = (1.8 + 0.6 * n) * k[2] * (1.0 + 0.10 * sin(_t * 11.0) + 0.07 * sin(_t * 17.3 + 1.0)) * (1.35 if _log > 0.0 else 1.0)
	var warm: Color = Color(1.0, 0.70, 0.42) * (0.10 + 0.26 * on) + Color(1.0, 0.45, 0.2) * 0.07 * k[2]; var day_: Color = Color(0.92, 0.95, 1.0).lerp(sky / l, 0.35) * lerpf(0.62, 0.05, smoothstep(0.0, 0.75, n)); Rays.put("g_home", Vector4(warm.r + day_.r, warm.g + day_.g, warm.b + day_.b, 1.0))
	_lamps.tv.col = tv.glow; _lamps.tv.e = tv.power * 1.5
	G.rays.tone(G.rays.pane_id, sky * (0.9 / l) * lerpf(1.0, 0.16, n), 0.75); G.rays.tone(G.rays.tv_id, tv.glow, 0.9 * tv.power)

# ---------------------------------------------------------------- things to do
func _free(i: int, but: Player) -> bool:
	var s: Array = SEATS[i]; for o in G.players:
		if o == but or o.mode not in ["sit", "rest"] or not here(o): continue
		var d := o.position - O - (s[1] as Vector3); if d.length() < 0.42: return false
		if s[4] == 0 and absf(d.x) < 0.8 and absf(d.z) < 1.7 and absf(d.y) < 0.6 and (s[3] == "rest" or o.mode == "rest"): return false      # somebody lies on the couch, or sits where you would lie
	return true
static func at_tv(p: Player) -> bool: var q := p.position - O; return q.x > 0.6 and q.x < 1.6 and q.z < -0.8 and q.z > -4.2 and q.y < 1.0
func _seat(p: Player, kind: String) -> int:
	var best := -1; var far := 1.15; var q := p.position - O
	for i in SEATS.size():
		var s: Array = SEATS[i]; if s[3] != kind or absf(q.y - (s[1] as Vector3).y) > 0.9: continue
		var d := Vector2(q.x - s[1].x, q.z - s[1].z).length() * (0.72 if s[0] in ["bed", "couch"] else 1.0); if d < far and _free(i, p): far = d; best = i
	return best
func use(p: Player, i: int) -> void:
	var s: Array = SEATS[i]; var at_: Vector3 = O + s[1]; G.sfx.play("cushion", at_, -6.0, randf_range(0.92, 1.08)); p.crouch = false; p.idle = 0.0
	if s[3] == "sit": p.sit_at(at_, s[2]); p.cam_yaw = p.yaw + 0.0; p.look_in(p.yaw + (0.45 if s[4] != 0 else 0.0), -0.20, 0.8, 4.0)
	else: p.mode = "rest"; p.vel = Vector3.ZERO; p.position = at_; p.yaw = G.yaw_of(s[2]); p.cozy = 0.0; p.charge = -1.0; p.look_in(p.yaw + 0.5, -0.45, 1.2, 3.0)
	p._sqv -= 2.0
## On your feet again, beside whatever it was.
func rise(p: Player) -> void:
	if room(p) == 2: G.line.cab.rise(p); return
	if room(p) == 3: G.grocery.rise(p); return
	var q := p.position - O; var best := q; var far := INF; var y := LOFT if q.y > LOFT - 0.3 else 0.0
	for i in 16: for l: float in [0.7, 1.0, 1.35]:
		var a := O + Vector3(q.x + cos(i * TAU / 16) * l, y, q.z + sin(i * TAU / 16) * l); if absf(floor_at(a.x, a.z) - O.y - y) > 0.05: continue
		var b := push_out(a, 0.27); var d := G.flat(b - a).length() * 4.0 + G.flat(b - p.position).length() + (0.0 if G.flat(b - p.position).normalized().dot(G.fwd(p.yaw)) > 0.5 else 0.25); if d < far: far = d; best = b - O
	p.mode = "free"; p.position = Vector3(best.x + O.x, floor_at(best.x + O.x, best.z + O.z), best.z + O.z); p.vel = Vector3.ZERO; p.grounded = true; p.vy = 0.0; p._sqv += 3.0; p.reset_physics_interpolation(); p._was_at = p.position
func cocoa(p: Player) -> void: p.mug = 90.0; p.warm = 90.0; p.pack_t = -1.0; G.sfx.ui("pickup", -8.0, 0.8); G.sfx.play("sip", p.position, -8.0); G.ui.toast("Your own cocoa, out of your own pot.", 3.0)
func cookie(p: Player) -> void:
	p.act_out("reach_l" if Moves.kid.has("reach_l") else "point"); p.cheer = 0.9; p.warm = maxf(p.warm, 30.0); G.sfx.play("crunch", p.position, -4.0); for i in 6: G.fx.emit(Fx.CLUMP, p.position + Vector3(0, 0.95, 0) + G.fwd(p.yaw) * 0.25, Fx.rnd(0.6) + Vector3.UP * 0.6, 0.7, 0.025, 5.0, 0.6, 0.0, Color("b9793f"))
	G.ui.toast(["Oat and raisin. Bram's recipe.", "Still warm in the middle.", "One more doesn't count.", "Cinnamon. Somebody loves you."].pick_random(), 2.5)
func stoke(p: Player) -> void:
	_log = 40.0; G.sfx.play("hiss", O + Vector3(-3, 0.5, 0.8), -10.0, 0.7); G.sfx.play("clink", O + Vector3(-3, 0.5, 0.8), -8.0, 0.5); for i in 26: G.fx.emit(Fx.SPARK, O + Vector3(-2.95, 0.5, 0.8) + Fx.rnd(0.25), Vector3(randf_range(0.0, 0.6), randf_range(0.8, 2.2), randf_range(-0.3, 0.3)), 1.2, 0.07, 0.4, 0.5, 0.0, Color("ffb35c"))
	p.warm = maxf(p.warm, 60.0)
func dim() -> void: mood = (mood + 1) % MOODS.size(); G.sfx.ui("click", -4.0, 0.9); G.ui.toast(MOODS[mood][0] + ".", 1.6, true); G.main.save_cfg()
const SPOTS := [["door", Vector3(3.4, 0, 4.9), 1.25], ["dim", Vector3(2.5, 0, 4.9), 0.85], ["cocoa", Vector3(5.85, 0, -3.0), 1.05], ["drawer", Vector3(5.85, 0, -1.35), 0.75], ["cookie", Vector3(3.45, 0, -4.35), 0.85], ["log", Vector3(-2.05, 0, 0.85), 0.95], ["tv", Vector3(-2.45, 0, -2.5), 1.1], ["wall", Vector3(-0.1, 0, 4.35), 1.0]]
## What the two buttons do where you stand.
func offer(p: Player) -> Array:
	if room(p) == 2: return G.line.cab.offer(p)
	if room(p) == 3: return G.grocery.offer(p)
	if G.cook.up(p): return G.cook.offer(p)
	var eat: Array = G.feast.offer(p); if not eat.is_empty(): return eat
	if p.mode in ["sit", "rest"]:
		if p.cozy < 0.6: return []
		var up := ["jump", "Get up" if p.mode == "rest" else "Stand up", p.stand_up]; var q := p.position - O
		if p.mode == "rest" and q.y > LOFT: return ["interact", "Sleep until morning", func() -> void: slept = true; G.main.hold(p, G.ui.show_bed.bind(G.main.resume))] + up
		if q.x > 0.4 and q.x < 1.9 and q.z < -0.6 and q.z > -4.4 and q.y < 1.0: return tv.offer(p) + up
		return up
	if p.mode != "free": return []
	var pets: Array = G.pets.offer(p); if not pets.is_empty() and G.pets.close(p) < 0.62: return pets
	if G.cat.can_pet() and G.cat.position.distance_to(p.position) < 1.0: return ["interact", G.cat.ask(), G.cat.do_pet] + (G.pets.other(G.cat, p) if G.cat.trust > 1 else [])
	if G.dog.position.distance_to(p.position) < 0.9 and G.dog.pet <= 0.0: return ["interact", "Pet Biscuit", G.dog.do_pet] + G.pets.other(G.dog, p)
	var at_ := p.position - O; var what := ""; var far := 9.0; for s: Array in SPOTS: var d: float = (at_ - (s[1] as Vector3)).length(); if d < s[2] and d / s[2] < far: far = d / s[2]; what = s[0]
	var i := _seat(p, "sit"); var j := _seat(p, "rest"); var o := []
	match what:
		"door": return ["interact", "Go outside", go.bind(p, false)]
		"dim": o = ["interact", "The lamps", dim]
		"cocoa": # both plates are for cooking, and the kettle is beside them
			var c := ["Go on cooking" if G.cook.jobs.has("home") and G.cook.jobs.home.open() else "Cook something", G.main.hold.bind(p, CookPage.open.bind("home"))]; o = ["interact", "Pour a cocoa", cocoa.bind(p), "roll"] + c if p.mug <= 0.0 else ["interact"] + c
		"drawer": o = G.cook.drawer(p)
		"cookie": o = ["interact", "Take a cookie", cookie.bind(p)]
		"log": o = ["interact", "Put a log on", stoke.bind(p)] if _log <= 0.0 else []
		"tv": o = tv.offer(p)
		"wall": o = wall.offer(p)
	if not o.is_empty(): return o
	if i >= 0: o = ["interact", {"couch": "Sit on the couch", "armchair": "Sit by the fire", "window seat": "Sit in the window", "table": "Sit at the table", "pouf": "Sit down", "beanbag": "Sink into the beanbag"}[SEATS[i][0]], use.bind(p, i)]; if j >= 0: o += ["roll", "Lie down", use.bind(p, j)]
	elif j >= 0: o = ["interact", "Lie down", use.bind(p, j)]
	return o if not o.is_empty() else pets

# ---------------------------------------------------------------- night and morning
## Whoever went to sleep up here wakes up here, and so does everybody else: it is one house.
func morning() -> void:
	for p: Variant in _veil.keys(): forget(p)
	if not slept: return
	slept = false; var beds := range(SEATS.size()).filter(func(i: int) -> bool: return SEATS[i][0] == "bed"); for i in G.players.size(): use(G.players[i], beds[i]); G.players[i].reset_physics_interpolation(); G.players[i]._focus = Vector3.ZERO; G.players[i].cam_pitch = -0.45; G.players[i].cam_yaw = G.players[i].yaw + 0.5
func dump() -> Dictionary: return {"been": been, "mood": mood}
func restore(d: Dictionary) -> void: been = d.get("been", false); mood = clampi(int(d.get("mood", 0)), 0, MOODS.size() - 1); slept = false
