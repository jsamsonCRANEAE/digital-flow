extends RefCounted
## The seasons: season.gd, and the shaders that ask it.
var T: Node

# ---------------------------------------------------------------- pictures
## Where the camera stands for the pictures that are compared: [from, to, lens, time of day].
const VIEWS := {
	"green": [Vector3(9.5, 2.6, 11.5), Vector3(-1.5, 0.9, -2.0), 55.0, 0.10], "pond": [Vector3(-22.5, 2.6, 13.5), Vector3(-36.5, -1.0, -1.0), 58.0, 0.14], "foot": [Vector3(33.0, 4.2, -33.0), Vector3(36.0, 5.5, -72.0), 58.0, 0.08],
	"roof": [Vector3(5.6, 5.2, 11.4), Vector3(1.0, 3.2, 18.4), 48.0, 0.10], "close": [Vector3(6.0, 1.3, 8.0), Vector3(4.2, 0.0, 5.0), 50.0, 0.10], "lane": [Vector3(21.5, 2.6, 37.2), Vector3(40.0, 1.4, 35.5), 60.0, 0.12], "bighill": [Vector3(-4.0, 3.2, -6.0), Vector3(4.0, 7.0, -40.0), 60.0, 0.06],
	"dusk": [Vector3(-10.5, 2.6, 13.5), Vector3(2.0, 1.2, 0.0), 58.0, 0.37], "night": [Vector3(9.0, 2.6, 10.5), Vector3(-2.0, 1.4, -3.0), 58.0, 0.64], "air": [Vector3(26.0, 27.0, 44.0), Vector3(-6.0, 0.0, -6.0), 60.0, 0.12], "top": [Vector3(30.0, 84.0, -470.0), Vector3(14.0, 0.0, -30.0), 50.0, 0.12],
}
## Nobody moves, nothing falls, nothing flickers: two pictures of the same thing are the same to the last dot.
func _still() -> void:
	T.play(); G.main.state = "x"; G.main.photo = true; G.ui.hud.visible = false; G.world.flake_mat.set_shader_parameter("amount", 0.0); G.world.set_process(false); G.world.flicker = 1.0; G.near.set_process(false); G.near.flakes.visible = false; G.cfg.time = 1
	G.trails.fresh(); G.fx.visible = false; G.rays.set_process(false)
	for k: Node3D in G.kids + [G.dog, G.cat, G.uni, G.dragon, G.santa]: if k: k.visible = false; k.process_mode = Node.PROCESS_MODE_DISABLED
	for k: Node3D in G.main.keepers.values(): k.visible = false; k.process_mode = Node.PROCESS_MODE_DISABLED
	for i in 32: G.rays._dyn_im.set_pixel(i, 0, Color(0, 0, 0, 0))
	G.rays.dyn.update(G.rays._dyn_im)
func _view(n: String) -> void:
	var q: Array = VIEWS[n]; G.cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; G.cam.fov = q[2]; G.cam.global_transform = Transform3D(Basis(), q[0]).looking_at(q[1]); G.world.night_over(); G.world.set_time(q[3])
	var L: Array = G.world.lamps; var k := lerpf(0.30, 1.9, smoothstep(0.0, 0.7, G.world.night))      # as rays.gd does, without the flicker
	for i in mini(L.size(), 128): var o: Dictionary = L[i]; var e: float = o.e * (1.0 if o.has("own") else k if not o.has("fire") else 1.0 + 1.1 * G.world.night); var c: Color = o.col.srgb_to_linear(); G.rays._lamp_im.set_pixel(i, 0, Color(o.p.x, o.p.y, o.p.z, o.r)); G.rays._lamp_im.set_pixel(i, 1, Color(c.r * e, c.g * e, c.b * e, 1))
	G.rays.lampt.update(G.rays._lamp_im)
func _shot(n: String, as_: String) -> void: _view(n); T._cap(false); await T.frames(3); await T.snap(as_); T._cap(true)
func _list(d: String) -> PackedStringArray:
	for a: String in T.args: if a.begins_with("--views="): return a.substr(8).split(",")
	return d.split(",")
func s_keep() -> void: # winter, to lay beside winter from before the seasons
	_still(); await T.wait(0.5); var tag := "keep"
	for a: String in T.args: if a.begins_with("--tag="): tag = a.substr(6)
	for n in _list("green,pond,foot,roof,close,lane,bighill,dusk,night"): await _shot(n, "%s_%s" % [tag, n])
	_view("green")
func s_thaw() -> void: # the same places, in any season: --season=spring --tag=x --views=a,b
	_still(); var tag := "thaw"; var s := "spring"
	for a: String in T.args: if a.begins_with("--tag="): tag = a.substr(6)
	for a: String in T.args: if a.begins_with("--season="): s = a.substr(9)
	var t0 := Time.get_ticks_usec(); G.season.restore(s); print("    drawn in %.0f ms" % ((Time.get_ticks_usec() - t0) / 1000.0)); G.season.place.get_image().save_png(T.out.path_join("place.png"))
	await T.wait(0.5)
	for n in _list("green,pond,foot,roof,close,lane,bighill,dusk,night"): await _shot(n, "%s_%s" % [tag, n])
func s_fseasoncost() -> void: # what a picture costs in winter and in spring, the same views by turns (`f`: no picture, only numbers). Here a processor draws it
	_still(); await T.wait(0.5); var tiers := {"Light": Vector4(0, 0, 0, 0), "Medium": Vector4(2, 1, 0, 0), "High": Vector4(4, 2, 1, 0)}; T._cap(false)
	G.season.set_(1); G.season.set_(0)
	for q: String in tiers:
		G.rays.set_tier(tiers[q]); G.world.shadow_everything(G.rays.tier.y < 0.5); var sum := [0.0, 0.0]
		for v: String in _list("green,close,pond,foot,lane,air"):
			var best := [INF, INF]
			for k in 6:
				G.season.set_(k % 2); _view(v); await T.frames(2); var t0 := Time.get_ticks_usec(); await T.frames(2); best[k % 2] = minf(best[k % 2], (Time.get_ticks_usec() - t0) / 2000.0)
			sum[0] += best[0]; sum[1] += best[1]; print("    %s %s: winter %.0f ms, spring %.0f ms (%+.0f %%)" % [q, v, best[0], best[1], (best[1] / best[0] - 1.0) * 100.0])
		print("    %s, all: %+.1f %%" % [q, (sum[1] / sum[0] - 1.0) * 100.0])
