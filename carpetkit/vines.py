"""Find thin light vines on a dark ground and close the gaps that wear has made in them."""
import cv2
import numpy as np
from scipy import ndimage as nd

from .fuse import S
from .knots import NB8


def ridge(u, length=7, angles=16):
    """Strength and direction of light lines about one to two knots wide.

    Bare warp threads are also light lines, but always vertical and thinner, so
    near-vertical answers are cut down.
    """
    v = u[..., 0] + .5 * u[..., 1]
    v = np.minimum(v, 34)  # large pale flowers must not outshine the vines
    best, arg = np.full(v.shape, -1e9, np.float32), np.zeros(v.shape, np.int16)
    r = length * S // 2
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    for i in range(angles):
        t = np.pi * i / angles
        along, across = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t)
        env = np.exp(-(along / (.55 * r)) ** 2)
        k = np.exp(-(across / (.62 * S)) ** 2) * env
        side = (np.exp(-((np.abs(across) - 2.1 * S) / (.6 * S)) ** 2)) * env
        f = cv2.filter2D(v, -1, (k / k.sum() - side / side.sum()).astype(np.float32))
        if abs(np.degrees(t) - 90) < 6:
            f *= .6
        m = f > best
        best[m], arg[m] = f[m], i
    return best, arg * np.pi / angles


def thin(m):
    """One-knot-wide centre line of a mask."""
    from skimage.morphology import skeletonize
    return skeletonize(m)


def trace(u, w, h, ground, strong=8, weak=3.6, shortest=7, light=17, red=5.5):
    """Knot mask of the vines. ground: knots where a vine may run.

    A line only counts where the photo shows wool: lighter than `light` and redder
    than `red`. Without that test the filter draws nets between worn threads.
    """
    f, _ = ridge(u)
    b = cv2.GaussianBlur(u, (0, 0), 1.6)
    f = np.where((b[..., 0] > light) & (b[..., 1] > red), f, 0).astype(np.float32)
    g = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    m = (g > weak) & nd.binary_dilation(ground, NB8)
    l, n = nd.label(m, NB8)
    keep = np.zeros(n + 1, bool)
    keep[np.unique(l[(g > strong) & m])] = True
    keep[0] = False
    s = thin(keep[l]) & ground
    l, n = nd.label(s, NB8)
    size = nd.sum(s, l, range(n + 1))
    return s & (size >= shortest)[l]


def bridge(vine, solid, ground, reach=6):
    """Join loose vine ends to the nearest vine or motif straight ahead."""
    out = vine.copy()
    count = nd.convolve(vine.astype(int), NB8.astype(int), mode='constant') - vine
    H, W = vine.shape
    for y, x in np.argwhere(vine & (count == 1)):
        # direction: away from the vine's own last few knots
        near = np.argwhere(vine[max(0, y - 4):y + 5, max(0, x - 4):x + 5]) + (max(0, y - 4), max(0, x - 4))
        d = np.array([y, x]) - near.mean(0)
        n = np.hypot(*d)
        if n < .8:
            continue
        d /= n
        hit = None
        for a in (0, .2, -.2, .4, -.4, .6, -.6):
            e = np.array([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a)])
            path = []
            for t in np.arange(1, reach + .1, .5):
                p = tuple(np.round((y, x) + e * t).astype(int))
                if not (0 <= p[0] < H and 0 <= p[1] < W) or p == (y, x):
                    continue
                if solid[p] or (vine[p] and t > 1.6):
                    if hit is None or len(path) < len(hit):
                        hit = path
                    break
                if not ground[p]:
                    break
                path.append(p)
        for p in hit or []:
            out[p] = True
    return out
