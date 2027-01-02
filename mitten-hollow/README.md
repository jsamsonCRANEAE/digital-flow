# Mitten Hollow

A cozy snow-day game for Windows. Pack snowballs, start fights with your friends, build snowmen,
sled down Big Hill, skate the pond, sit by the fire with cocoa, and pet Biscuit the dog,
who follows you everywhere and digs for every snowball you throw. There is a cat, too. It does not follow anybody.
Behind the pines is a street of fourteen little shops, in a round stable at the end of it somebody with a horn is waiting for an apple,
now and then a red hat looks round a corner, and if you write to him, he comes himself, with a sleigh, four reindeer and something for everybody. Play alone, or up to four of you on one screen.

The whole hollow is made of small voxels and lit by rays traced through them: sun shadows, light bouncing off
coats and cabins, lamplight, sunbeams and reflections in the ice. Shade is drawn in pixel ink: light hatching on quiet
days, and bold cross-hatching, ink outlines, speed lines and impact stars while a snowball fight lasts. Nobody loses anything here. A bonk just gets you a hatful of snow and a giggle.

## Play

Run the installer, or unpack the zip and start `MittenHollow.exe`. (Unpack first: do not start it from inside the zip.) Windows may show a
blue "Windows protected your PC" box because the files are not signed: choose **More info**, then **Run anyway**.

It wants a graphics card with Vulkan (Direct3D 12 is the fallback). The rays are traced in ordinary shaders, so an RTX card
is not needed. Without either, the game starts with a simpler picture and no rays.

| Setting | What it does |
|---|---|
| Picture | Light (no bounce light or sunbeams), High, Ultra, Extreme. The first start picks one from your kind of graphics card |
| Measure this PC | The camera walks round the hollow for about a minute and a half, then offers the Picture that suits. It writes a short text file about the PC, without your name. Nothing is sent |
| Calm picture | One switch: no shaking, zooming, motion blur, speed lines or boughs, and the ink in snowball fights holds still |
| Motion blur | Off, Soft, Full |
| Ink | Off, Soft, Bold: hatching in the shade, and the inked look of snowball fights |
| Lens and foreground | Pine boughs and big flakes near the lens, and soft focus |
| Twelve words | What makes it look real, one word at a time. See below |
| Keep it smooth | Lowers the drawing size, then the number of rays, when frames take too long, and gives both back when the PC has time again. It never changes your Picture. On by default |
| Match the screen, Frame limit | Vsync on or off; none, 120, 60 or 30 frames a second. 60 or 30 keeps a laptop cool and quiet |
| Music, Sounds, Voices, Wind and fire, Menu | Five volumes. Half way sounds half as loud |
| Friends' words stay | Quick, Comfortable, Long, or Until I press |
| Friends' words show | At the bottom, or Over their heads |

If it still feels slow, choose **Measure this PC**, then set Picture to **Light**. If motion bothers you, switch on **Calm picture**.
Press F3 to see frames a second.

| | Keyboard & mouse | Xbox | PlayStation | Nintendo |
|---|---|---|---|---|
| Walk | WASD | Left stick | Left stick | Left stick |
| Run | Shift | Hold LB, or click the left stick | Hold L1, or click | Hold L, or click |
| Look | Mouse, or I J K L | Right stick | Right stick | Right stick |
| Throw (hold to wind up) | Left click or ; | RT | R2 | ZR |
| Pack snowballs | Right click or R | LT | L2 | ZL |
| In a fight: golden throw | Let go as the ring turns gold | The same | The same | The same |
| In a fight: catch | Right click as it reaches you | LT | L2 | ZL |
| Duck / hop | Ctrl or C / Space | B / A | Circle / Cross | A / B |
| Talk, use, sit, pet, ring the bell | E | X | Square | Y |
| Roll a snowball / set it down | F | Y | Triangle | X |
| Build a snow wall (3 balls) | Q | RB | R1 | R |
| Snow angel / camera (hold: hide everything) | X / H | D-pad down / right | D-pad down / right | D-pad down / right |
| List / pause | Tab / Esc | D-pad up / Menu | D-pad up / Options | D-pad up / + |
| Menus: choose / back | Mouse | A / B | Cross / Circle | A / B |
| Full screen / frame counter | F11 / F3 | In settings | In settings | In settings |

**Change any button** in Settings > Playing > Change buttons. If a button has a job already, the game says so; press it again and the two swap. Only Esc and
Menu stay where they are. The game can be played with the keyboard alone, and every hint names what is printed on your own keyboard.

**Your first minutes** begin up on Big Hill, once, and any button skips it. Then: walk, pet Biscuit, throw, pack, roll. One line at a time, and each stays until you have done it. Guests get a short one of their own.

### Your save

The game saves by itself every minute, when you pause, and whenever something happens. A save is written into a new file and checked before it takes the
place of the old one, so if the power goes out you lose a minute at most. Everything is in `%APPDATA%\Godot\app_userdata\Mitten Hollow`:

| File | What it is |
|---|---|
| `hollow.cfg` | Your save |
| `hollow.before.cfg`, `hollow.morning.cfg` | The one before it, and the start of the day |
| `hollow.damaged-....cfg` | One that could not be read. It is put aside, never deleted |
| `hollow.second-....cfg` | What a second window kept, when the game was open twice |
| `hollow.kept-....cfg` | Your old days, after you started over |

