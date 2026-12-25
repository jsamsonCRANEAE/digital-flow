class_name Awake
extends Node
## How many pictures a second are worth drawing. As many as the screen shows or the player wants while somebody looks, and just a few while
## another window is in front and nothing goes on here. The two rows for it stand in Settings, below "Frame counter".

const RATES := [240, 120, 60, 30]          # "None" still ends somewhere
const BEHIND := 10                         # enough to come back at once
const NOBODY := 20.0; const LONG := 180.0  # seconds without a finger on any controller, while you play together behind another window
var idle := 0.0

func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS; apply()

static func most() -> int: return RATES[clampi(int(G.cfg.limit), 0, RATES.size() - 1)]
## The whole decision: `front` = our window has the keyboard, `waits` = title, pause menu, or nobody touches anything.
static func rate(limit: int, front: bool, waits: bool) -> int: return limit if front or not waits else mini(limit, BEHIND)
static func apply() -> void:
	if G.pace: G.pace.limit = most() if int(G.cfg.limit) > 0 else 0; G.pace.hz = G.pace.screen()
	Engine.max_fps = most()
	if G.main.headless: return
	var want := DisplayServer.VSYNC_ENABLED if G.cfg.vsync else DisplayServer.VSYNC_DISABLED
	if DisplayServer.window_get_vsync_mode() != want: DisplayServer.window_set_vsync_mode(want)

## A message pops up over the game and takes the keyboard away. Alone, you get a pause. With friends on controllers the game goes on:
## it is their game as well, and none of them clicked on anything.
static func goes_on() -> bool: return G.party.together() and G.players.any(func(p: Player) -> bool: return p.dev >= 0) and (G.main.headless or DisplayServer.window_get_mode() != DisplayServer.WINDOW_MODE_MINIMIZED)
static func _touched(d: int) -> bool:
	for b in JOY_BUTTON_SDL_MAX: if Input.is_joy_button_pressed(d, b): return true
	for a in JOY_AXIS_SDL_MAX: if absf(Input.get_joy_axis(d, a)) > 0.35: return true
	return false

func _process(dt: float) -> void:
	if Bench.on: return
	var m := G.main; var front: bool = m._focused
	if front: idle = 0.0
	elif m.state == "play" and not m.bot:
		idle += dt; for p in G.players: if p.dev >= 0 and _touched(p.dev): idle = 0.0; p.quiet = 0.0      # nobody has gone away
		if idle > LONG or not goes_on(): G.party.by = Player.KEYS; m.pause()
	var want := rate(most(), front, m.state != "play" and m.state != "sleep" or idle > NOBODY)
	if Engine.max_fps != want: Engine.max_fps = want

## The rows in Settings.
static func rows(v: Control, back: Callable) -> void:
	G.ui._row(v, "Match the screen (vsync)", G.ui._cycle("vsync", ["Off", "On"], apply)); G.ui._row(v, "Frame limit", G.ui._cycle("limit", ["None", "120", "60", "30"], apply))
	G.ui._row(v, "Which picture suits?", G.ui.button("Measure this PC", Bench.open.bind(back), false, 18))
