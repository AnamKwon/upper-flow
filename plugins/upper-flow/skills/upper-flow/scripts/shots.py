"""Select a fixed camera or Blender's bound cuts, even when rendering out of order."""
from bisect import bisect_right


def prepare(scene, choices):
    cameras = {o.name:o for o in scene.objects if o.type=='CAMERA'}
    for name in choices:
        if name and name!='@timeline' and name not in cameras:
            raise SystemExit(f'no camera {name!r}. Available: ' + ', '.join(cameras))
    cuts = sorted(((m.frame, m.camera) for m in scene.timeline_markers if m.camera),
                  key=lambda m:m[0])
    times = [t for t,_ in cuts]
    saved = scene.camera
    if '@timeline' in choices:
        if len(set(times))!=len(times):
            raise SystemExit('Multiple camera cuts on one frame. Keep one camera there.')
        if not cuts and not saved:
            raise SystemExit('No scene camera or camera cuts')
        print('Camera cuts:', [(t,cam.name) for t,cam in cuts] or [('all',saved.name)])
    # Rendering a still can re-apply camera markers. Work on the loaded copy only.
    for marker in list(scene.timeline_markers):
        if marker.camera:
            scene.timeline_markers.remove(marker)

    def choose(name, frame):
        if name!='@timeline':
            scene.camera = cameras[name]
        elif cuts:
            scene.camera = cuts[max(0,bisect_right(times,frame)-1)][1]
        else:
            scene.camera = saved
        scene.frame_set(frame)
        return scene.camera.name
    return choose


def event_camera(name, subject, frames, side, margin=.18, lens=50):
    """Make a stationary perspective camera around a moving mesh's sampled world bounds.

    The scene aspect and animation must be final. Bake physics before sampling.
    side points from the subject toward the camera. margin is a fraction per edge.
    Each call leaves the active camera and frame as found. Inspect occlusion separately.
    """
    import math
    import bpy
    from mathutils import Vector

    scene=bpy.context.scene
    times=list(frames)
    if not times or any(type(t) is not int or not scene.frame_start<=t<=scene.frame_end for t in times):
        raise ValueError('Supply frame numbers in the scene range')
    if subject.type!='MESH' or scene.objects.get(subject.name)!=subject:
        raise ValueError('Use a mesh from this scene')
    if len(side)!=3 or not all(math.isfinite(v) for v in (*side,margin,lens)):
        raise ValueError('Supply a finite direction, margin and focal length')
    direction=Vector(side)
    if direction.length==0 or not 0<=margin<.5 or lens<1:
        raise ValueError('Choose a nonzero direction, 0 <= margin < .5 and lens >= 1 mm')
    frame,sub,active=scene.frame_current,scene.frame_subframe,scene.camera
    coords=[]
    try:
        for t in times:
            scene.frame_set(t)
            obj=subject.evaluated_get(bpy.context.evaluated_depsgraph_get())
            if not obj.data.vertices:
                raise ValueError('The subject has no visible geometry')
            coords.extend(obj.matrix_world @ Vector(v) for v in obj.bound_box)
    finally:
        scene.frame_set(frame,subframe=sub)
        scene.camera=active
    rotation=(-direction).to_track_quat('-Z','Y')
    inv=rotation.inverted()
    origin=coords[0]
    local=[inv @ (p-origin) for p in coords]
    center=Vector((min(axis)+max(axis))*.5 for axis in zip(*local))
    points=[p-center for p in local]
    data=bpy.data.cameras.new(name)
    data.lens=lens
    # Frustum slopes from Blender include sensor fit, aspect and non-square pixels.
    corner=data.view_frame(scene=scene)[0]
    sx=abs(corner.x/corner.z)*(1-2*margin)
    sy=abs(corner.y/corner.z)*(1-2*margin)
    distance=max(z+max(abs(x)/sx,abs(y)/sy,2*data.clip_start) for x,y,z in points)
    data.clip_end=max(data.clip_end,2*(distance-min(p.z for p in points)))
    cam=bpy.data.objects.new(name,data)
    scene.collection.objects.link(cam)
    cam.location=origin+rotation @ (center+Vector((0,0,distance)))
    cam.rotation_euler=rotation.to_euler()
    bpy.context.view_layer.update()
    return cam


def arc_camera(name, start, end, *, lens=40):
    """Return an unbound upright camera. Each endpoint is (frame, eye XYZ, aim XYZ).
    Follow the shorter horizontal arc as aim, radius and elevation ease together.
    Inspect both the image and the path for occlusion before choosing the shot.
    """
    import bpy, math
    from mathutils import Vector
    scene = bpy.context.scene
    first, last = start[0], end[0]
    if (type(first) is not int or type(last) is not int or
            not scene.frame_start <= first < last <= scene.frame_end):
        raise ValueError('Use two increasing frames in the scene range')
    if not math.isfinite(lens) or not 1 <= lens <= 5000:
        raise ValueError('Use a focal length from 1 to 5000 mm')
    poses = []
    for _, eye, aim in (start, end):
        if len(eye)!=3 or len(aim)!=3 or not all(math.isfinite(v) for v in (*eye,*aim)):
            raise ValueError('Supply finite world coordinates')
        offset = Vector(eye)-Vector(aim)
        if offset.xy.length < 1e-6:
            raise ValueError('An upright arc needs a horizontal direction at both ends')
        poses.append((Vector(aim),offset.xy.length,offset.z,math.atan2(offset.y,offset.x)))
    (a,ra,za,ta),(b,rb,zb,tb) = poses
    turn = math.remainder(tb-ta,2*math.pi)
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_start = min(data.clip_start, min(ra,rb)*.1)
    data.clip_end = max(data.clip_end, 2*max(math.hypot(ra,za),math.hypot(rb,zb)))
    cam = bpy.data.objects.new(name,data)
    scene.collection.objects.link(cam)
    cam.rotation_mode = 'QUATERNION'
    prior = None
    for f in range(first,last+1):
        t = (f-first)/(last-first)
        u = t*t*(3-2*t)
        angle = ta+u*turn
        r = ra+u*(rb-ra)
        offset = Vector((r*math.cos(angle),r*math.sin(angle),za+u*(zb-za)))
        cam.location = a.lerp(b,u)+offset
        q = (-offset).to_track_quat('-Z','Y')
        if prior and q.dot(prior)<0:
            q.negate()
        cam.rotation_quaternion = prior = q
        cam.keyframe_insert('location',frame=f)
        cam.keyframe_insert('rotation_quaternion',frame=f)
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return cam
