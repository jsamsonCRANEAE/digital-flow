class_name Train
extends Node3D
## Kettle, a small green steam engine, its tender, and two carriages with the lamps lit. Runs along +x; its nose is at x = 0 and everything else behind.
## It does not know where it is going: the line (line.gd) says where it stands and how fast it rolls, and it turns its wheels to match.

const GREEN := Color("2f6a5e"); const RED := Color("b8332f"); const CHERRY := Color("a8342f"); const CREAM := Color("f4e6c8"); const BRASS := Color("e8b84e"); const IRON := Color("5a5f70"); const DARK := Color("4a3f46"); const OAK := Color("7d5436")
const R := 0.44; const CRANK := 0.20; const AXLES := [-1.95, -2.90, -3.85]; const ROD := 1.05       # the large wheels; how far out the pins sit; where the axles are; from the crosshead to the middle pin
const TENDER := -5.75; const CAR := [-8.65, -16.25]; const TAIL := -23.9      # where the tender and the two carriages begin, and where it all ends
const NOSE := 13.0                            # where the nose stands at a platform, from its middle
const DOORS := [NOSE + CAR[0] - 3.6, NOSE + CAR[1] - 3.0]      # and where the doors are then
var mat: ShaderMaterial; var v := 0.0; var gone := 0.0; var whole := false      # metres a second; metres in all: the wheels remember them
var body := Node3D.new(); var _wheels: Array = []; var _rods: Array = []; var _heads: Array = []; var _small: Array = []; var _units: Array = []; var _guests: Array = []; var driver: Conductor
var _puff := 0.0; var _t := 0.0; var _rock := 0.0; var _rockv := 0.0; var _was_v := 0.0; var _joint := 0.0; var blow := 0.0; var _hiss := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; add_child(body); Line.soon(_make, func() -> void: whole = true)
	driver = Conductor.new(); body.add_child(driver); Line.soon(driver.be_.bind("ember")); driver.position = Vector3(-4.55, 1.02, -0.38); driver.yaw = 0.35; driver.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for i in 4: # whoever rides with you can be seen from outside, a head at a window
		var n: MeshInstance3D = Line.soon(_head_of); n.position = Vector3([-10.5, -9.6, -18.1, -17.2][i], 1.62, -0.72); n.visible = false; body.add_child(n); _guests.append(n)
## What it is made of: read from the bake if it is in there, or else modelled now, on a spare core.
func _make() -> void:
	mat = G.soft_mat.duplicate(); mat.shader = preload("res://shaders/soft_cut.gdshader"); mat.set_shader_parameter("thaws", 2); mat.set_shader_parameter("under", Color("5a4a50")); mat.set_shader_parameter("under_is", MK.IRON)
	var big := _piece("rail_wheel", wheels.bind(R, 0.60), 0.04); var small := _piece("rail_wheel2", wheels.bind(0.26, 0.58), 0.04); var rod := _piece("rail_rod", rods, 0.03); var con := _piece("rail_link", link, 0.03); var head := _piece("rail_cross", cross, 0.03)
	for q: Array in [["rail_engine", engine, 0.0], ["rail_tender", tender, TENDER], ["rail_car", carriage.bind(false), CAR[0]], ["rail_car2", carriage.bind(true), CAR[1]]]: var m := _piece(q[0], q[1], 0.05); m.position.x = q[2]; body.add_child(m)
	for x: float in AXLES: var n := Node3D.new(); n.position = Vector3(x, R + 0.16, 0); body.add_child(n); _wheels.append(n)
	for q: Array in [[-1.02, 0.26], [TENDER - 0.55, 0.26], [TENDER - 1.75, 0.26]] + [0, 1].reduce(func(o: Array, i: int) -> Array: return o + [[CAR[i] - 0.95, 0.26], [CAR[i] - 1.75, 0.26], [CAR[i] - 5.35, 0.26], [CAR[i] - 6.15, 0.26]], []): var n := Node3D.new(); n.position = Vector3(q[0], q[1] + 0.16, 0); body.add_child(n); _small.append(n)
	for s: float in [-1.0, 1.0]: # the two sides are a quarter of a turn apart, or it could never start
		var a := Node3D.new(); body.add_child(a); _rods.append([a, s, Node3D.new()]); body.add_child(_rods.back()[2]); var h := Node3D.new(); body.add_child(h); _heads.append(h)
	for m: MeshInstance3D in [big, small, rod, con, head]: m.visible = false; add_child(m)      # the moulds wait in here, and are thrown away when everything has its wheels
	_fill_in([[big, _wheels], [small, _small], [rod, _rods.map(func(q: Array) -> Node3D: return q[0])], [con, _rods.map(func(q: Array) -> Node3D: return q[2])], [head, _heads]])
