extends RefCounted
## How a file of checks looks. `T` is the harness in tools/probe.gd with all its helpers.
## groups: sample
var T: Node

func t_sample() -> void:
	T.fresh(); T.at(0.0, 14.0, 0.0); await T.sim(0.2)
	T.ok(G.main.state == "play" and G.player.position.distance_to(G.world.at(0.0, 14.0)) < 1.0, "a check in a file of its own runs like all the others")
