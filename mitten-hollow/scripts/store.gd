class_name Store
extends Node
## Looks after the save file, so that nobody ever loses a day in the snow.
##
## Writing: into a new file, read back, and only then swapped with the old one. Beside it stay the save before (always at least a few seconds
## older, so that it is safely on the disk when the power goes) and one from the start of the day.
## Reading: plain values only (a save can never bring a script or an object), each one checked by itself. What a newer game added is kept and
## written back. A damaged file is put aside, never deleted, and the best other one is opened.
## Two copies of the game at once: each stamps what it writes. One that finds a stranger's stamp keeps its own day in a file beside it.
##
## hollow.cfg          the save, in the same form as ever (3.x can open it)
## hollow.before.cfg   the one before        hollow.morning.cfg   the start of the day        hollow.damaged-<when>.cfg   could not be read
## hollow.second-<copy>.cfg   from a second window        hollow.<copy>.new   being written right now

const EVERY := 60.0              # seconds between saves of their own accord
const SETTLE := 10.0             # how old the save has to be before it may take the place of the one before it
const BIG := 1 << 18             # nothing unknown that is longer than this is carried along
const FULL := "Your day could not be saved. Is the disk full? I'll keep trying."
const TWICE := "Mitten Hollow is open twice. The other window is keeping the diary."

var settle := SETTLE; var odd := 0           # how many values were not what they should be, the last time a save was opened
var _path := ""; var _me := ""; var _turn := 0; var _seen := ""; var _last := ""; var _at := -INF; var _dawn := -1; var _second := false; var _failed := false; var _touch := true
var _more := {}; var _rest := {}; var _was := {}      # what a newer game knows: values, whole sections, and choices we can't show
var _t := 0.0; var _clock := 0.0; var _say := ""; var _say_t := 0.0; var _no := false

func _init() -> void: _me = "%08x" % (randi() ^ hash([OS.get_process_id(), Time.get_unix_time_from_system()]) & 0xffffffff)

## The first line of the log: what we need to know when somebody writes to us, and nothing about who they are.
## (`printerr`, because that is on the disk at once; an ordinary line is lost when the game crashes.)
func hello() -> void:
	printerr("Mitten Hollow %s | %s | %s, %s | picture %s" % [_game(), RenderingServer.get_video_adapter_name(), RenderingServer.get_current_rendering_method(), RenderingServer.get_current_rendering_driver_name(), ["Light", "High", "Ultra", "Extreme"][clampi(int(G.cfg.quality), 0, 3)]])
static func _game() -> String: return str(ProjectSettings.get_setting("application/config/version", "?"))

func _process(dt: float) -> void:
	if G.ui == null or G.main.state == "boot": return
	var here: bool = _say != "" and G.main.state == "title" and G.ui._menu_name == "title"; if here != (_sign != null): _board(here)
	if _say != "": # it only counts as said while it can be seen
		if here: _say_t -= dt
		elif G.main.state == "play" and not G.main.photo:
			if G.ui.telling(_say): _say_t -= dt
			else: G.ui.toast(_say, _say_t + 0.5)      # it waits its turn, and is not asked twice
		if _say_t <= 0.0: _say = ""
	var now := Time.get_ticks_msec() / 1000.0; _t += maxf(dt, now - _clock); _clock = now; if _t < EVERY: return      # by the clock on the wall: on a slow PC the game's own time crawls
	_t = 0.0; if G.main.state in ["play", "pause"]: G.main.save_game()
## Back at this window: has another one been writing in the meantime?
func _notification(w: int) -> void:
	if w == NOTIFICATION_APPLICATION_FOCUS_IN and _path != "" and not _second and not G.main.bot and _stranger(): _last = ""; G.main.save_game()
func news() -> String: return _say
## The game's small messages do not show on the title, so the same dark panel stands there for them, in the free corner beside the buttons.
var _sign: PanelContainer
func _board(on: bool) -> void:
	if _sign: _sign.queue_free(); _sign = null
	if not on: return
	_sign = G.ui.panel(Color(UI.INK, 0.86), 20, 12); var l: Label = G.ui.label(_say, 21, Color.WHITE, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 520; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _sign.add_child(l); _sign.mouse_filter = Control.MOUSE_FILTER_IGNORE; G.ui.add_child(_sign)
	_sign.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT); _sign.grow_horizontal = Control.GROW_DIRECTION_BEGIN; _sign.grow_vertical = Control.GROW_DIRECTION_BEGIN; _sign.offset_right = -48; _sign.offset_bottom = -44; _sign.offset_left = -48; _sign.offset_top = -44
