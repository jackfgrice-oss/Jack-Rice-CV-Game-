import { isMuted, setMuted, onMuteChange, play } from '../audio.js';

// The HTML buttons pinned to the stage: "Skip to CV" (bottom-left, always
// visible), "Skip level" beside it when offered, and the control hint
// (bottom-right; hidden on touch devices, where the on-screen buttons replace it).

let game = null;
let mode = 'hidden';

const $ = (id) => document.getElementById(id);

export function initSkipButton(g) {
  game = g;
  $('skip').addEventListener('click', onClick);
  const mute = $('mute');
  const render = (m) => {
    mute.textContent = m ? '♪ OFF' : '♪ ON';
    mute.setAttribute('aria-pressed', String(!m));
    mute.setAttribute('aria-label', m ? 'Sound off' : 'Sound on');
  };
  render(isMuted());
  onMuteChange(render);
  mute.addEventListener('click', () => {
    mute.blur();
    setMuted(!isMuted());
    if (!isMuted()) play('select');
  });
}

// 'skip' | 'back' | 'hidden'. Every scene calls this on entry, which also
// hides the controls toggle until a scene that offers one shows it.
export function setSkipMode(next) {
  mode = next;
  setControlToggle(null);
  const b = $('skip');
  b.hidden = next === 'hidden';
  b.textContent = next === 'back' ? 'BACK TO MAP' : 'SKIP TO CV';
}

// 'bottom' (default) or 'top': scenes whose bottom-left corner holds a tap
// target (the ops-room trays) move the Skip/sound group under the HUD.
export function setStageUiPlacement(where) {
  document.body.classList.toggle('ui-top', where === 'top');
}

// The movement-controls toggle (touch devices, Football only for now).
// label: the control in use ('STICK' or 'D-PAD'); null hides the button.
export function setControlToggle(label, onClick, ariaLabel) {
  const b = $('ctrl');
  b.hidden = !label;
  if (!label) {
    b.onclick = null;
    return;
  }
  b.textContent = label;
  b.setAttribute('aria-label', ariaLabel || label);
  b.onclick = () => {
    b.blur();
    onClick();
  };
}

// The hint is hidden on touch devices (the on-screen controls replace it),
// unless `touch` is set: the Hub uses it for "tap a pin" and locked-pin messages.
export function setHint(text, { touch = false } = {}) {
  const h = $('hint');
  h.textContent = text || '';
  h.hidden = !text;
  h.classList.toggle('touch-ok', Boolean(text) && touch);
}

export function setSkipLevel(onClick) {
  const b = $('skip-level');
  b.hidden = !onClick;
  b.onclick = onClick
    ? () => {
        b.blur();
        onClick();
      }
    : null;
}

export function goToScene(key, data) {
  const active = game.scene.getScenes(true);
  if (!active.length) {
    game.scene.start(key, data);
    return;
  }
  active.slice(1).forEach((s) => s.scene.stop());
  active[0].scene.start(key, data);
}

function onClick() {
  // Drop focus so Space on the next scene isn't swallowed by this button.
  $('skip').blur();
  goToScene(mode === 'back' ? 'Hub' : 'Debrief');
}
