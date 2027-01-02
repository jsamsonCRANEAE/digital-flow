class_name Feast
extends Node3D
## Eating. At the table at home, round the fire, and, when somebody rings for it, everybody together at the long table.
## House rules: nobody counts portions and nothing runs out. Whoever cannot eat what there is has brought something. What people say about the food is
## true, and what they like or never eat is only written down once they have said so. Nobody has to stay, and the last one puts out the lantern.

## What they love, what they never touch (a dish, something in it, or "fish"), and what they say: about the one, about the other.
const TASTE := {
	"Juniper": {"fav": ["mushroom", "crumble"], "not": "fish", "yes": "Mushroom stew and a fire. I don't need anything else, really.", "no": "I don't eat fish. I know too many of them by name.", "brings": "porridge"},
	"Bram": {"fav": ["chowder", "bread"], "not": "beet", "yes": "That's it. That's the one. Nobody talk to me for a minute.", "no": "Beetroot? No. It looks at me.", "brings": "chowder"},
	"Wren": {"fav": ["skewer", "herring"], "not": "mushroom", "yes": "Food on a STICK. You can eat it and RUN.", "no": "Not mushrooms. They squeak.", "brings": "skewer"},
	"Otis": {"fav": ["smoked", "plank"], "not": "mustard", "yes": "It tastes of standing next to a fire for a long time. My favourite thing to do.", "no": "No mustard for me. It's very loud.", "brings": "smoked"},
	"Pip": {"fav": ["pancakes", "stickbread"], "not": "leek", "yes": "MY FAVOURITE! HOW DID YOU KNOW? I'm having MINE and then YOURS!", "no": "That has GREEN STRINGS in it!", "brings": "fishcakes"},
	"Crumb": {"fav": ["crumble", "bread"], "not": "", "yes": "Cold butter, warm oven. Somebody listened.", "no": "", "brings": "bread"}, "Merino": {"fav": ["beetsoup", "carrotsoup"], "not": "fish", "yes": "Red soup! I'll be careful with my wool. I won't be careful.", "no": "Nothing with a face, dear. Thank you.", "brings": "beetsoup"},
	"Toffee": {"fav": ["pancakes", "berrysoup"], "not": "", "yes": "Is there honey? There is honey. Good evening.", "no": "", "brings": "berrysoup"}, "Flurry": {"fav": ["herring", "gravlax"], "not": "", "yes": "Fish, and cold, and fish. You know how to treat a penguin.", "no": "", "brings": "gravlax"},
	"Burdock": {"fav": ["mushroom", "ashes"], "not": "", "yes": "I know where these grow. I won't say.", "no": "", "brings": "ashes"}, "Cog": {"fav": ["ashes", "omelette"], "not": "", "yes": "It opens, it steams, it's full. Well made.", "no": "", "brings": "omelette"},
	"Minim": {"fav": ["porridge", "peasoup"], "not": "onion", "yes": "Small food, warm bowl. Shh. Listen to it.", "no": "No onions, please. I cry so easily.", "brings": "peasoup"}, "Thistle": {"fav": ["carrotsoup", "crumble"], "not": "fish", "yes": "The apples hold together. So do I, just about.", "no": "Fish has bones. I have enough pointy bits.", "brings": "carrotsoup"},
	"Barley": {"fav": ["shepherd", "peasoup"], "not": "", "yes": "And to think I sold you that carrot this morning!", "no": "", "brings": "shepherd"}, "Plank": {"fav": ["plank", "stickbread"], "not": "", "yes": "The char was lovely. Is anybody having the plank?", "no": "", "brings": "plank"},
	"Lumen": {"fav": ["fishpie", "grate"], "not": "", "yes": "I've been up since supper. Yesterday's. This is better.", "no": "", "brings": "fishpie"}, "Folio": {"fav": ["soup", "peasoup"], "not": "", "yes": "I can't see it, but it reads beautifully.", "no": "", "brings": "peasoup"}, "Glint": {"fav": ["grate", "perch"], "not": "", "yes": "Look how the skin shines! May I keep the lemon pip?", "no": "", "brings": "grate"}, "Tuft": {"fav": ["carrotsoup", "bread"], "not": "fish", "yes": "Carrots. As a soup. As a SOUP!", "no": "Nothing that swims. I'd only think of hats for it.", "brings": "carrotsoup"},
	"Santa": {"fav": ["crumble", "gravlax"], "not": "", "yes": "I shouldn't. I will. Is there more?", "no": "", "brings": "crumble"}}
const SAYS := {"golden": ["Golden. Just golden. {by} did that?", "Listen to that crust. {by}, I heard that from here."], "dark": ["A bit dark on one side. I like the dark side.", "Crispy! Very crispy. Is this the plate? No. Good."], "black": ["It's black, {by}. It's wonderful. It's black.", "I've had charcoal before. This one tastes of fish as well."], "pale": ["Nice and soft. It hasn't seen much fire, has it?"], "caught": ["It tastes a little of smoke. Was that on purpose? Say yes."],
	"fish": ["{who} caught this one, in {where}? I can taste the cold water.", "So this is the {fish} from {where}. Well. Thank you, {fish}."], "plain": ["That's good. That's really good, {by}.", "{by} made this? For all of us?", "I'm not talking. I'm eating.", "There's something green in it. I like it anyway.", "My toes are warm. Is that the soup or the fire?"], "two": ["{by} together? You can taste that it was more than one."]}
