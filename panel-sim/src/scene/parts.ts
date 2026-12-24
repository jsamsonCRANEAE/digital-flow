import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import type { Dev, PartDef } from '../types';

/** Procedural part models in millimetres, front facing +z, origin at the centre of the mounting face. */
export interface PartView {
  group: THREE.Group;
  /** Lamps by state key. */
  leds: { key: string; mat: THREE.MeshStandardMaterial; color: THREE.Color; gain: number }[];
  /** Called every frame with the part's live state. */
  move?: (st: Record<string, any>, dt: number) => void;
  body: THREE.Object3D[];
}

const M = (c: string, rough = 0.6, metal = 0, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: metal, ...o });
export const MAT = {
  din: M('#c9ccd0', 0.35, 0.9), alu: M('#b9bec4', 0.42, 0.85), steel: M('#8d9399', 0.45, 0.8), dark: M('#23262a', 0.55), black: M('#141517', 0.5), grey: M('#6f767e', 0.6),
  light: M('#d6d9dc', 0.55), white: M('#f1f1ee', 0.5), ni: M('#33383d', 0.5, 0.35), niface: M('#c6c9cb', 0.45, 0.55), screw: M('#d8d2c2', 0.3, 0.95), brass: M('#c79a3b', 0.32, 0.95),
  green: M('#3f7d58', 0.55), orange: M('#dd7a1e', 0.5), yellow: M('#f2c413', 0.5), red: M('#c21a17', 0.38), blue: M('#1f4f9e', 0.5), clear: M('#cfd8dc', 0.12, 0, { transparent: true, opacity: 0.35 }), copper: M('#b87333', 0.35, 0.9), motor: M('#2f5d7c', 0.45, 0.25),
};
const boxG = new Map<string, THREE.BufferGeometry>();
const rbox = (w: number, h: number, d: number, r = 1.2) => { const k = [w, h, d, r].join(); let g = boxG.get(k); if (!g) boxG.set(k, (g = r > 0 ? new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.1, h / 2.1, d / 2.1)) : new THREE.BoxGeometry(w, h, d))); return g; };
const cylG = new Map<string, THREE.BufferGeometry>();
const cylg = (r1: number, r2: number, h: number, s: number) => { const k = [r1, r2, h, s].join(); let g = cylG.get(k); if (!g) cylG.set(k, (g = new THREE.CylinderGeometry(r1, r2, h, s))); return g; };

class K {
  g = new THREE.Group(); leds: PartView['leds'] = []; body: THREE.Object3D[] = []; move?: PartView['move'];
  add(geo: THREE.BufferGeometry, m: THREE.Material, x = 0, y = 0, z = 0, parent: THREE.Object3D = this.g) { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; parent.add(o); this.body.push(o); return o; }
  box(w: number, h: number, d: number, m: THREE.Material, x = 0, y = 0, z = 0, r = 1.2, parent?: THREE.Object3D) { return this.add(rbox(w, h, d, r), m, x, y, z + d / 2, parent); }
  /** Cylinder along an axis. */
  cyl(r: number, h: number, m: THREE.Material, x = 0, y = 0, z = 0, ax: 'x' | 'y' | 'z' = 'z', r2 = r, s = 28, parent?: THREE.Object3D) { const o = this.add(cylg(r2, r, h, s), m, x, y, z, parent); if (ax === 'z') o.rotation.x = Math.PI / 2; if (ax === 'x') o.rotation.z = -Math.PI / 2; return o; }
  led(key: string, color: string, x: number, y: number, z: number, r = 1.3, gain = 3) { const mat = M('#2a2d2f', 0.4, 0, { emissive: color, emissiveIntensity: 0 }); this.add(cylg(r, r, 0.8, 12), mat, x, y, z).rotation.x = Math.PI / 2; this.leds.push({ key, mat, color: new THREE.Color(color), gain }); }
  glow(o: THREE.Mesh, key: string, color: string, gain = 1.6) { const mat = (o.material as THREE.MeshStandardMaterial).clone(); mat.emissive = new THREE.Color(color); mat.emissiveIntensity = 0; o.material = mat; this.leds.push({ key, mat, color: mat.emissive, gain }); }
  /** Printed face. draw() works in millimetres with y down. */
  face(w: number, h: number, x: number, y: number, z: number, bg: string | null, draw: (c: CanvasRenderingContext2D) => void, parent?: THREE.Object3D) {
    const px = Math.min(14, 1024 / Math.max(w, h)), cv = document.createElement('canvas'); cv.width = Math.ceil(w * px); cv.height = Math.ceil(h * px);
    const c = cv.getContext('2d')!; c.scale(px, px); if (bg) { c.fillStyle = bg; c.fillRect(0, 0, w, h); }
    c.textBaseline = 'middle'; draw(c);
    const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const o = this.add(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: 0.6, transparent: !bg }), x, y, z, parent); o.castShadow = false; return o;
  }
  done(): PartView { return { group: this.g, leds: this.leds, move: this.move, body: this.body }; }
}
const text = (c: CanvasRenderingContext2D, s: string, x: number, y: number, size: number, col = '#1b1d1f', w = 600, al: CanvasTextAlign = 'left', max?: number) => { c.font = `${w} ${size}px Inter, "Helvetica Neue", Arial, sans-serif`; c.fillStyle = col; c.textAlign = al; c.fillText(s, x, y, max); };

/** White adhesive tag with the device designation, as on a real panel. */
const tag = (k: K, id: string, x: number, y: number, z: number, size = 5) => { const w = Math.max(10, id.length * size * 0.72 + 3); k.face(w, size + 2.4, x, y, z, '#fbfbf8', c => { c.strokeStyle = '#9aa0a5'; c.lineWidth = 0.25; c.strokeRect(0.15, 0.15, w - 0.3, size + 2.1); text(c, id, w / 2, (size + 2.7) / 2, size, '#0d0e0f', 700, 'center', w - 1.5); }); };

