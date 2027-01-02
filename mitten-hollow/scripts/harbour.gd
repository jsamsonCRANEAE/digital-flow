class_name Harbour
extends RefCounted
## The harbour town: where everything is. Data and plain functions, no nodes; how it all looks is in harbour_build.gd.
## Everything is measured from the town's own middle. The sea is y = 0 and lies to the north (-z), because that is where the sun stands.
##
## Three streets lie one above the other like rows of seats round the harbour: the quay, Middle Street, Top Street, and above them the station.
## They bend a little towards the water, so you never see the end of a street: bend().

const HALF := 64.0                                 # the town is a square of 128 m
const CELL := 0.25; const RISE := 0.125            # the steps of the ground, as in the hollow
const N := 512
const QUAY := 1.25; const MIDDLE := 3.75; const TOP := 6.5; const STATION := 8.5; const MOLE := 1.75; const ROCK := 2.5
const LEVEL := [QUAY, MIDDLE, TOP, STATION]
const EDGE := [14.5, 27.0, 39.0]                   # where each street ends at the foot of the next one, along the middle line
const DEEP := 5.75                                 # a house, front to back
## What the ground is made of: see shaders/town.gdshader
enum {COBBLE, SLAB, SAND, GRASS, PLANK, PLANKX, GRAVEL, CRAG, BED, STEP}

static func bend(x: float) -> float: var c := clampf(x, -30.0, 30.0); return c * c / -230.0
## The way a house looks out of its front door at x: a little towards the middle of the harbour.
static func facing(x: float) -> float: return atan2(clampf(x, -30.0, 30.0) / -115.0, -1.0)

## Stairs: from x to x, from the foot (north) to the top (south), and from which height to which. Three quarters of a metre to a step.
const STAIRS := [
	[-2.0, 2.5, 7.0, 14.5, QUAY, MIDDLE], [-18.0, -14.5, 5.75, 13.25, QUAY, MIDDLE], [14.5, 18.0, 5.75, 13.25, QUAY, MIDDLE], [25.25, 29.0, 3.75, 11.25, QUAY, MIDDLE],
	[-1.0, 3.5, 18.75, 27.0, MIDDLE, TOP], [-12.5, -9.0, 18.25, 26.5, MIDDLE, TOP], [16.75, 19.75, 17.25, 25.5, MIDDLE, TOP],
	[-3.0, 2.0, 33.0, 39.0, TOP, STATION], [18.0, 21.0, 31.25, 37.25, TOP, STATION]]
## Houses: middle (x), street (0 quay, 1 Middle Street, 2 Top Street), half as wide, floors above its own street.
const HOUSES := {
	"inn": [-21.6, 0, 3.1, 3], "ropes": [-11.0, 0, 2.95, 2], "chowder": [-5.2, 0, 2.75, 2], "toys": [5.75, 0, 2.75, 2], "tackle": [11.2, 0, 2.75, 3], "captain": [21.5, 0, 2.9, 3],
	"bakery": [-22.2, 1, 3.0, 2], "books": [-16.1, 1, 2.95, 3], "wool": [-5.0, 1, 3.5, 1], "paint": [7.1, 1, 3.1, 1], "tea": [13.2, 1, 2.9, 2], "post": [23.4, 1, 3.0, 3],
	"cottage": [-19.2, 2, 3.0, 1], "boat": [-13.0, 2, 3.0, 1], "clocks": [8.1, 2, 3.0, 2], "stars": [14.3, 2, 3.1, 2]}
const FLOOR := 2.4                                 # from one floor to the next
static func house(id: String) -> Transform3D: var h: Array = HOUSES[id]; var x: float = h[0]; return Transform3D(Basis(Vector3.UP, facing(x)), Vector3(x, LEVEL[h[1]], EDGE[h[1]] + 0.25 - DEEP * 0.5 + bend(x)))

## The mole, the ramp to the beach, and the way from Top Street into the park: [points (height in y), half as wide, what it is made of, how far the slope beside it reaches]
const WAYS := [
	[[Vector3(30.5, QUAY, -2), Vector3(30.6, MOLE, -6), Vector3(31.5, MOLE, -26), Vector3(37.6, MOLE, -40), Vector3(38.6, ROCK, -43.5)], 2.5, SLAB, 0.0],
	[[Vector3(-26.4, MIDDLE, 13.6), Vector3(-34, 2.9, 12.6), Vector3(-40.5, 1.75, 8.2), Vector3(-43.4, QUAY, 3.6)], 1.75, COBBLE, 2.5],
	[[Vector3(25.6, TOP, 26.6), Vector3(31, 5.3, 26.0), Vector3(37, 4.3, 24.4)], 1.5, GRAVEL, 2.5]]
const LIGHT := Vector3(40, ROCK, -50)              # the lighthouse
const PIER := Rect2(-25.5, -27.0, 3.5, 25.0)       # wooden, on posts: the sea goes on below it
const SLIP := Rect2(-15.0, -9.0, 5.0, 13.0)        # a ramp into the water, for boats, and for seals
const BAND := Vector3(-20.2, QUAY + 0.375, 1.6); const BAND_R := 2.5
const POND := Vector3(40.5, 3.75, 17.0); const POND_R := 3.6
const POOLS := [Vector3(-58.0, 0.375, -9.6), Vector3(-55.2, 0.375, -13.4), Vector3(-59.4, 0.375, -14.6)]; const POOL_R := [1.5, 1.8, 1.3]
const PATHS := [[Vector2(26.5, 14.6), Vector2(33, 15.4), Vector2(37.2, 10.4), Vector2(45.5, 7.4), Vector2(50.6, 8.4), Vector2(53, 15), Vector2(50, 22.6), Vector2(43, 26.6), Vector2(37, 24.4), Vector2(33.6, 20), Vector2(33, 15.4)]]
const VIEW := Vector2(50.6, 8.4)                   # the best seat in the park
const PLAY := [Vector2(47.0, 21.6), 4.4]           # sand under the swings
const TRACK := [Vector3(-27.0, STATION - 0.5, 54.5), Vector3(20.0, STATION - 0.5, 54.5)]      # top of the sleepers, from the tunnel to the buffers
const PLATFORM := Rect2(-22.0, 48.75, 42.0, 4.0)   # where you get off
## The line of the coast, the land on its right hand: from the far west round the town to the far east.
const COAST := [Vector2(-150, 160), Vector2(-150, -2), Vector2(-112, -10), Vector2(-92, -3), Vector2(-78, -12), Vector2(-67, -18), Vector2(-62.5, -15), Vector2(-60, -6), Vector2(-57.5, -2.6), Vector2(-46, 1), Vector2(-36, 3), Vector2(-26, 3.5), Vector2(-26, -2),
	Vector2(33, -2), Vector2(33, 0.8), Vector2(34.6, 0.9), Vector2(37.2, 0.2), Vector2(43, -0.6), Vector2(50.4, -0.6), Vector2(57.2, 4.2), Vector2(59.7, 13), Vector2(59.7, 22), Vector2(63.6, 31), Vector2(76, 26), Vector2(92, 18), Vector2(112, 24), Vector2(150, 10), Vector2(150, 160)]
## Where you can walk: everything inside this line, except into what is solid. Outside it are deep water, cliffs and hills.
const SHORE := [Vector2(-22, -2), Vector2(-15, -2), Vector2(-15, -5.2), Vector2(-10, -5.2), Vector2(-10, -2), Vector2(28.1, -2), Vector2(29.1, -26.4), Vector2(35.1, -40.3),
	Vector2(36.3, -43.3), Vector2(35.3, -45.4), Vector2(33.5, -47.4), Vector2(32.8, -50), Vector2(34.7, -55.3), Vector2(40, -57.3), Vector2(45.2, -55.2), Vector2(47.2, -50), Vector2(45.4, -45), Vector2(41.6, -43), Vector2(39.6, -39.6), Vector2(33.5, -25.6), Vector2(32.6, -5), Vector2(32.6, 4.6),
	Vector2(36.4, 3.6), Vector2(43, 2.6), Vector2(49.4, 2.6), Vector2(54.4, 6.4), Vector2(56.5, 13.4), Vector2(56.3, 22), Vector2(53, 29), Vector2(44, 31.6), Vector2(36, 31), Vector2(30, 30), Vector2(26, 30.4), Vector2(25.9, 36), Vector2(24, 36.4), Vector2(24, 48.6), Vector2(20.4, 48.7),
	Vector2(20.4, 52.75), Vector2(-22, 52.75), Vector2(-22, 48.7), Vector2(-24, 48.6), Vector2(-24, 36.2), Vector2(-26, 35.6), Vector2(-26, 24.2), Vector2(-27, 24), Vector2(-27, 15.5), Vector2(-34.8, 14.4), Vector2(-42, 9.4), Vector2(-44.6, 7), Vector2(-51, 5.2), Vector2(-56.5, 2.4),
	Vector2(-58.6, -3), Vector2(-61.4, -9), Vector2(-61.6, -15.4), Vector2(-58.4, -17.4), Vector2(-53.5, -17), Vector2(-50.5, -14.4), Vector2(-46, -12.8), Vector2(-36, -10.8), Vector2(-25.5, -10.3), Vector2(-25.5, -27), Vector2(-22, -27)]
const BODY := 0.27                                 # half as wide as a child

# ---------------------------------------------------------------- the ground
static var nz: FastNoiseLite
static func _noise() -> FastNoiseLite: var n := FastNoiseLite.new(); n.seed = 23; n.frequency = 0.035; n.fractal_octaves = 3; return n

