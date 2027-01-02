class_name Pets
extends Node3D
## Everybody small who lives with you: who they are, who walks behind whom, and who is minding the fire. New ones come from Paws & Whiskers on the Lane.

var all: Array[Pet] = []; var told := false; var _hint := 90.0
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE
func has(k: String) -> bool: return find(k) != null
func find(k: String) -> Pet:
	for q in all: if q.id == k: return q
	return null
func add(k: String, title := "", home := false) -> Pet:
	var x: Pet = MK.soon(func() -> Pet: var q := Pet.new(k); q.title = title; q.home = home; add_child(q); return q); x.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; all.append(x); line_up(); return x
func clear() -> void:
	for q in all: q.queue_free()
	all.clear()
## Whoever comes along walks in a row: the first behind you, the next behind the first.
func line_up() -> void:
	var n := {}
	for q in all: if not q.home and q.act != "off": var k: Variant = q.pal; q.line = n.get(k, 0); n[k] = q.line + 1
func before(x: Pet) -> Vector3:
	if House.room(x) == 3: return G.grocery.mat(x)      # in a shop you wait on the mat
	if x.line > 0: for q in all: if q != x and not q.home and q.pal == x.pal and q.line == x.line - 1 and House.room(q) == House.room(x): return q.position - (Basis(Vector3.UP, q.yaw) * Vector3(0, 0, -0.55))
	var p := x.pal; var back := Basis(Vector3.UP, p.yaw) * Vector3(0.45 * x._side, 0, 0.95); return G.world.push_out(p.position + back, 0.15) if p.vel.length() < 0.6 else p.position - G.flat(p.vel).normalized() * 1.1
func nook_free(i: int, but: Pet) -> bool:
	var at: Vector3 = House.O + Pet.NOOKS[i][0]; return not all.any(func(q: Pet) -> bool: return q != but and q.home and (q.nook == i or q.position.distance_to(at) < 0.35)) and not G.players.any(func(p: Player) -> bool: return House.here(p) and G.flat(p.position - at).length() < 0.55) and not (i == 0 and House.here(G.dog))
func step(dt: float) -> void:
	if not told and all.is_empty() and G.house.been and G.goods.cones >= 12 and G.main.state == "play": # once, and never again
		_hint -= dt; if _hint < 0.0: _hint = 10.0; var p := G.players[0]; if G.ui.quiet() and not p.in_fight and not House.here(p) and p.mode == "free": told = true; G.turn(p, func() -> void: G.ui.toast("Paws & Whiskers on Lantern Lane is looking for homes for a few small somebodies.", 7.0)); G.main.save_game()
	var busy := G.players.any(func(p: Player) -> bool: return House.here(p))
	for q in all: if busy or not q.home or q.act == "off" or not House.here(q): G.be(q.pal if q.pal and is_instance_valid(q.pal) and q.pal in G.players else G.players[0]); q.step(dt)
	G.home()
	for i in all.size(): for j in i: # they leave each other room
		var a := all[i]; var b := all[j]; var e := G.flat(a.position - b.position); var l := e.length(); if l < 0.30 and a.high < 0.1 and b.high < 0.1 and absf(a.position.y - b.position.y) < 0.5: var d := (e / l if l > 0.01 else Vector3.RIGHT) * minf(0.30 - l, dt) * 0.5; a.position += d; b.position -= d
## You go through the door, and whoever comes along comes along.
func follow(p: Player, into: bool) -> void:
	var i := 0
	for q in all: if not q.home and q.pal == p and House.here(q) != into: i += 1; q.place(G.world.push_out(p.position + Basis(Vector3.UP, p.yaw) * Vector3(0.35 * q._side, 0, 0.35 * i), 0.15), p.yaw)
func lose(p: Player) -> void:
	for q in all: if q.pal == p: q.pal = G.players[0] if G.players[0] != p else null
	line_up()
func morning() -> void:
	for q in all:
		q.pet = 0.0; q.act = "sit"; q.pal = q.pal if q.pal and is_instance_valid(q.pal) and q.pal in G.players else G.players[0]; if q.home: q._to_nook()
		else: var a := G.players[0].position + Vector3(randf_range(-0.9, 0.9), 0, randf_range(0.6, 1.4)); a = G.world.push_out(a, 0.15); q.place(a, randf() * TAU)
	line_up()
## The closest one within reach: pet it, or ask it to stay or to come.
func close(p: Player) -> float: return all.reduce(func(o: float, q: Pet) -> float: return minf(o, q.position.distance_to(p.position)), INF)
func offer(p: Player) -> Array:
	var best: Pet = null; var far := 0.95
	for q in all: var d := q.position.distance_to(p.position); if d < far and q.pet <= 0.0 and q.act != "off" and House.room(q) == House.room(p): far = d; best = q
	if best == null or p.in_fight or p.vel.length() > 2.0: return []
	return ["interact", "Pet %s" % best.called(), best.do_pet, "roll", "Come along" if best.home else "Stay at home", best.ask.bind(not best.home)]

