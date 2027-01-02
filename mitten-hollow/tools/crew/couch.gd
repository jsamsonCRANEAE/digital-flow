extends RefCounted
## One to four on the sofa: the audit. Checks that end in "(gap)" describe what 4.0 should do and fail today.
## Randomised: COUCH_SEED and COUCH_STEPS in the environment repeat a run exactly.
## groups: couch_same,couch_swap,couch_cable couch_press,couch_ask couch_ghost,couch_drift couch_pages couch_late couch_tomorrow couch_dies couch_table couch_fit couch_control couch_churn couch_churn2 couch_back couch_stress couch_stress2 couch_stress3 couch_stress4 couch_stress5
## later: couch_later (a photo mode of your own)
var T: Node

# ---------------------------------------------------------------- helpers
func devs() -> Array: return G.players.map(func(p: Player) -> int: return p.dev)
func names() -> Array: return G.players.map(func(p: Player) -> String: return p.kname)
func off(d: int) -> void: # what the engine does when a controller vanishes: its buttons and sticks are let go, then the signal
	for a in 6: T.dev = d; T._ja(a, 0.0)
	for b in 15: T.dev = d; T._jb(b, false)
	await T.frames(2); Input.joy_connection_changed.emit(d, false)
## The engine says a controller is there again. Nothing is really plugged in here, so Pad.real() says no; do what Party.changed does after it.
func back(d: int) -> void:
	Input.joy_connection_changed.emit(d, true); if not G.party.together(): return
	G.party.awake(d)
func start(n: int) -> void: T.fresh(); T._hands(); G.cfg.rivals = false; G.cfg.stacked = false; await T.crew(n); T.spread(0, 30); await T.sim(0.3)
func end() -> void:
	Desk.clear(); if G.main.state == "pause": G.main.resume()
	G.fight.leave(); T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
func buttons() -> Array: return G.ui.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return not b.is_queued_for_deletion() and b.is_visible_in_tree())
func button(t: String) -> Button:
	for b: Button in buttons(): if b.text.begins_with(t): return b
	return null
func lit() -> String: var f := T.get_viewport().gui_get_focus_owner() as Control; return "nothing" if f == null else (str(f.get_meta("item")) if f.has_meta("item") else (f.text if f is Button else str(f)))

# ---------------------------------------------------------------- two at once, twins, and a cable
func t_couch_same() -> void: # two people press A to join in the very same moment
	for gap: int in [0, 3, 6, 12, 20]: # frames between the two presses
		await start(2); T.dev = 5; T._jb(JOY_BUTTON_A, true); await T.frames(gap); T.dev = 7; T._jb(JOY_BUTTON_A, true); await T.frames(6); T.dev = 5; T._jb(JOY_BUTTON_A, false); await T.frames(4); T.dev = 7; T._jb(JOY_BUTTON_A, false); await T.sim(0.5)
		T.ok(devs().has(5) and devs().has(7), "two press A %d ms apart: both are in %s" % [roundi(gap * 1000.0 / 60.0), devs()]); await end()
	for gap: int in [0, 6]: # somebody who already plays hops while a friend joins
		await start(2); T.dev = 3; T._jb(JOY_BUTTON_A, true); await T.frames(gap); T.dev = 5; T._jb(JOY_BUTTON_A, true); await T.frames(4); T.dev = 3; T._jb(JOY_BUTTON_A, false); await T.frames(4); T.dev = 5; T._jb(JOY_BUTTON_A, false); await T.sim(0.5)
		T.ok(devs().has(5), "a friend presses A %d ms after a player hopped: they are in %s" % [roundi(gap * 1000.0 / 60.0), devs()]); await end()
	# one controller that Windows shows twice (as 5 and 6): it never does anything alone, so it is one child, however often it is pressed
	await start(2); for i in 6:
		for d: int in [5, 6]: T.dev = d; T._jb([JOY_BUTTON_A, JOY_BUTTON_X][i % 2], true)
		await T.frames(5 + i); for d: int in [5, 6]: T.dev = d; T._jb([JOY_BUTTON_A, JOY_BUTTON_X][i % 2], false)
		await T.frames(20)
	T.ok(devs() == [Player.KEYS, 3, 5], "one controller that shows up twice, pressed six times: one more child, not two %s" % [devs()]); await end()

const XBOX := "030000005e040000130b000001050000"; const XBOX_BT := "050000005e040000130b000001050000"; const SONY := "030000004c050000e60c000011010000"; const PRO := "030000007e0500000920000011010000"
func t_couch_swap() -> void: # two controllers of one make drop out together and come back in the other order
	await start(3); var a := G.players[1]; var b := G.players[2]; await off(3); await off(5); await T.sim(1.0); back(5); await T.sim(0.2); back(3); await T.sim(0.3)
	T.ok(a.dev == 3 and b.dev == 5, "both under their old numbers, the second first: everybody holds their own child (%s has %d, %s has %d)" % [a.kname, a.dev, b.kname, b.dev]); await end()
	# one of a kind each, back in the other order AND under each other's numbers: what they say about themselves decides
	await start(3); a = G.players[1]; b = G.players[2]; a.guid = XBOX; b.guid = SONY; await off(3); await off(5); await T.sim(1.0); G.party.ids = {3: SONY, 5: XBOX}; back(3); await T.sim(0.2); back(5); await T.sim(0.3)
	T.ok(a.dev == 5 and b.dev == 3, "two different ones that swap their numbers: still their own child (%d, %d)" % [a.dev, b.dev]); G.party.ids = {}; await end()
	# a friend's controller has been on the table all along. It is not the one that has just gone quiet
	await start(2); a = G.players[1]; G.party.touch.since[8] = 0.0; await off(3); await T.sim(1.0); await T.by(8, JOY_BUTTON_LEFT_STICK); await T.sim(0.3); T.ok(G.players.size() == 3 and a.dev == Player.LOST, "a third person logs in while a controller is quiet: a child of their own %s" % [devs()]); back(3); await T.sim(0.2); T.ok(a.dev == 3, "and the quiet one comes back to theirs %s" % [devs()]); await end()

func t_couch_cable() -> void: # the battery is flat, so the cable goes in: to Windows and SDL that is another controller
	await start(2); var a := G.players[1]; var o: Array = a.outfit.duplicate(); a.guid = "0500bluetooth"; await off(3); await T.sim(1.5); await T.by(4, JOY_BUTTON_A); await T.sim(0.5)
	T.ok(G.players.size() == 2 and a.dev == 4, "Bluetooth to cable within two seconds: the same child again, not a second one (%d in the snow, %s)" % [G.players.size(), names()])
	await T.sim(4.0); T.ok(G.players.size() == 2 and G.players[-1].outfit == o, "and in the same clothes afterwards (%s, was %s)" % [G.players[-1].outfit, o]); await end()
	# another maker is another person, and a cable that takes longer than four seconds still means the same clothes
	await start(2); a = G.players[1]; a.guid = XBOX_BT; await off(3); await T.sim(1.0); G.party.ids = {4: SONY}; await T.by(4, JOY_BUTTON_LEFT_STICK); await T.sim(0.3); T.ok(G.players.size() == 3 and a.dev == Player.LOST, "a PlayStation controller is no Xbox controller on a cable: somebody else %s" % [devs()]); G.party.ids = {}; await end()
	await start(3); G.party.change(G.players[1], 2, 1); G.party.change(G.players[1], 1, 1); G.players[1].guid = XBOX_BT; G.players[2].guid = SONY; o = G.players[1].outfit.duplicate(); await off(3); await T.sim(8.0); G.party.ids = {4: XBOX}; await T.by(4, JOY_BUTTON_LEFT_STICK); await T.sim(0.3); T.ok(G.players.size() == 3 and G.players[2].outfit == o, "eight seconds to find the cable: the same clothes (%s, was %s)" % [G.players[-1].outfit, o]); G.party.ids = {}; await end()

