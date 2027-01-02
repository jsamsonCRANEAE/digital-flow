class_name Evening
extends Node
## When all five have told their stories, there is one evening with everybody at the fire. It waits for whichever evening you like.
## House rules: nobody calls it an ending, it can be left and picked up again, and there is a seat for each of you.

const PLACE := {"Juniper": 0, "Bram": 2, "Wren": 4, "Otis": 6}      # one to a log, so that everybody can sit next to somebody
const STUMP := Vector2(-2.8, 0.0)                                  # Pip's. The snow is just tall
var s := ""                      # "" stories to come, open: Juniper has something to ask, want: any evening now, done
var blue: Array = []             # who wears the blue mitten (turning.gd)
var at := 0                      # how far the evening had come when somebody got up
var _m := 6; var _wait := 0.0; var _late := 0.0; var _asked := false; var _stump: Node3D

func reset() -> void:
	s = ""; blue = []; at = 0; _wait = 0.0; _late = 0.0; _asked = false
	if _stump: _stump.visible = false; G.world.dyn.erase(_stump.get_meta("col")); _stump.queue_free(); _stump = null
func morning() -> void:
	_wait = 0.0; _late = 0.0; _asked = false; at = 0
	if s == "" and Friends.STORY.keys().all(G.friends.finished): s = "open"
func on() -> bool: return s == "want" and not G.feast.busy() and not G.visit.busy() and G.world.night > 0.8 and G.fight.state == "off" and G.main.state == "play"
func talking() -> bool: return G.friends.kind == "evening" and G.friends.who != null
func invited() -> void: s = "want"; G.sfx.ui("point", -10.0, 0.8); G.days.note("Juniper is saving us all a seat by the fire, some evening."); G.ui.refresh_list(); G.main.save_game()

# ---------------------------------------------------------------- finding a seat
func spot(i: int) -> Vector3: return G.world.at(STUMP.x, STUMP.y) if i == 8 else G.world.seats[i]
func _yours(i: int) -> bool: return G.players.any(func(p: Player) -> bool: return p.mode == "sit" and G.flat(p.position - spot(i)).length() < 0.5)
func _seat_for(n: Npc) -> int:
	if n.kname == "Pip": return 8
	var used: Array = G.main.npcs.filter(func(x: Npc) -> bool: return x != n and x.act in ["fire", "post"] and x.seat >= 0).map(func(x: Npc) -> int: return x.seat)
	if n.act in ["fire", "post"] and n.seat >= 0 and n.seat < 8 and not n.seat in used and not _yours(n.seat): return n.seat
	var first: int = PLACE[n.kname]
	for i: int in [first, first ^ 1] + range(8): if not i in used and not _yours(i): return i
	return -1
func place(n: Npc) -> void:
	var i := _seat_for(n); if i < 0: return
	if n.act in ["fire", "post"] and n.seat == i: n.act = "post"; n.goal = spot(i); n.act_t = 60.0; return
	if n.mode == "angel": n.get_up()
	elif n.mode == "sit": n.mode = "free"; n.position += G.flat(n.position).normalized() * 0.15
	n.act = "post"; n.seat = i; n.goal = spot(i); n.act_t = 60.0; n.charge = -1.0; n.stuck = 0.0
## Whoever is far off and out of sight has set out a while ago.
func _nearer(n: Npc) -> void:
	if n.mode != "free" or G.flat(n.position).length() < 14.0 or G.far(n.position) < 12.0 or G.seen(n.position + Vector3.UP, 60.0): return
	for k in 12:
		var a := k * TAU / 12.0 + 0.2; var q := G.world.at(cos(a) * 11.0, sin(a) * 11.0)
		if G.far(q) > 7.0 and not G.seen(q + Vector3.UP, 60.0) and G.flat(G.world.push_out(q, 0.3) - q).length() < 0.05: n.position = q; n.vel = Vector3.ZERO; n.reset_physics_interpolation(); return

