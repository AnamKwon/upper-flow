---
name: upper-finish
description: Render, export and verify visual work, including Blender stills and video, web pages and posters. Use for the last stage of upper-flow, interrupted renders, 최종 렌더, 마무리 and 납품 확인.
---

# Finish

Scripts are in `../upper-flow/scripts`.

## Rendering

- Start the final render when shape, framing and action are confirmed. In Blender Python, `final.py model.blend MINUTES --video CAM --still CAM:FRAME` measures the scene and chooses settings. Use `--video @timeline` to follow saved camera cuts. A named CAM fixes one viewpoint across the film. Pass `--video-size WxH` matching the intended film aspect ratio. Unless the brief fixes the still, select a frame that explains the action and subject together. Reserve time for verification.
- While rendering, examine the first completed frames in `frames/`. Use `done.py clock` to check progress or detect a stopped render. A playable preview may repeat frames. If `final.py` reports PREVIEW, resume on the unchanged scene with the remaining time and the same camera and dimensions. If the still is ready, pass only the video options. Verify all frames completed before delivery. Use `--frames 27-34` only when a correction is confined to that interval. A global change needs fresh frames throughout.
- If slow, simplify costly volumes, tiny lights or layers of glass while preserving the subject. Check resolution, noise, motion and timing in the delivered file. Match the still, video, editable model and source to the same revision.

## Delivery

1. Reopen the exported result from a clean start. Use it as the recipient would. Decode video and check frame count, inspect the final still at size, or exercise the full page journey including recovery. Keep the source and assets needed to reproduce the result.
2. Run `python3 done.py check FILES... --src SOURCES...` in the work folder. List live page files together, e.g. `check index.html app.js style.css`. For rendered files use e.g. `check model.blend hero.png --src build.py`. Use `--same FILE` only for an older export you verified is unaffected by the edit. Follow unresolved findings through upper-inspect. If anything changes afterwards, repeat the affected checks and run the command again on the final files. A file check cannot establish visual quality or behavior.
3. When time runs out with open issues, report incomplete work and its limits. Remove only your own disposable scratch files if appropriate. Leave user files and requested evidence intact. Report the result, what you verified, consequential assumptions and any remaining limitations. Be explicit about example data, local storage and untested features where relevant.
