class_name CamBuild
extends RefCounted
## The seven cameras, modelled after the real ones from their outer measurements, in millimetres. x is to the right of whoever holds it, y is up, and the lens
## looks along -z. No names and no badges on them: what each one is called is written in gear.gd, and nowhere else.

const BIG := 1.75                # how much larger than life: mittens need something to hold on to
const CHROME := Color("d8d6d0"); const DIM := Color("a8a6a2"); const SKIN := Color("2a282b"); const BLACK := Color("1d1b1f"); const GLASS := Color("3a4a68"); const TAN := Color("a8683e"); const RED := Color("c83a30"); const WHITE := Color("efeae0")
static var _mesh := {}; static var _wait := {}

static func _b(m: MK, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color, r := 2.0, glow := 0.0) -> MK:
	return m.box(Transform3D(Basis(), Vector3(x0 + x1, y0 + y1, z0 + z1) * 0.0005), Vector3(absf(x1 - x0), absf(y1 - y0), absf(z1 - z0)) * 0.0005, minf(r, minf(absf(x1 - x0), minf(absf(y1 - y0), absf(z1 - z0))) * 0.45) * 0.001, c, glow)
static func _tube(m: MK, x: float, y: float, z0: float, z1: float, r0: float, r1: float, c: Color, n := 24) -> MK: return m.cyl(Vector3(x, y, z0) * 0.001, Vector3(x, y, z1) * 0.001, r0 * 0.001, r1 * 0.001, c, n)
static func _knob(m: MK, x: float, z: float, y0: float, y1: float, r: float, c: Color, n := 18) -> MK: return m.cyl(Vector3(x, y0, z) * 0.001, Vector3(x, y1, z) * 0.001, r * 0.001, r * 0.001, c, n)
## A lens from the front: rings one after the other [from, to, radius, colour], then the glass, a little way in.
static func _lens(m: MK, x: float, y: float, rings: Array, glass: float) -> void:
	for q: Array in rings: m.of(MK.BRASS if (q[3] as Color).get_luminance() > 0.4 else MK.LEATHER); _tube(m, x, y, -q[0], -q[1], q[2], q[2], q[3])
	var end: float = rings[-1][1]; m.of(MK.GLASS); _tube(m, x, y, -end + 1.5, -end - 0.6, glass, glass, GLASS, 20); m.ball(Vector3(x - glass * 0.35, y + glass * 0.35, -end - 0.8) * 0.001, Vector3(glass * 0.26, glass * 0.18, 1.2) * 0.001, Color("b8ccf0"), 8, 0.25)

