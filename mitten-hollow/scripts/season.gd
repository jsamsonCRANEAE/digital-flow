class_name Season
extends Node
## What time of year it is, and where. The seasons are yours: one comes when you ask for it at bedtime, in any order, as often as you like, and none of
## them ever ends by itself. In the morning the new one walks out from your door and across the hollow, and you can watch it go.
## Whoever wants to know something about snow asks here, and always about a place: cover(), snow(), matter(). The shaders do the same sums for themselves
## (shaders/season.gdshaderinc), so whoever changes one changes both.

enum {WINTER, SPRING, SUMMER, AUTUMN}
const NAMES := ["winter", "spring", "summer", "autumn"]
const READY := [WINTER, SPRING]                   # the ones that can be asked for
const EVERYWHERE := 1.0e4                         # it has been all over the place
const FRONT := 7.0; const PATCH := 0.0185; const SIZE := 256; const WIDE := 176.0       # as in season.gdshaderinc
var now := WINTER; var was := WINTER; var reach := EVERYWHERE; var next := -1           # next: what has been asked for, and comes in the morning
var door := Vector2(1.0, 19.0); var place: Texture2D; var _map := PackedByteArray(); var _t := 0.0
static var _noise := PackedByteArray()            # the picture that both the shaders and we look things up in

## The same noise the shaders have, as plain numbers: three bytes a dot, 256 x 256.
static func read(im: Image) -> void: var q: Image = im.duplicate(); q.clear_mipmaps(); _noise = q.get_data()
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE; _tell()

# ---------------------------------------------------------------- where is what
func idle() -> bool: return was == WINTER and now == WINTER
static func _dot(a: PackedByteArray, size: int, deep: int, x: int, y: int, c: int) -> float: return a[(y * size + x) * deep + c] / 255.0
## A picture looked up the way a graphics card does it: between four dots.
static func _look(a: PackedByteArray, size: int, deep: int, u: float, v: float, c: int, round_: bool) -> float:
	var x := u * size - 0.5; var y := v * size - 0.5; var i := floori(x); var j := floori(y); x -= i; y -= j; var i2 := i + 1; var j2 := j + 1
	if round_: i = posmod(i, size); j = posmod(j, size); i2 = posmod(i2, size); j2 = posmod(j2, size)
	else: i = clampi(i, 0, size - 1); j = clampi(j, 0, size - 1); i2 = clampi(i2, 0, size - 1); j2 = clampi(j2, 0, size - 1)
	return lerpf(lerpf(_dot(a, size, deep, i, j, c), _dot(a, size, deep, i2, j, c), x), lerpf(_dot(a, size, deep, i, j2, c), _dot(a, size, deep, i2, j2, c), x), y)
static func _grain(x: float, z: float, k: float, c: int) -> float: return _look(_noise, 256, 3, x * k, z * k, c, true) if not _noise.is_empty() else 0.5
func _here(x: float, z: float, c: int) -> float: return _look(_map, SIZE, 4, (x + 88.0) / WIDE, (z + 88.0) / WIDE, c, false) if not _map.is_empty() else 0.0

## Grandfather Hill is white all year round, down to the snow line above the yard of the lift.
static func hill(x: float, z: float) -> float: return smoothstep(8.0, 20.0, -50.0 - z - 24.0 * (1.0 - smoothstep(16.0, 24.0, x)))
static func white(s: int, stays: float, up: float) -> float: return 1.0 if s == WINTER else maxf(up, stays if s == SPRING else 0.0)
## Has the new season been here yet? 0 = still as it was, 1 = all new.
func come(x: float, z: float) -> float:
	if reach > 9000.0: return 1.0
	return clampf((reach - Vector2(x, z).distance_to(door) + (_grain(x, z, 0.021, 1) - 0.5) * 9.0) / FRONT, 0.0, 1.0)
## How much of this place lies under snow, 0 to 1.
func cover(x: float, z: float) -> float:
	if idle(): return 1.0
	var up := hill(x, z); var stays := _here(x, z, 1); return lerpf(white(was, stays, up), white(now, stays, up), come(x, z))
## Is there snow right here, under somebody's boots?
func snow(x: float, z: float) -> bool: return idle() or smoothstep(0.2, 0.8, _grain(x, z, PATCH, 0)) < cover(x, z)
## What somebody stands on: "snow", "ice", "grass" or "earth".
func matter(x: float, z: float) -> String:
	if G.world.on_ice(x, z): return "ice"
	return "snow" if snow(x, z) else ("earth" if _here(x, z, 0) > 0.55 else "grass")
## Whether the pond is hard enough to stand on. In every season so far: the thaw does not get that far down.
func frozen() -> bool: return true
## What season it is at a place, while the new one is still on its way.
func at(x: float, z: float) -> int: return now if come(x, z) > 0.5 else was

