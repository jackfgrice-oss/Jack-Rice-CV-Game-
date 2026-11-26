import Phaser from 'phaser';
import BaseLevel from './BaseLevel.js';
import { PALETTE, FONT_FAMILY, IS_TOUCH, REDUCED_MOTION, toHex } from '../config.js';
import { getProfile } from '../data/cv.js';
import { createTouchControls } from '../ui/TouchControls.js';

// Level 1 "Pre-season": a side-scrolling platformer that doubles as the controls
// tutorial. Campus, then gym, then the London skyline. Placeholder shapes only.
//
// Layout is in world units. The camera zooms so that roughly 480×360 units are
// visible on a phone in portrait and 640×360 on a laptop.

const DH = 360; // design height
const FLOOR = 320; // y of the ground surface
const WORLD_W = 4200;
const SPEED = 220;
const JUMP = -600; // ~128 world px high; platforms sit 88 px above the ground
const GRAVITY = 1400;
const COYOTE_MS = 90;
const BUFFER_MS = 120;
const FALL_Y = FLOOR + 160;

const ZONES = [
  { id: 'campus', name: 'Campus', from: 0, to: 1400, sky: '#1b3a55', ground: '#2d5c3b', deco: '#27506f' },
  { id: 'gym', name: 'Gym', from: 1400, to: 2800, sky: '#2b2333', ground: '#4b3b31', deco: '#463a52' },
  { id: 'city', name: 'City', from: 2800, to: 4200, sky: '#0f1c2e', ground: '#3b4b5c', deco: '#1d2f45' },
];

// Solid ground, as [from, to]. The spaces between are the pits.
const GROUND = [
  [0, 760],
  [860, 1380],
  [1480, 1900],
  [2000, 2500],
  [2620, 3100],
  [3220, 3700],
  [3800, WORLD_W],
];

// Floating platforms: x centre, top y, width.
const PLATFORMS = [
  { x: 1150, top: 232, w: 140 },
  { x: 1720, top: 232, w: 140 },
  { x: 2300, top: 232, w: 140 },
  { x: 3450, top: 232, w: 140 },
];

// Where each collectable sits. Keys match getLevelKeys('background').
const PICKUPS = [
  { key: 'tagline:0', x: 400, y: FLOOR - 24 },
  { key: 'qual:ba', x: 1150, y: 232 - 24 },
  { key: 'item:dw-targets', x: 1720, y: 232 - 24 },
  { key: 'tagline:1', x: 2100, y: FLOOR - 24 },
  { key: 'item:dw-partnerships', x: 2300, y: 232 - 24 },
  { key: 'tagline:2', x: 3450, y: 232 - 24 },
];

const ROLE_DOOR = { roleId: 'dw-sales', x: 1510 };
const FLAG_X = 4120;
const CHECKPOINTS = [60, 1500, 2640];

export default class Background extends BaseLevel {
  constructor() {
    super('background');
  }

  build() {
    this.physics.world.gravity.y = GRAVITY;
    this.physics.world.setBounds(0, -800, WORLD_W, 2000);
    this.scaledTexts = [];
    this.inputLockUntil = 0;

    this.drawBackdrop();
    this.buildGround();
    this.buildPickups();
    this.buildPlayer();
    this.buildPrompts();
    this.updateHint();

    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = this.input.keyboard.addKeys({ left: 'A', right: 'D', up: 'W' });
    this.touch = createTouchControls(this, { directions: ['left', 'right'], action: true, actionLabel: 'Jump' });

    this.lastGrounded = 0;
    this.jumpRequestedAt = -Infinity;
    this.checkpoint = { x: CHECKPOINTS[0] };
    this.reached = new Set([CHECKPOINTS[0]]);

    this.applyZoom();
    this.scale.on('resize', this.onResize, this);
    this.events.once('shutdown', () => this.scale.off('resize', this.onResize, this));

    // Exposed for automated play-testing.
    this.layout = { ground: GROUND, platforms: PLATFORMS, pickups: PICKUPS, flagX: FLAG_X, checkpoints: CHECKPOINTS, floor: FLOOR };
  }

  // ---- building ----

  drawBackdrop() {
    for (const z of ZONES) {
      this.add.rectangle(z.from, -800, z.to - z.from, 2000, toHex(z.sky)).setOrigin(0, 0).setDepth(-20);
    }
    // Silhouettes: buildings on campus, racks in the gym, towers in the city.
    const seed = (n) => ((Math.sin(n * 12.9898) * 43758.5453) % 1 + 1) % 1;
    ZONES.forEach((z, zi) => {
      const count = 9;
      for (let i = 0; i < count; i++) {
        const x = z.from + 80 + (i * (z.to - z.from)) / count;
        let w;
        let h;
        if (z.id === 'campus') {
          w = 90 + seed(zi * 50 + i) * 60;
          h = 70 + seed(zi * 70 + i) * 50;
        } else if (z.id === 'gym') {
          w = 14 + seed(zi * 50 + i) * 10;
          h = 110 + seed(zi * 70 + i) * 40;
        } else {
          w = 40 + seed(zi * 50 + i) * 50;
          h = 120 + seed(zi * 70 + i) * 150;
        }
        this.add.rectangle(x, FLOOR, w, h, toHex(z.deco)).setOrigin(0, 1).setDepth(-10);
        if (z.id === 'gym') this.add.rectangle(x - 30, FLOOR - h, 60 + w, 6, toHex(z.deco)).setOrigin(0, 0).setDepth(-10);
      }
    });

    // Zone names, large and faint.
    for (const z of ZONES) {
      this.worldText((z.from + z.to) / 2, 110, z.name, { fontSize: '40px', fontStyle: 'bold', color: PALETTE.text }).setAlpha(0.22).setDepth(-5);
    }
  }

