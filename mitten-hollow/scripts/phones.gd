class_name Phones
extends Node
## A phone is a controller, too. The game shows a square, the phone's camera opens a small page, and the page has a stick and buttons.
## Nothing is installed and nothing leaves the house: the page comes from this very game, over your own Wi-Fi, and all it can send back is
## "this button is down". For the game a phone is a controller like any other, with a number from FIRST on, so everything else just works.

const FIRST := 40; const PORT := 8765; const TRIES := 12; const MOST := 8      # one door for the page, the next one for the buttons
const LETTERS := "abcdefghjkmnpqrstuvwxyz23456789"
static var me: Phones

class Hand:
	var ws := WebSocketPeer.new(); var dev := -1; var id := ""; var t := 0.0; var told := ""; var down := {}; var axes := {}
var live := {}                   # device number -> Hand
var port := 0; var key := ""
var _page := TCPServer.new(); var _door := TCPServer.new(); var _reading: Array = []; var _new: Array[Hand] = []; var _nums := {}

func _ready() -> void: me = self; process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = -10
func _exit_tree() -> void: stop()

# ---------------------------------------------------------------- open and close
func on() -> bool: return port > 0
## Start listening. False: every door is taken, or somebody does not allow it.
func begin() -> bool:
	if on(): return true
	key = str(G.cfg.get("phone_key", "")); if key.length() != 4 or not Array(key.split("")).all(func(c: String) -> bool: return c in LETTERS): key = "".join(range(4).map(func(_i: int) -> String: return LETTERS[randi() % LETTERS.length()]))
	for i in TRIES:
		var p := PORT + i * 2; if _page.listen(p) != OK: continue
		if _door.listen(p + 1) != OK: _page.stop(); continue
		port = p; G.cfg.phone_key = key; print("phones: listening at port %d and %d" % [p, p + 1]); return true
	return false
func stop() -> void:
	for h: Hand in live.values() + _new: h.ws.close()
	_page.stop(); _door.stop(); _reading.clear(); _new.clear(); port = 0; for d: int in live.keys(): _gone(d)

## Addresses of this PC in the home network, the likeliest first.
static func homes(list: Array = []) -> Array:
	var o := []; for q: Dictionary in (list if not list.is_empty() else IP.get_local_interfaces()):
		var n := (str(q.get("name", "")) + " " + str(q.get("friendly", ""))).to_lower(); var plus := 0
		for w: String in ["vethernet", "virtual", "vmware", "vbox", "hyper-v", "wsl", "docker", "tailscale", "zerotier", "vpn", "tap", "tun", "loopback", "bluetooth"]: if w in n: plus = -10
		for w: String in ["wi-fi", "wifi", "wlan", "wireless", "ethernet"]: if w in n and plus == 0: plus = 1
		for a: String in q.get("addresses", []):
			var b := a.split("."); if b.size() != 4: continue
			var v := 6 if a.begins_with("192.168.") else (4 if a.begins_with("10.") else (3 if b[0] == "172" and int(b[1]) in range(16, 32) else -1)); if v > 0: o.append([v + plus, a])
	o.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0]); return o.map(func(x: Array) -> String: return x[1])
func address(home := "") -> String:
	var h := homes(); return "http://%s:%d/%s" % [home if home != "" else (h[0] if not h.is_empty() else "127.0.0.1"), port, key]

# ---------------------------------------------------------------- at the door
static func clock() -> float: return Time.get_ticks_msec() / 1000.0      # networks live by the clock on the wall
func _process(_dt: float) -> void:
	if not on(): return
	while _page.is_connection_available(): var s := _page.take_connection(); if s and _reading.size() < 16: s.set_no_delay(true); _reading.append([s, "", clock()])
	for q: Array in _reading.duplicate(): _serve(q)
	while _door.is_connection_available():
		var s := _door.take_connection(); if s == null or _new.size() + live.size() >= MOST: continue
		s.set_no_delay(true); var h := Hand.new(); h.t = clock(); h.ws.inbound_buffer_size = 4096; if h.ws.accept_stream(s) == OK: _new.append(h)
	for h: Hand in _new.duplicate(): # whoever knows the four letters may come in
		h.ws.poll(); var st := h.ws.get_ready_state()
		if st == WebSocketPeer.STATE_OPEN and h.ws.get_available_packet_count() > 0:
			var w := h.ws.get_packet().get_string_from_utf8().split(","); _new.erase(h)
			if w.size() == 3 and w[0] == "hello" and w[1] == key: _welcome(h, w[2].substr(0, 12))
			else: h.ws.close()
		elif st == WebSocketPeer.STATE_CLOSED or clock() - h.t > 6.0: _new.erase(h)
	for d: int in live.keys():
		var h: Hand = live[d]; h.ws.poll()
		while h.ws.get_available_packet_count() > 0: h.t = clock(); _hear(h, h.ws.get_packet().get_string_from_ascii())
		if h.ws.get_ready_state() == WebSocketPeer.STATE_CLOSED or clock() - h.t > 6.0: h.ws.close(); _gone(d)      # the page says something every two seconds
		else: _tell(h)