## The beach: its upper edge, where the boardwalk runs.
static func back(x: float) -> float:
	if x > -36.0: return lerpf(3.0, 3.5, clampf((x + 36.0) / 10.0, 0.0, 1.0))
	if x > -46.0: return lerpf(1.0, 3.0, (x + 46.0) / 10.0)
	return lerpf(-3.0, 1.0, maxf((x + 57.0) / 11.0, -0.6))

## How far inside a line something is; less than nothing outside.
static func inside(line: Array, x: float, z: float) -> float:
	var p := Vector2(x, z); var d := INF; var odd := false; var a: Vector2 = line[-1]
	for b: Vector2 in line:
		var e := a - b; var w := p - b; var t := clampf(w.dot(e) / e.length_squared(), 0.0, 1.0); d = minf(d, (w - e * t).length_squared())
		if (b.y > z) != (a.y > z) and x < (a.x - b.x) * (z - b.y) / (a.y - b.y) + b.x: odd = not odd
		a = b
	return sqrt(d) if odd else -sqrt(d)

static func park(x: float, z: float) -> float:
	var y := 3.75 + 1.9 * smoothstep(19.0, 2.0, Vector2(x - 50.0, (z - 8.0) * 1.1).length()) + nz.get_noise_2d(x * 1.6, z * 1.6) * 0.40 * smoothstep(28.0, 34.0, x)
	return y + maxf(0.0, z - 31.0) * 0.34

## Everything nobody has built: x height, y height as drawn, z what it is made of.
static func nature(x: float, z: float) -> Vector3:
	var e := inside(COAST, x, z); if e < -17.0: return Vector3(-4.6, -4.6, BED)
	var n := nz.get_noise_2d(x, z); var rough := nz.get_noise_2d(x * 5.0 + 31.0, z * 5.0)
	var sea := maxf(-0.9 + 0.30 * e, -4.6) + n * 0.5                                    # below the water
	var land := 4.6 + maxf(0.0, z - 8.0) * 0.26; var west := 1.0 - smoothstep(-34.0, -25.0, x) * smoothstep(44.0, 56.0, z); if x > -18.0: west = 0.0
	if x > 22.0: land = lerpf(park(x, z), land, smoothstep(57.0, 66.0, x) + 1.0 - smoothstep(22.0, 27.0, x))
	var beach := smoothstep(-65.0, -57.5, x) * west; var d := back(x) - z; var bank := QUAY + maxf(0.0, -d - 5.6) * 0.33
	land = lerpf(land, bank, beach); if z > 44.0 and absf(x) < 36.0: land = lerpf(land, STATION + maxf(0.0, z - 56.0) * 0.9, smoothstep(44.0, 56.0, z) * (1.0 - smoothstep(24.0, 36.0, absf(x))))
	if land > 14.0: land = 14.0 + (land - 14.0) * 0.35
	land += (n * 3.4 + 0.8) * smoothstep(7.0, 15.0, land) * smoothstep(24.0, 40.0, z + absf(x) * 0.3)
	var wild := smoothstep(66.0, 58.0, maxf(absf(x), z)); var steep := clampf((e + rough * 0.9 * wild) / lerpf(5.0, 1.9, wild), 0.0, 1.0); var y := lerpf(sea, land, steep * steep * (3.0 - 2.0 * steep)); var of := float(GRASS) if e + rough > 2.0 else float(CRAG if e > -3.0 else BED)
	if beach > 0.0 and d > -6.0: # sand, running out under the sea
		var s := 1.125 - 0.105 * maxf(d, 0.0) + (rough * 0.10 + n * 0.22) * smoothstep(0.3, 3.0, d) * smoothstep(14.0, 9.0, d); if x > -26.0: s = lerpf(s, sea, smoothstep(-25.0, -19.0, x))
		if d < 0.0: s = QUAY
		y = lerpf(y, maxf(s, -4.6), smoothstep(0.55, 1.0, beach)); if beach > 0.8: of = float(SAND) if y > -1.2 and d > 0.0 or d < -3.2 and rough > 0.05 else (float(PLANKX) if d > -3.2 and d <= 0.0 else float(GRASS if d < 0.0 else BED))
	var t := 1.0 - Vector2(x + 57.6, (z + 12.0) * 0.95).length() / 6.6 + rough * 0.35      # the rocks with the tide pools
	if t > 0.0:
		var r := lerpf(-0.6, 0.62 + rough * 0.5 + n * 0.3, smoothstep(0.0, 0.30, t)); if r > y: y = r; of = float(CRAG)
		for i in 3: var q: float = Vector2(x - POOLS[i].x, z - POOLS[i].z).length() / POOL_R[i] + rough * 0.15; if q < 1.1: y = minf(y, lerpf(-0.05, 0.5, smoothstep(0.45, 1.1, q))); of = float(CRAG)
	return Vector3(y, y, of)

## What is at this spot, thought out from scratch: x height you walk on, y height as drawn, z what it is made of. Slow; ground() remembers.
static func lay(x: float, z: float) -> Vector3:
	for s: Array in STAIRS:
		if x >= s[0] and x < s[1] and z >= s[2] and z < s[3] + 1.0: var f := clampf(z - s[2], 0.0, s[3] - s[2]); return Vector3(s[4] + f / 3.0, s[4] + 0.25 * floorf((f + 0.25) / 0.75), STEP)
	if z < 4.0 and x > -26.0 and x < 50.0:
		if x < -22.0 and z < -2.0 and z > -27.0 and x >= -25.5: var b := nature(x, z); return Vector3(QUAY, b.x, b.z)
		if SLIP.has_point(Vector2(x, z)): var y := QUAY - (4.0 - z) * 0.1875; return Vector3(y, y, SLAB)
		if z < -36.0 and x > 24.0:
			var p := Vector2(x - LIGHT.x, z - LIGHT.z); var r := p.length() + nz.get_noise_2d(x * 4.0, z * 4.0) * 1.6; var q := p.length()
			if q < 6.6: return Vector3(ROCK, ROCK, SLAB if q < 4.4 else COBBLE)
			if r < 12.5 and _way(0, x, z) == null: var y := lerpf(ROCK, -4.0, smoothstep(8.0, 12.5, r)) + nz.get_noise_2d(x * 7.0, z * 7.0) * 0.7 * smoothstep(7.4, 8.6, r); return Vector3(y, y, CRAG)
	var v := z - bend(x)
	if z >= -2.0 and x >= -26.0 and x < 33.0 and v < EDGE[0] and (z < 4.25 or x < 25.0) and (z < 6.75 or x > -24.9):
		var d := Vector2(x - BAND.x, z - BAND.z).length(); if d < BAND_R: return Vector3(BAND.y, BAND.y, PLANK)
		if d < BAND_R + 0.5: return Vector3(QUAY + 0.125, QUAY + 0.125, SLAB)
		return Vector3(QUAY, QUAY, SLAB if z < -1.0 or v > 8.4 or d < BAND_R + 1.0 else COBBLE)
	if absf(x) < 27.0 and v >= EDGE[0] and v < EDGE[1]: return Vector3(MIDDLE, MIDDLE, SLAB if v > 20.9 or v < 15.4 else COBBLE)
	if absf(x) < 26.0 and v >= EDGE[1] and v < EDGE[2]: return Vector3(TOP, TOP, GRASS if x > 21.4 and v > 34.0 else (SLAB if v > 32.9 or v < 27.9 else COBBLE))
	if absf(x) < 24.0 and v >= EDGE[2] and z < 53.0: return Vector3(STATION, STATION, PLANK if z > 52.0 else (SLAB if z > 48.0 or v < 40.0 else COBBLE))
	if x > -27.0 and x < 22.0 and z >= 53.0 and z < 56.25: return Vector3(TRACK[0].y - 0.125, TRACK[0].y - 0.125, GRAVEL)
	for i in WAYS.size(): var w: Variant = _way(i, x, z, WAYS[i][3]); if w != null: return w
	if x > 27.0 and x < 57.0 and z > 2.0 and z < 33.0:
		var y := park(x, z); var q := Vector2(x - POND.x, z - POND.z); var r := q.length() * (1.0 + 0.08 * sin(q.angle() * 3.0)) / POND_R
		if r < 1.35: y = lerpf(POND.y - 0.7, POND.y + 0.15, smoothstep(0.55, 1.05, r)) if r < 1.05 else lerpf(POND.y + 0.15, y, smoothstep(1.05, 1.35, r)); return Vector3(y, y, BED if r < 0.97 else (SLAB if r < 1.06 else GRASS))
		if inside(COAST, x, z) > 2.2:
			for w: Array in PATHS: for i in w.size() - 1: if Geometry2D.get_closest_point_to_segment(Vector2(x, z), w[i], w[i + 1]).distance_to(Vector2(x, z)) < 1.15: return Vector3(y, y, GRAVEL)
			if VIEW.distance_to(Vector2(x, z)) < 2.4: return Vector3(y, y, GRAVEL)
			if Vector2(x, z).distance_to(PLAY[0]) < PLAY[1]: return Vector3(y, y, SAND)
			return Vector3(y, y, GRASS)
	return nature(x, z)
## On one of the WAYS, or on the slope beside it? Otherwise nothing.
static func _way(k: int, x: float, z: float, slope := 0.0) -> Variant:
	var w: Array = WAYS[k]; var p := Vector2(x, z); var best := INF; var y := 0.0
	for i in (w[0] as Array).size() - 1:
		var a: Vector3 = w[0][i]; var b: Vector3 = w[0][i + 1]; var e := Vector2(b.x - a.x, b.z - a.z); var t := clampf((p - Vector2(a.x, a.z)).dot(e) / e.length_squared(), 0.0, 1.0); var d := p.distance_to(Vector2(a.x, a.z) + e * t)
		if d < best: best = d; y = lerpf(a.y, b.y, t)
	if best < w[1]: return Vector3(y, y, w[2])
	if best < w[1] + slope: var n := nature(x, z); var h := lerpf(y, n.x, smoothstep(0.0, 1.0, (best - w[1]) / slope)); return Vector3(h, h, GRASS)
	return null

