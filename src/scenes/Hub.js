import Phaser from 'phaser';
import { STAGE, HUD_HEIGHT, UI, PALETTES, LEVEL_DESIGN, IS_TOUCH, REDUCED_MOTION, FONT_HEAD, FONT_BODY, HUB_LETTERBOX, toHex } from '../config.js';
import { getMeta, getLevel } from '../data/cv.js';
import { isUnlocked, isComplete, completedCount } from '../data/progress.js';
import { setSkipMode, setHint, setSkipLevel, setStageUiPlacement } from '../ui/SkipButton.js';
import { setLetterbox } from '../ui/stage.js';
import { HudBar, pixelText } from '../ui/HudBar.js';
import { play as sfx } from '../audio.js';

const PREV = new Set(['ArrowLeft', 'ArrowUp', 'KeyA', 'KeyW']);
const NEXT = new Set(['ArrowRight', 'ArrowDown', 'KeyD', 'KeyS']);
const PLAY = new Set(['Space', 'Enter', 'NumpadEnter']);
const H = PALETTES['Hub map'];

// Hub map: a placeholder map of the UK and northern Europe in the Hub palette,
// with one pin per level at the location CLAUDE.md gives it, in play order.
// The pixel-map art pass comes later.
// Label placement per pin. align: 0 = left of text at x, 1 = centred, 2 = right edge at x.
const LABELS = {
  background: { dx: 12, dy: -16, align: 0 },
  football: { dx: -14, dy: -26, align: 2 },
  military: { dx: -10, dy: -4, align: 2 },
  pa: { dx: 12, dy: -4, align: 0 },
};
// Jack stands just above the selected pin, clear of every label.
const JACK_DY = -13;

export default class Hub extends Phaser.Scene {
  constructor() {
    super('Hub');
  }

  init(data) {
    this.focusId = data?.focus ?? null;
  }

  preload() {
    this.load.setPath(`${import.meta.env.BASE_URL}assets/gen/`);
    this.load.image('hub_map', 'hub_map.png');
    this.load.json('hub-layout', 'hub.json');
    this.load.spritesheet('jack_casual', 'jack_casual.png', { frameWidth: 24, frameHeight: 32 });
  }

  create() {
    setSkipMode('skip');
    setSkipLevel(null);
    setStageUiPlacement('bottom');
    setLetterbox(HUB_LETTERBOX);
    this.cameras.main.setBackgroundColor(H.sea);
    if (!REDUCED_MOTION) this.cameras.main.fadeIn(220, 47, 102, 160);
    const layout = this.cache.json.get('hub-layout');
    this.add.image(0, 0, 'hub_map').setOrigin(0, 0).setDepth(-20);

    this.nodes = LEVEL_DESIGN.map((design, index) => ({
      design,
      index,
      level: getLevel(design.id),
      unlocked: isUnlocked(design.id),
      complete: isComplete(design.id),
      pin: { ...layout.pins[design.id], label: LABELS[design.id] },
    }));
    this.markers = layout.markers;
    const playable = this.nodes.filter((n) => n.unlocked);
    const focus =
      this.nodes.find((n) => n.design.id === this.focusId && n.unlocked) ||
      playable.find((n) => !n.complete) ||
      playable[0]; // everything done: start a replay from the top
    this.selected = focus.index;

    this.drawMap();
    this.drawPins();
    this.buildJack();

    const meta = getMeta();
    this.hud = new HudBar(this, { left: meta.name, right: `${completedCount()}/${this.nodes.length} DONE` });
    this.add
      .text(STAGE.width / 2, HUD_HEIGHT + 6, meta.tagline.join('  ·  '), { fontFamily: FONT_BODY, fontSize: '11px', color: UI.paper, resolution: 1 })
      .setOrigin(0.5, 0)
      .setShadow(1, 1, UI.navy_dk, 0, false, true);

    this.footerDefault = IS_TOUCH ? 'TAP A PIN' : '← → CHOOSE · SPACE = PLAY';
    setHint(this.footerDefault, { touch: true });
    this.messageTimer = null;
    this.leaving = false;

    this.input.keyboard.on('keydown', this.onKey, this);
    this.events.once('shutdown', () => {
      this.input.keyboard?.off('keydown', this.onKey, this);
      this.messageTimer?.remove();
    });
  }

