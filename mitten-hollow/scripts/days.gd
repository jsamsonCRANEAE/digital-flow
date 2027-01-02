class_name Days
extends Node
## Tomorrow: what the weather does, what is on the short list, what somebody left in the night, and the diary that remembers it.
## House rules: nothing expires, nothing is held against you, and what you did not find comes back another day.

## flakes and their slow swell, overcast, wind, where the haze begins and ends, how big the flakes are
const SKY := {
	"soft": {"name": "Soft snowfall", "flakes": 0.45, "swell": 0.30, "cloud": 0.0, "wind": 0.0, "mist": 0.18, "near": 40.0, "far": 330.0, "big": 1.0},
	"clear": {"name": "Bright and still", "flakes": 0.07, "swell": 0.05, "cloud": 0.0, "blue": 0.55, "wind": 0.0, "mist": 0.06, "near": 90.0, "far": 620.0, "big": 1.0},
	"thick": {"name": "Big, fat flakes", "flakes": 1.0, "swell": 0.0, "cloud": 0.62, "wind": 0.0, "mist": 0.25, "near": 16.0, "far": 150.0, "big": 2.3},
	"mist": {"name": "Frosty mist", "flakes": 0.16, "swell": 0.08, "cloud": 0.42, "wind": 0.0, "mist": 1.0, "near": 5.0, "far": 72.0, "big": 0.9},
	"wind": {"name": "A blustery day", "flakes": 0.85, "swell": 0.10, "cloud": 0.22, "wind": 3.2, "mist": 0.40, "near": 32.0, "far": 260.0, "big": 1.05},
}
## A sixth kind, from the morning after everybody sat by the fire (evening.gd). Nothing goes away for it.
const LATER := {"first": {"name": "First light", "flakes": 0.10, "swell": 0.10, "cloud": 0.0, "blue": 0.25, "wind": 0.0, "mist": 0.45, "near": 46.0, "far": 420.0, "big": 1.0, "warm": 1.0}}
const FORECAST := {
	"first": "Otis says the sun will stay a little longer tomorrow.",
	"soft": "Juniper says tomorrow will be soft and snowy.", "clear": "Bram's knee says tomorrow will be bright and still.",
	"thick": "Pip can smell it: big, fat flakes tomorrow.", "mist": "Otis thinks there will be mist on the pond in the morning.", "wind": "Wren has tied everything down. Wind tomorrow!"}
