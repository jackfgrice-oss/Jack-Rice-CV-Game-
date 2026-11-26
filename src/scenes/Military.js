import Phaser from 'phaser';
import BaseLevel from './BaseLevel.js';
import { STAGE, HUD_HEIGHT, UI, PALETTES, IS_TOUCH, REDUCED_MOTION, FONT_HEAD, toHex } from '../config.js';
import { getItem, getRole, getQualification } from '../data/cv.js';
import { createTouchControls } from '../ui/TouchControls.js';
import { setHint, setStageUiPlacement } from '../ui/SkipButton.js';
import { el } from '../ui/dom.js';
import { play as sfx, startRain, stopRain, onMuteChange, isMuted } from '../audio.js';

// Level 3 "Operations": a ¾ top-down map of the Welsh hills in heavy rain,
// matching docs/art/military_gameplay.png. Jack starts on a lane outside the
// training area; the rain starts once he crosses the cattle grid in the
// boundary wall. Fingerposts along the track name places on the Brecon
// training area (scenery from military.json). Jack moves between objectives
// and presses Space to interact. No combat. The Sandhurst gate unlocks `rmas`,
// then the `army-ops` role card. Six primary objectives are required; the
// other army-ops items are bonus intel off the track. All done, Jack enters
// the ops room for a 20-second sorting game on the screens
// (docs/art/military_opsroom.png), then the `commendation` quote card.
//
// No CV text lives here: labels, stats and captions are read from cv.json.

const GEN = `${import.meta.env.BASE_URL}assets/gen/`;
const M = PALETTES.Military;
const SPEED = 70;
const INTERACT_RANGE = 30;
const SIGN_RANGE = 34; // a fingerpost's name shows full size when Jack is this close
const RAIN_FADE_MS = 1400;
const OPS_SECONDS = 20;
const TASK_EVERY_MS = 2600;
const TASK_LIFE_MS = 4200;

// Sorting-game tasks: generic words for each tray. Game text, no claims about Jack.
const TRAYS = ['PLAN', 'RESOURCE', 'DELIVER'];
const TASKS = {
  PLAN: ['ROUTE', 'TIMINGS', 'ORDERS', 'RECCE'],
  RESOURCE: ['FUEL', 'RATIONS', 'VEHICLES', 'RADIOS'],
  DELIVER: ['MOVE', 'HANDOVER', 'REPORT', 'REHEARSAL'],
};

export default class Military extends BaseLevel {
  constructor() {
    super('military');
  }

  preload() {
    this.load.setPath(GEN);
    this.load.json('mil-layout', 'military.json');
    this.load.image('mil_map', 'mil_map.png');
    this.load.image('mil_ops', 'mil_ops.png');
    this.load.image('rain_heavy', 'rain_heavy.png');
    this.load.image('rain_light', 'rain_light.png');
    this.load.spritesheet('jack_mil', 'jack_topdown_military.png', { frameWidth: 12, frameHeight: 18 });
    for (let i = 0; i < 4; i++) this.load.spritesheet(`soldier_${i}`, `soldier_${i}.png`, { frameWidth: 12, frameHeight: 18 });
  }

  build() {
    this.L = this.cache.json.get('mil-layout');
    const L = this.L;
    this.role = getRole(this.design.refs.roles[0]);
    this.gateQual = this.design.refs.qualifications[0];
    this.primaryIds = this.design.refs.items.primary;
    this.finaleId = this.design.refs.items.finale[0];
    this.bonusIds = this.role.items.map((it) => it.id).filter((id) => !this.primaryIds.includes(id) && id !== this.finaleId);
    this.cameras.main.setBounds(0, 0, L.width, L.height);

    this.add.image(0, 0, 'mil_map').setOrigin(0, 0).setDepth(-20);
    this.add.text(L.opsSign.x, L.opsSign.y, 'OPS', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, resolution: 1 }).setDepth(-19);