func _tell(t: String, sec := 14.0) -> void: _board(false); _say = t; _say_t = sec; printerr("save: ", t)

# ---------------------------------------------------------------- the files
func _side(what: String, path := _path) -> String: return path.get_basename() + "." + what
func _beside(tail: String) -> Array[String]:
	var o: Array[String] = []; var dir := _path.get_base_dir(); var b := _path.get_file().get_basename() + "."
	for f in DirAccess.get_files_at(dir): if f.begins_with(b) and f.contains(tail): o.append(dir.path_join(f))
	return o
static func _drop(p: String) -> void: if FileAccess.file_exists(p): DirAccess.remove_absolute(p)
## Virus scanners like to hold a file that was just written: try a few times.
static func _move(a: String, b: String) -> bool:
	for i in 12:
		if DirAccess.rename_absolute(a, b) == OK: return true
		if i == 0 and FileAccess.file_exists(b): FileAccess.set_read_only_attribute(b, false)
		if not FileAccess.file_exists(a): return false
		OS.delay_msec(3)
	return false
## Who wrote this file, and when: the first lines say so. One from 3.x has no such lines, so its whole content stands for it.
static func _mark(p: String) -> String:
	var f := FileAccess.open(p, FileAccess.READ); if f == null: return ""
	var s := f.get_buffer(mini(f.get_length(), 240)).get_string_from_ascii(); f.close()
	var by := _word(s, "by=\""); return "%s:%s" % [by, _word(s, "turn=")] if by != "" else "old:" + FileAccess.get_md5(p)
static func _word(s: String, key: String) -> String:
	var i := s.find("\n" + key); if i < 0 or not s.begins_with("[meta]"): return ""
	i += key.length() + 1; var o := ""; while i < s.length() and s[i] not in ["\"", "\n", "\r"]: o += s[i]; i += 1
	return o
func _stranger() -> bool:
	var m := _mark(_path); if m == "" and _seen != "": OS.delay_msec(8); m = _mark(_path)      # another copy may be swapping its files this very moment
	return m != "" and m != _seen

## Into a file of its own first. True only when every letter of it can be read again.
func _put(bytes: PackedByteArray) -> String:
	var n := _side("%s%d.new" % [_me, _turn % 2]); var f := FileAccess.open(n, FileAccess.WRITE); if f == null: return ""
	f.store_buffer(bytes); f.close()
	if FileAccess.get_file_as_bytes(n) == bytes: return n
	_drop(n); return ""
func _swap(bytes: PackedByteArray, to: String) -> bool: var n := _put(bytes); return n != "" and _move(n, to)

func save(path: String, data: Dictionary) -> bool:
	if path != _path: _begin(path); _seen = _mark(path)
	_t = 0.0; var body := _body(data); var day := int(data.day.get("days", {}).get("n", 1)); var home := _path if not _second else _side("second-%s.cfg" % _me)
	if body == _last and FileAccess.file_exists(home): return true
	_turn += 1; var head := "[meta]\n\nformat=1\nby=\"%s\"\nturn=%d\nday=%d\ngame=\"%s\"\n\n" % [_me, _turn, day, _game()]
	var bytes := (head + body + "\n[end]\n\nwhole=true\n").to_utf8_buffer(); var n := _put(bytes); if n == "": return _sorry()
	if not _second and _stranger(): _second = true; home = _side("second-%s.cfg" % _me); _tell(TWICE)
	if not _second:
		var now := Time.get_ticks_msec() / 1000.0; var b := _side("before.cfg")
		if FileAccess.file_exists(_path) and (now - _at >= settle or not FileAccess.file_exists(b)): _move(_path, b)
		_at = now
	if not _move(n, home): return _sorry()
	_last = body; _failed = false; _drop(_side("%s%d.new" % [_me, (_turn + 1) % 2]))
	if not _second:
		_seen = "%s:%d" % [_me, _turn]
		if day != _dawn and _swap(bytes, _side("morning.cfg")): _dawn = day
	return true
func _sorry() -> bool:
	if not _failed: _failed = true; _tell(FULL)
	return false

func _begin(path: String) -> void: _path = path; _turn = 0; _seen = ""; _last = ""; _at = -INF; _dawn = -1; _second = false; _failed = false; _more = {}; _rest = {}; _was = {}; odd = 0; _say = ""

