// Saves what the real firmware draws, as a PBM picture: node shot.mjs out.pbm [minute past ten, 9 if left out]. Used by the renders, so they show the true screen.
import { readFileSync, writeFileSync } from 'node:fs';
const T0 = (Date.UTC(2026, 11, 28, 10, +(process.argv[3] ?? 9)) - Date.UTC(2000, 0, 1)) / 1000; let fb;
const { instance: i } = await WebAssembly.instantiate(readFileSync(new URL('./watch.wasm', import.meta.url)), { hal: { now: () => T0, set() {}, wake() {}, temp: () => 210, mv: () => 2950, panel: p => { fb = new Uint8Array(i.exports.memory.buffer, p, 5000).slice(); return 1; }, buzz() {}, trim() {}, link() {}, tx() {} } });
i.exports.start(); i.exports.alarm(0, 6, 45, 31, 1); i.exports.event(4, 0, 0); i.exports.event(3, 0, 0); writeFileSync(process.argv[2], Buffer.concat([Buffer.from('P4\n200 200\n'), Buffer.from(fb.map(b => b ^ 255))]));
