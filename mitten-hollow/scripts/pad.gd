class_name Pad
extends Node
## Game controllers, over Bluetooth or a cable: which one is talking, what its buttons are called, how it rumbles,
## and what happens when it falls asleep in the middle of a snowball fight.

enum { XBOX, SONY, NINTENDO }
## Buttons by where they sit: a is the bottom one, b the right, x the left, y the top.
const NAMES: Array[Dictionary] = [
	{"a": "A", "b": "B", "x": "X", "y": "Y", "l1": "LB", "r1": "RB", "l2": "LT", "r2": "RT", "start": "Menu", "back": "View"},
	{"a": "Cross", "b": "Circle", "x": "Square", "y": "Triangle", "l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2", "start": "Options", "back": "Create"},
	{"a": "B", "b": "A", "x": "Y", "y": "X", "l1": "L", "r1": "R", "l2": "ZL", "r2": "ZR", "start": "+", "back": "-"}]

var id := 0                    # the controller that spoke last; Windows may hand out another number after a reconnect
var brand := XBOX; var title := ""; var lost := false

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Input.joy_connection_changed.connect(changed)
	var on := Seek.all().filter(real); if not on.is_empty(): touched(on[0])
	refresh()

## What to call a button in a prompt.
func key(does: String) -> String: return Keys.name_of(Keys.map[does].p[0], G.player.brand if G.player and G.player.dev >= 0 else brand)
func brand_for(dev: int) -> int:
	var pick: int = G.cfg.get("buttons", 0); return pick - 1 if pick > 0 else brand_of(Input.get_joy_name(dev), int(Input.get_joy_info(dev).get("vendor_id", "0")))

static func brand_of(n: String, vendor: int) -> int:
	if vendor == 0x054C: return SONY
	if vendor == 0x057E: return NINTENDO
	if vendor == 0x045E: return XBOX
	n = n.to_lower()
	for w: String in ["playstation", "dualsense", "dualshock", "ps3", "ps4", "ps5", "sony"]: if w in n: return SONY
	for w: String in ["nintendo", "switch", "joy-con"]: if w in n: return NINTENDO
	return XBOX

func touched(dev: int) -> void:
	if dev != id or title == "": id = dev; refresh()

func refresh() -> void:
	var here := id in Seek.all(); title = Seek.called(id) if here else ""; brand = brand_for(id)
	for p in G.players: if p.dev >= 0: p.brand = brand_for(p.dev)
	# Godot ships no controller button for "accept" or "back" in menus. The bottom button accepts; on Nintendo pads the right one, printed A
	var yes := JOY_BUTTON_B if brand == NINTENDO else JOY_BUTTON_A; var no := JOY_BUTTON_A if brand == NINTENDO else JOY_BUTTON_B
	for q: Array in [["ui_accept", yes], ["ui_cancel", no]]:
		for e in InputMap.action_get_events(q[0]): if e is InputEventJoypadButton: InputMap.action_erase_event(q[0], e)
		var b := InputEventJoypadButton.new(); b.device = -1; b.button_index = q[1]; InputMap.action_add_event(q[0], b)

func hello() -> String: return "" if Seek.all().filter(real).is_empty() else "Controller ready: %s" % (title if title != "" else "unnamed")

## Some keyboards and headsets sign up as joysticks. They only count once somebody presses a button on them.
static func real(dev: int) -> bool: return Phones.has(dev) or dev in Input.get_connected_joypads() and (Input.is_joy_known(dev) or bool(Input.get_joy_info(dev).get("mapping_handled", false)))

func changed(dev: int, on: bool) -> void:
	Seek.log("is on" if on else "is off", dev); Seek.refresh.call_deferred()
	if G.party and G.party.changed(dev, on): return
	var m := G.main
	if on:
		if not real(dev) and not lost: return
		if m.using_pad and id != dev and not lost and G.party and not G.party._off.get(id, false) and G.party._spoke.has(id): # you are holding one already. This one is for somebody else, and stays theirs until they press something
			if m.state == "play": G.ui.toast("Another controller: %s.\nPress any button on it, and there are two of you." % Seek.called(dev), 5.0)
			G.ui.pad_note(); return
		id = dev; refresh(); m.using_pad = true
		if lost and G.ui._menu_name == "pause": G.ui.show_pause("Your controller is back.")
		elif m.state == "play": G.ui.toast(hello() if Seek.all().filter(real).size() < 2 else "Another controller: %s.\nPress any button on it, and there are two of you." % title, 3.0 if Seek.all().filter(real).size() < 2 else 5.0)
		lost = false; if G.ui._menu_name != "" and get_viewport().gui_get_focus_owner() == null: G.ui.focus_first()
	elif dev == id:
		var mine := m.using_pad; title = ""; m.using_pad = false
		if mine and m.state == "play": lost = true; m.pause(); G.ui.show_pause("Lost touch with your controller. Switch it back on,\nor carry on with the keyboard and mouse.")
	G.ui.pad_note()

## A short rumble: weak is the light, buzzy motor, strong the heavy one. Only for the hand that holds the controller.
func buzz(weak: float, strong: float, secs: float, p: Player = null) -> void:
	var k: float = [0.0, 0.55, 1.0][int(G.cfg.get("rumble", 1))]; if p == null: p = G.player
	if p and p.dev != Player.ANY: # everyone feels their own snowballs
		if p.dev >= 0 and k > 0.0 and G.main.state == "play": _shake(p.dev, weak * k, strong * k, secs)
	elif k > 0.0 and G.main.using_pad and G.main.state == "play": _shake(id, weak * k, strong * k, secs)
static func _shake(dev: int, weak: float, strong: float, secs: float) -> void:
	if Phones.has(dev): Phones.buzz(dev, secs)
	else: Input.start_joy_vibration(dev, clampf(weak, 0, 1), clampf(strong, 0, 1), secs)
## So you can feel the setting while choosing it.
func sample() -> void: var k: float = [0.0, 0.55, 1.0][int(G.cfg.rumble)]; if k > 0.0 and G.main.using_pad: _shake(id, 0.4 * k, 0.7 * k, 0.25)
## "This one is yours": felt in the hand that has just joined.
func tick(p: Player) -> void: var k: float = [0.0, 0.55, 1.0][int(G.cfg.rumble)]; if k > 0.0 and p.dev >= 0: _shake(p.dev, 0.6 * k, 0.4 * k, 0.18)
func hush() -> void:
	Input.stop_joy_vibration(id)
	for p in G.players: if p.dev >= 0: Input.stop_joy_vibration(p.dev)