func _piece(key: String, make: Callable, s: float) -> MeshInstance3D:
	var w := G.world; if not w.baked.has(key) and not OS.get_cmdline_user_args().has("--bake"): return (make.call() as MK).cubes(s, mat)
	var was := MK.defer; MK.defer = false; var mk: MK = make.call(); MK.defer = was; var m := MeshInstance3D.new(); m.mesh = w.shared(key, mk, s); m.material_override = mat; m.layers = 3; return m      # the shapes themselves are needed as well: the bake is checked against them
## The same wheel under every axle: made once.
func _fill_in(l: Array) -> void:
	while not whole: await get_tree().process_frame
	for q: Array in l:
		for n: Node3D in q[1]: var m := MeshInstance3D.new(); m.mesh = (q[0] as MeshInstance3D).mesh; m.material_override = mat; m.layers = 3; n.add_child(m)
		(q[0] as MeshInstance3D).queue_free()
	_turn(); var all := body.get_children(); _units = [[0.0, -5.7, []], [TENDER, TENDER - 2.5, []], [CAR[0], CAR[0] - 7.4, []], [CAR[1], CAR[1] - 7.6, []]]
	for n: Node3D in all: var x := n.position.x - (0.1 if n.position.x < 0.0 else 0.0); var i := 3 if x < CAR[1] else (2 if x < CAR[0] else (1 if x < TENDER else 0)); _units[i][2].append(n)
## What is in the tunnel is not there any more: `west` and `east` say from where to where there is anything to see, measured from the nose. It is cut off
## clean at the mouth (soft_cut.gdshader), and whatever has gone in altogether takes its driver and its passengers with it.
var _cut := Vector2.INF
func within(west: float, east: float) -> void:
	var c := Vector2(west, east) + Vector2.ONE * global_position.x; if c != _cut and mat: _cut = c; mat.set_shader_parameter("cut", c)
	for q: Array in _units: var on: bool = q[0] < east and q[1] > west; for n: Node3D in q[2]: if not n in _guests: n.visible = on
	driver.visible = -4.0 < east and -5.2 > west; for i in _guests.size(): if _guests[i].position.x < west + 0.3 or _guests[i].position.x > east - 0.3: _guests[i].visible = false

