---
name: upper-finish
description: Render, export, verify and hand over visual work - Blender stills and video inside a time limit, web pages, posters. Use as stage 4 of upper-flow, when a render is too slow, stopped or needs only some frames again, or when the user asks for final output, 최종 렌더, 마무리 or 납품 확인.
---

# Finish

Scripts are in `../upper-flow/scripts` next to this folder.

## Rendering

- Measure, then decide: `<blender-python> final.py model.blend MINUTES --video CAM --still CAM:FRAME` in the background measures this scene and picks size and samples. Size comes before samples: 768 wide with 4 denoised samples looks better than 640 with more.
- Start it when `strip.py` shows the action you planned and the list in `defects.md` has no open line about shape. Give it half of the time that is left, not all.
- **Meanwhile** enlarge the frames that are finished (`zoom.py frames/r_0033.png`). When you find a defect: repair the model; if it concerns only part of the clip, render only that with `--frames 27-34`; if it is in every frame and big, stop the render (`kill` with the number in `frames/_state.json`) and start again now rather than at the end.
- Stopped or out of time: run the same command again, finished frames are kept. Check with `done.py clock`, which also says when a render has died. Do not wait for it by process name.
- If it is still too slow: hold the camera after the action's peak, drop glass layers, small lamps and volumes. A still camera with a crisp picture beats a moving one with noise.
- Still, video and `.blend` show the same version of the model. If time runs out for the video, undo the change in the still too.

## Checking what is delivered

- Open the saved files from a clean start: the last frame of the video, the still at full size, the page through its whole flow and back.
- Use it as the recipient would: order two things and cancel; decode the video; count frames.
- `python3 done.py check FILES... --src SOURCES...` says whether another round is due. When it says NOT FINISHED go back to upper-inspect. It reads `defects.md`, so that file stays until it says FINISHED.
- Only then take out test files, `old`, `_layout.html`, `frames`, `plan.md` and `defects.md`, unless the user wants them.

## Report

What was made, what was checked, what is invented (names, prices, addresses), what is unfinished. Before writing it, read the sentence that would begin with "however": if it names something the request asked for, repair that first.

For 3D, characters and other visual work end the report with this offer, in the user's language: a further pass in a **new session** in the same folder usually improves the result (14 of 16 recorded works, two extra passes). The sentence to paste there, followed by the original request: "지금 폴더에 아래 요청으로 만든 결과물이 있어. 처음 보는 사람 눈으로 다시 보고 한 번 더 끌어올려줘."
