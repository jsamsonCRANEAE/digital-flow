class_name Main
extends Node3D
## Opens the door, lets everyone out to play, and keeps track of the day.

const TASKS := [["cocoa", "Sip cocoa by the fire", 1], ["dog", "Pet Biscuit", 1], ["snowman", "Build a snowman", 1], ["trees", "Shake snow off pines with snowballs", 5], ["angel", "Make a snow angel", 1], ["sled", "Sled down Big Hill", 1], ["skate", "Skate a while on the pond", 1], ["fight", "Play a snowball fight", 1], ["mittens", "Find the lost mittens", 8]]
const MITTENS := [Vector2(-19.6, 13.8), Vector2(-44.5, 8.0), Vector2(8.3, -56.0), Vector2(51.5, 8.5), Vector2(-27.8, -36.0), Vector2(3.0, 41.0), Vector2(22.0, -24.0), Vector2(-20.5, -17.6)]
const FRIENDS := [
	["Juniper", "e2a13a", "4fa08b", 0, "a34a2f", 0, 1, "3f7f6b", 1.02, 1.06, ["Biscuit thinks every snowball is a ball. Don't tell him.", "Your nose is bright red. It suits you!", "I've saved you a seat by the fire.", "Listen... you can hear the snow land."]],
	["Bram", "3f7f6b", "f0b040", 2, "2c211d", 3, 0, "c8433f", 1.07, 0.84, ["Cocoa first. Then more cocoa.", "Bend your knees when you sled. Trust me.", "I built a snowman once. He was a good listener.", "Rosy cheeks club, right here."]],
	["Wren", "4a6fb5", "f2f2ef", 4, "d8a95a", 1, 4, "e58ca0", 0.95, 1.18, ["Ring the bell! I dare you!", "I'm the fastest packer in the hollow.", "Bet you can't hit the big pine from here.", "Catch one on your tongue. They're best at dusk."]],
	["Otis", "8a5aa8", "a873c4", 3, "1f1a1c", 0, 2, "6b4a3a", 1.04, 0.92, ["The pond hums a little when it's cold.", "Look up tonight. Trust me on this one.", "I lost a mitten. Then I lost seven more.", "There's a quiet bench up past the pines."]],
	["Pip", "e58ca0", "d9534a", 0, "6b3f2a", 2, 1, "ece2cf", 0.84, 1.34, ["I made an angel! And another! And ANOTHER!", "Can Biscuit wear a hat? He should.", "I'm not small. The snow is just tall.", "Watch this! ...okay, watch THIS!"]],
]
var state := "boot"; var npcs: Array[Npc] = []; var _saved_day := {}; var keepers := {}; var sled: Sled; var sleds: Array[Sled] = []; var acts: Array[String] = []; var done := {}; var stats := {"fights": 0, "wins": 0, "hits": 0}; var mitts: Array = []
var photo := false; var using_pad := false: set = _hands
var _focused := true; var _nudge := 0.0; var _nudged := 0; var bot := false; var drive := false; var bot_steer := 0.0; var _title_t := 0.0; var _ward := 0.0; var _ward_on := false; var finale := false; var _t := 0.0; var _guide := 0; var headless := false
var probe: Node

