class_name HarbourFolk
extends Node3D
## Who lives in the harbour town. Marit the pelican keeps the fish board, Anker the walrus cooks, Tove the goose looks after the light, Captain Ida the
## badger has the ferry, and Nils, who is seven, counts crabs. Each has a day of their own, by the clock, and walks it on the town's own ways
## (Harbour.routes). When a train is coming, one of them goes up to the platform and says hello to whoever gets off.
##
## They only say what is so: TALK holds the sentences, and `so` in _talks() says when each of them is true. Whom you have met is kept in G.places.been.
## It sits in the Place as things.folk, and everything in it is measured in the world's metres.

## name, colour of the name, how their voice sounds, metres a second
const WHO := {"marit": ["Marit", "3f6f9c", 1.05, 1.15], "anker": ["Anker", "9c5a44", 0.62, 0.95], "tove": ["Tove", "b9862e", 0.95, 1.15], "ida": ["Captain Ida", "34496d", 0.78, 1.25], "nils": ["Nils", "e2b53c", 1.38, 1.9]}
## Where they stand: x, z, and which way they look. None of it is a spot where you would want to stand.
const PLACE := {
	"board": [6.4, 0.25, PI], "potatoes": [11.3, 3.2, 0.25], "kitchen": [-4.1, 7.6, 0.15], "band": [-20.2, 1.0, PI], "lime": [-5.0, 29.4, 2.4], "lamp": [38.0, -45.7, 2.7], "view": [49.4, 6.9, -0.35], "tea": [12.0, 20.2, 0.2], "ferry": [-23.4, -11.6, -PI / 2], "lookout": [-23.6, 25.9, 3.6],
	"chowder": [-6.9, 7.4, 2.9], "buns": [-21.0, 18.0, 0.1], "crabs": [-43.6, -7.2, 0.4], "crabs2": [-50.0, -8.4, -0.5], "pools": [-56.0, -10.8, 1.0], "swings": [42.9, 22.4, -1.9], "castle": [-44.6, -4.0, -1.0], "run": [1.2, 3.0, 0.2], "platform": [2.5, 50.3, PI / 2],
	"home marit": [-18.2, 30.9, PI], "home anker": [-6.2, 7.7, PI], "home tove": [44.4, -47.1, PI], "home ida": [20.3, 6.4, PI], "home nils": [-7.5, 20.2, PI]}
## The day by the clock: from which hour on, and where.
const DAY := {
	"marit": [[7.0, "chowder"], [8.5, "board"], [18.0, "lime"], [21.0, "home"]], "anker": [[6.5, "potatoes"], [10.0, "kitchen"], [19.0, "band"], [22.0, "home"]], "tove": [[7.0, "home"], [10.0, "tea"], [13.0, "view"], [16.5, "lamp"]],
	"ida": [[7.0, "ferry"], [12.0, "chowder"], [13.0, "ferry"], [18.0, "lookout"], [21.5, "home"]], "nils": [[8.0, "buns"], [9.5, "crabs"], [11.0, "castle"], [12.0, "crabs2"], [13.5, "swings"], [15.0, "pools"], [17.0, "crabs"], [18.5, "run"], [20.0, "home"]]}
## Ways only they need: along the pier, to the telescope on Top Street, into the bandstand, and to three front doors.
const ALSO := [[Vector2(-22.5, 4.7), Vector2(-23.7, -0.6), Vector2(-23.7, -25.4)], [Vector2(-10.6, 28.5), Vector2(-17.0, 28.4), Vector2(-23.6, 27.2), Vector2(-23.6, 26.2)], [Vector2(-17.0, 28.4), Vector2(-18.2, 30.6)], [Vector2(17.2, 2.9), Vector2(18.65, 3.3), Vector2(18.75, 4.9), Vector2(20.2, 5.9)], [Vector2(-20.0, 4.6), Vector2(-20.2, 1.3)], [Vector2(37.2, -41.4), Vector2(39.6, -44.6), Vector2(44.2, -46.7)]]
const SEES := 46.0; const NEAR := 1.95; const STAIRS := 29      # further away than this nobody is drawn; close enough to talk; from the water to the station

var pl: Place; var all := {}; var ways := AStar3D.new(); var ready_ok := false
var chats := {}                  # player -> {one, lines, k, t}
var _greeted := {}; var _hush := 0.0; var _hosts := {}; var _host := ""; var _host_t := 0.0; var _there := {}; var _told := {}; var _new: Array[Player] = []; var _wait := 0.0

static func begin(place: Place) -> void: var f := HarbourFolk.new(); f.name = "Folk"; f.pl = place; f.top_level = true; place.things.folk = f; place.add_child(f); f._settle()
func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE
func _exit_tree() -> void: for o: Variant in all.values(): if G.ui and G.ui.bubbles.has(o): G.ui.bubbles[o].p.queue_free(); G.ui.bubbles.erase(o)      # nobody finishes a sentence in a town that has been put away
## Whom you have met, and what they have told you already: kept with the places you have been to, so an older save simply has met nobody.
func book() -> Dictionary: return G.places.been.get_or_add("harbour folk", {})

func _settle() -> void:
	await _map(); if not is_inside_tree(): return
	MK.soon(func() -> void: for id: String in WHO: if id != "nils": var n := Neighbour.new(); n.folk = self; all[id] = n; n.be_(id); add_child(n))
	var k := Small.new(); k.folk = self; k.id = "nils"; k.kname = "Nils"; k.size = 0.82; add_child(k); all.nils = k
	k.dress({"coat": Color("f0c63e"), "scarf": Color("c8433f"), "skin": 0, "hair": Color("d8a95a"), "hair_style": 1, "hat": 3, "hat_col": Color("3f6f9c"), "mitt": Color("c8433f"), "pants": Color("3c4f78"), "boots": Color("c8433f"), "pitch": 1.38}, true); k.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON
	for id: String in all: all[id].round_ = Round.new(self, id); _put(id, _now(id))
	for p in G.players: _there[p] = Places.there(p)
	ready_ok = true
