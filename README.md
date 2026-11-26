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
- Touch controls (`src/ui/TouchControls.js`): a d-pad, or a floating analogue joystick that appears under the thumb anywhere in the left half of the screen. Football uses the joystick by default; the STICK / D-PAD button beside the sound toggle switches, and the choice is remembered.
- The ops-room sorting game and the PA sprint open with a How-to-play card (`BaseLevel.showHowTo`, drawn by FactCard); their timers start when it closes.
- `src/audio.js` synthesises every sound effect with WebAudio (no audio files). Sound is off until the player turns it on; the choice is remembered.
- `src/vendor/phaser-slim.js` is a trimmed Phaser build with only the systems and game objects the scenes use (`import Phaser from 'phaser'` resolves to it via `vite.config.js`). If a scene needs a game object that isn't listed there, add its class and factory to that file.

## Art kit

`npm run sprites` (Python 3 + Pillow) regenerates `public/assets/gen/`: Jack's animation sheets in all four outfits, the top-down players in each kit, the soldiers, and the Background level's parallax layers, pickup icons and `background.json` layout. Colours come from `docs/art/art-spec.json`; the pixel maps are in `scripts/sprites/`. The output is committed, so `npm run build` needs no Python.

## Status

Phases 2–4 are done: art kit and all four levels with final art.

- 480×270 stage with integer zoom where possible, letterboxed in the level's darkest colour. Portrait phones get a rotate prompt; the HTML cards and Debrief work in either orientation.
- `src/scenes/BaseLevel.js` holds the shared level behaviour: collected keys and HUD bar, FactCards that pause play, checkpoint respawn with "Skip level" after two failures in a row, pause on blur, and the SummaryCard.
- Football ("Game day") is complete: three drives from `gb-caps.caps`, route read, tackles, replayed downs and the interception return. `python3 scripts/playtest/football.py` plays it through.
- Military ("Operations") is complete: the gate, six objectives and bonus intel in the rain, then the ops-room sorting game and the commendation card. `python3 scripts/playtest/military.py` plays it through.
- PA ("Delivery") is complete: the sprint board with blockers and badges, epic cards and the Sprint review. `python3 scripts/playtest/pa.py` plays it through.

All four levels are playable end to end, with final art, sound and phone controls.

Load (Chrome "Slow 4G" profile, first visit): loading screen at 0.6 s, map ready at 2.8 s, 317 KB downloaded; each level then fetches about 17 KB of its own art.

Remaining: deploy (GitHub Action to Pages) and the public CV PDF.
