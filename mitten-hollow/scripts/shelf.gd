class_name Shelf
extends RefCounted
## The pages of the shops: what is on the shelf, what is already yours, and a small picture of each thing.

static var _who: Player
static var who: Player:          # whoever walked up to the counter; clothes and sweets are for them, the rest is for everybody
	get: return Desk.now.who if Desk.now else (_who if is_instance_valid(_who) or G.players.is_empty() else G.players[0])
	set(v): _who = v
const HUES := {"r": "d9534a", "o": "f0903a", "y": "ffd257", "g": "5d9a5a", "t": "4fa08b", "b": "5f86d1", "p": "8a5aa8", "k": "ff9ec2", "w": "ffffff", "n": "8a5a3a", "N": "c98a5a", "d": "3b3350", "s": "9aa3b5", "c": "f5dfb4", "i": "bfe6f7"}
## Little pictures, a letter for each square; X is the colour of the thing itself, Z a darker one.
const PIX := {
	"film": ["..dddd.....", ".dddddd....", ".XXXXXX....", ".XXXXXXdddd", ".wwwwwwcdcd", ".wwwwwwdddd", ".XXXXXXdddd", ".XXXXXXcdcd", ".XXXXXXdddd", ".dddddd....", "..dddd....."], "breath": ["XX......XX", "XZX.XX.XZX", ".XXXXXXXX.", "..XwXXXZ..", "..XXXXXZ..", ".XXXXXXXX.", "XZX.XX.XZX", "XX......XX"], "ball": ["...XXXX...", "..XwwXXX..", ".XwwXXXXX.", ".XwXXXXXZ.", ".XXXXXXXZ.", ".XXXXXXZZ.", "..XXXXZZ..", "...ZZZZ..."],
	"dog": ["XXXXXXXXXXX", "ZXXXXXXXXXZ", ".XXwXXXwXX.", "..XXXXXXX..", "...XXwXX...", "....XXX....", ".....X....."], "sled": [".........XX.", "nNnNnNnNn.X.", "NnNnNnNnNnX.", ".X..X..X..X.", ".X..X..X.XX.", "XXXXXXXXXX.."],
	"tune": ["....dddddd.", "....dddddd.", "....d....d.", "....d....d.", "....d....d.", ".XXXd.XXXd.", "XXXXdXXXXd.", ".XXX..XXX.."], "book": [".XXXXXXXX.", "XXXXXXXXXZ", "XXyyyyyXXZ", "XXXXXXXXXZ", "XXXyyyXXXZ", "XXXXXXXXXZ", "XXXXXXXXXZ", "wwwwwwwwwZ", ".ZZZZZZZZ."],
	"bun": ["...NNNNN...", "..NnnnnnN..", ".NnwNNNnnN.", ".NnNnnnNnN.", ".NnNnNNNnN.", ".NnnNnnnnN.", "..NNwwNNN..", "...ccccc..."], "nuts": ["....nn.....", "..nnNnnn...", ".nNNnnNnnn.", ".nnnnnnNnn.", "..rrrrrrr..", "..rwrwrwr..", "...rrrrr...", "....rrr...."], "ginger": ["...NNN...", "..NdNdN..", "...NwN...", ".NNNrNNN.", "NNNNwNNNN", "...NrN...", "..NNNNN..", ".NNN.NNN.", ".ww...ww."],
	"pie": ["....yy.....", "...yyyy....", ".NNNyyNNN..", "NcNNNNNcNN.", "NNcNNNcNNNN", "ssssssssss.", ".ssssssss.."], "cloud": ["....kkk....", "..kkwwkkk..", ".kwwwwwwkk.", "kwwwwwwwwwk", ".kkwwwwwkk.", "..NNNNNNN..", "...NNNNN..."], "pop": ["y...r...b..", ".y.....b...", "...www.....", "r.wkwkw..y.", "..wwkww....", "..wkwkw..r.", ".b.www.....", "b.......y.."],
	"d_hat": ["....www....", "....www....", "...rrrrr...", "..rrrrrrr..", ".rrrrrrrrr.", ".wwwwwwwww.", "wwwwwwwwwww"], "c_bell": ["bbbbbbbbbbb", "bb.......bb", ".bbb...bbb.", "...byyyb...", "...yyyyy...", "...yywyy...", "...yydyy...", "....ydy...."], "u_ribbon": ["kk.......kk", "kkkk...kkkk", "kwkkkkkkkwk", "kkkkpppkkkk", ".kkkpppkkk.", "..kk...kk..", ".kk.....kk.", "kk.......kk"],
	"s_wax": ["..yyyyyyy..", ".yywwyyyyo.", "yywyyyyyyoo", "yyyyoyyyyoo", "yyyyyyyyooo", ".ooooooooo."], "s_bells": ["nnnnnnnnnnn", ".y...y...y.", "yyy.yyy.yyy", "ywy.ywy.ywy", "ydy.ydy.ydy", ".y...y...y."],
	"balloon": ["..rrrr..", ".rwwrrr.", "rwwrrrrr", "rwrrrrrr", "rrrrrrrr", ".rrrrrr.", "..rrrr..", "...rr...", "...d....", "....d...", "...d...."], "starball": ["....yy....", "....yy....", "yyyyyyyyyy", ".yywwyyyy.", "..ywyyyy..", "..yyyyyy..", ".yyy..yyy.", ".yy....yy.", ".....d....", "....d....."], "bubbles": [".ii....iii.", "i..i..i...i", "i..i..i...i", ".ii....iii.", "....ii.....", "nn.nn......", "nnnnnnnnn..", ".nnn.....nn"],
	"wheels": ["...kk.....", "...kkk.yy.", "....kkyyy.", ".bbbbwyy..", "bbb.wwggg.", "....rr.gg.", "...rrr....", "...rrn....", ".....n....", ".....n....", ".....n...."], "train": [".s.........", "ss..yyyy...", "....rrrr...", "yy..rwwr...", "rr..rwwr...", "rrrrrrrr.bb", "yrrrrrrrdbb", "rrrrrrrr.bb", "dd.dd.dd.dd"],
	"stars": [".y.....k...", "yyy...kkk..", ".y.....k...", "....yy.....", "..yyyyyy...", "...ywwy....", "...yyyy..b.", "..yy..yybbb", ".........b."], "icelamps": ["...ii......", "..iiii.....", ".iiyyii....", ".iyyyyi.ii.", ".iywwyiiiii", ".iyyyyiyywi", ".iiiiiiyyyi", "..iiii.iii."], "birds": ["....rr.....", "...rrrr....", "..rrrrrr...", ".rrrrrrrr..", "..bbbbbb...", "..bbddbb.n.", "..bbddbbnnd", "..bbbbbboo.", "..nnnnnnnnn", "....nn....."],
	"swan": ["..iii......", ".idii......", "ooiii......", "...ii...ii.", "..iii.iiii.", "..iiiiiwii.", "..iiiwwwii.", "...iiiiii..", ".sssssssss."], "skylamp": ["..oooooo..", ".oyyyyyyo.", "oyywwwwyyo", "oyywwwwyyo", "oyyywwyyyo", ".oyyyyyyo.", ".ooyyyyoo.", "..onnnno..", "...rrrr..."], "salts": ["....t......", "...tt.b....", "..ttt.bb...", "..tgttbbt..", ".ttggtbtt..", ".tgyggttt..", ".tgyyyggt..", "..nnnnnnn..", ".nn.nnn.nn."],
	"posy": ["...kkk....", "..kkykk...", "...kkk....", "....g.....", "..ggg..g..", "....g.gg..", "....ggg...", "....g....."], "petals": [".kk....w...", "kkkk..ww...", ".kk......kk", "....kk..kkk", "...kkkk..k.", ".w..kk.....", "ww.....kk..", "......kkkk."], "roses": [".kk..ww.kk.", "kkkkwwwkkkk", ".kkgwwwgkk.", "..ggkkkgg..", "..gkkkkkg..", "..NNNNNNN..", "...NNNNN...", "...NNNNN..."],
	"globe": ["...iiiii...", "..iwiiiwi..", ".iwiiriiii.", ".iiirrrigi.", ".iirrrrrgi.", ".wwwnynwgw.", "..wwwwwww..", "...yyyyy...", "..nnnnnnn..", ".nnnnnnnnn."], "canes": ["..wrr......", ".r..rw.....", ".w...r..rrw", ".r...w.w..r", ".....r.r..w", ".....w....r", ".....r....w", ".....w....r", ".....r....w"],
	"cracker": ["...ddd...", "...ddd...", "...dyd...", "...ddd...", "...Nw....", "..wwwww..", ".yrrrrry.", ".rrryrrr.", ".rrryrrr.", "..ddddd..", "...w.w...", "...d.d..."], "deerloon": [".N.....N.", "NN.N.N.NN", ".NNN.NNN.", "...nnn...", ".nnnnnnn.", "nndnnndnn", ".nnnnnnn.", "..wwdww..", "..wwwww..", "....d....", "....d...."],
	"cone": ["...nn...", "..NnNn..", ".nNnNnN.", "NnNnNnNn", "nNnNnNnN", ".nNnNnN.", ".NnNnNn.", "..nNnN.."]}

