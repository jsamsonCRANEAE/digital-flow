class_name HotCorner
extends Craft
## The warm corner of The Full Basket: what there is today, Millet, who fills it into a bowl or a box, and eating it, here or wherever you sit down.
## What you carry stays warm for as long as you like. It is kept with the save, so a pie that was not eaten today is still a pie tomorrow.

## Name, cones, bowl or box, what is in it (foods.gd's words), and one true sentence. Soups and the two pies are the ones from the cook book.
const DISH := {
	"peasoup": ["Pea soup", 2, "bowl", [], "The peas were in water all night. Then they have all morning."], "beetsoup": ["Beetroot soup", 2, "bowl", [], "With a spoon of sour cream, right in the middle."], "carrotsoup": ["Carrot soup", 2, "bowl", [], "A spoon of honey in it, and nothing to chew."], "mushroom": ["Mushroom stew", 2, "bowl", [], "Mushrooms, cream, and a lot of thyme."],
	"chowder": ["Chowder", 2, "bowl", [], "Fish from the harbour, corn, and potatoes."], "soup": ["Fisherman's soup", 2, "bowl", [], "The fish goes in last, and only gets warm."],
	"shepherd": ["Lentil pie", 2, "box", [], "With lentils. Nobody you could meet is in it."], "fishpie": ["Fish pie", 2, "box", [], "The waves on top are made with a fork."],
	"roast": ["Roast potatoes", 1, "box", ["potato", "oil", "salt", "thyme"], "Turned twice, and left alone in between."], "roots": ["Roots from the spit", 2, "box", ["celeriac", "onion", "honey", "oil"], "Celeriac and onions. They go round and round until the edges are dark."],
	"cabbagepan": ["Fried cabbage", 1, "box", ["cabbage", "onion", "butter"], "Cut thin, and fried until it's brown."], "applepan": ["Apples and onions", 1, "box", ["apple", "onion", "butter"], "Sweet and salty at once. Try it."], "leekpan": ["Leeks and eggs", 1, "box", ["leek", "egg", "butter"], "Two minutes, and not one more."], "newpan": ["New potatoes", 1, "box", ["potato", "butter", "chive"], "Whole, with the skin on, in butter."],
	"peapan": ["Peas in butter", 1, "box", ["peapod", "butter", "salt"], "They only need to get warm."], "wildpan": ["Wild mushrooms", 1, "box", ["mushroom", "butter", "parsley"], "In a dry pan first. The butter comes after."], "cornpan": ["Corn and onions", 1, "box", ["corn", "onion", "butter"], "Off the cob, and into the pan."],
	"biscuit": ["An oat biscuit", 0, "hand", ["oats", "butter", "flour", "sugar"], "From the jar at the end of the counter."]}
## What is in the two kettles and in the pan, by season; the days take turns.
const KETTLE := [["peasoup", "beetsoup", "carrotsoup"], ["carrotsoup", "mushroom"], ["carrotsoup", "peasoup"], ["mushroom", "beetsoup", "carrotsoup"]]; const KETTLE2 := ["chowder", "soup"]; const PAN := [["cabbagepan", "applepan"], ["leekpan", "newpan"], ["peapan", "newpan"], ["wildpan", "cornpan"]]
const AT := [-1.60, -1.15, -0.68, -0.24, 0.18, 0.66, 1.18]; const FRONT := -3.45; const BACK := -5.06      # where each of the seven stands along the counter; where you stand, and where Millet does
## The words that have to be on a label, and which of our things they are about (docs/grocer.md).
const LABEL := {"flour": "gluten", "rye": "gluten", "oats": "gluten", "crumbs": "gluten", "bread": "gluten", "butter": "milk", "milk": "milk", "cream": "milk", "sour": "milk", "cheese": "milk", "egg": "egg", "fish": "fish", "stock": "celery", "celeriac": "celery", "mustard": "mustard"}
class Order:
	var who: Node3D; var id := ""; var t := 0.0; var wait := 0.0; var node: MeshInstance3D; var stage := 0; var done := Callable()

var shop: Grocery; var meals := {}; var today: Array = []; var orders: Array[Order] = []; var _n := -1; var _s := -1; var _rows := {}; var _gap := {}; var _pots: Array[MeshInstance3D] = []; var _spit: Node3D; var _menu: MeshInstance3D; var _steam := 0.0; var _check := 20.0; var tool: MeshInstance3D; var held := {}; var later := {}; var tickets: MeshInstance3D