## The save as sections of plain values, every one of them checked. Empty when there is none.
func open(path: String) -> Dictionary:
	_begin(path); _touch = path != "user://hollow.cfg" or not Array(OS.get_cmdline_user_args()).any(func(a: String) -> bool: return a.begins_with("--test") or a.begins_with("--shot"))      # checks and pictures only look at the player's own save
	var had := FileAccess.file_exists(path); var it := _read(path) if had else {}; var tree: Dictionary = it.get("tree", {})
	if not it.get("whole", false):
		var best := {}; var some: Array = [it] if had else []
		for f in _beside(".new") + _beside(".before.cfg") + _beside(".morning.cfg") + _beside(".second-"):
			var x := _read(f); some.append(x); if x.whole and (best.is_empty() or not f.contains(".second-") and x.turn > best.turn): best = x
		if some.is_empty(): return {}
		if had: _aside(true)
		if not best.is_empty():
			tree = best.tree; if had or not best.path.ends_with(".new"): _tell("Your save was damaged, so I opened the one from just before. The damaged one is kept, too." if had else "Your save was missing, so I opened the one from just before.")
		else: # nothing is whole: the one with the most in it
			some.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.much > b.much); tree = some[0].tree
			_tell("Your save was damaged. Everything I could still read is here, and the file itself is kept." if some[0].much > 0 else "Your save could not be read. I put it aside, so it is not lost.")
			if some[0].much == 0: return {}
	else:
		_seen = _mark(path)
		if _touch:
			for f in _beside(".new"): if Time.get_unix_time_from_system() - FileAccess.get_modified_time(f) > 600.0: _drop(f)      # left over from a crash
	var o := _check(tree); var m: Dictionary = tree.get("meta", {}); _turn = maxi(_turn, _int(m.get("turn"), 0)); var day: int = o.day.get("days", {}).get("n", 1)
	if it.get("whole", false):
		if odd > 0: _aside(false); _tell("A few things in your save could not be read. Everything else is here.")
		var f := _side("morning.cfg"); if not FileAccess.file_exists(f):
			if _touch: _swap(FileAccess.get_file_as_bytes(path), f)      # the first time with this game: the save just as it was
			_dawn = day
		else: _dawn = _int(str_to_var(_word(FileAccess.get_file_as_string(f).left(240), "day=")), day)
	return o
static func _int(v: Variant, d: int) -> int: return int(v) if v is int else d

## Somebody would like to begin again. What there is goes into a drawer: read back, and only then are the two beside it renamed as well, so that none
## of them can come back by itself. Returns the name of the file, or "" if the disk did not let us, and then nothing has changed.
func drawer(path: String) -> String:
	if path != _path or G.main.bot: return ""
	var home := _path if not _second else _side("second-%s.cfg" % _me); if not FileAccess.file_exists(home): return ""
	var when := Time.get_datetime_string_from_system().replace(":", "-").replace("T", "-"); var to := _side("kept-%s.cfg" % when); var i := 1
	while FileAccess.file_exists(to): i += 1; to = _side("kept-%s-%d.cfg" % [when, i])
	if not _swap(FileAccess.get_file_as_bytes(home), to): return ""
	if not _second: for q: String in ["before", "morning"]: if FileAccess.file_exists(_side(q + ".cfg")): _move(_side(q + ".cfg"), to.get_basename() + "-%s.cfg" % q)
	_last = ""; _at = Time.get_ticks_msec() / 1000.0; _dawn = -1; _more = {}; _rest = {}; return to.get_file()
func tell(t: String) -> void: _tell(t, 7.0)

## Out of the way, but never away.
func _aside(move: bool) -> void:
	if not _touch: return
	var when := Time.get_datetime_string_from_system().replace(":", "-").replace("T", "-"); var to := _side("damaged-%s.cfg" % when); var i := 1
	while FileAccess.file_exists(to): i += 1; to = _side("damaged-%s-%d.cfg" % [when, i])
	if move and _move(_path, to): return
	var f := FileAccess.open(to, FileAccess.WRITE); if f: f.store_buffer(FileAccess.get_file_as_bytes(_path)); f.close()

func _read(p: String) -> Dictionary:
	var r := Reader.new(FileAccess.get_file_as_bytes(p)); var tree := r.file(); var m: Dictionary = tree.get("meta", {}); var much := 0
	for s: String in tree: if s not in ["meta", "end"]: for k: String in tree[s]: much += 1 + (var_to_str(tree[s][k]).length() if s == "day" else 0)
	var whole: bool = r.bad == 0 and not r.cut and (tree.has("day") or tree.has("settings")) and (not tree.has("meta") or tree.get("end", {}).get("whole") == true)
	return {"path": p, "tree": tree, "whole": whole, "much": much, "turn": _int(m.get("turn"), 0)}

