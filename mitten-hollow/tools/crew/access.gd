extends RefCounted
## Accessibility and controls: what can be measured without a screen, and pictures for what cannot.
## groups: access_text access_keys access_page access_calm access_reading
var T: Node

func _pages() -> Array:
	var ui := G.ui; var back: Callable = ui.show_title; var o: Array = [["title", ui.show_title], ["pause", ui.show_pause], ["settings", ui.show_settings.bind(back)], ["controls", ui.show_controls.bind(back)], ["wardrobe", ui.show_wardrobe], ["bed", ui.show_bed.bind(back)], ["diary", ui.show_diary.bind(back)], ["friends", ui.show_friends.bind(back)],
		["names", ui.show_names.bind(back)], ["together", ui.show_together.bind(back)], ["words", ui.show_words.bind(back)], ["things", func() -> void: Shelf.who = G.player; Shelf.things(back)], ["book", func() -> void: Shelf.read(0, back)]]
	for i in 3: o.append(["fight%d" % i, func() -> void: G.cfg.game = i; ui.show_fight(back)])
	for id: String in Goods.SHOP: o.append(["shop:" + id, func() -> void: Shelf.who = G.player; Shelf.open(id)])
	return o
func _writing(root: Node, page: String, out: Array) -> void:
	for c: Control in root.find_children("*", "Control", true, false):
		if c.is_queued_for_deletion() or not (c is Label or c is Button) or not c.is_visible_in_tree(): continue
		var s: String = c.text; if s.strip_edges() == "": continue
		out.append([page, c.get_theme_font_size("font_size"), c.get_theme_font("font").get_font_name() if c.get_theme_font("font") else "?", s.replace("\n", " / ").substr(0, 60), c.get_theme_color("font_color").to_html()])

static func _lum(c: Color) -> float: var l := c.srgb_to_linear(); return 0.2126 * l.r + 0.7152 * l.g + 0.0722 * l.b
static func _ratio(a: Color, b: Color) -> float: var x := _lum(a); var y := _lum(b); return (maxf(x, y) + 0.05) / (minf(x, y) + 0.05)
func _show(q: Array) -> void: (q[1] as Callable).call(); await T.frames(4)

## Every page fits, nothing got smaller, what is picked shows on every colour, and nothing is told by colour alone.
func t_access_text() -> void:
	T.fresh(); G.goods.cones = 26; G.cat.met = true; G.cat.trust = 2; G.uni.met = true; for q: Array in Goods.LIST: G.goods.own[q[0]] = true
	for i in 14: Said.keep(["Pip", "Bram", "Wren"][i % 3], "Know what's at the top of Big Hill? Me neither! I mean... I forgot.")
	T.at(5.5, 7.0, 0.65); await T.sim(0.3); var out: Array = []; var big := []; var ui := G.ui; G.main.state = "pause"; var back: Callable = ui.show_title
	var pages := _pages() + [["settings2", ui.show_settings.bind(back, 1)], ["buttons:k", Buttons.open.bind(back, "k")], ["buttons:p", Buttons.open.bind(back, "p")], ["said", Said.page.bind(back)]]
	for q: Array in pages:
		await _show(q); _writing(ui.menu, q[0], out)
		for c in ui.menu.get_children():
			if not c is Control or c.is_queued_for_deletion() or c == ui.wipe: continue
			var m: Vector2 = (c as Control).get_combined_minimum_size(); if q[0] in ["settings", "settings2", "buttons:k", "buttons:p", "said", "controls", "wardrobe", "diary"]: print("    %s: %d x %d" % [q[0], m.x, m.y])
			if m.x > 1280.0 or m.y > 712.0: big.append("%s %s" % [q[0], m])
	T.ok(big.is_empty(), "all %d pages fit the screen %s" % [pages.size(), big]); var small := out.filter(func(r: Array) -> bool: return r[1] < 16); T.ok(small.is_empty() and out.size() > 300, "nothing on them is smaller than it was (%d pieces) %s" % [out.size(), small.slice(0, 3)])
	# the frame round what is picked
	var b: Button = ui.button("x", Callable()); var im := (b.get_theme_stylebox("focus") as StyleBoxTexture).texture.get_image(); var line: Array[Color] = []; for x in im.get_width() / 2: var c := im.get_pixel(x, im.get_height() / 2); if c.a > 0.5 and (line.is_empty() or line[-1] != c): line.append(c)
	b.free(); var worst := INF; var where := ""
	for c: Color in [UI.PAPER, Color("fdf1dd"), Color("ffe9c9"), UI.ROSE, UI.INK, UI.PINE, UI.SKY, Color("e4eaf5"), Color("3c4a78"), Color("20264a"), Color.WHITE] + G.COATS + G.SCARVES:
		var best := 0.0; for l in line: best = maxf(best, _ratio(l, c))
		if best < worst: worst = best; where = c.to_html(false)
	T.ok(worst >= 3.0, "the focus frame stands out on every colour: %.1f to 1 at worst, on #%s" % [worst, where])
	# told by more than colour
	for i in 3: G.cfg.game = i; await _show(["", ui.show_fight.bind(back)]); var on := range(3).filter(func(k: int) -> bool: return (ui.menu.find_child("Game%d" % k, true, false) as Button).icon != null); T.ok(on == [i], "the chosen game has a tick (%s)" % Fight.GAMES[i])
	G.cfg.game = 0; G.cfg.coat = 3; G.cfg.scarf = 1; await _show(["", ui.show_wardrobe]); T.ok("Coat: Blue" in T._texts() and "Scarf: Red" in T._texts(), "coats and scarves have names"); var sw := ui.menu.find_children("*", "Button", true, false).filter(func(x: Button) -> bool: return x.custom_minimum_size == Vector2(38, 38)); T.ok(sw.filter(func(x: Button) -> bool: return x.icon != null).size() == 2, "what you wear has a tick"); (sw[4] as Button).focus_entered.emit(); T.ok("Coat: Plum" in T._texts(), "and looking at another one tells you which it is"); T.ok(sw.all(func(x: Button) -> bool: return x.accessibility_name != ""), "a screen reader has something to say about each")
	G.cfg.coat = 0; G.cfg.scarf = 0; G.goods.own = {}; Said.lines = []; G.main.dress_player(); G.party.shut(); G.main.to_title()

