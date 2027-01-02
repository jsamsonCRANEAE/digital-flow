class_name Pet
extends Node3D
## One of the little ones: bunny, fox, penguin, hedgehog, duckling, red panda. Each comes along, or stays at home, whichever you ask.
## House rules: it is always somewhere you can find it, it is never hungry, never sad, and nothing ever happens to it.

const KINDS := {
	"bunny": {"name": "A bunny", "say": "Ears like two scarves.", "cost": 12, "gait": "hop", "fast": 6.6, "tall": 0.30, "snd": 1.35}, "fox": {"name": "A fox cub", "say": "Very clever. Trips over his tail.", "cost": 16, "gait": "trot", "fast": 7.0, "tall": 0.36, "snd": 1.0},
	"penguin": {"name": "A penguin", "say": "Overdressed for everything.", "cost": 16, "gait": "waddle", "fast": 5.8, "tall": 0.42, "snd": 0.75}, "hedgehog": {"name": "A hedgehog", "say": "Softer than it looks. Slightly.", "cost": 12, "gait": "trot", "fast": 5.8, "tall": 0.24, "snd": 1.6},
	"duckling": {"name": "A duckling", "say": "Thinks you are its mother. Correct.", "cost": 10, "gait": "waddle", "fast": 6.0, "tall": 0.24, "snd": 1.8}, "panda": {"name": "A red panda", "say": "Mostly tail.", "cost": 20, "gait": "trot", "fast": 6.4, "tall": 0.36, "snd": 1.15}}
const NAMES := ["Button", "Pepper", "Nutmeg", "Mochi", "Pickle", "Clover", "Toffee", "Maple", "Juno", "Bean", "Waffle", "Pippa"]
## Where they like to be indoors: the place, how high it is, and what they do there.
const NOOKS := [[Vector3(-1.75, 0.07, 0.95), "nap"], [Vector3(-1.35, 0.07, 0.50), "sit"], [Vector3(6.15, 0.12, 1.35), "nap"], [Vector3(6.15, 0.12, 2.95), "nap"], [Vector3(5.25, 0.0, 3.55), "eat"], [Vector3(5.65, 0.0, 3.55), "eat"], [Vector3(-0.6, 0.09, -1.1), "sit"], [Vector3(-1.9, 0.09, -3.7), "nap"], [Vector3(2.4, 0.0, -3.6), "sit"], [Vector3(0.6, 0.0, 3.4), "sit"], [Vector3(3.4, 0.05, 4.4), "sit"], [Vector3(2.6, 0.0, 0.9), "sit"], [Vector3(1.10, 0.46, -2.50), "nap"], [Vector3(-0.2, 0.46, -5.18), "sit"]]

var id := ""; var title := ""; var home := false; var pal: Player; var line := 0      # line: how many of them walk before this one
var vel := Vector3.ZERO; var yaw := 0.0; var pet := 0.0; var act := "sit"; var t := 3.0; var nook := -1; var goal := Vector3.ZERO; var high := 0.0
var body := Node3D.new(); var head := Node3D.new(); var tail := Node3D.new(); var eyes := Node3D.new(); var legs: Array[Node3D] = []; var ears: Array[Node3D] = []; var arms: Array[Node3D] = []
var _t := 0.0; var _ph := 0.0; var _go := 0.0; var _y := 0.0; var _was := Vector3.ZERO; var _stuck := 0.0; var _side := 1.0; var _wink := 2.0; var _look := 0.0; var _low := 0.0; var _step := 0.0; var _far := 0.0; var _said := 0.0; var _rest := Vector2.ZERO

