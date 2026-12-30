"""Rig helpers and rig test for characters (bpy 5). World axes: front -Y, up +Z, +X is the character's left (.L).
In build.py:  sys.path.insert(0, '<this folder>'); from rigkit import bind, hand_weights, cloth_over_legs, front_open, aim_bone
Head check:   <blender-python> rigkit.py model.blend face.png      the head from four sides in one picture
Rig test:     <blender-python> rigkit.py model.blend OUTDIR        prints every fault with its remedy and writes OUTDIR/rigtest.png
For multiple rigs, the OUTDIR check reports movement and pose response per armature in result.json instead of the standalone test sheet.
Neither changes the .blend."""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

POSES = {   # bone: world direction, parents first
    'reach': {'upper_arm.L': (.12, -.9, .4), 'forearm.L': (.05, -.95, .3), 'upper_arm.R': (-.15, -.1, .98), 'forearm.R': (.2, -.1, .97)},
    'wave': {'upper_arm.L': (.85, -.15, .5), 'forearm.L': (.15, -.35, .92), 'upper_arm.R': (-.45, .2, -.87), 'forearm.R': (.35, -.75, .1)},
    'chair': {'thigh.L': (.10, -1, -.05), 'shin.L': (.02, -.05, -1), 'thigh.R': (-.10, -1, -.05), 'shin.R': (-.02, -.05, -1)},
    'sit': {'thigh.L': (.15, -.97, -.15), 'shin.L': (.02, .05, -1), 'thigh.R': (-.12, .35, -.93), 'shin.R': (-.02, .85, -.5)}}


def bind(ob, rig, spec, power=4):
    """Skin one mesh. spec = list of the only bones allowed to move it (one name = rigid),
    or a function(world_co) -> {bone: weight}. Two nearest allowed bones, 1/distance^power."""
    W, B, M = rig.matrix_world, rig.data.bones, ob.matrix_world.copy()
    ob.vertex_groups.clear(); groups = {}
    def dist(p, n):
        a, b = W @ B[n].head_local, W @ B[n].tail_local; d = b - a
        return (a + d * max(0, min(1, (p - a).dot(d) / d.length_squared)) - p).length
    for v in ob.data.vertices:
        p = M @ v.co
        if callable(spec): w = spec(p)
        else: w = {n: 1 / max(d, 1e-5) ** power for d, n in sorted((dist(p, n), n) for n in spec)[:2]}
        total = sum(w.values())
        for n, x in w.items():
            if x / total > .001:
                if n not in groups: groups[n] = ob.vertex_groups.new(name=B[n].name)
                groups[n].add([v.index], x / total, 'REPLACE')
    if not any(m.type == 'ARMATURE' for m in ob.modifiers): ob.modifiers.new('Armature', 'ARMATURE').object = rig
    ob.parent = rig; ob.matrix_parent_inverse = W.inverted(); ob.matrix_world = M


def hand_weights(rig, hand, fingers, power=4):
    """Weight function for a palm and fingers fused into one mesh: each point follows the hand and ONE finger, the nearest.
    bind(ob, rig, hand_weights(rig, 'hand.L', [['index1.L', 'index2.L', 'index3.L'], ['thumb1.L', ...], ...]))"""
    W, B = rig.matrix_world, rig.data.bones
    def dist(p, n):
        a, b = W @ B[n].head_local, W @ B[n].tail_local; d = b - a
        return (a + d * max(0, min(1, (p - a).dot(d) / d.length_squared)) - p).length
    def f(p):
        chain = min(fingers, key=lambda c: min(dist(p, n) for n in c))
        return {n: 1 / max(d, 1e-5) ** power for d, n in sorted((dist(p, n), n) for n in [hand] + chain)[:2]}
    return f


MAIN = {'hips', 'spine', 'chest', 'neck', 'head'} | {f'{b}.{s}' for s in 'LR' for b in ('upper_arm', 'forearm', 'hand', 'thigh', 'shin', 'foot')}


def set_pose(rig, pose):
    """Rest pose, then point the named bones in world directions. Removes the action and mutes NLA and constraints (IK) of the
    main bones; twist and skirt helper constraints stay live. Save the .blend before, reopen it after."""
    up, W, ad = bpy.context.view_layer.update, rig.matrix_world, rig.animation_data
    if ad:
        ad.action = None
        for t in ad.nla_tracks: t.mute = True
    for b in rig.pose.bones:
        b.matrix_basis = Matrix()
        for c in b.constraints: c.mute = c.mute or b.name in MAIN
    up()
    for n, d in pose.items():
        p = rig.pose.bones[n]; h = W @ p.head
        q = ((W @ p.tail) - h).normalized().rotation_difference(Vector(d).normalized())
        p.matrix = W.inverted() @ Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ W @ p.matrix; up()


def aim_bone(rig, name, d, *, tip=None):
    """Aim the bone (or an attached world point) along d. Parents before children."""
    W, p = rig.matrix_world, rig.pose.bones[name]; h = W @ p.head
    end = W @ p.tail if tip is None else Vector(tip)
    q = (end - h).normalized().rotation_difference(Vector(d).normalized())
    p.matrix = W.inverted() @ Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ W @ p.matrix; bpy.context.view_layer.update()


def skinned(rig):
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render and any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers)]


def world_mesh(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); M = np.array(e.matrix_world)
    c = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', c); i = np.empty(len(m.edges) * 2, int); m.edges.foreach_get('vertices', i)
    f = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear()
    return np.nan_to_num(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], posinf=0, neginf=0), i.reshape(-1, 2), f


def pose_report(rig, height, poses=POSES, limit=2.5, floor=.012):
    """{pose: {object: (overstretched edges, posed bones pulling them)}}. An arm bone listed for trousers, vest or cloak is
    the mistake to fix. Leaves the last pose on the rig, ready to render."""
    obs, out = skinned(rig), {}
    set_pose(rig, {}); rest = {o.name: world_mesh(o) for o in obs}
    for name, pose in poses.items():
        set_pose(rig, pose); out[name] = {}
        moved = {b.name for b in rig.pose.bones if max(abs(x - y) for r, q in zip(b.matrix, b.bone.matrix_local) for x, y in zip(r, q)) > 1e-3 * height}
        for o in obs:
            (a, e, _), (b, e2, _) = rest[o.name], world_mesh(o)
            if len(a) != len(b) or not len(e): continue
            l0, l1 = (np.linalg.norm(c[e[:, 0]] - c[e[:, 1]], axis=1) for c in (a, b))
            bad = e[(l1 > limit * l0) & (l1 > floor * height)]
            if len(bad):
                use = {}
                for i in set(bad.ravel().tolist()):
                    if i < len(o.data.vertices):
                        for g in o.data.vertices[i].groups: use[g.group] = use.get(g.group, 0) + g.weight
                out[name][o.name] = (len(bad), [n for n in (o.vertex_groups[g].name for g in sorted(use, key=use.get, reverse=True)) if n in moved][:5])
        out[name] = dict(sorted(out[name].items(), key=lambda t: -t[1][0]))
    return out


