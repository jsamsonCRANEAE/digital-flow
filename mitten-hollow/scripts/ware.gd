class_name Ware
extends RefCounted
## Pots, pans, boards and spoons, the iron over the campfire, and the step that slides out from under the kitchen counter so that nobody has to stretch.
## Long tools are built from the tip upwards, whatever stands on something from its foot. A handle points to +z: that is where the cook is.

const WOOD := Color("b98a55"); const PALE := Color("dfc291"); const IRON := Color("34343e"); const STEEL := Color("c3cad2"); const CREAM := Color("f6efe0"); const RED := Color("c4463c"); const BLUE := Color("5f8fb4"); const BRASS := Color("d9ab55")
static func _b(m: MK, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color, r := 0.006) -> MK: return m.box(Transform3D(Basis(), Vector3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)), Vector3(absf(x1 - x0) / 2, absf(y1 - y0) / 2, absf(z1 - z0) / 2), minf(r, minf(absf(x1 - x0), minf(absf(y1 - y0), absf(z1 - z0))) * 0.45), c)
const FINE := {"chain": 0.008, "hangers": 0.007, "grate": 0.010, "crane": 0.020, "ring": 0.040, "stones": 0.025, "embers": 0.020, "bench": 0.020, "stool": 0.016, "smoker": 0.018}      # how large the cubes are; the rest has those of the food
static func put(what: String) -> MeshInstance3D: return Foods.put("w_" + what, make.bind(what), FINE.get(what, 0.0125))

