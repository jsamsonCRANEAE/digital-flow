extends RefCounted
## The first hour of somebody who has read nothing: what is told, when, for how long, and what is never told at all.
## groups: firsthour_guide firsthour_guest firsthour_page firsthour_anew firsthour_fit firsthour_untold firsthour_menus firsthour_news,firsthour_newsfight firsthour_newsviews
var T: Node

var log_: Array = []      # [second, what kind of text, the text, how long it stayed, cut short by the next one?]
var _open := {}           # what is up right now
var _clock := 0.0; var _most := 0; var _most_at := 0.0; var _most_what := []; var _words_most := 0; var _was := {}

## A first start: no save, nobody has met anybody, and the guide has never run.
func newcomer(pad := false) -> void:
	T.fresh(); G.party.shut(); G.cat.restore({}); G.cat.met = false; G.cat.morning(); G.goods.restore({}); G.goods.been = false; G.goods._hint = 80.0; G.uni.restore({}); G.uni.morning(); G.santa.restore({}); G.santa._gone(25.0)
	if _was.is_empty(): for q: String in ["met", "dots", "learned"]: _was[q] = G.cfg.get(q)
	for q: String in ["met", "dots"]: G.cfg.erase(q)
	G.cfg.learned = {}; G.main.lesson._on.values().map(func(o: Dictionary) -> void: if is_instance_valid(o.card): o.card.queue_free()); G.main.lesson._on = {}
	G.friends._hint = false; G.ui.list_open = true; G.main.done = {}; G.main.finale = false; G.main.stats = {"fights": 0, "wins": 0, "hits": 0}
	G.main._posts(); var p := G.player; p.mode = "free"; p.position = G.world.at(3.6, 4.4); p.yaw = 0.7; p.cam_yaw = 0.7; p.cam_pitch = -0.16; p.vel = Vector3.ZERO; p.ammo = 3; p.warm = 0.0; p.mug = 0.0; p._focus = Vector3.ZERO; G.dog.position = G.world.at(4.8, 3.0); G.dog.mode = "follow"
	G.main.to_title(); G.main.using_pad = pad; G.ui._toast = 0.0; G.ui._ban = -1.0; for k: Node3D in G.ui.bubbles: G.ui.bubbles[k].t = 0.0
	G.main.drive = true; await T.frames(3)
	log_ = []; _open = {}; _clock = 0.0; _most = 0; _words_most = 0
func gone() -> void:
	for a: String in G.main.acts: Input.action_release(a)
	G.main.drive = false; G.main.using_pad = false; G.fight.leave(); G.ui.list_open = true; G.main._guide = 0; G.ui.hush()
	for q: String in _was:
		if _was[q] == null: G.cfg.erase(q)
		else: G.cfg[q] = _was[q]
	if not G.cfg.has("met"): G.cfg.met = true
	_was = {}

static func words(t: String) -> int: return t.replace("\n", " ").split(" ", false).size()
## Everything somebody could read this moment, apart from the list and the little line at the bottom.
func reading() -> Dictionary:
	var u := G.ui; var o := {}
	if u._toast > 0.0: o["toast|" + u.toast_l.text] = 1
	var c: String = G.main.lesson.card(G.players[0]); if c != "": o["lesson|" + c] = 1
	if u.ban.visible and u._ban > 0.0: o["banner|" + u.ban_a.text + ": " + u.ban_b.text] = 1
	if u.prompt.visible: o["prompt|" + u.prompt_k.text + " " + u.prompt_l.text + ((" / " + u.prompt_k2.text + " " + u.prompt_l2.text) if u.prompt_l2.text != "" else "")] = 1
	for k: Node3D in u.bubbles: if u.bubbles[k].t > 0.0 and u.bubbles[k].p.visible: o["says|" + str(k.kname) + ": " + u.bubbles[k].s] = 1
	return o
func note(dt: float) -> void:
	_clock += dt; var now := reading()
	for q: String in now: if not _open.has(q): _open[q] = _clock
	for q: String in _open.keys(): if not now.has(q):
		var a := q.split("|", true, 1); var cut: bool = a[0] == "toast" and now.keys().any(func(x: String) -> bool: return x.begins_with("toast|")); log_.append([_open[q], a[0], a[1], _clock - _open[q], cut]); _open.erase(q)
	var n := 0; for q: String in now: n += words(q.split("|", true, 1)[1])
	if n > _words_most: _words_most = n
	if now.size() > _most: _most = now.size(); _most_at = _clock; _most_what = now.keys()
func sim(sec: float) -> void: await T.sim(sec, note.bind(1.0 / 60.0))
func close_log() -> void:
	for q: String in _open: var a := q.split("|", true, 1); log_.append([_open[q], a[0], a[1], _clock - _open[q], false])
	_open = {}; log_.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
func tell(kinds := ["toast", "banner"]) -> void:
	for q: Array in log_: if q[1] in kinds: print("    %5.1f s  %-6s %4.1f s for %2d words%s  %s" % [q[0], q[1], q[3], words(q[2]), "  CUT" if q[4] else "", (q[2] as String).replace("\n", " / ")])
func said(what: String) -> float:
	for q: Array in log_: if what in q[2]: return q[3]
	return 0.0
const GUIDE := {"walk": "Walk with", "pet": "Biscuit is waiting", "throw": "to wind up", "pack": "to pack more", "roll": "grows as it rolls"}
func seen_() -> Array: return GUIDE.keys().filter(func(q: String) -> bool: return log_.any(func(e: Array) -> bool: return e[1] == "lesson" and GUIDE[q] in e[2]) or _open.keys().any(func(e: String) -> bool: return GUIDE[q] in e))
func now_() -> String: return G.main.lesson.card(G.players[0])
## The next card, as soon as the messages before it have been read.
func next_(what: String, longest := 12.0) -> String:
	var t := 0.0
	while t < longest and not what in now_(): await sim(0.25); t += 0.25
	return now_()
