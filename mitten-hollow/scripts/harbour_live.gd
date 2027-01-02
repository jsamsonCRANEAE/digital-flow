class_name HarbourLive
extends Node3D
## What moves in the harbour town without anybody touching it: the lamp of the lighthouse, the hands of the clocks, moored boats, swings in the wind, smoke.
## It sits in the Place as things.live. `of` has every single thing by name, so that whoever needs the ferry, a swing or the seesaw can take it over: take("ferry").

const NEAR := 42.0                                 # closer than this everything has its fine cubes; further off the coarse twin stands in
## Small things nobody can make out from further away than this.
const SMALL := {"tufts": 45.0, "bush": 65.0, "bed": 60.0, "tub": 55.0, "coil": 50.0, "nets": 55.0, "crates": 65.0, "pots": 55.0, "deckchair": 60.0, "bollard": 65.0, "floats": 55.0, "oars": 45.0, "castle": 50.0, "bottle": 28.0, "luggage": 55.0, "sundial": 45.0, "hives": 45.0, "winch": 60.0, "ladder": 60.0, "telescope": 60.0, "gangway": 70.0, "hand": 60.0, "bench": 75.0, "barrels": 60.0, "duckhouse": 70.0}
var of := {}                                       # name -> [MeshInstance3D, ...]
var beams: Node3D; var _t := 0.0; var _tick := 0.0; var _puff := 0.0; var _taken := {}; var _rest := {}; var _stacks: Array[Vector3] = []

static func begin(pl: Place) -> void:
	var me := HarbourLive.new(); me.name = "Live"; var l: Array = Harbour.parts(); var k: Array = pl.get_children().filter(func(n: Node) -> bool: return n is MeshInstance3D).slice(Harbour.meshes().size())
	for i in mini(l.size(), k.size()): me._note((l[i][0] as String).trim_prefix("harbour_"), k[i])
	pl.add_child(me); pl.things.live = me; me._light(); me._chimneys(); me._ponds()
func _note(n: String, m: MeshInstance3D) -> void:
	var w := n.rstrip("0123456789").trim_suffix("_") if not n.begins_with("hand") else n
	if n.ends_with("_far"): m.visibility_range_begin = NEAR; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.layers = 1; return
	if SMALL.has(w.rstrip("0123456789").trim_suffix("_")): m.visibility_range_end = SMALL[w.rstrip("0123456789").trim_suffix("_")]
	elif w in Harbour.TWINS or Harbour.HOUSES.has(n): m.visibility_range_end = NEAR
	if not of.has(w): of[w] = []
	of[w].append(m); _rest[m] = m.transform
## From now on somebody else moves it (and gives it back with free_again).
func take(w: String, i := 0) -> MeshInstance3D: var m: MeshInstance3D = of[w][i]; _taken[m] = true; return m
func give_back(m: MeshInstance3D) -> void: _taken.erase(m); m.transform = _rest[m]

func _light() -> void: # two beams, seen in the haze after dusk
	beams = Node3D.new(); beams.position = Harbour.LIGHT + Vector3(0, 12.42 + 0.95, 0); add_child(beams); var V := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array()
	for s in 2: for i in 17: for e in 2: var a := i * TAU / 16.0; var r: float = [0.22, 4.2][e]; V.append(Vector3(cos(a) * r, sin(a) * r * 0.7, [0.5, 58.0][e] * (1 - 2 * s))); U.append(Vector2(float(i) / 16.0, e))
	for s in 2: for i in 16: var q := s * 34 + i * 2; I.append_array([q, q + 1, q + 2, q + 1, q + 3, q + 2])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; var me := ArrayMesh.new(); me.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var mat := ShaderMaterial.new(); mat.shader = load("res://shaders/beam.gdshader"); me.surface_set_material(0, mat); var m := MeshInstance3D.new(); m.mesh = me; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; beams.add_child(m); beams.visible = false
func _ponds() -> void: # still water: the duck pond, the tide pools
	var mat := ShaderMaterial.new(); mat.shader = load("res://shaders/pond.gdshader")
	for q: Array in Harbour.waters(): var m := MeshInstance3D.new(); var d := PlaneMesh.new(); d.size = Vector2.ONE * q[1] * 2.3; m.mesh = d; m.material_override = mat; m.position = q[0]; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)
func _chimneys() -> void:
	for id: String in ["inn", "chowder", "bakery", "wool", "cottage"]:
		var h: Array = Harbour.HOUSES[id]; var W: float = h[2]; var D := Harbour.DEEP * 0.5; var E: float = 0.3 + h[3] * Harbour.FLOOR; var kind: String = HarbourBuild.STYLE[id][3]
		_stacks.append(Harbour.house(id) * (Vector3(-W + 0.75, E + 3.6, -0.5) if kind in ["side", "thatch"] else Vector3(W * 0.55 * (1.0 if W > 2.9 else -1.0), E + 3.6, -D * 0.35)))

func _process(dt: float) -> void:
	_t += dt; _tick -= dt; var here := G.eyes().any(func(c: Camera3D) -> bool: return c.is_inside_tree() and c.global_position.z > Places.FAR); if not here: return
	# the light goes round: once in nine seconds, whenever the sun is low
	var dark := smoothstep(0.25, 0.7, G.world.night); var turn := _t * TAU / 9.0; for m: MeshInstance3D in of.get("lens", []): if not _taken.has(m): m.rotation.y = turn
	beams.visible = dark > 0.01; beams.rotation.y = turn; if beams.visible: ((beams.get_child(0) as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("strong", dark)
	for w: String in Harbour.MOORED: for m: MeshInstance3D in of.get(w, []): # boats on their ropes
		var r: Transform3D = _rest[m]; if _taken.has(m) or r.origin.y > 0.1: continue      # not the ones on the sand
		var ph := r.origin.x * 0.7 + r.origin.z; m.transform = r * Transform3D(Basis(Vector3.BACK, sin(_t * 0.9 + ph) * 0.028) * Basis(Vector3.RIGHT, sin(_t * 0.7 + ph * 1.3) * 0.014), Vector3(0, sin(_t * 1.1 + ph) * 0.045, 0))
	for m: MeshInstance3D in of.get("swing", []): if not _taken.has(m): m.transform = (_rest[m] as Transform3D) * Transform3D(Basis(Vector3.RIGHT, sin(_t * 2.2 + m.position.x) * 0.045), Vector3.ZERO)
	for m: MeshInstance3D in of.get("seesaw", []): if not _taken.has(m): m.transform = (_rest[m] as Transform3D) * Transform3D(Basis(Vector3.BACK, 0.27), Vector3.ZERO)
	if _tick < 0.0: # the same time as by the clock of the railway
		_tick = 0.5; var hour := fposmod(Station.hour(), 12.0); for long in 2: for m: MeshInstance3D in of.get("hand_%d" % long, []): m.transform = (_rest[m] as Transform3D) * Transform3D(Basis(Vector3.BACK, -(hour * TAU if long else hour * TAU / 12.0)), Vector3.ZERO)
	_puff -= dt; if _puff < 0.0:
		_puff = 0.45; for c in _stacks: var p: Vector3 = (get_parent() as Place).O + c; if G.eye_far(p) < 90.0: G.fx.emit(Fx.SMOKE, p, Vector3(0.25 + randf() * 0.2, 0.7, 0.15), 4.5, 0.30, -0.02, 0.12, 1.6, Color(0.92, 0.92, 0.96, 0.34))
