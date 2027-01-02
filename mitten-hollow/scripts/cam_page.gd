class_name CamPage
extends RefCounted
## The pages that belong to the cameras: what the film shop would like to see, what you have earned, and all your pictures.

## What is on record about each of them. Where it comes from: docs/cameras.md.
const FACTS := {
	"insta": "Film in a box: drop it in, close the lid, done. One single lens, fixed focus, and pictures about 26 mm square. Made for everybody who never wanted to hear the word aperture.",
	"leica": "Made from 1967 to 1975. 138 x 77 x 33.5 mm. Its window makes things 0.72 times as large as they are, with bright lines for 35, 50, 90 and 135 mm lenses. To focus, you lay two pictures over each other. Ten blades in the lens: lights stay almost round when you close it.",
	"canon": "In the shops from April 1976, for 81,000 yen with this lens. 141 x 87 x 48 mm, 590 g. A picture cut in two sits in the middle of the finder: when the halves meet, it is sharp. Without its battery the shutter stays shut. Opens to f/1.4, more than any other here.",
	"nikon": "Since 1959, and about 862,600 were built. Except in the very first ones, the curtain is titanium, and it runs from one second to 1/1000. The 105 mm lens draws faces as they look from a polite distance, and turns what is behind them to butter.",
	"hassel": "Pictures 6 x 6 cm, twelve to a roll: more than three times the area of the small ones, so you see hardly any grain. You look down onto a sheet of glass, and left and right are swapped. Five blades: close the lens a little, and lights have five corners.",
	"sx70": "Made from 1972 to 1981. It folds flat. Four pieces of glass, 116 mm, and it comes as close as 26 cm. The picture is pushed out at the front, and takes a few minutes to wake up in daylight.",
	"holga": "The first Holga came from Hong Kong in 1982, this one around 2003. Body and lens are plastic. Two settings for the weather, marked f/8 and f/11, and neither is true: they are closer to f/13 and f/20. Dark corners, soft edges, colours that come apart. Nobody minds."}

