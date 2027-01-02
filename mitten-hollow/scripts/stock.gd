class_name Stock
extends RefCounted
## What lies where in The Full Basket, what is in season, what it weighs, and one true sentence about each thing (docs/grocer.md says where that is from).
## Everything the cook book needs is foods.gd's, at foods.gd's prices. Here is only what this room adds: things of the season, and things to eat out of your hand.

## id: name, cones, what it is on your shelf at home ("": you eat it as it is), how many portions of that
const EXTRA := {
	"pear": ["Pears", 1, "", 1], "plum": ["Plums", 1, "", 1], "clementine": ["Clementines", 1, "", 1], "strawberry": ["Strawberries", 1, "", 1], "peapod": ["Peas in the pod", 1, "", 1], "radish": ["Radishes", 1, "", 1], "rhubarb": ["Rhubarb", 1, "", 1], "bun": ["Cinnamon buns", 1, "", 1],
	"raspberry": ["Raspberries", 1, "berry", 2], "newpotato": ["New potatoes", 1, "potato", 2], "ramsons": ["Ramsons", 1, "garlic", 4], "springonion": ["Spring onions", 1, "onion", 3], "cob": ["Corn on the cob", 1, "corn", 2], "chanterelle": ["Wild mushrooms", 1, "mushroom", 2], "kale": ["Kale", 1, "cabbage", 2]}
## The table in the middle, by season: winter, spring, summer, autumn.
const SEASON := [["clementine", "kale", "pear", "beet"], ["rhubarb", "radish", "springonion", "ramsons"], ["strawberry", "newpotato", "raspberry", "peapod"], ["plum", "cob", "pear", "chanterelle"]]
const SAYS := {
	"apple": "Apples give off a gas that ripens everything near them. So they live by the door, and the carrots across the room.", "carrot": "Beside apples they turn bitter. That's why they are all the way over here.", "potato": "The sack is for the dark. In the light, potatoes go green.", "onion": "Never rained on, never chilled. Onions like it dry.", "garlic": "Dry, and not in the cold. That's all garlic asks for.",
	"lemon": "They came a long way, by sea.", "mushroom": "It never rains on these. They wouldn't forgive it.", "leek": "Leeks like the mist. Sand lives between the leaves.", "cabbage": "Cool and damp, and it keeps for months.", "beet": "One of the roots that keep all winter.",
	"dill": "Herbs stand in the mist, like the big leaves.", "parsley": "It goes in at the very end.", "chive": "An onion for people in a hurry.", "thyme": "Rub it, and smell your mitten.", "bay": "Put it in, and take it out again before you eat.", "juniper": "Dried. Six of them are enough for a whole fish.",
	"milk": "In the far corner, as in most shops. So you walk past everything else.", "cream": "The older ones stand in front. New ones go in behind.", "butter": "In the cold, next to the milk.", "sour": "One spoon, on top, in the middle.", "yeast": "It's alive. In the cold it sleeps.", "berry": "Picked in August, and frozen.",
	"cheese": "It's cut with a wire, and wrapped in paper, so that it can breathe.", "egg": "Not in the cold. Nobody has washed them, so the shell still has its coat.", "bread": "From Crumb, who bakes at the other end of the Lane.", "fish": "On ice that melts all day. That keeps it just about at nought.",
	"flour": "A scoop is enough for four dishes.", "rye": "Dark, and a bit serious.", "oats": "Breakfast, or a coat for a herring.", "sugar": "Take a scoop. It makes six dishes sweet.", "lentil": "Small, brown, and better than they look.", "crumbs": "Yesterday's bread. Nothing gets thrown away here.",
	"corn": "In a jar, for when it isn't autumn.", "pea": "Dried yellow ones. They have been in water overnight already.", "stock": "First in, first out: the front one is the oldest.", "honey": "Slow to leave the spoon.", "mustard": "It bites back.", "oil": "Pressed from rape seed.", "salt": "From the sea.", "pepper": "Crack it, don't pour it.", "cinnamon": "It's the bark of a tree.", "soda": "For bread that can't wait.", "paper": "For parcels that go into the oven.",
	"pear": "Pears do the same as apples: everything near them ripens faster.", "plum": "Late summer and early autumn, and then that's that until next year.", "clementine": "They come from the south, in the middle of winter.", "strawberry": "Never more than two deep, or the bottom ones turn to jam.", "peapod": "Press the seam, and it opens.", "radish": "One of the first things to grow in spring.", "rhubarb": "Only the stalks. The leaves stay in the garden.", "bun": "Crumb rolls them before anybody is up.",
	"raspberry": "Two layers, no more. They bruise when you look at them.", "newpotato": "The skin comes off if you rub it. At home they go with the potatoes.", "ramsons": "Wild garlic. Use it where the book says garlic.", "springonion": "Young ones, with the green still on. Use them as onions.", "cob": "At home it goes with the corn.", "chanterelle": "Somebody knows where these grow, and won't say. Use them as mushrooms.", "kale": "Use it where the book says cabbage."}
