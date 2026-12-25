// Sharpening: sharpening the plane iron and the chisels. PLACEHOLDER: one block to press on.
// Drawing and hands only. Every number comes from sim/include/kobo/st_togi.h. The contract is docs/STATIONS.md.
import {guideOf} from './guide.js';
export const ON = false;                                                    // true shows this station to the player. While it is false, open the page with ?st=togi to work on it
export function togiBench(kit, own) {
  const {THREE, S, W, TOP, live, el, btn, M, li} = kit, {x, json} = own, guide = guideOf(kit, own.guide);
  const A = S.togi = {st: null}, G = new THREE.Group(), LONG = 0.21, WIDE = 0.07, HIGH = 0.025; G.position.set(0, .3, TOP); G.visible = false; W.add(G);
  x.togi_new(1 + Math.random() * 9998 | 0);
  const log = own.keeper({pack: x.togi_pack, unpack: x.togi_unpack, after: redraw});   // undo, save and load, all from the core's own io function
  function ready() { const o = live.togi_block; o.visible = true; G.add(o); redraw(); }
  function redraw() { A.st = json(x.togi_state()); }

  // ---------- paper ----------
  const slip = () => ({name: 'Sharpening', html: `<div class="big">${A.st.strokes}<small> strokes</small></div><p>This bench is still being built.</p><dl>${li('Shop clock', kit.N1(A.st.min) + ' min')}</dl>`, judge: A.st.strokes ? () => kit.stamp(json(x.togi_grade()), 3) : null});
  const tray = (t, T) => T.append(el('p', {textContent: 'Press on the stone. Each press counts as one stroke.'}), btn('How it is done', () => guide(t)), btn('Undo', log.back));

  // ---------- hands ----------
  let hand = false, dip = 0; const at = () => kit.local(G, HIGH), on = h => !!h && Math.abs(h.x) < LONG / 2 && Math.abs(h.y) < WIDE / 2;
  return {name: 'togi', label: 'Sharpen', kanji: '研', tools: [['togi_try', '研', 'Try']],
    // Where it stands in the build: before which tool of the old benches, which of its tools stand there, the stage, and which steps of that stage in data/process.json it lets you do by hand (counted from 0)
    place: [{before: 'rive', tools: ['togi_try'], stage: 0, ops: [0]}],
    hold: {togi_try: 'Point at the stone with the {LS} and press {RT}.'},
    ready, slip, tray, redraw, guide, back: log.back, save: log.save, load: log.load,
    // What the other benches may know of your work, or null if nothing is made yet. iron and chisel: how much of the set cut the edge really takes, 1 is as sharp as the shop's. The soundboard's plane and chisel read them already
    results: () => A.st.strokes ? {iron: Math.min(1, .5 + .05 * A.st.strokes), chisel: Math.min(1, .5 + .05 * A.st.strokes)} : null,
    elsewhere(bench, tool) {},                                              // another bench has come up: show or hide what your finished work leaves on the guitar
    enter() { G.visible = true; redraw(); }, leave() { G.visible = false; hand = false; },
    down() { if (!on(at())) return false; log.snap(); x.togi_stroke(1); hand = true; dip = 1; kit.play(kit.scrape, .2); redraw(); kit.slip(); return true; },
    move() { M.h = at(); },
    up() { if (!hand) return; hand = false; kit.keep(); kit.slip(); kit.tray(); const a = json(x.togi_advice())[0]; if (a) kit.say([a.what, a.why + ' ' + a.fix], a.s > 1); },
    cursor() { return on(M.h) ? {c: kit.clamp(A.st.strokes / 10, .02, 1), t: A.st.strokes + ' strokes', w: true} : null; },
    at, grip(t) { return {how: 'glide', k: t, home: [0, 0]}; },
    view() { return {at: [0, .3, TOP + HIGH / 2], size: [.36, .24]}; },
    frame(dt) { kit.board.visible = false; dip *= Math.exp(-dt * 12); live.togi_block.position.z = -.002 * dip; }};
}