## The whole square, thought out once and remembered: height, slope, height as drawn, and what it is made of. Any core can do it; until it is done, ground() thinks for itself.
static var _h := PackedFloat32Array(); static var _gx := PackedFloat32Array(); static var _gz := PackedFloat32Array(); static var _t := PackedFloat32Array(); static var _m := PackedByteArray(); static var _in := PackedFloat32Array()
static func known() -> bool: return not _in.is_empty()
static func survey_row(j: int) -> Array:
	var h := PackedFloat32Array(); var t := PackedFloat32Array(); var m := PackedByteArray(); var e := PackedFloat32Array(); h.resize(N); t.resize(N); m.resize(N); var z := -HALF + (j + 0.5) * CELL
	for i in N: var c := lay(-HALF + (i + 0.5) * CELL, z); h[i] = c.x; m[i] = int(c.z); var rise := RISE if int(c.z) in LAID or c.y < 2.0 or z < 27.0 and x_(i) > 26.0 or absf(x_(i)) < 29.0 and z < 53.0 else RISE * 2.0; t[i] = floorf((c.y + (0.01 if int(c.z) in LAID else 0.09)) / rise) * rise
	if j % 2 == 0: for i in N / 2 + 1: e.append(inside(SHORE, -HALF + i * 0.5, -HALF + j * CELL))
	return [h, t, m, e]
static func x_(i: int) -> float: return -HALF + (i + 0.5) * CELL
const LAID := [COBBLE, SLAB, PLANK, STEP]
## How steep it is from one square to the next, without looking over the edge of a wall.
static func _slopes(h: PackedFloat32Array, j: int) -> Array:
	var gx := PackedFloat32Array(); var gz := PackedFloat32Array(); gx.resize(N); gz.resize(N)
	for i in N:
		var k := j * N + i; var y := h[k]
		for ax in 2:
			var a := h[k - [1, N][ax]] if [i, j][ax] > 0 else y; var b := h[k + [1, N][ax]] if [i, j][ax] < N - 1 else y; var l := absf(y - a) < 0.3; var r := absf(b - y) < 0.3
			var g := ((b if r else y) - (a if l else y)) / (CELL * maxi(int(l) + int(r), 1)); if ax == 0: gx[i] = g
			else: gz[i] = g
	return [gx, gz]
## Whoever needs the ground helps to think it out: every caller takes the next row that nobody has, so one core does it alone and four do it in a quarter of the time.
## Call it from spare cores (G.dark.aside). The game's own core never has to wait: until it is done, ground() thinks for itself.
static var _lock := Mutex.new(); static var _rows := []; static var _next := 0; static var _left := 0; static var _pass := 0
static func survey() -> void:
	while not known():
		_lock.lock()
		if _rows.is_empty(): if nz == null: nz = _noise()
		if _rows.is_empty(): _rows.resize(N); _next = 0; _left = N; _pass = 0
		var j := _next; _next += 1; var two := _pass == 1; var h: PackedFloat32Array = _hh; _lock.unlock()
		if j >= N: OS.delay_msec(2); continue
		var r := _slopes(h, j) if two else survey_row(j)
		_lock.lock(); _rows[j] = r; _left -= 1
		if _left == 0: _sum_up(two)
		_lock.unlock()
static var _hh := PackedFloat32Array(); static var _ee := PackedFloat32Array()
static func _sum_up(two: bool) -> void:
	if not two:
		var h := PackedFloat32Array(); var t := PackedFloat32Array(); var m := PackedByteArray(); var e := PackedFloat32Array(); for r: Array in _rows: h.append_array(r[0]); t.append_array(r[1]); m.append_array(r[2]); e.append_array(r[3])
		for i in N / 2 + 1: e.append(-50.0)
		_hh = h; _ee = e; _t = t; _m = m; _next = 0; _left = N; _pass = 1; return
	var x := PackedFloat32Array(); var z := PackedFloat32Array(); for r: Array in _rows: x.append_array(r[0]); z.append_array(r[1])
	_h = _hh; _gx = x; _gz = z; _in = _ee; _rows = []; _hh = PackedFloat32Array(); _ee = _hh
## The next town needs the room.
static func forget() -> void: _lock.lock(); _h = PackedFloat32Array(); _gx = _h; _gz = _h; _t = _h; _m = PackedByteArray(); _in = _h; _lock.unlock()

static func _k(x: float, z: float) -> int: return clampi(int((z + HALF) / CELL), 0, N - 1) * N + clampi(int((x + HALF) / CELL), 0, N - 1)
## How high you stand. Stairs are slopes here; the steps are only drawn, see top().
static func ground(x: float, z: float) -> float:
	if not known(): return _ask(x, z).x
	var k := _k(x, z); return _h[k] + _gx[k] * (fposmod(x + HALF, CELL) - CELL * 0.5) + _gz[k] * (fposmod(z + HALF, CELL) - CELL * 0.5)
static func top(x: float, z: float) -> float: return _t[_k(x, z)] if known() else _ask(x, z).y
static func made_of(x: float, z: float) -> int: return _m[_k(x, z)] if known() else int(_ask(x, z).z)
static func _ask(x: float, z: float) -> Vector3:
	if nz == null: nz = _noise()
	return lay(x, z)
## How far drawn steps stand above the slope you walk on: World.lift.
static func lift(x: float, z: float) -> float: return 0.0 if Rect2(PIER).has_point(Vector2(x, z)) else top(x, z) - ground(x, z)
static func underfoot(x: float, z: float) -> String:
	return "plank" if PIER.has_point(Vector2(x, z)) else {SAND: "sand", GRASS: "grass", PLANK: "plank", PLANKX: "plank", BED: "sand", GRAVEL: "sand"}.get(made_of(x, z), "stone")
static func at(x: float, z: float, up := 0.0) -> Vector3: return Vector3(x, ground(x, z) + up, z)

# ---------------------------------------------------------------- where you can walk
## How many metres are left to the water, the cliff or the hill.
static func room(x: float, z: float) -> float:
	if not known(): return inside(SHORE, x, z)
	var w := N / 2 + 1; var u := clampf((x + HALF) * 2.0, 0.0, w - 1.001); var v := clampf((z + HALF) * 2.0, 0.0, w - 1.001); var i := int(u); var j := int(v); var k := j * w + i
	return lerpf(lerpf(_in[k], _in[k + 1], u - i), lerpf(_in[k + w], _in[k + w + 1], u - i), v - j)
static func walkable(x: float, z: float) -> bool: return room(x, z) >= 0.2
## The nearest place you may be, for a body r wide: slides along the edge instead of stopping.
static func within(x: float, z: float, r := BODY) -> Vector2:
	var p := Vector2(x, z)
	for i in 6:
		var d := room(p.x, p.y); if d >= r: return p
		var g := Vector2(room(p.x + 0.3, p.y) - room(p.x - 0.3, p.y), room(p.x, p.y + 0.3) - room(p.x, p.y - 0.3)); if g.length_squared() < 0.0001: g = Vector2(0, 5) - p
		p += g.normalized() * (r - d + 0.005)
	return p

