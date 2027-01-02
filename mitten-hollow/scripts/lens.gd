class_name Lens
extends CompositorEffect
## What the camera adds: sunbeams through the pines, haze round the lamps, low snow mist, dark little gaps, and real per-object motion blur.
## Runs as compute shaders on the graphics card, just before focus, glow and tone.

var shutter := 0.5               # how much of a 60th of a second the shutter stays open: 0 = no motion blur
var pace := 1.0                  # evens the blur out between slow and fast screens
var samples := 12.0
var beams := 1.0; var haze := 1.0; var steps := 10.0
var sun_dir := Vector3.UP; var sun_col := Color.WHITE; var lamp_count := 0; var lamp_peak := 0; var lean := 0.19      # from lamp_peak on they stand on the mountain
var mist := 0.0; var mist_col := Color.WHITE; var gaps := 0.0; var wind := 0.0; var time := 0.0; var line := 0.0; var left := Vector2.ZERO      # `left`: mist and gaps left of the line, while there is one
var vox_rid := RID(); var vox2_rid := RID(); var vox3_rid := RID(); var corner := Vector4(0, 0, 0, 1); var lamp_away := 0; var lamp_rid := RID(); var noise_rid := RID()
var works := false
var _rd: RenderingDevice; var _sh := {}; var _pipe := {}; var _near: RID; var _lin: RID; var _wrap: RID; var _ubo: RID; var _prev := Projection(); var _has_prev := false; var _last := 0
const CTX := &"mitten_lens"

func _init() -> void:
	effect_callback_type = EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
	needs_motion_vectors = true; access_resolved_color = true; access_resolved_depth = true
	RenderingServer.call_on_render_thread(_setup)

func _setup() -> void:
	_rd = RenderingServer.get_rendering_device()
	if _rd == null: return
	for n: String in ["shafts", "gaps", "tiles", "lens", "copy"]:
		var s := _rd.shader_create_from_spirv((load("res://shaders/%s.glsl" % n) as RDShaderFile).get_spirv())
		if not s.is_valid(): return
		_sh[n] = s; _pipe[n] = _rd.compute_pipeline_create(s)
	var a := RDSamplerState.new(); _near = _rd.sampler_create(a)
	var b := RDSamplerState.new(); b.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR; b.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR; b.repeat_u = RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE; b.repeat_v = b.repeat_u; _lin = _rd.sampler_create(b)
	var w := RDSamplerState.new(); w.mag_filter = b.mag_filter; w.min_filter = b.min_filter; w.repeat_u = RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT; w.repeat_v = w.repeat_u; _wrap = _rd.sampler_create(w)
	_ubo = _rd.uniform_buffer_create(320); works = true

## On a split screen every view has a lens of its own, since each remembers its own last picture. They all take their settings from the first.
func like(o: Lens) -> void:
	for k: String in ["shutter", "pace", "samples", "beams", "haze", "steps", "sun_dir", "sun_col", "lamp_count", "lamp_peak", "lean", "vox2_rid", "vox3_rid", "corner", "lamp_away", "mist", "mist_col", "gaps", "wind", "time", "line", "left", "vox_rid", "lamp_rid", "noise_rid", "enabled"]: set(k, o.get(k))

func _notification(w: int) -> void:
	if w == NOTIFICATION_PREDELETE and _rd:
		for s: RID in _sh.values(): _rd.free_rid(s)
		for r: RID in [_near, _lin, _wrap, _ubo]: if r.is_valid(): _rd.free_rid(r)

func _tex(b: int, t: RID, linear := false) -> RDUniform:
	var u := RDUniform.new(); u.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE; u.binding = b; u.add_id(_lin if linear else _near); u.add_id(t); return u
func _tile(b: int, t: RID) -> RDUniform:
	var u := RDUniform.new(); u.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE; u.binding = b; u.add_id(_wrap); u.add_id(t); return u
func _img(b: int, t: RID) -> RDUniform:
	var u := RDUniform.new(); u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE; u.binding = b; u.add_id(t); return u
func _buf(b: int) -> RDUniform:
	var u := RDUniform.new(); u.uniform_type = RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER; u.binding = b; u.add_id(_ubo); return u
func _run(n: String, set_: Array, sz: Vector2i) -> void:
	var us: Array[RDUniform] = []; us.assign(set_)
	var cl := _rd.compute_list_begin(); _rd.compute_list_bind_compute_pipeline(cl, _pipe[n]); _rd.compute_list_bind_uniform_set(cl, UniformSetCacheRD.get_cache(_sh[n], 0, us), 0)
	_rd.compute_list_dispatch(cl, (sz.x + 7) / 8, (sz.y + 7) / 8, 1); _rd.compute_list_end()
