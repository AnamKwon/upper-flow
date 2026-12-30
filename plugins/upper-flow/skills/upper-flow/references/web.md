# Web pages and interactive products

## First proof

Implement one useful interaction with real data before building the rest. Capture it at the smallest target width, both before and after. Keep the active input, action and changed result in the same view. Measure their actual bounds after the longest label, error or value appears. If the last action drops off screen, reclaim explanation and decorative space first. Collapse secondary choices if necessary. Recheck at normal text size with the keyboard.

For a new visual identity try two different arrangements of this same working state. Compare with `python3 S/board.py --compare pick.png A.png B.png` (S is [the scripts directory](../scripts)). Open pick.png once. The bottom row isolates large contrasts. Is the intended result the first thing a visitor sees? Preserve what worked while extending the rest.

## Direction

Respect an existing design system. For new visual work open [four working screens](web.jpg) **once** if you can view images. Study the relationship between the working area and the illustration. Invent your own treatment and keep examples out of the deliverable.

- **Design the working surface first.** What does the visitor want to touch, compare, change or make? Let that dominate. For an expressive experience, make the whole viewport part of the setting, right up to the edges. Draw the details that give the actual objects weight and scale. For a data tool, use a quiet, aligned surface and put an original illustration where it helps recognition. Follow `pictures.md` when drawing. For an interactive picture in portrait, recompose around the available height. Check that distinct shapes help people find the targets and that touches still land near each edge.
- **Compose the smallest phone as one workspace.** Start with the image people use and the controls that change it. Try a full-width composition right up to the screen edges. Draw the working object before its frame. Compare two layouts using actual labels and a filled state at 360 × 740. Look for a way to put related tools on one line, share a label or let a diagram carry an explanation. Spend the space saved on the work itself. Keep the main result big enough to judge immediately.
- **Run the entire first operation on that screen.** Can you see the choice, its consequence and how to correct it together? Try to do it twice without moving the viewport. Run `python3 scripts/layout.py index.html --together '.choice' '.drawing' '.tools button'` with actual selectors for all three, including the visible content of a graphic and the return action. Capture `_layout.html` before and after. Read TOGETHER and LAYOUT in the console error list. If only some fit, move the last essential action within reach. Check the revised count, centre hits, text and target sizes before moving to the next width. For genuinely long work, keep the current item and next action in reach. Reserve scrolling for the rest.
- **Try the second operation immediately.** When users work through many items, put frequent edits directly on each item. Keep values, units, related inputs and the commit action together. Avoid reopening an editor for each entry. Make keyboard order, feedback and movement to the next entry predictable. Reserve extra steps for real risk or complexity.
- Keep the result prominent. Use alignment, type and spacing to group related things. Allow for focus marks and text wrapping.
- Preview at desktop width too. Give the work the space it needs. Check proportion, line breaks, cropping, empty gaps and sticky collisions. Use supplied facts and clearly identify demo data. Do not invent live contacts, prices or successful external transactions.

- **Count the steps to compare alternatives.** For a small set people will try repeatedly, keep the alternatives visible beside the result. Let one tap switch from any value to another. Reserve menus for long lists or infrequent choices. Spend space on legible units and controls before instructions. Avoid pushing the next target away as the result changes.

## Data entry and comparison

- Prototype a filled phone screen with long real values. Make it easy to scan across entries and down a single field. Show what needs attention, what was saved and the next action together. Avoid showing the same figures in multiple places.
- Measure computed sizes for key labels and controls, including units and headings. Aim for a comfortable 14–16px for task text, at least 16px in phone inputs. Give units a stable place. If a compact header wraps, shorten wording, move a shared unit or change the arrangement. Avoid squeezing a desktop table into narrow space.
- From a filled screenshot at actual phone size, try to compare two items without zoom or memory. Confirm each value has an unambiguous label and a legible status. Give the result of a change immediate visual priority without moving the next target.

## Behavior

Semantic controls, keyboard access, visible focus, field labels, clear errors at their source, touch targets around 44px, reduced motion where relevant. Measure contrast for essential text, including secondary labels (aim for 4.5:1, 3:1 for large type). Do not rely on color alone. Preserve every visible control's meaning.

- Keep comparable values on common baselines with consistent units. Show the relevant difference in context. Let the user read the current state without relying on a transient message.
- Use one source of truth. Check empty, incompatible, unavailable and changed selections. Invalidate only dependent values, recalculate the summary and explain how to recover. Validate again at commitment. Show what happened and what the user can do next.
- For editable records keep the saved version intact while drafting changes. A back action, reload, invalid or failed save before confirmation must preserve that version. Replace the right record once on success. Verify the effect on other records and availability. Exercise cancellation and reload from clean storage.

## Interactive explanations

- Start at the working experiment. Show the effect of a change immediately. Keep the explanation short and refer to the learner's actual values. Only present a challenge if learning the answer is the point.
- Let the drawing do the teaching. Use one large, distinctive working diagram. Show relationships on the things they affect using aligned scales, arrows, trails, a reference mark or a ghost of the previous state. Give each cause and effect a consistent visual identity across controls, picture and measurements. Put neighboring text clear of the entire moving outline.
- **Prototype the diagram and controls together first.** Make the relevant change obvious at a glance. At phone width can one thumb reach the controls while the effect stays in sight? Group the live value, its input and its unit. Remove repeated text before reducing the type size. Test dragging or touching, keyboard and reduced motion.
- Use one model for geometry, movement, labels and displayed answers. Check units, sign, relative scale, contact and range. Test an intermediate value, both limits and a change to a second input partway through. Measure what the rendered shapes actually do at each extreme. Verify nothing gets clipped or hidden behind a caption.

## Efficient verification

1. Exercise the primary journey on the real page, then change an earlier decision and verify the result. Include reload and recovery for persistent state. For a form use disposable data in an isolated browser. Do not perform external submissions without authorization.
2. In one run capture desktop and phone, the comparison, error and key result states after motion settles. Test other widths for overflow and sticky obstruction, including the breakpoints. Use `python3 S/layout.py index.html --together RESULT_SELECTOR ACTION_SELECTOR` on a local copy. Inspect centre hits and edgeMisses after scrolling past a fixed bar. Verify misses in the visible page. While feedback is visible, tap the next control. Check LAYOUT blocked centres. Keep controls usable, moving interactive banners or letting taps pass through purely informational overlays. Compare any file the user exports to the actual preview at delivery size, including its edges and smallest necessary text.
3. Combine related captures with `python3 S/board.py b_ SHOT.png ...`. Look at both the first viewport and the full flow. Measure how far the result and action are from the edited control. Inspect an isolated crop for any unresolved risk. Fix related defects together. Reopen changed regions and repeat the affected interactions after the last edit. Usually two looks and a focused recheck suffice.