## Do what the card says, with real buttons of whatever is in this hand.
func obey(step: String, a := "") -> void:
	var p := G.player
	match step:
		"walk": Input.action_press(p.act("up")); await sim(1.6); Input.action_release(p.act("up"))
		"pet": T.at(8, 42, 0); G.dog.mode = "follow"; G.dog.position = G.world.at(8, 41.0); await sim(0.6); T.ok(G.ui.prompt_l.text == "Pet Biscuit", "beside Biscuit the prompt is about him"); Input.action_press(p.act("interact")); await sim(0.2); Input.action_release(p.act("interact"))
		"throw": p.ammo = 3; Input.action_press(p.act("throw")); await sim(0.7); Input.action_release(p.act("throw"))
		"pack": Input.action_press(p.act("pack")); await sim(1.2); Input.action_release(p.act("pack"))
		"roll": T.at(6, 34, 0); await sim(0.3); Input.action_press(p.act("roll")); await sim(0.1); Input.action_release(p.act("roll")); Input.action_press(p.act("up")); await sim(2.5); Input.action_release(p.act("up")); G.builds.set_down(p)
	await sim(0.5)

func t_firsthour_guide() -> void: # everybody gets the first lesson, whatever they do first, and each line stays until it is done
	await newcomer(); G.main.start_play(); await sim(2.5); T.ok("Walk with W A S D and" in now_() and "Mouse" in now_(), "first of all: how to walk (%s)" % now_()); await sim(45.0); T.ok("Walk with" in now_(), "and it waits for you")
	for s: String in Lesson.STEPS: await next_(GUIDE[s]); T.ok(GUIDE[s] in now_(), "%s: %s" % [s, now_()]); await obey(s); T.ok(Lesson.knows(G.player, s), "%s is done" % s)
	await sim(3.0); T.ok(now_() == "" and G.main._guide == 0, "then it is over"); G.main.to_title(); await T.frames(3); G.main.start_play(); await sim(6.0); T.ok(now_() == "", "and never comes again")
	# with a controller the same buttons have other names
	await newcomer(true); G.main.using_pad = true; G.main.start_play(); var said_ := ""
	for s: String in Lesson.STEPS: await next_(GUIDE[s]); G.main.using_pad = true; await sim(0.3); said_ += now_() + " / "; await obey(s)
	T.ok("Left stick" in said_ and "press X" in said_ and "Hold RT" in said_ and "Hold LT" in said_ and "Press Y" in said_ and not "click" in said_, "with a controller in your hands: %s" % said_)
	# 1. straight into a fight from the title, or by ringing the bell
	await newcomer(); G.main.start_fight(); await sim(6.0); T.ok(now_() == "", "nothing of it during a fight"); G.fight.leave(); await sim(4.0); T.ok("Walk with" in now_(), "whoever starts with a snowball fight gets the lesson after it (%s)" % now_())
	await newcomer(); G.main.start_play(); await obey("walk"); await sim(2.0); G.main.ask_fight(); await T.frames(60); G.main.start_fight(); await sim(6.0); G.fight.leave(); await next_("Biscuit"); T.ok("Biscuit" in now_(), "so does whoever rings the bell in the middle of it (%s)" % now_())
	# 2. a look at the pause menu, 3. closed and opened again
	await newcomer(); G.main.start_play(); await sim(4.0); G.main.pause(); await T.frames(60 * 25); G.main.resume(); await sim(1.0); T.ok("Walk with" in now_(), "a pause of 25 seconds eats nothing"); await obey("walk"); G.main.to_title(); G.main._guide = 0; G.main.lesson._on = {}; await T.frames(3); G.main.start_play(); await next_("Biscuit"); T.ok("Biscuit" in now_(), "whoever stops after the first step goes on with the second (%s)" % now_())
	# 4. what is known already is not explained
	await newcomer(); G.main.start_play(); await sim(0.3); await obey("throw"); await obey("pack"); await obey("walk"); await sim(2.0); await obey("pet"); await next_("rolls"); close_log(); T.ok("rolls" in now_() and not "throw" in seen_() and not "pack" in seen_(), "nobody explains throwing to somebody who has just thrown (%s)" % [seen_()])
	# an opening comes first, however long it takes
	await newcomer(); G.main.lesson.hold = true; G.main.start_play(); await sim(9.0); T.ok(now_() == "" and not G.ui.hud.visible, "nothing is said while the opening plays"); G.main.lesson.hold = false; await sim(2.5); T.ok("Walk with" in now_(), "and then it begins")
	# 5. old saves, and clicks instead of throws
	await newcomer(); G.cfg.met = true; G.cfg.erase("learned"); G.main.start_play(); await sim(6.0); T.ok(now_() == "" and G.main._guide == 0, "a save from before 4.0 knows it all")
	await newcomer(); G.main.start_play(); G.player.ammo = 3; Input.action_press("throw"); await sim(0.1); Input.action_release("throw"); await sim(1.0); T.ok(not Lesson.knows(G.player, "throw"), "one short click is not a throw yet"); await sim(1.0)
	gone()
