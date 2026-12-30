"""Small Blender shape kit. Copy into the build script or `sys.path.insert(0, <this folder>); from kit import *`.
Every shape ends in finish(): bevelled edges, flat faces that stay flat, round faces that stay round.
Units are yours; `bevel` is in the same unit. All functions return the object."""
import bpy, bmesh, math
from mathutils import Vector


def mat(name, color, rough=.4, metal=0., bump=0., scale=60., coat=0.):
    """Principled material; bump>0 adds fine noise so the surface is not plastic."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for k, v in (('Base Color', (*color[:3], 1)), ('Roughness', rough), ('Metallic', metal), ('Coat Weight', coat)):
        p.inputs[k].default_value = v
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], p.inputs['Normal'])
    return m



def wood(name, light, dark, size=1., axis='X', rough=.45, coat=.3, end_grain=False):
    """Natural grain along the object's local `axis`; faces square to it get grain too, as on a real box (end_grain=True for a sawn board or log end). `size` is roughly the board width in scene units.
    Broad uneven figure + long fibres + pores; no wave texture, whose even stripes look like corduroy."""
    m = mat(name, light, rough, coat=coat); nt = m.node_tree; N, L = nt.nodes.new, nt.links.new
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); tc = N('ShaderNodeTexCoord'); where = tc.outputs['Object']
    if not end_grain:
        i = 'XYZ'.index(axis); o = [q for q in ('X', 'Y', 'Z') if q != axis][0]   # square faces: the grain runs along o instead
        s, t, n, a, g = N('ShaderNodeSeparateXYZ'), N('ShaderNodeCombineXYZ'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeMath'), N('ShaderNodeMath')
        L(where, s.inputs[0]); L(tc.outputs['Normal'], n.inputs[0]); a.operation = 'ABSOLUTE'; g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .75; L(n.outputs[i], a.inputs[0]); L(a.outputs[0], g.inputs[0])
        for q in 'XYZ': L(s.outputs[o if q == axis else axis if q == o else q], t.inputs[q])
        x = N('ShaderNodeMix'); x.data_type = 'VECTOR'; v = [k for k in x.inputs if k.type == 'VECTOR' and k.name in 'AB']; L(g.outputs[0], x.inputs[0]); L(where, v[0]); L(t.outputs[0], v[1]); where = next(k for k in x.outputs if k.type == 'VECTOR')
    # Local object coordinates repeat exactly across boards that share a material.
    offset = N('ShaderNodeMath'); offset.operation = 'MULTIPLY'; offset.inputs[1].default_value = 23 * size
    L(N('ShaderNodeObjectInfo').outputs['Random'], offset.inputs[0])
    origin = N('ShaderNodeVectorMath'); origin.operation = 'ADD'
    L(where, origin.inputs[0]); L(offset.outputs[0], origin.inputs[1])
    figure = N('ShaderNodeTexNoise'); figure.inputs['Scale'].default_value = 1.35 / size; figure.inputs['Detail'].default_value = 2.
    L(origin.outputs[0], figure.inputs['Vector'])
    bend = N('ShaderNodeVectorMath'); bend.operation = 'MULTIPLY_ADD'
    bend.inputs[1].default_value = (.17 * size,) * 3
    L(figure.outputs['Color'], bend.inputs[0]); L(origin.outputs[0], bend.inputs[2])
    where = bend.outputs[0]
    def layer(along, across, detail, distort, lo, hi):
        mp = N('ShaderNodeMapping'); k = [across / size] * 3; k['XYZ'.index(axis)] = along / size; mp.inputs['Scale'].default_value = k
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = distort
        r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = lo; r.inputs['From Max'].default_value = hi
        L(where, mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector']); L(n.outputs[0], r.inputs[0]); return r.outputs[0]
    def blend(f, a, b):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; i = [k for k in x.inputs if k.type == 'RGBA']; L(f, x.inputs[0])
        for sock, c in zip(i, (a, b)):
            if isinstance(c, tuple): sock.default_value = (*c[:3], 1)
            else: L(c, sock)
        return next(k for k in x.outputs if k.type == 'RGBA')
    mid = tuple(.5 * (a + b) for a, b in zip(light, dark))
    c = blend(layer(.35, 3, 3, 1.2, .35, .68), tuple(light), mid)          # broad figure
    fibres = layer(1.6, 34, 3, .22, .46, .74)
    c = blend(fibres, c, tuple(dark))               # fibres
    pores = layer(3, 110, 2, 0, .62, .72); c = blend(pores, c, tuple(.6 * x for x in dark))
    L(c, p.inputs['Base Color']); b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = .08; b.invert = True
    b.inputs['Distance'].default_value = .0012 * size
    L(pores, b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    sheen = N('ShaderNodeMapRange')
    sheen.inputs['To Min'].default_value = max(.02, rough - .045)
    sheen.inputs['To Max'].default_value = min(1., rough + .09)
    L(fibres, sheen.inputs[0]); L(sheen.outputs[0], p.inputs['Roughness'])
    return m


def finish(o, bevel=0., angle=35., segments=3):
    """Bake modifiers, then shade: smooth only across edges flatter than `angle`. Prevents the dark triangles that
    smooth shading leaves on flat faces, above all after a boolean."""
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = segments
        b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle); b.harden_normals = False
    if o.modifiers or not isinstance(o.data, bpy.types.Mesh):
        # evaluated in a scene of its own: in the full scene every part would recompute all parts before it
        t = bpy.data.scenes.new('finish'); t.collection.objects.link(o); 
        with bpy.context.temp_override(scene=t, view_layer=t.view_layers[0]): me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.scenes.remove(t)
    else: me = o.data.copy()
    old = o.data
    o.modifiers.clear(); o.data = me
    if isinstance(old, bpy.types.Mesh) and not old.users: bpy.data.meshes.remove(old)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(angle)); me.update()
    w = o.modifiers.new('normals', 'WEIGHTED_NORMAL'); w.keep_sharp = True
    return o


def _obj(name, bm, material, loc, rot, parent):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.parent = parent
    if material: me.materials.append(material)
    return o


def lathe(name, profile, material=None, seg=64, bevel=0., loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Revolve [(radius, z), ...] around Z. Radius 0 closes the end. Return to an inner radius to make it hollow."""
    bm = bmesh.new(); rings = []
    for r, z in profile:
        rings.append([bm.verts.new((0, 0, z))] if r <= 1e-9 else
                     [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg; f = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            f = list(dict.fromkeys(f))
            if len(f) > 2: bm.faces.new(f)
    return finish(_obj(name, bm, material, loc, rot, parent), bevel)


def prism(name, outline, depth, material=None, bevel=0., loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Extrude a closed 2D outline [(x, y), ...] by depth along Z, centred on Z."""
    bm = bmesh.new(); n = len(outline)
    lo, hi = ([bm.verts.new((x, y, z)) for x, y in outline] for z in (-depth / 2, depth / 2))
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(n): bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    return finish(_obj(name, bm, material, loc, rot, parent), bevel)


def rounded(w, h, r, n=8):
    """Outline of a w x h rectangle with corner radius r, for prism()."""
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6)
    return [(cx + r * math.cos(a + math.pi / 2 * i / n), cy + r * math.sin(a + math.pi / 2 * i / n))
            for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, math.pi / 2), (r - w / 2, r - h / 2, math.pi), (w / 2 - r, r - h / 2, 1.5 * math.pi))
            for i in range(n + 1)]


def tube(name, points, radius, material=None, closed=False, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Smooth round wire or pipe through 3D points."""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = radius; c.bevel_resolution = 5; c.use_fill_caps = True
    s = c.splines.new('BEZIER'); s.bezier_points.add(len(points) - 1); s.use_cyclic_u = closed
    for b, p in zip(s.bezier_points, points): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.parent = parent
    if material: c.materials.append(material)
    return o


def loft(name, sections, material=None, up=(0, 0, 1), seg=40, steps=8, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """One smooth body through cross-sections: a cast arm, an animal, a boot, a handle. sections = [(centre, width, height, roundness), ...] from one end to the other:
    width is sideways, height along `up` as far as the path allows; roundness 1 = ellipse, .3 = soft box. Both ends are closed; end with a small section for a rounded tip.
    When the path runs along `up` (a leg, a neck), pass another up, for example (0, 1, 0)."""
    S = [(Vector(c), w, h, q) for c, w, h, q in sections]; U = Vector(up).normalized(); n = len(S)
    def at(i, t):
        a, b, c, d = (S[min(n - 1, max(0, k))] for k in (i - 1, i, i + 1, i + 2)); f = lambda p, q, r, s: q + ((r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) * .5
        return f(a[0], b[0], c[0], d[0]), *(max(1e-5, f(a[k], b[k], c[k], d[k])) for k in (1, 2)), min(1, max(.12, f(a[3], b[3], c[3], d[3])))
    R = [at(i, k / steps) for i in range(n - 1) for k in range(steps)] + [at(n - 2, 1)]; bm = bmesh.new(); rings = []; side = None
    for i, (c, w, h, q) in enumerate(R):
        t = (R[min(i + 1, len(R) - 1)][0] - R[max(i - 1, 0)][0]).normalized(); s = t.cross(U)
        s = s.normalized() if s.length > .15 or side is None else (side - t * side.dot(t)).normalized()
        if side is not None and s.dot(side) < 0: s = -s
        side = s; v = s.cross(t).normalized(); ring = []
        for j in range(seg):
            a = 2 * math.pi * j / seg; x, y = math.cos(a), math.sin(a); ring.append(bm.verts.new(c + s * (w / 2 * math.copysign(abs(x) ** q, x)) + v * (h / 2 * math.copysign(abs(y) ** q, y))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(seg): bm.faces.new((a[j], a[(j + 1) % seg], b[(j + 1) % seg], b[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(_obj(name, bm, material, loc, rot, parent))


def cut(o, cutter, bevel=0.):
    """Subtract cutter from o, delete the cutter, and repair the shading. Cut before adding fine bevels elsewhere."""
    bpy.context.view_layer.update()
    for m in [m for m in o.modifiers if m.type == 'WEIGHTED_NORMAL']: o.modifiers.remove(m)
    b = o.modifiers.new('cut', 'BOOLEAN'); b.object = cutter; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'
    finish(o, bevel); bpy.data.objects.remove(cutter, do_unlink=True)
    return o


def ring_of(make, count, radius, axis='Z'):
    """Call make(i, location, angle) for evenly spaced bolts, spokes, teeth or studs."""
    out = []
    for i in range(count):
        a = 2 * math.pi * i / count; u, v = radius * math.cos(a), radius * math.sin(a)
        out.append(make(i, Vector({'X': (0, u, v), 'Y': (u, 0, v), 'Z': (u, v, 0)}[axis]), a))
    return out


def window_light(name, target, offset, size, strength=16., roll=0., panes=1, gap=0., spread=1., color=(1.,.81,.59)):
    """Cycles raking light. Target + offset is the source. Size & gap in scene units, roll & spread in degrees. Returns lights."""
    from mathutils import Matrix
    if len(target)!=3 or len(offset)!=3 or len(color)!=3 or len(size)!=2:
        raise ValueError('Expected XYZ, XYZ, RGB and a width-height pair')
    if type(panes) is not int or panes < 1 or not all(math.isfinite(n) for n in (*target,*offset,*color,*size,strength,roll,gap,spread)):
        raise ValueError('Use a positive pane count and finite values')
    source = Vector(offset)
    w, h = size
    strip = (h - gap * (panes-1)) / panes
    if source.length == 0 or w <= 0 or strip <= 0 or gap < 0 or strength <= 0 or not 0 < spread <= 180:
        raise ValueError('Offset the source, leave a positive aperture and choose positive power and spread')
    basis = (-source).to_track_quat('-Z','Y').to_matrix() @ Matrix.Rotation(math.radians(roll), 3, 'Z')
    lights = []
    for i in range(panes):
        data = bpy.data.lights.new(name, 'AREA')
        data.shape, data.size, data.size_y = 'RECTANGLE', w, strip
        data.color, data.spread = color, math.radians(spread)
        data.normalize, data.energy = False, strength
        lamp = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(lamp)
        lamp.location = Vector(target) + source + basis @ Vector((0, (i-(panes-1)/2)*(strip+gap), 0))
        lamp.rotation_euler = basis.to_euler()
        lights.append(lamp)
    return lights


def slow_beat(t, start, event, end, rate=.3):
    """Local slow motion for an explanatory shot. Use one unit for all times.
    The event and endpoints stay fixed. Playback returns to normal speed at both ends.
    """
    if not all(math.isfinite(x) for x in (t,start,event,end,rate)) or not start < event < end or not 0 < rate <= 1:
        raise ValueError('Use finite times, start < event < end and 0 < rate <= 1')
    if not start < t < end:
        return t
    delta = t-event
    span = end-event if delta > 0 else event-start
    return t-(1-rate)*delta*(1-abs(delta)/span)**2


def push_in(wide, target, first, settle, factor=2.):
    """Return a second camera that closes on a fixed XYZ in world space, keeping the view direction.
    Start from the current pose of a still camera. Use the returned camera by name for the video.
    """
    if wide.type != 'CAMERA' or wide.data.type not in ('ORTHO', 'PERSP'):
        raise ValueError('Use a perspective or orthographic camera')
    if type(first) is not int or type(settle) is not int or first >= settle:
        raise ValueError('Give two increasing frame numbers')
    if len(target)!=3 or not all(math.isfinite(n) for n in (*target, factor)) or factor <= 1:
        raise ValueError('Give a finite world point and magnification greater than one')
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    start, rotation, _ = wide.matrix_world.decompose()
    local = rotation.inverted() @ (Vector(target) - start)
    lens = wide.data
    ortho = lens.type == 'ORTHO'
    depth = -local.z if ortho else -local.z / factor
    if not lens.clip_start < depth <= -local.z < lens.clip_end:
        raise ValueError('Target outside camera clipping range during the move')
    # The image centre can be off the optical axis on a shifted lens.
    centre = sum(lens.view_frame(scene=scene), Vector()) / 4
    if ortho:
        centre /= factor
        centre.z = local.z
    else:
        centre *= -depth / centre.z
    end = start + rotation @ (local-centre)
    data = lens.copy()
    data.animation_data_clear()
    shot = bpy.data.objects.new(wide.name+' Detail', data)
    scene.collection.objects.link(shot)
    shot.rotation_mode = 'QUATERNION'
    shot.rotation_quaternion = rotation
    for frame, position in ((first, start), (settle, end)):
        shot.location = position
        shot.keyframe_insert('location', frame=frame)
        if ortho:
            data.ortho_scale = lens.ortho_scale if frame==first else lens.ortho_scale/factor
            data.keyframe_insert('ortho_scale', frame=frame)
        elif data.dof.use_dof and data.dof.focus_object is None:
            data.dof.focus_distance = lens.dof.focus_distance if frame==first else depth
            data.keyframe_insert('dof.focus_distance', frame=frame)
    return shot


def _keyed_channel(owner, path, index):
    # Actions may contain slots for other objects. Only this binding owns the channel.
    if owner.action and owner.action_slot:
        for layer in owner.action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(owner.action_slot)
                if bag and bag.fcurves.find(path, index=index):
                    return True
    return any(_keyed_channel(child, path, index) for child in getattr(owner, 'strips', ()))


def link_control(obj, path, index, source, key, expression='v'):
    """Drive one unused transform axis from a numeric object property v. Use a simple Blender expression."""
    value = source.get(key) if isinstance(source, bpy.types.Object) and isinstance(key, str) else None
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError('Create a numeric custom property on the control object first.')
    if type(index) is not int or index < 0:  # Blender treats -1 as every axis.
        raise ValueError('Choose a single transform axis by index.')
    anim = obj.animation_data
    if anim and anim.drivers.find(path, index=index):
        raise ValueError('This channel already has a driver.')
    if anim and (_keyed_channel(anim, path, index) or any(
            _keyed_channel(s, path, index) for track in anim.nla_tracks for s in track.strips)):
        raise ValueError('This channel already has animation.')
    curve = obj.driver_add(path, index)
    driver = curve.driver
    variable = driver.variables.new()
    variable.name = 'v'
    variable.type = 'SINGLE_PROP'
    variable.targets[0].id = source
    variable.targets[0].data_path = '["' + bpy.utils.escape_identifier(key) + '"]'
    driver.type = 'SCRIPTED'
    driver.expression = expression
    return curve
