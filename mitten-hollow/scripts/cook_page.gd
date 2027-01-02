class_name CookPage
extends RefCounted
## The cook book on the page: what you can cook, what it takes, how it goes, and who made it for whom. It lies in the kitchen and by the fire, and comes along to the shops.

const DID := {"fillet": "Fillet the fish", "scale": "Scale the fish and rinse it", "cube": "Cut the fish into pieces", "peel": "Peel the %s", "cut": "Cut the %s", "rub": "%s on it", "put": "%s: in it goes", "stir": "Stir until it goes soft", "knead": "Work it with your hands", "whisk": "Whisk until it is smooth", "mash": "Mash it", "shape": "Shape it", "stuff": "%s in its belly", "wrap": "Fold it into the paper", "thread": "Thread it on the skewer", "twist": "Wind it round a stick", "press": "Something heavy on top, two nights in the cold", "cover": "Into the dish with it", "pour": "Pour it in the pan", "soak": "Into the brine for an hour",
	"fry": "Fry it, and turn it once it is golden", "grill": "Onto the grate, turn it when it lets go", "roast": "Into the heat, until it is soft", "bake": "Bake it golden", "plank": "Lean it at the embers", "smoke": "Smoke it, slowly", "toast": "Over the embers, and keep turning", "simmer": "Let it simmer, and stir", "lay": "On the plates"}
static func _text(v: Control, t: String, sz := 16, w := 400, c := UI.INK) -> Label: var l := G.ui.label(t, sz, c, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = w; v.add_child(l); return l
static func steps(id: String) -> Array:
	var o := []; for s: Array in Recipes.of(id)["do"]:
		var t: String = DID[s[0]]; if "%s" in t: t = Friends._cap(t % (", ".join((s[1] as Array).map(func(k: String) -> String: return Foods.said(k) if k != "water" else "water")) if s[1] is Array else Foods.said(s[1])))
		if o.is_empty() or o[-1] != t: o.append(t)
	return o
## at: "home", "fire", or "" for only reading.
static func open(at: String, back := Callable(), on := "", leaf := 0) -> void:
	var ui := G.ui; if not back.is_valid(): back = G.main.resume
	var v := ui._open("cookbook", Control.PRESET_CENTER, Vector2.ZERO, 0); v.add_theme_constant_override("separation", 8); var top := HBoxContainer.new(); v.add_child(top); var t := ui.label("The cook book", 30, UI.ROSE, 700); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(t); var first: Button
	if at != "" and G.cook.jobs.has(at) and (G.cook.jobs[at] as Cook.Job).open():
		var j: Cook.Job = G.cook.jobs[at]; var b := ui.button("Go on with %s" % Recipes.said(j.id), func() -> void: var p := _who(); G.main.resume(); G.cook.join(p, at), true, 21); v.add_child(b); first = b
		if not j.ok.any(func(x: bool) -> bool: return x): v.add_child(ui.button("Put it all back on the shelf", func() -> void: G.cook.put_back(at); open(at, back), false, 17))
	var ids: Array = Recipes.BOOK.keys().filter(func(k: String) -> bool: return at == "" or at in Recipes.of(k)["at"]); ids.sort_custom(func(a: String, b: String) -> bool: return [int(not G.cook.knows(a)), mini(1, Cook.missing(a).size()), Recipes.BOOK.keys().find(a)] < [int(not G.cook.knows(b)), mini(1, Cook.missing(b).size()), Recipes.BOOK.keys().find(b)])
	var n := 12; var leaves: int = ceili(ids.size() / float(n)); leaf = posmod(leaf, leaves); var line := ui.label("", 16, UI.INK, 500); line.custom_minimum_size.x = 760; line.clip_text = true; v.add_child(line); var g := GridContainer.new(); g.columns = 4; g.add_theme_constant_override("h_separation", 9); g.add_theme_constant_override("v_separation", 9); v.add_child(g)
	for id: String in ids.slice(leaf * n, leaf * n + n):
		var know: bool = G.cook.knows(id); var miss := Cook.missing(id); var b := ui.button("", (recipe.bind(id, at, open.bind(at, back, id, leaf))) if know else Callable()); b.custom_minimum_size = Vector2(196, 92); b.set_meta("item", id); g.add_child(b); var f: Control = Foods.served(id, 76) if know else ui.label("?", 44, UI.MUTE, 700); f.position = Vector2(10, 8) if know else Vector2(36, 12); b.add_child(f); if know: f.size = Vector2(76, 76)
		var c := VBoxContainer.new(); c.position = Vector2(92, 12); c.custom_minimum_size.x = 98; c.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.add_theme_constant_override("separation", -2); b.add_child(c); var w: Label = _text(c, Recipes.named(id) if know else "Somebody knows", 15, 98, UI.INK if know else UI.MUTE); w.add_theme_constant_override("line_spacing", -4)
		var st := "Cooked %s" % Days._times(G.cook.book[id].n) if G.cook.book.has(id) else ""; if know: c.add_child(ui.label("All there" if miss.is_empty() else "%d missing" % miss.size(), 13, UI.PINE if miss.is_empty() else UI.MUTE.darkened(0.15), 700))
		var tell := func() -> void: line.text = ("%s %s" % [Recipes.of(id).say, st]).strip_edges() if know else teacher(id)
		b.focus_entered.connect(tell); b.mouse_entered.connect(tell); if id == on or first == null: first = b
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); v.add_child(h); if leaves > 1: h.add_child(ui.button("Turn the page  %d/%d" % [leaf + 1, leaves], open.bind(at, back, "", leaf + 1), false, 18))
	h.add_child(ui.button("Who likes what", people.bind(open.bind(at, back, on, leaf)), false, 18)); var z := ui.button("Close", back, true, 18); h.add_child(z); for c: Control in h.get_children(): c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ui._back = back; ui._focus(first if first else z)
