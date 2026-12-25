class_name Friends
extends Node
## Five friends who listen. Walk up and talk: they mention what you really did yesterday, and each has a story, told a bit at a time.
## House rules: nobody says anything about you that did not happen, nobody says you were missed, and every story waits for you.

## A chapter: `say` line by line (a first ! ~ > means cheers, giggles, points), `note` for the Friends page, `diary` for the day's page.
## With `want` they ask a favour; the next chapter is theirs to tell as soon as it is done. Without one it comes on another day.
const STORY := {
	"Pip": [
		{"say": ["> Know what's at the top of Big Hill?", "Me neither! I mean... I forgot.", "! YOU go down it. On the sled. Then tell me EVERYTHING!"], "want": "sled", "ask": "Sled down Big Hill, then tell Pip", "nag": "Did you go down Big Hill yet? No hurry! ...Did you?",
			"note": "Wants to know everything about Big Hill.", "diary": "Pip asked a lot of questions about Big Hill."},
		{"say": ["! You did it! I watched from behind a tree!", "It said WHOOOSH and you went {v} km/h!", "I could do that. I just don't feel like it. Today."],
			"note": "Could go down Big Hill any time. Just doesn't feel like it.", "diary": "Told Pip about the sled ride. Every single bit of it."},
		{"say": ["Can I tell you something? Don't tell Wren.", "I've never been down Big Hill. Not once.", "My legs go up. Then my tummy says no."],
			"note": "Has never been down Big Hill. (Not for Wren's ears.)", "diary": "Pip told me a secret. I'm not writing it down here."},
		{"say": ["I had an idea in the bath!", "If somebody sat in FRONT, I'd only see their hat.", "~ And you have a hat."], "want": "ride", "ask": "Take Pip down Big Hill on the sled", "nag": "I'll be by the sled! I'm not scared! I'm WAITING!",
			"note": "Had an idea in the bath. Waits by the sled at the top of Big Hill.", "diary": "Pip had an idea in the bath, and I'm in it."},
		{"say": ["! AGAIN! AGAIN! AGAIN!", "I kept my eyes open! ...For the last bit!", "! WREN! I WENT DOWN BIG HILL!"],
			"note": "Went down Big Hill! Hops on behind you now, whenever you meet by the sled.", "diary": "Took Pip down Big Hill. They heard it across the pond."},
	],
	"Bram": [
		{"say": ["Taste this. No, wait. Don't. It's not ready.", "It's my gran's cocoa. I have the recipe and everything.", "It keeps coming out like somebody else's gran's."],
			"note": "Is trying to make Gran's cocoa. Something is missing.", "diary": "Bram is after Gran's cocoa. It isn't there yet."},
		{"say": ["Tried it with cinnamon. Then with more cinnamon.", "I need a second opinion. A seated one.", "Get yourself a mug. I'll keep a log warm."], "want": "mug", "ask": "Fetch a cocoa and sit by the fire with Bram", "nag": "The hut has the mugs. The fire has me.",
			"note": "Needs a second opinion on the cocoa. Waits by the fire.", "diary": "Bram asked for a second opinion. A seated one."},
		{"say": ["Well?", "...It's good? It's GOOD?", "It's the same as yesterday's. I changed nothing.", "Huh."],
			"note": "The cocoa came out right. Bram has no idea why.", "diary": "Had cocoa with Bram. It came out right, and nobody knows why."},
		{"say": ["I found it. It was on the recipe card all along.", "'Milk, cocoa, a pinch of salt. Serves two.'", "I'd only ever been making it for one.", "~ So. There's always one for you now."],
			"note": "Gran's recipe says: serves two. Passes you a mug when you both sit by the fire.", "diary": "The secret of Gran's cocoa: serves two."},
	],
	"Wren": [
		{"say": ["> See the bell? My sister rang it from the big pine.", "With a SNOWBALL. One throw. She never shuts up about it.", "You try! From anywhere. I want to see your arm."], "want": "ding", "ask": "Ring the bell with a snowball, then find Wren", "nag": "The bell! With a snowball! From anywhere! Go on!",
			"note": "Has a sister who once rang the bell from the big pine.", "diary": "Wren wants to see my throwing arm."},
		{"say": ["! HA! Did you hear that? That was YOU!", "I've been trying since the first snow.", "~ I've hit the lamp. I've hit Otis. Twice."],
			"note": "Has been trying to ring the bell since the first snow.", "diary": "Rang the bell for Wren."},
		{"say": ["I practise, you know. When nobody's looking.", "You didn't just see me miss. Right?", "...You did. Fine. But no tips."],
			"note": "Practises by the big pine when nobody is looking.", "diary": "Wren practises when nobody is looking. I'm nobody now."},
		{"say": ["Okay. Today. I can feel it in my elbow.", "Come and stand by the big pine with me.", "Don't say anything. Just be there."], "want": "watch", "ask": "Stand by the big pine with Wren", "nag": "Big pine. Me. You. No tips.",
			"note": "Can feel it in the elbow. Waits by the big pine.", "diary": "Wren can feel it in the elbow."},
		{"say": ["! DID YOU SEE THAT?! TELL ME YOU SAW THAT!", "I'm writing to my sister. Today. In CAPITALS.", "It's easier with somebody there. Don't tell anyone."],
			"note": "Rang the bell from the big pine! It's easier with somebody there.", "diary": "Wren rang the bell from the big pine, and I was there."},
	],
	"Otis": [
		{"say": ["I lose things. It's a sort of talent.", "Eight mittens this winter, all over the hollow.", "If you find one, keep it. Cold hands are worse than lost mittens."],
			"note": "Lost eight mittens and doesn't seem to mind.", "diary": "Otis lost eight mittens and doesn't seem to mind."},
		{"say": ["Nobody loses eight mittens. That's what you're thinking.", "Come and look up with me, some evening.", "When it's dark I'll be lying in the snow behind your cabin."], "want": "sky", "ask": "When it's dark, lie down next to Otis", "nag": "When it's dark. Behind your cabin. Bring your back.",
			"note": "Lies in the snow behind your cabin when it's dark, looking up.", "diary": "Otis asked me to come and look up, some evening."},
		{"say": ["There. It's easier to say things to the sky.", "I don't lose them. I leave them out.", "If I gave you mittens, you'd say 'oh no, I couldn't'.", "But nobody ever feels bad about finding one."],
			"note": "Never lost a mitten. Leaves them out for cold hands.", "diary": "Lay in the snow with Otis. The mittens were never lost."},
		{"say": ["Somebody did it for me once. My first winter here.", "One blue mitten, on a gatepost. Just my size.", "I never found out who. I rather like that."],
			"note": "Once found a blue mitten on a gatepost, just the right size. Never found out who.", "diary": "Otis found a mitten once, too."},
	],
	"Juniper": [
		{"say": ["My first morning here, there was a snowman by my door.", "With a hat, and a carrot. And I didn't know anybody yet.", "I've always wondered who built it."],
			"note": "Found a snowman by the door on the very first morning here. Still wonders who built it.", "diary": "Somebody once built Juniper a snowman, and nobody knows who."},
		{"say": ["I asked everyone about that snowman.", "~ Pip said 'ME!', but Pip says that about everything.", "Wren laughed. Bram gave me cocoa. Otis looked at the sky.", "You're good at listening. Would you try Otis for me?"], "want": "ask", "ask": "Ask Otis about Juniper's snowman", "nag": "Otis might be on the ice. Or looking at a cloud.",
			"note": "Asked me to ask Otis about the snowman.", "diary": "Juniper says I'm good at listening."},
		{"say": ["You've talked to Otis! What did Otis say?"], "choice": [["It was Otis.", "told"], ["I can't say.", "kept"]],
			"told": ["Otis?! ...Otis. Of course it was Otis.", "I won't say a word. I'll just leave something by a door."],
			"kept": ["You know. And you won't tell me.", "Then somebody asked you not to. Good.", "That's how I'd want my secrets kept, too."],
			"note": {"told": "Knows now, and is planning something for Otis's door.", "kept": "Doesn't know, and likes that I can keep a secret."}, "diary": {"told": "Told Juniper who built the snowman.", "kept": "Kept Otis's secret. Juniper didn't mind at all."}},
		{"told": ["I was up before the sun. Go and look by Otis's door.", "It has a hat and everything.", "~ Not a word from Otis. But there are four rounds of footprints about it."],
			"kept": ["I still don't know who built mine.", "> So I built one by the fire. For whoever needs it.", "~ I think that's what it was for, anyway."],
			"note": {"told": "Built a snowman by Otis's door before sunrise.", "kept": "Built a snowman by the fire, for whoever needs it."}, "diary": {"told": "There's a new snowman by Otis's door.", "kept": "There's a new snowman by the fire. For whoever needs it."}},
	],
}
## What Otis says when you ask for Juniper.
const ASKED := ["A snowman? By Juniper's door?", "It had a good hat, that one. I nearly kept it.", "...Ah. You don't have to say anything about that."]

