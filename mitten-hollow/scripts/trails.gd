class_name Trails
extends SubViewport
## A canvas laid over the whole hollow. Boots, sleds, skates and rolling snowballs paint into it;
## the snow shader reads it back as pressed-down snow. Very slowly, new snow fills it in again.

const RECT := Rect2(-64, -70, 128, 128)
var area := RECT; var also: Trails; var px_per_m := 32.0      # the mountain has a canvas of its own, opened when somebody goes there
var px := 4096
var _stamps: Array = []
var _canvas: Node2D
var _fader: Node2D
var _soft: Texture2D
var _boot: Texture2D
var _angel: Texture2D
var _tile := 0
var _first := 2

func open(k: float) -> void: px_per_m = k; setup(int(area.size.x * k))
func setup(res: int) -> void:
	px = res; px_per_m = px / area.size.x
	size = Vector2i(px, roundi(area.size.y * px_per_m))
	disable_3d = true
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	transparent_bg = false
	_soft = _make_tex(32, func(p: Vector2) -> float: return smoothstep(1.0, 0.45, p.length()))
	_boot = _make_tex(48, func(p: Vector2) -> float:
		var a := (p - Vector2(0, -0.30)) / Vector2(0.52, 0.58)
		var b := (p - Vector2(0, 0.48)) / Vector2(0.44, 0.42)
		return maxf(smoothstep(1.0, 0.7, a.length()), smoothstep(1.0, 0.7, b.length())))
	_angel = _make_tex(192, _angel_shape)
	var bg := ColorRect.new()
	bg.color = Color.BLACK; bg.size = size
	add_child(bg)
	get_tree().create_timer(0.3).timeout.connect(bg.queue_free)
	_canvas = Node2D.new(); add_child(_canvas); _canvas.draw.connect(_draw_stamps)
	_fader = Node2D.new(); add_child(_fader); _fader.draw.connect(_draw_fade)
	var m := CanvasItemMaterial.new(); m.blend_mode = CanvasItemMaterial.BLEND_MODE_SUB
	_fader.material = m

static func _make_tex(s: int, fn: Callable) -> Texture2D:
	var im := Image.create(s, s, true, Image.FORMAT_RGBA8)
	for y in s: for x in s:
		var a: float = fn.call(Vector2((x + 0.5) / s * 2 - 1, (y + 0.5) / s * 2 - 1))
		im.set_pixel(x, y, Color(1, 1, 1, clampf(a, 0, 1)))
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)

func _angel_shape(p: Vector2) -> float:
	var a := smoothstep(0.17, 0.12, p.distance_to(Vector2(0, -0.62)))
	a = maxf(a, smoothstep(1.0, 0.85, ((p - Vector2(0, -0.12)) / Vector2(0.2, 0.36)).length()))
	var w := p - Vector2(0, -0.32)
	var ang := absf(atan2(absf(w.x), w.y))
	if w.length() < 0.78 and ang > 0.85 and ang < 2.25: a = maxf(a, 0.85 * smoothstep(0.78, 0.7, w.length()))
	var s := p - Vector2(0, 0.02)
	if s.length() < 0.86 and absf(atan2(s.x, s.y)) < 0.5: a = maxf(a, 0.85 * smoothstep(0.86, 0.76, s.length()))
	return a

func _uv(p: Vector3) -> Vector2:
	return Vector2(p.x - area.position.x, p.z - area.position.y) * px_per_m
## Anything that leaves a mark goes on every open canvas it lies on.
func _mark(s: Array, p: Vector3) -> void:
	if p.z > area.position.y - 2.0 and _canvas: _stamps.append(s)
	if also and also._canvas and p.z < also.area.end.y and p.x > -9.0: var q := s.duplicate(); q[1] = also._uv(p); also._stamps.append(q)

func dab(p: Vector3, radius: float, depth := 0.5) -> void: _mark([_soft, _uv(p), radius * 2.0, 0.0, depth], p)
func boot(p: Vector3, yaw: float, depth := 0.85) -> void: _mark([_boot, _uv(p), 0.42, -yaw, depth], p)
func angel(p: Vector3, yaw: float) -> void: _mark([_angel, _uv(p), 2.3, -yaw, 1.0], p)
func path(pts: Array, w: float, depth: float) -> void:
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]; var b: Vector2 = pts[i + 1]
		var steps := int(a.distance_to(b) / (w * 0.4)) + 1
		for s in steps:
			var q := a.lerp(b, float(s) / steps)
			var n: float = sin(q.x * 0.5 + q.y * 0.3) * 0.5
			dab(Vector3(q.x + n, 0, q.y + cos(q.x * 0.4) * 0.5), w * randf_range(0.7, 1.1), depth * randf_range(0.5, 1.0))

func _process(_dt: float) -> void:
	if _canvas == null: return
	if _first > 0:
		_first -= 1
		if _first == 0: render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
		return
	_canvas.queue_redraw()
	if not get_tree().paused: _due += tiles(_dt)
	_fader.queue_redraw()      # also when nothing is due: whatever it drew last would be drawn again

func _draw_stamps() -> void:
	if _first > 0 or _wipe > 0: return      # wait until the canvas is clean
	var k := px_per_m
	for s: Array in _stamps:
		var sz: float = s[2] * k
		_canvas.draw_set_transform(s[1], s[3], Vector2.ONE)
		_canvas.draw_texture_rect(s[0], Rect2(-sz / 2, -sz / 2, sz, sz), false, Color(1, 1, 1, s[4]))
	_canvas.draw_set_transform(Vector2.ZERO)
	_stamps.clear()

## A night of snow: every print is gone.
func fresh() -> void:
	_stamps.clear(); _wipe = 2; if also and also._canvas: also.fresh()
var _wipe := 0

var _due := 0.0
static func tiles(dt: float) -> float: return minf(dt, 0.4) * 60.0
func _draw_fade() -> void:
	if _first > 0: return
	if _wipe > 0: _wipe -= 1; _fader.draw_rect(Rect2(Vector2.ZERO, size), Color.WHITE); return
	# sixty tiles of a 12x12 grid a second, however many pictures that is: a full pass every 2.4 s, so prints last ten minutes or so
	var t := Vector2(size) / 12.0
	while _due >= 1.0: _due -= 1.0; _tile = (_tile + 1) % 144; _fader.draw_rect(Rect2(Vector2(_tile % 12, _tile / 12) * t, t), Color(1 / 255.0, 1 / 255.0, 1 / 255.0, 1))