func _init(s: Grocery) -> void: shop = s
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE; physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON
func _thing(id: String) -> MeshInstance3D: var n := shop.thing(id); add_child(n); return n
func _stands(id: String) -> MeshInstance3D: var n := shop.thing(id); shop.still.add_child(n); return n
static func named(id: String) -> String: return DISH[id][0] if DISH.has(id) else Stock.named(id)
static func said(id: String) -> String: var n := named(id); return n.substr(0, 1).to_lower() + n.substr(1)
static func cost(id: String) -> int: return DISH[id][1]
## Everything on the label that somebody may not be able to eat.
static func in_it(id: String) -> Array:
	var l: Array = DISH[id][3] if not (DISH[id][3] as Array).is_empty() else Recipes.of(id).need + (["fish"] if Recipes.fishy(id) else []); var o := []
	for k: String in l: if LABEL.has(k) and not LABEL[k] in o: o.append(LABEL[k])
	return o
static func menu(season: int, day: int) -> Array: return ["shepherd", "fishpie", "roast", "roots", KETTLE[season][day % KETTLE[season].size()], KETTLE2[day % 2], PAN[season][day % PAN[season].size()]]

# ---------------------------------------------------------------- what stands there
func begin() -> void:
	_spit = Node3D.new(); shop.still.add_child(_spit); _spit.position = Grocery.O + GroceryBuild.SPIT; var n := shop.thing("h_spit"); _spit.add_child(n); tool = _stands("w_tongs"); tool.visible = false; lay()
func lay() -> void: # once a day, and when the season turns
	_n = G.days.n; _s = G.season.now; today = menu(_s, _n)
	for n: Variant in _pots + [_menu, tickets]: if is_instance_valid(n): (n as Node).queue_free()
	_pots.clear(); var O := Grocery.O
	for i in 2: var k := _stands("h_kettle_" + today[4 + i]); k.position = O + GroceryBuild.KETTLES[i]; _pots.append(k)
	var pan := _stands("h_pan_" + today[6]); pan.position = O + GroceryBuild.PAN; _pots.append(pan)
	if _rows.is_empty():
		for q: Array in [["shepherd", 0, 6], ["fishpie", 1, 6], ["roast", 2, 1], ["roots", 3, 4]]:
			var l: Array[MeshInstance3D] = []
			for i in q[2]: var m := _stands("h_" + q[0]); m.position = O + Vector3(-4.28 - 0.20 * (i / 2), 0.965, AT[q[1]] + (0.0 if q[2] == 1 else (i % 2 - 0.5) * 0.20)); l.append(m)
			_rows[q[0]] = l
		for i in 8: var m := _stands("h_shepherd" if i < 4 else "h_fishpie"); m.position = O + Vector3(-4.46, 1.212, -1.70 + i * 0.205)
	_menu = MK.soon(_board); shop.still.add_child(_menu); tickets = MK.soon(_tickets); shop.still.add_child(tickets); for m: MeshInstance3D in [_menu, tickets]: m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.position = O
func _board() -> MeshInstance3D: # the blackboard over the oven
	var m := MK.new().of(MK.PLAIN); var t := Transform3D(Basis(Vector3.UP, PI / 2), Vector3(-5.805, 2.60, -0.03)); Grocery.write(m, "TODAY", t, 0.0155, Color("f6d98a"), 0.14); var s := 0.0118
	for i in today.size():
		var w := (named(today[i]) as String).to_upper(); var y := -0.115 - 0.092 * i; Grocery.write(m, w, t * Transform3D(Basis(), Vector3(-0.77 + (w.length() * 6 - 1) * s / 2, y, 0)), s, Grocery.CHALK, 0.12)
		for k in cost(today[i]): Grocery.cone(m, t * Transform3D(Basis(), Vector3(0.76 - 0.075 * k, y, 0)), 0.0105, Color("e0a860"))
	return Grocery._raw(m.work())
