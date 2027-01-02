class_name Lane
extends Node3D
## Lantern Lane: a street of little shops behind the pines, a short walk from the green. This file is the bricks and the snow on them;
## who sells what is in goods.gd, who sells it in keeper.gd.

const RECT := Rect2(19.0, 26.5, 34.0, 19.0)      # level ground, and the one place outside the circle where you can walk
const MID := Vector2(36.0, 36.0)
const LEVEL := 0.4
const WAY := [Vector2(4.2, 8.0), Vector2(7.0, 15.5), Vector2(7.4, 22.5), Vector2(13.0, 30.5), Vector2(20.0, 36.0)]      # from the green, round the end of the fence, to the gate
const STABLE := Vector2(49.6, 36.0)
const W := 2.1; const D := 1.6                   # half a shop, sideways and front to back
const CX := 0.7                                  # the counter is a little to the right of the door
## id, where, which way it faces, walls (0 plaster and beams, 1 logs, 2 brick), roof (0 along the street, 1 gable to the front, 2 pointed), its two colours, chimney
const SHOPS := [
	["bakery", Vector2(23.5, 30.2), 0.0, 2, 1, "d9736a", "f7e6c8", true], ["hats", Vector2(28.9, 30.2), 0.0, 0, 2, "7a5aa6", "f2d27a", false], ["coats", Vector2(34.3, 30.2), 0.0, 1, 0, "3f7f8c", "f4ead6", true],
	["sweets", Vector2(39.7, 30.2), 0.0, 0, 1, "e07aa2", "fff3f0", false], ["balls", Vector2(45.1, 30.2), 0.0, 2, 2, "4f7fc4", "eaf4ff", false],
	["pets", Vector2(23.5, 41.8), PI, 1, 1, "5d8a56", "f5e7c4", true], ["sleds", Vector2(28.9, 41.8), PI, 0, 0, "c8553f", "f0d9a8", false], ["music", Vector2(34.3, 41.8), PI, 2, 1, "35406e", "e8c25a", false],
	["toys", Vector2(39.7, 41.8), PI, 0, 2, "d9973a", "f9efd6", true], ["home", Vector2(45.1, 41.8), PI, 1, 0, "2f6b62", "ffe0a0", false], ["film", Vector2(50.5, 30.2), 0.0, 2, 0, "8f2f3a", "f2d9a0", true], ["grocer", Vector2(50.5, 41.8), PI, 1, 1, "4f8a4a", "f6ecd0", true],
	["flowers", Vector2(29.6, 36.2), 0.0, 9, 9, "d86a86", "eaf3dc", false], ["books", Vector2(42.4, 35.8), PI, 9, 9, "8a4f3a", "efe2c4", false]]
const PLASTER := Color("efe3cd"); const BEAM := Color("6a4634"); const BRICK := Color("b77765")

## How far outside the lane a point is; less than nothing inside it.
static func off(x: float, z: float) -> float: return maxf(absf(x - MID.x) - RECT.size.x / 2, absf(z - MID.y) - RECT.size.y / 2)
static func inside(p: Vector3, m := 0.0) -> bool: return off(p.x, p.z) < m
## Must stay clear of pines, rocks and bushes: the lane itself and the way there.
static func clear(x: float, z: float, m: float) -> bool:
	if off(x, z) < m: return true
	for i in WAY.size() - 1: if Geometry2D.get_closest_point_to_segment(Vector2(x, z), WAY[i], WAY[i + 1]).distance_to(Vector2(x, z)) < 1.0 + m: return true
	return false
static func shop(id: String) -> Array:
	for s: Array in SHOPS: if s[0] == id: return s
	return []
static func cart(s: Array) -> bool: return s[3] == 9
static func xf(s: Array, up := 0.0) -> Transform3D: return G.world._xf(s[1].x, s[1].y, s[2], up)
## Where you stand to look at what is on the counter, and where the shopkeeper stands.
static func front(s: Array) -> Vector3: return xf(s) * (Vector3(0, 0, 1.55) if cart(s) else Vector3(CX, 0, D + 1.15))
static func behind(s: Array) -> Vector3: return xf(s) * (Vector3(0.0, 0.0, -0.95) if cart(s) else Vector3(CX, 0.64, D - 0.50))

# ---------------------------------------------------------------- building it
static func build(w: World) -> void:
	for s: Array in SHOPS:
		if cart(s): _cart(w, s)
		else: _shop(w, s)
	_gate(w); _fountain(w); _stable(w)
	for p: Vector2 in [Vector2(5.4, 21.5), Vector2(14.6, 29.6), Vector2(26.2, 33.4), Vector2(31.6, 38.6), Vector2(37.0, 33.4), Vector2(42.4, 38.6)]: w._lamp(p.x, p.y)
	for i in 4: var x := 23.5 + i * 5.4; var a := Vector2(x, 32.2); var b := Vector2(x + 5.4, 39.8); w._garland(4 + i, a if i % 2 == 0 else Vector2(a.x, b.y), b if i % 2 == 0 else Vector2(b.x, a.y), false)
	w._sign(5.2, 13.2, 0.35, Color("f0b040"))