If your save is ever damaged, the game opens the best one that is left and tells you. To go back yourself, close the game, delete `hollow.cfg` and rename one of
the others to `hollow.cfg`.

**Start over:** Settings > Playing > From day one. It asks twice, and your old days are put in a drawer, not thrown away.

### Play together, one to four of you

Everybody plays on the same screen, each with their own controller and their own view.

**On the title screen,** press any button on every controller: each one gets a place on the sofa. Then choose **Go outside**.

**Just join in.** While somebody is playing, press any button on another controller. That logs you in: the screen splits, and you stand outside the cabin
in clothes of your own. **Done?** Switch your controller off. About four seconds after Windows notices, you are logged off and the others get your share of the screen.
Nobody has to stop for either. With a controller on a cable, unplug it, or choose **Go in** on your own page (the pause button).

- A controller that is only connected does nothing until somebody presses a button on it, so one lying on the sofa does not take up a view.
- Playing alone, whatever you pick up is yours: put the keyboard down, take the controller, and it is still you. Another controller logs in once yours is in use.
- Your controller always brings back your own child in your own clothes: a moment later, a while later, with a cable instead of Bluetooth, and tomorrow.
  Two controllers of the same model look alike to the game: if both go off and come back in the other order, they may swap.
- **Everybody has their own menu.** Your pause button opens a page in your own view, with your clothes, your things and the diary, and shops open there too. The others play on.
  Settings, going to bed, ringing the bell and going home are for everybody: the game stops, and everybody is asked. **Stop for everybody** is on your page.
- Somebody went home and left the controller on? Pause, **Stop for everybody**, **Who is playing**, close their view. Any button on it brings them back.
- Everybody hears what is near them.
- If the last controller of all goes quiet, the game waits.

**Or start together.** Choose **Play together** on the title screen or in the pause menu to pick your clothes first:

1. Press any button on each controller. Every press seats one child. One of you can use the keyboard and mouse: press Space. That works in the middle of the game, too.
2. Dress: left and right change the coat, up and down the hat, X (Square) the scarf, Y (Triangle) the hair, LB (L1) the skin. You are called after your coat, and no two coats are ever the same.
3. Press **Menu** (Options) to go outside.

Two of you play side by side or one above the other (RB on the Play together page changes it), three or four in quarters. With three, the
empty quarter holds the list.

- **It is one hollow.** One list, one day, one cat. When somebody goes to bed, everybody does.
- **Snowball fights** can be all of you on one team, or against each other. Your friends fill the teams up, and pairs change from match to match.
  Whoever logs in during a match is in from the next round or wave.
- Everyone's clothes are kept for next time. Playing alone is just as it was.

Each view is a drawing of its own: two views are about one and a half times the work of one, four about four times (measured without a graphics card, so yours
will differ). If it is not smooth, set Picture one step lower; F3 shows frames a second.

**Several controllers over Bluetooth.** How many work at once depends on your PC's Bluetooth radio and the controllers. Xbox controllers are the
ones to watch: Microsoft is reported to recommend only one of them at a time over Bluetooth. For more, use a USB cable or the Xbox Wireless Adapter for
Windows. The game does not mind: Bluetooth, cable, adapter, and keyboard and mouse can all play together.

**No controller left? Use a phone.** Choose **Play together**, then **Use a phone** (LT, or P on the keyboard). Point the phone's camera at the square and tap **Join**: left thumb walks,
right thumb looks, and the buttons are called like those on a controller. The phone and the PC have to be in the same Wi-Fi, and Windows may ask once whether the game may use your
private network. The page comes from the game itself. It can send nothing but "this button is down", and only somebody with the four letters from the square gets in.

**One controller does nothing?** The empty quarter says how many the game sees. **Pause > Controls > One is missing** shows a lamp for each. If yours has none, Windows has not
told the game about it: switch it off and on again close to the PC or use a cable, look at Windows' own list (a button on that page opens it), and close Steam and
other programs for controllers. If it is on that list and still has no lamp, choose **Look in another way** on the same page.

### Snowball fights

Ring the bell and pick a game. A match takes two to four minutes, and one button plays it again.

| Game | How it goes |
|---|---|
| Best of three | Eight bonks (twelve with three or four players) or sixty seconds a round, two rounds win. Level when the time is up? The next bonk decides |
| Guard the snowman | Each side has a snowman, and somebody stands in front of it and catches what flies at it. Bonk them first: the way is clear for five seconds. Knock the snow off theirs and keep yours standing |
| They want our cocoa! | Everybody on one side, alone or together. Snowmen come hopping for your five mugs, wave after wave. One that gets a mug runs for it: hit it and the mug is yours again. After twelve waves comes something worth staying for, and then you can stay up late |

- **Whose side is who?** Mittens stand in an unbroken ring and wear a plain hat band. Snowcaps stand in a ring like a snowflake, with snow on theirs. A rival far away has a small
  mark overhead, and none while ducking. On a shared screen your corner says which side you are on: Blue can be a Mitten.
