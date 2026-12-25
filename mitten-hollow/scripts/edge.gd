class_name Edge
extends RefCounted
## Edges and marks that show on anything: on snow by day and by night, on paper, and to eyes that see no colour.

const GOLD := Color("ffd257"); const DARK := Color("282140")      # far enough apart for any colour in between
static var _frame: StyleBoxTexture; static var _tick: ImageTexture
## The frame round what is picked: a dark line outside, a golden one inside. One of the two stands out on any colour.
static func frame() -> StyleBoxTexture:
	if _frame: return _frame
	var u := UI.U; var k := 13; var cut := [3, 2, 1]; var im := Image.create(k * u, k * u, false, Image.FORMAT_RGBA8)
	var inside := func(x: int, y: int) -> bool: var ey := mini(y, k - 1 - y); return ey >= 0 and x >= 0 and x < k and mini(x, k - 1 - x) >= (cut[ey] if ey < cut.size() else 0)
	var rim := func(x: int, y: int) -> bool: return inside.call(x, y) and not (inside.call(x - 1, y) and inside.call(x + 1, y) and inside.call(x, y - 1) and inside.call(x, y + 1))
	for y in k: for x in k:
		if not inside.call(x, y): continue
		if rim.call(x, y): im.fill_rect(Rect2i(x * u, y * u, u, u), DARK)
		elif [[-1, 0], [1, 0], [0, -1], [0, 1]].any(func(q: Array) -> bool: return rim.call(x + q[0], y + q[1])): im.fill_rect(Rect2i(x * u, y * u, u, u), GOLD)
	_frame = StyleBoxTexture.new(); _frame.texture = ImageTexture.create_from_image(im); _frame.set_texture_margin_all(6 * u); _frame.set_expand_margin_all(u); _frame.draw_center = false; return _frame

## A tick in front of the one that is chosen. The others keep the same room, so nothing jumps.
static func tick() -> ImageTexture:
	if _tick: return _tick
	var im := Image.create(18, 16, false, Image.FORMAT_RGBA8); for q: Vector2i in [Vector2i(0, 6), Vector2i(3, 9), Vector2i(6, 12), Vector2i(9, 9), Vector2i(12, 6), Vector2i(15, 3)]: im.fill_rect(Rect2i(q.x, q.y - 3, 3, 7), Color.WHITE)
	_tick = ImageTexture.create_from_image(im); return _tick
static func mark(row: Node, chosen: int) -> void:
	for i in row.get_child_count(): var b := row.get_child(i) as Button; if b: b.icon = tick() if i == chosen else null; b.add_theme_constant_override("h_separation", 8); _ink(b, b.get_theme_color("font_color"))

## One snowball in the corner, with a dark line all round. An empty place is dark with a pale spot.
static func ball(ci: CanvasItem, c: Vector2, u: float, there: bool) -> void:
	for q: Vector2 in [Vector2(-3, 0), Vector2(3, 0), Vector2(0, -3), Vector2(0, 3)] if there else []: UI.disc(ci, c + q, 4, u, UI.INK)
	if not there: UI.disc(ci, c, 4, u, Color(UI.INK, 0.62)); UI.disc(ci, c, 1, u, Color(1, 1, 1, 0.6))

const SCARF := ["Cream", "Red", "Sage", "Blue", "Honey", "Plum", "White", "Navy", "Lime", "Lagoon", "Coral", "Berry"]
static func colour(what: String, i: int) -> String: return G.NAMES[i] if what == "coat" else SCARF[i]
## A colour in the wardrobe: its name shows above the row while you look at it, and the one you wear has a tick.
static func swatch(b: Button, head: Label, title: String, what: String, i: int) -> void:
	var tell := func(k: int) -> void: head.text = "%s: %s" % [title, colour(what, k)]
	b.accessibility_name = colour(what, i); b.focus_entered.connect(tell.bind(i)); b.mouse_entered.connect(tell.bind(i)); b.mouse_exited.connect(func() -> void: tell.call(G.cfg[what]))
	if G.cfg[what] != i: return
	b.icon = tick(); b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER; var c: Color = (G.COATS if what == "coat" else G.SCARVES)[i]
	_ink(b, UI.INK if c.get_luminance() > 0.5 else Color.WHITE)
static func _ink(b: Button, c: Color) -> void: for w: String in ["icon_normal_color", "icon_hover_color", "icon_focus_color", "icon_pressed_color", "icon_hover_pressed_color"]: b.add_theme_color_override(w, c)