## The buttons: defaults as they always were, a keyboard is enough, and every single one can be changed, for one and for four, and through a save.
const OLD := {"up": ["W", "Up arrow", "a1-"], "down": ["S", "Down arrow", "a1+"], "left": ["A", "Arrow left", "a0-"], "right": ["D", "Arrow right", "a0+"], "throw": ["m1", "", "a5+"], "pack": ["m2", "R", "a4+"], "run": ["Shift", "", "b9"], "crouch": ["Ctrl", "C", "b1"], "jump": ["Space", "", "b0"], "interact": ["E", "", "b2"], "roll": ["F", "", "b3"], "wall": ["Q", "", "b10"], "angel": ["X", "", "b12"], "list": ["Tab", "", "b11"], "photo": ["H", "", "b14"], "menu": ["Esc", "", "b6"], "dash": ["", "", "b7"]}
func _fire(s: String, down: bool, dev: int) -> void: # as if somebody pressed exactly that
	var e := Keys.event(s); if e is InputEventKey: e.pressed = down; e.device = 0
	elif e is InputEventMouseButton: e.pressed = down; e.device = 0
	elif e is InputEventJoypadButton: e.pressed = down; e.device = dev
	else: e.axis_value = e.axis_value if down else 0.0; e.device = dev
	Input.parse_input_event(e); await T.frames(2)
## Everything moves on by one place: each action gets the button of another one.
func _shuffled(kind: String) -> void:
	var all := Keys.names().filter(func(a: String) -> bool: return a != "menu"); var fresh := ["k84"] if kind == "k" else ["b8"]; var was := all.map(func(a: String) -> String: return Keys.map[a][kind][0]); var o: Dictionary = G.cfg.keys.duplicate(true)
	for i in all.size():
		var s: String = was[(i + 5) % all.size()]; if s == "": s = fresh[0]
		if not o.has(all[i]): o[all[i]] = {}
		o[all[i]][kind] = [s, ""]
	G.cfg.keys = o; Keys.apply()