func _tickets() -> MeshInstance3D: # a card for each, and the one about the temperature
	var m := MK.new(); var x := -3.915
	for i in today.size(): # name above, what is in it below
		var z: float = AT[i]; var t := Transform3D(Basis(Vector3.UP, PI / 2), Vector3(x, 0.842, z)); m.of(MK.CLOTH).box(t, Vector3(0.20, 0.032, 0.004), 0.002, Color("f6eeda")).of(MK.PLAIN); var w: String = named(today[i]).to_upper(); var s := minf(0.0060, 0.37 / (w.length() * 6)); Grocery.write(m, w, t * Transform3D(Basis(), Vector3(0, 0.012, 0.006)), s, Color("4a3f5a"), 0.0); var l := in_it(today[i]); if not l.is_empty(): Grocery.write(m, " ".join(l).to_upper(), t * Transform3D(Basis(), Vector3(0, -0.016, 0.006)), minf(0.0040, 0.37 / (" ".join(l).length() * 6)), Color("a8403a"), 0.0)
	var t := Transform3D(Basis(Vector3.UP, PI / 2), Vector3(-4.165, 1.50, -0.95)); m.of(MK.PLAIN); Grocery.write(m, "KEPT AT 63 DEGREES OR MORE", t * Transform3D(Basis(), Vector3(0, 0.017, 0)), 0.0068, Color("ffe2ae"), 0.25); Grocery.write(m, "135 F IN AMERICA", t * Transform3D(Basis(), Vector3(0, -0.026, 0)), 0.0042, Color("d8c8a8"), 0.2)
	return Grocery._raw(m.work())

