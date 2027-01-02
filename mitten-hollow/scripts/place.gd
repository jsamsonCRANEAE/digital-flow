class_name Place
extends Node3D
## Somewhere else: a town, an island, a city. It lies far away in the same world, so that one of you can be there while the others are at home, and
## there is room for one at a time. What it looks like comes from its map, a class with plain functions (see Harbour), in metres from its own middle:
##   ground(x, z), walkable(x, z), solids(), parts(), lamps(), and if it likes: meshes(), edge(), air(), begin(place), step(place, dt), offer(place, p), bye(place)
## Its models are made on spare cores, or read from baked/<id>.dat; its light grid comes from baked/<id>_grid.dat.

const SIDE := 128.0              # how large a place may be, each way
var id := ""; var map: GDScript; var O := Vector3.ZERO; var whole := false; var failed := false
var lamps: Array = []; var things := {}                # key -> what stands there; `things` is for the place's own use as well
var _grid := {}; var boxes := {}; var dyn: Array = []  # what is solid, by squares of 8 m

static func make(id_: String, map_: GDScript, at: Vector3) -> Place: var o := Place.new(); o.id = id_; o.map = map_; o.O = at; o.position = at; return o
func _can(f: String) -> bool: return map.has_method(f) or map.get_script_method_list().any(func(m: Dictionary) -> bool: return m.name == f)

# ---------------------------------------------------------------- where is what. Everything from outside is asked in the world's metres
func ground(x: float, z: float) -> float: return O.y + map.ground(x - O.x, z - O.z)
func normal(x: float, z: float) -> Vector3: return Vector3(ground(x - 0.5, z) - ground(x + 0.5, z), 1.0, ground(x, z - 0.5) - ground(x, z + 0.5)).normalized()
## "sand", "stone", "plank" or "grass": what it sounds like to walk there, if the map knows.
func underfoot(x: float, z: float) -> String: return map.underfoot(x - O.x, z - O.z) if _can("underfoot") else "sand"
func open(x: float, z: float) -> bool: return absf(x - O.x) < SIDE * 0.5 and absf(z - O.z) < SIDE * 0.5 and map.walkable(x - O.x, z - O.z)
static func _sq(x: float, z: float) -> Vector2i: return Vector2i(floori(x / 8.0), floori(z / 8.0))
func _add(o: Dictionary, wide: float) -> void:
	var into := _grid if o.has("r") else boxes; var n := ceili(wide / 8.0)
	for dx in range(-n, n + 1): for dz in range(-n, n + 1):
		var k := _sq(o.x + dx * minf(8.0, wide), o.z + dz * minf(8.0, wide)); if not into.has(k): into[k] = []
		if not o in into[k]: into[k].append(o)
func circle(x: float, z: float, r: float, h: float, kind := "solid", ref: Variant = null) -> Dictionary: var o := {"x": x + O.x, "z": z + O.z, "r": r, "h": O.y + h, "kind": kind, "ref": ref}; _add(o, r + 0.7); return o
func obox(x: float, z: float, hx: float, hz: float, yaw: float, h: float, kind := "solid", ref: Variant = null) -> Dictionary:
	var o := {"x": x + O.x, "z": z + O.z, "hx": hx, "hz": hz, "c": cos(yaw), "s": sin(yaw), "h": O.y + h, "kind": kind, "ref": ref}; _add(o, hx + hz + 0.7); return o
## Slide a body of radius r out of anything solid, and back onto ground where you may be.
func push_out(p: Vector3, r: float) -> Vector3:
	var k := _sq(p.x, p.z); for l: Array in [_grid.get(k, []), dyn]: for o: Dictionary in l:
		if p.y > o.h: continue
		var d := Vector2(p.x - o.x, p.z - o.z); var rr: float = o.r + r; var n := d.length(); if n >= rr: continue
		if n < 0.001: p.x += rr; continue
		p.x = o.x + d.x / n * rr; p.z = o.z + d.y / n * rr
	for b: Dictionary in boxes.get(k, []):
		if p.y > b.h: continue
		var l := World._box_local(b, p.x, p.z); var q := Vector2(clampf(l.x, -b.hx, b.hx), clampf(l.y, -b.hz, b.hz)); var e := l - q; var n := e.length(); if n > r: continue
		if n > 0.0001: l = q + e / n * r
		elif b.hx - absf(l.x) < b.hz - absf(l.y): l.x = signf(l.x) * (b.hx + r)
		else: l.y = signf(l.y) * (b.hz + r)
		var w := World._box_world(b, l); p.x = w.x; p.z = w.y
	var v := within(p.x, p.z); return Vector3(v.x, p.y, v.y)
## The nearest place you may be. Small steps back towards where there is ground: nobody walks into the sea by mistake, nor gets stuck at its edge.
func within(x: float, z: float) -> Vector2:
	if open(x, z): return Vector2(x, z)
	if _can("within"): var w := Vector2(O.x, O.z) + (map.within(x - O.x, z - O.z) as Vector2); if open(w.x, w.y): return w      # a map that knows its edges lets you slide along them
	for ring in range(1, 41): for i in 16:
		var a := i * TAU / 16.0 + ring * 0.3; var q := Vector2(x + cos(a) * ring * 0.15, z + sin(a) * ring * 0.15); if open(q.x, q.y): return q
	return Vector2(O.x, O.z) if not _can("home") else Vector2(O.x, O.z) + map.home()
