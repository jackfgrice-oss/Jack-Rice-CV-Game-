import Phaser from 'phaser';
import { validation, getMissionOps } from '../data/cv.js';
import { loadProgress, resetProgress } from '../data/progress.js';
import { setSkipMode } from '../ui/SkipButton.js';
import { el, uiRoot } from '../ui/dom.js';
import { UI, ROLE_PAGE } from '../config.js';

export default class Boot extends Phaser.Scene {
  constructor() {
    super('Boot');
  }

  create() {
    setSkipMode('hidden');
    this.cameras.main.setBackgroundColor(UI.ink);

    const { errors, warnings } = validation;
    warnings.forEach((w) => console.warn(`cv.json: ${w}`));

    if (errors.length) {
      errors.forEach((e) => console.error(`cv.json: ${e}`));
      document.getElementById('splash')?.remove();
      this.showErrors(errors);
      return;
    }

    // ?reset clears saved progress (handy for testing), then tidies the URL.
    const url = new URL(window.location.href);
    if (url.searchParams.has('reset')) {
      resetProgress();
      url.searchParams.delete('reset');
      try {
        window.history.replaceState(null, '', url.toString());
      } catch {
        // ignore
      }
    } else {
      loadProgress();
    }

    // Make sure the pixel fonts are ready before any canvas text is drawn.
    const fonts = ['8px "Press Start 2P"', '16px "Pixelify Sans"', 'bold 16px "Pixelify Sans"'];
    Promise.all(fonts.map((f) => document.fonts.load(f)))
      .catch(() => {})
      .then(() => {
        document.getElementById('splash')?.remove();
        // #mission-operations opens the role page; ?map starts on the map
        // (testing, or a direct link past the title screen)
        if (url.hash === `#${ROLE_PAGE.hash}` && getMissionOps()) this.scene.start('MissionOps');
        else this.scene.start(url.searchParams.has('map') ? 'Hub' : 'Title');
      });
  }

  showErrors(errors) {
    uiRoot().append(
      el(
        'div',
        { class: 'page', role: 'alert' },
        el(
          'div',
          { class: 'page-inner' },
          el('h1', {}, 'cv.json has errors'),
          el('p', {}, 'Fix these in content/cv.json and reload:'),
          el('ul', { class: 'error-list' }, errors.map((e) => el('li', {}, e))),
        ),
      ),
    );
  }
}
