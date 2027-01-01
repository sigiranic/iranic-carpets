#!/usr/bin/env python3
"""Read a carpet knot by knot from a sharp photo, using pipeline/settings.json.

  python tools/map_direct.py --measure carpets/ID     knot size in pixels and wool colours, to write the settings
  python tools/map_direct.py carpets/ID ...           write map/knot-map.png

settings.json
  column, row   size of one knot in photo pixels
  turn          clockwise quarter turns to put the carpet upright (default 0)
  follow_columns  false if the threads cannot be followed; the grid is then straight
  follow_rows   false if the rows are too faint to follow; then they are spaced evenly
  lines         points along design lines that should be level, only with follow_rows false
  wools         (left out: chosen by carpetkit/wools.py and written here) {letter: [name, weaving colour, [[L, a, b], ...]]}, colours as seen in the photo
  trim          knots to cut off: [top, right, bottom, left], for fringes and woven ends
  flecks        [[from letters, to letter, largest size, share], ...] worn spots given back to the ground
  areas         the same, inside [left, top, right, bottom] in knots of the finished map
  dark          true if the ground is nearly black, so that only the studio background is cut away
  smallest      stray patches below this size take their neighbours' colour (default 2)
  from_edge     [[letters, to letter, largest], ...] patches touching the rim, where the woven end shows
  corners       [[x, y] x 4] top left, top right, bottom right, bottom left of the part to read, in the turned photo.
                Straightens a photo taken at a slant, or picks one part of it. Saved as matched/straightened.jpg
  size          [width, height] in pixels of that straightened part (default: the size between the corners)
  edge          letter for the outermost knot line (optional)
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io
from carpetkit.fuse import load_lab
from carpetkit.knots import clean, drop_flecks
from carpetkit.wools import auto_wools
from carpetkit.weave import best_pitch, carpet_edges, count_field, nearest, read_carpet, square_up


def load(folder, turn=0):
    photo = folder / io.load(folder)['original']['file']
    im, lab = cv2.imread(str(photo)), load_lab(photo)
    return np.ascontiguousarray(np.rot90(im, -turn)), np.ascontiguousarray(np.rot90(lab, -turn))


def straighten(folder, im, corners, size=None):
    P = np.float32(corners)
    if size is None:
        d = lambda a, b: float(np.hypot(*(P[a] - P[b])))
        size = [round((d(0, 1) + d(3, 2)) / 2), round((d(0, 3) + d(1, 2)) / 2)]
    w, h = size
    im = cv2.warpPerspective(im, cv2.getPerspectiveTransform(P, np.float32([[0, 0], [w, 0], [w, h], [0, h]])), (w, h), flags=cv2.INTER_AREA)
    (folder / 'matched').mkdir(exist_ok=True)
    cv2.imwrite(str(folder / 'matched' / 'straightened.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return im, load_lab(folder / 'matched' / 'straightened.jpg')


def background(lab):
    """The grey or white studio ground around the carpet: colourless, not dark, and joined to the photo's edge."""
    from scipy import ndimage as nd
    b = cv2.GaussianBlur(lab, (0, 0), 2)
    m = (np.hypot(b[..., 1], b[..., 2]) < 11) & (b[..., 0] > 38)
    m |= b[..., 0] < 1.5  # black frame
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7)))
    l, _ = nd.label(np.pad(m, 1, constant_values=1))
    return (l == l[0, 0])[1:-1, 1:-1]


def measure(folder, turn, lo, hi):
    from scipy.cluster.vq import kmeans2
    im, lab = load(folder, turn)
    m = carpet_edges(im, fill=True)
    ys, xs = np.where(m.mean(1) > .4)[0], np.where(m.mean(0) > .4)[0]
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    h, w = ys[-1] - ys[0], xs[-1] - xs[0]
    size = {}
    for axis, name in ((1, 'column'), (0, 'row')):
        votes = []
        for fy in (.25, .5, .75):
            for fx in (.3, .7):
                y, x = int(ys[0] + fy * h), int(xs[0] + fx * w)
                c = g[max(0, y - 280):y + 280, max(0, x - 280):x + 280]
                votes += [(p, round(s, 3)) for s, p in best_pitch(c, lo, hi, axis, .06)[:1]]
        size[name] = votes
    s = cv2.blur(lab, (5, 5))[2::5, 2::5][m[2::5, 2::5]]
    np.random.seed(3)
    c, l = kmeans2(s * [1, 1.3, 1.5], 20, minit='++', iter=50)
    n = np.bincount(l, minlength=20)
    print(folder.name, im.shape[:2], 'carpet', [int(v) for v in (xs[0], ys[0], xs[-1], ys[-1])])
    for k, v in size.items():
        print(' ', k, v)
    print('  colours', ' '.join(str((*[int(round(v)) for v in c[i] / [1, 1.3, 1.5]], round(float(100 * n[i] / n.sum()), 1))) for i in np.argsort(-n)))


