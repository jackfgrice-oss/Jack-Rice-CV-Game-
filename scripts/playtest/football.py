"""Plays the Football level like a player and checks the CLAUDE.md rules.

Keyboard at 1280x720 and touch at 640x360. The level is one drive against the
last cap's opponent: a How-to-play card first (with the right controls), the
earlier caps shown as won, one item per tackle, and the 4th-down pass to
intercept. The bot chases the ball carrier and tackles in range; on the final
play it goes for the ball. A separate run misses on purpose to check "replay
the down" and "Skip level" after two misses.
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
cv_caps = next(it for r in cv["roles"] for it in r["items"] if it["id"] == "gb-caps")["caps"]
problems = []

JS = """() => { const s = window.__game.scene.getScene('Football'); if (!s || !s.helmets) return null;
  const c = s.carrier, p = s.pass, j = s.jack || { x: 0, y: 0 }; return { phase: s.phase || 'howto', jx: j.x, jy: j.y,
   cx: c ? c.x : null, cy: c ? c.y : null, cseg: c ? c.seg : 0, croute: c && c.route ? c.route : null, cspeed: c ? c.speed : 0,
   pass: p ? { t: p.t, to: p.to, bx: s.ball.x, by: s.ball.y } : null,
   down: s.down, items: s.itemsShown, caps: s.capsWon, fails: s.failStreak, collected: [...s.collected], paused: s.isPaused,
   overlay: !!document.querySelector('.overlay'), summary: !!document.querySelector('.card-header'),
   title: (document.querySelector('.fact-title')||{}).textContent || null,
   skipVisible: !!(document.querySelector('#skip-level') && !document.querySelector('#skip-level').hidden),
   hud: s.hud.center.text, score: s.scoreText.text + ' ' + (s.oppScoreText ? s.oppScoreText.text : '') }; }"""


def launch(p, viewport, touch):
    b = p.chromium.launch(args=["--no-sandbox"])
    kw = dict(viewport=viewport)
    if touch: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = b.new_context(**kw)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") and "GPU stall" not in m.text else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    return b, page, errs


def goto_football(page):
    page.goto(BASE + "?reset&debug&map")
    page.wait_for_function("() => window.__game && window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    # finish level 1 through the shared finish() so level 2 is unlocked, then start it
    page.evaluate("() => window.__game.scene.getScene('Hub').scene.start('Background')")
    page.wait_for_function("() => window.__game.scene.isActive('Background') && window.__game.scene.getScene('Background').player"); page.wait_for_timeout(200)
    page.evaluate("() => window.__game.scene.getScene('Background').finish()"); page.wait_for_selector(".card-footer .btn")
    page.click(".card-footer .btn"); page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    page.evaluate("() => window.__game.scene.getScene('Hub').activate(1)")
    page.wait_for_function("() => window.__game.scene.isActive('Football') && window.__game.scene.getScene('Football').helmets"); page.wait_for_timeout(300)


class Keys:
    def __init__(s, page): s.page = page; s.held = set()
    def steer(s, dx, dy):
        want = set()
        if dx < 0: want.add("ArrowLeft")
        if dx > 0: want.add("ArrowRight")
        if dy < 0: want.add("ArrowUp")
        if dy > 0: want.add("ArrowDown")
        for k in s.held - want: s.page.keyboard.up(k)
        for k in want - s.held: s.page.keyboard.down(k)
        s.held = want
    def action(s): s.page.keyboard.press("Space")
    def dismiss(s): s.page.keyboard.press("Space")
    def release(s): s.steer(0, 0)


class Touch:
    """Drives the on-screen buttons with pointer events."""
    def __init__(s, page): s.page = page; s.held = set()
    def _set(s, sel, down):
        s.page.evaluate("([sel, down]) => { const b = document.querySelector(sel); if (!b) return; b.dispatchEvent(new PointerEvent(down ? 'pointerdown' : 'pointerup', { bubbles: true, pointerId: 1, pointerType: 'touch' })); }", [sel, down])
    def steer(s, dx, dy):
        want = set()
        if dx < 0: want.add(".dir-left")
        if dx > 0: want.add(".dir-right")
        if dy < 0: want.add(".dir-up")
        if dy > 0: want.add(".dir-down")
        for k in s.held - want: s._set(k, False)
        for k in want - s.held: s._set(k, True)
        s.held = want
    def action(s): s._set(".touch-action", True); s._set(".touch-action", False)
    def dismiss(s): s.page.touchscreen.tap(320, 40)
    def release(s): s.steer(0, 0)


class StickTouch:
    """Drives the floating joystick with real touch events (CDP), and the
    action button with pointer events, like a thumb on each side."""
    def __init__(s, page):
        s.page = page; s.cdp = page.context.new_cdp_session(page); s.cur = None; s.home = None
    def _home(s):
        if s.home is None:
            s.home = s.page.evaluate("() => { const r = document.querySelector('.stick-home').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, document.querySelector('.stick-base').offsetWidth * 0.36]; }")
        return s.home
    def steer(s, dx, dy):
        want = (dx, dy) if (dx or dy) else None
        if want == s.cur: return
        hx, hy, R = s._home()
        if want is None:
            s.cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); s.cur = None; return
        n = (dx * dx + dy * dy) ** 0.5
        x, y = hx + dx / n * R * 1.1, hy + dy / n * R * 1.1
        if s.cur is None:
            s.cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        s.cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y, "id": 1}]})
        s.cur = want
    def action(s):
        s.page.evaluate("() => { const b = document.querySelector('.touch-action'); for (const t of ['pointerdown', 'pointerup']) b.dispatchEvent(new PointerEvent(t, { bubbles: true, pointerId: 7, pointerType: 'touch' })); }")
    def dismiss(s): s.page.touchscreen.tap(320, 40)
    def release(s): s.steer(0, 0)


def play(page, ctl, name, miss_first=0, shots=True):
    t0 = time.time(); cards = []; seen = set(); last_action = 0; missed = 0; banners = []
    while time.time() - t0 < 240:
        st = page.evaluate(JS)
        if st is None: break
        if st['summary']: break
        if st['overlay']:
            ctl.release()
            if st['title'] and (not cards or cards[-1] != st['title']): cards.append(st['title'])
            if shots and ('card', len(cards)) not in seen:
                page.screenshot(path=f"{SHOTS}/fb-{name}-card{len(cards)}.png"); seen.add(('card', len(cards)))
            page.wait_for_timeout(150); ctl.dismiss(); page.wait_for_timeout(120); continue
        if shots and st['phase'] == 'read' and ('read', st['down'], st['items']) not in seen and len(seen) < 12:
            page.wait_for_timeout(300); page.screenshot(path=f"{SHOTS}/fb-{name}-read-{st['items']}-{st['down']}.png"); seen.add(('read', st['down'], st['items']))
        if st['phase'] not in ('read', 'play'):
            ctl.release(); page.wait_for_timeout(60); continue
        jx, jy = st['jx'], st['jy']
        if miss_first and missed < miss_first:
            # deliberately stand still and let the play go by
            ctl.release()
            if st['phase'] == 'play' and st['cx'] is not None and st['cx'] > jx + 120: missed += 1; page.wait_for_timeout(1500)
            page.wait_for_timeout(50); continue
        if st['pass']:
            # go to where the ball is heading; press when it is close
            tx, ty = st['pass']['to'][0], st['pass']['to'][1] + 6
            if st['phase'] == 'play' and 0 < st['pass']['t'] < 1:
                tx, ty = st['pass']['bx'], st['pass']['by'] + 8
                d = ((jx - st['pass']['bx']) ** 2 + (jy - 8 - st['pass']['by']) ** 2) ** 0.5
                if d <= 15 and time.time() - last_action > 0.5: ctl.action(); last_action = time.time()
        else:
            # aim ahead of the carrier along his route
            tx, ty = st['cx'], st['cy']
            if st['phase'] == 'play' and st['croute'] and st['cseg'] < len(st['croute']):
                nx, ny = st['croute'][st['cseg']]
                d = max(1, ((nx - tx) ** 2 + (ny - ty) ** 2) ** 0.5)
                lead = min(d, st['cspeed'] * 0.35)
                tx, ty = tx + (nx - tx) / d * lead, ty + (ny - ty) / d * lead
            d = ((jx - st['cx']) ** 2 + (jy - st['cy']) ** 2) ** 0.5
            if st['phase'] == 'play' and d <= 13 and time.time() - last_action > 0.5: ctl.action(); last_action = time.time()
        dx = 0 if abs(tx - jx) < 3 else (1 if tx > jx else -1)
        dy = 0 if abs(ty - jy) < 3 else (1 if ty > jy else -1)
        if st['phase'] == 'read': dx = dy = 0
        ctl.steer(dx, dy)
        page.wait_for_timeout(40)
    ctl.release()
    st = page.evaluate(JS)
    return dict(elapsed=round(time.time() - t0, 1), cards=cards, collected=sorted(st['collected']) if st else None, caps=st['caps'] if st else None, fails=st['fails'] if st else None, score=st['score'] if st else None)


def run_full(p, name, viewport, touch, controls=None):
    b, page, errs = launch(p, viewport, touch)
    goto_football(page)
    if touch:
        label = page.inner_text("#ctrl")
        if label != "STICK": problems.append(f"{name}: touch default should be the joystick, toggle says {label!r}")
        if controls == "dpad":
            page.click("#ctrl"); page.wait_for_timeout(300)
            if page.locator(".dir-left").count() != 1 or page.inner_text("#ctrl") != "D-PAD":
                problems.append(f"{name}: toggle did not switch to the d-pad")
            saved = page.evaluate("() => localStorage.getItem('jrcv:controls:v1')")
            if saved != "dpad": problems.append(f"{name}: d-pad choice not saved ({saved})")
        elif page.locator(".stick-zone").count() != 1:
            problems.append(f"{name}: joystick not shown")
    else:
        if not page.locator("#ctrl").is_hidden(): problems.append(f"{name}: controls toggle shown on a non-touch device")
    ctl = (StickTouch(page) if controls == "stick" else Touch(page)) if touch else Keys(page)
    page.wait_for_timeout(500); page.screenshot(path=f"{SHOTS}/fb-{name}-0-start.png")
    # the How-to-play card opens the level, with the controls for this device
    howto = page.locator(".overlay-fact").inner_text() if page.locator(".overlay-fact").count() else ""
    want = "TACKLE" if touch else "SPACE"
    if "How to play" not in howto and "HOW TO PLAY" not in howto.upper(): problems.append(f"{name}: no How-to-play card at the start")
    if want not in howto.upper() or ("WASD" in howto) == touch: problems.append(f"{name}: How-to card has the wrong controls: {howto[:120]!r}")
    hud0 = page.evaluate("() => { const s = window.__game.scene.getScene('Football'); return [s.capsWon, s.caps.length, s.drive.opponent]; }")
    if hud0[0] != hud0[1] - 1 or hud0[2] != cv_caps[-1]['opponent']: problems.append(f"{name}: start state {hud0}")
    res = play(page, ctl, name)
    print(f"  {name}: {res}")
    if res['elapsed'] > 90: problems.append(f"{name}: the one drive took {res['elapsed']}s")
    expect_items = ['item:army-mvp', 'item:gb-caps', 'item:international', 'item:ntu-renegades']
    if res['collected'] != expect_items: problems.append(f"{name}: collected {res['collected']}")
    if res['caps'] != 3: problems.append(f"{name}: caps {res['caps']}")
    labels = [next(it['label'] for r in cv['roles'] for it in r['items'] if it['id'] == k.split(':')[1]) for k in expect_items]
    for lab in labels:
        if lab not in res['cards']: problems.append(f"{name}: card '{lab}' not shown")
    page.wait_for_selector(".card-header", timeout=5000); page.wait_for_timeout(300)
    status = page.inner_text(".card-header"); missed = page.locator(".card .missed").count()
    page.screenshot(path=f"{SHOTS}/fb-{name}-summary.png")
    print(f"  {name}: summary '{status.splitlines()[-1]}', missed={missed}")
    if '4 of 4' not in status or missed: problems.append(f"{name}: summary {status} missed={missed}")
    for e in errs: problems.append(f"{name}: {e}")
    b.close()


def run_miss(p):
    b, page, errs = launch(p, {"width": 1280, "height": 720}, False)
    ctl = Keys(page); goto_football(page)
    t0 = time.time(); seen = 0
    while time.time() - t0 < 60:
        st = page.evaluate(JS)
        if st['overlay']: ctl.dismiss(); page.wait_for_timeout(100); continue
        if st['fails'] >= 2: break
        page.wait_for_timeout(100)
    st = page.evaluate(JS)
    print(f"  miss run: fails={st['fails']}, down={st['down']}, skipVisible={st['skipVisible']}, hud='{st['hud']}'")
    if st['fails'] < 2 or not st['skipVisible']: problems.append("miss run: skip level not offered after two misses")
    if st['down'] != 1: problems.append("miss run: a missed tackle did not replay the same down")
    page.screenshot(path=f"{SHOTS}/fb-miss.png")
    page.click("#skip-level"); page.wait_for_selector(".card-header"); page.wait_for_timeout(200)
    status = page.inner_text(".card-header"); missed = page.locator(".card .missed").count()
    print(f"  miss run: skip -> '{status.splitlines()[-1]}', missed={missed}")
    if '0 of 4' not in status or missed != 4: problems.append(f"miss run: summary {status} {missed}")
    for e in errs: problems.append(f"miss run: {e}")
    b.close()


with sync_playwright() as p:
    run_full(p, "kb", {"width": 1280, "height": 720}, False)
    run_full(p, "stick", {"width": 640, "height": 360}, True, controls="stick")
    run_full(p, "dpad", {"width": 640, "height": 360}, True, controls="dpad")
    run_miss(p)

print("\nPROBLEMS:" if problems else "\nALL CHECKS PASSED")
for x in problems: print(" -", x)
