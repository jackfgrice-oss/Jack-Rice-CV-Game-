import Phaser from 'phaser';
import BaseLevel from './BaseLevel.js';
import { STAGE, UI, KITS, PALETTES, IS_TOUCH, FONT_HEAD, toHex } from '../config.js';
import { el } from '../ui/dom.js';
import { getItem } from '../data/cv.js';
import { createTouchControls, createJoystick } from '../ui/TouchControls.js';
import { setHint, setControlToggle } from '../ui/SkipButton.js';
import { play as sfx } from '../audio.js';

// Level 2 "Game day": the angled top-down field from docs/art/football_gameplay.png.
// Jack is #3 at middle linebacker, on defence for GB. One drive, against the
// last entry in gb-caps.caps (read from cv.json), under floodlights; the caps
// before it show as already won. A How-to-play card opens the level. Before
// each snap the offence's likely routes show as dotted lines; the player moves
// Jack and presses Space to tackle the ball carrier in range. A missed tackle
// replays the down. Each tackle shows the next tackle item. On 4th down the
// offence passes: an interception returned for a touchdown wins the last cap
// and opens the gb-caps FactCard.
//
// No CV text lives here: opponents, codes and venues come from cv.json, and
// the tackle items come from LEVEL_DESIGN refs.

const GEN = `${import.meta.env.BASE_URL}assets/gen/`;
const BRAND = `${import.meta.env.BASE_URL}assets/brand/`;

const JACK_SPEED = 78;
const MATE_SPEED = 30;
const READ_MS = 1800;
const TACKLE_RANGE = 16;
const INTERCEPT_RANGE = 18;
const WHIFF_MS = 450;
const BANNER_MS = 1300;
const RETURN_SPEED = 95;
const START_YARD = 30;
const DOWNS = 4; // the 4th down is the pass play (the interception)
const CARRIER_SPEED = 56;

const CONTROLS_KEY = 'jrcv:controls:v1';
const readControlsChoice = () => {
  try {
    return window.localStorage.getItem(CONTROLS_KEY) === 'dpad' ? 'dpad' : 'stick';
  } catch {
    return 'stick';
  }
};
const saveControlsChoice = (kind) => {
  try {
    window.localStorage.setItem(CONTROLS_KEY, kind);
  } catch {
    // storage unavailable: the choice lasts for this visit
  }
};

const FLAGS = {
  // 10x6 pixel flags: rows of colour indexes into `p`
  GB: { p: ['#1d2b5a', '#f4f4f4', '#c8283c'], rows: ['1002001001', '0102020010', '2222222222', '0102020010', '1002001001', '1002001001'] },
  SWE: { p: ['#2a5db0', '#f2c230'], rows: ['0001000000', '0001000000', '1111111111', '0001000000', '0001000000', '0001000000'] },
  RUS: { p: ['#f4f4f4', '#2a4ea0', '#c03030'], rows: ['0000000000', '0000000000', '1111111111', '1111111111', '2222222222', '2222222222'] },
  FIN: { p: ['#f4f4f4', '#1f4fa0'], rows: ['0001100000', '0001100000', '1111111111', '1111111111', '0001100000', '0001100000'] },
};

export default class Football extends BaseLevel {
  constructor() {
    super('football');
  }

  preload() {
    this.load.setPath(GEN);
    this.load.json('fb-layout', 'football.json');
    this.load.image('fb_night', 'fb_night.png'); // one drive, under floodlights
    this.load.spritesheet('jack_td', 'jack_topdown_football.png', { frameWidth: 12, frameHeight: 18 });
    this.load.spritesheet('player_gb', 'player_gb.png', { frameWidth: 12, frameHeight: 18 });
    for (const code of Object.keys(KITS)) {
      if (code !== 'GB') this.load.spritesheet(`player_${code.toLowerCase()}`, `player_${code.toLowerCase()}.png`, { frameWidth: 12, frameHeight: 18 });
    }
    this.load.setPath(BRAND);
    this.load.image('helmet16', 'helmet_16.png');
  }

