extends RefCounted
## Checks of the save file. The old saves in saves_old/ were written by the games 3.0 to 3.5 themselves.
## groups: saves_old,saves_whole,saves_reader saves_aside,saves_before,saves_cut saves_script,saves_types,saves_newer,saves_nested saves_twice,saves_full,saves_pages,saves_says saves_soon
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

## Both readers say the same about every file the game has ever written, and nothing in those files is called odd.
func t_saves_reader() -> void:
	_open(); G.days.note("He said \"hello\" \\ and\nwent home. Grüße, 雪!"); G.days.log.fight = [2, 1]; G.days.turn(); G.main.save_game(); var all := {"now": FileAccess.get_file_as_string(P)}; for v in ["3.0", "3.1", "3.2", "3.3", "3.3.1", "3.3.2", "3.4", "3.5"]: all[v] = FileAccess.get_file_as_string("res://tools/crew/saves_old/old_%s.cfg" % v)
	for v: String in all:
		var c := ConfigFile.new(); c.parse(all[v]); var r := Store.Reader.new((all[v] as String).to_utf8_buffer()); var o := r.file(); var same := r.bad == 0 and not r.cut
		for q in c.get_sections(): for k in c.get_section_keys(q): if var_to_str(c.get_value(q, k)).replace("&\"", "\"") != var_to_str(o.get(q, {}).get(k)): same = false; print("    differs: ", q, "/", k)
		_put(all[v]); G.main._load(); T.ok(same and G.main.store.odd == 0, "a file from %s is read letter for letter" % v)
	T.ok(not _files().has("probe_saves.damaged") and Array(_files()).all(func(f: String) -> bool: return not f.contains("damaged")), "and none of them is taken for a damaged one"); _close()

## However the file was cut, the game opens: with the save before it, or with everything up to the cut.
func t_saves_cut() -> void:
	_open(); G.cat.restore({"trust": 2, "title": "Dusk"}); G.goods.cones = 143; for i in 6: G.days.note("Page %d." % i); G.days.turn()
	G.main.save_game(); var all := FileAccess.get_file_as_bytes(P); var lost := 0; var least := 99; var pages := 0; var odd := 0; var n := 0
	for i in range(1, 60): # nothing else beside it
		_clear(); var at := all.size() * i / 60; var f := FileAccess.open(P, FileAccess.WRITE); f.store_buffer(all.slice(0, at)); f.close(); G.main._load(); n += 1
		var got: int = G.main._saved_day.get("book", []).size(); if got < pages: odd += 1
		pages = got; least = mini(least, _files().size()); if not Array(_files()).any(func(q: String) -> bool: return FileAccess.get_file_as_bytes("user://" + q) == all.slice(0, at)): lost += 1
	T.ok(odd == 0 and pages == 6, "the more is left of a file, the more of the diary opens (%d cuts, up to %d pages)" % [n, pages]); T.ok(lost == 0, "and the damaged file is always kept (%d lost)" % lost)
	_clear(); _put("[day]\n\ngoods={\"cones\": 12x}\ncat={\"trust\": 2, \"title\": \"Dusk\"}\nuni={\"met\": tr}\nsanta={\"finds\": 3, \"sights\": 1}\n"); G.main._load(); T.ok(G.main._saved_cat.get("title") == "Dusk" and G.main._saved_santa.get("finds") == 3, "a wrong letter in one entry costs nothing in the next")
	_clear(); var bad := 0; var R := RandomNumberGenerator.new(); R.seed = 5
	for i in 150: # one to four letters changed
		var x := all.duplicate(); for k in R.randi_range(1, 4): x[R.randi_range(0, x.size() - 1)] = R.randi_range(0, 255)
		_clear(); var f := FileAccess.open(P, FileAccess.WRITE); f.store_buffer(x); f.close(); G.main._load(); _restore(); if not (G.days.n >= 1 and G.goods.cones >= 0 and G.main.stats.has("hits")): bad += 1
		G.main.save_game(); if _read().get_sections().is_empty(): bad += 1
	T.ok(bad == 0, "150 files with a few wrong letters open, and save again (%d did not)" % bad); _close()

