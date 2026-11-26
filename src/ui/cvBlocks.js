// Renders cv.json records as DOM. Shared by SummaryCard and the Debrief scene.
// Every string shown comes from the record passed in.

import { el } from './dom.js';
import { formatPeriod } from '../data/cv.js';

const present = (v) => typeof v === 'string' && v.trim().length > 0;

export const roleMetaLine = (role) => [role.rank, role.org, formatPeriod(role)].filter(present).join(' · ');

export function headlineStats(role) {
  if (!role.headlineStats?.length) return null;
  return el(
    'ul',
    { class: 'stats' },
    role.headlineStats.map((s) => el('li', {}, el('strong', {}, s.value), ' ', s.caption)),
  );
}

// state: 'plain' | 'collected' | 'missed'
export function marker(state) {
  if (state === 'collected') return el('span', { class: 'tag tag-collected' }, '✓ Collected');
  if (state === 'missed') return el('span', { class: 'tag tag-missed' }, 'Missed');
  return null;
}

export function qualificationEntry(q, state = 'plain') {
  return el(
    'li',
    { class: `entry ${state}` },
    marker(state),
    el('span', { class: 'entry-title' }, q.title),
    el('span', { class: 'entry-sub' }, q.issuer),
  );
}

export function chipList(entries) {
  // entries: [{ text, state }]
  return el(
    'ul',
    { class: 'chips' },
    entries.map(({ text, state = 'plain' }) =>
      el('li', { class: `chip ${state}` }, state === 'collected' ? '✓ ' : '', text, state === 'missed' ? el('span', { class: 'sr-only' }, ' (missed)') : null),
    ),
  );
}

// SummaryCard item: label + full detail, with a collected/missed marker.
export function itemCard(item, state) {
  const detail =
    item.type === 'quote'
      ? el('blockquote', { class: 'quote' }, el('p', {}, item.detail))
      : el('p', { class: 'item-detail' }, item.detail);
  return el(
    'li',
    { class: `item item-${item.type} ${state}` },
    el('div', { class: 'item-head' }, el('strong', { class: 'item-label' }, item.label), marker(state)),
    detail,
  );
}

// Debrief bullet: the detail only, as it reads on the CV.
export function itemBullet(item) {
  if (item.type === 'quote') return el('li', { class: 'bullet-quote' }, el('blockquote', { class: 'quote' }, el('p', {}, item.detail)));
  return el('li', {}, item.detail);
}

export function section(title, ...children) {
  return el('section', { class: 'section' }, title ? el('h3', { class: 'section-title' }, title) : null, ...children);
}