## What they are like, until they have told you more.
const ABOUT := {"Juniper": "Always has a seat saved by the fire.", "Bram": "Cocoa first. Then more cocoa.", "Wren": "Fastest packer in the hollow. Ask anyone. Ask Wren.", "Otis": "Looks at clouds. Loses mittens.", "Pip": "Not small. The snow is just tall."}

## Yesterday, in five voices. The keys are things the diary knows; {x} is how often, how far or what.
const MEM := {
	"Juniper": {
		"me": ["You got me {x} yesterday. I found snow in my sock at bedtime.", "{x} yesterday! My hat has forgiven you. I'm still thinking."], "me1": ["That snowball yesterday! I've still got a cold ear."],
		"won": ["We won yesterday! I told Biscuit. He told everyone."], "lost": ["We lost yesterday, and I laughed the whole way home."], "with": ["Yesterday was nice. Even the bits where nobody said anything."],
		"cat": ["{cat} let you pet it yesterday. I'd call that a good reference."], "lap": ["{cat} fell asleep on you yesterday? That's better than a medal."],
		"snowman": ["Your snowman made it through the night. I checked."], "fetch": ["Biscuit slept like a log. All that running yesterday!"], "pets": ["Biscuit came home happy yesterday. You petted him {x}!"],
		"angel": ["Your angel got snowed over in the night. It was a good one."], "bench": ["You found the quiet bench yesterday! I go there when it's loud."], "trinket": ["You found {x}? Keep it somewhere you'll forget. Then you find it twice."],
		"uni": ["{uni} put its nose in my pocket yesterday. There was a biscuit in it. Was."], "santa": ["You saw WHO {x}? ...Have some cocoa. Tell me again, slowly."], "posy": ["I've still got your flower. It's in a mug. It has the good window."],
		"gift:snowman": ["A snowman by your door? How very mysterious."], "gift:lanterns": ["All those lanterns last night. I made a wish for each of us."]},
	"Bram": {
		"me": ["You got me {x} yesterday. My scarf is still drying.", "{x} yesterday. I'm not counting. The scarf is counting."], "me1": ["One snowball yesterday. Right in the cocoa hand."],
		"won": ["We won yesterday. I've told three people. Two were snowmen."], "lost": ["We lost yesterday. The cocoa afterwards was excellent, though."], "with": ["Good sitting about yesterday. Top five."],
		"cat": ["You petted {cat} yesterday. I've been offering cream since autumn. Nothing."], "lap": ["{cat} asleep on your lap yesterday. I hope you didn't have plans."],
		"cocoa": ["You had a proper cocoa yesterday. I noticed. I approve."], "sled": ["{x} km/h on that sled? I'd have spilled everything."], "hiss": ["Somebody threw a snowball in the fire yesterday. It went psssh. I know it was you."],
		"snowman": ["I met your snowman. Good listener."], "bigball": ["That snowball you rolled yesterday. I considered moving in."], "walked": ["You walked {x} km yesterday. I walked to the cocoa. And back!"],
		"rode": ["You went by on {uni} yesterday. Majestic. I waved a spoon."], "santa": ["Somebody in a red hat, {x}? I wouldn't know. He takes two marshmallows. I've heard."], "posy": ["You gave me a flower yesterday. I've put it next to the good ladle."], "bought": ["{x}, from the Lane? Good choice. I only ever get as far as the bakery."],
		"gift:cocoa": ["A warm mug by your door? Couldn't say. Was it hot enough?"]},
	"Wren": {
		"me": ["You got me {x} yesterday. I've been planning ALL NIGHT.", "{x} yesterday! I let you have the first one."], "me1": ["You got me once yesterday. ONCE. Enjoy it."],
		"won": ["You won yesterday. Enjoy it. It's temporary."], "lost": ["We beat you yesterday! I'm being very modest about it!"], "with": ["You stuck around yesterday. Not everyone can keep up."],
		"cat": ["You petted {cat} yesterday?! I'm the FASTEST here and I can't get near {cat}!"],
		"ding": ["You rang the bell with a snowball yesterday. I heard it from HOME."], "bigpine": ["You hit the big pine yesterday. Okay. Okay! Not bad."], "sled": ["{x} km/h down Big Hill yesterday? Did you even steer?"],
		"trees": ["Every pine you met yesterday lost its snow. Respect."], "wall": ["I saw the fort you built yesterday. Good corners."], "walked": ["{x} km on foot yesterday! That's how you get quick."],
		"rode": ["{x} metres on {uni} yesterday! I raced you. You didn't notice. I nearly won."], "santa": ["You saw him {x}? I've been after him for THREE WINTERS!"], "posy": ["Nobody ever gave me a flower before. I'm not saying anything else about it."],
		"gift:fort": ["A fort by your door? Never seen it. Lovely corners, though."]},
	"Otis": {
		"me": ["Snow down my neck {x} yesterday. It felt like being invited.", "{x} yesterday. The last one was beautiful, on its way over."], "me1": ["That snowball yesterday. I watched it all the way in."],
		"won": ["You won yesterday. The clouds looked lovely from down there."], "lost": ["They tell me we won yesterday. I was watching a cloud."], "with": ["Thank you for yesterday. You're good company for a quiet person."],
		"lap": ["{cat} slept on you yesterday. You must be quiet on the inside, too."],
		"skate": ["You skated {x} metres yesterday. The pond was humming all night."], "stars": ["You were looking up last night. Did you see it blink?"], "view": ["You went up Big Hill for the view yesterday. Most people only go up to come down."],
		"bench": ["You found the bench yesterday. It's shy. It must like you."], "angel": ["There was an angel in the snow last night. The moon was using it."], "mittens": ["You found a mitten yesterday. Good. That's where it was going."],
		"uni": ["{uni} stood next to me yesterday and we both looked at the hill. It was enough."], "santa": ["There was somebody {x} yesterday. I didn't look too closely. One shouldn't."], "posy": ["Your flower opened a little more in the night."], "wish": ["I saw a lantern go up. I didn't read the wish. It was a nice one, though."],
		"gift:tracks": ["Something hopped past my window with a parcel. I waved."], "gift:stars": ["All those shooting stars last night. I ran out of wishes and just watched."]},
	"Pip": {
		"me": ["You bonked me {x} yesterday! I told EVERYBODY!", "{x}! You got me {x}! My hat went BOING!"], "me1": ["You bonked me yesterday! Do it again! No, don't! Do!"],
		"won": ["You only won yesterday because I LET you!"], "lost": ["We beat you yesterday! I did a dance about it! Want to see?"], "with": ["We did EVERYTHING yesterday! What are we doing today?"],
		"cat": ["You petted {cat} yesterday! {cat} ran away from ME! I only screamed a LITTLE!"],
		"angel": ["You made an angel yesterday! It had really good feet!"], "snowman": ["Your snowman is taller than me. That's RUDE."], "sled": ["You went {x} km/h yesterday! That's faster than ANYTHING!"],
		"pets": ["You petted Biscuit {x} yesterday! He can't count, but I can!"], "fetch": ["You threw for Biscuit yesterday! He thinks he caught one!"], "hiss": ["You made the fire go PSSSH yesterday! Do it again!"],
		"uni": ["{uni} BREATHED on me yesterday! I'm never washing this ear!"], "rode": ["You RODE {uni}! {x} METRES! You were as tall as a HOUSE!"], "santa": ["I KNEW IT! {x}! I KNEW IT! I KNEW IT! Did he say my NAME?"], "posy": ["I ate the flower! No I didn't! I put it in my HAT!"], "bought": ["You bought {x}?! Can I hold it? Can I hold it with BOTH HANDS?"],
		"gift:heap": ["Did you use my snowballs? Did you? DID YOU?"], "gift:angels": ["A ring of angels? By YOUR door? I don't know ANYTHING about that."]},
}
const WORTH := {"me": 5.0, "me1": 3.5, "won": 6.0, "lost": 6.0, "with": 4.5, "trinket": 5.0, "sled": 4.0, "skate": 4.2, "snowman": 4.2, "pets": 3.2, "walked": 2.2, "ding": 5.0, "bigpine": 4.0, "hiss": 4.7, "trees": 3.0, "angel": 3.8, "stars": 4.8, "view": 4.3, "bench": 4.6, "fetch": 3.3, "wall": 3.6, "bigball": 4.4, "cocoa": 2.4, "mittens": 4.6, "cat": 5.1, "lap": 5.6, "uni": 5.2, "rode": 5.4, "santa": 6.4, "posy": 5.8, "bought": 4.4, "wish": 4.6}
## The best day of a kind, a few days back or more.
const OLD := {"Juniper": ["snowmen", "I still think about day {d}. {x} snowmen! It was like a meeting."], "Bram": ["pets", "Day {d}. You petted Biscuit {x} times. He's never been the same."], "Wren": ["Wren", "Day {d}. You got me {x} times in one day. I have it written down."],
	"Otis": ["skated", "Do you remember day {d}? {x} metres on the ice. The pond does."], "Pip": ["sled", "Remember day {d}? {x} KILOMETRES AN HOUR! I drew a picture!"]}
