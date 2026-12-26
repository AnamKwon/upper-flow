"""Neutral views of a saved .blend, for judging shape without flattering light.
<blender-python> views.py model.blend out.png [frame] [name,name]     (or: blender -b --python views.py -- model.blend out.png)
Top row: front-left, front-right, back. Bottom row: side, top, close-up.
With a setting around the subject, pass the subject's root object or name prefixes: only those parts are framed and shown."""
import bpy, math, os, sys, tempfile
import numpy as np
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
src, out = args[:2]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
sc = bpy.context.scene
sc.frame_set(int(args[2]) if len(args) > 2 else sc.frame_start)
bpy.context.view_layer.update()
only = tuple(args[3].split(',')) if len(args) > 3 else ()
def chosen(o):
    while o and only:
        if o.name.startswith(only): return True
        o = o.parent
    return not only
boxes = []
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVE', 'FONT') and not o.hide_render:
        if not chosen(o): o.hide_render = True; continue
        c = [o.matrix_world @ Vector(v) for v in o.bound_box]
        lo, hi = Vector(map(min, *c)), Vector(map(max, *c))
        boxes.append((o, lo, hi, (hi-lo).length))
# drop floors and backdrops: far larger than the second-largest remaining object
while not only and len(boxes) > 4 and max(boxes, key=lambda b: b[3])[3] > 3*sorted(b[3] for b in boxes)[-2]:
    b = max(boxes, key=lambda b: b[3]); b[0].hide_render = True; boxes.remove(b)
if not boxes: sys.exit(f'nothing to show for {only}')
lo = Vector([min(b[1][k] for b in boxes) for k in range(3)]); hi = Vector([max(b[2][k] for b in boxes) for k in range(3)])
c, r = (lo+hi)/2, (hi-lo).length/2
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.hide_render = True
w = bpy.data.worlds.new('views'); w.use_nodes = True; sc.world = w
w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .78, .82, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .7
l = bpy.data.lights.new('views', 'SUN'); l.energy = 3; l.angle = .15
lo_ = bpy.data.objects.new('views', l); lo_.rotation_euler = (.7, .2, .6); sc.collection.objects.link(lo_)
cam = bpy.data.objects.new('views_cam', bpy.data.cameras.new('views_cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 60; cam.data.clip_start = r/500; cam.data.clip_end = r*100
W, H = 480, 360
R = sc.render; R.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True
R.resolution_x, R.resolution_y, R.resolution_percentage = W, H, 100; R.use_motion_blur = False
if hasattr(R.image_settings, 'media_type'): R.image_settings.media_type = 'IMAGE'   # file may be saved with video output
R.image_settings.file_format = 'PNG'
R.use_compositing = R.use_sequencer = False
tiles = []
with tempfile.TemporaryDirectory(dir='.') as t:
    for n, (az, el, k) in enumerate([(-40, 20, 4.2), (45, 20, 4.2), (145, 25, 4.2), (90, 3, 4.2), (-30, 75, 4.2), (-30, 12, 2)]):
        a, e = math.radians(az), math.radians(el)
        cam.location = c + Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))*r*k
        cam.rotation_euler = (c-cam.location).to_track_quat('-Z', 'Y').to_euler()
        R.filepath = os.path.join(os.path.abspath(t), f'{n}.png'); bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(R.filepath); tiles.append(np.array(im.pixels[:], dtype='f').reshape(H, W, 4))
sheet = np.vstack([np.hstack(tiles[3:]), np.hstack(tiles[:3])])   # image rows start at the bottom
im = bpy.data.images.new('sheet', W*3, H*2); im.pixels = sheet.ravel(); im.filepath_raw = os.path.abspath(out); im.file_format = 'PNG'; im.save()
print('views saved', out)
