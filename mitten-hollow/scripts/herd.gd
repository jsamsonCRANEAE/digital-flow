class_name Herd
extends RefCounted
## Six unicorns of the woods. One or two are about on any day, always in the same part of the hollow, never in quite the same place.
## None of them is ever gone for good: whoever is not about today is about again soon. The last one only shows itself when the other five are home.

const KINDS := {
	"frost": {"name": "Frost", "coat": Color("dceefb"), "hair": [Color("8fd0ff"), Color("5a9be8"), Color("c4e6ff"), Color("ffffff"), Color("7fe0ee")], "gold": Color("d4e4f2"), "rug": Color("4a78b8"), "spots": [Vector2(-59.5, -13.5), Vector2(-57.5, 11), Vector2(-59, -6), Vector2(-52.5, 1)]},
	"conker": {"name": "Conker", "coat": Color("a8683f"), "hair": [Color("ffb066"), Color("e8703a"), Color("ffd08a"), Color("c8482e"), Color("ffe0a8")], "gold": Color("ffb84a"), "rug": Color("b5442e"), "spots": [Vector2(14, -80.5), Vector2(8, -73), Vector2(21.5, -104.5), Vector2(59, -97)]},
	"fern": {"name": "Fern", "coat": Color("d3e6bd"), "hair": [Color("4fa86a"), Color("8ccf6a"), Color("2f7d5a"), Color("c4e27a"), Color("eef7b0")], "gold": Color("e6d070"), "rug": Color("7a5a3a"), "spots": [Vector2(-43.5, -47), Vector2(-47, -39), Vector2(-47, -32), Vector2(-40, -38.5)]},
	"rosehip": {"name": "Rosehip", "coat": Color("ffcfdc"), "hair": [Color("ff5f8f"), Color("ff96b4"), Color("d8386a"), Color("ffc0a0"), Color("ffe3ea")], "gold": Color("ffc2a0"), "rug": Color("a83a5c"), "spots": [Vector2(-33, 35), Vector2(-44.5, 31), Vector2(-20.5, 18.5), Vector2(-25, 27)]},
	"midnight": {"name": "Midnight", "coat": Color("3d3a6e"), "hair": [Color("8a7bff"), Color("4fd0e8"), Color("c49bff"), Color("6a8cff"), Color("ffffff")], "gold": Color("dfe6ff"), "rug": Color("20305e"), "spots": [Vector2(15, 46.5), Vector2(-27.5, 45.5), Vector2(-31.5, 44.5), Vector2(-30.5, 40)], "dark": true},
	"honey": {"name": "Honey", "coat": Color("ffdf94"), "hair": [Color("fff1c4"), Color("ffc23c"), Color("fff8e4"), Color("f59a2a"), Color("ffffff")], "gold": Color("fff0b0"), "rug": Color("f7f0e0"), "spots": [Vector2(56.5, -26), Vector2(55.5, -20.5), Vector2(59.5, -10.5), Vector2(59.5, -2)], "last": true}}

var found: Array = []; var about: Array = []; var day := 0      # by id: at home in the meadow; somewhere in the woods today; which day that was decided
var out: Array[Wild] = []; var _t := 0.0; var _told := false; var _grass := {}; var _hoof := {}

func at_night(k: String) -> bool: return KINDS[k].get("dark", false)
## Who is about today. The same all day long, however often you come back to it.
func draw_lots(n: int) -> void:
	if day == n: return
	var was := about; day = n; var left := KINDS.keys().filter(func(k: String) -> bool: return not k in found and (not KINDS[k].get("last", false) or found.size() == KINDS.size() - 1))
	var new := left.filter(func(k: String) -> bool: return not k in was); var r := RandomNumberGenerator.new(); r.seed = hash([G.days.sow, n, 77])
	for i in range(new.size() - 1, 0, -1): var j := r.randi_range(0, i); var q: String = new[i]; new[i] = new[j]; new[j] = q
	about = new.slice(0, 2 if left.size() > 2 else 1)
	if about.is_empty() or about.all(at_night): for k: String in left: if not k in about and not at_night(k): about.append(k); break      # never a whole day without one, if there is one
	if about.is_empty(): about = left.slice(0, 1)
func morning() -> void:
	draw_lots(G.days.n); _told = false; _hoof.clear()
	for w in out.duplicate(): if not w.id in found and not w.id in about: _send_off(w)
	for k: String in found + about: if not at_night(k) or k in found or G.world.night > 0.6: _bring(k)