## Every way in town as one net: points a step and a half apart, tied to the next one, and to those of other ways close by.
func _map() -> void:
	var at := []; var R: Dictionary = Harbour.routes().duplicate(); for i in ALSO.size(): R[str(i)] = Harbour._up(ALSO[i])
	for n: String in R:
		var l: PackedVector3Array = R[n]; var was := -1
		for i in l.size() - 1:
			var m := maxi(1, roundi(l[i].distance_to(l[i + 1]) / 1.5))
			for s in m + int(i == l.size() - 2):
				var q := l[i].lerp(l[i + 1], float(s) / m); var id := at.size(); at.append(q); ways.add_point(id, q); if was >= 0: ways.connect_points(was, id)
				was = id
	var sq := {}; for i in at.size(): sq.get_or_add(Vector2i(floori(at[i].x / 2.0), floori(at[i].z / 2.0)), []).append(i)
	for i in at.size():
		for dx in range(-1, 2): for dz in range(-1, 2): for j: int in sq.get(Vector2i(floori(at[i].x / 2.0) + dx, floori(at[i].z / 2.0) + dz), []): if j > i and at[i].distance_to(at[j]) < 1.7 and not ways.are_points_connected(i, j) and _clear(at[i], at[j]): ways.connect_points(i, j)
		if i % 24 == 23: await get_tree().process_frame; if not is_inside_tree(): return      # a little in every picture
## Nothing between two places that one of them would bump into?
func _clear(a: Vector3, b: Vector3) -> bool:
	var was := pl.dyn; pl.dyn = []; var n := ceili(a.distance_to(b) / 0.3); var ok := true
	for i in range(1, n + 1): var q := pl.O + a.lerp(b, float(i) / n); if G.flat(pl.push_out(q, 0.25) - q).length() > 0.06: ok = false; break
	pl.dyn = was; return ok
func _near(p: Vector3) -> int: # the nearest point of the net that can be reached in a straight line
	var l := Array(ways.get_point_ids()).map(func(i: int) -> Array: return [ways.get_point_position(i).distance_squared_to(p), i]); l.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for q: Array in l.slice(0, 14): if _clear(p, ways.get_point_position(q[1])): return q[1]
	return l[0][1]
func way(from: Vector3, to: Vector3) -> PackedVector3Array: var o := ways.get_point_path(_near(from), _near(to)); o.append(to); return o

# ---------------------------------------------------------------- where somebody is at this hour
static func spot(n: String, id := "") -> Array: return PLACE[n if n != "home" else "home " + id]
func _now(id: String) -> String:
	if id == _host: return "platform"
	var h := Station.hour(); var o: String = DAY[id][-1][1]; for q: Array in DAY[id]: if h >= q[0]: o = q[1]
	return o
func _at(n: String, id: String) -> Vector3: var s := spot(n, id); return Harbour.at(s[0], s[1])
## Nobody is looking: they are simply there.
func _put(id: String, n: String) -> void:
	var o: Node3D = all[id]; var r: Round = o.round_; r.to = n; r.way.clear(); r.k = 0; r.here = true; o.position = pl.O + _at(n, id); o.set("yaw", spot(n, id)[2] + PI); o.rotation.y = o.get("yaw"); r.inside = n == "home"; o.reset_physics_interpolation()
func seen(at: Vector3) -> bool: return G.eye_far(at) < SEES

# ---------------------------------------------------------------- every picture
func _process(dt: float) -> void:
	if not ready_ok or G.main.state != "play": return
	_hush = maxf(0.0, _hush - dt); _wait -= dt
	if _wait < 0.0: _wait = 0.5; _meet_train(0.5); _rounds()
	_arrivals(); _talking(dt); if _hush <= 0.0: _hello()
func _rounds() -> void: # time to go somewhere else?
	for id: String in all:
		var o: Node3D = all[id]; var r: Round = o.round_; var n := _now(id); if chats.values().any(func(c: Dictionary) -> bool: return c.one == o): continue
		if n != r.to:
			if not seen(o.position) and not seen(pl.O + _at(n, id)): _put(id, n)      # no eye on the one place nor on the other
			else: r.go(n, o.position - pl.O)
		o.visible = not r.inside and seen(o.position)
## Somebody is always there when the train comes in: whoever has the time, and never the same one twice running.
func _meet_train(dt: float) -> void:
	var coming: bool = G.line != null and G.line.act == "go" and G.line.at == 0
	if coming and _host == "":
		var h := Station.hour(); var l := ["ida", "nils", "marit", "anker"].filter(func(id: String) -> bool: return id != _hosts.get("last", "") and (id == "ida" or h > 8.0 and h < 19.5)); _host = l[(G.line.rides + G.days.n) % l.size()] if not l.is_empty() else "tove"; _hosts.last = _host; _host_t = 30.0
	elif not coming and _host != "": _host_t -= dt; if _host_t < 0.0: _host = ""
func _arrivals() -> void:
	for p: Variant in _there.keys(): if not is_instance_valid(p) or not p in G.players: _there.erase(p)
	for p in G.players:
		var now := Places.there(p); if now and not _there.get(p, false): _new.append(p); _host_t = maxf(_host_t, 16.0)
		_there[p] = now
	if _new.is_empty(): return
	_new.assign(_new.filter(func(p: Variant) -> bool: return is_instance_valid(p) and p in G.players and Places.there(p))); if _host == "" or _new.is_empty(): _new.clear(); return
	var o: Node3D = all[_host]; if o.round_.to != "platform" or not o.round_.here: if not o.visible or G.eye_far(o.position) > 20.0: _put(_host, "platform"); o.visible = true
	if _new.all(func(p: Player) -> bool: return p.position.distance_to(o.position) < 9.0): _say(o, _welcome(_new.size()), _new[0]); book().get_or_add("met", {})[_host] = G.days.n; _greeted[o] = 70.0; o.wave = 2.4; _new.clear()
