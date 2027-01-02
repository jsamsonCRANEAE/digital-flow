class_name Foods
extends RefCounted
## Everything that goes into a pot: what it is called, what it costs, what it looks like whole, peeled, cut and cooked. Nothing here knows how to cook (cook.gd).
## One pack is enough for one dish from the book. Prices are in pine cones, and small: cooking is not something to save up for.

## id: name, cones, how many in a pack, where it lies in a shop, what somebody would say about it
const LIST := {
	"potato": ["Potatoes", 1, 2, "crate", "With a bit of earth on. That's how they keep."], "onion": ["Onions", 1, 3, "crate", "Everything good begins with one of these."], "carrot": ["Carrots", 1, 2, "crate", "Two for the pot, one for the snowman."], "leek": ["Leeks", 1, 2, "crate", "Sand lives between the leaves. Rinse it."],
	"cabbage": ["A cabbage", 1, 2, "crate", "Keeps all winter and never complains."], "beet": ["Beetroot", 1, 2, "crate", "Everything it touches goes pink. Everything."], "apple": ["Apples", 1, 2, "crate", "The sour kind. They hold together in the oven."], "lemon": ["Lemons", 1, 4, "crate", "They came a long way, by sea."],
	"mushroom": ["Mushrooms", 1, 2, "crate", "Don't wash them. Brush them, like a horse."], "garlic": ["Garlic", 1, 4, "shelf", "One clove is polite. Three is honest."], "corn": ["Corn", 1, 2, "shelf", "Summer, in a tin."], "pea": ["Peas", 1, 2, "shelf", "Dried. They only need a night in water, and I've done that for you."],
	"lentil": ["Lentils", 1, 2, "shelf", "Small, brown, and better than they look."], "berry": ["Berries", 2, 2, "cold", "Picked in August, kept in the snow."], "dill": ["Dill", 1, 4, "herb", "If you only take one green thing, take this."], "thyme": ["Thyme", 1, 4, "herb", "Rub it first. Then smell your mitten."],
	"parsley": ["Parsley", 1, 4, "herb", "At the very end, or it sulks."], "chive": ["Chives", 1, 4, "herb", "An onion for people in a hurry."], "bay": ["Bay leaves", 1, 6, "herb", "Put it in. Take it out. Nobody knows what it did."], "juniper": ["Juniper berries", 1, 6, "herb", "From the bush behind the shop."],
	"butter": ["Butter", 1, 4, "cold", "From a cow I know."], "milk": ["Milk", 1, 3, "cold", "This morning's."], "cream": ["Cream", 1, 2, "cold", "It makes peace between everything else in the pot."], "sour": ["Sour cream", 1, 2, "cold", "One spoon, on top, in the middle."],
	"cheese": ["Cheese", 2, 3, "cold", "A year old. It has opinions."], "egg": ["Eggs", 1, 3, "cold", "They told me to say thank you."], "flour": ["Flour", 1, 4, "shelf", "From the mill at the harbour."], "rye": ["Rye flour", 1, 3, "shelf", "Dark, and a bit serious. Like a good book."],
	"yeast": ["Yeast", 1, 3, "cold", "It's alive. Keep it warm and it will do all the work."], "soda": ["Baking powder", 1, 6, "shelf", "For bread that can't wait."], "oats": ["Oats", 1, 4, "shelf", "Breakfast. Or a coat for a herring."], "crumbs": ["Breadcrumbs", 1, 4, "shelf", "Yesterday's bread. Nothing gets thrown away here."],
	"bread": ["Bread", 1, 2, "shelf", "From Crumb, next door but seven."], "sugar": ["Sugar", 1, 6, "shelf", "A little. Well. A little more."], "honey": ["Honey", 1, 4, "shelf", "Heather honey. Slow to leave the spoon."], "salt": ["Salt", 1, 9, "shelf", "From the sea. You can't smell it, but it remembers."],
	"pepper": ["Pepper", 1, 9, "shelf", "Crack it, don't pour it."], "mustard": ["Mustard", 1, 4, "shelf", "It bites back."], "oil": ["Oil", 1, 5, "shelf", "Pressed from rape seed. Yellow fields in June."], "cinnamon": ["Cinnamon", 1, 6, "shelf", "Bark. Who tried that first?"],
	"stock": ["Stock", 1, 3, "shelf", "Bones and time. I had both."], "paper": ["Baking paper", 1, 5, "shelf", "For parcels. The post office won't take them."]}
## What a fish is for the cook: how it is called at the stove, how thick a fillet, raw and cooked, and its coat (back, side, belly, fins, marks).
## lean fish goes in butter, oily fish on the grate or in the smoke. Names as the fishing has them, and a few other words for the same.
const FISH := {
	"perch": ["perch", 1.4, "f0dcd2", "f7f2e6", ["4d6b34", "9fae52", "f2edd0", "e2572f", "bars"], false], "pike": ["pike", 2.2, "efe0d6", "f7f3e9", ["3f5a2e", "71893f", "eee9c4", "c07a3a", "dots"], false], "roach": ["roach", 1.2, "f0ddd4", "f4eee2", ["5b7f92", "c9d6dc", "f6f7f4", "d8643c", ""], false],
	"white": ["whitefish", 1.8, "f3e2d8", "f8f3e8", ["6f8894", "d6e0e4", "fbfbf8", "7f8f9a", ""], true], "char": ["Arctic char", 1.9, "f0875c", "f2b08a", ["33566a", "5f8a8c", "e8562e", "e8562e", "dots"], true], "trout": ["brown trout", 1.9, "f0a07c", "f2bd9c", ["6a5630", "b08a48", "f0deae", "a07a40", "dots"], true],
	"burbot": ["burbot", 2.0, "f0e2d8", "f8f4ea", ["54452e", "9a8048", "f0e6c4", "7a6338", "dots"], false], "tench": ["tench", 1.8, "eed8cc", "f2ead8", ["3f4f2c", "7f8a44", "d8b860", "4a5232", ""], false], "carp": ["carp", 2.4, "ecccc0", "efe4d2", ["7a5a2c", "c8963f", "f1d9a0", "a8623a", ""], true],
	"grayling": ["grayling", 1.6, "f2ded4", "f6f0e4", ["5a6a86", "aebfc9", "f0f0ea", "9a5d96", "dots"], true], "herring": ["herring", 0.9, "d9a59a", "e6d8c4", ["2f5470", "c4d4dc", "f4f6f4", "8a9aa4", ""], true], "mackerel": ["mackerel", 1.5, "d49a8c", "e4d2bc", ["23566a", "a8c4cc", "f2f4f0", "6f8a92", "bars"], true],
	"cod": ["cod", 3.0, "f4e8e0", "fbf8f0", ["6a6a40", "a8a070", "f2eedc", "7f7a50", "dots"], false], "pollack": ["pollack", 2.4, "f0e4dc", "f8f5ec", ["4a5a3a", "a89a58", "eceadc", "6a6a48", ""], false], "flounder": ["flounder", 1.3, "f4e9e2", "fbf7ee", ["6a5a3c", "8f7c50", "efe8d8", "7a6844", "dots"], false],
	"bass": ["sea bass", 2.0, "f2e0d8", "f8f3ea", ["4f6068", "b8c4c8", "f6f6f2", "7a868a", ""], false], "garfish": ["garfish", 1.0, "efe0d6", "f4eee0", ["2f6a5a", "b8d0cc", "f4f6f2", "6f9a8c", ""], true], "wrasse": ["wrasse", 1.8, "f0e2da", "f6f1e6", ["6a4a2c", "a87a48", "e0c48c", "8a5a34", "dots"], false],
	"mullet": ["mullet", 2.0, "eed6cc", "f2e9da", ["5a6a72", "b4bec2", "f2f2ee", "7f8a8e", ""], true]}
