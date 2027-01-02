class_name SeasonSays
extends RefCounted
## What is said in a season that is not winter: the weather, tomorrow's weather, what friends talk about, and the few words elsewhere that would not be true.
## Two rules. Nobody mentions snow where there is none (cold(), asked for the place where they stand), and what only winter has is left for winter.

## The same kinds of weather as in days.gd, so a day keeps its kind whatever the season. Only how it looks and what it is called is different.
const SKY := {
	Season.SPRING: {
		"soft": {"name": "Petals in the air", "flakes": 0.24, "swell": 0.14, "cloud": 0.0, "wind": 0.15, "mist": 0.14, "near": 46.0, "far": 360.0, "big": 1.0},
		"clear": {"name": "Blue and mild", "flakes": 0.05, "swell": 0.04, "cloud": 0.0, "blue": 0.55, "wind": 0.0, "mist": 0.05, "near": 95.0, "far": 640.0, "big": 1.0},
		"thick": {"name": "A shower of petals", "flakes": 0.85, "swell": 0.0, "cloud": 0.28, "wind": 0.25, "mist": 0.20, "near": 28.0, "far": 220.0, "big": 1.25},
		"mist": {"name": "Mist over the meadow", "flakes": 0.06, "swell": 0.04, "cloud": 0.38, "wind": 0.0, "mist": 1.0, "near": 6.0, "far": 80.0, "big": 0.9},
		"wind": {"name": "A blustery day", "flakes": 0.60, "swell": 0.10, "cloud": 0.16, "wind": 3.0, "mist": 0.25, "near": 38.0, "far": 300.0, "big": 1.0},
		"first": {"name": "First light", "flakes": 0.12, "swell": 0.08, "cloud": 0.0, "blue": 0.25, "wind": 0.0, "mist": 0.40, "near": 50.0, "far": 440.0, "big": 1.0, "warm": 1.0}},
	Season.SUMMER: {
		"soft": {"name": "Dandelion fluff", "flakes": 0.16, "swell": 0.10, "cloud": 0.0, "wind": 0.2, "mist": 0.08, "near": 60.0, "far": 420.0, "big": 0.8},
		"clear": {"name": "Not a cloud", "flakes": 0.02, "swell": 0.02, "cloud": 0.0, "blue": 0.60, "wind": 0.0, "mist": 0.02, "near": 110.0, "far": 680.0, "big": 0.8},
		"thick": {"name": "Warm and hazy", "flakes": 0.10, "swell": 0.05, "cloud": 0.22, "wind": 0.1, "mist": 0.42, "near": 26.0, "far": 210.0, "big": 0.8, "warm": 0.7},
		"mist": {"name": "Mist before the heat", "flakes": 0.03, "swell": 0.03, "cloud": 0.30, "wind": 0.0, "mist": 0.95, "near": 7.0, "far": 90.0, "big": 0.8},
		"wind": {"name": "A breeze in the grass", "flakes": 0.40, "swell": 0.10, "cloud": 0.10, "wind": 2.6, "mist": 0.06, "near": 60.0, "far": 420.0, "big": 0.8},
		"first": {"name": "First light", "flakes": 0.08, "swell": 0.06, "cloud": 0.0, "blue": 0.30, "wind": 0.0, "mist": 0.30, "near": 60.0, "far": 460.0, "big": 0.8, "warm": 1.0}},
	Season.AUTUMN: {
		"soft": {"name": "Leaves coming down", "flakes": 0.26, "swell": 0.16, "cloud": 0.0, "wind": 0.2, "mist": 0.22, "near": 40.0, "far": 330.0, "big": 1.0},
		"clear": {"name": "Gold and still", "flakes": 0.04, "swell": 0.04, "cloud": 0.0, "blue": 0.35, "wind": 0.0, "mist": 0.10, "near": 80.0, "far": 560.0, "big": 1.0, "warm": 0.6},
		"thick": {"name": "A storm of leaves", "flakes": 1.0, "swell": 0.0, "cloud": 0.34, "wind": 0.6, "mist": 0.22, "near": 26.0, "far": 210.0, "big": 1.25},
		"mist": {"name": "Grey morning, slow sun", "flakes": 0.08, "swell": 0.05, "cloud": 0.44, "wind": 0.0, "mist": 1.0, "near": 5.0, "far": 72.0, "big": 1.0},
		"wind": {"name": "A blustery day", "flakes": 0.75, "swell": 0.10, "cloud": 0.20, "wind": 3.2, "mist": 0.28, "near": 34.0, "far": 270.0, "big": 1.05},
		"first": {"name": "First light", "flakes": 0.12, "swell": 0.10, "cloud": 0.0, "blue": 0.20, "wind": 0.0, "mist": 0.45, "near": 46.0, "far": 420.0, "big": 1.0, "warm": 1.0}},
}
const FORECAST := {
	Season.SPRING: {"first": "Otis says the sun will stay a little longer tomorrow.", "soft": "Juniper says there will be petals in the air tomorrow.", "clear": "Bram's knee says tomorrow will be blue and mild.",
		"thick": "Pip can smell it: a whole shower of petals tomorrow.", "mist": "Otis thinks there will be mist over the meadow in the morning.", "wind": "Wren has tied everything down. Wind tomorrow!"},
	Season.SUMMER: {"first": "Otis says the sun will stay a little longer tomorrow.", "soft": "Juniper says there will be dandelion fluff in the air tomorrow.", "clear": "Bram's knee says nothing at all. So it will be a fine day tomorrow.",
		"thick": "Pip can smell it: a warm, sleepy day tomorrow.", "mist": "Otis thinks the pond will steam in the morning.", "wind": "Wren has hung up every sock there is. A breeze tomorrow!"},
	Season.AUTUMN: {"first": "Otis says the sun will stay a little longer tomorrow.", "soft": "Juniper says there will be leaves in the air tomorrow.", "clear": "Bram's knee says tomorrow will be gold and still.",
		"thick": "Pip can smell it: every leaf at once tomorrow.", "mist": "Otis thinks tomorrow will take its time getting up.", "wind": "Wren has tied everything down. Wind tomorrow!"},
}
const WEATHER := {
	Season.SPRING: {
		"first": {"Juniper": "Feel that? The sun's got its hand on your back.", "Bram": "First light. I put in one marshmallow less. No, I didn't.", "Wren": "Good light today. I can see every puddle coming. Nearly every.", "Otis": "The light comes in low today. It's looking under things.", "Pip": "There's FLOWERS! EVERYWHERE! I said hello to ALL of them!"},
		"soft": {"Juniper": "Petals, just like that. Nobody threw them.", "Bram": "Something pink fell in my mug. I drank it. It was fine.", "Wren": "Petals don't count as a hit. I asked around.", "Otis": "They take longer to come down than anything else I know.", "Pip": "I caught ONE! A PINK one! It didn't even MELT!"},
		"clear": {"Juniper": "Blue all the way up! You can smell the earth.", "Bram": "Warm ears. I'd forgotten about those.", "Wren": "Clear air, dry sleeves. No excuses for you!", "Otis": "Sit down for a minute. The ground is breathing out.", "Pip": "The grass is GREEN! Who DID that?"},
		"thick": {"Juniper": "It's raining flowers. I don't know how else to say it.", "Bram": "I stood still for a minute. I'm a bush now.", "Wren": "I can't see you for petals. You can't see me. Ha!", "Otis": "The sky is giving it all away at once today.", "Pip": "I ate eleven! They taste like PINK!"},
		"mist": {"Juniper": "Stay close, or whistle. Biscuit will find you.", "Bram": "The meadow's steaming. Like a mug. A very big mug.", "Wren": "Perfect sneaking weather...", "Otis": "The puddles are on their way back up. I like to see them off.", "Pip": "Boo! ...did I scare you?"},
		"wind": {"Juniper": "Hold on to your hat!", "Bram": "The wind stole my marshmallow.", "Wren": "Aim a bit to the left today!", "Otis": "The pines are telling each other something.", "Pip": "I jumped and I nearly FLEW!"}},
	Season.SUMMER: {
		"first": {"Juniper": "Feel that? The sun's got its hand on your back.", "Bram": "First light. I put in one marshmallow less. No, I didn't.", "Wren": "Up early! More day for me to win.", "Otis": "The light comes in low today. It's looking under things.", "Pip": "I got up BEFORE the sun! I told it to HURRY!"},
		"soft": {"Juniper": "That's dandelions, going off to see things.", "Bram": "Fluff in the cocoa. It's an improvement, almost.", "Wren": "You can't catch fluff. I've tried. It's the trying.", "Otis": "Every one of them is a whole dandelion, packed for a journey.", "Pip": "I made a WISH! Then I made ELEVEN more!"},
		"clear": {"Juniper": "Not one cloud. I feel a bit sorry for Otis.", "Bram": "Warm. I've moved my log into the shade. I've moved my cocoa as well.", "Wren": "Sun in my eyes. That's the only way you'll win today.", "Otis": "No clouds today. I'm looking at where they'd be.", "Pip": "The pond is WARM! I put in one TOE!"},
		"thick": {"Juniper": "It's a day for lying about. I've started already.", "Bram": "Too warm to stir fast. So I stir slowly. Comes out better.", "Wren": "I'm fast. I'm just being fast lying down.", "Otis": "You can hear the grass being warm.", "Pip": "I'm a PUDDLE! I'm a puddle of PIP!"},
		"mist": {"Juniper": "Stay close, or whistle. Biscuit will find you.", "Bram": "The pond is steaming. I checked. It isn't cocoa.", "Wren": "Perfect sneaking weather...", "Otis": "The pond is breathing in its sleep.", "Pip": "Boo! ...did I scare you?"},
		"wind": {"Juniper": "Listen to the grass! It's all going somewhere.", "Bram": "A breeze. It can stay.", "Wren": "Aim a bit to the left today!", "Otis": "The meadow is making waves. It has never seen the sea.", "Pip": "I ran WITH the wind and I WON!"}},
	Season.AUTUMN: {
		"first": {"Juniper": "Feel that? The sun's got its hand on your back.", "Bram": "First light. I put in one marshmallow less. No, I didn't.", "Wren": "Good light today. I can see every leaf coming.", "Otis": "The light comes in low today. It's looking under things.", "Pip": "Everything is GOLD! Even my BOOTS!"},
		"soft": {"Juniper": "They come down one at a time, as if somebody were counting.", "Bram": "A leaf fell in my mug. I've had worse.", "Wren": "Catch one before it lands. It counts.", "Otis": "Each of them has waited all year for this bit.", "Pip": "I caught a RED one! And a LITTLE bit of a brown one!"},
		"clear": {"Juniper": "The whole hill is lit up, and nobody had to climb a ladder.", "Bram": "Gold trees, warm mug. Good trade.", "Wren": "Still air. No excuses for you!", "Otis": "It's so still that you can hear a leaf decide.", "Pip": "The trees are YELLOW! On PURPOSE!"},
		"thick": {"Juniper": "I can't see you for leaves! Is that you?", "Bram": "I stood still for a minute. I'm a hedge now.", "Wren": "I can't see you. You can't see me. Ha!", "Otis": "All of them at once. They must have talked about it.", "Pip": "I threw them UP and they came DOWN and I threw them UP!"},
		"mist": {"Juniper": "Stay close, or whistle. Biscuit will find you.", "Bram": "Can't see the pond. Can smell the soup, though.", "Wren": "Perfect sneaking weather...", "Otis": "The sun is taking its time. I don't blame it.", "Pip": "Boo! ...did I scare you?"},
		"wind": {"Juniper": "Hold on to your hat!", "Bram": "The wind stole my marshmallow.", "Wren": "Aim a bit to the left today!", "Otis": "The pines are telling each other something.", "Pip": "I jumped and I nearly FLEW!"}},
}
## On the morning it came.
const CAME := {
	Season.SPRING: {"Juniper": "It walked right past my door this morning. Green, the whole way.", "Bram": "I put the kettle on in winter, and it boiled in spring.", "Wren": "It went across the hollow at a run. I nearly kept up.", "Otis": "I heard it go by. One drop, and then all of them.", "Pip": "SPRING ran through my LEGS! Did you SEE it?!"},
	Season.SUMMER: {"Juniper": "It went by with its sleeves rolled up. I've rolled mine up, too.", "Bram": "It got warm while I was stirring. I stirred on.", "Wren": "Summer ran straight across the pond. I had to go round.", "Otis": "The evening told me it will be staying longer.", "Pip": "My NOSE got warm! Then my OTHER bits got warm!"},
	Season.AUTUMN: {"Juniper": "It turned the trees one after the other, like lamps.", "Bram": "Autumn. At last, weather that goes with soup.", "Wren": "I raced it to the big pine. It had more legs.", "Otis": "It went past quite slowly. I think it was looking, too.", "Pip": "LEAVES! They went WHOOSH! And then there were MORE!"},
	Season.WINTER: {"Juniper": "Everything's white again. I'd missed how quiet it gets.", "Bram": "Snow. Good. My knee was getting bored.", "Wren": "Fresh snow, edge to edge. Who's first? Me.", "Otis": "It came back and lay down as if it had never been away.", "Pip": "It's WHITE again! I have to make ALL the angels!"},
}
## More to talk about, for as long as it lasts.
const TALK := {
	Season.SPRING: {
		"Juniper": ["The roofs are dripping. If you wait, it's almost a tune.", "There are flowers under the windows. I didn't plant them. I water them now.", "My mittens are dry. I don't know what to do with my hands.", "The last of it always hides behind the houses. Have you noticed?"],
		"Bram": ["Cocoa in spring is still cocoa. I've checked.", "Grass on the roof. Flowers on the grass. I only live under it.", "I've turned my log to face the sun. Same log. Better log.", "Mud. You can't drink it. I've looked into it."],
		"Wren": ["There's always enough left for one more snowball. I know where.", "A puddle is just a very flat opponent.", "Grass is faster. I timed it.", "Dry ground! You can hear me coming now. I'm working on that."],
		"Otis": ["It isn't gone. It's in the ground, having a think.", "If you lie down in the grass, the clouds can see you better.", "Every puddle has the whole sky in it. Even the small ones.", "The pond is still asleep. Nobody has told it yet."],
		"Pip": ["I jumped in a PUDDLE! It jumped BACK!", "There's a flower on the ROOF! How did it get UP there?!", "I'm taller than the GRASS! I WIN!", "I found MUD! I saved you SOME!"]},
	Season.SUMMER: {
		"Juniper": ["I hung my scarf on the fence. It looks relieved.", "Somebody keeps the run on Big Hill white, all summer. Nobody will say who.", "The evenings go on and on. I've stopped looking at the clock.", "If you sit still after dark, the little lights come to you."],
		"Bram": ["Cocoa is a summer drink. You just have to believe it.", "I've made the cocoa cold. We don't talk about it.", "Hay in my sleeves. Hay in the pot. It's a theme.", "I put my feet in the pond. They asked to stay."],
		"Wren": ["Hay flies straighter than you'd think. I've done tests.", "First one across the pond wins. I'm always first. It's my pond.", "I swam with the fish. They didn't keep up.", "A hay ball in the sleeve itches until Thursday."],
		"Otis": ["A cloud came by at noon. Just the one. We had a nice time.", "There are poppies by the path. They weren't there, and then they were.", "I lay in the meadow so long that a butterfly used me.", "The fireflies are writing something. I've nearly got the first word."],
		"Pip": ["I paddled! Up to my KNEES! I've got TWO of them!", "I'm allowed up until it's DARK! It's NEVER dark!", "A butterfly sat on my NOSE! I didn't breathe for an HOUR!", "I rolled down the GREEN part of the hill! I'm GREEN now!"]},
	Season.AUTUMN: {
		"Juniper": ["I rake them together, and Pip jumps in. It's a good system.", "The pumpkin by the door winked at me. I think it's the candle.", "It smells of apples and smoke. I've opened every window.", "I keep the best leaf of the day. Today's is red."],
		"Bram": ["Soup or cocoa. I've decided on and.", "There's a toadstool behind my house. We nod.", "I carved a pumpkin. It looks like Otis. I didn't mean it to.", "Leaves in the scarf. They can stay. It's warm in there."],
		"Wren": ["A leaf ball goes WHUFF. I like the WHUFF.", "I ran through every heap. Juniper saw. Juniper sighed.", "Gold trees are easier to hit. They show off.", "You can't sneak on leaves. I've stopped sneaking. I charge."],
		"Otis": ["The larches are the only ones who do it properly. All gold, and then nothing.", "Every leaf lands exactly where it meant to, I think.", "The pond is collecting them. It has good taste.", "The light is lower now. It comes in and sits down."],
		"Pip": ["I was in the leaves! ALL of me! You couldn't even see my HAT!", "I found a red one as big as my FACE!", "The pumpkin has TEETH! It's a NICE pumpkin!", "I'm a HEDGEHOG! Look! I'm stuck all OVER!"]},
}
## What an idea from the short list says instead.
const IDEAS := {
	Season.SPRING: {"angel": "Lie down and make an angel", "stars": "Lie down under the stars", "family": "Make a family of angels", "snowman": "Build a snowman from the last of the snow", "trees": "Shake the last snow off the pines"},
	Season.SUMMER: {"angel": "Lie down in the grass", "stars": "Lie in the grass under the stars", "family": "Make a family of grass angels", "trees": "Hit five pines with hay balls"},
	Season.AUTUMN: {"angel": "Make an angel in the leaves", "stars": "Lie in the leaves under the stars", "family": "Make a family of leaf angels", "trees": "Shake leaves off the trees"},
}
## Ideas that only some seasons have: nobody is asked to skate on open water, or to jump into leaves when there are none.
const WHEN := {"skate": [0, 1], "glide": [0, 1], "leaves": [3], "paddle": [2, 3], "flies": [2]}
static func possible(k: String) -> bool: return not WHEN.has(k) or G.season.now in WHEN[k]
## Diary lines are written in the same words all year, and some of them have snow in them.
const DIARY := [[" through the snow", " across the hollow"], ["let the snow do the work", "let the day go by"]]
const LEAVE := {"angels": true}      # surprises that wait for more snow

