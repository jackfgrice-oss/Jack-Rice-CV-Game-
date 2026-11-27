// Phaser learns that a finger lifted from a 'touchend' on window. If the
// element a touch started on is removed before the touch ends (a card
// closing, on-screen controls torn down with a level), that touchend goes to
// a detached element, never reaches window, and Phaser keeps the touch
// pointer "down". iPhones never reuse touch ids, so it stays stuck and every
// later tap on the canvas is ignored.
//
// Pointer events are hit-tested afresh and always reach window, so when the
// last finger lifts, free any touch pointer Phaser still holds. No pointerup
// is sent to the game: the touch it belonged to ended somewhere else.
export function guardTouchPointers(game) {
  const fingers = new Set();
  const lift = (e) => {
    if (e.pointerType !== 'touch') return;
    fingers.delete(e.pointerId);
    if (fingers.size) return;
    // after this tap's touchend has had its turn
    setTimeout(() => {
      if (fingers.size) return;
      for (const p of game.input?.pointers ?? []) {
        if (p.id === 0 || !(p.active || p.isDown)) continue; // pointer 0 is the mouse
        p.isDown = false;
        p.primaryDown = false;
        p.buttons = 0;
        p.active = false;
      }
    }, 0);
  };
  window.addEventListener('pointerdown', (e) => e.pointerType === 'touch' && fingers.add(e.pointerId), true);
  window.addEventListener('pointerup', lift, true);
  window.addEventListener('pointercancel', lift, true);
}

// Phaser also listens for 'touchstart' on the whole window and feeds touches
// that begin on page elements into the game, hit-testing them against what is
// underneath. On a phone, tapping a card then also pressed the sprint note,
// ops tray or map pin behind it (and could leave a note stuck mid-drag).
// Only touches on the canvas belong to the game: a touch's later events
// always target the element it started on, so the canvas still hears them.
// (The mouse is unaffected: Phaser takes mouse presses from the canvas only.)
export function canvasOnlyTouches(game) {
  const drop = () => {
    const handler = game.input?.touch?.onTouchStartWindow;
    if (!handler) return;
    window.removeEventListener('touchstart', handler);
    try {
      window.top.removeEventListener('touchstart', handler);
    } catch {
      // cross-origin parent (an embedded preview): Phaser used this window
    }
  };
  if (game.isBooted) drop();
  else game.events.once('ready', drop);
}
