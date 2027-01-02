class_name Season
extends Node
## What time of year it is, and where. The seasons are yours: one comes when you ask for it at bedtime, in any order, as often as you like, and none of
## them ever ends by itself. In the morning the new one walks out from your door and across the hollow, and you can watch it go.
## Whoever wants to know something about snow asks here, and always about a place: cover(), snow(), matter(). The shaders do the same sums for themselves
## (shaders/season.gdshaderinc), so whoever changes one changes both.

enum {WINTER, SPRING, SUMMER, AUTUMN}
const NAMES := ["winter", "spring", "summer", "autumn"]
const READY := [WINTER, SPRING, SUMMER, AUTUMN]                   # the ones that can be asked for
const EVERYWHERE := 1.0e4                         # it has been all over the place
const FRONT := 7.0; const PATCH := 0.0185; const SIZE := 256; const WIDE := 176.0       # as in season.gdshaderinc
var now := WINTER; var was := WINTER; var reach := EVERYWHERE; var next := -1           # next: what has been asked for, and comes in the morning
var door := Vector2(1.0, 19.0); var place: Texture2D; var _map := PackedByteArray(); var meadow: Meadow; var _dressed := Vector2i(-1, -1); var _open := false; var heaps: Heaps; const DEEP := 0.30; var _t := 0.0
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

## How bare the earth is, and how much snow the first thaw leaves, at any place of the hollow.
func bare(x: float, z: float) -> float: return _here(x, z, 0)
func stays(x: float, z: float) -> float: return _here(x, z, 1)
## Grandfather Hill is white all year round, down to the snow line above the yard of the lift.
static func hill(x: float, z: float) -> float: return smoothstep(8.0, 20.0, -50.0 - z - 24.0 * (1.0 - smoothstep(14.0, 21.0, x)))
## And so is the run on Big Hill: a ribbon of snow from the sleds down to the green, whatever grows beside it. So nobody ever has to do without the sled.
static func run(x: float, z: float) -> float: var q := (x - 4.0) / 5.2; return maxf(0.0, 1.42 * exp(-q * q) - 0.07) * (1.0 - smoothstep(-12.5, -8.0, z)) * smoothstep(-66.0, -58.0, z)
static func white(s: int, stays: float, up: float) -> float: return 1.0 if s == WINTER else maxf(up, stays if s == SPRING else 0.0)
## Has the new season been here yet? 0 = still as it was, 1 = all new.
func come(x: float, z: float) -> float:
	if reach > 9000.0: return 1.0
	return clampf((reach - Vector2(x, z).distance_to(door) + (_grain(x, z, 0.021, 1) - 0.5) * 9.0) / FRONT, 0.0, 1.0)
## How much of this place lies under snow, 0 to 1.
func cover(x: float, z: float) -> float:
	if idle() and z < Places.FAR: return 1.0
	if z > Places.FAR: return 0.0      # by the sea it never lies
	var up := maxf(hill(x, z), run(x, z)); var stays := _here(x, z, 1); return lerpf(white(was, stays, up), white(now, stays, up), come(x, z))
## Is there snow right here, under somebody's boots?
func snow(x: float, z: float) -> bool:
	if idle() and z < Places.FAR: return true
	var c := cover(x, z); return c >= 1.0 or smoothstep(0.2, 0.8, _grain(x, z, PATCH, 0)) < c
## What somebody stands on: "snow", "ice", "grass" or "earth".
func matter(x: float, z: float) -> String:
	if z > Places.FAR: return G.places.away.underfoot(x, z) if G.places.away else "sand"
	if G.world.on_ice(x, z): return "ice"
	if G.world.on_water(x, z): return "water"
	return "snow" if snow(x, z) else ("earth" if _here(x, z, 0) > 0.55 else "grass")
## Whether the pond is hard enough to stand on. In winter and in the first thaw it is; after that you can paddle in it.
func frozen() -> bool: return not _open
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
	if now == SPRING and G.main.state == "play": _drip(dt)
	if not turning() or G.main.state != "play" or G.players.all(func(p: Player) -> bool: return House.here(p)): return
	if _t == 0.0: _sets_out()
	_t += dt; reach = -FRONT + 2.6 * _t + 0.42 * _t * _t; _edge(dt)
	if reach > 420.0: was = now; reach = EVERYWHERE
	_tell(); G.world.set_time(G.world.tod)