static func _shop(w: World, s: Array) -> void:
	var c := MK.new(); var a := Color(s[5] as String); var b := Color(s[6] as String); var top := 2.55; var x0 := CX - 1.27; var x1 := CX + 1.27; var dk := BEAM
	var stuff: int = [MK.STONE, MK.WOOD, MK.STONE][s[3]]; var wall: Color = [PLASTER.lerp(a, 0.10), World.LOG2, BRICK.lerp(a, 0.08)][s[3]]
	var box := func(p0: Vector3, p1: Vector3, col: Color, r := 0.02, e := 0.0, snow := 0.0) -> void: c.box(Transform3D(Basis(), (p0 + p1) / 2), ((p1 - p0) / 2).abs(), r, col, e, snow)
	# the walls, with room behind the counter for somebody to stand
	c.of(MK.STONE); box.call(Vector3(-W - 0.14, -0.25, -D - 0.14), Vector3(W + 0.14, 0.30, D + 0.14), World.STONE, 0.05)
	c.of(stuff); box.call(Vector3(-W, 0.25, -D), Vector3(W, top, D - 1.0), wall)
	box.call(Vector3(-W, 0.25, D - 1.02), Vector3(x0, top, D), wall); box.call(Vector3(x1, 0.25, D - 1.02), Vector3(W, top, D), wall); box.call(Vector3(x0, 2.14, D - 0.2), Vector3(x1, top, D), wall)
	c.of(MK.WOOD); box.call(Vector3(x0, 0.25, D - 0.16), Vector3(x1, 1.0, D), a.darkened(0.12)); box.call(Vector3(x0, 0.25, D - 1.0), Vector3(x1, 0.44, D), dk)
	for i in 5: var x := lerpf(x0 + 0.2, x1 - 0.2, i / 4.0); box.call(Vector3(x - 0.17, 0.42, D - 0.02), Vector3(x + 0.17, 0.90, D + 0.035), a if i % 2 == 0 else a.lightened(0.10), 0.015)
	box.call(Vector3(x0 - 0.07, 0.98, D - 0.22), Vector3(x1 + 0.07, 1.06, D + 0.30), Color("a87a55"), 0.03)
	# what is inside: a warm back wall and shelves full of little things
	c.of(MK.PLAIN); box.call(Vector3(x0, 0.45, D - 1.03), Vector3(x1, 2.5, D - 0.96), Color("c98a5a"), 0.01, 0.16)
	c.of(MK.WOOD); for y: float in [1.22, 1.72]: box.call(Vector3(x0, y, D - 1.0), Vector3(x1, y + 0.05, D - 0.80), World.LOG2, 0.01)
	var r := RandomNumberGenerator.new(); r.seed = hash(s[0])
	if s[0] == "film": # little boxes above, cameras below
		for i in 7:
			var x := lerpf(x0 + 0.16, x1 - 0.16, i / 6.0); c.of(MK.PLAIN); for k in 2 + (i * 5) % 3: c.box(Transform3D(Basis(), Vector3(x, 1.77 + 0.05 + k * 0.10, D - 0.89)), Vector3(0.10, 0.046, 0.07), 0.008, Color([Color("f2c230"), Color("c98fc0"), Color("e0603a"), Color("d99a2f"), Color("3f9a5a"), Color("e9e4d8"), Color("3a5fa8")][(i * 3 + k) % 7]))
			if i % 2 == 0: c.of(MK.LEATHER).box(Transform3D(Basis(), Vector3(x, 1.27 + 0.10, D - 0.89)), Vector3(0.17, 0.10, 0.06), 0.02, Color("2c2a30")).of(MK.BRASS).box(Transform3D(Basis(), Vector3(x, 1.27 + 0.21, D - 0.89)), Vector3(0.16, 0.035, 0.055), 0.015, Color("d6d8dc")).cyl(Vector3(x, 1.38, D - 0.86), Vector3(x, 1.38, D - 0.76), 0.085, 0.080, Color("c4c6cc"), 12).of(MK.GLASS).ball(Vector3(x, 1.38, D - 0.76), Vector3(0.06, 0.06, 0.02), Color("3d5f9a"), 10)
	else:
		c.of(MK.GLAZE); for y: float in [1.27, 1.77]: for i in 7: var x := lerpf(x0 + 0.16, x1 - 0.16, i / 6.0); var hh := r.randf_range(0.09, 0.2); var col: Color = [a, b, a.lightened(0.3), Color("e8c25a"), Color("7fae83"), Color("d9736a"), Color("6fa3c9")][r.randi() % 7]; if r.randf() < 0.85: c.ball(Vector3(x, y + hh, D - 0.89), Vector3(0.085, hh, 0.07), col, 8, 0.10)
	c.of(MK.GLASS).ball(Vector3(CX - 0.85, 1.92, D - 0.38), Vector3(0.10, 0.13, 0.10), Color("ffcf7a"), 10, 2.0)
	# beams on plaster, logs on logs, a course of stone on brick
	c.of(MK.WOOD)
	if s[3] == 0:
		for x: float in [-W + 0.06, x0 - 0.06, W - 0.06]: box.call(Vector3(x - 0.07, 0.28, D - 0.05), Vector3(x + 0.07, top, D + 0.06), dk)
		for z: float in [-D, D]: box.call(Vector3(-W, top - 0.14, z - 0.05), Vector3(W, top, z + 0.05), dk)
		for q: float in [-1.0, 1.0]:
			for z: float in [-D + 0.06, 0.0, D - 0.06]: box.call(Vector3(q * W - 0.05, 0.28, z - 0.07), Vector3(q * W + 0.05, top, z + 0.07), dk)
			c.box(Transform3D(Basis(Vector3.RIGHT, 0.62), Vector3(q * W, 1.4, -0.8)), Vector3(0.05, 0.07, 0.95), 0.02, dk); c.box(Transform3D(Basis(Vector3.RIGHT, -0.62), Vector3(q * W, 1.4, 0.8)), Vector3(0.05, 0.07, 0.95), 0.02, dk)
	elif s[3] == 1:
		for k in 7: var y := 0.46 + k * 0.32; for q: float in [-1.0, 1.0]: c.cyl(Vector3(q * W, y, -D - 0.2), Vector3(q * W, y, D + 0.16), 0.15, 0.15, World.LOG if k % 2 else World.LOG2, 8, 0, 0.4)
		for k in 7: var y := 0.46 + k * 0.32; c.cyl(Vector3(-W - 0.2, y, -D), Vector3(W + 0.2, y, -D), 0.15, 0.15, World.LOG2 if k % 2 else World.LOG, 8, 0, 0.4)
	else:
		c.of(MK.STONE); for q: float in [-1.0, 1.0]: for k in 6: box.call(Vector3(q * W - 0.06 - 0.10 * (k % 2), 0.3 + k * 0.37, D - 0.12), Vector3(q * W + 0.06 + 0.10 * (k % 2), 0.62 + k * 0.37, D + 0.05), World.STONE.lightened(0.18), 0.02)
	# the door, with a round window, and the step before it
	c.of(MK.WOOD); box.call(Vector3(-1.78, 0.28, D - 0.02), Vector3(-0.88, 2.12, D + 0.07), dk, 0.03); box.call(Vector3(-1.70, 0.30, D + 0.02), Vector3(-0.96, 2.04, D + 0.11), a, 0.03)
	c.of(MK.GLASS).lathe([Vector2(0.001, 0.0), Vector2(0.19, 0.0), Vector2(0.17, 0.05), Vector2(0.001, 0.05)], Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(-1.33, 1.62, D + 0.10)), World.PANE, 14, 1.0)
	c.of(MK.BRASS).ball(Vector3(-1.05, 1.12, D + 0.15), Vector3.ONE * 0.05, Color("e8c25a"), 8); c.of(MK.STONE); box.call(Vector3(-1.85, -0.1, D), Vector3(-0.8, 0.16, D + 0.55), World.STONE, 0.05, 0.0, 0.7)
	# windows at the sides and the back
	for q: Array in [[Vector3(W + 0.04, 1.5, -0.35), PI / 2], [Vector3(-W - 0.04, 1.5, 0.1), -PI / 2], [Vector3(0.0, 1.5, -D - 0.04), PI]]:
		var t := Transform3D(Basis(Vector3.UP, q[1]), q[0] + Vector3(signf(q[0].x) * 0.12 if s[3] == 1 else 0.0, 0, -0.12 if s[3] == 1 and q[0].x == 0.0 else 0.0)); c.of(MK.GLASS).box(t, Vector3(0.36, 0.36, 0.03), 0.02, World.PANE, 1.0); c.of(MK.WOOD)
		for k: float in [-1.0, 1.0]: c.box(t * Transform3D(Basis(), Vector3(k * 0.39, 0, 0.02)), Vector3(0.05, 0.44, 0.05), 0.02, b); c.box(t * Transform3D(Basis(), Vector3(0, k * 0.39, 0.02)), Vector3(0.44, 0.05, 0.05), 0.02, b, 0, 1)
		c.box(t * Transform3D(Basis(), Vector3(0, 0, 0.03)), Vector3(0.022, 0.38, 0.03), 0.01, b); c.box(t * Transform3D(Basis(), Vector3(0, 0, 0.03)), Vector3(0.38, 0.022, 0.03), 0.01, b)
	# a striped awning
	c.of(MK.CLOTH); var tilt := Basis(Vector3.RIGHT, 0.34)
	for i in 9: var x := lerpf(x0 - 0.02, x1 + 0.02, (i + 0.5) / 9.0); var col := a if i % 2 == 0 else b; c.box(Transform3D(tilt, Vector3(x, 2.28, D + 0.46)), Vector3(0.143, 0.03, 0.52), 0.02, col); c.ball(Vector3(x, 2.06, D + 0.95), Vector3(0.14, 0.11, 0.04), col, 9)
	c.of(MK.WOOD); for x: float in [x0, x1]: c.cyl(Vector3(x, 1.0, D + 0.26), Vector3(x, 2.12, D + 0.86), 0.03, 0.03, b, 6)
	_roof(c, s[4], a, top, s[7])
	c.of(MK.GLASS); var lights := [Color("ff8f6b"), Color("ffd36b"), Color("8fd6a0"), Color("7fb8ff"), Color("ff9ec2")]
	for k in 13: c.ball(Vector3(lerpf(-W - 0.2, W + 0.2, k / 12.0), top - 0.02 - 0.06 * absf(sin(k * PI / 3)), D + 0.42), Vector3.ONE * 0.055, lights[k % 5], 6, 1.6)
	# a stock of what they sell on the counter, and one as big as a barrel over the door of the shop
	var on := MK.new(); icon(on, s[0]); for x: float in [x0 + 0.24, x1 - 0.24]: c.append(on, Transform3D(Basis.from_scale(Vector3.ONE * 0.36), Vector3(x, 1.05, D + 0.10)))
	c.append(on, Transform3D(Basis.from_scale(Vector3.ONE * 1.12), Vector3(CX - 0.1, 2.52, D + 0.52)))
	if s[0] == "grocer": Grocer.crates(c)
	var at := xf(s); w.part("shop_" + s[0], c, at); w.obox(s[1].x, s[1].y, W + 0.14, D + 0.14, s[2], 4.6, "shop")
	var step := at * Vector3(CX, 0, D + 0.12); w.obox(step.x, step.z, 1.34, 0.2, s[2], 1.05, "shop")
	if s[0] == "grocer": for x: float in [-1.55, -2.35]: var q := at * Vector3(x, 0, D + 0.95); w.circle(q.x, q.z, 0.42, 0.8)
	if s[7]: w.chimneys.append(at * Vector3(-1.2, 4.75, -0.7))