func _ready() -> void:
	var t0 := Time.get_ticks_msec(); headless = DisplayServer.get_name() == "headless"
	randomize(); G.main = self; process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF     # only what moves in simulation steps opts in: children, sled, snowballs
	_actions(); _load(); G.pad = Pad.new(); add_child(G.pad)
	var args := OS.get_cmdline_user_args()
	for a in args: if a.begins_with("--shot") or a.begins_with("--test"): bot = true; done = {}; G.cfg.fullscreen = false; G.cfg.time = 0; G.cfg.quality = 2; G.cfg.blur = 1; G.cfg.ink = 1; G.cfg.words = Words.ALL; G.cfg.fps = false; G.cfg.lens = true; G.cfg.difficulty = 1; G.cfg.aim_help = true; G.cfg.merge({"coat": 0, "scarf": 0, "hat": 0, "face": 0, "guests": [[3, 4, 1, 1], [1, 2, 4, 2], [5, 6, 3, 3]], "rivals": false, "stacked": false}, true)
	G.noise_tex = _noise(); Rays.put("g_noise", G.noise_tex); G.soft_mat = G.soft(0.55); G.snow_mat = G.lined(0.55)
	var mv := "res://baked/moves.json"; for a in args: if a.begins_with("--moves="): mv = a.substr(8)
	Moves.read(mv)
	G.fx = Fx.new(); add_child(G.fx)
	G.trails = Trails.new(); add_child(G.trails); G.trails.setup(2048 if G.cfg.quality == 0 else 4096)
	G.world = World.new(); add_child(G.world); G.world.setup()
	G.rays = Rays.new(); add_child(G.rays); G.rays.setup()
	G.balls = Balls.new(); add_child(G.balls); G.builds = Builds.new(); add_child(G.builds); G.builds.setup()
	G.fight = Fight.new(); add_child(G.fight)
	G.players = [Player.new()]; G.player = G.players[0]; G.player.kname = "You"; add_child(G.player); G.home(); dress_player(false); G.player.position = G.world.at(3.6, 4.4); G.player.yaw = 0.7; G.player.cam_yaw = 0.7
	G.kids = [G.player]
	for f: Array in FRIENDS:
		var n := Npc.new(); n.kname = f[0]; n.size = f[8]; add_child(n); n.lines = f[10]
		n.dress({"coat": Color(f[1]), "scarf": Color(f[2]), "skin": f[3], "hair": Color(f[4]), "hair_style": f[5], "hat": f[6], "hat_col": Color(f[7]), "mitt": Color(f[2]).darkened(0.12), "pants": Color("4b4a63"), "boots": Color("5d4236"), "pitch": f[9]})
		npcs.append(n); G.kids.append(n)
	for k in G.kids: k.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON
	_posts()
	G.dog = Dog.new(); G.dog.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(G.dog); G.dog.position = G.world.at(4.8, 3.0)
	G.cat = Cat.new(); G.cat.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(G.cat)
	G.uni = Unicorn.new(); add_child(G.uni); G.uni.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; G.santa = Santa.new(); add_child(G.santa); G.santa.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON
	add_sled(0)
	G.near = Near.new(); add_child(G.near); G.near.setup.call_deferred(); G.pace = Pace.new(); add_child(G.pace); G.words = Words.new(); add_child(G.words); G.mirror = Mirror.new(); add_child(G.mirror); G.mirror.setup(); G.party = Party.new(); add_child(G.party); G.goods = Goods.new(); G.goods.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(G.goods)
	for s: Array in Lane.SHOPS: var k := Keeper.new(); k.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(k); k.setup(s); keepers[s[0]] = k
	_mittens()
	G.sfx = Sfx.new(); add_child(G.sfx); G.sfx.setup()
	G.ui = UI.new(); add_child(G.ui); G.ui.setup(); G.split = Split.new(); add_child(G.split)
	G.ink = Ink.new(); add_child(G.ink); G.ink.setup()
	if not bot: G.builds.restore(_saved_men)
	G.friends = Friends.new(); add_child(G.friends)
	G.days = Days.new(); add_child(G.days); G.days.sow = 7 if bot else randi() | 1
	if not bot: G.days.restore(_saved_day); G.friends.restore(_saved_friends); G.cat.restore(_saved_cat); G.goods.restore(_saved_goods); G.uni.restore(_saved_uni); G.santa.restore(_saved_santa)
	G.goods.pockets(G.players[0]); G.goods.furnish(); G.goods.scatter()
	G.world.air = G.days.sky(); G.world.set_time(G.world.tod); G.ui.refresh_list()
	if G.days.n == 1: _paths()
	G.days.place(true); apply_cfg()
	if not bot and not Input.get_connected_joypads().filter(Pad.real).is_empty(): using_pad = true      # a controller is already on: light up the first button
	to_title()
	if bot: # tests and screenshots
		print("loaded in %d ms" % (Time.get_ticks_msec() - t0)); var harness: GDScript = load("res://tools/probe.gd")
		if harness == null or not harness.can_instantiate(): get_tree().quit(3); return
		probe = harness.new(); probe.args = args; add_child(probe)

func _noise() -> Texture2D:
	var chans: Array[Image] = []
	for i in 2:
		var n := FastNoiseLite.new(); n.seed = 3 + i * 8; n.frequency = 0.018 if i == 0 else 0.03; n.fractal_octaves = 4
		chans.append(n.get_seamless_image(256, 256))
	var im := Image.create(256, 256, true, Image.FORMAT_RGB8)
	for y in 256: for x in 256: im.set_pixel(x, y, Color(chans[0].get_pixel(x, y).r, chans[1].get_pixel(x, y).r, 0))
	im.generate_mipmaps(); return ImageTexture.create_from_image(im)

## Where everybody is when a day begins.
func _posts() -> void:
	for i in 5: var a := i * 1.25 + 2.2; npcs[i].position = G.world.at(cos(a) * 5.0, sin(a) * 5.0); npcs[i].hello = 6.0 + i * 3.0
	npcs[0].act = "fire"; npcs[0].goal = G.world.seats[0]; npcs[0].seat = 0; npcs[0].act_t = 60.0; npcs[1].act = "fire"; npcs[1].goal = G.world.seats[2]; npcs[1].seat = 2; npcs[1].act_t = 45.0
	npcs[2].act = "skate"; npcs[2].act_t = 40.0; npcs[4].act = "chat"; npcs[4].foe = npcs[3]; npcs[4].act_t = 14.0; npcs[3].act = "stroll"; npcs[3].goal = Vector3(-5, 0, 4.5); npcs[3].act_t = 18.0

func _paths() -> void: # the hollow has been lived in all morning
	await get_tree().create_timer(0.45).timeout
	for p: Array in [[[Vector2(3, 3), Vector2(9, 1), Vector2(19, 0)], 0.42, 0.5], [[Vector2(-3, 1), Vector2(-12, 2), Vector2(-20.5, 2)], 0.42, 0.5], [[Vector2(0.5, 3.5), Vector2(0.8, 9), Vector2(1.2, 14.4)], 0.38, 0.5], [[Vector2(-3, -2), Vector2(-5.6, -4)], 0.45, 0.55], [[Vector2(1, -4), Vector2(3, -11), Vector2(5, -16)], 0.4, 0.42], [[Vector2(-4, 2.5), Vector2(-11, 7)], 0.34, 0.42], [[Vector2(4, 3.5), Vector2(12, 9.6)], 0.34, 0.42], [[Vector2(-7, -8), Vector2(-13.5, -11.5)], 0.34, 0.4]]: G.trails.path(p[0], p[1], p[2])
	for i in 60: var a := i * TAU / 60.0; G.trails.dab(Vector3(cos(a) * 2.0, 0, sin(a) * 2.0), 0.75, 0.35)
	for c: Array in [[Vector2(-2, 7), 0.8], [Vector2(-3.8, 8.0), 1.4]]: G.trails.angel(Vector3(c[0].x, 0, c[0].y), c[1])