func touch(p: Vector3, r: float) -> Dictionary:
	var k := _sq(p.x, p.z); for l: Array in [_grid.get(k, []), dyn]: for o: Dictionary in l: if p.y <= o.h + r * 0.5 and Vector2(p.x - o.x, p.z - o.z).length_squared() < (o.r + r) * (o.r + r): return o
	for b: Dictionary in boxes.get(k, []):
		if p.y > b.h + r: continue
		var l := World._box_local(b, p.x, p.z); if absf(l.x) < b.hx + r and absf(l.y) < b.hz + r: return b
	return {}

# ---------------------------------------------------------------- put together, a little in every picture
var _todo: Array = []; var _wait := 0; var _asked := 0
func build() -> void:
	for s: Array in map.solids():
		if s[0] == "circle": circle(s[1], s[2], s[3], s[4])
		else: obox(s[1], s[2], s[3], s[4], s[5], s[6])
	for l: Dictionary in map.lamps(): var o := l.duplicate(); o.p = (l.p as Vector3) + O; lamps.append(o)
	_asked = 2; G.dark.alone(Place._read.bind("res://baked/%s.dat" % id), _got); G.dark.alone(Place._light.bind("res://baked/%s_grid.dat" % id), _lit)
func _got(d: Dictionary) -> void: _asked -= 1; if is_inside_tree(): _todo = _list(d)
func _lit(d: Dictionary) -> void: _asked -= 1; if is_inside_tree(): G.rays.place(self, d)
static func _read(f: String) -> Dictionary:
	if not FileAccess.file_exists(f): return {}
	var o := FileAccess.open_compressed(f, FileAccess.READ, FileAccess.COMPRESSION_ZSTD); if o == null: return {}
	var v: Variant = o.get_var(); return v if v is Dictionary else {}
## The light grid: the corner and the size of a cell, how many cells, 256 colours, then two bytes a cell.
static func _light(f: String) -> Dictionary:
	if not FileAccess.file_exists(f) or DisplayServer.get_name() == "headless": return {}
	var o := FileAccess.open_compressed(f, FileAccess.READ, FileAccess.COMPRESSION_ZSTD); if o == null: return {}
	var at := Vector4(o.get_float(), o.get_float(), o.get_float(), o.get_float()); var n := Vector3i(o.get_32(), o.get_32(), o.get_32()); var pal := Image.create(256, 1, false, Image.FORMAT_RGBAF); for i in 256: pal.set_pixel(i, 0, Color(o.get_float(), o.get_float(), o.get_float(), o.get_float()))
	var l: Array[Image] = []; for z in n.z: l.append(Image.create_from_data(n.x, n.y, false, Image.FORMAT_RG8, o.get_buffer(n.x * n.y * 2)))
	return {"at": at, "n": n, "pal": pal, "slices": l}
func _list(have: Dictionary) -> Array:
	var o := []; if _can("meshes"): o.append_array(map.meshes().map(func(q: Array) -> Array: return ["mesh"] + q + [have]))
	o.append_array(map.parts().map(func(q: Array) -> Array: return ["part"] + q + [have])); return o if not o.is_empty() else [["none"]]
func _one(q: Array) -> void:
	match q[0]:
		"mesh": # [key, Callable -> mesh arrays, material]: the ground, mostly
			var key: String = q[1]; var m := MeshInstance3D.new(); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m); things[key] = m; var mat: Material = q[3].call() if q[3] is Callable else q[3]
			if (q[-1] as Dictionary).has(key): m.mesh = Vox.build(q[-1][key], mat)
			else: _wait += 1; G.dark.aside(q[2], _laid.bind(m, mat))
		"part": # [key, Callable -> MK, where, size of a cube, in the light grid?]
			var key: String = q[1]; var m: MeshInstance3D
			if _first.has(key): m = MeshInstance3D.new(); m.mesh = (_first[key][0] as MeshInstance3D).mesh; _first[key].append(m)      # thirty lamps are one model
			elif (q[-1] as Dictionary).has(key): m = MeshInstance3D.new(); m.mesh = Vox.build(q[-1][key], G.soft_mat); _first[key] = [m]
			else: _wait += 1; m = MK.soon(func() -> MeshInstance3D: return (q[2].call() as MK).cubes(q[4], G.soft_mat, true, true), _made.bind(key)); _first[key] = [m]
			m.transform = q[3]; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if q[5] else GeometryInstance3D.SHADOW_CASTING_SETTING_ON; m.layers = 1 if q[5] else 3; add_child(m); things[key] = m
var _first := {}                 # key -> everything that looks like this, the one it was made for first
func _made(key: String) -> void: _wait -= 1; for m: MeshInstance3D in _first[key]: if is_instance_valid(m) and is_instance_valid(_first[key][0]): m.mesh = (_first[key][0] as MeshInstance3D).mesh
func _laid(a: Array, m: MeshInstance3D, mat: Material) -> void: _wait -= 1; if is_instance_valid(m): m.mesh = Vox.build(a, mat)
func _process(dt: float) -> void:
	if not whole:
		if _asked > 0: return
		var t := Time.get_ticks_usec(); while not _todo.is_empty() and _wait < 4 and Time.get_ticks_usec() - t < 3000: var q: Array = _todo.pop_front(); if q[0] != "none": _one(q)
		if _todo.is_empty() and _wait == 0: whole = true; if _can("begin"): map.begin(self)
		return
	if _can("step") and not get_tree().paused: map.step(self, dt)
func _exit_tree() -> void: if whole and _can("bye"): map.bye(self)
