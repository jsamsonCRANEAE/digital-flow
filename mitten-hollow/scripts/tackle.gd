class_name Tackle
extends RefCounted
## Every number about fishing, in one place: lines, knots, rods, reels, baits, and how each kind bites and fights. The sums are in line_sim.gd.
## Where each number comes from is in docs/fishing.md. Here behind it: S = a source says so, W = worked out from one, O = our reading, to be put right
## when somebody knows better. Metres, kilograms, newtons, seconds, unless it says otherwise. 1 kg of pull = 9.8 N.

# ---------------------------------------------------------------- what holds
## kg: what the maker says it holds     tie: how much of that is left at the knot     give: how much longer it is when it breaks     seen: how well fish see it     thin: how easily an edge of ice or a stone wears it (O)
const LINES := {
	"n14": {"name": "nylon 0.14", "kg": 2.25, "tie": 0.90, "give": 0.25, "seen": 0.25},      # S S S(20 to 30 %) O
	"n16": {"name": "nylon 0.16", "kg": 3.0, "tie": 0.90, "give": 0.25, "seen": 0.3},
	"n20": {"name": "nylon 0.20", "kg": 3.6, "tie": 0.90, "give": 0.25, "seen": 0.4},
	"n25": {"name": "nylon 0.25", "kg": 5.5, "tie": 0.90, "give": 0.25, "seen": 0.5},
	"n30": {"name": "nylon 0.30", "kg": 8.0, "tie": 0.90, "give": 0.25, "seen": 0.6},
	"f20": {"name": "fluorocarbon 0.20", "kg": 3.2, "tie": 0.79, "give": 0.25, "seen": 0.15, "thin": 0.6},
	"b10": {"name": "braid 0.10", "kg": 7.0, "tie": 0.63, "give": 0.04, "seen": 1.0, "thin": 2.5},
	"b16": {"name": "braid 0.16", "kg": 10.0, "tie": 0.63, "give": 0.04, "seen": 1.0, "thin": 2.5}}
static func holds(id: String) -> float: return float(LINES[id].kg) * 9.8 * float(LINES[id].tie)      # N, at the knot, when it is new
const DRAG_SHARE := 0.28         # S: a quarter to a third of what the line holds, measured straight off the rod
const RUB := 0.35                # W: friction in the rings, exp(RUB * angle). Measured: x1.5 at 30 degrees and x2 at 60 with a light drag, x1 and x1.5 with a strong one
const STICKY := 1.15             # O: how much more it takes to start a good drag than to keep it going

## long: metres     third: the load that bends it by a third of its length (power)     bow: where it bends, butt to tip (action)     winch: how hard the reel can wind at all     gain: metres a turn     turns: a second, with nobody on
const RODS := {
	"ice_s": {"name": "short ice rod, light", "long": 0.61, "third": 2.0, "bow": [0.12, 0.30, 0.58], "winch": 6.5, "gain": 0.34, "turns": 3.0},      # S length, O the rest
	"ice_m": {"name": "ice rod, medium", "long": 0.74, "third": 4.0, "bow": [0.16, 0.32, 0.52], "winch": 10.0, "gain": 0.38, "turns": 3.0},
	"ice_h": {"name": "ice rod, strong", "long": 0.91, "third": 8.5, "bow": [0.20, 0.34, 0.46], "winch": 20.0, "gain": 0.44, "turns": 3.0},
	"spin_s": {"name": "light spinning rod", "long": 2.1, "third": 2.4, "bow": [0.14, 0.32, 0.54], "winch": 14.0, "gain": 0.65, "turns": 3.0, "throws": [4.0, 20.0]},      # S length (1.8 to 2.1) and what it throws, the rest O
	"spin_m": {"name": "spinning rod, medium", "long": 2.1, "third": 4.8, "bow": [0.20, 0.34, 0.46], "winch": 26.0, "gain": 0.72, "turns": 3.0, "throws": [12.0, 45.0]}}

