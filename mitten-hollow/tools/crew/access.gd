extends RefCounted
## Accessibility and controls: what can be measured without a screen, and pictures for what cannot.
## groups: access_text access_keys access_calm access_reading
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

## How big is everything that can be read, and which pages still fit when the writing grows?
func t_access_text() -> void:
	T.fresh(); G.goods.cones = 26; G.cat.met = true; G.cat.trust = 2; for q: Array in Goods.LIST: G.goods.own[q[0]] = true
	T.at(5.5, 7.0, 0.65); await T.sim(0.3); var out: Array = []; var size := {}
	G.ui.set_prompt("E", "Talk to Juniper"); G.ui.toast("Something", 3.0); G.ui.hint.text = "Tab  list     Esc  pause"; G.friends.npc("Bram").say("Cocoa first. Then more cocoa.", 5.0); G.ui.banner("Good morning", "Soft snow", 3.0); G.cfg.fps = true; await T.frames(40)
	_writing(G.ui.hud, "hud", out); _writing(G.ui.root, "all", out); G.cfg.fps = false
	G.ui.fight_hud(true); await T.frames(2); _writing(G.ui.score_p, "score", out); G.ui.fight_hud(false)
	G.main.state = "pause"
	for q: Array in _pages():
		(q[1] as Callable).call(); await T.frames(4); _writing(G.ui.menu, q[0], out); var m := Vector2.ZERO
		for c in G.ui.menu.get_children(): if c is Control and not c.is_queued_for_deletion() and c != G.ui.wipe: m = m.max((c as Control).get_combined_minimum_size())
		size[q[0]] = m
	var hist := {}; for r: Array in out: hist[r[1]] = int(hist.get(r[1], 0)) + 1
	var k := hist.keys(); k.sort(); for x: int in k: print("    SIZE %d px at 720p: %d pieces, e.g. %s" % [x, hist[x], out.filter(func(r: Array) -> bool: return r[1] == x).slice(0, 3).map(func(r: Array) -> String: return "%s \"%s\"" % [r[0], r[3]])])
	for r: Array in out: print("TEXT\t", "\t".join(r.map(func(v: Variant) -> String: return str(v))))
	for p: String in size: print("PAGE\t%s\t%d\t%d\tgrows to %.2f" % [p, size[p].x, size[p].y, minf(1280.0 / size[p].x, 720.0 / size[p].y)])
	var small := out.filter(func(r: Array) -> bool: return r[1] < 20); T.ok(small.is_empty(), "nothing is written smaller than 20 px at 720p (%d of %d are)" % [small.size(), out.size()])
	G.goods.own = {}; G.cfg.game = 0; T.ok(G.cfg.has("text"), "there is a setting for the size of writing"); G.main.to_title()

## Who can play with what they have? And do prompts follow the buttons?
func t_access_keys() -> void:
	T.fresh(); var sets := {
		"keyboard only": func(e: InputEvent) -> bool: return e is InputEventKey,
		"mouse only": func(e: InputEvent) -> bool: return e is InputEventMouseButton,
		"left hand on a controller": func(e: InputEvent) -> bool: return e is InputEventJoypadMotion and e.axis in [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y, JOY_AXIS_TRIGGER_LEFT] or e is InputEventJoypadButton and e.button_index in [JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_LEFT_STICK, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_BACK],
		"right hand on a controller": func(e: InputEvent) -> bool: return e is InputEventJoypadMotion and e.axis in [JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y, JOY_AXIS_TRIGGER_RIGHT] or e is InputEventJoypadButton and e.button_index in [JOY_BUTTON_RIGHT_SHOULDER, JOY_BUTTON_RIGHT_STICK, JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y, JOY_BUTTON_START]}
	for who: String in sets:
		var miss := G.main.acts.filter(func(a: String) -> bool: return a not in ["dash", "list", "photo"] and not InputMap.action_get_events(a).any(sets[who])); T.ok(miss.is_empty(), "%s: %s" % [who, "everything within reach" if miss.is_empty() else "out of reach: " + ", ".join(miss)])
	var worded := G.main.acts.all(func(a: String) -> bool: return InputMap.action_get_events(a).filter(func(e: InputEvent) -> bool: return e is InputEventKey).all(func(e: InputEventKey) -> bool: return e.physical_keycode != 0 and e.keycode == 0)); T.ok(worded, "all keys are told apart by their place, not by their letter")
	# another button for "use": the game obeys, alone and with several players. Do the prompts?
	var was := InputMap.action_get_events("interact"); InputMap.action_erase_events("interact"); var k := InputEventKey.new(); k.device = -1; k.physical_keycode = KEY_K; InputMap.action_add_event("interact", k); var b := InputEventJoypadButton.new(); b.device = -1; b.button_index = JOY_BUTTON_PADDLE1; InputMap.action_add_event("interact", b)
	await T.crew(2); var p := G.players[1]; var on := InputMap.action_get_events("interact@1"); T.ok(on.size() == 1 and on[0] is InputEventJoypadButton and on[0].button_index == JOY_BUTTON_PADDLE1 and on[0].device == p.dev, "a changed button reaches every player's own set (party.claim copies it)"); T.ok(InputMap.action_get_events("interact@0").size() == 1 and InputMap.action_get_events("interact@0")[0].physical_keycode == KEY_K, "and the one with the keyboard")
	G.be(G.players[0]); T.ok(G.main.key("interact") == "K", "the prompt names the changed key (it says %s)" % G.main.key("interact")); G.be(p); T.ok(G.main.key("interact") != "X", "and the changed controller button (it says %s)" % G.main.key("interact")); G.home()
	InputMap.action_erase_events("interact"); for e in was: InputMap.action_add_event("interact", e)
	T.tidy(); await T.frames(3)
	# held buttons
	T.fresh(); G.main.drive = true; p = G.player; T.at(0, 30, 0); await T.sim(0.2)
	for q: Array in [["run", func() -> bool: return p.run], ["crouch", func() -> bool: return p.crouch]]:
		if q[0] == "run": Input.action_press("up")
		Input.action_press(q[0]); await T.sim(0.1); Input.action_release(q[0]); await T.sim(0.3); T.ok((q[1] as Callable).call(), "%s: one tap of the key is enough" % q[0]); Input.action_release("up"); await T.sim(0.2)
	p.ammo = 4; Input.action_press("throw"); await T.sim(0.1); Input.action_release("throw"); await T.sim(0.9); T.ok(p.charge >= 0.9, "throw: a tap can start the wind-up, a second one lets go (charge %.1f)" % p.charge); G.main.drive = false
	T.ok(G.cfg.guests[0].size() > 4 or G.cfg.has("hands"), "everybody has a look speed of their own (now one for the whole sofa, mouse and sticks alike)")
	var dz := InputMap.action_get_deadzone("look_left"); T.ok(G.cfg.has("dead"), "the dead zone can be set (now %.2f for all sticks)" % dz)

