#!/usr/bin/env python3
"""Build the website from the carpet folders: python tools/build_site.py --out _site"""
import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from carpetkit import io
from tools import build_elements

REPO = 'https://github.com/sigiranic/iranic-carpets'
e = lambda s: html.escape(str(s), quote=True)

FILES = [('original', 'Original photo'), ('restored', 'Restored design'), ('map', 'Knot map, one pixel per knot'), ('chart', 'Weaving chart for A4')]
STEPS = {
    'field-left-half': 'The left half of the field, cut from the photo and straightened.',
    'field-right-half-turned': 'The right half, turned over and laid on the left one.',
    'field-repeats': 'Every copy of the field pattern, cut from the photo, straightened and turned the same way. Some are worn, others are clear.',
    'field-merged': 'The copies laid over each other. Where one is worn, a clearer one fills in.',
    'border-horizontal-repeats': 'The same for the flowers of the top and bottom border.',
    'border-horizontal-merged': 'One clean border flower.',
    'corner-repeats': 'The four corners.',
    'corner-merged': 'The merged corner, before the last redrawing.',
}
CONFIDENCE = {'unknown': 'Not studied yet', 'unconfirmed': 'Not confirmed', 'likely': 'Likely', 'dealer': 'Stated by the dealer, not independently confirmed', 'documented': 'Stated by the holder'}


def page(title, body, up='', script=False):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<link rel="stylesheet" href="{up}style.css">
</head>
<body>
<header class="top"><div class="wrap"><b><a href="{up or './'}">Iranic carpets</a></b>
<nav><a href="{up}elements/">Elements</a><a href="{up}sources.html">Sources</a><a href="{REPO}">GitHub</a><a href="https://sigiranic.github.io">SIG Iranic</a></nav></div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">Code under the MIT licence. Photos keep the rights stated on each carpet's page.</div></footer>
{f'<script src="{up}carpet.js"></script>' if script else ''}
</body>
</html>
'''


def web(src, dst, box, org=None):
    im = Image.open(src).convert('RGB')
    if org and org.get('carpet_box'):  # cut the grey background away, so photo and restoration line up
        im = im.crop([round(v * im.size[i % 2]) for i, v in enumerate(org['carpet_box'])])
    if org and org.get('turn'):
        im = im.rotate(-org['turn'], expand=True)
    im.thumbnail(box, Image.LANCZOS)
    im.save(dst, quality=84, optimize=True)
    return im.size


def size(p):
    b = p.stat().st_size
    return f'{b / 1e6:.1f} MB' if b >= 1e6 else f'{max(1, round(b / 1e3))} KB'


def carpet_page(folder, out):
    rec = io.load(folder)
    d = out / folder.name
    (d / 'files').mkdir(parents=True)
    comp, att, org = rec.get('computed', {}), rec['attribution'], rec['original']
    shown = org.get('publish', True)  # false: the owner does not allow the photo to be republished
    photo = folder / org['file']
    if org.get('straight'):  # a slanted photo, straightened, or one part of it
        photo = folder / org['straight']
    if shown:
        W, H = web(photo, d / 'before.jpg', (1200, 1800), org)
    after = next((q for q in (folder / 'restored').glob('restored.*')), folder / 'restored' / 'restored.jpg')
    downloads = []
    for sub, label in FILES:
        if sub == 'original' and not shown:
            continue
        for p in sorted((folder / sub).glob('*')) if (folder / sub).is_dir() else []:
            if p.stat().st_size > 1e6 or sub == 'original':  # big files stay on GitHub, or the site would grow past its limit
                downloads.append(f'<li><a href="{REPO}/raw/main/{e(p.relative_to(ROOT).as_posix())}">{label}<span>{p.suffix[1:].upper()}, {size(p)}</span></a></li>')
                continue
            name = f"{folder.name}-{p.name}"
            shutil.copyfile(p, d / 'files' / name)
            if sub == 'original' and org.get('preview'):
                label = 'Museum photo, small preview'
            downloads.append(f'<li><a href="files/{e(name)}" download>{label}<span>{p.suffix[1:].upper()}, {size(p)}</span></a></li>')
    if not shown:
        web(after, d / 'after.jpg', (1200, 1800))
        picture = f'<img src="after.jpg" alt="The restored design"><p style="margin-top:12px">The owner does not allow the photo to be shown here. <a href="{e(org["source_url"])}">See it on their website</a>.</p>'
    elif after.exists():
        Image.open(after).convert('RGB').resize((W, H), Image.LANCZOS).save(d / 'after.jpg', quality=86, optimize=True)
        picture = f'''<div class="compare" style="aspect-ratio:{W}/{H}"><img src="before.jpg" alt="The carpet as photographed, with worn patches"><img class="new" src="after.jpg" alt="The restored design"><div class="bar"></div>
