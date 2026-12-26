"""The action on one sheet, before any expensive render: <blender-python> strip.py model.blend CAMERA [N=12] [out=strip.png] [first-last]
Renders N evenly spaced frames small and fast, numbered. Look for: is the subject whole and large, does the action start early and end, is there one moment when it is unmistakable, does anything pass through or hang.
Give a range such as 20-40 to study one part of the movement, as the stronger runs did (12 to 16 frames before the final render)."""
import bpy, os, sys, tempfile, numpy as np
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
if len(a) < 2: sys.exit(__doc__)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; r = sc.render; N = int(a[2]) if len(a) > 2 else 12; out = a[3] if len(a) > 3 else 'strip.png'
if a[1] not in bpy.data.objects: sys.exit('cameras: ' + ', '.join(o.name for o in bpy.data.objects if o.type == 'CAMERA'))
lo, hi = map(int, a[4].split('-')) if len(a) > 4 else (sc.frame_start, sc.frame_end); F = sorted({round(lo + (hi - lo) * i / (N - 1)) for i in range(N)})
sc.timeline_markers.clear(); sc.camera = bpy.data.objects[a[1]]; k = 420 / r.resolution_x; r.resolution_x, r.resolution_y, r.resolution_percentage = 420, round(r.resolution_y * k), 100; r.use_motion_blur = False; r.use_persistent_data = True
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'IMAGE'
r.image_settings.file_format = 'PNG'
if r.engine == 'CYCLES': sc.cycles.samples = 8; sc.cycles.use_denoising = True
T = []
with tempfile.TemporaryDirectory(dir='.') as t:
    for f in F:
        sc.frame_set(f); r.filepath = os.path.join(os.path.abspath(t), f'{f}.png'); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(r.filepath); T.append(np.array(im.pixels[:], 'f').reshape(im.size[1], im.size[0], 4)); bpy.data.images.remove(im)
C = 4; h, w = T[0].shape[:2]; R = -(-len(T) // C); S = np.ones((R * (h + 4), C * (w + 4), 4), 'f')
for i, x in enumerate(T): y = (R - 1 - i // C) * (h + 4); S[y:y + h, i % C * (w + 4):i % C * (w + 4) + w] = x
im = bpy.data.images.new('strip', S.shape[1], S.shape[0]); im.pixels = S.ravel(); im.filepath_raw = os.path.abspath(out); im.file_format = 'PNG'; im.save()
try:
    from PIL import Image, ImageDraw, ImageFont
    p = Image.open(out).convert('RGB'); d = ImageDraw.Draw(p)
    for i, f in enumerate(F): d.text((i % C * (w + 4) + 6, i // C * (h + 4) + 4), str(f), fill=(255, 60, 60), font=ImageFont.load_default(20), stroke_width=2, stroke_fill='black')
    p.save(out)
except Exception: pass
D = [float((abs(T[i + 1][..., :3] - T[i][..., :3]).max(2) > .08).mean() * 100) for i in range(len(T) - 1)]
print(out, 'frames', F); print('picture changed between them (%):', [round(x) for x in D]); print('ALMOST STILL: a viewer will see little movement' if sum(D) / max(1, len(D)) < 2.5 else '')
