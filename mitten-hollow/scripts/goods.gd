class_name Goods
extends Node3D
## What the shops sell, what is in the purse, and what everything does once it is yours.
## House rules: nothing ever sells out, no price ever goes up, nothing is on offer "today only", and there is nothing you cannot earn by playing.

const START := 20
## id, shop, what it is called, pine cones, kind, value, what it does.   Kinds: hat coat scarf (clothes), breath ball carry (yours alone), dog cat uni sled tune (one at a time, for everybody), extra decor (on or off), eat once (used up), book
const LIST := [
	["bun", "bakery", "Cinnamon bun", 4, "eat", 180, "Quick, warm hands for three minutes."], ["nuts", "bakery", "Roast chestnuts", 3, "eat", 120, "A pocketful of warm. You steam a little."], ["ginger", "bakery", "Gingerbread friends", 6, "eat", 60, "One for everybody close by."],
	["pie", "bakery", "Star apple pie", 8, "eat", 180, "Light feet: run faster for three minutes."], ["cloud", "bakery", "Cloud cake", 8, "eat", 180, "Hop much higher for three minutes."],
	["antlers", "hats", "Antlers", 18, "hat", 5, "Mind the doorways."], ["bunny", "hats", "Rabbit ears", 18, "hat", 6, "One of them flops."], ["topper", "hats", "Top hat", 22, "hat", 7, "For a snowman, or somebody like one."], ["crown", "hats", "Star crown", 40, "hat", 8, "It glows when it gets dark."],
	["wreath", "hats", "Flower wreath", 20, "hat", 9, "Summer, kept in a drawer."], ["wizard", "hats", "Wizard's hat", 30, "hat", 10, "Taller than Pip."],
	["mint", "coats", "Mint coat", 14, "coat", 8, "Fresh as a cold morning."], ["midnight", "coats", "Midnight coat", 14, "coat", 9, "Good for sneaking."], ["tangerine", "coats", "Tangerine coat", 14, "coat", 10, "They will see you coming."], ["lilac", "coats", "Lilac coat", 14, "coat", 11, "The colour of the snow at dusk."],
	["lime", "coats", "Lime scarf", 10, "scarf", 8, "Very awake."], ["lagoon", "coats", "Lagoon scarf", 10, "scarf", 9, "Like the pond in summer."], ["coral", "coats", "Coral scarf", 10, "scarf", 10, "Warm from both sides."], ["berry", "coats", "Blackberry scarf", 10, "scarf", 11, "Hides the jam."],
	["rosedrop", "sweets", "Rose drops", 8, "breath", "ff9ec2", "Your breath comes out pink."], ["mints", "sweets", "Frost mints", 8, "breath", "9fe8c4", "Your breath comes out green."], ["honeydrop", "sweets", "Honey drops", 8, "breath", "ffd36b", "Your breath comes out golden."], ["bluedrop", "sweets", "Blueberry drops", 8, "breath", "93b8ff", "Your breath comes out blue."],
	["rainbowdrop", "sweets", "Rainbow drops", 15, "breath", "rainbow", "A different colour every time."], ["pop", "sweets", "Popping candy", 12, "extra", "", "You land in a shower of sparks."],
	["b_pink", "balls", "Raspberry snow", 12, "ball", "ff9ec2", "Pink snowballs."], ["b_mint", "balls", "Mint snow", 12, "ball", "8fe0b8", "Green snowballs."], ["b_sky", "balls", "Sky snow", 12, "ball", "8fbcff", "Blue snowballs."], ["b_gold", "balls", "Gold dust snow", 20, "ball", "ffd257", "They trail sparks."],
	["b_rainbow", "balls", "Rainbow snow", 25, "ball", "rainbow", "Every one another colour."],
	["d_blue", "pets", "Blue bandana", 10, "dog", "4a6fb5", "For Biscuit."], ["d_gold", "pets", "Golden bandana", 14, "dog", "f0b040", "For Biscuit, on Sundays."], ["d_hat", "pets", "A hat for Biscuit", 20, "extra", "", "Pip has been asking for a while."], ["c_bell", "pets", "Collar with a tiny bell", 16, "extra", "", "For the cat. You'll hear it coming, if it wants you to."],
	["u_ribbon", "pets", "Ribbon for a mane", 15, "extra", "", "For somebody with a horn."],
	["s_night", "sleds", "Midnight paint", 15, "sled", "2f3b78", "With stars on."], ["s_gold", "sleds", "Golden paint", 25, "sled", "f0b94a", "Shines down the whole hill."], ["s_candy", "sleds", "Candy cane paint", 18, "sled", "candy", "Red and white, all the way round."], ["s_wax", "sleds", "Beeswax", 12, "extra", "", "Your sled runs a little faster."],
	["s_bells", "sleds", "Sleigh bells", 14, "extra", "", "They ring when you ride."],
	["t_lane", "music", "Lantern Lane", 20, "tune", "tune_lane", "The street's own tune, to take home."], ["t_waltz", "music", "Skater's Waltz", 20, "tune", "tune_waltz", "Round and round and round."], ["t_lullaby", "music", "Star's Lullaby", 20, "tune", "tune_lullaby", "Slow, and mostly stars."],
	["balloon", "toys", "Red balloon", 10, "carry", "balloon", "Follows you everywhere."], ["starball", "toys", "Star balloon", 16, "carry", "star", "Glows a little."], ["bubbles", "toys", "Bubble pipe", 12, "carry", "bubbles", "Stand still, and blow."], ["wheels", "toys", "Pinwheels", 14, "decor", "", "Six of them, turning by your door."],
	["train", "toys", "Toy train", 45, "decor", "", "Runs round the big pine, all day long."],
	["stars", "home", "Paper stars", 24, "decor", "", "Seven big ones over the green."], ["icelamps", "home", "Ice lanterns", 30, "decor", "", "Fourteen, all along the path to the lane."], ["birds", "home", "Robins' house", 18, "decor", "", "Two robins move in by your door."], ["swan", "home", "Ice swan", 35, "decor", "", "Sits by the pond and looks lovely."],
	["skylamp", "home", "Sky lantern", 4, "once", "", "Let one go. It takes a wish with it."], ["salts", "home", "Fire salts", 6, "once", "", "The campfire burns green and blue until morning."],
	["posy", "flowers", "A flower for a friend", 3, "once", "", "Give it to the next friend you talk to."], ["petals", "flowers", "A pocket of petals", 5, "once", "", "They fall behind you for three minutes."], ["roses", "flowers", "Winter roses", 15, "decor", "", "Two pots by your door, in bloom."],
	["k_snow", "books", "The Snow That Waited", 8, "book", 0, "A short one, about being early."], ["k_lamp", "books", "The Lamplighter's Ladder", 8, "book", 1, "About the last lamp in the street."], ["k_fox", "books", "What the Fox Carried", 8, "book", 2, "About asking."], ["k_star", "books", "How the Unicorn Got Lost", 8, "book", 3, "On purpose, it turns out."]]
