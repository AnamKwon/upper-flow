"""What each camera really shows of the subject, measured, before any expensive render.
<blender-python> framing.py model.blend ROOT[,ROOT2] [camera,camera]
<blender-python> framing.py model.blend --visible 'part name' ['another part']
<blender-python> framing.py model.blend --sweep 10,18,24 'part' ['part 2'] [--cameras @timeline 'Camera B']
--sweep: project mesh or FONT silhouettes at exact frames, including occluded and cropped samples.
FONT reports local XY orientation and the +X baseline in screen degrees (+Y up). Curved text needs visual review.
Default @timeline follows cuts. Bake simulations. Viewport geometry. Volume-only boundaries are skipped. Inspect attenuation and glass in a render.
<blender-python> framing.py model.blend --track 'moving object' 'camera'
--track: project the object's origin through one camera on every frame. "opposed"
means screen travel goes against the subject's own movement for the indicated
intervals (ignore steps shorter than 0.5 pixel). No occlusion test or cuts.
--visible: sample the saved camera and pose only. Use exact names of individual
surfaces. This is a geometry diagnostic. Glass and shader effects need a render.
ROOT: name (or prefix) of the subject's root object or parts. For each camera: share of the frame, which edges cut the subject, first to last frame, and lettering that projects mirrored or points left at sampled frames.
Smoke, steam, spray, wake and light beams are left out. A CUT names the part that leaves the picture: do not explain it away, move the camera."""
import bpy, math, os, re, sys
from collections import Counter
from bpy_extras.object_utils import world_to_camera_view as see
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
if len(a)<2: sys.exit(__doc__)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0]), use_scripts=False)
sc = bpy.context.scene

def medium(material):
    if not material or not material.node_tree:
        return False
    target = 'CYCLES' if sc.render.engine=='CYCLES' else 'EEVEE'
    output = material.node_tree.get_output_node(target)
    return bool(output and output.inputs['Volume'].is_linked and not output.inputs['Surface'].is_linked)


def volume_only(obj):
    # Leave mixed surfaces in the test. A name such as fog or haze is not material evidence.
    return bool(obj.type=='MESH' and obj.material_slots and all(medium(slot.material) for slot in obj.material_slots))


def prepare_view():
    # Viewport ray casts include objects that are invisible to the render camera.
    masked = []
    for obj in list(bpy.context.view_layer.objects):
        if not obj.hide_get() and (obj.hide_render or not obj.visible_camera or volume_only(obj)):
            obj.hide_set(True)
            masked.append(obj)
    bpy.context.view_layer.update()
    return masked

