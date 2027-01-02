class_name Rays
extends Node
## Feeds the ray tracer in shaders/rt.gdshaderinc: the voxel grid, its colours, the lamps, and where everyone is standing.

const GRID := Vector3i(512, 128, 512)
const ORIGIN := Vector3(-64, -4, -70)
const DAT := "res://baked/grid.dat"; const DAT2 := "res://baked/grid2.dat"; const PEAK := Vector3i(192, 64, 896)      # the second one is the mountain: see rt_trace2
var vox: ImageTexture3D; var vox2: ImageTexture3D; var pal: ImageTexture; var dyn: ImageTexture; var lampt: ImageTexture; var grid: ImageTexture
var _dyn_im: Image; var _lamp_im: Image; var ready_ok := false
var tier := Vector4(4, 2, 1, 0); var lens: Lens; var twins: Array[Lens] = []; var fancy := false       # fancy: running on Vulkan or Direct3D 12

static func _indoors(l: Lens, p: Player) -> void: if House.here(p) and G.main.state != "title": l.mist = 0.0; l.beams = 0.0; l.haze *= 0.35
static func put(n: String, v: Variant) -> void: RenderingServer.global_shader_parameter_set(n, v.get_rid() if v is Texture else v)

func setup() -> void:
	process_priority = 50; fancy = RenderingServer.get_rendering_device() != null and DisplayServer.get_name() != "headless"
	_dyn_im = Image.create(32, 2, false, Image.FORMAT_RGBAF); _lamp_im = Image.create(128, 2, false, Image.FORMAT_RGBAF)
	dyn = ImageTexture.create_from_image(_dyn_im); lampt = ImageTexture.create_from_image(_lamp_im)
	var pim := Image.create(256, 1, false, Image.FORMAT_RGBAF)
	var slices: Array[Image] = []; var size := GRID
	var f := FileAccess.open_compressed(DAT, FileAccess.READ, FileAccess.COMPRESSION_ZSTD) if FileAccess.file_exists(DAT) else null
	if f and DisplayServer.get_name() != "headless":
		for i in 256: pim.set_pixel(i, 0, Color(f.get_float(), f.get_float(), f.get_float(), f.get_float()))
		var plane := GRID.x * GRID.y * 2
		for z in GRID.z: slices.append(Image.create_from_data(GRID.x, GRID.y, false, Image.FORMAT_RG8, f.get_buffer(plane)))
		ready_ok = true
	else: # no grid: every ray simply finds the sky
		size = Vector3i(2, 2, 2); var im := Image.create(2, 2, false, Image.FORMAT_RG8); im.fill(Color(0, 1, 0)); slices = [im, im]
	if ready_ok: pane_id = _what(slices, House.O + HouseBuild.WINDOWS[0][0] - HouseBuild.WINDOWS[0][3] * 0.24); tv_id = _what(slices, House.O + Vector3(-3.33, 1.5, -2.5)); cab_cut = _what(slices, Carriage.O + Vector3(-7.0, 1.0, 0.0)) == 0; shop_cut = _what(slices, Grocery.O + Vector3(-1.5, 1.0, 2.6)) == 0
	pim = Season.rows(pim); _pim = pim; vox = ImageTexture3D.new(); vox.create(Image.FORMAT_RG8, size.x, size.y, size.z, false, slices)
	pal = ImageTexture.create_from_image(pim)
	var up: Array[Image] = []; var f2 := FileAccess.open_compressed(DAT2, FileAccess.READ, FileAccess.COMPRESSION_ZSTD) if ready_ok and FileAccess.file_exists(DAT2) else null; var s2 := PEAK if f2 else Vector3i(2, 2, 2)
	if f2: for z in PEAK.z: up.append(Image.create_from_data(PEAK.x, PEAK.y, false, Image.FORMAT_RG8, f2.get_buffer(PEAK.x * PEAK.y * 2)))
	else: var im := Image.create(2, 2, false, Image.FORMAT_RG8); im.fill(Color(0, 1, 0)); up = [im, im]
	vox2 = ImageTexture3D.new(); vox2.create(Image.FORMAT_RG8, s2.x, s2.y, s2.z, false, up)
	_none = ImageTexture3D.new(); var air := Image.create(2, 2, false, Image.FORMAT_RG8); air.fill(Color(0, 1, 0)); _none.create(Image.FORMAT_RG8, 2, 2, 2, false, [air, air] as Array[Image]); vox3 = _none; pal3 = pal; _own = G.world.lamps.size()
	_squares(); put("g_vox3", vox3); put("g_pal3", pal3); put("g_away", corner)
	put("g_vox", vox); put("g_vox2", vox2); put("g_lean", float(Peak.info.get("slope", 0.19))); put("g_pal", pal); put("g_dyn", dyn); put("g_lamps", lampt); put("g_lampgrid", grid); set_tier(tier)
	if fancy:
		lens = Lens.new(); lens.vox3_rid = RenderingServer.texture_get_rd_texture(vox3.get_rid()); lens.lamp_away = _own; if ready_ok: lens.vox_rid = RenderingServer.texture_get_rd_texture(vox.get_rid()); lens.vox2_rid = RenderingServer.texture_get_rd_texture(vox2.get_rid()); lens.lean = Peak.info.get("slope", 0.19); lens.lamp_rid = RenderingServer.texture_get_rd_texture(lampt.get_rid()); lens.noise_rid = RenderingServer.texture_get_rd_texture(G.noise_tex.get_rid())
		var c := Compositor.new(); c.compositor_effects = [lens]; G.world.wenv.compositor = c