# ---------------------------------------------------------------- how it is made
static func _b(m: MK, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color, r := 0.01, glow := 0.0) -> MK: return HouseBuild._b(m, x0, x1, y0, y1, z0, z1, c, r, glow)
static func engine() -> MK:
	var m := MK.new().of(MK.IRON); var y := 1.40
	_b(m, -5.55, -0.30, 0.52, 0.70, -0.44, 0.44, RED.darkened(0.25), 0.02); _b(m, -0.36, -0.20, 0.46, 0.86, -1.02, 1.02, RED, 0.03); for s: float in [-0.64, 0.64]: m.of(MK.IRON).cyl(Vector3(-0.22, 0.68, s), Vector3(-0.06, 0.68, s), 0.07, 0.07, IRON, 9).cyl(Vector3(-0.07, 0.68, s), Vector3(0.0, 0.68, s), 0.17, 0.17, IRON.lightened(0.15), 14)
	for s: float in [-1.0, 1.0]: for k in 4: m.box(Transform3D(Basis(Vector3.UP, s * 0.55) * Basis(Vector3.BACK, -0.25), Vector3(-0.16 - 0.19 * k, 0.24 + 0.02 * k, s * (0.16 + 0.27 * k))), Vector3(0.03, 0.17, 0.16), 0.01, IRON.lightened(0.05 if k % 2 else 0.12))      # a plough in front, for the snow
	m.of(MK.GLAZE).cyl(Vector3(-4.30, y, 0), Vector3(-1.30, y, 0), 0.56, 0.56, GREEN, 26); m.of(MK.BRASS); for x: float in [-1.34, -2.20, -3.05, -3.90]: m.torus(Vector3(x, y, 0), 0.565, 0.022, BRASS, 30, 6, 0, 0, Vector3(0, 0, PI / 2))
	m.of(MK.IRON).cyl(Vector3(-1.30, y, 0), Vector3(-0.52, y, 0), 0.60, 0.60, IRON, 26).cyl(Vector3(-0.54, y, 0), Vector3(-0.44, y, 0), 0.50, 0.44, IRON.lightened(0.12), 24); m.of(MK.BRASS).torus(Vector3(-0.50, y, 0), 0.52, 0.026, BRASS, 28, 6, 0, 0, Vector3(0, 0, PI / 2)).ball(Vector3(-0.38, y - 0.02, 0), Vector3(0.07, 0.075, 0.075), BRASS, 12).cyl(Vector3(-0.42, y - 0.02, 0), Vector3(-0.42, y - 0.24, 0.05), 0.018, 0.018, BRASS, 6)
	for s: float in [-1.0, 1.0]: # the lamps sit where they sit. It has been said that they look friendly
		m.of(MK.BRASS).cyl(Vector3(-0.66, 1.86, s * 0.37), Vector3(-0.40, 1.86, s * 0.37), 0.21, 0.23, BRASS, 18).cyl(Vector3(-0.56, 1.60, s * 0.36), Vector3(-0.56, 1.72, s * 0.37), 0.05, 0.05, IRON, 7).torus(Vector3(-0.40, 1.86, s * 0.37), 0.205, 0.030, BRASS.lightened(0.1), 20, 7, 0, 0, Vector3(0, 0, PI / 2)).of(MK.GLASS).ball(Vector3(-0.41, 1.86, s * 0.37), Vector3(0.05, 0.185, 0.185), Color("ffe6a8"), 16, 1.5)
		m.of(MK.IRON).box(Transform3D(Basis(Vector3.RIGHT, -s * 0.16) * Basis(Vector3.BACK, 0.10), Vector3(-0.44, 2.085, s * 0.37)), Vector3(0.14, 0.025, 0.23), 0.01, IRON)      # and a small roof over each against the snow
	m.of(MK.IRON).lathe([Vector2(0.20, 1.90), Vector2(0.17, 2.02), Vector2(0.155, 2.48), Vector2(0.21, 2.62), Vector2(0.24, 2.66), Vector2(0.24, 2.72), Vector2(0.17, 2.72), Vector2(0.14, 2.60)], Transform3D(Basis(), Vector3(-0.95, 0, 0)), IRON, 18).of(MK.BRASS).torus(Vector3(-0.95, 2.66, 0), 0.215, 0.028, BRASS, 20, 6).of(MK.GLAZE).cyl(Vector3(-0.95, 2.28, 0), Vector3(-0.95, 2.40, 0), 0.185, 0.185, RED, 18)
	m.of(MK.BRASS).lathe([Vector2(0.27, 1.90), Vector2(0.24, 2.04), Vector2(0.22, 2.20), Vector2(0.13, 2.32), Vector2(0.001, 2.36)], Transform3D(Basis(), Vector3(-2.62, 0, 0)), BRASS, 20).lathe([Vector2(0.14, 1.94), Vector2(0.14, 2.10), Vector2(0.09, 2.17), Vector2(0.001, 2.18)], Transform3D(Basis(), Vector3(-3.45, 0, 0)), BRASS, 14)
	m.of(MK.IRON); for s: float in [-0.13, 0.13]: m.cyl(Vector3(-1.72, 1.90, s), Vector3(-1.72, 2.22, s), 0.018, 0.018, IRON, 6); m.of(MK.BRASS).lathe([Vector2(0.10, 2.02), Vector2(0.07, 2.13), Vector2(0.001, 2.20)], Transform3D(Basis(), Vector3(-1.72, 0, 0)), BRASS, 12)      # its bell
	m.of(MK.BRASS).cyl(Vector3(-4.05, 1.92, 0.16), Vector3(-4.05, 2.24, 0.16), 0.035, 0.035, BRASS, 8).cyl(Vector3(-4.05, 1.92, -0.10), Vector3(-4.05, 2.14, -0.10), 0.03, 0.03, BRASS, 8)      # two whistles, one a third above the other
	for s: float in [-1.0, 1.0]:
		m.of(MK.IRON); _b(m, -4.30, -0.55, 1.02, 1.08, s * 0.98 if s < 0.0 else 0.55, -0.55 if s < 0.0 else s * 0.98, IRON.lightened(0.1), 0.0); m.of(MK.GLAZE); _b(m, -4.30, -0.55, 0.98, 1.03, s * 0.99 - 0.02, s * 0.99 + 0.02, CREAM, 0.0)
		for x: float in AXLES.slice(1): m.torus(Vector3(x, R + 0.16, s * 0.90), 0.50, 0.035, GREEN.darkened(0.15), 22, 6, 0, 0, Vector3(PI / 2, 0, 0))
		m.of(MK.GLAZE).cyl(Vector3(-1.62, 0.62, s * 0.84), Vector3(-0.78, 0.62, s * 0.84), 0.20, 0.20, RED, 16).of(MK.BRASS).cyl(Vector3(-0.78, 0.62, s * 0.84), Vector3(-0.72, 0.62, s * 0.84), 0.17, 0.15, BRASS, 14); m.of(MK.BRASS).cyl(Vector3(-4.2, 1.62, s * 0.60), Vector3(-1.2, 1.62, s * 0.60), 0.018, 0.018, BRASS, 6)
		m.of(MK.IRON); for k in 3: _b(m, -5.30, -4.85, 0.22 + k * 0.28, 0.26 + k * 0.28, s * 1.0 - 0.10, s * 1.0 + 0.08, IRON, 0.0)
	# where the driver stands
	m.of(MK.GLAZE); _b(m, -5.55, -4.25, 0.96, 1.04, -0.98, 0.98, DARK, 0.0); for s: float in [-1.0, 1.0]: _b(m, -5.55, -4.25, 1.0, 1.72, s * 0.97 - 0.03, s * 0.97 + 0.03, GREEN, 0.01); _b(m, -5.52, -4.28, 1.66, 1.72, s * 0.97 - 0.045, s * 0.97 + 0.045, BRASS, 0.01); _b(m, -5.35, -4.45, 1.12, 1.56, s * 1.005 - 0.01, s * 1.005 + 0.01, CREAM, 0.0); _b(m, -5.31, -4.49, 1.16, 1.52, s * 1.01 - 0.012, s * 1.01 + 0.012, GREEN.lightened(0.05), 0.0)
	_b(m, -4.31, -4.25, 1.0, 1.78, -0.98, 0.98, GREEN, 0.01); _b(m, -4.31, -4.25, 2.22, 2.42, -0.98, 0.98, GREEN, 0.01); for z: float in [-0.94, 0.0, 0.94]: _b(m, -4.31, -4.25, 1.7, 2.3, z - 0.05, z + 0.05, GREEN, 0.01)
	for s: float in [-0.94, 0.94]: _b(m, -5.54, -5.46, 1.7, 2.42, s - 0.04, s + 0.04, GREEN, 0.01); _b(m, -4.35, -4.25, 1.7, 2.42, s - 0.04, s + 0.04, GREEN, 0.01)
	m.of(MK.IRON); _b(m, -4.36, -4.30, 1.06, 1.60, -0.40, 0.40, IRON, 0.0); m.of(MK.GLASS); _b(m, -4.40, -4.35, 1.12, 1.34, -0.18, 0.18, Color("ff8a3a"), 0.0, 1.6)
	m.of(MK.IRON); for i in 7: var a := (i - 3) * 0.26; m.box(Transform3D(Basis(Vector3.RIGHT, a * 0.9), Vector3(-4.92, 2.55 - 0.30 * (1.0 - cos(a)), sin(a) * 1.32)), Vector3(0.84, 0.03, 0.19), 0.01, RED.darkened(0.2))
	for i in 7: var a := (i - 3) * 0.25; m.of(MK.SNOWY).box(Transform3D(Basis(Vector3.RIGHT, a * 0.9), Vector3(-4.92, 2.64 - 0.30 * (1.0 - cos(a)), sin(a) * 1.28)), Vector3(0.80, 0.06, 0.18), 0.04, G.SNOW)
	_plate(m, "KETTLE", Vector3(-2.62, 1.40, 0.0), 0.60); return m
