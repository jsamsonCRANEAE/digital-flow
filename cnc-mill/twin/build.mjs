// node build.mjs   Joins the source files into one page, twin.html. Nothing is minified.
import { readFileSync, writeFileSync } from 'node:fs';
const src = n => readFileSync(new URL('./src/' + n, import.meta.url), 'utf8'), files = ['params', 'physics', 'job', 'stock', 'predict', 'sim', 'scene', 'app'];
// each file keeps its own scope; exports are collected in one object per file
const code = files.map(f => { let s = src(f + '.js'); const names = [...s.matchAll(/^export (?:const|function|class) (\w+)/gm)].map(m => m[1]);
  s = s.replace(/^import \* as (\w+) from '\.\/(\w+)\.js';$/gm, 'const $1 = $$$2;').replace(/^import \{([^}]+)\} from '\.\/(\w+)\.js';$/gm, (_, names, from) => `const {${names.replaceAll(' as ', ': ')}} = $${from};`).replace(/^export (const|function|class)/gm, '$1');
  return `// ======== ${f}.js ========\nconst $${f} = (() => {\n${s}\nreturn { ${names.join(', ')} };\n})();`; }).join('\n\n');
writeFileSync(new URL('./twin.html', import.meta.url), src('page.html').replace('/*CODE*/', () => code));
console.log('twin.html', (readFileSync(new URL('./twin.html', import.meta.url)).length / 1024).toFixed(0) + ' KB');
