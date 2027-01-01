class_name Visit
extends Node3D
## Santa comes to town, in the open for once: a sleigh, four reindeer, something for everybody, and a seat for whoever wants to help with the chimneys.
## House rules: he comes when he is asked, on any evening you like, and never because of a date. He stays until you wave him off. Nobody goes without:
## what you have not opened waits under the big pine, and a parcel that misses the chimney lands on the doorstep. No snowball ever hits him, or them.

const SPOT := Vector3(6.2, 0, -4.1)      # where he stands with his sack
const PLACE := {"Pip": Vector2(4.4, -2.8), "Juniper": Vector2(4.5, -1.6), "Bram": Vector2(8.0, -1.8), "Otis": Vector2(8.8, -2.6), "Wren": Vector2(9.5, -3.4)}      # with room for you in the middle
const TREE := [Vector2(5.9, -6.6), Vector2(6.7, -5.95), Vector2(5.2, -7.5), Vector2(7.6, -5.6)]      # under the big pine, by whose peg it is

# Up to 1 m the height is meant above the snow. Every bend was measured against every tree and roof: t_flight in tools/crew/visit.gd does it again.
const LAND := [Vector3(-26, 14, 15), Vector3(-3, 12.5, 31), Vector3(26, 12, 27), Vector3(44, 10, 14), Vector3(47, 7.5, 1), Vector3(38, 5.0, -6.6), Vector3(27, 2.6, -7.0), Vector3(18, 0.45, -6.1), Vector3(12.5, -0.08, -5.45), Vector3(8.3, -0.08, -4.75), Vector3(3, -0.08, -4.9)]
const RISE := [Vector3(3, -0.08, -4.9), Vector3(0.4, -0.05, -4.95), Vector3(-2.0, 0.25, -6.2), Vector3(-3.8, 2.2, -10), Vector3(-4.8, 4.9, -14.6)]
const COME := [Vector3(-20, 46, -108), Vector3(-42, 30, -64), Vector3(-42, 20, -18)]
const ROUND := [Vector3(-5.6, 7.6, -20.4), Vector3(-7.0, 9.0, -26.2), Vector3(-10.8, 9.6, -29.8), Vector3(-14.8, 9.7, -27.4), Vector3(-15.9, 9.5, -20.8), Vector3(-15.1, 9.2, -13.9), Vector3(-15.4, 9.5, -7), Vector3(-18.8, 9.6, -0.6), Vector3(-24.6, 9.6, 4.0), Vector3(-26.8, 9.5, 9.2), Vector3(-23.2, 9.4, 12.8), Vector3(-16.7, 9.2, 11.1), Vector3(-9, 9.3, 13.6), Vector3(-0.8, 9.2, 19.5), Vector3(11, 9.4, 25.5),
	Vector3(22.3, 9.2, 29.5), Vector3(33.1, 9.2, 29.5), Vector3(43.5, 9.5, 29.3), Vector3(51, 9.8, 31.2), Vector3(54, 9.8, 36), Vector3(51, 9.6, 40.8), Vector3(46.5, 9.4, 42.3), Vector3(40.9, 9.2, 42.5), Vector3(32.5, 9.3, 42.8), Vector3(24.7, 9.2, 42.5), Vector3(14, 9.8, 40.5), Vector3(8, 10.2, 32), Vector3(9, 9.8, 21), Vector3(15, 9.2, 13), Vector3(25, 11.5, 3), Vector3(37, 16, -14), Vector3(34, 24, -38), Vector3(8, 32, -56), Vector3(-24, 32, -50), Vector3(-42, 22, -18)]
const AWAY := [Vector3(-6.6, 8.5, -22), Vector3(-6, 17, -40), Vector3(8, 32, -66), Vector3(30, 52, -104), Vector3(60, 76, -150)]

## Eight chimneys in the order he likes best: which one (World.chimneys), and what there is to say about it.
const HOUSES := [[3, "The blue shutters first. Gently does it."], [0, "The red one, by the pond."], [1, "And this one's yours. I didn't see a thing."], [4, "The Warm Bun. Breathe in. ...Go on, once more."],
	[5, "Woolgather. My mittens come from here."], [7, "Wind-Up. Listen, the chimney ticks."], [6, "Paws & Whiskers. Small parcels. Many paws."], [2, "The honey-coloured one on the corner. Last one!"]]
const HIT := ["Down it goes!", "Ho ho! Right in.", "They'll never know how.", "That's how it's done."]; const PORCH := ["On the doorstep. They'll fall over it. Splendid.", "By the door. Even better, no soot.", "A soft landing. That counts."]; const MINE := ["I've got that one.", "Leave this one to me.", "Hup! In it goes."]
const AHEAD := 3.0; const REACH := [4.4, 3.5, 2.9]      # let go this far before the chimney; and how much earlier or later still goes down it

## What was in the parcels. A different one each time he comes.
const FOR := {
	"Pip": ["It's a BOX! I LOVE it! ...There's something IN it?!", "A DRUM! Juniper, look! A DRUM!", "It's a hat for my HAT!", "STICKERS! A HUNDRED! No. ELEVEN! That's MORE!"],
	"Juniper": ["A book with nothing in it. ...Yet. He knows me.", "Red laces. My boots feel important.", "Tea that smells like a whole forest.", "A candle. For evenings that want one more hour."],
	"Bram": ["A spoon. Undented. I'll work on that.", "Cinnamon sticks. A proper bundle. I need a moment.", "Socks. Three pairs. He understands everything.", "A whisk. I'm not crying. It's the steam."],
	"Wren": ["A stopwatch! Now you'll ALL see. With numbers.", "Mittens with GRIP. This changes everything.", "A whistle! You'll all regret this.", "A map of the shortcuts. I only knew nine of them."],
	"Otis": ["One mitten. It's the one I lost in autumn.", "An empty jar. \"For a cloud\", it says. How practical.", "A magnifying glass. The flakes will be so pleased.", "A small bell that doesn't ring. I like it best of all."]}
const PAWS := ["For Biscuit: a ball that squeaks. It has already stopped squeaking.", "For Biscuit: a very long bone. He can't turn round with it.", "For Biscuit: a blanket with his name on. He can't read it. He knows."]
const WHISKERS := ["{cat} got a ball of wool, and sat down in the wrapping paper.", "{cat} got a cushion, and sat down next to it.", "{cat} got a feather on a string, and is thinking about it."]; const MANE := ["{uni} got an apple with a ribbon on. The ribbon went first.", "{uni} got a carrot, and gave Thimble half."]

