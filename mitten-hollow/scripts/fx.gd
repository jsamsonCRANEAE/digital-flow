class_name Fx
extends MultiMeshInstance3D
## One pool of tiny billboards for powder, clumps, breath, smoke, hearts, sparkles and notes.

enum { POWDER, CLUMP, HEART, SPARK, SMOKE, NOTE, RING, FLY }
const MAX := 900
var pos := PackedVector3Array(); var vel := PackedVector3Array()
var life := PackedFloat32Array(); var span := PackedFloat32Array(); var sz := PackedFloat32Array(); var grow := PackedFloat32Array()
var grav := PackedFloat32Array(); var drag := PackedFloat32Array(); var kind := PackedInt32Array(); var rot := PackedFloat32Array(); var col := PackedColorArray()
var head := 0

func _ready() -> void:
	for a in [pos, vel, life, span, sz, grow, grav, drag, kind, rot, col]: a.resize(MAX)
	life.fill(0.0)
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true; multimesh.use_custom_data = true
	var q := QuadMesh.new(); q.size = Vector2.ONE
	multimesh.mesh = q
	multimesh.instance_count = MAX
	multimesh.visible_instance_count = 0
	var m := ShaderMaterial.new(); m.shader = preload("res://shaders/puff.gdshader"); m.render_priority = 2
	material_override = m
	cast_shadow = SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3(-200, -50, -600), Vector3(400, 300, 2800))      # from the mountain to the other place

func emit(k: int, p: Vector3, v: Vector3, lf: float, s: float, g := 0.0, dr := 1.0, gr := 0.0, c := Color.WHITE) -> void:
	var i := head
	head = (head + 1) % MAX
	pos[i] = p; vel[i] = v; life[i] = lf; span[i] = lf; sz[i] = s; grow[i] = gr; grav[i] = g; drag[i] = dr; kind[i] = k; col[i] = c
	rot[i] = randf() * TAU if k == POWDER or k == SMOKE or k == CLUMP else randf_range(-0.3, 0.3)

static func rnd(s := 1.0) -> Vector3: return Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * s

func burst(p: Vector3, n: Vector3, power := 1.0) -> void:
	if Stuff.burst(p, n, power): return
	for i in int(9 * power): emit(CLUMP, p + rnd(0.08), n * randf_range(0.6, 2.4) + rnd(1.9) * power + Vector3.UP * randf_range(0.5, 2.0), randf_range(0.45, 0.9), randf_range(0.04, 0.11) * power, 9.0, 0.6)
	for i in int(8 * power): emit(POWDER, p + rnd(0.1), n * randf_range(0.3, 1.4) + rnd(1.0) + Vector3.UP * 0.4, randf_range(0.5, 1.1), randf_range(0.3, 0.6) * power, 0.9, 2.4, 0.8, Color(1, 1, 1, 0.8))

func kick(p: Vector3, v: Vector3, n := 2, s := 0.16) -> void:
	if not G.season.snow(p.x, p.z): G.season.kick(p, v, n); return
	for i in n: emit(POWDER, p + rnd(0.07), v * 0.25 + rnd(0.45) + Vector3.UP * randf_range(0.3, 0.9), randf_range(0.3, 0.6), s * randf_range(0.7, 1.4), 2.0, 2.0, 0.35, Color(1, 1, 1, 0.55))

func hearts(p: Vector3, n := 5) -> void:
	for i in n: emit(HEART, p + rnd(0.25), Vector3(randf_range(-0.4, 0.4), randf_range(0.6, 1.2), randf_range(-0.4, 0.4)), randf_range(1.0, 1.7), randf_range(0.13, 0.2), -0.1, 1.0, 0.0, Color(0.98, 0.42, 0.50))

func sparkle(p: Vector3, n := 14, c := Color(1, 0.88, 0.55)) -> void:
	for i in n: emit(SPARK, p + rnd(0.2), rnd(1.6) + Vector3.UP * 1.2, randf_range(0.6, 1.3), randf_range(0.08, 0.2), 1.2, 1.6, 0.0, c)

func _process(dt: float) -> void:
	var k := 0
	dt = minf(dt, 0.05)
	for i in MAX:
		if life[i] <= 0.0: continue
		life[i] -= dt
		if life[i] <= 0.0: continue
		var v := vel[i]
		v *= maxf(0.0, 1.0 - drag[i] * dt); v.y -= grav[i] * dt
		vel[i] = v
		var p := pos[i] + v * dt
		pos[i] = p
		var t := 1.0 - life[i] / span[i]
		var s := sz[i] + grow[i] * t
		if kind[i] == HEART: s *= smoothstep(0.0, 0.15, t); p.x += sin(t * 9.0 + i) * 0.05
		var c := col[i]
		c.a *= smoothstep(1.0, 0.55, t) if kind[i] != SMOKE else smoothstep(1.0, 0.2, t) * smoothstep(0.0, 0.12, t)
		if kind[i] == FLY: c.a = col[i].a * sin(t * PI)
		multimesh.set_instance_transform(k, Transform3D(Basis.from_scale(Vector3(s, s, s)), p))
		multimesh.set_instance_color(k, c)
		multimesh.set_instance_custom_data(k, Color(kind[i], rot[i], 0, 0))
		k += 1
	multimesh.visible_instance_count = k
