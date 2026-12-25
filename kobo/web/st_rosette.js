// The rosette: cutting the channel and laying in the rosette. PLACEHOLDER: one block to press on.
// Drawing and hands only. Every number comes from sim/include/kobo/st_rosette.h. The contract is docs/STATIONS.md.
import {guideOf} from './guide.js';
export const ON = false;                                                    // true shows this station to the player. While it is false, open the page with ?st=rosette to work on it
export function rosetteBench(kit, own) {
  const {THREE, S, W, TOP, live, el, btn, M, li} = kit, {x, json} = own, guide = guideOf(kit, own.guide);
  const A = S.rosette = {st: null}, G = new THREE.Group(), LONG = 0.18, WIDE = 0.18, HIGH = 0.005; G.position.set(0, .3, TOP); G.visible = false; W.add(G);
  x.rosette_new(1 + Math.random() * 9998 | 0);
  const log = own.keeper({pack: x.rosette_pack, unpack: x.rosette_unpack, after: redraw});   // undo, save and load, all from the core's own io function
  function ready() { const o = live.rosette_block; o.visible = true; G.add(o); redraw(); }
  function redraw() { A.st = json(x.rosette_state()); }

  // ---------- paper ----------
  const slip = () => ({name: 'The rosette', html: `<div class="big">${A.st.strokes}<small> strokes</small></div><p>This bench is still being built.</p><dl>${li('Shop clock', kit.N1(A.st.min) + ' min')}</dl>`, judge: A.st.strokes ? () => kit.stamp(json(x.rosette_grade()), 3) : null});
  const tray = (t, T) => T.append(el('p', {textContent: 'Press on the board. Each press counts as one stroke.'}), btn('How it is done', () => guide(t)), btn('Undo', log.back));

  // ---------- hands ----------
  let hand = false, dip = 0; const at = () => kit.local(G, HIGH), on = h => !!h && Math.abs(h.x) < LONG / 2 && Math.abs(h.y) < WIDE / 2;
  return {name: 'rosette', label: 'Rosette', kanji: '輪', tools: [['rosette_try', '輪', 'Try']],
    // Where it stands in the build: before which tool of the old benches, which of its tools stand there, the stage, and which steps of that stage in data/process.json it lets you do by hand (counted from 0)
    place: [{before: 'hole', tools: ['rosette_try'], stage: 3, ops: [2]}],
    hold: {rosette_try: 'Point at the board with the {LS} and press {RT}.'},
    ready, slip, tray, redraw, guide, back: log.back, save: log.save, load: log.load,
    // What the other benches may know of your work, or null if nothing is made yet. own: true once your own rosette lies in the top. The soundboard then stops drawing the shop's ring, and you draw yours in elsewhere()
    results: () => A.st.strokes ? {own: false} : null,
    elsewhere(bench, tool) {},                                              // another bench has come up: show or hide what your finished work leaves on the guitar
    enter() { G.visible = true; redraw(); }, leave() { G.visible = false; hand = false; },
    down() { if (!on(at())) return false; log.snap(); x.rosette_stroke(1); hand = true; dip = 1; kit.play(kit.scrape, .2); redraw(); kit.slip(); return true; },
    move() { M.h = at(); },
    up() { if (!hand) return; hand = false; kit.keep(); kit.slip(); kit.tray(); const a = json(x.rosette_advice())[0]; if (a) kit.say([a.what, a.why + ' ' + a.fix], a.s > 1); },
    cursor() { return on(M.h) ? {c: kit.clamp(A.st.strokes / 10, .02, 1), t: A.st.strokes + ' strokes', w: true} : null; },
    at, grip(t) { return {how: 'glide', k: t, home: [0, 0]}; },
    view() { return {at: [0, .3, TOP + HIGH / 2], size: [.36, .24]}; },
    frame(dt) { kit.board.visible = false; dip *= Math.exp(-dt * 12); live.rosette_block.position.z = -.002 * dip; }};
}