## The wardrobe is for whoever lives here; friends pick their clothes when they sit down to play.
func dress_player(soon := true) -> void:
	G.players[0].outfit = [G.cfg.coat, G.cfg.scarf, G.cfg.hat, G.cfg.face]; if G.party: G.party.fit()
	dress(G.players[0], soon)
func dress(p: Player, soon := true) -> void:
	var o := p.outfit; var c: Color = G.COATS[o[0]]; var s: Color = G.SCARVES[o[1]]; var f: Array = G.FACES[o[3]]
	p.dress({"coat": c, "scarf": s, "skin": f[0], "hair": Color(f[1]), "hair_style": f[2], "hat": o[2], "hat_col": s.darkened(0.05) if s.s > 0.25 else c.darkened(0.12), "mitt": s.darkened(0.06), "pants": Color("45507a"), "boots": Color("6b4a3a"), "pitch": 1.05}, soon)

## Everybody gets a sled, side by side at the top of Big Hill.
func add_sled(i: int) -> void:
	var s := Sled.new(); s.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; add_child(s); var x: float = [0.0, -1.7, 1.7, 3.4][i]; s.setup(G.world.at(World.HILL_TOP.x + x, World.HILL_TOP.y), i); sleds.append(s); if i == 0: sled = s
func drop_sled() -> void:
	while sleds.size() > G.players.size(): # the one that nobody is sitting on
		var s: Sled = sleds.pop_back(); if s.rider: s.dismount()
		s.queue_free()

func _mittens() -> void:
	for i in MITTENS.size():
		var m := MK.new(); var c: Color = [Color("ff7a6b"), Color("ffc861"), Color("7fd0a0"), Color("8fb4ff")][i % 4]
		m.of(MK.KNIT).ball(Vector3(0, 0.12, 0), Vector3(0.115, 0.145, 0.07), c, 14, 0.35).ball(Vector3(0.115, 0.08, 0), Vector3(0.045, 0.075, 0.045), c, 10, 0.35, 0, Vector3(0, 0, -0.5)).torus(Vector3(0, -0.02, 0), 0.075, 0.034, Color("fff3df"), 14, 7, 0.3)
		m.ball(Vector3(-0.02, 0.15, -0.066), Vector3(0.03, 0.03, 0.012), Color("fff3df"), 8, 0.4)
		var n := m.cubes(0.025, G.soft(0.8), false); n.position = G.world.at(MITTENS[i].x, MITTENS[i].y, 0.55); add_child(n); mitts.append(n)
		if int(done.get("mitt_mask", 0)) & (1 << i): n.visible = false

# ---------------------------------------------------------------- the list
func count(id: String) -> int: return int(done.get(id, 0))
func is_done(id: String) -> bool:
	for t: Array in TASKS: if t[0] == id: return count(id) >= t[2]
	return false
func task(id: String, n := 1) -> void:
	if state == "title": return
	G.friends.happened(id); G.goods.pay(id, n)
	var ticked := G.days.mark(id, n)      # today's short list, from the second day on
	if is_done(id) or not TASKS.any(func(t: Array) -> bool: return t[0] == id):
		if ticked: save_game()
		return
	done[id] = count(id) + n
	if is_done(id) and not ticked:
		if G.days.n == 1: G.goods.pay("line")
		for t: Array in TASKS: if t[0] == id: G.ui.toast(("Done!  " if G.days.n == 1 else "From your very first list:  ") + t[1], 3.0)
		G.sfx.ui("done", -1.0); G.fx.sparkle(G.player.position + Vector3.UP * 1.6, 22)
	elif id == "mittens" or id == "trees" and G.days.n == 1: G.sfx.ui("point", -8.0, 0.9 + count(id) * 0.04)
	G.ui.refresh_list(); save_game()
	if not finale and TASKS.all(func(t: Array) -> bool: return is_done(t[0])): _finale()

func _finale() -> void:
	finale = true; G.world.hurry = 0.64; save_game()      # night falls, and stays until you go to bed
	await get_tree().create_timer(3.5, false).timeout
	G.ui.banner("A perfect snow day", "Everything on the list. Come sit by the fire and look up.", 9.0); G.sfx.ui("win")
	for i in 5: npcs[i].mode = "free"; npcs[i].act = "stroll"; npcs[i].goal = Vector3(cos(i * 1.25) * 4.4, 0, sin(i * 1.25) * 4.4); npcs[i].act_t = 40.0
	await get_tree().create_timer(6.0, false).timeout
	G.world.release_lanterns()
	for n in npcs: n.cheer = 3.0
	var tw := create_tween(); tw.tween_property(G.world, "finale", 1.0, 8.0)

func on_hit(a: Kid, b: Kid, ball: Balls.Ball = null) -> void:
	if a is Player: G.pad.buzz(0.5, 0.25, 0.12, a); stats.hits += 1; G.days.about("by", b.kname); if G.days.log.get("by", {}).get(b.kname, 0) == 1: task("bonk")
	if a is Player and b is Npc: b.prey = a      # they know very well who that was
	if a is Player: if G.fight.state == "off" or not a.in_fight: G.ui.hitmark(a)
	if G.fight.state == "off": # a bonk is everybody's joke
		for n in npcs: if n != b and n.mode in ["free", "sit"] and n.position.distance_to(b.position) < 8.0 and randf() < 0.7: n.giggle = randf_range(1.2, 2.2); n.look_at_p = b.chest()
	G.fight.on_hit(a, b, ball)
