"""Final still and video inside a time budget. Measures this scene on this machine, picks samples and size, and always leaves playable files.
<blender-python> final.py model.blend MINUTES --video CAM [--still CAM[:FRAME]] [--video-size 960x540] [--still-size 1280x960] [--out DIR]
Writes DIR/video.mp4 and DIR/hero.png. Order: quick still, video (every 8th frame first, then the gaps), good still with the time that is left.
Run it again and it goes on where it stopped, as long as model.blend is the same. After a change in the model that touches only part of the clip, add --frames 27-34,60: those are rendered anew, the rest is kept.
If time runs out, missing frames repeat their neighbour and the last line says how many are real. Run it in the background; meanwhile enlarge finished frames in DIR/frames and repair what you find. DIR/frames/_state.json holds the process number: stop it with `kill NUMBER`, never by name."""
import bpy, hashlib, json, os, shutil, subprocess, sys, time
T0 = time.time(); a = sys.argv[sys.argv.index('--', 1) + 1:] if '--' in sys.argv else sys.argv[1:]
if len(a) < 4: sys.exit(__doc__)
o = {a[i]: a[i + 1] for i in range(2, len(a) - 1, 2)}; end = T0 + float(a[1]) * 60 * .95
size = lambda k, d: tuple(map(int, o.get(k, d).split('x')))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; r = sc.render
out = os.path.abspath(o.get('--out', '.')); fdir = os.path.join(out, 'frames'); os.makedirs(fdir, exist_ok=True)
for n in (o.get('--video'), o.get('--still', '').split(':')[0]):
    if n and n not in bpy.data.objects: sys.exit(f'no camera {n!r}; cameras: ' + ', '.join(x.name for x in bpy.data.objects if x.type == 'CAMERA'))
blend = hashlib.sha1(open(a[0], 'rb').read()).hexdigest(); sfile = os.path.join(fdir, '_state.json'); old = json.load(open(sfile)) if os.path.exists(sfile) else {}
def state(**k): old.update(k); json.dump(old, open(sfile, 'w'))
state(pid=os.getpid(), ends=end, finished=False)
cyc = r.engine == 'CYCLES'; r.use_persistent_data = True; r.resolution_percentage = 100; left = lambda: end - time.time()
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'IMAGE'
r.image_settings.file_format = 'PNG'
if cyc: sc.cycles.use_denoising = True
marks = [(m.frame, m.camera) for m in sc.timeline_markers if m.camera]
def shot(cam, frame, wh, samples, path, cap=0):
    if cam:
        sc.timeline_markers.clear() if marks else None; sc.camera = bpy.data.objects[cam]
    r.resolution_x, r.resolution_y = wh; sc.frame_set(frame)
    if cyc: sc.cycles.samples = max(1, int(samples)); sc.cycles.time_limit = max(0, cap)
    r.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t
def light(path):
    import numpy as np
    im = bpy.data.images.load(path); a = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(-1, 4)[:, :3]; hi = (a.min(1) > .96).mean() * 100; lo = (a.max(1) < .05).mean() * 100
    print(f'light: {hi:.1f}% blown to white, {lo:.0f}% black' + (' -> TOO BRIGHT: marks and shapes there are lost; dim or move the light, or give the metal something darker to reflect' if hi > 1.5 else '') + (' -> TOO DARK: large areas show nothing' if lo > 45 else ''), flush=True)
still = o.get('--still'); hero = os.path.join(out, 'hero.png'); tmp = os.path.join(fdir, '_still.png')
if still:
    scam, _, sf = still.partition(':'); sf = int(sf or sc.frame_current); sw = size('--still-size', '1280x960')
    t = shot(scam, sf, sw, 12, tmp, left() * .1); shutil.move(tmp, hero); print(f'quick still in {t:.0f} s: {hero}', flush=True); light(hero)
if '--video' in o:
    cam = o['--video']; F = list(range(sc.frame_start, sc.frame_end + 1)); mid = F[len(F) // 2]; W, H = size('--video-size', '960x540'); name = lambda f: os.path.join(fdir, f'r_{f:04d}.png')
    new = {f for p in o.get('--frames', '').split(',') if p for f in range(int(p.split('-')[0]), int(p.split('-')[-1]) + 1)}
    done = {f for f in F if os.path.exists(name(f)) and f not in new} if (new or old.get('blend') == blend) and old.get('cam') == cam and old.get('size') else set()
    if done: W, H = old['size']; print(f'{len(done)} finished frames kept', flush=True)
    todo = max(1, len(F) - len(done))
    probe = os.path.join(fdir, '_probe.png'); shot(cam, mid, (W, H), 1, probe)  # first call also builds the scene
    lo, hi = shot(cam, mid + 1, (W, H), 2, probe), shot(cam, mid + 2, (W, H), 10, probe); os.remove(probe)
    per = max((hi - lo) / 8, 1e-3); base = max(lo - 2 * per, .05); room = left() * (.75 if still else .92) / todo; S = (room - base) / per; full = (W, H)
    while not done and (S < 5 and W > 768 or S < 3 and W > 640): W, H = max(768 if W > 768 else 640, int(W * .8) // 2 * 2), int(max(768 if W > 768 else 640, int(W * .8) // 2 * 2) * full[1] / full[0]) // 2 * 2; k = W * H / full[0] / full[1]; S = (room - base * (.4 + .6 * k)) / (per * k)
    S = int(min(64, max(4, S))); S = min(S, 2 * old.get('samples', S)) if done else S; print(f'video: {len(F)} frames at {W}x{H}, {S} samples, about {room:.1f} s each allowed', flush=True)
    order = [f for f in dict.fromkeys([f for s in (8, 4, 2, 1) for f in F[::s]]) if f not in done]; state(blend=blend, cam=cam, size=[W, H], samples=S)
    for q in F:
        if q not in done and os.path.exists(name(q)): os.remove(name(q))
    def encode():
        for i, f in enumerate(F):
            n = min(done, key=lambda d: (abs(d - f), d)); p = os.path.join(fdir, f'v_{i:04d}.png')
            if os.path.lexists(p): os.remove(p)
            os.link(name(n), p)
        v = os.path.join(out, 'video.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(r.fps), '-i', os.path.join(fdir, 'v_%04d.png'), '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', v + '.part.mp4'], check=True); os.replace(v + '.part.mp4', v)
        for i in range(len(F)): os.remove(os.path.join(fdir, f'v_{i:04d}.png'))
    stop = left() * (.12 if still else .04); worst = 0
    for i, f in enumerate(order):
        if left() < stop + worst and len(done) >= len(F[::8]): break
        worst = max(worst, shot(cam, f, (W, H), S, name(f), max(1, room * 2))); done.add(f)
        if len(done) in (len(F[::8]), len(F[::4]), len(F[::2])): encode(); print(f'{len(done)} of {len(F)} frames, video.mp4 is playable, {left():.0f} s left', flush=True)
    encode(); print(f'video.mp4: {len(done)} of {len(F)} frames are real' + ('' if len(done) == len(F) else ' - SHORT: rerun with lighter materials, fewer lights or a smaller --video-size'), flush=True)
if still and left() > 15:
    shot(scam, sf, sw, 256, tmp, left() * .8); shutil.move(tmp, hero); print(f'good still: {hero}', flush=True)
state(finished=True); print(f'finished in {(time.time() - T0) / 60:.1f} of {a[1]} min', flush=True)