- **Golden throw.** When your arm is all the way back the ring turns gold for a moment. Let go then, and the ball is faster and knocks a friend over for longer.
- **Catch.** Pale squares close in around the middle of your view when a snowball is about to reach you. Press the packing button as they turn blue. The ball is yours, and thrown back it counts double.
- **Blizzard.** Three bonks in a row (eight against the snowmen) without being hit, and for five seconds you never run out of snow.
- **The middle.** Now and then something comes down on a parachute: a giant snowball, three at once, or hot cocoa for quick feet. Your friends run for it too.
- **Your hands are heard.** Hold the throw button through a bonk or through "3, 2, 1", and your arm winds up again as soon as it can.
- **You can hear it coming.** A snowball on its way flutters, from the side it comes from. A catch, a new wave and a stolen mug each have a sound of their own.
- **Playing alone,** other friends are with you every time: ten line-ups.
- **Everybody fights like themselves.** Wren hides and aims, Pip never sits still, Otis is hard to hit and likes to catch, Bram goes for the big ones, Juniper just throws well.
- **Keep it close** makes the friends on the side that is behind aim a little better, and those in front a little worse. It never touches your own throws. You can switch it off where you pick the game.
- At the end everybody gets a prize for what they were best at. The numbers are real.

### Stars for mischief

Snowballs at people who are not in a snowball fight are remembered. Five stars above your own snowballs show how things stand, for each player separately.

| Stars | Snowballs | What happens |
|---|---|---|
| 1 | 1 | Whoever it was throws back |
| 2 | 2 | A friend helps them |
| 3 | 4 | Everybody close by is after you |
| 4 | 6 | All five friends. Santa has heard about it |
| 5 | 9 | The whole village and Santa. You wake up in your bed, and nothing is missing |

- **Say sorry:** go up to whoever you hit and press E (X). What you did to them is forgotten at once.
- **Or leave it at that:** a star goes out after 25 seconds of good behaviour.
- It does not count in snowball fights, in the first lesson, during Santa's visit, or between players.
- **Settings > Playing > Stars for mischief** turns it off.

### Bluetooth controllers

Pair the controller with Windows once; after that the game finds it by itself, also while it is running.

1. Put the controller in pairing mode. **Xbox:** switch it on, then hold the small pair button on top for about three seconds, until the
   Xbox button flashes fast. **PlayStation 5 / 4:** hold Create (PS4: Share) and the PS button until the light bar flashes. Others: see their manual.
2. In Windows, open **Settings > Bluetooth & devices > Add device > Bluetooth** and pick the controller.
3. Start the game. The title screen says "Controller ready", and prompts show your controller's own button names.

If the controller falls asleep or its battery runs out, the game pauses until you switch it back on. You can change between controller and
mouse at any time. In Settings > Playing: Look speed, Controller rumble (Off, Soft, Full), and Controller names if the ones shown are wrong.

Finish all nine things on the first list for a small surprise.

### Twelve words

"Make it look real" says almost nothing. These twelve terms say exactly what to build, and the hollow now has all of them, in voxels:
procedural noise, normal mapping, roughness, ambient occlusion, soft shadows, subsurface scattering, planar reflection, water caustics,
Fresnel rim light, volumetric fog, emissive bloom and ACES film tone. (The list comes from a reel by ali.builds.things.)

Open **Settings > Twelve words**. Each one shows its own spot in the hollow with a line across it: without on the left, with on the right.
Switch off any you don't like. The last two change the whole picture, so they come and go instead. Light, High and the simple renderer leave some out.

Good places to look: the pond from close by (stones, sleepy fish, and your friends upside down), banners and pines against a low sun,
the brass bell, and the mist before sunrise.

### Lantern Lane

Small shops in a street behind the pines, a short walk east of the green: a grocer, a bakery, hats, coats, sweets, coloured snowballs, things for the animals, sled paint, music boxes,
toys, things for the house, a flower cart and a book cart. Every shop has a keeper, and none of them is a person.

- **Pine cones are the money.** Ten lie under the pines each morning, and nearly everything you like doing in the snow is worth a few.
- **What you buy, you keep,** apart from what you eat and four small things that are meant to be used up: a sky lantern, fire salts, petals, and a flower for a friend. Clothes go to the wardrobe, decorations go up in the hollow, and **Your things** in the pause menu switches them on and off.
- **Nothing is ever sold out,** no price goes up, and nothing is for today only. Everything can be earned by playing. There is no real money in this game.
- In a group you share one purse.

### The Full Basket

The grocer's at the end of the Lane. **E (X)** at the door takes you in, **F (Y)** asks at the counter in the window instead.

| In the shop | Keyboard & mouse | Xbox |
|---|---|---|
| Take what you look at; ask, pay, sit | E | X |
| Put one back; weigh; the other thing the button says | F | Y |
| A higher or a lower shelf | Look up or down | Right stick |

- **A basket or a trolley** stands by the door. You can also carry three things in your arms, and when you take a fourth, Barley hands you a basket.
- **The list** from the cook book is in the corner, with an arrow over everything on it. In a basket it is not yours yet; once you have paid, it lies on your shelf at home, whatever happens on the way.
- **The warm corner** is on the left. Order from Millet, and sit down with it: here, by the fire, at home. What you don't eat today stays warm.
- **Customers** have errands of their own. Stand in front of somebody and press E (X) to talk.
- **Biscuit and the small ones** wait on the mat.
- What is real, what is worked out and what is only our reading: [docs/grocer.md](docs/grocer.md).

### Silver & Light

The film shop on Lantern Lane. On your first visit Glint, the magpie, gives you a Kodak Instamatic 100 and a roll of Kodak Gold 200 that never runs out.

