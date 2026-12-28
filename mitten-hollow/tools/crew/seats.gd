extends RefCounted
## Everybody gets in: on the title, from any page, with another window in front, and with a phone.
## groups: seats_ask,seats_second,seats_both seats_title,seats_menus seats_focus,seats_raw,seats_twin seats_phone seats_lost,seats_homes
var T: Node

func start() -> void: T.fresh(); T._hands(); G.cfg.rivals = false; await T.crew(1); G.main.using_pad = false; G.party._spoke = {}; G.party._left = {}; G.party.touch.since = {}
func title() -> void: await start(); G.main.to_title(); await T.frames(3)
func end() -> void:
	Desk.clear(); G.main._focused = true; G.main._stolen = false; if G.main.state == "pause": G.main.resume()
	if G.main.state == "title": G.main.start_play()
	T.tidy(); T.play(); await T.sim(0.3); T._hands_off()
func devs() -> Array: return G.players.map(func(p: Player) -> int: return p.dev)

func t_seats_title() -> void: # the whole family sits down in front of the title
	await title(); T.ok(G.ui._menu_name == "title" and not G.ui.menu.find_children("*", "", true, false).filter(func(n: Node) -> bool: return n is Seats).is_empty(), "the sofa is on the title"); await T.by(3, JOY_BUTTON_DPAD_DOWN); await T.sim(0.3); T.ok(G.players.size() == 1 and G.main.using_pad and G.pad.id == 3, "the first controller is yours, and works the menu")
	await T.by(5, JOY_BUTTON_A); await T.sim(0.3); T.ok(G.players.size() == 2 and devs() == [3, 5] and G.main.state == "title", "the second one sits down, and starts nothing (%s, %s)" % [devs(), G.main.state]); await T.by(7, JOY_BUTTON_X); await T.sim(0.3); T.dev = 9; T._ja(JOY_AXIS_TRIGGER_RIGHT, 1.0); await T.frames(4); T._ja(JOY_AXIS_TRIGGER_RIGHT, 0.0); await T.sim(0.3); T.ok(devs() == [3, 5, 7, 9], "so do the third and the fourth, with any button or a trigger %s" % [devs()])
	await T.by(7, JOY_BUTTON_B); await T.sim(0.3); T.ok(devs() == [3, 5, 9], "B: sat down by mistake %s" % [devs()]); await T.by(7, JOY_BUTTON_Y); await T.sim(0.3); T.ok(G.players.size() == 4, "and down again"); await T.by(3, JOY_BUTTON_DPAD_UP); G.ui.focus_first(); await T.frames(2); await T.by(5, JOY_BUTTON_A); await T.sim(0.5); T.ok(G.main.state == "play" and G.split.on and G.split.panes.size() == 4, "Go outside: four views (%s, %d)" % [G.main.state, G.split.panes.size()])
	await T.sim(1.0)
	var far := []; for i in 4: far.append(await _step(i))
	T.ok(far.min() > 0.8, "and everybody moves their own %s" % [far]); await end()
func _step(i: int) -> float: var z := G.players[i].position; T.dev = G.players[i].dev; await T.push(JOY_AXIS_LEFT_Y, -1.0, 0.6); return snappedf(G.flat(G.players[i].position - z).length(), 0.1)
func t_seats_menus() -> void: # while somebody reads the settings
	await start(); await T.by(3, JOY_BUTTON_A); await T.sim(0.2); var n := 5
	for q: Array in [["settings", func() -> void: G.ui.show_settings(G.ui.show_pause)], ["controls", func() -> void: G.ui.show_controls(G.ui.show_pause)], ["pause", G.ui.show_pause]]:
		G.main.for_all(q[1]); await T.frames(3); var had := G.players.size(); await T.by(n, JOY_BUTTON_A); await T.sim(0.3); T.ok(G.players.size() == had + 1, "somebody joins while a page is open: %s (%d)" % [q[0], G.players.size()]); n += 2; if G.main.state == "pause": G.main.resume()
		await T.sim(0.4)
	await end()

