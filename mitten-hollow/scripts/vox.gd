class_name Vox
extends RefCounted
## Turns the smooth meshes from the MK workshop into little coloured cubes.
## Each triangle is sampled into a grid, hidden faces are dropped, and equal neighbours are merged.

const DIRS := [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0), Vector3i(0, 0, 1), Vector3i(0, 0, -1)]
var at := {}                                   # Vector3i -> index
var pos: Array[Vector3i] = []
var col := PackedInt32Array(); var emi := PackedFloat32Array(); var sno := PackedFloat32Array(); var nrm := PackedVector3Array(); var knd := PackedInt32Array()

func sample(mk: MK, s: float, xf := Transform3D.IDENTITY) -> Vox:
	mk.work(); var v := mk.v; var ix := mk.ix; var inv := 1.0 / s; var step := s * 0.62; var ident := xf == Transform3D.IDENTITY
	for t in range(0, ix.size(), 3):
		var a := v[ix[t]]; var b := v[ix[t + 1]]; var d := v[ix[t + 2]]
		if not ident: a = xf * a; b = xf * b; d = xf * d
		var e1 := b - a; var e2 := d - a
		var nn := e2.cross(e1); var ar := nn.length()
		if ar < 1e-9: continue
		nn /= ar
		var i0 := ix[t]
		var k := mk.c[i0].to_rgba32(); var em := mk.u2[i0].x; var sn := mk.u2[i0].y; var kd := int(mk.u[i0].x); var out := nn if mk.u[i0].y < 0.5 else Vector3.ZERO
		a = (a - nn * s * 0.3) * inv; e1 *= inv; e2 *= inv
		var m1 := ceili(e1.length() * s / step); var m2 := ceili(e2.length() * s / step)
		var m3 := ceili((e2 - e1).length() * s / step); m1 = maxi(m1, mini(m3, m2 + 1)); m2 = maxi(m2, 1); m1 = maxi(m1, 1)
		for i in m1 + 1:
			var f := float(i) / m1; var base := a + e1 * f; var lim := int((1.0 - f) * m2 + 0.001)
			for j in lim + (2 if mk.tight else 1):
				var c := Vector3i((base + e2 * (float(j) / m2 if j <= lim else 1.0 - f)).floor())
				var q: int = at.get(c, -1)
				if q < 0:
					at[c] = pos.size(); pos.append(c); col.append(k); emi.append(em); sno.append(sn); nrm.append(out); knd.append(kd)
				else: col[q] = k; emi[q] = em; sno[q] = sn; nrm[q] += out; knd[q] = kd
	return self

func mesh(s: float, mat: Material = null, line := false) -> ArrayMesh: return build(outward(arrays(s), line), mat)

## The ink line and the shine both need one shared "outwards" per corner; pack it into the spare UV.y (5 bits a channel, 0 = none).
## What the cube is made of sits above it, in the thousands: UV.y = stuff * 32768 + outwards, and + 1048576 where no ink line belongs.
static func outward(arr: Array, line := true) -> Array:
	var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var N: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]; var U: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV]; var sum := {}
	if V.is_empty(): return arr
	var inv := 1.0 / U[0].x
	for i in V.size(): var k := Vector3i((V[i] * inv).round()); sum[k] = (sum.get(k, Vector3.ZERO) as Vector3) + N[i]
	for i in V.size():
		var d: Vector3 = sum[Vector3i((V[i] * inv).round())]; d = d.normalized() if d.length_squared() > 0.01 else N[i]
		U[i].y += (0 if line else 1048576) + roundi((d.x + 1.0) * 15.0) + 32 * roundi((d.y + 1.0) * 15.0) + 1024 * roundi((d.z + 1.0) * 15.0)
	arr[Mesh.ARRAY_TEX_UV] = U; return arr

static func build(arr: Array, mat: Material = null) -> ArrayMesh:
	var m := ArrayMesh.new()
	if (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).is_empty(): return m
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	if mat: m.surface_set_material(0, mat)
	return m

func arrays(s: float) -> Array:
	var V := PackedVector3Array(); var N := PackedVector3Array(); var C := PackedColorArray(); var U := PackedVector2Array(); var U2 := PackedVector2Array(); var I := PackedInt32Array()
	var keys := PackedInt64Array(); keys.resize(pos.size()); var snowy := PackedFloat32Array(); snowy.resize(pos.size())
	for i in pos.size():
		var w := snappedf(sno[i], 0.25) if sno[i] > 0.05 and not at.has(pos[i] + Vector3i(0, 1, 0)) else 0.0
		snowy[i] = w; keys[i] = (col[i] & 0xffffffff) | (int(emi[i] * 16.0) << 34) | (int(w * 4.0) << 44) | (knd[i] << 50)
	for d in 6:
		var dv: Vector3i = DIRS[d]; var ax := 0 if dv.x != 0 else (1 if dv.y != 0 else 2); var a1 := (ax + 1) % 3; var a2 := (ax + 2) % 3
		var planes := {}
		for i in pos.size():
			var c := pos[i]
			if at.has(c + dv): continue
			var nn := nrm[i]; var l := nn.length()
			if l > 0.5 and nn.dot(Vector3(dv)) / l < -0.45: continue          # the inside of a hollow shell
			var pl: Dictionary = planes.get_or_add(c[ax], {})
			pl[Vector2i(c[a2], c[a1])] = i
		for p: int in planes:
			var pl: Dictionary = planes[p]; var cells := pl.keys(); cells.sort()
			for q: Vector2i in cells:
				if not pl.has(q): continue
				var i0: int = pl[q]; var k := keys[i0]; var w := 1; var h := 1
				while pl.has(Vector2i(q.x, q.y + w)) and keys[pl[Vector2i(q.x, q.y + w)]] == k: w += 1
				var go := true
				while go:
					for x in w:
						var qq := Vector2i(q.x + h, q.y + x)
						if not pl.has(qq) or keys[pl[qq]] != k: go = false; break
					if go: h += 1
				for y in h: for x in w: pl.erase(Vector2i(q.x + y, q.y + x))
				var o := Vector3.ZERO; o[ax] = p + (1 if dv[ax] > 0 else 0); o[a1] = q.y - 0.004; o[a2] = q.x - 0.004   # a hair of overlap hides T-junction pinholes
				var e1 := Vector3.ZERO; e1[a1] = w + 0.008
				var e2 := Vector3.ZERO; e2[a2] = h + 0.008
				var b := V.size(); var nv := Vector3(dv); var cc := Color.hex(col[i0] & 0xffffffff); var x2 := Vector2(emi[i0], snowy[i0])
				for vv: Vector3 in [o, o + e1, o + e1 + e2, o + e2]: V.append(vv * s); N.append(nv); C.append(cc); U.append(Vector2(s, knd[i0] * 32768)); U2.append(x2)
				if dv[ax] > 0: I.append_array([b, b + 2, b + 1, b, b + 3, b + 2])
				else: I.append_array([b, b + 1, b + 2, b, b + 2, b + 3])
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_COLOR] = C; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_TEX_UV2] = U2; arr[Mesh.ARRAY_INDEX] = I
	return arr
