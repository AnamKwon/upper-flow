# Pictures without photos

Use an available image generator if the user allows it. Otherwise choose by the kind of thing:

- **Bread, fruit, plants, animals, people, cloth, food, places: draw them as layered SVG** (or canvas). In 16 recorded pages of the stronger models only one, a pottery shop, came with a small compiled renderer. Rendered bread and baths of the weaker runs were called artificial or smeared.
- **Hard, manufactured things (cups, bicycles, tools, machines)**: a render can work. `scripts/still.c` is a small path tracer (copy it with `scripts/scene_example.h`, preview at 480x300 with 24 samples); with Blender use `scripts/kit.py`. Test one object first: if the preview does not beat a drawing after ten minutes, draw. A render that runs for minutes must not hold up the page.

What a good drawing has, in this order:

1. **The true silhouette.** Note the ratios of the real thing (length, height, where it is widest, how the ends turn) and draw the outline as one path with 12 or more points, not as an ellipse.
2. **Construction**: what the thing is made of shows (the segments and overlaps of a croissant, the cut and the raised ear of a loaf, the crumb side).
3. **Four or more tones of one colour**, light from one side: base, shade shape, light shape, dark contact line underneath, a few sharp highlights. Shade shapes follow the form.
4. **Irregularity**: varied edges, a few flakes, seeds, cracks of different size. Write a small function with a random seed and use it for all items of the set, each with its own outline.
5. One set: same light, same line, same ground for every picture on the page, each showing a different subject.

Judge each picture alone at twice its size (`scripts/zoom.py`). Ask what a stranger takes it for. The run with the best page looked at its loaves enlarged, wrote "I will make both again from scratch" and did. Filters, grain and opacity do not rescue a wrong shape.