## What a bag of it weighs, more or less, in grams. For the scale; the price has nothing to do with it.
const GRAMS := {"apple": 640, "carrot": 420, "potato": 900, "onion": 480, "garlic": 60, "lemon": 430, "mushroom": 300, "leek": 380, "cabbage": 1150, "beet": 520, "pear": 560, "plum": 400, "clementine": 480, "strawberry": 500, "peapod": 350, "radish": 220, "rhubarb": 450, "raspberry": 250, "newpotato": 800, "ramsons": 50, "springonion": 120, "cob": 560, "chanterelle": 250, "kale": 300, "dill": 25, "parsley": 30, "chive": 25, "thyme": 20, "flour": 500, "rye": 450, "oats": 400, "sugar": 500, "lentil": 400, "crumbs": 200}
const WHERE := {"window": "under the window", "rack": "where it rains, on the right", "table": "on the table in the middle", "jars": "on the wall of jars", "bins": "in the bins with the scoops", "cold": "in the cold cupboard", "ice": "on the ice, at the back", "till": "on Barley's counter", "bread": "on the bread shelf", "top": "on top of the bins"}

static func has(id: String) -> bool: return Foods.LIST.has(id) or EXTRA.has(id) or id == "fish"
static func named(id: String) -> String: return EXTRA[id][0] if EXTRA.has(id) else (Foods.named(id) if id != "fish" else Friends._cap(Foods.fish_name(Grocer.today("grocer"))))
static func said(id: String) -> String: var n := named(id); return n.substr(0, 1).to_lower() + n.substr(1)
static func cost(id: String) -> int: return EXTRA[id][1] if EXTRA.has(id) else (Grocer.ICE if id == "fish" else Foods.cost(id))
## Does it go into your hand and not onto the shelf at home?
static func bite(id: String) -> bool: return EXTRA.has(id) and EXTRA[id][2] == ""
## What it is called on your shelf: new potatoes are potatoes there.
static func home(id: String) -> String: return EXTRA[id][2] if EXTRA.has(id) else id
static func packs(id: String) -> int: return int(EXTRA[id][3]) if EXTRA.has(id) else (1 if id == "fish" else int(Foods.LIST[id][2]))
static func loose(id: String) -> bool: return GRAMS.has(id)

# ---------------------------------------------------------------- where everything lies
class Spot:
	var id := ""; var dept := ""; var how := ""; var t := Transform3D(); var size := Vector2(0.86, 0.44); var eye := Vector3.ZERO; var out := Vector3.ZERO      # out: where you stand for it, seen from there; eye: the middle of it
	var first := 0; var n := 0; var left := 0; var fill := 0.0      # its things in the big heap of that kind: from which on, how many, how many still lie there, and when it is filled up again
