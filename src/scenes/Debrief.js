import Phaser from 'phaser';
import { UI, HUB_LETTERBOX } from '../config.js';
import { setLetterbox } from '../ui/stage.js';
import { getMeta, getProfile, getQualifications, getSkills, getTopLevelRoles, getChildRoles } from '../data/cv.js';
import { setSkipMode, goToScene, setStageUiPlacement } from '../ui/SkipButton.js';
import { el, mountForScene } from '../ui/dom.js';
import { qualificationEntry, itemBullet, headlineStats, roleMetaLine } from '../ui/cvBlocks.js';

/* global __CV_PDF_AVAILABLE__ */
const PDF_AVAILABLE = typeof __CV_PDF_AVAILABLE__ !== 'undefined' && __CV_PDF_AVAILABLE__;

// The whole CV as plain, selectable HTML in CV order:
// profile, qualifications, skills, career history, then contact links.
export default class Debrief extends Phaser.Scene {
  constructor() {
    super('Debrief');
  }

  create() {
    setSkipMode('back');
    setStageUiPlacement('bottom');
    this.cameras.main.setBackgroundColor(UI.navy_dk);
    setLetterbox(HUB_LETTERBOX);

    const page = mountForScene(this, this.render());
    page.querySelector('h1').focus({ preventScroll: true });

    const onKey = (e) => {
      if (e.key === 'Escape') goToScene('Hub');
    };
    window.addEventListener('keydown', onKey);
    this.events.once('shutdown', () => window.removeEventListener('keydown', onKey));
  }

  render() {
    const meta = getMeta();
    const pdfHref = `${import.meta.env.BASE_URL}${meta.cvPdf}`;

    const contact = el(
      'ul',
      { class: 'contact' },
      el('li', {}, el('a', { href: `mailto:${meta.contact.email}` }, meta.contact.email)),
      el('li', {}, el('a', { href: meta.contact.linkedin, target: '_blank', rel: 'noopener noreferrer' }, 'LinkedIn')),
      el(
        'li',
        {},
        PDF_AVAILABLE
          ? el('a', { href: pdfHref, download: true }, 'Download CV (PDF)')
          : el('span', { class: 'unavailable' }, 'CV PDF not available yet'),
      ),
    );

    const roleBlock = (role, depth = 0) => {
      const Heading = depth === 0 ? 'h3' : 'h4';
      return el(
        'article',
        { class: depth === 0 ? 'role' : 'role role-project' },
        el(Heading, { class: 'role-title' }, role.title),
        el('p', { class: 'role-meta' }, roleMetaLine(role)),
        role.description ? el('p', { class: 'role-desc' }, role.description) : null,
        headlineStats(role),
        role.items.length ? el('ul', { class: 'bullets' }, role.items.map(itemBullet)) : null,
        depth === 0 ? getChildRoles(role.id).map((child) => roleBlock(child, 1)) : null,
      );
    };

    return el(
      'main',
      { class: 'page debrief', 'aria-labelledby': 'debrief-name' },
      el(
        'div',
        { class: 'page-inner' },
        el(
          'header',
          { class: 'cv-header' },
          el('img', { src: `${import.meta.env.BASE_URL}assets/brand/helmet_64.png`, alt: '' }),
          el(
            'h1',
            { id: 'debrief-name', tabindex: '-1' },
            meta.name,
            meta.postNominals ? el('span', { class: 'post-nominals' }, ` ${meta.postNominals}`) : null,
          ),
          el('p', { class: 'tagline' }, meta.tagline.join(' | ')),
          meta.location ? el('p', { class: 'location' }, meta.location) : null,
          contact,
        ),
        el('section', { class: 'cv-section' }, el('h2', {}, 'Profile'), el('p', {}, getProfile())),
        el(
          'section',
          { class: 'cv-section' },
          el('h2', {}, 'Qualifications'),
          el('ul', { class: 'entries' }, getQualifications().map((q) => qualificationEntry(q))),
        ),
        el(
          'section',
          { class: 'cv-section' },
          el('h2', {}, 'Skills'),
          el('ul', { class: 'skills' }, getSkills().map((s) => el('li', {}, s))),
        ),
        el('section', { class: 'cv-section' }, el('h2', {}, 'Career history'), getTopLevelRoles().map((r) => roleBlock(r))),
      ),
    );
  }
}