static func _text(v: Control, t: String, sz := 17, w := 560, c := UI.INK) -> Label: var l := G.ui.label(t, sz, c, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = w; v.add_child(l); return l
static func _box(v: Control, across := true, gap := 12) -> BoxContainer: var h: BoxContainer = HBoxContainer.new() if across else VBoxContainer.new(); h.add_theme_constant_override("separation", gap); v.add_child(h); return h
## A camera on a turntable, as large as you like. It stands far below the snow, where only this one eye looks.
static func table(id: String, sz: Vector2i) -> Control:
	var r := TextureRect.new(); r.custom_minimum_size = Vector2(sz); r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; var p := SubViewport.new(); p.size = sz * 2; p.transparent_bg = true; p.world_3d = G.main.get_viewport().world_3d; p.msaa_3d = Viewport.MSAA_4X; p.handle_input_locally = false; p.gui_disable_input = true; p.positional_shadow_atlas_size = 0; r.add_child(p); r.texture = p.get_texture()
	var at := Vector3(600, -300, 600); var hold := Node3D.new(); hold.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; p.add_child(hold); hold.position = at; var n := CamBuild.model(id, 0.0032); n.layers = 1 << 19; hold.add_child(n); var h: float = {"sx70": 0.11, "nikon": 0.085, "hassel": 0.095}.get(id, 0.07); n.position = Vector3(0, -h, 0.03)
	var e := Camera3D.new(); e.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; e.cull_mask = 1 << 19; e.near = 0.02; e.far = 6.0; e.fov = 26.0; e.compositor = Compositor.new(); var env := Environment.new(); env.background_mode = Environment.BG_COLOR; env.background_color = Color(0, 0, 0, 0); env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color("fff3e4"); env.ambient_light_energy = 1.15; env.tonemap_mode = Environment.TONE_MAPPER_LINEAR; e.environment = env; p.add_child(e)
	e.look_at_from_position(at + Vector3(0, 0.27, -0.95) * (Vector3(Gear.CAMERAS[id].size).length() * CamBuild.BIG * 0.00222 / 0.99), at); e.current = true; hold.rotation.y = 0.5;
	r.tree_entered.connect(func() -> void: var t2 := r.create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_loops(); t2.tween_property(hold, "rotation:y", 0.5 + TAU, 11.0).from(0.5)); return r

# ---------------------------------------------------------------- at the counter
## The first time somebody comes in, they go out with a camera.
static func first(back: Callable) -> void:
	var ui := G.ui; G.snap.cams["insta"] = true; for b: Dictionary in G.snap.bags: b.cam = "insta"
	G.house.wall.cameras(); G.days.note("There is a shop for pictures in the lane now. A magpie called Glint gave me a camera, just like that."); G.sfx.ui("win", -6.0); if G.main.keepers.has("film"): G.main.keepers.film.joy = 2.5
	var v := ui._open("camgift", Control.PRESET_CENTER, Vector2.ZERO, 620); v.add_child(ui.label("Silver & Light", 31, UI.ROSE, 700)); var h := _box(v); h.add_child(table("insta", Vector2i(230, 170))); var c := _box(h, false, 6)
	_text(c, "\"Oh, you have good eyes. I can tell. Here, take this one, I have two.\"", 18, 360); _text(c, "%s. One lens, one speed, and a roll of %s that never runs out." % [Gear.named(Gear.CAMERAS.insta), Gear.named(Gear.FILMS.gold)], 16, 360, UI.PINE)
	_text(v, "%s brings it to your eye, %s takes the picture. There are six more cameras, and each of them can be earned with pictures." % [Keys.of("photo", G.player), Keys.of("throw", G.player)], 16, 600); var b := ui.button("What kind of pictures?", errands.bind(back), true); v.add_child(b); v.add_child(ui.button("Look at the films", back)); ui._back = back; ui._focus(b); G.main.save_game()
static func counter(v: Control, back: Callable) -> void:
	var ready_ := Errands.LIST.keys().filter(func(c: String) -> bool: return G.snap.errands.ready_(c)).size(); var h := _box(v, true, 10)
	for q: Array in [["Something is waiting for you!" if ready_ > 0 else "Earn a camera", errands.bind(back)], ["Your cameras", cameras.bind(back, "")], ["Your pictures", album.bind(back, 0)]]: var b := G.ui.button(q[0], q[1], ready_ > 0 and q[0].begins_with("Some"), 18); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b)
static func errands(back: Callable, said := "") -> void:
	var ui := G.ui; var er := G.snap.errands; var v := ui._open("errands", Control.PRESET_CENTER, Vector2.ZERO, 860); v.add_theme_constant_override("separation", 7); v.add_child(ui.label("Pictures Glint would love to see", 28, UI.ROSE, 700)); _text(v, said if said != "" else "Any camera will do, and nobody is counting days. Bring the pictures, and the camera is yours.", 16, 840, UI.PINE if said != "" else UI.INK); var first_: Button
	for id: String in Errands.LIST:
		var q: Dictionary = Errands.LIST[id]; var mine: bool = G.snap.cams.has(id); var h := _box(v, true, 14); var c := _box(h, false, -3); c.custom_minimum_size.x = 590; c.add_child(ui.label("%s: %s" % [q.title, Gear.named(Gear.CAMERAS[id])], 18, UI.INK if not mine else UI.MUTE, 700)); var miss := er.left(id); _text(c, (q.ask if miss == "" else miss) if not mine else "Done.", 14, 590, UI.MUTE.darkened(0.25))
		var dots := Control.new(); dots.custom_minimum_size = Vector2(112, 30); dots.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(dots); var have := er.count(id) if not mine else int(q.need); dots.draw.connect(func() -> void: for i in int(q.need): UI.disc(dots, Vector2(14 + i * 22, 15), 2, 3.2, UI.PINE if i < have else Color(UI.INK, 0.18)))
		if er.ready_(id):
			var b := ui.button("Take it", claim.bind(id, back), true, 17); h.add_child(b); if first_ == null: first_ = b
		elif mine: var b2 := ui.button("Look", cameras.bind(errands.bind(back), id), false, 15); h.add_child(b2)
	var z := ui.button("Back", back, first_ == null); v.add_child(z); ui._back = back; ui._focus(first_ if first_ else z)