var act := ""                    # "" not here, bells, in, here, up (on the round), bye
var came := 0; var rides := 0; var asked := false; var read := false; var was := 0      # how often he was here, and on which day last
var owe := {}; var got := {}; var hearth := false; var crumbs := 0      # presents nobody has opened yet, by peg; opened tonight; a parcel down your own chimney; cones still lying about
var t := 0.0; var z: Sleigh; var seats: Array = [null, null, null, null]; var aboard := {}; var line: Array = []; var flights: Array = []; var boxes: Array = []; var bits: Array = []; var off: Array[float] = []; var went: Array = []; var gave := {}
var _late := 0.0; var _bell := 0.0; var _said := {}; var _out: Array = []; var _cols: Array = []; var _ring: MeshInstance3D; var _shine: StandardMaterial3D; var _under := {}; var _tell: Array = []; var _cool := {}; var _quiet := 0.0; var _wait := 25.0; var _told := false

# ---------------------------------------------------------------- a letter
## Nobody writes letters in the middle of their first lesson.
func open_to() -> bool: return G.main._guide != 1 and (G.days.n > 1 or Main.TASKS.filter(func(q: Array) -> bool: return G.main.is_done(q[0])).size() >= 5)
func letter() -> bool: return came == 0 and not read and act == "" and not asked and open_to()
func can_ask() -> bool: return act == "" and not asked and was != G.days.n and open_to()
func busy() -> bool: return act != "" or asked
func box() -> Vector3: var p: Vector3 = G.days.home * Vector3(1.95, 0, 4.4); return G.world.at(p.x, p.z)

func write(p: Player) -> void:
	G.main.hold(p, _letter)
func _letter() -> void:
	var ui := G.ui; var first := letter(); var v := ui._open("letter", Control.PRESET_CENTER, Vector2.ZERO, 560)
	var say := func(s: String, sz: int, c: Color, w: int) -> void: var l := ui.label(s, sz, c, w); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 540; v.add_child(l)
	if first:
		say.call("A letter, with a hoof print on it", 28, UI.ROSE, 700); say.call("To everybody in the hollow,", 20, UI.INK, 600)
		say.call("The reindeer say yours are the best roofs for miles. We would like to come by, with something for each of you. Any evening will do. Just say the word.", 20, UI.INK, 500)
		say.call("Four seats are free in the sleigh, and I could use a hand with the chimneys.", 20, UI.INK, 500); say.call("S. C.", 20, UI.INK, 600); say.call("P.S. That was not me behind the bakery.", 17, UI.MUTE.darkened(0.2), 500)
	else: say.call("A letter to Santa", 28, UI.ROSE, 700); say.call("Dear Santa,", 20, UI.INK, 600); say.call("The lamps are lit, the green is clear, and there is cocoa. Would you like to come by tonight? Thimble, Nutmeg, Bilberry and Noodle, too.", 20, UI.INK, 500); say.call("All of us", 20, UI.INK, 600)
	var yes := ui.button("Come tonight!" if first else "Into the mailbox with it", G.party.pages.ask.bind("%s would like to ask Santa over, tonight.", send), true); v.add_child(yes); v.add_child(ui.button("Some other evening", _later)); ui._back = _later; ui._focus(yes)
func _later() -> void: read = true; G.main.resume(); G.ui.toast("Whenever you like. The mailbox knows the way.", 4.0); G.main.save_game()
func send() -> void:
	G.main.resume(); read = true; asked = true; _late = 0.0; G.sfx.ui("pickup", -4.0, 1.1); if G.world.night < 0.8: G.world.hurry = 0.64      # and stays, until you go to bed
	G.ui.toast("Off it goes. Is it getting dark, or is that just me?" if G.world.night < 0.8 else "Off it goes. Keep an ear open.", 4.5); G.main.save_game()

# ---------------------------------------------------------------- the evening
func tick(dt: float) -> void:
	if G.main.state != "play": return
	_fly(dt); _climb(dt); _quiet -= dt
	if not _tell.is_empty() and G.ui.quiet() and G.fight.state == "off": G.ui.toast(_tell.pop_front(), 5.5)
	_pick_up()
	if act == "": _maybe(dt); return
	t -= dt
	if act == "bells":
		_bell -= dt; if _bell < 0.0: _bell = 0.42; G.sfx.ui("jingle", lerpf(-8.0, -20.0, clampf(t / 7.0, 0.0, 1.0)), 1.0 + randf() * 0.05)
		if t < 0.0: _arrive()
		return
	for n: Npc in G.main.npcs: if leads(n) and not aboard.has(n): G.friends.eve._nearer(n)
	if act == "in":
		var left := z.path.get_baked_length() - z.s; z.top = 17.0 if left > 150.0 else (11.0 if left > 45.0 else 7.0)
		if left < 95.0 and not _said.has("hoho"): _said.hoho = true; G.sfx.play("hoho", z.position, 4.0); _shout("Ho ho ho! Mind your hats!", 3.0)
		z.step(dt); _carry(dt); _aside(); if z.done(): _down()
	elif act == "here": z.step(dt); _carry(dt); _stands(dt); _hand_out()
	elif act == "up": _tour(dt)
	elif act == "bye":
		if t > 0.0: z.step(dt); _carry(dt); return
		if z.path == null: _solid(false); z.follow(Sleigh.way(RISE + AWAY), 7.0); G.sfx.play("hoho", z.position, 0.0)
		z.top = 7.5 if z.s < 60.0 else 16.0; z.step(dt); _carry(dt); _aside(); _sprinkle(); if z.s > 172.0: _end()

func _maybe(dt: float) -> void:
	if G.fight.state != "off" or G.friends.who != null or G.naughty.on(): return
	if letter() and not _told and G.ui.quiet() and G.world.night < 0.95: _wait -= dt; if _wait < 0.0: _told = true; G.ui.toast("The flag on your mailbox is up. Somebody has written to you.", 6.0)
	if asked and G.world.night > 0.8:
		_late += dt; if _late > 3.0: begin()
	elif came == 0 and not read and G.days.n > 1 and G.world.night > 0.95 and open_to() and not G.friends.eve.on() and G.ui.quiet(): _late += dt; if _late > 45.0: begin()      # the first time he does not wait to be asked
## You hear him long before you see him.
func begin() -> void:
	act = "bells"; t = 7.0; _late = 0.0; asked = false; got = {}; line = []; _said = {}; _bell = 0.0; G.santa._gone(999.0); z = MK.soon(Sleigh.make); add_child(z); z.visible = false; for d in z.deer: d.visible = false
	for r in z.reins: r.visible = false
	_clear_way(); G.ui.toast("Shh. Do you hear that? Bells. High up.", 4.0)
