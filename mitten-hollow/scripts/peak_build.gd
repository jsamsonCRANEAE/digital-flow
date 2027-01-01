class_name PeakBuild
## What stands on Grandfather Hill: the lift with its two stations, towers and chairs, the gates at both ends of the run, flags, lanterns,
## the rack you choose from, and what hangs on it: sled, snowboard, skis.

const WOOD := Color("8c6044"); const DARK := Color("5b4130"); const RED := Color("c8453f"); const CREAM := Color("f3e6cf"); const IRON := Color("3c4256"); const BLUE := Color("3f6fa8"); const GOLD := Color("f0b94a")
static func _b(m: MK, a: Vector3, b: Vector3, c: Color, r := 0.01, glow := 0.0, snow := 0.0) -> void: m.box(Transform3D(Basis(), (a + b) * 0.5), (b - a).abs() * 0.5, maxf(r, 0.004), c, glow, snow)
static func _log(m: MK, a: Vector3, b: Vector3, r: float, c := WOOD) -> void: m.of(MK.WOOD).cyl(a, b, r, r * 0.94, c, 9)
static func _snow(m: MK, a: Vector3, b: Vector3) -> void: m.of(MK.SNOWY); _b(m, a, b, G.SNOW, 0.05)

## A mast of two logs leaning together, with an arm on each side and the little wheels the rope runs over.
const MAST := 7.4
static func tower() -> MK:
	var m := MK.new(); for s: float in [-1.0, 1.0]: _log(m, Vector3(s * 0.62, -1.4, 0), Vector3(s * 0.16, MAST - 0.25, 0), 0.15, DARK)
	_log(m, Vector3(-0.40, 2.6, 0), Vector3(0.40, 2.6, 0), 0.08); _log(m, Vector3(-0.30, 4.9, 0), Vector3(0.30, 4.9, 0), 0.07); m.of(MK.WOOD); _b(m, Vector3(-1.95, MAST - 0.38, -0.12), Vector3(1.95, MAST - 0.14, 0.12), RED, 0.02)
	m.of(MK.IRON); for s: float in [-1.0, 1.0]: for k: float in [-0.42, 0.0, 0.42]: m.cyl(Vector3(s * 1.6 - 0.05, MAST - 0.02, k), Vector3(s * 1.6 + 0.05, MAST - 0.02, k), 0.14, 0.14, IRON, 10)
	_snow(m, Vector3(-1.95, MAST - 0.14, -0.13), Vector3(-1.72, MAST - 0.04, 0.13)); _snow(m, Vector3(-1.35, MAST - 0.14, -0.13), Vector3(1.35, MAST - 0.03, 0.13)); _snow(m, Vector3(1.72, MAST - 0.14, -0.13), Vector3(1.95, MAST - 0.04, 0.13)); return m

## Both stations are the same open shed over the big wheel; the rope leaves towards -z. Its floor is at y = 0.
const WHEEL := 3.1
static func station(top: bool) -> MK:
	var m := MK.new(); var r := RandomNumberGenerator.new(); r.seed = 4 if top else 9; for x: float in [-3.1, 3.1]: for z: float in [-2.2, 2.6]: _log(m, Vector3(x, -1.5, z), Vector3(x, 5.0, z), 0.19, DARK)
	for x: float in [-3.1, 3.1]: _log(m, Vector3(x, 4.9, -2.9), Vector3(x, 4.9, 3.3), 0.15); for z: float in [-2.2, 2.6]: _log(m, Vector3(x, 4.1, z), Vector3(x * 0.72, 4.85, z), 0.08, DARK)
	for z: float in [-2.2, 2.6]: _log(m, Vector3(-3.4, 4.95, z), Vector3(3.4, 4.95, z), 0.14)
	for s: float in [-1.0, 1.0]: for i in 13: var z := -3.1 + i * 0.5; var c := WOOD.lerp(DARK, r.randf()); m.of(MK.WOOD).box(Transform3D(Basis(Vector3.BACK, -s * 0.46), Vector3(s * 1.92, 5.95, z + 0.25)), Vector3(2.18, 0.05, 0.245), 0.01, c)
	for s: float in [-1.0, 1.0]: m.of(MK.SNOWY).box(Transform3D(Basis(Vector3.BACK, -s * 0.46), Vector3(s * 1.86, 6.14, 0.15)), Vector3(2.02, 0.13, 3.05), 0.08, G.SNOW)
	m.of(MK.IRON).torus(Vector3(0, WHEEL, 0), 1.58, 0.09, IRON, 30, 7); m.cyl(Vector3(0, WHEEL - 0.25, 0), Vector3(0, 5.0, 0), 0.20, 0.20, IRON, 10); for i in 6: var a := i * PI / 3; m.cyl(Vector3(0, WHEEL, 0), Vector3(cos(a) * 1.5, WHEEL, sin(a) * 1.5), 0.05, 0.05, RED, 6)
	m.of(MK.WOOD); for i in 9: _b(m, Vector3(-3.0 + i * 0.67, -1.0, -2.1), Vector3(-2.36 + i * 0.67, 0.02, 2.5), WOOD.lerp(Color("a67c56"), r.randf()), 0.01)
	m.of(MK.WOOD); _b(m, Vector3(1.9, 0.0, 1.0), Vector3(2.9, 1.9, 2.3), RED.darkened(0.1), 0.03); _b(m, Vector3(1.85, 1.9, 0.95), Vector3(2.95, 2.0, 2.35), CREAM, 0.02); m.of(MK.BRASS).ball(Vector3(1.88, 1.2, 1.65), Vector3(0.05, 0.05, 0.05), GOLD, 7)
	m.of(MK.GLASS); _b(m, Vector3(1.86, 1.25, 1.25), Vector3(1.91, 1.65, 1.55), Color("ffd58a"), 0.01, 1.3)
	m.of(MK.CLOTH); for i in 9: var x := -2.9 + i * 0.725; var c: Color = [RED, CREAM, BLUE, GOLD][i % 4]; for k in 4: _b(m, Vector3(x - 0.20 + k * 0.05, 4.72 - k * 0.09, -2.36), Vector3(x + 0.20 - k * 0.05, 4.81 - k * 0.09, -2.33), c, 0.004)
	return m

