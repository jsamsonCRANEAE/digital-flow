class_name HotCorner
extends Craft
## The warm corner of The Full Basket.
var shop: Grocery
func _init(s: Grocery) -> void: shop = s
func begin() -> void: pass
func step(_dt: float) -> void: pass
func draw(_dt: float) -> void: pass
func offer(_p: Player) -> Array: return []
func pocket(_p: Player, _id: String) -> void: pass