| With a camera | Keyboard & mouse | Xbox |
|---|---|---|
| Raise it, put it down | H | D-pad right |
| Take the picture | Left click, or ; | RT |
| Hold the focus while you turn | Right click, or R | LT |
| Open / close the lens | Shift / Q | LB / RB |
| Another film | F | Y |
| Another camera | E | X |
| Hide everything on the screen (playing alone) | Keep H down | Keep D-pad right down |

- **Six cameras to earn:** ask Glint what kind of pictures the shop would like. Everybody on the sofa works on the same list.
- **Open** the lens (a small f-number), and only one thing is sharp. **Close** it, and everything is. What is in front of the lens decides what it focuses on.
- **Film** changes colour, contrast and grain. Tri-X is black and white, Velvia loves evening skies, CineStill gives every lamp a red glow. They cost pine cones once.
- **Pictures** go to your Pictures folder, under *Mitten Hollow*, up to 1620 dots wide (fewer with Picture on Light or High), and into the album (pause menu, or the bookcase at home). Ten of them fit on the wall over the bookcase.
- The lenses are calculated from the real ones. [docs/cameras.md](docs/cameras.md) says what comes from a source, what is arithmetic, and what is only our reading.

### Grandfather Hill

The mountain stands in the north-east, behind the snowball arena. The lift starts in the yard at its foot.

- **Up:** E (X) at the lift. Four fit on a chair. Look round with the right stick, or press E (X) again to doze off until the top.
- **Down:** F (Y) changes what you ride on: sled, snowboard, skis. E (X) puts it on. Steer with the left stick, forward is fast, back or B (Ctrl) brakes.
- **The Long Way Down:** E (X) at the gate starts a run for everybody who is up there. Between the flags you get faster. Your best time is kept for each of you and for each kind.
- **Stuck between the pines?** E (X) puts you back on the run.
- Animals don't take the lift. They wait for you at the bottom.

| Tricks | Xbox | Keyboard & mouse |
|---|---|---|
| Hop, or go off a ramp high | Hold A, let go (on a ramp: just hold) | Space |
| Spin / flip, in the air | Left stick left, right / forward, back | A, D / W, S |
| Grabs, in the air. Two at once are another one | RT, LT, X, Y | Left click, right click, E, F |
| Butter, on the snow (board and skis) | Hold LT. Stick forward: nose, back: tail, left and right: turn | Right click with W, S, A, D |

A flip or a spin starts when you push the stick in the air, or when you lean before you hop. Leaning forward to go fast does not turn you over, and a light push to the side only steers. Let go of the stick before the snow comes, and you land straight.

### Fishing, through the ice and from the quay

There is a camp on the pond: four seats round a lantern, and a wooden fish on a post so that you find it. Sit down with E (X).

**Real** is how it is done: drill, skim the slush, let the bait sink, feel the bottom, lift a little and wait, strike, and then see who is stronger. Lines can break and fish can get away, and all it costs is a minute:
hooks and line never run out. Otis comes over and tells you one thing at a time.

| Real | Keyboard & mouse | Xbox |
|---|---|---|
| The rod: lift, lower, to the side | S, W, A, D | Left stick back, forward, left, right |
| Wind in / let line out | Left click / right click | RT / LT |
| Strike | E, or lift quickly | X, or flick the stick back |
| Drag looser / tighter | Shift / Q | LB / RB |
| Tackle and the fish book, while nothing is in the water | F | Y |

**Calm** is one button and one stick. The game sees to drag, strike and depth, the line holds, and the fish always comes. Each of you chooses for yourself, on the tackle page, so a grown-up and a child can sit side by side.

**In the harbour** you stand, and throw. Look where it should go and hold the left button (RT): the rod goes back, comes over, and you let go as it passes your ear. Too early and it goes up like a lark, too late and it slaps the water.
Then count while it sinks, wind, and stop now and then. When somebody jumps, rod down. There are 14 places, on the quay, the mole, the pier and the rocks, and four things to put on the line: a spoon, two floats, and a lead for the bottom.

- **Who bites** depends on the hour, the depth, what is on your hook, and how still you hold it. Somebody you have not met yet never lets you wait long.
- **Let it swim, or keep it for dinner.** What you keep goes on ice, in the box on your back; eight fit. Small ones, rare ones and invented ones always go home. Nobody fishes for the eel: there are too few left.
- **The fish book** has a drawing of everybody you have met, in pencil, ink or watercolour. It belongs to the whole sofa.
- Which numbers are real, which are worked out and which are our guess: [docs/fishing.md](docs/fishing.md).

### Your home

The cabin with the mailbox is yours. E (X on an Xbox controller) at the door takes you in, and the same button at the door takes you out.

- **Sit down, lie down.** The couch has room for four, or for one lying down. There is an armchair by the fire, a seat in the window, four chairs at the table, a pouf, a beanbag, and two beds in the loft, with room for two each. Hop gets you up again.
- **Things to do:** put a log on, make cocoa in the kitchen, take a cookie, dim the lamps. None of it has to be done.
- **Sleep** in the loft or from outside with F (Y). If you went to bed upstairs, you wake up there.
- **Playing together** you can be in different places: two on the couch, two out on the ice.

### The television

