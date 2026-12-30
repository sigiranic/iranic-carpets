"""Step 2: merged tiles -> knots -> whole carpet. Writes map/knot-map.png."""
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

import geometry as G_
from carpetkit import io
from carpetkit.fuse import S
from carpetkit.knots import NB8, absorb, classify, clean, comps, drop_flecks, one_shade, restore_outline, ring, shade_by_mean, vote
from carpetkit.vines import bridge, trace

R, N, B, G, T, Y, I, C, K, P = range(10)  # same order as the palette in carpet.json
# wool colours as they appear in the photo: (colour, L, a, b)
FIELD = [(R, 30, 35, 29), (R, 24, 38, 30), (R, 24, 27, 21), (R, 18, 19, 12), (R, 34, 29, 26), (N, 9, 1, -8), (N, 14, 1, -8), (N, 15, 2, -2), (N, 20, 3, 1),
         (B, 29, -7, -4), (B, 24, -4, -6), (B, 35, -5, -2), (G, 31, -6, 6), (G, 26, -4, 5), (G, 34, -5, 11), (T, 46, -5, 9), (T, 41, -4, 13), (T, 50, -4, 9),
         (Y, 40, 12, 31), (Y, 34, 11, 26), (Y, 48, 11, 31), (I, 53, 4, 20), (I, 46, 5, 18), (I, 58, 3, 19), (I, 49, 7, 24), (C, 45, 13, 25), (C, 38, 10, 21),
         (K, 19, 5, 10), (K, 24, 6, 13), (P, 40, 16, 18), (P, 33, 14, 15), (P, 27, 11, 11)]
BORDER = [(R, 28, 33, 28), (R, 38, 29, 25), (R, 32, 23, 22), (R, 24, 21, 18), (B, 28, -5, -3), (B, 34, -4, 0), (G, 30, -4, 7), (G, 24, -1, 5), (T, 38, -6, 8), (T, 43, -2, 13),
          (Y, 38, 12, 26), (Y, 45, 13, 28), (I, 55, 3, 19), (I, 49, 4, 19), (I, 60, 2, 18), (I, 43, 7, 20), (K, 21, 6, 12), (K, 28, 7, 15), (K, 17, 8, 12)]


def knots(name, anchors, w, h):
    c = classify(np.load(G_.WORK / f'{name}.npy'), anchors)
    return vote(c, (np.arange(w) + .5) * S, (np.arange(h) + .5) * S)


u = np.load(G_.WORK / 'field.npy')
f = knots('field', FIELD, G_.HALF, G_.FIELD)
drop_flecks(f, [K, P, C, I, Y, T, G, B], N, 5)
clean(f, 3, 2)
shade_by_mean(f, u, {I: (52, 5, 19), C: (46, 9, 24), Y: (42, 11, 31)}, 260)
shade_by_mean(f, u, {G: (31, -5, 6), T: (43, -4, 12)}, 200)
shade_by_mean(f, u, {G: (31, -5, 6), B: (30, -6, -3)}, 260)
# both lions are the same wool in the photo; their legs are separate patches
for x0, x1 in ((121, 216), (309, 408)):
    box = np.zeros(f.shape, bool)
    box[426:486, x0:x1] = True
    for y, x in list(comps(f == I)):
        if len(y) > 60 and box[y, x].all():
            f[y, x] = C
one_shade(f, [I, C, Y])
one_shade(f, [G, T])
absorb(f, K, R, 5)
absorb(f, P, R, 4)
absorb(f, K, N, 9)
clean(f, 4, 1)
print('outlines restored:', restore_outline(f, R, [T, G, I, C, Y], N), 'shapes')

# Leaves and vines are one pinkish tan wool. Ivory leaves have a red outline, these do not.
leaf = np.zeros(f.shape, bool)
for y, x in list(comps(np.isin(f, [C, P, I, Y]))):
    r = ring(f, y, x)
    if len(y) < 260 and r[N] >= .72 * r.sum():
        leaf[y, x] = True
f[leaf] = N
vine = trace(u, G_.HALF, G_.FIELD, f == N, light=15.5, red=4.7)
body = nd.binary_opening(leaf, np.ones((2, 2)))
vine = bridge(vine | (leaf & ~body), nd.binary_opening(f != N, np.ones((2, 2))) | body, f == N, 8)
f[(vine | body) & (f == N)] = P
for y, x in list(comps(f == P)):  # what touches nothing and is tiny was a bare thread
    if len(y) < 10:
        f[y, x] = N
field = np.concatenate([f, f[:, :-1][:, ::-1]], 1)


def border(name, w, h):
    k = knots(name, BORDER, w, h)
    clean(k, 3, 2)
    one_shade(k, [I, Y], .85, 8)
    one_shade(k, [G, T])
    absorb(k, K, R, 4)
    return clean(k, 4, 1)


A = np.zeros((G_.HEIGHT, G_.WIDTH), int)
A[G_.TOP:, G_.SIDE:-G_.SIDE] = field
A[:G_.TOP] = border('top', G_.WIDTH, G_.TOP)
A[G_.TOP:, :G_.SIDE] = border('left', G_.SIDE, G_.FIELD)
A[G_.TOP:, -G_.SIDE:] = border('right', G_.SIDE, G_.FIELD)
# The thin stripes between border and field, and the red edge, are drawn by rule
yy, xx = np.mgrid[:G_.HEIGHT, :G_.WIDTH]
top, side = G_.TOP - 1 - yy, G_.SIDE - 1 - np.minimum(xx, G_.WIDTH - 1 - xx)
d = np.maximum(top, side)  # 0 = innermost border knot
A[(d >= 4) & (d <= 6) & (A != R)] = I
for i, c in enumerate((I, G, G, K)):
    A[d == i] = c
A[np.minimum(yy, np.minimum(xx, G_.WIDTH - 1 - xx)) < 2] = R
rec = io.load(G_.HERE)
Image.fromarray(io.rgb(rec['palette'])[A]).save(G_.HERE / rec['map']['file'], optimize=True)
print(A.shape[1], 'x', A.shape[0], 'knots, map', io.map_sha256(A)[:16], np.bincount(A.ravel(), minlength=10))