static func _who() -> Player: return Desk.now.who if Desk.now else G.party.asked()
## Where a page that is still empty might get filled.
static func teacher(id: String) -> String:
	for n: String in Feast.TASTE: if Feast.TASTE[n].brings == id: return "%s knows how to make this. Ring for supper, and somebody brings a dish along." % n
	return "There are old cards in a kitchen drawer at home."
static func recipe(id: String, at: String, back: Callable) -> void:
	var ui := G.ui; var r := Recipes.of(id); var miss := Cook.missing(id); var v := ui._open("recipe", Control.PRESET_CENTER, Vector2.ZERO, 0); v.add_theme_constant_override("separation", 9); var two := HBoxContainer.new(); two.add_theme_constant_override("separation", 30); v.add_child(two)
	var a := VBoxContainer.new(); a.add_theme_constant_override("separation", 6); two.add_child(a); var b := VBoxContainer.new(); b.add_theme_constant_override("separation", 1); two.add_child(b)
	a.add_child(ui.label(r.name, 29, UI.ROSE, 700)); _text(a, r.say, 17, 380, UI.PINE); var pic := photo(id); if pic: a.add_child(pic)
	else: var f := Foods.served(id, 210); f.custom_minimum_size = Vector2(380, 210); a.add_child(f)
	_text(a, "For four: %s." % r.real, 15, 380, UI.MUTE.darkened(0.25)); if r.has("fish"): _text(a, "Done at %d degrees in the middle, when it comes apart in flakes." % (63 if id != "smoked" else 71) if id != "gravlax" else "Nobody cooks it, so it has been at 20 below for a day first.", 15, 380, UI.MUTE.darkened(0.25))
	var was: Dictionary = G.cook.book.get(id, {}); if not was.is_empty(): _text(a, "Cooked %s, the first time on day %d, by %s.%s" % [Days._times(was.n), was.day, _names(was.by), " For %s." % _names(was["for"]) if not (was["for"] as Array).is_empty() else ""], 15, 380, UI.INK)
	b.add_child(ui.label("You need", 19, UI.INK, 700)); var g := GridContainer.new(); g.columns = 4; g.add_theme_constant_override("h_separation", 6); g.add_theme_constant_override("v_separation", 3); b.add_child(g)
	for k: String in (["fish"] if r.has("fish") else []) + r.need: g.add_child(Foods.face(k, 30)); g.add_child(ui.label({"fish": {"any": "Any fish", "lean": "A lean fish", "fat": "An oily fish"}[r.get("fish", "any")]}.get(k, Foods.named(k)), 15, UI.PINE if not k in miss else UI.ROSE, 500))
	b.add_child(ui.label("How it goes", 19, UI.INK, 700)); var i := 1; for s: String in steps(id): b.add_child(ui.label("%d  %s" % [i, s], 15, UI.INK, 500)); i += 1
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10); v.add_child(h); var go: Button
	if miss.is_empty() and at != "" and at in r["at"]: go = ui.button("Let's cook", func() -> void: var p := _who(); G.main.resume(); G.cook.begin(p, at, id), true, 21); h.add_child(go)
	elif not miss.is_empty(): go = ui.button("On your list already" if G.cook.plan == id else "Write a shopping list", func() -> void: G.cook.plan = id; G.main.save_game(); recipe(id, at, back), G.cook.plan != id, 19); h.add_child(go); v.add_child(ui.label("The Full Basket on Lantern Lane has all of it, for %d pine cone%s." % [Grocer.cost(miss), "" if Grocer.cost(miss) == 1 else "s"], 15, UI.MUTE.darkened(0.2), 500))
	elif at == "": v.add_child(ui.label("You have everything. %s" % {"home": "The stove is at home.", "fire": "The fire is on the green.", "both": "At home on the stove, or over the campfire."}["both" if r["at"].size() > 1 else r["at"][0]], 15, UI.PINE, 500))
	var z := ui.button("Back", back, go == null, 19); h.add_child(z); for c: Control in h.get_children(): c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ui._back = back; ui._focus(go if go else z)