## The big ones and the old friends can do that as well. `who` has `home` (Biscuit, the cat) or `stays` (too big for the door: they wait in the yard).
func other(who: Node3D, p: Player) -> Array:
	var yes: bool = who.home if who == G.dog or who == G.cat else who.stays; var n: String = "Biscuit" if who == G.dog else who.called(); return ["roll", ("Come along" if yes else "Stay at home"), _tell.bind(who, not yes, n, p)]
func _tell(who: Node3D, yes: bool, n: String, p: Player) -> void:
	n = Friends._cap(n); p.pack_t = -1.0; G.fx.hearts(who.position + Vector3.UP * 0.8, 3); G.sfx.ui("done", -8.0, 1.2)
	if who == G.dog:
		G.dog.home = yes; G.dog.pal = p; if yes: G.dog.to_rug()
	elif who == G.cat:
		G.cat.home = yes; if yes: G.cat.move_in()
	else: who.stays = yes
	G.ui.toast(("%s stays at home, by the fire." % n if who in [G.dog, G.cat] else "%s waits by your door from now on." % n) if yes else "%s comes along!" % n, 3.5); G.main.save_game()

# ---------------------------------------------------------------- at Paws & Whiskers
const PIX := {"bunny": ["..a..a..", "..a..a..", "..a..a..", ".aaaaaa.", ".akaaka.", ".aawwaa.", "..awwa..", "...aa..."], "fox": ["a......a", "aa....aa", "aaaaaaaa", "akaaaaka", "wwaaaaww", ".wwwwww.", "..wkkw..", "...ww..."], "penguin": ["..bbbb..", ".bbbbbb.", ".bkwwkb.", ".bwoowb.", ".rrrrrr.", "bbwwwwbb", "bbwwwwbb", ".boo.oo."], "hedgehog": ["..cccc..", ".cccccc.", "cccccccc", "ccwwwwcc", "cwkwwkwc", ".wwwwww.", "..wkkw..", "...ww..."], "duckling": ["...yy...", "..yyyy..", ".yyyyyy.", ".ykyyky.", ".yyooyy.", "..yooy..", ".yyyyyy.", "..o..o.."], "panda": ["w......w", "wa....aw", "aaaaaaaa", "awaaaawa", "akwaawka", "wwwwwwww", ".awkkwa.", "..awwa.."]}
const INK := {"a": {"bunny": "d8c6b0", "fox": "e07a38", "panda": "b9572f"}, "b": "39425c", "c": "7b5b47", "k": "2c2028", "w": "fbf4ea", "o": "f08a30", "r": "d9534a", "y": "ffd24d"}
static func icon(ci: CanvasItem, k: String, at: Vector2, u: float) -> void:
	for y in 8: for x in 8: var c: String = PIX[k][y][x]; if c != ".": var q: Variant = INK[c]; ci.draw_rect(Rect2(at + Vector2(x, y) * u, Vector2.ONE * u), Color((q[k] if q is Dictionary else q) as String))
func shop(back: Callable, note := "") -> void:
	var ui := G.ui; var v := ui._open("pets", Control.PRESET_CENTER, Vector2.ZERO, 860); v.add_theme_constant_override("separation", 9); var h := HBoxContainer.new(); v.add_child(h); var t := ui.label("Somebody to take home", 30, UI.ROSE, 700); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(t); h.add_child(ui.label("%d pine cones" % G.goods.cones, 20, UI.INK, 700))
	v.add_child(ui.label(note if note != "" else "They come along, or stay at home by the fire. You can ask them any time.", 17, UI.INK, 500)); var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 12); g.add_theme_constant_override("v_separation", 8); v.add_child(g); var first: Button
	for k: String in Pet.KINDS:
		var q: Dictionary = Pet.KINDS[k]; var mine := find(k); var b := ui.button("", _adopt.bind(k, back)); b.custom_minimum_size = Vector2(418, 74); b.set_meta("item", k); var r := HBoxContainer.new(); r.set_anchors_preset(Control.PRESET_FULL_RECT); r.offset_left = 14; r.offset_right = -14; r.mouse_filter = Control.MOUSE_FILTER_IGNORE; r.add_theme_constant_override("separation", 12); b.add_child(r)
		var pic := Control.new(); pic.custom_minimum_size = Vector2(56, 56); pic.size_flags_vertical = Control.SIZE_SHRINK_CENTER; pic.mouse_filter = Control.MOUSE_FILTER_IGNORE; pic.draw.connect(func() -> void: pic.draw_rect(Rect2(0, 4, 56, 48), Color("b7c8e2")); pic.draw_rect(Rect2(4, 0, 48, 56), Color("b7c8e2")); icon(pic, k, Vector2(4, 4), 6.0)); r.add_child(pic); var m := VBoxContainer.new(); m.mouse_filter = Control.MOUSE_FILTER_IGNORE; m.alignment = BoxContainer.ALIGNMENT_CENTER; m.size_flags_horizontal = Control.SIZE_EXPAND_FILL; m.add_theme_constant_override("separation", -3); r.add_child(m)
		m.add_child(ui.label(mine.called() if mine else q.name, 18, UI.INK, 700)); m.add_child(ui.label(("At home by the fire." if mine.home else "Comes along with %s." % (mine.pal.kname if mine.pal and G.party.together() else "you")) if mine else q.say, 14, UI.MUTE.darkened(0.15), 500)); r.add_child(ui.label("" if mine else str(q.cost), 22, UI.INK, 700)); g.add_child(b); if first == null: first = b
	v.add_child(ui.button("Back", back, true)); ui._back = back; ui._focus(first)
