import Phaser from 'phaser';
import BaseLevel from './BaseLevel.js';
import { STAGE, UI, IS_TOUCH, REDUCED_MOTION, FONT_HEAD, toHex } from '../config.js';
import { getProfile } from '../data/cv.js';
import { createTouchControls } from '../ui/TouchControls.js';
import { setHint } from '../ui/SkipButton.js';
import { play as sfx } from '../audio.js';

// Level 1 "Pre-season": a sunny side-scroller from a red-brick campus, past a
// gym, to the London skyline. Matches docs/art/background_gameplay.png.
//
// Scenery and layout come from public/assets/gen/ (built by
// scripts/sprites/build.py): three parallax layers plus background.json with
// the solids, pickups, gym door, checkpoints and flag. Pickups are referenced
// by cv.json key only.

const GEN = `${import.meta.env.BASE_URL}assets/gen/`;
const SPEED = 80;
const JUMP = -380; // ~80px high: clears stacked crates and reaches the gym awning
const GRAVITY = 900;
const COYOTE_MS = 90;
const BUFFER_MS = 120;

export default class Background extends BaseLevel {
  constructor() {
    super('background');
  }

  preload() {
    this.load.setPath(GEN);
    this.load.json('bg-layout', 'background.json');
    this.load.image('bg_sky', 'bg_sky.png');
    this.load.image('bg_far', 'bg_far.png');
    this.load.image('bg_mid', 'bg_mid.png');
    for (const t of ['token_trait', 'token_ba', 'token_target', 'token_contract', 'flag']) this.load.image(t, `${t}.png`);
    this.load.spritesheet('jack_casual', 'jack_casual.png', { frameWidth: 24, frameHeight: 32 });
  }

  build() {
    this.layout = this.cache.json.get('bg-layout');
    const L = this.layout;
    this.physics.world.gravity.y = GRAVITY;
    this.physics.world.setBounds(0, -200, L.width, L.height + 400);
    this.cameras.main.setBounds(0, 0, L.width, L.height);
    this.inputLockUntil = 0;

    this.drawScenery();
    this.buildSolids();
    this.buildPickups();
    this.buildPlayer();
    this.buildAnimations();

    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = this.input.keyboard.addKeys({ left: 'A', right: 'D', up: 'W' });
    // Jumps are queued from the keydown event rather than polled, so a very
    // quick tap that goes down and up inside one frame still counts.
    this.jumpQueued = false;
    this.onKeyDown = (e) => {
      if (!e.repeat && (e.code === 'Space' || e.code === 'ArrowUp' || e.code === 'KeyW')) this.jumpQueued = true;
    };
    this.input.keyboard.on('keydown', this.onKeyDown);
    this.events.once('shutdown', () => this.input.keyboard?.off('keydown', this.onKeyDown));
    this.touch = createTouchControls(this, { directions: ['left', 'right'], action: true, actionLabel: 'Jump' });

    this.lastGrounded = 0;
    this.jumpRequestedAt = -Infinity;
    this.checkpoint = { x: L.checkpoints[0] };
    this.reached = new Set([L.checkpoints[0]]);

    this.prompts = [
      { until: 80, text: IS_TOUCH ? '◀ ▶ = MOVE' : '← → = MOVE' },
      { until: 150, text: IS_TOUCH ? '● = JUMP' : 'SPACE = JUMP' },
      { until: 330, text: 'WALK INTO TOKENS' },
    ];
    this.updateHint();
    this.updateHudCount();
    this.followCamera();
  }

  // ---- building ----

  drawScenery() {
    const L = this.layout;
    this.add.image(0, 0, 'bg_sky').setOrigin(0, 0).setScrollFactor(0).setDepth(-30);
    this.add.image(0, 0, 'bg_far').setOrigin(0, 0).setScrollFactor(L.far.factor, 1).setDepth(-20);
    this.add.image(0, 0, 'bg_mid').setOrigin(0, 0).setDepth(-10);
    // Shop signs are lettered here so the pixel font stays consistent with the HUD.
    this.sign(L.decor.campus_sign.x, L.decor.campus_sign.y, 'CAMPUS');
    this.sign(L.decor.gym_sign.x, L.decor.gym_sign.y, 'GYM');
  }