func t_firsthour_guest() -> void: # somebody logs in while the first one plays: a short lesson of their own, in their own view
	await newcomer(); G.cfg.learned = {"0": Lesson.STEPS.duplicate()}; G.main.start_play(); T.dev = 3; await T.sim(1.0); G.party.join(3); await T.sim(8.0); var q := G.players[1]; var l := G.main.lesson; T.ok("Left stick" in l.card(q) and l.card(G.players[0]) == "", "the second player is told how to walk, the first is left in peace (%s)" % l.card(q))
	var r: Rect2 = l._on[q].card.get_global_rect(); T.ok(G.split.panes[1].get_global_rect().encloses(r), "in their own view"); q.position = G.world.at(12, 36); T._ja(JOY_AXIS_LEFT_Y, -1.0); await T.sim(1.6); T._ja(JOY_AXIS_LEFT_Y, 0.0); await T.sim(3.0); T.ok("Hold RT" in l.card(q), "then how to throw (%s)" % l.card(q)); T._ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await T.sim(0.7); T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await T.sim(3.0); T.ok("Hold LT" in l.card(q), "and how to pack"); T._ja(JOY_AXIS_TRIGGER_LEFT, 1.0); await T.sim(1.2); T._ja(JOY_AXIS_TRIGGER_LEFT, 0.0); await T.sim(3.0); T.ok(l.card(q) == "" and Lesson.at(q) == "", "and that is all")
	G.party.leave(q); await T.sim(1.0); G.party.join(3); await T.sim(6.0); T.ok(l.card(G.players[1]) == "", "it is not told twice"); T.tidy(); gone()

# ---------------------------------------------------------------- somebody who is curious
## Walks to whatever is near and has not been looked at yet, reads prompts for a second and then presses the button they name.
## Not a person: it finds its way perfectly and is never puzzled. What it shows is what the game puts on the screen, and when.
func _sights() -> Array:
	var w := G.world; var o := [["fire", Vector3(2.9, 0, 0.3)], ["cocoa hut", w.at(World.COCOA.x + 1.6, World.COCOA.y + 1.4)], ["pond", w.at(-28, 2)], ["bell", w.bell.position + Vector3(-1.2, 0, 0.4)], ["own door", G.days.door()], ["yellow sign", w.at(5.4, 14.4)], ["lane gate", w.at(20.5, 36.0)], ["big pine", w.at(World.BIG_PINE.x - 2.5, World.BIG_PINE.y + 2.0)], ["hill foot", w.at(3, -22)], ["red sign", w.at(7.0, -13.8)], ["sled", w.at(World.HILL_TOP.x + 0.9, World.HILL_TOP.y + 0.2)]]
	for n: Npc in G.main.npcs: o.append([n.kname, n.position])
	o.append(["Biscuit", G.dog.position]); return o
func wander(secs: float, seed_: int) -> Dictionary:
	seed(seed_); var p := G.player; var been := {}; var goal := ""; var stay := 0.0; var seen := {}; var ask := ""; var react := 0.0; var out := {"first tick": -1.0, "pressed": [], "sights": []}; var t := 0.0; var down := 0.0
	while t < secs:
		var dt := 0.1; await sim(dt); t += dt
		if G.main.state == "pause": await T.frames(20); out.pressed.append([snappedf(_clock, 0.1), "page: " + G.ui._menu_name]); G.main.resume(); continue
		if G.main.state != "play": continue
		if out["first tick"] < 0.0 and Main.TASKS.any(func(q: Array) -> bool: return G.main.is_done(q[0])): out["first tick"] = snappedf(_clock, 0.1)
		if down > 0.0: down -= dt; if down <= 0.0: for a: String in ["interact", "jump", "throw", "pack", "roll"]: Input.action_release(a)
		var pr := G.ui.prompt_l.text if G.ui.prompt.visible else ""
		if pr != ask: ask = pr; react = 1.0
		react -= dt
		if ask != "" and react <= 0.0 and int(seen.get(ask, 0)) < 2 and down <= 0.0:
			seen[ask] = int(seen.get(ask, 0)) + 1; var stand := ask == "Stand up"; Input.action_press("jump" if stand else "interact"); down = 0.2; react = 2.0; out.pressed.append([snappedf(_clock, 0.1), ask]); if ask == "Sit by the fire": stay = 9.0
			continue
		if p.mode != "free":
			Input.action_release("up"); stay -= dt
			if stay <= 0.0 and p.mode == "sit": p.stand_up()
			if p.mode == "sled": Input.action_press("up")
			continue
		if stay > 0.0: stay -= dt; Input.action_release("up"); continue
		if goal == "":
			var best := 1e9; for q: Array in _sights(): if not been.has(q[0]): var d := G.flat(q[1] - p.position).length() + randf() * 14.0; if d < best: best = d; goal = q[0]
			if goal == "": been = {}; continue
		for q: Array in _sights(): if q[0] == goal:
			var d := G.flat(q[1] - p.position)
			if d.length() < 1.5:
				been[goal] = true; out.sights.append([snappedf(_clock, 0.1), goal]); goal = ""; stay = randf_range(1.5, 4.0); Input.action_release("up")
				if randf() < 0.5: Input.action_press("throw"); down = 0.8
			else:
				p.cam_yaw = lerp_angle(p.cam_yaw, G.yaw_of(d), 0.35); Input.action_press("up"); been[goal + "?"] = int(been.get(goal + "?", 0)) + 1
				if been[goal + "?"] > 300: been[goal] = true; goal = ""
			break
	for a: String in ["up", "interact", "jump", "throw"]: Input.action_release(a)
	return out
func _story(name_: String, secs: float, seed_: int, idle := false) -> void:
	await newcomer(); G.main.start_play(); var o := {}
	if idle: await sim(secs)
	else: o = await wander(secs, seed_)
	close_log(); print("  == %s, %d s: at most %d texts at once (%.0f s: %s), at most %d words" % [name_, secs, _most, _most_at, _most_what, _words_most]); tell()
	if not idle: print("    first line ticked %s s; pressed %s; went to %s; list %s" % [o["first tick"], o.pressed, o.sights, Main.TASKS.map(func(q: Array) -> String: return "%s %d/%d" % [q[0], G.main.count(q[0]), q[2]])])
	var toasts := log_.filter(func(q: Array) -> bool: return q[1] in ["toast", "banner"]); var fast := toasts.filter(func(q: Array) -> bool: return q[3] < 1.0 + words(q[2]) / 3.0 and q[3] > 0.3); var cut := toasts.filter(func(q: Array) -> bool: return q[4])
	print("    SUM %s: %d messages, %d speech bubbles, %d prompts in %d s; %d messages gone before 1 s + 3 words a second; %d cut short by the next" % [name_, toasts.size(), log_.filter(func(q: Array) -> bool: return q[1] == "says").size(), log_.filter(func(q: Array) -> bool: return q[1] == "prompt").size(), secs, fast.size(), cut.size()])