  build() {
    this.L = this.cache.json.get('fb-layout');
    this.capsItem = getItem(this.design.refs.capsItem);
    this.caps = this.capsItem.caps; // [{ opponent, code, venue?, date? }]
    this.drive = this.caps[this.caps.length - 1]; // the one drive: the last cap
    this.tackleItems = this.design.refs.items.tackleItems; // shown on successive tackles
    this.cameras.main.setBounds(0, 0, this.L.width, this.L.height);

    this.midY = Math.round((this.L.fieldTop + this.L.fieldBottom) / 2);
    this.yardX = (yard) => this.L.endZone + yard * this.L.pxPerYard;
    this.xYard = (x) => (x - this.L.endZone) / this.L.pxPerYard;

    this.fieldImage = this.add.image(0, 0, 'fb_night').setOrigin(0, 0).setDepth(-20);
    for (const b of this.L.boards) {
      this.add.text(b.x, b.y, 'GREAT BRITAIN', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.paper, resolution: 1 }).setDepth(-19);
    }
    this.routeGfx = this.add.graphics().setDepth(-10);
    this.markerGfx = this.add.graphics().setDepth(-9);
    this.jackGfx = this.add.graphics().setDepth(3);
    this.jackLabel = this.add.text(0, 0, '#3', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, resolution: 1 }).setOrigin(0.5, 1).setDepth(600);
    this.ball = this.add.ellipse(0, 0, 5, 3, toHex('#8a5a2b')).setStrokeStyle(1, toHex(UI.ink)).setDepth(500).setVisible(false);

    this.buildAnimations();
    this.buildHud();
    this.banner = this.makeBanner();

    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = this.input.keyboard.addKeys({ left: 'A', right: 'D', up: 'W', down: 'S' });
    this.actionQueued = false;
    this.onKeyDown = (e) => {
      if (!e.repeat && e.code === 'Space') this.actionQueued = true;
    };
    this.input.keyboard.on('keydown', this.onKeyDown);
    this.events.once('shutdown', () => this.input.keyboard?.off('keydown', this.onKeyDown));
    this.setControls(readControlsChoice());

    this.score = { gb: 0, opp: 0 };
    this.capsWon = this.caps.length - 1; // the earlier caps are already won
    this.players = [];
    this.updateHudCount();
    this.showHowTo({ title: this.design.name, steps: this.howToSteps(), onClose: () => this.startDrive() });
  }

  // Game text only: how a play works and what the controls are.
  howToSteps() {
    const key = (k) => el('span', { class: 'key' }, k);
    const act = IS_TOUCH ? 'tap TACKLE' : ['press ', key('SPACE')];
    return [
      'You are #3, the linebacker with the gold ring. One drive, four downs.',
      'Before each snap, dotted lines show the routes the offence might run. Read them, then get in the way.',
      IS_TOUCH
        ? 'Move with your left thumb, and tap TACKLE when the ball carrier is close.'
        : [key('← ↑ → ↓'), ' or ', key('WASD'), ' to move, ', key('SPACE'), ' to tackle when the ball carrier is close.'],
      ['On 4th down they throw: get to the ball and ', act, ' to intercept it and score.'],
      'Miss and the down is replayed.',
    ];
  }

  // Touch devices choose between the floating joystick (default) and the d-pad;
  // the toggle beside the sound button switches, and the choice is remembered.
  setControls(kind) {
    this.touch?.destroy?.();
    this.controls = kind;
    this.touch =
      kind === 'stick'
        ? createJoystick(this, { actionLabel: 'Tackle' })
        : createTouchControls(this, { directions: ['left', 'right', 'up', 'down'], action: true, actionLabel: 'Tackle' });
    if (!IS_TOUCH) return;
    const next = kind === 'stick' ? 'dpad' : 'stick';
    setControlToggle(
      kind === 'stick' ? 'STICK' : 'D-PAD',
      () => {
        saveControlsChoice(next);
        this.setControls(next);
      },
      kind === 'stick' ? 'Controls: joystick. Switch to d-pad' : 'Controls: d-pad. Switch to joystick',
    );
  }

  buildAnimations() {
    const a = this.anims;
    const sheets = ['jack_td', 'player_gb', ...Object.keys(KITS).filter((c) => c !== 'GB').map((c) => `player_${c.toLowerCase()}`)];
    for (const key of sheets) {
      if (a.exists(`${key}-walk`)) continue;
      a.create({ key: `${key}-walk`, frames: [{ key, frame: 1 }, { key, frame: 0 }, { key, frame: 2 }, { key, frame: 0 }], frameRate: 8, repeat: -1 });
      a.create({ key: `${key}-idle`, frames: [{ key, frame: 0 }], frameRate: 1 });
      a.create({ key: `${key}-tackle`, frames: [{ key, frame: 3 }], frameRate: 1 });
    }
  }

  // ---- HUD: flags + score left, drive and down centre, caps right ----

  buildHud() {
    this.hud.setLeft('');
    this.hud.setCenter('');
    this.hud.setRight('');
    const d = 1002;
    this.flagGb = this.add.graphics().setScrollFactor(0).setDepth(d);
    this.flagOpp = this.add.graphics().setScrollFactor(0).setDepth(d);
    this.scoreText = this.add.text(0, 4, '', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.paper, resolution: 1 }).setScrollFactor(0).setDepth(d);
    this.capsText = this.add.text(STAGE.width - 6 - 3 * 14, 4, '', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.paper, resolution: 1 }).setOrigin(1, 0).setScrollFactor(0).setDepth(d);
    this.helmets = [0, 1, 2].map((i) => this.add.image(STAGE.width - 6 - (2 - i) * 14 - 7, 8, 'helmet16').setScrollFactor(0).setDepth(d).setAlpha(0.4));
    this.updateHudCount();
  }

  drawFlag(g, x, y, code) {
    g.clear();
    const f = FLAGS[code] || { p: [KITS[code]?.J || UI.mid], rows: Array(6).fill('0000000000') };
    f.rows.forEach((row, ry) => {
      [...row].forEach((ch, rx) => {
        g.fillStyle(toHex(f.p[Number(ch)]), 1);
        g.fillRect(x + rx, y + ry, 1, 1);
      });
    });
    g.lineStyle(1, toHex(UI.ink), 1);
    g.strokeRect(x - 0.5, y - 0.5, 11, 7);
  }

  updateHudCount() {
    if (!this.scoreText) return;
    const code = this.drive ? this.drive.code : '';
    this.drawFlag(this.flagGb, 6, 5, 'GB');
    const gbStr = `GB ${this.score?.gb ?? 0}`;
    this.scoreText.setText(gbStr);
    this.scoreText.setX(20);
    const oppX = 20 + this.scoreText.width + 8;
    this.drawFlag(this.flagOpp, oppX, 5, code);
    if (!this.oppScoreText) {
      this.oppScoreText = this.add.text(0, 4, '', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.paper, resolution: 1 }).setScrollFactor(0).setDepth(1002);
    }
    this.oppScoreText.setText(`${code} ${this.score?.opp ?? 0}`).setX(oppX + 14);
    const down = this.down ?? 1;
    const dist = this.distanceToGo ?? 10;
    const ord = ['1ST', '2ND', '3RD', '4TH'][down - 1];
    this.hud.setCenter(`${ord} & ${dist}`);
    this.capsText.setText(`CAPS ${this.capsWon}/${this.caps?.length ?? 3}`);
    this.helmets.forEach((h, i) => {
      const won = i < this.capsWon;
      h.setTint(won ? toHex(UI.gold_lt) : 0xffffff).setAlpha(won ? 1 : 0.4);
    });
  }

  makeBanner() {
    const box = this.add.rectangle(STAGE.width / 2, 150, 300, 28, toHex(UI.navy)).setStrokeStyle(2, toHex(UI.ink)).setScrollFactor(0).setDepth(900).setVisible(false);
    const rule = this.add.rectangle(STAGE.width / 2, 150, 294, 22).setStrokeStyle(1, toHex(UI.gold)).setScrollFactor(0).setDepth(901).setVisible(false);
    const text = this.add.text(STAGE.width / 2, 150, '', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, resolution: 1, align: 'center' }).setOrigin(0.5).setScrollFactor(0).setDepth(902).setVisible(false);
    return { box, rule, text };
  }

  showBanner(msg, ms = BANNER_MS) {
    const { box, rule, text } = this.banner;
    text.setText(msg);
    const w = Math.max(160, text.width + 24);
    box.setSize(w, 28).setVisible(true);
    rule.setSize(w - 6, 22).setVisible(true);
    text.setVisible(true);
    return new Promise((resolve) => {
      this.time.delayedCall(ms, () => {
        box.setVisible(false);
        rule.setVisible(false);
        text.setVisible(false);
        resolve();
      });
    });
  }

  // ---- drives and downs ----

  startDrive() {
    this.itemsShown = 0;
    this.lineOfScrimmage = START_YARD;
    this.firstDownYard = START_YARD + 10;
    this.down = 1;
    this.distanceToGo = 10;
    this.updateHudCount();
    const where = this.drive.venue ? ` · ${this.drive.venue}` : '';
    this.phase = 'banner';
    setHint(null);
    this.showBanner(`v ${this.drive.opponent}${where}`, 1600).then(() => this.setupPlay());
  }

  isFinalePlay() {
    return this.down === DOWNS;
  }

  clearPlayers() {
    for (const p of this.players) p.sprite.destroy();
    this.players = [];
    this.routeGfx.clear();
    this.ball.setVisible(false);
  }

  addPlayer(sheet, x, y, flip = false) {
    const sprite = this.add.sprite(x, y, sheet, 0).setOrigin(0.5, 1).setFlipX(flip).setDepth(y);
    sprite.play(`${sheet}-idle`);
    const p = { sheet, sprite, x, y, flip, route: null, t: 0, seg: 0, moving: false };
    this.players.push(p);
    return p;
  }

  setupPlay() {
    this.clearPlayers();
    const sx = this.yardX(this.lineOfScrimmage);
    const mid = this.midY;
    const opp = `player_${this.drive.code.toLowerCase()}`;
    const finale = this.isFinalePlay();

    // Offence (attacking right): line, quarterback, running back, two receivers
    for (const dy of [-24, -12, 0, 12, 24]) this.addPlayer(opp, sx - 6, mid + dy);
    this.qb = this.addPlayer(opp, sx - 18, mid);
    this.rb = this.addPlayer(opp, sx - 30, mid + 10);
    this.wrTop = this.addPlayer(opp, sx - 2, this.L.fieldTop + 18);
    this.wrBot = this.addPlayer(opp, sx - 2, this.L.fieldBottom - 22);

    // Defence (GB): line, Jack at middle linebacker, a second linebacker, two backs
    for (const dy of [-18, -6, 6, 18]) this.addPlayer('player_gb', sx + 6, mid + dy, true).mate = true;
    this.jack = this.addPlayer('jack_td', sx + 40, mid, true);
    this.addPlayer('player_gb', sx + 40, mid + 34, true).mate = true;
    this.addPlayer('player_gb', sx + 70, this.L.fieldTop + 26, true).mate = true;
    this.addPlayer('player_gb', sx + 70, this.L.fieldBottom - 28, true).mate = true;

    // Routes: the offence's options. One is the real play.
    const endX = this.L.width - this.L.endZone + 20;
    const routes = {
      dive: { runner: this.rb, pts: [[sx + 10, mid + 4], [sx + 40, mid - 22], [sx + 160, mid - 26], [endX, mid - 26]] },
      sweep: { runner: this.rb, pts: [[sx - 10, mid + 48], [sx + 36, mid + 66], [sx + 180, mid + 70], [endX, mid + 70]] },
      screen: { runner: this.wrTop, pts: [[sx + 20, this.L.fieldTop + 22], [sx + 60, this.L.fieldTop + 44], [sx + 200, this.L.fieldTop + 40], [endX, this.L.fieldTop + 40]] },
      post: { runner: this.wrBot, pts: [[sx + 30, this.L.fieldBottom - 26], [sx + 76, this.L.fieldBottom - 56], [sx + 220, this.L.fieldBottom - 66], [endX, this.L.fieldBottom - 66]] },
    };
    let shown;
    if (finale) {
      shown = ['post', 'dive', 'screen'];
      this.playKey = 'post';
    } else {
      const keys = Object.keys(routes);
      Phaser.Utils.Array.Shuffle(keys);
      shown = keys.slice(0, 3);
      this.playKey = shown[Math.floor(Math.random() * shown.length)];
    }
    this.routes = routes;
    this.shownRoutes = shown;
    for (const k of shown) routes[k].runner.route = routes[k].pts;
    this.carrier = routes[this.playKey].runner;
    this.drawRoutes(shown.map((k) => routes[k]));
    this.drawMarkers();

    // Pass play for the finale: the ball flies to the receiver's second break
    this.pass = null;
    if (finale) {
      const target = routes.post.pts[1];
      this.pass = { from: [this.qb.x, this.qb.y - 10], to: [target[0] + 14, target[1] - 6], t: 0, duration: 1.6, delay: 0.5 };
    }

    this.ballCarrierHasBall = !finale;
    this.ball.setVisible(true);
    this.updateBall();
    this.stunUntil = 0;
    this.phase = 'read';
    this.readUntil = this.time.now + READ_MS;
    setHint(IS_TOUCH ? null : 'WATCH THE ROUTES');
    this.updateHudCount();
    this.snapCamera();
  }

  drawRoutes(list) {
    const g = this.routeGfx;
    g.clear();
    for (const r of list) {
      let [px, py] = [r.runner.x, r.runner.y - 6];
      for (const [x, y] of r.pts.slice(0, 3)) {
        const len = Phaser.Math.Distance.Between(px, py, x, y);
        const steps = Math.max(1, Math.floor(len / 5));
        for (let s = 0; s <= steps; s += 2) {
          const t = s / steps;
          g.fillStyle(toHex(UI.paper), 1);
          g.fillRect(Math.round(px + (x - px) * t), Math.round(py + (y - py) * t), 2, 1);
        }
        [px, py] = [x, y];
      }
    }
  }

  drawMarkers() {
    const g = this.markerGfx;
    g.clear();
    const T = this.L.fieldTop;
    const B = this.L.fieldBottom;
    const F = PALETTES.Football;
    g.fillStyle(toHex(F.scrimmage), 1);
    g.fillRect(Math.round(this.yardX(this.lineOfScrimmage)), T, 1, B - T);
    g.fillStyle(toHex(F.first_down), 1);
    g.fillRect(Math.round(this.yardX(this.firstDownYard)), T, 1, B - T);
  }

  // ---- the play ----

  snap() {
    sfx('whistle');
    this.phase = 'play';
    this.playStart = this.time.now;
    for (const p of this.players) {
      if (p.route) {
        p.moving = true;
        p.seg = 0;
        p.speed = p === this.carrier ? CARRIER_SPEED : 48;
      }
    }
    setHint(IS_TOUCH ? null : this.pass ? 'SPACE = INTERCEPT' : 'SPACE = TACKLE');
  }

  moveAlongRoute(p, dt) {
    if (!p.moving || !p.route) return;
    const [tx, ty] = p.route[p.seg];
    const dist = Phaser.Math.Distance.Between(p.x, p.y, tx, ty);
    const step = p.speed * dt;
    if (dist <= step) {
      p.x = tx;
      p.y = ty;
      p.seg += 1;
      if (p.seg >= p.route.length) p.moving = false;
    } else {
      p.x += ((tx - p.x) / dist) * step;
      p.y += ((ty - p.y) / dist) * step;
    }
    p.flip = false;
    this.animate(p, true);
  }

  animate(p, moving) {
    const key = `${p.sheet}-${p.tackling ? 'tackle' : moving ? 'walk' : 'idle'}`;
    if (p.sprite.anims.currentAnim?.key !== key) p.sprite.play(key, true);
    p.sprite.setPosition(Math.round(p.x), Math.round(p.y)).setFlipX(p.flip).setDepth(p.y);
    if (p === this.jack) this.drawJackMarker();
  }

  drawJackMarker() {
    const j = this.jack;
    const g = this.jackGfx;
    const x = Math.round(j.x);
    const y = Math.round(j.y);
    g.clear();
    g.lineStyle(1, toHex(UI.gold_lt), 1);
    g.strokeEllipse(x, y - 1, 16, 6);
    // 5px star above the label
    g.fillStyle(toHex(UI.gold_lt), 1);
    const sx = x - 2;
    const sy = y - 34;
    [[2, 0], [1, 1], [2, 1], [3, 1], [0, 2], [1, 2], [2, 2], [3, 2], [4, 2], [1, 3], [2, 3], [3, 3], [0, 4], [4, 4]].forEach(([px, py]) => g.fillRect(sx + px, sy + py, 1, 1));
    this.jackLabel.setPosition(x, y - 21);
  }

  updateBall() {
    if (this.pass && this.phase === 'play' && this.pass.t > 0 && this.pass.t < 1) {
      const t = this.pass.t;
      const x = this.pass.from[0] + (this.pass.to[0] - this.pass.from[0]) * t;
      const y = this.pass.from[1] + (this.pass.to[1] - this.pass.from[1]) * t - Math.sin(t * Math.PI) * 28;
      this.ball.setPosition(x, y);
    } else if (this.phase === 'return') {
      this.ball.setPosition(this.jack.x - 3, this.jack.y - 8);
    } else if (this.ballCarrierHasBall && this.carrier) {
      this.ball.setPosition(this.carrier.x + 4, this.carrier.y - 8);
    } else if (this.qb) {
      this.ball.setPosition(this.qb.x + 4, this.qb.y - 8);
    }
  }

  attemptAction() {
    if (this.phase !== 'play' || this.time.now < this.stunUntil) return;
    const j = this.jack;
    if (this.pass) {
      const inFlight = this.pass.t > 0 && this.pass.t < 1;
      const d = Phaser.Math.Distance.Between(j.x, j.y - 8, this.ball.x, this.ball.y);
      if (inFlight && d <= INTERCEPT_RANGE) return this.intercept();
    } else {
      const d = Phaser.Math.Distance.Between(j.x, j.y, this.carrier.x, this.carrier.y);
      if (d <= TACKLE_RANGE) return this.tackle();
    }
    // Whiff: a short lunge with no one in reach
    sfx('whiff');
    j.tackling = true;
    this.stunUntil = this.time.now + WHIFF_MS;
    this.time.delayedCall(WHIFF_MS, () => {
      j.tackling = false;
    });
  }

  tackle() {
    sfx('tackle');
    this.phase = 'result';
    this.jack.tackling = true;
    this.carrier.moving = false;
    this.animate(this.jack, false);
    this.registerCheckpoint();
    const spot = Math.max(this.lineOfScrimmage, this.xYard(this.carrier.x));
    const gained = Math.round(spot - this.lineOfScrimmage);
    const firstDown = spot >= this.firstDownYard;

    const after = () => {
      this.jack.tackling = false;
      if (firstDown) {
        this.lineOfScrimmage = Math.round(spot);
        this.firstDownYard = this.lineOfScrimmage + 10;
        this.down = 1;
      } else {
        this.lineOfScrimmage = Math.round(spot);
        this.down += 1;
      }
      this.distanceToGo = Math.max(1, this.firstDownYard - this.lineOfScrimmage);
      this.updateHudCount();
      this.setupPlay();
    };

    const msg = firstDown ? `FIRST DOWN · ${gained} YDS` : `TACKLE · ${gained} YDS`;
    if (this.itemsShown < this.tackleItems.length) {
      // Each tackle shows the next item; downs 1-3 each need a tackle, so all
      // are shown before the 4th-down pass
      const id = this.tackleItems[this.itemsShown++];
      this.showBanner(msg, 900).then(() => this.collect(`item:${id}`, { onClose: after }));
    } else {
      this.showBanner(msg).then(after);
    }
  }

  missed(reason) {
    sfx('bad');
    this.phase = 'result';
    this.registerFail();
    this.showBanner(`${reason} · REPLAY THE DOWN`).then(() => this.setupPlay());
  }

  intercept() {
    sfx('intercept');
    this.phase = 'return';
    this.registerCheckpoint();
    this.ballCarrierHasBall = false;
    this.pass.t = 1.5; // ball no longer in flight
    this.jack.flip = true;
    for (const p of this.players) {
      if (p !== this.jack && !p.mate) {
        p.route = null;
        p.moving = false;
        p.chasing = true;
      }
    }
    setHint(IS_TOUCH ? null : 'RUN IT BACK');
    this.showBanner('INTERCEPTION!', 900);
  }

  touchdown() {
    sfx('touchdown');
    this.phase = 'result';
    this.score.gb += 6;
    this.capsWon += 1;
    this.updateHudCount();
    setHint(null);
    this.showBanner(`TOUCHDOWN · CAP ${this.capsWon}`, 1600).then(() => {
      // Any tackle item not yet shown (not reachable in normal play) comes first
      const rest = this.tackleItems.slice(this.itemsShown).map((id) => `item:${id}`);
      this.itemsShown = this.tackleItems.length;
      const next = () => {
        const key = rest.shift() ?? `item:${this.capsItem.id}`;
        this.collect(key, { onClose: key === `item:${this.capsItem.id}` ? () => this.finish() : next });
      };
      next();
    });
  }

  // ---- camera ----

  snapCamera() {
    const cam = this.cameras.main;
    const focus = this.carrier ? this.carrier.x : this.yardX(this.lineOfScrimmage);
    cam.scrollX = Phaser.Math.Clamp(Math.round(focus - STAGE.width * 0.42), 0, this.L.width - STAGE.width);
    cam.scrollY = 0;
  }

  followCamera(dt) {
    const cam = this.cameras.main;
    let focus;
    if (this.phase === 'return') focus = this.jack.x - 40;
    else if (this.pass && this.pass.t > 0 && this.pass.t < 1) focus = this.ball.x;
    else focus = this.carrier ? this.carrier.x : this.yardX(this.lineOfScrimmage);
    const target = Phaser.Math.Clamp(focus - STAGE.width * 0.42, 0, this.L.width - STAGE.width);
    cam.scrollX = Math.round(cam.scrollX + (target - cam.scrollX) * Math.min(1, dt * 4));
  }

  // ---- loop ----

  update(time, deltaMs) {
    if (this.isPaused) return;
    const dt = Math.min(deltaMs, 50) / 1000;
    const j = this.jack;
    if (!j) return;

    if (this.phase === 'read' && time >= this.readUntil) this.snap();

    // Jack's movement (not during the return, which is automatic)
    if ((this.phase === 'read' || this.phase === 'play') && time >= this.stunUntil) {
      const dx = (this.cursors.left.isDown || this.wasd.left.isDown || this.touch.state.left ? -1 : 0) + (this.cursors.right.isDown || this.wasd.right.isDown || this.touch.state.right ? 1 : 0);
      const dy = (this.cursors.up.isDown || this.wasd.up.isDown || this.touch.state.up ? -1 : 0) + (this.cursors.down.isDown || this.wasd.down.isDown || this.touch.state.down ? 1 : 0);
      // Keys and d-pad: full speed in 8 directions. Joystick: any direction,
      // speed in proportion to how far the stick is pushed.
      let mx = 0;
      let my = 0;
      const n = Math.hypot(dx, dy);
      if (n) {
        mx = dx / n;
        my = dy / n;
      }
      const v = this.touch.vector?.();
      if (v && (v.x || v.y)) {
        mx = v.x;
        my = v.y;
      }
      const moving = mx !== 0 || my !== 0;
      if (moving) {
        j.x += mx * JACK_SPEED * dt;
        j.y += my * JACK_SPEED * dt;
        if (Math.abs(mx) > 0.15) j.flip = mx < 0;
      }
      j.x = Phaser.Math.Clamp(j.x, this.L.endZone + 6, this.L.width - this.L.endZone - 6);
      j.y = Phaser.Math.Clamp(j.y, this.L.fieldTop + 16, this.L.fieldBottom - 2);
      this.animate(j, moving);
    } else if (this.phase === 'return') {
      j.x -= RETURN_SPEED * dt;
      j.y += (this.midY - j.y) * Math.min(1, dt * 2);
      j.flip = true;
      this.animate(j, true);
      if (j.x <= this.L.endZone + 6) this.touchdown();
    } else {
      this.animate(j, false);
    }

    if (this.actionQueued || this.touch.consumeAction()) {
      this.actionQueued = false;
      this.attemptAction();
    }

    if (this.phase === 'play') {
      for (const p of this.players) {
        if (p === j) continue;
        if (p.route) this.moveAlongRoute(p, dt);
        else if (p.mate) this.chase(p, this.carrier, MATE_SPEED, 22, dt);
      }
      if (this.pass) {
        const since = (time - this.playStart) / 1000;
        this.pass.t = Phaser.Math.Clamp((since - this.pass.delay) / this.pass.duration, 0, 1);
        if (since - this.pass.delay >= this.pass.duration) {
          this.ballCarrierHasBall = true;
          this.missed('CAUGHT');
        }
      } else if (this.carrier.x >= this.L.width - this.L.endZone) {
        this.missed('MISSED TACKLE');
      }
    } else if (this.phase === 'return') {
      for (const p of this.players) if (p.chasing) this.chase(p, j, 60, 14, dt);
    }

    this.updateBall();
    this.followCamera(dt);
  }

  chase(p, target, speed, stopAt, dt) {
    const d = Phaser.Math.Distance.Between(p.x, p.y, target.x, target.y);
    const moving = d > stopAt;
    if (moving) {
      p.x += ((target.x - p.x) / d) * speed * dt;
      p.y += ((target.y - p.y) / d) * speed * dt;
      p.flip = target.x < p.x;
    }
    this.animate(p, moving);
  }
}
