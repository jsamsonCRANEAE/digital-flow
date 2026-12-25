extends RefCounted
## Between the areas: things that only go wrong when two of them meet.
## groups: whole_gone,whole_words,whole_twice
var T: Node

func t_whole_gone() -> void: # somebody switches off while a snowball flies past them
	T.fresh(); T._hands(); G.main.using_pad = false; G.party.join(3); await T.sim(0.4); T.ok(G.players.size() == 2, "two of you"); var p: Player = G.players[1]
	G.balls.clear(); var at := p.position + Vector3(0.5, 1.4, -3.0); var b: Balls.Ball = G.balls.spawn(G.players[0], at, Vector3(0, 1.0, 9.0)); b.near[p] = true; b.struck = null; var c: Balls.Ball = G.balls.spawn(p, at + Vector3(4, 0, 0), Vector3(0, 1.0, 6.0))
	G.party.leave(p); await T.frames(3); T.ok(not is_instance_valid(p) and G.players.size() == 1, "one has gone home"); T.ok(b.near.is_empty() and c.who == null, "and the snowballs know it"); await T.sim(4.0); T.ok(G.balls.live.is_empty(), "both land like any other"); T._hands_off()

func t_whole_words() -> void: # a message does not lie across a friend who is telling you something, and nobody lies down on the cat
	T.fresh(); var f := G.friends; var p := G.player; var n: Npc = f.npc("Bram"); G.ui.hush(); G.dog.position = G.world.at(-20, 20); T.at(2.0, 20.0, 0.0); n.position = p.position + Vector3(0, 0, -1.4); await T.sim(0.3); G.ui.hush()
	G.ui.toast("Something that was up before", 6.0); await T.sim(0.3); var before: bool = G.ui.telling("Something that was up before"); f.talk(n); await T.sim(0.4); T.ok(f.who == n and f.talker == p, "Bram is talking")
	T.ok(before and not G.ui.telling("Something that was up before"), "what was up steps aside"); G.ui.toast("Something small", 3.0); await T.sim(0.5); T.ok(not G.ui.telling("Something small"), "and small things wait"); G.ui.toast("An answer", 2.0, true); await T.sim(0.2); T.ok(G.ui.telling("An answer"), "an answer to a button does not")
	f.stop(); var seen := {}; for i in 100: await T.sim(0.2); for t: String in ["Something that was up before", "Something small"]: if G.ui.telling(t): seen[t] = true
	T.ok(seen.size() == 2, "afterwards both can be read %s" % [seen.keys()]); G.ui.hush()
	for x: Npc in G.main.npcs: x.position = G.world.at(30, -40)
	T.at(8.0, 40.0, 0.0); G.cat.position = G.world.at(-30, 0); p.idle = 9.0; p.vel = Vector3.ZERO; await T.sim(0.1); p.idle = 9.0; var far_: Array = Nearby.still(p); G.cat.position = p.position + Vector3(1.0, 0, 0); T.ok(not far_.is_empty() and Nearby.still(p).is_empty(), "no snow angels next to the cat %s" % [far_.slice(0, 2)])

func t_whole_twice() -> void: # two flat batteries. One is back and presses a button, and only then does Windows say that it is there again
	T.fresh(); T._hands(); await T.crew(3); await T.sim(0.3); var g := G.party; var P := G.players; var a: Player = P[1]; var b: Player = P[2]; var da := a.dev; var db := b.dev
	for d: int in [da, db]: g.changed(d, false)
	T.ok(a.dev == Player.LOST and b.dev == Player.LOST, "both gone quiet"); g.give(a, da); g.awake(da); T.ok(a.dev == da and b.dev == Player.LOST, "one controller, one child (%d, %d)" % [a.dev, b.dev])
	g.awake(db); T.ok(b.dev == db and a.dev == da, "and the other gets the other"); T.tidy(); T.play(); T._hands_off()
