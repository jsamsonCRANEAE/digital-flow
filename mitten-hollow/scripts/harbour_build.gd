class_name HarbourBuild
extends RefCounted
## How the harbour town is made: the ground under it and the sixteen houses. What stands between them is in harbour_things.gd; where everything is, in harbour.gd.
## Houses are measured from the middle of their floor, with the front door towards +z and y = 0 in their own street.

const WHITE := Color("f4eee2"); const CREAM := Color("efe0c4"); const DARK := Color("4d3a30"); const OAK := Color("8a6242"); const PINE := Color("b98a5c"); const STONE := Color("a39b92"); const STONE2 := Color("877f79"); const IRON := Color("343a46"); const BRASS := Color("dcae52")
const RED := Color("c4473b"); const CORAL := Color("e07c5c"); const ROSE := Color("e39a9c"); const BUTTER := Color("f0cd78"); const OCHRE := Color("d79a43"); const SAGE := Color("8fb08c"); const MINT := Color("a5cfb8"); const TEAL := Color("3f8a8a"); const SKY := Color("86b7d3"); const NAVY := Color("34496d"); const LILAC := Color("a99ac6"); const STRAW := Color("cfae6b"); const LEAF := Color("5d8a45"); const LEAF2 := Color("7aa653")
const PANE := Color("f3b656"); const DUSK := Color("54788f")      # somebody is at home; nobody is
static var snowy := false                          # a white blanket on roofs and streets. Set it before the town is built; the houses stay the same, the blankets are parts of their own (snow_on)

# ---------------------------------------------------------------- the workshop: plain boards and blocks, quick to make
class Kit:
	var white: MK                                  # where snow would lie, if somebody asks for it
	var m := MK.new(); var k := MK.WOOD; var r := RandomNumberGenerator.new()
	func _init() -> void: r.seed = 7
	func face(a: Vector3, b_: Vector3, c: Vector3, d: Vector3, col: Color, out: Vector3) -> Kit: # one skin, whichever way round its corners were named
		_wood(0); if (b_ - a).cross(c - a).dot(out) < 0.0: m.quad(a, d, c, b_, col)
		else: m.quad(a, b_, c, d, col)
		return self
	func of(s: int) -> Kit: k = s; return self
	func thin(on: bool) -> void:
		if m._noting: m._notes.append([&"set", [&"thin", on]])
		else: m.thin = on
	func _wood(ax: int) -> void: # which way the grain runs
		m.of(k); if k != MK.WOOD: return
		if m._noting: m._notes.append([&"set", [&"_ax", ax]])
		else: m._ax = ax
	func t(xf: Transform3D, h: Vector3, c: Color, glow := 0.0, snow := 0.0) -> Kit: # a block: where its middle is, and half its size
		_wood((xf.basis[h.max_axis_index()] as Vector3).abs().max_axis_index()); var slim := h[h.min_axis_index()] < 0.062; if slim: thin(true)
		for ax in 3:
			var a1 := (ax + 1) % 3; var a2 := (ax + 2) % 3; var u := Vector3.ZERO; var v := Vector3.ZERO; var w := Vector3.ZERO; u[a1] = h[a1]; v[a2] = h[a2]; w[ax] = h[ax]
			m.quad(xf * (w - u - v), xf * (w + u - v), xf * (w + u + v), xf * (w - u + v), c, glow, snow); m.quad(xf * (-w - v - u), xf * (-w + v - u), xf * (-w + v + u), xf * (-w - v + u), c, glow, snow)
		if slim: thin(false)
		return self
	func b(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color, glow := 0.0, snow := 0.0) -> Kit: return t(Transform3D(Basis(), Vector3(x0 + x1, y0 + y1, z0 + z1) * 0.5), Vector3(x1 - x0, y1 - y0, z1 - z0) * 0.5, c, glow, snow)
	func ring(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, c: Color) -> Kit: # four walls, no floor and no lid
		_wood(0)
		m.quad(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, y1, z1), Vector3(x0, y1, z1), c); m.quad(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, y1, z0), Vector3(x1, y1, z0), c)
		m.quad(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), c); m.quad(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, y1, z1), Vector3(x0, y1, z0), c); return self
	func bar(a: Vector3, b_: Vector3, w: float, h: float, c: Color, glow := 0.0) -> Kit: # a beam from a to b
		var d := b_ - a; var l := d.length(); var x := d / l; var up := Vector3.UP if absf(x.y) < 0.95 else Vector3.BACK; var z := x.cross(up).normalized(); return t(Transform3D(Basis(x, z.cross(x), z), (a + b_) * 0.5), Vector3(l * 0.5, h * 0.5, w * 0.5), c, glow)
	func rod(a: Vector3, b_: Vector3, r0: float, c: Color, r1 := -1.0, segs := 8, glow := 0.0) -> Kit: thin(r0 < 0.065); m.of(k).cyl(a, b_, r0, r0 if r1 < 0.0 else r1, c, segs, glow); thin(false); return self
	func ball(p: Vector3, s: Vector3, c: Color, segs := 8, glow := 0.0) -> Kit: m.of(k).ball(p, s, c, segs, glow); return self
	func turn(prof: Array, p: Vector3, c: Color, segs := 14, glow := 0.0) -> Kit: m.of(k).lathe(prof, Transform3D(Basis(), p), c, segs, glow); return self
	func hoop(p: Vector3, big: float, small: float, c: Color, rot := Vector3.ZERO, segs := 14) -> Kit: thin(small < 0.065); m.of(k).torus(p, big, small, c, segs, 6, 0.0, 0.0, rot); thin(false); return self
	func rope(pts: Array, w: float, c: Color) -> Kit: thin(true); m.of(k).tube(pts, w, c, 4); thin(false); return self
	func hang(a: Vector3, b_: Vector3, sag: float, n: int) -> Array: return range(n + 1).map(func(i: int) -> Vector3: var u := float(i) / n; return a.lerp(b_, u) + Vector3.DOWN * sag * 4.0 * u * (1.0 - u))

# ---------------------------------------------------------------- letters and little pictures, one square to a cube
const ABC := {"A": "757755", "B": "656560", "C": "344430", "D": "655560", "E": "746470", "G": "345530", "H": "557550", "I": "722270", "K": "556550", "L": "444470", "M": "577550", "N": "655550", "O": "755570", "P": "757440", "R": "756550", "S": "342160", "T": "722220", "U": "555570", "W": "557750", "Y": "552220"}
## Middle of the word at p; u runs to the right as you read, s = one square.
static func word(q: Kit, text: String, p: Vector3, u: Vector3, s: float, c: Color, glow := 0.0) -> void:
	var w := text.length() * 4 - 1; p.y = (floorf(p.y / s) + 0.5) * s; if absf(u.x) > 0.9: p.x = (floorf(p.x / s) + 0.5) * s
	elif absf(u.z) > 0.9: p.z = (floorf(p.z / s) + 0.5) * s
	for i in text.length():
		var g: String = ABC.get(text[i], "000000")
		for y in 5: var row := int(g[y]); for x in 3: if row & (4 >> x): q.t(Transform3D(Basis(), p + u * (i * 4 + x - w * 0.5 + 0.5) * s + Vector3.UP * (2 - y) * s), Vector3.ONE * s * 0.45, c, glow)
const ICON := {
	"inn": ["...oo....", "..oooo...", ".ooo.....", ".oo......", ".ooo.....", "..oooo...", "...oo...."], "ropes": ["..ooooo..", ".o.....o.", ".o.ooo.o.", ".o.o.o.o.", ".o.ooo.o.", ".o.....o.", "..oooooo."], "chowder": ["..w..w...", "...w..w..", "rrrrrrrrr", "rrrrrrrrr", ".rrrrrrr.", "..rrrrr..", "..rrrrr.."],
	"toys": ["....w....", "....ww...", "....www..", "....wwww.", "....w....", "rrrrrrrrr", ".rrrrrrr."], "tackle": [".......o.", ".bbb...oo", "bwbbb.oo.", "bbbbbooo.", "bbbbb.oo.", ".bbb...oo", ".......o."], "bakery": ["...ooo...", ".ooowooo.", "oowoooowo", "oooo.oooo", "oo.....oo", "o.......o", "........."],
	"books": [".bbb.bbb.", "bwwwbwwwb", "bwwwbwwwb", "bwwwbwwwb", "bwwwbwwwb", ".bbbbbbb.", "....b...."], "wool": ["..rrrr...", ".rwrrwr..", "rrrwrrwr.", "rwrrwrrr.", "rrwrrwrr.", ".rrrrrr.w", "..rrrrww."], "paint": [".ooooo...", "ooroobo..", "oooooooo.", "oyoo..oo.", "ooogo.o..", ".ooooo...", "........."],
	"tea": ["..w.w....", "...w.w...", "bbbbbbb..", "bbbbbbbbb", "bbbbbbb.b", ".bbbbbbb.", "..bbbb..."], "post": ["wwwwwwwww", "wrwwwwwrw", "wwrwwwrww", "wwwrwrwww", "wwwwrwwww", "wwwwwwwww", "........."], "clocks": ["..wwwww..", ".wwwbwww.", "wwwwbwwww", "wwwwbbbww", "wwwwwwwww", ".wwwwwww.", "..wwwww.."],
	"stars": ["....y....", "....y....", "..yyyyy..", "yyyyyyyyy", "..yyyyy..", "..yy.yy..", ".y.....y."], "boat": ["....w....", "....ww...", "....www..", "....w....", "rrrrrrrrr", ".rrrrrrr.", "..wwwww.."], "anchor": ["...www...", "...w.w...", "....w....", "..wwwww..", "w...w...w", "ww..w..ww", ".wwwwwww."]}