static func _spot(id: String, dept: String, how: String, t: Transform3D, size: Vector2, out: Vector3) -> Spot: var s := Spot.new(); s.id = id; s.dept = dept; s.how = how; s.t = t; s.size = size; s.eye = t * Vector3(0, 0.08, 0); s.out = out; return s
static func spots(season: int) -> Array[Spot]:
	var o: Array[Spot] = []; var B := GroceryBuild; var w := ["apple", "apple", "lemon", "lemon", "onion", "garlic", "mushroom", "mushroom", "potato", "potato"]
	for i in 10: o.append(_spot(w[i], "window", how(w[i]), B.at_window(i / 2, i % 2), Vector2(0.82, 0.42), Vector3(0, 0, -1)))
	w = ["carrot", "leek", "dill", "carrot", "leek", "parsley", "cabbage", "beet", "chive", "cabbage", "kale" if season == 0 else "beet", "thyme"]
	for i in 12: o.append(_spot(w[i], "rack", how(w[i]), B.at_rack(i / 3, i % 3), Vector2(0.70, 0.30), Vector3(-1, 0, 0)))
	var q: Array = SEASON[season]; for i in 6: o.append(_spot(q[[0, 1, 0, 2, 3, 2][i]], "table", how(q[[0, 1, 0, 2, 3, 2][i]]), B.at_table(i % 3, 1 - i / 3), Vector2(0.68, 0.40), Vector3(0, 0, 1 if i < 3 else -1)))
	w = ["soda", "corn", "honey", "bay", "paper", "pea", "mustard", "juniper", "soda", "stock", "salt", "cinnamon", "paper", "oil", "pepper", "stock"]
	for i in 16: var x := lerpf(B.JARS.x, B.JARS.y, (i / 4 + 0.5) / 4.0); o.append(_spot(w[i], "jars", how(w[i]), Transform3D(Basis(Vector3.UP, PI), Vector3(x, B.SHELF[i % 4], -B.Z + 0.24)), Vector2(0.76, 0.26), Vector3(0, 0, 1)))
	w = ["flour", "rye", "oats", "sugar", "lentil", "crumbs"]; for i in 6: o.append(_spot(w[i], "bins", "bin", Transform3D(Basis(Vector3.UP, PI), Vector3(B.MIDDLE.position.x + 0.265 + i * 0.43, 0.605, B.MIDDLE.end.y - 0.185)), Vector2(0.30, 0.28), Vector3(0, 0, 1)))
	w = ["milk", "cream", "sour", "butter", "yeast", "berry"]; for i in 6: o.append(_spot(w[i], "cold", how(w[i]), Transform3D(Basis(Vector3.UP, PI / 2), Vector3(5.66, [0.38, 0.80, 1.22][i % 3], -2.05 if i < 3 else -2.75)), Vector2(0.60, 0.34), Vector3(-1, 0, 0)))
	o.append(_spot("fish", "ice", "fish", B.at_ice(), Vector2(2.0, 0.7), Vector3(0, 0, 1))); o.append(_spot("cheese", "till", "one", Transform3D(Basis(), B.CHEESE + Vector3(0, 0.02, 0)), Vector2(0.3, 0.3), Vector3(0, 0, 1)))
	for i in 3: o.append(_spot("bun" if i == 2 else "bread", "bread", how("bun" if i == 2 else "bread"), B.at_bread(i), Vector2(1.36, 0.42), Vector3(-1, 0, 0)))
	o.append(_spot("egg", "top", "nest", Transform3D(Basis(Vector3.UP, PI), Vector3(1.15, 1.13, -1.33)), Vector2(0.5, 0.4), Vector3(0, 0, 1))); return o
static func how(id: String) -> String:
	if id in ["carrot", "leek", "rhubarb", "cob", "springonion", "radish", "ramsons", "peapod"]: return "rows"
	if id in ["dill", "parsley", "chive", "thyme"]: return "glass"
	if id in ["strawberry", "raspberry"]: return "punnet"
	if id in ["cabbage", "kale"]: return "heads"
	if id in ["bread", "bun"]: return "loaves"
	if Foods.LIST.has(id) and not Foods.ROOT.has(id): return "jars"
	return "pile"