Sit on the couch or stand in front of it, and press E (X). Fireplace, Fish, Night train and Snowfall are built in and need nothing.

**YouTube**, **YouTube Kids** and **Spotify** are the real websites. The game opens them in Edge, Chrome or Brave on your PC, out of sight, and shows the picture on the TV. So they need the internet, and what is on them is theirs: videos, ads, rules, and which countries they work in. The game goes online for this only when you choose one of the two. The browser has a drawer of its own (`tv` in the folder of your save), so it does not touch your own tabs or bookmarks. Turning the TV off closes it.

**To sign in,** choose *Sign in, with the keyboard* on the TV's page. The browser's window comes to the front, you sign in there, and it goes back by itself. The game never sees a password. If the window does not show, it is one Alt + Tab away. Spotify keeps playing while you are out in the snow; the button to pause it is in the pause menu.

If a video stops for no reason, look into `tv_log.txt` in the folder of your save. It says how far the video got and what the browser reported, without titles or searches.

| With the remote | Keyboard & mouse | Xbox |
|---|---|---|
| Move the pointer | Mouse, or WASD | Left stick |
| Press what it points at | Left click, or Space | A |
| Back | Ctrl or C | B |
| Up and down the page | Mouse wheel, or I and K | Right stick |
| Play or pause | E | X |
| Search, with letters on the screen | F | Y |
| Whole screen | Right click, or R | RT |
| Sound off and on | | LT |
| Ten seconds back / on, or the song before / after | Q for on | LB / RB |
| Put the remote down | Esc | Menu |

### Cooking, and supper

**E (X)** by the campfire, or **F (Y)** at the stove in your kitchen (E is for the cocoa there), opens the cook book. Choose a dish. What is missing goes onto a list, and the grocer on Lantern Lane has all of it, also if you have no cones left.

- **One button does it:** peel, cut, stir, turn. Keep it down, and it goes on by itself. With the stick you stir, lift the pan, hang the grate higher, or hold your own stick nearer to the embers. Hop steps back.
- **Up to four of you** cook the same dish. Each gets the next thing nobody is doing, and where there is none, you help.
- **Look at the food, not at a clock:** it dries, hisses, turns golden, then brown, then black. The button says when a fish comes apart in flakes.
- **Nothing is lost.** Step back, go to bed or close the game: it stands there until somebody goes on.
- **Ten dishes** are in the book from the beginning. The others come from old cards in the kitchen drawer, and from whoever brings something to supper.
- **Ring for supper** at the iron triangle beside the fire once something is cooked. Take plates from the end of the table and give them to people. Each has something they love and some have something they never eat: listen, and the book keeps it.

### Somebody small

Paws & Whiskers on Lantern Lane is looking for homes for a bunny, a fox cub, a penguin, a hedgehog, a duckling and a red panda. They cost pine cones once, and nothing after that: they are never hungry and never sad.

- **E (X)** close to one pets it. **F (Y)** asks it to stay at home, or to come along.
- **Along** means in a row behind you, through the door and back out. **At home** means by the fire, in the baskets, on the window seat, or wherever you are sitting.
- **The others can do it, too.** Biscuit stays in if you ask him. So does the cat, once it trusts you. The unicorn and the dragon wait in the yard.

### The unicorn

It lives in the round stable at the end of the lane. Hold out a star apple (E, or X on an Xbox controller). It comes home with you after that, follows whoever it likes, and waits outside your door in the morning.

- **A name:** your friends have five ideas, and there are three more. You can change it on the Friends page.
- **At its nose** you pet it, **at its side** you climb on. Run gallops, hop leaps, and you can throw snowballs from up there. E lets you down.
- One at a time. It does not go to snowball fights.

### Unicorns in the woods

Six more of them live among the pines, each in a part of the woods of its own. One or two are about on any day. They are rare, and they are shy.

- **Finding one:** little hooves of light lead from the open snow into the trees. Your friends say where somebody has been seen, and only if it is so today.
- **Coming close:** they hear you when you run, ride or fly, and trot off behind other trees nearby. Walk, and hold out your mitten (E, or X).
- **After that** it walks with you for the day, and from the next day on it lives in the meadow near the Lane. Everybody can ride one, all at the same time.
- Whoever is not about today is about again soon. One of them only comes out after dark, and one waits until the other five are home.

### The dragon

There is smoke on top of Big Hill, and no chimney. Warm the egg with your mittens (E, or X).

- **Climb on at its side.** Hold hop to fly up, duck to come down, run to go fast, and steer like walking. Let go, and it keeps its height. E (X) brings it down by itself, and E again lets you off.
- **Two fit on its back.** The one in front steers. If they go in, the other has the reins.
- **The button that packs snowballs** makes it breathe warm sparks. They warm mittens and light up the campfire, and burn nothing.
- **At its nose** you pet it and give it a name. It follows whoever it likes. Snowball fights are on foot.

### Santa comes to town

The flag on your mailbox is up: somebody has written to you. That happens on your first day, once half of the list is done, or right away if you have played before.