func _bring(k: String) -> void:
	for w in out: if w.id == k: w.morning(); return
	var w: Wild = MK.soon(func() -> Wild: var x := Wild.new(k); x.met = k in found; x.post = meadow(k) if x.met else Vector3.INF; x.spot = posmod(hash([G.days.sow, day, k]), KINDS[k].spots.size()); G.main.add_child(x); return x)
	w.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; out.append(w)
func _send_off(w: Wild) -> void:
	if w.rider: w.dismount()
	for p in G.players: if p.mount == w: p.mount = null
	out.erase(w); w.queue_free()

## A bit of open snow for everybody who has come home, on the way to the Lane.
func meadow(k: String) -> Vector3:
	if not _grass.has(k): var i := KINDS.keys().find(k); var a := i * TAU / 6.0; var q := G.days.open_spot(Vector2(15.0, 16.5) + Vector2(cos(a), sin(a)) * 3.6, 0.8); _grass[k] = G.world.at(q.x, q.y)
	return _grass[k]
## Its prints, from the open snow to where it stands. They have a little light of their own.
func track(at: Vector3) -> Array:
	var key := Vector2i(roundi(at.x), roundi(at.z)); if _hoof.has(key): return _hoof[key]
	var a := Vector2(at.x, at.z); var way := (World.HOME - a).normalized(); var o := []; for i in range(2, 17): var q := a + way * i * 1.15 + way.orthogonal() * (sin(i * 0.7) * 0.9 + (0.12 if i % 2 else -0.12)); if G.world.touch(G.world.at(q.x, q.y, 0.3), 0.1).is_empty(): o.append(G.world.at(q.x, q.y, 0.06)); G.trails.dab(o[-1], 0.10, 0.8)
	if o.is_empty(): o.append(at)
	_hoof[key] = o; return o
func offer(p: Player) -> Array:
	for w in out: var o := w.offer(p); if not o.is_empty(): return o
	return []
func lose(p: Player) -> void: for w in out: w.lose(p)
func step(dt: float) -> void:
	_t -= dt; if _t < 0.0: _t = 1.0; _dusk()
	for w in out.duplicate(): G.home(); w.step(dt)
	for i in out.size(): for j in range(i + 1, out.size() + 1): _part(out[i], out[j] if j < out.size() else G.uni, dt)
## They leave each other room.
func _part(a: Unicorn, b: Unicorn, dt: float) -> void:
	var e := G.flat(a.position - b.position); var l := e.length(); if l > 1.25 or a.air or b.air or not b.met: return
	for q: Array in [[a, 1.0], [b, -1.0]]: if q[0].rider == null and q[0].pet <= 0.0: var x: Vector3 = G.world.push_out(q[0].position + (e / l if l > 0.02 else Vector3.RIGHT) * q[1] * minf(1.25 - l, 1.4 * dt), 0.36); q[0].position = G.world.at(x.x, x.z)
## One of them only comes out after dark, and nobody ever sees it come or go.
func _dusk() -> void:
	for k: String in about: if at_night(k) and not k in found:
		var w: Wild = null; for x in out: if x.id == k: w = x
		if w == null and G.world.night > 0.75: _bring(k)
		elif w and G.world.night < 0.35 and G.far(w.position) > 20.0 and not G.seen(w.position + Vector3.UP, 60.0): _send_off(w)
func heard() -> void: if not _told: _told = true; G.ui.toast("Something heard you coming. Walk, don't run.", 4.5, true)
func met(w: Wild) -> void:
	found.append(w.id); about.erase(w.id); var n := found.size(); G.goods.earn(5, w.position + Vector3.UP * 0.4); G.days.fact("wild", w.title)
	var more := "There may be others." if n == 1 else ("That's %d of them now." % n if n < KINDS.size() - 1 else ("Five. And somebody golden was watching." if n < KINDS.size() else "That's all of them. All six."))
	G.ui.banner(w.title, "It walks with you today. From tomorrow on it lives in the meadow near the Lane. " + more, 7.0)
	for k: Kid in G.kids: if k.position.distance_to(w.position) < 14.0: k.cheer = 1.4
	G.main.save_game()
func note() -> String:
	var n := found.size(); return "All six of them are home." if n == KINDS.size() else ("%s so far. Somebody else leaves lights in the snow." % ["One", "Two", "Three", "Four", "Five"][n - 1])
func dump() -> Dictionary: return {"found": found.duplicate(), "about": about.duplicate(), "day": day}
func restore(d: Dictionary) -> void:
	for w in out.duplicate(): _send_off(w)
	found = (d.get("found", []) as Array).filter(func(k: Variant) -> bool: return k is String and KINDS.has(k)); about = (d.get("about", []) as Array).filter(func(k: Variant) -> bool: return k is String and KINDS.has(k) and not k in found); day = int(d.get("day", 0))
	_grass.clear(); morning()
