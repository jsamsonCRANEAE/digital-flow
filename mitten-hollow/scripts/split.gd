class_name Split
extends CanvasLayer
## A view for everyone: two side by side (or stacked), or a window in quarters. Each view has its own eye, which copies its player's camera,
## its own lens (for motion blur and mist), and a Pane with that player's prompts. Playing alone, or on the title, none of this exists.

const GAP := 4                   # pixels of dark between two views
const PINES := [[0.08, 5], [0.17, 8], [0.27, 6], [0.72, 7], [0.82, 10], [0.93, 6]]
var on := false; var ports: Array[Viewport] = []; var eyes: Array[Camera3D] = []; var panes: Array[Pane] = []
var _shots: Array[TextureRect] = []; var _back: ColorRect; var spare: Control; var _size := Vector2i.ZERO; var _list := true

func _ready() -> void:
	layer = 1; process_priority = 65; process_mode = Node.PROCESS_MODE_ALWAYS      # after the cameras have moved
	_back = ColorRect.new(); _back.color = Color("1b1d38"); _back.set_anchors_preset(Control.PRESET_FULL_RECT); _back.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(_back)
	spare = Control.new(); spare.mouse_filter = Control.MOUSE_FILTER_IGNORE; spare.clip_contents = true; spare.draw.connect(_draw_spare); add_child(spare); visible = false

## Where the views go, in real pixels.
static func tiles(n: int, stacked: bool, size: Vector2i) -> Array[Rect2i]:
	var o: Array[Rect2i] = []; var w := (size.x - GAP) / 2; var h := (size.y - GAP) / 2; var x := size.x - w; var y := size.y - h
	if n < 2: o.append(Rect2i(Vector2i.ZERO, size))
	elif n == 2 and stacked: o.append(Rect2i(0, 0, size.x, h)); o.append(Rect2i(0, y, size.x, h))
	elif n == 2: o.append(Rect2i(0, 0, w, size.y)); o.append(Rect2i(x, 0, w, size.y))
	else: for q: Vector2i in [Vector2i(0, 0), Vector2i(x, 0), Vector2i(0, y), Vector2i(x, y)].slice(0, n): o.append(Rect2i(q, Vector2i(w, h)))
	return o
## A tall view opens its eye a little wider, a flat one narrows it, so that nobody sees much more than anybody else would.
static func fov_for(fov: float, aspect: float) -> float: return fov + 8.0 if aspect < 1.2 else (fov * 0.68 if aspect > 2.4 else fov)

func wanted() -> bool: return G.party.together() and G.main.state in ["play", "pause", "sleep"] and G.words.showing < 0 and not Bench.on

## One view: a picture of its own, an eye, a lens if there is one, and something to show it on.
static func view(host: Node, cam: Camera3D, seat: int) -> Dictionary:
	var main := G.main.get_viewport(); var v := SubViewport.new(); v.handle_input_locally = false; v.gui_disable_input = true; v.positional_shadow_atlas_size = 0; v.render_target_update_mode = SubViewport.UPDATE_DISABLED; v.size = Vector2i(64, 64); v.world_3d = main.world_3d
	v.mesh_lod_threshold = main.mesh_lod_threshold; v.use_debanding = main.use_debanding; v.use_occlusion_culling = main.use_occlusion_culling; host.add_child(v)
	var e := Camera3D.new(); e.near = cam.near; e.far = cam.far; e.cull_mask = (0xFFFFF & ~(15 << 10)) | (1 << (10 + seat)); v.add_child(e); e.current = true
	if G.rays.fancy: var l := Lens.new(); l.like(G.rays.lens); G.rays.twins.append(l); var c := Compositor.new(); c.compositor_effects = [l]; e.compositor = c
	var t := TextureRect.new(); t.texture = v.get_texture(); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_SCALE; t.mouse_filter = Control.MOUSE_FILTER_IGNORE; host.add_child(t); return {"port": v, "eye": e, "shot": t}

