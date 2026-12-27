"""Walk round a place that is itself the subject (yard, street, room, landscape) and measure what the hero camera hides.
<blender-python> around.py model.blend [out=around] [--shots hero.png eye.png close.png]
Writes out/map.png (from above), out/turn_*.png (hero camera moved round the point it looks at), out/low.png; prints: ground that ends, empty squares, brightness of the pictures."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[1:]
if not a: sys.exit(__doc__)
shots = a[a.index('--shots') + 1:] if '--shots' in a else []; a = a[:a.index('--shots')] if '--shots' in a else a; out = a[1] if len(a) > 1 else 'around'; os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; cam = sc.camera
if not cam: sys.exit('no active camera')
dg = bpy.context.evaluated_depsgraph_get(); M = cam.matrix_world.copy(); p = M.translation.copy(); d = -(M.to_3x3() @ Vector((0, 0, 1))).normalized()
ray = lambda o, v: sc.ray_cast(dg, o, v.normalized())
D = sorted((q[1] - p).length for x in (-.12, 0, .12) for y in (-.1, 0, .1) for q in [ray(p, d + M.to_3x3() @ Vector((x, y, 0)))] if q[0]); r = D[len(D) // 2] if D else 10.; f = p + d * r
g = ray(Vector((f.x, f.y, f.z + 1e-3)), Vector((0, 0, -1))); gz = g[1].z if g[0] else 0.
# 1. does the ground reach the horizon on every side?
eye = Vector((f.x, f.y, gz + r * .9)); ends = []
for k in range(24):
    t = math.radians(k * 15); u = Vector((math.sin(t), math.cos(t), 0)); gone = [e for e in (-28, -20, -14, -9, -5) if not ray(eye, u + Vector((0, 0, math.tan(math.radians(e)))))[0]]
    if gone: ends.append(k * 15)
print(f'GROUND ENDS towards {ends} degrees (0 = +Y, 90 = +X). If a turn_*.png shows it, continue the land there: fields, trees, roofs, hills, haze.' if ends else 'ground reaches the horizon on every side')
# 2. squares of open ground without anything on them
n = 7; s = r * 1.5 / n; H = {}; flat = 0; bare = []
for i in range(n):
    for j in range(n):
        c = Vector((f.x + (i - (n - 1) / 2) * s, f.y + (j - (n - 1) / 2) * s, 0)); z = []; ob = set()
        for x in np.linspace(-.45, .45, 7):
            for y in np.linspace(-.45, .45, 7):
                q = ray(Vector((c.x + x * s, c.y + y * s, gz + r * .12)), Vector((0, 0, -1)))
                if q[0]: z.append(q[1].z); ob.add(q[4].name)
        if len(z) < 40: continue
        z = np.array(z); up = np.mean(z > gz + .012 * r)
        if up < .5:
            flat += 1
            if up < .03: bare.append((round(c.x, 1), round(c.y, 1)))
print(f'{len(bare)} of {flat} open squares ({s:.1f} units wide) have nothing on them: {bare[:10]}. A place that is used shows it: stores, waste, carts, ruts, drain, puddle, trodden path, weeds along the wall.' if flat else 'no open ground')
# 3. pictures
R = sc.render; R.engine = 'CYCLES'; sc.cycles.samples = 10; sc.cycles.use_denoising = True; sc.cycles.time_limit = 25; R.resolution_x, R.resolution_y, R.resolution_percentage = 640, 480, 100; R.use_sequencer = False
if hasattr(R.image_settings, 'media_type'): R.image_settings.media_type = 'IMAGE'
R.image_settings.file_format = 'PNG'; sc.timeline_markers.clear(); c = cam.data.copy(); c.dof.use_dof = False; o = bpy.data.objects.new('around', c); sc.collection.objects.link(o); sc.camera = o
def shot(name, q, t): o.location = q; o.rotation_euler = (t - q).to_track_quat('-Z', 'Y').to_euler(); R.filepath = os.path.abspath(f'{out}/{name}.png'); bpy.ops.render.render(write_still=True)
for name, az, k in (('turn_left', 40, 1.), ('turn_right', -40, 1.), ('turn_back', 150, .9)):
    v = Matrix.Rotation(math.radians(az), 3, 'Z') @ (p - f) * k; w = ray(f + Vector((0, 0, .05 * r)), v); v *= min(1, .85 * (w[1] - f).length / v.length) if w[0] else 1; shot(name, f + v + Vector((0, 0, .1 * r)), f)
shot('low', Vector((p.x, p.y, gz + .09 * r)) * .55 + Vector((f.x, f.y, gz + .09 * r)) * .45, Vector((f.x, f.y, gz + .12 * r)))
c.type = 'ORTHO'; c.ortho_scale = r * 2.4; c.clip_end = 1e4; shot('map', Vector((f.x, f.y - .01, gz + r * 6)), Vector((f.x, f.y, gz)))
for x in shots:
    if not os.path.exists(x): print('missing', x); continue
    im = bpy.data.images.load(os.path.abspath(x)); b = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(b); L = b.reshape(-1, 4)[:, :3] @ np.array((.2126, .7152, .0722)); dark, white = (L < .05).mean(), (L > .97).mean()
    print(f'{x}: middle brightness {np.median(L):.2f}, black {100 * dark:.0f}%, burnt out {100 * white:.0f}%' + ('   <- TOO DARK: tools and work surface must be readable; add a window, a lamp or a bounce for this shot' if np.median(L) < .12 or dark > .35 else '   <- BURNT OUT: lower the sun or the exposure' if white > .12 or np.median(L) > .75 else ''))
print(f'Open {out}/map.png and every turn_*.png. Each has to be a usable picture.')