def visible(names):
    cam = sc.camera
    if not names or not cam or cam.data.type not in ('PERSP','ORTHO'):
        sys.exit('Name the parts and save a perspective or orthographic camera.')
    prepare_view()
    dg = bpy.context.evaluated_depsgraph_get()
    forward = cam.matrix_world.to_quaternion() @ Vector((0,0,-1))
    near, far = cam.data.clip_start, cam.data.clip_end
    for name in names:
        part = sc.objects.get(name)
        if not part or part.type not in ('MESH','CURVE','FONT','SURFACE') or not part.visible_get():
            sys.exit(f'Choose an exact, visible surface name: {name}')
        obj = part.evaluated_get(dg)
        mesh = obj.to_mesh()
        try:
            faces = mesh.polygons
            count = min(len(faces), 48)
            if not count: sys.exit(f'No faces on {name}')
            points = [obj.matrix_world @ faces[i*len(faces)//count].center for i in range(count)]
        finally:
            obj.to_mesh_clear()
        clear, blocked = 0, Counter()
        for point in points:
            x,y,z = see(sc,cam,point)
            if not (0<=x<=1 and 0<=y<=1 and near<=z<=far):
                blocked['out of frame'] += 1
                continue
            ray = forward if cam.data.type=='ORTHO' else (point-cam.matrix_world.translation)/z
            origin = point - ray*(z-near)
            hit,_,_,_,first,_ = sc.ray_cast(dg,origin,ray.normalized(),distance=(far-near)*ray.length)
            if hit and first == part:
                clear += 1
            else:
                blocked[first.name if hit else 'no surface'] += 1
        print(f'{name}: {clear}/{count} first hits', *[f'{n} {obj}' for obj,n in blocked.most_common(3)])

def track(subject, camera):
    obj, cam = sc.objects.get(subject), sc.objects.get(camera)
    if not obj or not cam or cam.type!='CAMERA' or cam.data.type not in ('ORTHO','PERSP'):
        sys.exit('Give an exact object and a perspective or orthographic camera name.')
    render = sc.render
    w = render.resolution_x * render.resolution_percentage / 100
    h = render.resolution_y * render.resolution_percentage / 100
    def project(position):
        x,y,z=see(sc,cam,position)
        if cam.data.clip_start <= z <= cam.data.clip_end:
            return Vector((x*w,y*h))
    def add(spans, start, end):
        if spans and end == spans[-1][1]+1:
            spans[-1][1]=end
        else:
            spans.append([start,end])
    def ranges(spans):
        return ', '.join(str(i) if i==j else f'{i}-{j}' for i,j in spans) or 'none'
    outside, opposed = [], []
    previous = last = None
    for frame in range(sc.frame_start,sc.frame_end+1):
        sc.frame_set(frame)
        position=obj.matrix_world.translation.copy()
        point=project(position)
        if point is None or not (0<=point.x<=w and 0<=point.y<=h):
            add(outside,frame,frame)
            point=None
        elif last is not None:
            # Project both positions through this frame's camera to isolate subject motion.
            fixed=project(previous)
            if fixed is not None:
                motion, screen = point-fixed, point-last
                if min(motion.length,screen.length)>=.5 and motion.dot(screen)<0:
                    add(opposed,frame-1,frame)
        previous, last = position, point
    print(f'{subject} in {camera}: outside {ranges(outside)}; opposed {ranges(opposed)}')


def lettering(cam, obj):
    # Project local text axes at the origin. A depth flip alone cannot reverse flat type.
    m = cam.matrix_world.normalized().inverted() @ obj.matrix_world
    p = m.translation
    def axis(i):
        d = m.to_3x3().col[i].copy()
        if cam.data.type == 'PERSP':
            d = d * (-p.z) + p * d.z
        return d.xy.normalized()
    x, y = axis(0), axis(1)
    area = x.x*y.y - x.y*y.x
    if abs(area)<1e-5 or cam.data.type not in ('ORTHO','PERSP'):
        return 'orientation unresolved', False
    angle = math.degrees(math.atan2(x.y,x.x))
    parity = 'mirrored' if area<0 else 'normal'
    return f'orientation {parity}, baseline {angle:.1f} deg', area<0 or x.x < -1e-5


def silhouette(dg, cam, frame, part):
    from mathutils.bvhtree import BVHTree
    prefix = f'F{frame} {cam.name} / {part.name}'
    obj = part.evaluated_get(dg)
    if obj.hide_render or not obj.visible_camera or not part.visible_get():
        print(prefix, 'hidden')
        return
    text = obj.type=='FONT'
    shape = obj.to_mesh() if text else obj.data
    try:
        vs = [obj.matrix_world @ v.co for v in shape.vertices]
        faces = [p.vertices[:] for p in shape.polygons]
    finally:
        if text:
            obj.to_mesh_clear()
    if not faces:
        print(prefix, 'no faces')
        return
    near,far = cam.data.clip_start,cam.data.clip_end
    projected = [see(sc,cam,v) for v in vs]
    if min(p.z for p in projected)<near or max(p.z for p in projected)>far:
        print(prefix, 'depth clip')
        return
    u,v,_ = zip(*projected)
    x0,y0 = min(u),min(v)
    w,h = max(u)-x0,max(v)-y0
    # Cast into this mesh first, even outside the frame. Only its silhouette counts.
    tree = BVHTree.FromPolygons(vs,faces)
    corners = cam.data.view_frame(scene=sc)
    mat = cam.matrix_world.normalized()
    corner = corners[2]
    right,up = corners[1]-corner,corners[3]-corner
    blocked = Counter()
    clear = outside = 0
    # Thin letter strokes can fall between coarse mesh samples.
    samples = 64 if text else 16
    for i in range(samples):
        for j in range(samples):
            x,y = x0+w*(i+.5)/samples,y0+h*(j+.5)/samples
            p = corner+right*x+up*y
            ray = Vector((0,0,-1)) if cam.data.type=='ORTHO' else p/(-p.z)
            origin = mat @ (p-ray*(-p.z-near))
            direction = mat.to_3x3() @ ray
            length = (far-near)*direction.length
            direction.normalize()
            if tree.ray_cast(origin,direction,length)[0] is None:
                continue
            if not (0<=x<=1 and 0<=y<=1):
                outside+=1
                continue
            hit,_,_,_,first,_ = sc.ray_cast(dg,origin,direction,distance=length)
            if hit and first==part:
                clear+=1
            else:
                blocked[first.name if hit else 'unresolved']+=1
    count = clear+outside+sum(blocked.values())
    print(prefix, f'visible {clear}/{count} outside {outside}' if count else 'no samples',
          f'extent {w:.1%} x {h:.1%}',*[f'{n} {o}' for o,n in blocked.most_common(3)],
          *([lettering(cam,obj)[0]] if text else []))


def sweep(args):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    from shots import prepare
    if len(args)<2: sys.exit(__doc__)
    try:
        frames = [int(x) for x in args[0].split(',')]
    except ValueError:
        sys.exit('Use frame numbers separated by commas.')
    if any(not sc.frame_start<=f<=sc.frame_end for f in frames):
        sys.exit('Choose frames in the scene range.')
    split = args.index('--cameras') if '--cameras' in args else len(args)
    choices = args[split+1:] if split<len(args) else ['@timeline']
    parts = [sc.objects.get(name) for name in args[1:split]]
    if not choices or not parts or any(not o or o.type not in ('MESH','FONT') for o in parts):
        sys.exit('Use exact mesh or FONT names and exact camera names.')
    choose = prepare(sc,choices)
    for frame in frames:
        for choice in choices:
            choose(choice,frame)
            masked = prepare_view()
            dg = bpy.context.evaluated_depsgraph_get()
            cam = sc.camera.evaluated_get(dg)
            if cam.data.type not in ('ORTHO','PERSP'):
                sys.exit('Use a perspective or orthographic camera.')
            for part in parts:
                silhouette(dg,cam,frame,part)
            # A camera-invisible blocker can reappear on a later frame.
            for obj in masked:
                obj.hide_set(False)

if a[1]=='--sweep':
    sweep(a[2:])
    sys.exit()
if a[1]=='--track':
    if len(a)!=4: sys.exit(__doc__)
    track(*a[2:])
    sys.exit()
if a[1]=='--visible':
    visible(a[2:])
    sys.exit()
roots = tuple(a[1].split(','))
LOOSE = re.compile(r'(?i)smoke|steam_|steam puff|soft steam|vapou?r|mist|spray|foam|wake|wash|splash|bow wave|beam|dust|mote|glow|halo|shadow')
def mine(o):
    while o:
        if o.name.startswith(roots): return True
        o = o.parent
parts = [o for o in sc.objects if o.type in ('MESH', 'CURVE', 'FONT') and not o.hide_render and mine(o) and not LOOSE.search(o.name) and not volume_only(o)]
if not parts: sys.exit(f'no visible part under {roots}')
for proxy in list(bpy.context.view_layer.objects):
    if volume_only(proxy):
        proxy.hide_set(True)
bpy.context.view_layer.update()

def seen(o, c, at):   # nothing in front of it: lettering on the far side of a hull is no defect
    mat = c.matrix_world.normalized()
    origin = mat.translation
    if c.data.type == 'ORTHO':
        point = mat.inverted() @ at
        origin = mat @ Vector((point.x,point.y,-c.data.clip_start))
    v = at - origin
    hit, _, _, _, first, _ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), origin, v.normalized(), distance=v.length)
    return not hit or first==o
cams = [bpy.data.objects[n] for n in a[2].split(',')] if len(a) > 2 else [o for o in sc.objects if o.type == 'CAMERA']
bound = {m.frame: m.camera for m in sc.timeline_markers if m.camera}
if bound: print('cameras bound to timeline markers:', {f: c.name for f, c in sorted(bound.items())})
for c in cams:
    whole = 0; last = None; frames = [round(sc.frame_start + (sc.frame_end - sc.frame_start) * i / 4) for i in range(5)]
    for f in dict.fromkeys(frames):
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
        for o in parts:
            if o.type != 'FONT' or not o.data.body.strip():
                continue
            e = o.evaluated_get(dg)
            if e.hide_render or not e.visible_camera:
                continue
            cam = c.evaluated_get(dg)
            at = e.matrix_world.translation
            p = see(sc,cam,at)
            status, check = lettering(cam,e)
            if check and cam.data.clip_start<p.z<cam.data.clip_end and 0<p.x<1 and 0<p.y<1 and seen(o,cam,at):
                print(f'{c.name} frame {f}: lettering {o.data.body[:20]!r} ({o.name}) {status}')
    sc.frame_set(sc.frame_start)
    if not whole: print(f'  -> {c.name} never shows the whole subject')
