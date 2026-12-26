"""Printed and engraved faces drawn at print resolution, then put on the model: dials, lids, coins, badges, shop signs, menus, labels, control panels, book covers.
Letters and ornament built from text objects and thin curves look like stickers; a drawn plate has hundreds of fine marks, one common depth, and dirt in the cuts.
Needs outdoor.py beside it and PIL in Blender's python: `from plate import *`. Coordinates run from -1 to 1 (x right, y up); widths are in the same unit.
    p = Plate(); p.rosette(.3, .8); p.ring(.86, .012); p.arc_text('TEMPUS FUGIT', .72, .09, 'Didot'); p.save('lid.png')      # look at the PNG first
    plate_disc('Lid art', 2.4, p.engraved('Lid', (.75, .5, .2), depth=.02), loc=(0, 0, .31), parent=lid)                         # engraved metal
    plate_disc('Dial', 2.2, q.printed('Dial', (.86, .82, .70)))                                                                  # q.color=(r, g, b) before drawing sets the ink"""
import bpy, math, os
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from outdoor import Nodes

FONTS = [os.path.join(d, f) for r in ('/System/Library/Fonts', '/Library/Fonts', os.path.expanduser('~/Library/Fonts'), '/usr/share/fonts', 'C:/Windows/Fonts') for d, _, fs in os.walk(r) for f in sorted(fs) if f.lower().endswith(('.ttf', '.otf', '.ttc'))]
def font_file(name):
    """Font path whose file name contains `name` (case and spaces ignored). Hangul needs a Korean font: AppleSDGothicNeo, AppleMyungjo, NanumGothic, Malgun."""
    k = name.lower().replace(' ', '')
    if os.path.exists(name): return name
    hit = [f for f in FONTS if k in os.path.basename(f).lower().replace(' ', '')]
    if not hit: raise ValueError(f'no font file named like {name!r}')
    return min(hit, key=lambda f: len(os.path.basename(f)))


