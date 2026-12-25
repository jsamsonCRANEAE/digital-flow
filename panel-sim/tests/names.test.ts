import { readdirSync } from 'node:fs';
import { expect, it } from 'vitest';

it('has no two source files whose names differ only by capitals, which Windows takes for one', () => {
  const seen = new Map<string, string>(), twice: string[] = [];
  for (const d of ['src', 'scripts', 'bridge', 'desktop/check', 'tests']) for (const f of readdirSync(d, { recursive: true, withFileTypes: true })) { if (!f.isFile() || !/\.(ts|tsx|js|mjs)$/.test(f.name) || f.parentPath.includes('node_modules')) continue; const stem = `${f.parentPath}/${f.name}`.replace(/\.[^./]+$/, ''), was = seen.get(stem.toLowerCase()); if (was && was !== stem) twice.push(`${was} and ${stem}`); seen.set(stem.toLowerCase(), stem); }
  expect(twice).toEqual([]);
});