# ---------------------------------------------------------------- one page, four thumbs
func t_couch_press() -> void: # somebody else is in the middle of a hop when you open a page
	await start(3); var m := G.main; var P := G.players; var b := G.world.bell.position
	P[1].position = G.world.at(b.x + 1.2, b.z); G.dog.position = G.world.at(0, 20); await T.sim(0.2); await T.by(3, JOY_BUTTON_X); T.ok(G.ui._menu_name == "fight", "the second player rings the bell"); await T.by(5, JOY_BUTTON_A); await T.sim(0.1)
	T.ok(G.fight.state == "off", "the third was only hopping: that does not start the fight for them (%s)" % G.fight.state); G.fight.leave(); if m.state == "pause": m.resume()
	T.spread(0, 30); await T.sim(0.4); var d := G.days.door(); P[1].position = G.world.at(d.x, d.z); await T.sim(0.3); await T.by(3, JOY_BUTTON_Y); T.ok(T.page(P[1]) == "bed", "the second player stands at the door (%s)" % T.page(P[1])); await T.by(5, JOY_BUTTON_A); await T.sim(0.1)
	var n := G.days.n; T.ok(m.state != "sleep", "one hop does not end everybody's day (%s)" % m.state); await T.sim(7.0); if G.days.n > n: print("    and the day was over: day %d" % G.days.n)
	Desk.clear(); if m.state == "pause": m.resume()
	T.spread(0, 30); await T.sim(0.4); G.goods.own = {}; G.goods.cones = 60; var f := Lane.front(Lane.shop("hats")); P[1].position = G.world.at(f.x, f.z); await T.sim(0.4); await T.by(3, JOY_BUTTON_X); T.ok(T.page(P[1]) == "shop", "the second player looks round the hat shop"); var was: int = G.goods.cones; await T.by(5, JOY_BUTTON_A); await T.sim(0.1)
	T.ok(G.goods.cones == was, "one hop does not buy a hat with everybody's cones (%d, was %d)" % [G.goods.cones, was]); Desk.clear()
	# a page of your own
	T.spread(0, 30); await T.sim(0.4); await T.by(3, JOY_BUTTON_START); await T.by(3, JOY_BUTTON_DPAD_DOWN); var at: String = T.on(P[1]); await T.by(5, JOY_BUTTON_DPAD_DOWN); await T.by(5, JOY_BUTTON_B); await T.by(5, JOY_BUTTON_A); T.key(KEY_ENTER, true); T.key(KEY_ENTER, false); await T.sim(0.1)
	T.ok(m.state == "play" and T.page(P[1]) == "pause" and at != "?" and T.on(P[1]) == at, "nobody else touches your own menu (%s, %s)" % [T.page(P[1]), at]); await T.by(5, JOY_BUTTON_START); T.ok(T.page(P[1]) == "pause" and T.page(P[2]) == "pause", "somebody else's pause button opens theirs"); await T.by(3, JOY_BUTTON_START); T.ok(T.page(P[1]) == "" and T.page(P[2]) == "pause", "and yours closes yours"); T.key(KEY_ESCAPE, true); T.key(KEY_ESCAPE, false); await T.sim(0.2); T.ok(T.page(P[0]) == "pause", "Esc is a pause button too"); T.key(KEY_ESCAPE, true); T.key(KEY_ESCAPE, false); await T.sim(0.2); T.ok(T.page(P[0]) == "", "both ways"); Desk.clear(); await T.sim(0.4)
	# and one for everybody
	await T.by(3, JOY_BUTTON_START); Desk.of(P[1]).run(m.for_all.bind(G.ui.show_pause)); await T.frames(2); await T.by(5, JOY_BUTTON_B); await T.by(5, JOY_BUTTON_A); T.key(KEY_ENTER, true); T.key(KEY_ENTER, false); await T.sim(0.1); T.ok(m.state == "pause" and G.ui._menu_name == "pause", "somebody ducking or hopping, or Enter, does not touch your menu (%s)" % m.state)
	await T.by(3, JOY_BUTTON_DPAD_DOWN); T.ok("Log off %s" % P[1].kname == lit(), "it listens to whoever opened it (%s)" % lit()); await T.by(5, JOY_BUTTON_DPAD_DOWN); T.ok("Log off %s" % P[1].kname == lit(), "and to nobody else (%s)" % lit()); await T.frames(3); T.ok(G.party.pages._tag.visible and P[1].kname in G.party.pages._tag_l.text, "a tag says whose page it is (%s)" % G.party.pages._tag_l.text)
	await T.by(5, JOY_BUTTON_START); await T.sim(0.1); T.ok(m.state == "play", "anybody closes the pause menu with their own pause button (%s)" % m.state)
	await T.by(3, JOY_BUTTON_START); Desk.of(P[1]).run(m.for_all.bind(G.ui.show_pause)); await T.frames(2); T.key(KEY_ESCAPE, true); T.key(KEY_ESCAPE, false); await T.sim(0.2); T.ok(m.state == "play", "or with Esc (%s)" % m.state); if m.state == "pause": m.resume()
	P[1].position = G.world.at(f.x, f.z); await T.sim(0.4); await T.by(3, JOY_BUTTON_X); await T.by(5, JOY_BUTTON_START); T.ok(T.page(P[1]) == "shop", "nobody closes a shop for you"); await T.by(3, JOY_BUTTON_B); await T.sim(0.1); T.ok(T.page(P[1]) == "", "you do"); Desk.clear()
	await end()

## Not built yet: a photo that is only yours.
func t_couch_later() -> void:
	await start(3); var m := G.main; var P := G.players; var f := Lane.front(Lane.shop("hats"))
	# one looks at hats
	T.spread(0, 30); P[1].position = G.world.at(f.x, f.z); await T.sim(0.4); await T.by(3, JOY_BUTTON_X); var z := P[2].position; T.dev = 5; await T.push(JOY_AXIS_LEFT_Y, -1.0, 0.6); T.ok(G.flat(P[2].position - z).length() > 0.5, "while one shops the others play on (%.1f m, %s)" % [G.flat(P[2].position - z).length(), m.state]); Desk.clear(); if m.state == "pause": m.resume()
	T.spread(0, 30); await T.sim(0.4); await T.by(5, JOY_BUTTON_DPAD_RIGHT); await T.frames(3); T.ok(G.split.panes[0].tag.visible and G.split.panes[1].dot.visible, "one takes a photo: the others keep their prompts (gap)"); m.photo = false
	await end()

func t_couch_ask() -> void: # bed and the bell are about everybody
	var m := G.main; var g := G.party.pages
	for what: String in ["bed", "fight"]:
		for how: String in ["everybody says yes", "one minds", "nobody says anything", "one is only hopping", "whoever asked changes their mind", "one switches off", "whoever asked switches off", "alone"]:
			await start(1 if how == "alone" else 3); var P := G.players; m.using_pad = false; G.cfg.game = 0; var n := G.days.n; G.party.by = 3 if P.size() > 1 else Player.KEYS; m.state = "pause"; T.get_tree().paused = true
			if what == "bed": G.ui.show_bed(m.resume)
			else: G.ui.show_fight(m.resume)
			await T.frames(3); button("Sleep until" if what == "bed" else "Gentle").pressed.emit(); await T.frames(2); var gone_ := func() -> bool: return m.state == "sleep" if what == "bed" else G.fight.state == "count"
			if how == "alone": T.ok(gone_.call(), "%s, alone: nobody to ask" % what)
			else:
				T.ok(G.ui._menu_name == "ask" and P[1].kname in T._texts() and not gone_.call(), "%s: the others are asked first (%s)" % [what, T._texts().left(90)])
				match how:
					"everybody says yes": await T.wait(1.0); await T.by(5, JOY_BUTTON_A); T.ok(not gone_.call(), "%s: one yes of two" % what); T.key(KEY_ENTER, true); T.key(KEY_ENTER, false); await T.wait(0.6); T.ok(gone_.call(), "%s: everybody says yes, off we go" % what)
					"one minds": await T.wait(1.0); await T.by(5, JOY_BUTTON_B); await T.frames(3); T.ok(m.state == "play" and not gone_.call() and P[2].kname in G.ui.toast_l.text, "%s: somebody minds, and we stay (%s)" % [what, G.ui.toast_l.text])
					"nobody says anything": await T.wait(5.0); T.ok(not gone_.call(), "%s: a while to think" % what); await T.wait(2.6); T.ok(gone_.call(), "%s: nobody minds, off we go" % what)
					"one is only hopping": await T.by(5, JOY_BUTTON_A); await T.by(5, JOY_BUTTON_B); T.key(KEY_SPACE, true); T.key(KEY_SPACE, false); await T.wait(1.6); T.ok(G.ui._menu_name == "ask" and not gone_.call() and g._missing().size() == 2, "%s: buttons from the middle of a hop are no answer" % what)
					"whoever asked changes their mind": await T.wait(1.0); await T.by(3, JOY_BUTTON_B); await T.frames(3); T.ok(m.state == "play" and not gone_.call(), "%s: never mind, then" % what)
					"one switches off": await T.wait(1.0); T.key(KEY_ENTER, true); T.key(KEY_ENTER, false); await T.frames(3); T.ok(not gone_.call(), "%s: waiting for the last" % what); await off(5); await T.wait(0.6); T.ok(gone_.call(), "%s: whoever has switched off is not waited for" % what)
					"whoever asked switches off": await T.wait(1.0); await off(3); await T.wait(4.6); T.ok(m.state == "play" and not gone_.call() and G.players.size() == 2, "%s: whoever asked has gone in, and so has the question (%s)" % [what, m.state])
			if m.state == "sleep": await T.wait(6.0); T.ok(G.days.n == n + 1, "and it is morning")
			T.ok(wrong().is_empty(), "%s, %s: all in order %s" % [what, how, wrong()]); await end()

# ---------------------------------------------------------------- controllers nobody holds
func t_couch_ghost() -> void: # a controller somebody has put down, or one with a mind of its own
	await start(3); var P := G.players; await T.sim(1.0); G.main.pause(); G.party.by = Player.KEYS; G.ui.show_pause(); await T.frames(2); var outs := buttons().filter(func(b: Button) -> bool: return b.text.begins_with("Log off")).map(func(b: Button) -> String: return b.text)
	T.ok(outs.size() == 1 and P[0].kname in outs[0], "you log off yourself %s" % [outs]); T.ok("not moved" not in T._texts(), "nobody has wandered off"); P[2].quiet = 200.0; G.ui.show_pause(); await T.frames(2); T.ok(P[2].kname + " has not moved" in T._texts(), "somebody left without switching off: the pause menu says so")
	button("Who is playing").pressed.emit(); await T.frames(3); T.ok(G.ui._menu_name == "who" and buttons().filter(func(b: Button) -> bool: return b.text.begins_with("Close ")).size() == 2, "a page with everybody on it; the others' views can be closed (%s)" % [buttons().map(func(b: Button) -> String: return b.text)]); var x := P[2]
	button("Close %s" % x.kname).pressed.emit(); await T.frames(3); T.ok(G.players.size() == 3 and G.ui._menu_name == "close" and button("No, leave").text == lit() or not G.main.using_pad, "asked once more, with the careful button first (%s)" % lit()); await T.by(5, JOY_BUTTON_A); T.ok(G.ui._menu_name == "who" and "still here" in T._texts() and G.players.size() == 3, "they press something: still here, and nothing is closed")
	button("Close %s" % x.kname).pressed.emit(); await T.frames(3); button("Yes").pressed.emit(); await T.frames(4); T.ok(G.players.size() == 2 and not is_instance_valid(x) and G.ui._menu_name == "who" and wrong().is_empty(), "closed: %s, page '%s' %s" % [names(), G.ui._menu_name, wrong()])
	button("Close ").pressed.emit(); await T.frames(3); button("Yes").pressed.emit(); await T.frames(4); T.ok(G.players.size() == 1 and G.ui._menu_name == "pause" and not G.split.on, "and the last one: alone again, still in the pause menu (%s)" % G.ui._menu_name); G.main.resume(); await end()