const ALSO := {"whitefish": "white", "arctic char": "char", "arctic_char": "char", "brown trout": "trout", "brown_trout": "trout", "sea bass": "bass", "sea_bass": "bass", "ballan wrasse": "wrasse"}
## Shapes for the vegetables: round or long, how big (metres), skin, flesh, how many slices, how they look when they are soft
const ROOT := {"potato": [0.046, 0.060, "a9814f", "f1dc98", 7, "f4e2a8"], "onion": [0.044, 0.044, "c98a3c", "f6eedc", 6, "efe2b8"], "carrot": [0.022, 0.110, "e0772c", "f08a34", 9, "ee8a3a"], "leek": [0.022, 0.140, "7fa860", "dfe8b8", 10, "c9d690"], "cabbage": [0.075, 0.075, "9fc07a", "e2ecc2", 7, "d4deaa"], "beet": [0.045, 0.045, "6a2438", "a3274a", 6, "96244a"],
	"apple": [0.047, 0.045, "c8402f", "f6ecc8", 6, "ecd494"], "lemon": [0.036, 0.046, "f2cf3a", "f8ec9a", 6, "f0dc70"], "mushroom": [0.032, 0.030, "d8bc98", "f0e2cc", 4, "a87c54"], "garlic": [0.018, 0.018, "f2ece0", "f8f2e0", 3, "ecdca8"], "bread": [0.060, 0.110, "b9753a", "f2dcae", 7, "f2dcae"], "fish": [0.03, 0.12, "f2ded4", "f2ded4", 6, "f8f3e8"]}
const S := 0.0125

static func kind(k: String) -> String: return k if FISH.has(k) else ALSO.get(k.to_lower(), "perch")
static func fish_name(k: String) -> String: return FISH[kind(k)][0]
static func named(id: String) -> String: return LIST[id][0] if LIST.has(id) else ("Fish" if id == "fish" else id)
## In the middle of a sentence.
static func said(id: String) -> String: var n := named(id); return n.substr(0, 1).to_lower() + n.substr(1)
static func cost(id: String) -> int: return LIST[id][1]
static func col(s: String) -> Color: return Color(s)

# ---------------------------------------------------------------- shapes that are made once, on a spare core, and then used by everybody
static var _have := {}; static var _hold := {}; static var _wait := {}
static func put(key: String, make: Callable, s := S, mat: Material = null) -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.layers = 3; if mat: n.material_override = mat
	if _have.has(key): n.mesh = _have[key]; return n
	if not _wait.has(key): _wait[key] = []; _hold[key] = MK.soon(_cubes.bind(make, s), _made.bind(key)); (_hold[key] as Node3D).visible = false; G.main.add_child(_hold[key])      # in the tree, so that it goes when the game is closed in the middle
	(_wait[key] as Array).append(n); return n
static func _cubes(make: Callable, s: float) -> MeshInstance3D: var m: MK = make.call(); m.thin = true; return m.cubes(s, G.soft_mat, true, true)      # plates and pancakes are one cube thick
static func _made(key: String) -> void:
	var h: MeshInstance3D = _hold.get(key); if h == null: return
	_have[key] = h.mesh; _hold.erase(key); h.queue_free(); for n: Variant in _wait[key]: if is_instance_valid(n): (n as MeshInstance3D).mesh = _have[key]
	_wait.erase(key)
static func busy() -> bool: return not _wait.is_empty()
## A coat of colour that changes while it cooks.
static func skin(raw := Color.WHITE, done := 1.0, line := true) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = preload("res://shaders/food.gdshader"); m.set_shader_parameter("fuzz", 0.25); m.set_shader_parameter("raw", raw); m.set_shader_parameter("done", done); if line: m.next_pass = Ink.hull()
	return m

