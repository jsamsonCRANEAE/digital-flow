class_name Carriage
extends Node3D
## The railway carriage from the inside: where you can walk and sit, what you can do, the light through its windows, and Punch, who looks after all of it.
## Like your home it is a room inside a hill (house.gd); the way outside goes by on its window panes (shaders/ride.gdshader). What it looks like is in carriage_build.gd.

const O := Vector3(53.5, 0.0, 54.25); const CARVE := AABB(Vector3(43.25, -2.0, 50.75), Vector3(17.5, 6.75, 7.0))      # where it is, and the hole in the hill for the light grid
const X := CarriageBuild.X; const Z := CarriageBuild.Z; const END := CarriageBuild.END; const LAYER := 16
var line: Line; var punch: Conductor; var gaze := {}; var _mats: Array[ShaderMaterial] = []; var _shell: MeshInstance3D; var _panes: Array[MeshInstance3D] = []; var _lamps := {}; var _hung: Array = []; var _slide: Node3D; var _dot: MeshInstance3D; var _hand: Array = []; var _all: Array[Node3D] = []
var _t := 0.0; var _steam := 0.0; var _crackle := 0.0; var _joint := 0.0; var _log := 0.0; var _folk := 0.0; var _tilt := 0.0; var seats: Array = []; var _build := 0; var _ready_lamps := false

# ---------------------------------------------------------------- where is what
static func has(x: float, z: float) -> bool: return z > 50.8 and z < 57.7 and x > 43.3 and x < 60.7
static func here(k: Node3D) -> bool: return has(k.position.x, k.position.z)
static func floor_at(_x: float, _z: float) -> float: return O.y
## What stands in the way: from x to x, from z to z, how high.
static func solid() -> Array:
	var o := [[-6.66, -6.46, -1.95, -0.50, 3.0], [-6.66, -6.46, 0.50, 1.95, 3.0], [-1.18, -0.38, -1.32, -0.54, 1.06], [0.38, 1.18, -1.32, -0.54, 1.06], [2.66, 4.92, 1.14, 1.9, 1.0], [5.20, 6.5, 1.02, 1.9, 1.1]]
	for q: Array in CarriageBuild.BENCH: o.append([q[0] - 0.30, q[0] + 0.30, minf(q[1] * 0.68, q[1] * 1.9), maxf(q[1] * 0.68, q[1] * 1.9), 1.34])
	for q: Array in CarriageBuild.TABLES: o.append([q[0] - 0.46, q[0] + 0.46, minf(q[1] * 0.92, q[1] * 1.9), maxf(q[1] * 0.92, q[1] * 1.9), 0.78])
	return o
static var _solid: Array = []
static func push_out(p: Vector3, r: float) -> Vector3:
	if _solid.is_empty(): _solid = solid()
	var q := p - O
	for turn in 2:
		for s: Array in _solid:
			if q.y >= s[4] - 0.08: continue
			var c := Vector2(clampf(q.x, s[0], s[1]), clampf(q.z, s[2], s[3])); var d := Vector2(q.x, q.z) - c; var l := d.length()
			if l >= r: continue
			if l > 0.001: d = c + d / l * r; q.x = d.x; q.z = d.y
			else: # right inside: out towards the middle
				q.z = s[2] - r if s[2] > 0.0 else s[3] + r
		q.x = clampf(q.x, END + r + 0.06, X - r - 0.10); var w := Z if q.x > -6.56 else 1.42; q.z = clampf(q.z, -w + r + 0.04, w - r - 0.04)
	return q + O
## Room for the camera here? In the room, in the doorway, or out in the open at the end.
static func clear(p: Vector3) -> bool:
	var q := p - O; if q.y < 0.2: return false
	if q.x > -6.38: return q.x < X - 0.20 and absf(q.z) < Z - 0.17 and q.y < CarriageBuild.roof(q.z) - 0.24 and not (q.x > 5.66 and q.z > 1.2)
	if q.x > -6.74: return absf(q.z) < 0.40 and q.y < 1.96
	return q.x > -10.0 and absf(q.z) < 3.2 and q.y < 4.2 and not (q.x > END - 0.3 and absf(q.z) < 1.65 and q.y > 2.10 and q.y < 2.85)

