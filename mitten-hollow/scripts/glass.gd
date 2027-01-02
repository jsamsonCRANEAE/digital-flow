class_name Glass
extends CompositorEffect
## One lens with one film behind it, for the picture that is being taken. Runs after the mist and the sunbeams (Lens), on light as it is, not as the screen
## shows it. The numbers come from Gear; the sums that need every dot of the picture are in shaders/glass*.glsl and film.glsl.

var cam := {}; var film := {}; var n := 8.0; var focus := 3.0; var ev := 1.0; var seed_ := 1; var samples := 220.0; var works := false; var runs := 0
var across := 1.0                # how much of the width is the picture: in a finder there is more round it
var wait := 0                    # so many pictures go by untouched first
var plain := false               # only the lens: what you see through a finder that looks through it
var _rd: RenderingDevice; var _sh := {}; var _pipe := {}; var _near: RID; var _lin: RID; var _ubo: RID
const CTX := &"mitten_glass"; const WIDEST := 96.0

func _init() -> void:
	effect_callback_type = EFFECT_CALLBACK_TYPE_POST_TRANSPARENT; access_resolved_color = true; access_resolved_depth = true; RenderingServer.call_on_render_thread(_setup)
func _setup() -> void:
	_rd = RenderingServer.get_rendering_device(); if _rd == null: return
	for q: String in ["glass_blur", "glass_most", "glass", "glass_halo", "film", "copy"]:
		var s := _rd.shader_create_from_spirv((load("res://shaders/%s.glsl" % q) as RDShaderFile).get_spirv()); if not s.is_valid(): return
		_sh[q] = s; _pipe[q] = _rd.compute_pipeline_create(s)
	_near = _rd.sampler_create(RDSamplerState.new()); var b := RDSamplerState.new(); b.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR; b.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR; b.repeat_u = RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE; b.repeat_v = b.repeat_u; _lin = _rd.sampler_create(b)
	_ubo = _rd.uniform_buffer_create(64 + 11 * 16); works = true
func _notification(w: int) -> void:
	if w == NOTIFICATION_PREDELETE and _rd:
		for s: RID in _sh.values(): _rd.free_rid(s)
		for r: RID in [_near, _lin, _ubo]: if r.is_valid(): _rd.free_rid(r)

func _tex(b: int, t: RID, smooth := false) -> RDUniform:
	var u := RDUniform.new(); u.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE; u.binding = b; u.add_id(_lin if smooth else _near); u.add_id(t); return u
func _img(b: int, t: RID) -> RDUniform: var u := RDUniform.new(); u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE; u.binding = b; u.add_id(t); return u
func _buf(b: int) -> RDUniform: var u := RDUniform.new(); u.uniform_type = RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER; u.binding = b; u.add_id(_ubo); return u
func _run(q: String, set_: Array, sz: Vector2i, push := PackedFloat32Array()) -> void:
	var us: Array[RDUniform] = []; us.assign(set_); var cl := _rd.compute_list_begin(); _rd.compute_list_bind_compute_pipeline(cl, _pipe[q]); _rd.compute_list_bind_uniform_set(cl, UniformSetCacheRD.get_cache(_sh[q], 0, us), 0)
	if not push.is_empty(): var by := push.to_byte_array(); _rd.compute_list_set_push_constant(cl, by, by.size())
	_rd.compute_list_dispatch(cl, (sz.x + 7) / 8, (sz.y + 7) / 8, 1); _rd.compute_list_end()

