# Web pages and visual design

## Direction

- Find what only this subject has (its process, tools, materials, numbers, place) and let it decide the layout, the main interaction or the colour sequence. Test: if swapping in another business name leaves the first screen intact, it is still generic.
- Avoid the default first screen of small label, two-line headline, two buttons and a picture on the right, unless the subject calls for it.
- Choose one strong element for the first screen and keep the rest quiet. Limit it to one display face, one text face, and a small palette with named roles.
- Two pages with the same first idea scored 7.3 and 9.1: the difference was how well the main picture was made and remade, and whether the booking did what the subject needs. Spend the effort there.
- Leave generous space around the largest words. A title, a picture and a paragraph pressed together was the first defect named on an otherwise strong page.
- Text over a picture needs a calm area made for it in the picture. A headline crossing railings, windows or branches looks like a mistake even when the contrast is sufficient. A grainy or blurred render looks cheaper than a clean flat drawing: denoise it, render at twice the display size, or draw it.
- Make the pictures first, see pictures.md, and write the page while they are being made. A few primitive shapes look unfinished.
- Leave the category's usual colours on purpose. A craft shop need not be beige and terracotta, nor a tech page dark blue and purple.
- Consider drawing the name or main title as custom lettering that carries the idea.
- Explain by showing: a scale that shrinks, a curve, a sequence, a control the visitor can move. Prefer one such piece with real content to three generic feature cards.
- The care of the first screen continues down the page. Everything a visitor chooses between (plants, dishes, rooms, courses) has its own drawn or rendered picture, made with the same generator; a list of names and prices under a fine first screen is where these pages fell off. On a dark page alternate with a lighter section.
- Write specific copy as the owner would. Address, opening hours and price are never "to be announced": use a plausible example and say so in the report. Mark invented facts such as address or price as examples in the final report.

## Build

Semantic HTML, visible focus, labels on every field, text contrast of at least 4.5:1 (3:1 for large text) computed rather than guessed, touch targets of about 44px, reduced-motion support. Every control does something; do not ship dead links. Small secondary text is where contrast usually fails: nothing a visitor needs is smaller than 14 px or greyed until it is hard to read.

For any flow such as booking or ordering, handle: nothing selected, invalid or past values, unavailable options, changing an earlier choice after a later one, success, and going back. The first press on the booking button shows the choices and the next step together in one view; a long form far down the page, or a tall crowded dialog, loses people. On a phone, options to compare are stacked, not hidden in a sideways scroll, and the visitor reaches the first choice within two screens and sees the chosen date and the send button without hunting; fold long information away. Put the error next to its field. Label the last button with what the visitor wants (send the request), then say what happens next and when; leave technical notes about storage out of the visitor's way and put them in your report. Show available dates or stock before anything is chosen, and ask for what the owner needs to follow up, such as name and contact.

Include the facts a visitor needs to decide: price, duration, place, opening hours, what is included, how to cancel.

## What to look at in each round

- First screen and full page at 1280 and 390 wide, then 360, 820, 1024 and 1920.
- Each interactive state after clicking it, the error state, the end of the main flow, and undoing or changing it afterwards. Put form values into a temporary copy of the page for this. Capture after the motion has settled.
- Zoom into dense areas: labels overlapping, a word broken over lines, cut-off text, uneven baselines, empty holes, headings hidden beneath a sticky header, body text on top of a texture, a fixed bar covering content, large graphics cut off at phone width.

## Posters and single images

Work at the final size with a grid. The strongest poster seen in the recordings joined two nouns of the brief into one image (moonlight on water that is at the same time a double bass) and left out everything else. So write five such joins, where one shape is read as both things, discard the first one you wrote (independent runs arrive at the same one), any that is only two objects side by side and the category's usual symbol, such as notes on a staff for music, and draw the best at more than half of the sheet. Check that every noun of the brief, including the season, can be seen in that one image, and that the place where the two things join is drawn as carefully as the rest: that seam is where it fails. If letters form the picture, they must not collide, and a few of them should be large enough to read. A landscape with many small things in it, or an instrument in front of a moon, is the generic answer.

Then: the title big enough to read at 150 px width, at most three text sizes and two or three strong colours, a clear order of reading, and the facts (what, when, where) in one block that can be read from two metres. If the date or place was not given, use one plausible set, once, and say in the report that it is an example. A familiar object must have its true proportions: write down the ratios of its parts before drawing it and compare the silhouette alone. Check it as a thumbnail, at full size and in crops: edges, overlaps, spacing between letters, optical alignment. Real texture or a rendered picture separates it from a template.

## Interactive explanations

- Decide the one relation a visitor should discover, and make its cause the thing they move. Show why, not only what: include the part that causes the change (the cam that opens the valve, not just the open valve).
- Every stage must look different at a glance, and picture, colours, captions and numbers must agree at every setting, above all at the first one shown. Step through all of them and compare.
- Offer one or two conditions to change with a visible consequence, and one question to try with a hint and an answer. One graph tied to the current position is worth more than a table of numbers.
- Where something is blocked or wrong, say which part and in which direction (pin 2 is too high, pin 4 too low), not only that it is wrong. If the event happens in another plane, such as turning, add the view in which it can be seen.
- The main control and the picture are both inside the first 720 px of height on a desktop, and stay visible together at 390 px. Explanatory data comes after them. Leader lines do not cross the moving part. Labels do not get cut at the edge or drop below 12 px.