## With everything turned off that can be turned off: what still moves the picture?
func t_access_calm() -> void:
	T.fresh(); G.cfg.blur = 0; G.cfg.ink = 0; G.cfg.lens = false; G.cfg.rumble = 0; var p := G.player; T.at(0, 30, 0); await T.sim(0.5); var w := {}
	for q: Array in [["a throw", 0.11], ["a bonk", 0.30], ["a giant snowball close by", 0.28], ["a bump on the sled", 0.40], ["landing the sled", 0.25], ["a big snowman hopping", 0.10]]:
		p.shake = q[1]; var last := p.cam.global_position; var far := 0.0; var n := 0; for i in 60: await T.get_tree().process_frame; far = maxf(far, p.cam.global_position.distance_to(last)); last = p.cam.global_position; n += int(p.shake > 0.0)
		w[q[0]] = "%.3f m a frame at most, %d of 60 frames" % [far, n]; print("    shake after ", q[0], ": ", w[q[0]])
	p.shake = 0.3; var seen := 0.0; var a := p.cam.global_position; for i in 10: await T.get_tree().process_frame; seen = maxf(seen, p.cam.global_position.distance_to(a)); a = p.cam.global_position
	T.ok(seen < 0.002, "with blur, ink and lens off the camera is still after a bonk (%.3f m from one frame to the next)" % seen)
	var fov := [90.0, 0.0]; p.shake = 0.0; T.at(4.0, -52.0, PI); G.main.sled.mount(p); for i in 420: await T.get_tree().process_frame; fov[0] = minf(fov[0], p.cam.fov); fov[1] = maxf(fov[1], p.cam.fov)
	T.ok(fov[1] - fov[0] < 3.0, "the sled leaves the angle of view alone (%.0f to %.0f degrees)" % fov); if p.sled: p.sled.dismount()
	G.cfg.blur = 1; G.cfg.ink = 1; G.cfg.lens = true; G.cfg.rumble = 1; G.main.to_title(); T.ok(["calm", "motion", "shake"].any(func(k: String) -> bool: return G.cfg.has(k)), "one switch calms it all")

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
		var t := 1.9 + s.length() * 0.058; var words := s.split(" ", false).size(); rate.append(s.length() / t); wpm.append(words * 60.0 / t); for k: int in late: if words * 60.0 / t > k: late[k] += 1
	rate.sort(); wpm.sort(); var n := all.size()
	print("    %d lines, %d to %d letters. Letters a second: middle %.1f, fastest %.1f. Words a minute: middle %.0f, nine in ten below %.0f, fastest %.0f" % [n, all.map(func(s: String) -> int: return s.length()).min(), all.map(func(s: String) -> int: return s.length()).max(), rate[n / 2], rate[-1], wpm[n / 2], wpm[int(n * 0.9)], wpm[-1]])
	for k: int in late: print("    too quick for somebody who reads %d words a minute: %d of %d (%.0f%%)" % [k, late[k], n, 100.0 * late[k] / n])
	T.ok(late[110] * 10 < n, "nine lines in ten can be read at 110 words a minute")
	T.fresh(); var x: Npc = G.friends.npc("Pip"); x.act = "idle"; x.act_t = 99.0; x.mode = "free"; x.position = G.world.at(3.0, 9.0); x.goal = x.position; T.at(3.3, 10.6, 0.12, -0.1); G.friends.st.Pip = {"i": 0, "s": "open", "day": 0, "v": 0}; await T.sim(0.3); G.friends.talk(x); var k0 := G.friends.k; var secs := 0.0
	while G.friends.who and secs < 30.0: await T.sim(0.1); secs += 0.1; if G.friends.k != k0: k0 = G.friends.k
	T.ok(secs > 29.0, "a talk waits for you: nobody pressed anything, and it was over after %.1f s" % secs); T.ok("text_pace" in G.cfg, "there is a setting for how long words stay")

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