func t_saves_old() -> void:
	for v: String in ["3.0", "3.1", "3.2", "3.3", "3.3.1", "3.3.2", "3.4", "3.5"]:
		_open(); _put(FileAccess.get_file_as_string("res://tools/crew/saves_old/old_%s.cfg" % v)); G.friends.reset(); G.main._load(); _restore(); var x := v.to_float()
		var good: bool = G.cfg.coat == 5 and G.main.count("mittens") == 8 and G.main._saved_men.size() == 2 and G.days.n == (10 if x >= 3.2 else 1) and G.days.book.size() == (9 if x >= 3.2 else 0) and (x < 3.3 or G.friends.st.Pip.i == 2) and (x < 3.3 or v == "3.3" or G.cat.title == "Dusk") and (x < 3.5 or G.goods.cones == 143 and G.uni.title == "Moonbeam")
		T.ok(good, "a save from %s opens with everything it had (day %d, %d pages, %d cones)" % [v, G.days.n, G.days.book.size(), G.goods.cones]); _close()

func t_saves_aside() -> void: # a file that cannot be read is all somebody has: never write over it
	_open(); G.cat.restore({"trust": 2, "title": "Dusk"}); G.main.save_game(); var all := FileAccess.get_file_as_string(P); var half := all.substr(0, all.length() / 2); _put(half); G.main._load(); G.main.save_game()
	T.ok(Array(_files()).any(func(f: String) -> bool: return FileAccess.get_file_as_string("user://" + f) == half), "a damaged save is put aside before a new one is written"); _close()

func t_saves_before() -> void: # one bad write must not be able to take everything
	_open(); G.main.store.settle = 0.0; G.goods.cones = 111; G.main.save_game(); G.goods.cones = 222; G.main.save_game()
	T.ok(_read().get_value("day", "goods").cones == 222, "the newest save is in its place")
	T.ok(Array(_files()).any(func(f: String) -> bool: return _read("user://" + f).get_value("day", "goods", {}).get("cones") == 111), "and the one before it is still there")
	_put(FileAccess.get_file_as_string(P).left(300)); G.goods.cones = 5; G.main._load(); _restore(); T.ok(G.goods.cones in [111, 222], "when the newest is cut short, the one before it opens (%d cones)" % G.goods.cones)
	G.main.store.settle = Store.SETTLE; G.main.save_game(); var old := FileAccess.get_file_as_string("user://probe_saves.before.cfg"); for i in 5: G.goods.cones = 300 + i; G.main.save_game()
	T.ok(FileAccess.get_file_as_string("user://probe_saves.before.cfg") == old and _read().get_value("day", "goods").cones == 304, "five saves in a row do not push out the one that is safely on the disk"); _close()

func t_saves_script() -> void: # a save somebody sent you may only hold plain values
	_open(); G.main.save_game(); var mark := "user://probe_saves_ran.txt"
	var src := "extends RefCounted\\nfunc _init() -> void:\\n\\tvar f := FileAccess.open(\\\"%s\\\", FileAccess.WRITE); f.store_string(\\\"x\\\"); f.close()\\n" % mark
	_put(FileAccess.get_file_as_string(P).replace("[settings]\n", "[settings]\n\nsent=Object(RefCounted,\"script\":Object(GDScript,\"script/source\":\"%s\"))\n" % src)); G.main._load()
	T.ok(not FileAccess.file_exists(mark), "a script inside a save file does not run"); T.ok(not G.cfg.get("sent") is Object, "and does not get into the settings"); T.ok(G.main._saved_day.get("n") == G.days.n, "the rest of that save opens"); _close()

func t_saves_types() -> void: # one odd value costs that value, not the ones after it
	for k: String in ["done", "men", "days", "friends", "goods", "cat", "uni"]:
		_open(); G.goods.cones = 143; G.cat.restore({"trust": 2, "title": "Dusk"}); G.uni.restore({"met": true, "title": "Moonbeam"}); G.main.save_game(); var c := _read(); c.set_value("day", k, 5); c.save(P)
		var m := G.main; m._saved_cat = {}; m._saved_goods = {}; m._saved_uni = {}; m._load()
		T.ok((k == "goods" or m._saved_goods.get("cones") == 143) and (k == "cat" or m._saved_cat.get("title") == "Dusk") and (k == "uni" or m._saved_uni.get("title") == "Moonbeam"), "an odd value for \"%s\" costs nothing else" % k); _close()

