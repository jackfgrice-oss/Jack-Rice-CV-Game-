"""Edge cases the level bots don't reach.

- Replay: every level entered, left with Skip to CV, and entered again starts clean.
- Sound: leaving the Military level mid-rain and turning sound on elsewhere
  does not bring the rain back.
- A card that fires after the level has ended (Skip level) stays closed.
- Focus: losing focus pauses with a notice; with a card open the card stays.
- Portrait phones: turning upright pauses, window focus doesn't resume it,
  a level started upright waits, and turning back resumes.
- Reduced motion: light rain, no fades in the way.
- Blocked localStorage: the game still runs end to end.
- Resizing mid-level keeps the stage and buttons on screen.
- Hub: a double tap starts a level once; a locked pin explains itself on phones.
- Football on touch: switching STICK / D-PAD repeatedly leaves one control
  and correct button clearance after a resize.
- iPhone taps (each touch gets a new id, as on iOS): after a card is closed
  with a tap, map pins and sprint notes still respond; a finger left on the
  joystick when a level is torn down does not lock the map either.
- Touch scrolling: summary cards (one scroll box at least 60% of a phone's
  height, Continue pinned) and the CV page scroll under a finger drag.
- Title screen: shows first (pages here load with ?map), "Why <name>?" takes
  its name from cv.json, an iPhone tap on it opens the map and the next tap
  on a pin still works, Enter/Space start it, Skip to CV works from it, Jack's
  outfit follows the stage under his feet, and the prompt stays clear of the
  corner buttons on phones.
- Mission Operations page: the CV's "Link to Mission Operations" opens it,
  every area and every CV entry it points at shows (text as in cv.json), no
  clearance text, the address shows #mission-operations while it is open,
  Back to CV / Escape / Back to map leave it, a #mission-operations link
  opens it straight away, and on a 360px phone it scrolls with no sideways
  overflow and text of at least 16px.
"""
import json
import os
import re

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:4173/jack-rice-cv-game/")
SHOTS = os.environ.get("SHOTS", "/tmp/playtest-shots"); os.makedirs(SHOTS, exist_ok=True)
problems = []
ALL_DONE = json.dumps({"completed": ["background", "football", "military", "pa"], "playedThrough": True})
SCENES = ["Background", "Football", "Military", "PA"]
SCENE_STATE = """(k) => { const s = window.__game.scene.getScene(k); if (!s || !window.__game.scene.isActive(k)) return null;
  return { collected: s.collected ? s.collected.size : null, finished: s.finished, paused: s.isPaused,
    blur: s.pausedByBlur, card: s.pausedByCard, raining: s.raining, rainAlpha: s.rain ? s.rain.alpha : null,
    rainKey: s.rain ? s.rain.texture.key : null, x: s.player ? s.player.x : (s.jack ? s.jack.x : null) }; }"""


def page_for(p, viewport=None, touch=False, reduced=False, progress=None, block_storage=False):
    b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    kw = dict(viewport=viewport or {"width": 1280, "height": 720})
    if touch: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    if reduced: kw.update(reduced_motion="reduce")
    ctx = b.new_context(**kw)
    if progress: ctx.add_init_script(f"try {{ localStorage.setItem('jrcv:progress:v1', {json.dumps(progress)}); }} catch (e) {{}}")
    if block_storage:
        ctx.add_init_script("""(() => { const no = () => { throw new DOMException('blocked', 'SecurityError'); };
          Object.defineProperty(window, 'localStorage', { get: no, configurable: true }); })();""")
    page = ctx.new_page(); errs = []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") and "GPU stall" not in m.text else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.goto(BASE + "?debug&map")  # straight to the map; test_title covers the title screen
    page.wait_for_function("() => window.__game && window.__game.scene.isActive('Hub')"); page.wait_for_timeout(400)
    return b, page, errs


def enter(page, i):
    page.evaluate("(i) => window.__game.scene.getScene('Hub').activate(i)", i)
    page.wait_for_function("(k) => window.__game.scene.isActive(k)", arg=SCENES[i]); page.wait_for_timeout(500)


def state(page, k):
    return page.evaluate(SCENE_STATE, k)


def close_cards(page):
    for _ in range(4):
        if page.locator(".overlay-fact").count() == 0: return
        page.keyboard.press("Space"); page.wait_for_timeout(250)


def check(cond, msg):
    if not cond: problems.append(msg)
    return cond


def finish(name, b, errs):
    for e in errs: problems.append(f"{name}: {e}")
    b.close()