func t_seats_ask() -> void: # you play with the keyboard, and a controller speaks up
	await start(); T.key(KEY_W, true); await T.sim(0.8); T.key(KEY_W, false); await T.sim(1.0); await T.by(3, JOY_BUTTON_A); await T.sim(0.5); T.ok(G.players.size() == 1 and G.party._card.visible, "the game asks who that is"); await T.by(3, JOY_BUTTON_A); await T.sim(0.3); T.ok(devs() == [-1, 3] and not G.party._card.visible, "somebody else: a view of their own %s" % [devs()]); await end()
	await start(); T.key(KEY_W, true); await T.sim(0.8); T.key(KEY_W, false); await T.sim(1.0); await T.by(3, JOY_BUTTON_X); await T.sim(0.5); await T.by(3, JOY_BUTTON_B); await T.sim(0.3); T.ok(G.players.size() == 1 and G.main.using_pad and G.pad.id == 3 and not G.party._card.visible, "still you: the controller is yours"); var z := G.player.position; T.dev = 3; await T.push(JOY_AXIS_LEFT_Y, -1.0, 0.5); T.ok(G.flat(G.player.position - z).length() > 0.4, "and walks"); await T.by(5, JOY_BUTTON_A); await T.sim(0.3); T.ok(devs() == [3, 5], "the next one is a second person, no question %s" % [devs()]); await end()
	await start(); await T.sim(0.5); await T.by(3, JOY_BUTTON_A); await T.sim(0.3); T.ok(G.players.size() == 1 and G.main.using_pad and not G.party._card.visible if G.party._card else true, "nobody has walked with the keys: no question, it is yours"); await end()
func t_seats_both() -> void: # you play with the keyboard, and two others press at the same time
	await start(); T.key(KEY_W, true); await T.sim(0.8); T.key(KEY_W, false); await T.sim(1.0); await T.by(3, JOY_BUTTON_A); await T.sim(0.1); await T.by(5, JOY_BUTTON_X); await T.sim(0.4); T.ok(devs() == [-1, 3, 5] and not G.party._card.visible, "two at once: both are in, nobody is asked %s" % [devs()]); await end()
func t_seats_second() -> void: # you hold a controller, and somebody switches on another
	await start(); T.dev = 3; await T.push(JOY_AXIS_LEFT_Y, -1.0, 0.4); await T.by(3, JOY_BUTTON_A); await T.sim(0.5); Seek.fake = [3]; Seek.fake.append(5); Input.joy_connection_changed.emit(5, true); await T.sim(1.0); T.ok(G.pad.id == 3 or G.pad.id == 5 and not Pad.real(5), "yours stays yours (%d)" % G.pad.id); await T.by(5, JOY_BUTTON_A); await T.sim(0.3); T.ok(devs() == [3, 5], "one press, and there are two of you %s" % [devs()]); Seek.fake = null; await end()
	# the same in the pause menu, with a very short tap
	await start(); await T.by(3, JOY_BUTTON_A); await T.sim(0.2); await T.by(3, JOY_BUTTON_START); await T.frames(3); T.dev = 5; T._jb(JOY_BUTTON_A, true); await T.frames(1); T._jb(JOY_BUTTON_A, false); await T.sim(0.4); T.ok(devs() == [3, 5], "a short tap while the menu is open: everybody keeps their own %s" % [devs()]); await end()

func t_seats_focus() -> void: # a window pushes itself in front, or you go to another one yourself
	await start(); var m := G.main; await T.by(3, JOY_BUTTON_A); await T.sim(0.2); G.cfg.fullscreen = true; m._hand = Time.get_ticks_msec() - 5000; m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT); if m.state == "pause": m.resume()
	T.ok(m._stolen and m.front(), "nobody touched the keyboard: something pushed itself in front"); await T.by(5, JOY_BUTTON_A); await T.sim(0.3); T.ok(G.players.size() == 2, "joining works all the same"); m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN); T.ok(not m._stolen and m._focused, "and back")
	T.key(KEY_ALT, true); T.key(KEY_ALT, false); await T.frames(2); m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT); T.ok(not m.front(), "Alt and Tab: you went to another window yourself"); await T.by(7, JOY_BUTTON_A); await T.sim(0.3); T.ok(G.players.size() == 2 and is_instance_valid(Seek._note) and Seek._note.visible, "then the buttons are for that one, and the game says so"); m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN); await T.frames(3); T.ok(not Seek._note.visible, "until you are back"); G.cfg.fullscreen = false; await end()
