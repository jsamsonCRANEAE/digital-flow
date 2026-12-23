"""The build procedure. Single source for the simulator's shop clock and for docs/PROCESS.md.  Run: python data/process_src.py

Each operation: text, tools, hands-on minutes (low, high), basis, waiting hours, acceptance check, hazard.
basis: S = figure from data/craft.json (search-extract sourced), E = our estimate, no published figure found.
Times are for a practised hand builder.
"""
import json, os
S, E = 'S', 'E'
def op(do, tools, mins, basis, wait=0, check='', hazard='', why=''):
    return dict(do=do, tools=tools.split(), minutes=list(mins), basis=basis, wait_h=wait, check=check, hazard=hazard, why=why)

STAGES = [
 dict(kanji='選木', romaji='senboku', name='Choose the wood', goal='A dry, quartersawn, matched top set and a back-and-sides set, settled to the shop.', ops=[
  op('Check the shop air. Hold 45% relative humidity, within 40-50%, for the whole build.', 'hygrometer', (5, 10), E, 0, '40-50% RH on a checked hygrometer', '', 'Wood glued up damp shrinks later and cracks.'),
  op('Read the end grain: rings near vertical (quartersawn), lines straight along the full length, no runout.', 'loupe', (15, 30), E, 0, 'Rings within about 10 degrees of vertical', '', 'Cross-grain stiffness collapses when the rings lean.'),
  op('Weigh and measure the blank for density, then flex and tap it. Hold at a node, tap at an antinode.', 'digital_caliper scale tuning_fork', (15, 30), E, 0, 'Density and tap tone recorded', '', 'You are choosing stiffness for weight, not a species name.'),
  op('Sticker the boards in the shop until their weight stops changing.', 'scale', (5, 10), E, 168, 'Same weight on two checks a few days apart, about 8.5% moisture at 45% RH'),
 ]),
 dict(kanji='矧ぎ', romaji='hagi', name='Join the bookmatch', goal='Two mirrored leaves become one plate with an invisible seam.', ops=[
  op('Open the leaves like a book and put the tighter grain at the centre.', 'kiridashi', (5, 15), E, 0, 'Grain mirrors across the seam'),
  op('Plane both edges together on the shooting board, pulling the kanna.', 'kanna shooting_board', (2, 15), S, 0, 'No light through the closed joint held to a window'),
  op('Glue the seam and wedge it flat.', 'glue_pot wedges', (30, 60), E, 24, 'Even squeeze-out; 30-60 min clamped, 24 h before planing', '', 'Titebond gives 4-6 min open time; hot hide glue about 1-2 min.'),
  op('Join the back the same way, with a centre strip.', 'kanna glue_pot wedges', (120, 120), S, 24, 'No light through the joint'),
 ]),
 dict(kanji='鉋', romaji='kanna', name='Plane to thickness', goal='The top reaches the thickness its own stiffness asks for.', ops=[
  op('Flatten the show face with a finely set kanna, working with the grain.', 'kanna planing_stop', (30, 60), E, 0, 'Straightedge shows no light'),
  op('Turn it over and plane the inside face down in stages. Measure every few passes.', 'kanna thickness_caliper', (45, 120), E, 0, 'Steel-string top 2.4-3.3 mm; thinner only if the plate is stiff', '', 'Bending stiffness goes with the cube of thickness: 10% thinner is 27% less stiff.'),
  op('Test stiffness: load the plate and read the dip.', 'deflection_jig', (10, 20), E, 0, 'Compare with your own record of past tops', '', 'Published load and dip targets are only weakly sourced. Your own log is the reference.'),
  op('Plane the back to about 2.6 mm and the sides to 2.0-2.2 mm.', 'kanna thickness_caliper', (60, 150), E, 0, 'Back even within 0.1 mm; sides 2.0-2.2 mm', 'Rosewood, ebony and cedar dust are sensitisers. Extract the dust and wear a respirator.'),
 ]),
 dict(kanji='挽き', romaji='hiki', name='Inlay the rosette, saw the outline', goal='Rosette in, soundhole open, plate sawn just outside the line.', ops=[
  op('Mark the centreline, outline, soundhole centre and bridge line.', 'sashigane sumitsubo kiridashi', (20, 40), E, 0, 'Saddle line one scale length plus compensation from the nut'),
  op('Cut the rosette channel, inlay the rosette, glue it and level it.', 'nomi_6 scraper', (120, 120), S, 24, 'Flush to the touch'),
  op('Cut the soundhole.', 'mawashibiki', (120, 120), S, 0, '100-102 mm across, clear of the rosette'),
  op('Saw the outline 3-5 mm outside the line, on the pull stroke.', 'mawashibiki', (30, 60), E, 0, 'Line still visible all round'),
 ]),
 dict(kanji='力木', romaji='chikaragi', name='Brace the top and back', goal='Quartersawn spruce braces, radiused and glued.', ops=[
  op('Split and saw the brace stock so the rings run vertically.', 'nomi_24 ryoba kanna', (120, 120), S, 0, 'No runout; rings vertical'),
  op('Shape the undersides to the dome: about 7.6 m radius for the top, 4.6 m for the back.', 'kanna radius_dish', (45, 90), E, 0, 'Brace meets the dish with no light'),
  op('Half-lap the X so both legs interlock tightly.', 'dozuki nomi_6 nomi_12', (30, 60), E, 0, 'Hand-tight, flush at the crossing', '', 'A loose lap is a hinge under the bridge.'),
  op('Check the air is 40-50% RH, or slightly drier, and glue the X.', 'glue_pot go_bar_deck go_bar hygrometer', (60, 60), S, 1, '30-60 min clamped, continuous thin squeeze-out', '', 'Braces glued in damp air flatten the dome later.'),
  op('Glue the bridge plate, transverse brace, tone bars and finger braces.', 'glue_pot go_bar_deck go_bar', (60, 60), S, 24, '24 h before carving'),
  op('Brace the back.', 'glue_pot go_bar_deck go_bar', (120, 120), S, 24, 'Back holds its arch'),
 ]),
 dict(kanji='響', romaji='hibiki', name='Voice the top', goal='Take away only the wood that is holding the sound back.', ops=[
  op('Carve the braces to rough profile. Taper the ends to about 2.5 mm.', 'nomi_24 small_kanna', (90, 180), S, 0, 'Ends about 2.5 mm where they meet the lining'),
  op('Support the plate at its nodes, drive it and watch the sand settle.', 'tone_generator sand', (30, 60), E, 0, 'Ring mode closes in the lower bout'),
  op('Shave, tap, listen, write it down. Repeat.', 'small_kanna microphone', (60, 120), E, 0, 'Peaks recorded for this top; stop when each pass changes little', '', 'A brace planed from 6.0 to 4.5 mm keeps only 42% of its stiffness. You cannot put it back.'),
 ]),
 dict(kanji='曲げ', romaji='mage', name='Bend the sides', goal='Two flat strips take the shape of the mould.', ops=[
  op('Mark the waist and bouts on each strip. Soak plain wood; only mist figured wood.', 'bucket kiridashi', (15, 40), E, 0, 'Waist lines match the mould'),
  op('Heat the iron to 175-200 C. Bend the waist first, then the lower and upper bouts.', 'bending_iron', (300, 720), S, 48, 'Sits in the mould without force', 'Burn hazard. Keep the wood moving or it scorches.', 'Moist lignin softens near 80-100 C and sets again as it cools.'),
  op('Clamp the sides in the mould to dry.', 'mould cam_clamp', (60, 60), S, 24, 'No springback when released'),
 ]),
 dict(kanji='箱', romaji='hako', name='Close the box', goal='Blocks, linings, top and back become one body.', ops=[
  op('Glue in the neck block and tail block.', 'glue_pot cam_clamp', (300, 300), S, 12, 'Square to the centreline'),
  op('Trim the sides to the dome: 86 mm deep at the neck, 105 mm at the tail.', 'small_kanna radius_dish', (60, 60), S, 0, 'Rim touches the dish all round'),
  op('Glue in the kerfed linings and side supports.', 'spool_clamp glue_pot', (240, 240), S, 12, 'No gaps'),
  op('Glue on the top.', 'spool_clamp glue_pot', (120, 180), S, 24, 'Even clamp pressure, brace ends seated'),
  op('Sign the inside. Glue on the back.', 'spool_clamp glue_pot', (120, 180), S, 24, 'Even squeeze-out all round'),
  op('Rout the edges and fit purfling and binding.', 'nomi_6 scraper rope', (300, 420), S, 24, 'No gap at the waist'),
 ]),
 dict(kanji='棹', romaji='sao', name='Neck and frets', goal='A straight neck at the right angle, with twenty level frets.', ops=[
  op('Rough out the neck, fit the truss rod, and cut the joint.', 'ryoba nomi_12 kanna', (900, 900), S, 0, 'Rod turns freely'),
  op('Set the neck angle by trimming the heel.', 'nomi_24 straightedge', (180, 180), S, 0, 'Straightedge along the fret plane just meets the top of the bridge', '', 'This one check decides whether the finished guitar can have low action.'),
  op('Slot the fretboard from the formula, radius it, and glue it on.', 'dozuki radius_block', (240, 240), S, 12, 'Each slot within 0.1 mm of position, measured from the nut'),
  op('Carve the neck and let it rest.', 'kanna scraper', (60, 120), S, 480, 'Still straight after resting'),
  op('Press or tap in the frets, then level, crown and polish.', 'fret_hammer fret_rocker', (120, 240), S, 0, 'Fret rocker finds no high fret'),
 ]),
 dict(kanji='塗り', romaji='nuri', name='Finish', goal='The thinnest film that protects the wood.', ops=[
  op('Mask the bridge and fretboard areas. Scrape, sand and fill the pores.', 'scraper', (240, 480), E, 24, 'No scratches under a raking light'),
  op('Wipe on thin coats of urushi, curing each one in the damp cabinet.', 'hake tampo urushi_bowl', (240, 480), E, 144, 'Each coat dry before the next: 1-2 days at 20-28 C, 65-85% RH', 'Raw urushi causes severe allergic dermatitis. Beginners should use shellac or a hard-wax oil.', 'Urushi hardens by an enzyme that needs damp air.'),
  op('Return the guitar to 45% RH and let the finish harden.', 'hygrometer', (5, 5), E, 672, 'A fingernail leaves no mark', '', 'The damp cabinet swells the wood. Bring it down slowly.'),
  op('Level and polish.', 'tampo', (120, 240), E, 0, 'Even reflection'),
 ]),
 dict(kanji='弦', romaji='gen', name='Bridge and strings', goal='The guitar comes up to 714 newtons for the first time.', ops=[
  op('Locate the bridge from the scale length, not from the body. Scrape the finish under it to bare wood.', 'sashigane scraper', (45, 90), E, 0, 'Saddle setback about 1.6 mm treble, 4.0 mm bass, and square to the centreline'),
  op('Glue and clamp the bridge.', 'glue_pot cam_clamp', (60, 60), S, 24, 'No gap at the wings; 24 h before stringing'),
  op('Fit the tuners, nut, saddle and pins.', 'nut_file nomi_6', (360, 480), S, 0, 'Pins seat; saddle fits without rocking'),
  op('String up in steps and tune to pitch. Let it settle.', 'string_winder strobe_tuner cutters', (30, 60), E, 168, 'Holds pitch overnight', 'A string under tension can whip. Protect your eyes.', 'Bring all six up together so the neck loads evenly.'),
 ]),
 dict(kanji='調整', romaji='chosei', name='Calibrate', goal='Measured, in the right order, until it plays in tune everywhere.', ops=[
  op('Tune to pitch. Every measurement below is meaningless unless the strings are at pitch.', 'strobe_tuner hygrometer', (10, 15), E, 0, 'All six within 1 cent; room 45-55% RH'),
  op('Set the neck relief with the truss rod, in quarter turns.', 'notched_straightedge feeler_gauges allen_key', (15, 30), E, 0, '0.10 mm at the middle of the neck (0.08-0.20 mm)'),
  op('Find and level any high fret.', 'fret_rocker', (60, 60), S, 0, 'No rock anywhere'),
  op('Set the action at the 12th fret by taking wood off the bottom of the saddle.', 'action_gauge', (60, 60), S, 0, 'Bass 2.0-2.3 mm, treble 1.4-1.65 mm', '', 'Remove twice as much at the saddle as you want at the 12th fret.'),
  op('File the nut slots.', 'nut_file feeler_gauges', (60, 60), S, 0, 'Open string clears fret 1 by about 0.5 mm bass, 0.25 mm treble'),
  op('Compare the 12th-fret harmonic with the fretted note, and file the saddle crown to match.', 'strobe_tuner nut_file', (30, 60), E, 0, 'Within 2 cents on every string', '', 'Fretted note sharp: move the contact point away from the nut.'),
  op('Retune and check every number again. Write it in the log.', 'strobe_tuner feeler_gauges action_gauge', (15, 30), E, 0, 'All checks pass twice in a row'),
 ]),
]

