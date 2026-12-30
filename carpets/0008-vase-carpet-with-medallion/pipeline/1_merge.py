"""Step 1: straighten both halves of the carpet, borders included, and merge them."""
import cv2
import numpy as np

import geometry as G
from carpetkit.fuse import S, to_bgr
from carpetkit.mirror import grid_warp, merge_pair

lab = G.photo()
M = 6
a, b = (grid_warp(lab, *s, G.KX, G.KY, G.HALF, G.HEIGHT, M) for s in (G.LEFT, G.RIGHT))
m, bb, _ = merge_pair(a, b, favour=.8)
cut = lambda t: t[M * S:-M * S, M * S:-M * S]
np.save(G.WORK / 'half.npy', cut(m))
for n, t in (('left-half', a), ('right-half-turned', bb), ('merged-half', m)):
    cv2.imwrite(str(G.HERE / 'matched' / f'{n}.jpg'), to_bgr(cut(t)), [cv2.IMWRITE_JPEG_QUALITY, 90])
print('mean difference between the halves', round(float(np.linalg.norm(a - bb, axis=2).mean()), 1))