func t_couch_drift() -> void:
	var m := G.main; await start(1); m.using_pad = false; G.party._keys = -9.0; T.at(0, 30, 0); await T.sim(0.5)
	var p := G.player; var z := p.position; T.dev = 9; for i in 60: T._ja(JOY_AXIS_LEFT_X, 0.30 + 0.05 * (i % 2)); await T.frames(1)
	T.ok(G.players.size() == 1, "a stick that drifts by a third logs nobody in %s" % [devs()]); var moved := G.flat(p.position - z).length(); T.ok(moved < 0.1, "nor does it walk you about while you play alone with the keyboard (%.2f m in a second)" % moved); T._ja(JOY_AXIS_LEFT_X, 0.0); await T.frames(3)
	# alone with controller 3; another one on the sofa drifts
	await T.by(3, JOY_BUTTON_LEFT_STICK); await T.sim(0.5); T.ok(G.pad.id == 3 and m.using_pad, "alone with controller 3"); z = p.position; T.dev = 9; for i in 60: T._ja(JOY_AXIS_LEFT_X, 0.30 + 0.05 * (i % 2)); await T.frames(1)
	moved = G.flat(p.position - z).length(); T.ok(moved < 0.1, "a second controller that drifts does not steer you (%.2f m in a second)" % moved); T._ja(JOY_AXIS_LEFT_X, 0.0); await T.frames(3)
	# a worse stick, and somebody who plays with the keyboard
	await start(1); m.using_pad = false; await T.sim(2.0); T.dev = 9; for i in 30: T._ja(JOY_AXIS_LEFT_X, 0.55 + 0.05 * (i % 2)); await T.frames(1)
	T.ok(not m.using_pad and G.pad.id != 9, "a stick that drifts by half does not turn the prompts into controller buttons (pad %d, %s)" % [G.pad.id, m.using_pad])
	T.key(KEY_W, true); await T.sim(0.3); for i in 30: T._ja(JOY_AXIS_LEFT_X, 0.55 + 0.05 * (i % 2)); await T.frames(1)
	T.key(KEY_W, false); await T.sim(0.3); T.ok(G.players.size() == 1, "a stick that drifts by half, and W: still one of you %s" % [devs()]); T._ja(JOY_AXIS_LEFT_X, 0.0); await T.frames(3); await end()
	# one person who puts the controller down and takes the keyboard
	for wait: float in [0.2, 0.6, 1.0, 1.4]:
		await start(1); m.using_pad = false; await T.sim(2.0); await T.by(3, JOY_BUTTON_LEFT_STICK); T.dev = 3; await T.push(JOY_AXIS_LEFT_Y, -1.0, 0.5); await T.sim(wait); T.key(KEY_W, true); await T.sim(0.2); T.key(KEY_W, false); await T.sim(0.4)
		T.ok(G.players.size() == 1, "one person, from controller to keyboard in %.1f s: still one of you %s" % [wait, devs()]); await end()

# ---------------------------------------------------------------- pages that belong to somebody who has gone
func t_couch_pages() -> void: # the page stays open, its owner does not. Every button on it must still work.
	for q: Array in [["pause", "Log off"], ["things", "Clothes and sweets"], ["things", ""], ["book", "Close the book"], ["shop", ""], ["names", ""], ["bed", "Not yet"], ["fight", "Not now"], ["together", ""]]:
		await start(3); var p := G.players[1]; G.goods.own = {"antlers": true, "bunny": true, "book_1": true}; G.main.pause(); G.party.by = 3; Shelf.who = p
		match q[0]:
			"pause": G.ui.show_pause()
			"things": Shelf.things(G.ui.show_pause)
			"book": Shelf.read(0, Shelf.open.bind("books"))
			"shop": Shelf.open("hats")
			"names": G.ui.show_names(G.main.resume)
			"bed": G.ui.show_bed(G.main.resume)
			"fight": G.ui.show_fight(G.main.resume)
			"together": G.ui.show_together(G.ui.show_pause)
		await T.frames(3); await off(3); await T.wait(4.8); await T.frames(3)
		var there: String = G.ui._menu_name; var mark := "PAGE %s/%s" % [q[0], q[1]]; print("    ", mark, ": now '", there, "', state ", G.main.state, ", ", G.players.size(), " left"); var b := button(q[1]) if q[1] != "" else null
		if q[1] == "" and there == q[0]: for x: Button in buttons(): if x.has_meta("item"): b = x; break
		if b: print("    press '%s' %s" % [b.text, b.get_meta("item", "")]); b.pressed.emit(); await T.frames(4)
		if there == "together": T.ok(G.main.state == "pause", "%s: that page is everybody's, and stays" % mark); await end(); continue
		T.ok(there == "" and G.main.state == "play", "%s: closes with its owner ('%s')" % [mark, there])
		T.ok(G.main.state in ["play", "pause"] and (G.main.state == "play") == (G.ui._menu_name == ""), "%s, its owner gone: ends as '%s' in state %s" % [mark, G.ui._menu_name, G.main.state]); await end()

# ---------------------------------------------------------------- joining while a match is on
func t_couch_late() -> void:
	G.cfg.game = 0; await start(2); G.main.start_fight(); await T.sim(4.5); T.ok(G.fight.state == "play", "a match is on"); await T.by(5, JOY_BUTTON_A); await T.sim(0.4); var p := G.players[2]; T.ok(not p.in_fight, "who joins now is not in it")
	p.position = G.world.at(0, 30); p.cam_yaw = 1.0; p.mug = 60.0; p.ammo = 1; await T.sim(0.2); G.fight.score = [7, 0]; G.fight.time = 0.02; await T.sim(5.6); T.ok(G.fight.round_n == 2, "round two has begun");      # that nobody turns the head of a bystander or takes their mug: t_fights_late
	T.ok(p.in_fight, "who joined in round one plays in round two (gap)")
	# the bell, while a match is on
	var b := G.world.bell.position; p.position = G.world.at(b.x + 1.2, b.z); G.dog.position = G.world.at(0, 20); await T.sim(0.3); await T.by(5, JOY_BUTTON_X); T.ok(G.main.state == "play", "a bystander at the bell does not stop everybody's match (%s, '%s') (gap)" % [G.main.state, G.ui._menu_name]); if G.main.state == "pause": G.main.resume()
	G.fight.leave(); await end()
	# a flat battery in the middle of a match: away for ten seconds, back again
	await start(3); G.main.start_fight(); await T.sim(4.5); var t: int = G.players[2].team; await off(5); await T.sim(10.0); T.ok(G.players.size() == 2, "logged off"); await T.by(5, JOY_BUTTON_A); await T.sim(0.4); G.fight.score = [7, 0]; G.fight.time = 0.02; await T.sim(5.6); T.ok(G.players.size() == 3 and G.players[2].in_fight and G.players[2].team == t, "back after ten seconds: in the next round of the same match (gap)"); G.fight.leave(); await end()

# ---------------------------------------------------------------- tomorrow
func t_couch_tomorrow() -> void: # two guests, two evenings, one save file; they come in a different order
	await start(1); G.main.using_pad = true; G.pad.id = 1; G.party._spoke[1] = true; await T.by(3, JOY_BUTTON_LEFT_STICK); await T.sim(0.3); await T.by(5, JOY_BUTTON_LEFT_STICK); await T.sim(0.3); T.ok(G.players.size() == 3, "two guests %s" % [devs()])
	var P := G.players; if P.size() < 3: await end(); return
	P[1].guid = XBOX; P[2].guid = SONY; G.cfg.hands = []; G.party.change(P[1], 2, 1); G.party.change(P[1], 0, 1); var one: Array = P[1].outfit.duplicate(); var two: Array = P[2].outfit.duplicate(); G.goods.kits[P[1].peg].carry = "balloon"; G.goods.own["balloon"] = true
	G.main.save_game(); var c := ConfigFile.new(); c.load(G.main.save_path); var g: Array = c.get_value("settings", "guests", []); T.ok(g[0] == one and g[1] == two, "their clothes are written down %s" % [g])
	T.ok(str(c.encode_to_text()).contains(Touch.called(XBOX)), "and whose they are")
	# tomorrow, from that file: the second controller comes first, on another number, and a stranger comes before the first
	await end(); await start(1); G.cfg.hands = c.get_value("settings", "hands", []); G.main.using_pad = true; G.pad.id = 1; G.party._spoke[1] = true; G.party.ids = {3: SONY, 5: PRO, 7: XBOX}
	for d: int in [3, 5, 7]: await T.by(d, JOY_BUTTON_LEFT_STICK); await T.sim(0.3)
	var now := G.players.slice(1).map(func(p: Player) -> Array: return p.outfit); T.ok(now.size() == 3 and now[0].slice(1) == two.slice(1) and now[2].slice(1) == one.slice(1) and now[1].slice(1) != one.slice(1) and now[1].slice(1) != two.slice(1), "tomorrow, in another order and with a stranger between them: everybody in their own clothes (%s; were %s and %s)" % [now, two, one])
	T.ok(now[0] == two and now[2] == one, "down to the coat"); T.ok(G.goods.kits[G.players[3].peg].carry == "balloon", "and the balloon is on the right string")
	# a damaged file is no reason to stumble
	for junk: Variant in ["x", 7, [1, 2], [["", 9, []]], [[XBOX, 1, [99, 0, 0, 0]], [XBOX, 1, [0, 0, 0, "hat"]], null]]: G.cfg.hands = junk; G.party._note(G.players[1]); T.ok(G.party._book().size() == 1, "junk in the file: only what makes sense is kept (%s)" % [G.cfg.hands])
	G.cfg.hands = []; G.party.ids = {}; await end()