# ---------------------------------------------------------------- what they look like
const CRUST := Color("d29a4c"); const PAPER := Color("c9a06a")
static func model(id: String) -> MK:
	var m := MK.new(); var k := id.substr(2)
	if k.begins_with("kettle_"): # a black one, with the lid pushed back and a ladle in it
		var q: Array = Recipes.of(k.substr(7)).plate; m.of(MK.IRON).lathe([Vector2(0.001, 0.0), Vector2(0.12, 0.0), Vector2(0.165, 0.04), Vector2(0.172, 0.16), Vector2(0.158, 0.20), Vector2(0.168, 0.215), Vector2(0.148, 0.215), Vector2(0.145, 0.19), Vector2(0.155, 0.15)], Transform3D(), Ware.IRON, 24).of(MK.BRASS).torus(Vector3(0, 0.212, 0), 0.158, 0.008, Ware.BRASS, 24, 5)
		m.of(MK.GLAZE).cyl(Vector3(0, 0.155, 0), Vector3(0, 0.172, 0), 0.150, 0.150, Color(q[1]), 22).of(MK.PLAIN); var l: Array = q[2] if not (q[2] as Array).is_empty() else [Color(q[1]).lightened(0.25).to_html(false)]; for i in 14: var a := i * 2.4; var r := 0.12 * sqrt((i + 0.5) / 14.0); m.box(Transform3D(Basis.from_euler(Vector3(0.3, a, 0.2)), Vector3(cos(a) * r, 0.174, sin(a) * r)), Vector3(0.016, 0.007, 0.013), 0.004, Color(l[i % l.size()]))
		m.of(MK.IRON).append(MK.new().of(MK.IRON).lathe([Vector2(0.158, 0.0), Vector2(0.145, 0.015), Vector2(0.05, 0.035), Vector2(0.001, 0.038)], Transform3D(), Ware.IRON.lightened(0.05), 22).of(MK.BRASS).ball(Vector3(0, 0.05, 0), Vector3.ONE * 0.018, Ware.BRASS, 8), Transform3D(Basis(Vector3.BACK, 1.15), Vector3(-0.15, 0.30, 0.0)))
		return m.append(Ware.make("ladle"), Transform3D(Basis(Vector3.BACK, 0.35) * Basis(Vector3.RIGHT, 0.25), Vector3(0.02, 0.13, 0.02)))
	if k.begins_with("pan_"):
		m.append(Ware.make("pan"), Transform3D(Basis(Vector3.UP, -PI / 2).scaled(Vector3(1.05, 1.0, 1.05)), Vector3.ZERO)); _heap(m, k.substr(4), 0.125, 40, 0.012); return m
	match k:
		"shepherd": # round, with a lid of crust and a star cut in it
			m.of(MK.PLAIN).lathe([Vector2(0.001, 0.0), Vector2(0.068, 0.0), Vector2(0.083, 0.045), Vector2(0.001, 0.045)], Transform3D(), CRUST.darkened(0.12), 18, 0, 0, 12, 0.03).ball(Vector3(0, 0.043, 0), Vector3(0.076, 0.020, 0.076), CRUST, 16); for i in 12: var a := i * TAU / 12; m.ball(Vector3(cos(a) * 0.078, 0.047, sin(a) * 0.078), Vector3(0.014, 0.010, 0.014), CRUST.lightened(0.10 * (i % 2)), 6)
			m.of(MK.GLAZE); for i in 3: m.box(Transform3D(Basis(Vector3.UP, i * PI / 3), Vector3(0, 0.061, 0)), Vector3(0.030, 0.004, 0.006), 0.002, Color("6a4326"))
		"fishpie": # a small dish with waves of mash
			m.of(MK.GLAZE).box(Transform3D(Basis(), Vector3(0, 0.022, 0)), Vector3(0.085, 0.022, 0.075), 0.010, Ware.CREAM).of(MK.PLAIN); for i in 5: for j in 6: m.ball(Vector3(-0.060 + i * 0.030, 0.045 + 0.005 * sin(j * 1.7 + i), -0.055 + j * 0.022), Vector3(0.018, 0.011, 0.014), Color("f2d48a").lerp(Color("c98a3e"), 0.30 * ((i * 3 + j) % 3)), 7)
		"roast": # a tray of them
			m.append(Ware.make("tray"), Transform3D(Basis(Vector3.UP, PI / 2).scaled(Vector3(1.05, 1, 1.15)), Vector3(-0.10, 0, 0))); var r := RandomNumberGenerator.new(); r.seed = 3; for i in 40: m.of(MK.PLAIN).ball(Vector3(-0.10 + r.randf_range(-0.12, 0.12), 0.025 + 0.022 * (i / 24), r.randf_range(-0.16, 0.16)), Vector3(0.028, 0.019, 0.022), Color("e0a848").lerp(Color("a8662c"), r.randf() * 0.6), 8); if i % 3 == 0: m.of(MK.NEEDLE).ball(Vector3(-0.10 + r.randf_range(-0.12, 0.12), 0.055, r.randf_range(-0.16, 0.16)), Vector3(0.010, 0.004, 0.004), Color("6a8a52"), 4)
		"roots": for i in 3: m.of(MK.PLAIN).ball(Vector3(0.0, 0.030 + 0.004 * i, -0.05 + i * 0.05), Vector3(0.060, 0.030, 0.030), Color("c98a3e").lerp(Color("f0dcae"), 0.25 * i), 10); m.ball(Vector3(0.03, 0.055, 0.0), Vector3(0.028, 0.022, 0.028), Color("8a3a54"), 9)
		"spit": # turns in front of the fire
			m.of(MK.IRON).cyl(Vector3(0, 0, -0.72), Vector3(0, 0, 0.72), 0.010, 0.010, Ware.STEEL, 6); for i in 4: var z := -0.54 + i * 0.36; m.of(MK.PLAIN).ball(Vector3(0, 0, z), Vector3(0.090, 0.086, 0.078), Color("d8a45a"), 14).ball(Vector3(0.04, 0.045, z + 0.01), Vector3(0.05, 0.045, 0.05), Color("9a5a2c"), 9).ball(Vector3(-0.05, -0.03, z), Vector3(0.045, 0.05, 0.05), Color("f0dcae"), 9)
			for i in 3: m.of(MK.PLAIN).ball(Vector3(0, 0, -0.36 + i * 0.36), Vector3(0.055, 0.055, 0.050), Color("8a3a54"), 11)
		"biscuit": m.of(MK.PLAIN).cyl(Vector3.ZERO, Vector3(0, 0.014, 0), 0.042, 0.040, Color("d09a54"), 14); for i in 8: m.ball(Vector3(cos(i * 2.4) * 0.024, 0.015, sin(i * 2.4) * 0.024), Vector3(0.007, 0.004, 0.006), Color("ecd6a0"), 5)
		"bowl": m.of(MK.CLOTH).lathe([Vector2(0.001, 0.0), Vector2(0.056, 0.0), Vector2(0.092, 0.052), Vector2(0.096, 0.056), Vector2(0.088, 0.056), Vector2(0.052, 0.010), Vector2(0.001, 0.010)], Transform3D(), PAPER, 20).torus(Vector3(0, 0.030, 0), 0.079, 0.004, Color("c9605f"), 20, 4)
		"box": for s: float in [-1.0, 1.0]: m.of(MK.CLOTH); GroceryBuild._b(m, s * 0.092 - 0.004, s * 0.092 + 0.004, 0.0, 0.045, -0.072, 0.072, PAPER, 0.0); GroceryBuild._b(m, -0.096, 0.096, 0.0, 0.045, s * 0.072 - 0.004, s * 0.072 + 0.004, PAPER.darkened(0.05), 0.0); GroceryBuild._b(m, -0.092, 0.092, 0.0, 0.010, -0.072, 0.072, PAPER.darkened(0.1), 0.0)
		"lid": m.of(MK.CLOTH); GroceryBuild._b(m, -0.098, 0.098, 0.048, 0.062, -0.076, 0.076, PAPER.lightened(0.06), 0.003); GroceryBuild._b(m, -0.030, 0.030, 0.060, 0.068, -0.030, 0.030, Color("c9605f"), 0.0)
		"rlid": m.of(MK.CLOTH).cyl(Vector3(0, 0.056, 0), Vector3(0, 0.068, 0), 0.099, 0.094, PAPER.lightened(0.06), 20).cyl(Vector3(0, 0.066, 0), Vector3(0, 0.073, 0), 0.030, 0.030, Color("c9605f"), 10)
	return m
