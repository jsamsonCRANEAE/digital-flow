extends RefCounted
## The title: the knitted name on its washing line, the evening behind it, and the clock it must not touch.
## groups: title_sign,title_light
var T: Node

func _find() -> Knit:
	for c in G.ui.menu.get_children(): if c is Knit and not c.is_queued_for_deletion(): return c
	return null
func t_title_sign() -> void:
	T.fresh(); Knit.known = false; G.cfg.calm = false
	for day in [1, 9]:
		G.days.n = day; G.main.to_title(); await T.frames(3); var k: Knit = _find(); T.ok(k != null and k.banner.is_visible_in_tree(), "day %d: the name hangs on its line" % day); if k == null: return
		var out := []; var seen := []; var all := Rect2(Vector2.ZERO, G.ui.menu.size)
		for b: Button in G.ui.menu.find_children("*", "Button", true, false): seen.append(b.text); if not all.encloses(b.get_global_rect()) or b.get_global_rect().intersects(Rect2(k.banner.global_position, Vector2(k.banner.size.x, 300.0))): out.append(b.text)
		T.ok(out.is_empty() and seen.size() == 7, "all seven buttons are on the screen and clear of the name %s" % [out]); T.ok(("Diary" in seen) == (day > 1) and ("Controls" in seen) == (day == 1), "a diary once there is something in it, the controls before that")
		if day == 1: T.ok(k._cast < Knit.WIDE * 56, "it is being knitted"); await T.sim(2.0); T.ok(k._cast > 1e5, "and two seconds later it is done")
		else: T.ok(k._cast > 1e5, "the next time it simply hangs there")
	var im := Knit.name_chart(); var wool := 0; for y in im.get_height(): for x in im.get_width(): wool += int(im.get_pixel(x, y).is_equal_approx(Knit.CREAM))
	T.ok(im.get_size() == Vector2i(68, 56) and wool > 1000 and wool < 2600, "the chart has %d cream stitches of %d" % [wool, 68 * 56]); var a := Knit.mitten_chart(true); var b2 := Knit.mitten_chart(false); var same := 0
	for y in a.get_height(): for x in a.get_width(): same += int(a.get_pixel(x, y) == b2.get_pixel(a.get_width() - 1 - x, y))
	T.ok(same == a.get_width() * a.get_height(), "a left one and a right one")
	G.ui.show_settings(G.ui.show_title); await T.frames(3); T.ok(_find() == null, "other pages take it down"); G.ui.show_title(); await T.frames(3); T.ok(_find() != null, "and it comes back"); T.play()
func t_title_light() -> void:
	T.fresh(); G.cfg.time = 0; G.world.set_time(0.12); await T.sim(0.2); var was := G.world.tod; var night := G.world.night; var m := G.main
	m.to_title(); await T.sim(0.5); T.ok(G.world.night > night + 0.2, "dusk on the title (night %.2f, outside it is %.2f)" % [G.world.night, night]); T.ok(absf(G.world.tod - was) < 0.002 and absf(float(G.days.dump().tod) - was) < 0.002, "but the clock, and what would be saved, stay where they were")
	m.wardrobe(true); await T.sim(2.5); T.ok(G.world.night < 0.1, "daylight in front of the wardrobe (night %.2f)" % G.world.night); m.wardrobe(false); await T.sim(2.5); T.ok(G.world.night > night + 0.2, "and dusk again")
	G.ui.show_words(G.ui.show_settings.bind(G.ui.show_title), 3); await T.sim(0.3); T.ok(G.world.stage < 0.0, "the twelve words are shown in their own light"); G.ui.show_title(); await T.sim(0.3); T.ok(G.world.stage > 0.0 and absf(G.world.tod - was) < 0.002, "then it is evening again")
	T.play(); await T.sim(0.2); T.ok(G.world.stage < 0.0 and absf(G.world.tod - was) < 0.002 and absf(G.world.night - night) < 0.02, "and outside it is as late as it was")
	m.to_title(); await T.sim(0.3); G.ui.show_fight(G.ui.show_title); await T.frames(2); m.start_play(); G.fight.begin(); await T.sim(0.2); T.ok(G.world.stage < 0.0, "whichever way you leave"); G.fight.leave(); await T.sim(3.2)      # until the ink has faded again
func s_title_ward() -> void: G.ui.show_wardrobe(); await T.wait(2.5)
func s_title_out() -> void: G.ui.show_title(); await T.wait(1.0); T.play(); await T.wait(0.8)
func s_title_day9() -> void: G.days.n = 9; G.main.using_pad = true; G.ui.show_title(); G.ui.pad_l.text = "Controller ready: Xbox Wireless Controller"; await T.wait(1.6)
func s_title_half() -> void: Knit.known = false; G.ui.show_title(); await T.wait(0.9); Engine.time_scale = 0.001
func s_ftitle() -> void: # a little film: it knits itself, then swings in the evening air
	Knit.known = false; G.ui.show_title(); T._cap(false)
	for i in 44: await T.frames(1); await T.snap("film%02d" % i)
