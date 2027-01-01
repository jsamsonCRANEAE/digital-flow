class_name Tube
extends Node
## The television's way to the world outside: the browser that is on this PC anyway (Edge comes with Windows, Chrome will do) shows the real website,
## out of sight and with a profile of its own, and sends its picture here, about thirty times a second. The remote control in your hand moves its pointer
## and presses its buttons. Nothing is downloaded, copied or cut out: what you see is the site as it is, advertisements and all, and its own rules apply.
## The two talk over the browser's own remote-control door on this PC (127.0.0.1), under a number it picks anew each time.

signal lost(why: String)
const SIZE := Vector2i(1280, 720)
enum {OFF, FINDING, JOINING, ON}
const CAST := {"format": "jpeg", "quality": 70, "maxWidth": 1280, "maxHeight": 720, "everyNthFrame": 1}
const AWAY := -9000             # where its window stands: next to every screen there is
var state := OFF; var pic: ImageTexture; var still: Image; var glow := Color("8090b0"); var frames := 0; var title := ""; var url := ""; var asleep := false
var _pid := -1; var _t := 0.0; var _ws: WebSocketPeer; var _id := 0; var _ask: HTTPRequest; var _port := 0; var _jobs: Array = []; var _mutex := Mutex.new(); var _done: Array = []; var _want := ""; var _where := ""; var _tone := 0.0; var _wait := 0.0; var _win := -1; var _up := 0.0; var _ping := 0.0; var _old := false

func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS; _ask = HTTPRequest.new(); _ask.timeout = 3.0; add_child(_ask); _ask.request_completed.connect(_listed); _tidy()
func _exit_tree() -> void: stop(true)
## Is its window just opening? Then it takes the keyboard for a moment, and that is nobody going away.
func opening() -> bool: return state != OFF and _up < 25.0 and (state != ON or _since < 4.0)
var _since := 0.0
## A browser of ours that is still there from last time, because the game or the PC went out without saying goodbye: switch it off.
var _late: WebSocketPeer; var _late_t := 0.0
static func _door() -> String: return home().path_join("door")
func _tidy() -> void:
	if not FileAccess.file_exists(_door()): return
	var n := FileAccess.get_file_as_string(_door()).strip_edges(); DirAccess.remove_absolute(_door()); if not n.is_valid_int(): return
	var h := HTTPRequest.new(); h.timeout = 2.0; add_child(h); h.request_completed.connect(func(_r: int, code: int, _h: PackedStringArray, body: PackedByteArray) -> void:
		var l: Variant = JSON.parse_string(body.get_string_from_utf8()) if code == 200 else null; if l is Array: for q: Variant in l: if _late == null and q is Dictionary and str(q.get("webSocketDebuggerUrl", "")).begins_with("ws://127.0.0.1:%s/" % n): _late = WebSocketPeer.new(); _late.handshake_headers = ["Origin: http://127.0.0.1"]; _late_t = 3.0; _late.connect_to_url(q.webSocketDebuggerUrl)
		h.queue_free())
	h.request("http://127.0.0.1:%s/json/list" % n)
func _goodbye(dt: float) -> void:
	_late.poll(); _late_t -= dt; if _late.get_ready_state() == WebSocketPeer.STATE_OPEN and _late_t > 0.0: _late.send_text("{\"id\":1,\"method\":\"Browser.close\"}"); _late.poll(); _late_t = -1.0
	if _late.get_ready_state() == WebSocketPeer.STATE_CLOSED or _late_t < -1.5: _late = null
## A free door on this PC. We choose the number: if the browser is asked to choose (0), it goes into the mode for automatic tests and tells every
## website that nobody is sitting in front of it. YouTube believes that, and stops after the first half minute.
static func _number() -> int:
	var s := TCPServer.new(); var n := 0; if s.listen(0, "127.0.0.1") == OK: n = s.get_local_port()
	s.stop(); return n if n > 0 else 39417

## Which browser? Empty if there is none.
static func browser() -> String:
	if OS.has_environment("MH_BROWSER"): return OS.get_environment("MH_BROWSER")
	if not OS.has_feature("windows"): return ""
	for root: String in ["ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"]: for q: String in ["Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe", "BraveSoftware/Brave-Browser/Application/brave.exe"]:
		var p := OS.get_environment(root).replace("\\", "/").path_join(q); if OS.has_environment(root) and FileAccess.file_exists(p): return p
	return ""
