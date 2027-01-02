class_name Keeper
extends Node3D
## Somebody with fur or feathers behind a counter. Notices you, waves, and has something to say once a day.

## fur, belly, what the ears are like, how far the nose sticks out, nose, what else
const KIND := {
	"bakery": ["7a5236", "d0a273", "round", 0.10, "2c2230", "bear"], "hats": ["cdb79c", "f3e8d8", "tall", 0.05, "d98a8a", "hare"], "coats": ["5d4b48", "f4eee2", "side", 0.10, "2c2230", "sheep"], "sweets": ["d9783c", "fbeed6", "point", 0.15, "2c2230", "fox"],
	"balls": ["2f3a58", "f6f3ee", "", 0.10, "f0a040", "penguin"], "pets": ["8a8690", "f3efe8", "round", 0.13, "2c2230", "badger"], "sleds": ["84573a", "c99a6e", "round", 0.08, "2c2230", "beaver"], "music": ["a39aa3", "efe3e0", "big", 0.10, "e79aa4", "mouse"],
	"grocer": ["e2aa62", "fdf3e0", "round", 0.05, "d98a8a", "hamster"],
	"film": ["46557a", "f4f2ee", "", 0.17, "8a8792", "magpie"],
	"toys": ["8d8c96", "eeeae4", "point", 0.11, "2c2230", "raccoon"], "home": ["8f6a4a", "e9d3b0", "tuft", 0.04, "f0b040", "owl"], "flowers": ["d8b48c", "f3e2c8", "round", 0.12, "2c2230", "hedgehog"], "books": ["4c4552", "8a7f8c", "", 0.14, "f0a0a8", "mole"]}
var id := ""; var kname := ""; var look := {}; var head: Node3D; var body: Node3D; var arm: Node3D; var eyes: MeshInstance3D; var yaw := 0.0; var wave := 0.0; var joy := 0.0
var _t := randf() * 9.0; var _at := Vector2.ZERO; var _here := false; var _told := 0; var _blink := 2.0; var _w := 0.0; var _rest := 0.0

