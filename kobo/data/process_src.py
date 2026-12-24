"""The build procedure. Single source for the simulator's shop clock and for docs/PROCESS.md.  Run: python data/process_src.py

Written for a careful first or second build, bolt-on neck, after two audits (docs/audit_luthier.md, docs/audit_beginner.md).
Each operation: text, tools, hands-on minutes (low, high), basis, waiting hours, move-on check, hazard, why, if it goes wrong.
basis: S = figure from data/craft.json (search-extract sourced), E = our estimate, no published figure found.
Every length comes from game/core/geometry.py, so the drawing, the simulator and this text agree.
"""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R)
from game.core import geometry as G
S, E = 'S', 'E'
def op(do, tools, mins, basis, wait=0, check='', hazard='', why='', fail=''):
    return dict(do=do, tools=tools.split(), minutes=list(mins), basis=basis, wait_h=wait, check=check, hazard=hazard, why=why, fail=fail)

GLOSSARY = dict(kanna='Japanese plane, cuts on the pull', small_kanna='small finger plane', nomi_6='chisel, 6 mm', nomi_12='chisel, 12 mm', nomi_24='chisel, 24 mm', ryoba='double-edged pull saw', dozuki='fine back saw',
    mawashibiki='keyhole saw for curves', sashigane='steel square', sumitsubo='ink line, for rough stock only', kiridashi='marking knife', tampo='polishing pad', loupe='hand magnifier')
hole, sad = -G.HOLE_Y, -G.SADDLE_Y
hx = lambda y: G.half_width(y) * 2
GUARD = 'Clamp the work. Keep both hands behind the cutting edge.'
DUST = 'Rosewood, ebony, cedar and shell dust are sensitisers. Extract the dust and wear a respirator.'
DRY = 'Dry-clamp everything first, with every clamp set out. Then spread the glue.'
T_OPEN = 'Titebond Original, cold, from a brush. Have everything clamped within 10 minutes.'