  sign(x, y, text) {
    return this.add.text(x, y, text, { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.paper, resolution: 1 }).setDepth(-9);
  }

  buildSolids() {
    const L = this.layout;
    this.solids = this.physics.add.staticGroup();
    const ground = this.add.rectangle(0, L.ground, L.width, 60).setOrigin(0, 0).setVisible(false);
    this.solids.add(ground);
    for (const s of L.solids) {
      const r = this.add.rectangle(s.x, s.y, s.w, s.h).setOrigin(0, 0).setVisible(false);
      this.solids.add(r);
      if (s.kind === 'awning') r.body.checkCollision.down = false; // jump up through it, land on top
    }

    // Gym door: walking in shows the role card for this section.
    const d = L.door;
    this.door = this.add.zone(d.x + d.w / 2, d.y + d.h / 2, d.w, d.h);
    this.physics.add.existing(this.door, true);
    this.doorUsed = false;
    this.doorMarker = this.add.text(d.x + d.w / 2, d.y - 10, '!', { fontFamily: FONT_HEAD, fontSize: '8px', color: UI.gold_lt, resolution: 1 }).setOrigin(0.5, 1);
    if (!REDUCED_MOTION) this.tweens.add({ targets: this.doorMarker, y: d.y - 14, duration: 500, yoyo: true, repeat: -1, ease: 'Stepped', easeParams: [2] });

    // Finish flag.
    this.add.image(L.flag.x, L.ground, 'flag').setOrigin(0.1, 1).setDepth(-5);
    this.flagZone = this.add.zone(L.flag.x, L.ground - 60, 24, 120);
    this.physics.add.existing(this.flagZone, true);
  }

  buildPickups() {
    this.pickups = this.physics.add.staticGroup();
    for (const p of this.layout.pickups) {
      const img = this.add.image(p.x, p.y, p.icon).setOrigin(0.5, 1);
      img.setData('key', p.key);
      this.pickups.add(img);
      // Generous hitbox: a jump that passes over or just under a token still collects it.
      img.body.setSize(img.width + 8, img.height + 40).setOffset(-4, -28);
      if (!REDUCED_MOTION) {
        this.tweens.add({ targets: img, y: p.y - 2, duration: 700, yoyo: true, repeat: -1, ease: 'Stepped', easeParams: [2] });
      }
    }
  }

  buildPlayer() {
    const L = this.layout;
    const p = this.physics.add.sprite(L.checkpoints[0], L.ground, 'jack_casual', 0).setOrigin(0.5, 1).setDepth(5);
    p.body.setSize(12, 30).setOffset(6, 2);
    p.body.setCollideWorldBounds(true);
    p.body.setMaxVelocity(200, 600);
    this.player = p;
    this.facing = 1;

    this.physics.add.collider(p, this.solids);
    this.physics.add.overlap(p, this.pickups, (_player, img) => this.onPickup(img));
    this.physics.add.overlap(p, this.door, () => this.onDoor());
    this.physics.add.overlap(p, this.flagZone, () => this.onFlag());
  }

  buildAnimations() {
    const a = this.anims;
    if (!a.exists('casual-walk')) {
      a.create({ key: 'casual-walk', frames: a.generateFrameNumbers('jack_casual', { start: 1, end: 4 }), frameRate: 8, repeat: -1 });
      a.create({ key: 'casual-idle', frames: [{ key: 'jack_casual', frame: 0 }], frameRate: 1 });
      a.create({ key: 'casual-jump', frames: [{ key: 'jack_casual', frame: 5 }], frameRate: 1 });
    }
    this.player.play('casual-idle');
  }

