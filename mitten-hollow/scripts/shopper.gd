class_name Shoppers
extends Node3D
## Who else is in The Full Basket: the friends, keepers from the other shops, and a few people you only meet here. Each comes by the clock with a dish in
## mind, takes a basket or a trolley, goes to where things lie, chooses, queues, pays, packs, and goes off along the Lane. They only do so while somebody
## is there to see it. Whoever plays always goes first, and nobody stands in a door or an aisle for long.

const MOST := 7; const DOOR := Vector3(-1.6, 0, 3.95)
const QUEUE := [Vector3(-2.15, 0, -2.0), Vector3(-2.20, 0, -1.25), Vector3(-2.15, 0, -0.55), Vector3(-2.05, 0, 0.15)]      # in front of the till
## People you only meet here: coat, scarf, skin, hair, how it is cut, hat, its colour, size, voice, how fast they walk, what they cook.
const FOLK := {
	"Hedda": ["7d6a9a", "e8d8b0", 0, "b9b4bd", 3, 2, "7d6a9a", 1.04, 0.92, 0.78, ["crumble", "porridge", "carrotsoup"]], "Ansel": ["3f5f8a", "d98a3c", 2, "3a2a24", 0, 0, "d98a3c", 1.24, 0.72, 1.15, ["chowder", "ashes", "bread"]], "Mo": ["6f7f4a", "f0d8a0", 5, "2c211d", 2, 0, "6f7f4a", 1.14, 0.90, 1.05, ["pancakes", "shepherd", "mushroom"]], "Tansy": ["f0b73c", "c9605f", 5, "2c211d", 1, 1, "f0b73c", 0.74, 1.45, 1.10, ["pancakes", "pancakes", "stickbread"]],
	"Ivo": ["34426e", "d9534a", 1, "8a5a34", 0, 4, "d9534a", 1.10, 0.95, 1.45, ["omelette", "peasoup", "bread"]], "Linnea": ["5d8a56", "f6e6c0", 6, "a34a2f", 2, 9, "5d8a56", 1.08, 1.05, 1.0, ["beetsoup", "carrotsoup", "peasoup"]], "Runa": ["7f97a5", "f2f2ef", 3, "1f1a1c", 3, 2, "51646f", 1.12, 0.85, 1.05, ["fishcakes", "perch", "herring"]]}

class Shopper:
	var n := ""; var k: Node3D; var kid: Kid; var kp: Keeper; var own := false      # own: somebody who only exists in here
	var todo: Array = []; var t := 0.0; var stage := 0; var spot: Stock.Spot; var list: Array = []; var recipe := ""; var hot := ""; var stand := Vector3.INF; var turn := Vector3.INF; var speed := 1.15
	var way := PackedVector3Array(); var w := 0; var go := Vector3.ZERO; var stuck := 0.0; var ghost := 0.0; var _at := Vector3.INF; var _since := 0.0; var moving := false
	var kind := ""; var node: MeshInstance3D; var items: Array = []; var bag: MeshInstance3D; var food: MeshInstance3D; var yaw := 0.0; var reach := Vector3.INF; var reach_t := 0.0; var eye := Vector3.INF; var eye_t := 0.0; var hush := 0.0; var pair: Shopper; var seat := -1; var outside := false; var late := 0.0; var was := Transform3D(); var told := 0; var late_line := ""; var asked := false; var helped := false; var hands_full := false; var lane := 0
	func pos() -> Vector3: return k.position

var shop: Grocery; var who: Array[Shopper] = []; var people := {}; var met := {}; var count := 0; var awake := false; var _next := 0.0; var _talk := 4.0; var _came := {}; var chats := {}; var _all: Array = []; var _had := {}; var stats := {"in": 0, "out": 0, "stuck": 0, "ghost": 0.0, "near": 0.0, "paid": 0, "ate": 0}
func _init(s: Grocery) -> void: shop = s
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE; physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON
func has(k: Node3D) -> bool: return who.any(func(s: Shopper) -> bool: return s.k == k)
func about() -> Array[Shopper]: return who.filter(func(s: Shopper) -> bool: return not s.outside and s.late <= 0.0)
func of(k: Node3D) -> Shopper:
	for s in who: if s.k == k: return s
	return null

# ---------------------------------------------------------------- who comes
## How many there are at this hour. In the evening it gets quiet, and in the night there is hardly anybody.
func wanted() -> int: var h := Station.hour(); return clampi((2 if h >= 21.5 or h < 6.5 else (3 if h < 8.0 else (6 if h < 17.5 else 4))) + (1 if h > 10.0 and h < 15.0 else 0) - (G.players.size() - 1) / 2, 1, MOST)
func _quiet_day() -> bool: return G.fight.state == "off" and G.feast.act == "" and not G.visit.busy() and not G.naughty.on() and G.main.state == "play"
func _can(n: String) -> bool:
	if who.any(func(s: Shopper) -> bool: return s.n == n) or float(_came.get(n, -999.0)) > shop._t - 200.0: return false
	if FOLK.has(n): return n != "Tansy"      # Tansy comes with Mo
	if not _quiet_day(): return false
	var x := G.friends.npc(n); if x: return not x.in_fight and x.mode in ["free", "sit"] and x.rascal <= 0.0 and G.friends.who != x and not G.friends.ready(x) and not G.friends.posted(x) and G.eye_far(x.position) > 30.0
	for k: Keeper in G.main.keepers.values(): if k.kname == n: return k.id != "grocer" and G.eye_far(k.position) > 24.0 and not G.players.any(func(p: Player) -> bool: return Lane.inside(p.position, 4.0))
	return false
func _pick() -> String: # whoever has not been here for the longest time, in an order of today's own
	var l: Array = FOLK.keys() + G.main.npcs.map(func(x: Npc) -> String: return x.kname) + G.main.keepers.values().map(func(k: Keeper) -> String: return k.kname); l = Days._shuffled(l, hash([G.days.sow, G.days.n, "shop"])).filter(_can); if l.is_empty(): return ""
	l.sort_custom(func(a: String, b: String) -> bool: return float(_came.get(a, -999.0)) < float(_came.get(b, -999.0))); return l[0]
