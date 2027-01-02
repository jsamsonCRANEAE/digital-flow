class_name CarriageBuild
extends RefCounted
## How the railway carriage is made from the inside: benches by wide windows, tables, nets for luggage, a stove, and a little platform at the end.
## Measured from the middle of its floor. x is the way it goes, the rails are under z = 0, and the sea will be on the side of -z.

const X := 6.5; const Z := 1.9; const TOP := 2.42; const RIDGE := 2.86; const END := -8.35      # half the room, where the walls end, how high the middle of the roof is, and the end of the platform outside
const WIDE := 1.42; const TALL := 0.72; const MID := 1.47; const AT := [-4.1, 0.0, 4.1]              # the windows: three on each side. The same numbers are in rt.gdshaderinc (cab_sun)
const DOOR := 2.05                       # the way out, on the side of the platforms
const WOOD := Color("8f5a38"); const WOOD2 := Color("a46b44"); const PALE := Color("e9d3a8"); const CREAM := Color("f5e9cf"); const PLUSH := Color("a5383c"); const PLUSH2 := Color("2f6a5e"); const BRASS := Color("e3b455"); const IRON := Color("35363f"); const NIGHT := Color("35477a"); const ROSE := Color("c9605f"); const MUSTARD := Color("dfa23c")
const LAMPS := [-4.2, 0.0, 4.2]
## Benches: the middle of each, which way you look, and its colour.
const BENCH := [[-5.30, -1.0, 1.0], [-2.90, -1.0, -1.0], [-5.30, 1.0, 1.0], [-2.90, 1.0, -1.0], [-1.20, 1.0, 1.0], [1.20, 1.0, -1.0], [3.00, -1.0, 1.0], [5.40, -1.0, -1.0]]
const TABLES := [[-4.10, -1.0], [-4.10, 1.0], [0.0, 1.0], [4.20, -1.0]]

static func _b(m: MK, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color, r := 0.02, glow := 0.0) -> MK: return HouseBuild._b(m, x0, x1, y0, y1, z0, z1, c, r, glow)
static func roof(z: float) -> float: return RIDGE - (RIDGE - TOP) * pow(absf(z) / Z, 2.0)
## What it is called, how it is made, how large the cubes are, and whether the light grid should know it.
static func parts() -> Array: return [["cab_shell", shell, 0.0625, true], ["cab_ends", ends, 0.0625, true], ["cab_seats", seats, 0.0625, true], ["cab_tables", tables, 0.05, true], ["cab_nets", nets, 0.05, false], ["cab_stove", stove, 0.05, true], ["cab_small", small, 0.03125, false]]