static func _roof(c: MK, kind: int, a: Color, top: float, smoke: bool) -> void:
	var e := 0.38; var tile := a.darkened(0.22); c.of(MK.WOOD)
	match kind:
		0, 1: # two slopes under a duvet of snow; with 1 the gable looks at the street
			var half := D if kind == 0 else W; var long := W if kind == 0 else D; var rise := 1.5 if kind == 0 else 1.95; var ang := atan2(rise, half); var sl := Vector2(half, rise).length() / 2.0 + e / 2
			for q: float in [-1.0, 1.0]:
				var b := Basis(Vector3.RIGHT, q * ang) if kind == 0 else Basis(Vector3.BACK, -q * ang); var mid := Vector3(0, top + rise / 2 - 0.10, q * (half / 2 + e * 0.42)) if kind == 0 else Vector3(q * (half / 2 + e * 0.42), top + rise / 2 - 0.10, 0)
				var h := Vector3(long + 0.36, 0.07, sl) if kind == 0 else Vector3(sl, 0.07, long + 0.36)
				c.box(Transform3D(b, mid), h, 0.05, tile); c.box(Transform3D(b, mid + b.y * 0.21), h + Vector3(0.05, 0.12, 0.05), 0.17, G.SNOW, 0, 0, 6, 0.08)
				for g in 12: # the gable, in steps as the cubes would have it
					var u := (g + 0.5) / 12.0; var hw := half * (1.0 - u); var at := Vector3(q * (long - 0.06), top + rise * u - 0.04, 0) if kind == 0 else Vector3(0, top + rise * u - 0.04, q * (long - 0.06))
					c.box(Transform3D(Basis(), at), Vector3(0.06, rise / 24.0 + 0.01, hw) if kind == 0 else Vector3(hw, rise / 24.0 + 0.01, 0.06), 0.005, PLASTER.lerp(a, 0.22))
			if kind == 1: c.of(MK.GLASS).lathe([Vector2(0.001, 0.0), Vector2(0.24, 0.0), Vector2(0.21, 0.06), Vector2(0.001, 0.06)], Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(-1.0, top + 0.42, D + 0.0)), World.PANE, 16, 1.0)
		2: # a pointed hat of a roof, a little bent at the tip
			var sq := Transform3D(Basis.from_scale(Vector3(1, 1, (D + e) / (W + e))) * Basis(Vector3.UP, PI / 4), Vector3.ZERO); var k := sqrt(2.0) * (W + e)
			c.lathe([Vector2(k, top - 0.12), Vector2(k * 0.98, top + 0.02), Vector2(k * 0.52, top + 1.02), Vector2(k * 0.22, top + 2.05), Vector2(0.02, top + 2.95)], sq, tile, 4)
			c.lathe([Vector2(k * 0.99, top + 0.04), Vector2(k * 1.0, top + 0.20), Vector2(k * 0.57, top + 1.18), Vector2(k * 0.27, top + 2.12), Vector2(0.05, top + 2.66)], sq, G.SNOW, 4)
			c.of(MK.BRASS).cyl(Vector3(0, top + 2.6, 0), Vector3(0.06, top + 3.25, 0), 0.05, 0.02, Color("e8c25a"), 7); c.ball(Vector3(0.06, top + 3.28, 0), Vector3.ONE * 0.09, Color("e8c25a"), 9)
	if smoke:
		c.of(MK.STONE).box(Transform3D(Basis(), Vector3(-1.2, top + 1.05, -0.7)), Vector3(0.27, 0.95, 0.27), 0.04, World.STONE.lerp(Color("9a6455"), 0.5)); c.of(MK.WOOD).box(Transform3D(Basis(), Vector3(-1.2, top + 2.04, -0.7)), Vector3(0.33, 0.09, 0.33), 0.07, G.SNOW)