# ---------------------------------------------------------------- what stands where
const ON := -99.0                                  # as high as the ground is there
## [what (a function in harbour_things.gd), which one, where, which way its front looks (0 = south, PI = out to sea), what is solid about it: [r, height] or [half x, half z, height]]
const THINGS := [
	# the quay
	["bollard", -1, Vector3(-17.2, ON, -1.45), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(-7.6, ON, -1.45), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(-3.4, ON, -1.45), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(3.6, ON, -1.45), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(9.8, ON, -1.45), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(15.8, ON, -1.45), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(20.4, ON, -1.45), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(25.6, ON, -1.45), 0.0, [0.22, 0.6]],
	["bollard", -1, Vector3(28.75, ON, -12.0), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(29.1, ON, -20.5), 0.0, [0.22, 0.6]], ["bollard", -1, Vector3(31.4, ON, -31.0), 0.0, [0.22, 0.6]], ["ladder", -1, Vector3(-5.6, QUAY, -2.04), PI, []], ["ladder", -1, Vector3(17.6, QUAY, -2.04), PI, []], ["ladder", -1, Vector3(28.42, MOLE, -9.0), -PI / 2, []],
	["bandstand", -1, Vector3(-20.2, QUAY + 0.375, 1.6), 0.0, []], ["winch", -1, Vector3(-12.5, ON, 5.7), 0.0, [0.75, 0.35, 0.9]], ["anchor", -1, Vector3(-7.4, ON, 4.3), 0.25, [0.85, 0.6, 1.9]], ["pots", -1, Vector3(-8.9, ON, 0.9), 0.3, [1.0, 0.9]], ["nets", -1, Vector3(-6.9, ON, 0.5), -0.2, [0.62, 0.5]], ["clock", -1, Vector3(-3.5, ON, 5.1), 0.0, [0.32, 4.2]],
	["bench", -1, Vector3(-2.9, ON, 1.3), PI, [0.88, 0.32, 0.7]], ["bench", -1, Vector3(3.0, ON, 1.3), PI, [0.88, 0.32, 0.7]], ["tub", 0, Vector3(-3.1, ON, 6.6), 0.0, [0.38, 0.8]], ["tub", 2, Vector3(3.6, ON, 6.6), 0.0, [0.38, 0.8]], ["tub", 1, Vector3(-18.9, ON, 5.1), 0.0, [0.38, 0.8]],
	["stall", 0, Vector3(6.4, ON, 1.5), 0.0, [1.62, 0.95, 2.6]], ["stall", 1, Vector3(10.0, ON, 1.5), 0.0, [1.62, 0.95, 2.6]], ["stall", 2, Vector3(13.6, ON, 1.5), 0.0, [1.62, 0.95, 2.6]], ["marketsign", -1, Vector3(10.0, ON, 0.35), 0.0, []], ["crates", 0, Vector3(16.9, ON, 1.0), 0.5, [0.95, 1.1]], ["cart", -1, Vector3(21.1, ON, 2.3), 1.5, [0.8, 0.9]],
	["crane", -1, Vector3(22.6, ON, 0.4), 0.0, [0.82, 4.0]], ["crates", 1, Vector3(20.2, ON, 1.1), -0.2, [1.0, 1.2]], ["coil", -1, Vector3(-16.6, ON, -0.2), 0.0, [0.36, 0.5]], ["rack", -1, Vector3(21.4, ON, 3.9), 0.06, [2.15, 0.25, 2.3]], ["barrels", -1, Vector3(25.1, ON, 1.9), 0.0, [0.75, 0.9]], ["floats", -1, Vector3(31.0, ON, 3.95), PI, [1.0, 0.2, 1.8]], ["pots", -1, Vector3(31.9, ON, 0.0), 1.7, [0.9, 0.9]], ["crates", 2, Vector3(30.0, ON, 3.0), 0.3, [1.1, 1.1]], ["oars", -1, Vector3(24.55, ON, 5.1), PI / 2, [0.3, 1.5]],
	["archroom", -1, Vector3(16.2, 6.55, 10.1), PI, []], ["bunting", 6, Vector3(0.25, 6.1, 8.9), 0.0, []], ["bunting", 6, Vector3(0.25, 6.3, 12.2), 0.03, []], ["washing", 4, Vector3(-16.25, 6.3, 8.9), 0.05, []], ["washing", 5, Vector3(-16.1, 6.9, 11.6), -0.08, []], ["washing", 5, Vector3(-10.8, 6.5, 22.6), 0.1, []], ["bunting", 5, Vector3(18.3, 8.6, 21.0), 0.0, []], ["washing", 4, Vector3(18.35, 9.0, 23.6), 0.0, []], ["bunting", 6, Vector3(1.2, 7.0, 22.4), 0.0, []],
	# Middle Street and Top Street
	["fountain", -1, Vector3(9.4, ON, 17.5), 0.0, [1.16, 2.2]], ["bench", -1, Vector3(-7.9, ON, 14.95), 0.06, [0.88, 0.32, 0.7]], ["bench", -1, Vector3(13.0, ON, 14.5), -0.1, [0.88, 0.32, 0.7]], ["tub", 1, Vector3(-3.3, ON, 15.2), 0.0, [0.38, 0.8]], ["tub", 0, Vector3(4.3, ON, 15.2), 0.0, [0.38, 0.8]], ["tub", 2, Vector3(-19.5, ON, 13.9), 0.0, [0.38, 0.8]], ["tub", 0, Vector3(-2.2, ON, 20.9), 0.0, [0.38, 0.8]], ["crates", 2, Vector3(-25.2, ON, 12.7), 0.2, [1.0, 1.0]], ["barrels", -1, Vector3(24.6, ON, 12.5), 0.4, [0.75, 0.9]],
	["limetree", -1, Vector3(-6.6, ON, 30.1), 0.0, [1.0, 2.6]], ["bed", 3, Vector3(-6.7, ON, 38.15), 0.0, [1.55, 0.55, 0.45]], ["bench", -1, Vector3(-9.3, ON, 38.2), PI, [0.88, 0.32, 0.7]], ["bench", -1, Vector3(-4.3, ON, 38.35), PI, [0.6, 0.32, 0.7]], ["bush", 0, Vector3(3.4, ON, 38.1), 0.0, [0.75, 1.1]], ["tub", 1, Vector3(4.5, ON, 32.6), 0.0, [0.38, 0.8]], ["telescope", -1, Vector3(-25.4, ON, 25.3), PI + 0.8, [0.25, 1.3]], ["bench", -1, Vector3(-25.3, ON, 27.6), PI / 2 + 0.2, [0.45, 0.8]], ["bush", 2, Vector3(-25.2, ON, 30.6), 0.0, [0.75, 1.1]],
	["gardenwall", 5, Vector3(23.72, ON, 31.1), PI, []], ["sundial", -1, Vector3(22.9, ON, 34.2), 0.0, [0.34, 1.0]], ["hives", -1, Vector3(22.5, ON, 36.0), PI, [0.95, 0.4, 1.0]], ["bench", -1, Vector3(25.2, ON, 34.9), -PI / 2 - 0.2, [0.45, 0.8]], ["bush", 1, Vector3(25.1, ON, 32.3), 0.0, [0.7, 1.1]], ["bush", 0, Vector3(24.8, ON, 36.1), 1.0, [0.7, 1.1]], ["bed", 2, Vector3(22.05, ON, 32.3), 0.0, [1.0, 0.5, 0.45]],
	# the station
	["station", -1, Vector3(0, STATION, 46.5), PI, []], ["canopy", -1, Vector3(0, STATION, 50.6), 0.0, []], ["luggage", -1, Vector3(5.2, ON, 49.9), 0.1, [0.95, 0.5, 1.1]], ["bench", -1, Vector3(-4.6, ON, 49.25), 0.0, [0.88, 0.32, 0.7]], ["bench", -1, Vector3(-10.0, ON, 49.25), 0.0, [0.88, 0.32, 0.7]], ["bench", -1, Vector3(10.0, ON, 49.25), 0.0, [0.88, 0.32, 0.7]], ["tub", 0, Vector3(-7.3, ON, 49.2), 0.0, [0.38, 0.8]], ["tub", 2, Vector3(7.3, ON, 49.2), 0.0, [0.38, 0.8]],
	["rails", 47, Vector3(-27.0, STATION - 0.5, 54.5), 0.0, []], ["tunnel", -1, Vector3(-27.0, STATION - 0.5, 54.5), 0.0, []], ["signal_", -1, Vector3(20.8, STATION, 53.1), PI / 2, []],
	["tree", 0, Vector3(-13.6, ON, 43.6), 0.0, [0.3, 3.0]], ["tree", 2, Vector3(13.2, ON, 43.2), 1.0, [0.3, 3.0]], ["bench", -1, Vector3(-11.2, ON, 41.0), PI, [0.88, 0.32, 0.7]], ["bench", -1, Vector3(10.6, ON, 40.9), PI, [0.88, 0.32, 0.7]], ["telescope", -1, Vector3(4.2, ON, 39.9), PI, [0.25, 1.3]], ["bed", 4, Vector3(-18.5, ON, 46.4), 0.0, [2.05, 0.55, 0.45]], ["bed", 4, Vector3(18.5, ON, 46.4), 0.0, [2.05, 0.55, 0.45]], ["tub", 1, Vector3(-2.9, ON, 43.3), 0.0, [0.38, 0.8]], ["tub", 1, Vector3(2.9, ON, 43.3), 0.0, [0.38, 0.8]],
	# the mole and the lighthouse
	["lighthouse", -1, Vector3(40, ROCK, -50), -0.24, [3.2, 16.0]], ["keeper", -1, Vector3(45.0, ROCK, -49.6), 0.25, [1.85, 1.45, 3.4]], ["bench", -1, Vector3(43.4, ON, -54.7), PI - 0.55, [0.88, 0.32, 0.7]], ["tub", 2, Vector3(37.5, ON, -46.6), 0.0, [0.38, 0.8]], ["pots", -1, Vector3(31.9, ON, -8.5), 1.4, [0.95, 0.9]], ["coil", -1, Vector3(38.5, ON, -38.7), 0.0, [0.36, 0.5]], ["floats", -1, Vector3(36.0, ON, -53.6), 0.8, [0.5, 1.8]],
	# the park
	["gate", -1, Vector3(27.6, 3.75, 14.6), PI / 2, []], ["whale", -1, Vector3(46.4, ON, 12.9), PI - 0.45, []], ["telescope", -1, Vector3(52.4, ON, 6.9), PI - 0.5, [0.25, 1.3]], ["bench", -1, Vector3(50.9, ON, 10.1), PI - 0.3, [0.88, 0.32, 0.7]], ["bench", -1, Vector3(36.2, ON, 19.9), PI / 2 + 0.3, [0.45, 0.7]], ["bench", -1, Vector3(40.0, ON, 27.9), PI + 0.2, [0.88, 0.32, 0.7]], ["bench", -1, Vector3(53.9, ON, 18.9), -PI / 2, [0.45, 0.7]],
	["duckhouse", -1, Vector3(41.4, 3.70, 17.4), -0.7, []], ["swingframe", -1, Vector3(45.5, ON, 19.9), 0.35, []], ["seesawfoot", -1, Vector3(45.2, ON, 23.7), 0.0, [0.35, 0.8]], ["slide", -1, Vector3(50.4, ON, 20.6), -PI / 2 + 0.3, []],
	["tree", 1, Vector3(31.6, ON, 21.6), 0.0, [0.3, 3.0]], ["tree", 0, Vector3(36.2, ON, 28.4), 2.0, [0.3, 3.0]], ["tree", 2, Vector3(45.0, ON, 29.6), 1.0, [0.3, 3.0]], ["tree", 1, Vector3(51.4, ON, 27.2), 3.0, [0.3, 3.0]], ["tree", 0, Vector3(37.4, ON, 6.2), 1.5, [0.3, 3.0]], ["tree", 2, Vector3(33.8, ON, 9.9), 0.4, [0.3, 3.0]], ["tree", 1, Vector3(41.4, ON, 12.0), 2.5, [0.3, 3.0]], ["bush", 0, Vector3(30.1, ON, 11.9), 0.0, [0.75, 1.1]], ["bush", 1, Vector3(30.0, ON, 17.6), 0.6, [0.75, 1.1]], ["bush", 2, Vector3(37.0, ON, 21.6), 0.9, [0.75, 1.1]], ["bush", 0, Vector3(44.8, ON, 15.9), 0.9, [0.75, 1.1]], ["bush", 1, Vector3(54.6, ON, 11.3), 0.2, [0.75, 1.1]],
	["bed", 4, Vector3(35.0, ON, 17.2), 1.62, [2.05, 0.55, 0.45]], ["bed", 3, Vector3(41.4, ON, 7.4), 0.32, [1.55, 0.55, 0.45]], ["bed", 2, Vector3(47.8, ON, 9.2), 0.2, [1.05, 0.55, 0.45]],
	# the beach
	["hut", 0, Vector3(-29.2, ON, 8.4), PI, [1.1, 1.3, 2.6]], ["hut", 1, Vector3(-32.0, ON, 8.2), PI - 0.03, [1.1, 1.3, 2.6]], ["hut", 2, Vector3(-34.7, ON, 7.9), PI - 0.1, [1.1, 1.3, 2.6]], ["hut", 3, Vector3(-48.0, ON, 4.9), PI - 0.3, [1.1, 1.3, 2.6]], ["hut", 4, Vector3(-50.7, ON, 4.0), PI - 0.34, [1.1, 1.3, 2.6]], ["hut", 5, Vector3(-53.4, ON, 2.9), PI - 0.36, [1.1, 1.3, 2.6]],
	["rowboat", 0, Vector3(-30.6, 1.0, -2.6), 0.5, [0.95, 1.1]], ["rowboat", 1, Vector3(-33.2, 0.95, -3.2), 0.2, [0.95, 1.1]], ["deckchair", 0, Vector3(-38.4, ON, -2.2), PI + 0.25, [0.42, 0.7]], ["deckchair", 1, Vector3(-36.2, ON, -2.4), PI - 0.2, [0.42, 0.7]], ["parasol", -1, Vector3(-37.3, ON, -1.9), PI, [0.15, 1.9]], ["castle", -1, Vector3(-43.2, ON, -5.0), PI, [0.75, 0.6]], ["campfire", -1, Vector3(-49.0, ON, -6.4), 0.0, [0.6, 0.5]], ["driftwood", -1, Vector3(-53.9, ON, -7.2), 1.1, [0.5, 0.6]], ["bottle", -1, Vector3(-60.2, ON, -11.8), 0.7, []],
	["rocks", 0, Vector3(-60.9, ON, -5.9), 0.0, [1.1, 1.2]], ["rocks", 1, Vector3(-54.1, ON, -16.9), 0.0, [1.0, 1.0]], ["rocks", 2, Vector3(36.6, -0.6, 2.2), 0.0, []], ["rocks", 0, Vector3(46.0, -0.7, -0.4), 1.0, []], ["rocks", 1, Vector3(57.6, -0.6, 7.4), 2.0, []], ["rocks", 2, Vector3(33.6, -0.5, -55.4), 0.5, []], ["rocks", 1, Vector3(47.9, -0.4, -45.0), 0.5, []], ["rocks", 0, Vector3(-27.4, 0.4, -8.6), 0.5, [1.0, 1.0]],
	# on the water: sea.gd may let these rock (MOORED)
	["trawler", -1, Vector3(10.6, 0, -4.15), PI / 2, []], ["sailboat", 0, Vector3(27.1, 0, -16.2), 0.0, []], ["sailboat", 1, Vector3(3.8, 0, -17.5), 0.6, []], ["sailboat", 2, Vector3(15.5, 0, -23.5), -0.7, []], ["ferry", -1, Vector3(-19.5, 0, -15.5), 0.0, []], ["rowboat", 2, Vector3(-8.4, 0, -4.2), 0.15, []], ["rowboat", 3, Vector3(23.6, 0, -4.0), 1.2, []], ["buoy", 0, Vector3(-4.0, 0, -36.0), 0.0, []], ["buoy", 1, Vector3(21.0, 0, -37.0), 0.0, []],
	["gangway", -1, Vector3(-22.15, QUAY - 0.02, -13.4), PI / 2, []], ["pile", -1, Vector3(-9.3, 0, -7.4), 0.0, []], ["pile", -1, Vector3(-15.9, 0, -8.4), 0.0, []], ["pile", -1, Vector3(-7.4, 0, -10.2), 0.0, []], ["pile", -1, Vector3(2.4, 0, -5.4), 0.0, []], ["pile", -1, Vector3(19.0, 0, -6.2), 0.0, []], ["pile", -1, Vector3(25.6, 0, -7.0), 0.0, []], ["pile", -1, Vector3(-21.2, 0, -28.4), 0.0, []]]