const SAY := {
	"first": {"Juniper": "Feel that? The sun's got its hand on your back.", "Bram": "First light. I put in one marshmallow less. No, I didn't.", "Wren": "Perfect snow today. Not too hard, not too soft. Like me.", "Otis": "The light comes in low today. It's looking under things.", "Pip": "There's FLOWERS! In the SNOW! I said hello to ALL of them!"},
	"soft": {"Juniper": "It snowed all night. Listen how quiet it is!", "Bram": "Fresh snow. Best kind. Goes with cocoa.", "Wren": "Perfect packing snow today!", "Otis": "The first footprints are the nicest ones.", "Pip": "All my angels got erased! I have to start OVER!"},
	"clear": {"Juniper": "You can see all the way to the mountains!", "Bram": "Blue sky, cold ears. Good trade.", "Wren": "No snow in my eyes. No excuses for you!", "Otis": "The ice will be singing today.", "Pip": "The snow is SPARKLING!"},
	"thick": {"Juniper": "They're as big as mittens!", "Bram": "I stood still for a minute. I'm a snowman now.", "Wren": "I can't see you. You can't see me. Ha!", "Otis": "Everything sounds far away today.", "Pip": "I ate eleven! They taste like SKY!"},
	"mist": {"Juniper": "Stay close, or whistle. Biscuit will find you.", "Bram": "Can't see the pond. Might be in the pond.", "Wren": "Perfect sneaking weather...", "Otis": "The hollow is dreaming.", "Pip": "Boo! ...did I scare you?"},
	"wind": {"Juniper": "Hold on to your hat!", "Bram": "The wind stole my marshmallow.", "Wren": "Aim a bit to the left today!", "Otis": "The pines are telling each other something.", "Pip": "I jumped and I nearly FLEW!"},
}
## [name, what has to happen, how it reads, how often, which part of a day it is]
const POOL := [
	["cocoa", "cocoa", "Sip cocoa by the fire", 1, "calm"], ["company", "company", "Sit by the fire with a friend", 1, "calm"], ["angel", "angel", "Make a snow angel", 1, "calm"], ["stars", "stars", "Lie in the snow under the stars", 1, "calm"],
	["snowman", "snowman", "Build a snowman", 1, "make"], ["bigball", "bigball", "Roll the biggest snowball you can", 1, "make"], ["fort", "wall", "Build a fort out of snow walls", 3, "make"], ["family", "angel", "Make a family of snow angels", 3, "make"],
	["fight", "fight", "Play a snowball fight", 1, "play"], ["bonk", "bonk", "Bonk three different friends", 3, "play"], ["catch", "catch", "Catch a snowball in a fight", 1, "play"], ["mugs", "mugs", "Keep the cocoa safe for three waves", 1, "play"], ["ding", "ding", "Ring the bell with a snowball", 1, "play"], ["bigpine", "bigpine", "Hit the big pine with a snowball", 1, "play"], ["hiss", "hiss", "Make the campfire go psssh", 1, "play"], ["trees", "trees", "Shake snow off pines with snowballs", 5, "play"],
	["sled", "sled", "Sled down Big Hill", 1, "roam"], ["skate", "skate", "Skate a while on the pond", 1, "roam"], ["glide", "skate", "Skate a long, long way", 4, "roam"], ["view", "view", "See the view from the top of Big Hill", 1, "roam"], ["bench", "bench", "Find the quiet bench past the pines", 1, "roam"],
	["hello", "hello", "Say hello to all five friends", 5, "friends"], ["fetch", "fetch", "Throw snowballs for Biscuit", 3, "friends"], ["dog", "dog", "Pet Biscuit", 1, "friends"], ["cat", "cat", "Let the cat come to you", 1, "friends"], ["uni", "uni", "Pet the unicorn", 1, "friends"],
	["lane", "lane", "Look at the lights on Lantern Lane", 1, "calm"], ["ride", "ride", "Go for a ride on the unicorn", 1, "roam"], ["fly", "fly", "Fly a round on the dragon", 1, "roam"], ["nest", "nest", "Put your feet up at home", 1, "calm"], ["fish", "fish", "Go fishing, and hold one up", 1, "calm"], ["down", "downhill", "Ride The Long Way Down", 1, "roam"], ["photo", "photo", "Take three pictures", 3, "make"],
	["cook", "cook", "Cook something from the book", 1, "make"], ["supper", "supper", "Ring for supper by the fire", 1, "friends"],
	["leaves", "leaves", "Jump into a heap of leaves", 1, "play"], ["paddle", "paddle", "Paddle through the pond", 1, "roam"], ["flies", "flies", "Stand still among the fireflies", 1, "calm"],      # not in every season: SeasonSays.possible
]
const PARTS := ["calm", "make", "play", "roam", "friends"]
const ENOUGH := 3
const GIFTS := {
	"tracks": "Followed the hopping tracks and found %s.", "snowman": "Somebody built a snowman by the door in the night. Nobody admits to it.", "angels": "Found a ring of snow angels. Pip looked very proud.",
	"heap": "Pip had stacked a heap of snowballs, all ready to throw.", "cocoa": "There was a warm mug waiting outside.", "fort": "Wren built a fort in the night, just like that.",
	"lanterns": "When it got dark, the sky filled with lanterns.", "stars": "Shooting stars, all evening."}
const TRINKETS := ["a blue glass marble", "a tiny brass bell", "a button shaped like a star", "a smooth pond stone", "a small wooden bird", "a key to nothing in particular", "a pinecone that looks like an owl", "a striped feather", "a very small spoon", "a curl of red ribbon", "half a map of somewhere warm", "a thimble full of glitter"]
const MORNING := 0.90; const LATE := 0.66       # times of day: when you wake up, and where the night waits for you

var n := 1; var sow := 0; var today: Array = []; var got := {}; var good := false; var log := {}; var book: Array = []
var left := {}; var gifts: Array = []; var gift := ""; var gift_at := Vector2.INF; var found := false; var finds: Array = []; var told := false
var turned := 0                  # the day the light turned, or 0
var turning: Turning; var props: Array[Node3D] = []; var steps: Array[Vector3] = []; var flag: Node3D; var home := Transform3D(); var _tick := 0.0; var _tracks := 0.0; var _star := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; home = G.world._xf(1.0, 19.0, 3.05); _mailbox(); turning = Turning.new(); add_child(turning)

# ---------------------------------------------------------------- a new day
static func item(k: String) -> Array:
	for q: Array in POOL: if q[0] == k: return SeasonSays.idea(q)
	return []

## The weather of any day, worked out from the seed alone, so that a forecast can never be wrong. Each kind comes once in five days.
## From the turning on there are six, and the first morning is the new one.
func sky_of(day: int) -> String:
	if turned > 0 and day == turned: return "first"
	var six := turned > 0 and day > turned; var kinds := SKY.keys() + (LATER.keys() if six else []); var k := kinds.size(); var i := day - 1 - (turned if six else 0)
	var last := "first" if six else ""; var bag: Array = []
	for b in i / k + 1:
		bag = _shuffled(kinds, hash([sow, b] if not six else [sow, b, 6]))
		if b == 0 and not six: bag.erase("soft"); bag.push_front("soft")
		elif bag[0] == last: bag.push_back(bag.pop_front())
		last = bag[k - 1]
	return bag[i % k]
static func _shuffled(a: Array, s: int) -> Array:
	var r := RandomNumberGenerator.new(); r.seed = s; var o := a.duplicate()
	for i in range(o.size() - 1, 0, -1): var j := r.randi_range(0, i); var x: Variant = o[i]; o[i] = o[j]; o[j] = x
	return o

