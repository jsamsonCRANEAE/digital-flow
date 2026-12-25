// Gathers what goes inside the program: the built page, its fonts, the link to outside code, and an icon.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), web = path.join(here, 'web'), dist = path.join(here, '../dist');
if (!fs.existsSync(path.join(dist, 'index.html'))) throw new Error('Build the page first: npm run build, in panel-sim');
fs.mkdirSync(web, { recursive: true }); fs.cpSync(dist, web, { recursive: true, force: true }); fs.copyFileSync(path.join(here, '../bridge/bridge.mjs'), path.join(here, 'bridge.mjs'));
// In a browser the fonts come from Google. The program does not go online, so it brings its own.
const css = [['inter', 'Inter', 400], ['inter', 'Inter', 600], ['inter-tight', 'Inter Tight', 600]].map(([p, f, w]) => { const n = `${p}-latin-${w}-normal.woff2`; fs.mkdirSync(path.join(web, 'fonts'), { recursive: true }); fs.copyFileSync(path.join(here, 'node_modules/@fontsource', p, 'files', n), path.join(web, 'fonts', n)); return `@font-face{font-family:"${f}";font-weight:${w};font-display:block;src:url(fonts/${n}) format("woff2")}`; }).join('');
for (const p of ['inter', 'inter-tight']) fs.copyFileSync(path.join(here, 'node_modules/@fontsource', p, 'LICENSE'), path.join(web, 'fonts', `LICENSE-${p}.txt`));
const f = path.join(web, 'index.html'), was = fs.readFileSync(f, 'utf8'), now = was.replace(/<link[^>]+fonts\.(googleapis|gstatic)\.com[^>]*>/g, '').replace('</head>', () => `<style>${css}</style></head>`);
if (now === was || /fonts\.googleapis/.test(now.slice(0, 4000))) throw new Error('The fonts were not replaced'); fs.writeFileSync(f, now);