func ring_bell() -> void:
	G.world.bell_swing = 0.7; G.pad.buzz(0.4, 0.0, 0.35); G.sfx.play("bell", G.world.bell.position, 2.0)

# ---------------------------------------------------------------- flow
func to_title() -> void:
	if state != "boot": G.fight.leave(); save_game()
	for p in G.players: _drop(p)
	G.party.host_first(); state = "title"; get_tree().paused = false; _pointer(); G.ui.show_title()
func _drop(p: Player) -> void:
	if p.mode == "sled": p.sled.dismount()
	if p.mode == "ride": G.uni.dismount()
	if p.mode == "roll": G.builds.set_down(p)
func start_play() -> void:
	state = "play"; G.ui.close(); _grab(); _ward_on = false
	if G.days.n > 1: G.ui.toast(G.days.title(), 4.0)
	if not G.cfg.has("met"): G.cfg.met = true; _guide = 1; save_cfg()
	_t = 0.0
## Good night. The snow covers every footprint, and the morning is a new one.
func sleep(stop := false) -> void:
	if state == "sleep": return
	state = "sleep"; get_tree().paused = false; G.fight.leave(); G.ui.close(); G.pad.hush(); await G.ui.dim(1.0, 1.0)
	G.days.turn(); _morning(); save_game(); G.ui.night_text(G.days.n, G.days.sky().name); await get_tree().create_timer(2.4).timeout
	if stop: quit(); return
	await G.ui.dim(0.0, 1.4); state = "play"; _grab(); _t = 0.0
	var waiting := "  The flag on your mailbox is up." if G.days.gift not in ["lanterns", "stars"] else ""
	G.ui.banner("Good morning", "%s.%s%s" % [G.days.sky().name, waiting, "\nAny three things on the list make a good day." if G.days.n <= 3 else ""], 6.5)
func _morning() -> void:
	var p := G.player; var w := G.world
	for q in G.players: _drop(q)
	G.balls.clear(); G.builds.night(); G.trails.fresh(); w.night_over(); w.air = G.days.sky(); w.set_time(Days.MORNING if G.cfg.time == 0 else [0.0, 0.19, 0.37, 0.64][G.cfg.time])
	for s in sleds: s.position = s.home; s.yaw = PI; s.vel = 0.0; s.idle = 0.0
	for k in G.kids: if k.mode == "angel": k.get_up()
	for k in G.kids: k.mode = "free"; k.vel = Vector3.ZERO; k.vy = 0.0; k.charge = -1.0; k.pack_t = -1.0; k.stun = 0.0; k.plop = 0.0; k.mug = 0.0; k.warm = 0.0; k.zest = 0.0; k.spring = 0.0; k.steam = 0.0; k.petals = 0.0; k.ammo = 3; k.crouch = false; k.cheer = 0.0; k.giggle = 0.0
	for x in npcs: x.rascal = 0.0; x.burst = 0; x.stuck = 0.0; x.seat = -1; x.foe = null; x._hailed = false
	_posts(); p.position = G.days.step_out(); G.friends.near.clear(); G.friends.stop()
	for x in npcs: if G.friends.plan(x) and x.act == "post" and x.seat < 0: x.position = w.at(x.goal.x, x.goal.z)
	for i in G.players.size(): # out of the door one after the other
		var q := G.players[i]; q.yaw = G.days.out_yaw(); q.cam_yaw = q.yaw; q.cam_pitch = -0.12; q._focus = Vector3.ZERO; q.skated = 0.0; q.wave = 0.0
		if i > 0: var o := p.position + Basis(Vector3.UP, p.yaw) * Vector3([0.0, 1.0, -1.0, 0.4][i], 0, [0.0, 0.5, 0.6, 1.3][i]); o = w.push_out(o, 0.27); q.position = w.at(o.x, o.z)
	var by := G.days.home * Vector3(-1.5, 0, 7.6); G.dog.position = w.at(by.x, by.z); G.dog.mode = "follow"; G.dog.pet = 0.0; G.dog.vel = Vector3.ZERO; G.cat.morning(); G.uni.morning(); G.santa.morning()
	for k in G.kids: k.reset_physics_interpolation()
	for s in sleds: s.reset_physics_interpolation()
	G.days.place(); G.goods.morning(); G.ui.refresh_list(); for q in G.players: q.after(0.016)
func ask_fight() -> void: G.party.pages.open(G.player); state = "pause"; get_tree().paused = true; _pointer(); G.ui.show_fight(resume)
func start_fight() -> void: start_play(); _guide = 0; get_tree().paused = false; G.fight.begin()
func pause() -> void:
	if state != "play": return
	state = "pause"; get_tree().paused = true; G.pad.hush(); _pointer(); G.ui.show_pause()
func resume() -> void: state = "play"; get_tree().paused = false; G.ui.close(); _grab()
## Controller or mouse in hand? The pointer hides while a controller works the menus.
func _hands(pad: bool) -> void:
	if pad != using_pad: using_pad = pad; _nudge = 0.0; _pointer()
