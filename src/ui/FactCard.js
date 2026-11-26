// Pop-up shown when the player collects something. The level pauses while it is
// open; one key (Space, Enter or Escape) or one tap anywhere dismisses it.
// Styled like docs/art/football_factcard.png: navy title bar with the helmet
// icon and eyebrow, paper body, red "SPACE / TAP TO CONTINUE" line.
//
// openFactCard({ scene, eyebrow, title, subtitle, body, quote, stat, onClose })
// Every string passed in comes from cv.json or is game text with no claims about Jack.

import { el, uid, mountForScene } from './dom.js';
import { statCounter } from './StatCounter.js';
import { IS_TOUCH } from '../config.js';

const DISMISS_KEYS = new Set(['Space', 'Enter', 'NumpadEnter', 'Escape']);
const HELMET = `${import.meta.env.BASE_URL}assets/brand/helmet_32.png`;

export function openFactCard({ scene, eyebrow, title, subtitle, body, quote, stat, onClose }) {
  const titleId = uid('fact-title');
  const hint = IS_TOUCH ? 'Tap to continue' : 'Space / tap to continue';

  const overlay = el(
    'div',
    { class: 'overlay overlay-fact', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': titleId },
    el(
      'div',
      { class: 'card card-fact' },
      el('div', { class: 'card-title' }, el('img', { src: HELMET, alt: '' }), el('span', {}, eyebrow || 'Collected')),
      el(
        'div',
        { class: 'card-inner' },
        el(
          'div',
          { class: 'card-body card-body-fact', tabindex: '-1' },
          el('h2', { id: titleId, class: 'fact-title' }, title),
          subtitle ? el('p', { class: 'fact-subtitle' }, subtitle) : null,
          stat ? statCounter(stat) : null,
          quote ? el('blockquote', { class: 'quote' }, el('p', {}, quote)) : null,
          body ? el('p', { class: 'fact-body' }, body) : null,
        ),
        el('footer', { class: 'card-footer card-footer-fact' }, el('button', { type: 'button', class: 'continue-hint' }, hint)),
      ),
    ),
  );

  let closed = false;
  const close = () => {
    if (closed) return;
    closed = true;
    window.removeEventListener('keydown', onKey, true);
    overlay.remove();
    onClose?.();
  };
  const onKey = (e) => {
    if (!DISMISS_KEYS.has(e.code)) return;
    e.preventDefault();
    e.stopPropagation();
    close();
  };

  // Ignore the tap that opened the card: listen from the next frame.
  requestAnimationFrame(() => {
    if (closed) return;
    overlay.addEventListener('pointerup', (e) => {
      e.preventDefault();
      close();
    });
    window.addEventListener('keydown', onKey, true);
  });

  mountForScene(scene, overlay);
  scene.events.once('shutdown', () => window.removeEventListener('keydown', onKey, true));
  overlay.querySelector('.card-body').focus({ preventScroll: true });
  return { close };
}