  // ---- HUD ----

  updateHudCount() {
    if (!this.hud) return;
    const traits = this.keys.filter((k) => k.startsWith('tagline:'));
    const items = this.keys.filter((k) => !k.startsWith('tagline:'));
    const traitsGot = traits.filter((k) => this.collected.has(k)).length;
    const itemsGot = items.filter((k) => this.collected.has(k)).length;
    this.hud.setCenter('TRAITS');
    this.hud.setStars(traits.length, traitsGot);
    this.hud.setRight(`ITEMS ${itemsGot}/${items.length}`);
  }

  updateHint() {
    const x = this.player.x;
    const prompt = this.prompts.find((p) => x < p.until);
    setHint(prompt ? prompt.text : IS_TOUCH ? null : 'SPACE = JUMP');
  }

  // ---- camera ----

  followCamera() {
    const cam = this.cameras.main;
    cam.scrollX = Phaser.Math.Clamp(Math.round(this.player.x - STAGE.width * 0.4), 0, this.layout.width - STAGE.width);
    cam.scrollY = 0;
  }

  // ---- events ----

  onPickup(img) {
    if (!img.active) return;
    const key = img.getData('key');
    img.destroy();
    this.collect(key, { onClose: () => this.lockInput() });
  }

  onDoor() {
    if (this.doorUsed) return;
    this.doorUsed = true;
    this.doorMarker.destroy();
    sfx('door');
    this.showRoleCard(this.layout.door.role, { eyebrow: 'Role', onClose: () => this.lockInput() });
  }

  onFlag() {
    if (this.flagReached) return;
    this.flagReached = true;
    sfx('flag');
    this.player.body.setVelocity(0, 0);
    this.player.play('casual-idle');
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
      this.player.setPosition(this.checkpoint.x, this.layout.ground);
      this.player.body.reset(this.checkpoint.x, this.layout.ground);
      this.player.body.setEnable(true);
      this.respawning = false;
      this.lockInput(150);
    });
  }

  passCheckpoint(cx) {
    this.reached.add(cx);
    this.checkpoint = { x: cx };
    this.registerCheckpoint();
  }

  // ---- loop ----

  update(time) {
    if (this.isPaused || this.respawning) return;

    const body = this.player.body;
    const locked = time < this.inputLockUntil;
    const left = !locked && (this.cursors.left.isDown || this.wasd.left.isDown || this.touch.state.left);
    const right = !locked && (this.cursors.right.isDown || this.wasd.right.isDown || this.touch.state.right);
    const jumpPressed = this.jumpQueued || this.touch.consumeAction();
    this.jumpQueued = false;

    if (left && !right) {
      body.setVelocityX(-SPEED);
      this.facing = -1;
    } else if (right && !left) {
      body.setVelocityX(SPEED);
      this.facing = 1;
    } else {
      body.setVelocityX(0);
    }
    this.player.setFlipX(this.facing < 0);

    const grounded = body.blocked.down || body.touching.down;
    if (grounded) this.lastGrounded = time;
    if (jumpPressed && !locked) this.jumpRequestedAt = time;
    const canJump = time - this.lastGrounded <= COYOTE_MS;
    if (canJump && time - this.jumpRequestedAt <= BUFFER_MS) {
      body.setVelocityY(JUMP);
      this.jumpRequestedAt = -Infinity;
      this.lastGrounded = -Infinity;
      sfx('jump');
    }

    const anim = !grounded ? 'casual-jump' : body.velocity.x !== 0 ? 'casual-walk' : 'casual-idle';
    if (this.player.anims.currentAnim?.key !== anim) this.player.play(anim, true);

    for (const cx of this.layout.checkpoints) {
      if (!this.reached.has(cx) && this.player.x >= cx && grounded) this.passCheckpoint(cx);
    }
    if (this.player.y > this.layout.height + 100) this.fall();

    this.updateHint();
    this.followCamera();
  }
}