func _serve(q: Array) -> void:
	var s: StreamPeerTCP = q[0]; s.poll()
	if s.get_status() != StreamPeerTCP.STATUS_CONNECTED or clock() - q[2] > 5.0: _reading.erase(q); return
	var n := s.get_available_bytes(); if n > 0 and q[1].length() < 8192: q[1] += (s.get_data(mini(n, 8192))[1] as PackedByteArray).get_string_from_ascii()
	if not "\r\n\r\n" in q[1]: return
	var what: String = q[1].get_slice(" ", 1); var ok := what.begins_with("/" + key); var body := (PAGE.replace("@DOOR@", str(port + 1)).replace("@KEY@", key) if ok else "Mitten Hollow").to_utf8_buffer()
	s.put_data(("HTTP/1.1 %s\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: %d\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n" % ["200 OK" if ok else "404 Not Found", body.size()]).to_ascii_buffer()); s.put_data(body); _reading.erase(q)
	get_tree().create_timer(1.0).timeout.connect(func() -> void: s.disconnect_from_host())      # after the last byte has left

## A phone that comes back is the same controller again.
func _welcome(h: Hand, id: String) -> void:
	id = id.validate_filename(); if not _nums.has(id): _nums[id] = FIRST + _nums.size()
	h.id = id; h.dev = _nums[id]; h.t = clock(); if live.has(h.dev): (live[h.dev] as Hand).ws.close(); _let_go(live[h.dev])
	var was := live.has(h.dev); live[h.dev] = h; G.party.ids[h.dev] = "phone-" + id; G.party._spoke.erase(h.dev); if not was: G.pad.changed(h.dev, true)
func _gone(d: int) -> void: _let_go(live[d]); live.erase(d); G.pad.changed(d, false)
func _let_go(h: Hand) -> void:
	for b: int in h.down.keys(): _button(h, b, false)
	for a: int in h.axes.keys(): _axis(h, a, 0.0)

## "b,0,1": the bottom button is down. "a,0,-57": the stick is 57 % to the left. Nothing else means anything.
func _hear(h: Hand, s: String) -> void:
	for l in s.split(";", false):
		var w := l.split(","); if w.size() != 3 or not w[1].is_valid_int() or not w[2].is_valid_int(): continue
		var i := w[1].to_int(); var v := w[2].to_int()
		if w[0] == "b" and i >= 0 and i < 15 and i != 5: _button(h, i, v != 0)
		elif w[0] == "a" and i >= 0 and i < 6: _axis(h, i, clampf(v / 100.0, 0.0 if i > 3 else -1.0, 1.0))
func _button(h: Hand, b: int, on_: bool) -> void:
	if h.down.has(b) == on_: return
	if on_: h.down[b] = true
	else: h.down.erase(b)
	var e := InputEventJoypadButton.new(); e.device = h.dev; e.button_index = b as JoyButton; e.pressed = on_; e.pressure = float(on_); Input.parse_input_event(e)
func _axis(h: Hand, a: int, v: float) -> void:
	if absf(float(h.axes.get(a, 0.0)) - v) < 0.005: return
	h.axes[a] = v; var e := InputEventJoypadMotion.new(); e.device = h.dev; e.axis = a as JoyAxis; e.axis_value = v; Input.parse_input_event(e)
## The phone shows who you are, in the colour of your coat.
func _tell(h: Hand) -> void:
	var p := G.party.who(h.dev); var s := "wait" if p == null else "you,%s,%s" % [p.kname, p.paint().to_html(false)]
	if s != h.told: h.told = s; h.ws.send_text(s)
static func has(d: int) -> bool: return me != null and me.live.has(d)
static func buzz(d: int, secs: float) -> void: if has(d): (me.live[d] as Hand).ws.send_text("buzz,%d" % clampi(int(secs * 1000.0), 10, 400))

# ---------------------------------------------------------------- the square on the screen
class Square extends Control:
	var m: Array; func _init(t: String) -> void: m = Qr.make(t); custom_minimum_size = Vector2(236, 236); size_flags_vertical = Control.SIZE_SHRINK_CENTER
	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color.WHITE); if m.is_empty(): return
		var n := m.size(); var u := floorf(minf(size.x, size.y) / (n + 6)); var o := ((size - Vector2.ONE * u * n) / 2).floor()
		for y in n: for x in n: if m[y][x]: draw_rect(Rect2(o + Vector2(x, y) * u, Vector2.ONE * u), Color("1b1d38"))
