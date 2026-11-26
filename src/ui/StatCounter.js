// Animated number for an item's `stat`: counts from `from` (default 0) to `to`.
// Instant under prefers-reduced-motion.

import { el } from './dom.js';
import { REDUCED_MOTION } from '../config.js';

const format = (stat, value) => `${stat.prefix ?? ''}${Math.round(value)}${stat.unit ?? ''}`;

export function statCounter(stat, { duration = 900 } = {}) {
  const from = stat.from ?? 0;
  const number = el('strong', { class: 'stat-number', 'aria-live': 'off' }, format(stat, from));
  const node = el('div', { class: 'stat' }, number, el('span', { class: 'stat-caption' }, stat.caption));
  // Screen readers get the final value straight away.
  node.setAttribute('aria-label', `${format(stat, stat.to)} ${stat.caption}`);

  if (REDUCED_MOTION) {
    number.textContent = format(stat, stat.to);
    return node;
  }

  const start = performance.now();
  const tick = (now) => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    number.textContent = format(stat, from + (stat.to - from) * eased);
    if (t < 1 && node.isConnected) requestAnimationFrame(tick);
    else number.textContent = format(stat, stat.to);
  };
  requestAnimationFrame(tick);
  return node;
}