# ---------------------------------------------------------------- a controller dies: what you were doing, how long, and which number it has when it returns
const DOING := ["walk", "ride", "sit", "roll", "sled", "angel", "lap", "talk", "shop", "pause", "sleep", "count", "play", "rest", "end", "waves"]
func t_couch_dies() -> void:
	var rows := []; seed(11)
	for doing: String in DOING:
		var row := doing.rpad(7)
		for away: float in [1.0, 3.8, 10.0]:
			for num: int in ([3, 8] if away < 4.0 else [3]):
				G.cfg.game = 2 if doing == "waves" else 0; await start(2); var p := G.players[1]; var o: Array = p.outfit.duplicate(); await _do(doing, p); var mode := p.mode; var hurt := []
				await off(3); await _pass(away); var there := is_instance_valid(p) and p in G.players
				if there: back(num); await T.frames(2)
				else: await T.by(num, JOY_BUTTON_LEFT_STICK); await T.frames(8)
				await _pass(0.5); await _wake(); var q: Player = G.players[-1]
				if G.players.size() != 2: hurt.append("%d players" % G.players.size())
				elif q.dev != num: hurt.append("dev %d" % q.dev)
				if q.outfit != o: hurt.append("other clothes")
				if away < 4.0 and q != p: hurt.append("another child")
				if away < 4.0 and mode in ["ride", "sit", "roll", "sled", "angel"] and doing != "sleep" and q.mode != mode: hurt.append(mode + ">" + q.mode)
				if doing in ["count", "play", "rest", "end", "waves"] and G.fight.state != "off" and not q.in_fight: hurt.append("out of the match")
				hurt.append_array(wrong()); if G.main.state == "pause": G.main.resume()
				if q.mode == "roll": G.builds.set_down(q)
				if Desk.of(q): await T.by(num, JOY_BUTTON_B); await T.sim(0.3); if Desk.of(q): hurt.append("the page does not listen"); Desk.clear()      # still reading, and then not
				if q.mode in ["free"] and G.fight.state == "off": # does it still listen?
					T.spread(0, 30); await T.sim(0.2); var z := q.position; T.dev = num; await T.push(JOY_AXIS_LEFT_Y, -1.0, 0.5); if G.flat(q.position - z).length() < 0.4: hurt.append("does not listen")
				row += " | %4.1f s%s: %s" % [away, " other number" if num != 3 else "", "ok" if hurt.is_empty() else ", ".join(hurt)]; rows.append([doing, away, num, hurt]); await end()
		print("    ", row)
	for r: Array in rows: if not (r[3] as Array).is_empty(): T.ok(false, "%s, away %.1f s, back as %d: %s" % r)
	T.ok(rows.size() == DOING.size() * 5, "%d ways to lose a controller tried" % rows.size())
func _pass(s: float) -> void: # the pause menu stops physics frames for the hollow, not the clock
	for i in int(s * 60): await T.get_tree().process_frame
func _wake() -> void:
	for i in 900:
		if G.main.state != "sleep": return
		await T.get_tree().process_frame
func _do(what: String, p: Player) -> void:
	var by := func(c: Callable) -> void: G.turn(p, c)
	match what:
		"ride": G.uni.met = true; G.uni.position = p.position; by.call(G.uni.mount.bind(p))
		"sit", "lap":
			var s := G.world.seats[6]
			for n: Npc in G.main.npcs: if n.seat == 6: n.seat = -1; n.mode = "free"; n.act = "stroll"
			by.call(func() -> void: p.sit_at(s, -s)); if what == "lap": G.cat.met = true; G.cat.trust = 2; G.cat.position = p.position + Vector3(0.5, 0, 0.5); G.cat._onto(p)
		"roll": p.position = G.world.at(0, 34); by.call(func() -> void: G.builds.start_roll(p)); T.dev = p.dev; await T.push(JOY_AXIS_LEFT_Y, -1.0, 1.0)
		"sled": G.main.sleds[1].mount(p)
		"angel": p.lie_down()
		"talk": var n: Npc = G.main.npcs[1]; n.mode = "free"; n.position = p.position + Vector3(0.9, 0, 0); by.call(func() -> void: G.friends.talk(n))
		"shop": var f := Lane.front(Lane.shop("hats")); p.position = G.world.at(f.x, f.z); by.call(func() -> void: G.main._shop("hats"))
		"pause": G.party.by = 3; G.main.pause()
		"sleep": G.main.sleep()
		"count": G.main.start_fight(); await T.sim(1.0)
		"play", "waves": G.main.start_fight(); await T.sim(5.0)
		"rest": G.main.start_fight(); await T.sim(4.2); G.fight.score = [7, 0]; G.fight.time = 0.02; await T.sim(0.3)
		"end": G.main.start_fight(); await T.sim(4.2); G.fight.wins = [1, 0]; G.fight.score = [7, 0]; G.fight.time = 0.02; await T.sim(0.3)
	if what != "sleep": await T.frames(20)

# ---------------------------------------------------------------- what must be true at every moment
func wrong() -> Array:
	var o := []; var P := G.players; var m := G.main; var n := P.size(); var s := m.state
	if n < 1 or n > 4: return ["%d players" % n]
	var own: Player = G.party.pages.whose if is_instance_valid(G.party.pages.whose) else null
	if own and s == "pause" and not own in P: o.append("a page whose owner has gone")
	for p in P: if not is_instance_valid(p) or not is_instance_valid(p.cam): return ["a player who is gone is still counted"]
	if not G.player in P: o.append("G.player is nobody")
	if G.acting: o.append("still somebody's turn")
	if G.cam != G.player.cam: o.append("G.cam is not G.player's")
	var seen := {}; var coats := {}; var pegs := {}
	for i in n:
		var p := P[i]; if p.seat != i: o.append("seat %d at %d" % [p.seat, i])
		if n > 1 and p.dev == Player.ANY: o.append("ANY in company")
		if n == 1 and p.dev != Player.ANY and G.ui._menu_name != "together": o.append("alone, but tied to %d" % p.dev)
		if p.dev != Player.LOST and p.dev != Player.ANY: if seen.has(p.dev): o.append("two children on controller %d" % p.dev)
		seen[p.dev] = 1
		if coats.has(p.outfit[0]): o.append("two coats alike")
		coats[p.outfit[0]] = 1; if pegs.has(p.peg): o.append("two on one peg")
		pegs[p.peg] = 1; if n > 1 and p.kname != G.NAMES[p.outfit[0]]: o.append("%s in %s" % [p.kname, G.NAMES[p.outfit[0]]])
		if n > 1 and p.dev == Player.LOST and p.nap < -0.3: o.append("asleep for ever")
		if not p in G.kids: o.append("a player who is no child")
		if not p.position.is_finite() or not p.cam.position.is_finite() or p.position.length() > 140.0: o.append("lost in space %s" % p.position)
		elif p.position.y < G.world.ground(p.position.x, p.position.z) - 0.6: o.append("under the snow (%s, %.1f)" % [p.mode, p.position.y - G.world.ground(p.position.x, p.position.z)])
		if not p.mode in ["free", "sit", "roll", "sled", "ride", "pillion", "angel"]: o.append("mode " + p.mode)
		if (p.mode == "sled") != m.sleds.any(func(q: Sled) -> bool: return q.rider == p): o.append("sled and rider disagree (%s)" % p.mode)
		var beasts: Array = [G.uni, G.dragon] + G.herd.out; var up := beasts.filter(func(q: Node3D) -> bool: return q.rider == p); if (p.mode == "ride") != (up.size() == 1) or up.size() == 1 and p.mount != up[0]: o.append("rider and mount disagree (%s, %d)" % [p.mode, up.size()])
		if (p.mode == "pillion") != (G.dragon.second == p): o.append("the back seat disagrees (%s)" % p.mode)
		if (p.mode == "roll") == p.roll.is_empty(): o.append("rolling nothing (%s)" % p.mode)
		if p.in_fight and (G.fight.state == "off" or not (p in G.fight.warm_team or p in G.fight.cool_team)): o.append("fighting nobody")
		if n > 1: for a: String in ["throw", "up", "interact"]: for e in InputMap.action_get_events("%s@%d" % [a, i]): if (e is InputEventJoypadButton or e is InputEventJoypadMotion) and e.device != p.dev: o.append("somebody else's buttons")
	if G.dragon.second and (G.dragon.rider == null or G.dragon.rider == G.dragon.second): o.append("nobody has the reins")
	if G.dragon.rider == null and G.dragon.act == "ride": o.append("a dragon that thinks somebody is on it")
	for q: Player in Desk.open_: if not is_instance_valid(q) or not q in P: o.append("a page for somebody who has gone")
	if not Desk.open_.is_empty() and n < 2: o.append("a desk, but only one of you")
	if G.kids.size() != n + 5: o.append("%d children for %d players" % [G.kids.size(), n])
	if m.sleds.size() != maxi(1, n): o.append("%d sleds for %d" % [m.sleds.size(), n])
	for q in m.sleds: if q.rider and (not is_instance_valid(q.rider) or not q.rider in P): o.append("a stranger on the sled")
	var x := G.split; var views := n if n > 1 else 0
	if x.ports.size() != views or x.eyes.size() != views or x.panes.size() != views: o.append("%d views for %d" % [x.ports.size(), n])
	for i in mini(x.panes.size(), n): if x.panes[i].who != P[i]: o.append("view %d shows somebody else" % i)
	if x.on != x.wanted(): o.append("split is %s" % x.on)
	if T.get_tree().root.disable_3d != x.on: o.append("two pictures or none")
	for k in G.fight.warm_team + G.fight.cool_team: if G.fight.state != "off" and not is_instance_valid(k): o.append("a ghost in the team")
	if G.fight.state != "off": for q in P: if q in G.fight.warm_team and q in G.fight.cool_team: o.append("on both sides")
	for q: Variant in [G.friends.talker, G.cat.pal, G.dog.pal, G.uni.pal, G.uni.rider, Shelf.who, G.dragon.pal, G.dragon.rider, G.dragon.second] + G.herd.out.map(func(q: Wild) -> Variant: return q.pal) + G.herd.out.map(func(q: Wild) -> Variant: return q.friend): if typeof(q) == TYPE_OBJECT and (not is_instance_valid(q) or not q in P): o.append("somebody remembers a player who has gone")
	for c in m.npcs: for q: Variant in [c.foe, c.prey]: if typeof(q) == TYPE_OBJECT and not is_instance_valid(q): o.append("%s is after a ghost" % c.kname)
	if not s in ["title", "play", "pause", "sleep"]: o.append("state " + s)
	if s == "play" and G.ui._menu_name != "": o.append("playing behind the page '%s'" % G.ui._menu_name)
	if s == "play" and T.get_tree().paused: o.append("playing, but stopped")
	if s == "pause" and G.ui._menu_name == "": o.append("paused without a page")
	if s == "pause" and not T.get_tree().paused: o.append("a page, but not stopped")
	return o