static func _b(m: MK, at: Vector3, h: Vector3, c: Color, r := 0.004, rot := Vector3.ZERO) -> MK: return m.box(Transform3D(Basis.from_euler(rot), at), h, minf(r, h[h.min_axis_index()] * 0.9), c)
## Whole, as it lies in the crate. Standing on the ground, in the middle.
static func whole(id: String) -> MK:
	var m := MK.new().of(MK.PLAIN)
	if ROOT.has(id):
		var q: Array = ROOT[id]; var r: float = q[0]; var l: float = q[1]; var c := col(q[2]); var at := Vector3(0, r, 0)
		match id:
			"carrot": m.lathe([Vector2(0.002, -l), Vector2(r * 0.55, -l * 0.5), Vector2(r, l * 0.6), Vector2(r * 0.8, l * 0.95), Vector2(0.002, l)], Transform3D(Basis(Vector3.BACK, -PI / 2), at), c, 12); m.of(MK.NEEDLE); for i in 3: m.tube([at + Vector3(l, 0, 0), at + Vector3(l + 0.03, 0.01 * i, 0.012 * (i - 1)), at + Vector3(l + 0.065, 0.014 * i, 0.03 * (i - 1))], 0.006, col("6fa04c"), 5)
			"leek": m.cyl(at - Vector3(l, 0, 0), at + Vector3(l * 0.1, 0, 0), r * 0.95, r, col("f0f2dc"), 11).cyl(at + Vector3(l * 0.05, 0, 0), at + Vector3(l, 0, 0), r, r * 1.25, c, 11); m.of(MK.NEEDLE); for i in 3: _b(m, at + Vector3(l * 1.12, 0.006 * (i - 1), 0.02 * (i - 1)), Vector3(0.05, 0.005, 0.012), col("4f7f44"), 0.004, Vector3(0, -0.5 * (i - 1), 0))
			"onion", "garlic": m.ball(at, Vector3(r, r * 0.9, r), c, 14).cyl(at + Vector3(0, r * 0.7, 0), at + Vector3(0, r * 1.5, 0), r * 0.35, r * 0.1, c.lightened(0.15), 7)
			"apple": m.of(MK.GLAZE).ball(at, Vector3(r, l, r), c, 14).of(MK.WOOD).cyl(at + Vector3(0, l * 0.8, 0), at + Vector3(0.008, l * 1.45, 0), 0.006, 0.005, col("5a4030"), 5).of(MK.NEEDLE).ball(at + Vector3(0.022, l * 1.25, 0), Vector3(0.018, 0.005, 0.010), col("5d9a4a"), 6)
			"lemon": m.of(MK.GLAZE).ball(at, Vector3(l, r, r), c, 14).ball(at + Vector3(l, 0, 0), Vector3(0.012, 0.010, 0.010), c, 7)
			"mushroom": m.cyl(Vector3.ZERO, Vector3(0, r, 0), r * 0.42, r * 0.36, col("f0e2cc"), 9).ball(Vector3(0, r * 1.05, 0), Vector3(r, r * 0.62, r), c, 13)
			"cabbage": m.of(MK.EAR).ball(at, Vector3(r, r * 0.92, r), c, 18); for i in 5: var a := i * TAU / 5.0; m.ball(at + Vector3(cos(a) * r * 0.45, -r * 0.1, sin(a) * r * 0.45), Vector3(r * 0.62, r * 0.75, r * 0.62), c.darkened(0.10 + 0.05 * (i % 2)), 12)
			"beet": m.ball(at, Vector3(r, l, r), c, 14).of(MK.NEEDLE); for i in 3: m.tube([at + Vector3(0, l * 0.9, 0), at + Vector3(0.02 * (i - 1), l + 0.05, 0.01 * i)], 0.006, col("a33a54"), 5)
			"bread": m.ball(at, Vector3(l, r, r * 1.1), c, 16); for i in 3: _b(m, at + Vector3((i - 1) * 0.055, r * 0.9, 0), Vector3(0.008, 0.01, 0.035), col("f0d8a0"), 0.004, Vector3(0, 0.5, 0))
			_: m.ball(at, Vector3(l, r, r), c, 14).ball(at + Vector3(l * 0.4, r * 0.15, r * 0.3), Vector3(r * 0.7, r * 0.7, r * 0.7), c.lightened(0.04), 9)
		return m
	match id:
		"dill", "thyme", "parsley", "chive", "bay", "juniper":
			var c: Color = {"dill": col("6fa84a"), "thyme": col("6a8a62"), "parsley": col("4f9a3f"), "chive": col("5f9f4a"), "bay": col("58784a"), "juniper": col("3f4a78")}[id]; m.of(MK.NEEDLE)
			for i in 7:
				var a := i * 2.4; var top := Vector3(cos(a) * 0.035, 0.11 + 0.012 * (i % 3), sin(a) * 0.035); m.tube([Vector3(cos(a) * 0.006, 0, sin(a) * 0.006), top * 0.6, top], 0.005, c.darkened(0.1), 5)
				if id != "chive": for k in 3: var p := top * (0.55 + 0.22 * k); m.ball(p, Vector3.ONE * (0.013 if id != "bay" else 0.018), c.lightened(0.06 * k) if id != "juniper" else (c if k % 2 else col("5f7f52")), 6)
			m.of(MK.CLOTH).torus(Vector3(0, 0.03, 0), 0.012, 0.006, col("d9b070"), 8, 5)
		"butter": _b(m.of(MK.GLAZE), Vector3(0, 0.022, 0), Vector3(0.055, 0.022, 0.034), col("f6d774"), 0.006); _b(m.of(MK.CLOTH), Vector3(-0.030, 0.022, 0), Vector3(0.028, 0.0245, 0.0365), col("eef0e6"), 0.004)
		"cheese": m.lathe([Vector2(0.001, 0), Vector2(0.085, 0), Vector2(0.088, 0.05), Vector2(0.001, 0.05)], Transform3D(), col("f0c050"), 18).torus(Vector3(0, 0.025, 0), 0.085, 0.012, col("c8432f"), 18, 5, 0, 0, Vector3.ZERO, Vector3(1, 2.0, 1))
		"egg": for i in 3: m.ball(Vector3((i - 1) * 0.044, 0.030, 0.01 * (i % 2)), Vector3(0.021, 0.027, 0.021), [col("f4e2c8"), col("e2b48c"), col("fbf4e6")][i], 10)
		"milk", "cream", "oil": m.of(MK.GLASS); var c: Color = {"milk": col("f8f8f2"), "cream": col("fdf3dc"), "oil": col("e8b93a")}[id]; var h: float = {"milk": 0.17, "cream": 0.11, "oil": 0.16}[id]; m.lathe([Vector2(0.001, 0), Vector2(0.038, 0), Vector2(0.040, h * 0.62), Vector2(0.018, h * 0.80), Vector2(0.018, h), Vector2(0.001, h)], Transform3D(), c, 13).of(MK.BRASS).cyl(Vector3(0, h, 0), Vector3(0, h + 0.014, 0), 0.021, 0.021, {"milk": col("4a78c4"), "cream": col("d9534a"), "oil": col("8a6a3a")}[id], 9)
		"honey", "mustard", "sour", "stock", "corn", "pea", "berry": # a jar with a cloth on
			var c: Color = {"honey": col("e29a2c"), "mustard": col("c9992e"), "sour": col("fbf7ec"), "stock": col("b98a4a"), "corn": col("f2c83a"), "pea": col("a9b85a"), "berry": col("7a2f5a")}[id]; m.of(MK.GLASS).lathe([Vector2(0.001, 0), Vector2(0.042, 0), Vector2(0.046, 0.02), Vector2(0.046, 0.075), Vector2(0.036, 0.09), Vector2(0.001, 0.09)], Transform3D(), c, 14).of(MK.CLOTH).lathe([Vector2(0.050, 0.082), Vector2(0.044, 0.104), Vector2(0.001, 0.108)], Transform3D(), {"honey": col("d9534a"), "mustard": col("3f7f6b"), "sour": col("4a78c4"), "stock": col("8a5a3a"), "corn": col("5d9a5a"), "pea": col("f0dfb8"), "berry": col("f2c9d4")}[id], 12)
		"salt", "pepper", "yeast", "soda", "cinnamon": # little tins
			var c: Color = {"salt": col("9fc4dc"), "pepper": col("4a4652"), "yeast": col("d8b878"), "soda": col("d9534a"), "cinnamon": col("a5623a")}[id]; m.of(MK.GLAZE).cyl(Vector3.ZERO, Vector3(0, 0.075, 0), 0.034, 0.034, c, 12); _b(m, Vector3(0, 0.04, 0), Vector3(0.0345, 0.018, 0.0345), col("f6efe0"), 0.012); m.of(MK.BRASS).cyl(Vector3(0, 0.075, 0), Vector3(0, 0.088, 0), 0.036, 0.034, col("d9ab55"), 12)
		"paper": m.cyl(Vector3(-0.10, 0.03, 0), Vector3(0.10, 0.03, 0), 0.028, 0.028, col("d8c29a"), 11); _b(m, Vector3(0, 0.004, 0.045), Vector3(0.095, 0.004, 0.03), col("e6d4b0"))
		"fish": return fish("white", 0.34)
		_: # a sack, with what is in it on the front
			var c: Color = {"flour": col("f2ead6"), "rye": col("c9ac80"), "oats": col("e0c795"), "sugar": col("f4f0f2"), "lentil": col("a0764a"), "crumbs": col("d6a05a")}.get(id, col("e0d0b0")); m.of(MK.CLOTH).lathe([Vector2(0.001, 0), Vector2(0.060, 0), Vector2(0.068, 0.03), Vector2(0.062, 0.095), Vector2(0.040, 0.125), Vector2(0.050, 0.145), Vector2(0.001, 0.140)], Transform3D(Basis.from_scale(Vector3(1, 1, 0.78)), Vector3.ZERO), col("e6d8b8"), 14, 0, 0, 5, 0.05)
			m.of(MK.PLAIN).ball(Vector3(0, 0.06, 0.048), Vector3(0.030, 0.030, 0.010), c, 10).of(MK.CLOTH).torus(Vector3(0, 0.126, 0), 0.036, 0.007, col("c8554a"), 11, 5, 0, 0, Vector3.ZERO, Vector3(1, 1, 0.8))
	return m
