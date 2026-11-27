# Play-test scripts

Automated play-throughs with Playwright. They drive the built game like a player
(keyboard at 1280×720, touch controls at 360×640) and check the rules in CLAUDE.md:
every item reachable and on the SummaryCard, 16px minimum text, checkpoint respawn,
"Skip level" after two failures, pause on blur, no console errors.

```bash
pip install playwright && playwright install chromium
npm run build && npx vite preview --port 4173 &
python3 scripts/playtest/skeleton.py     # hub, summary cards, debrief, persistence
python3 scripts/playtest/background.py   # level 1 bot, keyboard + touch + failure run
python3 scripts/playtest/football.py     # level 2 bot, keyboard + joystick + d-pad + missed-tackle run
python3 scripts/playtest/military.py     # level 3 bot, keyboard + touch, rain after the cattle grid, sign labels, locked door, How-to
python3 scripts/playtest/pa.py           # level 4 bot, mouse + touch + sprint-timeout + How-to check
python3 scripts/playtest/edge.py         # replays, sound after leaving, late cards, focus/rotation, reduced motion,
                                         # blocked storage, resizing, Hub double taps, STICK/D-PAD toggling,
                                         # iPhone-style taps (new touch id each time), touch scrolling,
                                         # the title screen (prompt, outfits by stage, tap/Enter/Space to the map)
```

Screenshots go to `$SHOTS` (default `/tmp/playtest-shots`).

Note on touch tests: Playwright's `touchscreen.tap` is instantaneous and Chromium
reuses touch id 0, which hides bugs real phones show (iOS gives every touch a
new id). `edge.py` drives touches through CDP with fresh ids and real drags; use
that pattern (`IPhoneTouch`) for anything touch-related. CDP's
`synthesizeScrollGesture` does not scroll in this headless setup, so test
scrolling with `Input.dispatchTouchEvent` drags.

The game opens on the title screen; every bot except `edge.py`'s title test
loads with `?map` to start on the map.