## What a shop sells, in one shape, about as high as it is wide. Also stands on the counter, and is drawn in the shop's page.
static func icon(c: MK, id: String) -> void:
	var gold := Color("f0c050"); var red := Color("d9534a"); var cream := Color("fff3df")
	match id:
		"film": # a roll of film, with its tongue out
			c.of(MK.PLAIN).cyl(Vector3(-0.06, 0.03, 0), Vector3(-0.06, 0.52, 0), 0.17, 0.17, Color("f2c230"), 20).cyl(Vector3(-0.06, 0.0, 0), Vector3(-0.06, 0.05, 0), 0.19, 0.19, Color("2a282b"), 20).cyl(Vector3(-0.06, 0.50, 0), Vector3(-0.06, 0.55, 0), 0.19, 0.19, Color("2a282b"), 20).cyl(Vector3(-0.06, 0.55, 0), Vector3(-0.06, 0.61, 0), 0.07, 0.07, Color("2a282b"), 12)
			c.box(Transform3D(Basis(), Vector3(-0.06, 0.28, 0)), Vector3(0.172, 0.06, 0.172), 0.05, red).of(MK.LEATHER).box(Transform3D(Basis(), Vector3(0.26, 0.28, 0.06)), Vector3(0.20, 0.19, 0.012), 0.006, Color("5a4038")); c.of(MK.PLAIN); for i in 5: for q: float in [-0.155, 0.155]: c.box(Transform3D(Basis(), Vector3(0.11 + i * 0.075, 0.28 + q, 0.075)), Vector3(0.018, 0.014, 0.006), 0.003, cream)
		"bakery":
			c.of(MK.CLOTH).lathe([Vector2(0.001, 0), Vector2(0.24, 0), Vector2(0.34, 0.36), Vector2(0.001, 0.36)], Transform3D(), Color("e8a35a"), 14, 0, 0, 7, 0.08)
			c.of(MK.PLAIN).ball(Vector3(0, 0.42, 0), Vector3(0.38, 0.16, 0.38), Color("ffc4d2"), 16).ball(Vector3(0.02, 0.58, 0), Vector3(0.28, 0.13, 0.28), Color("ffd3dd"), 14).ball(Vector3(0, 0.71, 0), Vector3(0.16, 0.12, 0.16), Color("ffe3ea"), 12).of(MK.GLAZE).ball(Vector3(0, 0.86, 0), Vector3.ONE * 0.09, red, 10, 0.15)
		"hats":
			c.of(MK.CLOTH).lathe([Vector2(0.001, 0), Vector2(0.44, 0), Vector2(0.45, 0.07), Vector2(0.27, 0.08), Vector2(0.25, 0.4), Vector2(0.31, 0.76), Vector2(0.001, 0.78)], Transform3D(), Color("4a3b78"), 18).lathe([Vector2(0.275, 0.09), Vector2(0.27, 0.22)], Transform3D(Basis.from_scale(Vector3(1.05, 1, 1.05)), Vector3.ZERO), gold, 18)
		"coats":
			c.of(MK.KNIT).ball(Vector3(0, 0.36, 0), Vector3.ONE * 0.36, Color("4fa3b0"), 18); for i in 4: c.torus(Vector3(0, 0.36, 0), 0.335, 0.05, Color("7fcbd3") if i % 2 else Color("2f7f8c"), 20, 6, 0, 0, Vector3(i * 0.75, 0, i * 0.5))
			c.of(MK.WOOD); for q: float in [-1.0, 1.0]: c.cyl(Vector3(-q * 0.30, 0.10, 0.1), Vector3(q * 0.36, 0.92, -0.05), 0.03, 0.03, Color("e9cf9a"), 6).ball(Vector3(q * 0.37, 0.93, -0.05), Vector3.ONE * 0.065, red, 8)
		"sweets":
			c.of(MK.GLAZE).ball(Vector3(0, 0.4, 0), Vector3(0.30, 0.30, 0.30), Color("ff7fa8"), 16, 0.12); for i in 3: c.torus(Vector3(0, 0.4, 0), 0.285, 0.045, cream, 18, 6, 0.12, 0, Vector3(0, 0, PI / 2), Vector3(1, 1, 1)) if i == 0 else c.torus(Vector3([0, 0.17, -0.17][i], 0.4, 0), 0.235, 0.035, cream, 16, 6, 0.12, 0, Vector3(0, 0, PI / 2))
			for q: float in [-1.0, 1.0]: c.of(MK.CLOTH).lathe([Vector2(0.05, 0.27), Vector2(0.20, 0.50), Vector2(0.001, 0.46)], Transform3D(Basis(Vector3.BACK, -q * PI / 2), Vector3(0, 0.4, 0)), Color("ffd3e0"), 10, 0, 0, 5, 0.12)
		"balls":
			for q: Array in [[Vector3(-0.27, 0.24, 0.02), "ffb3cf"], [Vector3(0.27, 0.24, 0.02), "a9e6c6"], [Vector3(0, 0.24, -0.2), "a9cdf7"], [Vector3(0.0, 0.62, 0.0), "ffdf85"]]: c.of(MK.SNOWY).ball(q[0], Vector3.ONE * 0.25, Color(q[1] as String), 14, 0.08)
		"pets":
			c.of(MK.FUR).ball(Vector3(0, 0.30, 0), Vector3(0.30, 0.24, 0.11), cream, 14, 0.05); for q: Vector2 in [Vector2(-0.33, 0.50), Vector2(-0.13, 0.70), Vector2(0.13, 0.70), Vector2(0.33, 0.50)]: c.ball(Vector3(q.x, q.y, 0), Vector3(0.105, 0.14, 0.10), cream, 10, 0.05)
		"sleds":
			var t := Transform3D(Basis(Vector3.RIGHT, -1.15), Vector3(0, 0.45, 0)); c.of(MK.WOOD); for i in 3: c.box(t * Transform3D(Basis(), Vector3((i - 1) * 0.17, 0.10, 0)), Vector3(0.075, 0.025, 0.46), 0.02, Color("c98a55"))
			for q: float in [-1.0, 1.0]: c.of(MK.GLAZE).tube([t * Vector3(q * 0.24, 0, 0.46), t * Vector3(q * 0.24, 0, -0.36), t * Vector3(q * 0.24, 0.07, -0.52), t * Vector3(q * 0.24, 0.22, -0.52)], 0.04, red, 7)
		"music":
			c.of(MK.BRASS); for q: float in [-1.0, 1.0]: c.ball(Vector3(q * 0.23 - 0.06, 0.14, 0), Vector3(0.15, 0.11, 0.09), gold, 12, 0.2, 0, Vector3(0, 0, 0.4)).cyl(Vector3(q * 0.23 + 0.07, 0.16, 0), Vector3(q * 0.23 + 0.07, 0.78, 0), 0.04, 0.04, gold, 7, 0.2)
			c.box(Transform3D(Basis(Vector3.BACK, 0.12), Vector3(0.07, 0.80, 0)), Vector3(0.28, 0.065, 0.045), 0.02, gold, 0.2)
		"toys":
			c.of(MK.GLAZE).box(Transform3D(Basis(), Vector3(0.20, 0.42, 0)), Vector3(0.20, 0.26, 0.20), 0.03, red).cyl(Vector3(-0.42, 0.32, 0), Vector3(0.05, 0.32, 0), 0.17, 0.17, Color("3f7f6b"), 12).cyl(Vector3(-0.30, 0.45, 0), Vector3(-0.30, 0.76, 0), 0.06, 0.09, gold, 9).box(Transform3D(Basis(), Vector3(0.20, 0.71, 0)), Vector3(0.25, 0.035, 0.25), 0.02, gold)
			for x: float in [-0.30, 0.0, 0.28]: for q: float in [-1.0, 1.0]: c.cyl(Vector3(x, 0.12, q * 0.17), Vector3(x, 0.12, q * 0.23), 0.12, 0.12, Color("3a3348"), 10)
		"home": star(c, Vector3(0, 0.42, 0), 0.42, Color("ffd873"), 1.7)
		"flowers":
			c.of(MK.EAR); for i in 6: var a := i * TAU / 6.0; c.ball(Vector3(cos(a) * 0.25, 0.56 + sin(a) * 0.25, 0), Vector3(0.16, 0.16, 0.06), Color("ff9ec2") if i % 2 else Color("ffc0d8"), 10, 0.05)
			c.ball(Vector3(0, 0.56, 0.03), Vector3(0.14, 0.14, 0.08), gold, 10, 0.1).of(MK.NEEDLE).cyl(Vector3(0, 0, 0), Vector3(0, 0.42, 0), 0.04, 0.035, Color("4f8a56"), 6).ball(Vector3(0.12, 0.17, 0), Vector3(0.12, 0.05, 0.05), Color("5f9a62"), 8, 0, 0, Vector3(0, 0, 0.5))
		"grocer": # a basket, with everything looking out of it
			c.of(MK.CLOTH).lathe([Vector2(0.001, 0), Vector2(0.26, 0), Vector2(0.36, 0.26), Vector2(0.38, 0.32), Vector2(0.33, 0.32), Vector2(0.001, 0.20)], Transform3D(), Color("c08a4e"), 16, 0, 0, 16, 0.05); var arc := []; for k in 11: var a := PI * k / 10.0; arc.append(Vector3(cos(a) * 0.35, 0.30 + sin(a) * 0.42, 0.0)); c.tube(arc, 0.032, Color("a8743c"), 7)
			c.of(MK.GLAZE).ball(Vector3(-0.17, 0.40, 0.06), Vector3.ONE * 0.13, red, 12, 0.08).ball(Vector3(0.16, 0.38, 0.10), Vector3(0.14, 0.11, 0.11), gold, 12, 0.08).of(MK.NEEDLE).ball(Vector3(0.0, 0.44, -0.10), Vector3.ONE * 0.16, Color("7fb25a"), 12).of(MK.PLAIN).cyl(Vector3(0.05, 0.34, 0.12), Vector3(0.0, 0.66, 0.16), 0.06, 0.045, Color("f08a34"), 9)
		"books":
			for q: float in [-1.0, 1.0]: var t := Transform3D(Basis(Vector3.UP, 0.0) * Basis(Vector3.BACK, q * 0.28) * Basis(Vector3.RIGHT, 0.5), Vector3(q * 0.23, 0.42, 0)); c.of(MK.LEATHER).box(t * Transform3D(Basis(), Vector3(0, -0.03, 0)), Vector3(0.25, 0.03, 0.34), 0.015, red); c.of(MK.CLOTH).box(t * Transform3D(Basis(), Vector3(0, 0.03, 0)), Vector3(0.22, 0.04, 0.30), 0.02, cream)
