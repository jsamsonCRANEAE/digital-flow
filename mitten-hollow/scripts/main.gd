class_name Main
extends Node3D
## Opens the door, lets everyone out to play, and keeps track of the day.

const TASKS := [["cocoa", "Sip cocoa by the fire", 1], ["dog", "Pet Biscuit", 1], ["snowman", "Build a snowman", 1], ["trees", "Shake snow off pines with snowballs", 5], ["angel", "Make a snow angel", 1], ["sled", "Sled down Big Hill", 1], ["skate", "Skate a while on the pond", 1], ["fight", "Play a snowball fight", 1], ["mittens", "Find the lost mittens", 8]]
## The first page begins with three lines, and the next ones come as you go. Under each: how, or where.
const ORDER := ["dog", "cocoa", "snowman", "trees", "angel", "sled", "fight", "skate", "mittens"]
const HOW := {"dog": "He is never far away.", "cocoa": "The mugs are at the hut with the striped roof.", "snowman": "Three big snowballs, one on top of the other.", "trees": "Any pine will do.", "angel": "Stand still where the snow is untouched.", "sled": "It waits at the very top.", "fight": "Ring the bell.", "skate": "Just walk out onto the ice.", "mittens": "They glitter a little."}
static func first() -> Array: return ORDER.map(func(id: String) -> Array: return TASKS.filter(func(t: Array) -> bool: return t[0] == id)[0])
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
var _focused := true; var _stolen := false; var _hand := -9999; var _nudge := 0.0; var _nudged := 0; var bot := false; var drive := false; var bot_steer := 0.0; var _title_t := 0.0; var _ward := 0.0; var _ward_on := false; var finale := false; var _t := 0.0; var _guide := 0; var lesson := Lesson.new(); var headless := false
var probe: Node

func _ready() -> void:
	var t0 := Time.get_ticks_msec(); headless = DisplayServer.get_name() == "headless"
	randomize(); G.main = self; process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF     # only what moves in simulation steps opts in: children, sled, snowballs
	_actions(); add_child(store); _load(); if Seek.boot(): get_tree().quit(); return
	store.hello(); Keys.apply(); G.pad = Pad.new(); add_child(G.pad); add_child(Phones.new())
	var args := OS.get_cmdline_user_args() if ResourceLoader.exists("res://tools/probe.gd") else PackedStringArray()      # the game people download has no harness, and no switches for one
	for a in args: if a.begins_with("--shot") or a.begins_with("--test"): bot = true; done = {}; G.cfg.fullscreen = false; G.cfg.time = 0; G.cfg.quality = 2; G.cfg.blur = 1; G.cfg.ink = 1; G.cfg.words = Words.ALL; G.cfg.fps = false; G.cfg.lens = true; G.cfg.difficulty = 1; G.cfg.aim_help = true; G.cfg.merge({"coat": 0, "scarf": 0, "hat": 0, "face": 0, "guests": [[3, 4, 1, 1], [1, 2, 4, 2], [5, 6, 3, 3]], "rivals": false, "stacked": false}, true)
	G.noise_tex = _noise(); Rays.put("g_noise", G.noise_tex); G.soft_mat = G.soft(0.55); G.snow_mat = G.lined(0.55); G.snow_mat.set_shader_parameter("thaws", 4)
	G.season = Season.new(); add_child(G.season)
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
	G.uni = Unicorn.new(); add_child(G.uni); G.uni.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; G.dragon = Dragon.new(); add_child(G.dragon); G.dragon.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; G.herd = Herd.new(); G.house = House.new(); add_child(G.house); G.pets = Pets.new(); add_child(G.pets); G.peak_game = Downhill.new(); add_child(G.peak_game); G.peak_game.setup(); G.naughty = Naughty.new(); add_child(G.naughty); G.santa = Santa.new(); add_child(G.santa); G.santa.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; G.visit = Visit.new(); add_child(G.visit)
	add_sled(0)
	G.near = Near.new(); add_child(G.near); G.near.setup.call_deferred(); G.pace = Pace.new(); add_child(G.pace); G.words = Words.new(); add_child(G.words); G.mirror = Mirror.new(); add_child(G.mirror); G.mirror.setup(); G.party = Party.new(); add_child(G.party); add_child(lesson); G.goods = Goods.new(); G.goods.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(G.goods)
	for s: Array in Lane.SHOPS: var k := Keeper.new(); k.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(k); k.setup(s); keepers[s[0]] = k
	_mittens()
	G.sfx = Sfx.new(); add_child(G.sfx); G.sfx.setup()
	G.ui = UI.new(); add_child(G.ui); G.ui.setup(); G.split = Split.new(); add_child(G.split); G.places = Places.new(); add_child(G.places); G.line = Line.new(); add_child(G.line); G.dark = Darkroom.new(); add_child(G.dark); G.dark.setup(); G.snap = Snap.new(); add_child(G.snap); G.feast = Feast.new(); add_child(G.feast); G.grocery = Grocery.new(); add_child(G.grocery); G.cook = Cook.new(); add_child(G.cook); G.fish = Fishing.new(); add_child(G.fish)
	G.ink = Ink.new(); add_child(G.ink); G.ink.setup()
	if not bot: G.builds.restore(_saved_men)
	G.friends = Friends.new(); add_child(G.friends)
	G.days = Days.new(); add_child(G.days); G.days.sow = 7 if bot else randi() | 1
	if not bot: G.days.restore(_saved_day); G.friends.restore(_saved_friends); G.cat.restore(_saved_cat); G.goods.restore(_saved_goods); G.uni.restore(_saved_uni); G.dragon.restore(_saved_dragon); G.herd.restore(_saved_herd); G.house.restore(_saved_house); G.pets.restore(_saved_pets); G.peak_game.restore(_saved_peak); G.naughty.restore(_saved_naughty); G.snap.restore(_saved_snap); G.fish.restore(_saved_fish); G.places.restore(_saved_places); G.larder.restore(_saved_larder); G.cook.restore(_saved_cook); G.feast.restore(_saved_feast); G.line.restore(_saved_line); G.grocery.restore(_saved_grocery); G.santa.restore(_saved_santa); G.visit.restore(_saved_visit)
	G.goods.pockets(G.players[0]); G.goods.furnish(); G.goods.scatter(); Badge._ready_made()      # or the first snowball of the day would hold up the picture
	G.world.air = G.days.sky(); G.world.set_time(G.world.tod); G.ui.refresh_list()
	if G.days.n == 1: _paths()
	G.days.place(true); apply_cfg()
	if not bot and G.cfg.get("phones", false): Phones.me.begin()      # they were used before, so they work without asking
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
	Season.read(im); im.generate_mipmaps(); return ImageTexture.create_from_image(im)

