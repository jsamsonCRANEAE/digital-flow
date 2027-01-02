class_name Party
extends Node
## Who is playing. One to four people on one screen, each with a controller of their own; one of them may use the keyboard and mouse.
## The first is whoever lives here. The others come and go whenever they like, and nothing they did in the snow goes with them.

const MOST := 4
const SIDE := [Vector2.ZERO, Vector2(1.1, 0.2), Vector2(-1.1, 0.2), Vector2(2.2, 0.35)]      # where they stand when they come in, next to the first: in a row, because whoever stood behind would fill the picture of everybody else
var _held := {}                  # which way each stick is pushed on the "Play together" page: one push, one step
var from := Callable()           # where that page goes back to
const GRACE := 4.0               # seconds a controller may be quiet before its child goes in: batteries and Bluetooth hiccup, people switch off
var pages := Pages.new(); var touch := Touch.new()      # whose page is open; whose thumb was that
var by := -1:                    # whoever opened the pause menu
	set(v): by = v; pages.open(who(v))
var ids := {}                    # what a pretend controller calls itself, for checks; real ones are asked
var _left := {}                  # who went in while the others played on: controller -> [what it calls itself, peg, clothes]. It gets the same child back
var _off := {}; var _spoke := {}; var _wait := {}; var _now := 0.0; var _keys := -9.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = -5; add_child(pages)
	for d in Input.get_connected_joypads(): touch.since[d] = 0.0

func _process(dt: float) -> void:
	touch.tick(dt); _now = touch.now; Seek.watch(); Seek.tick(); if G.main.state == "boot" or G.main.bot and _wait.is_empty() and lost() == null: return
	for p in G.players: p.quiet += dt
	if not together() and G.main.state == "play" and not G.main.using_pad and WALK.any(func(a: String) -> bool: return InputMap.action_get_events(a).any(_pressed)): _typed = _now      # really playing with the keyboard
	for d: int in _asked.keys(): if _now - _asked[d] > 12.0 or G.main.state != "play" or together(): _hush_ask(); break
	for d: int in _wait.keys():
		var t: float = _now - _wait[d]; if t < 0.06: continue
		if not touch._said.keys().any(func(o: int) -> bool: return o != d and not _wait.has(o) and touch.echo(d, o)): _wait.erase(d); log_in(d)
		elif t > 1.5: _wait.erase(d)      # it only ever repeats another one: the same controller, seen twice
	for i in range(G.players.size() - 1, -1, -1):
		var p := G.players[i]; if p.dev != Player.LOST: continue
		p.nap -= dt; if p.nap <= 0.0 and together(): leave(p)

func together() -> bool: return G.players.size() > 1
func who(dev: int) -> Player:
	for p in G.players: if p.dev == dev: return p
	return null
func lost() -> Player: return who(Player.LOST)
## The one whose hand is on the mouse.
func mouse() -> Player: return who(Player.KEYS) if together() else G.players[0]
func names(sep := " and ") -> String: # "Red, Blue and Honey"
	var a := G.players.map(func(p: Player) -> String: return p.kname); return a[0] if a.size() < 2 else ", ".join(a.slice(0, -1)) + sep + a[-1]