  drawMap() {
    const g = this.add.graphics().setDepth(-10);
    // the three smaller markers from CLAUDE.md
    g.fillStyle(toHex(UI.ink), 1);
    Object.values(this.markers).forEach(([x, y]) => g.fillRect(x - 2, y - 2, 5, 5));
    g.fillStyle(toHex(H.sand), 1);
    Object.values(this.markers).forEach(([x, y]) => g.fillRect(x - 1, y - 1, 3, 3));
    // dashed path between pins in order: solid white once open, faint while locked
    for (let i = 0; i < this.nodes.length - 1; i++) {
      const a = this.nodes[i].pin;
      const b = this.nodes[i + 1].pin;
      const open = this.nodes[i + 1].unlocked;
      g.fillStyle(toHex(open ? H.path : H.sea_dk), 1);
      const len = Phaser.Math.Distance.Between(a.x, a.y, b.x, b.y);
      const steps = Math.floor(len / 6);
      for (let st = 1; st < steps; st++) {
        if (st % 2) continue;
        const t = st / steps;
        g.fillRect(Math.round(a.x + (b.x - a.x) * t), Math.round(a.y + (b.y - a.y) * t), 2, 2);
      }
    }
    this.mapGraphics = g;
  }

  // Jack stands at the selected pin and walks the path when the selection changes.
  buildJack() {
    const a = this.anims;
    if (!a.exists('casual-walk')) {
      a.create({ key: 'casual-walk', frames: a.generateFrameNumbers('jack_casual', { start: 1, end: 4 }), frameRate: 8, repeat: -1 });
      a.create({ key: 'casual-idle', frames: [{ key: 'jack_casual', frame: 0 }], frameRate: 1 });
      a.create({ key: 'casual-jump', frames: [{ key: 'jack_casual', frame: 5 }], frameRate: 1 });
    }
    const p = this.nodes[this.selected].pin;
    this.jackSprite = this.add.sprite(p.x, p.y + JACK_DY, 'jack_casual', 0).setOrigin(0.5, 1).setDepth(50);
    this.jackSprite.play('casual-idle');
  }

  walkJackTo(i) {
    const p = this.nodes[i].pin;
    const tx = p.x;
    const ty = p.y + JACK_DY;
    this.walkTween?.stop();
    if (REDUCED_MOTION) {
      this.jackSprite.setPosition(tx, ty);
      return;
    }
    const dist = Phaser.Math.Distance.Between(this.jackSprite.x, this.jackSprite.y, tx, ty);
    this.jackSprite.setFlipX(tx < this.jackSprite.x);
    this.jackSprite.play('casual-walk', true);
    this.walkTween = this.tweens.add({
      targets: this.jackSprite,
      x: tx,
      y: ty,
      duration: Math.min(900, dist * 6),
      ease: 'Linear',
      onComplete: () => this.jackSprite.play('casual-idle', true),
    });
  }

