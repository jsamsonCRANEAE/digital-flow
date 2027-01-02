class_name Fish
extends RefCounted
## Who lives in the water: what they are called, when and where they like to be, how long they get, and one thing worth knowing about each.
## The facts are true. Whoever is made up says so (`made`). What they look like: fish_build.gd. How you meet them: fishing.gd.
##
##   in     which water: "pond" or "sea"                at    what time of day, nothing = any
##   sky    what weather, nothing = any                 deep  0 near the top, 1 half way, 2 at the bottom
##   cm     from small to very large                    who   how somebody speaks of them who only saw them go by
##   watch  nobody fishes for this one: why             warm  only when the pond is open
##
## Nobody depends on luck alone: each kind of weather comes once in five days, every evening gets dark, and Fishing.pick() lets new faces go first.

const KINDS := {
	"perch": {"name": "Perch", "a": "a perch", "in": ["pond"], "at": ["morning", "day", "dusk"], "deep": [1, 2], "cm": [12, 46], "who": "somebody with stripes", "say": "Lays its eggs in one long ribbon and hangs it over a twig."},
	"roach": {"name": "Roach", "a": "a roach", "in": ["pond"], "deep": [1, 2], "cm": [10, 40], "who": "somebody silver", "say": "In winter most of them move into the little streams. The bold ones go, the shy ones stay."},
	"stickle": {"name": "Stickleback", "a": "a stickleback", "in": ["pond", "sea"], "deep": [0], "cm": [3, 8], "who": "somebody very small", "say": "Three spines and no fear. The fathers build the nest and mind the eggs."},
	"trout": {"name": "Brown trout", "a": "a brown trout", "in": ["pond"], "at": ["morning", "day", "dusk"], "deep": [0, 1], "cm": [20, 70], "who": "somebody with red spots", "say": "Keeps to the same few places summer and winter: the points, the islands, the lake's front door."},
	"white": {"name": "Whitefish", "a": "a whitefish", "in": ["pond"], "at": ["morning", "day"], "deep": [1], "cm": [22, 52], "who": "somebody pale", "say": "Goes up and down every day after its dinner, which is almost too small to see."},
	"char": {"name": "Arctic char", "a": "an Arctic char", "in": ["pond"], "at": ["morning", "dusk"], "deep": [2], "cm": [20, 66], "who": "somebody with a red belly", "say": "Lives further north than any other freshwater fish. In one lake up there it is the only one."},
	"pike": {"name": "Pike", "a": "a pike", "in": ["pond"], "at": ["dusk", "morning"], "deep": [0, 1], "cm": [38, 112], "who": "somebody long", "say": "From standing quite still to gone, quicker than you can blink. It needs a wire: those teeth cut a line."},
	"burbot": {"name": "Burbot", "a": "a burbot", "in": ["pond"], "at": ["night"], "deep": [2], "cm": [26, 84], "who": "somebody with one whisker", "say": "A cod that lives in lakes. At night, under the ice, they meet and roll up into a ball."},
	"eel": {"name": "Eel", "a": "an eel", "watch": "There are so few eels left that nobody fishes for them any more. This one swam by, and that is the best way to meet it.", "in": ["pond", "sea"], "at": ["night"], "deep": [2], "cm": [40, 90], "who": "somebody like a ribbon", "say": "Swims all the way to the Sargasso Sea to have its young. Nobody has ever watched it happen."},
	"carp": {"name": "Carp", "a": "a carp", "warm": true, "in": ["pond"], "at": ["night", "morning"], "deep": [1, 2], "cm": [32, 86], "who": "somebody round and slow", "say": "Can pull for a quarter of an hour, and then looks at you as if nothing had happened."},
	"tench": {"name": "Tench", "a": "a tench", "warm": true, "in": ["pond"], "at": ["morning", "dusk"], "deep": [2], "cm": [20, 56], "who": "somebody who blows tiny bubbles", "say": "People used to call it the doctor fish. It has never passed an exam."},
	"mitten": {"name": "Mittenfin", "a": "a mittenfin", "made": true, "in": ["pond"], "sky": ["soft"], "deep": [1], "cm": [12, 24], "who": "somebody woolly", "say": "Somebody lost a mitten once. It has found work."},
	"flurry": {"name": "Flurry", "a": "a flurry", "made": true, "in": ["pond"], "sky": ["thick"], "deep": [1], "cm": [10, 26], "who": "somebody as round as a snow globe", "say": "When it laughs, it snows in there."},
	"boot": {"name": "Boot lodger", "a": "a boot lodger", "made": true, "in": ["pond", "sea"], "sky": ["mist", "wind"], "deep": [2], "cm": [22, 44], "who": "somebody in a boot", "say": "It says the boot came furnished."},
	"lamp": {"name": "Nightlight", "a": "a nightlight", "made": true, "in": ["pond"], "at": ["night"], "deep": [0], "cm": [6, 16], "who": "somebody with a light", "say": "Swims ahead of the little ones who don't like the dark."},
	"grayling": {"name": "Grayling", "a": "a grayling", "in": ["stream"], "deep": [0, 1, 2], "cm": [22, 52], "who": "somebody with a sail", "say": "People say it smells of thyme. That is where its Latin name comes from."},
	"herring": {"name": "Herring", "a": "a herring", "in": ["sea"], "at": ["dusk", "night"], "deep": [0, 1], "cm": [14, 38], "who": "somebody who shines like a spoon", "say": "At night they tick at each other, with tiny bubbles from the back end. What it means, nobody knows."},
	"mackerel": {"name": "Mackerel", "a": "a mackerel", "in": ["sea"], "at": ["morning", "day", "dusk"], "deep": [0, 1], "cm": [20, 48], "who": "somebody in a hurry", "say": "Has to swim all its life, or it couldn't breathe. It doesn't seem to mind."},
	"cod": {"name": "Cod", "a": "a cod", "in": ["sea"], "deep": [2], "cm": [34, 112], "who": "somebody with one hair of a beard", "say": "Sings to the one it likes, with thumps and growls, and mostly at night."},
	"pollack": {"name": "Pollack", "a": "a pollack", "in": ["sea"], "at": ["morning", "dusk"], "deep": [1, 2], "cm": [26, 84], "who": "somebody with big eyes", "say": "Stays in the same place all its life, and dives for home when somebody pulls."},
	"flounder": {"name": "Flounder", "a": "a flounder", "in": ["sea"], "at": ["morning", "day", "dusk"], "deep": [2], "cm": [16, 48], "who": "somebody flat", "say": "Starts out with an eye on each side, like everybody. Then one of them moves over."},
	"bass": {"name": "Sea bass", "a": "a sea bass", "in": ["sea"], "at": ["dusk", "morning"], "deep": [0, 1], "cm": [30, 86], "who": "somebody with a spiky back", "say": "Grows slowly and gets old. Some of them are older than the people who meet them."},
	"garfish": {"name": "Garfish", "a": "a garfish", "in": ["sea"], "at": ["day"], "deep": [0], "cm": [38, 84], "who": "somebody like a knitting needle", "say": "Its bones are green. Really. Like grass."},
	"wrasse": {"name": "Ballan wrasse", "a": "a ballan wrasse", "in": ["sea"], "at": ["morning", "day"], "deep": [2], "cm": [22, 58], "who": "somebody with thick lips", "say": "Every one of them is born a girl. A few become fathers when they are older."},
	"mullet": {"name": "Mullet", "a": "a mullet", "in": ["sea"], "at": ["day"], "deep": [0], "cm": [30, 68], "who": "somebody grey and very careful", "say": "Ten years old before it has a family, and too clever for most crumbs."},
	"lump": {"name": "Lumpsucker", "a": "a lumpsucker", "watch": "Lumpsuckers have work to do on their stone. So we only look, and wave.", "in": ["sea"], "deep": [2], "cm": [22, 46], "who": "somebody like a ball", "say": "The father guards the eggs for weeks and fans them, holding on to a rock with his belly."},
	"letter": {"name": "Letterfish", "a": "a letterfish", "made": true, "in": ["sea"], "sky": ["mist"], "deep": [1], "cm": [14, 30], "who": "somebody with a stamp on", "say": "Always on its way to somebody. You are not the address."},
}
const WATER := {"pond": "The pond", "sea": "The sea", "stream": "The stream"}
const ART := ["in pencil", "in ink", "in watercolour"]      # how good the drawing in the book is: one step for each leap you let it have

