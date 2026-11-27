import Phaser from 'phaser';
import BaseLevel from './BaseLevel.js';
import { STAGE, UI, PALETTES, IS_TOUCH, REDUCED_MOTION, FONT_HEAD, toHex } from '../config.js';
import { getRole, getSkills, getLevel, getQualification } from '../data/cv.js';
import { setHint } from '../ui/SkipButton.js';
import { roleMetaLine } from '../ui/cvBlocks.js';
import { play as sfx } from '../audio.js';
import { el } from '../ui/dom.js';

// Level 4 "Delivery": the bright office and whiteboard Scrum board from
// docs/art/pa_gameplay.png. The skills arrive in To Do as sticky notes; the
// player drags them, or taps to advance them, through In Progress to Done in
// a 60-second sprint. Some tickets pick up a blocker. Two power-up badges:
// `csm` clears one blocker, `cmi-l7` pauses the timer for 5 seconds. The
// tickets belong to two epics (cv.json levels.pa.epics); completing an epic
// shows that project's role card and items. The finale is a Sprint review
// with the consultant role, then the SummaryCard leads to the Debrief.
//
// No CV text lives here: skills, roles, items and the epic split come from cv.json.

const GEN = `${import.meta.env.BASE_URL}assets/gen/`;
const P = Object.entries(PALETTES).find(([k]) => k.startsWith('PA '))[1];
const SPRINT_SECONDS = 60;
const ARRIVE_EVERY_MS = 2600;
const FIRST_BATCH = 6;
const MAX_TODO = 8;
const BLOCK_AT = [12, 30]; // seconds into the sprint
const BLOCK_LIFE_MS = 10000;
// Badges appear after N tickets are done, or at a time limit, whichever is first
const BADGE_AT = { csm: { done: 2, seconds: 8 }, cmi: { done: 7, seconds: 28 } };
const TIMER_PAUSE_MS = 5000;
const NOTE_COLOURS = ['y', 'p', 'b', 'g'];
const COLUMN_NAMES = ['TO DO', 'IN PROG', 'DONE'];

export default class PA extends BaseLevel {
  constructor() {
    super('pa');
  }

  preload() {
    this.load.setPath(GEN);
    this.load.json('pa-layout', 'pa.json');
    this.load.image('pa_office', 'pa_office.png');
    for (const k of NOTE_COLOURS) this.load.image(`note_${k}`, `note_${k}.png`);
    this.load.image('blocker', 'blocker.png');
    this.load.image('tick', 'tick.png');
    this.load.image('badge_csm', 'badge_csm.png');
    this.load.image('badge_cmi', 'badge_cmi.png');
    this.load.spritesheet('jack_suit', 'jack_suit.png', { frameWidth: 24, frameHeight: 32 });
  }

  build() {
    this.L = this.cache.json.get('pa-layout');
    const level = getLevel(this.levelId);
    this.epics = level.epics; // { roleId: [skill, ...] }
    this.skills = getSkills();
    this.consultant = getRole(this.design.refs.roles[0]);
    this.powerUps = this.design.refs.powerUps; // { clearBlocker: 'csm', pauseTimer: 'cmi-l7' }

    this.add.image(0, 0, 'pa_office').setOrigin(0, 0).setDepth(-20);
    this.buildBoard();
    this.buildJack();

    this.cursors = this.input.keyboard.createCursorKeys();
    this.onKeyDown = (e) => this.onKey(e);
    this.input.keyboard.on('keydown', this.onKeyDown);
    this.events.once('shutdown', () => this.input.keyboard?.off('keydown', this.onKeyDown));

    this.tickets = [];
    this.arrived = 0;
    this.elapsed = 0; // sprint seconds, excluding pauses
    this.timerPausedUntil = 0;
    this.blocksDone = 0;
    this.badges = {};
    this.csmCharge = false;
    this.epicDone = {};
    this.cardQueue = [];
    this.finaleStarted = false;
    this.selected = null;
    this.phase = 'sprint';

    for (let i = 0; i < FIRST_BATCH; i++) this.arriveTicket();
    this.nextArrival = ARRIVE_EVERY_MS;
    this.layoutTickets(false);
    this.updateHudCount();
    this.updateTimer();
    setHint(IS_TOUCH ? null : 'ARROWS + SPACE · DRAG TO MOVE');
    // The sprint clock only runs while no card is open, so it starts when this closes
    this.showHowTo({ title: 'Sprint board', steps: this.howToSteps() });
  }