  drawPins() {
    this.pinObjects = this.nodes.map((node, i) => {
      const { x, y } = node.pin;
      const g = this.add.graphics();
      const colour = node.complete ? UI.gold : node.unlocked ? H.pin : UI.mid;
      g.fillStyle(toHex(UI.ink), 1);
      g.fillRect(x - 4, y - 12, 9, 9);
      g.fillRect(x - 1, y - 3, 3, 4);
      g.fillStyle(toHex(colour), 1);
      g.fillRect(x - 3, y - 11, 7, 7);
      g.fillStyle(toHex(UI.paper), 1);
      g.fillRect(x - 1, y - 9, 2, 2);
      const lab = node.pin.label;
      const t1 = pixelText(this, x + lab.dx, y + lab.dy, `${i + 1} ${node.level.title}`, { color: node.unlocked ? UI.paper : '#d8dde4', size: 8 });
      const t2 = pixelText(this, x + lab.dx, y + lab.dy + 10, node.complete ? 'DONE' : node.unlocked ? 'PLAY' : 'LOCKED', { color: node.unlocked ? UI.gold_lt : '#c9ccd4', size: 8 });
      const ox = [0, 0.5, 1][lab.align ?? 0];
      t1.setOrigin(ox, 0);
      t2.setOrigin(ox, 0);
      // keep both lines inside the stage
      for (const t of [t1, t2]) {
        const left = t.x - t.width * ox;
        if (left < 4) t.x += 4 - left;
        if (left + t.width > STAGE.width - 4) t.x -= left + t.width - (STAGE.width - 4);
      }
      [t1, t2].forEach((t) => t.setShadow(1, 1, UI.ink, 0, false, true));
      // Two tight tap zones: the marker itself, and its own label. Pins sit
      // close together on the map, so one wide zone would cover a neighbour.
      const lx = Math.min(t1.getTopLeft().x, t2.getTopLeft().x);
      const ly = t1.getTopLeft().y;
      const lw = Math.max(t1.width, t2.width);
      const lh = t2.getBottomRight().y - ly;
      const zones = [
        this.add.zone(x, y - 6, 24, 28),
        this.add.zone(lx + lw / 2, ly + lh / 2, lw + 6, lh + 4),
      ];
      for (const zone of zones) {
        zone.setInteractive({ useHandCursor: node.unlocked });
        zone.on('pointerover', () => this.select(i));
        zone.on('pointerup', () => this.activate(i));
      }
      return { g, t1, t2, zones };
    });
    this.ring = this.add.graphics();
    this.drawRing();
    if (!REDUCED_MOTION) {
      this.tweens.add({ targets: this.ring, alpha: { from: 1, to: 0.3 }, duration: 600, yoyo: true, repeat: -1, ease: 'Stepped', easeParams: [3] });
    }
  }

  drawRing() {
    const p = this.nodes[this.selected].pin;
    this.ring.clear();
    this.ring.lineStyle(1, toHex(UI.gold_lt), 1);
    this.ring.strokeRect(p.x - 8, p.y - 16, 17, 20);
  }

  select(i) {
    if (!this.nodes[i].unlocked || i === this.selected) return;
    this.selected = i;
    this.drawRing();
    this.walkJackTo(i);
    sfx('select');
  }

  step(dir) {
    for (let i = this.selected + dir; i >= 0 && i < this.nodes.length; i += dir) {
      if (this.nodes[i].unlocked) {
        this.select(i);
        return;
      }
    }
  }

  activate(i) {
    if (this.leaving) return; // a second tap or key during the fade-out
    const node = this.nodes[i];
    if (!node.unlocked) {
      const prev = this.nodes[i - 1];
      this.flash(`FINISH ${prev.level.title} FIRST`);
      return;
    }
    this.leaving = true;
    sfx('start');
    if (REDUCED_MOTION) {
      this.scene.start(node.design.scene);
      return;
    }
    this.jackSprite.play('casual-jump', true);
    // fade(..., force): a plain fadeOut is ignored while the map's fade-in runs,
    // which left a quick first tap waiting forever
    this.cameras.main.fade(200, 22, 20, 28, true);
    this.cameras.main.once(Phaser.Cameras.Scene2D.Events.FADE_OUT_COMPLETE, () => this.scene.start(node.design.scene));
  }

  flash(message) {
    this.messageTimer?.remove();
    setHint(message, { touch: true });
    this.messageTimer = this.time.delayedCall(2500, () => setHint(this.footerDefault, { touch: true }));
  }

  onKey(event) {
    const active = document.activeElement;
    if (active && active !== document.body && active.closest('button, a, input, textarea, select, [tabindex]')) return;
    if (PREV.has(event.code)) this.step(-1);
    else if (NEXT.has(event.code)) this.step(1);
    else if (PLAY.has(event.code)) this.activate(this.selected);
  }
}
