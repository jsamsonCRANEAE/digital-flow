class_name Badge
extends RefCounted
## Whose side is everybody on? Told by shape first and by colour second, so that it also works in grey, at night and far away.
## Mittens: an unbroken ring and a plain hat band. Snowcaps: a ring in six pieces with six spikes, like a snowflake, and a band with white snow on it.
## Over rivals who are far off hangs a small mark, seen only by the other side; whoever ducks has none. Snowballs in a fight have a dark rim.

const NAMES := ["Mittens", "Snowcaps"]; const FAR := 10.0      # metres from which on a rival wears a mark
static var _rings := {}; static var _bands: Array[ArrayMesh] = []; static var _snow: ArrayMesh; static var _marks: Array[ImageTexture] = []; static var _shell: ArrayMesh; static var _rim: ShaderMaterial; static var _white: ShaderMaterial

## The colour of a side, for rings and names: deep by day, against snow and blue shadows, and light at night.
static func tone(t: int) -> Color: var n := G.world.night if G.world else 0.0; return (G.WARM.lightened(0.06 + 0.22 * n)) if t == 0 else Color("2f6be0").lerp(Color("9cc6ff"), n)

## A ring on the snow, `r` metres wide, with a dark edge on both sides.
static func ring(t: int, r := 0.42) -> ArrayMesh:
	var key := [t, snappedf(r, 0.05)]; if _rings.has(key): return _rings[key]
	var was := MK.defer; MK.defer = false; var m := MK.new(); var dark := Color(0.24, 0.24, 0.24); var up := Vector3.UP * 0.0225; var flat_ := Vector3(1, 0.46, 1)      # one cube high
	if t == 0: m.torus(up, r + 0.055, 0.045, dark, 36, 6, 0, 0, Vector3.ZERO, flat_); m.torus(up, r, 0.046, Color.WHITE, 32, 6, 0.45, 0, Vector3.ZERO, flat_)
	else:
		for i in 6:
			var a := i * TAU / 6.0; var out := Vector3(cos(a), 0, sin(a)); m.box(Transform3D(Basis(Vector3.UP, -a), out * (r + 0.10) + up), Vector3(0.17, 0.02, 0.062), 0.0, dark); m.box(Transform3D(Basis(Vector3.UP, -a), out * (r + 0.08) + up), Vector3(0.14, 0.021, 0.034), 0.0, Color.WHITE, 0.45)
			for k in 5: var b := a + (0.22 + 0.14 * k) * TAU / 6.0; var q := Vector3(cos(b), 0, sin(b)); m.box(Transform3D(Basis(Vector3.UP, -b), q * (r + 0.05) + up), Vector3(0.035, 0.02, r * 0.09), 0.0, dark); m.box(Transform3D(Basis(Vector3.UP, -b), q * r + up), Vector3(0.036, 0.021, r * 0.09), 0.0, Color.WHITE, 0.45)
	MK.defer = was; _rings[key] = Vox.build(Vox.outward(Vox.new().sample(m, 0.045).arrays(0.045), false)); return _rings[key]

static func _made(m: MK, mat: Material, line := true) -> ArrayMesh: return Vox.build(Vox.outward(Vox.new().sample(m, Kid.VX).arrays(Kid.VX), line), mat)
static func _ready_made() -> void:
	if _shell: return
	var was := MK.defer; MK.defer = false; _white = G.lined(0.9)
	for t in 2: _bands.append(_made(MK.new().of(MK.KNIT).torus(Vector3.ZERO, 0.246, 0.034, Color.WHITE, 26, 7, 0, 0, Vector3.ZERO, Vector3(1.0, 1.1, 0.97)), null))
	var s := MK.new().of(MK.FUR); for i in 9: var a := (i + 0.5) * TAU / 9.0; s.ball(Vector3(cos(a) * 0.258, 0, sin(a) * 0.250), Vector3(0.040, 0.044, 0.040), Color("fffaf2"), 8)
	_snow = _made(s, _white)
	for art: Array in [["111111111", "1ooooooo1", "1ooooooo1", ".1ooooo1.", ".1ooooo1.", "..1ooo1..", "..1ooo1..", "...1o1...", "....1...."], ["...111...", ".111o111.", ".1o1o1o1.", "111ooo111", "1ooooooo1", "111ooo111", ".1o1o1o1.", ".111o111.", "...111..."]]:
		var im := Image.create(9, 9, false, Image.FORMAT_RGBA8); for y in 9: for x in 9: im.set_pixel(x, y, {"1": Color(0.10, 0.09, 0.20), "o": Color.WHITE, ".": Color(0, 0, 0, 0)}[art[y][x]])
		_marks.append(ImageTexture.create_from_image(im))
	_rim = ShaderMaterial.new(); _rim.shader = preload("res://shaders/shell.gdshader"); _shell = _made(MK.new().ball(Vector3.ZERO, Vector3.ONE * 0.092, Color.WHITE, 10), _rim, false); MK.defer = was

