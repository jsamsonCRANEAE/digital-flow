class_name HarbourThings
extends RefCounted
## Everything in the harbour town that is not a house: what lies on the quay, the market, the station, the lighthouse, the park, the beach and the boats.
## Every model stands on y = 0 with its front towards +z, except boats: they float at y = 0 and sail towards -z, like everybody else who walks.
## harbour.gd says what stands where (THINGS); a function here has the same name as the thing.

const WHITE := HarbourBuild.WHITE; const CREAM := HarbourBuild.CREAM; const DARK := HarbourBuild.DARK; const OAK := HarbourBuild.OAK; const PINE := HarbourBuild.PINE; const STONE := HarbourBuild.STONE; const STONE2 := HarbourBuild.STONE2; const IRON := HarbourBuild.IRON; const BRASS := HarbourBuild.BRASS
const RED := HarbourBuild.RED; const CORAL := HarbourBuild.CORAL; const ROSE := HarbourBuild.ROSE; const BUTTER := HarbourBuild.BUTTER; const OCHRE := HarbourBuild.OCHRE; const MINT := HarbourBuild.MINT; const TEAL := HarbourBuild.TEAL; const SKY := HarbourBuild.SKY; const NAVY := HarbourBuild.NAVY; const LILAC := HarbourBuild.LILAC; const STRAW := HarbourBuild.STRAW; const LEAF := HarbourBuild.LEAF; const LEAF2 := HarbourBuild.LEAF2
const GLOW := Color("ffd58a"); const GREEN := Color("3f5a4e"); const NET := Color("6f8f86"); const BRICK := Color("bd6a50")
const TAU12 := TAU / 12.0
static func kit() -> HarbourBuild.Kit: return HarbourBuild.Kit.new()
static func xf(p: Vector3, b := Basis()) -> Transform3D: return Transform3D(b, p)

# ---------------------------------------------------------------- on the quay
static func bollard() -> MK: return kit().of(MK.IRON).turn([Vector2(0.24, 0), Vector2(0.24, 0.08), Vector2(0.15, 0.12), Vector2(0.14, 0.38), Vector2(0.23, 0.46), Vector2(0.21, 0.58), Vector2(0.001, 0.62)], Vector3.ZERO, IRON, 14).of(MK.CLOTH).hoop(Vector3(0, 0.17, 0), 0.19, 0.04, STRAW).hoop(Vector3(0, 0.25, 0), 0.18, 0.04, STRAW.darkened(0.1)).m
static func ladder() -> MK: # down the wall, for whoever fell in
	var q := kit().of(MK.IRON); for s: float in [-0.24, 0.24]: q.b(s - 0.03, s + 0.03, -2.6, 0.55, 0.06, 0.12, IRON).b(s - 0.03, s + 0.03, 0.5, 0.56, -0.35, 0.12, IRON)
	for i in 10: q.b(-0.24, 0.24, -2.4 + i * 0.28, -2.34 + i * 0.28, 0.05, 0.12, IRON)
	return q.m
static func _crate(q: HarbourBuild.Kit, t: Transform3D, h: Vector3, c: Color) -> void:
	q.of(MK.WOOD); for s: float in [-1.0, 1.0]: for i in 3: var y := lerpf(-h.y, h.y, (i + 0.5) / 3.0); q.t(t * xf(Vector3(0, y, s * h.z)), Vector3(h.x, h.y * 0.27, 0.03), c.darkened(0.08 * (i % 2))).t(t * xf(Vector3(s * h.x, y, 0)), Vector3(0.03, h.y * 0.27, h.z), c.darkened(0.05 + 0.08 * (i % 2)))
	for x: float in [-1.0, 1.0]: for z: float in [-1.0, 1.0]: q.t(t * xf(Vector3(x * h.x, 0, z * h.z)), Vector3(0.05, h.y + 0.02, 0.05), c.darkened(0.22))
	q.t(t * xf(Vector3(0, -h.y + 0.04, 0)), Vector3(h.x, 0.03, h.z), c.darkened(0.3))
static func crates(kind := 0) -> MK:
	var q := kit(); q.r.seed = 3 + kind; var turn := func(a: float) -> Basis: return Basis(Vector3.UP, a)
	_crate(q, xf(Vector3(0, 0.26, 0), turn.call(0.08)), Vector3(0.46, 0.25, 0.34), PINE); _crate(q, xf(Vector3(0.06, 0.78, 0.02), turn.call(-0.14)), Vector3(0.44, 0.24, 0.32), OAK)
	if kind == 0:
		_crate(q, xf(Vector3(0.98, 0.24, 0.1), turn.call(0.3)), Vector3(0.38, 0.23, 0.34), SKY.darkened(0.15)); for i in 7: q.of(MK.GLAZE).ball(Vector3(0.98 + q.r.randf_range(-0.24, 0.24), 0.46, 0.1 + q.r.randf_range(-0.2, 0.2)), Vector3.ONE * 0.09, BUTTER if i % 3 else LEAF2, 6)      # lemons
	elif kind == 1: barrel_(q, Vector3(0.95, 0, 0.12)); barrel_(q, Vector3(0.75, 0, -0.62)); q.of(MK.CLOTH).hoop(Vector3(0.06, 1.09, 0.02), 0.20, 0.06, STRAW).hoop(Vector3(0.06, 1.18, 0.02), 0.17, 0.06, STRAW.darkened(0.12))
	else: _crate(q, xf(Vector3(-0.95, 0.26, 0.05), turn.call(-0.2)), Vector3(0.36, 0.25, 0.34), CORAL); for i in 6: q.of(MK.PLAIN).ball(Vector3(-0.95 + q.r.randf_range(-0.2, 0.2), 0.48, 0.05 + q.r.randf_range(-0.2, 0.2)), Vector3(0.10, 0.08, 0.08), Color("c79a5a"), 6)      # potatoes for the chowder
	return q.m
static func barrel_(q: HarbourBuild.Kit, p: Vector3) -> void: q.of(MK.WOOD).turn([Vector2(0.26, 0), Vector2(0.33, 0.28), Vector2(0.33, 0.52), Vector2(0.27, 0.82), Vector2(0.24, 0.82), Vector2(0.24, 0.76), Vector2(0.001, 0.76)], p, OAK, 14).of(MK.IRON); for y: float in [0.16, 0.64]: q.hoop(p + Vector3(0, y, 0), 0.315, 0.025, IRON)
static func barrels() -> MK: var q := kit(); barrel_(q, Vector3.ZERO); barrel_(q, Vector3(0.72, 0, 0.1)); barrel_(q, Vector3(0.34, 0, 0.66)); return q.m
static func pot_(q: HarbourBuild.Kit, t: Transform3D, c: Color) -> void: # a lobster pot: a little barn of hoops and net. Today nobody is at home in it
	q.of(MK.WOOD).t(t * xf(Vector3(0, 0.03, 0)), Vector3(0.42, 0.03, 0.26), OAK); for i in 4: for k in 6: var a := PI * k / 6.0; var b := PI * (k + 1) / 6.0; var x := lerpf(-0.40, 0.40, i / 3.0); q.bar(t * Vector3(x, 0.05 + sin(a) * 0.34, cos(a) * 0.25), t * Vector3(x, 0.05 + sin(b) * 0.34, cos(b) * 0.25), 0.04, 0.04, OAK.darkened(0.15))
	for k in range(1, 6): var a := PI * k / 6.0; q.of(MK.CLOTH).bar(t * Vector3(-0.40, 0.05 + sin(a) * 0.34, cos(a) * 0.25), t * Vector3(0.40, 0.05 + sin(a) * 0.34, cos(a) * 0.25), 0.03, 0.03, c)
static func pots() -> MK: var q := kit(); pot_(q, xf(Vector3(-0.45, 0, 0)), NET); pot_(q, xf(Vector3(0.45, 0, 0.04), Basis(Vector3.UP, 0.1)), CORAL); pot_(q, xf(Vector3(0.0, 0.42, 0.0), Basis(Vector3.UP, -0.15)), NET); pot_(q, xf(Vector3(0.1, 0, 0.66), Basis(Vector3.UP, 0.5)), TEAL); q.of(MK.CLOTH).rope([Vector3(0.5, 0.05, 0.7), Vector3(0.9, 0.04, 0.6), Vector3(0.95, 0.04, 0.2), Vector3(0.75, 0.04, 0.3)], 0.03, STRAW).of(MK.GLAZE).ball(Vector3(0.72, 0.12, 0.34), Vector3(0.11, 0.15, 0.11), RED, 9); return q.m
static func coil() -> MK:
	var q := kit().of(MK.CLOTH); for i in 5: q.hoop(Vector3(0.01 * (i % 2), 0.05 + i * 0.085, 0), 0.30 - 0.015 * i, 0.05, STRAW.darkened(0.06 * (i % 2)), Vector3.ZERO, 18)
	return q.rope([Vector3(0.3, 0.05, 0), Vector3(0.55, 0.04, 0.15), Vector3(0.75, 0.04, -0.05)], 0.045, STRAW).m
static func nets() -> MK: # a heap of net with corks in it
	var q := kit().of(MK.CLOTH); q.ball(Vector3(0, 0.16, 0), Vector3(0.75, 0.30, 0.5), NET, 14).ball(Vector3(0.3, 0.30, 0.1), Vector3(0.42, 0.22, 0.34), NET.darkened(0.12), 12); for i in 40: var a := q.r.randf() * TAU; var l := q.r.randf(); q.b(cos(a) * 0.74 * l - 0.03, cos(a) * 0.74 * l + 0.03, 0.2 + 0.24 * (1.0 - l * l), 0.30 + 0.24 * (1.0 - l * l), sin(a) * 0.48 * l - 0.03, sin(a) * 0.48 * l + 0.03, NET.darkened(0.3))
	for i in 9: var a := i * 0.7; q.of(MK.PLAIN).ball(Vector3(cos(a) * 0.62, 0.30 + 0.07 * sin(i * 2.0), sin(a) * 0.38), Vector3.ONE * 0.075, [OCHRE, RED, WHITE][i % 3], 7)
	return q.m
static func rack() -> MK: # nets hung up to dry, 4 m
	var q := kit().of(MK.WOOD); for x: float in [-2.0, 0.0, 2.0]: q.rod(Vector3(x, 0, 0), Vector3(x, 2.3, 0), 0.06, OAK).bar(Vector3(x, 1.5, 0), Vector3(x, 0.0, 0.5), 0.07, 0.07, OAK)
	q.rod(Vector3(-2.2, 2.2, 0), Vector3(2.2, 2.2, 0), 0.05, PINE, 0.05); q.of(MK.CLOTH)
	for s in 2: # meshes you can look through
		for i in 15: var x := -2.0 + s * 2.04 + i * 0.135; q.b(x - 0.015, x + 0.015, 0.55 + 0.22 * absf(sin(i * 0.45 + s)), 2.2, -0.02 + 0.03 * sin(i * 0.9), 0.02 + 0.03 * sin(i * 0.9), NET if s == 0 else CORAL.darkened(0.1))
		for k in 10: var y := 0.72 + k * 0.155; q.b(-2.0 + s * 2.04, -2.0 + s * 2.04 + 1.9, y - 0.015, y + 0.015, -0.03, 0.03, NET if s == 0 else CORAL.darkened(0.1))
		for i in 7: q.of(MK.PLAIN).ball(Vector3(-1.9 + s * 2.04 + i * 0.29, 0.62 + 0.18 * absf(sin(i * 0.95 + s)), 0.03), Vector3.ONE * 0.07, OCHRE if s == 0 else WHITE, 6).of(MK.CLOTH)
	return q.m
static func floats() -> MK: # buoys on a frame, every colour somebody had left over
	var q := kit().of(MK.WOOD).b(-0.9, 0.9, 1.55, 1.66, -0.05, 0.05, OAK); for x: float in [-0.9, 0.9]: q.b(x - 0.05, x + 0.05, 0, 1.75, -0.05, 0.05, OAK)
	for i in 6: var x := -0.72 + i * 0.29; var y := 1.0 + 0.22 * sin(i * 2.1); q.of(MK.CLOTH).b(x - 0.015, x + 0.015, y, 1.6, 0.06, 0.09, STRAW).of(MK.GLAZE).turn([Vector2(0.001, -0.30), Vector2(0.11, -0.2), Vector2(0.12, 0.0)], Vector3(x, y, 0.08), [RED, BUTTER, NAVY, CORAL, MINT, WHITE][i], 9).turn([Vector2(0.12, 0.0), Vector2(0.10, 0.14), Vector2(0.03, 0.2)], Vector3(x, y, 0.08), [WHITE, NAVY, CORAL, WHITE, RED, TEAL][i], 9)
	return q.m
static func crane() -> MK: # by hand, two people, slowly
	var q := kit().of(MK.STONE).turn([Vector2(0.8, 0), Vector2(0.8, 0.25), Vector2(0.55, 0.3)], Vector3.ZERO, STONE, 16).of(MK.WOOD).b(-0.16, 0.16, 0.2, 3.4, -0.16, 0.16, TEAL).bar(Vector3(0, 1.0, -0.1), Vector3(0, 3.9, -2.9), 0.20, 0.22, TEAL).bar(Vector3(0, 3.35, 0), Vector3(0, 3.85, -2.8), 0.08, 0.08, TEAL.darkened(0.2))
	q.of(MK.IRON).hoop(Vector3(0, 3.82, -2.95), 0.17, 0.05, IRON, Vector3(0, 0, PI / 2)).b(-0.02, 0.02, 1.7, 3.75, -3.12, -3.08, IRON).hoop(Vector3(0, 1.58, -3.1), 0.10, 0.03, IRON, Vector3(PI / 2, 0, 0), 10).rod(Vector3(-0.35, 1.15, 0.25), Vector3(0.35, 1.15, 0.25), 0.15, IRON, 0.15, 10).hoop(Vector3(0.42, 1.15, 0.25), 0.28, 0.035, IRON, Vector3(0, 0, PI / 2)); return q.of(MK.WOOD).rod(Vector3(0.45, 1.40, 0.25), Vector3(0.68, 1.40, 0.25), 0.035, OAK).m
static func anchor() -> MK: # the town's pride, from a ship nobody remembers the name of
	var q := kit().of(MK.STONE).b(-0.85, 0.85, 0, 0.30, -0.6, 0.6, STONE).b(-0.65, 0.65, 0.3, 0.55, -0.42, 0.42, STONE.lightened(0.1)).of(MK.IRON); var l := Basis(Vector3.BACK, 0.16)
	q.t(xf(l * Vector3(0, 1.6, 0), l), Vector3(0.09, 1.1, 0.09), IRON).t(xf(l * Vector3(0, 2.42, 0), l), Vector3(0.62, 0.07, 0.07), OAK); q.hoop(l * Vector3(0, 2.85, 0), 0.17, 0.05, IRON, Vector3(PI / 2, 0, 0))
	for s: float in [-1.0, 1.0]: for i in 5: var a := i * 0.27; var b := a + 0.27; q.bar(l * Vector3(s * sin(a) * 0.85, 0.55 + 0.75 - cos(a) * 0.75, 0), l * Vector3(s * sin(b) * 0.85, 0.55 + 0.75 - cos(b) * 0.75, 0), 0.15, 0.16, IRON)
	for s: float in [-1.0, 1.0]: q.t(xf(l * Vector3(s * 0.84, 1.18, 0), l * Basis(Vector3.BACK, -s * 0.5)), Vector3(0.18, 0.06, 0.13), IRON)
	return q.of(MK.CLOTH).rope([Vector3(0.1, 2.8, 0.1), Vector3(0.45, 1.9, 0.2), Vector3(0.5, 0.65, 0.35), Vector3(0.1, 0.62, 0.38), Vector3(-0.4, 0.6, 0.36)], 0.045, STRAW).m