func invite(n: String, already := false) -> Shopper:
	var s := Shopper.new(); s.n = n; s.was = Transform3D(); var f: Array = FOLK.get(n, [])
	if not f.is_empty():
		_dress(n); s.k = people[n]; s.kid = s.k; s.own = true; s.speed = 1.15 * float(f[9]); s.recipe = f[10][(G.days.n + count) % 3]; s.kid.visible = true
	elif G.friends.npc(n): s.kid = G.friends.npc(n); s.k = s.kid; s.recipe = _dish(n); var x := s.kid as Npc; x.mode = "free"; x.seat = -1; x.mug = 0.0; x.charge = -1.0; x.pack_t = -1.0; x.act = "stroll"
	else:
		for k: Keeper in G.main.keepers.values(): if k.kname == n: s.kp = k; s.k = k; s.was = k.transform; s.told = k._told; k._told = G.days.n
		s.recipe = _dish(n); s.speed = 1.0
	count += 1; s.hot = "" if randf() < 0.45 or shop.warm.today.is_empty() else shop.warm.today[randi() % shop.warm.today.size()]; if n == "Ivo" and not shop.warm.today.is_empty(): s.hot = shop.warm.today[4]
	_came[n] = shop._t; _plan(s); who.append(s); stats["in"] += 1
	if already: _halfway(s)
	else: _put(s, DOOR + Vector3(0, 0, 0.15), 0.0); s.todo.push_front(["hello"])
	if n == "Mo" and _can_tansy(): var c := invite("Tansy", already); c.pair = s; s.pair = c; if not already: c.late = 0.9
	return s
## Their clothes are made one after the other while nobody is waiting for them: a whole outfit in the middle of a step would be seen.
func _dress(n: String) -> void:
	if people.has(n): return
	var f: Array = FOLK[n]; var k := Kid.new(); k.kname = n; k.size = f[7]; add_child(k); k.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; people[n] = k; k.visible = false; k.position = Grocery.O + Vector3(0, -40.0, 0)
	k.dress({"coat": Color(f[0] as String), "scarf": Color(f[1] as String), "skin": f[2], "hair": Color(f[3] as String), "hair_style": f[4], "hat": f[5], "hat_col": Color(f[6] as String), "mitt": Color(f[1] as String).darkened(0.12), "pants": Color("4b4a63"), "boots": Color("5d4236"), "pitch": f[8]}, true)
func _can_tansy() -> bool: return not who.any(func(s: Shopper) -> bool: return s.n == "Tansy")
func _dish(n: String) -> String: var l: Array = Feast.TASTE.get(n, {"fav": ["soup"]}).fav; return l[(G.days.n + count) % l.size()]
## What they came for: three to five things of a dish, in the order of the walk round the shop.
func _plan(s: Shopper) -> void:
	var ids: Array = Days._shuffled(Recipes.of(s.recipe).need.filter(func(k: String) -> bool: return k != "water"), hash([G.days.n, s.n, count])).slice(0, 2 if s.n == "Tansy" else 4 + count % 2); var extra: String = Stock.SEASON[G.season.now][count % 4]; if count % 2 == 0 or ids.size() < 3: ids.append(extra)
	s.list = []; for id: String in ids: var l := shop.spots.filter(func(q: Stock.Spot) -> bool: return q.id == id); if not l.is_empty(): s.list.append(l[randi() % l.size()])
	s.list.sort_custom(func(a: Stock.Spot, b: Stock.Spot) -> bool: return _round(a) < _round(b)); var kind := "small" if s.n == "Tansy" else ("trolley" if s.n in ["Mo", "Linnea"] and s.kid else "basket")
	s.todo = [["basket", kind]]; for i in s.list.size(): s.todo.append(["take", s.list[i]])
	if s.n == "Linnea" or count % 4 == 1: for i in s.list.size(): if Stock.loose(s.list[i].id) and s.list[i].dept in ["window", "rack", "table"]: s.todo.insert(s.todo.find(["take", s.list[i]]) + 1, ["weigh", s.list[i]]); break
	if s.n == "Tansy": s.todo.append(["biscuit"])
	elif s.hot != "": s.todo.append(["hot"])
	s.todo.append_array([["pay"], ["out"]]); if s.hot != "" and s.n != "Tansy" and s.kid and count % 2 == 0: s.todo.insert(s.todo.size() - 1, ["eat"])
static func _round(q: Stock.Spot) -> float: return {"window": 0.0, "table": 1.0, "rack": 2.0, "bread": 3.0, "cold": 4.0, "ice": 5.0, "top": 6.0, "bins": 6.2, "jars": 7.0, "till": 8.0}[q.dept] + q.eye.x * 0.01
## You come in, and there they are, in the middle of it.
func _halfway(s: Shopper) -> void:
	var i := randi() % maxi(1, s.list.size()); _take_basket(s, s.todo[0][1]); s.todo.pop_front(); for j in i: if s.todo[0][0] == "take": _bought(s, s.todo[0][1]); s.todo.pop_front()
	while not s.todo.is_empty() and s.todo[0][0] == "weigh": s.todo.pop_front()
	var q: Variant = s.todo[0][1] if s.todo[0].size() > 1 else null; var at := _stand(q, s) if q is Stock.Spot else DOOR + Vector3(0.6, 0, -2.0); if at == Vector3.INF: at = Vector3(0.0, 0, 0.0)
	for n in 12:
		if _room(Grocery.O + at, s, 0.6): break
		at = [Vector3(0, 0, 0), Vector3(-1.0, 0, 1.4), Vector3(4.3, 0, -0.6), Vector3(4.2, 0, 0.6), Vector3(0.0, 0, -2.6), Vector3(2.0, 0, -2.7), Vector3(0.2, 0, 1.5), Vector3(-2.9, 0, 1.9), Vector3(4.2, 0, -3.0), Vector3(1.0, 0, 2.8), Vector3(-3.0, 0, -0.6), Vector3(3.0, 0, 0.2)][n]
	_put(s, at, randf() * TAU)
func _put(s: Shopper, at: Vector3, yaw: float) -> void:
	var q := Grocery.push_out(Grocery.O + at, 0.25); s.k.position = q + Vector3.UP * (0.43 if s.kp else 0.0); s.yaw = yaw; _face(s, yaw); s.k.reset_physics_interpolation(); s._at = s.k.position; if s.kid: s.kid.vel = Vector3.ZERO; s.kid.grounded = true; s.kid.vy = 0.0; s.kid._was_at = s.kid.position
func _face(s: Shopper, y: float) -> void:
	if s.kid: s.kid.yaw = y
	else: s.kp.yaw = y; s.kp.rotation.y = y

# ---------------------------------------------------------------- where there is room
func _others(s: Shopper) -> Array: # everybody else with a body in the room: [where, how wide, is it a player]
	var o := []; for p in G.players: if Grocery.here(p): o.append([p.position, 0.27, true])
	for q in who: if q != s and not q.outside and q.late <= 0.0: o.append([q.k.position, 0.24 * (q.kid.size if q.kid else 1.0), false])
	for c: Clerk in [shop.barley, shop.millet]: if c: o.append([c.position, 0.25, false])
	return o
