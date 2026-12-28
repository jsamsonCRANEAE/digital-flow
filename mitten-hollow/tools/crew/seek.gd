extends RefCounted
## The fourth place on the sofa: everybody who picks something up gets in, and whoever does not is told why.
## groups: seek_keys,seek_trigger seek_invite,seek_page seek_four seek_skin
var T: Node

func devs() -> Array: return G.players.map(func(p: Player) -> int: return p.dev)
## n controllers and nobody at the keyboard.
func pads(n: int) -> void: T.fresh(); T._hands(); G.cfg.hands = []; T.play(); G.main.using_pad = true; G.pad.touched(2); G.party._spoke[2] = true; for i in n - 1: G.party.join([3, 5, 7][i])
func end() -> void:
	Seek.fake = null; if G.main.state == "pause": G.main.resume()
	T.tidy(); T._hands_off(); G.main.using_pad = false
func key(c: int, down: bool, echo := false) -> void: var e := InputEventKey.new(); e.physical_keycode = c as Key; e.keycode = c as Key; e.pressed = down; e.echo = echo; Input.parse_input_event(e)

func t_seek_keys() -> void: # three controllers, and somebody takes the keyboard from the table
	for how: int in [KEY_SPACE, KEY_ENTER]:
		pads(3); await T.sim(0.5); T.ok(devs() == [2, 3, 5], "three controllers, nobody at the keyboard %s" % [devs()]); key(how, true); await T.frames(3); key(how, false); await T.sim(0.5)
		T.ok(devs() == [2, 3, 5, Player.KEYS] and G.split.ports.size() == 4, "%s: a fourth view for the keyboard %s" % [Keys.cap(how), devs()]); var p := G.players[3]; var z := p.position; key(KEY_W, true); await T.sim(0.8); key(KEY_W, false); await T.frames(2)
		T.ok(G.flat(p.position - z).length() > 0.8, "and its child walks (%.1f m)" % G.flat(p.position - z).length()); end()
	pads(3); await T.sim(0.3); key(KEY_W, true); await T.sim(0.2); T.ok(G.players.size() == 3, "a walking key touched by accident lets nobody in"); key(KEY_W, true, true); await T.sim(0.3); T.ok(G.players.size() == 4, "but holding it does"); key(KEY_W, false); end()
	pads(3); await T.sim(0.3); for c: int in [KEY_TAB, KEY_H, KEY_F3, KEY_F3, KEY_SHIFT, KEY_P, KEY_L]: key(c, true); await T.frames(2); key(c, false); await T.frames(2)
	T.ok(G.players.size() == 3, "nor do the other keys %s" % [devs()]); G.main.photo = false; end()
	pads(3); await T.sim(0.3); key(KEY_SPACE, true); await T.frames(2); key(KEY_SPACE, false); await T.sim(0.3); var x: String = G.players[3].kname; G.party.leave(G.players[3]); await T.sim(0.3); key(KEY_SPACE, true); await T.frames(2); key(KEY_SPACE, false); await T.sim(0.3)
	T.ok(G.players.size() == 4 and G.players[3].kname == x, "gone in and back again: %s, in the same clothes" % x); key(KEY_SPACE, true); await T.frames(2); key(KEY_SPACE, false); T.ok(G.players.size() == 4, "and only once"); end()

func t_seek_trigger() -> void:
	pads(3); await T.sim(0.5); T.dev = 9
	for v: float in [0.1, 0.4, 0.8, 1.0]: T._ja(JOY_AXIS_TRIGGER_RIGHT, v); await T.frames(1)
	await T.sim(0.4); T.ok(devs() == [2, 3, 5, 9], "whoever pulls the trigger is in %s" % [devs()]); T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await T.sim(0.3); end()
	pads(3); await T.sim(0.5); T.dev = 9; for i in 60: T._ja(JOY_AXIS_TRIGGER_LEFT, 0.45 + 0.1 * (i % 3)); await T.frames(1)
	T.ok(G.players.size() == 3, "a trigger that is stuck half way lets nobody in %s" % [devs()]); T._ja(JOY_AXIS_TRIGGER_LEFT, 0.0); await T.frames(2); end()
	# one controller that shows up twice, as 5 and 9: they pull at the same time
	pads(3); await T.sim(0.5); for i in 4:
		for v: float in [0.2, 0.9]: for d: int in [5, 9]: T.dev = d; T._ja(JOY_AXIS_TRIGGER_RIGHT, v)
		await T.frames(12); for d: int in [5, 9]: T.dev = d; T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0)
		await T.frames(25)
	T.ok(G.players.size() == 3, "the same controller, seen twice, is still one child %s" % [devs()]); end()
	# alone with a controller: your own trigger throws, somebody else's lets them in
	T.fresh(); T._hands(); T.play(); G.main.using_pad = true; G.pad.touched(2); G.party._spoke[2] = true; await T.sim(0.3); T.dev = 2; T._ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await T.sim(0.3); T.ok(G.players.size() == 1, "your own trigger is still for throwing"); T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await T.sim(0.3)
	T.dev = 6; T._ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await T.sim(0.4); T.ok(devs() == [2, 6], "a second person's is their way in %s" % [devs()]); T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await T.frames(2); end()

