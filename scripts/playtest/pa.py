"""Plays the PA level like a player and checks the CLAUDE.md rules.

Mouse/keyboard at 1280x720 and touch at 640x360. The bot taps notes through
the board, collects the two badges, reads every epic card and expects the
Sprint review, a full summary and the Debrief at the end.
"""
import json
import os
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = os.environ.get("BASE", "http://localhost:4173/jack-rice-cv-game/")
SHOTS = os.environ.get("SHOTS", "/tmp/playtest-shots"); os.makedirs(SHOTS, exist_ok=True)
cv = json.load(open(ROOT / "content" / "cv.json"))
problems = []

JS = """() => { const s = window.__game.scene.getScene('PA'); if (!s || !s.tickets) return null;
  const c = document.querySelector('canvas').getBoundingClientRect(); const z = c.width / 480;
  const sx = (x) => c.left + x * z, sy = (y) => c.top + y * z;
  return { phase: s.phase, elapsed: s.elapsed, paused: s.isPaused,
    tickets: s.tickets.map(t => ({ i: t.index, col: t.col, blocked: t.blocked, visible: t.node.visible, x: sx(t.node.x + 12), y: sy(t.node.y + 9) })),
    badges: Object.entries(s.badges).filter(([k, v]) => v).map(([k, v]) => ({ kind: k, x: sx(v.x + 20), y: sy(v.y + 10) })),
    hudC: s.hud.center.text, hudR: s.hud.right.text, collected: [...s.collected], label: s.labelText.visible ? s.labelText.text : null,
    overlay: !!document.querySelector('.overlay'), summary: !!document.querySelector('.card-header'),
    title: (document.querySelector('.fact-title')||{}).textContent || null,
    eyebrow: (document.querySelector('.card-title span')||{}).textContent || null }; }"""


def launch(p, viewport, touch):
    b = p.chromium.launch(args=["--no-sandbox"])
    kw = dict(viewport=viewport)
    if touch: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = b.new_context(**kw); page = ctx.new_page(); errs = []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") and "GPU stall" not in m.text else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    return b, page, errs


