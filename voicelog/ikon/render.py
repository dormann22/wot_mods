"""Renders the icon with Edge (headless) at every size Windows asks for, then builds ikon.ico."""
import os, pathlib, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
SIZES = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
SMALL = 32  # up to this size the simplified drawing is used


def render(svg, size, out):
    subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--hide-scrollbars',
                    '--default-background-color=00000000', '--force-device-scale-factor=%s' % (size / 256),
                    '--window-size=256,256', '--screenshot=' + out,
                   pathlib.Path(HERE, svg).as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(out, 'rb') as f:
        w, h = struct.unpack('>II', f.read(24)[16:24])
    assert (w, h) == (size, size), (out, w, h)


def main():
    pngs = []
    for n in SIZES:
        out = os.path.join(HERE, 'ikon-%d.png' % n)
        render('ikon-kicsi.svg' if n <= SMALL else 'ikon.svg', n, out)
        with open(out, 'rb') as f:
            pngs.append(f.read())
    head = struct.pack('<HHH', 0, 1, len(SIZES))
    offset = 6 + 16 * len(SIZES)
    for n, data in zip(SIZES, pngs):
        head += struct.pack('<BBBBHHII', n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    with open(os.path.join(HERE, 'ikon.ico'), 'wb') as f:
        f.write(head + b''.join(pngs))
    print('ikon.ico: %d meret, %d bajt' % (len(SIZES), offset))


if __name__ == '__main__':
    sys.exit(main())
