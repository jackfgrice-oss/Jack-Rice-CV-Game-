// Fits the 480×270 stage to the viewport (integer zoom where it fills enough of
// the screen, otherwise fractional), letterboxes in the current level's darkest
// colour, pins the HTML stage buttons to the canvas corners, and shows a
// rotate prompt on portrait phones.

import { STAGE, IS_TOUCH } from '../config.js';
import { el, uiRoot } from './dom.js';

let game = null;
let rotateNode = null;
let sleeping = false;

export function computeZoom(w, h) {
  const fit = Math.min(w / STAGE.width, h / STAGE.height);
  const whole = Math.floor(fit);
  // Integer zoom when it uses at least 80% of what a fractional fit would.
  if (whole >= 1 && whole / fit >= 0.8) return whole;
  return Math.max(0.5, Math.floor(fit * 100) / 100);
}

export function fitStage() {
  if (!game) return;
  const w = window.innerWidth;
  const h = window.innerHeight;
  const zoom = computeZoom(w, h);
  game.scale.setZoom(zoom);
  const cw = STAGE.width * zoom;
  const chH = STAGE.height * zoom;
  const left = Math.floor((w - cw) / 2);
  const top = Math.floor((h - chH) / 2);
  const root = document.documentElement.style;
  root.setProperty('--zoom', String(zoom));
  root.setProperty('--stage-x', `${left}px`);
  root.setProperty('--stage-y', `${top}px`);
  root.setProperty('--stage-w', `${cw}px`);
  root.setProperty('--stage-h', `${chH}px`);
  updateRotatePrompt(w, h);
}

function updateRotatePrompt(w, h) {
  const portraitPhone = IS_TOUCH && h > w && w < 700;
  if (portraitPhone && !rotateNode) {
    rotateNode = el(
      'div',
      { class: 'rotate', role: 'status' },
      el('div', { class: 'rotate-inner' }, el('p', { class: 'rotate-icon', 'aria-hidden': 'true' }, '⟳'), el('p', {}, 'Turn your phone sideways to play.'), el('p', { class: 'rotate-sub' }, 'Skip to CV works either way.')),
    );
    uiRoot().append(rotateNode);
  } else if (!portraitPhone && rotateNode) {
    rotateNode.remove();
    rotateNode = null;
  }
  // Pause gameplay the same way a lost window focus does (levels listen for
  // it); the loop keeps running so Boot, the Hub and Skip to CV still work.
  const shouldPause = Boolean(portraitPhone);
  if (shouldPause !== sleeping) {
    sleeping = shouldPause;
    game.events.emit(sleeping ? 'blur' : 'focus');
  }
}

// Overlays (cards) keep clear of the Skip/sound group: reserve the band it
// occupies at the top or bottom, but only if it reaches into the card column.
export function updateOverlayReserve() {
  const group = document.querySelector('.stage-left');
  const style = document.documentElement.style;
  style.removeProperty('--ui-reserve-top');
  style.removeProperty('--ui-reserve-bottom');
  if (!group) return;
  const r = group.getBoundingClientRect();
  if (!r.width || !r.height) return;
  const colLeft = (window.innerWidth - Math.min(window.innerWidth - 24, 720)) / 2;
  if (r.right <= colLeft) return;
  if (r.top + r.height / 2 < window.innerHeight / 2) style.setProperty('--ui-reserve-top', `${Math.ceil(r.bottom + 6)}px`);
  else style.setProperty('--ui-reserve-bottom', `${Math.ceil(window.innerHeight - r.top + 6)}px`);
}

// True while the portrait-phone prompt is up (gameplay paused).
export const isAsleep = () => sleeping;

export function setLetterbox(cssColour) {
  document.documentElement.style.setProperty('--letterbox', cssColour);
}

export function initStage(g) {
  game = g;
  window.addEventListener('resize', fitStage);
  window.addEventListener('orientationchange', () => setTimeout(fitStage, 50));
  if (IS_TOUCH) document.body.classList.add('touch');
  // Re-measure whenever a card opens or the layout changes
  new MutationObserver(() => updateOverlayReserve()).observe(uiRoot(), { childList: true });
  new MutationObserver(() => updateOverlayReserve()).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  window.addEventListener('resize', updateOverlayReserve);
  fitStage();
}
