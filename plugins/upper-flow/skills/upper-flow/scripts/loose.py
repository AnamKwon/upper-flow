"""Parts that hang in the air: every part of the subject that touches nothing connected to its main body, with the gap to the nearest part.
<blender-python> loose.py model.blend ROOT[,ROOT2] [frame]        ROOT: name or prefix of the subject's root objects
A gap that is meant (smoke, a flame, a bouncing ball) is fine; a spool, screw, plate or leg that floats is the defect judges name first."""
import bpy, os, re, sys, time
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
if len(a) < 2: sys.exit(__doc__)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; roots = tuple(a[1].split(',')); sc.frame_set(int(a[2]) if len(a) > 2 else sc.frame_start)
def mine(o):
    while o:
        if o.name.startswith(roots): return True
        o = o.parent
P = []; dg = bpy.context.evaluated_depsgraph_get()
for o in sc.objects:
    if o.type not in ('MESH', 'CURVE', 'FONT') or o.hide_render or not mine(o): continue
    e = o.evaluated_get(dg); m = e.to_mesh()
    if m and m.polygons: v = [e.matrix_world @ x.co for x in m.vertices]; P.append((o.name, v, [min(p[i] for p in v) for i in range(3)], [max(p[i] for p in v) for i in range(3)], BVHTree.FromPolygons(v, [tuple(f.vertices) for f in m.polygons])))
    e.to_mesh_clear()
if not P: sys.exit(f'no visible part under {roots}')
size = max(max(p[3][i] for p in P) - min(p[2][i] for p in P) for i in range(3)); tol = size * .002; T = time.time()
up = list(range(len(P)))
def find(i):
    while up[i] != i: up[i] = up[up[i]]; i = up[i]
    return i
def gap(A, B, far):
    if any(A[2][i] - far > B[3][i] or B[2][i] - far > A[3][i] for i in range(3)): return far
    if A[4].overlap(B[4]): return 0.
    g = far
    for X, Y in ((A, B), (B, A)):
        for v in X[1][::max(1, len(X[1]) // 400)]:
            h = Y[4].find_nearest(v, g)
            if h[0] is not None: g = min(g, h[3])
    return g
for i in range(len(P)):
    for j in range(i):
        if time.time() - T > 60: sys.exit('too many parts for a full check: pass a smaller ROOT')
        if find(i) != find(j) and gap(P[i], P[j], tol) < tol: up[find(i)] = find(j)
G = {}
for i in range(len(P)): G.setdefault(find(i), []).append(i)
main = max(G.values(), key=len); bad = [g for g in G.values() if g is not main]
print(f'{len(P)} parts, {len(main)} connected, {len(bad)} loose groups at frame {sc.frame_current} (size {size:.3g}, contact below {tol:.2g})')
rows = []
for g in bad:
    d, n = min((gap(P[i], P[j], size * .2), P[j][0]) for i in g for j in main) if len(g) * len(main) < 60000 else (0, '?')
    rows.append((d, f'  {P[g[0]][0]}' + (f' +{len(g) - 1} parts' if len(g) > 1 else '') + f': {d:.3g} from {n}'))
print('\n'.join(r for _, r in sorted(rows, reverse=True)[:40]))
