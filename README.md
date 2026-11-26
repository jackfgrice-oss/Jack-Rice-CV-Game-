# Jack Rice CV Game

A short browser game that presents a CV as four playable levels. Built with Phaser 4 and Vite. See `CLAUDE.md` for the full brief.

## Commands

```bash
npm install
npm run dev        # local dev server
npm run validate   # check content/cv.json against the level design
npm run check      # fail if any CV text has been hard-coded in src/
npm run build      # runs validate + check, then builds to dist/
npm run preview    # serve the production build
```

## Useful URL flags

- `?reset` clears saved progress.
- `?debug` exposes `window.__game` for automated testing.

## Where things live

- `content/cv.json` is the only source of CV text. Scenes read it through `src/data/cv.js`.
- `src/config.js` holds the palette, timings and level design (cv.json ids only).
- `src/data/validate.js` is shared by the prebuild check and the Boot scene.
- Text-heavy UI (SummaryCard, Debrief, Skip to CV) is HTML layered over the canvas, so it stays selectable and at full size on phones.

## Status

Phase 1 (skeleton) is done. The four levels are stubs that go straight to their SummaryCard and mark every other item as collected, so both card styles can be checked.