const WEST := Vector3(0.0, 0.0, -5.1); const LONG := 2.75      # where the long table stands, and half as long as it is
const GONG := Vector3(-3.35, 0.0, -3.7)

class Guest:
	var k: Node3D; var n := ""; var seat := 0; var plate: MeshInstance3D; var dish := {}; var u := 0.0; var next := 0.0; var spoon: MeshInstance3D; var said := false; var here := false; var late := 0.0; var was := Transform3D(); var no := {}
var tables := {}                 # where -> {"plates": [nodes], "dish": {...}, "t": how long}
var act := ""                    # "", come, serve, eat, glow
var guests: Array = []; var t := 0.0; var served := 0.0; var set_: Array[Node3D] = []; var col: Array = []; var menu: Array = []; var hold := {}      # player -> [plate, dish]
var eaters := {}                 # player -> {"plate", "u", "next", "spoon", "own": was it theirs to take away afterwards}
var heard := {}                  # name -> {"yes": [dishes], "no": true}: what they have told you
var suppers := 0; var gong: MeshInstance3D; var _swing := 0.0; var _up := 0.0; var _lines := 0.0; var _asked := {}; var _idle := 0.0

func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE; physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_ON; _post.call_deferred()
func _post() -> void: # an iron triangle on a post, by the fire
	var y := G.world.ground(GONG.x, GONG.z); var p := Foods.put("w_gongpost", func() -> MK: return MK.new().of(MK.WOOD).cyl(Vector3(0, -0.1, 0), Vector3(0, 1.45, 0), 0.055, 0.045, World.LOG, 8).cyl(Vector3(-0.04, 1.38, 0), Vector3(0.36, 1.38, 0), 0.032, 0.028, World.LOG2, 7).of(MK.SNOWY).ball(Vector3(0, 1.47, 0), Vector3(0.08, 0.04, 0.08), G.SNOW, 8), 0.025); add_child(p); p.position = Vector3(GONG.x, y, GONG.z); p.rotation.y = 0.5
	gong = Ware.put("triangle"); add_child(gong); gong.position = Vector3(GONG.x, y + 1.24, GONG.z) + Basis(Vector3.UP, 0.5) * Vector3(0.27, 0, 0); gong.rotation.y = 0.5; G.world.dyn_circle(GONG.x, GONG.z, 0.09, 1.5, "solid", null)
func on() -> bool: return tables.has("fire") or act != ""
func busy() -> bool: return act != ""
func light() -> float: return smoothstep(0.0, 1.0, _up) if act != "" else 0.0      # how much of the fire's light the little lamps over the table have taken over

# ---------------------------------------------------------------- four plates on a table
func table(at: String, plates: Array, d: Dictionary) -> void:
	clear(at); for n: MeshInstance3D in plates: n.reparent(self)
	tables[at] = {"plates": plates, "dish": d, "t": 0.0}
func clear(at: String) -> void:
	if not tables.has(at): return
	for n: Variant in tables[at].plates: if is_instance_valid(n) and not eaters.values().any(func(e: Dictionary) -> bool: return e.plate == n): (n as Node).queue_free()
	tables.erase(at)
## The nearest plate nobody is sitting at, and where to sit for it.
func _free_plate(p: Player) -> Array:
	var at := "home" if House.room(p) == 1 else "fire"; if not tables.has(at): return []
	var best := []; var far := 1.5
	for i in (tables[at].plates as Array).size():
		var n: Variant = tables[at].plates[i]; if not is_instance_valid(n) or eaters.values().any(func(e: Dictionary) -> bool: return e.plate == n): continue
		var d := G.flat((n as Node3D).global_position - p.position).length(); if d < far: far = d; best = [at, i, n]
	return best
func offer(p: Player) -> Array:
	if hold.has(p): return _carrying(p)
	if p.mode == "free":
		var f := _free_plate(p); if not f.is_empty(): return ["interact", "Sit down and eat", sit_to.bind(p, f)]
		if act in ["come", "serve", "eat", "glow"]: var o := _at_table(p); if not o.is_empty(): return o
		if act == "" and G.flat(p.position - gong.position).length() < 1.5 and not House.here(p) and not Places.there(p) and G.fight.state == "off" and not G.visit.busy(): return ["interact", "Ring for supper", G.main.hold.bind(p, CookPage.supper)]
	elif p.mode == "sit" and eaters.has(p): return ["interact", "Take a bite", bite.bind(p)] + (["jump", "Stand up", p.stand_up] if p.cozy > 1.2 else [])
	return []
