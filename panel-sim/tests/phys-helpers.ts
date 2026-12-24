import { fileURLToPath } from 'node:url';
import { init as hook, initSync } from '@cognipilot/rumoca';
import { file } from '../scripts/phys-assets.mjs';
import { maker } from '../src/phys/engine';

/** The engine for tests: the very files the page gets. */
const root = fileURLToPath(new URL('..', import.meta.url)).replace(/\/$/, ''), get = (w: 'engine' | 'waves') => file(root, w) as Uint8Array<ArrayBuffer>;
export const wavesFile = () => get('waves');
export function start() { initSync({ module: get('engine') }); hook(); return maker(); }
