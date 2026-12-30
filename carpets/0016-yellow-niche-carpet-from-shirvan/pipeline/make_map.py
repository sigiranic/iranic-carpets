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
from carpetkit.knots import absorb, clean, drop_flecks, flood_ground, refill_leaks, refill_motif
from carpetkit.weave import nearest, read_carpet, square_up

COLUMN, ROW = 7.48, 5.28  # size of one knot in photo pixels
# points along design lines that should be level, top to bottom (not needed: the rows can be followed)
LINES = None
# wool colours as they appear in the photo: (number in the palette, L, a, b)
ANCHORS = [(0, 50, 6, 30), (0, 57, 6, 32), (0, 42, 7, 27), (0, 54, 8, 36), (0, 48, 5, 26), (1, 58, 3, 24),
           (1, 66, 2, 24), (1, 70, 2, 24), (2, 14, 4, 7), (2, 22, 5, 12), (2, 28, 6, 15), (3, 47, 21, 33),
           (3, 37, 23, 30), (3, 32, 19, 26), (3, 43, 18, 28), (4, 45, -6, 9), (4, 52, -3, 13), (4, 41, -5, 10),
           (4, 36, -4, 8), (5, 45, 0, 20), (5, 39, 1, 19), (5, 51, -1, 20)]

photo = HERE / 'pipeline' / 'photo-stitched.png'
knots, inside, _, _ = read_carpet(cv2.imread(str(photo)), load_lab(photo), COLUMN, ROW, LINES)
c = nearest(knots, inside, ANCHORS)
c[(knots[..., 0] > 74) & (np.hypot(knots[..., 1], knots[..., 2]) < 12)] = -1  # museum background

c, (top, left) = square_up(c)

Y, I, K, R, B, G = range(6)
light = knots[top:, left:][:c.shape[0], :c.shape[1], 0]
absorb(c, G, Y, 8)
# worn olive and blue medallions, found by their red outlines: (row, column), colour
for centre, wool in (((96, 91), G), ((95, 201), G), ((192, 150), G), ((306, 95), G), ((306, 201), G), ((429, 145), G), ((498, 147), G), ((228, 200), B)):
    refill_motif(c, light, centre, (23, 25), R, wool, I)
flood_ground(c, (72, 512, 68, 227), Y, [I], [K, R, B, G])
# ivory medallions and the feet of the niche have gaps in their outline, so the flood got in
for centre, half in (((390, 197), (21, 23)), ((390, 96), (21, 23)), ((465, 98), (21, 23)), ((464, 192), (21, 23)), ((164, 97), (9, 20)), ((161, 195), (9, 20))):
    refill_leaks(c, centre, half, K, Y, I)
drop_flecks(c, [G, B], Y, 6, .7)
c = c[4:576, 3:289]  # without the woven ends and the overcast sides
c[:2] = c[-2:] = c[:, :1] = c[:, -1:] = K

rec = io.load(HERE)
Image.fromarray(io.rgb(rec['palette'])[c]).save(HERE / rec['map']['file'], optimize=True)
print(c.shape[1], 'x', c.shape[0], 'knots, map', io.map_sha256(c)[:16])