static func shell() -> MK:
	var m := MK.new().of(MK.WOOD); var r := RandomNumberGenerator.new(); r.seed = 7
	for i in 10: var z := -Z + 0.19 + i * 0.38; var cut := r.randf_range(-3.0, 3.0); var c := WOOD2.lerp(WOOD, r.randf()).lightened(0.10); _b(m, -X, cut, -0.16, 0.0, z - 0.19, z + 0.19, c, 0.0); _b(m, cut, X, -0.16, 0.0, z - 0.19, z + 0.19, c.darkened(0.05), 0.0)
	m.of(MK.KNIT); _b(m, -5.625, 5.875, -0.14, 0.05, -0.5625, 0.5625, PLUSH.darkened(0.18), 0.0); _b(m, -5.5, 5.75, -0.14, 0.055, -0.4375, 0.4375, MUSTARD.darkened(0.12), 0.0); _b(m, -5.4375, 5.6875, -0.14, 0.06, -0.375, 0.375, PLUSH.darkened(0.10), 0.0); for i in 15: _b(m, -5.25 + i * 0.75, -5.0 + i * 0.75, -0.14, 0.062, -0.125, 0.125, CREAM if i % 2 else MUSTARD, 0.0)
	m.of(MK.WOOD)
	for s: float in [-1.0, 1.0]: # the long walls: panels below, windows in the middle, painted boards above
		var z0 := s * Z if s > 0.0 else -Z - 0.14; var z1 := s * Z + 0.14 if s > 0.0 else -Z
		_b(m, -X, X, 0.0, MID - TALL, z0, z1, WOOD, 0.0); _b(m, -X, X, MID + TALL, TOP + 0.1, z0, z1, CREAM, 0.0); var x := -X
		for c: float in AT + [X + WIDE]: if c - WIDE > x: _b(m, x, c - WIDE, MID - TALL, MID + TALL, z0, z1, CREAM.darkened(0.04), 0.0); x = c + WIDE
		var inz := s * (Z - 0.03); for i in 22: var q := -X + 0.3 + i * 0.59; if not (s < 0.0 and absf(q - DOOR) < 0.62): _b(m, q - 0.25, q + 0.25, 0.12, MID - TALL - 0.14, inz - 0.025, inz + 0.025, WOOD2, 0.012)
		_b(m, -X, X, 0.0, 0.10, s * (Z - 0.05) - 0.03, s * (Z - 0.05) + 0.03, WOOD.darkened(0.2), 0.01); _b(m, -X, X, TOP - 0.04, TOP + 0.05, s * (Z - 0.05) - 0.05, s * (Z - 0.05) + 0.05, WOOD, 0.01)
		for c: float in AT: # a frame, two bars, a sill you can lean on, and curtains drawn aside
			for q: float in [-1.0, 1.0]: _b(m, c + q * WIDE - 0.06, c + q * WIDE + 0.06, MID - TALL - 0.06, MID + TALL + 0.06, s * (Z - 0.02) - 0.07, s * (Z - 0.02) + 0.07, WOOD2, 0.02); _b(m, c + q * 0.70 - 0.028, c + q * 0.70 + 0.028, MID - TALL, MID + TALL, s * (Z + 0.05) - 0.03, s * (Z + 0.05) + 0.03, WOOD2, 0.0)
			_b(m, c - WIDE - 0.06, c + WIDE + 0.06, MID + TALL - 0.02, MID + TALL + 0.09, s * (Z - 0.02) - 0.07, s * (Z - 0.02) + 0.07, WOOD2, 0.02); _b(m, c - WIDE - 0.10, c + WIDE + 0.10, MID - TALL - 0.09, MID - TALL + 0.01, s * (Z - 0.07) - 0.12, s * (Z - 0.07) + 0.12, WOOD2.lightened(0.06), 0.02); _b(m, c - WIDE, c + WIDE, MID + 0.23, MID + 0.275, s * (Z + 0.05) - 0.03, s * (Z + 0.05) + 0.03, WOOD2, 0.0)
			m.of(MK.BRASS).cyl(Vector3(c - WIDE - 0.10, MID + TALL + 0.02, s * (Z - 0.13)), Vector3(c + WIDE + 0.10, MID + TALL + 0.02, s * (Z - 0.13)), 0.022, 0.022, BRASS, 6).of(MK.CLOTH); for q: float in [-1.0, 1.0]: for k in 3: m.cyl(Vector3(c + q * (WIDE - 0.02 - k * 0.085), MID + TALL + 0.01, s * (Z - 0.13)), Vector3(c + q * (WIDE + 0.03 - k * 0.055), MID - TALL + 0.10, s * (Z - 0.12)), 0.045, 0.055, PLUSH2.lerp(CREAM, 0.10 + 0.12 * (k % 2)), 7)
			m.of(MK.WOOD)
	for i in 14: # a rounded ceiling of narrow boards, with ribs
		var z := -Z + (i + 0.5) * Z * 2.0 / 14.0; var sl := atan(2.0 * (RIDGE - TOP) * z / (Z * Z)); m.box(Transform3D(Basis(Vector3.RIGHT, sl), Vector3(0, roof(z) + 0.09, z)), Vector3(X, 0.09, Z / 14.0 + 0.012), 0.004, CREAM.lerp(PALE, r.randf() * 0.6))
	_b(m, -X, X, RIDGE + 0.02, RIDGE + 0.24, -0.5, 0.5, PALE, 0.0)      # and something behind the seam in the middle
	for x: float in [-6.3, -2.05, 2.05, 6.3]: for i in 10: var z := -Z + (i + 0.5) * Z / 5.0; var sl := atan(2.0 * (RIDGE - TOP) * z / (Z * Z)); m.box(Transform3D(Basis(Vector3.RIGHT, sl), Vector3(x, roof(z) - 0.03, z)), Vector3(0.07, 0.05, Z / 10.0 + 0.02), 0.01, WOOD)
	# the door to the platform
	m.of(MK.GLAZE); _b(m, DOOR - 0.46, DOOR + 0.46, 0.02, 2.14, -Z - 0.02, -Z + 0.06, PLUSH2, 0.02); m.of(MK.WOOD); for q: float in [-0.50, 0.50]: _b(m, DOOR + q - 0.05, DOOR + q + 0.05, 0.0, 2.22, -Z - 0.02, -Z + 0.10, WOOD2, 0.02); _b(m, DOOR - 0.55, DOOR + 0.55, 2.14, 2.25, -Z - 0.02, -Z + 0.10, WOOD2, 0.02); m.of(MK.BRASS).ball(Vector3(DOOR + 0.34, 1.02, -Z + 0.11), Vector3.ONE * 0.05, BRASS, 8); _b(m, DOOR - 0.30, DOOR + 0.30, 0.14, 0.34, -Z + 0.05, -Z + 0.08, BRASS, 0.0)
	return m