const CHAT := {
	"Juniper": ["Pip's asleep before the lanterns are lit. Every night. Don't mention it.", "I like it when the snow squeaks.", "Bram pretends not to care who wins. Watch his face.", "Biscuit has picked you, you know. He's fussy.", "Some days I don't do anything at all. It takes practice."],
	"Bram": ["Never trust a cold log.", "Otis told me snow is just rain being careful.", "Wren threw a snowball at me once. Once an hour.", "My plan for today is this. And then more of this.", "Socks. Two pairs. That's all the wisdom I have."],
	"Wren": ["Pip has a better arm than anyone thinks. Don't tell Pip.", "Pack it, don't squash it. That's the trick.", "Otis never dodges. It's really annoying. They just miss.", "I raced Biscuit yesterday. We agreed not to talk about it.", "Left foot forward. THEN throw."],
	"Otis": ["If you stand still long enough, the birds forget about you.", "Bram's cocoa steam goes up like a thought.", "Every snowflake falls just once. They seem fine with it.", "Pip told me a long story yesterday. I think I was in it.", "The ice is thickest where it's quietest."],
	"Pip": ["Juniper says I snore. I DON'T. I'm practising for a bear.", "I can hold my breath for a HUNDRED! Almost!", "Wren lets me be on the team because I'm hard to hit!", "I put snow in Otis's hat. Otis said thank you!", "Did you know Biscuit has FOUR elbows?"],
}
## About the cat: before it has a name of its own, and after.
const CAT := {"Juniper": ["I call the cat {cat}. Nobody else does. Least of all the cat.", "Don't run at the cat. Sit down, and let it be the cat's idea."], "Bram": ["There's a cat about. I call it {cat}. It turned up when I was making some.", "The cat sat with me once. For one whole sip."],
	"Wren": ["That cat outran me. OUTRAN me. So I call it {cat}.", "You can't catch the cat. I've checked. Eleven times."], "Otis": ["The cat only comes once you stop wanting it to. I call it {cat}.", "Four white mittens, that cat. Has never lost one. I don't know how."], "Pip": ["There's a TIGER! It's a SMALL one! But it's a TIGER!", "I sat still for the cat for a whole MINUTE! Then I sneezed."]}