# ---------------------------------------------------------------- in and out
func join(dev: int) -> Player:
	if G.players.size() >= MOST or who(dev): return null
	if G.players[0].dev == Player.ANY: # until now everything in the room was yours; now you have to say what you hold
		if dev == Player.KEYS and not G.main.using_pad: return null
		_take(G.players[0], G.pad.id if G.main.using_pad and G.pad.id != dev else Player.KEYS); G.players[0].let_go()      # their thumb was not for you
	var i := G.players.size(); var h := G.players[0]; var p := Player.new(); p.seat = i; var worn := _worn(dev); p.peg = _peg(dev, worn); p.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	p.outfit = (worn[2] as Array).duplicate() if not worn.is_empty() else (host() if p.peg == 0 else (G.cfg.guests[p.peg - 1] as Array).duplicate()); whole(p.outfit); p.outfit[0] = free_coat(p.outfit[0], 1); G.main.add_child(p); G.kids.insert(i, p); G.players.append(p); _take(p, dev); _left.erase(dev); _note(p)
	G.main.dress(p); _name()
	var o: Vector2 = SIDE[i]; var q := h.position + Basis(Vector3.UP, h.yaw) * Vector3(o.x, 0, o.y); if h.in_fight or h.mode in ["sled", "sleigh", "pillion", "glide", "lift", "queue"] or Peak.on(h) or h.mode == "ride" and h.position.y - G.world.ground(h.position.x, h.position.z) > 2.0: q = G.world.bell.position + Vector3(-1.5 - i, 0, 1.0)
	q = G.world.push_out(q, 0.27); p.position = G.world.at(q.x, q.z); p.yaw = h.yaw; p.cam_yaw = h.cam_yaw; p.cam_pitch = h.cam_pitch; p.wave = 1.6; p.reset_physics_interpolation(); p._was_at = p.position
	G.main.add_sled(i); G.goods.pockets(p); claim(); G.split.rebuild(); G.sfx.ui("pickup", -4.0, 0.9 + 0.12 * i); G.pad.tick(p)
	if G.main.state == "play": G.ui.toast("%s is here!" % p.kname, 3.0)
	Seek.log("is %s" % p.kname, dev) if dev >= 0 else null; return p

# ---------------------------------------------------------------- you stay you
func guid(dev: int) -> String: return "keys" if dev == Player.KEYS else (ids[dev] if ids.has(dev) else Input.get_joy_guid(dev))
static func mine(p: Player) -> String: return "keys" if p.dev == Player.KEYS else Touch.called(p.guid)
## Every controller keeps its clothes, also tomorrow: [maker and model, peg, clothes], the last one to play first.
func _book() -> Array:
	if not G.cfg.get("hands") is Array: G.cfg.hands = []
	G.cfg.hands = (G.cfg.hands as Array).filter(func(q: Variant) -> bool: return q is Array and q.size() == 3 and q[0] is String and q[1] is int and q[1] in [1, 2, 3] and q[2] is Array and q[2].size() in [4, 5] and q[2].all(func(i: Variant) -> bool: return i is int and i >= 0) and q[2][0] < G.COATS.size() and q[2][1] < G.SCARVES.size() and q[2][2] <= Kid.SANTA_HAT and q[2][3] < G.FACES.size()); return G.cfg.hands
func _note(p: Player) -> void:
	if p.peg == 0 or p.dev == Player.ANY: return      # the first peg belongs to whoever lives here, whatever they hold
	var b := _book(); for i in range(b.size() - 1, -1, -1): if b[i][0] == mine(p) and b[i][1] == p.peg: b.remove_at(i)
	b.push_front([mine(p), p.peg, p.outfit.duplicate()]); if b.size() > 12: b.resize(12)
func _free(k: int) -> bool: return not G.players.any(func(p: Player) -> bool: return p.peg == k)
## What did this controller wear last? Under its old number, or by its name; two of a kind get theirs in the order of the pegs.
## Some have another model on a cable than over Bluetooth, but at least the same maker as one that has just gone quiet.
func _worn(dev: int) -> Array:
	var g := guid(dev); var n := Touch.called(g); if _left.has(dev) and Touch.called(_left[dev][0]) == n and _free(_left[dev][1]): return _left[dev]
	for d: int in _left: if Touch.called(_left[d][0]) == n and n != "" and _free(_left[d][1]): return _left[d]
	var b := _book().filter(func(q: Array) -> bool: return _free(q[1])); b.sort_custom(func(x: Array, y: Array) -> bool: return x[1] < y[1])
	for q: Array in b: if q[0] == n: return q
	for d: int in _left: if d >= 0 and dev >= 0 and _off.get(d, false) and Touch.maker(g) != "" and Touch.kin(_left[d][0], g) and _free(_left[d][1]): return _left[d]
	return []