func t_firsthour_idle() -> void: await _story("idle", 420.0, 1, true); gone()
func t_firsthour_walk1() -> void: await _story("curious 1", 420.0, 1); gone()
func t_firsthour_walk2() -> void: await _story("curious 2", 420.0, 2); gone()
func t_firsthour_walk3() -> void: await _story("curious 3", 420.0, 3); gone()
func t_firsthour_walk4() -> void: await _story("curious 4", 420.0, 4); gone()

# ---------------------------------------------------------------- menus
## Every page with as much in it as it can ever hold.
func _full() -> void:
	T.fresh(); G.cat.met = true; G.cat.trust = 2; G.cat.title = "Snowdrop"; G.uni.met = true; G.uni.title = "Marshmallow"; for q: Array in Goods.LIST: if Goods.keeps(q): G.goods.own[q[0]] = true
	G.days.n = 12; G.days.today = ["family", "fort", "view", "hello", "mugs"]; for q: String in G.days.today: G.days.got[q] = 99
	G.days.log = {"heard": ["Told Juniper who built the snowman.", "Lay in the snow with Otis. The mittens were never lost.", "Pip asked a lot of questions about Big Hill."], "did": {"lap": 1}, "bought": "Collar with a tiny bell", "santa": "behind a lamp post. It did not hide much", "rode": 900.0}
	for n: String in Friends.STORY: G.friends.st[n].i = 2; G.friends.st[n].s = "want" if Friends.STORY[n][1].has("want") else "open"
func pages() -> Array:
	var u := G.ui; var o := [["title", u.show_title], ["pause", u.show_pause.bind("Lost touch with your controller. Switch it back on,\nor carry on with the keyboard and mouse.")], ["fight", u.show_fight.bind(u.show_title)], ["controls", u.show_controls.bind(u.show_pause)], ["settings", u.show_settings.bind(u.show_pause)], ["wardrobe", u.show_wardrobe], ["bed", u.show_bed.bind(u.show_pause)], ["diary", u.show_diary.bind(u.show_pause)], ["friends", u.show_friends.bind(u.show_pause)], ["cat names", u.show_names.bind(u.show_pause)], ["unicorn names", u.show_names.bind(u.show_pause, true)], ["words", u.show_words.bind(u.show_pause)], ["together", u.show_together.bind(u.show_pause)], ["things", Shelf.things.bind(u.show_pause)]]
	for i in Goods.BOOKS.size(): o.append(["book %d" % i, Shelf.read.bind(i, u.show_pause)])
	for s: String in Goods.SHOP: o.append(["shop " + s, Shelf.open.bind(s)])
	return o
func t_firsthour_fit() -> void: # nothing off the screen at 1280 x 720, which is the tightest shape: every other window only adds room (stretch aspect is "expand")
	await _full(); G.main.pause(); Shelf.who = G.players[0]; var s := Vector2(1280, 720); var bad := []; var tall := []      # not the size of the window here: without a screen that is a square
	for q: Array in pages():
		(q[1] as Callable).call(); await T.frames(4); var r := Rect2(); var first := true
		var sofa: Array = G.ui.menu.get_children().filter(func(n: Node) -> bool: return n is Seats and not n.is_queued_for_deletion()); if not sofa.is_empty(): var z: Vector2 = sofa[0].size; T.ok(z.x < s.x - 26.0 - (Knit.LEFT + 456.0) - 8.0 and z.y < 150.0, "the sofa has room beside the title (%d x %d)" % [z.x, z.y])
		for c: Control in G.ui.menu.find_children("*", "Control", true, false):
			if sofa.any(func(n: Node) -> bool: return n.is_ancestor_of(c)): continue
			if not c.is_visible_in_tree() or c.is_queued_for_deletion() or not (c is Label or c is Button or c is PanelContainer or c is HSlider): continue
			var x := c.get_global_rect(); r = x if first else r.merge(x); first = false
		tall.append("%s %d x %d (%d..%d)" % [q[0], r.size.x, r.size.y, r.position.y, r.end.y])
		if r.size.x > s.x or r.size.y > s.y: bad.append("%s is %d high" % [q[0], r.size.y])
	T.ok(bad.is_empty(), "all %d pages fit, as full as they get %s" % [pages().size(), bad]); G.main.resume(); G.party.shut()      # the page for playing together had asked who holds what
	# messages are one line, however long: do they fit a narrow window (1280 wide is the narrowest there is, in these units)?
	var wide := 0.0; var which := ""; for t: String in ["There are lights behind the pines. Follow the lamps past the yellow sign.", "It's getting late. Your bed is in the cabin with the mailbox, whenever you like.", "It looked at you and blinked, very slowly. From a cat, that is a kind word.", "A cat in four white mittens! Don't run at it. Stand still, and let it decide."]:
		G.ui.toast(t, 2.0); await T.frames(3); if G.ui.toast_p.size.x > wide: wide = G.ui.toast_p.size.x; which = t
	T.ok(wide < s.x - 40.0, "the widest message is %d of %d (%s)" % [wide, s.x, which])

