class_name HouseBuild
extends RefCounted
## How your home is made: every board, book and blanket. Measured from the middle of the floor; x to the kitchen, z to the front door, y up.
## It lies inside the hill in the corner of the map, where nobody ever walks, so that the same traced light works in here as outside.

const LOG := Color("e2c096"); const LOG2 := Color("d6b083"); const BOARD := Color("c08d5e"); const BOARD2 := Color("b17e50"); const OAK := Color("936340"); const CREAM := Color("f3e6cc"); const SAGE := Color("6f8f7c"); const SAGE2 := Color("5d7c6a")
const TEAL := Color("3f7f86"); const ROSE := Color("c9605f"); const MUSTARD := Color("e0a63f"); const STONE := Color("8f8688"); const STONE2 := Color("a39a98"); const IRON := Color("3a3a44"); const BRASS := Color("d9ab55"); const NIGHT := Color("38456e")
const X := 7.0; const Z := 5.5; const LOFT := 2.6; const EDGE := -3.4; const EAVES := 4.6; const RIDGE := 6.6
const PANE := Color(0.231, 0.847, 0.957); const PANE_GLOW := 1.9; const SCREEN := Color(0.933, 0.114, 0.949); const SCREEN_GLOW := 1.7      # two colours nothing else has, so that the light grid can tell windows and the TV by them
## Windows: middle, half width, half height, and which way is in.
const WINDOWS := [[Vector3(-0.6, 1.95, -5.5), 1.9, 1.0, Vector3(0, 0, 1)], [Vector3(4.8, 1.95, -5.5), 0.9, 0.65, Vector3(0, 0, 1)], [Vector3(7.0, 1.75, 2.2), 1.1, 0.75, Vector3(-1, 0, 0)], [Vector3(5.6, 1.9, 5.5), 0.55, 0.6, Vector3(0, 0, -1)]]

static func roof(z: float) -> float: return RIDGE - (RIDGE - EAVES) * absf(z) / Z
static func _b(m: MK, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color, r := 0.03, glow := 0.0) -> MK:
	return m.box(Transform3D(Basis(), Vector3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)), Vector3(absf(x1 - x0) / 2, absf(y1 - y0) / 2, absf(z1 - z0) / 2), clampf(r, 0.004, minf(absf(x1 - x0), minf(absf(y1 - y0), absf(z1 - z0))) * 0.45), c, glow)      # never quite sharp: a sharp box does not know which way is out

static func build(w: World, at: Vector3) -> void:
	var xf := Transform3D(Basis(), at)
	for q: Array in [["home_shell", shell(), 0.0625], ["home_loft", loft(), 0.0625], ["home_hearth", hearth(), 0.0625], ["home_sofa", sofa(), 0.0625], ["home_tree", tree(), 0.0625], ["home_kitchen", kitchen(), 0.0625], ["home_table", table(), 0.0625], ["home_beds", beds(), 0.0625], ["home_hall", hall(), 0.0625]]: (q[1] as MK).tight = true; w.part(q[0], q[1], xf, q[2])
	for q: MeshInstance3D in [w.part("home_panes", panes(), xf, 0.0625), w.part("home_screen", _b(MK.new().of(MK.GLASS), -3.36, -3.30, 0.66, 2.36, -3.95, -1.05, SCREEN, 0.0, SCREEN_GLOW), xf, 0.0625)]: q.visible = false; q.set_meta("ghost", true)      # these are for the light grid only; house.gd draws the real ones
	w.part("home_small2", small(), xf, 0.03125, false)

