"""Straighten repeats of a pattern, align them with each other, and merge them.

All tiles are float32 CIE Lab images, S pixels per knot, with a margin of M knots.
"""
import cv2
import numpy as np

S = 4   # pixels per knot while working
M = 10  # margin around every tile, in knots, so edges align on real pattern


def load_lab(path):
    im = cv2.imread(str(path))
    if im is None:
        raise FileNotFoundError(path)
    return cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)


def to_bgr(t):
    return (np.clip(cv2.cvtColor(t, cv2.COLOR_LAB2BGR), 0, 1) * 255).astype(np.uint8)


def quad(lab, q, w, h):
    """Straighten the four-cornered photo area q into a w x h knot tile.

    The order of the corners decides mirroring: list them so that every copy
    comes out in the same orientation.
    """
    d = np.float32([[0, 0], [w * S, 0], [w * S, h * S], [0, h * S]]) + M * S
    H = cv2.getPerspectiveTransform(np.float32(q), d)
    return cv2.warpPerspective(lab, H, ((w + 2 * M) * S, (h + 2 * M) * S),
                               flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def _lin(x, xs, ys):
    y = np.interp(x, xs, ys)
    y = np.where(x < xs[0], ys[0] + (x - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0]), y)
    return np.where(x > xs[-1], ys[-1] + (x - xs[-1]) * (ys[-1] - ys[-2]) / (xs[-1] - xs[-2]), y)


def border_cell(lab, stations, i, w, h, vertical):
    """Straighten one border motif.

    stations: (position along, outer edge, inner edge), alternating
    boundary, centre, boundary, ... ; i is the index of the centre.
    Outer edge always ends up at the top of the tile.
    """
    s = stations[i - 1:i + 2]
    u = np.arange(-M * S, (w + M) * S) / S
    q = np.arange(-M * S, (h + M) * S) / S
    t = _lin(u, [0, w / 2, w], [k[0] for k in s])
    a = [k[0] for k in stations]
    o = np.interp(t, a, [k[1] for k in stations])
    n = np.interp(t, a, [k[2] for k in stations])
    across = o[None] + (n - o)[None] * (q / h)[:, None]
    along = np.repeat(t[None], len(q), 0)
    X, Y = (across, along) if vertical else (along, across)
    return cv2.remap(lab, X.astype(np.float32), Y.astype(np.float32),
                     cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def with_mirrors(tiles):
    return tiles + [t[:, ::-1].copy() for t in tiles]


def _grey(t):
    # red and blue can be equally dark, so brightness alone is not enough
    g = t[..., 0] * 1.6 + t[..., 1] * .9 + t[..., 2] * .5 + 20
    return np.clip(g, 0, 255).astype(np.uint8)


def align(ref, t, smooth=7):
    """Bend tile t so that it lies on ref (dense optical flow, coarse to fine)."""
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    d.setFinestScale(1)
    d.setVariationalRefinementIterations(10)
    f = None
    for s in (9, 5, 3):
        f = d.calc(_grey(cv2.GaussianBlur(ref, (0, 0), s)), _grey(cv2.GaussianBlur(t, (0, 0), s)), f)
    f = cv2.GaussianBlur(f, (0, 0), smooth)  # cloth bends smoothly
    h, w = t.shape[:2]
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(t, X + f[..., 0], Y + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def fuse(tiles, ref=0, rounds=4, soft=9.):
    """Weighted median of all aligned tiles. Worn areas disagree and lose weight."""
    m = tiles[ref]
    for k in range(rounds):
        A = np.stack([align(m, t) for t in tiles])
        med = np.median(A, 0) if k else .5 * np.median(A, 0) + .5 * A[ref]
        D = np.stack([cv2.GaussianBlur(np.linalg.norm(a - med, axis=2), (0, 0), 5) for a in A])
        w = np.exp(-(D / soft) ** 2) + 1e-4
        o = np.zeros_like(med)
        for c in range(3):
            i = np.argsort(A[..., c], 0)
            v = np.take_along_axis(A[..., c], i, 0)
            ww = np.cumsum(np.take_along_axis(w, i, 0), 0)
            j = (ww >= ww[-1] * .5).argmax(0)[None]
            o[..., c] = np.take_along_axis(v, j, 0)[0]
        m = o
    return m
