class_name Naughty
extends Node3D
## Snowballs at people who are not playing. Everybody has up to five stars of their own, the wrong kind. They fade if you leave it at that, and they
## go at once if you say sorry to whoever it was. With five of them the whole village comes, and Santa, and then it snows from all sides until you
## lie in it. You wake up in your own bed and nothing is missing. House rules: it is always your own doing, nobody is ever hurt, nothing is lost.

const AT := [1, 2, 4, 6, 9]                 # this many snowballs for one star, two, three ...
const FADE := 25.0                          # seconds of good behaviour for a star to go out
const SAY := ["", "One star. That was cheeky.\n{n} saw exactly who it was.", "Two stars. A proper rascal.\n{n} isn't alone any more.", "Three stars. Trouble!\nEverybody close by is after you.", "Four stars. Santa has heard about it.\nYou could still say sorry."]
const SORRY := {"Juniper": "Thank you for saying so. Friends?", "Bram": "Forgiven. It was a good throw, mind you.", "Wren": "All right. We're even. Nearly.", "Otis": "It was only snow. But thank you.", "Pip": "Okay! FRIENDS! Do it again! No. Don't!"}
const HELP := ["I saw that!", "Right. That does it!", "Not in our hollow!", "Two against one now!"]
const SHUT := [[0.0, 0.0], [2.2, 0.0], [2.6, 0.75], [2.9, 0.30], [3.6, 1.0]]; const OPEN := [[6.4, 1.0], [6.8, 0.35], [7.1, 0.8], [7.9, 0.0]]      # how the eyes fall shut, and open again
const STAR := ["....#....", "....#....", "...###...", "#########", ".#######.", "..#####..", ".#######.", ".##...##.", "#.......#"]
const COAL := Vector3(-6.56, House.LOFT + 0.50, -2.76)

var of := {}                                # Player: {by: {name: snowballs}, stars, quiet, last, pop, show}
var who: Player; var act := ""; var t := 0.0; var hits := 0; var crowd: Array[Dictionary] = []; var times := 0
var _leaving: Array[Dictionary] = []; var _t := 0.0; var _rang := 0; var _said := {}; var _stuck: Array[MeshInstance3D] = []; var _heap: MeshInstance3D; var _heap_t := 0.0; var _lid: ColorRect; var _word: Label; var _coal: MeshInstance3D; var _flinch := 0.0

func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE

# ---------------------------------------------------------------- counting
func book(p: Player) -> Dictionary:
	if not of.has(p): of[p] = {"by": {}, "stars": 0, "quiet": 0.0, "last": -9.0, "pop": 0.0, "show": 0.0}
	return of[p]
func stars(p: Player) -> int: return of[p].stars if of.has(p) else 0
func on() -> bool: return act != ""
func busy(p: Player) -> bool: return act != "" and who == p
## Nobody moves who has just been buried, and nobody gets up before their eyes are open.
func holds(p: Player) -> bool: return who == p and act in ["down", "dark"]
func has(k: Node3D) -> bool: return not _mine(k).is_empty()
func _mine(k: Node3D) -> Dictionary:
	for m in crowd: if m.k == k: return m
	for m in _leaving: if m.k == k: return m
	return {}
## Only what you do on purpose, to somebody who is not in the middle of a fight, a visit or an evening by the fire.
func counts(p: Player) -> bool: return G.cfg.mischief and G.main.state == "play" and G.main._guide != 1 and G.fight.state == "off" and not p.in_fight and G.visit.act == "" and not G.friends.eve.on() and not busy(p)
func hit(p: Player, k: Node3D) -> void:
	if not counts(p): return
	var q := book(p); if _t - q.last < 0.30: return      # three at once were one idea
	q.last = _t; q.quiet = 0.0; q.by[k.kname] = int(q.by.get(k.kname, 0)) + 1; _rate(p, k)
func _sum(q: Dictionary) -> int:
	var n := 0; for v: int in q.by.values(): n += v
	return n