func t_firsthour_menus() -> void: # steps, a way back, a light on something, and the two things that are missing
	T.fresh(); var u := G.ui; G.main.to_title(); await T.frames(4); var names := func() -> Array: return u.menu.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return not b.is_queued_for_deletion()).map(func(b: Button) -> String: return b.text)
	print("    title: ", names.call()); T.ok("Controls" in names.call(), "the controls can be looked up on the title screen, on the first day")
	u.show_settings(u.show_title); await T.frames(4); print("    settings: ", names.call()); T.ok(names.call().any(func(q: String) -> bool: return "over" in q.to_lower() or "new" in q.to_lower()), "somewhere there is a way to start over (%s)" % [names.call()]); G.main.start_play(); G.main.pause(); await T.frames(4); print("    pause: ", names.call()); G.main.resume()
	# every page lights something up for a controller, and B leads out of it
	await _full(); G.main.pause(); G.main.using_pad = true; Shelf.who = G.players[0]; var dark := []; var stuck := []
	for q: Array in pages():
		if q[0] in ["title", "pause", "together"]: continue
		(q[1] as Callable).call(); await T.frames(5); if T.get_viewport().gui_get_focus_owner() == null: dark.append(q[0])
		var was: String = u._menu_name; u.back(); await T.frames(4); if u._menu_name == was: stuck.append(q[0])
		if G.main.state == "play": G.main.pause()
	T.ok(dark.is_empty() and stuck.is_empty(), "every page has a lit button and a way back %s %s" % [dark, stuck]); G.main.using_pad = false; G.main.resume()

func t_firsthour_untold() -> void: # what the list asks for is offered where it can be done
	await newcomer(); G.cfg.learned = {"0": Lesson.STEPS.duplicate()}; G.main.start_play(); G.goods.been = true; G.cat.met = true; T.at(8, 42, 0); G.player.idle = 0.0; G.dog.position = G.world.at(20, 20); await sim(0.6); T.ok(not (G.ui.prompt.visible and G.ui.prompt_l.text == "Make a snow angel"), "nothing is offered to somebody passing by"); await sim(1.4); T.ok(G.ui.prompt_k.text == "X" and G.ui.prompt_l.text == "Make a snow angel", "standing still in open snow: %s %s" % [G.ui.prompt_k.text, G.ui.prompt_l.text])
	G.dog.position = G.world.at(8.9, 42); await sim(0.4); T.ok(G.ui.prompt_l.text == "Pet Biscuit" and G.ui.prompt_l2.text == "Make a snow angel", "with Biscuit beside you, both"); Input.action_press("angel"); await sim(0.1); Input.action_release("angel"); await sim(2.6); T.ok(G.player.mode == "angel", "and the button does what it says"); Input.action_press("jump"); await sim(0.1); Input.action_release("jump"); await sim(1.0); T.ok(G.main.is_done("angel"), "one line less on the list")
	T.at(8, 42, 0); G.dog.position = G.world.at(20, 20); G.player.ammo = 3; await sim(2.0); T.ok(G.ui.prompt_l.text == "Build a snow wall" and G.ui.prompt_k.text == "Q", "next, a wall (%s)" % G.ui.prompt_l.text); Input.action_press("wall"); await sim(0.1); Input.action_release("wall"); await sim(0.5); T.at(12, 42, 0); G.player.ammo = 3; await sim(2.0); T.ok(Lesson.knows(G.player, "wall") and not (G.ui.prompt.visible and G.ui.prompt_l.text == "Build a snow wall"), "but only until you have built one (%s)" % G.ui.prompt_l.text)
	T.at(-28, 2, 0); G.main.done.erase("angel"); await sim(2.0); T.ok(not (G.ui.prompt.visible and G.ui.prompt_l.text == "Make a snow angel"), "not on the ice"); G.main.done.angel = 1
	# cocoa
	for n in G.main.npcs: n.position = G.world.at(20 + n.size * 5.0, 30); n.act = "idle"; n.act_t = 99.0
	G.ui.hush(); var s := G.world.seats[4]; G.player.sit_at(s, -s); await sim(4.0); T.ok("striped roof" in G.ui.toast_l.text and G.ui._toast > 0.0, "by the fire without a mug: %s" % G.ui.toast_l.text); G.player.stand_up(); G.ui.hush()
	var hut := Vector3(World.COCOA.x, 0, World.COCOA.y) + Basis(Vector3.UP, 0.93) * Vector3(0, 0, 1.7); T.at(hut.x, hut.z, 0); await sim(0.3); Input.action_press("interact"); await sim(0.1); Input.action_release("interact"); await sim(0.3); T.ok(G.player.mug > 0.0 and "by the fire" in G.ui.toast_l.text, "with one: %s" % G.ui.toast_l.text)
	# ducking
	G.ui.hush(); G.cfg.learned["0"].erase("duck"); G.main.start_fight(); await sim(1.0); T.ok(G.ui.prompt_l.text == "Duck behind a wall" and G.ui.prompt_k.text == "Ctrl", "while they count to three: %s %s" % [G.ui.prompt_k.text, G.ui.prompt_l.text]); await sim(4.0); Input.action_press("crouch"); await sim(0.3); Input.action_release("crouch"); G.fight.leave(); G.main.start_fight(); await sim(1.0); T.ok(not G.ui.prompt.visible, "once is enough"); G.fight.leave()
	# hidden for a photo, on purpose or not
	G.main.photo = true; await sim(0.5); T.ok(G.ui.photo_l.visible and G.ui.photo_l.text == "H  brings everything back" and not G.ui.hud.visible, "a photo: %s" % G.ui.photo_l.text); await sim(6.5); T.ok(not G.ui.photo_l.visible, "then the picture is clean"); Input.action_press("interact"); await sim(0.2); Input.action_release("interact"); T.ok(G.ui.photo_l.visible, "and whoever looks for a button is told again"); G.main.photo = false
	T._hands(); T.key(KEY_H, true); T.key(KEY_H, false); await T.frames(3); T.ok(G.main.photo, "H hides"); T.key(KEY_ESCAPE, true); T.key(KEY_ESCAPE, false); await T.frames(3); T.ok(not G.main.photo and G.main.state == "play", "Esc brings it back, and does not pause"); T._hands_off()
	gone()