# Stage 0 is practice. Stages 1 to 12 are the twelve frets of the progress string.
STAGES = [
 dict(kanji='稽古', romaji='keiko', name='Practise on scrap', goal='Every risky cut is made once on wood that does not matter.', ops=[
  op('Sharpen the plane iron and chisels on 1000 then 6000 grit stones.', 'whetstone kanna nomi_24', (60, 180), E, 0, 'The iron takes a full-width, see-through shaving from spruce', GUARD, 'Most first-build tear-out is a dull edge.', 'It skates or tears: back to the 1000 stone until you feel a burr along the whole edge.'),
  op('Plane a joint on two scraps, glue it, and break it the next day.', 'kanna shooting_board glue_brush', (45, 90), E, 24, 'It breaks in the wood, not in the glue line', '', '', 'It breaks in the glue line: the joint was not flat or was clamped too late.'),
  op('Bend two scrap strips of the same wood as your sides on the iron.', 'bending_iron bucket thermometer', (45, 90), E, 24, 'One strip bent to the waist curve with no crack and no scorch', 'Burn hazard. Mains iron and wet wood: use a GFCI socket and dry hands.', 'It gives when it is ready. Learn that feeling here.', 'Cracks: hotter, damper, slower. Scorches: keep it moving. Still failing: buy bent sides.'),
  op('Slot a scrap of fretboard and fit three frets.', 'fret_saw fret_hammer', (30, 60), E, 0, 'Frets sit flat with no gap, and the scrap has not bowed', DUST + ' Fret ends fly: wear eye protection.', '', 'It bows: the slot is too tight. It lifts: too loose.'),
 ]),
 dict(kanji='選木', romaji='senboku', name='Choose the wood', goal='A dry, quartersawn, matched set, settled to the shop.', ops=[
  op('Hold the shop at 45% relative humidity, within 40-50%, for the whole build.', 'hygrometer', (5, 10), E, 0, '40-50% RH on a checked hygrometer', '', 'Wood glued up damp shrinks later and cracks.', 'Outside the range: stop gluing, run a humidifier or dehumidifier, wait a week.'),
  op('Stack the boards on sticks in the shop until their weight stops changing. Include the neck, fretboard, bridge and brace stock.', 'scale', (10, 20), E, 168, 'Weight change under 0.5% over 3 days. That is about 8.5% moisture at 45% RH'),
  op('Read the ring angle on the end grain with a bevel gauge. Read runout on a split offcut: the split should stay within 3 mm of the sawn face over 300 mm.', 'loupe bevel_gauge', (15, 30), E, 0, 'Rings within about 10 degrees of vertical; runout under 3 mm in 300 mm', '', 'Cross-grain stiffness collapses when the rings lean.', 'Too much runout: use it for practice.'),
  op('Weigh and measure the dry blank for density, then tap it. Hold at a node, tap at an antinode.', 'digital_caliper scale tuning_fork', (15, 30), E, 0, 'Density and tap tone written in the log', '', 'You are choosing stiffness for weight, not a species name.'),
 ]),
 dict(kanji='矧ぎ', romaji='hagi', name='Join the bookmatch', goal='Two mirrored leaves become one plate with an invisible seam.', ops=[
  op('Open the top leaves like a book and put the tighter grain at the centre.', 'pencil', (5, 15), E, 0, 'Grain mirrors across the seam'),
  op('Plane both edges together on the shooting board, pulling the kanna.', 'kanna shooting_board', (15, 45), S, 0, 'No light through the closed joint held to a window', GUARD),
  op('Glue the seam and wedge it flat. ' + DRY, 'glue_brush wedges', (30, 60), E, 24, 'Even squeeze-out; 30-60 min clamped, 24 h before planing', '', T_OPEN, 'A gap or a step: saw down the seam and plane it again.'),
  op('Join the back the same way.', 'kanna shooting_board glue_brush wedges', (60, 120), S, 24, 'No light through the joint', DUST),
 ]),
 dict(kanji='鉋', romaji='kanna', name='Rosette, then thickness', goal='The rosette is flush and the top is as thin as its own stiffness allows.', ops=[
  op('Flatten the show face with a finely set kanna, working with the grain.', 'kanna planing_stop', (30, 60), E, 0, 'Straightedge shows no light', GUARD),
  op(f'On the inside face, in pencil, mark: the centreline; the body edge (fret 14); the soundhole centre {hole:.1f} mm from it; the saddle scale line {sad:.1f} mm from it.', 'pencil sashigane', (20, 40), E, 0, f'{sad:.1f} = {G.SCALE:.1f} / 2^(14/12)', '', 'These lines place braces only. The bridge is located later, from the finished neck.'),
  op('Cut the rosette channel 1.5 mm deep around a 6 mm centre pin. Inlay the rosette and level it.', 'circle_cutter nomi_6 scraper', (60, 180), S, 24, 'Flush to the touch', DUST, 'Doing this before final thickness keeps the levelling from thinning the top.'),
  op('Plane the inside face down in stages. Stop at 3.2 mm. First guitar: finish between 2.9 and 3.1 mm.', 'kanna thickness_caliper', (45, 120), E, 0, 'Even within 0.1 mm. Do not go under 2.8 mm', '', 'Bending stiffness goes with the cube of thickness: 10% thinner is 27% less stiff.', 'Under 2.8 mm: keep it for a nylon-string guitar and start another top.'),
  op('Test stiffness: rest the top on two rods 400 mm apart, grain running rod to rod. Put 1 kg at mid-span and read the dip in mm. E in GPa = 157,000 / (width x thickness^3 x dip).', 'deflection_jig dial_gauge', (15, 30), E, 0, 'A 400 mm wide, 2.9 mm Sitka plate dips about 1.5 mm. Over 2.0 mm: stop planing', '', 'This is your first real number for this piece of wood. Log it.'),
  op('Score the soundhole from both faces around the centre pin, cut half way from each side, and smooth it on a drum. Saw the outline 3-5 mm outside the line.', 'circle_cutter mawashibiki sandpaper', (45, 100), E, 0, f'Hole {2 * G.HOLE_R:.0f}-{2 * G.HOLE_R + 2:.0f} mm across, clear of the rosette; line visible all round'),
  op('Plane the back to about 2.6 mm and the sides to 2.0-2.2 mm.', 'kanna thickness_caliper', (60, 150), E, 0, 'Even within 0.1 mm', DUST),
 ]),
 dict(kanji='力木', romaji='chikaragi', name='Brace the top and back', goal='Quartersawn spruce braces, curved to the dome and glued.', ops=[
  op('Split and saw the brace stock so the rings run vertically.', 'nomi_24 ryoba kanna', (60, 120), S, 0, 'No runout; rings vertical', GUARD),
  op('Shape the undersides to the dome: 7.6 m radius for the top, 4.6 m for the back.', 'kanna radius_dish', (45, 90), E, 0, 'Brace meets the dish with no light'),
  op('Half-lap the X so both legs interlock tightly.', 'dozuki nomi_6 nomi_12', (30, 60), E, 0, 'Hand-tight, flush at the crossing', GUARD, 'The crossing sits between the soundhole and the bridge, where the top is pushed down hardest. A loose lap is a hinge there.', 'Loose: make another leg. Glue does not fill a lap.'),
  op('Check the air is 40-50% RH. Lay the top show face down in the 7.6 m dish and glue the X. ' + DRY, 'glue_brush radius_dish go_bar_deck go_bar hygrometer', (60, 60), S, 1, 'Go-bars every 50-75 mm; continuous thin squeeze-out', 'Go-bars are springs. Wear eye protection and keep your face out of line.', T_OPEN + ' Braces glued in damp air flatten the dome later.', 'Over 50% RH: do not glue today.'),
  op('Glue the bridge plate between the X legs, then the transverse brace, tone bars, finger braces and the flat strips beside the soundhole, all in the dish.', 'glue_brush radius_dish go_bar_deck go_bar', (90, 120), S, 24, '24 h before carving', 'Go-bars are springs. Wear eye protection.', 'The plate is cut to fit the braces. Never cut a brace to fit the plate.'),
  op('Glue a cross-grain spruce strip, 18 x 2.5 mm, over the back seam. Next day cut it away where each brace crosses, and glue the four back braces in the 4.6 m dish.', 'glue_brush radius_dish go_bar_deck go_bar nomi_12', (120, 180), S, 48, 'Back holds its arch', 'Go-bars are springs. Wear eye protection.'),
 ]),
 dict(kanji='響', romaji='hibiki', name='Voice the top', goal='Take away only the wood that is holding the sound back, and stop in time.', ops=[
  op('Carve the top braces to the drawn profile. Taper the ends to 2.5 mm. Scallop only the lower X legs and the tone bars.', 'nomi_24 small_kanna', (90, 180), S, 0, 'Ends 2.5 mm; X still 15.5 mm high within 40 mm of the crossing', GUARD),
  op('Glue a patch over the open side of the X crossing: a spruce cap about 2 mm thick, or tight cotton cloth about 40 mm square.', 'glue_brush', (15, 30), E, 12, 'No lifted edge when you run a fingernail round it', '', 'The slot leaves only half the brace here. Our stress runs put this spot closest to its limit of any wood in the top. Wood held under load for ten years keeps only about 60% of its short-test strength, so without the patch there may be no margin left.', 'Lifted edge: peel it, scrape clean and glue a new one.'),
  op('Shave, tap, listen, write it down. First guitar: stop at the drawn profile.', 'small_kanna microphone', (60, 120), E, 0, 'Stop at the first of these: the ring mode closes; the X legs reach 8 mm at the scallop; the tone bars reach 6 mm', '', 'Stiffness goes with the cube of height, so each equal shaving does more than the last. A stiff top still makes a guitar. An over-carved one caves in.', 'Past a limit: glue on a new brace now. It cannot be done later.'),
  op('Optional: support the top at its nodes, drive it near 250 Hz and watch the sand settle.', 'tone_generator sand', (30, 60), E, 0, 'Sand draws a closed ring in the lower bout'),
  op('Carve the back braces: round the tops and taper the last 40 mm to 2.5 mm.', 'nomi_24 small_kanna', (60, 60), S, 0, 'Ends 2.5 mm', GUARD),
 ]),
 dict(kanji='曲げ', romaji='mage', name='Bend the sides', goal='Two flat strips take the shape of the mould.', ops=[
  op('Lay the sides as a book. Mark outside, top edge and neck end on both, and check they mirror each other. Saw the back edge to taper from 84 mm at the neck to 104 mm at the tail. Mark the waist and bouts from the mould.', 'pencil ryoba', (30, 60), E, 0, 'Two mirror images, each at least 800 mm long', '', 'Two left sides is a classic first-build mistake.'),
  op('Mist or briefly soak the wood. Heat the iron to 175-200 C. Bend the waist first, then the lower and upper bouts. Clamp each side into the mould while it is still warm.', 'bending_iron bucket thermometer mould cam_clamp', (60, 150), E, 48, 'After 48 h it goes back into the mould with light finger pressure, gap under 2 mm', 'Burn hazard. Mains iron and wet wood: use a GFCI socket and dry hands.', 'Damp lignin softens near 80-100 C and sets again as the wood cools and dries.', 'A gap: touch it up on the iron. A crack: bend a new side. Do not hide it.'),
 ]),
 dict(kanji='箱', romaji='hako', name='Close the box', goal='Blocks, linings, top and back become one body.', ops=[
  op('Shape the neck block and tail block to the curve of the sides and glue them in. Cut the slot for the truss rod in the neck block.', 'glue_brush cam_clamp nomi_12', (120, 240), S, 12, 'Square to the centreline'),
  op(f'Trim the sides to {G.DEPTH_NECK - 5.5:.1f} mm deep at the neck and {G.DEPTH_TAIL - 5.5:.1f} mm at the tail.', 'small_kanna radius_dish', (60, 60), S, 0, f'{G.DEPTH_NECK:.0f} and {G.DEPTH_TAIL:.0f} mm once the top and back are on', GUARD),
  op('Glue in the kerfed linings and side supports, a little proud.', 'spool_clamp glue_brush', (120, 240), S, 12, 'No gaps against the sides'),
  op('Chalk the linings. Sand rim and linings together in the 7.6 m dish on the top edge and the 4.6 m dish on the back edge. The back edge can also wait until the top is glued on.', 'radius_dish sandpaper', (60, 60), E, 0, 'Chalk gone all round', DUST),
  op('Dry-fit the top. Mark the X and transverse brace ends on the linings and cut pockets 2.5 mm deep, stopping 0.8 mm short of the side. Do the same for the back braces.', 'nomi_6 pencil', (60, 90), E, 0, 'Plate touches the lining all round with no force', GUARD),
  op('Line the top up on the block centrelines with two locating pins and glue it on. ' + DRY, 'spool_clamp glue_brush', (90, 150), S, 24, 'Centreline within 0.5 mm at both blocks', '', 'A top glued off-line sends the strings off the edge of the neck.'),
  op('Last chance inside: tap every brace for a loose rattle, check that the truss rod key reaches through the soundhole, clean off glue, sign it. Then glue on the back.', 'spool_clamp glue_brush allen_key', (90, 150), S, 24, 'Even squeeze-out all round'),
  op('Trim the top and back flush, cutting downhill to the grain. Let in the end graft. Cut the binding ledge 6.0 x 2.0 mm and the purfling step 1.2 x 3.1 mm. Bend the binding on the iron and glue it with tape.', 'purfling_cutter nomi_6 scraper bending_iron tape', (300, 420), S, 24, 'No gap at the waist', DUST, '', 'First guitar: you may leave the binding out and round the edges.'),
 ]),
 dict(kanji='棹', romaji='sao', name='Neck and frets', goal='A straight neck at the right angle, with twenty level frets.', ops=[
  op('Saw the 14 degree head joint, fit the truss rod, and cut the tenon with its two bolts. Cut the matching mortise in the body.', 'ryoba nomi_12 kanna drill', (480, 900), S, 0, 'Rod turns freely; tenon slides home by hand', GUARD, '', 'Buying a shaped bolt-on neck removes this step and most of the risk.'),
  op('Glue the headplate and saw the head outline. Drill six tuner holes from the face with a backing board, sized from your tuners. Test-fit the tuners, then take them off.', 'mawashibiki drill nomi_12', (180, 180), S, 12, 'All six tuners drop in square', DUST, 'All drilling is done before the finish goes on.'),
  op('Rough-set the neck angle on the bare neck. Lay the straightedge on the neck face so it reaches over the saddle line on the domed top.', 'nomi_24 straightedge feeler_gauges', (120, 180), S, 0, 'Gap down to the top at the saddle line: 1.5-2.0 mm', GUARD, 'Bridge 9.0 less fretboard 6.4 less fret 1.15 leaves 1.45 mm, plus up to 0.5 mm in reserve.', 'Gap too small: take wood off the heel at the cap end. Too large: take it off at the top edge. Equal strokes on both cheeks.'),
  op('Slot the fretboard while it is flat, from the table in docs/PLAN.md: slots 0.55-0.58 mm wide, 2.4 mm deep at the nut rising to 2.9 mm at fret 20. Then radius it to 406 mm, which takes 0.6-1.1 mm off the edges and leaves the 1.8 mm the fret tang needs. Glue it on.', 'fret_saw radius_block steel_rule glue_brush', (240, 240), S, 12, 'Each slot within 0.2 mm, always measured from the nut', DUST, '0.2 mm is 0.6 cents at fret 1 and 1.7 cents at fret 20.', 'A slot in the wrong place: fill it with ebony dust and glue and cut it again, or buy a slotted board.'),
  op('Carve the neck and let it rest.', 'nomi_24 scraper', (60, 180), S, 168, '21.0 mm thick at fret 1 and 23.4 mm at fret 10, with the fretboard; straight within 0.1 mm after a week', GUARD + ' The truss rod slot is close underneath: measure often.'),
  op('Set the truss rod neutral and true the board with the radius block. Bend the fretwire a little tighter than the board, to about 350 mm radius, so its ends press down first. Press or tap in the frets, ends before the middle, then level, crown and polish.', 'radius_block fret_hammer fret_rocker levelling_beam crowning_file fret_nippers', (180, 300), S, 0, 'Fret rocker finds no high fret', 'Fret ends fly: wear eye protection.', '', 'A fret lifts: pull it, close the slot with a drop of glue, press it again.'),
 ]),
 dict(kanji='合わせ', romaji='awase', name='Dry fit', goal='The whole guitar goes together once, without glue or finish.', ops=[
  op('Make the bridge, or buy one: ebony or rosewood, 152 mm long, 9.0 mm thick, grain across the guitar. Drill six 4.8 mm pin holes. Cut the saddle slot 3.2 mm wide and 5.0 mm deep. Shape the wings to 3.8 mm.', 'drill nomi_12 scraper files', (45, 240), S, 0, 'Pin holes spaced 10.8 mm', DUST),
  op('Bolt the neck up dry. Lay straightedges along both fretboard edges down to the bridge line.', 'straightedge allen_key', (45, 120), E, 0, 'Equal distance from the centreline on both sides, within 0.5 mm', '', '', 'Off centre: shave one heel cheek.'),
  op('Check the neck angle: bridge resting unglued on the saddle line, neck straight, straightedge on the frets.', 'straightedge feeler_gauges', (30, 90), E, 0, 'The straightedge touches the top of the bridge or clears it by up to 0.8 mm. It never hits the front of the bridge', '', 'This one check decides whether the finished guitar can have low action. Ask an experienced builder to look at it too.', 'Outside the range: back to the heel. Do not go on.'),
  op(f'Locate the bridge from the nut, not from the body. Slot front edge: {G.SCALE + 1.2:.1f} mm from the nut at the first string and {G.SCALE + 3.6:.1f} mm at the sixth. Fit its underside on sandpaper taped to the domed top. Pin it, trace it, and mask 1 mm inside the line.', 'steel_rule sashigane sandpaper drill', (60, 120), E, 0, f'Also {sad:.0f} mm from the body edge to the scale line. If the two disagree by more than 1 mm, something moved', '', '1 mm here moves the twelfth fret about 2.7 cents.'),
 ]),
 dict(kanji='塗り', romaji='nuri', name='Finish', goal='The thinnest film that protects the wood.', ops=[
  op('Mask the bridge, the fretboard extension and the neck joint. Scrape, sand to 320 grit, and seal with thin shellac. Fill pores on the back, sides and neck only, never the spruce.', 'scraper sandpaper tampo', (240, 480), E, 24, 'No scratches under a raking light', DUST),
  op('Build shellac in 6-10 thin sessions over 3-5 days, at 40-50% RH.', 'tampo', (240, 480), E, 96, 'Even film; each session dry to the touch before the next', 'Shellac is dissolved in alcohol: no flame, no hot bending iron, open window. If you use oil instead, oily cloths can catch fire by themselves: spread them flat outdoors or sink them in water in a lidded metal can.', 'Urushi is the traditional finish and is an advanced option only. The raw lacquer causes severe dermatitis, and its damp curing cabinet moves a finished box.'),
  op('Let the finish harden. Finish a scrap at the same time and test that.', 'hygrometer', (5, 5), E, 504, 'A fingernail leaves no mark on the scrap'),
  op('Level lightly with 1000-2000 grit and polish.', 'sandpaper tampo', (120, 240), E, 0, 'Even reflection', '', '', 'Rubbed through: spot in more shellac and wait again.'),
 ]),
 dict(kanji='弦', romaji='gen', name='Neck, bridge and strings', goal='The guitar comes up to about 714 newtons for the first time.', ops=[
  op('Bolt the neck on. Check the centreline and the neck angle again, then glue only the fretboard extension to bare wood.', 'straightedge allen_key glue_brush cam_clamp', (60, 120), E, 24, 'Same two numbers as the dry fit', '', 'Wood moves during finishing. This is the last cheap moment to correct the angle.', 'The angle has moved: unbolt, shave the heel, try again.'),
  op('Refit the bridge on its pins and measure again. Cut the finish along its edge and scrape the last 1 mm. Glue it with three deep clamps and an inside caul that clears the braces. ' + DRY, 'cam_clamp scraper glue_brush steel_rule', (90, 150), S, 24, '0.05 mm feeler gauge enters nowhere; 24 h before stringing', '', '', 'A gap: heat it off with a warm palette knife and fit it again. Never string over a gap.'),
  op('Clamp a hardwood block inside against the bridge plate. Drill 4.8 mm through the bridge holes, top and plate. Ream each hole a little at a time to the taper of your pins. Cut the string slots.', 'drill pin_reamer nut_file', (60, 90), E, 0, 'Pin collar stands about 1 mm proud, then presses home', 'Eye protection.'),
  op('Fit the tuners. Shape the bone nut and saddle.', 'files nut_file drill', (180, 300), S, 0, 'Strings 7.6 mm apart at the nut; saddle stands up without rocking', 'Bone dust: wear a respirator or sand it wet.'),
  op('String up with a light set, .012 to .053, tuned E A D G B E. Bring all six up together: slack, then a tone low, then pitch. Let it settle a week.', 'string_winder strobe_tuner cutters', (30, 60), E, 168, 'Holds pitch overnight; bridge has not lifted; top has not cracked', 'A string under tension can whip. Protect your eyes.', 'Heavier strings overload this top.', 'The bridge lifts or the top sinks: slacken the strings the same day and get advice.'),
 ]),
 dict(kanji='調整', romaji='chosei', name='Calibrate', goal='Measured, in the right order, until it plays in tune everywhere.', ops=[
  op('Tune to pitch. Every measurement below is meaningless unless the strings are at pitch.', 'strobe_tuner hygrometer', (10, 15), E, 0, 'All six within 1 cent; room 40-50% RH'),
  op('Set the neck relief. Hold string 6 down at frets 1 and 14 and read the gap at fret 7. Clockwise tightens the rod and flattens the neck. Go a quarter turn at a time and retune.', 'notched_straightedge feeler_gauges allen_key', (15, 30), E, 0, '0.10-0.25 mm at the middle of the neck', '', '', 'More than one full turn from neutral, or it will not move: stop and ask.'),
  op('Look for a high fret. Only if one rocks: take off the strings, straighten the neck, level and crown that fret, restring, and go back to the first step of this stage.', 'fret_rocker crowning_file', (20, 60), S, 0, 'No rock anywhere'),
  op('Set the action at the 12th fret. Slacken the strings, take out the saddle, mark a pencil line and sand its bottom flat on 120 grit.', 'action_gauge sandpaper', (60, 60), S, 0, 'First build: bass 2.2-2.8 mm, treble 1.5-2.0 mm', 'Bone dust: wear a respirator or sand it wet.', 'Remove twice as much at the saddle as you want at the 12th fret.', 'Less than 2.5 mm of saddle left above the bridge and still too high: stop. That is the neck angle, not the saddle.'),
  op('File the nut slots.', 'nut_file feeler_gauges', (60, 60), S, 0, 'Open strings clear fret 1 by 0.50, 0.45, 0.40, 0.35, 0.30 and 0.25 mm, bass to treble', 'Bone dust: wear a respirator.', '', 'Too low: fill the slot with bone dust and glue, or make a new nut.'),
  op('Compare the 12th-fret harmonic with the fretted note, and file the saddle crown to match.', 'strobe_tuner nut_file', (30, 60), E, 0, 'Within 2 cents on every string', '', 'Fretted note sharp: move the contact point away from the nut. The saddle allows about 1.3 mm either way.'),
  op('Retune and check every number again. Write it in the log.', 'strobe_tuner feeler_gauges action_gauge', (15, 30), E, 0, 'All checks pass twice in a row', '', '', 'One fails: go back to the first one that fails, not the last.'),
 ]),
]