## One slice out of n, standing upright; the cut side looks along x. Put side by side they make the whole thing again.
static func slice(id: String, i: int, peeled := false) -> MK:
	var q: Array = ROOT[id]; var n: int = q[4]; var l: float = q[1]; var w := l * 2.0 / n; var u := ((i + 0.5) / n) * 2.0 - 1.0; var r: float = q[0]
	match id:
		"carrot": r *= lerpf(0.5, 1.0, i / float(n - 1))
		"leek": pass
		_: r *= sqrt(maxf(0.16, 1.0 - u * u * 0.9))
	var rim := col(q[2]) if id in ["lemon", "apple", "bread", "cabbage", "leek", "carrot"] else col(q[3]).darkened(0.08); var c := col(q[3]); if peeled: rim = c.darkened(0.04)
	if id == "leek" and i < 4: rim = col("e9efcf"); c = col("f4f4dc")
	var m := MK.new().of(MK.SKIN if id != "bread" else MK.PLAIN).cyl(Vector3(-w * 0.48, 0, 0), Vector3(w * 0.48, 0, 0), r, r, rim, 14).cyl(Vector3(-w * 0.50 - 0.002, 0, 0), Vector3(w * 0.50 + 0.002, 0, 0), r * 0.84, r * 0.84, c, 14)
	match id:
		"onion", "leek": m.torus(Vector3(0, 0, 0), r * 0.52, r * 0.09, rim.lerp(c, 0.3), 14, 5, 0, 0, Vector3(0, 0, PI / 2), Vector3(1, maxf(1.0, w / (r * 0.18) * 1.06), 1))
		"lemon": for k in 6: var a := k * TAU / 6.0; m.cyl(Vector3(0, 0, 0), Vector3(0, cos(a) * r * 0.8, sin(a) * r * 0.8), w * 0.53, w * 0.53, col("fdf6c8"), 4) if k % 3 == 0 else m
		"beet": m.torus(Vector3.ZERO, r * 0.5, r * 0.08, col("c84a72"), 14, 5, 0, 0, Vector3(0, 0, PI / 2), Vector3(1, w / (r * 0.16) * 1.06, 1))
	return m
## A little piece for the pot: a cube of this or that.
static func piece(id: String) -> MK:
	var m := MK.new().of(MK.SKIN); var c: Color = col(ROOT[id][5]) if ROOT.has(id) else {"pea": col("a9b85a"), "corn": col("f4cf4a"), "lentil": col("8a6038"), "berry": col("7a2a58")}.get(id, col("e8dcc0")); var r: float = {"carrot": 0.016, "leek": 0.017, "pea": 0.010, "corn": 0.010, "lentil": 0.008, "berry": 0.012, "fish": 0.021, "mushroom": 0.019}.get(id, 0.019)
	if id in ["carrot", "leek"]: return m.cyl(Vector3(0, -0.006, 0), Vector3(0, 0.006, 0), r, r, c, 9)
	if id in ["pea", "corn", "lentil", "berry"]: return m.ball(Vector3.ZERO, Vector3.ONE * r, c, 7)
	return m.box(Transform3D(Basis(Vector3.UP, 0.3), Vector3.ZERO), Vector3(r, r * 0.75, r * 0.9), 0.005, c)

