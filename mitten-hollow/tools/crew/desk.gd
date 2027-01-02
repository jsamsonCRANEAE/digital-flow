extends RefCounted
## Everybody has their own menu, in their own part of the screen, and the others play on.
## groups: desk_last desk_own desk_walk,desk_shop desk_all desk_fit desk_leave
var T: Node

func start(n: int) -> void: T.fresh(); T._hands(); G.cfg.rivals = false; G.cfg.stacked = false; await T.crew(n); T.spread(0, 30); await T.sim(0.3)
func end() -> void:
	Desk.clear(); if G.main.state == "pause": G.main.resume()
	G.fight.leave(); T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
func at(i: int) -> Desk: return Desk.of(G.players[i])
func buttons(d: Desk) -> Array: return d.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return not b.is_queued_for_deletion() and not d.menu.get_children().any(func(c: Node) -> bool: return c.is_queued_for_deletion() and c.is_ancestor_of(b)))
func lit(d: Desk) -> String: var f := d.focus(); return (f as Button).text if f is Button else str(f)
func pick(dev: int, i: int, text: String) -> void: # with nothing but the D-pad and A
	for k in 24:
		var d := at(i); if d == null or lit(d).begins_with(text): break
		var to: Button = null; for x: Button in buttons(d): if x.text.begins_with(text): to = x
		var f := d.focus(); if to == null or f == null: break
		var e := to.get_global_rect().get_center() - f.get_global_rect().get_center(); await T.by(dev, (JOY_BUTTON_DPAD_DOWN if e.y > 0.0 else JOY_BUTTON_DPAD_UP) if absf(e.y) > 6.0 else (JOY_BUTTON_DPAD_RIGHT if e.x > 0.0 else JOY_BUTTON_DPAD_LEFT))
	T.ok(at(i) != null and lit(at(i)).begins_with(text), "the D-pad finds '%s'" % text); await T.by(dev, JOY_BUTTON_A); await T.frames(3)

func t_desk_own() -> void:
	await start(4); var P := G.players; var m := G.main; await T.by(3, JOY_BUTTON_START); await T.frames(3)
	T.ok(at(1) != null and at(1).page == "pause" and m.state == "play" and not T.get_tree().paused, "the second player pauses, and only they do (%s)" % m.state); T.ok(G.ui._menu_name == "", "no page for everybody"); T.ok(lit(at(1)) == "Back to the snow", "their first button is lit (%s)" % lit(at(1)))
	var z := P[2].position; T.dev = 5; await T.push(JOY_AXIS_LEFT_Y, -1.0, 0.8); T.ok(G.flat(P[2].position - z).length() > 1.0, "the third walks on (%.1f m)" % G.flat(P[2].position - z).length()); T.ok(lit(at(1)) == "Back to the snow", "and does not move anything in that menu")
	z = P[1].position; T.dev = 3; await T.push(JOY_AXIS_LEFT_Y, 1.0, 0.25); T.ok(lit(at(1)) != "Back to the snow", "their own stick does (%s)" % lit(at(1))); await T.sim(0.4); T.ok(G.flat(P[1].position - z).length() < 0.05, "while their child stands still"); T.dev = 3; T._ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await T.sim(0.4); T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await T.sim(0.2); T.ok(P[1].charge < 0.0 and P[1].ammo == 3, "and throws nothing")
	await T.by(7, JOY_BUTTON_START); await T.frames(2); T.key(KEY_ESCAPE, true); T.key(KEY_ESCAPE, false); await T.frames(4); T.ok(at(3) != null and at(0) != null and at(2) == null and at(1).page == "pause", "three of them at once, the third still plays"); T.ok(at(0).page == "pause", "the keyboard has one as well")
	T.dev = 7; await T.push(JOY_AXIS_LEFT_Y, 1.0, 0.2); T.ok(lit(at(3)) != "Back to the snow" and at(1).held() and at(0).held() and lit(at(0)) == "Back to the snow", "whoever moves in theirs takes nobody's place in the others' (%s, %s, %s)" % [lit(at(0)), lit(at(1)), lit(at(3))]); await T.by(3, JOY_BUTTON_B); await T.frames(2); T.ok(at(1) == null and at(3) != null, "B closes your own, not the others'"); T.dev = 3; z = P[1].position; await T.push(JOY_AXIS_LEFT_X, 1.0, 0.8); T.ok(G.flat(P[1].position - z).length() > 1.0, "and you walk again (%.1f m)" % G.flat(P[1].position - z).length()); await T.by(7, JOY_BUTTON_START); await T.frames(2); T.ok(at(3) == null, "the pause button closes it, too"); T.key(KEY_ESCAPE, true); T.key(KEY_ESCAPE, false); await T.frames(3); T.ok(at(0) == null and Desk.open_.is_empty(), "and so does Esc")
	T.ok(P.all(func(p: Player) -> bool: return p.grounded or p.vy < 0.0), "nobody has hopped by accident"); await end()
	# alone, everything is as it was
	T.fresh(); T._hands(); T.play(); m.using_pad = true; await T.sim(0.3); await T.by(0, JOY_BUTTON_START); T.ok(m.state == "pause" and T.get_tree().paused and G.ui._menu_name == "pause" and Desk.open_.is_empty(), "alone, the hollow waits for you (%s)" % m.state); m.resume(); T._hands_off(); m.using_pad = false

