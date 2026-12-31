"""Follow the real knots of a carpet in a photo sharp enough to show them.

The pile makes a faint regular ripple: one wave per knot column and one per row.
Its phase says where every knot sits, even where the cloth is bent.
"""
import cv2
import numpy as np


def ripple(grey, pitch, axis, spread=5):
    """Phase (waves) and strength of the ripple with about `pitch` pixels per wave along axis (1 = x, 0 = y)."""
    g = np.log(grey.astype(np.float32) + 12)
    lo = cv2.GaussianBlur(g, (0, 0), pitch * .8)
    d = g - lo
    d /= np.sqrt(cv2.GaussianBlur(d * d, (0, 0), pitch * 1.5)) + .02  # same weight in dark and light wool
    n = grey.shape[axis]
    c = np.exp(-2j * np.pi * np.arange(n) / pitch)
    z = d * (c[None, :] if axis == 1 else c[:, None])
    s = pitch * spread
    re, im = (cv2.GaussianBlur(p.astype(np.float32), (0, 0), s) for p in (z.real, z.imag))
    return np.angle(re + 1j * im) / (2 * np.pi), np.hypot(re, im)


def count_field(grey, pitch, axis, mask=None, across=2.5, along=14, shrink=4, stiff=.02):
    """Continuous knot number at every pixel along axis. Whole numbers are knot centres.

    A warp thread runs the whole length of a carpet, so the ripple is averaged far
    along the thread and little across it. The knot number is then the smooth surface
    that best follows the measured phase steps, which stops the count from slipping
    where one patch is worn or dark.
    """
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import spsolve
    g = np.log(grey.astype(np.float32) + 12)
    d = g - cv2.GaussianBlur(g, (0, 0), pitch * .8)
    d /= np.sqrt(cv2.GaussianBlur(d * d, (0, 0), pitch * 1.5)) + .02
    if mask is not None:
        d = d * cv2.erode(mask.astype(np.uint8), np.ones((5, 5)))
    n = grey.shape[axis]
    c = np.exp(-2j * np.pi * np.arange(n) / pitch)
    z = d * (c[None, :] if axis == 1 else c[:, None])
    sx, sy = (across * pitch, along * pitch) if axis == 1 else (along * pitch, across * pitch)
    z = cv2.GaussianBlur(z.real.astype(np.float32), (0, 0), sx, sigmaY=sy) + 1j * cv2.GaussianBlur(z.imag.astype(np.float32), (0, 0), sx, sigmaY=sy)
    k = shrink * 4
    q = z[k // 2::k, k // 2::k]
    h, w = q.shape
    ph, pw = np.angle(q) / (2 * np.pi), np.abs(q)
    pw = pw / (np.median(pw) + 1e-6)
    wrap = lambda v: v - np.round(v)
    idx = np.arange(h * w).reshape(h, w)
    I, J, V, W = [], [], [], []
    for i0, i1, st in ((idx[:, :-1], idx[:, 1:], wrap(np.diff(ph, axis=1))), (idx[:-1], idx[1:], wrap(np.diff(ph, axis=0)))):
        m = np.minimum(pw.ravel()[i0], pw.ravel()[i1])
        I.append(i0.ravel()); J.append(i1.ravel()); V.append(st.ravel()); W.append((np.minimum(m, 1.5) ** 2 + stiff).ravel())
    I, J, V, W = map(np.concatenate, (I, J, V, W))
    # steps that disagree with the smooth surface are slips: weigh them down and solve again
    u, W0 = None, W.copy()
    for _ in range(6):
        e = np.arange(len(I))
        A = coo_matrix((np.r_[-np.ones(len(I)), np.ones(len(I))], (np.r_[e, e], np.r_[I, J])), (len(I), h * w)).tocsr()
        L = A.T @ diags(W) @ A + diags(np.full(h * w, 1e-7))
        u = spsolve(L.tocsc(), A.T @ (W * V))
        W = W0 / (1 + ((A @ u - V) / .06) ** 2)
    u = u.reshape(h, w)
    good = pw > .5
    off = np.angle(np.exp(2j * np.pi * (ph - u))[good].mean()) / (2 * np.pi)
    u = u + off
    fine = u + np.where(np.abs(wrap(ph - u)) < .35, wrap(ph - u), 0) * np.clip(pw, 0, 1)
    fine = cv2.GaussianBlur(fine.astype(np.float32), (0, 0), 1)
    full = cv2.resize(fine, grey.shape[::-1], interpolation=cv2.INTER_CUBIC)
    base = np.arange(n) / pitch
    return (base[None, :] if axis == 1 else base[:, None]) + full, np.abs(z)


def best_pitch(grey, lo, hi, axis, step=.02):
    """Knot spacing in pixels: the pitch whose ripple is strongest and drifts least."""
    out = []
    for p in np.arange(lo, hi, step):
        _, s = ripple(grey, p, axis, 8)
        out.append((float(np.median(s)), round(float(p), 2)))
    return sorted(out)[::-1][:3]


def carpet_edges(im, light=165, chroma=14, fill=False):
    """Left and right edge of the carpet per photo row, on a pale grey museum background."""
    lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    m = ((lab[..., 0] < light / 2.55) | (np.hypot(lab[..., 1], lab[..., 2]) > chroma)) & (im.max(2) > 22)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9)))
    n, l, st, _ = cv2.connectedComponentsWithStats(m)
    m = l == 1 + st[1:, 4].argmax()
    if fill:  # for grounds so dark that they look like background
        from scipy.ndimage import binary_fill_holes
        m = binary_fill_holes(m)
    return m


