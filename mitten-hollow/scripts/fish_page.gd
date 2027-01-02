class_name FishPage
extends RefCounted
## The fish book: everybody you have met in the water, each drawn once, in pencil, in ink or in watercolour. It belongs to the whole sofa, like the photo
## album. And the page for your own tackle: which way you like to fish, and what is on your line.

static func _pic(id: String, art: int, k: float) -> TextureRect:
	var t := TextureRect.new(); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_SCALE; t.custom_minimum_size = Vector2(FishBuild.W, FishBuild.H) * k; t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if k == roundf(k) else CanvasItem.TEXTURE_FILTER_LINEAR; t.mouse_filter = Control.MOUSE_FILTER_IGNORE; FishBuild.picture(id, art, t); return t
static func who(by: String, same := "You") -> String: return same if by == "You" else by

## What lies along the bottom edge while you hold somebody up: who it is, how long and how heavy, and whether it may come home with you.
static func card(a: Angler, small: bool) -> Control:
	var ui := G.ui; var q := Fish.of(a.kind); var p := ui.panel(Color("fdf1dd"), 18, 8 if small else 10); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10 if small else 18); p.add_child(h); h.add_child(_pic(a.kind, a.art, 1.0 if not small else 0.75))
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 0 if small else 2); v.alignment = BoxContainer.ALIGNMENT_CENTER; h.add_child(v); var top := HBoxContainer.new(); top.add_theme_constant_override("separation", 10); v.add_child(top); top.add_child(ui.label(q.name, 20 if small else 27, UI.ROSE, 700))
	for s: Array in [["new!", a.new, UI.PINE], ["invented", q.get("made", false), UI.SKY.darkened(0.1)]]: if s[1]: var l := ui.label(s[0], 13 if small else 15, Color.WHITE, 600); l.add_theme_stylebox_override("normal", UI.sb(s[2], 9, 4, 0)); l.size_flags_vertical = Control.SIZE_SHRINK_CENTER; top.add_child(l)
	v.add_child(ui.label("%s, %s%s" % [Fish.long(a.cm), Tackle.gram(a.grams / 1000.0), ".  The biggest so far!" if a.big else ""], 14 if small else 17, UI.INK, 600)); var wide := 250 if small else 400
	var say := func(t: String, c: Color) -> void: var l: Label = ui.label(t, 13 if small else 16, c, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = wide; v.add_child(l)
	var why := a.may_keep(); if a.new or why == "" or not small: say.call(q.say, UI.INK)
	if why != "" and not (a.new and small): say.call(why, UI.MUTE.darkened(0.25))
	return p

# ---------------------------------------------------------------- your tackle
static func tackle(back: Callable, at := "") -> void:
	var ui := G.ui; var p := G.player; var k := str(p.peg); var f := G.fish; var again := func(what: String) -> void: f.again(p); G.main.save_game(); tackle(back, what)
	var v := ui._open("tackle", Control.PRESET_CENTER, Vector2.ZERO, 760); v.add_theme_constant_override("separation", 8); v.add_child(ui.label("Your tackle", 30, UI.ROSE, 700)); var real: bool = not f.calm.get(k, false); var first: Button
	var text := func(t: String, sz := 15, c := UI.MUTE.darkened(0.25)) -> void: var l: Label = ui.label(t, sz, c, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 740; v.add_child(l)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 8); v.add_child(h)
	for q: Array in [["Real", false], ["Calm", true]]: var b := ui.button(q[0], func() -> void: f.calm[k] = q[1]; again.call(q[0]), real != q[1], 19); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b); if at == q[0]: first = b
	Edge.mark(h, 0 if real else 1)
	text.call("Everything as it is: the drag, the strike, a line that can break, and a fish with its own ideas. Otis helps." if real else "One button and one stick. The game looks after drag, strike and depth, the line holds, and the fish always comes.", 16, UI.INK)
	if real:
		var wet: bool = f.at(p) and not f.of[p].spot.down; var key := k + (" open" if wet else "")
		for id: String in Tackle.SETS.keys().filter(func(x: String) -> bool: return Tackle.SETS[x].has("open") == wet):
			var q: Dictionary = Tackle.SETS[id]; var ro: Dictionary = Tackle.RODS[q.rod]; var li: Dictionary = Tackle.LINES[q.line]; var mine: bool = Tackle.set_for(f.sets.get(key, ""), wet) == id; var b := ui.button(q.name, func() -> void: f.sets[key] = id; again.call(id), mine, 19); v.add_child(b); if at == id: first = b
			text.call("%s, %s, %s: it holds about %d kg at the knot. %s." % [Friends._cap(ro.name), "%d cm" % roundi(ro.long * 100.0) if ro.long < 1.0 else "%.1f m" % ro.long, li.name, roundi(Tackle.holds(q.line) / 9.8), Friends._cap(Tackle.BAITS[q.bait].name)] + "  " + q.say)
		var g := ui.button("The little gauge in the corner: %s" % ("on" if f.gauge.get(k, true) else "off"), func() -> void: f.gauge[k] = not f.gauge.get(k, true); G.main.save_game(); tackle(back, "gauge"), false, 17); v.add_child(g); if at == "gauge": first = g
	var two := HBoxContainer.new(); two.add_theme_constant_override("separation", 8); v.add_child(two); var bk := ui.button("The fish book", open.bind(tackle.bind(back, "book")), false, 19); bk.size_flags_horizontal = Control.SIZE_EXPAND_FILL; two.add_child(bk); if at == "book": first = bk
	var z := ui.button("Back to the water", back, true, 19); z.size_flags_horizontal = Control.SIZE_EXPAND_FILL; two.add_child(z); ui._back = back; ui._focus(first if first else z)