static func home() -> String: return ProjectSettings.globalize_path("user://tv")

func go(to: String) -> bool:
	_want = to; if state == ON: tell("Page.navigate", {"url": to}); return true
	if state != OFF: return true
	url = ""; _up = 0.0; _since = 0.0; if _leaving > 0 and OS.is_process_running(_leaving): OS.kill(_leaving); OS.delay_msec(120)
	_leaving = -1
	var b := browser(); if b == "": return false
	_where = home(); DirAccess.make_dir_recursive_absolute(_where); _port = _number()
	var a := ["--user-data-dir=" + _where, "--remote-debugging-port=%d" % _port, "--remote-allow-origins=http://127.0.0.1", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--hide-crash-restore-bubble", "--disable-features=CalculateNativeWinOcclusion,Translate", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", "--disable-background-timer-throttling", "--window-size=%d,%d" % [SIZE.x, SIZE.y + 60], "--window-position=%d,%d" % [AWAY, AWAY], "--app=" + to]
	if OS.has_environment("MH_BROWSER_ARGS"): a.append_array(OS.get_environment("MH_BROWSER_ARGS").split(" ", false))
	_pid = OS.create_process(b, a); if _pid <= 0: return false
	var f := FileAccess.open(_door(), FileAccess.WRITE); if f: f.store_string(str(_port)); f.close()
	state = FINDING; _t = 0.0; _wait = 0.5; frames = 0; asleep = false; _book("started, %s" % b.get_file()); return true
func stop(quit := false) -> void:
	if state == OFF: return
	var said := false
	if _ws and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN: tell("Browser.close"); _ws.poll(); said = true
	state = OFF; _ws = null; if _ask and _ask.is_inside_tree(): _ask.cancel_request()
	for j: int in _jobs: WorkerThreadPool.wait_for_task_completion(j)
	_jobs.clear(); _done.clear(); var pid := _pid; _pid = -1; pic = null; _win = -1
	if pid > 0 and OS.is_process_running(pid): # it gets a moment to put its things away; if we are going ourselves, a short one
		if not quit: _leaving = pid; get_tree().create_timer(1.5).timeout.connect(_end.bind(pid))
		else:
			var n := 0; while said and n < 8 and OS.is_process_running(pid): OS.delay_msec(50); n += 1
			_end(pid)
	DirAccess.remove_absolute(_door()); outside = false
var _leaving := -1               # off and on again at once: the first one has to be gone before the second can have its drawer
static func _end(pid: int) -> void: if OS.is_process_running(pid): OS.kill(pid)

## If the game is suddenly gone, nobody could switch off a television nobody can see: after a minute without a word from us the page goes blank.
const WATCH := "if(window===window.top&&!window.__mh){window.__mh={n:0};setInterval(()=>{if(++window.__mh.n>20)location.href='about:blank'},3000)}"
## How is the video doing? Also what stands in the log (tv_log.txt next to your save) in case it ever stops again. No titles, no searches, no names.
const HEALTH := "(()=>{if(window.__mh)window.__mh.n=0;const v=[...document.querySelectorAll('video')].sort((a,b)=>b.clientWidth-a.clientWidth)[0];const m=navigator.mediaSession?navigator.mediaSession.playbackState:'';return JSON.stringify({h:location.hostname,p:v?v.paused:null,t:v?Math.round(v.currentTime):-1,r:v?v.readyState:-1,e:v&&v.error?v.error.code:0,m:m,w:navigator.webdriver,s:document.visibilityState,ad:!!document.querySelector('.ad-showing'),in:!!document.querySelector('#avatar-btn,[data-testid=user-widget-link]')})})()"
var health := {}; var _hid := -1; var _hlast := ""; var _quiet := 0.0; var _stuck := 0.0; var _again := 0.0; var _wid := -1; var outside := false      # outside: the window is in front, for somebody to sign in
func _book(s: String) -> void:
	var p := "user://tv_log.txt"; var f := FileAccess.open(p, FileAccess.READ_WRITE) if FileAccess.file_exists(p) else FileAccess.open(p, FileAccess.WRITE); if f == null: return
	if f.get_length() > 60000: f.close(); f = FileAccess.open(p, FileAccess.WRITE)
	f.seek_end(); f.store_line("%s  %s" % [Time.get_time_string_from_system(), s]); f.close()
