"""What each camera really shows of the subject, measured, before any expensive render.
<blender-python> framing.py model.blend ROOT[,ROOT2] [camera,camera]
ROOT: name (or prefix) of the subject's root object or parts. For each camera: share of the frame, which edges cut the subject, first to last frame, and lettering that this camera sees mirrored.
Smoke, steam, spray, wake and light beams are left out. A CUT names the part that leaves the picture: do not explain it away, move the camera."""
import bpy, os, re, sys
from bpy_extras.object_utils import world_to_camera_view as see
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; roots = tuple(a[1].split(','))
LOOSE = re.compile(r'(?i)smoke|steam_|steam puff|soft steam|vapou?r|mist|spray|foam|wake|wash|splash|bow wave|beam|dust|mote|glow|halo|shadow')
def mine(o):
    while o:
        if o.name.startswith(roots): return True
        o = o.parent
parts = [o for o in sc.objects if o.type in ('MESH', 'CURVE', 'FONT') and not o.hide_render and mine(o) and not LOOSE.search(o.name)]
if not parts: sys.exit(f'no visible part under {roots}')
def seen(o, c, at):   # nothing in front of it: lettering on the far side of a hull is no defect
    v = at - c.matrix_world.translation; hit, pos, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), c.matrix_world.translation, v.normalized(), distance=v.length)
    return not hit or (pos - at).length < .03 * max(v.length, .01)
cams = [bpy.data.objects[n] for n in a[2].split(',')] if len(a) > 2 else [o for o in sc.objects if o.type == 'CAMERA']
bound = {m.frame: m.camera for m in sc.timeline_markers if m.camera}
if bound: print('cameras bound to timeline markers:', {f: c.name for f, c in sorted(bound.items())})
for c in cams:
    whole = 0; last = None; frames = [round(sc.frame_start + (sc.frame_end - sc.frame_start) * i / 4) for i in range(5)]
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); P = []; far = (0, '')
        for o in parts:
            e = o.evaluated_get(dg); m = e.to_mesh()
            if m and len(m.vertices):
                n = len(m.vertices); q = [see(sc, c, e.matrix_world @ m.vertices[i].co) for i in range(0, n, max(1, n // 200))]; P += q
                far = max(far, (max([max(-p.x, p.x - 1, -p.y, p.y - 1) for p in q if p.z > 0] or [0]), o.name))
            e.to_mesh_clear()
        x = [p.x for p in P if p.z > 0]; y = [p.y for p in P if p.z > 0]
        if not x: print(f'{c.name} frame {f}: subject is behind the camera'); continue
        cut = [n + f' {100 * d:.0f}%' for n, d in (('left', -min(x)), ('right', max(x) - 1), ('bottom', -min(y)), ('top', max(y) - 1)) if d > .005]
        w = min(1, max(x)) - max(0, min(x)); h = min(1, max(y)) - max(0, min(y)); whole += not cut
        line = f'fills {100 * w:.0f}% of the width, {100 * h:.0f}% of the height; ' + ('CUT at ' + ', '.join(cut) + f' (furthest out: {far[1]})' if cut else 'whole subject inside')
        if line != last: print(f'{c.name} frame {f}: {line}')
        last = line
    sc.frame_set(sc.frame_start)
    for o in parts:   # flat text turned away from the camera, or mirrored by a negative scale, reads backwards
        if o.type == 'FONT' and o.data.body.strip():
            M = o.matrix_world; n = (M.to_3x3() @ __import__('mathutils').Vector((0, 0, 1))) * (1 if M.determinant() > 0 else -1); p = see(sc, c, M.translation)
            if p.z > 0 and 0 < p.x < 1 and 0 < p.y < 1 and seen(o, c, M.translation) and (n.dot(c.matrix_world.translation - M.translation) < 0 or M.determinant() < 0): print(f'{c.name}: lettering {o.data.body[:20]!r} ({o.name}) is mirrored or faces away')
    if not whole: print(f'  -> {c.name} never shows the whole subject')