if __name__ == '__main__':
    import numpy as np
    ops = [o for s in STAGES for o in s['ops']]
    lo, hi = (sum(o['minutes'][k] for o in ops) / 60 for k in (0, 1)); wait = sum(o['wait_h'] for o in ops) / 24
    json.dump(STAGES, open(f'{R}/data/process.json', 'w'), ensure_ascii=False, indent=1)
    L = ['# Build procedure: steel-string acoustic guitar', '', f'{len(ops)} operations. Hands-on {lo:.0f}-{hi:.0f} hours for a careful first or second build, plus {wait:.0f} days of waiting if nothing overlaps. Lengths and slot positions are in `PLAN.md`.', '',
         '**Read this first.** Two AI audits found that the earlier version could not be followed to a finished guitar. This version fixes what they found. No luthier has built from it yet, so treat it as a draft plan, not a proven one. Times marked (est.) are estimates. The rest come from `data/craft.json`, read as search extracts and not as opened pages.', '',
         '**Three checks to have an experienced builder make with you:** the top before it is glued on, the neck angle at the dry fit, and the bridge position before it is glued.', '',
         '**Easier first build:** buy bent sides, a slotted fretboard, a shaped bolt-on neck and a finished bridge. That removes the four steps a beginner is most likely to lose a guitar to.', '', '## Tool names', '', '| Name | Meaning |', '|---|---|', *[f"| {k.replace('_', ' ')} | {v} |" for k, v in GLOSSARY.items()], '']
    for i, s in enumerate(STAGES):
        L += [f"## {i}. {s['name']} ({s['kanji']}, {s['romaji']})", '', s['goal'], '']
        for j, o in enumerate(s['ops'], 1):
            a, b = o['minutes']; t = f'{a} min' if a == b else f'{a}-{b} min'
            L += [f"{j}. {o['do']}", f"   - Tools: {', '.join(x.replace('_', ' ') for x in o['tools'])}", f"   - Time: {t}{' (est.)' if o['basis'] == 'E' else ''}" + (f", then wait {o['wait_h']} h" if o['wait_h'] else ''), f"   - Move on when: {o['check']}"]
            for k, n in (('why', 'Why'), ('fail', 'If not'), ('hazard', '**Safety**')):
                if o[k]: L.append(f'   - {n}: {o[k]}')
        L.append('')
    open(f'{R}/docs/PROCESS.md', 'w').write('\n'.join(L))
    # The plan in numbers
    P = ['# Plan in numbers', '', 'All in millimetres, straight from `game/core/geometry.py`. The outline is original and no guitar has been built from it yet. Full-size drawing: `plan/soundboard.svg` and `plan/soundboard.dxf`. Print at 100% and check the 100 mm bar.', '',
         '## Main sizes', '', '| What | mm |', '|---|---|', f'| Scale length, nut to scale line | {G.SCALE:.1f} |', f'| Body length | {G.LENGTH:.0f} |', f"| Upper bout, waist, lower bout | {max(hx(y) for y in range(-150, -60)):.0f}, {min(hx(y) for y in range(-260, -170)):.0f}, {max(hx(y) for y in range(-440, -300)):.0f} |",
         f'| Finished depth at neck, tail | {G.DEPTH_NECK:.0f}, {G.DEPTH_TAIL:.0f} |', f'| Body edge to soundhole centre | {hole:.1f} |', f'| Soundhole diameter | {2 * G.HOLE_R:.0f} |', f'| Body edge to saddle scale line | {sad:.1f} |', '| Dome radius, top and back | 7620, 4570 |', '| Neck width at nut, fret 14 | 44.5, 56.0 |', '',
         '## Fret positions', '', 'Always measure from the nut, never from the last slot.', '', '| Fret | From nut | Fret | From nut |', '|---|---|---|---|', *[f'| {k} | {G.fret_y(k):.2f} | {k + 10} | {G.fret_y(k + 10):.2f} |' for k in range(1, 11)], '',
         '## Top braces, X pattern', '', 'x is across, treble side positive, seen from the front. y is the distance down from the body edge.', '', '| Brace | From x, y | To x, y | Width | Height | Profile |', '|---|---|---|---|---|---|',
         *[f'| {n} | {a[0]:.0f}, {-a[1]:.0f} | {b[0]:.0f}, {-b[1]:.0f} | {w:.1f} | {h:.1f} | {p} |' for n, a, b, w, h, p in G.braces('x')], '', 'Bridge plate, 2.4 mm maple: corners at ' + '; '.join(f'{x:.0f}, {-y:.1f}' for x, y in G.BRIDGE_PLATE) + '.', '',
         '## Outline, right half', '', '| y from body edge | Half width | y | Half width |', '|---|---|---|---|', *[f'| {y} | {G.half_width(-y):.1f} | {y + 245} | {G.half_width(-y - 245):.1f} |' for y in range(5, 250, 15)], '']
    open(f'{R}/docs/PLAN.md', 'w').write('\n'.join(P))
    os.makedirs(f'{R}/plan', exist_ok=True)
    o = G.outline(720); W, H = 420, 560; tx = lambda p: (p[0] + W / 2, -p[1] + 30)
    path = lambda p, c=True: 'M' + 'L'.join(f'{x:.2f} {y:.2f}' for x, y in map(tx, p)) + ('Z' if c else '')
    def quad(a, b, w):
        a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]) * w / 2; return [a + n, b + n, b - n, a - n]
    q = [(path(o), '#000', .5), (path([(-190, 0), (190, 0)], False), '#999', .2), (path([(0, 15), (0, -510)], False), '#999', .2), (path([(-90, -sad), (90, -sad)], False), '#c00', .3), (path(G.BRIDGE_PLATE), '#07a', .3), *[(path(quad(a, b, w)), '#333', .3) for _, a, b, w, _, _ in G.braces('x')], (path([(-50, -505), (50, -505)], False), '#000', .8)]
    c = tx((0, G.HOLE_Y)); lab = [(tx((3, -sad + 2)), 'saddle scale line'), (tx((-50, -512)), '100 mm check bar'), (tx((3, 3)), 'body edge, fret 14')]
    open(f'{R}/plan/soundboard.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" fill="none"><rect width="{W}" height="{H}" fill="#fff"/>' + ''.join(f'<path d="{d}" stroke="{k}" stroke-width="{w}"/>' for d, k, w in q) + f'<circle cx="{c[0]}" cy="{c[1]:.2f}" r="{G.HOLE_R}" stroke="#000" stroke-width=".5"/>' + ''.join(f'<text x="{x:.1f}" y="{y:.1f}" font-size="4" font-family="sans-serif" fill="#000">{t}</text>' for (x, y), t in lab) + '</svg>\n')
    D = ['0', 'SECTION', '2', 'HEADER', '9', '$INSUNITS', '70', '4', '0', 'ENDSEC', '0', 'SECTION', '2', 'ENTITIES']
    def line(a, b, l): D.extend(['0', 'LINE', '8', l, '10', f'{a[0]:.3f}', '20', f'{a[1]:.3f}', '11', f'{b[0]:.3f}', '21', f'{b[1]:.3f}'])
    def loop(p, l): [line(p[i], p[(i + 1) % len(p)], l) for i in range(len(p))]
    loop(o, 'OUTLINE'); D += ['0', 'CIRCLE', '8', 'SOUNDHOLE', '10', '0', '20', f'{G.HOLE_Y:.3f}', '40', f'{G.HOLE_R}']; [loop(quad(a, b, w), 'BRACES') for _, a, b, w, _, _ in G.braces('x')]; loop(G.BRIDGE_PLATE, 'BRIDGE_PLATE'); line((-90, -sad), (90, -sad), 'SADDLE'); line((0, 0), (0, -G.LENGTH), 'CENTRE')
    open(f'{R}/plan/soundboard.dxf', 'w').write('\n'.join(D + ['0', 'ENDSEC', '0', 'EOF']) + '\n')
    print(f'{lo:.0f}-{hi:.0f} h hands-on, {wait:.0f} days waiting, {len(ops)} operations, {len(STAGES)} stages')
