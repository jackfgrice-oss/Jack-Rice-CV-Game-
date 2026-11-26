// The 16px black bar across the top of the stage, drawn in the canvas with
// the pixel font: level number and name on the left, a counter in the centre,
// stats on the right. Matches the style frames.

import Phaser from 'phaser';
import { STAGE, HUD_HEIGHT, UI, FONT_HEAD, toHex } from '../config.js';

export function pixelText(scene, x, y, text, { color = UI.paper, size = 8 } = {}) {
  return scene.add.text(x, y, text, { fontFamily: FONT_HEAD, fontSize: `${size}px`, color, resolution: 1 }).setScrollFactor(0);
}

export class HudBar {
  constructor(scene, { left = '', center = '', right = '' } = {}) {
    this.scene = scene;
    const depth = 1000;
    this.bg = scene.add.rectangle(0, 0, STAGE.width, HUD_HEIGHT, toHex(UI.ink)).setOrigin(0, 0).setScrollFactor(0).setDepth(depth);
    this.left = pixelText(scene, 6, 4, left).setDepth(depth + 1);
    this.center = pixelText(scene, STAGE.width / 2, 4, center).setOrigin(0.5, 0).setDepth(depth + 1);
    this.right = pixelText(scene, STAGE.width - 6, 4, right).setOrigin(1, 0).setDepth(depth + 1);
    this.extras = [];
  }

  setLeft(t) {
    this.left.setText(t);
  }

  setCenter(t) {
    this.center.setText(t);
  }

  setRight(t) {
    this.right.setText(t);
  }

  // Small 5px stars after the centre text: filled gold for earned, grey otherwise.
  setStars(count, earned) {
    this.extras.forEach((e) => e.destroy());
    this.extras = [];
    const startX = Math.round(this.center.x + this.center.width / 2 + 6);
    for (let i = 0; i < count; i++) {
      const g = this.scene.add.graphics().setScrollFactor(0).setDepth(1001);
      const c = toHex(i < earned ? UI.gold_lt : '#6d6a78');
      g.fillStyle(c, 1);
      const x = startX + i * 9;
      const y = 5;
      // a 5x5 pixel star
      [[2, 0], [1, 1], [2, 1], [3, 1], [0, 2], [1, 2], [2, 2], [3, 2], [4, 2], [1, 3], [2, 3], [3, 3], [0, 4], [4, 4]].forEach(([px, py]) => g.fillRect(x + px, y + py, 1, 1));
      this.extras.push(g);
    }
  }
}

