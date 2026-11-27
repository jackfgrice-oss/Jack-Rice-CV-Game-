"""Plays the Military level like a player and checks the CLAUDE.md rules.

Keyboard at 1280x720 and touch at 640x360. The bot starts on the lane,
checks it stays dry until Jack crosses the cattle grid and rains after,
reads a fingerpost's label, walks the track through the wall gaps, interacts at every objective and intel crate, enters the ops
room, sorts the tasks, and expects the commendation card and a full summary.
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

JS = """() => { const s = window.__game.scene.getScene('Military'); if (!s || !s.player) return null;
  return { phase: s.phase, x: s.player.x, y: s.player.y, gate: s.gateDone,
    raining: s.raining, rainVis: s.rain.visible, rainAlpha: s.rain.alpha, grid: s.L.grid, signs: s.L.signs.map(g => g.text),
    objectives: s.objectives.map(o => ({ key: o.key, x: o.x, y: o.y, done: o.done, kind: o.kind })),
    door: { x: s.door.x, y: s.door.y }, label: s.labelText.visible ? s.labelText.text : null,
    task: s.task ? { tray: s.task.tray, word: s.task.word } : null, sorted: s.sorted || 0, wrong: s.wrong || 0,
    hudC: s.hud.center.text, hudR: s.hud.right.text, collected: [...s.collected], paused: s.isPaused,
    overlay: !!document.querySelector('.overlay'), summary: !!document.querySelector('.card-header'),
    title: (document.querySelector('.fact-title')||{}).textContent || null,
    statNum: (document.querySelector('.stat-number')||{}).textContent || null }; }"""
TRAYS = ['PLAN', 'RESOURCE', 'DELIVER']
GAPS = [(380, 181), (780, 188)]  # wall x, gap y


def launch(p, viewport, touch):
    b = p.chromium.launch(args=["--no-sandbox"])
    kw = dict(viewport=viewport)
    if touch: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = b.new_context(**kw); page = ctx.new_page(); errs = []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") and "GPU stall" not in m.text else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    return b, page, errs


def goto_military(page):
    page.goto(BASE + "?reset&debug&map")
    page.wait_for_function("() => window.__game && window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    for scene in ("Background", "Football"):
        page.evaluate("(k) => window.__game.scene.getScene('Hub').scene.start(k)", scene)
        page.wait_for_function("(k) => window.__game.scene.isActive(k) && (window.__game.scene.getScene(k).player || window.__game.scene.getScene(k).jack)", arg=scene); page.wait_for_timeout(200)
        page.evaluate("(k) => window.__game.scene.getScene(k).finish()", scene); page.wait_for_selector(".card-footer .btn")
        page.click(".card-footer .btn"); page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    page.evaluate("() => window.__game.scene.getScene('Hub').activate(2)")
    page.wait_for_function("() => window.__game.scene.isActive('Military') && window.__game.scene.getScene('Military').player"); page.wait_for_timeout(400)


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
    def tray(s, i, cur):
        for _ in range(abs(i - cur)):
            s.page.keyboard.press("ArrowRight" if i > cur else "ArrowLeft"); s.page.wait_for_timeout(40)
        s.page.wait_for_timeout(40); s.page.keyboard.press("Space")


class Touch:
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
    def tray(s, i, cur):
        # tap the tray on screen (stage coords -> screen coords)
        x, y = s.page.evaluate("(i) => { const r = window.__game.scene.getScene('Military').L.ops.trays[i]; const c = document.querySelector('canvas').getBoundingClientRect(); const z = c.width / 480; return [c.left + (r.x + r.w / 2) * z, c.top + (r.y + r.h / 2) * z]; }", i)
        s.page.touchscreen.tap(x, y)


def walk_to(page, ctl, tx, ty, timeout=25, stop=10):
    t0 = time.time(); last = None; stuck = 0
    while time.time() - t0 < timeout:
        st = page.evaluate(JS)
        if st['overlay']:
            ctl.release(); page.wait_for_timeout(150); ctl.dismiss(); page.wait_for_timeout(150); continue
        x, y = st['x'], st['y']
        if abs(x - tx) <= stop and abs(y - ty) <= stop: ctl.release(); return st
        # go through wall gaps when the target is on the other side
        gx, gy = tx, ty
        # the gap between the two horizontal walls (x 564-600) leads to the pocket above
        # them; 'band' is the wall line itself (y 126-145), where Jack must stay in the gap
        zone = lambda px, py: 'out' if not (500 <= px <= 704) or py > 145 else ('in' if py < 126 else 'band')
        here, there = zone(x, y), zone(tx, ty)
        via_pocket = here != there
        if via_pocket:
            exit_y = 150 if there == 'out' else 118
            if here == 'band': gx, gy = 582, exit_y
            elif abs(x - 582) > 6: gx, gy = 582, (118 if here == 'in' else 150)
            else: gx, gy = 582, exit_y
        for wx, wy in ([] if via_pocket else GAPS):
            # the wall is x wx..wx+4; Jack's box is 10px wide, so he is west of it at x < wx
            if (x < wx < tx) or (tx < wx + 4 < x):
                side = 1 if x < wx else -1
                # back off from the wall and line up with the gap, then step through it
                if abs(y - wy) > 6: gx, gy = wx - 14 * side, wy
                else: gx, gy = wx + 14 * side, wy
                break
        dx = 0 if abs(gx - x) < 3 else (1 if gx > x else -1)
        dy = 0 if abs(gy - y) < 3 else (1 if gy > y else -1)
        if dx: dy = 0  # one axis at a time: fewer snags on wall corners
        ctl.steer(dx, dy)
        if last and abs(last[0] - x) < 0.5 and abs(last[1] - y) < 0.5: stuck += 1
        else: stuck = 0
        if stuck > 6:  # nudge around an obstacle, away from the nearer field edge
            ctl.steer(0, -1 if y > 175 else 1); page.wait_for_timeout(350); stuck = 0
        last = (x, y)
        page.wait_for_timeout(40)
    ctl.release()
    return page.evaluate(JS)


def interact(page, ctl):
    ctl.action(); page.wait_for_timeout(250)
    st = page.evaluate(JS)
    title = None
    t0 = time.time()
    while time.time() - t0 < 4:
        st = page.evaluate(JS)
        if st['overlay']:
            title = st['title']
            page.wait_for_timeout(1100)  # let a stat counter finish
            stat = page.evaluate(JS)['statNum']
            ctl.dismiss(); page.wait_for_timeout(200)
            return title, stat
        page.wait_for_timeout(50)
    return None, None


def run_full(p, name, viewport, touch):
    b, page, errs = launch(p, viewport, touch)
    ctl = Touch(page) if touch else Keys(page)
    goto_military(page)
    page.screenshot(path=f"{SHOTS}/mil-{name}-0-start.png")
    cards = []
    # along the lane: dry until the cattle grid, raining once across it
    st = page.evaluate(JS)
    if st['raining'] or st['rainVis'] or st['rainAlpha'] > 0: problems.append(f"{name}: raining at the start")
    ctl.steer(1, 0); page.wait_for_timeout(450)
    st = page.evaluate(JS)
    if st['x'] >= st['grid']['x']: problems.append(f"{name}: reached the grid too soon to test (x={st['x']:.0f})")
    if st['raining'] or st['rainAlpha'] > 0: problems.append(f"{name}: raining before the cattle grid (x={st['x']:.0f})")
    t0 = time.time()
    while time.time() - t0 < 2 and page.evaluate(JS)['x'] < st['grid']['x'] + st['grid']['w']: page.wait_for_timeout(30)
    st = page.evaluate(JS)
    print(f"  {name}: crossed the grid at x={st['x']:.0f}, raining={st['raining']}")
    if not st['raining']: problems.append(f"{name}: no rain after crossing the cattle grid")
    # through the gate: qualification card then role card
    page.wait_for_timeout(1700); ctl.release()
    if page.evaluate(JS)['rainAlpha'] < 0.4: problems.append(f"{name}: rain did not fade in")
    page.screenshot(path=f"{SHOTS}/mil-{name}-0-rain.png")
    for _ in range(2):
        page.wait_for_timeout(200); st = page.evaluate(JS)
        if st['overlay']: cards.append(st['title']); ctl.dismiss(); page.wait_for_timeout(300)
    st = page.evaluate(JS)
    print(f"  {name}: after gate collected={st['collected']}, cards={cards}")
    # every objective, left to right
    objs = sorted(st['objectives'], key=lambda o: o['x'])
    first_shot = False
    for o in objs:
        approach_y = o['y'] + (14 if o['kind'] == 'primary' else 10)
        walk_to(page, ctl, o['x'] + 4, min(246, approach_y), stop=8)
        st = page.evaluate(JS)
        if not first_shot and st['label']:
            page.screenshot(path=f"{SHOTS}/mil-{name}-1-label.png"); first_shot = True
        title, stat = interact(page, ctl)
        if title: cards.append(title)
        else: problems.append(f"{name}: no card at {o['key']} (label was {st['label']!r})")
        if o['key'] == 'item:targeting' and stat != '95%': problems.append(f"{name}: targeting stat ended at {stat!r}")
    st = page.evaluate(JS)
    print(f"  {name}: objectives done, hud='{st['hudC']}' right='{st['hudR']}' collected={len(st['collected'])}")
    # into the ops room
    walk_to(page, ctl, st['door']['x'], st['door']['y'] + 12, stop=8)
    ctl.action(); page.wait_for_timeout(600)
    st = page.evaluate(JS)
    # How-to card first; the timer must not start until it is closed
    page.wait_for_timeout(400); st = page.evaluate(JS)
    eyebrow = page.evaluate("() => (document.querySelector('.card-title span') || {}).textContent || null")
    if st['phase'] != 'ops-intro' or not (eyebrow or '').startswith('How to play'): problems.append(f"{name}: no ops-room How-to card (phase {st['phase']}, card {eyebrow!r})")
    page.screenshot(path=f"{SHOTS}/mil-{name}-2-howto.png")
    page.wait_for_timeout(1500)
    if page.evaluate(JS)['task']: problems.append(f"{name}: tasks arrived while the How-to card was open")
    ctl.dismiss(); page.wait_for_timeout(300)
    if page.evaluate(JS)['phase'] != 'ops': problems.append(f"{name}: sorting game did not start after the How-to card")
    page.wait_for_timeout(1200); page.screenshot(path=f"{SHOTS}/mil-{name}-2-ops.png")
    cur = 1; t0 = time.time(); sorted_words = 0
    while time.time() - t0 < 30:
        st = page.evaluate(JS)
        if st['phase'] != 'ops' or st['overlay']: break
        if st['task']:
            i = TRAYS.index(st['task']['tray'])
            ctl.tray(i, cur); cur = i if not touch else cur; sorted_words += 1
            page.wait_for_timeout(300)
        page.wait_for_timeout(100)
    # commendation card
    t0 = time.time(); got = None
    while time.time() - t0 < 6:
        st = page.evaluate(JS)
        if st['overlay']:
            got = st['title']; page.screenshot(path=f"{SHOTS}/mil-{name}-3-quote.png"); ctl.dismiss(); break
        page.wait_for_timeout(100)
    cards.append(got)
    st = page.evaluate(JS)
    print(f"  {name}: ops sorted={st['sorted']} wrong={st['wrong']} (bot attempts {sorted_words}); final card={got!r}; collected={len(st['collected'])}")
    if st['wrong']: problems.append(f"{name}: {st['wrong']} wrong sorts from a bot that reads the tray")
    quote_label = next(it['label'] for r in cv['roles'] for it in r['items'] if it['id'] == 'commendation')
    if got != quote_label: problems.append(f"{name}: expected the quote card, got {got!r}")
    page.wait_for_selector(".card-header", timeout=5000); page.wait_for_timeout(300)
    status = page.inner_text(".card-header"); missed = page.locator(".card .missed").count()
    print(f"  {name}: summary '{status.splitlines()[-1]}', missed={missed}, time {round(time.time() - t0)}s after ops")
    page.screenshot(path=f"{SHOTS}/mil-{name}-4-summary.png")
    if '14 of 14' not in status or missed: problems.append(f"{name}: summary {status} missed={missed}")
    for e in errs: problems.append(f"{name}: {e}")
    b.close()


def run_signs(p):
    # Every fingerpost shows its name full size, in sign colours, when Jack is close
    b, page, errs = launch(p, {"width": 1280, "height": 720}, False)
    ctl = Keys(page); goto_military(page)
    want = ['DIXIES CORNER', 'FARM 7', 'X-RANGE HILL', 'THE TRAVELATOR']
    st = page.evaluate(JS)
    if st['signs'] != want: problems.append(f"signs: expected {want}, got {st['signs']}")
    if st['label']: problems.append(f"signs: a label shows at the start ({st['label']!r})")
    ctl.steer(1, 0); page.wait_for_timeout(2600); ctl.release()
    for _ in range(2):
        page.wait_for_timeout(200)
        if page.evaluate(JS)['overlay']: ctl.dismiss(); page.wait_for_timeout(300)
    signs = page.evaluate("() => window.__game.scene.getScene('Military').L.signs")
    # waypoints along the track, so the one-axis-at-a-time bot clears tents and walls
    route = {'DIXIES CORNER': [(452, 186)], 'FARM 7': [(656, 122)], 'X-RANGE HILL': [(806, 108)],
             'THE TRAVELATOR': [(840, 160), (1060, 190), (1112, 200)]}
    for sg in signs:
        for (wx, wy) in route[sg['text']]: walk_to(page, ctl, wx, wy, timeout=30, stop=5)
        page.wait_for_timeout(120)
        st = page.evaluate(JS)
        colour = page.evaluate("() => window.__game.scene.getScene('Military').labelText.style.color")
        print(f"  sign {sg['text']!r}: Jack at ({st['x']:.0f},{st['y']:.0f}) label={st['label']!r} colour={colour}")
        if st['label'] != sg['text']: problems.append(f"signs: no label at {sg['text']!r} (got {st['label']!r})")
        elif colour.lower() != '#16141c': problems.append(f"signs: {sg['text']!r} label not in sign colours ({colour})")
        if sg['text'] == 'DIXIES CORNER': page.screenshot(path=f"{SHOTS}/mil-sign.png")
    for e in errs: problems.append(f"signs: {e}")
    b.close()


def run_gate_check(p):
    # The ops door refuses until every primary objective is done
    b, page, errs = launch(p, {"width": 1280, "height": 720}, False)
    ctl = Keys(page); goto_military(page)
    ctl.steer(1, 0); page.wait_for_timeout(2600); ctl.release()
    for _ in range(2):
        page.wait_for_timeout(200)
        if page.evaluate(JS)['overlay']: ctl.dismiss(); page.wait_for_timeout(300)
    st = page.evaluate(JS)
    walk_to(page, ctl, st['door']['x'], st['door']['y'] + 12, timeout=40, stop=8)
    st = page.evaluate(JS); label = st['label']
    ctl.action(); page.wait_for_timeout(500); st2 = page.evaluate(JS)
    print(f"  door before objectives: label={label!r}, phase after Space={st2['phase']}")
    if st2['phase'] != 'map' or label != 'OBJECTIVES FIRST': problems.append("door opened before the objectives were done")
    for e in errs: problems.append(f"gate check: {e}")
    b.close()


with sync_playwright() as p:
    run_full(p, "kb", {"width": 1280, "height": 720}, False)
    run_full(p, "touch", {"width": 640, "height": 360}, True)
    run_signs(p)
    run_gate_check(p)

print("\nPROBLEMS:" if problems else "\nALL CHECKS PASSED")
for x in problems: print(" -", x)