func _welcome(n: int) -> String:
	var b := book(); var been := int(b.get("came", 0)); b.came = been + 1; var who: String = _host; var dark := G.world.night > 0.6; var many := "" if n < 2 else "%s of you! " % Friends._cap(Friends._count(n))
	if dark: return many + "Welcome. It's late, so mind the stairs. There are twenty-nine down to the water."
	if been == 0: return many + ("Hello! I'm %s. Go straight through the arch. You'll see why." % WHO[who][0])
	return many + (["Welcome back. Straight through the arch, as always.", "There you are! The sea is where you left it.", "Hello again! I heard the whistle from down there."][been % 3] if who != "nils" else ["I ran all the way up! Twenty-nine stairs!", "You're back! I knew it was you. I said so."][been % 2])

# ---------------------------------------------------------------- talking
func _say(o: Node3D, s: String, p: Player) -> void:
	_hush = 5.0; G.ui.say(o, s, Friends.stay(s) + 0.4); Said.keep(o.kname, s); G.sfx.play("hum", o.position, -10.0, WHO[o.id][2]); o.look_to(p); if o.wave <= 0.0: o.wave = 0.9
func _hello() -> void:
	for o: Variant in _greeted.keys(): _greeted[o] -= get_process_delta_time(); if _greeted[o] < 0.0: _greeted.erase(o)
	if not chats.is_empty() or G.ui.bubbles.keys().any(func(k: Variant) -> bool: return k in all.values()): return
	for id: String in all:
		var o: Node3D = all[id]; if not o.visible or _greeted.has(o): continue
		for p in G.players:
			if not Places.there(p) or p.in_fight or G.fish.at(p) or p.position.distance_to(o.position) > 4.2: continue
			_greeted[o] = randf_range(70.0, 110.0); _say(o, _greeting(id), p); return
func met(id: String) -> bool: return (book().get("met", {}) as Dictionary).has(id)
func _greeting(id: String) -> String:
	if not met(id): book().get_or_add("met", {})[id] = G.days.n; return FIRST[id]
	var l: Array = (HELLO[id] as Array).filter(func(q: Array) -> bool: return _so(q[0])); return l[(G.days.n + int(Station.hour())) % l.size()][1]
func _so(when: String) -> bool:
	var h := Station.hour(); match when:
		"morning": return h >= 5.0 and h < 11.0
		"day": return h >= 11.0 and h < 17.5
		"evening": return h >= 17.5 and h < 22.0
		"night": return h >= 22.0 or h < 5.0
	return true
## Somebody close enough to talk to, and not busy with one of the others.
func close(p: Player) -> Node3D:
	var b: Node3D = null; for o: Node3D in all.values(): if o.visible and p.position.distance_to(o.position) < NEAR and (b == null or p.position.distance_to(o.position) < p.position.distance_to(b.position)) and not chats.keys().any(func(q: Player) -> bool: return q != p and chats[q].one == o): b = o
	return b
static func offer(place: Place, p: Player) -> Array:
	var f: HarbourFolk = place.things.get("folk"); if f == null or not f.ready_ok or p.mode != "free": return []
	if f.chats.has(p): var c: Dictionary = f.chats[p]; return ["interact", "Go on", f._next.bind(p)] if c.k < c.lines.size() - 1 else (["interact", "All right", f._end.bind(p)] if int(G.cfg.talk) == 3 else [])
	var o := f.close(p); return ["interact", "Talk to %s" % o.kname, f.talk.bind(p, o)] if o else []
func talk(p: Player, o: Node3D) -> void:
	var l := _pick(o.id, p); if not met(o.id): book().get_or_add("met", {})[o.id] = G.days.n; l = [FIRST[o.id]] + l
	o.round_.stop(); _greeted[o] = 90.0; chats[p] = {"one": o, "lines": l, "k": -1, "t": 0.0}; if o is Kid: p.swing_to(o)
	_next(p)
func _next(p: Player) -> void:
	var c: Dictionary = chats[p]; c.k += 1; if c.k >= c.lines.size(): _end(p); return
	c.t = Friends.stay(c.lines[c.k]); _say(c.one, c.lines[c.k], p)
func _end(p: Player) -> void:
	var c: Dictionary = chats[p]; if int(G.cfg.talk) == 3 and G.ui.bubbles.has(c.one): G.ui.bubbles[c.one].t = minf(G.ui.bubbles[c.one].t, 0.5)
	chats.erase(p)
func _talking(dt: float) -> void:
	for p: Variant in chats.keys():
		if not is_instance_valid(p) or not p in G.players or not Places.there(p) or (p as Player).position.distance_to(chats[p].one.position) > 4.5 or (p as Player).mode != "free": chats.erase(p); continue
		var c: Dictionary = chats[p]; c.one.look_to(p); c.t -= dt; if c.t < 0.0 and int(G.cfg.talk) != 3: _next(p)
## The next thing they have to say that is true just now and that they have not told you yet; when everything has been said, from the beginning.
func _pick(id: String, p: Player) -> Array:
	var l := _talks(id, p); var had: Dictionary = _told.get_or_add(id, {}); var left := l.filter(func(q: Array) -> bool: return not had.has(q[0])); if left.is_empty(): had.clear(); left = l
	had[left[0][0]] = true; return (left[0] as Array).slice(1)