## How far back the camera goes, and how high it looks over you: closer than at home, so that the window fills the picture.
static func view(mode: String) -> Vector2: return {"sit": Vector2(2.35, 1.16), "rest": Vector2(2.6, 0.62)}.get(mode, Vector2(3.3, 1.24))

# ---------------------------------------------------------------- put together
## Its lamps, before the light grid is laid out. The two on the walls are the sky in the windows.
static func plan(w: World) -> void:
	for q: Array in [["cab0", Vector3(-4.2, 1.95, 0), Color("ffc68a"), 1.5, 6.5], ["cab1", Vector3(0.0, 1.95, 0), Color("ffc68a"), 1.5, 6.5], ["cab2", Vector3(4.2, 1.95, 0), Color("ffc68a"), 1.5, 6.5], ["cabfire", Vector3(5.45, 0.55, 1.36), Color("ff8a3a"), 0.9, 4.5], ["cabsea", Vector3(-2.0, 1.6, -1.55), Color.WHITE, 1.6, 8.0], ["cabland", Vector3(2.0, 1.6, 1.55), Color.WHITE, 1.2, 8.0], ["cabend", Vector3(-7.4, 2.0, 0), Color("ffc07a"), 1.1, 5.5]]:
		w.lamps.append({"p": O + q[1], "col": q[2], "e": q[3], "r": q[4], "own": true, "id": q[0]})
func _init(l: Line) -> void:
	line = l
	for q: Array in CarriageBuild.BENCH: for z: float in [0.99, 1.56]: seats.append([Vector3(q[0] + q[2] * 0.03, 0.02, q[1] * z), Vector3(q[2], 0, 0), "sit", "Sit by the window", Vector3(0, 0, q[1])])
	for x: float in [-0.78, 0.78]: seats.append([Vector3(x, 0.02, -1.01), Vector3.FORWARD, "sit", "Sit and look out", Vector3.FORWARD])
	for x: float in [3.13, 3.83, 4.53]: seats.append([Vector3(x, 0.02, 1.42), Vector3.FORWARD, "sit", "Sit down", Vector3.FORWARD])
	seats.append([Vector3(3.84, 0.30, 1.42), Vector3.RIGHT, "rest", "Lie down", Vector3.FORWARD])
func _ready() -> void:
	position = O; process_mode = Node.PROCESS_MODE_PAUSABLE; process_priority = 20; for o: Dictionary in G.world.lamps: if o.has("id"): _lamps[o.id] = o
	var sh: Shader = preload("res://shaders/ride.gdshader"); for i in 2: var s := ShaderMaterial.new(); s.shader = sh; s.set_shader_parameter("noise_tex", G.noise_tex); s.set_shader_parameter("room", O); s.set_shader_parameter("glass", 1.0 - i); _mats.append(s)
	for s: float in [-1.0, 1.0]: for c: float in CarriageBuild.AT: var m := MeshInstance3D.new(); var u := QuadMesh.new(); u.size = Vector2(CarriageBuild.WIDE * 2.0 + 0.04, CarriageBuild.TALL * 2.0 + 0.04); m.mesh = u; m.position = Vector3(c, CarriageBuild.MID, s * (Z + 0.10)); m.rotation.y = PI if s > 0.0 else 0.0; m.material_override = _mats[0]; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m); _panes.append(m)
	_shell = MeshInstance3D.new(); var b := BoxMesh.new(); b.size = Vector3(7.0, 6.5, 6.8); b.flip_faces = true; _shell.mesh = b; _shell.position = Vector3(-6.68 - 3.5 + 0.06, 1.3, 0); _shell.material_override = _mats[1]; _shell.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(_shell)
	var w := G.world; var bake := w.baked.has("cab_shell") or OS.get_cmdline_user_args().has("--bake")
	for q: Array in CarriageBuild.parts(): # baked with the hollow if it has been, or else made now, on a spare core
		if bake: var mk: MK = q[1].call(); mk.tight = true; _all.append(w.part(q[0], mk, Transform3D(Basis(), O), q[2], q[3])); w.standing = w.standing.filter(func(s: Array) -> bool: return s[0] != _all.back()); continue
		_build += 1; var m: MeshInstance3D = Line.soon(func() -> MeshInstance3D: var mk: MK = q[1].call(); mk.tight = true; return mk.cubes(q[2], G.soft_mat, false), func() -> void: _build -= 1); add_child(m); _all.append(m)
	for x: float in CarriageBuild.LAMPS: var n := Node3D.new(); n.position = Vector3(x, CarriageBuild.RIDGE - 0.10, 0); add_child(n); n.add_child(Line.soon(func() -> MeshInstance3D: return CarriageBuild.lamp().cubes(0.04, G.soft_mat, false))); _hung.append(n)
	_slide = Line.soon(func() -> MeshInstance3D: return CarriageBuild.slide().cubes(0.04, G.soft_mat, false)); _slide.position = Vector3(-X - 0.18, 0, 0); add_child(_slide)
	_dot = Line.soon(func() -> MeshInstance3D: return MK.new().of(MK.GLASS).ball(Vector3.ZERO, Vector3.ONE * 0.03, Color("ffd36b"), 8, 1.8).cubes(0.02, G.soft_mat, false)); add_child(_dot)
	punch = Conductor.new(); add_child(punch); Line.soon(punch.be_.bind("punch")); punch.position = HOME; punch.yaw = PI / 2
	visible = false