func sky() -> Dictionary: return SeasonSays.sky(sky_of(n), _sky())
func _sky() -> Dictionary:
	var k := sky_of(n); if turned == 0 or n < turned or k == "first": return SKY.get(k, LATER.get(k))
	var s: Dictionary = SKY[k].duplicate(); s.warm = 0.35; return s      # a softer light from now on, whatever the weather
static func sky_name(k: String, season := "") -> String: var s := SeasonSays.sky_name(k, season); return s if s != "" else SKY.get(k, LATER.get(k, {})).get("name", "")
## How much longer a day has become: a little every day, up to a quarter.
func longer() -> float: return 1.0 + (clampf(0.01 * (n - turned + 1), 0.0, 0.25) if turned > 0 else 0.0)
func title() -> String: return "Day %d.  %s." % [n, sky().name]

## Close the diary page, turn it, and think of something for tomorrow.
func turn() -> void:
	var pg := page(); _close(log); pg.log = log; book.append(pg); G.season.turn()
	var was := today; n += 1; log = {}; got = {}; good = false; told = false; today = []; found = false; gift_at = Vector2.INF
	for p: String in PARTS:
		# through every idea of a kind once before any comes back; never the same two days running, and one kind of angel a day will do
		var mine: Array = left.get(p, []); var fits := func(k: String) -> bool: return SeasonSays.possible(k) and not k in was and not today.any(func(q: String) -> bool: return item(q)[1] == item(k)[1])
		if not mine.any(fits): mine = mine + _shuffled(POOL.filter(func(q: Array) -> bool: return q[4] == p and not q[0] in mine and SeasonSays.possible(q[0]) and (G.uni.met or not q[0] in ["uni", "ride"]) and (G.dragon.met or q[0] != "fly") and (G.house.been or q[0] != "nest") and (G.peak_game.been or q[0] != "down") and (G.fish.open() or q[0] != "fish") and (not G.snap.cams.is_empty() or q[0] != "photo") and (G.cook.been or not q[0] in ["cook", "supper"])).map(func(q: Array) -> String: return q[0]), hash([sow, n, p]))
		var good_ones := mine.filter(fits); var k: String = good_ones[0] if not good_ones.is_empty() else mine[0]; mine.erase(k); today.append(k); left[p] = mine
	if gifts.is_empty(): gifts = _shuffled(GIFTS.keys(), hash([sow, n]))
	gift = SeasonSays.gift(gifts); G.friends.morning(pg.log)

## Something happened. Does it tick anything on today's list? True when it just completed a line.
func mark(what: String, k := 1) -> bool:
	var ticked := false
	if G.main.state == "play":
		for l: Dictionary in [log, mine()]: var did: Dictionary = l.get("did", {}); did[what] = int(did.get(what, 0)) + k; l.did = did
		if what == "fight": _fought()
	for q: String in today:
		var it := item(q); if it.is_empty() or it[1] != what or done(q): continue
		got[q] = int(got.get(q, 0)) + k
		if not done(q):
			if it[3] > 1: G.sfx.ui("point", -8.0, 0.9 + 0.04 * int(got[q]))
			continue
		ticked = true; G.goods.pay("line"); G.ui.toast("Done!  " + it[2], 3.0); G.sfx.ui("done", -1.0); G.fx.sparkle(G.player.position + Vector3.UP * 1.6, 22)
	if ticked and not good and ticks() >= ENOUGH: _good()
	if today.any(func(q: String) -> bool: return item(q)[1] == what): G.ui.refresh_list()
	return ticked
func done(k: String) -> bool: return int(got.get(k, 0)) >= item(k)[3]
func ticks() -> int: return today.filter(done).size()

func _good() -> void:
	good = true; G.goods.pay("goodday"); G.ui.banner("A good day", "Anything more is a bonus.", 5.0); G.sfx.ui("win", -4.0)
	for k: Kid in G.kids: if k is Npc and k.mode == "free" and not k.in_fight: k.cheer = 2.0

# ---------------------------------------------------------------- the diary
## Everything is written down twice: once for the day, and once for whoever did it, by the peg their coat hangs on. Friends only speak to somebody
## about their own part. Whose turn it is (`G.player`) did it, unless `p` says otherwise.
func mine(p: Player = null) -> Dictionary:
	if not log.has("who"): log.who = {}
	var k := str((p if p else G.player).peg); if not log.who.has(k): log.who[k] = {}
	return log.who[k]
func fact(k: String, v: Variant, p: Player = null) -> void: log[k] = v; mine(p)[k] = v
func tally(k: String, v := 1.0, p: Player = null) -> void: if G.main.state == "play": for l: Dictionary in [log, mine(p)]: l[k] = float(l.get(k, 0.0)) + v
func peak(k: String, v: float, p: Player = null) -> void: if G.main.state == "play": for l: Dictionary in [log, mine(p)]: l[k] = maxf(v, l.get(k, 0.0))
func about(k: String, who: String, v := 1.0, p: Player = null) -> void:
	if G.main.state != "play": return
	if k == "caught": # by name: some of them are yours
		for q in G.players: if q.kname == who: var m := mine(q); m.catches = float(m.get("catches", 0.0)) + v
		_add(log, k, who, v); return
	_add(log, k, who, v); _add(mine(p), k, who, v)