## g: what hangs on the line, hook and lead     food: what it is     hook: 1 is a small one     trace: a piece of wire that teeth cannot cut
const BAITS := {
	"maggot": {"name": "two maggots on a tiny jig", "g": 1.5, "food": "maggot", "hook": 0.7, "live": 0.3},
	"worm": {"name": "a worm on a jig", "g": 4.0, "food": "worm", "hook": 1.0, "live": 0.4},
	"bread": {"name": "a pinch of bread", "g": 1.5, "food": "bread", "hook": 0.8, "live": 0.0},
	"spoon": {"name": "a little spoon that flutters", "g": 7.0, "food": "shiny", "hook": 1.2, "live": 0.0},
	"minnow": {"name": "a minnow made of wood, on a wire", "g": 9.0, "food": "fish", "hook": 1.6, "live": 0.0, "trace": true},
	# for open water. rig: a lure is wound in, a float drifts with the bait below it, a lead lies on the bottom
	"spinner": {"name": "a spoon of 18 g", "g": 18.0, "food": "shiny", "hook": 1.2, "live": 0.0, "rig": "lure", "trace": true},
	"crumb": {"name": "bread under a float", "g": 10.0, "food": "bread", "hook": 0.9, "live": 0.0, "rig": "float", "under": 0.5},
	"strip": {"name": "a worm under a float", "g": 10.0, "food": "worm", "hook": 1.0, "live": 0.4, "rig": "float", "under": 1.3},
	"lead": {"name": "a worm, and 40 g of lead", "g": 40.0, "food": "worm", "hook": 1.2, "live": 0.4, "rig": "lead"}}
const MOUTHFUL := 6.0            # O: cm of fish for a hook of size 1. Nobody takes what does not fit into their mouth
## Ready-made, for whoever just wants to sit down.
const SETS := {
	"fine": {"name": "Small and fine", "rod": "ice_s", "line": "n14", "bait": "maggot", "say": "For roach, and for everybody with a small mouth."},
	"all": {"name": "A bit of everything", "rod": "ice_m", "line": "n20", "bait": "worm", "say": "Most of them like a worm."},
	"big": {"name": "For the long ones", "rod": "ice_h", "line": "b16", "bait": "minnow", "say": "For pike. Sharp teeth, so there is a wire in front."},
	"spoon": {"open": true, "name": "A spoon to throw", "rod": "spin_m", "line": "b10", "bait": "spinner", "drag": 0.6, "say": "For everybody who likes a chase. Let it sink, then keep it moving."},
	"float": {"open": true, "name": "A float", "rod": "spin_s", "line": "n20", "bait": "strip", "say": "For sitting and looking. Most of them like a worm."},
	"bread": {"open": true, "name": "A float, with bread", "rod": "spin_s", "line": "n16", "bait": "crumb", "say": "For the careful ones."},
	"lead": {"open": true, "name": "On the bottom", "rod": "spin_m", "line": "n30", "bait": "lead", "say": "Patience, and for whoever lives down there."}}
## The ready-made set somebody starts with, through the ice or in open water; and is this one for the other kind of water?
static func set_for(id: String, open: bool) -> String: return id if SETS.has(id) and SETS[id].has("open") == open else ("spoon" if open else "all")