# ---------------------------------------------------------------- pictures
func _keep(n: String) -> void: T._cap(false); await T.frames(3); await T.snap("fh_" + n); T._cap(true)
func _minute(pad: bool, tag: String) -> void:
	await newcomer(pad); await T.wait(1.5); await _keep(tag + "0_title"); G.main.start_play(); await T.wait(4.5); await _keep(tag + "1_5s"); G.main.task("dog"); for q: String in ["walk", "pet"]: Lesson.learn(G.player, q)
	T.at(8, 42, 0.6); G.dog.position = G.world.at(9.4, 41.0); await T.wait(8.5); await _keep(tag + "2_14s"); G.main.photo = true; await T.wait(0.4); await _keep(tag + "3_photo"); G.main.photo = false
func s_firsthour_keys() -> void: await _minute(false, "k"); T.play()
func s_firsthour_pad() -> void: await _minute(true, "p"); T.play()
func _pages(tag: String) -> void:
	await _full(); G.main.pause(); Shelf.who = G.players[0]; G.main.using_pad = true
	for q: Array in pages(): if q[0] in ["title", "controls", "settings", "friends", "shop bakery"]: (q[1] as Callable).call(); await T.frames(8); await _keep(tag + "_" + (q[0] as String).replace(" ", "_"))
	G.main.using_pad = false
func s_firsthour_menus() -> void: var s: Vector2i = T.get_window().size; await _pages("%dx%d" % [s.x, s.y])

# ---------------------------------------------------------------- one thing at a time
const A := "It looked at you and blinked, very slowly. From a cat, that is a kind word."; const B := "Three little dots: Bram has something to tell you. Go up close."; const C_ := "Not enough room here"
func t_firsthour_news() -> void: # what is said can be read, in turn, whatever happens in between
	T.fresh(); T.at(8, 42, 0); G.main._guide = 0; G.ui.hush(); G.goods.been = true; G.cat.met = true; G.friends._hint = true; await sim(0.2); log_ = []; _open = {}; _clock = 0.0
	G.ui.toast(A, 5.5); await sim(0.5); G.ui.toast(B, 6.0); G.ui.toast(A, 5.5); await sim(0.1); T.ok(G.ui.toast_l.text == A and G.ui._toast > 0.0, "the second one waits for the first"); await sim(20.0); close_log()
	T.ok(shown(A) >= News.need(A) - 0.1 and shown(B) >= News.need(B) - 0.1 and log_.filter(func(q: Array) -> bool: return q[2] == A).size() == 1, "both can be read to the end, and nothing is said twice (%.1f and %.1f s)" % [shown(A), shown(B)])
	# an answer to a button comes at once, and what it pushed aside comes back
	log_ = []; _open = {}; G.ui.toast(A, 5.5); await sim(1.0); G.ui.toast(C_, 1.4, true); T.ok(G.ui.toast_l.text == C_, "an answer comes at once"); await sim(16.0); close_log(); T.ok(shown(A) >= News.need(A) - 0.1 and shown(C_) > 1.3, "and the line it interrupted comes back (%.1f s in all)" % shown(A))
	# a page, and everything hidden for a photo
	log_ = []; _open = {}; G.ui.toast(A, 5.5); await sim(1.0); var left := G.ui._toast; G.main.pause(); await T.frames(600); G.main.resume(); T.ok(absf(G.ui._toast - left) < 0.1, "ten seconds in the pause menu cost it nothing (%.1f, %.1f)" % [left, G.ui._toast]); G.main.photo = true; await T.sim(8.0); G.main.photo = false; T.ok(absf(G.ui._toast - left) < 0.1, "nor does a photo"); await sim(12.0)
	# a big one goes first, and only one of them is up
	log_ = []; _open = {}; _most = 0; G.ui.toast(B, 6.0); await sim(1.0); G.ui.banner("Lantern Lane", "Twelve little shops, and somebody at the far end.", 6.0); await sim(1.0); T.ok(G.ui._ban > 0.0 and G.ui._toast <= 0.0, "a banner goes first"); await sim(18.0); close_log(); T.ok(shown(B) >= News.need(B) - 0.1 and shown("Twelve little") > 5.5, "and both were there long enough"); T.ok(G.ui.quiet(), "then it is quiet")
	# spoken into the breath between two messages, also when a fight has just begun
	G.ui.toast(A, 5.5); G.ui.toast(B, 6.0); G.ui.toast("A warm mug, just for you.", 3.0); while not G.ui.news(G.player, G.ui).up.is_empty(): await sim(1.0 / 60.0)
	G.ui.toast("Somebody built you a snowman in the night!", 3.0); T.ok(G.ui.news(G.player, G.ui).row.size() == 3, "a message in between waits like the others"); G.fight.begin(); await sim(0.05); G.ui.toast("Something is coming down in the middle!", 2.6); T.ok(G.ui.toast_l.text == "Something is coming down in the middle!", "but in a fight it is said at once"); G.fight.leave(); G.ui.hush()
	# one that says the same for as long as it is true
	for i in 120: G.ui.toast("The fight is back the other way!", 0.5); await sim(1.0 / 60.0)
	await sim(1.0); T.ok(G.ui._toast <= 0.0, "a warning ends with its reason"); G.ui.hush()
func shown(t: String) -> float:
	var n := 0.0; for q: Array in log_: if t in q[2]: n += q[3]
	return n