func _hits(kind: String, who: Array) -> Array: # which actions do not answer to their own button, or answer for the wrong person
	var bad := []
	for a: String in Keys.names(): for i: int in who:
		var p := G.players[i]; var s: String = Keys.map[a][kind][0]; if s == "": continue
		await _fire(s, true, p.dev if p.dev >= 0 else 0); if not p.on(a): bad.append("%s for %d" % [a, i])
		for q in G.players: if q != p and q.on(a): bad.append("%s went to %d as well" % [a, q.seat])
		for b: String in Keys.names(): if b != a and p.on(b): bad.append("%s also does %s" % [a, b])
		await _fire(s, false, p.dev if p.dev >= 0 else 0); if p.on(a): bad.append("%s hangs" % a)
	return bad
func t_access_keys() -> void:
	T.fresh(); G.cfg.keys = {}; Keys.apply(); var off := []
	for a: String in OLD: var k: Array = Keys.map[a].k; if [Keys.name_of(k[0]) if not k[0].begins_with("m") else k[0], Keys.name_of(k[1]) if a != "throw" else "", Keys.map[a].p[0]] != OLD[a]: off.append([a, Keys.map[a]])
	T.ok(off.is_empty(), "every button is where it always was %s" % [off]); var miss := Keys.names().filter(func(a: String) -> bool: return a != "dash" and not Keys.map[a].k.any(func(s: String) -> bool: return s.begins_with("k"))); T.ok(miss.is_empty(), "a keyboard is enough for everything %s" % [miss])
	for kind: String in ["k", "p"]: for a: String in Keys.names(): if Keys.map[a][kind][0] == "" and a != "dash": T.ok(false, "%s has no button (%s)" % [a, kind])
	# look and throw with nothing but keys: a tap is a small step, holding turns
	G.main.drive = true; var p := G.player; T.at(0, 30, 0.0); await T.sim(0.2); var y := p.cam_yaw; await _fire("k%d" % KEY_L, true, 0); await T.sim(0.1); await _fire("k%d" % KEY_L, false, 0); var tap := rad_to_deg(y - p.cam_yaw); y = p.cam_yaw; await _fire("k%d" % KEY_L, true, 0); await T.sim(1.0); await _fire("k%d" % KEY_L, false, 0); var held := rad_to_deg(y - p.cam_yaw)
	T.ok(tap > 0.5 and tap < 8.0 and held > 60.0, "a tap turns %.1f degrees, a second of holding %.0f" % [tap, held]); p.ammo = 3; await _fire("k%d" % KEY_SEMICOLON, true, 0); await T.sim(0.5); var up := p.charge; await _fire("k%d" % KEY_SEMICOLON, false, 0); await T.sim(0.1); T.ok(up > 0.5 and p.ammo == 2, "and a key throws"); G.main.drive = false
	# another keyboard
	Keys.layout = {KEY_W: KEY_Z, KEY_A: KEY_Q, KEY_Q: KEY_A, KEY_SEMICOLON: KEY_M}; Keys._caps = {}; T.ok(Keys.walk(p) == "Z Q S D" and Keys.of("wall", p) == "A" and "Z Q S D" in Keys.said("walk", "k"), "on a French keyboard you walk with %s, and %s builds a wall" % [Keys.walk(p), Keys.of("wall", p)]); G.ui.show_controls(G.ui.show_title); await T.frames(2); T.ok("Z Q S D" in T._texts() and "W A S D" not in T._texts(), "the Controls page says so, too"); Keys.layout = {}; Keys._caps = {}
	# every one of them, changed
	for n: int in [1, 4]:
		G.cfg.keys = {}; Keys.apply()
		if n > 1: await T.crew(n)
		if n == 1: T.fresh(); G.main.using_pad = false
		G.main.state = "pause"; for kind: String in ["k", "p"]: _shuffled(kind)
		var moved := Keys.names().filter(func(a: String) -> bool: return Keys.map[a].k[0] != Keys.first(a, "k")[0] and Keys.map[a].p[0] != Keys.first(a, "p")[0]); T.ok(moved.size() == Keys.names().size() - 1, "%d player(s): %d of %d actions have another button on both, only the way out stays" % [n, moved.size(), Keys.names().size()])
		var bad := await _hits("k", [0]) + await _hits("p", range(1, n) if n > 1 else [0]); T.ok(bad.is_empty(), "and each does its own thing, for the one who pressed it %s" % [bad.slice(0, 6)])
		var q := G.players[-1]; G.be(q); var was: bool = G.main.using_pad; G.main.using_pad = n == 1; T.ok(G.main.key("interact") == Keys.name_of(Keys.map.interact.p[0]) and G.main.key("interact") != "X", "the prompt says %s" % G.main.key("interact")); G.main.using_pad = false; G.be(G.players[0]); T.ok(G.main.key("interact") == Keys.name_of(Keys.map.interact.k[0]) and G.main.key("interact") != "E", "and %s for the keyboard" % G.main.key("interact")); G.main.using_pad = was; G.home(); if n > 1: T.tidy()
		await T.frames(2)
	# to disk and back
	var m := G.main; T._hands(); var want := Keys.map.duplicate(true); m.save_cfg(); G.cfg.keys = {}; Keys.apply(); T.ok(Keys.map.interact.k[0] == "k%d" % KEY_E, "forgotten"); m._load(); Keys.apply(); T.ok(Keys.map == want, "and back from the save, all of them")
	var odd := 0
	for x: Variant in ["rubbish", 7, [], {"interact": 3}, {"interact": {"k": ["k69"]}}, {"interact": {"k": ["", ""]}}, {"interact": {"k": ["k-4", "zz"]}}, {"interact": {"k": ["k32", ""]}}, {"menu": {"k": ["k80", ""]}}, {"menu": {"p": ["b6", "b0"]}}, {"roll": {"p": ["a99+", ""]}}, {"nobody": {"k": ["k69", ""]}}, {"interact": {"k": ["k999999999999999999999", ""]}}]:
		G.cfg.keys = x; Keys.apply(); odd += int(Keys.sound("k") and Keys.sound("p") and Keys.map.interact.k[0] != "" and Keys.map.menu.k[0] == "k%d" % KEY_ESCAPE and InputMap.action_get_events("interact").size() >= 2)
	T.ok(odd == 13, "a broken settings file never takes a button away (%d of 13)" % odd); G.cfg.keys = {}; Keys.apply(); T._hands_off(); m.to_title()