static func winch() -> MK:
	var q := kit().of(MK.WOOD); for s: float in [-0.5, 0.5]: q.b(s - 0.08, s + 0.08, 0, 0.85, -0.3, 0.3, OAK)
	q.rod(Vector3(-0.5, 0.58, 0), Vector3(0.5, 0.58, 0), 0.20, STRAW, 0.20, 12).of(MK.IRON).hoop(Vector3(0.66, 0.58, 0), 0.30, 0.035, IRON, Vector3(0, 0, PI / 2)); return q.of(MK.CLOTH).rope([Vector3(0, 0.45, -0.18), Vector3(0.05, 0.1, -0.9), Vector3(0.0, 0.03, -1.8)], 0.035, STRAW).m
static func oars() -> MK:
	var q := kit().of(MK.WOOD); for i in 3: var x := -0.25 + i * 0.25; q.bar(Vector3(x, 0, 0.55), Vector3(x + 0.1, 2.3, 0.06), 0.05, 0.05, PINE).bar(Vector3(x + 0.08, 1.75, 0.18), Vector3(x + 0.1, 2.3, 0.06), 0.15, 0.04, [RED, WHITE, NAVY][i])
	return q.m
static func cart() -> MK: # for fish boxes, or for whoever wants a ride
	var q := kit().of(MK.WOOD).b(-0.45, 0.45, 0.50, 0.58, -0.8, 0.8, PINE); for s: float in [-1.0, 1.0]: q.b(s * 0.45 - 0.03, s * 0.45 + 0.03, 0.55, 0.82, -0.8, 0.8, TEAL).bar(Vector3(s * 0.35, 0.55, 0.8), Vector3(s * 0.28, 0.80, 1.7), 0.06, 0.06, OAK); q.hoop(Vector3(s * 0.56, 0.38, -0.1), 0.34, 0.05, OAK, Vector3(0, 0, PI / 2), 18).of(MK.IRON).rod(Vector3(s * 0.5, 0.38, -0.1), Vector3(s * 0.62, 0.38, -0.1), 0.08, IRON).of(MK.WOOD); for k in 4: var a := k * PI / 4.0; q.bar(Vector3(s * 0.56, 0.38 - cos(a) * 0.32, -0.1 - sin(a) * 0.32), Vector3(s * 0.56, 0.38 + cos(a) * 0.32, -0.1 + sin(a) * 0.32), 0.04, 0.04, OAK)
	q.b(-0.45, 0.45, 0.55, 0.82, -0.83, -0.77, TEAL).b(-0.28, 0.28, 0.78, 0.84, 1.66, 1.72, OAK); _crate(q, xf(Vector3(0.05, 0.80, -0.3), Basis(Vector3.UP, 0.1)), Vector3(0.32, 0.2, 0.28), OAK); return q.m
static func clock() -> MK: # four faces, so that nobody is late for the chowder
	var q := kit().of(MK.IRON).turn([Vector2(0.34, 0), Vector2(0.34, 0.15), Vector2(0.18, 0.25), Vector2(0.16, 0.7), Vector2(0.10, 0.8), Vector2(0.08, 2.9), Vector2(0.16, 3.0)], Vector3.ZERO, GREEN, 14).hoop(Vector3(0, 1.6, 0), 0.11, 0.04, BRASS).b(-0.42, 0.42, 3.0, 3.1, -0.42, 0.42, GREEN).b(-0.36, 0.36, 3.1, 3.86, -0.36, 0.36, GREEN).b(-0.45, 0.45, 3.84, 3.95, -0.45, 0.45, GREEN).turn([Vector2(0.44, 3.93), Vector2(0.3, 4.1), Vector2(0.10, 4.25), Vector2(0.001, 4.5)], Vector3.ZERO, GREEN, 4).of(MK.BRASS).ball(Vector3(0, 4.5, 0), Vector3.ONE * 0.08, BRASS)
	for i in 4: dial_(q, xf(Basis(Vector3.UP, i * PI / 2) * Vector3(0, 3.48, 0.36), Basis(Vector3.UP, i * PI / 2)), 0.31, 0.7)
	return q.m
static func dial_(q: HarbourBuild.Kit, t: Transform3D, r: float, glow := 0.3) -> void:
	q.m.of(MK.GLAZE).lathe([Vector2(0.001, 0.035), Vector2(r, 0.035), Vector2(r, -0.02)], t * Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3.ZERO), Color("fff4da"), 20, glow); q.of(MK.IRON); for k in 12: var a := k * TAU12; q.t(t * xf(Vector3(sin(a), cos(a), 0) * r * 0.84 + Vector3(0, 0, 0.035), Basis(Vector3.BACK, -a)), Vector3(0.02, r * (0.11 if k % 3 == 0 else 0.06), 0.015), IRON)
static func hand(long := 1) -> MK: return kit().of(MK.IRON).b(-0.03 if long else -0.045, 0.03 if long else 0.045, -0.12, 0.80 if long else 0.52, 0.0, 0.04, Color("20242e")).m      # one metre would be the edge of the dial; it is made to fit
static func bench() -> MK:
	var q := kit().of(MK.WOOD); for i in 3: q.b(-0.85, 0.85, 0.42, 0.48, -0.20 + i * 0.16, -0.07 + i * 0.16, [OAK, PINE, OAK][i])
	for i in 2: q.t(xf(Vector3(0, 0.66 + i * 0.20, -0.27 - i * 0.05), Basis(Vector3.RIGHT, -0.22)), Vector3(0.85, 0.075, 0.03), [PINE, OAK][i])
	q.of(MK.IRON); for s: float in [-0.7, 0.7]: q.b(s - 0.04, s + 0.04, 0, 0.42, -0.22, -0.15, GREEN).b(s - 0.04, s + 0.04, 0, 0.42, 0.20, 0.27, GREEN).b(s - 0.04, s + 0.04, 0.36, 0.43, -0.22, 0.27, GREEN).bar(Vector3(s, 0.4, -0.22), Vector3(s, 0.98, -0.36), 0.07, 0.05, GREEN).b(s - 0.035, s + 0.035, 0.66, 0.71, -0.26, 0.24, GREEN).b(s - 0.03, s + 0.03, 0.45, 0.68, 0.18, 0.24, GREEN)
	return q.m
static func lamp() -> MK:
	var q := kit().of(MK.IRON).turn([Vector2(0.17, 0), Vector2(0.17, 0.10), Vector2(0.10, 0.18), Vector2(0.09, 0.55), Vector2(0.05, 0.62), Vector2(0.045, 2.55), Vector2(0.10, 2.62)], Vector3.ZERO, GREEN, 10).b(-0.26, 0.26, 2.28, 2.33, -0.03, 0.03, GREEN).b(-0.13, 0.13, 2.62, 2.68, -0.13, 0.13, GREEN).b(-0.19, 0.19, 3.08, 3.13, -0.19, 0.19, GREEN).turn([Vector2(0.20, 3.12), Vector2(0.10, 3.26), Vector2(0.03, 3.30), Vector2(0.001, 3.42)], Vector3.ZERO, GREEN, 8)
	for x: float in [-0.14, 0.14]: for z: float in [-0.14, 0.14]: q.bar(Vector3(x * 0.8, 2.66, z * 0.8), Vector3(x * 1.1, 3.1, z * 1.1), 0.03, 0.03, GREEN)
	return q.of(MK.GLASS).b(-0.115, 0.115, 2.68, 3.08, -0.115, 0.115, GLOW, 1.6).m
static func tub(kind := 0) -> MK: # half a barrel full of flowers
	var q := kit().of(MK.WOOD).turn([Vector2(0.30, 0), Vector2(0.38, 0.34), Vector2(0.38, 0.44), Vector2(0.32, 0.44), Vector2(0.001, 0.38)], Vector3.ZERO, OAK, 14).of(MK.IRON).hoop(Vector3(0, 0.12, 0), 0.335, 0.025, IRON).of(MK.NEEDLE).ball(Vector3(0, 0.50, 0), Vector3(0.38, 0.20, 0.38), LEAF, 12); q.r.seed = 9 + kind; var c: Array = [[CORAL, WHITE], [LILAC, BUTTER], [ROSE, RED]][kind]
	for i in 46: var a := q.r.randf() * TAU; var l := sqrt(q.r.randf()) * 0.40; var y := 0.56 + 0.22 * (1.0 - l / 0.42) + q.r.randf() * 0.10; q.of(MK.CLOTH).t(xf(Vector3(cos(a) * l, y, sin(a) * l)), Vector3.ONE * 0.05, c[i % 2] if i % 5 else LEAF2)
	return q.m

# ---------------------------------------------------------------- the market, the bandstand, the fountain
static func stall(kind := 0) -> MK: # 3.3 m wide, open to the street (+z); behind it is the sea
	var q := kit(); q.r.seed = 40 + kind; var a: Color = [RED, NAVY, TEAL][kind]; var b: Color = [WHITE, WHITE, BUTTER][kind]; q.of(MK.WOOD)
	for x: float in [-1.6, 1.6]: q.b(x - 0.05, x + 0.05, 0, 2.65, -0.95, -0.85, WHITE).b(x - 0.05, x + 0.05, 0, 2.2, 0.85, 0.95, WHITE).bar(Vector3(x, 2.6, -0.95), Vector3(x, 2.12, 1.25), 0.07, 0.07, WHITE)
	q.b(-1.55, 1.55, 0.78, 0.86, -0.1, 0.85, PINE).b(-1.55, 1.55, 0.1, 0.78, 0.74, 0.80, a.darkened(0.08)); for i in 11: q.b(-1.55 + i * 0.3, -1.50 + i * 0.3, 0.1, 0.78, 0.80, 0.83, a.darkened(0.25))
	q.of(MK.CLOTH); var tilt := Basis(Vector3.RIGHT, 0.215); for i in 11: var x := -1.72 + (i + 0.5) * 3.44 / 11.0; var c := a if i % 2 == 0 else b; q.t(xf(Vector3(x, 2.43, 0.14), tilt), Vector3(0.157, 0.03, 1.24), c).t(xf(Vector3(x, 2.06, 1.34)), Vector3(0.155, 0.11, 0.03), c).t(xf(Vector3(x, 1.94, 1.34)), Vector3(0.09, 0.03, 0.03), c).t(xf(Vector3(x, 2.62, -1.07)), Vector3(0.155, 0.10, 0.03), c)
	q.of(MK.GLASS).b(-0.08, 0.08, 1.95, 2.15, 0.2, 0.36, GLOW, 1.6).of(MK.IRON).b(-0.10, 0.10, 2.15, 2.19, 0.18, 0.38, IRON)
	match kind:
		0: # scales, a tub of sea water, and the board where every fish is drawn before it goes back
			q.of(MK.BRASS).turn([Vector2(0.20, 0), Vector2(0.17, 0.06), Vector2(0.04, 0.10), Vector2(0.04, 0.5)], Vector3(-0.95, 0.86, 0.35), BRASS).b(-1.30, -0.60, 1.34, 1.39, 0.32, 0.38, BRASS).turn([Vector2(0.05, 0), Vector2(0.20, 0.07), Vector2(0.21, 0.07)], Vector3(-1.26, 1.08, 0.35), BRASS).turn([Vector2(0.05, 0), Vector2(0.20, 0.07), Vector2(0.21, 0.07)], Vector3(-0.64, 1.08, 0.35), BRASS)
			for x: float in [-1.26, -0.64]: q.b(x - 0.012, x + 0.012, 1.14, 1.36, 0.34, 0.36, BRASS)
			q.of(MK.WOOD).b(-0.25, 1.35, 0.86, 1.10, 0.0, 0.72, SKY.darkened(0.1)).of(MK.GLAZE).b(-0.18, 1.28, 1.04, 1.12, 0.07, 0.65, Color("4f93a5")); for i in 4: fish_(q, xf(Vector3(0.05 + i * 0.33, 1.15, 0.22 + 0.24 * (i % 2)), Basis(Vector3.UP, 0.4 * i)), [CORAL, SKY, BUTTER, MINT][i], 1.0)
			q.of(MK.WOOD).b(-1.3, 1.3, 1.25, 2.25, -0.93, -0.88, Color("2f3b3a")).b(-1.36, 1.36, 2.22, 2.32, -0.95, -0.85, OAK).b(-1.36, 1.36, 1.18, 1.27, -0.95, -0.85, OAK); for i in 6: fish_(q, Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(-0.95 + (i % 3) * 0.95, 1.98 - (i / 3) * 0.42, -0.86)), [WHITE, SKY, ROSE, BUTTER, MINT, WHITE][i], 1.3)
		1: # what the garden sends to the sea: potatoes, corn, lemons, onions
			for i in 5: var x := -1.25 + i * 0.62; _crate(q, xf(Vector3(x, 0.98, 0.38), Basis(Vector3.RIGHT, 0.28)), Vector3(0.28, 0.12, 0.34), PINE); for j in 16: var c: Color = [Color("c79a5a"), BUTTER, Color("f2d94e"), Color("c9825a"), LEAF2][i]; q.of(MK.PLAIN).ball(Vector3(x - 0.20 + (j % 4) * 0.13, 1.09 - (j / 4) * 0.045, 0.14 + (j / 4) * 0.16), Vector3(0.07, 0.065, 0.07) if i != 1 else Vector3(0.05, 0.05, 0.12), c.lightened(0.1 * (j % 3)), 6)
			for i in 6: q.of(MK.CLOTH).b(-1.35 + i * 0.5, -1.33 + i * 0.5, 1.9, 2.5, -0.5, -0.48, STRAW); for k in 4: q.of(MK.PLAIN).ball(Vector3(-1.34 + i * 0.5, 1.95 - k * 0.11, -0.49), Vector3.ONE * 0.075, Color("d9a46a") if i % 2 else Color("b5506a"), 6)
		2: # rain hats, boots, buckets, and shells for a pine cone each
			for i in 5: var x := -1.2 + i * 0.6; q.of(MK.LEATHER).turn([Vector2(0.24, 0), Vector2(0.15, 0.04), Vector2(0.14, 0.12), Vector2(0.001, 0.19)], Vector3(x, 1.62, -0.72), [BUTTER, OCHRE, BUTTER, CORAL, BUTTER][i], 12)
			q.of(MK.WOOD).b(-1.5, 1.5, 1.54, 1.60, -0.95, -0.5, PINE); for i in 4: q.of(MK.LEATHER).b(-1.35 + i * 0.28, -1.20 + i * 0.28, 0.86, 1.20, 0.30, 0.44, [RED, BUTTER, TEAL, NAVY][i]).b(-1.35 + i * 0.28, -1.20 + i * 0.28, 0.86, 0.96, 0.30, 0.58, [RED, BUTTER, TEAL, NAVY][i])
			for i in 3: q.of(MK.IRON).turn([Vector2(0.12, 0), Vector2(0.17, 0.28), Vector2(0.15, 0.28), Vector2(0.11, 0.05)], Vector3(0.05 + i * 0.42, 0.86, 0.2), [SKY, CORAL, MINT][i], 12)
			for i in 12: q.of(MK.GLAZE).ball(Vector3(0.0 + (i % 6) * 0.24, 0.90, 0.56 + (i / 6) * 0.15), Vector3(0.07, 0.05, 0.06), [WHITE, ROSE, CREAM][i % 3], 6)
	return q.m
