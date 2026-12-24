import { fileURLToPath } from 'node:url';
import { file } from '../scripts/phys-assets.mjs';
/** Makes the engine's file once, before the test files that share it start side by side. */
export default () => { file(fileURLToPath(new URL('..', import.meta.url)).replace(/\/$/, ''), 'engine'); };
