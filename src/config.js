// Game constants. No CV text lives here: only ids that point into content/cv.json,
// plus game text (level names, button labels) that makes no claims about Jack.

export const PALETTE = {
  bg: '#0f1720',
  panel: '#17212b',
  panelEdge: '#2a3947',
  text: '#e8edf2',
  subtle: '#c2ccd6', // secondary text
  muted: '#a3aeba', // "missed" text: still readable on panel
  pathOpen: '#8fa3b5',
  accent: '#f2b33d',
  accentText: '#1a1300',
  locked: '#4a5866',
  focus: '#7cc4ff',
  levels: {
    background: '#2f6f8f',
    football: '#3f7d3a',
    military: '#6b6a3a',
    pa: '#6a4a8c',
  },
};

// Hex string -> 0xRRGGBB for Phaser.
export const toHex = (css) => parseInt(css.replace('#', ''), 16);

export const FONT_FAMILY =
  'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';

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
// checks each one exists and belongs to that level.
export const LEVEL_DESIGN = [
  {
    id: 'background',
    scene: 'Background',
    name: 'Pre-season',
    includes: ['tagline', 'profile'],
    refs: {
      qualifications: ['ba'],
      roles: ['dw-sales'],
      items: {},
    },
  },
  {
    id: 'football',
    scene: 'Football',
    name: 'Game day',
    includes: [],
    refs: {
      qualifications: [],
      roles: ['athlete'],
      items: {
        checkpoints: ['ntu-renegades', 'international', 'army-mvp'],
        finale: ['gb-caps'],
      },
    },
  },
  {
    id: 'military',
    scene: 'Military',
    name: 'Operations',
    includes: [],
    refs: {
      qualifications: ['rmas'],
      roles: ['army-ops'],
      items: {
        primary: [
          'targeting',
          'adventurous-training',
          'wales',
          'specialist-equipment',
          'wessex-storm',
          'nato',
        ],
        finale: ['commendation'],
        // Bonus intel = every other army-ops item (derived in Phase 3).
      },
    },
  },
  {
    id: 'pa',
    scene: 'PA',
    name: 'Delivery',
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