func _pointer() -> void: if state in ["title", "pause"] and not bot: Input.mouse_mode = Input.MOUSE_MODE_HIDDEN if using_pad else Input.MOUSE_MODE_VISIBLE
func quit() -> void: save_game(); save_cfg(); get_tree().quit()
func _grab() -> void:
	for p in G.players: p.let_go()
	if not bot: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
func wardrobe(on: bool) -> void: _ward_on = on; if on: G.players[0].wave = 1.0
func _notification(w: int) -> void:
	if w == NOTIFICATION_WM_CLOSE_REQUEST: save_game(); save_cfg()
	elif w == NOTIFICATION_APPLICATION_FOCUS_IN: _focused = true
	elif w == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_focused = false; if state == "play" and not bot: G.party.by = Player.KEYS; pause()

func apply_cfg() -> void:
	if headless: return
	if not bot:
		var m := DisplayServer.WINDOW_MODE_FULLSCREEN if G.cfg.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != m: DisplayServer.window_set_mode(m)
	if state != "boot": G.pace.relief = 0; G.pace.k = 1.0; G.cfg.erase("tuned")
	elif G.cfg.smooth and G.cfg.get("tuned") is Vector2: G.pace.k = clampf(G.cfg.tuned.x, 0.5, 1.0); G.pace.relief = clampi(int(G.cfg.tuned.y), 0, 3)
	G.pace.apply()

func _physics_process(dt: float) -> void:
	if get_tree().paused or state == "boot": return
	var playing := state == "play"
	for p in G.players:
		G.be(p)
		if playing and (not bot or drive): p.control(dt)
		elif not playing: p.wish = Vector3.ZERO; p.face = NAN; p.charge = -1.0; p.look_at_p = G.players[0].cam.global_position if G.players[0].cam.is_inside_tree() else Vector3.INF
	for n in npcs: G.be(G.nearest(n.position)); n.think(dt)      # to each friend, "you" is whoever is closest
	G.home()
	for k in G.kids: k.step(dt)
	for p in G.players: G.be(p); G.builds.step(p, dt)
	for s in sleds: G.home(); s.step(dt)
	G.home(); G.uni.step(dt); G.santa.tick(dt)
	G.home(); G.balls.step(dt); G.home(); G.fight.step(dt)

func tap(a: String) -> bool: return G.player.tap(a)

func _process(dt: float) -> void:
	_t += dt; for p in G.players: p.cool = maxf(0.0, p.cool - dt)
	if not G.cam or not G.cam.is_inside_tree(): return
	if G.words.showing >= 0 or state != "title": G.world.lend(-1.0)
	if G.words.showing >= 0: G.cam.global_transform = G.words.view(); G.cam.fov = 48.0; return
	if state == "title": _title_cam(dt); return
	if state != "play": return
	G.friends.near.clear()
	for p in G.players: if p.cam.is_inside_tree(): G.be(p); p.after(dt); _interact(); _tips(p)
	G.home(); _guide_on()
	for i in mitts.size():
		var m: Node3D = mitts[i]
		if not m.visible: continue
		m.rotation.y = _t * 1.4 + i; m.position.y = G.world.ground(m.position.x, m.position.z) + 0.5 + sin(_t * 2.0 + i) * 0.08
		if randf() < dt * 2.2 and G.far(m.position) < 30.0: G.fx.emit(Fx.SPARK, m.position + Fx.rnd(0.3), Vector3(0, 0.4, 0), 1.1, 0.12, 0.0, 0.5, 0.0, Color(1, 0.9, 0.6))
		if G.players.any(func(p: Player) -> bool: return m.position.distance_to(p.position + Vector3.UP * 0.5) < 1.1):
			m.visible = false; done.mitt_mask = int(done.get("mitt_mask", 0)) | (1 << i); G.fx.sparkle(m.position, 20); G.sfx.ui("pickup"); G.ui.toast("A lost mitten!  %d of 8" % (count("mittens") + 1), 2.4); task("mittens")

func _title_cam(dt: float) -> void:
	_title_t += dt; _ward = G.damp(_ward, 1.0 if _ward_on else 0.0, 3.5, dt)
	G.world.lend(lerpf(0.335, 0.20, smoothstep(0.0, 1.0, _ward)))      # dusk, with the fire just lit. The wardrobe needs daylight, or red looks brown
	var a := -1.05 + sin(_title_t * 0.05) * 0.05; var r := 10.0
	var p := Vector3(sin(a) * r, 1.7 + sin(_title_t * 0.11) * 0.08, cos(a) * r); p.y += G.world.ground(p.x, p.z)
	var t := Transform3D(Basis(), p).looking_at(Vector3(0, 2.0, 0) - Vector3(cos(a), 0, -sin(a)) * 3.3)
	var pl := G.players[0]; var f := pl.position + Basis(Vector3.UP, 0.2) * Vector3(0.0, 1.05, 2.9)
	if _ward_on: pl.yaw = G.damp_ang(pl.yaw, 0.2 + PI + sin(_title_t * 0.5) * 0.35, 4.0, dt)
	var w := Transform3D(Basis(), f).looking_at(pl.position + Vector3(0, 0.82, 0) + Basis(Vector3.UP, 0.2) * Vector3(-0.78, 0, 0))
	G.cam.global_transform = t.interpolate_with(w, smoothstep(0.0, 1.0, _ward)); G.cam.fov = lerpf(46, 42, _ward); for q in G.players: q.dots.visible = false; q.land.visible = false