static func star(c: MK, p: Vector3, r: float, col: Color, e: float) -> void:
	c.of(MK.GLASS); for k in 5: var a := PI / 2 + TAU * k / 5; c.cyl(p, p + Vector3(cos(a), sin(a), 0) * r, r * 0.36, 0.01, col, 6, e)

static func _cart(w: World, s: Array) -> void:
	var c := MK.new(); var a := Color(s[5] as String); var b := Color(s[6] as String)
	c.of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 0.80, 0)), Vector3(1.05, 0.20, 0.55), 0.04, a).box(Transform3D(Basis(), Vector3(0, 1.02, 0)), Vector3(1.13, 0.04, 0.63), 0.03, World.LOG2)
	for x: float in [-0.68, 0.68]: for q: float in [-1.0, 1.0]: c.torus(Vector3(x, 0.40, q * 0.60), 0.32, 0.05, BEAM, 18, 6, 0, 0, Vector3(PI / 2, 0, 0)); c.cyl(Vector3(x, 0.40, q * 0.56), Vector3(x, 0.40, q * 0.66), 0.08, 0.08, b, 8); for i in 3: var t := i * PI / 3; c.cyl(Vector3(x - cos(t) * 0.3, 0.40 - sin(t) * 0.3, q * 0.60), Vector3(x + cos(t) * 0.3, 0.40 + sin(t) * 0.3, q * 0.60), 0.022, 0.022, BEAM, 5)
	for x: float in [-1.0, 1.0]: for z: float in [-0.52, 0.52]: c.cyl(Vector3(x, 1.0, z), Vector3(x, 2.25, z), 0.035, 0.035, b, 6)
	c.of(MK.CLOTH); for i in 9: var x := (i - 4) * 0.265; var col := a if i % 2 == 0 else b; for q: float in [-1.0, 1.0]: c.box(Transform3D(Basis(Vector3.RIGHT, q * 0.36), Vector3(x, 2.36, q * 0.36)), Vector3(0.133, 0.03, 0.44), 0.02, col); c.ball(Vector3(x, 2.15, q * 0.80), Vector3(0.13, 0.10, 0.035), col, 8)
	c.of(MK.PLAIN).box(Transform3D(Basis(), Vector3(0, 2.56, 0)), Vector3(1.18, 0.07, 0.36), 0.06, G.SNOW, 0, 0, 5, 0.05)
	c.of(MK.GLASS).ball(Vector3(0, 2.08, 0), Vector3(0.09, 0.12, 0.09), Color("ffcf7a"), 10, 2.0); var r := RandomNumberGenerator.new(); r.seed = 4
	for i in 14: # buckets of flowers, or rows of books
		var x := lerpf(-0.95, 0.95, (i % 7) / 6.0); var z := 0.34 if i < 7 else -0.02
		if s[0] == "flowers":
			c.of(MK.GLAZE).cyl(Vector3(x, 1.05, z), Vector3(x, 1.22, z), 0.08, 0.10, Color("9ab6c4"), 8); for k in 4: c.of(MK.EAR).ball(Vector3(x + r.randf_range(-0.08, 0.08), 1.32 + r.randf() * 0.14, z + r.randf_range(-0.07, 0.07)), Vector3.ONE * 0.06, [Color("ff9ec2"), Color("fff3f6"), Color("ffd36b"), Color("c3a6ee"), Color("ff8f7a")][(i + k / 2) % 5], 7, 0.05)
		else: var h := r.randf_range(0.13, 0.2); c.of(MK.LEATHER).box(Transform3D(Basis(Vector3.BACK, r.randf_range(-0.1, 0.1)), Vector3(x, 1.06 + h, z)), Vector3(0.05 + r.randf() * 0.03, h, 0.10), 0.01, [Color("b5524a"), Color("3f7f6b"), Color("4a6fb5"), Color("c98a3c"), Color("8a5aa8")][r.randi() % 5])
	var on := MK.new(); icon(on, s[0]); c.append(on, Transform3D(Basis.from_scale(Vector3.ONE * 0.85), Vector3(0, 2.60, 0)))
	w.part("shop_" + s[0], c, xf(s)); w.obox(s[1].x, s[1].y, 1.12, 0.72, s[2], 2.4, "shop")