- **Ask him over** at the mailbox (E, or X on an Xbox controller). It gets dark, you hear bells, and he lands on the green. If you never read the letter, he comes by himself on one of the next evenings, the first time.
- **A present for each of you,** and something for everybody else. The first four are things no shop has. After that it is something from Lantern Lane that you don't have yet, and if you have everything, pine cones and a flower.
- **Ride along:** climb in at the sleigh, up to four of you, and say when. Over each of the eight houses a ring appears round the chimney. When it turns golden and the button says **Now!**, let a parcel go (E or left click, X or RT). Early or late, it lands on the doorstep, and he looks after the houses you leave out. You can go round as often as you like.
- **Goodbye:** he stays until you wave him off or go to bed. There is a hole in his sack.
- **He comes once a day at most,** on any day of the year, whenever you write. Nothing is lost if you don't.

### Somebody else

You did not see anybody. There was no red hat behind the bakery, and nobody put a finger to his lips. The parcel was there before.

### The cat

Somewhere in the hollow lives a cat with four white mittens. It suns itself on porches, on the cocoa hut's counter and on the logs by the fire.

- **Don't run at it.** It leaves. Stand still nearby instead: it looks at you, blinks slowly, and comes over when it feels like it.
- **Hold out a mitten** (E, or X on an Xbox controller) once it is at your feet.
- **Sit by the fire** after that, and one day it falls asleep on your lap, purring. It stays for as long as you sit.
- **Its name is up to you.** Your friends each call it something else, until you decide. You can change it on the Friends page.

Trust only ever grows. Nothing you do loses it, and no snowball ever hits the cat.

### Friends who remember

Juniper, Bram, Wren, Otis and Pip listen now. Walk up to one of them and press E (X on an Xbox controller).

- **Talks you can see:** the view comes round to their face while they tell you something. Look round or walk off, and it is yours again.
- **Yesterday:** they mention things you really did the day before: a fight, a fast sled ride, a snowball you caught. They speak to each of you about your own day, and what
  nobody saw is not said. The same sentence rests for two weeks.
- **Take your time:** their words stay as long as you like (Settings > Playing), and **What they said** in the diary shows the last lines again.
- **Five stories:** three little dots over a friend mean that friend has something to tell you. Each story comes in a few parts, usually on
  different days, and some parts ask you to do something together. Red dots: that friend is waiting for you there.
- **The Friends page** in the diary keeps what they have told you and what they asked for. Favours are also in blue under your list.

A story never runs out and nobody minds how long you take. One of them asks you to choose, and both answers are good ones. When all five have told theirs,
Juniper has something to ask.

### Tomorrow

Your cabin is the one with the red mailbox. Go to bed there whenever you like: the snow covers every footprint, and you wake to a new day.

- **Weather:** soft snow, bright and still, big fat flakes, frosty mist, wind, and later on one more. Bedtime tells you what tomorrow brings.
- **A short list:** five ideas a day. Any three make a good day, and nothing happens if you do none.
- **A small surprise:** when the flag on your mailbox is up, somebody left something nearby. Some surprises only come after dark.
- **The diary:** one page a day, in the pause menu.

Night falls twenty to twenty-five minutes after breakfast, and then waits for you. Nothing expires, no days are counted against you, and a surprise you
did not find comes back another day. Your snowmen stay (the twelve newest); small snow walls melt overnight.

### The seasons

It stays winter for as long as you like. When you would rather have something else, ask for it at bedtime: spring, summer or autumn.

- **In the morning it walks out of your door** and across the whole hollow, faster and faster. You can stand there and watch the snow go, or run along. It waits for you if you are still indoors.
- **Spring** is the first thaw: the last snow lies in the shade behind the houses, flowers stand between, the roofs turn green, and it drips from the eaves. The pond is still frozen.
- **Summer:** poppies and cornflowers, lily pads, and a pond you can paddle in. The evenings are long, and after dark there are fireflies. You throw and build with hay.
- **Autumn:** golden trees, pumpkins by the doors, and heaps of leaves. **E (X)** beside one, and you jump right into it. You throw and build with leaves.
- **Nothing is taken away.** The run on Big Hill and all of Grandfather Hill stay white, so there is always something to sled on. A snowman turns into a scarecrow or a leaf man, in the same hat, and back again with the snow.
- **Winter comes back whenever you ask,** in any order, as often as you like. No season ever ends by itself. When several of you play, everybody is asked.

### The line to the sea

The station is at the southern edge of the hollow. Get in with E (X), and tell the driver through the pipe when everybody is ready. 75 seconds later you are by the sea.

- Inside there are benches, armchairs, a stove, and Punch, who stamps tickets. F (Y) on a seat by the window to lean there and look out. Lie down and doze, and you wake up when you are there.
- **Nobody is left behind.** The train waits for whoever is on the platform, and it comes when somebody rings. Each of you can go or stay. Whoever goes to bed or switches off is simply at home.

### The harbour town

Quay, three streets, a pier, a mole with a lighthouse, a beach and a park. It is mild there all year.

- **People:** Marit keeps the fish board, Anker cooks, Tove looks after the light, Captain Ida has the boat, and Nils counts crabs. You find them where they are at that hour.
- **Animals:** E (X) beside a seal, an otter, a puffin or a gull. Sit still for a while, and the crabs come out. The whale comes by a few times a day, whether anybody looks or not.
- **To do:** fish from fourteen places, swing, seesaw, slide, look through a telescope, or sit on a bench and do nothing at all.

## Build