# ---------------------------------------------------------------- what a save may hold
const YES := ["yes"]; const COUNT := ["int", 0, 1000000000]; const MUCH := ["num", 0.0, 1e9]; const LINE := ["text", 4000]; const LINES := ["list", LINE]
const LOG := ["open", {"did": ["map", COUNT], "by": ["map", MUCH], "near": ["map", MUCH], "walked": MUCH, "sled": MUCH, "snowmen": MUCH, "pets": MUCH, "skated": MUCH, "rode": MUCH, "flown": MUCH, "petted": MUCH, "down": MUCH, "naughty": MUCH, "buried": MUCH, "indoors": MUCH, "adopted": LINE, "strayed": MUCH, "wild": LINE, "height": MUCH, "watched": ["map", MUCH], "spent": MUCH, "strokes": MUCH, "gallop": MUCH, "fish": ["map", MUCH], "fish_cm": MUCH, "kept": ["map", MUCH], "fish_top": LINE, "fish_new": LINES,
	"waves": COUNT, "fight": ["list", COUNT], "heard": LINES, "gift": LINE, "trinket": LINE, "bought": LINE, "posy": LINE, "santa": LINE, "present": LINE, "sleigh": COUNT, "flew": LINES, "visit": YES, "lane": YES, "wish": YES, "us": YES, "mixed": YES}]
