#!/usr/bin/env python3
"""Replace small previews with the museum's full-size photo.

  python tools/fetch_originals.py            every carpet marked "preview"
"""
import io as bytes_io
import subprocess
import sys
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io


def main():
    failed = 0
    for p in sorted((ROOT / 'carpets').glob('*/carpet.json')):
        f, rec = p.parent, io.load(p.parent)
        org = rec['original']
        if not org.get('preview'):
            continue
        try:
            req = urllib.request.Request(org['image_url'], headers={'User-Agent': 'iranic-carpets'})
            raw = urllib.request.urlopen(req, timeout=180).read()
            size = Image.open(bytes_io.BytesIO(raw)).size
            if list(size) != org['full_size']:
                raise ValueError(f'expected {org["full_size"]}, got {size}')
        except Exception as err:
            failed += 1
            print(f'{f.name}: not fetched: {err}')
            continue
        (f / 'original' / 'photo.jpg').write_bytes(raw)
        (f / org['file']).unlink()
        org['file'] = 'original/photo.jpg'
        del org['preview']
        io.save(f, rec)
        subprocess.run([sys.executable, str(ROOT / 'tools/verify.py'), '--update', str(f)], check=True)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
