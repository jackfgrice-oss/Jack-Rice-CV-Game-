// Single entry point for CV data. Scenes never import cv.json directly:
// they call these helpers, so no CV text ends up in scene files.

import cvData from '../../content/cv.json' with { type: 'json' };
import { LEVEL_DESIGN, KITS } from '../config.js';
import { validateCv } from './validate.js';

export const cv = cvData;
export const validation = validateCv(cvData, LEVEL_DESIGN, { kitCodes: Object.keys(KITS) });

const byId = new Map();
for (const q of cv.qualifications || []) byId.set(q.id, { kind: 'qualification', value: q });
for (const r of cv.roles || []) {
  byId.set(r.id, { kind: 'role', value: r });
  for (const it of r.items || []) byId.set(it.id, { kind: 'item', value: it, roleId: r.id });
}

const pick = (id, kind) => {
  const hit = byId.get(id);
  if (!hit || hit.kind !== kind) throw new Error(`cv.json: no ${kind} with id "${id}"`);
  return hit.value;
};

export const getMeta = () => cv.meta;
export const getProfile = () => cv.profile;
export const getSkills = () => cv.skills;
export const getQualifications = () => cv.qualifications;
export const getRoles = () => cv.roles;
export const getLevels = () => cv.levels;

export const getQualification = (id) => pick(id, 'qualification');
export const getRole = (id) => pick(id, 'role');
export const getItem = (id) => pick(id, 'item');
// An item for the Mission Operations page, from the CV or from
// missionOps.items, with the role it sits under (null if none).
export const getEvidenceItem = (id) => {
  const extra = (cv.missionOps?.items || []).find((it) => it.id === id);
  if (extra) return { item: extra, role: extra.roleId ? getRole(extra.roleId) : null };
  const item = pick(id, 'item');
  return { item, role: getRole(byId.get(id).roleId) };
};
// The Mission Operations page content, or null when cv.json has none.
export const getMissionOps = () => cv.missionOps ?? null;
export const getLevel = (id) => {
  const level = cv.levels.find((l) => l.id === id);
  if (!level) throw new Error(`cv.json: no level with id "${id}"`);
  return level;
};

export const getTopLevelRoles = () => cv.roles.filter((r) => r.parentId === undefined);
export const getChildRoles = (parentId) => cv.roles.filter((r) => r.parentId === parentId);

export const getDesign = (levelId) => {
  const d = LEVEL_DESIGN.find((x) => x.id === levelId);
  if (!d) throw new Error(`config: no level design for "${levelId}"`);
  return d;
};

// Everything a level shows on its SummaryCard, in display order.
// `key` values are what gameplay records as collected.
export function getLevelContent(levelId) {
  const level = getLevel(levelId);
  const design = getDesign(levelId);
  const inc = new Set(design.includes || []);
  return {
    level,
    design,
    profile: inc.has('profile') ? cv.profile : null,
    tagline: inc.has('tagline')
      ? cv.meta.tagline.map((text, i) => ({ key: `tagline:${i}`, text }))
      : [],
    qualifications: level.qualifications.map((id) => ({ key: `qual:${id}`, ...getQualification(id) })),
    skills: inc.has('skills') ? cv.skills.map((text, i) => ({ key: `skill:${i}`, text })) : [],
    roles: level.roles.map((id) => {
      const role = getRole(id);
      return { ...role, items: role.items.map((it) => ({ key: `item:${it.id}`, ...it })) };
    }),
  };
}

// Every collectable key in a level, in display order.
export function getLevelKeys(levelId) {
  const c = getLevelContent(levelId);
  return [
    ...c.tagline.map((t) => t.key),
    ...c.qualifications.map((q) => q.key),
    ...c.skills.map((s) => s.key),
    ...c.roles.flatMap((r) => r.items.map((it) => it.key)),
  ];
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const formatYm = (ym) => {
  const [y, mo] = ym.split('-').map(Number);
  return `${MONTHS[mo - 1]} ${y}`;
};

// "2021-01" / "2026-09" -> "Jan 2021 – Sep 2026"; a null end -> "Present".
export const formatPeriod = (role) =>
  `${formatYm(role.start)} – ${role.end ? formatYm(role.end) : 'Present'}`;

export const formatStat = (stat) => `${stat.prefix ?? ''}${stat.to}${stat.unit ?? ''}`;