func t_seats_raw() -> void:
	G.cfg.raw = true; G.cfg.raw_by = "4.1"; G.cfg.raw_had = 3; T.ok(not Seek.boot() and G.cfg.raw == false and G.cfg.raw_had == 0, "a new version looks in the usual way first"); G.cfg.raw = true; G.cfg.raw_by = Seek.version(); Seek.boot(); T.ok(G.cfg.raw, "what you chose in this version stays"); G.cfg.raw = false; G.cfg.raw_by = ""
func t_seats_twin() -> void: # one controller that Windows shows twice, on the page for playing together
	await title(); await T.by(3, JOY_BUTTON_DPAD_DOWN); G.ui.show_together(G.ui.show_title); await T.frames(3)
	for i in 3:
		for d: int in [5, 6]: T.dev = d; T._jb(JOY_BUTTON_A, true)
		await T.frames(6); for d: int in [5, 6]: T.dev = d; T._jb(JOY_BUTTON_A, false)
		await T.frames(20)
	T.ok(devs() == [3, 5] or devs() == [3, 6], "one controller, one child %s" % [devs()]); await T.by(8, JOY_BUTTON_X); await T.sim(0.3); T.ok(G.players.size() == 3 and G.ui._menu_name == "together", "any button sits down on that page %s" % [devs()]); await end()

class Phone: # what the page on the phone does
	var ws := WebSocketPeer.new(); var got: Array[String] = []
	func _init(id: String, key := "") -> void: ws.connect_to_url("ws://127.0.0.1:%d/" % (Phones.me.port + 1)); hello = "hello,%s,%s" % [key if key != "" else Phones.me.key, id]
	var hello := ""
	func poll() -> void:
		ws.poll(); if ws.get_ready_state() == WebSocketPeer.STATE_OPEN and hello != "": ws.send_text(hello); hello = ""
		while ws.get_available_packet_count() > 0: got.append(ws.get_packet().get_string_from_utf8())
	func say(s: String) -> void: ws.send_text(s)
func spin(P: Array, secs: float) -> void: # by the clock on the wall: a network does not know about simulated time
	var t := Time.get_ticks_msec(); while Time.get_ticks_msec() - t < secs * 1000.0: for p: Phone in P: p.poll(); await T.get_tree().process_frame