const FIRST := {
	"marit": "Hello. I'm Marit. I keep the fish board. Don't mind the beak, it's mostly empty.", "anker": "Anker. I cook. Well, I stir.", "tove": "I'm Tove. I look after the light. Mostly it looks after itself.",
	"ida": "Captain Ida. The boat's called Ida as well. It saves paint.", "nils": "I'm Nils! I count the crabs. Somebody has to."}
const HELLO := {
	"marit": [["morning", "Morning. You're up with the gulls."], ["day", "Afternoon. Mind the nets."], ["evening", "Evening. That's the board done for today."], ["", "Hello, you."]],
	"anker": [["morning", "Morning. It's all potatoes until ten."], ["day", "Hello. Smell that? That's the thyme."], ["evening", "Evening. I'm off to hum a bit."], ["", "Hm! Hello."]],
	"tove": [["day", "Good day. Well, it's nearly night for me."], ["evening", "Evening. This is when I start."], ["night", "You're up late. So am I. I've got a reason."], ["", "Hello there."]],
	"ida": [["morning", "Morning! Fine day for standing on a pier."], ["day", "Ahoy. I'm allowed to say that."], ["evening", "Evening. Best view in town, up here or down there."], ["", "Hello, hello."]],
	"nils": [["morning", "Hi! I've had two buns!"], ["day", "Hi! Ssh. I'm counting."], ["evening", "Hi! I'm not tired. At all."], ["", "Hi!"]]}
## Everything one of them could say at this moment: [which, sentence, sentence...]. Numbers are counted, not remembered.
func _talks(id: String, p: Player) -> Array:
	var o: Node3D = all[id]; var at: String = o.round_.to if o.round_.here else ""; var dark: bool = G.world.night > 0.3; var l := []
	var here := G.players.filter(func(q: Player) -> bool: return Places.there(q)).size(); var life: SeaLife = pl.things.get("life"); var live: HarbourLive = pl.things.get("live")
	match id:
		"marit":
			var sea: Array = Fish.living("sea"); var known := sea.filter(func(k: String) -> bool: return G.fish.seen.has(k)); var left := sea.size() - known.size()
			if at == "board": l.append(["draw", "See the board behind me? Six fish. I drew them myself.", "They held still longer than you'd think."])
			if known.is_empty(): l.append(["none", "You haven't met a fish out here yet.", "You can throw a line in from the quay, the mole, the pier, or the rocks by the lighthouse."])
			else: l.append(["met", "You've met %s %s of fish in this sea so far." % [Friends._count(known.size()), "kind" if known.size() == 1 else "kinds"], "And %s %s never heard of you." % [Friends._count(left), "has" if left == 1 else "have"] if left > 0 else "That's all of them. I'd have to draw a bigger board."])
			if not known.is_empty(): var top: String = known.reduce(func(a: String, b: String) -> String: return a if float(G.fish.seen[a].cm) >= float(G.fish.seen[b].cm) else b); l.append(["top", "The longest from this sea is %s. %s." % [Fish.a(top), Fish.long(float(G.fish.seen[top].cm))], "I had to start the drawing on the next page." if float(G.fish.seen[top].cm) > 45.0 else "I drew it life-size. It didn't take long."])
			if at == "board": l.append(["rosie", "The red boat behind the stalls is Rosie.", "Ten and a half metres, and she creaks in every one."])
			l.append(["stalls", "Three stalls. Red's mine, with the scales. Blue is for vegetables.", "The last one has rain hats. They go faster than the vegetables."]); l.append(["bench", "There are two benches by the water.", "One of them is for waiting, and the other one is for not waiting. I forget which."]); l.append(["home", "I live up on Top Street, under the straw roof next to the boat.", "It's dry, and it tickles."])
		"anker":
			l.append(["pot", "My chowder is potatoes and corn. I know too many fish to put one in."]); l.append(["feet", "There's a room over the stairs, next to the tackle shop.", "You can hear everybody's feet through the floor. I know yours by now."]); l.append(["clock", "It's %s. I go by the clock on the quay." % Station.oclock(), "All the clocks in town agree. It took a while."])
			l.append(["band", "When the pot's empty I go over to the bandstand and hum.", "Eight posts, and every one of them has heard it."]); if here > 1: l.append(["many", "%s of you. I'd need the big pot." % Friends._cap(Friends._count(here))]); l.append(["houses", "Sixteen houses, and no two of them straight. They lean on each other. So do we."])
		"tove":
			l.append(["nine", "The lamp goes round once in nine seconds.", "I've counted it more often than sheep."]); l.append(["tall", "Sixteen and a half metres, from the rock to the brass whale on top."]); l.append(["bench", "There's a bench behind my house, looking straight out to sea.", "You can't see it until you've found it."])
			l.append(["lit", "It's lit now. Stand on the quay, and it goes right over you."] if dark else ["off", "The light's off. The sun's doing it at the moment."]); l.append(["bed", "I go to bed at seven. In the morning.", "Then I have my breakfast tea at ten, up in Middle Street."])
			if life and life.whale: l.append(["whale", "Sometimes there's a whale, far out. You see the breath first, like somebody's kettle.", "If you wave, it doesn't mind."])
		"ida":
			if live and live.of.has("ferry") and not live._taken.has(live.of.ferry[0]): l.append(["ida", "Twelve metres, a red funnel, and a seat for everybody.", "She's tied up just now. So I stand next to her."])
			l.append(["buoys", "There are two buoys out there. One red, one green.", "You go out between them, and you come home between them. That's sailing."]); l.append(["sails", "Three sailing boats in the basin, and one of them has its sail rolled up.", "That one's had lunch."]); l.append(["train", "When a train comes in, one of us goes up to say hello.", "Nobody should get off a train and have nobody there."])
			if life and not life.pod.is_empty(): l.append(["dolphins", "%s dolphins live in the bay." % Friends._cap(Friends._count(life.pod.size())), "They have a timetable. They won't tell me what it is."])
			l.append(["slip", "The ramp by the bandstand's for boats, really. The seals haven't been told."])
		"nils":
			var n := life.all.filter(func(a: Animal) -> bool: return a is Crab).size() if life else 0
			if n > 0: l.append(["crabs", "%s crabs! I counted twice." % Friends._cap(Friends._count(n)), "One of them counted back."])
			l.append(["pools", "There are three pools in the rocks, at the end of the beach.", "If you stand really, really still, there's sky in them."]); l.append(["garden", "Do you know the secret garden? It's at the end of Top Street. Green door.", "It's not that secret. I've told everybody."]); l.append(["boat", "One house has a boat for a roof! Upside down!", "On purpose!"])
			l.append(["stairs", "It's twenty-nine stairs from the water to the station. I can do it in one breath.", "Nearly."]); l.append(["whale", "There's a whale in the park, and it's a hedge."]); l.append(["bottle", "There's a bottle in the rocks by the pools. With a note in it!", "I'm not opening it. Then it'd be over."])
	return l

