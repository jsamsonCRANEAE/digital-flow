class_name Shoreline
extends RefCounted
## What ties the harbour town to everything that was made for it: the sea, who lives in it, where you can fish, and where the train stops. The town itself
## (harbour.gd) only knows its own stones. Place calls all of this by way of Harbour. Everything is measured from the middle of the town; still water is at 0.

const SEATS := {"quay": "the quay", "mole": "the mole", "pier": "the pier", "rock": "the rocks by the lighthouse"}
const DEEP := {"quay": 3.0, "mole": 4.5, "pier": 3.5, "rock": 4.5}      # for the line: how far down the bottom is
const REACH := {"quay": [2.2, 9.0], "mole": [2.4, 13.0], "pier": [2.0, 10.0], "rock": [5.0, 15.0]}      # a short throw and a long one

## The bottom of the sea. Under the pier there is water, although you walk above it.
static func bed(x: float, z: float) -> float:
	if Harbour.PIER.grow(0.3).has_point(Vector2(x, z)) or maxf(absf(x), absf(z)) > Harbour.HALF - 0.5:
		if Harbour.nz == null: Harbour.nz = Harbour._noise()
		return Harbour.nature(x, z).x
	return Harbour.top(x, z) - 0.03 if Harbour.SLIP.has_point(Vector2(x, z)) else Harbour.ground(x, z)      # on the ramp the water meets the steps, not the slope you walk on

## The wheels stand on the rails (their tops are 13 cm above the sleepers, and 16 cm above the middle of a Station), the doors lie between two posts of the canopy,
## and the nose stops two metres short of the buffers.
static func stop() -> Array:
	var s: Array = Harbour.spots().arrival; return [s[0], s[1], Transform3D(Basis(), Vector3(4.25, Harbour.TRACK[0].y - 0.03, Harbour.TRACK[0].z)), "THE HARBOUR", {"bare": true, "end": true}]

static func begin(pl: Place) -> void:
	var s := Sea.make(pl.O, bed, {"rect": Rect2(-80, -90, 160, 130), "calm": [[Rect2(-24, -42, 54, 42), 0.22, 14.0], [Rect2(-64, -18, 40, 22), 0.55, 10.0]], "hard": [Harbour.SLIP.grow(2.0)], "lamps": Harbour.lamps()}); pl.add_child(s); pl.things.sea = s
	var l := SeaLife.make(pl.O, animals(), pl.dyn); pl.add_child(l); pl.things.life = l
	for q: Dictionary in waters(pl.O): G.fish.add(q)
static func bye(_pl: Place) -> void: for k: String in SEATS: G.fish.drop("harbour_" + k)

## Everywhere you can throw a line in. The float lands in front of whoever throws.
static func waters(o: Vector3) -> Array:
	var all := []; var at := Harbour.spots()
	for k: String in SEATS:
		var l := []; var i := 0
		while at.has("fish %s %d" % [k, i]):
			var a: Array = at["fish %s %d" % [k, i]]; var far := Basis(Vector3.UP, a[1]) * Vector3(0, 0, -(REACH[k][0] + REACH[k][1]) * 0.5); var p: Vector3 = a[0]; l.append({"at": o + p, "yaw": a[1], "hole": o + Vector3(p.x + far.x, 0.0, p.z + far.z)}); i += 1
		all.append({"id": "harbour_" + k, "name": SEATS[k], "live": ["sea"], "water": l[0].hole, "room": (REACH[k][1] - REACH[k][0]) * 0.5 + 1.0, "near": REACH[k][0], "far": REACH[k][1], "deep": DEEP[k], "rod": 1.25, "seats": l})
	return all

static func animals() -> Dictionary:
	var sea := func(x: float, z: float) -> Vector3: return Vector3(x, 0, z)
	return {
		"seals": [{"at": sea.call(-13.8, 0.9), "yaw": 0.7, "sea": sea.call(-13.2, -10.6), "tone": 0}, {"at": sea.call(-11.3, 1.6), "yaw": -0.6, "sea": sea.call(-11.6, -11.0), "tone": 1}, {"at": sea.call(-12.4, -0.9), "yaw": 1.3, "sea": sea.call(-12.4, -10.2), "tone": 2}],
		"otters": [{"at": sea.call(-3.0, -24.5), "wide": 1.8}, {"at": sea.call(-34.0, -24.0), "wide": 1.8}],
		"puffins": {"n": 4, "perch": [[33.2, -49.5, 1.2], [34.4, -54.2, 0.6], [37.6, -57.0, 0.2], [43.2, -57.4, -0.3], [46.6, -54.4, -0.9], [47.4, -50.2, -1.5], [45.9, -45.4, -2.2], [34.8, -45.9, 2.2]].map(func(q: Array) -> Array: return [Harbour.at(q[0], q[1]), q[2]])},
		"gulls": {"n": 5, "perch": Harbour.perches().map(func(p: Vector3) -> Array: return [p, 0.0])},
		"crabs": [{"at": sea.call(-44.5, -6.4), "tone": 0}, {"at": sea.call(-50.6, -7.4), "tone": 1}, {"at": sea.call(-34.0, -5.4), "tone": 2}, {"at": sea.call(-55.6, -8.2), "tone": 0, "wide": 1.6}],
		"dolphins": {"n": 3, "from": sea.call(-62.0, -54.0), "to": sea.call(66.0, -76.0)}, "whale": {"from": sea.call(-40.0, -170.0), "to": sea.call(60.0, -185.0)}}

static func offer(pl: Place, p: Player) -> Array:
	var l: SeaLife = pl.things.get("life"); if l == null: return []
	var near := l.offer(p); if not near.is_empty(): return near
	var fish: Array = G.fish.offer(p); return fish if not fish.is_empty() else l.offer(p, true)
