class_name Keys
extends RefCounted
## Which button does what, and what that button is called. One mapping for the keyboard and mouse ("k"), one for every controller ("p").
## Everything the game says about a button comes from here, so that a prompt can never name a key that does something else.
##
##   Keys.of("interact")        "E", "X", "Square": for whoever is acting now, or for `Keys.of("interact", p)`
##   Keys.mid("throw")          the same in the middle of a sentence: "left click", "RT"
##   Keys.walk(), Keys.look()   "W A S D" or "the left stick"; "the mouse" or "the right stick"
##   Keys.all("pack", "k")      "Right click or R", for a table

## Every action: what the page calls it, up to two keys, up to two controller buttons. A key is kept by its place on the board ("k69"), a mouse
## button as "m1", a controller button as "b0", half of a stick or a trigger as "a5+".
const LIST := [
	["up", "Walk forward", [KEY_W, KEY_UP], ["a1-"]], ["down", "Walk back", [KEY_S, KEY_DOWN], ["a1+"]], ["left", "Walk left", [KEY_A, KEY_LEFT], ["a0-"]], ["right", "Walk right", [KEY_D, KEY_RIGHT], ["a0+"]],
	["look_up", "Look up", [KEY_I], ["a3-"]], ["look_down", "Look down", [KEY_K], ["a3+"]], ["look_left", "Look left", [KEY_J], ["a2-"]], ["look_right", "Look right", [KEY_L], ["a2+"]],
	["throw", "Throw (hold to wind up)", ["m1", KEY_SEMICOLON], ["a5+"]], ["pack", "Pack snow, or catch", ["m2", KEY_R], ["a4+"]], ["run", "Run (hold)", [KEY_SHIFT], ["b9"]], ["dash", "Run until you stop", [], ["b7"]],
	["jump", "Hop, stand up", [KEY_SPACE], ["b0"]], ["crouch", "Duck (hold)", [KEY_CTRL, KEY_C], ["b1"]], ["interact", "Talk, use, sit, pet", [KEY_E], ["b2"]], ["roll", "Roll a snowball", [KEY_F], ["b3"]],
	["wall", "Build a snow wall", [KEY_Q], ["b10"]], ["angel", "Snow angel", [KEY_X], ["b12"]], ["list", "Show or hide the list", [KEY_TAB], ["b11", "b4"]], ["photo", "Camera (hold: hide it all)", [KEY_H], ["b14"]], ["menu", "Pause, and back", [KEY_ESCAPE], ["b6"]]]
const SPARE := {"k": ["look_up", "look_down", "look_left", "look_right", "dash"], "p": ["dash"]}      # these may be without a button: the mouse looks, too
const TAKEN := {"k": ["k4194305", "k4194334", "k4194342"], "p": ["b6", "b5"]}      # Esc, F3, F11; Menu and the one with the logo. They always do the same
## The menus need these, whatever you change. So none of them can be the pause button as well.
const MENUS := {"k": ["k32", "k4194309", "k4194310", "k4194319", "k4194320", "k4194321", "k4194322", "m1"], "p": ["b0", "b1", "b11", "b12", "b13", "b14", "a0-", "a0+", "a1-", "a1+"]}

static var map := {}             # action -> {"k": [first, second], "p": [first, second]}, "" where there is none
static var layout := {}          # for checks: another keyboard, place -> letter
static var _caps := {}; static var _caps_t := 0

# ---------------------------------------------------------------- the mapping
static func names() -> Array: return LIST.map(func(q: Array) -> String: return q[0])
static func called(a: String) -> String:
	for q: Array in LIST: if q[0] == a: return q[1]
	return a
static func first(a: String, kind: String) -> Array: # as the game comes
	for q: Array in LIST:
		if q[0] != a: continue
		var o: Array = (q[2] if kind == "k" else q[3]).map(func(x: Variant) -> String: return x if x is String else "k%d" % x); while o.size() < 2: o.append("")
		return o
	return ["", ""]
static func event(s: String) -> InputEvent:
	if s.length() < 2: return null
	var n := s.substr(1).trim_suffix("+").trim_suffix("-"); if not n.is_valid_int(): return null
	var i := n.to_int(); if i < 0: return null
	match s[0]:
		"k": if i > 0: var e := InputEventKey.new(); e.device = -1; e.physical_keycode = i as Key; return e
		"m": if i in [1, 2, 3, 8, 9]: var e := InputEventMouseButton.new(); e.device = -1; e.button_index = i as MouseButton; return e
		"b": if i < JOY_BUTTON_SDL_MAX: var e := InputEventJoypadButton.new(); e.device = -1; e.button_index = i as JoyButton; return e      # device -1 = any: a Bluetooth controller can come back under another number
		"a": if i < JOY_AXIS_SDL_MAX and s[-1] in "+-": var e := InputEventJoypadMotion.new(); e.device = -1; e.axis = i as JoyAxis; e.axis_value = 1.0 if s[-1] == "+" else -1.0; return e
	return null