# ---------------------------------------------------------------- how they get about
## One person's way through the day.
class Round:
	var folk: HarbourFolk; var id := ""; var to := ""; var way := PackedVector3Array(); var k := 0; var here := true; var inside := false; var _stuck := 0.0; var _last := Vector3.INF; var _side := 1.0; var still := 0.0
	func _init(f: HarbourFolk, who: String) -> void: folk = f; id = who
	func go(n: String, from: Vector3) -> void: to = n; way = folk.way(from, folk._at(n, id)); k = 0; here = false; inside = false; _stuck = 0.0
	func stop() -> void: still = 1.2
	## Which way now? `at` in the world. Nothing when they are there, or wait for somebody to pass.
	func next(at: Vector3, dt: float) -> Vector3:
		still = maxf(0.0, still - dt); if here or still > 0.0 or folk.chats.values().any(func(c: Dictionary) -> bool: return c.one.round_ == self): return Vector3.ZERO
		while k < way.size() and G.flat(folk.pl.O + way[k] - at).length() < (0.5 if k < way.size() - 1 else 0.12): k += 1
		if k >= way.size(): here = true; inside = to == "home"; return Vector3.ZERO
		var d := G.flat(folk.pl.O + way[k] - at).normalized(); _stuck = _stuck + dt if at.distance_to(_last) < 0.2 * dt else maxf(0.0, _stuck - dt * 2.0); _last = at
		if _stuck > 0.4: d = d.rotated(Vector3.UP, _side * 1.2); if _stuck > 2.5: _side = -_side; _stuck = 0.4
		for p in G.players: var q := G.flat(p.position - at); if q.length() < 0.8 and q.normalized().dot(d) > 0.4: d = d.rotated(Vector3.UP, 1.1 if q.cross(d).y > 0.0 else -1.1)      # round you, not through you
		return d
	func looks() -> float: return HarbourFolk.spot(to, id)[2] + PI