## The graphics card hears about it.
func _tell() -> void:
	if not idle() and _map.is_empty(): _draw()
	if not idle() and not _map.is_empty(): if meadow == null: meadow = Meadow.new(); add_child(meadow)
	if meadow and (_dressed.x != was or _dressed.y != now): _dressed = Vector2i(was, now); meadow.dress()
	if G.world and G.days: _pond(); _rake()
## The pond opens, or freezes over, as the season walks past it.
func _pond() -> void:
	var o: bool = at(-36.0, 2.0) >= SUMMER; if o == _open: return
	_open = o; G.world.wade = DEEP if o else 0.0; if G.fish: G.fish.ice(not o)
func _rake() -> void:
	var on: bool = now == AUTUMN and not turning(); if heaps == null and on: heaps = Heaps.new(); add_child(heaps)
	if heaps and heaps.visible != on or on and heaps.all.is_empty(): heaps.dress(on)
	Rays.put("g_season", Vector4(was, now, reach, 1.0)); Rays.put("g_turn", Vector4(door.x, 0.0, door.y, 0.0))

## The first step it takes out of the door is what the diary remembers, and what everybody talks about that day.
func _sets_out() -> void:
	G.days.log.came = NAMES[now]; G.sfx.ui("shimmer", -8.0, 0.8 if now == WINTER else 1.1)
	G.days.note({WINTER: "Winter came back this morning. It went out of our door and covered everything up again.", SPRING: "Spring went out of our door this morning, and all the way across the hollow.", SUMMER: "Summer went out of our door this morning. The pond is open.", AUTUMN: "Autumn went out of our door this morning and turned the trees one after the other."}.get(now, "A new season went out of our door this morning."))
## Along its edge there is a glitter and a stir in the air, where somebody can see it.
var _spark := 0.0
func _edge(dt: float) -> void:
	_spark -= dt; if _spark > 0.0 or reach < 0.0: return
	_spark = 0.03; var c := G.eyes().pick_random() as Camera3D; if c == null or not c.is_inside_tree(): return
	var to := Vector2(c.global_position.x, c.global_position.z) - door; var look := Vector2(-c.global_basis.z.x, -c.global_basis.z.z).normalized()
	for i in 3: # a spot on the ring, in front of whoever looks that way
		var a := (look if to.length() < reach else -to.normalized()).angle() + randf_range(-0.9, 0.9); var q := door + Vector2.from_angle(a) * (reach - randf() * FRONT * 0.6); if Vector2(c.global_position.x, c.global_position.z).distance_to(q) > 40.0 or House.has(q.x, q.y): continue
		var p := G.world.at(q.x, q.y, 0.1)
		if now == WINTER: G.fx.emit(Fx.POWDER, p, Vector3(0, randf_range(0.3, 0.9), 0), 1.1, randf_range(0.10, 0.26), 0.3, 0.8, 0.25, Color(1, 1, 1, 0.7))
		else: G.fx.emit(Fx.CLUMP, p, Fx.rnd(0.7) + Vector3.UP * randf_range(0.8, 2.0), randf_range(0.9, 1.5), randf_range(0.03, 0.055), 1.6, 1.4, 0.0, (Stuff.BITS[Stuff.LEAVES] if now == AUTUMN else [Color("ffb0c8") if now == SPRING else Color("ff6a4a"), Color("fff2f6"), Color("ffe07a"), Color("a6dc5c")]).pick_random())
		if i == 0: G.fx.emit(Fx.SPARK, p + Vector3.UP * 0.2, Vector3(0, 0.5, 0), 0.9, 0.10, 0.0, 0.5, 0.0, Color(1, 0.94, 0.72) if now != WINTER else Color(0.80, 0.90, 1.0))
## The eaves drip, near somebody who can see it.
var _drop := 0.0
func _drip(dt: float) -> void:
	_drop -= dt; if _drop > 0.0 or G.world.night > 0.95: return
	_drop = randf_range(0.05, 0.16); var b: Dictionary = G.world.boxes.pick_random(); var c := G.eyes().pick_random() as Camera3D; if c == null or not c.is_inside_tree(): return
	if b.hx < 1.2 or b.kind == "wall": return
	var q := World._box_world(b, Vector2(randf_range(-b.hx, b.hx), (b.hz + 0.42) * (1.0 if randf() < 0.5 else -1.0))); var p := G.world.at(q.x, q.y, 2.25)
	if c.global_position.distance_to(p) < 16.0 and come(p.x, p.z) > 0.5:
		G.fx.emit(Fx.CLUMP, p, Vector3.ZERO, 0.66, 0.035, 9.6, 0.0, 0.0, Color(0.70, 0.86, 1.0, 0.9)); if randf() < 0.4: G.sfx.play("drip%d" % (randi() % 3), G.world.at(p.x, p.z, 0.1), -15.0, randf_range(0.9, 1.15))

