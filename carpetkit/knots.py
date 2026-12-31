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
    # in strips, because large carpets would need several gigabytes at once
    c = np.concatenate([lb[((q[:, :, None] - ref[None, None]) ** 2 * np.float32([1, 1.3, 1.6])).sum(-1).argmin(-1)]
                        for q in np.array_split(s, max(1, len(s) // 200))])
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


def drop_flecks(k, colours, ground, largest, share=.85):
    """Worn spots show as flecks of light foundation. Give small ones back to the ground."""
    for y, x in list(comps(np.isin(k, colours))):
        if len(y) <= largest:
            r = ring(k, y, x)
            if r[ground] >= share * r.sum():
                k[y, x] = ground


def one_shade(k, family, share=.7, small=10):
    """Wear splits one wool into several shades. Inside each patch made only of `family`
    colours, use the main shade if it clearly leads, and always recolour tiny spots."""
    for y, x in list(comps(np.isin(k, family))):
        n = np.bincount(k[y, x], minlength=10)
        if n.max() >= share * n.sum():
            k[y, x] = n.argmax()
    for col in family:
        for y, x in list(comps(k == col)):
            if len(y) <= small:
                r = ring(k, y, x)
                kin = np.zeros(10, int)
                kin[family] = r[family]
                kin[col] = 0
                if kin.sum() >= .5 * r.sum():
                    k[y, x] = kin.argmax()


def shade_by_mean(k, u, refs, smallest):
    """Give each large patch made of the colours in refs one colour, judged from its average in the photo.

    refs: {palette number: (L, a, b)}; u: the merged tile.
    """
    m = np.isin(k, list(refs))
    t = cv2.resize(u, k.shape[::-1], interpolation=cv2.INTER_AREA)
    ids, val = list(refs), np.float32(list(refs.values()))
    for y, x in list(comps(m)):
        if len(y) >= smallest:
            d = ((np.median(t[y, x], 0) - val) ** 2 * np.float32([.3, 1.3, 1.6])).sum(1)
            k[y, x] = ids[d.argmin()]


def restore_outline(k, col, line, ground, evidence=.12, core=5):
    """Solid shapes of colour `col` that still show traces of a one-knot outline get the whole outline back."""
    solid = nd.binary_opening(k == col, np.ones((core, core)))
    body = nd.binary_dilation(solid, NB8, iterations=2) & (k == col)
    done = 0
    for y, x in list(comps(body)):
        m = np.zeros(k.shape, bool)
        m[y, x] = True
        edge = nd.binary_dilation(m, NB8) & ~m
        if np.isin(k[edge], line).mean() >= evidence:
            rim = m & nd.binary_dilation(k == ground, NB8)
            k[rim] = line[0]
            done += 1
    return done


def between(line):
    """Knots that lie between line knots both along their row and along their column."""
    a = np.maximum.accumulate(line, 1) & np.maximum.accumulate(line[:, ::-1], 1)[:, ::-1]
    b = np.maximum.accumulate(line, 0) & np.maximum.accumulate(line[::-1], 0)[::-1]
    return a & b


def refill_motif(k, light, centre, half, line, colour, rays, lift=6):
    """Give the body of an outlined motif one wool again, keeping its lighter rays.

    light: brightness of every knot in the photo. centre, half: (row, column).
    """
    (r, c), (h, w) = centre, half
    s = np.s_[max(0, r - h):r + h + 1, max(0, c - w):c + w + 1]
    b, L = k[s], light[s]
    body = nd.binary_opening(between(b == line) & (b != line), NB8)
    lab, n = nd.label(body)
    if not n:
        return
    body = lab == 1 + np.argmax(nd.sum(body, lab, range(1, n + 1)))
    body = nd.binary_fill_holes(body) & (b != line)
    base = np.median(L[body])
    b[body] = np.where(L[body] > base + lift, rays, colour)


def flood_ground(k, box, ground, open_to, barriers):
    """Clean a worn ground: everything of the colours `open_to` that the ground reaches without crossing a barrier."""
    r0, r1, c0, c1 = box
    b = k[r0:r1, c0:c1]
    wall = nd.binary_closing(np.isin(b, barriers), nd.generate_binary_structure(2, 1))
    lab, n = nd.label(np.isin(b, [ground] + list(open_to)) & ~wall)
    big = nd.sum(b == ground, lab, range(1, n + 1))
    b[np.isin(lab, 1 + np.where(big > 400)[0]) & np.isin(b, list(open_to))] = ground


def refill_leaks(k, centre, half, line, ground, colour):
    """After flood_ground: give ground knots enclosed by an outline their own wool back."""
    (r, c), (h, w) = centre, half
    b = k[max(0, r - h):r + h + 1, max(0, c - w):c + w + 1]
    body = nd.binary_opening(between(b == line) & (b != line), NB8)
    lab, n = nd.label(body)
    if n:
        body = lab == 1 + np.argmax(nd.sum(body, lab, range(1, n + 1)))
        b[body & (b == ground)] = colour