static func shape(id: String) -> MK:
	var m := MK.new()
	match id:
		"leica": # 138 x 77 x 33.5. Silver above and below, black in between, round at both ends, and nothing that sticks out without a reason
			for s: float in [-1.0, 1.0]: m.of(MK.LEATHER); _knob(m, s * 55.0, 0, 14, 58, 14.5, SKIN); m.of(MK.BRASS); _knob(m, s * 55.0, 0, 0, 14, 15.0, CHROME); _knob(m, s * 55.0, 0, 58, 72, 15.0, CHROME)
			m.of(MK.LEATHER); _b(m, -56, 56, 14, 58, -14.5, 14.5, SKIN, 1); m.of(MK.BRASS); _b(m, -56, 56, 0, 14, -15, 15, CHROME, 1); _b(m, -56, 56, 58, 72, -15, 15, CHROME, 1); _b(m, -62, 30, 70, 77, -13, 13, CHROME, 2)
			m.of(MK.GLASS); _b(m, -58, -42, 60, 70, -17, -14, GLASS, 1, 0.05); _b(m, 0, 7, 62, 68, -17, -14, GLASS, 1); m.of(MK.PLAIN); _b(m, -33, -14, 61, 69, -17, -14, Color("c9ccd4"), 1)      # the finder, the second eye of the rangefinder, and the window that lights the lines
			m.of(MK.BRASS); _knob(m, 34, 0, 72, 79, 8.5, DIM); _knob(m, 51, 0, 72, 77, 9.5, CHROME); _knob(m, 51, 0, 77, 79.5, 4, DIM); _b(m, 52, 72, 73, 76, 6, 11, CHROME, 1); m.of(MK.LEATHER); _b(m, 68, 76, 72.5, 76.5, 5, 12, BLACK, 1)      # shutter dial, release, and the lever with its plastic tip
			m.of(MK.BRASS); m.cyl(Vector3(-58, 70, 0) * 0.001, Vector3(-64, 80, 0) * 0.001, 0.0085, 0.0085, DIM, 14); _b(m, -72, -60, 79, 81, -2, 2, CHROME, 0.5)      # the rewind crank, tilted: that was new
			_b(m, 24, 28, 30, 48, -18, -14, CHROME, 1); _b(m, -30, -26, 32, 50, -18, -14, CHROME, 1); _knob(m, 55, -4, 77, 78, 3, WHITE)
			_lens(m, 0, 36, [[14, 19, 26, CHROME], [19, 27, 24, DIM], [27, 36, 25.5, CHROME], [36, 42, 22, DIM], [42, 48, 23.5, CHROME], [48, 52, 21, BLACK]], 15)
		"canon": # 141 x 87 x 48, with the finder's prism in the middle
			m.of(MK.LEATHER); _b(m, -70, 70, 12, 56, -18, 18, SKIN, 6); m.of(MK.BRASS); _b(m, -70, 70, 0, 12, -18, 18, CHROME, 5); _b(m, -70, 70, 56, 68, -18, 18, CHROME, 5); m.of(MK.BRASS); _b(m, -25, 25, 56, 80, -20, 20, CHROME, 5); _b(m, -19, 19, 78, 87, -14, 18, CHROME, 5)
			m.of(MK.LEATHER); _b(m, -21, 21, 66, 79, -24, -16, BLACK, 2); m.of(MK.BRASS); _b(m, -10, 10, 86, 89, 2, 16, DIM, 1)      # where the name would be, and the shoe for a flash
			_knob(m, 42, 0, 68, 76, 11, CHROME); _knob(m, 42, 0, 76, 79, 6.5, DIM); _knob(m, 60, -8, 68, 72, 5.5, CHROME); _b(m, 44, 72, 72, 75, 6, 12, CHROME, 1); m.of(MK.LEATHER); _b(m, 62, 76, 71, 76, 6, 13, BLACK, 1); m.of(MK.BRASS); _knob(m, -52, 0, 68, 78, 11, CHROME); _b(m, -60, -44, 78, 80, -2, 2, DIM, 0.5)
			m.of(MK.LEATHER); _b(m, -64, -44, 20, 52, -22, -16, BLACK, 2); _lens(m, 0, 34, [[18, 24, 31, CHROME], [24, 32, 29, BLACK], [32, 46, 31, BLACK], [46, 50, 30, DIM], [50, 60, 29, BLACK], [60, 63, 27, BLACK]], 22)
			m.of(MK.PLAIN); for k in 9: var a := k * TAU / 9.0 + 0.2; m.ball(Vector3(cos(a) * 29.5, 34 + sin(a) * 29.5, -40) * 0.001, Vector3.ONE * 0.0018, WHITE if k % 3 else Color("5fb56a"), 5)
		"nikon": # 147 x 98 x 58 with its pointed finder. All edges, no curves
			m.of(MK.LEATHER); _b(m, -73, 73, 12, 58, -17, 17, SKIN, 3); m.of(MK.BRASS); _b(m, -73, 73, 0, 12, -17, 17, CHROME, 3); _b(m, -73, 73, 58, 68, -17, 17, CHROME, 3)
			for k in 5: _b(m, -24 + k * 4.4, 24 - k * 4.4, 68 + k * 6.0, 74 + k * 6.0, -19 + k * 2.0, 17, CHROME, 1)      # the prism, like a little roof
			m.of(MK.LEATHER); _b(m, -19, 19, 70, 79, -24, -16, BLACK, 1); m.of(MK.BRASS); _knob(m, 32, 0, 68, 75, 9.5, CHROME); _knob(m, 50, 2, 68, 73, 9, CHROME); _knob(m, 63, 2, 68, 71, 6, DIM); _b(m, 50, 74, 72, 75, 8, 13, CHROME, 1); _knob(m, -50, 0, 68, 77, 11, CHROME); _b(m, -58, -42, 77, 79, -2, 2, DIM, 0.5)
			_b(m, 36, 42, 26, 50, -23, -16, CHROME, 1); _knob(m, 39, -19, 48, 52, 4, CHROME)
			_lens(m, 0, 36, [[17, 22, 31, CHROME], [22, 30, 28, BLACK], [30, 40, 31.5, BLACK], [40, 44, 29, CHROME], [44, 74, 31.5, BLACK], [74, 82, 30, BLACK], [82, 88, 27.5, CHROME], [88, 96, 29, BLACK]], 21)
		"hassel": # 106 x 103 x 88 and then the lens. A cube with a chimney to look down into
			m.of(MK.LEATHER); _b(m, -38, 38, 4, 72, -29, 24, SKIN, 2); m.of(MK.BRASS); for s: float in [-1.0, 1.0]: _b(m, s * 38 - 2, s * 38 + 2, 2, 74, -30, 25, CHROME, 1)
			_b(m, -40, 40, 0, 5, -30, 25, CHROME, 1); _b(m, -40, 40, 71, 76, -30, 25, CHROME, 1); m.of(MK.LEATHER); _b(m, -37, 37, 6, 72, 26, 58, SKIN, 3); m.of(MK.BRASS); _b(m, -38, 38, 4, 7, 25, 58, CHROME, 1); _b(m, -38, 38, 70, 73, 25, 58, CHROME, 1); _b(m, -38, 38, 5, 72, 24.5, 26.5, CHROME, 0.5)      # the back, where the film lives
			m.of(MK.LEATHER); _b(m, -30, 30, 76, 103, 19, 22, BLACK, 1); _b(m, -30, 30, 76, 98, -28, -25, BLACK, 1); for s: float in [-1.0, 1.0]: _b(m, s * 30 - 1.5, s * 30 + 1.5, 76, 100, -27, 21, BLACK, 0.7)
			m.of(MK.GLASS); _b(m, -27, 27, 76, 78, -24, 18, Color("9fb4d0"), 0.5, 0.25); m.of(MK.BRASS); m.cyl(Vector3(40, 36, 2) * 0.001, Vector3(60, 36, 2) * 0.001, 0.015, 0.015, CHROME, 18); _b(m, 60, 66, 34, 54, -1, 5, DIM, 1)
			_knob(m, 26, -33, 10, 18, 3.5, CHROME); _lens(m, 0, 38, [[29, 38, 33, CHROME], [38, 48, 31, DIM], [48, 62, 33, CHROME], [62, 72, 31, BLACK], [72, 82, 29.5, CHROME], [82, 86, 28, BLACK]], 19)
			m.of(MK.PLAIN); for k in 12: var a := k * TAU / 12.0; m.ball(Vector3(cos(a) * 33.2, 38 + sin(a) * 33.2, -55) * 0.001, Vector3.ONE * 0.0016, BLACK if k % 4 else RED, 5)
		"sx70": # unfolded: a flat base with the picture inside, a slope of leather, and the finder standing up at the back. 103 wide, 180 long
			m.of(MK.BRASS); _b(m, -51, 51, 0, 24, -96, 84, CHROME, 3); m.of(MK.LEATHER); _b(m, -48, 48, 2, 22, 78, 86, TAN, 2); m.of(MK.BRASS); _b(m, -51, 51, 24, 92, -96, -70, CHROME, 4)
			m.of(MK.LEATHER); _b(m, -49, 49, 30, 88, -98.5, -95, BLACK, 2); for k in 12: _b(m, -49, 49, 24 + k * 5.4, 31 + k * 5.4, -72, 74 - k * 10.5, TAN if k % 3 else Color("8f5633"), 1)
			m.of(MK.BRASS); _b(m, -40, 40, 84, 96, -60, 10, CHROME, 3); _b(m, -26, 26, 92, 118, -30, 2, CHROME, 4); m.of(MK.GLASS); _b(m, -15, 15, 99, 112, 1, 4, GLASS, 1)
			_lens(m, -4, 66, [[98, 102, 19, BLACK], [102, 106, 16, CHROME], [106, 108, 14, BLACK]], 9); m.of(MK.GLASS); _tube(m, 28, 66, -98, -101, 7, 7, Color("5a6478"), 14); m.of(MK.PLAIN); _tube(m, 32, 42, -98, -103, 6.5, 6.5, RED, 14); _b(m, -46, 46, 4, 9, -98, -95, BLACK, 0.5)
		"holga": # 140 x 102 x 75. Every bit of it is plastic
			m.of(MK.PLAIN); _b(m, -68, 68, 4, 84, -18, 22, BLACK, 9); _b(m, -44, 44, 10, 80, -30, -16, Color("242227"), 7); _b(m, -22, 22, 82, 100, -20, 18, Color("242227"), 5); _b(m, -70, 70, 2, 9, -16, 20, Color("2a282d"), 3)
			m.of(MK.GLASS); _b(m, -15, 15, 86, 97, -22, -19, GLASS, 1); m.of(MK.BRASS); _b(m, -10, 10, 99, 102, -4, 14, DIM, 1); m.of(MK.PLAIN); _knob(m, 50, 2, 84, 92, 13, Color("2f2d33")); _b(m, 48, 52, 92, 96, -8, 12, Color("3a383f"), 1); _b(m, 34, 42, 46, 52, -38, -28, Color("3a383f"), 1)
			_lens(m, 0, 44, [[29, 40, 30, Color("242227")], [40, 52, 27, Color("2f2d33")], [52, 58, 24, BLACK]], 13); m.of(MK.PLAIN); for k in 4: m.ball(Vector3(-15 + k * 10, 44 + 27.5 - absf(k - 1.5) * 2.4, -46) * 0.001, Vector3(2.4, 2.0, 1.6) * 0.001, Color("e8d9a0"), 5)      # one person, three, a crowd, a mountain
		_: # the Instamatic: 106 x 63 x 53, a slab of plastic with a silver face
			m.of(MK.PLAIN); _b(m, -54, 54, 0, 60, -14, 24, BLACK, 5); m.of(MK.BRASS); _b(m, -52, 52, 6, 55, -19, -13, CHROME, 3); m.of(MK.PLAIN); _b(m, -52, 52, 40, 54, -20, -17, Color("3a3a42"), 1); _b(m, -50, -14, 58, 64, -12, 20, Color("2c2a30"), 2)
			m.of(MK.GLASS); _b(m, -8, 12, 43, 52, -22, -19, GLASS, 1); m.of(MK.BRASS); _b(m, 30, 44, 42, 52, -21, -18, WHITE, 1); m.of(MK.BRASS); _knob(m, 40, 2, 60, 64, 6, CHROME); m.of(MK.PLAIN); _b(m, 20, 50, 1, 5, 18, 30, Color("3a3a42"), 1)
			_lens(m, 2, 24, [[19, 24, 18, DIM], [24, 29, 15, BLACK]], 7)
	return m
