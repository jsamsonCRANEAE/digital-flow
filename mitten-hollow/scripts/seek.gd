class_name Seek
extends RefCounted
## "Mine doesn't work!" What the game knows about controllers, said out loud: how many it sees, whose is whose, and what to do about one that it does not see.
## Windows hands a game no more than four controllers of the Xbox kind, and things that only pretend to be one take up a place, too. A controller that
## gets no place there never reaches the game. Raw input is another way in, which does not go through that list; the engine only chooses it when it starts.
## Sometimes Windows says nothing at all that way (that is why the engine does not use it by itself), so the game counts, and goes back if it finds fewer.

const WAY := "SDL_JOYSTICK_RAWINPUT"; const AGAIN := "--again"
const COUNT := ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"]
static var fake: Variant = null      # a list of pretend controllers, for checks
static var by := -1; static var hail := -9.0; static var _from := Callable()

static func all() -> Array: return (fake if fake is Array else Array(Input.get_connected_joypads())) + (Phones.me.live.keys() if Phones.me else [])
static func called(d: int) -> String: return "Phone" if Phones.has(d) else Input.get_joy_name(d)
static func idle() -> Array: return all().filter(func(d: int) -> bool: return G.party.who(d) == null and not (G.players[0].dev == Player.ANY and d == G.pad.id and G.main.using_pad))
static func num(n: int) -> String: return COUNT[n] if n < COUNT.size() else str(n)
## One sentence about everything that is switched on.
static func line() -> String:
	var n := all().size(); var o := idle().size()
	if n == 0: return "The game does not see a controller yet."
	if o == 0: return "The game sees %s, and %s playing." % ["one controller" if n == 1 else num(n).to_lower() + " controllers", "it is" if n == 1 else ("both are" if n == 2 else "all of them are")]
	return "The game sees %s. %s not playing yet: press any button on %s." % ["one controller" if n == 1 else num(n).to_lower() + " controllers", "It is" if n == 1 else num(o) + (" is" if o == 1 else " are"), "it" if o == 1 else "them"]
## For the empty quarter: [the big words, how to come in, what the game sees].
static func invite() -> Array:
	if G.party._now - hail < 3.5: return ["Hello there!", "Now press any button on it.", ""]
	return ["Room for one more", "Press any button on a controller" + (",\nor Space on the keyboard." if G.party.who(Player.KEYS) == null else "."), line() + ("\nA phone works, too: Pause, Play together." if idle().is_empty() else "")]
## Somebody without a view pushes a stick: a hand, not a worn spring. Say hello.
static func moved(e: InputEventJoypadMotion) -> void: if e.axis <= JOY_AXIS_RIGHT_Y and absf(e.axis_value) > 0.9: hail = G.party._now

# ---------------------------------------------------------------- the page
class Lamp extends Control: # lights up while anything on that controller is pressed
	var dev := 0; var glow := 0.0
	func _init(d: int) -> void: dev = d; custom_minimum_size = Vector2(30, 30); size_flags_vertical = Control.SIZE_SHRINK_CENTER; mouse_filter = Control.MOUSE_FILTER_IGNORE; process_mode = Node.PROCESS_MODE_ALWAYS
	func busy() -> bool: return range(JOY_BUTTON_SDL_MAX).any(func(b: int) -> bool: return Input.is_joy_button_pressed(dev, b as JoyButton)) or range(6).any(func(a: int) -> bool: return absf(Input.get_joy_axis(dev, a as JoyAxis)) > 0.6)
	func _process(dt: float) -> void: var was := glow; glow = 1.0 if busy() else maxf(0.0, glow - dt * 1.6); if was != glow: queue_redraw()
	func _draw() -> void: UI.disc(self, Vector2(15, 15), 5, 3.0, UI.INK); UI.disc(self, Vector2(15, 15), 4, 3.0, Color("d8c7ae").lerp(Color("ffc23a"), glow))

static func open(back: Callable, dev := -1) -> void:
	_from = back; by = dev if dev >= 0 else (G.pad.id if G.main.using_pad else -1); var ui := G.ui; var v := ui._open("seek", Control.PRESET_CENTER, Vector2.ZERO, 660); v.add_theme_constant_override("separation", 8)
	var say := func(s: String, sz: int, c: Color, w := 500) -> void: var l := ui.label(s, sz, c, w); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 640; v.add_child(l)
	say.call("Is a controller missing?", 30, UI.ROSE, 700); say.call("Press something on each of them. Its lamp lights up.", 18, UI.INK, 600)
	for d: int in all():
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 12); h.add_child(Lamp.new(d)); var p := G.party.who(d); var n := called(d); var l := ui.label(n if n != "" else "Controller %d" % (d + 1), 18, UI.INK, 600); l.clip_text = true; l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(l)
		h.add_child(ui.label("plays as %s" % p.kname if p and G.party.together() else ("is yours" if not d in idle() else "not playing yet"), 17, p.paint().darkened(0.3) if p and G.party.together() else UI.MUTE.darkened(0.2), 600)); v.add_child(h)
	if all().is_empty(): say.call("The game does not see a controller at the moment.", 18, UI.PINE, 600)
	say.call("No lamp for yours? Then Windows has not told the game about it.\n·  Switch it off and on again, close to the PC, or use a cable.\n·  Look at Windows' own list (the button below). It has to be there first.\n·  Close Steam and other programs for controllers. They can take up a place.", 17, UI.INK)
	var b := ui.button("Back", back, true); var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 10); row.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_child(row); row.add_child(ui.button("Use a phone instead", Phones.open.bind(open.bind(back, dev)), false, 18))
	if OS.has_feature("windows"): row.add_child(ui.button("Windows' own list", func() -> void: OS.create_process("control.exe", ["joy.cpl"]), false, 18)); row.add_child(ui.button("Bluetooth settings", func() -> void: OS.shell_open("ms-settings:bluetooth"), false, 18))
	if OS.has_feature("windows") or fake is Array:
		var raw: bool = G.cfg.get("raw", false); say.call("It is on Windows' list, but has no lamp here? Windows shows most games four controllers at the most. The game can look for them in another way. It closes and starts again, and your day is saved. If it finds fewer that way, it goes back by itself." if not raw else "The game is looking in the other way now. If your controllers feel wrong, go back to the usual one. The game starts again for that, too.", 17, UI.INK)
		v.add_child(ui.button("Look in another way" if not raw else "Look in the usual way", G.party.pages.ask.bind("%s would like to look for controllers in another way.\nThe game starts again, and your day is saved.", again.bind(not raw)), false, 19))
	v.add_child(b); ui._back = back; ui._focus(b)
