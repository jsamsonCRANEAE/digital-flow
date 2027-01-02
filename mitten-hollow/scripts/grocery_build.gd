class_name GroceryBuild
extends RefCounted
## How The Full Basket is made from the inside: boards, beams, crates, shelves, the warm corner and the counter. Measured from the middle of the floor;
## x to the cold shelves, z to the street and its big window, y up. What lies on all of it is in stock.gd, why it stands where it stands in docs/grocer.md.

const X := 6.0; const Z := 4.5; const TOP := 3.0                       # half the room, and how high the ceiling is
const LOG := HouseBuild.LOG; const BOARD := HouseBuild.BOARD; const BOARD2 := HouseBuild.BOARD2; const OAK := HouseBuild.OAK; const CREAM := HouseBuild.CREAM; const SAGE := HouseBuild.SAGE; const SAGE2 := HouseBuild.SAGE2
const TEAL := HouseBuild.TEAL; const ROSE := HouseBuild.ROSE; const MUSTARD := HouseBuild.MUSTARD; const STONE := HouseBuild.STONE2; const IRON := HouseBuild.IRON; const BRASS := HouseBuild.BRASS
const PALE := Color("dfc291"); const GREEN := Color("4f8a4a"); const SLATE := Color("3a4448"); const MARBLE := Color("e6e4de"); const ICE := Color("d6e8f2")
const DOOR := -1.6                       # the middle of the door, in the wall to the street
## Windows in the same wall: middle, half as wide, half as high.
const WINDOWS := [[Vector3(3.15, 1.62, 4.5), 2.25, 0.72], [Vector3(-4.3, 1.62, 4.5), 1.25, 0.66]]
const TILT := 0.35                       # twenty degrees: how far a crate leans towards you
const FRONT := [1.40, 2.35, 3.30, 4.25, 5.20]                          # crates under the window, two rows of them
const TABLE := Rect2(1.35, 1.15, 2.4, 0.95)                            # what is in season, from both sides
const RACK := [0.45, 1.22, 1.99, 2.76]                                 # leafy things on the wall to the right, where it rains a little
const HOT := Rect2(-4.75, -1.9, 0.75, 3.4); const TILL := Rect2(-3.3, -3.05, 3.0, 0.65); const MIDDLE := Rect2(0.7, -1.75, 2.7, 0.8)
const JARS := Vector2(-0.125, 3.375); const SHELF := [0.30, 0.72, 1.14, 1.56, 1.98, 2.40]      # the wall of jars: from where to where, and its shelves
const LAMPS := [Vector3(2.55, 2.28, 1.62), Vector3(2.05, 2.28, -1.35), Vector3(-1.7, 2.28, 0.35), Vector3(-1.9, 2.28, -2.72)]

static func _b(m: MK, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color, r := 0.02, glow := 0.0) -> MK: return HouseBuild._b(m, x0, x1, y0, y1, z0, z1, c, r, glow)
## What it is called, how it is made, how large the cubes are, and whether the light grid should know it. Whatever is made of boards one cube thick
## says so at once (MK.thin), or some of them would have holes you can look through.
static func parts() -> Array: return [["full_shell", shell, 0.0625, true], ["full_crates", crates, 0.0625, true], ["full_shelves", shelves, 0.0625, true], ["full_cold", cold, 0.0625, true], ["full_hot", hot, 0.0625, true], ["full_till", till, 0.0625, true], ["full_seats", seats, 0.0625, true], ["full_small", small, 0.03125, false], ["full_fine", fine, 0.03125, false], ["full_hang", hang, 0.02, false]]

# ---------------------------------------------------------------- floor, walls, window, beams
## How much a board has been walked on: most of all from the door to the counter, and along the warm corner and the crates.
static func worn(x: float, z: float) -> float:
	var k := 0.0; for w: Array in [[Vector2(-1.6, 4.4), Vector2(-1.9, -2.2)], [Vector2(-1.4, 2.9), Vector2(4.4, 2.75)], [Vector2(4.4, 2.75), Vector2(4.35, -2.6)], [Vector2(4.35, -2.9), Vector2(-1.9, -2.2)], [Vector2(-3.3, 1.6), Vector2(-3.3, -1.9)]]: k = maxf(k, 1.0 - Geometry2D.get_closest_point_to_segment(Vector2(x, z), w[0], w[1]).distance_to(Vector2(x, z)) / 1.1)
	return smoothstep(0.0, 0.8, k)
