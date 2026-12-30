"""Read every knot of this carpet from the photo and write map/knot-map.png.

photo-stitched.png was joined from close-ups of the museum photo with carpetkit/stitch.py and turned upright.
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

COLUMN, ROW = 3.5, 2.33  # size of one knot in photo pixels
# points along design lines that should be level, top to bottom
LINES = [
    [(66, 485), (182, 485), (546, 489), (795, 489), (922, 480), (1048, 457), (1176, 445), (1298, 433), (1426, 422), (1555, 408), (1682, 398), (1787, 391)],
    [(205, 641), (536, 627), (953, 615), (1390, 576), (1702, 554)],
    [(203, 802), (535, 792), (951, 780), (1392, 748), (1704, 729)],
    [(202, 986), (539, 972), (953, 958), (1393, 937), (1706, 925)],
    [(200, 1163), (537, 1151), (953, 1137), (1392, 1125), (1704, 1118)],
    [(201, 1326), (538, 1326), (956, 1326), (1392, 1321), (1706, 1316)],
    [(202, 1512), (537, 1512), (957, 1517), (1392, 1512), (1705, 1510)],
    [(202, 1692), (536, 1692), (956, 1699), (1391, 1696), (1702, 1694)],
    [(201, 1876), (535, 1876), (957, 1885), (1390, 1883), (1701, 1883)],
    [(206, 2064), (535, 2064), (955, 2076), (1390, 2078), (1700, 2081)],
    [(206, 2267), (538, 2267), (956, 2279), (1391, 2281), (1696, 2281)],
    [(207, 2465), (535, 2465), (954, 2470), (1393, 2481), (1696, 2488)],
    [(209, 2663), (535, 2663), (955, 2668), (1393, 2668), (1696, 2668)],
    [(207, 2861), (531, 2861), (953, 2873), (1392, 2871), (1696, 2868)],
    [(169, 3043), (360, 3038), (530, 3038), (728, 3024), (946, 3038), (1174, 3045), (1385, 3045), (1678, 3043)],
]
# wool colours as they appear in the photo: (number in the palette, L, a, b)
ANCHORS = [(0, 17, 16, 11), (0, 22, 21, 14), (0, 13, 10, 6), (0, 26, 22, 15), (1, 28, 42, 29), (1, 24, 33, 22),
           (1, 32, 44, 32), (2, 67, -1, 29), (2, 58, 0, 25), (2, 74, -1, 28), (3, 14, 3, 4), (3, 10, 3, 3),
           (4, 17, -4, -5), (4, 15, -2, -4), (4, 22, -5, -7), (5, 26, -9, 2), (5, 32, -10, 2), (5, 21, -6, 1),
           (6, 52, 9, 40), (6, 44, 12, 34)]

photo = HERE / 'pipeline' / 'photo-stitched.png'
knots, inside, _, _ = read_carpet(cv2.imread(str(photo)), load_lab(photo), COLUMN, ROW, LINES)
c = nearest(knots, inside, ANCHORS)
c[(knots[..., 0] > 74) & (np.hypot(knots[..., 1], knots[..., 2]) < 12)] = -1  # museum background
c[c < 0] = 0  # the edges slant: fill up with the ground colour
c, (top, left) = square_up(c)

A, R, I, K, N, G, Y = range(7)
absorb(c, K, A, 6)
absorb(c, G, N, 2)
clean(c, 2, 1)
c = c[17:1349, 5:500]  # without the fringes
c[:, :3] = c[:, -3:] = A
c[:3] = c[-3:] = A

rec = io.load(HERE)
Image.fromarray(io.rgb(rec['palette'])[c]).save(HERE / rec['map']['file'], optimize=True)
print(c.shape[1], 'x', c.shape[0], 'knots, map', io.map_sha256(c)[:16])