## Where everybody is when a day begins.
func _posts() -> void:
	for i in 5: var a := i * 1.25 + 2.2; npcs[i].position = G.world.at(cos(a) * 5.0, sin(a) * 5.0); npcs[i].hello = 6.0 + i * 3.0
	npcs[4].position = G.world.at(-0.6, 5.2)      # in sight of whoever steps out on the first morning, not behind their hat
	npcs[0].act = "fire"; npcs[0].goal = G.world.seats[0]; npcs[0].seat = 0; npcs[0].act_t = 60.0; npcs[1].act = "fire"; npcs[1].goal = G.world.seats[2]; npcs[1].seat = 2; npcs[1].act_t = 45.0
	npcs[2].act = "skate"; npcs[2].act_t = 40.0; npcs[4].act = "chat"; npcs[4].foe = npcs[3]; npcs[4].act_t = 14.0; npcs[3].act = "stroll"; npcs[3].goal = Vector3(-5, 0, 4.5); npcs[3].act_t = 18.0

func _paths() -> void: # the hollow has been lived in all morning
	await get_tree().create_timer(0.45).timeout
	for p: Array in [[[Vector2(3, 3), Vector2(9, 1), Vector2(19, 0)], 0.42, 0.5], [[Vector2(-3, 1), Vector2(-12, 2), Vector2(-20.5, 2)], 0.42, 0.5], [[Vector2(0.5, 3.5), Vector2(0.8, 9), Vector2(1.2, 14.4)], 0.38, 0.5], [[Vector2(-3, -2), Vector2(-5.6, -4)], 0.45, 0.55], [[Vector2(1, -4), Vector2(3, -11), Vector2(5, -16)], 0.4, 0.42], [[Vector2(-4, 2.5), Vector2(-11, 7)], 0.34, 0.42], [[Vector2(4, 3.5), Vector2(12, 9.6)], 0.34, 0.42], [[Vector2(-7, -8), Vector2(-13.5, -11.5)], 0.34, 0.4]]: G.trails.path(p[0], p[1], p[2])
	for i in 60: var a := i * TAU / 60.0; G.trails.dab(Vector3(cos(a) * 2.0, 0, sin(a) * 2.0), 0.75, 0.35)
	for c: Array in [[Vector2(-2, 7), 0.8], [Vector2(-3.8, 8.0), 1.4]]: G.trails.angel(Vector3(c[0].x, 0, c[0].y), c[1])

## The wardrobe is for whoever lives here; friends pick their clothes when they sit down to play.
func dress_player(soon := true) -> void:
	G.players[0].outfit = Party.host(); if G.party: G.party.fit()
	dress(G.players[0], soon)
func dress(p: Player, soon := true) -> void:
	var o := p.outfit; var c: Color = G.COATS[o[0]]; var s: Color = G.SCARVES[o[1]]; var f: Array = G.FACES[o[3]]
	p.dress({"coat": c, "scarf": s, "skin": Kid.skin_of(o), "hair": Color(f[1]), "hair_style": f[2], "hat": o[2], "hat_col": s.darkened(0.05) if s.s > 0.25 else c.darkened(0.12), "mitt": s.darkened(0.06), "blue": Turning.BLUE if G.friends and p.peg in G.friends.eve.blue else s.darkened(0.06), "pants": Color("45507a"), "boots": Color("6b4a3a"), "pitch": 1.05}, soon)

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
	G.ui.banner("A perfect snow day" if G.season.now == Season.WINTER else "A perfect day", "Everything on the list. Come sit by the fire and look up.", 9.0); G.sfx.ui("win")
	for i in 5: npcs[i].mode = "free"; npcs[i].act = "stroll"; npcs[i].goal = Vector3(cos(i * 1.25) * 4.4, 0, sin(i * 1.25) * 4.4); npcs[i].act_t = 40.0
	await get_tree().create_timer(6.0, false).timeout
	G.world.release_lanterns()
	for n in npcs: n.cheer = 3.0
	var tw := create_tween(); tw.tween_property(G.world, "finale", 1.0, 8.0)