func setup(s: Array) -> void:
	id = s[0]; kname = Goods.SHOP[id][1]; look = {"coat": Color(s[5] as String)}; position = Lane.behind(s); yaw = s[2] + PI; rotation.y = yaw
	var k: Array = KIND[id]; var fur := Color(k[0] as String); var pale := Color(k[1] as String); var dk := Color("2c2230"); var who: String = k[5]; var m := G.lined(0.9); var V := 0.03
	body = Node3D.new(); add_child(body); var b := MK.new().of(MK.FUR).lathe([Vector2(0.001, 0), Vector2(0.24, 0), Vector2(0.29, 0.16), Vector2(0.27, 0.40), Vector2(0.17, 0.62), Vector2(0.001, 0.66)], Transform3D(), fur, 16)
	if who == "sheep": for i in 26: var a := i * 2.4; var y := 0.06 + 0.54 * i / 26.0; b.ball(Vector3(cos(a) * (0.27 - y * 0.18), y, sin(a) * (0.27 - y * 0.18)), Vector3.ONE * 0.085, pale.darkened(0.05 * (i % 3)), 7)
	if who == "hedgehog": for i in 46: var a := PI * 0.5 + (i * 2.4 - floorf(i * 2.4 / PI) * PI) - PI * 0.5; var y := 0.08 + 0.5 * (i % 9) / 9.0; var d := Vector3(cos(a), 0.35, sin(a)); b.cyl(Vector3(d.x * 0.22, y, d.z * 0.22), Vector3(d.x * 0.36, y + 0.09, d.z * 0.36), 0.04, 0.012, Color("6b4f3c") if i % 3 else Color("cdb08a"), 5)
	b.of(MK.FUR).ball(Vector3(0, 0.34, -0.12), Vector3(0.19, 0.26, 0.17), pale if who != "sheep" else pale.lightened(0.1), 14)
	b.of(MK.CLOTH).box(Transform3D(Basis(Vector3.RIGHT, -0.10), Vector3(0, 0.30, -0.285)), Vector3(0.17, 0.20, 0.018), 0.015, look.coat); b.torus(Vector3(0, 0.50, 0), 0.215, 0.022, look.coat, 18, 6)
	body.add_child(_lit(b).cubes(V, m, true, true))
	head = Node3D.new(); head.position = Vector3(0, 0.84, -0.02); body.add_child(head); var h := MK.new().of(MK.FUR); var R := 0.235; var long: float = k[3]
	h.ball(Vector3.ZERO, Vector3(R * 1.05, R * 0.95, R), fur, 18)
	match k[2]:
		"round": for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.17, 0.18, 0.02), Vector3(0.075, 0.075, 0.05), fur.darkened(0.05), 10).ball(Vector3(q * 0.17, 0.18, -0.02), Vector3(0.045, 0.045, 0.03), pale, 8)
		"big": for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.21, 0.19, 0.03), Vector3(0.14, 0.14, 0.05), fur.darkened(0.04), 12).ball(Vector3(q * 0.21, 0.19, -0.01), Vector3(0.09, 0.09, 0.03), Color("f0b8b4"), 10)
		"tall": for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.10, 0.40, 0.03), Vector3(0.055, 0.23, 0.045), fur, 10, 0, 0, Vector3(0, 0, -q * 0.18)).ball(Vector3(q * 0.10, 0.40, -0.01), Vector3(0.028, 0.17, 0.03), Color("f0b8b4"), 8, 0, 0, Vector3(0, 0, -q * 0.18))
		"point": for q: float in [-1.0, 1.0]: h.cyl(Vector3(q * 0.15, 0.13, 0.02), Vector3(q * 0.19, 0.36, 0.03), 0.09, 0.012, fur.darkened(0.05), 8).cyl(Vector3(q * 0.15, 0.15, -0.03), Vector3(q * 0.185, 0.30, -0.02), 0.045, 0.01, pale, 6)
		"tuft": for q: float in [-1.0, 1.0]: h.cyl(Vector3(q * 0.13, 0.17, -0.03), Vector3(q * 0.23, 0.33, -0.01), 0.055, 0.012, fur.darkened(0.2), 7)
		"side": for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.27, 0.04, 0.02), Vector3(0.10, 0.045, 0.05), fur, 9, 0, 0, Vector3(0, 0, -q * 0.35))
	match who:
		"badger":
			h.ball(Vector3(0, 0.03, -0.045), Vector3(0.22, 0.215, 0.205), pale, 16); for q: float in [-1.0, 1.0]: h.box(Transform3D(Basis(Vector3.RIGHT, -0.15), Vector3(q * 0.105, 0.06, -0.20)), Vector3(0.042, 0.17, 0.05), 0.02, dk)
		"raccoon": h.ball(Vector3(0, -0.05, -0.05), Vector3(0.21, 0.13, 0.20), pale, 14); for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.10, 0.03, -0.165), Vector3(0.095, 0.06, 0.06), dk.lightened(0.1), 9)
		"hamster": # a little of everything, kept for later
			for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.165, -0.075, -0.085), Vector3(0.125, 0.115, 0.125), pale, 12)
			h.ball(Vector3(0, 0.15, -0.10), Vector3(0.05, 0.09, 0.14), Color("b5763a"), 10)
		"fox": for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.12, -0.07, -0.10), Vector3(0.12, 0.10, 0.12), pale, 10)
		"magpie": h.ball(Vector3(0, -0.20, -0.06), Vector3(0.20, 0.10, 0.18), pale, 12); for q: float in [-1.0, 1.0]: h.of(MK.GLASS).ball(Vector3(q * 0.10, 0.045, -0.20), Vector3(0.030, 0.030, 0.02), Color("7f9fe0"), 9, 0.05).of(MK.FUR)
		"owl", "penguin": for q: float in [-1.0, 1.0]: h.ball(Vector3(q * 0.10, 0.01, -0.14), Vector3(0.115, 0.125, 0.10), pale, 12)
		"sheep": for i in 16: var a := i * 2.4; h.ball(Vector3(cos(a) * 0.15, 0.15 + 0.05 * sin(i * 1.7), sin(a) * 0.14 + 0.05), Vector3.ONE * 0.085, pale.darkened(0.04 * (i % 3)), 7)
		"hedgehog": for i in 26: var a := PI * (i % 13) / 12.0; var up := 0.3 + 0.55 * (i / 13); h.cyl(Vector3(cos(a) * 0.17, 0.05 + up * 0.12, 0.05 + sin(a) * 0.10), Vector3(cos(a) * 0.29, 0.08 + up * 0.26, 0.10 + sin(a) * 0.20), 0.042, 0.012, Color("6b4f3c") if i % 3 else Color("cdb08a"), 5)
	if who in ["owl", "penguin", "magpie"]: h.of(MK.GLAZE).cyl(Vector3(0, -0.02, -0.21), Vector3(0, -0.06, -0.21 - long), 0.05, 0.012, Color(k[4] as String), 8)
	else:
		h.of(MK.FUR).ball(Vector3(0, -0.055, -0.19 - long * 0.35), Vector3(0.10, 0.075, 0.07 + long * 0.5), pale if who not in ["sheep", "mole"] else fur.lightened(0.12), 11).of(MK.LEATHER).ball(Vector3(0, -0.02, -0.235 - long * 0.85), Vector3(0.042, 0.032, 0.03) * (1.4 if who == "mole" else 1.0), Color(k[4] as String), 8)
	if who == "beaver": h.of(MK.PLAIN).box(Transform3D(Basis(), Vector3(0, -0.13, -0.235)), Vector3(0.035, 0.035, 0.012), 0.005, Color("fff6e6"))
	if who == "magpie": h.of(MK.BRASS).torus(Vector3(0.10, 0.045, -0.235), 0.078, 0.018, Color("f0cf70"), 16, 6, 0, 0, Vector3(PI / 2, 0, 0)).tube([Vector3(0.17, 0.02, -0.22), Vector3(0.24, -0.08, -0.14), Vector3(0.20, -0.20, -0.08)], 0.011, Color("f0cf70"), 5)      # a glass for looking at very small pictures
	if who == "mole": h.of(MK.BRASS); for q: float in [-1.0, 1.0]: h.torus(Vector3(q * 0.09, 0.045, -0.225), 0.062, 0.013, Color("e8c25a"), 14, 5, 0, 0, Vector3(PI / 2, 0, 0))
	if id == "bakery": h.of(MK.CLOTH).lathe([Vector2(0.17, 0.19), Vector2(0.17, 0.27), Vector2(0.23, 0.36), Vector2(0.19, 0.46), Vector2(0.001, 0.48)], Transform3D(), Color("fffaf0"), 14, 0, 0, 7, 0.10)
	elif id == "flowers": h.of(MK.EAR).ball(Vector3(0.12, 0.20, -0.10), Vector3.ONE * 0.06, Color("ff9ec2"), 8, 0.05).ball(Vector3(0.12, 0.21, -0.15), Vector3.ONE * 0.025, Color("f0c050"), 6, 0.1)
	head.add_child(_lit(h).cubes(V, m, true, true))
	var e := MK.new(); for q: float in [-1.0, 1.0]: e.of(MK.PLAIN).ball(Vector3(q * 0.09, 0.045, -0.228), Vector3(0.032, 0.040, 0.016), dk if who != "raccoon" else Color("0c0810"), 8).ball(Vector3(q * 0.09 + 0.012, 0.062, -0.245), Vector3.ONE * 0.012, Color.WHITE, 5, 0.8)
	eyes = e.cubes(0.015, m, false); head.add_child(eyes)
	for q: float in [-1.0, 1.0]:
		var a := Node3D.new(); a.position = Vector3(q * 0.20, 0.52, -0.02); a.rotation.z = q * 0.25; body.add_child(a); a.add_child(MK.new().of(MK.FUR).cyl(Vector3.ZERO, Vector3(0, -0.24, -0.03), 0.06, 0.055, fur, 9).ball(Vector3(0, -0.26, -0.04), Vector3.ONE * 0.065, fur.darkened(0.12) if who != "sheep" else fur, 9).cubes(V, m, true, true)); if q > 0: arm = a