type Look = (k: K, p: PartDef, d: Dev, P: Record<string, any>) => void;
const LOOKS: Record<string, Look> = {
  crio(k, p, d, P) {
    const [w, h, dp] = p.size, cw = w - P.slots * P.pitch - 4;
    k.box(w, h, 38, MAT.ni, 0, 0, 0, 2); k.box(cw, h, dp - 38, MAT.ni, -w / 2 + cw / 2, 0, 38, 2);
    k.box(w - cw, 6, dp - 52, MAT.ni, cw / 2, h / 2 - 3, 38, 1); k.box(w - cw, 6, dp - 52, MAT.ni, cw / 2, -h / 2 + 3, 38, 1);
    const fx = -w / 2 + cw / 2;
    k.face(cw - 3, h - 4, fx, 0, dp + 0.2, '#c9cccd', c => {
      text(c, 'NATIONAL INSTRUMENTS', 2, 4, 2.3, '#24282c', 700, 'left', cw - 7); text(c, p.mpn, 2, 8.5, 4, '#0c0d0e', 700, 'left', cw - 7); text(c, 'CompactRIO', 2, 13, 2.6, '#444b52', 500);
      ['POWER', 'STATUS', 'USER1', 'FPGA'].forEach((s, i) => text(c, s, 6, 18.5 + i * 3.8, 1.9, '#24282c'));
      c.fillStyle = '#15171a'; for (const y of [35, 48]) { c.fillRect(cw - 21, y, 14, 11); c.fillStyle = '#c9a54a'; for (let q = 0; q < 8; q++) c.fillRect(cw - 18.6 + q * 1.2, y + 1, 0.6, 2.5); c.fillStyle = '#15171a'; }
      c.fillRect(cw - 16, 62, 9, 3.4); c.fillRect(cw - 16, 69, 9, 3.4); text(c, 'USB', cw - 11.5, 76, 1.9, '#24282c', 600, 'center');
    });
    k.led('on', '#27e06b', -w / 2 + 4.6, h / 2 - 20.6, dp + 0.5, 0.9); k.led('dead', '#ff5a2a', -w / 2 + 4.6, h / 2 - 24.4, dp + 0.5, 0.9); k.led('run', '#ffd23a', -w / 2 + 4.6, h / 2 - 28.2, dp + 0.5, 0.9); k.led('run', '#27e06b', -w / 2 + 4.6, h / 2 - 32, dp + 0.5, 0.9);
    k.box(12, 30, 8, MAT.green, -w / 2 + 9, -14, 40 + 70 - 8 + 0, 0.8);
    for (let s = 0; s < P.slots; s++) { const x = P.slot0 + (s + 0.5) * P.pitch; k.box(18, 62, 1.5, MAT.black, x, 0, 38, 0.4); k.face(8, 4, x, h / 2 - 3, dp - 13.6, null, c => text(c, String(s + 1), 4, 2, 3, '#e9ecee', 700, 'center')); }
    tag(k, d.id, fx, -h / 2 + 7, dp + 0.6, 4.6);
  },
  cmod(k, p, d, P) {
    const [w, h, dp] = p.size; k.box(w, h, dp - 2, MAT.niface, 0, 0, 0, 1.4); k.box(w - 1, h - 2, 2, MAT.ni, 0, 0, dp - 2, 0.8);
    k.box(12, 60, 9, P.io === 'ttl' ? MAT.black : MAT.green, 0, 2, dp, 0.8);
    k.face(w - 2, 10, 0, h / 2 - 7, dp + 0.2, '#c9cccd', c => { text(c, p.mpn, (w - 2) / 2, 3.2, 3.7, '#0c0d0e', 700, 'center', w - 3); text(c, d.id, (w - 2) / 2, 7.4, 3, '#1b4f9c', 700, 'center'); });
    k.face(4.4, 58, -w / 2 + 2.6, 2, dp + 0.25, '#e4e6e7', c => p.terms.forEach(t => text(c, t.id, 2.2, 31 - t.y, 1.7, '#111', 600, 'center', 4.2)));
    for (const s of P.points as any[]) if (!['aov', 'aoi', 'rtd'].includes(s.t)) k.led(s.tag, P.io === 'ai' ? '#4aa8ff' : '#35e06f', w / 2 - 2.6, p.terms.find(t => t.id === s.a)!.y, dp + 0.3, 0.9, P.io === 'ai' ? 0 : 3);
    for (const y of [h / 2 - 1.5, -h / 2 + 1.5]) k.box(w * 0.7, 3, 3, MAT.black, 0, y, dp - 1, 0.5);
  },
  plc(k, p, d, P) {
    const [w, h, dp] = p.size, lx = -w / 2; k.box(w, h, dp, MAT.light, 0, 0, 0, 1.5); k.box(9, 73, 8.4, MAT.dark, 20, 0, dp, 0.8); k.box(14, 9, dp - 60, MAT.green, -14, -40, 48, 0.8);
    // Everything on the label is placed in millimetres from the part centre so the lamps line up with their numbers.
    k.face(39, h - 14, lx + 20.5, 4, dp + 0.2, '#e3e5e6', c => {
      text(c, 'CLICK', 2.5, 5, 5, '#c0201c', 800); text(c, p.mpn, 2.5, 10, 2.6, '#333');
      ['PWR', 'RUN', 'ERR'].forEach((s, i) => text(c, s, 6 + i * 10, 16, 2, '#222'));
      for (let i = 0; i < 8; i++) text(c, `X${i + 1}`, 5 + (i % 4) * 8.6, 23 + Math.floor(i / 4) * 7, 2, '#222', 600, 'center'); for (let i = 0; i < 6; i++) text(c, `Y${i + 1}`, 5 + (i % 4) * 8.6, 38 + Math.floor(i / 4) * 7, 2, '#222', 600, 'center');
      c.fillStyle = '#17191b'; c.fillRect(3, 55, 13, 11); c.fillRect(21, 55, 13, 11); text(c, 'ETHERNET', 9.5, 53, 1.8, '#222', 600, 'center'); text(c, 'RS-232', 27.5, 53, 1.8, '#222', 600, 'center');
    });
    k.face(4, 72, 13.4, 0, dp + 0.25, '#f4f5f5', c => p.terms.filter(t => t.x > 0).forEach(t => text(c, t.label ?? t.id, 2, 36 - t.y, 1.7, '#111', 700, 'center', 3.8)));
    const X = (x: number) => lx + 1 + x, Y = (y: number) => 4 + (h - 14) / 2 - y;
    ([['on', '#27e06b'], ['run', '#27e06b'], ['dead', '#ff3a2a']] as const).forEach(([q, c], i) => k.led(q, c, X(4 + i * 10), Y(16), dp + 0.5, 0.9));
    for (let i = 0; i < 8; i++) k.led(`X00${i + 1}`, '#35e06f', X(5 + (i % 4) * 8.6), Y(26 + Math.floor(i / 4) * 7), dp + 0.5, 0.9); for (let i = 0; i < 6; i++) k.led(`Y00${i + 1}`, '#ffb02e', X(5 + (i % 4) * 8.6), Y(41 + Math.floor(i / 4) * 7), dp + 0.5, 0.9);
    tag(k, d.id, 3, -28, dp + 0.5, 4); void P;
  },
  plcx(k, p, d, P) {
    const [w, h, dp] = p.size; k.box(w - 0.4, h, dp, MAT.light, 0, 0, 0, 1.2); k.box(9, 60, 8.4, MAT.dark, 6.5, -5, dp, 0.8);
    k.face(w - 3, 14, 0, h / 2 - 9, dp + 0.2, '#e3e5e6', c => { text(c, p.mpn, (w - 3) / 2, 4, 3.4, '#c0201c', 700, 'center', w - 5); text(c, d.id, (w - 3) / 2, 10, 3.6, '#111', 700, 'center'); });
    k.face(13, 60, -6.2, -5, dp + 0.2, '#e3e5e6', c => p.terms.forEach(t => text(c, t.id.replace(/^COM\d$/, 'COM'), 9.6, 25 - t.y, 2, '#111', 600, 'center', 6)));
    for (const s of P.points as any[]) k.led(s.tag, P.io === 'do' ? '#ffb02e' : '#35e06f', -10.4, p.terms.find(t => t.id === s.a)!.y, dp + 0.5, 0.8, P.io === 'ai' ? 0 : 3);
  },
  psu(k, p, d, P) {
    const [w, h, dp] = p.size, dark = p.mfr === 'NI' || p.mfr === 'RHINO', m = dark ? MAT.ni : MAT.alu;
    k.box(w, h, dp, m, 0, 0, 0, 1.6); for (let i = 0; i < 9; i++) k.box(1, h * 0.55, 0.6, MAT.black, w / 2 - 0.2, 0, 14 + i * 9, 0);
    k.box(w - 4, 15, 7, MAT.dark, 0, h / 2 - 9, dp - 3, 0.8); k.box(w - 4, 15, 7, MAT.dark, 0, -h / 2 + 9, dp - 3, 0.8);
    k.face(w - 4, h - 40, 0, 0, dp + 0.2, dark ? '#2c3035' : '#dfe2e4', c => { const f = dark ? '#f1f3f4' : '#17191b'; text(c, p.mfr, 3, 6, 4.2, dark ? '#fff' : '#b01a16', 800, 'left', w - 9); text(c, p.mpn, 3, 12, 3.3, f, 600, 'left', w - 9); text(c, `${P.vinMin}-${P.vinMax} VAC`, 3, 20, 2.7, f, 500, 'left', w - 9); text(c, `OUT ${P.vout} VDC ${P.iout} A`, 3, 25, 2.7, f, 600, 'left', w - 9); text(c, 'DC OK', 8, 34, 2.6, f); c.strokeStyle = f; c.lineWidth = 0.4; c.beginPath(); c.arc(w - 13, 34, 3, 0, 7); c.stroke(); text(c, 'V ADJ', w - 13, 40, 2, f, 500, 'center'); });
    k.led('on', '#27e06b', -w / 2 + 6, (h - 40) / 2 - 34, dp + 0.6, 1.4); tag(k, d.id, 0, -(h - 40) / 2 + 7, dp + 0.7, 5);
  },
  mcb(k, p, d, P) {
    const [w, h, dp] = p.size; k.box(w - 0.5, h, 44, MAT.light, 0, 0, 0, 1.2); k.box(w - 0.5, h * 0.62, dp - 60, MAT.light, 0, 0, 44, 1); k.box(w - 0.5, 45, 16, MAT.light, 0, 0, dp - 17, 1);
    const piv = new THREE.Group(); piv.position.set(0, 2, dp - 3); k.g.add(piv);
    const lever = k.box(P.poles * 17.7 - 8, 9, 13, MAT.black, 0, 0, 0, 1.6, piv); lever.userData.act = 'toggle';
    for (let i = 0; i < P.poles; i++) k.face(14, 14, (i - (P.poles - 1) / 2) * 17.7, -13.5, dp - 0.7, '#eceeef', c => { text(c, `${p.mpn.split('-')[1]}`, 7, 3.6, 4, '#111', 800, 'center'); text(c, '10 kA  UL 489', 7, 8, 1.7, '#333', 500, 'center'); text(c, p.mfr, 7, 11.6, 2, '#0a4a9e', 700, 'center'); });
    tag(k, d.id, 0, 16.5, dp - 0.6, 4.2); let a = 0.5; k.move = (s, dt) => { const t = s.tripped ? 0 : s.on ? 0.55 : -0.55; a += (t - a) * Math.min(1, dt * 18); piv.rotation.x = -a; };
  },
  fusecc(k, p, d, P) { const [w, h, dp] = p.size; k.box(w - 0.5, h, dp - 14, MAT.black, 0, 0, 0, 1.4); const l = k.box(w - 3, 48, 14, MAT.black, 0, 0, dp - 14, 1.4); l.userData.act = 'toggle'; k.face(12, 18, 0, 5, dp + 0.2, '#202326', c => { text(c, `${P.amps} A`, 6, 5, 4.4, '#fff', 800, 'center'); text(c, 'CLASS CC', 6, 10, 1.9, '#ddd', 600, 'center'); text(c, '600 V', 6, 14, 1.9, '#ddd', 600, 'center'); }); k.led('tripped', '#ff3a2a', 0, -10, dp + 0.4, 1.4); tag(k, d.id, 0, -17, dp + 0.5, 4); },
  fusetb(k, p, d, P) { const [w, h, dp] = p.size; k.box(w - 0.4, h, dp - 18, p.model === 'diode' ? MAT.orange : MAT.grey, 0, 0, 0, 0.8); const l = k.box(w - 1.4, h * 0.52, 18, MAT.black, 0, 0, dp - 18, 1); if (p.model === 'ocpd') { l.userData.act = 'toggle'; k.led('tripped', '#ff3a2a', 0, 12, dp + 0.3, 1.2); } k.face(w - 2, 24, 0, -4, dp + 0.2, '#f7f7f4', c => { c.translate((w - 2) / 2, 12); c.rotate(-Math.PI / 2); text(c, d.id, 0, -1.2, 3.6, '#111', 700, 'center'); text(c, P.fuse ? `${P.amps} A` : '1N4007', 0, 1.9, 2.3, '#444', 600, 'center'); }); },
  xfmr(k, p, d) { for (let i = 0; i < 16; i++) k.box(70, 60, 2, MAT.steel, 0, 0, 10 + i * 2.6, 0); k.cyl(24, 74, MAT.copper, 0, 0, 32, 'y'); k.box(88, 16, 14, MAT.black, 0, 32, 76, 1); k.box(88, 16, 14, MAT.black, 0, -32, 76, 1); k.box(95, 80, 4, MAT.steel, 0, 0, 0, 0.5); k.face(40, 22, 0, 0, 56, '#e9e9e4', c => { text(c, 'CONTROL TRANSFORMER', 20, 5, 2.8, '#111', 700, 'center'); text(c, '240 : 120 V  150 VA', 20, 10, 2.8, '#111', 500, 'center'); text(c, d.id, 20, 16.5, 5, '#111', 800, 'center'); }); void p; },
  relay(k, p, d) { const [w, h, dp] = p.size; k.box(w, h, 22, MAT.black, 0, 0, 0, 1.2); k.box(w - 1, 38, dp - 24, MAT.clear, 0, 0, 22, 1.4).castShadow = false; k.box(9, 24, 16, MAT.copper, -3, 0, 24, 0.5); const arm = k.box(3, 26, 12, MAT.brass, 5, 0, 26, 0.3); const btn = k.box(6, 6, 3, MAT.orange, 0, 12, dp - 2, 0.8); k.face(14, 10, 0, -8, dp + 0.2, '#f4f4f0', c => { text(c, p.mfr, 7, 3, 3, '#0f4aa0', 800, 'center'); text(c, '24 VDC  15 A', 7, 7, 2, '#222', 600, 'center'); }); k.led('on', '#27e06b', 7, 13, dp - 0.6, 1); tag(k, d.id, 0, -22, 22.4, 4.2); k.move = s => { arm.position.x = 5 - 2.4 * (s.x ?? 0); btn.position.z = dp - 0.5 - (s.x ?? 0); }; },
  slim(k, p, d) { const [w, h, dp] = p.size; k.box(w - 0.3, h, dp - 26, MAT.grey, 0, 0, 0, 0.6); k.box(w - 0.6, 40, 26, p.model === 'ssrdc' ? MAT.dark : MAT.light, 0, 0, dp - 26, 0.8); k.face(w - 1.2, 34, 0, -1, dp + 0.15, p.model === 'ssrdc' ? '#26292d' : '#e9ebec', c => { const f = p.model === 'ssrdc' ? '#fff' : '#111'; c.translate((w - 1.2) / 2, 17); c.rotate(-Math.PI / 2); text(c, d.id, 0, -0.8, 3, f, 700, 'center'); text(c, p.model === 'ssrdc' ? 'SSR 24 VDC 3 A' : '24 VDC 6 A', 0, 1.6, 1.6, f, 500, 'center'); }); k.led(p.model === 'ssrdc' ? 'led' : 'on', '#ffb02e', 0, 18, dp + 0.3, 1); },
  contactor(k, p, d, P) {
    // Coil and main terminals sit on steps of the body; the auxiliary block clips on the front.
    const [w, h, dp] = p.size, step = dp + p.terms.find(t => t.id === '1')!.z - 1, body = dp - 28;
    k.box(w, h, step, MAT.dark, 0, 0, 0, 1.6); if (body > step) k.box(w - 1, 34, body - step + 1, MAT.dark, 0, -4, step - 1, 1.2);
    k.box(w - 3, 34, dp - 7 - body, MAT.dark, 0, 0, body, 1.2); k.box(w - 5, 17, 7, MAT.dark, 0, 0, dp - 7, 1);
    const plunger = k.box(9, 6, 4, MAT.white, 12, 0, dp - 1.5, 0.6);
    k.face(24, 13, -7, 0, dp + 0.2, '#e7e9ea', c => { text(c, p.mfr, 1.5, 4, 2.8, '#b01a16', 800); text(c, p.mpn.split(' ')[0], 1.5, 9, 2.4, '#111', 600, 'left', 21); }); tag(k, d.id, 0, -34.5, step + 0.3, 4.4);
    k.move = s => { plunger.position.z = dp + 1.2 - 3.5 * (s.x ?? 0); }; void P;
  },
  overload(k, p, d, P) { const [w, h, dp] = p.size; k.box(w, h, dp - 18, MAT.dark, 0, 0, 0, 1.4); k.box(w - 2, 38, 18, MAT.dark, 0, 4, dp - 18, 1.4); const dial = k.cyl(6, 4, MAT.white, -10, 6, dp + 1.5); k.face(4, 1.2, -10, 9, dp + 3.7, '#c21a17', () => {}); const r = k.cyl(3.5, 4, MAT.blue, 8, 6, dp + 1.5); r.userData.act = 'press'; k.face(w - 4, 10, 0, -9, dp + 0.2, '#e7e9ea', c => { text(c, `FLA ${P.fla} A   CLASS 10A`, 2, 3, 2.8, '#111', 700); text(c, 'RESET', w - 10, 7, 2.4, '#1f4f9e', 700, 'center'); }); k.led('tripped', '#ff9a2a', 17, 16, dp + 0.4, 1.4); tag(k, d.id, -4, 17, dp + 0.4, 4.4); void dial; },
  safety(k, p, d) {
    const [w, h, dp] = p.size; k.box(w - 0.3, h, dp - 7, MAT.yellow, 0, 0, 0, 1.2); k.box(w - 0.5, 72, 6, MAT.yellow, 0, 0, dp - 7, 1); k.box(w - 0.5, 56, 1.5, MAT.yellow, 0, 0, dp - 1.5, 0.4);
    k.face(w - 3, 52, 0, 0, dp + 0.2, '#f6cf2c', c => { text(c, 'SAFETY', (w - 3) / 2, 5, 4, '#111', 800, 'center'); text(c, 'RELAY', (w - 3) / 2, 9.5, 4, '#111', 800, 'center');['PWR', 'CH1', 'CH2', 'OUT'].forEach((s, i) => text(c, s, 8, 17 + i * 5, 2.6, '#111', 600)); });
    ['pwr', 'ch1', 'ch2', 'on'].forEach((q, i) => k.led(q, i === 3 ? '#19e36a' : '#ffffff', -w / 2 + 5, 26 - 17 - i * 5, dp + 0.4, 1.1, 2)); tag(k, d.id, 0, -20, dp + 0.4, 4.6);
  },
  puck(k, p, d, P) {
    const [w, h, dp] = p.size; k.box(w, h, dp - 3, MAT.black, 0, 0, 3, 2); k.box(w, h, 3, MAT.alu, 0, 0, 0, 0.6);
    k.face(w - 6, h - 26, 0, 0, dp + 0.2, '#101214', c => { text(c, p.mfr.replace('Sensata / ', ''), (w - 6) / 2, 5, 4.8, '#fff', 800, 'center'); text(c, p.mpn.split(' ')[0], (w - 6) / 2, 11, 4.4, '#fff', 700, 'center', w - 9); text(c, `${P.amps} A  ${P.out === 'ac' ? `${P.vmin}-${P.vmax} VAC` : `${P.vmin}-${P.vmax} VDC`}`, (w - 6) / 2, 16.6, 2.8, '#ddd', 500, 'center'); text(c, `IN ${P.vinMin}-${P.vinMax} VDC`, (w - 6) / 2, 21, 2.6, '#ddd', 500, 'center'); });
    k.led('led', '#ff4a30', 0, -h / 2 + 8, dp + 0.4, 1.3);
    if ((P.heatsink ?? 99) < 5) { const fh = P.heatsink < 2 ? 64 : 46, n = 9; k.box(w + 12, h + 24, 5, MAT.alu, 0, 0, -5, 0.4); for (let i = 0; i < n; i++) k.box(1.8, h + 24, 0.1 + fh * 0.01, MAT.alu, -(w + 8) / 2 + (i * (w + 8)) / (n - 1), 0, -5, 0); }
    tag(k, d.id, 0, h / 2 - 6, dp + 0.4, 4.8);
  },
  dinssr(k, p, d, P) {
    const [w, h, dp] = p.size, n = Math.round(w / 5); k.box(w - 0.4, h - 14, dp - 48, MAT.alu, 0, 0, 0, 0.6); for (let i = 0; i < n; i++) k.box(1, h - 10, 6, MAT.black, (i + 0.5 - n / 2) * (w / n), 0, 12, 0);
    k.box(17.2, h, 40, MAT.ni, 0, 0, dp - 48, 1.2); k.box(17, 64, 8, MAT.black, 0, 0, dp - 8, 1);
    k.face(15, 44, 0, -6, dp + 0.2, '#e9ebec', c => { text(c, p.mfr.toUpperCase(), 7.5, 5, 2.6, '#c2410c', 800, 'center'); text(c, `${P.amps} A`, 7.5, 13, 5, '#111', 800, 'center'); text(c, '24-480 VAC', 7.5, 19, 2.2, '#111', 600, 'center'); text(c, `IN ${P.vinMin}-${P.vinMax} VDC`, 7.5, 23, 1.9, '#333', 500, 'center'); });
    k.led('led', '#ffb020', 0, 22, dp + 0.4, 1.3); tag(k, d.id, 0, -24, dp + 0.5, 4.2);
  },
  disc(k, p, d, P) {
    const [w, h, dp] = p.size; k.box(w - 0.5, h, dp - 16, MAT.dark, 0, 0, 0, 1.6); k.box(w - 6, h - 26, 8, MAT.dark, 0, 0, dp - 16, 1.2); k.cyl(8, 8, MAT.steel, 0, 0, dp - 4).userData.act = 'toggle';
    k.face(w - 8, 10, 0, h / 2 - 20, dp - 7.7, '#eceeef', c => text(c, `${P.amps} A 600 VAC`, (w - 8) / 2, 5, 3.6, '#111', 700, 'center')); tag(k, d.id, 0, -h / 2 + 18, dp - 7.6, 4.6);
  },
  pdb(k, p, d) {
    const [w, h, dp] = p.size, n = 3, pw = w / n; k.box(w, h, 16, MAT.dark, 0, 0, 0, 2);
    for (let i = 0; i < n; i++) { const x = (i - 1) * pw; k.box(pw - 6, h - 24, dp - 30, MAT.alu, x, 0, 16, 1); k.cyl(6.5, 2, MAT.steel, x, h / 2 - 26, dp - 13); for (let j = 0; j < 4; j++) k.cyl(2.8, 2, MAT.steel, x + (j % 2 ? 6 : -6), -h / 2 + 34 + (j > 1 ? 14 : 0), dp - 13); if (i) k.box(3, h - 4, dp - 14, MAT.dark, x - pw / 2, 0, 14, 0.6); }
    const lid = k.box(w - 2, h - 18, 2, M('#dfeaf0', 0.15, 0, { transparent: true, opacity: 0.28 }), 0, 0, dp - 3, 1); lid.castShadow = false; tag(k, d.id, 0, -h / 2 + 7, 16.6, 5);
  },
  strip(k, p, d, P) { const n = P.poles, h = p.size[1], w0 = P.pitch ?? 6.2; for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * w0; k.box(w0 - 0.3, h, 34, MAT.light, x, 0, 0, 0.6); k.box(w0 - 0.3, 20, 11, MAT.light, x, 0, 34, 0.6); } k.box(1.6, h, 38, MAT.grey, (n / 2) * w0 + 0.9, 0, 0, 0.4); k.face(n * w0, 5, 0, 0, 45.3, '#fdfdfb', c => { for (let i = 0; i < n; i++) text(c, String(i + 1), (i + 0.5) * w0, 2.7, 3, '#111', 700, 'center'); }); for (const g of (P.jumpers ?? []) as number[][]) k.box((g.length - 1) * w0 + 3, 3, 2, MAT.red, ((g[0] + g.at(-1)!) / 2 - 1 - (n - 1) / 2) * w0, 6.5, 44.6, 0.6); const w = d.id.length * 3.6 + 3; k.face(w, 6.4, -(n / 2) * w0 + w / 2, -7, 45.4, '#fbfbf8', c => text(c, d.id, w / 2, 3.4, 4.6, '#111', 800, 'center')); },
  gnd(k, p, d) { k.box(p.size[0], 12, 8, MAT.copper, 0, 0, 0, 0.6); tag(k, `${d.id} ⏚`, 0, -12, 1, 4.4); },
  box(k, p, d) { const [w, h, dp] = p.size; k.box(w, h, dp, MAT.light, 0, 0, 0, 2); k.face(w - 6, 30, 0, 8, dp + 0.2, '#e9ebec', c => { text(c, '24 VDC LOAD', (w - 6) / 2, 8, 4, '#111', 700, 'center'); text(c, d.desc ?? '', (w - 6) / 2, 15, 2.8, '#333', 500, 'center', w - 10); }); k.led('on', '#27e06b', 0, -14, dp + 0.4, 1.6); tag(k, d.id, 0, 32, dp + 0.4, 5); },
  /* ---- door ---- */
  pb(k, p, d, P) { k.cyl(14.5, 5, MAT.steel, 0, 0, 3); const cap = k.cyl(10.5, 8, M(P.hex, 0.35), 0, 0, 8); cap.userData.act = 'press'; k.box(24, 30, 40, MAT.dark, 0, 0, -48, 1); legend(k, d); k.move = (s, dt) => { cap.position.z += ((s.on ? 4 : 8) - cap.position.z) * Math.min(1, dt * 30); }; void p; },
  sel(k, _p, d) { k.cyl(14.5, 5, MAT.steel, 0, 0, 3); const g = new THREE.Group(); g.position.z = 6; k.g.add(g); k.cyl(11, 5, MAT.black, 0, 0, 2, 'z', 11, 28, g).userData.act = 'toggle'; const h = k.box(6, 22, 9, MAT.black, 0, 0, 3, 1.5, g); h.userData.act = 'toggle'; k.box(1.2, 8, 0.6, MAT.white, 0, 6, 12, 0, g); k.box(24, 30, 40, MAT.dark, 0, 0, -48, 1); legend(k, d); let a = 0.7; k.move = (s, dt) => { a += ((s.on ? -0.7 : 0.7) - a) * Math.min(1, dt * 16); g.rotation.z = a; }; },
  estop(k, _p, d) { k.cyl(30, 1.2, MAT.yellow, 0, 0, 0.8, 'z', 30, 48); k.face(58, 58, 0, 0, 1.6, null, c => { c.translate(29, 29); for (let i = 0; i < 2; i++) { text(c, 'EMERGENCY STOP', 0, i ? 25.4 : -25.4, 4, '#111', 800, 'center'); } }); k.cyl(13, 12, MAT.steel, 0, 0, 7); const cap = k.cyl(20, 13, MAT.red, 0, 0, 20, 'z', 17, 40); cap.userData.act = 'toggle'; k.box(24, 34, 44, MAT.dark, 0, 0, -50, 1); tag(k, d.id, 0, -36, 1.4, 5.5); k.move = (s, dt) => { cap.position.z += ((s.on ? 14.5 : 20) - cap.position.z) * Math.min(1, dt * 30); }; },
  pilot(k, _p, d, P) { k.cyl(14.5, 5, MAT.steel, 0, 0, 3); const l = k.cyl(10.8, 9, M(P.hex, 0.25, 0, { transparent: true, opacity: 0.92 }), 0, 0, 9, 'z', 9.2); (l.material as THREE.MeshStandardMaterial).color.multiplyScalar(0.35); k.glow(l, 'on', P.hex, 2.4); k.box(24, 26, 36, MAT.dark, 0, 0, -44, 1); legend(k, d); },
  /* ---- field ---- */
  mains(k, _p, d) { k.box(120, 160, 62, MAT.grey, 0, 0, 0, 3); k.box(112, 150, 4, MAT.light, 0, 0, 62, 2); const h = k.box(14, 52, 12, MAT.red, 38, 20, 66, 2); h.userData.act = 'mains'; k.face(66, 60, -16, 24, 66.3, '#f3f3ef', c => { text(c, 'SUPPLY', 33, 9, 8, '#111', 800, 'center'); c.fillStyle = '#f2c413'; c.beginPath(); c.moveTo(33, 16); c.lineTo(47, 40); c.lineTo(19, 40); c.fill(); text(c, '⚡', 33, 32, 14, '#111', 800, 'center'); text(c, 'DISCONNECT', 33, 48, 5, '#c21a17', 800, 'center'); }); k.box(104, 26, 6, MAT.black, 0, -60, 66, 1); tag(k, d.id, 0, -36, 66.4, 7); k.cyl(16, 260, MAT.steel, 0, 210, 30, 'y'); let a = 0; k.move = (s, dt) => { a += ((s.on ? 0 : 1.2) - a) * Math.min(1, dt * 12); h.rotation.x = a * 0.4; h.position.y = 20 - a * 26; }; },
  heater(k, _p, d) { k.box(150, 80, 8, MAT.white, 0, 5, 0, 1); const b = k.box(110, 60, 46, MAT.alu, -10, 5, 10, 2); k.glow(b, 'heat', '#ff4a10', 0.9); for (let i = 0; i < 6; i++) k.cyl(2.2, 6, MAT.steel, -55 + i * 18, 36, 34, 'y'); k.cyl(6.35, 40, MAT.steel, 62, 5, 32, 'x'); k.box(70, 18, 24, MAT.black, 0, -31, 14, 1); tag(k, d.id, -10, 12, 56.5, 9); },
  motor(k, _p, d) { k.box(130, 120, 10, MAT.motor, -10, -8, 0, 2); k.cyl(58, 150, MAT.motor, -12, 0, 80, 'x', 58, 40); for (let i = 0; i < 26; i++) { const a = (i / 26) * Math.PI * 2; const f = k.box(140, 2, 10, MAT.motor, -12, Math.cos(a) * 60, 75 + Math.sin(a) * 60, 0); f.rotation.x = -a + Math.PI / 2; } k.cyl(56, 34, MAT.black, -100, 0, 80, 'x', 48, 40); k.box(76, 46, 34, MAT.motor, -10, 44, 100, 3); const sh = new THREE.Group(); sh.position.set(92, 0, 80); k.g.add(sh); k.cyl(8, 46, MAT.steel, -4, 0, 0, 'x', 8, 24, sh); k.cyl(24, 12, MAT.alu, 12, 0, 0, 'x', 24, 32, sh); k.box(13, 7, 7, MAT.red, 12, 0, 18, 1, sh); tag(k, d.id, -10, 10, 139, 9); k.move = (s, dt) => { sh.rotation.x += Math.max(-0.9, Math.min(0.9, ((s.rpm ?? 0) / 60) * Math.PI * 2 * dt * 0.12)); }; },
  valve(k, p, d) {
    if (p.p.air) { k.box(22, 74, 34, MAT.din, 0, -20, 0, 1.5); for (const y of [-44, -20, 4]) k.cyl(4.2, 1.5, MAT.black, 0, y, 34); const c = k.box(22, 36, 40, MAT.black, 0, 38, 0, 2); k.glow(c, 'on', '#ff7a18', 0.18); k.box(16, 18, 22, MAT.dark, 0, 47, 38, 1.5); k.led('on', '#ffb02e', 0, 30, 40.8, 1.8); k.face(18, 5, 0, 22, 40.3, '#f4f4f0', q => text(q, 'AVS-5211 24 VDC', 9, 2.6, 2.1, '#111', 700, 'center', 17)); tag(k, d.id, 0, -66, 1, 7); return; }
    k.box(50, 40, 34, MAT.brass, 0, -20, 0, 3); k.cyl(9, 70, MAT.brass, 0, -20, 17, 'x'); k.cyl(7, 26, MAT.steel, 0, 4, 18, 'y'); const c = k.box(34, 40, 36, MAT.black, 0, 26, 2, 2.5); k.glow(c, 'on', '#ff7a18', 0.18); k.box(24, 16, 30, MAT.dark, 0, 48, 4, 1.5); k.led('on', '#ffb02e', 0, 30, 38.6, 2.2); const ind = k.cyl(5, 3, MAT.red, 0, -20, 35.5); k.face(32, 6, 0, 16, 38.3, '#f4f4f0', q => text(q, `24 VDC ${p.p.coilW} W ${p.id === 'valve-no' ? 'N.O.' : 'N.C.'}`, 16, 3.2, 3.2, '#111', 700, 'center', 30)); tag(k, d.id, 0, -52, 1, 7); k.move = s => { (ind.material as THREE.MeshStandardMaterial) === MAT.red && (ind.material = MAT.red.clone()); (ind.material as THREE.MeshStandardMaterial).color.set((s.x ?? 0) > 0.5 ? '#1fb255' : '#c21a17'); };
  },
  probe(k, p, d) { k.box(46, 34, 20, MAT.alu, 0, -12, 0, 2); k.cyl(3, 60, MAT.steel, 0, 34, 10, 'y'); k.cyl(8, 10, MAT.brass, 0, 8, 10, 'y', 8, 6); k.box(36, 14, 6, p.model === 'tc' ? MAT.yellow : MAT.white, 0, -20, 14, 1); tag(k, d.id, 0, -4, 20.4, 7); },
  xmtr(k, _p, d) { k.cyl(14, 46, MAT.steel, 0, 0, 16, 'y'); k.cyl(16, 16, MAT.steel, 0, -28, 16, 'y', 16, 6); k.cyl(7, 14, MAT.steel, 0, -42, 16, 'y'); k.box(24, 18, 22, MAT.black, 0, 32, 5, 2); k.face(20, 14, 0, 0, 30.4, '#f4f4f0', c => { text(c, '0-100 psi', 10, 4, 3.6, '#111', 700, 'center'); text(c, '4-20 mA', 10, 9.5, 3.2, '#111', 500, 'center'); }); tag(k, d.id, 0, 14, 30.6, 6); },
  prox(k, p, d) { k.box(30, 6, 34, MAT.steel, 0, 10, 0, 1); k.cyl(6, 44, MAT.brass, 0, 10, 24, 'y'); k.cyl(6, 6, MAT.blue, 0, 34, 24, 'y'); k.box(34, 16, 12, MAT.black, 0, -20, 0, 1); k.led('on', '#ffb02e', 0, -9, 29.6, 1.6); tag(k, `${d.id} ${p.p.out.toUpperCase()}`, 0, -34, 1, 6); const t = k.box(16, 6, 16, MAT.steel, 0, 44, 16, 1); t.userData.act = 'toggle'; k.move = (s, dt) => { t.position.x += ((s.target ? 0 : 22) - t.position.x) * Math.min(1, dt * 14); }; },
  tstat(k, _p, d) { k.cyl(20, 14, MAT.black, 0, 4, 9); const b = k.cyl(4, 6, MAT.red, 0, 4, 19); b.userData.act = 'press'; k.box(40, 14, 12, MAT.black, 0, -18, 0, 1); k.face(26, 6, 0, 16, 16.4, null, c => text(c, 'HIGH LIMIT', 13, 3, 4, '#fff', 700, 'center')); tag(k, d.id, 0, -34, 1, 7); k.move = s => { b.position.z = s.tripped ? 22 : 19; }; },
  limit(k, _p, d) { k.box(34, 60, 26, MAT.yellow, 0, -6, 0, 2); const a = k.box(6, 30, 6, MAT.steel, 0, 38, 10, 1); a.userData.act = 'toggle'; tag(k, d.id, 0, 14, 26.5, 7); k.move = s => { a.rotation.z = s.on ? 0.8 : 0; }; },
  stack(k, _p, d) { k.cyl(30, 6, MAT.black, 0, 0, 3); k.cyl(8, 90, MAT.steel, 0, 0, 50); ([['green', '#19e36a'], ['amber', '#ffb020'], ['red', '#ff3b30']] as const).forEach(([q, c], i) => { const l = k.cyl(26, 34, M(c, 0.2, 0, { transparent: true, opacity: 0.85 }), 0, 0, 114 + i * 37); (l.material as THREE.MeshStandardMaterial).color.multiplyScalar(0.4); k.glow(l, q, c, 1.8); }); k.cyl(26, 8, MAT.black, 0, 0, 212); tag(k, d.id, 0, -40, 1, 8); },
};
const legend = (k: K, d: Dev) => { const w = Math.max(38, (d.desc ?? '').length * 2.9); k.face(w, 13, 0, 24, 0.8, '#17191b', c => { text(c, (d.desc ?? '').toUpperCase(), w / 2, 4.6, 4.2, '#fff', 700, 'center', w - 3); text(c, d.id, w / 2, 9.8, 3.4, '#c7cbd0', 600, 'center'); }); };