## What no shop has. It comes in a parcel: see visit.gd.
const SANTA := [["globe", "santa", "A globe with the hollow in it", 0, "decor", "", "Nearly as big as a snowman. It snows in there all by itself."], ["canes", "santa", "Candy cane lights", 0, "decor", "", "Eight of them, all the way to your door."],
	["cracker", "santa", "A pair of nutcrackers", 0, "decor", "", "One on each side of your door. They never blink."], ["deerloon", "santa", "A reindeer balloon", 0, "carry", "deerloon", "It nods when you run."]]
const SHOP := {
	"bakery": ["The Warm Bun", "Crumb", ["Mind the tray. Everything's hot.", "I bake for the smell, really.", "One for now, and one for the walk?"]], "hats": ["The Top Shelf", "Tuft", ["Hats! For heads of all kinds!", "You have a very good head for a hat.", "Try it on. Try them ALL on."]],
	"coats": ["Woolgather", "Merino", ["I know where every bit of this wool comes from.", "Warm first. Pretty second. Both, if you ask me.", "Come in out of the wind. Well. Come closer."]], "sweets": ["Sugar & Frost", "Toffee", ["Breathe out. Go on. See?", "I've had four today. For quality.", "The mints are colder than the snow."]],
	"balls": ["The Snowball Works", "Flurry", ["Only the finest snow. I fell in it myself.", "Pink ones don't fly further. They just look it.", "Mind the floor. It's ice. I like it like that."]], "pets": ["Paws & Whiskers", "Burdock", ["Biscuit's been past. Twice. He can't read the sign.", "Cats don't shop. Cats are shopped for.", "Scratch behind the ears. Works on most of us."]],
	"sleds": ["Fast & Slow Sleds", "Plank", ["I tested the hill. The hill won.", "Paint makes it faster. I can't prove it.", "People come for the fast ones and take the slow ones. You see more."]], "music": ["The Music Box", "Minim", ["Shh... hear that? That's the shelf humming.", "I wind them all up in the morning. It takes till noon.", "Quiet ones are the hardest to write."]],
	"toys": ["Wind-Up", "Cog", ["Everything here goes round, up, or both.", "I fixed it. It wasn't broken. Now it's better.", "The train is never late. It has nowhere to be."]], "film": ["Silver & Light", "Glint", ["I collect shiny things. Then I found out some of them take pictures.", "Light is free. It's the film that costs.", "Come closer. No, to the picture, I mean."]], "home": ["Home & Hollow", "Lumen", ["A light in the window is a sentence, you know.", "I'm awake all night anyway. Somebody has to mind the lamps.", "Good evening. It's always evening somewhere."]],
	"grocer": ["The Full Basket", "Barley", ["Everything in here wants to be soup when it grows up.", "Take two carrots. One gets lonely.", "I keep a little of everything in my cheeks. Just in case."]],
	"flowers": ["The Petal Cart", "Thistle", ["Careful. The flowers are soft. I'm not.", "Give one away. It's what they're for.", "They grow in the greenhouse behind my house. In my hat, too."]], "books": ["The Little Book Cart", "Folio", ["I can't see you very well, but you sound like a reader.", "Short ones. For cold fingers.", "Borrow a chair. If you see one."]]}
const BOOKS := [
	["The Snow That Waited", "Once there was a snowflake that was ready before the others. It sat in its cloud with its coat on and its six arms folded and said: now?\n\nNot yet, said the cloud.\n\nIt asked again on Tuesday. It asked in the middle of the night. And then, because there was nothing else to do, it looked down. It saw a pond, and a dog, and a child putting one mitten on the wrong hand.\n\nWhen the cloud said: now, the snowflake nearly missed it. It had been busy looking. It fell right past the pond and the dog, and landed on the mitten. It was the only one that knew exactly where it was going."],
	["The Lamplighter's Ladder", "The old lamplighter had a ladder with eleven rungs and a street with twelve lamps. Every evening the last lamp stayed dark, because by then the ladder was tired. That is what the lamplighter said.\n\nOne evening a small voice in the dark asked: why don't you ever light this one?\n\nSo that you can see the stars from somewhere, said the lamplighter.\n\nThey stood there a while. It was a good dark. In the morning there was a chair under the twelfth lamp, and nobody has ever moved it."],
	["What the Fox Carried", "A fox carried a very big parcel through the snow. A hare asked: heavy? No, said the fox. A badger asked: heavy? Not at all, said the fox, a little further down.\n\nThen came a mouse, who did not ask whether it was heavy. The mouse asked: which end shall I take?\n\nThe fox thought about that for a long time. The front, please, said the fox.\n\nThey say a mouse can't carry much. But the fox told everybody that from there on the parcel weighed almost nothing."],
	["How the Unicorn Got Lost", "Everybody knows that unicorns never get lost. The horn points the way. So when a unicorn turned up in the hollow one winter with snow up to its knees, people were surprised.\n\nAre you lost? they asked.\n\nYes, said the unicorn, and lay down by the fire. In the morning they showed it the way out: past the pond, up the hill, left at the moon. The unicorn thanked them and walked round in a circle and came back at supper time.\n\nLost again? they said.\n\nHopelessly, said the unicorn, and moved over a little, so that there was room."]]
## What a day in the snow is worth: cones, and how many times a day. Enough for a treat every day, and no reason to do anything a hundred times.
const PAY := {"trees": [1, 12], "snowman": [3, 3], "angel": [1, 2], "sled": [2, 4], "down": [4, 5], "skate": [2, 3], "fight": [4, 3], "mittens": [6, 8], "ding": [1, 2], "view": [2, 1], "stars": [2, 1], "line": [3, 9], "goodday": [8, 1], "photo": [1, 10], "errand": [8, 6], "gift": [4, 1], "fish": [2, 6], "story": [6, 5], "santa": [12, 9], "sleigh": [1, 8], "uni": [1, 2], "ride": [2, 2]}

var cones := START; var own := {}; var use := {}; var paid := {}; var been := false; var posies := 0; var salted := false; var given := {}; var _hint := 80.0
var wild: Array = []             # cones lying about under the pines this morning
var _cone: ArrayMesh; var _things := {}; var _mats := {}; var _ride := 0.0; var _tw := 0.0; var _balls := {}

## The films on the shelf: their names and looks are written down in gear.gd.
static func films() -> Array: return Gear.ROLLS.slice(1).map(func(f: String) -> Array: var q: Dictionary = Gear.FILMS[f]; return ["f_" + f, "film", Gear.named(q), q.price, "film", f, q.say])
static func item(id: String) -> Array:
	for q: Array in LIST + SANTA + films(): if q[0] == id: return q
	return []
