// Small HTML strip at the top-left: collected count, plus optional level stats
// and a "Skip level" button that appears after two failures in a row.

import { el, mountForScene } from './dom.js';

export function createHud(scene, { onSkipLevel } = {}) {
  const count = el('span', { class: 'hud-count', 'aria-live': 'polite' }, '');
  const stats = el('span', { class: 'hud-stats' });
  const skip = el('button', { type: 'button', class: 'btn btn-secondary hud-skip', hidden: true }, 'Skip level');
  skip.addEventListener('click', () => {
    skip.blur();
    onSkipLevel?.();
  });
  const hint = el('div', { class: 'hud-hint', role: 'status', hidden: true });
  const root = el('div', { class: 'hud' }, el('div', { class: 'hud-row' }, count, stats), hint, skip);
  mountForScene(scene, root);
  return {
    // Tutorial prompts and short messages. Pass null to hide.
    setHint(text) {
      if (hint.textContent === (text || '')) return;
      hint.textContent = text || '';
      hint.hidden = !text;
    },
    setCount(got, total) {
      count.textContent = `Collected ${got} / ${total}`;
    },
    setStats(list) {
      stats.replaceChildren(...list.map((s) => el('span', { class: 'hud-stat' }, el('strong', {}, s.value), ' ', s.caption)));
    },
    showSkip() {
      skip.hidden = false;
    },
    hideSkip() {
      skip.hidden = true;
    },
  };
}