func t_saves_nested() -> void: # settings that other parts of the game add: lists in lists and dictionaries, any plain value, unknown to the store
	_open(); var hands := [["Sony \"DualSense\", Größe 5", 1, [3, 4, 1, 1]], ["Xbox [One] = {x}; Pad", 3, [11, 0, 2, 5]], ["", 2, [0, 0, 0, 0]]]; var keys := {"throw": {"key": 70, "pad": [0, 3]}, "calm": [true, 0.5, "slow"], "at": Vector2(0.25, -3.0)}
	G.cfg.hands = hands.duplicate(true); G.cfg.keys = keys.duplicate(true); G.cfg.calm_new = true; G.cfg.reading = 1.75; G.main.save_game()
	var want := var_to_str([hands, keys, true, 1.75]); for with_default: bool in [false, true]: # as an older game (never heard of them) and as the game that has them
		for k in ["hands", "keys", "calm_new", "reading"]: G.cfg.erase(k)
		if with_default: G.cfg.merge({"hands": [], "keys": {}, "calm_new": false, "reading": 1.0})
		G.main._load(); G.goods.cones += 1; G.main.save_game(); var c := _read(); var on_disk := var_to_str([c.get_value("settings", "hands", 0), c.get_value("settings", "keys", 0), c.get_value("settings", "calm_new", 0), c.get_value("settings", "reading", 0)])
		T.ok(var_to_str([G.cfg.get("hands"), G.cfg.get("keys"), G.cfg.get("calm_new"), G.cfg.get("reading")]) == want and on_disk == want and G.main.store.odd == 0, "nested settings come back and stay in the file, %s" % ("in the game that has them" if with_default else "also in a game that never heard of them"))
	_close()

func t_saves_newer() -> void: # opened once with an older game, a newer save keeps what the older game does not know
	_open(); G.main.save_game(); _put(FileAccess.get_file_as_string(P) + "\n[day]\n\nmuseum={\"rooms\": 7}\ncat={\"trust\": 2, \"title\": \"Dusk\", \"kittens\": 3}\ngoods={\"cones\": 5, \"own\": {\"train\": true, \"rocket\": true}}\n\n[letters]\n\nfrom=\"Pip\"\n\n[settings]\n\ncoat=77\nhdr=true\n"); G.main._load(); _restore(); G.goods.cones = 6; G.main.save_game(); var c := _read()
	T.ok(c.get_value("day", "museum", {}).get("rooms") == 7 and c.get_value("letters", "from", "") == "Pip" and c.get_value("settings", "hdr", false), "what a newer game added is still there after a save"); T.ok(c.get_value("day", "cat").get("kittens") == 3 and c.get_value("day", "goods").own.has("rocket") and c.get_value("day", "goods").cones == 6, "also inside the parts we do know"); T.ok(G.cfg.coat < G.COATS.size() and c.get_value("settings", "coat") == 77, "a coat we don't have is not worn, but not forgotten"); _close()

## Two windows, one save (after `release_twice`): the second plays on for days, then somebody turns the music down in the first.
func t_saves_twice() -> void:
	_open(); var m := G.main; G.days.n = 4; G.cat.restore({"trust": 1, "title": "Dusk"}); m.save_game(); var mine: Dictionary = {"settings": {"music": 0.7}, "day": {"days": {"n": 9}, "cat": {"title": "Soup"}}}
	var other := Store.new(); other.open(P); T.ok(other.save(P, mine), "a second copy opens the save and plays to day 9"); G.cfg.music = 0.1; m.save_game()
	T.ok(_read().get_value("day", "days").n == 9, "a setting changed in the first does not take those days away (the file says day %d)" % _read().get_value("day", "days").n)
	var beside := Array(_files()).filter(func(f: String) -> bool: return f.contains(".second-")); T.ok(beside.size() == 1 and _read("user://" + beside[0]).get_value("day", "days").n == 4, "and what the first one did is in a file beside it"); T.ok(m.store._say == Store.TWICE, "it says so")
	m.store._say = ""; G.goods.cones = 77; m.save_game(); T.ok(m.store._say == "" and _read("user://" + beside[0]).get_value("day", "goods").cones == 77 and _files().size() <= 4, "once, and goes on keeping its own")
	mine.day.days.n = 10; T.ok(other.save(P, mine) and not other._second and _read().get_value("day", "days").n == 10, "the other window never notices"); other.free()
	m._load(); _restore(); T.ok(G.days.n == 10 and not m.store._second, "started again, it opens the newest day"); G.goods.cones = 78; m.save_game(); T.ok(_read().get_value("day", "goods").cones == 78, "and saves as always, whoever wrote last"); _close()