static func fish_(q: HarbourBuild.Kit, t: Transform3D, c: Color, s: float) -> void: q.of(MK.GLAZE).t(t, Vector3(0.11, 0.03, 0.055) * s, c).t(t * xf(Vector3(0.02, 0, 0) * s), Vector3(0.07, 0.03, 0.075) * s, c).t(t * xf(Vector3(-0.15, 0, 0) * s), Vector3(0.035, 0.03, 0.065) * s, c.darkened(0.12)).t(t * xf(Vector3(0.08, 0.02, 0.02) * s), Vector3(0.015, 0.025, 0.015) * s, Color("20242e"))
static func marketsign() -> MK: # over the stalls, from post to post: 11 m
	var q := kit().of(MK.WOOD); for x: float in [-5.5, 5.5]: q.b(x - 0.09, x + 0.09, 0, 4.0, -0.09, 0.09, WHITE).of(MK.BRASS).ball(Vector3(x, 4.08, 0), Vector3.ONE * 0.13, BRASS).of(MK.WOOD)
	q.b(-1.55, 1.55, 3.15, 3.75, -0.05, 0.05, NAVY).b(-1.62, 1.62, 3.72, 3.81, -0.08, 0.08, BRASS).b(-1.62, 1.62, 3.09, 3.18, -0.08, 0.08, BRASS); q.of(MK.CLOTH).rope(q.hang(Vector3(-5.5, 3.9, 0), Vector3(-1.5, 3.7, 0), 0.20, 8), 0.02, STRAW).rope(q.hang(Vector3(1.5, 3.7, 0), Vector3(5.5, 3.9, 0), 0.20, 8), 0.02, STRAW); q.of(MK.GLAZE)
	for s: float in [-1.0, 1.0]: HarbourBuild.word(q, "MARKET", Vector3(0, 3.45, s * 0.075), Vector3(s, 0, 0), 0.0875, Color("fff2d6"))
	flags_(q, q.hang(Vector3(-5.5, 3.9, 0), Vector3(-1.5, 3.7, 0), 0.20, 12)); flags_(q, q.hang(Vector3(1.5, 3.7, 0), Vector3(5.5, 3.9, 0), 0.20, 12)); return q.m
static func flags_(q: HarbourBuild.Kit, pts: Array) -> void: # little flags on a line
	q.of(MK.CLOTH); for i in pts.size() - 1: var p: Vector3 = (pts[i] as Vector3).lerp(pts[i + 1], 0.5); var u := G.flat(pts[i + 1] - pts[i]).normalized(); var c: Color = [RED, WHITE, BUTTER, SKY, CORAL, MINT][i % 6]; var b := Basis(u, Vector3.UP, u.cross(Vector3.UP)); for k in 3: q.t(xf(p + Vector3(0, -0.06 - k * 0.085, 0), b), Vector3(0.12 - k * 0.04, 0.044, 0.015), c)
static func bunting(l := 6) -> MK: var q := kit().of(MK.CLOTH); var p := q.hang(Vector3(-l * 0.5, 0, 0), Vector3(l * 0.5, 0, 0), 0.09 * l, l * 2); q.rope(p, 0.02, STRAW); flags_(q, p); return q.m
static func washing(l := 4) -> MK: # it dries twice as fast by the sea
	var q := kit().of(MK.CLOTH); q.r.seed = l; var p := q.hang(Vector3(-l * 0.5, 0, 0), Vector3(l * 0.5, 0, 0), 0.05 * l, l * 2); q.rope(p, 0.018, WHITE); var i := 0; var x := -l * 0.5 + 0.35
	while x < l * 0.5 - 0.4:
		var y := -0.05 * l * (1.0 - pow(2.0 * x / l, 2.0)); var c: Color = [WHITE, SKY, CORAL, BUTTER, WHITE, MINT, ROSE, NAVY][(i * 3 + l) % 8]
		match (i + l) % 4:
			0: q.b(x - 0.24, x + 0.24, y - 0.62, y, -0.02, 0.02, c).b(x - 0.42, x + 0.42, y - 0.24, y - 0.02, -0.02, 0.02, c); x += 1.0      # a jumper
			1: q.b(x - 0.16, x + 0.02, y - 0.72, y, -0.02, 0.02, c.darkened(0.1)).b(x + 0.06, x + 0.24, y - 0.72, y, -0.02, 0.02, c.darkened(0.1)).b(x - 0.16, x + 0.24, y - 0.24, y, -0.02, 0.02, c.darkened(0.1)); x += 0.66      # trousers
			2: q.b(x - 0.30, x + 0.42, y - 0.85, y, -0.02, 0.02, WHITE); for k in 3: q.b(x - 0.30, x + 0.42, y - 0.75 + k * 0.2, y - 0.68 + k * 0.2, -0.025, 0.025, c if c != WHITE else RED); x += 1.0      # a striped sheet
			3: for k in 3: q.b(x - 0.18 + k * 0.2, x - 0.08 + k * 0.2, y - 0.28, y, -0.02, 0.02, [RED, TEAL, OCHRE][k]).b(x - 0.18 + k * 0.2, x - 0.02 + k * 0.2, y - 0.30, y - 0.22, -0.02, 0.02, [RED, TEAL, OCHRE][k]); x += 0.75      # odd socks
		i += 1
	return q.m
static func bandstand() -> MK: # eight posts, a striped roof, and the way up on the side of the houses
	var q := kit(); var R := 2.3; q.of(MK.STONE).turn([Vector2(2.56, -0.40), Vector2(2.56, -0.02), Vector2(2.45, 0.0)], Vector3.ZERO, STONE, 8); var h := 2.75
	for i in 8:
		var a := (i + 0.5) * TAU / 8.0; var b := a + TAU / 8.0; var p := Vector3(sin(a) * R, 0, cos(a) * R); var n := Vector3(sin(b) * R, 0, cos(b) * R); q.of(MK.IRON).rod(p, p + Vector3.UP * h, 0.06, WHITE).ball(p + Vector3.UP * 0.9, Vector3.ONE * 0.09, BRASS).ball(p + Vector3.UP * (h - 0.25), Vector3.ONE * 0.08, BRASS); q.bar(p + Vector3.UP * (h - 0.08), n + Vector3.UP * (h - 0.08), 0.08, 0.16, TEAL)
		for k in 7: var u := p.lerp(n, (k + 0.5) / 7.0); var drop := 0.14 + 0.12 * absf(k - 3.0) / 3.0; q.b(u.x - 0.03, u.x + 0.03, h - 0.16 - drop, h - 0.12, u.z - 0.03, u.z + 0.03, WHITE)
		if i != 7: # open towards +z
			q.bar(p + Vector3.UP * 0.88, n + Vector3.UP * 0.88, 0.07, 0.07, TEAL).bar(p + Vector3.UP * 0.16, n + Vector3.UP * 0.16, 0.05, 0.05, WHITE); for k in 9: var u := p.lerp(n, (k + 0.5) / 9.0); q.b(u.x - 0.022, u.x + 0.022, 0.16, 0.86, u.z - 0.022, u.z + 0.022, WHITE)
	q.of(MK.CLOTH)
	for i in 32:
		var a := i * TAU / 32.0; var b := (i + 1) * TAU / 32.0; var c := RED if (i / 2) % 2 == 0 else CREAM; var prof := [Vector2(2.95, 2.62), Vector2(2.6, 2.98), Vector2(1.7, 3.35), Vector2(0.95, 3.75), Vector2(0.5, 4.3), Vector2(0.0, 4.55)]
		for k in 5: var o: Vector2 = prof[k]; var e: Vector2 = prof[k + 1]; q.face(Vector3(sin(a) * o.x, o.y, cos(a) * o.x), Vector3(sin(b) * o.x, o.y, cos(b) * o.x), Vector3(sin(b) * e.x, e.y, cos(b) * e.x), Vector3(sin(a) * e.x, e.y, cos(a) * e.x), c, Vector3(sin(a), 0.6, cos(a))).face(Vector3(sin(a) * o.x, o.y - 0.07, cos(a) * o.x), Vector3(sin(b) * o.x, o.y - 0.07, cos(b) * o.x), Vector3(sin(b) * e.x, e.y - 0.07, cos(b) * e.x), Vector3(sin(a) * e.x, e.y - 0.07, cos(a) * e.x), CREAM.darkened(0.1), -Vector3(sin(a), 0.6, cos(a)))
	q.of(MK.BRASS).rod(Vector3(0, 4.5, 0), Vector3(0, 5.1, 0), 0.04, BRASS).ball(Vector3(0, 4.62, 0), Vector3.ONE * 0.13, BRASS).t(xf(Vector3(0.12, 5.02, 0)), Vector3(0.22, 0.03, 0.02), BRASS)
	return q.of(MK.IRON).b(-0.02, 0.02, 2.5, 3.3, -0.02, 0.02, IRON).of(MK.GLASS).ball(Vector3(0, 2.40, 0), Vector3.ONE * 0.16, GLOW, 10, 1.7).m
static func fountain() -> MK: # a stone fish that stands on its tail and has been surprised for two hundred years
	var q := kit().of(MK.STONE).turn([Vector2(1.10, 0), Vector2(1.10, 0.42), Vector2(1.18, 0.46), Vector2(1.18, 0.56), Vector2(0.96, 0.56), Vector2(0.94, 0.30), Vector2(0.001, 0.30)], Vector3.ZERO, STONE, 20).of(MK.GLAZE).turn([Vector2(0.95, 0.42), Vector2(0.001, 0.42)], Vector3.ZERO, Color("5fa3b3"), 18).of(MK.STONE).turn([Vector2(0.32, 0.3), Vector2(0.24, 0.9), Vector2(0.34, 1.0)], Vector3.ZERO, STONE2, 12)
	for s: float in [-1.0, 1.0]: q.t(xf(Vector3(s * 0.20, 1.10, 0), Basis(Vector3.BACK, -s * 0.5)), Vector3(0.20, 0.08, 0.07), STONE.lightened(0.1))
	q.ball(Vector3(0, 1.62, 0.02), Vector3(0.28, 0.50, 0.24), STONE.lightened(0.14), 14).ball(Vector3(0, 2.10, 0.10), Vector3(0.20, 0.15, 0.20), STONE.lightened(0.18), 12).hoop(Vector3(0, 2.22, 0.14), 0.10, 0.045, STONE, Vector3(0.35, 0, 0), 12); for s: float in [-1.0, 1.0]: q.ball(Vector3(s * 0.17, 1.96, 0.16), Vector3.ONE * 0.065, WHITE, 8).ball(Vector3(s * 0.19, 1.96, 0.20), Vector3.ONE * 0.035, Color("20242e"), 6).t(xf(Vector3(s * 0.33, 1.5, 0), Basis(Vector3.BACK, s * 0.7)), Vector3(0.16, 0.09, 0.03), STONE)
	return q.of(MK.GLAZE).rope([Vector3(0, 2.24, 0.16), Vector3(0, 2.52, 0.34), Vector3(0, 2.40, 0.56), Vector3(0, 1.6, 0.72), Vector3(0, 0.44, 0.78)], 0.035, Color("b9dde6")).m
static func archroom() -> MK: # a room over the stairs: somebody can hear everybody's footsteps. y = 0 is its floor, 4 m from house to house
	var q := kit(); HarbourBuild.walls(q, -2.25, 2.25, 0.0, 2.15, -1.55, 1.55, "beam", Color("f0d7c0")); q.of(MK.WOOD).b(-2.25, 2.25, -0.12, 0.02, -1.62, 1.62, OAK); for i in 7: var x := -1.8 + i * 0.6; q.b(x - 0.07, x + 0.07, -0.28, -0.10, -1.7, 1.7, DARK)
	for sg: float in [-1.0, 1.0]: for x: float in [-1.05, 1.05]: HarbourBuild.window(q, xf(Vector3(x, 1.12, sg * 1.57), Basis(Vector3.UP, 0.0 if sg > 0.0 else PI)), 0.40, 0.45, {"lit": true, "nx": 3, "box": CORAL if sg > 0.0 else LILAC})
	HarbourBuild.roof(q, [Vector2(2.0, 2.0), Vector2(0.0, 3.5)], -2.25, 2.25, true, Color("8f5644")); for s: float in [-1.0, 1.0]: for k in 4: var a := k * 0.36; q.of(MK.WOOD).bar(Vector3(s * (2.1 - sin(a) * 0.9), -1.0 + (1.0 - cos(a)) * 0.0 + a * 0.62, 1.45), Vector3(s * (2.1 - sin(a + 0.36) * 0.9), -1.0 + (a + 0.36) * 0.62, 1.45), 0.14, 0.14, DARK)
	q.of(MK.IRON).b(-0.02, 0.02, -0.75, -0.12, -0.02, 0.02, IRON); HarbourBuild.lantern(q, xf(Vector3(0, -0.85, -0.14))); return q.m

# ---------------------------------------------------------------- walls, rails, stairs: as long as they have to be
## The cheeks of a flight of stairs, with a handrail. Measured from the middle of its lowest step; w = half as wide, n steps.
static func cheeks(w: float, n: int) -> MK:
	var q := kit().of(MK.STONE); var l := n * 0.75
	for s: float in [-1.0, 1.0]:
		for i in n: var z := (i + 0.5) * 0.75; var y := (i + 1) * 0.25; q.of(MK.STONE).b(minf(s * w, s * (w + 0.42)), maxf(s * w, s * (w + 0.42)), y - 0.55, y + 0.16, z - 0.375, z + 0.375, STONE.darkened(0.05 * (i % 2))).b(minf(s * (w - 0.04), s * (w + 0.46)), maxf(s * (w - 0.04), s * (w + 0.46)), y + 0.14, y + 0.24, z - 0.39, z + 0.39, STONE.lightened(0.12))
		q.of(MK.IRON); for i in range(0, n + 1, 2): var z := minf(i * 0.75 + 0.2, l - 0.1); var y := z / 3.0; q.b(s * (w + 0.2) - 0.03, s * (w + 0.2) + 0.03, y + 0.1, y + 1.02, z - 0.03, z + 0.03, GREEN)
		q.bar(Vector3(s * (w + 0.2), 1.02, 0.1), Vector3(s * (w + 0.2), 1.02 + (l - 0.2) / 3.0, l - 0.1), 0.06, 0.05, GREEN).of(MK.BRASS).ball(Vector3(s * (w + 0.2), 1.06, 0.14), Vector3.ONE * 0.08, BRASS)
		q.of(MK.STONE).b(minf(s * (w - 0.08), s * (w + 0.50)), maxf(s * (w - 0.08), s * (w + 0.50)), -0.4, 0.62, -0.36, 0.16, STONE.lightened(0.04)).b(minf(s * (w - 0.12), s * (w + 0.54)), maxf(s * (w - 0.12), s * (w + 0.54)), 0.60, 0.72, -0.40, 0.20, STONE.lightened(0.16))
	return q.m