static func shell() -> MK:
	var m := MK.new().of(MK.WOOD); var r := RandomNumberGenerator.new(); r.seed = 11
	_b(m, -X - 0.1, X + 0.1, -0.25, -0.10, -Z - 0.1, Z + 0.1, BOARD2, 0.0)
	for i in 32: # boards along the room, in pieces, a shade paler where everybody walks
		var x := -X + 0.1875 + i * 0.375; var z := -Z
		while z < Z - 0.01:
			var l := minf([0.75, 1.0, 1.25][r.randi() % 3], Z - z); var c := BOARD2.darkened(0.10 * r.randf()).lerp(BOARD, r.randf() * 0.7).lerp(LOG.darkened(0.06), 0.40 * worn(x, z + l / 2)); _b(m, x - 0.1875, x + 0.1875, -0.125, 0.0, z, z + l, c, 0.0); z += l
	# three walls: panels below, plaster above
	for q: Array in [[-X - 0.18, -X, -Z - 0.18, Z + 0.18], [X, X + 0.18, -Z - 0.18, Z + 0.18], [-X - 0.18, X + 0.18, -Z - 0.18, -Z]]:
		_b(m, q[0], q[1], 0.0, 1.0, q[2], q[3], SAGE, 0.0); m.of(MK.PLAIN); _b(m, q[0], q[1], 1.0, TOP + 0.1, q[2], q[3], CREAM, 0.0); m.of(MK.WOOD)
	for i in 16: var z := -Z + 0.28 + i * 0.5625; for s: float in [-1.0, 1.0]: if z < Z - 0.2: _b(m, s * (X - 0.03) - 0.03, s * (X - 0.03) + 0.03, 0.14, 0.90, z - 0.24, z + 0.24, SAGE.lerp(SAGE2, 0.4 * (i % 2)), 0.01)
	for i in 21: var x := -X + 0.28 + i * 0.5625; _b(m, x - 0.24, x + 0.24, 0.14, 0.90, -Z - 0.02, -Z + 0.04, SAGE.lerp(SAGE2, 0.4 * (i % 2)), 0.01)
	for s: float in [-1.0, 1.0]: _b(m, s * (X - 0.03) - 0.05, s * (X - 0.03) + 0.05, 0.96, 1.05, -Z, Z, OAK, 0.01); _b(m, s * (X - 0.04) - 0.05, s * (X - 0.04) + 0.05, 0.0, 0.12, -Z, Z, OAK, 0.0)
	_b(m, -X, X, 0.96, 1.05, -Z, -Z + 0.08, OAK, 0.01); _b(m, -X, X, 0.0, 0.12, -Z, -Z + 0.08, OAK, 0.0)
	# the wall to the street: two windows and a door
	var z0 := Z; var z1 := Z + 0.18; var x := -X - 0.18
	for q: Array in [[WINDOWS[1][0].x, WINDOWS[1][1], WINDOWS[1][0].y - WINDOWS[1][2], WINDOWS[1][0].y + WINDOWS[1][2]], [DOOR, 0.5, 0.0, 2.12], [WINDOWS[0][0].x, WINDOWS[0][1], WINDOWS[0][0].y - WINDOWS[0][2], WINDOWS[0][0].y + WINDOWS[0][2]], [X + 1.18, 1.0, 0.0, 9.0]]:
		_b(m, x, q[0] - q[1], 0.0, 1.0, z0, z1, SAGE, 0.0); m.of(MK.PLAIN); _b(m, x, q[0] - q[1], 1.0, TOP + 0.1, z0, z1, CREAM, 0.0); m.of(MK.WOOD); if q[3] > 5.0: break
		if q[2] > 0.2: _b(m, q[0] - q[1], q[0] + q[1], 0.0, q[2], z0, z1, SAGE, 0.0)
		m.of(MK.PLAIN); _b(m, q[0] - q[1], q[0] + q[1], q[3], TOP + 0.1, z0, z1, CREAM, 0.0); m.of(MK.WOOD); x = q[0] + q[1]
	for q: Array in WINDOWS: # a frame, bars, and a sill
		var p: Vector3 = q[0]; var w: float = q[1]; var h: float = q[2]
		for s: float in [-1.0, 1.0]: _b(m, p.x + s * w - 0.07, p.x + s * w + 0.07, p.y - h - 0.07, p.y + h + 0.07, Z - 0.07, Z + 0.16, GREEN, 0.02); _b(m, p.x - w - 0.07, p.x + w + 0.07, p.y + s * h - 0.07, p.y + s * h + 0.07, Z - 0.07, Z + 0.16, GREEN, 0.02)
		var n := roundi(w / 0.55); for i in range(1, n): var u := p.x - w + 2.0 * w * i / n; _b(m, u - 0.03, u + 0.03, p.y - h, p.y + h, Z + 0.03, Z + 0.10, GREEN, 0.0)
		_b(m, p.x - w, p.x + w, p.y + h * 0.42, p.y + h * 0.42 + 0.06, Z + 0.03, Z + 0.10, GREEN, 0.0); _b(m, p.x - w - 0.12, p.x + w + 0.12, p.y - h - 0.12, p.y - h - 0.04, Z - 0.16, Z + 0.05, OAK, 0.01)
	for s: float in [-1.0, 1.0]: _b(m, DOOR + s * 0.55 - 0.07, DOOR + s * 0.55 + 0.07, 0.0, 2.22, Z - 0.07, Z + 0.16, GREEN, 0.02)
	_b(m, DOOR - 0.62, DOOR + 0.62, 2.10, 2.24, Z - 0.07, Z + 0.16, GREEN, 0.02)
	# the ceiling, and the beams that carry it
	for i in 18: var zz := -Z + 0.25 + i * 0.5; _b(m, -X - 0.1, X + 0.1, TOP, TOP + 0.125, zz - 0.25, zz + 0.25, LOG.lerp(PALE, r.randf() * 0.7), 0.0)
	for zz: float in [-3.1, -1.05, 1.0, 3.05]: _b(m, -X, X, TOP - 0.21, TOP + 0.02, zz - 0.10, zz + 0.10, OAK, 0.02)
	for xx: float in [-5.94, 5.94]: for zz: float in [-3.1, -1.05, 1.0, 3.05]: _b(m, xx - 0.07, xx + 0.07, 0.0, TOP, zz - 0.09, zz + 0.09, OAK, 0.02); var s := signf(xx); m.box(Transform3D(Basis(Vector3.BACK, s * PI / 4), Vector3(xx - s * 0.22, TOP - 0.42, zz)), Vector3(0.06, 0.32, 0.06), 0.02, OAK)
	# a mat, for boots and for whoever waits
	m.of(MK.KNIT); _b(m, DOOR - 0.72, DOOR + 0.72, -0.05, 0.055, 3.45, 4.32, GREEN.darkened(0.25), 0.0); _b(m, DOOR - 0.60, DOOR + 0.60, -0.05, 0.06, 3.57, 4.20, Color("b08a55"), 0.0)
	return m

# ---------------------------------------------------------------- produce
## One crate that leans towards -z (or +z): w wide, d deep, its front edge at y.
static func crate(m: MK, t: Transform3D, w: float, d: float, c: Color) -> void:
	for i in 3: m.box(t * Transform3D(Basis(), Vector3(0, -0.01, -d / 2 + d * (i + 0.5) / 3.0)), Vector3(w / 2, 0.02, d / 6.0 + 0.005), 0.004, c.darkened(0.10 + 0.05 * (i % 2)))
	for s: float in [-1.0, 1.0]: m.box(t * Transform3D(Basis(), Vector3(s * (w / 2 - 0.02), 0.055, 0)), Vector3(0.025, 0.075, d / 2), 0.006, c); m.box(t * Transform3D(Basis(), Vector3(0, 0.05 if s < 0.0 else 0.08, s * (d / 2 - 0.02))), Vector3(w / 2, 0.06 if s < 0.0 else 0.09, 0.025), 0.006, c.lightened(0.07))
## Where the crates under the window are: column, row (0 below, 1 above). Everything in a crate lies in these directions, -z towards you.
static func at_window(col: int, row: int) -> Transform3D: return Transform3D(Basis(Vector3.RIGHT, -TILT), Vector3(FRONT[col], 0.36 + 0.42 * row, 3.50 + 0.52 * row))
static func at_table(col: int, side: int) -> Transform3D: var z := TABLE.position.y + TABLE.size.y / 2; return Transform3D(Basis(Vector3.UP, PI * side) * Basis(Vector3.RIGHT, -TILT), Vector3(TABLE.position.x + 0.40 + 0.80 * (col if side == 0 else 2 - col), 0.66, z + (-0.25 if side == 0 else 0.25)))
static func at_rack(col: int, row: int) -> Transform3D: return Transform3D(Basis(Vector3.UP, PI / 2) * Basis(Vector3.RIGHT, -TILT), Vector3(5.20 + 0.27 * row, 0.42 + 0.36 * row, RACK[col]))
static func crates() -> MK:
	var m := MK.new(); m.thin = true; m.of(MK.WOOD)
	_b(m, FRONT[0] - 0.47, FRONT[4] + 0.47, 0.0, 0.26, 3.44, 4.36, OAK, 0.01); _b(m, FRONT[0] - 0.47, FRONT[4] + 0.47, 0.20, 0.70, 3.86, 4.36, OAK, 0.01)
	for c in 5: for r in 2: crate(m, at_window(c, r), 0.90, 0.48, Color("c79a68").darkened(0.05 * ((c + r) % 3)))
	var t := TABLE; for x: float in [t.position.x + 0.08, t.end.x - 0.08]: for z: float in [t.position.y + 0.10, t.end.y - 0.10]: _b(m, x - 0.05, x + 0.05, 0.0, 0.62, z - 0.05, z + 0.05, OAK, 0.01)
	_b(m, t.position.x, t.end.x, 0.46, 0.56, t.position.y + 0.04, t.end.y - 0.04, OAK.lightened(0.08), 0.01); _b(m, t.position.x + 0.05, t.end.x - 0.05, 0.14, 0.19, t.position.y + 0.08, t.end.y - 0.08, OAK, 0.01)
	for c in 3: for s in 2: crate(m, at_table(c, s), 0.76, 0.46, PALE.darkened(0.05 * ((c + s) % 2)))
	# the rack where it rains: zinc trays, a pipe above, and a gutter below
	_b(m, 4.98, X, 0.0, 0.28, RACK[0] - 0.40, RACK[3] + 0.40, GREEN.darkened(0.12), 0.01); for s: float in [RACK[0] - 0.41, RACK[3] + 0.41]: _b(m, 5.0, X, 0.0, 1.42, s - 0.03, s + 0.03, GREEN.darkened(0.06), 0.01)
	_b(m, 5.34, X, 0.28, 0.66, RACK[0] - 0.4, RACK[3] + 0.4, GREEN.darkened(0.2), 0.0); _b(m, 5.62, X, 0.60, 1.02, RACK[0] - 0.4, RACK[3] + 0.4, GREEN.darkened(0.2), 0.0)
	m.of(MK.GLAZE); for c in 4: for r in 3: crate(m, at_rack(c, r), 0.75, 0.36, Color("a9b4b8").darkened(0.05 * ((c + r) % 2)))
	return m