func _checked(s: String) -> void:
	_hid = -1; var q: Variant = JSON.parse_string(s); if not (q is Dictionary and q.get("result") is Dictionary and q.result.get("result") is Dictionary): return
	var o: Variant = JSON.parse_string(str(q.result.result.get("value", ""))); if not o is Dictionary: return
	var was := health; health = o; var line := "%s  %s  at %d s  ready %d  error %d  pictures %d  %s%s%s" % [o.get("h", ""), "paused" if o.get("p", false) else "playing", int(o.get("t", -1)), int(o.get("r", -1)), int(o.get("e", 0)), frames, o.get("s", ""), "  AUTOMATIC" if o.get("w", false) else "", "  (advertisement)" if o.get("ad", false) else ""]
	if line.get_slice("  ", 1) != _hlast or int(o.get("t", 0)) % 30 < 5: _hlast = line.get_slice("  ", 1); _book(line)
	# it wants to play and cannot get any further: ask for the page again, from the same second
	var hangs: bool = o.get("p") == false and was.get("p") == false and int(o.get("t", -1)) == int(was.get("t", -2)) and int(o.get("t", -1)) >= 0 and not asleep; _stuck = _stuck + 4.0 if hangs else 0.0
	if _stuck >= 12.0 and _again <= 0.0: _again = 60.0; _stuck = 0.0; _book("stuck: once more from the same second"); tell("Runtime.evaluate", {"expression": "(()=>{const v=document.querySelector('video');const u=new URL(location.href);if(u.pathname==='/watch'&&v)u.searchParams.set('t',Math.floor(v.currentTime)+'s');location.href=u.href})()"})
	if outside and o.get("in", false): inside()

# ---------------------------------------------------------------- the conversation
func tell(what: String, with := {}) -> void: _id += 1; if _ws and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN: _ws.send_text(JSON.stringify({"id": _id, "method": what, "params": with}))
func _fail(why: String) -> void: stop(); lost.emit(why)
func _process(dt: float) -> void:
	if _late: _goodbye(dt)
	if state == OFF: return
	_t += dt; _up += dt; if state == ON: _since += dt
	if state in [JOINING, ON] and _ws == null: return
	match state:
		FINDING:
			_wait -= dt; if _wait < 0.0: _wait = 0.4; _ask.cancel_request(); _ask.request("http://127.0.0.1:%d/json/list" % _port)
			if _t > 35.0: _fail("The browser does not answer.")
		JOINING:
			_ws.poll(); if _ws.get_ready_state() == WebSocketPeer.STATE_OPEN: _hello()
			elif _ws.get_ready_state() == WebSocketPeer.STATE_CLOSED: state = FINDING; _wait = 0.6
		ON:
			_ping -= dt; _again -= dt; if _ping < 0.0: _ping = 4.0 if not outside else 1.5; tell("Runtime.evaluate", {"expression": HEALTH, "returnByValue": true}); _hid = _id
			_quiet += dt; if _quiet > 4.0 and not asleep and not outside: _quiet = 0.0; tell("Page.stopScreencast"); tell("Page.startScreencast", CAST)      # a still page sends nothing; one that has fallen asleep wakes up
			_ws.poll(); while _ws and _ws.get_available_packet_count() > 0: _hear(_ws.get_packet())
			if _ws and _ws.get_ready_state() == WebSocketPeer.STATE_CLOSED: _fail("The browser was closed."); return
			_mutex.lock(); var got := _done; _done = []; _mutex.unlock(); if not got.is_empty(): _show(got[-1])
			for j: int in _jobs.duplicate(): if WorkerThreadPool.is_task_completed(j): WorkerThreadPool.wait_for_task_completion(j); _jobs.erase(j)
func _listed(_r: int, code: int, _h: PackedStringArray, body: PackedByteArray) -> void:
	if state != FINDING or code != 200: return
	var l: Variant = JSON.parse_string(body.get_string_from_utf8()); if not l is Array: return
	var best := {}; var host := _want.get_slice("://", 1).get_slice("/", 0) # the first time, some browsers open a page of welcome as well: the right one is the one we asked for
	for q: Variant in l:
		if not (q is Dictionary and q.get("type", "") == "page" and str(q.get("webSocketDebuggerUrl", "")).begins_with("ws://127.0.0.1:%d/" % _port)): continue
		var fits := host != "" and str(q.get("url", "")).contains(host); if best.is_empty() or fits: best = q; _right = fits or host == ""
		if fits: break
	if best.is_empty() or not _right and host != "" and _up < 6.0: return      # it may still come
	url = str(best.get("url", "")) if _right else _want
	_ws = WebSocketPeer.new(); _ws.inbound_buffer_size = 1 << 23; _ws.max_queued_packets = 256; _ws.handshake_headers = ["Origin: http://127.0.0.1"]; if _ws.connect_to_url(best.webSocketDebuggerUrl) == OK: state = JOINING
