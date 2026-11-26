import Phaser from 'phaser';
import { PALETTE, FONT_FAMILY, LEVEL_DESIGN, IS_TOUCH, REDUCED_MOTION, toHex } from '../config.js';
import { getMeta, getLevel } from '../data/cv.js';
import { isUnlocked, isComplete, completedCount } from '../data/progress.js';
import { setSkipMode } from '../ui/SkipButton.js';

const PREV = new Set(['ArrowLeft', 'ArrowUp', 'KeyA', 'KeyW']);
const NEXT = new Set(['ArrowRight', 'ArrowDown', 'KeyD', 'KeyS']);
const PLAY = new Set(['Space', 'Enter', 'NumpadEnter']);

// Hub map: four level nodes in play order. Portrait screens stack them
// vertically with labels to the side; landscape lays them out in a row.
export default class Hub extends Phaser.Scene {
  constructor() {
    super('Hub');
  }

  init(data) {
    this.focusId = data?.focus ?? null;
  }

  create() {
    setSkipMode('skip');
    this.cameras.main.setBackgroundColor(PALETTE.bg);

    this.nodes = LEVEL_DESIGN.map((design, index) => ({
      design,
      index,
      level: getLevel(design.id),
      unlocked: isUnlocked(design.id),
      complete: isComplete(design.id),
    }));

    const playable = this.nodes.filter((n) => n.unlocked);
    const focus =
      this.nodes.find((n) => n.design.id === this.focusId && n.unlocked) ||
      playable.find((n) => !n.complete) ||
      playable[0]; // everything done: start a replay from the top
    this.selected = focus.index;

    this.layer = this.add.container(0, 0);
    this.messageTimer = null;
    this.layout();

    this.scale.on('resize', this.onResize, this);
    this.input.keyboard.on('keydown', this.onKey, this);
    this.events.once('shutdown', () => {
      this.scale.off('resize', this.onResize, this);
      this.input.keyboard?.off('keydown', this.onKey, this);
      this.messageTimer?.remove();
    });
  }

  onResize(gameSize) {
    this.cameras.resize(gameSize.width, gameSize.height);
    this.layout();
  }

  text(x, y, value, style = {}) {
    const t = this.add.text(x, y, value, {
      fontFamily: FONT_FAMILY,
      fontSize: '16px',
      color: PALETTE.text,
      resolution: Math.min(window.devicePixelRatio || 1, 3),
      ...style,
    });
    this.layer.add(t);
    return t;
  }

  instructions(portrait) {
    if (IS_TOUCH) return 'Tap a level to play';
    return `${portrait ? '↑ ↓' : '← →'} or WASD to choose · Space to play`;
  }