## It is dim in there, and you want to see who is smiling at you.
func _lit(k: MK) -> MK:
	for i in k.u2.size(): k.u2[i].x = maxf(k.u2[i].x, 0.20)
	return k

## Somebody is trying to work here.
func bonk(b: Balls.Ball) -> void:
	G.fx.burst(b.p, -b.v.normalized(), 1.1); G.sfx.play("hit1", b.p); G.sfx.play("oof0", position, -4.0, 1.25); joy = 0.8; wave = 0.0; if not G.naughty.has(self): G.ui.say(self, ["Oi! I'm working here!", "My clean counter!", "Well, really!", "Is that how we say hello?"].pick_random(), 2.2); G.naughty.hit(b.who, self)
func _process(dt: float) -> void:
	if G.main.state != "play": return
	_rest -= dt; if _rest > 0.0: return
	if G.eye_far(position) > 26.0: _rest = randf_range(0.3, 0.5); return      # all of them breathing where nobody can see it was a third of all the work
	_t += dt; wave = maxf(0.0, wave - dt); joy = maxf(0.0, joy - dt); var p := G.nearest(global_position); var d := p.position - global_position; var far := G.flat(d).length(); var want := Vector2(sin(_t * 0.31) * 0.35, sin(_t * 0.43) * 0.06)
	if far < 9.0 and p.mode != "sleigh":      # up there nobody hears you
		want = Vector2(clampf(wrapf(G.yaw_of(d) - yaw, -PI, PI), -1.0, 1.0), clampf((d.y + 1.1 - 1.2) / maxf(far, 1.0), -0.35, 0.35))
		if not _here and far < 6.5: _here = true; wave = 1.5
		if far < 5.2 and _told != G.days.n and not G.naughty.has(self) and not p.in_fight and not G.ui.bubbles.keys().any(func(k: Variant) -> bool: return k is Keeper): # one at a time: nobody can listen to four of them at once
			_told = G.days.n; var l: Array = Goods.SHOP[id][2]; G.ui.say(self, l[(G.days.n + hash(id)) % l.size()], 4.2); G.sfx.play("hum", global_position, -12.0, 0.8 + 0.05 * (absi(hash(id)) % 9))
	elif far > 14.0: _here = false
	_at = _at.lerp(want, 1.0 - exp(-5.0 * dt)); head.rotation = Vector3(_at.y + 0.05 * sin(_t * 1.3), _at.x, 0.07 * sin(_t * 0.7)); _w = move_toward(_w, 1.0 if wave > 0.0 else 0.0, dt * 5.0)
	arm.rotation = Vector3(0, 0, 0.25 + smoothstep(0.0, 1.0, _w) * (2.35 + 0.35 * sin(_t * 11.0))); body.position.y = absf(sin(_t * 9.0)) * 0.09 * minf(joy, 1.0); body.scale = Vector3(1.0 - 0.012 * sin(_t * 2.1), 1.0 + 0.016 * sin(_t * 2.1), 1.0)
	_blink -= dt; if _blink < 0.0: _blink = randf_range(1.8, 5.0)
	eyes.scale.y = 0.15 if _blink < 0.10 else 1.0
