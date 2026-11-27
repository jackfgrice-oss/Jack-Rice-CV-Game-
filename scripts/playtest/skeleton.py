import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import json, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:4173/jack-rice-cv-game/")
cv = json.load(open(ROOT / "content" / "cv.json"))
LEVELS = ["background", "football", "military", "pa"]
DESIGN_INCLUDES = {"background": ["tagline", "profile"], "pa": ["skills"]}
SHOTS = os.environ.get("SHOTS", "/tmp/playtest-shots"); os.makedirs(SHOTS, exist_ok=True)
problems = []

def level_strings(lid):
    lvl = next(l for l in cv["levels"] if l["id"] == lid)
    out = []
    inc = DESIGN_INCLUDES.get(lid, [])
    if "tagline" in inc: out += cv["meta"]["tagline"]
    if "profile" in inc: out.append(cv["profile"])
    if "skills" in inc: out += cv["skills"]
    for q in lvl["qualifications"]:
        qq = next(x for x in cv["qualifications"] if x["id"] == q); out += [qq["title"], qq["issuer"]]
    for r in lvl["roles"]:
        rr = next(x for x in cv["roles"] if x["id"] == r)
        out.append(rr["title"])
        if rr.get("description"): out.append(rr["description"])
        for it in rr["items"]: out += [it["label"], it["detail"]]
    return out

def all_cv_strings():
    out = [cv["meta"]["name"], cv["meta"]["contact"]["email"], cv["profile"]] + cv["meta"]["tagline"] + cv["skills"]
    for q in cv["qualifications"]: out += [q["title"], q["issuer"]]
    for r in cv["roles"]:
        out.append(r["title"])
        if r.get("org"): out.append(r["org"])
        if r.get("description"): out.append(r["description"])
        for s in r.get("headlineStats", []): out += [s["value"], s["caption"]]
        for it in r["items"]: out.append(it["detail"])
    return out

def min_font(page, selector):
    return page.evaluate("""(sel) => {
      const root = document.querySelector(sel); if (!root) return null;
      let min = 999; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      while (w.nextNode()) { const t = w.currentNode; if (!t.textContent.trim()) continue;
        const el = t.parentElement; if (el.closest('.sr-only') || el.closest('button') || el.closest('.btn')) continue;  // button-styled links count as buttons
        min = Math.min(min, parseFloat(getComputedStyle(el).fontSize)); }
      return min; }""", selector)

def node_pos(page, i):
    return page.evaluate("(i) => { const p = window.__game.scene.getScene('Hub').nodes[i].pin; const r = document.querySelector('canvas').getBoundingClientRect(); const z = r.width / 480; return [r.left + p.x * z, r.top + (p.y - 4) * z]; }", i)

def active_scene(page):
    return page.evaluate("() => window.__game.scene.getScenes(true).map(s => s.scene.key).join(',')")

def wait_scene(page, key):
    page.wait_for_function("(k) => window.__game && window.__game.scene.getScenes(true).some(s => s.scene.key === k)", arg=key, timeout=5000)
    page.wait_for_timeout(250)

def open_level(page, i, touch):
    if touch:
        x, y = node_pos(page, i); page.touchscreen.tap(x, y)
    else:
        page.keyboard.press("Space")