export function buildPart(p: PartDef, d: Dev): PartView {
  const k = new K(), f = LOOKS[p.look] ?? LOOKS.box;
  f(k, p, d, { ...p.p, ...d.props });
  k.g.traverse(o => { o.userData.dev = d.id; });
  return k.done();
}
/** The disconnect's handle, which lives on the door and grips the shaft when the door shuts. */
export function doorHandle(d: Dev): PartView {
  const k = new K(); k.box(66, 66, 7, M('#f5c518', 0.5), 0, 0, 0, 4); k.face(62, 62, 0, 0, 7.2, null, c => { text(c, 'ON', 31, 5, 6, '#111', 800, 'center'); text(c, 'OFF', 56, 31, 5, '#111', 800, 'center'); });
  const g = new THREE.Group(); g.position.z = 7; k.g.add(g); k.cyl(19, 8, M('#c21a17', 0.45), 0, 0, 4, 'z', 19, 40, g).userData.act = 'toggle'; k.box(13, 46, 15, M('#c21a17', 0.45), 0, 0, 7, 3, g).userData.act = 'toggle'; tag(k, `${d.id} MAIN`, 0, -41, 1, 7);
  let a = 0; k.move = (s, dt) => { a += ((s.on ? 0 : -Math.PI / 2) - a) * Math.min(1, dt * 14); g.rotation.z = a; }; k.g.traverse(o => { o.userData.dev = d.id; }); return k.done();
}