const INK := {"o": Color("f0b85a"), "w": Color("fbf6ea"), "r": Color("d8503f"), "b": Color("3d6f9c"), "y": Color("ffd866"), "g": Color("5f9a55")}
static func icon(q: Kit, kind: String, p: Vector3, u: Vector3, s: float) -> void:
	var g: Array = ICON[kind]; for y in 7: for x in 9: var ch: String = g[y][x]; if ch != ".": q.t(Transform3D(Basis(), p + u * (x - 4) * s + Vector3.UP * (3 - y) * s), Vector3.ONE * s * 0.45, INK[ch])

# ---------------------------------------------------------------- the ground
## One of 16 squares of 32 m, in steps of 25 cm. Only heights and what it is made of: the stones are drawn by shaders/town.gdshader.
static func ground(ci: int, cj: int) -> Array:
	Harbour.survey(); var n := 128; var h := PackedFloat32Array(); var k := PackedInt32Array(); h.resize((n + 2) * (n + 2)); k.resize((n + 2) * (n + 2))
	for j in n + 2: for i in n + 2: var q := clampi(cj * n + j - 1, 0, Harbour.N - 1) * Harbour.N + clampi(ci * n + i - 1, 0, Harbour.N - 1); h[j * (n + 2) + i] = Harbour._t[q]; k[j * (n + 2) + i] = Harbour._m[q]
	return _steps(h, k, n, n, ci * 32.0 - 64.0, cj * 32.0 - 64.0, 0.25)
## The coast and the hills beyond the square, in steps of two metres.
static func far() -> Array:
	if Harbour.nz == null: Harbour.nz = Harbour._noise()
	var n := 132; var d := 84; var x0 := -132.0; var z0 := -28.0; var h := PackedFloat32Array(); var k := PackedInt32Array(); h.resize((n + 2) * (d + 2)); k.resize(h.size())
	for j in d + 2: for i in n + 2:
		var x := x0 + (i - 0.5) * 2.0; var z := z0 + (j - 0.5) * 2.0; var c := Harbour.nature(x, z) if maxf(absf(x), absf(z)) > 60.0 else Vector3(-99, -99, 0); var y := lerpf(c.x, -2.0, smoothstep(92.0, 138.0, z) + smoothstep(104.0, 130.0, absf(x))); h[j * (n + 2) + i] = floorf(y * 2.0) / 2.0 - (0.5 if maxf(absf(x), absf(z)) < 64.0 else 0.0) if c.x > -3.0 else -99.0; k[j * (n + 2) + i] = int(c.z)
	return _steps(h, k, n, d, x0, z0, 2.0)
## As World._steps, but every patch and every wall also knows what it is made of (UV.x) and how high its upper edge is (UV.y).
static func _steps(h: PackedFloat32Array, kind: PackedInt32Array, n: int, m: int, x0: float, z0: float, c: float) -> Array:
	var V := PackedVector3Array(); var NN := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var w2 := n + 2
	var quad := func(a: Vector3, b: Vector3, d: Vector3, e: Vector3, nn: Vector3, k: int) -> void:
		var q := V.size(); V.append(a); V.append(b); V.append(d); V.append(e); var uv := Vector2(k, maxf(a.y, d.y))
		for i in 4: NN.append(nn); U.append(uv)
		I.append_array([q, q + 1, q + 2, q, q + 2, q + 3])
	var used := PackedByteArray(); used.resize(n * m)
	for j in m: for i in n:
		var o := (j + 1) * w2 + i + 1; if used[j * n + i] or h[o] < -50.0: continue
		var y := h[o]; var k := kind[o]; var w := 1; var d := 1
		while i + w < n and not used[j * n + i + w] and h[o + w] == y and kind[o + w] == k: w += 1
		var go := true
		while go and j + d < m:
			for s in w: if used[(j + d) * n + i + s] or h[o + d * w2 + s] != y or kind[o + d * w2 + s] != k: go = false; break
			if go: d += 1
		for b in d: for s in w: used[(j + b) * n + i + s] = 1
		var a := Vector3(x0 + i * c - 0.002, y, z0 + j * c - 0.002); var e := Vector3(w * c + 0.004, 0, d * c + 0.004); quad.call(a, a + Vector3(e.x, 0, 0), a + e, a + Vector3(0, 0, e.z), Vector3.UP, k)
	for ax in 2: for line in range(-1, n if ax == 0 else m): # walls and risers, joined along each edge
		var long := m if ax == 0 else n; var from := 0; var lo := 0.0; var hi := 0.0; var kk := 0
		for s in long + 1:
			var l := 0.0; var u := 0.0; var k := 0
			if s < long:
				var o := (s + 1) * w2 + line + 1 if ax == 0 else (line + 1) * w2 + s + 1; l = h[o]; u = h[o + (1 if ax == 0 else w2)]; k = kind[o + (1 if ax == 0 else w2)] if u > l else kind[o]
				if line < 0 and u >= l or minf(l, u) < -50.0: l = 0.0; u = 0.0      # a wall belongs to the square of its upper side
				if line == (n if ax == 0 else m) - 1 and u > l: l = 0.0; u = 0.0
			if s == long or l != lo or u != hi or k != kk:
				if lo != hi:
					var y0 := minf(lo, hi) - 0.002; var y1 := maxf(lo, hi); var p := (x0 if ax == 0 else z0) + (line + 1) * c; var qa: float = (z0 if ax == 0 else x0) + from * c - 0.002; var qb := (z0 if ax == 0 else x0) + s * c + 0.002
					if ax == 0:
						if hi > lo: quad.call(Vector3(p, y1, qa), Vector3(p, y1, qb), Vector3(p, y0, qb), Vector3(p, y0, qa), Vector3.LEFT, kk)
						else: quad.call(Vector3(p, y1, qb), Vector3(p, y1, qa), Vector3(p, y0, qa), Vector3(p, y0, qb), Vector3.RIGHT, kk)
					elif hi > lo: quad.call(Vector3(qb, y1, p), Vector3(qa, y1, p), Vector3(qa, y0, p), Vector3(qb, y0, p), Vector3.FORWARD, kk)
					else: quad.call(Vector3(qa, y1, p), Vector3(qb, y1, p), Vector3(qb, y0, p), Vector3(qa, y0, p), Vector3.BACK, kk)
				from = s; lo = l; hi = u; kk = k
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = NN; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; return arr
static var _paving: ShaderMaterial
static func paving() -> ShaderMaterial:
	if _paving == null: _paving = ShaderMaterial.new(); _paving.shader = load("res://shaders/town.gdshader")
	_paving.set_shader_parameter("snowed", 0.85 if snowy else 0.0); return _paving