## What it is called in the middle of a sentence. The diary keeps the name on the label.
static func spoken(label: String) -> String:
	for q: Array in LIST + SANTA + films():
		if q[2] != label: continue
		if q[4] == "book": return "\"%s\"" % label
		if q[4] == "tune": return {"tune_lane": "the street's own tune"}.get(q[5], "the " + label)
	return "a" + label.substr(1) if label.begins_with("A ") else "the " + label.to_lower()
static func of(shop: String) -> Array: return films() if shop == "film" else LIST.filter(func(q: Array) -> bool: return q[1] == shop)
static func keeps(q: Array) -> bool: return not q[4] in ["eat", "once"]
func has(id: String) -> bool: return own.has(id)
## Clothes on the peg: the first ones have always been yours, the others hang in the shops until you take them home.
func wearable(kind: String, i: int) -> bool:
	if i < {"coat": 8, "scarf": 8, "hat": 5}[kind]: return true
	if kind == "hat" and i == Kid.SANTA_HAT: return own.has("redhat")
	return LIST.any(func(q: Array) -> bool: return q[4] == kind and int(q[5]) == i and own.has(q[0]))
func next(kind: String, i: int, step: int) -> int:
	var n: int = {"coat": G.COATS, "scarf": G.SCARVES, "hat": G.HATS}[kind].size(); i = posmod(i + step, n)
	while not wearable(kind, i): i = posmod(i + step, n)
	return i

# ---------------------------------------------------------------- the purse
func earn(n: int, at := Vector3.INF) -> void:
	if G.main._guide != 1 and not Lesson.knows(G.player, "cones"): Lesson.learn(G.player, "cones"); G.ui.toast("Pine cones! You pay with them in the little shops behind the pines.", 5.0)      # not in the middle of the first lesson
	cones += n; G.ui.purse(n); G.sfx.ui("point", -9.0, 1.25); if at != Vector3.INF: for i in mini(n, 8): G.fx.emit(Fx.CLUMP, at + Fx.rnd(0.2), Vector3(randf_range(-1, 1), 2.2, randf_range(-1, 1)), 0.8, 0.07, 6.0, 0.5, 0.0, Color("8a5a3a"))
## Something you did is worth a few cones, up to a point.
func pay(what: String, k := 1) -> void:
	if not PAY.has(what) or G.main.state == "title": return
	var q: Array = PAY[what]; var left: int = mini(k, q[1] - int(paid.get(what, 0))); if left <= 0: return
	paid[what] = int(paid.get(what, 0)) + left; earn(q[0] * left)

## Take it home, or use what is already yours. Returns what to say.
func take(id: String) -> String:
	var q := item(id); var p := G.player
	if not has(id):
		if cones < q[3]: return "%d more pine cones and it's yours. It isn't going anywhere." % (q[3] - cones)
		cones -= q[3]; G.sfx.ui("done", -4.0, 1.1); G.days.tally("spent", q[3]); if keeps(q): own[id] = true; G.days.fact("bought", q[2])
		if not keeps(q): return _use(q, p)
		if q[4] == "book": return ""
		put_on(q, p, true); return {"hat": "It suits you.", "coat": "Warm as toast.", "scarf": "Lovely with the coat.", "decor": "It will be there when you get home.", "film": "It's in the camera. It never runs out, I looked into that."}.get(q[4], "It's yours.")
	put_on(q, p, not on(q, p)); return ""

func on(q: Array, p: Player) -> bool:
	match q[4]:
		"hat": return p.outfit[2] == q[5]
		"coat": return p.outfit[0] == q[5]
		"scarf": return p.outfit[1] == q[5]
		"breath", "ball", "carry": return p.kit.get(q[4], "") == q[0]
		"film": return G.snap.bag(p).film == q[5]
		"extra", "decor": return use.get(q[0], false)
		"book": return false
	return use.get(q[4], "") == q[0]
func put_on(q: Array, p: Player, yes: bool) -> void:
	match q[4]:
		"hat", "coat", "scarf":
			var i: int = {"coat": 0, "scarf": 1, "hat": 2}[q[4]]; p.outfit[i] = q[5] if yes else [p.peg, p.peg, 0][i]; if i == 0: p.outfit[0] = G.party.free_coat(p.outfit[0], 1, p)
			
			G.party._keep(); G.main.dress(p); G.party._name(); G.split.renamed()
		"breath", "ball", "carry": p.kit[q[4]] = q[0] if yes else ""; carry(p)
		"film": G.snap.bag(p).film = q[5] if yes else "gold"
		"extra", "decor": use[q[0]] = yes; furnish()
		"book": pass
		_: use[q[4]] = q[0] if yes else ""; furnish()
	G.main.save_game()

func wear_hat(p: Player, i: int) -> void: p.outfit[2] = i; G.party._keep(); G.main.dress(p); G.split.renamed()

func _use(q: Array, p: Player) -> String:
	G.sfx.play("sip", p.position, -4.0, 1.1); G.fx.sparkle(p.chest(), 10); G.main.save_game.call_deferred()
	match q[0]:
		"bun", "nuts": p.warm = maxf(p.warm, q[5]); p.steam = 20.0 if q[0] == "bun" else 120.0; return "Mmm. Warm all the way down to the mittens."
		"pie": p.zest = q[5]; return "Your feet feel like somebody else's. Somebody quick."
		"cloud": p.spring = q[5]; return "Mostly air. So are you, now."
		"ginger":
			var n := 0; for k: Kid in G.kids: if k != p and k.position.distance_to(p.position) < 14.0 and not k.in_fight: n += 1; k.cheer = 2.4; G.fx.hearts(k.position + Vector3.UP * 1.5, 3)
			p.warm = maxf(p.warm, q[5]); G.dog.happy = 4.0; return "Nobody here but you. More for you, then." if n == 0 else ("Shared with one friend." if n == 1 else "Shared with %d friends." % n)
		"skylamp": G.world.release_lanterns(1); (G.world.lanterns[-1].node as Node3D).position = p.position + Vector3.UP * 1.6; G.world.lanterns[-1].t = 0.0; G.days.fact("wish", true); return "Up it goes. Don't tell anybody what you wished."
		"salts": salted = true; furnish(); return "Look at the campfire when you get home."
		"posy": posies += 1; return "Give it to the next friend you talk to." if posies == 1 else "That's %d. For the next friends you talk to." % posies
		"petals": p.petals = 180.0; return "Off you go. Look back now and then."
	return ""

## The flower finds its friend.
func give_posy(n: Npc) -> String:
	if posies < 1: return ""
	posies -= 1; given[n.kname] = true; G.fx.hearts(n.position + Vector3.UP * 1.6, 8); n.cheer = 2.0; G.days.fact("posy", n.kname); G.days._add(G.days.mine(), "posies", n.kname, 1.0); G.main.save_game()
	return G.friends.choose(Lines.POSY[n.kname], n.kname)