# ---------------------------------------------------------------- who pulls
## mouth: soft lips need little to take a hook, and tear; hard ones need a firm strike and never tear
const MOUTH := {"soft": [2.6, 7.0, 16.0], "firm": [6.0, 18.0, 30.0], "hard": [13.0, 999.0, 0.0]}      # O: N for a hook that sits; N at which it tears; and so much more a kilogram. S: perch from 30 cm on and zander are hard, carp and mullet have thick lips, roach lose the hook most easily
## fat: [a, b], weight in grams = a * cm ^ b (O, checked against the lengths and weights in S)     fast: body lengths a second, flat out (S pike, mackerel, trout; the rest O)     pull: times what its weight says (O)     lasts: times what a fight of its weight takes (S: pike never long but always frantic, carp a quarter of an hour)
## likes: what it eats, 0 to 1     lively: how much the bait should move, 0 still, 1 wild     rest: how long it has to hang still before somebody takes it (S: bites come in the pause, longer when it is cold)
## shy: how easily it is frightened     run: where it goes, [down, sideways]     cover: S, it makes for the weed
## bite: taps [from, to], how hard a tap is (N), seconds between, how it takes it (-1 down, 1 up, 0 aside), how hard it pulls then, and how long until it spits it out. O, after what anglers say in S
const FISH := {
	"perch": {"fat": [0.0117, 3.06], "fast": 11.0, "pull": 1.0, "mouth": "soft", "hard": 30.0, "likes": {"worm": 1.0, "shiny": 0.9, "maggot": 0.7, "fish": 0.5}, "lively": 0.6, "rest": 1.4, "shy": 0.3, "run": [0.5, 0.6], "bite": [[1, 4], 0.4, [0.30, 0.8], -1, 1.2, 2.0]},
	"roach": {"fat": [0.0095, 3.10], "fast": 11.0, "pull": 0.8, "mouth": "soft", "slip": 1.5, "likes": {"maggot": 1.0, "bread": 0.6, "worm": 0.5}, "lively": 0.2, "rest": 2.2, "shy": 0.7, "run": [0.3, 0.5], "bite": [[2, 5], 0.16, [0.18, 0.5], -1, 0.5, 1.0]},
	"stickle": {"fat": [0.0090, 3.10], "fast": 12.0, "pull": 1.0, "mouth": "soft", "likes": {"maggot": 1.0, "worm": 0.6, "bread": 0.3}, "lively": 0.4, "rest": 0.8, "shy": 0.2, "run": [0.2, 0.4], "bite": [[3, 7], 0.05, [0.15, 0.4], 0, 0.10, 1.2]},
	"trout": {"fat": [0.0100, 3.02], "fast": 13.0, "pull": 1.15, "mouth": "firm", "likes": {"worm": 1.0, "maggot": 0.8, "shiny": 0.8, "fish": 0.5}, "lively": 0.6, "rest": 1.2, "shy": 0.6, "run": [0.3, 1.0], "leaps": true, "turns": true, "bite": [[0, 2], 0.5, [0.25, 0.7], 0, 1.8, 1.4]},
	"white": {"fat": [0.0070, 3.08], "fast": 11.0, "pull": 1.0, "mouth": "soft", "likes": {"maggot": 1.0, "worm": 0.4, "shiny": 0.3}, "lively": 0.35, "rest": 2.0, "shy": 0.6, "run": [0.6, 0.6], "bite": [[1, 3], 0.14, [0.25, 0.6], 1, 0.5, 1.1]},
	"char": {"fat": [0.0083, 3.05], "fast": 11.0, "pull": 1.1, "mouth": "firm", "likes": {"shiny": 1.0, "maggot": 0.9, "worm": 0.8, "fish": 0.5}, "lively": 0.55, "rest": 1.6, "shy": 0.5, "run": [0.6, 0.8], "leaps": true, "bite": [[1, 2], 0.5, [0.4, 0.9], -1, 1.5, 1.4]},
	"pike": {"fat": [0.0055, 3.06], "fast": 13.0, "pull": 1.1, "lasts": 0.36, "mouth": "hard", "likes": {"fish": 1.0, "shiny": 0.8, "worm": 0.2}, "lively": 0.5, "rest": 1.5, "shy": 0.2, "run": [0.25, 1.0], "teeth": true, "leaps": true, "cover": true, "bite": [[0, 1], 1.0, [0.5, 1.0], 0, 5.0, 5.0]},
	"burbot": {"fat": [0.0062, 3.03], "fast": 6.0, "pull": 0.8, "mouth": "firm", "likes": {"fish": 1.0, "worm": 1.0, "shiny": 0.4}, "lively": 0.2, "rest": 1.5, "shy": 0.1, "run": [1.0, 0.2], "bite": [[1, 2], 0.6, [0.8, 1.8], -1, 2.0, 6.0]},
	"carp": {"fat": [0.0170, 2.97], "fast": 7.0, "pull": 1.15, "lasts": 1.3, "mouth": "firm", "likes": {"bread": 1.0, "worm": 0.9, "maggot": 0.7}, "lively": 0.08, "rest": 4.0, "shy": 0.8, "run": [0.5, 0.9], "cover": true, "bite": [[1, 3], 0.25, [0.9, 2.2], -1, 1.8, 2.8]},
	"tench": {"fat": [0.0140, 3.02], "fast": 6.0, "pull": 1.15, "mouth": "firm", "likes": {"worm": 1.0, "maggot": 0.9, "bread": 0.8}, "lively": 0.05, "rest": 4.0, "shy": 0.6, "run": [0.8, 0.6], "cover": true, "bite": [[1, 3], 0.2, [0.8, 2.0], 1, 1.2, 3.0]},
	"mitten": {"fat": [0.0100, 3.00], "fast": 6.0, "pull": 0.5, "mouth": "soft", "likes": {"bread": 1.0, "worm": 0.6, "maggot": 0.6, "shiny": 0.4}, "lively": 0.4, "rest": 1.0, "shy": 0.3, "run": [0.2, 0.4], "bite": [[1, 3], 0.3, [0.4, 0.9], 1, 0.7, 2.2]},
	"flurry": {"fat": [0.0300, 3.00], "fast": 3.0, "pull": 0.4, "mouth": "soft", "likes": {"bread": 1.0, "shiny": 0.8, "maggot": 0.6, "worm": 0.5}, "lively": 0.5, "rest": 1.0, "shy": 0.5, "run": [0.1, 0.5], "bite": [[2, 4], 0.25, [0.3, 0.7], 1, 0.6, 2.0]},
	"boot": {"fat": [0.0200, 3.00], "fast": 2.5, "pull": 0.9, "mouth": "firm", "likes": {"worm": 1.0, "bread": 0.9, "maggot": 0.6, "fish": 0.5}, "lively": 0.1, "rest": 2.0, "shy": 0.1, "run": [1.0, 0.1], "bite": [[1, 2], 0.8, [0.8, 1.6], -1, 3.0, 5.0]},
	"lamp": {"fat": [0.0200, 3.00], "fast": 6.0, "pull": 0.6, "mouth": "soft", "likes": {"maggot": 1.0, "shiny": 0.9, "bread": 0.6, "worm": 0.6}, "lively": 0.4, "rest": 1.0, "shy": 0.4, "run": [0.2, 0.5], "bite": [[2, 4], 0.15, [0.3, 0.7], 0, 0.4, 1.8]},
	"grayling": {"fat": [0.0085, 3.05], "fast": 11.0, "pull": 1.0, "mouth": "soft", "likes": {"fly": 1.0, "maggot": 1.0, "worm": 0.7}, "lively": 0.2, "rest": 0.5, "shy": 0.6, "run": [0.3, 0.8], "leaps": true, "bite": [[0, 1], 0.3, [0.2, 0.5], -1, 0.9, 0.9]},
	"herring": {"fat": [0.0060, 3.08], "fast": 12.0, "pull": 0.9, "mouth": "soft", "likes": {"shiny": 1.0, "maggot": 0.4}, "lively": 0.5, "rest": 0.3, "shy": 0.4, "run": [0.3, 0.8], "bite": [[0, 2], 0.3, [0.2, 0.4], 0, 0.9, 1.0]},
	"mackerel": {"fat": [0.0078, 3.05], "fast": 18.0, "pull": 1.35, "mouth": "soft", "likes": {"shiny": 1.0, "fish": 0.9, "worm": 0.4}, "lively": 0.9, "rest": 0.0, "shy": 0.1, "run": [0.5, 1.0], "bite": [[0, 0], 0.0, [0.2, 0.3], 0, 3.0, 1.0]},
	"cod": {"fat": [0.0085, 3.05], "fast": 7.0, "pull": 1.0, "mouth": "firm", "likes": {"worm": 1.0, "fish": 0.9, "shiny": 0.7}, "lively": 0.4, "rest": 1.0, "shy": 0.1, "run": [1.0, 0.3], "bite": [[1, 2], 1.0, [0.4, 0.9], -1, 3.0, 3.5]},
	"pollack": {"fat": [0.0080, 3.05], "fast": 9.0, "pull": 1.35, "lasts": 0.5, "mouth": "firm", "likes": {"fish": 1.0, "shiny": 0.9, "worm": 0.7}, "lively": 0.7, "rest": 0.3, "shy": 0.3, "run": [1.0, 0.2], "cover": true, "bite": [[0, 1], 0.8, [0.3, 0.6], -1, 4.0, 1.6]},
	"flounder": {"fat": [0.0100, 3.05], "fast": 6.0, "pull": 0.9, "mouth": "firm", "likes": {"worm": 1.0, "maggot": 0.3, "shiny": 0.3}, "lively": 0.15, "rest": 2.0, "shy": 0.2, "run": [1.0, 0.3], "bite": [[2, 4], 0.5, [0.5, 1.2], -1, 1.2, 4.0]},
	"bass": {"fat": [0.0110, 3.00], "fast": 12.0, "pull": 1.15, "mouth": "firm", "likes": {"fish": 1.0, "worm": 0.9, "shiny": 0.8}, "lively": 0.6, "rest": 0.4, "shy": 0.5, "run": [0.4, 1.0], "bite": [[0, 2], 1.0, [0.3, 0.7], -1, 3.5, 1.8]},
	"garfish": {"fat": [0.0011, 3.05], "fast": 12.0, "pull": 1.0, "mouth": "hard", "likes": {"fish": 1.0, "shiny": 1.0, "worm": 0.5}, "lively": 0.8, "rest": 0.3, "shy": 0.3, "run": [0.0, 1.0], "leaps": true, "bite": [[1, 3], 0.4, [0.2, 0.6], 1, 1.2, 1.4]},
	"wrasse": {"fat": [0.0140, 3.04], "fast": 6.0, "pull": 1.4, "mouth": "firm", "likes": {"worm": 1.0, "fish": 0.3, "shiny": 0.3}, "lively": 0.15, "rest": 1.5, "shy": 0.3, "run": [1.0, 0.3], "cover": true, "bite": [[2, 5], 0.6, [0.25, 0.7], -1, 3.0, 1.5]},
	"mullet": {"fat": [0.0105, 3.02], "fast": 11.0, "pull": 1.35, "mouth": "soft", "likes": {"bread": 1.0, "maggot": 0.4, "worm": 0.2}, "lively": 0.05, "rest": 3.0, "shy": 1.0, "run": [0.2, 1.0], "bite": [[2, 5], 0.1, [0.4, 1.1], 0, 0.5, 0.9]},
	"letter": {"fat": [0.0050, 3.00], "fast": 8.0, "pull": 0.6, "mouth": "soft", "likes": {"shiny": 1.0, "bread": 0.8, "worm": 0.5, "fish": 0.5}, "lively": 0.5, "rest": 0.5, "shy": 0.3, "run": [0.1, 1.0], "bite": [[1, 2], 0.3, [0.3, 0.6], 0, 0.8, 2.0]}}

