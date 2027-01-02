class_name Grocery
extends Node3D
## The Full Basket from the inside: where you can walk, the door, the light, and what the two buttons do where you stand. What it looks like is in
## grocery_build.gd, what lies where in stock.gd, what you carry in basket.gd, the warm corner in hotcorner.gd, and who comes in in shopper.gd.
## Like your home and the railway carriage it is a room inside a hill (house.gd). Anybody may be in here while the others are somewhere else.

const O := Vector3(-54.0, 0.0, -63.0); const CARVE := AABB(Vector3(-60.25, 0.0, -67.75), Vector3(12.5, 3.5, 9.5))      # where it is, and the hole in the hill for the light grid. The same numbers are in rt.gdshaderinc and make_grid.py
const X := GroceryBuild.X; const Z := GroceryBuild.Z; const SHOP := "grocer"; const LAYER := 16
## What stands in the way: from x to x, from z to z, how high.
const SOLID := [[0.91, 5.70, 3.44, 4.5, 1.15], [1.35, 3.75, 1.15, 2.10, 0.95], [4.98, 6.0, 0.02, 3.19, 1.45], [-0.20, 3.44, -4.5, -4.08, 3.0], [0.66, 3.44, -1.80, -0.93, 1.13], [5.36, 6.0, -1.52, 0.12, 1.70], [5.26, 6.0, -3.16, -1.64, 1.86], [3.60, 6.0, -4.5, -3.68, 0.95],
	[-4.78, -3.86, -1.93, 1.53, 0.90], [-4.74, -4.18, -1.93, 0.05, 1.54], [-6.0, -5.44, -1.86, 1.58, 1.72], [-3.34, -0.26, -3.08, -2.36, 0.90], [-4.10, -0.70, -4.5, -4.12, 2.7], [-5.85, -3.10, 3.98, 4.5, 0.44], [-5.58, -3.27, 2.84, 3.22, 0.73], [-2.94, -2.36, 4.02, 4.5, 0.9],
	[-5.28, -4.92, 2.30, 2.66, 0.43], [-4.60, -4.24, 2.30, 2.66, 0.43], [-3.92, -3.56, 2.30, 2.66, 0.43], [3.75, 3.84, 1.48, 1.76, 0.6]]
## Somewhere to sit: the place, which way you look, and what the button says.
const SEATS := [[Vector3(-5.10, 0.02, 2.48), Vector3.BACK, "Sit on the stool"], [Vector3(-4.42, 0.02, 2.48), Vector3.BACK, "Sit on the stool"], [Vector3(-3.74, 0.02, 2.48), Vector3.BACK, "Sit on the stool"], [Vector3(-5.38, 0.02, 4.20), Vector3.FORWARD, "Sit in the window"], [Vector3(-4.47, 0.02, 4.20), Vector3.FORWARD, "Sit in the window"], [Vector3(-3.56, 0.02, 4.20), Vector3.FORWARD, "Sit in the window"]]
const MATS := [Vector3(-2.35, 0, 3.55), Vector3(-0.75, 0, 3.75), Vector3(-0.45, 0, 3.40), Vector3(-2.65, 0, 3.20), Vector3(-0.90, 0, 3.25), Vector3(-2.35, 0, 3.10)]      # where somebody with paws waits for you

var still: Node3D; var barley: Clerk; var millet: Clerk; var carry := Basket.new(self); var warm := HotCorner.new(self); var folk := Shoppers.new(self); var last := {}; var _made_ := {}; var net := AStarGrid2D.new()
var been := false; var spots: Array[Stock.Spot] = []; var heaps := {}      # what lies where; and one heap of cubes for each kind of thing: id -> MultiMeshInstance3D
var _lamps := {}; var _all: Array[Node3D] = []; var _build := 0; var _wet := -9.0; var _begun := false; var _season := -1; var _t := 0.0; var _panes: Array[MeshInstance3D] = []; var _street: ShaderMaterial; var _door: Node3D; var _bell: Node3D; var _ring := 0.0; var _open := 0.0; var _chalk: MeshInstance3D; var _folk := 0.0; var _mist := 0.0; var _stray := 0.0

# ---------------------------------------------------------------- where is what
static func has(x: float, z: float) -> bool: return z < -58.3 and x < -47.8 and x > -60.2 and z > -67.7
static func here(k: Node3D) -> bool: return has(k.position.x, k.position.z)
static func push_out(p: Vector3, r: float) -> Vector3:
	var q := p - O
	for turn in 3:
		for s: Array in SOLID:
			if q.y >= s[4] - 0.08: continue
			var c := Vector2(clampf(q.x, s[0], s[1]), clampf(q.z, s[2], s[3])); var d := Vector2(q.x, q.z) - c; var l := d.length()
			if l >= r: continue
			if l > 0.001: d = c + d / l * r; q.x = d.x; q.z = d.y
			else: # right inside: out by the shortest way that leads into the room
				var w := [q.x - s[0] if s[0] > -5.9 else 9.0, s[1] - q.x if s[1] < 5.9 else 9.0, q.z - s[2] if s[2] > -4.4 else 9.0, s[3] - q.z if s[3] < 4.4 else 9.0]; var i := w.find(w.min()); if i == 0: q.x = s[0] - r
				elif i == 1: q.x = s[1] + r
				elif i == 2: q.z = s[2] - r
				else: q.z = s[3] + r
		q.x = clampf(q.x, -X + r + 0.04, X - r - 0.04); q.z = clampf(q.z, -Z + r + 0.04, Z - r - 0.06)
	return q + O
