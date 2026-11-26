# CV Game: Jack Rice

A short browser game that presents Jack Rice's CV as four playable levels: Background, American Football, Military and PA Consulting. The players are recruiters and hiring managers. They play once, often on a phone, for 3–5 minutes in total. Whenever the game gets in the way of the CV, the CV wins.

## Stack

- Phaser (current stable release from npm) and Vite, in plain JavaScript ES modules. No TypeScript and no UI frameworks.
- A static site with no backend. Deploy to GitHub Pages with a GitHub Action, and set Vite's `base` to the repo name.
- Progress is saved in localStorage, always wrapped in try/catch. The game must still work when storage is unavailable.

## Content rules (most important)

- Every CV fact comes from `content/cv.json`, and scenes read it at runtime.
- Never hard-code, reword, embellish or invent CV facts, numbers, dates, titles or quotes. Use `label` for short on-screen text and `detail` for full text, exactly as written.
- If a scene needs text that isn't in cv.json, stop and ask Jack. Don't write it.
- Game text (instructions, button labels, "Level complete") is fine, but it must make no claims about Jack.
- Public-site rules: no phone number, no security clearance details, and no client names beyond what cv.json contains. The downloadable PDF in `public/assets/` is a public version that Jack prepares.
- No official logos, crests, badges, kit or brand marks (MOD, British Army, Royal Anglian Regiment, PA Consulting, NFL, GB American Football, NTU, CMI, Scrum Alliance). Writing the names as text is fine.
- No depiction of combat, weapons fire or casualties anywhere in the game.

## How cv.json is structured

- `meta`: name, tagline (three traits), location, contact details and the path to the public CV PDF.
- `profile`: the professional profile paragraph.
- `qualifications` and `skills`: in CV order.
- `roles`: newest first. Project roles have a `parentId`, and each role has `items`.
- An item's `type` is `responsibility`, `achievement` or `quote`. An optional `stat` drives counters and meters: `{ from (default 0), to, prefix?, unit?, caption }`.
- `levels`: which qualifications and roles each level uses, by id.

## Shared UX (all levels)

- **Hub map**: four level nodes in order. Each level unlocks when the previous one is complete, and everything stays unlocked after one full play-through.
- **Length**: 60–90 seconds per level for an average player. Military may run to 2 minutes.
- **No hard fail**: being caught or tackled sends the player back to the last checkpoint, never to the start. After two failures in a row, offer "Skip level".
- **FactCard**: collecting an item shows its `label` and `detail`, plus an animated `stat` if it has one. One key or tap dismisses it, and gameplay pauses while it's open.
- **SummaryCard**: every level ends with a plain-text card listing that level's roles and every item's `detail`. Items the player missed appear greyed out but still readable.
- **Skip to CV**: always visible, and opens the Debrief scene.
- **Debrief**: shows the whole CV from cv.json as readable, selectable text in CV order (profile, qualifications, skills, career history), with email, LinkedIn and PDF download links.
- **Controls**: arrow keys or WASD, with Space for actions. On touch devices only, show an on-screen d-pad and action button.
- **Accessibility**: body text at least 16px on a 360px-wide screen. Never use colour as the only signal. Respect `prefers-reduced-motion` (no screen shake or flashing). Pause when the tab loses focus. Audio is muted by default, with a toggle.
- **Performance**: initial load under 2 MB. Each level loads its own assets when it starts.

## Levels

### 1. Background: "Pre-season"
- **Style**: a side-scrolling platformer that doubles as the controls tutorial, with prompts for move, jump and collect in the first 10 seconds.
- **Theme**: university campus, then gym, then the London skyline.
- **Items**: the three `meta.tagline` traits as pickups, qualification `ba`, and role `dw-sales` with its items.
- **Finale**: reaching the end flag opens the professional profile (`profile`) as a scroll.

### 2. American Football: "Game day"
- **Style**: a side-on runner. The player carries the ball left to right while defenders run in. Up and down dodge, and Space is a spin move with brief invulnerability and a cooldown.
- **Checkpoints**: each first-down marker shows the next `athlete` item in array order: `ntu-renegades`, `international`, `army-mvp`.
- **Finale**: a touchdown opens the `gb-caps` FactCard, with a cap counter animating from 0 to 3.
- **HUD**: yards gained and caps.

### 3. Military: "Operations"
- **Style**: a top-down map. The player moves a unit marker between objectives across terrain (rivers, woods, hills). No combat.
- **Start**: the Sandhurst gate unlocks qualification `rmas`, and then role `army-ops` appears.
- **HUD**: the `army-ops.headlineStats` values, always on screen.
- **Primary objectives** (all required to finish): `targeting` (its meter animates from 40% to 95%), `adventurous-training`, `wales`, `specialist-equipment`, `wessex-storm`, `nato`.
- **Bonus intel** (optional, off the main route): every other `army-ops` item except `commendation`.
- **Finale**: a 20-second "Ops room" sorting game (drag incoming tasks into the right tray), then the `commendation` quote card.

### 4. PA Consulting: "Delivery"
- **Style**: a Scrum board puzzle with To Do, In Progress and Done columns and a 60-second sprint timer.
- **Tickets**: the `skills` arrive in To Do. The player drags them, or taps to advance them, through to Done.
- **Blockers**: some tickets pick up a blocker. Power-ups appear as tokens: `csm` clears one blocker, and `cmi-l7` pauses the timer for 5 seconds.
- **Epics**: the tickets are split into two epics, `pa-archive` and `pa-roadmap`. Completing an epic shows that project's role card and items.
- **Finale**: a "Sprint review" shows `pa-consultant` and both projects, then moves to the Debrief.

## Project structure

```
content/cv.json            CV data (single source of truth)
src/main.js                Phaser config and scene list
src/config.js              constants: sizes, palette, timings
src/data/cv.js             loads and validates cv.json; helpers (getRole, getLevel, ...)
src/scenes/                Boot, Hub, Background, Football, Military, PA, Debrief
src/ui/                    FactCard, SummaryCard, SkipButton, TouchControls, StatCounter
public/assets/             art, audio, public CV PDF
public/assets/CREDITS.md   source and licence for every asset
```

## Art and audio

- Until the art pass, use placeholder coloured shapes only.
- In the art pass, use CC0 packs (e.g. Kenney.nl) or original art, with one palette and one pixel scale across all levels. Log every asset in `CREDITS.md`.

## Build phases

1. **Skeleton**: Boot, Hub, Debrief, four stub levels that jump straight to their SummaryCard, the Skip to CV button, and a cv.json validator that fails loudly when an id is missing.
2. **Background level**, built completely. It becomes the pattern for FactCard, checkpoints and SummaryCard.
3. **Football**, then **Military**, then **PA**, one per session.
4. **Polish**: touch controls, audio, transitions, reduced motion.
5. **Art pass**, then **deploy**.

## Definition of done (every phase)

- `npm run build` passes with no console errors.
- Tested at 360×640 (touch) and 1280×720 (keyboard).
- Every item the level uses can be reached and appears on the SummaryCard.
- No CV text in the scene files. Search the code for phrases from cv.json to check.
- Committed with a clear message.
