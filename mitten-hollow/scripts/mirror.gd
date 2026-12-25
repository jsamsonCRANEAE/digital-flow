class_name Mirror
extends Node
## The planar reflection. A second camera stands under the ice, exactly as far down as you are up, and draws everyone who moves (and lamps,
## flags, fences and reeds) a second time. The still world is traced by rays instead, so this second drawing stays small.
## Shaders know they are drawing the twin because its camera sees layer 2 only; see twin_hidden() in shaders/matter.gdshaderinc.

const SHARE := 0.5               # its size, as a share of the real picture
var port: SubViewport; var eye: Camera3D; var live := false

func setup() -> void:
	process_priority = 70; process_mode = Node.PROCESS_MODE_ALWAYS     # after the camera has moved
	port = SubViewport.new(); port.transparent_bg = true; port.handle_input_locally = false; port.gui_disable_input = true; port.positional_shadow_atlas_size = 0
	port.render_target_update_mode = SubViewport.UPDATE_DISABLED; port.size = Vector2i(16, 16); add_child(port)
	eye = Camera3D.new(); eye.cull_mask = 2; eye.near = 0.1; eye.far = 70.0; eye.compositor = Compositor.new()       # an empty one: no motion blur or mist in here
	var env := Environment.new(); env.background_mode = Environment.BG_COLOR; env.background_color = Color(0, 0, 0, 0); env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	eye.environment = env; port.add_child(eye); eye.current = true
	G.world.ice_mat.set_shader_parameter("twin", port.get_texture())

## Same place, same way round, but upside down below the ice. Left and right change over, which the ice shader puts back.
static func under(t: Transform3D) -> Transform3D:
	var b := t.basis; var flip := func(v: Vector3) -> Vector3: return Vector3(v.x, -v.y, v.z)
	return Transform3D(Basis(-flip.call(b.x), flip.call(b.y), flip.call(b.z)), Vector3(t.origin.x, 2.0 * World.ICE_Y - t.origin.y, t.origin.z))

func wanted() -> bool:
	if not G.rays.fancy or not G.rays.ready_ok or G.pace.shown < 2 or not (Words.on(Words.MIRROR) or G.words.showing == Words.MIRROR): return false
	if G.split.on or Bench.on and Bench.me.ports.size() > 0: return false      # two to four views are enough drawing; the rays still show everyone in the ice
	var c := G.cam; if c == null or not c.is_inside_tree() or c.global_position.y < World.ICE_Y + 0.05: return false
	if Vector2(c.global_position.x + 36.0, c.global_position.z - 2.0).length() > 52.0: return false
	for i in 13: # is any of the ice in the picture?
		var a := i * TAU / 12.0; var r := 0.0 if i == 12 else 1.0; if c.is_position_in_frustum(Vector3(-36.0 + cos(a) * 12.5 * r, World.ICE_Y, 2.0 + sin(a) * 9.0 * r)): return true
	return Vector2((c.global_position.x + 36.0) / 14.0, (c.global_position.z - 2.0) / 10.5).length() < 1.05

func _process(_dt: float) -> void:
	var on := wanted()
	if on != live:
		live = on; port.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
		G.world.ice_mat.set_shader_parameter("twin_on", 1.0 if on else 0.0)
	if not on: return
	var vp := get_viewport(); var sz := Vector2i((vp.get_visible_rect().size * vp.scaling_3d_scale * SHARE).max(Vector2(64, 36))); var real := Vector2i(Vector2(DisplayServer.window_get_size()) * vp.scaling_3d_scale * SHARE).max(Vector2i(64, 36))
	if G.main.bot: real = sz
	if port.size != real: port.size = real
	if port.world_3d != vp.world_3d: port.world_3d = vp.world_3d
	var c := G.cam; eye.global_transform = under(c.global_transform); eye.fov = c.fov; eye.keep_aspect = c.keep_aspect