const CAT_NAMED := {"Juniper": ["{cat}. Yes. It goes well with the mittens."], "Bram": ["{cat}, is it? I still say Soup when nobody's listening."], "Wren": ["{cat} still owes me a race."], "Otis": ["I told the cat it's called {cat} now. It already knew."], "Pip": ["{cat} is a tiger's name too, if you say it LOUD!"]}
const CAT_MINE := {"Juniper": ["{cat}. I said it first, you know. I'm being very calm about it."], "Bram": ["Everybody says Soup now. I've never been so proud of a soup."], "Wren": ["Captain! At ease!"], "Otis": ["Dusk came by at dusk. I thought you'd like to know."], "Pip": ["I TOLD everybody it was Tiger! NOW they listen!"]}      # when it is theirs you picked
## What they may say about the cat, with the name in it.
func about_cat(n: String) -> Array:
	var c := G.cat; var l: Array = CAT[n] if c.title == "" else (CAT_MINE[n] if c.title == Cat.CALLS[n] else CAT_NAMED[n]); return l.map(func(q: String) -> String: return q.replace("{cat}", c.called(n)))
## Once their story is told.
const AFTER := {
	"Juniper": ["Thank you for listening. It's rarer than you'd think.", "I walked past the snowman. The hat's still on."], "Bram": ["Serves two. I had it framed.", "There's a mug with your name on it. Well. There's a mug."],
	"Wren": ["My sister wrote back. In capitals.", "Come and stand by the pine again some time. No tips."], "Otis": ["I lost a scarf this morning. Dreadful. Somebody will find it.", "That blue mitten still fits. A bit."], "Pip": ["Let's go down Big Hill! I'll hold your hat!", "I'm going to go down it BACKWARDS! ...When I'm seven."],
}
const PINE_SPOT := Vector2(8.0, -6.3); const SKY_SPOT := Vector2(-3.5, 28.5); const DOORS := {"Otis": [-16.5, 9.5, -2.1]}

var st := {}                     # name -> {i: next chapter, s: rest, open, want or end, day: last heard, v: something to mention}
var choice := ""; var due := false                      # told or kept; a snowman to build before sunrise
var recall := {}; var last := {}; var aired := {}       # today's line about yesterday; the subjects used lately; who has said theirs
var who: Npc; var lines: Array = []; var k := 0; var t := 0.0; var kind := ""; var asking := false
var _bag := {}; var _syl := 0; var _syl_t := 0.0; var _tick := 0.0; var _show := 0; var _show_t := 0.0; var _pour := 0.0; var _hint := false; var _old := -1; var _up := 0.0; var near := {}      # whoever a prompt is about right now
var talker: Player               # which of you is being told all this

func _ready() -> void: process_mode = Node.PROCESS_MODE_PAUSABLE; reset()
func reset() -> void:
	st = {}; choice = ""; due = false; recall = {}; last = {}; aired = {}; _show = 0; stop()
	for n: String in STORY: st[n] = {"i": 0, "s": "rest", "day": 0, "v": 0}
	for n: String in ["Pip", "Bram"]: st[n].s = "open"