func _rate(p: Player, k: Node3D = null) -> void:
	var q := book(p); var n := _sum(q); var s := 0; for a: int in AT: if n >= a: s += 1
	var was: int = q.stars; q.stars = s; q.show = 4.0; if s <= was: return
	q.pop = 1.0; G.days.peak("naughty", s, p); G.sfx.ui("tattle", -5.0, 0.88 + 0.08 * s); G.pad.buzz(0.3, 0.5, 0.18, p)
	if s < 5: G.turn(p, func() -> void: G.ui.toast((SAY[s] as String).replace("{n}", k.kname), 3.6, true))
	if s >= 2: _rouse(p, k, s)
	if s == 4: G.sfx.play("hoho", p.position + Vector3(0, 6, -14), -2.0, 0.92); G.sfx.ui("jingle", -12.0, 0.8)
## With two stars somebody helps, with three it is whoever is near, with four all of them.
func _rouse(p: Player, k: Node3D, s: int) -> void:
	var l: Array = G.main.npcs.filter(func(n: Npc) -> bool: return n != k and _can(n) and n.position.distance_to(p.position) < [0, 0, 18.0, 30.0, 70.0, 0][s]); l.sort_custom(func(a: Npc, b: Npc) -> bool: return a.position.distance_squared_to(p.position) < b.position.distance_squared_to(p.position))
	if s == 2: l = l.slice(0, 1)
	for n: Npc in l: n.prey = p; n.rascal = 8.0 + 2.0 * s; n.burst = s; n.ammo = maxi(n.ammo, 3); n.seat = -1; if n.mode in ["sit", "angel"]: n.mode = "free"
	if not l.is_empty(): (l[0] as Npc).say(HELP.pick_random(), 2.0)
func _can(n: Npc) -> bool: return n.mode in ["free", "sit", "angel"] and not n.in_fight and G.friends.who != n and not G.visit.leads(n) and not n.ride
func _calm(dt: float) -> void:
	for p: Variant in of.keys():
		if not is_instance_valid(p) or not p in G.players: of.erase(p); continue
		var q: Dictionary = of[p]; q.pop = maxf(0.0, q.pop - dt * 1.6); q.show = maxf(0.0, q.show - dt) if q.stars == 0 else 4.0; if q.stars == 0 or busy(p): continue
		q.quiet += dt; if q.quiet < FADE: continue
		q.quiet = 0.0; var left: int = _sum(q) - (AT[q.stars - 2] if q.stars > 1 else 0)
		for n: String in q.by.keys(): var d := mini(left, q.by[n]); q.by[n] -= d; left -= d; if q.by[n] <= 0: q.by.erase(n)
		_rate(p); G.turn(p, func() -> void: G.sfx.ui("point", -16.0, 0.7); if stars(p) == 0: G.ui.toast("All forgotten. Snow melts.", 3.0))

# ---------------------------------------------------------------- saying sorry
func offer(p: Player) -> Array:
	if stars(p) == 0 or p.mode != "free" or on(): return []
	var best := 2.5; var k: Node3D = null; var l: Array = []; l.append_array(G.main.npcs); l.append_array(G.main.keepers.values()); for n: Node3D in l:
		if of[p].by.has(n.kname): var d := G.flat(n.position - p.position).length(); if d < best: best = d; k = n
	return ["interact", "Say sorry to %s" % k.kname, sorry.bind(p, k)] if k else []
func sorry(p: Player, k: Node3D) -> void:
	var q := book(p); q.by.erase(k.kname); q.quiet = 0.0; p.pack_t = -1.0; G.fx.hearts(k.position + Vector3.UP * 1.5, 6); G.sfx.ui("pickup", -6.0, 1.1); _rate(p)
	if k is Npc: p.swing_to(k); k.rascal = 0.0; k.burst = 0; k.prey = null; k.stun = 0.0; k.cheer = 1.6; k.act_t = 2.0; k.face = G.yaw_of(p.position - k.position); k.say(SORRY.get(k.kname, "Never mind."), 3.0)
	else: k.joy = 1.5; G.ui.say(k, "Oh, never mind. It melts.", 2.6)
	if q.stars == 0: for n: Npc in G.main.npcs: if n.prey == p and n.rascal > 0.0: n.rascal = 0.0; n.cheer = 1.0
	if q.stars == 0: G.turn(p, func() -> void: G.ui.toast("All made up again.", 2.6))