# ---------------------------------------------------------------- fish
## A whole one, lying on its left side with its nose to -x; l is how long. Head, back bone with the tail, and the two sides can be had one by one.
static func fish(k: String, l := 0.34, what := "all") -> MK:
	var q: Array = FISH[kind(k)]; var c: Array = q[4]; var back := col(c[0]); var side := col(c[1]); var belly := col(c[2]); var fin := col(c[3]); var flat: bool = kind(k) == "flounder"; var slim: float = {"garfish": 0.42, "pike": 0.72, "burbot": 0.8, "herring": 0.8, "mackerel": 0.82, "carp": 1.35, "tench": 1.15, "flounder": 1.9}.get(kind(k), 1.0)
	var m := MK.new().of(MK.GLAZE); var hi := l * 0.125 * slim; var th := l * 0.060 * (0.62 if flat else 1.0); var y := th; var n := 15
	if what in ["all", "head"]: # one skin from nose to tail, and then painted
		var prof := []; for i in n + 1: var u := i / float(n); prof.append(Vector2(maxf(0.03, sin(pow(u, 0.72) * PI * 0.93 + 0.12)) * hi if u > 0.0 else 0.002, (u - 0.5) * l * 0.84 - l * 0.06))
		if what == "head": prof = prof.slice(0, 5) + [Vector2(0.001, prof[4].y)]
		m.lathe(prof, Transform3D(Basis(Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, th / hi, 0)), Vector3(0, y, 0)), side, 26); m.work()
		for i in m.v.size():
			var p := m.v[i]; var u := (p.x + l * 0.06) / (l * 0.84) + 0.5; var r := maxf(0.10, sin(pow(clampf(u, 0.0, 1.0), 0.72) * PI * 0.93 + 0.12)) * hi; var z := p.z / r; var c2 := back if z < -0.42 else (belly if z > 0.52 else side); if u < 0.24 and z < 0.3: c2 = back.lerp(side, 0.45)
			elif c[4] == "bars" and z < 0.25 and fposmod(u * 9.0, 1.0) < 0.42: c2 = back.darkened(0.2)
			elif c[4] == "dots" and z < 0.45 and _rnd(floori(u * 26.0) * 7 + floori(z * 6.0) * 31) < 0.22: c2 = back.darkened(0.32) if kind(k) != "char" else col("f5c6b0")
			m.c[i] = c2
	if what == "under": m.lathe([Vector2(0.002, -l * 0.26), Vector2(hi * 0.92, -l * 0.18), Vector2(hi * 0.95, 0.0), Vector2(hi * 0.5, l * 0.22), Vector2(0.002, l * 0.31)], Transform3D(Basis(Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, th / hi * 0.5, 0)), Vector3(0, y * 0.6, 0)), side, 22)
	if what in ["all", "head"]:
		var x := -l * 0.5 + l * 0.085; m.of(MK.PLAIN).ball(Vector3(x, y + th * 0.52, -hi * 0.16), Vector3(0.011, 0.010, 0.011) * (l / 0.34), col("f0e6c0"), 8).ball(Vector3(x, y + th * 0.62, -hi * 0.16), Vector3(0.0065, 0.009, 0.0065) * (l / 0.34), col("1f1c26"), 6)
		m.of(MK.GLAZE).tube([Vector3(-l * 0.285, y + th * 0.72, -hi * 0.62), Vector3(-l * 0.262, y + th * 0.95, 0), Vector3(-l * 0.285, y + th * 0.66, hi * 0.62)], 0.006, back.lerp(side, 0.5).darkened(0.12), 5)
	if what == "bones": # a comb, and the tail at the end of it
		m.of(MK.PLAIN).cyl(Vector3(-l * 0.26, y, 0), Vector3(l * 0.32, y, 0), 0.007, 0.005, col("f6efe2"), 6); for i in 9: var x := lerpf(-l * 0.22, l * 0.24, i / 8.0); var h := hi * 0.72 * sin(0.5 + i * 0.27); m.cyl(Vector3(x, y, -h), Vector3(x + 0.006, y, h), 0.0045, 0.0045, col("f2eada"), 5)
	if what in ["all", "bones"]:
		m.of(MK.EAR); for s: float in [-1.0, 1.0]: m.tube([Vector3(l * 0.33, y, 0), Vector3(l * 0.43, y, s * hi * 0.5), Vector3(l * 0.5, y, s * hi * 1.0)], 0.012, fin, 6, 0, 0, 0.006); m.tube([Vector3(l * 0.35, y, 0), Vector3(l * 0.46, y, s * hi * 0.35)], 0.011, fin.darkened(0.06), 5)
		if what == "all": for i in 5: var x := lerpf(-l * 0.14, l * 0.12, i / 4.0); m.tube([Vector3(x, y, -hi * 0.85), Vector3(x + 0.014, y, -hi * (1.35 - 0.09 * i))], 0.0075, fin.darkened(0.08), 5)
		if what == "all": for s in 2: m.tube([Vector3(l * (0.02 + 0.16 * s), y, hi * 0.8), Vector3(l * (0.05 + 0.16 * s), y, hi * 1.22)], 0.0075, fin, 5)
	return m
## One side of it, without bones: flakes that lie like tiles. Skin underneath.
static func fillet(k: String, l := 0.24) -> MK:
	var q: Array = FISH[kind(k)]; var meat := col(q[3]); var m := MK.new().of(MK.SKIN); var th: float = 0.010 + 0.0055 * float(q[1]); var n := 9
	for i in n:
		var u := (i + 0.5) / n; var w := l * 0.155 * sin(pow(u, 0.62) * PI * 0.86 + 0.30); var t := th * lerpf(1.0, 0.45, u); var x := (u - 0.5) * l
		m.box(Transform3D(Basis(Vector3.UP, 0.45), Vector3(x, t * 0.55, 0)), Vector3(l / n * 0.60, t * 0.55, w), 0.005, meat.darkened(0.05 * (i % 2)))
	m.of(MK.GLAZE).box(Transform3D(Basis(), Vector3(-l * 0.02, 0.003, 0)), Vector3(l * 0.46, 0.004, l * 0.135), 0.003, col(q[4][1])); return m
static func _rnd(i: int) -> float: return fposmod(sin(i * 12.9898) * 43758.5453, 1.0)
static func raw_of(k: String) -> Color: var q: Array = FISH[kind(k)]; var r := col(q[2]); var d := col(q[3]); return Color(minf(1.0, pow(r.r / d.r, 1.72)), minf(1.0, pow(r.g / d.g, 1.72)), minf(1.0, pow(r.b / d.b, 1.72))) * 0.94

