class_name MK
extends RefCounted
## A little mesh workshop. Everything in the hollow is lathed, rolled or patted together here,
## then merged into a single vertex-coloured mesh so the game stays light on any PC.

var v := PackedVector3Array()
var n := PackedVector3Array()
var c := PackedColorArray()
var u := PackedVector2Array()
var u2 := PackedVector2Array()
var ix := PackedInt32Array()
## What a piece is made of. It decides the grain, how it shines, and how light goes through it; see shaders/matter.gdshaderinc.
enum {PLAIN, WOOD, WOOD_Y, WOOD_Z, STONE, KNIT, FUR, BRASS, IRON, GLAZE, CLOTH, LEATHER, SNOWY, NEEDLE, SKIN, GLASS, EAR}
const SNOW_WHITE := Color("e4eaf5")
var stuff := 0; var _ax := 1
var thin := false       # a rail, a flag, a sail: one cube through and no inside, so every side of it is drawn (Vox.sample)
var tight := false      # long boards: every cube along the diagonal counts, or light comes through (Vox.sample)
## Everything after this is made of `s`, until told otherwise. For wood the grain runs along the length of each piece.
func of(s: int) -> MK:
	if _noting: _notes.append([&"of", [s]]); return self
	stuff = s; return self
## Rolling and patting takes time as well. While `defer` is on, a shape is only written down; work() does it, on whatever core it is called from.
var _noting := defer; var _notes := []
func work() -> MK:
	if _noting: _noting = false; for q: Array in _notes: callv(q[0], q[1])
	_notes = []; return self

func _tri(a: int, b: int, d: int) -> void:
	# Godot front faces are clockwise; flip to agree with the normals so winding is never a worry.
	var cr := (v[b] - v[a]).cross(v[d] - v[a])
	if cr.dot(n[a] + n[b] + n[d]) > 0.0:
		ix.append(a); ix.append(d); ix.append(b)
	else:
		ix.append(a); ix.append(b); ix.append(d)

func _vert(p: Vector3, nn: Vector3, xf: Transform3D, nb: Basis, col: Color, uv: Vector2, ex: Vector2) -> void:
	v.append(xf * p); n.append((nb * nn).normalized()); c.append(col); u.append(Vector2(SNOWY if col == SNOW_WHITE else (WOOD + _ax if stuff == WOOD else stuff), 1.0 if thin else 0.0)); u2.append(ex)

static func _nb(xf: Transform3D) -> Basis:
	return xf.basis.inverse().transposed()

## Surface of revolution. profile = (radius, y) from bottom to top.
func lathe(profile: Array, xf: Transform3D, col: Color, segs := 18, emit := 0.0, snow := 0.0, lobes := 0, lobe_amt := 0.0) -> MK:
	if _noting: _notes.append([&"lathe", [profile, xf, col, segs, emit, snow, lobes, lobe_amt]]); return self
	var base := v.size()
	var nb := _nb(xf)
	var m := profile.size()
	for j in m:
		var p: Vector2 = profile[j]
		var a: Vector2 = profile[maxi(j - 1, 0)]
		var b: Vector2 = profile[mini(j + 1, m - 1)]
		var t := (b - a).normalized()
		for i in segs + 1:
			var an := TAU * i / segs
			var rr := p.x * (1.0 + lobe_amt * cos(an * lobes)) if lobes > 0 else p.x
			var nn := Vector3(cos(an) * t.y, -t.x, sin(an) * t.y)
			if nn.length_squared() < 0.0001: nn = Vector3(cos(an), 0, sin(an))
			_vert(Vector3(cos(an) * rr, p.y, sin(an) * rr), nn, xf, nb, col, Vector2(float(i) / segs, float(j) / m), Vector2(emit, snow))
	for j in m - 1:
		for i in segs:
			var q := base + j * (segs + 1) + i
			_tri(q, q + 1, q + segs + 2)
			_tri(q, q + segs + 2, q + segs + 1)
	return self

func ball(pos: Vector3, scl: Vector3, col: Color, segs := 16, emit := 0.0, snow := 0.0, rot := Vector3.ZERO) -> MK:
	if _noting: _notes.append([&"ball", [pos, scl, col, segs, emit, snow, rot]]); return self
	var prof := []
	var rings := maxi(4, segs / 2)
	for j in rings + 1:
		var a := -PI / 2 + PI * j / rings
		prof.append(Vector2(maxf(cos(a), 0.0001), sin(a)))
	return lathe(prof, Transform3D(Basis.from_euler(rot) * Basis.from_scale(scl), pos), col, segs, emit, snow)