const MOORED := ["trawler", "sailboat", "ferry", "rowboat", "buoy"]
## What moves by itself (harbour_live.gd): the lamp in the lighthouse, two swings, the seesaw.
const LIVELY := [["lens", -1, Vector3(40, ROCK + 12.42, -50), 0.0, []], ["swing", -1, Vector3(-0.75, 2.52, 0), 0.0, []], ["swing", -1, Vector3(0.75, 2.52, 0), 0.0, []], ["seesaw", -1, Vector3(45.2, ON, 23.7), 0.0, []]]      # the seesaw hangs on its foot, 56 cm up
## Big things have a coarse twin for eyes that are far away.
const TWINS := ["station", "lighthouse", "canopy", "trawler", "ferry", "sailboat", "bandstand", "keeper", "tree", "limetree", "hut", "stall", "archroom", "pier", "whale", "crane", "gate"]
## Lamp posts.
const POSTS := [Vector2(-24.9, 3.0), Vector2(-9.9, 5.9), Vector2(-4.9, 1.0), Vector2(4.1, 4.6), Vector2(17.9, 4.6), Vector2(28.95, 2.9), Vector2(28.8, -7.4), Vector2(29.3, -23.4), Vector2(33.9, -36.5), Vector2(36.3, -45.3), Vector2(-22.35, -10.4), Vector2(-22.35, -24.6),
	Vector2(-24.4, 13.1), Vector2(-9.9, 14.6), Vector2(5.1, 14.95), Vector2(23.4, 13.1), Vector2(-21.0, 26.2), Vector2(4.4, 27.7), Vector2(15.5, 26.7), Vector2(-5.2, 40.4), Vector2(14.9, 40.2), Vector2(-16.0, 41.4),
	Vector2(31.9, 13.7), Vector2(44.2, 9.1), Vector2(53.4, 16.6), Vector2(41.6, 28.2), Vector2(-30.6, 6.95), Vector2(-46.0, 4.4)]
## Rails, walls, fences and hedges: how they are made, and their points (x, height, z). Solid, but you can look and throw over them.
static func rails() -> Array:
	var arc := func(k: int, x0: float, x1: float, n: int) -> Array: return range(n + 1).map(func(i: int) -> Vector3: var x := lerpf(x0, x1, float(i) / n); return Vector3(x, LEVEL[k + 1], EDGE[k] + bend(x) + 0.22))
	var on := func(l: Array) -> Array: return l.map(func(p: Vector2) -> Vector3: return at(p.x, p.y))
	var o := [["iron", arc.call(2, -23.9, -22.5, 1)], ["iron", arc.call(2, -9.7, -3.55, 3)], ["iron", arc.call(2, 2.55, 4.9, 1)], ["iron", arc.call(2, 21.6, 23.9, 1)], ["iron", arc.call(0, -26.9, -25.0, 1)], ["iron", arc.call(0, 24.3, 24.9, 1)]]
	o.append_array([["iron", [Vector3(29.55, 3.75, 11.7), Vector3(29.45, 3.75, 4.5), Vector3(33.0, 3.75, 4.5)]], ["picket", on.call([Vector2(33.1, 4.5), Vector2(36.5, 3.25), Vector2(43, 2.25), Vector2(49.6, 2.25), Vector2(54.7, 6.15), Vector2(56.9, 13.4), Vector2(56.7, 22.1), Vector2(53.3, 29.4)])], ["hedge", on.call([Vector2(53.3, 29.4), Vector2(44.1, 32.0), Vector2(36, 31.4), Vector2(30, 30.4), Vector2(26.4, 30.7)])]])
	o.append_array([["iron", [Vector3(-26.15, TOP, 24.1), Vector3(-26.15, TOP, 29.8)]], ["hedge", [Vector3(-26.3, TOP, 30.4), Vector3(-26.3, TOP, 35.6)]], ["dry", [Vector3(-27.15, MIDDLE, 15.7), Vector3(-27.15, MIDDLE, 23.8)]], ["hedge", [Vector3(26.3, TOP, 28.9), Vector3(26.3, TOP, 36.2)]], ["hedge", [Vector3(24.3, STATION, 36.6), Vector3(24.3, STATION, 48.6)]], ["hedge", [Vector3(-24.3, STATION, 36.6), Vector3(-24.3, STATION, 48.6)]], ["picket", [Vector3(20.5, STATION, 49.0), Vector3(20.5, STATION, 52.4)]], ["picket", [Vector3(-22.15, STATION, 49.0), Vector3(-22.15, STATION, 52.4)]]])
	o.append_array([["hedge", [Vector3(27.6, MIDDLE, 12.5), Vector3(27.6, MIDDLE, 11.7)]], ["hedge", [Vector3(27.6, MIDDLE, 16.8), Vector3(27.6, MIDDLE, 20.0), Vector3(27.2, MIDDLE, 22.9)]], ["dry", on.call([Vector2(-27.2, 15.75), Vector2(-34.9, 14.65), Vector2(-42.2, 9.7), Vector2(-44.8, 7.3)])], ["picket", on.call([Vector2(-27.0, 11.65), Vector2(-33.5, 10.7), Vector2(-38.9, 7.05), Vector2(-40.9, 4.7)])]])
	o.append_array([["rope", [Vector3(-25.3, QUAY, -2.5), Vector3(-25.3, QUAY, -26.7)]], ["rope", [Vector3(-22.2, QUAY, -3.0), Vector3(-22.2, QUAY, -12.2)]], ["rope", [Vector3(-22.2, QUAY, -14.6), Vector3(-22.2, QUAY, -24.0)]], ["rope", [Vector3(-25.85, QUAY, -1.8), Vector3(-25.85, QUAY, 3.0)]], ["stone", [Vector3(32.85, QUAY + 0.2, -2.4), Vector3(32.9, MOLE, -6.0), Vector3(33.75, MOLE, -25.6), Vector3(39.8, MOLE, -39.6), Vector3(41.5, ROCK - 0.3, -42.9)]]])
	o.append(["rope", [Vector2(36.2, -43.5), Vector2(35.0, -45.5), Vector2(33.2, -47.6), Vector2(32.6, -50), Vector2(34.5, -55.5), Vector2(40, -57.5), Vector2(45.4, -55.4), Vector2(47.4, -50), Vector2(45.6, -45), Vector2(42.0, -43)].map(func(p: Vector2) -> Vector3: return Vector3(p.x, ROCK, p.y))]); return o
