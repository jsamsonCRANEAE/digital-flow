class_name Said
extends RefCounted
## What your friends said last, to read again in your own time. Kept while the game is open; what matters goes on the Friends page.

const MOST := 40; const SHOWN := 7
static var lines: Array = []     # [who, what], the newest last
static func keep(n: String, t: String) -> void:
	lines.append([n, t]); if lines.size() > MOST: lines.pop_front()

static func page(back: Callable, from := -1) -> void:
	var ui := G.ui; var v := ui._open("said", Control.PRESET_CENTER, Vector2.ZERO, 620); v.add_child(ui.label("What they said", 32, UI.ROSE, 700)); if from < 0: from = maxi(0, lines.size() - SHOWN)
	var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 6); c.custom_minimum_size.y = 330; v.add_child(c); var was := ""
	for q: Array in lines.slice(from, from + SHOWN):
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 14); c.add_child(h); var n := G.friends.npc(q[0]); var a := ui.label(q[0] if q[0] != was else "", 17, (n.look.coat as Color).darkened(0.2) if n else UI.INK, 700); a.custom_minimum_size.x = 84; h.add_child(a); was = q[0]
		Stuff.plain = true; var l := ui.label(q[1], 18, UI.INK, 500); Stuff.plain = false; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 510; h.add_child(l)
	if lines.size() > SHOWN:
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 12); v.add_child(h)
		if from > 0: var b := ui.button("Before that", func() -> void: page(back, maxi(0, from - SHOWN))); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b)
		if from + SHOWN < lines.size(): var b := ui.button("After that", func() -> void: page(back, mini(lines.size() - SHOWN, from + SHOWN))); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b)
	var z := ui.button("Back", back, true); v.add_child(z); ui._back = back; ui._focus(z)