# ---------------------------------------------------------------- what houses are put together from
## A window on a wall: t stands on the wall, +z points out of it. w and h are half its size.
static func window(q: Kit, t: Transform3D, w: float, h: float, o := {}) -> void:
	var f: Color = o.get("frame", WHITE); var lit: bool = o.get("lit", q.r.randf() < 0.5); var at := func(x: float, y: float, z: float) -> Transform3D: return t * Transform3D(Basis(), Vector3(x, y, z))
	q.of(MK.GLASS).t(at.call(0, 0, 0.03), Vector3(w, h, 0.04), PANE if lit else DUSK, 0.34 if lit else 0.08)
	if lit and h > 0.44 and w < 0.5: q.of(MK.CLOTH).t(at.call(0, h - 0.06, 0.05), Vector3(w, 0.07, 0.035), Color("f6e3c4"), 0.10)      # half curtains
	q.of(MK.WOOD); for s: float in [-1.0, 1.0]: q.t(at.call(s * (w + 0.05), 0, 0.05), Vector3(0.06, h + 0.10, 0.07), f).t(at.call(0, s * (h + 0.05), 0.05), Vector3(w + 0.10, 0.06, 0.07), f)
	for i in range(1, int(o.get("nx", 2))): q.t(at.call(lerpf(-w, w, float(i) / o.get("nx", 2)), 0, 0.06), Vector3(0.03, h, 0.05), f)
	for i in range(1, int(o.get("ny", 2))): q.t(at.call(0, lerpf(-h, h, float(i) / o.get("ny", 2)), 0.06), Vector3(w, 0.03, 0.05), f)
	q.t(at.call(0, -h - 0.12, 0.10), Vector3(w + 0.14, 0.04, 0.13), f)
	if o.has("arch"): for i in 5: var a := PI * (i + 0.5) / 5.0; q.of(MK.STONE).t(at.call(cos(a) * (w + 0.02), h + 0.06 + sin(a) * w * 0.55, 0.05), Vector3(0.11, 0.09, 0.08), o.arch)
	if o.has("shut"): # shutters, two boards and a batten
		for s: float in [-1.0, 1.0]: q.of(MK.WOOD).t(at.call(s * (w + 0.13 + w * 0.5), 0, 0.045), Vector3(w * 0.48, h + 0.04, 0.045), o.shut); for y: float in [-0.5, 0.5]: q.t(at.call(s * (w + 0.13 + w * 0.5), y * h, 0.09), Vector3(w * 0.48, 0.035, 0.03), (o.shut as Color).darkened(0.18))
	if o.has("box"): flowers(q, t * Transform3D(Basis(), Vector3(0, -h - 0.20, 0.20)), w + 0.08, o.box)
## A box of geraniums, as wide as the window.
static func flowers(q: Kit, t: Transform3D, w: float, c: Color) -> void:
	q.of(MK.WOOD).t(t, Vector3(w, 0.09, 0.11), OAK).of(MK.NEEDLE).t(t * Transform3D(Basis(), Vector3(0, 0.12, 0)), Vector3(w - 0.02, 0.06, 0.12), LEAF).of(MK.SKIN)
	var n := int(w * 9.0); for i in n: q.t(t * Transform3D(Basis(), Vector3(lerpf(-w, w, (i + 0.5) / n), 0.19 + 0.075 * (i * 7 % 3), 0.02 + 0.075 * (i * 5 % 3))), Vector3.ONE * 0.036, c if i % 3 else c.lightened(0.5))
	for i in int(w * 5.0): q.of(MK.NEEDLE).t(t * Transform3D(Basis(), Vector3(q.r.randf_range(-w, w), -0.06 - q.r.randf() * 0.10, 0.12)), Vector3(0.04, 0.10, 0.03), LEAF2)
## A front door, its step, and a lantern beside it.
static func door(q: Kit, t: Transform3D, c: Color, trim: Color, o := {}) -> void:
	var w: float = o.get("w", 0.44); var at := func(x: float, y: float, z: float) -> Transform3D: return t * Transform3D(Basis(), Vector3(x, y, z))
	q.of(MK.STONE).t(at.call(0, -0.10, 0.24), Vector3(w + 0.22, 0.16, 0.26), STONE); q.of(MK.WOOD); for s: float in [-1.0, 1.0]: q.t(at.call(s * (w + 0.06), 1.04, 0.05), Vector3(0.07, 1.06, 0.08), trim)
	q.t(at.call(0, 2.10, 0.06), Vector3(w + 0.16, 0.08, 0.11), trim).t(at.call(0, 1.04, 0.03), Vector3(w, 1.0, 0.05), c)
	for s: float in [-0.5, 0.5]: q.t(at.call(s * w, 0.52, 0.07), Vector3(w * 0.34, 0.32, 0.02), c.darkened(0.16))
	q.of(MK.GLASS); if o.get("round", false): q.m.of(MK.GLASS).lathe([Vector2(0.001, 0.05), Vector2(0.20, 0.05), Vector2(0.20, -0.02)], t * Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(0, 1.50, 0.04)), PANE, 12, 0.7)
	else: q.t(at.call(0, 1.48, 0.07), Vector3(w * 0.66, 0.32, 0.02), PANE, 0.62); q.of(MK.WOOD).t(at.call(0, 1.48, 0.08), Vector3(0.025, 0.32, 0.03), c).t(at.call(0, 1.48, 0.08), Vector3(w * 0.66, 0.025, 0.03), c)
	q.of(MK.BRASS).t(at.call(w - 0.10, 0.98, 0.12), Vector3.ONE * 0.05, BRASS); if o.get("lamp", true): lantern(q, t * Transform3D(Basis(), Vector3(-w - 0.34, 1.78, 0.10)))
static func lantern(q: Kit, t: Transform3D) -> void: q.of(MK.IRON).t(t * Transform3D(Basis(), Vector3(0, 0.20, 0.06)), Vector3(0.03, 0.03, 0.12), IRON).t(t * Transform3D(Basis(), Vector3(0, 0.15, 0.14)), Vector3(0.10, 0.035, 0.10), IRON).t(t * Transform3D(Basis(), Vector3(0, -0.15, 0.14)), Vector3(0.08, 0.03, 0.08), IRON).of(MK.GLASS).t(t * Transform3D(Basis(), Vector3(0, 0, 0.14)), Vector3(0.07, 0.12, 0.07), Color("ffd58a"), 1.5)
## A striped awning over a shop window, hung from the wall.
static func awning(q: Kit, t: Transform3D, w: float, deep: float, a: Color, b: Color) -> void:
	var n := roundi(w * 2.0 / 0.3125); var e := w / n; var tilt := Basis(Vector3.RIGHT, 0.46); q.of(MK.CLOTH)
	for i in n: var x := -w + (i * 2 + 1) * e; var c := a if i % 2 == 0 else b; q.t(t * Transform3D(tilt, Vector3(x, -0.25 * deep, deep * 0.5)), Vector3(e, 0.035, deep * 0.56), c).t(t * Transform3D(Basis(), Vector3(x, -0.52 * deep - 0.09, deep + 0.005)), Vector3(e * 0.99, 0.09, 0.03), c).t(t * Transform3D(Basis(), Vector3(x, -0.52 * deep - 0.20, deep + 0.005)), Vector3(e * 0.5, 0.03, 0.03), c)
	q.of(MK.IRON); for s: float in [-1.0, 1.0]: q.t(t * Transform3D(Basis(Vector3.RIGHT, -0.5), Vector3(s * (w - 0.05), -0.52 * deep - 0.10, deep * 0.5)), Vector3(0.025, 0.025, deep * 0.55), IRON)
## The sign that hangs over the street, with a picture on both sides.
static func sign_(q: Kit, t: Transform3D, kind: String, c: Color) -> void:
	t.origin = ((t.origin / 0.075).floor() + Vector3.ONE * 0.5) * 0.075      # the picture sits on the cubes
	q.of(MK.IRON).t(t * Transform3D(Basis(), Vector3(0, 0.52, 0.5)), Vector3(0.03, 0.03, 0.52), IRON).t(t * Transform3D(Basis(Vector3.RIGHT, -0.7), Vector3(0, 0.34, 0.22)), Vector3(0.025, 0.025, 0.30), IRON); for z: float in [0.28, 0.82]: q.t(t * Transform3D(Basis(), Vector3(0, 0.44, z)), Vector3(0.02, 0.08, 0.02), IRON)
	q.of(MK.WOOD).t(t * Transform3D(Basis(), Vector3(0, 0, 0.55)), Vector3(0.05, 0.36, 0.42), c).t(t * Transform3D(Basis(), Vector3(0, 0.34, 0.55)), Vector3(0.07, 0.04, 0.45), BRASS).t(t * Transform3D(Basis(), Vector3(0, -0.34, 0.55)), Vector3(0.07, 0.04, 0.45), BRASS)
	q.of(MK.GLAZE); for s: float in [-1.0, 1.0]: _icon_x(q, kind, t, s)
static func _icon_x(q: Kit, kind: String, t: Transform3D, s: float) -> void:
	var g: Array = ICON[kind]; for y in 7: for x in 9: var ch: String = g[y][x]; if ch != ".": q.t(t * Transform3D(Basis(), Vector3(s * 0.065, (3 - y) * 0.075, 0.525 - s * (x - 4) * 0.075)), Vector3(0.03, 0.034, 0.034), INK[ch])