# ---------------------------------------------------------------- mornings
func morning() -> void:
	paid = {}; given = {}; salted = false; _hint = 80.0; furnish(); scatter()
## Ten cones lie under the pines each day. Which pines depends on the day, so they are not where they were.
func scatter() -> void:
	for q: Dictionary in wild: q.node.queue_free()
	wild = []; var r := RandomNumberGenerator.new(); r.seed = hash([G.days.sow, G.days.n, "cones"]); var trees := G.world.trees.filter(func(t: Dictionary) -> bool: return Vector2(t.pos.x, t.pos.z).length() < 46.0 or Lane.off(t.pos.x, t.pos.z) < 6.0)
	if _cone == null: var m := MK.new(); cone(m); _cone = Vox.build(Vox.outward(Vox.new().sample(m, 0.03).arrays(0.03), true), G.lined(0.6))
	for i in 200:
		if wild.size() >= 10 or trees.is_empty(): break
		var t: Dictionary = trees[r.randi() % trees.size()]; var a := r.randf() * TAU; var x: float = t.pos.x + cos(a) * (t.wide + 0.5); var z: float = t.pos.z + sin(a) * (t.wide + 0.5)
		if not G.world.touch(G.world.at(x, z, 0.3), 0.4).is_empty() or G.world.on_pond(x, z) or World.within(x, z) != Vector2(x, z) or wild.any(func(q: Dictionary) -> bool: return Vector2(q.p.x - x, q.p.z - z).length() < 8.0): continue
		var n := MeshInstance3D.new(); n.mesh = _cone; n.layers = 3; n.position = Vector3(x, G.world.top(x, z) + 0.06, z); n.rotation = Vector3(1.2, a, 0.2); add_child(n); wild.append({"p": n.position, "node": n})
static func cone(m: MK) -> void:
	m.of(MK.WOOD); for k in 6: var y := k * 0.045; var r: float = [0.05, 0.085, 0.095, 0.085, 0.065, 0.035][k]; m.lathe([Vector2(0.001, y - 0.01), Vector2(r, y), Vector2(r * 0.6, y + 0.05), Vector2(0.001, y + 0.05)], Transform3D(), Color("8a5a3a") if k % 2 else Color("a26d45"), 10, 0, 0, 5, 0.12)

func _process(dt: float) -> void:
	if G.main.state != "play": return
	for i in range(wild.size() - 1, -1, -1):
		var q: Dictionary = wild[i]; for p in G.players: if G.flat(p.position - q.p).length() < 0.75 and p.position.y < q.p.y + 1.2: q.node.queue_free(); wild.remove_at(i); earn(1, q.p); break
	for p in G.players: _trail(p, dt)
	_decor(dt); if not been and G.fight.state == "off" and G.main._guide != 1 and G.visit.act == "": _hint -= dt; if _hint < 0.0: _hint = 400.0; G.ui.toast("There are lights behind the pines. Follow the lamps past the yellow sign.", 6.0)
	for p in G.players: if not been and p.mode != "sleigh" and Lane.inside(p.position): been = true; G.turn(p, func() -> void: G.ui.banner("Lantern Lane", "Twelve little shops, and somebody at the far end.", 6.0)); G.sfx.ui("win", -8.0); G.main.save_game()

func fizz(p: Vector3) -> void: for i in 16: G.fx.emit(Fx.SPARK, p + Vector3.UP * 0.1, Vector3.UP * randf_range(1.0, 3.2) + Fx.rnd(1.4), randf_range(0.4, 0.9), 0.10, 5.0, 0.4, 0.0, Color(BOW.pick_random() as String).lightened(0.2))

## Petals, bubbles, sparks and the thing on a string.
func _trail(p: Player, dt: float) -> void:
	p.petals = maxf(0.0, p.petals - dt); p.zest = maxf(0.0, p.zest - dt); p.spring = maxf(0.0, p.spring - dt); p.steam = maxf(0.0, p.steam - dt)
	if p.petals > 0.0 and p.vel.length() > 0.6 and randf() < dt * 14.0: G.fx.emit(Fx.CLUMP, p.position + Vector3(randf_range(-0.3, 0.3), 1.1, randf_range(-0.3, 0.3)), Vector3(randf_range(-0.6, 0.6), 0.5, randf_range(-0.6, 0.6)), 2.6, 0.055, 0.8, 1.5, 0.0, [Color("ff9ec2"), Color("fff3f6"), Color("ffc0d8")].pick_random())
	if p.zest > 0.0 and p.vel.length() > 3.0 and randf() < dt * 9.0: G.fx.emit(Fx.SPARK, p.position + Vector3.UP * 0.15 + Fx.rnd(0.15), -p.vel * 0.15 + Vector3.UP * 0.4, 0.7, 0.08, 0.0, 0.5, 0.0, Color(1.0, 0.8, 0.45))
	if p.steam > 0.0 and randf() < dt * 3.0: G.fx.emit(Fx.SMOKE, p.chest() + Fx.rnd(0.2), Vector3(0, 0.5, 0), 1.3, 0.08, -0.05, 0.6, 0.18, Color(1, 1, 1, 0.35))
	var what: String = p.kit.get("carry", "")
	if what == "bubbles" and p.vel.length() < 0.3 and p.mode in ["free", "sit"] and p.idle > 1.2 and randf() < dt * 5.0:
		var o := p.head.global_position + G.fwd(p.yaw) * 0.34 + Vector3.DOWN * 0.05; G.fx.emit(Fx.RING, o, G.fwd(p.yaw) * randf_range(0.3, 0.8) + Vector3(randf_range(-0.2, 0.2), randf_range(0.15, 0.5), randf_range(-0.2, 0.2)), randf_range(2.0, 3.6), randf_range(0.05, 0.12), -0.12, 0.7, 0.0, [Color(0.75, 0.92, 1, 0.8), Color(1, 0.8, 0.95, 0.8), Color(0.85, 1, 0.85, 0.8)].pick_random())
	if not _balls.has(p): return
	var b: Dictionary = _balls[p]; var hand: Vector3 = p.shown() + Basis(Vector3.UP, p.yaw) * Vector3(-0.24, p.saddle() + 0.72 * p.size, 0.05); var goal := hand + Vector3(sin(_tw * 0.9) * 0.12, 0.95 + 0.05 * sin(_tw * 1.7), cos(_tw * 0.7) * 0.12) - p.vel * 0.10
	b.p = G.dampv(b.p, goal, 5.0, dt) if (b.p as Vector3).distance_to(goal) < 4.0 else goal; b.node.position = b.p; var d: Vector3 = b.p - hand; b.node.rotation = Vector3(d.z * 0.5, p.yaw, -d.x * 0.5)
	var s: MeshInstance3D = b.string; s.position = hand.lerp(b.p, 0.5); s.basis = Basis(Quaternion(Vector3.UP, d.normalized())) * Basis.from_scale(Vector3(1, d.length(), 1)); b.node.visible = p.mode != "angel" and p.visible; s.visible = b.node.visible

