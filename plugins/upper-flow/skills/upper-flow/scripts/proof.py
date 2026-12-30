"""<bpy-python> proof.py model.blend 'Studio floor' sheet.png
<bpy-python> proof.py model.blend --key 'Main window' sheet.png
<bpy-python> proof.py model.blend --practical 'Lamp spot' 'Lamp fill' sheet.png
<bpy-python> proof.py model.blend --stage 0,0,1.5 sheet.png
<bpy-python> proof.py model.blend --window 0,0,1.5 sheet.png
<bpy-python> proof.py model.blend --orbit 0,0,1.5 sheet.png
<bpy-python> proof.py model.blend --turn 0,0,1.5 sheet.png
Compare a backdrop, main light, camera elevation or side angles about a world point. The source blend stays unchanged.
The exposure and any lamp powers being compared must remain editable at the saved frame.
--practical compares the saved light, named lights off and supporting lights reduced.
Use the exact object names of one or more lights belonging to a visible source.
Emissive surfaces and world settings are unchanged.
--stage holds the camera fixed and compares the saved look with broad and concentrated light.
Give the world point at the subject and use a static, upright camera.
--window compares three horizontal angles in each of three lights. Use a static upright camera,
a daylight interior and a world point near the subject. Rows change light. Columns change angle.
"""
import math
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
practical = len(args) >= 4 and args[1] == '--practical'
lights = practical or (len(args) == 4 and args[1] == '--key')
if lights:
    names = args[2:-1]
    args = [args[0], args[1], args[2], args[-1]]
window = len(args) == 4 and args[1] == '--window'
stage = len(args) == 4 and args[1] == '--stage'
relight = window or stage
turn = len(args) == 4 and args[1] == '--turn'
orbit = turn or (len(args) == 4 and args[1] == '--orbit')
if lights or orbit or relight: args.pop(1)
if len(args) != 3 or not args[2].endswith('.png'):
    sys.exit(__doc__)
src, name, dest = args
bpy.ops.wm.open_mainfile(filepath=str(Path(src).resolve()), use_scripts=False)
scene = bpy.context.scene
scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
if not scene.camera:
    sys.exit('The saved scene needs a hero camera.')
if orbit or relight:
    try:
        center = Vector(tuple(map(float, name.split(','))))
    except (ValueError, TypeError, OverflowError):
        sys.exit('Use a world point x,y,z.')
    if len(center) != 3 or not all(map(math.isfinite, center)):
        sys.exit('Use a finite world point x,y,z.')
    camera = scene.camera
    original = camera.matrix_world.copy()
    offset = original.translation - center
if relight:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from kit import window_light
    if camera.data.type not in ('PERSP', 'ORTHO'):
        sys.exit('Use a perspective or orthographic camera.')
    depth = offset.dot(original.to_quaternion() @ Vector((0,0,1)))
    if depth <= 0:
        sys.exit('Use a point in front of the camera.')
    frustum = camera.data.view_frame(scene=scene)
    width = max(v.x for v in frustum) - min(v.x for v in frustum)
    if camera.data.type == 'PERSP':
        width *= depth / abs(frustum[0].z)
    right = original.to_quaternion() @ Vector((1,0,0))
    right.z = 0
    if right.length < 1e-6:
        sys.exit('Use an upright camera.')
    right.normalize()
    up = Vector((0,0,1))
    toward = right.cross(up)
    powers = {o.data:o.data.energy for o in scene.objects if o.type=='LIGHT' and not o.hide_render}
    # Each area uses camera-relative position (right, toward, up) and size
    # in units of the horizontal field at the subject. Keep colour in linear RGB.
    if stage:
        broad = [
            ('Main', (-.62,.49,.57), (.44,.57), 28, (1,.76,.53), 154),
            ('Fill', (.54,.60,.35), (.35,.59), 10, (.54,.72,1), 154),
            ('Rim', (.40,-.43,.58), (.35,.30), 85, (1,.52,.18), 154),
            ('Strip', (-.51,-.28,.30), (.18,.43), 34, (1,.68,.42), 154)]
        pool = [
            ('Main', (-.61,.35,.45), (.20,.29), 52, (1,.70,.47), 70),
            ('Fill', (.46,.53,.29), (.44,.51), 10, (.52,.74,1), 160),
            ('Rim', (.42,-.38,.38), (.18,.32), 52, (1,.56,.29), 75)]
        variants = [('A saved', None, 0), ('B broad', broad, 0), ('C pool', pool, 0)]
    else:
        variants = [('A saved', 0, 0), ('B left', -1, 0), ('C right', 1, 0)]
    added = []
    axis = up
elif orbit:
    axis = Vector((0, 0, 1)).cross(offset)
    if axis.length < 1e-7:
        sys.exit('Choose a point horizontally separated from the camera.')
    elevation = math.degrees(math.atan2(offset.z, axis.length))
    if turn:
        axis = Vector((0,0,1))
        variants = [('A saved', 0, 0), ('B side', 30, 0), ('C side', -30, 0)]
    elif abs(elevation) > 75:
        sys.exit('Use a side or three-quarter camera for elevation comparisons.')
    else:
        variants = [('A saved', 0, 0), ('B low', 14, 0), ('C high', -14, 0)]