## Whoever runs over grass kicks up bits of that, not powder.
func kick(p: Vector3, v: Vector3, n: int) -> void:
	var on := matter(p.x, p.z); if on in ["stone", "plank"]: return
	if on == "water": G.fish.view.splash(Vector3(p.x, World.ICE_Y, p.z), 0.30); return
	var c: Array = {"earth": [Color("6b4a33")], "sand": [Color("e2cf9f"), Color("cdb682")]}.get(on, Stuff.BITS[Stuff.LEAVES] if at(p.x, p.z) == AUTUMN else [Color("7fae3c"), Color("a9c95a"), Color("5f8f34")])
	for i in mini(n, 4): G.fx.emit(Fx.CLUMP, p + Fx.rnd(0.06), v * 0.22 + Fx.rnd(0.6) + Vector3.UP * randf_range(0.6, 1.5), randf_range(0.3, 0.55), randf_range(0.02, 0.04), 8.0, 0.6, 0.0, c.pick_random())
## Loose snow races along the ground in the wind. Where there is none: a petal or a leaf, now and then. True: it is the snow's turn.
func gust(p: Vector3) -> bool:
	if p.z > Places.FAR: return false
	if idle() or G.world.air.wind > 1.0 and snow(p.x, p.z): return true
	if randf() < 0.3 * G.world.air.wind: G.fx.emit(Fx.CLUMP, p + Vector3.UP * randf_range(0.0, 0.6), Vector3(1.2 + G.world.air.wind * 1.4, randf_range(0.1, 0.8), 0.6), randf_range(1.0, 1.8), randf_range(0.028, 0.045), 0.35, 0.1, 0.0, [Color("ffb4ca"), Color("fff0f4")].pick_random() if at(p.x, p.z) == SPRING else ([Color("d8862c"), Color("b4501e"), Color("e0b23c")].pick_random() if at(p.x, p.z) == AUTUMN else Color("f4f0d8")))
	return false
## Steps on grass: a softer sound. [which, how much quieter, how much lower]. (`grass0` to `grass4` as soon as there are some.)
func tread(n: String, at_: Vector3) -> Array:
	var on := matter(at_.x, at_.z); var wet := on == "water" or at_.z < Places.FAR and _here(at_.x, at_.z, 0) > 0.86 and at(at_.x, at_.z) != SUMMER; var own := ("wet%d" if wet else (on + "%d" if on in ["sand", "stone", "plank"] else ("leaf%d" if at(at_.x, at_.z) == AUTUMN and at_.z < Places.FAR else "grass%d"))) % (randi() % 3); if G.sfx.bank.has(own): return [own, 0.0, 1.0]
	return [n, -5.0, 0.74] if not wet else [n, -2.0, 1.25]
## Somebody shakes a pine that has no snow on it: needles and cones in summer, and in autumn the gold of the larches.
func shower(t: Dictionary) -> bool:
	var s := at(t.pos.x, t.pos.z); if s < SUMMER or hill(t.pos.x, t.pos.z) > 0.5: return false
	var c: Array = [Color("4f8a4a"), Color("6fa552"), Color("8a5a36")] if s == SUMMER else [Color("f0b43a"), Color("e08a28"), Color("c8641e"), Color("6fa552")]
	for i in 40: var h: float = randf_range(0.8, 4.2) * t.s; var r: float = t.wide * (1.05 - h / (4.9 * t.s)); var a := randf() * TAU; G.fx.emit(Fx.CLUMP, t.pos + Vector3(cos(a) * r, h, sin(a) * r), Vector3(cos(a), 0, sin(a)) * randf_range(0.2, 0.9), randf_range(1.4, 2.6), randf_range(0.028, 0.06), 1.3, 1.4, 0.0, c.pick_random())
	return true