func t_firsthour_newsfight() -> void: # in a fight the newest wins, but nobody gets a flicker
	T.fresh(); G.cfg.game = 0; G.ui.hush(); G.fight.begin(); await T.sim(4.2); G.ui.hush(); var p := G.player; G.fight.tell(p, "Caught!  Throw it back: it counts double", 1.8); await T.sim(0.1); G.ui.toast("Done!  Catch a snowball in a fight", 3.0); T.ok("Caught!" in G.ui.toast_l.text, "a line in a fight is there for more than a blink"); await T.sim(1.6); T.ok("Done!" in G.ui.toast_l.text, "then the next one (%s)" % G.ui.toast_l.text)
	await T.sim(1.3); G.fight.tell(p, "Blizzard!  Throw, throw, throw!", 2.0); T.ok("Blizzard!" in G.ui.toast_l.text, "and the newest does not wait"); await T.sim(0.2); T.ok(G.ui.mail[p].row.is_empty(), "old ones do not come back"); G.fight.leave(); G.ui.hush()

func t_firsthour_newsviews() -> void: # on a split screen everybody reads in their own view
	for n: int in [2, 3, 4]:
		T.fresh(); await T.crew(n); T.spread(0, 30); G.ui.hush(); await T.sim(0.4); G.home(); G.ui.toast("Something is coming down in the middle!", 3.0); G.ui.banner("Lantern Lane", "Twelve little shops, and somebody at the far end.", 6.0); await T.sim(0.6)
		var bad := []; for q: Pane in G.split.panes:
			var r := q.get_global_rect(); for c: Control in [q.ban, q.toast_p]: if c.is_visible_in_tree() and c.modulate.a > 0.0 and not r.encloses(c.get_global_rect()): bad.append("%s: %s in %s" % [q.who.kname, c.get_global_rect(), r])
			if not (q.ban.visible and q.ban.modulate.a > 0.5): bad.append("%s sees nothing" % q.who.kname)
			if q.ban.get_global_rect().intersects(q.tag.get_global_rect()): bad.append("over %s" % q.who.kname)
		T.ok(bad.is_empty() and G.ui.toast_p.modulate.a < 0.01 and (not G.ui.ban.visible or G.ui.ban.modulate.a < 0.05), "%d of you: news for all in every view, and nothing across the line between them %s" % [n, bad])
		G.ui.hush(); G.turn(G.players[1], func() -> void: G.ui.banner("A friend for life", "It would like to come home with you.", 5.0)); await T.sim(0.5); T.ok(G.split.panes[1].ban.modulate.a > 0.5 and G.split.panes[0].ban.modulate.a < 0.5, "and what is about one of you is in one view")
	# somebody leaves in the middle of a sentence, and another comes back to the whole screen
	T.tidy(); T.fresh(); await T.crew(2); await T.sim(0.3); G.ui.hush(); G.turn(G.players[0], func() -> void: G.ui.toast(A, 5.5)); await T.sim(1.0); G.party.leave(G.players[1]); await T.sim(0.4); T.ok(A == G.ui.toast_l.text and G.ui._toast > 2.0, "the words move along when the screen is whole again (%.1f)" % G.ui._toast); T.tidy(); G.ui.hush()
func s_firsthour_views() -> void:
	T.fresh(); await T.crew(2); T.spread(0, 30); G.ui.hush(); await T.wait(0.6); G.home(); G.ui.banner("Lantern Lane", "Twelve little shops, and somebody at the far end.", 6.0); await T.wait(1.0); await _keep("views")      # scenes that begin with an f take their own pictures

# ---------------------------------------------------------------- the first page, and beginning again
func t_firsthour_page() -> void: # three lines at first, the rest as you go, and nothing that was there is gone
	await newcomer(); G.main.start_play(); await T.frames(3); var rows := func() -> Array: return Main.TASKS.filter(func(t: Array) -> bool: return t[1] in T._list()).map(func(t: Array) -> String: return t[0])
	T.ok(rows.call().size() == 3 and "Pet Biscuit" in T._list() and "and 6 more" in T._list() and "0/9" in T._list(), "three to begin with: %s" % [rows.call()]); G.main.task("dog"); await T.frames(3); T.ok(rows.call().size() == 4, "one done, the next one comes"); G.main.task("mittens"); await T.frames(3); T.ok("mittens" in rows.call() and "1/8" in T._list(), "what you began by yourself is there, too")
	for t: Array in Main.TASKS: if t[0] != "skate": G.main.task(t[0], t[2])
	await T.frames(3); T.ok(rows.call().size() == 9 and not "more" in T._list() and "8/9" in T._list(), "in the end all nine"); T.ok(Main.first().size() == Main.TASKS.size(), "none forgotten")
	# the first twenty seconds: how much is there to read besides the list?
	await newcomer(); G.main.start_play(); await sim(20.0); close_log(); T.ok(_most <= 2, "standing still for twenty seconds: at most %d texts at once besides the list, %s" % [_most, _most_what]); T.ok(log_.filter(func(q: Array) -> bool: return q[1] == "says").is_empty(), "small talk waits")
	var pip: Npc = G.friends.npc("Pip"); await newcomer(); G.main.start_play(); await sim(0.5); var c := G.player.cam; var a := c.unproject_position(pip.chest()); var b := c.unproject_position(G.player.chest()); T.ok(c.is_position_in_frustum(pip.chest()) and absf(a.x - b.x) > 90.0, "Pip can be seen from the first moment (%d beside you)" % absf(a.x - b.x))
	# cones
	await newcomer(); G.cfg.learned = {"0": Lesson.STEPS.duplicate()}; G.main.start_play(); await sim(0.5); G.ui.hush(); G.goods.earn(1); T.ok("You pay with them" in G.ui.toast_l.text, "the first cone says what it is for"); G.ui.hush(); G.goods.earn(1); T.ok(G.ui.quiet(), "once"); G.friends.reset(); gone()