## Somebody came, went, or wants the views the other way. Whoever keeps their place keeps their view: a new one costs a moment.
func rebuild() -> void:
	var same := 0; if G.party.together(): while same < mini(panes.size(), G.players.size()) and panes[same].who == G.players[same]: same += 1
	for l: Array in [ports, _shots, panes]: for q: Node in l.slice(same): q.queue_free()
	for l: Array in [ports, eyes, _shots, panes, G.rays.twins]: l.resize(mini(same, l.size()))
	_size = Vector2i.ZERO
	if G.party.together():
		for p: Player in G.players.slice(same):
			var q := view(self, p.cam, p.seat); ports.append(q.port); eyes.append(q.eye); _shots.append(q.shot)
			var n := Pane.new(); G.ui.panes.add_child(n); n.setup(p); panes.append(n)
		renamed()
	_switch(wanted())
func renamed() -> void: for n in panes: n.name_tag()

func _switch(to: bool) -> void:
	if to and not on: _list = G.ui.list_open; G.ui.list_open = G.players.size() == 3; G.ui.refresh_list()
	elif on and not to: G.ui.list_open = _list; G.ui.refresh_list()
	elif to: G.ui.list_open = G.players.size() == 3; G.ui.refresh_list()
	on = to; visible = to; var root := get_tree().root; root.disable_3d = to; root.audio_listener_enable_3d = not to; G.ui.panes.visible = to
	for v: SubViewport in ports: v.render_target_update_mode = SubViewport.UPDATE_ALWAYS if to else SubViewport.UPDATE_DISABLED; v.audio_listener_enable_3d = to      # everyone hears what is near them
	_size = Vector2i.ZERO; G.pace.apply(); if to: _follow()

func _lay() -> void:
	var r := tiles(ports.size(), G.cfg.stacked, _size); var k := get_viewport().get_visible_rect().size / Vector2(_size)
	for i in ports.size(): (ports[i] as SubViewport).size = r[i].size; _shots[i].position = Vector2(r[i].position) * k; _shots[i].size = Vector2(r[i].size) * k; panes[i].position = _shots[i].position; panes[i].size = _shots[i].size
	spare.visible = ports.size() == 3
	if spare.visible: var q := tiles(4, false, _size)[3]; spare.position = Vector2(q.position) * k; spare.size = Vector2(q.size) * k; spare.queue_redraw()
func _follow() -> void:
	var now := get_tree().root.size.max(Vector2i(64, 64)); if now != _size: _size = now; _lay()
	for i in eyes.size():
		var c := G.players[i].cam; if not c.is_inside_tree(): continue
		eyes[i].global_transform = c.global_transform; eyes[i].fov = fov_for(c.fov, float(ports[i].size.x) / ports[i].size.y)

func _process(_dt: float) -> void:
	var want := wanted(); if want != on: _switch(want)
	if on: _follow()

## With three of you one quarter is left over: a small picture of the hollow, with today's list pinned to it.
func _draw_spare() -> void:
	var s := spare.size; var u := 4.0; var r := RandomNumberGenerator.new(); r.seed = 12; spare.draw_rect(Rect2(Vector2.ZERO, s), Color("2c3260"))
	for i in 5: spare.draw_rect(Rect2(0, s.y * (0.35 + i * 0.13), s.x, s.y), Color("2c3260").lerp(Color("8a86b8"), (i + 1) / 7.0))
	for i in 46: spare.draw_rect(Rect2((Vector2(r.randf(), r.randf() * 0.8) * s).snapped(Vector2(u, u)), Vector2(u, u)), Color(1, 1, 1, r.randf_range(0.35, 0.9)))
	for q: Array in PINES: # paper pines on a paper hill
		var x := snappedf(s.x * float(q[0]), u); var h := int(q[1])
		for k in h: var w := (1 + k + k % 2) * u * 2.0; spare.draw_rect(Rect2(x - w / 2, s.y - (h - k) * u * 3.0 - 34, w, u * 3.0), Color("263a4a")); spare.draw_rect(Rect2(x - w / 2, s.y - (h - k) * u * 3.0 - 34, w * 0.6, u), Color("dfe6f5"))
	for x in int(s.x / u) + 1: var h := 34.0 + roundf(sin(x * 0.05) * 3.0) * u; spare.draw_rect(Rect2(x * u, s.y - h, u, h), Color("e4eaf5"))
