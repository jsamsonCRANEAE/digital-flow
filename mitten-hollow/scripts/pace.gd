class_name Pace
extends Node
## Keeps the picture smooth on whatever graphics card it finds: measures each frame and, when it must,
## draws a little smaller or fires fewer rays. Turned off with "Keep it smooth" in the settings.

#              bounce rays, sun rays, bounce shadows | beam steps | blur samples | tallest picture drawn before upscaling
const LEVELS := [[Vector4(0, 0, 0, 0), 0, 8, 900], [Vector4(2, 1, 0, 0), 6, 10, 1080], [Vector4(4, 2, 1, 0), 10, 14, 1260], [Vector4(8, 4, 1, 0), 16, 20, 1600]]
const TARGET := 15.0             # milliseconds: comfortably 60 frames a second
var k := 1.0; var relief := 0; var _ema := -1.0; var _hold := 3.0; var _bad := 0.0
var level := 2; var shown := 2      # what was asked for, and what is being drawn right now

func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS

## Pure decision, so it can be tested without a graphics card. Returns true when something changed.
func decide(ms: float, dt: float) -> bool:
	_ema = ms if _ema < 0.0 else lerpf(_ema, minf(ms, _ema * 2.0 + 2.0), 1.0 - exp(-dt * 3.0)); _hold -= dt     # one long hitch must not count as a slow card
	if _hold > 0.0: return false
	if _ema > TARGET * 1.08:
		if k > 0.55: k = maxf(0.5, snappedf(k * clampf(sqrt(TARGET / _ema) * 0.98, 0.7, 0.94), 0.05)); _hold = 1.2; _bad = 0.0; _ema = -1.0; return true
		_bad += dt
		if _bad > 2.0 and relief < level: relief += 1; k = 0.8; _bad = 0.0; _hold = 2.0; _ema = -1.0; return true
	elif _ema < TARGET * 0.55 and k < 1.0: k = minf(1.0, snappedf(k + 0.1, 0.05)); _hold = 5.0; _ema = -1.0; return true
	else: _bad = 0.0
	return false

## Everything that is drawn in 3D: the window, and on a split screen the views in it.
func ports() -> Array[Viewport]:
	var o: Array[Viewport] = [get_viewport()]; if G.split and G.split.on: o.append_array(G.split.ports)
	return o

func apply() -> void:
	if G.main.headless: return
	level = clampi(G.cfg.quality, 0, 3)
	var q := maxi(0, level - relief); shown = q; var L: Array = LEVELS[q]; var h := float(maxi(DisplayServer.window_get_size().y, 1))
	for vp in ports():
		vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if G.rays.fancy else Viewport.SCALING_3D_MODE_BILINEAR
		vp.scaling_3d_scale = clampf(minf(1.0, L[3] / h) * k, 0.3, 1.0)
		vp.msaa_3d = Viewport.MSAA_4X if q > 0 else Viewport.MSAA_DISABLED      # never 2x: Vulkan only promises 1 and 4, and a card without 2 blurs the whole picture
	RenderingServer.directional_shadow_atlas_set_size([2048, 2048, 4096, 4096][q], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_HIGH][q])
	G.world.sun.light_angular_distance = 1.5 if q >= 2 and G.rays.fancy else 0.0     # friends' shadows spread with distance, like everything the rays shade
	G.rays.set_tier(L[0]); G.world.shadow_everything(G.rays.tier.y < 0.5)
	if G.rays.lens: var l := G.rays.lens; l.beams = 1.0 if L[1] > 0 else 0.0; l.steps = maxf(1.0, L[1]); l.samples = L[2]; l.shutter = [0.0, 0.5, 1.0][G.cfg.blur if not G.cfg.calm else 0]; l.enabled = q > 0 or l.shutter > 0.0
	G.words.apply()

## How long the graphics card worked on the last picture, all views together, in milliseconds.
func busy() -> float:
	var ms := 0.0
	for v in ports(): var id := v.get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(id, true); ms += RenderingServer.viewport_get_measured_render_time_gpu(id)
	return ms

func _process(dt: float) -> void:
	if G.main.headless or G.main.bot or not G.cfg.smooth or get_tree().paused: return
	var ms := busy(); if ms <= 0.01: ms = dt * 1000.0 * 0.9
	if decide(ms, minf(dt, 0.4)): apply(); G.cfg.tuned = Vector2(k, relief)     # saved with the settings, so next time starts smooth
