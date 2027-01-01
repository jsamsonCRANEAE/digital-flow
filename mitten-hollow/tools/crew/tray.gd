extends RefCounted
## What pops up stays at the bottom edge, whatever it is and however many of you there are; and four who come in together do not stand in each other's light.
## groups: tray_low,tray_heads tray_start
var T: Node
func t_tray_low() -> void:
	T.get_tree().root.size = Vector2i(1280, 720); await T.frames(4)
	for n: int in [1, 2, 3, 4]:
		T.fresh(); T._hands(); G.cfg.rivals = false; await T.crew(n); T.play(); var p := G.players[n - 1]; T.spread(0, 30); var j: Npc = G.main.npcs[1]; j.mode = "free"; j.act = "idle"; j.act_t = 99.0; j.position = p.position + Vector3(1.5, 0, 0); G.dog.position = p.position + Vector3(-0.6, 0, 0); await T.sim(0.5); var host: Node = G.split.panes[n - 1] if n > 1 else G.ui; var area: Rect2 = (host as Control).get_global_rect() if n > 1 else G.ui.root.get_global_rect(); var worst := 1.0; var seen := {}
		for q: Callable in [func() -> void: G.ui.toast("Warm mittens! You pack and wind up faster for a while. And this is a long one, to be sure.", 2.0, true), func() -> void: G.ui.banner("This round goes to the Snowcaps", "0 - 1\nTry this: right click just before a snowball lands, and you catch it", 3.0), func() -> void: j.say("Do I tell Pip that Otis made the snowman, or do I keep it to myself?", 3.0)]:
			G.ui.hush(); G.turn(p, q); for i in 40:
				await T.frames(1); var parts := {"button": host.ask[0] if n > 1 else G.ui.prompt, "message": host.toast_p, "news": host.ban}; for c: Control in host.tray.said: if is_instance_valid(c): parts["friend"] = c
				for k: String in parts: var c: Control = parts[k]; if Tray.up(c): seen[k] = true; var r := c.get_global_rect(); worst = minf(worst, (r.position.y - area.position.y) / area.size.y); if not area.grow(1).encloses(r): worst = -1.0; print("    ", k, " sticks out ", r, " of ", area)
		T.ok(seen.size() == 4 and worst > (0.68 if area.size.y > 420.0 else 0.58), "%d of you: button, message, news and friends all lie in the lowest part (from %d%% down) %s" % [n, roundi(worst * 100), seen.keys()])
	T.tidy(); T._hands_off()
func t_tray_heads() -> void: # whoever likes the old way can have it
	T.fresh(); T._hands(); T.play(); G.cfg.words_at = 1; var p := G.player; var j: Npc = G.main.npcs[1]; j.mode = "free"; j.act = "idle"; j.act_t = 99.0; j.position = p.position + G.fwd(p.cam_yaw) * 3.0; await T.sim(0.3); j.say("Over my head, please.", 4.0); await T.sim(0.5); T.ok(not (G.ui.bubbles[j].p.get_parent() is Tray) and G.ui.bubbles[j].p.visible, "over their heads, if you choose that"); G.cfg.words_at = 0; G.ui.bubbles[j].t = 0.0; T.tidy(); T._hands_off()
func t_tray_start() -> void:
	T.fresh(); T._hands(); G.cfg.rivals = false; await T.crew(1); T.play(); G.player.position = G.world.at(0, 30); while G.players.size() < 4: G.party.join([3, 5, 7][G.players.size() - 1])
	await T.sim(0.6); var bad := []; for p in G.players:
		var c := p.cam.global_position; var d := p.position + Vector3.UP * 0.7 - c; for q in G.players: if q != p: var e := q.position + Vector3.UP * 0.7 - c; if e.length() < d.length() and rad_to_deg(d.angle_to(e)) < 14.0: bad.append("%s stands in front of %s" % [q.kname, p.kname])
	T.ok(G.players.size() == 4 and bad.is_empty(), "everybody sees their own child first %s" % [bad]); T.tidy(); T._hands_off()
