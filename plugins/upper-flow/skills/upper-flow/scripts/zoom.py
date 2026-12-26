"""Enlarged overlapping pieces of a picture, because most defects that reached a final result were visible in an image that was opened whole and passed.
python3 zoom.py IMAGE [out-prefix=zoom_] [columns=2]     needs ffmpeg. A tall page is cut into more rows. Then open every piece."""
import subprocess, sys
if len(sys.argv) < 2: sys.exit(__doc__)
f = sys.argv[1]; pre = sys.argv[2] if len(sys.argv) > 2 else 'zoom_'; C = int(sys.argv[3]) if len(sys.argv) > 3 else 2
W, H = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split(',')[:2])
w = W if W < 600 else round(W / C * 1.15); h = min(H, round(w * (.8 if W >= 600 else 1.5))); X = [0] if w == W else [round((W - w) * i / (C - 1)) for i in range(C)]; n = max(1, -(-(H - h) // round(h * .87)) + 1); Y = [round((H - h) * i / max(1, n - 1)) for i in range(n)]; out = []
for y in Y:
    for x in X:
        p = f'{pre}{len(out) + 1}.png'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vf', f'crop={w}:{h}:{x}:{y},scale=1200:-2:flags=lanczos', '-frames:v', '1', p], check=True); out.append(p)
print(*out); print('Open each one. Write one line per piece in defects.md: what would a stranger take this for, and what is wrong with it. "Fine" needs a reason.')
