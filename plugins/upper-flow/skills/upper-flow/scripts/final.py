"""Final still and video inside a time budget. Measures this scene on this machine and picks samples and size.
<blender-python> final.py model.blend MINUTES --video CAM [--still CAM[:FRAME]] [--video-size 960x540] [--still-size 1280x960] [--out DIR]
Use --video @timeline to follow the scene camera cuts, even with a separate --still camera.
Writes DIR/video.mp4 and DIR/hero.png. Order: quick still, video (every 8th frame first, then the gaps), good still with the time that is left.
Run it again to reuse verified frames and keep their size and sample count on the same scene. After a change in the model that touches only part of the clip, add --frames 27-34,60: those are rendered anew, the rest is kept.
If time runs out, video.mp4 is a preview with repeated frames. Exit code 1 and finished=false mean it needs another pass.
DIR/frames/_state.json holds the process number. Stop a running render with `kill NUMBER`, never by name."""
import hashlib, json, os, subprocess, sys, tempfile, time
from fractions import Fraction
T0 = time.time(); a = sys.argv[sys.argv.index('--', 1) + 1:] if '--' in sys.argv else sys.argv[1:]
if len(a) < 4: sys.exit(__doc__)
o = {a[i]: a[i + 1] for i in range(2, len(a) - 1, 2)}; end = T0 + float(a[1]) * 60 * .95
size = lambda k, d: tuple(map(int, o.get(k, d).split('x')))
out = os.path.abspath(o.get('--out', '.')); fdir = os.path.join(out, 'frames'); os.makedirs(fdir, exist_ok=True)
sfile = os.path.join(fdir, '_state.json')
try:
    with open(sfile) as src: cache = json.load(src).get('cache', {})
except (FileNotFoundError, json.JSONDecodeError):
    cache = {}
# Preserve verified frame provenance across restarts, never the preceding success.
run = dict(pid=os.getpid(), ends=end, finished=False, video_requested='--video' in o, cache=cache)
def state(**k):
    run.update(k)
    with open(sfile + '.part', 'w') as dst: json.dump(run, dst)
    os.replace(sfile + '.part', sfile)
def digest(path):
    with open(path, 'rb') as src: return hashlib.file_digest(src, 'sha256').hexdigest()
state()
if not (o.get('--still') or o.get('--video')): sys.exit(__doc__)
import bpy
from PIL import Image
blend = digest(a[0])
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; r = sc.render
state(blend=blend)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from shots import prepare
select = prepare(sc, [o.get('--video'),o.get('--still', '').split(':')[0]])
cyc = r.engine == 'CYCLES'; r.use_persistent_data = True; r.resolution_percentage = 100; left = lambda: end - time.time()
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'IMAGE'
r.image_settings.file_format = 'PNG'
if cyc: sc.cycles.use_denoising = True
def shot(cam, frame, wh, samples, path, cap=0):
    r.resolution_x, r.resolution_y = wh
    select(cam, frame)
    if cyc: sc.cycles.samples = max(1, int(samples)); sc.cycles.time_limit = max(0, cap)
    r.filepath = os.path.join(fdir, f'_shot-{os.getpid()}.png'); t = time.time()
    if 'FINISHED' not in bpy.ops.render.render(write_still=True): sys.exit('Render cancelled')
    with Image.open(r.filepath) as image:
        if image.size != wh: sys.exit(f'Expected {wh}, rendered {image.size}')
        image.verify()
    os.replace(r.filepath, path)
    return time.time() - t
def light(path):
    import numpy as np
    im = bpy.data.images.load(path); a = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(-1, 4)[:, :3]; hi = (a.min(1) > .96).mean() * 100; lo = (a.max(1) < .05).mean() * 100
    print(f'light: {hi:.1f}% blown to white, {lo:.0f}% black' + (' -> TOO BRIGHT: marks and shapes there are lost; dim or move the light, or give the metal something darker to reflect' if hi > 1.5 else '') + (' -> TOO DARK: large areas show nothing' if lo > 45 else ''), flush=True)
still = o.get('--still'); hero = os.path.join(out, 'hero.png')
if still:
    scam, _, sf = still.partition(':'); sf = int(sf or sc.frame_current); sw = size('--still-size', '1280x960')
    t = shot(scam, sf, sw, 12, hero, left() * .1); print(f'quick still in {t:.0f} s: {hero}', flush=True); light(hero)