func _arrive() -> void:
	act = "in"; z.visible = true; z.follow(Sleigh.way(COME + LAND), 17.0, 14.0); z.step(0.001); z.fresh(); for d in z.deer: d.visible = true
	for r in z.reins: r.visible = true
	var s := G.santa; s.act = "visit"; s.kname = "Santa"; s.visible = true; s.peeking = false; s.crouch = false; s.giggle = 0.0; aboard[s] = {"at": Sleigh.DRIVER, "u": 1.0, "from": Vector3.ZERO}; s.mode = "sleigh"; _carry(0.0); s.reset_physics_interpolation()
func _down() -> void:
	z.rest(); act = "here"; t = 1.6; _solid(true); _step_out(G.santa, SPOT); G.sfx.play("hoof0", z.position, -4.0, 0.8); G.fx.burst(z.position + Vector3.UP * 0.1, Vector3.UP, 1.5)
	came += 1; was = G.days.n; line = [["you"]]; for p in G.players: G.days.fact("visit", true, p)
	for n: String in ["Pip", "Bram", "Juniper", "Wren", "Otis"]: line.append([G.friends.npc(n), FOR[n][(came - 1) % (FOR[n] as Array).size()]])
	line.append([G.dog, PAWS[(came - 1) % PAWS.size()]])      # each of the animals gets something; one of them is talked about
	if G.cat.met: line.append([G.cat, Friends._cap(WHISKERS[(came - 1) % WHISKERS.size()].replace("{cat}", G.cat.title if G.cat.title != "" else "the cat"))])
	if G.uni.met: line.append([G.uni, Friends._cap(MANE[(came - 1) % MANE.size()].replace("{uni}", G.uni.called()))])
	var pets := line.filter(func(q: Array) -> bool: return q.size() > 1 and not q[0] is Npc); for i in pets.size(): if i != (came - 1) % pets.size(): pets[i][1] = ""
	G.ui.banner("He came himself", "Four reindeer, one sack, and something for everybody.", 5.0); G.days.note("Santa landed on the green, with four reindeer and something for everybody."); G.main.save_game()

## Where everybody stands while he is here.
func leads(n: Npc) -> bool: return act in ["in", "here", "up", "bye"] and not n.in_fight and n.mode != "sled" and n.rascal <= 0.0
func guide(n: Npc, dt: float) -> void:
	if aboard.has(n): return
	if n.mode == "angel": n.get_up()
	elif n.mode == "sit": n.mode = "free"; n.position += G.flat(n.position).normalized() * 0.15
	n.seat = -1; n.charge = -1.0; n.act = "stroll"; n.act_t = 0.5; var q: Vector2 = PLACE[n.kname]; var at := G.santa.position if act == "here" and not aboard.has(G.santa) else z.position
	if n._go(Vector3(q.x, 0, q.y), 0.45, G.flat(n.position - Vector3(q.x, 0, q.y)).length() > 5.0): n.face = G.yaw_of(at - n.position)
	n.look_at_p = at + Vector3.UP * 1.2; if act != "here" and randf() < dt * 0.22 and n.position.distance_to(at) < 45.0: n.wave = 1.6
	if act == "in" and z.s > 120.0 and randf() < dt * 0.10: n.cheer = 1.6
func _stands(_dt: float) -> void:
	var s := G.santa; if aboard.has(s) or s.mode != "free": return
	var p := G.nearest(s.position); var at: Vector3 = _said.get("to", p.position) if t > 0.3 else p.position; s.wish = Vector3.ZERO; s.face = G.yaw_of(at - s.position); s.look_at_p = at + Vector3.UP
	if G.flat(s.position - SPOT).length() > 1.2: s.position = G.world.at(SPOT.x, SPOT.z)
func _shout(s: String, secs := 2.6) -> void: G.ui.say(G.santa, s, secs); _quiet = secs

# ---------------------------------------------------------------- something for everybody
func _hand_out() -> void:
	if line.is_empty() and t < 0.0 and G.santa.mode == "free" and not _said.has("who") and seats.all(func(k: Variant) -> bool: return k == null): _said.who = true; _shout("That's everybody! Now, the chimneys. Who's coming?", 4.0)
	if t > 0.0 or line.is_empty() or G.santa.mode != "free" or G.santa.stun > 0.0: return
	if line[0].size() > 1 and line[0][0] is Npc and (line[0][0] == G.friends.who or aboard.has(line[0][0]) or G.flat(line[0][0].position - SPOT).length() > 6.0): # in the middle of something? Somebody else first
		if line.any(func(q: Array) -> bool: return q.size() > 1 and not (q[0] is Npc and G.flat(q[0].position - SPOT).length() > 6.0) and q[0] != G.friends.who and not aboard.has(q[0])): line.append(line.pop_front())
		elif G.friends.who == null: t = 0.5; return
		else: t = 0.5; return
	var q: Array = line.pop_front(); t = 2.8
	if q.size() == 1: _shout("Now then! Who's been outside all day? All of you? Splendid." if came == 1 else "There you all are. I brought the big sack.", 3.4); G.sfx.play("hoho", G.santa.position, -2.0); t = 3.0; return
	_throw(q[0], q[1], G.santa.hand() + Vector3.UP * 0.2); _said.to = (q[0] as Node3D).position; G.santa.act_out("throw"); if line.is_empty(): t = 3.4; _said.all = true
func _throw(k: Node3D, words: String, a: Vector3) -> void:
	var b := G.world.at(k.position.x, k.position.z) if not k is Kid else G.world.at(k.position.x, k.position.z) + G.fwd((k as Kid).yaw) * 0.55; if a.distance_to(b) > 22.0: if words != "": G.ui.toast(words, 4.0); return      # it will find its way
	flights.append({"n": _parcel(1.0 if k is Kid else 0.8), "a": a, "b": b, "u": 0.0, "d": 0.85 + a.distance_to(b) * 0.03, "up": 1.3 + a.distance_to(b) * 0.12, "how": "to", "k": k, "say": words}); G.sfx.play("throw", a, -6.0, 0.9)
func _parcel(size := 1.0) -> Node3D: var m: Node3D = MK.soon(G.santa._gift); m.scale = Vector3.ONE * size; m.rotation.y = randf() * TAU; add_child(m); return m
func _chute(size := 1.0) -> Node3D: # the same, under something to slow it down
	var n := Node3D.new(); add_child(n); var g: Node3D = MK.soon(G.santa._gift); n.add_child(g); n.scale = Vector3.ONE * size; var c: Node3D = MK.soon(_silk.bind(randi())); n.add_child(c); n.set_meta("silk", c); return n