func _adopt(k: String, back: Callable) -> void:
	var mine := find(k); if mine: mine.pal = G.player; mine.home = not mine.home; line_up(); if mine.home: mine._to_nook()
	if mine: G.main.save_game(); shop(back, "%s %s." % [Friends._cap(mine.called()), "is on the way home" if mine.home else "comes along"]); return
	var cost: int = Pet.KINDS[k].cost; if G.goods.cones < cost: shop(back, "That takes %d more pine cones. They'll wait for you." % (cost - G.goods.cones)); return
	name_page(k, back)
func name_page(k: String, back: Callable) -> void:
	var ui := G.ui; var who := G.player; var q: Dictionary = Pet.KINDS[k]; var v := ui._open("names", Control.PRESET_CENTER, Vector2.ZERO, 520); v.add_child(ui.label("What is %s called?" % (find(k).called() if has(k) else q.name.to_lower()), 28, UI.ROSE, 700)); var g := GridContainer.new(); g.columns = 3; g.add_theme_constant_override("h_separation", 10); g.add_theme_constant_override("v_separation", 8); v.add_child(g); var first: Button
	for n: String in Pet.NAMES: if all.all(func(o: Pet) -> bool: return o.title != n or o.id == k): var b := ui.button(n, func() -> void: _named(k, n, who, back), false, 20); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; g.add_child(b); if first == null: first = b
	v.add_child(ui.button("Not today" if not has(k) else "Leave it", back if has(k) else shop.bind(back), true)); ui._back = back if has(k) else shop.bind(back); ui._focus(first)
func _named(k: String, n: String, who: Player, back: Callable) -> void:
	if has(k): find(k).title = n; G.main.save_game(); back.call(); return
	var cost: int = Pet.KINDS[k].cost; G.goods.cones -= cost; G.ui.purse(-cost); var x := add(k, n); x.pal = who; var p := G.world.push_out(who.position + Basis(Vector3.UP, who.yaw) * Vector3(0.6, 0, 0.5), 0.15); x.place(p, who.yaw); line_up(); G.sfx.ui("done", -5.0); G.days.fact("adopted", n); G.days.note("%s lives with %s now. %s" % [n, "us" if G.party.together() else "me", q_say(k)]); G.main.save_game(); G.main.resume(); G.turn(who, func() -> void: G.ui.toast("%s comes with you. %s says whether to stay at home or come along." % [n, Keys.of("roll", who)], 6.0))
static func q_say(k: String) -> String: return Pet.KINDS[k].say
func note() -> String:
	var in_ := all.filter(func(q: Pet) -> bool: return q.home).map(func(q: Pet) -> String: return Friends._cap(q.called())); var out := all.filter(func(q: Pet) -> bool: return not q.home).map(func(q: Pet) -> String: return Friends._cap(q.called())); var o := PackedStringArray()
	if not in_.is_empty(): o.append(", ".join(in_) + (" is" if in_.size() == 1 else " are") + " at home by the fire.")
	if not out.is_empty(): o.append(", ".join(out) + (" comes" if out.size() == 1 else " come") + " along.")
	return " ".join(o)
func dump() -> Dictionary:
	var own := {}; var at := {}; for q in all: own[q.id] = q.title; at[q.id] = int(q.home)
	return {"own": own, "home": at, "dog": int(G.dog.home), "cat": int(G.cat.home), "uni": int(G.uni.stays), "dragon": int(G.dragon.stays), "told": int(told)}
func restore(d: Dictionary) -> void:
	clear(); var own: Dictionary = d.get("own", {}); var at: Dictionary = d.get("home", {})
	for k: Variant in own: if k is String and Pet.KINDS.has(k) and not has(k): add(k, str(own[k]).substr(0, 14), int(at.get(k, 0)) != 0)
	G.dog.home = int(d.get("dog", 0)) != 0; G.cat.home = int(d.get("cat", 0)) != 0; G.uni.stays = int(d.get("uni", 0)) != 0; G.dragon.stays = int(d.get("dragon", 0)) != 0; told = int(d.get("told", 0)) != 0; morning()