# ---------------------------------------------------------------- shelves: the wall of jars, the low one in the middle, bread
static func shelves() -> MK:
	var m := MK.new(); m.thin = true; m.of(MK.WOOD); var x0 := JARS.x; var x1 := JARS.y; var zb := -Z
	_b(m, x0, x1, 0.0, TOP, zb + 0.0625, zb + 0.125, OAK.darkened(0.12), 0.0)
	for i in 5: var x := lerpf(x0, x1, i / 4.0); _b(m, x - 0.035, x + 0.035, 0.0, TOP - 0.02, zb, zb + 0.40, OAK, 0.01)
	for y: float in SHELF: _b(m, x0, x1, y - 0.045, y, zb, zb + 0.40, OAK.lightened(0.10), 0.0)
	_b(m, x0, x1, 0.0, 0.10, zb, zb + 0.38, OAK, 0.0); _b(m, x0 - 0.06, x1 + 0.06, TOP - 0.14, TOP, zb, zb + 0.46, OAK.lightened(0.05), 0.01)
	# the low one in the middle: bins with scoops towards the window, shelves towards the jars
	var q := MIDDLE; _b(m, q.position.x, q.end.x, 0.0, 0.12, q.position.y, q.end.y, OAK, 0.01); _b(m, q.position.x, q.end.x, 0.12, 1.06, q.position.y + 0.34, q.position.y + 0.40, OAK.darkened(0.08), 0.0)
	for x: float in [q.position.x + 0.03, q.end.x - 0.03]: _b(m, x - 0.035, x + 0.035, 0.0, 1.08, q.position.y, q.end.y, OAK, 0.02)
	_b(m, q.position.x - 0.04, q.end.x + 0.04, 1.06, 1.13, q.position.y - 0.04, q.end.y + 0.02, PALE, 0.02); for y: float in [0.50, 0.80]: _b(m, q.position.x, q.end.x, y - 0.04, y, q.position.y + 0.02, q.position.y + 0.36, OAK.lightened(0.10), 0.0)
	for i in 6: # a bin each, its lid leaning back
		var a := q.position.x + 0.06 + i * 0.43; _b(m, a, a + 0.41, 0.12, 0.58, q.end.y - 0.38, q.end.y + 0.02, PALE.darkened(0.05 * (i % 2)), 0.01); _b(m, a + 0.05, a + 0.36, 0.50, 0.60, q.end.y - 0.33, q.end.y - 0.04, Color("4a3a30"), 0.0); m.box(Transform3D(Basis(Vector3.RIGHT, -0.30), Vector3(a + 0.205, 0.80, q.end.y - 0.43)), Vector3(0.195, 0.19, 0.018), 0.008, PALE.darkened(0.08))
	# bread from Crumb: three slanted shelves, and a cloth on each
	for s: float in [-1.45, 0.05]: _b(m, 5.38, X, 0.0, 1.66, s - 0.03, s + 0.03, OAK, 0.02)
	_b(m, 5.36, X, 1.62, 1.70, -1.52, 0.12, OAK.lightened(0.08), 0.02); for i in 3: m.box(at_bread(i) * Transform3D(Basis(), Vector3(0, -0.03, 0)), Vector3(0.74, 0.022, 0.25), 0.008, OAK.lightened(0.12)); m.box(at_bread(i) * Transform3D(Basis(), Vector3(0, 0.02, -0.25)), Vector3(0.74, 0.045, 0.018), 0.008, OAK)
	_b(m, 5.40, X, 0.0, 0.24, -1.45, 0.05, OAK, 0.01); m.of(MK.CLOTH); for i in 3: m.box(at_bread(i) * Transform3D(Basis(), Vector3(0, -0.005, 0)), Vector3(0.70, 0.010, 0.22), 0.004, CREAM)
	return m
static func at_bread(i: int) -> Transform3D: return Transform3D(Basis(Vector3.UP, PI / 2) * Basis(Vector3.RIGHT, -TILT), Vector3(5.66, 0.44 + 0.42 * i, -0.70))

# ---------------------------------------------------------------- cold: the milk cupboard, and fish on ice
static func cold() -> MK:
	var m := MK.new(); m.thin = true; m.of(MK.GLAZE); var c := Color("a9d3c4")
	_b(m, 5.28, X, 0.0, 0.34, -3.15, -1.65, c.darkened(0.06), 0.03); _b(m, 5.28, X, 1.66, 1.86, -3.15, -1.65, c, 0.04); _b(m, 5.90, X, 0.3, 1.7, -3.15, -1.65, Color("e9f1ee"), 0.0, 0.10)
	for z: float in [-3.11, -2.40, -1.69]: _b(m, 5.28, X, 0.3, 1.70, z - 0.04, z + 0.04, c, 0.01)
	for y: float in [0.38, 0.80, 1.22]: _b(m, 5.40, X, y - 0.04, y, -3.1, -1.7, Color("e9f1ee"), 0.0, 0.06)
	m.of(MK.GLASS); _b(m, 5.52, 5.60, 1.60, 1.66, -3.05, -1.75, Color("eaf6ff"), 0.0, 1.1)
	# the slab: a wooden front, a tray, and ice heaped up towards the wall
	m.of(MK.WOOD); _b(m, 3.62, X, 0.0, 0.66, -Z, -3.72, SAGE2, 0.01); for i in 5: _b(m, 3.68 + i * 0.46, 4.08 + i * 0.46, 0.10, 0.58, -3.73, -3.69, SAGE, 0.01)
	m.of(MK.GLAZE); _b(m, 3.60, X, 0.64, 0.78, -3.76, -3.68, Color("a9b4b8"), 0.01); _b(m, 3.60, 3.68, 0.64, 0.86, -Z, -3.70, Color("a9b4b8"), 0.01)
	m.of(MK.SNOWY); m.box(at_ice() * Transform3D(Basis(), Vector3(0, -0.06, 0)), Vector3(1.14, 0.06, 0.44), 0.02, ICE, 0.02); var r := RandomNumberGenerator.new(); r.seed = 4; for i in 60: m.ball(at_ice() * Vector3(r.randf_range(-1.08, 1.08), 0.005, r.randf_range(-0.36, 0.40)), Vector3.ONE * r.randf_range(0.03, 0.055), ICE.lightened(r.randf() * 0.4), 6)
	m.of(MK.GLAZE); for i in 13: for y in 3: _b(m, 3.5625 + i * 0.1875, 3.75 + i * 0.1875, 1.0625 + y * 0.1875, 1.25 + y * 0.1875, -Z - 0.06, -Z + 0.0625, CREAM if (i + y) % 2 else Color("8fb4c4"), 0.0)
	return m