def build(folder):
    s = json.loads((folder / 'pipeline' / 'settings.json').read_text(encoding='utf-8'))
    rec = io.load(folder)
    im, lab = load(folder, s.get('turn', 0))
    rec['original'].pop('straight', None)
    if s.get('corners'):
        im, lab = straighten(folder, im, s['corners'], s.get('size'))
        rec['original']['straight'] = 'matched/straightened.jpg'
    if 'wools' not in s:
        s['wools'] = auto_wools(lab, ~background(lab))
        (folder / 'pipeline' / 'settings.json').write_text(json.dumps(s, indent=1) + '\n', encoding='utf-8')
    code = list(s['wools'])
    anchors = [(i, *a) for i, k in enumerate(code) for a in s['wools'][k][2]]
    lines = s.get('lines')
    if not s.get('follow_rows', True) and not lines:
        h, w = im.shape[:2]
        lines = [[(0, y), (w, y)] for y in (0, h)]
    knots, inside, X, Y = read_carpet(im, lab, s['column'], s['row'], lines, fill=True, straight=not s.get('follow_columns', True),
                                      mask=np.ones(lab.shape[:2], bool) if s.get('corners') else ~background(lab) if s.get('dark') else None)
    c = nearest(knots, inside, anchors)
    if not s.get('corners'):
        c[cv2.remap(background(lab).astype(np.float32), np.float32(X), np.float32(Y), cv2.INTER_LINEAR, borderValue=1) > .3] = -1
    c, (top, left) = square_up(c)
    t, r, b, l = s.get('trim', [0, 0, 0, 0])
    c = c[t:c.shape[0] - b, l:c.shape[1] - r]
    X, Y = X[top + t:][:c.shape[0], left + l:][:, :c.shape[1]], Y[top + t:][:c.shape[0], left + l:][:, :c.shape[1]]
    n = len(code)
    clean(c, s.get('smallest', 2), 1, n)
    for a, to, largest, share in s.get('flecks', []):
        drop_flecks(c, [code.index(k) for k in a], code.index(to), largest, share)
    for (x0, y0, x1, y1), a, to, largest, share in s.get('areas', []):
        part = c[y0:y1, x0:x1].copy()
        drop_flecks(part, [code.index(k) for k in a], code.index(to), largest, share)
        c[y0:y1, x0:x1] = part
    for a, to, largest in s.get('from_edge', []):
        from scipy import ndimage as nd
        lab_, k_ = nd.label(np.isin(c, [code.index(k) for k in a]))
        rim = np.unique(np.r_[lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]])
        size = nd.sum(lab_ > 0, lab_, range(k_ + 1))
        c[np.isin(lab_, [i for i in rim if i and size[i] <= largest])] = code.index(to)
    if s.get('edge'):
        c[:1] = c[-1:] = c[:, :1] = c[:, -1:] = code.index(s['edge'])
    rec['palette'] = [{'code': k, 'name': v[0], 'hex': '#' + v[1].upper()} for k, v in s['wools'].items()]
    rec['map'] = {'file': 'map/knot-map.png', 'rows_per_column': round(s['column'] / s['row'], 3),
                  'grid': s.get('grid', 'The real knots: columns and rows were followed one by one in the photo.'), 'redrawn_by_rule': s.get('redrawn', [])}
    h, w = im.shape[:2]
    box = [float(np.median(X[:, 0])) / w, float(np.median(Y[0])) / h, float(np.median(X[:, -1])) / w, float(np.median(Y[-1])) / h]
    turn = 0 if s.get('corners') else s.get('turn', 0) % 4
    if not turn:
        rec['original'].pop('turn', None)
    if turn == 1:  # back to the photo as it is stored
        box = [box[1], 1 - box[2], box[3], 1 - box[0]]
    if turn:
        rec['original']['turn'] = 90 * turn
    rec['original']['carpet_box'] = [round(min(1, max(0, v)), 4) for v in box]
    rec['status'] = 'charted'
    (folder / 'map').mkdir(exist_ok=True)
    Image.fromarray(io.rgb(rec['palette'])[c]).save(folder / rec['map']['file'], optimize=True)
    io.save(folder, rec)
    print(folder.name, c.shape[1], 'x', c.shape[0], 'knots, map', io.map_sha256(c)[:16])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folders', nargs='+', type=Path)
    ap.add_argument('--measure', action='store_true')
    ap.add_argument('--turn', type=int, default=0)
    ap.add_argument('--between', nargs=2, type=float, default=(2.4, 11), help='smallest and largest knot size to try')
    a = ap.parse_args()
    for f in a.folders:
        measure(f, a.turn, *a.between) if a.measure else build(f)


if __name__ == '__main__':
    main()