  layout() {
    this.tweens.killAll();
    this.layer.removeAll(true);
    this.messageTimer?.remove();

    const W = this.scale.width;
    const H = this.scale.height;
    const portrait = H >= W;
    const narrow = W < 600;
    const n = this.nodes.length;

    // Header. On narrow screens it starts below the Skip to CV button.
    const meta = getMeta();
    let y = narrow ? 72 : 36;
    const name = this.text(W / 2, y, meta.name, { fontSize: narrow ? '26px' : '34px', fontStyle: 'bold' }).setOrigin(0.5, 0);
    y += name.height + 4;
    const tagline = this.text(W / 2, y, meta.tagline.join(' · '), {
      color: PALETTE.subtle,
      align: 'center',
      wordWrap: { width: Math.min(W - 32, 760), useAdvancedWrap: true },
    }).setOrigin(0.5, 0);
    y += tagline.height + 6;
    const progress = this.text(W / 2, y, `${completedCount()} of ${n} levels complete`, { color: PALETTE.subtle }).setOrigin(0.5, 0);
    y += progress.height;

    // Footer
    this.footerDefault = this.instructions(portrait);
    this.footer = this.text(W / 2, H - 20, this.footerDefault, {
      color: PALETTE.subtle,
      align: 'center',
      wordWrap: { width: W - 32, useAdvancedWrap: true },
    }).setOrigin(0.5, 1);

    const areaTop = y + 20;
    const areaBottom = H - 20 - 48;
    const areaH = Math.max(areaBottom - areaTop, 160);

    // Node positions
    let r;
    let positions;
    let label;
    if (portrait) {
      const step = areaH / n;
      r = Math.round(Math.max(22, Math.min(32, step * 0.3)));
      const x = Math.round(Math.max(r + 24, Math.min(W * 0.2, 140)));
      positions = this.nodes.map((_, i) => ({ x, y: Math.round(areaTop + step * (i + 0.5)) }));
      label = { mode: 'side', x: x + r + 18, width: W - (x + r + 18) - 16 };
    } else {
      const step = Math.min((W - 48) / n, 300);
      r = Math.round(Math.max(26, Math.min(40, areaH * 0.12)));
      const blockH = 2 * r + 14 + 76;
      const ny = Math.round(areaTop + Math.max(0, (areaH - blockH) / 2) + r);
      const startX = W / 2 - (step * (n - 1)) / 2;
      positions = this.nodes.map((_, i) => ({ x: Math.round(startX + step * i), y: ny }));
      label = { mode: 'below', width: step - 16, step };
    }
    this.positions = positions;
    this.r = r;

    // Path between nodes: solid once the next level is open, dashed while locked.
    const g = this.add.graphics();
    this.layer.add(g);
    for (let i = 0; i < n - 1; i++) {
      const a = positions[i];
      const b = positions[i + 1];
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const len = Math.hypot(dx, dy);
      const ux = dx / len;
      const uy = dy / len;
      const s = r + 8;
      const e = len - r - 8;
      if (this.nodes[i + 1].unlocked) {
        g.lineStyle(4, toHex(PALETTE.pathOpen), 1);
        g.lineBetween(a.x + ux * s, a.y + uy * s, a.x + ux * e, a.y + uy * e);
      } else {
        g.lineStyle(3, toHex(PALETTE.locked), 1);
        for (let d = s; d < e; d += 14) {
          const d2 = Math.min(d + 7, e);
          g.lineBetween(a.x + ux * d, a.y + uy * d, a.x + ux * d2, a.y + uy * d2);
        }
      }
    }

    // Nodes and labels
    this.nodes.forEach((node, i) => {
      const { x, y: cy } = positions[i];
      const fill = node.complete ? PALETTE.accent : node.unlocked ? PALETTE.levels[node.design.id] : PALETTE.panel;
      const circle = this.add.circle(x, cy, r, toHex(fill));
      circle.setStrokeStyle(3, toHex(node.unlocked ? PALETTE.text : PALETTE.locked));
      this.layer.add(circle);

      this.text(x, cy, node.complete ? '✓' : String(i + 1), {
        fontSize: `${Math.round(r * 0.9)}px`,
        fontStyle: 'bold',
        color: node.complete ? PALETTE.accentText : node.unlocked ? PALETTE.text : PALETTE.muted,
      }).setOrigin(0.5);

      const status = node.complete ? '✓ Complete' : node.unlocked ? '▶ Play' : 'Locked';
      const statusColor = node.complete ? PALETTE.text : node.unlocked ? PALETTE.accent : PALETTE.muted;
      const wrap = { width: label.width, useAdvancedWrap: true };
      const align = label.mode === 'side' ? 'left' : 'center';
      const t1 = this.text(0, 0, node.level.title, { fontSize: '20px', fontStyle: 'bold', wordWrap: wrap, align, color: node.unlocked ? PALETTE.text : PALETTE.subtle });
      const t2 = this.text(0, 0, node.design.name, { color: PALETTE.subtle, wordWrap: wrap, align });
      const t3 = this.text(0, 0, status, { color: statusColor, fontStyle: node.unlocked ? 'bold' : 'normal', wordWrap: wrap, align });
      const blockH = t1.height + t2.height + t3.height + 4;

      let zone;
      if (label.mode === 'side') {
        let ty = Math.round(cy - blockH / 2);
        for (const t of [t1, t2, t3]) {
          t.setOrigin(0, 0).setPosition(label.x, ty);
          ty += t.height + 2;
        }
        const zh = Math.max(2 * r, blockH) + 16;
        const zLeft = x - r - 10;
        zone = this.add.zone(zLeft + (W - 8 - zLeft) / 2, cy, W - 8 - zLeft, zh);
      } else {
        let ty = cy + r + 14;
        for (const t of [t1, t2, t3]) {
          t.setOrigin(0.5, 0).setPosition(x, ty);
          ty += t.height + 2;
        }
        const zTop = cy - r - 10;
        const zBottom = ty + 8;
        zone = this.add.zone(x, (zTop + zBottom) / 2, label.step - 8, zBottom - zTop);
      }
      zone.setInteractive({ useHandCursor: node.unlocked });
      zone.on('pointerover', () => this.select(i));
      zone.on('pointerup', () => this.activate(i));
      this.layer.add(zone);
    });

    // Selection ring (a shape cue as well as a colour cue)
    this.ring = this.add.graphics();
    this.layer.add(this.ring);
    this.drawRing();
    if (!REDUCED_MOTION) {
      this.tweens.add({ targets: this.ring, alpha: { from: 1, to: 0.45 }, duration: 700, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
    }
  }

  drawRing() {
    const p = this.positions[this.selected];
    this.ring.clear();
    this.ring.lineStyle(4, toHex(PALETTE.focus), 1);
    this.ring.strokeCircle(p.x, p.y, this.r + 9);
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
      this.flash(`Finish ${prev.level.title} to unlock ${node.level.title}`);
      return;
    }
    this.scene.start(node.design.scene);
  }

  flash(message) {
    this.messageTimer?.remove();
    this.footer.setText(message);
    this.messageTimer = this.time.delayedCall(2500, () => this.footer.setText(this.footerDefault));
  }

  onKey(event) {
    const active = document.activeElement;
    if (active && active !== document.body && active.closest('button, a, input, textarea, select, [tabindex]')) return;
    if (PREV.has(event.code)) this.step(-1);
    else if (NEXT.has(event.code)) this.step(1);
    else if (PLAY.has(event.code)) this.activate(this.selected);
  }
}