def test_replay(p):
    b, page, errs = page_for(p, progress=ALL_DONE)
    for i, k in enumerate(SCENES):
        enter(page, i); close_cards(page)
        page.keyboard.down("ArrowRight"); page.wait_for_timeout(1500 if k == "Military" else 700); page.keyboard.up("ArrowRight")
        close_cards(page)
        page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Debrief')"); page.wait_for_timeout(200)
        check(page.locator(".overlay").count() == 0, f"replay {k}: a card survived Skip to CV")
        check(page.locator(".touch-controls").count() == 0, f"replay {k}: touch controls survived Skip to CV")
        page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
        enter(page, i)
        st = state(page, k)
        howto = page.locator(".overlay-fact").count()
        ok = st and st["collected"] == 0 and not st["finished"] and not st["blur"]
        if k == "Military": ok = ok and st["raining"] is False and st["rainAlpha"] == 0
        print(f"  replay {k}: {st} how-to cards open={howto}")
        check(ok, f"replay {k}: second visit not clean: {st}")
        check(howto == (1 if k in ("PA", "Football") else 0), f"replay {k}: {howto} cards open on entry")
        close_cards(page)
        page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Debrief')")
        page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    finish("replay", b, errs)


def test_rain_sound(p):
    b, page, errs = page_for(p, progress=ALL_DONE)
    page.click("#mute"); page.wait_for_timeout(100)  # sound on
    enter(page, 2)
    check(not page.evaluate("() => window.__audio.isRaining()"), "sound: rain playing before the cattle grid")
    page.keyboard.down("ArrowRight"); page.wait_for_timeout(1300); page.keyboard.up("ArrowRight"); page.wait_for_timeout(200)
    raining = page.evaluate("() => window.__audio.isRaining()")
    check(raining, "sound: no rain sound after the cattle grid with sound on")
    close_cards(page)
    page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Debrief')"); page.wait_for_timeout(200)
    check(not page.evaluate("() => window.__audio.isRaining()"), "sound: rain still playing on the CV page")
    page.click("#mute"); page.wait_for_timeout(100); page.click("#mute"); page.wait_for_timeout(100)
    after = page.evaluate("() => window.__audio.isRaining()")
    print(f"  sound: rain after grid={raining}, after leaving and toggling sound on the CV page={after}")
    check(not after, "sound: toggling sound on the CV page restarted the Military rain")
    page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(200)
    page.click("#mute"); page.wait_for_timeout(100); page.click("#mute"); page.wait_for_timeout(100)
    check(not page.evaluate("() => window.__audio.isRaining()"), "sound: toggling sound on the map restarted the rain")
    finish("sound", b, errs)


def test_card_after_finish(p):
    b, page, errs = page_for(p, progress=ALL_DONE)
    enter(page, 1)
    r = page.evaluate("""() => { const s = window.__game.scene.getScene('Football'); s.finish();
      const got = s.collect(s.keys[0]); const card = s.openCard({ eyebrow: 'Test', title: 'late' });
      return { got, card: card === null, facts: document.querySelectorAll('.overlay-fact').length, summary: !!document.querySelector('.card-header') }; }""")
    print(f"  late card: {r}")
    check(r["got"] is False and r["card"] and r["facts"] == 0 and r["summary"], f"late card: a card opened over the summary {r}")
    finish("late card", b, errs)


def test_focus(p):
    b, page, errs = page_for(p, progress=ALL_DONE)
    enter(page, 0)
    page.evaluate("() => window.__game.events.emit('blur')"); page.wait_for_timeout(100)
    st = state(page, "Background"); notice = page.locator(".overlay-fact .fact-title").all_inner_texts()
    check(st["paused"] and notice == ["Paused"], f"focus: blur did not pause with a notice ({st}, {notice})")
    page.evaluate("() => window.__game.events.emit('focus')"); page.wait_for_timeout(100)
    st = state(page, "Background")
    check(not st["paused"] and page.locator(".overlay-fact").count() == 0, f"focus: focus did not resume ({st})")
    page.evaluate("() => { const s = window.__game.scene.getScene('Background'); s.collect(s.keys[0]); }"); page.wait_for_timeout(150)
    page.evaluate("() => window.__game.events.emit('blur')"); page.wait_for_timeout(100)
    cards = page.locator(".overlay-fact").count()
    page.evaluate("() => window.__game.events.emit('focus')"); page.wait_for_timeout(100)
    st = state(page, "Background")
    check(cards == 1 and st["card"] and st["paused"], f"focus: card + blur gave {cards} overlays, state {st}")
    close_cards(page); page.wait_for_timeout(100)
    st = state(page, "Background")
    print(f"  focus: after card + blur + focus + close: {st}")
    check(not st["paused"], f"focus: still paused after closing the card ({st})")
    finish("focus", b, errs)


