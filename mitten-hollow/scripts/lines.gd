class_name Lines
extends RefCounted
## More of what the five friends say, and when a sentence may be said at all.
## A condition is a word that `Friends._so` knows; "!" turns it round, "" is always.

## Sentences from elsewhere that are not always true.
const ONLY := {
	"I lost a mitten. Then I lost seven more.": "!mitts", "Can Biscuit wear a hat? He should.": "!d_hat", "Look up tonight. Trust me on this one.": "day",
	"Pip's asleep before the lanterns are lit. Every night. Don't mention it.": "day", "I walked past the snowman. The hat's still on.": "man", "I'm going to go down it BACKWARDS! ...When I'm seven.": "!done",
}
const MORE := {
	"Juniper": [["hole", "Somebody has put four seats round a hole in the ice, at the near end of the pond. With rods. I think we're meant to sit."], ["w_rosehip", "There are little lights in the snow between the pines past the pond, over on the far side from Big Hill. They go IN."], ["w_midnight", "Something dark with stars in it stood straight across from Big Hill last night. I blinked."], ["herd", "You've got quite a stable by now. They all look at you when you talk."], ["", "I keep a list of good sounds. Snow off a roof is third."], ["", "If you can't find me, look for smoke and a log."], ["", "I learned everybody's name in one day. Otis took two."], ["", "Two socks on one foot is still two socks. Pip taught me that."],
		["night", "Everybody's windows are on. That's my favourite kind of map."], ["stars", "I walk home under your paper stars now. It takes longer. I like that."], ["roses", "Roses in winter. You've made your door very hard to walk past."], ["uni", "{uni} waits for you every morning. Like a very tall dog."],
		["lane", "Folio on the Lane found me a book about a lamp. I read it twice, for the end."], ["turned", "The snowdrops came up by my door first. I'm trying not to be proud."], ["done", "That evening by the fire. I kept one of the mugs. Don't tell Bram."]],
	"Bram": [["", "My knee says the glass is falling. That's when they bite. My knee has never caught anything."], ["w_frost", "Something pale behind the pond. Between the trees. Didn't want cocoa."], ["w_conker", "Hoof prints to the right of Big Hill. Shiny ones. I followed them, slowly. They don't mind slow."], ["herd", "That many unicorns eat more than you'd think. I've put carrots on the list."], ["", "I've got a spoon for every day. Today's is the dented one."], ["", "People say cocoa isn't a plan. People are wrong."], ["", "My knee says snow. My knee always says snow. It's always right."], ["", "I tried running once. The cocoa didn't like it."],
		["night", "If you can see your breath, you can see where the mug goes."], ["train", "Your train came round empty. I put a marshmallow on."], ["swan", "That ice swan of yours never blinks. Professional."], ["uni", "I offered {uni} cocoa. It looked at me as if I'd said tea."],
		["lane", "Crumb at the bakery says hello. With a bun. Crumb says it with a bun."], ["turned", "The snow's gone softer by my wall. So have I. Don't spread that."], ["done", "I bought more mugs. Just in case there's more of us some day."]],
	"Wren": [["w_honey", "I missed the snowball field by a mile and hit the trees behind it. Something GOLD sneezed."], ["w_conker", "There's one to the right of Big Hill, in the trees. Runs when you run. Yes, I ran."], ["herd", "I raced one of yours. I'm not telling you which. Or who won."], ["", "I can hit that lamp from here. I'm not going to. But I can."], ["", "My sister's faster than me. By one step. I'm working on the step."], ["", "Never throw angry. Throw hungry. Then go and eat."], ["", "If you can hear the snowball, it already missed."],
		["night", "Night rule: in the dark it counts double. I made that up. It's law now."], ["icelamps", "Your ice lanterns make a perfect race track. I hold the record."], ["wheels", "Your pinwheels tell me the wind. I owe them a throw."], ["uni", "{uni} is fast. I'm not saying faster. I'm saying fast."],
		["lane", "Flurry on the Lane sells snow. SNOW. To people who live in it. Genius."], ["turned", "The snow packs better since the light turned. I've got theories."], ["done", "My sister asks about you. I said you're all right. In capitals."]],
	"Otis": [["", "An eel lives in the pond. It came a very long way. There are so few left that everybody leaves them be."], ["", "Some say the moon tells the fish when to eat. Nobody has ever proved it. I like it anyway."], ["hole", "There is a hole in the ice now. I sat by it for a while. Something down there was sitting, too."], ["w_fern", "Past the quiet bench, deeper in, there is something green that is not a tree."], ["w_midnight", "After dark, straight across from Big Hill, one of the shadows breathes."], ["w_frost", "On the far side of the pond the snow looked back at me."], ["herd", "They used to hide. Now they stand about, being looked at. It suits them."], ["", "I've been listening to the icicles. They're nearly in tune."], ["", "There's a cloud I see most weeks. I don't think it knows me."], ["", "I walked the long way round today. It was longer than I remembered. Good."], ["", "If you lie down under the snow, it doesn't fall. You rise."],
		["night", "Pick a star. Nobody else has to know which."], ["birds", "Your robins are arguing about the window. They sound happy."], ["mitts", "I left one on the fence today. Red. It'll suit somebody."], ["uni", "{uni} leaves light where it walks. I try to leave nothing. We both do well."],
		["lane", "Lumen on the Lane never sleeps. We compare notes."], ["turned", "The light stays a little longer every day now. It isn't in a hurry, either."], ["done", "If your blue mitten gets cold, hold somebody's hand with it. That's what it's for."]],
	"Pip": [["hole", "There's a HOLE in the pond! On PURPOSE! With STOOLS!"], ["w_rosehip", "I saw a PINK one! In the big trees past the POND! I ran to TELL it I saw it! It LEFT!"], ["w_fern", "There's a GREEN one behind the quiet bench! It smells like a FOREST! It IS a forest!"], ["w_honey", "Behind the snowball field there's a GOLD one! Wren doesn't believe ME! Do YOU?"], ["herd", "I counted your unicorns! There's LOTS! That's a NUMBER!"], ["", "I'm THREE mittens tall! I measured! With ONE mitten!"], ["", "I found a stick that looks like a SWORD! It looks like a stick, too!"], ["", "I can do a somersault! Watch! ...I did it in my HEAD!"], ["", "Biscuit told me a secret! It was WOOF!"],
		["night", "I'm not tired! My eyes are having a REST! While I'm STANDING!"], ["d_hat", "Biscuit has a HAT! I SAID he should! I SAID so!"], ["train", "I'm the DRIVER of your train! It doesn't know yet!"], ["uni", "I asked {uni} for a ride! It sneezed! That means MAYBE!"],
		["lane", "Cog let me wind up a MOUSE! It went under the shelf! It LIVES there now!"], ["turned", "I found a SNOWDROP! And ANOTHER one! I'm finding ALL of them!"], ["done", "I went down backwards from HIGHER UP! By ONE STEP!"]],
}
## After dark the nights are clear, whatever the day was like.
const DARK := {
	"Juniper": ["Look at the lamps. Somebody lights every one of them.", "I like the hollow best when it's mostly windows."], "Bram": ["Clear night, cold ears. Good trade.", "Dark already. That makes it cocoa time. It was anyway."],
	"Wren": ["You can still throw in the dark. You just have to listen.", "I can see you. You can't see me. That's called skill."], "Otis": ["There they are. All of them. I tried to count once and lost my place.", "The snow keeps a bit of the light for later."],
	"Pip": ["I'm allowed up LATE! It isn't late! It's just DARK!", "Is that a star or a lamp? I'm saying STAR!"]}
