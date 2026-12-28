"""Many screenshots on few pictures. Every picture you open is paid for again on each later turn; a costly run opened 82 of them for one page.
python3 board.py OUT-PREFIX SHOT.png [SHOT.png ...]     needs ffmpeg. Long pages are cut into strips and stood side by side, phone pages at their own
size, wide ones at 780 px; boards are 1560 x 1500. Prints what stands where. Open all boards in one message."""
import subprocess, sys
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
print('Pink is empty board. Open the boards in one message and write one line per strip in defects.md before changing anything.')
