"""Step 0: join six close-ups of the museum photo into photo-stitched.png.

The full-size file could not be downloaded, so the photo was captured in overlapping
tiles from the museum's image page. Only needed again if new tiles are made:

  python 0_stitch.py TILE1.png ... TILE6.png     in the order of BOXES
"""
import sys

import cv2

from geometry import HERE
from carpetkit.stitch import knot_pitch, stitch

BOXES = [(0, 0), (625, 0), (1250, 0), (0, 477), (625, 477), (1250, 477)]  # left, top in viewer pixels
TILE_HEIGHT, VIEW_HEIGHT, FULL_SIZE = 510, 992, (3400, 1757)

if __name__ == '__main__':
    ims = [cv2.imread(f) for f in sys.argv[1:]]
    if len(ims) != len(BOXES) or any(i is None for i in ims):
        sys.exit(__doc__)
    tiles = [(im, x, y, im.shape[1] * TILE_HEIGHT / im.shape[0], TILE_HEIGHT) for im, (x, y) in zip(ims, BOXES)]
    photo, _ = stitch(tiles, VIEW_HEIGHT, FULL_SIZE)
    cv2.imwrite(str(HERE / 'pipeline' / 'photo-stitched.png'), photo)
    print('thread spacing in pixels', knot_pitch(photo[200:1600, 250:3150]))
