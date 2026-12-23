// Workshop sounds, synthesised on the spot so the page loads no audio files.
let ctx = null, noise = null;
export const sound = { on: true };

function ready() {
  if (!sound.on) return null;
  const A = window.AudioContext ?? window.webkitAudioContext;
  if (!A) return null;
  if (!ctx) {
    ctx = new A();
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = noise.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  }
  if (ctx.state === 'suspended') ctx.resume().catch(() => {});
  return ctx;
}

// a short burst of filtered noise, with an optional ringing tone
function hit(at, { f = 2400, q = 3, len = .04, vol = .3, ring = 0, rv = .1, rl = .12 }) {
  const t = ctx.currentTime + at, s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = noise; b.type = 'bandpass'; b.frequency.value = f; b.Q.value = q;
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.0008, t + len);
  s.connect(b).connect(g).connect(ctx.destination);
  s.start(t, Math.random() * .8, len + .02);
  if (ring) {
    const o = ctx.createOscillator(), h = ctx.createGain();
    o.type = 'triangle'; o.frequency.value = ring;
    h.gain.setValueAtTime(rv, t); h.gain.exponentialRampToValueAtTime(.0006, t + rl);
    o.connect(h).connect(ctx.destination); o.start(t); o.stop(t + rl + .02);
  }
}
function hum(at, len, f0, f1, vol) {
  const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain(), b = ctx.createBiquadFilter();
  o.type = 'sawtooth'; o.frequency.setValueAtTime(f0, t); o.frequency.linearRampToValueAtTime(f1, t + len);
  b.type = 'lowpass'; b.frequency.value = 1400;
  g.gain.setValueAtTime(.0008, t); g.gain.linearRampToValueAtTime(vol, t + .05); g.gain.setValueAtTime(vol, t + len - .06); g.gain.linearRampToValueAtTime(.0008, t + len);
  o.connect(b).connect(g).connect(ctx.destination); o.start(t); o.stop(t + len + .02);
}

const KIT = {
  impact: d => { hum(0, d, 140, 260, .05); for (let t = .02; t < d - .02; t += .042) hit(t, { f: 1900, q: 2, len: .03, vol: .34, ring: 900 + Math.random() * 120, rv: .05, rl: .05 }); },
  turn: d => { for (let t = 0; t < d; t += .034) if ((t % .3) > .13) hit(t, { f: 4200, q: 8, len: .014, vol: .22 }); },
  spin: d => { for (let t = 0; t < d; t += .09) hit(t, { f: 900, q: 1.5, len: .05, vol: .05 }); },
  pry: () => { hit(.12, { f: 1500, q: 2, len: .05, vol: .5 }); hit(.13, { f: 420, q: 2, len: .07, vol: .4 }); },
  squeeze: () => { hit(.02, { f: 3000, q: 5, len: .03, vol: .15 }); hit(.2, { f: 2200, q: 4, len: .04, vol: .25 }); },
  strike: d => { hit(d * .55, { f: 1300, q: 1.4, len: .09, vol: .7, ring: 640, rv: .2, rl: .35 }); },
  cut: d => { hum(0, d, 420, 520, .05); for (let t = 0; t < d; t += .02) hit(t, { f: 5200, q: 1, len: .03, vol: .10 }); },
  pull: () => { hit(.1, { f: 500, q: 1, len: .2, vol: .2 }); },
  heavy: d => { hum(0, d, 70, 84, .08); for (let t = 0; t < d; t += .22) hit(t, { f: 700, q: 3, len: .05, vol: .12 }); },
  drain: d => { for (let t = 0; t < d; t += .05) hit(t, { f: 500 + Math.random() * 700, q: 4, len: .08, vol: .09 }); },
  hand: () => { hit(.05, { f: 2600, q: 3, len: .025, vol: .2 }); },
  drop: () => { hit(0, { f: 6000, q: 6, len: .02, vol: .12, ring: 3300 + Math.random() * 900, rv: .03, rl: .10 }); },
  set: () => { hit(0, { f: 260, q: 1.2, len: .10, vol: .5 }); hit(.02, { f: 1100, q: 2, len: .05, vol: .2 }); },
  click: () => { hit(0, { f: 3400, q: 9, len: .02, vol: .5 }); hit(.03, { f: 2100, q: 7, len: .02, vol: .35 }); }
};
export function play(kind, dur = .4) { if (ready()) KIT[kind]?.(dur); }