def test_portrait(p):
    b, page, errs = page_for(p, viewport={"width": 640, "height": 360}, touch=True, progress=ALL_DONE)
    enter(page, 0)
    page.set_viewport_size({"width": 360, "height": 640}); page.wait_for_timeout(300)
    st = state(page, "Background"); rot = page.locator(".rotate").count()
    check(rot == 1 and st["paused"], f"portrait: upright phone not paused ({st}, rotate={rot})")
    page.evaluate("() => window.dispatchEvent(new Event('focus'))"); page.wait_for_timeout(150)
    st = state(page, "Background")
    check(st["paused"], f"portrait: window focus resumed play while upright ({st})")
    page.set_viewport_size({"width": 640, "height": 360}); page.wait_for_timeout(300)
    st = state(page, "Background")
    check(not st["paused"] and page.locator(".rotate").count() == 0, f"portrait: turning back did not resume ({st})")
    # a level started while upright waits for the turn
    page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Debrief')")
    page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    page.set_viewport_size({"width": 360, "height": 640}); page.wait_for_timeout(300)
    enter(page, 1)
    st1 = state(page, "Football")
    page.set_viewport_size({"width": 640, "height": 360}); page.wait_for_timeout(300)
    st2 = state(page, "Football")
    print(f"  portrait: level started upright paused={st1['paused']}, after turning paused={st2['paused']}")
    check(st1["blur"] and not st2["blur"], f"portrait: level started upright: {st1} then {st2}")
    finish("portrait", b, errs)


def test_reduced_motion(p):
    b, page, errs = page_for(p, reduced=True, progress=ALL_DONE)
    enter(page, 2)
    page.keyboard.down("ArrowRight"); page.wait_for_timeout(1000); page.keyboard.up("ArrowRight"); page.wait_for_timeout(1700)
    close_cards(page)
    st = state(page, "Military")
    print(f"  reduced motion: {st['rainKey']} alpha={st['rainAlpha']}")
    check(st["raining"] and st["rainKey"] == "rain_light" and abs(st["rainAlpha"] - 0.5) < 0.01, f"reduced motion: rain {st}")
    finish("reduced motion", b, errs)


def test_blocked_storage(p):
    b, page, errs = page_for(p, block_storage=True)
    enter(page, 0)
    page.evaluate("() => window.__game.scene.getScene('Background').finish()")
    page.wait_for_selector(".card-footer .btn"); page.click(".card-footer .btn")
    page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(300)
    hud = page.evaluate("() => window.__game.scene.getScene('Hub').hud.right.text")
    page.click("#mute"); page.wait_for_timeout(100); label = page.inner_text("#mute")
    print(f"  blocked storage: hub '{hud}', sound button '{label}'")
    check(hud.startswith("1/"), f"blocked storage: progress not kept in memory ({hud})")
    check("ON" in label, f"blocked storage: sound toggle broken ({label})")
    finish("blocked storage", b, errs)


def test_resize(p):
    b, page, errs = page_for(p, progress=ALL_DONE)
    enter(page, 2)
    for w, h in [(800, 450), (1920, 1080), (1024, 768), (640, 360)]:
        page.set_viewport_size({"width": w, "height": h}); page.wait_for_timeout(250)
        r = page.evaluate("""() => { const c = document.querySelector('canvas').getBoundingClientRect(); const g = document.querySelector('.stage-left').getBoundingClientRect();
          return { cw: c.width, ch: c.height, cl: c.left, ct: c.top, gl: g.left, gr: g.right, gb: g.bottom, gt: g.top }; }""")
        inside = r["cl"] >= -1 and r["ct"] >= -1 and r["cl"] + r["cw"] <= w + 1 and r["ct"] + r["ch"] <= h + 1
        buttons = r["gl"] >= r["cl"] - 1 and r["gb"] <= r["ct"] + r["ch"] + 1 and r["gt"] >= r["ct"] - 1
        check(inside and buttons and abs(r["cw"] / r["ch"] - 480 / 270) < 0.02, f"resize {w}x{h}: stage {r}")
    print("  resize: stage and buttons inside the canvas at 4 sizes")
    finish("resize", b, errs)


