// "Skip to CV": a fixed HTML button above the canvas, on every scene.
// On the Debrief it becomes "Back to map".

let game = null;
let mode = 'hidden';

const button = () => document.getElementById('skip');

export function initSkipButton(g) {
  game = g;
  button().addEventListener('click', onClick);
}

// 'skip' | 'back' | 'hidden'
export function setSkipMode(next) {
  mode = next;
  const b = button();
  b.hidden = next === 'hidden';
  b.textContent = next === 'back' ? 'Back to map' : 'Skip to CV';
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
  button().blur();
  goToScene(mode === 'back' ? 'Hub' : 'Debrief');
}