func t_saves_full() -> void: # nowhere to write to
	_open(); G.goods.cones = 143; G.main.save_game(); var s := G.main.store; var was := FileAccess.get_file_as_string(P); var mine := s._me; s._me = "no/such/folder/"; G.goods.cones = 150; G.main.save_game(); s._me = mine
	T.ok(FileAccess.get_file_as_string(P) == was, "a save that fails leaves the last good one alone"); T.ok(s._say == Store.FULL, "and the player hears about it"); G.main.save_game(); T.ok(_read().get_value("day", "goods").cones == 150 and not s._failed, "the next one goes through"); _close()

func t_saves_pages() -> void: # every page of the diary, however many
	_open(); for i in 500: G.days.log = {"walked": 400.0}; G.days.turn()
	T.ok(G.days.book.size() == 500 and G.days.book[0].n == 1, "after 500 days the first page is still there (%d pages)" % G.days.book.size()); G.main.save_game(); G.main._load(); T.ok(G.main._saved_day.book.size() == 500, "also after a save"); _close()

func t_saves_soon() -> void: # the PC is switched off: how much is gone?
	_open(); G.days.n = 3; G.goods.been = true; G.cfg.dots = true; G.goods._hint = 9999.0; var late := 0      # no first-time messages: those save by chance
	for i in 3: G.main.save_game(); G.goods.earn(7); await T.sim(65.0); if _read().get_value("day", "goods").cones != G.goods.cones: late += 1
	T.ok(late == 0, "cones found a minute ago are in the file (missing %d times of 3)" % late)
	G.goods.earn(3); G.main.pause(); await T.frames(3); var c: int = _read().get_value("day", "goods").cones; T.ok(c == G.goods.cones, "pausing saves (%d of %d)" % [c, G.goods.cones]); G.main.resume(); _close()

func t_saves_says() -> void: # whatever the store has to say can be read: on the title, and after another message
	_open(); var m := G.main; var u := G.ui; m.to_title(); var t := "Your save was missing, so I opened the one from just before."; m.store._tell(t, 6.0); await T.sim(1.0)
	var b: PanelContainer = m.store._sign; T.ok(b != null and b.is_visible_in_tree() and (b.get_child(0) as Label).text == t and not u.menu.find_children("*", "Button", true, false).any(func(q: Button) -> bool: return q.get_global_rect().intersects(b.get_global_rect())), "the title says it, beside the buttons"); m.start_play(); u.toast("Day 4.", 1.0); await T.sim(0.5); T.ok(u.toast_l.text == "Day 4.", "it lets another message finish")
	var seen := 0; for i in 60: await T.sim(0.5); if u.toast_p.is_visible_in_tree() and u.toast_l.text == t and u._toast > 0.0: seen += 1      # the game's own hints may come in between
	T.ok(seen >= 6 and seen < 20, "and comes after it, out in the snow, long enough to read (%.1f s)" % (seen / 2.0)); T.ok(m.store.news() == "" and m.store._sign == null, "then it has been said"); _close()

func s_saves_damaged() -> void: G.days.n = 42; G.main.to_title(); G.main.store._tell("Your save was damaged, so I opened the one from just before. The damaged one is kept, too."); await T.wait(1.2)
func s_saves_second() -> void: T.play(); T.at(5.5, 7.0, 0.65); G.main.store._tell(Store.TWICE); await T.wait(1.2)