if __name__ == '__main__':
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    lo = sum(o['minutes'][0] for s in STAGES for o in s['ops']) / 60
    hi = sum(o['minutes'][1] for s in STAGES for o in s['ops']) / 60
    wait = sum(o['wait_h'] for s in STAGES for o in s['ops']) / 24
    json.dump(STAGES, open(f'{root}/data/process.json', 'w'), ensure_ascii=False, indent=1)
    L = ['# Build procedure: steel-string acoustic guitar', '', f'Hands-on {lo:.0f}-{hi:.0f} hours for a practised hand builder, plus {wait:.0f} days of waiting if nothing overlaps.',
         '', 'Times marked (est.) are our estimates. The rest come from `data/craft.json`, gathered from search extracts, not from opened source pages.', '']
    for i, s in enumerate(STAGES, 1):
        L += [f"## {i}. {s['name']} ({s['kanji']}, {s['romaji']})", '', s['goal'], '']
        for j, o in enumerate(s['ops'], 1):
            a, b = o['minutes']
            t = f'{a} min' if a == b else f'{a}-{b} min'
            L += [f"{j}. {o['do']}", f"   - Tools: {', '.join(x.replace('_', ' ') for x in o['tools'])}", f"   - Time: {t}{' (est.)' if o['basis'] == 'E' else ''}" + (f", then wait {o['wait_h']} h" if o['wait_h'] else ''), f"   - Move on when: {o['check']}"]
            if o['why']: L.append(f"   - Why: {o['why']}")
            if o['hazard']: L.append(f"   - **Safety:** {o['hazard']}")
        L.append('')
    open(f'{root}/docs/PROCESS.md', 'w').write('\n'.join(L))
    print(f'{lo:.0f}-{hi:.0f} h hands-on, {wait:.0f} days waiting, {sum(len(s["ops"]) for s in STAGES)} operations')
