# A place as the subject: background, environment, set

For "background", "environment", "yard, street, room, landscape" without a main figure. It replaces the rule that the setting is less than a quarter of the work: **here the setting is all of the work**. In the recordings a weaker model with this skill wrote 21 functions for a castle yard, without it 106; the strongest wrote about 100 and got the best marks. A few boxes with stone texture round one good object is what judges called empty.

## Plan (`plan.md`)

1. **What happens here**, step by step, by whom, since when. A smithy: coal comes in by cart, is stored, blown to a fire, iron is heated, hammered, quenched, ground, hung up for sale. Every step leaves a tool, a store, a trace on floor and wall. That list is the list of props: at least 25 different things, each in its working place, none standing in a row.
2. **A map from above** with real measures and four rings: near (what the camera could touch), the work place, the enclosure (every side, also behind the camera), the land beyond it to the horizon. Mark the pictures asked for as arrows on the map, and two more nobody asked for.
3. **One building language**: the same stone, wood and roof on every building; what differs is age and use, not the kind of texture. Three heights of roof line.
4. **Light**: time of day, where the sun enters, which parts lie in shade, and one lamp, window or fire for every picture that looks into the shade.

## Build, in this order

1. Ground with height: not one slab. Paving that ends ragged into earth, ruts, a drain, puddles, a trodden path, grass along walls. No straight edge where one floor stops.
2. Enclosure on all sides out of single stones, boards, tiles (`laid`, `front` in `scripts/pieces.py`), with openings, buttresses, gutters, steps, a door that could be opened. A wall longer than 5 m has something on it or before it.
3. The work place, with the props of the list. Write each prop as its own function with its parts (a barrel has staves and hoops, a bellows folds and a nozzle), then place it two to four times, turned and at different fill.
4. Beyond the wall: land, trees, roofs or hills, then haze. From above nobody may see where the set ends.
5. Life: ivy, birds, washing, smoke, hanging tools, a half-finished piece on the bench. Trees are many small leaves with light between them; a dark lump is worse than no tree, and no tree stands between camera and work place.

## Look

`<blender-python> scripts/around.py model.blend --shots hero.png eye.png close.png` after the first version and before the end. It turns the camera to places you did not plan, draws the map, counts open squares without anything on them and measures the pictures. The best scene had a quarter of its open squares bare, good ones up to 58%, the weakest 84 to 96%, and all four models left more of them bare with this skill than without it. Open every picture. Then correct in this order: a hole or edge of the set, a bare square in view, a wall without anything, a picture that is too dark or burnt out, wrong scale of stones, then small things.

Each picture asked for is composed for itself: something near at one side, the work place in the light, depth behind. The close one shows surfaces: tool marks, nails, soot, wear, and nothing in it is a plain box.