static func open(back: Callable) -> void:
	var ui := G.ui; var ok := me.begin(); G.cfg.phones = ok; G.main.save_cfg(); var v := ui._open("phones", Control.PRESET_CENTER, Vector2.ZERO, 700); v.add_theme_constant_override("separation", 10); v.add_child(ui.label("A phone is a controller, too", 30, UI.ROSE, 700)); var again := func() -> void: open(back)
	if not ok:
		var l := ui.label("That did not work: something on this PC does not let the game open a door for phones.", 18, UI.INK, 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 640; v.add_child(l); var again_b := ui.button("Try once more", again, true); v.add_child(again_b); v.add_child(ui.button("Back", back)); ui._back = back; ui._focus(again_b); return
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 22); v.add_child(h); h.add_child(Square.new(me.address())); var r := VBoxContainer.new(); r.add_theme_constant_override("separation", 7); r.alignment = BoxContainer.ALIGNMENT_CENTER; h.add_child(r)
	for q: Array in [["1.  The phone has to be in the same Wi-Fi as this PC.", 18, UI.INK], ["2.  Point its camera at the square and open the page.", 18, UI.INK], ["3.  Tap Join. That's all.", 18, UI.INK], ["Without a camera: " + me.address(), 17, UI.PINE], ["Windows may ask once whether Mitten Hollow may use your private network. It needs a yes for this. Nothing goes out to the internet.", 16, UI.MUTE.darkened(0.25)]]:
		var l := ui.label(q[0], q[1], q[2], 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 440; r.add_child(l)
	if homes().is_empty(): r.add_child(ui.label("This PC does not seem to be in a home network right now.", 17, UI.ROSE, 600))
	if homes().size() > 1: var l := ui.label("If the page does not open, this PC is also at " + ", ".join(homes().slice(1, 3).map(func(a: String) -> String: return "%s:%d/%s" % [a, me.port, me.key])), 15, UI.MUTE.darkened(0.2), 500); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 440; r.add_child(l)
	var who := Label.new(); who.set_script(preload("res://scripts/phones_l.gd")); v.add_child(who)
	var b := ui.button("Back", back, true); v.add_child(b); v.add_child(ui.button("Switch phones off", func() -> void: me.stop(); G.cfg.phones = false; G.main.save_cfg(); back.call(), false, 18)); ui._back = back; ui._focus(b)

# ---------------------------------------------------------------- the page on the phone
const PAGE := """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover"><title>Mitten Hollow</title><style>
*{box-sizing:border-box;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent;touch-action:none}
html,body{margin:0;height:100%;overflow:hidden;position:fixed;inset:0;background:#23264a;color:#fdf1dd;font:600 16px/1.2 system-ui,sans-serif}
#pad{position:absolute;inset:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)}
.zone{position:absolute;top:0;bottom:0;width:50%}#l{left:0}#r{right:0}
#ring{position:absolute;width:132px;height:132px;margin:-66px;border-radius:50%;border:4px solid #ffffff30;left:104px;bottom:-6px;pointer-events:none;transform:translateY(-104px)}#ring i{position:absolute;left:36px;top:36px;width:52px;height:52px;border-radius:50%;background:var(--me,#d8504a)}
.b{position:absolute;display:flex;flex-direction:column;align-items:center;justify-content:center;border-radius:50%;background:#fdf1dd;color:#23264a;width:70px;height:70px;font-weight:800;font-size:22px;box-shadow:0 5px 0 #0004}.b small{font-size:11px;font-weight:600;opacity:.75}.b.on{transform:translateY(4px);box-shadow:none;background:var(--me,#ffc23a)}
.s{border-radius:16px;width:92px;height:54px;font-size:17px}.t{width:66px;height:42px;border-radius:12px;font-size:13px;background:#3b4070;color:#fdf1dd}
#a{right:78px;bottom:10px}#bb{right:8px;bottom:78px}#x{right:148px;bottom:78px}#y{right:78px;bottom:146px}#rt{right:10px;top:10px}#lt{left:10px;top:10px}#rb{right:112px;top:16px}#list{left:112px;top:16px}#angel{left:186px;top:16px}#menu{left:50%;margin-left:-33px;top:16px;background:#d8504a}
#who{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);text-align:center;font-size:15px;opacity:.9;pointer-events:none;max-width:30%}
#hi{position:absolute;inset:0;background:#23264a;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;text-align:center;padding:20px}#hi h1{margin:0;font-size:30px}#go{background:#d8504a;color:#fff;border-radius:18px;padding:18px 54px;font-size:26px;font-weight:800;box-shadow:0 6px 0 #0005}
@media (max-width:560px){#angel{display:none}#rb{right:auto;left:10px;top:76px}#menu{top:16px}#list{left:auto;right:10px;top:76px}}
</style></head><body><div id="pad"><div id="l" class="zone"></div><div id="r" class="zone"></div><div id="ring"><i></i></div>
<div class="b s" id="lt" data-a="4">LT<small>pack</small></div><div class="b s" id="rt" data-a="5">RT<small>throw</small></div><div class="b t" id="rb" data-b="10">RB wall</div><div class="b t" id="list" data-b="4">List</div><div class="b t" id="angel" data-b="12">Angel</div><div class="b t" id="menu" data-b="6">Menu</div>
<div class="b" id="a" data-b="0">A<small>hop</small></div><div class="b" id="bb" data-b="1">B<small>duck</small></div><div class="b" id="x" data-b="2">X<small>do</small></div><div class="b" id="y" data-b="3">Y<small>roll</small></div><div id="who"></div></div>
<div id="hi"><h1>Mitten Hollow</h1><div id="say">One moment...</div><div id="go">Join</div><div style="opacity:.7;font-size:14px">Hold the phone sideways. Left thumb walks, push further to run.<br>Right thumb looks around.</div></div>
<script>
const $=i=>document.getElementById(i);let ws=null,ok=false,joined=false,q=[],last={};let id='';try{id=localStorage.mh||''}catch(e){}if(!id){id=Math.random().toString(36).slice(2,10);try{localStorage.mh=id}catch(e){}}
function send(s){if(ok)q.push(s)}function flush(){if(ok&&q.length){ws.send(q.join(';'));q=[]}requestAnimationFrame(flush)}flush();setInterval(()=>{if(ok)ws.send('p,0,0')},2000);
function axis(a,v){v=Math.round(v*100);if(last[a]===v)return;last[a]=v;send('a,'+a+','+v)}
function open_(){if(ws&&ws.readyState<2)return;ws=new WebSocket('ws://'+location.hostname+':@DOOR@/');ws.onopen=()=>{ws.send('hello,@KEY@,'+id);ok=true;last={};$('say').textContent=joined?'':'You are connected.';if(joined)tap(0)};ws.onclose=()=>{ok=false;$('who').textContent='Looking for the game...';$('say').textContent='Looking for the game...';setTimeout(open_,1000)};
ws.onmessage=m=>{const w=m.data.split(',');if(w[0]=='you'){document.body.style.setProperty('--me','#'+w[2]);$('who').textContent='You are '+w[1];$('hi').style.display='none';joined=true}else if(w[0]=='wait'){$('who').textContent='Press any button to join'}else if(w[0]=='buzz'&&navigator.vibrate)navigator.vibrate(+w[1])}}
function tap(b){send('b,'+b+',1');setTimeout(()=>send('b,'+b+',0'),90)}
$('go').addEventListener('pointerup',()=>{const d=document.documentElement;if(d.requestFullscreen)d.requestFullscreen().then(()=>{if(screen.orientation&&screen.orientation.lock)screen.orientation.lock('landscape').catch(()=>{})}).catch(()=>{});joined=true;$('hi').style.display='none';tap(0)});
document.querySelectorAll('.b').forEach(e=>{const set=on=>{e.classList.toggle('on',on);if(e.dataset.b)send('b,'+e.dataset.b+','+(on?1:0));else axis(+e.dataset.a,on?1:0)};e.addEventListener('pointerdown',v=>{e.setPointerCapture(v.pointerId);set(true)});['pointerup','pointercancel'].forEach(n=>e.addEventListener(n,()=>set(false)))});
function stick(z,ax,ay,show){let p=null,x=0,y=0,run=false;const R=52,ring=$('ring'),dot=ring.firstElementChild;const rest=()=>{p=null;axis(ax,0);axis(ay,0);if(show){dot.style.transform='';if(run)send('b,9,0');run=false}};
z.addEventListener('pointerdown',e=>{if(p!==null)return;p=e.pointerId;z.setPointerCapture(p);x=e.clientX;y=e.clientY;if(show){ring.style.left=x+'px';ring.style.bottom='auto';ring.style.top=y+'px';ring.style.transform='none'}});
z.addEventListener('pointermove',e=>{if(e.pointerId!==p)return;let dx=(e.clientX-x)/R,dy=(e.clientY-y)/R,l=Math.hypot(dx,dy);if(show){const far=l>1.45;if(far!=run){run=far;send('b,9,'+(far?1:0))}}if(l>1){dx/=l;dy/=l}if(show)dot.style.transform='translate('+dx*40+'px,'+dy*40+'px)';axis(ax,dx);axis(ay,dy)});['pointerup','pointercancel'].forEach(n=>z.addEventListener(n,e=>{if(e.pointerId===p)rest()}))}
stick($('l'),0,1,true);stick($('r'),2,3,false);document.addEventListener('contextmenu',e=>e.preventDefault());document.addEventListener('visibilitychange',()=>{if(document.hidden){if(ws)ws.close()}else open_()});open_();
</script></body></html>"""