static func _add(l: Dictionary, k: String, who: String, v: float) -> void:
	if not l.has(k): l[k] = {}
	l[k][who] = float(l[k].get(who, 0.0)) + v
## Whose side everybody was on, just as a match ends.
func _fought() -> void:
	var f := G.fight; if f.state != "end": return
	var names := func(a: Array) -> Array: return a.filter(func(k: Kid) -> bool: return k is Npc).map(func(k: Kid) -> String: return k.kname)
	for p in G.players:
		var side := 0 if p in f.warm_team else (1 if p in f.cool_team else -1); if side < 0: continue
		if f.kind == "waves": mine(p).kettle = {"wave": f.waves.n if f.waves else 0, "with": names.call(f.warm_team)}
		else: mine(p).side = {"won": signi(f.wins[side] - f.wins[1 - side]), "with": names.call([f.warm_team, f.cool_team][side]), "against": names.call([f.cool_team, f.warm_team][side])}
## A day of one alone needs no names in it.
static func _close(l: Dictionary) -> void:
	var w: Dictionary = l.get("who", {}); if l.get("us", false) or w.size() != 1: return
	l.one = w.keys()[0]; l.merge(w[l.one]); l.erase("who")
static func _most(d: Dictionary) -> String:
	var o := ""; for k: String in d: if o == "" or d[k] > d[o]: o = k
	return o
static func _times(x: float) -> String: return "once" if x < 1.5 else ("twice" if x < 2.5 else "%d times" % roundi(x))

func note(s: String) -> void:
	if not log.has("heard"): log.heard = []
	log.heard.append(s)

func page() -> Dictionary:
	var did: Array = []
	if n == 1: for t: Array in Main.TASKS: if G.main.is_done(t[0]): did.append(t[1])
	for q in today: if done(q): did.append(item(q)[2])
	return {"n": n, "sky": sky_of(n), "season": G.season.dump(), "did": did, "of": Main.TASKS.size() if n == 1 else today.size(), "good": good or G.main.finale and n == 1, "lines": story()}

func story() -> Array:
	var o: Array = log.get("heard", []).duplicate()
	var did: Dictionary = log.get("did", {}); var it := G.cat.title if G.cat.title != "" else "the cat"
	var us: bool = log.get("us", false)      # friends came to play
	if did.has("lap"): o.append(("%s fell asleep on somebody's lap. Nobody dared move." if us else "%s fell asleep on my lap. I didn't dare move.") % Friends._cap(it))
	elif did.has("cat"): o.append(("%s let us pet it." if us else "%s let me pet it.") % Friends._cap(it))
	if found: o.append(GIFTS[gift] % log.get("trinket", "something small") if gift == "tracks" else GIFTS[gift])
	if log.has("bought"): o.append(("%s came home with me from Lantern Lane, inside my coat." if not us else "%s came home with us from Lantern Lane, and everybody wanted to carry something.") % Friends._cap(Goods.spoken(log.bought)))
	elif log.has("lane"): o.append("Went to look at the lights on Lantern Lane.")
	if log.has("present"): o.append(("Under the ribbon was %s." if not us else "Under one of the ribbons was %s.") % Goods.spoken(log.present))
	if log.has("santa"): o.append("There was somebody in a red hat %s." % log.santa)
	if log.get("rode", 0.0) > 40.0: o.append(("%s carried us %d m through the snow." if us else "%s carried me %d m through the snow.") % [Friends._cap(G.uni.called()), roundi(log.rode)])
	elif did.has("uni"): o.append("%s blew warm air into my mittens." % Friends._cap(G.uni.called()))
	if log.has("wild"): o.append("%s. %s." % ["We held out a mitten in the woods, and %s came" if us else "Held out my mitten in the woods, and %s came", "It had been watching us for days, I think" if us else "It had been watching me for days, I think"] % log.wild)
	if log.get("strayed", 0.0) > 40.0: o.append("Rode %d m on somebody who used to hide from me." % roundi(log.strayed) if not us else "We rode %d m on somebody who used to hide from us." % roundi(log.strayed))
	if log.get("flown", 0.0) > 60.0: o.append(("We flew %d m on %s. The hollow is smaller from up there, and nicer." if us else "Flew %d m on %s. The hollow is smaller from up there, and nicer.") % [roundi(log.flown), G.dragon.called()])
	if log.has("posy"): o.append("Gave %s a flower." % log.posy)
	if log.has("wish"): o.append("Let a lantern go, with a wish on it. Not telling.")
	if log.get("cocoa", {}).get("won", false): o.append("%s the cocoa the whole evening. Then the snowmen got a mug each, and said thank you." % ("We guarded" if us else "Guarded"))
	elif log.has("waves"): o.append("%s the cocoa from the snowmen for %d wave%s. In the end they got it. They said thank you." % ["We guarded" if us else "Guarded", int(log.waves), "" if int(log.waves) == 1 else "s"])
	if log.has("fight"): var f: Array = log.fight; o.append("%s, %d to %d." % ["The Mittens won the snowball fight" if f[0] > f[1] else ("The Snowcaps won the snowball fight" if f[1] > f[0] else "The snowball fight was a tie"), maxi(f[0], f[1]), mini(f[0], f[1])])
	if log.has("by"): var w := _most(log.by); o.append("Bonked %s %s." % [w, _times(log.by[w])])
	if log.has("near"): var w := _most(log.near); if log.near[w] > 25.0: o.append("Spent the most time with %s." % w)
	if log.get("buried", 0.0) > 0.0: o.append("Threw one snowball too many. Five stars. Then all of them threw one back, even Santa. Woke up in bed.")
	if log.get("down", 0.0) > 6.0: o.append("Came down Grandfather Hill at %d km/h." % roundi(log.down * 3.6))
	if log.get("sled", 0.0) > 6.0: o.append("Went %d km/h on the sled." % roundi(log.sled * 3.6))
	if log.get("snowmen", 0.0) > 0.0: o.append("Built a snowman." if log.snowmen < 1.5 else "Built %d snowmen." % roundi(log.snowmen))
	if log.get("pets", 0.0) > 0.0: o.append("Petted Biscuit %s. It was not enough." % _times(log.pets))
	if log.get("petted", 0.0) > 0.0: o.append("Petted somebody small %s." % ("once" if log.petted < 1.5 else _times(log.petted)))
	if log.has("fish"): o.append(Fishing.page(log))
	if log.get("indoors", 0.0) > 45.0: o.append("Sat at home for a while and let the snow do the work." if not us else "Sat at home together for a while and let the snow do the work.")
	if log.get("skated", 0.0) > 60.0: o.append(("Between us, skated %d m on the pond." if us else "Skated %d m on the pond.") % roundi(log.skated))
	if log.get("walked", 0.0) > 300.0: o.append(("Between us, walked %.1f km through the snow." if us else "Walked %.1f km through the snow.") % (log.walked / 1000.0))
	if o.is_empty(): o.append("A quiet day. Some of the best ones are.")
	return SeasonSays.diary(o.slice(0, 6))