## Room for the camera here?
static func clear(p: Vector3) -> bool:
	var q := p - O; if absf(q.x) > X - 0.20 or absf(q.z) > Z - 0.16 or q.y > GroceryBuild.TOP - 0.30 or q.y < 0.22: return false
	for s: Array in SOLID: if q.x > s[0] - 0.12 and q.x < s[1] + 0.12 and q.z > s[2] - 0.12 and q.z < s[3] + 0.12 and q.y < s[4] + 0.12: return false
	return true
static func view(mode: String) -> Vector2: return {"sit": Vector2(3.0, 1.10)}.get(mode, Vector2(3.3, 1.24))
## Out on the Lane, in front of the shop's own door, and which way that looks.
static func porch(i := 0) -> Vector3: var q := Lane.xf(Lane.shop(SHOP)) * Vector3(-1.33 + [0.0, 0.8, -0.7, 0.4][i % 4], 0, Lane.D + 1.55 + 0.35 * (i / 2)); return G.world.at(q.x, q.z)
static func away() -> float: return (Lane.shop(SHOP)[2] as float) + PI
func step_out() -> Vector3: return porch()
func mat(k: Node3D) -> Vector3: var i := 0 if k == G.dog else 1 + G.pets.all.find(k) % (MATS.size() - 1); return O + MATS[i]
func inside() -> Array[Player]: return G.players.filter(func(p: Player) -> bool: return here(p))

# ---------------------------------------------------------------- put together
## Its lamps, before the light grid is laid out. Two of them are the sky in the windows.
static func plan(w: World) -> void:
	for q: Array in [["shop0", GroceryBuild.LAMPS[0] + Vector3(0, -0.10, 0), Color("ffc98e"), 1.4, 7.0], ["shop1", GroceryBuild.LAMPS[1] + Vector3(0, -0.10, 0), Color("ffc98e"), 1.4, 7.0], ["shop2", GroceryBuild.LAMPS[2] + Vector3(0, -0.10, 0), Color("ffc98e"), 1.4, 7.0], ["shop3", GroceryBuild.LAMPS[3] + Vector3(0, -0.10, 0), Color("ffc98e"), 1.4, 6.0],
		["shophot", Vector3(-4.30, 1.60, -0.70), Color("ff9a48"), 1.1, 5.0], ["shopsky", Vector3(3.1, 1.75, 4.2), Color.WHITE, 2.0, 9.0], ["shopsky2", Vector3(-4.3, 1.75, 4.1), Color.WHITE, 1.4, 7.0], ["shopcold", Vector3(4.6, 1.65, -2.9), Color("dcecff"), 0.8, 4.5]]:
		w.lamps.append({"p": O + q[1], "col": q[2], "e": q[3], "r": q[4], "own": true, "id": q[0]})
func _ready() -> void:
	position = O; process_mode = Node.PROCESS_MODE_PAUSABLE; for o: Dictionary in G.world.lamps: if o.has("id"): _lamps[o.id] = o
	_street = ShaderMaterial.new(); _street.shader = preload("res://shaders/street.gdshader"); _street.set_shader_parameter("noise_tex", G.noise_tex); _street.set_shader_parameter("room", O); visible = false
	still = Node3D.new(); add_child(still); still.position = -O      # what stands about in here is hidden with the room
	for n: Node3D in [carry, warm, folk]: G.main.add_child.call_deferred(n)      # what people carry, and the people, go out of the door as well
	for q: Array in GroceryBuild.WINDOWS: _pane(q[0] + Vector3(0, 0, 0.10), Vector2(q[1], q[2]) * 2.0)
	if OS.get_cmdline_user_args().has("--bake") or G.world.baked.has("full_shell"): _room()
func _pane(at: Vector3, size: Vector2) -> MeshInstance3D: var m := MeshInstance3D.new(); var u := QuadMesh.new(); u.size = size; m.mesh = u; m.position = at; m.rotation.y = PI; m.material_override = _street; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m); _panes.append(m); return m
## Everything is made the first time somebody comes near, on spare cores; or it comes with the bake.
func begin() -> void:
	if _begun: return
	_begun = true; _room()
	_door = Node3D.new(); _door.position = Vector3(GroceryBuild.DOOR - 0.5, 0, Z + 0.05); add_child(_door); _soon(_door, func() -> MeshInstance3D: return _leaf().cubes(0.04, G.soft_mat, false)); var u := _pane(Vector3.ZERO, Vector2(0.62, 0.80)); u.reparent(_door, false); u.position = Vector3(0.5, 1.55, 0.035)
	_bell = Node3D.new(); _bell.position = Vector3(GroceryBuild.DOOR + 0.30, 2.36, Z - 0.16); add_child(_bell); _soon(_bell, func() -> MeshInstance3D: return MK.new().of(MK.IRON).tube([Vector3(0, 0.0, 0.14), Vector3(0, 0.06, 0.05), Vector3(0, 0.02, 0.0)], 0.010, GroceryBuild.IRON, 5).of(MK.BRASS).lathe([Vector2(0.055, -0.10), Vector2(0.044, -0.06), Vector2(0.030, -0.02), Vector2(0.001, 0.0)], Transform3D(), GroceryBuild.BRASS, 14).ball(Vector3(0, -0.11, 0), Vector3.ONE * 0.016, GroceryBuild.BRASS, 7).cubes(0.0125, G.soft_mat, false))
	_glass(); stock(); _floor_plan(); barley = _clerk("barley", Vector3(-1.95, 0, -3.56), 0.0); millet = _clerk("millet", Vector3(-5.10, 0, 0.10), -PI / 2); carry.begin(); warm.begin()