  buildGround() {
    this.solids = [];
    const addSolid = (x, y, w, h, color) => {
      const r = this.add.rectangle(x, y, w, h, color).setOrigin(0, 0);
      this.physics.add.existing(r, true);
      this.solids.push(r);
      return r;
    };
    const zoneAt = (x) => ZONES.find((z) => x >= z.from && x < z.to) || ZONES[ZONES.length - 1];
    for (const [from, to] of GROUND) {
      // Split a segment at zone boundaries so each piece takes its zone's colour.
      let x = from;
      while (x < to) {
        const z = zoneAt(x);
        const end = Math.min(to, z.to);
        addSolid(x, FLOOR, end - x, 60, toHex(z.ground));
        this.add.rectangle(x, FLOOR + 60, end - x, 1200, toHex(PALETTE.bg)).setOrigin(0, 0).setDepth(-1);
        x = end;
      }
    }
    for (const p of PLATFORMS) {
      addSolid(p.x - p.w / 2, p.top, p.w, 18, toHex(zoneAt(p.x).ground));
    }

    // Checkpoint posts (the first is the start, left unmarked).
    this.posts = new Map();
    for (const cx of CHECKPOINTS.slice(1)) {
      const post = this.add.rectangle(cx, FLOOR, 6, 70, toHex(PALETTE.locked)).setOrigin(0.5, 1);
      const pennant = this.add.triangle(cx + 3, FLOOR - 70, 0, 0, 34, 10, 0, 20, toHex(PALETTE.locked)).setOrigin(0, 0);
      this.posts.set(cx, { post, pennant });
    }

    // End flag.
    this.add.rectangle(FLAG_X, FLOOR, 8, 120, toHex(PALETTE.text)).setOrigin(0.5, 1);
    this.add.triangle(FLAG_X + 4, FLOOR - 120, 0, 0, 56, 16, 0, 32, toHex(PALETTE.accent)).setOrigin(0, 0);
    this.flagZone = this.add.zone(FLAG_X, FLOOR - 60, 24, 120);
    this.physics.add.existing(this.flagZone, true);

    // Role door: walking through it shows the role card for the gym section.
    const door = this.add.rectangle(ROLE_DOOR.x, FLOOR, 40, 70, toHex(PALETTE.panelEdge)).setOrigin(0.5, 1);
    door.setStrokeStyle(3, toHex(PALETTE.accent));
    this.door = door;
    this.physics.add.existing(door, true);
    this.doorUsed = false;
  }

