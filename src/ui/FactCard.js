// Pop-up shown when the player collects something. The level pauses while it is
// open; one key (Space, Enter or Escape) or one tap anywhere dismisses it.
// Styled like docs/art/football_factcard.png: navy title bar with a gold star
// and the eyebrow, paper body, red "SPACE / TAP TO CONTINUE" line.
//
// openFactCard({ scene, eyebrow, title, subtitle, body, quote, stat, steps, extra, continueText, onClose })
// `steps` (strings or DOM nodes) renders as a numbered list, `extra` as a node
// after it; both are used by the How-to-play cards.
// Every string passed in comes from cv.json or is game text with no claims about Jack.

import { el, uid, mountForScene } from './dom.js';
import { statCounter } from './StatCounter.js';
import { IS_TOUCH } from '../config.js';

const DISMISS_KEYS = new Set(['Space', 'Enter', 'NumpadEnter', 'Escape']);
const STAR = `${import.meta.env.BASE_URL}assets/gen/icon_star.png`;

export function openFactCard({ scene, eyebrow, title, subtitle, body, quote, stat, steps, extra, continueText, onClose }) {
  const titleId = uid('fact-title');
  const hint = continueText || (IS_TOUCH ? 'Tap to continue' : 'Space / tap to continue');

  const overlay = el(
    'div',
    { class: 'overlay overlay-fact', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': titleId },
    el(
      'div',
      { class: `card card-fact${steps?.length ? ' card-howto' : ''}` },
      el('div', { class: 'card-title' }, el('img', { src: STAR, alt: '' }), el('span', { id: title ? null : titleId }, eyebrow || 'Collected')),
      el(
        'div',
        { class: 'card-inner' },
        el(
          'div',
          { class: 'card-body card-body-fact', tabindex: '-1' },
          title ? el('h2', { id: titleId, class: 'fact-title' }, title) : null,
          subtitle ? el('p', { class: 'fact-subtitle' }, subtitle) : null,
          stat ? statCounter(stat) : null,
          quote ? el('blockquote', { class: 'quote' }, el('p', {}, quote)) : null,
          body ? el('p', { class: 'fact-body' }, body) : null,
          steps?.length ? el('ol', { class: 'howto' }, steps.map((st) => el('li', {}, st))) : null,
          extra || null,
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

  // Close on a tap anywhere, but not at the end of a scroll or drag (long
  // cards scroll on phones). Ignore the tap that opened the card: listen
  // from the next frame.
  //
  // Close on `click`, the last event of a tap, not on `pointerup`: removing
  // the card at pointerup sent the tap's `touchend` to a detached element, so
  // Phaser (which hears touchend on window) never saw the finger lift. On an
  // iPhone that left its touch pointer stuck and every later canvas tap (map
  // pins, sprint notes, ops trays) was ignored. Phones also send no click
  // after a scroll, or for a tap that stops a fling.
  let down = null;
  const scroller = overlay.querySelector('.card-body');
  requestAnimationFrame(() => {
    if (closed) return;
    overlay.addEventListener('pointerdown', (e) => {
      down = { x: e.clientX, y: e.clientY, scroll: scroller.scrollTop };
    });
    overlay.addEventListener('click', (e) => {
      // a click with no pointer (keyboard, screen reader) on the continue button
      const assistive = !down && e.detail === 0 && e.target.closest('.continue-hint');
      const tap = down && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 12 && scroller.scrollTop === down.scroll;
      down = null;
      if (!tap && !assistive) return;
      e.preventDefault();
      close();
    });
    window.addEventListener('keydown', onKey, true);
  });

  mountForScene(scene, overlay);
  // A fade at the bottom when there is more to scroll to
  const markOverflow = () => scroller.classList.toggle('more', scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight > 4);
  markOverflow();
  scroller.addEventListener('scroll', markOverflow);
  scene.events.once('shutdown', () => window.removeEventListener('keydown', onKey, true));
  overlay.querySelector('.card-body').focus({ preventScroll: true });
  // Remove without running onClose (used when a level ends with a card open)
  const discard = () => {
    if (closed) return;
    closed = true;
    window.removeEventListener('keydown', onKey, true);
    overlay.remove();
  };
  return { close, discard };
}