## Only with a window and a French keyboard: xvfb-run, setxkbmap fr, --test=access_french
func t_access_french() -> void: T.fresh(); await T.frames(10); T.ok(DisplayServer.get_name() != "headless" and Keys.walk() == "Z Q S D" and Keys.of("wall") == "A" and Keys.of("interact") == "E", "the system says %s: walk with %s, wall with %s, throw with %s" % [DisplayServer.keyboard_get_layout_language(0), Keys.walk(), Keys.of("wall"), Keys.all("throw", "k")])

## The page itself, with nothing but a controller, and then with nothing but a keyboard.
func t_access_page() -> void:
	T.fresh(); T._hands(); var m := G.main; m.to_title(); await T.frames(3); T.dev = 0; await T.press(JOY_BUTTON_DPAD_DOWN); Buttons.open(G.ui.show_title); await T.frames(4); var me := func() -> Buttons: var l := G.ui.menu.find_children("*", "Buttons", true, false).filter(func(x: Node) -> bool: return not x.is_queued_for_deletion()); return l[0]
	var go := func(a: String, k: int) -> void: ((me.call() as Buttons)._find(a, k) as Button).grab_focus()
	T.ok(G.ui._menu_name == "buttons" and me.call().kind == "p", "a controller sees its own buttons first")
	go.call("wall", 0); await T.press(JOY_BUTTON_A); await T.wait(0.1); T.ok(me.call().waiting() and "Build a snow wall" in me.call().note.text, "A on a row waits: %s" % me.call().note.text)
	await T.press(JOY_BUTTON_PADDLE1); T.ok(Keys.map.wall.p[0] == "b16" and not me.call().waiting() and T._lit() == "Paddle 1", "the next button is the new one (%s)" % T._lit()); var c := ConfigFile.new(); c.load(m.save_path); T.ok((c.get_value("settings", "keys", {}) as Dictionary).has("wall"), "saved at once")
	await T.press(JOY_BUTTON_A); await T.wait(0.1); await T.press(JOY_BUTTON_X); T.ok(Keys.map.wall.p[0] == "b16" and me.call().waiting() and "Talk" in me.call().note.text, "one that has a job is not just taken: %s" % me.call().note.text); await T.press(JOY_BUTTON_X); T.ok(Keys.map.wall.p[0] == "b2" and Keys.map.interact.p[0] == "b16", "pressed again, the two swap: %s" % me.call().note.text)
	await T.press(JOY_BUTTON_A); await T.wait(0.1); T._ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await T.frames(3); T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await T.frames(3); T.ok("Throw" in me.call().note.text and me.call().waiting(), "a trigger counts as well"); await T.press(JOY_BUTTON_START); T.ok(not me.call().waiting() and Keys.map.wall.p[0] == "b2" and G.ui._menu_name == "buttons", "Menu: never mind")
	go.call("menu", 1); await T.press(JOY_BUTTON_A); await T.wait(0.1); await T.press(JOY_BUTTON_A); T.ok(Keys.map.menu.p[1] == "" and "menus need" in me.call().note.text, "the pause button cannot take what the menus need: %s" % me.call().note.text); await T.press(JOY_BUTTON_START)
	go.call("list", 1); await T.press(JOY_BUTTON_A); await T.wait(0.1); await T.press(JOY_BUTTON_BACK); T.ok(Keys.map.list.p == ["b11", ""], "the second one can be taken off"); go.call("list", 1); await T.press(JOY_BUTTON_A); await T.wait(0.1); await T.press(JOY_BUTTON_DPAD_DOWN); T.ok("only" in me.call().note.text or "all there is" in me.call().note.text, "but nobody loses their only one: %s" % me.call().note.text); await T.press(JOY_BUTTON_START)
	await T.press(JOY_BUTTON_B); T.ok(G.ui._menu_name == "title", "B leads back"); 
	m.start_play(); await T.sim(0.3); T.ok(Keys.of("interact") == "Paddle 1", "in the game the prompt will say %s" % Keys.of("interact")); await T.press(JOY_BUTTON_START); T.ok(m.state == "pause", "Menu pauses, whatever you changed"); await T.press(JOY_BUTTON_A); T.ok(m.state == "play", "and A goes on")
	m.pause(); Buttons.open(G.ui.show_pause, "p"); await T.frames(4); var r: Button; for b: Button in G.ui.menu.find_children("*", "Button", true, false): if b.text == "As it was at first" and not b.is_queued_for_deletion(): r = b
	r.grab_focus(); await T.press(JOY_BUTTON_A); T.ok(Keys.map.wall.p[0] == "b2", "one press only asks (%s)" % T._lit()); await T.press(JOY_BUTTON_A); T.ok(Keys.map.wall.p[0] == "b10" and Keys.map.interact.p[0] == "b2" and G.cfg.keys.is_empty(), "the second puts everything back")
	# keyboard
	var tap := func(k: Key) -> void: T.key(k, true); await T.frames(2); T.key(k, false); await T.frames(3)
	Buttons.open(G.ui.show_pause, "k"); await T.frames(4); go.call("interact", 0); await tap.call(KEY_ENTER); await T.wait(0.1); T.ok(me.call().waiting(), "Enter on a row waits"); await tap.call(KEY_T); T.ok(Keys.map.interact.k[0] == "k%d" % KEY_T and Keys.of("interact", G.player) == "T", "T it is")
	await tap.call(KEY_ENTER); await T.wait(0.1); await tap.call(KEY_ESCAPE); T.ok(not me.call().waiting() and G.ui._menu_name == "buttons", "Esc leaves it"); await tap.call(KEY_ENTER); await T.wait(0.1); await tap.call(KEY_F11); T.ok(me.call().waiting() and Keys.map.interact.k[0] == "k%d" % KEY_T, "F11 keeps its job: %s" % me.call().note.text); await tap.call(KEY_ESCAPE); await tap.call(KEY_ESCAPE); T.ok(G.ui._menu_name == "pause", "Esc again goes back (%s)" % G.ui._menu_name)
	G.cfg.keys = {}; Keys.apply(); m.resume(); T._hands_off(); m.to_title()