# ---------------------------------------------------------------- floor, walls, roof
static func _log(m: MK, a: Vector3, b: Vector3, c: Color, r := 0.19) -> void: if a.distance_to(b) > 0.1: m.cyl(a, b, r, r, c, 9)
static func shell() -> MK:
	var m := MK.new().of(MK.WOOD); var r := RandomNumberGenerator.new(); r.seed = 3
	_b(m, -X, X, -0.25, -0.09, -Z, Z, BOARD2, 0.0)      # behind all the seams
	for i in 28: var x := -X + 0.25 + i * 0.5; var cut := r.randf_range(-3.0, 3.0); var c := BOARD.lerp(BOARD2, r.randf()); _b(m, x - 0.25, x + 0.25, -0.19, 0.0, -Z, cut, c, 0.0); _b(m, x - 0.25, x + 0.25, -0.19, 0.0, cut, Z, c.darkened(0.05), 0.0)
	for k in 14: # logs, lying one on the other, with the windows left out
		var y := 0.17 + k * 0.34; var c := LOG if k % 2 == 0 else LOG2
		for s: float in [-1.0, 1.0]:
			var x := -X - 0.2
			for q: Array in WINDOWS: if signf(q[0].z) == s and absf(q[3].z) > 0.5 and absf(y - q[0].y) < q[2] + 0.12: _log(m, Vector3(x, y, s * (Z + 0.12)), Vector3(q[0].x - q[1], y, s * (Z + 0.12)), c); x = q[0].x + q[1]
			_log(m, Vector3(x, y, s * (Z + 0.12)), Vector3(X + 0.2, y, s * (Z + 0.12)), c)
			var z := -Z - 0.2
			for q: Array in WINDOWS: if signf(q[0].x) == s and absf(q[3].x) > 0.5 and absf(y - q[0].y) < q[2] + 0.12: _log(m, Vector3(s * (X + 0.12), y, z), Vector3(s * (X + 0.12), y, q[0].z - q[1]), c.darkened(0.05)); z = q[0].z + q[1]
			_log(m, Vector3(s * (X + 0.12), y, z), Vector3(s * (X + 0.12), y, Z + 0.2), c.darkened(0.05))
	for k in 6: var y := EAVES + 0.13 + k * 0.34; var l := Z * (RIDGE - y) / (RIDGE - EAVES); for s: float in [-1.0, 1.0]: _log(m, Vector3(s * (X + 0.12), y, -l - 0.1), Vector3(s * (X + 0.12), y, l + 0.1), LOG.darkened(0.06))
	var slope := atan2(RIDGE - EAVES, Z); var len_ := Vector2(Z, RIDGE - EAVES).length()
	for s: float in [-1.0, 1.0]: m.box(Transform3D(Basis(Vector3.RIGHT, s * slope), Vector3(0, (EAVES + RIDGE) / 2 + 0.24, s * Z / 2)), Vector3(X + 0.2, 0.09, len_ / 2 + 0.3), 0.01, Color("d0a678"))
	for s: float in [-1.0, 1.0]: for i in 12: # the roof from below: boards along the house
		var u := (i + 0.5) / 12.0; m.box(Transform3D(Basis(Vector3.RIGHT, s * slope), Vector3(0, lerpf(EAVES, RIDGE, u) + 0.12, s * Z * (1.0 - u))), Vector3(X + 0.2, 0.09, len_ / 24.0 + 0.01), 0.01, Color("ddb888").lerp(Color("cba272"), r.randf()))
	for x: float in [-6.9, -1.6, 2.6, 6.9]: # beams
		_b(m, x - 0.11, x + 0.11, EAVES - 0.30, EAVES - 0.06, -Z, Z, OAK, 0.03); _b(m, x - 0.09, x + 0.09, EAVES - 0.1, RIDGE - 0.1, -0.09, 0.09, OAK, 0.02)
		for s: float in [-1.0, 1.0]: m.box(Transform3D(Basis(Vector3.RIGHT, s * slope), Vector3(x, (EAVES + RIDGE) / 2 - 0.08, s * Z / 2)), Vector3(0.09, 0.10, len_ / 2), 0.02, OAK)
	_b(m, -X, X, RIDGE - 0.22, RIDGE - 0.02, -0.11, 0.11, OAK, 0.03)
	for q: Array in WINDOWS: # frames, bars and sills
		var n: Vector3 = q[3]; var side := Vector3(absf(n.z), 0, absf(n.x)); var hw: float = q[1]; var hh: float = q[2]; var p: Vector3 = q[0]
		for s: float in [-1.0, 1.0]: m.box(Transform3D(Basis(), p + side * s * (hw + 0.02) - n * 0.02), side * 0.07 + Vector3.UP * (hh + 0.09) + n.abs() * 0.16, 0.02, CREAM); m.box(Transform3D(Basis(), p + Vector3.UP * s * (hh + 0.02) - n * 0.02), side * (hw + 0.09) + Vector3.UP * 0.07 + n.abs() * 0.16, 0.02, CREAM)
		var bars := maxi(1, roundi(hw / 0.65)); for i in bars: if bars > 1 or hw > 0.7: m.box(Transform3D(Basis(), p + side * lerpf(-hw, hw, (i + 1.0) / (bars + 1.0)) - n * 0.10), side * 0.03 + Vector3.UP * hh + n.abs() * 0.03, 0.01, CREAM)
		m.box(Transform3D(Basis(), p - n * 0.10), side * hw + Vector3.UP * 0.03 + n.abs() * 0.03, 0.01, CREAM); m.box(Transform3D(Basis(), p + Vector3.DOWN * (hh + 0.11) + n * 0.10), side * (hw + 0.16) + Vector3.UP * 0.04 + n.abs() * 0.16, 0.02, OAK)
	for q: Array in [WINDOWS[0], WINDOWS[2]]: # curtains
		var n: Vector3 = q[3]; var side := Vector3(absf(n.z), 0, absf(n.x)); m.of(MK.CLOTH); for s: float in [-1.0, 1.0]: for i in 4: m.cyl(q[0] + side * s * (q[1] + 0.14 + i * 0.11) + n * 0.14 + Vector3.UP * (q[2] + 0.28), q[0] + side * s * (q[1] + 0.10 + i * 0.13) + n * 0.14 + Vector3.DOWN * (q[2] + 0.30), 0.075, 0.09, ROSE.lerp(CREAM, 0.15 + 0.12 * (i % 2)), 7)
		m.of(MK.BRASS).cyl(q[0] - side * (q[1] + 0.7) + n * 0.14 + Vector3.UP * (q[2] + 0.31), q[0] + side * (q[1] + 0.7) + n * 0.14 + Vector3.UP * (q[2] + 0.31), 0.03, 0.03, BRASS, 6).of(MK.WOOD)
	return m
static func panes() -> MK:
	var m := MK.new().of(MK.GLASS); for q: Array in WINDOWS: var n: Vector3 = q[3]; m.box(Transform3D(Basis(), q[0] - n * 0.24), Vector3(absf(n.z), 0, absf(n.x)) * (q[1] + 0.06) + Vector3.UP * (q[2] + 0.06) + n.abs() * 0.05, 0.004, PANE, PANE_GLOW)
	return m

# ---------------------------------------------------------------- the loft, and the stairs up to it
static func loft() -> MK:
	var m := MK.new().of(MK.WOOD); var r := RandomNumberGenerator.new(); r.seed = 5
	for i in 19: var z := -Z + 0.25 + i * 0.5; var end := EDGE + 0.06; _b(m, -X, end if z < 3.9 else -5.0, LOFT - 0.14, LOFT, z - 0.25, minf(z + 0.25, 3.9 if z < 3.9 else Z), BOARD.lerp(LOG, r.randf_range(0.2, 0.8)), 0.0)
	for i in 4: _b(m, -X, -5.0, LOFT - 0.14, LOFT, 3.9 + i * 0.4, 4.3 + i * 0.4, BOARD.lerp(LOG, r.randf()), 0.0)
	for i in 19: var z := -Z + 0.25 + i * 0.5; _b(m, EDGE - 0.12, EDGE - 0.02, 0.0, LOFT - 0.12, z - 0.24, minf(z + 0.24, 3.9), SAGE if i % 2 else SAGE.lerp(SAGE2, 0.5), 0.02)      # painted boards behind everything
	_b(m, EDGE - 0.06, EDGE + 0.07, LOFT - 0.26, LOFT + 0.02, -Z, 3.9, OAK, 0.03)
	for z: float in [-5.35, -4.25, -0.62, 3.8]: _b(m, EDGE - 0.02, EDGE + 0.12, 0.0, LOFT - 0.2, z - 0.09, z + 0.09, OAK, 0.02)
	for i in 12: # stairs, with drawers in their side
		var x := -1.4 - i * 0.3; var h := (i + 1) * LOFT / 12.0; _b(m, x - 0.3, x, 0.0, h - 0.05, 3.98, Z, CREAM.darkened(0.03 * (i % 2)), 0.0); _b(m, x - 0.31, x + 0.03, h - 0.06, h, 3.92, Z, OAK.lightened(0.10), 0.01)
		if i % 3 == 2: _b(m, x - 0.28, x + 0.55, 0.10, h - 0.42, 3.90, 3.99, CREAM.darkened(0.10), 0.02); m.of(MK.BRASS).ball(Vector3(x + 0.13, (h - 0.32) / 2, 3.87), Vector3.ONE * 0.045, BRASS, 7).of(MK.WOOD)
	for i in 19: var z := -5.4 + i * 0.5; if z < 0.1 or z > 1.6: _b(m, EDGE - 0.03, EDGE + 0.03, LOFT, LOFT + 0.85, z - 0.03, z + 0.03, CREAM, 0.01)
	for q: Array in [[-Z, 0.1], [1.5, 3.9]]: _b(m, EDGE - 0.06, EDGE + 0.06, LOFT + 0.82, LOFT + 0.92, q[0], q[1], OAK, 0.03)
	for i in 6: var x := -5.0 + i * 0.32; _b(m, x - 0.03, x + 0.03, LOFT - 0.1, LOFT + 0.85, 3.86, 3.92, CREAM, 0.01)
	_b(m, -5.03, EDGE, LOFT + 0.82, LOFT + 0.92, 3.83, 3.95, OAK, 0.03)
	m.box(Transform3D(Basis(Vector3.BACK, atan2(LOFT, 3.6) * -1.0), Vector3(-3.2, LOFT / 2 + 0.88, 3.89)), Vector3(2.25, 0.05, 0.06), 0.02, OAK); for i in 7: var x := -1.5 - i * 0.55; var h := (-1.4 - x) / 3.6 * LOFT; _b(m, x - 0.03, x + 0.03, h, h + 0.88, 3.86, 3.92, CREAM, 0.01)
	return m