func on_hit(a: Kid, b: Kid, ball: Balls.Ball = null) -> void:
	if a is Player: G.pad.buzz(0.5, 0.25, 0.12, a); stats.hits += 1; G.days.about("by", b.kname, 1.0, a); if G.days.log.get("by", {}).get(b.kname, 0) == 1: task("bonk")
	if a is Player and b is Npc: b.prey = a      # they know very well who that was
	if a is Player: if G.fight.state == "off" or not a.in_fight: G.ui.hitmark(a)
	if G.fight.state == "off": # a bonk is everybody's joke
		for n in npcs: if n != b and n.mode in ["free", "sit"] and n.position.distance_to(b.position) < 8.0 and randf() < 0.7: n.giggle = randf_range(1.2, 2.2); n.look_at_p = b.chest()
	G.fight.on_hit(a, b, ball); if a is Player and b is Npc: G.naughty.hit(a, b)
func ring_bell() -> void:
	G.world.bell_swing = 0.7; G.pad.buzz(0.4, 0.0, 0.35); G.sfx.play("bell", G.world.bell.position, 2.0)

# ---------------------------------------------------------------- flow
func to_title() -> void:
	if state != "boot": G.fight.leave(); save_game()
	for p in G.players: _drop(p); if House.here(p): G.house.forget(p); G.house._through(p, false)      # the title looks out over the hollow, not at a wall
	G.visit.leave(); G.naughty.morning(); G.snap.stop(); G.places.home(); G.line.home(); G.grocery.morning(); Desk.clear(); G.ui.hush(); G.party.host_first(); state = "title"; get_tree().paused = false; _pointer(); G.ui.show_title()
func _drop(p: Player) -> void:
	if p.mode == "sled": p.sled.dismount()
	if p.mode in ["glide", "lift", "queue"]: G.peak_game.lose(p)
	if p.mode in ["ride", "pillion"]: p.mount.lose(p)
	if p.mode == "roll": G.builds.set_down(p)
	G.visit.lose(p)
func start_play() -> void:
	state = "play"; G.ui.close(); G.ui.hush(); _grab(); _ward_on = false; photo = false
	if G.days.n > 1: G.ui.toast(G.days.title(), 4.0)
	if not G.cfg.has("met"):
		G.cfg.met = true; if not bot: G.cfg.learned = {}
		save_cfg()
	lesson.begin()      # here is the place for an opening: set lesson.hold while it plays, and let go of it when it is over or somebody pressed a button
	_t = 0.0
## Good night. The snow covers every footprint, and the morning is a new one.
func sleep(stop := false) -> void:
	if state == "sleep": return
	Desk.clear(); state = "sleep"; get_tree().paused = false; G.fight.leave(); G.ui.close(); G.pad.hush(); await G.ui.dim(1.0, 1.0)
	G.days.turn(); _morning(); save_game(); G.ui.night_text(G.days.n, G.days.sky().name); await get_tree().create_timer(2.4).timeout
	if stop: quit(); return
	await G.ui.dim(0.0, 1.4); state = "play"; _grab(); _t = 0.0
	var waiting := "\nThe flag on your mailbox is up." if G.days.gift not in ["lanterns", "stars"] else ""
	G.ui.hush(); G.ui.banner(SeasonSays.greeting(), "%s.%s" % [G.days.sky().name, waiting], 5.0)