def test_hub(p):
    b, page, errs = page_for(p, viewport={"width": 640, "height": 360}, touch=True)
    page.evaluate("() => { window.__creates = 0; window.__game.scene.getScene('Background').events.on('create', () => window.__creates++); }")
    page.evaluate("() => { const h = window.__game.scene.getScene('Hub'); h.activate(2); }"); page.wait_for_timeout(200)
    hint = page.evaluate("() => { const h = document.getElementById('hint'); return { text: h.textContent, shown: getComputedStyle(h).display !== 'none' && !h.hidden }; }")
    print(f"  hub: locked pin on a phone -> {hint}")
    check(hint["shown"] and "FIRST" in hint["text"], f"hub: locked pin message not shown on touch ({hint})")
    page.evaluate("() => { const h = window.__game.scene.getScene('Hub'); h.activate(0); h.activate(0); h.activate(1); }")
    page.wait_for_function("() => window.__game.scene.isActive('Background')"); page.wait_for_timeout(600)
    n = page.evaluate("() => window.__creates"); active = page.evaluate("() => window.__game.scene.getScenes(true).map(s => s.scene.key)")
    print(f"  hub: triple activate -> Background created {n}x, active {active}")
    check(n == 1 and active == ["Background"], f"hub: repeated taps started {n} levels ({active})")
    page.screenshot(path=f"{SHOTS}/edge-hub-touch.png")
    finish("hub", b, errs)


def test_controls_toggle(p):
    b, page, errs = page_for(p, viewport={"width": 844, "height": 390}, touch=True, progress=ALL_DONE)
    enter(page, 1); close_cards(page)
    for _ in range(5):
        page.evaluate("() => document.getElementById('ctrl').click()"); page.wait_for_timeout(120)
    page.set_viewport_size({"width": 740, "height": 360}); page.wait_for_timeout(300)
    r = page.evaluate("""() => ({ label: document.getElementById('ctrl').textContent, sticks: document.querySelectorAll('.stick-zone').length,
      pads: document.querySelectorAll('.dpad').length, hasDpad: document.body.classList.contains('has-dpad'),
      right: getComputedStyle(document.documentElement).getPropertyValue('--dpad-right') })""")
    print(f"  controls: after 5 toggles + resize {r}")
    check(r["sticks"] + r["pads"] == 1 and r["hasDpad"] and int(r["right"].strip().rstrip("px") or 0) > 40, f"controls: after toggling {r}")
    finish("controls", b, errs)


class IPhoneTouch:
    """Touches through CDP with a fresh id each time: iOS never reuses touch
    ids, Chromium does, and that difference hid the stuck-pointer bug."""
    def __init__(self, ctx, page):
        self.cdp, self.page, self.id = ctx.new_cdp_session(page), page, 1000

    def start(self, x, y):
        self.id += 7
        self.cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": self.id}]})

    def end(self):
        self.cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

    def tap(self, x, y):
        self.start(x, y); self.page.wait_for_timeout(50); self.end(); self.page.wait_for_timeout(80)

    def drag(self, x, y, dy):
        self.start(x, y)
        for k in range(1, 11):
            self.cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y + k * dy / 10, "id": self.id}]})
            self.page.wait_for_timeout(16)
        self.end(); self.page.wait_for_timeout(400)


PIN_XY = """(i) => { const h = window.__game.scene.getScene('Hub'); const p = h.nodes[i].pin; const c = document.querySelector('canvas').getBoundingClientRect();
  const z = c.width / 480; return [c.left + p.x * z, c.top + (p.y - 6) * z]; }"""
STUCK = "() => window.__game.input.pointers.filter(p => p.id > 0 && (p.active || p.isDown)).length"
ACTIVE = "() => window.__game.scene.getScenes(true).map(s => s.scene.key)"


def test_iphone_taps(p):
    b, page, errs = page_for(p, viewport={"width": 844, "height": 390}, touch=True)
    t = IPhoneTouch(page.context, page)
    t.tap(*page.evaluate(PIN_XY, 0)); page.wait_for_function("() => window.__game.scene.isActive('Background')"); page.wait_for_timeout(500)
    page.evaluate("() => { const s = window.__game.scene.getScene('Background'); s.collect(s.keys[0]); }"); page.wait_for_timeout(250)
    box = page.locator(".overlay-fact .card").bounding_box(); t.tap(box["x"] + box["width"] / 2, box["y"] + 40); page.wait_for_timeout(150)
    check(page.locator(".overlay-fact").count() == 0, "iphone: a tap did not close the card")
    stuck = page.evaluate(STUCK)
    check(stuck == 0, f"iphone: {stuck} touch pointer(s) stuck after closing a card with a tap")
    page.evaluate("() => window.__game.scene.getScene('Background').finish()"); page.wait_for_selector(".card-footer .btn"); page.wait_for_timeout(250)
    bt = page.locator(".card-footer .btn").bounding_box(); t.tap(bt["x"] + bt["width"] / 2, bt["y"] + bt["height"] / 2)
    page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(600)
    t.tap(*page.evaluate(PIN_XY, 1)); page.wait_for_timeout(700)
    first = page.evaluate(ACTIVE)
    print(f"  iphone: after closing a card by tap, one tap on the next pin -> {first}")
    check(first == ["Football"], f"iphone: the next pin did not start its level ({first})")
    # a finger still on the joystick when the level is torn down (Skip to CV)
    page.wait_for_timeout(300)
    zone = page.locator(".stick-zone").bounding_box()
    t.start(zone["x"] + 60, zone["y"] + zone["height"] / 2); page.wait_for_timeout(80)
    page.evaluate("() => document.getElementById('skip').click()"); page.wait_for_selector(".debrief"); page.wait_for_timeout(100)
    t.end(); page.wait_for_timeout(150)
    stuck = page.evaluate(STUCK)
    page.evaluate("() => document.getElementById('skip').click()"); page.wait_for_function("() => window.__game.scene.isActive('Hub')"); page.wait_for_timeout(600)
    t.tap(*page.evaluate(PIN_XY, 1)); page.wait_for_timeout(700)
    after = page.evaluate(ACTIVE)
    print(f"  iphone: finger on the joystick through Skip to CV -> stuck pointers {stuck}, next pin tap -> {after}")
    check(stuck == 0 and after == ["Football"], f"iphone: joystick held through teardown left the map dead ({stuck} stuck, {after})")
    finish("iphone taps", b, errs)