# ---------------------------------------------------------------- thousands of random evenings
var r := RandomNumberGenerator.new(); var log_: Array[String] = []; var bad := {}; var held := {}; var gone := {}; var tried := {}; var steps := 0
const PADS := [0, 1, 2, 3, 4, 5]
func _env(k: String, d: int) -> int: var s := OS.get_environment(k); return int(s) if s != "" else d
## The snowmen who want our cocoa are copied from patterns, which stay as long as the game runs. Those are not left lying about.
func _patterns() -> int:
	var c := 0
	for k: String in G.builds._casts: for n: Node3D in G.builds._casts[k]: c += 1 + n.get_child_count()
	return c
## After a night other unicorns may be about than before, and each of them is a few dozen nodes. There are never more than six.
func _woods() -> int:
	var c := 0
	for w in G.herd.out: c += 1 + w.find_children("*", "", true, false).size()
	return c
func t_couch_stress() -> void:
	var sd := _env("COUCH_SEED", 1); var want := _env("COUCH_STEPS", 1500); r.seed = sd; seed(sd); print("    seed %d, %d steps" % [sd, want]); var t0 := Time.get_ticks_msec(); var base := -1; var orphan0 := 0; var marks := []; var joins := 0; var leaves := 0; var most := {}; var secs := int(OS.get_environment("COUCH_SECS")) if OS.get_environment("COUCH_SECS") != "" else 85
	T.fresh(); T._hands(); G.main.using_pad = false; G.goods.cones = 9999; await _settled(); t0 = Time.get_ticks_msec()
	while steps < want and Time.get_ticks_msec() - t0 < secs * 1000:
		steps += 1; var n := G.players.size(); var before := G.players.map(func(p: Player) -> int: return p.get_instance_id()); var a: Array = _pick(); log_.append("%d %s" % [steps, a[0]]); if log_.size() > 14: log_.pop_front()
		tried[a[2]] = int(tried.get(a[2], 0)) + 1; await (a[1] as Callable).call(); await T.frames(r.randi_range(1, 14) if r.randf() < 0.9 else r.randi_range(60, 330)); if r.randf() < 0.85: _loose()
		await T.frames(2); var after := G.players.map(func(p: Player) -> int: return p.get_instance_id()); for i: int in after: joins += int(not i in before)
		for i: int in before: leaves += int(not i in after)
		most[G.players.size()] = int(most.get(G.players.size(), 0)) + 1
		for w: String in wrong(): # tell it once, with what led to it
			if not bad.has(w): bad[w] = [0, steps, log_.duplicate(), names(), G.main.state, G.ui._menu_name]
			bad[w][0] += 1
		if steps % 25 == 0: await _whose()
		if steps % 250 == 0: # everybody home: how much is left lying about?
			await _home(); var nodes := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)) - _woods(); var orph := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)) - _patterns(); if base < 0: base = nodes; orphan0 = orph
			marks.append([steps, nodes, orph, int(Performance.get_monitor(Performance.OBJECT_COUNT)), int(Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT))])
	_loose(); await _home()
	if OS.has_environment("COUCH_ORPHANS"): # what is it that nobody took away?
		for id: int in Node.get_orphan_node_ids():
			var o := instance_from_id(id) as Node; print("    left: ", o.name, " ", o.get_class(), " in ", o.get_parent().name if o.get_parent() else "nothing", " ", (o as MeshInstance3D).mesh.get_aabb().size.snappedf(0.01) if o is MeshInstance3D and o.mesh else "", " at ", (o as Node3D).position.snappedf(0.01) if o is Node3D else "")
	print("    %d steps in %.0f s: %d logged in, %d logged off; moments with 1-4 players %s" % [steps, (Time.get_ticks_msec() - t0) / 1000.0, joins, leaves, most]); print("    what was done: ", tried); print("    everybody home, [step, nodes, orphans, objects, resources]: ", marks)
	for w: String in bad: print("    WRONG %d x '%s' first at step %d, %s, state %s, page '%s'\n        %s" % [bad[w][0], w, bad[w][1], bad[w][3], bad[w][4], bad[w][5], " > ".join(bad[w][2])]); T.ok(false, "%s (%d times)" % [w, bad[w][0]])
	T.ok(bad.is_empty(), "seed %d: nothing impossible in %d steps" % [sd, steps]); if marks.size() > 1: T.ok(marks[-1][1] - base < 60 and marks[-1][2] - orphan0 < 20, "nothing left lying about (%d nodes, %d orphans more)" % [marks[-1][1] - base, marks[-1][2] - orphan0])
	T.tidy(); T._hands_off()
func _loose() -> void: # let go of everything
	for q: Array in held.keys():
		T.dev = q[0]
		if q[1] == "a": T._ja(q[2], 0.0)
		else: T._jb(q[2], false)
	held = {}; for k: int in [KEY_W, KEY_A, KEY_S, KEY_D, KEY_SHIFT, KEY_E, KEY_F, KEY_SPACE, KEY_C, KEY_R, KEY_X, KEY_Q]: T.key(k, false)
func _home() -> void:
	_loose(); await _wake()
	G.main.to_title(); await T.frames(3); while G.party.together(): G.party.leave(G.players[-1])
	G.party._wait = {}; gone = {}; T.fresh(); await T.sim(1.0); G.main.bot = false; G.main.drive = true; G.main.using_pad = false
func _safe() -> bool: return not lit() in ["Quit", "Sleep, and stop for today"]
## Does every controller still move its own child, and only that one?
func _whose() -> void:
	_loose(); if G.main.state == "pause": G.main.resume()
	if G.main.state != "play" or G.fight.state != "off": return
	for p in G.players:
		if p.mode == "sled": p.sled.dismount()
		elif p.mode in ["ride", "pillion"]: p.mount.lose(p)
		elif p.mode == "roll": G.builds.set_down(p)
	T.spread(-3, 30); G.friends.stop(); await T.sim(0.5); if G.main.state != "play": return
	for i in G.players.size():
		var P := G.players.duplicate(); if i >= P.size() or G.players.size() != P.size() or P[i].dev == Player.LOST or Desk.of(P[i]): continue      # with a page open, the stick moves about the page
		if P.any(func(p: Player) -> bool: return p.stun > 0.0 or p.plop > 0.0 or p.vel.length() > 0.3 or p.mode != "free"): return
		var z := P.map(func(p: Player) -> Vector3: return p.position); var d: int = P[i].dev
		if d < 0: T.key(KEY_W, true); await T.sim(0.35); T.key(KEY_W, false)
		else: T.dev = d; T._ja(JOY_AXIS_LEFT_Y, -1.0); await T.sim(0.35); T._ja(JOY_AXIS_LEFT_Y, 0.0)
		if G.players != P or G.main.state != "play": return
		for k in P.size(): if P[k].stun > 0.0 or P[k].plop > 0.0: return
		tried["whose hand"] = int(tried.get("whose hand", 0)) + 1; var g := P.map(func(p: Player) -> float: return G.flat(p.position - z[p.seat]).length()); await T.sim(0.3)
		var w := ""; if g[i] < 0.15: w = "a stick that moves nobody"
		for k in P.size(): if k != i and g[k] > 0.12: w = "a stick that moves somebody else"
		if w != "" and not bad.has(w): bad[w] = [0, steps, log_.duplicate() + ["hand %d of %s moved %s" % [i, devs(), g]], names(), G.main.state, G.ui._menu_name]
		if w != "": bad[w][0] += 1