## Somebody with feathers or fur, and feet. Made like the keepers in Lantern Lane.
class Neighbour extends Keeper:
	var folk: HarbourFolk; var round_: Round; var feet: Array[Node3D] = []; var _step := 0.0; var _go := 0.0; var _eye: Player; var _eye_t := 0.0; var _solid := {}; var _note := 2.0
	func look_to(p: Player) -> void: _eye = p; _eye_t = 1.5
	func _foot(m: MK, x: float) -> void: var f := Node3D.new(); f.position = Vector3(x, 0, 0); add_child(f); feet.append(f); f.add_child(m.cubes(0.03, G.lined(0.9), true, true))
	func be_(who: String) -> void:
		id = who; kname = WHO[who][0]; look = {"coat": Color(WHO[who][1] as String)}; var m := G.lined(0.9); var V := 0.03; var dk := Color("2c2230"); var gold := Color("f0c050"); var bill := Color("ef9a3c"); var b := MK.new(); var h := MK.new(); var ez := -0.20; var ex := 0.085; var ey := 0.04; var hy := 0.86; var w := MK.new(); var ax := 0.24; var coat: Color = look.coat
		body = Node3D.new(); add_child(body)
		match who:
			"marit":
				var f := Color("f4f1ea"); b.of(MK.FUR).lathe([Vector2(0.001, 0.08), Vector2(0.20, 0.09), Vector2(0.29, 0.24), Vector2(0.27, 0.45), Vector2(0.16, 0.66), Vector2(0.001, 0.70)], Transform3D(), f, 16).ball(Vector3(0, 0.20, 0.27), Vector3(0.10, 0.07, 0.14), f.darkened(0.08), 9)
				b.of(MK.CLOTH); for i in 7: var x := -0.18 + i * 0.06; HouseBuild._b(b, x - 0.03, x + 0.03, 0.12, 0.44, -0.33 + absf(x) * 0.35, -0.27 + absf(x) * 0.35, coat if i % 2 == 0 else Color("f6efe2"), 0.0)
				b.torus(Vector3(0, 0.46, -0.01), 0.245, 0.022, coat, 18, 6).of(MK.FUR).cyl(Vector3(0, 0.62, 0), Vector3(0, 0.90, -0.03), 0.105, 0.085, f, 11); hy = 0.94; ez = -0.135; ex = 0.10
				h.of(MK.FUR).ball(Vector3.ZERO, Vector3(0.155, 0.145, 0.165), f, 15).of(MK.GLAZE).ball(Vector3(0, -0.10, -0.33), Vector3(0.062, 0.085, 0.19), Color("f6c268"), 12).cyl(Vector3(0, -0.005, -0.12), Vector3(0, -0.085, -0.56), 0.060, 0.030, bill, 9).ball(Vector3(0, -0.10, -0.565), Vector3(0.032, 0.045, 0.026), bill.darkened(0.15), 7)
				h.of(MK.CLOTH).ball(Vector3(0, 0.055, 0.03), Vector3(0.175, 0.135, 0.165), coat, 14); for i in 14: var a := i * 2.4; var y := 0.08 + 0.10 * (i / 14.0); h.ball(Vector3(cos(a) * 0.16 * sqrt(1.0 - i / 15.0), 0.055 + y * 0.8, 0.03 + sin(a) * 0.15 * sqrt(1.0 - i / 15.0)), Vector3.ONE * 0.018, Color("f6efe2"), 5)
				h.ball(Vector3(0, -0.02, 0.20), Vector3(0.08, 0.05, 0.05), coat, 8); w.of(MK.FUR).ball(Vector3(0, -0.17, 0.0), Vector3(0.055, 0.20, 0.12), f.darkened(0.03), 11).ball(Vector3(0, -0.34, 0.02), Vector3(0.04, 0.07, 0.08), Color("4a4a55"), 9)
				for x: float in [-0.11, 0.11]: _foot(MK.new().of(MK.LEATHER).ball(Vector3(0, 0.025, -0.07), Vector3(0.085, 0.025, 0.12), bill, 9).cyl(Vector3(0, 0.02, 0.0), Vector3(0, 0.14, 0.0), 0.03, 0.03, bill, 7), x)
			"anker":
				var f := Color("93694f"); var pale := Color("d9b795"); b.of(MK.FUR).lathe([Vector2(0.001, 0.06), Vector2(0.30, 0.07), Vector2(0.38, 0.24), Vector2(0.35, 0.50), Vector2(0.24, 0.74), Vector2(0.001, 0.80)], Transform3D(), f, 18)
				b.of(MK.CLOTH).ball(Vector3(0, 0.34, -0.09), Vector3(0.315, 0.31, 0.31), Color("fbf6ec"), 18).torus(Vector3(0, 0.50, 0), 0.345, 0.022, Color("fbf6ec"), 20, 6); HouseBuild._b(b, -0.12, 0.12, 0.24, 0.36, -0.425, -0.38, Color("efe4d0"), 0.0); hy = 0.97; ax = 0.34; ez = -0.225; ex = 0.095; ey = 0.065
				h.of(MK.FUR).ball(Vector3.ZERO, Vector3(0.265, 0.235, 0.245), f, 18); for q: float in [-1.0, 1.0]: h.of(MK.FUR).ball(Vector3(q * 0.082, -0.065, -0.215), Vector3(0.105, 0.085, 0.085), pale, 12).of(MK.PLAIN).cyl(Vector3(q * 0.070, -0.11, -0.245), Vector3(q * 0.060, -0.34, -0.25), 0.028, 0.014, Color("fff6e2"), 7)
				for q: float in [-1.0, 1.0]: for i in 3: h.of(MK.PLAIN).cyl(Vector3(q * 0.14, -0.05 - i * 0.035, -0.25), Vector3(q * 0.25, -0.04 - i * 0.06, -0.25), 0.010, 0.006, Color("f4ead8"), 4)
				h.of(MK.LEATHER).ball(Vector3(0, 0.0, -0.285), Vector3(0.055, 0.036, 0.03), dk, 9).of(MK.CLOTH).lathe([Vector2(0.18, 0.17), Vector2(0.18, 0.27), Vector2(0.25, 0.38), Vector2(0.20, 0.49), Vector2(0.001, 0.51)], Transform3D(), Color("fffaf0"), 14, 0, 0, 7, 0.10)
				w.of(MK.FUR).ball(Vector3(0, -0.15, -0.02), Vector3(0.075, 0.19, 0.085), f.darkened(0.05), 11).ball(Vector3(0, -0.32, -0.04), Vector3(0.065, 0.055, 0.095), f.darkened(0.16), 9); for x: float in [-0.15, 0.15]: _foot(MK.new().of(MK.LEATHER).ball(Vector3(0, 0.035, -0.08), Vector3(0.115, 0.04, 0.16), f.darkened(0.22), 10), x)
			"tove":
				var f := Color("e9e7e2"); var oil := Color("f2c13a"); b.of(MK.FUR).lathe([Vector2(0.001, 0.10), Vector2(0.17, 0.11), Vector2(0.24, 0.26), Vector2(0.20, 0.48), Vector2(0.10, 0.66), Vector2(0.001, 0.70)], Transform3D(), f, 15).of(MK.LEATHER).lathe([Vector2(0.285, 0.12), Vector2(0.27, 0.30), Vector2(0.215, 0.50), Vector2(0.125, 0.64), Vector2(0.10, 0.66)], Transform3D(), oil, 17)
				b.of(MK.BRASS); for i in 4: b.ball(Vector3(0, 0.20 + i * 0.11, -0.285 + i * 0.028 + 0.03 * float(i == 3)), Vector3.ONE * 0.022, gold, 6, 0.1)
				b.of(MK.FUR).cyl(Vector3(0, 0.62, 0), Vector3(0, 1.06, -0.03), 0.080, 0.065, f, 10).ball(Vector3(0, 0.18, 0.25), Vector3(0.07, 0.05, 0.12), f, 8); hy = 1.10; ez = -0.105; ex = 0.075; ey = 0.03
				h.of(MK.FUR).ball(Vector3.ZERO, Vector3(0.120, 0.112, 0.135), f, 14).of(MK.GLAZE).cyl(Vector3(0, -0.02, -0.10), Vector3(0, -0.045, -0.27), 0.055, 0.032, bill, 9).of(MK.LEATHER).lathe([Vector2(0.235, 0.055), Vector2(0.15, 0.075), Vector2(0.13, 0.13), Vector2(0.075, 0.18), Vector2(0.001, 0.19)], Transform3D(Basis(Vector3.RIGHT, 0.14), Vector3(0, 0, 0.01)), oil, 17).ball(Vector3(0, 0.03, 0.17), Vector3(0.12, 0.025, 0.11), oil.darkened(0.06), 9)
				w.of(MK.LEATHER).ball(Vector3(0, -0.13, 0.0), Vector3(0.060, 0.17, 0.095), oil.darkened(0.05), 11).of(MK.FUR).ball(Vector3(0, -0.29, 0.01), Vector3(0.04, 0.08, 0.07), f.darkened(0.1), 9); ax = 0.22
				for x: float in [-0.09, 0.09]: _foot(MK.new().of(MK.LEATHER).ball(Vector3(0, 0.022, -0.06), Vector3(0.075, 0.022, 0.105), bill, 9).cyl(Vector3(0, 0.02, 0.0), Vector3(0, 0.16, 0.0), 0.025, 0.025, bill, 7), x)
			"ida":
				var f := Color("8a8690"); var pale := Color("f6f3ec"); b.of(MK.CLOTH).lathe([Vector2(0.001, 0.10), Vector2(0.25, 0.10), Vector2(0.285, 0.24), Vector2(0.27, 0.46), Vector2(0.17, 0.66), Vector2(0.001, 0.70)], Transform3D(), coat, 17).of(MK.KNIT).ball(Vector3(0, 0.57, -0.12), Vector3(0.11, 0.10, 0.09), pale, 10)
				b.of(MK.BRASS); for q: float in [-1.0, 1.0]: for i in 3: b.ball(Vector3(q * 0.075, 0.20 + i * 0.12, -0.285 + 0.012 * i), Vector3.ONE * 0.022, gold, 6, 0.1)
				h.of(MK.FUR).ball(Vector3.ZERO, Vector3(0.235, 0.215, 0.225), f, 18).ball(Vector3(0, 0.02, -0.045), Vector3(0.21, 0.205, 0.20), pale, 16); for q: float in [-1.0, 1.0]: h.box(Transform3D(Basis(Vector3.RIGHT, -0.15), Vector3(q * 0.10, 0.05, -0.195)), Vector3(0.042, 0.165, 0.05), 0.02, dk).ball(Vector3(q * 0.17, 0.15, 0.03), Vector3(0.065, 0.065, 0.045), dk, 9).ball(Vector3(q * 0.17, 0.155, -0.01), Vector3(0.036, 0.036, 0.03), pale, 7)
				h.ball(Vector3(0, -0.06, -0.24), Vector3(0.085, 0.065, 0.11), pale, 11).of(MK.LEATHER).ball(Vector3(0, -0.03, -0.345), Vector3(0.040, 0.030, 0.028), dk, 8); ez = -0.245; ex = 0.095; ey = 0.055
				h.of(MK.CLOTH).cyl(Vector3(0, 0.15, 0.0), Vector3(0, 0.22, 0.01), 0.195, 0.205, coat, 18).lathe([Vector2(0.205, 0.21), Vector2(0.275, 0.26), Vector2(0.26, 0.31), Vector2(0.001, 0.325)], Transform3D(Basis(Vector3.RIGHT, -0.10), Vector3.ZERO), pale, 20).of(MK.BRASS).ball(Vector3(0, 0.215, -0.215), Vector3(0.045, 0.045, 0.016), gold, 9, 0.2).of(MK.LEATHER).box(Transform3D(Basis(Vector3.RIGHT, 0.35), Vector3(0, 0.145, -0.235)), Vector3(0.14, 0.012, 0.065), 0.01, dk)
				w.of(MK.CLOTH).cyl(Vector3.ZERO, Vector3(0, -0.24, -0.03), 0.072, 0.065, coat.darkened(0.06), 9).of(MK.BRASS).torus(Vector3(0, -0.225, -0.03), 0.066, 0.012, gold, 12, 5).of(MK.FUR).ball(Vector3(0, -0.28, -0.04), Vector3.ONE * 0.066, dk, 9); for x: float in [-0.12, 0.12]: _foot(MK.new().of(MK.LEATHER).ball(Vector3(0, 0.05, -0.05), Vector3(0.085, 0.05, 0.13), dk.lightened(0.06), 10).cyl(Vector3(0, 0.04, 0.02), Vector3(0, 0.15, 0.02), 0.075, 0.08, dk.lightened(0.06), 9), x)
		body.add_child(b.cubes(V, m, true, true)); head = Node3D.new(); head.position = Vector3(0, hy, -0.02); body.add_child(head); head.add_child(h.cubes(V, m, true, true))
		var e := MK.new(); for q: float in [-1.0, 1.0]: e.of(MK.PLAIN).ball(Vector3(q * ex, ey, ez), Vector3(0.028, 0.036, 0.018), dk, 8).ball(Vector3(q * ex + 0.011, ey + 0.015, ez - 0.016), Vector3.ONE * 0.011, Color.WHITE, 5, 0.8)
		eyes = e.cubes(0.015, m, false); head.add_child(eyes)
		w.work()      # both arms are made from this one, each on a core of its own: it has to be finished first
		for q: float in [-1.0, 1.0]: var a := Node3D.new(); a.position = Vector3(q * ax, 0.56, -0.01); a.rotation.z = q * 0.22; body.add_child(a); var c := MK.new().append(w, Transform3D()); a.add_child(c.cubes(V, m, true, true)); if q > 0.0: arm = a
	func _exit_tree() -> void: if is_instance_valid(folk) and is_instance_valid(folk.pl): folk.pl.dyn.erase(_solid)
	func bonk(b: Balls.Ball) -> void: G.fx.burst(b.p, -b.v.normalized(), 0.8); joy = 0.8
	func _process(dt: float) -> void:
		if G.main.state != "play" or round_ == null or arm == null: return
		var pl := folk.pl; var d := round_.next(position, dt); var far := not visible; if _solid.is_empty(): _solid = {"x": 0.0, "z": 0.0, "r": 0.28, "h": -99.0, "kind": "solid", "ref": self}; pl.dyn.append(_solid)
		if d != Vector3.ZERO:
			var q: Vector3 = position + d * float(WHO[id][3]) * dt
			if not far: pl.dyn.erase(_solid); q = pl.push_out(q, 0.25); pl.dyn.append(_solid)
			else: var v := pl.within(q.x, q.z); q = Vector3(v.x, q.y, v.y)
			q.y = G.damp(position.y, pl.ground(q.x, q.z), 14.0, dt); _step += G.flat(q - position).length() * 7.5; position = q; yaw = G.damp_ang(yaw, G.yaw_of(d), 7.0, dt)
		_solid.x = position.x; _solid.z = position.z; _solid.h = position.y + 1.1 if visible else -99.0
		if far: return
		_go = move_toward(_go, 1.0 if d != Vector3.ZERO else 0.0, dt * 5.0); _t += dt; wave = maxf(0.0, wave - dt); joy = maxf(0.0, joy - dt); _eye_t -= dt; var p: Player = _eye if _eye_t > 0.0 and is_instance_valid(_eye) else G.nearest(position); var want := Vector2(sin(_t * 0.31) * 0.35, sin(_t * 0.43) * 0.06); var to := p.position - position; var l := G.flat(to).length()
		if l < (7.0 if d == Vector3.ZERO else 3.5): want = Vector2(clampf(wrapf(G.yaw_of(to) - yaw, -PI, PI), -1.1, 1.1), clampf((to.y + p.height_now() * 0.8 - 1.0) / maxf(l, 1.0), -0.40, 0.35))
		if d == Vector3.ZERO: yaw = G.damp_ang(yaw, G.yaw_of(to) if _eye_t > 0.0 and l < 5.0 else round_.looks(), 4.0, dt)
		rotation.y = yaw; _at = _at.lerp(want, 1.0 - exp(-5.0 * dt)); head.rotation = Vector3(_at.y + 0.04 * sin(_t * 1.3) + 0.05 * _go * sin(_step * 2.0), _at.x, 0.06 * sin(_t * 0.7)); _w = move_toward(_w, 1.0 if wave > 0.0 else 0.0, dt * 4.0)
		for i in 2: var a := _step + PI * i; feet[i].position.z = sin(a) * 0.11 * _go; feet[i].position.y = maxf(0.0, cos(a)) * 0.055 * _go
		arm.rotation = Vector3(0.35 * _go * sin(_step), 0, 0.22 + smoothstep(0.0, 1.0, _w) * (2.35 + 0.30 * sin(_t * 9.0))); body.rotation.z = (0.085 if id in ["marit", "tove", "anker"] else 0.045) * sin(_step) * _go; body.position.y = absf(cos(_step)) * 0.03 * _go + absf(sin(_t * 9.0)) * 0.07 * minf(joy, 1.0); body.scale = Vector3(1.0 - 0.010 * sin(_t * 2.0), 1.0 + 0.013 * sin(_t * 2.0), 1.0)
		if id == "anker" and round_.to == "band" and round_.here: _note -= dt; if _note < 0.0: _note = randf_range(5.0, 9.0); G.fx.emit(Fx.NOTE, head.global_position + Vector3(0.2, 0.3, 0), Vector3(0.1, 0.4, 0), 1.8, 0.16, 0, 0.4, 0, Color(1, 0.85, 0.5)); G.sfx.play("walrus", position, -14.0, randf_range(0.94, 1.06))
		_blink -= dt; if _blink < 0.0: _blink = randf_range(2.2, 6.0)
		eyes.scale.y = 0.15 if _blink < 0.13 else 1.0

