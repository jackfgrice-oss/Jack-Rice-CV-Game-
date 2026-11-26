// Level progress, saved to localStorage when it is available.
// Every storage call is wrapped: private browsing, blocked storage or a full
// quota fall back to in-memory progress and the game carries on.

import { STORAGE_KEY, LEVEL_DESIGN } from '../config.js';

const ORDER = LEVEL_DESIGN.map((d) => d.id);
const empty = () => ({ completed: [], playedThrough: false });

let state = empty();

function read() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return empty();
    const parsed = JSON.parse(raw);
    return {
      completed: Array.isArray(parsed.completed) ? parsed.completed.filter((id) => ORDER.includes(id)) : [],
      playedThrough: parsed.playedThrough === true,
    };
  } catch {
    return empty();
  }
}

function write() {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Storage unavailable: keep progress in memory for this visit.
  }
}

export function loadProgress() {
  state = read();
  return state;
}

export function resetProgress() {
  state = empty();
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // ignore
  }
}

export const isComplete = (levelId) => state.completed.includes(levelId);

export function isUnlocked(levelId) {
  const i = ORDER.indexOf(levelId);
  if (i <= 0) return i === 0;
  return state.playedThrough || isComplete(ORDER[i - 1]);
}

export function completeLevel(levelId) {
  if (!isComplete(levelId)) state.completed.push(levelId);
  if (ORDER.every(isComplete)) state.playedThrough = true;
  write();
}

export const completedCount = () => ORDER.filter(isComplete).length;