## Summer evenings are long: the clock takes its time between the afternoon and the stars.
func slow(tod: float) -> float: return 1.7 if now == SUMMER and tod > 0.24 and tod < 0.50 else 1.0
## What friends do instead of skating: paddle, or throw themselves into the leaves.
func pastime(x: Npc) -> void:
	x.act = "stroll"; x.act_t = randf_range(14.0, 24.0); var h: Dictionary = heaps.all.pick_random() if heaps and heaps.visible and not heaps.all.is_empty() and randf() < 0.55 else {}
	if not h.is_empty(): x.goal = h.p
	else: var a := randf_range(-0.5, 1.2); x.goal = Vector3(-36.0 + cos(a) * randf_range(7.0, 11.5), 0, 2.0 + sin(a) * randf_range(5.0, 8.5))
## One step through the pond. Whoever has gone a good way through it has paddled.
var _wet := {}
func paddle(k: Kid, quick: bool) -> void:
	var p := Vector3(k.position.x, World.ICE_Y, k.position.z); G.fish.view.ripple(p, 0.55 if quick else 0.42, 0.8); if quick: G.fish.view.splash(p, 0.34)
	G.sfx.play("step%d" % (randi() % 5), p, 0.0 if quick else -3.0); if k is Player: _wet[k] = int(_wet.get(k, 0)) + 1; if _wet[k] == 24: _wet[k] = 0; G.turn(k as Player, G.main.task.bind("paddle"))
## You only see your breath when it is cold. What a sweet does to it shows all year.
func breath(k: Kid) -> bool: return at(k.position.x, k.position.z) == WINTER or hill(k.position.x, k.position.z) > 0.5 or G.goods.breath_of(k) != Color.WHITE

# ---------------------------------------------------------------- light and colours
## The sky of each season, in the same rows as World.KEYS: hour, top, middle, low, light, its strength, what comes from everywhere, its strength, haze, night.
const KEYS := {
	SPRING: [[0.00, "4a9be6", "a4d8f4", "fff1cc", "ffe0b2", 0.84, "9cc4e2", 0.50, "e0ecdf", 0.0], [0.22, "58a2e6", "f2d6c6", "ffdba2", "ffc888", 0.82, "94b6dc", 0.50, "ecdcca", 0.05], [0.36, "4458a8", "c48eb0", "ffac7c", "ff9c70", 0.52, "7c8ed0", 0.52, "b898b0", 0.45], [0.44, "24346e", "66609e", "d2889c", "c896c0", 0.05, "6272bc", 0.52, "76749e", 0.8],
		[0.52, "0c1e48", "264482", "4e6aa0", "aac4ff", 0.36, "4c6ac0", 0.50, "365280", 1.0], [0.78, "0e224e", "2a4c8c", "5674a6", "aac4ff", 0.36, "4c6ac0", 0.50, "3a5888", 1.0], [0.86, "3e5e9e", "b6a6bc", "ffc6a2", "ffd0a4", 0.05, "7c94cc", 0.52, "b4a8b8", 0.55], [0.94, "56a0e6", "cee2ee", "ffeecc", "ffe6ba", 0.76, "9ac2e2", 0.52, "e2e8de", 0.05], [1.00, "4a9be6", "a4d8f4", "fff1cc", "ffe0b2", 0.84, "9cc4e2", 0.50, "e0ecdf", 0.0]],
	SUMMER: [[0.00, "3c8fe2", "8fd0f4", "fdf4d0", "ffeabc", 0.88, "a2c8e2", 0.52, "d8ecdc", 0.0], [0.22, "4a98e4", "d6dcd8", "ffe4a8", "ffd28e", 0.86, "98bcdc", 0.52, "ecdcc0", 0.05], [0.36, "465cae", "cc90aa", "ffb07c", "ffa070", 0.54, "8092d0", 0.52, "be9aae", 0.45], [0.44, "263872", "6c64a0", "d68c98", "c898be", 0.05, "6676be", 0.52, "7a78a0", 0.8],
		[0.52, "0e224c", "2a4a86", "526ea4", "aec8ff", 0.38, "5070c4", 0.50, "385684", 1.0], [0.78, "102650", "2e5090", "5a78aa", "aec8ff", 0.38, "5070c4", 0.50, "3c5c8c", 1.0], [0.86, "4062a2", "bcacba", "ffcca4", "ffd4a8", 0.05, "8098cc", 0.52, "b8aeb8", 0.55], [0.94, "489ae4", "bee2f0", "fff2d0", "ffecc2", 0.80, "a0c8e2", 0.52, "dceadc", 0.05], [1.00, "3c8fe2", "8fd0f4", "fdf4d0", "ffeabc", 0.88, "a2c8e2", 0.52, "d8ecdc", 0.0]],
	AUTUMN: [[0.00, "4f8fd2", "c2d2e2", "ffe0a8", "ffc988", 0.82, "a4aed6", 0.50, "e8dcc8", 0.0], [0.22, "5f8ed6", "f0c8b0", "ffc07a", "ffae62", 0.80, "9a9ed0", 0.50, "e8c4a6", 0.05], [0.36, "40489a", "b87898", "ff9058", "ff8450", 0.52, "7c7ec4", 0.52, "b08898", 0.45], [0.44, "242c64", "5e5490", "cc7880", "c08ab0", 0.05, "626cb4", 0.52, "706690", 0.8],
		[0.52, "0c1a46", "263a7c", "4c5c9a", "a6bcfa", 0.36, "4a60ba", 0.50, "34467a", 1.0], [0.78, "0e1c4c", "284088", "5468a0", "a6bcfa", 0.36, "4a60ba", 0.50, "384c84", 1.0], [0.86, "3e5694", "b096b0", "f6b690", "ffc090", 0.05, "7a88c4", 0.52, "b09cae", 0.55], [0.94, "5694d6", "d6d8de", "ffdcac", "ffd498", 0.74, "a0b0d6", 0.52, "e6dcce", 0.05], [1.00, "4f8fd2", "c2d2e2", "ffe0a8", "ffc988", 0.82, "a4aed6", 0.50, "e8dcc8", 0.0]]}