func _morning() -> void:
	var p := G.player; var w := G.world
	for q in G.players: _drop(q)
	G.places.home(); G.line.home(); G.peak_game.stop(); G.naughty.morning(); G.snap.stop(); for k in G.kids: G.lift.leave(k); if k.ride: k.ride.off()
	G.balls.clear(); G.builds.night(); G.trails.fresh(); w.night_over(); w.air = G.days.sky(); w.set_time(Days.MORNING if G.cfg.time == 0 else [0.0, 0.19, 0.37, 0.64][G.cfg.time])
	for s in sleds: s.position = s.home; s.yaw = PI; s.vel = 0.0; s.idle = 0.0
	for k in G.kids: if k.mode == "angel": k.get_up()
	for k in G.kids: k.mode = "free"; k.vel = Vector3.ZERO; k.vy = 0.0; k.charge = -1.0; k.pack_t = -1.0; k.stun = 0.0; k.plop = 0.0; k.mug = 0.0; k.warm = 0.0; k.zest = 0.0; k.spring = 0.0; k.steam = 0.0; k.petals = 0.0; k.ammo = 3; k.crouch = false; k.cheer = 0.0; k.giggle = 0.0
	for x in npcs: x.rascal = 0.0; x.burst = 0; x.stuck = 0.0; x.seat = -1; x.foe = null; x._hailed = false
	_posts(); p.position = G.days.step_out(); G.friends.near.clear(); G.friends.stop()
	for x in npcs: if G.friends.plan(x) and x.act == "post" and x.seat < 0: x.position = w.at(x.goal.x, x.goal.z)
	for i in G.players.size(): # out of the door one after the other
		var q := G.players[i]; q.yaw = G.days.out_yaw(); q.cam_yaw = q.yaw; q.cam_pitch = -0.12; q._focus = Vector3.ZERO; q.skated = 0.0; q.wave = 0.0
		if i > 0: var o := p.position + Basis(Vector3.UP, p.yaw) * Vector3([0.0, 1.0, -1.0, 2.0][i], 0, [0.0, 0.5, 0.6, 0.9][i]); o = w.push_out(o, 0.27); q.position = w.at(o.x, o.z)
	var by := G.days.home * Vector3(-1.5, 0, 7.6); G.dog.position = w.at(by.x, by.z); G.dog.mode = "follow"; G.dog.pet = 0.0; G.dog.vel = Vector3.ZERO; G.cat.morning(); G.uni.morning(); G.dragon.morning(); G.herd.morning(); G.house.morning(); G.santa.morning(); G.visit.morning(); if G.dog.home: G.dog.to_rug()
	G.pets.morning(); G.feast.morning(); G.grocery.morning()
	for k in G.kids: k.reset_physics_interpolation()
	for s in sleds: s.reset_physics_interpolation()
	G.days.place(); G.goods.morning(); G.ui.refresh_list(); for q in G.players: q.after(0.016)
## p looks at a page. Together it lies in their own view, and the others play on; alone, the hollow waits.
func hold(p: Player, show_: Callable) -> void: if not Desk.lay(p, show_): _stop(p); show_.call()
func _stop(p: Player) -> void: G.party.pages.open(p); state = "pause"; get_tree().paused = true; G.pad.hush(); _pointer()
## Something that is about all of you: everybody stops and looks. From somebody's own page, or from anywhere.
func for_all(show_: Callable) -> void:
	var d := Desk.now; var p := d.who if d else G.party.pages.owner_(); if d: d.shut(); Desk.now = null
	if state == "play": _stop(p)
	show_.call(); Desk.now = d if is_instance_valid(d) else null
func ask_fight() -> void: _stop(G.player); G.ui.show_fight(resume)
func start_fight() -> void: Desk.clear(); start_play(); get_tree().paused = false; G.visit.land_now(); G.fight.begin()
func pause() -> void:
	if state != "play": return
	state = "pause"; get_tree().paused = true; G.pad.hush(); _pointer(); G.ui.show_pause(); save_game()
func resume() -> void:
	if Desk.now: Desk.now.shut(); return
	state = "play"; get_tree().paused = false; G.ui.close(); _grab()
## Controller or mouse in hand? The pointer hides while a controller works the menus.
func _hands(pad: bool) -> void:
	if pad != using_pad: using_pad = pad; _nudge = 0.0; _pointer()
func _pointer() -> void: if state in ["title", "pause"] and not bot: Input.mouse_mode = Input.MOUSE_MODE_HIDDEN if using_pad else Input.MOUSE_MODE_VISIBLE
func quit() -> void: save_game(); save_cfg(); get_tree().quit()
func _exit_tree() -> void: MK.settle()
func _grab() -> void:
	for p in G.players: p.let_go()
	if not bot: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
func wardrobe(on: bool) -> void: _ward_on = on; if on: G.players[0].wave = 1.0
func _notification(w: int) -> void:
	if w == NOTIFICATION_WM_CLOSE_REQUEST: save_game(); save_cfg()
	elif w == NOTIFICATION_APPLICATION_FOCUS_IN:
		_focused = true; _stolen = false; if G.house and G.house.tv.tube.outside: G.house.tv.tube.inside()
	elif w == NOTIFICATION_APPLICATION_FOCUS_OUT:
		var ours: bool = G.house != null and (G.house.tv.tube.opening() or G.house.tv.tube.outside)      # the browser for the television, which steps in front for a moment: see _back_in_front
		_focused = false; _stolen = Time.get_ticks_msec() - _hand > 2000 and G.cfg.fullscreen or ours; if state == "play" and not bot and not ours and not Awake.goes_on(): G.party.by = Player.KEYS; pause()

## Is somebody looking at the game? Yes as well if a window pushed itself in front that nobody asked for: Windows opens one of its own when you press the
## button with the logo. Whoever goes to another window by hand uses the keyboard or the mouse for it, just before.
func front() -> bool: return _focused or _stolen
var _front_t := 0.0
func _back_in_front(dt: float) -> void:
	if _focused or not _stolen or headless or G.house == null or not G.house.tv.tube.opening(): return
	_front_t -= dt; if _front_t < 0.0: _front_t = 0.2; DisplayServer.window_move_to_foreground()

func apply_cfg() -> void:
	if headless: return
	if not bot:
		var m := DisplayServer.WINDOW_MODE_FULLSCREEN if G.cfg.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != m: DisplayServer.window_set_mode(m)
	G.pace.fresh(); G.pace.apply()

