"""Things that are made of many separate pieces or of living shapes, as real geometry: masonry, paving, brick, house fronts, fire, steam, potted plants, a clothed person, a glazed cabin, a net heap.
A flat plane with a stone texture, a blank wall, a cone for a flame and an empty driver's seat are what makes a scene look cheap.
Needs outdoor.py and shell.py beside it: `from pieces import *`, or copy all three into the build script.
Surfaces are placed by origin, u (to the right) and v (up), seen from the front: wall facing -y: u=(1,0,0), v=(0,0,1); floor: u=(1,0,0), v=(0,1,0). 1 unit = 1 m."""
import bpy, math, random
import numpy as np
from mathutils import Vector
from outdoor import Nodes, _link
from shell import *


def piece_mat(name, tones=((.16, .14, .12), (.27, .245, .21), (.4, .36, .3)), rough=.8, grain=40., bump=.006, vary=1.):
    """Each separate piece gets its own shade from `tones` (keep them close: one quarry, one kiln), with soft blotches and fine grain."""
    m = bpy.data.materials.new(name); t = Nodes(m); r = t.geo('Random Per Island'); p = t.obj(); big = t.noise(p, grain * .12, 4); fine = t.noise(p, grain, 6)
    k = t.m('ADD', t.m('MULTIPLY', r, .75 * vary), t.m('MULTIPLY', big, .35)); c = t.ramp(k, *[(.12 + .76 * i / max(1, len(tones) - 1), q) for i, q in enumerate(tones)])
    c = t.mix(t.step(fine, .35, .7, .0, .35), c, tuple(q * .55 for q in tones[0])); t.out(t.pbr(c, rough, t.bump(t.m('ADD', fine, t.m('MULTIPLY', big, .6)), bump))); return m


def _clip(P, n, d):
    out = []
    for i in range(len(P)):
        a, b = P[i - 1], P[i]; x, y = a @ n - d, b @ n - d
        if (x <= 0) != (y <= 0): out.append(a + (b - a) * x / (x - y))
        if y <= 0: out.append(b)
    return out
def laid(name, w, h, size=(.28, .18), origin=(0, 0, 0), u=(1, 0, 0), v=(0, 0, 1), kind='field', depth=.045, gap=.012, holes=(), material=None, joint=None, seed=1):
    """Separate raised stones filling a w x h surface, over a mortar sheet. size = (length, height) of a typical piece.
    kind: 'field' irregular fitted stones (fireplace, dry wall, crazy paving); 'setts' rows of pillow-shaped cobbles; 'brick' flat coursed blocks, bricks, tiles or flagstones.
    holes = [(x0, y0, x1, y1), ...] in surface units stay open. Returns (pieces, mortar)."""
    R = random.Random(seed); O, U, V = Vector(origin), Vector(u).normalized(), Vector(v).normalized(); N = U.cross(V); cells = []; a, b = size
    if kind == 'field':
        nx, ny = max(1, round(w / a)), max(1, round(h / b)); a, b = w / nx, h / ny
        S = {(i, j): np.array([(i + .5 + (.25 if j % 2 else -.25) + R.uniform(-.33, .33)) * a, (j + .5 + R.uniform(-.33, .33)) * b]) for i in range(-1, nx + 1) for j in range(-1, ny + 1)}; q = np.array([1, a / b])
        for (i, j), s in S.items():
            P = [np.array(c, float) for c in ((0, 0), (w, 0), (w, h), (0, h))]
            for di in range(-2, 3):
                for dj in range(-2, 3):
                    o = S.get((i + di, j + dj))
                    if o is not None and (di or dj) and P: n = (o - s) * q * q; P = _clip(P, n, ((o + s) / 2) @ n)
            if len(P) > 2: cells.append(P)
    else:
        ny = max(1, round(h / b)); b = h / ny
        for j in range(ny):
            x = -R.uniform(0, 1) * a if kind == 'setts' else (-a / 2 if j % 2 else 0)
            while x < w - 1e-6:
                L = a * (R.uniform(.8, 1.2) if kind == 'setts' else 1); x0, x1 = max(x, 0), min(x + L, w); x += L
                if x1 - x0 > a * .15: cells.append([np.array(c) for c in ((x0, j * b), (x1, j * b), (x1, (j + 1) * b), (x0, (j + 1) * b))])
    vs, fs = [], []; soft = {'field': 2, 'setts': 3, 'brick': 1}[kind]; prof = {'field': ((0, 0), (0, .55), (.1, .86), (.3, 1)), 'setts': ((0, 0), (.03, .5), (.16, .82), (.42, 1)), 'brick': ((0, 0), (0, .85), (.05, 1))}[kind]
    for P in cells:
        parts = [P]
        for x0, y0, x1, y1 in holes:   # keep what lies outside the opening
            new = []
            for q in parts:
                lo, hi = np.min(q, 0), np.max(q, 0)
                if hi[0] <= x0 or lo[0] >= x1 or hi[1] <= y0 or lo[1] >= y1: new.append(q); continue
                for n, d in (((1, 0), x0), ((-1, 0), -x1), ((0, 1), y0), ((0, -1), -y1)):
                    k = _clip(q, np.array(n, float), d) if len(q) > 2 else []
                    if len(k) > 2: new.append(k)
                    q = _clip(q, -np.array(n, float), -d) if len(q) > 2 else []
            parts = new
        for q in parts:
            c = sum(q) / len(q); ext = np.ptp(np.array(q), 0)
            if min(ext) < 3 * gap: continue
            q = [p for i, p in enumerate(q) if np.linalg.norm(p - q[i - 1]) > 1e-5]
            f = lambda t: [z for i in range(len(t)) for z in (t[i] * .78 + t[(i + 1) % len(t)] * .22, t[i] * .22 + t[(i + 1) % len(t)] * .78)]
            if kind == 'brick': q = [z for i in range(len(q)) for e in [min(.2, .006 / max(1e-6, np.linalg.norm(q[(i + 1) % len(q)] - q[i])))] for z in (q[i] * (1 - e) + q[(i + 1) % len(q)] * e, q[i] * e + q[(i + 1) % len(q)] * (1 - e))]
            else:
                for _ in range(soft): q = f(q)
            q = [c + (p - c) * np.maximum(.3, 1 - gap / np.maximum(ext / 2, 1e-6)) for p in q]; m = len(q); D = depth * R.uniform(.72, 1.12) if kind == 'field' else depth * R.uniform(.92, 1.04); tilt = [R.uniform(-.1, .1) * (kind == 'field') for _ in range(2)]; base = len(vs)
            for ins, z in prof:
                for p in q: e = c + (p - c) * (1 - ins); k = (e - c); vs.append(O + U * e[0] + V * e[1] + N * (z * D * (1 + tilt[0] * k[0] / ext[0] * 2 + tilt[1] * k[1] / ext[1] * 2)))
            vs.append(O + U * c[0] + V * c[1] + N * D * (1.06 if kind != 'brick' else 1))
            for r in range(len(prof) - 1): fs += [(base + r * m + i, base + r * m + (i + 1) % m, base + (r + 1) * m + (i + 1) % m, base + (r + 1) * m + i) for i in range(m)]
            fs += [(base + (len(prof) - 1) * m + i, base + (len(prof) - 1) * m + (i + 1) % m, base + len(prof) * m) for i in range(m)]
    o = _link(name, vs, fs, material or piece_mat(name + ' stone')); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.data.set_sharp_from_angle(angle=math.radians(50))
    mv, mf = _sheet(w, h, holes, O, U, V, N, depth * .25); return o, _link(name + ' mortar', mv, mf, joint or piece_mat(name + ' joint', ((.1, .088, .074), (.17, .15, .125)), .95))


