"""Moulded, cast, carved or upholstered bodies as ONE smooth skin: car, appliance, casing, helmet, pottery with a spout, cushion, stone arch.
Describe the solid with distances (negative = inside), blend and cut with real fillets, then shell() makes the mesh.
Use it whenever the real part has no visible joints; boxes and prisms side by side look like folded cardboard.
Copy into the build script or `sys.path.insert(0, <this folder>); from shell import *`.

    def body(x, y, z):
        d = slab(x, y, z, (0, 0, 4), (15, 14, 4), 3)              # rounded block: centre, half sizes, corner radius
        d = both(d, below(y, z, [(-14, 3), (0, 6), (14, 9)]), 1)  # sloping top following a side profile
        d = cut(d, hollow(d, .5), .1)                             # thin wall; hollow first, then every opening shows an inside
        return cut(d, slab(x, y, z, (0, -7, 8), (12, 5, 4), 1), .3)  # opening with a rolled lip (cut before hollow(): a tray with a floor)
    shell('Body', body, (-17, -16, -1), (17, 16, 12), .15, paint)

step: about 1/200 of the longest side for the final, 1/80 while trying shapes (seconds). Walls and fillets need 2 steps or more."""
import bpy
import numpy as np


# --- solids: x, y, z are arrays; c = centre, h = half sizes
def slab(x, y, z, c, h, r=0., flat=None):
    """Rounded box. flat='z' keeps top and bottom flat and rounds only the plan (likewise 'x', 'y')."""
    q = [abs(p - c[i]) - h[i] for i, p in enumerate((x, y, z))]
    if flat:
        i = 'xyz'.index(flat); a, b = [q[k] + r for k in range(3) if k != i]
        side = np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r
        return np.maximum(side, q[i])
    q = [k + r for k in q]
    return np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) + np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) - r
def egg(x, y, z, c, h):
    """Ellipsoid, or a sphere when the half sizes are equal."""
    p = [(k - c[i]) / h[i] for i, k in enumerate((x, y, z))]; a = np.sqrt(sum(k * k for k in p)); b = np.sqrt(sum((k / h[i]) ** 2 for i, k in enumerate(p)))
    return a * (a - 1) / np.maximum(b, 1e-6)
def rod(x, y, z, a, b, ra, rb=None):
    """Round bar from a to b, tapering from radius ra to rb, with round ends."""
    a, b = np.array(a, float), np.array(b, float); u = b - a; p = (x - a[0], y - a[1], z - a[2])
    t = np.clip((p[0] * u[0] + p[1] * u[1] + p[2] * u[2]) / (u @ u), 0, 1); return np.sqrt(sum((p[i] - t * u[i]) ** 2 for i in range(3))) - (ra + ((ra if rb is None else rb) - ra) * t)
def disc(x, y, z, c, r, half, axis='z'):
    """Flat-ended cylinder: centre, radius, half length."""
    p = [x - c[0], y - c[1], z - c[2]]; k = p.pop('xyz'.index(axis)); return np.maximum(np.hypot(*p) - r, abs(k) - half)
def path(x, y, z, pts, radii):
    """Bent tube, spout, handle or limb through points; radii is a number or one per point."""
    P = np.array([(*p, r) for p, r in zip(pts, [radii] * len(pts) if np.isscalar(radii) else radii)], float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); out = []
    for i in range(1, len(P)):   # smooth curve through the points
        a, b, c, e = Q[i - 1:i + 3]
        for t in np.arange(0, 1, .2 if len(P) > 2 else 1): out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
    out = np.array(out + [P[-1]]); pts, radii, d = out[:, :3], out[:, 3], 1e9
    for i in range(len(pts) - 1): d = np.minimum(d, rod(x, y, z, pts[i], pts[i + 1], radii[i], radii[i + 1]))
    return d
def _curve(u, prof):
    p = np.array(prof, float); s = np.gradient(p[:, 1], p[:, 0]); i = np.clip(np.searchsorted(p[:, 0], u) - 1, 0, len(p) - 2)
    h = p[i + 1, 0] - p[i, 0]; t = np.clip((u - p[i, 0]) / h, 0, 1)
    return (2 * t ** 3 - 3 * t * t + 1) * p[i, 1] + (t ** 3 - 2 * t * t + t) * h * s[i] + (3 * t * t - 2 * t ** 3) * p[i + 1, 1] + (t ** 3 - t * t) * h * s[i + 1]
