class_name Station
extends Node3D
## A small wooden platform by the railway: a roof, a clock that is right, a bench, a lamp at each end, a bell that calls the train, and a timetable.
## It is built round its own middle, which lies on the gravel between the rails: x along the line, the way the train goes; the platform on the side of -z.
## The one in the hollow stands at AT. Any other place can have one as well: Station.make("Name"), put it where you like, and tell the line (line.gd).

const AT := Vector3(-5.0, 0.25, 51.5)
## Has the ground been levelled, and the light grid baked with all this in it? See level() and "ground" in docs of the line. Until then everything stands on the snow as it is.
const DUG := true
const LEVEL := -0.05                                      # the snow round the platform, once it is level
const LONG := 9.5; const EDGE := -2.0; const DEEP := -6.2; const HIGH := 0.75      # half its length; where it begins and ends, from the rails; how high it is
const STAIRS := [[-8.0, -5.4], [5.4, 8.0]]; const FOOT := -8.4; const SNOW_AT := -0.30      # from x to x; where the lowest step lies, and how low
const WEST := -22.0 if DUG else -13.5; const EAST := 25.0 if DUG else 21.0      # the two mouths of the tunnel: it comes out of one and goes into the other
const DEPTH := 12.0      # so far it is covered: long enough for the longest carriage
const SEAT := [Vector3(1.55, HIGH + 0.02, -5.30), Vector3(2.30, HIGH + 0.02, -5.30), Vector3(3.05, HIGH + 0.02, -5.30)]
const BELL := Vector3(-4.9, HIGH, -3.1); const BOARD := Vector3(-2.3, HIGH, -5.35)
const OAK := Color("7d5436"); const OAK2 := Color("936645"); const DARK := Color("4d3628"); const CREAM := Color("f2e4c8"); const RED := Color("b23b36"); const PINE := Color("3f6f66"); const BRASS := Color("e0b04a"); const IRON := Color("3a3d4a"); const STONE := Color("8d8a92")
## A to Z, the digits, and a few signs, five dots wide and five high.
const ABC := {"0": [14, 19, 21, 25, 14], "1": [4, 12, 4, 4, 14], "2": [30, 1, 14, 16, 31], "3": [30, 1, 14, 1, 30], "4": [18, 18, 31, 2, 2], "5": [31, 16, 30, 1, 30], "6": [14, 16, 30, 17, 14], "7": [31, 1, 2, 4, 4], "8": [14, 17, 14, 17, 14], "9": [14, 17, 15, 1, 14], "'": [4, 4, 0, 0, 0], ",": [0, 0, 0, 4, 8], ".": [0, 0, 0, 0, 4], "-": [0, 0, 14, 0, 0], "&": [12, 18, 12, 18, 13], "(": [2, 4, 4, 4, 2], ")": [8, 4, 4, 4, 8],
	"A": [14, 17, 31, 17, 17], "B": [30, 17, 30, 17, 30], "C": [15, 16, 16, 16, 15], "D": [30, 17, 17, 17, 30], "E": [31, 16, 30, 16, 31], "F": [31, 16, 30, 16, 16], "G": [15, 16, 19, 17, 15], "H": [17, 17, 31, 17, 17], "I": [14, 4, 4, 4, 14], "J": [7, 2, 2, 18, 12], "K": [17, 18, 28, 18, 17], "L": [16, 16, 16, 16, 31], "M": [17, 27, 21, 17, 17],
	"N": [17, 25, 21, 19, 17], "O": [14, 17, 17, 17, 14], "P": [30, 17, 30, 16, 16], "Q": [14, 17, 21, 18, 13], "R": [30, 17, 30, 18, 17], "S": [15, 16, 14, 1, 30], "T": [31, 4, 4, 4, 4], "U": [17, 17, 17, 17, 14], "V": [17, 17, 17, 10, 4], "W": [17, 17, 21, 27, 17], "X": [17, 10, 4, 10, 17], "Y": [17, 10, 4, 4, 4], "Z": [31, 2, 4, 8, 31]}

var title := ""; var how := {}; var bell: Node3D; var _hands: Array = []; var _tick := 0.0; var swing := 0.0; var _t := 0.0; var lamps: Array = []

## Where things are at this one, in its own metres. Another place may have built a station of its own; then `how` says {"bare": true}, nothing is drawn or solid
## here but a bell and the timetable, and both hang on what stands there anyway. {"end": true}: the rails end, and there is only one mouth.
var bell_at := BELL; var board_at := BOARD; var seats: Array = SEAT.duplicate(); var west := WEST - 4.5; var east := EAST + 4.5; var ground := Rect2(-14.0, -9.5, 28.0, 12.5)
func bare() -> bool: return how.get("bare", false)
## The harbour town's, from its own numbers (harbour.gd): the bell on one post of the canopy, the timetable on another, its three benches, and the one tunnel.
func _in_town() -> void:
	var o := position; var up_ := Harbour.STATION - o.y; var r := Harbour.PLATFORM; var on := func(x: float, z: float) -> Vector3: return Vector3(x - o.x, up_, z - o.z)
	bell_at = on.call(-4.0, 51.6); board_at = on.call(8.0, 51.6); west = Harbour.TRACK[0].x - 0.3 - o.x; east = Harbour.TRACK[1].x - o.x; ground = Rect2(r.position.x - o.x, r.position.y - o.z, r.size.x, r.size.y + 0.2); seats = []
	for q: Array in Harbour.THINGS: if q[0] == "bench" and r.has_point(Vector2(q[2].x, q[2].z)): for s: float in [-0.45, 0.45]: seats.append(on.call(q[2].x + s, q[2].z + 0.05) + Vector3(0, 0.02, 0))