## Floor, walls and shelves. From the bake they come right at the start, like every other house; what lies on them has to wait until there is a day.
var _walls := false
func _room() -> void:
	if _walls: return
	_walls = true; var w := G.world
	for q: Array in GroceryBuild.parts():
		if w.baked.has(q[0]) or OS.get_cmdline_user_args().has("--bake"): var mk: MK = q[1].call(); mk.tight = true; _all.append(w.part(q[0], mk, Transform3D(Basis(), O), q[2], q[3])); w.standing = w.standing.filter(func(s: Array) -> bool: return s[0] != _all.back()); _all.back().visible = visible; continue
		_soon(self, func() -> MeshInstance3D: var mk: MK = q[1].call(); mk.tight = true; return mk.cubes(q[2], G.soft_mat, false))
func _clerk(who: String, at: Vector3, y: float) -> Clerk: var c := Clerk.new(); c.shop = self; c.yaw = y + PI; add_child(c); _build += 1; MK.soon(c.make.bind(who, O + at), func() -> void: _build -= 1); c.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; return c
func _soon(to: Node3D, make: Callable) -> void: _build += 1; var m: MeshInstance3D = MK.soon(make, func() -> void: _build -= 1); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; to.add_child(m); if to == self: _all.append(m)
var _built := false
func whole() -> bool: _built = _built or _begun and _build == 0; return _built
static func _leaf() -> MK: # the door, hung on its left side: green, with glass above
	var m := MK.new().of(MK.WOOD); var c := GroceryBuild.GREEN; GroceryBuild._b(m, 0.02, 0.98, 0.02, 1.10, -0.03, 0.03, c, 0.01); GroceryBuild._b(m, 0.12, 0.88, 0.16, 0.94, -0.05, 0.05, c.lightened(0.08), 0.01); GroceryBuild._b(m, 0.02, 0.98, 1.98, 2.10, -0.03, 0.03, c, 0.01)
	for s: float in [0.10, 0.90]: GroceryBuild._b(m, s - 0.09, s + 0.09, 1.0, 2.0, -0.03, 0.03, c, 0.01)
	m.of(MK.BRASS).ball(Vector3(0.90, 1.02, -0.08), Vector3.ONE * 0.035, GroceryBuild.BRASS, 8); return m

## Glass you can look through: the front of the warm case, its two ends, and the bell over the cheese. Flat and almost nothing, with a light edge.
static func clear_glass(a := 0.10) -> StandardMaterial3D: var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color = Color(0.90, 0.97, 1.0, a); m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.vertex_color_use_as_albedo = true; return m
var cover: MeshInstance3D
func _glass() -> void:
	var m := MK.new(); var q := GroceryBuild.HOT; var x1 := q.end.x; var a := q.position.y; var was := Vector2(x1 - 0.04, 0.96); var n := 9
	for i in n: # bent towards the shelf above, like the front of an old car
		var u := (i + 1.0) / n; var to := Vector2(x1 - 0.04 - 0.19 * pow(u, 2.2), 0.96 + 0.50 * sin(u * PI / 2)); var c := Color(1, 1, 1, 1.0 if i % 9 != 4 else 2.4); m.quad(Vector3(was.x, was.y, a + 0.03), Vector3(was.x, was.y, a + 1.89), Vector3(to.x, to.y, a + 1.89), Vector3(to.x, to.y, a + 0.03), c); was = to
	for z: float in [a + 0.03, a + 1.89]: m.quad(Vector3(x1 - 0.68, 0.96, z), Vector3(x1 - 0.05, 0.96, z), Vector3(x1 - 0.22, 1.46, z), Vector3(x1 - 0.68, 1.46, z), Color.WHITE)
	var g := m.node(clear_glass(), false); add_child(g)
	cover = MK.new().lathe([Vector2(0.155, 0.0), Vector2(0.155, 0.09), Vector2(0.125, 0.16), Vector2(0.06, 0.20), Vector2(0.001, 0.21)], Transform3D(), Color.WHITE, 20).node(clear_glass(0.16), false); cover.position = GroceryBuild.CHEESE + Vector3(0, 0.02, 0); add_child(cover); var k := MeshInstance3D.new(); cover.add_child(k); _model("knob", func(w: Mesh) -> void: if is_instance_valid(k): k.mesh = w)
# ---------------------------------------------------------------- what lies there
## Once for each season. What somebody has taken is a gap, until Barley fills it up from behind.
func stock() -> void:
	_season = G.season.now; for n: Variant in heaps.values(): if is_instance_valid(n): (n as Node).queue_free()
	heaps = {}; spots = Stock.spots(_season); var by := {}; for s in spots: by.get_or_add(s.id, []).append(s)
	for id: String in by:
		var l: Array[Transform3D] = []; var r := RandomNumberGenerator.new(); r.seed = hash(id)
		for s: Stock.Spot in by[id]: var u := Stock.lay(id, s.how, s.size, l.size()); s.first = l.size(); s.n = u.size(); s.left = s.n; for t in u: l.append(s.t * t)
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.instance_count = l.size(); var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.set_meta("lie", l); add_child(n); heaps[id] = n
		var tint := PackedColorArray(); for i in l.size(): var v := r.randf_range(0.90, 1.0); tint.append(Color(v, v * r.randf_range(0.97, 1.0), v * r.randf_range(0.95, 1.0)))
		n.set_meta("tint", tint); _show(by[id][0])
		var bin: bool = (by[id][0] as Stock.Spot).how == "bin"; _model("bin_" + id if bin else id, func(m: Mesh) -> void: mm.mesh = m)
	if _chalk: _chalk.queue_free()
	_chalk = MK.soon(_boards); _chalk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(_chalk)