static func _silk(k: int) -> MeshInstance3D:
	var c := MK.new().of(MK.CLOTH); var col: Array = [[Color("cf3a36"), Color("fff6e6")], [Color("3f7f5c"), Color("fff6e6")], [Color("ffd36b"), Color("fff6e6")]][k % 3]
	for i in 8: var a := i * TAU / 8.0; for j in 3: var r: float = [0.16, 0.38, 0.55][j]; c.ball(Vector3(cos(a) * r, [1.62, 1.54, 1.36][j], sin(a) * r), Vector3(0.17, 0.05, 0.17), col[i % 2], 8)
	for i in 4: var a := TAU * i / 4.0 + 0.4; c.cyl(Vector3(cos(a) * 0.12, 0.30, sin(a) * 0.12), Vector3(cos(a) * 0.58, 1.34, sin(a) * 0.58), 0.012, 0.012, Color("fff3df"), 4)
	return c.cubes(0.04, G.lined(1.0), true, true)

## Everything that is in the air.
func _fly(dt: float) -> void:
	for i in range(flights.size() - 1, -1, -1):
		var f: Dictionary = flights[i]; f.u = minf(1.0, f.u + dt / f.d); var u: float = f.u; var n: Node3D = f.n; var a: Vector3 = f.a; var b: Vector3 = f.b
		if f.how == "to": n.position = a.lerp(b, u) + Vector3.UP * sin(u * PI) * f.up; n.rotation.y += dt * 4.0
		else: # it falls, opens, and swings down
			var k := 1.0 - pow(1.0 - u, 1.7); n.position = Vector3(lerpf(a.x, b.x, k), a.y + (b.y - a.y) * (u * u * 0.35 + u * 0.65), lerpf(a.z, b.z, k)); n.rotation = Vector3(sin(f.u * f.d * 2.6) * 0.18, n.rotation.y + dt * 0.6, cos(f.u * f.d * 2.1) * 0.18) * minf(1.0, (1.0 - u) * 5.0)
			var c: Node3D = n.get_meta("silk"); c.scale = Vector3.ONE * clampf((u * f.d - 0.10) / 0.25, 0.02, 1.0) * (1.0 if f.how != "in" or u < 0.86 else maxf(0.05, (1.0 - u) / 0.14))
		if u >= 1.0: flights.remove_at(i); _landed(f)
func _landed(f: Dictionary) -> void:
	var at: Vector3 = f.b; var n: Node3D = f.n
	match f.how:
		"to":
			var k: Node3D = f.k; G.fx.sparkle(at + Vector3.UP * 0.4, 16); G.sfx.play("pickup", at, -3.0); boxes.append(n)
			if k is Npc: k.cheer = 1.8; G.ui.say(k, f.say, maxf(3.0, Friends.stay(f.say))); Said.keep(k.kname, f.say); G.sfx.play("yay" if k.kname == "Pip" else "hum", k.position, -5.0, k.look.pitch)
			else:
				G.fx.hearts(k.position + Vector3.UP * 0.8, 3); if f.say != "": G.ui.toast(f.say, 4.5)
				if k == G.dog: G.dog.happy = 5.0; G.dog._woof()
		"in":
			n.queue_free(); for i in 16: G.fx.emit(Fx.SPARK, at + Fx.rnd(0.15), Vector3(randf_range(-0.7, 0.7), randf_range(1.6, 3.4), randf_range(-0.7, 0.7)), randf_range(0.9, 1.7), randf_range(0.10, 0.20), 2.0, 0.7, 0.0, Color("ffe08a"))
			G.fx.emit(Fx.SMOKE, at, Vector3(0, 1.6, 0), 2.5, 0.5, -0.02, 0.4, 1.4, Color(1.0, 0.93, 0.78, 0.6)); G.sfx.play("clink", at, -2.0, 0.8); G.sfx.play("shimmer", at, -7.0, 1.1)
		"door": boxes.append(n); (n.get_meta("silk") as Node3D).queue_free(); n.rotation = Vector3(0, n.rotation.y, 0); G.fx.burst(at + Vector3.UP * 0.1, Vector3.UP, 1.0); G.sfx.play("hit1", at, -5.0, 0.8)
		"bit": (n.get_meta("silk") as Node3D).queue_free(); n.rotation = Vector3(0, n.rotation.y, 0); bits.append(n); G.fx.kick(at + Vector3.UP * 0.1, Vector3.UP, 3)
		_: G.fx.sparkle(at + Vector3.UP * 0.2, 12); n.queue_free()

## Your own parcel: something new if there is anything left that you do not have.
func pick() -> Array:
	var g := G.goods; for q: Array in Goods.SANTA: if not g.own.has(q[0]): return q
	var o := Goods.LIST.filter(func(q: Array) -> bool: return Goods.keeps(q) and not g.own.has(q[0]) and q[3] <= 30); return [] if o.is_empty() else o.pick_random()
func open(p: Player) -> void:
	var k := str(p.peg); if got.has(k) and not owe.has(k): return
	got[k] = true; owe.erase(k); var g := G.goods; var q := pick(); p.cheer = 2.0; G.fx.sparkle(p.chest(), 30); G.sfx.ui("win", -6.0, 1.05); G.pad.buzz(0.3, 0.2, 0.2, p)
	if q.is_empty(): g.posies += 1; g.earn(15); G.ui.banner("Fifteen pine cones and a flower", "\"You have one of everything,\" says the note. \"The flower is for giving away.\"", 6.0); G.main.save_game(); return
	g.own[q[0]] = true; G.days.fact("present", q[2], p); G.ui.banner(q[2], q[6], 6.0); if q[4] != "book": g.put_on(q, p, true)
	G.main.save_game()

# ---------------------------------------------------------------- what can be done here
func offer(p: Player) -> Array:
	var at := p.position
	if act == "":
		if can_ask() and G.flat(at - box()).length() < 1.35 and G.flat(at - box()).length() < G.flat(at - G.days.door()).length(): return ["interact", "Read the letter" if letter() else "Write to Santa", write.bind(p)]
		return []
	if act != "here": return []
	var s := G.santa; var near := G.flat(at - s.position).length()
	if near < 2.3 and s.mode == "free" and not got.has(str(p.peg)) and not (line.size() > 0 and line[0].size() == 1): return ["interact", "Open your present", open.bind(p)]
	var d := z.near(p); if d: return ["interact", "Pet %s" % d.kname, _pet.bind(d, p)]
	if G.flat(at - z.seat(Vector3(0, 0, 0.45))).length() < 2.1 and seats.has(null): return ["interact", "Climb in", board.bind(p)]
	if near < 2.0 and s.mode == "free" and line.is_empty() and t < (0.0 if _said.has("rode") else -45.0): return ["interact", "Wave Santa off", ask_bye.bind(p)]
	return []