# ---------------------------------------------------------------- the turn
## From one season straight to another: for a loaded save, and for the tests.
func set_(s: int) -> void: now = clampi(s, 0, 3); was = now; reach = EVERYWHERE; next = -1; _tell()
## Night. Whatever was asked for comes in the morning: it waits at the door until somebody steps out.
func turn() -> void:
	if next >= 0 and next != now: was = now; now = next; reach = -FRONT; _t = 0.0; var d := G.days.step_out(); door = Vector2(d.x, d.z)
	elif reach < EVERYWHERE: was = now; reach = EVERYWHERE
	next = -1; _tell()
func turning() -> bool: return reach < EVERYWHERE
func _process(dt: float) -> void:
	if not turning() or G.main.state != "play" or G.players.all(func(p: Player) -> bool: return House.here(p)): return
	_t += dt; reach = -FRONT + 2.6 * _t + 0.42 * _t * _t
	if reach > 420.0: was = now; reach = EVERYWHERE
	_tell(); G.world.set_time(G.world.tod)
## The graphics card hears about it.
func _tell() -> void:
	if not idle() and _map.is_empty(): _draw()
	Rays.put("g_season", Vector4(was, now, reach, 1.0)); Rays.put("g_turn", Vector4(door.x, 0.0, door.y, 0.0))

func dump() -> String: return NAMES[now]
## A save from before there were seasons does not say: winter, as it was.
func restore(s: String) -> void: set_(maxi(0, NAMES.find(s)))

# ---------------------------------------------------------------- the lie of the land
## The ways people take all winter. They are trodden into the snow (Main._paths), and when it goes, they are the first to be bare.
const WAYS := [[Vector2(3, 3), Vector2(9, 1), Vector2(19, 0)], [Vector2(-3, 1), Vector2(-12, 2), Vector2(-20.5, 2)], [Vector2(0.5, 3.5), Vector2(0.8, 9), Vector2(1.2, 14.4)], [Vector2(-3, -2), Vector2(-5.6, -4)], [Vector2(1, -4), Vector2(3, -11), Vector2(5, -15)],
	[Vector2(-4, 2.5), Vector2(-11, 7), Vector2(-14.0, 8.2)], [Vector2(4, 3.5), Vector2(12, 9.6), Vector2(14.4, 11.4)], [Vector2(-7, -8), Vector2(-13.5, -11.5)], [Vector2(4.2, 8.0), Vector2(7.0, 15.5), Vector2(7.4, 22.5), Vector2(13.0, 30.5), Vector2(20.0, 36.0)], [Vector2(13, -2.5), Vector2(25, -17), Vector2(34, -36), Vector2(37, -44)], [Vector2(0.9, 23), Vector2(0, 31), Vector2(1.5, 41)]]
const PUDDLES := [[Vector2(10.4, 2.6), 1.15], [Vector2(-9.4, 1.0), 0.95], [Vector2(1.9, 10.2), 1.0], [Vector2(6.3, 14.2), 0.85], [Vector2(3.6, -8.6), 0.9], [Vector2(22.0, -12.6), 1.3], [Vector2(-16.8, 3.2), 1.2], [Vector2(8.6, 25.2), 1.0], [Vector2(0.6, 33.5), 1.1], [Vector2(-10.6, -9.2), 0.85], [Vector2(31.2, -28.0), 1.2]]
var _f := PackedFloat32Array()