# ---------------------------------------------------------------- everybody
func step(dt: float) -> void:
	_t += dt; _calm(dt); _leave(dt); if _heap: _heap_t -= dt; if _heap_t < 0.0 and act == "": _heap.scale = _heap.scale.move_toward(Vector3.ONE * 0.05, dt * 0.3); if _heap.scale.x < 0.08: _heap.queue_free(); _heap = null
	if act == "":
		if G.main.state == "play" and _leaving.is_empty(): for p in G.players: if stars(p) >= 5 and _ready_for(p): begin(p); break
		return
	t += dt; _flinch = maxf(0.0, _flinch - dt); if not is_instance_valid(who) or G.main.state != "play": stop(); return
	match act:
		"come":
			if _rang < 3 and t > _rang * 0.55: _rang += 1; G.main.ring_bell()
			if t > 9.4 and not _said.has("all"): _said.all = true; G.ui.say(G.santa, "All together now!", 2.0); G.sfx.play("hoho", G.santa.position, 2.0); for m in crowd: if m.k is Npc: m.k.cheer = 0.9
			if t > 10.7 and not _said.has("now"): _said.now = true; _volley()
			if t > 12.15: _down()
		"down":
			_dizzy(dt); _dim(SHUT); if t > 3.9: _carry(); act = "dark"
		"dark":
			_dim(OPEN if t > 5.2 else SHUT); _word.modulate.a = smoothstep(3.9, 4.4, t) * smoothstep(6.4, 6.0, t); if t > 7.9: _awake()
func _ready_for(p: Player) -> bool: return G.fight.state == "off" and G.visit.act == "" and not p.in_fight and not House.here(p) and p.mode not in ["sleigh", "lift", "queue"]
func begin(p: Player) -> void:
	stop(); who = p; act = "come"; t = 0.0; hits = 0; _rang = 0; _said = {}; if G.friends.talker == p: G.friends.stop()
	if _heap: _heap.queue_free()
	_heap = MK.soon(_pile); _heap.visible = false; add_child(_heap)
	if p.mode in ["sled", "glide", "ride", "pillion"]: G.main._drop(p)
	elif p.mode == "sit": p.stand_up()
	G.turn(p, func() -> void: G.ui.hush(); G.ui.banner("Five stars", "The whole village is coming. Santa too.", 4.0)); G.pad.buzz(0.5, 0.8, 0.5, p)
	_view(p); var l: Array = []; l.append_array(G.main.npcs.filter(_can)); if G.santa.act in ["away", "hide", "shh", "laugh"]: l.append(G.santa)
	for k: Keeper in G.main.keepers.values(): l.append(k)
	for k: Node3D in l:
		var near := G.flat(k.position - p.position).length() < 26.0 and k != G.santa; var m := {"k": k, "a": 0.0, "r": 4.2, "next": 2.2 + randf() * 1.2, "home": k.transform, "ph": randf() * 9.0, "yaw": k.yaw}
		if k is Santa: var s: Santa = k; s._gone(99.0); s.act = "storm"; s.kname = "Santa"; s.visible = true; s.mode = "free"; s.giggle = 0.0; m.r = 4.8
		elif k is Npc: var n: Npc = k; n.rascal = 0.0; n.seat = -1; n.charge = -1.0; n.pack_t = -1.0; n.mug = 0.0; n.mode = "free"
		else: m.r = 5.3 + 0.9 * (crowd.size() % 2)
		if not near: k.position = _hidden(p); k.reset_physics_interpolation()
		m.a = atan2(k.position.x - p.position.x, k.position.z - p.position.z); crowd.append(m)
	# a place for each, all the way round, and nobody has to cross anybody's way
	crowd.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.a < b.a); var first: float = crowd[0].a if crowd else 0.0; for i in crowd.size(): crowd[i].a = first + TAU * i / crowd.size()
