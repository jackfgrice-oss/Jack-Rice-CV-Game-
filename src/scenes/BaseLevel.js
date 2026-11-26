import Phaser from 'phaser';
import { UI, STAGE, LEVEL_DESIGN, REDUCED_MOTION, FONT_HEAD, IS_TOUCH } from '../config.js';
import { getDesign, getLevel, getLevelKeys, getItem, getQualification, getRole, getMeta, getSkills } from '../data/cv.js';
import { completeLevel } from '../data/progress.js';
import { setSkipMode, setHint, setSkipLevel, setStageUiPlacement } from '../ui/SkipButton.js';
import { setLetterbox, isAsleep } from '../ui/stage.js';
import { openSummaryCard } from '../ui/SummaryCard.js';
import { openFactCard } from '../ui/FactCard.js';
import { HudBar } from '../ui/HudBar.js';
import { roleMetaLine } from '../ui/cvBlocks.js';
import { el, mountForScene } from '../ui/dom.js';
import { play as sfx } from '../audio.js';

// Shared behaviour for every level:
// - collected keys + HUD count
// - FactCards that pause gameplay
// - checkpoint respawn, with "Skip level" after two failures in a row
// - pause when the tab or window loses focus
// - SummaryCard at the end
//
// A level overrides build() and update(). The default build() is the Phase 1
// stub, which goes straight to the SummaryCard.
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
    this.keys = getLevelKeys(this.levelId);
    this.collected = new Set();
    this.failStreak = 0;
    this.pausedByCard = false;
    this.pausedByBlur = false;
    this.finished = false;
    this.cameras.main.setBackgroundColor(this.design.letterbox);
    setLetterbox(this.design.letterbox);
    if (!REDUCED_MOTION) this.cameras.main.fadeIn(220, 22, 20, 28);
    setSkipLevel(null);
    setHint(null);
    setStageUiPlacement('bottom');

    // Top bar: "1 PRE-SEASON" left; levels fill the centre and right.
    this.hud = new HudBar(this, { left: `${this.index + 1} ${this.design.name.toUpperCase()}` });
    this.updateHudCount();

    this.onBlur = () => this.setBlurPaused(true);
    // Regaining window focus does not resume play while the rotate prompt is up
    this.onFocus = () => !isAsleep() && this.setBlurPaused(false);
    this.game.events.on(Phaser.Core.Events.BLUR, this.onBlur);
    this.game.events.on(Phaser.Core.Events.FOCUS, this.onFocus);
    this.events.once('shutdown', () => {
      this.game.events.off(Phaser.Core.Events.BLUR, this.onBlur);
      this.game.events.off(Phaser.Core.Events.FOCUS, this.onFocus);
    });

    this.build();
    // Started while the phone is held upright: wait for it to turn
    if (isAsleep()) this.setBlurPaused(true);
  }

  // True for a moment after a card closes, so its dismiss key isn't read as input.
  get justClosedCard() {
    return this.lastCardCloseAt !== undefined && this.time.now - this.lastCardCloseAt < 200;
  }

  get isPaused() {
    return this.pausedByCard || this.pausedByBlur || this.finished;
  }

  // Default HUD centre text; levels override for their own counters.
  updateHudCount() {
    this.hud.setCenter(`ITEMS ${this.collected.size}/${this.keys.length}`);
  }

  // ---- stub (replaced per level) ----
  build() {
    this.add
      .text(STAGE.width / 2, STAGE.height / 2, `LEVEL ${this.index + 1}: ${this.design.name.toUpperCase()}`, {
        fontFamily: FONT_HEAD,
        fontSize: '8px',
        color: UI.paper,
        resolution: 1,
      })
      .setOrigin(0.5);
    // No gameplay yet: mark every other item collected so both card styles show.
    this.keys.forEach((k, i) => i % 2 === 0 && this.collected.add(k));
    this.finish();
  }

  // ---- pausing ----
  applyPause() {
    const paused = this.isPaused;
    if (this.physics?.world) {
      if (paused) this.physics.world.pause();
      else this.physics.world.resume();
    }
  }

  setBlurPaused(on) {
    if (this.pausedByBlur === on || this.finished) return;
    this.pausedByBlur = on;
    if (on && !this.pausedByCard) {
      this.pauseNotice = mountForScene(
        this,
        el('div', { class: 'overlay overlay-fact', role: 'status' }, el('div', { class: 'card card-fact' }, el('div', { class: 'card-body card-body-fact' }, el('h2', { class: 'fact-title' }, 'Paused'), el('p', { class: 'fact-body' }, 'Come back to this tab to carry on.')))),
      );
    } else {
      this.pauseNotice?.remove();
      this.pauseNotice = null;
    }
    this.applyPause();
  }

  // ---- cards ----
  openCard(props) {
    // A delayed card (banner, sprint review) can fire after Skip level ended the level
    if (this.finished) return null;
    this.pausedByCard = true;
    this.applyPause();
    sfx('card');
    this.activeCard = openFactCard({
      scene: this,
      ...props,
      onClose: () => {
        this.pausedByCard = false;
        this.lastCardCloseAt = this.time.now; // the closing keypress reaches Phaser a frame later
        this.applyPause();
        sfx('close');
        this.activeCard = null;
        props.onClose?.();
      },
    });
    return this.activeCard;
  }

  // A How-to-play card before a mini-game. Play waits until it is closed.
  showHowTo({ title, steps, extra, onClose }) {
    return this.openCard({
      eyebrow: `How to play · ${title}`,
      steps,
      extra,
      continueText: IS_TOUCH ? 'Tap to start' : 'Space / tap to start',
      onClose,
    });
  }

  // Marks a key as collected and shows its card. `key` is from getLevelKeys():
  // "tagline:i", "qual:id", "skill:i" or "item:id".
  collect(key, { onClose, silent = false } = {}) {
    if (!this.keys.includes(key)) throw new Error(`collect: "${key}" is not a key in level "${this.levelId}"`);
    if (this.finished) return false; // the summary is already showing
    const isNew = !this.collected.has(key);
    this.collected.add(key);
    this.updateHudCount();
    if (isNew) sfx('collect');
    if (silent) {
      onClose?.();
      return isNew;
    }
    const [kind, id] = [key.slice(0, key.indexOf(':')), key.slice(key.indexOf(':') + 1)];
    const props = { onClose };
    if (kind === 'tagline') {
      props.eyebrow = 'Trait';
      props.title = getMeta().tagline[Number(id)];
    } else if (kind === 'qual') {
      const q = getQualification(id);
      props.eyebrow = 'Qualification';
      props.title = q.title;
      props.subtitle = q.issuer;
    } else if (kind === 'skill') {
      props.eyebrow = 'Skill';
      props.title = getSkills()[Number(id)];
    } else {
      const it = getItem(id);
      props.eyebrow = it.type === 'quote' ? 'Quote' : it.type === 'achievement' ? 'Achievement' : 'Responsibility';
      props.title = it.label;
      if (it.type === 'quote') props.quote = it.detail;
      else props.body = it.detail;
      if (it.stat) props.stat = it.stat;
    }
    this.openCard(props);
    return isNew;
  }

  // A role card: title, org/rank/dates and description. Not a collectable.
  showRoleCard(roleId, { eyebrow = 'Role', onClose } = {}) {
    const role = getRole(roleId);
    this.openCard({ eyebrow, title: role.title, subtitle: roleMetaLine(role), body: role.description, onClose });
  }

  // ---- failing ----
  // Call when the player is caught, tackled or falls. Returns true if the level
  // should offer "Skip level" (two failures in a row).
  registerFail() {
    this.failStreak += 1;
    if (this.failStreak >= 2) setSkipLevel(() => this.finish());
    return this.failStreak >= 2;
  }

  registerCheckpoint() {
    this.failStreak = 0;
  }

  // Short fade used on respawn. Instant under reduced motion.
  respawnTransition(cb) {
    if (REDUCED_MOTION) {
      cb();
      return;
    }
    const cam = this.cameras.main;
    cam.fadeOut(120, 22, 20, 28);
    cam.once(Phaser.Cameras.Scene2D.Events.FADE_OUT_COMPLETE, () => {
      cb();
      cam.fadeIn(160, 22, 20, 28);
    });
  }

  // ---- finishing ----
  finish() {
    if (this.finished) return;
    this.finished = true;
    // A card still open (e.g. Skip level during instructions) closes quietly
    if (this.activeCard) {
      this.activeCard.discard();
      this.activeCard = null;
      this.pausedByCard = false;
    }
    this.applyPause();
    setSkipLevel(null);
    setHint(null);
    const isLast = this.index === LEVEL_DESIGN.length - 1;
    const next = LEVEL_DESIGN[this.index + 1];
    openSummaryCard({
      scene: this,
      levelId: this.levelId,
      collected: this.collected,
      continueLabel: isLast ? 'Continue to CV' : 'Back to map',
      onContinue: () => {
        completeLevel(this.levelId);
        if (isLast) this.scene.start('Debrief');
        else this.scene.start('Hub', { focus: next.id });
      },
    });
  }
}