## How much more than the picture has to be drawn, for a lens that bends lines like a barrel.
static func room(c: Dictionary) -> float: return 1.0 + maxf(0.0, -float(c.bend) / 100.0)
## Everything the shaders want to know, for a picture `sz` dots large. On its own, so that it can be checked without a graphics card.
func sums(sz: Vector2) -> PackedFloat32Array:
	var f: float = cam.mm / 1000.0; var per := sz.x * across / (cam.film as Vector2).x / (1.0 if plain else room(cam)); var half := (cam.film as Vector2).length() * 0.5; var s := maxf(focus, float(cam.near)); var w := Gear.open(cam, n); var k := sz.x / 1000.0
	var far := f * f / (n * (s - f)) * 1000.0 * per; var ch: Array = film.cast; var hue: Array = film.hue; var halo: Array = film.halo; var hc: Color = halo[1]; var paper: Color = film.paper.srgb_to_linear()
	var opt := 0.0 if plain else 1.0      # in a finder only the focus shows
	return PackedFloat32Array([s, far, WIDEST * sz.x / 1620.0, samples,   float(cam.blades), w, float(cam.rim), float(cam.soft) * k * lerpf(0.55, 1.0, w) * opt,   float(cam.bend) / 100.0 * opt, float(cam.fringe) * k * opt, pow(half / float(cam.mm), 2.0) * opt, float(cam.dark) * w * opt,
		pow(2.0, ev + float(film.ev)), film.steep, film.toe, film.top,   paper.r, paper.g, paper.b, film.lift,   ch[0], ch[1], ch[2], Gear.grain(cam, film, int(sz.x)),   ch[3], ch[4], ch[5], film.sat,
		hue[0], hue[1], hue[2], 1.0 if film.kind == "bw" else 0.0,   hc.r, hc.g, hc.b, float(halo[0]) * 0.55,   float(cam.glow) * lerpf(0.35, 1.0, w), float(seed_), float(halo[2]) * per / 4.0, 0.0,   0.0, 0.0, 0.0, 0.0])

func _render_callback(_type: int, data: RenderData) -> void:
	if not works or cam.is_empty() or film.is_empty(): return
	var b := data.get_render_scene_buffers() as RenderSceneBuffersRD; var sd := data.get_render_scene_data() as RenderSceneDataRD; if b == null or sd == null: return
	var sz := b.get_internal_size(); if sz.x < 16 or sz.y < 16: return
	if wait > 0: wait -= 1; runs += 1; return
	var small := (sz + Vector2i(3, 3)) / 4; var tiles := (sz + Vector2i(15, 15)) / 16; var use := RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT; var fmt := RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT; var one := RenderingDevice.DATA_FORMAT_R16_SFLOAT; var ms := RenderingDevice.TEXTURE_SAMPLES_1
	if b.has_texture(CTX, &"tmp") and b.get_texture_format(CTX, &"tmp").width != sz.x: b.clear_context(CTX)
	if not b.has_texture(CTX, &"tmp"): b.create_texture(CTX, &"tmp", fmt, use, ms, sz, 1, 1, true, false); b.create_texture(CTX, &"out", fmt, use, ms, sz, 1, 1, true, false); b.create_texture(CTX, &"blur", one, use, ms, sz, 1, 1, true, false); b.create_texture(CTX, &"most", one, use, ms, tiles, 1, 1, true, false); b.create_texture(CTX, &"ha", fmt, use, ms, small, 1, 1, true, false); b.create_texture(CTX, &"hb", fmt, use, ms, small, 1, 1, true, false)
	var d := Lens._mat(sd.get_cam_projection().inverse()); var v := sums(Vector2(sz)); d.append_array(v); var by := d.to_byte_array(); _rd.buffer_update(_ubo, 0, by.size(), by)
	var col := b.get_color_layer(0); var dep := b.get_depth_layer(0); var tmp := b.get_texture(CTX, &"tmp"); var out := b.get_texture(CTX, &"out"); var blur := b.get_texture(CTX, &"blur"); var most := b.get_texture(CTX, &"most"); var ha := b.get_texture(CTX, &"ha"); var hb := b.get_texture(CTX, &"hb")
	_run("glass_blur", [_tex(0, dep), _img(1, blur), _buf(2)], sz); _run("glass_most", [_tex(0, blur), _img(1, most), _buf(2)], tiles)
	_run("glass", [_tex(0, col, true), _tex(1, blur), _tex(2, most), _img(3, tmp), _buf(4)], sz)
	if plain: _run("copy", [_tex(0, tmp), _img(1, col)], sz); return
	var reach: float = maxf(2.0, v[38]); _run("glass_halo", [_tex(0, tmp, true), _img(1, ha)], small, PackedFloat32Array([1, 0, reach, v[12]])); _run("glass_halo", [_tex(0, ha, true), _img(1, hb)], small, PackedFloat32Array([0, 1, reach, 0]))
	_run("film", [_tex(0, tmp), _tex(1, hb, true), _img(2, out), _buf(3)], sz); _run("copy", [_tex(0, out), _img(1, col)], sz); runs += 1