static func _names(l: Array) -> String: return "nobody yet" if l.is_empty() else (str(l[0]) if l.size() == 1 else ", ".join(l.slice(0, 5).slice(0, -1)) + " and " + str(l[mini(l.size(), 5) - 1])).replace("You", "you")
## If somebody took a picture on a day you made it, it is pasted in.
static func photo(id: String) -> Control:
	var b: Dictionary = G.cook.book.get(id, {}); if b.is_empty() or int(b.get("pic", 0)) <= 0: return null
	for e: Dictionary in G.snap.album:
		if int(e.n) != int(b.pic): continue
		var f := Snap.file(e); if not FileAccess.file_exists(f): return null
		var im := Image.load_from_file(f); if im == null or im.is_empty(): return null
		var r := TextureRect.new(); r.texture = ImageTexture.create_from_image(im); r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; r.custom_minimum_size = Vector2(380, 210); return r
	return null
## Only what somebody has said.
static func people(back: Callable) -> void:
	var ui := G.ui; var v := ui._open("tastes", Control.PRESET_CENTER, Vector2.ZERO, 640); v.add_theme_constant_override("separation", 5); v.add_child(ui.label("Who likes what", 29, UI.ROSE, 700)); var h: Dictionary = G.feast.heard
	if h.is_empty(): _text(v, "Nobody has said anything yet. Ring for supper by the fire, and listen.", 17, 620)
	for n: String in h:
		var q: Dictionary = h[n]; var s := "loves %s. " % " and ".join((q.yes as Array).map(Recipes.said)) if not (q.yes as Array).is_empty() else ""
		if q.no: s += {"fish": "Eats no fish.", "beet": "Is not friends with beetroot.", "mushroom": "Won't touch mushrooms.", "mustard": "No mustard.", "leek": "No leeks. Green strings.", "onion": "No onions."}.get(Feast.TASTE[n]["not"], "")
		_text(v, "%s:  %s" % [n, Friends._cap(s)], 16, 620)
	var z := ui.button("Back", back, true); v.add_child(z); ui._back = back; ui._focus(z)
## By the fire: for whom?
static func supper() -> void:
	var ui := G.ui; var p := _who(); var v := ui._open("supper", Control.PRESET_CENTER, Vector2.ZERO, 560); var l: Array = G.cook.dishes; var kinds := {}; for d: Dictionary in l: kinds[d.id] = true
	v.add_child(ui.label("Ring for the big supper" if kinds.size() > 4 else "Ring for supper", 30, UI.ROSE, 700)); ui._back = G.main.resume
	if l.is_empty(): _text(v, "There is nothing to put on the table yet. Cook something at home or over the fire, one dish or five, and then ring.", 17, 540); var b := ui.button("The cook book", open.bind("fire"), true); v.add_child(b); v.add_child(ui.button("Not now", G.main.resume)); ui._focus(b); return
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 8); v.add_child(h); for d: Dictionary in l.slice(0, 6): h.add_child(Foods.served(d.id, 84))
	_text(v, "There is %s. It is enough for everybody: it always is." + (" Five dishes! They will talk about this." if kinds.size() > 4 else "") % " and ".join(l.slice(0, 5).map(func(d: Dictionary) -> String: return Recipes.said(d.id))), 17, 540)
	var b1 := ui.button("For the whole village", func() -> void: G.main.resume(); G.feast.ring(p, true), true); v.add_child(b1); v.add_child(ui.button("Only for our friends", func() -> void: G.main.resume(); G.feast.ring(p, false))); v.add_child(ui.button("Not now", G.main.resume)); ui._focus(b1)
