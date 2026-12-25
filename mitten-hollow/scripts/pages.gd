class_name Pages
extends Node
## Whose page is this? Together, a menu belongs to whoever opened it: only their buttons work it, and it closes when they leave.
## What would decide something for everybody (bed, a snowball fight) is asked first. And here a view that nobody holds any more is closed.

const READ := 0.9                # an answer counts after this long: somebody may still be in the middle of a hop
const WAIT := 7.0                # nobody minds: off we go
const AWAY := 20.0               # whoever has not touched anything for this long does not keep the others waiting
const STILL := 180.0             # and after this long the pause menu mentions them
var whose: Player                # who opened the page
var _q := {}                     # what everybody is being asked: line, go, by, yes, t
var _sure: Player; var _sure_back := Callable()      # whose view is about to be closed, and where that page goes back to
var _tag: PanelContainer; var _tag_l: Label; var _nudge := 0.0; var _said := ""

func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS

## The page that opens now is p's, and so are the buttons.
func open(p: Player) -> void:
	whose = p; if p == null or not G.party.together(): return
	G.main.using_pad = p.dev >= 0; if p.dev >= 0: G.pad.touched(p.dev)
func owner_() -> Player: return Desk.now.who if Desk.now else whose if is_instance_valid(whose) and whose in G.players else G.players[0]
func _hand(e: InputEvent) -> Player: return G.party.who(e.device if e is InputEventJoypadButton or e is InputEventJoypadMotion else Player.KEYS)

## Somebody else's button does nothing to a page. Only the pause menu may be closed by anybody, with their own pause button,
## and any page whose owner has wandered off. With nobody at the keyboard, keys and mouse work for everyone: nobody hops with those by accident.
func foreign(e: InputEvent) -> bool:
	if G.main.state != "pause" or not G.party.together() or G.ui._menu_name in ["", "together", "ask"]: return false
	var pad := e is InputEventJoypadButton or e is InputEventJoypadMotion; var p := _hand(e); var o := owner_()
	if p == o or p == null and not pad: return false
	if e is InputEventKey and (e.keycode in [KEY_F3, KEY_F11] or e.keycode == KEY_ENTER and e.alt_pressed): return false
	if p == null or not e.is_pressed() or e.is_echo() or e is InputEventJoypadMotion: return true
	if e.is_action_pressed("menu"):
		if G.ui._menu_name == "pause": return false
		if o.quiet > AWAY: G.main.resume(); return true
	if _sure == p and G.ui._menu_name == "close": list(_sure_back, "%s is still here!" % p.kname); return true
	_nudge = 1.0; return true

## p goes in. Their page closes, and nobody waits for their answer.
func gone(p: Player, his: bool) -> void:
	if his and G.main.state == "pause" and G.ui._menu_name != "together": G.main.resume()
	Desk.forget(p); if whose == p: whose = null
	if _sure == p: _sure = null; if G.ui._menu_name == "close": list(_sure_back)
	if Shelf.who == p:
		Shelf.who = owner_(); if G.ui._menu_name == "things": Shelf.things(G.ui._back)
	if not _q.is_empty(): _q.yes.erase(p); if G.ui._menu_name == "ask": _show()

func _process(dt: float) -> void:
	if G.main.state == "play": whose = null; _sure = null
	if not _q.is_empty(): _asking(dt)
	_sign(dt)

## A small tag in the corner says whose page it is, and hops when somebody else tries to work it.
func _sign(dt: float) -> void:
	var on: bool = G.main.state == "pause" and G.party.together() and G.ui._menu_name not in ["", "together", "ask"]
	if _tag == null:
		if not on: return
		_tag = PanelContainer.new(); _tag.mouse_filter = Control.MOUSE_FILTER_IGNORE; _tag_l = G.ui.label("", 18, Color.WHITE, 600); _tag.add_child(_tag_l); G.ui.root.add_child(_tag); _tag.position = Vector2(14, 12)
	_tag.visible = on; if not on: _said = ""; return
	var o := owner_(); var t := "%s's page" % o.kname; if G.ui._menu_name != "pause" and o.quiet > AWAY: t += "\nAnybody's pause\nbutton closes it"
	if t + o.kname != _said: _said = t + o.kname; _tag_l.text = t; var c := o.paint(); _tag.add_theme_stylebox_override("panel", UI.sb(c, 12, 6, 3)); _tag_l.add_theme_color_override("font_color", UI.INK if c.get_luminance() > 0.5 else Color.WHITE); _tag.reset_size()
	_nudge = maxf(0.0, _nudge - dt * 2.5); _tag.position.y = 12.0 + roundf(absf(sin(_nudge * PI * 2.0)) * 3.0) * UI.U

# ---------------------------------------------------------------- "shall we?"
## Bed and the bell are about everybody. Whoever minds says so; if nobody does, off we go. `line` starts with a %s, for the name of whoever asks.
func ask(line: String, go: Callable) -> void:
	if Desk.now: G.main.for_all(ask.bind(line, go)); return
	if not G.party.together() or G.main.state != "pause" or G.main.bot: go.call(); return
	var p := owner_(); _q = {"line": line % p.kname, "go": go, "by": p, "yes": {p: true}, "t": 0.0}; _show()
func _missing() -> Array: return G.players.filter(func(p: Player) -> bool: return p.dev != Player.LOST and not _q.yes.has(p))
func _asking(dt: float) -> void:
	if G.main.state != "pause" or G.ui._menu_name != "ask": _q = {}; return
	_q.t += dt; if _q.t < WAIT and (_q.t < READ + 0.4 or not _missing().is_empty()): return
	var go: Callable = _q.go; _q = {}; go.call()
