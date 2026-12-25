class_name Party
extends Node
## Who is playing. One to four people on one screen, each with a controller of their own; one of them may use the keyboard and mouse.
## The first is whoever lives here. The others come and go whenever they like, and nothing they did in the snow goes with them.

const MOST := 4
const SIDE := [Vector2.ZERO, Vector2(1.1, 0.2), Vector2(-1.1, 0.2), Vector2(0.2, 1.3)]      # where they stand when they come in, next to the first
var _held := {}                  # which way each stick is pushed on the "Play together" page: one push, one step
var from := Callable()           # where that page goes back to

func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS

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
	var i := G.players.size(); var h := G.players[0]; var p := Player.new(); p.seat = i; p.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	p.outfit = (G.cfg.guests[i - 1] as Array).duplicate(); p.outfit[0] = free_coat(p.outfit[0], 1); G.main.add_child(p); G.kids.insert(i, p); G.players.append(p); _take(p, dev)
	G.main.dress(p, false); _name()
	var o: Vector2 = SIDE[i]; var q := h.position + Basis(Vector3.UP, h.yaw) * Vector3(o.x, 0, o.y); if h.in_fight or h.mode == "sled": q = G.world.bell.position + Vector3(-1.5 - i, 0, 1.0)
	q = G.world.push_out(q, 0.27); p.position = G.world.at(q.x, q.z); p.yaw = h.yaw; p.cam_yaw = h.cam_yaw; p.cam_pitch = h.cam_pitch; p.wave = 1.6; p.reset_physics_interpolation(); p._was_at = p.position
	G.main.add_sled(i); _keep(); claim(); G.split.rebuild(); G.sfx.ui("pickup", -4.0, 0.9 + 0.12 * i); G.pad.tick(p)
	if G.main.state == "play": G.ui.toast("%s is here!" % p.kname, 3.0)
	return p

## A place for this controller: that of somebody whose own fell asleep, or a new one.
func sit(dev: int) -> void:
	if lost(): give(lost(), dev)
	else: join(dev)

func leave(p: Player) -> void:
	if G.players.size() < 2: return
	var name_ := p.kname; if p.mode == "sled": p.sled.dismount()
	if p.mode == "roll": G.builds.set_down(p)
	if G.friends.talker == p: G.friends.stop()
	G.fight.without(p); G.balls.forget(p); G.players.erase(p); G.kids.erase(p)
	for n: Npc in G.main.npcs:
		if n.foe == p: n.foe = null
		if n.prey == p: n.prey = null; n.rascal = 0.0
	G.home(); G.player.cam.make_current(); G.cat.lose(p); G.dog.pal = G.players[0]; G.main.drop_sled(); p.cam.queue_free(); p.queue_free()
	for i in G.players.size(): G.players[i].sit_down(i)
	if G.players.size() == 1: G.players[0].dev = Player.ANY; _held = {}
	_name(); _keep(); claim(); G.split.rebuild(); G.sfx.ui("click", 0.0, 0.8)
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
		if i > 0: G.cfg.guests[i - 1] = o.duplicate()
		else: G.cfg.coat = o[0]; G.cfg.scarf = o[1]; G.cfg.hat = o[2]; G.cfg.face = o[3]
	G.main.save_cfg()
## No two coats the same: from behind, a coat is all you see of a friend.
func free_coat(c: int, step: int, but: Player = null) -> int:
	for i in G.COATS.size():
		if not G.players.any(func(p: Player) -> bool: return p != but and p.outfit[0] == c): return c
		c = posmod(c + step, G.COATS.size())
	return c
## You took your coat from the wardrobe. A friend in the same one changes theirs.
func fit() -> void:
	for p in G.players.slice(1): if p.outfit[0] == G.players[0].outfit[0]: p.outfit[0] = free_coat(p.outfit[0], 1, p); G.main.dress(p)
	_name(); G.split.renamed()
func change(p: Player, what: int, step: int) -> void:
	var n: int = [G.COATS.size(), G.SCARVES.size(), G.HATS.size(), G.FACES.size()][what]; p.outfit[what] = posmod(p.outfit[what] + step, n)
	if what == 0: p.outfit[0] = free_coat(p.outfit[0], step, p)
	G.main.dress(p); _name(); _keep(); G.split.renamed(); G.sfx.ui("click", -6.0, 1.0 + 0.1 * what)

# ---------------------------------------------------------------- controllers that fall asleep
## True when this was about somebody's place at the table; playing alone is Pad's business.
func changed(dev: int, on: bool) -> bool:
	if not together(): return false
	if not on:
		var p := who(dev); if p == null: return true
		p.dev = Player.LOST; claim()
		if G.main.state == "play": G.main.pause()
		if G.ui._menu_name == "pause": G.ui.show_pause(_asleep())
		elif G.ui._menu_name == "together": G.ui.show_together(from)
	elif Pad.real(dev):
		var same := G.players.filter(func(p: Player) -> bool: return p.dev == Player.LOST and p.guid == Input.get_joy_guid(dev))
		var p: Player = same[0] if not same.is_empty() else lost()
		if p: give(p, dev)
		elif G.main.state == "play" and G.players.size() < MOST: G.ui.toast("Another controller is awake. Press %s on it to join in." % Pad.NAMES[G.pad.brand_for(dev)].start, 4.5)
	return true
func give(p: Player, dev: int) -> void:
	_take(p, dev); claim(); p.let_go(); G.pad.tick(p)
	if G.ui._menu_name == "pause": G.main.using_pad = true; G.ui.show_pause("%s's controller is back." % p.kname if lost() == null else _asleep())
	elif G.ui._menu_name == "together": G.ui.show_together(from)
func _asleep() -> String:
	return "%s's controller fell asleep. Switch it back on, or press\nany button on another one. The rest of you can also carry on." % lost().kname

## Buttons pressed by somebody who has no place yet. True: that was one of those.
func knock(e: InputEvent) -> bool:
	if not together() or not (e is InputEventJoypadButton and e.pressed) or who(e.device): return false
	var p := lost()
	if p and G.main.state in ["play", "pause"]: give(p, e.device); return true
	if G.main.state == "play" and e.button_index == JOY_BUTTON_START and join(e.device): return true
	return false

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
