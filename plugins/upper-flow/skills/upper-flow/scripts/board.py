"""Compact screenshot sheets with ffmpeg.
python3 board.py --compare OUT.png A.png B.png [C.png ...]
  Each column shows the whole image and a blurred monochrome version.
python3 board.py OUT-PREFIX SHOT.png [SHOT.png ...]
  Cut long pages into overlapping strips, then compare at phone or desktop width."""
import subprocess, sys


def compare(dest, images):
    if not 2 <= len(images) <= 4:
        sys.exit('Pass 2 to 4 candidate pictures in reading order')
    steps = []
    cmd = ['ffmpeg', '-v', 'error', '-y']
    for i, image in enumerate(images):
        cmd += ['-i', image]
        steps.extend([
            f'[{i}:v]scale=360:400:force_original_aspect_ratio=decrease:flags=lanczos,'
            f'format=rgb24,setsar=1,pad=372:412:(ow-iw)/2:(oh-ih)/2:0xeaeaea,split[top{i}][base{i}]',
            f'[base{i}]format=gray,gblur=sigma=4,format=rgb24[blur{i}]',
            f'[top{i}][blur{i}]vstack[col{i}]'])
    cols = ''.join(f'[col{i}]' for i in range(len(images)))
    steps.append(cols + f'hstack=inputs={len(images)}[out]')
    subprocess.run(cmd + ['-filter_complex', ';'.join(steps), '-map', '[out]', '-frames:v', '1', dest], check=True)
    print(dest, 'left to right:', ' | '.join(images))


if sys.argv[1:2] == ['--compare']:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    compare(sys.argv[2], sys.argv[3:])
    sys.exit()
if len(sys.argv) < 3: sys.exit(__doc__)
pre, shots = sys.argv[1], sys.argv[2:]; H = 1500; S = []
for f in shots:
    W, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f], capture_output=True, text=True, check=True).stdout.strip().split(',')[:2])
    w = 390 if h > 1.4 * W and (W < 600 or W in (720, 750, 780, 820, 828, 860, 1080, 1170, 1179)) else 780; t = round(h * w / W); y = 0   # phone shots may come at 2x or 3x
    while y < t and (y == 0 or t - y > 70): S.append((f, w, t, y)); y += H - 60   # 60 px of overlap, so that nothing falls into a cut
boards = [[]]
for s in S:
    if sum(x[1] for x in boards[-1]) + s[1] > 1560: boards.append([])
    boards[-1].append(s)
for i, b in enumerate(boards, 1):
    c = ['ffmpeg', '-v', 'error', '-y']; g = ''; x = 0
    for f, *_ in b: c += ['-i', f]
    g = f'color=c=0xff00ff:s=1560x{H}[b0];'
    for k, (f, w, t, y) in enumerate(b):
        g += f'[{k}:v]scale={w}:{t}:flags=lanczos,crop={w - 6}:{min(H, t - y)}:3:{y}[s{k}];[b{k}][s{k}]overlay={x}:0[b{k + 1}];'; x += w
    subprocess.run(c + ['-filter_complex', g.rstrip(';'), '-map', f'[b{len(b)}]', '-frames:v', '1', f'{pre}{i}.png'], check=True)
    print(f'{pre}{i}.png: ' + ' | '.join(f'{f} from {y * 100 // t}%' for f, w, t, y in b))
print('Pink is empty board. Compare the strips together and locate the most important defect.')
