"""The illustrated reference for cutting the top and the sides. Run: python data/cutting_src.py   writes cutting.json (used by the bench) and docs/CUTTING.md
b: S = on a page we opened, or a book snippet where the source says so; C = calculated from sourced figures; E = our own estimate or reasoning. s: keys into SRC."""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R)
from game.core import geometry as G
LF = 'https://www.luthiersforum.com/forum/viewtopic.php?p='
SRC = dict(
    frank=('Frank Ford on runout', 'https://lutherie.net/frankford.runout.html'), reading=('Luthiers Forum on reading runout', LF + '622883'), billet=('John Arnold on sawing billets', LF + '652813'),
    taylor=('Taylor Guitars on cutting spruce', 'https://woodandsteel.taylorguitars.com/issue/2023-issue-2/feature-story/making-the-cut/'), usda=('USDA Wood Handbook', 'https://research.fs.usda.gov/download/treesearch/62200.pdf'),
    fww=('Fine Woodworking on resawing by hand', 'https://www.finewoodworking.com/project-guides/hand-tools/handwork-resawing-by-hand-pavlak'), km=('KM Tools on Japanese resawing', 'https://kmtools.com/blogs/news/how-to-resaw-lumber'), saw=('Gyokucho 616 saw, maker\'s figures', 'https://workshopheaven.com/gyokucho-616-ryoba-seiun-saku-re-saw-saw-300mm/'),
    rough=('Luthiers Forum on rough thickness', LF + '706199'), edge=('Luthiers Forum on planing the joint', LF + '569144'), join=('How to join soundboards (PDF)', 'https://cdn.shopify.com/s/files/1/0786/5047/4824/files/How_to_Join_Soundboards_and_Guitar_Backs.pdf'),
    cutter=('Luthiers Forum on a home-made cutter', LF + '243382'), sloane=('Sloane 1975, snippet only', 'https://archive.org/details/steelstringguita0000sloa'), cump=('Cumpiano and Natelson, snippet only', 'https://archive.org/details/guitarmakingtrad0000cump'), huttig=('Huttig 1965, snippet only', 'https://archive.org/details/guitarconstructi0000heii'),
    side=('Luthiers Forum on side profiles', LF + '671599'), pair=('Luthiers Forum on templates and thickness', LF + '714414'), dish=('Luthiers Forum on trimming to the dish', LF + '587437'))
m = lambda do, check, b, s=(), why='': dict(do=do, why=why, check=check, b=b, s=list(s))
n = lambda k, v, b, s=(): dict(k=k, v=v, b=b, s=list(s))
w = lambda see, fix, s=(): dict(see=see, fix=fix, s=list(s))
f = lambda img, cap, alt: dict(img=img, cap=cap, alt=alt)
P = G.side_profile(754); at = lambda s: P[min(len(P) - 1, round(s / P[-1, 0] * (len(P) - 1)))]
rows = [[('Neck end' if s == 0 else 'Tail end' if s > 750 else f'{s} mm' + {309: ', waist'}.get(s, '')), f'{at(s)[2]:.1f} mm', f'{at(s)[3]:.1f} mm'] for s in (0, 50, 100, 150, 200, 250, 309, 350, 400, 500, 600, 700, 753)]