func cyl(a: Vector3, b: Vector3, r0: float, r1: float, col: Color, segs := 10, emit := 0.0, snow := 0.0) -> MK:
	if _noting: _notes.append([&"cyl", [a, b, r0, r1, col, segs, emit, snow]]); return self
	var d := b - a
	var l := d.length()
	var y := d / l
	var x := y.cross(Vector3.FORWARD if absf(y.z) < 0.9 else Vector3.RIGHT).normalized()
	var bs := Basis(x, y, x.cross(y))
	var bev := minf(r0, r1) * 0.25
	var prof := [Vector2(0.0001, 0), Vector2(maxf(r0 - bev, 0.0001), 0), Vector2(r0, bev), Vector2(r1, l - bev), Vector2(maxf(r1 - bev, 0.0001), l), Vector2(0.0001, l)]
	_ax = d.abs().max_axis_index(); lathe(prof, Transform3D(bs, a), col, segs, emit, snow); _ax = 1; return self

func torus(pos: Vector3, big: float, small: float, col: Color, segs := 20, ring := 8, emit := 0.0, snow := 0.0, rot := Vector3.ZERO, scl := Vector3.ONE) -> MK:
	if _noting: _notes.append([&"torus", [pos, big, small, col, segs, ring, emit, snow, rot, scl]]); return self
	var prof := []
	for j in ring + 1:
		var a := TAU * j / ring
		prof.append(Vector2(big + cos(a) * small, sin(a) * small))
	var base := v.size()
	var xf := Transform3D(Basis.from_euler(rot) * Basis.from_scale(scl), pos)
	var nb := _nb(xf)
	for j in ring + 1:
		var a := TAU * j / ring
		for i in segs + 1:
			var an := TAU * i / segs
			_vert(Vector3(cos(an) * prof[j].x, prof[j].y, sin(an) * prof[j].x), Vector3(cos(an) * cos(a), sin(a), sin(an) * cos(a)), xf, nb, col, Vector2(float(i) / segs, 0), Vector2(emit, snow))
	for j in ring:
		for i in segs:
			var q := base + j * (segs + 1) + i
			_tri(q, q + 1, q + segs + 2)
			_tri(q, q + segs + 2, q + segs + 1)
	return self

func tube(pts: Array, r: float, col: Color, segs := 6, emit := 0.0, snow := 0.0, r_end := -1.0) -> MK:
	if _noting: _notes.append([&"tube", [pts, r, col, segs, emit, snow, r_end]]); return self
	var base := v.size()
	var m := pts.size()
	var up := Vector3.UP
	for j in m:
		var t: Vector3 = (pts[mini(j + 1, m - 1)] - pts[maxi(j - 1, 0)]).normalized()
		if absf(t.dot(up)) > 0.95: up = Vector3.FORWARD
		var x := t.cross(up).normalized()
		var y := x.cross(t)
		var rr := r if r_end < 0.0 else lerpf(r, r_end, float(j) / (m - 1))
		for i in segs + 1:
			var a := TAU * i / segs
			var d := x * cos(a) + y * sin(a)
			_vert(pts[j] + d * rr, d, Transform3D.IDENTITY, Basis.IDENTITY, col, Vector2.ZERO, Vector2(emit, snow))
	for j in m - 1:
		for i in segs:
			var q := base + j * (segs + 1) + i
			_tri(q, q + 1, q + segs + 2)
			_tri(q, q + segs + 2, q + segs + 1)
	return self

## Pillowy box: half extents h, corner radius r.
func box(xf: Transform3D, h: Vector3, r: float, col: Color, emit := 0.0, snow := 0.0, div := 1, wobble := 0.0) -> MK:
	if _noting: _notes.append([&"box", [xf, h, r, col, emit, snow, div, wobble]]); return self
	r = minf(r, minf(h.x, minf(h.y, h.z)) * 0.999)
	var nb := _nb(xf)
	var inner := h - Vector3.ONE * r; var long := h.max_axis_index(); _ax = (xf.basis[long]).abs().max_axis_index()
	for ax in 3:
		var a1 := (ax + 1) % 3
		var a2 := (ax + 2) % 3
		var c1 := _axis_pts(h[a1], r, div)
		var c2 := _axis_pts(h[a2], r, div)
		for sg: float in [-1.0, 1.0]:
			var base := v.size()
			for i in c1.size():
				for j in c2.size():
					var p := Vector3.ZERO
					p[ax] = h[ax] * sg; p[a1] = c1[i]; p[a2] = c2[j]
					var q := p.clamp(-inner, inner)
					var d := (p - q).normalized()
					var pos := q + d * r
					if wobble > 0.0:
						var w := xf * pos
						pos += d * wobble * (sin(w.x * 2.3 + w.z * 1.7) + sin(w.z * 3.1 - w.x * 1.1 + w.y * 2.0)) * 0.5
					_vert(pos, d, xf, nb, col, Vector2.ZERO, Vector2(emit, snow))
			var w2 := c2.size()
			for i in c1.size() - 1:
				for j in w2 - 1:
					var q := base + i * w2 + j
					_tri(q, q + 1, q + w2 + 1)
					_tri(q, q + w2 + 1, q + w2)
	_ax = 1; return self

