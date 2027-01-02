class_name Cook
extends Craft
## Cooking: two kitchens, the one at home and the one round the campfire, and up to four of you in each. A dish is a row of steps (recipes.gd); whoever
## comes takes the next one that is free, and where there is none they help with somebody else's.
## Nothing gets lost: what you began stands there with a cloth over it until somebody goes on, tomorrow as well. Nothing gets spoiled either, only darker.

const KITCHEN := {"board": Vector3(6.46, 0.95, -4.20), "pot": Vector3(6.55, 1.01, -3.38), "pan": Vector3(6.55, 1.01, -2.68), "bowl": Vector3(6.47, 0.95, -1.26), "bowl2": Vector3(6.72, 0.95, -1.56), "dish": Vector3(6.47, 0.95, -1.94), "oven": Vector3(6.15, 0.28, -2.68)}
const BOARDS := [[Vector3(6.46, 0.95, -4.20), -PI / 2], [Vector3(5.62, 0.95, -5.06), 0.0], [Vector3(3.95, 0.95, -5.06), 0.0], [Vector3(6.46, 0.95, -1.94), -PI / 2]]
const HEAPS := [Vector3(6.86, 0.95, -4.70), Vector3(6.86, 0.95, -4.47), Vector3(6.86, 0.95, -3.93), Vector3(6.66, 0.95, -4.72), Vector3(6.66, 0.95, -3.86), Vector3(6.86, 0.95, -2.20)]
const TABLE := Vector3(4.35, 0.80, -1.75)
const ROUND := [1.05, 2.62, -0.52, 4.19]      # where the four of you stand round the fire
const BENCH := Vector3(3.05, 0.0, 0.0)
const UNITS := {"potato": 2, "carrot": 2, "mushroom": 3, "apple": 2, "beet": 2}
const LOOSE := {"pea": 12, "corn": 12, "berry": 12, "lentil": 12}      # what comes out of a jar in pieces
const WET := {"milk": [0.045, "fbf8ef", 0.75], "cream": [0.018, "fbeccb", 0.45], "stock": [0.065, "d9a95e", 0.7], "water": [0.060, "b9d2da", 0.8], "sour": [0.02, "fdfbf4", 0.8], "mustard": [0.006, "d8ab3c", 0.35], "honey": [0.006, "e2a03c", 0.25], "oil": [0.01, "ecc24a", 0.5], "egg": [0.012, "f6c84a", 0.5], "flour": [0.010, "f8f1df", 0.5], "rye": [0.010, "cdb288", 0.5], "sugar": [0.008, "fdfbf8", 0.2], "oats": [0.014, "ead6a4", 0.5], "soda": [0.001, "ffffff", 0.05], "salt": [0.001, "ffffff", 0.02]}
const PROMPT := {"fillet": "Cut along the back", "scale": "Brush off the scales", "cube": "Cut it into pieces", "peel": "Peel", "cut": "Cut", "rub": "Sprinkle", "put": "In it goes", "stir": "Stir", "knead": "Knead", "whisk": "Whisk", "mash": "Mash", "shape": "Shape it", "stuff": "Tuck it in", "wrap": "Fold the paper", "thread": "On the skewer", "twist": "Wind it round", "press": "Something heavy on top", "cover": "Spread it", "pour": "Pour", "soak": "Into the brine", "lay": "Put it on a plate"}

class Act:
	var i := 0; var verb := ""; var what: Variant; var at := ""; var want := 1.0; var hit := 0.0; var names: Array = []; var t := 0.0; var st := {}; var units: Array = []; var over := false; var away := 0.0
	func done() -> bool: return hit >= want - 0.001
class Hand:
	var p: Player; var job: Job; var act: Act; var slot := 0; var F := Transform3D(); var to := Transform3D(); var there := false; var s := -1.0; var did := false; var tool: MeshInstance3D; var tool_name := ""; var left: MeshInstance3D; var left_name := ""; var press := false; var hold := false; var stick := Vector2.ZERO; var idle := 9.0; var unit := -1; var ang := 0.0; var k := 0.0; var eye := Vector3.ZERO; var mid := Vector3.ZERO; var gl := Vector3.INF; var gr := Vector3.INF; var stool: MeshInstance3D; var rest := 0.0; var still := 0.0; var wave := 0.0; var busy := 0.0
class Job:
	var id := ""; var at := "home"; var steps: Array = []; var need: Array = []; var ok: Array = []; var fish: Array = []; var food: Array = []; var by := {}; var how := {}; var items := {}; var vs := {}; var acts := {}; var high := 0.84; var to_high := 0.0; var heaps := 0; var built := false; var boards := {}; var props: Array[Node3D] = []; var old := 0.0; var col: Array = []
	func open() -> bool: return not ok.all(func(b: bool) -> bool: return b)
	func left() -> Array: return range(steps.size()).filter(func(i: int) -> bool: return not ok[i] and need[i].all(func(j: int) -> bool: return ok[j]))

var jobs := {}                   # where -> Job
var of := {}                     # player -> Hand
var gone: Array = []             # [player, how much of the kitchen they still see]
var dishes: Array = []            # dishes that are done: {"id", "by", "day", "at", "how", "fish"}
var book := {}                   # recipe -> {"n": how often, "day": first, "by": [who], "for": [who], "pic": number of a photo}
var known := {}                  # what somebody has taught you, or you have tasted
var plan := ""                   # what the shopping list is for
var been := false
var _flames: Array = []; var _low := 0.0; var rig := {}; var _rigs := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON
	for n in G.world.get_children(): if n is MeshInstance3D and (n as MeshInstance3D).material_override is ShaderMaterial and ((n as MeshInstance3D).material_override as ShaderMaterial).shader == preload("res://shaders/flame.gdshader"): _flames.append([n, (n as Node3D).scale])
func up(p: Player) -> bool: return of.has(p)
## Somebody took a picture in the kitchen, by the fire or at the long table: it gets pasted in beside the dish.
var shots := {}
func photo(p: Player, n: int) -> void:
	var at := "home" if House.room(p) == 1 else ("fire" if not House.here(p) and not Places.there(p) and G.flat(p.position).length() < 14.0 else ""); if at == "": return
	var id := ""
	if jobs.has(at) and (jobs[at] as Job).ok.has(true): id = jobs[at].id
	elif G.feast.tables.has(at): id = G.feast.tables[at].dish.id
	elif at == "fire" and G.feast.busy() and not G.feast.menu.is_empty(): id = G.feast.menu[0].id
	if id == "": return
	if book.has(id): book[id].pic = n
	else: shots[id] = n
func knows(id: String) -> bool: return id in Recipes.FIRST or known.has(id)

# ---------------------------------------------------------------- where is what
static func ground() -> float: return G.world.ground(0, 0)
## The place where something is done, seen by whoever does it: +z is towards them.
func frame(j: Job, place: String, slot: int) -> Transform3D:
	if j.at == "home":
		if place == "board": var b: Array = BOARDS[slot]; return Transform3D(Basis(Vector3.UP, b[1]), House.O + b[0])
		if place == "table": return Transform3D(Basis(Vector3.UP, [0.75, 0.25, 1.25, 1.75][slot] * PI), House.O + TABLE)
		return Transform3D(Basis(Vector3.UP, -PI / 2), House.O + KITCHEN[place])
	var y := ground(); var b := Vector3(BENCH.x, y + 0.55, 0)
	match place:
		"board": return Transform3D(Basis(Vector3.UP, 0.0 if slot % 2 == 0 else PI), b + Vector3([-0.66, -0.66, -0.16, -0.16][slot], 0, 0.15 if slot % 2 == 0 else -0.15))
		"bowl", "dish": return Transform3D(Basis(), b + Vector3(-0.14, 0, 0.13))
		"bowl2": return Transform3D(Basis(), b + Vector3(0.14, 0, 0.12))
		"table": return Transform3D(Basis(Vector3.UP, 0.0 if slot % 2 == 0 else PI), b + Vector3(0.35 + 0.37 * (slot / 2), 0, 0.17 if slot % 2 == 0 else -0.17))
		"smoke": return Transform3D(Basis(Vector3.UP, -PI / 2), Vector3(-2.45, y + 0.02, 0))
	var a: float = ROUND[slot]
	match place:
		"pot": return Transform3D(Basis(Vector3.UP, a), Vector3(0, y + j.high + 0.07, 0))
		"pan": a = ROUND[0]; return Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * 0.30, y + j.high + 0.014, cos(a) * 0.30))
		"oven", "ash": a = ROUND[0]; return Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * 0.74, y + 0.15, cos(a) * 0.74))
		"plank": a = ROUND[0] + 0.05; return Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * 0.86, y + 0.18, cos(a) * 0.86))
		"stick": return Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * 0.42, y + 0.45, cos(a) * 0.42))
	return Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * 0.40, y + j.high + 0.014, cos(a) * 0.40))
## Where the cook stands for it.
func stand(j: Job, place: String, slot: int) -> Transform3D:
	var F := frame(j, place, slot); var side := 0.0; var far := 0.56; var y := 0.0
	if j.at == "home":
		y = House.O.y + 0.40; if place in ["pan", "pot", "bowl", "bowl2", "dish"]: side = [0.0, -0.50, 0.50, -1.0][slot]; far = 0.66 if place in ["pan", "pot"] else 0.58
		if place == "oven": y = House.O.y; far = 0.66; side = [0.0, -0.52, 0.52, -1.02][slot]
		if place == "table": far = 1.10; y = House.O.y
	else:
		y = ground() + 0.22; var r := 1.33
		if place in ["board", "bowl", "bowl2", "dish", "table", "smoke"]: y = ground(); far = 0.52; side = [0.0, -0.5, 0.5, 1.0][slot] if place in ["bowl", "bowl2", "dish"] else 0.0
		elif place in ["pan", "oven", "ash", "plank"]: var a: float = ROUND[0] + [0.0, 0.46, -0.46, 0.92][slot]; return Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * r, y, cos(a) * r))
		else: var a: float = ROUND[slot]; return Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * r, y, cos(a) * r))
	var q := F * Vector3(side, 0, far); return Transform3D(F.basis, Vector3(q.x, y, q.z))
func heap(j: Job, i: int) -> Transform3D:
	if j.at == "home": return Transform3D(Basis(), House.O + HEAPS[i % HEAPS.size()])
	return Transform3D(Basis(), Vector3(BENCH.x + 0.35 + 0.24 * (i % 3), ground() + 0.55, 0.19 if i / 3 % 2 == 0 else -0.19))

# ---------------------------------------------------------------- beginning and ending
## What is missing from the shelf and the box for this dish.
static func missing(id: String) -> Array:
	var r := Recipes.of(id); var o := []; for k: String in r.need: if k != "water" and G.larder.have(k) < 1: o.append(k)
	if r.has("fish") and pick_fish(r.fish).is_empty(): o.append("fish")
	return o
## The one that suits it best; any other will do as well.
static func pick_fish(what: String) -> Dictionary:
	var best := {}; var most := -1.0
	for f: Dictionary in G.larder.fish: var fat: bool = Foods.FISH[Foods.kind(f.kind)][5]; var v := 1000.0 * int(what == "any" or (what == "fat") == fat) - absf(float(f.grams) - 450.0) * 0.1; if v > most or best.is_empty(): most = v; best = f
	return best
func begin(p: Player, at: String, id: String) -> bool:
	if jobs.has(at) and (jobs[at] as Job).open(): join(p, at); return true
	if not missing(id).is_empty() or not at in Recipes.of(id)["at"]: return false
	if jobs.has(at): _put_away(jobs[at])
	var j := Job.new(); j.id = id; j.at = at; j.steps = Recipes.of(id)["do"]; j.need = Recipes.order(j.steps); j.ok = j.steps.map(func(_s: Array) -> bool: return false)
	for k: String in Recipes.of(id).need: if k != "water" and G.larder.take(k): j.food.append(k)
	if Recipes.fishy(id): var f := pick_fish(Recipes.of(id).fish); G.larder.take_fish(f); j.fish.append(f)
	j.high = 0.66 if j.steps.any(func(s: Array) -> bool: return s.size() > 2 and s[2] is String and s[2] == "pot") else 0.84; jobs[at] = j; _build(j); been = true; join(p, at); G.main.save_game(); return true
func join(p: Player, at: String) -> void:
	if up(p) or not jobs.has(at): return
	var j: Job = jobs[at]; if not j.built: _build(j)
	var h := Hand.new(); h.p = p; h.job = j; var used := of.values().filter(func(o: Hand) -> bool: return o.job == j).map(func(o: Hand) -> int: return o.slot); h.slot = range(4).filter(func(i: int) -> bool: return not i in used)[0]
	p.mode = "cook"; p.vel = Vector3.ZERO; p.charge = -1.0; p.pack_t = -1.0; p.mug = 0.0; p.crouch = false; p.grounded = true; p.let_go(); of[p] = h; for i in range(gone.size() - 1, -1, -1): if gone[i][0] == p: h.k = gone[i][1]; gone.remove_at(i)
	if at == "home": h.stool = ware("stool")
	_next(h)
## Somebody steps back from the stove. Whatever they held goes back to where it belongs, and the rest of you go on.
func lose(p: Variant) -> void:
	if not of.has(p): return
	var h: Hand = of[p]; of.erase(p); _let_go(h); for n: Variant in [h.tool, h.left, h.stool]: if is_instance_valid(n): (n as Node).queue_free()
	if not is_instance_valid(p) or not p is Player: return
	var q := p as Player; q.grips = {}; gone.append([q, h.k, h.eye, h.mid]); if q.mode != "cook": return
	q.mode = "free"; q.vel = Vector3.ZERO; q.vy = 0.0
	if h.job.at == "home": q.position = House.push_out(Vector3(House.O.x + 5.66, House.O.y, clampf(q.position.z, House.O.z - 4.3, House.O.z - 0.9)), 0.27)
	else: var a := G.flat(q.position); var b := G.world.push_out(a.normalized() * maxf(a.length(), 1.55) if absf(a.z) > 0.3 or a.x < 1.6 else a + Vector3(0, 0, 0.5), 0.27); q.position = G.world.at(b.x, b.z)
	q.reset_physics_interpolation(); q.cam_yaw = q.yaw; q.cam_pitch = -0.25; q.let_go(); G.main.save_game()
func _let_go(h: Hand) -> void:
	if h.act: h.act.away = 0.0
	h.act = null; h.s = -1.0; h.unit = -1; h.there = false
func hands_at(j: Job) -> Array: return of.values().filter(func(h: Hand) -> bool: return h.job == j)
## The next thing to do for these hands: something nobody is at, and if there is nothing, something somebody is at.
func _next(h: Hand) -> void:
	_let_go(h); _tool(h, ""); _left(h, ""); var j := h.job; var l: Array = j.left(); if l.is_empty(): return
	var busy := func(i: int) -> int: return hands_at(j).filter(func(o: Hand) -> bool: return o != h and o.act and o.act.i == i).size()
	l.sort_custom(func(a: int, b: int) -> bool: return [busy.call(a) + int(_waits(j.steps[a][0])) * 0.5, a] < [busy.call(b) + int(_waits(j.steps[b][0])) * 0.5, b]); var i: int = l[0]
	if not j.acts.has(i): j.acts[i] = _start(j, i)
	h.act = j.acts[i]; var place := _place(j, h.act); if place == "board": _plank(j, h.slot)
	if place in ["pan", "pot"]: _v(j, place).lit = true
	if place in ["pan", "grate", "pot"] and not j.acts[i].st.has("moved") and absf(j.high - _hang(place)) > 0.05: j.to_high = _hang(place)      # somebody hangs the iron where it should be
	h.F = frame(j, place, h.slot); h.to = stand(j, place, h.slot); h.ang = 0.0; h.idle = 9.0; h.did = false; h.busy = 0.0
## How high the iron hangs for that: a pot sits low, and at the other height a fish of 2.5 cm is golden when it is done.
static func _hang(place: String) -> float: return 0.66 if place == "pot" else 0.84
## Does the fire do it, more than the hands?
static func _waits(verb: String) -> bool: return verb in ["simmer", "roast", "bake", "plank", "smoke"]
## Where somebody stands for that step.
func _place(j: Job, a: Act) -> String:
	match a.verb:
		"rub":
			if a.at == "embers": return "smoke"
			if a.at in ["pot", "pan", "dish"]: return a.at
			if a.at == "batter": return "pan"
			return j.items[a.at].at if j.items.has(a.at) and j.items[a.at].at in ["pan"] else "board"
		"put": return "pan" if a.at == "batter" else a.at
		"stuff", "thread", "twist", "wrap", "shape": return "board"
		"cover": return "dish"
		"pour", "fry": return "pan"
		"grill": return "grate"
		"toast": return "stick"
		"soak": return "bowl"
		"roast", "bake": return ("ash" if a.what in ["parcel", "potato"] else "oven") if j.at == "fire" else "oven"
		"lay": return "table"
	return a.at

# ---------------------------------------------------------------- every picture
## What somebody's buttons say. Called from Player.control.
func hands(p: Player, mv: Vector2) -> void:
	var h: Hand = of[p]; h.press = p.tap("interact") or h.press; h.hold = p.on("interact"); h.stick = mv; if mv.length() > 0.2 or h.hold: p.idle = 0.0
	if p.hit("jump") or p.hit("crouch"): lose(p)
func offer(p: Player) -> Array:
	var h: Hand = of[p]; var t := _says(h); return ["interact", t, Callable(), "jump", "Step back", Callable()] if t != "" else ["jump", "Step back", Callable()]