## Bricks, boards or plaster on all four sides, from y0 to y1.
static func walls(q: Kit, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, how: String, c: Color) -> void:
	match how:
		"plaster": q.of(MK.PLAIN).ring(x0, x1, y0, y1, z0, z1, c)
		"clap": # boards lying on each other, each with a thin shadow under it
			q.of(MK.WOOD).ring(x0, x1, y0, y1, z0, z1, c); var y := ceilf(y0 / 0.25) * 0.25; while y < y1: q.ring(x0 - 0.01, x1 + 0.01, y, minf(y + 0.0625, y1), z0 - 0.01, z1 + 0.01, c.darkened(0.15)); y += 0.25
		"tar": # boards standing side by side
			q.of(MK.WOOD_Y).ring(x0, x1, y0, y1, z0, z1, c); var n := roundi((x1 - x0) / 0.3125)
			for i in n: if i % 2 == 0: var x := lerpf(x0, x1, float(i) / n); q.m.of(MK.WOOD_Y); for z: float in [z0 - 0.01, z1 + 0.01]: q.t(Transform3D(Basis(), Vector3(x + 0.1, (y0 + y1) * 0.5, z)), Vector3(0.033, (y1 - y0) * 0.5, 0.02), c.lightened(0.10))
			for i in 18: if i % 2 == 0: var z := lerpf(z0, z1, i / 18.0); for x: float in [x0 - 0.01, x1 + 0.01]: q.t(Transform3D(Basis(), Vector3(x, (y0 + y1) * 0.5, z + 0.1)), Vector3(0.02, (y1 - y0) * 0.5, 0.033), c.lightened(0.10))
		"brick", "rubble":
			q.of(MK.STONE).ring(x0, x1, y0, y1, z0, z1, c); var y := ceilf(y0 / 0.1875) * 0.1875
			if how == "brick": while y < y1: q.ring(x0 - 0.004, x1 + 0.004, y, minf(y + 0.0625, y1), z0 - 0.004, z1 + 0.004, c.lerp(CREAM, 0.26)); y += 0.1875
			for i in int((y1 - y0) * (12.0 if how == "brick" else 26.0)): # some came out of the kiln darker
				var big := Vector2(0.125, 0.06) if how == "brick" else Vector2(q.r.randf_range(0.12, 0.26), q.r.randf_range(0.07, 0.13)); var yy := lerpf(y0 + 0.2, y1 - 0.2, q.r.randf()); if how == "brick": yy = floorf(yy / 0.1875) * 0.1875 + 0.125
				var col := c.darkened(0.16) if i % 3 else c.lightened(0.14); var side := i % 4
				if side < 2: q.t(Transform3D(Basis(), Vector3(lerpf(x0 + 0.2, x1 - 0.2, q.r.randf()), yy, z1 if side == 0 else z0)), Vector3(big.x, big.y, 0.02), col)
				else: q.t(Transform3D(Basis(), Vector3(x1 if side == 2 else x0, yy, lerpf(z0 + 0.2, z1 - 0.2, q.r.randf()))), Vector3(0.02, big.y, big.x), col)
		"beam": # plaster between dark beams
			q.of(MK.PLAIN).ring(x0, x1, y0, y1, z0, z1, c); q.of(MK.WOOD); var mid := (y0 + y1) * 0.5; var hh := (y1 - y0) * 0.5
			for z: float in [z0, z1]:
				for y: float in [y0 + 0.07, y1 - 0.07]: q.b(x0 - 0.03, x1 + 0.03, y - 0.08, y + 0.08, z - 0.04, z + 0.04, DARK)
				var n := roundi((x1 - x0) / 1.15); for i in n + 1: var x := lerpf(x0 + 0.05, x1 - 0.05, float(i) / n); q.b(x - 0.07, x + 0.07, y0, y1, z - 0.04, z + 0.04, DARK)
				for s: float in [-1.0, 1.0]: q.t(Transform3D(Basis(Vector3.BACK, s * 0.50), Vector3((x0 + x1) * 0.5 + s * ((x1 - x0) * 0.5 - 0.62), mid, z)), Vector3(0.06, hh * 1.02, 0.03), DARK)
			for x: float in [x0, x1]: for y: float in [y0 + 0.07, y1 - 0.07]: q.b(x - 0.04, x + 0.04, y - 0.08, y + 0.08, z0, z1, DARK)
			for x: float in [x0, x1]: for i in 5: var z := lerpf(z0 + 0.05, z1 - 0.05, i / 4.0); q.b(x - 0.04, x + 0.04, y0, y1, z - 0.07, z + 0.07, DARK)
## A roof over a line drawn from the eaves to the ridge: prof = [half width, height] from the outside in. Along x if the eaves are to the street, along z if the gable is.
static func roof(q: Kit, prof: Array, l0: float, l1: float, along_x: bool, c: Color, how := "tile") -> void:
	var long := Vector3.RIGHT if along_x else Vector3.BACK; var mid := (l0 + l1) * 0.5; var hl := (l1 - l0) * 0.5; var at := func(u: float, y: float, l: float) -> Vector3: return Vector3(l, y, u) if along_x else Vector3(u, y, l)
	for s: float in [-1.0, 1.0]:
		for i in prof.size() - 1:
			var a: Vector2 = prof[i]; var e: Vector2 = prof[i + 1]; var d := a.distance_to(e); var n := maxi(1, roundi(d / (0.27 if how == "tile" else 0.42)))
			for k in n: # one row of tiles lies on the next
				var p0: Vector3 = at.call(s * lerpf(a.x, e.x, float(k) / n), lerpf(a.y, e.y, float(k) / n), mid); var p1: Vector3 = at.call(s * lerpf(a.x, e.x, (k + 1.0) / n), lerpf(a.y, e.y, (k + 1.0) / n), mid); var y := (p1 - p0).normalized(); var z := long.cross(y); var hh := p0.distance_to(p1) * 0.5
				var shade := c.darkened(0.05 + 0.13 * q.r.randf()) if how == "tile" else c.darkened(0.14 * q.r.randf()); var o := (at.call(s, 0.0, 0.0) as Vector3) + Vector3.UP * absf((a.x - e.x) / maxf(0.01, e.y - a.y)); o = o.normalized() * (0.09 if how == "tile" else 0.16); var e0 := long * hl; q.of(MK.STONE if how == "tile" else MK.FUR)
				p1 += y * 0.02; q.thin(true); q.face(p0 - e0 + o, p0 + e0 + o, p1 + e0 + o, p1 - e0 + o, shade, o); if how != "tile": q.face(p0 - e0, p0 + e0, p1 + e0, p1 - e0, c.darkened(0.3), -o); if k == 0: q.face(p0 - e0, p0 + e0, p0 + e0 + o, p0 - e0 + o, shade, -y)
				if how != "tile": for w: float in [-1.0, 1.0]: q.face(p0 + e0 * w, p0 + e0 * w + o, p1 + e0 * w + o, p1 + e0 * w, shade.darkened(0.2), long * w)
				q.thin(false)
				if how == "tile": for j in int(hl * 0.55): var l := q.r.randf_range(-hl, hl); q.t(Transform3D(Basis(long, y, z), (p0 + p1) * 0.5 + long * l + o * 0.5), Vector3(0.14, hh, 0.055), shade.lightened(0.14) if j % 2 else shade.darkened(0.14))
			if q.white: var p: Vector3 = at.call(s * (a.x + e.x) * 0.5, (a.y + e.y) * 0.5, mid); var y := (at.call(s * e.x, e.y, 0.0) - at.call(s * a.x, a.y, 0.0) as Vector3).normalized(); q.white.of(MK.SNOWY).box(Transform3D(Basis(long, y, long.cross(y)), p + Vector3.UP * 0.20), Vector3(hl + 0.04, d * 0.5 + 0.06, 0.13), 0.10, G.SNOW, 0.0, 0.0, 5, 0.06)
	var top: Vector2 = prof[-1]; if top.x < 0.3: q.of(MK.STONE if how == "tile" else MK.FUR).t(Transform3D(Basis(), at.call(0.0, top.y + 0.04, mid)), (Vector3(hl + 0.02, 0.08, 0.13) if along_x else Vector3(0.13, 0.08, hl + 0.02)), c.darkened(0.24))
	if how == "thatch": for i in int(hl * 5.0): var l := mid - hl + (i + 0.5) * 0.4; if l < l1: q.t(Transform3D(Basis(), at.call(0.0, top.y + 0.10, l)), (Vector3(0.10, 0.07, 0.24) if along_x else Vector3(0.24, 0.07, 0.10)), c.darkened(0.30 if i % 2 else 0.10))
static func across(prof: Array, y: float) -> float: # how wide the roof is, this high up
	for i in prof.size() - 1: if y >= prof[i].y and y <= prof[i + 1].y: return lerpf(prof[i].x, prof[i + 1].x, (y - prof[i].y) / maxf(0.001, prof[i + 1].y - prof[i].y))
	return prof[0].x if y < prof[0].y else 0.0