func npc(n: String) -> Npc:
	for x: Npc in G.main.npcs: if x.kname == n: return x
	return null
func wants(n: String) -> String: return STORY[n][st[n].i - 1].want if st[n].s == "want" else ""
func finished(n: String) -> bool: return st[n].s == "end"
func heard(n: String) -> int: return st[n].i

# ---------------------------------------------------------------- a new day
## Two more stories go on each morning, up to three at once: first the friend you spent yesterday with, then whoever has waited longest.
## What is open stays open, and the friend you care about goes on even if you never listen to anybody else.
func morning(log: Dictionary) -> void:
	aired = {}; stop(); _show = 0; _old = -1
	var near: Dictionary = log.get("near", {}); var fav := Days._most(near) if not near.is_empty() and near[Days._most(near)] > 45.0 else ""
	var ready: Array = STORY.keys().filter(func(n: String) -> bool: return st[n].s == "rest")
	var tie := Days._shuffled(STORY.keys(), hash([G.days.sow, G.days.n, 5]))
	var rank := func(n: String) -> int: return 0 if n == "Juniper" and due else (1 if n == fav else (2 if st[n].i > 0 and st[n].day == G.days.n - 1 else 3))
	ready.sort_custom(func(a: String, b: String) -> bool: return [rank.call(a), st[a].day, tie.find(a)] < [rank.call(b), st[b].day, tie.find(b)])
	var open := STORY.keys().filter(func(n: String) -> bool: return st[n].s == "open").size()
	var room := clampi(3 - open, 0, 2); if room == 0 and not ready.is_empty() and rank.call(ready[0]) < 3: room = 1
	for n: String in ready.slice(0, room): st[n].s = "open"
	if due and st.Juniper.s == "open": _gift_snowman()
	remember(log)

## Pick one true thing about yesterday for each friend: what concerns them first, never the same subject from two mouths, nor twice running.
func remember(log: Dictionary) -> void:
	for n: String in MEM: if not recall.has(n): last[n] = [""] + last.get(n, []).slice(0, 1)
	recall = {}; var all: Array = []; var r := RandomNumberGenerator.new(); r.seed = hash([G.days.sow, G.days.n, 11])
	for n: String in MEM:
		var f := facts(log, n)
		for key: String in f:
			if MEM[n].has(key) and (last.get(n, []).is_empty() or last[n][0] != key): all.append([WORTH.get(key, 9.0) + r.randf() * 0.8 - (4.0 if key in last.get(n, []) else 0.0), n, key, f[key]])
	all.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var used := {}
	for q: Array in all:
		var key: String = q[2]; if recall.has(q[1]) or used.get(key, 0) >= (2 if key in ["won", "lost"] else (5 if key.begins_with("me") else 1)): continue
		used[key] = int(used.get(key, 0)) + 1; var v: Array = MEM[q[1]][key]; var line: String = v[r.randi() % v.size()]
		recall[q[1]] = _cap(line.replace("{x}", str(q[3])).replace("{cat}", G.cat.called(q[1])).replace("{uni}", G.uni.called())); last[q[1]] = ([key] + last.get(q[1], [])).slice(0, 2)