## Its name, on both sides, in letters of brass.
static func _plate(m: MK, t: String, at: Vector3, out_: float) -> void:
	var s := 0.05; var w := t.length() * 6 - 1; for side: float in [-1.0, 1.0]: _b(m.of(MK.GLAZE), at.x - w * s / 2 - 0.08, at.x + w * s / 2 + 0.08, at.y - 0.17, at.y + 0.17, side * out_ - 0.03, side * out_ + 0.03, RED, 0.0); m.of(MK.BRASS); for i in t.length(): for y in 5: for x in 5: if int(Station.ABC[t[i]][y]) >> (4 - x) & 1: var q := (i * 6 + x - w / 2.0 + 0.5) * s * side; _b(m, at.x + q - 0.025, at.x + q + 0.025, at.y + (2 - y) * s - 0.025, at.y + (2 - y) * s + 0.025, side * (out_ + 0.045) - 0.02, side * (out_ + 0.045) + 0.02, BRASS.lightened(0.1), 0.0, 0.08)
static func tender() -> MK:
	var m := MK.new().of(MK.IRON); var r := RandomNumberGenerator.new(); r.seed = 12; _b(m, -2.45, 0.0, 0.52, 0.70, -0.44, 0.44, RED.darkened(0.25), 0.02); m.of(MK.GLAZE); _b(m, -2.35, -0.05, 0.72, 1.42, -0.96, 0.96, GREEN, 0.03); for s: float in [-0.97, 0.97]: _b(m, -2.15, -0.25, 0.86, 1.30, s - 0.012, s + 0.012, CREAM, 0.0); _b(m, -2.11, -0.29, 0.90, 1.26, s * 1.004 - 0.014, s * 1.004 + 0.014, GREEN.lightened(0.06), 0.0)
	m.of(MK.BRASS); for s: float in [-0.94, 0.94]: m.cyl(Vector3(-2.3, 1.46, s), Vector3(-0.1, 1.46, s), 0.03, 0.03, BRASS, 6)
	m.of(MK.WOOD); for k in 3: for i in 7 - k * 2: var z := (i - (6 - k * 2) / 2.0) * 0.25; m.cyl(Vector3(-2.15 + r.randf() * 0.1, 1.48 + k * 0.20, z), Vector3(-0.28 - r.randf() * 0.1, 1.48 + k * 0.20, z), 0.12, 0.12, OAK.lerp(Color("b98a5c"), r.randf() * 0.7), 8)      # it runs on firewood
	m.of(MK.SNOWY).ball(Vector3(-1.7, 1.98, 0.0), Vector3(0.36, 0.07, 0.24), G.SNOW, 10); return m
