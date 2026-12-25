extends RefCounted
## Checks of the save file. The old saves in saves_old/ were written by the games 3.0 to 3.5 themselves.
## groups: saves_old,saves_whole saves_aside,saves_before saves_script,saves_types,saves_newer saves_soon
var T: Node
const P := "user://probe_saves.cfg"
var _cfg := {}

## Real saving into a file of our own, and everything as it was afterwards.
func _open() -> void:
	T.fresh(); _cfg = G.cfg.duplicate(true); _clear(); var m := G.main; m.save_path = P; m.bot = false; m.drive = true
func _close() -> void:
	var m := G.main; m.bot = true; m.drive = false; _clear(); G.cfg.clear(); G.cfg.merge(_cfg); m.done = {}; m.stats = {"fights": 0, "wins": 0, "hits": 0}; m.finale = false; G.goods.restore({"cones": Goods.START, "own": {}, "use": {}}); G.uni.restore({}); G.santa.restore({}); T.fresh()
func _files() -> PackedStringArray: return PackedStringArray(Array(DirAccess.get_files_at("user://")).filter(func(f: String) -> bool: return f.begins_with("probe_saves")))
func _clear() -> void: for f in _files(): DirAccess.remove_absolute("user://" + f)
func _read(p := P) -> ConfigFile: var c := ConfigFile.new(); return c if c.load(p) == OK else ConfigFile.new()
func _put(s: String) -> void: var f := FileAccess.open(P, FileAccess.WRITE); f.store_string(s); f.close()
func _restore() -> void: var m := G.main; G.days.restore(m._saved_day); G.friends.restore(m._saved_friends); G.cat.restore(m._saved_cat); G.goods.restore(m._saved_goods); G.uni.restore(m._saved_uni); G.santa.restore(m._saved_santa)

func t_saves_whole() -> void: # what goes in comes out
	_open(); G.goods.cones = 143; G.cat.restore({"trust": 2, "title": "Dusk", "met": true, "blinked": true}); G.uni.restore({"met": true, "title": "Moonbeam", "offered": true, "rides": 3}); G.main.save_game(); G.goods.cones = 1; G.cat.restore({}); G.uni.restore({}); G.main._load(); _restore()
	T.ok(G.goods.cones == 143 and G.cat.title == "Dusk" and G.uni.title == "Moonbeam", "a whole save comes back whole"); _close()

func t_saves_old() -> void:
	for v: String in ["3.0", "3.1", "3.2", "3.3", "3.3.1", "3.3.2", "3.4", "3.5"]:
		_open(); _put(FileAccess.get_file_as_string("res://tools/crew/saves_old/old_%s.cfg" % v)); G.friends.reset(); G.main._load(); _restore(); var x := v.to_float()
		var good: bool = G.cfg.coat == 5 and G.main.count("mittens") == 8 and G.main._saved_men.size() == 2 and G.days.n == (10 if x >= 3.2 else 1) and G.days.book.size() == (9 if x >= 3.2 else 0) and (x < 3.3 or G.friends.st.Pip.i == 2) and (x < 3.3 or v == "3.3" or G.cat.title == "Dusk") and (x < 3.5 or G.goods.cones == 143 and G.uni.title == "Moonbeam")
		T.ok(good, "a save from %s opens with everything it had (day %d, %d pages, %d cones)" % [v, G.days.n, G.days.book.size(), G.goods.cones]); _close()

func t_saves_aside() -> void: # a file that cannot be read is all somebody has: never write over it
	_open(); G.cat.restore({"trust": 2, "title": "Dusk"}); G.main.save_game(); var all := FileAccess.get_file_as_string(P); var half := all.substr(0, all.length() / 2); _put(half); G.main._load(); G.main.save_game()
	T.ok(Array(_files()).any(func(f: String) -> bool: return FileAccess.get_file_as_string("user://" + f) == half), "a damaged save is put aside before a new one is written"); _close()

func t_saves_before() -> void: # one bad write must not be able to take everything
	_open(); G.goods.cones = 111; G.main.save_game(); G.goods.cones = 222; G.main.save_game()
	T.ok(_read().get_value("day", "goods").cones == 222, "the newest save is in its place")
	T.ok(Array(_files()).any(func(f: String) -> bool: return _read("user://" + f).get_value("day", "goods", {}).get("cones") == 111), "and the one before it is still there")
	_put(FileAccess.get_file_as_string(P).left(300)); G.goods.cones = 5; G.main._load(); _restore(); T.ok(G.goods.cones in [111, 222], "when the newest is cut short, the one before it opens (%d cones)" % G.goods.cones); _close()

func t_saves_script() -> void: # a save somebody sent you may only hold plain values
	_open(); G.main.save_game(); var mark := "user://probe_saves_ran.txt"
	var src := "extends RefCounted\\nfunc _init() -> void:\\n\\tvar f := FileAccess.open(\\\"%s\\\", FileAccess.WRITE); f.store_string(\\\"x\\\"); f.close()\\n" % mark
	_put(FileAccess.get_file_as_string(P).replace("[settings]\n", "[settings]\n\nsent=Object(RefCounted,\"script\":Object(GDScript,\"script/source\":\"%s\"))\n" % src)); G.main._load()
	T.ok(not FileAccess.file_exists(mark), "a script inside a save file does not run"); T.ok(not G.cfg.get("sent") is Object, "and does not get into the settings"); _close()

func t_saves_types() -> void: # one odd value costs that value, not the ones after it
	for k: String in ["done", "men", "days", "friends", "goods", "cat", "uni"]:
		_open(); G.goods.cones = 143; G.cat.restore({"trust": 2, "title": "Dusk"}); G.uni.restore({"met": true, "title": "Moonbeam"}); G.main.save_game(); var c := _read(); c.set_value("day", k, 5); c.save(P)
		var m := G.main; m._saved_cat = {}; m._saved_goods = {}; m._saved_uni = {}; m._load()
		T.ok((k == "goods" or m._saved_goods.get("cones") == 143) and (k == "cat" or m._saved_cat.get("title") == "Dusk") and (k == "uni" or m._saved_uni.get("title") == "Moonbeam"), "an odd value for \"%s\" costs nothing else" % k); _close()

func t_saves_newer() -> void: # opened once with an older game, a newer save keeps what the older game does not know
	_open(); G.main.save_game(); _put(FileAccess.get_file_as_string(P) + "\nmuseum={\"rooms\": 7}\n"); G.main._load(); G.main.save_game(); T.ok(_read().get_value("day", "museum", {}).get("rooms") == 7, "what a newer game added is still there after a save"); _close()

func t_saves_soon() -> void: # the PC is switched off: how much is gone?
	_open(); G.days.n = 3; G.goods.been = true; G.cfg.dots = true; G.goods._hint = 9999.0; var late := 0      # no first-time messages: those save by chance
	for i in 3: G.main.save_game(); G.goods.earn(7); await T.sim(65.0); if _read().get_value("day", "goods").cones != G.goods.cones: late += 1
	T.ok(late == 0, "cones found a minute ago are in the file (missing %d times of 3)" % late)
	G.goods.earn(3); G.main.pause(); await T.frames(3); var c: int = _read().get_value("day", "goods").cones; T.ok(c == G.goods.cones, "pausing saves (%d of %d)" % [c, G.goods.cones]); G.main.resume(); _close()
