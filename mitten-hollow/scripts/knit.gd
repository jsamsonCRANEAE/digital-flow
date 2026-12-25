class_name Knit extends Control
## The title. The name of the game is knitted, stitch by stitch, from a chart like the ones knitters use, with a border of eight-petalled roses as they are
## knitted into mittens in Selbu, Norway. It hangs on a washing line next to a pair of those mittens.

const LETTERS := {
	"M": "#.........#/##.......##/###.....###/####...####/#####.#####/###########/###.###.###/###..#..###/###.....###/###.....###/###.....###/###.....###/###.....###",
	"H": "###....###/###....###/###....###/###....###/###....###/##########/##########/##########/###....###/###....###/###....###/###....###/###....###",
	"i": "###/###/###/.../###/###/###/###/###/###/###/###/###",
	"t": ".###.../.###.../.###.../.###.../#######/#######/.###.../.###.../.###.../.###.../.###.##/.######/..####.",
	"e": "........./........./........./........./..#####../.#######./###...###/###...###/#########/###....../###...###/.#######./..#####..",
	"n": "........./........./........./........./###.###../########./####..###/###...###/###...###/###...###/###...###/###...###/###...###",
	"o": "........./........./........./........./..#####../.#######./###...###/###...###/###...###/###...###/###...###/.#######./..#####..",
	"l": "###/###/###/###/###/###/###/###/###/###/###/###/###",
	"w": "............./............./............./............./###..###..###/###..###..###/###..###..###/###..###..###/###..###..###/###..###..###/#############/.#####.#####./..###...###..",
}
const NONE := Color(0, 0, 0, 0); const RED := Color("b23436"); const CREAM := Color("faf0db"); const WINE := Color("7e202c")
const SW := 6.7; const RH := 0.82; const EDGE := 22.0; const WIDE := 68; const LEFT := 70.0
const HIGH := 316.0                             # how far down the name reaches from the line
static var known := false                       # it knits itself the first time you see it
static var _charts := {}
var banner: ColorRect; var pair: Array[ColorRect] = []; var _t := 0.0; var _cast := 1e6

## One rose: eight petals, each of them a small slanted square. a = 2 is nine stitches wide, a = 3 thirteen.
static func rose(im: Image, at: Vector2i, a: int, c: Color) -> void:
	for y in range(-2 * a, 2 * a + 1): for x in range(-2 * a, 2 * a + 1):
		var far := maxi(absi(x), absi(y)); var near := mini(absi(x), absi(y))
		if near >= 1 and near <= a and far - near >= 1 and far - near <= a: im.set_pixel(at.x + x, at.y + y, c)
static func name_chart() -> Image:
	if _charts.has("name"): return _charts.name
	var im := Image.create(WIDE, 56, false, Image.FORMAT_RGBA8); im.fill(RED)
	im.fill_rect(Rect2i(0, 3, WIDE, 13), CREAM)
	for x in WIDE: im.set_pixel(x, 2, CREAM if x % 2 else RED); im.set_pixel(x, 16, RED if x % 2 else CREAM); im.set_pixel(x, 51, CREAM if x % 2 else RED)
	for i in 5:
		rose(im, Vector2i(6 + i * 14, 9), 2, RED)
		if i < 4: for d in range(-1, 2): im.set_pixel(13 + i * 14, 9 + d, RED); im.set_pixel(13 + i * 14 + d, 9, RED)
	var y := 20
	for word: String in ["Mitten", "Hollow"]:
		var w := -2; for c in word: w += (LETTERS[c] as String).find("/") + 2
		var x := (WIDE - w) / 2
		for c in word:
			var rows: PackedStringArray = (LETTERS[c] as String).split("/")
			for r in rows.size(): for q in rows[r].length(): if rows[r][q] == "#": im.set_pixel(x + q, y + r, CREAM)
			x += rows[0].length() + 2
		y += 16
	for x2 in WIDE: for r in range(52, 56): im.set_pixel(x2, r, CREAM if r == 52 or (x2 / 2) % 2 == 0 else RED)      # ribbing, so that the edge does not curl
	_charts.name = im; return im
