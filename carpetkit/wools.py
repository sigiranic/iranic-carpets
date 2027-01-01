"""Choose wool colours from a photo: group its colours, brighten them, and give each group the nearest standard wool."""
import cv2
import numpy as np

# letter, name, weaving colour
WOOLS = [('N', 'Navy', '1E2D47'), ('K', 'Blue black', '1B1E26'), ('B', 'Blue', '3C6590'), ('L', 'Light blue', '86A3AE'),
         ('E', 'Teal', '3F7274'), ('G', 'Dark green', '37594A'), ('S', 'Sage', '8C9768'), ('I', 'Ivory', 'EBDDB9'),
         ('C', 'Camel', 'C3A273'), ('Y', 'Gold', 'D0A24A'), ('O', 'Rust orange', 'C4703C'), ('R', 'Madder red', 'A2332F'),
         ('M', 'Crimson', '8C1F38'), ('P', 'Rose', 'CC8272'), ('W', 'Brown', '6A4836'), ('D', 'Dark brown', '3D2A23'), ('V', 'Violet brown', '5D3B4C')]


def _lab(hexes):
    v = np.float32([[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] for h in hexes])[None]
    return cv2.cvtColor(v, cv2.COLOR_RGB2LAB)[0]


def auto_wools(lab, inside=None, groups=26, most=10, least=.008):
    """{letter: [name, hex, [[L, a, b], ...]]} for a Lab photo. `inside` marks the carpet."""
    from scipy.cluster.vq import kmeans2
    s = cv2.blur(np.float32(lab), (3, 3))[2::5, 2::5].reshape(-1, 3)
    if inside is not None:
        s = s[inside[2::5, 2::5].ravel()]
    w = np.float32([1, 1.3, 1.5])
    c, l = kmeans2(s * w, groups, minit='++', iter=60, seed=3)
    n = np.bincount(l, minlength=groups) / len(l)
    c /= w
    lo, hi = np.percentile(s[:, 0], [2, 98])
    gain = min(2.4, (88 - 13) / max(20, hi - lo))
    light = s[s[:, 0] >= np.percentile(s[:, 0], 96)]
    light = light[np.hypot(light[:, 1], light[:, 2]) <= np.percentile(np.hypot(light[:, 1], light[:, 2]), 60)]
    sat = (1 + .75 * (gain - 1)) * 1.12  # old wool is darker and duller
    cast = np.median(light[:, 1:], 0) * sat - [2, 17]  # the palest wool is undyed ivory; a stronger tint is the lamp or age
    cast = np.clip(cast, [-6, -4], [12, 22])
    L = 13 + (c[:, 0] - lo) * gain
    fresh = np.c_[L, c[:, 1:] * sat - cast * np.clip(L / 88, .25, 1)[:, None]]
    std = _lab([x[2] for x in WOOLS])
    d = (((fresh[:, None] - std[None]) * [.8, 1.25, 1.25]) ** 2).sum(2)
    near = d.argmin(1)
    share = np.bincount(near, n, len(WOOLS))
    keep = [i for i in np.argsort(-share)[:most] if share[i] >= least]
    near = np.array(keep)[d[:, keep].argmin(1)]
    share = np.bincount(near, n, len(WOOLS))
    return {WOOLS[i][0]: [WOOLS[i][1], WOOLS[i][2], [[int(round(v)) for v in c[j]] for j in np.argsort(-n) if near[j] == i and n[j] > 0]]
            for i in sorted(keep, key=lambda i: -share[i])}