func carry(p: Player) -> void:
	if _balls.has(p): _balls[p].node.queue_free(); _balls[p].string.queue_free(); _balls.erase(p)
	var id: String = p.kit.get("carry", ""); if id not in ["balloon", "starball", "deerloon"]: return
	var m := MK.new(); if id == "balloon": m.of(MK.GLAZE).ball(Vector3(0, 0.26, 0), Vector3(0.20, 0.25, 0.20), Color("e0483f"), 14, 0.08).cyl(Vector3(0, -0.02, 0), Vector3(0, 0.03, 0), 0.045, 0.02, Color("b93a33"), 7)
	elif id == "deerloon": # somebody has blown Noodle up
		m.of(MK.GLAZE).ball(Vector3(0, 0.27, 0), Vector3(0.21, 0.23, 0.20), Color("a8734c"), 14, 0.06).ball(Vector3(0, 0.20, -0.17), Vector3(0.11, 0.085, 0.09), Color("f0dfc4"), 11, 0.06).ball(Vector3(0, 0.235, -0.255), Vector3(0.036, 0.028, 0.02), Color("3a2a2c"), 8).cyl(Vector3(0, 0.0, 0), Vector3(0, 0.05, 0), 0.045, 0.02, Color("8a5a3a"), 7)
		for q: float in [-1.0, 1.0]: m.of(MK.PLAIN).ball(Vector3(q * 0.085, 0.33, -0.175), Vector3(0.026, 0.034, 0.016), Color("2a1c1c"), 8).of(MK.GLAZE).tube([Vector3(q * 0.08, 0.46, 0), Vector3(q * 0.17, 0.60, 0.02), Vector3(q * 0.16, 0.76, 0)], 0.024, Color("e8d3a4"), 7, 0.1).cyl(Vector3(q * 0.165, 0.60, 0.02), Vector3(q * 0.27, 0.67, 0.02), 0.022, 0.016, Color("e8d3a4"), 6, 0.1).ball(Vector3(q * 0.21, 0.38, 0.02), Vector3(0.075, 0.032, 0.04), Color("a8734c"), 8, 0.06, 0, Vector3(0, 0, q * 0.3))
	else: Lane.star(m, Vector3(0, 0.28, 0), 0.30, Color("ffd873"), 1.1)
	var n := m.cubes(0.03, G.lined(0.4), true, true); add_child(n); var s := MeshInstance3D.new(); var c := BoxMesh.new(); c.size = Vector3(0.012, 1.0, 0.012); s.mesh = c; s.material_override = G.soft(0.0); (s.material_override as ShaderMaterial).set_shader_parameter("tint", Color("f3ead9")); s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(s)
	n.position = p.position + Vector3.UP * 1.8; _balls[p] = {"node": n, "string": s, "p": n.position}
func lose(p: Player) -> void: if _balls.has(p): _balls[p].node.queue_free(); _balls[p].string.queue_free(); _balls.erase(p)
## The pockets go with the coat: whoever comes back finds their own sweets in them.
var kits: Array = range(Party.MOST).map(func(_i: int) -> Dictionary: return {"breath": "", "ball": "", "carry": ""})
func pockets(p: Player) -> void: p.kit = kits[p.peg]; carry(p)

const BOW := ["ff9ec2", "ffb37a", "ffe07a", "9fe8b0", "93b8ff", "c9a3f0"]
static func hue(v: Variant) -> Color: return Color(BOW.pick_random() as String) if v == "rainbow" else Color(v as String)
## The colour of a snowball about to be thrown, or white.
func snow_of(p: Kid) -> Color: return hue(item(p.kit.ball)[5]) if p is Player and p.kit.get("ball", "") != "" else Color.WHITE
func paint_of(c: Color) -> Material:
	if c == Color.WHITE: return null
	if not _mats.has(c): var m := G.lined(0.55); m.set_shader_parameter("tint", c); _mats[c] = m
	return _mats[c]
func breath_of(p: Kid) -> Color: return hue(item(p.kit.breath)[5]) if p is Player and p.kit.get("breath", "") != "" else Color.WHITE

# ---------------------------------------------------------------- what you have brought home
## Shows and hides everything that stands about, and dresses the animals and the sled.
func furnish() -> void:
	for id: String in ["wheels", "train", "stars", "icelamps", "birds", "swan", "roses", "globe", "canes", "cracker"]:
		var yes: bool = use.get(id, false); if yes and not _things.has(id): _things[id] = call("_make_" + id)
		if _things.has(id): for n: Node3D in _things[id]: n.visible = yes
	G.dog.wear(use.get("dog", ""), use.get("d_hat", false)); G.cat.wear(use.get("c_bell", false)); if G.uni: G.uni.wear(use.get("u_ribbon", false))
	for s in G.main.sleds.slice(0, 1): s.paint(item(use.sled)[5] if use.get("sled", "") != "" else "")
	for l: Dictionary in G.world.lamps: if l.has("fire"): l.col = Color("48d6a8") if salted else Color("ff8a3a")
	RenderingServer.global_shader_parameter_set("g_salt", 1.0 if salted else 0.0)
func _put(m: MK, s: float, at: Vector3, yaw := 0.0) -> MeshInstance3D: var n := m.cubes(s, G.soft_mat); n.position = at; n.rotation.y = yaw; add_child(n); return n
func _door(x: float, z: float) -> Vector3: var p: Vector3 = G.days.home * Vector3(x, 0, z); return G.world.at(p.x, p.z)

func _make_wheels() -> Array:
	var o := []
	for i in 6:
		var at := _door([-2.6, -2.6, -2.6, 2.6, 2.6, 2.6][i], 4.2 + (i % 3) * 1.3); var pole := MK.new().of(MK.WOOD).cyl(Vector3.ZERO, Vector3(0, 0.75, 0), 0.02, 0.02, Color("f3ead9"), 5); o.append(_put(pole, 0.025, at))
		var m := MK.new().of(MK.CLOTH); for k in 4: var a := k * PI / 2; for j in 5: var u := (j + 1) / 5.0; m.ball(Vector3(cos(a + u * 0.5) * u * 0.21, sin(a + u * 0.5) * u * 0.21, 0), Vector3(0.045, 0.045, 0.016), Color(BOW[(i + k) % 6] as String), 7)
		m.of(MK.BRASS).ball(Vector3(0, 0, 0.02), Vector3.ONE * 0.03, Color("f0c050"), 7); var w := _put(m, 0.025, at + Vector3(0, 0.75, 0) + G.days.home.basis.z * 0.04, G.days.home.basis.get_euler().y); w.set_meta("spin", 1.0 + 0.3 * (i % 3)); o.append(w)
	return o
