import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import time, json
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:4173/jack-rice-cv-game/")
SHOTS = os.environ.get("SHOTS", "/tmp/playtest-shots"); os.makedirs(SHOTS, exist_ok=True)
problems = []
cv = json.load(open(ROOT / "content" / "cv.json"))

JS_STATE = """() => { const s = window.__game.scene.getScene('Background');
  if (!s || !s.player) return null;
  return { x: s.player.x, y: s.player.y, grounded: s.player.body.blocked.down || s.player.body.touching.down,
    collected: [...s.collected], fails: s.failStreak, cp: s.checkpoint.x, paused: s.isPaused,
    overlay: !!document.querySelector('.overlay'), summary: !!document.querySelector('.card-header'),
    title: (document.querySelector('.fact-title')||{}).textContent || null,
    hud: null,
    skipVisible: !!(document.querySelector('#skip-level') && !document.querySelector('#skip-level').hidden) }; }"""

def launch(p, viewport, touch):
    b = p.chromium.launch(args=["--no-sandbox"])
    kw = dict(viewport=viewport)
    if touch: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = b.new_context(**kw)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type in ("error","warning") and "GPU stall" not in m.text else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    return b, page, errs

def start_level(page):
    page.goto(BASE + "?reset&debug&map")
    page.wait_for_function("() => window.__game && window.__game.scene.getScenes(true).some(s => s.scene.key === 'Hub')")
    page.wait_for_timeout(300)

class Keys:
    def __init__(s, page): s.page = page
    def enter_level(s): s.page.keyboard.press("Space")
    def hold_right(s): s.page.keyboard.down("ArrowRight")
    def release(s): s.page.keyboard.up("ArrowRight")
    def jump(s): s.page.keyboard.press("Space")
    def dismiss(s): s.page.keyboard.press("Space")

class Touch:
    def __init__(s, page): s.page = page
    def enter_level(s):
        x, y = s.page.evaluate("() => { const p = window.__game.scene.getScene('Hub').nodes[0].pin; const r = document.querySelector('canvas').getBoundingClientRect(); const z = r.width / 480; return [r.left + p.x * z, r.top + (p.y - 4) * z]; }")
        s.page.touchscreen.tap(x, y)
    def _box(s, sel):
        b = s.page.locator(sel).bounding_box(); return (b["x"] + b["width"]/2, b["y"] + b["height"]/2)
    def hold_right(s):
        x, y = s._box(".dir-right"); s.page.mouse.move(x, y); s.page.mouse.down()
    def release(s): s.page.mouse.up()
    def jump(s):
        x, y = s._box(".touch-action"); s.page.touchscreen.tap(x, y)
    def dismiss(s): s.page.touchscreen.tap(320, 60)

def play(page, ctl, name, shots=True):
    layout = page.evaluate("() => window.__game.scene.getScene('Background').layout")
    ground = layout['ground']
    blockers = [s for s in layout['solids'] if s['kind'] != 'awning']
    raised = [pk for pk in layout['pickups'] if pk['y'] < ground - 10]
    t0 = time.time(); cards = []; shot_done = set(); last_jump = 0
    ctl.hold_right()
    while time.time() - t0 < 120:
        st = page.evaluate(JS_STATE)
        if st is None: break
        if st['summary']: break
        if st['overlay']:
            if st['title'] and (not cards or cards[-1] != st['title']): cards.append(st['title'])
            if shots and st['title'] and 'card' not in shot_done:
                page.screenshot(path=f"{SHOTS}/bg-{name}-2-factcard.png"); shot_done.add('card')
            if shots and st['title'] == 'Profile' and 'profile' not in shot_done:
                page.screenshot(path=f"{SHOTS}/bg-{name}-4-profile.png"); shot_done.add('profile')
            page.wait_for_timeout(150); ctl.dismiss(); page.wait_for_timeout(120); continue
        x = st['x']
        if shots and x > 700 and 'gym' not in shot_done:
            page.screenshot(path=f"{SHOTS}/bg-{name}-3-gym.png"); shot_done.add('gym')
        now = time.time()
        want = False
        for b in blockers:
            if 8 <= b['x'] - x <= 36 and st['y'] > b['y']: want = True
        for pk in raised:
            if pk['key'] in st['collected']: continue
            ahead = pk['x'] - x
            if pk['y'] < 150:
                if 26 <= ahead <= 40: want = True
            elif 0 <= ahead <= 48: want = True
        if want and st['grounded'] and now - last_jump > 0.3:
            ctl.jump(); last_jump = now
        page.wait_for_timeout(30)
    ctl.release()
    st = page.evaluate(JS_STATE)
    elapsed = time.time() - t0
    return dict(elapsed=round(elapsed, 1), cards=cards, collected=sorted(st['collected']) if st else None, fails=st['fails'] if st else None)

def check_summary(page, name):
    page.wait_for_selector(".card-header", timeout=3000)
    status = page.inner_text(".card-header")
    missed = page.locator(".card .missed").count()
    page.screenshot(path=f"{SHOTS}/bg-{name}-5-summary.png")
    return status, missed

