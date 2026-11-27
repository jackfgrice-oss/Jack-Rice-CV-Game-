// Validates cv.json against the structure in CLAUDE.md and against the ids the
// level design depends on. Pure function with no Phaser or DOM, so the same code
// runs in the browser (Boot scene) and in Node (prebuild).

const ITEM_TYPES = ['responsibility', 'achievement', 'quote'];
const YM = /^\d{4}-(0[1-9]|1[0-2])$/;

const isStr = (v) => typeof v === 'string';
const isNonEmpty = (v) => isStr(v) && v.trim().length > 0;
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);

export function validateCv(cv, design = [], { kitCodes = null } = {}) {
  const errors = [];
  const warnings = [];
  const err = (msg) => errors.push(msg);
  const warn = (msg) => warnings.push(msg);

  if (!cv || typeof cv !== 'object') {
    err('cv.json did not load as an object');
    return { errors, warnings };
  }

  for (const key of ['meta', 'profile', 'qualifications', 'skills', 'roles', 'levels']) {
    if (!(key in cv)) err(`missing top-level key "${key}"`);
  }
  if (errors.length) return { errors, warnings };

  // meta
  const m = cv.meta || {};
  if (!isNonEmpty(m.name)) err('meta.name must be a non-empty string');
  if (!Array.isArray(m.tagline) || !m.tagline.every(isNonEmpty)) {
    err('meta.tagline must be an array of non-empty strings');
  } else if (m.tagline.length !== 3) {
    warn(`meta.tagline has ${m.tagline.length} traits; the Background level expects 3`);
  }
  if (m.location !== undefined && !isStr(m.location)) err('meta.location must be a string');
  if (!m.contact || typeof m.contact !== 'object') {
    err('meta.contact is missing');
  } else {
    if (!isNonEmpty(m.contact.email)) err('meta.contact.email must be a non-empty string');
    if (!isNonEmpty(m.contact.linkedin) || !m.contact.linkedin.startsWith('https://')) {
      err('meta.contact.linkedin must be an https:// URL');
    }
  }
  if (!isNonEmpty(m.cvPdf)) err('meta.cvPdf must be a non-empty path');

  // profile
  if (!isNonEmpty(cv.profile)) err('profile must be a non-empty string');

  // global id registry: id -> kind
  const ids = new Map();
  const register = (id, kind, where) => {
    if (!isNonEmpty(id)) {
      err(`${where}: missing id`);
      return;
    }
    if (ids.has(id)) err(`duplicate id "${id}" (${where} and ${ids.get(id).where})`);
    else ids.set(id, { kind, where });
  };

  // qualifications
  if (!Array.isArray(cv.qualifications)) err('qualifications must be an array');
  else
    cv.qualifications.forEach((q, i) => {
      const where = `qualifications[${i}]`;
      register(q.id, 'qualification', where);
      if (!isNonEmpty(q.title)) err(`${where} (${q.id}): title must be a non-empty string`);
      if (!isNonEmpty(q.issuer)) err(`${where} (${q.id}): issuer must be a non-empty string`);
    });

  // skills
  if (!Array.isArray(cv.skills) || !cv.skills.every(isNonEmpty)) {
    err('skills must be an array of non-empty strings');
  } else if (new Set(cv.skills).size !== cv.skills.length) {
    err('skills contains duplicates');
  }

  // roles
  const roleById = new Map();
  const itemRole = new Map(); // item id -> role id
  if (!Array.isArray(cv.roles)) err('roles must be an array');
  else {
    cv.roles.forEach((r, i) => {
      const where = `roles[${i}]`;
      register(r.id, 'role', where);
      roleById.set(r.id, r);
      if (!isNonEmpty(r.title)) err(`${where} (${r.id}): title must be a non-empty string`);
      if (!isStr(r.org)) err(`${where} (${r.id}): org must be a string (may be empty)`);
      if (!YM.test(r.start)) err(`${where} (${r.id}): start must be YYYY-MM`);
      if (r.end !== null && r.end !== undefined) {
        if (!YM.test(r.end)) err(`${where} (${r.id}): end must be YYYY-MM or null`);
        else if (YM.test(r.start) && r.end < r.start) err(`${where} (${r.id}): end is before start`);
      }
      if (r.description !== undefined && !isNonEmpty(r.description)) {
        err(`${where} (${r.id}): description must be a non-empty string when present`);
      }
      if (r.rank !== undefined && !isNonEmpty(r.rank)) {
        err(`${where} (${r.id}): rank must be a non-empty string when present`);
      }
      if (r.headlineStats !== undefined) {
        if (!Array.isArray(r.headlineStats)) err(`${where} (${r.id}): headlineStats must be an array`);
        else
          r.headlineStats.forEach((s, j) => {
            if (!isNonEmpty(s.value) || !isNonEmpty(s.caption)) {
              err(`${where} (${r.id}): headlineStats[${j}] needs value and caption strings`);
            }
          });
      }
      if (!Array.isArray(r.items)) {
        err(`${where} (${r.id}): items must be an array`);
        return;
      }
      r.items.forEach((it, j) => {
        const iw = `${where}.items[${j}]`;
        register(it.id, 'item', iw);
        itemRole.set(it.id, r.id);
        if (!ITEM_TYPES.includes(it.type)) {
          err(`${iw} (${it.id}): type must be one of ${ITEM_TYPES.join(', ')}`);
        }
        if (!isNonEmpty(it.label)) err(`${iw} (${it.id}): label must be a non-empty string`);
        if (!isNonEmpty(it.detail)) err(`${iw} (${it.id}): detail must be a non-empty string`);
        if (it.caps !== undefined) {
          if (!Array.isArray(it.caps) || !it.caps.length) err(`${iw} (${it.id}): caps must be a non-empty array`);
          else
            it.caps.forEach((c, k) => {
              if (!isNonEmpty(c.opponent) || !/^[A-Z]{3}$/.test(c.code || '')) err(`${iw} (${it.id}): caps[${k}] needs opponent and a 3-letter code`);
              else if (kitCodes && !kitCodes.includes(c.code)) err(`${iw} (${it.id}): caps[${k}] code "${c.code}" has no kit in art-spec.json`);
              if (c.date !== undefined && !YM.test(c.date)) err(`${iw} (${it.id}): caps[${k}].date must be YYYY-MM`);
            });
          if (it.stat && isNum(it.stat.to) && Array.isArray(it.caps) && it.caps.length !== it.stat.to) {
            err(`${iw} (${it.id}): stat.to (${it.stat.to}) does not match the number of caps (${it.caps.length})`);
          }
        }
        if (it.stat !== undefined) {
          const s = it.stat;
          if (!isNum(s.to)) err(`${iw} (${it.id}): stat.to must be a number`);
          if (s.from !== undefined && !isNum(s.from)) err(`${iw} (${it.id}): stat.from must be a number`);
          if (isNum(s.to) && (s.from ?? 0) === s.to) err(`${iw} (${it.id}): stat.from equals stat.to`);
          if (s.prefix !== undefined && !isStr(s.prefix)) err(`${iw} (${it.id}): stat.prefix must be a string`);
          if (s.unit !== undefined && !isStr(s.unit)) err(`${iw} (${it.id}): stat.unit must be a string`);
          if (!isNonEmpty(s.caption)) err(`${iw} (${it.id}): stat.caption must be a non-empty string`);
        }
      });
    });

    cv.roles.forEach((r) => {
      if (r.parentId === undefined) return;
      const parent = roleById.get(r.parentId);
      if (!parent) err(`role "${r.id}": parentId "${r.parentId}" does not exist`);
      else if (parent.parentId !== undefined) err(`role "${r.id}": parent "${r.parentId}" is itself a project role`);
    });

    // newest first (by start date)
    for (let i = 1; i < cv.roles.length; i++) {
      const a = cv.roles[i - 1];
      const b = cv.roles[i];
      if (YM.test(a.start) && YM.test(b.start) && b.start > a.start) {
        warn(`roles are not newest first: "${b.id}" starts after "${a.id}"`);
      }
    }
  }

  // levels
  const levelById = new Map();
  if (!Array.isArray(cv.levels)) err('levels must be an array');
  else
    cv.levels.forEach((l, i) => {
      const where = `levels[${i}]`;
      if (!isNonEmpty(l.id)) err(`${where}: missing id`);
      else if (levelById.has(l.id)) err(`${where}: duplicate level id "${l.id}"`);
      levelById.set(l.id, l);
      if (!isNonEmpty(l.title)) err(`${where} (${l.id}): title must be a non-empty string`);
      for (const [field, kind] of [['qualifications', 'qualification'], ['roles', 'role']]) {
        if (!Array.isArray(l[field])) {
          err(`${where} (${l.id}): ${field} must be an array`);
          continue;
        }
        l[field].forEach((id) => {
          const hit = ids.get(id);
          if (!hit) err(`level "${l.id}": ${kind} "${id}" does not exist`);
          else if (hit.kind !== kind) err(`level "${l.id}": "${id}" is a ${hit.kind}, not a ${kind}`);
        });
      }
    });

  // levels[].epics: every skill in exactly one epic, each epic a project role of that level
  (cv.levels || []).forEach((l) => {
    if (l.epics === undefined) return;
    const seen = new Map();
    Object.entries(l.epics).forEach(([roleId, list]) => {
      if (!(l.roles || []).includes(roleId)) err(`level "${l.id}": epic "${roleId}" is not one of the level's roles`);
      if (!Array.isArray(list)) {
        err(`level "${l.id}": epic "${roleId}" must be an array of skills`);
        return;
      }
      list.forEach((skill) => {
        if (!(cv.skills || []).includes(skill)) err(`level "${l.id}": epic "${roleId}" lists "${skill}", which is not in skills`);
        if (seen.has(skill)) err(`level "${l.id}": skill "${skill}" is in both "${seen.get(skill)}" and "${roleId}"`);
        seen.set(skill, roleId);
      });
    });
    (cv.skills || []).forEach((skill) => {
      if (!seen.has(skill)) err(`level "${l.id}": skill "${skill}" is in no epic`);
    });
  });

  // design vs cv.levels
  design.forEach((d, i) => {
    const level = cv.levels?.[i];
    if (!level) {
      err(`design level "${d.id}" has no matching entry at cv.json levels[${i}]`);
      return;
    }
    if (level.id !== d.id) {
      err(`level order mismatch at position ${i + 1}: design has "${d.id}", cv.json has "${level.id}"`);
      return;
    }
    const levelQuals = new Set(level.qualifications || []);
    const levelRoles = new Set(level.roles || []);
    const refs = d.refs || {};

    (refs.qualifications || []).forEach((id) => {
      if (!ids.has(id)) err(`design "${d.id}": qualification "${id}" does not exist in cv.json`);
      else if (!levelQuals.has(id)) err(`design "${d.id}": qualification "${id}" is not in cv.json levels.${d.id}`);
    });
    (refs.roles || []).forEach((id) => {
      if (!ids.has(id)) err(`design "${d.id}": role "${id}" does not exist in cv.json`);
      else if (!levelRoles.has(id)) err(`design "${d.id}": role "${id}" is not in cv.json levels.${d.id}`);
    });
    Object.entries(refs.items || {}).forEach(([slot, list]) => {
      list.forEach((id) => {
        if (!ids.has(id)) err(`design "${d.id}" ${slot}: item "${id}" does not exist in cv.json`);
        else if (ids.get(id).kind !== 'item') err(`design "${d.id}" ${slot}: "${id}" is not an item`);
        else if (!levelRoles.has(itemRole.get(id))) {
          err(`design "${d.id}" ${slot}: item "${id}" belongs to role "${itemRole.get(id)}", which is not in this level`);
        }
      });
    });
    Object.entries(refs.powerUps || {}).forEach(([slot, id]) => {
      if (!levelQuals.has(id)) err(`design "${d.id}" power-up ${slot}: qualification "${id}" is not in this level`);
    });
    (refs.epics || []).forEach((id) => {
      if (!levelRoles.has(id)) err(`design "${d.id}" epic: role "${id}" is not in this level`);
    });
    if (refs.capsItem) {
      const item = (cv.roles || []).flatMap((r) => r.items || []).find((x) => x.id === refs.capsItem);
      if (!item) err(`design "${d.id}": caps item "${refs.capsItem}" does not exist`);
      else if (!Array.isArray(item.caps) || !item.caps.length) err(`design "${d.id}": item "${refs.capsItem}" has no caps array for the drive`);
      // Downs 1-3 each end in a tackle before the 4th-down pass, so at most 3 tackle items
      if ((refs.items?.tackleItems || []).length > 3) err(`design "${d.id}": more than 3 tackle items`);
    }
  });
  if (design.length && cv.levels?.length !== design.length) {
    err(`cv.json has ${cv.levels?.length} levels; the game expects ${design.length}`);
  }

  // missionOps (optional): the role page linked from the CV. Every reference
  // must point at a real item, role, qualification or skill.
  if (cv.missionOps !== undefined) validateMissionOps(cv, err);

  // every role and qualification should be used by some level
  const usedRoles = new Set((cv.levels || []).flatMap((l) => l.roles || []));
  const usedQuals = new Set((cv.levels || []).flatMap((l) => l.qualifications || []));
  (cv.roles || []).forEach((r) => {
    if (!usedRoles.has(r.id)) warn(`role "${r.id}" is not used by any level (it will still appear in the Debrief)`);
  });
  (cv.qualifications || []).forEach((q) => {
    if (!usedQuals.has(q.id)) warn(`qualification "${q.id}" is not used by any level (it will still appear in the Debrief)`);
  });

  return { errors, warnings };
}