func _physics_process(dt: float) -> void:
	if get_tree().paused or state == "boot": return
	var playing := state == "play"
	for p in G.players:
		G.be(p)
		if playing and (not bot or drive): p.control(dt)
		elif not playing: p.wish = Vector3.ZERO; p.face = NAN; p.charge = -1.0; p.look_at_p = G.players[0].cam.global_position if G.players[0].cam.is_inside_tree() else Vector3.INF
	var nobody: bool = G.places.deserted()      # everybody is somewhere else: the hollow holds its breath until you are back
	if not nobody: for n in npcs: G.be(G.nearest(n.position)); n.think(dt)      # to each friend, "you" is whoever is closest
	G.home(); G.cook.step(dt); G.feast.step(dt); G.home()
	for k in G.kids: if k is Player or not nobody: k.step(dt)
	for p in G.players: G.be(p); G.builds.step(p, dt)
	for s in sleds: G.home(); s.step(dt)
	G.home(); G.line.step(dt)
	if nobody: G.home(); G.pets.step(dt); G.home(); G.snap.step(dt); G.home(); G.fish.step(dt); G.home(); G.places.step(dt); G.balls.step(dt); G.home(); return
	G.home(); G.uni.step(dt); G.home(); G.dragon.step(dt); G.home(); G.herd.step(dt); G.home(); G.pets.step(dt); G.home(); G.lift.step(dt); G.peak_game.step(dt); G.home(); G.naughty.step(dt); G.home(); G.snap.step(dt); G.home(); G.fish.step(dt); G.home(); G.places.step(dt); G.santa.tick(dt); G.visit.tick(dt)
	G.home(); G.balls.step(dt); G.home(); G.fight.step(dt)

func tap(a: String) -> bool: return G.player.tap(a)

func _process(dt: float) -> void:
	_back_in_front(dt)
	_t += dt; for p in G.players: p.cool = maxf(0.0, p.cool - dt)
	if not G.cam or not G.cam.is_inside_tree(): return
	if Bench.on: return      # "Measure this PC" has the camera
	if G.words.showing >= 0 or not state in ["title", "opening"]: G.world.lend(-1.0)
	if G.words.showing >= 0: G.cam.global_transform = G.words.view(); G.cam.fov = 48.0; return
	if Opening.run(dt): return      # the very first morning: see opening.gd
	if state == "title": _title_cam(dt); return
	if state != "play": return
	G.friends.near.clear()
	for p in G.players: if p.cam.is_inside_tree(): G.be(p); p.after(dt); _interact(); _tips(p)
	G.home()
	for i in mitts.size():
		var m: Node3D = mitts[i]
		if not m.visible: continue
		m.rotation.y = _t * 1.4 + i; m.position.y = G.world.ground(m.position.x, m.position.z) + 0.5 + sin(_t * 2.0 + i) * 0.08
		if randf() < dt * 2.2 and G.far(m.position) < 30.0: G.fx.emit(Fx.SPARK, m.position + Fx.rnd(0.3), Vector3(0, 0.4, 0), 1.1, 0.12, 0.0, 0.5, 0.0, Color(1, 0.9, 0.6))
		for p in G.players: if m.visible and m.position.distance_to(p.position + Vector3.UP * 0.5) < 1.1:
			m.visible = false; done.mitt_mask = int(done.get("mitt_mask", 0)) | (1 << i); G.fx.sparkle(m.position, 20); G.sfx.ui("pickup"); G.turn(p, func() -> void: G.ui.toast("A lost mitten!  %d of 8" % (count("mittens") + 1), 2.4)); task("mittens")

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

func key(k: String) -> String: return Keys.of(k)