func _make_roses() -> Array:
	var o := []; for x: float in [-1.75, 1.75]:
		var m := MK.new().of(MK.STONE).lathe([Vector2(0.001, 0), Vector2(0.16, 0), Vector2(0.23, 0.30), Vector2(0.20, 0.32), Vector2(0.001, 0.28)], Transform3D(), Color("c98a6a"), 12); var r := RandomNumberGenerator.new(); r.seed = 3
		m.of(MK.NEEDLE).ball(Vector3(0, 0.46, 0), Vector3(0.25, 0.20, 0.25), Color("3f7a52"), 12); for i in 16: var a := i * 2.4; var y := r.randf_range(-0.2, 0.9); var k := sqrt(maxf(0.0, 1.0 - y * y)); m.of(MK.EAR).ball(Vector3(cos(a) * 0.26 * k, 0.46 + y * 0.21, sin(a) * 0.26 * k), Vector3.ONE * 0.055, Color("ff8fb2") if i % 3 else Color("fff0f4"), 7, 0.05)
		o.append(_put(m, 0.03, _door(x, 3.55)))
	return o
func _make_birds() -> Array:
	var at := _door(3.4, 3.4); var m := MK.new().of(MK.WOOD).cyl(Vector3.ZERO, Vector3(0, 1.45, 0), 0.05, 0.045, World.LOG, 7).box(Transform3D(Basis(), Vector3(0, 1.62, 0)), Vector3(0.17, 0.17, 0.15), 0.02, Color("5f86d1")); var y := G.days.home.basis.get_euler().y
	for q: float in [-1.0, 1.0]: m.box(Transform3D(Basis(Vector3.BACK, -q * 0.75), Vector3(q * 0.10, 1.86, 0)), Vector3(0.17, 0.025, 0.20), 0.01, Color("d9534a")); m.box(Transform3D(Basis(Vector3.BACK, -q * 0.75), Vector3(q * 0.115, 1.90, 0)), Vector3(0.18, 0.03, 0.21), 0.02, G.SNOW)
	m.of(MK.PLAIN).ball(Vector3(0, 1.64, 0.15), Vector3(0.055, 0.055, 0.02), Color("2c2230"), 9).of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 1.47, 0.12)), Vector3(0.26, 0.018, 0.14), 0.01, World.LOG2); var o := [_put(m, 0.03, at, y)]
	for x: float in [-0.15, 0.13]:
		var b := MK.new().of(MK.FUR).ball(Vector3(0, 0.07, 0), Vector3(0.055, 0.058, 0.07), Color("7a5a44"), 9).ball(Vector3(0, 0.065, 0.028), Vector3(0.046, 0.05, 0.05), Color("e0643a"), 9).ball(Vector3(0, 0.13, 0.03), Vector3(0.042, 0.04, 0.042), Color("7a5a44"), 8).box(Transform3D(Basis(Vector3.RIGHT, 0.3), Vector3(0, 0.07, -0.09)), Vector3(0.018, 0.008, 0.045), 0.004, Color("5a4234"))
		b.of(MK.PLAIN).ball(Vector3(0, 0.128, 0.078), Vector3(0.01, 0.01, 0.018), Color("e8b04a"), 6); for q: float in [-1.0, 1.0]: b.ball(Vector3(q * 0.032, 0.142, 0.055), Vector3.ONE * 0.010, Color("20181c"), 5)
		var n := _put(b, 0.0135, at + G.days.home.basis * Vector3(x, 1.49, 0.18), y + x * 3.0); n.set_meta("hop", x); o.append(n)
	return o
func _make_swan() -> Array:
	var ice := Color("c4e6f7"); var m := MK.new().of(MK.GLAZE).box(Transform3D(Basis(), Vector3(0, 0.14, 0)), Vector3(0.52, 0.16, 0.36), 0.05, ice.darkened(0.06), 0.05).ball(Vector3(0, 0.50, 0), Vector3(0.44, 0.24, 0.24), ice, 16, 0.10)
	m.tube([Vector3(0.36, 0.55, 0), Vector3(0.54, 0.80, 0), Vector3(0.46, 1.08, 0), Vector3(0.50, 1.24, 0), Vector3(0.62, 1.26, 0)], 0.075, ice, 9, 0.10).cyl(Vector3(0.66, 1.25, 0), Vector3(0.80, 1.18, 0), 0.04, 0.015, Color("f0c78a"), 7, 0.1)
	for q: float in [-1.0, 1.0]: for i in 4: m.ball(Vector3(-0.12 - i * 0.10, 0.62 + i * 0.075, q * (0.20 + i * 0.01)), Vector3(0.24, 0.10, 0.045), ice.lightened(0.15), 9, 0.12, 0, Vector3(0, 0, -0.5))
	return [_put(m, 0.04, G.world.at(-21.2, 6.2), 2.6)]
func _make_globe() -> Array:
	var at := _door(3.5, 6.3); var y := G.days.home.basis.get_euler().y; var m := MK.new().of(MK.WOOD).lathe([Vector2(0.001, 0), Vector2(0.52, 0), Vector2(0.55, 0.10), Vector2(0.44, 0.22), Vector2(0.42, 0.30), Vector2(0.001, 0.30)], Transform3D(), Color("8a4f3a"), 20).of(MK.BRASS).torus(Vector3(0, 0.27, 0), 0.44, 0.030, Color("f0c050"), 28, 6)
	m.of(MK.PLAIN).ball(Vector3(0, 0.30, 0), Vector3(0.44, 0.16, 0.44), G.SNOW, 16).of(MK.WOOD).box(Transform3D(Basis(), Vector3(0.05, 0.56, 0.02)), Vector3(0.15, 0.10, 0.12), 0.01, Color("9a5a3a")).of(MK.GLASS).box(Transform3D(Basis(), Vector3(0.05, 0.55, 0.142)), Vector3(0.035, 0.040, 0.008), 0.004, Color("ffd27a"), 1.4).of(MK.PLAIN)
	for q: float in [-1.0, 1.0]: m.box(Transform3D(Basis(Vector3.BACK, -q * 0.75), Vector3(0.05 + q * 0.085, 0.71, 0.02)), Vector3(0.13, 0.022, 0.15), 0.01, Color("f4f7ff"))
	m.of(MK.NEEDLE); for i in 3: m.cyl(Vector3(-0.21, 0.44 + i * 0.10, -0.06), Vector3(-0.21, 0.60 + i * 0.10, -0.06), 0.12 - i * 0.03, 0.02, Color("3f7a52"), 9)
	for i in 3: # the glass itself is hard to see. That is how you know that it is good glass
		var arc := []; var turn := i * PI / 3.0; for j in 17: var a := lerpf(-0.42, PI + 0.42, j / 16.0); arc.append(Vector3(0, 0.72, 0) + Vector3(cos(a) * cos(turn), sin(a), cos(a) * sin(turn)) * 0.53)
		m.of(MK.GLASS).tube(arc, 0.012, Color("a9cfe6"), 5, 0.22)
	m.of(MK.BRASS).ball(Vector3(0, 1.27, 0), Vector3.ONE * 0.045, Color("f0c050"), 9)
	var o := [_put(m, 0.03, at, y)]; var f := MK.new().of(MK.PLAIN); var r := RandomNumberGenerator.new(); r.seed = 5
	for i in 34: var v := Vector3(r.randf_range(-1, 1), r.randf_range(-0.1, 1), r.randf_range(-1, 1)); if v.length() < 0.95: f.ball(v * 0.44 + Vector3(0, 0.12, 0), Vector3.ONE * 0.013, Color.WHITE, 5, 0.5)
	var snow := _put(f, 0.026, at + Vector3.UP * 0.62, y); snow.set_meta("sway", 1.0); snow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; o.append(snow)
	var g := MeshInstance3D.new(); var b := SphereMesh.new(); b.radius = 0.52; b.height = 1.04; b.radial_segments = 28; b.rings = 14; g.mesh = b; var gm := StandardMaterial3D.new(); gm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; gm.albedo_color = Color(0.80, 0.90, 1.0, 0.20); gm.roughness = 0.04; gm.metallic_specular = 0.9; gm.rim_enabled = true; gm.rim = 0.7; g.material_override = gm; g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; g.position = at + Vector3.UP * 0.72; add_child(g); o.append(g)
	return o