## Which peg are your clothes on? The one you had before, or one that nobody has used; if all are taken, the one that has waited longest.
func _peg(_dev: int, worn: Array) -> int:
	if not worn.is_empty(): return worn[1]
	var b := _book().map(func(q: Array) -> int: return q[1]); var free := [1, 2, 3, 0].filter(_free); var best: int = free[0]
	for k: int in free: if k > 0 and (b.find(k) < 0 and b.find(best) >= 0 or b.find(best) >= 0 and b.find(k) > b.find(best)): best = k
	return best
## A controller wakes up or knocks: is it one that went quiet a moment ago? `sure`: only when it says so itself.
func _theirs(dev: int, sure := false) -> Player:
	var g := guid(dev); var away := G.players.filter(func(p: Player) -> bool: return p.dev == Player.LOST)
	for p: Player in away: if p.was == dev and mine(p) == Touch.called(g): return p
	away = away.filter(func(p: Player) -> bool: return touch.since.get(dev, _now) >= p.slept - 2.0)      # one that has been lying there all along is somebody else's
	for p: Player in away: if mine(p) == Touch.called(g): return p
	if not sure: for p: Player in away: if Touch.kin(p.guid, g): return p      # the battery is flat, and the cable goes in
	return null
## Alone again, and one of those who had gone in is back: they do not take over whoever stayed.
func _guest(dev: int) -> bool:
	if together() or G.main.using_pad and dev == G.pad.id: return false
	var n := Touch.called(guid(dev)); for d: int in _left: if Touch.called(_left[d][0]) == n and (d == dev or n != "") and _left[d][1] != G.players[0].peg: return true
	return false

## A place for this controller: its own, if it went quiet a moment ago, or a new one.
func sit(dev: int) -> void:
	var p := _theirs(dev)
	if p: give(p, dev)
	elif G.players.size() < MOST: join(dev)
	elif lost(): give(lost(), dev)

## Somebody on the sofa pressed a button in the middle of the game: a view of their own, and off they go.
func log_in(dev: int) -> void:
	if who(dev) or not G.main.state in ["play", "pause", "title"]: return
	if G.players.size() >= MOST and lost() == null: G.ui.toast("Four of you is a full sofa. Whoever switches off their controller makes room.", 4.0, true); return
	sit(dev); var p := who(dev); if p and G.main.state != "title": G.ui.big(p.kname + "!")
	if G.ui._menu_name == "together": G.ui.show_together(from); return
	if G.ui._menu_name == "pause": G.ui.show_pause("%s is here!" % p.kname if p else "")
	elif G.ui._menu_name == "things": Shelf.things(G.ui._back)

## On the title the one who lives here comes first again.
func host_first() -> void:
	_left = {}; _wait = {}
	var i := G.players.find_custom(func(p: Player) -> bool: return p.peg == 0); if i == 0: return
	if i > 0: var p := G.players[i]; G.players.erase(p); G.players.push_front(p); G.kids.erase(p); G.kids.push_front(p); for k in G.players.size(): G.players[k].sit_down(k)
	else: G.players[0].peg = 0; G.goods.pockets(G.players[0])
	G.home(); G.player.cam.make_current(); claim(); G.split.rebuild(); G.main.dress_player()