<input type="range" min="0" max="100" value="50" aria-label="Slide between the photo and the restoration"></div><div class="ends"><span>Photo</span><span>Restored</span></div>'''
    else:
        picture = f'<img src="before.jpg" width="{W}" height="{H}" alt="{e(rec["name"])}">'

    facts = [('Origin', att.get('origin') or 'Not known'), ('Date', att.get('date') or 'Not known'),
             ('Attribution', CONFIDENCE.get(att['confidence'], att['confidence'])),
             ('Design', att.get('design_family')), ('Held by', org.get('holder') or 'Not known'),
             ('Photo rights', 'Not known yet' if org['rights'] == 'unknown' else org['rights']), ('Condition', org.get('condition')),
             ('Size', rec['dimensions'] if isinstance(rec.get('dimensions'), str) else None), ('Technique', rec.get('medium')), ('Size in knots', f"{comp['knots_wide']:,} wide x {comp['rows']:,} rows" if rec.get('map') else None)]
    rows = ''.join(f'<tr><th scope="row">{k}</th><td>{e(v)}</td></tr>' for k, v in facts if v)
    if org.get('source_url'):
        if org.get('preview'):
            rows += f'<tr><th scope="row">Full-size photo</th><td><a href="{e(org["image_url"])}">{org["full_size"][0]:,} x {org["full_size"][1]:,} pixels, at the museum</a></td></tr>'
        rows += f'<tr><th scope="row">Source</th><td><a href="{e(org["source_url"])}">Owner page</a></td></tr>'
    body = f'''<h1>{e(rec['name'])}</h1>
<div class="split"><div>{picture}</div>
<div><h2>Downloads</h2><ul class="files">{''.join(downloads)}</ul>
<p style="margin-top:14px"><a href="{REPO}/tree/main/carpets/{folder.name}">All files and scripts on GitHub</a></p>
<h2 style="margin-top:36px">About this carpet</h2><table>{rows}</table></div></div>'''

    layers = {}
    if shown:
        web(photo, d / 'zoom-photo.jpg', (2200, 3000), org)
        layers['photo'] = ('Photo', 'zoom-photo.jpg')
    if after.exists():
        web(after, d / 'zoom-restored.jpg', (2200, 3000))
        layers['restored'] = ('Restored', 'zoom-restored.jpg')
    if rec.get('map'):
        shutil.copyfile(folder / rec['map']['file'], d / 'map.png')
        layers['map'] = ('Knot map', 'map.png')
    first = 'restored' if 'restored' in layers else next(iter(layers))
    tabs = ''.join(f'<button type="button" data-layer="{k}" aria-pressed="{str(k == first).lower()}">{v[0]}</button>' for k, v in layers.items())
    data = {'layers': {k: v[1] for k, v in layers.items()}, 'colours': {p['hex'].upper(): p['name'] for p in rec['palette']},
            'knots': [comp['knots_wide'], comp['rows']] if rec.get('map') else None, 'ratio': (rec.get('map') or {}).get('rows_per_column', 1)}
    hint = 'Switch between the pictures and stay on the same spot. In the knot map, zoom in until every square is one knot. Row 1 is at the bottom, where weaving starts.' if rec.get('map') else 'Zoom in to see the weave. This carpet has not been restored yet.'
    body += f'''<section><h2>Look closely</h2><p>{hint}</p>