func sit_to(p: Player, f: Array) -> void:
	var n: MeshInstance3D = f[2]
	if f[0] == "home": p.position = Vector3(House.O.x + House.SEATS[9 + int(f[1])][1].x, House.O.y, House.O.z + House.SEATS[9 + int(f[1])][1].z); G.house.use(p, 9 + int(f[1]))
	else: # with the plate on your knees, on the nearest log
		var best := -1; var far := INF; for i in G.world.seats.size(): var s := G.world.seats[i]; var d := G.flat(s - p.position).length(); if d < far and not G.kids.any(func(k: Kid) -> bool: return k != p and k.mode == "sit" and G.flat(k.position - s).length() < 0.5): far = d; best = i
		if best < 0: return
		p.sit_at(G.world.seats[best], -G.world.seats[best]); var l := Transform3D(Basis(Vector3.UP, p.yaw), p.position + Basis(Vector3.UP, p.yaw) * Vector3(0, 0.56, -0.30)); n.global_transform = l; n.reset_physics_interpolation()
	eaters[p] = {"plate": n, "u": 0.0, "next": 1.2, "dish": tables[f[0]].dish, "own": true}; p.mug = 0.0
func bite(p: Player) -> void: if eaters.has(p) and eaters[p].get("go", -1.0) < 0.0: eaters[p].next = 0.0
func _eat_step(dt: float) -> void:
	for p: Variant in eaters.keys():
		var e: Dictionary = eaters[p]
		if not is_instance_valid(p) or not p in G.players or (p as Player).mode != "sit": # got up. What is on the plate waits
			if is_instance_valid(p) and p is Player: (p as Player).grips = {}
			if is_instance_valid(e.get("spoon")): (e.spoon as Node).queue_free()
			eaters.erase(p); continue
		if chew(p, e, dt, 7.0): G.turn(p, _done.bind(p, e))
func _done(p: Player, e: Dictionary) -> void:
	if e.has("full"): return
	e.full = true; p.grips = {}; p.warm = maxf(p.warm, 180.0); p.cheer = 1.4; G.fx.hearts(p.position + Vector3.UP * 1.3, 5); var d: Dictionary = e.dish; var b: Dictionary = G.cook.book.get(d.id, {}); if not b.is_empty() and not p.kname in b["for"]: b["for"].append(p.kname)
	G.main.task("ate"); if e.own: G.ui.toast("That was %s. %s" % [Recipes.said(d.id), verdict(d)], 4.0)
	for at: String in tables: if e.plate in tables[at].plates: tables[at].t = maxf(0.01, tables[at].t)
## What is true about it, in one sentence.
static func verdict(d: Dictionary) -> String:
	var b: float = d.how.get("brown", -1.0); if float(d.how.get("caught", 0.0)) > 0.35: return "A little smoky. Nobody stirred for a while."
	if b < 0.0: return "Hot, and just right."
	return {"pale": "Pale, and very tender.", "golden": "Golden all round.", "brown": "Brown and crisp.", "very dark": "On the dark side. Crunchy.", "black": "Black outside. Still good inside, really."}[Heat.word(b)]
## One eater and a spoon: down to the plate, up to the mouth, chew. True when the plate is empty.
func chew(k: Node3D, e: Dictionary, dt: float, bites: float) -> bool:
	if e.get("full", false) or not is_instance_valid(e.plate): return false
	if not is_instance_valid(e.get("spoon")): var s := Ware.put("spoon"); add_child(s); s.scale = Vector3.ONE * 0.62; e.spoon = s; e.go = -1.0
	var n: MeshInstance3D = e.plate; var kid := k as Kid; var fw := G.fwd(kid.yaw if kid else k.rotation.y); var head: Node3D = kid.head if kid else (k as Keeper).head; var mouth := head.global_position + fw * 0.30 + Vector3.DOWN * 0.09; var go: float = e.get("go", -1.0)
	if go < 0.0:
		e.next = float(e.next) - dt; if e.next <= 0.0: go = 0.0
	else:
		var was := go; go += dt / 1.25; if was < 0.5 and go >= 0.5: e.u = minf(1.0, float(e.u) + 1.0 / bites); _less(n, 1.0 - float(e.u)); if G.eye_far(mouth) < 12.0: Craft.hear("munch", mouth, -4.0, randf_range(0.9, 1.2))
		if go >= 1.0: go = -1.0; e.next = randf_range(0.5, 1.4)
	e.go = go; var u := maxf(go, 0.0); var w := smoothstep(0.0, 1.0, sin(u * PI)); var down := n.global_position + Vector3(0, 0.05, 0) - fw * 0.02; var tip := down.lerp(mouth, w); var s: MeshInstance3D = e.spoon; var back := (-fw * 0.75 + Vector3.UP * 0.6 + fw.cross(Vector3.UP) * 0.35).normalized(); var x := back.cross(Vector3.UP).normalized(); s.global_transform = Transform3D(Basis(x, back, x.cross(back)).scaled(Vector3.ONE * 0.62), tip)
	if kid: kid.grips = {"r": tip + back * 0.16, "l": n.global_position + fw.cross(Vector3.UP) * -0.14 + Vector3.UP * 0.02, "k": 1.0}; kid.look_at_p = mouth + fw * 0.2 - Vector3.UP * 0.35 * (1.0 - w) if go >= 0.0 else kid.look_at_p
	elif k is Keeper: (k as Keeper).joy = maxf((k as Keeper).joy, 0.05)
	if float(e.u) >= 1.0 and go < 0.0: s.queue_free(); e.spoon = null; return true
	return false
