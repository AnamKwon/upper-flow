# 3D with clay (instead of Blender)

Use this file in place of `3d.md` when the program `clay` is there: `command -v clay` or `$CLAY` answers. clay reads one
JSON scene and writes pictures and a text report, on the CPU, in seconds, so every change of shape can be looked at.
What makes a model good is the same as in `3d.md` ("Detail that separates a good model", "Setting, light and camera",
"Animation": read those parts there); only the tool and the rounds differ.

Start with one command. For products with repeated details and adjustable dimensions use `python -m clay_make` with the program folder on PYTHONPATH. Its example covers guarded resize and camera retake. For flat layers use `top=m.layer(name,shape,mat)` and place the next part on top. Use `clay help product` for plain Python, `clay help start figure` for a humanoid or `clay help start batch` for custom meshes.
For missing signatures, group just the names in one call like `clay help api Mesh Scene.part Scene.camera tube text`. For raised numbers and labels use `text(str(value), size=height, depth=thickness)` facing −Y.
For a tapered housing with flat sides use `profiles([(x,y,z,width,depth),...],sides=20,corner=r)`. Add `support=.005` to confine cap shading to two extra end loops before binding or indexing. To keep a flat mounting plane at the front, use y=front+depth/2 on every row. For hollow trim use `profile_band(rows,bottom,top,thickness,corner=r,sides=20)` with the same ascending rows, corner, sides and transform. Heights are local Z, thickness horizontal. Inspect both the side and the front.
For a moving loft, tube or rings, use `bones=s.chain(id,8)`, then `s.bend(bones,[(0,0),(36,40),(71,0)],'y',frames=72)`. Attach tips with `bone=bones[-1]`. For an indexed mesh use `path=` with its world-space centerline. Use `s.bind_islands` for disconnected pieces near different chains.
For scalar periodic motion use `s.oscillate('parts/id/rot[1]',20,2,73)` for two full sine cycles from the neutral angle 0. For a first delivery `r=s.review('take')` writes the scene, GLB, hero and inspection views. Run the code and open both images together when your tool supports it.
For optional static product photos in Blender use `s.review('take',cycles=path_to_bpy_python,script=__file__,audit=['cap_'])`. Clay handles modeling, optics, lights and GLBs. Cycles renders the hero and checks imported surface contacts. Label both engines and inspect receipt.json for approximations. See `clay help cycles`.
For repeated curved through-openings in a disk use `radial_plate(r,h,bore,count,profile,corner,bevel)`, with increasing radius and half-angle pairs. For solid rib widths replace profile with `spokes=(inner,outer,width[,tip])` and use named corner and bevel. Use a world factor triple in resize to preserve thickness. See `clay help product`.
For a turned bore use `lathe(profile,closed=True)` with the inner and outer walls on the same positive-radius loop. For two-sided studio lighting use `s.softboxes(target,max(width,height))` with a studio sky at strength .52, checking shadows on low objects.
Resize whole rigid assemblies in one saved review with `resize('take/scene.json','next',[('drive_*',1.2,pivot,new_pivot)])`. Include dependent children. See `clay help resize` for a fixed contact plane.
For a new view with explicit coordinates, `r=reframe('take/scene.json','next',at=(-4,-8,3),focus=(0,0,1),blur=.035)` keeps target and FOV and verifies the saved scene. An ID such as `focus='badge'` also works. Read `r['optics']['focus_m']` for actual optical depth. Use a perspective camera with at and no lens or conflicting tracks.
End either delivery script with these lines so `python build.py && …` skips inspection on failure, even if an older GLB exists.
```python
print(r)
raise SystemExit(not r['ok'])
```
In a source checkout with bpy, `$BPY bench/fit_review.py take next --fill .87` fits a static 4:3 hero by changing only its vertical FOV, renders both PNGs and verifies the scene and world vertices. Use explicit mm/cm/m, at, target coordinates and fov. It frames every exported mesh. After any rigid edit, `$BPY bench/mesh_audit.py next/model.glb part_id --before take/model.glb --moved part_id` checks which meshes moved over 0.01 mm. Omit --moved for a camera-only edit. This checks the first frame and requires stable mesh names and vertex order.
For an existing field use `clay edit scene.json --set 'parts/id/rot[1]=20' --review -o NEW_DIR --size 640x480`. Repeat --set for related changes. For known values, check the returned edited pairs and open hero.png and views.png together. To cancel before output on stale input add --expect 'parts/id/rot[1]=0' with the exact original JSON type. Continue from NEW_DIR/scene.json.
Keep source files and unrelated manuals out of the conversation. Each later call carries the earlier input.

## How the work changes