func t_desk_walk() -> void: # through all the pages of your own, and back
	await start(3); var p := G.players[1]; G.goods.own = {"antlers": true, "bunny": true, "globe": true}; await T.by(3, JOY_BUTTON_START); await T.frames(3); await pick(3, 1, "Clothes"); T.ok(at(1).page == "clothes", "your own clothes"); var was: Array = p.outfit.duplicate(); var other: Array = G.players[2].outfit.duplicate(); await T.by(3, JOY_BUTTON_A); await T.frames(3); T.ok(p.outfit[0] != was[0] and G.players[2].outfit == other, "A: the next coat, for you alone")
	await pick(3, 1, "Skin"); T.ok(p.outfit[4] == (was[4] + 1) % 10 and lit(at(1)).begins_with("Skin"), "skin, in the middle of the game (%s)" % lit(at(1))); await T.by(3, JOY_BUTTON_B); await T.frames(3); T.ok(at(1).page == "pause", "B: back to your menu"); await pick(3, 1, "Your things"); T.ok(at(1).page == "things" and Shelf.who != p, "your things (%s)" % at(1).page); var b: Button = null; for x: Button in buttons(at(1)): if x.has_meta("item") and x.get_meta("item") == "bunny": b = x
	T.ok(b != null, "the rabbit ears are among them"); at(1).run(at(1).pick.bind(b)); await T.frames(3); await T.by(3, JOY_BUTTON_A); await T.frames(3); T.ok(p.outfit[2] == 6 and G.players[0].outfit[2] != 6, "and on your head, nobody else's"); await T.by(3, JOY_BUTTON_B); await T.frames(2); await pick(3, 1, "Diary"); T.ok(at(1).page == "diary", "the diary"); await T.by(3, JOY_BUTTON_START); await T.frames(2); T.ok(at(1) == null, "the pause button goes straight back to the snow"); G.goods.own = {}; await end()
func t_desk_shop() -> void: # two in two shops, the third throws snowballs
	await start(3); var P := G.players; G.goods.own = {}; G.goods.cones = 80; var f := Lane.front(Lane.shop("hats")); var g := Lane.front(Lane.shop("bakery")); P[1].position = G.world.at(f.x, f.z); P[2].position = G.world.at(g.x, g.z); await T.sim(0.5); await T.by(3, JOY_BUTTON_X); await T.by(5, JOY_BUTTON_X); await T.frames(4)
	T.ok(at(1) != null and at(2) != null and at(1).page == "shop" and at(2).page == "shop" and G.main.state == "play", "two of you in two shops at once"); T.ok(buttons(at(1)).size() != buttons(at(2)).size() or lit(at(1)) != lit(at(2)), "with different things on the shelf"); await T.by(3, JOY_BUTTON_A); await T.frames(4); T.ok(G.goods.own.size() == 1 and P[1].outfit[2] >= 5 and P[2].outfit[2] < 5, "the second buys a hat and wears it (%s)" % [G.goods.own.keys()])
	await T.by(5, JOY_BUTTON_A); await T.frames(4); T.ok(P[2].warm > 0.0 and P[1].warm <= 0.0, "the third eats a bun"); await T.by(3, JOY_BUTTON_B); await T.by(5, JOY_BUTTON_B); await T.frames(3); T.ok(Desk.open_.is_empty(), "and out into the street"); G.goods.own = {}; await end()