static func _warm(j: Job) -> Vector3: return Vector3(0.34, 0.24, 0.15) if j.at == "fire" else Vector3.ZERO
func step(dt: float) -> void:
	_t += dt; _step_fly(dt)
	for p: Variant in of.keys(): if not is_instance_valid(p) or not p in G.players or p.in_fight or p.mode != "cook" or G.main.state in ["title", "sleep"] or G.naughty.holds(p): lose(p)
	for j: Job in jobs.values():
		if not j.built: if G.eye_far(House.O + KITCHEN.pan if j.at == "home" else Vector3.ZERO) < 13.0: _build(j)
		if not j.built: continue
		fireside = _warm(j)
		var near := G.eye_far(House.O + KITCHEN.pan if j.at == "home" else Vector3.ZERO) < 14.0; var crew := hands_at(j)
		for v: Vessel in j.vs.values():
			if v.pan and not crew.is_empty(): v.pan.warm(dt * float(Heat.QUICK.pan), plate_heat(v.up, j.at == "fire", j.high) if v.lit else 20.0, 1.0 if not v.swim.is_empty() or v.level > 0.0 or j.items.values().any(func(it: Item) -> bool: return it.at == "pan") else 0.0)
			if v.broth and not crew.is_empty(): v.broth.cook(dt * float(Heat.QUICK.pot), 1.0 if v.lit else 0.0)
			_step_vessel(v, dt, near)
		if not crew.is_empty(): for a: Act in j.acts.values(): if not a.over: a.t += dt; _tick(j, a, dt)
		for h: Hand in crew: if of.has(h.p): _walk(h, dt); _work(h, dt)
		if j.to_high > 0.0: j.high = move_toward(j.high, j.to_high, dt * 0.25); if j.high == j.to_high: j.to_high = 0.0
		j.old = 0.0 if not crew.is_empty() else j.old + dt
	_rig(dt)
	for i in range(gone.size() - 1, -1, -1): if not is_instance_valid(gone[i][0]): gone.remove_at(i)
func _walk(h: Hand, dt: float) -> void:
	var p := h.p; if h.act == null: p.vel = Vector3.ZERO; return
	var d := h.to.origin - p.position; var flat := G.flat(d); h.still = h.still + dt if flat.length() > 0.05 else 0.0
	var yaw := atan2(h.to.basis.z.x, h.to.basis.z.z); var wheels := h.stool != null and h.to.origin.y > House.O.y + 0.2
	if flat.length() > 0.03 and h.still < 4.0:
		var v := minf(2.9 if wheels else 2.5, flat.length() * 7.0); var way := flat.normalized()
		if h.job.at == "fire" and not wheels: # round the fire, not through it
			var r := G.flat(p.position); var t := G.flat(h.to.origin); if r.length() < 1.6 and t.length() < 1.6: var turn := signf(r.cross(t).y); way = (Vector3.UP.cross(r.normalized()) * turn + r.normalized() * (1.36 - r.length()) * 3.0).normalized() if flat.length() > 0.5 else way
			elif flat.length() > 0.6 and absf(p.position.z) < 0.48 and absf(p.position.x - BENCH.x) < 1.3: way = Vector3(way.x * 0.3, 0, signf(p.position.z) if absf(p.position.z) > 0.02 else 1.0).normalized()
			elif flat.length() > 0.9 and signf(p.position.z) != signf(h.to.origin.z) and p.position.x > 1.5 and h.to.origin.x > 1.5: way = (Vector3(1.62, 0, clampf(p.position.z + signf(h.to.origin.z) * 0.5, -0.6, 0.6)) - G.flat(p.position)).normalized()
		p.vel = way * v; p.position += p.vel * dt; h.there = false; if not wheels: p._phase += v * dt / (Moves.kid.walk.metres * p.size)
		yaw = G.yaw_of(way) if flat.length() > 0.35 and not wheels else yaw
	else: p.position.x = h.to.origin.x; p.position.z = h.to.origin.z; p.vel = Vector3.ZERO; h.there = true
	p.position.y = G.damp(p.position.y, h.to.origin.y, 9.0, dt); p.yaw = G.damp_ang(p.yaw, yaw, 9.0, dt)
	if h.stool: h.stool.visible = wheels; h.stool.global_transform = Transform3D(Basis(Vector3.UP, p.yaw), Vector3(p.position.x, House.O.y, p.position.z))
func _work(h: Hand, dt: float) -> void:
	h.gl = Vector3.INF if h.act == null else h.gl; var a := h.act; h.idle += dt; h.wave = maxf(0.0, h.wave - dt); h.p.look_at_p = h.F * Vector3(0, 0.03, 0)
	if a == null: h.p.grips = {}; _tool(h, ""); _left(h, ""); h.press = false; _next(h); return
	if a.over: _next(h); return
	h.F = frame(h.job, _place(h.job, a), h.slot); var was := [h.gl, h.gr]; h.gl = Vector3.INF; h.gr = Vector3.INF; var lean := 0.10
	if h.there: call("_h_" + a.verb, h, a, dt)
	else: _tool(h, "") if not a.verb in ["put", "cover"] else null
	h.press = false; if not of.has(h.p) or h.act == null: return
	var g := {"lean": lean}; var n := 0; for q: Array in [["l", h.gl, was[0]], ["r", h.gr, was[1]]]:
		if (q[1] as Vector3) == Vector3.INF: continue
		var at: Vector3 = q[1] if (q[2] as Vector3) == Vector3.INF else (q[2] as Vector3).lerp(q[1], 1.0 - exp(-26.0 * dt)); g[q[0]] = at; n += 1; if q[0] == "l": h.gl = at
		else: h.gr = at
	h.rest = move_toward(h.rest, 1.0 if n > 0 else 0.0, dt * 6.0); g.k = h.rest; h.p.grips = g if n > 0 else {}
	if a.done() and h.s < 0.0 and not a.over: finish(h.job, a)
## A step is over: everything is where it will be for the next one, and everybody who was at it looks for something else.
func finish(j: Job, a: Act) -> void:
	a.over = true; j.ok[a.i] = true; fast = false; _finish(j, a); for h: Hand in hands_at(j): if h.act == a: j.by[h.p.kname] = int(j.by.get(h.p.kname, 0)) + 1
	if a.verb == "lay": _served(j)
	else: G.sfx.ui("point", -14.0, 1.1 + 0.03 * a.i)
	G.main.save_game()
## One stroke: press, or keep it down. Returns how far through it is, and calls `then` at the moment it bites.
func _stroke(h: Hand, dt: float, secs: float, bite: float, then: Callable) -> float:
	if h.s < 0.0:
		if h.press or h.hold and h.idle > 0.06: h.s = 0.0; h.did = false
		else: return 0.0
	h.s += dt / secs; if not h.did and h.s >= bite: h.did = true; then.call()
	if h.s >= 1.0: h.s = -1.0; h.idle = 0.0; return 1.0
	return h.s
## The stick, or the button held down: how far round the spoon has gone since the last picture.
func _circle(h: Hand, dt: float, speed := 4.2) -> float:
	var want := 0.0
	if h.stick.length() > 0.45: want = clampf(wrapf(atan2(h.stick.y, h.stick.x) - h.ang, -PI, PI) * 14.0, -10.0, 10.0)
	if h.hold and absf(want) < 0.6: want = speed
	h.busy = G.damp(h.busy, want, 9.0, dt); h.ang = wrapf(h.ang + h.busy * dt, -PI, PI); return h.busy * dt

# ---------------------------------------------------------------- tools
const LONG := {"spoon": 0.31, "longspoon": 0.68, "ladle": 0.31, "turner": 0.31, "longturner": 0.62, "whisk": 0.28, "masher": 0.28, "fork": 0.28, "brush": 0.24, "stick": 1.05, "skewer": 0.76}
func _tool(h: Hand, k: String) -> MeshInstance3D:
	if h.tool_name != k: if h.tool: h.tool.queue_free(); h.tool = null
	if h.tool_name != k: h.tool_name = k; if k != "": h.tool = ware(k); h.tool.visible = false
	return h.tool
func _left(h: Hand, k: String, own := true) -> MeshInstance3D:
	if h.left_name != k: if h.left: h.left.queue_free(); h.left = null
	if h.left_name != k: h.left_name = k; if k != "": h.left = ware(k) if own else put("g_" + k, Foods.whole.bind(k)); h.left.visible = false
	return h.left
func _pose(n: Node3D, xf: Transform3D) -> void:
	n.global_transform = xf; if not n.visible: n.visible = true; n.reset_physics_interpolation()
func _shoulder(h: Hand, right := true) -> Vector3: return h.p.position + Basis(Vector3.UP, h.p.yaw) * Vector3((0.185 if right else -0.185) * h.p.size, 0.70 * h.p.size, -0.05)
## A long tool whose tip is there, leaning towards the cook. The mitten takes it where the arm gets to.
func _long(h: Hand, k: String, tip: Vector3, lean := Vector3(0.16, 0.62, 0.55), roll := 0.0, right := true) -> MeshInstance3D:
	var n := _tool(h, k); var d := (h.F.basis * lean).normalized(); var x := (h.F.basis.x - d * h.F.basis.x.dot(d)).normalized(); _pose(n, Transform3D(Basis(x, d, x.cross(d)) * Basis(Vector3.UP, roll), tip))
	var s := _shoulder(h, right) - tip; var a := s.dot(d); var off := sqrt(maxf(0.0, s.length_squared() - a * a)); var g := tip + d * clampf(a + sqrt(maxf(0.0, 0.40 * 0.40 - off * off)), 0.10, LONG[k] - 0.03)
	if right: h.gr = g
	else: h.gl = g
	return n
func _L(h: Hand, x: float, y: float, z: float) -> Vector3: return h.F * Vector3(x, y, z)
## The empty hand lies on the edge of the board.
func _resting(h: Hand) -> void: h.gl = _L(h, -0.20, 0.05, 0.17)

# ---------------------------------------------------------------- the things on the board
func _bring(j: Job, id: String) -> Item:
	if j.items.has(id): return j.items[id]
	var it := item(id, j.fish[0] if id == "fish" and not j.fish.is_empty() else {}); j.items[id] = it; it.at = "board"; var from := Transform3D(Basis.from_scale(Vector3.ONE * 0.3), stand(j, "board", 0).origin + Vector3.UP * 0.5)
	if id == "fish": it.raw_(); var k: String = it.fish.get("kind", "white"); _part(it, "fish_%s" % Foods.kind(k), Foods.fish.bind(k)).global_transform = from
	elif Foods.ROOT.has(id): for i in UNITS.get(id, 1): _part(it, "g_" + id, Foods.whole.bind(id)).global_transform = from
	for m in it.mats: if Foods.ROOT.has(id) and id != "fish": m.set_shader_parameter("flesh", Foods.col(Foods.ROOT[id][3]))
	return it
static func _in_dish(i: int, n: int) -> Transform3D: var a := i * 2.4; var r := 0.058 * sqrt((i + 0.5) / n); return Transform3D(Basis.from_euler(Vector3(_rnd(i, 1) * 0.8 - 0.4, a, PI / 2 - 0.9 * _rnd(i, 2))), Vector3(cos(a) * r, 0.020 + 0.010 * (i % 4), sin(a) * r))
## Where each part lies, for the shape it has now.
func lay_out(j: Job, it: Item, F: Transform3D, secs := 0.45) -> void:
	var n := it.parts.size()
	match it.form:
		"whole", "peeled", "clean", "stuffed", "parcel", "ash", "loaf": for i in n: send(it.parts[i], F * Transform3D(Basis(), Vector3((i - (n - 1) * 0.5) * 0.135, 0.022, 0.0)), secs, 0.10, i * 0.08)
		"fillets": for i in n: send(it.parts[i], F * Transform3D(Basis(Vector3.UP, 0.05 - 0.1 * i), Vector3(-0.015 + 0.03 * i, 0.022, -0.058 + 0.118 * i)), secs, 0.06)
		"cakes", "twists": for i in n: send(it.parts[i], F * Transform3D(Basis(Vector3.RIGHT, 0.0 if it.form == "cakes" else -PI / 2), Vector3((i - (n - 1) * 0.5) * 0.098, 0.022, 0.0 if it.form == "cakes" else 0.08)), secs, 0.05)
		"slices", "cubes": # swept into a little dish
			if it.dish == null: it.dish = ware("scrap"); it.dish.global_transform = heap(j, j.heaps); it.dish.reset_physics_interpolation(); j.heaps += 1
			for i in n: send(it.parts[i], it.dish.global_transform * _in_dish(i, n), secs, 0.10, 0.02 * i)
	_tops(it, F)
func _tops(it: Item, _F: Transform3D) -> void: # what has been sprinkled on goes where the thing goes
	for n in it.on_top: if is_instance_valid(n) and n.get_parent() == self and not it.parts.is_empty(): var host: MeshInstance3D = it.parts[int(n.get_meta("host", 0)) % it.parts.size()]; remove_child(n); host.add_child(n); n.transform = n.get_meta("rel", Transform3D())
func _carry(it: Item, xf: Transform3D) -> void:
	if it.dish: _pose(it.dish, xf); for i in it.parts.size(): it.parts[i].global_transform = xf * _in_dish(i, it.parts.size())
func _slice_up(it: Item, unit := -1) -> void: # the whole ones become slices. All of them, or only number `unit`
	var q: Array = Foods.ROOT[it.id]; var new: Array[MeshInstance3D] = []; var mats: Array[ShaderMaterial] = []
	for u in it.parts.size():
		if unit >= 0 and u != unit: continue
		for i in int(q[4]): var m := Foods.skin(Color.WHITE, 1.0); var bare := it.form == "peeled"; var n := put("s_%s_%d%s" % [it.id, i, "b" if bare else ""], Foods.slice.bind(it.id, i, bare), m); n.global_transform = it.parts[u].global_transform * Transform3D(Basis(), Vector3((i - (q[4] - 1) * 0.5) * q[1] * 2.0 / q[4], q[0], 0)); n.reset_physics_interpolation(); new.append(n); mats.append(m)
	if unit < 0: _clear(it); it.parts = new; it.mats = mats; it.form = "slices"
	else: it.parts[unit].visible = false; it.spin += 1.0; it.bits.append([unit, new, mats])

# ---------------------------------------------------------------- what has to be done for each step, and how often
func _start(j: Job, i: int) -> Act:
	var s: Array = j.steps[i]; var a := Act.new(); a.i = i; a.verb = s[0]; a.what = s[1] if s.size() > 1 else ""; a.at = s[2] if s.size() > 2 else ""; if a.what is Array: a.names = a.what
	if (a.verb == "smoke" or a.at == "embers") and not j.boards.has("barrel"): var n := ware("smoker"); n.global_transform = frame(j, "smoke", 0); n.reset_physics_interpolation(); j.boards.barrel = n      # an old barrel without a bottom, over a shovel of embers
	match a.verb:
		"peel": _bring(j, a.what); a.units.resize(UNITS.get(a.what, 1)); a.units.fill(0); a.want = 4.0 * a.units.size()
		"cut":
			var it := _bring(j, a.what); if a.what == "fish": a.want = 6.0; it.at = "board"
			elif it.form == "ash": a.want = it.parts.size(); it.at = "board"
			else: a.units.resize(it.parts.size()); a.units.fill(0); a.want = float(Foods.ROOT[a.what][4] - 1) * a.units.size()
		"fillet": _bring(j, "fish"); a.want = 5.0
		"scale": _bring(j, "fish"); a.want = 5.0
		"cube": a.want = 5.0
		"rub": a.want = 3.0 * a.names.size()
		"put", "stuff": a.want = a.names.size()
		"stir": a.want = TAU * 6.0
		"whisk": a.want = TAU * 11.0
		"knead", "mash": a.want = 8.0
		"shape": a.want = 4.0
		"wrap", "press": a.want = 3.0
		"thread": a.want = 7.0
		"twist": a.want = 5.0
		"cover": a.want = 4.0
		"soak": a.want = 2.0
		"lay": a.want = 4.0
	var it_: Item = j.items.get(a.what) if a.what is String and j.items.has(a.what) else j.items.get(a.at); if it_ and it_.dish == null and it_.at == "board" and _place(j, a) == "board":
		var by: Array = hands_at(j).filter(func(h: Hand) -> bool: return h.act == null); a.st.slot = by[0].slot if not by.is_empty() else 0; var F := frame(j, "board", a.st.slot); lay_out(j, it_, F)
		for o: Item in j.items.values(): if o != it_ and o.at == "board" and o.dish == null and not o.parts.is_empty() and not j.acts.values().any(func(b: Act) -> bool: return not b.over and b.st.get("slot", -1) == a.st.slot and (b.what is String and b.what == o.id or b.at == o.id)): lay_out(j, o, F * Transform3D(Basis(), Vector3(0.0, -0.016, -0.245)), 0.35)      # one thing at a time on the board
	if a.verb == "wrap": var n := put("f_sheet", Foods.form.bind("sheet")); a.st.sheet = n; n.global_transform = frame(j, "board", a.st.get("slot", 0)) * Transform3D(Basis(), Vector3(0, 0.0215, 0))
	return a
func _board(j: Job, h: Hand, a: Act) -> Transform3D: return frame(j, "board", a.st.get("slot", h.slot))
## Two at one board: each has one of their own to work on, and if there is none left they say something nice.
func _unit(h: Hand, a: Act, per: int) -> int:
	if h.unit >= 0 and h.unit < a.units.size() and a.units[h.unit] < per: return h.unit
	h.unit = -1; for u in a.units.size(): if a.units[u] < per and not hands_at(h.job).any(func(o: Hand) -> bool: return o != h and o.act == a and o.unit == u): h.unit = u; break
	return h.unit
func _cheering(h: Hand) -> void:
	_tool(h, ""); _left(h, ""); h.s = -1.0; if h.press: h.p.cheer = 0.9; G.fx.emit(Fx.NOTE, h.p.head.global_position + Vector3(0.15, 0.3, 0), Vector3(0.1, 0.4, 0), 1.6, 0.14, 0, 0.4, 0, Color(1, 0.85, 0.5)); G.sfx.play("hum", h.p.position, -12.0, randf_range(0.95, 1.2))