static func claim(id: String, back: Callable) -> void:
	if not G.snap.errands.ready_(id): errands(back); return      # somebody else at the counter was quicker, and it belongs to all of you
	G.snap.cams[id] = true; G.snap.bag(G.player).cam = id; G.house.wall.cameras(); G.goods.pay("errand"); G.sfx.ui("win", -3.0); G.days.note("Earned the %s at Silver & Light." % Gear.named(Gear.CAMERAS[id])); if G.main.keepers.has("film"): G.main.keepers.film.joy = 3.0
	G.main.save_game(); cameras(errands.bind(back), id, "It's yours. It has been waiting for somebody like you.")

# ---------------------------------------------------------------- what you have
static func cameras(back: Callable, id := "", said := "") -> void:
	var ui := G.ui; var p := G.player; var s := G.snap; if s.cams.is_empty(): back.call(); return
	if id == "" or not s.cams.has(id): id = s.cam_of(p)
	var c: Dictionary = Gear.CAMERAS[id]; var v := ui._open("cameras", Control.PRESET_CENTER, Vector2.ZERO, 900); v.add_child(ui.label(Gear.named(c), 30, UI.ROSE, 700)); if said != "": _text(v, said, 17, 860, UI.PINE)
	var h := _box(v, true, 18); h.add_child(table(id, Vector2i(360, 260))); var t := _box(h, false, 5); _text(t, FACTS[id], 15, 470); var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 18); g.add_theme_constant_override("v_separation", 0); t.add_child(g)
	var l := [["Lens", Gear.lens_of(c)]]; if c.glass[0] > 0: l.append(["Elements", ("%d" % c.glass[0] if c.glass[0] > 1 else "one") + (" in %d groups" % c.glass[1] if c.glass[1] > 1 else "")])
	if c.blades > 0: l.append(["Blades", str(c.blades)])
	l.append(["Closest", "%s m" % str(c.near) if not c.has("fixed") else "about %s m, and it does not focus" % str(c.near)]); l.append(["Picture", "%s x %s mm, %.0f degrees across" % [str((c.film as Vector2).x), str((c.film as Vector2).y), rad_to_deg(2.0 * atan((c.film as Vector2).x * 0.5 / c.mm))]]); l.append(["Made", c.made])
	for q: Array in l: g.add_child(ui.label(q[0], 14, UI.MUTE.darkened(0.2), 600)); g.add_child(ui.label(q[1], 14, UI.INK, 500))
	var row := _box(v, true, 8); var mine := Gear.ORDER.filter(func(k: String) -> bool: return s.cams.has(k)); for k: String in mine: if k != id and mine.size() > 1: row.add_child(ui.button(Gear.named(Gear.CAMERAS[k]), cameras.bind(back, k), false, 13))
	var in_hand := s.cam_of(p) == id; var b := ui.button("In your hands" if in_hand else "Take this one with you", func() -> void: s.bag(p).cam = id; G.main.save_game(); cameras(back, id), not in_hand); v.add_child(b); var z := ui.button("Back", back, in_hand); v.add_child(z); ui._back = back; ui._focus(z if in_hand else b)

# ---------------------------------------------------------------- your pictures
const PER := 8
static var _small := {}
static func thumb(e: Dictionary) -> Texture2D:
	if _small.has(e.n): return _small[e.n]
	var f := Snap.file(e); if not FileAccess.file_exists(f): return null
	var im := Image.load_from_file(f); if im == null: return null
	if _small.size() > 64: _small.clear()
	_small[e.n] = ImageTexture.create_from_image(im); return _small[e.n]
