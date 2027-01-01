#!/usr/bin/env python3
"""Make the printable weaving chart and the restored picture from a knot map.

  python tools/make_chart.py carpets/0001-red-palmette-lattice
"""
import argparse
import sys
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from reportlab import rl_config
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io

COLS, ROWS, CELL = 58, 86, 3.1  # knots per A4 page, square size in mm
rl_config.useA85 = 0  # smaller files
LUMA = np.array([.3, .59, .11])


def restored(A, RGB, ratio=1, s=6):
    """Picture of the finished carpet: soft pile and a slight colour change from row to row."""
    H, W = A.shape
    v = cv2.GaussianBlur(np.repeat(np.repeat(RGB[A].astype(np.float32), s, 0), s, 1), (0, 0), 1.9)
    rng = np.random.default_rng(3)
    t = (1 + rng.normal(0, .045, (H, W))) * (1 + cv2.GaussianBlur(rng.normal(0, .09, (H, 1)), (0, 0), 4))
    t = cv2.resize(t.astype(np.float32), (W * s, H * s), interpolation=cv2.INTER_LINEAR)
    g = (1 - .13 * (np.arange(H * s) % s == s - 1))[:, None] * (1 - .08 * (np.arange(W * s) % s == s - 1))[None]
    v = np.clip(v * (t * g)[..., None], 0, 255).astype(np.uint8)
    return cv2.resize(v, (W * 4, round(H * 4 / ratio)), interpolation=cv2.INTER_AREA)


def jpeg(im):
    b = BytesIO()
    im.save(b, 'JPEG', quality=86)
    b.seek(0)
    return ImageReader(b)