func leave(p: Player) -> void:
	if G.players.size() < 2 or not p in G.players: return
	var name_ := p.kname; var his := pages.owner_() == p; _note(p); if G.main.state != "title": _left[p.was if p.dev == Player.LOST else p.dev] = ["keys" if p.dev == Player.KEYS else p.guid, p.peg, p.outfit.duplicate()]
	if p.mode == "sled": p.sled.dismount()
	G.peak_game.lose(p); G.naughty.lose(p); G.snap.lose(p); G.fish.lose(p)
	G.uni.lose(p); G.dragon.lose(p); G.herd.lose(p); G.house.forget(p); G.visit.lose(p)
	if p.mode == "roll": G.builds.set_down(p)
	if G.friends.talker == p: G.friends.stop()
	G.fight.without(p); G.balls.forget(p); G.goods.lose(p); G.ui.mail.erase(p); G.players.erase(p); G.kids.erase(p); G.pets.lose(p)      # only now: the small ones look for somebody who is still here
	for n: Npc in G.main.npcs:
		if n.foe == p: n.foe = null
		if n.prey == p: n.prey = null; n.rascal = 0.0
	G.home(); G.player.cam.make_current(); G.cat.lose(p); G.dog.pal = G.players[0]; G.main.drop_sled(); p.cam.queue_free(); p.queue_free()
	pages.gone(p, his)
	for i in G.players.size(): G.players[i].sit_down(i)
	if G.players.size() == 1: # the last one has everything in reach again
		Desk.clear()      # with one view there are no pages in a corner of it
		var o := G.players[0]; var d := o.dev; o.dev = Player.ANY; _held = {}; G.main.using_pad = d >= 0; if d >= 0: G.pad.touched(d); G.pad.refresh()
		if d == Player.LOST: G.pad.lost = true; if G.main.state == "play": G.main.pause()
		if d == Player.LOST and G.ui._menu_name == "pause": G.ui.show_pause("All the controllers are off. Switch one on,\nor carry on with the keyboard and mouse.")
	_name(); claim(); G.split.rebuild(); G.sfx.ui("click", 0.0, 0.8)
	if G.main.state == "play": G.ui.toast("%s went in for a mug of something. See you soon!" % name_, 3.0)

func _take(p: Player, dev: int) -> void:
	p.dev = dev; p.quiet = 0.0; p.guid = guid(dev) if dev >= 0 else ""; p.brand = G.pad.brand_for(dev) if dev >= 0 else 0; p.title = "Keyboard & mouse" if dev == Player.KEYS else Seek.called(dev)
	if p.title == "": p.title = "Controller"
## Give everyone a full set of buttons that only their own controller can press.
func claim() -> void: for p in G.players: claim_for(p)
func claim_for(p: Player) -> void:
	if p.seat >= 0:
		p._dash = false; p._want_throw = false
		for a: String in G.main.acts:
			var q := "%s@%d" % [a, p.seat]
			if InputMap.has_action(q): InputMap.action_erase_events(q); Input.action_release(q)
			else: InputMap.add_action(q, 0.25)
			for e in InputMap.action_get_events(a):
				var joy := e is InputEventJoypadButton or e is InputEventJoypadMotion
				if Desk.of(p): continue      # their hands are full: the page has them
				if joy and p.dev >= 0: var x: InputEvent = e.duplicate(); x.device = p.dev; InputMap.action_add_event(q, x)
				elif not joy and p.dev == Player.KEYS: InputMap.action_add_event(q, e)

func _name() -> void: for p in G.players: p.kname = G.NAMES[p.outfit[0]] if together() else "You"
## Clothes are [coat, scarf, hat, hair, skin]. Up to 4.1 the skin came with the hair; whoever is from then keeps the one they had.
static func whole(o: Array) -> Array:
	if o.size() == 4: o.append(Kid.tone_of(o[3]))
	return o
static func host() -> Array: return whole([G.cfg.coat, G.cfg.scarf, G.cfg.hat, G.cfg.face]) if G.cfg.get("tone", -1) < 0 else [G.cfg.coat, G.cfg.scarf, G.cfg.hat, G.cfg.face, G.cfg.tone]
## Next time they find their own clothes on the peg.
func _keep() -> void:
	for i in G.players.size():
		var o := G.players[i].outfit
		if G.players[i].peg > 0: G.cfg.guests[G.players[i].peg - 1] = o.duplicate(); _note(G.players[i])
		else: G.cfg.coat = o[0]; G.cfg.scarf = o[1]; G.cfg.hat = o[2]; G.cfg.face = o[3]; G.cfg.tone = whole(o)[4]
	G.main.save_cfg()