## One switch, and the picture holds still.
func t_access_calm() -> void:
	T.fresh(); G.cfg.calm = false; var p := G.player; G.main.photo = false; T.at(0, 30, 0); await T.sim(0.5); var jump := func(s: float) -> float:
		p.shake = s; var last := p.cam.global_position; var far := 0.0; for i in 20: await T.get_tree().process_frame; far = maxf(far, p.cam.global_position.distance_to(last)); last = p.cam.global_position
		p.shake = 0.0; return far
	var ride := func() -> float:
		var f := [90.0, 0.0]; T.at(4.0, -52.0, PI); G.main.sled.mount(p); await T.frames(2); for i in 300: await T.get_tree().process_frame; f[0] = minf(f[0], p.cam.fov); f[1] = maxf(f[1], p.cam.fov)
		if p.sled: p.sled.dismount()
		return f[1] - f[0]
	var a: float = await jump.call(0.3); T.ok(a > 0.02, "as always: a bonk shakes the picture (%.3f m)" % a); var za: float = await ride.call(); T.ok(za > 8.0, "and the sled widens it (%.0f degrees)" % za)
	G.cfg.calm = true; T.at(0, 30, 0); await T.sim(3.0); var b: float = await jump.call(0.4); T.ok(b < 0.002, "calm: no shake (%.4f m)" % b); var zb: float = await ride.call(); T.ok(zb < 0.01, "calm: the angle of view stays (%.2f degrees)" % zb)
	T.at(0, 30, 0); G.main.state = "play"; G.ink.fight = 1.0; p.charge = 1.0; var lines := G.ink.rush(p); G.cfg.calm = false; var lines2 := G.ink.rush(p); p.charge = -1.0; T.ok(lines == 0.0 and lines2 > 0.5, "calm: no speed lines (%.1f, otherwise %.1f)" % [lines, lines2])
	for on: bool in [false, true]:
		G.cfg.calm = on; G.ink.fight = 1.0; G.balls.clear(); G.balls.spawn(null, G.world.at(0, 24) + Vector3.UP * 2.0, Vector3(0, 6, -14)); for i in 8: G.ink.fight = 1.0; await T.get_tree().physics_frame
		var n := G.ink._streaks.filter(func(m: MeshInstance3D) -> bool: return m.visible).size(); T.ok(n == 0 if on else n > 0, "%s: %d streaks behind a snowball" % ["calm" if on else "as always", n])
	G.ink.fight = 0.0; G.cfg.calm = false; var fancy: float = 0.0
	for on: bool in [false, true]:
		G.cfg.calm = on; G.near.show = 0.0; p.mode = "free"; p.vel = Vector3.ZERO; for i in 120: p.idle = 30.0; await T.get_tree().process_frame
		if on: T.ok(G.near.show < 0.01 and not G.near.boughs[0].visible, "calm: no boughs in front")
		else: fancy = G.near.show; T.ok(fancy > 0.5, "as always: boughs lean in when you stand still (%.1f)" % fancy)
	G.cfg.calm = false; G.main.to_title()