static func _books(m: MK, x0: float, x1: float, y: float, z: float, along_x: bool, seed_: int, deep := 0.24) -> void:
	var r := RandomNumberGenerator.new(); r.seed = seed_; var u := x0; var cols := [ROSE, TEAL, MUSTARD, CREAM, SAGE2, NIGHT, Color("8c4a5e"), Color("d98a5a")]
	while u < x1 - 0.08:
		var t := r.randf_range(0.06, 0.12); var h := r.randf_range(0.24, 0.36); var c: Color = cols[r.randi() % cols.size()]; if r.randf() < 0.12: u += 0.1; continue
		if along_x: _b(m, u, u + t - 0.01, y, y + h, z - deep / 2, z + deep / 2, c, 0.01)
		else: _b(m, z - deep / 2, z + deep / 2, y, y + h, u, u + t - 0.01, c, 0.01)
		u += t

# ---------------------------------------------------------------- fireplace, shelves, TV
static func hearth() -> MK:
	var m := MK.new().of(MK.STONE); var r := RandomNumberGenerator.new(); r.seed = 9
	for q: Array in [[0.0, 2.5, -0.5, 0.22], [0.0, 2.5, 1.38, 2.1], [1.18, 2.5, 0.22, 1.38]]: # stones round the fire
		var y: float = q[0]; while y < q[1] - 0.05:
			var h := minf(r.randf_range(0.20, 0.30), q[1] - y); var z: float = q[2]
			while z < q[3] - 0.05:
				var l := minf(r.randf_range(0.26, 0.48), q[3] - z); if q[3] - z - l < 0.12: l = q[3] - z
				_b(m, EDGE + 0.02, -2.84 + r.randf_range(-0.03, 0.04), y, y + h - 0.02, z, z + l - 0.02, STONE.lerp(STONE2, r.randf()).lerp(Color("a07a66"), 0.25 * r.randf()), 0.05); z += l
			y += h
	_b(m, EDGE, EDGE + 0.10, 0.0, 1.2, 0.2, 1.4, Color("3b2b2a"), 0.0); _b(m, EDGE + 0.1, -2.35, 0.0, 0.10, -0.35, 1.95, STONE2.darkened(0.12), 0.03)
	_b(m, -4.3, -3.28, LOFT, 5.9, 0.22, 1.38, STONE.lerp(STONE2, 0.4), 0.05); for i in 9: _b(m, -4.34 + 0.02 * (i % 2), -3.24, LOFT + 0.1 + i * 0.36, LOFT + 0.32 + i * 0.36, 0.18, 1.42, STONE.lerp(STONE2, r.randf()), 0.05)
	m.of(MK.WOOD); _b(m, EDGE, -2.62, 1.50, 1.68, -0.62, 2.22, OAK.lightened(0.06), 0.03)
	for i in 3: m.cyl(Vector3(-3.05, 0.22 + 0.12 * (i / 2), 0.40), Vector3(-3.02, 0.22 + 0.12 * (i / 2), 1.20), 0.085, 0.085, OAK.darkened(0.25), 8)
	for i in 9: m.cyl(Vector3(-3.36, 0.14 + 0.19 * (i / 3), 2.42 + 0.21 * (i % 3)), Vector3(-2.90, 0.14 + 0.19 * (i / 3), 2.42 + 0.21 * (i % 3)), 0.095, 0.095, LOG2.lerp(OAK, r.randf() * 0.6), 8)      # firewood
	_b(m, EDGE, -2.86, 0.74, 0.80, 2.24, 3.7, OAK, 0.01); _b(m, EDGE, -2.96, 1.24, 1.30, 2.24, 3.7, OAK, 0.01); _b(m, EDGE, -2.96, 1.74, 1.80, 2.24, 3.7, OAK, 0.01); m.of(MK.PLAIN); _books(m, 2.3, 3.65, 0.80, -3.16, false, 21); _books(m, 2.3, 3.0, 1.30, -3.18, false, 22); m.of(MK.WOOD)
	for i in 5: _b(m, EDGE, -2.98, 0.42 * i + 0.02, 0.42 * i + 0.08, -5.42, -4.32, OAK, 0.01)      # the tall shelf beside the TV
	_b(m, EDGE, -2.96, 0.0, 2.2, -4.36, -4.28, OAK, 0.01); m.of(MK.PLAIN); for i in 4: _books(m, -5.4, -4.4 - 0.25 * (i % 2), 0.42 * i + 0.08, -3.18, false, 30 + i)
	m.of(MK.WOOD); _b(m, EDGE, -2.86, 0.06, 0.50, -4.15, -0.75, OAK.lightened(0.12), 0.03); for i in 4: _b(m, -2.88, -2.83, 0.12, 0.44, -4.08 + i * 0.84, -3.32 + i * 0.84, OAK.lightened(0.22), 0.02); m.of(MK.BRASS).ball(Vector3(-2.80, 0.28, -3.70 + i * 0.84), Vector3.ONE * 0.04, BRASS, 7).of(MK.WOOD)
	m.of(MK.IRON); _b(m, -3.38, -3.28, 0.56, 2.44, -4.06, -0.94, Color("23232b"), 0.02); _b(m, -3.30, -3.05, 0.50, 0.55, -2.9, -2.1, Color("23232b"), 0.01)
	return m