## A mitten hangs by its cuff, fingers down: cuff, thumb, the rose on the back of the hand, and the pointed tip.
static func mitten_chart(left: bool) -> Image:
	var key := "left" if left else "right"; if _charts.has(key): return _charts[key]
	var im := Image.create(25, 41, false, Image.FORMAT_RGBA8); im.fill(NONE)
	for y in 41:
		var half := 8 if y < 32 else 8 - (y - 32); var cuff := y < 10; if cuff: half = 7
		if half < 0: continue
		for x in range(9 - half, 9 + half + 1): im.set_pixel(x, y, (WINE if y in [2, 3, 6, 7] else (CREAM if x % 2 else CREAM.darkened(0.10))) if cuff else CREAM)
	for y in range(13, 29): # the thumb leaves the hand, and further down there is air between them
		var from := 17 if y < 21 else 19; var to := 17 + mini(y - 12, 5) - maxi(0, y - 27)
		for x in range(from, to + 1): im.set_pixel(x, y, CREAM)
	for x in range(1, 18): im.set_pixel(x, 11, RED if x % 2 else CREAM); im.set_pixel(x, 12, RED)
	rose(im, Vector2i(9, 21), 3, RED)
	for q: Vector2i in [Vector2i(9, 30), Vector2i(9, 32), Vector2i(8, 31), Vector2i(10, 31), Vector2i(9, 35), Vector2i(2, 14), Vector2i(16, 14), Vector2i(2, 28), Vector2i(16, 28)]: im.set_pixelv(q, RED)
	for y in range(18, 27, 2): im.set_pixel(20 if y < 21 else 21, y, RED)
	if left: im.flip_x()
	_charts[key] = im; return im

func _init() -> void: name = "Knit"; mouse_filter = Control.MOUSE_FILTER_IGNORE; texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); var calm: bool = G.cfg.get("calm", false)
	banner = _piece(name_chart(), SW, 1.0, 0.0 if calm else 1.0); pair = [_piece(mitten_chart(true), 4.6, 4.0, 0.0), _piece(mitten_chart(false), 4.6, 7.0, 0.0)]
	if not known and not calm: known = true; _cast = 0.0
	resized.connect(_place); _place()
func _piece(chart: Image, sw: float, seed: float, swing: float) -> ColorRect:
	var r := ColorRect.new(); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; r.size = Vector2(chart.get_width() * sw + EDGE * 2.0, (chart.get_height() + 1.4) * sw * RH)
	var m := ShaderMaterial.new(); m.shader = preload("res://shaders/knit.gdshader"); m.set_shader_parameter("chart", ImageTexture.create_from_image(chart)); m.set_shader_parameter("size", r.size)
	m.set_shader_parameter("sw", sw); m.set_shader_parameter("edge", EDGE); m.set_shader_parameter("swing", swing); m.set_shader_parameter("seed", seed); r.material = m; add_child(r); return r
## The line sags a little under all that wool, and climbs away to the right.
func rope(x: float) -> float: var k := clampf(x / maxf(size.x, 1.0), 0.0, 1.0); return lerpf(20.0, 4.0, k) + 30.0 * sin(PI * pow(k, 0.8))
func _place() -> void:
	banner.position = Vector2(LEFT - EDGE, 44.0)
	for i in 2: var m := pair[i]; m.pivot_offset = Vector2(m.size.x * 0.5, 2.0); var x := 612.0 + i * 128.0; m.position = Vector2(x - m.size.x * 0.5, rope(x) + 4.0)
	queue_redraw()
func _process(dt: float) -> void:
	_t += dt; if _cast < 1e5: _cast += dt * 2600.0; banner.material.set_shader_parameter("cast", _cast); if _cast > WIDE * 56: _cast = 1e6; banner.material.set_shader_parameter("cast", _cast)
	banner.material.set_shader_parameter("glow", G.world.flicker)
	if not G.cfg.get("calm", false): for i in 2: pair[i].rotation = sin(_t * (1.05 + i * 0.13) + i * 1.9) * 0.045 + [0.05, -0.04][i]
func _draw() -> void: # everything here is made of the interface's own big pixels
	var u := 4.0; var x := -u
	while x < size.x + u:
		var y := snappedf(rope(x), u / 2.0); draw_rect(Rect2(x, y, u, u), Color("4a3a46")); draw_rect(Rect2(x, y - u * 0.5, u, u * 0.5), Color("8d7468") if int(x / u) % 3 else Color("6d5650"))
		var snow := sin(x * 0.031) + sin(x * 0.013 + 1.0); if snow > 0.35: draw_rect(Rect2(x, y - u * (1.5 if snow > 0.9 else 1.0), u, u * (1.0 if snow > 0.9 else 0.5)), Color("f3f1fa"))
		x += u
	for px: float in [LEFT + 26, LEFT + 228, LEFT + 430, 612.0, 740.0]: _peg(px, snappedf(rope(px), 2.0))
func _peg(x: float, y: float) -> void:
	x = snappedf(x, 2.0); draw_rect(Rect2(x - 8, y - 14, 16, 36), Color("4a3040")); draw_rect(Rect2(x - 6, y - 12, 12, 32), Color("d9a566")); draw_rect(Rect2(x - 6, y - 12, 4, 32), Color("efc78c")); draw_rect(Rect2(x - 1, y - 12, 2, 32), Color("9c6a44")); draw_rect(Rect2(x - 8, y - 2, 16, 4), Color("8c93a8"))
