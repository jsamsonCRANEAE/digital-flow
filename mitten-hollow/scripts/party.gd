class_name Party
extends Node
## Who is playing. One to four people on one screen, each with a controller of their own; one of them may use the keyboard and mouse.
## The first is whoever lives here. The others come and go whenever they like, and nothing they did in the snow goes with them.

const MOST := 4
const SIDE := [Vector2.ZERO, Vector2(1.1, 0.2), Vector2(-1.1, 0.2), Vector2(0.2, 1.3)]      # where they stand when they come in, next to the first
var _held := {}                  # which way each stick is pushed on the "Play together" page: one push, one step
var from := Callable()           # where that page goes back to
const GRACE := 4.0               # seconds a controller may be quiet before its child goes in: batteries and Bluetooth hiccup, people switch off
const TWO := 1.2                 # keyboard and controller used this close together: that takes two people
var by := -1                     # whoever opened the pause menu
var _off := {}; var _spoke := {}; var _wait := {}; var _heard := {}; var _now := 0.0; var _pegs := {}; var _keys := -9.0; var _pads := -9.0

func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = -5

func _process(dt: float) -> void:
	_now += dt; if G.main.state == "boot" or G.main.bot and _wait.is_empty() and lost() == null: return
	for d: int in _wait.keys():
		if _now < _wait[d][1] + 0.12: continue
		var w: Array = _wait[d]; _wait.erase(d); if not _echo(d, w): log_in(d)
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
		_take(G.players[0], G.pad.id if G.main.using_pad and G.pad.id != dev else Player.KEYS)
	var i := G.players.size(); var h := G.players[0]; var p := Player.new(); p.seat = i; p.peg = _peg(Input.get_joy_guid(dev) if dev >= 0 else "keys"); p.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	p.outfit = [G.cfg.coat, G.cfg.scarf, G.cfg.hat, G.cfg.face] if p.peg == 0 else (G.cfg.guests[p.peg - 1] as Array).duplicate(); p.outfit[0] = free_coat(p.outfit[0], 1); G.main.add_child(p); G.kids.insert(i, p); G.players.append(p); _take(p, dev)
	G.main.dress(p, false); _name()
	var o: Vector2 = SIDE[i]; var q := h.position + Basis(Vector3.UP, h.yaw) * Vector3(o.x, 0, o.y); if h.in_fight or h.mode == "sled": q = G.world.bell.position + Vector3(-1.5 - i, 0, 1.0)
	q = G.world.push_out(q, 0.27); p.position = G.world.at(q.x, q.z); p.yaw = h.yaw; p.cam_yaw = h.cam_yaw; p.cam_pitch = h.cam_pitch; p.wave = 1.6; p.reset_physics_interpolation(); p._was_at = p.position
	G.main.add_sled(i); G.goods.pockets(p); claim(); G.split.rebuild(); G.sfx.ui("pickup", -4.0, 0.9 + 0.12 * i); G.pad.tick(p)
	if G.main.state == "play": G.ui.toast("%s is here!" % p.kname, 3.0)
	return p

## Which peg are your clothes on? The one you had before, or one that nobody has used today. The first belongs to whoever lives here.
func _peg(guid: String) -> int:
	var free := range(MOST).filter(func(k: int) -> bool: return not G.players.any(func(p: Player) -> bool: return p.peg == k)); var others := []
	for g: String in _pegs: if g != guid: others += _pegs[g]
	for k: int in _pegs.get(guid, []): if k in free: return k
	for k: int in free: if not k in others: return k
	return free[-1]

## A place for this controller: its own, if it went quiet a moment ago, or a new one.
func sit(dev: int) -> void:
	var g := Input.get_joy_guid(dev) if dev >= 0 else ""; var same := G.players.filter(func(p: Player) -> bool: return p.dev == Player.LOST and p.guid == g)
	if not same.is_empty(): give(same[0], dev)
	elif G.players.size() < MOST: join(dev)
	elif lost(): give(lost(), dev)

## Somebody on the sofa pressed a button in the middle of the game: a view of their own, and off they go.
func log_in(dev: int) -> void:
	if who(dev) or not G.main.state in ["play", "pause"]: return
	if G.players.size() >= MOST and lost() == null: G.ui.toast("Four of you is a full sofa. Whoever switches off their controller makes room.", 4.0); return
	sit(dev); var p := who(dev); if p: G.ui.big(p.kname + "!")
	if G.ui._menu_name == "pause": G.ui.show_pause("%s is here!" % p.kname if p else "")

## On the title the one who lives here comes first again.
func host_first() -> void:
	var i := G.players.find_custom(func(p: Player) -> bool: return p.peg == 0); if i == 0: return
	if i > 0: var p := G.players[i]; G.players.erase(p); G.players.push_front(p); G.kids.erase(p); G.kids.push_front(p); for k in G.players.size(): G.players[k].sit_down(k)
	else: G.players[0].peg = 0; G.goods.pockets(G.players[0])
	G.home(); G.player.cam.make_current(); claim(); G.split.rebuild(); G.main.dress_player()