var _right := true
func _hello() -> void:
	state = ON; if not _right: tell("Page.navigate", {"url": _want})
	tell("Browser.getWindowForTarget"); _win = _id; tell("Page.addScriptToEvaluateOnNewDocument", {"source": WATCH}); tell("Runtime.evaluate", {"expression": WATCH}); tell("Page.enable"); tell("Emulation.setDeviceMetricsOverride", {"width": SIZE.x, "height": SIZE.y, "deviceScaleFactor": 1, "mobile": false}); tell("Emulation.setFocusEmulationEnabled", {"enabled": true}); tell("Page.startScreencast", CAST)
func _hear(b: PackedByteArray) -> void:
	var s := b.get_string_from_utf8(); if s.begins_with("{\"method\":\"Page.screencastFrame\""): # not through the reader for everything: one picture is a long line
		var i := s.find("\"data\":\"") + 8; var j := s.find("\"", i); var k := s.rfind("\"sessionId\":"); tell("Page.screencastFrameAck", {"sessionId": s.substr(k + 12, 12).to_int()})
		if i > 7 and j > i and _jobs.size() < 3: var d := s.substr(i, j - i); _jobs.append(WorkerThreadPool.add_task(_unpack.bind(d)))
		return
	if _win > 0 and s.begins_with("{\"id\":%d," % _win): _aside(s); return
	if _hid > 0 and s.begins_with("{\"id\":%d," % _hid): _checked(s); return
	if not s.contains("\"method\""): return
	var q: Variant = JSON.parse_string(s); if not q is Dictionary: return
	match q.get("method", ""):
		"Page.frameNavigated": var f: Dictionary = q.params.frame; if not f.has("parentId"): url = f.url
		"Page.navigatedWithinDocument": url = q.params.url
		"Page.javascriptDialogOpening": tell("Page.handleJavaScriptDialog", {"accept": true})
		"Inspector.detached": _fail("The browser was closed.")
## Some PCs put new windows back on the screen. Then it moves out of the way once more.
func _aside(s: String) -> void:
	_win = -1; var q: Variant = JSON.parse_string(s); if not (q is Dictionary and q.get("result") is Dictionary and q.result.get("bounds") is Dictionary): return
	_wid = int(q.result.windowId)
	if not outside and float(q.result.bounds.get("left", AWAY)) > AWAY * 0.5: tell("Browser.setWindowBounds", {"windowId": int(q.result.windowId), "bounds": {"left": AWAY, "top": AWAY}})
func _unpack(d: String) -> void: # on another core
	var im := Image.new(); if im.load_jpg_from_buffer(Marshalls.base64_to_raw(d)) != OK: return
	im.convert(Image.FORMAT_RGB8); var small: Image = im.duplicate(); small.resize(4, 2, Image.INTERPOLATE_BILINEAR); var c := Color.BLACK; for x in 4: for y in 2: c += small.get_pixel(x, y).srgb_to_linear() / 8.0
	_mutex.lock(); _done.append([im, c]); _mutex.unlock()
func _show(q: Array) -> void:
	frames += 1; _quiet = 0.0; var im: Image = q[0]; still = im; glow = glow.lerp(q[1], 0.35); if pic and Vector2i(pic.get_size()) == im.get_size(): pic.update(im)
	else: pic = ImageTexture.create_from_image(im)