static var _snow := RegEx.create_from_string("(?i)\\b(snow|snows|snowed|snowing|snowy|snowflakes?|icicles?|frost\\w*)\\b"); static var _wint := RegEx.create_from_string("(?i)\\b(winter\\w*|when it's cold|snowed over)\\b")
## Does this sentence need snow to be true?
static func cold(l: String) -> bool: return _snow.search(l) != null
static func wintry(l: String) -> bool: return _wint.search(l) != null
## May it be said by somebody who stands here?
static func holds(l: String, at: Vector3) -> bool: return G.season.idle() or not (wintry(l) and G.season.now != Season.WINTER) and (not cold(l) or G.season.cover(at.x, at.z) > 0.5)
## Only what may be said; and if that is nothing, whatever mentions it least.
static func sift(a: Array, at: Vector3) -> Array: var o := a.filter(holds.bind(at)); return o if not o.is_empty() else a
static func _of(d: Dictionary, k: String, n := "") -> Variant: var s: Dictionary = d.get(G.season.now, {}); var v: Variant = s.get(k); return v if n == "" or v == null else (v as Dictionary).get(n)

static func sky(kind: String, was: Dictionary) -> Dictionary:
	var s: Variant = _of(SKY, kind); if s == null: return was
	var o: Dictionary = s.duplicate(); if was.has("warm") and not o.has("warm"): o.warm = was.warm
	return o
