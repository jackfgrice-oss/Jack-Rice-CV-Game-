import Phaser from 'phaser';
import { STAGE, UI, PALETTES, IS_TOUCH, REDUCED_MOTION, FONT_HEAD, TITLE_SCREEN, toHex } from '../config.js';
import { getMeta } from '../data/cv.js';
import { setSkipMode, setHint, setSkipLevel, setStageUiPlacement } from '../ui/SkipButton.js';
import { setLetterbox } from '../ui/stage.js';
import { el, mountForScene } from '../ui/dom.js';
import { play as sfx } from '../audio.js';

// Title screen: a side-scrolling day scene. Jack walks right through the four
// stages of the journey in level order (campus, football ground, Welsh hills,
// London), changing outfit as each stage's numbered sign reaches him. Art:
// scripts/sprites/title_screen.py (looping strips scrolled at different speeds).
//
// The title and "▶ Why <name>?" are drawn on the canvas like a classic menu.
// An invisible HTML button sits over the prompt, so it can be tapped, clicked,
// tabbed to and read by screen readers; Space or Enter also start. Wording:
// TITLE_SCREEN in config.js (Jack's) and the name from cv.json.

const BG = PALETTES.Background;
const JACK_X = STAGE.width / 2;
const SPEED = REDUCED_MOTION ? 28 : 56; // ground pixels per second
const CLOUD_DRIFT = 5; // the clouds' own drift, pixels per second
const OUTFITS = { background: 'casual', football: 'football', military: 'military', pa: 'suit' };
const TITLE_Y = 40;
const SUB_Y = 66;
const PROMPT_Y = 96;

export default class Title extends Phaser.Scene {
  constructor() {
    super('Title');
  }

  preload() {
    this.load.setPath(`${import.meta.env.BASE_URL}assets/gen/`);
    for (const name of ['title_ground', 'title_far', 'title_ridge', 'title_clouds']) this.load.image(name, `${name}.png`);
    this.load.json('title-layout', 'title.json');
    for (const o of Object.values(OUTFITS)) this.load.spritesheet(`jack_${o}`, `jack_${o}.png`, { frameWidth: 24, frameHeight: 32 });
  }

  create() {
    setSkipMode('skip');
    setSkipLevel(null);
    setStageUiPlacement('bottom');
    setLetterbox(UI.shadow);
    setHint(IS_TOUCH ? null : 'SPACE = START');
    this.leaving = false;
    this.cameras.main.setBackgroundColor(BG.sky);
    if (!REDUCED_MOTION) this.cameras.main.fadeIn(260, 127, 208, 240);

    this.layout = this.cache.json.get('title-layout');
    this.drawSky();
    this.clouds = this.add.tileSprite(0, 4, STAGE.width, 80, 'title_clouds').setOrigin(0, 0);
    this.ridge = this.add.tileSprite(0, 166, STAGE.width, 40, 'title_ridge').setOrigin(0, 0);
    this.far = this.add.tileSprite(0, 106, STAGE.width, 100, 'title_far').setOrigin(0, 0);
    this.ground = this.add.tileSprite(0, 140, STAGE.width, 130, 'title_ground').setOrigin(0, 0);
    this.buildJack();
    this.drawTitle();
    this.buildPrompt();

    this.dist = 0; // ground pixels walked, within one loop
    this.walked = 0; // ground pixels walked in total (the clouds don't loop with the ground)
    this.time0 = 0;
    this.scroll(0);

    this.onKey = (event) => {
      if (event.repeat) return;
      const active = document.activeElement;
      // the prompt button handles its own Enter/Space; leave other buttons alone
      if (active && active !== document.body && active.closest('button, a, input, textarea, select')) return;
      if (event.code === 'Space' || event.code === 'Enter' || event.code === 'NumpadEnter') {
        event.preventDefault();
        this.start();
      }
    };
    window.addEventListener('keydown', this.onKey);
    this.events.once('shutdown', () => window.removeEventListener('keydown', this.onKey));
  }

  // Two sky bands with a dithered seam (the only gradient the art allows)
  drawSky() {
    const g = this.add.graphics();
    g.fillStyle(toHex(BG.sky_lt), 1).fillRect(0, 150, STAGE.width, 60);
    for (let y = 140; y < 150; y++) {
      const step = y < 145 ? 4 : 2;
      for (let x = (y + (y < 145 ? (y % 4 < 2 ? 0 : 2) : 0)) % step; x < STAGE.width; x += step) g.fillRect(x, y, 1, 1);
    }
  }

  // Chunky menu lettering: light fill over a darker lower half, 2px ink
  // outline (a stroke on whole-pixel glyph edges stays crisp) and a drop shadow.
  bigText(x, y, text, { size = 16, top = UI.gold_lt, bottom = UI.gold, shadow = UI.navy } = {}) {
    const style = { fontFamily: FONT_HEAD, fontSize: `${size}px`, color: top, stroke: UI.ink, strokeThickness: size / 4, resolution: 1 };
    const back = this.add.text(x + size / 8, y + size / 8, text, { ...style, color: shadow, stroke: shadow }).setOrigin(0.5, 0);
    const main = this.add.text(x, y, text, style).setOrigin(0.5, 0);
    const low = this.add.text(x, y, text, { ...style, color: bottom }).setOrigin(0.5, 0);
    // the lower half of each glyph in the darker tone
    const half = Math.round(main.height / 2) + 1;
    low.setCrop(0, half, low.width, low.height - half);
    return { back, main, low, items: [back, main, low] };
  }