func sums() -> String:
	var s := G.main.stats; var o := ["%d day%s" % [n, "" if n == 1 else "s"], "%d bonk%s" % [s.get("hits", 0), "" if s.get("hits", 0) == 1 else "s"], "%d fight%s, %d won" % [s.get("fights", 0), "" if s.get("fights", 0) == 1 else "s", s.get("wins", 0)]]
	if int(s.get("wave", 0)) > 0: o.append("cocoa kept until wave %d" % int(s.wave))
	if not finds.is_empty(): o.append("%d little thing%s found" % [finds.size(), "" if finds.size() == 1 else "s"])
	return "   ·   ".join(o)

func dump() -> Dictionary:
	return {"n": n, "sow": sow, "today": today, "got": got, "good": good, "log": log, "book": book, "left": left, "gifts": gifts, "gift": gift, "gift_at": gift_at, "found": found, "finds": finds, "told": told, "turned": turned, "tod": G.world.tod, "hurry": G.world.hurry, "season": G.season.dump(), "season_was": G.season.dump_was()}
func restore(d: Dictionary) -> void:
	for k: String in ["n", "sow", "today", "got", "good", "log", "book", "left", "gifts", "gift", "gift_at", "found", "finds", "told"]: if d.has(k): set(k, d[k])
	G.season.restore(d.get("season", ""), d.get("season_was", "")); turned = maxi(0, int(d.get("turned", 0))); if sow == 0: sow = randi() | 1
	today = today.filter(func(q: String) -> bool: return not item(q).is_empty())
	if gift != "" and not GIFTS.has(gift): gift = ""
	gifts = gifts.filter(func(q: String) -> bool: return GIFTS.has(q))
	if d.has("tod"): G.world.tod = d.tod; G.world.hurry = d.get("hurry", -1.0)