## What lies in a box or a pan: pieces in the colours of what it is made of.
static func _heap(m: MK, id: String, r: float, n: int, y: float) -> void:
	var c: Array = {"cabbagepan": ["cfd89a", "a8b46a", "9a6a34"], "applepan": ["ecd494", "c8603a", "9a5a6a"], "leekpan": ["c9d690", "fbe08a", "f6c84a"], "newpan": ["ecd08a", "e0bf7c", "6fb04e"], "peapan": ["86b84a", "6fa03c", "a8cc6a"], "wildpan": ["d89a34", "a87c54", "4f9a3f"], "cornpan": ["f4cf4a", "e0b030", "c98a6a"], "roast": ["e0a848", "c0823a", "a8662c"], "roots": ["e0b468", "9a5a2c", "8a3a54"]}[id]; var g := RandomNumberGenerator.new(); g.seed = hash(id)
	for i in n: var a := i * 2.4; var d := r * sqrt((i + 0.5) / n); var big: float = 0.020 if id in ["newpan", "roast", "roots"] else 0.013; m.of(MK.PLAIN).ball(Vector3(cos(a) * d, y + 0.012 * (1.0 - d / r) + g.randf_range(0.0, 0.008), sin(a) * d), Vector3(big, big * 0.7, big * g.randf_range(0.7, 1.1)), Color(c[g.randi() % 3] as String), 7)
static func food(id: String) -> MK:
	if DISH[id][2] == "bowl": return Foods.plated(["deep", Recipes.of(id).plate[1], Recipes.of(id).plate[2], Recipes.of(id).plate[3]])
	var m := MK.new(); if id in ["shepherd", "fishpie"]: return m.append(model("h_" + id), Transform3D(Basis.from_scale(Vector3(0.92, 0.9, 0.85)), Vector3(0, 0.010, 0)))
	_heap(m, id, 0.062, 26, 0.018); return m

# ---------------------------------------------------------------- ordering
## Which of them you stand in front of.
func seen(p: Player) -> String:
	var at := p.position - Grocery.O; if at.x > -2.95 or at.x < -3.95 or at.z < -2.1 or at.z > 1.75 or G.fwd(p.cam_yaw).x > 0.35: return ""
	var z := at.z + clampf(G.fwd(p.cam_yaw).z, -0.7, 0.7) * 0.9; var best := 0; for i in AT.size(): if absf(AT[i] - z) < absf(AT[best] - z): best = i
	return today[best]
func order(p: Player, id: String) -> void:
	var n := cost(id); var free := G.goods.cones < n; if not free: G.goods.cones -= n; G.days.tally("spent", n); G.goods.earn(0); G.ui.purse()
	pocket(p, id); shop.bought(p, [id]); G.main.save_game(); G.sfx.ui("point", -10.0, 1.1); var o := ask(p, id); o.done = _handed.bind(p, free); if orders.size() == 1 or not G.ui.bubbles.has(shop.millet): shop.millet.say(["One %s, coming up." % said(id), "%s! Good choice. I think so every time." % named(id), "%s. Mind, it's hot." % named(id)][(G.days.n + orders.size()) % 3] if not free else "No cones? Then it's on the house.", p)
