class_name Desk
extends Control
## Your own pages in your own part of the screen, while the others play on. It has a small screen of its own, so it has its own buttons, and its own
## place where you are. Only what decides something for everybody (bed, the bell, settings, going home) still stops the game: Main.for_all().

static var now: Desk             # whose page is being built or pressed at this very moment. The menus in ui.gd then mean this one
static var open_ := {}           # player -> desk
var who: Player; var menu: Control; var page := ""; var back := Callable()
var _port: SubViewport; var _shot: TextureRect; var _dim: ColorRect; var _way := Vector2i.ZERO; var _again := 0.0; var _k := 1.0
var mine: Control                # the button you are on. The engine knows only one such button in a whole window, so each desk remembers its own and draws the frame itself
var _edge: Control

static func of(p: Player) -> Desk: return open_.get(p) if p else null
static func can(p: Player) -> bool: return p != null and p in G.players and G.party.together() and G.main.state == "play" and G.split.on
## Open one for p and let `show` fill it. False: they are alone, and the whole game may wait.
static func lay(p: Player, show_: Callable) -> bool:
	if not can(p): return false
	var d := of(p); if d == null: d = Desk.new(); open_[p] = d; d._setup(p); G.ui.desks.add_child(d); G.party.claim_for(p); p.let_go(); p.charge = -1.0; p.pack_t = -1.0; G.pad.hush()
	d.run(show_); d._place(); return true
static func clear() -> void: for p: Variant in open_.keys(): (open_[p] as Desk).shut()
## Somebody goes in: so does what they were reading.
static func forget(p: Player) -> void: var d := of(p); if d: open_.erase(p); d.queue_free()

func _setup(p: Player) -> void:
	who = p; process_mode = Node.PROCESS_MODE_ALWAYS; mouse_filter = Control.MOUSE_FILTER_IGNORE; clip_contents = true
	_dim = ColorRect.new(); _dim.color = Color(UI.INK, 0.42); _dim.set_anchors_preset(Control.PRESET_FULL_RECT); _dim.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(_dim)
	_port = SubViewport.new(); _port.transparent_bg = true; _port.disable_3d = true; _port.handle_input_locally = true; _port.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST; _port.size_2d_override_stretch = true; _port.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(_port)
	menu = Control.new(); menu.set_anchors_preset(Control.PRESET_FULL_RECT); menu.mouse_filter = Control.MOUSE_FILTER_IGNORE; _port.add_child(menu)
	_edge = Control.new(); _edge.mouse_filter = Control.MOUSE_FILTER_IGNORE; _edge.set_anchors_preset(Control.PRESET_FULL_RECT); _port.add_child(_edge); _edge.draw.connect(func() -> void: if held(): _edge.draw_style_box(Edge.frame(), mine.get_global_rect()))
	_shot = TextureRect.new(); _shot.texture = _port.get_texture(); _shot.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; _shot.stretch_mode = TextureRect.STRETCH_SCALE; _shot.set_anchors_preset(Control.PRESET_FULL_RECT); _shot.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(_shot)
	if p.dev == Player.KEYS and not G.main.bot: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
## Do something as this player, at this desk.
func run(what: Callable) -> void: var was := now; now = self; G.turn(who, what); now = was
func shut() -> void:
	if open_.get(who) != self: return
	open_.erase(who); queue_free(); if not is_instance_valid(who) or not who in G.players: return
	G.party.claim_for(who); who.let_go(); who.cool = 0.25; who._still = true; if who.dev == Player.KEYS and not G.main.bot and G.main.state == "play": Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
func go_back() -> void:
	if page == "pause" or not back.is_valid(): shut()
	else: back.call()

# ---------------------------------------------------------------- where it lies
func _process(dt: float) -> void:
	if not is_instance_valid(who) or who.seat >= G.split.panes.size(): return
	visible = G.main.state == "play"; if visible: _place(); _edge.queue_redraw()
	if _way != Vector2i.ZERO: _again -= dt; if _again <= 0.0: _again = 0.13; _step()