## Nils. A child like all the others, only smaller, and nobody you throw snowballs at.
class Small extends Kid:
	var folk: HarbourFolk; var round_: Round; var id := ""; var _eye: Player; var _eye_t := 0.0; var _still := 4.0
	func look_to(p: Player) -> void: _eye = p; _eye_t = 1.5
	func _physics_process(dt: float) -> void:
		if G.main.state != "play" or round_ == null or body == null: return
		var d := round_.next(position, dt)
		if not visible:
			if d != Vector3.ZERO: var v := folk.pl.within(position.x + d.x * 1.9 * dt, position.z + d.z * 1.9 * dt); position = Vector3(v.x, folk.pl.ground(v.x, v.y), v.y)
			return
		_eye_t -= dt; wish = d; run = d != Vector3.ZERO and round_.way.size() - round_.k > 8; face = NAN; look_at_p = Vector3.INF; var p: Player = _eye if _eye_t > 0.0 and is_instance_valid(_eye) else G.nearest(position)
		if p.position.distance_to(position) < 5.0: look_at_p = p.position + Vector3.UP * p.height_now() * 0.8
		if d == Vector3.ZERO:
			face = G.yaw_of(p.position - position) if _eye_t > 0.0 else round_.looks(); _still -= dt
			if _still < 0.0: _still = randf_range(5.0, 11.0); act_out("point", true) if round_.to in ["crabs", "crabs2", "pools"] else act_out("idle_look", true)
		step(dt)
