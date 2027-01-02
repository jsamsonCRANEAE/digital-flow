class_name ShopTalk
extends RefCounted
## What people say in The Full Basket. Every sentence is so at the moment it is said: what is in somebody's basket, what stands on the blackboard, how many
## there are in the room, what you cooked last, and what you had in your own basket the last time they saw you.

## Who they are, when they have not met you yet, and something only they would say.
const FIRST := {
	"Hedda": "I'm Hedda. Don't mind me. I've been choosing since this morning.", "Ansel": "Ansel. If it's on the top shelf, just say so.", "Mo": "I'm Mo. And the one with the small trolley is Tansy.", "Tansy": "I'm Tansy! This is MY trolley!",
	"Ivo": "Ivo. In and out, that's me. Well, in, mostly.", "Linnea": "Linnea. I grow things. The ones that won't grow, I buy here.", "Runa": "Runa. I've got fish. It's everything else I need."}
const OWN := {
	"Hedda": ["Pears or apples. It's not a small question.", "I had a list. I wrote it, and then I left it at home with the cat.", "The bell over the door is a little flat. I like it that way."],
	"Ansel": ["Up there everything is dusty and nobody knows the price.", "I bumped my head on the second beam once. Once.", "People hand me things. I hand them on. It's a good job."],
	"Mo": ["Two hands, one list, one Tansy. It nearly works.", "We come for milk and go home with everything else.", "Tansy counts the beams every time. There are four."],
	"Tansy": ["I can reach the carrots. I can't reach the honey.", "If you say please, Millet gives you a biscuit. I always say please.", "The big trolley squeaks. Mine goes BRRRM."],
	"Ivo": ["I only came for one thing. I've forgotten which.", "You can tell the time by the bread. It's all gone by evening, and then it isn't.", "I take the soup. Always the soup."],
	"Linnea": ["Put your nose in the dill. Go on. Nobody's looking.", "Leeks like the mist, onions don't. People are like that, too.", "I weigh things because I like the needle."],
	"Runa": ["That fish came in on ice this morning. You can tell by the eye.", "Onions, butter, rye. The sea does the rest.", "It's warm in here. Out there it's mostly wet."],
	"Juniper": ["I like it in here when it's snowing out there.", "I always get thyme. Then I smell my mitten all the way home."], "Bram": ["Butter goes in everything. That's not a secret.", "I'd live by that oven, if they let me."], "Wren": ["I'm timing myself. Door to door.", "Race you to the till! No running, Barley says."], "Otis": ["There's juniper in a jar up there. Dried. It still smells of trees.", "I like the sound the scoops make."], "Pip": ["Can you see over the counter? I can if I JUMP.", "The small trolley is the FAST one."],
	"": ["I left a card on the counter: back soon. Somebody will have drawn on it.", "It's nice to stand on this side of a counter for once."]}
## For your own basket, and what they make of it. {x} is what is in it.
const SEES := ["You've got {x}. Good idea.", "Oh, {x}. Where did you find them? No, don't tell me. I like looking.", "{X}! Is that for supper?"]

static func name_of(p: Player) -> String: return p.kname if p.kname != "You" else ""
static func hello(f: Shoppers, s: Shoppers.Shopper) -> String:
	var h := Station.hour(); var w := "Morning" if h >= 5.0 and h < 11.0 else ("Evening" if h >= 17.5 or h < 5.0 else "Hello"); return ["%s, Barley." % w, "%s! Smells good in here." % w, "%s, everybody." % w if f.about().size() > 1 else "%s, Barley. Nice and quiet." % w][(G.days.n + absi(hash(s.n))) % 3]