func leave(p: Player) -> void:
	if G.players.size() < 2: return
	var name_ := p.kname; if p.mode == "sled": p.sled.dismount()
	G.uni.lose(p)
	if p.mode == "roll": G.builds.set_down(p)
	if G.friends.talker == p: G.friends.stop()
	var mine: Array = _pegs.get(p.guid if p.dev != Player.KEYS else "keys", []); mine.erase(p.peg); mine.push_front(p.peg); _pegs[p.guid if p.dev != Player.KEYS else "keys"] = mine; if Shelf.who == p: Shelf.who = null; if G.main.state == "pause" and G.ui._menu_name == "shop": G.main.resume.call_deferred()
	G.fight.without(p); G.balls.forget(p); G.goods.lose(p); G.players.erase(p); G.kids.erase(p)
	for n: Npc in G.main.npcs:
		if n.foe == p: n.foe = null
		if n.prey == p: n.prey = null; n.rascal = 0.0
	G.home(); G.player.cam.make_current(); G.cat.lose(p); G.dog.pal = G.players[0]; G.main.drop_sled(); p.cam.queue_free(); p.queue_free()
	for i in G.players.size(): G.players[i].sit_down(i)
	if G.players.size() == 1: # the last one has everything in reach again
		var o := G.players[0]; var d := o.dev; o.dev = Player.ANY; _held = {}; G.main.using_pad = d >= 0; if d >= 0: G.pad.touched(d); G.pad.refresh()
		if d == Player.LOST: G.pad.lost = true; if G.main.state == "play": G.main.pause()
		if d == Player.LOST and G.ui._menu_name == "pause": G.ui.show_pause("All the controllers are off. Switch one on,\nor carry on with the keyboard and mouse.")
	_name(); claim(); G.split.rebuild(); G.sfx.ui("click", 0.0, 0.8)
	if G.main.state == "play": G.ui.toast("%s went in for a mug of something. See you soon!" % name_, 3.0)

func _take(p: Player, dev: int) -> void:
	p.dev = dev; p.guid = Input.get_joy_guid(dev) if dev >= 0 else ""; p.brand = G.pad.brand_for(dev) if dev >= 0 else 0; p.title = "Keyboard & mouse" if dev == Player.KEYS else Input.get_joy_name(dev)
	if p.title == "": p.title = "Controller"
## Give everyone a full set of buttons that only their own controller can press.
func claim() -> void:
	for p in G.players:
		p._dash = false; p._want_throw = false
		for a: String in G.main.acts:
			var q := "%s@%d" % [a, p.seat]
			if InputMap.has_action(q): InputMap.action_erase_events(q); Input.action_release(q)
			else: InputMap.add_action(q, 0.25)
			for e in InputMap.action_get_events(a):
				var joy := e is InputEventJoypadButton or e is InputEventJoypadMotion
				if joy and p.dev >= 0: var x: InputEvent = e.duplicate(); x.device = p.dev; InputMap.action_add_event(q, x)
				elif not joy and p.dev == Player.KEYS: InputMap.action_add_event(q, e)

func _name() -> void: for p in G.players: p.kname = G.NAMES[p.outfit[0]] if together() else "You"
## Next time they find their own clothes on the peg.
func _keep() -> void:
	for i in G.players.size():
		var o := G.players[i].outfit
		if G.players[i].peg > 0: G.cfg.guests[G.players[i].peg - 1] = o.duplicate()
		else: G.cfg.coat = o[0]; G.cfg.scarf = o[1]; G.cfg.hat = o[2]; G.cfg.face = o[3]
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
	var n: int = [G.COATS.size(), G.SCARVES.size(), G.HATS.size(), G.FACES.size()][what]; p.outfit[what] = posmod(p.outfit[what] + step, n) if what == 3 else G.goods.next(["coat", "scarf", "hat"][what], p.outfit[what], step)
	if what == 0: p.outfit[0] = free_coat(p.outfit[0], step, p)
	G.main.dress(p); _name(); _keep(); G.split.renamed(); G.sfx.ui("click", -6.0, 1.0 + 0.1 * what)

# ---------------------------------------------------------------- controllers that fall asleep
## True when this was about somebody's place at the table; playing alone is Pad's business.
func changed(dev: int, on: bool) -> bool:
	_off[dev] = not on; if not on: _wait.erase(dev)
	if not together(): return false
	if not on:
		var p := who(dev); if p == null: return true
		p.dev = Player.LOST; p.nap = GRACE; claim()      # nobody else has to stop for it
		if G.ui._menu_name == "together": G.ui.show_together(from)
	elif Pad.real(dev):
		var same := G.players.filter(func(p: Player) -> bool: return p.dev == Player.LOST and p.guid == Input.get_joy_guid(dev))
		if not same.is_empty(): give(same[0], dev)
		elif G.main.state == "play" and G.players.size() < MOST: G.ui.toast("Another controller is awake. Any button on it logs in.", 4.5)
	return true
func give(p: Player, dev: int) -> void:
	_take(p, dev); claim(); p.let_go(); G.pad.tick(p)
	if G.ui._menu_name == "pause": G.main.using_pad = true; G.ui.show_pause("%s's controller is back." % p.kname)
	elif G.ui._menu_name == "together": G.ui.show_together(from)