const HOME := Vector3(5.75, 0, -0.35)      # where Punch stands when nobody needs it
func whole() -> bool: return _build == 0

# ---------------------------------------------------------------- the light, the swaying, and the picture in the windows
func _process(dt: float) -> void:
	_t += dt; var on := line.aboard(); var open_ := not on.is_empty() or G.main.state == "boot"
	if visible != open_:
		visible = open_; for n in _all: if n.get_parent() != self: n.visible = open_
	for p: Variant in gaze.keys(): if not is_instance_valid(p) or not p in on or (p as Player).mode != "sit": gaze.erase(p)
	if not open_: return
	var snow_ := G.season.cover(Station.AT.x, Station.AT.z); var step_ := 1.0 / Engine.physics_ticks_per_second; var along := line.along + line.v * step_ * (Engine.get_physics_interpolation_fraction() - 1.0) if line.act == "go" else line.along; var dark := line.darkness(along); var fast := clampf(absf(line.v) / Line.TOP, 0.0, 1.0)
	_tilt = G.damp(_tilt, sin(along * 0.021) * 0.05 * fast, 1.2, dt); var calm: bool = G.cfg.calm
	for s in _mats: s.set_shader_parameter("white", [1.0, 0.45, 0.0, 0.0][G.season.now]); s.set_shader_parameter("along", along); s.set_shader_parameter("smear", 0.0 if calm else minf(0.45, absf(line.v) * dt) * [0.0, 0.8, 1.2][clampi(G.cfg.blur, 0, 2)]); s.set_shader_parameter("white", snow_); s.set_shader_parameter("flakes", clampf(G.world.air.flakes, 0.0, 1.0) if G.season.now == Season.WINTER else 0.0); 1.0) * snow_); s.set_shader_parameter("steam", fast * 0.75 + 0.10); s.set_shader_parameter("sway", 0.0 if calm else (0.010 * sin(_t * 6.1) + 0.006 * sin(_t * 9.7)) * fast)
	for i in _hung.size(): (_hung[i] as Node3D).rotation = Vector3((_tilt + 0.035 * sin(_t * 2.4 + i)) * fast + 0.008 * sin(_t * 1.1 + i), 0, clampf(-line.push * 0.06, -0.12, 0.12) + 0.02 * sin(_t * 3.1 + i * 2.0) * fast)
	_dot.position = Vector3(X - 0.10, 2.45, lerpf(-0.44, 0.44, Line.folded(along) / Line.SEA)); var near := on.any(func(p: Player) -> bool: var q := p.position - O; return absf(q.x + 6.55) < 1.05 and absf(q.z) < 0.8); var was := _slide.position.z; _slide.position.z = move_toward(was, 0.96 if near else 0.0, dt * 2.6)
	if was == 0.0 and near: G.sfx.play("door", O + Vector3(-6.5, 1.0, 0), -12.0, 1.2)
	_shine(along, dark); _folk -= dt; if _folk < 0.0: _folk = 0.12; _wavers(along)
	_steam -= dt; if _steam < 0.0: _steam = 0.6; G.fx.emit(Fx.SMOKE, O + Vector3(5.55, 1.05, 1.28), Vector3(-0.05, 0.30, 0), 1.4, 0.04, -0.03, 0.6, 0.09, Color(1, 1, 1, 0.28))
	_crackle -= dt; if _crackle < 0.0: _crackle = randf_range(0.5, 1.6); G.fx.emit(Fx.SPARK, O + Vector3(5.52, 0.42, 1.38), Vector3(-0.25, 0.25, 0), 0.5, 0.03, 0.2, 0.6, 0.0, Color("ffb35c"))
	_log = maxf(0.0, _log - dt); _joint += absf(line.v) * dt # two beats where one rail ends and the next begins
	if _joint > 18.3: _joint = fmod(_joint, 18.3); if absf(line.v) > 0.8: _beat()
	for p in on:
		p.cam.far = 30.0; if p.mode == "sit" and p.lap == 0: p.idle = minf(p.idle, 4.9)      # the picture is outside; the camera need not go round for it
		var c := p.cam.global_position - O; if c.x > -6.5: c = Vector3(minf(c.x, X - 0.14), minf(c.y, roof_(c.z)), clampf(c.z, -Z + 0.12, Z - 0.12)); p.cam.global_position = O + c      # with your back to the wall the camera stays in the room
	for p: Player in gaze: _lean(p, dt)