STEPS = [
 dict(id='rive', name='Split the board', kanji='割', lead='A split follows the fibres. A saw does not. That is why some of the finest tops start with a wedge instead of a blade. If you buy your wood sawn, read this anyway: it shows you what to look for.',
  books=[f('split', 'Set the blade along a ray, on the middle. Strike, let the crack run, then halve the half.', 'A splitting knife is driven into an upright spruce bolt until it opens into two halves')],
  tools=['Bamboo-splitting nata or a froe, about 220 mm', 'Wooden maul, about 0.9 kg', 'A stump to work on', 'Kanna or jack plane, to flatten the split faces'],
  method=[
   m('Choose a straight spruce bolt, 560 mm long and at least 210 mm from bark side to heart side. No knots, no twist in the bark.', 'You can see straight, even rings on both ends', 'E'),
   m('Read the end. The arcs are year rings. The fine pale lines that cross them are rays, and they point at the heart of the tree.', 'You can lay a ruler along one ray from edge to edge', 'E', why='Split along a ray and the rings stand upright in the board. That is quartersawn.'),
   m('Lay the blade along a ray, on the middle of the piece.', 'Equal thickness on both sides of the blade', 'E', why='Two equal halves bend equally, so the crack has no reason to run off to one side.'),
   m('Strike the back of the blade with the wooden maul. Follow the crack down, then lever it open.', 'The two halves come apart end to end', 'S', ['frank'], 'Frank Ford uses this same Japanese knife and a carver\'s mallet.'),
   m('Halve the half, always through its own middle, until you have boards a little over 12 mm.', 'At least 12 mm is left after both faces are planed flat', 'C', why='Two leaves of 5.4 mm and a 1.2 mm saw cut make 12 mm.'),
   m('Pencil a mark on the bark edge of every board.', 'Marked before you plane anything', 'S', ['frank', 'billet'], 'That edge will be the centre of the guitar, where straight fibres matter most.'),
   m('Stack the boards on sticks in the shop, and wait until their weight stops changing.', 'Weight steady for 3 days, about 8.5% moisture at 45% humidity', 'E')],
  numbers=[n('Strength left when fibres slope 1 in 25', '96%', 'S', ['usda']), n('1 in 15', '89%', 'S', ['usda']), n('1 in 10', '81%', 'S', ['usda']), n('Stiffness across the top, rings 5° off upright', '85%', 'C'), n('10° off', '60%', 'C'), n('20° off', '29%', 'C'), n('Best test for sloping fibres', 'split a sample along a ray', 'S', ['usda'])],
  wrong=[w('The split runs out to one side.', 'It started off the middle, and the thin side bent more. Go back to the middle of whatever is left.'), w('One half of a finished top looks darker, and they swap when you turn the guitar.', 'That is runout. The fibres dive through the plate. Split a sample from the offcut before you use the rest.', ['frank']), w('A sawn board shows no split face.', 'Split a small piece off its end and see how far the split drifts from the sawn face.', ['reading', 'usda'])],
  care='Stand the bolt on a stump, never between your feet. Keep your free hand on the handle, not near the blade. Wear eye protection.'),
 dict(id='resaw', name='Saw it into leaves', kanji='挽', lead='One board becomes two thin leaves that mirror each other. We found no page on how guitar shops in Japan did this by hand, so this is the method Japanese carpenters use on any board. The top and the sides are sawn the same way.',
  books=[f('gauge', 'Scribe the middle on all four edges, always from the same face. The V tells you later which way the leaves go.', 'A marking gauge scribes a line along the edge of a board'), f('resaw', 'Saw down from one corner, turn the board, saw from the other. Dark is sawn.', 'A wide saw cuts down through an upright board from alternate corners')],
  tools=['Ryoba saw, 300 mm blade, using the rip teeth', 'Marking gauge', 'Vice', 'Thin hardwood wedges', 'Dust mask'],
  method=[
   m('Plane one face flat and both edges square to it.', 'Straightedge and square show no light', 'E'),
   m('Gauge the middle on both edges and both ends, always from that one face.', 'The line meets itself at every corner', 'E', why='Two faces would give you two different middles.'),
   m('Draw a V across the end.', 'You can put the leaves back in order without thinking', 'S', ['reading']),
   m('Stand the board in the vice. Start at the near corner with your thumb as a guide, handle low, and saw the end and the near edge together.', 'The cut sits on the waste side of the line on both', 'S', ['fww'], 'Both ends of the teeth are then on lines you can see.'),
   m('When the teeth reach the far corner, stop. Turn the board round and saw from the other side.', 'You are always sawing down a line in front of you', 'S', ['fww', 'km']),
   m('Take long, light strokes. If the saw drifts, press its side gently. Do not twist it.', 'Sawdust comes out along the whole stroke', 'S', ['fww'], 'A saw 100 mm wide in its own cut cannot turn tighter than a 2.5 m curve.'),
   m('When the cut starts to grip the saw, tap a thin wedge into the top.', 'The saw runs free again', 'S', ['fww']),
   m('About half way, turn the board end for end and saw back to meet the first cut.', 'The cuts meet, or pass each other and the leaves pull apart', 'S', ['km', 'fww']),
   m('Keep the two leaves in the order they came off the saw. Stack them on sticks for a few days.', 'They have stopped moving', 'S', ['km'], 'Fresh leaves often cup as they let go of old stress.')],
  numbers=[n('Blade', '300 mm long, 95 to 105 mm deep', 'S', ['saw']), n('Saw cut', '1.2 mm: 0.7 mm steel, 0.25 mm set each side', 'S', ['saw']), n('Rip teeth', '3.5 to 6 mm apart', 'S', ['saw']), n('Top: from a 12 mm board', 'two leaves of 5.4 mm, before planing', 'C'), n('Sides: from an 8.5 mm board', 'two leaves of 3.6 mm, before planing', 'C'), n('Sides, rough thickness builders use', '3 to 4 mm', 'S', ['rough']), n('Side blank', '5 x 32 inches (127 x 813 mm)', 'S', ['sloane']), n('Strokes for a spruce top board', 'about 600, or 15 minutes of sawing', 'E'), n('Strokes for a rosewood side board', 'about 1,000, or 25 minutes', 'E')],
  wrong=[w('One leaf is thick at the far edge and thin near you.', 'You sawed past the far corner. Turn the board sooner.', ['fww']), w('There is a step where the cuts met.', 'Normal. Leave enough thickness to plane it out.', ['fww']), w('The saw sticks.', 'Wedge the cut. Do not force it.', ['fww'])],
  care='Clamp the board firmly and keep your free hand above the teeth. Rosewood dust can set off allergies: wear a mask and sweep up damp.'),
 dict(id='shoot', name='Plane the seam', kanji='削', lead='The seam runs down the middle of the top, under the strings. It has to close by itself, with no clamp and no light. This is the most satisfying joint in the guitar.',
  books=[f('book', 'Open the leaves like a book. The figure mirrors across the middle.', 'Two leaves open on a bench like the pages of a book'), f('shoot', 'Fold them shut and plane both edges at once. The plane lies on its side and is pulled toward you.', 'A Japanese plane on its side runs along a shooting board'), f('light_test', 'Hold the seam to the window. The gap here is drawn larger than life.', 'Two leaves held edge to edge against a paper window while the light between them closes')],
  tools=['Kanna with a long sole, very sharp', 'Shooting board: two flat boards, one on the other', 'Straightedge', 'A window', 'Low-tack tape'],
  method=[
   m('Open the leaves like a book and put the marked bark edges together in the middle.', 'The grain mirrors across the seam', 'S', ['frank', 'reading']),
   m('Fold them shut again with those two edges side by side, just over the step of the shooting board. Hold them down with a batten.', 'Nothing slides when you push the edge', 'S', ['join'], 'If the plane leans a little, one edge leans left and the other right. Opened out, the errors cancel.'),
   m('Lay the plane on its side. Set the iron very fine.', 'A shaving you can see through', 'S', ['join', 'edge']),
   m('First take short strokes that stop a few inches before each end. Go on until the plane stops cutting.', 'It cuts nothing, though the iron is still set', 'S', ['edge'], 'This leaves a tiny hollow, so the ends are sure to touch.'),
   m('Then take full strokes from end to end. Press on the front of the plane as it starts, and on the back as it leaves.', 'One unbroken shaving, the full length', 'S', ['edge'], 'Press at the wrong end and the plane tips over the edge and rounds it.'),
   m('Tape the edges together at the top, middle and bottom. Hold the seam to the window.', 'No light anywhere', 'S', ['edge']),
   m('Lay a straightedge across both leaves.', 'The faces lie flat, with no peak or valley at the seam', 'S', ['join'])],
  numbers=[n('First shavings', '0.05 mm', 'E'), n('Last shavings', '0.02 mm', 'E'), n('Strongest glue lines are', '0.08 to 0.15 mm thick', 'S', ['usda']), n('One edge at a time, plane leaning 1° each time', 'the seam opens 0.16 mm on one face', 'C')],
  wrong=[w('Light shows at both ends.', 'The edges are humped. Go back to short strokes in the middle.', ['edge']), w('Light shows in the middle only.', 'A few more full strokes. Some makers leave a very slight hollow on purpose. Others do not.', ['edge']), w('The edge tears.', 'Sharpen, close the mouth of the plane, or plane from the other end.', ['edge'])],
  care='Pull with both hands on the plane, and keep fingers off the edge being planed.'),
 dict(id='join', name='Glue the seam', kanji='矧', lead='No wide clamps are needed. Two rows of tacks, a thin strip and a few weights do it. Lift the seam a little, trap the outer edges, then press the seam flat, and it squeezes itself shut.',
  books=[f('press', 'The strip makes a low tent. Pull it out, press flat, add weight. The tent is drawn three times too tall.', 'Two leaves are pressed flat between two rows of tacks and weighted along the seam')],
  tools=['Flat backing board', 'Two rows of tacks or small nails', 'Strip, 6 mm thick', 'Greaseproof paper', 'Straight batten and weights', 'Hide glue or white wood glue'],
  method=[
   m('Lay the leaves on the board with greaseproof paper under the seam. Drive a row of tacks along each outer edge.', 'The leaves cannot slide outward', 'S', ['join']),
   m('Lift the seam onto a 6 mm strip, and press the outer edges snug against the tacks.', 'The leaves stand like a low tent', 'S', ['join']),
   m('Rehearse with no glue. Pull the strip out and press the seam flat.', 'It closes firmly. Too loose: use a thicker strip. Too tight: a thinner one', 'S', ['join']),
   m('Open it, spread glue on one edge, and close it again.', 'A thin, even bead along the whole seam', 'S', ['join']),
   m('Cover the seam with paper, lay a batten on it, and add weights.', 'The two faces are level at the seam', 'S', ['join'], 'Thin plates under this squeeze want to pop up. The weight stops them.'),
   m('After about two hours pull one row of tacks. Leave it overnight.', 'Dry, and flat when lifted', 'S', ['join'], 'The wood can then shrink without pulling on the seam.'),
   m('Scrape off the glue. Then plane the plate to thickness before you cut any shape.', 'Seam flush, and gone when you wet it', 'S', ['join'])],
  numbers=[n('Strip under the seam', '6 mm', 'S', ['join']), n('Squeeze it gives', 'about 0.2 MPa', 'C'), n('Loose plates pop up above', 'about 0.1 MPa', 'C'), n('To force shut a hollow of 0.1 mm', 'about 0.1 MPa', 'C')],
  wrong=[w('The seam pops up when you press.', 'Put weight on the seam before you let go, or use a thinner strip.', ['join']), w('A line of light is still there when pressed.', 'Do not glue it. Go back to the plane.'), w('The top is stuck to the board.', 'Paper goes under the seam and over it.', ['join'])],
  care='Count the tacks out when you pull them. One left in the board will scar the next top.'),
 dict(id='hole', name='Cut the soundhole', kanji='穴', lead='Between the seam and this cut comes stage 3: inlay the rosette, then plane the plate to about 3 mm. Now a small knife on an arm walks round a pin. We found no page that describes cutting from both faces, so that advice is our own reasoning.',
  books=[f('hole', 'Score the show face, turn the plate over on the same pin, and finish from the inside.', 'A circle cutter scores a soundhole, the plate turns over, and the cut is finished from the other face')],
  tools=['Circle cutter with a sharp blade, bought or home-made', 'Pin that fits its hole exactly', 'Flat board under the plate', 'Fine sandpaper on a round block'],
  method=[
   m('Drill the pin hole on the centreline, 147.2 mm from the body edge.', 'The pin has no play at all', 'E', why='That is where our drawing puts the centre. Use your own plan if you follow another.'),
   m('Set the blade to a radius of 50 to 51 mm. Try it on scrap.', '100 to 102 mm across', 'S', ['cutter', 'cump'], 'A blade on an arm around a nail is all this tool is. Some builders make their own.'),
   m('Score the show face with light turns.', 'A clean groove at least 0.5 mm deep all round', 'E'),
   m('Turn the plate over onto the same pin and cut from the inside.', 'The two cuts meet and the plug drops', 'E', why='The last fibres now break into a groove, not out of the surface you will look at.'),
   m('Smooth the edge with fine paper on a round block.', 'No fibres catch a fingertip', 'E')],
  numbers=[n('Depth of one light turn', '0.3 mm', 'E'), n('Plate at this point', 'about 3 mm', 'E')],
  wrong=[w('Splinters lift at the top and bottom of the hole.', 'There the blade crosses the grain. Take lighter turns, and always score both faces.'), w('The two cuts do not meet.', 'The pin was loose, or the arm moved. Sand to the larger circle.')],
  care='The blade points down where you cannot see it. Keep your other hand outside the circle.'),
 dict(id='rim', name='Saw the outline', kanji='廻', lead='A 3 mm spruce plate is strong along the grain and weak across it. The whole skill here is support: hold up both sides of the cut and it is easy. How to hold the plate is our own reasoning, because no page we could open describes it.',
  books=[f('outline', 'The saw stands still in the notch with its handle below. You feed and turn the plate.', 'A plate turns in the notch of a board while a narrow saw cuts around a guitar outline')],
  tools=['Mawashibiki (keyhole saw) or a fret saw', 'Board with a V notch, clamped over the bench edge', 'Half template and a sharp pencil'],
  method=[
   m('Trace the half template from the centreline, flip it, and trace the other half.', 'Both halves meet at the neck and the tail', 'E'),
   m('Draw a second line outside the first, about 4 mm away.', 'It runs all the way round', 'S', ['sloane'], 'Sloane also draws a second line outside the outline and saws to that.'),
   m('Clamp the notched board so the notch hangs over the bench edge. Hold the saw upright in the notch, handle below.', 'Wood supports the plate on both sides of the blade', 'E', why='A pull saw cuts as you pull it down, and that presses the plate onto the board. From above, it would lift it.'),
   m('Feed the plate into the saw and turn it as you go. Keep the saw still.', 'The cut follows the outer line', 'E'),
   m('Saw from the wide places toward the narrow ones. Stop, and come back from the other side.', 'No fibres lifting ahead of the saw', 'E', why='The fibres then run out into the waste.'),
   m('Hold up the waste for the last few centimetres.', 'It comes away without tearing', 'E'),
   m('Leave the extra. Trim it flush after the plate is glued to the sides.', '3 to 5 mm of overhang all round', 'E')],
  numbers=[n('Outside the line', '3 to 5 mm', 'E'), n('Tightest curve in this outline', '56 mm radius', 'C'), n('Tightest curve a wide ryoba can saw', '2.5 m radius', 'C'), n('An unsupported plate splits at the saw under', 'about 8 newtons, less than the weight of a litre of milk', 'C')],
  wrong=[w('A split runs in along the grain.', 'The plate was hanging. If it stops outside the line, carry on with support. If not, glue it at once and tape it flat.'), w('The cut is inside the line.', 'Stop. A gap at the rim cannot be hidden by the binding if it is wider than the binding.')],
  care='Your feeding hand is close to a moving blade. Keep it to the side of the cut, never in front.'),
 dict(id='pair', name='Shape the two sides', kanji='側', lead='The front of the guitar is nearly flat and the back is a dome, so one long edge of each side is straight and the other is curved. A straight taper is the common mistake. On this guitar it would leave the waist 4.5 mm too shallow.',
  books=[f('pair', 'Turn one leaf over about its long edge. Now they are a left and a right.', 'Two rosewood leaves open like a book so their figure mirrors'), f('side_saw', 'Tape them together and saw outside the curved line in short straight cuts. The top edge is never sawn.', 'A wide saw cuts along a gently curved line on a long rosewood blank'), f('bend', 'Bent to shape, that curved edge meets the domed back all the way round.', 'A flat strip bends into the shape of half a guitar body')],
  tools=['Ryoba saw', 'Kanna or block plane', 'Low-tack tape', 'White pencil', 'Card or thin plywood for a template'],
  method=[
   m('Open the two leaves like a book. Mark both: outside, top edge, neck end.', 'The figure mirrors, and the marks mirror', 'S', ['pair'], 'It is easy to make two left sides.'),
   m('Plane both leaves to bending thickness while they are still flat and parallel.', '2.0 to 2.2 mm, even within 0.1 mm', 'S', ['pair']),
   m('Plane the top edge of each one straight.', 'No light when the two edges are held together', 'S', ['side', 'cump']),
   m('Check the length with a tape round the half template. Leave 13 to 19 mm spare at each end.', 'At least 780 mm long for this body', 'S', ['pair']),
   m('Make a template from the table below. Lay it along the straight edge and trace the curve on the back edge only.', 'Deepest at the tail, and still high at the waist', 'S', ['side'], '"Not a straight taper. Higher at the waist due to the back radius," as one builder puts it.'),
   m('Close the book, tape the pair together, and saw about 1 mm outside the line in six to ten straight cuts.', 'The line is still there from end to end', 'E', why='A wide saw cannot turn, but the curve is so gentle that short straight cuts follow it.'),
   m('Plane down to the line, from the high places toward the low ones.', 'Smooth to a fingertip, line just showing', 'S', ['dish']),
   m('Mark the waist on both, 309 mm from the neck end, and take them to the bending iron.', 'The marks line up when the book is closed', 'S', ['pair'], 'The waist is bent first, so this is the mark everything else hangs on. The 309 mm is for this body only.')],
  numbers=[n('Rosewood, thickness for bending', '0.080 to 0.085 inches (2.0 to 2.2 mm)', 'S', ['pair']), n('Spare depth in the table', '2 mm', 'E'), n('Spare depth other builders leave', '3 to 6 mm (1/8 to 1/4 inch)', 'S', ['side']), n('Spare depth we suggest for a first guitar', '5 mm', 'E'), n('Back dome in our drawing', '4.57 m radius (15 feet)', 'E'), n('Straight taper, 84 to 104 mm', '4.5 mm too shallow, 340 mm from the neck', 'C')],
  table=dict(name='The template for this guitar', head=['From the neck end', 'Finished depth', 'Saw line'], rows=rows, note='Measured along the side, down from the straight top edge. It fits only this body and its two domes. Keep the top edge straight for now: later the 7.6 m dish takes up to 3.6 mm off its ends, and the table allows for that. A full-size drawing is in the project as plan/side_template.svg. Other builders do it differently. Many bend the sides at full width, then plane the edge to the dome afterwards. For a first guitar that is the safer way.'),
  wrong=[w('Two left sides.', 'The leaves were stacked the same way up. Open the book again before you cut.', ['pair']), w('A gap under the back at the waist.', 'The edge was tapered straight. If the ends are still deep, plane them down to match. If not, glue a strip on.', ['side']), w('The edge chips.', 'Rosewood grain turns often. Plane from the other end, with a finer cut.')],
  care='Rosewood dust can set off allergies. Wear a mask, and wash your hands before you touch your face.')]