## A button pressed by somebody who has no place yet: in the middle of the game that is all it takes to log in. True: that was one of those.
## Alone, whatever you pick up is yours, so a controller only counts as another person's while the one you hold (or the keyboard) is in use as well.
func knock(e: InputEvent) -> bool:
	if not (e is InputEventJoypadButton and e.pressed): return false
	var d := e.device; _heard[d] = [e.button_index, _now]
	if not G.main.state in ["play", "pause"] or not G.ui._menu_name in ["", "pause", "shop", "things", "book"] or who(d): return false
	if not together():
		if G.main.using_pad and yours(d): return false
		if not G.main.using_pad and _now - _keys > TWO: return false
		G.players[0].cool = 0.25
	if not _wait.has(d): _wait[d] = _heard[d]
	return true
## Some programs show Windows one controller as two. Those say everything at the same moment, and nobody logs in twice.
func _echo(d: int, w: Array) -> bool:
	return _heard.keys().any(func(o: int) -> bool: return o != d and not _wait.has(o) and (who(o) != null or not together() and o == G.pad.id and G.main.using_pad) and _heard[o][0] == w[0] and absf(_heard[o][1] - w[1]) < 0.12)
func used(keys: bool, dev := -1) -> void:
	if keys: _keys = _now if G.main.state == "play" else -9.0
	else: _pads = _now; _spoke[dev] = true
## Playing alone: is this the controller you hold? Yes, unless you hold another one that is awake.
func yours(dev: int) -> bool: return dev == G.pad.id or not G.main.using_pad or _off.get(G.pad.id, false) or not _spoke.has(G.pad.id)
## Walking with the keys while the controller is in use as well: there are two of you, and the controller gets a child of its own.
func typing(e: InputEvent) -> void:
	if together() or G.main.state != "play" or not G.main.using_pad or not (e is InputEventKey and e.pressed) or _now - _pads > TWO or _off.get(G.pad.id, false): return
	if ["up", "down", "left", "right"].any(func(a: String) -> bool: return e.is_action(a)): var d := G.pad.id; G.main.using_pad = false; join(d); G.main.using_pad = false
## Whoever is asking for something in the pause menu.
func asked() -> Player: var p := who(by); return p if p else G.players[0]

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
	if G.ui._menu_name != "together": return false
	var dev := e.device; var b := -1
	if e is InputEventJoypadButton: if not e.pressed: return true
	if e is InputEventJoypadButton: b = e.button_index
	elif e is InputEventJoypadMotion:
		if e.axis > JOY_AXIS_LEFT_Y: return true
		var key := "%d/%d" % [dev, e.axis]; var way := 0 if absf(e.axis_value) < 0.35 else (int(signf(e.axis_value)) if absf(e.axis_value) > 0.6 else int(_held.get(key, 0)))
		if way == int(_held.get(key, 0)): return true
		_held[key] = way; if way == 0: return true
		b = [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT][int(way > 0)] if e.axis == JOY_AXIS_LEFT_X else [JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN][int(way > 0)]
	elif e is InputEventKey:
		if not e.pressed or e.echo: return true
		dev = Player.KEYS; var c: int = e.physical_keycode if e.physical_keycode != 0 else e.keycode
		b = {KEY_SPACE: JOY_BUTTON_A, KEY_ENTER: JOY_BUTTON_START, KEY_KP_ENTER: JOY_BUTTON_START, KEY_BACKSPACE: JOY_BUTTON_B, KEY_LEFT: JOY_BUTTON_DPAD_LEFT, KEY_A: JOY_BUTTON_DPAD_LEFT, KEY_RIGHT: JOY_BUTTON_DPAD_RIGHT, KEY_D: JOY_BUTTON_DPAD_RIGHT, KEY_UP: JOY_BUTTON_DPAD_UP, KEY_W: JOY_BUTTON_DPAD_UP, KEY_DOWN: JOY_BUTTON_DPAD_DOWN, KEY_S: JOY_BUTTON_DPAD_DOWN, KEY_E: JOY_BUTTON_X, KEY_F: JOY_BUTTON_Y, KEY_TAB: JOY_BUTTON_RIGHT_SHOULDER}.get(c, -1)
		if c == KEY_ESCAPE: away(); return true
		if c in [KEY_F3, KEY_F11]: return false
	else: return false
	var yes := JOY_BUTTON_A; var no := JOY_BUTTON_B; if dev >= 0 and G.pad.brand_for(dev) == Pad.NINTENDO: yes = JOY_BUTTON_B; no = JOY_BUTTON_A
	var p := who(dev)
	if p == null:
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
			JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_RIGHT_SHOULDER: G.cfg.stacked = not G.cfg.stacked; G.main.save_cfg(); G.split.rebuild(); G.sfx.ui("click")
			JOY_BUTTON_START: go(); return true
			_:
				if b == yes: p.wave = 1.4; G.pad.tick(p); G.sfx.ui("hover")
				elif b == no:
					if together(): leave(p)
					else: away(); return true
	if G.ui._menu_name == "together": G.ui.show_together(from)
	return true