static func wheels(r: float, half: float) -> MK:
	var m := MK.new(); m.of(MK.IRON).cyl(Vector3(0, 0, -half), Vector3(0, 0, half), 0.055, 0.055, IRON, 8)
	for s: float in [-1.0, 1.0]:
		m.of(MK.GLAZE).torus(Vector3(0, 0, s * half), r - 0.05, 0.055, RED, 26, 6, 0, 0, Vector3(PI / 2, 0, 0)).cyl(Vector3(0, 0, s * (half - 0.05)), Vector3(0, 0, s * (half + 0.06)), 0.09, 0.09, RED, 12); var n := 9 if r > 0.3 else 6; for i in n: var a := i * TAU / n; m.cyl(Vector3(0, 0, s * half), Vector3(cos(a) * (r - 0.06), sin(a) * (r - 0.06), s * half), 0.028, 0.024, RED, 5)
		m.of(MK.IRON).torus(Vector3(0, 0, s * (half - 0.05)), r - 0.02, 0.035, IRON.lightened(0.45), 28, 5, 0, 0, Vector3(PI / 2, 0, 0))
		if r > 0.3: var a := 0.0 if s < 0.0 else PI / 2; m.of(MK.BRASS).cyl(Vector3(cos(a), sin(a), 0) * CRANK + Vector3(0, 0, s * half), Vector3(cos(a), sin(a), 0) * CRANK + Vector3(0, 0, s * (half + 0.22)), 0.045, 0.045, BRASS, 8).of(MK.GLAZE).box(Transform3D(Basis(Vector3.BACK, a), Vector3(-cos(a), -sin(a), 0) * (r - 0.14) + Vector3(0, 0, s * half)), Vector3(0.05, 0.15, 0.035), 0.01, RED.darkened(0.1))
	return m
static func rods() -> MK:
	var m := MK.new().of(MK.IRON); _b(m, AXLES[2] - AXLES[1], AXLES[0] - AXLES[1], -0.035, 0.035, -0.02, 0.02, Color("b9c0cc"), 0.005); for x: float in AXLES: m.cyl(Vector3(x - AXLES[1], 0, -0.035), Vector3(x - AXLES[1], 0, 0.035), 0.075, 0.075, Color("c9ced8"), 10)
	return m