## Every line a friend can say in a talk: how long it stays, and how fast you would have to read.
func t_access_reading() -> void:
	var all: Array[String] = []; var clean := func(s: String) -> String: return s.substr(2) if s.substr(1, 1) == " " and s.substr(0, 1) in "!~>" else s
	var walk := func(x: Variant, me: Callable) -> void:
		if x is String: all.append(clean.call(x))
		elif x is Array: for y: Variant in x: me.call(y, me)
	for n: String in Friends.STORY: for c: Dictionary in Friends.STORY[n]: for k: String in ["say", "told", "kept"]: if c.has(k): walk.call(c[k], walk)
	for src: Dictionary in [Friends.MEM, Friends.CHAT, Friends.CAT, Friends.CAT_NAMED, Friends.CAT_MINE, Friends.AFTER]:
		for n: String in src: walk.call((src[n] as Dictionary).values() if src[n] is Dictionary else src[n], walk)
	var rate: Array[float] = []; var wpm: Array[float] = []; var late := {90: 0, 110: 0, 130: 0, 160: 0}
	for s in all:
		var t := Friends.stay(s); var words := s.split(" ", false).size(); rate.append(s.length() / t); wpm.append(words * 60.0 / t); for k: int in late: if words * 60.0 / t > k: late[k] += 1
	rate.sort(); wpm.sort(); var n := all.size()
	print("    %d lines, %d to %d letters. Letters a second: middle %.1f, fastest %.1f. Words a minute: middle %.0f, nine in ten below %.0f, fastest %.0f" % [n, all.map(func(s: String) -> int: return s.length()).min(), all.map(func(s: String) -> int: return s.length()).max(), rate[n / 2], rate[-1], wpm[n / 2], wpm[int(n * 0.9)], wpm[-1]])
	for k: int in late: print("    too quick for somebody who reads %d words a minute: %d of %d (%.0f%%)" % [k, late[k], n, 100.0 * late[k] / n])
	T.ok(late[130] * 20 < n, "fewer than one line in twenty is too quick at 130 words a minute (%d of %d)" % [late[130], n]); G.cfg.talk = 0; T.ok(all.all(func(q: String) -> bool: return is_equal_approx(Friends.stay(q), 1.9 + q.length() * 0.058)), "Quick is as it was"); var last := 0.0
	for k in 3:
		G.cfg.talk = k; var sum := 0.0; for q in all: sum += Friends.stay(q)
		T.ok(sum > last * 1.02, "setting %d: %.1f s a line" % [k, sum / n]); last = sum
	for k: int in [1, 3]:
		T.fresh(); G.cfg.talk = k; Said.lines = []; var x: Npc = G.friends.npc("Pip"); x.act = "idle"; x.act_t = 999.0; x.mode = "free"; x.hello = 99.0; x.position = G.world.at(3.0, 9.0); x.goal = x.position; G.dog.position = G.world.at(20, 20); T.at(3.3, 10.6, 0.12, -0.1); G.friends.st.Pip = {"i": 0, "s": "open", "day": 0, "v": 0}; await T.sim(0.3); G.friends.talk(x); var secs := 0.0
		if k == 1: # leave it alone, and it runs through by itself, with time to read
			while G.friends.who and secs < 60.0: await T.sim(0.1); secs += 0.1
			T.ok(secs > 12.8 and secs < 25.0, "a talk of three lines takes %.1f s if you just listen" % secs); T.ok(Said.lines.size() == 3 and Said.lines[2][0] == "Pip", "and all three can be read again")
			Said.page(G.ui.show_title); await T.frames(3); T.ok("EVERYTHING" in T._texts(), "on a page of their own"); G.ui.close(); continue
		await T.sim(40.0); await T.frames(2); T.ok(G.friends.who == x and G.friends.k == 0 and G.ui.bubbles.has(x) and G.ui.bubbles[x].p.modulate.a > 0.9, "Until I press: after 40 s the first line is still there"); var says := []
		for i in 3: var o: Array = G.main.options(); says.append(o[1]); o[2].call(); await T.sim(0.6); await T.frames(2)
		T.ok(says == ["Go on", "Go on", "All right"] and G.friends.who == null and G.friends.st.Pip.i == 1, "you turn the lines, and the last one, too %s" % [says]); await T.sim(1.0); await T.frames(2); T.ok(not G.ui.bubbles.has(x), "then the words go"); G.friends.talk(x); T.at(3.3, 24.0, 0.0); await T.sim(0.5); T.ok(G.friends.who == null, "walking off ends it, too")
	G.cfg.talk = 1; Said.lines = []; G.main.to_title()

