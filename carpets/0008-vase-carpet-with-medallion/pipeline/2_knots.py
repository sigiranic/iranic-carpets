"""Step 2: merged half -> knots -> whole carpet. Writes map/knot-map.png."""
import numpy as np
from PIL import Image

import geometry as G_
from carpetkit import io
from carpetkit.fuse import S
from carpetkit.knots import absorb, classify, clean, drop_flecks, one_shade, vote

R, T, N, G, Y, I, P, O, W, D = range(10)  # same order as the palette in carpet.json
# wool colours as they appear in the photo: (colour, L, a, b)
FIELD = [(R, 12, 14, 4), (R, 14, 23, 5), (R, 20, 40, 17), (R, 27, 40, 12), (R, 21, 37, 8), (R, 18, 30, 13), (R, 32, 41, 7), (R, 35, 40, 5), (R, 27, 30, 8), (R, 36, 36, 6),
         (T, 14, -4, -7), (T, 22, -4, -4), (T, 18, -5, -8), (T, 27, -5, -4), (N, 3, 1, -4), (N, 6, 0, -5), (N, 4, 2, 0),
         (G, 24, -3, 7), (G, 20, -5, 4), (G, 31, -3, 10), (G, 14, -4, 2), (Y, 49, 13, 27), (Y, 44, 12, 27), (Y, 54, 11, 30), (I, 58, 8, 19), (I, 51, 6, 17), (I, 65, 6, 19),
         (P, 40, 32, 14), (P, 35, 33, 14), (P, 45, 28, 14), (O, 45, 23, 21), (O, 39, 24, 19), (W, 22, 12, 14), (W, 29, 12, 18), (W, 16, 9, 9), (D, 21, 20, 12), (D, 17, 16, 7), (D, 24, 25, 15)]
BORDER = FIELD + [(T, 8, -1, -10), (T, 11, -2, -10), (T, 10, -3, -7)]

u = np.load(G_.WORK / 'half.npy')
xs, ys = (np.arange(G_.HALF) + .5) * S, (np.arange(G_.HEIGHT) + .5) * S
k = vote(classify(u, FIELD), xs, ys)
b = vote(classify(u, BORDER), xs, ys)
edge = np.ones(k.shape, bool)
edge[77:765, 74:] = False
k[edge] = b[edge]
inner = ~edge
clean(k, 3, 2)
f = k.copy()  # field and border have different grounds, so each is cleaned on its own copy
drop_flecks(f, [P, D, W, O, Y, I], R, 5, .8)   # bare warps in the worn red
one_shade(f, [N, T], .8, 5)
one_shade(f, [Y, O], .8, 5)
absorb(f, D, R, 25)
absorb(f, P, R, 6)
k[inner] = f[inner]
g = k.copy()
drop_flecks(g, [D, W, G, N, P], T, 6, .8)
k[edge] = g[edge]
yy, xx = np.mgrid[:G_.HEIGHT, :G_.HALF]
d = np.minimum(np.minimum(yy, G_.HEIGHT - 1 - yy), xx)
k[(d > 15) & edge & (d < 64) & (k == N)] = T  # the main border has no blue-black, only darker rows of its blue
clean(k, 3, 1)
A = np.concatenate([k, k[:, :-1][:, ::-1]], 1)
A[:1] = A[-1:] = D
A[:, :1] = A[:, -1:] = D
rec = io.load(G_.HERE)
Image.fromarray(io.rgb(rec['palette'])[A]).save(G_.HERE / rec['map']['file'], optimize=True)
print(A.shape[1], 'x', A.shape[0], 'knots, map', io.map_sha256(A)[:16])