<div class="tools"><div class="layers" role="group" aria-label="Picture">{tabs}</div><button type="button" data-in>Zoom in</button><button type="button" data-out>Zoom out</button><button type="button" data-fit>Whole carpet</button><output></output></div>
<div class="map" data-view="{e(json.dumps(data))}"><canvas role="img" aria-label="Zoomable picture of the carpet"></canvas></div></section>'''
    if rec.get('map'):
        tot = comp['knots_total']
        body += '<section><h2>Wool colours</h2><div class="scroll"><table><tr><th>Colour</th><th>Chart letter</th><th>Screen colour</th><th class="num">Knots</th><th class="num">Share</th></tr>' + ''.join(
            f'<tr><td><span class="sw" style="background:{p["hex"]}"></span>{e(p["name"])}</td><td>{p["code"]}</td><td>{p["hex"]}</td><td class="num">{comp["knots_per_colour"][p["code"]]:,}</td><td class="num">{comp["knots_per_colour"][p["code"]] / tot * 100:.1f}%</td></tr>'
            for p in rec['palette']) + '</table></div></section>'
    close = ''.join(f'<img loading="lazy" src="{shutil.copyfile(p, d / ("detail-" + p.name)).name}" alt="{e(p.stem.replace("-", " "))}">' for p in sorted((folder / 'details').glob('*.jpg')))
    if close:
        body += f'<section><h2>Close-ups</h2><div class="close">{close}</div></section>'
    figs = ''
    for stem, text in STEPS.items():
        for p in (folder / 'matched').glob(stem + '.*') if shown and (folder / 'matched').is_dir() else []:
            w, h = web(p, d / f'{stem}.jpg', (1500, 1100))
            figs += f'<figure><img loading="lazy" width="{w}" height="{h}" src="{stem}.jpg" alt=""><figcaption>{text}</figcaption></figure>'
    if figs:
        body += f'<section class="steps"><h2>How it was restored</h2>{figs}</section>'
    (d / 'index.html').write_text(page(f"{rec['name']} | Iranic carpets", body, '../', True), encoding='utf-8')

    imgs = ''
    if shown:
        web(photo, d / 'thumb-before.jpg', (700, 1050), org)
        imgs = '<img src="{0}/thumb-before.jpg" alt="">'
    if after.exists():
        web(after, d / 'thumb-after.jpg', (700, 1050))
        imgs += '<img src="{0}/thumb-after.jpg" alt="">'
    status = {'collected': 'Black and white photo only' if org.get('grey') else 'Photo collected', 'restored': 'Restored', 'charted': 'Restored, with weaving chart'}[rec['status']]
    return f'''<a href="{folder.name}/"><div class="pair{'' if after.exists() and shown else ' one'}">{imgs.format(folder.name)}</div><h3>{e(rec['name'])}</h3><span class="soft">{status}</span></a>'''


def websites():
    """Turn docs/WEBSITES.md into a page."""
    link = lambda t: re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', re.sub(r'`(.+?)`', r'<code>\1</code>', html.escape(t, quote=False)))
    out, table = '', []

    def flush():
        nonlocal out
        if table:
            row = lambda c, r: '<tr>' + ''.join(f'<{c}>{link(x.strip())}</{c}>' for x in r.strip('|').split('|')) + '</tr>'
            out += '<div class="scroll"><table>' + row('th', table[0]) + ''.join(row('td', r) for r in table[2:]) + '</table></div>'
            table.clear()
    for l in (ROOT / 'docs' / 'WEBSITES.md').read_text(encoding='utf-8').splitlines():
        if l.startswith('|'):
            table.append(l)
            continue
        flush()
        if l.startswith('#'):
            n = len(l) - len(l.lstrip('#'))
            out += f'<h{n}{" style=margin-top:48px" if n > 1 else ""}>{link(l[n + 1:])}</h{n}>'
        elif l:
            out += f'<p>{link(l)}</p>'
    flush()
    return out


def candidates():
    """Rows of the candidate table in docs/SOURCES.md, so there is one list to maintain."""
    text = (ROOT / 'docs' / 'SOURCES.md').read_text(encoding='utf-8').split('## Candidates')[1]
    rows = [[c.strip() for c in l.strip('|').split('|')] for l in text.splitlines() if l.startswith('| ')][1:]
    out = ''
    for name, origin, rights, link in rows:
        label, url = re.fullmatch(r'\[(.+?)\]\((.+?)\)', link).groups()
        out += f'<tr><td>{e(name)}</td><td>{e(origin)}</td><td>{e(rights)}</td><td><a href="{e(url)}">{e(label)}</a></td></tr>'
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=ROOT / '_site')
    out = ap.parse_args().out
    if out.exists():
        if not (out / 'carpet.js').exists() and any(out.iterdir()):
            sys.exit(f'{out} exists and is not a built site')
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for f in ('style.css', 'carpet.js'):
        shutil.copyfile(ROOT / 'site' / f, out / f)
    folders = sorted((p.parent for p in (ROOT / 'carpets').glob('*/carpet.json')), key=lambda f: (io.load(f)['status'] == 'collected', f.name))
    cards = ''.join(carpet_page(f, out) for f in folders)  # restored ones first
    body = f'''<h1>Carpets of Iran and its neighbours, restored knot by knot</h1>
<p>Compare each old photo with its restoration, zoom in to single knots, and download the pattern to weave it yourself.</p>
<section><div class="gallery">{cards}</div></section>
<section><h2>More carpets to add</h2><p>Carpets we have found but not added yet. Origins are the museums' own wording.</p>
<div class="scroll"><table><tr><th>Carpet</th><th>Origin and date</th><th>Image rights</th><th>Museum page</th></tr>{candidates()}</table></div></section>'''
    (out / 'index.html').write_text(page('Iranic carpets', body), encoding='utf-8')
    (out / 'sources.html').write_text(page('Sources | Iranic carpets', websites()), encoding='utf-8')
    build_elements.build(out)
    print('built', out)


if __name__ == '__main__':
    main()