# ---------------------------------------------------------------- where you walk. Everything `here` is measured from the middle of the station
## How high the floor is, or -99 where there is only snow.
static func rise(x: float, z: float) -> float:
	if absf(x) < LONG and z < EDGE and z > DEEP: return HIGH
	if z <= DEEP and z > FOOT: for s: Array in STAIRS: if x > s[0] and x < s[1]: return lerpf(SNOW_AT, HIGH, (z - FOOT) / (DEEP - FOOT))
	return 0.0 if absf(z) < 1.5 and x > WEST and x < EAST else -99.0
static func has(x: float, z: float) -> bool: return z > 42.0 and z < 53.5 and rise(x - AT.x, z - AT.z) > -50.0
static func up(x: float, z: float) -> float: return AT.y + rise(x - AT.x, z - AT.z)
## What is solid: [x, z, half as wide, half as deep, how high]. The edge of the platform is a step nobody can climb, but anybody can hop down.
static func solids() -> Array:
	var o := [[-LONG, (EDGE + DEEP) / 2, 0.06, (EDGE - DEEP) / 2, HIGH - 0.06], [LONG, (EDGE + DEEP) / 2, 0.06, (EDGE - DEEP) / 2, HIGH - 0.06], [0.0, EDGE, LONG, 0.06, HIGH - 0.06], [0.0, DEEP, 5.4, 0.06, HIGH + 2.3], [-8.75, DEEP, 0.75, 0.06, HIGH - 0.06], [8.75, DEEP, 0.75, 0.06, HIGH - 0.06], [2.3, -5.75, 1.25, 0.24, HIGH + 0.5], [-3.75, -5.75, 0.55, 0.35, HIGH + 0.55]]
	for s: Array in STAIRS: for x: float in s: o.append([x, (DEEP + FOOT) / 2, 0.06, (DEEP - FOOT) / 2, HIGH + 0.3])
	for s: float in [-1.0, 1.0]: o.append([WEST - DEPTH / 2, s * 2.15, DEPTH / 2, 0.5, 4.0]); o.append([EAST + DEPTH / 2, s * 2.15, DEPTH / 2, 0.5, 4.0])
	return o
const POSTS := [[-4.2, -3.2, 0.10, 3.2], [0.0, -3.2, 0.10, 3.2], [4.2, -3.2, 0.10, 3.2], [-8.7, -5.7, 0.12, 3.2], [8.7, -5.7, 0.12, 3.2], [-4.9, -3.1, 0.10, 2.0]]      # round ones: x, z, r, how high

# ---------------------------------------------------------------- the one in the hollow
static func plan(w: World) -> void:
	w.roofs.append({"x": AT.x, "z": AT.z - 4.6, "hx": 6.4, "hz": 2.3, "c": 1.0, "s": 0.0, "h": AT.y + HIGH + 3.7})      # for the dragon
	for s: Array in solids(): var o := w.obox(AT.x + s[0], AT.z + s[1], s[2], s[3], 0.0, 0.0, "rail"); o.h = AT.y + s[4]
	for s: Array in POSTS: var o := w.circle(AT.x + s[0], AT.z + s[1], s[2], 0.0); o.h = AT.y + HIGH + s[3]
	for q: Array in lights(): w.lamps.append({"p": AT + q[0], "col": q[1], "e": q[2], "r": q[3], "id": q[4]} if q[4] == "rail" else {"p": AT + q[0], "col": q[1], "e": q[2], "r": q[3], "id": q[4], "own": true})
## Where the lamps are. The last three belong to the train: its windows light the platform, and the one in front the way ahead.
static func lights() -> Array: return [[Vector3(-8.7, HIGH + 2.75, -5.7), Color("ffa95a"), 1.5, 8.0, "rail"], [Vector3(8.7, HIGH + 2.75, -5.7), Color("ffa95a"), 1.5, 8.0, "rail"], [Vector3(0.0, HIGH + 2.25, -4.3), Color("ffb56a"), 1.1, 6.5, "rail"], [Vector3(-6.5, 1.9, -1.7), Color("ffb05a"), 0.9, 6.0, "trainw"], [Vector3(0.5, 1.9, -1.7), Color("ffb05a"), 0.9, 6.0, "trainw"], [Vector3(14.0, 1.9, 0.6), Color("ffd9a0"), 1.2, 9.0, "trainf"]]
## The ground it would like to have. Level from tunnel to tunnel, and a hill over each of them.
static func level(x: float, z: float, h: float) -> float:
	if not DUG or z < 32.0 or x < -60.0 or x > 50.0: return h
	var d := maxf(maxf(AT.x + WEST - 1.0 - x, x - AT.x - EAST - 1.0), maxf(42.2 - z, z - 53.4)); h = lerpf(LEVEL, h, smoothstep(0.0, 6.0, d))
	for s: float in [-1.0, 1.0]: # the hills
		var in_ := (AT.x + WEST - x) if s < 0.0 else (x - AT.x - EAST); var k := smoothstep(-0.2, 0.7, in_) * (1.0 - smoothstep(13.0, 22.0, in_)) * (1.0 - smoothstep(3.0, 9.0, absf(z - AT.z))); h = maxf(h, lerpf(h, AT.y + 4.35, k))
	return h