## Somebody would like something: a player, or whoever else stands there.
func ask(who: Node3D, id: String) -> Order: var o := Order.new(); o.who = who; o.id = id; orders.append(o); return o
func _handed(p: Player, _free: bool) -> void: if is_instance_valid(p): later.erase(p); G.pad.buzz(0.15, 0.0, 0.06)
## In your pocket, so to speak: what you will eat when you sit down. Each of you has their own.
func pocket(p: Player, id: String) -> void: (meals.get_or_add(str(p.peg), []) as Array).append(id)
func mine(p: Player) -> Array: return meals.get(str(p.peg), [])
func waiting(p: Player) -> bool: return orders.any(func(o: Order) -> bool: return o.who == p)
func biscuit(p: Player) -> void: pocket(p, "biscuit"); hear("plate", p.position, -10.0, 1.5); shop.millet.say(["Here you are. Sit down with it, or the crumbs follow you.", "One for the way."][G.days.n % 2], p)
func offer(p: Player) -> Array:
	var c := shop.carry.cart(p); c.hot = ""; var at := p.position - Grocery.O; if c.act != "": return []
	if G.flat(at - Vector3(-3.55, 0, 1.72)).length() < 0.42 and not "biscuit" in mine(p): c.hot = "biscuit"; return ["interact", "Ask for a biscuit", biscuit.bind(p)]
	var id := seen(p); if id == "" or shop.queue_waits(p): return []
	c.hot = id; if waiting(p): return []
	return ["interact", "%s, please: %s" % [named(id), Basket.cones(cost(id))], order.bind(p, id)]
## Millet: to the right place, a bowl or a box, the ladle or the tongs, a lid on it, and over the counter.
func _serve(dt: float) -> void:
	var m := shop.millet; if m == null or m.head == null: return
	while not orders.is_empty() and (not is_instance_valid(orders[0].who) or orders[0].who is Player and not Grocery.here(orders[0].who)): _drop(orders.pop_front())
	if orders.is_empty():
		tool.visible = false; m.hands = [Vector3.INF, Vector3.INF]; _check -= dt; if _check < 0.0: _look_after(m)
		return
	var o := orders[0]; var i := maxi(0, today.find(o.id)); var z: float = AT[i]; var place := Grocery.O + Vector3(BACK, 0, clampf(z, -1.7, 1.25)); var dish := Grocery.O + Vector3(-4.42, 1.02, z); var bowl: bool = DISH[o.id][2] == "bowl"; o.wait += dt
	if o.stage == 0: o.stage = 1; m.go(place, dish, 2.0)
	if not m.there() and o.wait < 6.0: return
	var was := o.t; o.t += dt; var hold := Grocery.O + Vector3(-4.86, 1.00, z + 0.16); var u := clampf((o.t - 0.35) / 1.3, 0.0, 1.0); var dip := absf(sin(u * PI * 2.0)); m.busy = 0.4; m.eyes_on = dish
	if o.node == null: o.node = _box(o.id); o.node.global_transform = Transform3D(Basis(), hold); o.node.reset_physics_interpolation(); (o.node.get_child(0) as Node3D).visible = false; hear("wrap", hold, -12.0, 1.3); _take(o.id)
	o.node.global_transform = Transform3D(Basis(), hold) if o.t < 2.2 else o.node.global_transform; m.hands[0] = hold; var tip := dish.lerp(hold + Vector3(0, 0.10, 0), dip); m.hands[1] = tip + Vector3(-0.10, 0.16, 0) if o.t < 1.7 else hold + Vector3(0, 0.08, 0.05)
	tool.visible = o.t < 1.7; tool.global_transform = Transform3D(Basis(Vector3.BACK, 0.45), tip) if not bowl else Transform3D(Basis(Vector3.BACK, 0.30), tip + Vector3(0, -0.05, 0)); _tool("w_ladle" if bowl else "w_tongs")
	if was < 0.8 and o.t >= 0.8: hear("serve" if bowl else "drop_in", dish, -4.0, 1.0); (o.node.get_child(0) as Node3D).visible = true
	if was < 1.35 and o.t >= 1.35: hear("serve" if bowl else "drop_in", dish, -7.0, 1.1)
	if was < 1.9 and o.t >= 1.9: (o.node.get_child(1) as Node3D).visible = true; hear("wrap", hold, -8.0, 1.2)
	if o.t >= 2.2 and o.stage < 2:
		o.stage = 2; m.hands = [Vector3.INF, Vector3.INF]; var to: Vector3 = (o.who as Kid).chest() + Vector3(-0.25, 0, 0) if o.who is Kid else o.who.global_position + Vector3(-0.25, 0.6, 0); send(o.node, Transform3D(Basis(), to), 0.45, 0.16); m.joy = 0.8
	if o.t >= 2.7:
		orders.pop_front(); _drop(o); if o.done.is_valid(): o.done.call()