# ---------------------------------------------------------------- the remote
## The pointer, from 0 to 1 across the screen.
func point(at: Vector2) -> void: tell("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": at.x * SIZE.x, "y": at.y * SIZE.y})
func press(at: Vector2) -> void: for q: String in ["mousePressed", "mouseReleased"]: tell("Input.dispatchMouseEvent", {"type": q, "x": at.x * SIZE.x, "y": at.y * SIZE.y, "button": "left", "clickCount": 1})
func wheel(at: Vector2, dy: float) -> void: tell("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": at.x * SIZE.x, "y": at.y * SIZE.y, "deltaX": 0, "deltaY": dy})
## A key of the site's own: k plays and pauses, j and l go ten seconds back and on, f is the whole screen, m is silence.
func key(c: String) -> void:
	for q: String in ["keyDown", "keyUp"]:
		var e := {"type": q, "key": c, "code": "Key" + c.to_upper(), "windowsVirtualKeyCode": c.to_upper().unicode_at(0)}; if q == "keyDown": e.text = c
		tell("Input.dispatchKeyEvent", e)
func back() -> void: tell("Runtime.evaluate", {"expression": "history.back()"})
## Nobody is in the room any more, or somebody has come back.
func rest(yes: bool) -> void: if asleep != yes: asleep = yes; tell("Runtime.evaluate", {"expression": "document.querySelectorAll('video').forEach(v=>v.%s)" % ("paused||(v.dataset.mh=1,v.pause())" if yes else "dataset.mh&&(delete v.dataset.mh,v.play())"), "userGesture": true})

# ---------------------------------------------------------------- different houses, different buttons
func music() -> bool: return state != OFF and (url if url != "" else _want).contains("spotify.com")
func playing() -> bool: return state == ON and (health.get("m", "") == "playing" or health.get("p") == false)
const MUSIC := "document.querySelector('[data-testid=\"%s\"]')?.click()"
func play() -> void:
	if music(): tell("Runtime.evaluate", {"expression": MUSIC % "control-button-playpause", "userGesture": true}); health.m = "paused" if playing() else "playing"
	else: key("k")
func skip(on: bool) -> void:
	if music(): tell("Runtime.evaluate", {"expression": MUSIC % ("control-button-skip-forward" if on else "control-button-skip-back"), "userGesture": true})
	else: key("l" if on else "j")
func hush() -> void:
	if music(): tell("Runtime.evaluate", {"expression": MUSIC % "volume-bar-toggle-mute-button", "userGesture": true})
	else: key("m")
func look_for(what: String) -> void:
	if music(): go("https://open.spotify.com/search/" + what.uri_encode()); return
	go(("https://www.youtubekids.com/search?q=" if (url if url != "" else _want).contains("youtubekids") else "https://www.youtube.com/results?search_query=") + what.uri_encode())

## Signing in: the browser's own window comes to the front, with your own keyboard and mouse. Nothing you type goes through the game.
func step_out() -> void:
	if state != ON or outside: return
	outside = true; _book("the window is in front, to sign in"); var n := DisplayServer.window_get_current_screen(); var k := maxf(1.0, DisplayServer.screen_get_dpi(n) / 96.0) if OS.has_feature("windows") else 1.0; var at := Vector2(DisplayServer.screen_get_position(n)) / k; var area := Vector2(DisplayServer.screen_get_size(n)) / k; if area.x < 200.0: area = Vector2(1280, 800)
	var w := minf(1180.0, area.x * 0.9); var h := minf(820.0, area.y * 0.86); tell("Page.stopScreencast"); tell("Emulation.clearDeviceMetricsOverride"); tell("Browser.setWindowBounds", {"windowId": _wid, "bounds": {"left": int(at.x + (area.x - w) / 2), "top": int(at.y + (area.y - h) / 2), "width": int(w), "height": int(h)}}); tell("Page.bringToFront")
	if not G.main.headless: DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_MINIMIZED)
## Done, or never mind: it goes back behind the television.
func inside() -> void:
	if not outside: return
	outside = false; _book("back behind the television, %s" % ("signed in" if health.get("in", false) else "not signed in")); if state == ON: tell("Browser.setWindowBounds", {"windowId": _wid, "bounds": {"left": AWAY, "top": AWAY, "width": SIZE.x, "height": SIZE.y + 60}}); tell("Emulation.setDeviceMetricsOverride", {"width": SIZE.x, "height": SIZE.y, "deviceScaleFactor": 1, "mobile": false}); tell("Page.startScreencast", CAST); _up = 0.0; _since = 0.0
	if not G.main.headless: G.main.apply_cfg(); DisplayServer.window_move_to_foreground()
	G.ui.toast("You are signed in. The TV remembers." if health.get("in", false) else "Back at the TV.", 4.0, true)
