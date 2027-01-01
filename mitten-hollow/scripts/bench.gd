class_name Bench
extends CanvasLayer
## "Measure this PC", at the end of the picture settings. The camera visits the same few places at every picture setting and counts how long
## each picture takes. It ends in a short text file about the PC (no names, nothing is sent anywhere) and an offer: the setting that suits.
## The game waits meanwhile and is exactly as it was afterwards, also when you stop halfway.

const FILE := "user://speed.txt"; const NAMES := ["Light", "High", "Ultra", "Extreme"]
#             what it is called | where to look from, where to look at (heights above the snow)
const PLACES := [["on the green", Vector3(6.0, 2.0, 12.0), Vector3(-0.5, 1.2, 0.0)], ["on Lantern Lane", Vector3(20.0, 2.0, 37.0), Vector3(36.0, 1.3, 35.8)],
	["by the pond", Vector3(-23.0, 1.7, 5.5), Vector3(-38.0, 0.3, 0.5)], ["in a snowball fight", Vector3(World.ARENA.x - 12.5, 2.1, World.ARENA.y + 2.5), Vector3(World.ARENA.x + 4.0, 0.9, World.ARENA.y - 0.5)],
	["on Grandfather Hill", Vector3.ZERO, Vector3.ZERO]]      # half way down the long slope: see _view
const SETTLE := 1.0; const LOOK := 2.5     # seconds: getting used to it, and measuring
const SLOW := 100.0                        # milliseconds: with one view as slow as this there is no point in trying more

static var on := false; static var me: Bench
var ports: Array[Viewport] = []; var eyes: Array[Camera3D] = []; var rows: Array[Dictionary] = []; var notes: Array[String] = []
var speed := 1.0; var patience := SLOW     # for checks: shorter looks, and no giving up
var _back: Callable; var _stop := false; var _stays: Array[Node] = []; var _crowd: Node3D; var _was := {}; var _t := 0.0; var _at := 0; var _tell: Label; var _n := 0; var _away := false

# ---------------------------------------------------------------- the pages
static func open(back: Callable) -> void:
	var v := G.ui._open("measure", Control.PRESET_CENTER, Vector2.ZERO, 560); v.add_child(G.ui.label("Measure this PC", 30, UI.INK, 700))
	_say(v, "The camera takes a walk round the hollow, not quite two minutes, and times every picture. Your game waits for you meanwhile.")
	_say(v, "At the end there is a short text file about this PC and its graphics card. Your name is not in it, and nothing is sent anywhere.")
	var go := G.ui.button("Off we go", func() -> void: start(back), true); v.add_child(go)
	if FileAccess.file_exists(FILE): v.add_child(G.ui.button("Show the last file", show_file))
	v.add_child(G.ui.button("Back", back)); G.ui._back = back; G.ui._focus(go)