func _room(at: Vector3, s: Shopper, r := 0.55) -> bool: return not _others(s).any(func(q: Array) -> bool: return G.flat(q[0] - at).length() < r) and not who.any(func(q: Shopper) -> bool: return q != s and q.stand != Vector3.INF and not q.outside and G.flat(Grocery.O + q.stand - at).length() < r)
## Somewhere in front of it where nobody stands yet.
var _places := {}
func _stand(q: Stock.Spot, s: Shopper) -> Vector3:
	if not _places.has(q): # where there is floor in front of it, the best place first. Worked out once
		if _places.size() > 200: _places.clear()
		var side := Vector3(-q.out.z, 0, q.out.x); var l := []
		for d: float in [0.70, 0.85, 1.0, 1.15]:
			for x: float in [0.0, 0.25, -0.25, 0.5, -0.5]: var at := Vector3(q.eye.x, 0, q.eye.z) + q.out * d + side * x; if G.flat(Grocery.push_out(Grocery.O + at, 0.27) - Grocery.O - at).length() <= 0.03: l.append([d + absf(x) * 0.6, at])
		l.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0]); _places[q] = l
	for a: Array in _places[q]: if _room(Grocery.O + (a[1] as Vector3), s, 0.62): return a[1]
	return Vector3.INF
func _go_to(s: Shopper, at: Vector3, look := Vector3.INF) -> void: s.stand = at; s.turn = look; s.way = shop.way(s.k.position * Vector3(1, 0, 1), Grocery.O + at); s.w = 0; s.stuck = 0.0
## The same again, but round whoever stands there.
func _way_round(s: Shopper) -> void:
	var l := _others(s); var done := []
	for q: Array in l: var c := shop._square(q[0]); for x in range(-2, 3): for z in range(-2, 3): var d := c + Vector2i(x, z); if shop.net.is_in_boundsv(d) and not shop.net.is_point_solid(d): shop.net.set_point_weight_scale(d, 9.0); done.append(d)
	var o := PackedVector3Array(); for c: Vector2i in shop.net.get_id_path(shop._square(s.k.position), shop._square(Grocery.O + s.stand)): o.append(Grocery.O + Vector3(c.x * 0.25, 0, c.y * 0.25))
	o.append(Grocery.O + s.stand); for d: Vector2i in done: shop.net.set_point_weight_scale(d, 1.0)
	s.way = o; s.w = mini(1, o.size() - 1)
## One step of the way. True when they are there.
func _walk(s: Shopper, dt: float) -> bool:
	var at := G.flat(s.k.position); s.go = Vector3.ZERO; s.ghost = maxf(0.0, s.ghost - dt)
	while s.w < s.way.size() and G.flat(s.way[s.w] - at).length() < (0.24 if s.w < s.way.size() - 1 else 0.09): s.w += 1
	if s.w >= s.way.size(): s.moving = false; return true
	var d := G.flat(s.way[s.w] - at); var last := s.w == s.way.size() - 1; var sp := s.speed * (clampf(d.length() * 3.0, 0.35, 1.0) if last else 1.0); d = d.normalized(); s.moving = true
	if s.ghost <= 0.0:
		for q: Array in _all:
			if q[3] == s.k: continue
			var r := G.flat(q[0] - at); var l := r.length(); if l > 0.95 or l < 0.01 or r.dot(d) < 0.0: continue
			var k := 1.0 - l / 0.95; d = (d + d.cross(Vector3.UP) * k * (1.3 if q[2] else 1.0) * (1.0 if r.cross(d).y <= 0.02 else -1.0)).normalized(); if l < 0.58: sp *= 0.45 if not q[2] else 0.25
	s._since += dt; if s._since > 0.6:
		if G.flat(at - s._at).length() < 0.14: s.stuck += s._since
		else: s.stuck = 0.0
		s._at = at; s._since = 0.0; if s.stuck > 1.1 and s.stuck < 1.9: _way_round(s)
		if s.stuck > 3.0: s.ghost = 1.6; s.stuck = 0.0; stats.stuck += 1
	s.go = d * sp; return false
func _move(s: Shopper, dt: float) -> void: # what comes of it
	var at := s.k.position; var yaw := s.yaw; if s.go.length() > 0.1: yaw = G.damp_ang(s.yaw, G.yaw_of(s.go), 7.0, dt)
	elif s.turn != Vector3.INF or s.eye_t > 0.0: yaw = G.damp_ang(s.yaw, G.yaw_of((s.eye if s.eye_t > 0.0 and s.eye != Vector3.INF else s.turn) - at), 6.0, dt)
	s.yaw = yaw; var off := Vector3.ZERO
	if s.ghost <= 0.0 and s.seat < 0:
		for q: Array in _all: # a little room for everybody
			if q[3] == s.k: continue
			var r := G.flat(at - q[0]); var l := r.length(); var need := 0.50 if not q[2] else 0.54; if l < need and l > 0.001: off += r / l * (need - l) * (0.5 if not q[2] else 0.9)
	if s.kid:
		var k := s.kid; k.wish = s.go / Kid.WALK; k.run = false; k.crouch = false; k.face = yaw if s.go.length() < 0.1 else NAN; k.look_at_p = s.eye if s.eye_t > 0.0 else Vector3.INF; if off != Vector3.ZERO and k.mode == "free": var q := Grocery.push_out(at + off.limit_length(1.2 * dt), 0.24 * k.size); k.position = Vector3(q.x, at.y, q.z)
		if s.own: k.step(dt)
	else:
		var v := s.go * dt + off.limit_length(1.2 * dt); if v != Vector3.ZERO: var q := Grocery.push_out(at + v, 0.24); s.kp.position = Vector3(q.x, Grocery.O.y + 0.43, q.z)
		s.kp.yaw = yaw; s.kp.rotation.y = yaw; if s.go.length() > 0.1: s.kp.joy = maxf(s.kp.joy, 0.55)
	s.eye_t -= dt; s.reach_t -= dt
## Called from Npc.think: one of the friends, while they are out shopping. Where they go has been decided in step().
func drive(n: Npc, _dt: float) -> void: var s := of(n); n.wish = s.go / Kid.WALK; n.run = false; n.face = s.yaw if s.go.length() < 0.1 else NAN; n.look_at_p = s.eye if s.eye_t > 0.0 else Vector3.INF