static func ends() -> MK: # the two walls across, and the little platform in the open
	var m := MK.new().of(MK.WOOD)
	for z: float in [-1.0, 1.0]: _b(m, -X - 0.12, -X, 0.0, RIDGE, z * 0.55 if z > 0.0 else -Z - 0.1, Z + 0.1 if z > 0.0 else -0.55, CREAM, 0.0); _b(m, -X - 0.02, -X + 0.03, 0.10, 0.72, 0.66 if z > 0.0 else -1.78, 1.78 if z > 0.0 else -0.66, WOOD2, 0.01); _b(m, -X - 0.14, -X + 0.06, 0.0, 2.16, z * 0.55 - 0.06, z * 0.55 + 0.06, WOOD2, 0.02)
	_b(m, -X - 0.12, -X, 2.10, RIDGE, -0.6, 0.6, CREAM, 0.0); _b(m, -X - 0.14, -X + 0.06, 2.06, 2.20, -0.61, 0.61, WOOD2, 0.02)
	_b(m, X, X + 0.12, 0.0, RIDGE, -Z - 0.1, Z + 0.1, CREAM, 0.0); _b(m, X - 0.03, X + 0.02, 0.10, 0.72, -1.78, 1.78, WOOD2, 0.01); m.of(MK.GLAZE); _b(m, X - 0.07, X + 0.02, 0.02, 2.06, -0.46, 0.46, NIGHT, 0.02); m.of(MK.BRASS).torus(Vector3(X - 0.07, 1.52, 0), 0.24, 0.03, BRASS, 22, 7, 0, 0, Vector3(0, 0, PI / 2)).of(MK.GLASS).cyl(Vector3(X - 0.08, 1.52, 0), Vector3(X - 0.05, 1.52, 0), 0.22, 0.22, Color("ffdc9a"), 20, 0.7); m.of(MK.BRASS).ball(Vector3(X - 0.11, 1.0, 0.34), Vector3.ONE * 0.045, BRASS, 7); m.of(MK.WOOD); for z: float in [-0.52, 0.52]: _b(m, X - 0.09, X + 0.02, 0.0, 2.14, z - 0.05, z + 0.05, WOOD2, 0.02); _b(m, X - 0.09, X + 0.02, 2.06, 2.18, -0.57, 0.57, WOOD2, 0.02)
	# outside
	for i in 9: var z := -1.28 + i * 0.32; _b(m, END, -X - 0.10, -0.13, 0.0, z - 0.155, z + 0.155, WOOD.lightened(0.05 * (i % 2)), 0.0)
	m.of(MK.IRON); for i in 13: var z := -1.38 + i * 0.23; _b(m, END, END + 0.05, 0.0, 0.94, z - 0.02, z + 0.02, IRON, 0.0)
	for s: float in [-1.40, 1.40]: for i in 9: var x := END + 0.05 + i * 0.21; _b(m, x - 0.02, x + 0.02, 0.0, 0.94, s - 0.02, s + 0.02, IRON, 0.0); _b(m, END, END + 0.07, 0.0, 2.40, s - 0.035, s + 0.035, IRON, 0.0)
	m.of(MK.BRASS); _b(m, END - 0.02, END + 0.07, 0.93, 1.01, -1.44, 1.44, BRASS, 0.02); for s: float in [-1.40, 1.40]: _b(m, END, -X - 0.1, 0.93, 1.01, s - 0.045, s + 0.045, BRASS, 0.02)
	m.of(MK.IRON).cyl(Vector3(END + 0.30, 0.0, 1.05), Vector3(END + 0.30, 1.05, 1.05), 0.035, 0.035, IRON, 7).torus(Vector3(END + 0.30, 1.07, 1.05), 0.20, 0.028, RED_, 20, 6); for i in 4: var a := i * PI / 2; m.cyl(Vector3(END + 0.30, 1.07, 1.05), Vector3(END + 0.30 + cos(a) * 0.19, 1.07, 1.05 + sin(a) * 0.19), 0.018, 0.018, RED_, 5)      # the brake, painted red so that nobody forgets it
	m.of(MK.WOOD); for i in 10: var z := -1.45 + (i + 0.5) * 0.29; _b(m, END - 0.12, -X - 0.10, 2.42 - 0.16 * pow(z / 1.45, 2.0), 2.50 - 0.16 * pow(z / 1.45, 2.0), z - 0.15, z + 0.15, CREAM.darkened(0.08), 0.0); m.of(MK.SNOWY); _b(m, END - 0.16, -X - 0.05, 2.52 - 0.16 * pow(z / 1.45, 2.0), 2.64 - 0.16 * pow(z / 1.45, 2.0), z - 0.16, z + 0.16, G.SNOW, 0.02); m.of(MK.WOOD)
	m.of(MK.IRON).cyl(Vector3(-7.4, 2.42, 0), Vector3(-7.4, 2.22, 0), 0.015, 0.015, IRON, 5).cyl(Vector3(-7.4, 2.16, 0), Vector3(-7.4, 2.23, 0), 0.12, 0.05, IRON, 10).of(MK.GLASS).ball(Vector3(-7.4, 2.08, 0), Vector3(0.08, 0.10, 0.08), Color("ffd98e"), 10, 1.4); return m