## The wall under the ridge, row by row, and the boards along its edge.
static func gable(q: Kit, prof: Array, y0: float, at: float, out: float, along_x: bool, how: String, c: Color, trim: Color, inset := 0.16) -> void:
	var y := y0; var i := 0; var top: float = prof[-1].y
	while y < top - 0.06:
		var w := across(prof, y + 0.0625) - inset; if w < 0.04: break
		var line := how == "clap" and i % 2 == 0 or how == "brick" and i % 3 == 0; var col := c.darkened(0.15) if how == "clap" and line else (c.lerp(CREAM, 0.26) if line else c); q.of(MK.WOOD if how == "clap" else (MK.WOOD_Y if how == "tar" else MK.STONE)); var d := 0.125 if how != "brick" else 0.0625
		if along_x: q.b(at - 0.06, at + 0.06, y, y + d, -w, w, col)
		else: q.b(-w, w, y, y + d, at - 0.06, at + 0.06, col)
		y += d; i += 1
	q.of(MK.WOOD); for s: float in [-1.0, 1.0]: for j in prof.size() - 1: # bargeboards
		var a: Vector2 = prof[j]; var e: Vector2 = prof[j + 1]; var p0 := Vector3(at + out * 0.34, a.y - 0.10, s * a.x) if along_x else Vector3(s * a.x, a.y - 0.10, at + out * 0.34); var p1 := Vector3(at + out * 0.34, e.y - 0.10, s * e.x) if along_x else Vector3(s * e.x, e.y - 0.10, at + out * 0.34); if p0.distance_to(p1) > 0.1: q.bar(p0, p1, 0.09, 0.20, trim)
static func chimney(q: Kit, x: float, z: float, y0: float, y1: float, c: Color, pots := 2) -> void:
	walls(q, x - 0.34, x + 0.34, y0, y1, z - 0.28, z + 0.28, "brick", c); q.of(MK.STONE).b(x - 0.42, x + 0.42, y1 - 0.02, y1 + 0.13, z - 0.36, z + 0.36, STONE)
	for i in pots: q.turn([Vector2(0.11, 0), Vector2(0.10, 0.30), Vector2(0.13, 0.34), Vector2(0.08, 0.34), Vector2(0.07, 0.1)], Vector3(x + (i - (pots - 1) * 0.5) * 0.32, y1 + 0.12, z), Color("b5694a"), 9)
	if q.white: q.white.of(MK.SNOWY).box(Transform3D(Basis(), Vector3(x, y1 + 0.20, z)), Vector3(0.42, 0.09, 0.36), 0.08, G.SNOW)
## A little house on the roof with a window in it.
static func dormer(q: Kit, x: float, y: float, z: float, deep: float, c: Color, trim: Color, tile: Color, lit := true) -> void:
	walls(q, x - 0.55, x + 0.55, y - 0.5, y + 0.95, z - deep, z, "clap", c); var p := [Vector2(0.78, y + 0.88), Vector2(0.0, y + 1.62)]; var moved := Kit.new(); moved.r = q.r; moved.white = MK.new() if q.white else null; roof(moved, p, z - deep, z + 0.24, false, tile); gable(moved, p, y + 0.90, z - 0.06, 1.0, false, "clap", c, trim, 0.22); q.m.append(moved.m, Transform3D(Basis(), Vector3(x, 0, 0))); if q.white: q.white.append(moved.white, Transform3D(Basis(), Vector3(x, 0, 0)))
	window(q, Transform3D(Basis(), Vector3(x, y + 0.42, z)), 0.30, 0.36, {"frame": trim, "lit": lit})
static func finial(q: Kit, p: Vector3, c: Color) -> void: q.of(MK.WOOD).rod(p, p + Vector3.UP * 0.5, 0.05, c).ball(p + Vector3.UP * 0.55, Vector3.ONE * 0.10, c)

# ---------------------------------------------------------------- sixteen houses
## how the walls are made, their colour, the trim, the roof and its colour, the door, flowers, and how far it leans
const STYLE := {
	"inn": ["plaster", CREAM, RED, "side", Color("a8523f"), RED, CORAL, -0.012], "ropes": ["tar", Color("3b4654"), WHITE, "gable", Color("6d6a70"), OCHRE, BUTTER, 0.022], "chowder": ["clap", BUTTER, WHITE, "barn", Color("7d5a4a"), TEAL, RED, -0.018], "toys": ["brick", Color("bb6049"), WHITE, "step", Color("7a5346"), NAVY, WHITE, 0.0],
	"tackle": ["clap", TEAL, WHITE, "gable", Color("8b4a3c"), BUTTER, ROSE, 0.026], "captain": ["clap", WHITE, NAVY, "hip", Color("58687c"), NAVY, RED, -0.006], "bakery": ["beam", Color("f3e2c0"), DARK, "gable", Color("b06245"), Color("7c9a5e"), ROSE, 0.016], "books": ["plaster", ROSE, WHITE, "gable", Color("6a5a63"), NAVY, WHITE, -0.024],
	"wool": ["rubble", Color("e9dfcd"), SKY, "thatch", STRAW, SKY, LILAC, 0.0], "paint": ["clap", SKY, WHITE, "barn", Color("5d6f88"), CORAL, BUTTER, 0.020], "tea": ["plaster", MINT, WHITE, "side", Color("a35645"), ROSE, CORAL, -0.016], "post": ["brick", Color("a8594a"), CREAM, "step", Color("6c5650"), RED, BUTTER, 0.0],
	"cottage": ["rubble", Color("c9bda9"), WHITE, "thatch", STRAW, Color("7c9a5e"), ROSE, 0.0], "boat": ["clap", Color("f0e9da"), RED, "boat", Color("3e6f96"), RED, CORAL, 0.0], "clocks": ["beam", OCHRE, DARK, "gable", Color("7b4b3d"), DARK, CREAM, -0.020], "stars": ["plaster", Color("4a5f8f"), BUTTER, "side", Color("3c435c"), BUTTER, WHITE, 0.014]}
const SHOPS := {"inn": "INN", "ropes": "ROPES", "chowder": "CHOWDER", "toys": "TOYS", "tackle": "TACKLE", "bakery": "BAKERY", "books": "BOOKS", "wool": "WOOL", "paint": "PAINT", "tea": "TEA", "post": "POST", "clocks": "CLOCKS", "stars": "STARS"}
const BEHIND := [2.5, 2.75, 2.0]                   # how much higher the street behind is
static func house(id: String) -> MK: return _house(id, Kit.new()).m
static func snow_on(id: String) -> MK:
	var q := Kit.new(); q.white = MK.new(); return _house(id, q).white