## What would the E key do right now? Also performs it, so the prompt can never lie.
func options() -> Array:
	var p := G.player; var pos := p.position; var fr := G.friends; var mine := fr.talker == p
	if G.snap.up(p): return G.snap.offer(p)
	if G.cook.up(p): return G.cook.offer(p)
	if G.naughty.busy(p): return []      # your hands are full, and so is your collar
	if G.fish.at(p): return G.fish.offer(p)
	var eat_: Array = G.grocery.warm.meal(p); if not eat_.is_empty(): return eat_
	if House.here(p): return G.house.offer(p)
	var rail: Array = G.line.offer(p); if not rail.is_empty(): return rail
	if Places.there(p): var near := G.places.offer(p); if not near.is_empty(): return near
	var eat: Array = G.feast.offer(p); if not eat.is_empty(): return eat
	if fr.asking and mine: var a := fr.options(); return ["interact", "\"%s\"" % a[0][0], fr.answer.bind(0), "roll", "\"%s\"" % a[1][0], fr.answer.bind(1)]
	if mine and (fr.more() or fr.waits()) and fr._up > 0.35: return ["interact", "Go on" if fr.more() else "All right", fr.next]
	if p.mode == "sit" and G.cat.pal == p and G.cat.act == "lap" and G.cat.can_pet() and G.cat.title == "" and not G.cat.offered: return ["interact", "Give the cat a name", _name_cat, "jump", "Stand up", Callable()]
	if p.mode == "sit" and fr.close_by(true): return _talk(fr.close_by(true))
	if p.mode == "sit" and G.cat.can_pet(): return (["interact", "Give the cat a name", _name_cat] if G.cat.act == "lap" and G.cat.title == "" and G.cat.pet <= 0.0 else ["interact", G.cat.ask(), G.cat.do_pet]) + ["jump", "Stand up", Callable()]
	if p.mode == "sit": return ["jump", "Stand up", p.stand_up] if p.cozy > 1.5 else []
	if p.mode == "sled": return ["interact", "Hop off", Callable()] if absf(p.sled.vel) < 2.0 else []
	if p.mode == "sleigh": return G.visit.ride_offer(p)
	if p.mode in ["glide", "lift", "queue"]: return G.peak_game.offer(p)
	if p.mode in ["ride", "pillion"] and p.mount is Dragon: return p.mount.ride_offer(p)
	if p.mode == "ride": return ["interact", "Hop off", Callable()] if p.mount.sp < 1.5 else []
	if p.mode == "angel": return ["jump", "Get up carefully", Callable()] if p._air > 2.2 else []
	if p.mode == "roll":
		var big: float = p.roll.r if not p.roll.is_empty() else 0.0
		var q := G.builds.pile_near(p.roll.node.position) if big >= 0.24 else null
		return ["roll", "Stack it on top" if q else ("Set it down" if big >= 0.24 else "Keep rolling..."), Callable()]
	if p.in_fight and G.fight.ready(): return ["interact", G.fight.more(), G.fight.again, "roll", "Something else", func() -> void: G.fight.leave(); ask_fight()]
	if p.in_fight: return Nearby.fight(p)
	if p.mode != "free": return []
	if G.dog.position.distance_to(pos) < 1.7 and G.dog.pet <= 0.0 and G.dog.mode == "follow" and Lesson.at(p) == "pet": return ["interact", "Pet Biscuit", func() -> void: G.dog.do_pet(); p.pack_t = -1.0]
	var he: Array = G.visit.offer(p); if he.is_empty() and G.season.heaps: he = G.season.heaps.offer(p)
	if not he.is_empty(): return he
	var ev: Array = fr.eve.offer(p); if ev.is_empty(): ev = G.days.turning.offer(p)
	if not ev.is_empty(): return ev
	ev = G.naughty.offer(p); if not ev.is_empty(): return ev
	var hill: Array = G.peak_game.offer(p); if hill.is_empty(): hill = G.fish.offer(p)
	if not hill.is_empty(): return hill
	for s in sleds: if s.rider == null and s.position.distance_to(pos) < 1.8 and not sleds.any(func(o: Sled) -> bool: return o.rider == null and o.position.distance_to(pos) < s.position.distance_to(pos)): return ["interact", "Climb on the sled", s.mount.bind(p)]
	var full: Array = G.grocery.out_offer(p); if not full.is_empty(): return full
	if Lane.inside(pos): for s: Array in Lane.SHOPS: if G.flat(pos - Lane.front(s)).length() < 1.35: return ["interact", "Look around %s" % Goods.SHOP[s[0]][0], _shop.bind(s[0])]
	if fr.close_by(true): return _talk(fr.close_by(true))
	var hut := Vector3(World.COCOA.x, 0, World.COCOA.y) + Basis(Vector3.UP, 0.93) * Vector3(0, 0, 1.7)
	if G.flat(pos - hut).length() < 1.7 and p.mug <= 0.0: return ["interact", "Take a mug of cocoa", func() -> void: p.mug = 90.0; p.warm = 90.0; G.sfx.ui("pickup", -8.0, 0.8); G.ui.toast(Nearby.mug(), 3.5)]
	if G.fight.busy() and G.flat(pos - G.world.bell.position).length() < 1.9: return ["interact", "Ring the bell for them", func() -> void: ring_bell(); G.fight.cheer_on(p)]      # their match goes on
	if G.flat(pos - G.world.bell.position).length() < 1.9: return ["interact", "Ring the bell for a snowball fight", func() -> void: ring_bell(); ask_fight()]
	if G.flat(pos - G.days.door()).length() < 1.7: return ["interact", "Go inside", G.house.go.bind(p, true), "roll", "Go to bed", hold.bind(p, G.ui.show_bed.bind(resume))]
	for i in G.world.seats.size():
		var s := G.world.seats[i]
		if s.distance_to(pos) < 1.0 and not npcs.any(func(n: Npc) -> bool: return n.act in ["fire", "post"] and n.seat == i) and not G.players.any(func(o: Player) -> bool: return o != p and o.mode == "sit" and o.position.distance_to(s) < 0.5): return ["interact", "Sit by the fire", func() -> void: p.sit_at(s, -s)]
	if G.flat(pos).length() < 1.85 and G.fight.state == "off" and not G.visit.busy(): return ["interact", "Go on cooking" if G.cook.jobs.has("fire") and G.cook.jobs.fire.open() else "Cook over the fire", hold.bind(p, CookPage.open.bind("fire"))]
	var small: Array = G.pets.offer(p); if not small.is_empty() and G.pets.close(p) < 0.7: return small
	if G.cat.can_pet(): return ["interact", G.cat.ask(), G.cat.do_pet] + (G.pets.other(G.cat, p) if G.cat.trust > 1 and G.cat.title != "" else [])
	var u: Array = G.uni.offer(p); if u.is_empty(): u = G.dragon.offer(p)
	if u.is_empty(): u = G.herd.offer(p)
	if not u.is_empty(): return u
	hill = G.peak_game.offer(p, true); if not hill.is_empty(): return hill
	if fr.close_by(): return _talk(fr.close_by())
	# last, because Biscuit is always close by and must not take the key from anything else
	if G.dog.position.distance_to(pos) < 1.35 and G.dog.pet <= 0.0 and G.dog.mode == "follow": return ["interact", "Pet Biscuit", func() -> void: G.dog.do_pet(); p.pack_t = -1.0] + (G.pets.other(G.dog, p) if G.dog.position.distance_to(pos) < 0.9 and G.house.been else Nearby.still(p))
	if not small.is_empty(): return small
	return Nearby.still(p)

