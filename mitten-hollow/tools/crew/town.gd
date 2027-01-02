extends RefCounted
## The harbour town: harbour.gd (the map) and harbour_build.gd (the models), on a stage of their own.
## groups: town_map town_walk town_trap town_things town_time
var T: Node

const COL := [Color("8f8c93"), Color("b3aeaa"), Color("e8cf98"), Color("7ea356"), Color("a87a4c"), Color("a87a4c"), Color("c9b48a"), Color("77706c"), Color("2f5f74"), Color("c8c2ba")]
func out(f: String) -> String: return OS.get_user_data_dir().path_join(f)

func t_town_map() -> void: # the ground from above, as a map: north is up
	var t0 := Time.get_ticks_msec(); WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(func(_i: int) -> void: Harbour.survey(), 3)); print("    surveyed in %d ms" % (Time.get_ticks_msec() - t0))
	var im := Image.create(1024, 1024, false, Image.FORMAT_RGB8); var n := Harbour.N
	for j in 1024: for i in 1024:
		var k := (j / 2) * n + i / 2; var x := -64.0 + (i + 0.5) / 8.0; var z := -64.0 + (j + 0.5) / 8.0; var h: float = Harbour._h[k]; var c: Color = COL[Harbour._m[k]]
		c = c.darkened(clampf((Harbour._gx[k] + Harbour._gz[k]) * 0.35, 0.0, 0.5)).lightened(clampf(h * 0.03, 0.0, 0.4)) if h > 0.0 else c.lerp(Color("2b6c8f"), 0.5)
		if (i / 2) > 0 and absf(h - Harbour._h[k - 1]) > 0.35 or k >= n and absf(h - Harbour._h[k - n]) > 0.35: c = c.darkened(0.6)
		if absf(Harbour.room(x, z)) < 0.12: c = Color.RED
		if i % 80 == 32 and j % 8 < 4 or j % 80 == 32 and i % 8 < 4: c = c.lerp(Color.BLACK, 0.3)
		im.set_pixel(i, j, c)
	for id: String in Harbour.HOUSES:
		var xf := Harbour.house(id); var w: float = Harbour.HOUSES[id][2]
		for a in 60: for q: Vector3 in [Vector3(lerpf(-w, w, a / 59.0), 0, 2.875), Vector3(lerpf(-w, w, a / 59.0), 0, -2.875), Vector3(w, 0, lerpf(-2.875, 2.875, a / 59.0)), Vector3(-w, 0, lerpf(-2.875, 2.875, a / 59.0))]: var p := xf * q; im.set_pixel(int((p.x + 64.0) * 8.0), int((p.z + 64.0) * 8.0), Color.BLUE)
	im.save_png(out("map.png")); T.ok(Harbour.known(), "the map is drawn")

# ---------------------------------------------------------------- pictures
const SEA := """shader_type spatial;
#include "res://shaders/matter.gdshaderinc"
varying vec3 wp0;
void vertex() { wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() { // only a stage: a plain sheet that shows the sky, the town and a little of the bottom
	float dist = length(VERTEX); float ts = texel_for(0.0625, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y); vec3 N = vec3(0.0, 1.0, 0.0); vec3 sp = face_snap(wp0, N, ts); float b = grain(face_px(sp, N, ts)); vec2 p = sp.xz - vec2(0.0, 2048.0);
	float far = 1.0 - smoothstep(20.0, 160.0, dist); vec2 w = vec2(nz(p * 0.07), nz2(p * 0.05 + 0.3)) - 0.5; vec3 n = normalize(vec3(w.x * 0.35 * far, 1.0, w.y * 0.35 * far)); vec3 V = normalize(wp0 - CAMERA_POSITION_WORLD); vec3 R = reflect(V, n); R.y = abs(R.y);
	float fr = 0.04 + 0.96 * pow(1.0 - clamp(-dot(V, n), 0.0, 1.0), 5.0); vec3 seen = rt_sky(R); int id; vec3 hn; float t = dist < 90.0 ? rt_trace(sp + N * 0.05, R, 60.0, 60, id, hn) : -1.0; if (t > 0.0) { seen = rt_hit_light(sp + R * t, hn, id, b); }
	ALBEDO = vec3(0.0); ROUGHNESS = 1.0; SPECULAR = 0.0; IRRADIANCE = vec4(0.0, 0.0, 0.0, 1.0); EMISSION = mix(vec3(0.035, 0.115, 0.135) * (g_ambient.rgb * 0.8 + g_sun.rgb * 0.35), seen, fr) + g_sun.rgb * pow(max(dot(R, g_sun_dir), 0.0), 300.0) * 2.0 * far; ALPHA = clamp(0.55 + fr, 0.0, 1.0);
}"""
func stage(tod := 0.24) -> void:
	T.fresh(); T.play(); G.main.photo = true; G.ui.hud.visible = false; G.world.air = {"name": "", "flakes": 0.0, "swell": 0.0, "cloud": 0.0, "blue": 0.35, "wind": 0.0, "mist": 0.05, "near": 90.0, "far": 620.0, "big": 1.0, "warm": 1.0}; G.places.call_for("harbour")
	for i in 4000: if not G.places.ready_("harbour"): await T.frames(1)
	G.world.set_time(tod); G.cfg.time = 0; var m := MeshInstance3D.new(); var q := PlaneMesh.new(); q.size = Vector2(900, 700); m.mesh = q; var s := Shader.new(); s.code = SEA; var mat := ShaderMaterial.new(); mat.shader = s; m.material_override = mat; m.position = Vector3(0, 0, -290); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; G.places.away.add_child(m); G.places.arrive(G.player, [Harbour.at(0.0, 42.0), 0.0]); await T.sim(0.2)