func t_desk_all() -> void: # what is about everybody still asks everybody
	await start(3); var m := G.main; await T.by(3, JOY_BUTTON_START); await T.by(5, JOY_BUTTON_START); await T.frames(3); await pick(3, 1, "Settings"); T.ok(m.state == "pause" and G.ui._menu_name == "settings" and at(1) == null, "settings are for everybody: the game waits (%s, %s)" % [m.state, G.ui._menu_name]); T.ok(at(2) != null and not at(2).is_visible_in_tree(), "the third's own page waits, too"); await T.by(3, JOY_BUTTON_B); await T.frames(2); T.ok(G.ui._menu_name == "pause", "back to the pause for everybody"); await T.by(3, JOY_BUTTON_START); await T.frames(3)
	T.ok(m.state == "play" and at(2) != null and at(2).is_visible_in_tree() and at(2).page == "pause", "and the third finds their page where it was"); await T.by(5, JOY_BUTTON_B); await T.frames(2)
	await T.by(3, JOY_BUTTON_START); await T.frames(2); await pick(3, 1, "Title"); T.ok(G.ui._menu_name == "ask" and m.state == "pause", "going to the title page asks the others first"); await T.wait(1.0); await T.by(5, JOY_BUTTON_B); await T.frames(3); T.ok(m.state == "play" and Desk.open_.is_empty(), "one minds: everybody plays on")
	var d := G.days.door(); G.players[1].position = G.world.at(d.x, d.z); await T.sim(0.3); await T.by(3, JOY_BUTTON_Y); await T.frames(3); T.ok(at(1) != null and at(1).page == "bed" and m.state == "play", "the page by the bed is your own"); await T.by(3, JOY_BUTTON_A); await T.frames(3); T.ok(G.ui._menu_name == "ask", "sleeping is not"); await T.wait(1.0); await T.by(5, JOY_BUTTON_A); T.key(KEY_ENTER, true); T.key(KEY_ENTER, false); await T.wait(0.7); T.ok(m.state == "sleep", "everybody says yes: good night"); await T.wait(6.5); T.ok(m.state == "play" and Desk.open_.is_empty(), "and good morning (%s)" % m.state); await end()
	# a snowball fight begins while somebody reads
	await start(3); await T.by(3, JOY_BUTTON_START); await T.frames(2); m.start_fight(); await T.sim(0.5); T.ok(at(1) == null and G.players[1].in_fight, "the bell closes your book"); await T.by(5, JOY_BUTTON_START); await T.frames(3); T.ok(at(2) != null and buttons(at(2)).any(func(b: Button) -> bool: return b.text == "Leave the fight"), "in a fight you can leave it from your own menu"); await end()

func t_desk_leave() -> void: # whoever is reading switches off, or goes in, or somebody else comes
	await start(4); await T.by(5, JOY_BUTTON_START); await T.frames(2); T.dev = 5; Input.joy_connection_changed.emit(5, false); await T.sim(0.3); T.ok(at(2) != null, "a controller goes quiet: the page stays for a moment"); await T.sim(4.5); T.ok(G.players.size() == 3 and Desk.open_.is_empty(), "then both go in"); await T.by(7, JOY_BUTTON_START); await T.frames(2); T.ok(at(2) != null, "the last one moves up a place, with a menu of their own"); await pick(7, 2, "Go in"); await T.frames(3); T.ok(G.players.size() == 2 and Desk.open_.is_empty() and G.main.state == "play", "going in by yourself (%d left)" % G.players.size())
	await T.by(3, JOY_BUTTON_START); await T.frames(2); await T.by(9, JOY_BUTTON_A); await T.sim(0.3); T.ok(G.players.size() == 3 and at(1) != null and at(1).page == "pause", "somebody joins while you read: your page stays open"); await T.frames(3); var r := Rect2(at(1).position, at(1).size); var q: Pane = G.split.panes[1]; T.ok(r.is_equal_approx(Rect2(q.position, q.size)), "and moves with your view (%s)" % r); await pick(3, 1, "Go in"); await T.frames(3); T.ok(G.players.size() == 2, "goodbye"); await end()

func t_desk_last() -> void: # everybody else goes home while you are reading
	await start(2); var p := G.players[0]; T.key(KEY_ESCAPE, true); T.key(KEY_ESCAPE, false); await T.frames(3); T.ok(at(0) != null, "a page of your own"); G.party.leave(G.players[1]); await T.frames(3); T.ok(Desk.open_.is_empty() and not G.split.on, "one view again, and no page that nobody can see"); await T.sim(0.5); var z := p.position; T.key(KEY_W, true); await T.sim(0.6); T.key(KEY_W, false); T.ok(G.flat(p.position - z).length() > 0.5, "and your hands are yours (%.1f m)" % G.flat(p.position - z).length()); await end()

