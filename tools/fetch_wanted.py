#!/usr/bin/env python3
"""Add every carpet in docs/wanted.txt that is not in the archive yet.

Each line: MUSEUM NUMBER NAME, for example: cma 2010.191 Yomud door rug
The details come from docs/candidates.json, which lists only open-access photos.
"""
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io

HOLDER = {'met': 'The Metropolitan Museum of Art', 'cma': 'The Cleveland Museum of Art', 'aic': 'The Art Institute of Chicago'}


def main():
    wanted, cand = ROOT / 'docs' / 'wanted.txt', ROOT / 'docs' / 'candidates.json'
    if not wanted.exists() or not cand.exists():
        return 0
    rows = {(r['museum'], r['number']): r for r in json.loads(cand.read_text(encoding='utf-8'))}
    have = {io.load(p.parent)['original'].get('source_url') for p in (ROOT / 'carpets').glob('*/carpet.json')}
    bad = 0
    for line in wanted.read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        mus, no, name = line.split(maxsplit=2)
        r = rows.get((mus, no))
        if not r:
            print('not in candidates.json:', line)
            bad += 1
            continue
        if r['page'] in have:
            continue
        try:
            req = urllib.request.Request(r['image'], headers={'User-Agent': 'iranic-carpets', 'AIC-User-Agent': 'iranic-carpets'})
            raw = urllib.request.urlopen(req, timeout=180).read()
            time.sleep(1)
        except Exception as err:
            print('photo not fetched:', line, err)
            bad += 1
            continue
        before = set((ROOT / 'carpets').iterdir())
        with tempfile.TemporaryDirectory() as t:
            photo = Path(t) / 'photo.jpg'
            photo.write_bytes(raw)
            subprocess.run([sys.executable, str(ROOT / 'tools/new_carpet.py'), str(photo), '--name', name, '--source-url', r['page'],
                            '--holder', HOLDER[mus], '--rights', 'CC0'], check=True)
        f = (set((ROOT / 'carpets').iterdir()) - before).pop()
        rec = io.load(f)
        rec['original'].update(image_url=r['image'], museum_number=no)
        rec['attribution'].update(origin=r['origin'], date=r['date'], confidence='documented', reasons=["The museum's own attribution"])
        rec['medium'], rec['dimensions'] = r['medium'], r['dimensions']
        io.save(f, rec)
        subprocess.run([sys.executable, str(ROOT / 'tools/verify.py'), '--update', str(f)], check=True)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