static func sofa() -> MK:
	var m := MK.new().of(MK.KNIT) # a rug with a border and roses, and a round one of sheepskin by the fire
	_b(m, -2.65, 0.95, 0.0, 0.06, -4.35, -0.65, ROSE.darkened(0.08), 0.0); _b(m, -2.45, 0.75, 0.03, 0.075, -4.15, -0.85, CREAM, 0.0); _b(m, -2.30, 0.60, 0.05, 0.09, -4.0, -1.0, TEAL.lerp(NIGHT, 0.35), 0.0)
	for i in 3: for j in 3: var c := Vector2(-1.75 + i * 0.9, -3.45 + j * 0.95); for k in 4: var a := k * PI / 2 + PI / 4; _b(m, c.x + cos(a) * 0.2 - 0.11, c.x + cos(a) * 0.2 + 0.11, 0.06, 0.105, c.y + sin(a) * 0.2 - 0.11, c.y + sin(a) * 0.2 + 0.11, CREAM if (i + j) % 2 else MUSTARD, 0.0)
	m.of(MK.FUR); for i in 9: var a := i * TAU / 9.0; m.ball(Vector3(-1.72 + cos(a) * 0.36, 0.03, 0.85 + sin(a) * 0.36), Vector3(0.38, 0.07, 0.38), Color("f6efe2"), 12)
	m.of(MK.CLOTH); var c := TEAL # the couch: room for four, or for one who lies down
	_b(m, 0.72, 1.85, 0.10, 0.34, -4.25, -0.75, c.darkened(0.12), 0.08); _b(m, 1.50, 1.92, 0.12, 1.02, -4.30, -0.70, c.darkened(0.04), 0.14); for s: float in [-4.32, -0.98]: _b(m, 0.70, 1.88, 0.12, 0.66, s, s + 0.30, c.darkened(0.06), 0.12)
	for i in 4: _b(m, 0.70, 1.52, 0.32, 0.46, -4.00 + i * 0.755, -3.27 + i * 0.755, c.lightened(0.06 if i % 2 else 0.10), 0.07); m.box(Transform3D(Basis(Vector3.BACK, 0.20), Vector3(1.44, 0.72, -3.635 + i * 0.755)), Vector3(0.10, 0.24, 0.35), 0.09, c.lightened(0.03 if i % 2 else 0.08))
	m.of(MK.KNIT); for q: Array in [[Vector3(1.22, 0.62, -3.86), MUSTARD, 0.3], [Vector3(1.24, 0.62, -1.12), ROSE, -0.3], [Vector3(1.28, 0.62, -2.05), CREAM, 0.1]]: m.box(Transform3D(Basis(Vector3.UP, q[2]) * Basis(Vector3.BACK, 0.35), q[0]), Vector3(0.09, 0.19, 0.20), 0.08, q[1])
	for i in 7: _b(m, 0.66, 1.94, 0.34 if i < 1 else 0.44, 0.40 if i < 1 else 0.49, -3.22 + i * 0.09, -3.14 + i * 0.09, [ROSE, CREAM, MUSTARD][i % 3], 0.0)      # a throw over it
	m.of(MK.WOOD).lathe([Vector2(0.01, 0.36), Vector2(0.52, 0.36), Vector2(0.55, 0.40), Vector2(0.52, 0.44), Vector2(0.01, 0.44)], Transform3D(Basis().scaled(Vector3(0.9, 1, 1.3)), Vector3(-0.95, 0, -2.5)), OAK.lightened(0.10), 24); for k in 4: var a := k * PI / 2 + PI / 4; m.cyl(Vector3(-0.95 + cos(a) * 0.34, 0.0, -2.5 + sin(a) * 0.5), Vector3(-0.95 + cos(a) * 0.30, 0.38, -2.5 + sin(a) * 0.44), 0.035, 0.045, OAK, 7)
	m.of(MK.CLOTH); var a0 := Vector3(-0.65, 0, 1.75); c = MUSTARD # the armchair by the fire
	_b(m, a0.x - 0.45, a0.x + 0.45, 0.10, 0.34, a0.z - 0.46, a0.z + 0.46, c.darkened(0.14), 0.08); _b(m, a0.x - 0.42, a0.x + 0.22, 0.32, 0.46, a0.z - 0.31, a0.z + 0.31, c.lightened(0.08), 0.06); _b(m, a0.x + 0.22, a0.x + 0.50, 0.12, 1.16, a0.z - 0.46, a0.z + 0.46, c, 0.13); for s: float in [-0.52, 0.30]: _b(m, a0.x - 0.42, a0.x + 0.40, 0.12, 0.64, a0.z + s, a0.z + s + 0.22, c.darkened(0.06), 0.09)
	m.of(MK.KNIT).ball(Vector3(-1.75, 0.18, 2.95), Vector3(0.36, 0.20, 0.36), ROSE.lerp(CREAM, 0.25), 14)      # a pouf
	m.of(MK.WOOD); _b(m, -2.62, 1.42, 0.0, 0.36, -Z, -4.92, CREAM.darkened(0.06), 0.02); for i in 4: _b(m, -2.55 + i * 1.0, -1.65 + i * 1.0, 0.07, 0.30, -4.93, -4.89, CREAM.darkened(0.14), 0.02) # the seat in the window
	m.of(MK.CLOTH); for i in 3: _b(m, -2.58 + i * 1.33, -1.28 + i * 1.33, 0.36, 0.46, -Z + 0.02, -4.94, SAGE.lightened(0.10 + 0.05 * (i % 2)), 0.05)
	m.of(MK.KNIT).ball(Vector3(-2.32, 0.62, -5.18), Vector3(0.22, 0.18, 0.13), ROSE, 11).ball(Vector3(1.10, 0.62, -5.18), Vector3(0.22, 0.18, 0.13), MUSTARD, 11)
	m.of(MK.BRASS).cyl(Vector3(2.0, 0.0, 0.05), Vector3(2.0, 1.62, 0.05), 0.030, 0.026, BRASS, 7).cyl(Vector3(2.0, 0.0, 0.05), Vector3(2.0, 0.05, 0.05), 0.20, 0.17, BRASS.darkened(0.1), 14).of(MK.CLOTH).lathe([Vector2(0.34, 1.44), Vector2(0.20, 1.86)], Transform3D(Basis(), Vector3(2.0, 0, 0.05)), Color("ffe2ae"), 18, 0.9)
	return m