# ---------------------------------------------------------------- what happens while you play
func _process(dt: float) -> void:
	if G.main.state != "play": return
	var w := G.world; if G.party.together(): log.us = true
	for q in G.players: if q.mode == "free": tally("walked", q.vel.length() * dt, q)
	for k: Kid in G.main.npcs:
		if k.in_fight: continue
		if G.far(k.position) < 5.0: _add(log, "near", k.kname, dt)
		for q in G.players: if q.position.distance_to(k.position) < 5.0: _add(mine(q), "near", k.kname, dt)
		if G.uni.met and G.uni.position.distance_to(k.position) < 3.0: _add(log, "beside", k.kname, dt)      # who the unicorn stood next to, and who saw you ride by
		if G.dragon.rider and G.dragon.air and G.dragon._height() > 3.0 and G.flat(G.dragon.position - k.position).length() < 12.0: for q: Player in [G.dragon.rider, G.dragon.second]: if q: _add(mine(q), "watched", k.kname, dt)      # who saw you fly
		if G.uni.rider and G.uni.position.distance_to(k.position) < 14.0: _add(mine(G.uni.rider), "passed", k.kname, dt)
	flag.rotation.x = G.damp(flag.rotation.x, 0.0 if gift != "" and not found or G.visit.letter() else 1.5, 6.0, dt)
	_night(dt)
	_tick -= dt; if _tick > 0.0: return
	_tick = 0.25
	for q in G.players: G.be(q); _look_at(q)
	G.home()
	if not steps.is_empty() and not found and randf() < 0.4: var s: Vector3 = steps.pick_random(); if G.far(s) < 28.0: G.fx.emit(Fx.SPARK, w.at(s.x, s.z, 0.15) + Fx.rnd(0.12), Vector3(0, 0.35, 0), 1.3, 0.12, 0.0, 0.5, 0.0, Color(1, 0.9, 0.6))
	if not steps.is_empty() and not found: # new snow keeps filling the prints; whoever it was hops by again
		_tracks -= 0.25; if _tracks < 0.0: _tracks = 150.0; for i in steps.size():
			var way := (steps[mini(i + 1, steps.size() - 1)] - steps[maxi(i - 1, 0)]).normalized(); var x := way.cross(Vector3.UP) * 0.19
			for s: float in [-1.0, 1.0]: G.trails.dab(steps[i] + x * s, 0.21, 1.0); G.trails.dab(steps[i] + x * s + way * 0.2, 0.19, 1.0)      # two long feet
			G.trails.dab(steps[i] - way * 0.28, 0.13, 0.9)

## What one player is up to, four times a second.
func _look_at(p: Player) -> void:
	if p.mode == "sleigh" or p.mode in ["ride", "pillion"] and p.position.y - G.world.ground(p.position.x, p.position.z) > 3.0: return      # flying over it is not being there
	if p.mode == "angel" and p._air > 2.0 and G.world.night > 0.9: G.main.task("stars")
	if Vector2(p.position.x - World.HILL_TOP.x, p.position.z - World.HILL_TOP.y).length() < 5.0:
		G.main.task("view"); if p.mode == "free" and p.vel.length() < 0.6: tally("atop", 0.25)
	if Vector2(p.position.x + 27.0, p.position.z + 34.0).length() < 2.2: G.main.task("bench")
	if Lane.inside(p.position): G.main.task("lane")
	if p.mode == "sit" and p.cozy > 2.5 and G.kids.any(func(k: Kid) -> bool: return k != p and k.mode == "sit" and k.position.distance_to(p.position) < 9.0): G.main.task("company")
	if n > 1 and not found and gift_at != Vector2.INF and Vector2(p.position.x, p.position.z).distance_to(gift_at) < {"tracks": 1.2, "cocoa": 1.2, "heap": 1.4, "angels": 5.0}.get(gift, 3.2): _find()

func _find() -> void:
	found = true; G.goods.pay("gift"); fact("gift", gift); gifts.erase(gift); var at := G.world.at(gift_at.x, gift_at.y, 0.8); G.fx.sparkle(at, 24); G.sfx.ui("pickup"); var t: String = GIFTS[gift]
	match gift:
		"tracks":
			var new := TRINKETS.filter(func(x: String) -> bool: return not x in finds); var it: String = _shuffled(new if not new.is_empty() else TRINKETS, hash([sow, n, 9]))[0]
			if not it in finds: finds.append(it)
			fact("trinket", it); t = "Somebody small left you " + it + "."
			for q in props: q.visible = false
		"heap": G.player.ammo = G.player.max_ammo(); t = "Pip stacked these for you. Mittens full!"
		"cocoa": G.player.mug = 90.0; G.player.warm = 90.0; t = "A warm mug, just for you."; for q in props: q.visible = false
		"snowman": t = "Somebody built you a snowman in the night!"
		"angels": t = "A whole ring of snow angels! Who did that?"
		"fort": t = "A fort! With Wren's compliments."
	G.ui.toast(t, 5.0); G.main.save_game()

func _night(dt: float) -> void:
	var w := G.world
	if w.night > 0.95 and not told and G.visit.act == "" and G.fight.state == "off" and G.ui.quiet():
		told = true; if n <= 3 and not House.here(G.player): G.ui.toast("It's getting late. Your bed is in the cabin with the mailbox, whenever you like.", 7.0)
	if n == 1 or w.night < 0.9 or gift not in ["lanterns", "stars"]: return
	if not found:
		found = true; log.gift = gift; gifts.erase(gift); G.main.save_game()
		if gift == "lanterns":
			w.release_lanterns(28); G.ui.toast("Look up! Everybody let a lantern go.", 5.0)
			for k: Kid in G.kids: if k is Npc and k.mode == "free" and not k.in_fight: k.cheer = 2.0
		else: G.ui.toast("Look up! Shooting stars!", 5.0); _star = 0.3
	if gift == "stars": _star -= dt; if _star < 0.0: _star = randf_range(5.0, 13.0); shoot()