def run(p, name, ctx_args, touch):
    browser = p.chromium.launch(args=["--no-sandbox"])
    ctx = browser.new_context(**ctx_args)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.goto(BASE + "?reset&debug&map"); wait_scene(page, "Hub")
    page.screenshot(path=f"{SHOTS}/{name}-1-hub.png")
    for i, lid in enumerate(LEVELS):
        open_level(page, i, touch)
        scene = {'background': 'Background', 'football': 'Football', 'military': 'Military', 'pa': 'PA'}[lid]
        page.wait_for_function("(k) => window.__game.scene.isActive(k)", arg=scene); page.wait_for_timeout(400)
        # Real levels are finished through the shared finish(); stubs have already finished themselves
        page.evaluate("(k) => { const s = window.__game.scene.getScene(k); if (!s.finished) { s.keys.forEach((key, j) => j % 2 === 0 && s.collected.add(key)); s.finish(); } }", scene)
        page.wait_for_selector(".overlay .card-header", timeout=5000); page.wait_for_timeout(300)
        body = page.inner_text(".card")
        missing = [s for s in level_strings(lid) if s not in body]
        if missing: problems.append(f"{name} {lid}: summary missing {missing[:3]}"); print("   missing:", missing[:3])
        n_missed = page.locator(".card .missed").count(); n_coll = page.locator(".card .tag-collected, .card .chip.collected").count()
        mf = min_font(page, ".card")
        if mf < 16: problems.append(f"{name} {lid}: min font {mf}px")
        print(f"  {name} {lid}: summary ok={not missing}, collected={n_coll}, missed={n_missed}, minFont={mf}")
        if lid in ("background", "military", "pa"): page.screenshot(path=f"{SHOTS}/{name}-2-summary-{lid}.png")
        page.click(".card-footer .btn")
        if lid != "pa":
            wait_scene(page, "Hub")
            if i == 0: page.screenshot(path=f"{SHOTS}/{name}-3-hub-after-1.png")
    wait_scene(page, "Debrief")
    dtext = page.inner_text(".debrief")
    missing = [s for s in all_cv_strings() if s not in dtext]
    if missing: problems.append(f"{name} debrief missing {missing[:3]}")
    mf = min_font(page, ".debrief")
    if mf < 16: problems.append(f"{name} debrief min font {mf}px")
    sel = page.evaluate("() => getComputedStyle(document.querySelector('.debrief p')).userSelect")
    skip_txt = page.inner_text("#skip")
    print(f"  {name} debrief: complete={not missing}, minFont={mf}, userSelect={sel}, button='{skip_txt}'")
    page.screenshot(path=f"{SHOTS}/{name}-4-debrief.png")
    page.locator(".debrief").screenshot(path=f"{SHOTS}/{name}-5-debrief-full.png") if False else None
    # full-length debrief capture
    h = page.evaluate("() => document.querySelector('.debrief').scrollHeight")
    page.set_viewport_size({"width": ctx_args["viewport"]["width"], "height": h}); page.wait_for_timeout(300)
    page.screenshot(path=f"{SHOTS}/{name}-5-debrief-full.png")
    page.set_viewport_size(ctx_args["viewport"]); page.wait_for_timeout(300)
    # Back to map -> all complete
    page.click("#skip"); wait_scene(page, "Hub")
    page.screenshot(path=f"{SHOTS}/{name}-6-hub-complete.png")
    # persisted after reload
    page.goto(BASE + "?debug&map"); wait_scene(page, "Hub")
    done = page.evaluate("() => window.__game.scene.getScene('Hub').nodes.filter(n => n.complete).length")
    if done != 4: problems.append(f"{name}: progress not persisted ({done}/4)")
    # Skip to CV from inside a level, overlay must be removed
    open_level(page, 0, touch); page.wait_for_function("() => window.__game.scene.isActive('Background')"); page.wait_for_timeout(200)
    page.evaluate("() => window.__game.scene.getScene('Background').finish()"); page.wait_for_selector(".overlay")
    page.click("#skip"); wait_scene(page, "Debrief")
    overlays = page.locator(".overlay").count()
    if overlays: problems.append(f"{name}: summary overlay left behind after Skip")
    if not touch:
        page.keyboard.press("Escape"); wait_scene(page, "Hub")
    print(f"  {name}: persisted={done}/4, overlays after skip={overlays}, final scene={active_scene(page)}")
    for e in errs: problems.append(f"{name}: {e}")
    browser.close()

def run_no_storage(p):
    browser = p.chromium.launch(args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 720}, reduced_motion="reduce")
    ctx.add_init_script("Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } });")
    page = ctx.new_page(); errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE + "?debug&map"); wait_scene(page, "Hub")
    page.keyboard.press("Space"); page.wait_for_function("() => window.__game.scene.isActive('Background')"); page.wait_for_timeout(300)
    page.evaluate("() => window.__game.scene.getScene('Background').finish()"); page.wait_for_selector(".card-header"); page.click(".card-footer .btn"); wait_scene(page, "Hub")
    unlocked = page.evaluate("() => window.__game.scene.getScene('Hub').nodes.filter(n => n.unlocked).length")
    # locked node message
    page.keyboard.press("ArrowRight"); page.keyboard.press("ArrowRight"); page.wait_for_timeout(200)
    sel = page.evaluate("() => window.__game.scene.getScene('Hub').selected")
    print(f"  no-storage + reduced motion: unlocked={unlocked} (expect 2), selection stops at index {sel} (expect 1), errors={errs}")
    if unlocked != 2 or errs: problems.append(f"no-storage run failed: unlocked={unlocked} errs={errs}")
    browser.close()

with sync_playwright() as p:
    run(p, "mobile", dict(viewport={"width": 640, "height": 360}, device_scale_factor=2, is_mobile=True, has_touch=True), touch=True)
    run(p, "desktop", dict(viewport={"width": 1280, "height": 720}), touch=False)
    run_no_storage(p)

print("\nPROBLEMS:" if problems else "\nALL CHECKS PASSED")
for x in problems: print(" -", x)