static func tree() -> MK: # a small one from the woods, in its best clothes
	var m := MK.new().of(MK.WOOD).cyl(Vector3(2.35, 0, -4.72), Vector3(2.35, 0.4, -4.72), 0.07, 0.06, OAK, 8).of(MK.CLOTH).cyl(Vector3(2.35, 0, -4.72), Vector3(2.35, 0.22, -4.72), 0.24, 0.27, ROSE, 14).of(MK.NEEDLE); var h := 0.42
	for k in 5: var r := 0.68 - k * 0.12; m.lathe([Vector2(0.04, h + 0.16), Vector2(r, h - 0.04), Vector2(r * 0.55, h + 0.24), Vector2(0.02, h + 0.55)], Transform3D(Basis(), Vector3(2.35, 0, -4.72)), Color("3c6f52").lightened(0.03 * k), 22, 0, 0, 7, 0.07); h += 0.32
	m.of(MK.GLASS); for i in 26: var u := i / 26.0; var a := i * 2.4; var r := lerpf(0.64, 0.12, u); m.ball(Vector3(2.35 + cos(a) * r, 0.46 + u * 1.45, -4.72 + sin(a) * r), Vector3.ONE * 0.045, [Color("ffd36b"), Color("ff8f6b"), Color("8fd6ff"), Color("ff9ec2"), Color("fff2c8")][i % 5], 6, 1.6)
	for k in 5: var a := PI / 2 + k * TAU / 5; m.cyl(Vector3(2.35, 2.28, -4.72), Vector3(2.35 + cos(a) * 0.16, 2.28 + sin(a) * 0.16, -4.72), 0.05, 0.01, Color("ffd873"), 6, 1.8)
	m.of(MK.PLAIN); for q: Array in [[1.72, -4.60, 0.17, TEAL, CREAM], [2.05, -4.10, 0.14, MUSTARD, ROSE], [2.72, -4.12, 0.18, ROSE, CREAM]]: _b(m, q[0] - q[2], q[0] + q[2], 0.0, q[2] * 1.6, q[1] - q[2], q[1] + q[2], q[3], 0.01); _b(m, q[0] - 0.03, q[0] + 0.03, 0.0, q[2] * 1.65, q[1] - q[2] - 0.01, q[1] + q[2] + 0.01, q[4], 0.0); _b(m, q[0] - q[2] - 0.01, q[0] + q[2] + 0.01, 0.0, q[2] * 1.65, q[1] - 0.03, q[1] + 0.03, q[4], 0.0)
	return m

# ---------------------------------------------------------------- kitchen
static func kitchen() -> MK:
	var m := MK.new().of(MK.WOOD); var top := Color("c89a66")
	for i in 5: _b(m, 3.12 + i * 0.64, 3.72 + i * 0.64, 0.10, 0.84, -4.86, -4.80, SAGE.lightened(0.05 * (i % 2)), 0.03); m.of(MK.BRASS).ball(Vector3(3.62 + i * 0.64 - 0.40 * (i % 2), 0.62, -4.76), Vector3.ONE * 0.04, BRASS, 7).of(MK.WOOD)
	_b(m, 3.05, X, 0.0, 0.86, -Z, -4.85, SAGE2, 0.0); _b(m, 3.0, X, 0.86, 0.95, -Z, -4.74, top, 0.02); _b(m, 6.32, X, 0.0, 0.86, -4.85, -3.72, SAGE2, 0.0); _b(m, 6.32, X, 0.0, 0.86, -2.32, -0.95, SAGE2, 0.0); _b(m, 6.20, X, 0.86, 0.95, -4.85, -3.72, top, 0.02); _b(m, 6.20, X, 0.86, 0.95, -2.32, -0.92, top, 0.02)
	for q: Array in [[-4.72, -3.78], [-2.26, -1.02]]: _b(m, 6.26, 6.32, 0.10, 0.80, q[0], q[1], SAGE.lightened(0.04), 0.03); m.of(MK.BRASS).ball(Vector3(6.22, 0.60, q[0] + 0.14), Vector3.ONE * 0.04, BRASS, 7).of(MK.WOOD)
	m.of(MK.GLAZE); _b(m, 4.42, 5.18, 0.92, 0.965, -5.36, -4.86, CREAM, 0.02); _b(m, 4.50, 5.10, 0.93, 0.975, -5.28, -4.94, Color("c9d8dc"), 0.02); m.of(MK.BRASS).tube([Vector3(4.80, 0.95, -5.40), Vector3(4.80, 1.30, -5.40), Vector3(4.80, 1.34, -5.24), Vector3(4.80, 1.22, -5.14)], 0.028, BRASS, 7) # sink and tap
	m.of(MK.GLAZE); var st := Color("b23f3a") # the stove: red, and always a little warm
	_b(m, 6.22, X, 0.08, 0.92, -3.70, -2.34, st, 0.05); m.of(MK.IRON); _b(m, 6.18, X, 0.92, 0.98, -3.72, -2.32, IRON, 0.02); for z: float in [-3.38, -2.68]: m.cyl(Vector3(6.55, 0.98, z), Vector3(6.55, 1.01, z), 0.22, 0.22, IRON.lightened(0.12), 14); _b(m, 6.17, 6.23, 0.20, 0.66, z - 0.27, z + 0.27, IRON.lightened(0.04), 0.03); m.of(MK.BRASS).cyl(Vector3(6.13, 0.74, z - 0.24), Vector3(6.13, 0.74, z + 0.24), 0.022, 0.022, BRASS, 6).of(MK.IRON)
	m.of(MK.GLASS); _b(m, 6.155, 6.20, 0.30, 0.52, -2.86, -2.50, Color("ff9a4a"), 0.0, 1.3); m.of(MK.IRON); _b(m, 6.45, X, 2.0, 2.2, -3.6, -2.44, IRON.lightened(0.10), 0.03); _b(m, 6.62, X, 2.2, 4.4, -3.3, -2.74, IRON.lightened(0.08), 0.03)
	m.of(MK.GLAZE); var mint := Color("a9d3c4"); _b(m, 6.18, X - 0.02, 0.06, 1.92, -0.90, 0.12, mint, 0.12); _b(m, 6.14, 6.20, 0.12, 1.22, -0.86, 0.08, mint.lightened(0.10), 0.05); _b(m, 6.14, 6.20, 1.28, 1.86, -0.86, 0.08, mint.lightened(0.10), 0.05); m.of(MK.BRASS).cyl(Vector3(6.10, 0.70, -0.74), Vector3(6.10, 1.10, -0.74), 0.022, 0.022, BRASS, 6).cyl(Vector3(6.10, 1.36, -0.74), Vector3(6.10, 1.62, -0.74), 0.022, 0.022, BRASS, 6)
	m.of(MK.WOOD); for y: float in [1.55, 2.0]: _b(m, 6.62, X, y - 0.05, y, -2.24, -0.98, top.darkened(0.08), 0.01)
	_b(m, 3.05, 3.80, 1.55, 1.60, -Z, -5.14, top.darkened(0.08), 0.01); _b(m, 3.05, 3.80, 2.0, 2.05, -Z, -5.14, top.darkened(0.08), 0.01); _b(m, 5.80, X, 1.55, 1.60, -Z, -5.14, top.darkened(0.08), 0.01); _b(m, 5.80, X, 2.0, 2.05, -Z, -5.14, top.darkened(0.08), 0.01)
	for i in 12: for y in 2: _b(m, 3.02 + i * 0.332, 3.34 + i * 0.332, 0.96 + y * 0.2, 1.15 + y * 0.2, -Z + 0.02, -Z + 0.06, CREAM.lerp(Color("8fb4c4"), 0.7 if (i + y) % 2 else 0.12), 0.0)      # tiles
	return m