func _no(p: Player) -> void:
	var t: String = "Another time, then." if p == _q.by else "%s says: not just yet." % p.kname; _q = {}; G.main.resume(); G.home(); G.ui.toast(t, 3.0)
func _show() -> void:
	var ui := G.ui; var v := ui._open("ask", Control.PRESET_CENTER, Vector2.ZERO, 560); ui._back = Callable()
	for q: Array in [[_q.line, 25, UI.ROSE, 700], ["Shall we? If nobody minds, off we go in a moment.", 18, UI.INK, 500]]: var l := ui.label(q[0], q[1], q[2], q[3]); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 560; v.add_child(l)
	for p in G.players: if p != _q.by: var h := _line(p); h.add_child(ui.label("Yes!" if _q.yes.has(p) else "%s  yes       %s  not yet" % _keys(p), 19, UI.PINE if _q.yes.has(p) else UI.INK, 600)); v.add_child(h)
## The two buttons that every menu has, as p's own controller calls them.
static func _keys(p: Player) -> Array:
	if p.dev == Player.KEYS: return ["Enter", "Esc"]
	var k: Dictionary = Pad.NAMES[p.brand]; return [k.b, k.a] if p.brand == Pad.NINTENDO else [k.a, k.b]
func _line(p: Player) -> HBoxContainer: # a name in the colour of its coat
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 14); var c := p.paint(); var t := PanelContainer.new(); t.add_theme_stylebox_override("panel", UI.sb(c, 12, 4, 3)); t.custom_minimum_size.x = 104; t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var l := G.ui.label(p.kname, 18, UI.INK if c.get_luminance() > 0.5 else Color.WHITE, 600); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; t.add_child(l); h.add_child(t); return h

## Every hand answers for itself.
func input(e: InputEvent) -> bool:
	if _q.is_empty() or G.ui._menu_name != "ask" or e is InputEventKey and e.keycode in [KEY_F3, KEY_F11]: return false
	var p := _hand(e); if p == null or _q.t < READ or not e.is_pressed() or e.is_echo(): return true
	var say := 0
	if e is InputEventJoypadButton: var yes := JOY_BUTTON_B if p.brand == Pad.NINTENDO else JOY_BUTTON_A; var no := JOY_BUTTON_A if p.brand == Pad.NINTENDO else JOY_BUTTON_B; say = 1 if e.button_index == yes else (-1 if e.button_index == no else 0)
	elif e is InputEventKey: var c: int = e.physical_keycode if e.physical_keycode != 0 else e.keycode; say = 1 if c in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_E] else (-1 if c in [KEY_ESCAPE, KEY_BACKSPACE] else 0)
	if say < 0: _no(p)
	elif say > 0 and not _q.yes.has(p): _q.yes[p] = true; G.sfx.ui("pickup", -6.0); G.pad.tick(p); _show()
	return true

# ---------------------------------------------------------------- a view that nobody holds any more
## Said in the pause menu when somebody seems to have gone home without switching off.
func hint() -> String:
	if G.party.together(): for p in G.players: if p != owner_() and p.quiet > STILL: return "%s has not moved for a while." % p.kname
	return ""
func list(back: Callable, note := "") -> void:
	_sure = null; var ui := G.ui; var v := ui._open("who", Control.PRESET_CENTER, Vector2.ZERO, 620); v.add_child(ui.label("Who is playing", 30, UI.ROSE, 700)); v.add_child(ui.label(note if note != "" else "Gone home, and the controller is still on? Close their view.", 17, UI.PINE if note != "" else UI.MUTE.darkened(0.2), 500))
	for p in G.players:
		var h := _line(p); var min_ := int(p.quiet / 60.0); var l := ui.label(p.title + ("" if min_ < 1 else ", still for %d minute%s" % [min_, "" if min_ == 1 else "s"]), 17, UI.INK, 500); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; l.clip_text = true; h.add_child(l); v.add_child(h)
		if p == owner_(): h.add_child(ui.label("that is you", 17, UI.MUTE.darkened(0.2), 500))
		else: h.add_child(ui.button("Close %s's view" % p.kname, sure.bind(p, back), false, 17))
	var b := ui.button("Back", back, true); v.add_child(b); ui._back = back; ui._focus(b)
## Never by accident: a second page, where the first button is the careful one, and any button of theirs says that they are still here.
func sure(p: Player, back: Callable) -> void:
	if not is_instance_valid(p) or not p in G.players: list(back); return
	_sure = p; _sure_back = back; var ui := G.ui; var v := ui._open("close", Control.PRESET_CENTER, Vector2.ZERO, 520); var n := p.kname
	for q: Array in [["Close %s's view?" % n, 28, UI.ROSE, 700], ["%s goes in for a mug of something. Any button on\ntheir controller brings them back, in the same clothes." % n if p.dev != Player.KEYS else "%s goes in for a mug of something. The keyboard\nbrings them back, in the same clothes." % n, 18, UI.INK, 500]]: var l := ui.label(q[0], q[1], q[2], q[3]); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	var b := ui.button("No, leave it open", list.bind(back), true); v.add_child(b); v.add_child(ui.button("Yes, close it", _close.bind(p, back))); ui._back = list.bind(back); ui._focus(b)
func _close(p: Player, back: Callable) -> void:
	_sure = null; var n := ""; if is_instance_valid(p) and p in G.players: n = p.kname; G.party.leave(p)
	if G.party.together(): list(back, "%s went in. See you soon!" % n if n != "" else "")
	elif G.main.state == "pause": back.call()