## As large as it can be, and never larger than it was meant.
func _place() -> void:
	if who.seat >= G.split.panes.size(): return
	var n: Pane = G.split.panes[who.seat]; position = n.position; size = n.size; if size.x < 8.0 or menu.get_child_count() == 0: return
	var p: Control = null; for c: Control in menu.get_children(): if not c.is_queued_for_deletion(): p = c
	if p == null: return
	var m := p.get_combined_minimum_size() + Vector2(14, 20); _k = minf(1.0, minf(size.x / m.x, size.y / m.y)); var px: Vector2i = (G.split.ports[who.seat] as SubViewport).size
	if _port.size != px: _port.size = px
	var o := Vector2i((size / _k).ceil()); if _port.size_2d_override != o: _port.size_2d_override = o

# ---------------------------------------------------------------- whose buttons
## Is this for somebody's own page? Then nobody else hears of it.
static func take(e: InputEvent) -> bool:
	if open_.is_empty() or G.main.state != "play": return false
	var pad := e is InputEventJoypadButton or e is InputEventJoypadMotion; var d := of(G.party.who(e.device if pad else Player.KEYS)); if d == null: return false
	if e is InputEventKey and (e.keycode in [KEY_F3, KEY_F11] or e.keycode == KEY_ENTER and e.alt_pressed): return false
	d._hear(e); return true
func _hear(e: InputEvent) -> void:
	if e is InputEventJoypadMotion: _stick(e); return
	if e is InputEventJoypadButton:
		var nin := who.brand == Pad.NINTENDO; var yes := JOY_BUTTON_B if nin else JOY_BUTTON_A; var no := JOY_BUTTON_A if nin else JOY_BUTTON_B
		if e.button_index == no: if e.pressed: run(go_back); return
		if e.button_index == no: return
		if e.button_index == yes: e = e.duplicate(); e.button_index = JOY_BUTTON_B if G.pad.brand == Pad.NINTENDO else JOY_BUTTON_A      # the one the menus listen to
	if e.is_action_pressed("menu") and not e.is_echo(): run(shut if page == "pause" or e is InputEventJoypadButton else go_back); return
	if e is InputEventMouse: e = e.xformed_by(Transform2D(0.0, Vector2.ONE / _k, 0.0, Vector2.ZERO) * get_global_transform_with_canvas().affine_inverse())
	run(_push.bind(e))
func held() -> bool: return is_instance_valid(mine) and mine.is_inside_tree() and mine.is_visible_in_tree() and menu.get_children().any(func(c: Node) -> bool: return not c.is_queued_for_deletion() and c.is_ancestor_of(mine))
func _push(e: InputEvent) -> void:
	if not e is InputEventMouse:
		if not held(): G.ui.focus_first()
		elif _port.gui_get_focus_owner() != mine: mine.grab_focus()
	var was := mine; _port.push_input(e, true); var f := _port.gui_get_focus_owner(); if f and mine == was: mine = f      # unless that button has opened a new page
## The stick is a D-pad with a slope: one push, one step, and on and on if you hold it. The menus' own way listens to everybody's stick at once.
func _stick(e: InputEventJoypadMotion) -> void:
	if e.axis > JOY_AXIS_LEFT_Y: return
	var i: int = e.axis; var v := e.axis_value; var was := _way[i]; var to := signi(int(signf(v))) if absf(v) > 0.6 else (was if absf(v) > 0.35 and signf(v) == was else 0); if to == was: return
	_way = Vector2i.ZERO; _way[i] = to; if to != 0: _again = 0.42; _step()
func _step() -> void:
	var b: int = [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT][int(_way.x > 0)] if _way.x != 0 else [JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN][int(_way.y > 0)]
	for down: bool in [true, false]: var e := InputEventJoypadButton.new(); e.device = maxi(who.dev, 0); e.button_index = b as JoyButton; e.pressed = down; run(_push.bind(e))