func _h_peel(h: Hand, a: Act, dt: float) -> void:
	var it: Item = h.job.items[a.what]; var u := _unit(h, a, 4); if u < 0: _cheering(h); return
	var q: Array = Foods.ROOT[a.what]; var l: float = q[1]; var B := _board(h.job, h, a); h.F = B; var at := B * Vector3(0.0, 0.115, 0.05); var n := it.parts[u]; if flying(n): return
	var s := _stroke(h, dt, 0.46, 0.55, func() -> void:
		a.units[u] += 1; a.hit += 1.0; hear("peel", at); var c := put("curl", Foods.form.bind("curl"), Foods.skin(Foods.col(q[2]))); _prop(h.job, c); c.global_transform = Transform3D(B.basis, at + B.basis * Vector3(l * 0.3, -0.02, 0)); send(c, heap_scraps(h.job) * Transform3D(Basis(Vector3.UP, _rnd(int(a.hit)) * 6.0), Vector3((_rnd(int(a.hit), 1) - 0.5) * 0.08, 0.016 + 0.004 * a.hit, (_rnd(int(a.hit), 2) - 0.5) * 0.08)), 0.5, 0.05))
	var k := clampf((a.units[u] + (smoothstep(0.1, 0.55, s) if s > 0.0 and not h.did else 0.0)) / 4.0, 0.0, 1.0); it.mats[u].set_shader_parameter("bare", k); var turn := B.basis * Basis(Vector3.RIGHT, k * TAU)
	_pose(n, Transform3D(turn, at - turn * Vector3(0, q[0], 0))); h.gl = at + B.basis * Vector3(-l - 0.015, 0.0, 0.01)
	var x := lerpf(-l * 0.8, l * 0.9, smoothstep(0.05, 0.65, s)) if s > 0.0 else -l * 0.5; var t := _tool(h, "peeler"); _pose(t, Transform3D(B.basis, at + B.basis * Vector3(x, q[0] + 0.004 + (0.03 if s <= 0.0 or s > 0.65 else 0.0), 0.02))); h.gr = t.global_transform * Vector3(0, 0.01, 0.07)
	if a.units[u] >= 4: h.unit = -1; send(n, B * Transform3D(Basis(), Vector3((u - (it.parts.size() - 1) * 0.5) * 0.135, 0.022, -0.02)), 0.3, 0.02)
func heap_scraps(j: Job) -> Transform3D: # one dish for what nobody eats. The hens do, or the stock pot
	if j.vs.has("scraps"): return (j.vs.scraps as Vessel).node.global_transform
	var v := Vessel.new(); v.place = "scraps"; v.node = ware("scrap"); j.vs.scraps = v; v.node.global_transform = Transform3D(Basis(), House.O + Vector3(6.62, 0.95, -4.48)) if j.at == "home" else Transform3D(Basis(), Vector3(BENCH.x - 0.34, ground() + 0.55, -0.20)); v.node.reset_physics_interpolation(); return v.node.global_transform
func _prop(j: Job, n: Node3D) -> Node3D: j.props.append(n); return n

func _h_cut(h: Hand, a: Act, dt: float) -> void:
	var it: Item = h.job.items[a.what]; var B := _board(h.job, h, a); h.F = B; var t := _tool(h, "knife"); if a.what == "fish" or it.form == "ash": _h_cut_soft(h, a, dt, it, B, t); return
	var q: Array = Foods.ROOT[a.what]; var n: int = q[4]; var u := _unit(h, a, n - 1); if u < 0: _cheering(h); return
	if flying(it.parts[u]): return
	var l: float = q[1]; var w := l * 2.0 / n; var row: Array = []; for e: Array in it.bits: if e[0] == u: row = e[1]
	if row.is_empty(): _slice_up(it, u); return
	var ox: float = (u - (it.parts.size() - 1) * 0.5) * 0.135; var c: int = a.units[u]; var i := n - 1 - c      # from the right
	var s := _stroke(h, dt, 0.30, 0.42, func() -> void:
		a.units[u] += 1; a.hit += 1.0; hear("chop", B.origin); var k: MeshInstance3D = row[i]; send(k, B * Transform3D(Basis(Vector3.BACK, -PI / 2 + 0.12 * _rnd(i)), Vector3(ox + l + 0.012 + 0.018 * (n - 1 - i) * 0.6, 0.022 + w * 0.5 + 0.004 * (c % 2), 0.02 * (_rnd(i, 4) - 0.5))), 0.16, 0.012); G.fx.emit(Fx.CLUMP, k.global_position, Vector3(randf_range(-0.2, 0.3), 0.4, randf_range(-0.2, 0.2)), 0.35, 0.008, 4.0, 0.6, 0.0, Foods.col(q[3])); _prise(row, B, ox, i, q, w))
	var x := ox + (i - (n - 1) * 0.5) * w - w * 0.5; var y: float = 0.022 + lerpf(q[0] * 2.0 + 0.035, 0.001, smoothstep(0.0, 0.42, s) if s > 0.0 else 0.0) if not h.did or h.s < 0.0 else 0.022 + (q[0] * 2.0 + 0.035) * smoothstep(0.55, 1.0, s)
	_pose(t, Transform3D(B.basis * Basis(Vector3.RIGHT, 0.10 - 0.16 * s), B * Vector3(x, y, 0.0))); h.gr = t.global_transform * Vector3(0, 0.026, 0.10); h.gl = B * Vector3(maxf(ox - l * 0.7, x - 0.055), 0.022 + q[0] * 1.5, 0.045)
	if a.units[u] >= n - 1: h.unit = -1
func _prise(_row: Array, _B: Transform3D, _ox: float, _i: int, _q: Array, _w: float) -> void: pass
func _h_cut_soft(h: Hand, a: Act, dt: float, it: Item, B: Transform3D, t: MeshInstance3D) -> void: # a cured fillet in thin slices; a hot potato with a cross in it
	var i := int(a.hit); var ash := it.form == "ash"; var n := it.parts.size(); var s := _stroke(h, dt, 0.55, 0.5, func() -> void:
		a.hit += 1.0; hear("slice", B.origin); if ash: var k := it.parts[i]; k.visible = false; var o := put("f_potato_open", Foods.form.bind("potato_open"), Foods.skin(Color.WHITE)); o.global_transform = k.global_transform; it.on_top.append(o); _puff(o.global_position, 7); hear("flakes", o.global_position)
		else: it.parts[0].global_transform = it.parts[0].global_transform * Transform3D(Basis().scaled(Vector3(0.90, 1, 1)), Vector3(0.006, 0, 0)))
	var p := B * (Vector3((i - (n - 1) * 0.5) * 0.135, 0.06, 0) if ash else Vector3(0.10 - i * 0.03, 0.035, -0.03)); _pose(t, Transform3D(B.basis * Basis(Vector3.UP, -0.4) * Basis(Vector3.RIGHT, 0.2), p + Vector3.UP * (0.07 * (1.0 - smoothstep(0.0, 0.5, s)) if not h.did else 0.07 * smoothstep(0.5, 1.0, s)))); h.gr = t.global_transform * Vector3(0, 0.026, 0.10); h.gl = B * Vector3(-0.13, 0.06, 0.05)
func _puff(p: Vector3, n := 5, much := 0.5) -> void: for i in n: G.fx.emit(Fx.SMOKE, p + Fx.rnd(0.03), Vector3(randf_range(-0.08, 0.08), randf_range(0.25, 0.5), randf_range(-0.08, 0.08)), randf_range(1.0, 1.7), 0.05, -0.05, 0.5, 0.18, Color(1, 1, 1, much))

## Along the back, over the bones, turn it, and the same again. Head and bones go to one side: tomorrow they are soup.
func _h_fillet(h: Hand, a: Act, dt: float) -> void:
	var it: Item = h.job.items.fish; var B := _board(h.job, h, a); h.F = B; var t := _tool(h, "knife"); if flying(it.parts[0]): return
	if not a.st.has("open"): _open_fish(h.job, it, a, B)
	var l := 0.34; var i := int(a.hit); var st: Dictionary = a.st; var s := _stroke(h, dt, [0.6, 0.95, 0.55, 0.95, 0.6][mini(i, 4)], 0.85 if i in [1, 3] else 0.5, func() -> void: a.hit += 1.0; hear(["slice", "slice", "turn", "slice", "plate"][i], B.origin))
	var k := smoothstep(0.0, 0.85, s) if s > 0.0 and not (h.did and i in [1, 3]) else 0.0; var y := 0.022; var p := Vector3(-l * 0.26, y + 0.07, 0.0); var flat := 0.0; var bones: MeshInstance3D = st.bones; var head: MeshInstance3D = st.head
	match i:
		0: p = Vector3(-l * 0.27, y + lerpf(0.09, 0.012, smoothstep(0.0, 0.5, s)), 0.0); if h.did: p.y = y + 0.05
		1, 3: # the long one. What has been cut already leans open like a page
			p = Vector3(lerpf(-l * 0.25, l * 0.34, k), y + 0.030, -0.030); flat = 1.0; _page(st, 0 if i == 1 else 1, B, k * 0.55)
		2: p = Vector3(0.0, y + 0.10, 0.10)
		4: p = Vector3(0.10, y + 0.09, 0.08)
	if i == 2: bones.global_transform = B * Transform3D(Basis(Vector3.RIGHT, PI * k), Vector3(0, y + 0.02 * k + 0.09 * sin(k * PI), 0)); head.global_transform = bones.global_transform * Transform3D(Basis(), Vector3(-0.014, 0, 0)); (st.pages[1] as Node3D).global_transform = B * Transform3D(Basis(Vector3.RIGHT, PI * (k - 1.0)), Vector3(0, y + 0.04 * k + 0.09 * sin(k * PI), 0)) * Transform3D(Basis(Vector3.RIGHT, PI), Vector3.ZERO)
	if h.did and i != int(a.hit):
		match int(a.hit):
			1: send(head, B * Transform3D(Basis(Vector3.UP, 0.10), Vector3(-0.016, y, 0)), 0.2)
			2: _page_over(st, 0, B)
			4: _page_over(st, 1, B)
			5: var S := heap_scraps(h.job); for n: MeshInstance3D in [head, bones]: send(n, S * Transform3D(Basis(Vector3.UP, 0.8).scaled(Vector3.ONE * 0.62), Vector3(0.0, 0.02, 0)), 0.5, 0.14); _prop(h.job, n)
	var b := B.basis * Basis(Vector3.BACK, flat * 1.35) * Basis(Vector3.UP, flat * 0.25); _pose(t, Transform3D(b, B * p)); h.gr = t.global_transform * Vector3(0, 0.026, 0.10); h.gl = B * Vector3(-l * 0.33 if i != 2 else -0.05, y + 0.065, 0.02)
func _open_fish(j: Job, it: Item, a: Act, B: Transform3D) -> void:
	var k := Foods.kind(it.fish.get("kind", "white")); _clear(it); var y := Transform3D(Basis(), Vector3(0, 0.022, 0)); a.st.open = true; a.st.head = put("head_" + k, Foods.fish.bind(k, 0.34, "head"), Foods.skin()); a.st.bones = put("bones_" + k, Foods.fish.bind(k, 0.34, "bones"), Foods.skin()); a.st.pages = []
	for n: MeshInstance3D in [a.st.head, a.st.bones]: n.global_transform = B * y; n.reset_physics_interpolation(); _prop(j, n)
	for i in 2: var n := _part(it, "fillet_" + k, Foods.fillet.bind(k), Foods.raw_of(k), 0.0); a.st.pages.append(n); n.global_transform = B * Transform3D(Basis(Vector3.RIGHT, PI if i == 0 else 0.0), Vector3(0.02, 0.022 + (0.046 if i == 0 else 0.004), 0)); n.reset_physics_interpolation()
	it.form = "fillets"
func _page(st: Dictionary, i: int, B: Transform3D, open: float) -> void: (st.pages[i] as Node3D).global_transform = B * Transform3D(Basis(Vector3.RIGHT, PI + open * 1.6), Vector3(0.02, 0.022 + 0.046 + 0.035 * open, 0.035 * open))
func _page_over(st: Dictionary, i: int, B: Transform3D) -> void: send(st.pages[i], B * Transform3D(Basis(Vector3.UP, 0.05 - 0.1 * i), Vector3(-0.015 + 0.03 * i, 0.022, -0.100 + 0.20 * i)), 0.4, 0.05)
func _h_scale(h: Hand, a: Act, dt: float) -> void: # with the back of the knife, from the tail to the head, and then a splash of water
	var it: Item = h.job.items.fish; var B := _board(h.job, h, a); h.F = B; if flying(it.parts[0]): return
	var wash := a.hit >= 4.0; var s := _stroke(h, dt, 0.55 if not wash else 1.0, 0.5, func() -> void: a.hit += 1.0; hear("peel" if not wash else "pour", B.origin, 0.0, 1.2))
	if wash:
		_tool(h, ""); var c := _left(h, "jug"); _pose(c, Transform3D(B.basis * Basis(Vector3.BACK, lerpf(0.0, 1.0, sin(minf(s, 1.0) * PI))), B * Vector3(-0.10 + 0.20 * s, 0.17, 0.02))); h.gl = c.global_transform * Vector3(0, 0.04, 0.05); h.gr = B * Vector3(0.12, 0.06, 0.06)
		if s > 0.1 and s < 0.9: for i in 2: G.fx.emit(Fx.CLUMP, c.global_transform * Vector3(-0.03, 0.10, 0), Vector3(randf_range(-0.1, 0.1), -0.5, randf_range(-0.1, 0.1)), 0.4, 0.012, 6.0, 0.4, 0.0, Color(0.75, 0.9, 1.0, 0.9)); it.tint("wet", 1.0)
		return
	var x := lerpf(0.13, -0.09, smoothstep(0.05, 0.8, s)) if s > 0.0 else 0.13; var t := _tool(h, "knife"); _pose(t, Transform3D(B.basis * Basis(Vector3.BACK, -2.2), B * Vector3(x, 0.072, 0.0))); h.gr = t.global_transform * Vector3(0, 0.026, 0.10); h.gl = B * Vector3(0.15, 0.06, 0.03)
	if s > 0.1 and s < 0.8: for i in 2: G.fx.emit(Fx.SPARK, B * Vector3(x + randf() * 0.05, 0.07, randf_range(-0.03, 0.03)), Vector3(randf_range(-0.3, 0.5), randf_range(0.3, 0.7), randf_range(-0.3, 0.3)), 0.5, 0.02, 3.0, 0.6, 0.0, Color(0.85, 0.95, 1.0))
func _h_cube(h: Hand, a: Act, dt: float) -> void:
	var it: Item = h.job.items.fish; var B := _board(h.job, h, a); h.F = B; var i := int(a.hit); var s := _stroke(h, dt, 0.34, 0.45, func() -> void: a.hit += 1.0; hear("chop", B.origin); if it.form == "fillets": for q in 2: it.parts[q].global_transform = it.parts[q].global_transform.translated_local(Vector3(0.0, 0, 0)))
	var x := 0.09 - i * 0.042; var y := 0.022 + (0.07 * (1.0 - smoothstep(0.0, 0.45, s)) if not h.did or h.s < 0.0 else 0.07 * smoothstep(0.5, 1.0, s)); var t := _tool(h, "knife"); _pose(t, Transform3D(B.basis, B * Vector3(x, y, 0.02))); h.gr = t.global_transform * Vector3(0, 0.026, 0.10); h.gl = B * Vector3(x - 0.07, 0.055, 0.05)
	if h.did and a.hit > i: for q in 2: _nick(B * Vector3(x, 0.046, -0.058 + 0.118 * q), h.job)
func _nick(p: Vector3, j: Job) -> void: # the gap where the knife went through
	var m := put("nick", func() -> MK: return MK.new().box(Transform3D(), Vector3(0.0035, 0.014, 0.045), 0.001, Color("d8b8a4")), null); m.global_position = p; m.basis = frame(j, "board", 0).basis; m.set_meta("nick", true); _prop(j, m)

# ---------------------------------------------------------------- a pinch of this, and in it goes
const BRUSHED := ["oil", "honey", "mustard", "butter"]; const GREEN := ["dill", "thyme", "parsley", "chive", "bay", "juniper"]
func _v(j: Job, place: String) -> Vessel:
	if j.vs.has(place): return j.vs[place]
	if place in ["pan", "pot", "bowl", "bowl2", "dish"]: j.vs[place] = vessel(place, frame(j, place, 0), j.at == "fire"); return j.vs[place]
	return null
func _hit_spot(j: Job, a: Act, h: Hand) -> Vector3: # where a pinch is meant to land
	if a.at == "embers": return frame(j, "smoke", 0) * Vector3(0, 0.62, 0)
	if j.vs.has(a.at): var v: Vessel = j.vs[a.at]; return v.node.global_transform * Vector3(0, v.floor_ + v.level + 0.02, 0)
	if j.items.has(a.at) and (j.items[a.at] as Item).at == "pan" and j.vs.has("pan"): return (j.vs.pan as Vessel).node.global_transform * Vector3(0, 0.03, 0)
	return _board(j, h, a) * Vector3(0, 0.05, 0)