func _drop(o: Order) -> void: if is_instance_valid(o.node): o.node.queue_free()
var _tool_is := "w_tongs"
func _tool(k: String) -> void:
	if k == _tool_is: return
	_tool_is = k; var was := tool; tool = _stands(k); tool.global_transform = was.global_transform; tool.visible = was.visible; was.queue_free()
## One less on the tray, until the next tray comes out of the oven.
func _take(id: String) -> void:
	if not _rows.has(id): return
	var l: Array = _rows[id]; if l.size() < 2: return
	for n: MeshInstance3D in l: if n.visible: n.visible = false; _gap[id] = 22.0; return
func _look_after(m: Clerk) -> void: # a look at the thermometer. Nothing in there is ever colder than it may be
	if _check > -0.1: m.go(Grocery.O + Vector3(BACK, 0, -0.9), Grocery.O + Vector3(-4.4, 1.0, -0.9))
	if m.there(): m.hands[1] = Grocery.O + Vector3(-4.55, 1.05, -0.9); m.eyes_on = m.hands[1]
	if _check < -4.5: _check = randf_range(35.0, 60.0); m.hands[1] = Vector3.INF; m.eyes_on = Vector3.INF; m.home(Grocery.O + Vector3(-3.0, 0, 0.1)); var p := G.nearest(m.position); if Grocery.here(p) and p.position.distance_to(m.position) < 3.2 and not G.ui.bubbles.has(m): m.say("%d degrees. That's how it should be." % (66 + (G.days.n * 7) % 8), p)

# ---------------------------------------------------------------- in your hands, and eating it
## A bowl or a box: first child what is in it, second the lid.
func _box(id: String) -> MeshInstance3D:
	var k: String = DISH[id][2] if DISH.has(id) else "hand"
	if k == "hand": var e := _thing("h_empty"); e.add_child(shop.thing("h_biscuit" if id == "biscuit" else id)); e.add_child(shop.thing("h_empty")); return e
	var n := _thing("h_" + k); var f := shop.thing("f_" + id); n.add_child(f); var l := shop.thing("h_rlid" if k == "bowl" else "h_lid"); l.visible = false; n.add_child(l); return n
func _hold(p: Player) -> void: # carried in front of you, as long as your hands are free
	var l := mine(p); var id: String = "" if l.is_empty() or waiting(p) else l[0]; var c: Basket.Cart = shop.carry.of.get(p); var eat: bool = G.feast.eaters.has(p); var h: Array = held.get(p, ["", null])
	var show_: bool = id != "" and not eat and p.mode == "free" and DISH.has(id) and id != "biscuit" and (c == null or c.kind == "" and c.bag == null) and p.charge < 0.0 and p.pack_t < 0.0 and not p.in_fight and p.mug <= 0.0 and not G.snap.up(p)
	if h[0] != (id if show_ or eat else ""):
		if is_instance_valid(h[1]) and not eat: (h[1] as Node).queue_free(); p.grips = {} if not G.cook.up(p) else p.grips
		if not eat: h = [id, _box(id)] if show_ else ["", null]; held[p] = h; if show_: (h[1].get_child(1) as Node3D).visible = true; _lap(p, h[1]); (h[1] as Node3D).reset_physics_interpolation()
	if show_ and is_instance_valid(h[1]): (h[1].get_child(1) as Node3D).visible = true; _lap(p, h[1]); p.grips = {"l": (h[1] as Node3D).global_position + Basis(Vector3.UP, p.yaw) * Vector3(-0.09, 0.02, 0), "r": (h[1] as Node3D).global_position + Basis(Vector3.UP, p.yaw) * Vector3(0.09, 0.02, 0), "k": 1.0}
func _lap(p: Player, n: Node3D) -> void: var b := Basis(Vector3.UP, p.yaw); n.global_transform = Transform3D(b, p.position + b * Vector3(0, 0.50, -0.34) * p.size)
## Wherever you sit: here, by the campfire, at home. Asked for first, because it smells best.
func meal(p: Player) -> Array:
	if p.mode != "sit" or p.lap != 0: later.erase(p); return []
	if G.feast.eaters.has(p) or mine(p).is_empty() or later.has(p) or waiting(p) or p.cozy < 0.5 or G.fish.at(p) or G.snap.up(p) or G.house.tv.holder == p: return []
	return ["interact", "Eat %s" % _the(mine(p)[0]), eat.bind(p), "roll", "Later", func() -> void: later[p] = true]
