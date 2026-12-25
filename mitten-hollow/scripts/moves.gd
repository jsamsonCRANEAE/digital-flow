class_name Moves
extends RefCounted
## Key-framed motion. Every clip is animated in Blender (see blender/), sampled 60 times a second into baked/moves.json,
## and mixed here: a pose is a plain list of numbers, and layers are blended on top of each other in order.

# where each channel sits in a kid's pose
enum { Y, X, Z, BX, BY, BZ, SQ, HX, HY, HZ, HYO, AL, ALY, ALZ, ALS, AR, ARY, ARZ, ARS, LL, LLY, LLZ, LR, LRY, LRZ, KID }
const BODY := Vector2i(0, 7); const HEAD := Vector2i(7, 11); const ARM_L := Vector2i(11, 15); const ARM_R := Vector2i(15, 19); const ARMS := Vector2i(11, 19); const LEGS := Vector2i(19, 25)
const KID_ORDER := ["y", "x", "z", "bx", "by", "bz", "sq", "hx", "hy", "hz", "hyo", "al", "aly", "alz", "als", "ar", "ary", "arz", "ars", "ll", "lly", "llz", "lr", "lry", "lrz"]
# and in Biscuit's
enum { DY, DBX, DBY, DBZ, DSQ, DHX, DHY, DHZ, DHYO, FL, FLY, FR, FRY, BL, BLY, BR, BRY, TX, TZ, EL, ER, DOG }
## The cat has the same bones as Biscuit, and more tail: TC and TS bend it up and sideways, BK shuts the eyes.
enum { TC = DOG, TS, BK, CAT }
## And the unicorn has a neck: NX nods, NY turns, NZ leans, NB shuts the eyes.
enum { NX = DOG, NY, NZ, NB, UNI }
const DOG_ORDER := ["y", "bx", "by", "bz", "sq", "hx", "hy", "hz", "hyo", "fl", "fly", "fr", "fry", "bl", "bly", "br", "bry", "tx", "tz", "el", "er"]

class Clip:
	var name := ""; var n := 0; var w := 0; var d := PackedFloat32Array(); var loop := false; var secs := 1.0; var metres := 1.0
	## One channel at u (0..1 through the clip).
	func at(u: float, ch: int) -> float:
		var f := fposmod(u, 1.0) * n if loop else clampf(u, 0.0, 1.0) * (n - 1); var i := mini(int(f), n - 1); var j := (i + 1) % n if loop else mini(i + 1, n - 1)
		return lerpf(d[i * w + ch], d[j * w + ch], f - i)

class Pose:
	var v := PackedFloat32Array()
	func _init(w: int) -> void: v.resize(w)
	## Moves the channels in `part` towards the clip at u, by k (0 = leave alone, 1 = take it over).
	func mix(c: Clip, u: float, k := 1.0, part := Vector2i(0, 99)) -> void:
		if k <= 0.001: return
		var f := fposmod(u, 1.0) * c.n if c.loop else clampf(u, 0.0, 1.0) * (c.n - 1); var i := mini(int(f), c.n - 1); var j := (i + 1) % c.n if c.loop else mini(i + 1, c.n - 1)
		f -= i; i *= c.w; j *= c.w
		var d := c.d
		for ch in range(part.x, mini(part.y, c.w)): var a := d[i + ch]; v[ch] = lerpf(v[ch], a + (d[j + ch] - a) * f, k)

static var kid := {}; static var dog := {}; static var cat := {}; static var uni := {}

static func read(path := "res://baked/moves.json") -> bool:
	var o: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not o is Dictionary: push_error("no motion data"); return false
	kid = _set_of(o.kid, KID_ORDER); dog = _set_of(o.dog, DOG_ORDER); cat = _set_of(o.cat, DOG_ORDER + ["tc", "ts", "bk"]); uni = _set_of(o.uni, DOG_ORDER + ["nx", "ny", "nz", "bk"]); return true

static func _set_of(o: Dictionary, order: Array) -> Dictionary:
	var out := {}; var from: Array = o.channels; var ix := []
	for q: String in order: ix.append(from.find(q))
	for name: String in o.clips:
		var s: Dictionary = o.clips[name]; var c := Clip.new(); c.name = name; c.w = order.size(); c.n = s.data.size(); c.loop = s.loop; c.secs = s.get("len", 1.0); c.metres = s.get("metres", 1.0); c.d.resize(c.n * c.w)
		for i in c.n: var row: Array = s.data[i]; for j in c.w: if ix[j] >= 0: c.d[i * c.w + j] = row[ix[j]]
		out[name] = c
	return out