# ---------------------------------------------------------------- what comes home
## From how many cm on somebody may come home for dinner. S: sea bass 42 (the rule in Britain, 2026). All the others O: long enough to have had young once.
const KEEP := {"perch": 20, "roach": 20, "trout": 30, "char": 30, "pike": 55, "burbot": 35, "carp": 40, "tench": 30, "grayling": 32, "herring": 20, "mackerel": 25, "pollack": 40, "flounder": 27, "bass": 42, "garfish": 45, "mullet": 42}
## Who always goes back, and why. S: whitefish and cod are on the lists of those there are not enough of; a wrasse grows too slowly.
const BACK := {"white": "There are not many whitefish left, so they always go home.", "cod": "There are not enough cod in the sea just now. So every one of them goes home.", "wrasse": "It took twenty years to get like this. It stays.", "stickle": "That wouldn't even be a mouthful. And it has eggs to mind."}
const A_DAY := {"pollack": 3}    # S: three a day, from 2026 on

# ---------------------------------------------------------------- worked out
static func weight(kind: String, cm: float) -> float: var f: Array = FISH[kind].fat; return float(f[0]) * pow(cm, float(f[1])) / 1000.0      # kg
const PULL := 1.5                # O: nobody has measured a fish on a hook. The cod pulled at a net. Set by feel, so that one of half a kilo takes a little line
## How hard it pulls at its hardest, in N. S: a cod of 0.18 kg pulled twice its weight, one of 0.61 kg once; a large bass seems to pull about 0.7 times.
static func force(kind: String, kg: float) -> float:
	var x := log(maxf(kg, 0.01)); var k := 2.0; if kg > 0.18: k = lerpf(2.0, 1.0, clampf((x - log(0.18)) / (log(0.61) - log(0.18)), 0.0, 1.0))
	if kg > 0.61: k = lerpf(1.0, 0.7, clampf((x - log(0.61)) / (log(3.4) - log(0.61)), 0.0, 1.0))
	return maxf(0.06, kg * 9.8 * k * PULL * float(FISH[kind].pull))