## How they lie, in the crate's own directions, -z towards you. The first one in the list is the first one you take: in front, and on top.
static func lay(id: String, how_: String, size: Vector2, sd := 1) -> Array[Transform3D]:
	var o: Array[Transform3D] = []; var r := RandomNumberGenerator.new(); r.seed = hash(id) + sd; var k: float = {"potato": 1.15, "mushroom": 1.25, "garlic": 1.3, "plum": 1.0}.get(id, 1.1)
	var grid := func(dx: float, dz: float, y: float, inset: float, turn: Callable) -> void:
		var nx := maxi(1, int((size.x - inset) / dx)); var nz := maxi(1, int((size.y - inset) / dz))
		for j in nz: for i in nx: o.append(Transform3D(turn.call() as Basis, Vector3((i - (nx - 1) * 0.5) * dx + r.randf_range(-0.05, 0.05) * dx, y, (j - (nz - 1) * 0.5) * dz + r.randf_range(-0.05, 0.05) * minf(dz, 0.3))))
	match how_:
		"pile": # two layers, the upper one a little smaller
			var d: float = {"potato": 0.115, "onion": 0.10, "apple": 0.105, "lemon": 0.10, "mushroom": 0.085, "garlic": 0.062, "beet": 0.105, "pear": 0.105, "plum": 0.075, "clementine": 0.088, "newpotato": 0.078, "chanterelle": 0.07}.get(id, 0.10)
			var any := func() -> Basis: return (Basis(Vector3.UP, r.randf() * TAU) * Basis(Vector3.RIGHT, r.randf_range(-0.5, 0.5) if id not in ["mushroom", "chanterelle"] else 0.15)).scaled(Vector3.ONE * k * r.randf_range(0.90, 1.06))
			grid.call(d, d, d * 0.52, d, any); grid.call(d, d, 0.0, 0.0, any)
		"rows":
			var d: float = {"carrot": 0.052, "leek": 0.060, "rhubarb": 0.050, "cob": 0.078, "springonion": 0.050, "radish": 0.105, "ramsons": 0.090, "peapod": 0.045}[id]
			var along := func() -> Basis: return Basis(Vector3.UP, (PI / 2 if r.randf() < 0.5 or id in ["leek", "radish", "springonion", "ramsons"] else -PI / 2) + r.randf_range(-0.12, 0.12)).scaled(Vector3.ONE * r.randf_range(0.92, 1.06))
			grid.call(d, 9.0, d * 0.75, d * 2.0, along); grid.call(d, 9.0, 0.0, 0.0, along)
			if id in ["leek", "carrot", "springonion"]: for i in o.size(): o[i].origin.z += 0.05      # the green ends look out over the edge, but not far
		"glass": grid.call(0.125, 0.145, 0.0, 0.0, func() -> Basis: return Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3.ONE * r.randf_range(1.05, 1.2)))
		"punnet": grid.call(0.155, 0.125, 0.0, 0.0, func() -> Basis: return Basis(Vector3.UP, r.randf_range(-0.05, 0.05)))
		"heads": grid.call(0.17, 0.16, 0.0, 0.0, func() -> Basis: return Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3.ONE * r.randf_range(0.95, 1.08)))
		"loaves":
			if id == "bread": grid.call(0.165, 9.0, 0.0, 0.0, func() -> Basis: return Basis(Vector3.UP, PI / 2 + r.randf_range(-0.08, 0.08)).scaled(Vector3.ONE * 1.25))
			else: grid.call(0.135, 0.135, 0.0, 0.0, func() -> Basis: return Basis(Vector3.UP, r.randf() * TAU))
		"jars":
			var d: float = {"paper": 0.24, "butter": 0.10, "oil": 0.105, "milk": 0.105, "cream": 0.10, "salt": 0.095, "pepper": 0.095, "yeast": 0.095, "soda": 0.095, "cinnamon": 0.095, "bay": 0.115, "juniper": 0.115}.get(id, 0.122)
			grid.call(d, 0.115 if id != "paper" else 0.13, 0.0, 0.0, func() -> Basis: return Basis(Vector3.UP, r.randf_range(-0.10, 0.10)))
			if id in ["butter"]: grid.call(d, 0.115, 0.048, 0.1, func() -> Basis: return Basis(Vector3.UP, r.randf_range(-0.10, 0.10)))
		"fish": for i in 6: o.append(Transform3D(Basis(Vector3.UP, 0.95 + r.randf_range(-0.05, 0.05)).scaled(Vector3.ONE * 1.3), Vector3(-0.85 + 0.34 * i, 0.03, 0.02 * (i % 2))))
		"nest": for i in 3: o.append(Transform3D(Basis(Vector3.UP, 0.25 * (i - 1)), Vector3((i - 1) * 0.155, 0.0, 0.0)))
		_: o.append(Transform3D())
	return o