static func refresh() -> void: if G.ui and G.ui._menu_name == "seek": open(_from, by)
## Whoever tries out their buttons must not press the ones on the page.
static func hush(e: InputEvent) -> bool: return G.ui._menu_name == "seek" and (e is InputEventJoypadButton or e is InputEventJoypadMotion) and e.device != by

# ---------------------------------------------------------------- the other way
static func again(raw: bool) -> void:
	G.cfg.raw = raw; G.cfg.raw_by = version(); G.cfg.raw_had = all().size() if raw else 0; G.main.save_game(); if _start(raw): G.main.get_tree().quit()
	else: G.cfg.raw = not raw; G.cfg.raw_had = 0; G.main.save_game(); open(_from, by); G.ui.toast("That did not work. Everything is as it was.", 4.0, true)
static func version() -> String: return str(ProjectSettings.get_setting("application/config/version", ""))
## The setting is on, but the engine has already started in the usual way: once more, then. A new version tries the usual way first: with some
## controllers Windows lists them the other way and then says nothing about their buttons, and nobody would think of a setting they once tried.
static func boot() -> bool:
	if G.cfg.get("raw", false) and G.cfg.get("raw_by", "") != version(): G.cfg.raw = false; G.cfg.raw_had = 0; return false
	if not G.cfg.get("raw", false) or not OS.has_feature("windows") or OS.get_environment(WAY) == "1" or Array(OS.get_cmdline_user_args()).any(func(a: String) -> bool: return a.begins_with("--")) or DisplayServer.get_name() == "headless": return false
	return _start(true)
static func _start(raw: bool) -> bool: OS.set_environment(WAY, "1" if raw else "0"); return OS.create_process(OS.get_executable_path(), Array(OS.get_cmdline_args()) + ["--", AGAIN]) > 0
const TRY := 12.0; static var _t := 0.0
## The first time the other way: does it find at least as many as the usual one?
static func watch() -> void:
	var had: int = G.cfg.get("raw_had", 0); if had == 0 or G.main.bot: return
	if had < 0: if G.main.state == "play" and G.ui.quiet(): G.cfg.raw_had = 0; G.main.save_cfg(); G.ui.toast("The other way found fewer controllers, so the game went back to the usual one.", 7.0)
	if had < 0 or OS.get_environment(WAY) != "1": return
	if _t == 0.0: _t = Time.get_ticks_msec() / 1000.0      # by the clock on the wall
	if all().size() >= had: G.cfg.raw_had = 0; G.main.save_cfg(); return
	if Time.get_ticks_msec() / 1000.0 - _t > TRY: G.cfg.raw = false; G.cfg.raw_had = -1; G.main.save_game(); if _start(false): G.main.get_tree().quit()
## Another window is in front of the game, and somebody presses a button. Say so, instead of doing nothing.
static var _note: PanelContainer; static var _note_t := 0.0
static func behind(e: InputEvent) -> void:
	if not (e is InputEventJoypadButton and e.pressed): return
	if not is_instance_valid(_note): _note = G.ui.panel(Color(UI.INK, 0.92), 14, 14); _note.mouse_filter = Control.MOUSE_FILTER_IGNORE; _note.add_child(G.ui.label("Another window is in front of the game.\nClick on the game, and the controllers work again.", 22, Color.WHITE, 600)); G.ui.root.add_child(_note)
	_note.visible = true; _note.reset_size(); _note.position = Vector2((G.ui.root.size.x - _note.size.x) / 2, 40); _note_t = Time.get_ticks_msec() / 1000.0 + 4.0
static func tick() -> void: if is_instance_valid(_note) and _note.visible and (G.main._focused or Time.get_ticks_msec() / 1000.0 > _note_t): _note.visible = false
## A line for the log file, so that somebody else can see what happened. Nothing in it says who you are.
static func log(what: String, d: int) -> void: if not G.main.bot: print("controller %d %s: %s, %s%s; seats %s" % [d, what, called(d), "phone" if Phones.has(d) else Input.get_joy_guid(d), ", raw input" if OS.get_environment(WAY) == "1" else "", str(G.players.map(func(p: Player) -> int: return p.dev))])
