"""Hands for characters (bpy 5, numpy). Front -Y, up +Z, +X = the character's left (.L). The rig needs forearm.L/R and hand.L/R: head of hand at the wrist, tail towards the fingers.
make_hand(rig, 'L', size=.085, mat=skin)            human hand: mesh, 15 finger bones, weights, a wrist that runs up into the sleeve. size = wrist to middle knuckle
make_hand(rig, 'R', style='cute', fingers=3)        cute hand, 3 or 4 fingers and a thumb. pads=material: raised paw pads.   glove=True: thicker, with a cuff over the sleeve
grip(rig, 'R', [handle, guard, blade])              first the part that is held; puts it into the palm, closes fingers and thumb on it as the REST pose and ties the prop to the hand bone
replace_hand(rig, 'R', style=.., mat=..)            swaps the hand of a finished character
Check: <blender-python> hands.py model.blend        (rigkit.py runs the same check)"""
import bpy, math, re
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

# hand coordinates (f towards the fingertips, t towards the thumb, b towards the back of the hand), unit = wrist to root of the middle finger
STYLES = {
    'human': dict(root=[(.96, .325, .0), (1., .11, .035), (.965, -.105, .02), (.88, -.305, -.03)], ang=(5, 1, -4, -10), length=(.86, .95, .88, .69), rad=(.114, .117, .112, .098),
                  taper=.76, thumb=((.20, .23, -.09), (.70, .62, -.36), .98, .150), palm=(.30, .425, .165, .125), wrist=(.265, .185), web=.05),
    'cute': dict(root=[(.90, .41, 0), (.96, .135, .03), (.93, -.14, .02), (.84, -.40, -.02)], ang=(10, 3, -4, -12), length=(.62, .68, .64, .52), rad=(.138, .142, .138, .124),
                 taper=.90, thumb=((.24, .26, -.08), (.62, .74, -.26), .80, .185), palm=(.36, .50, .25, .19), wrist=(.29, .235), web=.05)}
NAMES = ('index', 'middle', 'ring', 'little')
SEG = (.45, .30, .25)


def _st(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def _smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25


def _cap(p, a, b, ra, rb):
    d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def _ell(p, c, r):
    q = (p - c) / r; k = np.linalg.norm(q, axis=1); return (k - 1) * min(r)


def _nets(fun, lo, hi, h):
    """SDF -> quads (surface nets)."""
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]; n = [len(a) for a in ax]
    P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); v = np.concatenate([fun(q) for q in np.array_split(P, 12)]).reshape(n); s = v < 0
    acc = np.zeros([k - 1 for k in n] + [3]); cnt = np.zeros([k - 1 for k in n])
    for a in range(3):
        o = [i for i in range(3) if i != a]; A = np.moveaxis(v, a, 0); d0, d1 = A[:-1], A[1:]; cr = (d0 < 0) != (d1 < 0); t = np.where(cr, d0 / np.where(cr, d0 - d1, 1), 0)
        for i in (0, 1):
            for j in (0, 1):
                sl = (slice(None), slice(i, n[o[0]] - 1 + i), slice(j, n[o[1]] - 1 + j)); c = cr[sl]; e = np.zeros(c.shape + (3,)); e[..., a] = t[sl]; e[..., o[0]] = i; e[..., o[1]] = j
                acc += np.moveaxis(e * c[..., None], 0, a); cnt += np.moveaxis(c, 0, a)
    on = cnt > 0; idx = np.full(on.shape, -1); idx[on] = np.arange(on.sum()); V = (np.argwhere(on) + acc[on] / cnt[on][:, None]) * h + np.array(lo); F = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; S = np.moveaxis(s, (a, b, c), (0, 1, 2)); I = np.moveaxis(idx, (a, b, c), (0, 1, 2)); x = np.argwhere(S[:-1, 1:-1, 1:-1] != S[1:, 1:-1, 1:-1]); i, j, k = x[:, 0], x[:, 1] + 1, x[:, 2] + 1
        q = np.stack([I[i, j - 1, k - 1], I[i, j, k - 1], I[i, j, k], I[i, j - 1, k]], 1); out = S[i, j, k]; F.append(np.where(out[:, None], q, q[:, ::-1]))
    return V, np.concatenate(F)


def hand_frame(side, direction, palm):
    """Rows: f (fingertips), t (thumb), b (back of the hand), in world space."""
    f = Vector(direction).normalized(); n = Vector(palm); n = (n - f * n.dot(f)).normalized(); t = n.cross(f) if side == 'L' else f.cross(n)
    return np.array([f, t, -n])


def _joints(st, k, curl, spread):
    """Joints and radii of every finger in hand coordinates."""
    J = {}; pick = (0, 1, 2, 3) if k == 4 else (0, 1, 2)
    for m, i in enumerate(pick):
        r, a, L, R = np.array(st['root'][i], float), st['ang'][i], st['length'][i], st['rad'][i]
        if k == 3: r[1] = (.37, 0, -.37)[m]; R *= 1.27; a = (9, 0, -9)[m]
        a = math.radians(a * spread); pts, pit = [r], 0
        for j in range(3):
            pit += math.radians(curl[j] * (1 + .12 * m)); l = L * SEG[j]; pts.append(pts[-1] + l * np.array([math.cos(pit) * math.cos(a), math.cos(pit) * math.sin(a), -math.sin(pit)]))
        J[NAMES[i]] = (np.array(pts), R * np.array([1.04, 1, (1 + st['taper']) / 2, st['taper']]))
    r, d, L, R = st['thumb']; d = np.array(d) / np.linalg.norm(d); e = np.array([1, .1, -.12]); pts = [np.array(r, float)]
    for j, l in enumerate((.42, .32, .26)): pts.append(pts[-1] + L * l * d); d = d + e * .28; d /= np.linalg.norm(d)
    J['thumb'] = (np.array(pts), R * np.array([1.05, .86, .80, .66]))
    return J