func _init(k := "bunny") -> void: id = k; _side = -1.0 if hash(k) % 2 else 1.0
func called() -> String: return title if title != "" else "the " + KINDS[id].name.trim_prefix("A ")
func _ready() -> void:
	var m := G.lined(1.0); var v := 0.02; add_child(body); body.add_child(head); body.add_child(tail); head.add_child(eyes); var b := MK.new().of(MK.FUR); var h := MK.new().of(MK.FUR); var e := MK.new(); var l := MK.new().of(MK.FUR); var dark := Color("2c2028"); var feet: Array = []; var eye := [0.055, 0.03, -0.10, 0.017]
	match id:
		"bunny":
			var c := Color("d8c6b0"); var w := Color("fbf4ea"); b.ball(Vector3(0, 0.13, 0.03), Vector3(0.095, 0.10, 0.135), c, 14).ball(Vector3(0, 0.11, -0.05), Vector3(0.075, 0.08, 0.07), w, 11); head.position = Vector3(0, 0.22, -0.09); h.ball(Vector3.ZERO, Vector3(0.082, 0.075, 0.085), c, 14).ball(Vector3(0, -0.022, -0.060), Vector3(0.048, 0.036, 0.038), w, 10).of(MK.LEATHER).ball(Vector3(0, -0.006, -0.098), Vector3(0.013, 0.010, 0.010), Color("e08a94"), 6)
			tail.position = Vector3(0, 0.15, 0.16); l.ball(Vector3.ZERO, Vector3(0.042, 0.042, 0.038), w, 9); for s: float in [-1.0, 1.0]: _ear(head, Vector3(s * 0.034, 0.058, 0.01), 0.17, 0.026, c, Color("f0b8b8"), s * 0.12)
			feet = [[Vector3(-0.045, 0.06, -0.075), 0.06, c], [Vector3(0.045, 0.06, -0.075), 0.06, c], [Vector3(-0.065, 0.06, 0.07), 0.06, c], [Vector3(0.065, 0.06, 0.07), 0.06, c]]
		"fox":
			var c := Color("e07a38"); var w := Color("fff4e6"); b.ball(Vector3(0, 0.20, 0.02), Vector3(0.088, 0.090, 0.165), c, 14).ball(Vector3(0, 0.175, -0.09), Vector3(0.068, 0.080, 0.065), w, 11); head.position = Vector3(0, 0.295, -0.155); h.ball(Vector3.ZERO, Vector3(0.090, 0.078, 0.082), c, 14).ball(Vector3(0, -0.030, -0.075), Vector3(0.036, 0.030, 0.062), w, 10).ball(Vector3(-0.052, -0.022, -0.035), Vector3(0.036, 0.034, 0.040), w, 8).ball(Vector3(0.052, -0.022, -0.035), Vector3(0.036, 0.034, 0.040), w, 8).of(MK.LEATHER).ball(Vector3(0, -0.018, -0.136), Vector3(0.015, 0.012, 0.012), dark, 6)
			tail.position = Vector3(0, 0.22, 0.17); l.tube([Vector3.ZERO, Vector3(0, 0.03, 0.10), Vector3(0, 0.09, 0.20)], 0.038, c, 9, 0, 0, 0.062).ball(Vector3(0, 0.115, 0.235), Vector3(0.045, 0.048, 0.050), w, 9); for s: float in [-1.0, 1.0]: _ear(head, Vector3(s * 0.052, 0.050, 0.01), 0.085, 0.034, c, dark, s * 0.22)
			feet = [[Vector3(-0.050, 0.13, -0.095), 0.13, dark], [Vector3(0.050, 0.13, -0.095), 0.13, dark], [Vector3(-0.050, 0.13, 0.115), 0.13, dark], [Vector3(0.050, 0.13, 0.115), 0.13, dark]]
		"penguin":
			var c := Color("39425c"); var w := Color("fbf7f0"); b.ball(Vector3(0, 0.20, 0.01), Vector3(0.120, 0.165, 0.110), c, 16).ball(Vector3(0, 0.185, -0.035), Vector3(0.094, 0.135, 0.085), w, 13).of(MK.KNIT).torus(Vector3(0, 0.315, 0), 0.080, 0.026, Color("d9534a"), 16, 6); head.position = Vector3(0, 0.385, -0.005); h.ball(Vector3.ZERO, Vector3(0.086, 0.080, 0.084), c, 14).ball(Vector3(-0.030, -0.006, -0.050), Vector3(0.038, 0.044, 0.036), w, 9).ball(Vector3(0.030, -0.006, -0.050), Vector3(0.038, 0.044, 0.036), w, 9).of(MK.LEATHER).cyl(Vector3(0, -0.012, -0.075), Vector3(0, -0.022, -0.125), 0.022, 0.006, Color("f0a040"), 7)
			tail.position = Vector3(0, 0.09, 0.10); l.ball(Vector3.ZERO, Vector3(0.040, 0.022, 0.045), c, 7); for s: float in [-1.0, 1.0]: var q := Node3D.new(); q.position = Vector3(s * 0.108, 0.28, 0); body.add_child(q); arms.append(q); q.add_child(MK.new().of(MK.FUR).ball(Vector3(s * 0.012, -0.075, 0), Vector3(0.022, 0.090, 0.050), c, 9).cubes(v, m, true, true))
			feet = [[Vector3(-0.052, 0.045, -0.02), 0.045, Color("f0a040")], [Vector3(0.052, 0.045, -0.02), 0.045, Color("f0a040")]]; eye = [0.036, 0.010, -0.082, 0.014]
		"hedgehog":
			var c := Color("7b5b47"); var w := Color("f3dfc4"); b.ball(Vector3(0, 0.105, -0.02), Vector3(0.085, 0.070, 0.115), w, 12).of(MK.NEEDLE).ball(Vector3(0, 0.130, 0.025), Vector3(0.115, 0.100, 0.130), c, 15); for i in 40: var a := i * 2.4; var u := 0.05 + 0.9 * i / 40.0; var d := Vector3(cos(a) * sqrt(1.0 - u * u), u, sin(a) * sqrt(1.0 - u * u)); b.cyl(Vector3(0, 0.125, 0.03) + d * Vector3(0.10, 0.09, 0.12), Vector3(0, 0.13, 0.035) + d * Vector3(0.145, 0.135, 0.165), 0.012, 0.004, c.lightened(0.16 if i % 2 else 0.30), 4)
			head.position = Vector3(0, 0.105, -0.115); h.ball(Vector3.ZERO, Vector3(0.068, 0.060, 0.062), w, 12).ball(Vector3(0, -0.012, -0.055), Vector3(0.030, 0.026, 0.040), w, 9).of(MK.LEATHER).ball(Vector3(0, -0.004, -0.098), Vector3(0.016, 0.014, 0.013), dark, 7); tail.position = Vector3(0, 0.09, 0.14); l.ball(Vector3.ZERO, Vector3(0.012, 0.012, 0.015), c, 5); for s: float in [-1.0, 1.0]: _ear(head, Vector3(s * 0.048, 0.040, 0.01), 0.035, 0.022, w, Color("e0a898"), s * 0.4)
			feet = [[Vector3(-0.045, 0.045, -0.06), 0.045, w.darkened(0.12)], [Vector3(0.045, 0.045, -0.06), 0.045, w.darkened(0.12)], [Vector3(-0.050, 0.045, 0.06), 0.045, w.darkened(0.12)], [Vector3(0.050, 0.045, 0.06), 0.045, w.darkened(0.12)]]; eye = [0.036, 0.016, -0.050, 0.013]
		"duckling":
			var c := Color("ffd24d"); b.ball(Vector3(0, 0.115, 0.015), Vector3(0.085, 0.078, 0.110), c, 14).ball(Vector3(0, 0.13, 0.10), Vector3(0.045, 0.040, 0.050), c, 9); head.position = Vector3(0, 0.225, -0.055); h.ball(Vector3.ZERO, Vector3(0.068, 0.066, 0.068), c, 13).of(MK.LEATHER).ball(Vector3(0, -0.014, -0.080), Vector3(0.034, 0.014, 0.034), Color("f08a30"), 8).of(MK.FUR).cyl(Vector3(0, 0.055, 0), Vector3(0, 0.095, 0.015), 0.014, 0.006, c, 5)
			tail.position = Vector3(0, 0.155, 0.135); l.cyl(Vector3.ZERO, Vector3(0, 0.03, 0.035), 0.024, 0.008, c, 6); for s: float in [-1.0, 1.0]: var q := Node3D.new(); q.position = Vector3(s * 0.076, 0.145, 0.0); body.add_child(q); arms.append(q); q.add_child(MK.new().of(MK.FUR).ball(Vector3(s * 0.008, -0.025, 0.025), Vector3(0.018, 0.038, 0.060), c.darkened(0.08), 8).cubes(v, m, true, true))
			feet = [[Vector3(-0.036, 0.045, 0.0), 0.045, Color("f08a30")], [Vector3(0.036, 0.045, 0.0), 0.045, Color("f08a30")]]; eye = [0.044, 0.014, -0.048, 0.013]
		"panda":
			var c := Color("b9572f"); var w := Color("fff2e2"); var d := Color("4a2a24"); b.ball(Vector3(0, 0.185, 0.02), Vector3(0.102, 0.100, 0.165), c, 15).ball(Vector3(0, 0.135, -0.01), Vector3(0.082, 0.062, 0.135), d, 12); head.position = Vector3(0, 0.285, -0.150); h.ball(Vector3.ZERO, Vector3(0.106, 0.084, 0.086), c, 15).ball(Vector3(0, -0.028, -0.068), Vector3(0.042, 0.032, 0.040), w, 10).ball(Vector3(-0.062, -0.014, -0.050), Vector3(0.036, 0.030, 0.030), w, 8).ball(Vector3(0.062, -0.014, -0.050), Vector3(0.036, 0.030, 0.030), w, 8).ball(Vector3(-0.044, 0.044, -0.060), Vector3(0.022, 0.014, 0.018), w, 6).ball(Vector3(0.044, 0.044, -0.060), Vector3(0.022, 0.014, 0.018), w, 6).of(MK.LEATHER).ball(Vector3(0, -0.012, -0.108), Vector3(0.016, 0.012, 0.012), dark, 6)
			tail.position = Vector3(0, 0.20, 0.17); for i in 6: l.ball(Vector3(0, 0.012 * i * i * 0.45, 0.055 * i), Vector3(0.056, 0.056, 0.040), c if i % 2 == 0 else Color("e2a072"), 10)
			for s: float in [-1.0, 1.0]: _ear(head, Vector3(s * 0.076, 0.058, 0.01), 0.060, 0.036, w, d, s * 0.45)
			feet = [[Vector3(-0.060, 0.11, -0.095), 0.11, d], [Vector3(0.060, 0.11, -0.095), 0.11, d], [Vector3(-0.060, 0.11, 0.115), 0.11, d], [Vector3(0.060, 0.11, 0.115), 0.11, d]]
	body.add_child(b.cubes(v, m, true, true)); head.add_child(h.cubes(v, m, true, true)); tail.add_child(l.cubes(v, m, true, true))
	for s: float in [-1.0, 1.0]: e.of(MK.PLAIN).ball(Vector3(s * eye[0], eye[1], eye[2]), Vector3(eye[3], eye[3] * 1.25, eye[3] * 0.8), dark, 8).ball(Vector3(s * (eye[0] + eye[3] * 0.4), eye[1] + eye[3] * 0.5, eye[2] - eye[3] * 0.5), Vector3.ONE * eye[3] * 0.36, Color.WHITE, 5, 0.8)
	eyes.add_child(e.cubes(0.010, m, false))
	for q: Array in feet: var n := Node3D.new(); n.position = q[0]; body.add_child(n); legs.append(n); n.add_child(MK.new().of(MK.FUR if id not in ["penguin", "duckling"] else MK.LEATHER).cyl(Vector3(0, -q[1] + 0.02, 0), Vector3(0, 0.015, 0), 0.021, 0.028, q[2], 7).ball(Vector3(0, -q[1] + 0.012, -0.018), Vector3(0.028, 0.014, 0.040), q[2], 8).cubes(0.018, m, true, true))
	_was = position
