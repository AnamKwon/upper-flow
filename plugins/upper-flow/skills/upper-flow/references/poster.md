# Poster and illustration

Keep the requested medium, brand, size, language and facts. When drawing original work, first open [a print study](print.jpg) once if images are available. Observe scale, energy, physical detail, lettering and the way the picture meets the words. Create new art. Never use the examples in the work.

## Choose a picture before polishing

Start with the one thing people must recognize across the room. Draw two rough compositions at once with real headline lengths. Change what happens or whose view we share. Try one close enough for a gesture or expression to fill the frame. Keep the subject legible even if every decorative mark and the headline disappear.

Use `python3 S/board.py --compare pick.png A.png B.png` (S is [the scripts directory](../scripts)) and open pick.png. The bottom row shows blurred values. Where does the eye land first? Which version makes the action easiest to name? Change the silhouette or the direction of light if both are weak. Keep the winner as an editable base.

## Draw the focal action

Block a figure through the hidden areas. Follow each shoulder, elbow, wrist and hand to a specific surface. Show which fingers overlap the object and what carries its weight. Exaggerate the pose at full-body scale, then draw the eyes and mouth to show distinct reactions. View the silhouette with its headline before adding texture. Merge any seams that split a limb from the body and open air at accidental tangencies. For an object, find its identifying profile, joint and material behaviour. Use the strongest edge contrast to separate the focal shapes.

When the browser can render it, copy [ink.js](../scripts/ink.js) beside your HTML, load it with a script tag and keep both as source. In a 2D canvas with design coordinates and context `ctx`, try this technique on your own shapes:

```js
const {wash, marks, line, brush} = ink(ctx);
// [x,y,halfWidth] along the gesture, ground colour then bristle colours, seed
brush([[35,140,1],[100,80,14],[180,95,6],[260,42,0]], ['#ae462f','#ea7143','#782836'], 22);
wash(path, [50,0,210,300], [[0,'#ffd479'],[.7,'#da4939'],[1,'#842642']]);
marks(path, [0,0,280,320], 1200, 1, 4, -.6, '#fff6b680');
line(title, '900 120px sans-serif', [10,20,560,92], '#221930');
```

Lay tapered brush strokes along forms and across a few joins. Use SVG path strings for washes and clipped marks. Wash along a light direction, scatter clipped marks within a box (count, radii, angle in radians, color, optional seed), fit a line to a box by its ink. Boxes use x, y, width, height. Draw big irregular highlights and purposeful contours by hand. Change their direction as the form turns. Break one edge with a deliberate foreground detail. Keep the brightest and sharpest contrast at the focal action.

- In a practical message, put related decisions and conditions in one eye movement. Let a bold image explain the message. Keep conventional signals. Reserve detail for what people need to recognize. Use perspective, light and a suggestion of setting to tell us where we are. Simplify crowds to a rhythm of shapes. Make directions, contact and ground planes unambiguous.
- In a sensory appeal, show the moment of strongest desire. What physical evidence could almost make a passer-by smell, hear or feel it? **Draw the effect at three scales.** Give the main form a gesture. Model the surface with changes in color, reflected light and shadow. Spend the smallest bright marks on the texture that sells the experience. Let the medium exaggerate the quality, keeping claims truthful. Cover the headline. If the wrong interpretation still fits, change the action itself.

## Take it to print

- Make the lettering part of the picture. Give the most important noun or action presence at a distance. Letter a short phrase with as much care as the image. Shape the headline to echo a motion or contour. Give the crucial words their own rhythm and weight. Test a deliberate change of scale or angle. Keep a clear zone around the letters and set the longest essential phrase early. Use the ground to connect picture and words. Remove boxes or dividers the composition can do without.
- **Save the first complete print.** Find the most generic part of it. Redraw that area with an observation specific to this subject. Compare at thumbnail size and in monochrome. Which version would still work across the street?
- Trace the hardest contours closely. Correct tangencies, floating contacts, accidental collisions and ambiguous figures. Inspect optical spacing at each change of size, especially adjacent digits, words and units. Every condition belongs visibly to the action it governs.
- Reopen the final export. Check every fact, glyph and required file. Keep the source and necessary assets.