# ---------------------------------------------------------------- what they do, one thing after the other
func _do(s: Shopper, dt: float) -> void:
	if s.todo.is_empty(): s.todo = [["out"]]
	var q: Array = s.todo[0]; s.t += dt; var p := _busy_player(s)
	if s.hush > 0.0: s.hush -= dt; s.go = Vector3.ZERO; return      # talking
	match q[0]:
		"hello":
			if s.stage == 0: s.stage = 1; _go_to(s, DOOR + Vector3(0.1 * (count % 3), 0, -1.1)); if _say(s, ShopTalk.hello(self, s), 0.5): _later(shop.barley, ShopTalk.back(s), 1.6)
			if _walk(s, dt): _next_thing(s)
		"basket":
			var at: Vector3 = Basket.RACK if q[1] == "basket" else Basket.PARK[q[1]]
			if s.stage == 0:
				if q[1] != "basket" and (not shop.carry.free_(q[1]) or who.any(func(o: Shopper) -> bool: return o.kind == q[1])): q[1] = "basket"; return
				var to := Vector3(at.x + 0.15, 0, 3.28); if not _room(Grocery.O + to, s, 0.5): _wait(s, dt); return
				s.stage = 1; _go_to(s, to, Grocery.O + at)
			if s.stage == 1 and _walk(s, dt): s.stage = 2; s.t = 0.0; s.reach = Grocery.O + at + Vector3(0, 0.3, 0); s.reach_t = 0.5
			if s.stage == 2 and s.t > 0.5: _take_basket(s, q[1]); _next_thing(s)
		"take": _choose(s, q[1], dt)
		"weigh":
			if s.stage == 0:
				var to := Vector3(3.95, 0, 2.52); if not _room(Grocery.O + to, s, 0.6) or shop.carry._on_scale(): _next_thing(s); return
				s.stage = 1; _go_to(s, to, Grocery.O + Basket.DIAL)
			if s.stage == 1 and _walk(s, dt): s.stage = 2; s.t = 0.0; s.reach = Grocery.O + GroceryBuild.SCALE - Vector3(0, 0.25, 0); s.reach_t = 0.7; s.eye = Grocery.O + GroceryBuild.SCALE; s.eye_t = 2.6; shop.carry._needle_v += 9.0; shop.carry.lend = Stock.GRAMS.get((q[1] as Stock.Spot).id, 300) / 1500.0; shop.carry.lend_t = 2.4
			if s.stage == 2 and s.t > 2.8:
				if count % 3 == 0: _say(s, "%d grams. More or less." % (roundi(Stock.GRAMS.get((q[1] as Stock.Spot).id, 300) / 10.0) * 10), 0.5)
				_next_thing(s)
		"hot", "biscuit": _warm(s, q[0], dt)
		"pay": _till(s, dt, p)
		"eat": _eat(s, dt)
		"help":
			var o: Shopper = q[1]; var x: Stock.Spot = q[2]; if not o in who or o.stage != 7 or not x in shop.spots: _next_thing(s); return
			if s.stage == 0:
				var at := _stand(x, s); if at == Vector3.INF: _wait(s, dt); return
				s.stage = 1; _go_to(s, at, Grocery.O + x.eye)
			if s.stage == 1 and _walk(s, dt): s.stage = 2; s.t = 0.0; s.reach = Grocery.O + x.eye; s.reach_t = 0.8; s.eye = s.reach; s.eye_t = 1.0
			if s.stage == 2 and s.t > 1.0: s.stage = 3; s.t = 0.0; _bought(o, x); _say(s, "Here. From the top.", 1.0); s.eye = o.k.position + Vector3.UP * 0.8; s.eye_t = 1.6; s.reach = o.k.position + Vector3.UP * 0.6; s.reach_t = 0.6; o.helped = true
			if s.stage == 3 and s.t > 1.4: _next_thing(s)
		"out":
			if s.stage == 0:
				s.stage = 1; _go_to(s, DOOR + Vector3(0, 0, 0.1)); if _say(s, ShopTalk.bye(s), 0.4): _later(shop.barley, ["Bye, %s!" % s.n, "Mind the step, %s." % s.n][count % 2], 1.4)
			if s.stage == 1 and _walk(s, dt): _leave(s)
func _next_thing(s: Shopper) -> void: s.todo.pop_front(); s.stage = 0; s.t = 0.0; s.stand = Vector3.INF; s.spot = null
## Nothing free just now: a few steps aside, out of everybody's way, and then once more.
func _wait(s: Shopper, dt: float) -> void:
	s.go = Vector3.ZERO; if s.way.is_empty() or s.w >= s.way.size(): if s.t > 1.5: s.t = 0.0; for i in 10: var a: Vector3 = [Vector3(-0.9, 0, 1.3), Vector3(-0.2, 0, 0.2), Vector3(4.2, 0, 2.6), Vector3(4.3, 0, -0.4), Vector3(0.1, 0, -2.8), Vector3(-0.3, 0, 2.2), Vector3(-3.0, 0, 1.8), Vector3(3.9, 0, -2.9), Vector3(2.0, 0, -2.7), Vector3(0.1, 0, -0.9)][(i + count + s.n.length()) % 10]; if _room(Grocery.O + a, s, 0.7): _go_to(s, a, Grocery.O + Vector3(a.x, 0, a.z - 2.0)); break
	_walk(s, dt)
func _choose(s: Shopper, q: Stock.Spot, dt: float) -> void:
	if not q in shop.spots: _next_thing(s); return      # the season has changed meanwhile
	s.spot = q
	if s.stage == 0:
		var at := _stand(q, s); if at == Vector3.INF:
			_wait(s, dt); s.late += 0.0; s.asked = true; if s.t > 1.4 and s.todo.size() > 2 and s.todo[1][0] == "take": var x: Array = s.todo.pop_front(); s.todo.insert(1, x); s.stage = 0      # something else first
			return
		s.stage = 1; _go_to(s, at, Grocery.O + q.eye)
	if s.stage == 1:
		if _walk(s, dt): s.stage = 2; s.t = 0.0; s.eye = Grocery.O + q.eye; s.eye_t = 1.2; if _too_high(s, q): s.stage = 7
		return
	if s.stage == 7: # somebody taller is on the way; if nobody comes, it works on tiptoe
		s.go = Vector3.ZERO; if s.helped or s.t > 16.0: s.stage = 5; s.t = 0.0; s.hands_full = s.helped; if not s.helped: _bought(s, q)
		if s.stage == 5 and s.helped: s.helped = false; _later(s.k, "Thank you, Ansel!", 1.0)
		return
	s.go = Vector3.ZERO; var fuss := s.n == "Hedda" or count % 5 == 3 and s.list.find(q) == 1      # somebody who cannot decide
	if _crowds(s): s.t += dt * 2.0      # somebody wants to get there: a little quicker
	if s.stage == 2 and s.t > 1.6:
		s.stage = 3; s.t = 0.0; s.reach = Grocery.O + q.eye; s.reach_t = 0.55; s.eye_t = 3.0
		if fuss: _say(s, ShopTalk.CANT[0], 0.7)
	elif s.stage == 3 and s.t > 0.5: # one of them, held up and turned round
		s.stage = 4; s.t = 0.0
		if fuss or Stock.loose(q.id): s.food = shop.thing(q.id); add_child(s.food); _hold_up(s)
	elif s.stage == 4:
		if s.food: _hold_up(s)
		if s.t > (2.6 if fuss else 1.5):
			if s.food: s.food.queue_free(); s.food = null
			if fuss and not s.asked: s.asked = true; s.stage = 2; s.t = 0.0; _say(s, ShopTalk.CANT[1], 0.7); return
			if fuss: _say(s, ShopTalk.CANT[2], 0.7)
			s.stage = 5; s.t = 0.0; s.reach = Grocery.O + q.eye; s.reach_t = 0.4; _bought(s, q); Craft.hear("pinch", Grocery.O + q.eye, -12.0, randf_range(0.9, 1.2))
	elif s.stage == 5 and s.t > 1.1 + 0.4 * (count % 4): s.asked = false; _next_thing(s)