## No two coats the same: from behind, a coat is all you see of a friend.
func free_coat(c: int, step: int, but: Player = null) -> int:
	for i in G.COATS.size():
		if not G.players.any(func(p: Player) -> bool: return p != but and p.outfit[0] == c) and (G.goods == null or G.goods.wearable("coat", c)): return c
		c = posmod(c + step, G.COATS.size())
	return c
## You took your coat from the wardrobe. A friend in the same one changes theirs.
func fit() -> void:
	for p in G.players.slice(1): if p.outfit[0] == G.players[0].outfit[0]: p.outfit[0] = free_coat(p.outfit[0], 1, p); G.main.dress(p)
	_name(); G.split.renamed()
func change(p: Player, what: int, step: int) -> void:
	whole(p.outfit); var n: int = [G.COATS.size(), G.SCARVES.size(), G.HATS.size(), G.FACES.size(), Kid.TONES.size()][what]; p.outfit[what] = posmod(p.outfit[what] + step, n) if what >= 3 else G.goods.next(["coat", "scarf", "hat"][what], p.outfit[what], step)
	if what == 0: p.outfit[0] = free_coat(p.outfit[0], step, p)
	G.main.dress(p); _name(); _keep(); G.split.renamed(); G.sfx.ui("click", -6.0, 1.0 + 0.1 * what)

# ---------------------------------------------------------------- controllers that fall asleep
## True when this was about somebody's place at the table; playing alone is Pad's business.
func changed(dev: int, on: bool) -> bool:
	_off[dev] = not on
	if on: touch.woke(dev)
	else: _wait.erase(dev); touch.gone(dev); _spoke.erase(dev); if _asked.has(dev): _hush_ask()
	if on and not G.pad.lost and G.main.state != "title" and _guest(dev): G.ui.toast("Another controller is awake. Any button on it logs in.", 4.5); return true
	if not together(): return false
	if not on:
		var p := who(dev); if p == null: return true
		p.was = dev; p.slept = _now; p.dev = Player.LOST; p.nap = GRACE; claim()      # nobody else has to stop for it
		if G.ui._menu_name == "together": G.ui.show_together(from)
	elif Pad.real(dev): awake(dev)
	return true
func awake(dev: int) -> void:
	if who(dev): return      # a button was quicker than the news: its child is here already
	var p := _theirs(dev, true); if p: give(p, dev)
	elif G.main.state == "play" and G.players.size() < MOST: G.ui.toast("Another controller is awake. Any button on it logs in.", 4.5)
func give(p: Player, dev: int) -> void:
	_take(p, dev); claim(); p.let_go(); G.pad.tick(p)
	if G.ui._menu_name == "pause": G.main.using_pad = pages.owner_().dev >= 0; G.ui.show_pause("%s's controller is back." % p.kname)
	elif G.ui._menu_name == "together": G.ui.show_together(from)

## A button pressed by somebody who has no place yet: in the middle of the game that is all it takes to log in. True: that was one of those.
## Alone, whatever you pick up is yours, so a controller only counts as another person's while the one you hold (or the keyboard) is in use as well.
func knock(e: InputEvent) -> bool:
	touch.hear(e); var d := e.device; var p := who(d); if p and touch.meant(e): p.quiet = 0.0
	if p: # on the title, whoever sat down by mistake gets up again
		if together() and p.seat > 0 and G.main.state == "title" and G.ui._menu_name == "title" and e is InputEventJoypadButton and e.pressed and e.button_index == (JOY_BUTTON_A if p.brand == Pad.NINTENDO else JOY_BUTTON_B): leave(p); return true
		return false
	if _wait.has(d): return true      # on their way in. What that thumb does meanwhile is not for anybody else
	if _asked.has(d): return _answer(e)
	if not (e is InputEventJoypadButton and e.pressed or touch.pulled(e)):      # a pushed stick may be a worn one, but it deserves an answer
		if together() and e is InputEventJoypadMotion: Seek.moved(e)
		return false
	if not G.main.state in ["play", "pause", "title"] or G.ui._menu_name in ["together", "seek", "ask", "close", "buttons", "measure"]: return false      # these read the buttons themselves, or need a quiet moment
	if not together():
		if G.main.state == "play" and not G.main.using_pad and not _guest(d) and _now - _typed < 60.0 and not busy(): _ask(d); return true
		if not _guest(d) and (yours(d) if G.main.using_pad or G.main.state == "title" else not busy()): return false
		G.players[0].cool = 0.25
	if not _wait.has(d): _wait[d] = _now
	return true
