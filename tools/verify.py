#!/usr/bin/env python3
"""Check every carpet record, or refresh its hashes and counts.

  python tools/verify.py                 check all carpets
  python tools/verify.py --update DIR    rewrite computed values after a wanted change
"""
import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io


def compute(folder, rec):
    files = {}
    for p in sorted(folder.rglob('*')):
        rel = p.relative_to(folder)
        if p.is_file() and rel.parts[0] in ('original', 'details', 'matched', 'restored', 'map', 'chart'):
            files[rel.as_posix()] = io.file_sha256(p)
    out = {'files_sha256': files}
    if rec.get('original', {}).get('file'):
        out['original_dhash'] = io.dhash(folder / rec['original']['file'])
    if rec.get('map'):
        k = io.read_map(folder / rec['map']['file'], rec['palette'])
        n = np.bincount(k.ravel(), minlength=len(rec['palette']))
        out.update(map_sha256=io.map_sha256(k), knots_wide=k.shape[1], rows=k.shape[0],
                   knots_total=int(k.size), knots_per_colour={p['code']: int(c) for p, c in zip(rec['palette'], n)},
                   mirror_left_right=bool((k == k[:, ::-1]).all()), mirror_top_bottom=bool((k == k[::-1]).all()))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folders', nargs='*', type=Path)
    ap.add_argument('--update', action='store_true')
    a = ap.parse_args()
    folders = a.folders or sorted(p.parent for p in (ROOT / 'carpets').glob('*/carpet.json'))
    bad, seen = 0, {}
    for f in folders:
        rec = io.load(f)
        now = compute(f, rec)
        if a.update:
            rec['computed'] = now
            io.save(f, rec)
            print('updated', f.name)
        else:
            diff = [k for k in sorted(set(now) | set(rec.get('computed', {}))) if now.get(k) != rec.get('computed', {}).get(k)]
            bad += bool(diff)
            print(('FAIL ' if diff else 'ok   ') + f.name + (': ' + ', '.join(diff) if diff else ''))
        h = now.get('original_dhash')
        for name, other in seen.items():
            if h and io.dhash_distance(h, other) <= 8:
                print(f'  look: original resembles {name}, may be the same carpet')
        if h:
            seen[f.name] = h
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