class Plate:
    def __init__(s, px=2048, aspect=1.):
        """aspect = width / height. x then runs from -aspect to aspect."""
        s.h = px; s.w = int(px * aspect); s.a = aspect; s.ink = Image.new('L', (s.w, s.h), 0); s.rgb = Image.new('RGB', (s.w, s.h), (20, 18, 16)); s.color = (.05, .045, .04)
    def _p(s, x, y): return ((x + s.a) * s.h / 2, (1 - y) * s.h / 2)
    def _put(s, mask, k=1.):
        """Every mark goes through here: mask into the ink layer, current colour into the colour layer (sRGB)."""
        if k < 1: mask = mask.point(lambda v: int(v * k))
        s.rgb.paste(tuple(int(255 * max(0, c) ** (1 / 2.2)) for c in s.color), None, mask); s.ink.paste(255, None, mask)
    def draw(s, f, k=1.):
        """f(d, P, W): d = ImageDraw of a fresh mask, P(x, y) -> pixel, W(width) -> pixels. Draw with fill=255. k = strength 0..1."""
        m = Image.new('L', (s.w, s.h), 0); f(ImageDraw.Draw(m), s._p, lambda w: max(1, round(w * s.h / 2))); s._put(m, k)
    def curve(s, pts, width=.006, k=1.): s.draw(lambda d, P, W: d.line([P(*q) for q in pts], fill=255, width=W(width), joint='curve'), k)
    def fill(s, pts, k=1.): s.draw(lambda d, P, W: d.polygon([P(*q) for q in pts], fill=255), k)
    def ring(s, r, width=.008, x=0., y=0., k=1.): s.curve([(x + r * math.cos(t * math.pi / 360), y + r * math.sin(t * math.pi / 360)) for t in range(722)], width, k)
    def dot(s, x, y, r, k=1.): s.draw(lambda d, P, W: d.ellipse([*P(x - r, y + r), *P(x + r, y - r)], fill=255), k)
    def ticks(s, n, r0, r1, width=.006, every=0, r2=None, w2=None):
        """n radial marks from r0 to r1; each `every`-th one reaches r2 with width w2 (minute track, scale, coin edge)."""
        for i in range(n):
            t = math.pi / 2 - 2 * math.pi * i / n; big = every and i % every == 0; e = (r2 or r1) if big else r1
            s.curve([(r0 * math.cos(t), r0 * math.sin(t)), (e * math.cos(t), e * math.sin(t))], (w2 or width) if big else width)
    def rosette(s, r0, r1, waves=24, lines=44, swing=.5, width=.0035, k=.75):
        """Engine turning (guilloche): interlaced wavy rings between r0 and r1."""
        g = (r1 - r0) / lines
        for i in range(lines + 1):
            r = r0 + g * i; s.curve([((r + swing * g * 2 * math.cos(waves * t + i * math.pi / 2)) * math.cos(t), (r + swing * g * 2 * math.cos(waves * t + i * math.pi / 2)) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 1500)], width, k)
    def leaf(s, x, y, angle, length, fat=.32, veins=5, width=.004):
        """One engraved acanthus-like leaf with veins; repeat along a ring or a curve for a border."""
        c, q = math.cos(angle), math.sin(angle); T = lambda u, v: (x + (u * c - v * q) * length, y + (u * q + v * c) * length); b = lambda u: fat * math.sin(math.pi * u ** .75) * (1 + .12 * math.sin(u * 26))
        U = np.linspace(0, 1, 40); s.curve([T(u, b(u)) for u in U] + [T(u, -b(u)) for u in U[::-1]], width); s.curve([T(0, 0), T(.94, 0)], width)
        for i in range(1, veins + 1):
            u = i / (veins + 1)
            for z in (-1, 1): s.curve([T(u * .85, 0), T(min(.98, u * .85 + .16), z * b(min(.98, u + .12)) * .8)], width * .7)
    def leaves(s, n, r, length, turn=.9, **kw):
        for i in range(n): t = 2 * math.pi * i / n; s.leaf(r * math.cos(t), r * math.sin(t), t + math.pi / 2 * turn, length, **kw)
    def _font(s, font, size): return ImageFont.truetype(font_file(font), max(4, round(size * s.h / 2)))
    def text(s, t, x=0., y=0., size=.12, font='Didot', turn=0., k=1., anchor='mm'):
        """size = letter height in plate units; turn in degrees."""
        m = Image.new('L', (s.w, s.h), 0); ImageDraw.Draw(m).text(s._p(x, y), t, fill=255, font=s._font(font, size), anchor=anchor); s._put(m.rotate(turn, Image.BICUBIC, center=s._p(x, y)) if turn else m, k)
    def arc_text(s, t, r, size=.08, font='Didot', at=90., gap=1.12, inside=False):
        """Letters standing on a circle, centred at angle `at`; inside=True for text along the bottom that is read upright."""
        f = s._font(font, size); w = [f.getlength(c) * gap * 2 / s.h for c in t]; a = math.radians(at) + (-1 if inside else 1) * sum(w) / 2 / r
        for c, q in zip(t, w):
            a += (1 if inside else -1) * q / 2 / r; s.text(c, r * math.cos(a), r * math.sin(a), size, font, math.degrees(a) + (90 if inside else -90)); a += (1 if inside else -1) * q / 2 / r
    def numerals(s, r, size=.2, font='Didot', labels=('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'), radial=True):
        for i, l in enumerate(labels): t = 90 - 360 * i / len(labels); s.text(l, r * math.cos(math.radians(t)), r * math.sin(math.radians(t)), size, font, t - 90 if radial else 0)
    def save(s, path, paper=(.86, .82, .7)):
        im = Image.new('RGB', s.ink.size, tuple(int(255 * c ** (1 / 2.2)) for c in paper)); im.paste(s.rgb, None, s.ink); im.save(path); return path
    def _image(s, name, im, color):
        a = np.asarray(im.convert('RGBA').transpose(Image.FLIP_TOP_BOTTOM), dtype=np.float32) / 255; b = bpy.data.images.new(name, s.w, s.h)
        if not color: b.colorspace_settings.name = 'Non-Color'
        b.pixels.foreach_set(a.ravel()); b.update(); b.pack(); return b
    def _tex(s, t, im): d = t.n('TexImage', image=im, extension='EXTEND', interpolation='Cubic'); t.set(d.inputs[0], t.n('UVMap').outputs[0]); return d.outputs[0]
    def engraved(s, name, metal=(.75, .5, .2), depth=.02, dirt=.75, rough=.3, wear=.35, raised=False):
        """Metal with the drawing cut into it (or standing out). depth in scene units. Dirt collects in and around the cuts, high parts are polished, broad tarnish breaks the mirror."""
        m = bpy.data.materials.new(name); t = Nodes(m); h = s._tex(t, s._image(name + ' cut', s.ink.filter(ImageFilter.GaussianBlur(s.h / 1600)), False)); soft = s._tex(t, s._image(name + ' dirt', s.ink.filter(ImageFilter.GaussianBlur(s.h / 170)), False))
        P = t.obj(); size = t.n('UVMap').outputs[0]; big = t.noise(size, 3.2, 6, .62, .4); fine = t.noise(size, 60, 4, .6); d = t.m('MULTIPLY', t.m('MAXIMUM', t.m('MULTIPLY', h, .9), t.m('MULTIPLY', soft, .75)), dirt, True); tar = t.m('MULTIPLY', t.step(big, .45, .78), wear)
        c = t.mix(tar, metal, tuple(x * k for x, k in zip(metal, (.55, .47, .4)))); c = t.mix(d, c, tuple(x * .1 for x in metal)); r = t.m('ADD', t.m('ADD', rough, t.m('MULTIPLY', tar, .35)), t.m('ADD', t.m('MULTIPLY', d, .35), t.m('MULTIPLY', t.m('SUBTRACT', fine, .5), .14)), True)
        t.out(t.pbr(c, r, t.bump(h if raised else t.m('SUBTRACT', 1, h), depth, 1., t.bump(fine, depth * .04, .5)), t.m('SUBTRACT', 1, t.m('MULTIPLY', d, .6)))); return m
    def printed(s, name, paper=(.86, .82, .7), rough=.35, age=.35, coat=0., glow=0.):
        """Ink in its drawn colours on enamel, paper or painted tin; age adds yellowed patches and a darker rim; glow > 0 lights it from behind (sign box)."""
        m = bpy.data.materials.new(name); t = Nodes(m); mask = s._tex(t, s._image(name + ' mask', s.ink, False)); col = s._tex(t, s._image(name + ' ink', s.rgb, True)); uv = t.n('UVMap').outputs[0]
        x, y, _ = t.xyz(uv); edge = t.m('MAXIMUM', t.m('ABSOLUTE', t.m('SUBTRACT', x, .5)), t.m('ABSOLUTE', t.m('SUBTRACT', y, .5))); stain = t.m('MULTIPLY', t.m('ADD', t.step(t.noise(uv, 3.5, 7, .6, .5), .5, .8, 0, .7), t.step(edge, .36, .5, 0, .5)), age, True)
        c = t.mix(mask, paper, col); c = t.mix(stain, c, t.mix(1, c, (.78, .6, .38), 'MULTIPLY')); kw = {'Coat Weight': coat}
        if glow: kw.update({'Emission Color': c, 'Emission Strength': glow})
        t.out(t.pbr(c, rough, None, 0., **kw)); return m