func words() -> String: return " / ".join(G.split._lines.filter(func(l: Label) -> bool: return l.visible).map(func(l: Label) -> String: return l.text.replace("\n", " ")))
func t_seek_invite() -> void:
	pads(3); Seek.fake = [2, 3, 5]; await T.sim(0.8); T.ok(G.split.spare.visible and G.split._ask.visible and "Room for one more" in words() and "Space on the keyboard" in words(), "the empty quarter says how to come in: %s" % words()); T.ok("three controllers, and all of them are playing" in words() and "A phone works, too" in words(), "that there is no fourth one to be seen, and that a phone would do")
	var q := G.split._ask.get_global_rect(); var s := G.split.spare.get_global_rect(); T.ok(s.grow(1).encloses(q), "it fits (%s in %s)" % [q.size, s.size]); G.ui.list_open = true; G.ui.refresh_list(); await T.frames(4); T.ok(not q.grow(-4).intersects(G.ui.list_p.get_global_rect()), "and does not cover the list")
	Seek.fake = [2, 3, 5, 6]; await T.sim(0.5); T.ok("One is not playing yet: press any button on it" in words(), "a fourth one is on: %s" % words()); T.dev = 6; T._ja(JOY_AXIS_LEFT_X, 1.0); await T.sim(0.4); T.ok("Hello there!" in words() and G.players.size() == 3, "pushing the stick gets an answer, not a view: %s" % words()); T._ja(JOY_AXIS_LEFT_X, 0.0); await T.sim(4.0); T.ok("Room for one more" in words(), "for a moment")
	T.dev = 6; T._jb(JOY_BUTTON_RIGHT_SHOULDER, true); await T.sim(0.3); T._jb(JOY_BUTTON_RIGHT_SHOULDER, false); T.ok(G.players.size() == 4 and not G.split.spare.visible, "any button, and the quarter is theirs"); end()
	T.fresh(); T._hands(); await T.crew(3); Seek.fake = [3, 5]; await T.sim(0.5); T.ok("Space" not in words() and "two controllers, and both are playing" in words(), "somebody has the keyboard already: %s" % words()); end()
func t_seek_page() -> void:
	pads(3); Seek.fake = [2, 3, 5, 6]; G.main.pause(); G.party.by = 3; await T.frames(2); G.ui.show_controls(G.ui.show_pause); await T.frames(2); var b: Array = G.ui.menu.find_children("*", "Button", true, false).filter(func(x: Button) -> bool: return x.text == "One is missing"); T.ok(b.size() == 1, "Pause, then Controls, has it"); b[0].pressed.emit(); await T.frames(3)
	T.ok(G.ui._menu_name == "seek", "the page opens"); var lamps := G.ui.menu.find_children("*", "Control", true, false).filter(func(x: Control) -> bool: return x is Seek.Lamp); T.ok(lamps.size() == 4, "a lamp for each of the four"); var r: Rect2 = (G.ui.menu.get_child(0) as Control).get_global_rect(); T.ok(r.size.y <= 690.0, "it fits on a television (%d high)" % r.size.y)
	T.dev = 6; T._jb(JOY_BUTTON_A, true); await T.frames(4); T.ok(lamps[3].glow > 0.9 and lamps[0].glow == 0.0 and G.ui._menu_name == "seek", "press A on the fourth: its lamp is lit, and the page stays"); T._jb(JOY_BUTTON_A, false); await T.frames(2); G.ui._back.call(); await T.frames(2); T.ok(G.ui._menu_name == "controls", "and back"); G.main.resume(); await T.sim(0.3); end()
	# from the page with the four cards, before anybody has gone outside
	T.fresh(); T._hands(); Seek.fake = [3, 5]; G.main.to_title(); await T.frames(3); G.ui.show_together(G.ui.show_title); await T.frames(3); await T.by(3, JOY_BUTTON_A); T.ok(T._texts().contains("One is not playing yet"), "the page with the four cards counts, too"); await T.by(3, JOY_BUTTON_BACK); await T.frames(2); T.ok(G.ui._menu_name == "seek", "the View button opens the page about the missing one"); await T.by(5, JOY_BUTTON_B); T.ok(G.ui._menu_name == "seek", "somebody trying out theirs does not close it"); await T.by(3, JOY_BUTTON_B); await T.frames(2); T.ok(G.ui._menu_name == "together" and G.players.size() == 2, "B, and everybody still has their card (%s, %d)" % [G.ui._menu_name, G.players.size()]); end()
	for q: Array in [[[], "does not see"], [[2], "one controller, and it is playing"], [[2, 3, 5, 6, 8], "Four are not playing yet"]]: Seek.fake = q[0]; T.fresh(); G.main.using_pad = true; G.pad.touched(2); T.ok(q[1] in Seek.line(), Seek.line()); Seek.fake = null; G.main.using_pad = false