static func of(id: String) -> Dictionary: return KINDS.get(id, {})
static func a(id: String) -> String: return KINDS[id].a if KINDS.has(id) else "a fish"
static func living(water: String) -> Array: return KINDS.keys().filter(func(k: String) -> bool: return water in KINDS[k]["in"])

# ---------------------------------------------------------------- when
## Four parts of a day, by the clock of the sky. See World.KEYS: the sun is up from 0.86 on, sets at about 0.40, and the night waits at 0.66.
static func hour(tod: float) -> String: return "morning" if tod >= 0.82 or tod < 0.05 else ("day" if tod < 0.28 else ("dusk" if tod < 0.43 else "night"))
## The bright morning after the light has turned is as good as a clear day.
static func weather(sky: String) -> String: return "clear" if sky == "first" else sky
static func likes(id: String, hour_: String, sky: String) -> bool:
	var q: Dictionary = KINDS[id]; return (not q.has("at") or hour_ in q.at) and (not q.has("sky") or weather(sky) in q.sky)
## Everybody who is down there right now, in this water and so deep.
static func about(live: Array, hour_: String, sky: String, deep: int, ice := true) -> Array:
	return KINDS.keys().filter(func(k: String) -> bool: return (KINDS[k]["in"] as Array).any(func(w: String) -> bool: return w in live) and deep in KINDS[k].deep and not KINDS[k].has("watch") and not (ice and KINDS[k].has("warm")) and likes(k, hour_, sky))

# ---------------------------------------------------------------- how somebody speaks of them
const HOURS := {"morning": "early in the morning", "day": "in the middle of the day", "dusk": "when the sun goes down", "night": "after dark"}
const SKIES := {"soft": "on a day of soft snow", "clear": "on a bright, still day", "thick": "when the big flakes fall", "mist": "in the mist", "wind": "when it's windy"}
## Where to look for somebody nobody has met. `bands` are the words of that water for near the top, half way and the bottom.
static func trace(id: String, bands: Array) -> String:
	var q: Dictionary = KINDS[id]; var o: Array = []
	if q.has("sky"): o.append(_or(q.sky.map(func(s: String) -> String: return SKIES[s])))
	if q.has("at") and "morning" in q.at and "day" in q.at and q.at.size() == 2: o.append("before the sun goes down")
	elif q.has("at") and q.at.size() < 3: o.append(_or(q.at.map(func(s: String) -> String: return HOURS[s])))
	elif q.has("at"): o.append("while it's light")
	o.append(bands[q.deep[0]]); return "%s: %s." % [Friends._cap(q.who), ", ".join(o)]
static func _or(l: Array) -> String: return " or ".join(l)
## How long, in words people use.
static func long(cm: float) -> String: return "%d cm" % roundi(cm) if cm < 99.5 else "%.2f m" % (cm / 100.0)
## How long it is in the hollow, where everything is a little rounder than life. The small ones would be lost in a mitten.
static func metres(cm: float) -> float: return clampf(cm * 0.0102 + 0.07, 0.16, 1.02)