static func at_ice() -> Transform3D: return Transform3D(Basis(Vector3.UP, PI) * Basis(Vector3.RIGHT, -TILT * 0.8), Vector3(4.80, 0.86, -4.10))

# ---------------------------------------------------------------- the warm corner
## Inside the glass: two trays in a row below, and a shelf above. And where the kettles, the pan and the spit are.
const KETTLES := [Vector3(-4.38, 0.90, 0.18), Vector3(-4.38, 0.90, 0.66)]; const PAN := Vector3(-4.38, 0.90, 1.18); const SPIT := Vector3(-5.70, 1.18, -1.15)
static func hot() -> MK:
	var m := MK.new().of(MK.WOOD); var q := HOT; var x0 := q.position.x; var x1 := q.end.x; var a := q.position.y; var b := q.end.y
	_b(m, x0 + 0.06, x1 - 0.03, 0.0, 0.80, a, b, OAK, 0.01); for i in 7: _b(m, x1 - 0.05, x1, 0.10, 0.74, a + 0.04 + i * 0.48, a + 0.47 + i * 0.48, ROSE.lerp(OAK, 0.25) if i % 2 else ROSE.lerp(OAK, 0.38), 0.01)
	_b(m, x0, x1 + 0.05, 0.80, 0.88, a - 0.03, b + 0.03, PALE, 0.02)
	# the heated case: warm plates, posts, and a roof with lamps in it. The glass is a thing of its own (Grocery)
	m.of(MK.GLAZE); _b(m, x0 + 0.06, x1 - 0.02, 0.88, 0.96, a + 0.02, a + 1.90, Color("b6bcc2"), 0.01); m.of(MK.PLAIN); _b(m, x0 + 0.04, x1 - 0.20, 1.46, 1.54, a, a + 1.92, IRON.lightened(0.10), 0.02)
	for z: float in [a + 0.04, a + 1.88]: _b(m, x0 + 0.04, x0 + 0.10, 0.9, 1.5, z - 0.03, z + 0.03, IRON.lightened(0.1), 0.0); _b(m, x1 - 0.26, x1 - 0.20, 1.2, 1.5, z - 0.03, z + 0.03, IRON.lightened(0.1), 0.0)
	m.of(MK.GLAZE); _b(m, x0 + 0.08, x1 - 0.24, 1.17, 1.21, a + 0.06, a + 1.86, Color("b6bcc2"), 0.0)
	m.of(MK.GLASS); for i in 3: _b(m, x0 + 0.22, x0 + 0.34, 1.42, 1.46, a + 0.20 + i * 0.58, a + 0.58 + i * 0.58, Color("ffb35c"), 0.0, 1.9)
	# behind it: an oven, the spit above it with a light of its own, a board for cutting, and the menu
	m.of(MK.IRON); _b(m, -X, -5.46, 0.0, 0.84, -1.85, -0.45, IRON.lightened(0.04), 0.02); _b(m, -5.48, -5.43, 0.16, 0.62, -1.72, -0.58, Color("4a2a20"), 0.01, 0.25); m.of(MK.BRASS).cyl(Vector3(-5.40, 0.72, -1.7), Vector3(-5.40, 0.72, -0.6), 0.02, 0.02, BRASS, 6)
	m.of(MK.IRON); _b(m, -X, -5.46, 0.84, 0.92, -1.85, -0.45, IRON, 0.01); _b(m, -X, -5.46, 1.60, 1.72, -1.85, -0.45, IRON, 0.02); _b(m, -X, -5.92, 0.9, 1.62, -1.85, -0.45, Color("3a2420"), 0.0); for z: float in [-1.82, -0.48]: _b(m, -X, -5.46, 0.9, 1.62, z - 0.03, z + 0.03, IRON, 0.0)
	m.of(MK.GLASS); _b(m, -5.93, -5.89, 1.50, 1.56, -1.70, -0.60, Color("ff9a4a"), 0.0, 1.9)
	m.of(MK.WOOD); _b(m, -X, -5.50, 0.0, 0.84, -0.40, 1.55, OAK, 0.01); _b(m, -X, -5.46, 0.84, 0.90, -0.42, 1.58, PALE, 0.01); for i in 4: _b(m, -5.52, -5.47, 0.12, 0.74, -0.34 + i * 0.47, 0.08 + i * 0.47, SAGE, 0.01)
	_b(m, -X, -5.875, 1.8125, 2.75, -0.9375, 0.875, OAK, 0.0); m.of(MK.PLAIN); _b(m, -X, -5.8125, 1.875, 2.6875, -0.875, 0.8125, SLATE, 0.0)
	return m

# ---------------------------------------------------------------- the counter
const CHEESE := Vector3(-0.72, 0.90, -2.72); const DRAWER := Vector3(-1.95, 0.90, -2.78); const CUSHION := Vector3(-3.02, 0.90, -2.74); const PACK := Vector3(-2.52, 0.90, -2.66)
static func till() -> MK:
	var m := MK.new().of(MK.WOOD); var q := TILL; var x0 := q.position.x; var x1 := q.end.x; var a := q.position.y; var b := q.end.y
	_b(m, x0 + 0.04, x1 - 0.04, 0.0, 0.80, a + 0.05, b - 0.05, GREEN.darkened(0.18), 0.01); for i in 6: _b(m, x0 + 0.06 + i * 0.49, x0 + 0.50 + i * 0.49, 0.10, 0.74, b - 0.07, b - 0.01, GREEN.darkened(0.02) if i % 2 else GREEN.darkened(0.08), 0.01)
	_b(m, x0 - 0.03, x1 + 0.03, 0.80, 0.88, a - 0.02, b + 0.05, PALE, 0.02); _b(m, x0 + 0.02, x1 - 0.02, 0.0, 0.09, b - 0.06, b + 0.02, OAK, 0.0)
	m.of(MK.STONE); _b(m, CHEESE.x - 0.36, CHEESE.x + 0.36, 0.88, 0.915, a + 0.04, b - 0.02, MARBLE, 0.0)
	# shelves behind it, low enough to see who is standing there
	m.of(MK.WOOD); _b(m, -4.05, -0.75, 0.0, 0.86, -Z, -Z + 0.34, OAK, 0.01); _b(m, -4.08, -0.72, 0.86, 0.92, -Z, -Z + 0.38, PALE, 0.01)
	for y: float in [1.42, 1.86, 2.30]: _b(m, -4.05, -0.75, y - 0.045, y, -Z, -Z + 0.26, OAK.lightened(0.10), 0.0)
	for i in 4: var x := lerpf(-4.02, -0.78, i / 3.0); _b(m, x - 0.03, x + 0.03, 1.34, 2.66, -Z, -Z + 0.26, OAK, 0.01)
	return m