static func _less(n: MeshInstance3D, left: float) -> void: n.set_meta("left", left); if n.get_child_count() > 0: var f := n.get_child(0) as Node3D; f.visible = left > 0.02; f.scale = Vector3(lerpf(0.45, 1.0, left), lerpf(0.55, 1.0, left), lerpf(0.45, 1.0, left))

# ---------------------------------------------------------------- the bell, and who comes
static func _in(d: Dictionary, what: String) -> bool: return what != "" and (what == "fish" and Recipes.fishy(d.id) or what in Recipes.of(d.id).need or what == d.id)
static func likes(n: String, d: Dictionary) -> int: var q: Dictionary = TASTE.get(n, {}); return -1 if _in(d, q.get("not", "")) else (1 if d.id in q.get("fav", []) else 0)
## all: the shopkeepers as well, and whoever sees the light.
func ring(p: Player, all: bool) -> void:
	if act != "" or G.cook.dishes.is_empty(): return
	_swing = 1.0; Craft.hear("gong", gong.position); G.pad.buzz(0.4, 0.0, 0.3); menu = G.cook.dishes.duplicate(true); act = "come"; t = 0.0; served = 0.0; _idle = 0.0; _asked = {}; guests.clear(); suppers += 1; clear("fire")
	var seats := _seat_order(); var names: Array = []
	for n: Npc in G.main.npcs: if not n.in_fight and n.rascal <= 0.0: var g := Guest.new(); g.k = n; g.n = n.kname; g.seat = seats.pop_front(); guests.append(g); names.append(n.kname)
	if all:
		var l: Array = Days._shuffled(G.main.keepers.values(), hash([G.days.sow, G.days.n, suppers])); l.sort_custom(func(a: Keeper, b: Keeper) -> bool: return _wants(a) > _wants(b))
		for k: Keeper in l.slice(0, 6): var g := Guest.new(); g.k = k; g.n = k.kname; g.seat = seats.pop_front(); g.was = k.transform; g.late = 2.0 + guests.size() * 0.7; guests.append(g); names.append(k.kname)
	_bring(all); _lay(); G.turn(p, func() -> void: G.ui.toast("Supper! Take a plate at the end of the table, and give it to somebody.", 6.0))
func _wants(k: Keeper) -> float: return menu.map(func(d: Dictionary) -> int: return likes(k.kname, d)).max() + ((0.5 if G.grocery.inside().is_empty() else -9.0) if k.id == "grocer" else 0.0) - (4.0 if G.players.any(func(p: Player) -> bool: return Lane.inside(p.position, 3.0)) else 0.0)
## Somebody has brought something along: what you cannot cook yet, if there is such a thing.
func _bring(all: bool) -> void:
	var l := guests.filter(func(g: Guest) -> bool: var b: String = TASTE[g.n].brings; return not G.cook.knows(b) and not menu.any(func(d: Dictionary) -> bool: return d.id == b)); var n := 2 if all else 1
	for g: Guest in l.slice(0, n): menu.append({"id": TASTE[g.n].brings, "by": [g.n], "day": G.days.n, "at": "theirs", "how": {"brown": 0.5}, "fish": {"kind": "white"} if Recipes.fishy(TASTE[g.n].brings) else {}})
	if not menu.any(func(d: Dictionary) -> bool: return not Recipes.fishy(d.id)): menu.append({"id": "bread", "by": ["Crumb"], "day": G.days.n, "at": "theirs", "how": {"brown": 0.5}, "fish": {}})      # for everybody who eats no fish
