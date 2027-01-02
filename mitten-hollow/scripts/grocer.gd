class_name Grocer
extends RefCounted
## Shops for food. One is a name, somebody behind the counter, what they say, and what lies in the crates: a town that wants a market only adds one
## (`Grocer.more["market"] = {...}`, with the same four things). House rules as in the other shops, and one more: whoever has no cones left takes the
## potatoes anyway and pays with a plate of something.

const SHOPS := {"grocer": {"name": "The Full Basket", "who": "Barley", "say": ["Everything in here wants to be soup when it grows up.", "Take two. One gets lonely.", "I keep a little of everything in my cheeks. Just in case."], "goods": []}}      # no list: they have it all
static var more := {}
const FISH := ["white", "herring", "cod", "perch", "trout", "mackerel", "char"]      # what came up from the harbour today, for days without a rod
const ICE := 3

static func all() -> Dictionary: return SHOPS.merged(more)
static func has(id: String) -> bool: return SHOPS.has(id) or more.has(id)
static func goods(id: String) -> Array: var l: Array = all()[id].goods; return l if not l.is_empty() else Foods.LIST.keys()
static func today(id: String) -> String: var l: Array = all()[id].get("fish", FISH); return l[posmod(G.days.n * 3 + hash(id), l.size())] if not l.is_empty() else ""
## What is still missing for the dish on the list.
static func list() -> Array: return Cook.missing(G.cook.plan) if G.cook.plan != "" else []
static func cost(l: Array) -> int:
	var o := 0; for k: String in l: o += ICE if k == "fish" else Foods.cost(k)
	return o
static func buy(id: String, k: String) -> String:
	var n := ICE if k == "fish" else Foods.cost(k); var free := G.goods.cones < n
	if k == "fish" and not G.larder.pack(today(id), 420.0, 34.0, "", "the harbour"): return "Your ice box is full. Cook one first, I'd say."
	if k != "fish": G.larder.put(k, int(Foods.LIST[k][2]))
	if free: return "No cones? Take it. Bring me a plate of it some time."
	G.goods.cones -= n; G.days.tally("spent", n); G.goods.earn(0); return "%s. %s" % [Foods.named(k) if k != "fish" else Friends._cap(Foods.fish_name(today(id))), Foods.LIST[k][4] if k != "fish" else "Came up from the harbour this morning, on ice."]
static func buy_all(id: String) -> String:
	var l := list(); if l.is_empty(): return ""
	var short := G.goods.cones < cost(l); for k: String in l: buy(id, k)
	return "That's everything for %s.%s" % [Recipes.said(G.cook.plan), " You owe me a taste." if short else " Off you go, before the pan gets cold."]