func _pick() -> Array:
	var here := PADS.filter(func(d: int) -> bool: return not gone.has(d)); var d: int = here[r.randi() % here.size()] if not here.is_empty() else 0; var p: Player = G.players[r.randi() % G.players.size()]; var x := r.randf(); var m := G.main; var playing := m.state == "play"
	# mostly those who already play
	if x < 0.34:
		if r.randf() < 0.75 and p.dev >= 0: d = p.dev
		var b: int = [0, 0, 1, 1, 2, 2, 2, 3, 6, 9, 10, 11, 12, 13, 14, 7, 4][r.randi() % 17]; if m.state != "play" and not _safe() and b in [0, 1, 2]: b = JOY_BUTTON_DPAD_UP
		return ["pad %d button %d (%s, %s)" % [d, b, m.state, lit() if m.state != "play" else ""], _tapped.bind(d, b), "button"]
	if x < 0.50: # walking, looking, throwing: the hands that are on the sofa
		if r.randf() < 0.85 and p.dev >= 0: d = p.dev
		var ax := r.randi() % 6; var v := r.randf_range(-1, 1) if ax < 4 else 1.0; return ["pad %d axis %d %.1f" % [d, ax, v], func() -> void: T.dev = d; T._ja(ax, v); held[[d, "a", ax]] = 1, "stick"]
	if x < 0.60:
		var k: int = [KEY_W, KEY_A, KEY_S, KEY_D, KEY_E, KEY_F, KEY_SPACE, KEY_C, KEY_X, KEY_TAB, KEY_ESCAPE, KEY_ENTER, KEY_H, KEY_R, KEY_Q][r.randi() % 15]; if m.state != "play" and k in [KEY_ENTER, KEY_SPACE] and not _safe(): k = KEY_UP
		return ["key %s (%s, %s)" % [OS.get_keycode_string(k), m.state, lit() if m.state != "play" else ""], func() -> void: T.key(k, true); await T.frames(2); if not k in [KEY_W, KEY_A, KEY_S, KEY_D]: T.key(k, false), "key"]
	if x < 0.63: return ["mouse", func() -> void: var e := InputEventMouseMotion.new(); e.relative = Vector2(r.randf_range(-90, 90), r.randf_range(-30, 30)); e.screen_relative = e.relative; Input.parse_input_event(e), "mouse"]
	if x < 0.70: return ["pad %d dies" % d, _dies.bind(d), "off"]
	if x < 0.77 and not gone.is_empty(): var g: int = gone.keys()[r.randi() % gone.size()]; return ["pad %d back" % g, func() -> void: gone.erase(g); back(g), "back"]
	if x < 0.80: return ["two at once", func() -> void: for e: int in here.slice(0, 2): T.dev = e; T._jb(JOY_BUTTON_X, true); held[[e, "b", JOY_BUTTON_X]] = 1, "two at once"]
	if x < 0.82 and m.state in ["pause", "title"]: return ["page", func() -> void: (([G.ui.show_together.bind(G.ui.show_pause if m.state == "pause" else G.ui.show_title), G.ui.show_settings.bind(G.ui.show_pause if m.state == "pause" else G.ui.show_title), Shelf.things.bind(G.ui.show_pause if m.state == "pause" else G.ui.show_title)][r.randi() % 3]) as Callable).call(), "page"]
	if x < 0.825 and playing: return ["title", G.main.to_title, "title"]
	if m.state == "title": return ["go outside", G.main.start_play, "outside"]
	if x < 0.84 and playing: G.cfg.game = r.randi() % 3; G.cfg.rivals = r.randf() < 0.5; return ["fight %d" % G.cfg.game, G.main.start_fight, "fight"]
	if x < 0.846 and playing: return ["bed", func() -> void: G.main.sleep(), "sleep"]
	if x < 0.855 and G.fight.state == "play": return ["last seconds", func() -> void: G.fight.score = [7, 3] if r.randf() < 0.5 else [2, 7]; G.fight.time = 0.02, "round over"]
	if x < 0.875 and G.fight.state != "off": return ["leave the fight", G.fight.leave, "leave fight"]
	if not playing: return ["resume", func() -> void: if G.main.state == "pause": G.main.resume(), "resume"]
	# put somebody where there is something to do
	var w: String = ["door", "bell", "shop", "seat", "sled", "uni", "cat", "friend", "hut", "pond", "field", "field", "roll", "kitty", "each other", "dragon", "dragon", "woods", "herd"][r.randi() % 19]
	return ["%s to the %s" % [p.kname, w], _put.bind(p, w), w]
func _tapped(d: int, b: int) -> void:
	T.dev = d; T._jb(b, true); await T.frames(2)
	if r.randf() < 0.8: T.dev = d; T._jb(b, false)
	else: held[[d, "b", b]] = 1
func _dies(d: int) -> void:
	gone[d] = 1
	for q: Array in held.keys(): if q[0] == d: held.erase(q)
	await off(d)
func _put(p: Player, w: String) -> void:
	if not is_instance_valid(p) or not p in G.players or p.mode != "free" or p.in_fight: return
	var q := Vector3.INF
	match w:
		"door": q = G.days.door()
		"bell": q = G.world.bell.position + Vector3(1.2, 0, 0)
		"shop": q = Lane.front(Lane.SHOPS[r.randi() % Lane.SHOPS.size()])
		"seat": q = G.world.seats[r.randi() % G.world.seats.size()] * 1.08
		"sled": q = G.main.sleds[r.randi() % G.main.sleds.size()].position + Vector3(0.7, 0, 0)
		"uni": G.uni.met = r.randf() < 0.8 or G.uni.met; q = G.uni.position + Vector3(0.9, 0, 0)
		"dragon": # climb on, and more often than not away with it
			if not G.dragon.met: G.dragon.restore({"met": true, "title": "Rowan", "offered": true, "rides": 5})
			if G.dragon.rider and G.dragon.second or G.dragon._hatch >= 0.0: return
			var d := G.dragon; if d.rider and d.air: return
			G.turn(p, d.mount.bind(p)); if r.randf() < 0.7 and not d.air: d._take_off()
			return
		"woods": # somebody shy
			var W := G.herd.out.filter(func(x: Wild) -> bool: return not x.met); if W.is_empty(): G.herd.day = 0; G.herd.morning(); return
			q = W[0].position + Vector3(0.9, 0, 0); if r.randf() < 0.5: G.turn(p, W[0].befriend)
		"herd":
			var W := G.herd.out.filter(func(x: Wild) -> bool: return x.met and x.rider == null); if W.is_empty(): return
			G.turn(p, (W[r.randi() % W.size()] as Wild).mount.bind(p)); return
		"cat": G.cat.met = true; G.cat.trust = 2; q = G.cat.position + Vector3(0.7, 0, 0)
		"friend": q = G.main.npcs[r.randi() % 5].position + Vector3(1.0, 0, 0)
		"hut": q = Vector3(World.COCOA.x, 0, World.COCOA.y) + Basis(Vector3.UP, 0.93) * Vector3(0, 0, 1.7)
		"pond": q = Vector3(-30, 0, 2)
		"field": q = Vector3(r.randf_range(-20, 20), 0, r.randf_range(24, 40))
		"roll": G.turn(p, func() -> void: if p.can_act() and p.grounded: G.builds.start_roll(p)); return
		"kitty": if G.cat.leap.is_empty() and G.cat.act != "lap" and p.mode == "free": var s := G.world.seats[2]; G.turn(p, func() -> void: p.sit_at(s, -s)); G.cat.met = true; G.cat.trust = 2; G.cat.position = p.position + Vector3(0.6, 0, 0.6)
		"each other": q = G.players[r.randi() % G.players.size()].position + Vector3(0.6, 0, 0)
	if q == Vector3.INF: return
	q = G.world.push_out(q, 0.27); p.position = G.world.at(q.x, q.z); p.cam_yaw = r.randf() * TAU; p.yaw = p.cam_yaw; p.reset_physics_interpolation(); await T.frames(3)
	if r.randf() < 0.7: # and there they press the button
		if p.dev >= 0: T.dev = p.dev; T._jb(JOY_BUTTON_X, true); await T.frames(2); T._jb(JOY_BUTTON_X, false)
		elif p.dev != Player.LOST: T.key(KEY_E, true); await T.frames(2); T.key(KEY_E, false)

# ---------------------------------------------------------------- what how many of you can do at the same time, each with their own buttons
const KEYS := {"interact": [JOY_BUTTON_X, KEY_E], "roll": [JOY_BUTTON_Y, KEY_F], "wall": [JOY_BUTTON_RIGHT_SHOULDER, KEY_Q], "angel": [JOY_BUTTON_DPAD_DOWN, KEY_X]}
func _use(p: Player, a: String) -> void:
	if p.dev >= 0: await T.by(p.dev, KEYS[a][0])
	else: T.key(KEYS[a][1], true); await T.frames(4); T.key(KEYS[a][1], false); await T.frames(4)
func _to(p: Player, q: Vector3) -> void: p.mode = "free"; p.cool = 0.0; p.position = G.world.at(q.x, q.z); p.vel = Vector3.ZERO; p.charge = -1.0; p.reset_physics_interpolation()
func _clear(n: int) -> void: # everybody free, friends and animals out of the way
	if G.main.state == "pause": G.main.resume()
	G.friends.stop(); G.fight.leave(); G.cat.restore({"met": true, "trust": 2, "title": "Soup"}); G.cat.position = G.world.at(30, 24)
	for w in G.builds.walls.duplicate(): if not w.fort and w.alive: w.hp = 1; w.hurt()
	for p in G.players:
		if p.mode == "sled": p.sled.dismount()
		elif p.mode in ["ride", "pillion"]: p.mount.lose(p)
		elif p.mode == "roll": G.builds.set_down(p)
		elif p.mode == "angel": p.get_up()
		p.ammo = 4; p.mug = 0.0; p.stun = 0.0; p.plop = 0.0
	T.spread(0, 30); var i := 0
	for x: Npc in G.main.npcs: x.mode = "free"; x.act = "idle"; x.act_t = 999.0; x.seat = -1; x.foe = null; x.prey = null; x.position = G.world.at(-24 + i * 4, 44); x.goal = x.position; i += 1
	G.dog.position = G.world.at(26, 20); G.uni.position = G.world.at(40, 20); G.cat.met = true; G.cat.trust = 2; G.cat.title = "Soup"; await T.sim(0.3)