## Which four lamps matter in each square of 8 m: the hollow, the mountain, and the other place, if there is one.
var _own := 0
func _squares() -> void:
	var g := Image.create(16, 88, false, Image.FORMAT_RGBA8); var L: Array = G.world.lamps
	for j in 88: for i in 16:
		if j > 71 and L.size() == _own: continue
		var c := Vector2(ORIGIN.x + i * 8 + 4, ORIGIN.z + j * 8 + 4) if j < 16 else (Vector2(i * 8 - 4, -74 - (j - 16) * 8) if j < 72 else Vector2(corner.x + i * 8 + 4, corner.z + (j - 72) * 8 + 4)); var near := []
		for k in range(0 if j < 72 else _own, mini(_own if j < 72 else L.size(), 128)):
			var d := maxf(0.0, Vector2(L[k].p.x, L[k].p.z).distance_to(c) - 4.0)
			if d < L[k].r: near.append([L[k].e * pow(1.0 - pow(d / L[k].r, 4.0), 2.0) / (1.0 + 0.55 * d * d), k + 1])
		near.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
		var id := [0, 0, 0, 0]
		for k in mini(4, near.size()): id[k] = near[k][1]
		g.set_pixel(i, j, Color8(id[0], id[1], id[2], id[3]))
	if grid and grid.get_size() == Vector2(16, 88): grid.update(g)
	else: grid = ImageTexture.create_from_image(g)
## The other place has come (with its grid, or without: then its rays find the sky), or gone.
var vox3: ImageTexture3D; var pal3: ImageTexture; var corner := Vector4(0, 0, 0, 1); var _none: ImageTexture3D
func place(p: Place, d: Dictionary) -> void:
	G.world.lamps.resize(_own); vox3 = _none; pal3 = pal; corner = Vector4(0, 0, 0, 1)
	if p:
		G.world.lamps.append_array(p.lamps); corner = Vector4(p.O.x - 64.0, p.O.y - 4.0, p.O.z - 64.0, 0.25)
		if not d.is_empty(): corner = Vector4(d.at.x + p.O.x, d.at.y + p.O.y, d.at.z + p.O.z, d.at.w); vox3 = ImageTexture3D.new(); vox3.create(Image.FORMAT_RG8, d.n.x, d.n.y, d.n.z, false, d.slices); pal3 = ImageTexture.create_from_image(d.pal)
	put("g_vox3", vox3); put("g_pal3", pal3); put("g_away", corner); _squares()
	for l: Lens in ([lens] if lens else []) + twins: l.vox3_rid = RenderingServer.texture_get_rd_texture(vox3.get_rid()); l.corner = corner; l.lamp_away = _own

## The palette entry of whatever stands at p. Windows and the television have one to themselves, so their light can change.
var pane_id := 0; var tv_id := 0; var cab_cut := false; var shop_cut := false; var _pim: Image; var _tones := {}; var _tone_t := 0.0
static func _what(slices: Array[Image], p: Vector3) -> int: var c := Vector3i(((p - ORIGIN) / 0.25).floor()); return slices[c.z].get_pixel(c.x, c.y).r8
func tone(id: int, c: Color, shine: float) -> void: if id > 2: _tones[id] = Color(c.r, c.g, c.b, shine)
func set_tier(v: Vector4) -> void:
	tier = v if ready_ok else Vector4(0, 0, 0, 0)
	put("g_rt", tier)