def knot_centres(fx, fy, cols, rows, px, py, steps=12):
    """Photo position of knot (c, r) for every c in cols and r in rows, by solving fx = c, fy = r."""
    C, R = np.meshgrid(np.float32(cols), np.float32(rows))
    h, w = fx.shape
    fx, fy = np.float32(fx), np.float32(fy)
    X = (C - np.median(fx - np.arange(w)[None] / px)) * px
    Y = (R - np.median(fy - np.arange(h)[:, None] / py)) * py
    for _ in range(steps):
        x, y = np.float32(np.clip(X, 0, w - 1)), np.float32(np.clip(Y, 0, h - 1))
        ex = C - cv2.remap(fx, x, y, cv2.INTER_LINEAR)
        ey = R - cv2.remap(fy, x, y, cv2.INTER_LINEAR)
        X, Y = x + .8 * ex * px, y + .8 * ey * py
    return X, Y


def read_knots(lab, X, Y, px, py, share=.55):
    """Colour of each knot: the median over the middle of its cell, away from the dark gaps."""
    v = []
    for a in np.linspace(-share / 2, share / 2, 4):
        for b in np.linspace(-share / 2, share / 2, 3):
            v.append(cv2.remap(lab, np.float32(X + a * px), np.float32(Y + b * py), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    return np.median(np.stack(v), 0)


def level_rows(shape, lines, py):
    """Row number at every pixel from design lines that should be level.

    lines: from top to bottom, each a list of (x, y) photo points along one line.
    Between lines the rows are spaced evenly; py is the row height in pixels.
    """
    h, w = shape
    x = np.arange(w)
    L = np.stack([np.interp(x, *zip(*sorted(l))) for l in lines])  # line, x
    target = L.mean(1) / py
    y = np.arange(h, dtype=np.float32)
    out = np.empty((h, w), np.float32)
    for i in range(w):
        l = L[:, i]
        r = np.interp(y, l, target)
        r = np.where(y < l[0], target[0] + (y - l[0]) / py, r)
        out[:, i] = np.where(y > l[-1], target[-1] + (y - l[-1]) / py, r)
    return out


def read_carpet(im, lab, px, py, lines=None, fill=False, straight=False, mask=None):
    """Average Lab colour of every knot. Returns (knots, inside mask, x, y)."""
    m = carpet_edges(im, fill=fill) if mask is None else mask
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    g = np.where(m, g, int(np.median(g[m]))).astype(np.uint8)
    fx = np.repeat((np.arange(g.shape[1], dtype=np.float32) / px)[None], g.shape[0], 0) if straight else count_field(g, px, 1, m)[0]
    fy = level_rows(g.shape, lines, py) if lines else count_field(g, py, 0, m)[0]
    cols = range(int(np.floor(fx[m].min())) - 1, int(np.ceil(fx[m].max())) + 2)
    rows = range(int(np.floor(fy[m].min())) - 1, int(np.ceil(fy[m].max())) + 2)
    X, Y = knot_centres(fx, fy, cols, rows, px, py)
    inside = cv2.remap(m.astype(np.float32), np.float32(X), np.float32(Y), cv2.INTER_LINEAR) > .5
    return read_knots(lab, X, Y, px, py), inside, X, Y


def nearest(K, inside, anchors, sharpen=.35):
    """Nearest wool colour for every knot. anchors: (palette number, L, a, b), several per wool."""
    K = K.astype(np.float32)
    s = K + sharpen * (K - cv2.GaussianBlur(K, (0, 0), 1.2))
    ref = np.float32([a[1:] for a in anchors])
    d = ((s[:, :, None] - ref[None, None]) ** 2 * np.float32([1, 1.4, 1.6])).sum(-1)
    c = np.array([a[0] for a in anchors])[d.argmin(-1)]
    c[~inside] = -1
    return c


def square_up(c, need=.5):
    """Cut to the full rectangle and fill the few missing knots at uneven edges from their neighbours."""
    from scipy import ndimage as nd
    m = c >= 0
    rows, cols = np.where(m.mean(1) > need)[0], np.where(m.mean(0) > need)[0]
    c = c[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    i = nd.distance_transform_edt(c < 0, return_distances=False, return_indices=True)
    return c[tuple(i)], (rows[0], cols[0])


def hide_bare_warps(lab, wide=7, lift=9):
    """Replace thin bright vertical threads, bare where pile is gone, by the darker wool beside them.

    Returns (cleaned photo, share of bare thread around every pixel).
    """
    L = lab[..., 0]
    bare = L > cv2.morphologyEx(L, cv2.MORPH_OPEN, np.ones((1, wide))) + lift
    side = np.stack([np.roll(lab, s, 1) for s in (-3, -2, 2, 3)])
    pick = side[..., 0].argmin(0)[None, ..., None]
    out = lab.copy()
    out[bare] = np.take_along_axis(side, pick, 0)[0][bare]
    return out, cv2.GaussianBlur(bare.astype(np.float32), (0, 0), 2 * wide)