func _shop(id: String) -> void: Shelf.who = G.player; G.days.fact("lane", true); G.sfx.ui("bell", -14.0, 1.5); hold(G.player, (Grocer.open if Grocer.has(id) else Shelf.open).bind(id))

func _talk(n: Npc) -> Array:
	G.friends.near[n] = true; if G.goods.posies > 0 and not G.goods.given.has(n.kname): return ["interact", "Give %s a flower" % n.kname, func() -> void: n.hail(); G.player.swing_to(n); n.say(G.goods.give_posy(n), 4.0)]
	return ["interact", "Talk to %s" % n.kname, G.friends.talk.bind(n)]

func _name_uni() -> void: G.uni.offered = true; hold(G.player, G.ui.show_names.bind(resume, true))
func _name_cat() -> void: G.cat.offered = true; hold(G.player, G.ui.show_names.bind(resume))

func _interact() -> void:
	if Desk.of(G.player): G.ui.set_prompt("", ""); G.player.second = false; return      # reading
	var o := options(); G.player.second = o.size() > 5 and o[3] == "roll" and (o[5] as Callable).is_valid()
	if o.is_empty(): G.ui.set_prompt("", "")
	else:
		G.ui.set_prompt(key(o[0]), o[1], key(o[3]) if o.size() > 3 else "", o[4] if o.size() > 3 else "")
		if o[0] == "interact" and o[2].is_valid() and (not bot or drive) and tap("interact"): o[2].call()
		elif o.size() > 3 and o[5].is_valid() and (not bot or drive) and tap(o[3]): o[5].call()
	var p := G.player
	if p.mode == "sit" and p.mug > 0.0 and p.cozy > 2.5: task("cocoa")
	if p.mode == "sit" and House.room(p) != 3: Nearby.sitting(p)
	if p.mode == "sit" and p.cozy > 1.0: p.warm = maxf(p.warm, 45.0)

## The little line in the corner. The first few minutes are in lesson.gd, help on the spot in nearby.gd.
func _tips(p: Player) -> void:
	if p.seat == 0: G.ui.hint.text = "%s  list     %s  pause" % [Keys.of("list", p), Keys.of("menu", p)] if G.house.tv.holder != p else "%s  put the remote down" % Keys.of("menu", p)

func _input(e: InputEvent) -> void:
	if state == "boot": return
	if e is InputEventKey or e is InputEventMouse: _hand = Time.get_ticks_msec()
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F8 and OS.get_environment(Seek.WAY) == "1": Seek.again(false); return
	if not bot and (e is InputEventKey or e is InputEventMouse) and G.party.pages.foreign(e): get_viewport().set_input_as_handled(); return
	if e is InputEventJoypadButton or e is InputEventJoypadMotion:
		if not front(): Seek.behind(e); get_viewport().set_input_as_handled(); return      # Windows shows controller presses to every window, also those behind
		if _stolen and e is InputEventJoypadButton and e.pressed and not headless: DisplayServer.window_move_to_foreground()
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
	if Desk.take(e): get_viewport().set_input_as_handled(); return
	if bot: return
	if G.party.input(e): get_viewport().set_input_as_handled(); return
	if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] and state == "play" and G.house.tv.holder and G.house.tv.holder == G.party.mouse(): G.house.tv.roll(-120.0 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 120.0); return
	if e is InputEventMouseMotion and state == "play" and G.house.tv.holder and G.house.tv.holder == G.party.mouse(): G.house.tv.nudge(e.relative * Vector2(0.00062, 0.0011) * G.cfg.sens); return
	if e is InputEventMouseMotion and state == "play" and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and G.party.mouse(): G.party.mouse().look_input(e.relative * 0.0026 * G.cfg.sens)
	if e.is_action_pressed("menu"):
		if state == "play" and photo: photo = false
		elif state == "play":
			var p := G.party.who(e.device if e is InputEventJoypadButton else Player.KEYS); if G.house.tv.holder and (p == G.house.tv.holder or not G.party.together()): G.house.tv.drop(); get_viewport().set_input_as_handled(); return
			if not Desk.lay(p, Desk.pause): G.party.by = e.device if e is InputEventJoypadButton else Player.KEYS; pause()
		elif G.ui._menu_name == "pause": resume()
		else: G.ui.back()
		get_viewport().set_input_as_handled()
	elif state == "play":
		if e.is_action_pressed("list"): G.ui.list_open = not G.ui.list_open; G.ui.refresh_list(); G.ui.list_p.reset_size()
		elif e.is_action_pressed("photo") and not photo and G.snap.toggle(G.party.who(e.device if e is InputEventJoypadButton or e is InputEventJoypadMotion else Player.KEYS) if G.party.together() else G.players[0]): pass
		elif e.is_action_pressed("photo"): photo = not photo; G.ui.photo_l.who = G.party.who(e.device if e is InputEventJoypadButton or e is InputEventJoypadMotion else Player.KEYS)
	elif e.is_action_pressed("ui_cancel"):
		if G.ui._menu_name == "pause": resume()
		else: G.ui.back()
	elif e.is_pressed() and (e is InputEventJoypadButton or e.is_action("ui_up") or e.is_action("ui_down")) and get_viewport().gui_get_focus_owner() == null: G.ui.focus_first(); get_viewport().set_input_as_handled()
	if e is InputEventKey and e.pressed and not e.echo and (e.keycode == KEY_F11 or (e.keycode == KEY_ENTER and e.alt_pressed)): G.cfg.fullscreen = not G.cfg.fullscreen; apply_cfg(); save_cfg()
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F3: G.cfg.fps = not G.cfg.fps; save_cfg()