static func hole(x: float, z: float) -> bool: return DUG and absf(z - AT.z) < 1.9 and (x < AT.x + WEST + 0.2 and x > AT.x + WEST - 5.6 or x > AT.x + EAST - 0.2 and x < AT.x + EAST + 5.6)
## No pines and no bushes here.
static func cleared(x: float, z: float, m: float) -> bool: return DUG and x > AT.x + WEST - 6.0 - m and x < AT.x + EAST + 6.0 + m and absf(z - AT.z) < 2.6 + m or DUG and absf(x - AT.x) < LONG + 1.0 + m and z > AT.z + FOOT - 1.5 - m and z < AT.z + 2.6 + m
## Nothing grows through the steps, or between the rails.
static func trod(x: float, z: float) -> bool: return z > 42.0 and (absf(x - AT.x) < LONG + 0.5 and z > AT.z + FOOT - 0.5 and z < AT.z + 2.2 or absf(z - AT.z) < 2.2 and x > AT.x + WEST - 6.0 and x < AT.x + EAST + 6.0)
## Until the forest has been baked again, those that stand on the line just step aside.
static func fell(w: World) -> void:
	if DUG: return
	for t: Dictionary in w.trees:
		var x: float = t.pos.x - AT.x; var z: float = t.pos.z - AT.z
		if absf(z) < 3.0 and x > WEST - DEPTH - 1.0 and x < EAST + DEPTH + 1.0 or absf(x) < LONG + 1.6 and z > FOOT - 1.2 and z < 0.0:
			t.node.visible = false; t.pos = Vector3(t.pos.x, -500.0, t.pos.z)
			for k: Vector2i in w._grid: w._grid[k] = (w._grid[k] as Array).filter(func(o: Dictionary) -> bool: return not (o.ref is Dictionary and is_same(o.ref, t)))
			w.circles = w.circles.filter(func(o: Dictionary) -> bool: return not (o.ref is Dictionary and is_same(o.ref, t))); w.standing = w.standing.filter(func(s: Array) -> bool: return s[0] != t.node)

# ---------------------------------------------------------------- put together
static func make(name_: String, how_ := {}) -> Station: var s := Station.new(); s.title = name_; s.how = how_; return s
## The pieces: what it is called, how it is made, where it goes, how large the cubes are, whether rays should see it.
func parts() -> Array:
	var o := [["rail_deck", deck, Transform3D(), 0.0625, true], ["rail_shed", shed, Transform3D(), 0.0625, true], ["rail_bits", bits, Transform3D(), 0.05, false], ["rail_bed", bed, Transform3D(), 0.125, true], ["rail_iron", iron, Transform3D(), 0.0625, false]]
	o.append(["rail_mouth", mouth, Transform3D(Basis(), Vector3(WEST, 0, 0)), 0.0625, true]); o.append(["rail_mouth", mouth, Transform3D(Basis(Vector3.UP, PI), Vector3(EAST, 0, 0)), 0.0625, true])
	o.append(["rail_name_" + title, board.bind(title), Transform3D(Basis(Vector3.UP, PI), Vector3(0, HIGH + 1.92, DEEP - 0.08)), 0.045, false]); o.append(["rail_name_" + title, board.bind(title), Transform3D(Basis(), Vector3(-7.0, HIGH + 1.5, -6.0)), 0.045, false]); return o
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; if bare(): _in_town(); _bell(); add_child(Line.soon(_notice)); get_child(-1).position = board_at; return
	if how.get("end", false): east = 1e6
	var w := G.world; var mine := position.is_equal_approx(AT); var seen := {}
	for q: Array in parts():
		if not mine and w.baked.has(q[0]): var m := MeshInstance3D.new(); m.mesh = w.cubes_of(q[0], G.season.coat(q[0])); m.transform = q[2]; m.layers = 3; add_child(m); continue
		if _kept.has(q[0]): var m := MeshInstance3D.new(); m.mesh = _kept[q[0]]; m.transform = q[2]; m.layers = 3; add_child(m); continue
		if mine and w.baked.has(q[0]) or mine and OS.get_cmdline_user_args().has("--bake"): var mk: MK = q[1].call(); mk.tight = true; w.part(q[0], mk, Transform3D(Basis(), AT) * q[2], q[3], q[4]); continue
		if seen.has(q[0]): var m := MeshInstance3D.new(); m.transform = q[2]; m.layers = 3; add_child(m); (seen[q[0]] as Array).append(m); continue
		seen[q[0]] = []; _later(q, seen[q[0]], mine)
	for s: float in [-8.7, 8.7]: var m := MeshInstance3D.new(); m.mesh = w.cubes_of("lamp", G.season.coat("lamp")); m.position = Vector3(s, HIGH, -5.7); m.layers = 3; add_child(m)
	_bell()
	_clock()