func _ear(on: Node3D, at: Vector3, tall: float, wide: float, c: Color, inner: Color, lean: float) -> void:
	var q := Node3D.new(); q.position = at; q.rotation.z = -lean; on.add_child(q); ears.append(q); q.set_meta("lean", -lean); q.add_child(MK.new().of(MK.EAR).lathe([Vector2(wide * 0.8, -0.01), Vector2(wide, tall * 0.35), Vector2(wide * 0.7, tall * 0.8), Vector2(0.002, tall)], Transform3D(Basis.from_scale(Vector3(1, 1, 0.55)), Vector3.ZERO), c, 9).ball(Vector3(0, tall * 0.42, -wide * 0.42), Vector3(wide * 0.55, tall * 0.34, wide * 0.24), inner, 7).cubes(0.018, G.lined(1.0), true, true))

# ---------------------------------------------------------------- you and it
func voice(db := -6.0) -> void: if _said <= 0.0: _said = 1.2; G.sfx.play("peep_" + id, position, db, randf_range(0.94, 1.08))
func do_pet() -> void: pal = G.player; pet = 2.4; vel = Vector3.ZERO; G.player.pack_t = -1.0; G.fx.hearts(position + Vector3.UP * 0.45, 5); voice(-2.0); G.days.tally("petted")
## Come along, or stay at home. It understands every word.
func ask(to_home: bool) -> void:
	pal = G.player; home = to_home; nook = -1; act = "sit"; t = 1.0; voice(-3.0); G.fx.hearts(position + Vector3.UP * 0.45, 3)
	if to_home and not House.here(self): act = "off"; t = 1.4; G.ui.toast("%s trots off home, and will be by the fire." % Friends._cap(called()), 3.5)
	elif to_home: G.ui.toast("%s stays at home. Somebody has to mind the fire." % Friends._cap(called()), 3.5)
	else: G.ui.toast("%s comes along!" % Friends._cap(called()), 3.0)
	G.pets.line_up(); G.main.save_game()
