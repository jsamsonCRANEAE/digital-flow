class_name Tube
extends Node
## The television's way to the world outside: the browser that is on this PC anyway (Edge comes with Windows, Chrome will do) shows the real website,
## out of sight and with a profile of its own, and sends its picture here, about thirty times a second. The remote control in your hand moves its pointer
## and presses its buttons. Nothing is downloaded, copied or cut out: what you see is the site as it is, advertisements and all, and its own rules apply.
## The two talk over the browser's own remote-control door on this PC (127.0.0.1), under a number it picks anew each time.

signal lost(why: String)
const SIZE := Vector2i(1280, 720)
enum {OFF, STARTING, FINDING, JOINING, ON}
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
func _tidy() -> void:
	var p := home().path_join("DevToolsActivePort"); if not FileAccess.file_exists(p): return
	var l := FileAccess.get_file_as_string(p).split("\n"); DirAccess.remove_absolute(p); if l.size() < 2 or not l[0].strip_edges().is_valid_int(): return
	_late = WebSocketPeer.new(); _late.handshake_headers = ["Origin: http://127.0.0.1"]; _late_t = 3.0; if _late.connect_to_url("ws://127.0.0.1:%d%s" % [l[0].to_int(), l[1].strip_edges()]) != OK: _late = null
func _goodbye(dt: float) -> void:
	_late.poll(); _late_t -= dt; if _late.get_ready_state() == WebSocketPeer.STATE_OPEN and _late_t > 0.0: _late.send_text("{\"id\":1,\"method\":\"Browser.close\"}"); _late.poll(); _late_t = -1.0
	if _late.get_ready_state() == WebSocketPeer.STATE_CLOSED or _late_t < -1.5: _late = null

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
	_where = home(); DirAccess.make_dir_recursive_absolute(_where); DirAccess.remove_absolute(_where.path_join("DevToolsActivePort"))
	var a := ["--user-data-dir=" + _where, "--remote-debugging-port=0", "--remote-allow-origins=http://127.0.0.1", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--hide-crash-restore-bubble", "--disable-features=CalculateNativeWinOcclusion,Translate", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", "--disable-background-timer-throttling", "--window-size=%d,%d" % [SIZE.x, SIZE.y + 60], "--window-position=%d,%d" % [AWAY, AWAY], "--app=" + to]
	if OS.has_environment("MH_BROWSER_ARGS"): a.append_array(OS.get_environment("MH_BROWSER_ARGS").split(" ", false))
	_pid = OS.create_process(b, a); if _pid <= 0: return false
	state = STARTING; _t = 0.0; frames = 0; return true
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
	DirAccess.remove_absolute(home().path_join("DevToolsActivePort"))
var _leaving := -1               # off and on again at once: the first one has to be gone before the second can have its drawer
static func _end(pid: int) -> void: if OS.is_process_running(pid): OS.kill(pid)

## If the game is suddenly gone, nobody could switch off a television nobody can see: so whatever is playing pauses by itself after a quarter of a minute.
const WATCH := "if(window===window.top&&!window.__here){window.__here=Date.now();setInterval(()=>{if(Date.now()-window.__here>15000)document.querySelectorAll('video,audio').forEach(v=>v.pause())},3000)}"

# ---------------------------------------------------------------- the conversation
func tell(what: String, with := {}) -> void: _id += 1; if _ws and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN: _ws.send_text(JSON.stringify({"id": _id, "method": what, "params": with}))
func _fail(why: String) -> void: stop(); lost.emit(why)
func _process(dt: float) -> void:
	if _late: _goodbye(dt)
	if state == OFF: return
	_t += dt; _up += dt; if state == ON: _since += dt
	match state:
		STARTING: # the browser writes down which door it has opened
			var f := FileAccess.open(_where.path_join("DevToolsActivePort"), FileAccess.READ); if f: var n := f.get_line().strip_edges(); if n.is_valid_int(): _port = n.to_int(); state = FINDING; _wait = 0.0
			if _t > 25.0: _fail("The browser did not start.")
		FINDING:
			_wait -= dt; if _wait < 0.0: _wait = 0.4; _ask.cancel_request(); _ask.request("http://127.0.0.1:%d/json/list" % _port)
			if _t > 35.0: _fail("The browser does not answer.")
		JOINING:
			_ws.poll(); if _ws.get_ready_state() == WebSocketPeer.STATE_OPEN: _hello()
			elif _ws.get_ready_state() == WebSocketPeer.STATE_CLOSED: state = FINDING; _wait = 0.6
		ON:
			_ping -= dt; if _ping < 0.0: _ping = 4.0; tell("Runtime.evaluate", {"expression": "window.__here=Date.now()"})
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
	tell("Browser.getWindowForTarget"); _win = _id; tell("Page.addScriptToEvaluateOnNewDocument", {"source": WATCH}); tell("Runtime.evaluate", {"expression": WATCH}); tell("Page.enable"); tell("Emulation.setDeviceMetricsOverride", {"width": SIZE.x, "height": SIZE.y, "deviceScaleFactor": 1, "mobile": false}); tell("Page.startScreencast", {"format": "jpeg", "quality": 70, "maxWidth": SIZE.x, "maxHeight": SIZE.y, "everyNthFrame": 1})
func _hear(b: PackedByteArray) -> void:
	var s := b.get_string_from_utf8(); if s.begins_with("{\"method\":\"Page.screencastFrame\""): # not through the reader for everything: one picture is a long line
		var i := s.find("\"data\":\"") + 8; var j := s.find("\"", i); var k := s.rfind("\"sessionId\":"); tell("Page.screencastFrameAck", {"sessionId": s.substr(k + 12, 12).to_int()})
		if i > 7 and j > i and _jobs.size() < 3: var d := s.substr(i, j - i); _jobs.append(WorkerThreadPool.add_task(_unpack.bind(d)))
		return
	if _win > 0 and s.begins_with("{\"id\":%d," % _win): _aside(s); return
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
	if float(q.result.bounds.get("left", AWAY)) > AWAY * 0.5: tell("Browser.setWindowBounds", {"windowId": int(q.result.windowId), "bounds": {"left": AWAY, "top": AWAY}})
func _unpack(d: String) -> void: # on another core
	var im := Image.new(); if im.load_jpg_from_buffer(Marshalls.base64_to_raw(d)) != OK: return
	im.convert(Image.FORMAT_RGB8); var small: Image = im.duplicate(); small.resize(4, 2, Image.INTERPOLATE_BILINEAR); var c := Color.BLACK; for x in 4: for y in 2: c += small.get_pixel(x, y).srgb_to_linear() / 8.0
	_mutex.lock(); _done.append([im, c]); _mutex.unlock()
func _show(q: Array) -> void:
	frames += 1; var im: Image = q[0]; still = im; glow = glow.lerp(q[1], 0.35); if pic and Vector2i(pic.get_size()) == im.get_size(): pic.update(im)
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