# ---------------------------------------------------------------- what they look like
static func _c(s: String) -> Color: return Color(s)
static func _tag(m: MK, y: float, z: float, c: Color, h := 0.020) -> void: m.of(MK.PLAIN).box(Transform3D(Basis(), Vector3(0, y, z)), Vector3(0.027, h, 0.004), 0.002, _c("f8f1df")).box(Transform3D(Basis(), Vector3(0, y + 0.002, z - 0.004)), Vector3(0.012, h * 0.5, 0.004), 0.002, c)
## One of them, standing on the ground in the middle, its label towards you (-z). A bruise, a leaf and a label where there would be one.
static func model(id: String) -> MK:
	if Foods.LIST.has(id):
		var m := Foods.whole(id)
		match id:
			"apple": # red on the side that saw the sun, and a little bruise
				m = MK.new().of(MK.SKIN).lathe([Vector2(0.001, 0.006), Vector2(0.026, 0.0), Vector2(0.046, 0.030), Vector2(0.046, 0.054), Vector2(0.030, 0.078), Vector2(0.010, 0.074), Vector2(0.001, 0.068)], Transform3D(), _c("b9322c"), 16); m.work()
				for i in m.v.size(): var p := m.v[i]; m.c[i] = _c("c23a30").lerp(_c("d8823a"), 0.55 * smoothstep(0.0, 0.05, p.x * 0.8 + p.z * 0.6)) if p.distance_to(Vector3(-0.040, 0.036, 0.012)) > 0.012 else _c("8f4a2c")
				m.of(MK.WOOD).cyl(Vector3(0, 0.066, 0), Vector3(0.006, 0.096, 0), 0.005, 0.004, _c("5a4030"), 5)
			"potato": m.of(MK.PLAIN); for q: Vector3 in [Vector3(0.03, 0.075, 0.02), Vector3(-0.035, 0.06, -0.03), Vector3(0.01, 0.05, -0.044), Vector3(-0.01, 0.085, 0.01)]: m.ball(q, Vector3(0.008, 0.005, 0.008), _c("7c5a38"), 5)
			"honey", "mustard", "sour", "stock", "corn", "pea", "berry": _tag(m, 0.045, -0.047, {"honey": _c("e29a2c"), "mustard": _c("c9992e"), "sour": _c("4a78c4"), "stock": _c("8a5a3a"), "corn": _c("e2b02a"), "pea": _c("7f9a3a"), "berry": _c("7a2f5a")}[id])
			"milk", "cream", "oil": _tag(m, 0.055, -0.041, {"milk": _c("4a78c4"), "cream": _c("d9534a"), "oil": _c("8a6a3a")}[id])
			"bay", "juniper": # dried, in a tall jar
				var c: Color = {"bay": _c("7f8f5a"), "juniper": _c("3f4a78")}[id]; m = MK.new().of(MK.GLASS).lathe([Vector2(0.001, 0), Vector2(0.044, 0), Vector2(0.046, 0.02), Vector2(0.046, 0.12), Vector2(0.036, 0.13), Vector2(0.001, 0.13)], Transform3D(), c, 13).of(MK.WOOD).cyl(Vector3(0, 0.13, 0), Vector3(0, 0.155, 0), 0.036, 0.040, _c("c0935e"), 11); _tag(m, 0.06, -0.047, c)
			"dill", "parsley", "chive", "thyme": m = MK.new().append(m, Transform3D(Basis(), Vector3(0, 0.05, 0))).of(MK.GLASS).cyl(Vector3.ZERO, Vector3(0, 0.075, 0), 0.034, 0.038, _c("bcdbe4"), 12)
			"egg": # a box of straw with three in it
				m = MK.new().of(MK.CLOTH).lathe([Vector2(0.001, 0), Vector2(0.060, 0), Vector2(0.075, 0.035), Vector2(0.062, 0.038), Vector2(0.001, 0.018)], Transform3D(), _c("cfa95a"), 14, 0, 0, 9, 0.05).append(m, Transform3D(Basis.from_scale(Vector3(0.9, 1, 1.4)), Vector3(0, 0.014, 0)))
		return m
	var m := MK.new(); match id:
		"knob": m.of(MK.BRASS).ball(Vector3(0, 0.222, 0), Vector3.ONE * 0.020, GroceryBuild.BRASS, 8)
		"pear": m.of(MK.GLAZE).lathe([Vector2(0.001, 0.0), Vector2(0.034, 0.006), Vector2(0.044, 0.034), Vector2(0.030, 0.068), Vector2(0.018, 0.088), Vector2(0.001, 0.096)], Transform3D(), _c("b9b04a"), 14).ball(Vector3(0.026, 0.04, 0.022), Vector3(0.016, 0.022, 0.018), _c("c98a4a"), 8).of(MK.WOOD).cyl(Vector3(0, 0.09, 0), Vector3(0.006, 0.112, 0), 0.004, 0.004, _c("8a6a3a"), 5)
		"plum": m.of(MK.GLAZE).ball(Vector3(0, 0.027, 0), Vector3(0.027, 0.027, 0.031), _c("5a3060"), 12).ball(Vector3(0.008, 0.040, 0.006), Vector3(0.016, 0.014, 0.018), _c("7f5a90"), 8)
		"clementine": m.of(MK.GLAZE).ball(Vector3(0, 0.032, 0), Vector3(0.037, 0.031, 0.037), _c("ee8a2c"), 13).of(MK.NEEDLE).ball(Vector3(0.012, 0.064, 0), Vector3(0.022, 0.005, 0.011), _c("4f8a3f"), 7).ball(Vector3(0, 0.063, 0), Vector3(0.007, 0.006, 0.007), _c("3f6a34"), 5)
		"strawberry", "raspberry": # a punnet, two deep
			m.of(MK.CLOTH); GroceryBuild._b(m, -0.066, 0.066, 0.0, 0.040, -0.052, 0.052, _c("d8b47a"), 0.006); for i in 18: var s := id == "strawberry"; var a := Vector3((i % 4 - 1.5) * 0.031, 0.044 + 0.014 * (i / 12) + 0.004 * (i % 3), (i / 4 % 3 - 1.0) * 0.033); m.of(MK.GLAZE).ball(a, Vector3(0.016, 0.015, 0.018) if s else Vector3(0.013, 0.013, 0.013), _c("d0343a") if s else _c("c23a62").lightened(0.05 * (i % 3)), 7); if s and i % 2 == 0: m.of(MK.NEEDLE).ball(a + Vector3(0, 0.014, 0.008), Vector3(0.010, 0.004, 0.008), _c("5f9a44"), 5)
		"peapod": m.of(MK.EAR).tube([Vector3(-0.055, 0.010, 0), Vector3(-0.02, 0.013, 0.008), Vector3(0.02, 0.013, 0.008), Vector3(0.056, 0.011, 0)], 0.013, _c("7fb04a"), 7, 0, 0, 0.008).of(MK.NEEDLE).ball(Vector3(-0.060, 0.012, 0), Vector3(0.012, 0.006, 0.008), _c("5a8a3a"), 5)
		"radish": for i in 5: var a := i * TAU / 5; var q := Vector3(-0.055 + 0.018 * (i % 2), 0.018 + 0.016 * (i % 2), sin(a) * 0.030); m.of(MK.GLAZE).ball(q, Vector3(0.020, 0.018, 0.018), _c("d63a62"), 9).of(MK.PLAIN).cyl(q - Vector3(0.018, 0, 0), q - Vector3(0.045, 0.006, 0), 0.005, 0.002, _c("f6eef0"), 4).of(MK.NEEDLE).tube([q + Vector3(0.016, 0, 0), q + Vector3(0.06, 0.012, q.z * 0.6), q + Vector3(0.13, 0.012, q.z * 1.3)], 0.008, _c("5f9a44").lightened(0.05 * i), 5, 0, 0, 0.016)
		"rhubarb": m.of(MK.GLAZE).cyl(Vector3(-0.16, 0.016, 0), Vector3(0.10, 0.016, 0), 0.015, 0.018, _c("c0404e"), 8).cyl(Vector3(0.09, 0.016, 0), Vector3(0.17, 0.018, 0), 0.018, 0.022, _c("a8b25a"), 8)
		"ramsons": for i in 7: var a := (i - 3) * 0.010; m.of(MK.EAR).tube([Vector3(-0.10, 0.010, a), Vector3(-0.02, 0.016 + 0.004 * (i % 2), a * 2.0), Vector3(0.09, 0.012 + 0.006 * (i % 3), a * 3.4)], 0.006, _c("4f9a3f").lightened(0.05 * (i % 3)), 5, 0, 0, 0.013)
		"springonion": for i in 4: var a := (i - 1.5) * 0.013; m.of(MK.PLAIN).ball(Vector3(-0.13, 0.013, a), Vector3(0.016, 0.012, 0.010), _c("f6f4e8"), 7).of(MK.EAR).cyl(Vector3(-0.12, 0.012, a), Vector3(-0.02, 0.012, a), 0.008, 0.008, _c("dfe8c0"), 6).cyl(Vector3(-0.02, 0.012, a), Vector3(0.14, 0.013, a * 2.2), 0.008, 0.006, _c("5f9a44"), 6)
		"newpotato": m.of(MK.PLAIN).ball(Vector3(0, 0.026, 0), Vector3(0.036, 0.026, 0.028), _c("e0bf7c"), 12).ball(Vector3(0.012, 0.046, 0.004), Vector3(0.008, 0.004, 0.006), _c("b08a4c"), 5)
		"cob": m.of(MK.PLAIN); for i in 10: m.cyl(Vector3(-0.07 + i * 0.016, 0.028, 0), Vector3(-0.058 + i * 0.016, 0.028, 0), 0.026 - 0.0016 * maxi(0, i - 5), 0.026 - 0.0016 * maxi(0, i - 5), _c("f2c83a").darkened(0.07 * (i % 2)), 10)
		"chanterelle": m.of(MK.EAR).lathe([Vector2(0.001, 0.0), Vector2(0.009, 0.0), Vector2(0.012, 0.030), Vector2(0.034, 0.052), Vector2(0.030, 0.056), Vector2(0.001, 0.044)], Transform3D(), _c("e0a030"), 12, 0, 0, 5, 0.14)
		"kale": m.of(MK.NEEDLE); for i in 15: var a := i * 2.4; var h := 0.05 + 0.10 * (i / 15.0); m.tube([Vector3(0, 0.01, 0), Vector3(cos(a) * 0.03, h * 0.8, sin(a) * 0.03), Vector3(cos(a) * (0.085 - h * 0.25), h + 0.02, sin(a) * (0.085 - h * 0.25))], 0.010, _c("3f6f4a").lightened(0.06 * (i % 4)), 5, 0, 0, 0.022)
		"bun": m.of(MK.PLAIN); for i in 22: var a := i * 0.62; var d := 0.010 + 0.0019 * i; m.ball(Vector3(cos(a) * d, 0.022, sin(a) * d), Vector3(0.014, 0.020, 0.014), _c("c98a48") if i % 4 else _c("8a5228"), 6); if i % 3 == 0: m.ball(Vector3(cos(a) * d, 0.043, sin(a) * d), Vector3(0.005, 0.004, 0.005), _c("fdf8ee"), 4)
	return m