## The jars are high, and Tansy is not. Whoever is tall enough comes over and reaches it down.
func _too_high(s: Shopper, q: Stock.Spot) -> bool:
	if s.kid == null or s.kid.size > 0.9 or q.dept != "jars" or q.eye.y < 1.0: return false
	for o in about():
		if o.kid and o.kid.size > 1.2 and not o.todo.is_empty() and o.todo[0][0] in ["take", "weigh", "hot"] and o.stage < 2: o.todo.push_front(["help", s, q]); o.stage = 0; o.t = 0.0; o.stand = Vector3.INF; _say(s, "I can't reach it.", 1.0); _later(o.k, "I can.", 1.3); return true
	return false
func _hold_up(s: Shopper) -> void: var b := Basis(Vector3.UP, s.yaw); var h := (0.86 * s.kid.size if s.kid else 0.45); var at := s.k.position + b * Vector3(0.10, h, -0.36); s.food.global_transform = Transform3D(b * Basis(Vector3.UP, s.t * 2.2), at); s.reach = at; s.reach_t = 0.2; s.eye = at; s.eye_t = 0.3
func _bought(s: Shopper, q: Stock.Spot) -> void:
	if q.how not in ["bin", "one"]: shop.take(q)
	var n := shop.thing("w_parcel" if q.how == "one" else ("w_pinch" if q.how == "bin" else q.id)); add_child(n); s.items.append(n); _carry(s)
func _take_basket(s: Shopper, kind: String) -> void:
	s.kind = kind; s.node = shop.thing("w_" + kind); add_child(s.node); if shop.carry._parked.has(kind): shop.carry._parked[kind].visible = false
	_carry(s); s.node.reset_physics_interpolation()
func _put_basket(s: Shopper) -> void:
	if is_instance_valid(s.node): s.node.queue_free()
	if shop.carry._parked.has(s.kind): shop.carry._parked[s.kind].visible = true
	for n: Variant in s.items + [s.food]: if is_instance_valid(n): (n as Node).queue_free()
	s.node = null; s.kind = ""; s.items.clear(); s.food = null
## A basket at their side, a trolley in front of them, a bag in their arms.
func _carry(s: Shopper) -> void:
	var z: float = s.kid.size if s.kid else 1.0; var b := Basis(Vector3.UP, s.yaw); var foot := s.k.position - Vector3.UP * (0.43 if s.kp else 0.0); var grip := {"k": 1.0}; var base := Transform3D()
	match s.kind:
		"basket": base = Transform3D(b * Basis(Vector3.UP, PI / 2), foot + b * Vector3(-0.34, 0.235, -0.10) * z); grip.l = base.origin + Vector3(0, 0.315, 0)
		"trolley", "small": var k := 1.0 if s.kind == "trolley" else 0.68; base = Transform3D(b, Grocery.push_out(foot + G.fwd(s.yaw) * (0.66 if k == 1.0 else 0.50), 0.16)); var bar := base * Vector3(0, 0.76 * k, 0.39 * k); grip.l = bar - b.x * 0.15 * k; grip.r = bar + b.x * 0.15 * k
	if s.node: s.node.global_transform = base
	for i in s.items.size(): var l := Basket._slot(s.kind, i); (s.items[i] as Node3D).global_transform = base * l
	if s.bag: s.bag.global_transform = Transform3D(b.scaled(Vector3.ONE * z), foot + b * Vector3(0, 0.40 if s.kid else 0.50, -0.33 if s.kid else -0.40) * z); grip.l = s.bag.global_transform * Vector3(-0.10, 0.06, -0.03); grip.r = s.bag.global_transform * Vector3(0.10, 0.06, -0.03)
	if s.reach_t > 0.0 and s.reach != Vector3.INF: grip.r = s.reach
	if s.kid and s.seat < 0: s.kid.grips = grip if grip.size() > 1 else {}

# ---------------------------------------------------------------- warm food, the till, and a stool
func _warm(s: Shopper, what: String, dt: float) -> void:
	var w := shop.warm; var z: float = 1.72 if what == "biscuit" else HotCorner.AT[maxi(0, w.today.find(s.hot))]
	if s.stage == 0:
		if what == "hot" and not s.hot in w.today: _next_thing(s); return
		var at := Vector3(-3.55 if what == "biscuit" else HotCorner.FRONT, 0, z); if not _room(Grocery.O + at, s, 0.5) or what == "hot" and w.orders.size() > 1: # two at the counter, the others behind them
			if s.stand == Vector3.INF or s.t > 3.0:
				for l: Vector3 in [Vector3(-2.75, 0, -0.85), Vector3(-2.75, 0, 1.1), Vector3(-2.35, 0, 1.75)]: if _room(Grocery.O + l, s, 0.55): s.t = 0.0; _go_to(s, l, Grocery.O + Vector3(-5.0, 0, l.z)); break
			if s.stand != Vector3.INF: _walk(s, dt)
			return
		s.stage = 1; _go_to(s, at, Grocery.O + Vector3(-5.0, 0, z))
	if s.stage == 1:
		if not _walk(s, dt): return
		s.stage = 2; s.t = 0.0; s.eye = Grocery.O + Vector3(HotCorner.BACK, 0.9, z); s.eye_t = 3.0
		if what == "biscuit": _say(s, "Can I have a biscuit? Please?", 1.0); _later(shop.millet, "One for you, %s." % s.n, 1.5)
		else: _say(s, "%s, please." % HotCorner.named(s.hot), 0.5); var o := w.ask(s.k, s.hot); o.done = func() -> void: s.stage = 3; s.t = 0.0; Craft.hear("plate", s.k.position, -12.0)
	s.go = Vector3.ZERO
	if what == "biscuit" and s.stage == 2 and s.t > 3.4: _say(s, "Thank you!", 0.6); s.asked = false; _next_thing(s); return
	if s.stage == 3 and s.t > 0.4: _next_thing(s)
	elif s.t > 30.0:
		for o: HotCorner.Order in w.orders.filter(func(x: HotCorner.Order) -> bool: return x.who == s.k): w.orders.erase(o); w._drop(o)
		s.hot = ""; _next_thing(s)
