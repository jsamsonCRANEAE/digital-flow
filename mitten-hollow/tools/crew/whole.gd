extends RefCounted
## Between the areas: things that only go wrong when two of them meet.
## groups: whole_gone
var T: Node

func t_whole_gone() -> void: # somebody switches off while a snowball flies past them
	T.fresh(); T._hands(); G.main.using_pad = false; G.party.join(3); await T.sim(0.4); T.ok(G.players.size() == 2, "two of you"); var p: Player = G.players[1]
	G.balls.clear(); var at := p.position + Vector3(0.5, 1.4, -3.0); var b: Balls.Ball = G.balls.spawn(G.players[0], at, Vector3(0, 1.0, 9.0)); b.near[p] = true; b.struck = null; var c: Balls.Ball = G.balls.spawn(p, at + Vector3(4, 0, 0), Vector3(0, 1.0, 6.0))
	G.party.leave(p); await T.frames(3); T.ok(not is_instance_valid(p) and G.players.size() == 1, "one has gone home"); T.ok(b.near.is_empty() and c.who == null, "and the snowballs know it"); await T.sim(4.0); T.ok(G.balls.live.is_empty(), "both land like any other"); T._hands_off()
