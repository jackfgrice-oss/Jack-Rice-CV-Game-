import Phaser from 'phaser';
import { PALETTE, FONT_FAMILY, LEVEL_DESIGN } from '../config.js';
import { getDesign, getLevel, getLevelKeys } from '../data/cv.js';
import { completeLevel } from '../data/progress.js';
import { setSkipMode } from '../ui/SkipButton.js';
import { openSummaryCard } from '../ui/SummaryCard.js';

// Phase 1 stub: each level goes straight to its SummaryCard.
// Phases 2–3 replace `play()` with real gameplay that records collected keys.
export default class BaseLevel extends Phaser.Scene {
  constructor(levelId) {
    super(getDesign(levelId).scene);
    this.levelId = levelId;
  }

  create() {
    setSkipMode('skip');
    this.design = getDesign(this.levelId);
    this.level = getLevel(this.levelId);
    this.index = LEVEL_DESIGN.findIndex((d) => d.id === this.levelId);

    this.cameras.main.setBackgroundColor(PALETTE.levels[this.levelId]);
    this.add
      .text(this.scale.width / 2, this.scale.height / 2, `Level ${this.index + 1}: ${this.design.name}`, {
        fontFamily: FONT_FAMILY,
        fontSize: '24px',
        fontStyle: 'bold',
        color: PALETTE.text,
        resolution: Math.min(window.devicePixelRatio || 1, 3),
      })
      .setOrigin(0.5);

    this.play();
  }

  play() {
    // No gameplay yet. Mark every other item as collected so both the
    // collected and missed styles on the SummaryCard can be checked.
    const collected = new Set(getLevelKeys(this.levelId).filter((_, i) => i % 2 === 0));
    this.finish(collected);
  }

  finish(collected) {
    const isLast = this.index === LEVEL_DESIGN.length - 1;
    const next = LEVEL_DESIGN[this.index + 1];
    openSummaryCard({
      scene: this,
      levelId: this.levelId,
      collected,
      continueLabel: isLast ? 'Continue to CV' : 'Back to map',
      onContinue: () => {
        completeLevel(this.levelId);
        if (isLast) this.scene.start('Debrief');
        else this.scene.start('Hub', { focus: next.id });
      },
    });
  }
}