func _actions() -> void: acts.assign(Keys.names())      # what each of them is bound to: keys.gd

# ---------------------------------------------------------------- remembering
var _saved_men: Array = []; var _saved_friends := {}; var _saved_cat := {}; var _saved_goods := {}; var _saved_uni := {}; var _saved_dragon := {}; var _saved_herd := {}; var _saved_house := {}; var _saved_pets := {}; var _saved_peak := {}; var _saved_santa := {}; var _saved_visit := {}; var _saved_naughty := {}; var _saved_snap := {}; var _saved_fish := {}; var _saved_places := {}; var _saved_larder := {}; var _saved_cook := {}; var _saved_feast := {}; var _saved_line := {}; var _saved_grocery := {}
var save_path := "user://hollow.cfg"; var store := Store.new()      # how it gets onto the disk and back: store.gd
func save_cfg() -> void: _write()
func save_game() -> void: _write()
func _write() -> void:
	if bot or state == "boot": return
	store.save(save_path, {"settings": G.cfg, "day": {"done": done, "stats": stats, "finale": finale, "men": G.builds.dump(), "days": G.days.dump(), "friends": G.friends.dump(), "goods": G.goods.dump(), "cat": G.cat.dump(), "uni": G.uni.dump(), "dragon": G.dragon.dump(), "herd": G.herd.dump(), "house": G.house.dump(), "pets": G.pets.dump(), "peak": G.peak_game.dump(), "naughty": G.naughty.dump(), "snap": G.snap.dump(), "fish": G.fish.dump(), "places": G.places.dump(), "larder": G.larder.dump(), "cook": G.cook.dump(), "feast": G.feast.dump(), "line": G.line.dump(), "grocery": G.grocery.dump(), "santa": G.santa.dump(), "visit": G.visit.dump()}})
func _load() -> void:
	var c := store.open(save_path)
	if not c.get("settings", {}).has("quality"): # first snow day: guess a sensible picture setting from the kind of graphics card
		var kind := RenderingServer.get_video_adapter_type(); G.cfg.quality = 1 if kind == RenderingDevice.DEVICE_TYPE_INTEGRATED_GPU else (0 if kind == RenderingDevice.DEVICE_TYPE_CPU or RenderingServer.get_rendering_device() == null else 2)
	if c.is_empty(): return
	G.cfg.merge(c.settings, true); var d: Dictionary = c.day
	done = d.get("done", {}); stats = d.get("stats", stats); finale = d.get("finale", false); _saved_men = d.get("men", []); _saved_day = d.get("days", {}); _saved_friends = d.get("friends", {}); _saved_goods = d.get("goods", {}); _saved_cat = d.get("cat", {}); _saved_uni = d.get("uni", {}); _saved_dragon = d.get("dragon", {}); _saved_herd = d.get("herd", {}); _saved_house = d.get("house", {}); _saved_pets = d.get("pets", {}); _saved_peak = d.get("peak", {}); _saved_naughty = d.get("naughty", {}); _saved_snap = d.get("snap", {}); _saved_fish = d.get("fish", {}); _saved_places = d.get("places", {}); _saved_larder = d.get("larder", {}); _saved_cook = d.get("cook", {}); _saved_feast = d.get("feast", {}); _saved_line = d.get("line", {}); _saved_grocery = d.get("grocery", {}); _saved_santa = d.get("santa", {}); _saved_visit = d.get("visit", {})
	if finale and _saved_day.is_empty() and G.cfg.get("time", 0) == 3: G.cfg.time = 0; _saved_day = {"tod": 0.64}      # up to 3.1 the finale left the clock stuck on night