static func _house(id: String, q: Kit) -> Kit:
	var h: Array = Harbour.HOUSES[id]; var s: Array = STYLE[id]; q.r.seed = hash(id); var W: float = h[2]; var D := Harbour.DEEP * 0.5; var F: int = h[3]; var E := 0.3 + F * Harbour.FLOOR; var wall: Color = s[1]; var trim: Color = s[2]; var tile: Color = s[4]; var bloom: Color = s[6]; var up: float = BEHIND[h[1]]; var front := D
	var jut := 0.22 if s[0] == "beam" else 0.0
	q.of(MK.STONE).ring(-W - 0.10, W + 0.10, -0.6, 0.34, -D - 0.10, D + 0.10, STONE).b(-W - 0.10, W + 0.10, 0.28, 0.36, -D - 0.10, D + 0.10, STONE.lightened(0.08))
	for i in F: front = D + jut * i; walls(q, -W, W, 0.3 + i * Harbour.FLOOR, 0.3 + (i + 1) * Harbour.FLOOR, -D, front, s[0] if i > 0 or s[0] != "beam" else "plaster", wall)
	if jut > 0.0: for i in range(1, F): q.of(MK.WOOD); for x: float in [-W + 0.1, -W * 0.34, W * 0.34, W - 0.1]: q.t(Transform3D(Basis(Vector3.RIGHT, -0.75), Vector3(x, 0.12 + i * Harbour.FLOOR, D + jut * i - 0.10)), Vector3(0.07, 0.22, 0.07), DARK)
	if s[0] in ["clap", "tar"]: for x: float in [-W, W]: for z: float in [-D, D]: q.of(MK.WOOD).b(x - 0.09, x + 0.09, 0.3, E, z - 0.09, z + 0.09, trim)
	if s[0] == "brick": for x: float in [-W, W]: for z: float in [-D, D]: for k in int(E / 0.5): q.of(MK.STONE).b(x - 0.05 - 0.06 * (k % 2), x + 0.05 + 0.06 * (k % 2), 0.34 + k * 0.5, 0.60 + k * 0.5, z - 0.05 - 0.06 * ((k + 1) % 2), z + 0.05 + 0.06 * ((k + 1) % 2), trim.darkened(0.08))
	# the front: a door, and a shop window or two small ones
	var sd := -1.0 if hash(id) % 2 else 1.0; var dx := sd * (W - 0.95); var wx := -sd * 0.78; var ww := W - 1.55
	door(q, Transform3D(Basis(), Vector3(dx, 0.32, D)), s[5], trim, {"round": id in ["inn", "wool", "cottage", "boat"]})
	if SHOPS.has(id) and id != "inn":
		window(q, Transform3D(Basis(), Vector3(wx, 1.52, D + 0.02)), ww, 0.72, {"frame": trim, "lit": true, "nx": roundi(ww * 2.6), "ny": 3}); q.of(MK.WOOD).b(wx - ww - 0.1, wx + ww + 0.1, 0.34, 0.68, D - 0.02, D + 0.07, (s[5] as Color).darkened(0.08))
		_goods(q, id, Vector3(wx, 0.86, D + 0.14), ww)
		if id not in ["ropes", "stars", "clocks", "post"]: awning(q, Transform3D(Basis(), Vector3(wx, 2.62 - (0.25 if F == 1 else 0.0), D + jut + 0.02)), ww + 0.16, 0.85, s[5], WHITE)
		var text: String = SHOPS[id]; var low := E < 3.0; var bw := text.length() * 0.15 + 0.14
		if not low: q.of(MK.WOOD).b(wx - bw, wx + bw, 2.62, 3.10, front - 0.02, front + 0.07, (s[5] as Color).darkened(0.58)); word(q.of(MK.GLAZE), text, Vector3(wx, 2.86, front + 0.095), Vector3.RIGHT, 0.075, Color("fff2d6"))
		sign_(q, Transform3D(Basis(), Vector3(dx + sd * 0.55, 2.72 if not low else 2.3, front)), id, NAVY if s[5] != NAVY else Color("8a3f3a"))
	else: for x: float in ([-0.55] if W < 3.05 and id != "inn" else [-sd * 0.15, -sd * (W - 0.75)]): window(q, Transform3D(Basis(), Vector3(-absf(x) * sd if absf(x) > 0.3 else x, 1.55, D)), 0.40, 0.55, {"frame": trim, "shut": s[5], "box": bloom, "ny": 3})
	if id == "inn": q.of(MK.WOOD).b(-1.0, 1.0, 2.60, 3.06, D - 0.02, D + 0.08, RED.darkened(0.45)); word(q.of(MK.GLAZE), "INN", Vector3(0, 2.83, D + 0.11), Vector3.RIGHT, 0.075, Color("fff2d6")); sign_(q, Transform3D(Basis(), Vector3(dx - sd * 0.85, 2.72, D)), "inn", NAVY)
	# the floors above
	for i in range(1, F): _upstairs(q, id, i, W, D + jut * i, trim, s[5], bloom, F)
	# the sides you can see past the next roof, and the back, where the next street runs
	for sx: float in [-1.0, 1.0]: for i in range(1, F): window(q, Transform3D(Basis(Vector3.UP, sx * PI / 2), Vector3(sx * W, 1.6 + i * Harbour.FLOOR, 0.9)), 0.32, 0.46, {"frame": trim})
	var by := up + 1.45; var n := 0
	while by < E - 0.3: for x: float in ([-W * 0.6, W * 0.6] if n == 0 else [-W * 0.55, 0.0, W * 0.55]): window(q, Transform3D(Basis(Vector3.UP, PI), Vector3(x, by, -D)), 0.34, 0.48, {"frame": trim, "box": bloom} if n == 0 else {"frame": trim, "shut": s[5]}); by += Harbour.FLOOR; n += 1
	if E - up > 2.35: door(q, Transform3D(Basis(Vector3.UP, PI), Vector3(0, up + 0.06, -D)), (s[5] as Color).darkened(0.06), trim, {"lamp": false, "w": 0.38})
	_top(q, id, s, W, D, front, E, trim, tile, wall, bloom)
	return q
## What is behind the glass of a shop.
static func _goods(q: Kit, id: String, p: Vector3, w: float) -> void:
	var n := int(w * 4.4); q.of(MK.WOOD).t(Transform3D(Basis(), p + Vector3(0, -0.06, 0.06)), Vector3(w + 0.1, 0.03, 0.16), PINE)
	for i in n:
		var x := lerpf(-w + 0.12, w - 0.12, (i + 0.5) / n); var at := p + Vector3(x, 0.10, 0.08)
		match id:
			"bakery": q.of(MK.PLAIN).ball(at - Vector3(0, 0.03, 0), Vector3(0.10, 0.07, 0.07), Color("c98a45") if i % 2 else Color("e3b46c"), 7)
			"books": q.of(MK.CLOTH).t(Transform3D(Basis(), at), Vector3(0.05, 0.11 + 0.03 * (i % 3), 0.07), [RED, TEAL, OCHRE, NAVY, SAGE][i % 5])
			"wool": q.of(MK.KNIT).ball(at - Vector3(0, 0.02, 0), Vector3.ONE * 0.10, [ROSE, SKY, BUTTER, LILAC, MINT][i % 5], 7)
			"toys": q.of(MK.GLAZE).t(Transform3D(Basis(), at - Vector3(0, 0.05, 0)), Vector3(0.10, 0.035, 0.05), [RED, NAVY, BUTTER][i % 3]).of(MK.CLOTH).t(Transform3D(Basis(), at + Vector3(0, 0.06, 0)), Vector3(0.04, 0.08, 0.015), WHITE)
			"paint": q.of(MK.IRON).t(Transform3D(Basis(), at - Vector3(0, 0.03, 0)), Vector3(0.06, 0.07, 0.06), STONE).of(MK.GLAZE).t(Transform3D(Basis(), at + Vector3(0, 0.05, 0)), Vector3(0.06, 0.02, 0.06), [RED, BUTTER, TEAL, LILAC, LEAF2, CORAL][i % 6])
			"tackle": q.of(MK.GLAZE).ball(at, Vector3(0.05, 0.08, 0.05), RED if i % 2 else WHITE, 7)
			"ropes": q.of(MK.CLOTH).hoop(at - Vector3(0, 0.05, 0), 0.07, 0.035, STRAW, Vector3.ZERO, 8).hoop(at + Vector3(0, 0.02, 0), 0.06, 0.035, STRAW.darkened(0.12), Vector3.ZERO, 8)
			"clocks": q.of(MK.WOOD).t(Transform3D(Basis(), at), Vector3(0.08, 0.12, 0.05), OAK).of(MK.GLAZE).t(Transform3D(Basis(), at + Vector3(0, 0.03, 0.05)), Vector3(0.045, 0.045, 0.02), WHITE)
			"stars": q.of(MK.BRASS).t(Transform3D(Basis(Vector3.RIGHT, -0.5), at), Vector3(0.03, 0.14, 0.03), BRASS)
			_: q.of(MK.GLAZE).ball(at - Vector3(0, 0.03, 0), Vector3(0.08, 0.07, 0.07), [CREAM, CORAL, MINT][i % 3], 7)