static func pix(ci: CanvasItem, id: String, at: Vector2, u: float, col: Variant = Color.WHITE) -> void:
	var rows: Array = PIX[id]
	for y in rows.size(): for x in (rows[y] as String).length():
		var h := (rows[y] as String)[x]; if h == ".": continue
		var c: Color
		if h in "XZ": c = Color(Goods.BOW[(x + y) / 2 % 6] as String) if col is String and col == "rainbow" else ((Color("d9534a") if (x + y) / 2 % 2 else Color.WHITE) if col is String and col == "candy" else Color(col)); c = c.darkened(0.22) if h == "Z" else c
		else: c = Color(HUES[h] as String)
		ci.draw_rect(Rect2(at + Vector2(x, y) * u, Vector2(u, u)), c)
static func face(q: Array, p: Player, s := 60.0) -> Control:
	var c := Control.new(); c.custom_minimum_size = Vector2(s, s); c.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	c.draw.connect(func() -> void:
		if q[4] in ["hat", "coat", "scarf"]:
			var o := p.outfit.duplicate(); o[{"coat": 0, "scarf": 1, "hat": 2}[q[4]]] = q[5]; UI.portrait(c, o, Vector2(s / 2 - 7 * floorf(s / 20.0), s * 0.10), floorf(s / 20.0)); return
		var id: String = q[0] if PIX.has(q[0]) else q[4]; var rows: Array = PIX[id]; var u := floorf(s / 12.0); var col: Variant = Gear.FILMS[q[5]].box if q[4] == "film" else {"tune_lane": "f0903a", "tune_waltz": "5f86d1", "tune_lullaby": "8a5aa8"}.get(q[5], q[5]) if q[4] == "tune" else ([Color("5f86d1"), Color("e2a13a"), Color("c8553f"), Color("8a5aa8")][q[5]] if q[4] == "book" else q[5])
		pix(c, id, ((Vector2(s, s) - Vector2((rows[0] as String).length(), rows.size()) * u) / 2).round(), u, col))
	return c