## The cubes of one thing, made once and then used by everybody: on the shelf, in a basket, in somebody's hand.
static var _meshes := {}; static var _wait := {}
func _model(id: String, then: Callable) -> void:
	if _meshes.has(id): then.call(_meshes[id]); return
	if _wait.has(id): _wait[id].append(then); return
	_wait[id] = [then]; _build += 1; var box := []; box.append(MK.soon(_cubes.bind(id), func() -> void: _made(id, box[0]))); (box[0] as Node3D).visible = false; add_child(box[0])      # in the tree, so that it goes when the game is closed in the middle
func _cubes(id: String) -> MeshInstance3D: return (GroceryBuild.gear(id) if id.begins_with("w_") else HotCorner.food(id.substr(2)) if id.begins_with("f_") else HotCorner.model(id) if id.begins_with("h_") else Stock.heap(id.substr(4)) if id.begins_with("bin_") else (Foods.fish(Grocer.today(SHOP), 0.34) if id.begins_with("fish") else Stock.model(id))).cubes(fine(id), G.soft_mat, false)
func _made(id: String, n: MeshInstance3D) -> void: _build -= 1; _meshes[id] = n.mesh; n.queue_free(); var l: Array = _wait[id]; _wait.erase(id); for f: Callable in l: f.call(_meshes[id])
static func fine(id: String) -> float: return 0.0118 if id == "apple" else float(GroceryBuild.FINE.get(id, 0.0125)) if id.begins_with("w_") else (0.0167 if id.begins_with("h_kettle") or id == "h_spit" else 0.0125) if id.begins_with("h_") or id.begins_with("f_") else 0.0140 if Foods.ROOT.has(id) or id in ["pear", "plum", "clementine", "newpotato", "chanterelle"] else (0.02 if id.begins_with("bin_") else 0.0125)
func thing(id: String) -> MeshInstance3D: var n := MeshInstance3D.new(); n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.layers = 3; var me := n.get_instance_id(); _model(id, func(m: Mesh) -> void: var q := instance_from_id(me) as MeshInstance3D; if q: q.mesh = m); return n
func _show(one: Stock.Spot) -> void: # the first ones in the list are gone, the others lie there. Where and what colour, always both and for the whole heap: with motion blur on, the engine forgets the colour of a thing that is only moved, and it turns black
	var n: MultiMeshInstance3D = heaps.get(one.id); if n == null: return
	var l: Array = n.get_meta("lie"); var tint: PackedColorArray = n.get_meta("tint")
	for s in spots:
		if s.id != one.id: continue
		for i in s.n: var k := s.first + i; n.multimesh.set_instance_transform(k, l[k] if i >= s.n - s.left or s.n == 1 else Transform3D(Basis.from_scale(Vector3.ONE * 0.001), (l[k] as Transform3D).origin - Vector3(0, 0.05, 0))); n.multimesh.set_instance_color(k, tint[k])
## Take one from there. Gives back where it lay, in the world.
func take(s: Stock.Spot) -> Transform3D:
	var l: Array = heaps[s.id].get_meta("lie"); var i := s.first + clampi(s.n - s.left, 0, s.n - 1); s.left = maxi(1, s.left - 1) if s.n > 1 else 1; s.fill = 25.0; _show(s); return Transform3D(Basis(), O) * (l[i] as Transform3D)
func give_back(s: Stock.Spot) -> Transform3D: s.left = mini(s.n, s.left + 1); _show(s); var l: Array = heaps[s.id].get_meta("lie"); return Transform3D(Basis(), O) * (l[s.first + clampi(s.n - s.left, 0, s.n - 1)] as Transform3D)
## Nobody sees Barley do it, but a shelf that nobody has touched for a while is full again.
func _fill(dt: float) -> void:
	for s in spots: if s.left < s.n: s.fill -= dt; if s.fill < 0.0 and (s.left < 3 or not G.seen(O + s.eye, 9.0)): s.left = s.n; _show(s)

# ---------------------------------------------------------------- slates and tickets: chalk, in cubes
const CHALK := Color("f4f1e6")
static var unknown := {}      # signs somebody wanted to write and the lettering does not have: has to stay empty
static func write(m: MK, text: String, t: Transform3D, s: float, c: Color, glow := 0.10) -> void:
	var w := text.length() * 6 - 1
	for i in text.length():
		if text[i] == "'": for y in 2: _dot(m, t * Transform3D(Basis(), Vector3((i * 6 + 2 - w / 2.0 + 0.5) * s, (2 - y) * s, 0)), s * 0.5, s * 0.5, c, glow)
		if not Station.ABC.has(text[i]):
			if text[i] != " ": unknown[text[i]] = text
			continue
		for y in 5: for x in 5: if int(Station.ABC[text[i]][y]) >> (4 - x) & 1: _dot(m, t * Transform3D(Basis(), Vector3((i * 6 + x - w / 2.0 + 0.5) * s, (2 - y) * s, 0)), s * 0.5, s * 0.5, c, glow)
