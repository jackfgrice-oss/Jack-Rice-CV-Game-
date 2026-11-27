# CV Game: Jack Rice

A short browser game that presents Jack Rice's CV as four playable levels: Background, American Football, Military and PA Consulting. The players are recruiters and hiring managers, mainly in defence tech. They play once, often on a phone, for 3–5 minutes in total. Whenever the game gets in the way of the CV, the CV wins.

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
- The only logo allowed is Jack's helmet logo (`public/assets/brand/helmet_{16,32,64}.png`). No other logos, crests, badges or brand marks (MOD, British Army, Royal Anglian Regiment, PA Consulting, NFL, GB American Football, NTU, CMI, Scrum Alliance). Writing the names as text is fine.
- In the Military level, Jack wears a helmet and carries a rifle as part of his uniform. The rifle is never aimed or fired. There is no combat, weapons fire or casualties anywhere in the game.

## How cv.json is structured

- `meta`: name, tagline (three traits), location, contact details and the path to the public CV PDF.
- `profile`: the professional profile paragraph.
- `qualifications` and `skills`: in CV order.
- `roles`: newest first. Project roles have a `parentId`, and each role has `items`.
- An item's `type` is `responsibility`, `achievement` or `quote`. An optional `stat` drives counters and meters: `{ from (default 0), to, prefix?, unit?, caption }`.
- `gb-caps.caps` lists the three GB caps in order, with opponent name and code. The Football level's drives come from it.
- `levels`: which qualifications and roles each level uses, by id. The PA level also has `epics`: which skills belong to each project role (Jack's split).

## Art direction

**Look:** 16-bit pixel art, playful but clean. It's one art style throughout, and each level has its own palette. Each level has a style frame in `docs/art/` showing the target look. Match its camera, sprite scale, outline, HUD and panel style.
- `background_gameplay.png`: Background level.
- `football_gameplay.png` and `football_factcard.png`: Football level, and the FactCard style used in every level.
- `military_gameplay.png` and `military_opsroom.png`: Military level and its ops room finale.
- `pa_gameplay.png`: PA level.
- `character_sheet.png`: Jack in all four outfits, plus the team kits.
- The hub map has no style frame yet. Follow the Hub palette and the description below.

**References** (`docs/art/references/`, git-ignored): use these for camera angle, scale, mood and likeness only. Never copy art from them, and never copy any of these files into `public/` or commit them. They include Jack's personal photos and third-party screenshots.
- `retro-football.png`: the camera, field layout and player scale for the Football level.
- `command-post.png`: the detail level and earthy warmth for the Military level.
- `pixel-city.png`: the bright side-scrolling street and skyline for the Background level.
- `jack-headshot.png`, `jack-gb-football.jpg`, `jack-military.png`: Jack's likeness, the real GB kit and the uniform. They are drawing references only and never appear in the game.

**Starting art:** `public/assets/sprites/` already has Jack's four 24×32 outfits, his two 12×18 top-down sprites and a 12×18 player in each team's kit. `docs/art/source/` holds the Python (Pillow) scripts that drew the style frames and sprites. Port them, or reuse their pixel maps, when building the sprite generator, so the game matches the frames.

**Technical:**
- `docs/art/art-spec.json` is the source of truth for every palette, kit, skin ramp and the player sprite template. Load it into `src/config.js` rather than retyping hex values.
- Base resolution is 480×270, using Phaser `pixelArt: true`, `roundPixels: true` and Scale.FIT. Use integer zoom where possible, and letterbox with the level's darkest colour.
- Tiles are 16×16. Sprites are 24×32 in the side-view levels (Background, PA) and 12×18 in the top-down levels (Football, Military).
- Every sprite has a 1px outline in `UI.ink`, with light from the top left and at most 3 shades per material.
- No anti-aliasing. No smooth gradients, apart from dithered sky bands. Transparency is used only for the dim layer behind UI panels and for rain.

**Text and UI:**
- Fonts: Press Start 2P for headings, the HUD and buttons, and Pixelify Sans for body text. Both are OFL-licensed; install them from `@fontsource/press-start-2p` and `@fontsource/pixelify-sans`.
- FactCard, SummaryCard and Debrief are HTML overlays on top of the canvas, so text is sharp, selectable and readable by screen readers. Style them like the style frame: paper panel, 2px ink border, 1px gold inner rule, navy title bar with gold text.
- Buttons are navy with a gold rule. "Skip to CV" sits bottom-left, and the control hint sits bottom-right.

**Jack's character:** one base body with four outfits, drawn from his photos. He has short brown hair, a full brown moustache, blue eyes, fair skin and a tall, broad build (6'3"). His colours are under `jack` in art-spec.json.
- Background: grey hoodie, jeans and white trainers.
- Football: the real GB kit, number 3. White helmet with a small gold mark (not the real GB emblem), red jersey with navy and white shoulder stripes, a white number, navy pants with a gold side stripe, white socks and black boots. On the field he has a gold ring at his feet, a gold star and a "#3" label.
- Military: multi-terrain camouflage (`camo_a`–`camo_d`), a plate carrier, a helmet with scrim, face cam paint, brown boots, and a rifle held at low ready, pointing down and never aimed.
- PA: navy suit with an open-collared white shirt.
- In top-down levels, every other player uses the same 12×18 template in their own kit. Other soldiers use the camouflage kit with a different skin ramp from Jack.

**Each level:**
- **Hub map:** a stylised pixel map of the UK and northern Europe, in the Hub palette. Each level has a pin: Nottingham (Background), Helsinki (Football), Wales (Military) and London (PA). Smaller markers show Germany, Finland and Corsica. A dashed path links the pins in level order, and Jack walks between them.
- **Background:** a sunny side-scroller with three parallax layers (sky bands, far skyline, street front), as in `pixel-city.png`. It runs from a red-brick university campus, past a gym, to the London skyline.
- **Football:** matches the style frame. A crowd fills the stands along the top, with "GREAT BRITAIN" ad boards and a sideline bench below them. Mown stripes run every 5 yards, with yard numbers (upside down on the far side) and the helmet logo at midfield. The one drive is floodlit night against Finland in Helsinki. The scoreboard shows each opponent's flag and kit.
- **Military:** a ¾ top-down view (like Stardew Valley, not isometric, to keep collisions simple), with detail and warmth taken from `command-post.png`. The setting is the Welsh hills in heavy rain: rolling hills, dry-stone walls, sheep, mud tracks and mist. Rain falls as 1px diagonal streaks with ripples in puddles, and drops to a light drizzle when reduced motion is on. Objectives are sandbagged positions and tents with crates. The finale moves indoors to an ops room: dark, with a wall of screens and computers glowing cyan, green and amber, and a map table. The screens show the headline stats and the targeting meter.
- **PA:** a bright modern office in side view, with white walls, big windows onto London, light wood desks, plants and a glass meeting room. The Scrum board is a large whiteboard with pixel sticky-note tickets in yellow, pink, blue and green. Jack stands beside it in his suit. The power-ups are text badges reading "CSM" and "CMI L7", with no official logos.

**Assets (free only):**
- Use free packs whose licence allows use on a public site: CC0 is preferred, and CC-BY with credit is fine. Look on Kenney.nl, OpenGameArt.org (filtered to CC0) and itch.io's free assets, checking each licence. Recolour everything to the level palette, and log each asset's source and licence in `public/assets/CREDITS.md`.
- Where no free pack fits (players in these kits, Jack's outfits, the ops room screens), draw original sprites. Store them as pixel-map data in `scripts/sprites/` and generate PNGs with a build script. Make one player base from `art-spec.json` and palette-swap it for each team.
- Sound: free CC0 effects only (e.g. Kenney audio packs), muted by default.

## Shared UX (all levels)

- **Hub map**: the four level pins in order. Each level unlocks when the previous one is complete, and everything stays unlocked after one full play-through.
- **Length**: 60–90 seconds per level for an average player. Military may run to 2 minutes.
- **No hard fail**: being caught, tackled or missing a tackle sends the player back to the last checkpoint or replays the down. Nothing ever restarts the level. After two failures in a row, offer "Skip level".
- **FactCard**: collecting an item shows its `label` and `detail`, plus an animated `stat` if it has one. One key or tap dismisses it, and gameplay pauses while it's open.
- **SummaryCard**: every level ends with a plain-text card listing that level's roles and every item's `detail`. Items the player missed appear greyed out but still readable.
- **Skip to CV**: always visible, and opens the Debrief scene.
- **Debrief**: shows the whole CV from cv.json as readable, selectable text in CV order (profile, qualifications, skills, career history), with email, LinkedIn and PDF download links.
- **Controls**: arrow keys or WASD, with Space for actions. On touch devices only, show an on-screen d-pad and action button.
- **Accessibility**: body text at least 16px on a 360px-wide screen. Never use colour as the only signal. Respect `prefers-reduced-motion` (no screen shake or flashing, lighter rain). Pause when the tab loses focus. Audio is muted by default, with a toggle.
- **Performance**: initial load under 2 MB. Each level loads its own assets when it starts.

## Levels

### 1. Background: "Pre-season"
- **Style**: a side-scrolling platformer that doubles as the controls tutorial, with prompts for move, jump and collect in the first 10 seconds.
- **Items**: the three `meta.tagline` traits as pickups, qualification `ba`, and role `dw-sales` with its items.
- **Finale**: reaching the end flag opens the professional profile (`profile`) as a scroll.

### 2. American Football: "Game day"
- **Style**: the angled top-down field from the style frame. Jack is #3, the middle linebacker, on defence for GB.
- **The read**: before each snap, the offence's likely routes show as dotted lines. The player moves Jack with the arrow keys and presses Space to tackle when the ball carrier is in range. A missed tackle replays the down.
- **How to play**: the level opens with a How-to-play card (the controls for the device, the route read, tackling and the 4th-down interception). The drive starts when it closes.
- **Drive**: one drive (Jack's call, Nov 2026), against the last entry in `gb-caps.caps` (Finland, Helsinki, floodlit). The earlier caps show as already won. Four downs; a first down resets them.
  - Tackles on downs 1–3 show `ntu-renegades`, `international` and `army-mvp`, one per tackle, in that order.
  - On 4th down the offence passes. The finale is an interception returned for a touchdown, which awards cap 3 and opens the `gb-caps` FactCard.
- **HUD**: score with flags, down and distance, and caps out of 3 (helmet icons fill gold as caps are won).

### 3. Military: "Operations"
- **Style**: a top-down map of the Welsh hills in the rain (see Art direction). The player moves Jack between objectives. No combat.
- **Start**: the Sandhurst gate unlocks qualification `rmas`, and then role `army-ops` appears.
- **HUD**: the `army-ops.headlineStats` values, always on screen.
- **Primary objectives** (all required to finish): `targeting` (its meter animates from 40% to 95%), `adventurous-training`, `wales`, `specialist-equipment`, `wessex-storm`, `nato`.
- **Bonus intel** (optional, off the main route): every other `army-ops` item except `commendation`.
- **Finale**: Jack enters the ops room. A 20-second sorting game runs on the screens (drag incoming tasks into the right tray), followed by the `commendation` quote card.

### 4. PA Consulting: "Delivery"
- **Style**: the bright office and whiteboard Scrum board (see Art direction), with To Do, In Progress and Done columns and a 60-second sprint timer.
- **Tickets**: the `skills` arrive in To Do as sticky notes. The player drags them, or taps to advance them, through to Done.
- **Blockers**: some tickets pick up a blocker. Power-ups appear as tokens: `csm` clears one blocker, and `cmi-l7` pauses the timer for 5 seconds.
- **Epics**: the tickets are split into two epics, `pa-archive` and `pa-roadmap`. Completing an epic shows that project's role card and items.
- **Finale**: a "Sprint review" shows `pa-consultant` and both projects, then moves to the Debrief.

## Project structure

```
content/cv.json                CV data (single source of truth for content)
docs/art/art-spec.json         palettes, kits, skin ramps, sprite template (source of truth for look)
docs/art/*.png                 style frames and palette sheet
docs/art/references/           Jack's reference images and photos (git-ignored, never published)
docs/art/source/               Pillow scripts that drew the style frames and sprites
public/assets/sprites/         starting sprites for Jack, players and team kits
scripts/sprites/               pixel-map sprite data + PNG generator
src/main.js                    Phaser config and scene list
src/config.js                  constants loaded from art-spec.json, sizes, timings
src/data/cv.js                 loads and validates cv.json; helpers (getRole, getLevel, ...)
src/scenes/                    Boot, Hub, Background, Football, Military, PA, Debrief
src/ui/                        FactCard, SummaryCard, SkipButton, TouchControls, StatCounter (HTML overlays)
public/assets/brand/           helmet logo at 16, 32 and 64px
public/assets/                 art, audio, public CV PDF, CREDITS.md
```

## Build phases

1. **Skeleton**: Boot, Hub, Debrief, four stub levels that jump straight to their SummaryCard, and the Skip to CV button. Add the fonts and the HTML panel styles, plus a cv.json validator that fails loudly when an id is missing.
2. **Art kit**: set up the sprite generator, starting from `public/assets/sprites/` and `docs/art/source/`. Add walk, jump and tackle animation frames for Jack and the players.
3. **Background level**, built completely with final art. It becomes the pattern for FactCard, checkpoints and SummaryCard.
4. **Football** (match the style frame), then **Military**, then **PA**, one per session.
5. **Polish**: hub map art, touch controls, audio, transitions, reduced motion.
6. **Deploy**.

## Definition of done (every phase)

- `npm run build` passes with no console errors.
- Tested at 360×640 (touch) and 1280×720 (keyboard).
- The level uses its palette from art-spec.json, the right sprite size and the 1px ink outline. Where a style frame exists, compare a screenshot against it.
- Every item the level uses can be reached and appears on the SummaryCard.
- No CV text in the scene files. Search the code for phrases from cv.json to check.
- Every asset is listed in CREDITS.md.
- Committed with a clear message.
