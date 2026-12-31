#!/usr/bin/env python3
"""Build the pages on carpet elements from elements/elements.json.

  python tools/build_elements.py --out _site            separate pages under elements/
  python tools/build_elements.py --out preview --single  everything in one file

A crop is [carpet number, left, top, right, bottom] in knots on that carpet's map,
or [carpet number, file name] for a close-up photo in that carpet's details folder.
"""
import argparse
import html
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io

e = lambda s: html.escape(str(s), quote=True)


class Carpets:
    def __init__(self):
        self.cache = {}

    def __getitem__(self, no):
        if no not in self.cache:
            folder = next((ROOT / 'carpets').glob(no + '-*'))
            rec = io.load(folder)
            self.cache[no] = folder, rec, io.read_map(folder / rec['map']['file'], rec['palette'])
        return self.cache[no]


def build(out, single=False):
    data = json.loads((ROOT / 'elements' / 'elements.json').read_text(encoding='utf-8'))
    carpets, src = Carpets(), data['sources']
    d = out if single else out / 'elements'
    (d / 'img').mkdir(parents=True, exist_ok=True)
    for f in ('elements.css', 'reem-kufi-700.woff2', 'reem-kufi-LICENSE.txt'):
        shutil.copyfile(ROOT / 'site' / f, d / f)
    pages, col = data['pages'], data['colours']
    link = lambda i: ('#' + i if i else '#start') if single else (i + '.html' if i else './')
    cite = lambda k: f'<a href="{e(src[k][1])}">{e(src[k][0])}</a>'

    def photo(no, file):
        folder = next((ROOT / 'carpets').glob(no + '-*'))
        im = Image.open(folder / 'details' / file)
        shutil.copyfile(folder / 'details' / file, d / 'img' / f'{no}-{file}')
        return folder, im.size, f'img/{no}-{file}'

    def crop(c, name):
        if len(c) == 2:
            folder, (w, h), file = photo(*c)
            to = io.load(folder)['original']['source_url'] if single else f'../{folder.name}/'
            return f'<a href="{to}" title="Carpet {c[0]}"><img class="photo" src="{file}" width="{w}" height="{h}" alt="{e(name)}, close-up of carpet {c[0]}"></a>'
        no, x0, y0, x1, y1 = c
        folder, rec, m = carpets[no]
        if not (0 <= x0 < x1 <= m.shape[1] and 0 <= y0 < y1 <= m.shape[0]):
            sys.exit(f'{name}: crop {c} lies outside carpet {no}')
        px = io.rgb(rec['palette'])[m[y0:y1, x0:x1]]
        k = max(2, min(9, 420 // max(px.shape[:2])))
        q = rec['map'].get('rows_per_column', 1)
        file = f'{no}-{x0}-{y0}-{x1}-{y1}.png'
        Image.fromarray(px).resize((px.shape[1] * k, round(px.shape[0] * k / q)), 0).save(d / 'img' / file, optimize=True)
        to = 'https://github.com/sigiranic/iranic-carpets/tree/main/carpets/' + folder.name if single else f'../{folder.name}/'
        return (f'<a href="{to}" title="Carpet {no}: columns {x0 + 1} to {x1}, rows {m.shape[0] - y1 + 1} to {m.shape[0] - y0}">'
                f'<img src="img/{file}" width="{px.shape[1] * k}" height="{round(px.shape[0] * k / q)}" alt="{e(name)}, cropped from carpet {no}"></a>')

    def section(p):
        b = f'<div class="head"><h1>{e(p["title"])}</h1><p>{e(p["intro"])}</p></div>'
        for it in p['items']:
            b += (f'<div class="motif"><div><h2>{e(it["name"])}</h2>' + (f'<p class="fa">{e(it["fa"])}</p>' if it.get('fa') else '')
                  + f'<p>{e(it["text"])}</p>' + (f'<p class="src">{cite(it["source"])}</p>' if it.get('source') else '')
                  + f'</div><div class="crops">{"".join(crop(c, it["name"]) for c in it["crops"])}</div></div>')
        if p.get('wanted'):
            rows = ''.join(f'<li><h3>{e(w["name"])}</h3><div><p>{e(w["where"])}</p><p class="src">{cite(w["source"])}</p></div></li>' for w in p['wanted'])
            b += f'<div class="wanted"><h2>{"Still to crop" if p["items"] else "Where to find them"}</h2><ul>{rows}</ul></div>'
        return f'<main class="ground" style="--g:{p["ground"]};--i:{p["ink"]}">{b}</main>'

    def colours():
        folder, rec, m = carpets[col['carpet']]
        rgb, tot = io.rgb(rec['palette']), m.size
        b = f'<div class="ground" style="--g:#1a1412;--i:#fff3da"><div class="head"><h1>{e(col["title"])}</h1><p>{e(col["intro"])}</p></div></div>'
        view = m[: m.shape[0] // 2 + 1]
        for i in np.argsort(-np.bincount(m.ravel(), minlength=len(rgb)), kind='stable'):
            p, c = rec['palette'][i], rgb[i]
            dark = c @ [.299, .587, .114] < 120
            ink = '#fff6e2' if dark else '#1c1108'
            # this colour alone, on a lighter or darker shade of itself
            back = (c * .55 + 255 * .45 if dark else c * .28).astype(np.uint8)
            Image.fromarray(np.where((view == i)[..., None], c, back).astype(np.uint8)).save(d / 'img' / f'colour-{p["code"]}.png', optimize=True)
            n = int((m == i).sum())
            notes = ''.join(f'<p>{e(t)} <span class="src">{cite(k)}</span></p>' for t, k in col['notes'].get(p['code'], []))
            b += (f'<section class="colour" style="--g:{p["hex"]};--i:{ink}"><div><h2>{e(p["name"])}</h2><p>{n:,} knots, {n / tot * 100:.1f}% of the carpet</p>'
                  f'{notes or "<p>We have not found a good source for this dye yet.</p>"}</div><img src="img/colour-{p["code"]}.png" alt="Where {e(p["name"].lower())} appears in the upper half of the carpet"></section>')
        return f'<main>{b}</main>'

    def start():
        folder, rec, m = carpets[col['carpet']]
        art = {'flowers': [230, 160, 466, 396], 'leaves': [205, 375, 295, 465], 'patterns': [0, 0, 130, 130]}
        b = ''
        for p in pages:
            pic = ''
            if p['id'] in art:
                x0, y0, x1, y1 = art[p['id']]
                Image.fromarray(io.rgb(rec['palette'])[m[y0:y1, x0:x1]]).resize(((x1 - x0) * 4, (y1 - y0) * 4), 0).save(d / 'img' / f'start-{p["id"]}.png', optimize=True)
                pic = f'<img src="img/start-{p["id"]}.png" alt="">'
            if p.get('cover'):
                pic = f'<img class="photo" src="{photo(*p["cover"])[2]}" alt="">'
            n = sum(len(i['crops']) for i in p['items'])
            b += f'<a href="{link(p["id"])}" style="--g:{p["ground"]};--i:{p["ink"]}">{pic}<span>{e(p["title"])}<small>{f"{n} crops" if n else "No crops yet"}</small></span></a>'
        cnt = np.bincount(m.ravel(), minlength=len(rec['palette']))
        bands = ''.join(f'<i style="background:{p["hex"]};--n:{int(c)}"></i>' for p, c in zip(rec['palette'], cnt))
        b += f'<a class="wide" href="{link("colours")}" style="--g:#1a1412;--i:#fff3da"><div class="bands">{bands}</div><span>Colours<small>{len(cnt)} wools</small></span></a>'
        return ('<main><div class="ground" style="--g:#1a1412;--i:#fff3da"><div class="head"><h1>What Iranian carpets are made of</h1>'
                f'<p>Flowers, leaves, animals, trees, fruits, lines and colours, cropped from the carpets in our archive.</p></div></div><div class="mosaic">{b}</div></main>')

    views = [('', 'Elements', start())] + [(p['id'], p['title'], section(p)) for p in pages] + [('colours', col['title'], colours())]
    home = '' if single else '<a href="../">Carpets</a>'
    nav = lambda cur: f'<nav class="nav" aria-label="Elements">{home}' + ''.join(
        f'<a href="{link(i)}"{" aria-current=page" if i == cur else ""}>{e(t)}</a>' for i, t, _ in views) + '</nav>'
    head = lambda t: f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{e(t)}</title>\n'
    if single:
        body = ''.join(f'<div class="v" data-v="{i or "start"}"{" hidden" if i else ""}>{b}</div>' for i, _, b in views)
        script = '''<script>{const show=()=>{const v=[...document.querySelectorAll('.v')],h=location.hash.slice(1),on=v.some(x=>x.dataset.v===h)?h:'start';for(const x of v)x.hidden=x.dataset.v!==on;for(const a of document.querySelectorAll('.nav a'))a.hash==='#'+on?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current');scrollTo(0,0)};addEventListener('hashchange',show);show()}</script>'''
        meta = '<meta name="claude:search" content="An illustrated guide to the elements of Iranian carpets: flowers, leaves and vines, animals, trees, fruits, borders and colours. Each has its own page on a full-colour ground, with knot-by-knot crops from a restored carpet and links to museum sources.">\n'
        (d / 'index.html').write_text(head('Elements of Iranian carpets') + meta + f'<link rel="stylesheet" href="elements.css">\n</head>\n<body>\n{nav("")}\n{body}\n{script}\n</body>\n</html>\n', encoding='utf-8')
    else:
        for i, t, b in views:
            (d / (i + '.html' if i else 'index.html')).write_text(
                head(f'{t} | Iranic carpets') + f'<link rel="stylesheet" href="elements.css">\n</head>\n<body>\n{nav(i)}\n{b}\n</body>\n</html>\n', encoding='utf-8')
    print('elements:', len(views), 'pages')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', type=Path, default=ROOT / '_site')
    ap.add_argument('--single', action='store_true')
    a = ap.parse_args()
    build(a.out, a.single)
