"""Read every knot of this carpet from the photo and write map/knot-map.png.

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
from carpetkit.knots import absorb, clean, drop_flecks, flood_ground, refill_motif
from carpetkit.weave import nearest, read_carpet, square_up

COLUMN, ROW = 9.44, 4.85  # size of one knot in photo pixels
# points along design lines that should be level, top to bottom
LINES = [
    [(149, 141), (1105, 126), (2043, 126)],
    [(852, 491), (1339, 474)],
    [(564, 1007), (852, 996), (1339, 994), (1610, 1003)],
    [(546, 2772), (1033, 2794), (1592, 2794)],
    [(140, 3128), (1033, 3142), (2007, 3155)],
]
# wool colours as they appear in the photo: (number in the palette, L, a, b)
ANCHORS = [(0, 50, 10, 25), (0, 44, 10, 22), (0, 54, 10, 27), (1, 31, 28, 24), (1, 37, 31, 27), (1, 28, 22, 19),
           (2, 15, 3, -8), (2, 14, 4, -4), (2, 22, 1, -8), (3, 26, 7, 12), (3, 18, 8, 9), (3, 32, 7, 14),
           (3, 15, 5, 5), (4, 43, 22, 21), (4, 50, 19, 22), (5, 64, 3, 20), (5, 54, 4, 16), (5, 72, 2, 16),
           (6, 30, -5, -12), (6, 36, -5, -8), (7, 42, 38, 33)]

photo = HERE / 'pipeline' / 'photo-stitched.png'
knots, inside, _, _ = read_carpet(cv2.imread(str(photo)), load_lab(photo), COLUMN, ROW, LINES)
c = nearest(knots, inside, ANCHORS)
c[(knots[..., 0] > 74) & (np.hypot(knots[..., 1], knots[..., 2]) < 12)] = -1  # museum background

c, (top, left) = square_up(c)

C, R, N, K, P, I, B, O = range(8)
absorb(c, K, C, 2)
absorb(c, P, R, 1)
c = c[11:632]  # without the woven ends
c[:1] = c[-1:] = c[:, :1] = c[:, -1:] = K

rec = io.load(HERE)
Image.fromarray(io.rgb(rec['palette'])[c]).save(HERE / rec['map']['file'], optimize=True)
print(c.shape[1], 'x', c.shape[0], 'knots, map', io.map_sha256(c)[:16])