## A pine cone, as it stands on every ticket.
static func cone(m: MK, t: Transform3D, s: float, c: Color) -> void: for q: Array in [[0, 2, 1], [-1, 1, 3], [-2, 0, 5], [-1, -1, 3], [0, -2, 1]]: _dot(m, t * Transform3D(Basis(), Vector3((q[0] + (q[2] - 1) * 0.5) * s, q[1] * s, 0)), q[2] * s * 0.5, s * 0.42, c, 0.06)
static func _dot(m: MK, t: Transform3D, w: float, h: float, c: Color, glow: float) -> void: m.quad(t * Vector3(-w, -h, 0), t * Vector3(w, -h, 0), t * Vector3(w, h, 0), t * Vector3(-w, h, 0), c, glow)
func _boards() -> MeshInstance3D:
	var m := MK.new(); var done := {}
	for s in spots:
		var out := Basis(Vector3.UP, atan2(s.out.x, s.out.z)); var big: bool = s.dept in ["window", "table"] or s.dept == "rack" and s.t.origin.y > 1.0; var n := Stock.cost(s.id)
		if big: # a slate on a stick, at the back of the crate
			if done.has([s.id, s.dept]) and s.dept != "table": continue
			done[[s.id, s.dept]] = true; var word: String = {"cabbage": "CABBAGE", "peapod": "PEA PODS", "cob": "CORN COBS"}.get(s.id, Stock.named(s.id).to_upper()); var k := minf(0.0105, 0.62 / (word.length() * 6))
			var w := (word.length() * 6 + 5) * k if s.dept != "table" else 0.66; var at := s.t * Vector3(0, 0.0, s.size.y / 2 + 0.02) + Vector3(0, 0.262 if s.dept != "table" else 0.24, 0); var t := Transform3D(out * Basis(Vector3.RIGHT, -0.16), at); m.of(MK.PLAIN).box(t, Vector3(w / 2, 0.082, 0.008), 0.004, GroceryBuild.SLATE).of(MK.WOOD); for q: float in [-1.0, 1.0]: m.box(t * Transform3D(Basis(), Vector3(0, q * 0.086, 0.002)), Vector3(w / 2 + 0.01, 0.007, 0.011), 0.003, GroceryBuild.OAK.lightened(0.15)); m.box(t * Transform3D(Basis(), Vector3(q * (w / 2 + 0.004), 0, 0.002)), Vector3(0.007, 0.09, 0.011), 0.003, GroceryBuild.OAK.lightened(0.15))
			m.cyl(t * Vector3(0, -0.08, -0.006), t * Vector3(0, -0.22, -0.006), 0.008, 0.008, GroceryBuild.OAK, 5).of(MK.PLAIN); write(m, word, t * Transform3D(Basis(), Vector3(0, 0.030, 0.011)), k, CHALK); for i in n: cone(m, t * Transform3D(Basis(), Vector3((i - (n - 1) * 0.5) * 0.075, -0.040, 0.011)), 0.0105, Color("e0a860"))
		else: # a paper ticket on the edge of the shelf
			if s.dept == "rack" and done.has([s.id, ""]): continue
			done[[s.id, ""]] = true; var at: Vector3 = s.t.origin + s.out * {"rack": 0.205, "jars": 0.205, "bins": 0.255, "cold": 0.27, "ice": 0.36, "till": 0.335, "bread": 0.305, "top": 0.22}[s.dept] + Vector3(0, {"rack": -0.045, "jars": -0.024, "bins": -0.16, "cold": -0.022, "ice": -0.16, "till": -0.03, "bread": -0.10, "top": -0.03}[s.dept], 0); var t := Transform3D(out, at); var h := 0.020 if s.dept in ["jars", "cold", "till", "top"] else 0.032; var k := 0.0062 if h < 0.03 else 0.0092
			var word := Stock.named(s.id).to_upper() if s.id != "fish" else "FISH"; word = {"A CABBAGE": "CABBAGE", "BAKING POWDER": "POWDER", "JUNIPER BERRIES": "JUNIPER", "BREADCRUMBS": "CRUMBS", "BAKING PAPER": "PAPER", "CINNAMON BUNS": "BUNS", "BAY LEAVES": "BAY", "SOUR CREAM": "SOUR", "RYE FLOUR": "RYE"}.get(word, word); var w := (word.length() * 6 + 3 + 8 * n) * k
			m.of(MK.CLOTH).box(t, Vector3(w / 2, h, 0.004), 0.002, Color("f6eeda")).of(MK.PLAIN); write(m, word, t * Transform3D(Basis(), Vector3(-4.0 * n * k, 0, 0.006)), k, Color("4a3f5a"), 0.0); for i in n: cone(m, t * Transform3D(Basis(), Vector3(w / 2 - (4.5 + 7.0 * i) * k, 0, 0.006)), k, Color("a8683a"))
	m.work(); return _raw(m)
## Chalk is too fine for the grid of cubes: here the strokes are little boxes as they are.
static func _raw(m: MK) -> MeshInstance3D:
	var n := MeshInstance3D.new(); for i in m.u.size(): m.u[i] = Vector2(0.0125, m.u[i].x * 32768 + 1048576)      # as Vox.outward writes it: what it is made of, and no ink line
	n.mesh = m.mesh(G.soft_mat); return n

# ---------------------------------------------------------------- in and out
func go(p: Player, into: bool) -> void:
	if p.in_fight or p.mode != "free": return
	if not into and not carry.cart(p).items.is_empty(): carry.leaving(p); return
	begin(); G.sfx.play("door", p.position, -4.0); G.house.veil(p, _through.bind(p, into)); if into: ring()
