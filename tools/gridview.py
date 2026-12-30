#!/usr/bin/env python3
"""Enlarge parts of a photo with a numbered pixel grid, to read off positions for geometry.py.

  python tools/gridview.py photo.jpg out.png 90,60,330,400 1600,150,1860,400 --scale 3 --step 20
"""
import argparse

import cv2
import numpy as np


def view(im, box, scale, step):
    x0, y0, x1, y1 = box
    c = cv2.resize(im[y0:y1, x0:x1], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    for x in range(-(-x0 // step) * step, x1, step):
        p = int((x - x0) * scale)
        cv2.line(c, (p, 0), (p, c.shape[0]), (255, 255, 255), 1)
        cv2.putText(c, str(x), (p + 2, 11), 0, .4, (0, 255, 255), 1)
    for y in range(-(-y0 // step) * step, y1, step):
        p = int((y - y0) * scale)
        cv2.line(c, (0, p), (c.shape[1], p), (255, 255, 255), 1)
        cv2.putText(c, str(y), (2, p - 2), 0, .4, (0, 255, 255), 1)
    return c


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('photo'); ap.add_argument('out'); ap.add_argument('boxes', nargs='+', help='left,top,right,bottom')
    ap.add_argument('--scale', type=float, default=3); ap.add_argument('--step', type=int, default=20)
    a = ap.parse_args()
    im = cv2.imread(a.photo)
    v = [view(im, [int(k) for k in b.split(',')], a.scale, a.step) for b in a.boxes]
    h = max(k.shape[0] for k in v)
    cv2.imwrite(a.out, np.hstack([cv2.copyMakeBorder(k, 0, h - k.shape[0], 0, 8, cv2.BORDER_CONSTANT) for k in v]))