static func back(s: Shoppers.Shopper) -> String: return ["Hello, %s." % s.n, "There you are, %s." % s.n, "%s! Come in, it's warm." % s.n][(G.days.n + absi(hash(s.n)) / 7) % 3]
static func bye(s: Shoppers.Shopper) -> String: return ["Bye, Barley!", "See you tomorrow, I expect.", "Thank you! Bye!"][(G.days.n + absi(hash(s.n))) % 3]
## Everything one of them could say to you now: [which, sentence].
static func lines(f: Shoppers, s: Shoppers.Shopper, p: Player) -> Array:
	var l := []; var shop := f.shop; var c := shop.carry.cart(p); var met: Dictionary = f.met.get(s.n, {}); var day: int = G.days.n
	if int(met.get("day", day)) < day and str(met.get("saw", "")) != "": l.append(["saw", ["Last time you went home with %s. Were they good?" % Stock.said(met.saw) if _many(met.saw) else "Last time you went home with %s. Was it good?" % Stock.said(met.saw), "I saw you in here before. You had %s in your basket." % Stock.said(met.saw)][day % 2]])
	if shop.last.get("id", "") != "" and Recipes.BOOK.has(shop.last.id): var r: String = Recipes.said(shop.last.id); l.append(["last", "You made %s, didn't you? It gets about, when somebody cooks." % r if int(shop.last.day) == day else "I heard about your %s. I had bread that day." % r])
	if not c.items.is_empty(): var x := Stock.said(c.items[-1].id); l.append(["sees", (SEES[(day + c.items.size()) % SEES.size()] as String).replace("{x}", x).replace("{X}", Friends._cap(x)).replace("find them", "find them" if _many(c.items[-1].id) else "find it")])
	if s.recipe != "" and not s.list.is_empty(): l.append(["list", "I'm making %s. So: %s." % [Recipes.said(s.recipe), _and(s.list.map(func(q: Stock.Spot) -> String: return Stock.said(q.id)))]])
	var w := shop.warm.today; if w.size() > 6: l.append(["soup", "There's %s today. I had a look under the lid." % HotCorner.said(w[4 + day % 2])]); l.append(["pan", "In the pan it's %s. Tomorrow it may be something else." % HotCorner.said(w[6])])
	var t: Array = Stock.SEASON[G.season.now]; l.append(["season", "%s on the table in the middle. That's how I know it's %s." % [Stock.named(t[day % 4]), Season.NAMES[G.season.now]]])
	var n := shop.inside().size() + f.about().size(); if n > 3: l.append(["many", "%s of us in here, and Barley still knows who wanted what." % Friends._cap(Friends._count(n))])
	if G.world.night > 0.5: l.append(["night", "It's dark out. I like a lit window on a street like this."])
	elif G.season.now == Season.WINTER and G.world.air.get("flakes", 0.0) > 0.3: l.append(["snow", "It's snowing. I'll just stand by the kettles for a while."])
	for q: String in OWN.get(s.n, OWN[""]): l.append([q, q])
	return l
static func _many(id: String) -> bool: var n := Stock.named(id); return n.ends_with("s") and not n.begins_with("A ") and id not in ["bread"]
static func _and(l: Array) -> String: return str(l[0]) if l.size() == 1 else ", ".join(l.slice(0, -1)) + " and " + str(l[-1])
## Two of them beside each other: what one says, and what the other says to that.
static func pair(f: Shoppers, a: Shoppers.Shopper, b: Shoppers.Shopper) -> Array:
	var l := []; var x := a.spot.id if a.spot else ""; var w := f.shop.warm.today
	if x != "" and a.recipe != "": l.append(["%s. They're for %s." % [Stock.named(x), Recipes.said(a.recipe)] if _many(x) else "%s. It's for %s." % [Stock.named(x), Recipes.said(a.recipe)], ["Ask me over when it's done.", "With a bit of butter?", "I'd come for that."][(G.days.n + f.count) % 3]])
	if b.recipe != "": l.append(["What are you making?", "%s, if I find everything." % Friends._cap(Recipes.said(b.recipe))])
	if w.size() > 5: l.append(["Have you seen? There's %s." % HotCorner.said(w[4]), "I saw the steam. I'm going there next."] if b.hot != "" else ["Have you seen? There's %s." % HotCorner.said(w[4]), "I had breakfast. I'm being strong."])
	l.append(["How are you, %s?" % b.n, ["Warm. Thank you.", "Well. Hungry, now.", "Better in here than out there."][(G.days.n + f.count * 2) % 3]]); return l[(f.count + G.days.n) % l.size()]
const CANT := ["This one. No. That one.", "They look at you. Both of them.", "All right. Both, then."]
const AFTER := ["After you. I'm still counting.", "You go first. I'm in no hurry.", "Go on, go on. I've only just got here."]