static func _times(x: float) -> String:
	var n := roundi(x); return "twice" if n == 2 else ("%s times" % (["", "", "", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"][n] if n < 13 else str(n)))
static func _cap(s: String) -> String: return s.substr(0, 1).to_upper() + s.substr(1)

## What the diary knows about a day, seen by one friend: {subject: number or thing}.
static func facts(log: Dictionary, n: String) -> Dictionary:
	var o := {}; var did: Dictionary = log.get("did", {}); var by: float = log.get("by", {}).get(n, 0.0)
	if by >= 1.5: o.me = _times(by)
	elif by >= 1.0: o.me1 = 1
	if log.has("fight") and not log.get("mixed", false): var f: Array = log.fight; if f[0] != f[1]: o["won" if f[0] > f[1] else "lost"] = 1
	var near: Dictionary = log.get("near", {}); if near.get(n, 0.0) > 90.0 and Days._most(near) == n: o.with = 1
	if log.get("sled", 0.0) > 8.0: o.sled = roundi(log.sled * 3.6)
	if log.get("skated", 0.0) > 150.0: o.skate = roundi(log.skated)
	if log.get("walked", 0.0) > 1500.0: o.walked = "%.1f" % (log.walked / 1000.0)
	if log.get("snowmen", 0.0) > 0.0: o.snowman = roundi(log.snowmen)
	if log.get("pets", 0.0) >= 1.5: o.pets = _times(log.pets)
	if log.has("trinket"): o.trinket = log.trinket
	if log.get("rode", 0.0) > 100.0: o.rode = roundi(log.rode)
	if log.has("santa"): o.santa = (log.santa as String).get_slice(".", 0)
	if log.get("posy", "") == n: o.posy = 1
	if log.has("bought"): o.bought = "the " + (log.bought as String).to_lower() if not (log.bought as String).begins_with("A ") else (log.bought as String).to_lower()
	if log.has("wish"): o.wish = 1
	if log.has("gift"): o["gift:" + str(log.gift)] = 1
	for q: Array in [["ding", 1], ["bigpine", 1], ["hiss", 1], ["trees", 5], ["angel", 1], ["stars", 1], ["view", 1], ["bench", 1], ["fetch", 2], ["wall", 3], ["bigball", 1], ["cocoa", 1], ["mittens", 1], ["cat", 1], ["lap", 1], ["uni", 1]]: if int(did.get(q[0], 0)) >= q[1]: o[q[0]] = int(did[q[0]])
	return o

## The first hello of the day: yesterday if there is something to say about it, the weather if not.
func hello(n: String) -> String:
	if recall.has(n) and not aired.has(n): aired[n] = true; return recall[n]
	return ""

# ---------------------------------------------------------------- talking
func ready(n: Npc) -> bool: return st[n.kname].s == "open" or (n.kname == "Otis" and wants("Juniper") == "ask")
func fresh(n: Npc) -> bool: return ready(n) or (recall.has(n.kname) and not aired.has(n.kname))
## Waiting for you somewhere, and already there.
func posted(n: Npc) -> bool: return wants(n.kname) in ["ride", "watch", "sky", "mug"] and n.act == "post" and (n.mode in ["sit", "angel"] or G.flat(n.position - n.goal).length() < 2.0)
func can_talk(n: Npc) -> bool: return (who == null or talker == G.player or not more() and not asking and n != who) and (n != who or not more() and not asking and _up > 1.3) and not n.in_fight and n.stun <= 0.0 and n.plop <= 0.0 and n.rascal <= 0.0 and n.mode != "sled" and _show == 0
## Whoever you are standing by and looking at.
func close_by(only_fresh := false) -> Npc:
	var p := G.player; var o: Npc = null; var best := 2.1 if p.mode != "sit" else 6.5
	for n: Npc in G.main.npcs:
		if not can_talk(n) or only_fresh and not fresh(n): continue
		var d := G.flat(n.position - p.position); var l := d.length()
		if l < best and (l < 0.9 or p.mode == "sit" or d.normalized().dot(G.fwd(p.cam_yaw)) > 0.45): best = l; o = n
	return o

func talk(n: Npc) -> void:
	var s: Dictionary = st[n.kname]; who = n; talker = G.player; k = -1; asking = false; n.wave = 0.0; n.stuck = 0.0; n.hello = 45.0; n.hail(); G.player.swing_to(n)
	if n.kname == "Otis" and wants("Juniper") == "ask": kind = "asked"; lines = ASKED.duplicate()
	elif s.s == "open":
		kind = "story"; var c: Dictionary = STORY[n.kname][s.i]; lines = (c.get("say", c.get(choice, [])) as Array).duplicate()
	elif hello_waits(n.kname): kind = "chat"; lines = [hello(n.kname)]
	elif s.s == "want" and not aired.has(n.kname + "?"): kind = "chat"; aired[n.kname + "?"] = true; lines = [STORY[n.kname][s.i - 1].nag]
	else: kind = "chat"; lines = [_chat(n)]
	next()
func hello_waits(n: String) -> bool: return recall.has(n) and not aired.has(n)

func next() -> void:
	k += 1; _up = 0.0
	if who == null or k >= lines.size(): stop(); return
	var s: String = lines[k]; var mood := s.substr(0, 1) if s.substr(1, 1) == " " and s.substr(0, 1) in "!~>" else ""
	if mood != "": s = s.substr(2)
	s = s.replace("{v}", str(st[who.kname].v)); t = stay(s)
	who.say(s, t + 0.4); Said.keep(who.kname, s); _syl = clampi(s.length() / 6, 2, 9); _syl_t = 0.0
	match mood:
		"!":
			if who.mode == "free": who.cheer = 1.3
			else: who.wave = 1.2
		"~": who.giggle = 1.3
		">": if who.mode == "free": who.act_out("point")
	if k == lines.size() - 1: _told()
func more() -> bool: return who != null and k < lines.size() - 1
## How long a line stays: time to look up, and then a comfortable 130 words a minute. In the settings: as it was up to 3.6, this, longer, or until you press on.
static func stay(s: String) -> float:
	var quick := 1.9 + s.length() * 0.058; var calm := maxf(quick, 1.2 + s.split(" ", false).size() * 60.0 / 130.0); return [quick, calm, calm * 1.8, calm * 1.8][clampi(int(G.cfg.talk), 0, 3)]
func _linger() -> void: if G.ui.bubbles.has(who): G.ui.bubbles[who].t = maxf(G.ui.bubbles[who].t, 1.0)
func waits() -> bool: return who != null and int(G.cfg.talk) == 3
func stop() -> void:
	if waits() and G.ui and G.ui.bubbles.has(who): G.ui.bubbles[who].t = minf(G.ui.bubbles[who].t, 0.5)
	who = null; talker = null; lines = []; k = 0; asking = false; kind = ""

## The last line is out: that is when it counts.
func _told() -> void:
	var n := who.kname; var s: Dictionary = st[n]
	match kind:
		"asked": kind = "chat"; favour("Juniper")
		"story":
			var c: Dictionary = STORY[n][s.i]
			if c.has("choice") and not asking: asking = true; return
			_heard(n, c)
func _heard(n: String, c: Dictionary) -> void:
	var s: Dictionary = st[n]; kind = "chat"; s.i += 1; s.day = G.days.n; s.s = "want" if c.has("want") else ("rest" if s.i < STORY[n].size() else "end")
	G.days.note(_by_choice(c.diary)); G.sfx.ui("point", -10.0, 0.8); G.ui.refresh_list(); G.main.save_game()
	if c.has("want"): var x := npc(n); x.act_t = minf(x.act_t, 2.5)
	if n == "Otis" and s.i == 3: G.days.shoot()
func _by_choice(x: Variant) -> String: return x if x is String else x.get(choice, x.kept)

## Juniper's question. Both answers are kind ones.
func options() -> Array: return STORY.Juniper[2].choice if asking else []
func answer(i: int) -> void:
	if not asking: return
	var c: Dictionary = STORY.Juniper[2]; choice = c.choice[i][1]; due = true; lines = (c[choice] as Array).duplicate(); k = -1; asking = false; G.sfx.ui("click")
	_heard("Juniper", c); next()

func _chat(n: Npc) -> String:
	var name := n.kname; var o := old(name)
	if o != "" and _old != G.days.n * 10 + G.main.npcs.find(n) and randf() < 0.3: _old = G.days.n * 10 + G.main.npcs.find(n); return o
	if (_bag.get(name, []) as Array).is_empty(): _bag[name] = Days._shuffled(n.lines + CHAT[name] + about_cat(name) + (AFTER[name] + AFTER[name] if finished(name) else []), randi())
	return _bag[name].pop_back()
## You have decided what it is called. One of them may be very pleased.
func cat_named(name: String) -> void:
	_bag = {}; for n: String in recall: if last.get(n, []).slice(0, 1) in [["cat"], ["lap"]]: recall[n] = recall[n].replace(G.cat.called(n), name)      # this morning's lines, too
	for n: String in Cat.CALLS: if Cat.CALLS[n] == name: recall[n] = {"Juniper": "You picked Clover! That was my name for it. I may cry a little.", "Bram": "Soup. You went with Soup. I'm not emotional. It's the steam.", "Wren": "CAPTAIN! You picked MY name! I KNEW it!", "Otis": "You chose Dusk. The cat told me you would.", "Pip": "TIGER! YOU SAID TIGER! IT'S OFFICIAL! IT'S A TIGER!"}[n]; aired.erase(n)
func old(name: String) -> String:
	var q: Array = OLD[name]; var best := 0.0; var day := 0
	for p: Dictionary in G.days.book:
		var l: Dictionary = p.get("log", {}); var v: float = l.get("by", {}).get("Wren", 0.0) if q[0] == "Wren" else float(l.get(q[0], 0.0))
		if v > best and p.n <= G.days.n - 3: best = v; day = p.n
	if best < {"snowmen": 2.0, "pets": 3.0, "Wren": 3.0, "skated": 150.0, "sled": 8.0}[q[0]]: return ""
	return q[1].replace("{d}", str(day)).replace("{x}", str(roundi(best * (3.6 if q[0] == "sled" else 1.0))))

# ---------------------------------------------------------------- favours
## Something happened (the same words the diary uses). Did somebody ask for it?
func happened(what: String) -> void:
	for n: String in st: if wants(n) == what and what in ["sled", "ding"]: st[n].v = roundi(G.days.log.get("sled", 0.0) * 3.6); favour(n)
func favour(n: String) -> void:
	if st[n].s != "want": return
	var w := wants(n); st[n].s = "open"; G.goods.pay("story"); G.sfx.ui("done", -4.0); G.ui.refresh_list(); G.main.save_game(); var x := npc(n)
	if x: x.act_t = minf(x.act_t, 1.0)
	if w in ["sled", "ding", "ask"]: G.ui.toast({"sled": "Pip will want to hear about that.", "ding": "Wren must have heard that!", "ask": "Juniper will want to know. Or won't."}[w], 3.5)
	elif x and G.main.state == "play": who = null; talk(x)

## Where a friend with a reason would rather be. False: whatever they fancy.
func plan(n: Npc) -> bool:
	match wants(n.kname):
		"ride": _post(n, _sled_side(), 30.0); return true
		"watch": _post(n, PINE_SPOT, 30.0); return true
		"mug": return _seat(n)
		"sky": if G.world.night > 0.8: _post(n, SKY_SPOT, 40.0); return true
	if n.kname == "Pip" and finished("Pip") and randf() < 0.22: _post(n, _sled_side(), 25.0); return true
	if n.kname == "Wren" and st.Wren.i >= 2 and wants("Wren") == "" and randf() < 0.28: _post(n, PINE_SPOT, 26.0); n.act = "practice"; return true
	return false
func _sled_side() -> Vector2: return Vector2(World.HILL_TOP.x + 2.4, World.HILL_TOP.y - 0.6)
func _post(n: Npc, q: Vector2, secs: float) -> void: n.act = "post"; n.goal = Vector3(q.x, 0, q.y); n.act_t = secs; n.stuck = 0.0
func _seat(n: Npc) -> bool:
	var taken: Array = G.main.npcs.filter(func(x: Npc) -> bool: return x != n and x.act in ["fire", "post"] and x.seat >= 0).map(func(x: Npc) -> int: return x.seat)
	for i: int in [4, 5, 3, 6, 2, 7, 1, 0]:
		if i < G.world.seats.size() and not i in taken and G.far(G.world.seats[i]) > 0.8: n.seat = i; n.act = "post"; n.goal = G.world.seats[i]; n.act_t = 40.0; return true
	return false
## Nobody walks half the map while you wait: out of sight, they are simply already there.
func _slip(n: Npc) -> void:
	if n.act != "post" or n.mode != "free" or n.position.distance_to(n.goal) < 14.0 or n == who: return
	var to := G.world.at(n.goal.x, n.goal.z)
	if G.far(n.position) > 16.0 and G.far(to) > 16.0 and not G.seen(n.position + Vector3.UP, 60.0) and not G.seen(to + Vector3.UP, 60.0): n.position = to; n.vel = Vector3.ZERO; n.stuck = 0.0

func board(sled: Sled) -> Npc:
	var pip := npc("Pip"); if (wants("Pip") == "ride" or finished("Pip")) and pip.mode == "free" and not pip.in_fight and pip.position.distance_to(sled.position) < 7.0: return pip
	return null
func landed(pip: Npc, drop: float) -> void:
	pip.cheer = 2.5; if drop > 6.0 and wants("Pip") == "ride": favour("Pip")

## A ball thrown by a friend has rung the bell.
func rang(n: Npc) -> void:
	n.cheer = 2.2
	if n.kname == "Wren" and wants("Wren") == "watch" and _show > 0: _show = 0; favour("Wren")

func _process(dt: float) -> void:
	if G.main.state != "play": return
	t -= dt; _pour -= dt; _up += dt
	if who:
		var p := talker; G.be(p)
		var far := who.position.distance_to(p.position)
		if far > 7.5 or p.in_fight or who.in_fight or p.mode in ["sled", "roll", "ride"] or who.rascal > 0.0: stop()
		elif asking and G.ui.bubbles.has(who): G.ui.bubbles[who].t = maxf(G.ui.bubbles[who].t, 1.0)      # the question stays up while you think
		elif waits() and not asking: _linger()      # and so does every line, if you like it that way
		elif t <= 0.0 and not asking: next()
	if _syl > 0 and who: # a little murmur, as long as the line
		_syl_t -= dt; if _syl_t < 0.0: _syl_t = randf_range(0.085, 0.125); _syl -= 1; G.sfx.play("say%d" % (randi() % 6), who.position + Vector3.UP, -7.0, who.look.pitch * randf_range(0.94, 1.07))
	G.be(G.nearest(npc("Wren").position)); _wren(dt); G.home()
	_tick -= dt; if _tick > 0.0: return
	_tick = 0.25
	for n: Npc in G.main.npcs: _slip(n)
	for p in G.players: G.be(p); _with(p)
	G.home()

## What one player is doing that somebody may have asked for.
func _with(p: Player) -> void:
	var bram := npc("Bram"); var otis := npc("Otis")
	if p.mode == "sit" and bram.mode == "sit" and bram.position.distance_to(p.position) < 9.0:
		if wants("Bram") == "mug" and p.mug > 0.0 and p.cozy > 1.5 and who == null: bram.mug = maxf(bram.mug, 20.0); favour("Bram")
		elif finished("Bram") and p.mug <= 0.0 and p.cozy > 1.8 and _pour <= 0.0: _pour = 75.0; p.mug = 90.0; p.warm = 90.0; bram.mug = maxf(bram.mug, 20.0); G.sfx.ui("pickup", -8.0, 0.8); G.ui.toast("Bram passes you a mug. Serves two.", 3.5)
	if wants("Otis") == "sky" and p.mode == "angel" and p._air > 1.6 and G.world.night > 0.8 and otis.position.distance_to(p.position) < 7.0 and who == null and otis.mode in ["free", "angel"] and not otis.in_fight:
		if otis.mode == "free": otis.lie_down()
		else: favour("Otis")
	if not _hint and who == null and p.mode == "free" and G.main._guide == 0 and G.ui._toast < 0.0 and not G.cfg.has("dots"): for n: Npc in G.main.npcs: if ready(n) and n.position.distance_to(p.position) < 9.0 and G.fight.state == "off" and not _hint:
		_hint = true; G.cfg.dots = true; G.main.save_cfg(); G.ui.toast("Three little dots: %s has something to tell you. Go up close." % n.kname, 6.0); break

## Three throws by the big pine: long, short, and then.
func _wren(dt: float) -> void:
	var w := npc("Wren"); var p := G.player
	if _show == 0:
		if wants("Wren") == "watch" and w.act == "post" and w.mode == "free" and not w.in_fight and w.rascal <= 0.0 and G.flat(w.position - w.goal).length() < 0.9 and p.position.distance_to(w.position) < 5.5 and p.mode == "free" and who == null: _show = 1; _show_t = 1.6; w.ammo = 3; w.say("Shh. Watch.", 2.2)
		return
	if w.in_fight or w.rascal > 0.0 or w.position.distance_to(p.position) > 13.0: _show = 0; w.charge = -1.0; return
	w.act_t = 20.0; _show_t -= dt
	if _show_t > 0.0:
		if _show_t < 0.9: w.charge = clampf(1.0 - _show_t / 0.9, 0.0, 1.0)
	else:
		lob(w, [Vector3(0.9, 1.3, 1.4), Vector3(-0.6, -0.95, -0.4), Vector3.ZERO][mini(_show, 3) - 1]); _show += 1; _show_t = 3.4
		if _show <= 3: w.say(["Shh. Watch.", "Too high.", "Too low. Wait."][_show - 1], 2.0)
		elif _show > 4: w.say("Again!", 1.4)
func lob(n: Npc, off: Vector3) -> void:
	n.ammo = maxi(n.ammo, 1); var to := G.world.bell.position + Vector3.DOWN * 0.24 + off
	n.throw_at(Balls.solve(n.hand(), to, 17.5))

## Before sunrise, by a door or by the fire.
func _gift_snowman() -> void:
	due = false; var c := Vector2(2.5, 6.8); var to := Vector2.ZERO
	if choice == "told": var d: Array = DOORS.Otis; var x := G.world._xf(d[0], d[1], d[2]); var q := x * Vector3(2.4, 0, 4.6); c = Vector2(q.x, q.z); var f := x * Vector3(0, 0, 9.0); to = Vector2(f.x, f.z)
	var s := G.days.open_spot(c, 0.8); G.builds.restore([[s.x, s.y, G.yaw_of(Vector3(to.x - s.x, 0, to.y - s.y)), 0.48, 0.37, 0.27]])

# ---------------------------------------------------------------- what you know
func note(n: String) -> String: return ABOUT[n] if st[n].i == 0 else _by_choice(STORY[n][st[n].i - 1].note)
func favours() -> Array:
	var o: Array = []; for n: String in st: if st[n].s == "want": o.append(STORY[n][st[n].i - 1].ask)
	return o

func dump() -> Dictionary: return {"st": st, "choice": choice, "due": due, "recall": recall, "last": last, "aired": aired}
func restore(d: Dictionary) -> void:
	if d.is_empty(): # a game from before 3.3: two of them have something to tell you
		if G.days.n > 1: remember(G.days.book[-1].get("log", {}) if not G.days.book.is_empty() else {})
		return
	for q: String in ["choice", "due", "recall", "last", "aired"]: if d.has(q): set(q, d[q])
	for n: String in d.get("st", {}): if STORY.has(n): var s: Dictionary = d.st[n]; s.i = clampi(int(s.get("i", 0)), 0, STORY[n].size()); if s.i == STORY[n].size(): s.s = "end"
	for n: String in d.get("st", {}): if STORY.has(n): st[n].merge(d.st[n], true); if st[n].s == "want" and (st[n].i == 0 or not STORY[n][st[n].i - 1].has("want")): st[n].s = "open"