func _h_rub(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; if j.items.has(a.at) and (j.items[a.at] as Item).at == "board": h.F = _board(j, h, a)
	var i := mini(int(a.hit) / 3, a.names.size() - 1); var id: String = a.names[i]; var at := _hit_spot(j, a, h); var side := 0.07 * sin(a.hit * 2.1 + h.slot); var brush: bool = id in BRUSHED
	var s := _stroke(h, dt, 0.5 if not brush else 0.6, 0.45, func() -> void: a.hit += 1.0; hear("pinch", at); _sprinkle(j, a, id, int(a.hit)))
	_left(h, id, false); if h.left: _pose(h.left, Transform3D(h.F.basis, at + h.F.basis * Vector3(-0.27, -0.03, 0.05))); h.gl = h.left.global_position + h.F.basis * Vector3(0.0, 0.06, 0.03)
	if brush: _long(h, "brush", at + h.F.basis * Vector3(lerpf(-0.09, 0.09, s) if s > 0.0 else -0.16, 0.0 if s > 0.0 else 0.06, side * 0.4), Vector3(0.25, 0.7, 0.5)); return
	_tool(h, ""); h.gr = at + h.F.basis * Vector3(side + 0.02, 0.135 + 0.012 * sin(s * TAU * 3.0), 0.03)
	if s > 0.1 and s < 0.85 and randf() < 0.75: for k in 2: G.fx.emit(Fx.CLUMP, h.gr + Vector3(randf_range(-0.02, 0.02), -0.055, randf_range(-0.02, 0.02)), Vector3(randf_range(-0.06, 0.06), -0.25, randf_range(-0.06, 0.06)), 0.34, 0.007, 3.0, 0.3, 0.0, _dust(id))
static func _dust(id: String) -> Color: return Color({"dill": "6fa84a", "thyme": "6a8a52", "parsley": "4f9a3f", "chive": "6fb04e", "bay": "58784a", "pepper": "3a3238", "oats": "ecd6a0", "crumbs": "dca860", "cheese": "f4cc5a", "juniper": "4a4f86", "cinnamon": "a5623a", "rye": "cdb288"}.get(id, "ffffff"))
func _sprinkle(j: Job, a: Act, id: String, n: int) -> void:
	if a.at == "embers": G.fx.sparkle(_hit_spot(j, a, null), 6, Color("ffb35c")); return
	if j.vs.has(a.at) and not j.items.has(a.at): var v: Vessel = j.vs[a.at]; var m := put("pinch_" + id, Foods.pinch.bind(id), Foods.skin()); m.global_position = v.node.global_position + Vector3.UP * 0.15; float_(v, m, 40 + n, 0.25, 0.0); return
	if not j.items.has(a.at): return
	var it: Item = j.items[a.at]; if it.parts.is_empty(): return
	var host := n % it.parts.size(); var thick := 0.03; match it.form:
		"fillets": thick = 0.014 + 0.0055 * float(Foods.FISH[Foods.kind(it.fish.get("kind", "white"))][1])
		"clean", "stuffed", "whole": thick = 0.041
		"cakes": thick = 0.028
		"ash": thick = 0.070
		"pancake": thick = 0.016
		"skewer": thick = 0.02
	if not it.on_top.is_empty() and it.form == "ash" and host < it.on_top.size() and a.names.find(id) >= 0: pass
	var s := 1.0 if not id in ["flour", "oats", "crumbs"] else 1.12; var m := put("pinch_" + id, Foods.pinch.bind(id), Foods.skin()); remove_child(m); it.parts[host].add_child(m); m.transform = Transform3D(Basis(Vector3.UP, PI * (n % 2)).scaled(Vector3(s * (0.62 if it.form in ["cakes", "ash"] else 1.0), 1, s)), Vector3(0.02 * ((n % 3) - 1), thick, 0.0)); m.set_meta("host", host); it.on_top.append(m)
	if it.form == "ash": it.parts[host].visible = true
	if id == "salt": j.how.salt = true

func _h_put(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var place := a.at if a.at != "batter" else "pan"; var v := _v(j, place); var i := int(a.hit); var id: String = a.names[mini(i, a.names.size() - 1)]; h.F = frame(j, place, h.slot); var C := v.node.global_transform.origin; var b := h.F.basis
	var rim := C + b * Vector3(0.10, 0.26 if place == "pot" else 0.17, minf(0.20, v.r * 0.8)); _tool(h, ""); var it: Item = j.items.get(id); var own := it != null and it.dish != null; var poured: bool = id in WET and not id in ["egg"]
	var s := _stroke(h, dt, 1.05 if poured else 0.75, 0.45, func() -> void: a.hit += 1.0; hear("pour" if poured and not id in ["flour", "salt", "sugar", "oats", "soda", "rye"] else "drop_in", C); _into(j, v, id, rim + b * Vector3(-0.07, 0, -0.05)))
	var tip := sin(clampf(s, 0.0, 1.0) * PI); var xf := Transform3D(b * Basis(Vector3.BACK, tip * 1.9), rim + b * Vector3(0.04 * (1.0 - tip), 0.03 * tip, 0.04 * (1.0 - tip)))
	if own: _left(h, ""); _carry(it, Transform3D(b * Basis(Vector3.BACK, tip * 1.3), xf.origin)); h.gr = xf.origin + b * Vector3(0.09, 0.02, 0.03); h.gl = xf.origin + b * Vector3(-0.06, 0.02, 0.07); return
	var what := id if id != "water" else ""; var n := _left(h, "jug") if id == "water" else _left(h, what, false)
	if s < 0.0 or a.hit > i and h.s < 0.0: return
	if id == "butter" and h.did: _left(h, ""); h.gr = C + b * Vector3(0.05, 0.22, 0.12); return
	_pose(n, Transform3D(xf.basis, xf.origin)); h.gr = xf.origin + xf.basis * Vector3(0.0, 0.06, 0.035)
	if poured and s > 0.25 and s < 0.8: var dry: bool = id in ["flour", "salt", "sugar", "oats", "soda", "rye"]; for k in 3: G.fx.emit(Fx.CLUMP if not dry else Fx.POWDER, xf.origin + xf.basis * Vector3(0, 0.15, 0) + Fx.rnd(0.006), Vector3(0, -0.35, 0), 0.30, 0.012 if not dry else 0.035, 5.0 if not dry else 1.2, 0.3, 0.0, Color(Color(WET[id][1] as String), 0.95))
## What goes in, goes in: the same when it is done by hand and when a dish is put back together in the morning.
func _into(j: Job, v: Vessel, id: String, from: Vector3) -> void:
	var it: Item = j.items.get(id); var n0 := v.swim.size()
	if v.place == "pan" and id == "berry" and j.items.has("batter"):
		for i in 7: _sprinkle_piece(j, id, i)
	elif it and it.form in ["slices", "cubes"]:
		if it.dish: it.dish.queue_free(); it.dish = null
		for i in it.parts.size(): float_(v, it.parts[i], n0 + i)
		it.at = v.place
	elif LOOSE.has(id):
		it = item(id); j.items[id] = it; it.at = v.place; it.form = "slices"
		for i in int(LOOSE[id]): var n := _part(it, "p_" + id, Foods.piece.bind(id)); n.global_position = from + Fx.rnd(0.01) if not fast else from; float_(v, n, n0 + i)
	elif id in GREEN:
		for i in 2: var m := put("pinch_" + id, Foods.pinch.bind(id), Foods.skin()); m.global_position = from; float_(v, m, n0 + i, 0.3, 0.02)
	elif id == "butter":
		if v.pan:
			v.pan.butter(); if v.more.is_empty(): var d := put("f_fat", Foods.form.bind("fat"), Foods.skin(Color.WHITE, 1.0, false)); d.scale = Vector3.ONE * 0.05; v.more.append(d)
		var m := put("f_pat", Foods.form.bind("pat"), Foods.skin()); m.global_position = from; v.swim.append({"n": m, "a": 0.6 * n0, "r": 0.03, "b": 0.0, "in": fast, "tilt": Vector3(0, 0.4, -PI / 2), "lie": 0.0, "melt": 1.0}); var q: Dictionary = v.swim.back(); if not fast: send(m, _swim_at(v, q), 0.35, 0.02, 0.0, func() -> void: q["in"] = true)
	if v.place == "pan" and v.pan and id in ["stock", "milk"]: fill(v, 0.012, Color(WET[id][1] as String), 0.6)
	elif WET.has(id): var q: Array = WET[id]; fill(v, q[0] * (1.0 if v.place != "pot" or v.r < 0.2 else 1.35), Color(q[1] as String), q[2])
	elif id == "beet": fill(v, 0.0, Color("a8254e"), 0.5)
	if id == "juniper" or id == "bay": pass
func _sprinkle_piece(j: Job, id: String, i: int) -> void:
	var it: Item = j.items.batter; var n := put("p_" + id, Foods.piece.bind(id), Foods.skin()); remove_child(n); it.parts[0].add_child(n); n.set_meta("host", 0); n.position = Vector3(cos(i * 2.4) * 0.016 * (i + 1) * 0.8, 0.018, sin(i * 2.4) * 0.016 * (i + 1) * 0.8); it.on_top.append(n)

# ---------------------------------------------------------------- spoons, fists and whisks
func _h_stir(h: Hand, a: Act, dt: float) -> void:
	var v := _v(h.job, a.at if a.at != "cakes" else "pot"); var d := _circle(h, dt); a.hit = minf(a.want, a.hit + absf(d)); _spoon(h, v, d, dt); _warm_look(h.job, v)
func _spoon(h: Hand, v: Vessel, d: float, dt: float) -> void:
	var big := v.r > 0.2; h.F = Transform3D(h.F.basis, v.node.global_position); var r := v.r * (0.62 if not big else 0.5); var out := 0.45 if big else 0.0; var c := Vector3(cos(h.ang) * r, v.floor_ + 0.012 + 0.2 * maxf(0.0, v.level - 0.03), sin(h.ang) * r * 0.85 + out * v.r)
	_long(h, "longspoon" if big else "spoon", v.node.global_position + h.F.basis * c, Vector3(0.10 - c.x * 0.6, 0.85, 0.42 - c.z * 0.5)); h.gl = v.node.global_position + h.F.basis * (Vector3(-0.185, 0.14, 0.05) if v.place == "pot" and not big else (Vector3(-0.15, 0.09, 0.05) if v.place == "bowl" else Vector3(-0.16, 0.10, 0.24)))
	v.turn = G.damp(v.turn, d / maxf(dt, 0.001) * 0.55, 5.0, dt); if v.broth and absf(d) > 0.001: v.broth.stir()
	h.wave += absf(d); if h.wave > 3.1: h.wave = 0.0; hear("stir", v.node.global_position, 0.0, randf_range(0.9, 1.1))
func _warm_look(j: Job, v: Vessel) -> void: # onions go glassy, leeks go soft and bright
	for q: Dictionary in v.swim: if is_instance_valid(q.n) and q.n.material_override is ShaderMaterial and q.has("melt") == false: (q.n.material_override as ShaderMaterial).set_shader_parameter("wet", 0.8 if v.level > 0.01 else 0.3)
func _h_whisk(h: Hand, a: Act, dt: float) -> void:
	var v := _v(h.job, a.at); var d := _circle(h, dt, 9.0); a.hit = minf(a.want, a.hit + absf(d)); h.F = Transform3D(h.F.basis, v.node.global_position); _long(h, "whisk", v.node.global_position + h.F.basis * Vector3(cos(h.ang) * 0.05, 0.022, sin(h.ang) * 0.04), Vector3(0.2, 0.8, 0.35)); h.gl = v.node.global_position + h.F.basis * Vector3(-0.15, 0.09, 0.05)
	v.turn = G.damp(v.turn, d / maxf(dt, 0.001) * 0.7, 5.0, dt); var u := a.hit / a.want; if a.what == "sauce": v.col = v.col.lerp(Color("e2b850"), dt * u * 2.0)
	else: v.col = v.col.lerp(Color("fbe9b4"), dt * u * 1.5)
	h.wave += absf(d); if h.wave > 2.4: h.wave = 0.0; hear("stir", v.node.global_position, 2.0, 1.5)
func _h_knead(h: Hand, a: Act, dt: float) -> void:
	var v := _v(h.job, a.at); h.F = Transform3D(h.F.basis, v.node.global_position); _tool(h, ""); _left(h, ""); var s := _stroke(h, dt, 0.55, 0.45, func() -> void: a.hit += 1.0; hear("knead", v.node.global_position, 0.0, 0.9 + 0.05 * (int(a.hit) % 3)); _knead_look(h.job, v, a); G.fx.emit(Fx.POWDER, v.node.global_position + Vector3.UP * 0.10, Vector3(randf_range(-0.2, 0.2), 0.25, randf_range(-0.2, 0.2)), 0.6, 0.06, 0.4, 1.0, 0.10, Color(1, 0.97, 0.9, 0.6)))
	var d := sin(minf(1.0, s) * PI); var c := v.node.global_position; h.gr = c + h.F.basis * Vector3(0.055, 0.135 - 0.055 * d, 0.015 - 0.03 * d); h.gl = c + h.F.basis * Vector3(-0.055, 0.135 - 0.055 * (d if a.what == "dough" else sin(clampf(s - 0.18, 0.0, 1.0) * PI)), 0.015 - 0.03 * d); v.bob += d * dt * 3.0
	if v.mash: v.mash.scale = Vector3(1.0 + 0.10 * d, 1.0 - 0.22 * d, 1.0 + 0.10 * d) * (0.6 + 0.4 * a.hit / a.want)
func _knead_look(j: Job, v: Vessel, a: Act) -> void:
	if v.mash and v.mash.get_meta("f", "") != a.what: v.mash.queue_free(); v.mash = null
	if v.mash == null: v.mash_mat = Foods.skin(Color.WHITE, 1.0); v.mash = put("f_" + str(a.what), Foods.form.bind("dough" if a.what == "dough" else "crumbs"), v.mash_mat); v.mash.set_meta("f", a.what); if a.what == "dough" and "rye" in j.food: v.mash_mat.set_shader_parameter("raw", Color(0.88, 0.76, 0.62)); v.mash_mat.set_shader_parameter("done", 0.0)
	v.level = 0.045 * (1.0 - a.hit / a.want); _surface(v); if a.done(): v.level = 0.0; _surface(v); v.turn = 0.0
func _h_mash(h: Hand, a: Act, dt: float) -> void:
	var v := _v(h.job, a.at); h.F = Transform3D(h.F.basis, v.node.global_position); if not a.st.has("drained"): a.st.drained = true; if a.what == "potato": v.level = 0.0; _surface(v); _puff(v.node.global_position + Vector3.UP * 0.15, 14, 0.7); hear("pour", v.node.global_position)
	var s := _stroke(h, dt, 0.5, 0.45, func() -> void: a.hit += 1.0; hear("knead", v.node.global_position, -2.0, 1.2); _mash_look(h.job, v, a, a.hit / a.want))
	var d := sin(minf(1.0, s) * PI); var r := v.r * 0.45; _long(h, "masher", v.node.global_position + h.F.basis * Vector3(cos(a.hit * 2.0) * r, v.floor_ + 0.012 + 0.07 * (1.0 - d) + minf(v.level, 0.05) * 0.5, sin(a.hit * 2.0) * r * 0.7), Vector3(0.10, 0.95, 0.25)); h.gl = v.node.global_position + h.F.basis * Vector3(-0.185, 0.14, 0.05)
func _mash_look(j: Job, v: Vessel, a: Act, u: float) -> void:
	var keep := ceili(v.swim.size() * (1.0 - u) * 0.9) if u < 1.0 else 0
	while v.swim.size() > keep: var q: Dictionary = v.swim.pop_back(); if is_instance_valid(q.n): q.n.queue_free()
	if a.what != "potato": fill(v, 0.004, Color("f0963a"), 0.25 if not fast else 0.9); return
	if v.mash == null: v.mash_mat = Foods.skin(); v.mash = put("f_mash", Foods.form.bind("mash"), v.mash_mat); v.mash.set_meta("f", "mash")
	v.mash.scale = Vector3(1, 0.3 + 0.9 * u, 1)
## Both mittens round it, and it becomes something else: a loaf, four cakes.
func _h_shape(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var B := _board(j, h, a); h.F = B; _tool(h, ""); _left(h, ""); var it := _shaped(j, a, B); var n := it.parts.size(); var i := mini(int(a.hit), 3) % n
	var s := _stroke(h, dt, 0.6, 0.5, func() -> void: a.hit += 1.0; hear("knead", B.origin, -2.0, 1.1); if n > 1: it.parts[i].scale = Vector3.ONE)
	var d := sin(minf(1.0, s) * PI); var c := B * Vector3((i - (n - 1) * 0.5) * 0.098 if n > 1 else 0.0, 0.05, 0.0); var w := 0.15 if n == 1 else 0.075; h.gl = c + B.basis * Vector3(-w + 0.045 * d, 0.01 + 0.03 * (1.0 - d), 0.02); h.gr = c + B.basis * Vector3(w - 0.045 * d, 0.01 + 0.03 * (1.0 - d), 0.02)
	if n == 1: it.parts[0].global_transform = B * Transform3D(Basis(Vector3.UP, a.hit * 0.7 + 0.7 * smoothstep(0.4, 1.0, s)).scaled(Vector3(1.0 - 0.06 * d, 1.0 + 0.10 * d, 1.0 - 0.06 * d)), Vector3(0, 0.022, 0))
	elif a.hit <= i: it.parts[i].visible = s > 0.2; it.parts[i].global_transform = B * Transform3D(Basis().scaled(Vector3.ONE * clampf(0.5 + s * 0.6, 0.5, 1.0)), Vector3((i - (n - 1) * 0.5) * 0.098, 0.022, 0))
func _shaped(j: Job, a: Act, B: Transform3D) -> Item:
	if j.items.has(a.what): return j.items[a.what]
	var it := item(a.what); j.items[a.what] = it; it.at = "board"; it.form = "loaf" if a.what == "loaf" else "cakes"; var from: Vessel = j.vs.get("bowl" if a.what == "loaf" else "pot"); if from and from.mash: from.mash.queue_free(); from.mash = null
	if from: from.level = 0.0; _surface(from); for q: Dictionary in from.swim: if is_instance_valid(q.n): q.n.queue_free()
	if from: from.swim.clear()
	for i in 1 if a.what == "loaf" else 4: var n := _part(it, "f_" + ("loaf" if a.what == "loaf" else "cake"), Foods.form.bind("loaf" if a.what == "loaf" else "cake")); n.global_transform = B * Transform3D(Basis(), Vector3(0 if a.what == "loaf" else (i - 1.5) * 0.098, 0.022, 0)); n.visible = a.what == "loaf" or fast; n.reset_physics_interpolation(); if a.what == "loaf" and "rye" in j.food: it.mats[i].set_shader_parameter("raw", Color(0.88, 0.76, 0.62))
	it.bit = Heat.Bit.new(4.2 if a.what == "loaf" else 2.0); it.look(); return it
func _h_stuff(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var B := _board(j, h, a); h.F = B; var it: Item = j.items.fish; var i := mini(int(a.hit), a.names.size() - 1); var id: String = a.names[i]; var s := _stroke(h, dt, 0.8, 0.55, func() -> void: a.hit += 1.0; hear("pinch", B.origin); _tuck(j, it, id, i))
	_tool(h, ""); var x := -0.04 + 0.05 * i; if s < 0.55 and a.hit <= i: var n := _left(h, id, false); _pose(n, Transform3D(B.basis.scaled(Vector3.ONE * 0.6), B * Vector3(x, 0.05 + 0.12 * (1.0 - s * 1.6), 0.10 - 0.06 * s))); h.gr = n.global_position + B.basis * Vector3(0.03, 0.03, 0.03)
	else: _left(h, ""); h.gr = B * Vector3(x, 0.06, 0.08)
	h.gl = B * Vector3(-0.12, 0.075 + 0.02 * sin(s * PI), 0.02)
func _tuck(j: Job, it: Item, id: String, i: int) -> void:
	var host := it.parts[0]; for k in 3: # a fringe of it peeps out of the belly
		var n := put("s_lemon_3", Foods.slice.bind("lemon", 3), Foods.skin()) if id == "lemon" else put("f_pat" if id == "butter" else "f_tuft", Foods.form.bind("pat" if id == "butter" else "tuft"), Foods.skin()); remove_child(n); host.add_child(n); it.on_top.append(n); n.set_meta("host", 0); n.transform = Transform3D(Basis.from_euler(Vector3(0.0, 0.3 * k, 1.35 if id == "lemon" else 0.0)).scaled(Vector3.ONE * (0.62 if id != "butter" else 0.5)), Vector3(-0.065 + 0.055 * k + 0.018 * i, 0.026 + 0.004 * i, 0.036))
	it.form = "stuffed"
	if id == "lemon" and j.items.has("lemon"): pass
func _h_wrap(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var B := _board(j, h, a); h.F = B; _tool(h, ""); _left(h, ""); var it: Item = j.items.fish; var n: MeshInstance3D = a.st.sheet; var i := int(a.hit); var s := _stroke(h, dt, 0.7, 0.6, func() -> void: a.hit += 1.0; hear("wrap", B.origin))
	var u := (a.hit + (smoothstep(0.0, 0.6, s) if not h.did else 0.0)) / 3.0; n.global_transform = B * Transform3D(Basis().scaled(Vector3(1.0, 1.0 + 9.0 * u, 1.0 - 0.52 * u)), Vector3(0, 0.0215, 0)); var w := 0.18 - 0.09 * u; h.gl = B * (Vector3(-0.06, 0.05 + 0.05 * sin(s * PI), -w) if i == 0 else Vector3(-0.20, 0.05, 0.02)); h.gr = B * (Vector3(0.06, 0.05 + 0.05 * sin(s * PI), w) if i < 2 else Vector3(0.20, 0.05, 0.02)); it.look()
func _h_press(h: Hand, a: Act, dt: float) -> void: # a board on it, a stone on that, and then it has to lie in the cold
	var j := h.job; var B := _board(j, h, a); h.F = B; _tool(h, ""); _left(h, ""); var i := int(a.hit); var s := _stroke(h, dt, 0.8 if i < 2 else 2.4, 0.6 if i < 2 else 0.45, func() -> void: a.hit += 1.0; hear("plate" if i < 2 else "oven", B.origin, 0.0, 0.7))
	for k in 2: if i == k and not a.st.has("w%d" % k) and s > 0.0: var n := ware("board") if k == 0 else put("stone", func() -> MK: return MK.new().of(MK.STONE).ball(Vector3(0, 0.055, 0), Vector3(0.085, 0.055, 0.07), World.STONE, 13)); a.st["w%d" % k] = n; _prop(j, n)
	if i < 2 and a.st.has("w%d" % i): var n: Node3D = a.st["w%d" % i]; var at := B * Vector3(0, [0.052, 0.074][i] + 0.20 * (1.0 - smoothstep(0.0, 0.6, s)), 0); n.global_transform = Transform3D(B.basis.scaled(Vector3(0.9, 1, 0.9) if i == 0 else Vector3.ONE), at); h.gl = at + B.basis * Vector3(-0.15, 0.02, 0.05); h.gr = at + B.basis * Vector3(0.15, 0.02, 0.05)
	elif i >= 2: h.gl = B * Vector3(-0.12, 0.13, 0.06); h.gr = B * Vector3(0.12, 0.13, 0.06); if h.did and not a.st.has("night"): a.st.night = true; G.house.veil(h.p, func() -> void: G.turn(h.p, func() -> void: G.ui.toast("Two nights in the cold go by. In here they only take a moment.", 4.0)))
func _h_thread(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var B := _board(j, h, a); h.F = B; _left(h, ""); var it := _skewer(j, B); var i := mini(int(a.hit), 6); var s := _stroke(h, dt, 0.5, 0.6, func() -> void: a.hit += 1.0; hear("pinch", B.origin); _bead(j, it, i))
	var x := 0.16; h.gr = B * Vector3(x, 0.05, 0.05); var to := B * Vector3(-0.17 + 0.045 * i, 0.06, 0.02); h.gl = to + B.basis * Vector3(-0.16 * (1.0 - s), 0.03 * sin(s * PI), 0.02)
func _skewer(j: Job, B: Transform3D) -> Item:
	if j.items.has("skewer"): return j.items.skewer
	var it := item("skewer"); j.items.skewer = it; it.at = "board"; it.form = "skewer"; var n := Ware.put("skewer"); add_child(n); it.parts.append(n); n.global_transform = B * Transform3D(Basis(Vector3.BACK, PI / 2), Vector3(-0.19, 0.045, 0.0)) * Transform3D(Basis(Vector3.BACK, PI), Vector3.ZERO); n.reset_physics_interpolation(); it.bit = Heat.Bit.new(2.6); return it
func _bead(j: Job, it: Item, i: int) -> void:
	var id: String = ["fish", "onion", "leek"][i % 3]; var m := Foods.skin(Foods.raw_of(it_kind(j)) if id == "fish" else Color.WHITE, 0.0 if id == "fish" else 1.0); var n := put("p_" + id, Foods.piece.bind(id), m); remove_child(n); it.parts[0].add_child(n); n.transform = Transform3D(Basis.from_euler(Vector3(0, i * 0.7, 0)).scaled(Vector3.ONE * (1.25 if id == "fish" else 1.1)), Vector3(0, 0.04 + 0.042 * i, 0)); it.mats.append(m); it.on_top.append(n)
	for w: String in ["fish", "onion", "leek"]: if j.items.has(w): var q: Item = j.items[w]; if q.parts.size() > 0: (q.parts.pop_back() as Node).queue_free(); if not q.mats.is_empty(): q.mats.pop_back()
static func it_kind(j: Job) -> String: return j.fish[0].kind if not j.fish.is_empty() else "white"
func _h_twist(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var B := _board(j, h, a); h.F = B; _left(h, ""); var it := _twist_of(j, B); var s := _stroke(h, dt, 0.6, 0.55, func() -> void: a.hit += 1.0; hear("knead", B.origin, -4.0, 1.4))
	var u := clampf((a.hit + (s if not h.did else 0.0)) / a.want, 0.05, 1.0); var n := it.parts[0]; var xf := B * Transform3D(Basis(Vector3.BACK, PI / 2) * Basis(Vector3.UP, u * TAU * 2.0), Vector3(0.13, 0.075, 0.0)); n.global_transform = Transform3D(xf.basis.scaled_local(Vector3(1.0, u, 1.0)), xf.origin); var t := _tool(h, "stick"); _pose(t, Transform3D(xf.basis, xf.origin + xf.basis.y * -0.01)); h.gr = B * Vector3(0.18, 0.075, 0.03) if false else xf.origin + xf.basis.y * (0.19 * u + 0.02) + B.basis * Vector3(0, 0.02, 0.03); h.gl = xf.origin + xf.basis.y * 0.30 + B.basis * Vector3(0, 0, 0.02)
func _twist_of(j: Job, B: Transform3D) -> Item:
	if j.items.has("dough"): return j.items.dough
	var it := item("dough"); j.items.dough = it; it.at = "board"; it.form = "twists"; var n := _part(it, "f_twist", Foods.form.bind("twist")); n.global_transform = B; it.bit = Heat.Bit.new(2.4); var v: Vessel = j.vs.get("bowl"); if v and v.mash: v.mash.scale = Vector3.ONE * 0.75
	it.look(); return it
func _h_cover(h: Hand, a: Act, dt: float) -> void: # spoon by spoon, from the pan or the pot into the dish
	var j := h.job; var v := _v(j, "dish"); h.F = Transform3D(h.F.basis, v.node.global_position); var i := int(a.hit); var s := _stroke(h, dt, 0.7, 0.5, func() -> void: a.hit += 1.0; hear("knead", v.node.global_position, -4.0, 1.3); _cover_look(j, v, a, a.hit / a.want))
	var x := -0.11 + 0.075 * i; var d := sin(minf(1.0, s) * PI); _left(h, ""); _long(h, "spoon", v.node.global_position + h.F.basis * Vector3(x, 0.14 - 0.08 * d, 0.03 - 0.06 * s), Vector3(0.3, 0.6, 0.6)); h.gl = v.node.global_position + h.F.basis * Vector3(-0.19, 0.06, 0.06)
func _cover_look(j: Job, v: Vessel, a: Act, u: float) -> void:
	var f: String = {"pan": "bake_stew", "mash": "bake_mash", "crumbs": "bake_crumbs"}[a.what]; var n: MeshInstance3D = null; for q in v.more: if q.get_meta("f", "") == f: n = q
	if n == null: var m := Foods.skin(Color(1.0, 0.93, 0.84) if f == "bake_stew" and "milk" in j.food and Recipes.fishy(j.id) else Color.WHITE, 0.0); n = put("f_" + f, Foods.form.bind(f), m); n.set_meta("f", f); v.more.append(n)
	n.global_transform = v.node.global_transform * Transform3D(Basis().scaled(Vector3(0.25 + 0.75 * u, 1.0, 1.0)), Vector3(-0.15 * (1.0 - (0.25 + 0.75 * u)), 0.0, 0)); var from: Vessel = j.vs.get({"pan": "pan", "mash": "pot", "crumbs": "bowl"}[a.what]); if from == null: return
	if from.mash: from.mash.scale = Vector3.ONE * maxf(0.05, 1.0 - u); if u >= 1.0: from.mash.queue_free(); from.mash = null
	_take_out(from, u)
func _take_out(v: Vessel, u: float) -> void: # so much of it has gone onto plates
	if not v.has_meta("n"): v.set_meta("n", v.swim.size()); v.set_meta("l", v.level)
	while v.swim.size() > ceili(float(v.get_meta("n")) * maxf(0.0, 1.0 - u)): var q: Dictionary = v.swim.pop_back(); if is_instance_valid(q.n): q.n.queue_free()
	v.level = float(v.get_meta("l")) * (1.0 - u); if v.disc: _surface(v)
func _h_pour(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var v := _v(j, "pan"); h.F = Transform3D(h.F.basis, v.node.global_position); _left(h, ""); var s := _stroke(h, dt, 1.2, 0.45, func() -> void: a.hit = 1.0; hear("pour", v.node.global_position); _batter(j)); var t := _tool(h, "bowl"); var b: Vessel = j.vs.get("bowl"); if b: b.node.visible = false; if b.disc: b.disc.visible = false
	var xf := Transform3D(h.F.basis * Basis(Vector3.BACK, 1.1 * sin(s * PI)), v.node.global_position + h.F.basis * Vector3(0.12, 0.17, 0.10)); _pose(t, xf); h.gr = xf * Vector3(0.11, 0.07, 0.04); h.gl = xf * Vector3(-0.05, 0.05, 0.12)
	if s > 0.25 and s < 0.8: for k in 3: G.fx.emit(Fx.CLUMP, xf * Vector3(-0.13, 0.10, -0.02) + Fx.rnd(0.008), Vector3(0, -0.4, 0), 0.25, 0.02, 4.0, 0.3, 0.0, Color("fbeec0"))
	if j.items.has("batter"): var it: Item = j.items.batter; var k := clampf((s - 0.45) * 2.0, 0.1, 1.0); it.parts[0].global_transform = v.node.global_transform * Transform3D(Basis().scaled(Vector3(k, 1, k)), Vector3(0, 0.012, 0)); it.parts[0].visible = true
func _batter(j: Job) -> Item:
	if j.items.has("batter"): return j.items.batter
	var it := item("batter"); j.items.batter = it; it.at = "pan"; it.form = "pancake"; var f := "omelette" if "leek" in j.food else "pancake"; var n := _part(it, "f_" + f, Foods.form.bind(f), Color(1.0, 0.97, 0.86), 0.0); n.global_transform = (j.vs.pan as Vessel).node.global_transform * Transform3D(Basis(), Vector3(0, 0.012, 0)); n.visible = fast; it.bit = Heat.Bit.new(0.9 if f == "pancake" else 1.3)
	if f == "omelette": var v: Vessel = j.vs.pan; for q: Dictionary in v.swim: if is_instance_valid(q.n): q.n.queue_free()
	if f == "omelette": (j.vs.pan as Vessel).swim.clear()
	var b: Vessel = j.vs.get("bowl"); if b: b.level = 0.0; _surface(b)
	return it
func _h_soak(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var v := _v(j, "bowl"); h.F = Transform3D(h.F.basis, v.node.global_position); _tool(h, ""); _left(h, ""); var it: Item = j.items.fish; var s := _stroke(h, dt, 1.2, 0.5, func() -> void: a.hit += 1.0; hear("pour", v.node.global_position, 0.0, 1.3); if v.level < 0.03: fill(v, 0.05, Color("b9d2da"), 0.9))
	var y := 0.16 - 0.10 * sin(minf(s, 1.0) * PI); var at := v.node.global_position + h.F.basis * Vector3(0, y, 0); it.parts[0].global_transform = Transform3D(h.F.basis, at); it.tint("wet", 1.0); h.gl = at + h.F.basis * Vector3(-0.13, 0.04, 0.02); h.gr = at + h.F.basis * Vector3(0.13, 0.04, 0.02)

# ---------------------------------------------------------------- over the heat
## Where the parts lie in the pan, or on the iron.
func _pan_spot(j: Job, a: Act, it: Item, i: int) -> Transform3D:
	var n := it.parts.size(); var c := Vector3(0, 0.011, (i - (n - 1) * 0.5) * 0.118) if n <= 2 else Vector3(cos(i * TAU / n) * 0.068, 0.011, sin(i * TAU / n) * 0.068); var s := 0.92 if it.form == "fillets" else 1.0
	if a.verb == "grill": return frame(j, "grate", a.st.get("slot", 0)) * Transform3D(Basis(), Vector3(c.x, 0.008, c.z))
	return (j.vs.pan as Vessel).node.global_transform * Transform3D(Basis().scaled(Vector3.ONE * s), c)
func _thick(it: Item) -> float: return {"fillets": 0.022, "cakes": 0.026, "pancake": 0.010}.get(it.form, 0.040)
func _h_grill(h: Hand, a: Act, dt: float) -> void: _h_fry(h, a, dt)
func _h_fry(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var grill := a.verb == "grill"; if not a.st.has("slot"): a.st.slot = h.slot
	var v: Vessel = null if grill else _v(j, "pan"); if a.what == "batter": _batter(j)
	var it: Item = j.items[a.what]; var fire := j.at == "fire"; var mine: bool = h.slot == a.st.slot or not hands_at(j).any(func(o: Hand) -> bool: return o.act == a and o.slot == a.st.slot)
	var P := frame(j, "grate" if grill else "pan", a.st.slot); h.F = Transform3D(h.F.basis, P.origin) if not grill else P
	if fire and absf(h.stick.y) > 0.3: j.to_high = 0.0; j.high = clampf(j.high - h.stick.y * dt * 0.16, 0.74, 1.08); a.st.moved = true      # the chain
	elif v: v.up = G.damp(v.up, clampf(-h.stick.y, 0.0, 1.0) * 0.13, 7.0, dt) if mine else v.up
	if not mine: _baste(h, a, it, dt); return
	_left(h, "")
	if not a.st.has("in"): # the moment when it says tsssh
		var s := _stroke(h, dt, 0.9, 0.5, func() -> void: _lay_in(j, a, it, false)) if a.what != "batter" else 0.0; if a.what == "batter": _lay_in(j, a, it, true)
		_tool(h, ""); if v: h.gl = P * Vector3(0, 0.06 + v.up, 0.35)
		var at := P * Vector3(0.05, 0.20 - 0.14 * smoothstep(0.0, 0.5, s), 0.06); h.gr = at; if s > 0.0 and not h.did: for i in it.parts.size(): it.parts[i].global_transform = it.parts[i].global_transform.interpolate_with(Transform3D(P.basis, at + P.basis * Vector3(-0.03, -0.04, (i - 0.5) * 0.08)), 1.0 - exp(-14.0 * dt))
		return
	h.s = -1.0
	if a.st.get("off", -1.0) >= 0.0: # out of the heat, onto the board
		a.st.off += dt / 0.8; if a.st.off >= 1.0: a.hit = a.want
		_turner(h, P, v, 0.06 + 0.16 * smoothstep(0.0, 1.0, a.st.off), 1.0); for i in it.parts.size(): var q := _pan_spot(j, a, it, i); it.parts[i].global_transform = _flipped(q.translated(Vector3.UP * 0.16 * smoothstep(0.1, 1.0, a.st.off)), it, int(a.st.flips))
		return
	if h.press and a.st.get("flip", -1.0) < 0.0:
		if _done(it, a): a.st.off = 0.0
		else: a.st.flip = 0.0; hear("turn", P.origin)
	var f: float = a.st.get("flip", -1.0); var toss: bool = it.form == "pancake" and not "leek" in j.food
	if f >= 0.0:
		var was := f; f += dt / (0.62 if not toss else 0.85); if was < 0.5 and f >= 0.5: it.bit.turn()
		if f >= 1.0: a.st.flips = int(a.st.flips) + 1; f = -1.0; hear("sizzle", P.origin, 8.0, 0.8); _splash(P.origin, 7)
		a.st.flip = f
	var k := maxf(f, 0.0)
	if toss: # with a flick of the pan
		if v: v.up = maxf(v.up, 0.05 * sin(minf(k * 2.2, 1.0) * PI)); _tool(h, ""); h.gl = P * Vector3(-0.015, 0.065 + v.up, 0.30); h.gr = P * Vector3(0.02, 0.068 + v.up, 0.38)
	else: _turner(h, P, v, 0.02 + 0.05 * sin(k * PI), k)
	if h.hold and f < 0.0 and h.idle > 0.0 and v and not fire: v.node.position += P.basis * Vector3(0.006 * sin(_t * 17.0), 0, 0)
func _turner(h: Hand, P: Transform3D, v: Vessel, y: float, k: float) -> void:
	var up := v.up if v else 0.0; var far := v == null; _long(h, "longturner" if h.job.at == "fire" else "turner", P * Vector3(0.05 - 0.06 * sin(k * PI), y + up, 0.055 - 0.05 * sin(k * PI)), Vector3(0.28, 0.42, 0.85), 0.5 * sin(k * PI)); h.gl = P * Vector3(0, 0.06 + up, 0.36) if not far else P * Vector3(-0.22, 0.10, 0.52)
func _flipped(at: Transform3D, it: Item, n: int, u := 0.0, high := 0.0) -> Transform3D:
	var t := _thick(it) * 0.5; return at * Transform3D(Basis(), Vector3(0, t + high * 4.0 * u * (1.0 - u), 0)) * Transform3D(Basis(Vector3.RIGHT, PI * (n + u)), Vector3.ZERO) * Transform3D(Basis(), Vector3(0, -t, 0))
func _lay_in(j: Job, a: Act, it: Item, there: bool) -> void:
	a.st["in"] = true; a.st.flips = 0; it.at = "pan" if a.verb == "fry" else "grate"; if it.bit == null: it.raw_()
	if a.verb == "grill": it.bit.cm = float(Foods.FISH[Foods.kind(it.fish.get("kind", "white"))][1]) * 1.3; it.bit.cm = minf(it.bit.cm, 2.6); it.tint("bars", 0.050)
	if not there: for i in it.parts.size(): send(it.parts[i], _pan_spot(j, a, it, i), 0.22, 0.02, 0.10 * i, func() -> void: hear("sizzle", it.parts[i].global_position, 10.0, 0.75); _splash(it.parts[i].global_position, 9))
func _splash(p: Vector3, n: int) -> void:
	for i in n: G.fx.emit(Fx.SPARK if i % 3 == 0 else Fx.CLUMP, p + Fx.rnd(0.05), Vector3(randf_range(-0.5, 0.5), randf_range(0.5, 1.1), randf_range(-0.5, 0.5)), randf_range(0.25, 0.5), 0.010, 5.0, 0.5, 0.0, Color(1.0, 0.86, 0.5))
	_puff(p, 4, 0.7)
func _done(it: Item, a: Act) -> bool: return it.bit.most >= _goal(it) and int(a.st.get("flips", 1)) >= 1
static func _goal(it: Item) -> float: return {"cakes": 66.0, "pancake": 80.0, "twists": 90.0, "loaf": 94.0, "ash": 93.0, "parcel": Heat.FLAKES, "smoke": Heat.SMOKED}.get(it.form, Heat.FLAKES)
## A friend at the same pan: a spoon of hot butter over it, again and again. Cooks do that so that the top gets warm as well.
func _baste(h: Hand, a: Act, it: Item, dt: float) -> void:
	var grill := a.verb == "grill"; var P := frame(h.job, "grate" if grill else "pan", a.st.slot); var c := P.origin; var s := _stroke(h, dt, 0.8, 0.6, func() -> void: hear("sizzle", c, 6.0, 1.1); _splash(c, 3); if a.st.has("in"): it.bit.t[Heat.N - 1] += 3.0; it.bit.brown[1] = minf(1.0, it.bit.brown[1] + 0.02))
	var d := sin(s * PI); _left(h, ""); _long(h, "brush" if grill else "spoon", c + P.basis * Vector3(0.10 * cos(h.slot * 1.7 + s * 2.0), 0.035 + 0.05 * d, -0.04 + 0.06 * sin(h.slot)), Vector3(0.0, 0.7, 0.4).rotated(Vector3.UP, h.F.basis.get_euler().y - P.basis.get_euler().y))

## What the fire does by itself, as long as somebody is there to see it.
func _tick(j: Job, a: Act, dt: float) -> void:
	var fire := j.at == "fire"
	match a.verb:
		"fry", "grill":
			if not a.st.has("in") or not j.items.has(a.what): return
			var it: Item = j.items[a.what]; var q := dt * float(Heat.QUICK["pan" if a.verb == "fry" else "grate"]); var v: Vessel = j.vs.get("pan"); var flip: float = a.st.get("flip", -1.0); var toss: bool = it.form == "pancake" and not "leek" in j.food
			if a.verb == "fry": v.lit = true; it.bit.cook(q, [v.pan.t, 300.0 if v.pan.fat > 0.0 else 190.0], [45.0 + 0.10 * v.pan.t, 20.0])
			else: it.bit.cook(q, [60.0, 18.0], [35.0, 13.0], [Heat.glow(j.high - 0.52), 0.0])
			it.look(int(a.st.flips) % 2 == 1 if flip < 0.5 else int(a.st.flips) % 2 == 0)
			if not it.parts.any(flying) and a.st.get("off", -1.0) < 0.0: for i in it.parts.size(): it.parts[i].global_transform = _flipped(_pan_spot(j, a, it, i), it, int(a.st.flips), maxf(flip, 0.0), 0.0 if flip < 0.0 else (0.055 if not toss else 0.34))
			_sizzle(a, it, _pan_spot(j, a, it, 0).origin, dt)
			if _done(it, a) and not a.st.has("said"): a.st.said = true; hear("flakes", it.parts[0].global_position); _puff(it.parts[0].global_position, 6, 0.8)
		"toast": _tick_toast(j, a, dt)
		"simmer": _tick_simmer(j, a, dt)
		"roast", "bake", "plank", "smoke": _tick_wait(j, a, dt)
	if fire and j.vs.has("pan"): (j.vs.pan as Vessel).node.global_transform = frame(j, "pan", 0)
	elif j.vs.has("pan"): var v: Vessel = j.vs.pan; v.node.global_transform = frame(j, "pan", 0).translated(Vector3.UP * v.up)
	if fire and j.vs.has("pot"): (j.vs.pot as Vessel).node.global_transform = frame(j, "pot", 0)
func _sizzle(a: Act, it: Item, p: Vector3, dt: float) -> void:
	var hot := it.bit.fry; a.st.sz = float(a.st.get("sz", 0.0)) - dt * (0.3 + 2.2 * hot); if a.st.sz > 0.0: return
	a.st.sz = randf_range(0.10, 0.22); hear("sizzle", p, linear_to_db(0.25 + 0.75 * hot), randf_range(0.9, 1.2)); G.fx.emit(Fx.SMOKE, p + Vector3(randf_range(-0.08, 0.08), 0.03, randf_range(-0.08, 0.08)), Vector3(0, randf_range(0.28, 0.5), 0), randf_range(1.0, 1.8), 0.045, -0.05, 0.5, 0.18, Color(1, 1, 1, 0.25 + 0.5 * hot))
	if randf() < hot: G.fx.emit(Fx.CLUMP, p + Vector3(randf_range(-0.10, 0.10), 0.01, randf_range(-0.10, 0.10)), Vector3(randf_range(-0.3, 0.3), randf_range(0.4, 0.9), randf_range(-0.3, 0.3)), 0.35, 0.007, 5.0, 0.4, 0.0, Color(1.0, 0.88, 0.5))
	var b: float = maxf(it.bit.brown[0], it.bit.brown[1]); if b > 1.2: G.fx.emit(Fx.SMOKE, p + Vector3.UP * 0.05, Vector3(0, 0.4, 0), 2.0, 0.06, -0.05, 0.4, 0.28, Color(0.35, 0.33, 0.36, 0.6))      # somebody should have a look at it

## Your own stick, as near to the embers as you dare. The stick moves it; the button turns it.
func _h_toast(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; _left(h, ""); if not a.st.has("mine"): a.st.mine = {}
	if not a.st.mine.has(h.slot):
		var it0: Item = j.items[a.what]; var first: bool = a.st.mine.is_empty(); var b := it0.bit if first else Heat.Bit.new(it0.bit.cm); var n: MeshInstance3D = it0.parts[0]; var m: Array[ShaderMaterial] = it0.mats
		if not first: n = null
		if not first and a.what == "dough": var mt := Foods.skin(Color.WHITE, 1.0); n = put("f_twist", Foods.form.bind("twist"), mt); m = [mt] as Array[ShaderMaterial]; _prop(j, n)
		a.st.mine[h.slot] = {"bit": b, "n": n, "m": m, "roll": 0.0, "half": 0, "far": 0.3, "ok": false}
	var q: Dictionary = a.st.mine[h.slot]; var ok: bool = q.ok; q.far = clampf(float(q.far) + h.stick.y * dt * 0.9, 0.0, 1.0)
	if h.press: if (q.bit as Heat.Bit).most >= _goal(j.items[a.what]) and minf(q.bit.brown[0], q.bit.brown[1]) > 0.12: q.ok = true; hear("flakes", h.F.origin)
	q.roll = float(q.roll) + dt * (2.4 if h.hold else 0.35) * (0.0 if ok else 1.0); var half := int(float(q.roll) / PI); if half != int(q.half): q.half = half; (q.bit as Heat.Bit).turn()
	var tip := h.F * (Vector3(0, -0.11 + 0.30 * float(q.far), 0.25 * float(q.far)) if not ok else Vector3(0.10, 0.42, 0.50)); q.near = Vector2(maxf(0.0, G.flat(tip).length() - 0.55), tip.y - ground() - 0.15).length(); var t := _long(h, "stick", tip, Vector3(0.05, 0.34, 1.0), float(q.roll)) if a.what == "dough" else null
	if a.what == "dough" and q.n: _pose(q.n, t.global_transform * Transform3D(Basis(), Vector3(0, 0.02, 0)))
	elif q.n: # the skewer is a tool by itself
		_tool(h, ""); var d := (h.F.basis * Vector3(0.05, 0.34, 1.0)).normalized(); var x := (h.F.basis.x - d * h.F.basis.x.dot(d)).normalized(); _pose(q.n, Transform3D(Basis(x, d, x.cross(d)) * Basis(Vector3.UP, float(q.roll)), tip)); h.gr = tip + d * 0.70
	else: _baste(h, a, j.items[a.what], dt) if false else _cheering(h)
	h.gl = h.gr + h.F.basis * Vector3(-0.06, -0.03, 0.13) if h.gr != Vector3.INF else Vector3.INF
	if a.st.mine.keys().all(func(s: int) -> bool: return a.st.mine[s].ok or not hands_at(j).any(func(o: Hand) -> bool: return o.act == a and o.slot == s)): a.hit = a.want
func _tick_toast(j: Job, a: Act, dt: float) -> void:
	for q: Dictionary in a.st.get("mine", {}).values(): if not q.ok and q.has("near"): _toast_one(j, a, q, dt)
func _toast_one(j: Job, a: Act, q: Dictionary, dt: float) -> void:
	var b: Heat.Bit = q.bit; b.cook(dt * float(Heat.QUICK.stick), [70.0, 16.0], [60.0, 14.0], [Heat.glow(maxf(0.05, float(q.near))), 0.0]); var c: float = (b.brown[0] + b.brown[1]) * 0.5
	for m: ShaderMaterial in q.m: m.set_shader_parameter("brown", Vector2(c, c)); if a.what == "skewer": m.set_shader_parameter("done", b.far())
	if a.what != "skewer" and c > 1.35 and q.n and randf() < dt * 6.0: G.fx.emit(Fx.SMOKE, (q.n as Node3D).global_position, Vector3(0, 0.4, 0), 1.6, 0.05, -0.05, 0.4, 0.2, Color(0.35, 0.33, 0.36, 0.6))

# ---------------------------------------------------------------- what takes its time
func _h_simmer(h: Hand, a: Act, dt: float) -> void:
	var v := _v(h.job, a.at); var d := _circle(h, dt, 2.6); _spoon(h, v, d, dt); _warm_look(h.job, v); if not a.st.get("soft", false): return
	if h.press and not a.st.has("taste"): a.st.taste = 0.0; a.st.who = h.slot; hear("taste", h.p.position)
	if a.st.has("taste") and a.st.who == h.slot: # a spoonful, blown on, and a face
		a.st.taste += dt / 1.5; var u: float = a.st.taste; var mouth := h.p.position + Basis(Vector3.UP, h.p.yaw) * Vector3(0.02, 0.93 * h.p.size, -0.30); var k := sin(minf(1.0, u) * PI); var t := _tool(h, "spoon"); var tip := (v.node.global_position + Vector3.UP * 0.20).lerp(mouth, smoothstep(0.1, 0.9, k)); _pose(t, Transform3D(Basis(h.F.basis * Basis.from_euler(Vector3(1.1, 0, 0.3))), tip)); h.gr = t.global_transform * Vector3(0, 0.18, 0)
		if u > 0.5 and not a.st.has("mm"): a.st.mm = true; h.p.cheer = 0.7; G.fx.hearts(mouth + Vector3.UP * 0.3, 2)
		if u >= 1.0: a.hit = a.want
func _tick_simmer(j: Job, a: Act, dt: float) -> void:
	var v := _v(j, a.at); v.lit = true; if a.what == "fish" and j.items.has("fish"):
		var it: Item = j.items.fish; if it.bit == null or not a.st.has("b"): a.st.b = true; it.bit = Heat.Bit.new(2.6)
		it.bit.cook(dt * 14.0, [v.broth.t - 6.0, 600.0], [v.broth.t - 6.0, 600.0]); it.tint("done", it.bit.far()); a.st.soft = it.bit.done()
	else:
		if not a.st.has("b"): a.st.b = true; v.broth.soft = minf(v.broth.soft, 0.25)
		a.st.soft = v.broth.soft >= 0.85
	if a.st.soft and not a.st.has("said"): a.st.said = true; hear("flakes", v.node.global_position); _puff(v.node.global_position + Vector3.UP * (v.level + 0.05), 9, 0.8)
## Into the oven, the ashes, the smoke, or in front of the embers. Then you wait, have a look, and wait a little more.
func _h_bake(h: Hand, a: Act, dt: float) -> void: _h_wait(h, a, dt)
func _h_roast(h: Hand, a: Act, dt: float) -> void: _h_wait(h, a, dt)
func _h_plank(h: Hand, a: Act, dt: float) -> void: _h_wait(h, a, dt)
func _h_smoke(h: Hand, a: Act, dt: float) -> void: _h_wait(h, a, dt)
func _wait_place(j: Job, a: Act) -> String: return _place(j, a)
## How it lies in there.
func _wait_at(j: Job, a: Act, i: int, n: int) -> Transform3D:
	var p := _wait_place(j, a); var F := frame(j, p, 0)
	match p:
		"oven": return F * Transform3D(Basis().scaled(Vector3(1.0, 1.0, 0.14)) * Basis(Vector3.RIGHT, 0.95), Vector3((i - (n - 1) * 0.5) * 0.12, 0.10, 0.062))
		"ash": return F * Transform3D(Basis(Vector3.UP, 0.2 - 0.4 * (i % 2)), Vector3((i - (n - 1) * 0.5) * 0.15, 0.0, 0.05 * (i % 2)))
		"plank": return F * Transform3D(Basis(Vector3.RIGHT, -0.62), Vector3(0, 0.10, 0.02)) * Transform3D(Basis(Vector3.UP, PI / 2), Vector3((i - (n - 1) * 0.5) * 0.11, 0.014, 0))
	return F * Transform3D(Basis(Vector3.UP, 0.25), Vector3((i - (n - 1) * 0.5) * 0.12, 0.60, 0))
func _h_wait(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; var p := _wait_place(j, a); var F := frame(j, p, 0); h.F = Transform3D(h.F.basis, F.origin); _tool(h, ""); _left(h, ""); var fire := j.at == "fire"; var n := _goods(j, a)
	if not a.st.has("in"):
		var s := _stroke(h, dt, 1.1, 0.5, func() -> void: _wait_in(j, a)); var at := F * Vector3(0, 0.26 - 0.16 * smoothstep(0.0, 0.5, s), 0.22 - 0.16 * smoothstep(0.0, 0.5, s))
		if not a.st.has("in"): _hold_goods(j, a, n, Transform3D(F.basis, at - Vector3.UP * 0.03)); h.gl = at + F.basis * Vector3(-0.17, 0.0, 0.06); h.gr = at + F.basis * Vector3(0.17, 0.0, 0.06)
		return
	h.s = -1.0
	if a.st.get("out", -1.0) >= 0.0:
		a.st.out += dt / 1.0; var at := F * Vector3(0, 0.05 + 0.26 * smoothstep(0.0, 1.0, a.st.out), 0.05 + 0.20 * smoothstep(0.0, 1.0, a.st.out)); _hold_goods(j, a, n, Transform3D(F.basis, at - Vector3.UP * 0.03)); h.gl = at + F.basis * Vector3(-0.17, 0.0, 0.06); h.gr = at + F.basis * Vector3(0.17, 0.0, 0.06); if a.st.out >= 1.0: a.hit = a.want
		return
	if a.st.get("soft", false) and h.press: a.st.out = 0.0; hear("oven" if p == "oven" else "iron", F.origin); _puff(F.origin + Vector3.UP * 0.2, 14, 0.9); return
	match p: # something to do while you wait
		"ash": _long(h, "longturner", F * Vector3(0.10 * sin(_t * 0.9), 0.06, 0.05), Vector3(0.2, 0.5, 0.9)); if h.press: hear("iron", F.origin, -8.0, 1.6); G.fx.emit(Fx.SPARK, F.origin, Vector3(0, 0.9, 0), 0.9, 0.04, 0.0, 0.5, 0.0, Color("ffb35c"))
		"smoke": h.gr = F * Vector3(0.20, 0.66, 0.16); h.gl = F * Vector3(-0.20, 0.66, 0.16); if h.press: a.st.more = 2.0; G.fx.sparkle(F * Vector3(0, 0.3, 0), 5, Color("ffb35c"))
		"plank": _long(h, "brush", F * Vector3(0.06 * sin(_t), 0.20, 0.02), Vector3(0.1, 0.6, 0.8)); if h.hold and randf() < dt * 3.0: hear("sizzle", F.origin, 2.0)
		_: if h.hold or h.press: a.st.peek = 1.2
	if fire and p in ["ash", "plank"] and absf(h.stick.y) > 0.3: a.st.near = clampf(float(a.st.get("near", 0.5)) - h.stick.y * dt * 0.5, 0.0, 1.0)
	if p == "oven": h.p.crouch = false; h.gl = F * Vector3(-0.20, 0.42, 0.10) if a.st.get("peek", 0.0) > 0.0 else Vector3.INF
func _goods(j: Job, a: Act) -> Array: # what goes in: an oven dish, or the parts of something
	if a.what == "dish": return [_v(j, "dish").node]
	if a.what == "potato" and a.verb == "roast":
		var it := _bring(j, "potato"); if it.form == "whole": _clear(it); for i in 4: _part(it, "f_potato_ash", Foods.form.bind("potato_ash")).global_transform = frame(j, "ash", 0) * Transform3D(Basis(), Vector3((i - 1.5) * 0.12, 0.3, 0.2))
		it.form = "ash"
	if a.what == "parcel" and not j.items.has("parcel"): j.items.parcel = j.items.fish
	return (j.items[a.what] as Item).parts if a.verb != "smoke" and a.verb != "plank" else (j.items.fish as Item).parts
func _hold_goods(j: Job, a: Act, l: Array, xf: Transform3D) -> void:
	for i in l.size(): if not flying(l[i]): (l[i] as Node3D).global_transform = xf * Transform3D(Basis(), Vector3((i - (l.size() - 1) * 0.5) * 0.12, 0, 0))
	if a.what == "dish": j.vs.dish.node.scale = Vector3.ONE
func _wait_in(j: Job, a: Act) -> void:
	if _place(j, a) == "oven" and not a.st.has("door"): a.st.door = ware("ovenfront"); (a.st.door as Node3D).global_transform = frame(j, "oven", 0); _prop(j, a.st.door)
	a.st["in"] = true; var l := _goods(j, a); hear("oven" if _place(j, a) == "oven" else "iron", frame(j, _place(j, a), 0).origin); var cm: float = {"parcel": 3.3, "loaf": 4.0, "potato": 4.2, "dish": 3.2, "fish": 2.2}.get(a.what, 3.0); a.st.bit = Heat.Bit.new(cm, 10.0)
	for i in l.size(): send(l[i], _wait_at(j, a, i, l.size()), 0.35)
	if a.verb == "plank" and not a.st.has("wood"): var w := ware("plank"); a.st.wood = w; w.global_transform = frame(j, "plank", 0) * Transform3D(Basis(Vector3.RIGHT, -0.62), Vector3(0, 0.10, 0.02)) * Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(0, 0, 0.25)); _prop(j, w)
func _tick_wait(j: Job, a: Act, dt: float) -> void:
	if not a.st.has("in") or a.st.get("out", -1.0) >= 0.0: return
	var b: Heat.Bit = a.st.bit; var p := _place(j, a); var q := dt * float(Heat.QUICK[{"oven": "oven", "ash": "ash", "plank": "plank", "smoke": "smoke"}[p]]); a.st.peek = maxf(0.0, float(a.st.get("peek", 0.0)) - dt); a.st.more = maxf(0.0, float(a.st.get("more", 0.0)) - dt); var near: float = a.st.get("near", 0.5)
	match p:
		"oven": b.cook(q, [190.0, 50.0], [190.0, 42.0], [900.0, 1400.0])
		"ash": b.cook(q, [230.0, 60.0], [160.0, 40.0], [1500.0 + 2500.0 * near, 800.0])
		"plank": b.cook(q, [45.0, 10.0], [90.0, 18.0], [0.0, 5200.0 + 3500.0 * near])
		"smoke": b.cook(q, [98.0, 30.0], [98.0, 30.0]); b.brown[0] = minf(0.85, b.brown[0] + q / 9000.0); b.brown[1] = b.brown[0]
	var tone: float = {"loaf": 0.40, "parcel": 0.55, "dish": 0.75, "potato": 0.7}.get(a.what, 0.85 if p != "smoke" else 1.0); a.st.tone = tone      # a loaf is thick, and has all the time in the world to get dark
	var it: Item = null if a.what == "dish" else (j.items.fish if a.verb in ["plank", "smoke"] else j.items[a.what]); var goal := 63.0 if a.what in ["parcel", "fish"] and p != "smoke" else {"loaf": 94.0, "potato": 93.0, "dish": 78.0, "fish": Heat.SMOKED}.get(a.what, 63.0) as float; var soft := b.most >= goal
	if it: it.tint("done", clampf((b.most - 30.0) / (goal - 30.0), 0.0, 1.0)); it.tint("brown", Vector2(b.brown[1], b.brown[0]) * tone)
	elif j.vs.has("dish"): var v: Vessel = j.vs.dish; for n in v.more: if (n as MeshInstance3D).material_override is ShaderMaterial: ((n as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("done", 1.0); ((n as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("brown", Vector2(b.brown[1] * tone, 0.0))
	if p == "smoke" and randf() < dt * (7.0 + 10.0 * float(a.st.more)): G.fx.emit(Fx.SMOKE, frame(j, "smoke", 0) * Vector3(randf_range(-0.16, 0.16), 0.60, randf_range(-0.16, 0.16)), Vector3(randf_range(-0.05, 0.1), randf_range(0.35, 0.7), 0), randf_range(2.0, 3.5), 0.10, -0.06, 0.4, 0.40, Color(0.80, 0.82, 0.88, 0.55))
	elif p != "smoke" and randf() < dt * 2.0 * clampf((b.t[Heat.N - 1] - 80.0) / 30.0, 0.0, 1.0): _puff(frame(j, p, 0) * Vector3(randf_range(-0.1, 0.1), 0.34 if p == "oven" else 0.10, 0.06), 1, 0.45)
	if soft and not a.st.get("soft", false): a.st.soft = true; hear("flakes", frame(j, p, 0).origin); _puff(frame(j, p, 0) * Vector3(0, 0.3, 0.05), 9, 0.8)

# ---------------------------------------------------------------- on the plates
func _h_lay(h: Hand, a: Act, dt: float) -> void:
	var j := h.job; _tool(h, ""); _left(h, ""); var i := int(a.hit); var F := h.F; var s := _stroke(h, dt, 0.62, 0.5, func() -> void: a.hit += 1.0; _lay_plate(j, a, (a.st.get("plates", []) as Array).size(), F); hear("plate", F.origin, 0.0, 0.95 + 0.06 * i))
	var at := F * Vector3(0.04, 0.17 - 0.10 * sin(s * PI), 0.36 - 0.22 * s); if s <= 0.0 or h.did: at = F * Vector3(0.10, 0.10, 0.30)
	h.gr = at; h.gl = F * Vector3(-0.14, 0.10, 0.32)
func plate_at(at: String, i: int) -> Transform3D:
	if at == "home": var d: Vector3 = [Vector3.RIGHT, Vector3.LEFT, Vector3.BACK, Vector3.FORWARD][i % 4]; return Transform3D(Basis(Vector3.UP, atan2(d.x, d.z)), House.O + TABLE + d * 0.56)
	var q := Vector3(BENCH.x + 0.30 + 0.36 * (i % 2), ground() + 0.55, 0.17 if i < 2 else -0.17); return Transform3D(Basis(Vector3.UP, 0.0 if i < 2 else PI), q)
func _lay_plate(j: Job, a: Act, i: int, F: Transform3D) -> void:
	if i > 3: return      # two of you at the same moment
	if not a.st.has("plates"): a.st.plates = []; _clear_board(j)
	var n := plate(j.id, it_kind(j)); add_child(n); n.global_transform = F * Transform3D(Basis(), Vector3(0, 0.02, 0.20)); n.reset_physics_interpolation(); send(n, plate_at(j.at, i), 0.42, 0.015); a.st.plates.append(n); _puff(n.global_position + Vector3.UP * 0.05, 3, 0.5)
	for v: Vessel in j.vs.values(): if v.place != "scraps": _take_out(v, (i + 1) / 4.0)
## A plate or a bowl, and the food on it, which gets less when somebody eats: `plate.get_child(0)`.
static func plate(id: String, fish := "white") -> MeshInstance3D:
	var q: Array = Recipes.of(id).plate; var n := Ware.put({"deep": "deep", "board": "small"}.get(q[0], "plate")); n.add_child(Foods.put("dish_%s_%s" % [id, Foods.kind(fish) if Recipes.fishy(id) else ""], Foods.plated.bind(q, fish), Foods.S, Foods.skin())); return n
func _clear_board(j: Job) -> void: for it: Item in j.items.values(): it.drop()

# ---------------------------------------------------------------- how things are when a step is over
func _finish(j: Job, a: Act) -> void:
	var s: Array = j.steps[a.i]; var B := frame(j, "board", a.st.get("slot", 0))
	match a.verb:
		"peel": var it := _bring(j, a.what); it.form = "peeled"; it.tint("bare", 1.01); lay_out(j, it, B, 0.3)
		"cut":
			var it := _bring(j, a.what)
			if a.what == "fish": it.form = "fillets"; lay_out(j, it, B, 0.3); return
			if it.form == "ash": if fast: for i in it.parts.size(): it.parts[i].visible = true
			if it.form == "ash": return
			if it.bits.is_empty(): _slice_up(it)
			else: # every one of them is in slices by now
				_clear(it); for e: Array in it.bits: it.parts.append_array(e[1]); it.mats.append_array(e[2])
				it.bits.clear(); it.form = "slices"
			lay_out(j, it, B, 0.4)
		"fillet":
			var it := _bring(j, "fish"); if not a.st.has("open"): _open_fish(j, it, a, B); var S := heap_scraps(j); for n: MeshInstance3D in [a.st.head, a.st.bones]: n.global_transform = S * Transform3D(Basis(Vector3.UP, 0.8).scaled(Vector3.ONE * 0.62), Vector3(0.0, 0.02, 0))
			it.form = "fillets"; lay_out(j, it, B, 0.3)
		"scale": var it := _bring(j, "fish"); it.form = "clean"; it.tint("wet", 1.0); lay_out(j, it, B, 0.2)
		"cube":
			var it := _bring(j, "fish"); var k := it_kind(j); var from := it.parts[0].global_transform if not it.parts.is_empty() else B; _clear(it); for n in j.props.duplicate(): if is_instance_valid(n) and n.has_meta("nick"): j.props.erase(n); n.queue_free()
			for i in 10: var n := _part(it, "p_fish", Foods.piece.bind("fish"), Foods.raw_of(k), 0.0); n.global_transform = from * Transform3D(Basis(), Vector3(0.09 - 0.042 * (i % 5), 0.01, 0.118 * (i / 5)))
			it.form = "cubes"; lay_out(j, it, B, 0.45)
		"rub": if fast: for i in int(a.want): _sprinkle(j, a, a.names[mini(i / 3, a.names.size() - 1)], i + 1)
		"put": if fast: for id: String in a.names: _into(j, _v(j, a.at if a.at != "batter" else "pan"), id, B.origin)
		"stir": var v := _v(j, a.at); v.lit = true; if fast: if v.broth: v.broth.t = 90.0
		"knead": if fast: a.hit = a.want; _knead_look(j, _v(j, a.at), a)
		"whisk": _v(j, a.at).col = Color("fbe9b4") if a.what != "sauce" else Color("e2b850")
		"mash": var v := _v(j, a.at); if a.what == "potato": v.level = 0.0; _surface(v)
		"shape": var it := _shaped(j, a, B); for i in it.parts.size(): it.parts[i].visible = true
		"stuff": if fast: for i in a.names.size(): _tuck(j, _bring(j, "fish"), a.names[i], i)
		"wrap":
			var it := _bring(j, "fish"); _clear(it); _part(it, "f_parcel", Foods.form.bind("parcel")).global_transform = B * Transform3D(Basis(), Vector3(0, 0.022, 0)); it.form = "parcel"; it.at = "board"; j.items.parcel = it; if a.st.has("sheet"): (a.st.sheet as Node).queue_free(); a.st.erase("sheet")
		"thread":
			var it := _skewer(j, B); if fast: for i in 7: _bead(j, it, i)
			for w: String in ["fish", "onion", "leek"]: if j.items.has(w): (j.items[w] as Item).drop()
		"twist": var it := _twist_of(j, B); it.parts[0].scale = Vector3.ONE
		"press": for k in 2: if a.st.has("w%d" % k) and is_instance_valid(a.st["w%d" % k]): send(a.st["w%d" % k], Transform3D(Basis().scaled(Vector3.ONE * 0.05), B * Vector3(0, 0.3, 0.3)), 0.4, 0.1, 0.1 * (1 - k), (a.st["w%d" % k] as Node3D).hide)
		"cover": if fast: _cover_look(j, _v(j, "dish"), a, 1.0)
		"pour": _v(j, "pan"); _batter(j).parts[0].visible = true
		"soak": var it := _bring(j, "fish"); it.tint("wet", 1.0); lay_out(j, it, B, 0.3)
		"fry", "grill", "toast":
			if a.what == "batter": _batter(j)
			var it: Item = j.items[a.what]; if it.bit == null: it.raw_()
			if fast: it.bit.most = 80.0; it.bit.brown = [0.55, 0.55]; it.look()
			j.how.brown = maxf(float(j.how.get("brown", 0.0)), maxf(it.bit.brown[0], it.bit.brown[1])); it.at = "board"
			for q: Dictionary in a.st.get("mine", {}).values(): if q.n and not q.n in it.parts: (q.n as Node).queue_free()
			if it.form == "pancake":
				it.at = "pan"; for i in it.parts.size(): send(it.parts[i], _flipped(_pan_spot(j, a, it, i), it, 0), 0.25)
			elif a.verb == "toast": _rest_sticks(it, B)
			else: lay_out(j, it, B, 0.5)
			if a.verb == "fry" and j.vs.has("pan"): (j.vs.pan as Vessel).lit = false
		"simmer":
			var v := _v(j, a.at); v.lit = false; j.how.caught = v.broth.caught; if fast: v.broth.t = 92.0; v.broth.soft = 1.0
			if a.what == "fish" and j.items.has("fish"): (j.items.fish as Item).tint("done", 1.0)
		"roast", "bake", "plank", "smoke":
			var l := _goods(j, a); if a.st.has("bit"): j.how.brown = maxf(float(j.how.get("brown", 0.0)), a.st.bit.brown[1] * float(a.st.get("tone", 0.8)))
			if a.st.has("wood"): (a.st.wood as Node3D).visible = false
			if a.st.has("door"): (a.st.door as Node3D).visible = false
			if a.what == "dish":
				send(l[0], frame(j, "dish", 0), 0.4, 0.05); _v(j, "dish").node.scale = Vector3.ONE; if fast: for n in _v(j, "dish").more: ((n as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("done", 1.0); ((n as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("brown", Vector2(0.5, 0))
			else:
				var it: Item = j.items.fish if a.verb in ["plank", "smoke"] else j.items[a.what]; it.at = "board"; if fast: it.tint("done", 1.0); it.tint("brown", Vector2(0.5, 0.5))
				lay_out(j, it, B, 0.5)
	if s.size() > 1 and a.what is String and j.items.has(a.what) and (j.items[a.what] as Item).bit: j.how.fine = true
func _rest_sticks(it: Item, B: Transform3D) -> void: for n in it.parts: send(n, B * Transform3D(Basis(Vector3.BACK, PI / 2), Vector3(0.10, 0.045, 0.0)), 0.5, 0.08)
## Put a dish back together as it was: every step that is done, all at once.
func _build(j: Job) -> void:
	j.built = true; fast = true; fireside = _warm(j); if j.at == "home": _plank(j, 0)
	for i in j.steps.size(): if j.ok[i]: var a := _start(j, i); a.hit = a.want; a.over = true; j.acts[i] = a; _finish(j, a)
	fast = false
func _plank(j: Job, slot: int) -> void:
	if j.boards.has(slot): return
	var n := ware("board"); n.global_transform = frame(j, "board", slot); n.reset_physics_interpolation(); j.boards[slot] = n
## The kitchen is tidied up. What was not finished stays written down.
func _put_away(j: Job) -> void:
	for h: Hand in hands_at(j): lose(h.p)
	for it: Item in j.items.values(): it.drop()
	for v: Vessel in j.vs.values(): v.drop()
	for n: Variant in j.props + j.boards.values(): if is_instance_valid(n): (n as Node).queue_free()
	j.items.clear(); j.vs.clear(); j.props.clear(); j.boards.clear(); j.acts.clear(); j.built = false; j.heaps = 0
	for i in range(_fly.size() - 1, -1, -1): if not is_instance_valid(_fly[i].n) or (_fly[i].n as Node).is_queued_for_deletion(): _fly.remove_at(i)
## Everything back onto the shelf, as long as nobody has cut into anything.
func put_back(at: String) -> bool:
	if not jobs.has(at): return false
	var j: Job = jobs[at]; if j.ok.any(func(b: bool) -> bool: return b): return false
	for k: String in j.food: G.larder.put(k)
	for f: Dictionary in j.fish: G.larder.fish.append(f)
	_put_away(j); jobs.erase(at); G.larder.changed.emit(); G.main.save_game(); return true
func _served(j: Job) -> void:
	var crew: Array = hands_at(j).map(func(h: Hand) -> Player: return h.p); var plates: Array = []; for a: Act in j.acts.values(): plates.append_array(a.st.get("plates", []))
	var f: Dictionary = j.fish[0] if not j.fish.is_empty() else {}; var d := {"id": j.id, "by": j.by.keys(), "day": G.days.n if G.days else 1, "at": j.at, "how": j.how.duplicate(), "fish": f.duplicate()}; var at := j.at; _put_away(j); jobs.erase(at); dishes.append(d); if dishes.size() > 9: dishes.pop_front()
	G.larder.cooked(j.id); var b: Dictionary = book.get(j.id, {"n": 0, "day": d.day, "by": [], "for": []}); b.n = int(b.n) + 1; for n: String in d.by: if not n in b.by: b.by.append(n)
	if shots.has(j.id): b.pic = shots[j.id]; shots.erase(j.id)
	book[j.id] = b; for p: Player in crew: G.turn(p, G.main.task.bind("cook")); G.days.fact("cooked", Recipes.said(j.id), p)
	G.sfx.ui("done", -3.0, 1.05); G.feast.table(at, plates, d); G.main.save_game()

# ---------------------------------------------------------------- the iron over the campfire, and the board beside it
func _rig(dt: float) -> void:
	var j: Job = jobs.get("fire"); var on := j != null and (j.open() and (j.old < 90.0 or not hands_at(j).is_empty() or G.eye_far(Vector3.ZERO) < 16.0)) or G.feast != null and G.feast.on(); on = on and not G.main.state in ["title", "sleep"] and not G.visit.busy()
	_rigs = move_toward(_rigs, 1.0 if on else 0.0, dt * 1.6); _low = G.damp(_low, 1.0 if on else 0.0, 1.5, dt); for q: Array in _flames: if is_instance_valid(q[0]): (q[0] as Node3D).scale = (q[1] as Vector3) * Vector3(lerpf(1.0, 0.86, _low), lerpf(1.0, 0.40, _low), 1.0)
	if _rigs <= 0.0:
		if not rig.is_empty():
			for c: Dictionary in rig.col: G.world.dyn.erase(c)
			for n: Variant in rig.values(): if n is Node: (n as Node).queue_free()
			rig = {}; if G.world.lamps[0].has("fire"): G.world.lamps[0].p = Vector3(0, ground() + 0.95, 0); G.world.lamps[0].e = 2.7
		return
	if rig.is_empty():
		for k: String in ["stones", "crane", "ring", "chain", "grate", "hangers", "embers", "bench", "lantern"]: rig[k] = ware(k)
		rig.col = [G.world.dyn_circle(BENCH.x - 0.66, 0.0, 0.34, 0.6, "seat", null), G.world.dyn_circle(BENCH.x, 0.0, 0.34, 0.6, "seat", null), G.world.dyn_circle(BENCH.x + 0.66, 0.0, 0.34, 0.6, "seat", null), G.world.dyn_circle(sin(PI / 12) * 1.22, cos(PI / 12) * 1.22, 0.06, 2.2, "solid", null)]; hear("iron", Vector3(0, 1, 0))
	var y := ground(); var high := j.high if j else 0.84; var u := smoothstep(0.0, 1.0, _rigs); var flat := Vector3(0, y, 0)
	(rig.stones as Node3D).global_position = flat - Vector3.UP * 0.30 * (1.0 - u); (rig.crane as Node3D).global_transform = Transform3D(Basis(Vector3.UP, PI / 12).scaled(Vector3(1, u, 1)), flat); (rig.ring as Node3D).global_position = flat - Vector3.UP * 0.3 * (1.0 - u); (rig.embers as Node3D).global_transform = Transform3D(Basis().scaled(Vector3(1.0, maxf(0.05, _low) * (1.0 + 0.03 * sin(_t * 7.0)), 1.0)), flat)
	var l: Dictionary = G.world.lamps[0]; if l.has("fire"): l.p.y = y + lerpf(0.95, 0.46, _low); l.e = lerpf(2.7, 2.0, _low); var tb: float = G.feast.light(); l.p = Vector3(0, l.p.y, 0).lerp(Vector3(Feast.WEST.x, y + 1.95, Feast.WEST.z + 0.5), tb * 0.92); l.e = lerpf(l.e, 1.7, tb)      # the light comes from the embers now
	var g := flat + Vector3.UP * (high * u); var sway := Basis(Vector3.UP, 0.02 * sin(_t * 0.7)); for k: String in ["grate", "hangers"]: (rig[k] as Node3D).global_transform = Transform3D(sway, g)
	var need: bool = j == null or j.steps.any(func(s: Array) -> bool: return s.size() > 2 and s[2] is String and s[2] in ["pan", "pot", "grate"]); for k: String in ["crane", "chain", "grate", "hangers"]: (rig[k] as Node3D).visible = need      # bread on a stick needs no iron
	var top := y + 2.12 * u; var c0 := g.y + 0.80; (rig.chain as Node3D).global_transform = Transform3D(Basis().scaled(Vector3(1, maxf(0.05, (top - c0) / 0.83), 1)), Vector3(0, c0, 0)); (rig.bench as Node3D).global_transform = Transform3D(Basis().scaled(Vector3(1, u, 1)), Vector3(BENCH.x, y, 0)); (rig.lantern as Node3D).global_transform = Transform3D(Basis().scaled(Vector3.ONE * u), Vector3(BENCH.x + 0.90, y + 0.55 * u, 0))
	if randf() < dt * 5.0 * _low: G.fx.emit(Fx.SPARK, Vector3(randf_range(-0.4, 0.4), y + 0.35, randf_range(-0.4, 0.4)), Vector3(randf_range(-0.1, 0.1), randf_range(0.5, 1.2), randf_range(-0.1, 0.1)), 1.2, 0.035, -0.05, 0.4, 0.0, Color("ffb35c"))

# ---------------------------------------------------------------- what the button says
func _says(h: Hand) -> String:
	var a := h.act; if a == null or not h.there or a.over: return ""
	var j := h.job; match a.verb:
		"fry", "grill":
			if not a.st.has("in"): return "Lay it in the pan" if a.verb == "fry" else "Lay it on the grate"
			if h.slot != a.st.slot and hands_at(j).any(func(o: Hand) -> bool: return o.act == a and o.slot == a.st.slot): return "A spoon of butter over it" if a.verb == "fry" else "Brush it with oil"
			if a.st.get("off", -1.0) >= 0.0: return ""
			return "It flakes! Take it off" if _done(j.items[a.what], a) else ("Toss it" if (j.items[a.what] as Item).form == "pancake" and not "leek" in j.food else "Turn it over")
		"toast":
			var q: Dictionary = a.st.get("mine", {}).get(h.slot, {}); if q.is_empty(): return ""
			return "" if q.ok else ("Golden! Take it off" if (q.bit as Heat.Bit).most >= _goal(j.items[a.what]) and minf(q.bit.brown[0], q.bit.brown[1]) > 0.12 else "Turn your stick")
		"simmer": return "Taste it" if a.st.get("soft", false) and not a.st.has("taste") else "Stir"
		"roast", "bake", "plank", "smoke":
			if not a.st.has("in"): return {"oven": "Into the oven", "ash": "Into the ashes", "plank": "Lean it at the embers", "smoke": "Into the smoke"}[_place(j, a)]
			if a.st.get("out", -1.0) >= 0.0: return ""
			return "It's ready! Take it out" if a.st.get("soft", false) else {"oven": "Have a look", "ash": "Poke the embers", "plank": "Brush it", "smoke": "More juniper"}[_place(j, a)]
		"rub": return "%s: %s" % ["Brush it on" if a.names[mini(int(a.hit) / 3, a.names.size() - 1)] in BRUSHED else "Sprinkle", Foods.said(a.names[mini(int(a.hit) / 3, a.names.size() - 1)])]
		"put", "stuff": var id: String = a.names[mini(int(a.hit), a.names.size() - 1)]; return "%s: %s" % [PROMPT[a.verb], Foods.said(id) if id != "water" else "water"]
		"peel", "cut": if h.unit < 0 and not a.units.is_empty() and a.units.all(func(u: int) -> bool: return u > 0): return "Hum a tune"
	return PROMPT.get(a.verb, "Go on")

# ---------------------------------------------------------------- the view, and the arms
const EYES := {"": [Vector3(0.92, 0.74, -0.16), Vector3(0.02, 0.05, 0.12)], "pan@fire": [Vector3(0.36, 0.74, -0.82), Vector3(0, 0.10, 0.20)], "oven": [Vector3(1.0, 0.62, 1.05), Vector3(0, 0.14, 0.12)], "stick": [Vector3(0.40, 0.86, -0.98), Vector3(0, 0.22, 0.34)], "smoke": [Vector3(1.25, 1.22, 0.85), Vector3(0, 0.58, 0.05)], "table": [Vector3(0.70, 0.95, -0.95), Vector3(0, 0.06, 0.30)], "table@fire": [Vector3(0.80, 0.80, -0.55), Vector3(0, 0.05, 0.16)], "pot": [Vector3(0.90, 0.88, -0.14), Vector3(0, 0.13, 0.10)], "pot@fire": [Vector3(0.45, 1.02, -0.90), Vector3(0, 0.27, 0.24)], "board@fire": [Vector3(1.0, 0.70, -0.05), Vector3(0, 0.05, 0.10)], "ash": [Vector3(0.62, 1.02, -0.66), Vector3(0, 0.22, 0.20)], "plank": [Vector3(0.66, 0.96, -0.72), Vector3(0, 0.24, 0.18)], "grate": [Vector3(0.36, 0.72, -0.88), Vector3(0, 0.10, 0.20)]}
func look(p: Player, dt: float) -> void:
	var h: Hand = of.get(p); var k := 0.0; var eye := Vector3.ZERO; var mid := Vector3.ZERO
	if h:
		if h.act:
			var place := _place(h.job, h.act); var q: Array = EYES.get(place + "@" + h.job.at, EYES.get(place, EYES[""])); var side := -1.0 if h.job.at == "home" and place in ["bowl", "bowl2", "dish", "pan", "pot"] else 1.0; var F := frame(h.job, place, h.slot)
			if h.job.at == "fire" and place in ["pot", "pan", "grate", "stick"]: side = [1.0, 1.0, -1.0, -1.0][h.slot]      # from across the embers, where the faces are
			var e := F * ((q[0] as Vector3) * Vector3(side, 1, 1)); var m := F * (q[1] as Vector3); if h.eye == Vector3.ZERO or h.k < 0.02: h.eye = e; h.mid = m
			h.eye = G.dampv(h.eye, e, 4.0, dt); h.mid = G.dampv(h.mid, m, 5.0, dt)
		h.k = minf(1.0, h.k + dt * 1.3); k = h.k; eye = h.eye; mid = h.mid
	else:
		for i in range(gone.size() - 1, -1, -1): if is_same(gone[i][0], p): gone[i][1] -= dt * 1.8; k = gone[i][1]; eye = gone[i][2]; mid = gone[i][3]; if k <= 0.0: gone.remove_at(i)
	if k <= 0.0 or eye == Vector3.ZERO: return
	var t := Transform3D(Basis(), eye).looking_at(mid); k = smoothstep(0.0, 1.0, k); p.cam.global_transform = p.cam.global_transform.interpolate_with(t, k); p.cam.fov = lerpf(p.cam.fov, 44.0, k)
## The pan is sharp, and the kitchen behind it is not quite.
func sharp(p: Player, f: CameraAttributesPractical) -> void:
	var h: Hand = of[p]; var d := p.cam.global_position.distance_to(h.mid) if h.mid != Vector3.ZERO else 1.2; f.dof_blur_near_distance = d * 0.42; f.dof_blur_near_transition = d * 0.3; f.dof_blur_far_distance = d * 1.9; f.dof_blur_far_transition = d * 2.2; f.dof_blur_amount = 0.035
## Mittens where they are wanted: each arm points at its spot and grows or shrinks a little to get there. Called from Kid._animate.
static func reach(k: Kid) -> void:
	var g := k.grips; var w: float = g.get("k", 1.0); k.body.rotation.x += float(g.get("lean", 0.0)) * w
	for q: Array in [["l", k.arm_l], ["r", k.arm_r]]:
		if not g.has(q[0]): continue
		var a: Node3D = q[1]; var t: Vector3 = k.body.transform.affine_inverse() * ((g[q[0]] as Vector3) - k.position) - a.position; var l := t.length(); if l < 0.03: continue
		a.quaternion = a.quaternion.slerp(Quaternion(Vector3.DOWN, t / l), w); a.scale = Vector3(1.0, lerpf(1.0, clampf(l / 0.335, 0.72, 1.45), w), 1.0)

# ---------------------------------------------------------------- remembering
func dump() -> Dictionary:
	var o := {}; for at: String in jobs: var j: Job = jobs[at]; if j.open(): o[at] = {"id": j.id, "ok": j.ok.duplicate(), "fish": j.fish.duplicate(true), "food": j.food.duplicate(), "by": j.by.duplicate(), "brown": float(j.how.get("brown", 0.0))}
	return {"jobs": o, "dishes": dishes.duplicate(true), "book": book.duplicate(true), "known": known.duplicate(), "plan": plan, "been": been}
func restore(d: Dictionary) -> void:
	for j: Job in jobs.values(): _put_away(j)
	jobs = {}; dishes = []; book = {}; known = {}; plan = str(d.get("plan", "")); been = d.get("been", false); if not Recipes.BOOK.has(plan): plan = ""
	for k: String in d.get("known", {}): if Recipes.BOOK.has(k): known[k] = true
	for k: String in d.get("book", {}): if Recipes.BOOK.has(k): var b: Dictionary = d.book[k]; book[k] = {"n": int(b.get("n", 1)), "day": int(b.get("day", 1)), "by": (b.get("by", []) as Array).duplicate(), "for": (b.get("for", []) as Array).duplicate(), "pic": int(b.get("pic", 0))}
	for q: Dictionary in d.get("dishes", []): if Recipes.BOOK.has(q.get("id", "")): dishes.append({"id": q.id, "by": (q.get("by", []) as Array).duplicate(), "day": int(q.get("day", 1)), "at": str(q.get("at", "home")), "how": (q.get("how", {}) as Dictionary).duplicate(), "fish": (q.get("fish", {}) as Dictionary).duplicate()})
	for at: String in d.get("jobs", {}):
		var q: Dictionary = d.jobs[at]; if not at in ["home", "fire"] or not Recipes.BOOK.has(q.get("id", "")): continue
		var j := Job.new(); j.id = q.id; j.at = at; j.steps = Recipes.of(j.id)["do"]; j.need = Recipes.order(j.steps); var was: Array = q.get("ok", []); j.ok = range(j.steps.size()).map(func(i: int) -> bool: return i < was.size() and was[i] is bool and was[i]); j.fish = (q.get("fish", []) as Array).duplicate(true); j.food = (q.get("food", []) as Array).duplicate(); j.by = (q.get("by", {}) as Dictionary).duplicate(); j.how = {"brown": float(q.get("brown", 0.0))}; j.high = 0.66 if j.steps.any(func(s: Array) -> bool: return s.size() > 2 and s[2] is String and s[2] == "pot") else 0.84
		if Recipes.fishy(j.id) and j.fish.is_empty(): j.fish.append({"kind": "white", "grams": 400, "cm": 34})
		jobs[at] = j

# ---------------------------------------------------------------- grandmother's cards
const CARDS := ["shepherd", "gravlax", "ashes", "berrysoup"]
func drawer(p: Player) -> Array:
	var l := CARDS.filter(func(k: String) -> bool: return not knows(k)); if l.is_empty(): return []
	return ["interact", "Look in the drawer", func() -> void: known[l[0]] = true; p.act_out("reach_l" if Moves.kid.has("reach_l") else "point"); hear("wrap", p.position); G.sfx.ui("pickup", -6.0); G.ui.toast("A card, in an old, round hand: %s. \"%s\"" % [Recipes.named(l[0]), Recipes.of(l[0]).say], 6.0); G.main.save_game()]