- The scene is data, not a program. Write `scene.json` by hand for small things; for repetition and arithmetic write a
  short `build.py` with `clay.py` (copy it from beside the program, set `CLAY` to the program's path). No kit to copy,
  no `finish()`, no bevel pass: shapes are rounded by default and materials are presets with their own surface detail.
- One command is one round: `python3 build.py && clay look scene.json -o out/` checks the scene, lists what is wrong
  in a line each and writes ONE picture (`out/look.png`: hero view, face, hands, back, side). Chain with `&&`,
  never `;`: after a failed build `;` shows the old scene. Wait in the same tool call. If your shell tool yields early,
  set a long yield interval for the render and wait on its session until it exits. `clay look --zoom ID,ID` (or `face`, `hands`, `feet`, `back`) adds
  close-ups to that sheet; never write a script that filters parts and adds cameras.
- A picture costs tokens on every later call. Keep the standard size of `look` (no `--size`), open the one sheet, and
  instead of `zoom.py` (four pieces, four openings) use one `clay look --zoom 'face,hands,ID'`: open `out/look.png` once. Use id prefixes like `bow`.
- Edit and look in the same command, and put small independent repairs into one round. Do not add calls that only
  ask something (`inspect`, `probe`, reading `report.json`, the clock) between rounds: `look` already says it.
- Change a whole zone between looks (head, torso, a prop, the setting), not one part.
- The findings replace `loose.py`, `framing.py` and most eye checks for position: floating, intersecting, swallowed,
  cropped, hidden, tiny, faceted, held thing over the face, eye covered, dark or small subject. Work them off before
  judging the picture (`clay snap scene.json -o scene.json` seats floating parts); then judge what a report cannot
  see: proportion, character, material, light.
- A mistake in the scene comes back once, with the place in the JSON and the valid choices. Fix all in one edit.
- The final is one command, once, at the end: `clay render scene.json -o hero.png --glb model.glb` (48 samples).
  Review the preview sheet before the final render. It refuses to start while faults that would show are open: fix them rather than
  render twice. Before and after of a repair are two `look` sheets; a final render in the middle of the work is paid
  for and thrown away.

## When the deliverable moves

- Read `animation` with the other topics. Stage once. For a moving camera, use `s.shot(48, orbit=35, dolly=0.85)`
  then e.g. `s.shot(24, "detail")` with a named camera targeting the part. Use tracks for things that move in the scene.
- Review `clay strip scene.json -o cuts.png` across the cuts. Check a repair with `--frames 48-71`.
  Finish with `clay video scene.json -o film.mp4`. Keep the JSON and script for retakes.
- For a hand-built skin, sample loops with `ring_mesh(profiles, point, n)` or `rings(rows)`. Clay joins the faces.

## Building the subject

- A character on two legs (person, mascot, robot): start from `"figure"`. First round: one word each for `build`,
  `pose`, `face`, `expression`, `hair`, `hat`, `outfit`, and `"hold": "hand.R"` for what it carries; that is a
  dressed, posed character in about 20 lines, and it must stay the base. Then make it this character's own:
  proportions and head shape, colours and trim, and the parts no word gives (emblem, tool, pouch, ornament) with
  `wear`, `place` on the body and `sheet` with `folds`. Never rebuild the body, face, hair or hands from primitives:
  if a word looks wrong, change the word or its options first.
- An animal on four legs: `"creature"` (dragon, cat, dog, horse, lizard) with `wings`, `horns`, `spikes`, `scales`,
  `tail`, `ears`, a pose and `reach` for a paw on a prop.
- Other things: decide how the real thing is made, then pick the shape that is made the same way: `lathe` for turned
  things, `loft` for anything whose section changes along a line, `shell` of a loft or blended `union` for one
  moulded skin, `extrude` for plates, `tube` for bent rod, `sheet` for cloth, `cut` for real openings. A raw `mesh`
  is the last resort.
- Never type letter strokes, leaf meshes or loops of copies: `text` for signs and plates, `scatter` for books,
  coins, bread, leaves, flowers, stones (in a row, a heap, sprinkled on a part), `plant` for pots, bushes, ivy,
  trees; `row`, `ring`, `mirror` for repeats and pairs; `place` for small parts on a surface.
- Everything drawn on a surface (seams, emblems, dial marks, stains) is a `decal`; it lies on cloth too, and
  `"soft"` fades its edge.
- Materials: skin `soft`, cloth `fabric` or `leather` with a `pattern`, metal `metal` or `worn`, hair `hair`;
  `plain` reads as plastic. Creatures get a `gradient` and `spots` or `mottle`. Leave `scale` out unless the grain
  must be a set size. One flat colour per material is the sign of a first draft.

## Place, light, camera

- For character work mark scenery `subject=False` in `s.part` so detail views fit the character. Use `--glb-all`
  when the exported model needs the setting too.

- A hero picture needs a place: `"setting": "street" | "forest" | "room" | "stage" | "plinth"` builds floor, wall,
  lamps and their light round the subject in one word; `"air": "stars" | "motes" | "bokeh" | "sparkles"` puts small
  lights behind it. Add two or three props that say what the character does. For a scene that IS a place (a room,
  a shop front) build it yourself: walls and floors with `bricks`, `cobbles`, `tiles`, `planks`; `"wet"` for rain;
  sky `evening` or `night` with `"light": true` in each lamp's and window's `glow` material.
- Camera for a place: inside it at eye level, something near in the foreground, `blur` for the far things. Not a
  cut-away model seen from outside. Camera for a character: `from` and `fill` about 0.85; the default studio light
  has rim lights already.
- A lens must be thick to enlarge (the check says how thick) and must have something behind it worth seeing.

## Rounds

1. Subject from words (figure, creature) or main shapes, in its place. Look; work off the findings; compare the
   outline with the five features from the plan; change the three worst things.
2. Detail by zone: head and face, torso and clothes, hands and what they hold, back, feet; `--zoom` where it matters.
3. Setting, props, light, camera; look at the hero tile for what a stranger would notice first.
4. Animation, if asked: tracks on JSON paths; `clay strip scene.json` shows 12 frames on one sheet.
5. Defects with the skill upper-inspect on one look sheet with `--zoom`, then ONE command for the end:
   `clay render scene.json -o hero.png --glb model.glb` (check, picture and subject GLB with skeleton and bone animation; `clay video` if asked). Deliver `scene.json` (and `build.py`), the pictures and the GLB.