func t_couch_table() -> void:
	var rows := {}; var order := []
	for n in [1, 2, 3, 4]:
		await start(n); var P := G.players; var m := G.main; var put := func(what: String, c: int) -> void:
			rows["%s/%d" % [what, n]] = c
			if not what in order: order.append(what)
		G.uni.met = true; G.uni.title = "Comet"; G.uni.offered = true
		await _clear(n); for p in P: _to(p, m.sleds[p.seat].position + Vector3(0.5, 0, 0)); p.cool = 0.0
		await T.sim(0.2); for p in P: await _use(p, "interact")
		put.call("sled down Big Hill", P.filter(func(p: Player) -> bool: return p.mode == "sled").size())
		await _clear(n); for p in P: _to(p, Vector3(-32 + p.seat * 2.5, 0, 1)); p.skated = 0.0
		for p in P: T.dev = p.dev; if p.dev >= 0: T._ja(JOY_AXIS_LEFT_Y, -1.0)
		T.key(KEY_W, true); await T.sim(1.0); T.key(KEY_W, false); for p in P: T.dev = p.dev; if p.dev >= 0: T._ja(JOY_AXIS_LEFT_Y, 0.0)
		put.call("skate", P.filter(func(p: Player) -> bool: return p.skated > 0.5).size())
		await _clear(n); for p in P: await _use(p, "roll")
		put.call("roll a snowball", P.filter(func(p: Player) -> bool: return p.mode == "roll").size())
		await _clear(n); var w := G.builds.walls.size(); for p in P: await _use(p, "wall")
		put.call("build a wall", G.builds.walls.size() - w)
		await _clear(n); for p in P: await _use(p, "angel")
		put.call("snow angel", P.filter(func(p: Player) -> bool: return p.mode == "angel").size())
		await _clear(n); for p in P: _to(p, G.world.seats[p.seat * 2] * 1.1)
		await T.sim(0.2); for p in P: await _use(p, "interact")
		put.call("sit by the fire", P.filter(func(p: Player) -> bool: return p.mode == "sit").size())
		await _clear(n); var hut := Vector3(World.COCOA.x, 0, World.COCOA.y) + Basis(Vector3.UP, 0.93) * Vector3(0, 0, 1.7); var got := 0
		for p in P: _to(p, hut); await T.sim(0.1); await _use(p, "interact"); got += int(p.mug > 0.0); _to(p, Vector3(p.seat * 3, 0, 30))
		put.call("cocoa", got)
		await _clear(n); for p in P: var x: Npc = m.npcs[p.seat]; _to(p, x.position + Vector3(0, 0, 1.3)); p.cam_yaw = 0.0
		await T.sim(0.2); var heard := 0
		for p in P: G.friends.stop(); await _use(p, "interact"); heard += int(G.friends.talker == p and G.friends.who == m.npcs[p.seat]); await T.sim(0.3)
		put.call("talk to a friend, in turns", heard); G.friends.stop(); heard = 0
		for x: String in G.friends.st: G.friends.st[x] = {"i": 0, "s": "open", "day": 0, "v": 0}
		for p in P: _to(p, m.npcs[p.seat].position + Vector3(0, 0, 1.3)); p.cam_yaw = 0.0
		await T.sim(0.2); for p in P: await _use(p, "interact"); heard += int(G.friends.talker == p)
		put.call("hear a story, each their own at once", heard)
		await _clear(n); G.uni.position = G.world.at(0, 24); G.uni.yaw = 0.0; await T.sim(0.1); for p in P: _to(p, G.uni.position + Vector3([0.8, -0.8, 0.8, -0.8][p.seat], 0, 0.15 + 0.3 * int(p.seat / 2)))
		for p in P: if G.uni.rider == null: _to(p, G.uni.position + Basis(Vector3.UP, G.uni.yaw) * Vector3(0.75, 0, 0.1)); await T.frames(3); var o := G.split.panes[p.seat].ask[2].text as String if n > 1 else G.ui.prompt_l.text; await _use(p, "interact"); if p.mode != "ride": print("    %d: at the unicorn, the prompt was '%s'" % [n, o])
		for p in P: if p.mode != "ride": await _use(p, "interact")
		put.call("ride the unicorn, at once", P.filter(func(p: Player) -> bool: return p.mode == "ride").size())
		var pets := 0
		for p in P: await _clear(n); G.dog.position = p.position + Vector3(0.7, 0, 0); G.dog.mode = "follow"; G.dog.pet = 0.0; await T.frames(3); await _use(p, "interact"); pets += int(G.dog.pet > 0.0 and G.dog.pal == p)
		put.call("pet Biscuit, in turns", pets); var shops := 0; var f := Lane.front(Lane.shop("hats")); G.goods.own = {"antlers": true}; G.goods.use = {}
		for p in P:
			await _clear(n); _to(p, f); await T.sim(0.2); await _use(p, "interact"); shops += int(T.page(p) == "shop" and (n > 1 or Shelf.who == p)); Desk.clear(); if m.state == "pause": m.resume()
			await T.frames(1); await T.frames(4)
		put.call("shop, in turns", shops); var found := 0; G.goods.scatter()      # ten a day, and some of them have been picked up in passing by now
		for p in P: await _clear(n); var c: int = G.goods.cones; var q: Dictionary = {} if G.goods.wild.is_empty() else G.goods.wild[0]; if not q.is_empty(): _to(p, q.p); await T.sim(0.2); found += int(G.goods.cones > c)
		put.call("find pine cones", found)
		for g in 3:
			for rivals: bool in ([false] if n == 1 or g == 2 else [false, true]):
				await _clear(n); G.cfg.game = g; G.cfg.rivals = rivals; G.fight.begin(); await T.sim(4.2); var hit := 0
				for p in P:
					p.ammo = 3
					if p.dev >= 0: T.dev = p.dev; await T.push(JOY_AXIS_TRIGGER_RIGHT, 1.0, 0.3)
					else: var a := InputEventMouseButton.new(); a.button_index = MOUSE_BUTTON_LEFT; a.pressed = true; Input.parse_input_event(a); await T.sim(0.3); a = a.duplicate(); a.pressed = false; Input.parse_input_event(a)
				await T.sim(0.2); for p in P: hit += int(p.in_fight and int(p.tally.get("thrown", 0)) > 0)
				put.call("%s%s" % [Fight.GAMES[g], ", against each other" if rivals else ""], hit); G.fight.leave(); G.cfg.rivals = false; G.cfg.game = 0
		G.goods.own = {}; await end()
	print("    %s %s" % ["how many at the same time, of".rpad(44), "1  2  3  4"])
	for what: String in order: print("    %s %s" % [what.rpad(44), "  ".join([1, 2, 3, 4].map(func(n: int) -> String: return str(rows.get("%s/%d" % [what, n], "-"))))])
	for what: String in order: for n in [1, 2, 3, 4]: if rows.get("%s/%d" % [what, n], n) < n: T.ok(what.begins_with("ride") or what.begins_with("hear"), "%s: %d of %d" % [what, rows["%s/%d" % [what, n]], n])
	T.ok(order.size() > 14, "%d things to do tried with one to four" % order.size())

# ---------------------------------------------------------------- does it all fit
func _asked(p: Player) -> void: # the longest prompt there is, over the longest message, under a bubble
	var j: Npc = G.main.npcs[0]; j.mode = "free"; j.act = "idle"; j.act_t = 99.0; j.position = p.position + G.fwd(p.cam_yaw) * 2.0; G.friends.who = j; G.friends.talker = p; G.friends.asking = true; G.friends.lines = ["?"]; G.friends.kind = "story"; G.friends.t = 99.0; j.say("Do I tell Pip that Otis made the snowman, or do I keep it to myself?", 60.0); G.friends.who = j
func t_couch_fit() -> void:
	print("    the window the other checks run in: ", T.get_tree().root.size, ", drawn as ", T.get_viewport().get_visible_rect().size); T.get_tree().root.size = Vector2i(1280, 720); await T.frames(4); print("    this check: ", T.get_tree().root.size, ", drawn as ", T.get_viewport().get_visible_rect().size)
	for q: Array in [[2, false, "side by side"], [2, true, "stacked"], [3, false, "three"], [4, false, "four"]]:
		await start(q[0]); G.cfg.stacked = q[1]; G.split.rebuild(); T.spread(0, 30); await T.sim(0.2); var p := G.players[1]; _asked(p); await T.sim(0.4); var v := G.split.panes[1]; G.turn(p, func() -> void: G.ui.toast("Warm mittens! You pack and wind up faster for a while", 9.0)); await T.sim(0.5)
		var here := v.get_global_rect(); var ask: Rect2 = (v.ask[0] as Control).get_global_rect(); var said: Control = v.talk.values()[0].p if not v.talk.is_empty() else null; var t := v.toast_p.get_global_rect(); var parts := {"prompt": ask, "name": v.tag.get_global_rect()}; if Tray.up(v.toast_p): parts["message"] = t
		if said and said.visible: parts["bubble"] = said.get_global_rect()
		parts["snowballs"] = Rect2(here.end - Vector2(150, 58), Vector2(150, 58)); var clash := []
		for k: String in parts: if not here.grow(1).encloses(parts[k]): clash.append("%s sticks out (%d of %d wide)" % [k, parts[k].size.x, here.size.x])
		for k: String in parts: for l: String in parts: if k < l and (parts[k] as Rect2).intersects(parts[l]): clash.append("%s on %s" % [k, l])
		T.ok(v.ask[0].visible and clash.is_empty(), "%s, view %d x %d, prompt '%s' / '%s': %s (gap)" % [q[2], here.size.x, here.size.y, v.ask[2].text, v.ask[5].text, clash]); G.friends.stop()
		G.fight.begin(); await T.sim(4.2); G.ui.banner("This round goes to the Snowcaps", "0 - 1\nTry this: right click just before a snowball lands, and you catch it", 9.0); await T.sim(0.4); var over := []
		for w: Pane in G.split.panes: for c: Control in [G.ui.score_p, G.ui.ban]: if Tray.up(c) and c.get_global_rect().intersects(w.tag.get_global_rect()): over.append("%s under the %s" % [w.tag_l.text, "score" if c == G.ui.score_p else "banner"])
		T.ok(over.is_empty(), "%s, in a match: every name can be read %s (gap)" % [q[2], over]); G.fight.leave(); G.cfg.stacked = false; await end()