static func open(id: String, at := "", said := "") -> void:
	var ui := G.ui; var s: Dictionary = all()[id]; var v := ui._open("grocer", Control.PRESET_CENTER, Vector2.ZERO, 0); v.add_theme_constant_override("separation", 9); G.cook.been = true
	var top := HBoxContainer.new(); v.add_child(top); var t := ui.label(s.name, 31, UI.ROSE, 700); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(t); top.add_child(Shelf.purse(24))
	var line := ui.label("%s: \"%s\"" % [s.who, s.say[(G.days.n + absi(hash(id))) % s.say.size()]] if said == "" else "%s: \"%s\"" % [s.who, said], 17, UI.MUTE.darkened(0.2) if said == "" else UI.PINE, 500); line.clip_text = true; line.custom_minimum_size.x = 780; v.add_child(line); var first: Button
	var plan: String = G.cook.plan; var l := list(); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 8); v.add_child(h)
	if plan != "" and not l.is_empty(): # the list wrote itself
		var b := ui.button("All for %s  (%d)" % [Recipes.said(plan), cost(l)], func() -> void: G.sfx.ui("done", -4.0, 1.1); _glad(id); open(id, "", buy_all(id)), true, 19); h.add_child(b); first = b; for k: String in l.slice(0, 9): h.add_child(Foods.face(k, 34))
	else: h.add_child(ui.label("Your list: %s" % ("everything for %s is in your basket." % Recipes.said(plan) if plan != "" else "empty. Choose something in the cook book, and it writes itself."), 16, UI.INK, 500))
	var g := GridContainer.new(); g.columns = 9; g.add_theme_constant_override("h_separation", 6); g.add_theme_constant_override("v_separation", 6); v.add_child(g); var all_: Array = goods(id).duplicate(); if today(id) != "": all_.append("fish")
	for k: String in all_:
		var n := ICE if k == "fish" else Foods.cost(k); var b := ui.button("", func() -> void: G.sfx.ui("point", -6.0, 1.2); _glad(id); open(id, k, buy(id, k))); b.custom_minimum_size = Vector2(84, 76); b.set_meta("item", k); for w: String in ["normal", "hover"]: b.add_theme_stylebox_override(w, UI.sb(UI.PAPER if w == "normal" else Color("ffe9c9"), 14, 4, 3, UI.ROSE if k in l else Color(0, 0, 0, 0)))
		var f := Foods.face(k, 46) if k != "fish" else Foods.icon("fish_" + today(id), Foods.fish.bind(today(id)), 56, true); f.position = Vector2(8, 5); f.size = Vector2(68, 46); b.add_child(f); var c := ui.label(str(n), 14, UI.INK, 700); c.position = Vector2(8, 52); b.add_child(c); var cone := Control.new(); cone.position = Vector2(20, 56); cone.mouse_filter = Control.MOUSE_FILTER_IGNORE; cone.draw.connect(func() -> void: Shelf.pix(cone, "cone", Vector2.ZERO, 1.5)); b.add_child(cone)
		var mine := G.larder.have(k) if k != "fish" else G.larder.fish.size(); if mine > 0: var m := ui.label("x%d" % mine, 14, UI.PINE, 700); m.position = Vector2(50, 52); b.add_child(m)
		g.add_child(b); var tell := func() -> void: line.text = "%s, for %d dishes. \"%s\"" % [Foods.named(k), int(Foods.LIST[k][2]), Foods.LIST[k][4]] if k != "fish" else "%s, from the harbour, on ice." % Friends._cap(Foods.fish_name(today(id))); line.add_theme_color_override("font_color", UI.INK)
		b.focus_entered.connect(tell); b.mouse_entered.connect(tell); if k == at or first == null: first = b
	var two := HBoxContainer.new(); two.add_theme_constant_override("separation", 10); v.add_child(two); var z := ui.button("Back to the street", G.main.resume, true, 20); two.add_child(z); two.add_child(ui.button("The cook book", CookPage.open.bind("", open.bind(id)), false, 20)); for c: Control in two.get_children(): c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ui._back = G.main.resume; ui._focus(first)
static func _glad(id: String) -> void: if G.main.keepers.has(id): G.main.keepers[id].joy = 2.0; G.main.keepers[id].wave = 1.2

## What stands in front of the shop: crates, tilted so that you can see into them, a sack, and a barrel of apples.
static func crates(c: MK) -> void:
	var z := Lane.D + 0.95; var l := [["potato", -1.30, 0.42], ["carrot", -1.95, 0.42], ["leek", -2.60, 0.42], ["cabbage", -1.62, 0.86], ["apple", -2.28, 0.86]]
	for q: Array in l:
		var t := Transform3D(Basis(Vector3.RIGHT, 0.34), Vector3(q[1], q[2], z - 0.34 * (1.0 if q[2] > 0.6 else 0.0))); c.of(MK.WOOD); for s: float in [-1.0, 1.0]: c.box(t * Transform3D(Basis(), Vector3(s * 0.29, 0.02, 0)), Vector3(0.022, 0.11, 0.24), 0.008, World.LOG2); c.box(t * Transform3D(Basis(), Vector3(0, 0.02, s * 0.23)), Vector3(0.30, 0.11, 0.022), 0.008, World.LOG2.lightened(0.08))
		c.box(t * Transform3D(Basis(), Vector3(0, -0.07, 0)), Vector3(0.29, 0.02, 0.22), 0.008, World.LOG); var big := 2.0 if q[0] != "cabbage" else 1.7
		for i in 9 if q[0] in ["potato", "apple"] else (4 if q[0] == "cabbage" else 7): var n := 3 if q[0] in ["potato", "apple"] else (2 if q[0] == "cabbage" else 7); var x := (i % n - (n - 1) * 0.5) * (0.17 if n == 3 else (0.26 if n == 2 else 0.075)); var y := (i / n - 1.0) * 0.14 if n == 3 else ((i / n - 0.5) * 0.22 if n == 2 else 0.0); c.append(Foods.whole(q[0]), t * Transform3D((Basis(Vector3.UP, PI / 2 + 0.1 * (i % 3)) if n == 7 else Basis(Vector3.UP, i * 1.3)).scaled(Vector3.ONE * big * (1.0 if n != 7 else 0.85)), Vector3(x, -0.05 + 0.02 * (i % 2), y)))
	c.of(MK.WOOD); for x: float in [-1.30, -1.95, -2.60]: for s: float in [-0.2, 0.2]: c.box(Transform3D(Basis(), Vector3(x + s, 0.14, z)), Vector3(0.05, 0.16, 0.18), 0.01, World.LOG)