static func _gate(w: World) -> void:
	var c := MK.new(); c.of(MK.WOOD)
	for q: float in [-1.0, 1.0]: c.cyl(Vector3(q * 2.1, -0.2, 0), Vector3(q * 2.1, 2.9, 0), 0.15, 0.13, World.LOG, 9, 0, 0.6); c.ball(Vector3(q * 2.1, 2.98, 0), Vector3(0.2, 0.12, 0.2), G.SNOW, 9)
	var arc := []; for k in 15: var a := PI * k / 14.0; arc.append(Vector3(-cos(a) * 2.1, 2.6 + sin(a) * 0.95, 0))
	c.tube(arc, 0.10, World.LOG2, 8, 0, 0.8); c.of(MK.NEEDLE).tube(arc.map(func(p: Vector3) -> Vector3: return p + Vector3(0, -0.12, 0)), 0.11, Color("3f6b4a"), 8, 0, 0.35)
	for k in range(1, 14): c.of(MK.GLASS).ball(arc[k] + Vector3(0, -0.22, 0.09 if k % 2 else -0.09), Vector3.ONE * 0.07, [Color("ffd36b"), Color("ff8f6b"), Color("8fd6ff"), Color("ff9ec2")][k % 4], 7, 1.7)
	star(c, Vector3(0, 3.86, 0), 0.40, Color("ffd873"), 2.0); var at := WAY[-1] as Vector2; w.part("lanegate", c, w._xf(at.x, at.y, PI / 2)); for q: float in [-2.1, 2.1]: w.circle(at.x, at.y + q, 0.18, 2.8)
	w._glow_light(w.at(at.x, at.y, 2.7), Color("ffd08a"), 1.5, 8.0)

