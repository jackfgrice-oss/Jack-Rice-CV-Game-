// On-screen d-pad and action button, shown on touch devices only.
// Levels read `state` each frame; `consumeAction()` is a one-shot press.

import { el, mountForScene } from './dom.js';
import { IS_TOUCH } from '../config.js';

const LABELS = { left: '◀', right: '▶', up: '▲', down: '▼', action: '●' };
const NAMES = { left: 'Move left', right: 'Move right', up: 'Move up', down: 'Move down', action: 'Action' };

export function createTouchControls(scene, { directions = ['left', 'right'], action = true, actionLabel = 'Action' } = {}) {
  const state = { left: false, right: false, up: false, down: false, action: false };
  let actionQueued = false;
  let root = null;
  const api = {
    state,
    enabled: IS_TOUCH,
    consumeAction() {
      const q = actionQueued;
      actionQueued = false;
      return q;
    },
    setVisible(v) {
      if (!root || !IS_TOUCH) return;
      root.hidden = !v;
      updateClearance();
    },
  };
  if (!IS_TOUCH) return api;

  const bind = (btn, key) => {
    const down = (e) => {
      e.preventDefault();
      btn.setPointerCapture?.(e.pointerId);
      state[key] = true;
      if (key === 'action') actionQueued = true;
      btn.classList.add('pressed');
    };
    const up = (e) => {
      e.preventDefault();
      state[key] = false;
      btn.classList.remove('pressed');
    };
    btn.addEventListener('pointerdown', down);
    btn.addEventListener('pointerup', up);
    btn.addEventListener('pointercancel', up);
    btn.addEventListener('lostpointercapture', up);
    btn.addEventListener('contextmenu', (e) => e.preventDefault());
  };

  const pad = el('div', { class: `dpad dpad-${directions.length > 2 ? 'four' : 'two'}` });
  for (const dir of directions) {
    const b = el('button', { type: 'button', class: `touch-btn dir-${dir}`, 'aria-label': NAMES[dir] }, LABELS[dir]);
    bind(b, dir);
    pad.append(b);
  }
  root = el('div', { class: 'touch-controls', 'aria-hidden': 'false' }, pad);
  if (action) {
    const b = el('button', { type: 'button', class: 'touch-btn touch-action', 'aria-label': actionLabel }, LABELS.action);
    bind(b, 'action');
    root.append(b);
  }
  mountForScene(scene, root);
  // Tell the Skip/sound group where the d-pad ends (CSS --dpad-right, --dpad-bottom)
  function updateClearance() {
    const style = document.documentElement.style;
    if (!root || root.hidden || !root.isConnected) {
      document.body.classList.remove('has-dpad');
      return;
    }
    const r = root.querySelector('.dpad').getBoundingClientRect();
    style.setProperty('--dpad-right', `${Math.round(r.right + 10)}px`);
    style.setProperty('--dpad-bottom', `${Math.round(window.innerHeight - r.bottom)}px`);
    document.body.classList.add('has-dpad');
  }
  updateClearance();
  window.addEventListener('resize', updateClearance);
  scene.events.once('shutdown', () => {
    window.removeEventListener('resize', updateClearance);
    root = null;
    updateClearance();
  });
  return api;
}
