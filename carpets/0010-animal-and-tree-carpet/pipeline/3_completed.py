"""Step 3: a second version with a lower border. The surviving map is not changed.

A complete carpet would have had a border on all four sides. This one is cut through
its flowers, so the real lower border lay further down and its place is not known.
Here the top border is turned over and set at the cut edge. This is an addition.
"""
import numpy as np
from PIL import Image

import geometry as G
from carpetkit import io

rec = io.load(G.HERE)
A = io.read_map(G.HERE / rec['map']['file'], rec['palette'])
A = np.concatenate([A, A[:G.TOP][::-1]])
v = rec['versions']['completed']
Image.fromarray(io.rgb(rec['palette'])[A]).save(G.HERE / v['file'], optimize=True)
print(A.shape[1], 'x', A.shape[0], 'knots, map', io.map_sha256(A)[:16])
