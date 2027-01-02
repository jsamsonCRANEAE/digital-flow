class_name SeaLife
extends Node3D
## Who lives by the sea: seals, otters, puffins, gulls, crabs, dolphins, and far out a whale. The place says where (see make); this sees to it that
## nobody does anything while nobody can see it, tells everybody what you just did, and knows what can be told about them that is true.

## `spots`, all measured from the middle of the place:
##   seals     [{at, yaw, sea, wide, tone}, ...]      where each lies, where it slides in (seal.gd)
##   otters    [{at, wide}, ...]                      a pair at each (otter.gd)
##   puffins   {perch: [[where, which way], ...], n}  more perches than birds (shorebird.gd)
##   gulls     the same: the tops of posts, roofs, lamps
##   crabs     [{at, wide, tone}, ...]                (crab.gd)
##   dolphins  {n, from, to}                          how many, and a line across the bay for when there is no boat (dolphin.gd)
##   whale     {from, to}                             far out (whale.gd)
const HALF := 20.0
static var me: SeaLife; var _n := 0
static var known := {}           # kind -> how many true things somebody has been told about it; for the save
var O := Vector3.ZERO; var all: Array[Animal] = []; var whale: Whale; var pod: Array[Dolphin] = []; var ready_ok := false; var busy := 0      # busy: how many of them did something in the last step
var solid: Array = []; var _cols := {}      # seal -> what you bump into
var _did := {}; var _boat := Callable(); var _pass := {}; var _next_pass := 70.0; var _next_whale := 45.0; var _bay := {}; var _told := {}; var _had := {}

## `solid`: the place's list of things that move and that nobody can walk through (Place.dyn). Seals that lie about are written into it.
static func make(at: Vector3, spots: Dictionary, solid_ := []) -> SeaLife:
	var l := SeaLife.new(); l.name = "SeaLife"; l.O = at; l.top_level = true; l.solid = solid_; Animal.handed_out(); MK.soon(l._settle.bind(spots), l._settled); return l
func _settled() -> void: Animal.handed_out(); ready_ok = true
func _settle(q: Dictionary) -> void:
	for s: Dictionary in q.get("seals", []): _add(Seal.new().make(self, s))
	for s: Dictionary in q.get("otters", []): for a in Otter.pair(self, s): _add(a)
	if q.has("puffins"): for a in Shorebird.flock(self, q.puffins, false): _add(a)
	if q.has("gulls"): for a in Shorebird.flock(self, q.gulls, true): _add(a)
	for s: Dictionary in q.get("crabs", []): _add(Crab.new().make(self, s))
	if q.has("dolphins"): _bay = q.dolphins; for i in int(_bay.get("n", 3)): var d := Dolphin.new().make(self, {"side": 1.0 if i % 2 == 0 else -1.0, "ahead": [1.2, 0.4, -1.4, 2.6][i % 4], "size": [1.0, 0.92, 0.72, 1.05][i % 4]}) as Dolphin; d.with = _company; pod.append(d); _add(d)
	if q.has("whale"): whale = Whale.new().make(self, q.whale) as Whale; _add(whale)
func _add(a: Animal) -> void:
	if a is Seal: _cols[a] = {"x": a.position.x, "z": a.position.z, "r": 0.40 * (a as Seal).size, "h": -99.0, "kind": "solid", "ref": null}; solid.append(_cols[a])
	a.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; add_child(a); all.append(a)
func _enter_tree() -> void: me = self
func _exit_tree() -> void:
	for c: Dictionary in _cols.values(): solid.erase(c)
	if me == self: me = null; Animal.forget()
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE

# ---------------------------------------------------------------- every step
func _physics_process(dt: float) -> void:
	busy = 0; if not ready_ok or not G.players.any(func(p: Player) -> bool: return absf(p.position.x - O.x) < 400.0 and absf(p.position.z - O.z) < 400.0): return
	_watch(dt); _bring(dt); _n += 1
	for a in all:
		var on := a == whale and whale.show or G.eye_far(a.position) < a.sees * (1.1 if a.visible else 1.0) or a is Dolphin and not _company().is_empty()
		if on != a.visible or not a.has_meta("here"): # somebody has come near enough to see it, or has gone. After a while it is at home again
			a.visible = on; var gone := Time.get_ticks_msec() - int(a.get_meta("here", -999999)); a.set_meta("here", Time.get_ticks_msec())
			if on and gone > 20000 and not a is Dolphin: a.wake()
			elif on: a.reset_physics_interpolation()
			else: if Sea.me: Sea.me.under.erase(a)
		if not on: continue
		busy += 1; var far := G.eye_far(a.position) > HALF      # farther off, every second step is enough, and twice as long
		if not far: a.step(dt)
		elif (_n + a.get_index()) % 2 == 0: a.step(dt * 2.0)
	_apart(dt); for a: Seal in _cols: var c: Dictionary = _cols[a]; c.x = a.position.x; c.z = a.position.z; c.h = a.position.y + 0.45 if a.visible and a.act == "rest" else -99.0