    this.buildObjectives();
    this.buildSoldiers();
    this.buildPlayer();
    this.buildRain();
    this.buildLabel();

    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = this.input.keyboard.addKeys({ left: 'A', right: 'D', up: 'W', down: 'S' });
    this.actionQueued = false;
    this.onKeyDown = (e) => {
      if (e.repeat) return;
      if (e.code === 'Space' || e.code === 'Enter') this.actionQueued = true;
      if (this.phase === 'ops') this.opsKey(e.code);
    };
    this.input.keyboard.on('keydown', this.onKeyDown);
    this.events.once('shutdown', () => this.input.keyboard?.off('keydown', this.onKeyDown));
    this.touch = createTouchControls(this, { directions: ['left', 'right', 'up', 'down'], action: true, actionLabel: 'Interact' });

    this.gateDone = false;
    this.phase = 'map';
    // dry until the cattle grid; after that the rain ambience follows the mute toggle
    this.raining = false;
    this.onGrid = false;
    this.rainSound = (fade = 0) => (this.phase === 'map' && this.raining && !isMuted() ? startRain(REDUCED_MOTION ? 0.06 : 0.12, fade) : stopRain());
    const offMute = onMuteChange(() => this.rainSound());
    this.events.once('shutdown', () => {
      offMute();
      stopRain();
    });
    this.hud.setRight(this.role.headlineStats.map((s) => s.value).join('  '));
    this.updateHudCount();
    setHint(IS_TOUCH ? null : 'SPACE = INTERACT');
    this.followCamera(true);
  }

  // ---- building ----

  buildObjectives() {
    this.objectives = [];
    const diamond = (x, y, label, colour) => {
      const g = this.add.graphics().setDepth(400);
      const draw = (col) => {
        g.clear();
        g.fillStyle(toHex(UI.ink), 1);
        g.fillPoints([new Phaser.Math.Vector2(x, y - 10), new Phaser.Math.Vector2(x + 10, y), new Phaser.Math.Vector2(x, y + 10), new Phaser.Math.Vector2(x - 10, y)], true);
        g.fillStyle(toHex(col), 1);
        g.fillPoints([new Phaser.Math.Vector2(x, y - 9), new Phaser.Math.Vector2(x + 9, y), new Phaser.Math.Vector2(x, y + 9), new Phaser.Math.Vector2(x - 9, y)], true);
      };
      draw(colour);
      const t = this.add.text(x, y, label, { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.ink, resolution: 1 }).setOrigin(0.5).setDepth(401);
      return { redraw: draw, text: t, gfx: g };
    };
    this.L.primary.forEach((o, i) => {
      const marker = diamond(o.x, o.y - 38, String(i + 1), UI.gold_lt);
      this.objectives.push({ key: `item:${o.id}`, x: o.x, y: o.y, kind: 'primary', marker, done: false, label: getItem(o.id).label });
    });
    this.L.intel.forEach((c, i) => {
      const id = this.bonusIds[i];
      if (!id) return;
      const marker = diamond(c.x, c.y - 18, '+', UI.paper);
      this.objectives.push({ key: `item:${id}`, x: c.x, y: c.y, kind: 'bonus', marker, done: false, label: getItem(id).label });
    });
    const g = this.L.gate;
    this.gate = { x: g.x + g.w / 2, y: g.y + g.h / 2, w: g.w, h: g.h, label: getQualification(this.gateQual).issuer };
    const d = this.L.door;
    this.door = { x: d.x + d.w / 2, y: d.y + d.h / 2, marker: diamond(d.x + d.w / 2, d.y - 44, '!', UI.gold_lt) };
  }

  buildSoldiers() {
    this.L.soldiers.forEach((s, i) => {
      const key = `soldier_${i % 4}`;
      if (!this.anims.exists(`${key}-idle`)) this.anims.create({ key: `${key}-idle`, frames: [{ key, frame: 0 }], frameRate: 1 });
      this.add.sprite(s.x, s.y, key, 0).setOrigin(0.5, 1).setFlipX(s.flip).setDepth(s.y);
    });
  }

  buildPlayer() {
    const a = this.anims;
    if (!a.exists('jack_mil-walk')) {
      a.create({ key: 'jack_mil-walk', frames: [{ key: 'jack_mil', frame: 1 }, { key: 'jack_mil', frame: 0 }, { key: 'jack_mil', frame: 2 }, { key: 'jack_mil', frame: 0 }], frameRate: 8, repeat: -1 });
      a.create({ key: 'jack_mil-idle', frames: [{ key: 'jack_mil', frame: 0 }], frameRate: 1 });
    }
    const s = this.L.start;
    this.player = { x: s.x, y: s.y, flip: false };
    this.sprite = this.add.sprite(s.x, s.y, 'jack_mil', 0).setOrigin(0.5, 1).setDepth(s.y);
    this.sprite.play('jack_mil-idle');
    this.ring = this.add.graphics().setDepth(3);
    this.star = this.add.graphics().setDepth(600);
  }

  buildRain() {
    const key = REDUCED_MOTION ? 'rain_light' : 'rain_heavy';
    this.rainAlpha = REDUCED_MOTION ? 0.5 : 0.75;
    this.rain = this.add.tileSprite(0, HUD_HEIGHT, STAGE.width, STAGE.height - HUD_HEIGHT, key).setOrigin(0, 0).setScrollFactor(0).setDepth(800).setAlpha(0).setVisible(false);
    this.ripples = this.add.graphics().setDepth(-15);
    this.rippleList = [];
    this.nextRipple = 0;
  }

  startRainfall() {
    // Jack is over the cattle grid: the weather closes in
    this.raining = true;
    this.rain.setVisible(true);
    this.tweens.add({ targets: this.rain, alpha: this.rainAlpha, duration: RAIN_FADE_MS, ease: 'Sine.easeIn' });
    this.rainSound(RAIN_FADE_MS / 1000);
  }

  updateGrid() {
    const g = this.L.grid;
    const p = this.player;
    const on = p.x > g.x && p.x < g.x + g.w && p.y > g.y && p.y - 8 < g.y + g.h;
    if (on && !this.onGrid) sfx('grid');
    this.onGrid = on;
    if (!this.raining && p.x >= g.x + g.w) this.startRainfall();
  }

  buildLabel() {
    this.labelSign = null;
    // Navy label with the objective's cv.json label, shown when in range
    this.labelBox = this.add.rectangle(0, 0, 10, 13, toHex(UI.navy)).setStrokeStyle(1, toHex(UI.ink)).setOrigin(0.5, 1).setDepth(700).setVisible(false);
    this.labelText = this.add.text(0, 0, '', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, resolution: 1 }).setOrigin(0.5, 1).setDepth(701).setVisible(false);
  }

  updateHudCount() {
    if (!this.hud || !this.primaryIds) return;
    if (this.phase === 'ops') return;
    const done = this.primaryIds.filter((id) => this.collected.has(`item:${id}`)).length;
    this.hud.setCenter(`OBJECTIVES ${done}/${this.primaryIds.length}`);
  }

  allPrimaryDone() {
    return this.primaryIds.every((id) => this.collected.has(`item:${id}`));
  }

  // ---- map play ----

  nearest() {
    const p = this.player;
    let best = null;
    for (const o of this.objectives) {
      if (o.done) continue;
      const d = Phaser.Math.Distance.Between(p.x, p.y - 6, o.x, o.y);
      if (d <= INTERACT_RANGE && (!best || d < best.d)) best = { d, target: o };
    }
    const dd = Phaser.Math.Distance.Between(p.x, p.y - 6, this.door.x, this.door.y);
    if (dd <= INTERACT_RANGE && (!best || dd < best.d)) best = { d: dd, target: this.door, isDoor: true };
    return best;
  }

  interact() {
    const hit = this.nearest();
    if (!hit) return;
    if (hit.isDoor) {
      if (this.allPrimaryDone()) this.enterOps();
      return;
    }
    const o = hit.target;
    o.done = true;
    sfx('blip');
    o.marker.redraw(M.screen_green);
    o.marker.text.setText('✓');
    this.collect(o.key);
  }

  passGate() {
    this.gateDone = true;
    this.collect(`qual:${this.gateQual}`, {
      onClose: () => this.showRoleCard(this.role.id, { eyebrow: 'Role' }),
    });
  }

  moveWithCollisions(dx, dy) {
    const p = this.player;
    const w = this.L.walk;
    const box = (x, y) => ({ x: x - 5, y: y - 8, w: 10, h: 8 });
    const hits = (b) => this.L.solids.some((s) => b.x < s.x + s.w && b.x + b.w > s.x && b.y < s.y + s.h && b.y + b.h > s.y);
    let nx = Phaser.Math.Clamp(p.x + dx, w.left, w.right);
    if (!hits(box(nx, p.y))) p.x = nx;
    let ny = Phaser.Math.Clamp(p.y + dy, w.top, w.bottom);
    if (!hits(box(p.x, ny))) p.y = ny;
  }

  drawJack(moving) {
    const p = this.player;
    const x = Math.round(p.x);
    const y = Math.round(p.y);
    const key = moving ? 'jack_mil-walk' : 'jack_mil-idle';
    if (this.sprite.anims.currentAnim?.key !== key) this.sprite.play(key, true);
    this.sprite.setPosition(x, y).setFlipX(p.flip).setDepth(y);
    this.ring.clear();
    this.ring.lineStyle(1, toHex(UI.gold_lt), 1);
    this.ring.strokeEllipse(x, y - 1, 18, 6);
    this.star.clear();
    this.star.fillStyle(toHex(UI.gold_lt), 1);
    [[2, 0], [1, 1], [2, 1], [3, 1], [0, 2], [1, 2], [2, 2], [3, 2], [4, 2], [1, 3], [2, 3], [3, 3], [0, 4], [4, 4]].forEach(([px, py]) => this.star.fillRect(x - 2 + px, y - 28 + py, 1, 1));
  }

  updateLabel() {
    const hit = this.nearest();
    let text = null;
    let x = 0;
    let y = 0;
    if (!this.gateDone && Math.abs(this.player.x - this.gate.x) < 40) {
      text = this.gate.label;
      x = this.gate.x + 30;
      y = this.gate.y - 6;
    } else if (hit) {
      text = hit.isDoor ? (this.allPrimaryDone() ? 'OPS ROOM' : 'OBJECTIVES FIRST') : hit.target.label;
      x = hit.target.x;
      y = hit.target.y - (hit.isDoor ? 50 : hit.target.kind === 'primary' ? 50 : 30);
    }
    // otherwise a nearby fingerpost: its name full size, in sign colours (ink on paper)
    let sign = null;
    if (!text) {
      const p = this.player;
      sign = this.L.signs.find((s) => Phaser.Math.Distance.Between(p.x, p.y - 6, s.x, s.y - 8) <= SIGN_RANGE);
      if (sign) {
        text = sign.text;
        x = sign.arm.x + sign.arm.w / 2;
        y = sign.arm.y - 2;
      }
    }
    if (sign !== this.labelSign) {
      this.labelSign = sign;
      this.labelBox.setFillStyle(toHex(sign ? UI.paper : UI.navy));
      this.labelText.setColor(sign ? UI.ink : UI.gold_lt);
    }
    if (!text) {
      this.labelBox.setVisible(false);
      this.labelText.setVisible(false);
      return;
    }
    this.labelText.setText(text);
    const w = this.labelText.width + 10;
    const cam = this.cameras.main;
    x = Phaser.Math.Clamp(x, cam.scrollX + w / 2 + 2, cam.scrollX + STAGE.width - w / 2 - 2);
    this.labelBox.setSize(w, 13).setPosition(x, y).setVisible(true);
    this.labelText.setPosition(x, y - 2).setVisible(true);
  }

  updateRain(dt) {
    if (!this.raining) return;
    const speed = REDUCED_MOTION ? 40 : 120;
    this.rain.tilePositionX -= speed * 0.5 * dt;
    this.rain.tilePositionY += speed * dt;
    // ripples in puddles
    const now = this.time.now;
    if (now >= this.nextRipple) {
      const p = Phaser.Utils.Array.GetRandom(this.L.puddles);
      this.rippleList.push({ x: p.x, y: p.y, start: now });
      this.nextRipple = now + (REDUCED_MOTION ? 900 : 300);
    }
    this.ripples.clear();
    this.ripples.lineStyle(1, toHex(M.rain), 1);
    this.rippleList = this.rippleList.filter((r) => now - r.start < 600);
    for (const r of this.rippleList) {
      const t = (now - r.start) / 600;
      this.ripples.strokeEllipse(r.x, r.y, 2 + t * 10, 1 + t * 5);
    }
  }

  followCamera(snap = false) {
    const cam = this.cameras.main;
    const target = Phaser.Math.Clamp(this.player.x - STAGE.width / 2, 0, this.L.width - STAGE.width);
    cam.scrollX = snap ? target : Math.round(cam.scrollX + (target - cam.scrollX) * 0.15);
    cam.scrollY = 0;
  }

  // ---- ops room ----

  enterOps() {
    this.phase = 'ops-intro'; // the sorting game waits for the How-to card
    setStageUiPlacement('top'); // the trays sit along the bottom edge
    stopRain();
    sfx('door');
    this.rain.setVisible(false);
    this.ripples.setVisible(false);
    this.labelBox.setVisible(false);
    this.labelText.setVisible(false);
    this.touch.setVisible(false);
    const O = this.L.ops;
    this.opsLayer = this.add.container(0, 0).setDepth(1000 - 50).setScrollFactor(0);
    const bg = this.add.image(0, 0, 'mil_ops').setOrigin(0, 0).setScrollFactor(0);
    this.opsLayer.add(bg);
    // Jack at the map table
    const j = this.add.sprite(O.jack.x, O.jack.y, 'jack_mil', 0).setOrigin(0.5, 1).setScrollFactor(0);
    const ringG = this.add.graphics().setScrollFactor(0);
    ringG.lineStyle(1, toHex(UI.gold_lt), 1).strokeEllipse(O.jack.x, O.jack.y - 1, 18, 6);
    this.opsLayer.add([ringG, j]);
    // Screens: the targeting meter and the headline stats, from cv.json
    const stat = getItem(this.primaryIds[0]).stat || { from: 40, to: 95, unit: '%', caption: '' };
    this.meter = { stat, gfx: this.add.graphics().setScrollFactor(0) };
    this.opsLayer.add(this.meter.gfx);
    const txt = (x, y, s, color, size = 8) => {
      const t = this.add.text(x, y, s, { fontFamily: FONT_HEAD, fontSize: `${size}px`, color, resolution: 1 }).setScrollFactor(0);
      this.opsLayer.add(t);
      return t;
    };
    txt(O.meter.title.x, O.meter.title.y, stat.caption, M.screen_cyan);
    txt(O.meter.lo.x, O.meter.lo.y, `${stat.from ?? 0}${stat.unit ?? ''}`, M.screen_amber);
    txt(O.meter.hi.x, O.meter.hi.y, `${stat.to}${stat.unit ?? ''}`, M.screen_green).setOrigin(1, 0);
    this.role.headlineStats.forEach((s, i) => txt(O.stats.x, O.stats.y + i * O.stats.lineH, s.value, i % 2 ? M.screen_cyan : M.screen_green, 16));
    // Tray labels and keyboard selection
    this.trayLabels = TRAYS.map((name, i) => {
      const r = O.trays[i];
      return txt(r.x + r.w / 2, r.y + r.h / 2, name, UI.gold_lt).setOrigin(0.5);
    });
    this.traySelect = this.add.graphics().setScrollFactor(0);
    this.opsLayer.add(this.traySelect);
    this.selectedTray = 1;
    this.drawTraySelect();
    O.trays.forEach((r, i) => {
      const z = this.add.zone(r.x + r.w / 2, r.y + r.h / 2, r.w, r.h).setScrollFactor(0).setInteractive();
      z.on('pointerup', () => this.dropInTray(i));
      this.opsLayer.add(z);
    });

    this.hud.setLeft(`${this.index + 1} OPS ROOM`);
    this.hud.setCenter('SORT THE TASKS');
    this.hud.setRight(`TIME 0:${OPS_SECONDS}`);
    this.sorted = 0;
    this.wrong = 0;
    this.task = null;
    this.showHowTo({ title: 'Ops room', steps: this.opsSteps(), onClose: () => this.startOps() });
  }

  // Game text only: how the sorting game works, and which words go where.
  opsSteps() {
    const how = IS_TOUCH
      ? 'Drag it to a tray, or tap the tray.'
      : ['Drag it to a tray, or use ', el('span', { class: 'key' }, '← →'), ' and ', el('span', { class: 'key' }, 'SPACE'), '.'];
    return [
      ['Sort each task into the right tray:', this.opsLegend()],
      how,
      `${OPS_SECONDS} seconds. A wrong tray costs nothing.`,
    ];
  }

  opsLegend() {
    return el(
      'div',
      { class: 'howto-legend' },
      TRAYS.map((tray) => el('div', {}, el('strong', {}, tray), TASKS[tray].map((w) => w.toLowerCase()).join(', '))),
    );
  }

  startOps() {
    this.phase = 'ops';
    this.opsStart = this.time.now;
    this.opsEnd = this.opsStart + OPS_SECONDS * 1000;
    this.nextTask = this.opsStart + 600;
    setHint(IS_TOUCH ? null : '← → TRAY · SPACE = DROP');
    this.showOpsBanner('GO');
  }

  showOpsBanner(msg) {
    const t = this.add.text(STAGE.width / 2, 150, msg, { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, backgroundColor: UI.navy, padding: { x: 8, y: 5 }, resolution: 1 }).setOrigin(0.5).setScrollFactor(0).setDepth(1100);
    this.time.delayedCall(900, () => t.destroy());
  }

  drawTraySelect() {
    const r = this.L.ops.trays[this.selectedTray];
    this.traySelect.clear();
    this.traySelect.lineStyle(2, toHex(UI.gold_lt), 1);
    this.traySelect.strokeRect(r.x - 1, r.y - 1, r.w + 2, r.h + 2);
  }

  opsKey(code) {
    if (code === 'ArrowLeft' || code === 'KeyA') this.selectedTray = Math.max(0, this.selectedTray - 1);
    else if (code === 'ArrowRight' || code === 'KeyD') this.selectedTray = Math.min(TRAYS.length - 1, this.selectedTray + 1);
    else if (code === 'ArrowDown' || code === 'KeyS' || code === 'Space' || code === 'Enter') {
      this.actionQueued = false;
      this.dropInTray(this.selectedTray);
      return;
    }
    this.drawTraySelect();
  }

  spawnTask() {
    const tray = Phaser.Utils.Array.GetRandom(TRAYS);
    const word = Phaser.Utils.Array.GetRandom(TASKS[tray]);
    const S = this.L.ops.spawn;
    const c = this.add.container(S.x + S.w / 2, S.y + S.h / 2).setScrollFactor(0).setDepth(1000 - 40);
    const shadow = this.add.rectangle(2, 2, S.w, S.h, toHex(UI.ink));
    const paper = this.add.rectangle(0, 0, S.w, S.h, toHex(UI.paper)).setStrokeStyle(1, toHex(UI.ink));
    const head = this.add.rectangle(0, -S.h / 2 + 4, S.w - 2, 7, toHex(M.screen_amber));
    const text = this.add.text(0, 4, word, { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.ink, resolution: 1 }).setOrigin(0.5);
    c.add([shadow, paper, head, text]);
    c.setSize(S.w, S.h).setInteractive({ draggable: true, useHandCursor: true });
    this.input.setDraggable(c);
    c.on('drag', (_p, x, y) => c.setPosition(x, y));
    c.on('dragend', (pointer) => {
      const i = this.L.ops.trays.findIndex((r) => pointer.x / this.cameras.main.zoom >= 0 && this.pointInTray(pointer, r));
      if (i >= 0) this.dropInTray(i);
      else c.setPosition(S.x + S.w / 2, S.y + S.h / 2);
    });
    this.task = { tray, word, node: c, born: this.time.now };
  }

  pointInTray(pointer, r) {
    // pointer.x/y are already in game (stage) coordinates
    const x = pointer.x;
    const y = pointer.y;
    return x >= r.x && x <= r.x + r.w && y >= r.y - 6 && y <= r.y + r.h + 6;
  }

  dropInTray(i) {
    if (this.phase !== 'ops' || !this.task) return;
    const ok = TRAYS[i] === this.task.tray;
    if (ok) this.sorted += 1;
    else this.wrong += 1;
    sfx(ok ? 'good' : 'bad');
    const r = this.L.ops.trays[i];
    const fb = this.add.text(r.x + r.w / 2, r.y - 6, ok ? '✓' : '✗', { fontFamily: FONT_HEAD, fontSize: '8px', color: ok ? M.screen_green : UI.red, resolution: 1 }).setOrigin(0.5, 1).setScrollFactor(0).setDepth(1100);
    this.time.delayedCall(500, () => fb.destroy());
    this.task.node.destroy();
    this.task = null;
    this.nextTask = this.time.now + 500;
  }

  updateOps(now) {
    const left = Math.max(0, Math.ceil((this.opsEnd - now) / 1000));
    this.hud.setRight(`TIME 0:${String(left).padStart(2, '0')}`);
    // meter fills from `from` to `to` over the 20 seconds
    const O = this.L.ops;
    const t = Phaser.Math.Clamp((now - this.opsStart) / (OPS_SECONDS * 1000), 0, 1);
    const from = this.meter.stat.from ?? 0;
    const val = from + (this.meter.stat.to - from) * t;
    const g = this.meter.gfx;
    g.clear();
    g.fillStyle(toHex(M.ops_panel), 1).fillRect(O.meter.x, O.meter.y, O.meter.w, O.meter.h);
    g.fillStyle(toHex(M.screen_green), 1).fillRect(O.meter.x, O.meter.y, Math.round((O.meter.w * val) / 100), O.meter.h);
    g.fillStyle(toHex(M.screen_amber), 1).fillRect(O.meter.x + Math.round((O.meter.w * from) / 100), O.meter.y - 2, 1, O.meter.h + 4);

    if (now >= this.opsEnd) {
      this.phase = 'done';
      if (this.task) {
        this.task.node.destroy();
        this.task = null;
      }
      setHint(null);
      this.hud.setRight('TIME 0:00');
      const t2 = this.add.text(STAGE.width / 2, 150, `TIME · ${this.sorted} SORTED`, { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, backgroundColor: UI.navy, padding: { x: 8, y: 5 }, resolution: 1 }).setOrigin(0.5).setScrollFactor(0).setDepth(1100);
      this.time.delayedCall(1400, () => {
        t2.destroy();
        this.collect(`item:${this.finaleId}`, { onClose: () => this.finish() });
      });
      return;
    }
    if (!this.task && now >= this.nextTask) {
      this.spawnTask();
      sfx('tick');
    }
    else if (this.task && now - this.task.born > TASK_LIFE_MS) {
      // Left too long: it goes back in the queue, no penalty
      this.task.node.destroy();
      this.task = null;
      this.nextTask = now + 300;
    }
  }

  // ---- loop ----

  update(time, deltaMs) {
    if (this.isPaused) return;
    const dt = Math.min(deltaMs, 50) / 1000;

    if (this.phase === 'ops') {
      this.actionQueued = false;
      this.updateOps(time);
      return;
    }
    if (this.phase !== 'map') return;

    const dx = (this.cursors.left.isDown || this.wasd.left.isDown || this.touch.state.left ? -1 : 0) + (this.cursors.right.isDown || this.wasd.right.isDown || this.touch.state.right ? 1 : 0);
    const dy = (this.cursors.up.isDown || this.wasd.up.isDown || this.touch.state.up ? -1 : 0) + (this.cursors.down.isDown || this.wasd.down.isDown || this.touch.state.down ? 1 : 0);
    const moving = dx !== 0 || dy !== 0;
    if (moving) {
      const n = Math.hypot(dx, dy);
      this.moveWithCollisions((dx / n) * SPEED * dt, (dy / n) * SPEED * dt);
      if (dx !== 0) this.player.flip = dx < 0;
    }
    this.drawJack(moving);

    this.updateGrid();
    if (!this.gateDone && this.player.x > this.gate.x + this.gate.w + 10) this.passGate();

    if (this.actionQueued || this.touch.consumeAction()) {
      this.actionQueued = false;
      if (!this.justClosedCard) this.interact();
    }

    this.updateLabel();
    this.updateRain(dt);
    this.followCamera();
  }
}
