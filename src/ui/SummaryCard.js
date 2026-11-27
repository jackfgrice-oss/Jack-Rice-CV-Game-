// End-of-level card: the level's qualifications, roles and every item's detail.
// Missed items stay fully readable, marked by text and a dashed border, not colour alone.

import { el, uid, mountForScene } from "./dom.js";
import { getLevelContent, getLevelKeys } from "../data/cv.js";
import { LEVEL_DESIGN } from "../config.js";
import {
  section,
  chipList,
  qualificationEntry,
  itemCard,
  headlineStats,
  roleMetaLine,
} from "./cvBlocks.js";

const STAR = `${import.meta.env.BASE_URL}assets/gen/icon_star.png`;

export function openSummaryCard({
  scene,
  levelId,
  collected = new Set(),
  continueLabel = "Continue",
  onContinue,
}) {
  const c = getLevelContent(levelId);
  const number = LEVEL_DESIGN.findIndex((d) => d.id === levelId) + 1;
  const keys = getLevelKeys(levelId);
  const got = keys.filter((k) => collected.has(k)).length;
  const stateOf = (key) => (collected.has(key) ? "collected" : "missed");
  const titleId = uid("summary-title");

  const body = el("div", { class: "card-body" });

  if (c.tagline.length)
    body.append(
      section(
        null,
        chipList(
          c.tagline.map((t) => ({ text: t.text, state: stateOf(t.key) })),
        ),
      ),
    );
  if (c.profile)
    body.append(section("Profile", el("p", { class: "profile" }, c.profile)));
  if (c.qualifications.length) {
    body.append(
      section(
        "Qualifications",
        el(
          "ul",
          { class: "entries" },
          c.qualifications.map((q) => qualificationEntry(q, stateOf(q.key))),
        ),
      ),
    );
  }
  if (c.skills.length)
    body.append(
      section(
        "Skills",
        chipList(
          c.skills.map((s) => ({ text: s.text, state: stateOf(s.key) })),
        ),
      ),
    );

  for (const role of c.roles) {
    body.append(
      el(
        "section",
        { class: "section role" },
        el("h3", { class: "role-title" }, role.title),
        el("p", { class: "role-meta" }, roleMetaLine(role)),
        role.description
          ? el("p", { class: "role-desc" }, role.description)
          : null,
        headlineStats(role),
        role.items.length
          ? el(
              "ul",
              { class: "items" },
              role.items.map((it) => itemCard(it, stateOf(it.key))),
            )
          : null,
      ),
    );
  }

  const continueBtn = el(
    "button",
    { type: "button", class: "btn" },
    continueLabel,
  );

  const overlay = el(
    "div",
    {
      class: "overlay overlay-summary",
      role: "dialog",
      "aria-modal": "true",
      "aria-labelledby": titleId,
    },
    el(
      "div",
      { class: "summary-scroll" },
      el(
        "div",
        { class: "card" },
        el(
          "div",
          { class: "card-title" },
          el("img", { src: STAR, alt: "" }),
          el("span", {}, `Level ${number} complete · ${c.design.name}`),
        ),
        el(
          "div",
          { class: "card-inner" },
          el(
            "header",
            { class: "card-header" },
            el("h2", { id: titleId }, c.level.title),
            el("p", { class: "status" }, `${got} of ${keys.length} collected`),
          ),
          body,
          el("footer", { class: "card-footer" }, continueBtn),
        ),
      ),
    ),
  );

  let done = false;
  continueBtn.addEventListener("click", () => {
    if (done) return;
    done = true;
    onContinue?.();
  });

  mountForScene(scene, overlay);
  continueBtn.focus({ preventScroll: true });
  return { close: () => overlay.remove() };
}
