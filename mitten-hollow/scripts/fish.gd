class_name Fish
extends RefCounted
## Who lives in the water: what they are called, when and where they like to be, how long they get, and one thing worth knowing about each.
## The facts are true. Whoever is made up says so (`made`). What they look like: fish_build.gd. How you meet them: fishing.gd.
##
##   in     which water: "pond" or "sea"                at    what time of day, nothing = any
##   sky    what weather, nothing = any                 deep  0 near the top, 1 half way, 2 at the bottom
##   cm     from small to very large                    who   how somebody speaks of them who only saw them go by
##
## Nobody depends on luck alone: each kind of weather comes once in five days, every evening gets dark, and Fishing.pick() lets new faces go first.

const KINDS := {
	"perch": {"name": "Perch", "a": "a perch", "in": ["pond"], "at": ["day"], "deep": [1], "cm": [14, 46], "who": "somebody with stripes", "say": "Goes about in a gang, all of them in striped shirts."},
	"roach": {"name": "Roach", "a": "a roach", "in": ["pond"], "deep": [0, 1], "cm": [10, 38], "who": "somebody silver", "say": "Red eyes, and not tired at all."},
	"stickle": {"name": "Stickleback", "a": "a stickleback", "in": ["pond", "sea"], "deep": [0], "cm": [3, 9], "who": "somebody very small", "say": "Three spines and no fear. The fathers build the nest and mind the eggs."},
	"carp": {"name": "Carp", "a": "a carp", "in": ["pond"], "at": ["morning", "day", "dusk"], "deep": [2], "cm": [30, 92], "who": "somebody round and slow", "say": "Spends the winter half asleep at the bottom. You woke it. It doesn't mind."},
	"pike": {"name": "Pike", "a": "a pike", "in": ["pond"], "at": ["dusk", "morning"], "deep": [0], "cm": [38, 118], "who": "somebody long", "say": "Keeps so still among the reeds that everybody takes it for a branch."},
	"grayling": {"name": "Grayling", "a": "a grayling", "in": ["pond"], "at": ["morning"], "deep": [1], "cm": [22, 54], "who": "somebody with a sail", "say": "People say it smells of thyme. That is where its Latin name comes from."},
	"char": {"name": "Arctic char", "a": "an Arctic char", "in": ["pond"], "at": ["morning", "day"], "sky": ["clear"], "deep": [2], "cm": [20, 62], "who": "somebody with a red belly", "say": "No other freshwater fish lives as far north. It finds this pond rather warm."},
	"burbot": {"name": "Burbot", "a": "a burbot", "in": ["pond"], "at": ["night"], "deep": [1, 2], "cm": [26, 84], "who": "somebody with one whisker", "say": "The only cod that lives in fresh water. Loves the cold, loves the dark, has one whisker."},
	"eel": {"name": "Eel", "a": "an eel", "in": ["pond", "sea"], "at": ["night"], "deep": [2], "cm": [34, 98], "who": "somebody like a ribbon", "say": "Was born in the Sargasso Sea, an ocean away. Nobody has ever watched it happen."},
	"mitten": {"name": "Mittenfin", "a": "a mittenfin", "made": true, "in": ["pond"], "sky": ["soft"], "deep": [1], "cm": [12, 24], "who": "somebody woolly", "say": "Somebody lost a mitten once. It has found work."},
	"flurry": {"name": "Flurry", "a": "a flurry", "made": true, "in": ["pond"], "sky": ["thick"], "deep": [1], "cm": [10, 26], "who": "somebody as round as a snow globe", "say": "When it laughs, it snows in there."},
	"boot": {"name": "Boot lodger", "a": "a boot lodger", "made": true, "in": ["pond", "sea"], "sky": ["mist", "wind"], "deep": [2], "cm": [22, 44], "who": "somebody in a boot", "say": "It says the boot came furnished."},
	"lamp": {"name": "Nightlight", "a": "a nightlight", "made": true, "in": ["pond"], "at": ["night"], "deep": [0], "cm": [6, 16], "who": "somebody with a light", "say": "Swims ahead of the little ones who don't like the dark."},
	"herring": {"name": "Herring", "a": "a herring", "in": ["sea"], "at": ["dusk", "night"], "deep": [0, 1], "cm": [14, 38], "who": "somebody who shines like a spoon", "say": "Lets out tiny bubbles at night, from the back end. Scientists think that is how herring talk."},
	"mackerel": {"name": "Mackerel", "a": "a mackerel", "in": ["sea"], "at": ["morning", "day"], "deep": [0, 1], "cm": [20, 52], "who": "somebody in a hurry", "say": "Never stops swimming, not even to sleep. If it did, it would sink."},
	"cod": {"name": "Cod", "a": "a cod", "in": ["sea"], "deep": [2], "cm": [34, 112], "who": "somebody with a beard, well, one hair of it", "say": "Grunts when it has something to say. Mostly it has."},
	"flounder": {"name": "Flounder", "a": "a flounder", "in": ["sea"], "at": ["morning", "day", "dusk"], "deep": [2], "cm": [16, 46], "who": "somebody flat", "say": "Starts out with an eye on each side. Then one of them moves over."},
	"garfish": {"name": "Garfish", "a": "a garfish", "in": ["sea"], "at": ["morning", "day"], "sky": ["clear"], "deep": [0], "cm": [38, 84], "who": "somebody like a knitting needle", "say": "Its bones are green. Really. Like grass."},
	"lump": {"name": "Lumpsucker", "a": "a lumpsucker", "in": ["sea"], "sky": ["wind"], "deep": [2], "cm": [12, 44], "who": "somebody like a ball", "say": "Not much of a swimmer. It has a sucker on its belly and holds on to a stone."},
	"letter": {"name": "Letterfish", "a": "a letterfish", "made": true, "in": ["sea"], "sky": ["mist"], "deep": [1], "cm": [14, 30], "who": "somebody with a stamp on", "say": "Always on its way to somebody. You are not the address."},
}
const WATER := {"pond": "The pond", "sea": "The sea"}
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
static func about(live: Array, hour_: String, sky: String, deep: int) -> Array:
	return KINDS.keys().filter(func(k: String) -> bool: return (KINDS[k]["in"] as Array).any(func(w: String) -> bool: return w in live) and deep in KINDS[k].deep and likes(k, hour_, sky))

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
