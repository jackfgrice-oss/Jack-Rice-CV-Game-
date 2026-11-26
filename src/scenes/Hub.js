import Phaser from 'phaser';
import { STAGE, HUD_HEIGHT, UI, PALETTES, LEVEL_DESIGN, IS_TOUCH, REDUCED_MOTION, FONT_HEAD, FONT_BODY, HUB_LETTERBOX, toHex } from '../config.js';
import { getMeta, getLevel } from '../data/cv.js';
import { isUnlocked, isComplete, completedCount } from '../data/progress.js';
import { setSkipMode, setHint, setSkipLevel } from '../ui/SkipButton.js';
import { setLetterbox } from '../ui/stage.js';
import { HudBar, pixelText } from '../ui/HudBar.js';

const PREV = new Set(['ArrowLeft', 'ArrowUp', 'KeyA', 'KeyW']);
const NEXT = new Set(['ArrowRight', 'ArrowDown', 'KeyD', 'KeyS']);
const PLAY = new Set(['Space', 'Enter', 'NumpadEnter']);
const H = PALETTES['Hub map'];

// Hub map: a placeholder map of the UK and northern Europe in the Hub palette,
// with one pin per level at the location CLAUDE.md gives it, in play order.
// The pixel-map art pass comes later.
const PINS = {
  background: { x: 150, y: 118, label: { dx: 10, dy: -4 } },
  football: { x: 404, y: 72, label: { dx: -2, dy: 10, align: 1 } },
  military: { x: 118, y: 162, label: { dx: -8, dy: 10, align: 1 } },
  pa: { x: 168, y: 188, label: { dx: 10, dy: -2 } },
};

export default class Hub extends Phaser.Scene {
  constructor() {
    super('Hub');
  }

  init(data) {
    this.focusId = data?.focus ?? null;
  }

  create() {
    setSkipMode('skip');
    setSkipLevel(null);
    setLetterbox(HUB_LETTERBOX);
    this.cameras.main.setBackgroundColor(H.sea);

    this.nodes = LEVEL_DESIGN.map((design, index) => ({
      design,
      index,
      level: getLevel(design.id),
      unlocked: isUnlocked(design.id),
      complete: isComplete(design.id),
      pin: PINS[design.id],
    }));
    const playable = this.nodes.filter((n) => n.unlocked);
    const focus =
      this.nodes.find((n) => n.design.id === this.focusId && n.unlocked) ||
      playable.find((n) => !n.complete) ||
      playable[0]; // everything done: start a replay from the top
    this.selected = focus.index;

    this.drawMap();
    this.drawPins();

    const meta = getMeta();
    this.hud = new HudBar(this, { left: meta.name, right: `${completedCount()}/${this.nodes.length} DONE` });
    this.add
      .text(STAGE.width / 2, HUD_HEIGHT + 6, meta.tagline.join('  ·  '), { fontFamily: FONT_BODY, fontSize: '11px', color: UI.paper, resolution: 1 })
      .setOrigin(0.5, 0)
      .setShadow(1, 1, UI.navy_dk, 0, false, true);

    this.footerDefault = IS_TOUCH ? 'TAP A PIN' : '← → CHOOSE · SPACE = PLAY';
    setHint(this.footerDefault);
    this.messageTimer = null;

    this.input.keyboard.on('keydown', this.onKey, this);
    this.events.once('shutdown', () => {
      this.input.keyboard?.off('keydown', this.onKey, this);
      this.messageTimer?.remove();
    });
  }