static func purse(sz := 20) -> HBoxContainer:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 7); h.mouse_filter = Control.MOUSE_FILTER_IGNORE; var c := Control.new(); c.custom_minimum_size = Vector2(24, 24); c.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.size_flags_vertical = Control.SIZE_SHRINK_CENTER; c.draw.connect(func() -> void: pix(c, "cone", Vector2.ZERO, 3.0)); h.add_child(c)
	h.add_child(G.ui.label(str(G.goods.cones), sz, UI.INK, 700)); return h

static func open(id: String, at := "", said := "") -> void:
	if Grocer.has(id): Grocer.open(id, at, said); return
	if id == "film" and G.snap.cams.is_empty(): CamPage.first(open.bind(id)); return
	var ui := G.ui; var s: Array = Goods.SHOP[id]; var v := ui._open("shop", Control.PRESET_CENTER, Vector2.ZERO, 0); v.add_theme_constant_override("separation", 10)
	var top := HBoxContainer.new(); v.add_child(top); var t := ui.label(s[0], 31, UI.ROSE, 700); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(t); top.add_child(purse(24))
	v.add_child(ui.label("%s: \"%s\"" % [s[1], s[2][(G.days.n + 1 + absi(hash(id))) % 3]] if said == "" else said, 17, UI.MUTE.darkened(0.2) if said == "" else UI.PINE, 500))
	var g := GridContainer.new(); g.columns = 2; g.add_theme_constant_override("h_separation", 12); g.add_theme_constant_override("v_separation", 8); v.add_child(g); var first: Button
	for q: Array in Goods.of(id):
		var b := card(q, buy.bind(id, q[0])); g.add_child(b); if first == null or q[0] == at: first = b
	if id == "film": CamPage.counter(v, open.bind(id))
	if id == "pets": v.add_child(ui.button("Somebody to take home", G.pets.shop.bind(open.bind(id)), false, 20))
	var z := ui.button("Back to the street", G.main.resume, true); v.add_child(z); ui._back = G.main.resume; ui._focus(first)

static func state(q: Array) -> String:
	if not G.goods.has(q[0]): return ""
	if q[4] == "book": return "Read"
	var yes := G.goods.on(q, who); return {"hat": ["Yours", "Wearing"], "coat": ["Yours", "Wearing"], "scarf": ["Yours", "Wearing"], "decor": ["Put away", "At home"], "dog": ["Yours", "On Biscuit"], "film": ["Yours", "In the camera"], "tune": ["Yours", "Playing"]}.get(q[4], ["Yours", "In use"])[int(yes)]