const HIGHER := [0.0, 15.0, 27.0, 4.0]            # by so many degrees the sun climbs higher at noon than it does in winter
## How far the whole sky has turned with the season on its way out there: nobody can have half a sky.
func sky_turn() -> float: return smoothstep(0.0, 70.0, reach) if turning() else 1.0
func higher() -> float: return lerpf(HIGHER[was], HIGHER[now], sky_turn())
static func _key(s: int, c: Color, row: int, k: float, i: int) -> Color:
	if s == WINTER: return c
	var t: Array = KEYS.get(s, KEYS[SPRING]); return Color(t[row][i] as String).lerp(Color(t[row + 1][i] as String), k)
## Column i of the sky, `k` of the way from that row to the next one; `c` is what it is in winter.
func tone(c: Color, row: int, k: float, i: int) -> Color:
	if idle(): return c
	return _key(was, c, row, k, i).lerp(_key(now, c, row, k, i), sky_turn())

## The colours of the light grid once more for every season: what was baked white becomes what lies under it. Nothing new has to be baked for that.
static func rows(one: Image) -> Image:
	var o := Image.create(256, 4, false, Image.FORMAT_RGBAF); var turf := [Color.WHITE, Color(0.190, 0.300, 0.072), Color(0.125, 0.285, 0.056), Color(0.330, 0.255, 0.075)]; var pine := Color(0.105, 0.225, 0.120)
	for i in 256:
		var c := one.get_pixel(i, 0); o.set_pixel(i, 0, c)
		for s in range(1, 4):
			var d := c; var pale := clampf((c.g - 0.26) / 0.55, 0.0, 1.0)
			if i == 1: d = turf[s]
			elif i > 2 and c.a < 0.2 and c.b >= c.g * 0.97 and c.g >= c.r * 0.97 and pale > 0.0: d = c.lerp(pine if c.g < 0.74 else turf[s], minf(1.0, 0.45 + pale)); d.a = c.a      # boughs with snow on them, all in one colour
			o.set_pixel(i, s, d)
	return o

## What the things of the village are wrapped in: as in winter while there is snow, and after that whatever was under it.
## [how: see `thaws` in soft.gdshaderinc, the colour under the snow, what that is made of, a chimney: x, z, half as wide, from how high up; below that height it is a window box]
const COATS := {"cabin0": [1, "ffffff", 4, Vector4(1.5, -0.7, 0.55, 5.1), 1.9], "cabin1": [1, "ffffff", 4, Vector4(1.7, -0.7, 0.55, 5.1), 1.9], "cabin2": [1, "ffffff", 4, Vector4(1.45, -0.7, 0.55, 5.1), 1.9], "cabin3": [1, "ffffff", 4, Vector4(1.4, -0.7, 0.55, 5.1), 1.9],
	"hut": [1], "liftfoot": [1], "stable": [3], "shop_flowers": [1, "ffffff", 4, Vector4(0, 0, -1, 99), 9.0], "shop_books": [2, "8a4f3a", 10], "lamp": [2, "3c4256", 8], "rail_shed": [1], "rail_bed": [1], "rail_mouth": [1], "rail_engine": [2, "3a3c46", 8], "rail_tender": [2, "2c2a30", 4], "rail_car": [2, "7a3f38", 10], "rail_car2": [2, "7a3f38", 10], "mailbox": [2, "d9534a", 9], "banners": [0], "shop": [1, "ffffff", 4, Vector4(-1.2, -0.7, 0.42, 4.36), -9.0]}