elif lights:
    keys = [scene.objects.get(n) for n in names]
    if any(not key or key.type != 'LIGHT' or key.hide_render for key in keys):
        sys.exit('Use the exact object name of each main light.')
    lamps = [o.data for o in scene.objects if o.type == 'LIGHT' and not o.hide_render]
    if any(lamps.count(key.data) != 1 for key in keys):
        sys.exit('Each main light must have its own light data.')
    selected = {key.data for key in keys}
    powers = {lamp: lamp.energy for lamp in lamps}
    if not powers.keys() - selected:
        sys.exit('A lighting comparison needs a separate secondary light.')
    if practical:
        variants = [('A saved', (1., 1.), 0), ('B off', (0., 1.), 0), ('C dim room', (1., .35), 0)]
    else:
        variants = [('A saved', (1., 1.), 0), ('B contrast', (1.08, .32), 0), ('C fill', (.63, 1.15), .3)]
else:
    floor = scene.objects.get(name)
    if not floor or floor.type != 'MESH' or len(floor.material_slots) != 1:
        sys.exit('Choose a single-material studio backdrop mesh by exact object name.')
    variants = [('A saved', None, 0), ('B pale', (.62, .67, .68), .6), ('C dark', (.035, .04, .055), -.3)]
scene.render.engine = 'CYCLES'
scene.cycles.samples = 4
scene.cycles.use_denoising = True
scene.render.resolution_percentage = max(1, min(100, 52000 // max(scene.render.resolution_x, scene.render.resolution_y)))
if hasattr(scene.render.image_settings, 'media_type'):
    scene.render.image_settings.media_type = 'IMAGE'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.use_border = False
base = scene.view_settings.exposure
with tempfile.TemporaryDirectory() as tmp:
    angles = (0, -30, 30) if window else (0,)
    shots = [(label, values, delta, angle) for label,values,delta in variants for angle in angles]
    for i, (label, values, delta, angle) in enumerate(shots):
        row, col = divmod(i, 3)
        setting = ''
        expected = {}
        if relight and values and (stage or col == 0):
            for o in added:
                bpy.data.objects.remove(o, do_unlink=True)
            added = []
            factor = .15 if stage else .35
            for lamp, energy in powers.items():
                expected[lamp] = 0. if lamp.type == 'SUN' else energy * factor
                lamp.energy = expected[lamp]
            setting = f'sun off, lamps x{factor:g}'
            print(label, setting, flush=True)
            sources = values
            if window:
                sources = [('Daylight', (.78*values,.25,.7), (1.2,.68), 16, (1.,.81,.59), 1)]
            for lamp, (x,y,z), (w,h), power, color, spread in sources:
                source = width * (x*right + y*toward + z*up)
                dims = (w * width, h * width)
                params = dict(strength=power * 2**(-base), color=color, spread=spread)
                if window:
                    params.update(roll=15 * values, panes=3, gap=.055 * width)
                added.extend(window_light(lamp, center, source, dims, **params))
                call = ', '.join(f'{k}={v!r}' for k,v in params.items())
                print(f"window_light({lamp!r}, {tuple(center)}, {tuple(source)}, {dims}, {call})", flush=True)
        if orbit or window:
            if orbit:
                angle = values
            change = Matrix.Rotation(math.radians(angle), 4, axis)
            pose = Matrix.Translation(center) @ change @ Matrix.Translation(-center) @ original
            camera.matrix_world = pose
            setting = f'turn {angle:+d} deg' if turn or window else f'elevation {elevation-angle:.1f} deg'
            if window:
                label = f'{label} / {col+1}'
            if not window or row==0:
                print(label, setting, 'camera world matrix', [tuple(r) for r in pose], flush=True)
        elif lights:
            main, others = values
            for lamp, original in powers.items():
                expected[lamp] = original * (main if lamp in selected else others)
                lamp.energy = expected[lamp]
            setting = f'key x{main:g}, others x{others:g}'
        elif values and not stage:
            color = values
            setting = f'linear RGB {color}'
            material = bpy.data.materials.new(label)
            material.use_nodes = True
            shader = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            shader.inputs['Base Color'].default_value = (*color, 1)
            shader.inputs['Roughness'].default_value = .72
            slot = floor.material_slots[0]
            slot.link = 'OBJECT'
            slot.material = material
        ev = base + delta
        scene.view_settings.exposure = ev
        # A view-layer update alone can miss keyed energy that rendering restores.
        scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
        if not math.isclose(scene.view_settings.exposure, ev, rel_tol=1e-6, abs_tol=1e-7):
            sys.exit('Exposure was overridden. Check keyframes, drivers or the exposure range.')
        if (orbit or window) and (scene.camera != camera or any(
                not math.isclose(x, y, rel_tol=1e-5, abs_tol=1e-5)
                for a,b in zip(camera.matrix_world, pose) for x,y in zip(a,b))):
            sys.exit('Camera transform was overridden. Use a static camera.')
        for lamp, power in expected.items():
            if not math.isclose(lamp.energy, power, rel_tol=1e-6):
                sys.exit(f'Light power was overridden for {lamp.name}. Check keyframes or drivers.')
        scene.render.filepath = str(Path(tmp) / f'{i}.png')
        bpy.ops.render.render(write_still=True)
        with Image.open(scene.render.filepath) as frame:
            w, h = frame.size
            if i == 0:
                sheet = Image.new('RGB', (3*w, len(angles)*(h+26)))
            y = row*(h+26)
            sheet.paste(frame, (col*w, y+26))
            ImageDraw.Draw(sheet).text((col*w+5, y+5), f'{label}  EV {ev:.2f}  {setting}', fill='white')
    sheet.save(dest)