func ride_offer(p: Player) -> Array:
	if not aboard.has(p): return []
	if act == "here": return ["interact", "Off we go!", go.bind(p), "jump", "Climb out", Callable()]
	if act != "up": return []
	var h := next_house(); if h < 0 or gave.has([p.peg, h]): return []
	return ["interact", "Now!" if h >= 0 and absf(off[h] - AHEAD - z.s) <= REACH[G.cfg.difficulty] else "Drop a parcel", drop.bind(p)]
## The throwing hand works as well.
func hands(p: Player) -> void:
	if act == "here" and aboard.get(p, {"u": 0.0}).u >= 1.0 and p.tap("jump"): climb_out(p)
	elif act == "up" and (p.hit("throw") or p.hit("jump")): drop(p)
func _pet(d: Sleigh.Deer, p: Player) -> void:
	d.pet = 2.8; p.pack_t = -1.0; G.sfx.play("snort", d.position, -6.0, 1.2); G.fx.hearts(d.position + Vector3.UP * 1.3, 4); var i := z.deer.find(d); if not _said.has(i): _said[i] = true; G.ui.toast("%s. %s" % Sleigh.TEAM[i], 4.0)

func board(p: Player) -> void:
	var i := seats.find(null); if i < 0 or act != "here" or p.mode != "free": return
	_sit(p, i); p.look_in(z.yaw, -0.16, 1.2, 4.0); if not _said.has("sit"): _said.sit = true; _shout("Room for four! Say when." if G.players.size() < 2 else "Room for all of you! Say when.")
func _sit(k: Kid, i: int) -> void:
	seats[i] = k; aboard[k] = {"at": Sleigh.SEATS[i], "u": 0.0, "from": k.position}; k.mode = "sleigh"; k.vel = Vector3.ZERO; k.charge = -1.0; k.pack_t = -1.0; k.crouch = false; k.mug = 0.0; k.wave = 0.0; k.skating = false; G.sfx.play("scoop", k.position, -6.0, 1.2)
func climb_out(k: Kid) -> void: var i := seats.find(k); if i >= 0: seats[i] = null; _step_out(k, z.seat(Vector3(0, 0, 0.3)) + Vector3(-0.9 + 0.75 * i, 0, 1.55))
func _step_out(k: Kid, to: Vector3) -> void: aboard.erase(k); var q := G.world.push_out(to, 0.3); _out.append({"k": k, "a": k.position, "b": G.world.at(q.x, q.z), "u": 0.0})
func _climb(dt: float) -> void:
	for i in range(_out.size() - 1, -1, -1):
		var o: Dictionary = _out[i]; var k: Kid = o.k if is_instance_valid(o.k) else null; if k == null: _out.remove_at(i); continue
		o.u = minf(1.0, o.u + dt / 0.5); k.position = (o.a as Vector3).lerp(o.b, o.u) + Vector3.UP * sin(o.u * PI) * 0.45; k.tip = 0.0
		if o.u >= 1.0: _out.remove_at(i); k.mode = "free"; k.vel = Vector3.ZERO; k.vy = 0.0; k.grounded = true; G.fx.kick(k.position + Vector3.UP * 0.1, Vector3.UP, 3)
func _carry(dt: float) -> void:
	for k: Variant in aboard.keys():
		if not is_instance_valid(k): aboard.erase(k); continue
		var a: Dictionary = aboard[k]; a.u = minf(1.0, a.u + dt / 0.5); var at: Vector3 = z.seat(a.at) + Vector3.DOWN * 0.40 * k.size; k.position = at if a.u >= 1.0 else (a.from as Vector3).lerp(at, a.u) + Vector3.UP * sin(a.u * PI) * 0.5
		k.yaw = G.damp_ang(k.yaw, z.yaw, 12.0, dt) if a.u < 1.0 else z.yaw; k.vel = z.vel; k.tip = z.bank * 0.8; k.vy = 0.0
		if k is Player and z.path: _eye(k, dt)
		elif k is Npc: k.look_at_p = Vector3.INF; if z.flying and randf() < dt * 0.16: k.cheer = 1.4
	if G.dog.mode == "sleigh" and z.flying and randf() < dt * 0.06: G.dog._woof()

## Down to the roofs first. Then up at the sky; and once he says so, back over your shoulder to where the lights are.
func _eye(p: Player, dt: float) -> void:
	var y := z.yaw; var pitch := -0.15 if not z.flying else -0.20
	if act == "up" and not off.is_empty():
		var past := z.s - off[-1]; if past < 4.0 and z.flying: pitch = -0.52
		elif past > 105.0 and past < 215.0: var d := Vector3(9, 0, 12) - z.position; y = G.yaw_of(d); pitch = -0.30
	p.settle(y, pitch, dt)

# ---------------------------------------------------------------- up, and round
func go(p: Player) -> void:
	if act != "here" or G.santa.mode != "free" and not aboard.has(G.santa): return
	var out := G.players.filter(func(q: Player) -> bool: return not aboard.has(q) and q.dev != Player.LOST)
	if not out.is_empty() and not _said.has("wait"): _said.wait = true; G.ui.toast("There's room for %s, too. Once more, and you're off." % " and ".join(out.map(func(q: Player) -> String: return q.kname)), 4.0); return
	for n: String in ["Pip", "Wren", "Otis"]: # an empty seat does not stay empty for long
		var k := G.friends.npc(n); var i := seats.find(null); if i >= 0 and leads(k) and k != G.friends.who and k.mode == "free" and G.flat(k.position - z.position).length() < 9.0: _sit(k, i); if n == "Pip": k.say("ME TOO! ME TOO!", 2.0)
	if G.dog.mode == "follow" and G.dog.pet <= 0.0 and G.flat(G.dog.position - z.position).length() < 12.0: G.dog.mode = "sleigh"; G.dog._woof()
	var s := G.santa; aboard[s] = {"at": Sleigh.DRIVER, "u": 0.0, "from": s.position}; s.mode = "sleigh"; _solid(false); act = "up"; z.follow(Sleigh.way(RISE + ROUND + LAND), 6.5); gave = {}; went = HOUSES.map(func(_q: Array) -> String: return "")
	_flown = seats.filter(func(k: Variant) -> bool: return k is Npc); off.clear(); for q: Array in HOUSES: var c := chimney(q[0]); off.append(z.path.get_closest_offset(Vector3(c.x, 9.3, c.z)))
	_shout("Hold on to your hats!" if p else "Up we go!"); G.sfx.play("hoho", z.position, -2.0); _said.erase("top"); _said.erase("wait"); for n: Npc in G.main.npcs: if not aboard.has(n) and leads(n): n.wave = 2.4
	if _ring == null: _shine = StandardMaterial3D.new(); _shine.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; _shine.disable_fog = true; _ring = MK.new().torus(Vector3.ZERO, 0.95, 0.05, Color.WHITE, 36, 5).cubes(0.07, _shine, false); _ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(_ring)
	_ring.visible = false