func key(k: String) -> String:
	if G.player.dev >= 0 or G.player.dev == Player.ANY and using_pad: return G.pad.key(k)
	return {"interact": "E", "roll": "F", "jump": "Space", "throw": "Left click", "pack": "Right click", "run": "Shift"}[k]

## What would the E key do right now? Also performs it, so the prompt can never lie.
func options() -> Array:
	var p := G.player; var pos := p.position; var fr := G.friends; var mine := fr.talker == p
	if fr.asking and mine: var a := fr.options(); return ["interact", "\"%s\"" % a[0][0], fr.answer.bind(0), "roll", "\"%s\"" % a[1][0], fr.answer.bind(1)]
	if mine and fr.more() and fr._up > 0.35: return ["interact", "Go on", fr.next]
	if p.mode == "sit" and G.cat.pal == p and G.cat.act == "lap" and G.cat.can_pet() and G.cat.title == "" and not G.cat.offered: return ["interact", "Give the cat a name", _name_cat, "jump", "Stand up", Callable()]
	if p.mode == "sit" and fr.close_by(true): return _talk(fr.close_by(true))
	if p.mode == "sit" and G.cat.can_pet(): return (["interact", "Give the cat a name", _name_cat] if G.cat.act == "lap" and G.cat.title == "" and G.cat.pet <= 0.0 else ["interact", G.cat.ask(), G.cat.do_pet]) + ["jump", "Stand up", Callable()]
	if p.mode == "sit": return ["jump", "Stand up", p.stand_up] if p.cozy > 1.5 else []
	if p.mode == "sled": return ["interact", "Hop off", Callable()] if absf(p.sled.vel) < 2.0 else []
	if p.mode == "ride": return ["interact", "Hop off", Callable()] if G.uni.sp < 1.5 else []
	if p.mode == "angel": return ["jump", "Get up carefully", Callable()] if p._air > 2.2 else []
	if p.mode == "roll":
		var big: float = p.roll.r if not p.roll.is_empty() else 0.0
		var q := G.builds.pile_near(p.roll.node.position) if big >= 0.24 else null
		return ["roll", "Stack it on top" if q else ("Set it down" if big >= 0.24 else "Keep rolling..."), Callable()]
	if p.in_fight and G.fight.ready(): return ["interact", G.fight.more(), G.fight.again, "roll", "Something else", func() -> void: G.fight.leave(); ask_fight()]
	if p.mode != "free" or p.in_fight: return []
	for s in sleds: if s.rider == null and s.position.distance_to(pos) < 1.8 and not sleds.any(func(o: Sled) -> bool: return o.rider == null and o.position.distance_to(pos) < s.position.distance_to(pos)): return ["interact", "Climb on the sled", s.mount.bind(p)]
	if Lane.inside(pos): for s: Array in Lane.SHOPS: if G.flat(pos - Lane.front(s)).length() < 1.35: return ["interact", "Look around %s" % Goods.SHOP[s[0]][0], _shop.bind(s[0])]
	if fr.close_by(true): return _talk(fr.close_by(true))
	var hut := Vector3(World.COCOA.x, 0, World.COCOA.y) + Basis(Vector3.UP, 0.93) * Vector3(0, 0, 1.7)
	if G.flat(pos - hut).length() < 1.7 and p.mug <= 0.0: return ["interact", "Take a mug of cocoa", func() -> void: p.mug = 90.0; p.warm = 90.0; G.sfx.ui("pickup", -8.0, 0.8); G.ui.toast("Warm mittens! You pack and wind up faster for a while", 3.5)]
	if G.fight.busy() and G.flat(pos - G.world.bell.position).length() < 1.9: return ["interact", "Ring the bell for them", func() -> void: ring_bell(); G.fight.cheer_on(p)]      # their match goes on
	if G.flat(pos - G.world.bell.position).length() < 1.9: return ["interact", "Ring the bell for a snowball fight", func() -> void: ring_bell(); ask_fight()]
	if G.flat(pos - G.days.door()).length() < 1.7: return ["interact", "Go to bed", func() -> void: G.party.pages.open(p); state = "pause"; get_tree().paused = true; _pointer(); G.ui.show_bed(resume)]
	for i in G.world.seats.size():
		var s := G.world.seats[i]
		if s.distance_to(pos) < 1.0 and not npcs.any(func(n: Npc) -> bool: return n.act in ["fire", "post"] and n.seat == i) and not G.players.any(func(o: Player) -> bool: return o != p and o.mode == "sit" and o.position.distance_to(s) < 0.5): return ["interact", "Sit by the fire", func() -> void: p.sit_at(s, -s)]
	if G.cat.can_pet(): return ["interact", G.cat.ask(), G.cat.do_pet]
	var u: Array = G.uni.offer(p); if not u.is_empty(): return u
	if fr.close_by(): return _talk(fr.close_by())
	# last, because Biscuit is always close by and must not take the key from anything else
	if G.dog.position.distance_to(pos) < 1.35 and G.dog.pet <= 0.0 and G.dog.mode == "follow": return ["interact", "Pet Biscuit", func() -> void: G.dog.do_pet(); p.pack_t = -1.0]
	return []

func _shop(id: String) -> void: G.party.pages.open(G.player); Shelf.who = G.player; G.days.log["lane"] = true; state = "pause"; get_tree().paused = true; _pointer(); G.sfx.ui("bell", -14.0, 1.5); Shelf.open(id)

