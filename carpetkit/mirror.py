"""Restoring a carpet that has only two copies of its design: a left and a right half."""
import cv2
import numpy as np

from .fuse import S, align


def grid_warp(lab, px, py, kx, ky, w, h, margin=0):
    """Straighten an area through a grid of measured points.

    px, py: photo positions, one row per ky and one column per kx.
    kx, ky: the knot numbers those points should get. Returns a tile of w x h knots.
    """
    px, py = np.float64(px), np.float64(py)
    u = np.arange(-margin * S, (w + margin) * S) / S
    v = np.arange(-margin * S, (h + margin) * S) / S

    def ext(t, a, b):  # linear, also past the last point
        r = np.interp(t, a, b)
        r = np.where(t < a[0], b[0] + (t - a[0]) * (b[1] - b[0]) / (a[1] - a[0]), r)
        return np.where(t > a[-1], b[-1] + (t - a[-1]) * (b[-1] - b[-2]) / (a[-1] - a[-2]), r)

    def spread(p):
        rows = np.stack([ext(u, kx, r) for r in p])
        i = np.clip(np.searchsorted(ky, v, 'right') - 1, 0, len(ky) - 2)
        f = ((v - np.take(ky, i)) / (np.take(ky, i + 1) - np.take(ky, i)))[:, None]
        return (rows[i] * (1 - f) + rows[i + 1] * f).astype(np.float32)

    return cv2.remap(lab, spread(px), spread(py), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def wear(t):
    """How ragged the pile looks: worn areas show light threads between dark pile."""
    m = np.stack([cv2.medianBlur(np.clip(t[..., c] + (0 if c == 0 else 100), 0, 255).astype(np.uint8), 9).astype(np.float32)
                  - (0 if c == 0 else 100) for c in range(3)], -1)
    return cv2.GaussianBlur(np.linalg.norm(t - m, axis=2), (0, 0), 2.5 * S)


def merge_pair(a, b, rounds=2, power=6, favour=.65, smooth=14):
    """Lay b on a and take, place by place, the less worn copy. Returns (merged, aligned b, weight of a).

    a is the sharper copy: it is used wherever both agree, and below 1 `favour`
    lets b win only where a is clearly more worn. Averaging would blur outlines.
    """
    ref = a
    for _ in range(rounds):
        bb = align(ref, b, smooth)
        wa, wb = favour * wear(a) + .5, wear(bb) + .5
        w = (wb ** power / (wa ** power + wb ** power))[..., None]
        near = np.exp(-(cv2.GaussianBlur(np.linalg.norm(a - bb, axis=2), (0, 0), 2) / 9) ** 2)[..., None]
        w = w * (1 - near) + near
        # a light thread in one copy and dark pile in the other: the dark one is the wool
        dark = (np.minimum(a[..., 0], bb[..., 0]) < 24) & (np.abs(a[..., 0] - bb[..., 0]) > 12)
        blob = cv2.erode(cv2.GaussianBlur(np.maximum(a[..., 0], bb[..., 0]), (0, 0), 1), np.ones((2 * S + 1, 2 * S + 1)))
        thin = (dark & (blob < 26))[..., None]
        m = a * w + bb * (1 - w)
        m = np.where(thin, np.where((a[..., 0] < bb[..., 0])[..., None], a, bb), m).astype(np.float32)
        ref = m
    return m, bb, w[..., 0]
