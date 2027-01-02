class_name Feast
extends Node3D
## Eating. At the table at home, round the fire, and, when somebody rings for it, everybody together at the long table.

var tables := {}                 # where -> {"plates": [nodes], "dish": {...}, "t": how long}
func on() -> bool: return tables.has("fire")
func table(at: String, plates: Array, d: Dictionary) -> void:
	clear(at); tables[at] = {"plates": plates, "dish": d, "t": 0.0}
func clear(at: String) -> void:
	if not tables.has(at): return
	for n: Variant in tables[at].plates: if is_instance_valid(n): (n as Node).queue_free()
	tables.erase(at)