## Puts everything on a child, or takes it off again.
static func wear(k: Kid, on: bool) -> void:
	_ready_made(); k.ring.visible = on; if on: k.ring.mesh = ring(k.team); k.ring.material_override = _paint(k)
	var b := k.head.get_node_or_null("Band") as MeshInstance3D
	if on and b == null: # below the pom-pom, above the brim; on bare hair it is a headband
		b = MeshInstance3D.new(); b.name = "Band"; b.layers = 3; k.head.add_child(b); var s := MeshInstance3D.new(); s.name = "Snow"; s.mesh = _snow; s.layers = 3; b.add_child(s)
		var bare: bool = int(k.look.get("hat", 0)) in [4, 5, 6, 8, 9]; b.position = Vector3(0, 0.150 if bare else 0.185, 0.010 if bare else 0.0); b.scale = Vector3.ONE * (0.985 if bare else 1.0)
	if b: b.visible = on; b.mesh = _bands[k.team]; b.material_override = k.scarf_mat; (b.get_node("Snow") as MeshInstance3D).visible = k.team == 1
	var m := k.get_node_or_null("Mark") as Sprite3D
	if on and m == null:
		m = Sprite3D.new(); m.name = "Mark"; m.fixed_size = true; m.pixel_size = 0.0030; m.billboard = BaseMaterial3D.BILLBOARD_ENABLED; m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST; m.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD; m.shaded = false
		m.visibility_range_begin = FAR; m.visibility_range_begin_margin = 1.0; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; k.add_child(m)
	if m: m.texture = _marks[k.team]; m.visible = false
static func _paint(k: Kid) -> ShaderMaterial:
	var m := k.ring.material_override as ShaderMaterial; if m == null: m = G.soft(0.0)
	m.set_shader_parameter("tint", tone(k.team)); return m

## Every picture, for whoever is in a fight: the colour follows the light, the mark follows the head and goes when they duck.
static func keep(k: Kid) -> void:
	var m := k.get_node_or_null("Mark") as Sprite3D; if m == null: return
	var c := tone(k.team); (k.ring.material_override as ShaderMaterial).set_shader_parameter("tint", c); var who := 0
	for p in G.players: if p != k and p.in_fight and p.team != k.team: who |= 1 << (10 + p.seat)
	m.layers = who if who else 1 << 19; m.visible = k.in_fight and who != 0 and not k.crouch and k.plop <= 0.0 and G.fight.state in ["count", "play"]; m.modulate = c.lightened(0.25); m.position = Vector3(0, 1.72 * k.size + 0.10, 0)

## A dark rim for a ball that is thrown in a fight.
static func rim(b: Balls.Ball) -> void:
	_ready_made(); var s := b.node.get_node_or_null("Rim") as MeshInstance3D
	if s == null: s = MeshInstance3D.new(); s.name = "Rim"; s.mesh = _shell; s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; b.node.add_child(s)
	s.visible = b.team >= 0

## The name in the corner of a shared screen. In a fight it is on the colour of the side and says which: Blue can be a Mitten.
static func tag(n: Pane) -> void:
	var p := n.who; var now := [p.in_fight and G.fight.state != "off", p.team, p.kname]; if n.get_meta("side", []) == now: return
	n.set_meta("side", now); n.name_tag(); if not now[0] or G.fight.kind == "waves": return
	var c: Color = G.WARM if p.team == 0 else G.COOL; n.tag.add_theme_stylebox_override("panel", UI.sb(c, 12, 4, 3)); n.tag_l.add_theme_color_override("font_color", Color.WHITE); n.tag_l.text = "%s, %s" % [p.kname, NAMES[p.team]]; n.tag.reset_size()