  buildPickups() {
    this.pickups = [];
    for (const p of PICKUPS) {
      const star = this.add.star(p.x, p.y, 5, 8, 16, toHex(PALETTE.accent));
      star.setStrokeStyle(2, toHex(PALETTE.accentText));
      star.setData('key', p.key);
      this.physics.add.existing(star, true);
      this.pickups.push(star);
      if (!REDUCED_MOTION) {
        this.tweens.add({ targets: star, y: p.y - 6, duration: 900, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
      }
    }
  }

  buildPlayer() {
    const p = this.add.rectangle(CHECKPOINTS[0], FLOOR - 20, 28, 40, toHex(PALETTE.accent)).setDepth(5);
    this.eye = this.add.circle(0, 0, 3, toHex(PALETTE.accentText)).setDepth(6);
    this.physics.add.existing(p);
    p.body.setCollideWorldBounds(true);
    p.body.setMaxVelocity(400, 1200);
    this.player = p;
    this.facing = 1;

    this.physics.add.collider(p, this.solids);
    this.physics.add.overlap(p, this.pickups, (_player, star) => this.onPickup(star));
    this.physics.add.overlap(p, this.door, () => this.onDoor());
    this.physics.add.overlap(p, this.flagZone, () => this.onFlag());
  }

  // Tutorial prompts, shown one at a time in the HUD during the first stretch.
  buildPrompts() {
    const move = IS_TOUCH ? 'Hold ◀ or ▶ to move' : '← → or A D to move';
    const jump = IS_TOUCH ? 'Tap ● to jump the gap' : 'Space to jump the gap';
    const collect = 'Walk into a star to collect it';
    this.prompts = [
      { until: 300, text: move },
      { until: 600, text: collect },
      { until: 900, text: jump },
    ];
  }

  updateHint() {
    const x = this.player.x;
    const prompt = this.prompts.find((p) => x < p.until);
    this.hud.setHint(prompt ? prompt.text : null);
  }

  // Text in world space, kept at a readable on-screen size whatever the zoom.
  worldText(x, y, value, style = {}) {
    const t = this.add
      .text(x, y, value, {
        fontFamily: FONT_FAMILY,
        fontSize: '18px',
        color: PALETTE.text,
        align: 'center',
        resolution: Math.min(window.devicePixelRatio || 1, 3),
        ...style,
      })
      .setOrigin(0.5, 1);
    this.scaledTexts.push(t);
    return t;
  }

  // ---- camera ----

  applyZoom() {
    const W = this.scale.width;
    const H = this.scale.height;
    const zoom = Phaser.Math.Clamp(Math.min(W / 480, H / DH), 0.6, 2.5);
    this.zoom = zoom;
    this.cameras.main.setZoom(zoom);
    for (const t of this.scaledTexts) t.setScale(1 / zoom); // constant on-screen size
    this.followCamera();
  }

  onResize(gameSize) {
    this.cameras.resize(gameSize.width, gameSize.height);
    this.applyZoom();
  }

  followCamera() {
    const cam = this.cameras.main;
    const visW = cam.width / this.zoom;
    const visH = cam.height / this.zoom;
    const cx = Phaser.Math.Clamp(this.player.x, visW / 2, WORLD_W - visW / 2);
    // Keep the ground about 72% of the way down the screen at any zoom.
    const cy = FLOOR - 0.22 * visH;
    cam.centerOn(cx, cy);
  }

  // ---- events ----

  onPickup(star) {
    if (!star.active) return;
    const key = star.getData('key');
    star.destroy();
    this.collect(key, { onClose: () => this.lockInput() });
  }

  onDoor() {
    if (this.doorUsed) return;
    this.doorUsed = true;
    this.door.setFillStyle(toHex(PALETTE.accent));
    this.showRoleCard(ROLE_DOOR.roleId, { eyebrow: 'Role', onClose: () => this.lockInput() });
  }

  onFlag() {
    if (this.flagReached) return;
    this.flagReached = true;
    this.player.body.setVelocity(0, 0);
    this.openCard({
      eyebrow: 'Level complete',
      title: 'Profile',
      body: getProfile(),
      onClose: () => this.finish(),
    });
  }

  lockInput(ms = 120) {
    this.inputLockUntil = this.time.now + ms;
  }

  fall() {
    if (this.respawning) return;
    this.respawning = true;
    this.registerFail();
    this.player.body.setVelocity(0, 0);
    this.player.body.setEnable(false);
    this.respawnTransition(() => {
      this.player.setPosition(this.checkpoint.x, FLOOR - 20);
      this.player.body.reset(this.checkpoint.x, FLOOR - 20);
      this.player.body.setEnable(true);
      this.respawning = false;
      this.lockInput(150);
    });
  }

  passCheckpoint(cx) {
    this.reached.add(cx);
    this.checkpoint = { x: cx };
    this.registerCheckpoint();
    const marker = this.posts.get(cx);
    if (marker) {
      marker.post.setFillStyle(toHex(PALETTE.text));
      marker.pennant.setFillStyle(toHex(PALETTE.accent));
    }
  }

  // ---- loop ----

  update(time) {
    this.eye.setPosition(this.player.x + this.facing * 7, this.player.y - 10);
    if (this.isPaused || this.respawning) return;

    const body = this.player.body;
    const locked = time < this.inputLockUntil;
    const left = !locked && (this.cursors.left.isDown || this.wasd.left.isDown || this.touch.state.left);
    const right = !locked && (this.cursors.right.isDown || this.wasd.right.isDown || this.touch.state.right);
    const jumpPressed =
      Phaser.Input.Keyboard.JustDown(this.cursors.space) ||
      Phaser.Input.Keyboard.JustDown(this.cursors.up) ||
      Phaser.Input.Keyboard.JustDown(this.wasd.up) ||
      this.touch.consumeAction();

    if (left && !right) {
      body.setVelocityX(-SPEED);
      this.facing = -1;
    } else if (right && !left) {
      body.setVelocityX(SPEED);
      this.facing = 1;
    } else {
      body.setVelocityX(0);
    }

    const grounded = body.blocked.down || body.touching.down;
    if (grounded) this.lastGrounded = time;
    if (jumpPressed && !locked) this.jumpRequestedAt = time;
    const canJump = time - this.lastGrounded <= COYOTE_MS;
    if (canJump && time - this.jumpRequestedAt <= BUFFER_MS) {
      body.setVelocityY(JUMP);
      this.jumpRequestedAt = -Infinity;
      this.lastGrounded = -Infinity;
    }
    for (const cx of CHECKPOINTS) {
      if (!this.reached.has(cx) && this.player.x >= cx && grounded) this.passCheckpoint(cx);
    }

    if (this.player.y > FALL_Y) this.fall();

    this.updateHint();
    this.followCamera();
  }
}