static func roof_(z: float) -> float: return CarriageBuild.roof(clampf(z, -Z, Z)) - 0.15
func _beat() -> void:
	line.noise("train_clack", O + Vector3(2.0, -0.4, 0), -15.0, 0.85); var s := get_tree().create_timer(0.11, false); await s.timeout
	if is_inside_tree() and visible: line.noise("train_clack", O + Vector3(-1.0, -0.4, 0), -17.0, 0.78)
## Day and night come in at the windows, and in a tunnel there are only the lamps.
func _shine(along: float, dark: float) -> void:
	var w := G.world; var n := w.night; var sky := w.sky_low.lerp(w.sky_up, 0.4); var l := maxf(0.02, sky.get_luminance()); var day_ := lerpf(0.66, 0.06, smoothstep(0.0, 0.75, n)) * (1.0 - dark); var lit := lerpf(0.55, 1.0, maxf(smoothstep(0.1, 0.6, n), dark))
	var pass_ := 0.5 + 0.5 * cos(TAU * along / Line.LAMP) if dark > 0.5 else 0.0      # the lamps in the tunnel sweep through the room
	for i in 3: var o: Dictionary = _lamps.get("cab%d" % i, {}); if not o.is_empty(): o.e = 1.55 * lit; o.p = O + Vector3(CarriageBuild.LAMPS[i], 1.95, 0) + Vector3(0, 0, (_hung[i] as Node3D).rotation.x * -0.7)
	if _lamps.has("cabfire"):
		_lamps.cabfire.e = (0.9 + 0.5 * lit) * (1.0 + 0.12 * sin(_t * 11.0) + 0.08 * sin(_t * 17.3)) * (1.5 if _log > 0.0 else 1.0); _lamps.cabend.e = 1.2 * lit
		for k: String in ["cabsea", "cabland"]: _lamps[k].col = sky.lightened(0.25).lerp(Color("ff9a50"), dark); _lamps[k].e = lerpf(1.9, 0.35, n) * (1.0 - dark) * (1.0 if k == "cabsea" else 0.7) + 1.1 * pass_ * dark
	var warm := Color(1.0, 0.70, 0.42) * (0.09 + 0.24 * lit); var cool := Color(0.92, 0.95, 1.0).lerp(sky / l, 0.35) * day_; Rays.put("g_cab", Vector4(warm.r + cool.r, warm.g + cool.g, warm.b + cool.b, 1.0 if G.rays.cab_cut else 0.0)); var wood := line.trees(along); Rays.put("g_cabway", Vector4(along, 1.0 - dark, wood, 0.0))