func t_seats_phone() -> void:
	await start(); T.ok(Phones.me.begin() and Phones.me.port >= Phones.PORT, "the game listens (port %d)" % Phones.me.port); var h := HTTPClient.new(); h.connect_to_host("127.0.0.1", Phones.me.port); while h.get_status() in [HTTPClient.STATUS_CONNECTING, HTTPClient.STATUS_RESOLVING]: h.poll(); await T.get_tree().process_frame
	h.request(HTTPClient.METHOD_GET, "/" + Phones.me.key, []); while h.get_status() == HTTPClient.STATUS_REQUESTING: h.poll(); await T.get_tree().process_frame
	var body := PackedByteArray(); var t := Time.get_ticks_msec(); while Time.get_ticks_msec() - t < 700: h.poll(); if h.get_status() == HTTPClient.STATUS_BODY: body.append_array(h.read_response_body_chunk()); await T.get_tree().process_frame
	var page := body.get_string_from_utf8(); T.ok(h.get_response_code() == 200 and page.begins_with("<!DOCTYPE html>") and page.ends_with("</html>") and ":%d/" % (Phones.me.port + 1) in page and not "@" + "KEY@" in page, "the page comes whole (%d bytes)" % body.size())
	await T.by(3, JOY_BUTTON_A); await T.sim(0.2); var a := Phone.new("anna"); var x := Phone.new("mallory", "zzzz"); await spin([a, x], 0.6); T.ok(Phones.me.live.size() == 1 and Phones.has(40), "the one with the right letters is let in, the other is not"); a.say("b,0,1"); await spin([a], 0.25); a.say("b,0,0"); await spin([a], 0.25); T.ok(G.players.size() == 2 and G.players[1].dev == 40 and G.players[1].title == "Phone", "Join: a view of their own %s" % [devs()]); T.ok(a.got.any(func(s: String) -> bool: return s.begins_with("you,%s," % G.players[1].kname)), "the phone knows who it is (%s)" % [a.got])
	var z := G.players[1].position; a.say("a,1,-100"); await spin([a], 0.1); await T.sim(0.8); T.ok(G.flat(G.players[1].position - z).length() > 0.8, "the stick walks (%.1f m)" % G.flat(G.players[1].position - z).length()); a.say("a,1,0;b,99,1;b,x,1;zzz;a,0,9999999;;b,5,1"); a.say("x".repeat(3000)); await spin([a], 0.2); a.say("a,0,0"); await spin([a], 0.2); T.ok(G.players.size() == 2 and Input.get_joy_axis(40, JOY_AXIS_LEFT_X) == 0.0, "nonsense does nothing")
	Phones.buzz(40, 0.1); await spin([a], 0.2); T.ok("buzz,100" in a.got, "it can tremble"); a.ws.close(); await spin([a], 0.4); T.ok(G.players.size() == 2 and G.players[1].dev == Player.LOST, "the phone is put away: its child waits a moment"); var b := Phone.new("anna"); await spin([b], 0.6); T.ok(G.players.size() == 2 and G.players[1].dev == 40, "and is there again when the phone is %s" % [devs()]); b.ws.close(); await spin([b], 0.4); await T.sim(4.5); T.ok(G.players.size() == 1, "after four seconds they go in"); Phones.me.stop(); T.ok(not Phones.me.on() and Phones.me.live.is_empty(), "and the door is shut"); G.party.ids = {}; await end()
func t_seats_lost() -> void: # four phones and no controller at all
	await start(); Phones.me.begin(); var P := ["a", "b", "c", "d", "e"].map(func(s: String) -> Phone: return Phone.new(s)); await spin(P, 0.7)
	for p: Phone in P: p.say("b,0,1"); await spin(P, 0.15); p.say("b,0,0"); await spin(P, 0.35)
	T.ok(G.players.size() == 4 and devs().all(func(d: int) -> bool: return d >= 40), "four phones, four of you, and the fifth waits %s" % [devs()]); for p: Phone in P: p.ws.close()
	await spin(P, 0.4); Phones.me.stop(); await T.sim(5.0); G.party.ids = {}; G.pad.lost = false; await end()
func t_seats_homes() -> void:
	var q := [{"name": "vEthernet (WSL)", "friendly": "Hyper-V", "addresses": ["172.20.16.1", "fe80::1"]}, {"name": "Wi-Fi", "friendly": "Intel Wi-Fi 6", "addresses": ["fe80::2", "192.168.1.23"]}, {"name": "Ethernet 3", "friendly": "VirtualBox Host-Only", "addresses": ["192.168.56.1"]}, {"name": "Loopback", "friendly": "", "addresses": ["127.0.0.1"]}, {"name": "Ethernet", "friendly": "Realtek", "addresses": ["169.254.3.4"]}]
	var o := Phones.homes(q); T.ok(o[0] == "192.168.1.23" and not "127.0.0.1" in o and not "169.254.3.4" in o, "the address in the Wi-Fi comes first %s" % [o]); T.ok(not Qr.make("http://192.168.100.200:8787/k7qz").is_empty() and Qr.make("x".repeat(85)).is_empty(), "it fits into a square")

func s_seats_none() -> void: T.fresh(); Seek.fake = []; G.main.to_title(); await T.wait(1.0); G.main.using_pad = false; await T.frames(20)
func s_seats_three() -> void: T.fresh(); Seek.fake = [0, 1, 2, 3]; G.main.to_title(); G.main.using_pad = true; G.pad.id = 0; G.party.join(1); G.party.join(2); await T.wait(1.0); await T.frames(20)
func s_seats_page() -> void: T.fresh(); Phones.me.begin(); Phones.open(G.ui.show_title); await T.frames(20)
func s_seats_quarter() -> void: Seek.fake = [3, 5]; await T.crew(3); await T.frames(20)