def _sdf(st, J, arm, glove, flare):
    w0, w1, h0, h1 = st['palm']; ww, wh = st['wrist']; g = .018 if glove else 0
    def f(p):
        x, y, z = p.T; u = _st(0, .85, x); hw = w0 + (w1 - w0) * u; hh = h0 + (h1 - h0) * u; r = .8 * hh                                        # palm: thick at the wrist, wide and thin towards the fingers
        q = np.stack([np.abs(x - .47) - (.47 - r), np.abs(y) - (hw - r), np.abs(z + .02) - (hh - r)], 1); d = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
        s = np.stack([x, y, z * (1 + (ww / wh - 1) * _st(-arm * .45, -.02, x))], 1); fl = (1 + (flare - 1) * _st(-.12, -arm * .9, x)) * (1 - .42 * _st(-.10, .55, x)); e = np.linalg.norm(s[:, 1:], axis=1) / fl - ww; e = np.maximum(e * wh / ww, np.maximum(x - .55, -arm - x)); d = _smin(d, e, .22)
        d = _smin(d, _ell(p, (.36, .20, -.10), (.34, .18, .15 * h0 / .165)), .12); d = _smin(d, _ell(p, (.36, -.24, -.08), (.36, .14, .13 * h0 / .165)), .12)               # thumb pad and little-finger pad
        d = d + .035 * np.exp(-((x - .55) / .26) ** 2 - ((y + .02) / .15) ** 2) * (z < 0); fs = None                                                # hollow of the palm
        for n, (c, R) in J.items():
            if n == 'thumb': continue
            t = (c[1] - c[0]) / np.linalg.norm(c[1] - c[0]); tip = c[3] - (c[3] - c[2]) / np.linalg.norm(c[3] - c[2]) * R[3]
            e = _cap(p, c[0] - t * .16, c[1], R[0], R[1]); e = _smin(e, _cap(p, c[1], c[2], R[1], R[2]), .02); e = _smin(e, _cap(p, c[2], tip, R[2], R[3]), .02)
            d = _smin(d, np.linalg.norm(p - c[0] + np.array([.03, 0, .01]), axis=1) - R[0] * 1.06, .14); fs = e if fs is None else np.minimum(fs, e)                       # fingers are not blended with each other
        d = _smin(d, fs, st['web']); c, R = J['thumb']; tip = c[3] - (c[3] - c[2]) / np.linalg.norm(c[3] - c[2]) * R[3]
        e = _smin(_cap(p, c[0], c[1], R[0], R[1]), _cap(p, c[1], c[2], R[1], R[2]), .05); e = _smin(e, _cap(p, c[2], tip, R[2], R[3]), .04); return _smin(d, e, .10) - g
    return f


def sleeve_radius(rig, side, wrist, up, reach, q=20):
    """Narrow radius of the arm or sleeve just above the wrist (world), or None."""
    out = []; wrist, up = np.array(wrist), np.array(up)
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.hide_render or o.get('hand') or f'forearm.{side}' not in o.vertex_groups: continue
        gi = o.vertex_groups[f'forearm.{side}'].index
        for v in o.data.vertices:
            if any(g.group == gi and g.weight > .4 for g in v.groups):
                p = np.array(o.matrix_world @ v.co) - wrist; h = p @ up
                if -.2 * reach < h < 1.6 * reach: out.append(np.linalg.norm(p - h * up))
    return float(np.percentile(out, q)) if len(out) > 8 else None