func _pose(n: int) -> void:
	await T.crew(n); T._cap(true); G.world.set_time(0.12); var P := G.players; for i in n: T._look(P[i], 24.0 + i * 3.0, 35.0 + i, -PI / 2 + 0.3 * i)
	T._look(P[1], 0, 13.0, 0.3); _asked(P[1]); G.turn(P[0], func() -> void: G.ui.toast("Warm mittens! You pack and wind up faster for a while", 20.0)); await T.wait(1.4)
func s_couch_side() -> void: await _pose(2)
func s_couch_stack() -> void: G.cfg.stacked = true; await _pose(2)
func s_couch_four() -> void: G.cfg.stacked = false; await _pose(4)
func t_couch_stress2() -> void: OS.set_environment("COUCH_SEED", "2"); await t_couch_stress()
func t_couch_stress3() -> void: OS.set_environment("COUCH_SEED", "3"); await t_couch_stress()
func t_couch_stress4() -> void: OS.set_environment("COUCH_SEED", "4"); await t_couch_stress()
func t_couch_stress5() -> void: OS.set_environment("COUCH_SEED", "5"); await t_couch_stress()

# ---------------------------------------------------------------- can these checks see anything at all? Break things on purpose.
func t_couch_control() -> void:
	await start(3); var P := G.players; T.ok(wrong().is_empty(), "a sound evening: nothing to report %s" % [wrong()]); var m := G.main
	for q: Array in [["two on one controller", func() -> void: P[2].dev = 3, func() -> void: P[2].dev = 5], ["a seat mixed up", func() -> void: P[1].seat = 2, func() -> void: P[1].seat = 1], ["still somebody's turn", func() -> void: G.acting = true, func() -> void: G.acting = false],
		["on a sled that is not there", func() -> void: P[1].mode = "sled", func() -> void: P[1].mode = "free"], ["a view too few", func() -> void: G.split.panes.pop_back().queue_free(), func() -> void: G.split.rebuild()], ["playing behind a page", func() -> void: G.ui._menu_name = "shop", func() -> void: G.ui._menu_name = ""],
		["a friend remembers somebody who has gone", func() -> void: var x := Player.new(); G.friends.talker = x; x.free(), func() -> void: G.friends.talker = null], ["a sled too many", func() -> void: m.add_sled(3), func() -> void: m.drop_sled()]]:
		(q[1] as Callable).call(); var w := wrong(); T.ok(not w.is_empty(), "%s: seen %s" % [q[0], w.slice(0, 2)]); (q[2] as Callable).call(); await T.frames(2)
	bad = {}; P[1].dev = 5; P[2].dev = 3; await _whose(); T.ok(not bad.is_empty(), "two controllers swapped behind the game's back: seen %s" % [bad.keys()]); P[1].dev = 3; P[2].dev = 5; G.party.claim(); bad = {}; await end()

## Nothing but coming and going, as fast as it can be done, whatever is going on. The four seconds of grace are cut short.
func t_couch_churn2() -> void: await t_couch_churn(22)
## Until everything that is made once, in the background, has been made: the shop, its customers, whatever comes next. Then the counting can begin.
func _settled() -> void:
	T.play(); G.players[0].position = Lane.front(Lane.shop("grocer"))      # the shop is set up when somebody comes near
	var was := -1; var same := 0
	for i in 90:
		await T.sim(1.0); var n := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)); same = same + 1 if absi(n - was) < 3 else 0; was = n
		if same >= 5 and MK._jobs.is_empty(): break
func t_couch_churn(sd := 21) -> void:
	r.seed = sd; seed(sd); var t0 := Time.get_ticks_msec(); var n := {"in": 0, "off": 0, "back": 0, "gone": 0, "events": 0}; var where := {}; T.fresh(); T._hands(); G.main.using_pad = false; bad = {}; gone = {}; await _settled(); await _home(); await T.sim(1.0); var n0 := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)); var o0 := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
	while n.gone <= 300 and Time.get_ticks_msec() - t0 < 160000:
		n.events += 1; var m := G.main; var d := r.randi() % 7; var w := G.players.size(); var x := r.randf(); var what := ""
		if gone.has(d): gone.erase(d); back(d); n.back += 1; what = "back %d" % d
		elif x < 0.45: what = "press %d" % d; T.dev = d; T._jb(JOY_BUTTON_LEFT_STICK, true); await T.frames(1); T._jb(JOY_BUTTON_LEFT_STICK, false); await T.frames(9)
		elif x < 0.80: what = "off %d" % d; gone[d] = 1; await off(d); n.off += 1
		elif m.state == "play" and x < 0.90: # something to be in the middle of
			var p := G.players[r.randi() % w]; var k := r.randi() % 5; what = "do %d" % k
			if p.mode == "free" and not p.in_fight and p.can_act():
				match k:
					0: if m.sleds[-1].rider == null: m.sleds[-1].mount(p)
					1: G.uni.met = true; G.turn(p, G.uni.mount.bind(p))
					2: G.turn(p, func() -> void: G.builds.start_roll(p))
					3: var s: Vector3 = G.world.seats[p.seat]; G.turn(p, func() -> void: p.sit_at(s, -s))
					4: p.lie_down()
		elif m.state == "play":
			what = ["pause", "fight", "shop", "title"][r.randi() % 4]
			match what:
				"pause": G.party.by = d; m.pause()
				"fight": G.cfg.game = r.randi() % 3; m.start_fight()
				"shop": G.be(G.players[r.randi() % w]); m._shop("hats"); G.home()
				"title": m.to_title()
		elif m.state == "pause":
			what = "resume"; m.resume()
			if r.randf() < 0.5: G.fight.leave()
		elif m.state == "title": what = "outside"; m.start_play()
		log_.append("%d %s" % [n.events, what]); if log_.size() > 14: log_.pop_front()
		for p in G.players: if p.dev == Player.LOST and r.randf() < 0.5: p.nap = minf(p.nap, 0.02)
		await T.frames(3); n["in"] += maxi(0, G.players.size() - w); n.gone += maxi(0, w - G.players.size()); where[m.state] = int(where.get(m.state, 0)) + 1
		for q: String in wrong():
			if not bad.has(q): bad[q] = [0, n.events, log_.duplicate(), names(), m.state, G.ui._menu_name]
			bad[q][0] += 1
	await _home(); print("    seed %d, %.0f s: %s, while %s" % [sd, (Time.get_ticks_msec() - t0) / 1000.0, n, where])
	for q: String in bad: T.ok(false, "%s, %d times, first at event %d (%s, state %s, page '%s'): %s" % [q, bad[q][0], bad[q][1], bad[q][3], bad[q][4], bad[q][5], " > ".join(bad[q][2])])
	T.ok(n["in"] > 150 and n.gone > 150, "seed %d: enough coming and going to mean something (%d in, %d out)" % [sd, n["in"], n.gone]); T.ok(bad.is_empty(), "seed %d: nothing impossible" % sd); var n1 := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)); var o1 := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)); T.ok(n1 - n0 < 120 and o1 - o0 < 120, "nothing piles up: %d nodes and %d orphans more after %d came (one for each would be a leak; about 48 are made once and kept)" % [n1 - n0, o1 - o0, n["in"]]); T.tidy(); T._hands_off()

## Ten seconds away. Who stayed behind, and what were their hands doing?
func t_couch_back() -> void:
	for q: Array in [["keyboard, sitting still", -1, false], ["keyboard, walking", -1, true], ["another controller", 1, false]]:
		for doing: String in ["walk", "ride", "sled", "shop", "play"]:
			await start(2); if q[1] == 1: G.party._take(G.players[0], 1); G.party.claim(); await T.by(1, JOY_BUTTON_LEFT_STICK)
			var o: Array = G.players[1].outfit.duplicate(); var me := G.players[0]; await _do(doing, G.players[1]); await off(3); await _pass(9.5); if q[2]: T.key(KEY_W, true)
			await _pass(0.5); await T.by(3, JOY_BUTTON_LEFT_STICK); await T.frames(12); T.key(KEY_W, false); var two := G.players.size() == 2
			T.ok(two and G.players[1].outfit == o and wrong().is_empty(), "%s stays, the other was at '%s' and presses a button after ten seconds: %s %s" % [q[0], doing, "two again" if two else "the controller took over the child of whoever stayed (%s)" % ("now answers to pad %d" % G.pad.id if G.main.using_pad and me == G.players[0] else "?"), wrong()]); await end()

# ---------------------------------------------------------------- pictures of the new pages
func s_couch_pause() -> void: await start(3); G.main.start_fight(); await T.sim(1.0); G.main.pause(); G.party.by = 3; G.players[2].quiet = 400.0; G.ui.show_pause(); await T.wait(0.6)
func s_couch_who() -> void: await start(4); G.main.pause(); G.party.by = 3; G.players[2].quiet = 400.0; G.players[1].title = "Xbox Series X Controller"; G.players[2].title = "PS5 Controller"; G.players[3].title = "Nintendo Switch Pro Controller"; G.party.pages.list(G.ui.show_pause); await T.wait(0.6)
func s_couch_close() -> void: await start(4); G.main.pause(); G.party.by = 3; G.party.pages.sure(G.players[2], G.ui.show_pause); await T.wait(0.6)
func s_couch_ask() -> void: await start(4); G.players[3].brand = Pad.NINTENDO; G.main.pause(); G.party.by = 3; G.ui.show_fight(G.main.resume); await T.frames(3); button("Playful").pressed.emit(); await T.wait(1.0); await T.by(5, JOY_BUTTON_A); await T.wait(0.3)
func s_couch_shop() -> void: await start(3); G.main.state = "pause"; T.get_tree().paused = true; G.party.by = 3; Shelf.who = G.players[1]; Shelf.open("hats"); G.players[1].quiet = 30.0; await T.wait(0.6)