## Whoever stands on the platform is there in the picture as well, and gets smaller as you go.
func _wavers(along: float) -> void:
	var f := PackedVector4Array(); var c := PackedVector4Array(); f.resize(6); c.resize(6); var n := 0; var st := line.station_at(along)
	if st: for k: Kid in G.kids:
		if n > 5 or House.here(k) or Places.there(k) != (st.global_position.z > Places.FAR): continue
		var q := st.to_local(k.position); if absf(q.x) > (11.0 if not st.bare() else 24.0) or q.z > -1.6 or q.z < -6.4: continue
		f[n] = Vector4(q.x, -q.z, k.size, 1.0 if k.wave > 0.0 or line.act == "go" else 0.0); var col: Color = k.look.get("coat", Color.WHITE); col = col.srgb_to_linear(); c[n] = Vector4(col.r, col.g, col.b, 1.0); n += 1
	for s in _mats: s.set_shader_parameter("folk", f); s.set_shader_parameter("coats", c)

# ---------------------------------------------------------------- sitting, standing, and your nose against the glass
func _free(i: int, but: Player) -> bool:
	for o in G.players:
		if o == but or o.mode not in ["sit", "rest"] or not here(o): continue
		var d := o.position - O - (seats[i][0] as Vector3); if d.length() < 0.42 or absf(d.z) < 0.4 and absf(d.x) < 1.1 and (o.mode == "rest" or seats[i][2] == "rest"): return false
	return true
func seat(p: Player, kind := "sit") -> int:
	var best := -1; var far := 1.05; var q := p.position - O
	for i in seats.size(): if seats[i][2] == kind: var d := Vector2(q.x - seats[i][0].x, q.z - seats[i][0].z).length(); if d < far and _free(i, p): far = d; best = i
	return best
func use(p: Player, i: int) -> void:
	var s: Array = seats[i]; var at: Vector3 = O + s[0]; G.sfx.play("cushion", at, -6.0, randf_range(0.92, 1.08)); p.crouch = false; p.idle = 0.0
	if s[2] == "sit":
		p.sit_at(at, s[1]); var to := ((s[4] as Vector3) + (s[1] as Vector3) * 0.40 + (Vector3(0.28, 0, 0) if s[1] == s[4] else Vector3.ZERO)).normalized(); p.look_in(G.yaw_of(to), -0.13, 1.3, 3.6)
	else: p.mode = "rest"; p.vel = Vector3.ZERO; p.position = at; p.yaw = G.yaw_of(s[1]); p.cozy = 0.0; p.charge = -1.0; p.look_in(0.5, -0.30, 1.2, 3.0)
	p._sqv -= 2.0
func rise(p: Player) -> void:
	gaze.erase(p); var q := p.position - O; var a := push_out(O + Vector3(q.x, 0, 0.0 if absf(q.z) < 1.9 else signf(q.z) * 0.3), 0.27); p.mode = "free"; p.position = Vector3(a.x, O.y, a.z); p.vel = Vector3.ZERO; p.grounded = true; p.vy = 0.0; p._sqv += 3.0; p.reset_physics_interpolation(); p._was_at = p.position
## Up to the window, until there is nothing but what is outside.
func look(p: Player) -> void:
	var q := p.position - O; var s := signf(q.z); for e: Array in seats: if (e[0] as Vector3).distance_to(q) < 0.3: s = signf((e[4] as Vector3).z)
	var c: float = CarriageBuild.AT[0]; for x: float in CarriageBuild.AT: if absf(x - q.x) < absf(c - q.x): c = x
	gaze[p] = {"k": 0.0, "at": Vector3(clampf(q.x, c - 0.35, c + 0.35), 1.50, s * (Z - 0.42)), "yaw": 0.0 if s < 0.0 else PI}; p.look_in(gaze[p].yaw, -0.06, 0.9, 5.0); G.sfx.ui("hover", -12.0)
func unlook(p: Player) -> void: gaze.erase(p); p.look_in(p.cam_yaw, -0.13, 0.8, 4.0); p._focus = Vector3.ZERO
func _lean(p: Player, dt: float) -> void:
	var g: Dictionary = gaze[p]; g.k = move_toward(g.k, 1.0, dt * 1.3); var y := clampf(wrapf(p.cam_yaw - g.yaw, -PI, PI), -0.95, 0.95); p.cam_yaw = g.yaw + y; p.cam_pitch = clampf(p.cam_pitch, -0.55, 0.50); if G.snap.up(p): return      # through a camera you see it anyway
	var k := smoothstep(0.0, 1.0, g.k); var to := Transform3D(Basis(Vector3.UP, p.cam_yaw) * Basis(Vector3.RIGHT, p.cam_pitch), O + g.at + Vector3(-sin(y) * 0.20 * signf(-g.at.z), 0, 0)); p.cam.global_transform = p.cam.global_transform.interpolate_with(to, k); p.cam.fov = lerpf(p.cam.fov, 62.0, k)