func shoot() -> MeshInstance3D:
	var m := MeshInstance3D.new(); var b := BoxMesh.new(); b.size = Vector3(0.30, 0.30, 9.0); m.mesh = b; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF
	var a := StandardMaterial3D.new(); a.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; a.disable_fog = true; a.albedo_color = Color(1.5, 1.6, 1.9); m.material_override = a; add_child(m)
	var p: Player = G.players.pick_random(); var y := p.cam_yaw + randf_range(-0.6, 0.6); var from := p.cam.global_position + G.fwd(y) * 95.0 + Vector3.UP * randf_range(42.0, 58.0); var go := (Basis(Vector3.UP, y) * Vector3(1.0 if randf() < 0.5 else -1.0, -0.38, 0.1)).normalized() * 62.0
	m.position = from; m.basis = Basis.looking_at(go); var tw := create_tween(); tw.set_parallel(); tw.tween_property(m, "position", from + go, 1.0); tw.tween_property(m, "scale", Vector3(0.05, 0.05, 0.4), 1.0).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD); tw.chain().tween_callback(m.queue_free); return m

# ---------------------------------------------------------------- what somebody left in the night
func door() -> Vector3: var p := home * Vector3(0, 0, 4.4); return G.world.at(p.x, p.z)
func step_out() -> Vector3: var p := home * Vector3(0, 0, 7.2); return G.world.at(p.x, p.z)
func out_yaw() -> float: return G.yaw_of(home.basis.z)

func _mailbox() -> void:
	var p := home * Vector3(1.95, 0, 4.4); var m := MK.new(); var red := Color("d9534a")
	m.of(MK.WOOD).cyl(Vector3(0, 0, 0), Vector3(0, 0.82, 0), 0.05, 0.045, World.LOG, 8); m.of(MK.GLAZE).box(Transform3D(Basis(), Vector3(0, 0.94, 0)), Vector3(0.15, 0.12, 0.23), 0.05, red); m.cyl(Vector3(0, 1.0, -0.22), Vector3(0, 1.0, 0.22), 0.15, 0.15, red, 14)
	m.box(Transform3D(Basis(), Vector3(0, 1.17, 0)), Vector3(0.15, 0.05, 0.22), 0.05, G.SNOW); m.box(Transform3D(Basis(), Vector3(0, 0.96, 0.235)), Vector3(0.09, 0.07, 0.012), 0.01, Color("fff3df"))
	var n3 := m.cubes(0.04, G.season.coat("mailbox")); n3.transform = Transform3D(home.basis, G.world.at(p.x, p.z)); add_child(n3); G.world.circle(p.x, p.z, 0.16, 1.2)
	flag = Node3D.new(); flag.position = Vector3(0.18, 1.0, -0.10); n3.add_child(flag); var f := MK.new().of(MK.BRASS); f.box(Transform3D(Basis(), Vector3(0, 0.15, 0)), Vector3(0.018, 0.16, 0.022), 0.01, Color("f0c050")); f.box(Transform3D(Basis(), Vector3(0, 0.27, 0.07)), Vector3(0.018, 0.06, 0.08), 0.01, Color("f0c050")); flag.add_child(f.cubes(0.03, G.soft_mat))
	flag.rotation.x = 1.5

## Somewhere open near c: flat, off the ice, clear of anything solid, and not in the way of the fire or the door.
func open_spot(c: Vector2, r: float) -> Vector2:
	for ring in 14:
		for k in maxi(1, ring * 6):
			var q := c + Vector2.from_angle(k * TAU / maxi(1, ring * 6) + ring) * ring * 0.8
			if clear_at(q, r): return q
	return c
func clear_at(q: Vector2, r: float) -> bool:
	var w := G.world; var d := door()
	if q.length() < 6.5 + r or Geometry2D.get_closest_point_to_segment(q, Vector2(d.x, d.z), Vector2(step_out().x, step_out().z)).distance_to(q) < 1.6 + r or q.distance_to(World.HOME) > World.REACH - 3.0: return false
	for k in 9:
		var s := q + (Vector2.ZERO if k == 8 else Vector2.from_angle(k * TAU / 8) * r)
		if w.on_pond(s.x, s.y) or not w.touch(w.at(s.x, s.y, 0.35), 0.25).is_empty() or absf(w.ground(s.x, s.y) - w.ground(q.x, q.y)) > 0.2 + r * 0.3: return false
	return true