static func card(q: Array, cb: Callable) -> Button:
	var ui := G.ui; var mine := G.goods.has(q[0]); var b := ui.button("", cb); b.custom_minimum_size = Vector2(408, 78); b.set_meta("item", q[0]); var h := HBoxContainer.new(); h.set_anchors_preset(Control.PRESET_FULL_RECT); h.offset_left = 14; h.offset_right = -18; h.mouse_filter = Control.MOUSE_FILTER_IGNORE; h.add_theme_constant_override("separation", 12); b.add_child(h)
	h.add_child(face(q, who)); var m := VBoxContainer.new(); m.mouse_filter = Control.MOUSE_FILTER_IGNORE; m.alignment = BoxContainer.ALIGNMENT_CENTER; m.size_flags_horizontal = Control.SIZE_EXPAND_FILL; m.add_theme_constant_override("separation", -4); h.add_child(m)
	m.add_child(ui.label(q[2], 18, UI.INK, 700)); var l := ui.label(q[6], 14, UI.MUTE.darkened(0.15), 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 226; m.add_child(l)
	if mine: h.add_child(ui.label(state(q), 15, UI.PINE, 700))
	else:
		var p := HBoxContainer.new(); p.mouse_filter = Control.MOUSE_FILTER_IGNORE; p.add_theme_constant_override("separation", 5); var c := Control.new(); c.custom_minimum_size = Vector2(16, 16); c.size_flags_vertical = Control.SIZE_SHRINK_CENTER; c.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.draw.connect(func() -> void: pix(c, "cone", Vector2.ZERO, 2.0)); p.add_child(c); p.add_child(ui.label(str(q[3]), 19, UI.INK if G.goods.cones >= q[3] else UI.MUTE, 700)); h.add_child(p)
	return b
static func buy(id: String, what: String) -> void:
	var q := Goods.item(what); var had := G.goods.has(what); var o := [""]; G.turn(who, func() -> void: o[0] = G.goods.take(what))
	if G.main.keepers.has(id) and not had and G.goods.has(what): G.main.keepers[id].joy = 2.5; G.main.keepers[id].wave = 1.6
	if q[4] == "book" and G.goods.has(what): read(q[5], open.bind(id, what)); return
	open(id, what, o[0])

static func read(i: int, back: Callable) -> void:
	var ui := G.ui; var v := ui._open("book", Control.PRESET_CENTER, Vector2.ZERO, 660); v.add_child(ui.label(Goods.BOOKS[i][0], 30, UI.ROSE, 700)); var l := ui.label(Goods.BOOKS[i][1], 18, UI.INK, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 660; v.add_child(l)
	var b := ui.button("Close the book", back, true); v.add_child(b); ui._back = back; ui._focus(b)

## Everything you have brought home, on one page.
static func things(back: Callable, at := "", said := "") -> void:
	var ui := G.ui; if who == null or not who in G.players: who = G.players[0]
	var v := ui._open("things", Control.PRESET_CENTER, Vector2.ZERO, 640); var top := HBoxContainer.new(); v.add_child(top); var t := ui.label("Your things", 32, UI.ROSE, 700); t.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(t); top.add_child(purse(24))
	var mine := (Goods.LIST + Goods.SANTA).filter(func(q: Array) -> bool: return G.goods.has(q[0])); var line := ui.label(said if said != "" else ("Nothing yet. Follow the lamps past the pines to Lantern Lane." if mine.is_empty() else "Pick something to put it on, or away."), 17, UI.MUTE.darkened(0.2) if said == "" else UI.PINE, 500); v.add_child(line)
	if G.party.together() and Desk.now == null: v.add_child(ui.button("Clothes and sweets for %s" % who.kname, func() -> void: who = G.players[(who.seat + 1) % G.players.size()]; things(back), false, 17))
	var g := GridContainer.new(); g.columns = 9; g.add_theme_constant_override("h_separation", 6); g.add_theme_constant_override("v_separation", 6); v.add_child(g); var first: Button
	for q: Array in mine:
		var b := ui.button("", func() -> void:
			if q[4] == "book": read(q[5], things.bind(back, q[0])); return
			G.goods.put_on(q, who, not G.goods.on(q, who)); things(back, q[0], "%s: %s." % [q[2], state(q).to_lower()]))
		b.custom_minimum_size = Vector2(64, 64); b.set_meta("item", q[0]); for n: String in ["normal", "hover"]: b.add_theme_stylebox_override(n, UI.sb(UI.PAPER if n == "normal" else Color("ffe9c9"), 14, 4, 3, UI.PINE if q[4] != "book" and G.goods.on(q, who) else Color(0, 0, 0, 0)))
		var f := face(q, who, 48.0); f.position = Vector2(8, 8); f.size = Vector2(48, 48); b.add_child(f); g.add_child(b); var tell := func() -> void: line.text = "%s: %s. %s" % [q[2], state(q).to_lower(), q[6]]; line.add_theme_color_override("font_color", UI.INK)
		b.focus_entered.connect(tell); b.mouse_entered.connect(tell); if q[0] == at: first = b
	var z := ui.button("Back", back, true); v.add_child(z); ui._back = back; ui._focus(first if first else z)