static func album(back: Callable, page := 0) -> void:
	var ui := G.ui; var l := G.snap.album.duplicate(); l.reverse(); var v := ui._open("album", Control.PRESET_CENTER, Vector2.ZERO, 900); v.add_child(ui.label("Your pictures", 30, UI.ROSE, 700)); var pages := maxi(1, ceili(l.size() / float(PER))); page = clampi(page, 0, pages - 1)
	if l.is_empty(): _text(v, "None yet. %s brings the camera to your eye." % Keys.of("photo", G.player), 18, 860)
	var g := GridContainer.new(); g.columns = 4; g.add_theme_constant_override("h_separation", 10); g.add_theme_constant_override("v_separation", 10); v.add_child(g); var first_: Button
	for e: Dictionary in l.slice(page * PER, page * PER + PER):
		var b := ui.button("", picture.bind(back, e, page)); b.custom_minimum_size = Vector2(214, 168); g.add_child(b); if first_ == null: first_ = b
		var t := TextureRect.new(); t.texture = thumb(e); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; t.mouse_filter = Control.MOUSE_FILTER_IGNORE; t.set_anchors_preset(Control.PRESET_FULL_RECT); for q: String in ["offset_left", "offset_top"]: t.set(q, 9)
		t.offset_right = -9; t.offset_bottom = -12; b.add_child(t); if int(e.n) in G.snap.wall: var n := ui.label("on the wall", 11, Color.WHITE, 600); n.position = Vector2(14, 10); n.add_theme_color_override("font_outline_color", UI.INK); n.add_theme_constant_override("outline_size", 5); b.add_child(n)
	if pages > 1: var h := _box(v, true, 10); for q: Array in [["Newer", page - 1], ["Older", page + 1]]: var b := ui.button(q[0], album.bind(back, q[1]), false, 17); b.disabled = q[1] < 0 or q[1] >= pages; h.add_child(b); if q[0] == "Newer": h.add_child(ui.label("%d of %d" % [page + 1, pages], 17, UI.INK, 600))
	var z := ui.button("Back", back, true); v.add_child(z); ui._back = back; ui._focus(first_ if first_ else z)
static func picture(back: Callable, e: Dictionary, page: int) -> void:
	var ui := G.ui; var s := G.snap; var again := album.bind(back, page); var v := ui._open("picture", Control.PRESET_CENTER, Vector2.ZERO, 760); var t := TextureRect.new(); t.texture = thumb(e); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; t.custom_minimum_size = Vector2(720, 400); v.add_child(t)
	var c: Dictionary = Gear.CAMERAS[e.cam]; v.add_child(ui.label(Snap.caption(e), 22, UI.INK, 700)); _text(v, "%s, %s. %s, %s. Day %d, taken by %s." % [Gear.named(c), Gear.named(Gear.FILMS[e.film]), Gear.stop(e.f), Gear.spoken(e.t), e.day, e.by], 15, 720, UI.MUTE.darkened(0.25))
	var i: int = s.wall.find(int(e.n)); var h := _box(v, true, 10); var b: Button
	if i >= 0: b = ui.button("Take it off the wall", func() -> void: unhang(e); picture(back, e, page), true, 18)
	else: b = ui.button("Hang it on the wall at home", func() -> void: hang(e); picture(back, e, page), true, 18)
	h.add_child(b); if e.has("file"): h.add_child(ui.button("Show the file", func() -> void: if not G.main.headless: OS.shell_show_in_file_manager(ProjectSettings.globalize_path((Snap.folder() if not e.get("home", false) else Snap.HOME).path_join(e.file))), false, 18))
	v.add_child(ui.button("Back", again)); ui._back = again; ui._focus(b)
static func unhang(e: Dictionary) -> void:
	var i := G.snap.wall.find(int(e.n)); if i >= 0: G.snap.wall[i] = 0; G.house.wall.hang(); G.main.save_game()
## In the first free frame; and if they are all full, where the oldest one hangs.
static func hang(e: Dictionary) -> void:
	var w := G.snap.wall; if w.is_empty(): w.resize(Gallery.PLACES.size()); w.fill(0)
	var i := w.find(0); if i < 0: i = w.find(w.min())
	w[i] = int(e.n); G.house.wall.put(i, e); G.sfx.ui("done", -6.0, 1.1); G.main.save_game()