## Four side by side, on planks, with a back to lean on. The rope is 2.55 m above the seat; you look towards -z.
const HANG := 2.55
static func chair() -> MK:
	var m := MK.new(); m.of(MK.WOOD); for i in 4: _b(m, Vector3(-1.36, -0.05, -0.26 + i * 0.14), Vector3(1.36, 0.0, -0.14 + i * 0.14), RED.lightened(0.04 * (i % 2)), 0.015)
	for i in 3: m.box(Transform3D(Basis(Vector3.RIGHT, 0.16), Vector3(0, 0.20 + i * 0.16, 0.33 + i * 0.026)), Vector3(1.36, 0.065, 0.02), 0.012, CREAM if i == 1 else RED)
	m.of(MK.IRON); for s: float in [-1.0, 1.0]: m.tube([Vector3(s * 1.38, -0.04, -0.28), Vector3(s * 1.38, -0.05, 0.30), Vector3(s * 1.38, 0.62, 0.42), Vector3(s * 1.1, 0.95, 0.44)], 0.032, IRON, 7); m.tube([Vector3(s * 1.38, 0.30, 0.34), Vector3(s * 1.40, 0.34, -0.20)], 0.024, IRON, 6)
	m.tube([Vector3(-1.1, 0.95, 0.44), Vector3(0, 1.05, 0.46), Vector3(1.1, 0.95, 0.44)], 0.034, IRON, 7); m.tube([Vector3(0, 1.03, 0.46), Vector3(0, 1.9, 0.38), Vector3(0, 2.35, 0.10), Vector3(0, HANG, 0.0)], 0.045, IRON, 8)
	m.of(MK.GLASS).ball(Vector3(0, 1.36, 0.36), Vector3(0.085, 0.11, 0.085), Color("ffd58a"), 9, 1.5).of(MK.IRON); _b(m, Vector3(-0.07, 1.46, 0.29), Vector3(0.07, 1.50, 0.43), IRON)      # a light for the way
	m.ball(Vector3(0, HANG, 0), Vector3(0.10, 0.07, 0.13), RED, 9); _snow(m, Vector3(-0.9, 1.0, 0.41), Vector3(-0.3, 1.06, 0.49)); _snow(m, Vector3(0.35, 1.0, 0.41), Vector3(0.95, 1.06, 0.49)); return m
## The bar in front of you, and the blanket over everybody's knees.
static func bar() -> MK: var m := MK.new(); m.of(MK.IRON).tube([Vector3(-1.40, 0.34, 0.30), Vector3(-1.38, 0.40, -0.36), Vector3(1.38, 0.40, -0.36), Vector3(1.40, 0.34, 0.30)], 0.026, IRON, 6); return m
static func blanket() -> MK:
	var m := MK.new().of(MK.KNIT); for i in 10: for j in 4: var c: Color = [RED, CREAM, RED.darkened(0.15), BLUE.darkened(0.1)][(i + j * 2) % 4]; m.box(Transform3D(Basis(Vector3.RIGHT, -0.10 - 0.28 * j), Vector3(-1.17 + i * 0.26, 0.30 - 0.035 * j * j, 0.02 - j * 0.14)), Vector3(0.131, 0.018, 0.078), 0.008, c)
	return m