def make_hand(rig, side, wrist=None, direction=None, palm=None, size=.085, style='human', fingers=4, glove=False, nails=None, mat=None, nail_mat=None, rim_mat=None,
              curl=(9, 13, 9), spread=1., arm=.75, flare=None, detail=.024, name=None, pads=None):
    """One hand: mesh, finger bones (children of hand.S) and weights. size = wrist to root of the middle finger (whole hand about 1.95 x, cute 1.6 x).
    Without wrist/direction they are read from the hand bone. palm = where the palm looks (default: towards the body). arm = length of the wrist inside the sleeve, in size units. flare = widening at its end. pads = material of raised paw pads."""
    W = rig.matrix_world; hb = rig.data.bones[f'hand.{side}']; st = STYLES[style]
    if glove: st = dict(st, root=[(x, y * 1.12, z) for x, y, z in st['root']], palm=(st['palm'][0], st['palm'][1] * 1.06) + st['palm'][2:]); spread *= 1.5     # gloves are thick: spread the fingers
    nails = (style == 'human' and not glove) if nails is None else nails
    wrist = Vector(wrist) if wrist is not None else W @ hb.head_local; direction = Vector(direction) if direction is not None else (W @ hb.tail_local - W @ hb.head_local)
    if flare is None:                                                                                                  # glove: cuff over the sleeve; bare hand: wrist inside it
        rs = sleeve_radius(rig, side, wrist, -direction.normalized(), arm * size, 95 if glove else 20); ww = st['wrist'][0] * size; flare = (max(1.45, 1.12 * rs / ww) if rs else 1.45) if glove else (min(1.12, .9 * rs / ww) if rs else 1.12)
    M = hand_frame(side, direction, palm if palm is not None else (-1 if side == 'L' else 1, 0, 0)); J = _joints(st, fingers, curl, spread); world = lambda p: np.array(wrist) + size * (np.asarray(p) @ M)
    top = max(c[:, 0].max() for c, _ in J.values()) + .12; V, F = _nets(_sdf(st, J, arm, glove, flare), (-arm - .08, -.75, -.75), (top, 1.15, .42), detail)
    slot = np.zeros(len(F), int)
    if pads:                                                                                                           # paw: raised pads on the palm and under the finger tips
        fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); fn *= np.sign((V[F].mean(1) * fn).sum()) / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12); vn = np.zeros_like(V)
        for k in range(4): np.add.at(vn, F[:, k], fn)
        vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12; lift = np.zeros(len(V)); C = V[F].mean(1)
        def pad(c, ax, ra, dn, rb):
            nonlocal lift
            s = np.cross(ax, dn); q = lambda X: np.hypot((X - c) @ ax / ra, (X - c) @ s / rb); ok = lambda X, N: (N @ dn > .15) & ((X - c) @ dn > -.14) & (np.linalg.norm(X - c, axis=1) < 2.2 * max(ra, rb))
            on = (q(C) < 1) & ok(C, fn); slot[on] = 3; e = np.intersect1d(F[on], F[~on]); e = e[ok(V[e], vn[e])]           # rim points move onto the ellipse, or the edge is a saw
            if len(e): u, w = (V[e] - c) @ ax, (V[e] - c) @ s; g = 1 / np.maximum(q(V[e]), .5) - 1; V[e] += (g * u)[:, None] * ax + (g * w)[:, None] * s
            lift = np.maximum(lift, np.where(ok(V, vn), .24 * rb * np.sqrt(np.clip(1.02 - q(V) ** 2, 0, 1)), 0))
        pad(np.array([.50, -.02, -.04]), np.array([1., 0, 0]), .22, np.array([0, 0, -1.]), .25)
        for n, (c, R) in J.items():
            t = c[3] - c[2]; t /= np.linalg.norm(t); dn = np.array([.25, -.55, -.80]) if n == 'thumb' else np.array([0, 0, -1.]); dn = dn - t * (dn @ t); dn /= np.linalg.norm(dn); pad(c[3] - t * R[3] * .75, t, R[3] * .66, dn, R[3] * .60)
        V = V + vn * lift[:, None]
    # weights: the nearest finger, the hand and the forearm
    ks = list(J); dd = np.stack([np.min([_cap(V, c[i], c[i + 1], R[i], R[i + 1]) for i in range(3)], 0) for c, R in J.values()], 1); near = dd.argmin(1); wt = {}; tot = np.zeros(len(V))
    for i, n in enumerate(ks):
        c, R = J[n]; m = (near == i) * _st(.13, .03, dd[:, i]); w = []
        for j in range(3):
            t = c[j + 1] - c[j]; t = t / np.linalg.norm(t)
            if j: t0 = c[j] - c[j - 1]; t = t + t0 / np.linalg.norm(t0); t /= np.linalg.norm(t)
            e = R[j] * (.75 if j else 1.5 if n == 'thumb' else 1.); w.append(_st(-e, e, (V - c[j]) @ t))
        w[1] = np.minimum(*w[:2]); w[2] = np.minimum(*w[1:])
        for j in range(3): wt[f'{n}{j + 1}.{side}'] = m * (w[j] - (w[j + 1] if j < 2 else 0))
        tot += m * w[0]
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); deg = np.bincount(E.ravel(), minlength=len(V)); X = np.stack(list(wt.values()), 1)
    for _ in range(8): s = np.zeros_like(X); np.add.at(s, E[:, 0], X[E[:, 1]]); np.add.at(s, E[:, 1], X[E[:, 0]]); X = .5 * X + .5 * s / deg[:, None]            # smooth the weights so that the root of the thumb does not tear
    wt = dict(zip(wt, X.T)); tot = X.sum(1)
    fore = _st(.10, -.22, V[:, 0]) if rig.data.bones.get(f'forearm.{side}') else np.zeros(len(V)); wt[f'hand.{side}'] = (1 - tot) * (1 - fore); wt[f'forearm.{side}'] = (1 - tot) * fore; nv = len(V); parts = [(V, F, slot)]
    def add(P, G, m, bone):
        k = sum(len(p[0]) for p in parts); parts.append((P, G + k, m))
        for b in wt: wt[b] = np.concatenate([wt[b], np.full(len(P), float(b == bone))])
    if nails:
        for n, (c, R) in J.items():
            t = c[3] - c[2]; t /= np.linalg.norm(t); up = np.array([-.25, .55, .80]) if n == 'thumb' else np.array([0, 0, 1.]); up = up - t * (up @ t); up /= np.linalg.norm(up); s = np.cross(up, t); r = R[3]
            a, h = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 11), indexing='ij'); sq = np.maximum(np.abs(a), np.abs(h)); nn = (np.abs(a) ** 3 + np.abs(h) ** 3) ** (1 / 3) + 1e-9; a, h = a * sq / nn, h * sq / nn
            P = c[3] - t * r * 1.25 + (a.ravel()[:, None] * t * r * .82) + r * (np.sin(h * .85).ravel()[:, None] * s + (np.cos(h * .85) * (1.05 - .10 * np.maximum(a, 0) ** 2 - .10 * np.maximum(sq - .85, 0) / .15)).ravel()[:, None] * up)
            G = np.array([(i * 11 + j, i * 11 + j + 1, i * 11 + j + 12, i * 11 + j + 11) for i in range(10) for j in range(10)]); add(P, G, 1, f'{n}3.{side}')
    if glove:                                                                                                          # rim of the glove cuff
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False); b = np.linspace(0, 2 * np.pi, 10, endpoint=False); A, B = np.meshgrid(a, b, indexing='ij'); ww = wh = st['wrist'][0] * flare + .018
        P = np.stack([-arm + .055 * np.sin(B), (ww + .045 * np.cos(B)) * np.cos(A), (wh + .045 * np.cos(B)) * np.sin(A)], -1).reshape(-1, 3)
        G = np.array([(i * 10 + j, (i + 1) % 48 * 10 + j, (i + 1) % 48 * 10 + (j + 1) % 10, i * 10 + (j + 1) % 10) for i in range(48) for j in range(10)]); add(P, G, 2, f'forearm.{side}' if rig.data.bones.get(f'forearm.{side}') else f'hand.{side}')
    Vw = world(np.concatenate([p[0] for p in parts])); Fa = np.concatenate([p[1] for p in parts]); flip = np.linalg.det(M) < 0; Fa = Fa[:, ::-1] if flip else Fa
    me = bpy.data.meshes.new(name or f'hand_mesh.{side}'); me.from_pydata(Vw.tolist(), [], Fa.tolist()); me.polygons.foreach_set('use_smooth', [True] * len(Fa))
    me.polygons.foreach_set('material_index', np.concatenate([np.full(len(p[1]), p[2]) for p in parts]).astype(np.int32))
    def plain(n, c):
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .5; m.diffuse_color = (*c, 1); return m
    mat = mat or (plain('hand_glove', (.20, .10, .07)) if glove else plain('hand_skin', (.72, .42, .30)))
    for m in (mat, nail_mat or (plain('hand_nail', (.88, .62, .54)) if nails else mat), rim_mat or (plain('hand_rim', (.65, .42, .13)) if glove else mat), pads if pads and pads is not True else plain('hand_pad', (.85, .42, .45)) if pads else mat): me.materials.append(m)
    ob = bpy.data.objects.new(me.name, me); (rig.users_collection[0] if rig.users_collection else bpy.context.scene.collection).objects.link(ob); me.update()
    # bones
    names = [f'{n}{j}.{side}' for n in J for j in (1, 2, 3)]; Wi = W.inverted(); _edit(rig); eb = rig.data.edit_bones
    for n in names:
        if n in eb: eb.remove(eb[n])
    for n, (c, _) in J.items():
        q = [Wi @ Vector(p) for p in world(c)]; par = eb[f'hand.{side}']; pn = Vector(-M[2]) if n != 'thumb' else Vector(np.array([-.05, -.60, -.80]) @ M)
        for j in range(3):
            b = eb.new(f'{n}{j + 1}.{side}'); b.head, b.tail, b.parent, b.use_connect = q[j], q[j + 1], par, j > 0; b.align_roll(Wi.to_3x3() @ pn); par = b                       # turning about +X bends towards the palm
    bpy.ops.object.mode_set(mode='OBJECT')
    for n in names: rig.pose.bones[n].rotation_mode = 'QUATERNION'
    for b, w in wt.items():
        ix = np.flatnonzero(w > .004)
        if len(ix):
            g = ob.vertex_groups.new(name=b)
            for i in ix.tolist(): g.add([i], float(w[i]), 'REPLACE')
    _unit(ob); ob.modifiers.new('Armature', 'ARMATURE').object = rig; ob.parent = rig; ob.matrix_parent_inverse = Wi
    ob['hand'] = side; ob['size'] = size; ob['wrist'] = list(wrist); ob['frame'] = M.ravel().tolist(); ob['rad'] = {n: (R * size).tolist() for n, (c, R) in J.items()}; ob['thick'] = st['palm'][3]; ob['fat'] = .018 if glove else 0.; bpy.context.view_layer.update()
    return ob


