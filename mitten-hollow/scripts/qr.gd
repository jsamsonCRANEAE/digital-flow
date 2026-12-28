class_name Qr
extends RefCounted
## A square that a phone can read. Bytes only, error correction M, versions 1 to 5: enough for any address in a home network.

const DATA := [16, 28, 44, 64, 86]; const ECC := [10, 16, 26, 18, 24]; const BLOCKS := [1, 1, 1, 2, 2]; const ALIGN := [0, 18, 22, 26, 30]
static var _exp: PackedInt32Array; static var _log: PackedInt32Array

static func _field() -> void:
	if not _exp.is_empty(): return
	_exp.resize(512); _log.resize(256); var x := 1
	for i in 255: _exp[i] = x; _log[x] = i; x <<= 1; x = x ^ 0x11D if x > 255 else x
	for i in range(255, 512): _exp[i] = _exp[i - 255]
static func _mul(a: int, b: int) -> int: return 0 if a == 0 or b == 0 else _exp[_log[a] + _log[b]]
static func _check(d: PackedByteArray, n: int) -> PackedByteArray:
	var g := PackedInt32Array([1])
	for i in n:
		var h := PackedInt32Array(); h.resize(g.size() + 1); h.fill(0)
		for k in g.size(): h[k] ^= g[k]; h[k + 1] ^= _mul(g[k], _exp[i])
		g = h
	var r := PackedByteArray(); r.resize(n); r.fill(0)
	for b in d:
		var f := b ^ r[0]; r.remove_at(0); r.append(0)
		for k in n: r[k] = r[k] ^ _mul(g[k + 1], f)
	return r

## Rows of true (dark) and false. Empty if the text is too long.
static func make(text: String) -> Array:
	_field(); var t := text.to_utf8_buffer(); var v := 0; while v < 5 and t.size() > DATA[v] - 2: v += 1
	if v == 5: return []
	var bits: Array[int] = []; var put := func(x: int, n: int) -> void: for i in range(n - 1, -1, -1): bits.append((x >> i) & 1)
	put.call(4, 4); put.call(t.size(), 8); for b in t: put.call(b, 8)
	for i in mini(4, DATA[v] * 8 - bits.size()): bits.append(0)
	while bits.size() % 8: bits.append(0)
	var d := PackedByteArray(); for i in range(0, bits.size(), 8): var x := 0; for k in 8: x = x * 2 + bits[i + k]; if k == 7: d.append(x)
	var pad := 0xEC; while d.size() < DATA[v]: d.append(pad); pad ^= 0xEC ^ 0x11
	var parts := []; var checks := []; var each: int = DATA[v] / BLOCKS[v]
	for i in BLOCKS[v]: var p := d.slice(i * each, (i + 1) * each); parts.append(p); checks.append(_check(p, ECC[v]))
	var all := PackedByteArray(); for k in each: for p: PackedByteArray in parts: all.append(p[k])
	for k in ECC[v]: for p: PackedByteArray in checks: all.append(p[k])
	var n := 21 + 4 * v; var best := []; var low := 1 << 30
	for mask in 8: var m := _draw(n, v, all, mask); var c := _ugly(m, n); if c < low: low = c; best = m
	return best

static func _draw(n: int, v: int, all: PackedByteArray, mask: int) -> Array:
	var m := []; var fix := []; for y in n: var a := []; a.resize(n); a.fill(false); m.append(a); fix.append(a.duplicate())
	var set_ := func(x: int, y: int, on: bool) -> void: if x >= 0 and y >= 0 and x < n and y < n: m[y][x] = on; fix[y][x] = true
	for q: Array in [[3, 3], [n - 4, 3], [3, n - 4]]: # the three eyes
		for dy in range(-4, 5): for dx in range(-4, 5): var r := maxi(absi(dx), absi(dy)); set_.call(q[0] + dx, q[1] + dy, r != 2 and r != 4)
	for i in range(8, n - 8): set_.call(i, 6, i % 2 == 0); set_.call(6, i, i % 2 == 0)
	if v > 0: for dy in range(-2, 3): for dx in range(-2, 3): set_.call(ALIGN[v] + dx, ALIGN[v] + dy, maxi(absi(dx), absi(dy)) != 1)
	var f := mask; var r := f; for i in 10: r = (r << 1) ^ ((r >> 9) * 0x537)      # level M is 00
	var w := ((f << 10) | r) ^ 0x5412
	for i in 15:
		var on := (w >> i) & 1 == 1
		if i < 6: set_.call(8, i, on)
		elif i == 6: set_.call(8, 7, on)
		elif i == 7: set_.call(8, 8, on)
		elif i == 8: set_.call(7, 8, on)
		else: set_.call(14 - i, 8, on)
		if i < 8: set_.call(n - 1 - i, 8, on)
		else: set_.call(8, n - 15 + i, on)
	set_.call(8, n - 8, true); var at := 0; var up := true; var x := n - 1
	while x > 0:
		if x == 6: x = 5
		for k in n:
			var y := n - 1 - k if up else k
			for dx in 2:
				if fix[y][x - dx]: continue
				var on := at < all.size() * 8 and (all[at >> 3] >> (7 - (at & 7))) & 1 == 1; at += 1; m[y][x - dx] = on != _mask(mask, x - dx, y)
		up = not up; x -= 2
	return m
static func _mask(k: int, x: int, y: int) -> bool:
	match k:
		0: return (x + y) % 2 == 0
		1: return y % 2 == 0
		2: return x % 3 == 0
		3: return (x + y) % 3 == 0
		4: return (y / 2 + x / 3) % 2 == 0
		5: return (x * y) % 2 + (x * y) % 3 == 0
		6: return ((x * y) % 2 + (x * y) % 3) % 2 == 0
	return ((x + y) % 2 + (x * y) % 3) % 2 == 0
## Long runs and big blocks are hard to read, and so is much more of one colour.
static func _ugly(m: Array, n: int) -> int:
	var c := 0; var dark := 0
	for turn in 2:
		for i in n:
			var run := 0; var was := false; var last := 0
			for k in n:
				var on: bool = m[i][k] if turn == 0 else m[k][i]; dark += int(on and turn == 0)
				if k > 0 and on == was: run += 1; c += 3 if run == 5 else (1 if run > 5 else 0)
				else: run = 1
				was = on; last = ((last << 1) | int(on)) & 0x7FF; if k >= 10 and last in [0x5D0, 0x05D]: c += 40
	for y in n - 1: for x in n - 1: if m[y][x] == m[y][x + 1] and m[y][x] == m[y + 1][x] and m[y][x] == m[y + 1][x + 1]: c += 3
	return c + int(absf(dark * 100.0 / (n * n) - 50.0) / 5.0) * 10