func place(at: Vector3, y := NAN) -> void: position = G.world.at(at.x, at.z); vel = Vector3.ZERO; high = 0.0; _stuck = 0.0; _was = position; yaw = y if not is_nan(y) else yaw; reset_physics_interpolation()

# ---------------------------------------------------------------- every step
func step(dt: float) -> void:
	_t += dt; t -= dt; pet = maxf(0.0, pet - dt); _said = maxf(0.0, _said - dt); var inside := House.here(self)
	if home and not inside and act != "off": _to_nook(); inside = true
	if pal == null or not is_instance_valid(pal) or not pal in G.players: pal = G.nearest(position)
	var want := Vector3.ZERO; var sp := 0.0; var fast: float = KINDS[id].fast
	if pet > 0.0: yaw = G.damp_ang(yaw, G.yaw_of(pal.position - position), 5.0, dt)
	elif act == "off": # on the way home, until nobody sees it any more
		var d := G.flat(G.days.door() - position); want = d.normalized(); sp = 3.6; if d.length() < 1.2 or t < -1.0 and not G.seen(position + Vector3.UP * 0.2, 40.0) or t < -14.0: act = "sit"; _to_nook()
	elif home:
		if act == "walk":
			var d := G.flat(goal - position); if d.length() < 0.16 or t < 0.0: _settle()
			else: want = d.normalized(); sp = 1.3 if d.length() > 0.6 else 0.6
		elif t < 0.0: _next_nook()
	elif G.away(pal) and not inside:
		var d := G.flat(G.lift.waiting() + Vector3(0.7 * line - 1.0, 0, 0.8) - position); act = "sit"; if d.length() > 1.2: want = d.normalized(); sp = clampf(d.length(), 0.8, fast); act = "walk"
	elif House.room(pal) != House.room(self): act = "sit"      # you went in, or out. It will be with you in a moment: Pets.follow
	else:
		var to: Vector3 = G.pets.before(self); var d := G.flat(to - position); var far := d.length(); var busy := pal.in_fight or pal.mode in ["sleigh", "pillion"] or pal.mode == "ride" and pal.mount is Dragon
		_far = _far + dt if G.flat(pal.position - position).length() > 26.0 and not busy else 0.0; if _far > 1.0: # round the next corner, and there it is
			var a := pal.cam_yaw + randf_range(-0.7, 0.7); var q := G.world.push_out(pal.position + Vector3(sin(a), 0, cos(a)) * 11.0, 0.2); if not G.seen(G.world.at(q.x, q.z, 0.2), 60.0) or _far > 6.0: place(q); _far = 0.0
		act = "sit"; if not busy and far > (0.42 if line > 0 else 0.55) and (far > 1.0 or pal.vel.length() > 0.5): want = d.normalized(); sp = clampf(far * 2.6, 0.7, maxf(fast, pal.vel.length() * 1.15)); act = "walk"
		elif t < 0.0: t = randf_range(4, 10); if randf() < 0.3 and G.far(position) < 8.0: voice(-12.0)
	_move(want, sp, dt); _animate(dt)