static func sky_name(kind: String, season: String) -> String: var s: Dictionary = SKY.get(Season.NAMES.find(season), {}); return s.get(kind, {}).get("name", "")
static func forecast(kind: String, season: int) -> String: return FORECAST.get(season, Days.FORECAST).get(kind, Days.FORECAST[kind])
static func idea(q: Array) -> Array:
	if G.season == null or q.is_empty(): return q
	var t: Variant = _of(IDEAS, q[0]); var o := q.duplicate(); o[2] = t if t != null else Stuff.as_of(q[2], Season.NAMES[G.season.now]); return o
## What a friend says about today: first of all that it has come, then the weather.
static func weather(n: String, lines: Array, at: Vector3) -> Array:
	if G.world.night < 0.3 and G.days.log.has("came"): return [CAME[G.season.now][n]] if CAME.has(G.season.now) else lines
	if G.world.night < 0.3: var l: Variant = _of(WEATHER, G.days.sky_of(G.days.n), n); if l != null: return [l]
	return sift(lines, at)
static func talk(n: String, lines: Array, at: Vector3) -> Array:
	if G.season.idle(): return lines
	var more: Variant = _of(TALK, n); return sift(lines + (more if more != null else []), at)
static func diary(l: Array) -> Array: return l.map(_reworded) if G.season.now != Season.WINTER else l
static func _reworded(s: String) -> String:
	for q: Array in DIARY: s = s.replace(q[0], q[1])
	return Stuff.as_of(s, Season.NAMES[G.season.now])
