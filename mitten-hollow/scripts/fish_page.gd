class_name FishPage
extends RefCounted
## The fish book: everybody you have met in the water, each drawn once, in pencil, in ink or in watercolour. It belongs to the whole sofa, like the photo album.

static func _pic(id: String, art: int, k: float) -> TextureRect:
	var t := TextureRect.new(); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_SCALE; t.custom_minimum_size = Vector2(FishBuild.W, FishBuild.H) * k; t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if k == roundf(k) else CanvasItem.TEXTURE_FILTER_LINEAR; t.mouse_filter = Control.MOUSE_FILTER_IGNORE; FishBuild.picture(id, art, t); return t
static func who(by: String, same := "You") -> String: return same if by == "You" else by

## What lies along the bottom edge while you hold somebody up.
static func card(id: String, cm: float, art: int, new: bool, big: bool, small: bool) -> Control:
	var ui := G.ui; var q := Fish.of(id); var p := ui.panel(Color("fdf1dd"), 18, 8 if small else 10); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 10 if small else 18); p.add_child(h); h.add_child(_pic(id, art, 1.0 if not small else 0.75))
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 0 if small else 2); v.alignment = BoxContainer.ALIGNMENT_CENTER; h.add_child(v); var top := HBoxContainer.new(); top.add_theme_constant_override("separation", 10); v.add_child(top); top.add_child(ui.label(q.name, 20 if small else 27, UI.ROSE, 700))
	for s: Array in [["new!", new, UI.PINE], ["invented", q.get("made", false), UI.SKY.darkened(0.1)]]: if s[1]: var l := ui.label(s[0], 13 if small else 15, Color.WHITE, 600); l.add_theme_stylebox_override("normal", UI.sb(s[2], 9, 4, 0)); l.size_flags_vertical = Control.SIZE_SHRINK_CENTER; top.add_child(l)
	var size := Fish.long(cm) + (". The biggest so far!" if big else "") + ("" if art == 0 or small else ".  Drawn %s." % Fish.ART[art] if not big else ""); v.add_child(ui.label(size, 14 if small else 17, UI.INK, 600)); var wide := 250 if small else 400
	var t := ui.label(q.say, 13 if small else 16, UI.INK, 500); t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; t.custom_minimum_size.x = wide; v.add_child(t); return p

# ---------------------------------------------------------------- the book
static func open(back: Callable, water := "", at := "") -> void:
	var ui := G.ui; var all: Array = G.fish.waters(); if not water in all: water = all[0]
	var l := Fish.living(water); var met := l.filter(func(k: String) -> bool: return G.fish.seen.has(k)).size(); var v := ui._open("fishbook", Control.PRESET_CENTER, Vector2.ZERO, 900); v.add_theme_constant_override("separation", 8)
	var h := HBoxContainer.new(); v.add_child(h); var a := ui.label("The fish book", 28, UI.ROSE, 700); a.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(a); var b := ui.label("%d of %d have met you" % [met, l.size()] if met < l.size() else "Everybody here knows you", 17, UI.PINE if met == l.size() else UI.MUTE.darkened(0.2), 500); b.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(b)
	if all.size() > 1:
		var tabs := HBoxContainer.new(); tabs.add_theme_constant_override("separation", 8); v.add_child(tabs); for w: String in all: var t := ui.button(Fish.WATER[w], open.bind(back, w), w == water, 17); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; tabs.add_child(t)
		Edge.mark(tabs, all.find(water))
	var g := GridContainer.new(); g.columns = 5; g.add_theme_constant_override("h_separation", 8); g.add_theme_constant_override("v_separation", 8); v.add_child(g); var first: Button
	for k: String in l:
		var q: Dictionary = G.fish.seen.get(k, {}); var c := ui.button("", one.bind(k, open.bind(back, water, k))); c.custom_minimum_size = Vector2(176, 134); g.add_child(c); if first == null or k == at: first = c
		var t := _pic(k, int(q.get("art", 0)) if not q.is_empty() else -1, 1.0); t.position = Vector2(12, 9); t.size = Vector2(152, 87); t.custom_minimum_size = Vector2.ZERO; t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR; c.add_child(t)
		var n := ui.label(Fish.KINDS[k].name if not q.is_empty() else "...", 15, UI.INK if not q.is_empty() else UI.MUTE, 600); n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; n.set_anchors_preset(Control.PRESET_BOTTOM_WIDE); n.grow_vertical = Control.GROW_DIRECTION_BEGIN; n.offset_bottom = -8; n.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.add_child(n)
	var z := ui.button("Close", back, true); v.add_child(z); ui._back = back; ui._focus(first if at != "" else z)
## One of them, as large as the page. Whoever has not been met yet is only a shape, and where somebody saw it.
static func one(id: String, back: Callable) -> void:
	var ui := G.ui; var q: Dictionary = G.fish.seen.get(id, {}); var k := Fish.of(id); var v := ui._open("fishone", Control.PRESET_CENTER, Vector2.ZERO, 560); v.add_theme_constant_override("separation", 7); var t := _pic(id, int(q.get("art", 0)) if not q.is_empty() else -1, 3.0); t.size_flags_horizontal = Control.SIZE_SHRINK_CENTER; v.add_child(t)
	var say := func(s: String, sz: int, c: Color, w := 500) -> void: var l: Label = ui.label(s, sz, c, w); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 540; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	if q.is_empty(): say.call("Somebody you haven't met", 24, UI.INK, 700); say.call(Fish.trace(id, _bands(id)), 18, UI.INK); say.call("It will be there again. They all come back.", 15, UI.MUTE.darkened(0.2))
	else:
		say.call(k.name, 28, UI.ROSE, 700); say.call(k.say, 18, UI.INK); if k.get("made", false): say.call("Invented. You won't find it in any other book.", 15, UI.SKY.darkened(0.15))
		var n := int(q.n); var biggest: String = "%s, held up by %s" % [Fish.long(q.cm), who(q.cm_by, "you")]; say.call("%s saw it first, on day %d. %s" % [who(q.by), int(q.day), "The biggest was %s." % biggest if n > 1 else "It was %s long." % Fish.long(q.cm)], 16, UI.MUTE.darkened(0.3))
		say.call("Met %s. Drawn %s.%s" % ["once" if n == 1 else ("twice" if n == 2 else "%d times" % n), Fish.ART[int(q.art)], "" if int(q.art) == 2 else " Let go when it leaps, and the drawing gets prettier."], 15, UI.MUTE.darkened(0.2))
	var b := ui.button("Back", back, true); v.add_child(b); ui._back = back; ui._focus(b)
## The words for how deep, in the water where this one lives.
static func _bands(id: String) -> Array:
	for s: Dictionary in G.fish.spots: if (Fish.KINDS[id]["in"] as Array).any(func(w: String) -> bool: return w in s.live): return s.bands
	return Fishing.OUT
