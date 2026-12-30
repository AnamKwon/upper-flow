---
name: upper-inspect
description: Find and repair the largest visible or functional defect in a 3D render, animation, poster or web page. Use in upper-flow and for requests to review or improve a result, 점검, 다듬어줘 or 한 번 더.
---

# Inspect and repair

Look at the actual output before its source. As a stranger, what would you think this is and how would you use it? Compare that reading to the brief. Name the most important gap. Distinguish a missing feature from a feature nobody can see or reach. Scripts are in `../upper-flow/scripts`.

**Returning to an existing design?** Start with the actual piece at audience size. Delay reading the source and previous notes. Name the first thing you notice, the decision it suggests and what might be misunderstood. Compare that reading with the request. Check the distinctive feature up close. Decide what must survive the edit. Try one materially different treatment for the weakest area while keeping the original available. Put the two versions side by side at the same scale and keep the one that communicates best.

## Find evidence

Use the views you have. Capture the decisive missing view or state, grouping related checks on one small board. Open important crops individually. If a tool omits images or reports an output limit, reopen the missing view at a smaller size before judging it.

- **3D.** Check silhouette and construction from neutral `views.py` angles. Can the recipient also see the requested features in the delivered view? If one is partly hidden, try another pose or angle. For a quick diagnostic run Blender Python on `framing.py model.blend --visible "exact mesh name" "second mesh"`. It reports first hits and blockers in the saved pose. Confirm with the actual render, especially through glass. Inspect contact and load paths from a second angle. For moving parts test the farthest reach, grip, gravity and clearance independently with `strip.py`, `framing.py` and `loose.py` as applicable. Compare any warning with the picture and geometry.
- With a plain, single-material studio backdrop, compare light and separation cheaply before the expensive render. Use Blender Python on `proof.py model.blend "exact backdrop object name" proof.png`. Inspect the sheet once for fine connections, background separation, highlights and markings. Keep A if strongest. B and C give absolute EV and linear base colour (roughness .72). Apply the selected treatment in the saved scene and build.
- For an existing object, a problem seen only in the hero may be lighting. Keep geometry, pose and framing steady for a paired material and lighting preview. Preserve highlight shape, clear boundaries and texture scale. For age, compare a protected face, a rubbed edge and an exposed joint. Follow contact patterns. Avoid losing convincing texture in a global adjustment.
- **Web.** Follow `../upper-flow/references/web.md`. Try to complete the main task from the phone screen without remembering details from another view. Check the affected state after an earlier choice changes and after reload.
- **Poster, still or video.** Inspect the thumbnail, the full output and the hardest crop or peak frame. Check silhouette, text, seams and what overlaps. Use `zoom.py` if needed. For Clay follow the look sheet procedure in `clay.md`.

## Resolve the gap

Keep a short `defects.md` in the work folder. Preserve existing user files. Record what you can support:

`- [ ] where | what it looks like or does | expected | likely cause`

- Resolve missing requirements and misread forms first. Correct the cause. If a shape still reads as the wrong thing after adjustment, change its construction. Batch related fixes and leave strong features intact.
- Preserve a reversible copy. Compare the same view or action before and after, including surrounding context. Revert a regression. Mark `- [x]` with the observed result. If already sound, record the actual check and evidence with `- [x]`. Record minor accepted tradeoffs as `- [~]` with reasons.
- Stop when the important issues are closed. Another pass needs a specific risk. Keep the notes until `done.py check` verifies the files.