def run_full(p, name, viewport, touch):
    b, page, errs = launch(p, viewport, touch)
    ctl = Touch(page) if touch else Keys(page)
    start_level(page); ctl.enter_level()
    page.wait_for_function("() => window.__game.scene.isActive('Background')"); page.wait_for_timeout(400)
    page.screenshot(path=f"{SHOTS}/bg-{name}-1-start.png")
    if touch:
        for sel in (".dir-left", ".dir-right", ".touch-action"):
            if page.locator(sel).count() != 1: problems.append(f"{name}: missing touch control {sel}")
    else:
        if page.locator(".touch-controls").count(): problems.append(f"{name}: touch controls shown on a non-touch device")
    res = play(page, ctl, name)
    print(f"  {name}: {res}")
    if len(res['collected'] or []) != 6: problems.append(f"{name}: collected {res['collected']}")
    expect_cards = ['Trait','Qualification'] # loose check: role card + profile seen
    role_title = next(r['title'] for r in cv['roles'] if r['id']=='dw-sales')
    if role_title not in res['cards']: problems.append(f"{name}: role card not shown")
    if res['cards'][-1] != 'Profile': problems.append(f"{name}: profile not shown at the flag ({res['cards'][-1:]})")
    if res['fails']: problems.append(f"{name}: bot fell {res['fails']} times")
    status, missed = check_summary(page, name)
    print(f"  {name}: summary '{status}', missed={missed}")
    if '6 of 6' not in status or missed: problems.append(f"{name}: summary {status} missed={missed}")
    # min font check in card
    mf = page.evaluate("""() => { let m = 999; document.querySelectorAll('.card *').forEach(e => { if (e.closest('button')) return; if (e.children.length===0 && e.textContent.trim()) m = Math.min(m, parseFloat(getComputedStyle(e).fontSize)); }); return m; }""")
    if mf < 16: problems.append(f"{name}: font {mf}px")
    page.click(".card-footer .btn"); page.wait_for_timeout(600)
    unlocked = page.evaluate("() => window.__game.scene.getScene('Hub').nodes.filter(n => n.unlocked).length")
    if unlocked != 2: problems.append(f"{name}: after level, {unlocked} unlocked")
    for e in errs: problems.append(f"{name}: {e}")
    b.close()

def run_fail(p):
    b, page, errs = launch(p, {"width": 1280, "height": 720}, False)
    ctl = Keys(page); start_level(page); ctl.enter_level()
    page.wait_for_function("() => window.__game.scene.isActive('Background')"); page.wait_for_timeout(300)
    # collect the first token, then fail twice (there are no pits in this level,
    # so call the shared fall() the other levels will use)
    ctl.hold_right(); page.wait_for_timeout(900); ctl.jump(); page.wait_for_timeout(600); ctl.release()
    st = page.evaluate(JS_STATE)
    if st['overlay']: ctl.dismiss(); page.wait_for_timeout(200)
    for attempt in range(2):
        page.evaluate("() => window.__game.scene.getScene('Background').fall()"); page.wait_for_timeout(600)
        st = page.evaluate(JS_STATE)
        print(f"  fail run attempt {attempt+1}: fails={st['fails']}, respawn x={st['x']:.0f}, cp={st['cp']}, collected={st['collected']}, skipVisible={st['skipVisible']}")
        if abs(st['x'] - st['cp']) > 5: problems.append(f"fail run: respawned at {st['x']}")
        if attempt == 0 and st['skipVisible']: problems.append("skip shown after one fail")
    if not st['skipVisible']: problems.append("skip not shown after two fails")
    if st['collected'] != ['tagline:0']: problems.append(f"fail run: collected changed {st['collected']}")
    page.screenshot(path=f"{SHOTS}/bg-fail-skip.png")
    # pause on blur
    page.evaluate("() => window.dispatchEvent(new Event('blur'))"); page.wait_for_timeout(200)
    paused = page.evaluate(JS_STATE)['paused']; notice = page.locator("text=Paused").count()
    page.evaluate("() => window.dispatchEvent(new Event('focus'))"); page.wait_for_timeout(200)
    resumed = not page.evaluate(JS_STATE)['paused']
    print(f"  blur: paused={paused}, notice={notice}, resumed={resumed}")
    if not (paused and notice and resumed): problems.append("blur pause failed")
    # skip level
    page.click("#skip-level"); status, missed = check_summary(page, "skip")
    print(f"  skip level: '{status}', missed={missed}")
    if '1 of 6' not in status or missed != 5: problems.append(f"skip summary wrong: {status} {missed}")
    for e in errs: problems.append(f"fail run: {e}")
    b.close()

def run_portrait(p):
    # A portrait phone gets the rotate prompt and the game sleeps; Skip to CV still works.
    b, page, errs = launch(p, {"width": 360, "height": 640}, True)
    page.goto(BASE + "?reset&debug&map"); page.wait_for_timeout(1500)
    prompt = page.locator(".rotate").count()
    page.click("#skip"); page.wait_for_timeout(500)
    debrief = page.locator(".debrief").count()
    page.set_viewport_size({"width": 640, "height": 360}); page.wait_for_timeout(500)
    prompt_after = page.locator(".rotate").count()
    print(f"  portrait: prompt={prompt}, skip->debrief={debrief}; after rotate: prompt={prompt_after}")
    if not (prompt and debrief and not prompt_after): problems.append("portrait handling failed")
    for e in errs: problems.append(f"portrait: {e}")
    b.close()

with sync_playwright() as p:
    run_full(p, "kb", {"width": 1280, "height": 720}, False)
    run_full(p, "touch", {"width": 640, "height": 360}, True)   # a phone held sideways
    run_portrait(p)
    run_fail(p)

print("\nPROBLEMS:" if problems else "\nALL CHECKS PASSED")
for x in problems: print(" -", x)