func focus() -> Control: return mine if held() else null
## This one, please: as soon as the page is laid out.
func pick(c: Control) -> void: mine = c; _touch.call_deferred(c)
func _touch(c: Variant) -> void: if is_instance_valid(c) and c == mine and held(): run(mine.grab_focus)

# ---------------------------------------------------------------- your own pause, and your own clothes
static func pause(note := "") -> void:
	var ui := G.ui; var p := now.who; var v := ui._open("pause", Control.PRESET_CENTER, Vector2.ZERO, 430); v.add_theme_constant_override("separation", 8)
	var t := ui.label("Catching your breath", 28, UI.INK, 700); t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(t); if note != "": var l := ui.label(note, 17, UI.INK, 500); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	var b := ui.button(SeasonSays.outside(), G.main.resume, true); v.add_child(b)
	_two(v, [["Clothes", clothes.bind(pause)], ["Your things", Shelf.things.bind(pause)], ["Diary", ui.show_diary.bind(pause)], ["Go in, %s" % p.kname, func() -> void: G.main.resume(); G.party.leave.call_deferred(p)]])
	var all := ui.label("For everybody. The game waits meanwhile:", 16, UI.MUTE.darkened(0.2), 600); all.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(all)
	var m := G.main; var q := [["Stop for everybody", m.for_all.bind(ui.show_pause)], ["Settings", m.for_all.bind(ui.show_settings.bind(ui.show_pause))], ["Controls", m.for_all.bind(ui.show_controls.bind(ui.show_pause))], ["Play together", m.for_all.bind(ui.show_together.bind(ui.show_pause))]]
	if G.fight.state != "off": q.append(["Leave the fight", G.party.pages.ask.bind("%s would like to leave the snowball fight.", func() -> void: G.fight.leave(); G.main.resume())]); q.append(["Who is playing", m.for_all.bind(G.party.pages.list.bind(ui.show_pause))])
	q.append(["Title screen", G.party.pages.ask.bind("%s would like to go back to the title page.", m.to_title)]); q.append(["Quit", G.party.pages.ask.bind("%s would like to stop for today. The day is saved.", m.quit)]); _two(v, q); ui._focus(b)
static func _two(v: VBoxContainer, q: Array) -> void:
	var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 8); g.add_theme_constant_override("v_separation", 8); v.add_child(g)
	for x: Array in q: var b := G.ui.button(x[0], x[1], false, 18); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; b.custom_minimum_size.x = 226; g.add_child(b)
## Coat, scarf, hat, hair and skin of whoever sits here, one step at a time.
static func clothes(back_: Callable, at := 0) -> void:
	var ui := G.ui; var p := now.who; var v := ui._open("clothes", Control.PRESET_CENTER, Vector2.ZERO, 430); v.add_theme_constant_override("separation", 8); v.add_child(ui.label("Bundle up", 28, UI.ROSE, 700)); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 18); v.add_child(h)
	var pic := Control.new(); pic.custom_minimum_size = Vector2(104, 160); pic.size_flags_vertical = Control.SIZE_SHRINK_CENTER; pic.draw.connect(func() -> void: ui.portrait(pic, p.outfit, Vector2(10, 26), 6.0)); h.add_child(pic); var g := VBoxContainer.new(); g.add_theme_constant_override("separation", 6); g.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(g)
	var o := Party.whole(p.outfit); var says := ["Coat: %s" % Edge.colour("coat", o[0]), "Scarf: %s" % Edge.colour("scarf", o[1]), "Hat: %s" % G.HATS[o[2]], "Hair: %d of %d" % [o[3] + 1, G.FACES.size()], "Skin: %d of %d" % [o[4] + 1, Kid.TONES.size()]]; var first: Button
	for i in 5: var b := ui.button(says[i], func() -> void: G.party.change(p, i, 1); clothes(back_, i), false, 18); b.alignment = HORIZONTAL_ALIGNMENT_LEFT; b.set_meta("wear", i); g.add_child(b); if i == at: first = b
	var z := ui.button("Looks warm", back_, true, 20); v.add_child(z); ui._back = back_; ui._focus(first)