## Somebody plays with the keyboard, and a controller speaks up. The same person, who has put the keyboard down, or a second one? Only they know.
var _asked := {}; var _typed := -99.0; var _card: PanelContainer
func _ask(d: int) -> void:
	for o: int in _asked: if o != d: _hush_ask(); _wait[o] = _now; _wait[d] = _now; G.players[0].cool = 0.25; return      # two controllers at once: nobody holds both
	_asked = {d: _now}; if not is_instance_valid(_card): _card = G.ui.panel(Color(UI.PAPER, 0.96), 20, 16); _card.mouse_filter = Control.MOUSE_FILTER_IGNORE; G.ui.root.add_child(_card)
	for c in _card.get_children(): c.free()
	var k: Dictionary = Pad.NAMES[G.pad.brand_for(d)]; var nin := G.pad.brand_for(d) == Pad.NINTENDO; var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 4); _card.add_child(v)
	for q: Array in [["Hello, %s!" % ("phone" if Phones.has(d) else "controller"), 24, UI.ROSE], ["%s   I'm somebody else: a view of my own" % (k.b if nin else k.a), 19, UI.INK], ["%s   It's still me, with a controller now" % (k.a if nin else k.b), 19, UI.INK]]: v.add_child(G.ui.label(q[0], q[1], q[2], 600))
	_card.visible = true; _card.reset_size(); _card.position = Vector2((G.ui.root.size.x - _card.size.x) / 2, G.ui.root.size.y - _card.size.y - 18.0); G.sfx.ui("pickup", -6.0, 1.1)
func _answer(e: InputEvent) -> bool:
	if not (e is InputEventJoypadButton and e.pressed) or _now - _asked[e.device] < 0.25: return true
	var nin := G.pad.brand_for(e.device) == Pad.NINTENDO; if e.button_index == (JOY_BUTTON_B if nin else JOY_BUTTON_A): _hush_ask(); _wait[e.device] = _now; G.players[0].cool = 0.25
	elif e.button_index == (JOY_BUTTON_A if nin else JOY_BUTTON_B): _hush_ask(); _typed = -99.0; G.players[0].cool = 0.25; G.main.using_pad = true; used(false, e.device); G.pad.touched(e.device); return true
	return true
func _hush_ask() -> void: _asked = {}; if is_instance_valid(_card): _card.visible = false
func used(keys: bool, dev := -1) -> void:
	if keys: _keys = _now if G.main.state == "play" else -9.0; if together() and who(Player.KEYS): who(Player.KEYS).quiet = 0.0
	if not keys: _spoke[dev] = true