## Along a line of points (x, height, z): "iron" rails, a "stone" parapet, a white "picket" fence, posts with "rope", a low "dry" wall, a "hedge".
static func along(kind: String, pts: Array) -> MK:
	var q := kit(); q.r.seed = hash(kind) + pts.size()
	for i in pts.size() - 1:
		var a: Vector3 = pts[i]; var b: Vector3 = pts[i + 1]; var l := G.flat(b - a).length(); var n := maxi(1, roundi(l / {"iron": 1.5, "stone": 1.1, "picket": 1.6, "rope": 2.0, "dry": 0.5, "hedge": 0.8}[kind])); var u := G.flat(b - a).normalized(); var bs := Basis(u, Vector3.UP, u.cross(Vector3.UP)); var hl := l / n * 0.5; var tilt := Basis(Vector3.UP.cross(u).normalized(), 0.0)
		for k in n:
			var p := a.lerp(b, float(k) / n); var e := a.lerp(b, (k + 1.0) / n); var m := (p + e) * 0.5; var up := Vector3.UP
			match kind:
				"iron":
					q.of(MK.IRON).t(xf(p + up * 0.5, bs), Vector3(0.04, 0.55, 0.04), GREEN).of(MK.BRASS).ball(p + up * 1.08, Vector3.ONE * 0.06, BRASS, 6).of(MK.IRON).bar(p + up * 0.98, e + up * 0.98, 0.06, 0.05, GREEN).bar(p + up * 0.14, e + up * 0.14, 0.04, 0.04, GREEN); for j in range(1, 7): q.t(xf(p.lerp(e, j / 7.0) + up * 0.55, bs), Vector3(0.018, 0.42, 0.018), GREEN)
				"stone": q.of(MK.STONE).t(xf(m + up * 0.32, bs), Vector3(hl - 0.01, 0.50, 0.20), STONE.darkened(0.10 * q.r.randf())).t(xf(m + up * 0.87, bs), Vector3(hl - 0.01, 0.07, 0.27), STONE.lightened(0.10 + 0.06 * q.r.randf()))
				"picket":
					q.of(MK.WOOD).t(xf(p + up * 0.45, bs), Vector3(0.06, 0.55, 0.06), WHITE); for y: float in [0.32, 0.74]: q.bar(p + up * y, e + up * y, 0.04, 0.07, WHITE)
					for j in 6: var w := p.lerp(e, (j + 0.5) / 6.0); q.t(xf(w + up * (0.46 + 0.05 * (j % 2)), bs), Vector3(0.05, 0.42, 0.025), WHITE.darkened(0.03 * (j % 2)))
				"rope":
					q.of(MK.WOOD).rod(p - up * 0.2, p + up * 0.86, 0.08, OAK).of(MK.PLAIN).t(xf(p + up * 0.90, bs), Vector3(0.085, 0.05, 0.085), WHITE); if k < n: q.of(MK.CLOTH).rope(q.hang(p + up * 0.72, e + up * 0.72, 0.14, 6), 0.035, STRAW)
				"dry": for j in 2: q.of(MK.STONE).t(xf(m + up * (0.14 + j * 0.27) + u * (0.12 * (j % 2)), bs * Basis(up, q.r.randf_range(-0.1, 0.1))), Vector3(hl, 0.14, 0.20 - 0.03 * j), STONE2.lightened(0.22 * q.r.randf()))
				"hedge": q.of(MK.NEEDLE).m.of(MK.NEEDLE).ball(m + up * 0.5, Vector3(hl * 1.7, 0.72, 0.42), LEAF.darkened(0.12 * q.r.randf()), 9).ball(m + up * 0.85 + u * 0.2, Vector3(hl * 1.1, 0.40, 0.36), LEAF2.darkened(0.25 * q.r.randf()), 8)
		if i == pts.size() - 2: match kind:
			"iron": q.of(MK.IRON).t(xf(b + Vector3.UP * 0.5, bs), Vector3(0.04, 0.55, 0.04), GREEN).of(MK.BRASS).ball(b + Vector3.UP * 1.08, Vector3.ONE * 0.06, BRASS, 6)
			"picket": q.of(MK.WOOD).t(xf(b + Vector3.UP * 0.45, bs), Vector3(0.06, 0.55, 0.06), WHITE)
			"rope": q.of(MK.WOOD).rod(b - Vector3.UP * 0.2, b + Vector3.UP * 0.86, 0.08, OAK).of(MK.PLAIN).t(xf(b + Vector3.UP * 0.90, bs), Vector3(0.085, 0.05, 0.085), WHITE)
	return q.m
## The pier: boards on posts. Measured from its landward end, 3.5 m wide, l metres out to sea (-z).
static func pier(l := 25) -> MK:
	var q := kit(); var n := roundi(l / 0.3125); for i in n: var z := -(i + 0.5) * 0.3125; q.of(MK.WOOD).b(-1.75 - 0.05 * q.r.randf(), 1.75 + 0.05 * q.r.randf(), -0.12, 0.0, z - 0.14, z + 0.14, PINE.lerp(OAK, 0.25 + 0.6 * q.r.randf()).darkened(0.05))
	for x: float in [-1.5, 0.0, 1.5]: q.b(x - 0.08, x + 0.08, -0.34, -0.12, -l, 0.0, OAK.darkened(0.25))
	for i in int(l / 3.5) + 1: var z := -0.4 - i * 3.5; for x: float in [-1.45, 1.45]: q.rod(Vector3(x, -5.6, z), Vector3(x, -0.1, z), 0.16, DARK, 0.15, 9)
	for i in int(l / 3.5): var z := -0.4 - i * 3.5; q.bar(Vector3(-1.45, -0.5, z), Vector3(1.45, -1.7, z), 0.08, 0.12, DARK)
	return q.m

# ---------------------------------------------------------------- the station
static func station() -> MK: # two rooms and an archway between them: you get off the train, and there is the sea
	var q := kit(); var slate := Color("54716b"); var D := 2.2; var W := 6.6; var a := 1.75
	for s: float in [-1.0, 1.0]:
		var x0 := minf(s * a, s * W); var x1 := maxf(s * a, s * W); q.of(MK.STONE).b(x0 - 0.05, x1 + 0.05, -0.3, 0.4, -D - 0.08, D + 0.08, STONE); HarbourBuild.walls(q, x0, x1, 0.4, 3.1, -D, D, "brick", BRICK); for y: float in [0.42, 3.0]: q.of(MK.STONE).b(x0 - 0.06, x1 + 0.06, y, y + 0.12, -D - 0.07, D + 0.07, CREAM)
		for z: float in [-1.0, 1.0]:
			var t := Basis(Vector3.UP, 0.0 if z > 0.0 else PI); for x: float in [3.0, 5.55]: if not (z > 0.0 and s > 0.0 and x < 4.0): HarbourBuild.window(q, xf(Vector3(s * x, 1.78, z * D), t), 0.42, 0.72, {"frame": WHITE, "lit": true, "ny": 3, "arch": CREAM, "box": ROSE if z > 0.0 else BUTTER})
			HarbourBuild.door(q, xf(Vector3(s * 4.28, 0.40, z * D), t), GREEN, WHITE, {"lamp": s > 0.0})
		for k in 6: q.of(MK.STONE).b(x1 - 0.1 if s > 0.0 else x0 - 0.06, x1 + 0.06 if s > 0.0 else x0 + 0.1, 0.55 + k * 0.42, 0.78 + k * 0.42, D - 0.16, D + 0.06, CREAM)
	# where the tickets are, and what they cost: a smile
	q.of(MK.WOOD).b(2.45, 3.55, 1.0, 1.10, D, D + 0.35, OAK).b(2.4, 3.6, 1.1, 2.3, D - 0.02, D + 0.06, GREEN).of(MK.GLASS).b(2.55, 3.45, 1.2, 2.15, D + 0.04, D + 0.08, HarbourBuild.PANE, 0.5).of(MK.IRON); for i in 5: q.b(2.66 + i * 0.16, 2.69 + i * 0.16, 1.2, 2.15, D + 0.08, D + 0.11, BRASS)
	HarbourBuild.roof(q, [Vector2(D + 0.55, 2.95), Vector2(0.0, 4.55)], -W - 0.35, W + 0.35, true, slate); for s: float in [-1.0, 1.0]: HarbourBuild.gable(q, [Vector2(D + 0.55, 2.95), Vector2(0.0, 4.55)], 3.1, s * W, s * 0.8, true, "brick", BRICK, CREAM, 0.2)
	# the archway, the clock over it, and the little tower
	for z: float in [-1.0, 1.0]:
		for s: float in [-1.0, 1.0]: q.of(MK.STONE).b(s * (a + 0.22) - 0.26, s * (a + 0.22) + 0.26, 0, 3.0, z * (D + 0.12) - 0.22, z * (D + 0.12) + 0.22, CREAM).b(s * (a + 0.22) - 0.32, s * (a + 0.22) + 0.32, 2.9, 3.06, z * (D + 0.12) - 0.27, z * (D + 0.12) + 0.27, WHITE)
		for i in 11: var b := PI * (i + 0.5) / 11.0; q.t(xf(Vector3(cos(b) * 1.92, 3.0 + sin(b) * 0.95, z * (D + 0.12)), Basis(Vector3.BACK, b - PI / 2)), Vector3(0.29, 0.20, 0.22), CREAM if i % 2 else WHITE.darkened(0.04))
		for k in 16: var y := 3.0 + k * 0.125; var w := 2.25 * minf(1.0, (5.9 - y) / 1.9); var hole := 1.74 * sqrt(maxf(0.0, 1.0 - pow((y + 0.06 - 3.0) / 0.84, 2.0))) if y < 3.84 else 0.0; var c := BRICK.lerp(CREAM, 0.26) if k % 3 == 0 else BRICK; q.b(hole, w, y, y + 0.126, z * (D + 0.05) - 0.10, z * (D + 0.05) + 0.10, c).b(-w, -hole, y, y + 0.126, z * (D + 0.05) - 0.10, z * (D + 0.05) + 0.10, c)
		q.of(MK.WOOD).b(-1.75, 1.75, 4.05, 4.62, z * (D + 0.20) - 0.04, z * (D + 0.20) + 0.04, NAVY).b(-1.82, 1.82, 4.58, 4.66, z * (D + 0.20) - 0.07, z * (D + 0.20) + 0.07, BRASS).b(-1.82, 1.82, 4.00, 4.08, z * (D + 0.20) - 0.07, z * (D + 0.20) + 0.07, BRASS); HarbourBuild.word(q.of(MK.GLAZE), "HARBOUR", Vector3(0, 4.34, z * (D + 0.27)), Vector3(z, 0, 0), 0.0875, Color("fff2d6"))
	for s: float in [-1.0, 1.0]: q.of(MK.WOOD).b(s * a - 0.04, s * a + 0.04, 0.35, 1.3, -D, D, GREEN).b(s * a - 0.05, s * a + 0.05, 1.28, 1.38, -D, D, CREAM)
	q.b(-a, a, 3.84, 3.94, -D, D, WHITE).of(MK.IRON).b(-0.02, 0.02, 3.3, 3.9, -0.02, 0.02, IRON); HarbourBuild.lantern(q, xf(Vector3(0, 3.18, -0.14)))
	HarbourBuild.roof(q, [Vector2(2.5, 3.95), Vector2(0.0, 6.1)], -D - 0.5, D + 0.5, false, slate); HarbourBuild.walls(q, -1.05, 1.05, 4.9, 8.0, -1.05, 1.05, "clap", WHITE); for x: float in [-1.05, 1.05]: for z: float in [-1.05, 1.05]: q.of(MK.WOOD).b(x - 0.09, x + 0.09, 4.9, 8.0, z - 0.09, z + 0.09, GREEN)
	for i in 4: dial_(q, xf(Basis(Vector3.UP, i * PI / 2) * Vector3(0, 7.2, 1.08), Basis(Vector3.UP, i * PI / 2)), 0.62, 0.55); q.of(MK.BRASS).m.torus(Basis(Vector3.UP, i * PI / 2) * Vector3(0, 7.2, 1.10), 0.66, 0.06, BRASS, 22, 6, 0.0, 0.0, Vector3(PI / 2, i * PI / 2, 0))
	q.of(MK.WOOD).b(-1.25, 1.25, 7.98, 8.14, -1.25, 1.25, CREAM); for k in 12: var u := k / 12.0; var w := 1.22 * (1.0 - u) * (1.0 - 0.35 * sin(u * PI)); q.of(MK.STONE).b(-w, w, 8.12 + u * 2.3, 8.14 + (u + 1.0 / 12.0) * 2.3, -w, w, slate.darkened(0.12 * (k % 2)))
	q.of(MK.IRON).b(-0.025, 0.025, 10.3, 11.3, -0.025, 0.025, IRON).of(MK.BRASS).ball(Vector3(0, 10.5, 0), Vector3.ONE * 0.11, BRASS).b(-0.42, 0.30, 11.0, 11.06, -0.02, 0.02, BRASS).b(-0.30, 0.02, 11.06, 11.22, -0.02, 0.02, BRASS).b(0.02, 0.10, 11.06, 11.36, -0.02, 0.02, BRASS)      # a brass engine, puffing east
	for x: float in [-5.2, 5.2]: HarbourBuild.chimney(q, x, 0.5, 3.9, 5.5, BRICK, 2)
	return q.m
static func canopy() -> MK: # over the platform, 24 m, on seven thin posts
	var q := kit(); for i in 7: var x := -12.0 + i * 4.0; q.of(MK.IRON).rod(Vector3(x, 0, 1.0), Vector3(x, 2.9, 1.0), 0.07, GREEN).rod(Vector3(x, 0, 1.0), Vector3(x, 0.4, 1.0), 0.12, GREEN).ball(Vector3(x, 2.1, 1.0), Vector3.ONE * 0.10, BRASS); for s: float in [-1.0, 1.0]: for k in 3: var a := k * 0.5; q.bar(Vector3(x + s * (1.0 - cos(a)) * 1.1, 2.1 + sin(a) * 0.85, 1.0), Vector3(x + s * (1.0 - cos(a + 0.5)) * 1.1, 2.1 + sin(a + 0.5) * 0.85, 1.0), 0.05, 0.06, GREEN)
	q.of(MK.WOOD).b(-12.4, 12.4, 2.9, 3.0, 0.92, 1.08, GREEN); var t := Basis(Vector3.RIGHT, -0.13); for i in 31: var x := -12.4 + (i + 0.5) * 0.8; q.t(xf(Vector3(x, 3.18, 0.0), t), Vector3(0.40, 0.04, 1.95), CREAM if i % 2 else Color("6f9089")).b(x - 0.38, x + 0.38, 2.72, 3.02, 1.86, 1.92, WHITE); for k in 3: q.b(x - 0.30 + k * 0.26, x - 0.18 + k * 0.26, 2.60, 2.73, 1.86, 1.92, WHITE)
	for x: float in [-8.0, 0.0, 8.0]: q.of(MK.IRON).b(x - 0.02, x + 0.02, 2.55, 3.0, 0.3, 0.34, IRON); HarbourBuild.lantern(q, xf(Vector3(x, 2.42, 0.18)))
	for x: float in [-6.0, 6.0]: q.of(MK.WOOD).b(x - 0.30, x + 0.30, 2.10, 2.16, 0.98, 1.02, OAK); HarbourBuild.flowers(q, xf(Vector3(x, 2.30, 1.0)), 0.34, CORAL)
	return q.m
