import Phaser from 'phaser';
import { UI, HUB_LETTERBOX, ROLE_PAGE } from '../config.js';
import { setLetterbox } from '../ui/stage.js';
import { getMeta, getMissionOps, getEvidenceItem, getRole, getQualification } from '../data/cv.js';
import { setSkipMode, goToScene, setStageUiPlacement, setHint } from '../ui/SkipButton.js';
import { el, mountForScene } from '../ui/dom.js';
import { qualificationEntry, headlineStats, roleMetaLine, chipList } from '../ui/cvBlocks.js';

// The Mission Operations page, linked from the CV. Each responsibility and
// requirement from cv.json missionOps is listed with the entries it points at:
// CV items, roles and qualifications exactly as they read on the CV, plus
// missionOps.items (shown on this page only). #mission-operations opens it.
export default class MissionOps extends Phaser.Scene {
  constructor() {
    super('MissionOps');
  }

  create() {
    setSkipMode('back');
    setStageUiPlacement('bottom');
    setHint(null); // the map's "TAP A PIN" would otherwise stay over the page
    this.cameras.main.setBackgroundColor(UI.navy_dk);
    setLetterbox(HUB_LETTERBOX);

    setHash(ROLE_PAGE.hash);
    this.events.once('shutdown', () => setHash(''));

    const page = mountForScene(this, this.render());
    page.querySelector('h1').focus({ preventScroll: true });

    const onKey = (e) => {
      if (e.key === 'Escape') goToScene('Debrief');
    };
    window.addEventListener('keydown', onKey);
    this.events.once('shutdown', () => window.removeEventListener('keydown', onKey));
  }

  render() {
    const meta = getMeta();
    const mo = getMissionOps();
    const back = () => el('button', { type: 'button', class: 'btn mops-back', onclick: () => goToScene('Debrief') }, ROLE_PAGE.back);
    const areaId = (a) => `mops-${a.id}`;

    const contents = el(
      'nav',
      { class: 'mops-toc', 'aria-label': ROLE_PAGE.contents },
      el('p', { class: 'mops-toc-title' }, ROLE_PAGE.contents),
      mo.groups.map((g) =>
        el(
          'ul',
          {},
          g.areas.map((a) =>
            el(
              'li',
              {},
              // In-page jump that leaves the #mission-operations hash alone
              el(
                'a',
                {
                  href: `#${areaId(a)}`,
                  onclick: (e) => {
                    e.preventDefault();
                    const target = document.getElementById(areaId(a));
                    target?.scrollIntoView({ block: 'start' });
                    target?.querySelector('h3')?.focus({ preventScroll: true });
                  },
                },
                a.title,
              ),
            ),
          ),
        ),
      ),
    );

    return el(
      'main',
      { class: 'page mops', 'aria-labelledby': 'mops-title' },
      el(
        'div',
        { class: 'page-inner' },
        el(
          'header',
          { class: 'cv-header' },
          el('p', { class: 'mops-name' }, meta.name),
          el('h1', { id: 'mops-title', tabindex: '-1' }, ROLE_PAGE.heading),
          el('p', { class: 'mops-intro' }, mo.intro),
          el('p', { class: 'mops-actions' }, back()),
        ),
        contents,
        mo.groups.map((g) =>
          el(
            'section',
            { class: 'cv-section' },
            el('h2', {}, g.title),
            g.areas.map((a) =>
              el(
                'section',
                { class: 'mops-area', id: areaId(a), 'aria-labelledby': `${areaId(a)}-h` },
                el('h3', { class: 'mops-area-title', id: `${areaId(a)}-h`, tabindex: '-1' }, a.title),
                el('p', { class: 'mops-summary' }, a.summary),
                el('p', { class: 'mops-from' }, ROLE_PAGE.experience),
                el('ul', { class: 'mops-evidence' }, a.evidence.map(evidence)),
                a.skills?.length
                  ? [el('p', { class: 'mops-from' }, ROLE_PAGE.skills), chipList(a.skills.map((text) => ({ text })))]
                  : null,
              ),
            ),
          ),
        ),
        el('p', { class: 'mops-actions mops-actions-end' }, back()),
      ),
    );
  }
}

// One CV entry: an item with the role it sits under, a whole role, or a qualification.
function evidence(ref) {
  if (ref.qualification) return qualificationEntry(getQualification(ref.qualification));
  if (ref.role) {
    const role = getRole(ref.role);
    return el(
      'li',
      { class: 'item item-role' },
      el('div', { class: 'item-head' }, el('strong', { class: 'item-label' }, role.title)),
      el('p', { class: 'role-meta' }, roleMetaLine(role)),
      role.description ? el('p', { class: 'item-detail' }, role.description) : null,
      headlineStats(role),
    );
  }
  const { item, role } = getEvidenceItem(ref.item);
  const source = role ? [role.title, role.org].filter((s) => typeof s === 'string' && s.trim()).join(' · ') : '';
  return el(
    'li',
    { class: `item item-${item.type}` },
    el('div', { class: 'item-head' }, el('strong', { class: 'item-label' }, item.label)),
    item.type === 'quote'
      ? el('blockquote', { class: 'quote' }, el('p', {}, item.detail))
      : el('p', { class: 'item-detail' }, item.detail),
    source ? el('p', { class: 'item-source' }, source) : null,
  );
}

// Keeps the address bar in step with the page, so it can be copied and shared.
function setHash(hash) {
  try {
    const url = new URL(window.location.href);
    url.hash = hash;
    window.history.replaceState(null, '', hash ? url.toString() : url.toString().replace(/#$/, ''));
  } catch {
    // ignore (sandboxed iframes)
  }
}