## What reaches somebody who cannot hear? In a real match: how often does a snowball come from where you are not looking?
func t_access_words() -> void:
	T.fresh(); G.cfg.game = 0; var n := 0; var blind := 0; var seen := {}; var p := G.player; var secs := 0.0; var spawned := 0; var behind := 0; var known := {}
	for game: int in [0, 2]:
		G.cfg.game = game; G.main.start_fight(); await T.sim(4.0); p.position = p.position; var i := 0
		while G.fight.state in ["play", "rest", "count"] and i < 60 * 50:
			await T.get_tree().physics_frame; i += 1; secs += 1.0 / 60.0; if game == 0: G.fight.score = [0, 0]
			var t := G.balls.coming(p); if t < 0.75: for b in G.balls.live:
				if b.team == p.team or b.team < 0 or seen.has(b.get_instance_id()): continue
				var f := G.flat(b.v); if absf(G.flat(p.position - b.p).dot(f) / maxf(1.0, f.length_squared()) - t) > 0.02: continue
				seen[b.get_instance_id()] = 1; n += 1; blind += int(not p.cam.is_position_in_frustum(b.p))
			if G.fight.waves: for h in G.fight.waves.all: if not known.has(h): known[h] = 1; spawned += 1; behind += int(not p.cam.is_position_in_frustum(h.position + Vector3.UP * 0.5))
		G.fight.leave(); G.balls.clear(); seen = {}
	print("    %.0f s of play, standing still: %d snowballs about to hit, %d of them from outside the picture. %d snowmen came, %d outside the picture" % [secs, n, blind, spawned, behind])
	T.ok(n >= 20, "enough snowballs to say anything about (%d; under 20 this run proves nothing)" % n)