# ---------------------------------------------------------------- somewhere to sit with something warm
static func seats() -> MK:
	var m := MK.new().of(MK.WOOD); _b(m, -5.85, -3.10, 0.0, 0.34, 4.02, Z, CREAM.darkened(0.05), 0.01); for i in 4: _b(m, -5.80 + i * 0.68, -5.18 + i * 0.68, 0.07, 0.28, 3.99, 4.04, CREAM.darkened(0.13), 0.01)
	m.of(MK.CLOTH); for i in 3: _b(m, -5.83 + i * 0.91, -4.94 + i * 0.91, 0.34, 0.44, 4.0, Z - 0.02, [ROSE, MUSTARD, TEAL][i].lerp(CREAM, 0.15), 0.03)
	m.of(MK.WOOD); _b(m, -5.55, -3.30, 0.66, 0.73, 2.86, 3.20, OAK.lightened(0.16), 0.02); for x: float in [-5.35, -3.50]: _b(m, x - 0.05, x + 0.05, 0.0, 0.67, 2.95, 3.11, OAK, 0.01); _b(m, x - 0.05, x + 0.05, 0.0, 0.06, 2.84, 3.22, OAK, 0.01)
	_b(m, -5.35, -3.50, 0.20, 0.26, 3.00, 3.06, OAK, 0.0)
	return m
const STOOLS := [Vector3(-5.10, 0.0, 2.48), Vector3(-4.42, 0.0, 2.48), Vector3(-3.74, 0.0, 2.48)]

# ---------------------------------------------------------------- everything small that nobody buys
static func small() -> MK:
	var m := MK.new(); var r := RandomNumberGenerator.new(); r.seed = 21
	for i in 3: var p: Vector3 = STOOLS[i]; m.of(MK.WOOD); for k in 3: var a := k * TAU / 3 + 0.3; m.cyl(p + Vector3(cos(a) * 0.17, 0.0, sin(a) * 0.17), p + Vector3(cos(a) * 0.08, 0.40, sin(a) * 0.08), 0.022, 0.022, OAK, 6); m.cyl(p + Vector3(0, 0.38, 0), p + Vector3(0, 0.43, 0), 0.17, 0.18, [ROSE, MUSTARD, TEAL][i].lerp(OAK, 0.2), 16)
	# lamps: enamel shades on a wire
	for p: Vector3 in LAMPS: m.of(MK.IRON).cyl(Vector3(p.x, p.y + 0.16, p.z), Vector3(p.x, TOP, p.z), 0.010, 0.010, IRON, 5).of(MK.GLAZE).lathe([Vector2(0.30, -0.02), Vector2(0.28, 0.03), Vector2(0.10, 0.15), Vector2(0.05, 0.20)], Transform3D(Basis(), p), GREEN, 20).lathe([Vector2(0.29, -0.03), Vector2(0.27, 0.0), Vector2(0.09, 0.12)], Transform3D(Basis(), p), CREAM, 20, 0.4).of(MK.GLASS).ball(p + Vector3(0, 0.01, 0), Vector3.ONE * 0.065, Color("ffe2ae"), 10, 1.9)
	return _more(m, r)
## Strings of onions and garlic, and bunches of herbs, from the beams.
static func hang() -> MK:
	var m := MK.new(); var r := RandomNumberGenerator.new(); r.seed = 8
	for q: Array in [[4.95, -3.1, 1], [4.65, -3.1, 0], [-4.95, -3.1, 2], [-4.55, -3.1, 1], [-5.25, -1.05, 0], [-5.25, 1.0, 1], [-4.95, 1.0, 2], [5.55, -1.05, 0], [5.25, -1.05, 1], [0.35, -3.1, 2], [-0.45, -3.1, 1], [-5.35, 3.05, 2], [5.45, 3.05, 1], [5.15, 3.05, 0]]:
		var top := Vector3(q[0], TOP - 0.20, q[1]); m.of(MK.CLOTH).cyl(top, top - Vector3(0, 0.12, 0), 0.008, 0.008, PALE, 4)
		if q[2] < 2:
			for i in 9: var a := i * 2.4; m.of(MK.PLAIN).ball(top + Vector3(cos(a) * 0.035, -0.14 - i * 0.040, sin(a) * 0.035), Vector3.ONE * (0.040 if q[2] == 0 else 0.026), Color("c98a3c").lerp(Color("8a4460"), 0.6 * (i % 3) / 2.0) if q[2] == 0 else Color("e6dcc6"), 8)
			continue
		m.of(MK.NEEDLE); for i in 12: var a := i * 2.4; m.tube([top - Vector3(0, 0.08, 0), top + Vector3(cos(a) * 0.05, -0.26, sin(a) * 0.05), top + Vector3(cos(a) * 0.11, -0.42, sin(a) * 0.11)], 0.014, Color("6a8a62").lerp(Color("8f9a5a"), r.randf()), 5)
	return m