## The heap in a bin, with its scoop.
static func heap(id: String) -> MK:
	var c: Color = {"flour": _c("f2ead6"), "rye": _c("c9ac80"), "oats": _c("e0c795"), "sugar": _c("fbf8f6"), "lentil": _c("8f6a44"), "crumbs": _c("d6a05a")}[id]; var m := MK.new().of(MK.PLAIN); var r := RandomNumberGenerator.new(); r.seed = hash(id)
	m.ball(Vector3(0, 0.0, 0), Vector3(0.175, 0.055, 0.150), c, 16); for i in 90: var x := r.randf_range(-0.145, 0.145); var z := r.randf_range(-0.12, 0.12); m.ball(Vector3(x, 0.05 * (1.0 - (x * x + z * z) * 26.0) + 0.004, z), Vector3.ONE * r.randf_range(0.007, 0.013), c.darkened(r.randf() * (0.20 if id in ["lentil", "oats", "crumbs"] else 0.06)), 5)
	return m.append(scoop(), Transform3D(Basis(Vector3.UP, 0.5) * Basis(Vector3.RIGHT, -0.5), Vector3(0.06, 0.055, -0.05)))
static func scoop() -> MK: return MK.new().of(MK.BRASS).lathe([Vector2(0.038, 0.0), Vector2(0.040, 0.09), Vector2(0.001, 0.10)], Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(0, 0.03, 0)), _c("c9ced4"), 12).of(MK.WOOD).cyl(Vector3(0, 0.03, 0.09), Vector3(0, 0.04, 0.17), 0.011, 0.013, _c("8a5a3a"), 7)