Made with [Godot 4.6.3](https://godotengine.org) (Forward+ renderer). Every mesh, texture and sound is generated by the
code in this folder; the only outside assets are two fonts, Jersey 15 and Pixelify Sans (SIL Open Font License, `fonts/OFL-*.txt`).

```sh
godot --headless --path . --import
godot --headless --path . --export-release Windows build/MittenHollow.exe   # needs the 4.6.3 export templates
GODOT=/path/to/godot tools/test.sh                                          # logic checks, a few minutes
GODOT=/path/to/godot tools/bake.sh                                          # after changing the world: re-bake voxels and ray grid (numpy scipy)
python3 blender/build.py                                                    # after changing a movement: rebuild baked/moves.json (Blender's bpy 5.3.1)
python3 tools/make_audio.py                                                 # re-synthesise the sounds (numpy scipy soundfile)
tools/release.sh                                                            # the zip and the installer people download, or nothing
```

`tools/release.sh` builds what is committed, runs the checks on a Windows exe under Wine, proves that the exe for players is the same one without the
test harness, starts it, installs and uninstalls it, and only then packs. `--from <branch>` does the same for another branch. `tools/release.sh --help` says what it needs and where it looks. The version is
`config/version` in `project.godot` and nowhere else; what is new in it goes into `docs/whats-new.md`; publisher and copyright are the two lines below the version.
`docs/first-start-test.md` is what to try on a real PC afterwards. Every licence we owe is in the game (**Settings > Made with**) and in `LICENSES.txt`.

| Where | What |
|---|---|
| `scripts/main.gd` | Start-up, the day's list, prompts, saving, input map |
| `scripts/store.gd` | The save file: written safely, read carefully, kept twice |
| `scripts/knit.gd` + `shaders/knit.gdshader` | The title: the knitted name, the mittens and their washing line |
| `scripts/world.gd` | Terrain, village, trees, day and night, collisions |
| `scripts/kid.gd`, `player.gd`, `npc.gd`, `dog.gd` | Characters, camera, friends and rivals |
| `scripts/lane.gd`, `keeper.gd` | Lantern Lane: fourteen shops, the stable, and the animals behind the counters |
| `scripts/grocery.gd`, `grocery_build.gd` + `shaders/street.gdshader` | The Full Basket from the inside: where you can walk, the door, its light and its net of ways; every crate and shelf; the Lane behind its windows |
| `scripts/stock.gd` | What lies where in it, what is in season, grams, and one true sentence about each thing |
| `scripts/basket.gd`, `hotcorner.gd`, `clerk.gd` | What you carry, weighing and the till; the warm corner and eating anywhere; Barley and Millet, who work there |
| `scripts/shopper.gd`, `shop_talk.gd` | The customers: who comes when, what they do, and what they say |
| `scripts/goods.gd`, `shelf.gd` | What the shops sell, the purse, what everything does, and the pages for it |
| `tools/peak.py`, `scripts/peak.gd`, `peak_build.gd` | Grandfather Hill: sculpted in Python, built in the game; what stands on it |
| `scripts/lift.gd` | The chairlift |
| `scripts/glide.gd`, `tricks.gd`, `downhill.gd` | Sled, board and skis; what the tricks are called and worth; the run together |
| `scripts/naughty.gd` | Stars for mischief, and what five of them mean |
| `scripts/gear.gd` | The cameras, lenses and films: every number, and the sums. `REAL_NAMES` is here |
| `scripts/darkroom.gd`, `glass.gd`, `shaders/glass*.glsl`, `film.glsl` | How a picture is taken: the lens, then the film |
| `scripts/snap.gd`, `finder.gd`, `errands.gd`, `cam_page.gd`, `cam_build.gd`, `gallery.gd` | Cameras in your hands, what you see through them, how they are earned, their pages and models, and the photo wall |
| `scripts/larder.gd`, `foods.gd`, `ware.gd` | What there is to eat and how it looks: 42 groceries, 19 kinds of fish, pots and spoons, and the little pictures on the pages |
| `scripts/heat.gd` + `shaders/food.gdshader` | How food gets hot, dry and brown, in sums, and how it shows, cube by cube. Sources: docs/cooking.md |
| `scripts/recipes.gd`, `cook.gd`, `craft.gd`, `cook_page.gd` | The book of 25 dishes; two kitchens with up to four cooks each; what hands do; the pages |
| `scripts/grocer.gd`, `feast.gd` | The shop for food, and supper: who comes, what they like, what they say, and the long table |
| `scripts/fishing.gd`, `angler.gd` | Fishing: the places, who is down there, what Otis knows; and one of you with a rod, Real or Calm |
| `scripts/tackle.gd`, `line_sim.gd` | Every number about fishing; and the sums: a rod, a line, a fish on it |
| `scripts/fish.gd`, `fish_build.gd`, `fish_gear.gd`, `fish_show.gd`, `fish_page.gd` | Who lives in the water; how they look, in cubes and on paper; rods, augers and the box; what you see; the fish book and the tackle page |
| `scripts/house_build.gd`, `house.gd` | Your home: every wall, chair and mug, and what you can do in it |
| `scripts/telly.gd`, `tube.gd` | The television and its remote; the browser behind it |
| `scripts/pet.gd`, `pets.gd` | The six small ones: how they look and walk, who comes along and who stays |
| `scripts/unicorn.gd` | The unicorn: following, riding, its name |
| `scripts/santa.gd` | Somebody else: where he hides, and what he leaves |
| `scripts/dragon.gd` | The dragon: the egg, flying round pines and over roofs, two on its back, warm sparks |
| `scripts/wild.gd`, `herd.gd` | The six shy unicorns of the woods, who is about today, and the meadow |
| `scripts/desk.gd` | A page of your own in your own part of the screen, with its own buttons |
| `scripts/visit.gd`, `sleigh.gd` | Santa in the open: the letter, the presents, the round of the chimneys; the sleigh and its four reindeer |
| `scripts/cat.gd` | The cat: where it sits, when it comes over, what it is called |
| `blender/` + `scripts/moves.gd` | Every movement, key-framed in Blender, and the player that blends them |
| `scripts/ink.gd` + `shaders/rt.gdshaderinc`, `hull.gdshader` | Pixel hatching, outlines, impact stars, speed lines |
| `scripts/season.gd` + `shaders/season.gdshaderinc` | What time of year it is and where, the morning it changes, the light and the colours of each season |
| `scripts/season_says.gd`, `meadow.gd` + `shaders/meadow.gdshaderinc` | What is said in a season that is not winter; grass, flowers and butterflies |
| `scripts/stuff.gd`, `heaps.gd` | What you throw and build with: snow, hay or leaves, and what it is called then; heaps of leaves |
| `scripts/days.gd` | A new day: weather, short list, surprises, diary |
| `scripts/friends.gd` | Talking, the five stories, and what they say about yesterday |
| `scripts/evening.gd`, `turning.gd`, `lines.gd` | An evening with everybody, the morning after, and what friends say about the day |
| `scripts/seats.gd`, `phones.gd`, `qr.gd` | The sofa on the title screen; phones as controllers, and the square they read |
| `scripts/seek.gd` | "Mine doesn't work!": which controllers the game sees, whose they are, and another way to look for them |
| `scripts/keys.gd`, `buttons.gd` | Every button: what it does, what it is called on your keyboard or controller, and changing it |
| `scripts/pad.gd` | Controllers: rumble, reconnecting |
| `scripts/pages.gd`, `touch.gd` | Whose page is open, asking everybody, and telling a thumb from a worn stick |
| `scripts/lesson.gd`, `nearby.gd`, `news.gd` | The first lesson, help where you stand, and messages that wait their turn |
| `scripts/bench.gd`, `awake.gd` | Measure this PC, and what the game does behind another window |
| `scripts/chat.gd`, `face.gd`, `badge.gd`, `group.gd`, `opening.gd` | The view in a talk, mouths and brows, whose side somebody is on, the picture after a match, the first morning |
| `scripts/sfx.gd` | All sound: who hears what, how loud, from which side |
| `scripts/party.gd` | Who is playing: logging in and off, clothes, and a set of buttons for each controller |
| `scripts/split.gd`, `scripts/pane.gd` | The split screen: a view, a lens and a small display for each player |
| `scripts/balls.gd`, `fight.gd`, `waves.gd`, `builds.gd`, `sled.gd` | Snowballs, match rules and what lands in the middle, the snowmen who want cocoa, snowmen and walls, sledding |
| `scripts/vox.gd` | Turns smooth shapes into voxel meshes |
| `scripts/rays.gd` + `shaders/rt.gdshaderinc` | The ray tracer: a 512 x 128 x 512 grid of 25 cm cells walked per pixel |
| `scripts/lens.gd` + `shaders/*.glsl` | Sunbeams, mist, dark gaps and motion blur |
| `scripts/words.gd` + `shaders/matter.gdshaderinc` | The twelve words: switches, viewpoints, and what each material is like |
| `scripts/harbour.gd`, `harbour_build.gd`, `harbour_things.gd`, `harbour_live.gd` + `shaders/town.gdshader`, `pond.gdshader`, `beam.gdshader` | The harbour town: its map, its houses, everything that stands between them, and what moves by itself |
| `scripts/harbour_folk.gd`, `harbour_play.gd`, `shoreline.gd` | The five people who live there and their days; swings, seesaw, slide and telescopes; what ties the town to its sea, its animals, its fish and the train |
| `scripts/sea.gd` + `shaders/sea.gdshaderinc` | The sea of a place: one sheet that follows each eye, the height a boat floats at, rings, the map of the shore. `sea_light.gdshader` is the plain one for Picture on Light |
| `scripts/sea_life.gd`, `animal.gd` | Who lives by the sea: who is near enough to be awake, what you just did, what is true about them; what they all have in common |
| `scripts/seal.gd`, `otter.gd`, `shorebird.gd`, `crab.gd`, `swimmer.gd`, `dolphin.gd`, `whale.gd` | Each kind: how it is built, what it does, and how it moves on its springs |
| `scripts/mirror.gd` + `shaders/ice.gdshader` | The pond: a second camera under the ice, stones, caustics and fish |
| `scripts/near.gd`, `pace.gd` | Foreground and focus; the frame-rate keeper |
| `scripts/trails.gd` + `shaders/snow.gdshader` | Footprints pressed into the snow |
| `scripts/thanks.gd` | Settings > Made with: whose work the game stands on, and LICENSES.txt |
| `tools/release.sh`, `release.py`, `installer.nsi` | From a commit to the zip and the installer |
| `tools/probe.gd` | Test and screenshot harness (`-- --test=...`, `-- --shot=...`). Not in the exe for players |