# art: an upturned log, for whoever is small
func _put_stump() -> void:
	if _stump or not s in ["want", "done"]: return
	var looking := G.main.state == "play" and G.seen(spot(8), 40.0); var pip := G.friends.npc("Pip"); if looking and not (on() and G.flat(pip.position - spot(8)).length() < 2.5): return      # Pip rolls it over, if nobody could be looking the other way
	var m := MK.new().of(MK.WOOD).cyl(Vector3(0, -0.05, 0), Vector3(0, 0.40, 0), 0.25, 0.23, World.LOG2, 13).cyl(Vector3(0, 0.40, 0), Vector3(0, 0.43, 0), 0.20, 0.20, Color("d8b48a"), 13); m.of(MK.PLAIN)
	_stump = m.cubes(0.03, G.soft_mat); _stump.position = spot(8); add_child(_stump); _stump.set_meta("col", G.world.dyn_circle(STUMP.x, STUMP.y, 0.26, 0.42, "seat", null))
	if looking: G.fx.burst(spot(8) + Vector3.UP * 0.1, Vector3.UP, 1.2); G.sfx.play("hit1", spot(8), -8.0, 0.7); _stump.scale = Vector3.ONE * 0.05; _stump.create_tween().tween_property(_stump, "scale", Vector3.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

# ---------------------------------------------------------------- the evening itself
func tick(dt: float) -> void:
	_put_stump()
	if not on(): _wait = 0.0; _late = 0.0; return
	if talking(): return
	for n: Npc in G.main.npcs:
		if n.in_fight or n.rascal > 0.0 or n.stun > 0.0 or n.plop > 0.0 or n.mode == "sled" or n == G.friends.who: continue
		place(n); _nearer(n)
	var sat := G.players.filter(func(p: Player) -> bool: return p.mode == "sit" and p.cozy > 0.8 and G.flat(p.position).length() < 4.5)
	if sat.is_empty(): _wait = 0.0; _late = 0.0; return
	var here: Array = G.main.npcs.filter(func(n: Npc) -> bool: return n.mode == "sit" and n.act == "post")
	if here.size() < G.main.npcs.size():
		_late += dt
		if _late > 30.0: for n: Npc in G.main.npcs: if n.mode == "free" and n.act == "post" and not n.in_fight: n.position = n.goal
		return
	_wait += dt
	if sat.size() == G.about().size() or _wait > 30.0: begin(sat)
	elif not _asked and _wait > 1.0:
		_asked = true; var up := G.about().filter(func(p: Player) -> bool: return not p in sat).map(func(p: Player) -> String: return p.kname)
		G.friends.npc("Juniper").say("There's a seat for %s, too. No hurry." % (up[0] if up.size() == 1 else ", ".join(up.slice(0, -1)) + " and " + up[-1]), 5.0)
func words(cups: int) -> Array:
	var o := []
	for q: Array in Lines.EVENING: if G.friends._so(q[0]): o.append((q[1] as String).replace("{m}", Lines.MUGS[clampi(cups - 6, 0, 3)]).replace("{cat}", G.cat.called("Bram")))
	return o
func begin(sat: Array) -> void:
	var fr := G.friends; _m = 5 + sat.size()
	for p: Player in sat: p.mug = 120.0; p.warm = 120.0
	for n: Npc in G.main.npcs: n.mug = 240.0
	fr.stop(); fr.lines = words(_m); fr.kind = "evening"; fr.talker = sat[0]; fr.k = clampi(at, 0, fr.lines.size() - 1) - 1; fr.who = fr.npc("Juniper"); G.sfx.ui("pickup", -8.0, 0.8); fr.next()
## The last line is out. Tomorrow the light has turned, and everything goes on.
func finish() -> void:
	s = "done"; at = 0; G.days.turned = G.days.n + 1
	G.days.note("%s mugs round one fire. The days are getting longer, and the %s is staying." % [Lines.MUGS[clampi(_m - 6, 0, 3)], "snow" if G.season.now == Season.WINTER else "grass"])
	for p in G.players: if G.flat(p.position).length() < 8.0: G.days.fact("evening", _m, p)
	G.world.release_lanterns(24); G.sfx.ui("win", -7.0, 0.85); G.ui.banner("%s mugs" % Lines.MUGS[clampi(_m - 6, 0, 3)], "Stay as long as you like. The night waits for you.", 7.0)
	for n: Npc in G.main.npcs: n.act_t = 150.0 + randf() * 40.0
	G.ui.refresh_list(); G.main.save_game()
## The free seats come before a chat with whoever sits beside them.
func offer(p: Player) -> Array:
	if not on(): return []
	for i in 8:
		if G.flat(p.position - spot(i)).length() < 1.0 and not _yours(i) and not G.main.npcs.any(func(n: Npc) -> bool: return n.act in ["fire", "post"] and n.seat == i): return ["interact", "Sit by the fire", func() -> void: p.sit_at(spot(i), -spot(i))]
	return []

func restore(d: Dictionary) -> void:
	reset(); s = str(d.get("eve", "")); blue = d.get("blue", []).duplicate()
	if s == "" and Friends.STORY.keys().all(G.friends.finished): s = "open"
	if not blue.is_empty() and G.party: for p in G.players: G.main.dress(p)
