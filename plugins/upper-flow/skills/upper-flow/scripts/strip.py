"""Small motion proofs with Blender Python.
strip.py model.blend CAMERA [N=12] [out=strip.png] [first-last]
strip.py model.blend --compare 12,37,58 views.png ["Camera A" "Camera B" @timeline]
Omit the names for a row per scene camera in name order. For a large set, name the candidates.
One column per exact instant in compare mode. @timeline follows the saved camera cuts.
Bake dynamics first. The source file stays unchanged.
"""
import os
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from shots import prepare

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
if len(args)<2:
    sys.exit(__doc__)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args[0]),use_scripts=False)
scene=bpy.context.scene
render=scene.render
compare=args[1]=='--compare'
if compare:
    if len(args)<4:
        sys.exit(__doc__)
    frames=[int(v) for v in args[2].split(',')]
    if any(f<scene.frame_start or f>scene.frame_end for f in frames):
        sys.exit('Choose comparison frames in the scene range')
    out=args[3]
    cameras=args[4:] or sorted(o.name for o in scene.objects if o.type=='CAMERA')
    if not cameras:
        sys.exit('No scene cameras to compare')
    cols=len(frames)
else:
    n=int(args[2]) if len(args)>2 else 12
    if n<1:
        sys.exit('Choose a positive frame count')
    out=args[3] if len(args)>3 else 'strip.png'
    lo,hi=map(int,args[4].split('-')) if len(args)>4 else (scene.frame_start,scene.frame_end)
    frames=sorted({round(lo+(hi-lo)*i/max(n-1,1)) for i in range(n)})
    cameras=[args[1]]
    cols=4
choose=prepare(scene,cameras)
width=420
height=round(render.resolution_y*width/render.resolution_x)
render.resolution_x,render.resolution_y,render.resolution_percentage=width,height,100
render.use_motion_blur=False
render.use_persistent_data=True
render.use_sequencer=False
if hasattr(render.image_settings,'media_type'):
    render.image_settings.media_type='IMAGE'
render.image_settings.file_format='PNG'
if render.engine=='CYCLES':
    scene.cycles.samples=5 if compare else 8
    scene.cycles.use_denoising=True
rows=-(-(len(cameras)*len(frames))//cols)
board=np.ones((rows*(height+4),cols*(width+4),4),'f')
labels=[]
with tempfile.TemporaryDirectory(dir='.') as tmp:
    for row,name in enumerate(cameras):
        change=[]
        last=None
        selected=[]
        for f in frames:
            actual=choose(name,f)
            selected.append(actual)
            render.filepath=str(Path(tmp).resolve()/'frame.png')
            if 'FINISHED' not in bpy.ops.render.render(write_still=True):
                sys.exit('Render cancelled')
            im=bpy.data.images.load(render.filepath)
            pixels=np.array(im.pixels[:],'f').reshape(im.size[1],im.size[0],4)
            bpy.data.images.remove(im)
            y=(rows-1-len(labels)//cols)*(height+4)
            x=len(labels)%cols*(width+4)
            board[y:y+height,x:x+width]=pixels
            labels.append(f'{row+1} / F{f}' if compare else str(f))
            if last is not None:
                change.append(float((abs(last[...,:3]-pixels[...,:3]).max(2)>.08).mean()*100))
            last=pixels
        print(f'Row {row+1}: {name}' if compare else name,'frames',frames)
        if name=='@timeline':
            print('Cameras',selected)
        print('picture changed between them (%):',[round(x) for x in change])
        if change and sum(change)/len(change)<2.5:
            print('ALMOST STILL: a viewer will see little movement')
im=bpy.data.images.new('strip',board.shape[1],board.shape[0])
im.pixels=board.ravel()
im.filepath_raw=os.path.abspath(out)
im.file_format='PNG'
im.save()
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print('Pillow unavailable. Labels are in the terminal.')
else:
    with Image.open(out) as img:
        page=img.convert('RGB')
    draw=ImageDraw.Draw(page)
    try:
        font=ImageFont.load_default(18)
    except TypeError:
        font=ImageFont.load_default()
    for i,label in enumerate(labels):
        draw.text((i%cols*(width+4)+6,i//cols*(height+4)+4),label,fill='white',font=font,
                  stroke_width=2,stroke_fill='black')
    page.save(out)
print(out)