def _unit(ob):
    for v in ob.data.vertices:
        t = sum(g.weight for g in v.groups)
        for g in v.groups: g.weight /= t


def _edit(rig):
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for o in bpy.context.view_layer.objects: o.select_set(False)
    rig.hide_set(False); rig.hide_viewport = False; bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')


def _world(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh()
    if m is None: return np.zeros((0, 3)), []
    c = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', c); M = np.array(e.matrix_world); f = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], f


def _bvh(obs):
    V, F = [], []
    for o in obs: v, f = _world(o); n = len(V); V += v.tolist(); F += [tuple(i + n for i in q) for q in f]
    return BVHTree.FromPolygons(V, F) if F else None


def grip(rig, side, prop=None, shaft=None, place=True, bake=True, slant=None, carry=True):
    """A hand from make_hand closes round a shaft. shaft = (end, end, radius) in world space of the rest pose, second end on the thumb side (blade, pan); without it the shaft is found in the first prop. place = move the prop (or list) into the palm.
    bake = the closed hand becomes the rest pose, so it stays closed when the pose is cleared, in the rig test and in frames without keys. Returns {finger: gap to the shaft / size}"""
    hand = next(o for o in bpy.data.objects if o.get('hand') == side and o.parent == rig); S, M, w0 = hand['size'], np.array(hand['frame']).reshape(3, 3), np.array(hand['wrist']); rad = {k: np.array(v) for k, v in hand['rad'].items()}
    props = [] if prop is None else list(prop) if isinstance(prop, (list, tuple)) else [prop]; act = rig.animation_data.action if rig.animation_data else None
    if act: rig.animation_data.action = None
    live = [c for b in rig.pose.bones for c in b.constraints if not c.mute]
    for c in live: c.mute = True
    for b in rig.pose.bones: b.matrix_basis = Matrix()
    bpy.context.view_layer.update(); shaft = shaft or find_shaft(props, w0 + S * (np.array([.8, 0, -.3]) @ M), S, M[1]); a, b, r = np.array(shaft[0], float), np.array(shaft[1], float), shaft[2]; ax = (b - a) / np.linalg.norm(b - a)
    if place:                                                                                                          # the shaft runs at a slant just below the finger roots
        cute = hand['thick'] > .15; s = math.radians(slant if slant is not None else 4 if cute else 12); want = np.array([math.sin(s), math.cos(s), 0]) @ M; c = w0 + S * (np.array([.72 if cute else .80, 0, -(hand['thick'] + .035 + hand['fat']) - r / S]) @ M); q = Vector(ax).rotation_difference(Vector(want))
        T = Matrix.Translation(Vector(c)) @ q.to_matrix().to_4x4() @ Matrix.Translation(-Vector((a + b) / 2))
        for o in props: _move(o, T)
        a, b = (np.array(T @ Vector(p)) for p in (a, b)); ax = want; bpy.context.view_layer.update()
    W = rig.matrix_world; B = rig.data.bones
    def fk(n, ang, twist=0):                                                                                                    # ang = [(bend, sideways) x 3]
        R = Matrix.Identity(3); p = W @ B[f'{n}1.{side}'].head_local; P = [p]; Q = []
        for j in range(3):
            bo = B[f'{n}{j + 1}.{side}']; A = (W.to_3x3() @ bo.matrix_local.to_3x3()).normalized(); q = Quaternion((0, 0, 1), ang[j][1]) @ Quaternion((1, 0, 0), ang[j][0]); q = q @ Quaternion((0, 1, 0), math.radians(twist)) if twist and not j else q; Q.append(q); R = R @ A @ q.to_matrix() @ A.inverted(); p = p + R @ (W @ bo.tail_local - W @ bo.head_local); P.append(p)
        return np.array(P), Q
    def dist(p, q, rr, k=7):
        t = np.linspace(.0, 1, k)[:, None]; x = p + (q - p) * t; v = x - a; return np.linalg.norm(v - (v @ ax)[:, None] * ax, axis=1) - r - (rr[0] + (rr[1] - rr[0]) * t[:, 0])
    out, pose, done = {}, {}, []
    for n in [k for k in rad if k != 'thumb']:
        ang = [[0, 0], [0, 0], [0, 0]]
        for j, top in enumerate((95, 110, 80)):
            for d in range(0, top + 1, 2):
                ang[j][0] = math.radians(d); P, _ = fk(n, ang); g = dist(P[j], P[j + 1], rad[n][j:j + 2])[1 if j else 3:].min()
                if g < .012 * S: break
        P, Q = fk(n, ang); pose[n] = Q; done.append((P, rad[n])); out[n] = round(float(min(dist(P[j], P[j + 1], rad[n][j:j + 2]).min() for j in (1, 2))) / S, 3)
    # Thumb: from the wrist side round the outside of the shaft, tip over the index finger. Pattern search over 5 angles.
    RT = rad['thumb']; pn, up = -M[2], M[0]; pn = pn - ax * (pn @ ax); pn /= np.linalg.norm(pn); dn = -up + ax * (up @ ax); dn /= np.linalg.norm(dn)
    side_ = 1 if ax @ M[1] > 0 else -1; s0 = (done[0][0][2] - a) @ ax; ph = math.radians(160); T = a + ax * (s0 - side_ * .25 * S) + (r + RT[3] + (.16 if r < .24 * S else .06) * S) * (-math.cos(ph) * pn + math.sin(ph) * dn)
    ft = [(PP[i] + (PP[i + 1] - PP[i]) * t, (RR[i] + (RR[i + 1] - RR[i]) * t)) for PP, RR in done for i in range(3) for t in (0, .25, .5, .75, 1)]; FP = np.array([q[0] for q in ft]); FR = np.array([q[1] for q in ft])
    def cost(v):
        P, Q = fk('thumb', [(math.radians(v[0]), math.radians(v[1])), (math.radians(v[2]), 0), (math.radians(v[3]), 0)], v[4]); g = np.concatenate([dist(P[j], P[j + 1], RT[j:j + 2]) for j in range(3)]); t = np.linspace(0, 1, 7)[:, None]
        X = np.concatenate([P[j] + (P[j + 1] - P[j]) * t for j in range(3)]); XR = np.concatenate([(RT[j] + (RT[j + 1] - RT[j]) * t[:, 0]) for j in range(3)]); D = np.linalg.norm(X[:, None] - FP[None], axis=2) - XR[:, None] - FR[None]
        L = (X[7:] - w0) @ M.T / S; sink = np.where((np.abs(L[:, 1]) < .36) & (L[:, 0] < .95), np.maximum(0, L[:, 2] + hand['thick'] + XR[7:] / S * .8), 0).max() * S                                 # keep the two outer bones out of the palm
        pad = min(abs(g[-5:]).min(), abs(D[-5:]).min()); c = 1.2 * np.linalg.norm(P[3] - T) + 2 * pad + 8 * max(0, -g.min() - .01 * S) + 6 * max(0, -D[7:].min() - .015 * S) + 4 * sink + .0003 * S * (abs(v[0]) + abs(v[1]) + abs(v[4])); return c, Q, (g.min(), pad)
    lo, hi = np.array([-40, -90, 0, 0, -40]), np.array([90, 90, 65, 80, 40]); best = None
    for seed in ((20, 0, 20, 20, 0), (50, 30, 30, 30, 0), (50, -30, 30, 30, 0), (10, 50, 40, 40, 20), (10, -50, 40, 40, -20), (70, 0, 10, 40, 0), (0, 60, 20, 60, 50), (0, -60, 20, 60, -50)):
        v = np.array(seed, float); c = cost(v); h = 16.
        while h > 1:
            moved = False
            for k in range(5):
                for sg in (h, -h):
                    z = v.copy(); z[k] = min(hi[k], max(lo[k], z[k] + sg)); n = cost(z)
                    if n[0] < c[0]: v, c, moved = z, n, True
            if not moved: h /= 2
        if best is None or c[0] < best[0]: best = (c[0], c[1], c[2][1] / S if c[2][0] > -.01 * S else c[2][0] / S)
    pose['thumb'] = best[1]; out['thumb'] = round(float(best[2]), 3)
    for n, Q in pose.items():
        for j in range(3): pb = rig.pose.bones[f'{n}{j + 1}.{side}']; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Q[j]
    bpy.context.view_layer.update()
    if bake: _bake(rig, side, hand, list(pose), a, ax, r)
    own = {b.name for b in B[f'hand.{side}'].children_recursive if not FINGER.search(b.name)} & {g.name for o in props if o.type == 'MESH' for g in o.vertex_groups}       # bones of the prop alone: old keys on them would pull it out of the hand
    if carry:                                                                                                          # a prop that nothing carries would stay behind when the arm moves
        tied = lambda o: o is not None and (o.parent_type == 'BONE' or any(m.type == 'ARMATURE' for m in o.modifiers) or tied(o.parent))
        for o in props:
            if not tied(o): mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = f'hand.{side}'; bpy.context.view_layer.update(); o.matrix_world = mw
    for c in live: c.mute = False
    if act:
        rig.animation_data.action = act
        if bake: _drop_keys(act, [f'{n}{j}.{side}' for n in pose for j in (1, 2, 3)])
        if place: _drop_keys(act, own)
    bpy.context.view_layer.update(); return out


def _move(o, T):
    """World transform. A prop on a bone gets a new matrix, one bound by an armature modifier gets its points moved."""
    if any(m.type == 'ARMATURE' for m in o.modifiers): o.data.transform(o.matrix_world.inverted() @ T @ o.matrix_world, shape_keys=True)
    else: o.matrix_world = T @ o.matrix_world


def _bake(rig, side, hand, fingers, a, ax, r):
    """Fixes the present finger pose in mesh and rest pose, and fills the dents inside the joints a little."""
    co, _ = _world(hand); mats = {f'{n}{j}.{side}': rig.pose.bones[f'{n}{j}.{side}'].matrix.copy() for n in fingers for j in (1, 2, 3)}; me = hand.data
    E = np.array([e.vertices[:] for e in me.edges]); idx = {g.index for g in hand.vertex_groups if g.name in mats}; mix = np.array([min(1, 4 * sum(sorted((g.weight for g in v.groups), reverse=True)[1:])) if any(g.group in idx for g in v.groups) else 0 for v in me.vertices]); deg = np.bincount(E.ravel(), minlength=len(co))[:, None]
    for k in range(6):
        for lam in (.5, -.45): s = np.zeros_like(co); np.add.at(s, E[:, 0], co[E[:, 1]]); np.add.at(s, E[:, 1], co[E[:, 0]]); co = co + lam * mix[:, None] * (s / np.maximum(deg, 1) - co)
    d = co - a; h = d @ ax; d = d - h[:, None] * ax; R = np.linalg.norm(d, axis=1); m = (R < r) & (h > -.2 * hand['size']) & (h < 2.2 * hand['size']); co[m] += d[m] * ((r - R[m]) / np.maximum(R[m], 1e-6))[:, None]      # skin inside the shaft goes to its surface
    Mi = np.array(hand.matrix_world.inverted()); me.vertices.foreach_set('co', (co @ Mi[:3, :3].T + Mi[:3, 3]).ravel()); me.update(); _edit(rig)
    for n, m in mats.items(): eb = rig.data.edit_bones[n]; eb.use_connect = False
    for n in sorted(mats): eb = rig.data.edit_bones[n]; L = eb.length; eb.matrix = mats[n]; eb.length = L
    bpy.ops.object.mode_set(mode='OBJECT')
    for n in mats: rig.pose.bones[n].matrix_basis = Matrix()


def _drop_keys(act, bones):
    bags = [cb for l in act.layers for s in l.strips for cb in s.channelbags] if hasattr(act, 'layers') else [act]
    for cb in bags:
        for fc in list(cb.fcurves):
            m = re.match(r'pose\.bones\["(.+?)"\]', fc.data_path)
            if m and m.group(1) in bones: cb.fcurves.remove(fc)


OVER = .45
FINGER = re.compile(r'thumb|index|middle|ring|little|pinky|finger|digit', re.I)


def _side(n):
    m = re.search(r'[._]([LR])$', n); return m and m.group(1)


def finger_chains(rig, side):
    """{root bone: [bones of the finger]} on one side."""
    out = {}
    for b in rig.data.bones:
        if _side(b.name) == side and FINGER.search(b.name) and any(re.match(r'hand[._]?[LR]$', p.name, re.I) for p in b.parent_recursive):
            q = b
            while q.parent and FINGER.search(q.parent.name): q = q.parent
            out.setdefault(q.name, []).append(b)
    return {k: [b.name for b in sorted(v, key=lambda b: len(b.parent_recursive))] for k, v in out.items()}


def props_of(rig, side):
    """Things that the hand of this side carries."""
    hb = rig.data.bones.get(f'hand.{side}'); own = {hb.name} | {b.name for b in hb.children_recursive if not FINGER.search(b.name)} if hb else set(); driven = {p.name for p in rig.pose.bones if any(getattr(c, 'subtarget', '') in own for c in p.constraints)} - {b.name for b in rig.data.bones if FINGER.search(b.name) or re.match('hand|forearm|upper_arm', b.name)}; own |= driven; tool = own - ({hb.name} if hb else set()); got = []
    for o in bpy.context.scene.objects:
        if o.type not in ('MESH', 'CURVE') or o.hide_render or o.get('hand') or re.search(r'palm|hand(?!le)|glove|gauntlet|nail|finger|thumb|cuff|knuckle', o.name.split('|')[0].split('•')[0], re.I) and not re.search('sword|blade', o.name, re.I): continue
        q = o
        while q and not (q.parent_type == 'BONE' and q.parent_bone in own): q = q.parent
        gs = {g.name for g in o.vertex_groups} if o.type == 'MESH' else set()
        q = q or any(getattr(c, 'subtarget', '') in own for c in o.constraints)
        if q or gs and gs <= own and (gs & tool or re.search(r'sword|blade|grip|hilt|guard|pommel|fan|pan|handle|spatula|gem', o.name, re.I)): got.append(o)
    return got


def find_shaft(props, point, size, axis=None):
    """The held shaft: (end, end, radius). The second end lies on the side where the weight of the prop is (blade)."""
    rng = np.random.default_rng(0); X = []
    for o in props:
        V, F = _world(o); T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)])
        if len(T): A = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); k = rng.choice(len(T), 6000, p=A / A.sum()); u = rng.random((6000, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); X.append(V[T[k, 0]] + u[:, :1] * (V[T[k, 1]] - V[T[k, 0]]) + u[:, 1:] * (V[T[k, 2]] - V[T[k, 0]]))
    X = np.concatenate(X); point = np.array(point); c0 = X.mean(0); Y0 = X[:6000]; g = np.linalg.norm(Y0 - point, axis=1); far = g.min() > 1.2 * size                                      # the first prop is the part that is held; built elsewhere: take its middle
    if far: e = np.linalg.svd(Y0 - Y0.mean(0), full_matrices=False)[2][0]; h = (Y0 - Y0.mean(0)) @ e; g = np.abs(h - (h.min() + h.max()) / 2)
    near = Y0[g < np.sort(g)[60] + .7 * size]; best = None
    for d in [np.linalg.svd(Y - Y.mean(0), full_matrices=False)[2][0] for Y in (Y0, near)] + ([np.array(axis)] if axis is not None else []):
        c = np.median(near, 0); q = near - c; q = q - (q @ d)[:, None] * d; c = c + np.median(q, 0); q = near - c; R = np.linalg.norm(q - (q @ d)[:, None] * d, axis=1); r = np.median(R)
        if best is None or r < best[0] * .9: best = (r, c, d)
    r, c, d = best
    def circle(q):                                                                                                     # centre and radius of the handle's cross-section
        u = Vector(d).orthogonal().normalized(); e = np.array([u, Vector(d).cross(u)]).T; k = (q - c) @ e; z = np.linalg.lstsq(np.c_[2 * k, np.ones(len(k))], (k ** 2).sum(1), rcond=None)[0]; return c + e @ z[:2], math.sqrt(max(z[2] + z[0] ** 2 + z[1] ** 2, 0))
    for _ in range(4):                                                                                                 # straighten the axis: line through the centres of the two halves
        q = near - c; h = q @ d; R = np.linalg.norm(q - h[:, None] * d, axis=1); k = (R > .6 * r) & (R < 1.4 * r); lo, hi = k & (h < np.median(h[k])), k & (h >= np.median(h[k]))
        if min(lo.sum(), hi.sum()) < 30: break
        (p1, r1), (p2, r2) = circle(near[lo]), circle(near[hi]); p1, p2 = p1 + d * h[lo].mean(), p2 + d * h[hi].mean(); n = (p2 - p1) / np.linalg.norm(p2 - p1)
        if not .5 * r < (r1 + r2) / 2 < 1.6 * r or n @ d < .9: break
        c, d, r = (p1 + p2) / 2, n, (r1 + r2) / 2
    if r > .33 * size: print(f'GRIP: the held part is {2 * r / size:.2f} palm lengths thick, a hand closes round 0.2 to 0.5. Put the handle first in the list, make it thinner, or pass shaft=(end, end, radius).')
    d = d if (c0 - c) @ d > 0 else -d; return c - d * size, c + d * size, float(r)


def replace_hand(rig, side, size=None, palm=None, mat=None, extra=(), **kw):
    """Swaps the hand of a finished character for one from make_hand. Give mat: the guess can pick a trim colour."""
    act = rig.animation_data.action if rig.animation_data else None
    if act: rig.animation_data.action = None
    for b in rig.pose.bones: b.matrix_basis = Matrix()
    bpy.context.view_layer.update(); W = rig.matrix_world; B = rig.data.bones; hb = B[f'hand.{side}']; ch = finger_chains(rig, side); w = W @ hb.head_local; f = (W @ hb.tail_local - w).normalized(); th = [k for k in ch if 'thumb' in k.lower()]; four = [k for k in ch if k not in th]
    if four: c = sum((W @ B[k].head_local for k in four), Vector()) / len(four); f = (c - w).normalized(); size = size or (c - w).length
    mine = next((o for o in bpy.data.objects if o.get('hand') == side and o.parent == rig), None); i, l = (next((k for k in four if re.search(q, k, re.I)), None) for q in ('index', 'little|pinky|ring'))
    if mine: m = np.array(mine['frame']).reshape(3, 3); f, size, palm = Vector(m[0]), size or mine['size'], palm or Vector(-m[2])
    if i and l and palm is None:                                                                                       # thumb side = from the little to the index finger; a closed thumb points elsewhere
        t = W @ B[i].head_local - W @ B[l].head_local; t = (t - f * t.dot(f)).normalized(); t = -t if th and (W @ B[th[0]].head_local - w).dot(t) < -.1 * (c - w).length else t; palm = f.cross(t) if side == 'L' else t.cross(f)
    if th and palm is None: t = W @ B[ch[th[0]][-1]].tail_local - w; t = (t - f * t.dot(f)).normalized(); palm = f.cross(t) if side == 'L' else t.cross(f)
    if not four:                                                                                                       # a hand without fingers: size from the length of the old hand, palm direction from the shaft it holds, so that the prop does not turn
        P = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' and hb.name in o.vertex_groups and re.match(r'(hand|palm|glove|mitt|paw|thumb)', o.name, re.I) for v in o.data.vertices]
        if P: size = size or max((p - w).dot(f) for p in P) / 1.6
        pr = props_of(rig, side)
        if pr and palm is None:
            z = size or .085; a, b, _ = find_shaft(pr, np.array(w + f * z), z); t = Vector(b - a).normalized(); t = t - f * t.dot(f)
            if t.length > .3: t.normalize(); palm = f.cross(t) if side == 'L' else t.cross(f)
    old = [n for v in ch.values() for n in v]; dead = set(old) | {hb.name}; found = None
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o.get('hand') and not (o['hand'] == side and o.parent == rig): continue
        if o.get('hand'): found = (1e9, o.data.materials[0]); bpy.data.objects.remove(o); continue                          # a hand made by make_hand
        g = {x.index: x.name for x in o.vertex_groups}
        if not (set(g.values()) & set(old) or o.name in extra or set(g.values()) & {hb.name} and re.match(r'(hand|palm|glove|gauntlet|nail|thumb)', o.name, re.I)): continue
        kill = [v.index for v in o.data.vertices if v.groups and g[max(v.groups, key=lambda x: x.weight).group] in dead]
        if not kill: continue
        if found is None or len(kill) > found[0]: found = (len(kill), next((m for m in o.data.materials if m), None))
        if len(kill) > .97 * len(o.data.vertices): bpy.data.objects.remove(o); continue
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context='VERTS'); bm.to_mesh(o.data); bm.free()
    _edit(rig)
    for n in old:
        eb = rig.data.edit_bones[n]
        for c in eb.children:
            if c.name not in old: c.use_connect = False; c.parent = rig.data.edit_bones[hb.name]
    for n in old: rig.data.edit_bones.remove(rig.data.edit_bones[n])
    bpy.ops.object.mode_set(mode='OBJECT'); h = make_hand(rig, side, w, f, palm, size or .085, mat=mat or (found and found[1]), **kw)
    if act: _drop_keys(act, old); rig.animation_data.action = act
    return h