static func luggage() -> MK:
	var q := kit().of(MK.WOOD).b(-0.9, 0.9, 0.30, 0.36, -0.4, 0.4, OAK).b(-0.95, -0.88, 0.3, 1.15, -0.4, 0.4, GREEN); for x: float in [-0.6, 0.6]: for z: float in [-0.44, 0.44]: q.of(MK.IRON).m.torus(Vector3(x, 0.17, z), 0.14, 0.04, IRON, 12, 6, 0.0, 0.0, Vector3(PI / 2, 0, 0))
	for c: Array in [[-0.45, 0.55, 0.0, 0.34, 0.19, 0.24, Color("8a4f3a")], [0.35, 0.52, 0.05, 0.38, 0.16, 0.26, TEAL], [-0.35, 0.90, 0.02, 0.26, 0.15, 0.20, OCHRE], [0.35, 0.80, 0.0, 0.25, 0.12, 0.18, ROSE]]: q.of(MK.LEATHER).b(c[0] - c[3], c[0] + c[3], c[1] - c[4], c[1] + c[4], c[2] - c[5], c[2] + c[5], c[6]).b(c[0] - c[3] * 0.6, c[0] - c[3] * 0.45, c[1] - c[4] - 0.01, c[1] + c[4] + 0.01, c[2] - c[5] - 0.01, c[2] + c[5] + 0.01, DARK).b(c[0] + c[3] * 0.45, c[0] + c[3] * 0.6, c[1] - c[4] - 0.01, c[1] + c[4] + 0.01, c[2] - c[5] - 0.01, c[2] + c[5] + 0.01, DARK)
	return q.m
static func rails(l := 47) -> MK: # measured from the tunnel end; the sleepers' tops are y = 0
	var q := kit(); for i in int(l / 0.7): var x := 0.3 + i * 0.7; q.of(MK.WOOD).b(x - 0.13, x + 0.13, -0.16, 0.0, -1.0, 1.0, DARK.lightened(0.08 * (i % 3)))
	q.of(MK.IRON); for z: float in [-0.6, 0.6]: q.b(0, l, 0.0, 0.13, z - 0.045, z + 0.045, Color("7d7670"))
	for z: float in [-0.6, 0.6]: q.of(MK.WOOD).b(l - 0.5, l - 0.1, 0, 1.0, z - 0.14, z + 0.14, OAK).bar(Vector3(l + 0.9, 0.0, z), Vector3(l - 0.3, 0.9, z), 0.2, 0.2, OAK).of(MK.IRON).rod(Vector3(l - 0.5, 0.78, z), Vector3(l - 0.85, 0.78, z), 0.10, IRON, 0.19, 10)
	return q.of(MK.WOOD).b(l - 0.5, l - 0.2, 0.6, 0.95, -1.05, 1.05, RED).b(l - 0.52, l - 0.48, 0.70, 0.84, -0.9, 0.9, WHITE).m
static func tunnel() -> MK: # the mouth of it: the train comes out at +x
	var q := kit().of(MK.PLAIN).b(-2.2, -0.15, -0.3, 3.9, -2.0, 2.0, Color("15161d")).of(MK.STONE); for s: float in [-1.0, 1.0]: for k in 6: q.b(-0.3, 0.25, -0.5 + k * 0.5, 0.0 + k * 0.5, s * 2.15 - 0.4, s * 2.15 + 0.4 + 0.1 * (k % 2), STONE.darkened(0.07 * (k % 2)))
	for i in 13: var a := PI * (i + 0.5) / 13.0; q.t(xf(Vector3(0.0, 2.45 + sin(a) * 1.75, cos(a) * 2.1), Basis(Vector3.RIGHT, -(a - PI / 2))), Vector3(0.33, 0.27, 0.27), STONE.lightened(0.14) if i != 6 else WHITE)
	q.b(-0.3, 0.1, 2.5, 5.0, 2.0, 3.4, STONE2).b(-0.3, 0.1, 2.5, 5.0, -3.4, -2.0, STONE2).b(-0.3, 0.1, 4.3, 5.0, -2.0, 2.0, STONE2).b(-0.35, 0.3, 4.95, 5.2, -3.6, 3.6, STONE.lightened(0.1)); return q.m
static func signal_() -> MK: return kit().of(MK.IRON).b(-0.07, 0.07, 0, 4.6, -0.07, 0.07, WHITE).of(MK.WOOD).t(xf(Vector3(-0.6, 4.35, 0.1), Basis(Vector3.BACK, 0.5)), Vector3(0.62, 0.12, 0.03), RED).t(xf(Vector3(-0.98, 4.55, 0.12), Basis(Vector3.BACK, 0.5)), Vector3(0.06, 0.13, 0.03), WHITE).of(MK.GLASS).ball(Vector3(0.20, 4.2, 0.08), Vector3.ONE * 0.10, Color("7fe0a0"), 8, 1.6).of(MK.IRON).b(-0.03, 0.03, 4.6, 4.95, -0.03, 0.03, IRON).b(0.16, 0.24, 0, 4.3, -0.14, -0.10, IRON).m

# ---------------------------------------------------------------- the lighthouse
static func lighthouse() -> MK: # 16 m from the rock to the whale on top
	var q := kit(); var r := func(y: float) -> float: return lerpf(2.75, 1.72, pow(y / 11.4, 0.85)); q.of(MK.STONE).turn([Vector2(3.15, -0.4), Vector2(3.15, 0.45), Vector2(2.95, 0.55)], Vector3.ZERO, STONE, 28)
	for i in 5: var y0 := 0.5 + i * 2.18; var c := WHITE if i % 2 else RED; q.of(MK.STONE).turn([Vector2(r.call(y0), y0), Vector2(r.call(y0 + 1.09), y0 + 1.09), Vector2(r.call(y0 + 2.19), y0 + 2.19)], Vector3.ZERO, c, 32)
	for k in 30: var a := q.r.randf() * TAU; var y := q.r.randf_range(0.9, 11.0); var rr: float = r.call(y); q.t(xf(Vector3(sin(a) * rr, y, cos(a) * rr), Basis(Vector3.UP, a)), Vector3(0.16, 0.07, 0.03), (WHITE if int((y - 0.5) / 2.18) % 2 else RED).darkened(0.12))
	for i in 4: var a := 0.5 + i * 1.9; var y := 2.9 + i * 2.3; var rr: float = r.call(y); HarbourBuild.window(q, xf(Vector3(sin(a) * rr, y, cos(a) * rr), Basis(Vector3.UP, a)), 0.24, 0.40, {"frame": CREAM, "arch": CREAM, "lit": true})
	HarbourBuild.door(q, xf(Vector3(0, 0.50, 2.72)), NAVY, CREAM, {"round": true}); for i in 7: var a := PI * (i + 0.5) / 7.0; q.of(MK.STONE).t(xf(Vector3(cos(a) * 0.62, 2.62 + sin(a) * 0.36, 2.76), Basis(Vector3.BACK, a - PI / 2)), Vector3(0.13, 0.10, 0.10), CREAM)
	q.of(MK.STONE).b(-0.8, 0.8, -0.3, 0.25, 2.9, 3.9, STONE).b(-0.75, 0.75, 0.2, 0.45, 2.8, 3.4, STONE.lightened(0.08))
	q.turn([Vector2(1.72, 11.0), Vector2(2.35, 11.55), Vector2(2.45, 11.55), Vector2(2.45, 11.72), Vector2(1.3, 11.74)], Vector3.ZERO, WHITE, 30).of(MK.IRON); for i in 20: var a := i * TAU / 20.0; q.rod(Vector3(sin(a) * 2.34, 11.7, cos(a) * 2.34), Vector3(sin(a) * 2.34, 12.66, cos(a) * 2.34), 0.03, IRON, 0.03, 5)
	for y: float in [12.18, 12.66]: q.hoop(Vector3(0, y, 0), 2.34, 0.04, IRON, Vector3.ZERO, 40)
	q.of(MK.STONE).turn([Vector2(1.30, 11.7), Vector2(1.30, 12.35), Vector2(1.38, 12.40), Vector2(1.1, 12.42)], Vector3.ZERO, RED, 20).of(MK.IRON); for i in 8: var a := (i + 0.5) * TAU / 8.0; q.rod(Vector3(sin(a) * 1.25, 12.4, cos(a) * 1.25), Vector3(sin(a) * 1.25, 14.2, cos(a) * 1.25), 0.045, IRON, 0.045, 6); var b := a + TAU / 8.0; for k in 2: var s := k * 0.9; q.bar(Vector3(sin(a) * 1.25, 12.45 + s, cos(a) * 1.25), Vector3(sin(b) * 1.25, 13.35 + s, cos(b) * 1.25), 0.03, 0.03, IRON)
	q.of(MK.STONE).turn([Vector2(1.52, 14.15), Vector2(1.55, 14.28), Vector2(1.35, 14.62), Vector2(0.85, 15.05), Vector2(0.30, 15.28), Vector2(0.001, 15.3)], Vector3.ZERO, RED, 24).turn([Vector2(0.20, 15.2), Vector2(0.24, 15.42), Vector2(0.001, 15.6)], Vector3.ZERO, BRASS, 12); return q.of(MK.IRON).b(-0.03, 0.03, 15.5, 16.5, -0.03, 0.03, IRON).of(MK.BRASS).b(-0.34, 0.24, 16.2, 16.34, -0.03, 0.03, BRASS).b(-0.20, 0.14, 16.32, 16.42, -0.03, 0.03, BRASS).b(0.24, 0.34, 16.28, 16.5, -0.03, 0.03, BRASS).m
static func lens() -> MK: # the lamp: rings of glass round one small light. It stands on y = 0 and turns
	var q := kit().of(MK.BRASS).turn([Vector2(0.5, 0), Vector2(0.5, 0.10), Vector2(0.2, 0.18), Vector2(0.2, 0.3)], Vector3.ZERO, BRASS, 14).of(MK.GLASS).ball(Vector3(0, 0.95, 0), Vector3(0.22, 0.42, 0.22), Color("fff0b8"), 12, 2.6); for s: float in [-1.0, 1.0]: for k in 3: q.of(MK.GLASS).m.torus(Vector3(0, 0.95, s * 0.44), 0.18 + k * 0.16, 0.05, Color("cfeaf2"), 18, 6, 0.5, 0.0, Vector3(PI / 2, 0, 0))
	for x: float in [-0.56, 0.56]: q.of(MK.BRASS).b(x - 0.04, x + 0.04, 0.1, 1.75, -0.45, 0.45, BRASS)
	return q.b(-0.6, 0.6, 1.68, 1.78, -0.5, 0.5, BRASS).m
static func keeper() -> MK: # where whoever looks after the light makes tea
	var q := kit(); q.of(MK.STONE).ring(-1.75, 1.75, -0.5, 0.25, -1.35, 1.35, STONE); HarbourBuild.walls(q, -1.65, 1.65, 0.2, 2.35, -1.25, 1.25, "rubble", WHITE); HarbourBuild.roof(q, [Vector2(1.62, 2.2), Vector2(0.0, 3.6)], -1.85, 1.85, true, Color("9a5242")); for s: float in [-1.0, 1.0]: HarbourBuild.gable(q, [Vector2(1.62, 2.2), Vector2(0.0, 3.6)], 2.35, s * 1.65, s * 0.5, true, "plaster", WHITE, RED, 0.2)
	HarbourBuild.door(q, xf(Vector3(-0.7, 0.24, 1.25)), RED, CREAM, {"round": true}); HarbourBuild.window(q, xf(Vector3(0.75, 1.42, 1.25)), 0.36, 0.40, {"lit": true, "shut": RED, "box": BUTTER}); HarbourBuild.window(q, xf(Vector3(0, 1.42, -1.25), Basis(Vector3.UP, PI)), 0.40, 0.40, {"lit": true, "box": CORAL}); HarbourBuild.chimney(q, 1.05, 0.0, 2.6, 4.1, STONE, 1); return q.m

# ---------------------------------------------------------------- the park
static func tree(kind := 0) -> MK: # broad ones, for shade
	var q := kit(); q.r.seed = 5 + kind; var tall: float = [3.2, 3.9, 2.7][kind]; var c: Color = [LEAF, LEAF.lerp(LEAF2, 0.5), LEAF2.lerp(OCHRE, 0.18)][kind]; q.of(MK.WOOD).rod(Vector3(0, -0.3, 0), Vector3(0.06, tall * 0.62, 0), 0.21, DARK.lightened(0.10), 0.13, 9); for i in 4: var a := i * 1.6 + kind; q.rod(Vector3(0, tall * 0.5, 0), Vector3(cos(a) * 0.8, tall * 0.9, sin(a) * 0.8), 0.08, DARK.lightened(0.1), 0.05, 6)
	q.of(MK.NEEDLE); for i in 9: var a := i * 2.4; var l := 0.95 * sqrt(i / 9.0); var y := tall * (0.86 + 0.28 * (1.0 - i / 9.0)) + 0.22 * sin(i * 1.7); var s := q.r.randf_range(0.72, 0.98); q.ball(Vector3(cos(a) * l, y, sin(a) * l), Vector3(s, s * 0.82, s), c.darkened(0.16 * q.r.randf()).lightened(0.07 * (i % 2)), 11)
	return q.m
static func limetree() -> MK: # the old one on Top Street, with a bench all the way round
	var q := kit(); q.of(MK.STONE).turn([Vector2(1.0, 0), Vector2(1.0, 0.14), Vector2(0.9, 0.16)], Vector3.ZERO, STONE, 16).of(MK.WOOD).rod(Vector3(0, 0, 0), Vector3(0.1, 2.6, 0), 0.30, DARK.lightened(0.12), 0.19, 10); for i in 8: var a := i * TAU / 8.0; var b := a + TAU / 8.0; for k in 2: q.bar(Vector3(cos(a), 0, sin(a)) * (0.66 + k * 0.17) + Vector3.UP * 0.47, Vector3(cos(b), 0, sin(b)) * (0.66 + k * 0.17) + Vector3.UP * 0.47, 0.15, 0.06, PINE if k else OAK); q.b(cos(a) * 0.72 - 0.05, cos(a) * 0.72 + 0.05, 0.1, 0.46, sin(a) * 0.72 - 0.05, sin(a) * 0.72 + 0.05, OAK)
	for i in 5: var a := i * 1.3; q.rod(Vector3(0.06, 2.0, 0), Vector3(cos(a) * 1.3, 3.6, sin(a) * 1.3), 0.11, DARK.lightened(0.12), 0.06, 7)
	q.of(MK.NEEDLE); for i in 15: var a := i * 2.4; var l := 1.65 * sqrt(i / 15.0); var s := q.r.randf_range(0.8, 1.1); q.ball(Vector3(cos(a) * l, 4.2 + 0.9 * (1.0 - i / 15.0) + 0.3 * sin(i * 1.7), sin(a) * l), Vector3(s, s * 0.8, s), LEAF2.lerp(LEAF, q.r.randf()).darkened(0.08), 11)
	for i in 7: var a := i * 0.9 + 0.4; var y := 2.95 - 0.12 * (i % 3); q.of(MK.CLOTH).b(cos(a) * 1.3 - 0.012, cos(a) * 1.3 + 0.012, y, y + 0.8, sin(a) * 1.3 - 0.012, sin(a) * 1.3 + 0.012, IRON).of(MK.GLASS).ball(Vector3(cos(a) * 1.3, y, sin(a) * 1.3), Vector3(0.10, 0.13, 0.10), [GLOW, CORAL, MINT, BUTTER, ROSE, SKY, GLOW][i], 8, 1.3)
	return q.m
