#!/usr/bin/env python3
"""Start a record for another carpet.

  python tools/new_carpet.py photo.jpg --name "Blue medallion" --source-url URL --rights CC0

The original file is copied unchanged. Look-alikes already in the archive are reported.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('photo', type=Path)
    ap.add_argument('--name', required=True)
    ap.add_argument('--source-url')
    ap.add_argument('--holder', help='museum, collection or owner')
    ap.add_argument('--rights', default='unknown', help='for example CC0, CC BY 4.0, own photo, unknown')
    a = ap.parse_args()
    h = io.dhash(a.photo)
    base = ROOT / 'carpets'
    for p in base.glob('*/carpet.json'):
        other = io.load(p.parent).get('computed', {}).get('original_dhash')
        if other and io.dhash_distance(h, other) <= 8:
            print(f'Look first: this resembles {p.parent.name}')
    nums = [int(p.name[:4]) for p in base.iterdir() if re.match(r'\d{4}-', p.name)]
    slug = re.sub(r'[^a-z0-9]+', '-', a.name.lower()).strip('-')
    f = base / f'{max(nums, default=0) + 1:04d}-{slug}'
    (f / 'original').mkdir(parents=True)
    dst = f / 'original' / ('photo' + a.photo.suffix.lower())
    shutil.copyfile(a.photo, dst)
    from PIL import Image
    small = Image.open(a.photo).convert('RGB').resize((60, 60)).getdata()
    grey = sum(max(q) - min(q) for q in small) / 3600 < 4
    io.save(f, {
        'id': f.name[:4], 'name': a.name, 'status': 'collected',
        'original': {'file': dst.relative_to(f).as_posix(), 'source_url': a.source_url, 'holder': a.holder, 'rights': a.rights, **({'grey': True} if grey else {})},
        'attribution': {'origin': None, 'date': None, 'confidence': 'unknown', 'reasons': [], 'compare_with': []},
        'palette': [], 'map': None})
    print('created', f.relative_to(ROOT))
    if a.rights == 'unknown':
        print('Rights are unknown: find the source before making this public.')


if __name__ == '__main__':
    main()
