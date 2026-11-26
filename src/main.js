import Phaser from 'phaser';
import './styles.css';
import { PALETTE, FONT_FAMILY } from './config.js';
import { initSkipButton } from './ui/SkipButton.js';
import Boot from './scenes/Boot.js';
import Hub from './scenes/Hub.js';
import Background from './scenes/Background.js';
import Football from './scenes/Football.js';
import Military from './scenes/Military.js';
import PA from './scenes/PA.js';
import Debrief from './scenes/Debrief.js';

// One palette for canvas and HTML: expose config colours as CSS variables.
const root = document.documentElement.style;
const toVar = (k) => `--${k.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}`;
for (const [k, v] of Object.entries(PALETTE)) if (typeof v === 'string') root.setProperty(toVar(k), v);
root.setProperty('--font', FONT_FAMILY);

const game = new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  backgroundColor: PALETTE.bg,
  banner: false,
  physics: {
    default: 'arcade',
    arcade: { gravity: { x: 0, y: 0 }, debug: false },
  },
  scale: {
    mode: Phaser.Scale.RESIZE,
    parent: 'game',
    width: '100%',
    height: '100%',
  },
  scene: [Boot, Hub, Background, Football, Military, PA, Debrief],
});

initSkipButton(game);

// ?debug exposes the game object for automated testing.
if (new URLSearchParams(window.location.search).has('debug')) window.__game = game;