## The model, sharp enough to look at closely. Lasts: the second one of a kind costs nothing.
static func model(id: String, fine := 0.0032) -> MeshInstance3D:
	var k := "%s %.4f" % [id, fine]; if _mesh.has(k): var m := MeshInstance3D.new(); m.mesh = _mesh[k]; return m
	if _wait.has(k) and is_instance_valid(_wait[k]) and (_wait[k] as MeshInstance3D).mesh: _mesh[k] = (_wait[k] as MeshInstance3D).mesh; return model(id, fine)
	var n: MeshInstance3D = MK.soon(func() -> MeshInstance3D: return shape(id).scaled(BIG).cubes(fine, G.lined(0.35), true, true)); _wait[k] = n
	n.tree_exiting.connect(func() -> void: if n.mesh: _mesh[k] = n.mesh); return n

static var _held := {}
## In front of the face, for everybody else to see. Whoever looks through it does not see the back of it.
static func hold(p: Player, id: String, on: bool) -> void:
	if _held.has(p) and is_instance_valid(_held[p]): (_held[p] as Node).queue_free()
	_held.erase(p); p.lens_up = on; if not on or id == "": return
	p.lens_arms = [1.55, 0.58, 0.0] if Gear.CAMERAS[id].finder == "waist" else [2.05, 0.42, 0.0]
	var n := model(id, 0.0052)
	var bits := 0; for i in Party.MOST: if i != p.seat: bits |= 1 << (10 + i)
	n.layers = bits; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; if Gear.CAMERAS[id].finder == "waist": n.position = Vector3(0, 0.44, -0.40); p.body.add_child(n)
	else: n.position = Vector3(0, -0.07, -0.33); p.head.add_child(n)
	_held[p] = n; n.visible = G.split.on      # alone there is nobody who could see it