static func _more(m: MK, r: RandomNumberGenerator) -> MK:
	# hanging scale beside the table: a dial, a pan, and weights that nobody needs any more
	m.of(MK.IRON).cyl(SCALE + Vector3(0, 0.24, 0), Vector3(SCALE.x, TOP, SCALE.z), 0.012, 0.012, IRON, 5).of(MK.GLAZE).cyl(SCALE + Vector3(0, 0.10, -0.06), SCALE + Vector3(0, 0.10, 0.06), 0.155, 0.155, GREEN, 22).cyl(SCALE + Vector3(0, 0.10, -0.066), SCALE + Vector3(0, 0.10, 0.066), 0.130, 0.130, CREAM, 22)
	for s: float in [-1.0, 1.0]: for k in 12: var a := k * TAU / 12; m.of(MK.PLAIN).ball(SCALE + Vector3(sin(a) * 0.108, 0.10 + cos(a) * 0.108, s * 0.070), Vector3(0.008, 0.008, 0.006), IRON, 5)
	# paper bags on a nail, at the end of the table and by the till
	for p: Vector3 in [Vector3(3.80, 0.50, 1.62), Vector3(-2.72, 0.92, -2.92)]: m.of(MK.CLOTH); for i in 5: _b(m, p.x - 0.01 - (0.0 if p.x > 0.0 else 0.10), p.x + 0.02 + (0.0 if p.x > 0.0 else 0.10), p.y + 0.010 * i - 0.10, p.y + 0.12 + 0.010 * i - (0.10 if p.x < 0.0 else 0.0), p.z - 0.11, p.z + 0.11, Color("c9a06a").darkened(0.03 * (i % 2)), 0.0)
	var x1 := HOT.end.x + 0.11; m.of(MK.BRASS).cyl(Vector3(x1, 0.66, HOT.position.y + 0.1), Vector3(x1, 0.66, HOT.end.y - 0.1), 0.020, 0.020, BRASS, 7); for z: float in [HOT.position.y + 0.2, -0.2, HOT.end.y - 0.2]: m.cyl(Vector3(x1 - 0.12, 0.66, z), Vector3(x1, 0.66, z), 0.014, 0.014, BRASS, 5)      # a rail for your tray, and for small hands
	# a sack over the potatoes, turned back far enough to get at them
	m.of(MK.CLOTH); for i in 9: var u := i / 8.0; m.box(at_window(4, 1) * Transform3D(Basis(Vector3.RIGHT, 0.25 * sin(i * 1.9)), Vector3(0.0, 0.135 + 0.018 * sin(i * 2.3), 0.20 - 0.26 * u)), Vector3(0.43, 0.014, 0.022), 0.008, Color("c9a873").darkened(0.05 * (i % 2)))
	for i in 5: m.box(at_window(4, 1) * Transform3D(Basis(Vector3.RIGHT, 0.5), Vector3(0.0, 0.10 - 0.05 * i, 0.235)), Vector3(0.43, 0.028, 0.012), 0.006, Color("c9a873").darkened(0.04 * (i % 2)))
	# the mister: a pipe with six roses
	m.of(MK.BRASS).cyl(Vector3(5.62, 1.72, 0.1), Vector3(5.62, 1.72, 3.1), 0.018, 0.018, BRASS, 6); for i in 6: m.cyl(Vector3(5.62, 1.72, 0.28 + i * 0.53), Vector3(5.56, 1.67, 0.28 + i * 0.53), 0.020, 0.028, BRASS, 7); for z: float in [0.15, 3.05]: m.cyl(Vector3(5.62, 1.72, z), Vector3(5.98, 1.72, z), 0.016, 0.016, BRASS, 5)
	# the notice board between the door and the window, and its cards
	m.of(MK.WOOD); _b(m, -0.78, 0.62, 1.22, 2.06, Z - 0.05, Z, OAK, 0.01); m.of(MK.CLOTH); _b(m, -0.72, 0.56, 1.28, 2.00, Z - 0.07, Z - 0.03, Color("b9905a"), 0.0)
	for q: Array in [[-0.52, 1.80, 0.13, 0.15, CREAM], [-0.20, 1.72, 0.14, 0.11, Color("ffe08a")], [0.14, 1.82, 0.12, 0.13, Color("bfe0d0")], [0.40, 1.66, 0.11, 0.15, CREAM], [-0.48, 1.44, 0.16, 0.10, Color("f4c6c0")], [-0.10, 1.46, 0.12, 0.10, CREAM], [0.24, 1.42, 0.10, 0.08, Color("bcd4ee")]]: m.of(MK.CLOTH); _b(m, q[0] - q[2], q[0] + q[2], q[1] - q[3], q[1] + q[3], Z - 0.095, Z - 0.07, q[4], 0.0); m.of(MK.GLAZE).ball(Vector3(q[0], q[1] + q[3] - 0.03, Z - 0.10), Vector3.ONE * 0.020, ROSE, 6); m.of(MK.PLAIN); for k in 3: _b(m, q[0] - q[2] * 0.7, q[0] + q[2] * (0.7 - 0.3 * (k % 2)), q[1] + q[3] * (0.30 - 0.38 * k) - 0.008, q[1] + q[3] * (0.30 - 0.38 * k) + 0.008, Z - 0.10, Z - 0.09, Color("7a7488"), 0.0)
	# what stands high up: more of everything, for later
	var jar := [Color("e29a2c"), Color("7a2f5a"), Color("f2c83a"), Color("a9b85a"), Color("b98a4a"), Color("c8503c"), Color("f2ece0"), Color("6a8a62")]
	for y: float in [SHELF[4], SHELF[5]]:
		for i in 17:
			if (i * 7 + int(y * 10.0)) % 9 == 0: continue
			var x := JARS.x + 0.13 + i * 0.203; var h := 0.13 + 0.04 * ((i * 5) % 3); m.of(MK.GLASS).cyl(Vector3(x, y, -Z + 0.24), Vector3(x, y + h, -Z + 0.24), 0.068, 0.062, jar[(i * 3 + int(y * 5.0)) % 8], 11).of(MK.CLOTH).cyl(Vector3(x, y + h - 0.01, -Z + 0.24), Vector3(x, y + h + 0.025, -Z + 0.24), 0.066, 0.050, [CREAM, ROSE, SAGE, MUSTARD][(i + int(y * 3.0)) % 4], 10)
	# tea, tins and string behind the counter
	for y: float in [1.42, 1.86, 2.30]:
		var x := -3.92
		while x < -0.95:
			var w := r.randf_range(0.055, 0.095); var h := r.randf_range(0.14, 0.27); var c: Color = [ROSE, TEAL, MUSTARD, CREAM, SAGE2, Color("8c4a5e"), Color("38456e")][r.randi() % 7]; if r.randf() > 0.88: x += 0.12; continue
			m.of(MK.GLAZE).cyl(Vector3(x + w, y, -Z + 0.13), Vector3(x + w, y + h, -Z + 0.13), w, w, c, 12).of(MK.PLAIN).cyl(Vector3(x + w, y + h * 0.3, -Z + 0.13), Vector3(x + w, y + h * 0.7, -Z + 0.13), w + 0.004, w + 0.004, CREAM, 12).of(MK.BRASS).cyl(Vector3(x + w, y + h, -Z + 0.13), Vector3(x + w, y + h + 0.025, -Z + 0.13), w * 0.9, w * 0.8, BRASS, 10); x += w * 2.0 + 0.03
	for i in 4: m.of(MK.CLOTH); _b(m, -3.9 + i * 0.5, -3.5 + i * 0.5, 0.92, 1.06 + 0.05 * (i % 2), -Z + 0.06, -Z + 0.30, Color("c9a06a"), 0.01); _b(m, -3.72 + i * 0.5, -3.69 + i * 0.5, 0.92, 1.07 + 0.05 * (i % 2), -Z + 0.05, -Z + 0.31, ROSE, 0.0)
	m.of(MK.CLOTH).cyl(Vector3(-1.35, 0.92, -Z + 0.18), Vector3(-1.35, 1.06, -Z + 0.18), 0.07, 0.05, CREAM, 12)
	# the cushion on the counter. It is taken, now and then
	m.of(MK.KNIT).ball(CUSHION + Vector3(0, 0.03, 0), Vector3(0.23, 0.055, 0.19), Color("8c4a5e"), 16).ball(CUSHION + Vector3(0, 0.065, 0), Vector3(0.13, 0.02, 0.11), Color("a8657a"), 12)
	# the shop's own ladder leans on its rail: see Grocery. Here is the rail
	m.of(MK.BRASS).cyl(Vector3(JARS.x, 2.08, -Z + 0.48), Vector3(JARS.y, 2.08, -Z + 0.48), 0.016, 0.016, BRASS, 6); for i in 4: var x := lerpf(JARS.x + 0.05, JARS.y - 0.05, i / 3.0); m.cyl(Vector3(x, 2.08, -Z + 0.38), Vector3(x, 2.08, -Z + 0.48), 0.012, 0.012, BRASS, 5)
	return m
const SCALE := Vector3(3.95, 1.34, 1.62)