## Four of the same make, each doing what children do, on a fast PC and on a slow one. Everybody gets in.
func t_seek_four() -> void:
	T.fresh(); T._hands(); var m := G.main; var bad := []; var slow := 0.0
	for round_ in 40:
		seed(round_); var four: Array = [[0, 1, 2, 3], [1, 2, 3, 4], [0, 2, 5, 7], [3, 2, 1, 0]][round_ % 4]; G.party.ids = {}; for d: int in four: G.party.ids[d] = "030003f05e040000130b000001050000" if round_ % 3 else "0300%04x5e040000%02x0b000001050000" % [d, d]
		while G.party.together(): G.party.leave(G.players[-1])
		G.party._left = {}; G.party.touch = Touch.new(); G.party._wait = {}; G.party._spoke = {}; if round_ % 5 == 0: G.cfg.hands = []
		m.to_title(); await T.frames(2); m.using_pad = round_ % 2 == 0; if m.using_pad: G.pad.touched(four[0])
		m.start_play(); m._guide = 0; var t := 0.0; var next := {}; var down := {}; for d: int in four: next[d] = randf_range(0.1, 0.8)
		var step: float = [1.0, 1.0, 6.0][round_ % 3]; var full := -1.0
		while t < 15.0 and full < 0.0:
			await T.sim(step / 60.0); t += step / 60.0; if m.state == "pause": m.resume()
			for d: int in four:
				if t < next[d]: continue
				T.dev = d
				if down.has(d): T._jb(down[d], false); down.erase(d); next[d] = t + randf_range(0.05, 0.9)
				else: down[d] = [0, 0, 0, 1, 2, 3, 9, 10].pick_random(); T._jb(down[d], true); next[d] = t + randf_range(0.04, 0.25)
			if G.players.size() == 4: full = t
		for d: int in down: T.dev = d; T._jb(down[d], false)
		if full < 0.0: bad.append(round_)
		else: slow = maxf(slow, full)
	T.ok(bad.is_empty() and slow < 5.0, "forty evenings, four people with the same controller: everybody is in after %.1f s at the latest %s" % [slow, bad]); G.party.ids = {}; end()