static func _say(v: Control, t: String) -> void: var l := G.ui.label(t, 18, UI.INK, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 500; v.add_child(l)
static func show_file() -> void: if not G.main.headless: OS.shell_show_in_file_manager(ProjectSettings.globalize_path(FILE))

static func start(back: Callable) -> Bench:
	if on: return me
	me = Bench.new(); me._back = back; G.main.add_child(me); me._run(); return me
func stop() -> void: _stop = true

func _wait_page() -> void:
	var v := G.ui._open("measuring", Control.PRESET_CENTER, Vector2(0, 270), 420); _tell = G.ui.label("", 18, UI.INK, 600); _tell.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(_tell)
	var b := G.ui.button("Stop", stop, false, 18); v.add_child(b); G.ui._back = stop; G.ui._focus(b)

func _done_page(best: int, best4: int) -> void:
	var v := G.ui._open("measured", Control.PRESET_CENTER, Vector2.ZERO, 560); v.add_child(G.ui.label("Measured", 30, UI.INK, 700)); var now: int = clampi(int(G.cfg.quality), 0, 3)
	_say(v, "Picture on %s suits this PC." % NAMES[best] if fits(best, 1) else "This PC finds the hollow hard work. Light suits it best, with \"Keep it smooth\" on.")
	if best4 != best: _say(v, "With four of you, %s would be better." % NAMES[best4])
	if best == now: _say(v, "That is what you have. Lovely.")
	var use: Button = null; if best != now: use = G.ui.button("Use %s" % NAMES[best], func() -> void: G.cfg.quality = best; G.main.save_cfg(); G.main.apply_cfg(); _back.call(), true); v.add_child(use)
	v.add_child(G.ui.button("Show the file", show_file)); var b := G.ui.button("Leave it on %s" % NAMES[now] if best != now else "Back", _back, best == now); v.add_child(b); G.ui._back = _back; G.ui._focus(use if use else b)
	if not G.main.using_pad and not G.main.bot: show_file()

# ---------------------------------------------------------------- the walk
func _run() -> void:
	_begin(); _wait_page(); var all := PLACES.size() + 2; var done := false; await get_tree().process_frame
	for q in NAMES.size():
		if _stop: break
		G.pace.only = q; var worst := 0.0
		for i in all:
			_at = i; _n += 1; _tell.text = "%s, %s\n%d of %d" % [NAMES[q], PLACES[i][0] if i < PLACES.size() else ["two views", "four views"][i - PLACES.size()], _n, all * NAMES.size()]
			_views([1, 1, 1, 1, 1, 2, 4][i]); G.pace.apply(); var r := await _look(); if _stop or r.is_empty(): break
			r.level = q; r.place = i; rows.append(r); if i < PLACES.size(): worst = maxf(worst, r.middle)
			if i == PLACES.size() - 1 and worst > patience: notes.append("%s took %.0f ms with one view, so nothing heavier was tried." % [NAMES[q], worst]); break
		if q == NAMES.size() - 1 or worst > patience: done = not _stop; break
	var best := choose(1); var best4 := mini(choose(4), best); if done: _write(best, best4)
	_end(); if done: _done_page(best, best4)
	elif G.ui._menu_name == "measuring": _back.call()
	queue_free()

func _begin() -> void:
	var c := G.cam; _was = {"cam": c, "at": c.global_transform, "fov": c.fov, "env": c.environment, "far": c.far, "lake": c.get_cull_mask_value(10), "sky": c.get_cull_mask_value(15), "k": G.pace.k, "relief": G.pace.relief, "compiled": _compiled()}
	on = true; layer = 1; process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = 64      # after everybody else who moves the camera, before the mirror
	Engine.max_fps = 1000; if not G.main.headless: DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	G.pace.k = 1.0; G.pace.relief = 0
	# eight children who only stand there: dressed like your friends, but nobody you know
	_crowd = Node3D.new(); G.world.add_child(_crowd)
	for i in 8: var b: Node3D = G.main.npcs[i % 5].body.duplicate(); _crowd.add_child(b); var side := -1.0 if i < 4 else 1.0; b.position = G.world.at(World.ARENA.x + side * (3.0 + i % 4 * 1.6), World.ARENA.y - 4.0 + i % 4 * 2.6); b.rotation.y = -side * PI / 2 + 0.3 * sin(i * 2.0)
func _end() -> void:
	_views(1); on = false; me = null; _crowd.queue_free(); G.pace.only = -1; G.pace.k = _was.k; G.pace.relief = _was.relief
	var c: Camera3D = _was.cam; if is_instance_valid(c) and c.is_inside_tree(): c.global_transform = _was.at; c.fov = _was.fov; c.environment = _was.env; c.far = _was.far; c.set_cull_mask_value(10, _was.lake); c.set_cull_mask_value(15, _was.sky)
	G.world.lend(-1.0); Awake.apply(); G.pace.apply()
func _exit_tree() -> void: if on: on = false; me = null; G.pace.only = -1

func _views(n: int) -> void:
	var want := n if n > 1 else 0; if ports.size() == want: return
	for q in _stays: q.queue_free()
	for q in ports: q.queue_free()
	_stays.clear(); ports.clear(); eyes.clear(); G.rays.twins.resize(G.split.eyes.size() if G.rays.fancy else 0); get_tree().root.disable_3d = want > 0
	if want == 0: return
	var size := get_tree().root.size.max(Vector2i(64, 64)); var tiles := Split.tiles(n, false, size); var k := get_viewport().get_visible_rect().size / Vector2(size)
	for i in n: var q := Split.view(self, _was.cam, i); q.port.size = tiles[i].size; q.port.render_target_update_mode = SubViewport.UPDATE_ALWAYS; q.shot.position = Vector2(tiles[i].position) * k; q.shot.size = Vector2(tiles[i].size) * k; ports.append(q.port); eyes.append(q.eye); _stays.append(q.shot)

func _process(dt: float) -> void:
	if not on: return
	_t += dt; G.world.lend(0.12); if not G.main.front(): _away = true      # the same morning light for everyone
	G.cam.global_transform = _view(_at % PLACES.size() if ports.is_empty() else 0); G.cam.fov = 58.0; var high := _at == 4 and Peak.nx > 0; G.cam.environment = G.world.peak.env if high else null; G.cam.far = 1500.0 if high else 420.0; G.cam.set_cull_mask_value(10, not high); G.cam.set_cull_mask_value(15, high)
	for i in eyes.size(): eyes[i].global_transform = _view(i); eyes[i].fov = Split.fov_for(58.0, float((ports[i] as SubViewport).size.x) / (ports[i] as SubViewport).size.y)
	if _at == 3 or _at > 4: var lv := G.ink.level(); Rays.put("g_ink", Vector4(Ink.EVERYDAY[lv], Ink.FIGHT[lv], int(_t / Ink.FRAME) % 64, 0)); Rays.put("g_inkring", Vector4(World.ARENA.x, World.ARENA.y, 200.0, 0))
func _view(i: int) -> Transform3D:
	var e: Vector3 = PLACES[i][1]; var a: Vector3 = PLACES[i][2]; if i == 4: e = Vector3(Peak.mid(330.0), 2.4, -380.0); a = Vector3(Peak.mid(285.0), 0.8, -335.0)
	e.y += G.world.ground(e.x, e.z); a.y += G.world.ground(a.x, a.z)
	return Transform3D(Basis(Vector3.UP, 0.10 * sin(_t * 0.9)) * Basis.looking_at(a - e), e)      # looking round a little, so there is something to blur

static func _compiled() -> int: return int(Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_MESH) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SURFACE) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_DRAW) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SPECIALIZATION))
static func _mid(a: PackedFloat32Array, q := 0.5) -> float: var b := a.duplicate(); b.sort(); return 0.0 if b.is_empty() else b[clampi(int(b.size() * q), 0, b.size() - 1)]
func _look() -> Dictionary:
	var t0 := Time.get_ticks_usec(); var n := 0; var secs := func() -> float: return (Time.get_ticks_usec() - t0) / 1000000.0
	while secs.call() < SETTLE * speed or n < 3: await get_tree().process_frame; n += 1; if _stop: return {}
	var gaps := PackedFloat32Array(); var card := PackedFloat32Array(); var hand := PackedFloat32Array(); t0 = Time.get_ticks_usec(); var last := t0
	while secs.call() < LOOK * speed or gaps.size() < 4:
		await get_tree().process_frame; if _stop: return {}
		var now := Time.get_ticks_usec(); gaps.append((now - last) / 1000.0); last = now; card.append(G.pace.busy()); var c := 0.0; for v in G.pace.ports(): c += RenderingServer.viewport_get_measured_render_time_cpu(v.get_viewport_rid())
		hand.append(c)
	var vp: Viewport = ports[0] if not ports.is_empty() else get_tree().root; var size := Vector2(ports[0].size if not ports.is_empty() else get_tree().root.size) * vp.scaling_3d_scale
	return {"views": maxi(1, ports.size()), "middle": _mid(gaps), "p99": _mid(gaps, 0.99), "worst": _mid(gaps, 1.0), "card": _mid(card), "hand": _mid(hand), "pictures": gaps.size(), "draws": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), "tris": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), "size": size, "memory": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0}

