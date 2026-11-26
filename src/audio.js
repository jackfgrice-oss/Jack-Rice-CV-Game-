// Sound effects synthesised with WebAudio: no audio files, nothing to licence.
// Muted by default (CLAUDE.md); the toggle in the stage UI unmutes, and the
// choice is remembered in localStorage when that is available.

const KEY = 'jrcv:audio:v1';
let ctx = null;
let master = null;
let muted = true;
let rainNode = null;
const listeners = new Set();

try {
  muted = window.localStorage.getItem(KEY) !== 'on';
} catch {
  muted = true;
}

function ensure() {
  if (ctx) return ctx;
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return null;
  ctx = new AC();
  master = ctx.createGain();
  master.gain.value = 0.35;
  master.connect(ctx.destination);
  return ctx;
}

export const isMuted = () => muted;

export function setMuted(m) {
  muted = m;
  try {
    window.localStorage.setItem(KEY, m ? 'off' : 'on');
  } catch {
    // ignore
  }
  if (!m) ensure()?.resume?.();
  if (m) stopRain();
  listeners.forEach((fn) => fn(m));
}

// Returns an unsubscribe function: scenes must call it on shutdown, or a
// listener from a level you left can restart its ambience elsewhere.
export function onMuteChange(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export const isRaining = () => rainNode !== null;

// One short tone. type: oscillator type; f0->f1 glide over `dur` seconds.
function tone({ type = 'square', f0 = 440, f1 = f0, dur = 0.08, vol = 0.5, at = 0 }) {
  const c = ensure();
  if (!c || muted) return;
  const t = c.currentTime + at;
  const o = c.createOscillator();
  const g = c.createGain();
  o.type = type;
  o.frequency.setValueAtTime(f0, t);
  if (f1 !== f0) o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur);
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(vol, t + 0.005);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(master);
  o.start(t);
  o.stop(t + dur + 0.02);
}

function noise({ dur = 0.15, vol = 0.3, at = 0, lowpass = 1200 }) {
  const c = ensure();
  if (!c || muted) return;
  const t = c.currentTime + at;
  const len = Math.floor(c.sampleRate * dur);
  const buf = c.createBuffer(1, len, c.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len);
  const src = c.createBufferSource();
  src.buffer = buf;
  const f = c.createBiquadFilter();
  f.type = 'lowpass';
  f.frequency.value = lowpass;
  const g = c.createGain();
  g.gain.value = vol;
  src.connect(f).connect(g).connect(master);
  src.start(t);
}

const SFX = {
  select: () => tone({ f0: 660, dur: 0.05, vol: 0.25 }),
  start: () => {
    tone({ f0: 523, dur: 0.07 });
    tone({ f0: 784, dur: 0.1, at: 0.07 });
  },
  jump: () => tone({ f0: 300, f1: 720, dur: 0.12, vol: 0.35 }),
  land: () => noise({ dur: 0.05, vol: 0.15, lowpass: 600 }),
  collect: () => {
    tone({ f0: 880, dur: 0.06 });
    tone({ f0: 1320, dur: 0.1, at: 0.06 });
  },
  card: () => tone({ type: 'triangle', f0: 520, f1: 780, dur: 0.1, vol: 0.3 }),
  close: () => tone({ type: 'triangle', f0: 600, f1: 420, dur: 0.07, vol: 0.25 }),
  door: () => tone({ type: 'triangle', f0: 240, f1: 320, dur: 0.15, vol: 0.3 }),
  flag: () => {
    [523, 659, 784, 1047].forEach((f, i) => tone({ f0: f, dur: 0.12, at: i * 0.1 }));
  },
  grid: () => {
    // boots over the bars of a cattle grid: a short metallic rattle
    for (let i = 0; i < 4; i++) tone({ type: 'square', f0: 190 + (i % 2) * 40, f1: 150, dur: 0.035, vol: 0.16, at: i * 0.075 });
  },
  whistle: () => tone({ type: 'sine', f0: 1800, f1: 1750, dur: 0.35, vol: 0.3 }),
  tackle: () => noise({ dur: 0.18, vol: 0.5, lowpass: 400 }),
  whiff: () => noise({ dur: 0.08, vol: 0.15, lowpass: 2000 }),
  intercept: () => {
    tone({ f0: 660, dur: 0.08 });
    tone({ f0: 990, dur: 0.14, at: 0.08 });
  },
  touchdown: () => {
    [523, 659, 784, 659, 1047].forEach((f, i) => tone({ f0: f, dur: 0.14, at: i * 0.11 }));
  },
  blip: () => tone({ f0: 740, dur: 0.05, vol: 0.3 }),
  tick: () => tone({ type: 'sine', f0: 1000, dur: 0.03, vol: 0.2 }),
  good: () => tone({ f0: 900, f1: 1200, dur: 0.08, vol: 0.3 }),
  bad: () => tone({ type: 'sawtooth', f0: 200, f1: 140, dur: 0.15, vol: 0.25 }),
  note: () => tone({ type: 'triangle', f0: 500, f1: 640, dur: 0.06, vol: 0.3 }),
  blocker: () => tone({ type: 'sawtooth', f0: 220, dur: 0.12, vol: 0.25 }),
  badge: () => {
    tone({ f0: 784, dur: 0.07 });
    tone({ f0: 1175, dur: 0.12, at: 0.07 });
  },
};

export function play(name) {
  const fn = SFX[name];
  if (fn) fn();
}

// Rain ambience: filtered noise loop, used by the Military level. `fade` is
// seconds to ramp up from silence.
export function startRain(level = 0.12, fade = 0) {
  const c = ensure();
  if (!c || muted || rainNode) return;
  const len = c.sampleRate * 2;
  const buf = c.createBuffer(1, len, c.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
  const src = c.createBufferSource();
  src.buffer = buf;
  src.loop = true;
  const f = c.createBiquadFilter();
  f.type = 'bandpass';
  f.frequency.value = 900;
  f.Q.value = 0.4;
  const g = c.createGain();
  if (fade > 0) {
    g.gain.setValueAtTime(0, c.currentTime);
    g.gain.linearRampToValueAtTime(level, c.currentTime + fade);
  } else {
    g.gain.value = level;
  }
  src.connect(f).connect(g).connect(master);
  src.start();
  rainNode = { src, g };
}

export function stopRain() {
  if (!rainNode) return;
  try {
    rainNode.src.stop();
  } catch {
    // ignore
  }
  rainNode = null;
}
