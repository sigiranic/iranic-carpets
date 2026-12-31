#!/usr/bin/env python3
"""List open-access carpets of The Met, Cleveland and Chicago with photo size and pixels per cm.

  python tools/survey.py            writes docs/candidates.json

Pixels per cm decide what can be mapped: about 12 is good, below 7 is too small.
"""
import concurrent.futures as cf
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import ImageFile

ROOT = Path(__file__).resolve().parents[1]
UA = {'User-Agent': 'iranic-carpets (github.com/sigiranic/iranic-carpets)', 'AIC-User-Agent': 'iranic-carpets'}
PLACES = r'iran|persia|kashan|senneh|bakhtiari|kirman|kerman|isfahan|tabriz|kurd|cauca|azerbaijan|dag[h]?estan|armenia|shirvan|karabagh|kazak|turkmen|turkoman|central asia|afghan|herat|baluch|bukhara|kashmir|lahore|mughal|present-day pakistan'


def priority(r):
    """1 Iran, 2 Greater Iran (Caucasus, Central Asia, Afghanistan), 3 Indo-Persian work from the Mughal lands."""
    t = (r['origin'] + ' ' + r['title']).lower()
    if re.search(r'india|kashmir|lahore|mughal|pakistan', t):
        return 3
    return 1 if re.search(r'iran|persia|kirman|kerman|isfahan|kashan|tabriz|senneh|kurdistan', t) else 2


def get(url, n=None):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60)
    return r.read(n) if n else r.read()


def image_size(url):
    """Width and height from the start of the file."""
    p = ImageFile.Parser()
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60)
    for _ in range(80):
        b = r.read(8192)
        if not b:
            break
        p.feed(b)
        if p.image:
            return list(p.image.size)


def cm(text):
    """The two sides in cm from a dimensions text, longer one first."""
    v = [float(x) for x in re.findall(r'([\d.]+)\s*(?:cm|x(?=[^()]*cm))', re.sub(r'\d+ \d+/\d+|\d+/\d+', '', (text or '').replace('×', 'x')))]
    v = [x for x in v if 20 < x < 1500][:2]
    return sorted(v, reverse=True) if len(v) == 2 else None


def met():
    ids = set()
    for q in ('iran carpet', 'persian carpet', 'iran rug', 'indo-persian carpet', 'caucasus carpet', 'turkmen carpet', 'afghanistan carpet', 'carpet fragment', 'gabbeh', 'polonaise carpet', 'carpet', 'rug'):
        # the broad words only in Islamic Art, the others in every department
        dep = 'departmentId=14&' if q in ('carpet', 'rug', 'carpet fragment') else ''
        for start in range(0, 1000, 500):
            d = json.loads(get(f'https://collectionapi.metmuseum.org/public/collection/v1.1/search?{dep}hasImages=true&q={urllib.parse.quote(q)}&offset={start}&limit=500'))
            new = d.get('objectIDs') or []
            ids |= set(new)
            if len(new) < 500:
                break
    print('met ids', len(ids))

    last, lost = [], []

    def one(i):
        o = None
        for wait in (0, 3, 10, 30):  # the server refuses bursts
            time.sleep(wait)
            try:
                o = json.loads(get(f'https://collectionapi.metmuseum.org/public/collection/v1/objects/{i}'))
                break
            except urllib.error.HTTPError as err:
                if err.code == 404:
                    return None
                last.append(str(err))
            except Exception as err:
                last.append(str(err))
        if o is None:
            lost.append(i)
            return None
        place = ' '.join(filter(None, (o.get('geographyType'), o.get('city'), o.get('region'), o.get('country'), o.get('culture'))))
        if not place.strip():
            place = ' '.join(re.findall(PLACES, o['title'], re.I))
        if not o.get('isPublicDomain') or not o.get('primaryImage') or 'rug' not in o.get('classification', '').lower() or not re.search(PLACES, place, re.I):
            return None
        return dict(museum='met', number=str(i), title=o['title'], origin=place, date=o.get('objectDate'), medium=o.get('medium'), dimensions=o.get('dimensions'), image=o['primaryImage'], page=o['objectURL'])
    with cf.ThreadPoolExecutor(3) as ex:
        rows = [r for r in ex.map(one, sorted(ids)) if r]
    print('met errors', len(last), 'objects lost', len(lost), set(last[-5:]))
    return rows


def cma():
    out = {}
    for q in ('carpet', 'rug', 'prayer rug', 'turkmen'):
        d = json.loads(get(f'https://openaccess-api.clevelandart.org/api/artworks/?q={urllib.parse.quote(q)}&cc0=1&has_image=1&limit=200'))['data']
        for o in d:
            place = ' '.join(o.get('culture') or [])
            if re.search(r'carpet|rug\b|ensi|bag', o['title'], re.I) and re.search(PLACES, place, re.I) and o.get('images', {}).get('print'):
                im = o['images']['print']
                out[o['accession_number']] = dict(museum='cma', number=o['accession_number'], title=o['title'], origin=place, date=o.get('creation_date'), medium=o.get('technique'),
                                                  dimensions=o.get('measurements'), image=im['url'], page=o['url'], size=[int(im['width']), int(im['height'])])
    return list(out.values())


def aic():
    out = {}
    f = 'id,title,place_of_origin,date_display,medium_display,dimensions,image_id,is_public_domain,artwork_type_title'
    for q in ('carpet persia', 'rug caucasus', 'carpet iran', 'rug turkmen', 'prayer rug'):
        d = json.loads(get(f'https://api.artic.edu/api/v1/artworks/search?q={urllib.parse.quote(q)}&fields={f}&limit=100'))
        base = d['config']['iiif_url']
        for o in d['data']:
            if o.get('is_public_domain') and o.get('image_id') and re.search(r'carpet|rug\b', o['title'], re.I) and re.search(PLACES, o.get('place_of_origin') or '', re.I):
                out[o['id']] = dict(museum='aic', number=str(o['id']), title=o['title'], origin=o['place_of_origin'], date=o['date_display'], medium=o['medium_display'], dimensions=o['dimensions'],
                                    image=f"{base}/{o['image_id']}/full/1686,/0/default.jpg", page=f"https://www.artic.edu/artworks/{o['id']}")
    return list(out.values())


def main():
    rows = []
    for f in (cma, met, aic):  # Chicago allows 1686 pixels at most, one download at a time
        try:
            r = f()
            print(f.__name__, len(r))
            rows += r
        except Exception as err:
            print(f.__name__, 'failed:', err)

    def measure(r):
        try:
            r.setdefault('size', image_size(r['image']))
        except Exception as err:
            r['size'], r['image_error'] = None, str(err)
        c = cm(r['dimensions'])
        # the longer photo side holds the longer carpet side
        r['pixels_per_cm'] = round(min(max(r['size']) / c[0], min(r['size']) / c[1]), 1) if c and r['size'] else None
        r['priority'] = priority(r)
        return r
    slow = [r for r in rows if r['museum'] == 'aic']
    with cf.ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(measure, [r for r in rows if r['museum'] != 'aic']))
    for r in slow:
        rows.append(measure(r))
        time.sleep(1)
    rows.sort(key=lambda r: (r['priority'], -(r['pixels_per_cm'] or 0)))
    (ROOT / 'docs' / 'candidates.json').write_text(json.dumps(rows, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', len(rows))


if __name__ == '__main__':
    main()
