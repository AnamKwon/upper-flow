"""Parts that hang in the air: every part of the subject that touches nothing connected to its main body, with the gap to the nearest part.
<blender-python> loose.py model.blend ROOT[,ROOT2] [frame]        ROOT: name or prefix of the subject's root objects
<blender-python> loose.py model.blend "Foot,Wheel" [1,15,30] --on "Floor,Plank"
<blender-python> loose.py model.blend "Cable,Belt" [frame] --against "Frame,Panel"
--without "Spring,Cable" excludes the named prefixes from a connectivity check.
--on samples world-Z clearances of each part over the named surfaces in scene units.
Separate support frames with commas for the range and median of per-frame minima.
A hit means the selected surface lies under that XY position, even across a gap. Bake motion first.
--against lists pairs whose surfaces meet. Touch and penetration can both register.
For a small assembly, --against '*' tests it against all other meshes, curves and text.
Fully enclosed parts can have zero surface intersections. Inspect the reported pairs.
Use separate meshes for individual feet. Choose only the supporting surfaces.
A gap that is meant (smoke, a flame, a bouncing ball) is fine; a spool, screw, plate or leg that floats is the defect judges name first."""
import bpy, os, re, sys, time
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
supports = ()
options = ('--on','--against','--without')
mode = None
if len(a)>=4 and a[-2] in options:
    mode = a[-2]
    supports = tuple(a[-1].split(','))
    a = a[:-2]
    if any(not key.strip() for key in (*supports,*a[1].split(','))):
        sys.exit('Name the parts and supporting surfaces.')
surroundings = mode=='--against' and supports==('*',)
if '*' in supports and not surroundings: sys.exit("Use * alone with --against.")
omit = supports if mode=='--without' else ()
if omit: supports = ()
if len(a) not in (2,3) or a[-1] in options: sys.exit(__doc__)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0]), use_scripts=False)
sc = bpy.context.scene
roots = tuple(a[1].split(','))
frames = [sc.frame_start]
if len(a)>2:
    if mode=='--on' and ',' in a[2]:
        if not re.fullmatch(r'-?[0-9]+(?:,-?[0-9]+)+',a[2]):
            sys.exit('Supply integer frame numbers separated by commas.')
        frames = sorted(set(map(int,a[2].split(','))))
        if frames[0]<sc.frame_start or frames[-1]>sc.frame_end:
            sys.exit('Choose support frames in the scene range.')
    else:
        frames = [int(a[2])]


def mine(o, prefixes):
    while o:
        if o.name.startswith(prefixes): return True
        o = o.parent
    return False


def clearance(part, floors):
    name, vertices, lo, hi, tree = part
    # Include the lowest vertex even on a narrow tip that the grid misses.
    points = [min(vertices,key=lambda v:v.z)]
    margin = max(hi[2]-lo[2], abs(lo[2])*1e-5, 1e-5)
    # Keep the interior grid and also sample just inside rolled edges.
    # A grille or rounded plate can be seated at the centre and lift at a corner.
    fractions = [.005, .015, *((i+.5)/17 for i in range(17)), .985, .995]
    for fx in fractions:
        for fy in fractions:
            x = lo[0] + (hi[0]-lo[0])*fx
            y = lo[1] + (hi[1]-lo[1])*fy
            p = tree.ray_cast((x,y,lo[2]-margin), (0,0,1))[0]
            if p is not None:
                points.append(p)
    gaps = []
    for p in points:
        heights = []
        for _,_,low,high,surface in floors:
            if any(p[k]<low[k] or p[k]>high[k] for k in (0,1)):
                continue
            start = high[2]+max(high[2]-low[2], abs(high[2])*1e-5, 1e-5)
            hit = surface.ray_cast((p.x,p.y,start),(0,0,-1))[0]
            if hit is not None:
                heights.append(hit.z)
        if heights:
            gaps.append(p.z-max(heights))
    result = f'min dz={min(gaps):.6g}, max dz={max(gaps):.6g}' if gaps else 'no support sampled'
    print(f'{name}: {result}, {len(gaps)}/{len(points)} samples over support')
    return min(gaps) if gaps else None


def geometry(frame):
    sc.frame_set(frame)
    P, floors = [], []
    pending = set(omit)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in sc.objects:
        if o.type not in ('MESH', 'CURVE', 'FONT') or o.hide_render: continue
        part = mine(o, roots)
        if part and omit:
            drop = {key for key in omit if mine(o,(key,))}
            if drop:
                pending.difference_update(drop)
                continue
        surface = (not part) if surroundings else mine(o, supports)
        if not part and not surface: continue
        if part and surface: sys.exit(f'{o.name} matches both parts and support')
        e = o.evaluated_get(dg); m = e.to_mesh()
        if m and m.polygons:
            v = [e.matrix_world @ x.co for x in m.vertices]
            low = [min(p[i] for p in v) for i in range(3)]
            high = [max(p[i] for p in v) for i in range(3)]
            tree = BVHTree.FromPolygons(v, [tuple(f.vertices) for f in m.polygons])
            (P if part else floors).append((o.name,v,low,high,tree))
        e.to_mesh_clear()
    if pending: sys.exit(f'no visible part to exclude for {sorted(pending)}')
    if not P: sys.exit(f'no visible part under {roots}')
    if supports and not floors: sys.exit(f'no visible support under {supports}')
    return P, floors


if mode=='--on':
    from statistics import median
    samples = {}
    for f in frames:
        parts,surfaces = geometry(f)
        print(f'Frame {f}, world Z, scene units. Positive = gap, negative = below the top. Sampled estimates.')
        for part in parts:
            known = samples.setdefault(part[0],[])
            distance = clearance(part,surfaces)
            if distance is not None:
                known.append(distance)
    if len(frames)>1:
        for name,values in samples.items():
            spread = f', minimum dz range {min(values):.6g} to {max(values):.6g}, median {median(values):.6g}' if values else ''
            print(f'{name}: {len(values)}/{len(frames)} frames over support{spread}')
    sys.exit(0)


P, floors = geometry(frames[0])
if mode=='--against':
    pairs = 0
    for part in P:
        for other in floors:
            if any(part[2][k]>other[3][k] or other[2][k]>part[3][k] for k in range(3)):
                continue
            if part[4].overlap(other[4]):
                pairs += 1
                if pairs<=30:
                    print(f'{part[0]} / {other[0]}')
    unit = 'pair' if pairs==1 else 'pairs'
    print(f'Frame {sc.frame_current}: {pairs} surface {unit} (first 30 shown). Check touch vs penetration. Fully enclosed parts can be missed.')
    sys.exit(0)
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