static func chimney(i: int) -> Vector3: return G.world.chimneys[i] + Vector3(0, -0.45, 0)
static func doorstep(i: int) -> Vector3: # of the four houses round the green, and of the shops
	if i > 3: var c := chimney(i); for s: Array in Lane.SHOPS: if not Lane.cart(s) and Vector2(c.x, c.z).distance_to(s[1]) < 3.0: var f := Lane.front(s); return G.world.at(f.x + 0.5, f.z)
	var h: Transform3D = G.world._xf([-16.5, 1.0, 16.5, -16.5][i], [9.5, 19.0, 13.5, -14.5][i], [-2.1, 3.05, 2.35, -0.85][i]); var p := h * Vector3(0.75, 0, 4.0); return G.world.at(p.x, p.z)
## The next one that is still to come; -1 after the last.
func next_house() -> int:
	for h in off.size(): if z.s <= off[h] - AHEAD + REACH[G.cfg.difficulty]: return h
	return -1
func _tour(dt: float) -> void:
	var h := next_house(); var l := z.path.get_baked_length(); var last := off[-1]; var at := off[h] if h >= 0 else INF
	z.top = (5.2 if at - z.s < 14.0 or h != 0 and z.s < off[(h if h > 0 else off.size()) - 1] + 1.0 else 8.6) if z.s < last + 2.0 else (13.5 if l - z.s > 50.0 else 7.0)
	z.step(dt); _carry(dt); _aside(); for p in G.players: _cool[p] = maxf(0.0, _cool.get(p, 0.0) - dt)
	for i in HOUSES.size():
		if i == h and z.s > off[i] - 19.0 and not _said.has("h%d" % i) and (i == 0 or _quiet < 1.1): _said["h%d" % i] = true; _shout(HOUSES[i][1], 3.0)
		if went[i] == "" and z.s > off[i] - AHEAD + REACH[G.cfg.difficulty] + 0.2: went[i] = "santa"; _let_go(z.seat(Sleigh.DRIVER) + Vector3.UP * 0.9, i, true); _shout(MINE.pick_random(), 1.8); G.santa.act_out("throw")
	var good: bool = h >= 0 and absf(at - AHEAD - z.s) <= REACH[G.cfg.difficulty]; _ring.visible = h >= 0 and at - z.s < 34.0
	if _ring.visible:
		var beat := 1.0 + 0.06 * sin(z.s * 3.0); _ring.position = chimney(HOUSES[h][0]) + Vector3.UP * 0.55; _ring.scale = Vector3.ONE * G.damp(_ring.scale.x, (1.35 if good else 0.85) * beat, 12.0, dt); _shine.albedo_color = Color(1.6, 1.15, 0.35) if good else Color(0.75, 0.85, 1.0)
		if randf() < dt * 22.0: var up := chimney(HOUSES[h][0]); G.fx.emit(Fx.SPARK, up + Fx.rnd(0.35), Vector3(0, randf_range(1.2, 2.6), 0), randf_range(1.2, 2.2), randf_range(0.10, 0.18), 0.0, 0.2, 0.0, Color("ffe6a8"))      # there, that one
	if good and not _said.has("g%d" % h): _said["g%d" % h] = true; G.sfx.ui("point", -14.0, 1.35)
	if z.s > last + 26.0 and not _said.has("top"): _said.top = true; _shout("That's the lot. Now for the bit I do it for.", 4.0)
	if z.s > last + 150.0 and not _said.has("view"): _said.view = true; _shout("There it is, all of it. Every window.", 4.0)
	if z.done(): _back()
	if act == "here": for i in HOUSES.size(): for k: String in ["h%d" % i, "g%d" % i]: _said.erase(k)
## Let one go. There is no wrong moment, only a chimney and a doorstep.
func drop(p: Player) -> void:
	if act != "up" or _cool.get(p, 0.0) > 0.0: return
	var h := next_house(); if h < 0: return
	_cool[p] = 0.45; var a := z.seat((aboard[p].at as Vector3) + Vector3(0.55 * signf(aboard[p].at.x), 0.35, 0)); p.act_out("throw"); G.sfx.play("throw", a, -4.0, 1.0); G.pad.buzz(0.25, 0.1, 0.08, p)
	var d: float = off[h] - AHEAD - z.s
	if d > 15.0: # nobody lives here. Nobody with a door, anyway
		var q := a + z.vel * 0.9; flights.append({"n": _chute(0.8), "a": a, "b": G.world.at(q.x, q.z), "u": 0.0, "d": 3.6, "how": "wild"}); if _quiet < 0.6: _shout(["That one's for the hares.", "The owl will be pleased.", "Somebody down there has just looked up."].pick_random(), 2.0)
		return
	if gave.has([p.peg, h]): return
	var hit: bool = absf(d) <= REACH[G.cfg.difficulty]; gave[[p.peg, h]] = hit; went[h] = "in" if hit or went[h] == "in" else "door"; _let_go(a, h, hit)
	if absf(d) < 1.0: p.cheer = 1.4; _shout("Straight down the middle! Ho ho!", 2.0); G.sfx.ui("gold", -4.0)
	else: _shout((HIT if hit else PORCH).pick_random(), 2.0)
func _let_go(a: Vector3, h: int, hit: bool) -> void:
	var i: int = HOUSES[h][0]; flights.append({"n": _chute(), "a": a, "b": chimney(i) if hit else doorstep(i), "u": 0.0, "d": 1.45 if hit else 3.2, "how": "in" if hit else "door"})
## Somebody down there wants a snowball fight, now. He sees to the rest of the chimneys later.
func land_now() -> void:
	if act == "here": for p in G.players: climb_out(p)
	if act == "up": z.place(G.world.at(3.0, -4.9), PI / 2); for i in went.size(): if went[i] == "": went[i] = "santa"
	if act == "up": _back()
	for o: Dictionary in _out: if is_instance_valid(o.k): o.k.position = o.b; o.k.mode = "free"; o.k.tip = 0.0; o.k.vel = Vector3.ZERO; o.k.reset_physics_interpolation()
	_out = []