# ---------------------------------------------------------------- what it becomes
## Everything that is neither whole nor a slice. Lying flat, on its foot.
static func form(f: String) -> MK:
	var m := MK.new().of(MK.PLAIN)
	match f:
		"curl": m.of(MK.CLOTH).tube([Vector3(-0.03, 0.010, 0), Vector3(-0.012, 0.018, 0.006), Vector3(0.010, 0.006, 0.010), Vector3(0.026, 0.014, 0)], 0.006, Color.WHITE, 5)
		"disc": m.of(MK.GLAZE).cyl(Vector3(0, -0.010, 0), Vector3(0, 0.0, 0), 0.146, 0.146, Color("fbfaf6"), 30)
		"fat": m.of(MK.GLASS).cyl(Vector3(0, 0, 0), Vector3(0, 0.005, 0), 0.118, 0.118, Color("fbe79a"), 26)
		"pat": m.of(MK.GLAZE); _b(m, Vector3(0, 0.014, 0), Vector3(0.020, 0.014, 0.020), col("f6d774"))
		"crumbs": for i in 46: var a := i * 2.4; var r := 0.098 * sqrt(i / 46.0); m.ball(Vector3(cos(a) * r, 0.008 + 0.022 * (1.0 - r * 9.0) + 0.006 * (i % 3), sin(a) * r), Vector3.ONE * (0.011 + 0.003 * (i % 3)), [col("f0d9a4"), col("e6c88c"), col("f6e6bc")][i % 3], 6)
		"dough": m.ball(Vector3(0, 0.045, 0), Vector3(0.085, 0.045, 0.080), col("f5e6c4"), 16)
		"loaf": m.ball(Vector3(0, 0.050, 0), Vector3(0.115, 0.052, 0.100), col("f2ddb0"), 18); for r: float in [0.0, PI / 2]: _b(m, Vector3(0, 0.098, 0), Vector3(0.085, 0.010, 0.010), col("fdf3d8"), 0.004, Vector3(0, r, 0))
		"twist": for i in 30: var u := i / 29.0; var a := u * TAU * 4.0; m.ball(Vector3(cos(a) * 0.016, u * 0.19 + 0.015, sin(a) * 0.016), Vector3(0.019, 0.017, 0.019), col("f5e3ba").darkened(0.02 * (i % 2)), 7)
		"cake": m.cyl(Vector3.ZERO, Vector3(0, 0.026, 0), 0.040, 0.038, col("f4e2b6"), 13); for i in 7: m.ball(Vector3(cos(i * 2.4) * 0.026, 0.027, sin(i * 2.4) * 0.026), Vector3(0.005, 0.003, 0.005), col("6fa84a"), 5)
		"pancake": m.cyl(Vector3.ZERO, Vector3(0, 0.008, 0), 0.118, 0.116, col("fbf0cc"), 26)
		"omelette": m.cyl(Vector3.ZERO, Vector3(0, 0.014, 0), 0.120, 0.116, col("fbe08a"), 26); for i in 9: m.cyl(Vector3(cos(i * 2.4) * 0.035 * sqrt(i), 0.012, sin(i * 2.4) * 0.035 * sqrt(i)), Vector3(cos(i * 2.4) * 0.035 * sqrt(i), 0.017, sin(i * 2.4) * 0.035 * sqrt(i)), 0.012, 0.012, col("a9c46a"), 7)
		"parcel": m.of(MK.CLOTH).ball(Vector3(0, 0.028, 0), Vector3(0.155, 0.030, 0.062), col("e2cfa6"), 14); for s: float in [-1.0, 1.0]: m.cyl(Vector3(s * 0.140, 0.026, 0), Vector3(s * 0.200, 0.034, 0), 0.010, 0.030, col("d6c094"), 8); m.of(MK.CLOTH).torus(Vector3(0, 0.028, 0), 0.062, 0.005, col("c8554a"), 16, 5, 0, 0, Vector3(0, 0, PI / 2), Vector3(0.52, 1, 1))
		"sheet": m.of(MK.CLOTH); _b(m, Vector3(0, 0.003, 0), Vector3(0.205, 0.003, 0.130), col("e8d8b2"))
		"mash": for i in 40: var a := i * 2.4; var r := 0.128 * sqrt(i / 40.0); m.ball(Vector3(cos(a) * r, 0.010 + 0.010 * ((i * 7) % 5) / 5.0, sin(a) * r), Vector3(0.027, 0.014, 0.027), col("f7ecc0").darkened(0.02 * (i % 3)), 7)
		"bake_mash", "bake_crumbs", "bake_stew", "bake_apple": # what lies in the oven dish
			for c in 54:
				var i := c / 6; var j := c % 6; var p := Vector3((i - 4) * 0.036, 0.0, (j - 2.5) * 0.036); var k := (i * 5 + j * 3) % 7
				match f:
					"bake_mash": m.ball(p + Vector3(0, 0.064 + 0.007 * sin(i * 1.2 + j * 0.4), 0), Vector3(0.024, 0.014, 0.024), col("f8edc2").darkened(0.02 * (k % 2)), 7)
					"bake_crumbs": m.ball(p + Vector3(0, 0.060 + 0.004 * (k % 3), 0), Vector3.ONE * (0.016 + 0.002 * (k % 3)), [col("efd59a"), col("e2bf80"), col("f5e4b4")][k % 3], 6)
					"bake_stew": m.ball(p + Vector3(0, 0.040, 0), Vector3(0.024, 0.015, 0.024), [col("9a6a40"), col("8a5a36"), col("e08a3a"), col("a9784a")][k % 4], 7)
					"bake_apple": m.ball(p + Vector3(0, 0.026, 0), Vector3(0.024, 0.014, 0.020), [col("f2e2ae"), col("ecd494"), col("e6c884")][k % 3], 7)
		"potato_ash": m.ball(Vector3(0, 0.040, 0), Vector3(0.056, 0.040, 0.043), col("b99a72"), 13)
		"potato_open": m.ball(Vector3(0, 0.036, 0), Vector3(0.058, 0.036, 0.046), col("6a5238"), 13).ball(Vector3(0, 0.058, 0), Vector3(0.042, 0.020, 0.026), col("fbf0c4"), 10)
		"smoked": return fish("white", 0.30)
		"tuft": m.of(MK.NEEDLE); for i in 6: var a := i * 2.4; m.tube([Vector3(0, 0.004, 0), Vector3(cos(a) * 0.016, 0.014, sin(a) * 0.016), Vector3(cos(a) * 0.030, 0.014 + 0.004 * (i % 2), sin(a) * 0.030)], 0.0045, [col("6fa84a"), col("8abf5c")][i % 2], 4)
	return m
