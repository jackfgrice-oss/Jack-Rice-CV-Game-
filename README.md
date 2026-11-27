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

## Deploy (GitHub Pages)

`.github/workflows/deploy.yml` builds and publishes the site on every push to `main` (or from the Actions tab: *Deploy to GitHub Pages* > *Run workflow*).

One-time setup:

1. Create a GitHub repo (public, for free Pages hosting) and push this folder to it:
   ```bash
   git remote add origin https://github.com/<user>/jack-rice-cv-game.git
   git push -u origin main
   ```
2. In the repo: **Settings > Pages > Build and deployment > Source: GitHub Actions**.
3. Re-run the workflow if the first push ran before step 2. The site appears at `https://<user>.github.io/jack-rice-cv-game/`.

The workflow reads the site's path from GitHub, so a renamed repo or a custom domain needs no code change (locally, `vite.config.js` falls back to `/jack-rice-cv-game/`). A build fails, and the live site keeps its last good version, if `content/cv.json` has errors or CV text has crept into `src/`. It also refuses to publish anything from `docs/art/references/`, which `.gitignore` already keeps out of git.

**CV PDF:** put the public PDF at `public/assets/Jack_Rice_CV_public.pdf` (the path in `cv.json` > `meta.cvPdf`). The Debrief shows its download link only when the file is there, so it goes live with the next push.

## Useful URL flags

- `?reset` clears saved progress.
- `?map` skips the title screen and opens on the map (the play-test bots use it).
- `#mission-operations` opens the Mission Operations page directly (a link to share), e.g. `https://jackfgrice-oss.github.io/Jack-Rice-CV-Game-/#mission-operations`.
- `?debug` exposes `window.__game` (and `window.__audio`) for automated testing.

## Play-test bots

Python 3 + Playwright, against `npm run preview` (port 4173): `scripts/playtest/skeleton.py` (hub, skip, debrief), one bot per level (`background.py`, `football.py`, `military.py`, `pa.py`), and `edge.py` for replays, focus and rotation, reduced motion, blocked storage, resizing, the Hub's tap handling, the title screen and the Mission Operations page.

## Where things live

- `content/cv.json` is the only source of CV text. Scenes read it through `src/data/cv.js`.
- `src/config.js` holds the palette, timings and level design (cv.json ids only), and `TITLE_SCREEN`: the title screen's wording. Edit it to retarget the game for another role; `{name}` in the prompt is filled from cv.json.
- The title screen (`src/scenes/Title.js`) is a side-scrolling day scene: Jack walks through the four stages in level order (campus, football ground, Welsh hills, London), changing outfit at each numbered sign. "Why <name>?" opens the map (tap, click, Space or Enter); its canvas text has an invisible HTML button over it for taps, keyboard and screen readers.
- The Mission Operations page (`src/scenes/MissionOps.js`), opened by "Link to Mission Operations" on the CV page, lists each responsibility and requirement with the CV entries behind it. Its wording and the mapping live in `cv.json` > `missionOps`: each area has a `title`, a `summary`, `evidence` (`{ "item": id }`, `{ "role": id }` or `{ "qualification": id }`, shown as they read on the CV, in that order) and `skills` (names from `skills`). `missionOps.items` holds extra entries (label, detail, optional `roleId` for the source line) that show on this page only, not on the CV. Edit the mapping there; the validator rejects unknown ids and skills. The button label and page heading are `ROLE_PAGE` in `src/config.js`.
- `src/data/validate.js` is shared by the prebuild check and the Boot scene.
- Text-heavy UI (SummaryCard, Debrief, Skip to CV) is HTML layered over the canvas, so it stays selectable and at full size on phones.
- Touch controls (`src/ui/TouchControls.js`): a d-pad, or a floating analogue joystick that appears under the thumb anywhere in the left half of the screen. Football uses the joystick by default; the STICK / D-PAD button beside the sound toggle switches, and the choice is remembered.
- The ops-room sorting game and the PA sprint open with a How-to-play card (`BaseLevel.showHowTo`, drawn by FactCard); their timers start when it closes.
- `src/audio.js` synthesises every sound effect with WebAudio (no audio files). Sound is off until the player turns it on; the choice is remembered.
- `src/vendor/phaser-slim.js` is a trimmed Phaser build with only the systems and game objects the scenes use (`import Phaser from 'phaser'` resolves to it via `vite.config.js`). If a scene needs a game object that isn't listed there, add its class and factory to that file.

## Art kit

`npm run sprites` (Python 3 + Pillow) regenerates `public/assets/gen/`: Jack's animation sheets in all four outfits, the top-down players in each kit, the soldiers, the Background level's parallax layers, pickup icons and `background.json` layout, and the title screen's looping scenery (`title_*.png`, `title.json`, from `scripts/sprites/title_screen.py`). Colours come from `docs/art/art-spec.json`; the pixel maps are in `scripts/sprites/`. The output is committed, so `npm run build` needs no Python.

## Status

Phases 2–4 are done: art kit and all four levels with final art. The game opens on a title screen; the map follows.

- 480×270 stage with integer zoom where possible, letterboxed in the level's darkest colour. Portrait phones get a rotate prompt; the HTML cards, the CV page and the Mission Operations page work in either orientation (the prompt stays off them).
- `src/scenes/BaseLevel.js` holds the shared level behaviour: collected keys and HUD bar, FactCards that pause play, checkpoint respawn with "Skip level" after two failures in a row, pause on blur, and the SummaryCard.
- Football ("Game day") is complete: a How-to-play card, then one floodlit drive against the last entry in `gb-caps.caps` (four downs, one item per tackle, replayed downs, and the 4th-down interception return). `python3 scripts/playtest/football.py` plays it through.
- Military ("Operations") is complete: a lane to a cattle grid (the rain starts once Jack crosses it), the gate, six objectives and bonus intel, fingerposts named after places on the Brecon training area, then the ops-room sorting game and the commendation card. `python3 scripts/playtest/military.py` plays it through.
- PA ("Delivery") is complete: the sprint board with blockers and badges, epic cards and the Sprint review. `python3 scripts/playtest/pa.py` plays it through.

All four levels are playable end to end, with final art, sound and phone controls.

Load (Chrome "Slow 4G" profile, first visit): loading screen at 0.6 s, map ready at 2.8 s, 317 KB downloaded; each level then fetches about 17 KB of its own art.

Deploy is set up (see above). Remaining: the public CV PDF.