## What a save would hold, without what is different in every new game.
func _all() -> Dictionary:
	var d := G.days.dump(); for k: String in ["sow", "tod", "hurry"]: d.erase(k)
	var f := G.friends.dump(); return {"done": G.main.done.duplicate(true), "stats": G.main.stats.duplicate(true), "finale": G.main.finale, "men": G.builds.dump(), "days": d.duplicate(true), "friends": f.duplicate(true), "goods": G.goods.dump().duplicate(true), "cat": G.cat.dump(), "uni": G.uni.dump(), "santa": G.santa.dump(), "cones": G.goods.wild.size() > 5, "mitts": G.main.mitts.all(func(n: Node3D) -> bool: return n.visible), "walls": G.builds.walls.size(), "learned": G.cfg.get("learned", "none"), "met": G.cfg.has("met")}
func _shown(t: String) -> bool: return G.ui.menu.find_children("*", "Button", true, false).any(func(b: Button) -> bool: return not b.is_queued_for_deletion() and b.text == t)
func _click(t: String) -> void:
	for b: Button in G.ui.menu.find_children("*", "Button", true, false): if not b.is_queued_for_deletion() and b.text == t: b.pressed.emit(); break
	await T.frames(4)
func t_firsthour_anew() -> void: # start over: asked twice, nothing deleted, nothing left behind. Run alone: it compares with the game as it was opened
	var m := G.main; m.start_play(); G.cfg.erase("met"); G.cfg.erase("learned"); m._guide = 0; var new := _all(); G.cfg.met = true; var dir := "user://fh_anew"; DirAccess.make_dir_recursive_absolute(dir); for f in DirAccess.get_files_at(dir): DirAccess.remove_absolute(dir + "/" + f)
	T.play()
	# twelve days of a full life
	await _full(); T._hands(); m.save_path = dir + "/hollow.cfg"; G.cfg.music = 0.35; G.cfg.quality = 1; G.days.book = [G.days.page()]; G.goods.cones = 321; G.cfg.coat = 9; G.cfg.guests[1][2] = 8; G.builds.restore([[10.0, 34.0, 0.4, 0.5, 0.4, 0.3]]); m.done = {"dog": 1, "mittens": 3, "mitt_mask": 7}; for i in 3: m.mitts[i].visible = false
	m.stats.hits = 44; G.santa.finds = 2; G.cfg.dots = true; m.save_game(); m.store.settle = 0.0; G.goods.cones = 322; m.save_game(); var was := FileAccess.get_file_as_string(m.save_path); T.ok("n\": 12" in was and FileAccess.file_exists(dir + "/hollow.before.cfg") and FileAccess.file_exists(dir + "/hollow.morning.cfg"), "twelve days are on the disk")
	m.pause(); G.ui.show_settings(G.ui.show_pause, 1); await T.frames(4); await _click("Start over"); T.ok(G.ui._menu_name == "anew" and _shown("No, keep my days"), "it asks (%s)" % T._texts().left(60)); await _click("Start over"); T.ok(G.ui._menu_name == "anew2" and G.days.n == 12, "and asks again"); await _click("Better not"); T.ok(G.ui._menu_name == "settings" and G.days.n == 12 and FileAccess.get_file_as_string(m.save_path) == was, "no is no")
	await _click("Start over"); await _click("Start over"); await _click("Yes, back to day one"); T.ok(m.state == "title" and G.days.n == 1, "yes is yes: the title, day one"); var now := _all(); var odd := []; for k: String in new: if var_to_str(new[k]) != var_to_str(now[k]): odd.append("%s: %s, not %s" % [k, var_to_str(now[k]).left(160), var_to_str(new[k]).left(160)])
	T.ok(odd.is_empty(), "nothing of the old days is left behind %s" % ["" if odd.is_empty() else "\n    ".join(odd)]); T.ok(G.cfg.music == 0.35 and G.cfg.quality == 1 and G.cfg.coat == 0 and G.cfg.guests[1][2] == 0, "settings stay, and what came from the shops hangs there again")
	var kept := Array(DirAccess.get_files_at(dir)).filter(func(f: String) -> bool: return ".kept-" in f); T.ok(kept.size() == 3 and kept.any(func(f: String) -> bool: return FileAccess.get_file_as_string(dir + "/" + f).contains("n\": 12")), "the old days are in the drawer %s" % [kept]); T.ok("drawer" in m.store.news(), "and it says where: %s" % m.store.news())
	# and the next start opens the new day, even when its file is damaged
	var o := Store.new(); var d: Dictionary = o.open(m.save_path); T.ok(int(d.day.days.n) == 1, "opened again: day one"); var x := FileAccess.open(m.save_path, FileAccess.WRITE); x.store_string("???"); x.close(); d = o.open(m.save_path); T.ok(d.is_empty() or int(d.day.get("days", {}).get("n", 1)) == 1, "a damaged new save never brings the old days back by itself"); o.free()
	# the old one, taken out of the drawer, is whole
	var keep: String = kept.filter(func(f: String) -> bool: return not "before" in f and not "morning" in f)[0]; o = Store.new(); d = o.open(dir + "/" + keep); T.ok(int(d.day.days.n) == 12 and int(d.day.goods.cones) == 322, "and the drawer can be opened: day 12 with 322 cones"); o.free()
	m.start_play(); await next_("Walk with", 15.0); T.ok("Walk with" in m.lesson.card(G.players[0]), "the first lesson is there for whoever begins now"); m.to_title(); T._hands_off(); for f in DirAccess.get_files_at(dir): DirAccess.remove_absolute(dir + "/" + f)
	G.cfg.met = true; G.cfg.erase("learned"); G.cfg.music = 0.7; G.cfg.quality = 2
func s_firsthour_anew() -> void: await _full(); G.main.pause(); Anew.page(G.ui.show_pause); await T.wait(0.5); await _keep("anew")
func s_firsthour_day1() -> void: await newcomer(); G.main.start_play(); await T.wait(6.0); await _keep("day1")
func s_firsthour_friends() -> void: await _full(); G.main.pause(); G.ui.show_friends(G.ui.show_pause); await T.wait(0.5); await _keep("friends")
