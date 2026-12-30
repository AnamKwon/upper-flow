"""Compare permitted PNG views at two corresponding anchors. No image or raw samples are exported."""
import argparse
import math
from pathlib import Path
import statistics
import struct
import subprocess


def pixels(path):
    # Feed only one PNG via stdin. Never pass a filename through media protocol detection.
    with path.open('rb', buffering=0) as src:
        header = src.read(24)
        if len(header) != 24 or header[:16] != b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR':
            raise ValueError(f'{path} must be a PNG screenshot')
        w, h = struct.unpack('>II', header[16:])
        if not (0 < w <= 8192 and 0 < h <= 8192 and w*h <= 24000000):
            raise ValueError('Use a screenshot up to 8192 per side and 24 megapixels')
        src.seek(0)
        proc = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'png_pipe', '-i', 'pipe:0',
                              '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'],
                              stdin=src, stdout=subprocess.PIPE, check=True, timeout=20)
    if len(proc.stdout) != w*h*3:
        raise ValueError('Incomplete frame')
    return w, h, proc.stdout


def point(token, frame):
    x, y = map(float, token.split(','))
    if not (0 <= x < frame[0] and 0 <= y < frame[1]):
        raise ValueError(f'Point {token} is outside its frame')
    return complex(x, y)


def pair(token, target, render):
    a, b = token.split('=')
    return point(a, target), point(b, render)


def sample(frame, center, radius):
    width, height, rgb = frame
    x, y = round(center.real), round(center.imag)
    if x-radius < 0 or x+radius >= width or y-radius < 0 or y+radius >= height:
        raise ValueError('A sample region extends outside its frame')
    rows = []
    for row in range(y-radius, y+radius+1):
        i = (row*width+x-radius)*3
        rows.append(rgb[i:i+3*(radius*2+1)])
    flat = b''.join(rows)
    color = tuple(round(statistics.fmean(flat[k::3])) for k in range(3))
    light = [[.2126*r+.7152*g+.0722*b for r,g,b in zip(line[::3],line[1::3],line[2::3])] for line in rows]
    values = [v for line in light for v in line]
    edges = [abs(v-line[x-1]) for line in light for x,v in enumerate(line) if x]
    edges.extend(abs(v-light[y-1][x]) for y,line in enumerate(light) if y for x,v in enumerate(line))
    return f'RGB{color} Y={statistics.fmean(values):.1f} spread={statistics.pstdev(values):.1f} edge={statistics.fmean(edges):.1f}'


def delta(z):
    return f'({z.real:+.1f},{z.imag:+.1f})'


def compare(args):
    target, render = pixels(args.target), pixels(args.render)
    p, a = pair(args.anchors[0], target, render)
    q, b = pair(args.anchors[1], target, render)
    if min(abs(q-p), abs(b-a)) < 2:
        raise ValueError('Choose two distinct, widely separated landmarks')
    scale = (q-p)/(b-a)
    # The same anchor transformation is used for geometry and the surface samples.
    print(f'Render to target: move first anchor {delta(p-a)} px, scale {abs(scale):.3f}, '
          f'rotate {math.degrees(math.atan2(scale.imag,scale.real)):+.2f} deg clockwise about the first anchor')
    for token in args.point:
        name, coords = token.split(':')
        ref, result = pair(coords, target, render)
        correction = ref - (p + (result-a)*scale)
        print(f'{name}: move {delta(correction)} target px after alignment, {abs(correction)/abs(q-p):.1%} of anchor distance')
    for token in args.area:
        name, coords, size = token.split(':')
        center = point(coords, target)
        radius = int(size)
        if not 2 <= radius <= 100:
            raise ValueError('Area radius must be 2 to 100 pixels')
        other = a + (center-p)/scale
        r = round(radius/abs(scale))
        if not 2 <= r <= 150:
            raise ValueError('Match the framing before measuring local contrast')
        print(f'{name} target {sample(target,center,radius)}')
        print(f'{name} render @{other.real:.1f},{other.imag:.1f} {sample(render,other,r)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('render', type=Path)
    parser.add_argument('--anchors', nargs=2, required=True, metavar='TARGET_X,Y=RENDER_X,Y')
    parser.add_argument('--point', action='append', default=[], metavar='NAME:X,Y=X,Y')
    parser.add_argument('--area', action='append', default=[], metavar='NAME:TARGET_X,Y:RADIUS')
    try:
        compare(parser.parse_args())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))
