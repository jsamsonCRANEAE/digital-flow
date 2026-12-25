class_name Touch
extends RefCounted
## Is that a hand, or a worn stick? One person, or two? What the controllers tell about whoever holds them.

const SAME := 0.04               # one controller that Windows shows twice says everything twice within this time; two people hardly ever do
var now := 0.0; var _slack := SAME
var since := {}                  # when each controller was first heard of, or last switched on
var live := {}                   # those that somebody certainly holds: a button, or a stick pushed all the way. A worn stick does neither
var _said := {}                  # the last buttons of each: [button, down, when, how exact the clock was]
var _pull := {}                  # triggers that are pulled right now, "device/axis"
var _apart := {}                 # pairs that have done different things: two people

func tick(dt: float) -> void: now += dt; _slack = maxf(SAME, dt * 1.5)
func woke(d: int) -> void: gone(d); since[d] = now
func gone(d: int) -> void:
	since.erase(d); live.erase(d); _said.erase(d); for k: String in _pull.keys(): if k.begins_with("%d/" % d): _pull.erase(k)
	for k: Vector2i in _apart.keys(): if d in [k.x, k.y]: _apart.erase(k)

func hear(e: InputEvent) -> void:
	var d := e.device; if not since.has(d): since[d] = now
	if e is InputEventJoypadButton:
		live[d] = true; if not _said.has(d): _said[d] = []
		_said[d].append([e.button_index, e.pressed, now, _slack]); if _said[d].size() > 16: _said[d].pop_front()
	elif e is InputEventJoypadMotion and absf(e.axis_value) > 0.8: live[d] = true
	if e is InputEventJoypadMotion and e.axis in [JOY_AXIS_TRIGGER_LEFT, JOY_AXIS_TRIGGER_RIGHT]: _finger(d, e.axis, e.axis_value)
## A trigger is a button that takes its time. It has to be let go before it counts again; one that is stuck half way never does.
func _finger(d: int, a: int, v: float) -> void:
	var k := "%d/%d" % [d, a]; var was: Variant = _pull.get(k); if v < 0.3: _pull[k] = false
	elif v > 0.7: _pull[k] = true
	if _pull.get(k) == was or was == null and v < 0.3: return
	if not _said.has(d): _said[d] = []
	_said[d].append([100 + a, _pull[k], now, _slack]); if _said[d].size() > 16: _said[d].pop_front()
## Has this very event pulled a trigger all the way?
func pulled(e: InputEvent) -> bool: return e is InputEventJoypadMotion and e.axis in [JOY_AXIS_TRIGGER_LEFT, JOY_AXIS_TRIGGER_RIGHT] and e.axis_value > 0.7 and _said.has(e.device) and not _said[e.device].is_empty() and _said[e.device][-1][0] == 100 + e.axis and _said[e.device][-1][1] and _said[e.device][-1][2] == now and not _used(e)
var _last := []
func _used(e: InputEvent) -> bool:
	var x: Array = _said[e.device][-1]; if is_same(x, _last): return true
	_last = x; return false
## Did somebody mean this?
func meant(e: InputEvent) -> bool: return e is InputEventJoypadButton or e is InputEventJoypadMotion and absf(e.axis_value) > 0.5 and live.has(e.device)
## Is somebody using this controller right now?
func held(d: int) -> bool:
	return live.has(d) and (range(JOY_BUTTON_SDL_MAX).any(func(b: int) -> bool: return Input.is_joy_button_pressed(d, b as JoyButton)) or range(4).any(func(a: int) -> bool: return absf(Input.get_joy_axis(d, a as JoyAxis)) > 0.5))

func _with(x: Array, o: int) -> bool: return _said.get(o, []).any(func(y: Array) -> bool: return y[0] == x[0] and y[1] == x[1] and absf(y[2] - x[2]) <= maxf(x[3], y[3]))
## Does `d` only repeat what `o` does? Then it is the same controller, seen twice. The first thing one of them does without the other settles it: two people.
func echo(d: int, o: int) -> bool:
	var k := Vector2i(mini(d, o), maxi(d, o)); if _apart.has(k) or not _said.has(d) or not _said.has(o): return false
	var from: float = maxf(since.get(d, 0.0), since.get(o, 0.0)) - _slack
	for q: Array in [[d, o], [o, d]]:
		for x: Array in _said[q[0]]: if x[2] >= from and now - x[2] > x[3] and not _with(x, q[1]): _apart[k] = true; return false
	return _said[d].any(func(x: Array) -> bool: return x[2] >= from and _with(x, o))

# ---------------------------------------------------------------- whose controller is it
## What a controller says about itself (SDL's GUID): four letters for the way it is connected, four of checksum, then its maker and its model.
static func maker(g: String) -> String: return g.substr(8, 4) if g.length() == 32 and g.substr(8, 4) != "0000" and g.substr(12, 4) == "0000" and g.substr(20, 4) == "0000" else ""
static func model(g: String) -> String: return maker(g) + g.substr(16, 4) if maker(g) != "" else ""
## Its name for us: maker and model. Cable or Bluetooth makes no difference then, but two of a kind have the same name; nothing here can tell those apart.
static func called(g: String) -> String: return model(g) if model(g) != "" else g
## Could this be the same controller, now on a cable? Then it says something else about itself, but its maker is still the same.
static func kin(a: String, b: String) -> bool: return maker(a) == "" or maker(b) == "" or maker(a) == maker(b)
