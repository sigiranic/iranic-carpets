"""Read this fragment from the photo and write map/knot-map.png.

Left and right have the same shapes in different colours, so nothing is mirrored.
photo-stitched.png was joined from close-ups of the museum photo with carpetkit/stitch.py.
"""
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1]))
from carpetkit import io
from carpetkit.fuse import load_lab
from carpetkit.knots import absorb, clean, one_shade
from carpetkit.weave import hide_bare_warps, nearest, read_carpet, square_up

THREAD = 2.95  # pixels between visible threads; rows are assumed to be the same
LINES = [[(90, 78), (800, 88), (1600, 105)], [(100, 200), (700, 205), (1200, 218), (1600, 228)],
         [(100, 1325), (500, 1325), (1150, 1325), (1600, 1320)], [(100, 2325), (850, 2325), (1600, 2320)]]
N, D, G, T, S, Y, I, O, P, R, W = range(11)
ANCHORS = [(N, 8, 0, -6), (N, 13, 0, -4), (N, 5, 0, -3), (N, 11, 1, -7), (D, 18, -5, -10), (D, 23, -6, -12), (D, 14, -4, -9), (G, 18, -7, -3), (G, 22, -7, 1), (G, 28, -6, 3), (G, 25, -8, 0),
           (T, 34, -8, 0), (T, 37, -7, 2), (T, 31, -8, -2), (S, 32, -4, 10), (S, 36, -4, 12), (S, 29, -3, 9), (Y, 36, 11, 28), (Y, 41, 11, 29), (Y, 41, 4, 25), (Y, 32, 10, 23),
           (I, 47, 4, 18), (I, 53, 4, 19), (I, 42, 4, 17), (I, 58, 3, 18), (O, 39, 18, 25), (O, 43, 18, 26), (O, 35, 17, 22), (P, 37, 13, 16), (P, 34, 16, 16), (P, 42, 17, 17),
           (R, 25, 21, 14), (R, 21, 22, 13), (R, 28, 22, 15), (W, 20, 10, 11), (W, 24, 9, 12), (W, 16, 8, 8), (W, 28, 8, 13)]
# places where the pile is gone but the wool can be told: left, top, right, bottom in photo pixels
KEEP = [(140, 840, 400, 1130, P), (230, 1770, 500, 2020, None)]

photo = HERE / 'pipeline' / 'photo-stitched.png'
im = cv2.imread(str(photo))
lab, bare = hide_bare_warps(load_lab(photo))
knots, inside, X, Y_ = read_carpet(im, lab, THREAD, THREAD, LINES, fill=True)
c = nearest(knots, inside, ANCHORS, .2)
c[(knots[..., 0] > 68) & (np.hypot(knots[..., 1], knots[..., 2]) < 10)] = -1
worn = cv2.remap(bare, np.float32(X), np.float32(Y_), cv2.INTER_LINEAR) > .3
worn &= np.isin(c, [I, P, O, W, Y, S]) & (Y_ > 1380)
for x0, y0, x1, y1, wool in KEEP:
    box = (X > x0) & (X < x1) & (Y_ > y0) & (Y_ < y1)
    worn &= ~box
    if wool is not None:
        c[box & np.isin(c, [I, W, O, Y])] = wool
c[worn] = W  # brown wool: the traces left there are brown, and brown rots first
box = (X > 1260) & (X < 1570) & (Y_ > 850) & (Y_ < 1150)
c[box & (c == G)] = D  # the lattice panel is one blue
c, _ = square_up(c)
clean(c, 4, 2, 11)
one_shade(c, [G, T], .75, 14)
one_shade(c, [I, Y], .93, 3)
clean(c, 5, 1, 11)
absorb(c, D, N, 8)
absorb(c, W, I, 8)
absorb(c, G, N, 5)
c[:1] = c[-1:] = c[:, :1] = c[:, -1:] = P
rec = io.load(HERE)
Image.fromarray(io.rgb(rec['palette'])[c]).save(HERE / rec['map']['file'], optimize=True)
print(c.shape[1], 'x', c.shape[0], 'knots, map', io.map_sha256(c)[:16])