def bare_limbs(rig, height, pose, reach=.1):
    """Broken joints and missing legs, which stretch counts cannot see. Walks each limb bone in the pose and shoots 12 rays
    sideways; returns {bone: % of its length with no surface around it}. 5 is noise, 10 or more is a gap. Curves and bone-parented parts count too."""
    set_pose(rig, pose); V, F, W, own = [], [], rig.matrix_world, set(skinned(rig))
    for o in bpy.context.scene.objects:
        q = o
        while q and q != rig: q = q.parent
        if (q or o in own) and o.type in ('MESH', 'CURVE') and not o.hide_render:
            c, _, f = world_mesh(o); n = len(V); V += c.tolist(); F += [tuple(i + n for i in p) for p in f]
    T, out = BVHTree.FromPolygons(V, F), {}
    for s in 'LR':
        for b in ('upper_arm', 'forearm', 'thigh', 'shin'):
            p = rig.pose.bones[f'{b}.{s}']; a, d = W @ p.head, W @ p.tail - W @ p.head; u = d.orthogonal().normalized(); w = d.normalized().cross(u); miss = 0
            for k in range(20):
                hit = sum(T.ray_cast(a + d * (k + .5) / 20, u * math.cos(t) + w * math.sin(t), reach * height)[0] is not None for t in (math.pi * j / 6 for j in range(12)))
                miss += hit < 8
            if miss: out[f'{b}.{s}'] = 5 * miss
    return out


STRESS = {
    'chair': {'thigh.L': (.10, -1, -.05), 'shin.L': (.02, -.05, -1), 'thigh.R': (-.10, -1, -.05), 'shin.R': (-.02, -.05, -1)},
    'stride': {'thigh.L': (.05, -.6, -.8), 'shin.L': (.02, .1, -1), 'thigh.R': (-.05, .5, -.86), 'shin.R': (-.02, .8, -.6)},
    'knee_up': {'thigh.R': (-.25, -.9, .1), 'shin.R': (-.05, .25, -.97)},
    'squat_wide': {'thigh.L': (.6, -.75, -.3), 'shin.L': (.1, .3, -.95), 'thigh.R': (-.6, -.75, -.3), 'shin.R': (-.1, .3, -.95)},
    'arms_up': {'upper_arm.L': (.5, .1, .86), 'forearm.L': (.1, -.2, .97), 'upper_arm.R': (-.9, -.3, .3), 'forearm.R': (-.3, -.9, .3)},
    'all': {'thigh.L': (.10, -1, -.05), 'shin.L': (.02, -.05, -1), 'thigh.R': (-.25, -.7, -.6), 'shin.R': (-.05, .4, -.9),
            'upper_arm.L': (.5, .1, .86), 'forearm.L': (.1, -.2, .97), 'upper_arm.R': (-.3, -.9, .1), 'forearm.R': (.6, -.7, .3), 'head': (.3, -.4, .87)},
    'bow': {'spine': (0, -.35, .94), 'chest': (.1, -.6, .8), 'head': (.2, -.7, .7)}}


def carried(rig, o):
    """Does the rig move this object (parent, armature modifier, constraint)?"""
    while o:
        if o == rig or any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers) or \
           any(getattr(c, 'target', None) == rig for c in o.constraints): return True
        o = o.parent
    return False