NOTE = 'Three of these are books we could only see as search snippets. No working luthier has checked this page yet, so try every cut on scrap first.'
for q in STEPS:
    assert {'id', 'name', 'lead', 'books', 'tools', 'method', 'numbers', 'wrong', 'care'} <= set(q)
    for r in q['method'] + q['numbers'] + q['wrong']:
        assert all(k in SRC for k in r['s']); assert r.get('b') != 'S' or r['s'], r

if __name__ == '__main__':
    json.dump(dict(steps=STEPS, sources=SRC, note=NOTE), open(f'{R}/data/cutting.json', 'w'), ensure_ascii=False, indent=1)
    TAG = dict(S='', C=' *(calculated)*', E=' *(our estimate)*'); c = lambda r: TAG.get(r.get('b'), '') + (' ' + ', '.join(f'[{SRC[k][0]}]({SRC[k][1]})' for k in r['s']) if r['s'] else '')
    o = ['# Cutting the top and the sides by hand', '', 'Every step here can be worked in the browser bench, which also plays each picture as an animation. ' + NOTE, '']
    for i, q in enumerate(STEPS):
        o += [f'## {i + 1}. {q["name"]} {q["kanji"]}', '', q['lead'], ''] + [x for b in q['books'] for x in (f'![{b["alt"]}](cutting/{b["img"]}.jpg)', '', f'*{b["cap"]}*', '')] + ['**On the bench:** ' + '; '.join(q['tools']) + '.', '', '### Method', '']
        o += [f'{k + 1}. **{r["do"]}** {r["why"]}{" " if r["why"] else ""}Move on when: {r["check"][0].lower() + r["check"][1:]}.{c(r)}' for k, r in enumerate(q['method'])] + ['', '### Numbers', '', '| | |', '|---|---|'] + [f'| {r["k"]} | {r["v"]}{c(r)} |' for r in q['numbers']] + ['']
        if 'table' in q: t = q['table']; o += [f'### {t["name"]}', '', '| ' + ' | '.join(t['head']) + ' |', '|' + '---|' * len(t['head'])] + ['| ' + ' | '.join(r) + ' |' for r in t['rows']] + ['', t['note'], '']
        o += ['### When it goes wrong', ''] + [f'- **{r["see"]}** {r["fix"]}{c(r)}' for r in q['wrong']] + ['', f'**Take care.** {q["care"]}', '']
    open(f'{R}/docs/CUTTING.md', 'w').write('\n'.join(o)); print(len(STEPS), 'steps,', sum(len(q['method']) for q in STEPS), 'actions,', sum(r['b'] == 'S' for q in STEPS for r in q['method']), 'sourced')