## A picture of the hollow from above, drawn once, the first time a season needs it. Red: bare earth (and from 0.86 a puddle). Green: how much snow the
## first thaw leaves. Blue: flowers. And how tall the grass stands.
func _draw() -> void:
	var w := G.world; if w == null: return
	var n := FastNoiseLite.new(); n.seed = 23; n.frequency = 0.045; n.fractal_octaves = 2; var c := PackedFloat32Array(); c.resize(64 * 64 * 4)
	for j in 64: for i in 64: # the broad strokes, a dot every 2.75 m
		var x := -88.0 + (i + 0.5) * 2.75; var z := -88.0 + (j + 0.5) * 2.75; var k := (j * 64 + i) * 4; var r := Vector2(x - World.HOME.x, z - World.HOME.y).length(); var h := w.height(x, z); var a := n.get_noise_2d(x, z); var b := n.get_noise_2d(x + 300.0, z)
		var field := 1.0 - smoothstep(0.0, 4.0, maxf(absf(x - World.ARENA.x) - 15.0, absf(z - World.ARENA.y) - 11.5)); var pond := Vector2((x + 36.0) / 14.0, (z - 2.0) / 10.5).length(); var lane := 1.0 - smoothstep(0.0, 5.0, Lane.off(x, z))
		c[k] = 0.0
		c[k + 1] = lerpf(0.31 + 0.10 * a + 0.20 * smoothstep(3.0, 11.0, h) + 0.66 * smoothstep(53.0, 82.0, r), 0.56, field) + 1.1 * exp(-pow((x - 4.0) / 5.2, 2.0)) * smoothstep(-11.0, -19.0, z) * smoothstep(-64.0, -57.0, z) - 0.16 * lane
		c[k + 2] = clampf(0.14 + 0.85 * b, 0.0, 0.62) * (1.0 - field) * (1.0 - 0.6 * smoothstep(44.0, 62.0, r))
		c[k + 3] = clampf(0.34 + 0.5 * a + 0.55 * (1.0 - smoothstep(1.0, 1.45, pond)) + 0.25 * smoothstep(30.0, 50.0, r), 0.0, 1.0) * (1.0 - 0.8 * field) * (1.0 - 0.5 * lane)
	var im := Image.create_from_data(64, 64, false, Image.FORMAT_RGBAF, c.to_byte_array()); im.resize(SIZE, SIZE, Image.INTERPOLATE_CUBIC); _f = im.get_data().to_float32_array()
	for t: Dictionary in w.trees: # round a trunk it thaws first, and on the side away from the sun last; needles lie there instead of grass
		var p: Vector3 = t.pos; var s: float = t.s; _dab(p.x, p.z + 1.5 * s, 1.9 * s, 0, 0.34, 0, 0); _dab(p.x, p.z, 1.3 * s, 0.34, -0.30, -0.4, -0.3)
	for b: Dictionary in w.boxes: # houses: the last of it lies in their shade, and flowers come up along the warm wall
		if b.hx < 1.2 or b.kind == "wall": continue
		for q in 7:
			var u := lerpf(-1.0, 1.0, q / 6.0); var off: float = absf(b.hx * b.s) + absf(b.hz * b.c); var wide: float = absf(b.hx * b.c) + absf(b.hz * b.s)
			_dab(b.x + u * wide, b.z + off + 1.3, 2.0, 0, 0.30, 0, 0); _dab(b.x + u * wide, b.z - off - 0.9, 1.7, 0, -0.30, 0.22, 0.1)
	for l: Array in WAYS:
		for i in l.size() - 1:
			var a: Vector2 = l[i]; var b: Vector2 = l[i + 1]; var steps := int(a.distance_to(b) / 0.35) + 1
			for q in steps: var p := a.lerp(b, float(q) / steps); p += Vector2(sin(p.x * 0.5 + p.y * 0.3) * 0.5, cos(p.x * 0.4) * 0.5); _dab(p.x, p.y, 1.25, 0.24, -0.17, -0.2, -0.16)
	for i in 30: var a := i * TAU / 30.0; _dab(cos(a) * 2.3, sin(a) * 2.3, 1.6, 0.30, -0.25, -0.3, -0.3)      # round the fire
	_dab(0, 0, 6.0, 0, -0.7, 0, 0)
	for h: Vector3 in [G.days.door() if G.days else Vector3(1, 0, 14.6)]: _dab(h.x, h.z, 2.0, 0.5, -0.4, 0, -0.2)
	for q: Array in PUDDLES: _dab(q[0].x, q[0].y, q[1] * 1.5, 1.1, -0.5, -1.0, -0.6)
	im = Image.create_from_data(SIZE, SIZE, false, Image.FORMAT_RGBAF, _f.to_byte_array()); im.convert(Image.FORMAT_RGBA8); _map = im.get_data(); _f = PackedFloat32Array()
	place = ImageTexture.create_from_image(im); Rays.put("g_place", place)
## A soft spot: so much more earth, snow, flowers, tall grass in the middle of it. Earth never gets more than it should be, or every crossing would be a puddle.
func _dab(x: float, z: float, r: float, earth: float, stays: float, flowers: float, tall: float) -> void:
	var u := (x + 88.0) / WIDE * SIZE - 0.5; var v := (z + 88.0) / WIDE * SIZE - 0.5; var q := r / WIDE * SIZE
	for j in range(maxi(0, ceili(v - q)), mini(SIZE, floori(v + q) + 1)):
		for i in range(maxi(0, ceili(u - q)), mini(SIZE, floori(u + q) + 1)):
			var k := 1.0 - Vector2(i - u, j - v).length() / q; if k <= 0.0: continue
			k = minf(1.0, k * 1.6); var o := (j * SIZE + i) * 4; _f[o] = minf(_f[o] + earth * k, maxf(_f[o], 0.80 if earth < 1.0 else 1.0)); _f[o + 1] += stays * k; _f[o + 2] = maxf(0.0, _f[o + 2] + flowers * k); _f[o + 3] = maxf(0.0, _f[o + 3] + tall * k)