## What did you just do? They see it, if they are near enough and you do it towards the sea.
func _watch(dt: float) -> void:
	for p: Variant in _did.keys(): if not is_instance_valid(p) or not p in G.players: _did.erase(p)
	for p in G.players:
		var q: Dictionary = _did.get_or_add(p, {"still": 0.0, "up": false, "lie": false, "wave": false, "rest": 0.0}); q.rest = maxf(0.0, q.rest - dt); var go := G.flat(p.vel).length()
		q.still = q.still + dt if go < 0.25 and p.grounded and p.charge < 0.0 else 0.0
		var up := p.mode == "free" and not p.grounded; var lie := p.mode == "angel"; var hand := p.wave > 0.0; var what := ""
		if hand and not q.wave: what = "wave"
		elif lie and not q.lie: what = "lie"
		elif up and not q.up and go < 2.0: what = "hop"
		q.up = up; q.lie = lie; q.wave = hand
		if what != "" and q.rest <= 0.0: q.rest = 1.0; _pass_on(p, what)
		if go > 4.2 and p.mode == "free": for a in all: if a.visible and a.has_method("startled") and a.position.distance_to(p.position) < (4.6 if a is Crab else 2.8): a.call("startled", p)
func _pass_on(p: Player, what: String) -> void:
	for a in all: if a.visible and a.position.distance_to(p.position) < 14.0: a.saw(p, what)
func calm(p: Player) -> float: return (_did.get(p, {}) as Dictionary).get("still", 0.0)

# ---------------------------------------------------------------- company
## A boat goes out: the dolphins come. `boat` hands back [where it is, how fast it goes], or nothing when it is over.
func follow(boat: Callable) -> void: _boat = boat
func follow_node(n: Node3D) -> void: _node = weakref(n); _last = [n.global_position, Vector3.ZERO, Engine.get_physics_frames()]; _boat = _beside_node
var _node: WeakRef; var _last := []      # where it was a moment ago, how fast it goes, and when that was
func _beside_node() -> Array:
	var n := _node.get_ref() as Node3D; if n == null or not n.is_inside_tree(): return []
	var f := Engine.get_physics_frames(); if f != _last[2]: var v := (n.global_position - (_last[0] as Vector3)) * float(Engine.physics_ticks_per_second) / maxf(1.0, f - int(_last[2])); _last[1] = (_last[1] as Vector3).lerp(G.flat(v), 0.15); _last[0] = n.global_position; _last[2] = f
	return [n.global_position, _last[1]]
func unfollow() -> void: _boat = Callable()
func _company() -> Array:
	if _boat.is_valid(): return _boat.call()
	return [_pass.at, _pass.v] if not _pass.is_empty() else []
## Now and then, without a boat, they come through the bay by themselves. And far out the whale.
func _bring(dt: float) -> void:
	if not _pass.is_empty():
		_pass.at += (_pass.v as Vector3) * dt; _pass.t -= dt
		if _pass.t < 0.0: _pass = {}
	elif _bay.has("from") and not _boat.is_valid():
		_next_pass -= dt
		if _next_pass < 0.0: come_by()
	if whale and not whale.show:
		_next_whale -= dt
		if _next_whale < 0.0: _next_whale = randf_range(150.0, 270.0); whale.come(randf_range(-14.0, 14.0))
func come_by() -> void:
	_next_pass = randf_range(120.0, 240.0); var a := O + (_bay.from as Vector3); var b := O + (_bay.to as Vector3); if randf() < 0.5: var c := a; a = b; b = c
	var v := (b - a).normalized() * 3.6; _pass = {"at": a, "v": v, "t": a.distance_to(b) / 3.6}; for d in pod: d.wake()

# ---------------------------------------------------------------- room for everybody
func slip_free(but: Seal) -> bool: return not all.any(func(a: Animal) -> bool: return a is Seal and a != but and a.act in ["go", "slide", "climb"] and (a as Seal).way.distance_to(but.way) < 7.0)
## Would anybody stand in anybody there?
func clear(who: Animal, at: Vector3) -> bool:
	for a in all: if a != who and a.visible and G.flat(a.position - at).length() < a.room + who.room and absf(a.position.y - at.y) < 1.0: return false
	return not G.players.any(func(p: Player) -> bool: return G.flat(p.position - at).length() < who.room + 0.25 and absf(p.position.y - at.y) < 0.9)
