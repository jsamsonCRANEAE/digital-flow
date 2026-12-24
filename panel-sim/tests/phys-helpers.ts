import fs from 'node:fs';
import { init as hook, initSync } from '@cognipilot/rumoca';
import { strip } from '../scripts/phys-assets.mjs';
import { maker } from '../src/phys/engine';

/** The engine for tests: the same stripped file the page gets, read from disk. */
const read = (f: string) => strip(fs.readFileSync(new URL(`../node_modules/@cognipilot/rumoca/${f}`, import.meta.url))) as Uint8Array<ArrayBuffer>;
export const wavesFile = () => read('rumoca_bind_wasm_diffsol_bg.wasm');
export function start() { initSync({ module: read('rumoca_bind_wasm_bg.wasm') }); hook(); return maker(); }