func _make_canes() -> Array:
	var o := []; var m := MK.new().of(MK.GLAZE); var pts: Array[Vector3] = [Vector3(0, 0, 0), Vector3(0, 0.78, 0)]; for i in 9: var a := PI - i * PI * 1.12 / 8.0; pts.append(Vector3(0.15 + cos(a) * 0.15, 0.80 + sin(a) * 0.15, 0))
	var c := Curve3D.new(); for p in pts: c.add_point(p)
	var l := c.get_baked_length(); for i in 22: var u := l * i / 22.0; m.cyl(c.sample_baked(u), c.sample_baked(minf(l, u + l / 22.0 + 0.004)), 0.046, 0.046, Color("e0483f") if i % 2 == 0 else Color("fff8f0"), 9, 0.30)
	var mesh: ArrayMesh = MK.only(m.cubes(0.026, G.soft_mat)); var y := G.days.home.basis.get_euler().y
	for i in 8: var q: float = -1.0 if i % 2 == 0 else 1.0; var n := MeshInstance3D.new(); n.mesh = mesh; n.position = _door(q * 1.55, 5.3 + (i / 2) * 1.25); n.rotation.y = y + (PI if q > 0.0 else 0.0); add_child(n); o.append(n)
	return o
func _make_cracker() -> Array:
	var o := []; for x: float in [-1.22, 1.22]:
		var red := Color("cf3a36") if x < 0.0 else Color("35508f"); var m := MK.new().of(MK.WOOD).box(Transform3D(Basis(), Vector3(0, 0.05, 0)), Vector3(0.20, 0.05, 0.17), 0.01, Color("3f7f5c")); var gold := Color("f0c050")
		for q: float in [-1.0, 1.0]: m.of(MK.GLAZE).cyl(Vector3(q * 0.075, 0.10, 0), Vector3(q * 0.075, 0.46, 0), 0.058, 0.055, Color("fff6ea"), 9).box(Transform3D(Basis(), Vector3(q * 0.075, 0.13, 0.025)), Vector3(0.062, 0.035, 0.085), 0.01, Color("2f2a30")).cyl(Vector3(q * 0.21, 0.82, 0), Vector3(q * 0.23, 0.52, 0.02), 0.050, 0.045, red, 9).ball(Vector3(q * 0.23, 0.49, 0.02), Vector3(0.05, 0.05, 0.05), Color("fff6ea"), 8).ball(Vector3(q * 0.19, 0.86, 0), Vector3(0.075, 0.035, 0.07), gold, 9)
		m.cyl(Vector3(0, 0.46, 0), Vector3(0, 0.86, 0), 0.155, 0.150, red, 14).cyl(Vector3(0, 0.52, 0), Vector3(0, 0.57, 0), 0.163, 0.163, Color("2f2a30"), 14); for i in 3: m.ball(Vector3(0, 0.63 + i * 0.075, 0.150), Vector3.ONE * 0.020, gold, 7)
		m.of(MK.WOOD).cyl(Vector3(0, 0.88, 0), Vector3(0, 1.10, 0), 0.115, 0.115, Color("f2cfa4"), 13).of(MK.FUR).ball(Vector3(0, 0.90, 0.075), Vector3(0.085, 0.080, 0.055), Color("fffaf2"), 10).of(MK.PLAIN).box(Transform3D(Basis(), Vector3(0, 0.965, 0.108)), Vector3(0.055, 0.022, 0.016), 0.004, Color("fffdf6")).ball(Vector3(0, 1.015, 0.120), Vector3(0.018, 0.022, 0.022), Color("e58c74"), 7)
		for q: float in [-1.0, 1.0]: m.ball(Vector3(q * 0.045, 1.050, 0.105), Vector3(0.018, 0.022, 0.014), Color("2a1c24"), 7).ball(Vector3(q * 0.030, 0.992, 0.122), Vector3(0.034, 0.012, 0.012), Color("4a2f28"), 7)
		m.of(MK.FUR).cyl(Vector3(0, 1.10, 0), Vector3(0, 1.36, 0), 0.128, 0.135, Color("2f2a30"), 14).of(MK.BRASS).box(Transform3D(Basis(), Vector3(0, 1.20, 0.128)), Vector3(0.042, 0.050, 0.012), 0.006, gold); o.append(_put(m, 0.026, _door(x, 3.62), G.days.home.basis.get_euler().y))
	return o
func _make_icelamps() -> Array:
	var o := []; var m := MK.new().of(MK.GLAZE).lathe([Vector2(0.001, 0), Vector2(0.15, 0), Vector2(0.17, 0.26), Vector2(0.13, 0.27), Vector2(0.11, 0.12), Vector2(0.001, 0.12)], Transform3D(), Color("bfe3f5"), 12, 0.35).of(MK.GLASS).ball(Vector3(0, 0.20, 0), Vector3(0.05, 0.10, 0.05), Color("ffc46a"), 8, 2.2); var mesh := MK.only(m.cubes(0.03, G.soft_mat))
	for i in 14: var u := (i / 2 + 0.7) / 7.4 * (Lane.WAY.size() - 1); var k := int(u); var a: Vector2 = Lane.WAY[k]; var b: Vector2 = Lane.WAY[k + 1]; var p := a.lerp(b, u - k) + (b - a).normalized().orthogonal() * (1.25 if i % 2 == 0 else -1.25); var n := MeshInstance3D.new(); n.mesh = mesh; n.layers = 3; n.position = Vector3(p.x, G.world.top(p.x, p.y), p.y); add_child(n); o.append(n)
	return o
