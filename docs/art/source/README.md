# Style frame source

Python + Pillow scripts that drew the style frames, the helmet logo and the starting sprites in `public/assets/sprites/`.

- `palettes.py`: every colour (also exported to `../art-spec.json`).
- `px.py`: drawing helpers, the 12×18 top-down player template, and `hero(outfit)` for Jack's 24×32 side-view sprites.
- `football_frame.py`, `scene_*.py`: one script per style frame.

To run them, put `PressStart2P.ttf`, `PixelifySans.ttf` and `PixelifySans-Bold.ttf` in `fonts/`. Convert them from the `@fontsource` WOFF files with fontTools. Then run, for example, `python scene_pa.py` and the output goes to `out/`.