  drawMap() {
    const g = this.add.graphics();
    const blob = (pts, fill, edge) => {
      g.fillStyle(toHex(edge), 1);
      g.fillPoints(pts.map((p) => new Phaser.Math.Vector2(p[0], p[1] + 3)), true);
      g.fillStyle(toHex(fill), 1);
      g.fillPoints(pts.map((p) => new Phaser.Math.Vector2(p[0], p[1])), true);
    };
    // Great Britain and Ireland (very rough), Scandinavia, the Continent
    blob([[135, 60], [170, 50], [190, 80], [182, 120], [196, 150], [186, 200], [150, 212], [120, 196], [100, 170], [118, 140], [108, 104], [124, 72]], H.land, H.land_dk);
    blob([[62, 128], [92, 122], [98, 150], [86, 176], [60, 172], [52, 148]], H.land, H.land_dk);
    blob([[300, 20], [350, 16], [420, 30], [470, 24], [480, 60], [460, 110], [410, 140], [360, 120], [330, 140], [300, 110], [290, 60]], H.land, H.land_dk);
    blob([[230, 200], [300, 176], [380, 170], [480, 160], [480, 270], [230, 270], [210, 236]], H.land, H.land_dk);
    g.fillStyle(toHex(H.hills), 1);
    [[140, 100], [160, 90], [330, 60], [420, 60], [440, 90]].forEach(([x, y]) => g.fillTriangle(x, y + 8, x + 8, y - 4, x + 16, y + 8));
    // sea texture
    g.fillStyle(toHex(H.sea_dk), 1);
    for (let i = 0; i < 40; i++) {
      const x = (i * 97) % STAGE.width;
      const y = HUD_HEIGHT + 20 + ((i * 53) % (STAGE.height - 40));
      g.fillRect(x, y, 6, 1);
    }
    // the three smaller markers from CLAUDE.md
    g.fillStyle(toHex(H.sand), 1);
    [[300, 214], [430, 66], [296, 262]].forEach(([x, y]) => g.fillRect(x, y, 3, 3));

    // dashed path between pins in order: solid white once open, faint while locked
    for (let i = 0; i < this.nodes.length - 1; i++) {
      const a = this.nodes[i].pin;
      const b = this.nodes[i + 1].pin;
      const open = this.nodes[i + 1].unlocked;
      g.fillStyle(toHex(open ? H.path : H.sea_dk), 1);
      const len = Phaser.Math.Distance.Between(a.x, a.y, b.x, b.y);
      const steps = Math.floor(len / 6);
      for (let s = 1; s < steps; s++) {
        if (s % 2) continue;
        const t = s / steps;
        g.fillRect(Math.round(a.x + (b.x - a.x) * t), Math.round(a.y + (b.y - a.y) * t), 2, 2);
      }
    }
    this.mapGraphics = g;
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
      const t1 = pixelText(this, x + lab.dx, y + lab.dy, `${i + 1} ${node.level.title}`, { color: node.unlocked ? UI.paper : UI.mid, size: 8 });
      const t2 = pixelText(this, x + lab.dx, y + lab.dy + 10, node.complete ? 'DONE' : node.unlocked ? 'PLAY' : 'LOCKED', { color: node.complete ? UI.gold_lt : node.unlocked ? UI.gold_lt : UI.mid, size: 8 });
      if (lab.align === 1) {
        t1.setOrigin(0.5, 0);
        t2.setOrigin(0.5, 0);
      }
      [t1, t2].forEach((t) => t.setShadow(1, 1, UI.ink, 0, false, true));
      const zone = this.add.zone(x, y - 2, Math.max(44, t1.width + 20), 40).setInteractive({ useHandCursor: node.unlocked });
      zone.on('pointerover', () => this.select(i));
      zone.on('pointerup', () => this.activate(i));
      return { g, t1, t2, zone };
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
    const node = this.nodes[i];
    if (!node.unlocked) {
      const prev = this.nodes[i - 1];
      this.flash(`FINISH ${prev.level.title} FIRST`);
      return;
    }
    this.scene.start(node.design.scene);
  }

  flash(message) {
    this.messageTimer?.remove();
    setHint(message);
    this.messageTimer = this.time.delayedCall(2500, () => setHint(this.footerDefault));
  }

  onKey(event) {
    const active = document.activeElement;
    if (active && active !== document.body && active.closest('button, a, input, textarea, select, [tabindex]')) return;
    if (PREV.has(event.code)) this.step(-1);
    else if (NEXT.has(event.code)) this.step(1);
    else if (PLAY.has(event.code)) this.activate(this.selected);
  }
}