PROP = re.compile(r'sword|blade|hilt|pommel|fan(?!g)|pan(?!t|el|cake)|skillet|staff|wand|handle|spatula|umbrella', re.I)


def not_carried(rig):
    """Props that lie in a hand on the first frame but stay behind when the arm moves (parented to an empty, own keys). Changes the pose: do not save."""
    sc = bpy.context.scene; W = rig.matrix_world; sc.frame_set(sc.frame_start); ps = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and PROP.search(o.name)]; got = []; T = {o.name: _bvh([o]) for o in ps}; P = rig.pose.bones; near, was = [], {}
    for s in 'LR':
        if f'hand.{s}' not in P or f'upper_arm.{s}' not in P: continue
        h = W @ P[f'hand.{s}'].head.lerp(P[f'hand.{s}'].tail, .8); L = (W @ P[f'hand.{s}'].tail - W @ P[f'hand.{s}'].head).length
        for o in ps:
            d = T[o.name].find_nearest(h)[3] if T[o.name] else None
            if d is None: continue
            was[o.name, s] = d
            if d < L: near.append((o, s, d, L))
    if not near: return got
    ad = rig.animation_data
    if ad: ad.action = None
    if ad:
        for t in ad.nla_tracks: t.mute = True
    for b in P:
        b.matrix_basis = Matrix()
        for c in b.constraints: c.mute = True
    for s in 'LR':
        if f'upper_arm.{s}' in P: P[f'upper_arm.{s}'].matrix_basis = Matrix.Rotation(1.2, 4, 'X')
    bpy.context.view_layer.update()
    tip = {s: W @ P[f'hand.{s}'].head.lerp(P[f'hand.{s}'].tail, .8) for s in 'LR' if f'hand.{s}' in P}; now = {o.name: _bvh([o]) for o, *_ in near}
    held = {o.name for o, *_ in near if any(abs(now[o.name].find_nearest(tip[s])[3] - was[o.name, s]) < .5 * near[0][3] for s in tip)}                         # one of the hands does carry it: fine
    for o, s, d, L in near:
        if o.name in held: continue
        h = W @ P[f'hand.{s}'].head.lerp(P[f'hand.{s}'].tail, .8); d2 = now[o.name].find_nearest(h)[3]
        if d2 > d + 1.5 * L: got.append(('PROP LEFT BEHIND', s, f'{o.name}: does not follow the hand ({d / L:.1f} -> {d2 / L:.1f} hand-bone lengths)'))
    return got