static func _upstairs(q: Kit, id: String, i: int, W: float, z: float, trim: Color, leaf: Color, bloom: Color, F: int) -> void:
	var y := 1.62 + i * Harbour.FLOOR
	match id:
		"books": # a bay from floor to floor, full of reading
			walls(q, -1.0, 1.0, y - 1.05, y + 1.2, z - 0.1, z + 0.55, "plaster", ROSE.lightened(0.15)); window(q, Transform3D(Basis(), Vector3(0, y, z + 0.55)), 0.72, 0.62, {"frame": trim, "nx": 3, "ny": 3, "lit": true}); for s: float in [-1.0, 1.0]: window(q, Transform3D(Basis(Vector3.UP, s * PI / 2), Vector3(s * 1.0, y, z + 0.25)), 0.16, 0.62, {"frame": trim, "lit": true, "nx": 1}); window(q, Transform3D(Basis(), Vector3(s * (W - 0.62), y, z)), 0.26, 0.5, {"frame": trim, "box": bloom})
			if i == F - 1: q.of(MK.STONE).t(Transform3D(Basis(Vector3.RIGHT, 0.5), Vector3(0, y + 1.33, z + 0.30)), Vector3(1.15, 0.06, 0.45), Color("6a5a63"))
		"captain": # a balcony to look out from, over the door
			if i == 1:
				q.of(MK.WOOD).b(-1.5, 1.5, y - 1.28, y - 1.12, z - 0.1, z + 1.0, WHITE); for k in 13: var x := -1.44 + k * 0.24; q.b(x - 0.03, x + 0.03, y - 1.12, y - 0.34, z + 0.90, z + 0.96, WHITE)
				for s: float in [-1.5, 1.5]: q.b(s - 0.05, s + 0.05, y - 1.2, y - 0.28, z, z + 0.98, WHITE) if false else q.b(s - 0.05, s + 0.05, y - 1.2, y - 0.24, z + 0.86, z + 0.98, WHITE).b(s - 0.03, s + 0.03, y - 0.38, y - 0.30, z, z + 0.95, WHITE).t(Transform3D(Basis(Vector3.RIGHT, 0.8), Vector3(s, y - 1.5, z + 0.32)), Vector3(0.06, 0.06, 0.45), NAVY)
				q.b(-1.55, 1.55, y - 0.38, y - 0.28, z + 0.88, z + 0.98, NAVY); door(q, Transform3D(Basis(), Vector3(0, y - 1.10, z)), NAVY, WHITE, {"lamp": false}); for s: float in [-1.0, 1.0]: window(q, Transform3D(Basis(), Vector3(s * 1.95, y, z)), 0.34, 0.55, {"frame": trim, "shut": leaf})
			else: for x: float in [-1.9, 0.0, 1.9]: window(q, Transform3D(Basis(), Vector3(x, y, z)), 0.34, 0.5, {"frame": trim, "shut": leaf, "box": bloom})
		"ropes": # big doors under the crane, where the rope goes up
			y += 0.16; q.of(MK.WOOD).b(-0.75, 0.75, y - 0.95, y + 0.95, z - 0.02, z + 0.07, OCHRE); for s: float in [-1.0, 1.0]: q.bar(Vector3(s * 0.05, y - 0.85, z + 0.09), Vector3(s * 0.68, y + 0.85, z + 0.09), 0.05, 0.10, OCHRE.darkened(0.25)).b(s * 0.72 - 0.06, s * 0.72 + 0.06, y - 1.0, y + 1.0, z, z + 0.11, WHITE)
			q.b(-0.8, 0.8, y + 0.92, y + 1.04, z, z + 0.11, WHITE); for s: float in [-1.0, 1.0]: window(q, Transform3D(Basis(), Vector3(s * (W - 0.95), y, z)), 0.38, 0.45, {"frame": trim, "nx": 3, "ny": 2})
		"bakery", "clocks": for x: float in [-W * 0.5, W * 0.5]: window(q, Transform3D(Basis(), Vector3(x, y, z + 0.02)), 0.44, 0.46, {"frame": WHITE, "nx": 3, "ny": 3, "box": bloom})
		"toys", "post": for x: float in [-W * 0.6, 0.0, W * 0.6]: window(q, Transform3D(Basis(), Vector3(x, y - 0.06, z)), 0.36, 0.52, {"frame": trim, "arch": trim.darkened(0.06), "ny": 3, "box": bloom} if absf(x) < 0.1 else {"frame": trim, "arch": trim.darkened(0.06), "ny": 3})
		"stars", "tea": for x: float in [-W * 0.58, W * 0.58]: window(q, Transform3D(Basis(), Vector3(x, y, z)), 0.42, 0.52, {"frame": trim, "shut": leaf, "box": bloom} if id == "tea" else {"frame": trim, "nx": 3, "ny": 3})
		_: for x: float in ([-W * 0.6, 0.0, W * 0.6] if W > 3.05 else [-W * 0.5, W * 0.5]): window(q, Transform3D(Basis(), Vector3(x, y, z)), 0.34, 0.50, {"frame": trim, "shut": leaf, "box": bloom} if i == 1 else {"frame": trim, "shut": leaf})
static func _top(q: Kit, id: String, s: Array, W: float, D: float, front: float, E: float, trim: Color, tile: Color, wall: Color, bloom: Color) -> void:
	match s[3]:
		"gable", "step", "barn": # the gable looks at the street
			var rise := 2.5 if s[3] != "barn" else 2.35; var prof := [Vector2(W + 0.36, E - 0.16), Vector2(0.0, E + rise)] if s[3] != "barn" else [Vector2(W + 0.34, E - 0.10), Vector2(W * 0.62, E + 1.45), Vector2(0.0, E + rise)]; var z0 := -D - 0.30; var z1 := front + 0.36
			if s[3] == "step": z0 = -D + 0.10; z1 = front - 0.10
			roof(q, prof, z0, z1, false, tile)
			for sg: float in [-1.0, 1.0]: gable(q, prof, E - 0.02, front if sg > 0.0 else -D, sg, false, s[0] if s[0] != "beam" else "plaster", wall, trim, 0.20)
			if s[3] == "step": # stairs for the gulls, and white stones on them
				for z: float in [-D, front]: for k in 6: var w := (W + 0.12) * (1.0 - k / 6.0); var y := E - 0.1 + k * 0.52; walls(q, -w, w, y, y + 0.56, z - 0.14, z + 0.14, "brick", wall); q.of(MK.STONE); for sg: float in [-1.0, 1.0]: q.b(sg * w - 0.20, sg * w + 0.20, y + 0.52, y + 0.64, z - 0.20, z + 0.20, trim)
				q.b(-0.5, 0.5, E + 3.02, E + 3.16, front - 0.20, front + 0.20, trim); finial(q, Vector3(0, E + 3.1, front), trim)
			elif s[0] == "beam": q.of(MK.WOOD); for x: float in [-1.0, 0.0, 1.0]: q.b(x - 0.07, x + 0.07, E, E + rise * (1.0 - absf(x) / (W + 0.3)) - 0.3, front + 0.02, front + 0.10, DARK)
			if id == "clocks": # the biggest clock in town
				q.m.of(MK.GLAZE).lathe([Vector2(0.001, 0.05), Vector2(0.74, 0.05), Vector2(0.74, -0.1)], Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(0, E + 0.62, front + 0.12)), WHITE, 24, 0.35); q.of(MK.BRASS).hoop(Vector3(0, E + 0.62, front + 0.17), 0.78, 0.07, BRASS, Vector3(PI / 2, 0, 0), 24); q.of(MK.IRON); for k in 12: var a := TAU * k / 12.0; q.t(Transform3D(Basis(Vector3.BACK, -a), Vector3(sin(a) * 0.60, E + 0.62 + cos(a) * 0.60, front + 0.19)), Vector3(0.03, 0.07 if k % 3 == 0 else 0.04, 0.02), IRON)
			elif id == "ropes": q.of(MK.WOOD).b(-0.10, 0.10, E + rise - 0.72, E + rise - 0.50, front - 0.3, front + 1.25, OAK).of(MK.IRON).hoop(Vector3(0, E + rise - 0.86, front + 1.1), 0.14, 0.05, IRON, Vector3(0, 0, PI / 2), 12).of(MK.CLOTH).rope([Vector3(0.0, E + rise - 0.95, front + 1.22), Vector3(0.02, 3.9, front + 1.20)], 0.03, STRAW).of(MK.IRON).hoop(Vector3(0.02, 3.78, front + 1.20), 0.10, 0.03, IRON, Vector3(PI / 2, 0, 0), 10); window(q, Transform3D(Basis(), Vector3(0, E + 0.72, front)), 0.34, 0.34, {"frame": trim, "lit": true})
			else: window(q, Transform3D(Basis(), Vector3(0, E + (0.72 if s[3] != "step" else 0.95), front + (0.0 if s[3] != "step" else 0.12))), 0.36, 0.46, {"frame": trim, "lit": true, "box": bloom} if s[3] != "step" else {"frame": trim, "arch": trim, "lit": true})
			if s[3] != "step": finial(q, Vector3(0, E + rise, front + 0.34), trim)
			chimney(q, W * 0.55 * (1.0 if W > 2.9 else -1.0), -D * 0.35, E + 0.6, E + rise + 0.65, Color("a8604a"), 2)
		"side", "thatch":
			var rise := 2.25 if s[3] == "side" else 2.5; var prof := [Vector2(D + 0.45, E - 0.20), Vector2(0.0, E + rise)]; roof(q, prof, -W - 0.16, W + 0.16, true, tile, "tile" if s[3] == "side" else "thatch")
			for sg: float in [-1.0, 1.0]: gable(q, prof, E - 0.02, sg * W, sg * 0.4, true, s[0] if s[0] != "rubble" else "plaster", wall, trim if s[3] == "side" else STRAW.darkened(0.2), 0.20)
			if id == "stars": # somebody here stays up late
				q.of(MK.WOOD); walls(q, -1.35, 1.35, E + 0.4, E + 2.3, -1.35, 1.35, "clap", trim); q.of(MK.BRASS).turn([Vector2(1.62, 0), Vector2(1.58, 0.45), Vector2(1.36, 0.95), Vector2(0.94, 1.38), Vector2(0.42, 1.60), Vector2(0.001, 1.66)], Vector3(0, E + 2.3, 0), Color("6f9f98"), 22); q.of(MK.STONE).turn([Vector2(1.70, 0), Vector2(1.70, 0.14), Vector2(1.5, 0.14)], Vector3(0, E + 2.24, 0), WHITE, 22)
				q.of(MK.PLAIN).t(Transform3D(Basis(Vector3.RIGHT, -0.62), Vector3(0, E + 3.28, 0.98)), Vector3(0.30, 0.62, 0.12), Color("1d2233")).of(MK.BRASS); var a := Vector3(0, E + 3.0, 0.5); var b := Vector3(0, E + 4.35, 1.95); q.rod(a, b, 0.20, BRASS, 0.17, 12).rod(b, b + (b - a).normalized() * 0.16, 0.24, BRASS.lightened(0.15), 0.24, 12).of(MK.GLASS).rod(b + (b - a).normalized() * 0.15, b + (b - a).normalized() * 0.19, 0.17, SKY, 0.17, 12)
				for x: float in [-0.8, 0.8]: window(q, Transform3D(Basis(), Vector3(x, E + 1.45, 1.35)), 0.24, 0.34, {"frame": WHITE, "lit": true})
				return
			for x: float in ([-W * 0.52, W * 0.52] if id != "tea" else [0.0]): dormer(q, x, E + 0.55, D - 0.25, 1.9, wall if s[0] != "rubble" else WHITE, trim, tile)
			chimney(q, -W + 0.75, -0.5, E + 0.6, E + rise + 0.7, Color("a8604a") if s[3] == "side" else STONE, 2)
			if id == "inn": # a round tower at the corner, for the room with the best view
				var c := Vector3(-W + 0.35, 0, D - 0.35); q.of(MK.PLAIN).turn([Vector2(1.15, 2.2), Vector2(1.42, 2.75), Vector2(1.42, E + 1.7)], c, CREAM.lightened(0.2), 20).turn([Vector2(1.82, E + 1.55), Vector2(1.72, E + 1.75), Vector2(0.9, E + 3.2), Vector2(0.001, E + 4.7)], c, tile, 20); for k in 7: q.turn([Vector2(1.80 - k * 0.235, E + 1.62 + k * 0.40), Vector2(1.74 - k * 0.235, E + 1.72 + k * 0.40)], c, tile.darkened(0.18), 20)
				for f: float in [3.9, 6.3]: for a: float in [-1.45, -0.45, 0.55]: var b := Basis(Vector3.UP, a); window(q, Transform3D(b, c + b * Vector3(0, f + 0.15, 1.40)), 0.30, 0.52, {"frame": RED, "lit": f > 5.0, "ny": 3})
				q.of(MK.IRON).rod(c + Vector3.UP * (E + 4.6), c + Vector3.UP * (E + 5.7), 0.035, IRON).of(MK.BRASS).ball(c + Vector3.UP * (E + 4.75), Vector3.ONE * 0.11, BRASS); q.t(Transform3D(Basis(), c + Vector3(0.1, E + 5.5, 0)), Vector3(0.36, 0.05, 0.03), BRASS).t(Transform3D(Basis(), c + Vector3(0.14, E + 5.64, 0)), Vector3(0.20, 0.10, 0.03), BRASS).t(Transform3D(Basis(), c + Vector3(-0.28, E + 5.58, 0)), Vector3(0.06, 0.12, 0.03), BRASS)      # a brass whale that knows where the wind comes from
		"hip": # four slopes, and a glass room on top to see who is coming home
			var n := 9; for k in n: var u := k / float(n); var y := E - 0.15 + u * 1.7; var x := lerpf(W + 0.45, 1.35, u); var z := lerpf(D + 0.45, 1.15, u); q.of(MK.STONE).b(-x, x, y, y + 0.22, -z, z, tile.darkened(0.12 * q.r.randf()))
			q.of(MK.WOOD).b(-1.45, 1.45, E + 1.5, E + 1.68, -1.25, 1.25, WHITE); walls(q, -0.95, 0.95, E + 1.6, E + 2.0, -0.85, 0.85, "clap", WHITE); for sg: float in [-1.0, 1.0]: window(q, Transform3D(Basis(Vector3.UP, 0.0 if sg > 0.0 else PI), Vector3(0, E + 2.45, sg * 0.82)), 0.78, 0.42, {"frame": WHITE, "nx": 4, "lit": true}); window(q, Transform3D(Basis(Vector3.UP, sg * PI / 2), Vector3(sg * 0.90, E + 2.45, 0)), 0.66, 0.42, {"frame": WHITE, "nx": 3, "lit": true})
			for k in 5: var u := k / 5.0; q.of(MK.STONE).b(-1.2 + u * 1.1, 1.2 - u * 1.1, E + 2.95 + k * 0.14, E + 3.12 + k * 0.14, -1.1 + u * 1.0, 1.1 - u * 1.0, tile.darkened(0.1 * (k % 2)))
			for k in 11: var x := -1.4 + k * 0.28; for z: float in [-1.2, 1.2]: q.of(MK.WOOD).b(x - 0.025, x + 0.025, E + 1.68, E + 2.0, z - 0.025, z + 0.025, WHITE)
			for z: float in [-1.2, 1.2]: q.b(-1.45, 1.45, E + 2.0, E + 2.07, z - 0.04, z + 0.04, NAVY)
			finial(q, Vector3(0, E + 3.6, 0), WHITE); for x: float in [-W * 0.62, W * 0.62]: chimney(q, x, -0.9, E + 0.4, E + 2.3, Color("a8604a"), 1)
			if q.white: for k in 4: q.white.of(MK.SNOWY).box(Transform3D(Basis(), Vector3(0, E + 0.18 + k * 0.38, 0)), Vector3(lerpf(W + 0.4, 1.6, k / 4.0), 0.11, lerpf(D + 0.4, 1.4, k / 4.0)), 0.10, G.SNOW)
		"boat": _hull_roof(q, W, D, E, tile)
