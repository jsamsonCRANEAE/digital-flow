class_name Photo
extends Label
## Everything is hidden for a photo. One small line in the corner says how to get it back: when it begins, and whenever somebody seems to be looking for it.

const LOOKING := ["throw", "pack", "interact", "jump", "crouch", "roll", "wall", "angel", "list"]
var t := 0.0; var who: Player; var _was := false
func _process(dt: float) -> void:
	var on: bool = G.main.photo and G.main.state == "play"
	if on and not _was: t = 5.0
	if on and G.players.any(func(p: Player) -> bool: return LOOKING.any(func(a: String) -> bool: return p.hit(a))): t = maxf(t, 3.0)
	_was = on; t -= dt; if not on: visible = false; return
	if not is_instance_valid(who) or not who in G.players: who = G.players[0]
	modulate.a = move_toward(modulate.a, 1.0 if t > 0.0 else 0.0, dt * 3.0) if visible else 1.0; visible = t > 0.0 or modulate.a > 0.0 and visible; text = "%s  brings everything back" % Keys.of("photo", who)
