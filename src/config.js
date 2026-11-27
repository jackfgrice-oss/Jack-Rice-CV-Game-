// Game constants. Colours come from docs/art/art-spec.json (the source of truth
// for the look). No CV text lives here: only ids that point into content/cv.json,
// plus game text (level names, button labels) that makes no claims about Jack.

import artSpec from '../docs/art/art-spec.json' with { type: 'json' };

export const ART = artSpec;
export const UI = artSpec.palettes.UI;
export const PALETTES = artSpec.palettes;
export const KITS = artSpec.kits;
// The PA palette key is the firm's name; look it up by prefix so the name stays out of code.
const PA_PALETTE = Object.entries(PALETTES).find(([k]) => k.startsWith('PA '))[1];
export const JACK = artSpec.jack;

export const STAGE = { width: artSpec.resolution.width, height: artSpec.resolution.height, tile: artSpec.resolution.tile };
export const HUD_HEIGHT = 16;

// Hex string -> 0xRRGGBB for Phaser.
export const toHex = (css) => parseInt(css.replace('#', ''), 16);

export const FONT_HEAD = '"Press Start 2P", monospace';
export const FONT_BODY = '"Pixelify Sans", system-ui, sans-serif';

export const REDUCED_MOTION =
  typeof window !== 'undefined' &&
  typeof window.matchMedia === 'function' &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export const IS_TOUCH =
  typeof window !== 'undefined' &&
  typeof window.matchMedia === 'function' &&
  window.matchMedia('(hover: none) and (pointer: coarse)').matches;

export const STORAGE_KEY = 'jrcv:progress:v1';

// Level design. Order here is the play order and must match cv.json `levels`.
// `refs` lists every cv.json id the level's design depends on; the validator
// checks each one exists and belongs to that level. `palette` names the entry
// in art-spec.json and `letterbox` its darkest colour, used around the stage.
export const LEVEL_DESIGN = [
  {
    id: 'background',
    scene: 'Background',
    name: 'Pre-season',
    palette: 'Background',
    letterbox: PALETTES.Background.road,
    includes: ['tagline', 'profile'],
    refs: { qualifications: ['ba'], roles: ['dw-sales'], items: {} },
  },
  {
    id: 'football',
    scene: 'Football',
    name: 'Game day',
    palette: 'Football',
    letterbox: PALETTES.Football.night_sky,
    includes: [],
    refs: {
      qualifications: [],
      roles: ['athlete'],
      items: {
        // One drive per entry in gb-caps.caps, in order; the first tackle of
        // each drive shows these items.
        driveItems: ['ntu-renegades', 'international', 'army-mvp'],
        finale: ['gb-caps'],
      },
      capsItem: 'gb-caps',
    },
  },
  {
    id: 'military',
    scene: 'Military',
    name: 'Operations',
    palette: 'Military',
    letterbox: PALETTES.Military.ops_bg,
    includes: [],
    refs: {
      qualifications: ['rmas'],
      roles: ['army-ops'],
      items: {
        primary: ['targeting', 'adventurous-training', 'wales', 'specialist-equipment', 'wessex-storm', 'nato'],
        finale: ['commendation'],
        // Bonus intel = every other army-ops item.
      },
    },
  },
  {
    id: 'pa',
    scene: 'PA',
    name: 'Delivery',
    palette: Object.keys(PALETTES).find((k) => k.startsWith('PA ')),
    letterbox: PA_PALETTE.carpet,
    includes: ['skills'],
    refs: {
      qualifications: ['csm', 'cmi-l7'],
      roles: ['pa-consultant', 'pa-archive', 'pa-roadmap'],
      items: {},
      powerUps: { clearBlocker: 'csm', pauseTimer: 'cmi-l7' },
      epics: ['pa-archive', 'pa-roadmap'],
    },
  },
];

export const HUB_LETTERBOX = PALETTES['Hub map'].sea_dk;

// Title screen wording (Jack's, for the role this version of the game is for).
// Change it here to retarget the game; {name} is filled from cv.json meta.name.
export const TITLE_SCREEN = {
  title: 'Defence AI Scaleup',
  subtitle: 'Mission Operations',
  prompt: 'Why {name}?',
};

// The role page linked from the CV (MissionOps scene). The content lives in
// cv.json under missionOps; #mission-operations opens the page directly.
export const ROLE_PAGE = {
  hash: 'mission-operations',
  heading: TITLE_SCREEN.subtitle,
  button: `Link to ${TITLE_SCREEN.subtitle}`,
  back: 'Back to CV',
  contents: 'On this page',
  experience: 'Experience',
  skills: 'Related skills',
};