def test_iphone_notes(p):
    b, page, errs = page_for(p, viewport={"width": 844, "height": 390}, touch=True, progress=ALL_DONE)
    t = IPhoneTouch(page.context, page)
    enter(page, 3)
    box = page.locator(".overlay-fact .card").bounding_box(); t.tap(box["x"] + box["width"] / 2, box["y"] + 40); page.wait_for_timeout(300)
    check(page.locator(".overlay-fact").count() == 0, "iphone notes: a tap did not close the How-to card")
    under = page.evaluate("() => window.__game.scene.getScene('PA').tickets.filter(t => t.col > 0 || t.dragging || t.node.depth !== 10).map(t => t.index)")
    check(not under, f"iphone notes: the tap on the card also pressed notes underneath it ({under})")
    note = page.evaluate("""() => { const s = window.__game.scene.getScene('PA'); const c = document.querySelector('canvas').getBoundingClientRect(); const z = c.width / 480;
      const n = s.tickets.find(t => t.col === 0 && t.node.visible && !t.blocked); return { i: n.index, x: c.left + (n.node.x + 12) * z, y: c.top + (n.node.y + 9) * z }; }""")
    t.tap(note["x"], note["y"]); page.wait_for_timeout(400)
    moved = page.evaluate("() => window.__game.scene.getScene('PA').tickets.filter(t => t.col > 0).map(t => t.index)")
    print(f"  iphone notes: after closing the How-to by tap, tapping note {note['i']} moved {moved}")
    check(moved == [note["i"]], f"iphone notes: tapping note {note['i']} moved {moved}")
    # every corner of a note is its own tap target (the hit area used to sit half a note up-left)
    corners = page.evaluate("""() => { const s = window.__game.scene.getScene('PA'); const c = document.querySelector('canvas').getBoundingClientRect(); const z = c.width / 480;
      const W = s.L.note.w, H = s.L.note.h, out = [];
      for (const t of s.tickets.filter(t => t.node.visible)) for (const [fx, fy] of [[0.1, 0.1], [0.9, 0.1], [0.1, 0.9], [0.9, 0.9], [0.5, 0.5]]) {
        const sx = t.node.x + W * fx, sy = t.node.y + H * fy;
        const hits = s.input.manager.hitTest({ x: sx, y: sy }, s.tickets.map(u => u.node), s.cameras.main, []);
        out.push([t.index, fx, fy, hits.map(h => s.tickets.find(u => u.node === h).index)]); }
      return out; }""")
    wrong = [(i, fx, fy, h) for i, fx, fy, h in corners if i not in h]
    print(f"  iphone notes: {len(corners) - len(wrong)}/{len(corners)} note corners and centres hit their own note")
    check(not wrong, f"iphone notes: taps miss their note at {wrong[:4]}")
    finish("iphone notes", b, errs)


