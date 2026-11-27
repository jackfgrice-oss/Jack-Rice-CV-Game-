// Fails if any CV text from content/cv.json appears in the source code.
// CV text must only ever reach the screen through src/data/cv.js at runtime.
//
// Checks every string value in cv.json (except ids and machine fields) as a
// whole, and every run of 5 consecutive words in longer strings, so a partial
// copy-paste of a detail is caught too.

import { readFileSync, readdirSync, statSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join, relative } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const cv = JSON.parse(readFileSync(join(root, 'content', 'cv.json'), 'utf8'));

// Machine fields, not CV text. `levels` is skipped as a whole: it only holds ids
// and the four section names, which double as scene names (Background, Military).
// `item`, `role`, `qualification` and `roleId` are missionOps references (ids).
const SKIP_KEYS = new Set(['id', 'parentId', 'type', 'start', 'end', 'cvPdf', 'levels', 'code', 'date', 'item', 'role', 'qualification', 'roleId']);
const MIN_LEN = 3;
const WINDOW = 5;

const phrases = new Set();
(function collect(node, key) {
  if (SKIP_KEYS.has(key)) return;
  if (typeof node === 'string') {
    const s = node.trim();
    if (s.length >= MIN_LEN) phrases.add(s);
    const words = s.split(/\s+/);
    for (let i = 0; i + WINDOW <= words.length; i++) phrases.add(words.slice(i, i + WINDOW).join(' '));
  } else if (Array.isArray(node)) {
    node.forEach((v) => collect(v, key));
  } else if (node && typeof node === 'object') {
    for (const [k, v] of Object.entries(node)) collect(v, k);
  }
})(cv, null);

// A level title used elsewhere as a plain heading (missionOps "Background") is
// still only a section name, so it is not flagged for matching a scene name.
for (const l of cv.levels || []) phrases.delete(l.title);

const files = [];
(function walk(dir) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p);
    else if (/\.(m?js|css|html)$/.test(name)) files.push(p);
  }
})(join(root, 'src'));

const hits = [];
for (const file of files) {
  const src = readFileSync(file, 'utf8');
  for (const phrase of phrases) {
    if (src.includes(phrase)) hits.push({ file: relative(root, file), phrase });
  }
}

if (hits.length) {
  console.error(`\n✖ Found CV text in source files (${hits.length}):`);
  for (const h of hits) console.error(`  ${h.file}: "${h.phrase}"`);
  console.error('\nRead it from cv.json via src/data/cv.js instead.\n');
  process.exit(1);
}

console.log(`✔ No CV text in src/ (${files.length} files, ${phrases.size} phrases checked)`);