const RED_ := Color("c0392f")

static func seats() -> MK:
	var m := MK.new()
	for i in BENCH.size(): # for two each, face to face
		var q: Array = BENCH[i]; var x: float = q[0]; var s: float = q[1]; var d: float = q[2]; var c := PLUSH if i % 4 < 2 else PLUSH2; if i >= 6: c = NIGHT
		var z0 := minf(s * 0.70, s * 1.84); var z1 := maxf(s * 0.70, s * 1.84); m.of(MK.WOOD); _b(m, x - 0.24, x + 0.24, 0.0, 0.32, z0 + 0.03, z1 - 0.03, WOOD, 0.01); _b(m, x - d * 0.24 - 0.05, x - d * 0.24 + 0.05, 0.0, 1.30, z0, z1, WOOD, 0.02); _b(m, x - d * 0.24 - 0.07, x - d * 0.24 + 0.07, 1.26, 1.34, z0 - 0.01, z1, WOOD2, 0.03)
		m.of(MK.CLOTH); for k in 2: var a := lerpf(z0, z1, k * 0.5) + 0.025; var b := lerpf(z0, z1, (k + 1) * 0.5) - 0.025; _b(m, x - 0.25, x + 0.27 if d > 0.0 else x + 0.25, 0.30, 0.45, a, b, c.lightened(0.05 * k), 0.06); _b(m, x - d * 0.19 - 0.07, x - d * 0.19 + 0.07, 0.48, 1.22, a, b, c.lightened(0.03 + 0.05 * (1 - k)), 0.05)
		m.of(MK.WOOD); _b(m, x - 0.26, x + 0.26, 0.56, 0.62, s * 0.70 - 0.045, s * 0.70 + 0.045, WOOD2, 0.02); _b(m, x + d * 0.20 - 0.03, x + d * 0.20 + 0.03, 0.30, 0.58, s * 0.70 - 0.035, s * 0.70 + 0.035, WOOD2, 0.01)
	for x: float in [-0.78, 0.78]: # two armchairs that look out to sea
		m.of(MK.CLOTH); var c := MUSTARD if x < 0.0 else ROSE; _b(m, x - 0.40, x + 0.40, 0.12, 0.34, -1.30, -0.58, c.darkened(0.14), 0.08); _b(m, x - 0.28, x + 0.28, 0.32, 0.46, -1.28, -0.74, c.lightened(0.08), 0.06); _b(m, x - 0.40, x + 0.40, 0.14, 1.06, -0.76, -0.54, c, 0.10); for s: float in [-0.44, 0.28]: _b(m, x + s, x + s + 0.16, 0.14, 0.62, -1.28, -0.58, c.darkened(0.05), 0.07)
		m.of(MK.WOOD); for a: float in [-0.32, 0.32]: for z: float in [-1.22, -0.64]: m.cyl(Vector3(x + a, 0.0, z), Vector3(x + a, 0.14, z), 0.03, 0.04, WOOD, 6)
	m.of(MK.CLOTH); _b(m, 2.72, 4.92, 0.10, 0.34, 1.16, 1.86, PLUSH2.darkened(0.10), 0.05); _b(m, 2.72, 4.92, 0.20, 1.02, 1.68, 1.88, PLUSH2, 0.08); for i in 3: _b(m, 2.78 + i * 0.70, 3.44 + i * 0.70, 0.32, 0.46, 1.14, 1.72, PLUSH2.lightened(0.07 if i % 2 else 0.12), 0.06)      # and a long one under the window, for lying down
	_b(m, 2.66, 2.84, 0.10, 0.62, 1.16, 1.86, PLUSH2.darkened(0.04), 0.07); m.of(MK.KNIT).box(Transform3D(Basis(Vector3.BACK, 0.3), Vector3(2.98, 0.60, 1.50)), Vector3(0.09, 0.17, 0.19), 0.08, MUSTARD); for i in 6: _b(m, 4.30 + i * 0.09, 4.38 + i * 0.09, 0.44 if i else 0.3, 0.49, 1.11, 1.75, [ROSE, CREAM, NIGHT][i % 3], 0.0)
	return m
