"""Join overlapping close-up tiles of one photo into a full-size picture.

Useful when a museum viewer shows only part of a photo at full detail.
"""
import cv2
import numpy as np


def stitch(tiles, view_height, full_size, search=6):
    """tiles: (image, left, top, width, height), the box in viewer pixels.

    view_height: height of the whole photo in viewer pixels; full_size: (w, h) of
    the original. Each tile is nudged by up to `search` pixels to match its neighbours.
    """
    W, H = full_size
    k = H / view_height
    left0 = 0
    out = np.zeros((H, W, 3), np.float32)
    seen = np.zeros((H, W), bool)
    for im, x, y, w, h in tiles:
        w2, h2 = round(w * k), round(h * k)
        t = cv2.resize(im, (w2, h2), interpolation=cv2.INTER_AREA if im.shape[1] > w2 else cv2.INTER_CUBIC).astype(np.float32)
        X, Y = round((x - left0) * k), round(y * k)
        best = (None, 0, 0)
        for dy in range(-search, search + 1):
            for dx in range(-search, search + 1):
                a0, b0 = max(0, X + dx), max(0, Y + dy)
                a1, b1 = min(W, X + dx + w2), min(H, Y + dy + h2)
                m = seen[b0:b1:3, a0:a1:3]
                if m.sum() < 500:
                    continue
                e = np.abs(out[b0:b1:3, a0:a1:3] - t[b0 - Y - dy:b1 - Y - dy:3, a0 - X - dx:a1 - X - dx:3]).mean(2)[m].mean()
                if best[0] is None or e < best[0]:
                    best = (e, dx, dy)
        X, Y = X + best[1], Y + best[2]
        a0, b0, a1, b1 = max(0, X), max(0, Y), min(W, X + w2), min(H, Y + h2)
        part, new = t[b0 - Y:b1 - Y, a0 - X:a1 - X], ~seen[b0:b1, a0:a1]
        out[b0:b1, a0:a1][new] = part[new]
        seen[b0:b1, a0:a1] = True
        print('tile at', (x, y), 'moved', best[1:], 'difference', None if best[0] is None else round(float(best[0]), 2))
    return np.clip(out, 0, 255).astype(np.uint8), seen


def knot_pitch(im, lo=2.2, hi=9., n=256):
    """Strongest regular spacing (pixels) along x and y: warps and knot rows, if the photo resolves them."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(float)
    g -= cv2.GaussianBlur(g, (0, 0), 4)
    win = np.outer(np.hanning(n), np.hanning(n))
    px = py = 0
    for y in range(0, g.shape[0] - n, n // 2):
        for x in range(0, g.shape[1] - n, n // 2):
            P = np.abs(np.fft.rfft2(g[y:y + n, x:x + n] * win, (4 * n, 4 * n))) ** 2
            px, py = px + P[:12].sum(0), py + P[:2 * n, :12].sum(1)
    res = []
    for p in (px, py):
        q = p / np.convolve(p, np.ones(121) / 121, 'same')
        a, b = int(4 * n / hi), min(int(4 * n / lo), len(q) - 1)
        i = np.argsort(-q[a:b])[:400] + a
        top = []
        for j in i:
            if all(abs(j - t) > 12 for t in top):
                top.append(j)
        res.append([(round(4 * n / t, 2), round(float(q[t]), 2)) for t in top[:4]])
    return {'across': res[0], 'along': res[1]}