const POSY := {
	"Juniper": ["For me? I'm going to press it in my best book.", "Oh! I know just the page for this one.", "You do know I'll be smiling all day now."], "Bram": ["A flower. In winter. ...I've got something in my eye. It's steam.", "That's going on the windowsill. Next to the good ladle.", "I'll need a smaller mug. For the flower."],
	"Wren": ["What's this for? I didn't win anything! ...Thank you.", "It goes in my hat. If anyone laughs, I throw.", "Okay. Fine. It's beautiful. Happy?"], "Otis": ["It smells like a day I'd forgotten.", "I'll walk slowly with it. So it can see things.", "Thank you. We'll sit by the window, the two of us."],
	"Pip": ["A FLOWER! It's the same size as my HEAD!", "For ME? ME me? I'm going to RUN with it!", "I'm calling it GERALD!"]}
## Said to you when somebody else did what was asked. {who} is their name.
const OTHER := {
	"Pip1": ["! {who} did it! I watched from behind a tree!", "It said WHOOOSH and went {v} km/h!", "I could do that. I just don't feel like it. Today."],
	"Wren1": ["! HA! Did you hear that? That was {who}!", "I've been trying since the first snow.", "~ I've hit the lamp. I've hit Otis. Twice."],
	"Juniper2": ["{who} has talked to Otis! What did Otis say?"]}

# ---------------------------------------------------------------- one evening, when all five stories are told
const INVITE := ["Everybody's told their story now. I can tell. They've gone all light.", "Come to the fire when it's dark. Any evening. All of us.", "~ Bram's been doing sums about mugs."]
## Name | what they say. {told}, {kept}, {cat}: only when it is so.
const EVENING := [
	["", "Juniper| There. Now it's a proper fire."], ["", "Bram| The card says 'serves two'. I had to do maths."], ["", "Bram| {m} mugs. The pot held. I've stopped asking why."],
	["", "Wren| My sister wrote again. One line. 'About time.'"], ["", "Wren| ~ I'm framing it."], ["", "Pip| ! I went down BACKWARDS! On the SLED!"], ["", "Pip| ...From the bottom bit. The bottom bit COUNTS!"],
	["told", "Juniper| Somebody built Otis a snowman, too. Nobody here knows who. Right?"], ["told", "Otis| It had a very good hat."], ["kept", "Juniper| I still don't know who built my snowman. I've decided it was winter."], ["kept", "Otis| Winter can be very kind like that."],
	["cat", "Bram| There's a saucer for {cat}, too. I'm not made of stone."], ["", "Juniper| My first morning here, I didn't know anybody. Look at us now."],
	["", "Otis| The sun will stay a minute longer tomorrow. And the day after that."], ["white", "Pip| Is winter OVER?!"], ["white", "Otis| No. It just knows where it's going now."], ["green", "Pip| Is winter coming BACK?!"], ["green", "Otis| Whenever somebody asks for it at bedtime."],
	["", "Otis| > Look at your gatepost in the morning. I wouldn't know anything about it."], ["", "Juniper| Nobody has to go anywhere. Let's sit a bit."]]
const MUGS := ["Six", "Seven", "Eight", "Nine"]