func door() -> void: _open = 1.0; ring()
func ring() -> void: _ring = 1.0; G.sfx.play("shopbell", O + Vector3(GroceryBuild.DOOR, 2.2, Z - 0.2), -11.0, randf_range(0.97, 1.03))
func _through(p: Player, into: bool) -> void:
	p.mode = "free"; p.vel = Vector3.ZERO; p.vy = 0.0; p.grounded = true; p.crouch = false; var i := p.seat
	if into: p.position = push_out(O + Vector3(GroceryBuild.DOOR + [0.0, -0.5, 0.5, 0.0][i], 0, 3.75 - [0.0, 0.25, 0.25, 0.6][i]), 0.27); p.yaw = -0.16; p.cam_pitch = -0.20
	else: var q := G.world.push_out(porch(i), 0.27); p.position = G.world.at(q.x, q.z); p.yaw = away(); p.cam_pitch = -0.12
	for q: Node3D in [G.dog] + G.pets.all: # whoever keeps to you comes in as far as the mat
		if q.home or q != G.dog and q.act == "off" or here(q) == into or House.room(q) == 1: continue
		if q.pal != p and (into or G.players.any(func(o: Player) -> bool: return o != p and here(o))) or q == G.dog and G.dog.mode == "sleigh": continue
		_put(q, mat(q) if into else G.world.push_out(p.position + Basis(Vector3.UP, p.yaw) * Vector3(-0.8, 0, 0.3), 0.2))
	p.cam_yaw = p.yaw; p._focus = Vector3.ZERO; p.reset_physics_interpolation(); p._was_at = p.position
	if into: _open = 1.0; ring(); G.days.fact("grocery", true); if not been: been = true; G.days.note("Went into The Full Basket. It smells of bread, apples and something warm."); G.main.save_game()
func _put(q: Node3D, at: Vector3) -> void:
	if q is Pet: (q as Pet).place(at, 0.0 if has(at.x, at.z) else NAN); return
	G.dog.position = G.world.at(at.x, at.z); G.dog.yaw = 0.0; G.dog.mode = "follow"; G.dog.vel = Vector3.ZERO; G.dog.reset_physics_interpolation()
## What the Lane offers in front of the shop: in at the door, or the old counter in the window.
func out_offer(p: Player) -> Array:
	if p.mode != "free" or not Lane.inside(p.position): return []
	var s := Lane.shop(SHOP); var d := minf(G.flat(p.position - porch()).length(), G.flat(p.position - Lane.front(s)).length()); if d > 1.5: return []
	return ["interact", "Go into The Full Basket", go.bind(p, true), "roll", "Ask at the counter", G.main._shop.bind(SHOP)]

# ---------------------------------------------------------------- every picture
func _process(dt: float) -> void:
	_t += dt; if not _begun:
		if G.main.state == "play" and G.players.any(func(p: Player) -> bool: return Lane.off(p.position.x, p.position.z) < 2.0): begin()
		return
	var on := inside(); var open_ := not on.is_empty()
	if visible != open_: visible = open_; for n in _all: if n.get_parent() != self: n.visible = open_
	if not open_: return
	if _season != G.season.now: stock()
	_ring = maxf(0.0, _ring - dt * 0.7); if _bell: _bell.rotation = Vector3(0.5 * _ring * sin(_t * 26.0), 0, 0.3 * _ring * sin(_t * 19.0))
	_open = move_toward(_open, 1.0 if on.any(func(p: Player) -> bool: return G.flat(p.position - O - Vector3(GroceryBuild.DOOR, 0, 4.3)).length() < 0.55) else 0.0, dt * 1.6); if _door: _door.rotation.y = -1.25 * smoothstep(0.0, 1.0, _open)
	_shine(); _fill(dt); carry.draw(dt); warm.draw(dt); _folk -= dt; if _folk < 0.0: _folk = 0.1; _passers()
	_mist -= dt; if _mist < 0.0: # a breath of it every few seconds, and a little all the time
		if fmod(_t, 14.0) < 2.6 and _t - _wet > 5.0: _wet = _t; G.sfx.play("mist", O + Vector3(5.52, 1.64, 1.6), -14.0)
		_mist = 0.10 if fmod(_t, 14.0) < 2.6 else 0.9
		for i in 6: G.fx.emit(Fx.SMOKE, O + Vector3(5.52, 1.64, 0.28 + i * 0.53), Vector3(randf_range(-0.30, -0.10), -0.28, randf_range(-0.05, 0.05)), 1.0, 0.03, 0.12, 0.7, 0.10, Color(0.92, 0.97, 1.0, 0.22))
func _shine() -> void:
	var w := G.world; var n := w.night; var sky := w.sky_low.lerp(w.sky_up, 0.4); var l := maxf(0.02, sky.get_luminance()); var day_ := lerpf(0.42, 0.04, smoothstep(0.0, 0.75, n)); var lit := lerpf(0.62, 1.0, smoothstep(0.1, 0.6, n))
	_lamps.shopsky.col = sky.lightened(0.25); _lamps.shopsky.e = lerpf(1.9, 0.35, n); _lamps.shopsky2.col = _lamps.shopsky.col; _lamps.shopsky2.e = _lamps.shopsky.e * 0.7; for i in 4: _lamps["shop%d" % i].e = 1.35 * lit
	_lamps.shophot.e = 1.15 * (1.0 + 0.03 * sin(_t * 7.0)); var warm := Color(1.0, 0.72, 0.45) * (0.13 + 0.20 * lit); var cool := Color(0.95, 0.96, 1.0).lerp(sky / l, 0.35) * day_; Rays.put("g_shop", Vector4(warm.r + cool.r, warm.g + cool.g, warm.b + cool.b, 1.0 if G.rays.shop_cut else 0.0))
	_street.set_shader_parameter("white", G.season.cover(50.0, 36.0))