def test_touch_scroll(p):
    b, page, errs = page_for(p, viewport={"width": 667, "height": 375}, touch=True, progress=ALL_DONE)
    t = IPhoneTouch(page.context, page)
    enter(page, 3)
    page.evaluate("() => { const s = window.__game.scene.getScene('PA'); s.activeCard?.discard(); s.finish(); }"); page.wait_for_timeout(400)
    for label, sel in (("summary card", ".summary-scroll"), ("CV page", ".page")):
        if label == "CV page":
            page.evaluate("() => document.getElementById('skip').click()"); page.wait_for_selector(".debrief"); page.wait_for_timeout(300)
        box = page.locator(sel).first.bounding_box()
        t.drag(box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.75, -150)
        top = page.locator(sel).first.evaluate("e => e.scrollTop")
        print(f"  touch scroll: {label} scrollTop after a drag = {top}")
        if label == "summary card":
            h = page.locator(sel).first.evaluate("e => e.clientHeight")
            check(h >= 0.6 * 375, f"touch scroll: summary scroll area only {h}px tall on a 375px-high phone")
        check(top > 50, f"touch scroll: {label} did not scroll under a finger ({top})")
    finish("touch scroll", b, errs)


def test_title(p):
    import json as _json
    name = _json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'content', 'cv.json')))['meta']['name']
    title_url = BASE + "?debug&reset"
    for vp in ({"width": 844, "height": 390}, {"width": 568, "height": 320}):
        b = p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport=vp, device_scale_factor=2, is_mobile=True, has_touch=True)
        page = ctx.new_page(); errs = []
        page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
        page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.goto(title_url); page.wait_for_function("() => window.__game && window.__game.scene.isActive('Title')"); page.wait_for_timeout(600)
        info = page.evaluate("""() => { const r = (e) => e.getBoundingClientRect(); const b = r(document.querySelector('.title-cta')), g = r(document.querySelector('.stage-left'));
          return { label: document.querySelector('.title-cta').textContent, h1: (document.querySelector('h1.sr-only') || {}).textContent,
                   overlap: !(g.right <= b.left || g.left >= b.right || g.bottom <= b.top || g.top >= b.bottom), btn: [b.left, b.top, b.width, b.height] }; }""")
        check(info["label"] == f"Why {name}?", f"title {vp['width']}: prompt reads {info['label']!r}")
        check(bool(info["h1"]), f"title {vp['width']}: no heading for screen readers")
        check(not info["overlap"], f"title {vp['width']}: the prompt overlaps the Skip/sound buttons")
        check(info["btn"][3] >= 44, f"title {vp['width']}: prompt tap target only {info['btn'][3]}px tall")
        # Jack's outfit follows the stage under his feet
        outfits = page.evaluate("""() => { const s = window.__game.scene.getScene('Title'); const out = [];
          for (const k of [0, 1, 2, 3]) { s.walked = s.dist = k * s.layout.stageWidth + 10; s.scroll(0); out.push([s.stage, s.jack.texture.key]); }
          s.walked = s.dist = 0; s.scroll(0); return out; }""")
        want = [["background", "jack_casual"], ["football", "jack_football"], ["military", "jack_military"], ["pa", "jack_suit"]]
        check(outfits == want, f"title {vp['width']}: outfits by stage {outfits}")
        t = IPhoneTouch(ctx, page)
        x, y, w, h = info["btn"]
        t.tap(x + w / 2, y + h / 2)
        page.wait_for_function("() => window.__game.scene.isActive('Hub')", timeout=3000); page.wait_for_timeout(600)
        stuck = page.evaluate(STUCK)
        t.tap(*page.evaluate(PIN_XY, 0)); page.wait_for_timeout(800)
        after = page.evaluate(ACTIVE)
        print(f"  title {vp['width']}x{vp['height']}: prompt {info['label']!r}, outfits ok={outfits == want}, tap -> map, stuck={stuck}, first pin tap -> {after}")
        check(stuck == 0 and after == ["Background"], f"title {vp['width']}: after the title, the first pin tap gave {after} (stuck {stuck})")
        if vp["width"] == 844: page.screenshot(path=f"{SHOTS}/edge-title-phone.png")
        finish(f"title {vp['width']}", b, errs)
    # keyboard on desktop, Skip to CV from the title, reduced motion
    for reduced in (False, True):
        b = p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, reduced_motion="reduce" if reduced else "no-preference")
        page = ctx.new_page(); errs = []
        page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
        page.goto(title_url); page.wait_for_function("() => window.__game && window.__game.scene.isActive('Title')"); page.wait_for_timeout(500)
        if not reduced:
            page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Debrief')", timeout=3000)
            page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Hub')", timeout=3000)
            page.goto(title_url); page.wait_for_function("() => window.__game && window.__game.scene.isActive('Title')"); page.wait_for_timeout(500)
        page.keyboard.press("Space" if reduced else "Enter")
        try:
            page.wait_for_function("() => window.__game.scene.isActive('Hub')", timeout=3000); ok = True
        except Exception:
            ok = False
        print(f"  title desktop{' (reduced motion)' if reduced else ''}: {'Space' if reduced else 'Enter'} -> map {ok}" + ("" if reduced else ", Skip to CV -> CV page -> map ok"))
        check(ok, f"title desktop: {'Space' if reduced else 'Enter'} did not open the map")
        if not reduced: page.screenshot(path=f"{SHOTS}/edge-title-desktop.png")
        finish("title desktop", b, errs)