def goto_pa(page):
    page.goto(BASE + "?reset&debug&map")
    page.wait_for_function("() => window.__game && window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    for scene in ("Background", "Football", "Military"):
        page.evaluate("(k) => window.__game.scene.getScene('Hub').scene.start(k)", scene)
        page.wait_for_function("(k) => { const s = window.__game.scene.getScene(k); return window.__game.scene.isActive(k) && (s.player || s.jack); }", arg=scene); page.wait_for_timeout(200)
        page.evaluate("(k) => window.__game.scene.getScene(k).finish()", scene); page.wait_for_selector(".card-footer .btn")
        page.click(".card-footer .btn"); page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    page.evaluate("() => window.__game.scene.getScene('Hub').activate(3)")
    page.wait_for_function("() => window.__game.scene.isActive('PA') && window.__game.scene.getScene('PA').tickets"); page.wait_for_timeout(400)


def tap(page, touch, x, y):
    if touch: page.touchscreen.tap(x, y)
    else: page.mouse.click(x, y)


def dismiss(page, touch):
    if touch: page.touchscreen.tap(320, 40)
    else: page.keyboard.press("Space")


def play(page, touch, name):
    t0 = time.time(); cards = []; shots = set(); taps = 0; dragged = False
    while time.time() - t0 < 150:
        st = page.evaluate(JS)
        if st is None: break
        if st['summary']: break
        if st['overlay']:
            key = (st['eyebrow'], st['title'])
            if not cards or cards[-1] != key: cards.append(key)
            if st['eyebrow'] and 'Epic' in st['eyebrow'] and 'epic' not in shots:
                page.screenshot(path=f"{SHOTS}/pa-{name}-3-epic.png"); shots.add('epic')
            page.wait_for_timeout(200); dismiss(page, touch); page.wait_for_timeout(200); continue
        if st['phase'] != 'sprint':
            page.wait_for_timeout(100); continue
        if 'board' not in shots and st['elapsed'] > 4:
            page.screenshot(path=f"{SHOTS}/pa-{name}-1-board.png"); shots.add('board')
        if st['badges']:
            b = st['badges'][0]
            if 'badge' not in shots: page.screenshot(path=f"{SHOTS}/pa-{name}-2-badge.png"); shots.add('badge')
            tap(page, touch, b['x'], b['y']); page.wait_for_timeout(300); continue
        # one drag to exercise that path, then taps
        open_ = [t for t in st['tickets'] if t['col'] < 2 and t['visible'] and not t['blocked']]
        if not open_: page.wait_for_timeout(150); continue
        t = sorted(open_, key=lambda t: (-t['col'], t['i']))[0]
        if not dragged and not touch and t['col'] == 0:
            done_x = page.evaluate("() => { const s = window.__game.scene.getScene('PA'); const c = document.querySelector('canvas').getBoundingClientRect(); const z = c.width/480; return c.left + (s.L.columns[2].x + 30) * z; }")
            page.mouse.move(t['x'], t['y']); page.mouse.down(); page.mouse.move(t['x'] + 40, t['y'], steps=4); page.mouse.move(done_x, t['y'], steps=6); page.mouse.up()
            dragged = True
        else:
            tap(page, touch, t['x'], t['y']); taps += 1
        page.wait_for_timeout(120)
    st = page.evaluate(JS)
    return dict(elapsed=round(time.time() - t0, 1), cards=cards, collected=sorted(st['collected']) if st else None, taps=taps, dragged=dragged)


def check_howto(page, touch, name):
    page.wait_for_timeout(300); st = page.evaluate(JS)
    if not (st['eyebrow'] or '').startswith('How to play'): problems.append(f"{name}: no How-to card at the start ({st['eyebrow']!r})")
    page.screenshot(path=f"{SHOTS}/pa-{name}-0-howto.png")
    page.wait_for_timeout(1500)
    if page.evaluate(JS)['elapsed'] > 0: problems.append(f"{name}: sprint clock ran while the How-to card was open")
    dismiss(page, touch); page.wait_for_timeout(300)


def run_full(p, name, viewport, touch):
    b, page, errs = launch(p, viewport, touch)
    goto_pa(page)
    check_howto(page, touch, name)
    res = play(page, touch, name)
    print(f"  {name}: {res['elapsed']}s, taps={res['taps']}, drag={res['dragged']}, collected={len(res['collected'])}")
    print(f"  {name}: cards={[c[1] for c in res['cards']]}")
    expect = 2 + 14 + 6
    if len(res['collected']) != expect: problems.append(f"{name}: collected {len(res['collected'])} of {expect}: {res['collected']}")
    eyebrows = [c[0] for c in res['cards']]
    if eyebrows.count('Epic complete') != 2: problems.append(f"{name}: expected two epic cards, got {eyebrows}")
    if 'Sprint review' not in eyebrows: problems.append(f"{name}: no Sprint review card")
    for q in ('csm', 'cmi-l7'):
        title = next(x['title'] for x in cv['qualifications'] if x['id'] == q)
        if title not in [c[1] for c in res['cards']]: problems.append(f"{name}: badge card '{title}' not shown")
    page.wait_for_selector(".card-header", timeout=5000); page.wait_for_timeout(300)
    status = page.inner_text(".card-header"); missed = page.locator(".card .missed").count()
    btn = page.inner_text(".card-footer .btn")
    page.screenshot(path=f"{SHOTS}/pa-{name}-4-summary.png")
    print(f"  {name}: summary '{status.splitlines()[-1]}', missed={missed}, button='{btn}'")
    if f'{expect} of {expect}' not in status or missed: problems.append(f"{name}: summary {status} missed={missed}")
    page.click(".card-footer .btn"); page.wait_for_timeout(600)
    if not page.locator(".debrief").count(): problems.append(f"{name}: last level did not lead to the Debrief")
    for e in errs: problems.append(f"{name}: {e}")
    b.close()


def run_timeout(p):
    # Doing nothing: the sprint runs out, the review still comes, and nothing is lost that was done
    b, page, errs = launch(p, {"width": 1280, "height": 720}, False)
    goto_pa(page)
    check_howto(page, False, "timeout")
    page.keyboard.press("Space"); page.wait_for_timeout(200); page.keyboard.press("Space"); page.wait_for_timeout(200)
    t0 = time.time(); review = False; badges = 0
    while time.time() - t0 < 90:
        st = page.evaluate(JS)
        if st['summary']: break
        if st['overlay']:
            if st['eyebrow'] == 'Sprint review': review = True
            dismiss(page, False); page.wait_for_timeout(200); continue
        if st['badges']: badges += 1; page.mouse.click(st['badges'][0]['x'], st['badges'][0]['y']); page.wait_for_timeout(300)
        page.wait_for_timeout(300)
    st = page.evaluate(JS)
    status = page.inner_text(".card-header") if st['summary'] else 'no summary'
    print(f"  timeout run: review={review}, collected={len(st['collected'])}, summary='{status.splitlines()[-1]}', {round(time.time()-t0)}s")
    if not review or not st['summary']: problems.append("timeout run: sprint did not end in the review and summary")
    if len(st['collected']) < 3: problems.append(f"timeout run: expected one finished ticket and two badges, got {st['collected']}")
    for e in errs: problems.append(f"timeout run: {e}")
    b.close()


with sync_playwright() as p:
    run_full(p, "mouse", {"width": 1280, "height": 720}, False)
    run_full(p, "touch", {"width": 640, "height": 360}, True)
    run_timeout(p)

print("\nPROBLEMS:" if problems else "\nALL CHECKS PASSED")
for x in problems: print(" -", x)