static func table() -> MK:
	var m := MK.new().of(MK.WOOD); var c := Vector3(4.35, 0, -1.75); m.lathe([Vector2(0.01, 0.70), Vector2(0.80, 0.70), Vector2(0.83, 0.74), Vector2(0.80, 0.78), Vector2(0.01, 0.78)], Transform3D(Basis(), c), OAK.lightened(0.16), 28).cyl(c, c + Vector3.UP * 0.72, 0.13, 0.10, OAK, 10); for k in 4: var a := k * PI / 2 + PI / 4; m.cyl(c + Vector3(cos(a) * 0.46, 0.03, sin(a) * 0.46), c + Vector3(0, 0.22, 0), 0.05, 0.06, OAK, 7)
	m.of(MK.CLOTH); _b(m, c.x - 0.24, c.x + 0.24, 0.78, 0.795, c.z - 0.80, c.z + 0.80, ROSE.lerp(CREAM, 0.1), 0.0); for i in 7: _b(m, c.x - 0.24, c.x + 0.24, 0.785, 0.80, c.z - 0.72 + i * 0.22, c.z - 0.67 + i * 0.22, CREAM, 0.0)
	for k in 4: # four chairs, each with a cushion of its own colour
		var d := Vector3([1.0, -1.0, 0.0, 0.0][k], 0, [0.0, 0.0, 1.0, -1.0][k]); var p := c + d * 1.12; var s := Vector3(absf(d.z), 0, absf(d.x)); m.of(MK.WOOD)
		for i: float in [-1.0, 1.0]: for j: float in [-1.0, 1.0]: m.cyl(p + s * i * 0.20 + d * j * 0.19, p + s * i * 0.19 + d * j * 0.18 + Vector3.UP * (0.40 if j < 0.0 else 1.05), 0.035, 0.032, CREAM.darkened(0.06), 7)
		m.box(Transform3D(Basis(), p + Vector3.UP * 0.40), (s + d.abs()) * 0.24 + Vector3.UP * 0.03, 0.02, CREAM.darkened(0.03)); for i in 2: m.box(Transform3D(Basis(), p + d * 0.18 + Vector3.UP * (0.72 + i * 0.24)), s * 0.20 + d.abs() * 0.022 + Vector3.UP * 0.055, 0.02, CREAM); m.of(MK.CLOTH).box(Transform3D(Basis(), p + Vector3.UP * 0.445), (s + d.abs()) * 0.21 + Vector3.UP * 0.03, 0.028, [TEAL, ROSE, MUSTARD, SAGE][k]); m.of(MK.WOOD)
	m.of(MK.IRON).cyl(c + Vector3.UP * 2.35, c + Vector3.UP * 4.3, 0.016, 0.016, IRON, 5).of(MK.GLAZE).lathe([Vector2(0.44, 2.06), Vector2(0.40, 2.12), Vector2(0.16, 2.34), Vector2(0.06, 2.40)], Transform3D(Basis(), c), TEAL, 20).of(MK.GLASS).ball(c + Vector3.UP * 2.10, Vector3(0.13, 0.13, 0.13), Color("ffe2ae"), 11, 1.3)
	return m

# ---------------------------------------------------------------- up in the loft
static func beds() -> MK:
	var m := MK.new()
	for k in 2: # two big beds, two in each
		var z := -4.2 + k * 2.6; var main_: Color = [ROSE, NIGHT.lerp(TEAL, 0.4)][k]; m.of(MK.WOOD); _b(m, -6.98, -4.70, LOFT + 0.06, LOFT + 0.32, z - 0.92, z + 0.92, OAK.lightened(0.08), 0.03); _b(m, -7.0, -6.88, LOFT, LOFT + 1.05, z - 0.95, z + 0.95, OAK, 0.04); _b(m, -4.74, -4.64, LOFT, LOFT + 0.62, z - 0.95, z + 0.95, OAK, 0.04)
		m.of(MK.CLOTH); _b(m, -6.88, -4.76, LOFT + 0.30, LOFT + 0.48, z - 0.87, z + 0.87, CREAM, 0.05); for s: float in [-0.44, 0.44]: m.box(Transform3D(Basis(Vector3.BACK, 0.18), Vector3(-6.62, LOFT + 0.56, z + s)), Vector3(0.20, 0.07, 0.34), 0.065, Color("fffaf0"))
		m.of(MK.KNIT); for i in 8: for j in 8: var c: Color = [main_, main_.lerp(CREAM, 0.55), CREAM, MUSTARD.lerp(main_, 0.3)][(i * 3 + j * 5 + i * j) % 4]; _b(m, -6.20 + i * 0.18, -6.02 + i * 0.18, LOFT + 0.42, LOFT + 0.545, z - 0.92 + j * 0.23, z - 0.69 + j * 0.23, c, 0.02)
		_b(m, -6.32, -6.18, LOFT + 0.44, LOFT + 0.57, z - 0.92, z + 0.92, CREAM, 0.04)
	m.of(MK.WOOD); _b(m, -6.95, -6.45, LOFT, LOFT + 0.46, -3.12, -2.68, OAK.lightened(0.16), 0.03); m.of(MK.BRASS).cyl(Vector3(-6.7, LOFT + 0.46, -2.9), Vector3(-6.7, LOFT + 0.66, -2.9), 0.05, 0.03, BRASS, 8).of(MK.CLOTH).lathe([Vector2(0.17, LOFT + 0.64), Vector2(0.10, LOFT + 0.86)], Transform3D(Basis(), Vector3(-6.7, 0, -2.9)), Color("ffdca0"), 14, 1.0)
	m.of(MK.KNIT); _b(m, -4.55, -3.62, LOFT, LOFT + 0.05, -4.9, -0.9, SAGE.lerp(CREAM, 0.3), 0.0); for i in 10: _b(m, -4.45, -3.72, LOFT + 0.02, LOFT + 0.06, -4.72 + i * 0.39, -4.58 + i * 0.39, CREAM if i % 2 else MUSTARD.lerp(CREAM, 0.3), 0.0)
	m.of(MK.CLOTH).ball(Vector3(-5.9, LOFT + 0.24, 2.7), Vector3(0.52, 0.30, 0.50), TEAL.lightened(0.05), 16).ball(Vector3(-6.22, LOFT + 0.52, 2.7), Vector3(0.24, 0.36, 0.44), TEAL.lightened(0.10), 13)      # a beanbag, for reading
	m.of(MK.WOOD); for i in 3: _b(m, -6.98, -6.66, LOFT + 0.42 * i, LOFT + 0.42 * i + 0.05, 1.55, 2.12, OAK, 0.01); _b(m, -6.98, -6.66, LOFT, LOFT + 1.2, 1.50, 1.56, OAK, 0.01)
	m.of(MK.PLAIN); for i in 2: _books(m, 1.58, 2.10, LOFT + 0.42 * i + 0.05, -6.82, false, 50 + i)
	m.of(MK.GLASS); for i in 24: var z := -5.3 + i * 0.4; if z < 0.05 or z > 1.55 and z < 3.9: m.ball(Vector3(EDGE + 0.09, LOFT + 0.74 - 0.10 * absf(sin(i * PI / 4.0)), z), Vector3.ONE * 0.042, [Color("ffd36b"), Color("ff9ec2"), Color("8fd6ff"), Color("fff0c0")][i % 4], 6, 1.7)      # fairy lights on the rail
	return m