func _next_nook() -> void:
	var p: Player = null; for q in G.players: if House.here(q) and q.position.y < House.O.y + 1.0 and q.mode in ["sit", "free"] and randf() < 0.45: p = q
	act = "walk"; t = 14.0; _down_()
	if p: var a := randf() * TAU; var q := House.push_out(p.position + Vector3(cos(a), 0, sin(a)) * 0.8, 0.18); nook = -1; goal = q; return      # somebody is home: that is the best place
	var free := range(NOOKS.size()).filter(func(i: int) -> bool: return i != nook and G.pets.nook_free(i, self)); nook = free.pick_random() if not free.is_empty() else -1; goal = House.O + ((NOOKS[nook][0] as Vector3) if nook >= 0 else Vector3(0.6, 0, 3.4)); goal = House.push_out(goal * Vector3(1, 0, 1) + Vector3(0, House.O.y, 0), 0.14) if nook >= 0 and NOOKS[nook][0].y > 0.3 else goal
func _settle() -> void:
	act = "sit" if nook < 0 else NOOKS[nook][1]; t = randf_range(9, 26) if act != "eat" else randf_range(3, 6); vel = Vector3.ZERO
	if nook >= 0 and G.pets.nook_free(nook, self): var q: Vector3 = House.O + NOOKS[nook][0]; if q.y - House.O.y > 0.04: position = Vector3(q.x, position.y, q.z); high = q.y - House.O.y; _y = maxf(_y, 0.10); reset_physics_interpolation()