static func _fountain(w: World) -> void:
	var c := MK.new(); var ice := Color("bfe3f5"); c.of(MK.STONE).lathe([Vector2(1.18, 0), Vector2(1.25, 0.12), Vector2(1.2, 0.46), Vector2(1.06, 0.48), Vector2(1.04, 0.34), Vector2(0.001, 0.32)], Transform3D(), World.STONE.lightened(0.08), 24, 0, 0.7)
	c.lathe([Vector2(0.26, 0.3), Vector2(0.17, 0.5), Vector2(0.15, 1.1), Vector2(0.24, 1.2)], Transform3D(), World.STONE, 12).lathe([Vector2(0.05, 1.16), Vector2(0.62, 1.34), Vector2(0.66, 1.42), Vector2(0.001, 1.40)], Transform3D(), World.STONE.lightened(0.08), 18, 0, 0.8)
	c.of(MK.GLAZE).lathe([Vector2(0.001, 0.40), Vector2(1.04, 0.40), Vector2(1.04, 0.36)], Transform3D(), ice, 24, 0.10); for i in 14: var a := i * TAU / 14.0; var l := 0.32 + 0.22 * sin(i * 2.3); c.cyl(Vector3(cos(a) * 0.60, 1.36, sin(a) * 0.60), Vector3(cos(a) * 0.63, 1.36 - l, sin(a) * 0.63), 0.045, 0.012, ice, 6, 0.14)
	for i in 7: var a := i * TAU / 7.0; c.tube([Vector3(cos(a) * 0.05, 1.4, sin(a) * 0.05), Vector3(cos(a) * 0.16, 1.92, sin(a) * 0.16), Vector3(cos(a) * 0.34, 2.02, sin(a) * 0.34), Vector3(cos(a) * 0.46, 1.66, sin(a) * 0.46)], 0.05, ice.lightened(0.2), 6, 0.18)
	star(c, Vector3(0, 2.32, 0), 0.26, Color("cfeaff"), 1.5); w.part("fountain", c, w._xf(MID.x, MID.y, 0.0)); w.circle(MID.x, MID.y, 1.25, 2.4)
	w.lamps.append({"p": w.at(MID.x, MID.y, 2.0), "col": Color("a9cfff"), "e": 0.9, "r": 7.0})

