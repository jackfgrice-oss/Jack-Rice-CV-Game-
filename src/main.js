import Phaser from 'phaser';
import '@fontsource/press-start-2p/latin.css';
import '@fontsource/pixelify-sans/latin-400.css';
import '@fontsource/pixelify-sans/latin-700.css';
import './styles.css';
import { STAGE, UI, PALETTES, HUB_LETTERBOX } from './config.js';
import { initSkipButton } from './ui/SkipButton.js';
import { initStage, setLetterbox } from './ui/stage.js';
import { isRaining } from './audio.js';
import { guardTouchPointers, canvasOnlyTouches } from './ui/touchGuard.js';
import Boot from './scenes/Boot.js';
import Title from './scenes/Title.js';
import Hub from './scenes/Hub.js';
import Background from './scenes/Background.js';
import Football from './scenes/Football.js';
import Military from './scenes/Military.js';
import PA from './scenes/PA.js';
import Debrief from './scenes/Debrief.js';
import MissionOps from './scenes/MissionOps.js';

// One palette for canvas and HTML: expose the UI colours as CSS variables.
const root = document.documentElement.style;
for (const [k, v] of Object.entries(UI)) root.setProperty(`--ui-${k.replace(/_/g, '-')}`, v);
root.setProperty('--hub-sea', PALETTES['Hub map'].sea);
setLetterbox(HUB_LETTERBOX);

const game = new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: STAGE.width,
  height: STAGE.height,
  backgroundColor: UI.ink,
  pixelArt: true,
  roundPixels: true,
  banner: false,
  physics: {
    default: 'arcade',
    arcade: { gravity: { x: 0, y: 0 }, debug: false },
  },
  scale: {
    mode: Phaser.Scale.NONE,
    autoCenter: Phaser.Scale.CENTER_BOTH,
    parent: 'game',
  },
  scene: [Boot, Title, Hub, Background, Football, Military, PA, Debrief, MissionOps],
});

initStage(game);
initSkipButton(game);

// ?debug exposes the game object for automated testing.
guardTouchPointers(game);
canvasOnlyTouches(game);

if (new URLSearchParams(window.location.search).has('debug')) {
  window.__game = game;
  window.__audio = { isRaining };
}