def _sheet(w, h, holes, O, U, V, N, z, reveal=0.):
    xs = sorted({0, w, *[min(max(k, 0), w) for q in holes for k in (q[0], q[2])]}); ys = sorted({0, h, *[min(max(k, 0), h) for q in holes for k in (q[1], q[3])]}); vs, fs = [], []; P = lambda x, y, d=0.: O + U * x + V * y + N * (z - d)
    def quad(*p): fs.append(tuple(range(len(vs), len(vs) + 4))); vs.extend(p)
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            if not any(q[0] < (a + b) / 2 < q[2] and q[1] < (c + d) / 2 < q[3] for q in holes): quad(P(a, c), P(b, c), P(b, d), P(a, d))
    for a, c, b, d in holes if reveal else (): quad(P(a, c), P(a, d), P(a, d, reveal), P(a, c, reveal)); quad(P(b, d), P(b, c), P(b, c, reveal), P(b, d, reveal)); quad(P(a, d), P(b, d), P(b, d, reveal), P(a, d, reveal)); quad(P(b, c), P(a, c), P(a, c, reveal), P(b, c, reveal))
    return vs, fs


def _boxes(name, items, O, U, V, N, material, bevel=.006):
    vs, fs = [], []
    for x0, y0, z0, x1, y1, z1 in items:
        b = len(vs); vs += [O + U * x + V * y + N * z for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; fs += [tuple(b + i for i in q) for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    o = _link(name, vs, fs, material); m = o.modifiers.new('bevel', 'BEVEL'); m.width = bevel; m.segments = 2; return o
def _plain(name, c, rough=.7, metal=0., grain=0.):
    m = bpy.data.materials.new(name); t = Nodes(m); q = t.obj(); n = t.noise(q, grain or 30, 5); t.out(t.pbr(t.mix(t.step(n, .3, .75, 0, .4), c, tuple(k * .6 for k in c)), rough, t.bump(n, .003), metal)); return m


def front(name, w, h, origin=(0, 0, 0), u=(1, 0, 0), v=(0, 0, 1), windows=(), doors=(), wall=(.62, .42, .26), trim=(.55, .5, .42), wood=(.05, .13, .09), shutters=True, reveal=.18, plinth=.5, glow=0.):
    """House front with real recessed openings: frames, glazing bars, sill, lintel, louvred shutters, panelled door with step and handle, plinth and cornice.
    windows / doors = [(centre x, bottom, width, height), ...]. glow > 0 lights the windows from inside. Returns the created objects."""
    O, U, V = Vector(origin), Vector(u).normalized(), Vector(v).normalized(); N = U.cross(V); H = [(x - a / 2, y, x + a / 2, y + b) for x, y, a, b in [*windows, *doors]]; out = []
    m = bpy.data.materials.new(name + ' plaster'); t = Nodes(m); q = t.obj(); big, mid, fine = t.noise(q, .7, 5), t.noise(q, 3.5, 6), t.noise(q, 60, 4); z = t.xyz(t.pos())[2]
    c = t.mix(t.step(big, .35, .7, 0, .5), wall, tuple(min(1, k * 1.35) for k in wall)); c = t.mix(t.step(mid, .55, .8, 0, .45), c, tuple(k * .6 for k in wall)); c = t.mix(t.m('MULTIPLY', t.step(z, 1.1, 0), .45), c, tuple(k * .45 for k in wall)); t.out(t.pbr(c, .92, t.bump(t.m('ADD', mid, t.m('MULTIPLY', fine, .3)), .012)))
    out.append(_link(name + ' wall', *_sheet(w, h, H, O, U, V, N, 0, reveal), m)); T, W, G, I = _plain(name + ' trim', trim, .85), _plain(name + ' wood', wood, .55), _plain(name + ' glass', (.03, .04, .05), .06), _plain(name + ' iron', (.03, .03, .03), .45, .8)
    if glow:
        m = bpy.data.materials.new(name + ' lit'); t = Nodes(m); e = t.n('Emission'); t.set(e.inputs[0], (1, .62, .27)); e.inputs[1].default_value = glow; t.out(e.outputs[0]); G = m
    tr, wd, gl, ir = [], [], [], []; r = reveal
    for x0, y0, x1, y1 in H[:len(windows)]:
        gl.append((x0, y0, -r - .01, x1, y1, -r + .005)); f = .055; b = .02; xm, n = (x0 + x1) / 2, max(2, round((y1 - y0) / .42))
        wd += [(x0, y0, -r, x0 + f, y1, -r + .06), (x1 - f, y0, -r, x1, y1, -r + .06), (x0 + f - .005, y0, -r, x1 - f + .005, y0 + f, -r + .056), (x0 + f - .005, y1 - f, -r, x1 - f + .005, y1, -r + .056), (xm - .035, y0, -r, xm + .035, y1, -r + .065)] + [(x0, y0 + (y1 - y0) * k / n - b / 2, -r, x1, y0 + (y1 - y0) * k / n + b / 2, -r + .045) for k in range(1, n)]
        tr += [(x0 - .1, y0 - .08, -r + .06, x1 + .1, y0, .09), (x0 - .09, y1, 0, x1 + .09, y1 + .13, .035), (x0 - .09, y0, 0, x0, y1, .025), (x1, y0, 0, x1 + .09, y1, .025)]
        if shutters:
            s = (x1 - x0) / 2
            for a in (x0 - s - .09, x1 + .09):
                wd += [(a, y0, .03, a + .06, y1, .07), (a + s - .06, y0, .03, a + s, y1, .07), (a + .055, y0, .03, a + s - .055, y0 + .07, .066), (a + .055, y1 - .07, .03, a + s - .055, y1, .066), (a + .055, (y0 + y1) / 2 - .03, .03, a + s - .055, (y0 + y1) / 2 + .03, .066)] + [(a + .05, y, .035, a + s - .05, y + .034, .06) for y in np.arange(y0 + .08, y1 - .1, .05)]
                ir += [(a + s / 2 - .05, y, .068, a + s / 2 + .05, y + .02, .078) for y in (y0 + .2, y1 - .22)]
    for x0, y0, x1, y1 in H[len(windows):]:
        xm, k = (x0 + x1) / 2, .07; wd += [(x0, y0, -r, x1, y1, -r + .03)] + [(a + .06, y0 + (y1 - y0) * p + .04, -r + .03, a + (x1 - x0) / 2 - .06, y0 + (y1 - y0) * q2 - .04, -r + .055) for a in (x0, xm) for p, q2 in ((.03, .3), (.3, .68), (.68, .97))] + [(xm - .012, y0, -r + .03, xm + .012, y1, -r + .045)]
        tr += [(x0 - .14, y0, 0, x0, y1, .05), (x1, y0, 0, x1 + .14, y1, .05), (x0 - .18, y1, 0, x1 + .18, y1 + .18, .08), (x0 - .12, y0 - .02, -r, x1 + .12, y0 + .07, .25)]; ir += [(xm + .05, y0 + 1., -r + .05, xm + .08, y0 + 1.16, -r + .1), (xm - .1, y0 + 1.3, -r + .05, xm - .04, y0 + 1.36, -r + .09)]
    xs = sorted([0, w] + [k for q in H[len(windows):] for k in (q[0] - .14, q[2] + .14)])
    if plinth: tr += [(a, 0, 0, b, plinth, .04) for a, b in zip(xs[::2], xs[1::2]) if b - a > .02]
    tr += [(0, h - .1, 0, w, h, .16), (0, h - .2, 0, w, h - .1, .09)]
    return out + [_boxes(f'{name} {k}', i, O, U, V, N, mm) for k, i, mm in (('stone trim', tr, T), ('joinery', wd, W), ('glass', gl, G), ('ironwork', ir, I)) if i]


def potted(name='Plant', loc=(0, 0, 0), size=.9, leaf=.07, flowers=None, pot=(.42, .16, .075), seed=1):
    """Terracotta pot with soil, stems and several hundred folded leaves; flowers = a colour or None. size = total height."""
    R = np.random.default_rng(seed); h = size * .36; r = size * .19; k = np.arange(28) / 28 * 2 * math.pi; prof = ((.0, 0), (.68, 0), (.92, .8), (1.06, .8), (1.09, 1), (.95, 1), (.9, .88), (0, .88)); L = Vector(loc)
    vs = [L + Vector((r * a * math.cos(q), r * a * math.sin(q), h * z)) for a, z in prof for q in k]; o = [_link(name + ' pot', vs, [(28 * i + j, 28 * i + (j + 1) % 28, 28 * i + 28 + (j + 1) % 28, 28 * i + 28 + j) for i in range(len(prof) - 1) for j in range(28)], _plain(name + ' clay', pot, .85))]
    o[0].data.polygons.foreach_set('use_smooth', [True] * len(o[0].data.polygons)); o[0].data.set_sharp_from_angle(angle=.7)
    c = np.array([0, 0, h + (size - h) * .52]); rad = np.array([r * 1.55, r * 1.55, (size - h) * .55]); sv, sf = [], []
    for _ in range(9):
        q = R.normal(size=3); q /= np.linalg.norm(q); e = c + q * rad * .7; a = np.array([*(R.uniform(-.3, .3, 2) * r), h * .85]); b = len(sv); d = size * .006
        sv += [a + (d, 0, 0), a + (-d, d, 0), a + (-d, -d, 0), e + (d * .4, 0, 0), e + (-d * .4, d * .4, 0), e + (-d * .4, -d * .4, 0)]; sf += [(b + i, b + (i + 1) % 3, b + 3 + (i + 1) % 3, b + 3 + i) for i in range(3)]
    o.append(_link(name + ' stems', [L + Vector(p) for p in sv], sf, _plain(name + ' stem', (.09, .07, .03))))
    def cloud(tag, n, s, tones, grow):
        p = R.normal(size=(n, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; p = c + p * rad * grow * R.uniform(.35, 1, (n, 1)) ** .6; lump = np.sin(p @ R.normal(size=3) / size * 9) * .06 * size; p[:, 2] += lump; p[:, 2] = np.maximum(p[:, 2], h * .95)
        d = p - c + R.normal(size=(n, 3)) * r * .8 + (0, 0, r * .4); d /= np.linalg.norm(d, axis=1)[:, None]; e = np.cross(d, R.normal(size=(n, 3))); e /= np.linalg.norm(e, axis=1)[:, None]; q = np.cross(d, e); l = s * R.uniform(.6, 1.3, (n, 1))
        v = np.stack([p, p + d * l * .5 + e * l * .3 + q * l * .1, p + d * l - q * l * .12, p + d * l * .5 - e * l * .3 + q * l * .1], 1).reshape(-1, 3) + np.array(loc); o.append(_link(f'{name} {tag}', v.tolist(), [f for i in range(0, 4 * n, 4) for f in ((i, i + 1, i + 2), (i, i + 2, i + 3))], piece_mat(f'{name} {tag}', tones, .5, 20, .001)))
    cloud('leaves', 520, leaf, ((.025, .07, .012), (.06, .14, .025), (.13, .22, .05)), 1.)
    if flowers: cloud('flowers', 110, leaf * .75, (tuple(k * .7 for k in flowers), flowers), 1.08)
    return o


def flames(name='Fire', loc=(0, 0, 0), width=.6, height=.6, depth=.25, face=(0, -1, 0), sheets=4, fps=24, speed=1., strength=1.7, seed=1):
    """Animated log fire: torn tongues that rise, split and vanish, on a few sheets turned to `face` (towards the camera). Place it on glowing logs, add a warm area light
    in front whose energy flickers by about 15 percent, and keep the exposure low enough that the tongues stay orange, not white. Transparent bounces must exceed the sheets."""
    F = Vector((face[0], face[1], 0)).normalized(); S = Vector((-F.y, F.x, 0)); out = []; R = random.Random(seed); s = bpy.context.scene; s.cycles.transparent_max_bounces = max(16, s.cycles.transparent_max_bounces)
    for i in range(sheets):
        k = 1 - .16 * i * R.uniform(.6, 1.2); w, h = width * (1 - .1 * i) / 2, height * k; c = Vector(loc) + F * depth * ((i + .5) / sheets - .5) + S * width * R.uniform(-.08, .08)
        o = _link(f'{name} sheet {i}', [c - S * w, c + S * w, c + S * w + Vector((0, 0, h)), c - S * w + Vector((0, 0, h))], [(0, 1, 2, 3)], None); uv = o.data.uv_layers.new()
        for l, p in zip(uv.data, ((-1, 0), (1, 0), (1, 1), (-1, 1))): l.uv = p
        m = bpy.data.materials.new(f'{name} {i}'); t = Nodes(m); x, y, _ = t.xyz(t.n('UVMap').outputs[0]); o.data.materials.append(m); o.visible_shadow = False
        n = t.n('Value').outputs[0]; dr = n.driver_add('default_value').driver; dr.expression = f'frame/{fps}*{speed}'; tm = n; a = width / .6
        def field(sx, sy, v, off, det, warp): return t.noise(t.vec(t.m('ADD', t.m('MULTIPLY', x, sx * a), off + 7 * i + seed), t.m('SUBTRACT', t.m('MULTIPLY', y, sy), t.m('MULTIPLY', tm, v)), t.m('MULTIPLY', tm, .35)), 1, det, .55, warp)
        sway = t.m('MULTIPLY', t.m('SUBTRACT', field(.9, 1.3, 1.5, 0, 2, 0), .5), t.m('MULTIPLY', y, 1.5)); xs = t.m('ADD', x, sway); keep = x; x = xs
        tongues = field(2.6, .75, 1.15, 20, 2, .3); tear = field(4.6, 2.3, 2.5, 40, 5, .8); x = keep
        side = t.m('SUBTRACT', 1, t.m('POWER', t.m('ABSOLUTE', xs), 2.4)); top = t.m('SUBTRACT', t.m('MULTIPLY', side, t.m('ADD', .12, t.m('MULTIPLY', t.step(tongues, .32, .68), .95))), y)   # how far below the local flame tip
        q = t.m('ADD', top, t.m('MULTIPLY', t.m('SUBTRACT', tear, .5), t.m('ADD', .35, t.m('MULTIPLY', y, 1.1)))); body = t.m('MULTIPLY', t.step(q, .0, .2), t.step(y, 0, .06)); hole = t.step(tear, .3, .52, .25, 1)
        col = t.ramp(t.m('ADD', t.m('MULTIPLY', q, 1.15), t.m('MULTIPLY', t.m('SUBTRACT', tear, .5), .5)), (.02, (.55, .09, 0)), (.25, (1, .3, .002)), (.6, (1, .5, .012)), (1., (1, .74, .1)))
        e = t.n('Emission'); t.set(e.inputs[0], col); e.inputs[1].default_value = strength; mx = t.n('MixShader'); t.set(mx.inputs[0], t.m('MULTIPLY', t.m('MULTIPLY', body, hole), .8)); t.t.links.new(t.n('BsdfTransparent').outputs[0], mx.inputs[1]); t.t.links.new(e.outputs[0], mx.inputs[2]); t.out(mx.outputs[0]); out.append(o)
    return out


def steam(name='Steam', loc=(0, 0, 0), width=.5, height=1., face=(0, -1, 0), sheets=3, fps=24, speed=.45, strength=.5, warm=(1, .72, .45), cool=(.45, .52, .66), seed=1):
    """Steam or thin smoke as torn veils that rise, sway, spread and thin out, on a few sheets turned to `face` (towards the camera). One call per hot spot (each pan, spout or vent), with different
    width, height and seed; add one large, faint one (strength .15) above all. warm = colour near the source, cool = above. Puffs made of spheres or tubes read as cotton or rings."""
    F = Vector((face[0], face[1], 0)).normalized(); S = Vector((-F.y, F.x, 0)); out = []; R = random.Random(seed); s = bpy.context.scene; s.cycles.transparent_max_bounces = max(24, s.cycles.transparent_max_bounces)
    for i in range(sheets):
        w, h = width * R.uniform(.75, 1.05), height * R.uniform(.7, 1.); c = Vector(loc) + F * width * .22 * (i - (sheets - 1) / 2) + S * width * R.uniform(-.18, .18)
        o = _link(f'{name} veil {i}', [c - S * w, c + S * w, c + S * w + Vector((0, 0, h)), c - S * w + Vector((0, 0, h))], [(0, 1, 2, 3)], None); uv = o.data.uv_layers.new()
        for l, p in zip(uv.data, ((-1, 0), (1, 0), (1, 1), (-1, 1))): l.uv = p
        m = bpy.data.materials.new(f'{name} {i}'); t = Nodes(m); x, y, _ = t.xyz(t.n('UVMap').outputs[0]); o.data.materials.append(m); o.visible_shadow = False
        tm = t.n('Value').outputs[0]; tm.driver_add('default_value').driver.expression = f'frame/{fps}*{speed}'; X = t.m('MULTIPLY', x, w); up = t.m('SUBTRACT', t.m('MULTIPLY', y, h), tm); q = 1 / max(width, .05); off = 11 * i + 3.7 * seed; slow = t.m('MULTIPLY', tm, .5)
        def field(px, sx, sy, det, warp=0.): return t.noise(t.vec(t.m('ADD', t.m('MULTIPLY', px, sx * q), off), t.m('MULTIPLY', up, sy * q), slow), 1, det, .56, warp)
        sway = t.m('ADD', t.m('MULTIPLY', t.m('SUBTRACT', field(X, .35, .8, 2), .5), 1.7), t.m('MULTIPLY', t.m('SUBTRACT', field(X, 1.6, 2., 2), .5), .55)); Xs = t.m('ADD', X, t.m('MULTIPLY', sway, t.m('MULTIPLY', t.m('POWER', y, .8), w)))
        half = t.m('MULTIPLY', t.m('ADD', .2, t.m('MULTIPLY', y, .42)), w); body = t.step(t.m('DIVIDE', t.m('ABSOLUTE', Xs), half), 1., .0); rim = t.step(t.m('ABSOLUTE', x), 1., .75)
        wisps = t.m('POWER', t.step(field(Xs, 2.4, 1.15, 6, .5), .36, .68), 1.3); fade = t.m('MULTIPLY', t.step(y, 0, .1), t.m('POWER', t.m('SUBTRACT', 1, y, True), 1.1))
        a = t.m('MULTIPLY', t.m('MULTIPLY', t.m('MULTIPLY', body, rim), t.m('MULTIPLY', wisps, fade)), strength * 1.6, True)
        e = t.n('Emission'); t.set(e.inputs[0], t.mix(t.step(y, .05, .6), warm, cool)); e.inputs[1].default_value = .8; mx = t.n('MixShader'); t.set(mx.inputs[0], a); t.t.links.new(t.n('BsdfTransparent').outputs[0], mx.inputs[1]); t.t.links.new(e.outputs[0], mx.inputs[2]); t.out(mx.outputs[0]); out.append(o)
    return out


def person(name, joints, height=1.72, top=(.22, .1, .05), legs=(.05, .07, .12), skin=(.62, .38, .26), shoes=(.05, .03, .02), hair=(.05, .03, .02), hat=None, scarf=None, step=.011, parent=None):
    """Clothed adult in any pose, each garment one skin with folds; for a rider, driver, worker or passer-by at some distance, not for a portrait.
    joints: dict with 'hip', 'chest', 'head' (centres), and per side L/R: 'shoulderL','elbowL','handL','kneeL','footL' (+R). Take hands and feet from the grips, pedals or floor they rest on.
    'front' = direction the person faces (default -y). hat = colour of a helmet or cap. Returns one parent-able list of objects."""
    J = {k: np.array(p, float) for k, p in joints.items()}; s = height / 1.72; f = J.pop('front', np.array([0, -1., 0])); f = f / np.linalg.norm(f); out = []; up = J['chest'] - J['hip']; up /= np.linalg.norm(up); side = np.cross(f, (0, 0, 1)); side /= np.linalg.norm(side)
    def build(tag, field, pts, pad, c, rough=.85, st=step, fold=0.):
        P = np.array(pts); lo, hi = P.min(0) - pad * s, P.max(0) + pad * s; m = bpy.data.materials.new(f'{name} {tag}'); t = Nodes(m); q = t.obj(); n = t.noise(q, 14, 4, .6, .6); w = t.noise(q, 260, 2); t.out(t.pbr(t.mix(t.step(n, .35, .7, 0, .4), c, tuple(k * .55 for k in c)), rough, t.bump(t.m('ADD', t.m('MULTIPLY', n, fold), t.m('MULTIPLY', w, .08)), .02) if fold else None))
        g = (lambda x, y, z: field(x, y, z) + fold * .006 * s * np.sin(38 / s * z + 14 / s * x + 9 / s * y) * np.sin(21 / s * (x - y))) if fold else field; out.append(shell(f'{name} {tag}', g, lo, hi, st * s, m, parent))
    H, C, D = J['hip'], J['chest'], J['head']; neck = C + up * .17 * s
    leg = lambda x, y, z: join(*[path(x, y, z, [H + side * k * .085 * s, J['knee' + a], J['foot' + a] + (0, 0, .09 * s)], [.098 * s, .068 * s, .05 * s]) for a, k in _sides(J, H, side)], .04 * s)
    build('trousers', lambda x, y, z: join(leg(x, y, z), egg(x, y, z, H, (.165 * s, .165 * s, .13 * s)), .06 * s), [H] + [J[k + a] for k in ('knee', 'foot') for a in 'LR'], .24, legs, fold=1.)
    def coat(x, y, z):
        d = path(x, y, z, [H + up * .02 * s, (H + C) / 2, C, C + up * .1 * s], [.15 * s, .145 * s, .165 * s, .1 * s]); d = join(d, rod(x, y, z, J['shoulderL'], J['shoulderR'], .075 * s), .07 * s)
        for a in 'LR': d = join(d, path(x, y, z, [J['shoulder' + a], J['elbow' + a], J['elbow' + a] * .12 + J['hand' + a] * .88], [.07 * s, .055 * s, .043 * s]), .035 * s)
        return join(d, rod(x, y, z, C + up * .1 * s, neck + up * .02 * s, .078 * s, .066 * s), .03 * s)
    build('jacket', coat, [H, C, neck] + [J[k + a] for k in ('shoulder', 'elbow', 'hand') for a in 'LR'], .24, top, .7, fold=1.)
    def face(x, y, z):
        r = (abs(f) * .1 + abs(side) * .078 + np.array([0, 0, .118])) * s; d = join(egg(x, y, z, D, r), rod(x, y, z, neck - up * .04 * s, D - (0, 0, .05 * s), .052 * s), .03 * s); q = D + f * .092 * s
        d = join(d, egg(x, y, z, q - (0, 0, .022 * s), (.014 * s, .014 * s, .022 * s)), .012 * s); d = join(d, egg(x, y, z, D + f * .062 * s - (0, 0, .078 * s), (.034 * s, .034 * s, .03 * s)), .03 * s)
        for k in (-1, 1): d = cut(d, egg(x, y, z, q + side * k * .032 * s + (0, 0, .012 * s), (.017 * s, .017 * s, .011 * s)), .012 * s); d = join(d, egg(x, y, z, D + side * k * .08 * s - (0, 0, .01 * s), (.014 * s, .014 * s, .03 * s)), .008 * s)
        return d
    build('head', face, [D, neck], .17, skin, .55, step * .55)
    r = (abs(f) * .112 + abs(side) * .092 + np.array([0, 0, .125])) * s; cap = lambda g: lambda x, y, z: cut(egg(x, y, z, D - f * .008 * s + (0, 0, .012 * s), r * g), slab(x, y, z, D + f * .1 * s - (0, 0, .09 * s), abs(f) * .085 * s + abs(side) * .2 * s + np.array([0, 0, .115 * s]), .03 * s), .012 * s)
    build('hair', cap(1.), [D], .2, hair, .6, step * .6)
    if hat: build('hat', lambda x, y, z: join(both(egg(x, y, z, D + (0, 0, .03 * s), r * 1.17), -(z - D[2] - .035 * s), .01 * s), both(egg(x, y, z, D + f * .1 * s + (0, 0, .045 * s), (.085 * s, .085 * s, .02 * s)), -(z - D[2] - .036 * s)), .01 * s), [D], .24, hat, .25, step * .7)
    for a in 'LR':
        h, e = J['hand' + a], J['elbow' + a]; d = (h - e) / np.linalg.norm(h - e); build('hand' + a, lambda x, y, z: join(rod(x, y, z, h - d * .06 * s, h, .027 * s, .034 * s), rod(x, y, z, h, h + d * .045 * s - np.array([0, 0, .018 * s]), .03 * s, .02 * s), .02 * s), [h], .12, skin, .55, step * .6)
        q = J['foot' + a]; build('shoe' + a, lambda x, y, z: cut(join(path(x, y, z, [q - f * .06 * s + (0, 0, .05 * s), q + f * .05 * s + (0, 0, .045 * s), q + f * .14 * s + (0, 0, .034 * s)], [.05 * s, .046 * s, .036 * s]), rod(x, y, z, q - f * .04 * s + (0, 0, .05 * s), q - f * .03 * s + (0, 0, .13 * s), .05 * s, .05 * s), .03 * s), z - q[2] - .0 * s), [q], .24, shoes, .4, step * .7)
    if scarf: build('scarf', lambda x, y, z: join(path(x, y, z, [neck + (side * math.cos(k) + f * math.sin(k)) * .085 * s + up * .025 * s for k in np.linspace(0, 2 * math.pi, 9)], .036 * s), path(x, y, z, [neck - f * .07 * s, neck - f * .22 * s + (0, 0, .03 * s), neck - f * .4 * s + side * .05 * s], [.034 * s, .03 * s, .02 * s]), .02 * s), [neck, neck - f * .45 * s], .13, scarf, .9, step * .8, 1.)
    return out
def _sides(J, H, side): return [(a, 1 if (J['knee' + a] - H) @ side > 0 or (abs((J['knee' + a] - H) @ side) < 1e-6 and a == 'L') else -1) for a in 'LR']


def _lines(name, runs, radius, material, res=2):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = radius; c.bevel_resolution = res; c.materials.append(material)
    for pts, closed in runs:
        s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = closed; s.points.foreach_set('co', [k for p in pts for k in (*p, 1)])
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o


def cabin(name, w, d, h, windows, loc=(0, 0, 0), wall=None, lining=(.42, .33, .22), rubber=(.012, .012, .012), glass=.12, thick=.05, corner=.05, parent=None):
    """Hollow cab, booth, wheelhouse or lantern: walls with thickness, windows cut through, rubber gasket with rounded corners, clear glass, lined inside, with floor and ceiling.
    So one looks through it instead of at dark plates. w along x, d along y, stands on z = loc[2]. Put a seat, wheel or lamp inside and your own roof on top.
    windows = {'front': [(centre, bottom, width, height), ...], 'back': ..., 'left': ..., 'right': ...}; front faces -y, left faces -x, centre measured from the middle of that wall.
    glass: how much the panes are tinted. Returns the parent object."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root); L = _plain(name + ' lining', lining, .6); R = _plain(name + ' rubber', rubber, .55); wall = wall or _plain(name + ' wall', (.75, .74, .7), .5)
    G = bpy.data.materials.new(name + ' glass'); t = Nodes(G); a = t.n('BsdfTransparent'); a.inputs[0].default_value = (1 - glass,) * 3 + (1,); b = t.n('BsdfGlossy'); b.inputs['Roughness'].default_value = .02
    f = t.n('Fresnel'); f.inputs[0].default_value = 1.45; mx = t.n('MixShader'); t.set(mx.inputs[0], f.outputs[0]); t.t.links.new(a.outputs[0], mx.inputs[1]); t.t.links.new(b.outputs[0], mx.inputs[2]); t.out(mx.outputs[0])
    new = []; Z = Vector((0, 0, 1)); o = Vector((0, 0, 0)); panes, seals = [], []
    for side, U, W, c in (('front', Vector((1, 0, 0)), w, Vector((-w / 2, -d / 2, 0))), ('back', Vector((-1, 0, 0)), w, Vector((w / 2, d / 2, 0))), ('left', Vector((0, -1, 0)), d, Vector((-w / 2, d / 2, 0))), ('right', Vector((0, 1, 0)), d, Vector((w / 2, -d / 2, 0)))):
        N = U.cross(Z); H = [(W / 2 + x - a / 2, y, W / 2 + x + a / 2, y + b) for x, y, a, b in windows.get(side, ())]
        new.append(_link(f'{name} {side}', *_sheet(W, h, H, c, U, Z, N, 0, thick), wall)); vs, fs = _sheet(W, h, H, c, U, Z, N, -thick); new.append(_link(f'{name} {side} lining', vs, [q[::-1] for q in fs], L))
        for x0, y0, x1, y1 in H:
            P = lambda x, y, z: c + U * x + Z * y + N * z; ring = [(px + corner * math.cos(math.radians(g)), py + corner * math.sin(math.radians(g))) for px, py, s in ((x1 - corner, y1 - corner, 0), (x0 + corner, y1 - corner, 90), (x0 + corner, y0 + corner, 180), (x1 - corner, y0 + corner, 270)) for g in range(s, s + 91, 15)]
            seals.append(([P(x, y, .004) for x, y in ring], True)); panes.append([P(x, y, -thick * .5) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
    if panes: q = _link(name + ' glass', [p for k in panes for p in k], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(panes))], G); q.visible_shadow = False; new += [q, _lines(name + ' gasket', seals, max(.012, corner * .34), R)]
    for k, z in (('floor', thick), ('ceiling', h - .01)): new.append(_link(f'{name} {k}', [Vector((x, y, z)) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))], [(0, 1, 2, 3)], L))
    new.append(_lines(name + ' corner', [([Vector((x, y, 0)), Vector((x, y, h))], False) for x in (-w / 2, w / 2) for y in (-d / 2, d / 2)], .022, wall, 4))
    for q in new: q.parent = root
    root.location = loc; root.parent = parent; return root


def net_heap(name='Net', loc=(0, 0, 0), size=(.9, .7, .45), color=(.03, .2, .13), mesh=.045, floats=8, float_color=(.75, .22, .04), seed=1, parent=None):
    """Heap of fishing net: thin knotted twine in folds over a dark core, with a rope and floats. Loops of thick tube read as a garden hose."""
    rng = random.Random(seed); rx, ry, h = size[0] / 2, size[1] / 2, size[2]; root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    sd = Vector((seed * 3.7, seed * 1.3, 0)); from mathutils import noise as nz
    def P(x, y, up=0.):
        q = Vector((x * 2.2, y * 2.2, 0)) + sd; r = min(1, math.hypot(x, y)); g = nz.noise(q * 1.1) + .5 * nz.noise(q * 2.6); fold = abs(math.sin(5 * g + 3 * x)) ** .7
        s = 1 + .16 * nz.noise(Vector((math.atan2(y, x) * 1.4, 0, 5)) + sd); return Vector((x * rx * s, y * ry * s, h * (.5 + .5 * math.cos(math.pi * r)) ** .8 * (.6 + .4 * fold) + .012 + up))
    n = 46; vs = [P(-1 + 2 * i / n, -1 + 2 * j / n, -.02) if math.hypot(-1 + 2 * i / n, -1 + 2 * j / n) <= 1.02 else None for i in range(n + 1) for j in range(n + 1)]; ids = {k: m for m, k in enumerate(k for k, p in enumerate(vs) if p)}; fs = []
    for i in range(n):
        for j in range(n):
            q = [i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1]
            if all(k in ids for k in q): fs.append(tuple(ids[k] for k in q))
    core = _link(name + ' core', [p for p in vs if p], fs, _plain(name + ' shade', tuple(k * .3 for k in color), .95)); twine = _plain(name + ' twine', color, .75); runs = []
    for layer in range(3):
        a0 = rng.uniform(0, 3); st = mesh / max(rx, ry)
        for a in (a0, a0 + 1.25):
            ux, uy = math.cos(a), math.sin(a)
            for k in range(int(-1 / st), int(1 / st) + 1):
                o = k * st + rng.uniform(-.1, .1) * st; run = []
                for i in range(61):
                    s = -1 + i / 30; w = .1 * nz.noise(Vector((s * 2, o * 2, layer * 7)) + sd); x, y = ux * s - uy * (o + w), uy * s + ux * (o + w)
                    if math.hypot(x, y) < 1: run.append(P(x, y, .004 + layer * .007))
                    elif len(run) > 1: runs.append((run, False)); run = []
                if len(run) > 1: runs.append((run, False))
    new = [core, _lines(name + ' twine', runs, .0032, twine, 0)]; rope = [P(.8 * math.cos(k * .07) * (1 - k * .003), .8 * math.sin(k * .07) * (1 - k * .003), .028) for k in range(170)]; new.append(_lines(name + ' rope', [(rope, False)], .009, _plain(name + ' rope', (.5, .42, .28), .8)))
    F = _plain(name + ' float', float_color, .4)
    for k in range(floats):
        p = rope[int(165 * k / max(1, floats))]; bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=.042, location=p + Vector((0, 0, .03))); o = bpy.context.object; o.name = f'{name} float'; o.scale = (1, 1, 1.45); o.rotation_euler = (1.4, 0, rng.uniform(0, 6)); o.data.materials.append(F); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); new.append(o)
    for q in new: q.parent = root
    root.location = loc; root.parent = parent; return root