# ---------------------------------------------------------------- what the two buttons do
const SPOTS := [["door", Vector3(CarriageBuild.DOOR, 0, -1.45), 0.85], ["tube", Vector3(6.0, 0, -1.1), 0.90], ["stove", Vector3(5.35, 0, 0.85), 0.80]]
func offer(p: Player) -> Array:
	if line.dozing(p): return []
	var wait := line.act == "wait"; var there := line.name_of(1 - line.at); var nap := ["roll", "Doze off until %s" % there, line.doze.bind(p)]; var out := ["interact", "Get off: %s" % line.name_of(line.at), line.off.bind(p)]
	if gaze.has(p): return ["interact", "Lean back", unlook.bind(p)] + (nap if not wait else [])
	if p.mode in ["sit", "rest"]:
		if p.cozy < 0.6: return []
		if wait and line.fresh: return out + (["roll", "Look out of the window", look.bind(p)] if p.mode == "sit" else [])
		if wait: return ["interact", "Tell the driver: off we go" if not line.told else "We are off in a moment", line.tell.bind(p)] + (["roll", "Look out of the window", look.bind(p)] if p.mode == "sit" else nap)
		return (["interact", "Look out of the window", look.bind(p)] + nap) if p.mode == "sit" else ["interact", nap[1], nap[2]]
	if p.mode != "free": return []
	var q := p.position - O; var what := ""; var far := 9.0; for s: Array in SPOTS: var d: float = (q - (s[1] as Vector3)).length(); if d < s[2] and d / s[2] < far: far = d / s[2]; what = s[0]
	match what:
		"door": if wait: return out
		"tube": return ["interact", "Tell the driver: off we go", line.tell.bind(p)] if wait and not line.told else ["interact", "Ask the driver for a toot", line.toot.bind(p)]
		"stove": return (["interact", "Pour a cocoa", cocoa.bind(p)] if p.mug <= 0.0 else []) + (["roll", "Put a log on", stoke.bind(p)] if p.mug <= 0.0 and _log <= 0.0 else []) if p.mug <= 0.0 else (["interact", "Put a log on", stoke.bind(p)] if _log <= 0.0 else [])
	if G.dog.position.distance_to(p.position) < 0.8 and G.dog.pet <= 0.0: return ["interact", "Pet Biscuit", G.dog.do_pet]
	var small: Array = G.pets.offer(p); if not small.is_empty() and G.pets.close(p) < 0.55: return small.slice(0, 3)
	var i := seat(p); var to_punch := G.flat(punch.global_position - p.position).length()
	if to_punch < 1.15 and (i < 0 or to_punch < 0.8): return ["interact", "Talk to Punch", line.chat.bind(p)]
	if i >= 0: var j := seat(p, "rest"); return ["interact", seats[i][3], use.bind(p, i)] + (["roll", "Lie down", use.bind(p, j)] if j >= 0 else [])
	return out if wait and line.fresh else []
func cocoa(p: Player) -> void: p.mug = 90.0; p.warm = 90.0; p.pack_t = -1.0; G.sfx.ui("pickup", -8.0, 0.8); G.sfx.play("sip", p.position, -8.0); G.ui.toast("Cocoa from the stove. It doesn't spill. Nobody knows why.", 3.0)
func stoke(p: Player) -> void:
	_log = 40.0; G.sfx.play("hiss", O + Vector3(5.6, 0.5, 1.3), -10.0, 0.7); G.sfx.play("clink", O + Vector3(5.6, 0.5, 1.3), -8.0, 0.5); p.warm = maxf(p.warm, 60.0); for i in 14: G.fx.emit(Fx.SPARK, O + Vector3(5.50, 0.45, 1.38) + Fx.rnd(0.10), Vector3(randf_range(-0.6, 0.0), randf_range(0.3, 1.0), randf_range(-0.2, 0.2)), 0.8, 0.05, 0.6, 0.5, 0.0, Color("ffb35c"))