func _bell() -> void:
	if bare(): var arm: MeshInstance3D = Line.soon(func() -> MeshInstance3D: return MK.new().of(MK.IRON).tube([Vector3(0, 1.72, 0), Vector3(0.20, 1.78, 0), Vector3(0.36, 1.66, 0)], 0.028, IRON, 6).torus(Vector3(0, 1.72, 0), 0.085, 0.025, BRASS, 12, 6).cubes(0.045, G.soft_mat)); arm.position = bell_at; add_child(arm)
	bell = Node3D.new(); bell.position = bell_at + Vector3(0.34, 1.62, 0); add_child(bell); bell.add_child(Line.soon(func() -> MeshInstance3D: return MK.new().of(MK.BRASS).lathe([Vector2(0.19, -0.33), Vector2(0.16, -0.27), Vector2(0.12, -0.13), Vector2(0.09, -0.04), Vector2(0.001, 0.0)], Transform3D(), BRASS, 18, 0.10).ball(Vector3(0, -0.33, 0), Vector3.ONE * 0.045, DARK, 8).tube([Vector3(0, -0.34, 0), Vector3(0, -0.72, 0)], 0.016, RED, 5).cubes(0.03, G.soft_mat)))
func _clock() -> void:
	for s: float in [-1.0, 1.0]: # the hands of the clock, on both sides
		for k in 2:
			var h := Node3D.new(); h.position = CLOCK + Vector3(0, 0, s * 0.37 + s * 0.02 * k); h.rotation.y = 0.0 if s > 0.0 else PI; add_child(h); var q := Node3D.new(); h.add_child(q); _hands.append([q, k])
			q.add_child(Line.soon(func() -> MeshInstance3D: var l: float = [0.20, 0.31][k]; var t: float = [0.040, 0.028][k]; return MK.new().of(MK.IRON).box(Transform3D(Basis(), Vector3(0, l / 2 - 0.03, 0)), Vector3(t, l / 2, 0.012), 0.004, Color("2a2630")).cubes(0.024, G.soft_mat, false)))
	_set_hands()
static var _kept := {}      # a second station is made of the same pieces
## Modelled on a spare core; then it joins the things that step out of the way when they stand between you and the camera.
func _later(q: Array, others: Array, mine: bool) -> void:
	var of := []
	var done := func() -> void:
		if not is_instance_valid(of[0]): return
		_kept[q[0]] = (of[0] as MeshInstance3D).mesh
		for m: MeshInstance3D in of + others: m.mesh = (of[0] as MeshInstance3D).mesh; if mine: G.world.standing.append([m, (m.global_transform * m.mesh.get_aabb()).grow(0.6), false])
	of.append(Line.soon(func() -> MeshInstance3D: var mk: MK = q[1].call(); mk.tight = true; return mk.cubes(q[3], G.season.coat(q[0]) if mine else G.soft_mat), done)); var n: MeshInstance3D = of[0]; n.transform = q[2]; n.layers = 3; add_child(n)