def below(u, v, prof):
    """Region under the smooth curve v = f(u) through prof=[(u, v), ...], e.g. below(y, z, side_profile). -below(...) is the region above."""
    f = _curve(u, prof); e = .01 * (prof[-1][0] - prof[0][0]); k = (_curve(u + e, prof) - _curve(u - e, prof)) / (2 * e); return (v - f) / np.sqrt(1 + k * k)
def width(u, v, prof):
    """Region |v| < f(u): a plan or front outline that changes along u, e.g. a boat hull or a waist."""
    return below(u, abs(v), prof)


# --- combining, r = fillet radius
def join(a, b, r=0.):
    if r <= 0: return np.minimum(a, b)
    return np.maximum(np.minimum(a, b), r) - np.hypot(np.maximum(r - a, 0), np.maximum(r - b, 0))
def both(a, b, r=0.): return -join(-a, -b, r)
def cut(a, b, r=0.): return -join(-a, b, r)
def hollow(d, wall):
    """The inside space of d; subtract it with cut(). Openings cut afterwards go through to it."""
    return d + wall
def groove(d, line, w, depth):
    """Panel seam: cuts a channel of width w and given depth where the field `line` is zero, e.g. line = slab(...) for a lid outline."""
    return cut(d, np.maximum(abs(line) - w / 2, -d - depth), w * .2)


def shell(name, field, lo, hi, step, material=None, parent=None, loc=(0, 0, 0)):
    """Mesh the zero surface of field(x, y, z) inside the box lo..hi (leave 2 steps of air on every side)."""
    ax = [np.arange(lo[i], hi[i] + step, step) for i in range(3)]; full = lambda *p: np.broadcast_to(field(*p), np.broadcast(*p).shape)
    G = np.stack([full(np.full((1, 1), x), ax[1][:, None], ax[2][None, :]) for x in ax[0]]); I = G < 0; n = np.array(G.shape)
    if not I.any(): raise ValueError(f'{name}: nothing inside the box')
    if any(I.take(e, a).any() for a in range(3) for e in (0, -1)): print(f'WARNING {name}: shape touches the box and is open there')
    cnt = sum(I[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k].astype('i1') for i in (0, 1) for j in (0, 1) for k in (0, 1))
    C = np.argwhere((cnt > 0) & (cnt < 8)); idx = np.full(n - 1, -1); idx[tuple(C.T)] = np.arange(len(C)); P = np.zeros((len(C), 3)); W = np.zeros(len(C))
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for u in (0, 1):
            for v in (0, 1):
                p = C.copy(); p[:, b] += u; p[:, c] += v; q = p.copy(); q[:, a] += 1; g, h = G[tuple(p.T)], G[tuple(q.T)]; m = (g < 0) != (h < 0)
                e = p[m].astype(float); e[:, a] += g[m] / (g[m] - h[m]); P[m] += e; W[m] += 1
    V = P / W[:, None] * step + np.array(lo); F = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; s = [slice(1, -1)] * 3; s[a] = slice(0, -1); t = list(s); t[a] = slice(1, None); g, h = I[tuple(s)], I[tuple(t)]
        for flip, mask in ((0, g & ~h), (1, ~g & h)):
            e = np.argwhere(mask); e[:, b] += 1; e[:, c] += 1; quad = []
            for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)): q = e.copy(); q[:, b] -= db; q[:, c] -= dc; quad.append(idx[tuple(q.T)])
            quad = np.stack(quad, 1); F.append(quad[:, ::-1] if flip else quad)
    F = np.concatenate(F); E = np.eye(3) * step * .1
    grad = lambda V: np.stack([full(*(V + e).T) - full(*(V - e).T) for e in E], 1) / (.2 * step)
    for _ in range(3): g = grad(V); V = V - .9 * np.clip(full(*V.T), -step / 2, step / 2)[:, None] * g / np.maximum((g * g).sum(1), .25)[:, None]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    g = grad(V); me.normals_split_custom_set_from_vertices((g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]).tolist())
    if material: me.materials.append(material)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.parent = parent; return o