func _back() -> void:
	z.rest(); act = "here"; t = 1.4; _solid(true); _step_out(G.santa, SPOT); _ring.visible = false; rides += 1; if G.dog.mode == "sleigh": G.dog.mode = "follow"; G.dog.position = G.world.at(4.6, -3.4); G.dog.happy = 5.0
	var riders := []; for k: Variant in seats.duplicate():
		if k is Player: riders.append(k)
		if k != null: climb_out(k)
	var down := went.count("in"); var door := went.count("door"); var his := went.count("santa"); if G.players.any(func(p: Player) -> bool: return gave.has([p.peg, 2])): hearth = true
	for p: Player in riders:
		var n := 0; for k: Array in gave: if k[0] == p.peg: n += 1
		G.days.fact("sleigh", maxi(n, int(G.days.mine(p).get("sleigh", 0))), p); G.days.fact("flew", aboard_names, p); G.turn(p, func() -> void: G.goods.pay("sleigh", n))
	var o := []; if down > 0: o.append("%s down the chimney" % Friends._count(down)); 
	if door > 0: o.append("%s on the doorstep" % Friends._count(door))
	if his > 0: o.append("%s from Santa himself" % Friends._count(his))
	G.ui.banner("Eight houses", Friends._cap(", ".join(o)) + ".\nEverybody has one.", 6.5); G.sfx.ui("win", -5.0); if not _said.has("rode"): _said.rode = true; G.days.note("Flew over the hollow in a sleigh, and helped with the chimneys. All eight.")
	_shout("Same again? Some of them wrote twice.", 4.0); G.main.save_game()
var aboard_names: Array:
	get: return G.main.npcs.filter(func(n: Npc) -> bool: return n in _flown).map(func(n: Npc) -> String: return n.kname)
var _flown: Array = []

# ---------------------------------------------------------------- goodbye
func ask_bye(p: Player) -> void:
	if not G.party.together(): bye(); return
	G.party.pages.open(p); G.main.state = "pause"; get_tree().paused = true; G.main._pointer(); G.party.pages.ask("%s would like to wave Santa off, until next time.", func() -> void: G.main.resume(); bye())
func bye() -> void:
	if act != "here": return
	for i in 4: if seats[i]: climb_out(seats[i])
	for q: Array in line: if q.size() > 1: _throw(q[0], q[1], G.santa.hand() + Vector3.UP * 0.2)
	line = []; _put_by(); act = "bye"; t = 1.9; var s := G.santa; aboard[s] = {"at": Sleigh.DRIVER, "u": 0.0, "from": s.position}; s.mode = "sleigh"; _shout("Until next time! You know where your mailbox is.", 4.0)
	for n: Npc in G.main.npcs: if leads(n): n.wave = 3.0
## Whoever has not opened theirs finds it under the big pine.
func _put_by() -> void: for p in G.players: if not got.has(str(p.peg)): owe[str(p.peg)] = true
## There was a hole in the sack. There is every time.
func _sprinkle() -> void:
	var n := int(_said.get("n", 0)); if n >= 8 or z.s < 52.0 + n * 6.0: return
	_said.n = n + 1; var a := n * TAU / 8.0 + 0.5; var r := 6.0 + 4.0 * float(n % 3) / 2.0; var q := G.world.push_out(Vector3(1.0 + cos(a) * r, 0, 1.0 + sin(a) * r), 0.4); flights.append({"n": _chute(0.7), "a": Vector3(q.x - 3.0, 15.0 + n, q.z - 6.0), "b": G.world.at(q.x, q.z), "u": 0.0, "d": 6.0 + n * 0.4, "how": "bit"})
	if n == 0: G.ui.toast("Look up! There's a hole in the sack.", 4.0); G.sfx.ui("jingle", -10.0)
func _end() -> void:
	_clean(); var k := 0; for n: Npc in G.main.npcs: n.hello = maxf(n.hello, 6.0 + 9.0 * k); k += 1      # nobody talks over anybody
	G.santa._gone(90.0); G.ui.toast("Gone. ...No. There, by the moon. Gone.", 4.5); G.main.save_game()

func _pick_up() -> void:
	for i in range(bits.size() - 1, -1, -1):
		var m: Node3D = bits[i]; if randf() < 0.02: G.fx.emit(Fx.SPARK, m.position + Fx.rnd(0.2) + Vector3.UP * 0.3, Vector3(0, 0.3, 0), 1.0, 0.09, 0.0, 0.5, 0.0, Color("ffe08a"))
		for p in G.players: if p.mode in ["free", "roll", "ride"] and G.flat(p.position - m.position).length() < 1.0: G.goods.earn(2, m.position + Vector3.UP * 0.3); G.sfx.play("pickup", m.position, -5.0, 1.2); G.fx.sparkle(m.position + Vector3.UP * 0.3, 12); m.queue_free(); bits.remove_at(i); break
	for k: String in owe:
		if act != "": break
		if not _under.has(k): var q: Vector2 = TREE[int(k) % 4]; var m := _parcel(1.15); m.position = G.world.at(q.x, q.y); _under[k] = m
		if randf() < 0.03: G.fx.emit(Fx.SPARK, _under[k].position + Fx.rnd(0.3) + Vector3.UP * 0.4, Vector3(0, 0.3, 0), 1.0, 0.1, 0.0, 0.5, 0.0, Color("ffe08a"))
	for p in G.players:
		var k := str(p.peg); if owe.has(k) and _under.has(k) and p.mode == "free" and G.flat(p.position - _under[k].position).length() < 0.95: _under[k].queue_free(); _under.erase(k); G.turn(p, open.bind(p)); break

# ---------------------------------------------------------------- room to land
## Solid while it stands there.
func _solid(on: bool) -> void:
	for c: Dictionary in _cols: G.world.dyn.erase(c)
	_cols = []; if not on: return
	for i: float in [-0.7, 0.3, 1.2]: var q := z.seat(Vector3(0, 0, i)); _cols.append(G.world.dyn_circle(q.x, q.z, 0.66, 1.2, "sleigh", null))
	for d in z.deer: for i: float in [-0.25, 0.25]: var q := d.position + G.fwd(d.yaw) * i; _cols.append(G.world.dyn_circle(q.x, q.z, 0.26, 1.1, "sleigh", null))