## Every page of your own has to fit into a quarter of a television, and be as large as it can.
func t_desk_fit() -> void:
	await start(4); var p := G.players[1]; for q: Array in Goods.LIST: if Goods.keeps(q): G.goods.own[q[0]] = true
	G.cat.met = true; G.cat.trust = 2; G.cat.title = "Marshmallow"; G.uni.met = true; G.uni.title = "Sir Sparkle"; G.uni.rides = 9; G.dragon.restore({"met": true, "title": "Marmalade", "offered": true, "rides": 9}); G.herd.found = Herd.KINDS.keys(); for n: String in G.friends.st: G.friends.st[n].i = 2; G.friends.st[n].open = true      # everybody there is, with everything to say
	var o := {}; var pages := {"pause": Desk.pause, "clothes": Desk.clothes.bind(Desk.pause), "things": Shelf.things.bind(Desk.pause), "diary": G.ui.show_diary.bind(Desk.pause), "friends": G.ui.show_friends.bind(Desk.pause), "animals": G.ui.show_animals.bind(Desk.pause), "bed": G.ui.show_bed.bind(G.main.resume), "names": G.ui.show_names.bind(G.main.resume), "dragon": G.dragon.name_page.bind(G.main.resume), "letter": G.visit._letter}
	for s: Array in Lane.SHOPS: pages["shop " + s[0]] = Shelf.open.bind(s[0])
	pages["camera present"] = Shelf.open.bind("film"); pages["films"] = func() -> void: cameras_(); Shelf.open("film")      # the first visit, and the one when you have them all
	var shot := {"n": 1, "cam": "hassel", "film": "velvia", "f": 2.8, "t": 125.0, "by": "Juniper", "day": 12, "who": ["Juniper", "the cat", "Biscuit", "Otis"], "where": "pond", "w": 1280, "h": 1280, "file": "x.jpg"}
	pages["cameras"] = CamPage.cameras.bind(Desk.pause, "leica", "It's yours. It has been waiting for somebody like you."); pages["assignments"] = CamPage.errands.bind(Desk.pause); pages["album"] = CamPage.album.bind(Desk.pause, 0); pages["picture"] = CamPage.picture.bind(Desk.pause, shot, 0)
	pages.erase("shop film"); G.snap.restore({}); for i in 20: G.snap.album.append(shot.merged({"n": i + 1}, true))
	for n: String in pages:
		Desk.lay(p, pages[n]); await T.frames(4); var d := at(1); var c: Control = null; for x: Control in d.menu.get_children(): if not x.is_queued_for_deletion(): c = x
		o[n] = [snappedf(minf(1.0, minf(640.0 / (c.size.x + 14.0), 360.0 / (c.size.y + 20.0))), 0.01), c.size]; T.ok(c.position.x >= -1.0 and c.position.y >= -1.0 and c.get_rect().end.x <= d._port.size_2d_override.x + 1.0 and c.get_rect().end.y <= d._port.size_2d_override.y + 1.0, "%s: all of it is there, at %d%% on a 720p quarter (%d x %d)" % [n, roundi(o[n][0] * 100.0), c.size.x, c.size.y])
		T.ok(o[n][0] >= 0.55, "%s: large enough to read" % n)
	G.herd.found = []; G.dragon.restore({}); G.uni.restore({}); G.goods.own = {}; G.snap.restore({}); await end()
func cameras_() -> void: for c: String in Gear.ORDER: G.snap.cams[c] = true

func s_desk_four() -> void:
	await T.crew(4); G.goods.cones = 64; for q: String in ["antlers", "bunny", "globe", "train", "midnight", "crown"]: G.goods.own[q] = true
	Desk.lay(G.players[1], Desk.pause); Desk.lay(G.players[2], Shelf.things.bind(Desk.pause)); Desk.lay(G.players[3], Desk.clothes.bind(Desk.pause)); G.ui.hush(); await T.frames(10)
func s_desk_two() -> void: await T.crew(2); G.goods.cones = 64; Desk.lay(G.players[1], Shelf.open.bind("hats")); G.ui.hush(); await T.frames(10)
func s_desk_friends() -> void:
	await T.crew(4); G.cat.met = true; G.cat.trust = 2; G.cat.title = "Marshmallow"; G.uni.met = true; G.uni.title = "Sir Sparkle"; G.dragon.restore({"met": true, "title": "Rowan", "offered": true, "rides": 9}); G.herd.found = ["fern", "conker", "midnight"]
	Desk.lay(G.players[1], G.ui.show_friends.bind(Desk.pause)); Desk.lay(G.players[2], G.dragon.name_page.bind(G.main.resume)); Desk.lay(G.players[3], G.ui.show_animals.bind(Desk.pause)); G.ui.hush(); await T.frames(10)