func _till(s: Shopper, dt: float, p: Player) -> void:
	var line := who.filter(func(o: Shopper) -> bool: return o.stage > 0 and not o.todo.is_empty() and o.todo[0][0] == "pay"); line.sort_custom(func(a: Shopper, b: Shopper) -> bool: return a.lane < b.lane)
	if s.stage == 0:
		if line.size() >= QUEUE.size(): _wait(s, dt); return
		s.stage = 1; s.lane = line.back().lane + 1 if not line.is_empty() else 1; line.append(s); s.w = 0; s.way = PackedVector3Array()
	var i := line.find(s); var first: bool = p != null; var at: Vector3 = QUEUE[mini(i, 3)] + (Vector3(-0.95, 0, 0.30) if first and i == 0 and s.stage == 1 else Vector3.ZERO)      # whoever plays goes first
	if s.stand == Vector3.INF or s.stand.distance_to(at) > 0.02 and s.stage == 1: _go_to(s, at, Grocery.O + Basket.DESK + Vector3(0, 0, -2.0)); if first and i == 0 and not s.asked and p != null and not shop.carry.cart(p).items.is_empty(): s.asked = true; _say(s, ShopTalk.AFTER[count % 3], 1.0)
	var there := _walk(s, dt); var b := shop.barley
	if s.stage == 1 and there and i == 0 and not first and b.busy <= 0.0 and b.there(): s.stage = 2; s.t = 0.0
	if s.stage < 2: return
	s.go = Vector3.ZERO; if first and shop.carry.cart(p).act == "pay": s.t -= dt; return
	b.busy = 0.3; b.eyes_on = Grocery.O + GroceryBuild.PACK; s.eye = b.position + Vector3.UP * 0.9; s.eye_t = 0.5; var mid := Grocery.O + GroceryBuild.PACK + Vector3(0.5, 0.06, 0.05)
	var n := s.items.size(); var k := int(s.t / 0.55) - 1
	if k >= 0 and k < n and not (s.items[k] as Node).has_meta("rung"): (s.items[k] as Node).set_meta("rung", true); shop.carry.send(s.items[k], Transform3D(Basis(), mid), 0.35, 0.2, 0.0, (s.items[k] as Node3D).hide); Craft.hear("plate", mid, -15.0, 1.1 + 0.05 * k); b.hands[1] = mid + Vector3(0, 0.1, 0)
	if s.t > 0.55 * n + 1.3:
		shop.carry._drawer = 1.0; G.sfx.play("bell", mid, -20.0, 2.6); b.hands = [Vector3.INF, Vector3.INF]; b.eyes_on = Vector3.INF; _put_basket(s); s.bag = shop.thing("w_bag"); add_child(s.bag); _carry(s); s.bag.reset_physics_interpolation(); stats.paid += 1; s.asked = false; _next_thing(s)
func _eat(s: Shopper, dt: float) -> void:
	if s.stage == 0:
		var free := range(Grocery.SEATS.size()).filter(func(i: int) -> bool: return shop._free(i, null) and not who.any(func(o: Shopper) -> bool: return o.seat == i or o.todo.size() > 0 and o.todo[0][0] == "eat" and o.lane == 100 + i)); if free.size() < 3 or s.kid == null or s.hot == "": _next_thing(s); return      # two are always left for you
		var i: int = free[count % free.size()]; var c: Vector3 = Grocery.SEATS[i][0]; s.lane = 100 + i; s.stage = 1; _go_to(s, Vector3(c.x, 0, 1.92 if i < 3 else 3.62)); return
	var i := s.lane - 100
	if s.stage == 1:
		if not _walk(s, dt): return
		if not shop._free(i, s.kid): _next_thing(s); return
		s.stage = 2; s.t = 0.0; s.seat = i; s.kid.mode = "sit"; s.kid.vel = Vector3.ZERO; s.kid.position = Grocery.O + Grocery.SEATS[i][0]; s.yaw = G.yaw_of(Grocery.SEATS[i][1]); s.kid.yaw = s.yaw; s.kid.grips = {}; if s.bag: s.bag.visible = false
		s.food = shop.warm._box(s.hot); (s.food.get_child(1) as Node3D).visible = false; var b := Basis(Vector3.UP, s.yaw); s.food.global_transform = Transform3D(b, Grocery.O + Grocery.SEATS[i][0] + (b * Vector3(0, 0, -0.46) + Vector3(0, 0.715, 0) if i < 3 else b * Vector3(0, 0.55, -0.30))); s.food.set_meta("e", {"plate": s.food, "u": 0.0, "next": 1.0}); s.food.reset_physics_interpolation()
	s.go = Vector3.ZERO
	if s.stage == 2 and G.feast.chew(s.kid, s.food.get_meta("e"), dt, 7.0): s.stage = 3; s.t = 0.0; s.kid.grips = {}; s.food.queue_free(); s.food = null; stats.ate += 1; _say(s, ["That was good.", "I needed that.", "Nothing left. Sorry."][count % 3], 0.6)
	if s.stage == 3 and s.t > 1.6: _up(s); _next_thing(s)
func _up(s: Shopper) -> void: # off the stool again
	if s.seat < 0: return
	var e: Dictionary = s.food.get_meta("e", {}) if is_instance_valid(s.food) else {}; if is_instance_valid(e.get("spoon")): (e.spoon as Node).queue_free()
	if is_instance_valid(s.food): s.food.queue_free()
	var c: Vector3 = Grocery.SEATS[s.seat][0]; s.food = null; s.kid.mode = "free"; s.kid.grips = {}; var q := Grocery.push_out(Grocery.O + Vector3(c.x, 0, 1.92 if s.seat < 3 else 3.62), 0.24); s.kid.position = q; s.kid.reset_physics_interpolation(); s.seat = -1; if s.bag: s.bag.visible = true

# ---------------------------------------------------------------- making room for you
## A player with something to pay, close to the till.
func _busy_player(s: Shopper) -> Player:
	if s.todo.is_empty() or s.todo[0][0] != "pay": return null
	for p in G.players: var c: Basket.Cart = shop.carry.of.get(p); if c and Grocery.here(p) and not c.items.is_empty() and G.flat(p.position - Grocery.O - Basket.DESK).length() < 1.7: return p
	return null
func _crowds(s: Shopper) -> bool: return G.players.any(func(p: Player) -> bool: return Grocery.here(p) and G.flat(p.position - s.k.position).length() < 0.85)

