class_name Heat
extends RefCounted
## How things get hot, and what that does to them. Only sums, with the numbers of a real kitchen (docs/cooking.md says where they come from):
## a slice of food is seven thin layers, heat goes from one to the next, and the outside can only brown once it has dried.
## Time goes faster than at home, or a potato would take as long as a film: see QUICK.

const QUICK := {"pan": 12.0, "grate": 16.0, "stick": 16.0, "pot": 26.0, "oven": 45.0, "ash": 45.0, "plank": 30.0, "smoke": 120.0}      # how many seconds pass in the pan while one passes here
const FLAKES := 63.0             # degrees in the middle: fish is done, and comes apart by itself
const SMOKED := 71.0             # hot smoked fish gets warmer than that, and stays so for a while
const GOLD := 0.5; const DARK := 1.0; const COAL := 1.5      # how brown
const ALPHA := 1.4e-7; const K := 0.5; const DENSE := 3.6e6      # how fast heat travels through something that is mostly water
const WATER := 7.0e5             # what it takes to dry one square metre of the outside
const N := 7

## How quickly something turns brown at that heat. It hardly begins below 120 degrees, is at its best at about 150, and doubles every eleven degrees.
static func browns(t: float) -> float: return 0.0 if t < 105.0 else 0.0015 * exp((t - 140.0) / 16.0)
## The glow of the embers, so many metres away from them, in watts on a square metre. At about 25 cm nobody can hold a hand there for more than three seconds.
static func glow(m: float) -> float: return 31000.0 / (1.0 + pow(maxf(m, 0.02) / 0.21, 2.0))
## A pan over the embers: how hot it gets there. Close by it is too much for butter, and far up it only keeps warm.
static func pan_at(m: float) -> float: return 20.0 + 330.0 / (1.0 + pow(maxf(m, 0.02) / 0.24, 1.7))
static func word(b: float) -> String: return "pale" if b < 0.22 else ("golden" if b < 0.75 else ("brown" if b < 1.15 else ("very dark" if b < 1.6 else "black")))

## Something that is being cooked, seen from the side: layer 0 is underneath, the last one on top.
class Bit:
	var t := PackedFloat32Array(); var cm := 2.0; var dry := [0.0, 0.0]; var brown := [0.0, 0.0]; var most := 0.0; var crust := [10.0, 10.0]; var held := 0.0; var fry := 0.0
	func _init(thick := 2.0, cold := 8.0) -> void: cm = thick; t.resize(N); t.fill(cold); most = cold
	func core() -> float: return t[N / 2]
	func done() -> bool: return most >= FLAKES
	## 0 is raw, 1 is done: how much of it has changed colour. The outside goes first.
	func far() -> float: return clampf((most - 30.0) / (FLAKES - 30.0), 0.0, 1.0)
	## What touches it below and above: [how hot, how well it passes that on], and the glow that falls on each side.
	func cook(dt: float, low: Array, up: Array, shine := [0.0, 0.0]) -> void:
		var dx := cm * 0.01 / (N - 1); var was := t.duplicate(); fry = 0.0
		for e in 2:
			var i := 0 if e == 0 else N - 1; var j := 1 if e == 0 else N - 2; var q: Array = low if e == 0 else up; var into: float = q[1] * (q[0] - was[i]) + shine[e]
			t[i] += dt * (into - K * (was[i] - was[j]) / dx) / (DENSE * dx * 0.5)
			if t[i] > 100.0 and dry[e] < 1.0: # as long as there is water, all the heat goes into steam
				fry = maxf(fry, clampf(into / 15000.0, 0.0, 1.0)); dry[e] = minf(1.0, dry[e] + maxf(0.0, into) * dt / WATER)
			t[i] = minf(t[i], 102.0 + 30.0 * dry[e]); var c: float = t[i] + dry[e] * clampf(into, 0.0, 26000.0) * 0.0030; crust[e] = c
			if dry[e] > 0.25: brown[e] = minf(1.9, brown[e] + Heat.browns(c) * dt)
		for i in range(1, N - 1): t[i] += dt * ALPHA * (was[i - 1] - 2.0 * was[i] + was[i + 1]) / (dx * dx)
		most = maxf(most, core()); if core() >= FLAKES: held += dt
	func turn() -> void: t.reverse(); dry.reverse(); brown.reverse(); crust.reverse()
	func dump() -> Array: return [cm, core(), most, dry[0], dry[1], brown[0], brown[1]]

## A pan, a pot or an oven: how hot it is, and what swims in it.
class Pan:
	var t := 20.0; var slow := 55.0; var fat := 0.0; var wet := 0.0; var brown := 0.0      # butter: how much, how much water is still in it, how brown
	func warm(dt: float, to: float, load := 0.0) -> void:
		t += (to - load * 14.0 - t) * (1.0 - exp(-dt / slow))
		if fat > 0.0: if t > 100.0: wet = maxf(0.0, wet - dt * (t - 95.0) / 2600.0)
		if fat > 0.0 and wet < 0.35: brown = minf(1.9, brown + Heat.browns(t) * 1.1 * dt)
	func butter() -> void: brown = brown * fat / (fat + 1.0); wet = (wet * fat + 1.0) / (fat + 1.0); fat += 1.0; t -= 12.0
	func foams() -> float: return clampf((t - 98.0) / 20.0, 0.0, 1.0) * clampf(wet * 3.0, 0.0, 1.0) if fat > 0.0 else 0.0

## Water with things in it: it has to boil first, and then everything gets soft in its own time.
class Broth:
	var t := 12.0; var litres := 1.5; var soft := 0.0; var still := 0.0; var caught := 0.0      # how soft by now, how long nobody has stirred, and what has caught on the bottom
	func cook(dt: float, heat: float, thick := 0.5) -> void:
		t = minf(100.0, t + dt * heat * 1900.0 / (litres * 4186.0) * clampf((112.0 - t) / 30.0, 0.0, 1.0)) if heat > 0.0 else t + (15.0 - t) * dt / 2400.0
		soft = minf(1.4, soft + dt * exp((t - 99.0) / 9.0) / 620.0); still += dt
		if still > 260.0 and t > 88.0: caught = minf(1.0, caught + dt * thick / 700.0)
	func stir() -> void: still = 0.0
	func boils() -> float: return clampf((t - 88.0) / 11.0, 0.0, 1.0)