static func token(e: InputEvent) -> String:
	if e is InputEventKey: return "k%d" % (e.physical_keycode if e.physical_keycode != 0 else e.keycode)
	if e is InputEventMouseButton: return "m%d" % e.button_index
	if e is InputEventJoypadButton: return "b%d" % e.button_index
	if e is InputEventJoypadMotion: return "a%d%s" % [e.axis, "+" if e.axis_value > 0.0 else "-"]
	return ""
static func fits(s: String, kind: String) -> bool: return s != "" and s[0] in ("km" if kind == "k" else "ba") and event(s) != null

## Read the settings, trust none of it, and give the actions their buttons. A mapping that does not add up is dropped as a whole.
static func apply() -> void:
	map = {}; var mine: Dictionary = G.cfg.keys if G.cfg.get("keys") is Dictionary else {}
	for a: String in names(): map[a] = {"k": first(a, "k"), "p": first(a, "p")}
	for kind: String in ["k", "p"]:
		for a: String in names():
			var row: Variant = mine.get(a); var got: Variant = row.get(kind) if row is Dictionary else null; if not (got is Array and got.size() == 2 and got[0] is String and got[1] is String): continue
			if got.all(func(s: String) -> bool: return s == "" or fits(s, kind)): map[a][kind] = got.duplicate()
		if not sound(kind): for a: String in names(): map[a][kind] = first(a, kind)
	for a: String in names():
		if not InputMap.has_action(a): InputMap.add_action(a, 0.25)
		InputMap.action_erase_events(a); for kind: String in ["k", "p"]: for s: String in map[a][kind]: if s != "": InputMap.action_add_event(a, event(s))
	if G.party: G.party.claim()
## No button twice, nothing left without one, and the way out where it always is.
static func sound(kind: String) -> bool:
	var seen := {}; if map.menu[kind][0] != first("menu", kind)[0]: return false
	for a: String in names():
		var row: Array = map[a][kind]; if row == ["", ""] and not a in SPARE[kind]: return false
		for i in 2:
			var s: String = row[i]; if s == "": continue
			if seen.has(s) or s in TAKEN[kind] and not (a == "menu" and i == 0) or a == "menu" and s in MENUS[kind]: return false
			seen[s] = 1
	return true
static func user_of(s: String, kind: String) -> Array: # [action, place], or nothing
	for a: String in names(): var i: int = map[a][kind].find(s); if i >= 0 and s != "": return [a, i]
	return []
## Why this button cannot go there: "" if it can. `swap` tells whether somebody else has to take the old one for it.
static func hitch(a: String, i: int, s: String, kind: String) -> String:
	if a == "menu" and i == 0: return "This one always stays, so that nobody gets lost."
	if s in TAKEN[kind]: return "%s always does the same. Try another." % name_of(s)
	if a == "menu" and s in MENUS[kind]: return "The menus need %s. Try another." % mid_of(s)
	var u := user_of(s, kind); if u.is_empty() or u[0] == a: return ""
	var old: String = map[a][kind][i]; var other: String = map[u[0]][kind][1 - u[1]]
	if old == "" and other == "" and not u[0] in SPARE[kind]: return "%s is all there is for \"%s\". Change that one first." % [name_of(s), called(u[0])]
	if u[0] == "menu" and old in MENUS[kind]: return "The menus need %s, so these two cannot swap." % mid_of(old)
	return ""
## Put a button in its place. If it had another job, the two swap.
static func put(a: String, i: int, s: String, kind: String) -> void:
	if hitch(a, i, s, kind) != "": return
	var u := user_of(s, kind); var old: String = map[a][kind][i]; if u == [a, i]: return
	if not u.is_empty(): map[u[0]][kind][u[1]] = old
	map[a][kind][i] = s
	for x: String in names(): if map[x][kind][0] == "": map[x][kind] = [map[x][kind][1], ""]
	_keep()
static func take_off(a: String, kind: String) -> void: map[a][kind][1] = ""; _keep()
static func reset(kind: String) -> void:
	for a: String in names(): map[a][kind] = first(a, kind)
	_keep()
## Only what you changed goes into the settings.
static func _keep() -> void:
	var o := {}
	for a: String in names():
		var row := {}; for kind: String in ["k", "p"]: if map[a][kind] != first(a, kind): row[kind] = map[a][kind].duplicate()
		if not row.is_empty(): o[a] = row
	G.cfg.keys = o; apply(); G.main.save_cfg()

# ---------------------------------------------------------------- what they are called
## Keyboard or controller in this hand?
static func hand(p: Player = null) -> String:
	if p == null: p = G.player
	return "p" if p.dev >= 0 or p.dev == Player.LOST or p.dev == Player.ANY and G.main.using_pad else "k"