# ---------------------------------------------------------------- talking
func _say(s: Shopper, t: String, chance := 1.0) -> bool:
	var p := G.nearest(s.k.position); if randf() > chance or not Grocery.here(p) or p.position.distance_to(s.k.position) > 6.0 or _talk > 0.0 and chance < 1.0 or G.ui.bubbles.size() > 2: return false
	_talk = 7.0; G.ui.say(s.k, t, Friends.stay(t) + 0.2); Said.keep(s.n, t); G.sfx.play("hum", s.k.position, -15.0, s.kid.look.get("pitch", 1.0) if s.kid else 0.9); return true
var _queue: Array = []
func _later(k: Node3D, t: String, secs: float) -> void: _queue.append([k, t, secs])
func _chatter(dt: float) -> void:
	_talk = maxf(0.0, _talk - dt)
	for i in range(_queue.size() - 1, -1, -1): # the answer, a moment later
		_queue[i][2] -= dt; if _queue[i][2] > 0.0: continue
		var q: Array = _queue.pop_at(i); if not is_instance_valid(q[0]) or not (q[0] is Clerk or has(q[0])): continue
		G.ui.say(q[0], q[1], Friends.stay(q[1]) + 0.2); Said.keep(q[0].kname, q[1]); G.sfx.play("hum", q[0].position, -15.0, 1.0)
	for p: Variant in chats.keys():
		var c: Array = chats[p]; c[1] -= dt; if c[1] < 0.0 or not is_instance_valid(p) or not has((c[0] as Shopper).k) or (p as Player).position.distance_to((c[0] as Shopper).k.position) > 3.0: chats.erase(p)
	if _talk > 0.0 or not _queue.is_empty() or not chats.is_empty(): return
	for a in about(): # two who stand beside each other
		if a.go.length() > 0.1 or a.hush > 0.0 or a.seat >= 0: continue
		for b in about():
			if b == a or b.go.length() > 0.1 or b.hush > 0.0 or a.k.position.distance_to(b.k.position) > 1.6 or float(_had.get([a.n, b.n], -99.0)) > shop._t - 90.0: continue
			var q := ShopTalk.pair(self, a, b); if not _say(a, q[0], 0.999): continue
			_had[[a.n, b.n]] = shop._t; _had[[b.n, a.n]] = shop._t; _talk = 14.0; var l := Friends.stay(q[0]); _later(b.k, q[1], l * 0.8); a.hush = l + 1.2; b.hush = l + 1.6; a.eye = b.k.position + Vector3.UP; b.eye = a.k.position + Vector3.UP; a.eye_t = l + 2.0; b.eye_t = l + 2.0; return
## Somebody in front of you, and you look at them and not at the shelf.
func close(p: Player) -> Shopper:
	var best: Shopper = null; var far := 1.35; var f := G.fwd(p.cam_yaw)
	for s in about(): var d := G.flat(s.k.position - p.position); if d.length() < far and d.normalized().dot(f) > 0.80 and s.seat < 0 or d.length() < 0.9 and d.normalized().dot(f) > 0.6: far = d.length(); best = s
	return best
func before_all(p: Player) -> bool: var s := close(p); return s != null and G.flat(s.k.position - p.position).length() < 1.1 and G.flat(s.k.position - p.position).normalized().dot(G.fwd(p.cam_yaw)) > 0.93
func offer(p: Player) -> Array: var s := close(p); return ["interact", "Talk to %s" % s.n, talk.bind(p, s)] if s and shop.carry.cart(p).act == "" else []
func talk(p: Player, s: Shopper) -> void:
	var l := ShopTalk.lines(self, s, p); var m: Dictionary = met.get(s.n, {}); var t := ""
	if s.own and m.is_empty(): t = ShopTalk.FIRST[s.n]
	else:
		var told: Dictionary = s.k.get_meta("told", {}); var left := l.filter(func(q: Array) -> bool: return not told.has(q[0])); if left.is_empty(): told = {}; left = l
		told[left[0][0]] = true; s.k.set_meta("told", told); t = left[0][1]
	var saw: String = shop.carry.cart(p).items[-1].id if not shop.carry.cart(p).items.is_empty() else str(m.get("new", "")); var day := int(m.get("day", G.days.n)); met[s.n] = {"day": day if day == G.days.n or m.get("saw", "") != "" else G.days.n, "saw": m.get("saw", ""), "new": saw, "at": G.days.n}
	G.ui.say(s.k, t, Friends.stay(t) + 0.3); Said.keep(s.n, t); G.sfx.play("hum", s.k.position, -9.0, s.kid.look.get("pitch", 1.0) if s.kid else 0.9); s.hush = Friends.stay(t) + 1.0; s.eye = p.position + Vector3.UP * p.height_now() * 0.8; s.eye_t = s.hush; chats[p] = [s, s.hush]; _talk = maxf(_talk, s.hush + 2.0)
	if s.kid: p.swing_to(s.kid); s.kid.wave = 0.9 if m.is_empty() else s.kid.wave
	G.days.about("shopped", s.n, 1.0, p)
## What you carried out of the door: they will remember it tomorrow.
func saw(ids: Array) -> void:
	if ids.is_empty(): return
	for s in about(): var m: Dictionary = met.get(s.n, {}); if not m.is_empty() or not s.own: m["new"] = ids[-1]; m["at"] = G.days.n; met[s.n] = m; G.days.about("shopped", s.n, 1.0)
func morning() -> void: # yesterday is yesterday now
	for n: String in met: var m: Dictionary = met[n]; if str(m.get("new", "")) != "": m.saw = m.new; m.day = int(m.get("at", G.days.n - 1)); m.new = ""
	_came.clear()

## For somebody with a camera: whoever is in here and not on the list of friends anyway.
func faces(but: Player) -> Array:
	var o := []; var here := Grocery.here(but)
	for s in who: if s.k.visible and s.outside != here and (s.own or s.kp and here): o.append(["keeper", s.n, s.k.position + Vector3.UP * (0.80 * s.kid.size if s.kid else 0.35), 1.2 * s.kid.size if s.kid else 1.0, s.k])
	if here: for c: Clerk in [shop.barley, shop.millet]: if c and c.visible: o.append(["keeper", c.kname, c.position + Vector3.UP * 0.75, 1.1, c])
	return o

# ---------------------------------------------------------------- out of the door, and along the Lane
const LANE := [Vector3(48.6, 0, 37.7), Vector3(37.5, 0, 37.9), Vector3(24.0, 0, 37.7), Vector3(20.2, 0, 36.0), Vector3(13.0, 0, 30.5), Vector3(7.4, 0, 22.5)]
func _leave(s: Shopper) -> void:
	stats.out += 1; shop.door(); _came[s.n] = shop._t; s.outside = true; s.todo = []; s.stage = 0; s.w = 0; s.t = 0.0; s.ghost = 0.0; s.hush = 0.0; var q := G.world.push_out(Grocery.porch(count % 2), 0.25); s.k.position = Vector3(q.x, G.world.ground(q.x, q.z) + (0.43 if s.kp else 0.0), q.z); s.yaw = Grocery.away(); _face(s, s.yaw); s.k.reset_physics_interpolation(); if s.kid: s.kid._was_at = s.kid.position; s.kid.vel = Vector3.ZERO
	s.way = PackedVector3Array(LANE)