static func bush(kind := 0) -> MK: # hydrangeas
	var q := kit(); q.r.seed = 2 + kind; var c: Color = [SKY, ROSE, LILAC][kind]; for i in 5: var a := i * 1.26; q.of(MK.NEEDLE).ball(Vector3(cos(a) * 0.35, 0.34, sin(a) * 0.35), Vector3(0.42, 0.38, 0.42), LEAF.darkened(0.15 * q.r.randf()), 10)
	q.ball(Vector3(0, 0.50, 0), Vector3(0.45, 0.38, 0.45), LEAF, 10); for i in 13: var a := i * 2.4; var l := 0.66 * sqrt(i / 13.0); q.of(MK.CLOTH).ball(Vector3(cos(a) * l, 0.86 - l * l * 0.7, sin(a) * l), Vector3(0.14, 0.11, 0.14), c.lightened(0.2 * q.r.randf()), 7)
	return q.m
static func gate() -> MK: # into the park: two stone posts, an arch of roses
	var q := kit(); for s: float in [-1.0, 1.0]: q.of(MK.STONE).b(s * 1.55 - 0.25, s * 1.55 + 0.25, -0.2, 1.9, -0.25, 0.25, STONE).b(s * 1.55 - 0.32, s * 1.55 + 0.32, 1.88, 2.02, -0.32, 0.32, STONE.lightened(0.14)).ball(Vector3(s * 1.55, 2.2, 0), Vector3.ONE * 0.20, STONE.lightened(0.1), 12)
	for i in 14: var a := PI * i / 14.0; var b := PI * (i + 1) / 14.0; for z: float in [-0.18, 0.18]: q.of(MK.IRON).bar(Vector3(cos(a) * 1.4, 1.95 + sin(a) * 1.15, z), Vector3(cos(b) * 1.4, 1.95 + sin(b) * 1.15, z), 0.04, 0.04, GREEN)
	for i in 34: var a := PI * q.r.randf(); var p := Vector3(cos(a) * 1.42, 1.95 + sin(a) * 1.17, q.r.randf_range(-0.2, 0.2)); q.of(MK.NEEDLE).ball(p, Vector3.ONE * q.r.randf_range(0.11, 0.18), LEAF.darkened(0.1 * q.r.randf()), 6); if i % 2: q.of(MK.CLOTH).ball(p + Vector3(0, 0.05, 0.13 if i % 4 == 1 else -0.13), Vector3.ONE * 0.085, ROSE if i % 3 else RED, 6)
	q.of(MK.WOOD).b(-0.72, 0.72, 2.45, 2.85, -0.04, 0.04, GREEN); for s: float in [-1.0, 1.0]: HarbourBuild.word(q.of(MK.GLAZE), "PARK", Vector3(0, 2.65, s * 0.06), Vector3(s, 0, 0), 0.0625, Color("fff2d6"))
	return q.m
static func swingframe() -> MK: # two swings hang from it, at x = -0.75 and 0.75, 2.45 m up
	var q := kit().of(MK.WOOD); for x: float in [-1.7, 1.7]: for z: float in [-0.9, 0.9]: q.bar(Vector3(x, -0.1, z), Vector3(x, 2.55, 0), 0.11, 0.11, RED)
	for x: float in [-1.7, 1.7]: q.b(x - 0.05, x + 0.05, 0.95, 1.05, -0.62, 0.62, RED)
	return q.rod(Vector3(-1.95, 2.55, 0), Vector3(1.95, 2.55, 0), 0.08, WHITE, 0.08, 10).m
static func swing() -> MK:
	var q := kit().of(MK.CLOTH); for x: float in [-0.22, 0.22]: q.b(x - 0.02, x + 0.02, -1.95, 0.0, -0.02, 0.02, STRAW) # hangs from y = 0, the seat is 2 m below
	return q.of(MK.WOOD).b(-0.28, 0.28, -2.02, -1.95, -0.13, 0.13, SKY).m
static func seesawfoot() -> MK: return kit().of(MK.WOOD).bar(Vector3(0, 0, -0.35), Vector3(0, 0.55, 0), 0.5, 0.10, GREEN).bar(Vector3(0, 0, 0.35), Vector3(0, 0.55, 0), 0.5, 0.10, GREEN).of(MK.IRON).rod(Vector3(-0.3, 0.55, 0), Vector3(0.3, 0.55, 0), 0.06, IRON).m
static func seesaw() -> MK: # turns round y = 0; 3.4 m from end to end along x
	var q := kit().of(MK.WOOD).b(-1.7, 1.7, 0.02, 0.10, -0.14, 0.14, BUTTER); for s: float in [-1.0, 1.0]: q.b(s * 1.45 - 0.16, s * 1.45 + 0.16, 0.09, 0.14, -0.17, 0.17, CORAL).of(MK.IRON).b(s * 1.12 - 0.02, s * 1.12 + 0.02, 0.1, 0.40, -0.02, 0.02, IRON).b(s * 1.12 - 0.02, s * 1.12 + 0.02, 0.36, 0.41, -0.16, 0.16, IRON).of(MK.WOOD)
	return q.m
static func slide() -> MK: # a little lighthouse of its own; the slide comes down towards +z
	var q := kit().of(MK.WOOD); for x: float in [-0.55, 0.55]: for z: float in [-0.55, 0.55]: q.b(x - 0.06, x + 0.06, -0.1, 2.9, z - 0.06, z + 0.06, WHITE)
	q.b(-0.6, 0.6, 1.50, 1.60, -0.6, 0.6, PINE); for s: float in [-1.0, 1.0]: for i in 5: q.b(s * 0.55 - 0.025, s * 0.55 + 0.025, 1.6, 2.15, -0.45 + i * 0.22, -0.37 + i * 0.22, RED if i % 2 else WHITE)
	for s: float in [-1.0, 1.0]: q.b(s * 0.55 - 0.04, s * 0.55 + 0.04, 2.12, 2.2, -0.6, 0.6, RED).bar(Vector3(s * 0.28, 0.0, -1.15), Vector3(s * 0.28, 2.0, -0.6), 0.07, 0.07, RED)
	for i in 5: q.bar(Vector3(-0.28, 0.25 + i * 0.3, -1.07 + i * 0.085), Vector3(0.28, 0.25 + i * 0.3, -1.07 + i * 0.085), 0.08, 0.05, PINE)
	for k in 6: var w := 0.78 * (1.0 - k / 6.0); q.of(MK.STONE).b(-w, w, 2.9 + k * 0.14, 3.05 + k * 0.14, -w, w, RED if k % 2 == 0 else CREAM)
	q.of(MK.GLAZE); var pts := [Vector3(0, 1.56, 0.58), Vector3(0, 1.30, 0.95), Vector3(0, 0.75, 1.65), Vector3(0, 0.34, 2.25), Vector3(0, 0.20, 2.75)]; for i in 4: q.bar(pts[i], pts[i + 1], 0.56, 0.06, SKY); for s: float in [-1.0, 1.0]: q.bar(pts[i] + Vector3(s * 0.29, 0.10, 0), pts[i + 1] + Vector3(s * 0.29, 0.10, 0), 0.06, 0.20, BUTTER)
	return q.m
static func duckhouse() -> MK: # on a raft in the pond, with a front door and a lamp
	var q := kit().of(MK.WOOD).b(-0.75, 0.75, 0.02, 0.12, -0.65, 0.85, PINE).b(-0.45, 0.45, 0.12, 0.72, -0.45, 0.35, SKY).of(MK.PLAIN).b(-0.16, 0.16, 0.14, 0.50, 0.33, 0.38, Color("2a2430")).of(MK.WOOD); HarbourBuild.roof(q, [Vector2(0.62, 0.66), Vector2(0.0, 1.12)], -0.55, 0.5, false, CORAL); HarbourBuild.gable(q, [Vector2(0.62, 0.66), Vector2(0.0, 1.12)], 0.70, 0.35, 0.4, false, "plaster", SKY, WHITE, 0.14); return q.of(MK.WOOD).bar(Vector3(0, 0.12, 0.8), Vector3(0, -0.15, 1.5), 0.4, 0.05, PINE).m
static func whale() -> MK: # somebody cuts this hedge every Sunday, and nobody has ever seen who
	var q := kit().of(MK.NEEDLE); var c := LEAF.darkened(0.06); q.ball(Vector3(0, 0.95, 0.35), Vector3(1.05, 1.0, 1.55), c, 20).ball(Vector3(0, 0.85, -0.9), Vector3(0.78, 0.72, 1.2), c, 16).ball(Vector3(0, 1.05, -1.9), Vector3(0.42, 0.42, 0.75), c, 12).ball(Vector3(0, 1.55, -2.45), Vector3(0.28, 0.5, 0.35), c, 10)
	for s: float in [-1.0, 1.0]: q.t(xf(Vector3(s * 0.48, 2.05, -2.6), Basis(Vector3.BACK, s * 0.35) * Basis(Vector3.UP, s * 0.4)), Vector3(0.52, 0.11, 0.26), LEAF).t(xf(Vector3(s * 1.08, 0.5, 0.5), Basis(Vector3.BACK, -s * 0.5)), Vector3(0.45, 0.10, 0.28), LEAF); q.of(MK.CLOTH).ball(Vector3(s * 0.84, 1.15, 1.25), Vector3.ONE * 0.13, WHITE, 8).ball(Vector3(s * 0.90, 1.16, 1.32), Vector3.ONE * 0.075, Color("20242e"), 7).of(MK.NEEDLE)
	for i in 9: var x := -0.75 + i * 0.19; q.of(MK.CLOTH).ball(Vector3(x, 0.55 - 0.10 * cos(x * 1.8), 1.72 - absf(x) * 0.42), Vector3.ONE * 0.075, WHITE, 6)
	for i in 7: var a := i * 0.9; q.of(MK.IRON).rope([Vector3(0, 1.9, 0.5), Vector3(cos(a) * 0.16, 2.5, 0.5 + sin(a) * 0.16), Vector3(cos(a) * 0.5, 2.55, 0.5 + sin(a) * 0.5), Vector3(cos(a) * 0.62, 2.25, 0.5 + sin(a) * 0.62)], 0.018, GREEN).of(MK.CLOTH); for k in 3: q.ball(Vector3(cos(a) * (0.3 + k * 0.15), 2.56 - k * k * 0.07, 0.5 + sin(a) * (0.3 + k * 0.15)), Vector3.ONE * 0.075, WHITE if k % 2 else SKY, 6)
	return q.m
static func telescope() -> MK: return kit().of(MK.IRON).turn([Vector2(0.28, 0), Vector2(0.28, 0.06), Vector2(0.07, 0.12), Vector2(0.06, 1.05), Vector2(0.11, 1.1)], Vector3.ZERO, GREEN, 12).of(MK.BRASS).bar(Vector3(0, 1.17, -0.32), Vector3(0, 1.26, 0.40), 0.16, 0.16, BRASS).bar(Vector3(0, 1.25, 0.36), Vector3(0, 1.28, 0.52), 0.20, 0.20, BRASS.lightened(0.1)).bar(Vector3(0, 1.15, -0.44), Vector3(0, 1.17, -0.30), 0.10, 0.10, IRON).m
static func bed(l := 4) -> MK: # a bed of flowers, l metres long
	var q := kit(); q.r.seed = l; q.of(MK.STONE); for i in l * 2: for z: float in [-0.5, 0.5]: q.t(xf(Vector3(-l * 0.5 + (i + 0.5) * 0.5, 0.06, z)), Vector3(0.22, 0.10, 0.08), STONE.darkened(0.12 * q.r.randf()))
	q.of(MK.PLAIN).b(-l * 0.5, l * 0.5, -0.1, 0.08, -0.45, 0.45, Color("5a4030")); for i in l * 22: var p := Vector3(q.r.randf_range(-l * 0.48, l * 0.48), 0.1, q.r.randf_range(-0.4, 0.4)); var h := q.r.randf_range(0.18, 0.42); var c: Color = [RED, BUTTER, WHITE, LILAC, CORAL][int((p.x / l + 0.5) * 4.99)]; q.of(MK.NEEDLE).b(p.x - 0.022, p.x + 0.022, 0.05, p.y + h, p.z - 0.022, p.z + 0.022, LEAF2.darkened(0.15)).of(MK.CLOTH).ball(p + Vector3(0, h, 0), Vector3(0.07, 0.06, 0.07), c, 6)
	return q.m
static func gardenwall(l := 5) -> MK: # with a green door that is never quite shut. The way in is at x = -0.4
	var q := kit(); HarbourBuild.walls(q, -l * 0.5, -1.05, 0, 2.1, -0.16, 0.16, "brick", BRICK); HarbourBuild.walls(q, 0.25, l * 0.5, 0, 2.1, -0.16, 0.16, "brick", BRICK); HarbourBuild.walls(q, -1.05, 0.25, 2.25, 2.55, -0.16, 0.16, "brick", BRICK); q.of(MK.STONE).b(-l * 0.5, -1.05, 2.08, 2.2, -0.24, 0.24, STONE).b(0.25, l * 0.5, 2.08, 2.2, -0.24, 0.24, STONE).b(-1.2, 0.4, 2.52, 2.64, -0.24, 0.24, STONE)
	for s: float in [-1.05, 0.25]: q.of(MK.WOOD).b(s - 0.06, s + 0.06, 0, 2.25, -0.2, 0.2, CREAM)
	q.t(xf(Vector3(0.20, 1.1, -0.62), Basis(Vector3.UP, 1.35)), Vector3(0.58, 1.08, 0.04), LEAF.darkened(0.3)).of(MK.BRASS).ball(Vector3(0.08, 1.05, -1.12), Vector3.ONE * 0.06, BRASS, 6)
	for i in 26:
		var x := q.r.randf_range(-l * 0.5, l * 0.5); if x > -1.0 and x < 0.2: continue
		q.of(MK.NEEDLE).ball(Vector3(x, q.r.randf_range(0.9, 2.3), 0.17), Vector3(0.20, 0.17, 0.08), LEAF.darkened(0.2 * q.r.randf()), 6); if i % 2: q.of(MK.CLOTH).ball(Vector3(x, q.r.randf_range(1.2, 2.3), 0.26), Vector3.ONE * 0.07, ROSE, 6)
	return q.m