func _exit_tree() -> void: if G.world: G.world.standing = G.world.standing.filter(func(s: Array) -> bool: return not (is_instance_valid(s[0]) and (s[0] as Node).get_parent() == self))
static func _b(m: MK, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color, r := 0.01, glow := 0.0) -> MK: return HouseBuild._b(m, x0, x1, y0, y1, z0, z1, c, r, glow)
static func _snow(m: MK, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> void: m.of(MK.SNOWY).box(Transform3D(Basis(), Vector3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)), Vector3((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), 0.05, G.SNOW, 0, 0, 5, 0.03)

## The timetable, where somebody else's station has only a thin post for it: a small board, the same on both sides.
static func _notice() -> MeshInstance3D:
	var m := MK.new().of(MK.WOOD); var r := RandomNumberGenerator.new(); r.seed = 4; _b(m, -0.34, 0.34, 1.08, 1.94, -0.14, 0.14, DARK, 0.0); m.of(MK.PLAIN); _b(m, -0.29, 0.29, 1.13, 1.89, -0.19, 0.19, CREAM.lightened(0.35), 0.0, 0.05); _b(m, -0.16, 0.16, 1.77, 1.84, -0.23, 0.23, RED, 0.0)
	for i in 5: var y := 1.66 - i * 0.11; _b(m, -0.24, -0.06 + 0.06 * r.randf(), y, y + 0.045, -0.23, 0.23, Color("3a3444"), 0.0); _b(m, 0.02, 0.10 + 0.14 * r.randf(), y, y + 0.045, -0.23, 0.23, Color("6b6478"), 0.0)
	return m.cubes(0.045, G.soft_mat)
static func deck() -> MK:
	var m := MK.new().of(MK.WOOD); var r := RandomNumberGenerator.new(); r.seed = 8
	for i in 38: var x := -LONG + i * 0.5; var c := OAK2.lerp(OAK, r.randf()); _b(m, x + 0.01, x + 0.49, HIGH - 0.10, HIGH, DEEP, EDGE, c, 0.0)
	_b(m, -LONG, LONG, HIGH - 0.13, HIGH + 0.01, EDGE - 0.20, EDGE + 0.04, CREAM, 0.0)      # keep behind the pale line
	for i in 26: var x := -LONG + i * 0.74; for z: float in [DEEP + 0.03, EDGE - 0.03]: _b(m, x, x + 0.70, -0.75, HIGH - 0.12, z - 0.08, z + 0.08, DARK.lerp(OAK, r.randf() * 0.5), 0.0)
	for s: float in [-LONG + 0.03, LONG - 0.03]: for i in 6: _b(m, s - 0.08, s + 0.08, -0.75, HIGH - 0.12, DEEP + i * 0.70, DEEP + i * 0.70 + 0.66, DARK.lerp(OAK, r.randf() * 0.5), 0.0)
	for s: Array in STAIRS:
		for i in 7: var u := i / 7.0; var z := lerpf(FOOT, DEEP, u); var y := lerpf(SNOW_AT, HIGH, (i + 1) / 7.0); _b(m, s[0], s[1], y - 0.55, y - 0.02, z, z + 0.33, OAK2.lerp(OAK, r.randf()), 0.0); _b(m, s[0], s[1], y - 0.05, y, z - 0.03, z + 0.31, OAK2.lightened(0.08), 0.01)
		for x: float in s: # a rail on either hand
			for z: float in [FOOT + 0.1, DEEP - 0.05]: var y := lerpf(SNOW_AT, HIGH, (z - FOOT) / (DEEP - FOOT)); _b(m, x - 0.06, x + 0.06, y - 0.4, y + 0.95, z - 0.06, z + 0.06, DARK, 0.02)
			m.cyl(Vector3(x, SNOW_AT + 0.94, FOOT + 0.1), Vector3(x, HIGH + 0.94, DEEP - 0.05), 0.045, 0.045, OAK2, 7, 0, 0.6)
	_snow(m, -LONG + 0.1, -8.1, HIGH - 0.02, HIGH + 0.10, DEEP + 0.1, DEEP + 0.9); _snow(m, 5.1, 5.7, HIGH - 0.02, HIGH + 0.07, DEEP + 0.05, DEEP + 0.45); _snow(m, 8.3, LONG - 0.1, HIGH - 0.02, HIGH + 0.11, DEEP + 0.1, DEEP + 1.2); return m      # swept into the corners
const CLOCK := Vector3(0, HIGH + 4.22, -4.35)
static func shed() -> MK:
	var m := MK.new().of(MK.WOOD); var r := RandomNumberGenerator.new(); r.seed = 15; var h := HIGH
	for i in 22: # the wall at the back, with two windows through it
		var x := -5.4 + i * 0.491; var c := PINE.lerp(Color("4b8076"), r.randf()); var hole_ := absf(absf(x + 0.245) - 3.4) < 0.85
		if hole_: _b(m, x, x + 0.48, h, h + 0.95, DEEP - 0.02, DEEP + 0.08, c, 0.0); _b(m, x, x + 0.48, h + 2.05, h + 2.45, DEEP - 0.02, DEEP + 0.08, c, 0.0)
		else: _b(m, x, x + 0.48, h, h + 2.45, DEEP - 0.02, DEEP + 0.08, c, 0.0)
	for s: float in [-3.4, 3.4]:
		_b(m, s - 0.92, s + 0.92, h + 0.92, h + 1.00, DEEP - 0.09, DEEP + 0.14, CREAM, 0.01); _b(m, s - 0.92, s + 0.92, h + 2.02, h + 2.10, DEEP - 0.05, DEEP + 0.12, CREAM, 0.01); for x: float in [-0.88, 0.0, 0.88]: _b(m, s + x - 0.04, s + x + 0.04, h + 0.95, h + 2.05, DEEP - 0.05, DEEP + 0.12, CREAM, 0.01)
		_b(m, s - 0.88, s + 0.88, h + 1.48, h + 1.54, DEEP, DEEP + 0.06, CREAM, 0.0)
	for x: float in [-4.2, 0.0, 4.2]: # three posts in front, with arms
		_b(m, x - 0.08, x + 0.08, h, h + 2.62, -3.28, -3.12, OAK, 0.02); _b(m, x - 0.13, x + 0.13, h, h + 0.28, -3.33, -3.07, DARK, 0.02); for s: float in [-1.0, 1.0]: if absf(x + s * 0.5) < 5.4: m.cyl(Vector3(x, h + 1.95, -3.2), Vector3(x + s * 0.62, h + 2.56, -3.2), 0.055, 0.055, OAK, 7)
		_b(m, x - 0.07, x + 0.07, h + 2.48, h + 2.62, DEEP, -3.1, OAK, 0.02); m.cyl(Vector3(x, h + 2.0, DEEP + 0.1), Vector3(x, h + 2.52, DEEP + 0.7), 0.05, 0.05, OAK, 7)
	_b(m, -5.5, 5.5, h + 2.56, h + 2.72, -3.30, -3.10, OAK, 0.02); _b(m, -5.5, 5.5, h + 2.42, h + 2.58, DEEP - 0.04, DEEP + 0.12, OAK, 0.02)
	var mid := (DEEP - 2.5) / 2.0; var ridge := h + 3.45; for s: float in [-1.0, 1.0]: # the roof, and a duvet on it
		var run := 2.25; var b := Basis(Vector3.RIGHT, s * atan2(0.85, run)); var c := Vector3(0, ridge - 0.42, mid + s * run * 0.5); m.of(MK.WOOD).box(Transform3D(b, c), Vector3(5.75, 0.05, 1.26), 0.01, RED.darkened(0.15)); m.of(MK.SNOWY).box(Transform3D(b, c + b.y * 0.17), Vector3(5.80, 0.14, 1.28), 0.12, G.SNOW, 0, 0, 9, 0.06)
	m.of(MK.WOOD); for x in 15: var q := -5.6 + x * 0.8; _b(m, q - 0.10, q + 0.10, h + 2.38, h + 2.62, -2.34, -2.30, CREAM if x % 2 else RED, 0.0)      # little flags of wood along the eaves
	# the clock has a small house of its own on the ridge, and looks both ways
	var c0 := CLOCK; _b(m, -0.62, 0.62, c0.y - 1.0, c0.y + 0.55, c0.z - 0.32, c0.z + 0.32, PINE.darkened(0.1), 0.02); for s: float in [-1.0, 1.0]: m.box(Transform3D(Basis(Vector3.BACK, -s * 0.62), c0 + Vector3(s * 0.36, 0.72, 0)), Vector3(0.50, 0.05, 0.46), 0.01, RED.darkened(0.15)); m.of(MK.SNOWY).box(Transform3D(Basis(Vector3.BACK, -s * 0.62), c0 + Vector3(s * 0.34, 0.86, 0)), Vector3(0.50, 0.10, 0.47), 0.08, G.SNOW); m.of(MK.WOOD)
	for s: float in [-1.0, 1.0]:
		m.of(MK.BRASS).torus(c0 + Vector3(0, 0, s * 0.33), 0.44, 0.05, BRASS, 26, 7, 0, 0, Vector3(PI / 2, 0, 0)).of(MK.GLAZE).cyl(c0 + Vector3(0, 0, s * 0.28), c0 + Vector3(0, 0, s * 0.355), 0.41, 0.41, CREAM.lightened(0.3), 26, 0.35)
		m.of(MK.IRON); for i in 12: var a := i * TAU / 12.0; var l := 0.06 if i % 3 else 0.10; m.box(Transform3D(Basis(Vector3.BACK, a), c0 + Vector3(-sin(a) * 0.34, cos(a) * 0.34, s * 0.36)), Vector3(0.022 if i % 3 else 0.034, l / 2, 0.01), 0.003, Color("2a2630"))
		m.of(MK.WOOD)
	m.of(MK.IRON).cyl(Vector3(0, h + 2.55, -4.3), Vector3(0, h + 2.32, -4.3), 0.02, 0.02, IRON, 5).lathe([Vector2(0.24, h + 2.20), Vector2(0.06, h + 2.36)], Transform3D(Basis(), Vector3(0, 0, -4.3)), IRON, 12).of(MK.GLASS).ball(Vector3(0, h + 2.18, -4.3), Vector3.ONE * 0.10, Color("ffe0a0"), 10, 1.5); return m
## The bench, the board with the timetable, somebody's luggage, and the post for the bell.
static func bits() -> MK:
	var m := MK.new().of(MK.WOOD); var h := HIGH; var r := RandomNumberGenerator.new(); r.seed = 4
	for i in 3: _b(m, 1.10, 3.50, h + 0.36, h + 0.45, -5.62 + i * 0.16, -5.49 + i * 0.16, OAK2, 0.01); _b(m, 1.10, 3.50, h + 0.60 + i * 0.16, h + 0.72 + i * 0.16, -5.74 - i * 0.03, -5.70 - i * 0.03, OAK2, 0.01)
	m.of(MK.IRON); for x: float in [1.3, 2.3, 3.3]: _b(m, x - 0.03, x + 0.03, h, h + 0.40, -5.60, -5.20, IRON, 0.01); _b(m, x - 0.03, x + 0.03, h + 0.4, h + 1.05, -5.80, -5.72, IRON, 0.01)
	m.of(MK.WOOD); _b(m, -3.05, -1.55, h + 0.85, h + 2.05, -6.14, -6.06, DARK, 0.02); m.of(MK.PLAIN); _b(m, -2.97, -1.63, h + 0.93, h + 1.97, -6.08, -6.03, CREAM.lightened(0.35), 0.0, 0.05); m.of(MK.IRON); _b(m, -2.70, -1.90, h + 1.80, h + 1.88, -6.04, -6.01, RED, 0.0)
	for i in 6: var y := h + 1.66 - i * 0.12; _b(m, -2.88, -2.88 + 0.30 + 0.16 * r.randf(), y, y + 0.045, -6.04, -6.01, Color("3a3444"), 0.0); _b(m, -2.35, -2.35 + 0.35 + 0.30 * r.randf(), y, y + 0.045, -6.04, -6.01, Color("6b6478"), 0.0)
	# a trunk, a case, a round box, and a milk can
	m.of(MK.LEATHER); _b(m, -4.25, -3.35, h, h + 0.46, -6.0, -5.5, Color("7b4a36"), 0.03); m.of(MK.BRASS); for x: float in [-4.05, -3.55]: _b(m, x - 0.04, x + 0.04, h - 0.01, h + 0.48, -6.01, -5.47, BRASS, 0.01)
	m.of(MK.LEATHER); _b(m, -4.10, -3.55, h + 0.46, h + 0.78, -5.92, -5.68, Color("3f7f86"), 0.03); _b(m, -3.92, -3.74, h + 0.78, h + 0.86, -5.82, -5.78, DARK, 0.01); m.of(MK.CLOTH).cyl(Vector3(-3.0, h, -5.85), Vector3(-3.0, h + 0.26, -5.85), 0.21, 0.21, Color("c9728c"), 16).cyl(Vector3(-3.0, h + 0.24, -5.85), Vector3(-3.0, h + 0.31, -5.85), 0.23, 0.23, CREAM, 16)
	m.of(MK.IRON).lathe([Vector2(0.001, h), Vector2(0.17, h), Vector2(0.18, h + 0.34), Vector2(0.10, h + 0.46), Vector2(0.12, h + 0.56), Vector2(0.001, h + 0.57)], Transform3D(Basis(), Vector3(4.7, 0, -5.8)), Color("b9bcc6"), 14); m.of(MK.WOOD); _b(m, 5.02, 5.10, h, h + 1.25, -6.08, -6.02, OAK, 0.01); m.of(MK.IRON); _b(m, 4.90, 5.22, h, h + 0.36, -6.07, -6.0, Color("6f7f9c"), 0.02)      # a shovel: somebody sweeps here
	m.of(MK.WOOD); for x: float in [-8.45, -5.55]: _b(m, x - 0.06, x + 0.06, h, h + 1.85, -6.12, -6.0, DARK, 0.02)
	m.of(MK.WOOD); _b(m, BELL.x - 0.07, BELL.x + 0.07, h, h + 1.95, BELL.z - 0.07, BELL.z + 0.07, RED, 0.02); m.of(MK.IRON).tube([Vector3(BELL.x, h + 1.70, BELL.z), Vector3(BELL.x + 0.20, h + 1.76, BELL.z), Vector3(BELL.x + 0.36, h + 1.66, BELL.z)], 0.028, IRON, 6); m.of(MK.BRASS).ball(Vector3(BELL.x, h + 1.99, BELL.z), Vector3.ONE * 0.085, BRASS, 9); return m
static func bed() -> MK: # gravel, with snow on its shoulders, and the sleepers
	var m := MK.new(); var r := RandomNumberGenerator.new(); r.seed = 2; var x0 := WEST - DEPTH; var x1 := EAST + DEPTH
	m.of(MK.STONE); var x := x0; while x < x1: var l := minf(1.5, x1 - x); _b(m, x, x + l, -0.75, 0.0, -1.25, 1.25, STONE.darkened(0.16 + 0.10 * r.randf()), 0.0); x += l
	for s: float in [-1.0, 1.0]: _snow(m, WEST + 0.3, EAST - 0.3, -0.9, 0.06, s * 1.55 - 0.35, s * 1.55 + 0.35)
	return m
static func iron() -> MK:
	var m := MK.new().of(MK.WOOD); var r := RandomNumberGenerator.new(); r.seed = 3; var n := int((EAST - WEST + 10.0) / 0.72)
	for i in n: var x := WEST - 5.0 + i * 0.72; _b(m, x, x + 0.25, -0.03, 0.065, -1.05, 1.05, DARK.lerp(OAK, r.randf() * 0.5), 0.0)
	m.of(MK.IRON); for s: float in [-0.58, 0.58]: _b(m, WEST - 5.0, EAST + 5.0, 0.06, 0.16, s - 0.035, s + 0.035, Color("aeb4c2"), 0.0)
	return m
## The mouth of a tunnel, looking towards +x: a ring of stones, and a gallery of beams behind it that the hill leans on.
static func mouth() -> MK:
	var m := MK.new().of(MK.STONE); var r := RandomNumberGenerator.new(); r.seed = 6; var top := 3.95
	for s: float in [-1.0, 1.0]: # two piers
		var y := -0.8; while y < 2.35: var h := r.randf_range(0.28, 0.40); _b(m, -0.55, 0.06 + r.randf_range(-0.03, 0.03), y, y + h - 0.02, s * 1.72 if s > 0.0 else -2.75, 2.75 if s > 0.0 else -1.72, STONE.lerp(Color("a49b98"), r.randf()).darkened(0.1 * r.randf()), 0.04); y += h
	for i in 11: var a := PI * (i + 0.5) / 11.0; var b := Basis(Vector3.RIGHT, -(a - PI / 2)); m.box(Transform3D(b, Vector3(-0.22, 2.0 + sin(a) * 1.96, cos(a) * 1.96)), Vector3(0.36, 0.27, 0.29), 0.05, Color("b3aaa6").lerp(STONE, 0.5 * r.randf()) if i != 5 else CREAM.darkened(0.12))      # the arch
	for s: float in [-1.0, 1.0]: for k in 4: _b(m, -0.5, 0.02, 2.35 + k * 0.4, 2.73 + k * 0.4, (1.15 + [0.75, 0.55, 0.25, -0.35][k]) * s if s > 0.0 else -2.75, 2.75 if s > 0.0 else -(1.15 + [0.75, 0.55, 0.25, -0.35][k]), STONE.lerp(Color("a49b98"), r.randf()), 0.04)
	_b(m, -0.62, 0.14, top, top + 0.24, -2.95, 2.95, Color("9d9692"), 0.05); _snow(m, -0.66, 0.10, top + 0.22, top + 0.50, -2.95, 2.95)
	m.of(MK.WOOD); for s: float in [-1.0, 1.0]: for i in 9: _b(m, -DEPTH, -0.5, -0.8 + i * 0.42, -0.42 + i * 0.42, s * 2.30 - 0.14, s * 2.30 + 0.14, DARK.lerp(OAK, r.randf() * 0.7), 0.0)
	_b(m, -DEPTH, -0.5, 3.05, 3.40, -2.45, 2.45, DARK, 0.0); _snow(m, -DEPTH - 0.1, -0.5, 3.35, 4.05, -2.55, 2.55); m.of(MK.PLAIN)
	_b(m, -5.5, -0.5, -0.1, 3.1, -2.16, -2.08, Color("17141a"), 0.0); _b(m, -5.5, -0.5, -0.1, 3.1, 2.08, 2.16, Color("17141a"), 0.0); _b(m, -4.4, -4.3, -0.5, 3.2, -2.2, 2.2, Color(0.008, 0.007, 0.012), 0.0); _b(m, -4.3, -0.5, 2.98, 3.06, -2.2, 2.2, Color("17141a"), 0.0); return m      # and then it is dark
static func board(t: String) -> MK:
	var w := t.length() * 6 - 1; var s := 0.045; var m := MK.new().of(MK.WOOD); var hw := (w / 2.0 + 4.0) * s; _b(m, -hw, hw, -5.5 * s, 5.5 * s, -0.06, 0.0, PINE.darkened(0.25), 0.0); for q: float in [-5.0, 5.0]: _b(m, -hw, hw, (q - 0.5) * s, (q + 0.5) * s, -0.05, 0.03, CREAM, 0.0)
	m.of(MK.PLAIN); for i in t.length(): if ABC.has(t[i]): for y in 5: for x in 5: if int(ABC[t[i]][y]) >> (4 - x) & 1: m.dot(Vector3i(i * 6 + x - w / 2, 2 - y, 0), s, CREAM.lightened(0.3), 0.12)
	return m

# ---------------------------------------------------------------- the time
const DAY_ := [[0.0, 9.0], [0.22, 14.0], [0.36, 17.0], [0.44, 18.5], [0.52, 20.0], [0.64, 23.0], [0.78, 28.0], [0.86, 30.0], [0.94, 31.5], [1.0, 33.0]]
## What o'clock it is, by the sun: 0 to 24.
static func hour() -> float:
	var t := G.world.tod; for i in DAY_.size() - 1: if t <= DAY_[i + 1][0]: return fposmod(lerpf(DAY_[i][1], DAY_[i + 1][1], inverse_lerp(DAY_[i][0], DAY_[i + 1][0], t)), 24.0)
	return 9.0
static func oclock() -> String: var h := hour(); var m := int(h * 60.0) % 60 / 5 * 5; return "%d:%02d" % [int(h), m]
func _set_hands() -> void: var h := hour(); for q: Array in _hands: (q[0] as Node3D).rotation.z = -TAU * (fposmod(h, 12.0) / 12.0 if q[1] == 0 else fposmod(h, 1.0))
func ring() -> void: swing = 1.0; G.sfx.play("bell", bell.global_position, -3.0, 1.35)
func _process(dt: float) -> void:
	_tick -= dt; if _tick < 0.0: _tick = 0.5; if G.eye_far(global_position) < 90.0: _set_hands()
	if swing > 0.001: _t += dt; swing *= exp(-1.3 * dt); bell.rotation.z = sin(_t * 9.5) * 0.65 * swing

# ---------------------------------------------------------------- the timetable. Nobody has ever missed anything here, and it says so
func table(line: Line, back: Callable) -> void:
	var ui := G.ui; var v := ui._open("timetable", Control.PRESET_CENTER, Vector2.ZERO, 620); v.add_theme_constant_override("separation", 7); v.add_child(ui.label("Trains", 30, UI.ROSE, 700)); var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 26); g.add_theme_constant_override("v_separation", 5); v.add_child(g)
	for q: Array in rows(line): g.add_child(ui.label(q[0], 19, UI.INK, 700)); var l := ui.label(UI.fold(q[1], 46), 19, UI.MUTE.darkened(0.25), 500); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; g.add_child(l)
	var b := ui.button("Good to know", back, true); v.add_child(b); ui._back = back; ui._focus(b)
static func rows(line: Line) -> Array:
	var o := [["Now", "%s, by the clock above you." % oclock()], ["The train", line.whereabouts()], ["Departs", "When you are in it."], ["Delays", "None. It waits for you, so it cannot be late."], ["Last train", "There isn't one. There is always another."], ["Journey", line.journey()], ["Fare", "One ticket. They are free, and you get a stamp."], ["Platform", "This one."]]
	if line.rides > 0: o.append(["So far", "%d %s. All of them arrived." % [line.rides, "journey" if line.rides == 1 else "journeys"]])
	return o
