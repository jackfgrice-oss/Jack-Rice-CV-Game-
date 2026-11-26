// On-screen controls for touch devices only: a d-pad (createTouchControls) or
// a floating analogue joystick (createJoystick), each with an action button.
// Levels read `state` each frame (and `vector()` for the joystick);
// `consumeAction()` is a one-shot press.

import { el, mountForScene } from './dom.js';
import { IS_TOUCH } from '../config.js';

const LABELS = { left: '◀', right: '▶', up: '▲', down: '▼', action: '●' };
const NAMES = { left: 'Move left', right: 'Move right', up: 'Move up', down: 'Move down', action: 'Action' };

// Tell the Skip/sound group where the movement control ends
// (CSS --dpad-right, --dpad-bottom); null removes the offset.
function setClearance(node) {
  const style = document.documentElement.style;
  if (!node) {
    document.body.classList.remove('has-dpad');
    return;
  }
  const r = node.getBoundingClientRect();
  style.setProperty('--dpad-right', `${Math.round(r.right + 10)}px`);
  style.setProperty('--dpad-bottom', `${Math.round(window.innerHeight - r.bottom)}px`);
  document.body.classList.add('has-dpad');
}

function actionButton(label, onDown, onUp) {
  const b = el('button', { type: 'button', class: 'touch-btn touch-action', 'aria-label': label }, LABELS.action);
  b.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    try {
      b.setPointerCapture(e.pointerId);
    } catch {
      // synthetic pointers can't be captured
    }
    b.classList.add('pressed');
    onDown();
  });
  const up = (e) => {
    e.preventDefault();
    b.classList.remove('pressed');
    onUp();
  };
  b.addEventListener('pointerup', up);
  b.addEventListener('pointercancel', up);
  b.addEventListener('lostpointercapture', up);
  b.addEventListener('contextmenu', (e) => e.preventDefault());
  return b;
}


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
    destroy() {
      if (!root) return;
      window.removeEventListener('resize', updateClearance);
      root.remove();
      root = null;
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
  function updateClearance() {
    setClearance(root && !root.hidden && root.isConnected ? root.querySelector('.dpad') : null);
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

// Floating analogue joystick. Touch anywhere in the left half of the screen
// and the stick appears under the thumb; drag to move. `vector()` returns
// { x, y } in -1..1 with a small dead zone; `state` mirrors it as booleans.
export function createJoystick(scene, { actionLabel = 'Action' } = {}) {
  const state = { left: false, right: false, up: false, down: false, action: false };
  const vec = { x: 0, y: 0 };
  let actionQueued = false;
  let root = null;
  let home = null;
  const api = {
    kind: 'stick',
    state,
    enabled: IS_TOUCH,
    vector: () => vec,
    consumeAction() {
      const q = actionQueued;
      actionQueued = false;
      return q;
    },
    setVisible(v) {
      if (!root || !IS_TOUCH) return;
      root.hidden = !v;
      setClearance(v ? home : null);
    },
    destroy() {
      if (!root) return;
      window.removeEventListener('resize', onResize);
      root.remove();
      root = null;
      setClearance(null);
    },
  };
  if (!IS_TOUCH) return api;

  const DEAD = 0.18;
  const knob = el('div', { class: 'stick-knob' });
  const label = el('span', { class: 'stick-label' }, 'DRAG');
  const base = el('div', { class: 'stick-base' }, label, knob);
  home = el('div', { class: 'stick-home' });
  const zone = el('div', { class: 'stick-zone', role: 'application', 'aria-label': 'Movement joystick: touch and drag' }, home, base);
  let active = null;
  let cx = 0;
  let cy = 0;

  const place = (x, y) => {
    cx = x;
    cy = y;
    base.style.left = `${x}px`;
    base.style.top = `${y}px`;
  };
  const setKnob = (dx, dy) => {
    knob.style.transform = `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px))`;
  };
  const rest = () => {
    const r = home.getBoundingClientRect();
    place(r.left + r.width / 2, r.top + r.height / 2);
    setKnob(0, 0);
    base.classList.remove('active');
  };
  const update = (x, y) => {
    const R = base.offsetWidth * 0.36;
    let dx = x - cx;
    let dy = y - cy;
    const d = Math.hypot(dx, dy);
    if (d > R) {
      dx = (dx / d) * R;
      dy = (dy / d) * R;
    }
    setKnob(dx, dy);
    const mag = Math.min(1, d / R);
    if (mag < DEAD) {
      vec.x = 0;
      vec.y = 0;
    } else {
      const m = (mag - DEAD) / (1 - DEAD);
      vec.x = ((x - cx) / d) * m;
      vec.y = ((y - cy) / d) * m;
    }
    state.left = vec.x < -0.3;
    state.right = vec.x > 0.3;
    state.up = vec.y < -0.3;
    state.down = vec.y > 0.3;
  };
  const clampTo = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  zone.addEventListener('pointerdown', (e) => {
    if (active !== null) return;
    e.preventDefault();
    active = e.pointerId;
    try {
      zone.setPointerCapture(e.pointerId);
    } catch {
      // synthetic pointers can't be captured
    }
    const half = base.offsetWidth / 2;
    place(clampTo(e.clientX, half + 4, window.innerWidth - half - 4), clampTo(e.clientY, half + 4, window.innerHeight - half - 4));
    base.classList.add('active');
    update(e.clientX, e.clientY);
  });
  zone.addEventListener('pointermove', (e) => {
    if (e.pointerId !== active) return;
    e.preventDefault();
    update(e.clientX, e.clientY);
  });
  const end = (e) => {
    if (e.pointerId !== active) return;
    active = null;
    vec.x = 0;
    vec.y = 0;
    state.left = state.right = state.up = state.down = false;
    rest();
  };
  zone.addEventListener('pointerup', end);
  zone.addEventListener('pointercancel', end);
  zone.addEventListener('lostpointercapture', end);
  zone.addEventListener('contextmenu', (e) => e.preventDefault());

  const action = actionButton(
    actionLabel,
    () => {
      state.action = true;
      actionQueued = true;
    },
    () => {
      state.action = false;
    },
  );
  root = el('div', { class: 'touch-controls touch-stick' }, zone, action);
  mountForScene(scene, root);
  rest();
  setClearance(home);
  const onResize = () => {
    if (!root) return;
    if (active === null) rest();
    setClearance(root.hidden ? null : home);
  };
  window.addEventListener('resize', onResize);
  scene.events.once('shutdown', () => {
    window.removeEventListener('resize', onResize);
    root = null;
    setClearance(null);
  });
  return api;
}