## Two poles and a beam with a banner. Under the first you start, under the second you have arrived.
static func portal(goal: bool, wide := 5.4) -> MK:
	var m := MK.new(); for s: float in [-1.0, 1.0]: _log(m, Vector3(s * wide, -1.2, 0), Vector3(s * wide, 4.3, 0), 0.20, DARK); _log(m, Vector3(s * wide, 3.3, 0), Vector3(s * (wide - 0.9), 4.2, 0), 0.09); _snow(m, Vector3(s * wide - 0.24, 4.3, -0.24), Vector3(s * wide + 0.24, 4.5, 0.24))
	_log(m, Vector3(-wide - 0.5, 4.15, 0), Vector3(wide + 0.5, 4.15, 0), 0.16); m.of(MK.CLOTH); var n := 18
	for i in n: for k in 3:
		var x0 := -3.6 + i * 7.2 / n; var c := (CREAM if (i + k) % 2 else Color("2f3646")) if goal else (RED if k != 1 else CREAM); _b(m, Vector3(x0, 3.92 - (k + 1) * 0.30, -0.03), Vector3(x0 + 7.2 / n, 3.92 - k * 0.30, 0.03), c, 0.004)
	m.of(MK.GLASS); for i in 9: m.ball(Vector3(-wide + 0.7 + i * (wide * 2 - 1.4) / 8.0, 4.42 + 0.05 * sin(i * 2.0), 0.12), Vector3(0.06, 0.08, 0.06), [Color("ffd36b"), Color("ff8f6b"), Color("8fc4ff"), Color("9fe8a8")][i % 4], 7, 1.5)
	return m
## One side of a gate: a hazel stick and a little flag.
static func flag(c: Color) -> MK:
	var m := MK.new(); m.of(MK.WOOD).cyl(Vector3(0, -0.5, 0), Vector3(0, 1.75, 0), 0.030, 0.024, Color("e9dcc3"), 6); m.of(MK.CLOTH); for k in 5: _b(m, Vector3(0.02, 1.16 + k * 0.045, -0.012), Vector3(0.62 - absf(k - 2.5) * 0.05, 1.28 + k * 0.095, 0.012), c if k != 2 else c.lightened(0.35), 0.004)
	return m
static func lantern() -> MK:
	var m := MK.new(); _log(m, Vector3(0, -0.8, 0), Vector3(0, 2.5, 0), 0.07, DARK); _log(m, Vector3(-0.05, 2.35, 0), Vector3(0.62, 2.52, 0), 0.045, DARK); m.of(MK.IRON).cyl(Vector3(0.52, 2.48, 0), Vector3(0.52, 2.34, 0), 0.012, 0.012, IRON, 5); _b(m, Vector3(0.40, 2.28, -0.12), Vector3(0.64, 2.34, 0.12), IRON, 0.01); _b(m, Vector3(0.42, 1.96, -0.10), Vector3(0.62, 2.0, 0.10), IRON, 0.01)
	m.of(MK.GLASS); _b(m, Vector3(0.44, 2.0, -0.08), Vector3(0.60, 2.28, 0.08), Color("ffd58a"), 0.02, 1.7); _snow(m, Vector3(0.39, 2.34, -0.13), Vector3(0.65, 2.40, 0.13)); return m

# ---------------------------------------------------------------- what you ride on: the tip points towards -z, the ground is y = 0
static func board(c: Color, band: Color) -> MK:
	var m := MK.new().of(MK.GLAZE); var n := 19; for i in n: var t := i / float(n - 1) * 2.0 - 1.0; var w := 0.155 - 0.022 * (1.0 - t * t) - 0.075 * smoothstep(0.86, 1.0, absf(t)); _b(m, Vector3(-w, 0.03 + 0.13 * pow(maxf(0.0, absf(t) - 0.74) / 0.26, 1.6), t * 0.78 - 0.042), Vector3(w, 0.062 + 0.13 * pow(maxf(0.0, absf(t) - 0.74) / 0.26, 1.6), t * 0.78 + 0.042), band if absf(t) > 0.52 and absf(t) < 0.70 or absf(t) < 0.06 else c, 0.006)
	m.of(MK.LEATHER); for z: float in [-0.25, 0.25]: _b(m, Vector3(-0.12, 0.062, z - 0.07), Vector3(0.12, 0.085, z + 0.07), IRON, 0.008)
	return m
static func ski(c: Color, band: Color) -> MK:
	var m := MK.new().of(MK.GLAZE); var n := 24; for i in n: var t := i / float(n - 1); var z := 0.66 - t * 1.56; var up := 0.17 * pow(clampf((t - 0.80) / 0.20, 0.0, 1.0), 1.7); var w := 0.050 - 0.008 * sin(t * PI) - 0.028 * smoothstep(0.93, 1.0, t); _b(m, Vector3(-w, 0.022 + up, z - 0.036), Vector3(w, 0.05 + up, z + 0.036), band if t > 0.66 and t < 0.76 or t < 0.08 else c, 0.005)
	m.of(MK.LEATHER); _b(m, Vector3(-0.045, 0.05, -0.16), Vector3(0.045, 0.085, 0.17), IRON, 0.008); return m