## She sailed for forty years. Then somebody turned her over and moved in.
static func _hull_roof(q: Kit, W: float, D: float, E: float, c: Color) -> void:
	var L := W + 1.05; var n := 26; var rows := 9; var pt := func(i: int, j: int) -> Vector3:
		var u := lerpf(-1.0, 1.0, float(i) / n); var full := pow(1.0 - pow(absf(u), 3.0), 0.7); var a := PI * float(j) / rows; var w := (D + 0.55) * maxf(full, 0.02); return Vector3(u * L, E - 0.15 + 0.5 * u * u + sin(a) * (2.35 + 0.15 * u) * lerpf(0.55, 1.0, full), cos(a) * w)
	q.m.of(MK.WOOD); for i in n: for j in rows: var col := (WHITE if j in [0, rows - 1] else (RED if j in [1, rows - 2] else c)).darkened(0.05 if (i / 4 + j) % 2 else 0.0); q.m.quad(pt.call(i, j), pt.call(i, j + 1), pt.call(i + 1, j + 1), pt.call(i + 1, j), col)
	q.of(MK.WOOD); for i in n: q.bar(pt.call(i, 0) * Vector3(1, 1, 0) + Vector3(0, (pt.call(i, rows / 2) as Vector3).y - (pt.call(i, 0) as Vector3).y + 0.12, 0), pt.call(i + 1, 0) * Vector3(1, 1, 0) + Vector3(0, (pt.call(i + 1, rows / 2) as Vector3).y - (pt.call(i + 1, 0) as Vector3).y + 0.12, 0), 0.14, 0.24, DARK)
	for j in rows: if j % 2 == 0: for i in n: q.bar((pt.call(i, j) as Vector3) * Vector3(1, 1, 1.01), (pt.call(i + 1, j) as Vector3) * Vector3(1, 1, 1.01), 0.05, 0.05, DARK)
	for s: float in [-1.0, 1.0]: for i in 12: var y := E - 0.1 + i * 0.16; var w := (D - 0.1) * (1.0 - pow(i / 13.0, 2.0)); q.b(s * W - 0.05, s * W + 0.05, y, y + 0.17, -w, w, Color("f0e9da") if i % 2 else Color("e2dac8"))
	for x: float in [-1.5, 0.0, 1.5]: q.m.of(MK.GLASS).lathe([Vector2(0.001, 0.05), Vector2(0.27, 0.05), Vector2(0.27, -0.3)], Transform3D(Basis(Vector3.RIGHT, PI / 2 - 0.62), Vector3(x, E + 1.02, D - 0.10)), PANE, 14, 0.7); q.m.of(MK.BRASS).torus(Vector3(x, E + 1.05, D - 0.07), 0.30, 0.06, BRASS, 16, 6, 0.0, 0.0, Vector3(PI / 2 - 0.62, 0, 0))
	q.of(MK.IRON).rod(Vector3(-W + 0.9, E + 1.8, -0.9), Vector3(-W + 0.9, E + 3.3, -0.9), 0.14, IRON).turn([Vector2(0.26, 0), Vector2(0.001, 0.2)], Vector3(-W + 0.9, E + 3.35, -0.9), IRON, 10)
	if q.white: for i in n: q.white.of(MK.SNOWY).ball((pt.call(i, rows / 2) as Vector3) + Vector3(0, 0.12, 0), Vector3(0.3, 0.16, 1.1), G.SNOW, 10)
