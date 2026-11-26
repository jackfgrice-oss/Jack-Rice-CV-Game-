// Prebuild check: fails the build when cv.json is malformed or when the level
// design points at an id that cv.json doesn't have.

import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { validateCv } from '../src/data/validate.js';
import { LEVEL_DESIGN, KITS } from '../src/config.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const cvPath = join(root, 'content', 'cv.json');

let cv;
try {
  cv = JSON.parse(readFileSync(cvPath, 'utf8'));
} catch (e) {
  console.error(`\n✖ content/cv.json could not be read as JSON:\n  ${e.message}\n`);
  process.exit(1);
}

const { errors, warnings } = validateCv(cv, LEVEL_DESIGN, { kitCodes: Object.keys(KITS) });

if (cv.meta?.cvPdf && !existsSync(join(root, 'public', cv.meta.cvPdf))) {
  warnings.push(`public CV PDF not found at public/${cv.meta.cvPdf} (the Debrief hides the download link until it is added)`);
}

for (const w of warnings) console.warn(`⚠ ${w}`);

if (errors.length) {
  console.error(`\n✖ cv.json failed validation with ${errors.length} error(s):`);
  for (const e of errors) console.error(`  - ${e}`);
  console.error('');
  process.exit(1);
}

console.log(`✔ cv.json valid (${warnings.length} warning(s))`);