static func make(what: String) -> MK:
	var m := MK.new(); m.tight = true      # a pot has no holes
	match what:
		# in your hand, from the tip up
		"spoon": m.of(MK.WOOD).ball(Vector3(0, 0.03, 0), Vector3(0.030, 0.040, 0.014), WOOD, 12).cyl(Vector3(0, 0.05, 0), Vector3(0, 0.34, 0), 0.0085, 0.011, WOOD.lightened(0.06), 7)
		"longspoon": m.of(MK.WOOD).ball(Vector3(0, 0.045, 0), Vector3(0.045, 0.060, 0.02), WOOD, 12).cyl(Vector3(0, 0.08, 0), Vector3(0, 0.72, 0), 0.012, 0.015, WOOD.lightened(0.06), 7)
		"ladle": m.of(MK.IRON).lathe([Vector2(0.001, 0), Vector2(0.032, 0.006), Vector2(0.042, 0.030), Vector2(0.036, 0.032), Vector2(0.001, 0.010)], Transform3D(), STEEL, 14).tube([Vector3(0, 0.03, 0.040), Vector3(0, 0.12, 0.050), Vector3(0, 0.34, 0.045)], 0.008, STEEL, 6)
		"turner": # lifts and turns
			m.of(MK.IRON); _b(m, -0.036, 0.036, 0.0, 0.085, -0.004, 0.005, STEEL, 0.002); m.cyl(Vector3(0, 0.08, 0), Vector3(0, 0.17, 0.0), 0.007, 0.007, STEEL, 6).of(MK.WOOD).cyl(Vector3(0, 0.16, 0), Vector3(0, 0.34, 0), 0.012, 0.014, WOOD, 8)
		"longturner": m.of(MK.IRON); _b(m, -0.045, 0.045, 0.0, 0.11, -0.005, 0.006, STEEL, 0.002); m.cyl(Vector3(0, 0.10, 0), Vector3(0, 0.40, 0.0), 0.008, 0.008, STEEL, 6).of(MK.WOOD).cyl(Vector3(0, 0.38, 0), Vector3(0, 0.66, 0), 0.014, 0.016, WOOD, 8)
		"whisk": m.of(MK.IRON); for i in 4: var a := i * PI / 4; m.tube([Vector3(0, 0.15, 0), Vector3(cos(a) * 0.035, 0.07, sin(a) * 0.035), Vector3(0, 0.0, 0), Vector3(-cos(a) * 0.035, 0.07, -sin(a) * 0.035), Vector3(0, 0.15, 0)], 0.005, STEEL, 5); m.of(MK.WOOD).cyl(Vector3(0, 0.15, 0), Vector3(0, 0.30, 0), 0.013, 0.014, WOOD, 8)
		"masher": m.of(MK.WOOD).cyl(Vector3.ZERO, Vector3(0, 0.05, 0), 0.042, 0.036, WOOD, 12).cyl(Vector3(0, 0.05, 0), Vector3(0, 0.30, 0), 0.013, 0.016, WOOD.lightened(0.08), 8)
		"fork": m.of(MK.IRON); for i in 2: m.cyl(Vector3((i - 0.5) * 0.024, 0, 0), Vector3((i - 0.5) * 0.020, 0.07, 0), 0.004, 0.005, STEEL, 5); _b(m, -0.016, 0.016, 0.066, 0.078, -0.005, 0.005, STEEL); m.cyl(Vector3(0, 0.07, 0), Vector3(0, 0.3, 0), 0.007, 0.010, STEEL, 6)
		"brush": m.of(MK.CLOTH).ball(Vector3(0, 0.02, 0), Vector3(0.014, 0.026, 0.014), CREAM, 8).of(MK.WOOD).cyl(Vector3(0, 0.035, 0), Vector3(0, 0.26, 0), 0.010, 0.011, WOOD, 7)
		"stick": m.of(MK.WOOD).tube([Vector3(0, 0, 0), Vector3(0.008, 0.35, 0.0), Vector3(-0.004, 0.75, 0.006), Vector3(0.0, 1.10, 0.0)], 0.011, Color("8a6a4a"), 7, 0, 0, 0.016).of(MK.PLAIN).ball(Vector3(0, 0.0, 0), Vector3(0.008, 0.014, 0.008), Color("e6d3a8"), 6)
		"skewer": m.of(MK.IRON).cyl(Vector3.ZERO, Vector3(0, 0.62, 0), 0.006, 0.006, STEEL, 5).of(MK.WOOD).cyl(Vector3(0, 0.60, 0), Vector3(0, 0.80, 0), 0.015, 0.015, WOOD, 8)
		# the knife lies on its edge, blade to -z
		"knife": m.of(MK.BRASS).box(Transform3D(Basis(), Vector3(0, 0.018, -0.055)), Vector3(0.0045, 0.018, 0.085), 0.002, STEEL.lightened(0.1)).cyl(Vector3(0, 0.026, -0.14), Vector3(0, 0.010, -0.172), 0.006, 0.004, STEEL.lightened(0.1), 5).of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 0.026, 0.085)), Vector3(0.011, 0.014, 0.060), 0.008, Color("7a4a30"))
		"peeler": m.of(MK.IRON); _b(m, -0.003, 0.003, 0.0, 0.012, -0.07, 0.0, STEEL, 0.001); m.of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 0.010, 0.05)), Vector3(0.011, 0.012, 0.055), 0.008, RED)
		# things that stand
		"board": m.of(MK.WOOD); for i in 4: _b(m, -0.22, 0.22, 0.0, 0.022, -0.135 + i * 0.0675, -0.0700 + i * 0.0675, PALE.darkened(0.04 * (i % 2)), 0.003); m.of(MK.PLAIN).cyl(Vector3(0.19, 0.0, -0.11), Vector3(0.19, 0.0235, -0.11), 0.012, 0.012, Color("6a4a34"), 8)
		"pan": m.of(MK.IRON).lathe([Vector2(0.001, 0.0), Vector2(0.145, 0.0), Vector2(0.178, 0.038), Vector2(0.170, 0.040), Vector2(0.140, 0.009), Vector2(0.001, 0.008)], Transform3D(), IRON, 26); m.tube([Vector3(0, 0.030, 0.165), Vector3(0, 0.046, 0.22), Vector3(0, 0.055, 0.27)], 0.012, IRON.lightened(0.05), 7).of(MK.WOOD).cyl(Vector3(0, 0.054, 0.26), Vector3(0, 0.066, 0.40), 0.015, 0.017, Color("6a4630"), 9)
		"pot": m.of(MK.GLAZE).lathe([Vector2(0.001, 0.0), Vector2(0.145, 0.0), Vector2(0.158, 0.02), Vector2(0.162, 0.170), Vector2(0.170, 0.176), Vector2(0.152, 0.176), Vector2(0.148, 0.022), Vector2(0.001, 0.016)], Transform3D(), RED, 26); for s: float in [-1.0, 1.0]: m.torus(Vector3(s * 0.175, 0.135, 0), 0.030, 0.008, RED.darkened(0.12), 12, 5); m.of(MK.BRASS).torus(Vector3(0, 0.174, 0), 0.163, 0.006, BRASS, 26, 5)
		"lid": m.of(MK.GLAZE).lathe([Vector2(0.168, 0.0), Vector2(0.160, 0.014), Vector2(0.060, 0.040), Vector2(0.001, 0.044)], Transform3D(), RED, 26).of(MK.BRASS).ball(Vector3(0, 0.056, 0), Vector3(0.018, 0.014, 0.018), BRASS, 9)
		"cauldron": m.of(MK.IRON).lathe([Vector2(0.001, 0.0), Vector2(0.16, 0.012), Vector2(0.265, 0.095), Vector2(0.285, 0.190), Vector2(0.262, 0.262), Vector2(0.290, 0.285), Vector2(0.268, 0.285), Vector2(0.240, 0.255), Vector2(0.262, 0.180), Vector2(0.240, 0.10), Vector2(0.001, 0.03)], Transform3D(), IRON, 28); for k in 3: var a := k * TAU / 3; m.cyl(Vector3(cos(a) * 0.17, 0.02, sin(a) * 0.17), Vector3(cos(a) * 0.20, -0.055, sin(a) * 0.20), 0.020, 0.014, IRON, 7)
		"bowl": m.of(MK.GLAZE).lathe([Vector2(0.001, 0.0), Vector2(0.062, 0.0), Vector2(0.070, 0.012), Vector2(0.138, 0.082), Vector2(0.148, 0.100), Vector2(0.136, 0.100), Vector2(0.060, 0.018), Vector2(0.001, 0.014)], Transform3D(), BLUE, 24).torus(Vector3(0, 0.098, 0), 0.142, 0.007, CREAM, 24, 5)
		"plate": m.of(MK.GLAZE).lathe([Vector2(0.001, 0.0), Vector2(0.065, 0.0), Vector2(0.122, 0.014), Vector2(0.120, 0.020), Vector2(0.064, 0.008), Vector2(0.001, 0.007)], Transform3D(), CREAM, 24).torus(Vector3(0, 0.0165, 0), 0.112, 0.004, BLUE, 24, 4)
		"small": _b(m.of(MK.WOOD), -0.15, 0.15, 0.0, 0.020, -0.095, 0.095, PALE)
		"deep": m.of(MK.GLAZE).lathe([Vector2(0.001, 0.0), Vector2(0.046, 0.0), Vector2(0.086, 0.038), Vector2(0.092, 0.052), Vector2(0.084, 0.052), Vector2(0.046, 0.012), Vector2(0.001, 0.010)], Transform3D(), CREAM, 20).torus(Vector3(0, 0.044, 0), 0.0885, 0.004, RED, 20, 4)
		"dish": m.of(MK.GLAZE); _b(m, -0.17, 0.17, 0.0, 0.028, -0.115, 0.115, CREAM); for s: float in [-1.0, 1.0]: _b(m, s * 0.17 - 0.008, s * 0.17 + 0.008, 0.0, 0.066, -0.12, 0.12, CREAM); _b(m, -0.175, 0.175, 0.0, 0.066, s * 0.115 - 0.008, s * 0.115 + 0.008, CREAM); _b(m, s * 0.20 - 0.022, s * 0.20 + 0.022, 0.040, 0.054, -0.05, 0.05, BLUE)
		"tray": m.of(MK.IRON); _b(m, -0.18, 0.18, 0.0, 0.010, -0.13, 0.13, IRON.lightened(0.06)); for s: float in [-1.0, 1.0]: _b(m, s * 0.18 - 0.006, s * 0.18 + 0.006, 0.0, 0.022, -0.13, 0.13, IRON.lightened(0.06)); _b(m, -0.18, 0.18, 0.0, 0.022, s * 0.13 - 0.006, s * 0.13 + 0.006, IRON.lightened(0.06))
		"jug": m.of(MK.GLAZE).lathe([Vector2(0.001, 0.0), Vector2(0.042, 0.0), Vector2(0.056, 0.03), Vector2(0.050, 0.085), Vector2(0.040, 0.105), Vector2(0.046, 0.125), Vector2(0.038, 0.125), Vector2(0.001, 0.06)], Transform3D(), BLUE, 16).torus(Vector3(0.0, 0.07, 0.058), 0.030, 0.009, BLUE.darkened(0.1), 12, 5, 0, 0, Vector3(0, 0, PI / 2)).ball(Vector3(-0.046, 0.122, 0), Vector3(0.016, 0.008, 0.014), BLUE, 7)
		"scrap": m.of(MK.GLAZE).lathe([Vector2(0.001, 0.0), Vector2(0.050, 0.0), Vector2(0.095, 0.036), Vector2(0.090, 0.042), Vector2(0.048, 0.012), Vector2(0.001, 0.010)], Transform3D(), BLUE.lightened(0.25), 18)
		"salt": m.of(MK.WOOD).lathe([Vector2(0.001, 0.0), Vector2(0.034, 0.0), Vector2(0.044, 0.020), Vector2(0.042, 0.038), Vector2(0.036, 0.038), Vector2(0.001, 0.030)], Transform3D(), WOOD, 14).of(MK.SNOWY).ball(Vector3(0, 0.030, 0), Vector3(0.034, 0.012, 0.034), Color("fdfdfb"), 10)
		"plank": m.of(MK.WOOD); _b(m, -0.085, 0.085, 0.0, 0.50, -0.012, 0.012, Color("c08a58"), 0.004)
		"cloth": m.of(MK.CLOTH); _b(m, -0.09, 0.09, 0.0, 0.012, -0.06, 0.06, RED); for i in 3: _b(m, -0.07 + i * 0.055, -0.055 + i * 0.055, 0.004, 0.014, -0.06, 0.06, CREAM)
		"lantern": m.of(MK.IRON); _b(m, -0.05, 0.05, 0.0, 0.016, -0.05, 0.05, IRON); _b(m, -0.055, 0.055, 0.15, 0.17, -0.055, 0.055, IRON); for x: float in [-0.044, 0.044]: for z: float in [-0.044, 0.044]: m.cyl(Vector3(x, 0.0, z), Vector3(x, 0.16, z), 0.006, 0.006, IRON, 4); m.torus(Vector3(0, 0.20, 0), 0.030, 0.006, IRON, 12, 5, 0, 0, Vector3(PI / 2, 0, 0)); m.of(MK.GLASS).ball(Vector3(0, 0.075, 0), Vector3(0.024, 0.046, 0.024), Color("ffc866"), 9, 2.6)
		# over the campfire
		"crane": # one post and one arm, so that nobody has a leg of it in front of them
			m.of(MK.WOOD).cyl(Vector3(0, -0.1, 1.22), Vector3(0, 2.28, 1.22), 0.050, 0.042, World.LOG2, 9).cyl(Vector3(0, 2.14, 1.34), Vector3(0, 2.14, -0.10), 0.036, 0.030, World.LOG, 8).cyl(Vector3(0, 1.62, 1.20), Vector3(0, 2.12, 0.66), 0.026, 0.024, World.LOG, 7); m.of(MK.CLOTH).torus(Vector3(0, 2.14, 1.22), 0.062, 0.020, Color("d9b070"), 12, 6).torus(Vector3(0, 2.14, 0.0), 0.045, 0.014, Color("caa060"), 10, 5, 0, 0, Vector3(PI / 2, 0, 0))
		"ring": for k in 11: var a := TAU * k / 11.0; m.of(MK.STONE).ball(Vector3(cos(a) * 0.95, 0.085, sin(a) * 0.95), Vector3(0.262, 0.215, 0.222), World.STONE.darkened(0.42 + 0.10 * (k % 3)), 11, 0, 0, Vector3(0, a, 0))
		"chain": m.of(MK.IRON); for i in 16: m.torus(Vector3(0, i * 0.052, 0), 0.017, 0.0045, IRON.lightened(0.08), 8, 5, 0, 0, Vector3(PI / 2, (i % 2) * PI / 2, 0), Vector3(1, 1, 1.25))
		"grate": m.of(MK.IRON).torus(Vector3.ZERO, 0.60, 0.010, IRON, 44, 6); for i in 21: var x := (i - 10) * 0.057; var h := sqrt(maxf(0.0, 0.60 * 0.60 - x * x)); m.cyl(Vector3(x, 0, -h), Vector3(x, 0, h), 0.005, 0.005, IRON.lightened(0.05), 5)
		"hangers": m.of(MK.IRON); for k in 3: var a := PI / 12 + k * TAU / 3.0; m.cyl(Vector3(sin(a) * 0.60, 0, cos(a) * 0.60), Vector3(0, 0.78, 0), 0.004, 0.004, IRON, 4); m.torus(Vector3(0, 0.80, 0), 0.020, 0.005, IRON, 10, 5, 0, 0, Vector3(PI / 2, 0, 0))
		"bail": m.of(MK.IRON).tube([Vector3(-0.285, 0.25, 0), Vector3(-0.26, 0.42, 0), Vector3(-0.12, 0.55, 0), Vector3(0, 0.585, 0), Vector3(0.12, 0.55, 0), Vector3(0.26, 0.42, 0), Vector3(0.285, 0.25, 0)], 0.009, IRON.lightened(0.05), 6)
		"stones": # somewhere warm to stand, all round the ring
			m.of(MK.STONE); for k in 20: var a := k * TAU / 20.0; m.box(Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * 1.34, 0.085, cos(a) * 1.34)), Vector3(0.205, 0.135, 0.17), 0.035, World.STONE.darkened(0.04 + 0.05 * (k % 3)))
		"embers": for i in 46: var a := i * 2.4; var r := 0.12 + 0.60 * sqrt(i / 46.0); m.of(MK.STONE).ball(Vector3(cos(a) * r, 0.05 + 0.10 * (1.0 - r), sin(a) * r), Vector3(0.065, 0.042, 0.055), [Color("ff7a26"), Color("e84a18"), Color("ffae45"), Color("5a2a22")][i % 4], 7, [1.0, 0.7, 1.3, 0.04][i % 4])
		"bench": # a board on two trestles, for everything that is not fire
			m.of(MK.WOOD); for i in 3: _b(m, -1.0, 1.0, 0.505, 0.55, -0.32 + i * 0.215, -0.11 + i * 0.215, Color("b98556").darkened(0.05 * (i % 2)), 0.008); for s: float in [-0.80, 0.80]: for z: float in [-1.0, 1.0]: m.cyl(Vector3(s, 0.0, z * 0.27), Vector3(s, 0.51, z * 0.10), 0.030, 0.026, World.LOG, 7); m.cyl(Vector3(s, 0.20, -0.20), Vector3(s, 0.20, 0.20), 0.018, 0.018, World.LOG, 6)
		"smoker": # an old barrel without a bottom
			m.of(MK.WOOD); for i in 14: var a := i * TAU / 14.0; m.tube([Vector3(sin(a) * 0.205, 0, cos(a) * 0.205), Vector3(sin(a) * 0.245, 0.30, cos(a) * 0.245), Vector3(sin(a) * 0.205, 0.60, cos(a) * 0.205)], 0.036, Color("8a5e3c").darkened(0.06 * (i % 3)), 5); m.of(MK.IRON); for y: float in [0.09, 0.51]: m.torus(Vector3(0, y, 0), 0.243, 0.014, IRON, 28, 5); m.cyl(Vector3(-0.25, 0.60, 0), Vector3(0.25, 0.60, 0), 0.010, 0.010, IRON, 5)
		"triangle": m.of(MK.IRON).tube([Vector3(0.05, -0.30, 0), Vector3(0.17, -0.30, 0), Vector3(0.0, 0.0, 0), Vector3(-0.17, -0.30, 0), Vector3(0.0, -0.30, 0)], 0.014, STEEL.darkened(0.12), 6).cyl(Vector3(0, 0, 0), Vector3(0, 0.14, 0), 0.005, 0.005, Color("d9b070"), 4)
		# in the kitchen
		"stool": # with little wheels, because nobody likes climbing down for every potato
			m.of(MK.WOOD).cyl(Vector3(0, 0.355, 0), Vector3(0, 0.395, 0), 0.215, 0.215, Color("c08d5e"), 22).cyl(Vector3(0, 0.385, 0), Vector3(0, 0.40, 0), 0.185, 0.185, Color("d6a878"), 22); for k in 4: var a := k * PI / 2 + PI / 4; m.cyl(Vector3(sin(a) * 0.20, 0.05, cos(a) * 0.20), Vector3(sin(a) * 0.14, 0.36, cos(a) * 0.14), 0.022, 0.024, Color("936340"), 7); m.of(MK.IRON).ball(Vector3(sin(a) * 0.205, 0.028, cos(a) * 0.205), Vector3(0.028, 0.028, 0.028), IRON, 8).of(MK.WOOD)
			m.torus(Vector3(0, 0.17, 0), 0.175, 0.012, Color("936340"), 20, 5)
		"ovenfront": # the door with its window. What bakes is seen in there
			m.of(MK.IRON); for s: float in [-1.0, 1.0]: _b(m, s * 0.235 - 0.045, s * 0.235 + 0.045, -0.06, 0.34, -0.03, 0.05, IRON.lightened(0.04), 0.012); _b(m, -0.28, 0.28, 0.14 + s * 0.17 - 0.035, 0.14 + s * 0.17 + 0.035, -0.03, 0.05, IRON.lightened(0.04), 0.012)
			m.of(MK.GLASS).box(Transform3D(Basis(), Vector3(0, 0.14, -0.025)), Vector3(0.20, 0.14, 0.006), 0.002, Color("a8380e"), 0.30); m.of(MK.BRASS).cyl(Vector3(-0.22, 0.385, 0.075), Vector3(0.22, 0.385, 0.075), 0.012, 0.012, BRASS, 7); for s: float in [-1.0, 1.0]: m.cyl(Vector3(s * 0.18, 0.37, 0.03), Vector3(s * 0.18, 0.385, 0.075), 0.008, 0.008, BRASS, 5)
		"plate_hot": for i in 4: m.of(MK.IRON).torus(Vector3.ZERO, 0.060 + i * 0.050, 0.010, Color("ff6a24"), 26, 5, 1.6 - 0.2 * i)
	return m