static func pole() -> MK: var m := MK.new().of(MK.GLAZE).cyl(Vector3(0, 0, 0), Vector3(0, -0.92, 0), 0.016, 0.012, CREAM, 6); m.of(MK.LEATHER).cyl(Vector3(0, 0.07, 0), Vector3(0, -0.10, 0), 0.026, 0.024, Color("2f3646"), 7); m.of(MK.KNIT).torus(Vector3(0, -0.84, 0), 0.052, 0.012, RED, 10, 5); return m
## All three, to choose from.
static func rack() -> MK:
	var m := MK.new(); for x: float in [-1.7, 1.7]: _log(m, Vector3(x, -0.8, 0), Vector3(x, 1.75, 0), 0.09, DARK)
	_log(m, Vector3(-1.95, 1.55, 0), Vector3(1.95, 1.55, 0), 0.07); _log(m, Vector3(-1.8, 0.55, 0.05), Vector3(1.8, 0.55, 0.05), 0.05); _snow(m, Vector3(-1.9, 1.61, -0.08), Vector3(1.9, 1.69, 0.08)); var lean := Transform3D(Basis(Vector3.RIGHT, PI / 2 - 0.16), Vector3(0, 0.86, 0.22))
	for i in 2: m.append(board([BLUE, Color("3f7f6b")][i], [CREAM, GOLD][i]), Transform3D(Basis(), Vector3(-0.25 + i * 0.46, 0, 0)) * lean)
	for i in 4: m.append(ski([RED, RED, GOLD, GOLD][i], CREAM), Transform3D(Basis(), Vector3(0.80 + i * 0.13 + (0.12 if i > 1 else 0.0), 0, 0)) * lean)
	m.of(MK.WOOD); for i in 3: _b(m, Vector3(-1.42 + i * 0.24, 0.02, 0.10), Vector3(-1.24 + i * 0.24, 1.36, 0.16), WOOD.lightened(0.10), 0.01)
	m.of(MK.GLAZE); for s: float in [-1.0, 1.0]: m.tube([Vector3(-1.09 + s * 0.42, 1.30, 0.10), Vector3(-1.09 + s * 0.42, 0.2, 0.10), Vector3(-1.09 + s * 0.42, 0.05, 0.16), Vector3(-1.09 + s * 0.40, 0.0, 0.30)], 0.03, RED, 7)
	return m
static func sign_(arrow := 1.0) -> MK:
	var m := MK.new(); _log(m, Vector3(0, -0.7, 0), Vector3(0, 2.0, 0), 0.08, DARK); m.of(MK.WOOD); for k in 3: _b(m, Vector3(-0.85, 1.16 + k * 0.22, -0.10), Vector3(0.85 - (0.16 if k != 1 else 0.0) * maxf(arrow, 0.0), 1.36 + k * 0.22, -0.04), Color("a67c56").lightened(0.06 * (k % 2)), 0.01)
	_snow(m, Vector3(-0.85, 1.80, -0.13), Vector3(0.7, 1.88, -0.01)); return m
## Your own best run: a figure of pale light, no face, in a hurry.
static func shade(kind: String) -> Node3D:
	var n := Node3D.new(); var c := Color("bfe2ff"); var m := MK.new().of(MK.GLASS); m.ball(Vector3(0, 0.52, 0), Vector3(0.20, 0.26, 0.18), c, 12, 0.55); m.ball(Vector3(0, 0.96, -0.03), Vector3(0.21, 0.20, 0.21), c, 12, 0.65); for s: float in [-1.0, 1.0]: m.cyl(Vector3(s * 0.10, 0.06, 0), Vector3(s * 0.09, 0.34, 0), 0.065, 0.075, c, 7, 0.5); m.ball(Vector3(s * 0.27, 0.56, -0.08), Vector3(0.07, 0.15, 0.08), c, 7, 0.55)
	n.add_child(m.cubes(0.05, G.soft_mat, false)); if kind == "skis": for s: float in [-1.0, 1.0]: var q := ski(c, c).cubes(0.03, G.soft_mat, false); q.position.x = s * 0.115; n.add_child(q)
	elif kind == "board": n.add_child(board(c, c).cubes(0.03, G.soft_mat, false))
	else: _sledge(n, c)
	return n
static func _sledge(n: Node3D, c: Color) -> void: var m := MK.new().of(MK.GLASS); _b(m, Vector3(-0.24, 0.16, -0.6), Vector3(0.24, 0.22, 0.6), c, 0.02, 0.5); n.add_child(m.cubes(0.04, G.soft_mat, false))