def visible(rig=None):
    return [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE') and not o.hide_render and (rig is None or carried(rig, o))]


def height_of(rig, obs):
    set_pose(rig, {}); z = np.concatenate([world_mesh(o)[0][:, 2] for o in obs if world_mesh(o)[0].size])
    return float(np.percentile(z, 99.8) - np.percentile(z, .2))


def steady(obs):
    """Bevel, weld, decimate and the like after the armature change the number of points with the pose, and a test that compares
    points then skips the part without a word. Switch them off in the test session."""
    for o in obs:
        for m in o.modifiers:
            if m.type in ('BEVEL', 'WELD', 'DECIMATE', 'REMESH', 'TRIANGULATE', 'EDGE_SPLIT'): m.show_viewport = False
    bpy.context.view_layer.update()


def _faces(P, F):
    """Centre, unit normal and area of every face."""
    n = np.array([len(f) for f in F]); idx = np.concatenate([np.asarray(f) for f in F]); st = np.concatenate([[0], np.cumsum(n)[:-1]])
    nx = np.arange(len(idx)) + 1; nx[st + n - 1] = st
    A, B = P[idx], P[idx[nx]]; N = np.add.reduceat(np.cross(A, B), st) / 2; C = np.add.reduceat(A, st) / n[:, None]
    a = np.linalg.norm(N, axis=1); return C, N / np.maximum(a, 1e-12)[:, None], a


def poke_report(rig, H, poses=STRESS, near=.07, wide=.08, samples=24000, least=50):
    """{pose: [(area in cm2 at height 180, inner part, cloth)]}: faces of an inner part that the cloth covered in rest and that lie outside of it
    in the pose. Legs seen through an open front do not count. least = smaller pairs are not listed (tight layers give 5 to 40)."""
    set_pose(rig, {}); obs = visible(rig); steady(obs); R = {}
    for o in obs:
        P, _, F = world_mesh(o)
        if F: R[o] = (P, F, *_faces(P, F))
    cloth = {o: BVHTree.FromPolygons(r[0].tolist(), r[1]) for o, r in R.items() if np.ptp(r[0], axis=0).max() > wide * H}
    total = sum(r[4].sum() for r in R.values())
    box = {o: (R[o][0].min(0) - near * H, R[o][0].max(0) + near * H) for o in cloth}; rng = np.random.default_rng(0); pairs = []
    for U, (P, F, C, N, A) in R.items():
        if A.sum() < 1e-4 * H * H: continue
        m = int(np.clip(samples * A.sum() / total, 40, 2500)); pick = np.arange(len(C)) if len(C) <= m else rng.choice(len(C), m, replace=False); share = A.sum() / max(A[pick].sum(), 1e-12)
        for K, T in cloth.items():
            if K is U or K.name.split('.')[0] == U.name.split('.')[0]: continue
            lo, hi = box[K]; q = pick[((C[pick] > lo) & (C[pick] < hi)).all(1)]; hits = []
            for i in q.tolist():
                p, n = Vector(C[i]), Vector(N[i]); h, _, f, d = T.ray_cast(p + n * 1e-4 * H, n, near * H)
                if h is None or T.ray_cast(h + n * .02 * H, n, .25 * H)[0] is not None: continue      # hit twice: a limb beside it, not a cover
                hits.append((i, h, n, d))
            if len(hits) < 8: continue
            kd = KDTree(len(hits))                                                        # which side of each cloth face is outside
            for j, (_, h, _, _) in enumerate(hits): kd.insert(h, j)
            kd.balance(); s = np.zeros(len(R[K][2]))
            for f, (c, m) in enumerate(zip(R[K][2], R[K][3])):
                _, j, d = kd.find(c)
                if d < .1 * H: s[f] = np.sign(float(np.dot(m, hits[j][2])))
            depth = .003 if np.median([x[3] for x in hits]) > .01 * H else .008                    # tight layers sink a little into each other at joints
            pairs.append((U, K, [x[0] for x in hits], s, share, depth))
    out, base = {}, {}
    for name, pose in {'rest': {}, **poses}.items():
        set_pose(rig, {b: d for b, d in pose.items() if b in rig.pose.bones}); Q, res = {}, []
        ALL = None
        def hidden(p, n):                                                                  # under another cloth
            nonlocal ALL
            if ALL is None:
                V, G = [], []
                for o in obs:
                    P, _, F = world_mesh(o); k = len(V); V += P.tolist(); G += [tuple(i + k for i in f) for f in F]
                ALL = BVHTree.FromPolygons(V, G)
            return ALL.ray_cast(p + n * .001 * H, n, .1 * H)[0] is not None
        def get(o):
            if o not in Q:
                P, _, F = world_mesh(o); Q[o] = (*_faces(P, F), BVHTree.FromPolygons(P.tolist(), F))
            return Q[o]
        for k, (U, K, idx, s, share, depth) in enumerate(pairs):
            C, N, A, _ = get(U); _, KN, _, T = get(K); area = 0
            if len(C) != len(R[U][2]) or len(KN) != len(s): continue
            for i in idx:
                p, n = Vector(C[i]), Vector(N[i])
                up = T.ray_cast(p, n, .3 * H)
                if up[0] is not None and (up[3] < .1 * H and s[up[2]] * float(np.dot(KN[up[2]], N[i])) > 0): continue   # still covered: the ray leaves through the inside of the cloth
                h, _, f, d = T.ray_cast(p, -n, .15 * H)
                if h is None or d < depth * H or s[f] * float(np.dot(KN[f], N[i])) < .2 or (k, i) in base: continue
                if hidden(p, n): continue
                if name == 'rest': base[k, i] = 1                                          # outside in rest: design
                area += A[i]
            area *= share * (180 / H) ** 2
            if area >= least: res.append((round(area), U.name, K.name))
        if name != 'rest': out[name] = sorted(res, reverse=True)
    return out


def loose_parts(rig, H, poses=('all',), tol=.0012, small=.012, least=1.2):
    """[(gap in cm at height 180, pose, part, size in cm, nearest part of the body)]: pieces that do not touch the body. 'not carried' = near the character,
    but no bone moves it. A hat or strap that touches at one point is not found."""
    set_pose(rig, {}); obs = visible(rig); steady(obs); isl = {}; cm = 180 / H
    for o in obs:                                                                          # split into connected pieces
        P, E, F = world_mesh(o); par = np.arange(len(P))
        while len(E):
            m = np.minimum(par[E[:, 0]], par[E[:, 1]]); new = par.copy(); np.minimum.at(new, E[:, 0], m); np.minimum.at(new, E[:, 1], m); new = new[new]
            if (new == par).all(): break
            par = new
        isl[o] = par
    out, seen = [], set()
    for name in ('rest',) + tuple(poses):
        set_pose(rig, {b: d for b, d in STRESS.get(name, {}).items() if b in rig.pose.bones}); V, FF, own, parts = [], [], [], []
        for o in obs:
            P, _, F = world_mesh(o)
            if not F or len(P) != len(isl[o]): continue
            ids = {}
            base = len(V); V += P.tolist(); lab = isl[o]
            for f in F:
                r = int(lab[f[0]])
                if r not in ids: ids[r] = len(parts); parts.append((o.name, P[lab == r]))
                own.append(ids[r]); FF.append(tuple(i + base for i in f))
        T = BVHTree.FromPolygons(V, FF); up = list(range(len(parts)))
        def root(i):
            while up[i] != i: up[i] = up[up[i]]; i = up[i]
            return i
        for k, (_, P) in enumerate(parts):
            for p in P[::max(1, len(P) // max(12, min(80, 30000 // len(parts))))]:
                for _, _, f, _ in T.find_nearest_range(Vector(p), tol * H): up[root(k)] = root(own[f])
        cnt = {}
        for k, (_, P) in enumerate(parts): cnt[root(k)] = cnt.get(root(k), 0) + len(P)
        big = max(cnt, key=cnt.get); sub = [i for i, k in enumerate(own) if root(k) != big]   # crossing faces: only for pieces that seem loose
        if sub:
            for i, j in BVHTree.FromPolygons(V, [FF[i] for i in sub]).overlap(T): up[root(own[sub[i]])] = root(own[j])
        size = {}
        for k, (_, P) in enumerate(parts): size[root(k)] = size.get(root(k), 0) + len(P)
        main = max(size, key=size.get); inmain = [root(k) == main for k in range(len(parts))]
        axes = [(rig.matrix_world @ rig.pose.bones[b].head, rig.matrix_world @ rig.pose.bones[b].tail) for b in MAIN]
        for r in size:
            if r == main: continue
            mem = [k for k in range(len(parts)) if root(k) == r]; P = np.concatenate([parts[k][1] for k in mem]); big = float(np.ptp(P, axis=0).max())
            if big < small * H: continue
            keep = [i for i, k in enumerate(own) if root(k) == main]; TM = BVHTree.FromPolygons(V, [FF[i] for i in keep]); pts = [Vector(p) for p in P[::max(1, len(P) // 200)]]
            gap, near = min((q[3], q[2]) for q in map(TM.find_nearest, pts) if q[2] is not None); inside = 0
            for p in pts:                                                                  # a hand inside a sleeve shows no gap
                a, b = min(axes, key=lambda t: (t[0] + (t[1] - t[0]) * max(0, min(1, (p - t[0]).dot(t[1] - t[0]) / (t[1] - t[0]).length_squared)) - p).length)
                u = (b - a).orthogonal().normalized(); w = (b - a).normalized().cross(u)
                inside += sum(TM.ray_cast(p, u * math.cos(t) + w * math.sin(t), .08 * H)[0] is not None for t in (math.pi * j / 4 for j in range(8))) >= 7
            if inside > .03 * len(pts): continue
            key = parts[max(mem, key=lambda k: len(parts[k][1]))][0]
            if key not in seen and gap * cm >= least: seen.add(key); out.append((round(gap * cm, 1), name, key, round(big * cm), parts[own[keep[near]]][0]))
    set_pose(rig, {}); W = rig.matrix_world; seg = [(W @ b.head, W @ b.tail) for b in rig.pose.bones if b.name in MAIN]; floor = min(min(a.z, b.z) for a, b in seg)
    for o in visible():
        if o in obs: continue
        P = world_mesh(o)[0]
        if not len(P) or np.ptp(P, axis=0).max() > .8 * H: continue
        c = Vector(P.mean(0)); d = min((a + (b - a) * max(0, min(1, (c - a).dot(b - a) / (b - a).length_squared)) - c).length for a, b in seg)
        if d < .15 * H and c.z > floor + .15 * H: out.append((0, 'not carried', o.name, round(float(np.ptp(P, axis=0).max()) * cm), '-'))
    return sorted(out, reverse=True)


def front_open(rig, cloths):
    """'front', 'back', 'both' or 'closed': where the long cloth is open, 30% down the thighs. Give all panels of one garment together."""
    set_pose(rig, {}); W, B = rig.matrix_world, rig.pose.bones; h = (W @ B['thigh.L'].head + W @ B['thigh.R'].head) / 2
    L = (W @ B['thigh.L'].tail - W @ B['thigh.L'].head).length; h.z -= .3 * L; V, G = [], []
    for o in cloths: v, _, f = world_mesh(o); k = len(V); V += v.tolist(); G += [tuple(i + k for i in p) for p in f]
    T = BVHTree.FromPolygons(V, G); free = {s: sum(T.ray_cast(h + Vector((x * L, 0, 0)), Vector((0, y, 0)), 3 * L)[0] is None for x in (-.04, 0, .04)) for s, y in (('front', -1), ('back', 1))}
    o = [s for s in free if free[s] >= 2]; return o[0] if len(o) == 1 else 'both' if o else 'closed'


def cloth_over_legs(rig, cloths, legs, top=None, back=.8, half=.1, band=.12, smooth=3):
    """Long cloth (coat, skirt, robe) and everything sewn on it copy the weights of the trousers under them. Once, after every bind().
    legs = trousers and thigh armour. top = only points below this height change (default: hip joint + 6% of the height). Not the vest or shirt."""
    W = rig.matrix_world; B = rig.data.bones; hip = (W @ B['thigh.L'].head_local).z; H = max((W @ b.tail_local).z for b in B if b.name in MAIN) - (W @ B['foot.L'].tail_local).z; top = top or hip + .06 * H; src = {'L': [], 'R': []}
    cx = (W @ B['hips'].head_local).x; sx = 1 if (W @ B['thigh.L'].head_local).x > cx else -1
    for o in legs:
        names = {g.index: g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            w = {names[g.group]: g.weight for g in v.groups if names.get(g.group, '').split('.')[0] in ('hips', 'thigh', 'shin')}; t = sum(w.values())
            if t < .5: continue
            p = o.matrix_world @ v.co; side = 'L' if (p.x - cx) * sx > 0 else 'R'; src[side].append((p, {n: x / t for n, x in w.items() if n == 'hips' or n.endswith('.' + side)}))
    kd = {}
    for s, L in src.items():
        kd[s] = KDTree(len(L)); [kd[s].insert(p, i) for i, (p, _) in enumerate(L)]; kd[s].balance()
    def ss(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
    def follow(p):
        out, left = {}, ss(-half * H, half * H, (p.x - cx) * sx)
        for s, share in (('L', left), ('R', 1 - left)):
            if share < .001: continue
            near = kd[s].find_n(p, 12); tot = sum(1 / (d + .01 * H) ** 2 for _, _, d in near)
            for _, i, d in near:
                for n, x in src[s][i][1].items(): out[n] = out.get(n, 0) + share * x / (d + .01 * H) ** 2 / tot
        k = 1 + (back - 1) * ss(0, .06 * H, p.y - (W @ B['thigh.L'].head_local).y); rest = 1 - sum(x * k for n, x in out.items() if n != 'hips')
        return {**{n: x * k for n, x in out.items() if n != 'hips'}, 'hips': rest}
    for o in cloths:
        M = o.matrix_world; P = [M @ v.co for v in o.data.vertices]; small = max((max(c) - min(c) for c in zip(*P)), default=0) < .05 * H; mid = sum(P, Vector()) / max(len(P), 1)
        names = {g.index: g.name for g in o.vertex_groups}; G = {}
        for v, p in zip(o.data.vertices, P):
            q = mid if small else p; t = ss(top, top - band * H, q.z)                       # a small button moves as one piece
            if t <= 0: continue
            new = {}
            old = [(g.group, g.weight) for g in v.groups if g.group in names]
            for g, x in old: new[names[g]] = new.get(names[g], 0) + (1 - t) * x
            for n, x in follow(q).items(): new[n] = new.get(n, 0) + t * x
            for g, _ in old: o.vertex_groups[g].remove([v.index])
            for n, x in new.items():
                if x > .001: G.setdefault(n, o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([v.index], x, 'REPLACE')
        if smooth and not small:                                                       # average along the cloth
            ns = [g.name for g in o.vertex_groups]; w = np.zeros((len(P), len(ns)))
            for v in o.data.vertices:
                for g in v.groups:
                    if g.group < len(ns): w[v.index, g.group] = g.weight
            e = np.array([x.vertices[:] for x in o.data.edges]); act = np.array([p.z < top for p in P]); n = np.ones(len(P)); np.add.at(n, e.ravel(), 1)
            for _ in range(smooth): q = w.copy(); np.add.at(q, e[:, 0], w[e[:, 1]]); np.add.at(q, e[:, 1], w[e[:, 0]]); w[act] = (q / n[:, None])[act]
            for i in np.nonzero(act)[0].tolist():
                for j in range(len(ns)):
                    if w[i, j] > .001: o.vertex_groups[j].add([i], float(w[i, j]), 'REPLACE')
                    else: o.vertex_groups[j].remove([i])


def carried_parts(rig):
    """Visible meshes that the rig moves: armature modifier, or parent chain / bone constraint up to the rig."""
    def ok(o):
        q = o
        while q:
            if q == rig or any(m.type == 'ARMATURE' and m.object == rig for m in getattr(q, 'modifiers', [])) or any(c.type in ('CHILD_OF', 'COPY_TRANSFORMS', 'ARMATURE', 'COPY_LOCATION') for c in q.constraints): return True
            q = q.parent
        return False
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render and ok(o)]


def snap(obs):
    """{name: (world points N x 3, faces)} of the evaluated meshes."""
    dg, R = bpy.context.evaluated_depsgraph_get(), {}
    for o in obs:
        e = o.evaluated_get(dg)
        try: m = e.to_mesh()
        except RuntimeError: continue
        if m and len(m.polygons):
            c = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', c); M = np.array(e.matrix_world)
            v = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            if np.isfinite(v).all(): R[o.name] = (v, [tuple(p.vertices) for p in m.polygons])
        e.to_mesh_clear()
    return R


def height(S):
    z = np.concatenate([v[:, 2] for v, _ in S.values()]); return float(np.percentile(z, 99.8) - np.percentile(z, .2))


def _islands(v, f, cap=400):
    """Split one mesh into connected pieces (union-find on faces). Returns list of face lists."""
    par = list(range(len(v)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for p in f:
        r = find(p[0])
        for i in p[1:]:
            q = find(i)
            if q != r: par[q] = r
    g = {}
    for p in f: g.setdefault(find(p[0]), []).append(p)
    return list(g.values()) if len(g) <= cap else [f]


def detached_parts(rig, S=None, tol=.004, islands=True, ignore=()):
    """Pieces that touch nothing that leads to the body. S = snap(...) of the pose to test (default: the current pose).
    Builds a graph 'A touches B' (surfaces closer than tol x height or crossing) over all pieces (objects, and with islands=True the
    connected pieces inside each object), takes the group that holds most of the surface as the body, and returns the other
    groups: [{'part', 'parts', 'pieces', 'points', 'gap': smallest distance to the body / height, 'at': centre, 'size'}], largest gap first.
    gap > 0.5 means it was left at the origin or under the feet; 0.01 to 0.1 is a floating foot, lens, hat, strap."""
    obs = carried_parts(rig)
    if S is None: S = snap(obs)
    H = height(S); eps = tol * H; P = []
    for n, (v, f) in S.items():
        if any(w in n.lower() for w in ignore): continue
        for k, g in enumerate(_islands(v, f) if islands else [f]):
            idx = sorted({i for p in g for i in p})
            if len(idx) < 3: continue
            re = {i: j for j, i in enumerate(idx)}; pv = v[idx]
            P.append(dict(name=n, k=k, v=pv, f=[tuple(re[i] for i in p) for p in g], lo=pv.min(0) - eps, hi=pv.max(0) + eps))
    for p in P:
        p['tree'] = None; d = p['hi'] - p['lo']; p['area'] = float(d[0] * d[1] + d[1] * d[2] + d[0] * d[2])
    LO, HI = np.array([p['lo'] for p in P]), np.array([p['hi'] for p in P])
    def tree(p):
        if p['tree'] is None: p['tree'] = BVHTree.FromPolygons(p['v'].tolist(), p['f'], epsilon=eps / 2)
        return p['tree']
    seen = np.zeros(len(P), bool); groups = []
    for start in sorted(range(len(P)), key=lambda i: -P[i]['area']):
        if seen[start]: continue
        seen[start] = True; grp, queue = [start], [start]
        while queue:
            a = queue.pop()
            near = np.where(~seen & (LO <= HI[a]).all(1) & (HI >= LO[a]).all(1))[0]
            for b in near:
                if tree(P[a]).overlap(tree(P[b])): seen[b] = True; grp.append(int(b)); queue.append(int(b))
        groups.append(grp)
    body = max(groups, key=lambda g: sum(P[i]['area'] for i in g)); bs = set(body)
    BT = BVHTree.FromPolygons(*(lambda V, F: (V, F))(*_merge([P[i] for i in body])))
    out = []
    for g in groups:
        if g is body: continue
        V = np.concatenate([P[i]['v'] for i in g]); pts = V[:: max(1, len(V) // 150)]
        gap = min((BT.find_nearest(Vector(q))[3] for q in pts), default=0) / H; names = sorted({P[i]['name'] for i in g})
        out.append(dict(part=names[0] + (f' +{len(names) - 1}' if len(names) > 1 else ''), parts=names[:8], pieces=len(g), points=len(V), gap=round(gap, 3),
                        at=[round(float(x), 2) for x in V.mean(0)], size=round(float(np.linalg.norm(V.max(0) - V.min(0))) / H, 3)))
    return sorted(out, key=lambda d: -d['gap'])


def _merge(parts):
    V, F = [], []
    for p in parts:
        k = len(V); V += p['v'].tolist(); F += [tuple(i + k for i in q) for q in p['f']]
    return V, F


def face_sheet(rig, out, size=420):
    """The head from the front, 45 degrees left and right, and the side, in one picture (seconds). Save the .blend before and reopen it after:
    this changes lights and camera."""
    sc, W = bpy.context.scene, rig.matrix_world; set_pose(rig, {}); obs = visible(rig); b = rig.pose.bones['head']; a, t = W @ b.head, W @ b.tail
    P = np.concatenate([world_mesh(o)[0] for o in obs if o.type == 'MESH' and (o.parent_bone == 'head' or any(g.name == 'head' for g in o.vertex_groups))]); P = P[P[:, 2] > a.z]
    c = Vector((np.percentile(P, 2, axis=0) + np.percentile(P, 98, axis=0)) / 2); r = max(float((np.percentile(P, 98, axis=0) - np.percentile(P, 2, axis=0)).max()), (t - a).length) * .75
    for o in sc.objects:
        if o.type == 'LIGHT' or (o.type in ('MESH', 'CURVE', 'SURFACE', 'FONT') and o not in obs): o.hide_render = True
    w = bpy.data.worlds.new('f'); sc.world = w; w.use_nodes = True; n = w.node_tree.nodes['Background'].inputs; n[0].default_value = (.75, .78, .82, 1); n[1].default_value = .7
    l = bpy.data.objects.new('f', bpy.data.lights.new('f', 'SUN')); l.data.energy = 3; l.rotation_euler = (.8, .1, .5); sc.collection.objects.link(l); sc.timeline_markers.clear()
    cam = bpy.data.objects.new('f', bpy.data.cameras.new('f')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85; cam.data.clip_start = r / 50; R = sc.render; R.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True
    R.resolution_x = R.resolution_y = size; R.resolution_percentage = 100; R.film_transparent = R.use_compositing = R.use_sequencer = False
    if hasattr(R.image_settings, 'media_type'): R.image_settings.media_type = 'IMAGE'
    R.image_settings.file_format = 'PNG'; tiles = []
    for az in (0, -45, 45, 90):
        q = math.radians(az); cam.location = c + Vector((math.sin(q), -math.cos(q), .05)) * r * 5.2; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); R.filepath = out + '.tmp.png'; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(R.filepath); p = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(p); tiles.append(p.reshape(size, size, 4)); bpy.data.images.remove(im); os.remove(R.filepath)
    s = np.concatenate(tiles, 1); im = bpy.data.images.new('f', s.shape[1], s.shape[0]); im.pixels.foreach_set(s.ravel()); im.filepath_raw = out; im.file_format = 'PNG'; im.save()


def hand_pictures(rig, out, path, size=260):
    """Both hands close up from the palm, the back and the thumb side, in the rest pose. Reads the saved file again."""
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path)); sc = bpy.context.scene; rig = [o for o in sc.objects if o.type == 'ARMATURE'][0]; set_pose(rig, {}); W = rig.matrix_world; obs = visible(rig)
    for o in sc.objects:
        if o.type == 'LIGHT' or (o.type in ('MESH', 'CURVE', 'SURFACE', 'FONT') and o not in obs): o.hide_render = True
    w = bpy.data.worlds.new('h'); sc.world = w; w.use_nodes = True; n = w.node_tree.nodes['Background'].inputs; n[0].default_value = (.75, .78, .82, 1); n[1].default_value = .7
    l = bpy.data.objects.new('h', bpy.data.lights.new('h', 'SUN')); l.data.energy = 3; sc.collection.objects.link(l); sc.timeline_markers.clear()
    cam = bpy.data.objects.new('h', bpy.data.cameras.new('h')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85; R = sc.render; R.engine = 'CYCLES'; sc.cycles.samples = 10; sc.cycles.use_denoising = True
    R.resolution_x = R.resolution_y = size; R.resolution_percentage = 100; R.film_transparent = R.use_compositing = R.use_sequencer = False
    if hasattr(R.image_settings, 'media_type'): R.image_settings.media_type = 'IMAGE'
    R.image_settings.file_format = 'PNG'; rows = []; show = [o for o in obs if not o.hide_render]
    for s in 'LR':
        P = rig.pose.bones; h = P[f'hand.{s}']; a = W @ h.head; up = ((W @ h.tail) - a).normalized(); own = {h.name} | {c.name for c in h.children_recursive}; arm = own | {f'forearm.{s}'}; V = [np.array([a[:]])]
        for o in show:                                                                     # only the hand, what it holds and the cuff
            g = {x.index for x in o.vertex_groups if x.name in own}; q = o
            while q and not (q.parent == rig and q.parent_type == 'BONE'): q = q.parent
            o.hide_render = not ((q and q.parent_bone in arm) or (o.vertex_groups and o.name and any(x.name in arm for x in o.vertex_groups)))
            if g and o.type == 'MESH':
                c, _, _ = world_mesh(o)
                if len(c) == len(o.data.vertices): V.append(c[[v.index for v in o.data.vertices if any(k.group in g and k.weight > .5 for k in v.groups)]])
        V = np.concatenate([v for v in V if len(v)]); near = V[np.linalg.norm(V - np.array(a), axis=1) < 3.2 * max((W @ h.tail - a).length, 1e-6)]; c = Vector((near.min(0) + near.max(0)) / 2); r = max(float(np.linalg.norm(near.max(0) - near.min(0))) / 2, 1e-4)
        th = next((b for b in h.children_recursive if 'thumb' in b.name.lower()), None); t = (W @ (th.tail if th else h.tail) - a) if th else Vector((0, -1, 0)); t = (t - up * t.dot(up)); t = t.normalized() if t.length > 1e-6 else up.orthogonal().normalized(); q = up.cross(t); row = []
        cam.data.clip_start = r / 20; cam.data.clip_end = 1e5
        for d in (q, -q, t):
            z = d.normalized(); y = up; x = y.cross(z).normalized(); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = c + z * r * 5.4; cam.matrix_world = M; l.matrix_world = M @ Matrix.Rotation(-.6, 4, 'X') @ Matrix.Rotation(.5, 4, 'Y'); R.filepath = out + '.tmp.png'; bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(R.filepath); px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); row.append(px.reshape(size, size, 4)); bpy.data.images.remove(im); os.remove(R.filepath)
        rows.append(np.concatenate(row, 1))
    s = np.concatenate(rows[::-1], 0); im = bpy.data.images.new('h', s.shape[1], s.shape[0]); im.pixels.foreach_set(s.ravel()); im.filepath_raw = out; im.file_format = 'PNG'; im.save()


def shot_checks(sc, rigs):
    """Inspect heads and possible actor occlusion of kinematic geometry in saved shots."""
    from bpy_extras.object_utils import world_to_camera_view
    from itertools import combinations
    heads = {}
    for rig in rigs:
        matches = [b for b in rig.pose.bones if b.name.rsplit(':',1)[-1].casefold()=='head']
        if len(matches)==1:
            heads[rig] = matches[0]
    if not rigs:
        return []
    frame, sub, saved = sc.frame_current, sc.frame_subframe, sc.camera
    cuts = sorted(((m.frame,m.camera) for m in sc.timeline_markers if m.camera),
                  key=lambda pair:pair[0])
    start = sc.frame_start
    first = next((c for t,c in reversed(cuts) if t<=start), cuts[0][1] if cuts else saved)
    shots = [(start,first)]+[(t,c) for t,c in cuts if start<t<=sc.frame_end]
    bodies = [o for o in sc.objects if o.type=='MESH' and o.rigid_body]
    actor_meshes = {rig:[o for o in sc.objects if o.type=='MESH' and carried(rig,o)]
                    for rig in rigs} if bodies else {}

    def actor_overlaps(camera):
        """Return rig/target pairs where actor mesh rays reach box samples first."""
        if not bodies or not camera or camera.data.type not in ('ORTHO', 'PERSP'):
            return []
        depsgraph = bpy.context.evaluated_depsgraph_get()
        camera = camera.evaluated_get(depsgraph)
        evaluated_actors = {}
        for rig, meshes in actor_meshes.items():
            evaluated_actors[rig] = []
            for mesh in meshes:
                evaluated = mesh.evaluated_get(depsgraph)
                if evaluated.hide_render or not evaluated.visible_camera or not evaluated.data.polygons:
                    continue
                matrix = evaluated.matrix_world
                evaluated_actors[rig].append((evaluated, matrix, matrix.inverted_safe()))
        targets = []
        for obj in bodies:
            evaluated = obj.evaluated_get(depsgraph)
            if not evaluated.rigid_body.kinematic:
                continue
            corners = [Vector(p) for p in evaluated.bound_box]
            if len(corners) != 8 or not all(math.isfinite(v) for p in corners for v in p):
                continue
            low = Vector(tuple(min(p[i] for p in corners) for i in range(3)))
            high = Vector(tuple(max(p[i] for p in corners) for i in range(3)))
            # A small, fixed grid stays cheap while covering more than the centre ray.
            points = [evaluated.matrix_world @ Vector((
                low.x + (high.x-low.x)*x,
                low.y + (high.y-low.y)*y,
                low.z + (high.z-low.z)*z))
                for x in (.25, .5, .75) for y in (.25, .5, .75) for z in (.25, .5, .75)]
            targets.append((obj.name, points))
        found = set()
        camera_matrix = camera.matrix_world.normalized()
        forward = -camera_matrix.to_3x3().col[2]
        for target_name, points in targets:
            for point in points:
                view = world_to_camera_view(sc, camera, point)
                if not (0 <= view.x <= 1 and 0 <= view.y <= 1 and
                        camera.data.clip_start <= view.z <= camera.data.clip_end):
                    continue
                # Start at the near plane on the ray through this point.
                ray = forward if camera.data.type=='ORTHO' else (point-camera_matrix.translation) / view.z
                origin = point-ray*(view.z-camera.data.clip_start)
                direction = ray.normalized()
                max_distance = (point-origin).length*(1-1e-5)
                for rig, meshes in evaluated_actors.items():
                    pair = (rig.name, target_name)
                    if pair in found:
                        continue
                    for evaluated, matrix, inverse in meshes:
                        local_origin = inverse @ origin
                        local_direction = inverse.to_3x3() @ direction
                        local_scale = local_direction.length
                        if local_scale == 0:
                            continue
                        hit, location, _normal, _index = evaluated.ray_cast(
                            local_origin, local_direction / local_scale,
                            distance=max_distance * local_scale)
                        if hit:
                            world_hit = matrix @ location
                            along_ray = (world_hit - origin).dot(direction)
                            if 0 <= along_ray < max_distance:
                                found.add(pair)
                                break
        return sorted(found)

    def positions(camera):
        projected = {}
        if not camera or camera.data.type not in ('ORTHO','PERSP'):
            return projected
        for rig,bone in heads.items():
            ends = [world_to_camera_view(sc,camera,rig.matrix_world @ p) for p in (bone.head,bone.tail)]
            inside = all(0<=v.x<=1 and 0<=v.y<=1 and camera.data.clip_start<=v.z<=camera.data.clip_end for v in ends)
            if min(v.z for v in ends)>0:
                projected[rig.name] = (sum(v.x for v in ends)/2,inside)
        return projected
    records = []
    try:
        for i,(lo,cam) in enumerate(shots):
            hi = shots[i+1][0]-1 if i+1<len(shots) else sc.frame_end
            if hi<lo or not cam or cam.data.type not in ('ORTHO','PERSP'):
                continue
            outside, swaps, overlap_samples = {}, [], []
            for f in sorted({lo,(lo+hi)//2,hi}):
                sc.frame_set(f)
                current = positions(cam)
                for rig in heads:
                    if not current.get(rig.name,(0,False))[1]:
                        outside.setdefault(rig.name,[]).append(f)
                if f==lo and i:
                    previous = positions(shots[i-1][1])
                    for a,b in combinations(sorted(current.keys() & previous.keys()),2):
                        before, after = (p[a][0]-p[b][0] for p in (previous,current))
                        if before*after<0:
                            swaps.append([a,b])
                for rig_name, target_name in actor_overlaps(cam):
                    overlap_samples.append(dict(frame=f, rig=rig_name, target=target_name))
            records.append(dict(camera=cam.name,frames=[lo,hi],head_outside=outside,
                                order_swaps=swaps,actor_overlap=overlap_samples))
    finally:
        sc.frame_set(frame,subframe=sub)
        sc.camera = saved
    return records


def shoe_gaps(sc, rig, meshes, cast):
    """Sample visible support under evaluated foot geometry. Return world Z gaps, or None for missing evidence."""
    graph = bpy.context.evaluated_depsgraph_get()
    feet = {}
    for side in ('L', 'R'):
        bone = rig.pose.bones.get('foot.'+side)
        if bone is None: continue
        reach = (rig.matrix_world.to_3x3() @ (bone.tail-bone.head)).length
        if reach <= 1e-6: continue
        points = []
        for ob in meshes:
            rigid = ob.parent == rig and ob.parent_type == 'BONE' and ob.parent_bone == bone.name
            group = ob.vertex_groups.get(bone.name)
            if not rigid and group is None: continue
            e = ob.evaluated_get(graph)
            mat = e.matrix_world
            for v in e.data.vertices:
                if rigid or any(g.group == group.index and g.weight > .5 for g in v.groups):
                    points.append(mat @ v.co)
        if not points: continue
        # The downhill tip need not be the nearest point. Sample the lower envelope across the shoe.
        cells = {}
        for p in points:
            cell = (math.floor(4*p.x/reach), math.floor(4*p.y/reach))
            if cell not in cells or p.z < cells[cell].z: cells[cell] = p
        hits, moving = [], set()
        for p in sorted(cells.values(),key=lambda v:v.z)[:40]:
            top = p.z + .45*reach
            bottom = p.z - 2*reach
            for _ in range(16):
                if top <= bottom: break
                ok, q, _, _, surface, _ = sc.ray_cast(graph, (p.x,p.y,top), (0,0,-1), distance=top-bottom)
                if not ok: break
                if surface not in cast and not surface.hide_render:
                    anchor = surface
                    while anchor and not anchor.rigid_body:
                        anchor = anchor.parent
                    if not anchor or anchor.rigid_body.type != 'ACTIVE':
                        hits.append((p.z-q.z, surface.name))
                        break
                    if q.z >= p.z:
                        moving.add(surface.name)
                top = q.z - reach*1e-5
        gap, name = min(hits) if hits else (None,None)
        feet[side] = dict(gap=gap, surface=name, samples=len(hits), active_in_path=sorted(moving))
    return feet


def cast_check(path, out, sc, rigs):
    """Probe each actor in its own hierarchy. This process never saves the scene."""
    import json
    from pathlib import Path
    from mathutils import Quaternion
    from math import radians
    result = dict(rigkit=1, blend=os.path.basename(path), mtime=os.path.getmtime(path), actors={}, faults=[],
                  shots=shot_checks(sc,rigs))
    for shot in result['shots']:
        a,b = shot['frames']
        if shot['head_outside'] or shot['order_swaps']:
            print(f"REVIEW F{a}-{b} {shot['camera']}: head bone outside {shot['head_outside']}, "
                  f"left/right reversal at cut {shot['order_swaps']}. Check the same action from both sides. Intentional inserts are OK.")
        if shot['actor_overlap']:
            frames = sorted({sample['frame'] for sample in shot['actor_overlap']})
            actors = sorted({sample['rig'] for sample in shot['actor_overlap']})
            print(f"REVIEW F{a}-{b} {shot['camera']}: possible actor mesh overlap in front of kinematic geometry "
                  f"at sampled frames {frames} ({actors}); intentional occlusion may be valid.")
    cast = {o for r in rigs for o in visible(r)}
    for rig in rigs:
        meshes = [o for o in visible(rig) if o.type=='MESH']
        bones = [p for p in rig.pose.bones if p.bone.use_deform]
        frames = {round(sc.frame_start+(sc.frame_end-sc.frame_start)*i/12) for i in range(13)}
        first, moving, feet = {}, set(), {}
        for f in sorted(frames):
            sc.frame_set(f)
            feet[f] = shoe_gaps(sc, rig, meshes, cast)
            for p in bones:
                transform = p.parent.matrix.inverted_safe() @ p.matrix if p.parent else p.matrix
                if p.name not in first: first[p.name] = transform.copy()
                if any(abs(x-y)>1e-4 for row,ref in zip(transform,first[p.name]) for x,y in zip(row,ref)):
                    moving.add(p.name)
        sc.frame_set(sc.frame_start)
        # Probe the connection to the mesh even when the actor holds still in the clip.
        base = {o:world_mesh(o)[0] for o in meshes}
        for p in bones:
            if not p.parent and len(bones)>1: continue
            p.rotation_mode='QUATERNION'
            p.rotation_quaternion = p.rotation_quaternion @ Quaternion((1,0,0),radians(8))
        bpy.context.view_layer.update()
        moved = []
        for ob, before in base.items():
            after = world_mesh(ob)[0]
            if after.shape==before.shape and np.any(np.abs(after-before)>1e-5):
                moved.append(ob.name)
        record = dict(bones=len(bones), linked_meshes=len(meshes), moving_joints=sorted(moving), trial_moved=moved)
        if not moved:
            result['faults'].append('NO MESH RESPONSE '+rig.name+': inspect binding and constraints. Check a posed copy with the actual controls.')
        if any(feet.values()):
            record['shoe_support'] = feet
            valid = [min(pair['L']['gap'],pair['R']['gap']) for pair in feet.values()
                     if all(pair.get(k,{}).get('gap') is not None for k in ('L','R'))]
            near = sorted(f for f,pair in feet.items() if any(p['active_in_path'] for p in pair.values()))
            if near:
                print(f'REVIEW {rig.name}: active body in shoe rays at frames {near}. Inspect prop overlap separately.')
            span = f'{min(valid):.5g} to {max(valid):.5g}' if valid else 'unmeasured'
            print(f'REVIEW {rig.name}: lower shoe Z gap {span} scene units ({len(valid)}/{len(frames)} paired samples). '
                  'Check support names and planted frames. Positive floats, negative penetrates. Recheck visible terrain after changes.')
        result['actors'][rig.name] = record
        print(f'{rig.name}: {len(bones)} deform bones, {len(moving)} changing joints at {len(frames)} samples, {len(moved)}/{len(meshes)} meshes responded to a test pose')
    for fault in result['faults']: print(fault)
    (Path(out)/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=1))
    print('Check each performer in the movie and side strips. This sample cannot prove complete skinning, contacts or visibility.')


def main(path, out):
    face = out.lower().endswith('.png')
    if not face: os.makedirs(out, exist_ok=True)
    log = []
    def say(t): log.append(t); print(t)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path)); sc = bpy.context.scene; sc.frame_set(sc.frame_start)
    rigs = [o for o in sc.objects if o.type == 'ARMATURE']
    if len(rigs)>1 and not face: return cast_check(path, out, sc, rigs)
    if len(rigs) != 1: sys.exit(f'{len(rigs)} armatures; one is needed')
    rig = rigs[0]; miss = sorted(MAIN - set(rig.pose.bones.keys()))
    if miss: sys.exit('main bones missing: ' + ', '.join(miss))
    if face:
        face_sheet(rig, os.path.abspath(out)); print(f'Now open {out}: in all four views two eyes with irises and a mouth, nothing (hair, brim) crossing an eye, no gap between hat and head.'); return
    import hands
    fix = {'NO FINGERS': 'make_hand, unless the request asks for mittens', 'BROKEN FINGER': 'make_hand', 'FUSED FINGERS': 'finger roots at least 1.15 finger widths apart, or make_hand', 'FINGERS TOO LONG': 'make_hand',
           'WRONG-SIDE HAND': 'make_hand for the right side', 'OPEN GRIP': 'grip(): a grip that lives only in keys opens in every other pose', 'PROP APART': 'grip()', 'PROP LEFT BEHIND': 'parent it to the hand bone, never to an empty'}
    H0 = hands.hand_check(rig, (sc.frame_start, (sc.frame_start + sc.frame_end) // 2)); seen = set()
    for f, side, t in H0:
        if (f, side) not in seen: seen.add((f, side)); say(f'{f} {side}: {t}   <- {fix[f]}')
    hb = len(seen); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path)); sc = bpy.context.scene; sc.frame_set(sc.frame_start); rig = [o for o in sc.objects if o.type == 'ARMATURE'][0]
    body = skinned(rig); set_pose(rig, {}); Z = np.concatenate([world_mesh(o)[0][:, 2] for o in body]); H = float(np.percentile(Z, 99.8) - np.percentile(Z, .2)); bad = hb
    for o in body:
        k = sum(1 for v in o.data.vertices if not any(g.weight > 0 for g in v.groups))
        if k: bad += 1; say(f'NO WEIGHT  {o.name}: {k} points stay behind')
    def carried(o):
        while o and o != rig: o = o.parent
        return bool(o)
    for pose, R in pose_report(rig, H).items():
        for name, (n, pull) in R.items():
            if n >= 50: bad += 1; say(f'TORN in {pose}: {name}, {n} edges, pulled by {", ".join(pull) or "?"}' + ('   <- take this bone off the part' if any(p.split(".")[0] in ('upper_arm', 'forearm', 'hand') for p in pull) and not any(w in name.lower() for w in ('arm', 'sleeve', 'hand', 'glove')) else '   <- cloth between the legs may stretch: leave it, never weaken its weights' if any(p.startswith('thigh') for p in pull) else ''))
    for pose in ('sit', 'reach'):
        for b, n in bare_limbs(rig, H, POSES[pose]).items():
            if n >= 10: bad += 1; say(f'GAP in {pose}: {n}% of {b} has nothing around it (cut joint or missing limb)')
    for g, pose, a, big, b in loose_parts(rig, H)[:12]:
        bad += 1; say(f'NOT CARRIED: {a} ({big} cm)   <- no bone moves it: bind it, or parent it to the hand bone' if pose == 'not carried' else f'LOOSE: {a} ({big} cm) is {g} cm away from the body, nearest {b}   <- wrong position, or a limb that ends too early: overlap by 0.02')
    set_pose(rig, {})
    for d in [d for d in detached_parts(rig) if d['gap'] >= .02 and d['size'] >= .02][:8]:
        bad += 1; say(f"DETACHED: {d['part']} is {d['gap'] * 180:.1f} cm away from everything that leads to the body, at {d['at']}   <- wrong position")
    def leg(name):                                                                          # does it follow mostly the legs?
        o = bpy.data.objects[name]; w = {}
        for v in o.data.vertices if o.type == 'MESH' else ():
            for g in v.groups:
                if g.group < len(o.vertex_groups): b = o.vertex_groups[g.group].name.split('.')[0]; w[b] = w.get(b, 0) + g.weight
        return w.get('thigh', 0) + w.get('shin', 0) > .6 * sum(w.values()) > 0
    for pose, R in poke_report(rig, H).items():
        if R and pose != 'all':
            bad += 1; fit = any(leg(u) and not leg(c) for _, u, c in R)
            say(f'POKE in {pose}: ' + '; '.join(f'{u} through {c}, {a} cm2' for a, u, c in R[:4]) + ('   <- a coat, skirt or robe: cloth_over_legs with it and everything sewn on it' if fit else '   <- the inner part is too wide or the outer one too tight: change the shape there'))
    set_pose(rig, {})
    w = bpy.data.worlds.new('t'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .78, .82, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
    keep = set(body) | {o for o in sc.objects if carried(o)}
    for o in sc.objects:
        if o.type == 'LIGHT' or (o.type in ('MESH', 'CURVE', 'SURFACE', 'FONT') and o not in keep): o.hide_render = True
    l = bpy.data.objects.new('t', bpy.data.lights.new('t', 'SUN')); l.data.energy = 3; l.rotation_euler = (.8, .1, .5); sc.collection.objects.link(l); sc.timeline_markers.clear()
    cam = bpy.data.objects.new('t', bpy.data.cameras.new('t')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; cam.data.clip_end = 1e5; r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 8; sc.cycles.use_denoising = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = 300, 400, 100; r.film_transparent = False; r.use_compositing = False; r.use_sequencer = False
    if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'IMAGE'
    r.image_settings.file_format = 'PNG'; tiles = []
    for pose in POSES:
        set_pose(rig, POSES[pose]); P = np.concatenate([world_mesh(o)[0] for o in body]); lo, hi = np.percentile(P, .5, axis=0), np.percentile(P, 99.5, axis=0); c = Vector((lo + hi) / 2); R = float(np.linalg.norm(hi - lo)) / 2
        for az in (-35, 145):
            a = math.radians(az); cam.location = c + Vector((math.sin(a), -math.cos(a), .15)) * R * 4.6; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); r.filepath = os.path.join(out, f'_{len(tiles)}.png'); bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(r.filepath); a4 = np.empty(300 * 400 * 4, np.float32); im.pixels.foreach_get(a4); tiles.append(a4.reshape(400, 300, 4)); bpy.data.images.remove(im); os.remove(r.filepath)
    top, low = np.concatenate(tiles[0::2], 1), np.concatenate(tiles[1::2], 1); sheet = np.concatenate([low, top], 0); im = bpy.data.images.new('s', sheet.shape[1], sheet.shape[0]); im.pixels.foreach_set(sheet.ravel()); im.filepath_raw = os.path.join(out, 'rigtest.png'); im.file_format = 'PNG'; im.save()
    import json
    json.dump(dict(rigkit=1, blend=os.path.basename(path), mtime=os.path.getmtime(path), faults=log), open(os.path.join(out, 'result.json'), 'w'), ensure_ascii=False, indent=1)
    hand_pictures(rig, os.path.join(out, 'hands.png'), path)
    print(('%d kinds of faults. ' % bad if bad else 'No fault counted. ') + f'Now open {os.path.join(out, "hands.png")} (both hands from palm, back and thumb side) and {os.path.join(out, "rigtest.png")}: small holes in cloth, puffed armpits, a hat or shoulder piece that floats, straps left behind and props through the face are not counted here.')


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(*sys.argv[1:3])