## Did somebody mean to do this, or is it only a worn stick that never comes to rest?
func meant(e: InputEvent) -> bool: return e is InputEventJoypadButton or absf(e.axis_value) > 0.5 and (G.main.bot or touch.live.has(e.device))
## Playing alone: is this the controller you hold? Yes, unless you hold another one that is awake.
func yours(dev: int) -> bool: return dev == G.pad.id or not G.main.using_pad or _off.get(G.pad.id, false) or not _spoke.has(G.pad.id)
const WALK := ["up", "down", "left", "right"]
static func _pressed(e: InputEvent) -> bool: return e is InputEventKey and (Input.is_physical_key_pressed(e.physical_keycode) if e.physical_keycode != 0 else Input.is_key_pressed(e.keycode))
## Is a hand on the keyboard or the mouse at this very moment? Somebody who has just put them down and picks up a controller is still one person.
func busy() -> bool: return _now - _keys < 0.25 or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or WALK.any(func(a: String) -> bool: return InputMap.action_get_events(a).any(_pressed))
## Walking with the keys while the controller is in use as well: there are two of you, and the controller gets a child of its own.
func typing(e: InputEvent) -> void:
	if together(): _type_in(e); return
	if together() or G.main.state != "play" or not G.main.using_pad or not (e is InputEventKey and e.pressed) or _off.get(G.pad.id, false) or not WALK.any(func(a: String) -> bool: return e.is_action(a)): return
	if _guest(Player.KEYS): join(Player.KEYS)
	elif touch.held(G.pad.id): var d := G.pad.id; G.main.using_pad = false; join(d); G.main.using_pad = false
## The others hold controllers, and somebody takes the keyboard: the space bar or Enter, or a walking key for as long as it takes to mean it.
func _type_in(e: InputEvent) -> void:
	if G.main.state != "play" or who(Player.KEYS) or G.players.size() >= MOST or not (e is InputEventKey and e.pressed) or e.alt_pressed or e.ctrl_pressed: return
	var c: int = e.physical_keycode if e.physical_keycode != 0 else e.keycode
	if not (not e.echo and c in [KEY_SPACE, KEY_ENTER, KEY_KP_ENTER] or e.echo and WALK.any(func(a: String) -> bool: return e.is_action(a, false))): return
	var p := join(Player.KEYS); if p: p.cool = 0.25; G.ui.big(p.kname + "!")
## Where the sticks (or the keys) point; `eye`: the one for looking. Alone, whatever you pick up steers you, but not a stick that leans by itself, nor one in somebody else's hand.
func steer(p: Player, eye := "") -> Vector2:
	var v := Input.get_vector(p.act(eye + "left"), p.act(eye + "right"), p.act(eye + "up"), p.act(eye + "down"))
	if p.dev != Player.ANY or v == Vector2.ZERO or not touch.since.keys().any(func(d: int) -> bool: return not (yours(d) and touch.live.has(d)) and range(4).any(func(a: int) -> bool: return absf(Input.get_joy_axis(d, a as JoyAxis)) > 0.2)): return v
	var s: Array = ["left", "right", "up", "down"].map(func(a: String) -> float:
		var o := 0.0
		for e in InputMap.action_get_events(eye + a):
			if _pressed(e): o = 1.0
			elif e is InputEventJoypadMotion and G.main.using_pad and touch.live.has(G.pad.id): o = maxf(o, (Input.get_joy_axis(G.pad.id, e.axis) * signf(e.axis_value) - 0.25) / 0.75)
		return o)
	return Vector2(s[1] - s[0], s[3] - s[2]).limit_length(1.0)
## Whoever is asking for something in the pause menu.
func asked() -> Player: return pages.owner_()

# ---------------------------------------------------------------- the "Play together" page
func open(back: Callable) -> void:
	from = back; _held = {}; var p := G.players[0]
	if p.dev == Player.ANY: _take(p, G.pad.id if G.main.using_pad else Player.KEYS); claim(); _name()
## Leaving the page alone: everything in reach is yours again.
func shut() -> void: if not together(): G.players[0].dev = Player.ANY
func go() -> void:
	shut(); G.sfx.ui("click")
	if G.main.state == "title": G.main.start_play()
	else: G.main.resume()
func away() -> void: shut(); from.call()