static func sundial() -> MK: return kit().of(MK.STONE).turn([Vector2(0.32, 0), Vector2(0.30, 0.10), Vector2(0.14, 0.18), Vector2(0.12, 0.72), Vector2(0.30, 0.82), Vector2(0.32, 0.9), Vector2(0.001, 0.9)], Vector3.ZERO, STONE, 14).of(MK.BRASS).turn([Vector2(0.24, 0.9), Vector2(0.24, 0.93), Vector2(0.001, 0.93)], Vector3.ZERO, BRASS, 14).t(xf(Vector3(0, 1.0, 0), Basis(Vector3.RIGHT, 0.7)), Vector3(0.02, 0.13, 0.04), BRASS).m
static func hives() -> MK:
	var q := kit(); for i in 2: var x := -0.5 + i; var c: Color = [BUTTER, MINT][i]; q.of(MK.WOOD).b(x - 0.28, x + 0.28, 0.0, 0.14, -0.28, 0.28, OAK); for k in 3: q.b(x - 0.30 + k * 0.02, x + 0.30 - k * 0.02, 0.14 + k * 0.24, 0.37 + k * 0.24, -0.30 + k * 0.02, 0.30 - k * 0.02, c if k % 2 == 0 else WHITE)
	for i in 2: q.b(-0.5 + i - 0.36, -0.5 + i + 0.36, 0.86, 0.94, -0.36, 0.36, STONE); q.of(MK.PLAIN).b(-0.5 + i - 0.12, -0.5 + i + 0.12, 0.16, 0.20, 0.29, 0.32, DARK)
	return q.m

# ---------------------------------------------------------------- the beach
static func hut(kind := 0) -> MK:
	var q := kit(); q.r.seed = kind; var a: Color = [RED, SKY, BUTTER, MINT, ROSE, NAVY][kind]; var b := WHITE; q.of(MK.WOOD); for x: float in [-0.9, 0.9]: for z: float in [-0.9, 0.9]: q.b(x - 0.08, x + 0.08, -0.6, 0.2, z - 0.08, z + 0.08, DARK)
	q.b(-1.05, 1.05, 0.14, 0.24, -1.05, 1.5, PINE).b(-0.4, 0.4, 0.0, 0.12, 1.45, 1.8, PINE); var n := 8; for i in n: var x := -1.0 + (i + 0.5) * 2.0 / n; var c := a if i % 2 == 0 else b; for z: float in [-1.0, 1.0]: q.b(x - 0.125, x + 0.125, 0.24, 2.12 + 0.95 * (1.0 - absf(x)), z - 0.04, z + 0.04, c)
	for i in n: var z := -1.0 + (i + 0.5) * 2.0 / n; var c := a if i % 2 == 0 else b; for x: float in [-1.0, 1.0]: q.b(x - 0.04, x + 0.04, 0.24, 2.15, z - 0.125, z + 0.125, c)
	HarbourBuild.roof(q, [Vector2(1.22, 1.98), Vector2(0.0, 3.16)], -1.15, 1.42, false, Color("6a625c") if kind % 2 else Color("8a5444")); q.of(MK.WOOD); for s: float in [-1.0, 1.0]: q.bar(Vector3(s * 1.2, 1.94, 1.38), Vector3(0, 3.10, 1.38), 0.08, 0.18, b).b(s * 0.48 - 0.05, s * 0.48 + 0.05, 0.24, 2.05, 1.02, 1.1, b)
	q.b(-0.53, 0.53, 2.0, 2.1, 1.02, 1.1, b).b(-0.43, 0.43, 0.26, 2.0, 1.03, 1.08, a.darkened(0.12)).of(MK.GLASS).b(-0.18, 0.18, 1.35, 1.7, 1.07, 1.1, HarbourBuild.PANE, 0.4).of(MK.BRASS).ball(Vector3(0.30, 1.05, 1.12), Vector3.ONE * 0.05, BRASS, 6); HarbourBuild.finial(q, Vector3(0, 3.1, 1.38), b); return q.m
## The skin of a boat: l long, w wide, sail towards -z. deep below the water, high above it.
static func _skin(q: HarbourBuild.Kit, l: float, w: float, deep: float, high: float, cols: Array, blunt := 0.78, inner := false) -> void:
	var n := 22; var pt := func(i: int, y: float) -> Vector3: # y from 0 (keel) to 1 (rail)
		var u := float(i) / n; var bow := clampf((u - 0.42) / 0.58, 0.0, 1.0); var side := pow(maxf(0.0, 1.0 - pow(bow, 2.3)), 0.75) * lerpf(blunt, 1.0, smoothstep(0.0, 0.3, u)); var up := -deep + (deep + high + 0.16 * l * 0.35 * bow * bow + 0.03 * l * pow(1.0 - u, 4.0)) * y; return Vector3(w * 0.5 * maxf(0.015, side * pow(y, 0.42 if y > 0.0 else 1.0) * (0.90 + 0.10 * y)), up, l * 0.5 - u * l - 0.05 * l * bow * bow * y)
	var ys := [0.0, 0.10, 0.28, 0.46, 0.62, 0.76, 0.88, 1.0]
	for i in n: for j in 7: var c: Color = cols[0] if j < 3 else (cols[2] if j == 6 else cols[1]); for s: float in [-1.0, 1.0]: var k := Vector3(s, 1, 1); var a: Vector3 = pt.call(i, ys[j]) * k; var b: Vector3 = pt.call(i + 1, ys[j]) * k; var d: Vector3 = pt.call(i + 1, ys[j + 1]) * k; var e: Vector3 = pt.call(i, ys[j + 1]) * k; q.face(a, b, d, e, c, Vector3(s, -0.2, 0)); if inner: var o := Vector3(-s * 0.07, 0.05, 0); q.face(a + o, b + o, d + o, e + o, (cols[3] as Color).darkened(0.06 * (j % 2)), Vector3(-s, 0.4, 0))
	for j in 7: var a: Vector3 = pt.call(0, ys[j]); var b: Vector3 = pt.call(0, ys[j + 1]); var c: Color = cols[0] if j < 3 else (cols[2] if j == 6 else cols[1]); q.face(a, b, b * Vector3(-1, 1, 1), a * Vector3(-1, 1, 1), c, Vector3.BACK); if inner: q.face(a - Vector3(0, 0, 0.07), b - Vector3(0, 0, 0.07), b * Vector3(-1, 1, 1) - Vector3(0, 0, 0.07), a * Vector3(-1, 1, 1) - Vector3(0, 0, 0.07), cols[3], Vector3.FORWARD)
	for i in n: for s: float in [-1.0, 1.0]: q.bar((pt.call(i, 1.0) as Vector3) * Vector3(s, 1, 1), (pt.call(i + 1, 1.0) as Vector3) * Vector3(s, 1, 1), 0.10, 0.08, cols[2])
static func _deck(q: HarbourBuild.Kit, l: float, w: float, y: float, c: Color, blunt := 0.78) -> void: var n := 30; for i in n: var u := (i + 0.5) / n; var bow := clampf((u - 0.42) / 0.58, 0.0, 1.0); var hw := w * 0.5 * pow(maxf(0.0, 1.0 - pow(bow, 2.3)), 0.75) * lerpf(blunt, 1.0, smoothstep(0.0, 0.3, u)) * 0.94; if hw > 0.05: q.b(-hw, hw, y - 0.08, y, l * 0.5 - (i + 1.0) * l / n, l * 0.5 - i * l / n, c.darkened(0.07 * (i % 2)))
static func rowboat(kind := 0) -> MK: # 3.4 m. Floats at y = 0
	var q := kit(); var c: Color = [CORAL, SKY, BUTTER, MINT][kind]; q.of(MK.WOOD); _skin(q, 3.4, 1.35, 0.22, 0.38, [WHITE, c, WHITE, PINE], 0.72, true); q.of(MK.WOOD); for z: float in [-0.55, 0.25, 1.15]: q.b(-0.56 if z < 1.0 else -0.45, 0.56 if z < 1.0 else 0.45, 0.16, 0.22, z - 0.14, z + 0.14, PINE)
	return q.b(-0.4, 0.4, -0.12, -0.06, -0.9, 1.4, OAK).bar(Vector3(-0.35, 0.26, 1.1), Vector3(-0.25, 0.28, -1.1), 0.05, 0.05, PINE).bar(Vector3(0.35, 0.26, 1.1), Vector3(0.22, 0.28, -1.1), 0.05, 0.05, PINE).of(MK.CLOTH).hoop(Vector3(0.0, 0.0, -0.95), 0.14, 0.04, STRAW).m
static func deckchair(kind := 0) -> MK:
	var q := kit().of(MK.WOOD); for s: float in [-0.28, 0.28]: q.bar(Vector3(s, 0.02, 0.55), Vector3(s, 1.0, -0.45), 0.05, 0.05, PINE).bar(Vector3(s, 0.02, -0.45), Vector3(s, 0.55, 0.42), 0.05, 0.05, PINE)
	q.of(MK.CLOTH); for i in 5: var x := -0.22 + i * 0.11; var c: Color = [RED, NAVY, TEAL][kind] if i % 2 == 0 else WHITE; q.bar(Vector3(x, 0.94, -0.40), Vector3(x, 0.38, 0.0), 0.11, 0.03, c).bar(Vector3(x, 0.38, 0.0), Vector3(x, 0.44, 0.40), 0.11, 0.03, c)
	return q.m
static func parasol() -> MK:
	var q := kit().of(MK.WOOD).bar(Vector3(0, -0.3, 0), Vector3(0.25, 2.2, 0), 0.06, 0.06, WHITE).of(MK.CLOTH); for i in 24: var a := i * TAU / 24.0; var b := a + TAU / 24.0; var c := CORAL if (i / 3) % 2 else WHITE; var t := Basis(Vector3.BACK, -0.12); var o := Vector3(0.24, 2.2, 0); for s in 2: q.face(o - Vector3(0, s * 0.05, 0), o + t * Vector3(cos(a) * 1.3, -0.48 - s * 0.05, sin(a) * 1.3), o + t * Vector3(cos(b) * 1.3, -0.48 - s * 0.05, sin(b) * 1.3), o - Vector3(0, s * 0.05, 0.001), c, Vector3.UP if s == 0 else Vector3.DOWN)
	return q.b(-0.55, 0.9, 0.0, 0.04, 0.5, 2.1, SKY).b(-0.55, 0.9, 0.0, 0.045, 0.7, 0.85, WHITE).b(-0.55, 0.9, 0.0, 0.045, 1.75, 1.9, WHITE).m
static func castle() -> MK: # four towers, a moat, and a flag that was a sweet paper
	var c := Color("d9bd84"); var q := kit().of(MK.PLAIN).turn([Vector2(1.15, -0.05), Vector2(0.95, 0.13), Vector2(0.8, 0.13), Vector2(0.75, 0.0)], Vector3.ZERO, c, 20).b(-0.42, 0.42, 0, 0.36, -0.42, 0.42, c); for x: float in [-0.42, 0.42]: for z: float in [-0.42, 0.42]: q.turn([Vector2(0.19, 0), Vector2(0.16, 0.52), Vector2(0.18, 0.54), Vector2(0.18, 0.62), Vector2(0.001, 0.62)], Vector3(x, 0, z), c.lightened(0.05), 10)
	q.turn([Vector2(0.24, 0.3), Vector2(0.19, 0.85), Vector2(0.21, 0.94), Vector2(0.001, 0.94)], Vector3.ZERO, c.lightened(0.07), 12).of(MK.WOOD).b(-0.015, 0.015, 0.9, 1.35, -0.015, 0.015, OAK).of(MK.CLOTH).b(0.0, 0.24, 1.18, 1.34, -0.015, 0.015, RED).of(MK.PLAIN).b(-0.10, 0.10, 0, 0.22, 0.40, 0.45, Color("8a7248")); for i in 8: q.of(MK.GLAZE).ball(Vector3(-0.35 + i * 0.1, 0.40, 0.43), Vector3.ONE * 0.04, WHITE, 5)
	q.of(MK.IRON).turn([Vector2(0.13, 0), Vector2(0.18, 0.30), Vector2(0.15, 0.30), Vector2(0.11, 0.04)], Vector3(1.35, 0, 0.4), RED, 12).of(MK.WOOD).bar(Vector3(1.0, 0.05, 0.9), Vector3(1.3, 0.5, 1.0), 0.05, 0.05, PINE); return q.of(MK.IRON).t(xf(Vector3(1.0, 0.04, 0.9), Basis(Vector3.UP, 0.4)), Vector3(0.10, 0.06, 0.08), BUTTER).m
static func campfire() -> MK: # stones and three logs to sit on
	var q := kit(); for i in 9: var a := i * TAU / 9.0; q.of(MK.STONE).ball(Vector3(cos(a) * 0.55, 0.08, sin(a) * 0.55), Vector3(0.17, 0.14, 0.15), STONE2.lightened(0.15 * q.r.randf()), 8)
	for i in 5: var a := i * 1.25; q.of(MK.WOOD).rod(Vector3(cos(a) * 0.38, 0.04, sin(a) * 0.38), Vector3(-cos(a) * 0.05, 0.42, -sin(a) * 0.05), 0.06, DARK)
	for a: float in [0.5, 2.6, 4.7]: var p := Vector3(cos(a), 0, sin(a)) * 1.75; var u := Vector3(-sin(a), 0, cos(a)); q.rod(p - u * 0.85 + Vector3.UP * 0.2, p + u * 0.85 + Vector3.UP * 0.2, 0.20, Color("b9a68c"), 0.17, 11)
	return q.m
static func driftwood() -> MK: var c := Color("b9aa96"); return kit().of(MK.WOOD).rod(Vector3(-1.5, 0.15, 0), Vector3(1.3, 0.28, 0.2), 0.20, c, 0.12, 10).rod(Vector3(0.6, 0.26, 0.15), Vector3(1.1, 0.85, -0.2), 0.08, c, 0.03, 7).rod(Vector3(-0.3, 0.2, 0.1), Vector3(-0.1, 0.62, 0.6), 0.07, c, 0.03, 7).rod(Vector3(-1.4, 0.15, 0), Vector3(-1.75, 0.5, 0.2), 0.09, c, 0.04, 7).m
static func bottle() -> MK: return kit().of(MK.GLASS).rod(Vector3(0, 0.05, 0), Vector3(0.16, 0.14, 0), 0.055, Color("6fb59a"), 0.05, 9, 0.12).rod(Vector3(0.16, 0.14, 0), Vector3(0.25, 0.19, 0), 0.03, Color("6fb59a"), 0.025, 7, 0.1).of(MK.CLOTH).rod(Vector3(0.03, 0.07, 0), Vector3(0.13, 0.125, 0), 0.03, WHITE, 0.03, 6).of(MK.WOOD).rod(Vector3(0.25, 0.19, 0), Vector3(0.28, 0.21, 0), 0.027, OAK).m
static func rocks(kind := 0) -> MK:
	var q := kit(); q.r.seed = 60 + kind; for i in 6: var a := i * 1.3 + kind; var l := q.r.randf_range(0.2, 1.3); var s := q.r.randf_range(0.35, 0.95); q.of(MK.STONE).m.of(MK.STONE).ball(Vector3(cos(a) * l, s * 0.2, sin(a) * l), Vector3(s, s * 0.72, s * 0.85), Color("7f7770").lightened(0.16 * q.r.randf()), 10, 0.0, 0.0, Vector3(q.r.randf() * 0.5, a, 0))
	return q.m