## Everybody can look like themselves: skin is a choice of its own, and nobody who has played before looks different.
func t_seek_skin() -> void:
	T.fresh(); T._hands(); T.ok(Kid.TONES.size() == 10 and range(9).all(func(i: int) -> bool: return (Kid.SKINS[Kid.TONES[i]] as Color).get_luminance() > (Kid.SKINS[Kid.TONES[i + 1]] as Color).get_luminance()), "ten tones, from light to dark"); var was := [G.cfg.face, G.cfg.tone, G.cfg.guests.duplicate(true)]
	for f in G.FACES.size(): G.cfg.face = f; G.cfg.tone = -1; G.main.dress_player(false); T.ok(G.player.look.skin == G.FACES[f][0] and G.player.outfit.size() == 5, "hair %d: the skin is the one it always had" % (f + 1))
	G.cfg.face = 0; G.cfg.tone = -1; G.main.to_title(); await T.frames(2); G.ui.show_wardrobe(); await T.frames(3); var sw := func() -> Array: return G.ui.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.has_meta("tone") and not b.is_queued_for_deletion())
	T.ok(sw.call().size() == 10, "ten buttons in the wardrobe"); var r: Rect2 = (G.ui.menu.get_child(0) as Control).get_global_rect(); T.ok(r.size.y <= 700.0, "the page still fits (%d high)" % r.size.y)
	(sw.call()[8] as Button).pressed.emit(); await T.frames(3); T.ok(G.cfg.tone == 8 and G.player.look.skin == Kid.TONES[8], "the ninth one is worn"); T.ok(sw.call().filter(func(b: Button) -> bool: return b.icon != null).size() == 1, "and has the tick"); var hair: Button = G.ui.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.has_meta("key") and b.get_meta("key") == "face")[0]; hair.pressed.emit(); await T.frames(2); T.ok(G.cfg.face == 1 and G.player.look.skin == Kid.TONES[8], "another haircut, and the skin stays")
	var st := Store.new(); st.open(G.main.save_path); T.ok(ConfigFile.new() != null and FileAccess.get_file_as_string(G.main.save_path).contains("tone=8"), "it is saved"); st.free(); G.ui.show_title()
	# friends on the sofa, one of them from an old save with four things in the list
	G.cfg.guests = [[3, 4, 1, 1], [1, 2, 4, 2], [5, 6, 3, 3]]; G.cfg.hands = []; G.ui.show_together(G.ui.show_title); await T.frames(3); await T.by(3, JOY_BUTTON_A); await T.by(5, JOY_BUTTON_A); await T.frames(2); var p: Player = G.players[1]; var t0: int = p.outfit[4]; T.ok(p.outfit.size() == 5 and Kid.TONES[t0] == G.FACES[1][0], "a friend from an old save keeps their skin")
	await T.by(3, JOY_BUTTON_LEFT_SHOULDER); for i in 120: if p.look.skin != Kid.TONES[(t0 + 1) % 10]: await T.frames(1)
	T.ok(p.outfit[4] == (t0 + 1) % 10 and p.look.skin == Kid.TONES[p.outfit[4]] and G.players[2].outfit[4] == Kid.tone_of(2), "LB is the next tone, and only for whoever presses it"); await T.by(3, JOY_BUTTON_Y); T.ok(p.outfit[4] == (t0 + 1) % 10 and p.outfit[3] == 2, "Y is only hair now"); T.ok("skin" in T._texts() and "hair" in T._texts(), "both are on the card")
	var tone: int = p.outfit[4]; await T.by(3, JOY_BUTTON_B); await T.by(3, JOY_BUTTON_A); T.ok(G.party.who(3).outfit[4] == tone, "gone in and back: still the same"); end(); G.cfg.face = was[0]; G.cfg.tone = was[1]; G.cfg.guests = was[2]; G.cfg.hands = []; G.main.dress_player(false); DirAccess.remove_absolute(ProjectSettings.globalize_path("user://probe_test.cfg"))
func s_skin_row() -> void:
	T.fresh(); G.world.set_time(0.19); for n: Npc in G.main.npcs: n.position = G.world.at(-30, 30)
	G.player.position = G.world.at(-30, 34); G.dog.position = G.world.at(-32, 34)
	for i in 10: var k := Kid.new(); G.main.add_child(k); k.dress({"coat": G.COATS[i], "scarf": G.SCARVES[(i + 3) % 8], "skin": Kid.TONES[i], "hair": Color(G.FACES[i % 8][1]), "hair_style": G.FACES[i % 8][2], "hat": 4, "hat_col": G.SCARVES[(i + 3) % 8], "mitt": G.SCARVES[(i + 3) % 8], "pants": Color("45507a"), "boots": Color("6b4a3a"), "pitch": 1.0}); k.position = G.world.at(3.0 + (i % 5) * 0.75, 8.0 + (i / 5) * 0.9); k.yaw = PI; k.mode = "free"; k.ring.visible = false
	for i in 30: await T.frames(1); for k: Node in G.main.get_children(): if k is Kid and not k is Npc and not k is Player and not k is Santa: k.step(0.05); k.yaw = PI
	var c := Camera3D.new(); c.fov = 42; T.add_child(c); c.global_position = Vector3(4.5, G.world.ground(4.5, 12.5) + 1.7, 12.6); c.look_at(Vector3(4.5, G.world.ground(4.5, 8.2) + 0.75, 8.2)); c.make_current(); c.reset_physics_interpolation(); G.ui.visible = false; await T.frames(8)
func s_skin_ward() -> void: T.fresh(); G.cfg.tone = 6; G.main.dress_player(false); G.main.to_title(); await T.frames(2); G.ui.show_wardrobe("tone"); await T.wait(1.5); await T.frames(4)
func s_skin_cards() -> void: T.fresh(); G.main.to_title(); await T.crew(3); G.main.to_title(); await T.frames(2); G.ui.show_together(G.ui.show_title); await T.frames(8)
func s_seek_three() -> void: T.fresh(); await T.crew(3); Seek.fake = [3, 5]; G.ui.list_open = false; G.ui.refresh_list(); await T.sim(1.0); G.ui.hush(); await T.frames(6)
func s_seek_three2() -> void: T.fresh(); await T.crew(3); Seek.fake = [3, 5, 6]; G.ui.list_open = true; G.ui.refresh_list(); await T.sim(1.0); G.ui.hush(); await T.frames(6)
func s_seek_page() -> void: T.fresh(); await T.crew(3); Seek.fake = [3, 5, 6]; G.main.pause(); Seek.open(G.ui.show_pause); await T.frames(8)