static func gift(bag: Array) -> String:
	if G.season.now != Season.WINTER: for k: String in bag: if not LEAVE.has(k): return k
	return bag[0]
## "Back to the snow", while there is some.
static func outside() -> String: return "Back to the snow" if G.season.now == Season.WINTER else "Back outside"
static func lie_down(p: Player) -> String: return "Make a snow angel" if G.season.snow(p.position.x, p.position.z) else ("Lie down in the grass" if G.season.now != Season.AUTUMN else "Lie down in the leaves")
static func greeting() -> String: return "Good morning" if not G.season.turning() else "Good morning, %s" % Season.NAMES[G.season.now]

# ---------------------------------------------------------------- at bedtime
const STAY := ["Let winter stay", "Let spring stay", "Let summer stay", "Let autumn stay"]; const COME := ["Let winter come back", "Let spring come", "Let summer come", "Let autumn come"]
const HINT := ["It comes in the morning, and covers everything up again.", "It will walk out of your door in the morning. Winter comes back whenever you ask.", "Green all over, and the pond is open. Hay flies as well as snow does.", "Gold all over, and the pond is open. Leaves fly as well as snow does."]
## The part of the bedtime page that is about the seasons: a button for each, and tomorrow's weather to go with it. Everybody is asked before anything happens.
## Hands back the button of the season that is chosen.
static func page(v: Control, again: Callable, pick: int) -> Button:
	var ui := G.ui; var s := G.season; if pick < 0: pick = s.now
	v.add_child(ui.label(forecast(G.days.sky_of(G.days.n + 1), pick), 18, UI.SKY.darkened(0.15), 500))
	var row := GridContainer.new(); row.columns = 2; row.add_theme_constant_override("h_separation", 8); row.add_theme_constant_override("v_separation", 6); v.add_child(row); var at := 0
	for i: int in Season.READY:
		var b := ui.button(STAY[i] if i == s.now else COME[i], again.bind(i), i == pick, 17); b.name = "Season%d" % i; b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; row.add_child(b); if i == pick: at = row.get_child_count() - 1
	Edge.mark(row, at)
	if pick != s.now and HINT[pick] != "": var l := ui.label(HINT[pick], 15, UI.MUTE.darkened(0.12), 500); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
	return row.get_child(at)
static func ask(pick: int, stop: bool) -> void:
	var s := G.season; if pick < 0: pick = s.now
	var line := "%s would like to sleep until morning." if not stop else "%s would like to sleep, and stop for today."
	if pick != s.now: line = "%%s would like to sleep, and wake up in %s." % Season.NAMES[pick] if not stop else "%%s would like to sleep, and stop for today.\nTomorrow it is %s." % Season.NAMES[pick]
	G.party.pages.ask(line, func() -> void: s.next = pick; G.main.sleep(stop))