const LOW := {"dry": 0.55, "rope": 0.95, "hedge": 1.25, "stone": 0.95, "iron": 1.05, "picket": 0.95}      # how high
## Trees on the hills round the town, where nobody walks: [x, z, which, turn, size]
static func grove() -> Array:
	if nz == null: nz = _noise()
	var r := RandomNumberGenerator.new(); r.seed = 41; var o := []; var n := 0
	while o.size() < 84 and n < 3000:
		n += 1; var x := r.randf_range(-96, 92); var z := r.randf_range(2, 92); if o.size() < 46: x = r.randf_range(-62, 62); z = r.randf_range(4, 62)
		if inside(SHORE, x, z) > -3.4 or absf(x) < 31.0 and z < 59.0 or x > 20.0 and z < 33.0 or inside(COAST, x, z) < 5.0 or nz.get_noise_2d(x * 1.5 + 50.0, z * 1.5) < -0.10: continue
		if o.any(func(q: Array) -> bool: return Vector2(q[0] - x, q[1] - z).length() < 3.1): continue
		o.append([x, z, r.randi() % 3, r.randf() * TAU, r.randf_range(0.95, 1.6)])
	return o
## Hard grass along the dunes.
const DUNES := [Vector2(-27.9, 2.2), Vector2(-33.6, 2.2), Vector2(-40.0, 1.2), Vector2(-46.6, 0.0), Vector2(-52.0, -2.1), Vector2(-56.2, -4.3), Vector2(-37.4, 7.9), Vector2(-45.4, 5.6), Vector2(-55.3, 1.6), Vector2(-26.9, 8.9), Vector2(-58.6, -5.2)]
## Water that is not the sea: [middle, half as wide]. The duck pond and the tide pools.
static func waters() -> Array: return [[Vector3(POND.x, 3.70, POND.z), POND_R * 1.1]] + range(3).map(func(i: int) -> Array: return [POOLS[i], POOL_R[i] * 1.15])

# ---------------------------------------------------------------- what Place asks for
static func home() -> Vector2: return Vector2(0.0, 42.0)
static func air(_place: Place, env: Environment) -> void: env.fog_depth_begin = 110.0; env.fog_depth_end = 820.0
static func meshes() -> Array:
	var o := []; for j in 4: for i in 4: o.append(["harbour_ground_%d%d" % [i, j], HarbourBuild.ground.bind(i, j), HarbourBuild.paving])
	o.append(["harbour_far", HarbourBuild.far, HarbourBuild.paving]); return o
const CUBE := {"station": 0.075, "lighthouse": 0.09, "canopy": 0.0625, "trawler": 0.07, "ferry": 0.075, "sailboat": 0.07, "bush": 0.075, "bed": 0.0625, "tree": 0.15, "limetree": 0.15, "whale": 0.0833, "rails": 0.0625, "tunnel": 0.125, "archroom": 0.0625, "keeper": 0.0625, "bandstand": 0.08, "gardenwall": 0.0625, "rocks": 0.125, "pots": 0.0625, "crane": 0.0625, "pile": 0.0625, "buoy": 0.0625, "stall": 0.05, "hut": 0.0625, "gate": 0.0625}
const LIT := ["station", "lighthouse", "canopy", "tunnel", "archroom", "keeper", "gardenwall", "rocks", "hut", "crates", "fountain", "pots", "barrels", "castle", "anchor", "slide", "tub", "bed"]      # thick enough for the light grid; everything else uses the sun's shadow map
static func thing(q: Array) -> Transform3D: var p: Vector3 = q[2]; return Transform3D(Basis(Vector3.UP, q[3]), Vector3(p.x, top(p.x, p.z) if p.y == ON else p.y, p.z))
static func _make(what: String, which := -1) -> MK: return Callable(HarbourThings, what).callv([] if which < 0 else [which])
static func parts() -> Array:
	var o := []; for id: String in HOUSES: o.append(["harbour_" + id, HarbourBuild.house.bind(id), house(id).rotated_local(Vector3.BACK, HarbourBuild.STYLE[id][7]), 0.075, true])
	if HarbourBuild.snowy: for id: String in HOUSES: o.append(["harbour_snow_" + id, HarbourBuild.snow_on.bind(id), house(id).rotated_local(Vector3.BACK, HarbourBuild.STYLE[id][7]), 0.125, true])
	for q: Array in THINGS: o.append(["harbour_%s%s" % [q[0], "" if q[1] < 0 else "_%d" % q[1]], _make.bind(q[0], q[1]), thing(q), CUBE.get(q[0], 0.05), q[0] in LIT])
	for p: Vector2 in POSTS: o.append(["harbour_lamp", HarbourThings.lamp, Transform3D(Basis(), Vector3(p.x, top(p.x, p.y), p.y)), 0.07, false])
	for i in STAIRS.size(): var s: Array = STAIRS[i]; var n := roundi((s[3] - s[2]) / 0.75); o.append(["harbour_cheeks_%d_%d" % [roundi((s[1] - s[0]) * 50.0), n], HarbourThings.cheeks.bind((s[1] - s[0]) * 0.5, n), Transform3D(Basis(), Vector3((s[0] + s[1]) * 0.5, s[4], s[2])), 0.0625, true])
	var l := rails(); for i in l.size(): o.append(["harbour_rail_%d" % i, HarbourThings.along.bind(l[i][0], l[i][1]), Transform3D(), 0.0625 if l[i][0] != "hedge" else 0.125, l[i][0] in ["stone", "dry", "hedge"]])
	o.append(["harbour_pier", HarbourThings.pier, Transform3D(Basis(), Vector3(-23.75, QUAY, -2.0)), 0.0625, true])
	for q: Array in grove(): o.append(["harbour_grove_%d" % q[2], HarbourThings.tree.bind(q[2]), Transform3D(Basis(Vector3.UP, q[3]).scaled(Vector3.ONE * q[4]), Vector3(q[0], nature(q[0], q[1]).x - 0.15, q[1])), 0.375, false])
	for i in DUNES.size(): o.append(["harbour_tufts_%d" % (8 + i % 3 * 3), HarbourThings.tufts.bind(8 + i % 3 * 3), Transform3D(Basis(Vector3.UP, i * 1.3), at(DUNES[i].x, DUNES[i].y)), 0.035, false])
	for q: Array in LIVELY: o.append(["harbour_" + q[0], _make.bind(q[0]), thing(q).translated(Vector3.UP * (0.56 if q[0] == "seesaw" else 0.0)) if q[0] != "swing" else thing(["", 0, Vector3(45.5, ON, 19.9), 0.35]) * Transform3D(Basis(), q[2]), 0.05, false])
	for c: Array in _clocks(): for long in 2: o.append(["harbour_hand_%d" % long, _make.bind("hand", long), (c[0] as Transform3D).translated_local(Vector3(0, 0, 0.03 + 0.03 * long)) * Transform3D(Basis().scaled(Vector3(c[1], c[1], 1.0)), Vector3.ZERO), 0.05, false])
	for q: Array in o.duplicate(): # and the twins
		var w := (q[0] as String).trim_prefix("harbour_"); if HOUSES.has(w) or w.rstrip("0123456789").trim_suffix("_") in TWINS: o.append([q[0] + "_far", q[1], q[2], maxf(q[3] * 2.5, 0.1875), false])
	return o