# ---------------------------------------------------------------- the way in
static func hall() -> MK:
	var m := MK.new().of(MK.WOOD); _b(m, 2.82, 3.98, 0.0, 2.10, Z - 0.06, Z + 0.06, Color("4b7f77"), 0.03); for s: float in [2.76, 4.04]: _b(m, s - 0.07, s + 0.07, 0.0, 2.2, Z - 0.12, Z + 0.06, CREAM, 0.02); _b(m, 2.69, 4.11, 2.12, 2.28, Z - 0.12, Z + 0.06, CREAM, 0.02)
	for q: Array in [[0.18, 0.86], [1.02, 1.92]]: _b(m, 2.98, 3.82, q[0], q[1], Z - 0.10, Z - 0.05, Color("5b9188"), 0.03)
	m.of(MK.BRASS).ball(Vector3(3.80, 1.0, Z - 0.13), Vector3.ONE * 0.05, BRASS, 8)
	m.of(MK.NEEDLE).torus(Vector3(3.4, 1.55, Z - 0.13), 0.20, 0.06, Color("3f6b4a"), 16, 6, 0, 0, Vector3(PI / 2, 0, 0)).of(MK.KNIT); _b(m, 2.80, 4.00, 0.0, 0.05, 4.35, 5.15, Color("8a5f45"), 0.0); for i in 5: _b(m, 2.92 + i * 0.22, 3.04 + i * 0.22, 0.02, 0.06, 4.45, 5.05, CREAM.darkened(0.12), 0.0)
	m.of(MK.WOOD); _b(m, 1.05, 2.55, 1.52, 1.64, Z - 0.08, Z, OAK, 0.02) # four coats on four pegs
	for i in 4: var x := 1.24 + i * 0.37; var c: Color = [Color("c1443c"), Color("3f66b0"), Color("c9728c"), Color("d9a02f")][i]; m.of(MK.BRASS).cyl(Vector3(x, 1.58, Z - 0.05), Vector3(x, 1.60, Z - 0.17), 0.02, 0.02, BRASS, 6).of(MK.KNIT).lathe([Vector2(0.15, 0.92), Vector2(0.14, 1.20), Vector2(0.07, 1.46), Vector2(0.03, 1.50)], Transform3D(Basis().scaled(Vector3(1, 1, 0.62)), Vector3(x, 0, Z - 0.14)), c, 14).of(MK.FUR).torus(Vector3(x, 0.93, Z - 0.14), 0.14, 0.03, Color("f3ead9"), 14, 6, 0, 0, Vector3.ZERO, Vector3(1, 1, 0.62))
	m.of(MK.WOOD); _b(m, 4.9, 6.6, 0.30, 0.38, 5.02, Z, OAK.lightened(0.1), 0.02); for x: float in [5.0, 6.5]: _b(m, x - 0.04, x + 0.04, 0.0, 0.31, 5.06, 5.46, OAK, 0.01)
	m.of(MK.LEATHER); for i in 4: for s: float in [-0.08, 0.08]: var x := 5.2 + i * 0.36 + s; m.cyl(Vector3(x, 0.02, 5.28), Vector3(x, 0.24, 5.30), 0.062, 0.058, [Color("6b4632"), Color("4b4a63"), Color("7a3f3a"), Color("5b6b4a")][i], 8).ball(Vector3(x, 0.05, 5.20), Vector3(0.062, 0.05, 0.10), [Color("6b4632"), Color("4b4a63"), Color("7a3f3a"), Color("5b6b4a")][i], 8)
	m.of(MK.WOOD); for i in 5: _b(m, -1.05, 1.0, 0.44 * i, 0.44 * i + 0.06, 5.12, Z, OAK, 0.01) # books, by the stairs
	for x: float in [-1.08, -0.05, 1.0]: _b(m, x - 0.03, x + 0.03, 0.0, 1.86, 5.12, Z, OAK, 0.01)
	m.of(MK.PLAIN); for i in 4: _books(m, -1.0, -0.12 - 0.2 * (i % 2), 0.44 * i + 0.06, 5.32, true, 60 + i); _books(m, 0.0, 0.92 - 0.25 * ((i + 1) % 2), 0.44 * i + 0.06, 5.32, true, 70 + i)
	for q: Array in [[Vector3(6.15, 0, 1.35), ROSE], [Vector3(6.15, 0, 2.95), TEAL]]: m.of(MK.WOOD).torus(q[0] + Vector3.UP * 0.10, 0.40, 0.10, Color("b98a55"), 24, 8, 0, 0, Vector3.ZERO, Vector3(1, 1.1, 1)).of(MK.CLOTH).ball(q[0] + Vector3.UP * 0.07, Vector3(0.36, 0.09, 0.36), q[1].lerp(CREAM, 0.35), 14)      # two baskets under the window
	m.of(MK.GLAZE); for q: Array in [[Vector3(5.25, 0, 3.9), ROSE], [Vector3(5.65, 0, 3.9), Color("8fb4c4")]]: m.lathe([Vector2(0.15, 0.0), Vector2(0.17, 0.09), Vector2(0.13, 0.09), Vector2(0.11, 0.03), Vector2(0.01, 0.03)], Transform3D(Basis(), q[0]), q[1], 16)
	return m