func _seat_order() -> Array: return [3, 11, 2, 12, 4, 10, 1, 13, 5, 9, 0, 14, 6, 8, 7, 15]
## Sixteen places, eight on each side, facing each other.
func place(i: int) -> Transform3D: var s := 1.0 if i < 8 else -1.0; var x := WEST.x - LONG + 0.36 + (i % 8) * 0.69; return Transform3D(Basis(Vector3.UP, 0.0 if s > 0.0 else PI), Vector3(x, G.world.ground(x, WEST.z), WEST.z + s * 0.80))
func plate_at(i: int) -> Transform3D: var q := place(i); return Transform3D(q.basis, q.origin + q.basis * Vector3(0, 0.78, -0.50))
func _make(k: String) -> MK:
	var m := MK.new().of(MK.WOOD)
	match k:
		"long": # three trestles, four boards, and a cloth
			for i in 4: m.box(Transform3D(Basis(), Vector3(0, 0.715, -0.33 + i * 0.22)), Vector3(LONG, 0.022, 0.106), 0.01, Color("b98556").darkened(0.05 * (i % 2)))
			for x: float in [-2.1, 0.0, 2.1]: for s: float in [-1.0, 1.0]: m.cyl(Vector3(x, 0.0, s * 0.32), Vector3(x, 0.70, s * 0.10), 0.040, 0.034, World.LOG, 7)
			m.of(MK.CLOTH).box(Transform3D(Basis(), Vector3(0, 0.765, 0)), Vector3(LONG - 0.06, 0.010, 0.20), 0.003, Color("c4463c")); for i in 15: m.box(Transform3D(Basis(), Vector3(-LONG + 0.24 + i * 0.37, 0.768, 0)), Vector3(0.055, 0.012, 0.20), 0.003, Color("f6efe0"))
			for s: float in [-1.0, 1.0]: m.of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 0.415, s * 0.82)), Vector3(LONG, 0.025, 0.155), 0.012, Color("a87a50")); for x: float in [-2.2, 0.0, 2.2]: m.cyl(Vector3(x, 0, s * 0.82), Vector3(x, 0.40, s * 0.82), 0.055, 0.05, World.LOG2, 7)
		"lights": # two poles, and a string of little lamps from one to the other
			for s: float in [-1.0, 1.0]: m.cyl(Vector3(s * (LONG + 0.35), -0.1, 0), Vector3(s * (LONG + 0.35), 2.35, 0), 0.045, 0.038, World.LOG2, 7)
			var pts := []; for i in 17: var u := i / 16.0; pts.append(Vector3(lerpf(-LONG - 0.35, LONG + 0.35, u), 2.28 - 0.42 * 4.0 * u * (1.0 - u) * 0.9, 0))
			m.of(MK.PLAIN).tube(pts, 0.010, Color("33404a"), 4); m.of(MK.GLASS); for i in range(1, 16): m.ball(pts[i] - Vector3(0, 0.075, 0), Vector3(0.050, 0.068, 0.050), [Color("ffd36b"), Color("ff9a5f"), Color("ffe9b0"), Color("8fc4ff"), Color("ff9ec2")][i % 5], 8, 1.7)
	return m
func _lay() -> void:
	var y := G.world.ground(WEST.x, WEST.z); for q: Array in [["long", 0.022], ["lights", 0.025]]: var n := Foods.put("t_" + q[0], _make.bind(q[0]), q[1]); add_child(n); n.position = Vector3(WEST.x, y, WEST.z); set_.append(n)
	for i in 3: var n := Ware.put("lantern"); add_child(n); n.position = Vector3(WEST.x - 1.7 + i * 1.7, y + 0.775, WEST.z); set_.append(n)
	for i in menu.size(): # what there is stands at the end, in rows
		var d: Dictionary = menu[i]; var n := Cook.plate(d.id, d.fish.get("kind", "white")); add_child(n); n.scale = Vector3.ONE * 1.25; n.position = Vector3(WEST.x + LONG + 0.62, y + 0.63, WEST.z - 0.5 + 0.30 * (i % 5) - 0.02 * (i / 5)) + Vector3(0.30 * (i / 5), 0, 0); set_.append(n)
	var side := Foods.put("t_side", func() -> MK: return MK.new().of(MK.WOOD).box(Transform3D(Basis(), Vector3(0.12, 0.60, 0.1)), Vector3(0.32, 0.022, 0.82), 0.01, Color("b98556")).cyl(Vector3(0.1, 0, -0.5), Vector3(0.1, 0.59, -0.5), 0.05, 0.045, World.LOG, 7).cyl(Vector3(0.1, 0, 0.7), Vector3(0.1, 0.59, 0.7), 0.05, 0.045, World.LOG, 7), 0.022); add_child(side); side.position = Vector3(WEST.x + LONG + 0.62, y, WEST.z); set_.append(side)
	for i in 8: col.append(G.world.dyn_circle(WEST.x - LONG + 0.35 + i * 0.69, WEST.z, 0.36, 0.7, "seat", null))
	for i in 3: col.append(G.world.dyn_circle(WEST.x + LONG + 0.74, WEST.z - 0.45 + i * 0.5, 0.28, 0.6, "seat", null))
	_up = 0.0; for n in set_: n.scale.y *= 0.02
func has(n: Node) -> bool: return act != "" and guests.any(func(g: Guest) -> bool: return g.k == n)
## A friend on the way to the table, and at it. Called from Npc.think.
func drive(n: Npc, _dt: float) -> void:
	var g: Guest = guests.filter(func(q: Guest) -> bool: return q.k == n)[0]; n.act = "post"; n.act_t = 30.0; n.seat = -1; n.charge = -1.0; var q := place(g.seat)
	if n.mode == "angel": n.get_up()
	if n.mode == "sit" and not g.here: n.mode = "free"
	if g.here: n.face = NAN; n.look_at_p = _look(g); return
	var side := signf(q.origin.z - WEST.z); var gate := Vector3(q.origin.x, 0, q.origin.z + side * 0.62); if G.flat(n.position).length() > 16.0 and G.far(n.position) > 12.0 and not G.seen(n.position + Vector3.UP, 60.0): n.position = G.world.at(gate.x * 1.3, WEST.z + side * 9.0); n.reset_physics_interpolation()
	if (n.position.z - WEST.z) * side < 0.7: gate = Vector3(WEST.x + (LONG + 1.9) * (1.0 if n.position.x > WEST.x else -1.0), 0, WEST.z + side * 1.4) if (n.position.z - WEST.z) * side < 0.0 and absf(n.position.x - WEST.x) < LONG + 1.6 else gate
	if n._go(gate, 0.45, t > 6.0 or n.position.distance_to(gate) > 7.0) and gate.x == q.origin.x or t > 26.0: _sit(g)