## A round pavilion with a star on top, straw on the floor, and room for somebody with a horn.
static func _stable(w: World) -> void:
	var c := MK.new(); var R := 2.05; var rose := Color("e8a3c0"); var lilac := Color("b9a3e0")
	c.of(MK.FUR).lathe([Vector2(0.001, 0.09), Vector2(1.7, 0.07), Vector2(1.95, 0.0)], Transform3D(), Color("d9b46a"), 22)
	for i in 8:
		var a := i * TAU / 8.0 + PI / 8; var p := Vector3(cos(a) * R, 0, sin(a) * R); c.of(MK.WOOD).cyl(p - Vector3.UP * 0.2, p + Vector3.UP * 2.3, 0.10, 0.09, Color("f4ead6"), 8)
		var q := Vector3(cos(a + PI / 4) * R, 0, sin(a + PI / 4) * R); if i not in [1]: for y: float in [0.45, 0.85]: c.cyl(p + Vector3.UP * y, q + Vector3.UP * y, 0.05, 0.05, rose, 6, 0, 0.8)
		var at := w._xf(STABLE.x, STABLE.y, -PI / 2) * p; w.circle(at.x, at.z, 0.12, 2.3); if i not in [1]: for k: float in [0.25, 0.5, 0.75]: var m := w._xf(STABLE.x, STABLE.y, -PI / 2) * p.lerp(q, k); w.circle(m.x, m.z, 0.22, 0.9)
		c.of(MK.GLASS).ball(p * 1.04 + Vector3.UP * 2.22, Vector3.ONE * 0.075, [Color("ffd36b"), Color("ff9ec2")][i % 2], 7, 1.7)
	c.of(MK.CLOTH); for i in 16: # a tent of sixteen strips, two colours by turns
		var a0 := i * TAU / 16.0; var strip := MK.new().of(MK.CLOTH).lathe([Vector2(R + 0.42, 2.2), Vector2(R + 0.36, 2.38), Vector2(1.25, 2.95), Vector2(0.42, 3.75), Vector2(0.05, 4.4)], Transform3D(), rose if i % 2 == 0 else lilac, 64)
		var keep := MK.new().of(MK.CLOTH); _wedge(strip, keep, a0, a0 + TAU / 16.0); c.append(keep, Transform3D())
	c.of(MK.PLAIN).lathe([Vector2(R + 0.10, 2.56), Vector2(1.22, 3.06), Vector2(0.50, 3.76), Vector2(0.30, 4.0)], Transform3D(), G.SNOW, 24, 0, 0, 9, 0.12)
	star(c, Vector3(0, 4.62, 0), 0.42, Color("ffe08a"), 2.2); w.part("stable", c, w._xf(STABLE.x, STABLE.y, -PI / 2)); w._glow_light(w.at(STABLE.x, STABLE.y, 2.2), Color("ffc9d8"), 1.3, 8.0)
## The triangles of `from` that lie between two bearings.
static func _wedge(from: MK, to: MK, a0: float, a1: float) -> void:
	for i in range(0, from.ix.size(), 3):
		var m := (from.v[from.ix[i]] + from.v[from.ix[i + 1]] + from.v[from.ix[i + 2]]) / 3.0; var a := fposmod(atan2(m.z, m.x), TAU)
		if a < a0 or a >= a1: continue
		for k in 3: var j := from.ix[i + k]; to.ix.append(to.v.size()); to.v.append(from.v[j]); to.n.append(from.n[j]); to.c.append(from.c[j]); to.u.append(from.u[j]); to.u2.append(from.u2[j])