## Mugs, plates, candles: too small for the light grid.
static func small() -> MK:
	var m := MK.new().of(MK.GLAZE); var mug := func(p: Vector3, c: Color) -> void: m.lathe([Vector2(0.045, 0.0), Vector2(0.055, 0.02), Vector2(0.055, 0.11), Vector2(0.045, 0.11), Vector2(0.040, 0.03)], Transform3D(Basis(), p), c, 12).torus(p + Vector3(0.065, 0.06, 0), 0.030, 0.011, c, 10, 5, 0, 0, Vector3(PI / 2, 0, 0))
	for i in 5: mug.call(Vector3(6.78, 1.55, -2.10 + i * 0.24), [ROSE, TEAL, MUSTARD, CREAM, SAGE][i])
	for i in 4: m.lathe([Vector2(0.01, 0.0), Vector2(0.13, 0.02), Vector2(0.14, 0.035), Vector2(0.01, 0.02)], Transform3D(Basis(), Vector3(6.78, 2.0 + i * 0.03, -1.75)), CREAM if i % 2 else Color("8fb4c4"), 16)
	for i in 3: m.lathe([Vector2(0.07, 0.0), Vector2(0.085, 0.04), Vector2(0.085, 0.20), Vector2(0.06, 0.24), Vector2(0.065, 0.28), Vector2(0.01, 0.29)], Transform3D(Basis(), Vector3(3.22 + i * 0.22, 1.60, -5.32)), [CREAM, ROSE.lerp(CREAM, 0.4), SAGE.lightened(0.2)][i], 14)
	for i in 4: mug.call(Vector3(3.18 + i * 0.18, 2.05, -5.32), [TEAL, CREAM, ROSE, MUSTARD][i]); m.lathe([Vector2(0.06, 0.0), Vector2(0.10, 0.07), Vector2(0.09, 0.07), Vector2(0.05, 0.02)], Transform3D(Basis(), Vector3(6.0 + i * 0.26, 1.60, -5.32)), [MUSTARD, CREAM, TEAL, ROSE][i], 14)
	var kt := Vector3(6.66, -0.06, -5.10)      # the kettle stands beside the stove now: both plates are for cooking
	m.of(MK.IRON).lathe([Vector2(0.10, 1.01), Vector2(0.15, 1.05), Vector2(0.15, 1.13), Vector2(0.07, 1.22), Vector2(0.01, 1.24)], Transform3D(Basis(), kt), Color("3f7f86"), 16).tube([kt + Vector3(-0.11, 1.10, 0), kt + Vector3(-0.21, 1.16, 0), kt + Vector3(-0.25, 1.22, 0)], 0.022, Color("3f7f86"), 6).tube([kt + Vector3(-0.09, 1.20, 0), kt + Vector3(-0.05, 1.34, 0), kt + Vector3(0.05, 1.34, 0), kt + Vector3(0.09, 1.20, 0)], 0.013, IRON, 5)
	m.of(MK.PLAIN); _b(m, 5.96, 6.34, 0.95, 0.98, -5.44, -5.02, OAK.lightened(0.1), 0.01); m.ball(Vector3(6.15, 1.04, -5.22), Vector3(0.11, 0.08, 0.17), Color("c98a4a"), 12) # a loaf
	m.of(MK.GLASS).lathe([Vector2(0.10, 0.95), Vector2(0.11, 1.18), Vector2(0.08, 1.22)], Transform3D(Basis(), Vector3(3.45, 0, -5.12)), Color("d9ecef"), 14).of(MK.PLAIN); for i in 7: m.ball(Vector3(3.45 + 0.05 * cos(i * 2.4), 0.98 + 0.03 * i, -5.12 + 0.05 * sin(i * 2.4)), Vector3(0.05, 0.015, 0.05), Color("b9793f"), 9)
	m.lathe([Vector2(0.01, 0.0), Vector2(0.15, 0.015), Vector2(0.17, 0.035), Vector2(0.01, 0.02)], Transform3D(Basis(), Vector3(-0.95, 0.44, -2.25)), CREAM, 18); for i in 6: m.ball(Vector3(-0.95 + 0.08 * cos(i * 1.05), 0.475 + 0.02 * (i % 2), -2.25 + 0.08 * sin(i * 1.05)), Vector3(0.045, 0.015, 0.045), Color("b9793f"), 9)
	m.of(MK.GLAZE); mug.call(Vector3(-0.72, 0.44, -2.78), ROSE); mug.call(Vector3(-1.10, 0.44, -2.95), CREAM)
	for q: Array in [[Vector3(-2.9, 1.68, -0.35), 0.20], [Vector3(-2.9, 1.68, -0.12), 0.13], [Vector3(-2.9, 1.68, 2.0), 0.18], [Vector3(-0.98, 0.44, -2.62), 0.10], [Vector3(4.35, 0.80, -1.75), 0.20]]: m.of(MK.PLAIN).cyl(q[0], q[0] + Vector3.UP * q[1], 0.035, 0.032, Color("fff3dc"), 9).of(MK.GLASS).ball(q[0] + Vector3.UP * (q[1] + 0.045), Vector3(0.017, 0.038, 0.017), Color("ffc05a"), 7, 2.4)
	for i in 4: var z := 0.02 + i * 0.52; var c: Color = [Color("c1443c"), Color("3f66b0"), Color("c9728c"), Color("d9a02f")][i]; m.of(MK.KNIT).tube([Vector3(-2.58, 1.50, z), Vector3(-2.58, 1.22, z), Vector3(-2.56, 1.10, z + 0.02), Vector3(-2.56, 1.07, z + 0.14)], 0.065, c, 9).of(MK.FUR).cyl(Vector3(-2.58, 1.44, z), Vector3(-2.58, 1.54, z), 0.078, 0.078, Color("f6efe2"), 10)      # four stockings
	m.of(MK.NEEDLE); for i in 26: var u := i / 25.0; m.ball(Vector3(-2.60, 1.66 - 0.10 * absf(sin(u * PI * 4.0)), lerpf(-0.6, 2.2, u)), Vector3(0.055, 0.05, 0.07), Color("3f6b4a").lightened(0.05 * (i % 3)), 7)
	m.of(MK.GLASS); for i in 9: var u := (i + 0.5) / 9.0; m.ball(Vector3(-2.55, 1.62 - 0.10 * absf(sin(u * PI * 4.0)), lerpf(-0.6, 2.2, u)), Vector3.ONE * 0.026, Color("ffd36b"), 6, 1.8)
	m.of(MK.WOOD).torus(Vector3(-2.84, 2.08, 0.80), 0.22, 0.035, OAK, 22, 7, 0, 0, Vector3(0, 0, PI / 2)).of(MK.PLAIN).cyl(Vector3(-2.86, 2.08, 0.80), Vector3(-2.83, 2.08, 0.80), 0.20, 0.20, CREAM, 20).cyl(Vector3(-2.82, 2.08, 0.80), Vector3(-2.82, 2.20, 0.84), 0.010, 0.008, IRON, 5).cyl(Vector3(-2.82, 2.08, 0.80), Vector3(-2.82, 2.03, 0.90), 0.012, 0.010, IRON, 5)      # a clock that is never in a hurry
	return m