## Whoever is really out there in the Lane goes by behind the glass.
func _passers() -> void:
	var f := PackedVector4Array(); var c := PackedVector4Array(); f.resize(6); c.resize(6); var n := 0; var s := Lane.xf(Lane.shop(SHOP)).affine_inverse()
	for k: Kid in G.kids + folk.people.values():
		if n > 5 or not k.visible or House.here(k) or Places.there(k): continue
		var q := s * k.position; if q.z < Lane.D + 0.2 or q.z > Lane.D + 8.0 or absf(q.x) > 14.0: continue
		f[n] = Vector4(q.x, q.z - Lane.D, k.size, 1.0 if k.vel.length() > 0.4 else 0.0); var col: Color = (k.look.get("coat", Color.WHITE) as Color).srgb_to_linear(); c[n] = Vector4(col.r, col.g, col.b, 1.0); n += 1
	_street.set_shader_parameter("folk", f); _street.set_shader_parameter("coats", c)
func _physics_process(dt: float) -> void:
	if G.main.state == "boot" or not _begun: return
	if barley and barley.head: barley.step(dt); millet.step(dt); _out_for_supper()
	G.home(); carry.step(dt); G.home(); warm.step(dt); G.home(); folk.step(dt); G.home(); _smell()
	_stray -= dt; if _stray < 0.0: # nobody with paws is left behind in here
		_stray = 0.5; for q: Node3D in [G.dog] + G.pets.all: if here(q) and not (is_instance_valid(q.pal) and q.pal in G.players and here(q.pal)): _put(q, G.world.push_out(step_out() + Vector3(0.6, 0, 0.5), 0.2) if not is_instance_valid(q.pal) or not q.pal in G.players or House.here(q.pal) else G.world.push_out(q.pal.position + Vector3(0.7, 0, 0.5), 0.2))

# ---------------------------------------------------------------- sitting, and what the two buttons do
func _free(i: int, but: Kid) -> bool: return not G.kids.any(func(k: Kid) -> bool: return k != but and k.mode == "sit" and here(k) and (k.position - O - (SEATS[i][0] as Vector3)).length() < 0.4)
func seat(p: Player) -> int:
	var best := -1; var far := 0.72; var q := p.position - O
	for i in SEATS.size(): var d := Vector2(q.x - SEATS[i][0].x, q.z - SEATS[i][0].z).length(); if d < far and _free(i, p): far = d; best = i
	return best
func use(p: Player, i: int) -> void: G.sfx.play("cushion", O + SEATS[i][0], -6.0, randf_range(0.92, 1.08)); p.crouch = false; p.idle = 0.0; p.sit_at(O + SEATS[i][0], SEATS[i][1]); p.look_in(p.yaw + (0.5 if i < 3 else -0.35), -0.20, 0.9, 4.0); p._sqv -= 2.0
func rise(p: Player) -> void:
	var q := p.position - O; var a := push_out(O + Vector3(q.x, 0, 1.95 if q.z < 3.1 else 3.68), 0.24); p.mode = "free"; p.position = Vector3(a.x, O.y, a.z); p.vel = Vector3.ZERO; p.grounded = true; p.vy = 0.0; p._sqv += 3.0; p.reset_physics_interpolation(); p._was_at = p.position
func offer(p: Player) -> Array:
	if p.mode == "sit": var eat: Array = G.feast.offer(p); return eat if not eat.is_empty() else ["jump", "Stand up", p.stand_up] if p.cozy > 0.6 else []
	if p.mode != "free": return []
	if carry.cart(p).act != "": return carry.offer(p)
	var q := p.position - O; if G.flat(q - Vector3(GroceryBuild.DOOR, 0, 4.15)).length() < 0.95: return ["interact", "Go outside", go.bind(p, false)]
	if G.dog.position.distance_to(p.position) < 0.8 and G.dog.pet <= 0.0: return ["interact", "Pet Biscuit", G.dog.do_pet]
	if not whole(): return []      # somebody was faster than the shelves
	var one := folk.offer(p); var i := seat(p); if i >= 0: return ["interact", SEATS[i][2], use.bind(p, i)] + _and_talk(one)
	var hot := warm.offer(p); if not hot.is_empty(): return hot + _and_talk(one)
	var o := carry.offer(p); if not o.is_empty() and (one.is_empty() or not folk.before_all(p)): return o if o.size() > 3 else o + _and_talk(one)      # the shelf first, unless somebody stands right in front of you
	if not one.is_empty(): return one + (["roll", o[1], o[2]] if not o.is_empty() and o[2] is Callable and (o[2] as Callable).is_valid() else [])
	if G.flat(q - BOARD).length() < 0.9 and G.fwd(p.cam_yaw).z > 0.35: return ["interact", "Read a card" if carry.cart(p).note_t <= 0.0 else "The next one", read.bind(p)]
	return []

static func _and_talk(one: Array) -> Array: return [] if one.is_empty() else ["roll", one[1], one[2]]

# ---------------------------------------------------------------- getting about: a net of squares, a quarter of a metre each
func _floor_plan() -> void:
	net.region = Rect2i(-24, -18, 49, 37); net.cell_size = Vector2(0.25, 0.25); net.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES; net.update()
	for x in range(-24, 25): for z in range(-18, 19): var p := O + Vector3(x * 0.25, 0, z * 0.25); if G.flat(push_out(p, 0.24) - p).length() > 0.03: net.set_point_solid(Vector2i(x, z))