static func _the(id: String) -> String: return {"pear": "a pear", "plum": "the plums", "clementine": "a clementine", "bun": "a cinnamon bun", "biscuit": "the biscuit"}.get(id, "the " + said(id))
func eat(p: Player) -> void:
	var id: String = mine(p)[0]; var n := _box(id); var b := Basis(Vector3.UP, p.yaw); var at := p.position + b * Vector3(0, 0.55, -0.30); var q := p.position - Grocery.O; if Grocery.here(p) and q.z < 3.0: at = p.position + b * Vector3(0, 0.0, -0.46); at.y = Grocery.O.y + 0.735      # there is a table in front of the stools
	n.global_transform = Transform3D(b, at); n.reset_physics_interpolation(); (n.get_child(1) as Node3D).visible = false; held[p] = [id, n]; p.mug = 0.0; hear("wrap", at, -10.0, 1.4); G.feast.eaters[p] = {"plate": n, "u": 0.0, "next": 0.9, "dish": {"id": id, "how": {}}, "own": false}
func _eaten() -> void:
	for p: Variant in held.keys():
		var h: Array = held[p]
		if not is_instance_valid(p) or not p in G.players: if is_instance_valid(h[1]): (h[1] as Node).queue_free()
		if not is_instance_valid(p) or not p in G.players: held.erase(p); continue
		var e: Dictionary = G.feast.eaters.get(p, {}); if e.is_empty() or not is_instance_valid(h[1]) or e.plate != h[1]: continue
		if e.get("full", false) or float(e.u) >= 1.0: # all gone
			G.feast.eaters.erase(p); if is_instance_valid(e.get("spoon")): (e.spoon as Node).queue_free()
			mine(p).erase(h[0]); (p as Player).grips = {}; (p as Player).warm = maxf((p as Player).warm, 120.0); (h[1] as Node).queue_free(); held[p] = ["", null]; G.turn(p, func() -> void: G.ui.toast("That was %s. %s" % [_the(h[0]), ["Warm all the way down.", "Nothing left but the box.", "Your toes noticed."][G.days.n % 3] if DISH.has(h[0]) and h[0] != "biscuit" else "Gone."], 3.5)); G.days.about("ate", str(h[0]), 1.0, p); G.main.save_game()

# ---------------------------------------------------------------- every step, every picture
func step(dt: float) -> void:
	_t += dt; _step_fly(dt); if _n != G.days.n or _s != G.season.now: lay()
	_serve(dt); for p in G.players: _hold(p)
	_eaten(); for k: String in _gap.keys(): _gap[k] -= dt; if _gap[k] < 0.0: _gap.erase(k); for n: MeshInstance3D in _rows[k]: n.visible = true
func draw(dt: float) -> void:
	if _spit: _spit.rotation.z = _t * 0.55
	_steam -= dt; if _steam > 0.0: return
	_steam = 0.16; var O := Grocery.O; var i := randi() % 5; var at: Vector3 = [GroceryBuild.KETTLES[0] + Vector3(0.02, 0.22, 0), GroceryBuild.KETTLES[1] + Vector3(0.02, 0.22, 0), GroceryBuild.PAN + Vector3(0, 0.06, 0), Vector3(-4.42, 1.08, randf_range(-1.7, -0.3)), GroceryBuild.SPIT + Vector3(0.05, 0.1, randf_range(-0.5, 0.5))][i]
	G.fx.emit(Fx.SMOKE, O + at + Vector3(randf_range(-0.05, 0.05), 0, randf_range(-0.05, 0.05)), Vector3(0, randf_range(0.22, 0.38), 0), randf_range(1.2, 2.0), 0.05, -0.04, 0.5, 0.16, Color(1, 1, 1, 0.34 if i < 3 else 0.16))
	for p in G.players: var h: Array = held.get(p, ["", null]); if is_instance_valid(h[1]) and DISH.has(h[0]) and randf() < 0.5: G.fx.emit(Fx.SMOKE, (h[1] as Node3D).global_position + Vector3(0, 0.08, 0), Vector3(0, 0.25, 0), 1.2, 0.035, -0.04, 0.5, 0.10, Color(1, 1, 1, 0.30))
func clear() -> void: # the night, the title: orders are in your pocket already
	for o in orders: _drop(o)
	orders.clear(); later.clear()
func dump() -> Dictionary: return meals.duplicate(true)
func restore(d: Dictionary) -> void:
	meals = {}; for k: String in d: meals[k] = (d[k] as Array).filter(func(q: Variant) -> bool: return q is String and (DISH.has(q) or Stock.EXTRA.has(q)))