func _talk(n: Npc) -> Array:
	G.friends.near[n] = true; if G.goods.posies > 0 and not G.goods.given.has(n.kname): return ["interact", "Give %s a flower" % n.kname, func() -> void: n.hail(); G.player.swing_to(n); n.say(G.goods.give_posy(n), 4.0)]
	return ["interact", "Talk to %s" % n.kname, G.friends.talk.bind(n)]

func _name_uni() -> void: G.party.pages.open(G.player); G.uni.offered = true; state = "pause"; get_tree().paused = true; _pointer(); G.ui.show_names(resume, true)
func _name_cat() -> void: G.party.pages.open(G.player); G.cat.offered = true; state = "pause"; get_tree().paused = true; _pointer(); G.ui.show_names(resume)

func _interact() -> void:
	var o := options()
	if o.is_empty(): G.ui.set_prompt("", "")
	else:
		G.ui.set_prompt(key(o[0]), o[1], key(o[3]) if o.size() > 3 else "", o[4] if o.size() > 3 else "")
		if o[0] == "interact" and o[2].is_valid() and (not bot or drive) and tap("interact"): o[2].call()
		elif o.size() > 3 and o[5].is_valid() and (not bot or drive) and tap(o[3]): o[5].call()
	var p := G.player
	if p.mode == "sit" and p.mug > 0.0 and p.cozy > 2.5: task("cocoa")
	if p.mode == "sit" and p.cozy > 1.0: p.warm = maxf(p.warm, 45.0)

## The first few minutes. Each player is told about their own buttons.
func _tips(p: Player) -> void:
	var pad := p.dev >= 0 or p.dev == Player.ANY and using_pad
	if p.seat == 0: G.ui.hint.text = "D-pad up  list     %s  pause" % G.pad.key("menu") if pad else "Tab  list     Esc  pause"
	match _guide:
		1: if _t > 1.5: G.ui.toast("Move with %s. Look around with %s." % (["the left stick", "the right stick"] if pad else ["W A S D", "the mouse"]), 6.0)
		2: if _t > 7.0: G.ui.toast("Hold %s to wind up a snowball, let go to throw" % (key("throw") if pad else key("throw").to_lower()), 6.0)
		3: if _t > 7.5: G.ui.toast("Hold %s to pack more snow into your mittens" % (key("pack") if pad else key("pack").to_lower()), 6.0)
		4: if _t > 7.5: G.ui.toast("Press %s to start rolling a snowball. Three make a snowman." % key("roll"), 6.0)
func _guide_on() -> void: if _guide > 0 and _t > [0.0, 1.5, 7.0, 7.5, 7.5][_guide]: _guide = (_guide + 1) % 5; _t = 0.0

func _input(e: InputEvent) -> void:
	if not bot and (e is InputEventKey or e is InputEventMouse) and G.party.pages.foreign(e): get_viewport().set_input_as_handled(); return
	if e is InputEventJoypadButton or e is InputEventJoypadMotion:
		if not _focused: get_viewport().set_input_as_handled(); return      # Windows shows controller presses to every window, also those behind
		if not bot and (G.party.knock(e) or G.party.pages.foreign(e)): get_viewport().set_input_as_handled(); return
		if G.party.meant(e): if state != "play" or not G.party.together() and G.party.yours(e.device): G.pad.touched(e.device)
		if G.party.meant(e): using_pad = true; G.party.used(false, e.device)
	elif e is InputEventKey or e is InputEventMouseButton:
		if not bot: G.party.typing(e)
		using_pad = false; G.party.used(true)
	elif e is InputEventMouseMotion and not using_pad: G.party.used(true)
	elif e is InputEventMouseMotion and using_pad: # a real push, not a bumped table
		var now := Time.get_ticks_msec(); _nudge = (_nudge if now - _nudged < 400 else 0.0) + e.screen_relative.length(); _nudged = now
		if _nudge > 24.0: using_pad = false
	if bot: return
	if G.party.input(e): get_viewport().set_input_as_handled(); return
	if e is InputEventMouseMotion and state == "play" and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and G.party.mouse(): G.party.mouse().look_input(e.relative * 0.0026 * G.cfg.sens)
	if e.is_action_pressed("menu"):
		if state == "play": G.party.by = e.device if e is InputEventJoypadButton else Player.KEYS; pause()
		elif G.ui._menu_name == "pause": resume()
		else: G.ui.back()
		get_viewport().set_input_as_handled()
	elif state == "play":
		if e.is_action_pressed("list"): G.ui.list_open = not G.ui.list_open; G.ui.refresh_list(); G.ui.list_p.reset_size()
		elif e.is_action_pressed("photo"): photo = not photo
	elif e.is_action_pressed("ui_cancel"):
		if G.ui._menu_name == "pause": resume()
		else: G.ui.back()
	elif e.is_pressed() and (e is InputEventJoypadButton or e.is_action("ui_up") or e.is_action("ui_down")) and get_viewport().gui_get_focus_owner() == null: G.ui.focus_first(); get_viewport().set_input_as_handled()
	if e is InputEventKey and e.pressed and not e.echo and (e.keycode == KEY_F11 or (e.keycode == KEY_ENTER and e.alt_pressed)): G.cfg.fullscreen = not G.cfg.fullscreen; apply_cfg(); save_cfg()
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F3: G.cfg.fps = not G.cfg.fps; save_cfg()