static func link() -> MK: var m := MK.new().of(MK.IRON); _b(m, 0.0, ROD, -0.03, 0.03, -0.018, 0.018, Color("c4cad6"), 0.005); m.cyl(Vector3(0, 0, -0.03), Vector3(0, 0, 0.03), 0.07, 0.07, Color("c9ced8"), 10); return m
static func cross() -> MK: var m := MK.new().of(MK.IRON); _b(m, -0.08, 0.08, -0.06, 0.06, -0.05, 0.05, Color("9aa0ae"), 0.005); m.cyl(Vector3(0, 0, 0), Vector3(0.55, 0, 0), 0.024, 0.024, Color("d4d8e0"), 7); return m
static func carriage(last: bool) -> MK:
	var m := MK.new().of(MK.IRON); var l := 7.3; var end := -l if not last else -6.05
	_b(m, -l, -0.02, 0.56, 0.78, -0.55, 0.55, DARK, 0.02); for x: float in [-1.35, -5.75]: for s: float in [-0.74, 0.74]: _b(m, x - 0.78, x + 0.78, 0.36, 0.52, s - 0.05, s + 0.05, IRON, 0.02)
	m.of(MK.GLAZE); _b(m, end, -0.05, 0.78, 1.52, -1.14, 1.14, CHERRY, 0.04); _b(m, end, -0.05, 1.46, 1.56, -1.17, 1.17, CREAM, 0.01); _b(m, end, -0.05, 2.32, 2.50, -1.15, 1.15, CHERRY, 0.02); _b(m, end + 0.02, -0.07, 0.80, 0.86, -1.165, 1.165, BRASS, 0.0)
	var door := -3.6 if not last else -3.0
	for s: float in [-1.0, 1.0]:
		var n := 7 if not last else 6; for i in n + 1: var x := -0.05 + (end + 0.05) * i / n; _b(m, clampf(x - 0.07, end, -0.15), clampf(x + 0.07, end + 0.10, -0.05), 1.54, 2.34, s * 1.13 - 0.03, s * 1.13 + 0.03, CREAM, 0.01)
		for i in n: # lit windows, each with a blind drawn a little way down
			var x0 := -0.05 + (end + 0.05) * (i + 1) / n + 0.08; var x1 := -0.05 + (end + 0.05) * i / n - 0.08; m.of(MK.GLASS); _b(m, x0, x1, 1.56, 2.32, s * 1.08 - 0.015, s * 1.08 + 0.015, Color("ffcf85"), 0.0, 0.85); m.of(MK.CLOTH); _b(m, x0, x1, 2.20 - 0.05 * (i * 3 % 3), 2.32, s * 1.11 - 0.012, s * 1.11 + 0.012, Color("c9605f"), 0.0); m.of(MK.GLAZE)
		_b(m, door - 0.42, door + 0.42, 0.80, 2.36, s * 1.165 - 0.02, s * 1.165 + 0.02, CHERRY.lightened(0.07), 0.01); _b(m, door - 0.28, door + 0.28, 1.56, 2.22, s * 1.18 - 0.02, s * 1.18 + 0.02, Color("ffcf85"), 0.0, 0.85); m.of(MK.BRASS).ball(Vector3(door + 0.32, 1.46, s * 1.21), Vector3.ONE * 0.04, BRASS, 7); _b(m, door - 0.45, door + 0.45, 0.60, 0.66, s * 1.10 - 0.16, s * 1.10 + 0.16, IRON, 0.0); m.of(MK.GLAZE)
	_b(m, end - 0.01, end + 0.05, 0.78, 2.50, -1.13, 1.13, CHERRY.darkened(0.08), 0.01); _b(m, -0.08, -0.02, 0.78, 2.50, -1.13, 1.13, CHERRY.darkened(0.08), 0.01)
	m.of(MK.IRON); for i in 9: var a := (i - 4) * 0.20; m.box(Transform3D(Basis(Vector3.RIGHT, a * 0.9), Vector3(-l / 2, 2.72 - 0.42 * (1.0 - cos(a)), sin(a) * 1.62)), Vector3(l / 2 + 0.04, 0.03, 0.18), 0.01, Color("5a4a50"))
	for i in 9: var a := (i - 4) * 0.195; m.of(MK.SNOWY).box(Transform3D(Basis(Vector3.RIGHT, a * 0.9), Vector3(-l / 2, 2.83 - 0.42 * (1.0 - cos(a)), sin(a) * 1.58)), Vector3(l / 2, 0.075, 0.17), 0.05, G.SNOW)
	m.of(MK.BRASS); for x: float in [-1.9, -5.3 if not last else -4.6]: m.cyl(Vector3(x, 2.80, 0), Vector3(x, 3.02, 0), 0.10, 0.08, BRASS.darkened(0.2), 9).cyl(Vector3(x, 3.02, 0), Vector3(x, 3.07, 0), 0.15, 0.13, BRASS.darkened(0.2), 10)
	if last: # a little platform at the very end, to stand on and look back
		m.of(MK.WOOD); _b(m, -l, end, 0.74, 0.80, -1.10, 1.10, OAK, 0.0); m.of(MK.IRON); for i in 9: var z := -1.04 + i * 0.26; _b(m, -l + 0.02, -l + 0.06, 0.80, 1.62, z - 0.02, z + 0.02, IRON, 0.0)
		for s: float in [-1.06, 1.06]: for i in 4: var x := -l + 0.10 + i * 0.30; _b(m, x - 0.02, x + 0.02, 0.80, 1.62, s - 0.02, s + 0.02, IRON, 0.0); _b(m, -l, end, 1.60, 1.67, s - 0.03, s + 0.03, BRASS, 0.01); _b(m, -l + 0.02, -l + 0.08, 0.8, 2.5, s - 0.03, s + 0.03, IRON, 0.0)
		m.of(MK.BRASS); _b(m, -l, -l + 0.07, 1.60, 1.67, -1.08, 1.08, BRASS, 0.01); m.of(MK.GLASS); _b(m, end - 0.03, end, 0.95, 2.20, -0.34, 0.34, Color("ffcf85"), 0.0, 0.7); for s: float in [-0.95, 0.95]: m.ball(Vector3(-l - 0.05, 2.20, s), Vector3.ONE * 0.085, Color("ff5a48"), 10, 1.5)
	m.of(MK.IRON).cyl(Vector3(-0.02, 0.66, 0), Vector3(0.38, 0.66, 0), 0.045, 0.045, IRON, 7); return m