def _face(name, verts, faces, uvs, material, loc, rot, parent):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); u = me.uv_layers.new(name='UVMap')
    for l in me.loops: u.data[l.index].uv = uvs[l.vertex_index]
    me.materials.append(material); [setattr(p, 'use_smooth', True) for p in me.polygons]; o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.parent = parent; return o

def plate_disc(name, r, material, dome=0., hole=0., loc=(0, 0, 0), rot=(0, 0, 0), parent=None, rings=24, seg=128):
    """Round plate in XY facing +Z, plate y = +Y. dome = how much higher the centre stands (a watch lid, a coin); hole = radius of a central opening."""
    R = [hole + (r - hole) * i / rings for i in range(rings + 1)]; V = [(q * math.cos(2 * math.pi * j / seg), q * math.sin(2 * math.pi * j / seg), dome * (1 - (q / r) ** 2)) for q in R for j in range(seg)]
    F = [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for i in range(rings) for j in range(seg)]; return _face(name, V, F, [(x / r / 2 + .5, y / r / 2 + .5) for x, y, _ in V], material, loc, rot, parent)

def plate_panel(name, w, h, material, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), parent=None):
    """Flat plate, w x h, centred; the default rotation stands it up facing -y. Use Plate(aspect=w/h)."""
    return _face(name, [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], material, loc, rot, parent)