function validateMissionOps(cv, err) {
  const mo = cv.missionOps;
  if (!mo || typeof mo !== 'object') {
    err('missionOps must be an object');
    return;
  }
  if (!isNonEmpty(mo.intro)) err('missionOps.intro must be a non-empty string');
  if (!Array.isArray(mo.groups) || !mo.groups.length) {
    err('missionOps.groups must be a non-empty array');
    return;
  }
  const items = new Set((cv.roles || []).flatMap((r) => (r.items || []).map((i) => i.id)));
  const roles = new Set((cv.roles || []).map((r) => r.id));
  const quals = new Set((cv.qualifications || []).map((q) => q.id));
  // missionOps.items: entries shown only on this page, not on the CV.
  if (mo.items !== undefined) {
    if (!Array.isArray(mo.items)) err('missionOps.items must be an array');
    else
      mo.items.forEach((it, i) => {
        const w = `missionOps.items[${i}]`;
        if (!isNonEmpty(it?.id)) err(`${w}.id must be a non-empty string`);
        else if (items.has(it.id) || roles.has(it.id) || quals.has(it.id)) err(`${w}: id "${it.id}" is already used in cv.json`);
        else items.add(it.id);
        if (!ITEM_TYPES.includes(it?.type)) err(`${w}.type must be one of ${ITEM_TYPES.join(', ')}`);
        if (!isNonEmpty(it?.label)) err(`${w}.label must be a non-empty string`);
        if (!isNonEmpty(it?.detail)) err(`${w}.detail must be a non-empty string`);
        if (it?.roleId !== undefined && !roles.has(it.roleId)) err(`${w}: no role with id "${it.roleId}"`);
      });
  }
  const skills = new Set(cv.skills || []);
  const kinds = { item: items, role: roles, qualification: quals };
  const ids = new Set();
  mo.groups.forEach((g, gi) => {
    const gw = `missionOps.groups[${gi}]`;
    if (!isNonEmpty(g?.id)) err(`${gw}.id must be a non-empty string`);
    if (!isNonEmpty(g?.title)) err(`${gw}.title must be a non-empty string`);
    if (!Array.isArray(g?.areas) || !g.areas.length) {
      err(`${gw}.areas must be a non-empty array`);
      return;
    }
    g.areas.forEach((a, ai) => {
      const w = `${gw}.areas[${ai}]`;
      if (!isNonEmpty(a?.id)) err(`${w}.id must be a non-empty string`);
      else if (ids.has(a.id)) err(`${w}: duplicate area id "${a.id}"`);
      else ids.add(a.id);
      if (!isNonEmpty(a?.title)) err(`${w}.title must be a non-empty string`);
      if (!isNonEmpty(a?.summary)) err(`${w}.summary must be a non-empty string`);
      if (!Array.isArray(a?.evidence) || !a.evidence.length) {
        err(`${w}.evidence must be a non-empty array`);
      } else {
        a.evidence.forEach((ref, ri) => {
          const keys = Object.keys(ref || {}).filter((k) => k in kinds);
          if (keys.length !== 1 || Object.keys(ref).length !== 1) {
            err(`${w}.evidence[${ri}] must have exactly one of "item", "role" or "qualification"`);
            return;
          }
          const [k] = keys;
          if (!kinds[k].has(ref[k])) err(`${w}.evidence[${ri}]: no ${k} with id "${ref[k]}"`);
        });
      }
      if (a?.skills !== undefined) {
        if (!Array.isArray(a.skills)) err(`${w}.skills must be an array`);
        else a.skills.forEach((s) => {
          if (!skills.has(s)) err(`${w}.skills: "${s}" is not in the skills list`);
        });
      }
    });
  });
}