if '--video' in o:
    cam = o['--video']; F = list(range(sc.frame_start, sc.frame_end + 1)); mid = F[len(F) // 2]; W, H = size('--video-size', '960x540'); name = lambda f: os.path.join(fdir, f'r_{f:04d}.png')
    new = {f for p in o.get('--frames', '').split(',') if p for f in range(int(p.split('-')[0]), int(p.split('-')[-1]) + 1)}
    if '--frames' in o and (not new or not new.issubset(F)): sys.exit('Choose frames within the scene range.')
    if W % 2 or H % 2 or min(W, H) <= 0: sys.exit('Video dimensions must be positive and even.')
    rate = Fraction(r.fps) / Fraction(r.fps_base).limit_denominator(10000)
    settings = dict(cam=cam, requested_size=[W, H], first=F[0], last=F[-1], fps=r.fps, fps_base=r.fps_base)
    reusable = (new or cache.get('blend') == blend) and all(cache.get(k) == v for k, v in settings.items())
    saved = cache.get('frames', {}) if reusable else {}
    done = {f for f in F if f not in new and str(f) in saved and os.path.isfile(name(f)) and digest(name(f)) == saved[str(f)]}
    if done: W, H = cache['size']; print(f'{len(done)} finished frames kept', flush=True)
    previous_samples = cache.get('samples', 64) if done else 64
    cache = dict(settings, blend=blend, size=[W, H], samples=previous_samples, frames={str(f): saved[str(f)] for f in done})
    state(**settings, cache=cache, total_frames=len(F), real_frames=0, repeated_frames=0, size=[W, H])
    order = [f for f in dict.fromkeys([f for s in (8, 4, 2, 1) for f in F[::s]]) if f not in done]
    S = previous_samples
    if order and done:
        # Reuse the measured settings. Probing again can cost more than the missing frames.
        room = left() * .92 / len(order)
        print(f'Resuming {len(order)} frames at {W}x{H}, {S} samples', flush=True)
    elif order:
        probe = os.path.join(fdir, '_probe.png'); shot(cam, mid, (W, H), 1, probe)
        lo, hi = shot(cam, mid + 1, (W, H), 2, probe), shot(cam, mid + 2, (W, H), 10, probe); os.remove(probe)
        per = max((hi - lo) / 8, 1e-3); base = max(lo - 2 * per, .05)
        room = left() * (.75 if still else .92) / len(order); S = (room - base) / per; full = (W, H)
        while not done and (S < 5 and W > 768 or S < 3 and W > 640):
            W = max(768 if W > 768 else 640, int(W * .8) // 2 * 2)
            H = int(W * full[1] / full[0]) // 2 * 2
            k = W * H / full[0] / full[1]; S = (room - base * (.4 + .6 * k)) / (per * k)
        S = int(min(64, 2 * previous_samples, max(4, S)))
        print(f'video: {len(F)} frames at {W}x{H}, {S} samples, about {room:.1f} s each allowed', flush=True)
    cache.update(size=[W, H], samples=S)
    state(size=[W, H], samples=S)
    def encode():
        # A killed encoder may leave links behind. Never glob an earlier sequence.
        with tempfile.TemporaryDirectory(dir=fdir) as tmp:
            for i, f in enumerate(F):
                n = min(done, key=lambda d: (abs(d - f), d))
                os.link(name(n), os.path.join(tmp, f'v_{i:04d}.png'))
            part = os.path.join(tmp, 'video.mp4')
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-xerror', '-framerate', str(rate),
                            '-i', os.path.join(tmp, 'v_%04d.png'), '-frames:v', str(len(F)),
                            '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', part], check=True)
            info = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames',
                                   '-show_entries', 'stream=width,height,avg_frame_rate,nb_read_frames', '-of', 'json', part],
                                  capture_output=True, check=True)
            stream = json.loads(info.stdout)['streams'][0]
            if info.stderr or (stream['width'], stream['height'], int(stream['nb_read_frames']), Fraction(stream['avg_frame_rate'])) != (W, H, len(F), rate):
                sys.exit('Encoded video failed validation. Existing output kept.')
            verified = digest(part) if len(done) == len(F) else None
            os.replace(part, os.path.join(out, 'video.mp4'))
        state(real_frames=len(done), repeated_frames=len(F) - len(done))
        return verified
    # A quick still already exists. Give a missing video frame priority over polishing it.
    stop = left() * .04; worst = 0
    for f in order:
        if left() < stop + worst and len(done) >= len(F[::8]): break
        worst = max(worst, shot(cam, f, (W, H), S, name(f), max(1, room * 2))); done.add(f)
        cache['frames'][str(f)] = digest(name(f)); state()
        if len(done) in (len(F[::8]), len(F[::4]), len(F[::2])):
            verified = encode()
            print(f'{len(done)} of {len(F)} frames, video.mp4 is playable, {left():.0f} s left', flush=True)
    if run['real_frames'] != len(done): verified = encode()
    print(f'video.mp4: {len(done)} of {len(F)} frames are real', flush=True)
if still and left() > 15 and not run.get('repeated_frames'):
    shot(scam, sf, sw, 256, hero, left() * .8); print(f'good still: {hero}', flush=True)
if digest(a[0]) != blend: sys.exit('Model changed during render. Render the updated scene.')
if run['video_requested']:
    if run['repeated_frames']: sys.exit(f"PREVIEW: {run['repeated_frames']} repeated frames. Run again to finish.")
    if digest(os.path.join(out, 'video.mp4')) != verified: sys.exit('Video changed after encoding.')
    run['video_sha256'] = verified
state(finished=True); print(f'finished in {(time.time() - T0) / 60:.1f} of {a[1]} min', flush=True)