func _along(s: Shopper, dt: float) -> void: # until nobody sees them any more
	s.t += dt; var far := G.eye_far(s.k.position); if far > 42.0 or s.t > 70.0 or s.w >= s.way.size(): _home(s); return
	var at := G.flat(s.k.position); while s.w < s.way.size() and G.flat(s.way[s.w] - at).length() < 0.7: s.w += 1
	if s.w >= s.way.size(): _home(s); return
	if s.kp and G.flat(s.was.origin - at).length() < 3.5: _home(s); return      # back behind their own counter
	var d := G.flat(s.way[s.w] - at).normalized(); for p in G.players: var r := G.flat(p.position - at); if r.length() < 1.0 and r.dot(d) > 0.0: d = d.rotated(Vector3.UP, 0.9 if r.cross(d).y > 0.0 else -0.9)
	s.go = d * 1.9; s.yaw = G.damp_ang(s.yaw, G.yaw_of(d), 6.0, dt)
	if s.own: s.kid.wish = s.go / Kid.WALK; s.kid.face = NAN; s.kid.look_at_p = Vector3.INF; s.kid.step(dt)
	elif s.kp: var q := G.world.push_out(at + s.go * dt, 0.25); s.kp.position = Vector3(q.x, G.world.ground(q.x, q.z) + 0.43, q.z); _face(s, s.yaw); s.kp.joy = 0.55
	if s.kid: s.yaw = s.kid.yaw
	_carry(s)
## Where they belong: a friend somewhere in the hollow, a keeper behind the counter, the others at home.
func _home(s: Shopper) -> void:
	who.erase(s); _up(s); _put_basket(s); if is_instance_valid(s.bag): s.bag.queue_free()
	s.bag = null; if s.pair: s.pair.pair = null
	if not is_instance_valid(s.k): return
	if s.kp: s.kp.transform = s.was; s.kp.yaw = s.was.basis.get_euler().y; s.kp._told = s.told; s.kp.reset_physics_interpolation(); return
	s.kid.grips = {}; s.kid.wish = Vector3.ZERO; s.kid.vel = Vector3.ZERO; if s.kid.mode == "sit" and Grocery.here(s.kid): s.kid.mode = "free"
	if s.own: s.kid.visible = false; s.kid.position = Grocery.O + Vector3(0, -40.0, 0); s.kid.reset_physics_interpolation(); return
	var x := s.kid as Npc; x.act = "stroll"; x.goal = G.world.at(3.0, 9.0); x.act_t = 12.0
	if Grocery.here(x) or G.eye_far(x.position) > 30.0: var a := count * 1.9; x.position = G.world.at(7.4 + 1.2 * cos(a), 20.0 + 1.2 * sin(a)); x.goal = G.world.at(cos(a) * 6.0, 6.0 + sin(a) * 2.0); x.reset_physics_interpolation(); x._was_at = x.position
func clear() -> void: # a fight, supper, the night: everybody is somewhere else at once
	for s: Shopper in who.duplicate(): _home(s)
	_queue.clear(); chats.clear(); awake = false; _next = 2.0

# ---------------------------------------------------------------- every step
var _wardrobe := 0.0; var closed := false      # closed: nobody else comes in (for checks)
func step(dt: float) -> void:
	_wardrobe -= dt; if _wardrobe < 0.0 and people.size() < FOLK.size(): _wardrobe = 0.35; _dress(FOLK.keys().filter(func(n: String) -> bool: return not people.has(n))[0])
	var inside := shop.inside(); var near := not inside.is_empty() and shop.whole() and G.main.state == "play"
	if near and not awake and not closed: # somebody has come in: most of them are here already
		awake = true; shop.warm.lay() if shop.warm.today.is_empty() else null; for i in maxi(1, wanted() - 2): var n := _pick(); if n != "" and who.size() < MOST: invite(n, true)
		_next = randf_range(6.0, 12.0)
	elif not near and awake:
		awake = false; chats.clear(); _queue.clear(); var out := 0
		for s: Shopper in who.duplicate():
			if s.outside: continue
			if out < 2 and s.seat < 0 and G.players.any(func(p: Player) -> bool: return Lane.inside(p.position, 6.0)): # one or two come out after you
				out += 1; _put_basket(s); if s.bag == null: s.bag = shop.thing("w_bag"); add_child(s.bag)
				_leave(s); s.late = 2.5 * out; s.k.visible = false; s.bag.visible = false
			else: _home(s)
	if not _quiet_day(): for s: Shopper in who.duplicate(): if not s.own: _home(s)
	if who.is_empty() and not awake: return
	_all.clear(); for p in G.players: if Grocery.here(p): _all.append([p.position, 0.27, true, p])
	for s in who: if not s.outside and s.late <= 0.0: _all.append([s.k.position, 0.24, false, s.k])
	for c: Clerk in [shop.barley, shop.millet]: if c: _all.append([c.position, 0.25, false, c])
	if awake:
		_chatter(dt); _next -= dt; if _next < 0.0:
			_next = randf_range(3.0, 7.0) if about().size() < wanted() - 2 else randf_range(9.0, 18.0); if about().size() < wanted() and _room(Grocery.O + DOOR, null, 0.8): var n := _pick(); if n != "": invite(n); shop.door()
	for s: Shopper in who.duplicate():
		if s.outside:
			if s.late <= 0.0: _along(s, dt); continue
			s.late -= dt; if s.late <= 0.0: s.k.visible = true; s.bag.visible = true
			continue
		if s.late > 0.0: # a step behind somebody else
			s.late -= dt; if s.late <= 0.0 and not _room(Grocery.O + DOOR, s, 0.55): s.late = 0.1
			if s.late > 0.0: s.k.visible = false; continue
			s.late = 0.0; s.k.visible = true; _put(s, DOOR + Vector3(0, 0, 0.15), 0.0)
		_do(s, dt); if not s in who or s.outside: continue
		if s.seat < 0: _move(s, dt)
		elif s.own: s.kid.wish = Vector3.ZERO; s.kid.look_at_p = s.eye if s.eye_t > 0.0 else Vector3.INF; s.eye_t -= dt; s.kid.step(dt)
		_carry(s)
func dump() -> Dictionary: return met.duplicate(true)
func restore(d: Dictionary) -> void: clear(); met = {}; for n: String in d: met[n] = {"day": int(d[n].get("day", 1)), "saw": str(d[n].get("saw", "")), "new": str(d[n].get("new", "")), "at": int(d[n].get("at", 1))}
