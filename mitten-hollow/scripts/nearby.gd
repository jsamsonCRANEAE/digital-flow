class_name Nearby
extends RefCounted
## Help where you stand. What the list asks for and no prompt has named yet is offered in the place where it can be done, to somebody who stands still.

## Is this on today's page, and not done yet?
static func wanted(what: String) -> bool:
	if G.days.n == 1: return Main.TASKS.any(func(t: Array) -> bool: return t[0] == what) and not G.main.is_done(what)
	return G.days.today.any(func(q: String) -> bool: return Days.item(q)[1] == what and not G.days.done(q))

## Open snow under your boots, nothing in your hands, and no hurry: the second half of a prompt, or a prompt of its own. On a shared screen, where the
## views are small and people stand about talking, only after a good while.
static func still(p: Player) -> Array:
	if p.idle < (1.2 if not G.party.together() else 6.0) or p.vel.length() > 0.3 or not p.grounded or G.main._guide == 1 or p.charge >= 0.0 or G.friends.talker == p or not Lesson.at(p) == "" or G.flat(G.cat.position - p.position).length() < 2.5: return []      # and never next to the cat
	if G.world.on_pond(p.position.x, p.position.z) or Lane.inside(p.position) or not G.world.touch(p.position + Vector3.UP * 0.3, 0.9).is_empty(): return []
	if wanted("angel") or wanted("stars") and G.world.night > 0.9: return ["angel", SeasonSays.lie_down(p), Callable()]
	if wanted("wall") or not Lesson.knows(p, "wall"): return ["wall", "Build a snow wall", Callable()] if p.ammo >= 3 else (["pack", "Pack three for a snow wall", Callable()] if wanted("wall") else [])
	return []
## While they count to three, and until you have done it once.
static func fight(p: Player) -> Array: return ["crouch", "Duck behind a wall", Callable()] if G.fight.state == "count" and not Lesson.knows(p, "duck") else []
## Sitting by the fire for the cocoa on the list, but without one.
static func sitting(p: Player) -> void:
	if p.mug <= 0.0 and p.cozy > 2.0 and p.cozy - p.get_process_delta_time() <= 2.0 and wanted("cocoa") and G.main._guide != 1: G.ui.toast("No mug yet? They are at the hut with the striped roof.", 4.0)
static func mug() -> String: return "A warm mug! Now sit down by the fire with it." if wanted("cocoa") else "Warm mittens! You pack and wind up faster for a while"