# ---------------------------------------------------------------- what it means
func fits(level: int, views: int) -> bool:
	var r := rows.filter(func(q: Dictionary) -> bool: return q.level == level and q.views == views); return not r.is_empty() and r.all(func(q: Dictionary) -> bool: return q.middle <= Pace.aim(G.pace.screen(), G.pace.limit))
## The best-looking setting that keeps up with the screen wherever the camera went; Light if none does.
func choose(views: int) -> int:
	for q in range(NAMES.size() - 1, 0, -1): if fits(q, views): return q
	return 0

func _write(best: int, best4: int) -> void:
	var o: Array[String] = ["Mitten Hollow %s, measured on this PC" % ProjectSettings.get_setting("application/config/version"), ""]; var m := OS.get_memory_info(); var drv := OS.get_video_adapter_driver_info() if not G.main.headless else PackedStringArray()
	var kind: String = ["other", "built into the processor", "card of its own", "virtual", "none, the processor draws"][clampi(RenderingServer.get_video_adapter_type(), 0, 4)]
	o.append("Graphics:   %s %s (%s)" % [RenderingServer.get_video_adapter_vendor(), RenderingServer.get_video_adapter_name(), kind])
	o.append("Driver:     %s, %s %s" % [" ".join(drv) if not drv.is_empty() else "unknown", RenderingServer.get_current_rendering_driver_name(), RenderingServer.get_video_adapter_api_version()])
	o.append("Renderer:   %s%s" % [RenderingServer.get_current_rendering_method(), "" if G.rays.fancy else " (the simple one: no traced light)"])
	o.append("Processor:  %s, %d threads" % [OS.get_processor_name(), OS.get_processor_count()]); o.append("Memory:     %.0f GB" % (int(m.get("physical", 0)) / 1073741824.0)); o.append("System:     %s %s" % [OS.get_distribution_name(), OS.get_version()])
	var hz := DisplayServer.screen_get_refresh_rate(DisplayServer.window_get_current_screen())
	o.append("Screen:     %d x %d at %s, %s of %d x %d" % [DisplayServer.screen_get_size().x, DisplayServer.screen_get_size().y, "%.0f Hz" % hz if hz > 20.0 else "a rate it does not tell", "full screen" if G.cfg.fullscreen else "window", get_tree().root.size.x, get_tree().root.size.y])
	o.append("Settings:   Picture %s, keep it smooth %s, vsync %s, frame limit %s, ink %d, blur %d, words %d" % [NAMES[clampi(int(G.cfg.quality), 0, 3)], "on" if G.cfg.smooth else "off", "on" if G.cfg.vsync else "off", "none" if int(G.cfg.limit) == 0 else str(Awake.most()), int(G.cfg.ink), int(G.cfg.blur), int(G.cfg.words)])
	o.append_array(["", "Milliseconds a picture, without waiting for the screen. A 60 Hz screen wants one every 16.7.", "\"card\" is the graphics card's share, \"hand-over\" what the processor needs to tell it what to draw.", "",
		"%-8s %-20s %5s %8s %8s %8s %8s %9s %8s %7s %10s %11s %6s" % ["Picture", "Where", "views", "middle", "1 in 100", "worst", "card", "hand-over", "pictures", "draws", "triangles", "drawn at", "MB"]])
	for r in rows: o.append("%-8s %-20s %5d %8.1f %8.1f %8.1f %8.1f %9.1f %8d %7d %10d %11s %6.0f" % [NAMES[r.level], PLACES[r.place][0] if r.place < PLACES.size() else "everywhere", r.views, r.middle, r.p99, r.worst, r.card, r.hand, r.pictures, r.draws, r.tris, "%dx%d" % [r.size.x, r.size.y], r.memory])
	o.append_array(["", "Shaders and pipelines made ready while measuring: %d" % (_compiled() - int(_was.compiled)), "Suits this PC: %s%s" % [NAMES[best], "" if best4 == best else ", with four of you %s" % NAMES[best4]]]); o.append_array(notes)
	if _away: o.append("Another window was in front for a while, so better measure once more.")
	var f := FileAccess.open(FILE, FileAccess.WRITE); if f: f.store_string("\r\n".join(o) + "\r\n"); f.close()