static func tables() -> MK:
	var m := MK.new(); for i in TABLES.size():
		var x: float = TABLES[i][0]; var s: float = TABLES[i][1]; m.of(MK.WOOD); _b(m, x - 0.44, x + 0.44, 0.68, 0.74, minf(s * 0.92, s * 1.84), maxf(s * 0.92, s * 1.84), WOOD2.lightened(0.10), 0.02); m.cyl(Vector3(x, 0.0, s * 1.15), Vector3(x, 0.69, s * 1.15), 0.045, 0.045, WOOD, 8).cyl(Vector3(x, 0.0, s * 1.15), Vector3(x, 0.05, s * 1.15), 0.20, 0.17, WOOD, 12)
		m.of(MK.CLOTH); _b(m, x - 0.20, x + 0.20, 0.735, 0.79, minf(s * 0.90, s * 1.82), maxf(s * 0.90, s * 1.82), CREAM, 0.0); _b(m, x - 0.25, x - 0.20, 0.735, 0.79, minf(s * 0.90, s * 1.82), maxf(s * 0.90, s * 1.82), ROSE, 0.0); _b(m, x + 0.20, x + 0.25, 0.735, 0.79, minf(s * 0.90, s * 1.82), maxf(s * 0.90, s * 1.82), ROSE, 0.0)
		m.of(MK.BRASS).cyl(Vector3(x, 0.75, s * 1.70), Vector3(x, 0.78, s * 1.70), 0.075, 0.065, BRASS, 12).cyl(Vector3(x, 0.78, s * 1.70), Vector3(x, 0.94, s * 1.70), 0.016, 0.016, BRASS, 6).of(MK.CLOTH).lathe([Vector2(0.115, 0.92), Vector2(0.065, 1.07)], Transform3D(Basis(), Vector3(x, 0, s * 1.70)), Color("ffdca0") if i % 2 else Color("ffc9a0"), 14, 1.1)
	return m
