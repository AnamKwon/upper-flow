"""Surfaces and surroundings that primitive shapes cannot give: layered worn paint, rock, ground, water, sky with a key light, final look.
Copy into the build script or `sys.path.insert(0, <this folder>); from outdoor import *`. 1 unit = 1 m; pass `size` to rescale a pattern."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree


class Nodes:
    """Short shader maths: t = Nodes(material_or_world); t.noise(P, 3); t.mix(mask, a, b); t.out(t.pbr(color, rough, normal))"""
    def __init__(s, idb):
        if not idb.node_tree: idb.use_nodes = True
        s.t = idb.node_tree; s.t.nodes.clear()
    def n(s, kind, **kw):
        d = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(d, k, v)
        return d
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif v is not None: sock.default_value = (*v, 1) if sock.type == 'RGBA' and len(v) == 3 else v
    def m(s, op, a, b=None, clamp=False):
        d = s.n('Math', operation=op, use_clamp=clamp); s.set(d.inputs[0], a); s.set(d.inputs[1], b); return d.outputs[0]
    def pos(s): return s.n('NewGeometry').outputs['Position']
    def geo(s, k): return s.n('NewGeometry').outputs[k]
    def obj(s): return s.n('TexCoord').outputs['Object']
    def xyz(s, v): d = s.n('SeparateXYZ'); s.set(d.inputs[0], v); return d.outputs
    def vec(s, x, y, z):
        d = s.n('CombineXYZ')
        for i, v in enumerate((x, y, z)): s.set(d.inputs[i], v)
        return d.outputs[0]
    def scale(s, v, k): d = s.n('VectorMath', operation='MULTIPLY'); s.set(d.inputs[0], v); s.set(d.inputs[1], k if isinstance(k, tuple) else (k,) * 3); return d.outputs[0]
    def add(s, a, b): d = s.n('VectorMath', operation='ADD'); s.set(d.inputs[0], a); s.set(d.inputs[1], b); return d.outputs[0]
    def noise(s, v, scale, detail=5, rough=.58, warp=0., color=False):
        d = s.n('TexNoise'); s.set(d.inputs['Vector'], v)
        for k, x in (('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', warp)): d.inputs[k].default_value = x
        return d.outputs[1 if color else 0]
    def edge(s, v, scale): d = s.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); s.set(d.inputs['Vector'], v); d.inputs['Scale'].default_value = scale; return d.outputs[0]
    def step(s, x, a, b, lo=0., hi=1.):
        """0..1 (or lo..hi) soft step while x goes from a to b; a > b reverses it."""
        d = s.n('MapRange', interpolation_type='SMOOTHSTEP')
        for i, v in enumerate((x, a, b, lo, hi)): s.set(d.inputs[i], v)
        return d.outputs[0]
    def ramp(s, x, *stops):
        d = s.n('ValToRGB'); s.set(d.inputs[0], x); e = d.color_ramp.elements
        while len(e) < len(stops): e.new(1)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
        return d.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        d = s.n('Mix', data_type='RGBA', blend_type=mode); s.set(d.inputs[0], f); s.set(d.inputs[6], a); s.set(d.inputs[7], b); return d.outputs[2]
    def bump(s, h, dist, strength=.8, normal=None):
        d = s.n('Bump'); s.set(d.inputs['Height'], h); d.inputs['Strength'].default_value = strength; d.inputs['Distance'].default_value = dist; s.set(d.inputs['Normal'], normal); return d.outputs[0]
    def pbr(s, color, rough=.8, normal=None, metal=0., **kw):
        d = s.n('BsdfPrincipled')
        for k, v in dict({'Base Color': color, 'Roughness': rough, 'Normal': normal, 'Metallic': metal}, **kw).items(): s.set(d.inputs[k], v)
        return d.outputs[0]
    def out(s, sh, world=False): s.t.links.new(sh, s.n('OutputWorld' if world else 'OutputMaterial').inputs[0])


def _k(c, f): return tuple(min(1, x * f) for x in c)


def worn(name, coat, under=(.24, .1, .06), amount=.15, size=1., under_metal=0., rough=.6, streaks=.35, bricks=False, bands=(), cracks=0.):
    """A coat that has aged: mottled colour, runs below edges, dirt near the ground, and patches where it has come off
    down to `under` with a dark lip and a real step in height. For painted metal use under=(.2,.07,.03) (rust) and size about .1 of the object.
    bands: [(z0, z1, colour)] painted hoops in object z. `amount` 0..1 is how much coat is missing: .1-.2 is a used object that is cared for, .4 a ruin. cracks=1 adds a crack network: only for old plaster and concrete,
    never for painted metal or wood, where it looks like marble."""
    m = bpy.data.materials.new(name); t = Nodes(m); O = t.obj(); x, y, z = t.xyz(O); q = 1 / size; m.diffuse_color = (*coat, 1)
    a, b, c = t.noise(O, .7 * q, 7, .62, .3), t.noise(O, 3 * q, 6, .64), t.noise(O, 16 * q, 4, .65)
    paint = t.ramp(b, (.28, _k(coat, .66)), (.5, coat), (.74, _k(coat, 1.16)))
    zz = t.m('ADD', z, t.m('MULTIPLY', c, .06 * size))
    for lo, hi, col in bands:
        on = t.m('MULTIPLY', t.m('GREATER_THAN', zz, lo), t.m('LESS_THAN', zz, hi)); on = t.m('MULTIPLY', on, t.step(t.noise(O, 5 * q, 6, .75), .72, .56))
        paint = t.mix(on, paint, t.ramp(b, (.25, _k(col, .5)), (.5, col), (.76, _k(col, 1.3))))
    runs = t.noise(t.scale(O, (3.6 * q, 3.6 * q, .2 * q)), 1.6, 6, .62)
    paint = t.mix(t.step(runs, .5, .7, 0, streaks * .75), paint, _k(under, .8))
    paint = t.mix(t.step(t.noise(t.scale(O, (2 * q, 2 * q, .12 * q)), 2.1, 6), .54, .76, 0, streaks), paint, _k(coat, .22))
    crack = t.m('MULTIPLY', t.step(t.edge(t.add(O, t.scale(t.noise(O, 1.6 * q, 5, color=True), 1.0 * size)), .75 * q), .014, .003), t.step(a, .44, .55, 0, cracks))
    paint = t.mix(crack, paint, _k(coat, .06))
    off = .67 - .2 * amount; p = t.m('ADD', t.m('MULTIPLY', a, .72), t.m('MULTIPLY', b, .34))
    gone = t.step(p, off, off + .01); lip = t.step(t.m('ABSOLUTE', t.m('SUBTRACT', p, off)), .012, 0)
    base = t.ramp(b, (.3, _k(under, .55)), (.55, under), (.75, _k(under, 1.5))); joint = 0.
    if bricks:
        ang = t.m('MULTIPLY', t.m('ARCTAN2', x, t.m('MULTIPLY', y, -1)), 2.2) if bricks == 'round' else t.m('ADD', x, y)
        d = t.n('TexBrick'); t.set(d.inputs['Vector'], t.vec(ang, z, 0))
        for k, v in (('Color1', (*under, 1)), ('Color2', (*_k(under, .6), 1)), ('Mortar', (.32, .29, .25, 1)), ('Scale', 1.), ('Mortar Size', .014 * size), ('Brick Width', .34 * size), ('Row Height', .115 * size)): d.inputs[k].default_value = v
        base = t.mix(.35, d.outputs[0], base); joint = d.outputs[1]
    col = t.mix(t.m('MULTIPLY', lip, .6), t.mix(gone, paint, base), _k(under, .22))
    h = t.m('ADD', t.m('SUBTRACT', 1, gone), t.m('ADD', t.m('MULTIPLY', c, .14), t.m('MULTIPLY', b, .3)))
    h = t.m('SUBTRACT', h, t.m('ADD', t.m('MULTIPLY', t.m('MULTIPLY', gone, joint), .45), t.m('MULTIPLY', crack, .7)))
    t.out(t.pbr(col, t.step(gone, 0, 1, rough, .9), t.bump(h, .03 * size), t.m('MULTIPLY', gone, under_metal))); return m


def rock_mat(name='Rock', tones=((.05, .045, .04), (.14, .12, .105), (.33, .29, .25)), water=None, green=.6, size=1.):
    """Strata, cavities, bright worn edges, growth on flat tops and, if `water` (world z) is given, a dark wet band above it."""
    m = bpy.data.materials.new(name); t = Nodes(m); P = t.pos(); x, y, z = t.xyz(P); up = t.xyz(t.geo('Normal'))[2]; q = 1 / size
    mid, fine = t.noise(P, 1.3 * q, 7, .62), t.noise(P, 9 * q, 6, .7); strata = t.noise(t.scale(P, (.35 * q, .35 * q, 3 * q)), 1, 5, .6, .6)
    c = t.mix(.5, t.ramp(mid, (.28, tones[0]), (.5, tones[1]), (.78, tones[2])), t.ramp(strata, (.3, _k(tones[1], .7)), (.5, _k(tones[2], .75)), (.7, tones[1])))
    pt = t.geo('Pointiness'); c = t.mix(t.step(pt, .505, .56, 0, .5), c, _k(tones[2], 1.3)); c = t.mix(t.step(pt, .495, .43, 0, .8), c, _k(tones[0], .4))
    if green:
        g = t.m('MULTIPLY', t.step(up, .7, .92, 0, min(1, green * 1.5)), t.step(t.noise(P, .6 * q, 5), .36, .52))
        if water is not None: g = t.m('MULTIPLY', g, t.step(z, water + 1.2 * size, water + 2.4 * size))
        c = t.mix(g, c, t.ramp(fine, (.3, (.03, .045, .014)), (.58, (.09, .11, .035)), (.8, (.2, .18, .07))))
    r = .88
    if water is not None:
        zz = t.m('ADD', z, t.m('MULTIPLY', t.m('SUBTRACT', mid, .5), 1.4 * size)); wet = t.step(zz, water + 2.1 * size, water + .8 * size)
        c = t.mix(t.m('MULTIPLY', wet, .72), c, (.018, .02, .014)); r = t.step(wet, 0, 1, .88, .32)
    h = t.m('ADD', mid, t.m('ADD', t.m('MULTIPLY', fine, .3), t.m('MULTIPLY', strata, .7))); t.out(t.pbr(c, r, t.bump(h, .18 * size))); return m


def _ico(sub):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1)
    r = np.array([v.co[:] for v in b.verts]), [[v.index for v in f.verts] for f in b.faces]; b.free(); return r


def _split(rng, size, ball, planes=9):
    """A boulder broken along joint planes: rounded noise looks like dough, random cones look low-poly."""
    d, f = ball; n = np.concatenate([np.eye(3), -np.eye(3)]) + rng.normal(0, .17, (6, 3)); n = np.concatenate([n, rng.normal(size=(planes, 3))]); n /= np.linalg.norm(n, axis=1)[:, None]
    w = np.concatenate([rng.uniform(.8, 1, 6), rng.uniform(.92, 1.22, planes)]); k = d @ n.T
    return d * np.min(np.where(k > .05, w / np.maximum(k, .05), 9), axis=1)[:, None] * np.array(size), f


def _link(name, v, f, material, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(), [], f); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if material: me.materials.append(material)
    o = bpy.data.objects.new(name, me); o.location = loc; bpy.context.scene.collection.objects.link(o); return o


def _erode(co, nr, size, seed):
    s0 = Vector((seed * 3.1, seed * 1.7, 0)); out = np.empty(len(co))
    for i, p in enumerate(co):
        v = Vector(p) / size + s0; s = v.z * 1.2 + v.x * .25 + 1.1 * noise.noise(v * .4); s -= math.floor(s); ledge = s if s < .82 else (1 - s) / .18 * .82
        out[i] = .13 * noise.fractal(v * .7, 1, 2.1, 5) + .2 * (ledge - .45) + .05 * noise.fractal(v * 3, .8, 2.1, 3) - .18 * max(0, 1 - abs(noise.noise(v * .8)) * 9)
    return co + nr * (out * size)[:, None]


def rock(name, size, material, loc=(0, 0, 0), seed=1):
    """One boulder, size=(x, y, z) half-extents."""
    rng = np.random.default_rng(seed); v, f = _split(rng, size, _ico(5)); r = float(np.mean(size)); return _link(name, _erode(v, v / np.linalg.norm(v, axis=1)[:, None], r * .45, seed), f, material, loc)


def crag(name, rx, ry, top, material, bottom=-2., seed=1, pads=(), voxel=None, slope=.55, count=170):
    """Rocky island, bank or outcrop as one mesh, centred on the origin. pads=[(x, y, radius, z)] are levelled places for buildings.
    slope: share of the radius that stays high. Use ground_z() to stand things on it."""
    rng = np.random.default_rng(seed); ball = _ico(4); V, F, k = [], [], 0; R = max(rx, ry); H = top - bottom
    def put(v, f):
        nonlocal k; V.append(v); F.extend([[i + k for i in q] for q in f]); k += len(v)
    d, f = ball; put(d * np.array((rx * .9, ry * .9, H * .8)) * np.minimum(1, .75 / np.maximum(abs(d[:, 2:]), .01)) + np.array((0, 0, bottom + H * .3)), f)
    for _ in range(count):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(.15, 1.1)); lump = 1 + .08 * math.sin(3 * a + seed) + .06 * math.sin(5 * a + 2)
        e = min(1, max(0, (r / lump - slope) / (1.05 - slope))); h = bottom + H * (1 - e * e * (3 - 2 * e)) + rng.normal(0, .05 * H); s = R * rng.uniform(.08, .19); sz = min(s * rng.uniform(.8, 1.4), H * .6)
        v, f = _split(rng, (s * rng.uniform(.9, 1.4), s * rng.uniform(.8, 1.2), sz), ball); put(v + np.array((r * rx * math.cos(a), r * ry * math.sin(a), h - sz * .85)), f)
    o = _link(name + '_raw', np.concatenate(V), F, None); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel or R / 110
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.name = name; n = len(me.vertices)
    co, nr = np.empty(n * 3), np.empty(n * 3); me.vertices.foreach_get('co', co); me.vertices.foreach_get('normal', nr); co = _erode(co.reshape(-1, 3), nr.reshape(-1, 3), R / 17, seed)
    for x, y, r, z in pads:
        q = np.hypot(co[:, 0] - x, co[:, 1] - y); e = np.clip((q - r) / (.8 * r), 0, 1); e = e * e * (3 - 2 * e); inner = co[:, 2] > z - .25 * H
        co[inner, 2] = (z + (co[:, 2] - z) * e)[inner]
    me.vertices.foreach_set('co', co.ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.clear(); me.materials.append(material); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


_trees = {}
def ground_z(o, x, y, default=None):
    """(z, normal) of the highest point of o at world x, y; stand every post, plinth and prop on this instead of guessing."""
    bpy.context.view_layer.update()
    if o.name not in _trees: _trees[o.name] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
    h = _trees[o.name].ray_cast(Vector((x, y, 1e4)), Vector((0, 0, -1))); return (h[0].z, h[1]) if h[0] else (default, Vector((0, 0, 1)))


def tuft(name='Grass', height=.35, blades=26, colors=((.05, .08, .02), (.22, .2, .07)), seed=1):
    """Grass clump, to be passed to scatter()."""
    r = random.Random(seed); m = bpy.data.materials.new(name); t = Nodes(m); t.out(t.pbr(t.ramp(t.noise(t.pos(), .9), (.35, colors[0]), (.65, colors[1])), .7)); V, F = [], []
    for _ in range(blades):
        a, d, h, w = r.uniform(0, 6.283), r.uniform(0, .3) * height, height * r.uniform(.5, 1.1), height * .03; lean = r.uniform(.1, .6) * h; c, s = math.cos(a), math.sin(a); k = len(V)
        for u in (0, .4, .75): V += [(c * (d + lean * u * u) - s * w * (1 - u), s * (d + lean * u * u) + c * w * (1 - u), h * u), (c * (d + lean * u * u) + s * w * (1 - u), s * (d + lean * u * u) - c * w * (1 - u), h * u)]
        V.append((c * (d + lean), s * (d + lean), h * .95)); F += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4), (k + 4, k + 5, k + 6)]
    o = _link(name, V, F, m); o.hide_render = o.hide_viewport = True; return o


def tree(name='Tree', height=6., spread=.42, leaves=9000, leaf=.2, colors=((.03, .06, .015), (.12, .17, .04)), bark=(.12, .085, .06), conifer=False, seed=1):
    """Trunk, forking limbs and individual leaves as one mesh; leaves=0 gives a bare tree. Place copies with scatter() or by .location."""
    r = random.Random(seed); V, F, M, tips = [], [], [], []
    def limb(a, b, ra, rb, n=7):
        d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); k = len(V)
        for c, q in ((a, ra), (b, rb)): V.extend(c + (u * math.cos(6.2832 * i / n) + w * math.sin(6.2832 * i / n)) * q for i in range(n))
        F.extend((k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)); M.extend([0] * n)
    def grow(p, d, L, q, lv):
        for j in range(3):
            e = p + d * L / 3; limb(p, e, q * (1 - j * .13), q * (1 - (j + 1) * .13)); p = e; d = (d + Vector((r.gauss(0, .13), r.gauss(0, .13), .05))).normalized()
            if lv < 3: tips.append(p)
        if lv: [grow(p, (d * .8 + Vector((r.gauss(0, 1), r.gauss(0, 1), r.uniform(-.1, .5))).normalized() * (spread * 2)).normalized(), L * r.uniform(.6, .8), q * .58, lv - 1) for _ in range(r.choice((2, 3, 3)))]
    if conifer:
        limb(Vector(), Vector((0, 0, height)), height * .028, height * .004)
        for i in range(int(height * 9)):
            z = height * (.12 + .86 * i / (height * 9)); a = i * 2.4; L = (height - z) * spread * r.uniform(.6, 1); q = Vector((0, 0, z)); e = q + Vector((math.cos(a), math.sin(a), -.25)) * L; limb(q, e, .012 * height * (1 - z / height) + .004, .004, 4); tips.extend(q.lerp(e, k / 6) for k in range(1, 7))
    else: grow(Vector(), Vector((0, 0, 1)), height * .36, height * .032, 4)
    lf = leaf * (.7 if conifer else 1)
    for _ in range(leaves):
        p = r.choice(tips) + Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))) * lf * (.7 if conifer else 1.5); u = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .6))).normalized(); w = u.orthogonal().normalized(); k = len(V); s = lf * r.uniform(.6, 1.2)
        V += [p - u * s * .5, p + w * s * .27, p + u * s * .5, p - w * s * .27]; F.append((k, k + 1, k + 2, k + 3)); M.append(1)
    b = bpy.data.materials.new(name + '_bark'); t = Nodes(b); n = t.noise(t.scale(t.obj(), (9, 9, 1.4)), 1.5, 6, .65); t.out(t.pbr(t.ramp(n, (.35, _k(bark, .35)), (.6, bark), (.8, _k(bark, 1.6))), .9, t.bump(n, .04)))
    l = bpy.data.materials.new(name + '_leaf'); t = Nodes(l); t.out(t.pbr(t.ramp(t.noise(t.obj(), 1.6 / leaf * .16, 4), (.32, colors[0]), (.68, colors[1])), .55, **{'Transmission Weight': 0., 'Subsurface Weight': .15}))
    o = _link(name, V, F, b); o.data.materials.append(l); o.data.polygons.foreach_set('material_index', M); return o


def scatter(items, ground, count, area, avoid=(), min_up=.7, min_z=-1e9, scale=(.6, 1.3), seed=1):
    """Shared-mesh copies of items standing on ground inside area=(x0, x1, y0, y1), in natural clumps (never identical size or turn). avoid=[(x, y, radius)]."""
    r = random.Random(seed); out = []; tries = 0
    while len(out) < count and tries < count * 40:
        tries += 1; x, y = r.uniform(*area[:2]), r.uniform(*area[2:])
        if noise.noise(Vector((x * .5, y * .5, seed))) < r.uniform(-.5, .25) or any(math.hypot(x - a, y - b) < c for a, b, c in avoid): continue
        z, n = ground_z(ground, x, y)
        if z is None or n.z < min_up or z < min_z: continue
        s = r.choice(items); o = bpy.data.objects.new(s.name + '_s', s.data); k = r.uniform(*scale); o.location = (x, y, z - .02 * k); o.scale = (k,) * 3; o.rotation_euler = (r.uniform(-.1, .1), r.uniform(-.1, .1), r.uniform(0, 6.283)); bpy.context.scene.collection.objects.link(o); out.append(o)
    return out


def strands(o, length=.5, count=30000, width=.012, lift=.12, droop=1., colors=((.2, .14, .06), (.5, .39, .19)), name=None, overhang=.6, seed=1):
    """Cover object o with separate overlapping stalks that lie downhill: thatch, straw, hay, hanging moss, coarse fur, a fringe at the edge.
    droop=1 follows gravity along the surface, 0 stands off like bristles. Lower ends stick out past the edge by `overhang` of the length, as eaves do."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); M = np.array(o.matrix_world); rng = np.random.default_rng(seed)
    v = np.array([q.co for q in me.vertices]) @ M[:3, :3].T + M[:3, 3]; T = np.array([q.vertices for q in me.loop_triangles]); a, b, c = v[T[:, 0]], v[T[:, 1]], v[T[:, 2]]; N = np.cross(b - a, c - a); A = np.linalg.norm(N, axis=1) + 1e-12; N /= A[:, None]
    keep = N[:, 2] > -.05 if droop else A > 0; w = A * keep; k = rng.choice(len(T), count, p=w / w.sum()); r1, r2 = np.sqrt(rng.random(count)), rng.random(count); P = a[k] * (1 - r1)[:, None] + b[k] * (r1 * (1 - r2))[:, None] + c[k] * (r1 * r2)[:, None]; n = N[k]
    d = np.array([0, 0, -1.]) + n * n[:, 2:3]; s = np.linalg.norm(d, axis=1); d /= np.maximum(s, 1e-6)[:, None]; rnd = rng.normal(size=(count, 3)); rnd -= n * (rnd * n).sum(1)[:, None]; d = d * droop + rnd * (.13 + .5 * (s < .08))[:, None] + n * (1 - droop); d /= np.linalg.norm(d, axis=1)[:, None]
    side = np.cross(n, d); side /= np.maximum(np.linalg.norm(side, axis=1), 1e-6)[:, None]; L = length * rng.uniform(.55, 1.15, count) * (.4 + overhang); off = lift * length * rng.random(count) ** 2; W = width * rng.uniform(.6, 1.3, count); V = []
    tree = BVHTree.FromPolygons(v.tolist(), T.tolist())
    for u in (0, .5, 1):
        q = P + d * (L * u)[:, None] + n * (off * (.4 + u) + W)[:, None]; h = [tree.find_nearest(x) for x in q.tolist()]; q = q + np.array([np.array(e[1]) * max(0, W[i] - float((Vector(q[i]) - e[0]).dot(e[1]))) if e[0] and (Vector(q[i]) - e[0]).length < length * .5 else (0, 0, 0) for i, e in enumerate(h)]); q[:, 2] -= (u * u * .12 * L * droop); f = (W * (1 - .55 * u))[:, None]; V += [q - side * f, q + side * f]
    V = np.stack(V, 1).reshape(-1, 3); i = np.arange(count)[:, None] * 6; F = np.concatenate([i + [0, 1, 3, 2], i + [2, 3, 5, 4]]); g = bpy.data.meshes.new((name or o.name) + '_strands'); g.from_pydata(V.tolist(), [], F.tolist())
    at = g.attributes.new('tone', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.repeat(np.clip(rng.normal(.55, .22, count), 0, 1), 6)); m = bpy.data.materials.new(g.name); t = Nodes(m); tone = t.n('Attribute', attribute_name='tone').outputs['Fac']
    patch = t.noise(t.pos(), 1.1 / (length * 2), 4); t.out(t.pbr(t.mix(t.step(patch, .62, .3, 0, .55), t.ramp(tone, (0, colors[0]), (1, colors[1])), _k(colors[0], .55)), .75)); g.materials.append(m); s = bpy.data.objects.new(g.name, g); bpy.context.scene.collection.objects.link(s); return s


