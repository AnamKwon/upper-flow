---
name: upper-inspect
description: Find and repair what is wrong with a visual result - 3D render, animation, web page, poster - the way a strict stranger would see it. Use as stage 3 of upper-flow, when asked to review, 점검, 다듬어줘, 한 번 더, or when a result looks crude and the reason is unclear. Produces a list of defects with causes, works it off largest first and keeps only repairs that are visibly better.
---

# Inspect and repair

In the recordings most defects that judges named were visible in an image the model had opened. It wrote "looks right" and went on. In 18 traced defects of weaker runs, 5 were noticed before the final render and none was fully repaired. So the looking is made slower and the writing compulsory. Scripts are in `../upper-flow/scripts` next to this folder.

## 1. Capture

- **3D**: `views.py` (shape from six sides), `strip.py model.blend CAMERA` (the action, 12 frames on one sheet), `framing.py` (what is cut, mirrored lettering), `loose.py` (parts in the air), a quick still at full size.
- **Web**: `layout.py index.html`; it prints and outlines collapsed margins, overlaps, cut and tiny text. Then one capture script for the page and every state, all of it on boards with `board.py`, opened in one message; the order and the budget of about 15 openings are in `references/web.md` of upper-flow and go before what follows here.
- **Then enlarge**: `zoom.py` on the still, on the peak frame. Open every piece. (Web pages: the boards are already at reading size, no `zoom.py`.)

What a tool reports is not explained away. "The smoke is cut, not the ship" was written about a ship that was cut.

## 2. Write `defects.md`

One line for every piece you opened, before you change anything:

`- [ ] WHERE | a stranger takes this for ... | wrong because ... | cause in the source | rebuild or adjust`

Ask of each piece, without looking at the source: what is this? If the honest answer is another thing, that is the defect. Recorded examples: a shutter read as a fan, clouds as popcorn or clay, a beam of light as a beige board, water as white drawn lines, cabbages as rock layers. Ask also: can the numbers be read; does writing run the right way; does every line lie on its surface; is the subject large and lighter or darker than what is behind it; is there enough space above and below the largest words; can a visitor really order two different things.

## 3. Work it off

Order: broken (cut, mirrored, floating, overlapping, missing function), then the main subject, then the action, then everything else.

- **Find the cause.** Text at the screen's edge is not solved by smaller text: a `padding: 48px 0` had wiped out the side margin.
- **Second attempt means another construction.** If a thing was already adjusted once and still reads wrong, build it differently (cards instead of balls, a drawing instead of a render). Changing opacity, colour or noise again is what the weaker runs did.
- **Leave alone what has no line in the list.** One run tightened good spacing in its second pass and lost points for it.
- Keep the old version in `old/` inside the work folder. Put the same piece before and after side by side; keep the new one only if it is plainly better, else restore.
- Mark the line `- [x] ... | after: what it reads as now`. A line you decide to accept becomes `- [~]` with the reason; nothing the request asked for may be accepted.

Then capture and enlarge again, and add the new lines to the same `defects.md`; it stays until the job is finished. Two or three rounds are normal; stop when a round adds no line that matters. A round that only finds a missing link while the main picture or the number of items is weak has looked in the wrong place: compare with `plan.md` and with the best example you know, and name the largest gap.