func _process(dt: float) -> void:
	var L: Array = G.world.lamps; var k := lerpf(0.30, 1.9, smoothstep(0.0, 0.7, G.world.night))
	_tone_t -= dt; if _tone_t < 0.0 and not _tones.is_empty(): _tone_t = 0.10; for id: int in _tones: for s in 4: _pim.set_pixel(id, s, _tones[id])
	if _tone_t == 0.10: pal.update(_pim); _tones.clear()
	for i in mini(L.size(), 128):
		var o: Dictionary = L[i]; var e: float = o.e * (1.0 if o.has("own") else k if not o.has("fire") else (1.0 + 1.1 * G.world.night) * G.world.flicker)
		var c: Color = o.col.srgb_to_linear()
		_lamp_im.set_pixel(i, 0, Color(o.p.x, o.p.y, o.p.z, o.r)); _lamp_im.set_pixel(i, 1, Color(c.r * e, c.g * e, c.b * e, 1))
	lampt.update(_lamp_im)
	if lens: lens.pace = clampf((1.0 / 60.0) / maxf(dt, 0.001), 0.3, 2.4); lens.lamp_count = mini(L.size(), 128); lens.lamp_peak = G.world.peak.lamp0 if Peak.nx > 0 else lens.lamp_count; lens.sun_dir = G.world.sun.basis.z; lens.sun_col = G.world.sun.light_color * G.world.sun.light_energy; lens.haze = lerpf(0.35, 1.0, G.world.night); lens.time = fmod(lens.time + dt, 3600.0); lens.lamp_rid = RenderingServer.texture_get_rd_texture(lampt.get_rid())
	for q in twins: q.like(lens)
	if not twins.is_empty(): for i in mini(twins.size(), G.players.size()): _indoors(twins[i], G.players[i])
	elif lens: _indoors(lens, G.players[0])
	var n := 0; var S := []; var room := mini(28, 15 + 3 * G.players.size())      # more of you, more spheres
	for q in G.kids:
		if n >= room - 1: break
		var up := q.lift; var b := q.shown(); var c: Color = q.look.get("coat", Color.WHITE); var h: Color = q.look.get("hat_col", c)
		if q.mode == "angel": S.append([b + Vector3(0, 0.12 + up, 0), 0.22, c]); n += 1; continue
		var hy := q.height_now(); S.append([b + Vector3(0, hy * 0.36 + up, 0), 0.23 * q.size, c]); S.append([b + Vector3(0, hy * 0.80 + up, 0), 0.24 * q.size, h]); n += 2
	if G.dog: S.append([G.dog.position + Vector3(0, 0.27, 0), 0.2, Color("d9a066")]); n += 1
	if G.cat: S.append([G.cat.position + Vector3(0, 0.17, 0), 0.14, Cat.FUR]); n += 1
	if G.uni: S.append([G.uni.shown() + Vector3(0, 0.60, 0), 0.25, Unicorn.COAT]); n += 1
	if G.herd:
		for q: Wild in G.herd.out: if n < room - 2 and G.eye_far(q.position) < 30.0: S.append([q.shown() + Vector3(0, 0.60, 0), 0.25, q.coat]); n += 1
	if G.dragon and G.dragon.body.visible and n < room: S.append([G.dragon.shown() + Vector3(0, 0.80, 0), 0.42, Dragon.RED]); n += 1
	if G.santa and G.santa.visible: S.append([G.santa.position + Vector3(0, 0.62, 0), 0.32, Santa.LOOK.coat]); n += 1
	if G.visit and G.visit.z and G.visit.z.visible and n < room - 2: S.append([G.visit.z.seat(Vector3(0, 0.7, 0.5)), 0.62, Sleigh.RED]); S.append([G.visit.z.deer[0].position.lerp(G.visit.z.deer[1].position, 0.5) + Vector3(0, 0.58, 0), 0.42, Sleigh.Deer.COAT]); n += 2
	for p in G.players: if not p.roll.is_empty(): S.append([p.roll.node.position, p.roll.r, G.SNOW]); n += 1
	for p in G.builds.piles if G.builds else []:
		if n >= room: break
		if G.far(p.position) < 14.0: S.append([p.position + Vector3(0, p.radii[0] * 0.86, 0), p.radii[0], G.SNOW]); n += 1
	if G.fight.waves: for h in G.fight.waves.all: if n < room: S.append([h.middle(), h.q.radii[0] * 1.1, G.SNOW]); n += 1
	for t in 2: if G.fight.men[t] and n < room: S.append([G.fight.men[t].position + Vector3(0, 0.55, 0), 0.6, G.SNOW]); n += 1
	for i in 28:
		if i < S.size(): var c: Color = (S[i][2] as Color).srgb_to_linear(); _dyn_im.set_pixel(i, 0, Color(S[i][0].x, S[i][0].y, S[i][0].z, S[i][1])); _dyn_im.set_pixel(i, 1, c)
		else: _dyn_im.set_pixel(i, 0, Color(0, 0, 0, 0))
	dyn.update(_dyn_im)