# ---------------------------------------------------------------- pictures
func _still() -> void: Engine.time_scale = 0.001; T._cap(true)
func _hud_(tod: float, time: int, z := Vector4(5.5, 7.0, 0.65, -0.16)) -> void:
	T.fresh(); G.cfg.time = time; G.world.set_time(tod); T.at(z.x, z.y, z.z, z.w); G.player.charge = -1.0; G.ui.hint.visible = true; await T.wait(1.0); G.ui.toast("Hold right click to pack more snow into your mittens", 60.0); await T.wait(0.4)
func s_access_day() -> void: await _hud_(0.06, 0)
func s_access_noon() -> void: await _hud_(0.10, 0, Vector4(-20.0, 34.0, 2.6, -0.35))
func s_access_night() -> void: await _hud_(0.64, 3)
func s_access_nightsnow() -> void: await _hud_(0.64, 3, Vector4(-20.0, 34.0, 2.6, -0.35))
func s_access_wind() -> void: T.fresh(); G.world.set_time(0.10); T.at(-20.0, 34.0, 2.6, -0.30); var p := G.player; p.ammo = 4; await T.wait(0.8); p.charge = 0.7; p.face = p.cam_yaw; await T.sim(0.1); _still(); p.charge = 0.7; await T.frames(2)
func s_access_gold() -> void: await s_access_wind(); G.player.charge = 1.0; G.player.full = 0.05; await T.frames(2)
## Two seconds of a full wind-up in a fight, then a bonk: every picture is kept, to measure what flickers. Run with --fixed-fps 30.
func _film(name: String, tod: float, time: int) -> void:
	T.fresh(); G.cfg.game = 0; G.cfg.time = time; G.world.set_time(tod); G.fight.begin(); await T.sim(4.5); G.fight._drop = 999.0; G.ui.big_l.visible = false
	var p := G.player; T.at(World.ARENA.x - 6.0, World.ARENA.y + 4.0, -PI / 2, -0.12); G.fight.time = 60.0; p.ammo = 4; await T.sim(0.6); T._cap(false)
	for i in 66:
		p.safe = 9.0 if i != 40 else 0.0; p.ammo = 4; G.fight.score = [0, 0]
		if i < 38: p.charge = 1.0; p.face = p.cam_yaw; p.full = 1.0
		if i == 40: p.bonk(Vector3(-1, 0, 0))
		await RenderingServer.frame_post_draw; T.get_viewport().get_texture().get_image().save_png(T.out.path_join("%s_%02d.png" % [name, i])); await T.get_tree().process_frame
	T._cap(true); G.fight.leave(); G.cfg.time = 0
func s_faccess() -> void: await _film("fday", 0.10, 0); await _film("fnight", 0.64, 3)
## Every page this file is about, once with a mouse and once with a controller in hand. No 3D behind them, so this is quick.
func s_faccesspages() -> void:
	T.fresh(); G.main.state = "pause"; for q: Array in [["Pip", "Know what's at the top of Big Hill?"], ["Pip", "Me neither! I mean... I forgot."], ["Bram", "Taste this. No, wait. Don't. It's not ready."], ["Otis", "If you find one, keep it. Cold hands are worse than lost mittens."]]: Said.keep(q[0], q[1])
	var ui := G.ui; var back: Callable = ui.show_pause
	for pad: bool in [false, true]:
		G.main.using_pad = pad
		for q: Array in [["set", ui.show_settings.bind(back)], ["play", ui.show_settings.bind(back, 1)], ["btn", Buttons.open.bind(back)], ["ctl", ui.show_controls.bind(back)], ["said", Said.page.bind(back)], ["coat", ui.show_wardrobe.bind("coat")], ["fight", ui.show_fight.bind(back)], ["diary", ui.show_diary.bind(back)]]:
			G.cfg.game = 1; (q[1] as Callable).call(); await T.frames(5); await T.snap("ap_%s_%s" % [q[0], "pad" if pad else "mouse"])
	G.main.using_pad = true; Buttons.open(back, "p"); await T.frames(4); for b: Buttons in ui.menu.find_children("*", "Buttons", true, false): if not b.is_queued_for_deletion(): b._pick("wall", 0); b._take("b2")
	await T.frames(3); await T.snap("ap_swap_pad")