MOPS_TEXT_MIN_FONT = """() => { const root = document.querySelector('.mops'); let min = 999;
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const t = w.currentNode; if (!t.textContent.trim()) continue;
    const el = t.parentElement; if (el.closest('.sr-only') || el.closest('button') || el.closest('.btn')) continue;
    min = Math.min(min, parseFloat(getComputedStyle(el).fontSize)); }
  return min; }"""


def mops_expected():
    cv = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "content", "cv.json")))
    items = {i["id"]: i for r in cv["roles"] for i in r.get("items", [])}
    items.update({i["id"]: i for i in cv["missionOps"].get("items", [])})
    roles = {r["id"]: r for r in cv["roles"]}
    quals = {q["id"]: q for q in cv["qualifications"]}
    want = [cv["missionOps"]["intro"]]
    for g in cv["missionOps"]["groups"]:
        want.append(g["title"])
        for a in g["areas"]:
            want += [a["title"], a["summary"]] + a.get("skills", [])
            for ref in a["evidence"]:
                if "item" in ref: want += [items[ref["item"]]["label"], items[ref["item"]]["detail"]]
                if "role" in ref: want += [roles[ref["role"]]["title"], roles[ref["role"]].get("description", "")]
                if "qualification" in ref: want += [quals[ref["qualification"]]["title"]]
    return [w for w in want if w]