const PAGE := ["open", {"n": COUNT, "sky": LINE, "season": LINE, "did": LINES, "of": COUNT, "good": YES, "lines": LINES, "log": LOG}]
const FISH := ["form", {"kind": LINE, "grams": COUNT, "cm": COUNT, "by": LINE, "day": COUNT, "where": LINE, "cut": YES}]
const DAY := {
	"done": ["map", COUNT], "stats": ["map", COUNT], "finale": YES, "men": ["list", ["list", ["num", -1e6, 1e6]]],
	"days": ["form", {"n": ["day"], "sow": ["int", -0x7fffffffffffffff, 0x7fffffffffffffff], "today": LINES, "got": ["map", COUNT], "good": YES, "log": LOG, "book": ["list", PAGE], "left": ["map", LINES], "gifts": LINES, "gift": LINE, "gift_at": ["spot"], "found": YES, "finds": LINES, "told": YES, "turned": COUNT, "tod": ["num", 0.0, 1.0], "hurry": ["num", -1.0, 1.0], "season": ["one", Season.NAMES], "season_was": ["one", ["", "winter", "spring", "summer", "autumn"]]}],
	"friends": ["form", {"st": ["map", ["open", {"i": COUNT, "s": ["one", ["rest", "open", "want", "end"]], "day": COUNT, "v": COUNT}]], "choice": ["one", ["", "told", "kept"]], "due": YES, "recall": ["map", LINE], "last": ["map", LINES], "aired": ["map", YES], "others": ["map", ["map", LINE]], "src": ["map", LINE], "tired": ["map", ["list", COUNT]], "olds": ["map", COUNT], "man": ["list", ["num", -1e6, 1e6]], "eve": ["one", ["", "open", "want", "done"]], "blue": ["list", COUNT], "v": COUNT}],
	"goods": ["form", {"cones": ["int", 0, 9999999], "own": ["map", YES], "use": ["map", ["use"]], "paid": ["map", COUNT], "been": YES, "posies": ["int", 0, 9999], "given": ["map", YES], "salted": YES, "kits": ["row", ["map", LINE]]}],
	"cat": ["form", {"trust": ["int", 0, 2], "title": ["text", 14], "met": YES, "blinked": YES}], "uni": ["form", {"met": YES, "title": ["text", 14], "offered": YES, "rides": COUNT}], "santa": ["form", {"finds": COUNT, "sights": COUNT}],
	"naughty": ["form", {"times": COUNT}],
	"places": ["form", {"been": ["map", YES], "sea": ["map", COUNT]}], "line": ["form", {"at": ["int", 0, 1], "rides": COUNT, "sold": COUNT, "been": YES}],
	"larder": ["form", {"food": ["map", COUNT], "made": ["map", COUNT], "fish": ["list", FISH]}],
	"cook": ["form", {"jobs": ["map", ["form", {"id": LINE, "ok": ["list", YES], "fish": ["list", FISH], "food": LINES, "by": ["map", COUNT], "brown": MUCH}]], "dishes": ["list", ["form", {"id": LINE, "by": LINES, "day": COUNT, "at": LINE, "how": ["open", {"brown": MUCH, "caught": MUCH}], "fish": FISH}]], "book": ["map", ["form", {"n": COUNT, "day": COUNT, "by": LINES, "for": LINES, "pic": COUNT}]], "known": ["map", YES], "plan": LINE, "been": YES}],
	"grocery": ["form", {"been": YES, "meals": ["map", LINES], "met": ["map", ["form", {"day": COUNT, "saw": LINE, "new": LINE, "at": COUNT}]], "last": ["form", {"id": LINE, "day": COUNT}]}],
	"feast": ["form", {"heard": ["map", ["form", {"yes": LINES, "no": YES}]], "suppers": COUNT}],
	"snap": ["form", {"cams": ["map", YES], "wall": ["list", COUNT], "bags": ["row", ["form", {"cam": LINE, "film": LINE}]], "taken": COUNT, "told": YES, "taught": YES, "news": YES, "errands": ["form", {"got": ["map", ["map", COUNT]]}],
		"album": ["list", ["form", {"n": COUNT, "cam": LINE, "film": LINE, "f": MUCH, "t": MUCH, "by": LINE, "day": COUNT, "who": LINES, "where": LINE, "w": COUNT, "h": COUNT, "file": LINE, "home": YES}]]}],
	"fish": ["form", {"seen": ["map", ["open", {"by": LINE, "day": COUNT, "n": COUNT, "cm": MUCH, "cm_by": LINE, "art": COUNT}]], "casts": COUNT, "told": YES, "full": LINES, "wait": ["map", COUNT], "gone": ["list", ["open", {"cm": MUCH, "by": LINE, "day": COUNT, "how": LINE, "secs": COUNT}]], "calm": ["map", YES], "gauge": ["map", YES], "sets": ["map", LINE], "learned": ["map", ["map", COUNT]], "holes": ["map", YES], "day": COUNT}],
	"peak": ["form", {"best": ["map", MUCH], "gear": ["map", LINE], "runs": COUNT, "been": YES, "told": YES}],
	"pets": ["form", {"own": ["map", ["text", 14]], "home": ["map", COUNT], "dog": COUNT, "cat": COUNT, "uni": COUNT, "dragon": COUNT, "told": COUNT}],
	"house": ["form", {"been": YES, "mood": COUNT}],
	"herd": ["form", {"found": LINES, "about": LINES, "day": COUNT}],
	"dragon": ["form", {"met": YES, "title": ["text", 14], "offered": YES, "rides": COUNT}],
	"visit": ["form", {"came": COUNT, "rides": COUNT, "asked": YES, "read": YES, "was": COUNT, "owe": ["map", YES], "hearth": YES, "crumbs": COUNT}],
}
## How many there are to choose from; and how far a slider goes. Any other setting only has to be of the kind it always was.
static func _picks() -> Dictionary: return {"quality": 4, "blur": 3, "ink": 3, "rumble": 3, "buttons": 4, "time": 4, "difficulty": 3, "game": Fight.GAMES.size(), "coat": G.COATS.size(), "scarf": G.SCARVES.size(), "hat": G.HATS.size(), "face": G.FACES.size()}
const SLIDES := {"music": [0.0, 1.0], "sound": [0.0, 1.0], "voices": [0.0, 1.0], "around": [0.0, 1.0], "menu": [0.0, 1.0], "sens": [0.2, 2.5]}

func _bad(d: Variant = null) -> Variant: _no = true; odd += 1; return d
## `v` if it is what it should be, or as much of it as is. `_no` says that there was nothing to use.
func _fit(v: Variant, s: Array, way := "") -> Variant:
	_no = false
	match s[0]:
		"yes": return bool(v) if v is bool or v is int else _bad()
		"int", "num", "day":
			if not (v is int or v is float) or v is float and not is_finite(v): return _bad()
			if s[0] == "day": return int(v) if v >= 1 and v <= 36500 else _bad()
			if v < s[1] or v > s[2]: odd += 1
			return int(clampf(v, s[1], s[2]) if v is float else clampi(v, s[1], s[2])) if s[0] == "int" else clampf(v, s[1], s[2])
		"text": return str(v).left(s[1]) if v is String or v is StringName else _bad()
		"one": return v if v is String and v in s[1] else _bad()
		"use": return v if v is bool or v is String else _bad()
		"spot": return v if v is Vector2 and (v.is_finite() or v == Vector2.INF) else _bad()
		"list", "row": # in a row, everything keeps its place
			if not v is Array: return _bad()
			var o: Array = []; for x: Variant in v:
				var y: Variant = _fit(x, s[1]); if not _no: o.append(y)
				elif s[0] == "row": o.append({})
			_no = false; return o
		"map":
			if not v is Dictionary: return _bad()
			var o := {}; for k: Variant in v:
				var y: Variant = _fit(v[k], s[1]); if not _no and k is String: o[k] = y
			_no = false; return o
		"form", "open": # known names. What else is there stays where it is (open), or is kept until the next save (form)
			if not v is Dictionary: return _bad()
			var o := {}; for k: Variant in v:
				if not k is String: odd += 1
				elif not s[1].has(k):
					if s[0] == "open": o[k] = v[k]
					elif _light(v[k]): _keep(way, k, v[k])
				else:
					var y: Variant = _fit(v[k], s[1][k]); if not _no: o[k] = y
			_no = false; return o
	return _bad()
