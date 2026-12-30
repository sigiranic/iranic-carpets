# Iranic carpets

An archive of carpets from Iran and related weaving traditions. For each one we keep the original photo, the repeats we matched, the restored design, a knot map and a chart you can weave from.

| No. | Carpet | Status | Size in knots |
|---|---|---|---|
| [0001](carpets/0001-red-palmette-lattice/) | Red palmette lattice | charted | 693 x 1,023 |

[SOURCES.md](docs/SOURCES.md) lists museum carpets we want to add next.

## What is in a carpet folder

| Folder or file | What it is |
|---|---|
| `carpet.json` | The record: source, rights, origin, colours, hashes, counts |
| `original/` | The photo exactly as received. Never edited |
| `matched/` | Every repeat of a motif cut out and straightened, and the merged result |
| `map/knot-map.png` | One pixel is one knot. The master file: everything below is made from it |
| `restored/` | A picture of the design as it would look woven |
| `chart/weaving-chart.pdf` | Printable A4 pages, one square per knot |
| `pipeline/` | The scripts and measurements used for this carpet |

A carpet's status is `collected` (photo only), `restored`, or `charted` (map and chart ready).

## Rebuild a carpet

```bash
pip install -r requirements.txt
cd carpets/0001-red-palmette-lattice/pipeline
python3 1_merge.py          # photo -> matched repeats
python3 2_knots.py          # repeats -> knot map
cd ../../..
python3 tools/make_chart.py carpets/0001-red-palmette-lattice
python3 tools/verify.py     # checks files, map and counts against carpet.json
```

## Add a carpet

```bash
python3 tools/new_carpet.py photo.jpg --name "Blue medallion" --holder "Museum" --source-url URL --rights CC0
```

This copies the photo, starts the record and warns if the archive already has a similar picture. The `Fetch from The Met` action does the same for a Met object number.

## Elements

`elements/elements.json` lists what the carpets are made of: flowers, leaves and vines, animals, trees, fruits, lines and colours. Each entry is a name, a short text, a source and one or more crops, written as `[carpet, left, top, right, bottom]` in knots on that carpet's map. The website turns each group into its own page. If no restored carpet shows an element yet, it goes under `wanted` with a link to a museum carpet that does. Meanings need a source.

## Skills

`.claude/skills/` holds the method, for people and for Claude Code:

- **carpet-restoration**: symmetry, matching repeats, merging, colours
- **knot-map-and-chart**: palette, knots, hashes, reading and printing charts
- **carpet-cataloguing**: identifying a carpet, sources, rights, spotting duplicates

## Website

```bash
python3 tools/build_site.py --out _site
python3 -m http.server 8000 --directory _site
```

Each carpet gets a page with a before and after slider, a zoomable knot map and its downloads. `.github/workflows/pages.yml` publishes it on every push to `main`, once Pages is set to **GitHub Actions** in the repository settings.

## Rights

The code is under the MIT licence. Photos keep the rights stated in each `carpet.json`. The MIT licence does not cover them. **The source and rights of photo 0001 are not known yet.** If you know them, please open an issue.