func _down_() -> void:
	if high > 0.3: var q := House.push_out(Vector3(position.x, House.O.y, position.z), 0.18); position = q; reset_physics_interpolation()
	high = 0.0
## Straight to a place by the fire: at the start of a day, or when nobody saw it go.
func _to_nook() -> void:
	var free := range(NOOKS.size()).filter(func(i: int) -> bool: return G.pets == null or G.pets.nook_free(i, self)); nook = free.pick_random() if not free.is_empty() else 0; var q: Vector3 = House.O + NOOKS[nook][0]; position = Vector3(q.x, House.O.y, q.z); high = q.y - House.O.y; act = NOOKS[nook][1]; t = randf_range(8, 30); vel = Vector3.ZERO; yaw = randf() * TAU; _was = position; reset_physics_interpolation()
func _move(want: Vector3, sp: float, dt: float) -> void:
	if want != Vector3.ZERO:
		if G.flat(position - _was).length() < sp * dt * 0.3: _stuck += dt
		else: _stuck = maxf(0.0, _stuck - dt * 0.4)
		if _stuck > 0.25: want = want.rotated(Vector3.UP, _side * 1.35)
		if _stuck > 1.8: _side = -_side; _stuck = 0.3
	else: _stuck = 0.0
	_was = position; vel = G.dampv(vel, want * sp, 7.0 if not G.world.on_ice(position.x, position.z) else 2.0, dt); if vel.length() < 0.02: vel = Vector3.ZERO
	if vel != Vector3.ZERO: var p := G.world.push_out(position + vel * dt, 0.13); position.x = p.x; position.z = p.z
	var g := G.world.ground(position.x, position.z) + high; position.y = G.damp(position.y, g, 16.0, dt) if absf(position.y - g) < 1.5 else g
	if vel.length() > 0.25: yaw = G.damp_ang(yaw, G.yaw_of(vel), 9.0, dt)