def test_mission_ops(p):
    want = mops_expected()
    hash_ = "() => window.location.hash"
    # desktop: CV -> link -> page -> contents jump -> Back to CV; Escape
    b, page, errs = page_for(p)
    page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Debrief')")
    link = page.locator(".debrief .mops-link")
    label, href = link.text_content(), link.get_attribute("href")
    check(label == "Link to Mission Operations", f"mission ops: CV button reads {label!r}")
    check(href == "#mission-operations", f"mission ops: CV button href {href!r}")
    link.click(); page.wait_for_function("() => window.__game.scene.isActive('MissionOps')", timeout=3000); page.wait_for_timeout(200)
    text = page.inner_text(".mops")
    norm = lambda s: " ".join(s.split())
    missing = [w for w in want if norm(w).lower() not in norm(text).lower()]  # h2 is upper-cased by CSS
    check(not missing, f"mission ops: missing from the page: {[m[:40] for m in missing[:4]]}")
    banned = [w for w in ("clearance", "itar", "export control") if re.search(rf"\b{w}\b", text, re.I)]
    check(not banned, f"mission ops: page mentions {banned}")
    check(page.evaluate(hash_) == "#mission-operations", f"mission ops: address hash {page.evaluate(hash_)!r} while open")
    focused = page.evaluate("() => document.activeElement && document.activeElement.id")
    check(focused == "mops-title", f"mission ops: focus on {focused!r}, not the heading")
    areas = page.locator(".mops-toc a").count()
    page.locator(".mops-toc a").last.click(); page.wait_for_timeout(200)
    # the last area is at the top, or as near as the end of the page allows
    jump, at_end = page.evaluate("""() => { const a = document.querySelectorAll('.mops-area'), m = document.querySelector('.mops');
      return [Math.round(a[a.length - 1].getBoundingClientRect().top), m.scrollTop + m.clientHeight >= m.scrollHeight - 2]; }""")
    check((abs(jump) < 40 or (at_end and 0 <= jump < 720)) and page.evaluate(hash_) == "#mission-operations", f"mission ops: contents link left the area at {jump}px / hash {page.evaluate(hash_)!r}")
    page.screenshot(path=f"{SHOTS}/edge-mops-desktop-end.png")
    page.locator(".mops-back").first.click(); page.wait_for_function("() => window.__game.scene.isActive('Debrief')", timeout=3000)
    after = page.evaluate(hash_)
    check(after == "", f"mission ops: hash {after!r} left after Back to CV")
    page.locator(".debrief .mops-link").click(); page.wait_for_function("() => window.__game.scene.isActive('MissionOps')", timeout=3000)
    page.evaluate("() => document.querySelector('.mops').scrollTop = 0"); page.wait_for_timeout(150)
    page.screenshot(path=f"{SHOTS}/edge-mops-desktop.png")
    page.keyboard.press("Escape"); page.wait_for_function("() => window.__game.scene.isActive('Debrief')", timeout=3000)
    print(f"  mission ops desktop: button {label!r} -> page, {len(want)} strings all shown={not missing}, {areas} contents links, jump {jump}px, Back/Escape -> CV, hash cleared={after == ''}")
    finish("mission ops desktop", b, errs)

    # a #mission-operations link opens the page directly; Back to map leaves it
    b, page, errs = page_for(p)
    page.goto(BASE + "?debug#mission-operations")
    try:
        page.wait_for_function("() => window.__game && window.__game.scene.isActive('MissionOps')", timeout=4000); direct = True
    except Exception:
        direct = False
    check(direct, "mission ops: #mission-operations did not open the page")
    if direct:
        skip = page.text_content("#skip")
        page.click("#skip"); page.wait_for_function("() => window.__game.scene.isActive('Hub')", timeout=3000)
        check(page.evaluate(hash_) == "", "mission ops: hash left after Back to map")
        print(f"  mission ops deep link: opens directly, corner button {skip!r} -> map")
    finish("mission ops deep link", b, errs)

    # 360px phone: tap the link, finger-scroll, no sideways overflow, 16px text
    b, page, errs = page_for(p, viewport={"width": 360, "height": 640}, touch=True)
    t = IPhoneTouch(page.context, page)
    page.evaluate("() => document.getElementById('skip').click()"); page.wait_for_selector(".debrief"); page.wait_for_timeout(300)
    # upright phone: the CV page is not hidden by the rotate prompt, the corner
    # buttons sit in the screen's corner, and the map's hint is gone
    upright = page.evaluate("""() => { const r = document.querySelector('.rotate'); const s = document.getElementById('skip').getBoundingClientRect();
      const h = document.getElementById('hint'); return { rotate: !!r && getComputedStyle(r).display !== 'none',
      skipBottom: Math.round(innerHeight - s.bottom), skipLeft: Math.round(s.left), hint: !h.hidden }; }""")
    check(not upright["rotate"], "mission ops phone: the rotate prompt covers the CV page")
    check(0 <= upright["skipBottom"] <= 30 and upright["skipLeft"] <= 20, f"mission ops phone: corner buttons not in the corner {upright}")
    check(not upright["hint"], "mission ops phone: the map's hint stays over the CV page")
    page.screenshot(path=f"{SHOTS}/edge-cv-phone-upright.png")
    box = page.locator(".debrief .mops-link").bounding_box()
    check(box["height"] >= 44 and box["x"] + box["width"] <= 360, f"mission ops phone: CV button box {box}")
    t.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.wait_for_function("() => window.__game.scene.isActive('MissionOps')", timeout=3000); page.wait_for_timeout(300)
    page.screenshot(path=f"{SHOTS}/edge-mops-phone-1.png")
    sel = ".mops"
    pb = page.locator(sel).bounding_box()
    t.drag(pb["x"] + pb["width"] / 2, pb["y"] + pb["height"] * 0.75, -200)
    top = page.locator(sel).evaluate("e => e.scrollTop")
    over = page.locator(sel).evaluate("e => e.scrollWidth - e.clientWidth")
    mf = page.evaluate(MOPS_TEXT_MIN_FONT)
    check(top > 50, f"mission ops phone: page did not scroll under a finger ({top})")
    check(over <= 0, f"mission ops phone: {over}px sideways overflow")
    check(mf >= 16, f"mission ops phone: smallest text {mf}px")
    h = page.locator(sel).evaluate("e => e.scrollHeight")
    for i, y in enumerate((900, 2400)):
        page.locator(sel).evaluate(f"e => e.scrollTop = {y}"); page.wait_for_timeout(100)
        page.screenshot(path=f"{SHOTS}/edge-mops-phone-{i + 2}.png")
    rot = page.evaluate("() => { const r = document.querySelector('.rotate'); return !!r && getComputedStyle(r).display !== 'none'; }")
    check(not rot, "mission ops phone: the rotate prompt covers the Mission Operations page")
    print(f"  mission ops phone: CV upright {upright}, tap -> page, drag scrollTop={top}, overflow={over}px, min font={mf}px, page height {h}px")
    finish("mission ops phone", b, errs)


with sync_playwright() as p:
    for t in (test_replay, test_rain_sound, test_card_after_finish, test_focus, test_portrait, test_reduced_motion,
              test_blocked_storage, test_resize, test_hub, test_controls_toggle, test_iphone_taps, test_iphone_notes,
              test_touch_scroll, test_title, test_mission_ops):
        print(t.__name__)
        try:
            t(p)
        except Exception as e:  # keep going: report every failing case
            problems.append(f"{t.__name__}: crashed: {str(e).splitlines()[0]}")

print("\nPROBLEMS:" if problems else "\nALL CHECKS PASSED")
for x in problems: print(" -", x)
