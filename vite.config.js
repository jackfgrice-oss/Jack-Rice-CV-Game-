import { defineConfig } from 'vite';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = dirname(fileURLToPath(import.meta.url));
const cv = JSON.parse(readFileSync(join(root, 'content', 'cv.json'), 'utf8'));
const pdfAvailable = Boolean(cv.meta?.cvPdf) && existsSync(join(root, 'public', cv.meta.cvPdf));

export default defineConfig({
  // GitHub Pages serves the site from /<repo-name>/.
  base: '/jack-rice-cv-game/',
  define: {
    // The Debrief only shows the PDF download link once the public PDF is in public/.
    __CV_PDF_AVAILABLE__: JSON.stringify(pdfAvailable),
  },
  build: {
    target: 'es2020',
    chunkSizeWarningLimit: 1600,
  },
});