def fall(name, top, width, drop, out=(1, 0), reach=.35, streams=130, sheet=.5, speed=1., fps=24, splash=True, size=1., seed=1):
    """Falling water that reads as water: many thin arcs that split up on the way down, moving beads, and white splash where it lands.
    top = (x, y, z) of the lip, width across it, drop = height, out = (x, y) direction of flow, reach = horizontal throw. Bright against a dark background; put it where the camera sees it."""
    rng = random.Random(seed); ox, oy = Vector((*out, 0)).normalized().to_2d(); X, Y, Z = top; m = bpy.data.materials.new(name); t = Nodes(m); P = t.pos(); v = t.n('Value').outputs[0]; v.driver_add('default_value').driver.expression = f'frame*{speed * 3.2 / fps}'
    q = t.add(t.scale(P, (9 / size, 9 / size, 1.6 / size)), t.vec(0., 0., v)); a = t.noise(q, 1., 4); white = t.step(a, .4, .62); base = t.pbr(t.mix(white, (.62, .7, .7), (.96, .98, .98)), t.step(a, .4, .6, .08, .45), None, 0., IOR=1.33); tr = t.n('BsdfTransparent').outputs[0]; mx = t.n('MixShader'); t.set(mx.inputs[0], t.step(a, .3, .46, .12, .95)); t.t.links.new(tr, mx.inputs[1]); t.t.links.new(base, mx.inputs[2]); t.out(mx.outputs[0]); V, F = [], []
    def at(s, u, j=0.): return (X + ox * reach * j * u - oy * s, Y + oy * reach * j * u + ox * s, Z - drop * u * u)
    for i in range(streams):
        s = rng.uniform(-.5, .5) * width; j = rng.uniform(.72, 1.12); w = width * rng.uniform(.004, .022) * (1 + 2 * sheet); u0, u1 = (0, rng.uniform(.6, 1)) if rng.random() < .75 else (rng.uniform(.1, .4), 1); wob = rng.uniform(0, 6.283); k = len(V); n = 14
        for e in range(n + 1):
            u = u0 + (u1 - u0) * e / n; f = w * (1 - .75 * u) * (min(1, (n - e) / 3) if u1 < 1 else 1) + 1e-4; c = s * (1 + .25 * u * u) + width * .035 * u * math.sin(wob + u * 7); V += [at(c - f, u, j), at(c + f, u, j), at(c, u, j + f / max(reach, .05))]
        for e in range(n):
            for g in range(3): F.append((k + 3 * e + g, k + 3 * e + (g + 1) % 3, k + 3 * e + 3 + (g + 1) % 3, k + 3 * e + 3 + g))
    o = _link(name, V, F, m); bead = bpy.data.materials.new(name + '_beads'); t = Nodes(bead); t.out(t.pbr((.86, .93, .95), .12, None, 0., IOR=1.33)); bv, bf = _ico(1); bv = np.array(bv); V, F, keys = [], [], []
    def beads(tag, n, pos, r):
        """pos(i, phase) -> point; two shape keys would blur the arc, so each group loops with its own period through a driver on location"""
        for grp in range(6):
            V, F = [], []
            for i in range(n // 6):
                c, rr = pos(rng), r * rng.uniform(.5, 1.4); k = len(V); V += (bv * rr * (1, 1, rng.uniform(1, 2.2)) + np.array(c)).tolist(); F += [tuple(k + x for x in f) for f in bf]
            b = _link(f'{name}_{tag}{grp}', V, F, bead); d = drop * .16 if tag == 'bead' else drop * .05; per = max(3, round(fps * .16 / speed)); sg = '-' if tag == 'bead' else ''
            b.driver_add('location', 2).driver.expression = f'{sg}{d}*(((frame+{grp * per / 6:.3f})%{per})/{per}-.5)'
    beads('bead', max(240, streams * 8), lambda r: at(r.uniform(-.56, .56) * width, r.uniform(.15, .97), r.uniform(.6, 1.35)), .0045 * size)
    if splash:
        bx, by, bz = at(0, 1, 1); R = max(width * .6, reach * .5)
        beads('splash', 1500, lambda r: (lambda a, d: (bx + math.cos(a) * d, by + math.sin(a) * d, bz + abs(r.gauss(0, .07)) * drop * max(.1, 1 - d / (1.6 * R))))(r.uniform(0, 6.283), R * abs(r.gauss(0, .55))), .0055 * size)
    return o


def water(name='Water', z=0., near=30., far=3000., shore=(), waves=.12, deep=(.004, .018, .024), shallow=(.03, .1, .09), foam=1., speed=.015, seed=1):
    """Sea, lake or stream surface out to the horizon: real waves near the origin, fine ripples, lighter shallows and lacy foam where it meets
    the `shore` objects. Moves with the frame number. Use waves=.02, foam=.3 for calm water; near = half-size of the detailed part."""
    g = np.concatenate([-np.geomspace(far, near * 1.02, 24), np.linspace(-near, near, 420), np.geomspace(near * 1.02, far, 24)]); X, Y = np.meshgrid(g, g); x, y = X.ravel(), Y.ravel(); h = np.zeros(x.size); rng = np.random.default_rng(seed)
    cell = 2 * near / 420
    for _ in range(46):
        L = math.exp(rng.uniform(math.log(max(cell * 5, near * .03)), math.log(near * .5))); a = rng.normal(.6, .55); s = np.sin(2 * math.pi / L * (math.cos(a) * x + math.sin(a) * y) + rng.uniform(0, 6.283)); h += waves * (L / (near * .5)) ** .8 * .35 * (1 - 1.4 * abs(s) + s * .3)
    h *= np.clip(2 - np.maximum(abs(x), abs(y)) / near, 0, 1); n = len(g); i = np.arange(n * n).reshape(n, n); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    pts = [np.empty((0, 2))]
    for o in shore:
        bpy.context.view_layer.update(); c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', c); M = np.array(o.matrix_world); c = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; pts.append(c[abs(c[:, 2] - z) < near * .012][:, :2])
    pts = np.concatenate(pts); dist = np.full(x.size, near)
    if len(pts):
        from mathutils.kdtree import KDTree
        pts = pts[::max(1, len(pts) // 6000)]; K = KDTree(len(pts)); [K.insert((*p, 0), j) for j, p in enumerate(pts)]; K.balance()
        for j in np.where(np.maximum(abs(x), abs(y)) <= near)[0]: dist[j] = K.find((x[j], y[j], 0))[2]
        h *= .35 + .65 * np.clip(dist / (near * .15), 0, 1)
    o = _link(name, np.stack([x, y, h + z], 1), f.tolist(), None); at = o.data.attributes.new('shore', 'FLOAT', 'POINT'); at.data.foreach_set('value', dist / near)
    m = bpy.data.materials.new(name); t = Nodes(m); P = t.pos(); k = 30 / near; sh = t.n('Attribute', attribute_name='shore').outputs['Fac']
    w = t.n('Value').outputs[0]; w.driver_add('default_value').driver.expression = f'frame*{speed}' ; Q = t.add(P, t.vec(w, t.m('MULTIPLY', w, .6), w))
    warp = t.add(Q, t.scale(t.noise(Q, .7 * k, 4, color=True), 1.5 / k)); lace = t.m('MAXIMUM', t.step(t.edge(warp, 1.3 * k), .17, .02), t.step(t.edge(warp, 3.4 * k), .13, .01, 0, .8))
    s2 = t.m('ADD', t.m('MULTIPLY', sh, 30), t.m('MULTIPLY', t.m('SUBTRACT', t.noise(Q, .45 * k, 5), .5), 6)); fo = t.m('MAXIMUM', t.step(s2, 1.0 * foam, 0.), t.m('MULTIPLY', t.step(s2, 4.2 * foam, .8 * foam), t.m('MULTIPLY', lace, .75)))
    fo = t.m('MULTIPLY', fo, min(1., foam * 1.5) if len(pts) else 0.); body = t.mix(t.step(sh, .2, .01), deep, shallow); b = t.bump(t.noise(t.scale(Q, (k, 1.5 * k, k)), 2.6, 6, .62), .08 / k, .3); b = t.bump(fo, .04 / k, .5, b)
    t.out(t.pbr(t.mix(fo, body, (.74, .78, .78)), t.step(fo, 0, 1, .09, .75), b, 0., IOR=1.333)); o.data.materials.append(m); return o


MOODS = {  # horizon->zenith on the sun side, on the far side, cloud light, cloud shade, sun colour, sun energy, sky strength
    'golden': (((1., .42, .15), (.62, .3, .25), (.2, .19, .3), (.04, .07, .17)), ((.28, .22, .27), (.13, .15, .26), (.055, .085, .18), (.025, .045, .11)), (1., .46, .25), (.2, .15, .2), (1., .56, .3), 3.2, 1.),
    'day': (((.72, .82, .92), (.4, .58, .82), (.18, .36, .68), (.08, .2, .5)), ((.6, .72, .86), (.32, .5, .76), (.15, .32, .62), (.07, .18, .46)), (1., .97, .92), (.55, .6, .68), (1., .93, .82), 4., .8),
    'overcast': (((.62, .65, .68), (.5, .54, .58), (.4, .44, .49), (.32, .36, .41)), ((.55, .58, .62), (.45, .49, .54), (.36, .4, .46), (.3, .34, .39)), (.72, .74, .76), (.36, .39, .44), (1., .96, .9), 1.6, 1.),
    'dusk': (((.85, .32, .16), (.36, .2, .27), (.09, .11, .25), (.02, .035, .1)), ((.13, .13, .22), (.07, .09, .19), (.03, .05, .13), (.013, .022, .07)), (.8, .32, .24), (.09, .08, .14), (.7, .72, 1.), 1.3, 1.1)}


def sky(mood, sun_dir=(-.75, -.5), elevation=18, clouds=.5, seed=0.):
    """World with a two-sided gradient and lit clouds, plus the matching sun lamp. Choose the mood for this subject from MOODS, or write your own entry there: the same violet evening behind every subject is seen as a template. sun_dir (x, y) points from the scene to the sun.
    Put the sun 40-70 degrees to one side of the camera, slightly behind it, so that form shows; straight behind the subject gives a silhouette."""
    A, B, cl, cs, sc, se, st = MOODS[mood]; w = bpy.data.worlds.new('Sky'); bpy.context.scene.world = w; t = Nodes(w); x, y, z = t.xyz(t.n('TexCoord').outputs['Generated']); s = Vector(sun_dir).normalized()
    side = t.step(t.m('ADD', t.m('MULTIPLY', x, s.x), t.m('MULTIPLY', y, s.y)), -.2, 1); zc = t.m('MAXIMUM', z, 0); g = lambda c: t.ramp(zc, (0, c[0]), (.12, c[1]), (.33, c[2]), (.8, c[3])); c = t.mix(side, g(B), g(A))
    k = t.m('DIVIDE', 1, t.m('ADD', zc, .1)); p = t.vec(t.m('MULTIPLY', t.m('MULTIPLY', x, k), .55), t.m('MULTIPLY', t.m('MULTIPLY', y, k), 1.2), .3 + seed); n = t.noise(p, 1.05, 8, .58, .35); a = .62 - .3 * clouds
    cover = t.m('MULTIPLY', t.step(n, a, a + .22), t.step(z, .015, .1, 0, .88)); c = t.mix(cover, c, t.mix(t.step(n, a + .04, a + .26), cl, cs)); b = t.n('Background'); t.set(b.inputs[0], c); b.inputs[1].default_value = st; t.out(b.outputs[0], True)
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = se; l.color = sc; l.angle = math.radians(2 if mood != 'overcast' else 25); o = bpy.data.objects.new('Sun', l); bpy.context.scene.collection.objects.link(o); e = math.radians(elevation)
    o.rotation_euler = (-Vector((s.x * math.cos(e), s.y * math.cos(e), math.sin(e)))).to_track_quat('-Z', 'Y').to_euler(); return o


def look(samples=64, w=1280, h=960, exposure=.65, glow=.6):
    """Final Cycles look: filmic contrast, denoising, cheap bounces, soft glow around lamps and highlights."""
    s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False
    r.use_persistent_data = True; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = exposure
    try: s.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    if glow and hasattr(s, 'compositing_node_group'):
        g = bpy.data.node_groups.new('Glow', 'CompositorNodeTree'); g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); a, b, o = (g.nodes.new(k) for k in ('CompositorNodeRLayers', 'CompositorNodeGlare', 'NodeGroupOutput'))
        for k, v in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', 1.5), ('Strength', glow), ('Size', .6)):
            try: b.inputs[k].default_value = v
            except (KeyError, TypeError): pass
        g.links.new(a.outputs['Image'], b.inputs['Image']); g.links.new(b.outputs[0], o.inputs[0]); s.compositing_node_group = g; r.use_compositing = True