# ---------------------------------------------------------------- the book
static func open(back: Callable, water := "", at := "") -> void:
	var ui := G.ui; var all: Array = G.fish.waters(); if not water in all: water = all[0]
	var l := Fish.living(water); var met := l.filter(func(k: String) -> bool: return G.fish.seen.has(k)).size(); var v := ui._open("fishbook", Control.PRESET_CENTER, Vector2.ZERO, 900); v.add_theme_constant_override("separation", 7)
	var h := HBoxContainer.new(); v.add_child(h); var a := ui.label("The fish book", 28, UI.ROSE, 700); a.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(a); var b := ui.label("%d of %d have met you" % [met, l.size()] if met < l.size() else "Everybody here knows you", 17, UI.PINE if met == l.size() else UI.MUTE.darkened(0.2), 500); b.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(b)
	if all.size() > 1:
		var tabs := HBoxContainer.new(); tabs.add_theme_constant_override("separation", 8); v.add_child(tabs); for w: String in all: var t := ui.button(Fish.WATER[w], open.bind(back, w), w == water, 17); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; tabs.add_child(t)
		Edge.mark(tabs, all.find(water))
	var g := GridContainer.new(); g.columns = 5; g.add_theme_constant_override("h_separation", 8); g.add_theme_constant_override("v_separation", 7); v.add_child(g); var first: Button
	for k: String in l:
		var q: Dictionary = G.fish.seen.get(k, {}); var c := ui.button("", one.bind(k, open.bind(back, water, k))); c.custom_minimum_size = Vector2(176, 128); g.add_child(c); if first == null or k == at: first = c
		var t := _pic(k, int(q.get("art", 0)) if not q.is_empty() else -1, 1.0); t.custom_minimum_size = Vector2.ZERO; t.position = Vector2(14, 8); t.size = Vector2(148, 84); t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR; c.add_child(t)
		var n := ui.label(Fish.KINDS[k].name if not q.is_empty() else "...", 15, UI.INK if not q.is_empty() else UI.MUTE, 600); n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; n.set_anchors_preset(Control.PRESET_BOTTOM_WIDE); n.grow_vertical = Control.GROW_DIRECTION_BEGIN; n.offset_bottom = -7; n.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.add_child(n)
	if not G.fish.gone.is_empty(): var o: Dictionary = G.fish.gone[0]; v.add_child(ui.label("The one that got away: about %s, as far as %s could tell. Day %d, %s%s." % [Fish.long(o.cm), who(o.by, "you"), int(o.day), "the line broke" if o.get("how", "") == "line" else "the hook fell out", "" if int(o.get("secs", 0)) < 20 else " after %d seconds" % int(o.secs)], 15, UI.MUTE.darkened(0.25), 500))
	var z := ui.button("Close", back, true); v.add_child(z); ui._back = back; ui._focus(first if at != "" else z)
## One of them, as large as the page. Whoever has not been met yet is only a shape, and where somebody saw it.
static func one(id: String, back: Callable) -> void:
	var ui := G.ui; var q: Dictionary = G.fish.seen.get(id, {}); var k := Fish.of(id); var v := ui._open("fishone", Control.PRESET_CENTER, Vector2.ZERO, 560); v.add_theme_constant_override("separation", 7); var t := _pic(id, int(q.get("art", 0)) if not q.is_empty() else -1, 3.0); t.size_flags_horizontal = Control.SIZE_SHRINK_CENTER; v.add_child(t)
	var say := func(s: String, sz: int, c: Color, w := 500) -> void: var l: Label = ui.label(s, sz, c, w); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 540; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	if q.is_empty(): say.call("Somebody you haven't met", 24, UI.INK, 700); say.call(Fish.trace(id, _bands(id)), 18, UI.INK); say.call("It will be there again. They all come back." if not k.has("warm") else "Only when the pond is open.", 15, UI.MUTE.darkened(0.2))
	else:
		say.call(k.name, 28, UI.ROSE, 700); say.call(k.say, 18, UI.INK); if k.get("made", false): say.call("Invented. You won't find it in any other book.", 15, UI.SKY.darkened(0.15))
		if k.has("watch"): say.call("%s saw it first, on day %d. %s" % [who(q.by), int(q.day), k.watch], 16, UI.MUTE.darkened(0.3))
		else:
			var n := int(q.n); var biggest: String = "%s, held up by %s" % [Fish.long(q.cm), who(q.cm_by, "you")]; say.call("%s met it first, on day %d. %s" % [who(q.by), int(q.day), "The biggest was %s." % biggest if n > 1 else "It was %s long." % Fish.long(q.cm)], 16, UI.MUTE.darkened(0.3))
			say.call("Met %s. Drawn %s.%s" % ["once" if n == 1 else ("twice" if n == 2 else "%d times" % n), Fish.ART[int(q.art)], "" if int(q.art) == 2 else " A clean strike and a tight line, and the drawing gets prettier."], 15, UI.MUTE.darkened(0.2))
	var b := ui.button("Back", back, true); v.add_child(b); ui._back = back; ui._focus(b)
## The words for how deep, in the water where this one lives.
static func _bands(id: String) -> Array:
	for s: Dictionary in G.fish.spots: if (Fish.KINDS[id]["in"] as Array).any(func(w: String) -> bool: return w in s.live): return s.bands
	return Fishing.OUT