func _actions() -> void:
	# device -1 = any: a Bluetooth controller can come back under another number
	var K := func(k: Key) -> InputEvent: var e := InputEventKey.new(); e.device = -1; e.physical_keycode = k; return e
	var B := func(b: JoyButton) -> InputEvent: var e := InputEventJoypadButton.new(); e.device = -1; e.button_index = b; return e
	var A := func(a: JoyAxis, v: float) -> InputEvent: var e := InputEventJoypadMotion.new(); e.device = -1; e.axis = a; e.axis_value = v; return e
	var M := func(b: MouseButton) -> InputEvent: var e := InputEventMouseButton.new(); e.device = -1; e.button_index = b; return e
	var map := {
		"up": [K.call(KEY_W), K.call(KEY_UP), A.call(JOY_AXIS_LEFT_Y, -1.0)], "down": [K.call(KEY_S), K.call(KEY_DOWN), A.call(JOY_AXIS_LEFT_Y, 1.0)], "left": [K.call(KEY_A), K.call(KEY_LEFT), A.call(JOY_AXIS_LEFT_X, -1.0)], "right": [K.call(KEY_D), K.call(KEY_RIGHT), A.call(JOY_AXIS_LEFT_X, 1.0)],
		"look_up": [A.call(JOY_AXIS_RIGHT_Y, -1.0)], "look_down": [A.call(JOY_AXIS_RIGHT_Y, 1.0)], "look_left": [A.call(JOY_AXIS_RIGHT_X, -1.0)], "look_right": [A.call(JOY_AXIS_RIGHT_X, 1.0)],
		"throw": [M.call(MOUSE_BUTTON_LEFT), A.call(JOY_AXIS_TRIGGER_RIGHT, 1.0)], "pack": [M.call(MOUSE_BUTTON_RIGHT), K.call(KEY_R), A.call(JOY_AXIS_TRIGGER_LEFT, 1.0)],
		"run": [K.call(KEY_SHIFT), B.call(JOY_BUTTON_LEFT_SHOULDER)], "dash": [B.call(JOY_BUTTON_LEFT_STICK)], "crouch": [K.call(KEY_CTRL), K.call(KEY_C), B.call(JOY_BUTTON_B)], "jump": [K.call(KEY_SPACE), B.call(JOY_BUTTON_A)],
		"interact": [K.call(KEY_E), B.call(JOY_BUTTON_X)], "roll": [K.call(KEY_F), B.call(JOY_BUTTON_Y)], "wall": [K.call(KEY_Q), B.call(JOY_BUTTON_RIGHT_SHOULDER)], "angel": [K.call(KEY_X), B.call(JOY_BUTTON_DPAD_DOWN)],
		"list": [K.call(KEY_TAB), B.call(JOY_BUTTON_DPAD_UP), B.call(JOY_BUTTON_BACK)], "photo": [K.call(KEY_H), B.call(JOY_BUTTON_DPAD_RIGHT)], "menu": [K.call(KEY_ESCAPE), B.call(JOY_BUTTON_START)],
	}
	for a: String in map: acts.append(a); InputMap.add_action(a, 0.25); for e: InputEvent in map[a]: InputMap.action_add_event(a, e)

# ---------------------------------------------------------------- remembering
var _saved_men: Array = []; var _saved_friends := {}; var _saved_cat := {}; var _saved_goods := {}; var _saved_uni := {}; var _saved_santa := {}
var save_path := "user://hollow.cfg"
func save_cfg() -> void: _write()
func save_game() -> void: _write()
func _write() -> void:
	if bot: return
	var c := ConfigFile.new()
	for k: String in G.cfg: c.set_value("settings", k, G.cfg[k])
	c.set_value("day", "done", done); c.set_value("day", "stats", stats); c.set_value("day", "finale", finale); c.set_value("day", "men", G.builds.dump() if G.builds else _saved_men); c.set_value("day", "days", G.days.dump() if G.days else _saved_day); c.set_value("day", "friends", G.friends.dump() if G.friends else _saved_friends); c.set_value("day", "goods", G.goods.dump() if G.goods and G.days else _saved_goods); c.set_value("day", "cat", G.cat.dump() if G.cat else _saved_cat); c.set_value("day", "uni", G.uni.dump() if G.uni and G.days else _saved_uni); c.set_value("day", "santa", G.santa.dump() if G.santa and G.days else _saved_santa); c.save(save_path)
func _load() -> void:
	var c := ConfigFile.new()
	if c.load(save_path) != OK: # first snow day: guess a sensible picture setting from the kind of graphics card
		var kind := RenderingServer.get_video_adapter_type(); G.cfg.quality = 1 if kind == RenderingDevice.DEVICE_TYPE_INTEGRATED_GPU else (0 if kind == RenderingDevice.DEVICE_TYPE_CPU or RenderingServer.get_rendering_device() == null else 2)
		return
	if c.has_section("settings"): for k in c.get_section_keys("settings"): G.cfg[k] = c.get_value("settings", k)
	done = c.get_value("day", "done", {}); stats = c.get_value("day", "stats", stats); finale = c.get_value("day", "finale", false); _saved_men = c.get_value("day", "men", []); _saved_day = c.get_value("day", "days", {}); _saved_friends = c.get_value("day", "friends", {}); _saved_goods = c.get_value("day", "goods", {}); _saved_cat = c.get_value("day", "cat", {}); _saved_uni = c.get_value("day", "uni", {}); _saved_santa = c.get_value("day", "santa", {})
	if finale and _saved_day.is_empty() and G.cfg.get("time", 0) == 3: G.cfg.time = 0; _saved_day = {"tod": 0.64}      # up to 3.1 the finale left the clock stuck on night
