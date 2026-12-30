#!/usr/bin/env python3
"""Add a public-domain carpet from The Met by object number.

  python tools/fetch_met.py 446998
"""
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io

API = 'https://collectionapi.metmuseum.org/public/collection/v1/objects/'


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'iranic-carpets'}), timeout=120).read()


def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        sys.exit(__doc__)
    o = json.loads(get(API + sys.argv[1]))
    if not o.get('isPublicDomain') or not o.get('primaryImage'):
        sys.exit('The Met does not list an open image for this object, so it was not added.')
    for p in (ROOT / 'carpets').glob('*/carpet.json'):
        if io.load(p.parent)['original'].get('source_url') == o['objectURL']:
            sys.exit(f'Already in the archive: {p.parent.name}')
    before = set((ROOT / 'carpets').iterdir())
    with tempfile.TemporaryDirectory() as t:
        photo = Path(t) / 'photo.jpg'
        photo.write_bytes(get(o['primaryImage']))
        subprocess.run([sys.executable, str(ROOT / 'tools/new_carpet.py'), str(photo), '--name', o['title'],
                        '--source-url', o['objectURL'], '--holder', 'The Metropolitan Museum of Art', '--rights', 'CC0'], check=True)
    folder = (set((ROOT / 'carpets').iterdir()) - before).pop()
    rec = io.load(folder)
    place = ' '.join(o.get(k) or '' for k in ('geographyType', 'city', 'region', 'country')).split()
    rec['original'].update(image_url=o['primaryImage'], accession=o['accessionNumber'], credit=o['creditLine'])
    rec['attribution'].update(origin=' '.join(place) or o.get('culture') or None, date=o.get('objectDate') or None,
                              confidence='documented', reasons=["The museum's own attribution"])
    rec['medium'], rec['dimensions'] = o.get('medium'), o.get('dimensions')
    io.save(folder, rec)
    subprocess.run([sys.executable, str(ROOT / 'tools/verify.py'), '--update', str(folder)], check=True)


if __name__ == '__main__':
    main()