func _light(v: Variant) -> bool: return var_to_str(v).length() < BIG
func _keep(way: String, k: String, v: Variant) -> void:
	if not _more.has(way): _more[way] = {}
	_more[way][k] = v

func _check(tree: Dictionary) -> Dictionary:
	odd = 0; var set_ := {}; var day := {}; var from: Dictionary = tree.get("settings", {}); var picks := _picks()
	for k: String in from:
		var v: Variant = from[k]; var had: Variant = G.cfg.get(k)
		if picks.has(k) and v is int and v >= picks[k]: _was[k] = [v, had]; continue      # something a newer game has: ours to keep, not to show
		if picks.has(k): _no = not v is int or v < 0
		elif SLIDES.has(k): v = _fit(v, ["num"] + SLIDES[k])
		elif k == "guests": _no = not _guests(v, picks)
		elif k == "tuned": _no = not v is Vector2 or not v.is_finite()
		elif had is bool or k in ["met", "dots"]: _no = not v is bool
		elif had is int or had is float: v = _fit(v, ["int" if had is int else "num", -1000000000, 1000000000])
		else: _no = had != null and typeof(had) != typeof(v) or not _light(v)
		if _no: odd += 1; continue
		set_[k] = v
	from = tree.get("day", {})
	for k: String in from:
		if not DAY.has(k):
			if _light(from[k]): _keep("day", k, from[k])
			else: odd += 1
			continue
		var v: Variant = _fit(from[k], DAY[k], k); if not _no: day[k] = v
	for s: String in tree: if not s in ["meta", "end", "settings", "day", ""] and _light(tree[s]): _rest[s] = tree[s]
	_sense(day); return {"settings": set_, "day": day}

func _guests(v: Variant, picks: Dictionary) -> bool: return v is Array and v.size() == 3 and v.all(func(o: Variant) -> bool: return o is Array and (o.size() == 4 or o.size() == 5 and o[4] is int and o[4] >= 0 and o[4] < Kid.TONES.size()) and range(4).all(func(i: int) -> bool: return o[i] is int and o[i] >= 0 and o[i] < picks[["coat", "scarf", "hat", "face"][i]]))

## Each value is fine by itself; do they make sense together?
func _sense(day: Dictionary) -> void:
	if day.has("stats"): for k in ["fights", "wins", "hits"]: if not day.stats.has(k): day.stats[k] = 0
	if day.has("men"):
		var men: Array = day.men.filter(func(m: Array) -> bool: return m.size() == 6 and Vector2(m[0], m[1]).distance_to(World.HOME) < World.REACH + 5.0 and m.slice(3).all(func(r: float) -> bool: return r > 0.05 and r < 2.0)); odd += day.men.size() - men.size(); day.men = men.slice(-12)
	if day.has("days"):
		var d: Dictionary = day.days; if d.has("log"): _sense_log(d.log)
		if d.has("book"):
			var pages: Array = d.book.filter(func(p: Dictionary) -> bool: return p.has("n")); odd += d.book.size() - pages.size(); d.book = pages
			for p: Dictionary in pages: p.merge({"sky": "soft", "did": [], "of": 5, "good": false, "lines": [], "log": {}}); _sense_log(p.log)
		if not d.has("n"): d.n = int(d.book[-1].n) + 1 if not d.get("book", []).is_empty() else 1      # the diary knows what day it is
		if d.get("found", false) and not Days.GIFTS.has(d.get("gift", "")): d.found = false
	if day.get("goods", {}).has("own"): for k: String in day.goods.own: if Goods.item(k).is_empty() and k != "redhat": _keep("goods.own", k, true)
	if day.get("friends", {}).has("st"): for k: String in day.friends.st: if not Friends.STORY.has(k): _keep("friends.st", k, day.friends.st[k])