## Nobody is ever run over. They are moved aside, politely.
func _aside() -> void:
	if z.flying and z.position.y - G.world.ground(z.position.x, z.position.z) > 2.5: return
	var o: Array[Vector3] = [z.seat(Vector3(0, 0, -0.6)), z.seat(Vector3(0, 0, 0.9))]; for d in z.deer: o.append(d.position + G.fwd(d.yaw) * 0.35)
	for k: Node3D in G.kids + [G.uni, G.dog, G.dragon] + G.herd.out:
		if aboard.has(k) or k == G.dog and G.dog.mode == "sleigh" or k is Kid and k.mode in ["sleigh", "ride", "glide", "lift", "queue"]: continue
		for q in o:
			var d := G.flat(k.position - q); if d.length() >= 1.0 or absf(k.position.y - q.y) > 1.8: continue
			k.position += (d.normalized() if d.length() > 0.01 else Vector3.BACK) * (1.0 - d.length()); if k is Kid and k.mode == "angel": k.get_up()
## Snowmen that stand where he lands take a step to the side. Some have been waiting for this all day.
func _clear_way() -> void:
	var way := [Vector2(20, -6.4), Vector2(12.5, -5.45), Vector2(8.3, -4.75), Vector2(3, -4.9), Vector2(-0.5, -5.1), Vector2(-3.4, -8.6)]; var spots := [Vector2(SPOT.x, SPOT.z)] + PLACE.values()
	for b: Builds.Wall in G.builds.walls: # a wall is only snow
		if not b.fort and b.visible: for i in way.size() - 1: if Geometry2D.get_closest_point_to_segment(Vector2(b.position.x, b.position.z), way[i], way[i + 1]).distance_to(Vector2(b.position.x, b.position.z)) < 2.2: b.hp = 1; b.hurt(); break
	for m: Dictionary in G.world.dyn:
		if m.kind != "snowman" or not m.ref is Builds.Pile: continue
		var q: Builds.Pile = m.ref; var c := Vector2(q.position.x, q.position.z); var to := c
		for k in 4:
			for i in way.size() - 1: var e := Geometry2D.get_closest_point_to_segment(to, way[i], way[i + 1]); if to.distance_to(e) < 1.95: to = e + ((to - e).normalized() if to.distance_to(e) > 0.05 else Vector2(0, 1)) * 2.0
			for e: Vector2 in spots: if to.distance_to(e) < 1.1: to = e + ((to - e).normalized() if to.distance_to(e) > 0.05 else Vector2(0, 1)) * 1.15
			q.col.x = 9999.0; var r := G.world.push_out(Vector3(to.x, 0, to.y), 0.6); to = Vector2(r.x, r.z)
		q.col.x = to.x; q.col.z = to.y; if to.distance_to(c) < 0.05: continue
		var b := G.world.at(to.x, to.y); q.bob = 1.2; G.fx.burst(q.position + Vector3.UP * 0.2, Vector3.UP, 1.2); q.create_tween().tween_property(q, "position", b, 0.7).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

# ---------------------------------------------------------------- the end of the day, and other interruptions
## Somebody stops playing, or goes to bed, or back to the title: down from the sleigh, with both feet on the snow.
func lose(p: Player) -> void:
	_out = _out.filter(func(o: Dictionary) -> bool: return o.k != p); _cool.erase(p); if p.mode != "sleigh": return
	var i := seats.find(p); if i >= 0: seats[i] = null
	aboard.erase(p); p.mode = "free"; p.vel = Vector3.ZERO; p.vy = 0.0; p.tip = 0.0; var q := G.world.push_out(Vector3(2.4 + 0.7 * p.seat, 0, -3.2), 0.3); p.position = G.world.at(q.x, q.z); p.grounded = true; p.reset_physics_interpolation()
## Everything he brought, except what is yours.
func _clean() -> void:
	for k: Variant in aboard: if is_instance_valid(k) and k is Npc: k.mode = "free"; k.vel = Vector3.ZERO; k.tip = 0.0; var q: Vector2 = PLACE[k.kname]; k.position = G.world.at(q.x, q.y); k.act_t = 0.0; k.reset_physics_interpolation()
	for o: Dictionary in _out: if is_instance_valid(o.k): o.k.mode = "free" if o.k != G.santa else "hide"; o.k.position = o.b; o.k.tip = 0.0
	_out = []; aboard = {}; seats = [null, null, null, null]; _solid(false); act = ""; line = []; off.clear(); went = []; gave = {}; G.santa.tip = 0.0; G.santa.mode = "hide"; G.santa.kname = "Somebody"
	for m: Node3D in boxes: m.queue_free()
	boxes = []; if G.dog.mode == "sleigh": G.dog.mode = "follow"; G.dog.position = G.world.at(4.6, -3.4)
	if z: z.queue_free(); z = null
	if _ring: _ring.visible = false
func leave() -> void:
	for p in G.players: lose(p)
	for f: Dictionary in flights: if f.how == "bit": crumbs += 2
	for f: Dictionary in flights: f.n.queue_free()
	flights = []; if act == "": return
	if came > 0 and was == G.days.n and act in ["here", "up", "bye"]: _put_by()
	else: asked = true      # he had not landed yet: another evening, then
	_clean(); G.santa._gone(60.0)
func morning() -> void:
	leave(); var n := crumbs + bits.size() * 2; crumbs = 0; for m: Node3D in bits: m.queue_free()
	bits = []; if n > 0: G.goods.cones += n; _tell.append("Biscuit brought in the parcels you had not found. %d pine cones, slightly wet." % n)
	if hearth: hearth = false; G.goods.cones += 10; _tell.append("There was a parcel in your fireplace. Ten pine cones, and a little soot."); G.days.note("There was a parcel in my fireplace. I know who dropped it.")
	if not owe.is_empty(): _tell.append("There's still a present under the big pine.")
func dump() -> Dictionary:
	var o := owe.duplicate(); if act in ["here", "up"]: for p in G.players: if not got.has(str(p.peg)): o[str(p.peg)] = true
	return {"came": came, "rides": rides, "asked": asked or act in ["bells", "in"], "read": read, "was": was, "owe": o, "hearth": hearth, "crumbs": crumbs + bits.size() * 2 + flights.filter(func(f: Dictionary) -> bool: return f.how == "bit").size() * 2}
func restore(d: Dictionary) -> void:
	leave(); for m: Node3D in bits: m.queue_free()
	bits = []; for k: String in _under: _under[k].queue_free()
	_under = {}; _tell = []; got = {}; came = int(d.get("came", 0)); rides = int(d.get("rides", 0)); asked = d.get("asked", false); read = d.get("read", false); was = int(d.get("was", 0)); owe = d.get("owe", {}).duplicate(); hearth = d.get("hearth", false); crumbs = int(d.get("crumbs", 0)); _late = 0.0; _wait = 25.0; _told = false