## How fast it goes flat out. S: pike of 35 cm usually 4 m/s and 7 at best, mackerel 18 lengths a second. Longer ones are faster, but not in step with their length.
static func speed(kind: String, cm: float) -> float: return float(FISH[kind].fast) * minf(cm, 30.0 + (cm - 30.0) * 0.35) / 100.0
## Seconds of a fair fight until it has had enough. W: fitted to what was watched: trout of 0.7 kg 40 to 53 s, sea trout of 3.5 kg 164 s, carp of 14 kg a quarter of an hour.
static func fight(kg: float) -> float: return 10.0 + 42.0 * pow(maxf(kg, 0.0), 1.1)
## Seconds it can go flat out before it has to breathe. O, but S says always less than a minute.
static func sprint(kg: float) -> float: return 2.0 + 3.0 * sqrt(maxf(kg, 0.0))
## How fast a lure leaves the rod. O: a rod throws best in the middle of what it is made for (S); too light does not bend it, too heavy tires it.
static func leaves(rod: Dictionary, g: float) -> float: var q: Array = rod.throws; var mid := (float(q[0]) + float(q[1])) * 0.5; return 30.0 * (1.0 - 0.35 * clampf(absf(g - mid) / (float(q[1]) - mid), 0.0, 1.6))
## u: how far the rod has come over, 0 to 1. How steeply it flies when you let go there (radians above level), and how much of the speed it has by then. O
static func lets_go(u: float) -> float: return deg_to_rad(lerpf(84.0, -8.0, u))
static func swung(u: float) -> float: return 0.72 + 0.28 * sin(PI * clampf(u * 0.9 + 0.05, 0.0, 1.0))
## What the air takes from it: this times the speed squared, a second. W: laid so that 5 g fly 30 to 40 m and 14 g 55 to 65 (S).
static func air(g: float) -> float: return 0.0045 * pow(14.0 / g, 0.85)
## How fast a thing of so many grams sinks. O: a small jig of 2 g about 0.45 m/s, one of 7 g about 0.8.
static func sink(g: float) -> float: return 0.33 * pow(g, 0.46)
static func gram(kg: float) -> String: return "%d g" % roundi(kg * 1000.0) if kg < 0.995 else "%.1f kg" % kg