static func fine() -> MK: # by the door, on the warm counter, and flowers
	var m := MK.new(); var r := RandomNumberGenerator.new(); r.seed = 33
	# a stand of flowers beside the bench, well away from the apples
	m.of(MK.WOOD); _b(m, -2.92, -2.38, 0.0, 0.10, 4.04, 4.40, OAK, 0.01); _b(m, -2.92, -2.38, 0.34, 0.40, 4.20, 4.42, OAK, 0.01); for s: float in [-2.89, -2.41]: _b(m, s - 0.03, s + 0.03, 0.0, 0.36, 4.22, 4.40, OAK, 0.0)
	# the board for cutting bread, paper and boxes behind the warm counter
	m.of(MK.WOOD); _b(m, -5.86, -5.56, 0.90, 0.925, -0.25, 0.15, LOG, 0.0); m.of(MK.CLOTH); for i in 5: _b(m, -5.84, -5.62, 0.90 + i * 0.035, 0.93 + i * 0.035, 0.30, 0.52, CREAM if i % 2 else CREAM.darkened(0.05), 0.0)
	for i in 6: m.of(MK.GLAZE).lathe([Vector2(0.001, 0.0), Vector2(0.05, 0.0), Vector2(0.085, 0.05), Vector2(0.08, 0.055), Vector2(0.001, 0.02)], Transform3D(Basis(), Vector3(-5.73, 0.90 + i * 0.022, 0.72)), Color("c9a06a") if i % 2 else Color("b98f5c"), 14)
	for i in 3: m.of(MK.CLOTH); _b(m, -5.84, -5.66, 0.90 + 0.02 * i, 0.915 + 0.02 * i, 0.94, 1.12, [ROSE, CREAM, TEAL][i], 0.0)
	# a jar of biscuits at the end of the counter, where small people can see it
	m.of(MK.GLASS).lathe([Vector2(0.001, 0.0), Vector2(0.085, 0.0), Vector2(0.095, 0.03), Vector2(0.095, 0.16), Vector2(0.07, 0.19), Vector2(0.001, 0.19)], Transform3D(Basis(), Vector3(-4.14, 0.88, 1.36)), Color("d8a25c"), 16).of(MK.BRASS).cyl(Vector3(-4.14, 1.07, 1.36), Vector3(-4.14, 1.10, 1.36), 0.075, 0.06, BRASS, 14)
	return m

# ---------------------------------------------------------------- what you carry
const FINE := {"w_basket": 0.0167, "w_trolley": 0.02, "w_small": 0.0167, "w_ladder": 0.025, "w_arrow": 0.02, "w_thermo": 0.01}
const WICKER := Color("c08a4e"); const WICKER2 := Color("a8743c"); const PAPER := Color("c9a06a")
static func _wicker(m: MK, x: float, z: float, y0: float, y1: float, k: float) -> void: # four woven walls, a little wider at the top
	m.of(MK.WOOD); _b(m, -x, x, y0, y0 + 0.02, -z, z, WICKER2, 0.0); var n := maxi(3, roundi((y1 - y0) / 0.034))
	for i in n:
		var u := (i + 0.5) / n; var a := x + k * u; var b := z + k * u; var y := lerpf(y0, y1, u); var c := WICKER if i % 2 else WICKER2
		for s: float in [-1.0, 1.0]: _b(m, -a, a, y - 0.018, y + 0.018, s * b - 0.010, s * b + 0.010, c, 0.0); _b(m, s * a - 0.010, s * a + 0.010, y - 0.018, y + 0.018, -b, b, c, 0.0)
	for s: float in [-1.0, 1.0]: _b(m, -x - k - 0.015, x + k + 0.015, y1 - 0.012, y1 + 0.014, s * (z + k) - 0.018, s * (z + k) + 0.018, WICKER.lightened(0.08), 0.0); _b(m, s * (x + k) - 0.018, s * (x + k) + 0.018, y1 - 0.012, y1 + 0.014, -z - k, z + k, WICKER.lightened(0.08), 0.0)