## You should see all of it, so the picture swings round to where no post and no pine is in its way.
func _view(p: Player) -> void:
	for d: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6, 2.3, -2.3, PI]:
		var back := Basis(Vector3.UP, p.cam_yaw + d) * Basis(Vector3.RIGHT, -0.38) * Vector3(0, 0, 1); var free := true
		for i in 15: var q := p.position + Vector3.UP * 0.8 + back * (0.6 + 0.5 * i); if p._cam_hit(q) or G.world.ground(q.x, q.z) + 0.3 > q.y: free = false; break
		if free: p.look_in(p.cam_yaw + d, -0.38, 1.8, 3.5); return
## Somewhere close that nobody is looking at.
func _hidden(p: Player) -> Vector3:
	var o := p.position
	for r: float in [13.0, 16.0, 19.0, 22.0]: for i in 10:
		var a := randf() * TAU; var q := World.within(p.position.x + sin(a) * r, p.position.z + cos(a) * r); var at := G.world.push_out(G.world.at(q.x, q.y), 0.35); at = G.world.at(at.x, at.z); if House.here(p) or House.has(at.x, at.z) or G.flat(at - p.position).length() < 9.0: continue
		o = at; if not G.seen(at + Vector3.UP * 0.7, 60.0): return at
	G.fx.burst(o + Vector3.UP * 0.5, Vector3.UP, 1.5); return o
func _goal(m: Dictionary) -> Vector3:
	var r: float = float(m.r) * (0.58 if act == "down" else 1.0); if absf(wrapf(float(m.a) - who.cam_yaw, -PI, PI)) < 0.55: r = 6.8 if act == "down" else 8.8      # not in front of the picture
	var q := who.position + Vector3(sin(m.a), 0, cos(m.a)) * r; var w := World.within(q.x, q.z); q = G.world.push_out(Vector3(w.x, 0, w.y), 0.4); return G.world.at(q.x, q.z)
## Called from the friends' own heads, so that they walk and look as they always do.
func drive(n: Npc, _dt: float) -> void:
	var m := _mine(n); if m.is_empty() or m in _leaving: return
	var d := G.flat(who.position - n.position); var far := n._go(_goal(m), 0.5, act == "come"); n.look_at_p = who.chest(); if far or d.length() < 9.0: n.face = G.yaw_of(d)
func _physics_process(dt: float) -> void:
	if act not in ["come", "down"] or not is_instance_valid(who): return
	for m in crowd:
		var k: Node3D = m.k; if not is_instance_valid(k): continue
		if k is Santa:
			var s: Santa = k; var g := G.flat(_goal(m) - s.position); s.wish = g.normalized() if g.length() > 0.5 else Vector3.ZERO; s.run = true; s.face = G.yaw_of(who.position - s.position); s.look_at_p = who.chest()
		elif k is Keeper: _hop(m, _goal(m), 5.2 if act == "come" else 1.6, dt)
		m.next -= dt; if m.next > 0.0 or act != "come" or t > 9.2 or G.flat(k.position - who.position).length() > 11.0: continue
		m.next = randf_range(0.75, 1.35) * lerpf(1.25, 0.6, clampf((t - 2.0) / 6.0, 0.0, 1.0)); lob(k, randf_range(0.42, 0.62), 0.30)
