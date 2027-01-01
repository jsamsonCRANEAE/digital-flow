class_name Tricks
extends RefCounted
## What somebody does between the snow and the sky, what it is called, and how one thing leads to the next. A line lives as long as something follows:
## a jump, a butter, another jump. Then it is counted: everything you did, times how many things it was. The same thing again is worth less.
## Nothing is taken away for falling over, except the line you were on.

const SPIN := [0, 100, 250, 450, 700, 1000, 1400, 1900, 2500]      # for every half turn
const FLIP := 300; const KEEP := 1.7                                # how long a line waits for the next thing
## Which button holds what: right trigger, left trigger, X, Y, and two at once.
const GRABS := {
	"board": {"a": "Indy", "b": "Melon", "c": "Nose Grab", "d": "Tail Grab", "ab": "Rocket", "ac": "Method", "ad": "Roast Beef", "bc": "Mute", "bd": "Stalefish", "cd": "Shifty"},
	"skis": {"a": "Mute", "b": "Safety", "c": "Spread Eagle", "d": "Daffy", "ab": "Truck Driver", "ac": "Japan", "ad": "Tail Grab", "bc": "Cossack", "bd": "Blunt", "cd": "Iron Cross"},
	"sled": {"a": "No Hands", "b": "No Hands", "c": "No Feet", "d": "Superhero", "ab": "No Hands", "ac": "Nothing At All", "ad": "Superhero", "bc": "Nothing At All", "bd": "Superhero", "cd": "Superhero"}}
var line: Array = []; var sum := 0; var left := 0.0; var live := false      # live: in the air or on a butter right now, so the clock stands still
var did := {}; var best := 0; var best_name := ""; var total := 0; var single := 0; var single_name := ""; var show_ := Callable()

static func holds(kind: String, a: bool, b: bool, c: bool, d: bool) -> String:
	var k := ("a" if a else "") + ("b" if b else "") + ("c" if c else "") + ("d" if d else ""); if k == "": return ""
	return GRABS[kind].get(k.left(2), "")
## q: half (half turns), way (1 left, -1 right), flips (+ back, - front), grabs (names in order), secs, switch, out (off a butter), kind
static func jump_name(q: Dictionary) -> String:
	var o := PackedStringArray(); var n: int = absi(int(q.half)); var f: int = int(q.flips); var deg := str(n * 180)
	if q.get("switch", false) and (n > 0 or f != 0): o.append("Switch")
	if f != 0 and n > 1: o.append(("Double " if absi(f) > 1 else "") + ("Cork " if f > 0 else "Rodeo ") + str((n + 2 * absi(f) - 1) * 180))
	elif f != 0: o.append({1: "", 2: "Double ", 3: "Triple "}.get(absi(f), "Triple ") + ("Backflip" if f > 0 else "Frontflip") + (" Half Turn" if n == 1 else ""))
	elif n > 0: o.append((("Frontside " if int(q.way) * (-1 if q.get("switch", false) else 1) > 0 else "Backside ") if q.kind == "board" else "") + deg)
	var g: Array = q.grabs; if not g.is_empty(): o.append(" to ".join(PackedStringArray(g.slice(0, 3))))
	if o.is_empty() and float(q.secs) > 0.9: o.append("Big Air")
	return " ".join(o)
static func jump_worth(q: Dictionary) -> int:
	var w: float = SPIN[mini(absi(int(q.half)), 8)] + FLIP * absi(int(q.flips)) * (1.0 + 0.5 * (absi(int(q.flips)) - 1)); if int(q.half) > 1 and int(q.flips) != 0: w *= 1.25
	w += 90.0 * (q.grabs as Array).size() + 130.0 * float(q.get("held", 0.0)) + (60.0 * float(q.secs) if float(q.secs) > 0.5 else 0.0); return roundi(w * (1.2 if q.get("switch", false) else 1.0) / 10.0) * 10
static func butter_name(q: Dictionary) -> String: var n := absi(int(q.half)); return ("Switch " if q.get("switch", false) else "") + ("Nose" if q.nose else "Tail") + " Butter" + (" %d" % (n * 180) if n > 0 else "")
static func butter_worth(q: Dictionary) -> int: return roundi((40.0 + 70.0 * minf(float(q.secs), 3.0) + 90.0 * absi(int(q.half)) + 40.0 * maxi(0, absi(int(q.half)) - 1)) / 10.0) * 10

func add(name_: String, worth: int) -> void:
	if name_ == "" or worth < 30: return
	var n: int = did.get(name_, 0); did[name_] = n + 1; var w := roundi(worth * pow(0.6, n) / 10.0) * 10; line.append(name_); sum += w; left = KEEP
	if w > single: single = w; single_name = name_
	if show_.is_valid(): show_.call(text(), false)
func points() -> int: return sum * line.size()
func text() -> String:
	var l := line.slice(-3); var t := " + ".join(PackedStringArray(l)); if line.size() > 3: t = "... + " + t
	return "%s   %s" % [t, ("%d x %d" % [sum, line.size()]) if line.size() > 1 else str(sum)]
func tick(dt: float) -> void:
	if line.is_empty() or live: return
	left -= dt; if left <= 0.0: bank()
func bank() -> void:
	if line.is_empty(): return
	var p := points(); total += p; if p > best: best = p; best_name = " + ".join(PackedStringArray(line.slice(-4)))
	if show_.is_valid(): show_.call("%s   = %d" % [" + ".join(PackedStringArray(line.slice(-3))), p] if line.size() > 1 else "%s   %d" % [line[0], p], true)
	line.clear(); sum = 0
func lost() -> void: line.clear(); sum = 0; left = 0.0
