class_name Telly
extends Node3D
## The big screen in the living room. It has channels of its own that need nothing at all, and what it shows lights up the room.

const W := 2.90; const H := 1.63      # sixteen to nine
const OWN := [["Fireplace", "A second fire. This one needs no logs."], ["Fish", "They swim. That's the whole story."], ["Night train", "Out of the window, through the snow."], ["Snowfall", "Like outside, but slower."]]
var on := false; var show_ := 0; var power := 0.0; var glow := Color("ffb060"); var _t := 0.0; var _m: MeshInstance3D; var _mat: ShaderMaterial; var _ask := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; _m = MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(W, H); _m.mesh = q; _m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _mat = ShaderMaterial.new(); _mat.shader = preload("res://shaders/telly.gdshader"); _mat.set_shader_parameter("noise_tex", G.noise_tex); _m.material_override = _mat; add_child(_m); _look()
func watched() -> bool: return G.players.any(func(p: Player) -> bool: return House.here(p))
func turn(to: int) -> void: on = to >= 0; if on: show_ = to; G.sfx.play("click" if G.sfx.bank.has("click") else "clink", global_position, -10.0, 1.4 if on else 0.9); _look()
func _look() -> void: _mat.set_shader_parameter("show", show_ if on else -1)
func _process(dt: float) -> void:
	_t += dt; power = move_toward(power, 1.0 if on else 0.0, dt * 3.0); _mat.set_shader_parameter("power", power); if not on: return
	var c: Color = [Color("ff9040"), Color("3f8fd0"), Color("5a6fb8"), Color("9fb4e8")][show_]; glow = c * (1.0 + 0.12 * sin(_t * [9.0, 0.7, 1.3, 0.5][show_]) + 0.08 * sin(_t * [15.7, 1.9, 4.1, 0.9][show_]))
## One button, whether you stand in front of it or sit on the couch.
func offer(p: Player) -> Array: return ["interact", "The TV" if on else "Turn on the TV", G.main.hold.bind(p, page)]
func page() -> void:
	var ui := G.ui; var v := ui._open("telly", Control.PRESET_CENTER, Vector2.ZERO, 520); v.add_child(ui.label("What's on?", 30, UI.ROSE, 700)); var first: Button
	for i in OWN.size(): var c := VBoxContainer.new(); c.add_theme_constant_override("separation", 0); v.add_child(c); var b := ui.button(OWN[i][0], func() -> void: turn(i); G.main.resume(), on and show_ == i, 20); c.add_child(b); c.add_child(ui.label(OWN[i][1], 15, UI.MUTE.darkened(0.1), 500)); if first == null or on and show_ == i: first = b
	if on: v.add_child(ui.button("Turn it off", func() -> void: turn(-1); G.main.resume()))
	v.add_child(ui.button("Back", G.main.resume, true)); ui._back = G.main.resume; ui._focus(first)