func _look(g: Guest) -> Vector3: var o: Guest = guests[int(_t2() * 0.25 + g.seat * 1.7) % guests.size()]; return o.k.global_position + Vector3.UP * 1.0
func _t2() -> float: return t + served
func _sit(g: Guest) -> void:
	g.here = true; var q := place(g.seat); if g.k is Npc:
		var n := g.k as Npc; n.mode = "sit"; n.vel = Vector3.ZERO; n.position = q.origin + Vector3.UP * 0.02; n.yaw = q.basis.get_euler().y; n.reset_physics_interpolation()
	elif g.k is Keeper: var k := g.k as Keeper; G.fx.burst(k.global_position + Vector3.UP * 0.4, Vector3.UP, 0.3); k.position = q.origin + Vector3.UP * 0.43; k.yaw = q.basis.get_euler().y; k.rotation.y = k.yaw; k.wave = 1.6; k.joy = 1.0

# ---------------------------------------------------------------- plates
func _hungry() -> Array: return guests.filter(func(g: Guest) -> bool: return g.here and g.plate == null)
func _at_table(p: Player) -> Array:
	var side := Vector3(WEST.x + LONG + 0.62, 0, WEST.z); if act in ["come", "serve"] and G.flat(p.position - side).length() < 1.45 and not guests.is_empty(): return ["interact", "Take a plate of %s" % Recipes.said(menu[int(_asked.get(p, 0)) % menu.size()].id), take.bind(p)] + (["roll", "Something else", func() -> void: _asked[p] = int(_asked.get(p, 0)) + 1] if menu.size() > 1 else [])
	for i in 16:
		if guests.any(func(g: Guest) -> bool: return g.seat == i) or G.players.any(func(o: Player) -> bool: return o != p and o.mode == "sit" and G.flat(o.position - place(i).origin).length() < 0.35): continue
		var q := place(i); var d := G.flat(p.position - q.origin - q.basis.z * 0.45).length(); if d < 0.75: return ["interact", "Sit down with everybody", _join.bind(p, i)]
	return []
func _join(p: Player, i: int) -> void:
	p.sit_at(place(i).origin, -place(i).basis.z); p.position = place(i).origin + Vector3.UP * 0.02; var l := menu.filter(func(d: Dictionary) -> bool: return d.at != "theirs"); var d: Dictionary = (l if not l.is_empty() else menu).pick_random(); var n := Cook.plate(d.id, d.fish.get("kind", "white")); add_child(n); n.global_transform = plate_at(i); n.reset_physics_interpolation(); eaters[p] = {"plate": n, "u": 0.0, "next": 3.0, "dish": d, "own": false}; n.set_meta("feast", true); set_.append(n); p.look_in(p.yaw + 0.5, -0.24, 1.2, 3.0)
func take(p: Player) -> void:
	var d: Dictionary = menu[int(_asked.get(p, 0)) % menu.size()]; _asked[p] = int(_asked.get(p, 0)) + 1; var n := Cook.plate(d.id, d.fish.get("kind", "white")); add_child(n); hold[p] = [n, d]; _carry(p, n); n.reset_physics_interpolation(); Craft.hear("plate", p.position); act = "serve" if act == "come" else act
func _carry(p: Player, n: Node3D) -> void:
	var b := Basis(Vector3.UP, p.yaw); var at := p.shown() + b * Vector3(0, 0.64 * p.size + p.lift, -0.36); n.global_transform = Transform3D(b, at); p.grips = {"l": at + b * Vector3(-0.115, -0.01, 0.02), "r": at + b * Vector3(0.115, -0.01, 0.02), "k": 1.0}
func drop(p: Variant) -> void:
	if not hold.has(p): return
	(hold[p][0] as Node).queue_free(); hold.erase(p); if is_instance_valid(p): (p as Player).grips = {}
func _carrying(p: Player) -> Array:
	var best: Guest = null; var far := 1.5; for g: Guest in _hungry(): var d := G.flat(g.k.global_position - p.position).length(); if d < far: far = d; best = g
	if best: return ["interact", "For %s" % best.n, give.bind(p, best), "roll", "Put it back", drop.bind(p)]
	return ["roll", "Put it back", drop.bind(p)]
## They take it, or they say why not, and then you know.
func give(p: Player, g: Guest) -> void:
	var d: Dictionary = hold[p][1]
	if likes(g.n, d) < 0: G.ui.say(g.k, TASTE[g.n].no, 4.0); _hear(g.n, "no", d.id); return
	else:
		_idle = 0.0; var n: MeshInstance3D = hold[p][0]; hold.erase(p); p.grips = {}; _set_down(g, n, d); G.days.tally("served", 1.0, p)
		if g.k is Npc: (g.k as Npc).wave = 0.0; (g.k as Npc).cheer = 1.0
		else: (g.k as Keeper).joy = 1.2
		G.fx.hearts(g.k.global_position + Vector3.UP * 1.1, 2)
