class_name Anew
extends RefCounted
## Starting over: day one, a fresh diary, and everybody still to be met. It asks twice. The old days are put in a drawer (store.gd): the file gets another
## name and stays beside the new one. Your settings, your buttons and the clothes that have always been yours stay as they are.

static func page(back: Callable) -> void:
	var ui := G.ui; var v := ui._open("anew", Control.PRESET_CENTER, Vector2.ZERO, 560); var n := G.days.n
	_say(v, "Start over?", "The hollow goes back to its very first morning: a new diary, nothing built, nothing bought, and a cat that has not met you yet.\n\nYour %s put in a drawer, not thrown away. Settings and buttons stay as they are." % ("first day is" if n == 1 else "%d days are" % n))
	var no := ui.button("No, keep my days" if n > 1 else "No, keep my day", back, true); v.add_child(no); v.add_child(ui.button("Start over", sure.bind(back))); ui._back = back; ui._focus(no)
static func sure(back: Callable) -> void:
	var ui := G.ui; var v := ui._open("anew2", Control.PRESET_CENTER, Vector2.ZERO, 560)
	_say(v, "Really?", "Just to be sure. This is the page where it happens.")
	var no := ui.button("Better not", back, true); v.add_child(no); v.add_child(ui.button("Yes, back to day one", G.party.pages.ask.bind("%s would like to start over, from the very first day.", begin.bind(back)))); ui._back = back; ui._focus(no)
static func _say(v: VBoxContainer, a: String, b: String) -> void:
	v.add_child(G.ui.label(a, 32, UI.ROSE, 700)); var l := G.ui.label(b, 19, UI.INK, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 560; v.add_child(l)

## First the drawer. Only when the old days lie safely in it does anything change.
static func begin(back: Callable) -> void:
	var m := G.main; m.save_game(); var name_ := m.store.drawer(m.save_path)
	if name_ == "" and not m.bot:
		var v := G.ui._open("anew3", Control.PRESET_CENTER, Vector2.ZERO, 560); _say(v, "Not today", "I could not put your old days away safely, so I left everything as it is. Is the disk full?"); var b := G.ui.button("All right", back, true); v.add_child(b); G.ui._back = back; G.ui._focus(b); return
	m.to_title(); wipe(); m.save_game(); m.to_title()
	if name_ != "": m.store.tell("A new first day. The old ones are in the drawer: %s" % name_)

## Everything that a day, a diary or a shelf remembers, back to how it was before anybody came.
static func wipe() -> void:
	var m := G.main; var w := G.world; var d := G.days
	for q: String in ["met", "dots", "learned"]: G.cfg.erase(q)
	m.done = {}; m.stats = {"fights": 0, "wins": 0, "hits": 0}; m.finale = false; m._guide = 0; for n in m.mitts: n.visible = true
	G.balls.clear(); for q: Builds.Pile in G.builds.piles.duplicate(): w.dyn.erase(q.col); G.builds.piles.erase(q); q.queue_free()
	G.builds.night(); G.trails.fresh(); w.night_over()
	d.n = 1; d.sow = randi() | 1; d.today = []; d.got = {}; d.good = false; d.log = {}; d.book = []; d.left = {}; d.gifts = []; d.gift = ""; d.gift_at = Vector2.INF; d.found = false; d.finds = []; d.told = false; d.turned = 0; G.season.restore(""); w.air = d.sky(); w.set_time(Days.MORNING if G.cfg.time == 0 else [0.0, 0.19, 0.37, 0.64][G.cfg.time])
	G.friends.reset(); G.friends._hint = false; Said.lines.clear()
	var g := G.goods; g.cones = Goods.START; g.own = {}; g.use = {}; g.been = false; g.posies = 0; for k: Dictionary in g.kits: for what: String in k: k[what] = ""
	for p in G.players: g.pockets(p)
	G.cat.restore({}); G.uni.restore({}); G.dragon.restore({}); G.herd.restore({}); G.house.restore({}); G.pets.restore({}); G.peak_game.restore({}); G.naughty.restore({}); G.snap.restore({}); G.fish.restore({}); G.places.restore({}); G.larder.restore({}); G.cook.restore({}); G.feast.restore({}); G.line.restore({}); G.santa.restore({}); G.visit.restore({})
	# what hung in the shops hangs there again
	for q: Array in [["coat", 0], ["scarf", 0], ["hat", 0]]: if not g.wearable(q[0], G.cfg[q[0]]): G.cfg[q[0]] = q[1]
	for i in 3: var o: Array = G.cfg.guests[i]; for k in 3: if not g.wearable(["coat", "scarf", "hat"][k], o[k]): o[k] = [i + 1, i + 1, 0][k]
	for p in G.players: if p.peg > 0: p.outfit = (G.cfg.guests[p.peg - 1] as Array).duplicate(); m.dress(p, false)
	m.dress_player(false); m._morning(); var p := G.players[0]; p.position = w.at(3.6, 4.4); p.yaw = 0.7; p.cam_yaw = 0.7; p._focus = Vector3.ZERO; G.dog.position = w.at(4.8, 3.0); p.reset_physics_interpolation(); m._paths(); G.ui.refresh_list()