func _square(p: Vector3) -> Vector2i: # the nearest one somebody can stand on
	var q := p - O; var c := Vector2i(clampi(roundi(q.x * 4.0), -24, 24), clampi(roundi(q.z * 4.0), -18, 18)); if not net.is_point_solid(c): return c
	var best := c; var far := INF
	for x in range(-4, 5):
		for z in range(-4, 5):
			var d := c + Vector2i(x, z); if not net.is_in_boundsv(d) or net.is_point_solid(d): continue
			var l := Vector2(d.x * 0.25 - q.x, d.y * 0.25 - q.z).length(); if l < far: far = l; best = d
	return best
func line_free(a: Vector3, b: Vector3) -> bool: # looked up in the net, not worked out: this is asked a hundred times for every way
	var p := Vector2(a.x - O.x, a.z - O.z) * 4.0; var d := Vector2(b.x - a.x, b.z - a.z) * 4.0; var n := ceili(d.length() * 2.5); d /= maxf(n, 1.0)
	for i in range(1, n): var q := p + d * i; var c := Vector2i(roundi(q.x), roundi(q.y)); if net.is_in_boundsv(c) and net.is_point_solid(c): return false
	return true
## The way there, with the corners cut where there is room for it.
func way(from: Vector3, to: Vector3) -> PackedVector3Array:
	var l: Array[Vector3] = [from]; for q: Vector2i in net.get_id_path(_square(from), _square(to)): l.append(O + Vector3(q.x * 0.25, 0, q.y * 0.25))
	l.append(to); var o := PackedVector3Array(); var i := 0
	while i < l.size() - 1:
		var j := l.size() - 1
		while j > i + 1 and not line_free(l[i], l[j]): j -= 1
		o.append(l[j]); i = j
	return o

## There is only one Barley. When supper is rung for, the place behind the till is empty.
func _out_for_supper() -> void:
	var out: bool = G.feast.guests.any(func(g: Feast.Guest) -> bool: return g.n == "Barley") and G.feast.act != ""; if barley.visible != out: return
	barley.visible = not out; if out and not inside().is_empty(): millet.say("Barley's at the campfire, having supper. I'm minding everything.")
const BOARD := Vector3(-0.08, 0, 3.55); var _card_ := -1
## The cards on the board by the door. Each hangs there only as long as it is true.
func cards() -> Array:
	var o := []; var left := 8 - G.main.count("mittens"); if left > 0: o.append("LOST: %s. Red, yellow, green or blue. They glitter a little. - Otis" % ("one mitten" if left == 1 else "%s mittens" % Friends._count(left)))
	var homes := Pet.KINDS.size() - G.pets.all.size(); if homes > 0: o.append("%s small %s looking for a home. Ask at Paws & Whiskers, in this street." % [Friends._cap(Friends._count(homes)), "somebody is" if homes == 1 else "somebodies are"])
	o.append("Bread in this shop is by Crumb. Crumb is at the other end of the Lane, and up first."); o.append("The train to the sea goes when somebody tells the driver. Nobody is left behind."); if not G.uni.met: o.append("Seen in the round stable: somebody with a horn. Likes star apples.")
	o.append("Snowball fight? Ring the bell. Everybody hears it." if G.season.now < Season.SUMMER else "A fight with whatever lies about? Ring the bell. Everybody hears it."); o.append("Hot food is kept at 63 degrees or more. We measure. - Millet"); if G.cook.book.size() > 0: o.append("Supper by the fire: strike the iron triangle, and we come. - Everybody")
	return o
func read(p: Player) -> void: var l := cards(); _card_ = (_card_ + 1) % l.size(); carry._note(carry.cart(p), l[_card_], 9.0); G.sfx.ui("hover", -8.0)

# ---------------------------------------------------------------- who has bought what
## Somebody paid. The others in here have eyes as well.
func bought(_p: Player, ids: Array) -> void: folk.saw(ids.filter(func(k: String) -> bool: return Stock.has(k)))
func thanks(p: Player, ids: Array) -> void: var n := ", " + p.kname if p.kname != "You" else ""; barley.say(["Thank you%s. See you soon." % n, "There you go%s. Mind the bag, %s on top." % [n, Stock.said(ids[-1]) + (" are" if ShopTalk._many(ids[-1]) else " is")] if not ids.is_empty() else "There you go.", "That's you%s. It's all in the bag." % n][(G.days.n + ids.size()) % 3], p)
func queue_waits(_p: Player) -> bool: return false      # whoever plays goes first: Shoppers._till
## What came off the stove last. In here they know.
func _smell() -> void:
	var m := G.larder.made; if m.hash() == _made_.hash(): return
	for k: String in m: if int(m[k]) > int(_made_.get(k, 0)): last = {"id": k, "day": G.days.n}
	_made_ = m.duplicate()

# ---------------------------------------------------------------- night, the title, and remembering
func dump() -> Dictionary: return {"been": been, "meals": warm.dump(), "met": folk.dump(), "last": last.duplicate()}
func restore(d: Dictionary) -> void: been = d.get("been", false); warm.restore(d.get("meals", {})); folk.restore(d.get("met", {})); last = (d.get("last", {}) as Dictionary).duplicate(); _made_ = G.larder.made.duplicate()
## Good night, or back to the title: whoever worked puts things down.
func morning() -> void: folk.clear(); folk.morning(); carry.clear(); warm.clear(); for c: Clerk in [barley, millet]: if c: c.position = c.post; c.way.clear(); c.goal = Vector3.INF; c.hands = [Vector3.INF, Vector3.INF]; c.eyes_on = Vector3.INF; c.reset_physics_interpolation()