## An eye anywhere in the town, looking at something.
func eye(a: Vector3, b: Vector3, fov := 55.0) -> void:
	var o := G.places.away.O; G.main.state = "x"; await T.frames(2); G.cam.fov = fov; G.cam.global_transform = Transform3D(Basis(), a + o).looking_at(b + o); await T.sim(0.3); await T.frames(8); G.cam.global_transform = Transform3D(Basis(), a + o).looking_at(b + o); await T.frames(3)
func s_town_over() -> void: await stage(); await eye(Vector3(-34, 27, -42), Vector3(4, 2, 18), 52.0)
func s_town_over2() -> void: await stage(0.28); await eye(Vector3(60, 24, -38), Vector3(8, 0, 10), 55.0)
func s_town_front() -> void: await stage(); await eye(Vector3(3, 5.5, -22), Vector3(1, 7.0, 20), 62.0)
func s_town_quay() -> void: await stage(); await eye(Vector3(-16.5, 3.2, 4.9), Vector3(6, 3.2, 3.0), 60.0)
func s_town_market() -> void: await stage(); await eye(Vector3(5.5, 2.9, 7.2), Vector3(12.0, 2.3, 0.5), 60.0)
func s_town_up() -> void: await stage(); await eye(Vector3(-16.6, 2.9, 1.5), Vector3(-15.8, 6.0, 15), 62.0)
func s_town_down() -> void: await stage(); await eye(Vector3(-0.3, 11.2, 44.0), Vector3(2.5, 3.5, 0), 60.0)
func s_town_middle() -> void: await stage(); await eye(Vector3(-12, 5.6, 16.2), Vector3(12, 5.6, 18.5), 62.0)
func s_town_top() -> void: await stage(); await eye(Vector3(3.5, 8.3, 28.6), Vector3(-16, 8.6, 33.0), 62.0)
func s_town_arch() -> void: await stage(); await eye(Vector3(17.0, 2.9, 0.6), Vector3(16.1, 5.0, 14), 60.0)
func s_town_station() -> void: await stage(); await eye(Vector3(-9.5, 10.9, 39.9), Vector3(2, 11.6, 47), 65.0)
func s_town_platform() -> void: await stage(); await eye(Vector3(-13, 10.4, 52.3), Vector3(6, 10.2, 50.2), 62.0)
func s_town_mole() -> void: await stage(); await eye(Vector3(29.6, 3.5, -10), Vector3(38, 7.5, -50), 55.0)
func s_town_light() -> void: await stage(0.30); await eye(Vector3(31.0, 4.5, -33.5), Vector3(41.5, 9.5, -50), 62.0)
func s_town_park() -> void: await stage(); await eye(Vector3(55.5, 7.6, 27.5), Vector3(41, 4.2, 14), 62.0)
func s_town_view() -> void: await stage(); await eye(Vector3(42.0, 7.4, 17.5), Vector3(51, 5.2, 4), 60.0)
func s_town_beach() -> void: await stage(); await eye(Vector3(-27.5, 3.4, -4.5), Vector3(-50, 1.2, 0), 62.0)
func s_town_pools() -> void: await stage(); await eye(Vector3(-50.5, 2.4, -10), Vector3(-60, 0.6, -12), 60.0)
func s_town_garden() -> void: await stage(); await eye(Vector3(24.3, 8.2, 29.6), Vector3(23.7, 7.0, 36), 62.0)
func s_town_harbour() -> void: await stage(); await eye(Vector3(-5, 4.0, -31), Vector3(-2, 3.5, 6), 62.0)
func s_town_nquay() -> void: await stage(0.64); G.cfg.time = 3; await eye(Vector3(-16.5, 3.2, 4.9), Vector3(6, 3.2, 3.0), 60.0)
func s_town_nfront() -> void: await stage(0.64); G.cfg.time = 3; await eye(Vector3(6, 5.5, -24), Vector3(0, 7.0, 20), 62.0)
func s_town_ndown() -> void: await stage(0.64); G.cfg.time = 3; await eye(Vector3(-0.3, 11.2, 44.0), Vector3(2.5, 3.5, 0), 60.0)
func s_town_dusk() -> void: await stage(0.385); await eye(Vector3(-34, 20, -36), Vector3(6, 2, 16), 52.0)
func s_town_dmiddle() -> void: await stage(0.40); await eye(Vector3(-12, 5.6, 16.2), Vector3(12, 5.6, 18.5), 62.0)
## As the players see it: the camera behind a child.
func s_town_walk() -> void: await stage(); var p := G.player; G.places.arrive(p, [Harbour.at(-0.5, 40.9), 0.0]); p.cam_pitch = -0.12; await T.sim(1.0); await T.frames(6)
func s_town_child() -> void: await stage(); var p := G.player; G.places.arrive(p, [Harbour.at(-9.5, 6.4), 0.0]); p.cam_yaw = -PI / 2 + 0.15; p.yaw = p.cam_yaw; p.cam_pitch = -0.08; await T.sim(1.0); await T.frames(6)