func _set_down(g: Guest, n: MeshInstance3D, d: Dictionary) -> void: g.plate = n; g.dish = d; n.global_transform = plate_at(g.seat); n.reset_physics_interpolation(); Craft.hear("plate", n.global_position, -2.0); var b: Dictionary = G.cook.book.get(d.id, {}); if d.at != "theirs" and not b.is_empty() and not g.n in b["for"]: b["for"].append(g.n)
## The plates go round by themselves when nobody carries any: from hand to hand, along the table.
func _pass_on() -> void:
	var l := _hungry(); if l.is_empty(): return
	var g: Guest = l[0]; var ok := menu.filter(func(d: Dictionary) -> bool: return likes(g.n, d) >= 0); ok.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return likes(g.n, a) > likes(g.n, b)); var d: Dictionary = ok[0 if likes(g.n, ok[0]) > 0 else (g.seat * 3) % ok.size()]; var n := Cook.plate(d.id, d.fish.get("kind", "white")); add_child(n); _set_down(g, n, d)
func _hear(n: String, what: String, id: String) -> void:
	if not heard.has(n): heard[n] = {"yes": [], "no": false}
	if what == "no": heard[n].no = true
	elif not id in heard[n].yes: heard[n].yes.append(id)

# ---------------------------------------------------------------- the evening
func step(dt: float) -> void:
	_swing = maxf(0.0, _swing - dt * 0.35); if gong: gong.rotation.x = sin(t * 11.0 + _swing * 30.0) * 0.5 * _swing
	_eat_step(dt); for at: String in tables.keys():
		var q: Dictionary = tables[at]; if q.t > 0.0: q.t += dt; if q.t > 9.0 and not eaters.values().any(func(e: Dictionary) -> bool: return e.plate in q.plates) and (q.t > 90.0 or (q.plates as Array).all(func(n: Variant) -> bool: return not is_instance_valid(n) or float((n as Node).get_meta("left", 1.0)) < 0.1)): clear(at)      # washed up. What nobody touched is still in the pot, for the evening
	for p: Variant in hold.keys(): if not is_instance_valid(p) or not p in G.players or (p as Player).mode != "free" or (p as Player).in_fight or House.here(p) or act == "": drop(p)
	for p: Player in hold: _carry(p, hold[p][0])
	if act == "": return
	if G.main.state in ["title", "sleep"] or G.fight.state != "off" or G.visit.busy(): over(); return
	t += dt; _up = minf(1.0, _up + dt * 1.5); for i in set_.size(): if is_instance_valid(set_[i]) and not set_[i].has_meta("feast"): set_[i].scale.y = (1.25 if i >= 5 and i < 5 + menu.size() else 1.0) * clampf(smoothstep(0.0, 1.0, _up * 1.6 - 0.04 * i), 0.02, 1.0)
	for g: Guest in guests: if not g.here and g.k is Keeper and t > g.late: _sit(g)
	_idle += dt; _lines -= dt
	match act:
		"come": if guests.all(func(g: Guest) -> bool: return g.here) or t > 27.0: act = "serve"; _idle = 0.0
		"serve":
			if _idle > 7.0: _idle = 4.2; _pass_on()
			if guests.all(func(g: Guest) -> bool: return g.plate != null): act = "eat"; served = 0.0; var b: Npc = G.friends.npc("Bram"); G.ui.say(b, "Well. Look at this. Go on, then, before it gets cold.", 4.0); for g: Guest in guests: g.next = randf_range(1.0, 3.5)
		"eat":
			served += dt; var full := true
			for g: Guest in guests:
				var e := {"plate": g.plate, "u": g.u, "next": g.next, "spoon": g.spoon, "go": g.no.get("go", -1.0), "full": g.no.get("full", false)}; if chew(g.k, e, dt, 8.0): g.no.full = true; if g.k is Npc: (g.k as Npc).grips = {}; (g.k as Npc).cheer = 1.0
				g.u = e.u; g.next = e.next; g.spoon = e.get("spoon"); g.no.go = e.get("go", -1.0); if not g.no.get("full", false): full = false
			if _lines <= 0.0 and served > 2.5: _chat()
			if full and guests.all(func(g: Guest) -> bool: return g.said): _glow()
		"glow":
			served += dt; if randf() < dt * 0.9: var g: Guest = guests.pick_random(); G.fx.emit(Fx.NOTE, g.k.global_position + Vector3(0.1, 1.5, 0), Vector3(0.1, 0.4, 0), 1.8, 0.16, 0, 0.4, 0, Color(1, 0.85, 0.5)); if g.k is Npc: (g.k as Npc).wave = 0.0; G.sfx.play("hum", g.k.global_position, -14.0, randf_range(0.9, 1.15))
			var near := G.about().any(func(p: Player) -> bool: return not House.here(p) and G.flat(p.position - WEST).length() < (24.0 if p.mode == "sit" else 11.0)); _idle = 0.0 if near else _idle; if _idle > 14.0 or served > 260.0 and not G.players.any(func(p: Player) -> bool: return p.mode == "sit"): over()