## Standing on the ground, seen from behind: whoever pushes or carries it stands at +z.
static func gear(id: String) -> MK:
	var m := MK.new(); match id:
		"w_basket":
			_wicker(m, 0.165, 0.110, 0.0, 0.135, 0.025); var arc := []; for i in 11: var a := PI * i / 10.0; arc.append(Vector3(cos(a) * 0.185, 0.13 + sin(a) * 0.185, 0.0))
			m.of(MK.WOOD).tube(arc, 0.012, WICKER2, 6)
		"w_trolley", "w_small": # a frame of bent wood, a basket on it, four wheels; the small one has a flag so that nobody falls over it
			var k := 1.0 if id == "w_trolley" else 0.68; var x := 0.20 * k; var z := 0.28 * k; var top := 0.60 * k; var c := Color("8a5a3a") if k == 1.0 else ROSE
			_wicker(m, x - 0.03, z - 0.03, top - 0.22 * k, top, 0.03); m.of(MK.WOOD)
			for s: float in [-1.0, 1.0]: m.tube([Vector3(s * x, 0.10 * k, -z), Vector3(s * x, 0.12 * k, z * 0.8), Vector3(s * x, top - 0.1 * k, z + 0.02), Vector3(s * x, top + 0.16 * k, z + 0.11 * k)], 0.014, c, 6).cyl(Vector3(s * x, 0.11 * k, -z), Vector3(s * x, top - 0.10 * k, -z), 0.013, 0.013, c, 6)
			m.cyl(Vector3(-x - 0.01, top + 0.16 * k, z + 0.11 * k), Vector3(x + 0.01, top + 0.16 * k, z + 0.11 * k), 0.016, 0.016, c.lightened(0.12), 8); _b(m, -x, x, 0.12 * k, 0.14 * k, -z, z * 0.8, c.darkened(0.1), 0.0)
			for s: float in [-1.0, 1.0]: for q: float in [-z, z * 0.8]: m.of(MK.IRON).cyl(Vector3(s * x - 0.016, 0.05 * k, q), Vector3(s * x + 0.016, 0.05 * k, q), 0.05 * k, 0.05 * k, IRON, 12).of(MK.BRASS).cyl(Vector3(s * x - 0.019, 0.05 * k, q), Vector3(s * x + 0.019, 0.05 * k, q), 0.018 * k, 0.018 * k, BRASS, 7)
			if k < 1.0: m.of(MK.WOOD).cyl(Vector3(-x, 0.1, -z), Vector3(-x, 0.98, -z), 0.008, 0.007, PALE, 5).of(MK.CLOTH).quad(Vector3(-x, 0.97, -z), Vector3(-x + 0.17, 0.91, -z), Vector3(-x + 0.17, 0.90, -z), Vector3(-x, 0.84, -z), MUSTARD); _b(m, -x, -x + 0.06, 0.845, 0.965, -z - 0.008, -z + 0.008, MUSTARD, 0.0); _b(m, -x + 0.06, -x + 0.12, 0.875, 0.935, -z - 0.008, -z + 0.008, MUSTARD, 0.0)
		"w_bag": # full, with something green looking out
			m.of(MK.CLOTH); _b(m, -0.105, 0.105, 0.0, 0.24, -0.070, 0.070, PAPER, 0.006); for i in 7: var x := -0.09 + i * 0.03; _b(m, x - 0.014, x + 0.014, 0.23, 0.262 + 0.012 * (i % 2), -0.072, -0.058, PAPER.darkened(0.06), 0.0); _b(m, x - 0.014, x + 0.014, 0.23, 0.262 + 0.012 * ((i + 1) % 2), 0.058, 0.072, PAPER.darkened(0.06), 0.0)
			_b(m, -0.06, 0.06, 0.07, 0.17, -0.076, -0.068, CREAM, 0.0); m.of(MK.NEEDLE).ball(Vector3(0, 0.12, -0.077), Vector3(0.03, 0.03, 0.006), GREEN, 8); for i in 9: var a := i * 2.4; m.tube([Vector3(cos(a) * 0.03, 0.22, sin(a) * 0.03), Vector3(cos(a) * 0.05, 0.31, sin(a) * 0.04), Vector3(cos(a) * 0.085, 0.36, sin(a) * 0.06)], 0.010, Color("5f9a44").lightened(0.05 * (i % 3)), 5, 0, 0, 0.016)
			m.of(MK.PLAIN).cyl(Vector3(0.05, 0.20, 0.0), Vector3(0.09, 0.40, 0.02), 0.022, 0.018, Color("d9a25a"), 8)
		"w_parcel": m.of(MK.CLOTH); m.lathe([Vector2(0.001, 0.0), Vector2(0.075, 0.0), Vector2(0.078, 0.055), Vector2(0.001, 0.058)], Transform3D(), CREAM, 3).of(MK.CLOTH).torus(Vector3(0, 0.03, 0), 0.062, 0.006, ROSE, 3, 5)
		"w_pinch": m.of(MK.CLOTH); _b(m, -0.045, 0.045, 0.0, 0.095, -0.030, 0.030, PAPER, 0.005); _b(m, -0.040, 0.040, 0.09, 0.118, -0.010, 0.010, PAPER.darkened(0.08), 0.0)
		"w_coin": cone_(m)
		"w_arrow": m.of(MK.GLASS).lathe([Vector2(0.001, -0.07), Vector2(0.055, 0.0), Vector2(0.022, 0.004), Vector2(0.022, 0.07), Vector2(0.001, 0.07)], Transform3D(), Color("ffd36b"), 10, 0.9)
		"w_ladder": m.of(MK.WOOD); for s: float in [-0.19, 0.19]: m.cyl(Vector3(s, 0.0, 0.0), Vector3(s, 2.22, 0.0), 0.022, 0.020, OAK.lightened(0.12), 7); for i in 7: m.cyl(Vector3(-0.19, 0.22 + i * 0.30, 0.0), Vector3(0.19, 0.22 + i * 0.30, 0.0), 0.017, 0.017, PALE, 6); m.of(MK.BRASS).torus(Vector3(0.19, 2.20, 0), 0.030, 0.008, BRASS, 10, 5, 0, 0, Vector3(0, 0, PI / 2)).torus(Vector3(-0.19, 2.20, 0), 0.030, 0.008, BRASS, 10, 5, 0, 0, Vector3(0, 0, PI / 2)).of(MK.WOOD)
		"w_drawer": m.of(MK.WOOD); _b(m, -0.17, 0.17, 0.0, 0.060, -0.02, 0.0, OAK, 0.0); _b(m, -0.16, 0.16, 0.0, 0.012, -0.24, 0.0, OAK, 0.0); for s: float in [-0.16, 0.16]: _b(m, s - 0.006, s + 0.006, 0.0, 0.05, -0.24, 0.0, OAK, 0.0); for i in 4: _b(m, -0.15 + i * 0.078, -0.082 + i * 0.078, 0.012, 0.030, -0.20, -0.04, Color("a8683a").lightened(0.06 * (i % 2)), 0.0); m.of(MK.BRASS).ball(Vector3(0, 0.03, 0.012), Vector3.ONE * 0.016, BRASS, 7)
		"w_till": # an old one, of brass, with a window on top where the sum comes up
			m.of(MK.WOOD); _b(m, -0.19, 0.19, 0.0, 0.075, -0.15, 0.15, OAK, 0.005); m.of(MK.BRASS); _b(m, -0.17, 0.17, 0.075, 0.20, -0.06, 0.12, BRASS, 0.01); m.box(Transform3D(Basis(Vector3.RIGHT, 0.5), Vector3(0, 0.12, -0.08)), Vector3(0.165, 0.055, 0.05), 0.01, BRASS.darkened(0.08)); _b(m, -0.13, 0.13, 0.20, 0.30, 0.00, 0.08, BRASS, 0.01); m.of(MK.PLAIN); _b(m, -0.10, 0.10, 0.215, 0.280, 0.078, 0.086, CREAM, 0.0); _b(m, -0.10, 0.10, 0.215, 0.280, -0.006, 0.002, CREAM, 0.0)
			for i in 3: for j in 5: m.of(MK.GLAZE).ball(Vector3(-0.12 + j * 0.06, 0.125 + i * 0.026, -0.145 + i * 0.028), Vector3(0.016, 0.012, 0.014), CREAM if (i + j) % 4 else ROSE, 7); m.of(MK.BRASS).cyl(Vector3(0.18, 0.12, 0.0), Vector3(0.22, 0.12, 0.0), 0.012, 0.012, BRASS, 6).cyl(Vector3(0.215, 0.12, 0.0), Vector3(0.215, 0.20, 0.03), 0.010, 0.010, BRASS, 6).of(MK.WOOD).ball(Vector3(0.215, 0.21, 0.035), Vector3.ONE * 0.020, ROSE, 8)
		"w_tongs": m.of(MK.IRON); for s: float in [-1.0, 1.0]: m.tube([Vector3(0, 0.0, s * 0.012), Vector3(0, 0.10, s * 0.022), Vector3(0, 0.24, s * 0.004)], 0.007, Ware.STEEL, 5)
		"w_ladle": return Ware.make("ladle")
		"w_needle": m.of(MK.PLAIN); _b(m, -0.006, 0.006, -0.02, 0.100, -0.003, 0.003, ROSE, 0.0); m.of(MK.BRASS).ball(Vector3.ZERO, Vector3(0.014, 0.014, 0.008), BRASS, 7)
		"w_pan": # hangs under the dial on three chains
			m.of(MK.BRASS).lathe([Vector2(0.001, -0.30), Vector2(0.10, -0.295), Vector2(0.15, -0.255), Vector2(0.145, -0.250), Vector2(0.095, -0.285), Vector2(0.001, -0.290)], Transform3D(), BRASS, 20); for k in 3: var a := k * TAU / 3; m.of(MK.IRON).cyl(Vector3(cos(a) * 0.145, -0.255, sin(a) * 0.145), Vector3(0, -0.05, 0), 0.004, 0.004, IRON, 4)
	return m
static func cone_(m: MK) -> void: m.of(MK.WOOD); for i in 18: var a := i * 2.4; var u := i / 18.0; m.ball(Vector3(cos(a) * 0.022 * sin(0.5 + u * 2.4), 0.006 + u * 0.058, sin(a) * 0.022 * sin(0.5 + u * 2.4)), Vector3(0.012, 0.007, 0.012), Color("a8683a").lightened(0.10 * (i % 3)), 5)
