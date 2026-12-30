"""Turn a merged colour tile into whole knots, one wool colour per knot."""
import cv2
import numpy as np
from scipy import ndimage as nd

from .fuse import M, S

NB8 = np.ones((3, 3))


def dark_lines(u):
    """How strongly each pixel is a thin line darker than both sides (black-hat)."""
    L = cv2.GaussianBlur(u[..., 0], (0, 0), 1)
    return cv2.morphologyEx(L, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))


def redness(u):
    return cv2.GaussianBlur(u[..., 1], (0, 0), 1)


def classify(u, anchors, outline=None, line=6, max_red=17):
    """Nearest wool colour per pixel.

    anchors: (palette number, L, a, b); several per colour cover light and worn
    shades. outline: palette number forced on thin dark lines that are not red.
    """
    u = u.astype(np.float32)
    s = u + 0.7 * (u - cv2.GaussianBlur(u, (0, 0), 4))
    ref = np.float32([a[1:] for a in anchors])
    lb = np.array([a[0] for a in anchors])
    # hue counts more than brightness: wear changes brightness first
    d = ((s[:, :, None] - ref[None, None]) ** 2 * np.float32([1, 1.3, 1.6])).sum(-1)
    c = lb[d.argmin(-1)]
    if outline is not None:
        c[(dark_lines(u) > line) & (redness(u) < max_red)] = outline
    return c


def vote(c, xs, ys, outline=None, n=10):
    """The colour that fills most of each knot; outlines get 15% extra so they survive."""
    oh = np.stack([cv2.blur((c == k).astype(np.float32), (S + 1, S + 1)) for k in range(n)])
    if outline is not None:
        oh[outline] *= 1.15
    X = np.clip(np.round(xs).astype(int), 0, c.shape[1] - 1)
    Y = np.clip(np.round(ys).astype(int), 0, c.shape[0] - 1)
    return oh[:, Y][:, :, X].argmax(0)


def grid(n, origin=M * S):
    return origin + np.arange(n) * S


def comps(m):
    """Each 8-connected patch of a mask as (rows, columns)."""
    l, _ = nd.label(m, NB8)
    for j, s in enumerate(nd.find_objects(l)):
        y, x = np.where(l[s] == j + 1)
        yield y + s[0].start, x + s[1].start


def ring(k, y, x):
    """How many knots of each colour touch the patch."""
    m = np.zeros(k.shape, bool)
    m[y, x] = 1
    return np.bincount(k[nd.binary_dilation(m, NB8) & ~m], minlength=10)


def near(m):
    return nd.convolve(m.astype(int), NB8.astype(int), mode='nearest') - m


def clean(k, smallest=3, rounds=2, n=10):
    """Give stray patches smaller than `smallest` knots their neighbours' colour."""
    for _ in range(rounds):
        for col in range(n):
            l, cnt = nd.label(k == col, NB8)
            if not cnt:
                continue
            sz = nd.sum(k == col, l, range(1, cnt + 1))
            for j in np.where(sz < smallest)[0]:
                for y, x in np.argwhere(l == j + 1):
                    w = k[max(0, y - 1):y + 2, max(0, x - 1):x + 2].ravel()
                    w = w[w != col]
                    if len(w):
                        k[y, x] = np.bincount(w).argmax()
    return k


def absorb(k, col, into, largest):
    """Merge small patches of one shade that sit inside a related shade."""
    for y, x in list(comps(k == col)):
        r = ring(k, y, x)
        if len(y) <= largest and r[into] >= .45 * r.sum():
            k[y, x] = into