# ---------------------------------------------------------------- how it moves
func _animate(dt: float) -> void:
	var v := vel.length(); _go = move_toward(_go, smoothstep(0.1, 0.7, v), dt * 6.0); var gait: String = KINDS[id].gait; var nap := act == "nap" and v < 0.1 and pet <= 0.0; _low = move_toward(_low, 1.0 if nap else 0.0, dt * 1.5); var sit := (1.0 - _go) * (1.0 - _low); var y := 0.0; var roll := 0.0; var pitch := 0.0; _y = maxf(0.0, _y - dt * 0.4)
	match gait:
		"hop":
			_ph += v * dt / 0.62 + (dt * 0.0); var u := fposmod(_ph, 1.0); y = sin(u * PI) * 0.16 * _go * clampf(v / 2.5, 0.5, 1.4); pitch = cos(u * PI) * 0.35 * _go; for i in 4: legs[i].rotation.x = (cos(u * PI) * (1.0 if i > 1 else -1.0) * 0.8) * _go + 0.35 * _low
			for i in ears.size(): ears[i].rotation.x = 0.35 * _go + cos(u * PI) * 0.35 * _go + 0.08 * sin(_t * 1.7 + i) + 1.0 * _low
		"trot":
			_ph += v * dt / 0.42; for i in 4: legs[i].rotation.x = sin(_ph * TAU + (PI if i in [1, 2] else 0.0)) * 0.65 * _go
			y = absf(sin(_ph * TAU)) * 0.022 * _go; roll = sin(_ph * TAU) * 0.04 * _go; pitch = -0.16 * sit if id != "hedgehog" else 0.0
		"waddle":
			_ph += v * dt / 0.30; roll = sin(_ph * TAU) * 0.20 * _go; y = absf(sin(_ph * TAU)) * 0.020 * _go; for i in 2: legs[i].rotation.x = sin(_ph * TAU + i * PI) * 0.55 * _go
			for i in arms.size(): var s := -1.0 if i == 0 else 1.0; arms[i].rotation.z = s * (0.12 + 0.45 * _go * absf(sin(_ph * TAU)) + (0.9 * absf(sin(_t * 11.0)) if pet > 0.0 else 0.0))
	var eat := 0.5 + 0.2 * sin(_t * 9.0) if act == "eat" and v < 0.1 else 0.0; body.position.y = y + _y - 0.055 * _low * (0.6 if id in ["hedgehog", "duckling", "bunny"] else 1.0); body.rotation = Vector3(pitch, yaw, roll + (0.06 * sin(_t * 13.0) if pet > 0.0 else 0.0)); body.scale = Vector3(1.0 + 0.05 * _low, 1.0 - 0.10 * _low + 0.015 * sin(_t * (2.2 if not nap else 1.4)), 1.0)
	if nap: for i in legs.size(): legs[i].rotation.x = lerpf(legs[i].rotation.x, 1.1 if i > 1 else -1.1, _low)
	tail.rotation = Vector3(0.05 * sin(_t * 1.6) - 0.2 * _low, (0.5 if pet > 0.0 else 0.22) * sin(_t * (9.0 if pet > 0.0 else 2.3)) * (1.0 - _low), 0)
	var to := 0.0; if pal and is_instance_valid(pal) and not nap and v < 1.5: var d := pal.position - position; if d.length() < 6.0: to = clampf(wrapf(G.yaw_of(d) - yaw, -PI, PI), -0.9, 0.9)
	_look = G.damp(_look, to, 4.0, dt); head.rotation = Vector3(0.0, _look, 0.08 * sin(_t * 0.9) + (0.2 * sin(_t * 7.0) if pet > 0.0 else 0.0))
	head.rotation.x = (0.20 if to != 0.0 else 0.0) * (1.0 - _go) - pitch * 0.6 - eat - 0.35 * _low
	_wink -= dt; if _wink < 0.0: _wink = randf_range(1.8, 5.0)
	eyes.scale.y = G.damp(eyes.scale.y, 0.12 if _wink < 0.1 or nap or pet > 0.0 else 1.0, 26.0, dt)
	_step += v * dt; if _step > (0.62 if gait == "hop" else 0.26): _step = 0.0; if not House.here(self) and not G.world.on_pond(position.x, position.z): var r := Basis(Vector3.UP, yaw) * Vector3(0.05 * _side, 0, 0); _side = -_side; G.trails.dab(position + r, 0.045, 0.5)
