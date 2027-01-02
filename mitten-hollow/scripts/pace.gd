class_name Pace
extends Node
## Keeps the picture smooth on whatever graphics card it finds: measures each frame and, when it must,
## draws a little smaller or fires fewer rays. Turned off with "Keep it smooth" in the settings.

#              bounce rays, sun rays, bounce shadows | beam steps | blur samples | tallest 16:9 picture drawn before upscaling; other shapes get as many pixels
const LEVELS := [[Vector4(0, 0, 0, 0), 0, 8, 900], [Vector4(2, 1, 0, 0), 6, 10, 1080], [Vector4(4, 2, 1, 0), 10, 14, 1260], [Vector4(8, 4, 1, 0), 16, 20, 1600]]
const LEAST := 0.5               # the smallest share of that, each way
var target := 15.0               # milliseconds a picture may take; it comes from the screen, see aim()
var hz := 60.0: set = _screen    # how often the screen shows a new picture
var limit := 0                   # most pictures a second the player asked for, 0 = as many as they like
var k := 1.0; var relief := 0; var _ema := -1.0; var _hold := 3.0; var _bad := 0.0
var level := 2; var shown := 2      # what was asked for, and what is being drawn right now
var only := -1                   # "Measure this PC" asks for one level after the other, whatever the settings say
# giving rays back: what the last step down saved, how long it has been calm, and how long to wait before trying (longer every time it was too early)
var _share := 0.4; var _before := 0.0; var _calm := 0.0; var _wait := 8.0; var _since := INF; var _look := 0.0

func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS; add_child(Awake.new())
## How often the screen shows a new picture. Without waiting for the screen, sixty a second is the aim.
func screen() -> float: return DisplayServer.screen_get_refresh_rate(DisplayServer.window_get_current_screen()) if G.cfg.vsync and not G.main.headless else 60.0

## A picture has to be ready when the screen asks for one, or everybody waits for the next turn. So: every turn on a 60 or 75 Hz screen,
## every second turn at 120 or 144. Never fewer than about sixty a second, unless the player wants fewer.
static func aim(screen: float, most := 0) -> float:
	var rate := screen if screen > 20.0 else 60.0; rate /= maxf(1.0, floorf(rate / 57.0)); if most > 0: rate = minf(rate, most)
	return 900.0 / rate          # with a tenth to spare
func _screen(v: float) -> void: hz = v; target = aim(hz, limit)

## Pure decision, so it can be tested without a graphics card. Returns true when something changed.
func decide(ms: float, dt: float) -> bool:
	_ema = ms if _ema < 0.0 else lerpf(_ema, minf(ms, _ema * 2.0 + 2.0), 1.0 - exp(-dt * 3.0)); _hold -= dt; _since += dt     # one long hitch must not count as a slow card
	if _hold > 0.0: return false
	if _before > 0.0: _share = clampf(_ema / (k * k) / _before, 0.2, 0.8); _before = 0.0
	if _ema > target * 1.08:
		_calm = 0.0
		if k > LEAST + 0.05: k = maxf(LEAST, snappedf(k * clampf(sqrt(target / _ema) * 0.98, 0.7, 0.94), 0.05)); _hold = 1.2; _bad = 0.0; _ema = -1.0; return true
		_bad += dt * clampf(_ema / target, 1.0, 4.0)
		if _bad > 2.0 and relief < level:
			if _since < 60.0: _wait = minf(_wait * 2.0, 600.0)      # that was too early
			_before = _ema / (k * k); relief += 1; k = 0.8; _bad = 0.0; _hold = 1.5; _ema = -1.0; return true
		return false
	_bad = 0.0
	if k < 1.0:
		var more := minf(1.0, snappedf(k + 0.1, 0.05)); if _ema * pow(more / k, 2.0) < target * 0.85: k = more; _hold = 5.0; _ema = -1.0; return true
	elif relief > 0: # would the picture from before fit again? Not on a card that is simply slow: there it was much too much
		if _ema / _share * 0.64 < target * 0.8: _calm += dt
		else: _calm = 0.0
		if _calm > _wait: relief -= 1; k = 0.8; _calm = 0.0; _since = 0.0; _hold = 2.0; _ema = -1.0; return true
	return false

## Start from what the player asked for. Nothing this keeper does is ever written down as if they had chosen it (up to 3.6 it was).
func fresh() -> void: k = 1.0; relief = 0; _ema = -1.0; _hold = maxf(_hold, 1.0); _bad = 0.0; _calm = 0.0; _before = 0.0; G.cfg.erase("tuned")

## Everything that is drawn in 3D: the window, and on a split screen the views in it.
func ports() -> Array[Viewport]:
	var o: Array[Viewport] = [get_viewport()]; if G.split and G.split.on: o.append_array(G.split.ports)
	if Bench.on: o.append_array(Bench.me.ports)
	return o

## How much of the window's width and height is drawn before it is made larger: no more pixels than a 16:9 picture `tall` lines high.
static func size_of(window: Vector2, tall: float, much: float) -> float: return clampf(minf(1.0, tall * sqrt(16.0 / 9.0 / maxf(window.x * window.y, 1.0))) * much, 0.1, 1.0)

func apply() -> void:
	if G.main.headless: return
	level = clampi(G.cfg.quality if only < 0 else only, 0, 3)
	var q := maxi(0, level - relief); shown = q; var L: Array = LEVELS[q]; var share := size_of(DisplayServer.window_get_size(), L[3], k)
	for vp in ports():
		vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if G.rays.fancy else Viewport.SCALING_3D_MODE_BILINEAR
		vp.scaling_3d_scale = share
		vp.msaa_3d = Viewport.MSAA_4X if q > 0 else Viewport.MSAA_DISABLED      # never 2x: Vulkan only promises 1 and 4, and a card without 2 blurs the whole picture
	RenderingServer.directional_shadow_atlas_set_size([2048, 2048, 4096, 4096][q], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_HIGH][q])
	G.world.sun.light_angular_distance = 1.5 if q >= 2 and G.rays.fancy else 0.0     # friends' shadows spread with distance, like everything the rays shade
	G.rays.set_tier(L[0]); G.world.shadow_everything(G.rays.tier.y < 0.5)
	if G.rays.lens: var l := G.rays.lens; l.beams = 1.0 if L[1] > 0 else 0.0; l.steps = maxf(1.0, L[1]); l.samples = L[2]; l.shutter = [0.0, 0.5, 1.0][G.cfg.blur if not G.cfg.calm else 0]; l.enabled = q > 0 or l.shutter > 0.0
	Darkroom.wide = [960, 1280, 1620, 1620][level]; if G.dark and G.dark.glass: G.dark.glass.samples = [64.0, 96.0, 160.0, 220.0][q]
	G.words.apply()

## How long the graphics card worked on the last picture, all views together, in milliseconds.
func busy() -> float:
	var ms := 0.0
	var all := ports(); if G.mirror and G.mirror.live: all.append(G.mirror.port)
	for v in all: var id := v.get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(id, true); ms += RenderingServer.viewport_get_measured_render_time_gpu(id)
	return ms

func _process(dt: float) -> void:
	if G.main.headless or G.main.bot or only >= 0: return
	_look -= dt; if _look <= 0.0: _look = 2.0; hz = screen()      # the window may have moved to another screen
	if not G.cfg.smooth: return
	if get_tree().paused or not G.main.front(): _hold = maxf(_hold, 1.0); _ema = -1.0; return      # a menu, or another window in front: that says nothing about the card
	var ms := busy(); if ms <= 0.01: ms = dt * 1000.0 * 0.9
	if decide(ms, minf(dt, 0.4)): apply()