static func nets() -> MK: # brass rails with a net between them, and what people take to the sea
	var m := MK.new(); var k := 0
	for s: float in [-1.0, 1.0]: for c: float in [-4.1, 0.0, 4.1]:
		var x0 := c - 1.25; var x1 := c + 1.25; if s > 0.0 and c > 3.0: continue      # the pipe of the stove goes up there
		m.of(MK.BRASS); for q: Array in [[2.26, 1.84], [2.26, 1.46], [2.36, 1.46]]: m.cyl(Vector3(x0, q[0], s * q[1]), Vector3(x1, q[0], s * q[1]), 0.016, 0.016, BRASS, 6)
		for i in 4: var x := lerpf(x0, x1, i / 3.0); m.cyl(Vector3(x, 2.26, s * 1.86), Vector3(x, 2.26, s * 1.46), 0.014, 0.014, BRASS, 5).cyl(Vector3(x, 2.26, s * 1.46), Vector3(x, 2.37, s * 1.46), 0.012, 0.012, BRASS, 5)
		m.of(MK.KNIT); for i in 24: var x := lerpf(x0, x1, (i + 0.5) / 24.0); m.cyl(Vector3(x, 2.25, s * 1.84), Vector3(x + 0.05, 2.25, s * 1.46), 0.007, 0.007, PALE, 4)
		for j in 3: # a case, a hat box, a rolled blanket
			var x := x0 + 0.42 + j * 0.80; match (k + j) % 5:
				0: m.of(MK.LEATHER); _b(m, x - 0.27, x + 0.27, 2.27, 2.45, s * 1.64 - 0.13, s * 1.64 + 0.13, Color("8a5438"), 0.02); m.of(MK.BRASS); _b(m, x - 0.20, x - 0.16, 2.26, 2.46, s * 1.64 - 0.14, s * 1.64 + 0.14, BRASS, 0.0); _b(m, x + 0.16, x + 0.20, 2.26, 2.46, s * 1.64 - 0.14, s * 1.64 + 0.14, BRASS, 0.0)
				1: m.of(MK.CLOTH).cyl(Vector3(x, 2.27, s * 1.65), Vector3(x, 2.43, s * 1.65), 0.15, 0.15, ROSE, 16).cyl(Vector3(x, 2.42, s * 1.65), Vector3(x, 2.46, s * 1.65), 0.165, 0.165, CREAM, 16)
				2: m.of(MK.KNIT).cyl(Vector3(x - 0.24, 2.36, s * 1.65), Vector3(x + 0.24, 2.36, s * 1.65), 0.095, 0.095, NIGHT.lightened(0.15), 11)
				3: m.of(MK.LEATHER); _b(m, x - 0.20, x + 0.20, 2.27, 2.41, s * 1.64 - 0.12, s * 1.64 + 0.12, PLUSH2, 0.03); m.of(MK.WOOD); m.cyl(Vector3(x - 0.34, 2.43, s * 1.64), Vector3(x + 0.34, 2.46, s * 1.60), 0.018, 0.018, PALE, 5)
				4: m.of(MK.PLAIN).cyl(Vector3(x, 2.27, s * 1.66), Vector3(x, 2.30, s * 1.66), 0.02, 0.02, RED_, 5).ball(Vector3(x, 2.37, s * 1.66), Vector3(0.10, 0.10, 0.10), [MUSTARD, ROSE][k % 2], 12)
		k += 2
	return m