static func _head_of() -> MeshInstance3D:
	var m := MK.new().of(MK.KNIT).lathe([Vector2(0.20, -0.20), Vector2(0.19, 0.05), Vector2(0.10, 0.20), Vector2(0.001, 0.22)], Transform3D(), Color.WHITE, 14).of(MK.SKIN).ball(Vector3(0, 0.40, 0), Vector3.ONE * 0.19, Color("eec3a0"), 14, 0.12).of(MK.KNIT).lathe([Vector2(0.205, 0.44), Vector2(0.19, 0.55), Vector2(0.10, 0.64), Vector2(0.001, 0.66)], Transform3D(), Color(0.95, 0.95, 0.95), 14).ball(Vector3(0, 0.69, 0), Vector3.ONE * 0.055, Color.WHITE, 8); return m.cubes(0.04, G.soft(0.4), true)
## Who sits at which window.
func guests(l: Array) -> void:
	for i in _guests.size():
		var n: MeshInstance3D = _guests[i]; n.visible = i < l.size(); if not n.visible or n.mesh == null or n.mesh.get_surface_count() == 0: continue
		(n.mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("tint", (l[i] as Player).paint())

# ---------------------------------------------------------------- rolling
## How high it stands on the rails, and what turns when it has come `gone` metres in all.
func _turn() -> void:
	var a := -gone / R; for n: Node3D in _wheels: n.rotation.z = a
	for n: Node3D in _small: n.rotation.z = -gone / 0.26
	for i in _rods.size():
		var s: float = _rods[i][1]; var b := a + (0.0 if s < 0.0 else PI / 2); var pin := Vector3(AXLES[1] + cos(b) * CRANK, R + 0.16 + sin(b) * CRANK, 0); (_rods[i][0] as Node3D).position = pin + Vector3(0, 0, s * 0.74)
		var c: Node3D = _rods[i][2]; var dy := R + 0.16 - pin.y; c.position = pin + Vector3(0, 0, s * 0.81); c.rotation.z = asin(clampf(dy / ROD, -1.0, 1.0)); (_heads[i] as Node3D).position = Vector3(pin.x + sqrt(ROD * ROD - dy * dy), R + 0.16, s * 0.81)
## One step: how fast it goes now, and how hard it works. Steam, smoke, and the weight of it all.
func step(dt: float, speed: float, near: bool) -> void:
	_t += dt; v = speed; gone += v * dt; var push := (v - _was_v) / maxf(dt, 0.001); var work := (absf(v) - absf(_was_v)) / maxf(dt, 0.001); _was_v = v; blow = maxf(0.0, blow - dt); if not near: driver.visible = false
	_rockv += (-push * 0.012 - _rock * 22.0 - _rockv * 3.2) * dt; _rock += _rockv * dt; body.rotation.z = _rock * 0.10; body.position.y = absf(sin(gone * 1.7)) * 0.006 * minf(absf(v), 4.0)
	if not near: return
	_turn(); var at := func(p: Vector3) -> Vector3: return global_transform * p
	if blow > 0.0: for i in 2: G.fx.emit(Fx.SMOKE, at.call(Vector3(-4.05, 2.28, 0.16)) + Fx.rnd(0.03), Vector3(randf_range(-0.3, 0.3), randf_range(2.6, 4.2), randf_range(-0.3, 0.3)), 0.9, 0.10, -0.1, 1.6, 0.7, Color(1, 1, 1, 0.65))
	_puff += absf(v) * dt / (TAU * R / 4.0) # four beats to a turn of the wheels
	if _puff >= 1.0:
		_puff = fmod(_puff, 1.0); var hard := clampf(0.45 + work * 0.5, 0.15, 1.0); G.line.noise("train_chuff", at.call(Vector3(-0.95, 2.7, 0)), lerpf(-16.0, -4.0, hard), lerpf(0.55, 0.8, minf(absf(v) / 10.0, 1.0)) + 0.03 * (int(gone) % 2))
		if -0.95 > _cut.x - global_position.x and -0.95 < _cut.y - global_position.x: for i in 3 + int(hard * 5.0): G.fx.emit(Fx.SMOKE, at.call(Vector3(-0.95, 2.72, 0)) + Fx.rnd(0.06), Vector3(v * 0.35 + randf_range(-0.3, 0.3), randf_range(1.8, 3.4) * (0.5 + 0.5 * hard), randf_range(-0.35, 0.35)), randf_range(1.6, 3.2), randf_range(0.22, 0.40), -0.10, 0.75, randf_range(0.9, 1.9), Color(0.93, 0.93, 0.97, 0.50))
		if absf(v) < 3.5: for s: float in [-1.0, 1.0]: for i in 2: G.fx.emit(Fx.SMOKE, at.call(Vector3(-0.8, 0.55, s * 0.95)), Vector3(randf_range(0.2, 0.9), 0.15, s * randf_range(0.7, 1.7)), randf_range(0.7, 1.3), 0.16, -0.05, 1.5, 0.9, Color(1, 1, 1, 0.42))
	_hiss -= dt
	if _hiss < 0.0 and absf(v) < 0.05: _hiss = randf_range(0.35, 0.7); G.fx.emit(Fx.SMOKE, at.call(Vector3(-0.95, 2.74, 0)), Vector3(0.05, 0.75, 0.05), 3.0, 0.20, -0.03, 0.4, 0.9, Color(0.93, 0.93, 0.97, 0.34)); G.fx.emit(Fx.SMOKE, at.call(Vector3(-1.4, 0.45, [-0.9, 0.9].pick_random())), Vector3(0, 0.25, 0), 1.3, 0.12, -0.05, 0.8, 0.6, Color(1, 1, 1, 0.28))
	_joint += absf(v) * dt; if _joint > 7.3: _joint -= 7.3; if absf(v) > 0.6: G.line.noise("train_clack", at.call(Vector3(-12, 0.3, 0)), -12.0, 0.9); G.line.noise("train_clack", at.call(Vector3(-20, 0.3, 0)), -14.0, 0.8)
## Twice and short: it is about to go backwards.
func backs() -> void: whistle(true); await get_tree().create_timer(0.55, false).timeout; if is_inside_tree(): whistle(true)
func whistle(short := false) -> void: blow = 0.35 if short else 1.1; G.line.noise("whistle_short" if short else "whistle", global_transform * Vector3(-4.05, 2.3, 0.16), 2.0, 1.0)
