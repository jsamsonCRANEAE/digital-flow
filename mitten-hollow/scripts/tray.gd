class_name Tray
extends Control
## Everything that pops up to tell you something lies along the bottom edge, one above the other: which button does what, messages, what a friend is
## saying, and the big news. Nothing stands in front of what you are looking at. One for the whole screen (UI), and one for each view of a split one (Pane).

const EDGE := 10.0; const GAP := 6.0
var ask: Control; var toast: Control; var ban: Control; var balls: Control; var hint: Control; var who := func() -> Player: return G.player
var card: Control                # somebody you are holding up: see fishing.gd
var said: Array = []             # what friends are saying, the newest last: see UI.place_bubble

static func make(to: Control) -> Tray: var t := Tray.new(); t.set_anchors_preset(Control.PRESET_FULL_RECT); t.mouse_filter = Control.MOUSE_FILTER_IGNORE; to.add_child(t); return t
func put(c: Control) -> Control: add_child(c); c.set_anchors_preset(Control.PRESET_TOP_LEFT); return c
static func up(c: Control) -> bool: return is_instance_valid(c) and c.visible and c.modulate.a > 0.01
func _process(_dt: float) -> void: lay()
func lay() -> void:
	said = said.filter(func(c: Variant) -> bool: return is_instance_valid(c) and not c.is_queued_for_deletion()); var heard := said.filter(up)
	# one thing to read besides the button, two on a big picture. What is said to you counts more than news, and news more than what you overhear
	var room := 2 if size.y > 420.0 else 1; var me: Player = who.call(); var mine: Control = null
	for c: Control in heard: if G.friends.talker == me and G.friends.who and c.get_meta("who", null) == G.friends.who: mine = c
	var rows: Array = []; var order: Array = [card, ban, toast] + heard.filter(func(q: Control) -> bool: return q != mine).slice(-1); if mine: order.push_front(mine)
	for c: Control in order:
		if not up(c): continue
		if rows.size() < room: rows.append(c)
		else: c.visible = false
	for c: Control in heard: if not c in rows: c.visible = false
	if up(ban): var box := ban.get_child(0) as BoxContainer; box.vertical = false; if ban.get_combined_minimum_size().x > size.x - 20.0: box.vertical = true
	# the lowest line leaves room for the snowballs on the right and the small print on the left
	var left := EDGE; var right := size.x - EDGE; var k := balls.scale.x if balls else 1.0; var tall := (112.0 if balls and G.naughty and G.naughty.showing(who.call()) else 64.0) * k
	if balls and balls.visible: right = size.x - (44.0 + 33.0 * who.call().max_ammo() - 8.0) * k
	if hint and hint.visible: left = hint.position.x + hint.size.x + 10.0
	var y := size.y - EDGE
	for c: Control in [ask] + rows:
		if not up(c): continue
		var s := c.get_combined_minimum_size(); c.size = s; var x := (size.x - s.x) * 0.5
		if y > size.y - tall: # down among them
			if s.x <= right - left: x = clampf(x, left, right - s.x)
			elif size.x - right > EDGE or left > EDGE: y = size.y - tall
		c.position = Vector2(clampf(x, 4.0, maxf(4.0, size.x - s.x - 4.0)), y - s.y).round(); y = c.position.y - GAP