## Little bits on top: a pinch of this, a brush of that. About as large as a mitten.
static func pinch(id: String) -> MK:
	var m := MK.new().of(MK.PLAIN); var c: Color = {"salt": col("ffffff"), "sugar": col("fffdf6"), "pepper": col("3a3238"), "dill": col("6fa84a"), "thyme": col("6a8a52"), "parsley": col("4f9a3f"), "chive": col("6fb04e"), "flour": col("fffaf0"), "oats": col("ecd6a0"), "crumbs": col("dca860"), "cheese": col("f4cc5a"), "juniper": col("4a4f86"), "mustard": col("dcae3a"), "honey": col("e8a83a"), "oil": col("f0d070"), "butter": col("f8dc80")}.get(id, col("f6efe0")); var r := RandomNumberGenerator.new(); r.seed = hash(id)
	var n: int = {"flour": 60, "oats": 54, "crumbs": 54, "cheese": 40, "mustard": 30, "honey": 26, "oil": 22}.get(id, 17); if id in ["honey", "oil", "mustard"]: m.of(MK.GLAZE)
	for i in n:
		var p := Vector3(r.randf_range(-0.085, 0.085), 0.003, r.randf_range(-0.030, 0.030)); if Vector2(p.x / 0.09, p.z / 0.034).length() > 1.0: p *= 0.7
		match id:
			"dill", "thyme", "chive", "parsley": m.tube([p, p + Vector3(r.randf_range(-0.010, 0.010), 0.005, r.randf_range(-0.010, 0.010))], 0.0035, c.lightened(r.randf() * 0.15), 4)
			"cheese": m.tube([p, p + Vector3(r.randf_range(-0.016, 0.016), 0.006, r.randf_range(-0.016, 0.016))], 0.0042, c.lightened(r.randf() * 0.15), 4)
			"oats": m.ball(p, Vector3(0.0075, 0.0035, 0.0055), c.darkened(r.randf() * 0.12), 5)
			_: m.ball(p, Vector3.ONE * (0.0038 if not id in ["honey", "oil", "mustard", "flour"] else 0.0085) * Vector3(1, 0.5, 1), c, 5)
	return m

## What lands in front of somebody: a plate or a bowl, and on it what the book says (Recipes.BOOK, "plate").
static func plated(q: Array, k := "white") -> MK:
	var m := MK.new(); var on: String = q[0]
	if on == "deep":
		var c := col(q[1]); m.of(MK.GLAZE).cyl(Vector3(0, 0.030, 0), Vector3(0, 0.042, 0), 0.080, 0.082, c, 20); var l: Array = q[2]; m.of(MK.PLAIN)
		for i in l.size() * 3: var a := i * 2.4; var r := 0.062 * sqrt((i + 0.6) / maxf(1.0, l.size() * 3.0)); m.box(Transform3D(Basis.from_euler(Vector3(0.3, a, 0.2)), Vector3(cos(a) * r, 0.044, sin(a) * r)), Vector3(0.012, 0.007, 0.010), 0.004, col(l[i % l.size()]))
	var y := 0.020 if on == "board" else 0.012; var at := func(o: MK, x: float, z: float, r := 0.0, s := 1.0, up := 0.0) -> void: m.append(o, Transform3D(Basis(Vector3.UP, r).scaled(Vector3.ONE * s), Vector3(x, y + up, z)))
	var gold := func(o: MK, c: Color, k2: float) -> MK:
		o.work(); for i in o.c.size(): o.c[i] = o.c[i].lerp(c, k2)
		return o
	var toast := col("c98a3e")
	for w: String in q.slice(1 if on != "deep" else 3):
		match w:
			"fillet": at.call(gold.call(fillet(k, 0.19), toast, 0.55), -0.010, -0.018, 0.25); at.call(gold.call(fillet(k, 0.17), toast, 0.62), 0.012, 0.030, 0.15, 1.0, 0.006)
			"fish": at.call(gold.call(fish(k, 0.25), col("9a6430"), 0.42), -0.004, 0.0, 0.25)
			"opened": _b(m.of(MK.CLOTH), Vector3(0, y + 0.003, 0), Vector3(0.125, 0.003, 0.070), col("dcc8a0")); at.call(gold.call(fish(k, 0.22), col("f0dcc0"), 0.25), 0, 0, 0.1, 1.0, 0.004)
			"smoked": at.call(gold.call(fish(k, 0.27), col("b0762c"), 0.62), 0, -0.01, 0.1)
			"lemon": for i in 2: at.call(slice("lemon", 2 + i), 0.068 - 0.026 * i, 0.052 - 0.004 * i, 1.1 + i * 0.5, 0.72, 0.020)
			"dill", "thyme", "parsley", "chive", "juniper": for i in 3: at.call(pinch(w), 0.0, 0.0, i * 1.3, 0.75, 0.030 + 0.003 * i) if on != "deep" else at.call(pinch(w), 0, 0, i * 1.3, 0.6, 0.034)
			"potatoes": for i in 3: m.of(MK.SKIN).ball(Vector3(-0.070 + 0.024 * i, y + 0.018, 0.050 - 0.012 * (i % 2)), Vector3(0.022, 0.018, 0.019), col("f0d98e").darkened(0.05 * (i % 2)), 9)
			"butterpat": m.of(MK.GLAZE).box(Transform3D(Basis(Vector3.UP, 0.4), Vector3(0.085 if on == "board" else 0.0, y + 0.022 if on == "board" else y + 0.045, 0.05 if on == "board" else 0.045)), Vector3(0.016, 0.009, 0.016), 0.003, col("f8da78"))
			"twist": for i in 2: m.append(gold.call(form("twist"), toast, 0.6), Transform3D(Basis(Vector3.BACK, PI / 2) * Basis(Vector3.UP, i), Vector3(0.09, y + 0.022, -0.035 + 0.06 * i)))
			"loaf": at.call(gold.call(form("loaf"), col("a8662c"), 0.72), -0.03, -0.01, 0.3, 0.80); for i in 2: at.call(slice("bread", 3), 0.075 + 0.02 * i, 0.0, 0.1, 0.75, 0.035)
			"pancakes": for i in 4: at.call(gold.call(form("pancake"), toast, 0.42 + 0.08 * (i % 2)), 0.004 * (i % 2), 0.004 * (i % 3), i, 0.80, 0.0075 * i)
			"berries": for i in 9: m.of(MK.GLAZE).ball(Vector3(0.030 * cos(i * 2.4) * sqrt(i * 0.3), (y + 0.036 if on == "plate" else 0.046), 0.030 * sin(i * 2.4) * sqrt(i * 0.3)), Vector3.ONE * 0.010, [col("6a2452"), col("3f2a6a"), col("c03a4a")][i % 3], 7)
			"omelette": at.call(gold.call(form("omelette"), toast, 0.28), 0, 0, 0.0, 0.78)
			"cakes": for i in 3: at.call(gold.call(form("cake"), toast, 0.58), -0.035 + 0.035 * i, -0.028 + 0.044 * (i % 2), i, 1.0, 0.004 * (i % 2))
			"skewer": m.of(MK.WOOD).cyl(Vector3(-0.15, y + 0.020, 0), Vector3(0.15, y + 0.020, 0.01), 0.005, 0.005, Ware.PALE, 5); for i in 7: var o := piece(["fish", "onion", "leek"][i % 3]); m.append(gold.call(o, toast, 0.4), Transform3D(Basis.from_euler(Vector3(0, 0, PI / 2)), Vector3(-0.095 + 0.031 * i, y + 0.020, 0.003)))
			"slices": for i in 5: m.of(MK.SKIN).box(Transform3D(Basis.from_euler(Vector3(0, 0.3, 0.30)), Vector3(-0.060 + 0.026 * i, y + 0.010, -0.012)), Vector3(0.020, 0.003, 0.046), 0.002, col(FISH[kind(k)][2]).darkened(0.03 * (i % 2)))
			"sauce": m.of(MK.GLAZE).cyl(Vector3(0.068, y, 0.046), Vector3(0.068, y + 0.016, 0.046), 0.022, 0.026, Ware.CREAM, 11).cyl(Vector3(0.068, y + 0.014, 0.046), Vector3(0.068, y + 0.019, 0.046), 0.021, 0.021, col("e0b64c"), 11)
			"pie": _b(m.of(MK.PLAIN), Vector3(0, y + 0.016, 0), Vector3(0.058, 0.016, 0.042), col("8f6038")); for i in 12: m.ball(Vector3(-0.045 + 0.030 * (i % 4), y + 0.040, -0.030 + 0.030 * (i / 4)), Vector3(0.019, 0.012, 0.018), col("f2d48a").lerp(toast, 0.35 * (i % 3)), 7)
			"cream": m.of(MK.GLAZE).ball(Vector3(0.006, 0.046 if on == "deep" else y + 0.03, 0), Vector3(0.024, 0.010, 0.022), col("fffaf0"), 10)
			"swirl": for i in 14: m.of(MK.GLAZE).ball(Vector3(cos(i * 0.55) * 0.0042 * i, 0.0435, sin(i * 0.55) * 0.0042 * i), Vector3(0.007, 0.003, 0.007), col("fff4d8"), 5)
			"mustard": m.of(MK.GLAZE).ball(Vector3(0.0, 0.045, 0.0), Vector3(0.016, 0.006, 0.013), col("c8962a"), 8)
	return m