## Everybody says one thing, and it is so.
func _chat() -> void:
	var l := guests.filter(func(g: Guest) -> bool: return not g.said and g.u > 0.2); if l.is_empty(): return
	var g: Guest = l[0]; g.said = true; _lines = 3.6; var s := line(g.n, g.dish); G.ui.say(g.k, s, 4.4); if g.k is Npc: Said.keep(g.n, s); G.sfx.play("say%d" % (randi() % 6), g.k.global_position + Vector3.UP, -7.0, (g.k as Npc).look.pitch)
	else: G.sfx.play("hum", g.k.global_position, -12.0, 0.9)
	if likes(g.n, g.dish) > 0: _hear(g.n, "yes", g.dish.id)
static func line(n: String, d: Dictionary) -> String:
	if likes(n, d) > 0: return TASTE[n].yes
	var by: String = " and ".join(d.by.slice(0, 2)) if d.by.size() < 3 else "All of you"; if by == "You": by = "You"
	if d.at == "theirs": return "%s brought this. I had seconds before you sat down." % by if not n in d.by else "I made that one. Gran's way. Do you like it?"
	var l: Array = []; var b: float = d.how.get("brown", -1.0); if b >= 0.0: l += SAYS[{"pale": "pale", "golden": "golden", "brown": "golden", "very dark": "dark", "black": "black"}[Heat.word(b)]]
	if float(d.how.get("caught", 0.0)) > 0.35: l += SAYS.caught
	if not (d.fish as Dictionary).is_empty() and d.fish.get("by", "") != "" and d.fish.get("where", "") != "": l += SAYS.fish
	if d.by.size() > 1: l += SAYS.two
	l += SAYS.plain; var s: String = l[absi(hash([n, d.id, d.day])) % l.size()]; return s.replace("{by}", by).replace("{who}", "You" if d.fish.get("by", "") == "You" else str(d.fish.get("by", ""))).replace("{fish}", Foods.fish_name(d.fish.get("kind", "white"))).replace("{where}", str(d.fish.get("where", "")))
func _glow() -> void:
	act = "glow"; served = 0.0; G.world.release_lanterns(7); G.sfx.ui("win", -8.0, 0.9); var plates := {}; for g: Guest in guests: plates[g.n] = g.dish.id
	var n := guests.size() + G.about().size(); var dish: String = Recipes.said(menu[0].id) if not menu.is_empty() else "supper"; for p in G.about(): G.days.fact("supper", plates.duplicate(), p); G.turn(p, G.main.task.bind("supper"))
	G.days.note("Rang for supper, and %s came. There was %s, and nobody went home hungry." % [Friends._count(guests.size()), dish]); var mine := menu.filter(func(d: Dictionary) -> bool: return d.at != "theirs"); for d: Dictionary in mine: G.goods.pay("story")
	for d: Dictionary in menu: # whoever brought something writes it down for you
		if d.at == "theirs" and not G.cook.knows(d.id): G.cook.known[d.id] = true; G.ui.toast("%s wrote the recipe for %s into your book." % [d.by[0], Recipes.said(d.id)], 5.0)
	var big := mine.size() > 4; G.cook.dishes.clear(); G.ui.banner(("The big supper: %s round one table" if big else "%s round one table") % (Friends._count(n) if big else Friends._cap(Friends._count(n))), "Stay as long as you like.", 6.0); G.main.save_game()
## The boards are put away, and everybody goes home.
func over() -> void:
	if act == "": return
	for g: Guest in guests:
		if is_instance_valid(g.spoon): g.spoon.queue_free()
		if is_instance_valid(g.plate): g.plate.queue_free()
		if g.k is Npc:
			var n := g.k as Npc; n.grips = {}; n.act = "stroll"; n.act_t = 3.0 + randf() * 6.0; n.goal = n.position; if n.mode == "sit": n.mode = "free"; n.position += place(g.seat).basis.z * 0.35
		elif g.k is Keeper: var k := g.k as Keeper; k.transform = g.was; k.yaw = g.was.basis.get_euler().y
	act = ""; guests.clear(); menu.clear(); for p: Variant in hold.keys(): drop(p)
	for p: Variant in eaters.keys(): if is_instance_valid(p) and (eaters[p].plate as Node) in set_: (p as Player).grips = {}; if (p as Player).mode == "sit": (p as Player).stand_up()
	for n in set_: if is_instance_valid(n): n.queue_free()
	for c: Dictionary in col: G.world.dyn.erase(c)
	set_.clear(); col.clear()
func morning() -> void: over(); for at: String in tables.keys(): clear(at)
func dump() -> Dictionary: return {"heard": heard.duplicate(true), "suppers": suppers}
func restore(d: Dictionary) -> void:
	over(); heard = {}; suppers = int(d.get("suppers", 0)); for n: String in d.get("heard", {}): if TASTE.has(n): heard[n] = {"yes": (d.heard[n].get("yes", []) as Array).filter(func(k: String) -> bool: return Recipes.BOOK.has(k)), "no": bool(d.heard[n].get("no", false))}