## On that page every button belongs to the hand that holds it, so it is read here and not by the menu.
func input(e: InputEvent) -> bool:
	if pages.input(e) or Seek.hush(e): return true
	if G.ui._menu_name != "together": return false
	var dev := e.device; var b := -1
	if e is InputEventJoypadButton: if not e.pressed: return true
	if e is InputEventJoypadButton: b = e.button_index
	elif e is InputEventJoypadMotion:
		if e.axis > JOY_AXIS_LEFT_Y:
			if who(dev) and touch.pulled(e): Phones.open(G.ui.show_together.bind(from))
			return true
		var key := "%d/%d" % [dev, e.axis]; var way := 0 if absf(e.axis_value) < 0.35 else (int(signf(e.axis_value)) if absf(e.axis_value) > 0.6 else int(_held.get(key, 0)))
		if way == int(_held.get(key, 0)): return true
		_held[key] = way; if way == 0: return true
		b = [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT][int(way > 0)] if e.axis == JOY_AXIS_LEFT_X else [JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN][int(way > 0)]
	elif e is InputEventKey:
		if not e.pressed or e.echo: return true
		dev = Player.KEYS; var c: int = e.physical_keycode if e.physical_keycode != 0 else e.keycode
		b = {KEY_SPACE: JOY_BUTTON_A, KEY_ENTER: JOY_BUTTON_START, KEY_KP_ENTER: JOY_BUTTON_START, KEY_BACKSPACE: JOY_BUTTON_B, KEY_LEFT: JOY_BUTTON_DPAD_LEFT, KEY_A: JOY_BUTTON_DPAD_LEFT, KEY_RIGHT: JOY_BUTTON_DPAD_RIGHT, KEY_D: JOY_BUTTON_DPAD_RIGHT, KEY_UP: JOY_BUTTON_DPAD_UP, KEY_W: JOY_BUTTON_DPAD_UP, KEY_DOWN: JOY_BUTTON_DPAD_DOWN, KEY_S: JOY_BUTTON_DPAD_DOWN, KEY_E: JOY_BUTTON_X, KEY_F: JOY_BUTTON_Y, KEY_Q: JOY_BUTTON_LEFT_SHOULDER, KEY_TAB: JOY_BUTTON_RIGHT_SHOULDER}.get(c, -1)
		if c == KEY_ESCAPE: away(); return true
		if c == KEY_P: Phones.open(G.ui.show_together.bind(from)); return true
		if c in [KEY_F3, KEY_F11]: return false
	else: return false
	var yes := JOY_BUTTON_A; var no := JOY_BUTTON_B; if dev >= 0 and G.pad.brand_for(dev) == Pad.NINTENDO: yes = JOY_BUTTON_B; no = JOY_BUTTON_A
	var p := who(dev)
	if p == null:
		if dev >= 0 and b != no: # any button will do, but one goes back. It waits for a moment: one controller that Windows shows twice is still one person
			if not _wait.has(dev): _wait[dev] = _now
			return true
		if b == yes: sit(dev)
		elif b == no: away(); return true
	else:
		match b:
			JOY_BUTTON_DPAD_LEFT: change(p, 0, -1)
			JOY_BUTTON_DPAD_RIGHT: change(p, 0, 1)
			JOY_BUTTON_DPAD_UP: change(p, 2, -1)
			JOY_BUTTON_DPAD_DOWN: change(p, 2, 1)
			JOY_BUTTON_X: change(p, 1, 1)
			JOY_BUTTON_Y: change(p, 3, 1)
			JOY_BUTTON_LEFT_SHOULDER: change(p, 4, 1)
			JOY_BUTTON_RIGHT_SHOULDER: G.cfg.stacked = not G.cfg.stacked; G.main.save_cfg(); G.split.rebuild(); G.sfx.ui("click")
			JOY_BUTTON_START: go(); return true
			JOY_BUTTON_BACK: Seek.open(G.ui.show_together.bind(from), dev); return true
			_:
				if b == yes: p.wave = 1.4; G.pad.tick(p); G.sfx.ui("hover")
				elif b == no:
					if together(): leave(p)
					else: away(); return true
	if G.ui._menu_name == "together": G.ui.show_together(from)
	return true
