import { defineConfig } from 'vite';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = dirname(fileURLToPath(import.meta.url));
const cv = JSON.parse(readFileSync(join(root, 'content', 'cv.json'), 'utf8'));
const pdfAvailable = Boolean(cv.meta?.cvPdf) && existsSync(join(root, 'public', cv.meta.cvPdf));

// Phaser's source gates optional features with `if (typeof FLAG)`, which its
// own webpack build replaces. Rewrite those tests here: WebGL debugging and
// the sound manager are off; both renderers stay available.
const phaserFlags = {
  name: 'phaser-feature-flags',
  transform(code, id) {
    if (!id.includes(`${'node_modules'}/phaser/src/`)) return null;
    return code
      .replace(/typeof WEBGL_DEBUG/g, "'undefined' === 'defined'")
      .replace(/typeof FEATURE_SOUND/g, "'undefined' === 'defined'")
      .replace(/typeof (WEBGL_RENDERER|CANVAS_RENDERER)/g, 'true');
  },
};

// '/x' or 'x/' -> '/x/'; empty -> '/'. Falls back to the repo name.
function basePath(raw) {
  if (raw === undefined) return '/jack-rice-cv-game/';
  const trimmed = raw.replace(/^\/+|\/+$/g, '');
  return trimmed ? `/${trimmed}/` : '/';
}

export default defineConfig({
  plugins: [phaserFlags],
  // GitHub Pages serves the site from /<repo-name>/. The deploy workflow passes
  // the real path in BASE_PATH (it differs for a custom domain or a renamed repo).
  base: basePath(process.env.BASE_PATH),
  resolve: {
    // Phaser's optional WebGL debugger: never shipped, resolve it to an empty module
    //   (the alias list below handles the rest)
    // Slim Phaser build (see src/vendor/phaser-slim.js). Phaser's own src is
    // CommonJS; the bundler converts it.
    alias: [
      { find: /^phaser$/, replacement: join(root, 'src', 'vendor', 'phaser-slim.js') },
      // Phaser's package exports hide its src folder; the slim build needs it
      { find: /^phaser\/src\/(.*)$/, replacement: join(root, 'node_modules', 'phaser', 'src', '$1') },
      { find: /^phaser3spectorjs$/, replacement: join(root, 'src', 'vendor', 'empty.js') },
    ],
  },
  define: {
    // The Debrief only shows the PDF download link once the public PDF is in public/.
    __CV_PDF_AVAILABLE__: JSON.stringify(pdfAvailable),
  },
  build: {
    target: 'es2020',
    chunkSizeWarningLimit: 1600,
    rollupOptions: {
      output: {
        // Phaser rarely changes: keep it in its own chunk so updates to the
        // game don't invalidate the big cached file.
        codeSplitting: { groups: [{ name: 'phaser', test: /node_modules[\\/]phaser/ }] },
      },
    },
  },
});
