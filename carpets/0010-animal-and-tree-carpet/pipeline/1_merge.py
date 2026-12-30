"""Step 1: straighten both halves, merge them, straighten the borders. Writes work/ and matched/."""
import cv2
import numpy as np

import geometry as G
from carpetkit.fuse import S, to_bgr
from carpetkit.mirror import grid_warp, merge_pair

lab = G.photo()
M = 6
a, b = (grid_warp(lab, *s, G.KX, G.KY, G.HALF, G.FIELD, M) for s in (G.LEFT, G.RIGHT))
m, bb, w = merge_pair(a, b)
cut = lambda t: t[M * S:-M * S, M * S:-M * S]
np.save(G.WORK / 'field.npy', cut(m)); np.save(G.WORK / 'a.npy', cut(a)); np.save(G.WORK / 'b.npy', cut(bb))


def side(st, y0, y1):
    ky = [(s[0] - y0) / (y1 - y0) * G.FIELD for s in st]
    return grid_warp(lab, [(s[1], s[2]) for s in st], [(s[0], s[0]) for s in st], (0, G.SIDE), ky, G.SIDE, G.FIELD)


np.save(G.WORK / 'left.npy', side(G.LEFT_SIDE, 206, 1645))
np.save(G.WORK / 'right.npy', side(G.RIGHT_SIDE, 173, 1669))
kx = (0, G.SIDE, G.SIDE + 265, G.SIDE + G.HALF - .5, G.WIDTH - G.SIDE - 265, G.WIDTH - G.SIDE, G.WIDTH)
np.save(G.WORK / 'top.npy', grid_warp(lab, [[t[0] for t in G.TOP_SIDE]] * 2, [[t[k] for t in G.TOP_SIDE] for k in (1, 2)], kx, (0, G.TOP), G.WIDTH, G.TOP))
for n, t in (('field-left-half', cut(a)), ('field-right-half-turned', cut(bb)), ('field-merged', cut(m))):
    cv2.imwrite(str(G.HERE / 'matched' / f'{n}.jpg'), to_bgr(t), [cv2.IMWRITE_JPEG_QUALITY, 90])
print('mean difference between the halves', round(float(np.linalg.norm(a - bb, axis=2).mean()), 1))