static func stove() -> MK:
	var m := MK.new().of(MK.IRON); var c := Vector3(5.88, 0, 1.38); _b(m, c.x - 0.42, c.x + 0.42, 0.0, 0.06, c.z - 0.42, c.z + 0.44, Color("8d8a92"), 0.01); m.lathe([Vector2(0.001, 0.14), Vector2(0.27, 0.14), Vector2(0.30, 0.22), Vector2(0.29, 0.70), Vector2(0.33, 0.74), Vector2(0.33, 0.80), Vector2(0.001, 0.81)], Transform3D(Basis(), c), IRON, 20); for i in 3: var a := i * TAU / 3.0 + 0.5; m.cyl(c + Vector3(cos(a) * 0.22, 0.02, sin(a) * 0.22), c + Vector3(cos(a) * 0.20, 0.18, sin(a) * 0.20), 0.03, 0.035, IRON, 6)
	m.cyl(c + Vector3(0.08, 0.78, 0.10), c + Vector3(0.08, 2.70, 0.10), 0.075, 0.075, IRON.lightened(0.06), 12); m.of(MK.BRASS).torus(c + Vector3(0, 0.77, 0), 0.325, 0.018, BRASS, 22, 6).torus(c + Vector3(0.08, 1.6, 0.10), 0.085, 0.018, BRASS, 14, 6); m.of(MK.GLASS); _b(m, c.x - 0.31, c.x - 0.27, 0.30, 0.54, c.z - 0.13, c.z + 0.13, Color("ff8f3c"), 0.0, 1.5); m.of(MK.IRON); for i in 4: _b(m, c.x - 0.33, c.x - 0.29, 0.28, 0.56, c.z - 0.13 + i * 0.085, c.z - 0.11 + i * 0.085, IRON, 0.0)
	m.of(MK.GLAZE).lathe([Vector2(0.001, 0.81), Vector2(0.13, 0.81), Vector2(0.15, 0.90), Vector2(0.10, 1.02), Vector2(0.03, 1.05), Vector2(0.001, 1.07)], Transform3D(Basis(), c + Vector3(-0.08, 0, -0.10)), RED_, 16).tube([c + Vector3(-0.21, 0.88, -0.10), c + Vector3(-0.30, 0.95, -0.10), c + Vector3(-0.32, 1.02, -0.10)], 0.022, RED_, 6)      # the cocoa is always on
	m.of(MK.WOOD); _b(m, 5.20, 5.50, 0.0, 0.34, 1.52, 1.84, WOOD, 0.01); for i in 5: m.cyl(Vector3(5.22, 0.36 + 0.10 * (i / 3), 1.56 + 0.10 * (i % 3) + 0.05 * (i / 3)), Vector3(5.50, 0.36 + 0.10 * (i / 3), 1.56 + 0.10 * (i % 3) + 0.05 * (i / 3)), 0.05, 0.05, PALE.darkened(0.15), 7)
	return m
