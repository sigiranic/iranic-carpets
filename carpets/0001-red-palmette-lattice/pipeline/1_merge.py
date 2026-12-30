"""Step 1: cut out every repeat, straighten, align and merge. Writes work/*.npy and matched/."""
import cv2
import numpy as np

from geometry import B, F, HERE, L, R, T, WORK, lab
from carpetkit.fuse import M, S, align, border_cell, fuse, quad, to_bgr, with_mirrors


def sheet(tiles, cols):
    t = [to_bgr(x)[M * S:-M * S, M * S:-M * S] for x in tiles]
    t = [np.pad(x, ((4, 4), (4, 4), (0, 0)), constant_values=255) for x in t]
    return np.vstack([np.hstack(t[i:i + cols]) for i in range(0, len(t), cols)])


def cells(sides, w):
    return with_mirrors([border_cell(lab, s, i, w, 95, v) for s, i, v in sides])


HA = cells([(B, 3, 0), (B, 1, 0), (B, 5, 0), (T, 3, 0), (T, 5, 0), (T, 1, 0)], 149)
VA = cells([(L, 5, 1), (L, 1, 1), (L, 9, 1), (R, 5, 1), (R, 9, 1), (R, 1, 1)], 129)
VB = cells([(L, 3, 1), (L, 7, 1), (L, 11, 1), (R, 3, 1), (R, 7, 1), (R, 11, 1)], 130)
CO = [quad(lab, q, 95, 95) for q in (
    [(1318, 50), (1123, 50), (1123, 245), (1318, 245)], [(52, 64), (255, 64), (255, 242), (52, 242)],
    [(46, 2001), (258, 2001), (258, 1838), (46, 1838)], [(1314, 1998), (1143, 1998), (1143, 1835), (1314, 1835)])]
CO += [x.transpose(1, 0, 2).copy() for x in CO]
# the field is one unit repeated 8 times: 4 down, mirrored left and right
FI = [quad(lab, [F[a][1], F[a][s], F[b][s], F[b][1]], 195, 180)
      for a, b in ((1, 2), (3, 2), (1, 0), (3, 4)) for s in (0, 2)]

merged = {}
for name, tiles, cols in (('HA', HA, 3), ('VA', VA, 3), ('VB', VB, 3), ('CO', CO, 4), ('FI', FI, 4)):
    merged[name] = u = fuse(tiles)
    np.save(WORK / f'{name}.npy', u)
    # mirrored copies are left out of the sheets
    own = tiles if name == 'FI' else tiles[:4] if name == 'CO' else tiles[:6]
    label = {'HA': 'border-horizontal', 'VA': 'border-side-a', 'VB': 'border-side-b', 'CO': 'corner', 'FI': 'field'}[name]
    cv2.imwrite(str(HERE / 'matched' / f'{label}-repeats.jpg'), sheet(own, cols), [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(str(HERE / 'matched' / f'{label}-merged.png'), sheet([u], 1))

# The large medallion is sharp in the upper half and worn in the lower half:
# merge it again from the four good copies only.
good = [quad(lab, [F[a][1], F[a][s], F[b][s], F[b][1]], 195, 180) for a, b in ((1, 2), (1, 0)) for s in (0, 2)]
m = merged['FI']
for k in range(3):
    A = [align(m, align(merged['FI'], t)) if k == 0 else align(m, t) for t in good]
    med = np.median(np.stack(A), 0)
    m = (med if k else .6 * A[0] + .4 * med).astype(np.float32)
np.save(WORK / 'FM.npy', m)