## They have short legs, so they bounce.
func _hop(m: Dictionary, to: Vector3, sp: float, dt: float) -> void:
	var k: Keeper = m.k; var d := G.flat(to - k.position); var l := d.length(); var y := k.position.y; if l > 0.25: var q := k.position + d / l * minf(l, sp * dt); q = G.world.push_out(q, 0.3) if Lane.off(q.x, q.z) > 0.5 else q; k.position = Vector3(q.x, y, q.z); m.ph += dt * 11.0
	var f := (to - k.position) if act == "" else who.position - k.position; k.yaw = G.damp_ang(k.yaw, G.yaw_of(f), 9.0, dt); k.rotation.y = k.yaw; k.position.y = lerpf(y, G.world.ground(k.position.x, k.position.z) + absf(sin(m.ph)) * (0.30 if l > 0.25 else 0.05), 1.0 - exp(-24.0 * dt))
## A snowball that gets there after `secs`, whatever the distance.
func lob(k: Node3D, secs: float, err: float) -> void:
	var from: Vector3 = k.hand() if k is Kid else k.position + Vector3(0, 0.95, 0) + G.fwd(k.yaw) * 0.3; var aim := who.chest() + G.flat(who.vel) * secs * 0.8 + Vector3(randfn(0, err), randfn(0, err * 0.5), randfn(0, err)); var v := (aim - from) / secs + Vector3.UP * 0.5 * Balls.GRAV * secs; var n := G.balls.live.size()
	if k is Kid: k.ammo = 3; k.throw_at(v); k.ammo = 3
	else: G.balls.spawn(null, from, v); k.wave = 0.35; G.sfx.play("throw", from, -6.0, randf_range(0.9, 1.2))
	if G.balls.live.size() > n: G.balls.live[-1].mob = true
## Everybody at the same moment, high up, and all of it comes down in one place.
func _volley() -> void:
	G.ui.say(G.santa, "Ho ho HO!", 1.6); G.sfx.play("hoho", G.santa.position, 4.0, 1.05); var each := 3 if crowd.size() > 9 else 5
	for m in crowd: for i in each: lob(m.k, randf_range(1.30, 1.50), 0.34)

# ---------------------------------------------------------------- what it does to you
func struck(p: Player, b: Balls.Ball) -> void:
	hits += 1; for i in 4: G.fx.emit(Fx.CLUMP, b.p, -b.v * 0.06 + Fx.rnd(1.7) + Vector3.UP * randf_range(0.6, 2.0), randf_range(0.4, 0.8), randf_range(0.04, 0.10), 9.0, 0.6)
	G.fx.emit(Fx.POWDER, b.p, Fx.rnd(0.6), 0.35, 0.16, 0.9, 2.4, 0.5, Color(1, 1, 1, 0.45)); if hits % 2 == 0 or act == "": G.sfx.play("hit%d" % (randi() % 3), b.p, -3.0, randf_range(0.9, 1.15))
	p.vel += G.flat(b.v).normalized() * 0.8; p._wobv += 5.0; p._sqv -= 2.0; p.charge = -1.0; p.mug = 0.0; p.heavy = minf(1.0, hits / 30.0); p.shake = maxf(p.shake, 0.10); _stick(p)
	if hits % 5 == 1: G.pad.buzz(0.35, 0.5, 0.10, p)
	if hits == 1: G.ui.splat(p)
	if _flinch <= 0.0 and p.mode == "free": _flinch = 0.45; p.act_out("hit" + p._from_where(b.v)); G.sfx.play("oof1", p.position, -9.0, 1.1)
## It stays where it landed: on your hat, on your back, on your nose.
func _stick(p: Player) -> void:
	if _stuck.size() >= 18 or not p.body or not p.head: return
	var up := randf() < 0.4; var a := randf() * TAU; var e := randf_range(-0.2, 1.1) if up else randf_range(-0.4, 0.5); var d := Vector3(sin(a) * cos(e), sin(e), cos(a) * cos(e)); var n := MeshInstance3D.new(); n.mesh = G.balls._mesh; n.layers = 3; n.scale = Vector3.ONE * randf_range(0.7, 1.35)
	n.position = d * Vector3(0.25, 0.24, 0.24) if up else Vector3(0, 0.40, 0) + d * Vector3(0.27, 0.24, 0.25); (p.head if up else p.body).add_child(n); _stuck.append(n)