static func small() -> MK: # mugs, a book left open, a map of the line, the pipe to the driver, and things on the walls
	var m := MK.new(); for q: Array in [[-4.28, -1.14, ROSE], [-3.92, -1.42, MUSTARD], [-4.22, 1.20, NIGHT], [0.16, 1.10, PLUSH2], [4.02, -1.16, ROSE], [4.40, -1.36, CREAM]]: m.of(MK.GLAZE).lathe([Vector2(0.001, 0.80), Vector2(0.045, 0.80), Vector2(0.050, 0.90), Vector2(0.040, 0.90), Vector2(0.036, 0.85), Vector2(0.001, 0.85)], Transform3D(Basis(), Vector3(q[0], 0, q[1])), q[2], 12).torus(Vector3(q[0] + 0.058, 0.85, q[1]), 0.026, 0.009, q[2], 10, 5, 0, 0, Vector3(PI / 2, 0, 0)).of(MK.PLAIN).cyl(Vector3(q[0], 0.85, q[1]), Vector3(q[0], 0.885, q[1]), 0.038, 0.038, Color("6b4030"), 10)
	m.of(MK.PLAIN); _b(m, -0.30, -0.16, 0.80, 0.82, 1.10, 1.32, Color("fbf3e0"), 0.0); _b(m, -0.155, -0.01, 0.80, 0.82, 1.10, 1.32, Color("fbf3e0"), 0.0); m.of(MK.GLAZE).cyl(Vector3(-4.0, 0.80, 1.36), Vector3(-4.0, 0.765, 1.36), 0.12, 0.12, CREAM, 14).of(MK.PLAIN); for i in 3: m.cyl(Vector3(-4.04 + i * 0.05, 0.81, 1.33 + 0.04 * (i % 2)), Vector3(-4.04 + i * 0.05, 0.835, 1.33 + 0.04 * (i % 2)), 0.032, 0.032, Color("c98d4f"), 8)
	m.of(MK.WOOD); _b(m, X - 0.05, X - 0.01, 2.24, 2.66, -0.62, 0.62, WOOD, 0.01); m.of(MK.PLAIN); _b(m, X - 0.06, X - 0.04, 2.28, 2.62, -0.58, 0.58, PALE.lightened(0.2), 0.0); m.of(MK.GLAZE).cyl(Vector3(X - 0.065, 2.45, -0.44), Vector3(X - 0.065, 2.45, 0.44), 0.014, 0.014, RED_, 5); for z: float in [-0.44, 0.44]: m.ball(Vector3(X - 0.07, 2.45, z), Vector3(0.018, 0.038, 0.038), NIGHT, 9)      # a line with a station at either end, and a lamp that runs along it
	m.of(MK.BRASS).tube([Vector3(6.42, 2.3, -1.15), Vector3(6.42, 1.40, -1.15), Vector3(6.36, 1.24, -1.15), Vector3(6.26, 1.20, -1.15)], 0.030, BRASS, 8).lathe([Vector2(0.030, 0.0), Vector2(0.040, 0.03), Vector2(0.085, 0.09), Vector2(0.092, 0.095)], Transform3D(Basis(Vector3.BACK, 1.9), Vector3(6.28, 1.205, -1.15)), BRASS, 14).of(MK.CLOTH).cyl(Vector3(6.40, 1.02, -1.15), Vector3(6.40, 0.98, -1.15), 0.02, 0.05, RED_, 8)
	m.of(MK.BRASS); for z: float in [-1.5, 1.5]: m.cyl(Vector3(-X + 0.02, 1.75, z), Vector3(-X + 0.14, 1.75, z), 0.012, 0.012, BRASS, 5)
	m.of(MK.KNIT).lathe([Vector2(0.13, 1.05), Vector2(0.12, 1.35), Vector2(0.06, 1.66), Vector2(0.02, 1.72)], Transform3D(Basis().scaled(Vector3(0.6, 1, 1)), Vector3(-X + 0.12, 0, -1.5)), MUSTARD, 12).lathe([Vector2(0.13, 1.00), Vector2(0.12, 1.32), Vector2(0.06, 1.64), Vector2(0.02, 1.72)], Transform3D(Basis().scaled(Vector3(0.6, 1, 1)), Vector3(-X + 0.12, 0, 1.5)), NIGHT, 12); return m
## A lamp that hangs, and swings with the curves.
static func lamp() -> MK: return MK.new().of(MK.BRASS).cyl(Vector3.ZERO, Vector3(0, -0.52, 0), 0.012, 0.012, BRASS, 5).cyl(Vector3(0, -0.02, 0), Vector3(0, 0.02, 0), 0.06, 0.07, BRASS, 10).of(MK.GLAZE).lathe([Vector2(0.21, -0.72), Vector2(0.19, -0.68), Vector2(0.07, -0.55), Vector2(0.03, -0.51)], Transform3D(), PLUSH2, 18).of(MK.GLASS).ball(Vector3(0, -0.71, 0), Vector3(0.085, 0.085, 0.085), Color("ffe2ae"), 11, 1.3)
## The door at the back. It slides.
static func slide() -> MK:
	var m := MK.new().of(MK.GLAZE); _b(m, -0.04, 0.04, 0.02, 1.02, -0.50, 0.50, NIGHT, 0.0); _b(m, -0.04, 0.04, 1.90, 2.06, -0.50, 0.50, NIGHT, 0.0); for z: float in [-0.43, 0.43]: _b(m, -0.04, 0.04, 1.0, 1.92, z - 0.07, z + 0.07, NIGHT, 0.0)
	m.of(MK.BRASS); _b(m, -0.055, 0.055, 0.99, 1.05, -0.38, 0.38, BRASS, 0.0); _b(m, -0.055, 0.055, 1.87, 1.93, -0.38, 0.38, BRASS, 0.0); for z: float in [-0.35, 0.35]: _b(m, -0.055, 0.055, 1.0, 1.92, z - 0.03, z + 0.03, BRASS, 0.0)
	_b(m, -0.08, 0.08, 0.80, 1.00, 0.40, 0.46, BRASS, 0.0); _b(m, -0.055, 0.055, 0.12, 0.30, -0.42, 0.42, BRASS, 0.0); return m