def hand_check(rig, frames=()):
    """[(fault, side, detail)]: broken, fused or missing fingers, open grip, prop apart from the hand. Looks at the rest pose and at frames. Changes the scene in memory: do not save."""
    out = []; W = rig.matrix_world; B = rig.data.bones; sc = bpy.context.scene
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type in ('SUBSURF', 'PARTICLE_SYSTEM', 'NODES', 'DISPLACE'): m.show_viewport = False
    for s in 'LR':
        hb = B.get(f'hand.{s}')
        if not hb: continue
        rig.data.pose_position = 'REST'; bpy.context.view_layer.update(); ch = finger_chains(rig, s); th = [k for k in ch if 'thumb' in k.lower()]; four = [k for k in ch if k not in th]; pr = props_of(rig, s)
        if len(four) < 2: out.append(('NO FINGERS', s, f'{len(ch)} finger chains' + (', holds a prop' if pr else ''))); continue
        J = {k: [W @ B[v[0]].head_local] + [W @ B[n].tail_local for n in v] for k, v in ch.items()}; w = W @ hb.head_local; S = sum((J[k][0] - w).length for k in four) / len(four); names = {n for v in ch.values() for n in v}
        obs = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and o not in pr and {g.name for g in o.vertex_groups} & (names | {hb.name})]; T = _bvh(obs)
        if T is None: continue
        def solid(p, d):                                                                                                # of 6 pairs of rays across the bone, those blocked on both sides
            u = d.orthogonal().normalized(); v = d.normalized().cross(u); D = [u * math.cos(a) + v * math.sin(a) for a in (math.pi * i / 6 for i in range(6))]; return sum(all(T.ray_cast(p, e, .8 * S)[0] is not None for e in (x, -x)) for x in D)
        if th and len(four) > 2:                                                                                        # left hand on the right arm? fingers x (little -> index) must point out of the palm, the side the fingers curl to
            i, l = (next((k for k in four if re.search(w, k, re.I)), None) for w in ('index', 'little|pinky|ring')); fw = (sum((J[k][0] for k in four), Vector()) / len(four) - w).normalized()
            if i and l:
                near_i = (J[th[0]][0] - w).dot(J[i][0] - J[l][0]) > -.1 * S * (J[i][0] - J[l][0]).length; best = 0
                for lab in ('REST',) + tuple(frames):
                    if lab != 'REST': rig.data.pose_position = 'POSE'; sc.frame_set(lab)
                    PB = rig.pose.bones; bpy.context.view_layer.update(); at_ = lambda n, e: W @ getattr(PB[n], e); w2 = at_(hb.name, 'head'); f2 = (sum((at_(k, 'head') for k in four), Vector()) / len(four) - w2).normalized(); rw = (at_(i, 'head') - at_(l, 'head')) * (1 if near_i else -1)
                    c = sum(((at_(ch[k][-1], 'tail') - at_(k, 'head')).normalized() for k in four), Vector()) / len(four); v = c.dot(f2.cross(rw).normalized()) * (1 if s == 'L' else -1); best = v if abs(v) > abs(best) else best
                rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
                if best < -.3: out.append(('WRONG-SIDE HAND', s, f'thumb on the wrong side: this is a {"right" if s == "L" else "left"} hand'))
        long = max(sum((b - a).length for a, b in zip(J[k], J[k][1:])) for k in four) / S
        if long > 1.5: out.append(('FINGERS TOO LONG', s, f'{long:.2f} x palm length (0.6 to 1.0 is normal)'))
        for k, P in J.items():                                                                                          # is the bone inside the skin from root to tip
            pts = [(P[i].lerp(P[i + 1], t), P[i + 1] - P[i]) for i in range(len(P) - 1) for t in (.02, .2, .4, .6, .8)] + [(P[0].lerp(w, t), P[1] - P[0]) for t in (.1, .2, .3)]; bad = sum(solid(*p) < 1 for p in pts)
            if bad >= 3 and len(P) > 2: out.append(('BROKEN FINGER', s, f'{k}: {bad} of {len(pts)} points along the bone have no skin'))
        ax = (sum((J[k][0] for k in four), Vector()) / len(four) - w).normalized(); far = sorted(four, key=lambda k: (J[k][0] - J[four[0]][0]).length); row = sorted(four, key=lambda k: (J[k][0] - J[far[-1]][0]).length); fused = []
        for a, b in zip(row, row[1:]):
            n = 0
            for t in (.45, .6, .75, .9):
                def at(P): L = t * (len(P) - 1); i = min(int(L), len(P) - 2); return P[i].lerp(P[i + 1], L - i)
                p, q = at(J[a]), at(J[b]); d = (q - p).length; hits = 0; x = p.copy(); u = (q - p).normalized()
                h = T.ray_cast(p, u, d)
                if h[0] is None: n += 1; continue                                                                       # no surface at all between the two bones: one lump
                if h[1].dot(u) < 0:                                                                                     # enters the neighbour before leaving: fused if the overlap exceeds OVER times the distance between the bones
                    z, a0 = h[0] + u * 1e-5, h[3]
                    while (h := T.ray_cast(z, u, d))[0] is not None and h[1].dot(u) < 0: z = h[0] + u * 1e-5
                    n += h[0] is None or ((h[0] - p).length - a0) / d > OVER
            if n >= 2: fused.append(f'{a}+{b}')
        if fused: out.append(('FUSED FINGERS', s, ', '.join(fused)))
        if pr:
            def state():
                X = _bvh(pr); bend = np.mean([sum(math.degrees((rig.pose.bones[n].tail - rig.pose.bones[n].head).angle(rig.pose.bones[m].tail - rig.pose.bones[m].head)) for n, m in zip([hb.name] + ch[k][:-1], ch[k])) for k in four]); V = []
                for o in obs:
                    P, _ = _world(o)
                    if len(P) != len(o.data.vertices): continue
                    g = {x.index: x.name for x in o.vertex_groups}
                    for v in o.data.vertices:
                        if v.groups: V.append((g.get(max(v.groups, key=lambda x: x.weight).group), P[v.index]))
                gap = {}
                for k, v in ch.items():
                    pts = [p for n, p in V if n in v]
                    if pts and X: gap[k] = min(X.find_nearest(Vector(p))[3] or 9 for p in pts[::max(1, len(pts) // 250)]) / S
                return bend, gap
            for lab in ('rest pose',) + tuple(frames):
                if lab != 'rest pose': rig.data.pose_position = 'POSE'; sc.frame_set(lab); lab = f'frame {lab}'
                bend, gap = state(); off = [f'{k} {g:.2f}' for k, g in gap.items() if g > .08]
                if bend < min(70, 35 * min(len(ch[k]) for k in four)): out.append(('OPEN GRIP', s, f'{lab}: mean curl {bend:.0f} deg (a grip needs 100+)'))
                if len(off) >= 2 and not (lab == 'rest pose' and any(o.vertex_groups and not any(g.name in names | {hb.name} | {b.name for b in hb.children_recursive} for g in o.vertex_groups) for o in pr if o.type == 'MESH')): out.append(('PROP APART', s, f'{lab}: gap / palm length ' + ', '.join(off)))
    rig.data.pose_position = 'POSE'; return out + not_carried(rig)


if __name__ == '__main__':                                                                                              # <blender-python> hands.py model.blend  -> hand check
    import sys
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1], load_ui=False); sc = bpy.context.scene; R = max((o for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda o: len(o.data.bones)); got = hand_check(R, (sc.frame_start, (sc.frame_start + sc.frame_end) // 2))
    print('\n'.join('HAND ' + ' | '.join(g) for g in got) or 'HAND no fault')