## Every dial in town: where its middle is, and how wide it is.
static func _clocks() -> Array:
	var o := []; var a := thing(["", 0, Vector3(-3.5, ON, 5.1), 0.0]); var b := Transform3D(Basis(Vector3.UP, PI), Vector3(0, STATION, 46.5))
	for i in 4: var r := Basis(Vector3.UP, i * PI / 2); o.append([a * Transform3D(r, r * Vector3(0, 3.48, 0.40)), 0.31]); o.append([b * Transform3D(r, r * Vector3(0, 7.2, 1.13)), 0.62])
	var h: Array = HOUSES.clocks; o.append([house("clocks").rotated_local(Vector3.BACK, HarbourBuild.STYLE.clocks[7]) * Transform3D(Basis(), Vector3(0, 0.3 + h[3] * FLOOR + 0.62, DEEP * 0.5 + 0.22 * (h[3] - 1) + 0.18)), 0.74]); return o
static func begin(pl: Place) -> void: HarbourLive.begin(pl); Shoreline.begin(pl); HarbourFolk.begin(pl); HarbourPlay.begin(pl)
static func offer(pl: Place, p: Player) -> Array:
	var a := HarbourFolk.offer(pl, p); if a.is_empty(): a = HarbourPlay.offer(pl, p)
	return a if not a.is_empty() else Shoreline.offer(pl, p)
static func bye(pl: Place) -> void: Shoreline.bye(pl)
static func stop() -> Array: return Shoreline.stop()

static func _wall(a: Vector3, b: Vector3, half: float, h: float, more := 0.0) -> Array: var d := b - a; return ["box", (a.x + b.x) * 0.5, (a.z + b.z) * 0.5, Vector2(d.x, d.z).length() * 0.5 + more, half, atan2(-d.z, d.x), h]
static func solids() -> Array:
	if not known() and G.dark: for i in 2: G.dark.alone(survey, func(_none: Variant) -> void: pass)      # somebody is on the way here: begin to think about the ground
	var o := []; for id: String in HOUSES: var h: Array = HOUSES[id]; var t := house(id); o.append(["box", t.origin.x, t.origin.z, h[2] + 0.10, DEEP * 0.5 + 0.10, t.basis.get_euler().y, t.origin.y + 0.3 + h[3] * FLOOR + 1.0])
	for q: Array in THINGS:
		var s: Array = q[4]; var t := thing(q); if s.is_empty(): continue
		if s.size() == 2: o.append(["circle", t.origin.x, t.origin.z, s[0], t.origin.y + s[1]])
		else: o.append(["box", t.origin.x, t.origin.z, s[0], s[1], q[3], t.origin.y + s[2]])
	for p: Vector2 in POSTS: o.append(["circle", p.x, p.y, 0.16, top(p.x, p.y) + 3.2])
	for s: Array in STAIRS: # the cheeks of the stairs, in three pieces, each as high as its handrail
		for x: float in [s[0] - 0.21, s[1] + 0.21]: for i in 3: var z0 := lerpf(s[2] - 0.3, s[3], i / 3.0); var z1 := lerpf(s[2] - 0.3, s[3], (i + 1.0) / 3.0); o.append(["box", x, (z0 + z1) * 0.5, 0.21, (z1 - z0) * 0.5, 0.0, lerpf(s[4], s[5], (i + 1.0) / 3.0) + 1.0])
	for l: Array in rails(): var p: Array = l[1]; for i in p.size() - 1: o.append(_wall(p[i], p[i + 1], {"stone": 0.26, "hedge": 0.42}.get(l[0], 0.12), maxf(p[i].y, p[i + 1].y) + LOW[l[0]], 0.12))
	var add := func(t: Transform3D, x: float, z: float, hx: float, hz: float, h: float) -> void: var p := t * Vector3(x, 0, z); o.append(["box", p.x, p.z, hx, hz, t.basis.get_euler().y, h])
	for i in 7: var a := (i + 1.0) * TAU / 8.0; var p := Vector3(BAND.x + sin(a) * 2.14, 0, BAND.z + cos(a) * 2.14); o.append(["box", p.x, p.z, 0.90, 0.07, a, BAND.y + 0.95])      # round the bandstand
	for s: float in [-1.0, 1.0]:
		o.append(["box", s * 4.2, 46.5, 2.48, 2.35, 0.0, STATION + 5.0]); o.append(["circle", 27.6, 14.6 + s * 1.55, 0.34, 5.8]); o.append(["circle", 10.0 + s * 5.5, 0.35, 0.12, 5.2])
		o.append(["box", -12.5 + s * 2.62, -1.6, 0.12, 3.4, 0.0, QUAY - 0.02])      # the sides of the slip: hop down, walk up
	for i in 7: o.append(["circle", -12.0 + i * 4.0, 51.6, 0.14, STATION + 2.9])
	add.call(thing(["", 0, Vector3(23.72, ON, 31.1), PI]), -1.78, 0.0, 0.74, 0.20, TOP + 2.1); add.call(thing(["", 0, Vector3(23.72, ON, 31.1), PI]), 1.38, 0.0, 1.13, 0.20, TOP + 2.1)
	var w := thing(["", 0, Vector3(46.4, ON, 12.9), PI - 0.45]); for q: Array in [[0.6, 1.05], [-0.7, 0.8], [-2.0, 0.5]]: var p := w * Vector3(0, 0, q[0]); o.append(["circle", p.x, p.z, q[1], p.y + 1.7])
	var f := thing(["", 0, Vector3(45.5, ON, 19.9), 0.35]); for s: float in [-1.7, 1.7]: for z: float in [-0.7, 0.7]: var p := f * Vector3(s, 0, z); o.append(["circle", p.x, p.z, 0.14, p.y + 2.4])
	var d := thing(["", 0, Vector3(50.4, ON, 20.6), -PI / 2 + 0.3]); add.call(d, 0.0, 0.0, 0.62, 0.75, d.origin.y + 2.9); add.call(d, 0.0, 1.5, 0.34, 1.0, d.origin.y + 0.9)
	o.append(["circle", POND.x, POND.z, POND_R * 0.92, 4.45]); o.append(["box", 24.85, 7.9, 0.34, 3.6, 0.0, MIDDLE + 1.0]); o.append(["box", -25.3, 8.9, 0.55, 2.4, 0.0, MIDDLE + 1.0]); o.append(["box", -26.1, -2.0 + 2.5, 0.10, 2.4, 0.0, QUAY - 0.02]); o.append(["box", 30.9, 4.35, 2.1, 0.12, 0.0, 4.75])
	return o
## Where light comes from: lamp posts first, then what shines out of windows and doors. Forty at the most.
static func lamps() -> Array:
	var o := []; var post := Color("ffc27a").lerp(Color("ff9a3c"), 0.5); var warm := Color("ffb765").lerp(Color("ff9a3c"), 0.5)
	for p: Vector2 in POSTS: o.append({"p": Vector3(p.x, top(p.x, p.y) + 2.82, p.y), "col": post, "e": 1.5, "r": 8.5})
	for q: Array in [[Vector3(10.0, 3.1, 1.7), 1.3, 7.0], [Vector3(-20.2, 3.9, 1.6), 1.3, 6.0], [Vector3(16.2, 5.4, 10.1), 1.2, 7.0], [Vector3(0, 11.4, 46.5), 1.3, 7.0], [Vector3(-8, 10.9, 50.6), 1.2, 7.5], [Vector3(8, 10.9, 50.6), 1.2, 7.5], [Vector3(-6.6, 9.3, 30.1), 1.2, 7.0], [Vector3(39.3, 4.4, -46.4), 1.0, 6.0], [Vector3(-21.5, 3.2, 5.2), 1.0, 6.0], [Vector3(7.0, 5.8, 19.9), 1.0, 6.5], [Vector3(-19.5, 5.8, 18.4), 1.0, 6.5], [Vector3(8.0, 8.4, 31.9), 1.0, 6.5]]: o.append({"p": q[0], "col": warm, "e": q[1], "r": q[2]})
	return o

# ---------------------------------------------------------------- where people go, and where things happen
static func _up(l: Array) -> PackedVector3Array:
	var o := PackedVector3Array(); for p: Vector2 in l: o.append(at(p.x, p.y))
	return o
