class_name Gallery
extends Node3D
## The wall by the door: ten frames over the bookcase, and your cameras in a row on top of it.

## Where the frames hang: how far to the right of the middle, and how high. Measured in the house.
const PLACES := [Vector2(-2.62, 2.74), Vector2(-1.38, 2.68), Vector2(-0.14, 2.76), Vector2(1.10, 2.68), Vector2(2.34, 2.76), Vector2(-2.00, 3.74), Vector2(-0.76, 3.80), Vector2(0.48, 3.74), Vector2(1.72, 3.80), Vector2(3.58, 2.94)]
const TALL := 0.76; const Z := 5.44; const TOP := 1.88
var _up: Array = []; var _pics: Array[StandardMaterial3D] = []; var _row := {}; var _t := 0.0

func _ready() -> void: for i in PLACES.size(): _up.append(null)
func offer(p: Player) -> Array:
	if G.snap.cams.is_empty(): return []
	return ["interact", "Your pictures", G.main.hold.bind(p, CamPage.album.bind(G.main.resume, 0)), "roll", "Your cameras", G.main.hold.bind(p, CamPage.cameras.bind(G.main.resume, ""))]
## Everything as it is written down. Pictures that are not there any more leave an empty nail.
func hang() -> void:
	for i in PLACES.size(): _down(i)
	for i in mini(PLACES.size(), G.snap.wall.size()): for e: Dictionary in G.snap.album: if int(e.n) == G.snap.wall[i] and i < G.snap.wall.size(): put(i, e)
	cameras()
func _down(i: int) -> void: _turn[i] = int(_turn.get(i, 0)) + 1; if _up[i] and is_instance_valid(_up[i]): (_up[i] as Node).queue_free(); _up[i] = null
var _turn := {}
## The picture is read and made ready behind the scenes, and hangs there a moment later.
func put(i: int, e: Dictionary, im: Image = null) -> void:
	_down(i); _turn[i] = int(_turn.get(i, 0)) + 1; var t: int = _turn[i]; var f := Snap.file(e)
	G.dark.aside(Gallery._ready_to_hang.bind(f, im), func(p: Image) -> void: if p: _nail(i, e, p, t))
static func _ready_to_hang(f: String, im: Image) -> Image:
	var p: Image = im.duplicate() if im else null
	if p == null and FileAccess.file_exists(f): p = Image.load_from_file(f)
	if p and not p.is_empty(): p.generate_mipmaps(); return p
	return null
func _nail(i: int, e: Dictionary, im: Image, t: int) -> void:
	if t != int(_turn.get(i, 0)) or not is_inside_tree(): return
	_down(i); var a := float(im.get_width()) / im.get_height(); var h := TALL * (1.0 if a < 1.2 else 0.92); var w := h * a; var slow: bool = e.cam == "sx70"; var n := Node3D.new(); n.position = Vector3(PLACES[i].x, PLACES[i].y, Z); n.rotation.y = PI; add_child(n); _up[i] = n
	var wood: Color = [Color("6a4634"), Color("2f2a33"), Color("a3412f"), Color("3f6b5e")][[2, 1, 0, 3, 1, 0, 3, 2, 1, 0][i % 10]]; var fr := func() -> MeshInstance3D:
		var m := MK.new().of(MK.WOOD); var mat_ := 0.045 if not slow else 0.0; var ww := w / 2.0 + mat_; var hh := h / 2.0 + mat_; if slow: m.of(MK.PLAIN); m.box(Transform3D(Basis(), Vector3(0, -0.045, 0.0)), Vector3(ww + 0.035, hh + 0.085, 0.010), 0.004, Color("f4f1e8")); return m.cubes(0.016, G.lined(0.3), false, true)
		for s: float in [-1.0, 1.0]: m.box(Transform3D(Basis(), Vector3(s * (ww + 0.022), 0, 0.004)), Vector3(0.022, hh + 0.044, 0.024), 0.008, wood); m.box(Transform3D(Basis(), Vector3(0, s * (hh + 0.022), 0.004)), Vector3(ww + 0.044, 0.022, 0.024), 0.008, wood)
		m.of(MK.PLAIN).box(Transform3D(Basis(), Vector3(0, 0, -0.008)), Vector3(ww, hh, 0.008), 0.002, Color("f2eee4")); return m.cubes(0.016, G.lined(0.3), false, true)
	n.add_child(MK.soon(fr)); var q := QuadMesh.new(); q.size = Vector2(w, h); var mi := MeshInstance3D.new(); mi.mesh = q; mi.position.z = 0.022; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mt := StandardMaterial3D.new(); mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mt.albedo_texture = ImageTexture.create_from_image(im); mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; mt.disable_fog = true; mi.material_override = mt; n.add_child(mi); n.set_meta("mat", mt); _t = 0.0
## What you have earned stands on the bookcase, in the order of how big it is.
func cameras() -> void:
	for k: String in _row.keys(): if not G.snap.cams.has(k): (_row[k] as Node).queue_free(); _row.erase(k)
	var l := ["insta", "holga", "leica", "hassel", "canon", "nikon", "sx70"]; for i in l.size():
		if not G.snap.cams.has(l[i]) or _row.has(l[i]): continue
		var n := CamBuild.model(l[i], 0.0052); add_child(n); n.position = Vector3(-0.90 + i * 0.30, TOP, 5.30); n.rotation.y = 0.18 * (1 if i % 2 else -1); if l[i] == "sx70": n.scale = Vector3.ONE * 0.9
		_row[l[i]] = n
func _process(dt: float) -> void:
	_t -= dt; if _t > 0.0 or not G.house.visible: return
	_t = 0.25; var k: Array = House.MOODS[G.house.mood]; var b := lerpf(0.86, 0.34 + 0.34 * float(k[1]), smoothstep(0.1, 0.7, G.world.night)); var c := Color(b, b * lerpf(1.0, 0.90, G.world.night), b * lerpf(1.0, 0.76, G.world.night))
	for n: Variant in _up: if n and is_instance_valid(n): ((n as Node).get_meta("mat") as StandardMaterial3D).albedo_color = c
