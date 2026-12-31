#!/usr/bin/env python3
"""Restore a carpet whose left and right halves mirror each other, using pipeline/settings.json.

  python tools/map_mirror.py --merge carpets/ID    step 1: straighten and merge the halves, show wool colours
  python tools/map_mirror.py carpets/ID ...        steps 1 and 2: also write map/knot-map.png

settings.json
  points    rows from top to bottom; each has 5 photo points [x, y]:
            left edge, left field edge, mirror line, right field edge, right edge
  knot      photo pixels per knot
  favour    below 1 trusts the left half more, above 1 the right half (default 0.8)
  four      true if the points cover only the lower half, which is then also mirrored upwards
  wools     {letter: [name, weaving colour, [[L, a, b], ...]]}, colours as seen in the merged half
  outline   letter forced on thin dark lines (optional), with line strength outline_from (default 6)
  smallest, flecks, areas, edge, redrawn   as in map_direct.py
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
from carpetkit.fuse import S, load_lab, to_bgr
from carpetkit.knots import classify, clean, drop_flecks, vote
from carpetkit.mirror import grid_warp, merge_pair


def merge(folder, s):
    rec = io.load(folder)
    lab = load_lab(folder / rec['original']['file'])
    P = np.float64(s['points'])  # row, point, xy
    d = lambda a, b: np.hypot(*(P[:, a] - P[:, b]).T).mean() / s['knot']
    side, inner = (d(0, 1) + d(4, 3)) / 2, (d(1, 2) + d(3, 2)) / 2
    half = round(side + inner) + 1
    kx = (0, side, half - .5)
    step = np.hypot(*(P[1:] - P[:-1]).transpose(2, 0, 1)).mean(1) / s['knot']
    ky = np.r_[0, np.cumsum(step)]
    h = round(ky[-1])
    ky = ky * h / ky[-1]
    M = 6
    a = grid_warp(lab, P[:, [0, 1, 2], 0], P[:, [0, 1, 2], 1], kx, ky, half, h, M)
    b = grid_warp(lab, P[:, [4, 3, 2], 0], P[:, [4, 3, 2], 1], kx, ky, half, h, M)
    m, bb, _ = merge_pair(a, b, favour=s.get('favour', .8))
    cut = lambda t: t[M * S:-M * S, M * S:-M * S]
    (folder / 'matched').mkdir(exist_ok=True)
    for n, t in (('left-half', a), ('right-half-turned', bb), ('merged-half', m)):
        q = to_bgr(cut(t))
        k = min(1, 2400 / q.shape[0])
        cv2.imwrite(str(folder / 'matched' / f'{n}.jpg'), cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return cut(m), half, h


def colours(m):
    from scipy.cluster.vq import kmeans2
    q = cv2.blur(m, (3, 3))[2::4, 2::4].reshape(-1, 3)
    np.random.seed(3)
    c, l = kmeans2(q * [1, 1.3, 1.5], 24, minit='++', iter=50)
    n = np.bincount(l, minlength=24)
    print('  ', ' '.join(str((*[int(round(v)) for v in c[i] / [1, 1.3, 1.5]], round(float(100 * n[i] / n.sum()), 1))) for i in np.argsort(-n)))


def build(folder, only_merge=False):
    s = json.loads((folder / 'pipeline' / 'settings.json').read_text(encoding='utf-8'))
    m, w, h = merge(folder, s)
    if only_merge:
        print(folder.name, w, 'x', h, 'knots in the half')
        return colours(m)
    code = list(s['wools'])
    anchors = [(i, *a) for i, k in enumerate(code) for a in s['wools'][k][2]]
    line = code.index(s['outline']) if s.get('outline') else None
    c = vote(classify(m, anchors, line, s.get('outline_from', 6)), (np.arange(w) + .5) * S, (np.arange(h) + .5) * S, line, len(code))
    clean(c, s.get('smallest', 3), 2, len(code))
    for a, to, largest, share in s.get('flecks', []):
        drop_flecks(c, [code.index(k) for k in a], code.index(to), largest, share)
    for (x0, y0, x1, y1), a, to, largest, share in s.get('areas', []):
        part = c[y0:y1, x0:x1].copy()
        drop_flecks(part, [code.index(k) for k in a], code.index(to), largest, share)
        c[y0:y1, x0:x1] = part
    if s.get('four'):
        c = np.concatenate([c[::-1], c[1:]])
    c = np.concatenate([c, c[:, :-1][:, ::-1]], 1)
    if s.get('edge'):
        c[:1] = c[-1:] = c[:, :1] = c[:, -1:] = code.index(s['edge'])
    rec = io.load(folder)
    rec['palette'] = [{'code': k, 'name': v[0], 'hex': '#' + v[1].upper()} for k, v in s['wools'].items()]
    rec['map'] = {'file': 'map/knot-map.png', 'grid': f"Design grid: one knot is {s['knot']} photo pixels. Not a count of the original knots.", 'redrawn_by_rule': s.get('redrawn', [])}
    H, W = cv2.imread(str(folder / rec['original']['file'])).shape[:2]
    P = np.float64(s['points'])
    top = P[0, :, 1].mean() if not s.get('four') else 2 * P[0, :, 1].mean() - P[-1, :, 1].mean()
    rec['original']['carpet_box'] = [round(float(min(1, max(0, v))), 4) for v in (P[:, 0, 0].mean() / W, top / H, P[:, 4, 0].mean() / W, P[-1, :, 1].mean() / H)]
    rec['status'] = 'charted'
    (folder / 'map').mkdir(exist_ok=True)
    Image.fromarray(io.rgb(rec['palette'])[c]).save(folder / rec['map']['file'], optimize=True)
    io.save(folder, rec)
    print(folder.name, c.shape[1], 'x', c.shape[0], 'knots, map', io.map_sha256(c)[:16])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folders', nargs='+', type=Path)
    ap.add_argument('--merge', action='store_true')
    a = ap.parse_args()
    for f in a.folders:
        build(f, a.merge)