func _shake_off() -> void:
	for n: Variant in _stuck: if is_instance_valid(n): n.queue_free()
	_stuck.clear()
## The pile you will lie under. It takes a moment to model, so spare processor cores start on it when the first of them come running.
func _pile() -> MeshInstance3D:
	var m := MK.new().ball(Vector3(0, -0.02, 0.05), Vector3(0.58, 0.46, 0.66), G.SNOW, 20).ball(Vector3(0.42, -0.06, 0.22), Vector3(0.36, 0.25, 0.34), G.SNOW, 14).ball(Vector3(-0.40, -0.06, -0.10), Vector3(0.38, 0.28, 0.36), G.SNOW, 14); var r := RandomNumberGenerator.new(); r.seed = 3
	for i in 15: var a := i * 2.4; m.ball(Vector3(sin(a) * r.randf_range(0.5, 1.0), 0.05, cos(a) * r.randf_range(0.5, 1.0)), Vector3.ONE * r.randf_range(0.07, 0.13), G.SNOW, 8)
	return m.cubes(0.05, G.snow_mat)
func _down() -> void:
	var p := who; act = "down"; t = 0.0; if p.mode == "roll": G.be(p); G.builds.set_down(p); G.home()
	p.mode = "angel"; p._air = 0.0; p.vel = Vector3.ZERO; p.vy = 0.0; p.grounded = true; p.position = G.world.at(p.position.x, p.position.z); p.heavy = 1.0; p.charge = -1.0; p.pack_t = -1.0; p.stun = 0.0; p.plop = 0.0
	_heap.visible = true; _heap.position = p.position + G.fwd(p.yaw) * 0.05 + Vector3.DOWN * 0.05; _heap.rotation.y = p.yaw; _heap.scale = Vector3.ONE * 0.2; _heap_t = 25.0; _heap.create_tween().tween_property(_heap, "scale", Vector3.ONE, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	for i in 6: var a := TAU * i / 6.0; G.fx.burst(p.position + Vector3(sin(a) * 0.7, 0.2, cos(a) * 0.7), Vector3(sin(a), 0.9, cos(a)), 0.8)
	G.sfx.play("whump", p.position, 4.0); G.trails.dab(p.position, 1.1, 1.0); p.shake = maxf(p.shake, 0.4); G.pad.buzz(1.0, 1.0, 0.5, p); times += 1
	for m in crowd: if m.k is Npc: m.k.giggle = 1.8; m.k.cheer = 1.4
	_lid = ColorRect.new(); _lid.color = Color(UI.INK, 0.0); _lid.mouse_filter = Control.MOUSE_FILTER_IGNORE; _word = G.ui.label("They carry you home.\nAll of them.", 24, Color("b9c6ee"), 500); _word.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _word.vertical_alignment = VERTICAL_ALIGNMENT_CENTER; _word.set_anchors_preset(Control.PRESET_FULL_RECT); _word.modulate.a = 0.0; _lid.add_child(_word); G.ui.root.add_child(_lid); G.ui.root.move_child(_lid, G.ui.menu.get_index())
## Little stars, round and round, of yet another kind.
func _dizzy(_dt: float) -> void:
	if not _said.has("dizzy") and t > 0.35: _said.dizzy = true; G.sfx.play("dizzy", who.position, -2.0)
	if not _said.has("do") and t > 0.9: _said.do = true; G.ui.say(G.santa, "There. That will do.", 1.8)
	var c := who.position - G.fwd(who.yaw) * 0.62 + Vector3.UP * 0.62; if int(t * 60.0) % 4 == 0: for i in 3: var a := t * 5.0 + TAU * i / 3.0; G.fx.emit(Fx.SPARK, c + Vector3(sin(a) * 0.36, 0.05 * sin(a * 2.0), cos(a) * 0.36), Vector3.ZERO, 0.4, 0.17, 0.0, 1.0, 0.0, Color("ffd36b"))
func _dim(l: Array) -> void:
	var a: float = l[-1][1]; for i in l.size() - 1: if t < l[i + 1][0]: a = lerpf(l[i][1], l[i + 1][1], smoothstep(l[i][0], l[i + 1][0], t)); break
	if G.cfg.calm: a = smoothstep(2.2, 3.6, t) if t < 5.2 else smoothstep(7.9, 6.4, t)
	var box: Control = G.split.panes[who.seat] if G.split.on and who.seat < G.split.panes.size() else G.ui.root; _lid.position = box.position if box != G.ui.root else Vector2.ZERO; _lid.size = box.size; _lid.color.a = a
## Nobody sees this part. You would not remember it anyway.
func _carry() -> void:
	var p := who; var been := G.house.been; p.mode = "free"; _shake_off(); p.heavy = 0.0; G.house.been = true; G.turn(p, G.house._through.bind(p, true)); G.house.been = been; G.fx.burst(_heap.position + Vector3.UP * 0.4, Vector3.UP, 1.6)
	var beds := range(House.SEATS.size()).filter(func(i: int) -> bool: return House.SEATS[i][0] == "bed" and G.house._free(i, p)); beds.sort_custom(func(a: int, b: int) -> bool: return (House.SEATS[a][1] as Vector3).distance_squared_to(COAL) < (House.SEATS[b][1] as Vector3).distance_squared_to(COAL))
	if not beds.is_empty(): G.house.use(p, beds[0])      # the side where the night table is
	p.cam_pitch = -0.50; p.cam_yaw = p.yaw + PI + 0.42 * signf(p.position.z - House.O.z - COAL.z); p.look_in(p.cam_yaw, p.cam_pitch, 0.1, 6.0); p._focus = Vector3.ZERO; p.reset_physics_interpolation(); p._was_at = p.position
	p.ammo = p.max_ammo(); p.warm = 90.0; p.zest = 25.0; p.stun = 0.0; p.plop = 0.0; p.giggle = 0.0; p.vel = Vector3.ZERO; of.erase(p); _send_home(); coal()
func _awake() -> void:
	var p := who; _lid.queue_free(); _lid = null; act = ""; who = null; p.cozy = 0.0; G.sfx.ui("win", -14.0, 0.8); G.days.tally("buried", 1.0, p)
	G.turn(p, func() -> void: G.ui.toast("Your own bed. Nothing hurts, and you feel brand new." + ("\nThere's a lump of coal on the night table. With a ribbon." if times == 1 else ""), 5.5)); G.main.save_game()
## Santa's idea of a joke. It stays there.
func coal() -> void:
	if times < 1 or _coal: return
	_coal = MK.soon(_lump); _coal.position = House.O + COAL; add_child(_coal)
func _lump() -> MeshInstance3D:
	var m := MK.new().of(MK.PLAIN).ball(Vector3(0, 0.045, 0), Vector3(0.075, 0.055, 0.065), Color("2b2733"), 7).ball(Vector3(0.03, 0.07, 0.02), Vector3(0.045, 0.035, 0.04), Color("3b3646"), 6).of(MK.CLOTH).box(Transform3D(Basis(), Vector3(0, 0.05, 0)), Vector3(0.082, 0.012, 0.072), 0.004, Color("cf3a36"), 0.1).ball(Vector3(-0.025, 0.115, 0), Vector3(0.030, 0.020, 0.014), Color("cf3a36"), 6, 0.1).ball(Vector3(0.025, 0.115, 0), Vector3(0.030, 0.020, 0.014), Color("cf3a36"), 6, 0.1)
	return m.cubes(0.014, G.lined(0.6), true, true)

# ---------------------------------------------------------------- and back to what they were doing
func _send_home() -> void:
	for m in crowd:
		if not is_instance_valid(m.k): continue
		if m.k is Npc: var n: Npc = m.k; n.act = "idle"; n.act_t = randf_range(0.8, 2.5); n.prey = null; n.rascal = 0.0; n.giggle = 0.6; n.stuck = 0.0
		else: m.left = 7.0 if m.k is Keeper else 1.5; m.from = m.k.position; _leaving.append(m)
	crowd.clear()
func _leave(dt: float) -> void:
	for i in range(_leaving.size() - 1, -1, -1):
		var m := _leaving[i]; var k: Node3D = m.k; m.left -= dt
		if k is Santa:
			(k as Santa).wish = Vector3.ZERO; (k as Santa)._swirl(dt); if m.left < 0.0: G.fx.burst(k.position + Vector3.UP * 0.7, Vector3.UP, 2.2); G.sfx.play("jingle", k.position, -6.0); (k as Santa)._gone(randf_range(80, 200)); _leaving.remove_at(i)
		else:
			_hop(m, k.position + G.flat((m.home as Transform3D).origin - k.position).limit_length(4.0), 4.6, dt); if m.left < 0.0 or G.flat(k.position - (m.home as Transform3D).origin).length() < 0.6 or m.left < 6.0 and not G.seen(k.position + Vector3.UP * 0.6, 60.0): _back(m); _leaving.remove_at(i)
func _back(m: Dictionary) -> void:
	var k: Keeper = m.k; if G.seen(k.position + Vector3.UP * 0.6, 40.0): G.fx.burst(k.position + Vector3.UP * 0.5, Vector3.UP, 1.4)
	k.transform = m.home; k.yaw = m.yaw
## Something else begins, or everybody goes home: all of it back to how it was, at once.
func stop() -> void:
	for m in crowd + _leaving:
		if not is_instance_valid(m.k): continue
		if m.k is Keeper: _back(m)
		elif m.k is Santa:
			if m.k.act == "storm": m.k._gone(60.0)
		else: m.k.act_t = 0.5
	crowd.clear(); _leaving.clear(); _shake_off(); if _heap: _heap.queue_free(); _heap = null
	if _lid: _lid.queue_free(); _lid = null
	if is_instance_valid(who): who.heavy = 0.0; of.erase(who); if who.mode == "angel": who.mode = "free"
	for b in G.balls.live: if b.mob: b.age = 99.0
	who = null; act = ""; t = 0.0
func lose(p: Player) -> void:
	if who == p: stop()
	of.erase(p)
func morning() -> void: stop(); of.clear()

# ---------------------------------------------------------------- the stars
## Five of them above your snowballs, in the corner. `c` is the corner.
func draw(c: Control, p: Player) -> void:
	if not of.has(p) or of[p].show <= 0.0: return
	var q: Dictionary = of[p]; var fade := clampf(q.show, 0.0, 1.0); var n: int = q.stars; var wink: bool = n >= 4 and not G.cfg.calm and sin(_t * 9.0) < -0.2
	for i in 5:
		var on_ := i < n; var u: float = 3.0 + (1.6 * q.pop if i == n - 1 else 0.0); var at := Vector2(-44.0 - (4 - i) * 33.0, -92.0); var col := (Color("fff0c0") if wink else Color("ffc83d")) if on_ else Color(UI.INK, 0.30)
		for pass_ in (2 if on_ else 1): for y in 9: for x in 9:
			if STAR[y][x] != "#": continue
			var r := Rect2(at + Vector2(x - 4.5, y - 4.5) * u, Vector2(u, u)); if on_ and pass_ == 0: c.draw_rect(r.grow(u * 0.9), Color(UI.INK, 0.9 * fade))
			else: c.draw_rect(r, Color(col, col.a * fade))
func showing(p: Player) -> bool: return of.has(p) and of[p].show > 0.0

func dump() -> Dictionary: return {"times": times}
func restore(d: Dictionary) -> void:
	stop(); of.clear(); times = int(d.get("times", 0)); if _coal: _coal.queue_free(); _coal = null
	coal()