static func _brand(p: Player) -> int: return p.brand if p and p.dev >= 0 else G.pad.brand
static func of(a: String, p: Player = null) -> String: return name_of(map[a][hand(p)][0], _brand(p if p else G.player)) if map.has(a) else ""
static func mid(a: String, p: Player = null) -> String: return _low(of(a, p))
static func all(a: String, kind: String) -> String: return " or ".join(map[a][kind].filter(func(s: String) -> bool: return s != "").map(func(s: String) -> String: return name_of(s, G.pad.brand)))
static func walk(p: Player = null) -> String: return _four(["up", "left", "down", "right"], hand(p), p)
static func look(p: Player = null) -> String: return "the mouse" if hand(p) == "k" else _four(["look_up", "look_left", "look_down", "look_right"], "p", p)
## For a table: "W A S D", "Left stick"; and a whole row of it.
static func said(what: String, kind: String) -> String:
	var t := _four(["up", "left", "down", "right"] if what == "walk" else ["look_up", "look_left", "look_down", "look_right"], kind, G.player).trim_prefix("the "); return t.substr(0, 1).to_upper() + t.substr(1)
static func row(t: String, a: String) -> Array: return [t, all(a, "k"), all(a, "p")]
static func row2(t: String, a: String, b: String) -> Array: return [t, "%s / %s" % [all(a, "k"), all(b, "k")], "%s / %s" % [all(a, "p"), all(b, "p")]]
static func _four(a: Array, kind: String, p: Player) -> String:
	var s := a.map(func(x: String) -> String: return map[x][kind][0]); if s == ["a1-", "a0-", "a1+", "a0+"]: return "the left stick"
	if s == ["a3-", "a2-", "a3+", "a2+"]: return "the right stick"
	if s == ["b11", "b13", "b12", "b14"]: return "the D-pad"
	return (" " if kind == "k" else ", ").join(s.map(func(x: String) -> String: return name_of(x, _brand(p if p else G.player))))
static func mid_of(s: String) -> String: return _low(name_of(s))
static func _low(s: String) -> String: return s.substr(0, 1).to_lower() + s.substr(1) if s.begins_with("Left ") or s.begins_with("Right ") or s.begins_with("Middle ") or s.begins_with("Mouse ") else s

static func name_of(s: String, brand := -1) -> String:
	if s.length() < 2: return ""
	var i := s.substr(1).to_int(); var n: Dictionary = Pad.NAMES[brand if brand >= 0 else G.pad.brand]
	match s[0]:
		"k": return cap(i)
		"m": return {1: "Left click", 2: "Right click", 3: "Middle click", 8: "Mouse button 4", 9: "Mouse button 5"}.get(i, "Mouse button %d" % i)
		"b": return {0: n.a, 1: n.b, 2: n.x, 3: n.y, 4: n.back, 6: n.start, 7: "Left stick click", 8: "Right stick click", 9: n.l1, 10: n.r1, 11: "D-pad up", 12: "D-pad down", 13: "D-pad left", 14: "D-pad right", 15: "Share", 16: "Paddle 1", 17: "Paddle 2", 18: "Paddle 3", 19: "Paddle 4", 20: "Touchpad"}.get(i, "Button %d" % i)
		"a": return {"a4+": n.l2, "a5+": n.r2, "a0-": "Left stick left", "a0+": "Left stick right", "a1-": "Left stick up", "a1+": "Left stick down", "a2-": "Right stick left", "a2+": "Right stick right", "a3-": "Right stick up", "a3+": "Right stick down"}.get(s, s)
	return s
## What is printed on the key in this place, on the keyboard this player really has.
static func cap(place: int) -> String:
	var now := Time.get_ticks_msec(); if now - _caps_t > 1500: _caps = {}; _caps_t = now      # somebody may switch to another keyboard language while playing
	if _caps.has(place): return _caps[place]
	var k := place; if layout.has(place): k = layout[place]
	elif DisplayServer.get_name() != "headless": k = DisplayServer.keyboard_get_label_from_physical(place as Key); if k == 0: k = place
	var t: String = {KEY_ESCAPE: "Esc", KEY_CTRL: "Ctrl", KEY_SPACE: "Space", KEY_UP: "Up arrow", KEY_DOWN: "Down arrow", KEY_LEFT: "Arrow left", KEY_RIGHT: "Arrow right", KEY_KP_ENTER: "Num Enter"}.get(k, "")
	if t == "": t = String.chr(k).to_upper() if k > 32 and k < KEY_SPECIAL else OS.get_keycode_string(k as Key).replace("Kp ", "Num ").replace("PageUp", "Page Up").replace("PageDown", "Page Down")
	_caps[place] = t if t != "" else "Key %d" % place; return _caps[place]

## Keys know only all or nothing. Looking round with them starts slowly, so that a tap is a small step.
static func ease_in(p: Player, stick: Vector2, dt: float) -> Vector2:
	if stick == Vector2.ZERO: p.turning = 0.0; return stick
	if not (map.look_left[hand(p)][0] as String).begins_with("k") and not (map.look_left[hand(p)][0] as String).begins_with("b"): return stick
	p.turning = minf(1.0, p.turning + dt * 2.0); return stick * lerpf(0.3, 1.0, p.turning)