# ---------------------------------------------------------------- little pictures for the pages
static var _pics := {}
## Seen from the front, or a plate from above, one square for each cube. Drawn on a spare core; until then the place is empty.
static func icon(key: String, make: Callable, sz := 48, above := false) -> TextureRect:
	var r := TextureRect.new(); r.custom_minimum_size = Vector2(sz, sz); r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; r.mouse_filter = Control.MOUSE_FILTER_IGNORE; r.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if _pics.has(key): r.texture = _pics[key]; return r
	G.dark.aside(_draw.bind(make, above), func(im: Image) -> void:
		if im == null: return
		_pics[key] = ImageTexture.create_from_image(im); if is_instance_valid(r): r.texture = _pics[key])
	return r
static func _draw(make: Callable, above: bool) -> Image:
	var x := Vox.new().sample((make.call() as MK).work(), S if not above else 0.0105); if x.pos.is_empty(): return null
	var lo := Vector2i(999, 999); var hi := Vector2i(-999, -999); var top := {}
	for i in x.pos.size():
		var p := x.pos[i]; var c := Vector2i(p.x, -p.y) if not above else Vector2i(p.x, p.z); var d := p.z if not above else p.y; lo = Vector2i(mini(lo.x, c.x), mini(lo.y, c.y)); hi = Vector2i(maxi(hi.x, c.x), maxi(hi.y, c.y))
		if not top.has(c) or int(top[c][0]) < d: top[c] = [d, i]
	var w := hi.x - lo.x + 3; var h := hi.y - lo.y + 3; var s := maxi(w, h); var off := Vector2i((s - w) / 2 + 1, (s - h) / 2 + 1); var im := Image.create(s, s, false, Image.FORMAT_RGBA8)
	for c: Vector2i in top:
		var i: int = top[c][1]; var q := Color.hex(x.col[i] & 0xffffffff); q.a = 1.0; var n := x.nrm[i].normalized(); q = q.lightened(0.12 * maxf(0.0, n.y if not above else n.z * -1.0)) if n.y > 0.0 or above else q.darkened(0.18 * -n.y)
		im.set_pixelv(c - lo + off, q)
	for y in s: for z in s: # a thin dark edge, so that flour shows on paper
		if im.get_pixel(z, y).a == 0.0 and [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)].any(func(d: Vector2i) -> bool: var q := Vector2i(z, y) + d; return q.x >= 0 and q.y >= 0 and q.x < s and q.y < s and im.get_pixelv(q).a == 1.0): im.set_pixel(z, y, Color(0.23, 0.2, 0.31, 0.55))
	return im
static func face(id: String, sz := 48) -> TextureRect: return icon("g_" + id, whole.bind(id), sz)
static func served(id: String, sz := 96, k := "white") -> TextureRect:
	var q: Array = Recipes.of(id).plate; return icon("d_" + id, func() -> MK: return Ware.make({"deep": "deep", "board": "small"}.get(q[0], "plate")).append(plated(q, k), Transform3D()), sz, true)