func _make_stars() -> Array:
	var o := []; var posts := [Vector2(-10, 4), Vector2(-5.5, 11), Vector2(7, 11), Vector2(12, 4.5), Vector2(12.5, -4)]
	for i in 7: var k := mini(i / 2, 3); var u := 0.30 + 0.38 * (i % 2); var q: Vector2 = (posts[k] as Vector2).lerp(posts[k + 1], u); var m := MK.new(); Lane.star(m, Vector3.ZERO, 0.34, [Color("ffd873"), Color("ff9ec2"), Color("8fd6ff"), Color("ffe9b0")][i % 4], 1.2); m.of(MK.PLAIN).cyl(Vector3(0, 0.3, 0), Vector3(0, 0.75, 0), 0.012, 0.012, Color("33404a"), 4); var n := _put(m, 0.04, G.world.at(q.x, q.y, 2.95 - 2.2 * u * (1.0 - u) - 0.55), i * 1.1); n.set_meta("sway", float(i)); o.append(n)
	return o
func _make_train() -> Array:
	var c := World.BIG_PINE; var o := []; var t := MK.new().of(MK.WOOD); for i in 40: var a := i * TAU / 40.0; t.box(Transform3D(Basis(Vector3.UP, -a), G.world.at(c.x + cos(a) * 3.75, c.y + sin(a) * 3.75, 0.06)), Vector3(0.20, 0.03, 0.05), 0.01, World.DARK)
	for r: float in [3.62, 3.88]: var pts := []; for i in 65: var a := i * TAU / 64.0; pts.append(G.world.at(c.x + cos(a) * r, c.y + sin(a) * r, 0.12)); t.of(MK.IRON).tube(pts, 0.022, Color("8a93a8"), 4)
	o.append(_put(t, 0.04, Vector3.ZERO))
	for i in 4:
		var m := MK.new(); var col: Color = [Color("d9534a"), Color("3f7f6b"), Color("4a6fb5"), Color("e2a13a")][i]; for x: float in [-0.13, 0.13]: for z: float in [-0.13, 0.13]: m.of(MK.IRON).cyl(Vector3(x - 0.02, 0.07, z), Vector3(x + 0.02, 0.07, z), 0.07, 0.07, Color("3a3348"), 9)
		if i == 0: m.of(MK.GLAZE).cyl(Vector3(0, 0.22, -0.26), Vector3(0, 0.22, 0.04), 0.10, 0.10, col, 11).box(Transform3D(Basis(), Vector3(0, 0.28, 0.13)), Vector3(0.12, 0.17, 0.10), 0.02, col).box(Transform3D(Basis(), Vector3(0, 0.47, 0.13)), Vector3(0.15, 0.02, 0.13), 0.01, Color("f0c050")).cyl(Vector3(0, 0.30, -0.18), Vector3(0, 0.46, -0.18), 0.035, 0.055, Color("f0c050"), 8).of(MK.GLASS).ball(Vector3(0, 0.24, -0.27), Vector3.ONE * 0.04, Color("ffe09a"), 7, 2.0)
		else: m.of(MK.GLAZE).box(Transform3D(Basis(), Vector3(0, 0.20, 0)), Vector3(0.13, 0.08, 0.20), 0.02, col).of(MK.PLAIN).ball(Vector3(0, 0.29, 0), Vector3(0.11, 0.07, 0.17), [G.SNOW, Color("8a5a3a"), Color("ff9ec2"), G.SNOW][i], 9)
		var n := _put(m, 0.028, Vector3.ZERO); n.set_meta("car", i); o.append(n)
	return o

func _decor(dt: float) -> void:
	_tw += dt
	for id: String in _things:
		if not use.get(id, false): continue
		for n: Node3D in _things[id]:
			if n.has_meta("spin"): n.rotation.z += dt * (1.6 + G.world.air.wind * 1.5) * n.get_meta("spin")
			elif n.has_meta("sway"): n.rotation.y += dt * 0.3; n.rotation.z = sin(_tw * 0.9 + n.get_meta("sway")) * 0.08
			elif n.has_meta("hop"):
				var x: float = n.get_meta("hop"); n.scale.y = 1.0 + 0.06 * sin(_tw * 7.0 + x * 20.0) * float(fmod(_tw + x * 9.0, 5.0) < 1.2)
				if randf() < dt * 0.10: n.rotation.y += randf_range(-0.7, 0.7)
			elif n.has_meta("car"):
				var a: float = -_tw * 0.36 + n.get_meta("car") * 0.135; var c := World.BIG_PINE; n.position = G.world.at(c.x + cos(a) * 3.75, c.y + sin(a) * 3.75, 0.13); n.rotation.y = -a
				if n.get_meta("car") == 0 and randf() < dt * 3.0 and G.eye_far(n.position) < 26.0: G.fx.emit(Fx.SMOKE, n.position + Vector3.UP * 0.5, Vector3(0, 0.5, 0), 1.4, 0.07, -0.02, 0.6, 0.22, Color(1, 1, 1, 0.5))
	for p in G.players:
		if p.mode == "sled" and p.sled == G.main.sled and use.get("s_bells", false) and p.vel.length() > 2.0: _ride -= dt; if _ride < 0.0: _ride = 0.62; G.sfx.play("jingle", p.position, -12.0, randf_range(0.97, 1.05))

func dump() -> Dictionary: return {"cones": cones, "own": own, "use": use, "paid": paid, "been": been, "posies": posies, "given": given, "salted": salted, "kits": kits}
func restore(d: Dictionary) -> void:
	if d.is_empty(): cones = START + mini(60, 3 * G.days.book.filter(func(b: Dictionary) -> bool: return b.get("good", false)).size() + 4 * G.main.count("mittens")); return      # the good days you already had count as well
	for k: String in ["cones", "own", "use", "paid", "been", "posies", "given", "salted"]: if d.has(k): set(k, d[k])
	for k: String in own.keys(): if item(k).is_empty() and k != "redhat": own.erase(k)
	for k: String in use.keys(): if use[k] is String and use[k] != "" and not own.has(use[k]): use[k] = ""
	var a: Array = d.get("kits", []); for i in mini(a.size(), kits.size()): for k: String in kits[i]: kits[i][k] = a[i].get(k, "") if own.has(a[i].get(k, "")) else ""
	for p in G.players: pockets(p)