## Put today's surprise out in the snow. Coming back to a saved day (`again`), a snowman already stands.
func place(again := false) -> void:
	for q in props: q.queue_free()
	props = []; steps = []; _tracks = 0.0; turning.refresh()
	if n == 1 or gift == "" or found or gift in ["lanterns", "stars"]: return
	var d := door(); var c := Vector2(d.x, d.z); var r := RandomNumberGenerator.new(); r.seed = hash([sow, n, gift]); var side := 1.0 if r.randf() < 0.5 else -1.0
	match gift:
		"tracks":
			_hops(c, r); var m := MK.new(); m.box(Transform3D(Basis(), Vector3(0, 0.13, 0)), Vector3(0.16, 0.13, 0.13), 0.03, Color("7fb0c8")); m.box(Transform3D(Basis(), Vector3(0, 0.135, 0)), Vector3(0.035, 0.14, 0.14), 0.01, Color("fff3df")); m.box(Transform3D(Basis(), Vector3(0, 0.135, 0)), Vector3(0.17, 0.14, 0.03), 0.01, Color("fff3df"))
			m.torus(Vector3(0.05, 0.30, 0), 0.05, 0.02, Color("fff3df"), 10, 5, 0, 0, Vector3(PI / 2, 0, 0.4)); m.torus(Vector3(-0.05, 0.30, 0), 0.05, 0.02, Color("fff3df"), 10, 5, 0, 0, Vector3(PI / 2, 0, -0.4)); _prop(m, 0.03, r.randf() * TAU)
		"snowman":
			if not again or gift_at == Vector2.INF: gift_at = open_spot(c + Vector2(side * 3.2, -2.6), 0.9); G.builds.restore([[gift_at.x, gift_at.y, G.yaw_of(d - Vector3(gift_at.x, 0, gift_at.y)), 0.50, 0.38, 0.28]])
		"angels":
			gift_at = open_spot(c + Vector2(side * 7.0, -3.0), 3.0)
			for k in 5: var a := k * TAU / 5.0; G.trails.angel(Vector3(gift_at.x + cos(a) * 1.9, 0, gift_at.y + sin(a) * 1.9), G.yaw_of(Vector3(cos(a), 0, sin(a))))
		"heap":
			gift_at = open_spot(c + Vector2(side * 3.4, -2.0), 0.8); var m := MK.new(); for q: Array in [[0.0, 0.21, 6], [0.15, 0.12, 3], [0.29, 0.0, 1]]: for k in q[2]: var a: float = k * TAU / q[2] + q[0] * 4.0; m.ball(Vector3(cos(a) * q[1], 0.09 + q[0], sin(a) * q[1]), Vector3.ONE * 0.105, G.SNOW.darkened(0.03 * (k % 2)), 10)
			_prop(m, 0.035, r.randf() * TAU)
		"cocoa":
			gift_at = open_spot(c + Vector2(side * 2.6, -1.2), 0.7); var m := MK.new(); m.of(MK.WOOD).cyl(Vector3(0, 0, 0), Vector3(0, 0.32, 0), 0.19, 0.17, World.LOG2, 12); m.of(MK.GLAZE).cyl(Vector3(0, 0.32, 0), Vector3(0, 0.50, 0), 0.075, 0.085, Color("d9534a"), 12); m.torus(Vector3(0.10, 0.41, 0), 0.045, 0.016, Color("d9534a"), 10, 5, 0, 0, Vector3(PI / 2, 0, 0)); m.ball(Vector3(0, 0.50, 0), Vector3(0.07, 0.025, 0.07), Color("fff3df"), 9)
			_prop(m, 0.03, r.randf() * TAU)
		"fort":
			gift_at = open_spot(c + Vector2(side * 6.5, -4.0), 2.0); var to := G.yaw_of(Vector3(-gift_at.x, 0, -gift_at.y))
			for k in 4: var a := to + (k - 1.5) * 1.0; var f := G.fwd(a) * 1.75; G.builds._wall(gift_at.x + f.x, gift_at.y + f.z, a, 0.82, false)

func _prop(m: MK, s: float, yaw: float) -> void:
	var o := m.cubes(s, G.soft_mat); o.position = G.world.at(gift_at.x, gift_at.y); o.rotation.y = yaw; add_child(o); props.append(o)

## Hop, hop, hop from the door, round the house, to something small. Wide apart, so nobody takes them for Biscuit's. Tries until nothing stands in the way.
func _hops(c: Vector2, r: RandomNumberGenerator) -> void:
	for t in 90:
		var a := r.randf() * TAU; var to := c + Vector2.from_angle(a) * r.randf_range(12.0, 22.0); var bend := c.lerp(to, 0.5) + Vector2.from_angle(a + PI / 2) * r.randf_range(-6.0, 6.0); var from := c + (bend - c).normalized() * 1.2
		if not clear_at(to, 0.7): continue
		var way: Array[Vector3] = []; var ok := true; var len := from.distance_to(bend) + bend.distance_to(to); var k := int(len / 0.95)
		for i in k:
			var u := float(i) / k; var q := from.lerp(bend, u).lerp(bend.lerp(to, u), u); var dir := (bend - from).lerp(to - bend, u).normalized().orthogonal() * r.randf_range(-0.12, 0.12)
			if q.length() < 5.5 or G.world.on_pond(q.x, q.y) or not G.world.touch(G.world.at(q.x, q.y, 0.3), 0.3).is_empty(): ok = false; break
			way.append(Vector3(q.x + dir.x, 0, q.y + dir.y))
		if ok: gift_at = to; steps = way; return
	gift_at = open_spot(c + Vector2(4, -3), 0.7)