func _sense_log(l: Dictionary) -> void: if l.has("fight") and l.fight.size() != 2: l.erase("fight"); odd += 1

## Everything as text, with what a newer game had in there put back where it was.
func _body(data: Dictionary) -> String:
	var c := ConfigFile.new(); var set_: Dictionary = data.settings; var day: Dictionary = data.day.duplicate()
	for way: String in _more:
		var w := way.split("."); if way == "day": day.merge(_more[way]); continue
		if not day.get(w[0]) is Dictionary: continue
		var d: Dictionary = day[w[0]].duplicate(); if w.size() == 1: d.merge(_more[way])
		elif d.get(w[1]) is Dictionary: d[w[1]] = d[w[1]].merged(_more[way])
		day[w[0]] = d
	for k: String in set_: c.set_value("settings", k, _was[k][0] if _was.has(k) and set_[k] == _was[k][1] else set_[k])
	for k: String in day: c.set_value("day", k, day[k])
	for s: String in _rest: for k: String in _rest[s]: c.set_value(s, k, _rest[s][k])
	return c.encode_to_text()

# ---------------------------------------------------------------- reading
## Reads what ConfigFile writes, but only plain values, and it does not give up: one damaged value costs that value, not the rest.
class Reader:
	const DEEP := 24
	var b: PackedByteArray; var p := 0; var bad := 0; var cut := false; var no := false
	func _init(x: PackedByteArray) -> void:
		if x.size() > 1 and x[0] == 0xff and x[1] == 0xfe: x = x.get_string_from_utf16().trim_prefix("\ufeff").to_utf8_buffer()      # somebody opened it in an editor
		if x.size() > 2 and x[0] == 0xef and x[1] == 0xbb and x[2] == 0xbf: x = x.slice(3)
		var z := x.find(0); if z >= 0: x = x.slice(0, z); cut = true
		b = x; if b.is_empty(): cut = true
	func file() -> Dictionary:
		var o := {}; var s := ""
		while true:
			skip(); if p >= b.size() or bad > 2000: break
			if b[p] == 91: # [
				var q := b.find(93, p); if q < 0: cut = true; break
				s = b.slice(p + 1, q).get_string_from_utf8(); p = q + 1; if not o.has(s): o[s] = {}
				continue
			var e := b.find(61, p); var l := b.find(10, p); if e < 0 or l >= 0 and l < e: bad += 1; if e < 0: cut = cut or l < 0
			if e < 0 or l >= 0 and l < e: _down(); continue
			var k := b.slice(p, e).get_string_from_utf8().strip_edges().trim_prefix("\"").trim_suffix("\""); p = e + 1; var from := p; var v: Variant = value(0)
			if no: # perhaps only the first letter of it is damaged
				bad += 1; p = from + 1; skip(); if p < b.size() and b[p] == 34 and p > from + 1: p -= 1; v = _dict(1)
			if no: _down(); continue
			if not o.has(s): o[s] = {}
			o[s][k] = v
			while p < b.size() and b[p] in [32, 9, 13]: p += 1
			if p < b.size() and b[p] != 10 and b[p] != 59 and not _top(p): bad += 1; _down()
		return o
	func skip() -> void:
		while p < b.size():
			var c := b[p]
			if c > 32 and c != 59: return
			var l := b.find(10, p) if c == 59 else p; p = b.size() if l < 0 else l + 1      # ; is a remark until the end of the line
	## Does a new entry of the file begin here? Then whatever we are in was never closed.
	func _top(i: int) -> bool:
		if i >= b.size() or i > 0 and b[i - 1] != 10: return false
		var j := i; var s := b[i] == 91; if s: j += 1
		var a := j; while j < b.size() and (b[j] >= 97 and b[j] <= 122 or b[j] == 95): j += 1
		return j > a and j < b.size() and (b[j] == 61 if not s else b[j] == 93 and not b.slice(a, j).get_string_from_ascii() in ["true", "false", "null", "inf", "nan"])
	func _down() -> void: # on to the next entry of the file
		while p < b.size() and not _top(p):
			var l := b.find(10, p); p = b.size() if l < 0 else l + 1
	func _line() -> void: # on to the next line that can be an entry of the same kind
		while p < b.size():
			var l := b.find(10, p); p = b.size() if l < 0 else l + 1
			if p < b.size() and b[p] in [34, 125] or _top(p): return
	func value(deep: int) -> Variant:
		no = false; skip(); if p >= b.size(): cut = true; no = true; return null
		var c := b[p]
		if c in [38, 64, 94] and p + 1 < b.size() and b[p + 1] == 34: p += 1; c = 34
		if c == 34: return _text()
		if c == 123 and deep < DEEP: return _dict(deep + 1)
		if c == 91 and deep < DEEP: return _list(deep + 1)
		if c >= 48 and c <= 57 or c in [43, 45, 46]: return _number()
		if c >= 65 and c <= 90 or c >= 97 and c <= 122: return _name(deep)
		no = true; return null
	func _dict(deep: int) -> Dictionary:
		p += 1; var o := {}
		while true:
			skip(); if p >= b.size(): cut = true; break
			if b[p] == 125: p += 1; break
			if b[p] == 44: p += 1; continue
			if _top(p) or bad > 2000: bad += 1; break
			var k: Variant = value(deep); var fine := not no and (k is String or k is int or k is float); skip()
			if fine and p < b.size() and b[p] == 58:
				p += 1; var v: Variant = value(deep); fine = not no; if fine: o[k] = v
				if fine: skip(); fine = p >= b.size() or b[p] in [44, 125]
			elif p < b.size(): fine = false
			if not fine: bad += 1; if not _top(p): _line()
		no = false; return o
	func _list(deep: int) -> Array:
		p += 1; var o: Array = []
		while true:
			skip(); if p >= b.size(): cut = true; break
			if b[p] == 93: p += 1; break
			if b[p] == 44: p += 1; continue
			if _top(p) or bad > 2000: bad += 1; break
			var v: Variant = value(deep); if not no: o.append(v); continue
			bad += 1; while p < b.size() and not b[p] in [44, 93] and not _top(p): p += 1
		no = false; return o
	func _text() -> Variant:
		var from := p + 1; var q := p; var hard := false
		while true:
			q = b.find(34, q + 1); if q < 0: cut = true; no = true; p = b.size(); return null
			var k := q - 1; while k >= from and b[k] == 92: k -= 1
			if (q - k) % 2 == 1: break      # a quote with \ before it belongs to the text
		p = q + 1; var s := b.slice(from, q).get_string_from_utf8(); if not s.contains("\\"): return s
		return s.c_unescape()
	func _number() -> Variant:
		var from := p; p += 1; while p < b.size() and (b[p] >= 48 and b[p] <= 57 or b[p] in [43, 45, 46, 69, 101]): p += 1
		if p >= b.size(): cut = true; no = true; return null      # who knows how it went on
		var s := b.slice(from, p).get_string_from_ascii()
		if s in ["-", "+"]: var w: Variant = _name(0); return -w if w is float else _none()
		if s.is_valid_int(): return s.to_int() if s.length() < 19 else (s.to_int() if str(s.to_int()) == s else _none())
		return s.to_float() if s.is_valid_float() else _none()
	func _none() -> Variant: no = true; return null
	func _name(deep: int) -> Variant:
		var from := p; while p < b.size() and (b[p] >= 48 and b[p] <= 57 or b[p] >= 65 and b[p] <= 90 or b[p] >= 97 and b[p] <= 122 or b[p] == 95): p += 1
		if p >= b.size(): cut = true; return _none()
		var s := b.slice(from, p).get_string_from_ascii()
		match s:
			"true": return true
			"false": return false
			"null", "nil": return null
			"inf": return INF
			"inf_neg": return -INF
			"nan": return NAN
			"Vector2", "Vector2i":
				var a: Variant = _args(deep); if no or a.size() != 2 or not a.all(func(x: Variant) -> bool: return x is int or x is float): return _none()
				return Vector2(a[0], a[1]) if s == "Vector2" else Vector2i(a[0], a[1])
			"PackedStringArray": return _args(deep)
			"Array", "Dictionary": # with a kind in front: only what is in it matters
				var q := b.find(40, p); if b[p] != 91 or q < 0 or q - p > 80: return _none()
				p = q; var a: Variant = _args(deep); return a[0] if not no and a.size() == 1 and (a[0] is Array or a[0] is Dictionary) else _none()
		return _none()
	func _args(deep: int) -> Variant:
		if p >= b.size() or b[p] != 40 or deep >= DEEP: return _none()
		p += 1; var o: Array = []
		while true:
			skip(); if p >= b.size(): cut = true; return _none()
			if b[p] == 41: p += 1; no = false; return o
			if b[p] == 44: p += 1; continue
			var v: Variant = value(deep + 1); if no: return null
			o.append(v)
		return o
