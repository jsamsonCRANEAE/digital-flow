class_name Darkroom
extends Node
## Where a picture is made: a view of its own, as large as the picture, with the chosen lens in front and the chosen film behind. It sleeps until somebody
## presses the shutter, and then works for three frames: one to see, one to know what moves, and one that counts.

const WIDE := 1620               # dots across for 36 mm x 24 mm; a square has 1280 each way, which is about as many dots
static var wide := WIDE          # smaller on a PC that has little to spare, and for checks
var port: SubViewport; var eye: Camera3D; var lens: Lens; var glass: Glass; var busy := false; var _shots := 0

func setup() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; var main := G.main.get_viewport(); port = SubViewport.new(); port.handle_input_locally = false; port.gui_disable_input = true; port.positional_shadow_atlas_size = 0; port.render_target_update_mode = SubViewport.UPDATE_DISABLED; port.size = Vector2i(64, 64); port.world_3d = main.world_3d; port.use_debanding = false; add_child(port)
	eye = Camera3D.new(); eye.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF; eye.near = 0.05; eye.far = 1500.0; port.add_child(eye); eye.current = true
	if G.rays.fancy: lens = Lens.new(); glass = Glass.new(); var c := Compositor.new(); c.compositor_effects = [lens, glass]; eye.compositor = c
static func dots(c: Dictionary) -> Vector2i:
	var f: Vector2 = c.film; var w := wide if f.x / f.y > 1.2 else roundi(wide * 0.79); w -= w % 4; return Vector2i(w, roundi(w * f.y / f.x / 2.0) * 2)
## The same air, but light as it is: no curve, no glow, nothing made prettier. That is the film's business.
static func air(like: Environment) -> Environment: var e := like.duplicate() as Environment; e.tonemap_mode = Environment.TONE_MAPPER_LINEAR; e.tonemap_exposure = 1.0; e.adjustment_enabled = false; e.glow_enabled = false; return e

# ---------------------------------------------------------------- work for other hands
var _jobs := {}
## Something slow is done behind the scenes, and `then` gets what came of it. Every job is fetched again: one that nobody asks about keeps what it
## was given, which here is a whole picture. And if the game is closed in between, a picture that is being saved is saved first.
func aside(work: Callable, then := Callable()) -> void:
	var box: Array = [null]; var id := WorkerThreadPool.add_task(func() -> void: box[0] = work.call()); _jobs[id] = [box, then]; set_process(true)
## The same for what cannot wait its turn: a thread of its own. While models are being made, every spare core is busy for as long as it takes, and a
## job in the queue, urgent or not, comes after all of them. (Measured with nothing baked: 26 seconds.)
var _own: Array = []
func alone(work: Callable, then := Callable()) -> void:
	var t := Thread.new(); t.start(work); _own.append([t, then]); set_process(true)
func _process(_dt: float) -> void:
	for q: Array in _own.duplicate():
		if (q[0] as Thread).is_alive(): continue
		_own.erase(q); var r: Variant = (q[0] as Thread).wait_to_finish(); if (q[1] as Callable).is_valid(): (q[1] as Callable).call(r)
	for id: int in _jobs.keys():
		if not WorkerThreadPool.is_task_completed(id): continue
		WorkerThreadPool.wait_for_task_completion(id); var q: Array = _jobs[id]; _jobs.erase(id); if (q[1] as Callable).is_valid(): (q[1] as Callable).call(q[0][0])
	if _jobs.is_empty() and _own.is_empty(): set_process(false)
func _exit_tree() -> void: settle()
func settle() -> void:
	for id: int in _jobs.keys(): WorkerThreadPool.wait_for_task_completion(id)
	_jobs.clear(); for q: Array in _own: (q[0] as Thread).wait_to_finish()
	_own.clear()

## Press the shutter. Hands back the picture, or nothing if there is no graphics card to ask.
func expose(from: Camera3D, xf: Transform3D, cam: Dictionary, film: Dictionary, n: float, focus: float, secs: float, seat := 0) -> Image:
	if G.main.headless: await get_tree().process_frame; var d := dots(cam); return Image.create_empty(d.x / 4, d.y / 4, false, Image.FORMAT_RGB8)      # nobody is looking: a grey card, so that everything after it can be checked
	while busy: await get_tree().process_frame
	if not is_instance_valid(from): return null
	busy = true; _shots += 1; var sz := dots(cam); port.size = sz; port.msaa_3d = Viewport.MSAA_4X if G.cfg.quality > 0 else Viewport.MSAA_DISABLED
	eye.global_transform = xf; eye.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(Gear.fov(cam, focus)) * 0.5) * (Glass.room(cam) if glass and glass.works else 1.0))); eye.environment = air(from.environment if from.environment else G.world.wenv.environment); eye.far = from.far; eye.cull_mask = from.cull_mask & ~(15 << 10) | (1 << (10 + seat)) if seat >= 0 else from.cull_mask
	if glass:
		lens.like(G.rays.lens); lens.enabled = true; lens.shutter = clampf(60.0 * secs, 0.0, 6.0); lens.samples = 24.0; lens.line = 0.0; lens.left = Vector2.ZERO; if House.has(xf.origin.x, xf.origin.z): lens.mist = 0.0; lens.beams = 0.0; lens.haze *= 0.35
		glass.cam = cam; glass.film = film; glass.n = n; glass.focus = focus; glass.seed_ = _shots * 7919 % 65521; glass.ev = Darkroom.EV; glass.plain = false; glass.wait = 2
	port.render_target_update_mode = SubViewport.UPDATE_ALWAYS; var from_ := glass.runs if glass else 0; var i := 0
	while i < 3 or glass and glass.works and glass.runs < from_ + 3 and i < 30: # the card may be a few pictures behind
		i += 1; if lens: lens.pace = G.rays.lens.pace
		await RenderingServer.frame_post_draw
	port.render_target_update_mode = SubViewport.UPDATE_DISABLED; var im := await _fetch(sz); busy = false
	if G.cfg.quality < 2: port.size = Vector2i(64, 64)      # a small card wants its memory back
	if im and not (glass and glass.works): soft(im, film)
	return im
## The picture comes back from the card when the card is ready, and nobody waits for it: asking for it at once would hold up the whole sofa.
func _fetch(sz: Vector2i) -> Image:
	var rd := RenderingServer.get_rendering_device(); var tex := port.get_texture(); var got: Array = [null]
	if rd:
		var id := RenderingServer.texture_get_rd_texture(tex.get_rid()); if id.is_valid() and rd.texture_get_data_async(id, 0, func(d: PackedByteArray) -> void: got[0] = d) == OK:
			for k in 30: if got[0] == null: await RenderingServer.frame_post_draw
			var d: Variant = got[0]; if d is PackedByteArray and (d as PackedByteArray).size() == sz.x * sz.y * 4: return Image.create_from_data(sz.x, sz.y, false, Image.FORMAT_RGBA8, d)
	return tex.get_image()
const EV := -0.35                # the game's light, seen by a film: a sunny snowfield lands two and a half stops above a grey card, as it should
## Without compute shaders there is no lens and no grain, but black and white is still black and white.
static func soft(im: Image, film: Dictionary) -> void:
	im.convert(Image.FORMAT_RGB8); if film.kind == "bw": im.adjust_bcs(1.0, 1.05, 0.0)
	else: im.adjust_bcs(1.0, clampf(0.75 + 0.25 * float(film.steep), 0.9, 1.15), clampf(float(film.sat), 0.7, 1.4))