def chart(path, rec, A, picture):
    pal = rec['palette']
    RGB = io.rgb(pal)
    code = [p['code'] for p in pal]
    H, W = A.shape
    ratio = rec['map'].get('rows_per_column', 1)  # rows in the length that holds one column
    CH, RP = CELL / ratio, int(ROWS * ratio)  # square height in mm, rows per page
    HV = H / ratio  # height in column widths
    half = bool((A == A[:, ::-1]).all())
    CW = (W + 1) // 2 if half else W
    NX, NY = -(-CW // COLS), -(-H // RP)
    n = np.bincount(A.ravel(), minlength=len(pal))
    c = canvas.Canvas(str(path), pagesize=(210 * mm, 297 * mm), invariant=1)
    c.setTitle(f"Weaving chart {rec['id']}: {rec['name']}")

    def T(x, y, s, sz=10, b=0, al='l', col=(.12, .12, .12)):
        c.setFillColorRGB(*col)
        c.setFont('Helvetica-Bold' if b else 'Helvetica', sz)
        {'l': c.drawString, 'c': c.drawCentredString, 'r': c.drawRightString}[al](x * mm, y * mm, s)

    name = lambda i, j: (chr(65 + j) if j < 26 else 'A' + chr(39 + j)) + str(i + 1)

    T(15, 277, f"{rec['id']}  {rec['name']}", 20, 1)
    T(15, 269, f'{W} knots wide x {H} rows = {A.size:,} knots, {len(pal)} colours', 11)
    k = min(248 / HV, 180 / W)
    c.drawImage(jpeg(Image.fromarray(picture).resize((W * 2, round(HV * 2)))), (105 - W * k / 2) * mm, (262 - HV * k) * mm, W * k * mm, HV * k * mm)
    c.showPage()

    T(15, 277, 'Colour key', 18, 1)
    y, kg = 266, W * HV / 160000 * 3
    for x, s in ((15, 'Symbol'), (38, 'Colour'), (92, 'Screen colour'), (128, 'Knots'), (150, 'Share'), (170, 'Wool at 40 wide *')):
        T(x, y, s, 9, 1)
    for i, p in enumerate(pal):
        y -= 8.5
        c.setFillColorRGB(*(RGB[i] / 255))
        c.rect(15 * mm, (y - 1.8) * mm, 14 * mm, 6.5 * mm, 0, 1)
        T(22, y, code[i], 10, 1, 'c', (1, 1, 1) if RGB[i] @ LUMA < 130 else (0, 0, 0))
        T(38, y, p['name']); T(92, y, p['hex']); T(141, y, f'{n[i]:,}', 10, 0, 'r')
        T(150, y, f'{n[i] / A.size * 100:.1f}%'); T(170, y, f'{kg * n[i] / A.size:.1f} kg')
    y -= 7
    T(15, y, '* Rough: assumes 3 kg of pile wool per square metre, no spare. Weave and weigh a sample before you buy.', 8.5)
    y -= 13
    T(15, y, 'Finished size depends on your knot density', 14, 1)
    y -= 8
    for x, s in ((15, 'Knots per 10 cm'), (60, 'Width x length'), (110, 'Knots per sq. inch')):
        T(x, y, s, 9, 1)
    for d in (30, 40, 50, 60):
        y -= 6.5
        T(15, y, f'{d} x {d * ratio:.0f}'); T(60, y, f'{W / d * 10:.0f} x {HV / d * 10:.0f} cm'); T(110, y, f'about {round((d * .254) ** 2 * ratio)}')
    y -= 13
    T(15, y, 'How to read the chart', 14, 1)
    lines = ['One square is one knot. Row 1 is the bottom of the carpet, where you begin.']
    if half:
        last = CW - 1 if W % 2 else CW
        lines += [f'The chart shows the left half, columns 1 to {CW}.',
                  f'Weave columns 1 to {CW}, then go back from {last} to 1 for the right half.'
                  + (f' Do not repeat {CW}.' if W % 2 else '')]
    lines += ['Thick lines mark every 10 knots. The page map is on the next page.',
              f'You need {W} knots across, plus your selvedge warps on both sides.',
              'Weave the plain foundation (kilim end) before row 1 and after the last row.',
              'Keep the density equal both ways. If you beat the rows tighter, the pattern gets shorter.' if ratio == 1 else
              f'This carpet has more rows than columns: for every 10 columns, {ratio * 10:.0f} rows fill the same length.']
    for l in lines:
        y -= 6.5
        T(15, y, '-  ' + l)
    c.showPage()

    T(15, 277, 'Page map' + (' (left half)' if half else ''), 18, 1)
    T(15, 269, 'Start with page A1 at the bottom left. Each box is one chart page.')
    k = min(250 / HV, 175 / CW)
    kr = k / ratio
    x0, y0 = (210 - CW * k) / 2, 262 - HV * k
    small = COLS * k < 11
    c.drawImage(ImageReader(Image.fromarray(RGB[A[:, :CW]]).resize((CW * 3, round(HV * 3)), 0)), x0 * mm, y0 * mm, CW * k * mm, HV * k * mm)
    pages = [(i, j, i * COLS, min(CW, (i + 1) * COLS), j * RP, min(H, (j + 1) * RP)) for j in range(NY) for i in range(NX)]
    for i, j, a, b, p, q in pages:
        c.setStrokeColorRGB(1, 1, 1); c.setLineWidth(1.2)
        c.rect((x0 + a * k) * mm, (y0 + p * kr) * mm, (b - a) * k * mm, (q - p) * kr * mm)
        cx, cy = x0 + (a + b) / 2 * k, y0 + (p + q) / 2 * kr
        c.setFillColorRGB(1, 1, 1)
        c.roundRect((cx - (3.4 if small else 4.5)) * mm, (cy - (1.8 if small else 2.6)) * mm, (6.8 if small else 9) * mm, (3.6 if small else 5.4) * mm, 1 * mm, 0, 1)
        T(cx, cy - (.9 if small else 1.4), name(i, j), 6.5 if small else 9, 1, 'c')
        if i == 0:
            T(x0 - 2, y0 + p * kr + .5, str(p + 1), 7, 0, 'r')
    c.showPage()

    up = A[::-1]  # row 0 = bottom of the carpet
    X, Y = 17, 11
    pale = RGB * .72 + 255 * .28
    white = pale @ LUMA < 140
    pale8 = np.uint8(pale.round())
    for i, j, a, b, p, q in pages:
        T(X, 290.5, name(i, j), 13, 1)
        T(X + 14, 290.5, f'Columns {a + 1}-{b}   Rows {p + 1}-{q}' + ('   (last column = centre)' if half and W % 2 and b == CW else ''), 9)
        T(200, 290.5, 'Row 1 is at the bottom', 8, 0, 'r')
        w_, h_ = (b - a) * CELL * mm, (q - p) * CH * mm
        # one small picture for the squares, enlarged 8 times so that no PDF reader blurs it
        sq = np.kron(up[p:q, a:b][::-1], np.ones((8, 8), np.uint8)).astype(np.uint8)
        c.drawImage(ImageReader(Image.fromarray(pale8[sq])), X * mm, Y * mm, w_, h_)
        fs = min(5.4, CH * 2.5)
        for w in (False, True):  # dark letters, then white ones; each row is one line of text
            t = c.beginText()
            t.setFont('Courier-Bold', fs)
            t.setCharSpace(CELL * mm - .6 * fs)
            t.setFillColorRGB(*((1, 1, 1) if w else (.1, .1, .1)))
            for r in range(p, q):
                line = ''.join(code[v] if white[v] == w else ' ' for v in up[r, a:b]).rstrip()
                if line.strip():
                    t.setTextOrigin((X + .5 * CELL) * mm - .3 * fs, (Y + (r - p + .5) * CH) * mm - fs * .3)
                    t.textOut(line)
            t.setCharSpace(0)
            c.drawText(t)
        for v in range(a, b + 1):
            m = v % 10 == 0
            c.setStrokeColorRGB(*((0,) * 3 if m else (.35,) * 3)); c.setLineWidth(.9 if m else .15)
            px = X + (v - a) * CELL
            c.line(px * mm, Y * mm, px * mm, (Y + (q - p) * CH) * mm)
            if m and v > a:
                T(px - CELL / 2, Y - 3.5, str(v), 6.5, 0, 'c'); T(px - CELL / 2, Y + (q - p) * CH + 1.2, str(v), 6.5, 0, 'c')
        for v in range(p, q + 1):
            m = v % 10 == 0
            c.setStrokeColorRGB(*((0,) * 3 if m else (.35,) * 3)); c.setLineWidth(.9 if m else .15)
            py = Y + (v - p) * CH
            c.line(X * mm, py * mm, (X + (b - a) * CELL) * mm, py * mm)
            if m and v > p:
                T(X - 1.2, py - CH + .3, str(v), 6.5, 0, 'r')
        T(X, 2.8, '   '.join(f"{q_['code']} {q_['name']}" for q_ in pal), 6.5)
        c.showPage()
    c.save()
    return len(pages) + 3


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', type=Path)
    ap.add_argument('--version', help='name of an entry under "versions" in carpet.json, for example completed')
    a = ap.parse_args()
    f, rec, end = a.folder, io.load(a.folder), ''
    file = rec['map']['file']
    if a.version:
        v = rec['versions'][a.version]
        file, end = v['file'], '-' + a.version
        rec['name'] += f' ({a.version})'
    A = io.read_map(f / file, rec['palette'])
    for d in ('restored', 'chart'):
        (f / d).mkdir(exist_ok=True)
    pic = restored(A, io.rgb(rec['palette']), rec['map'].get('rows_per_column', 1))
    Image.fromarray(pic).save(f / 'restored' / f'restored{end}.jpg', quality=88, optimize=True)
    print('chart pages:', chart(f / 'chart' / f'weaving-chart{end}.pdf', rec, A, pic))


if __name__ == '__main__':
    main()