func _apart(dt: float) -> void:
	for i in all.size():
		var a := all[i]; if not a.visible or a == whale or a is Shorebird and ((a as Shorebird).gull or a.act != "stand") or a is Dolphin and not (a as Dolphin).here(): continue
		for j in i:
			var b := all[j]; if not b.visible or b.kind != a.kind: continue
			if b is Shorebird and ((b as Shorebird).gull or b.act != "stand"): continue
			var e := G.flat(a.position - b.position); var l := e.length(); var r := a.room + b.room if not a is Shorebird else 0.30; if l >= r or absf(a.position.y - b.position.y) > 0.8: continue
			var d := (e / l if l > 0.01 else Vector3.RIGHT) * minf(r - l, dt * (3.6 if a.in_water() else 1.2)) * 0.5; if a.act != "rest" or a.kind != "seal": a.position += d
			if b.act != "rest" or b.kind != "seal": b.position -= d

# ---------------------------------------------------------------- what you can do
## The nearest one within reach. With `far`, somebody farther off who is looking can be waved to.
func offer(p: Player, far := false) -> Array:
	if not ready_ok or p.mode != "free" or p.in_fight or p.vel.length() > 2.5: return []
	var best: Animal = null; var l := 9.0
	for a in all: if a.visible and a.pet <= 0.0 and a.can_pet(p): var d := a.position.distance_to(p.position); if d < l: l = d; best = a
	if best: return best.offer(p)
	if not far or p.wave > 0.0: return []
	l = 12.0; for a in all: if a.visible and not a is Crab and not a == whale and (not a is Dolphin or (a as Dolphin).here()): var d := a.position.distance_to(p.position); if d < l and (-p.cam.global_basis.z).dot((a.position - p.cam.global_position).normalized()) > 0.86: l = d; best = a
	return ["interact", "Wave to %s" % best.called, func() -> void: p.wave = 1.7; p.yaw = G.yaw_of(best.position - p.position)] if best else []
## For the cameras (Snap.everybody): what it is, its name, where its middle is, how tall, and the thing itself.
func faces(but: Player) -> Array:
	var o := []; if not ready_ok: return o
	for a in all:
		if not a.visible or a == whale and not whale.show or a is Dolphin and not (a as Dolphin).here() or a is Seal and a.act == "swim" and a.Q.size() > 0 and a.Q[0] < -0.5: continue
		if a.position.distance_to(but.position) < (60.0 if a != whale else 600.0): o.append(["animal", a.called, a.position + Vector3.UP * (a.mid + a.high), a.tall, a])
	return o

# ---------------------------------------------------------------- true things
const FACTS := { # each of them looked up: docs/animals.md
	"seal": ["A seal on land often holds up its head and its tail, like a banana. People still argue whether that warms it or cools it.", "Seals can sleep upright in the water, with only the nose out. That is called bottling.", "This kind of seal has no ear flaps, so you can't see its ears."],
	"otter": ["Sea otters are sometimes seen holding paws while they rest. Perhaps so as not to drift apart. Nobody has asked them yet.", "An otter has a pocket of loose skin under each arm, for food, and for its favourite stone.", "Sea otters have no blubber. What keeps them warm is fur, the thickest there is."],
	"puffin": ["A puffin comes home with about ten little fish at once, crosswise in its beak. One in Britain had more than sixty.", "In winter a puffin's beak fades and even gets a little smaller. The bright colours come back for spring.", "A puffin can beat its wings four hundred times a minute."],
	"gull": ["Gulls can drink sea water. The salt runs out again through the nose, and they shake off the drops.", "Gulls drum on the grass with their feet, and worms come up. Perhaps the worms think it is raining."],
	"crab": ["Most crabs go sideways because that is how their knees bend.", "A crab's shell can't grow. When it gets too tight, the crab climbs out backwards, soft, and the new one stretches before it hardens."],
	"dolphin": ["Every bottlenose dolphin has a whistle of its own. Close friends sometimes copy it, a little as if they were calling a name.", "A dolphin sleeps with one half of its brain at a time. The other half sees to the breathing."],
	"whale": ["The cloud over a humpback is its breath. It stands three to five metres high.", "Every humpback has its own pattern under its tail. That is how people tell them apart."]}
## Somebody has stroked one. Now and then there is something to say about it that is true: one thing at a time, and nothing twice until all has been said.
func told(a: Animal, p: Player) -> void:
	var n := int(known.get(a.kind, 0)); var l: Array = FACTS.get(a.kind, []); if l.is_empty() or _told.get(a.kind, -99999) > Time.get_ticks_msec() - 90000: return
	_told[a.kind] = Time.get_ticks_msec(); known[a.kind] = n + 1; G.turn(p, func() -> void: G.ui.toast(l[n % l.size()], 6.0))
static func dump() -> Dictionary: return known.duplicate()
static func restore(d: Dictionary) -> void: known = {}; for k: String in d: if FACTS.has(k): known[k] = int(d[k])