static func _mat(p: Projection) -> PackedFloat32Array:
	var o := PackedFloat32Array(); for i in 4: o.append_array([p[i].x, p[i].y, p[i].z, p[i].w])
	return o

func _render_callback(_type: int, data: RenderData) -> void:
	if not works: return
	var b := data.get_render_scene_buffers() as RenderSceneBuffersRD; var sd := data.get_render_scene_data() as RenderSceneDataRD
	if b == null or sd == null: return
	var sz := b.get_internal_size(); if sz.x < 16 or sz.y < 16: return
	var small := Vector2i((sz.x + 3) / 4, (sz.y + 3) / 4); var tiles := Vector2i((sz.x + 15) / 16, (sz.y + 15) / 16)
	var use := RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT; var fmt := RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
	if b.has_texture(CTX, &"tmp") and b.get_texture_format(CTX, &"tmp").width != sz.x: b.clear_context(CTX)
	if not b.has_texture(CTX, &"tmp"):
		b.create_texture(CTX, &"tmp", fmt, use, RenderingDevice.TEXTURE_SAMPLES_1, sz, 1, 1, true, false)
		b.create_texture(CTX, &"shaft", fmt, use, RenderingDevice.TEXTURE_SAMPLES_1, small, 1, 1, true, false)
		b.create_texture(CTX, &"veil", RenderingDevice.DATA_FORMAT_R16_SFLOAT, use, RenderingDevice.TEXTURE_SAMPLES_1, small, 1, 1, true, false)
		b.create_texture(CTX, &"gap", fmt, use, RenderingDevice.TEXTURE_SAMPLES_1, (sz + Vector2i.ONE) / 2, 1, 1, true, false)
		b.create_texture(CTX, &"tile", fmt, use, RenderingDevice.TEXTURE_SAMPLES_1, tiles, 1, 1, true, false)
	var cam := sd.get_cam_transform(); var proj := sd.get_cam_projection(); var vp := proj * Projection(cam.affine_inverse())
	# a cut (menu to game, teleport) is not motion: open the shutter again only on the next frame
	var f := Engine.get_frames_drawn(); var cut := not _has_prev or f - _last > 3; _last = f
	var sh := 0.0 if cut else minf(shutter * pace, 1.0)
	var d := _mat(proj.inverse()); d.append_array(_mat(Projection(cam))); d.append_array(_mat(_prev if _has_prev else vp))
	var c := sun_col.srgb_to_linear()
	var high := cam.origin.z < -62.0; var off := cam.origin.z > 1000.0      # the lamps of the other place are the last ones on the list
	d.append_array([sun_dir.x, sun_dir.y, sun_dir.z, lamp_away if off else lamp_peak if high else 0, c.r, c.g, c.b, lean, beams if vox_rid.is_valid() else 0.0, haze * 0.012, lamp_count if off else lamp_away if high else lamp_peak, steps, sh, samples, sz.x, sz.y,
		mist, left.x, gaps, left.y, line, time, wind, 0, mist_col.r, mist_col.g, mist_col.b, 1, corner.x, corner.y, corner.z, corner.w])
	_prev = vp; _has_prev = true
	var bytes := d.to_byte_array(); _rd.buffer_update(_ubo, 0, bytes.size(), bytes)
	var col := b.get_color_layer(0); var dep := b.get_depth_layer(0); var vel := b.get_velocity_layer(0)
	var tmp := b.get_texture(CTX, &"tmp"); var shaft := b.get_texture(CTX, &"shaft"); var tile := b.get_texture(CTX, &"tile"); var veil := b.get_texture(CTX, &"veil"); var gap := b.get_texture(CTX, &"gap")
	if not vel.is_valid() or not vox_rid.is_valid() or not vox2_rid.is_valid() or not vox3_rid.is_valid(): return
	if beams + haze + mist + left.x > 0.001: _run("shafts", [_tex(0, dep), _tex(1, vox_rid), _tex(2, lamp_rid), _img(3, shaft), _buf(4), _img(5, veil), _tile(6, noise_rid), _tex(7, vox2_rid), _tex(8, vox3_rid)], small)
	if gaps + left.y > 0.001: _run("gaps", [_tex(0, dep), _img(1, gap), _buf(2)], (sz + Vector2i.ONE) / 2)
	if sh > 0.001: _run("tiles", [_tex(0, vel), _tex(1, dep), _img(2, tile), _buf(3)], tiles)
	_run("lens", [_tex(0, col), _tex(1, dep), _tex(2, vel), _tex(3, tile), _tex(4, shaft, true), _img(5, tmp), _buf(6), _tex(7, veil, true), _tex(8, gap)], sz)
	_run("copy", [_tex(0, tmp), _img(1, col)], sz)
