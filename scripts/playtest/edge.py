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
"""
import json
import os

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
    page.goto(BASE + "?debug")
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
        check(howto == (1 if k == "PA" else 0), f"replay {k}: {howto} cards open on entry")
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


with sync_playwright() as p:
    for t in (test_replay, test_rain_sound, test_card_after_finish, test_focus, test_portrait, test_reduced_motion,
              test_blocked_storage, test_resize, test_hub, test_controls_toggle):
        print(t.__name__)
        try:
            t(p)
        except Exception as e:  # keep going: report every failing case
            problems.append(f"{t.__name__}: crashed: {str(e).splitlines()[0]}")

print("\nPROBLEMS:" if problems else "\nALL CHECKS PASSED")
for x in problems: print(" -", x)
