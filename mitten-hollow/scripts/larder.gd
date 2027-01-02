class_name Larder
extends RefCounted
## What there is to eat. It belongs to everybody on the sofa. Fish lies on ice in the box you carry, everything else on the shelf at home, and nothing
## in here ever goes off: whoever comes back after a month finds it as it was.

const BOX := 8                   # fish fit into the box. Enough for everybody at the fire, and a reason to leave the rest in the water
var food := {}                   # what it is -> how many portions: potatoes, butter, thyme (foods.gd)
var fish: Array = []             # {"kind": id, "grams": n, "cm": n, "by": name, "day": n, "where": spot, "cut": false}
var made := {}                   # recipe -> how often you have cooked it
signal changed

# ---------------------------------------------------------------- the shelf
func have(id: String) -> int: return int(food.get(id, 0))
func put(id: String, n := 1) -> void: food[id] = have(id) + maxi(0, n); changed.emit()
func take(id: String, n := 1) -> bool:
	if have(id) < n: return false
	food[id] = have(id) - n; if food[id] <= 0: food.erase(id)
	changed.emit(); return true

# ---------------------------------------------------------------- the box
func room() -> int: return maxi(0, BOX - fish.size())
## Put a fish on ice. No room, no fish: then it swims off again.
func pack(kind: String, grams: float, cm: float, by := "", where := "") -> bool:
	if room() < 1: return false
	fish.append({"kind": kind, "grams": roundi(grams), "cm": roundi(cm), "by": by, "day": G.days.n if G.days else 1, "where": where, "cut": false}); changed.emit(); return true
func of(kind: String) -> Array: return fish.filter(func(f: Dictionary) -> bool: return f.kind == kind)
func take_fish(f: Dictionary) -> bool:
	var i := fish.find(f); if i < 0: return false
	fish.remove_at(i); changed.emit(); return true
func cooked(recipe: String) -> void: made[recipe] = int(made.get(recipe, 0)) + 1; changed.emit()

func dump() -> Dictionary: return {"food": food.duplicate(), "fish": fish.duplicate(true), "made": made.duplicate()}
func restore(d: Dictionary) -> void:
	food = (d.get("food", {}) as Dictionary).duplicate(); made = (d.get("made", {}) as Dictionary).duplicate(); fish = []
	for f: Variant in d.get("fish", []): if f is Dictionary and f.has("kind") and fish.size() < BOX: fish.append({"kind": str(f.kind), "grams": int(f.get("grams", 0)), "cm": int(f.get("cm", 0)), "by": str(f.get("by", "")), "day": int(f.get("day", 1)), "where": str(f.get("where", "")), "cut": bool(f.get("cut", false))})
	changed.emit()