static func _axis_pts(h: float, r: float, div: int) -> Array:
	var o := [-h, -h + r * 0.35, -h + r]
	for i in range(1, div): o.append(lerpf(-h + r, h - r, float(i) / div))
	o.append_array([h - r, h - r * 0.35, h])
	return o

func quad(a: Vector3, b: Vector3, d: Vector3, e: Vector3, col: Color, emit := 0.0, snow := 0.0) -> MK:
	if _noting: _notes.append([&"quad", [a, b, d, e, col, emit, snow]]); return self
	var nn := (b - a).cross(d - a).normalized()
	var base := v.size()
	for p: Vector3 in [a, b, d, e]: _vert(p, nn, Transform3D.IDENTITY, Basis.IDENTITY, col, Vector2.ZERO, Vector2(emit, snow))
	_tri(base, base + 1, base + 2); _tri(base, base + 2, base + 3)
	return self

func append(o: MK, xf: Transform3D) -> MK:
	if _noting: _notes.append([&"append", [o, xf]]); return self
	o.work()
	var base := v.size()
	var nb := _nb(xf)
	for i in o.v.size():
		v.append(xf * o.v[i]); n.append((nb * o.n[i]).normalized())
	c.append_array(o.c); u.append_array(o.u); u2.append_array(o.u2)
	for i in o.ix: ix.append(i + base)
	return self

func scaled(k: float) -> MK:
	if _noting: _notes.append([&"scaled", [k]]); return self
	for i in v.size(): v[i] *= k
	return self

func mesh(mat: Material = null) -> ArrayMesh:
	work()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = n; arr[Mesh.ARRAY_COLOR] = c
	arr[Mesh.ARRAY_TEX_UV] = u; arr[Mesh.ARRAY_TEX_UV2] = u2; arr[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	if mat: m.surface_set_material(0, mat)
	return m

func node(mat: Material, shadow := true) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh(mat)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi

## Colour one cube of the grid, by its cell. Whatever is drawn last wins.
func dot(c: Vector3i, s: float, col: Color, emit := 0.0) -> MK:
	return box(Transform3D(Basis(), (Vector3(c) + Vector3.ONE * 0.5) * s), Vector3.ONE * s * 0.46, s * 0.01, col, emit)

## The same shape, built from little cubes `s` metres wide.
static var later: Array = []; static var defer := false      # while true, cubes() only notes the work down; see Kid.dress
func cubes(s: float, mat: Material, shadow := true, line := false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	if defer: later.append([self, s, mi, mat, line])
	else: mi.mesh = Vox.build(Vox.outward(Vox.new().sample(self, s).arrays(s), line), mat)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.layers = 3 if shadow else 1   # layer 2 = seen by the sun's shadow map; everything still is in the ray grid
	return mi

## Whatever `make` builds in the middle of play is modelled on spare processor cores. Its nodes are there at once, their cubes a few pictures
## later; `then` is called when they are. Hands back what `make` hands back.
static func soon(make: Callable, then := Callable()) -> Variant:
	var was := defer; var keep := later; defer = true; later = []; var o: Variant = make.call(); var todo := later; defer = was; later = keep; _fill(todo, then); return o
## How many cores may help: two are left for the game itself.
static func hands() -> int: return clampi(OS.get_processor_count() - 2, 1, 6)
static var _jobs: Array[int] = []; static var _over := false
## Somebody closes the game. Whoever is still building puts the tools down (pictures on their way to the disk: darkroom.gd): a spare core that goes on working while
## everything around it is being taken down brings the whole program to a fall.
static func settle() -> void:
	_over = true; for j: int in _jobs: WorkerThreadPool.wait_for_group_task_completion(j)
	_jobs.clear(); _over = false
## Only the mesh, for something that stands in many places. The thing it came in is thrown away: left lying about, it brought the game down when it was closed.
static func only(n: MeshInstance3D) -> Mesh: var m := n.mesh; n.free(); return m
static func _fill(todo: Array, then: Callable) -> void:
	if not todo.is_empty():
		var made := []; made.resize(todo.size()); var tree := Engine.get_main_loop() as SceneTree; await tree.process_frame      # whoever asked is still busy with this picture
		var job := WorkerThreadPool.add_group_task(func(i: int) -> void: var q: Array = todo[i]; made[i] = Vox.outward(Vox.new().sample(q[0], q[1]).arrays(q[1]), q[4]) if not _over else null, todo.size(), hands(), true); _jobs.append(job)
		while job in _jobs and not WorkerThreadPool.is_group_task_completed(job): await tree.process_frame
		if not job in _jobs: return
		_jobs.erase(job); WorkerThreadPool.wait_for_group_task_completion(job)
		for i in todo.size(): if is_instance_valid(todo[i][2]): (todo[i][2] as MeshInstance3D).mesh = Vox.build(made[i], todo[i][3])
	if then.is_valid(): then.call()