var _coats := {}
func coat(key: String) -> Material:
	if key.begins_with("home_"): return G.soft_mat      # indoors there is none
	var k := key if COATS.has(key) else ("shop" if key.begins_with("shop_") else ""); if _coats.has(k): return _coats[k]
	var q: Array = COATS.get(k, [2, "7a5138", 1]); if q[0] == 0: _coats[k] = G.soft_mat; return G.soft_mat
	var m: ShaderMaterial = G.soft_mat.duplicate(); m.set_shader_parameter("thaws", q[0]); _coats[k] = m
	if q.size() > 1: m.set_shader_parameter("under", Color(q[1] as String)); m.set_shader_parameter("under_is", q[2])
	if q.size() > 3: m.set_shader_parameter("pot", q[3]); m.set_shader_parameter("sill", q[4])
	return m

## The boughs in front of the lens: their snow goes wherever yours does.
func bough() -> Material: var m := G.soft(0.3); m.set_shader_parameter("thaws", 2); m.set_shader_parameter("under", Color("3d6b3f")); m.set_shader_parameter("under_is", 13); return m

## Leaves to jump into: the same mould as a snowball, and the same magic.
func heap_mat() -> Material: var m: ShaderMaterial = G.soft_mat.duplicate(); m.set_shader_parameter("thaws", 4); return m

func dump() -> String: return NAMES[now]
## While it is still on its way (or waits at the door, because you went to bed and stopped for the day): where it comes from. So nobody misses it.
func dump_was() -> String: return NAMES[was] if turning() else ""
## A save from before there were seasons does not say: winter, as it was.
func restore(s: String, from := "") -> void:
	set_(maxi(0, NAMES.find(s))); if from != "" and NAMES.has(from) and NAMES.find(from) != now: next = now; now = NAMES.find(from); was = now; turn()

# ---------------------------------------------------------------- the lie of the land
## The ways people take all winter. They are trodden into the snow (Main._paths), and when it goes, they are the first to be bare.
const WAYS := [[Vector2(3, 3), Vector2(9, 1), Vector2(19, 0)], [Vector2(-3, 1), Vector2(-12, 2), Vector2(-20.5, 2)], [Vector2(0.5, 3.5), Vector2(0.8, 9), Vector2(1.2, 14.4)], [Vector2(-3, -2), Vector2(-5.6, -4)], [Vector2(1, -4), Vector2(3, -11), Vector2(5, -15)],
	[Vector2(-4, 2.5), Vector2(-11, 7), Vector2(-14.0, 8.2)], [Vector2(4, 3.5), Vector2(12, 9.6), Vector2(14.4, 11.4)], [Vector2(-7, -8), Vector2(-13.5, -11.5)], [Vector2(4.2, 8.0), Vector2(7.0, 15.5), Vector2(7.4, 22.5), Vector2(13.0, 30.5), Vector2(20.0, 36.0), Vector2(27.0, 35.0), Vector2(34.0, 34.2), Vector2(39.0, 37.4), Vector2(47.0, 36.0)], [Vector2(13, -2.5), Vector2(25, -17), Vector2(34, -36), Vector2(37, -44)], [Vector2(0.9, 23), Vector2(0, 31), Vector2(1.5, 41)]]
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
		c[k + 1] = lerpf(0.31 + 0.10 * a + 0.20 * smoothstep(3.0, 11.0, h) + 0.66 * smoothstep(53.0, 82.0, r), 0.56, field) - 0.16 * lane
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
	_dab(0, 0, 6.0, 0, -0.7, 0, 0); _dab(Friends.SKY_SPOT.x, Friends.SKY_SPOT.y, 3.4, 0, 1.0, 0, 0)      # (and where Otis lies down in the snow, there is some)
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