static func tufts(n := 24) -> MK: # hard grass that holds the dunes together: blades within a circle of 1.6 m
	var q := kit(); q.r.seed = n; for i in n: var a := q.r.randf() * TAU; var l := sqrt(q.r.randf()) * 1.6; var p := Vector3(cos(a) * l, -0.05, sin(a) * l); for k in 5: var b := q.r.randf() * TAU; var h := q.r.randf_range(0.35, 0.75); q.of(MK.NEEDLE).rope([p, p + Vector3(cos(b) * 0.06, h * 0.6, sin(b) * 0.06), p + Vector3(cos(b) * (0.1 + h * 0.25), h, sin(b) * (0.1 + h * 0.25))], 0.016, Color("a3a866").lerp(Color("c9bb7c"), q.r.randf()))
	return q.m

# ---------------------------------------------------------------- boats, and what stands in the water
static func trawler() -> MK: # the red one: Rosie. 10.5 m, older than the lighthouse keeper
	var q := kit().of(MK.WOOD); _skin(q, 10.5, 3.7, 0.9, 1.15, [Color("3a4654"), RED, WHITE, CREAM], 0.80, true); _deck(q, 10.5, 3.7, 0.72, PINE, 0.80)
	HarbourBuild.walls(q, -1.15, 1.15, 0.7, 2.75, 0.5, 3.0, "clap", WHITE); q.of(MK.WOOD).b(-1.35, 1.35, 2.72, 2.88, 0.2, 3.2, TEAL); for x: float in [-0.68, 0.0, 0.68]: HarbourBuild.window(q, xf(Vector3(x, 2.05, 0.5), Basis(Vector3.UP, PI)), 0.25, 0.32, {"frame": TEAL, "lit": true, "nx": 1, "ny": 1})
	for s: float in [-1.0, 1.0]: HarbourBuild.window(q, xf(Vector3(s * 1.15, 2.05, 1.3), Basis(Vector3.UP, s * PI / 2)), 0.42, 0.32, {"frame": TEAL, "lit": s > 0.0, "ny": 1})
	HarbourBuild.door(q, xf(Vector3(0.3, 0.72, 3.0)), TEAL, WHITE, {"lamp": false, "w": 0.34, "round": true}); q.of(MK.IRON).rod(Vector3(-0.75, 2.8, 2.3), Vector3(-0.75, 3.9, 2.4), 0.20, NAVY, 0.20, 12).rod(Vector3(-0.75, 3.5, 2.37), Vector3(-0.75, 3.72, 2.39), 0.215, BUTTER, 0.215, 12)
	q.of(MK.WOOD).rod(Vector3(0, 0.7, -0.6), Vector3(0, 6.2, -0.4), 0.11, OAK, 0.07).bar(Vector3(0, 1.9, -0.6), Vector3(0, 4.0, -3.9), 0.09, 0.09, OAK).bar(Vector3(0, 3.4, -0.4), Vector3(0, 4.7, 3.9), 0.08, 0.08, OAK).of(MK.CLOTH); for r: Array in [[Vector3(0, 6.1, -0.4), Vector3(0, 1.75, -5.2)], [Vector3(0, 6.1, -0.4), Vector3(0, 4.0, -3.9)], [Vector3(0, 6.1, -0.4), Vector3(0, 4.7, 3.9)], [Vector3(0, 6.0, -0.4), Vector3(1.6, 1.3, 0.3)], [Vector3(0, 6.0, -0.4), Vector3(-1.6, 1.3, 0.3)]]: q.rope(r, 0.025, DARK)
	q.of(MK.CLOTH); for i in 8: q.b(-0.03 + 0.05 * sin(i * 1.3), 0.03 + 0.05 * sin(i * 1.3), 3.05, 4.3 + 0.03 * i, 1.0 + i * 0.3 - 0.02, 1.02 + i * 0.3, NET) if false else q.b(-0.10, 0.10, 3.25 + 0.05 * i, 4.1 + i * 0.07, 2.2 + i * 0.16, 2.3 + i * 0.16, NET if i % 2 else NET.darkened(0.15))
	flags_(q, q.hang(Vector3(0, 6.0, -0.45), Vector3(0, 2.0, -5.0), 0.1, 10)); q.of(MK.WOOD).b(-0.75, 0.75, 0.72, 1.15, -2.4, -1.2, TEAL).b(-0.8, 0.8, 1.13, 1.2, -2.45, -1.15, WHITE); _crate(q, xf(Vector3(0.9, 0.92, -0.3), Basis(Vector3.UP, 0.2)), Vector3(0.3, 0.2, 0.3), PINE); pot_(q, xf(Vector3(-0.85, 0.72, 4.1), Basis(Vector3.UP, 0.3)), CORAL); q.of(MK.CLOTH).hoop(Vector3(0.0, 0.80, -3.3), 0.28, 0.06, STRAW)
	for s: float in [-1.0, 1.0]: q.of(MK.GLAZE).m.torus(Vector3(s * 1.20, 1.95, 2.45), 0.24, 0.07, RED, 16, 6, 0.0, 0.0, Vector3(0, 0, PI / 2)); HarbourBuild.word(q.of(MK.GLAZE), "ROSIE", Vector3(s * 1.62, 1.02, -2.55), Vector3(-s * 0.18, 0, -s * 0.98) * -1.0, 0.078, WHITE)
	for s: float in [-1.0, 1.0]: for z: float in [-1.6, 0.4, 2.4]: q.of(MK.LEATHER).m.torus(Vector3(s * 1.90, 0.55, z), 0.22, 0.09, Color("2c2e36"), 12, 6, 0.0, 0.0, Vector3(0, 0, PI / 2))
	return q.of(MK.GLASS).ball(Vector3(0, 5.0, -0.52), Vector3.ONE * 0.12, GLOW, 8, 1.6).m
static func sailboat(kind := 0) -> MK: # 6.5 m, sails furled or up
	var q := kit().of(MK.WOOD); var c: Color = [NAVY, MINT.darkened(0.1), OCHRE][kind]; _skin(q, 6.5, 2.2, 0.7, 0.62, [WHITE, c, WHITE, CREAM], 0.66); _deck(q, 6.5, 2.2, 0.50, PINE, 0.66); q.of(MK.WOOD).b(-0.62, 0.62, 0.5, 0.95, -1.5, 0.6, WHITE).b(-0.68, 0.68, 0.93, 1.0, -1.6, 0.7, c); for s: float in [-1.0, 1.0]: for z: float in [-0.9, -0.1]: q.of(MK.GLASS).b(s * 0.62 - 0.03, s * 0.62 + 0.03, 0.64, 0.84, z - 0.18, z + 0.18, HarbourBuild.DUSK, 0.1)
	q.of(MK.WOOD).b(-0.55, 0.55, 0.42, 0.52, 0.8, 2.6, OAK).rod(Vector3(0, 0.5, -0.9), Vector3(0, 8.0, -0.8), 0.07, PINE, 0.045).rod(Vector3(0, 1.45, -0.85), Vector3(0, 1.55, 2.7), 0.05, PINE).bar(Vector3(0.0, 0.7, 2.8), Vector3(0.1, 0.9, 2.0), 0.05, 0.05, PINE); var sail := CREAM if kind != 2 else Color("c8694a"); q.of(MK.CLOTH)
	if kind == 0:
		for i in 9: q.ball(Vector3(0.03 * (i % 2), 1.66, -0.6 + i * 0.37), Vector3(0.13, 0.14, 0.22), WHITE.darkened(0.05 * (i % 2)), 7)      # rolled up
	else:
		for i in 26: var y := 1.7 + i * 0.23; var l := 3.3 * (1.0 - i / 26.5); var belly := 0.16 * sin(PI * i / 26.0); for k in 6: q.b(belly * sin(PI * (k + 0.5) / 6.0) - 0.03, belly * sin(PI * (k + 0.5) / 6.0) + 0.03, y, y + 0.235, -0.75 + l * k / 6.0, -0.75 + l * (k + 1) / 6.0, sail if i % 5 else sail.darkened(0.08))
		for i in 22: var y := 1.1 + i * 0.27; var z := -3.0 + (y - 1.1) * 0.35; var l := 2.0 * (1.0 - i / 22.5); q.b(-0.03, 0.03, y, y + 0.275, z, z + l, WHITE if i % 5 else WHITE.darkened(0.08))
	for r: Array in [[Vector3(0, 7.9, -0.8), Vector3(0, 0.95, -3.2)], [Vector3(0, 7.9, -0.8), Vector3(0, 0.75, 3.1)], [Vector3(0, 7.4, -0.8), Vector3(1.0, 0.65, -0.3)], [Vector3(0, 7.4, -0.8), Vector3(-1.0, 0.65, -0.3)]]: q.rope(r, 0.02, DARK)
	return q.b(-0.015, 0.015, 7.75, 8.0, -0.8, -0.3, [RED, CORAL, NAVY][kind]).m
static func ferry() -> MK: # Ida, 12 m. You go on board at the side, and there is room for everybody
	var q := kit().of(MK.WOOD); _skin(q, 12.0, 4.4, 0.9, 1.05, [Color("7a3a36"), NAVY, WHITE, CREAM], 0.84); _deck(q, 12.0, 4.4, 0.95, PINE, 0.84)
	HarbourBuild.walls(q, -1.1, 1.1, 0.95, 2.95, -2.9, -1.0, "clap", WHITE); q.of(MK.WOOD).b(-1.4, 1.4, 2.9, 3.05, -3.3, -0.8, CORAL); for x: float in [-0.62, 0.0, 0.62]: HarbourBuild.window(q, xf(Vector3(x, 2.25, -2.9), Basis(Vector3.UP, PI)), 0.25, 0.34, {"frame": CORAL, "lit": true, "nx": 1, "ny": 1})
	for s: float in [-1.0, 1.0]: HarbourBuild.window(q, xf(Vector3(s * 1.1, 2.25, -2.2), Basis(Vector3.UP, s * PI / 2)), 0.40, 0.34, {"frame": CORAL, "lit": true, "ny": 1})
	HarbourBuild.door(q, xf(Vector3(0, 0.95, -1.0)), CORAL, WHITE, {"lamp": false, "w": 0.34})
	for x: float in [-1.55, 1.55]: for z: float in [-0.6, 2.0, 4.6]: q.of(MK.IRON).rod(Vector3(x, 0.95, z), Vector3(x, 3.2, z), 0.05, WHITE)
	for i in 20: var z := -0.8 + (i + 0.5) * 0.285; q.of(MK.CLOTH).b(-1.75, 1.75, 3.2, 3.28, z - 0.143, z + 0.143, WHITE if i % 2 else SKY)
	for s: float in [-1.0, 1.0]: for i in 2: q.of(MK.WOOD).b(s * 1.72 - 0.05, s * 1.72 + 0.05, 2.98, 3.22, -0.8, 4.9, WHITE) if i == 0 else q.b(s * 1.25 - 0.22, s * 1.25 + 0.22, 1.35, 1.42, -0.2, 4.4, OAK).b(s * 1.25 - 0.18, s * 1.25 + 0.18, 0.95, 1.35, 0.1, 0.2, DARK).b(s * 1.25 - 0.18, s * 1.25 + 0.18, 0.95, 1.35, 3.9, 4.0, DARK).b(s * 1.44 - 0.03, s * 1.44 + 0.03, 1.5, 1.85, -0.2, 4.4, PINE)
	q.of(MK.IRON).rod(Vector3(0, 3.0, -1.7), Vector3(0, 4.5, -1.5), 0.36, RED, 0.36, 16).rod(Vector3(0, 3.9, -1.58), Vector3(0, 4.2, -1.54), 0.375, WHITE, 0.375, 16).rod(Vector3(0, 4.45, -1.5), Vector3(0, 4.6, -1.48), 0.39, NAVY, 0.39, 16); for z: float in [-3.9, -4.7]: q.of(MK.WOOD).b(-0.3, 0.3, 0.95, 1.25, z - 0.2, z + 0.2, OAK) if z > -4.5 else q.of(MK.CLOTH).hoop(Vector3(0, 1.02, z), 0.24, 0.06, STRAW)
	for s: float in [-1.0, 1.0]: q.of(MK.GLAZE).m.torus(Vector3(s * 1.15, 1.75, -1.45), 0.24, 0.07, CORAL, 16, 6, 0.0, 0.0, Vector3(0, 0, PI / 2)); HarbourBuild.word(q.of(MK.GLAZE), "IDA", Vector3(s * 2.02, 1.22, -2.6), Vector3(s * 0.12, 0, s * 0.99), 0.10, WHITE)
	q.of(MK.WOOD).rod(Vector3(0, 1.9, -5.2), Vector3(0, 3.6, -5.4), 0.04, WHITE).rod(Vector3(0, 1.3, 5.6), Vector3(0, 3.0, 5.9), 0.04, WHITE).of(MK.CLOTH).b(-0.02, 0.02, 2.5, 3.0, 5.9, 6.6, RED).b(-0.025, 0.025, 2.68, 2.82, 5.9, 6.6, WHITE); flags_(q, q.hang(Vector3(0, 3.6, -5.35), Vector3(0, 3.5, -2.9), 0.15, 7)); return q.m
static func gangway() -> MK:
	var q := kit().of(MK.WOOD).b(-0.5, 0.5, -0.06, 0.02, -0.2, 1.9, PINE); for i in 6: q.b(-0.5, 0.5, 0.02, 0.05, i * 0.3, 0.05 + i * 0.3, OAK)
	for s: float in [-0.5, 0.5]: for z: float in [-0.1, 1.8]: q.b(s - 0.03, s + 0.03, 0, 0.9, z - 0.03, z + 0.03, WHITE)
	for s: float in [-0.5, 0.5]: q.of(MK.CLOTH).rope(q.hang(Vector3(s, 0.85, -0.1), Vector3(s, 0.85, 1.8), 0.1, 5), 0.03, STRAW)
	return q.m
static func pile() -> MK: return kit().of(MK.WOOD).rod(Vector3(0, -5, 0), Vector3(0, 1.55, 0), 0.19, DARK, 0.17, 10).rod(Vector3(0, 1.5, 0), Vector3(0, 1.68, 0), 0.20, WHITE, 0.19, 10).of(MK.IRON).hoop(Vector3(0, 1.2, 0), 0.19, 0.03, IRON).of(MK.CLOTH).hoop(Vector3(0, 0.85, 0), 0.20, 0.04, STRAW).hoop(Vector3(0, 0.77, 0), 0.20, 0.04, STRAW.darkened(0.1)).m
static func buoy(kind := 0) -> MK:
	var c: Color = [RED, LEAF.darkened(0.1)][kind]; var q := kit().of(MK.IRON).turn([Vector2(0.45, -0.5), Vector2(0.62, -0.1), Vector2(0.62, 0.22), Vector2(0.40, 0.36), Vector2(0.001, 0.38)], Vector3.ZERO, c, 16).of(MK.IRON); for i in 4: var a := i * PI / 2 + 0.4; q.bar(Vector3(cos(a) * 0.40, 0.34, sin(a) * 0.40), Vector3(cos(a) * 0.12, 1.5, sin(a) * 0.12), 0.05, 0.05, c)
	return q.of(MK.BRASS).turn([Vector2(0.15, 0.95), Vector2(0.12, 1.1), Vector2(0.001, 1.22)], Vector3.ZERO, BRASS, 10).of(MK.GLASS).ball(Vector3(0, 1.6, 0), Vector3.ONE * 0.12, c.lightened(0.45), 8, 1.8).m