  // Game text only. Badges and the blocker are shown as their own images, with
  // alt text read from cv.json, so no qualification is named in code.
  howToSteps() {
    const img = (name, alt) => el('img', { src: `${GEN}${name}.png`, alt });
    const key = (k) => el('span', { class: 'key' }, k);
    const csm = getQualification(this.powerUps.clearBlocker).title;
    const cmi = getQualification(this.powerUps.pauseTimer).title;
    return [
      `Move every skill from To Do to Done in ${SPRINT_SECONDS} seconds.`,
      IS_TOUCH
        ? 'Tap a note to move it on, or drag it to Done.'
        : [key('↑ ↓ ← →'), ' pick a note, ', key('SPACE'), ' moves it on (or drag it).'],
      [img('blocker', 'Blocker'), ' Blocked: wait a few seconds.'],
      [img('badge_csm', csm), ' clears a blocker. ', img('badge_cmi', cmi), ` pauses the clock ${TIMER_PAUSE_MS / 1000}s. `, IS_TOUCH ? 'Tap a badge.' : ['Click a badge or ', key('ENTER'), '.']],
      'Finish a project to open its card. If time runs out, what is done still counts.',
    ];
  }

  // ---- board ----

  buildBoard() {
    const L = this.L;
    COLUMN_NAMES.forEach((name, i) => {
      const c = L.columns[i];
      this.add.text(c.x + c.w / 2, L.headerY, name, { fontFamily: FONT_HEAD, fontSize: '8px', color: P.suit, resolution: 1 }).setOrigin(0.5, 0).setDepth(-10);
    });
    // Epic progress bars: short labels are game text; the bars track the two project roles
    const epicIds = Object.keys(this.epics);
    this.barGfx = this.add.graphics().setDepth(-10);
    this.barLabels = epicIds.map((id, i) =>
      this.add.text(L.bars.x, L.bars.y + i * L.bars.dy, i === 0 ? 'ARCHIVE' : 'ROADMAP', { fontFamily: FONT_HEAD, fontSize: '8px', color: P.suit, resolution: 1 }).setDepth(-10),
    );
    this.epicIds = epicIds;
    this.drawBars();
    // Label shown above the active ticket
    this.labelBox = this.add.rectangle(0, 0, 10, 13, toHex(UI.navy)).setStrokeStyle(1, toHex(UI.ink)).setOrigin(0.5, 1).setDepth(700).setVisible(false);
    this.labelText = this.add.text(0, 0, '', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, resolution: 1 }).setOrigin(0.5, 1).setDepth(701).setVisible(false);
    this.selectGfx = this.add.graphics().setDepth(600);
  }

  drawBars() {
    const L = this.L.bars;
    const g = this.barGfx;
    g.clear();
    this.epicIds.forEach((id, i) => {
      const y = L.y + i * L.dy;
      const total = this.epics[id].length;
      const done = this.tickets ? this.tickets.filter((t) => t.epic === id && t.col === 2).length : 0;
      g.fillStyle(toHex('#dde2e8'), 1).fillRect(L.barX, y + 1, L.barW, 6);
      g.fillStyle(toHex(P.accent), 1).fillRect(L.barX, y + 1, Math.round((L.barW * done) / total), 6);
    });
  }

  buildJack() {
    const a = this.anims;
    if (!a.exists('suit-walk')) {
      a.create({ key: 'suit-walk', frames: a.generateFrameNumbers('jack_suit', { start: 1, end: 4 }), frameRate: 8, repeat: -1 });
      a.create({ key: 'suit-idle', frames: [{ key: 'jack_suit', frame: 0 }], frameRate: 1 });
    }
    this.jack = this.add.sprite(this.L.jack.x, this.L.jack.y, 'jack_suit', 0).setOrigin(0.5, 1).setDepth(5);
    this.jack.play('suit-idle');
  }

  epicOf(skill) {
    return this.epicIds.find((id) => this.epics[id].includes(skill));
  }

  arriveTicket() {
    if (this.arrived >= this.skills.length) return;
    const i = this.arrived++;
    const skill = this.skills[i];
    const colour = NOTE_COLOURS[i % NOTE_COLOURS.length];
    const note = this.add.image(0, 0, `note_${colour}`).setOrigin(0, 0);
    const blocker = this.add.image(16, -4, 'blocker').setOrigin(0, 0).setVisible(false);
    const tick = this.add.image(15, 10, 'tick').setOrigin(0, 0).setVisible(false);
    const node = this.add.container(0, 0, [note, blocker, tick]).setDepth(10);
    // Phaser hit-tests a container as if its origin were its centre, but the
    // note is drawn from its top-left: shift the hit area by half a note so the
    // tap target (6px larger all round) sits on the note, not up and to the left
    const { w: nw, h: nh } = this.L.note;
    node.setSize(nw, nh).setInteractive({
      hitArea: new Phaser.Geom.Rectangle(nw / 2 - 6, nh / 2 - 6, nw + 12, nh + 12),
      hitAreaCallback: Phaser.Geom.Rectangle.Contains,
      draggable: true,
      useHandCursor: true,
    });
    const t = { index: i, key: `skill:${i}`, skill, epic: this.epicOf(skill), col: 0, blocked: false, blockedAt: 0, node, blockerImg: blocker, tickImg: tick, dragging: false, pressed: false };
    this.input.setDraggable(node);
    node.on('pointerdown', () => {
      t.pressed = true;
      this.select(t);
    });
    node.on('dragstart', () => {
      t.dragging = true;
      node.setDepth(50);
    });
    // x, y keep the grab offset, so the note stays put under the finger
    node.on('drag', (_p, x, y) => node.setPosition(Math.round(x), Math.round(y)));
    node.on('dragend', (pointer) => {
      const col = this.columnAt(pointer.x);
      if (col > t.col) this.moveTo(t, col);
      t.dragging = false;
      node.setDepth(10);
      this.layoutTickets(true);
    });
    node.on('pointerup', () => {
      if (t.pressed && !t.dragging) this.advance(t);
      t.pressed = false;
    });
    this.tickets.push(t);
    if (!this.selected) this.select(t);
    return t;
  }

  columnAt(x) {
    const cols = this.L.columns;
    for (let i = cols.length - 1; i >= 0; i--) if (x >= cols[i].x) return i;
    return 0;
  }

  slotPosition(col, slot) {
    const L = this.L;
    const c = L.columns[col];
    const g = L.noteGrid;
    return { x: c.x + g.x + (slot % g.perRow) * g.dx, y: L.board.y0 + g.y + Math.floor(slot / g.perRow) * 20 };
  }

  layoutTickets(animate) {
    const g = this.L.noteGrid;
    const maxSlots = g.perRow * 6;
    for (let col = 0; col < 3; col++) {
      const inCol = this.tickets.filter((t) => t.col === col && !t.dragging);
      // Done overflows: the oldest notes are filed away off the board
      const visible = col === 2 ? inCol.slice(-maxSlots) : inCol;
      inCol.forEach((t) => t.node.setVisible(visible.includes(t)));
      visible.forEach((t, slot) => {
        const p = this.slotPosition(col, slot);
        if (animate && !REDUCED_MOTION) this.tweens.add({ targets: t.node, x: p.x, y: p.y, duration: 160, ease: 'Stepped', easeParams: [4] });
        else t.node.setPosition(p.x, p.y);
      });
    }
    this.drawSelection();
  }

  // ---- interaction ----

  select(t) {
    this.selected = t;
    this.drawSelection();
    this.showLabel(t);
  }

  drawSelection() {
    const g = this.selectGfx;
    g.clear();
    const t = this.selected;
    if (!t || !t.node.visible) return;
    g.lineStyle(1, toHex(UI.gold), 1);
    g.strokeRect(t.node.x - 1.5, t.node.y - 1.5, this.L.note.w + 2, this.L.note.h + 2);
  }

  showLabel(t) {
    if (!t) {
      this.labelBox.setVisible(false);
      this.labelText.setVisible(false);
      return;
    }
    this.labelText.setText(t.skill);
    const w = this.labelText.width + 10;
    // Fixed spot above the progress bars, so it never hides notes or headers
    const x = Phaser.Math.Clamp((this.L.board.x0 + this.L.board.x1) / 2, w / 2 + 2, STAGE.width - w / 2 - 2);
    const y = this.L.bars.y - 6;
    this.labelBox.setSize(w, 13).setPosition(x, y).setVisible(true);
    this.labelText.setPosition(x, y - 2).setVisible(true);
  }

  advance(t) {
    if (this.phase !== 'sprint') return;
    if (t.col >= 2) return;
    if (t.blocked) {
      this.flash('BLOCKED');
      return;
    }
    this.moveTo(t, t.col + 1);
    this.layoutTickets(true);
  }

  moveTo(t, col) {
    if (this.phase !== 'sprint' || t.blocked || col <= t.col) return;
    t.col = col;
    sfx(col === 2 ? 'good' : 'note');
    this.jack.play('suit-walk', true);
    this.time.delayedCall(450, () => this.jack.play('suit-idle', true));
    if (col === 2) {
      t.tickImg.setVisible(true);
      t.node.disableInteractive();
      this.collect(t.key, { silent: true });
      this.drawBars();
      this.checkEpics();
      if (this.selected === t) this.selectNext();
    }
    this.updateHudCount();
  }

  selectNext() {
    const open = this.tickets.filter((t) => t.col < 2 && t.node.visible);
    this.select(open[0] || null);
  }

  flash(msg) {
    const t = this.add.text(STAGE.width / 2, 150, msg, { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, backgroundColor: UI.navy, padding: { x: 8, y: 5 }, resolution: 1 }).setOrigin(0.5).setDepth(1100);
    this.time.delayedCall(900, () => t.destroy());
  }

  onKey(e) {
    if (e.repeat || this.phase !== 'sprint' || this.isPaused || this.justClosedCard) return;
    const open = this.tickets.filter((t) => t.col < 2 && t.node.visible);
    if (!open.length) return;
    const cur = this.selected && open.includes(this.selected) ? this.selected : open[0];
    const sameCol = open.filter((t) => t.col === cur.col);
    const idx = sameCol.indexOf(cur);
    if (e.code === 'ArrowUp' || e.code === 'KeyW') this.select(sameCol[(idx - 1 + sameCol.length) % sameCol.length]);
    else if (e.code === 'ArrowDown' || e.code === 'KeyS') this.select(sameCol[(idx + 1) % sameCol.length]);
    else if (e.code === 'ArrowLeft' || e.code === 'KeyA' || e.code === 'ArrowRight' || e.code === 'KeyD') {
      const dir = e.code === 'ArrowLeft' || e.code === 'KeyA' ? -1 : 1;
      const other = open.filter((t) => t.col === cur.col + dir);
      if (other.length) this.select(other[0]);
    } else if (e.code === 'Space') this.advance(cur);
    else if (e.code === 'Enter' || e.code === 'NumpadEnter') this.collectVisibleBadge();
  }

  // ---- blockers and badges ----

  addBlocker() {
    const candidates = this.tickets.filter((t) => t.col < 2 && !t.blocked && t.node.visible);
    if (!candidates.length) return;
    const t = Phaser.Utils.Array.GetRandom(candidates);
    if (this.csmCharge) {
      this.csmCharge = false;
      this.flash('BLOCKER CLEARED');
      return;
    }
    t.blocked = true;
    t.blockedAt = this.elapsed;
    t.blockerImg.setVisible(true);
    sfx('blocker');
    this.flash('BLOCKER');
  }

  clearOneBlocker() {
    const t = this.tickets.find((x) => x.blocked);
    if (!t) {
      this.csmCharge = true; // clears the next one that appears
      return;
    }
    t.blocked = false;
    t.blockerImg.setVisible(false);
    this.flash('BLOCKER CLEARED');
  }

  showBadge(kind) {
    const i = kind === 'csm' ? 0 : 1;
    const pos = this.L.badges[i];
    const img = this.add.image(pos.x, pos.y, `badge_${kind}`).setOrigin(0, 0).setDepth(20).setInteractive({ useHandCursor: true });
    img.on('pointerup', () => this.collectBadge(kind));
    this.badges[kind] = img;
    sfx('badge');
    if (!REDUCED_MOTION) this.tweens.add({ targets: img, y: pos.y - 2, duration: 500, yoyo: true, repeat: -1, ease: 'Stepped', easeParams: [2] });
    setHint(IS_TOUCH ? 'TAP THE BADGE' : 'ENTER = BADGE');
  }

  collectVisibleBadge() {
    const kind = Object.keys(this.badges).find((k) => this.badges[k]);
    if (kind) this.collectBadge(kind);
  }

  collectBadge(kind, after) {
    const img = this.badges[kind];
    if (!img || this.phase !== 'sprint') return;
    img.destroy();
    this.badges[kind] = null;
    setHint(IS_TOUCH ? 'TAP OR DRAG A NOTE' : 'ARROWS + SPACE · DRAG TO MOVE');
    const qualId = kind === 'csm' ? this.powerUps.clearBlocker : this.powerUps.pauseTimer;
    this.collect(`qual:${qualId}`, {
      onClose: () => {
        if (kind === 'csm') this.clearOneBlocker();
        else {
          this.timerPausedUntil = this.time.now + TIMER_PAUSE_MS;
          this.flash('TIMER PAUSED');
        }
        after?.();
      },
    });
  }

  // ---- epics and finale ----

  checkEpics() {
    for (const id of this.epicIds) {
      if (this.epicDone[id]) continue;
      const all = this.tickets.filter((t) => t.epic === id && t.col === 2).length === this.epics[id].length;
      if (!all) continue;
      this.epicDone[id] = true;
      const role = getRole(id);
      this.cardQueue.push(() => this.showRoleCard(id, { eyebrow: 'Epic complete', onClose: () => this.runQueue() }));
      for (const it of role.items) this.cardQueue.push(() => this.collect(`item:${it.id}`, { onClose: () => this.runQueue() }));
    }
    this.runQueue();
  }

  runQueue() {
    if (this.pausedByCard) return;
    const next = this.cardQueue.shift();
    if (next) next();
    else if ((this.epicIds.every((id) => this.epicDone[id]) || this.phase === 'review-pending') && !this.finaleStarted) this.sprintReview();
  }

  sprintReview() {
    if (this.finaleStarted) return;
    // A badge still on the wall is picked up on the way out, so its card is never missed
    const pending = Object.keys(this.badges).find((k) => this.badges[k]);
    if (pending) {
      this.phase = 'sprint';
      this.collectBadge(pending, () => this.sprintReview());
      return;
    }
    // Badges never offered (board cleared very fast) are offered now
    for (const kind of ['csm', 'cmi']) {
      if (this.badges[kind] === undefined) {
        this.badges[kind] = null;
        const qualId = kind === 'csm' ? this.powerUps.clearBlocker : this.powerUps.pauseTimer;
        this.cardQueue.push(() => this.collect(`qual:${qualId}`, { onClose: () => this.runQueue() }));
      }
    }
    if (this.cardQueue.length) {
      this.phase = 'review-pending';
      this.runQueue();
      return;
    }
    this.finaleStarted = true;
    this.phase = 'review';
    setHint(null);
    const r = this.consultant;
    this.flash('SPRINT REVIEW');
    this.time.delayedCall(900, () => {
      this.openCard({ eyebrow: 'Sprint review', title: r.title, subtitle: roleMetaLine(r), body: r.description, onClose: () => this.finish() });
    });
  }

  // ---- HUD ----

  updateHudCount() {
    if (!this.hud || !this.tickets) return;
    const done = this.tickets.filter((t) => t.col === 2).length;
    this.hud.setRight(`DONE ${done}/${this.skills.length}`);
  }

  updateTimer() {
    const left = Math.max(0, Math.ceil(SPRINT_SECONDS - this.elapsed));
    const paused = this.time.now < this.timerPausedUntil;
    this.hud.setCenter(`SPRINT ${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}${paused ? ' ⏸' : ''}`);
    this.hud.center.setColor(paused ? P.accent : UI.gold_lt);
  }

  // ---- loop ----

  update(time, deltaMs) {
    if (this.isPaused) return;
    if (this.phase !== 'sprint') return;
    const dt = Math.min(deltaMs, 50) / 1000;
    if (time >= this.timerPausedUntil) this.elapsed += dt;
    this.updateTimer();

    // arrivals
    this.nextArrival -= deltaMs;
    if (this.nextArrival <= 0 && this.tickets.filter((t) => t.col === 0).length < MAX_TODO) {
      this.arriveTicket();
      this.layoutTickets(true);
      this.nextArrival = ARRIVE_EVERY_MS;
    }
    // blockers appear on schedule and clear themselves after a while
    if (this.blocksDone < BLOCK_AT.length && this.elapsed >= BLOCK_AT[this.blocksDone]) {
      this.blocksDone += 1;
      this.addBlocker();
    }
    for (const t of this.tickets) {
      if (t.blocked && this.elapsed - t.blockedAt >= BLOCK_LIFE_MS / 1000) {
        t.blocked = false;
        t.blockerImg.setVisible(false);
      }
    }
    // badges
    const doneCount = this.tickets.filter((t) => t.col === 2).length;
    for (const kind of ['csm', 'cmi']) {
      const at = BADGE_AT[kind];
      if (this.badges[kind] === undefined && (this.elapsed >= at.seconds || doneCount >= at.done)) this.showBadge(kind);
    }
    // keep the label on the selected ticket
    if (this.selected && this.selected.node.visible && !this.selected.dragging) this.showLabel(this.selected);

    if (this.elapsed >= SPRINT_SECONDS) {
      this.phase = 'over';
      this.flash('SPRINT OVER');
      this.time.delayedCall(1000, () => {
        this.phase = 'review-pending';
        // Any epic cards still queued show first, then the review
        if (!this.cardQueue.length) this.sprintReview();
        else this.runQueue();
      });
    }
  }
}