  drawTitle() {
    this.bigText(STAGE.width / 2, TITLE_Y, TITLE_SCREEN.title.toUpperCase(), { size: 16 });
    this.add
      .text(STAGE.width / 2, SUB_Y, TITLE_SCREEN.subtitle.toUpperCase(), {
        fontFamily: FONT_HEAD,
        fontSize: '8px',
        color: UI.paper,
        stroke: UI.ink,
        strokeThickness: 2,
        resolution: 1,
      })
      .setOrigin(0.5, 0);
  }

  buildPrompt() {
    const label = TITLE_SCREEN.prompt.replace('{name}', getMeta().name);
    const t = this.bigText(STAGE.width / 2 + 8, PROMPT_Y, label.toUpperCase(), { size: 16, top: UI.paper, bottom: UI.gold_lt });
    // the menu cursor: a pixel arrow (7x13, ink outline, two-tone) left of the prompt
    const left = Math.round(t.main.x - t.main.width / 2) - 20;
    const top = PROMPT_Y + 2;
    const rows = [1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1];
    const arrow = this.add.graphics();
    arrow.fillStyle(toHex(UI.ink), 1);
    rows.forEach((w, i) => arrow.fillRect(left - 2, top + i, w + 4, 1));
    arrow.fillRect(left - 2, top - 2, 3, 2).fillRect(left - 2, top + rows.length, 3, 2);
    rows.forEach((w, i) => {
      arrow.fillStyle(toHex(i < 6 ? UI.paper : UI.gold_lt), 1).fillRect(left, top + i, w, 1);
    });
    if (!REDUCED_MOTION) {
      // pulse by stepping between two colour sets (no transparency), and nudge the cursor
      let bright = true;
      this.time.addEvent({
        delay: 480,
        loop: true,
        callback: () => {
          bright = !bright;
          t.main.setColor(bright ? UI.paper : UI.gold_lt);
          t.low.setColor(bright ? UI.gold_lt : UI.gold);
          arrow.x = bright ? 0 : 2;
        },
      });
    }

    // an invisible real button over the prompt (stage coordinates in CSS vars)
    const x0 = left - 6;
    const x1 = Math.round(t.main.x + t.main.width / 2) + 6;
    this.button = el('button', { type: 'button', class: 'title-cta' }, el('span', { class: 'sr-only' }, label));
    this.button.style.setProperty('--x', String(x0));
    this.button.style.setProperty('--y', String(PROMPT_Y - 6));
    this.button.style.setProperty('--w', String(x1 - x0));
    this.button.style.setProperty('--h', String(t.main.height + 12));
    this.button.addEventListener('click', () => this.start());
    const heading = el('h1', { class: 'sr-only' }, `${TITLE_SCREEN.title}: ${TITLE_SCREEN.subtitle}`);
    mountForScene(this, heading);
    mountForScene(this, this.button);
  }

  buildJack() {
    for (const o of Object.values(OUTFITS)) {
      const key = `title-walk-${o}`;
      if (!this.anims.exists(key)) {
        this.anims.create({ key, frames: this.anims.generateFrameNumbers(`jack_${o}`, { start: 1, end: 4 }), frameRate: REDUCED_MOTION ? 5 : 9, repeat: -1 });
      }
    }
    // feet on the walking surface (screen row 140 + groundTop)
    this.jack = this.add.sprite(JACK_X, 140 + this.layout.groundTop + 1, 'jack_casual', 0).setOrigin(0.5, 1);
    this.stage = null;
  }

  // Which stage of the ground is under Jack's feet
  stageUnderJack() {
    const { stageWidth, groundWidth, stages } = this.layout;
    const u = (Math.floor(this.dist) + JACK_X) % groundWidth;
    return stages[Math.floor(u / stageWidth)] ?? stages[0];
  }

  scroll(seconds) {
    const d = Math.floor(this.dist);
    this.ground.tilePositionX = d;
    this.far.tilePositionX = Math.floor(d * this.layout.farFactor);
    this.ridge.tilePositionX = Math.floor(d * this.layout.ridgeFactor);
    this.clouds.tilePositionX = Math.floor(this.walked * 0.1 + seconds * CLOUD_DRIFT) % this.clouds.width;
    const stage = this.stageUnderJack();
    if (stage !== this.stage) {
      this.stage = stage;
      this.jack.play(`title-walk-${OUTFITS[stage]}`, true);
    }
  }

  start() {
    if (this.leaving) return;
    this.leaving = true;
    this.button.hidden = true;
    sfx('start');
    if (REDUCED_MOTION) {
      this.scene.start('Hub');
      return;
    }
    // fade(..., force): starts even if the opening fade-in is still running
    this.cameras.main.fade(220, 22, 20, 28, true);
    this.cameras.main.once(Phaser.Cameras.Scene2D.Events.FADE_OUT_COMPLETE, () => this.scene.start('Hub'));
  }

  update(_time, delta) {
    const dt = Math.min(delta, 100) / 1000;
    this.time0 += dt;
    this.walked += SPEED * dt;
    this.dist = this.walked % this.layout.groundWidth;
    this.scroll(this.time0);
  }
}