## Ways to walk, from corner to corner, each with the height of the ground. A ring ends where it began.
static func routes() -> Dictionary:
	return {
	"arrival": _up([Vector2(0, 51.0), Vector2(0, 43.6), Vector2(-0.5, 40.4), Vector2(-0.5, 32.4), Vector2(1.2, 28.2), Vector2(1.2, 18.0), Vector2(0.3, 15.6), Vector2(0.3, 6.2), Vector2(0.3, 0.6)]),
	"quay": _up([Vector2(0.3, 0.0), Vector2(0.3, 3.2), Vector2(-5.6, 3.0), Vector2(-5.9, 5.7), Vector2(-8.7, 5.7), Vector2(-10.7, 4.6), Vector2(-14.8, 4.6), Vector2(-17.5, 4.0), Vector2(-18.9, 4.1), Vector2(-20.0, 4.6), Vector2(-22.5, 4.7), Vector2(-20.0, 4.6), Vector2(-18.9, 4.1), Vector2(-17.5, 4.0), Vector2(-14.8, 4.6), Vector2(-10.7, 4.6), Vector2(-8.7, 5.7), Vector2(-5.9, 5.7), Vector2(-5.6, 3.0), Vector2(0.3, 3.2),
		Vector2(5.2, 3.2), Vector2(14.0, 3.6), Vector2(17.2, 2.9), Vector2(18.5, 1.9), Vector2(18.6, -0.5), Vector2(21.2, -0.7), Vector2(22.6, -0.95), Vector2(23.9, -0.8), Vector2(27.2, 1.4), Vector2(23.9, -0.8), Vector2(22.6, -0.95), Vector2(21.2, -0.7), Vector2(18.6, -0.5), Vector2(5.0, -0.5), Vector2(0.3, 0.0)]),
	"streets": _up([Vector2(0.3, 6.2), Vector2(0.3, 15.6), Vector2(-5.5, 17.2), Vector2(-16.2, 16.2), Vector2(-16.2, 12.8), Vector2(-16.2, 5.0), Vector2(-16.2, 12.8), Vector2(-16.2, 16.2), Vector2(-10.8, 17.0), Vector2(-10.8, 26.8), Vector2(-10.6, 28.5), Vector2(-3.8, 28.4), Vector2(1.2, 28.2), Vector2(9.0, 29.4), Vector2(18.2, 28.2), Vector2(18.2, 16.6), Vector2(16.3, 15.2), Vector2(16.3, 4.9), Vector2(13.2, 4.8), Vector2(8.0, 5.5), Vector2(4.6, 5.6), Vector2(0.3, 5.6), Vector2(0.3, 6.2)]),
	"top": _up([Vector2(-0.5, 41.0), Vector2(-9.0, 42.4), Vector2(-18.0, 43.6), Vector2(-9.0, 42.4), Vector2(9.0, 42.4), Vector2(12.2, 42.1), Vector2(16.5, 41.3), Vector2(19.5, 39.4), Vector2(19.5, 30.4), Vector2(24.0, 29.4), Vector2(24.05, 33.0), Vector2(24.0, 29.4), Vector2(9.0, 30.0), Vector2(-0.5, 32.0), Vector2(-0.5, 41.0)]),
	"beach": _up([Vector2(-22.5, 4.7), Vector2(-27.0, 4.6), Vector2(-36.0, 4.4), Vector2(-45.0, 2.4), Vector2(-54.0, -0.6), Vector2(-52.0, -4.0), Vector2(-45.6, -2.4), Vector2(-40.0, -4.6), Vector2(-34.9, -6.2), Vector2(-34.9, -1.0), Vector2(-31.5, 0.5), Vector2(-28.4, 2.4), Vector2(-27.0, 4.6)]),
	"ramp": _up([Vector2(-16.2, 16.2), Vector2(-25.4, 15.6), Vector2(-34.0, 12.6), Vector2(-40.4, 8.2), Vector2(-43.3, 3.4)]),
	"mole": _up([Vector2(27.2, 1.4), Vector2(30.5, -2.4), Vector2(30.9, -14.0), Vector2(31.5, -26.0), Vector2(37.2, -41.4), Vector2(37.4, -44.4), Vector2(36.9, -45.8), Vector2(35.5, -47.2), Vector2(35.3, -49.0), Vector2(36.0, -51.9), Vector2(38.4, -55.3), Vector2(41.8, -55.0)]),
	"park": _up([Vector2(27.2, 1.4), Vector2(27.0, 10.8), Vector2(26.4, 12.3), Vector2(25.6, 14.8), Vector2(29.5, 14.7), Vector2(33.0, 15.2), Vector2(37.2, 10.4), Vector2(45.5, 7.4), Vector2(50.4, 7.9), Vector2(52.6, 9.5), Vector2(53.0, 12.6), Vector2(52.6, 16.0), Vector2(51.9, 23.4), Vector2(43.0, 26.6), Vector2(37.0, 24.4), Vector2(33.4, 20.0), Vector2(33.0, 15.2)]),
	"back": _up([Vector2(18.2, 28.2), Vector2(25.0, 26.6), Vector2(31.0, 26.0), Vector2(37.0, 24.4)])}
static var _spots := {}
## Places with a name: [where, which way somebody standing there looks (G.yaw_of)].
static func spots() -> Dictionary:
	if not _spots.is_empty() and known(): return _spots
	var o := {}; var put := func(n: String, x: float, z: float, yaw: float) -> void: o[n] = [at(x, z), wrapf(yaw, -PI, PI)]
	var to := func(x: float, z: float, tx: float, tz: float) -> float: return atan2(x - tx, z - tz)
	put.call("arrival", 0.0, 51.0, 0.0); put.call("station door", 0.0, 43.4, 0.0); put.call("lookout", -0.5, 40.0, 0.0); put.call("train", -2.0, 52.2, PI)
	for q: Array in [["quay", [[-1.2, -1.55, 0.0], [1.4, -1.55, 0.0], [5.0, -1.55, 0.0], [18.9, -1.55, 0.0], [23.9, -1.55, 0.0]]], ["mole", [[28.55, -14.2, PI / 2], [29.0, -18.0, PI / 2], [30.0, -28.4, PI / 2 + 0.3], [33.5, -39.0, PI / 2 + 0.3]]], ["pier", [[-23.3, -26.55, 0.0], [-24.6, -26.55, 0.0], [-22.55, -25.6, -PI / 2]]], ["rock", [[38.0, -56.5, 0.25], [33.4, -50.6, PI / 2]]]]:
		for i in q[1].size(): var p := within(q[1][i][0], q[1][i][1], 0.32); put.call("fish %s %d" % [q[0], i], p.x, p.y, q[1][i][2])
	put.call("seals", -12.5, 2.2, 0.0); put.call("slip", -12.5, -2.6, 0.0); put.call("ferry", -22.9, -13.4, -PI / 2); put.call("bandstand", -20.2, 1.6, PI); put.call("bandstand front", -20.2, 5.0, 0.0); put.call("lighthouse door", 39.0, -45.4, to.call(39.0, -45.4, 40, -50)); put.call("crane", 22.6, 2.0, 0.0); put.call("fountain", 9.2, 15.9, PI); put.call("limetree", -6.6, 28.7, PI); put.call("clock", -2.4, 4.6, to.call(-2.4, 4.6, -3.5, 5.1))
	for i in 3: put.call("market %d" % i, [6.4, 10.0, 13.6][i], 3.1, 0.0); put.call("behind market %d" % i, [6.4, 10.0, 13.6][i], 0.25, PI)
	var sw := thing(["", 0, Vector3(45.5, ON, 19.9), 0.35]); for i in 2: var p := sw * Vector3([-0.75, 0.75][i], 0, 0); put.call("swing %d" % i, p.x, p.z, 0.35 + PI)
	for i in 2: put.call("seesaw %d" % i, 45.2 + [-1.45, 1.45][i], 23.7, [-PI / 2, PI / 2][i])
	var sl := thing(["", 0, Vector3(50.4, ON, 20.6), -PI / 2 + 0.3]); var a := sl * Vector3(0, 0, -1.7); var b := sl * Vector3(0, 0, 3.4); put.call("slide up", a.x, a.z, -PI / 2 + 0.3 + PI); put.call("slide down", b.x, b.z, -PI / 2 + 0.3 + PI)
	put.call("pond", 38.6, 21.0, to.call(38.6, 21.0, POND.x, POND.z)); put.call("park gate", 26.4, 14.6, -PI / 2); put.call("view", 51.6, 7.9, -0.5); put.call("whale", 48.4, 10.6, to.call(48.4, 10.6, 46.4, 12.9)); put.call("garden", 23.9, 33.4, PI); put.call("garden door", 24.1, 30.2, PI)
	put.call("pools", -55.4, -10.6, 0.5); put.call("bottle", -59.5, -10.9, to.call(-59.5, -10.9, -60.2, -11.8)); put.call("castle", -43.2, -3.6, 0.0); put.call("campfire", -49.0, -4.0, 0.0); put.call("beach", -36.0, -6.8, 0.0); put.call("paddle", -40.0, -9.4, 0.0); put.call("rowboats", -32.0, -0.4, 0.0); put.call("arch", 16.25, 7.4, PI)
	for q: Array in THINGS: # in front of whatever you sit on or look through
		var t := thing(q); if q[0] not in ["bench", "hut", "deckchair", "telescope"]: continue
		var n := 0; while o.has("%s %d" % [q[0], n]): n += 1
		if q[0] == "telescope": var p := t * Vector3(0, 0, -0.75); put.call("telescope %d" % n, p.x, p.z, q[3] + PI)
		elif q[0] == "hut": var p := t * Vector3(0, 0, 2.3); put.call("hut %d" % n, p.x, p.z, q[3])
		else: var p := t * Vector3(0, 0, 0.05); o["%s %d" % [q[0], n]] = [Vector3(p.x, t.origin.y + (0.42 if q[0] == "bench" else 0.36), p.z), wrapf(q[3] + PI, -PI, PI)]      # sitting: the height is the seat's
	for id: String in HOUSES: # in front of every door, and on the seat of whoever keeps the shop
		var t := house(id); var sd := -1.0 if hash(id) % 2 else 1.0; var p := t * Vector3(sd * (HOUSES[id][2] - 0.95), 0, DEEP * 0.5 + 0.85); put.call("door " + id, p.x, p.z, t.basis.get_euler().y); var w := t * Vector3(-sd * 0.78, 0, DEEP * 0.5 + 1.25); put.call("window " + id, w.x, w.z, t.basis.get_euler().y)
	if known(): _spots = o
	return o
## Where a gull likes to sit: the tops of posts, and a roof or two.
static func perches() -> Array:
	var o := []; for q: Array in THINGS: if q[0] == "pile": o.append(Vector3(q[2].x, 1.68, q[2].z))
	return o + [Vector3(-3.5, 5.75, 5.1), Vector3(10.0, 5.06, 0.4), Vector3(22.6, 5.15, -2.5), Vector3(0.0, 9.9, 7.0), Vector3(40.0, 18.1, -50.0)]
