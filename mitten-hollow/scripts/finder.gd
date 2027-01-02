class_name Finder
extends Control
## The view into a camera, for one player: the frame, what helps you focus, and along the bottom what is set. Lies on that player's own part of the screen.

const KIND := {"frame": 0, "patch": 1, "split": 2, "waist": 3, "prism": 4}
const FILL := {"frame": 0.72, "patch": 0.58, "split": 0.80, "waist": 0.82, "prism": 0.80}      # how much of the view's height the picture takes up. The Leica shows you what is round it as well
var who: Player; var glass: ColorRect; var mat: ShaderMaterial; var shot: Control; var _tex: Texture2D; var _age := 99.0; var _slow := false; var _line := ""; var _square := false

static func make(p: Player, host: Control) -> Finder:
	var f := Finder.new(); f.who = p; f.set_anchors_preset(Control.PRESET_FULL_RECT); f.mouse_filter = Control.MOUSE_FILTER_IGNORE; host.add_child(f); host.move_child(f, 0)
	f.mat = ShaderMaterial.new(); f.mat.shader = preload("res://shaders/finder.gdshader"); f.glass = ColorRect.new(); f.glass.set_anchors_preset(Control.PRESET_FULL_RECT); f.glass.mouse_filter = Control.MOUSE_FILTER_IGNORE; f.glass.material = f.mat; f.add_child(f.glass)
	f.shot = Control.new(); f.shot.set_anchors_preset(Control.PRESET_FULL_RECT); f.shot.mouse_filter = Control.MOUSE_FILTER_IGNORE; f.shot.draw.connect(f._ink); f.add_child(f.shot); return f
## Where the picture lies in a view of this size.
static func box(c: Dictionary, sz: Vector2) -> Rect2:
	var a: float = (c.film as Vector2).x / (c.film as Vector2).y; var h: float = minf(float(FILL[c.finder]) * (1.0 if sz.y > 500.0 else 0.89), 0.94 * sz.x / sz.y / a) * sz.y; var s := Vector2(h * a, h); return Rect2((sz - s) * 0.5 - Vector2(0, sz.y * 0.02), s)
## How much of the world the whole view has to show, so that exactly the picture lies inside the frame.
static func fov(c: Dictionary, sz: Vector2, s: float) -> float: return rad_to_deg(2.0 * atan(tan(deg_to_rad(Gear.fov(c, s)) * 0.5) * sz.y / box(c, sz).size.y))
func show_(tex: Texture2D, line: String, slow: bool) -> void: _tex = tex; _age = 0.0; _line = line; _slow = slow
func _process(dt: float) -> void:
	_age += dt; if not is_instance_valid(who): queue_free(); return
	var o: Dictionary = G.snap.of.get(who, {}); glass.visible = not o.is_empty() and G.main.state == "play"; shot.queue_redraw(); if o.is_empty(): if _age > 6.0: queue_free()
	if o.is_empty(): return
	var c: Dictionary = o.cam; var b := Finder.box(c, size); mat.set_shader_parameter("size", size); mat.set_shader_parameter("box", Vector4(b.position.x, b.position.y, b.size.x, b.size.y)); mat.set_shader_parameter("kind", KIND[c.finder]); mat.set_shader_parameter("blink", o.blink); mat.set_shader_parameter("raise", smoothstep(0.0, 1.0, o.t / 0.22))
	mat.set_shader_parameter("miss", clampf((1.0 / float(o.focus) - 1.0 / float(o.real)) * 0.16, -0.055, 0.055) * b.size.y)
func _ink() -> void:
	var o: Dictionary = G.snap.of.get(who, {}) if is_instance_valid(who) else {}; var f := G.ui.font(600); var k := clampf(size.y / 720.0, 0.62, 1.1)
	if not o.is_empty() and G.main.state == "play":
		var b := Finder.box(o.cam, size); var sz := roundi(21 * k); var y := b.position.y - 11.0 * k; var words: Array = [Gear.named(o.cam), Gear.named(o.film)]; if (o.cam.stops as Array).size() > 1: words.append(Gear.stop(o.n))
		if not o.cam.has("fixed"): words.append(("%.1f m" % o.focus if o.focus < 10.0 else "%d m" % roundi(o.focus)) if o.focus < 40.0 else "far away")
		words.append(Gear.spoken(G.snap.secs(who))); var t := "   ".join(words); while f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x > size.x - 20.0 and words.size() > 2: words.remove_at(0); t = "   ".join(words)
		var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x; var at := Vector2((size.x - w) / 2.0, y); shot.draw_string_outline(f, at, t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, 7, Color(UI.INK, 0.85)); shot.draw_string(f, at, t, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, Color("fff3df"))
	if _tex == null or _age > 6.0: return
	# the print: it slides in at the corner, and a picture from the instant camera takes its time to wake up
	var s := _tex.get_size(); var sq := s.x / s.y < 1.2; var h := size.y * 0.30; var pic := Vector2(h * s.x / s.y, h); var rim := h * (0.055 if not _slow else 0.065); var foot := rim * (1.9 if not _slow else 4.2); var all := pic + Vector2(rim * 2.0, rim + foot); var in_ := smoothstep(0.0, 0.35, _age) * smoothstep(6.0, 5.5, _age)
	var p := Vector2(size.x - all.x - 16.0, size.y - (all.y + 16.0) * in_); shot.draw_rect(Rect2(p + Vector2(4, 5), all), Color(0, 0, 0, 0.30)); shot.draw_rect(Rect2(p, all), Color("f7f3ea")); var wake := smoothstep(0.4, 4.6 if _slow else 1.3, _age)
	shot.draw_rect(Rect2(p + Vector2(rim, rim), pic), Color("5f7370") if _slow else Color("1a171c")); shot.draw_texture_rect(_tex, Rect2(p + Vector2(rim, rim), pic), false, Color(1, 1, 1, wake))
	var fs := clampi(roundi(h * 0.072), 11, 20); if _line != "": shot.draw_string(G.ui.font(500), p + Vector2(rim, rim + h + foot * 0.5 + fs * 0.36), _line, HORIZONTAL_ALIGNMENT_LEFT, pic.x, fs, UI.INK)
