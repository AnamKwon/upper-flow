# Interactive portrait

Resolve helpers from the upper-flow skill folder. Run `python3 scripts/done.py start MINUTES` there with the work folder as current directory. Honor the brief and restrictions on reference images. Study permitted views directly. When matching an existing look, keep the same camera, pose, expression and lighting in the first render. A forward-facing neutral substitute hides the differences you need to see.

## Likeness under movement

Start the actual renderer at delivery size. Build a single continuous head with a changing cross section from crown through cheekbone, hollow below the cheek, jaw angle and chin. Shift the center and front depth at each level. Sculpt the front in surface coordinates. Check the eye line, ear exposure, nose projection, lower lip to chin distance and shoulder slope against the visible subject. In a turn the far cheek, eye and nostril should disappear in the right order. Keep the cranium, neck insertion and near ear convincing in profile.

Make a small region excellent first. Try one eye, its socket and the bridge of the nose. Cut the opening with two separately curved lid margins wrapped over a globe. Bury the iris partly under the upper lid. Shade the thickness of the folded lid, its shadow on the eye, tear edge and a compact changing reflection. Aim both eyes at the same point. Inspect the resting gaze at actual size. Wide white borders, floating brows or two dots of equal brightness can dominate a whole face. Carry this depth to the wings and underside of the nose, philtrum, lip planes, corners and crease under the lower lip.

Use directional shading to reveal the planes. Separate the large key and shadow shapes, warm bounce, grazing rim, and small moist highlights. Occlusion belongs in folds and at contacts. Vary roughness, pigmentation and fine normal detail in local coordinates. Follow the growth direction and break the outline of hair with tapered strands. Age and expression change the geometry, fat distribution and hairline as well as the skin. Tie the eyelids, mouth opening, inner mouth and jaw to the same expression.

## A repeatable check

Use a side-by-side view at matching size. If pixel measurement is explicitly allowed, [measure.py](../scripts/measure.py) can compare two PNGs with FFmpeg. Use two widely spaced reference points to align, then check an independent feature and a small material patch. Coordinates are pixels from the top left, target first. Substitute your own measurements.

```
python3 scripts/measure.py target.png trial.png --anchors 90,80=91,74 151,80=148,78 --point chin:125,145=121,150 --area cheek:100,102:6
```

Check a turn before changing depth. A smaller numerical error can still look worse. Keep view-only references visual.

Look back at the reference alongside the first matching render. Pick the most obvious discrepancy in the silhouette or the eyes and mouth. Change its cause, reopen the same view, and keep the better version. Reserve time to finish the whole experience. Batch independent previews and reuse the same camera and input sequence when comparing revisions.

- Calibrate a short pointer drag as a small change of view. Scale it by viewport size, cap the comfortable range for the intended subject and separate orbit from surface contact. Test both directions and zoom. Verify return to the initial pose.
- For touch, project a hit onto the visible surface. Store the local point. Give nearby soft tissue a smooth, bounded falloff, protect the eyes and bone, and let it spring back. Watch for a dragged nose, holes or effects that slide across the face when it turns.
- Let each stimulus change something visible on the subject. Give the response an onset, a sustained state and a recovery. Drive materials, particles, expression and sound from the same state. Recheck after switching stimuli. Keep effects readable without covering the face.
- Verify the delivered file alone at the requested widths. Check a held input, release, extremes of controls, sound permission and mute. Describe the actual geometry, approximations and unverified behavior. Record checks and outcomes in defects.md with `- [x]`, unresolved defects with `- [ ]` and accepted tradeoffs with `- [~]` plus a reason. Run `python3 scripts/done.py check index.html` on the final deliverable.
